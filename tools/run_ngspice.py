#!/usr/bin/env python3
"""Standalone wrapper around KiCad 10.0's bundled 64-bit ngspice.dll.

CLI usage:
    python -B tools/run_ngspice.py <file.cir> [--out-csv <path>] [--vecs v1,v2,...] [--ngspice-dll <path>]

Python API:
    from tools.run_ngspice import run_ac_netlist, NgSpiceError
    freqs_hz, vecs, log_text = run_ac_netlist("circuit.cir", vectors=["v(out)"])
"""

from __future__ import annotations

import argparse
import csv
import ctypes
import math
import os
import re
import sys
import tempfile
import threading
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np


DEFAULT_NGSPICE_DLL = Path(r"C:\Program Files\KiCad\10.0\bin\ngspice.dll")

# Callback ctypes signatures matching ngspice sharedspice.h (64-bit Windows)
_SEND_CHAR_CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
_SEND_STAT_CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
_CTRL_EXIT_CB = ctypes.CFUNCTYPE(
    ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p
)
_SEND_DATA_CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_void_p)
_SEND_INIT_CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p)
_BG_RUN_CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)

_HARMLESS_LINE_RE = re.compile(
    r"^(?:stdout|stderr)?\s*(?:"
    r"Warning:\s*can't find the initialization file spinit\.?|"
    r"Note:\s*.*"
    r")$",
    re.IGNORECASE,
)

_ERROR_LINE_RE = re.compile(
    r"(?:"
    r"\berror\b|"
    r"singular matrix|"
    r"can't find model|"
    r"unknown parameter|"
    r"no such vector|"
    r"no such function|"
    r"aborted|"
    r"could not find|"
    r"circuit not parsed|"
    r"cannot open|"
    r"could not open|"
    r"undefined parameter|"
    r"unrecognized parameter|"
    r"not a valid|"
    r"\[CTRL_EXIT\s+status=[^0]"
    r")",
    re.IGNORECASE,
)

_DISPLAY_VEC_RE = re.compile(
    r"^\s*(?:stdout\s+)?(?P<name>\S+)\s*:\s*(?P<vtype>[^,]+),\s*(?P<dtype>complex|real),\s*(?P<length>\d+)\s+long(?P<rest>.*)$",
    re.IGNORECASE,
)

_DOT_ANALYSIS_RE = re.compile(r"^\s*\.(ac|dc|tran|op|noise|tf|pz|sp)\b", re.IGNORECASE)
_CTRL_ANALYSIS_RE = re.compile(r"^\s*(ac|dc|tran|op|noise|tf|pz|sp)\s+.*$", re.IGNORECASE)


class NgSpiceError(RuntimeError):
    """Raised when ngspice reports an error or fails to produce valid data."""

    def __init__(self, message: str, log: str = "") -> None:
        super().__init__(message)
        self.log = log


def resolve_ngspice_dll(ngspice_dll: str | Path | None = None) -> Path:
    """Resolve ngspice.dll path from explicit arg, NGSPICE_DLL env var, or KiCad 10 default."""
    if ngspice_dll is not None:
        p = Path(ngspice_dll)
    elif os.environ.get("NGSPICE_DLL"):
        p = Path(os.environ["NGSPICE_DLL"])
    else:
        p = DEFAULT_NGSPICE_DLL
    if not p.is_file():
        raise NgSpiceError(
            f"ngspice shared library not found at '{p}'. "
            "Pass --ngspice-dll or set NGSPICE_DLL."
        )
    return p


def _safe_ngspice_path(path: Path) -> str:
    """Return a forward-slash path safe for ngspice commands (no spaces on Windows)."""
    posix = path.resolve().as_posix()
    if " " not in posix or sys.platform != "win32":
        return posix
    # Convert parent directory to Windows 8.3 short path to avoid ngspice whitespace splitting
    parent = str(path.resolve().parent)
    buf = ctypes.create_unicode_buffer(4096)
    n = ctypes.windll.kernel32.GetShortPathNameW(parent, buf, len(buf))
    if n > 0 and n < len(buf):
        short_parent = Path(buf.value)
        return (short_parent / path.name).as_posix()
    return posix


def _prepare_netlist_lines(cir_path: Path) -> list[str]:
    """Read a .cir file, stripping .control/.endc blocks while keeping standalone compatibility."""
    raw_text = cir_path.read_text(encoding="utf-8-sig")
    raw_lines = raw_text.splitlines()
    if not raw_lines:
        raise NgSpiceError(f"Empty SPICE netlist: {cir_path}")

    # First line is always the SPICE title card
    title = raw_lines[0] if raw_lines[0].strip() else cir_path.stem
    body_lines: list[str] = []
    ctrl_analyses: list[str] = []
    in_control = False
    has_dot_analysis = False
    has_end = False

    for line in raw_lines[1:]:
        stripped = line.strip()
        low = stripped.lower()
        if low.startswith(".control"):
            in_control = True
            continue
        if in_control:
            if low.startswith(".endc"):
                in_control = False
                continue
            if _CTRL_ANALYSIS_RE.match(stripped):
                ctrl_analyses.append("." + stripped)
            continue
        if low == ".end" or low.startswith(".end ") or low.startswith(".end\t"):
            has_end = True
            continue
        if _DOT_ANALYSIS_RE.match(stripped):
            has_dot_analysis = True
        body_lines.append(line)

    if not has_dot_analysis and ctrl_analyses:
        body_lines.extend(ctrl_analyses)

    out = [title, *body_lines, ".end"]
    return out


def _check_logs_for_errors(lines: Sequence[str]) -> list[str]:
    """Return error lines found in ngspice logs, ignoring harmless spinit/Note lines."""
    errors: list[str] = []
    for line in lines:
        s = line.strip()
        if not s or _HARMLESS_LINE_RE.match(s):
            continue
        if _ERROR_LINE_RE.search(s):
            errors.append(s)
    return errors


def _parse_display_vectors(lines: Sequence[str]) -> tuple[str | None, list[tuple[str, str, str, int, bool]]]:
    """Parse `display` output -> (plot_name, [(name, vtype, dtype, length, is_scale), ...])."""
    plot_name: str | None = None
    vecs: list[tuple[str, str, str, int, bool]] = []
    for line in lines:
        m_plot = re.match(r"^\s*(?:stdout\s+)?Name:\s*(.+?)\s*$", line)
        if m_plot:
            plot_name = m_plot.group(1)
            continue
        m = _DISPLAY_VEC_RE.match(line)
        if m:
            rest = m.group("rest") or ""
            is_scale = "[default scale]" in rest.lower()
            vecs.append(
                (
                    m.group("name"),
                    m.group("vtype").strip().lower(),
                    m.group("dtype").strip().lower(),
                    int(m.group("length")),
                    is_scale,
                )
            )
    return plot_name, vecs


def _parse_wrdata_file(path: Path) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Parse an ngspice `wrdata` file written with `wr_vecnames` and `wr_singlescale`."""
    lines = [ln.strip() for ln in path.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
    if len(lines) < 2:
        raise NgSpiceError(f"wrdata file has no data rows: {path}")

    headers = lines[0].split()
    rows: list[list[float]] = []
    for ln in lines[1:]:
        parts = ln.split()
        if len(parts) != len(headers):
            raise NgSpiceError(
                f"Malformed wrdata row (expected {len(headers)} cols, got {len(parts)}): {ln[:120]}"
            )
        rows.append([float(tok) for tok in parts])

    arr = np.asarray(rows, dtype=np.float64)
    scale = arr[:, 0].copy()
    result: dict[str, np.ndarray] = {}

    col = 1
    n_cols = len(headers)
    while col < n_cols:
        name = headers[col]
        if col + 1 < n_cols and headers[col + 1] == name:
            result[name] = arr[:, col] + 1j * arr[:, col + 1]
            col += 2
        else:
            result[name] = arr[:, col].astype(np.complex128)
            col += 1

    return scale, result


class _NgSpiceSession:
    """Thread-safe wrapper managing a loaded ngspice.dll instance."""

    def __init__(self, dll_path: Path) -> None:
        self.dll_path = dll_path
        self._lock = threading.Lock()
        self._logs: list[str] = []
        self._capture_logs = True
        self._exit_status: int | None = None
        self._dll_dir_handle = None

        if sys.platform == "win32" and hasattr(os, "add_dll_directory"):
            self._dll_dir_handle = os.add_dll_directory(str(dll_path.parent))

        self._lib = ctypes.CDLL(str(dll_path))
        self._lib.ngSpice_Init.argtypes = [
            _SEND_CHAR_CB,
            _SEND_STAT_CB,
            _CTRL_EXIT_CB,
            _SEND_DATA_CB,
            _SEND_INIT_CB,
            _BG_RUN_CB,
            ctypes.c_void_p,
        ]
        self._lib.ngSpice_Init.restype = ctypes.c_int
        self._lib.ngSpice_Command.argtypes = [ctypes.c_char_p]
        self._lib.ngSpice_Command.restype = ctypes.c_int
        self._lib.ngSpice_Circ.argtypes = [ctypes.POINTER(ctypes.c_char_p)]
        self._lib.ngSpice_Circ.restype = ctypes.c_int

        # Keep strong references to callbacks to prevent GC
        self._cb_char = _SEND_CHAR_CB(self._on_char)
        self._cb_stat = _SEND_STAT_CB(self._on_stat)
        self._cb_exit = _CTRL_EXIT_CB(self._on_exit)
        self._cb_data = _SEND_DATA_CB(0)
        self._cb_init = _SEND_INIT_CB(0)
        self._cb_bg = _BG_RUN_CB(0)

        rc = self._lib.ngSpice_Init(
            self._cb_char,
            self._cb_stat,
            self._cb_exit,
            self._cb_data,
            self._cb_init,
            self._cb_bg,
            None,
        )
        if rc != 0:
            raise NgSpiceError(f"ngSpice_Init failed with rc={rc}", "\n".join(self._logs))

    def _on_char(self, msg: bytes | None, ident: int, userdata: int | None) -> int:
        if msg and self._capture_logs:
            self._logs.append(msg.decode("utf-8", errors="replace"))
        return 0

    def _on_stat(self, msg: bytes | None, ident: int, userdata: int | None) -> int:
        return 0

    def _on_exit(self, status: int, immediate: bool, quit_flag: bool, ident: int, userdata: int | None) -> int:
        self._exit_status = status
        if self._capture_logs:
            self._logs.append(f"[CTRL_EXIT status={status} immediate={immediate} quit={quit_flag}]")
        return status

    def _cmd(self, cmd: str) -> int:
        return self._lib.ngSpice_Command(cmd.encode("utf-8"))

    def _reset_silent(self) -> None:
        prev = self._capture_logs
        self._capture_logs = False
        try:
            self._cmd("destroy all")
            self._cmd("remcirc")
            self._cmd("unset wr_vecnames")
            self._cmd("unset wr_singlescale")
        finally:
            self._capture_logs = prev

    def run_ac(
        self,
        cir_path: Path,
        vectors: Sequence[str] | None = None,
    ) -> tuple[np.ndarray, dict[str, np.ndarray], str]:
        with self._lock:
            self._reset_silent()
            self._logs.clear()
            self._exit_status = None

            netlist_lines = _prepare_netlist_lines(cir_path)
            encoded = [ln.encode("utf-8") for ln in netlist_lines]
            c_arr = (ctypes.c_char_p * (len(encoded) + 1))(*encoded, None)

            prev_cwd = os.getcwd()
            try:
                os.chdir(str(cir_path.parent.resolve()))
                circ_rc = self._lib.ngSpice_Circ(c_arr)
                if circ_rc != 0:
                    log_text = "\n".join(self._logs)
                    raise NgSpiceError(f"ngSpice_Circ failed with rc={circ_rc}", log_text)

                parse_errs = _check_logs_for_errors(self._logs)
                if parse_errs:
                    raise NgSpiceError(
                        "SPICE netlist parse error:\n  " + "\n  ".join(parse_errs),
                        "\n".join(self._logs),
                    )

                run_rc = self._cmd("run")
                if run_rc != 0:
                    raise NgSpiceError(f"ngSpice 'run' failed with rc={run_rc}", "\n".join(self._logs))

                run_errs = _check_logs_for_errors(self._logs)
                if run_errs:
                    raise NgSpiceError(
                        "SPICE simulation error:\n  " + "\n  ".join(run_errs),
                        "\n".join(self._logs),
                    )

                # Inspect active plot and available vectors
                disp_start = len(self._logs)
                self._cmd("display")
                disp_lines = self._logs[disp_start:]
                plot_name, disp_vecs = _parse_display_vectors(disp_lines)

                if not plot_name or plot_name.lower().startswith("const"):
                    raise NgSpiceError(
                        f"Simulation produced no valid analysis plot (active plot: {plot_name!r})",
                        "\n".join(self._logs),
                    )

                scale_entries = [v for v in disp_vecs if v[4]]
                if not scale_entries or scale_entries[0][3] <= 0:
                    raise NgSpiceError(
                        f"Simulation produced 0 data points in plot '{plot_name}'",
                        "\n".join(self._logs),
                    )

                if vectors is None or len(vectors) == 0:
                    export_vecs: list[str] = []
                    for name, vtype, _dtype, _length, is_scale in disp_vecs:
                        if is_scale:
                            continue
                        if vtype == "voltage":
                            export_vecs.append(f"v({name})")
                        else:
                            export_vecs.append(name)
                    if not export_vecs:
                        raise NgSpiceError(
                            f"No non-scale vectors found in plot '{plot_name}'",
                            "\n".join(self._logs),
                        )
                else:
                    export_vecs = [v.strip() for v in vectors if v.strip()]
                    if not export_vecs:
                        raise NgSpiceError("Empty vector list requested", "\n".join(self._logs))

                # Export vectors via wrdata in chunks to avoid command buffer limits
                self._cmd("set wr_vecnames")
                self._cmd("set wr_singlescale")

                freqs: np.ndarray | None = None
                all_data: dict[str, np.ndarray] = {}
                chunk_size = 48

                with tempfile.TemporaryDirectory(prefix="ngspice_wr_") as tmpdir:
                    for idx in range(0, len(export_vecs), chunk_size):
                        chunk = export_vecs[idx : idx + chunk_size]
                        wr_file = Path(tmpdir) / f"chunk_{idx}.dat"
                        safe_wr = _safe_ngspice_path(wr_file)
                        pre_len = len(self._logs)
                        wr_rc = self._cmd(f"wrdata {safe_wr} " + " ".join(chunk))
                        chunk_errs = _check_logs_for_errors(self._logs[pre_len:])
                        if wr_rc != 0 or chunk_errs:
                            raise NgSpiceError(
                                f"wrdata failed (rc={wr_rc}):\n  " + "\n  ".join(chunk_errs),
                                "\n".join(self._logs),
                            )
                        if not wr_file.is_file():
                            raise NgSpiceError(
                                f"wrdata did not create output file for vectors: {chunk}",
                                "\n".join(self._logs),
                            )
                        chunk_scale, chunk_vecs = _parse_wrdata_file(wr_file)
                        if freqs is None:
                            freqs = chunk_scale
                        elif len(chunk_scale) != len(freqs):
                            raise NgSpiceError(
                                f"Inconsistent vector lengths across chunks ({len(chunk_scale)} vs {len(freqs)})",
                                "\n".join(self._logs),
                            )
                        all_data.update(chunk_vecs)

                if freqs is None or len(freqs) == 0:
                    raise NgSpiceError("Simulation returned 0 frequency points", "\n".join(self._logs))

                final_errs = _check_logs_for_errors(self._logs)
                if final_errs:
                    raise NgSpiceError(
                        "SPICE error detected in log:\n  " + "\n  ".join(final_errs),
                        "\n".join(self._logs),
                    )

                log_text = "\n".join(self._logs)
                return freqs, all_data, log_text
            finally:
                os.chdir(prev_cwd)
                self._reset_silent()


_SESSIONS_LOCK = threading.Lock()
_SESSIONS: dict[Path, _NgSpiceSession] = {}


def _get_session(dll_path: Path) -> _NgSpiceSession:
    resolved = dll_path.resolve()
    with _SESSIONS_LOCK:
        sess = _SESSIONS.get(resolved)
        if sess is None:
            sess = _NgSpiceSession(resolved)
            _SESSIONS[resolved] = sess
        return sess


def run_ac_netlist(
    cir_path: str | Path,
    vectors: Sequence[str] | None = None,
    ngspice_dll: str | Path | None = None,
) -> tuple[np.ndarray, dict[str, np.ndarray], str]:
    """Run an AC SPICE netlist via ngspice.dll and return (freqs_hz, vec_dict, log_text).

    Args:
        cir_path: Path to a standalone SPICE .cir netlist.
        vectors: Optional sequence of vector expressions (e.g. ["v(out)", "i(v1)"]).
                 If None, all non-scale voltage/current vectors in the active plot are exported.
        ngspice_dll: Optional override path to ngspice.dll (defaults to NGSPICE_DLL env var
                     or KiCad 10.0 bundled DLL).

    Returns:
        (freqs_hz, {vec_name: complex_1d_ndarray}, log_text)
    """
    path = Path(cir_path)
    if not path.is_file():
        raise NgSpiceError(f"SPICE netlist not found: {path}")
    dll = resolve_ngspice_dll(ngspice_dll)
    session = _get_session(dll)
    return session.run_ac(path, vectors=vectors)


def write_ac_csv(
    out_csv: Path,
    freqs_hz: np.ndarray,
    vecs: dict[str, np.ndarray],
) -> None:
    """Write complex AC frequency sweep results to CSV (freq_hz, re, im, mag, db, deg per vector)."""
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    vec_names = list(vecs.keys())
    header = ["freq_hz"]
    for name in vec_names:
        header.extend([f"{name}_re", f"{name}_im", f"{name}_mag", f"{name}_db", f"{name}_deg"])

    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        for i in range(len(freqs_hz)):
            row: list[str] = [f"{freqs_hz[i]:.12e}"]
            for name in vec_names:
                z = complex(vecs[name][i])
                mag = abs(z)
                db = 20.0 * math.log10(max(mag, 1e-300))
                deg = math.degrees(math.atan2(z.imag, z.real))
                row.extend(
                    [
                        f"{z.real:.12e}",
                        f"{z.imag:.12e}",
                        f"{mag:.12e}",
                        f"{db:.6f}",
                        f"{deg:.6f}",
                    ]
                )
            writer.writerow(row)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run a standalone SPICE .cir netlist using KiCad 10.0 ngspice.dll."
    )
    parser.add_argument("cir_file", type=Path, help="Path to standalone SPICE .cir netlist")
    parser.add_argument("--out-csv", type=Path, default=None, help="Optional CSV output path")
    parser.add_argument(
        "--vecs",
        type=str,
        default=None,
        help="Comma-separated list of SPICE vectors to export (e.g. 'v(out),i(v1)'). Default: auto-detect all.",
    )
    parser.add_argument(
        "--ngspice-dll",
        type=Path,
        default=None,
        help=f"Path to ngspice.dll (default: NGSPICE_DLL env var or {DEFAULT_NGSPICE_DLL})",
    )
    parser.add_argument("--verbose", action="store_true", help="Print full ngspice log to stdout")
    args = parser.parse_args(argv)

    vec_list: list[str] | None = None
    if args.vecs:
        vec_list = [v.strip() for v in args.vecs.split(",") if v.strip()]

    try:
        freqs, vecs, log_text = run_ac_netlist(
            args.cir_file,
            vectors=vec_list,
            ngspice_dll=args.ngspice_dll,
        )
    except NgSpiceError as exc:
        print(f"NGSPICE ERROR: {exc}", file=sys.stderr)
        if args.verbose and exc.log:
            print("--- ngspice log ---", file=sys.stderr)
            print(exc.log, file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"UNEXPECTED ERROR: {exc}", file=sys.stderr)
        return 1

    if args.out_csv is not None:
        write_ac_csv(args.out_csv, freqs, vecs)

    if args.verbose:
        print(log_text)

    print(
        f"OK: {args.cir_file} | points={len(freqs)} "
        f"({freqs[0]:.6g} Hz .. {freqs[-1]:.6g} Hz) | "
        f"vectors={len(vecs)} ({', '.join(vecs.keys())})"
        + (f" | csv={args.out_csv}" if args.out_csv else "")
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
