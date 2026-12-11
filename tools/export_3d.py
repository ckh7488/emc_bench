#!/usr/bin/env python3
"""Reusable KiCad 10.0 GLB export script for emc-bench-guide-3d.

Exports KiCad .kicad_pcb boards to:
  1. doc/reports/emc-bench-guide-3d/models/<id>.glb        (real binary GLB)
  2. doc/reports/emc-bench-guide-3d/models/<id>.glb.js     (offline file:// base64 script)
  3. doc/reports/emc-bench-guide-3d/models/manifest.js     (metadata manifest)

Examples:
  python -B tools/export_3d.py
  python -B tools/export_3d.py --only bms-isn,limiter,iec100,lpad,osl,coil-jig
  python -B tools/export_3d.py --override lisn=temp/D4-S1/snapshots/d6f44eb/hw/lisn/lisn_main.kicad_pcb
"""

from __future__ import annotations

import argparse
import base64
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_KICAD_CLI = Path(r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")
MODELS_DIR = REPO_ROOT / "doc" / "reports" / "emc-bench-guide-3d" / "models"

# Registry of all 9 KiCad boards in emc_bench (live hw/ paths)
BOARD_REGISTRY: list[dict[str, object]] = [
    {"id": "lisn",     "path": "hw/lisn/lisn_main.kicad_pcb",              "widthMm": 175, "heightMm": 125},
    {"id": "isn-t8",   "path": "hw/isn/isn_t8/isn_t8.kicad_pcb",           "widthMm": 145, "heightMm": 100},
    {"id": "bms-isn",  "path": "hw/isn/bms_isn/bms_isn.kicad_pcb",         "widthMm": 80,  "heightMm": 55},
    {"id": "ctrl",     "path": "hw/ctrl/ctrl_common/ctrl_common.kicad_pcb","widthMm": 60,  "heightMm": 45},
    {"id": "limiter",  "path": "hw/fixtures/limiter2/limiter2.kicad_pcb",  "widthMm": 38,  "heightMm": 55},
    {"id": "iec100",   "path": "hw/fixtures/iec100_term/iec100_term.kicad_pcb", "widthMm": 65, "heightMm": 100},
    {"id": "lpad",     "path": "hw/fixtures/lpad_150_50/lpad_150_50.kicad_pcb", "widthMm": 45, "heightMm": 60},
    {"id": "osl",      "path": "hw/fixtures/osl_starjig/osl_starjig.kicad_pcb", "widthMm": 90, "heightMm": 55},
    {"id": "coil-jig", "path": "hw/fixtures/coil_jig/coil_jig.kicad_pcb",  "widthMm": 75,  "heightMm": 40},
]

BOARD_BY_ID = {b["id"]: b for b in BOARD_REGISTRY}

# Export flag presets ordered from highest detail to leanest
PRESETS: dict[str, list[str]] = {
    "full": [
        "-f", "--subst-models", "--no-dnp",
        "--include-tracks", "--include-pads", "--include-zones",
        "--include-silkscreen", "--include-soldermask",
        "--fill-all-vias", "--min-distance", "0.05mm",
    ],
    "tracks-fuse": [
        "-f", "--subst-models", "--no-dnp",
        "--include-tracks", "--include-pads",
        "--include-silkscreen", "--include-soldermask",
        "--fill-all-vias", "--fuse-shapes", "--no-extra-pad-thickness",
        "--min-distance", "0.05mm",
    ],
    "pads-fuse": [
        "-f", "--subst-models", "--no-dnp",
        "--include-pads",
        "--include-silkscreen", "--include-soldermask",
        "--fill-all-vias", "--fuse-shapes", "--no-extra-pad-thickness",
        "--min-distance", "0.05mm",
    ],
    "mask-silk": [
        "-f", "--subst-models", "--no-dnp",
        "--include-silkscreen", "--include-soldermask",
        "--fill-all-vias", "--min-distance", "0.05mm",
    ],
}


def find_kicad_cli(cli_arg: str | None) -> Path:
    if cli_arg:
        p = Path(cli_arg)
        if p.exists():
            return p
        raise FileNotFoundError(f"kicad-cli not found at {p}")
    if DEFAULT_KICAD_CLI.exists():
        return DEFAULT_KICAD_CLI
    found = shutil.which("kicad-cli")
    if found:
        return Path(found)
    raise FileNotFoundError(
        f"kicad-cli not found at {DEFAULT_KICAD_CLI} or on PATH"
    )


def get_kicad_version(cli: Path) -> str:
    try:
        out = subprocess.check_output([str(cli), "--version"], text=True, stderr=subprocess.STDOUT)
        return out.strip().splitlines()[0]
    except Exception:
        return "unknown"


def run_glb_export(cli: Path, pcb_path: Path, out_glb: Path, flags: list[str]) -> tuple[bool, str]:
    cmd = [str(cli), "pcb", "export", "glb", *flags, "-o", str(out_glb), str(pcb_path)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()
        return False, err
    if not out_glb.exists() or out_glb.stat().st_size == 0:
        return False, "Output GLB missing or empty"
    return True, ""


def export_board_adaptive(
    cli: Path,
    pcb_path: Path,
    out_glb: Path,
    preset: str,
    max_kb: int,
    full_max_kb: int,
) -> tuple[str, int]:
    """Run kicad-cli export with chosen preset or adaptive size fallback."""
    if preset != "auto":
        ok, err = run_glb_export(cli, pcb_path, out_glb, PRESETS[preset])
        if not ok:
            raise RuntimeError(f"kicad-cli failed ({preset}): {err}")
        return preset, out_glb.stat().st_size

    # Adaptive order:
    #   1. full (tracks + pads + zones + mask + silk + 3D) if <= full_max_kb (default 2600 KB)
    #   2. tracks-fuse (tracks + pads + mask + silk + 3D, fused, no zones) if <= max_kb (default 4050 KB)
    #   3. pads-fuse (pads + mask + silk + 3D, fused) if <= max_kb
    #   4. mask-silk (mask + silk + 3D) fallback
    with tempfile.TemporaryDirectory(prefix="emc_glb_") as tmpdir:
        tmp = Path(tmpdir)
        best_file: Path | None = None
        best_preset = ""
        best_bytes = 0

        plan = [
            ("full", full_max_kb * 1024),
            ("tracks-fuse", max_kb * 1024),
            ("pads-fuse", max_kb * 1024),
            ("mask-silk", 10**12),
        ]

        for name, limit_bytes in plan:
            cand = tmp / f"cand_{name}.glb"
            ok, err = run_glb_export(cli, pcb_path, cand, PRESETS[name])
            if not ok:
                print(f"    [warn] preset '{name}' failed: {err}")
                continue
            size = cand.stat().st_size
            best_file = cand
            best_preset = name
            best_bytes = size
            if size <= limit_bytes:
                break
            print(f"    [size] preset '{name}' = {size/1024:.1f} KB > {limit_bytes/1024:.0f} KB limit; trying leaner preset...")

        if best_file is None:
            raise RuntimeError("All GLB export presets failed")

        out_glb.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(best_file, out_glb)
        return best_preset, best_bytes


def write_glb_js(board_id: str, glb_path: Path, js_path: Path) -> int:
    raw = glb_path.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    content = (
        f"// Auto-generated by tools/export_3d.py from KiCad 10.0 ({len(raw)} bytes GLB)\n"
        f"window.GUIDE3D_GLB_B64 = window.GUIDE3D_GLB_B64 || {{}};\n"
        f'window.GUIDE3D_GLB_B64[{json.dumps(board_id)}] = "{b64}";\n'
    )
    js_path.write_text(content, encoding="utf-8")
    return len(content.encode("utf-8"))


def load_existing_manifest(manifest_path: Path) -> dict[str, dict[str, object]]:
    if not manifest_path.exists():
        return {}
    text = manifest_path.read_text(encoding="utf-8")
    m = re.search(r"window\.GUIDE3D_GLB_MANIFEST\s*=\s*(\{.*\})\s*;?\s*$", text, re.S)
    if not m:
        return {}
    try:
        parsed = json.loads(m.group(1))
        models = parsed.get("models", {})
        if isinstance(models, dict):
            return models
    except Exception:
        pass
    return {}


def write_manifest(manifest_path: Path, models: dict[str, dict[str, object]], kicad_ver: str) -> None:
    ordered: dict[str, dict[str, object]] = {}
    for b in BOARD_REGISTRY:
        bid = str(b["id"])
        if bid in models:
            ordered[bid] = models[bid]
    for bid, info in models.items():
        if bid not in ordered:
            ordered[bid] = info

    payload = {
        "exportedAt": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "kicadCli": kicad_ver,
        "models": ordered,
    }
    js = (
        "// Auto-generated by tools/export_3d.py — KiCad 10.0 GLB model manifest\n"
        "window.GUIDE3D_GLB_MANIFEST = "
        + json.dumps(payload, indent=2, ensure_ascii=False)
        + ";\n"
    )
    manifest_path.write_text(js, encoding="utf-8")


def parse_overrides(items: list[str]) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for item in items:
        if "=" not in item:
            raise ValueError(f"Invalid --override '{item}' (expected id=path/to/board.kicad_pcb)")
        bid, raw_path = item.split("=", 1)
        bid = bid.strip()
        if bid not in BOARD_BY_ID:
            raise ValueError(f"Unknown board id '{bid}' in --override (known: {', '.join(BOARD_BY_ID)})")
        p = Path(raw_path.strip())
        if not p.is_absolute():
            p = (REPO_ROOT / p).resolve()
        out[bid] = p
    return out


def parse_args(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Export KiCad 10.0 PCBs to GLB + offline .glb.js + manifest.js")
    ap.add_argument("--only", help="Comma-separated board IDs to export (e.g. lisn,isn-t8)")
    ap.add_argument("--skip", help="Comma-separated board IDs to skip")
    ap.add_argument(
        "--override",
        action="append",
        default=[],
        help="Override source PCB path as id=path/to/board.kicad_pcb (repeatable)",
    )
    ap.add_argument("--kicad-cli", help=f"Path to kicad-cli.exe (default: {DEFAULT_KICAD_CLI})")
    ap.add_argument(
        "--preset",
        choices=["auto", *PRESETS.keys()],
        default="auto",
        help="KiCad GLB export preset (default: auto adaptive size budget)",
    )
    ap.add_argument(
        "--max-kb",
        type=int,
        default=4050,
        help="Max GLB size in KB for fused presets before falling back to mask-silk (default: 4050)",
    )
    ap.add_argument(
        "--full-max-kb",
        type=int,
        default=2600,
        help="Max GLB size in KB for full preset before falling back to fused presets (default: 2600)",
    )
    ap.add_argument(
        "--ignore-lock",
        action="store_true",
        help="Proceed even if a KiCad .lck lock file exists next to the live board",
    )
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    cli = find_kicad_cli(args.kicad_cli)
    kicad_ver = get_kicad_version(cli)
    overrides = parse_overrides(args.override)

    only_set = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else None
    skip_set = {s.strip() for s in args.skip.split(",") if s.strip()} if args.skip else set()

    if only_set:
        unknown = only_set - set(BOARD_BY_ID)
        if unknown:
            print(f"[ERROR] Unknown board id(s) in --only: {', '.join(sorted(unknown))}", file=sys.stderr)
            return 2

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = MODELS_DIR / "manifest.js"
    manifest_models = load_existing_manifest(manifest_path)

    print(f"KiCad CLI: {cli} ({kicad_ver})")
    print(f"Output dir: {MODELS_DIR}")

    exported_count = 0
    skipped_count = 0
    failed_count = 0

    for board in BOARD_REGISTRY:
        bid = str(board["id"])
        if only_set is not None and bid not in only_set:
            continue
        if bid in skip_set:
            print(f"  [skip] {bid}: excluded via --skip")
            skipped_count += 1
            continue

        is_override = bid in overrides
        pcb_path = overrides[bid] if is_override else (REPO_ROOT / str(board["path"]))

        if not pcb_path.exists():
            print(f"  [skip] {bid}: missing PCB file ({pcb_path})")
            skipped_count += 1
            continue

        if not is_override and not args.ignore_lock:
            locks = list(pcb_path.parent.glob("*.lck"))
            if locks:
                print(f"  [skip] {bid}: lock file present ({locks[0].name}); use --override or wait for editor")
                skipped_count += 1
                continue

        out_glb = MODELS_DIR / f"{bid}.glb"
        out_js = MODELS_DIR / f"{bid}.glb.js"

        try:
            source_rel = str(board["path"])
            if is_override:
                try:
                    source_rel = pcb_path.relative_to(REPO_ROOT).as_posix()
                except ValueError:
                    source_rel = str(pcb_path)

            print(f"  [export] {bid} <- {source_rel}")
            used_preset, glb_bytes = export_board_adaptive(
                cli, pcb_path, out_glb, args.preset, args.max_kb, args.full_max_kb
            )
            js_bytes = write_glb_js(bid, out_glb, out_js)
            manifest_models[bid] = {
                "file": f"models/{bid}.glb",
                "bytes": glb_bytes,
                "widthMm": board["widthMm"],
                "heightMm": board["heightMm"],
                "source": source_rel,
                "preset": used_preset,
            }
            print(
                f"    [ok] {bid}: {glb_bytes/1024:.1f} KB (.glb) | "
                f"{js_bytes/1024:.1f} KB (.glb.js) | preset={used_preset}"
            )
            exported_count += 1
        except Exception as exc:
            print(f"    [FAIL] {bid}: {exc}", file=sys.stderr)
            failed_count += 1

    write_manifest(manifest_path, manifest_models, kicad_ver)
    print(f"Manifest updated: {manifest_path} ({len(manifest_models)} model(s) listed)")
    print(f"Done: exported={exported_count}, skipped={skipped_count}, failed={failed_count}")
    return 1 if failed_count else 0


if __name__ == "__main__":
    raise SystemExit(main())
