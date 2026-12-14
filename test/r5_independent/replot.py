import collections
import concurrent.futures as c
import difflib
import json
import os
import subprocess as sp
from pathlib import Path

d = Path(os.environ["R5_RUN"])
k = Path(os.environ.get("KICAD_BIN", "C:/Program Files/KiCad/10.0/bin")) / "kicad-cli.exe"


def norm(p):
    return [
        l
        for l in p.read_text(encoding="utf-8").splitlines()
        if l
        and "GenerationSoftware" not in l
        and "CreationDate" not in l
        and not ("date " in l and ("KiCad" in l or "Kicad" in l))
    ]


def audit(src):
    dr = src.parents[1]
    out = src.parent / "new"
    out.mkdir(exist_ok=True)

    def invoke(*args):
        r = sp.run([k, *args], capture_output=True, check=False)
        if r.returncode:
            raise RuntimeError(r.stdout, r.stderr)

    invoke(
        "pcb",
        "drc",
        "--refill-zones",
        "--schematic-parity",
        "--all-track-errors",
        "--format",
        "json",
        "--severity-all",
        "-o",
        out / "pcb.json",
        src,
    )
    invoke(
        "sch",
        "erc",
        "--format",
        "json",
        "--severity-all",
        "-o",
        out / "sch.json",
        src.with_suffix(".kicad_sch"),
    )
    erc = json.loads((out / "sch.json").read_bytes())
    drc = json.loads((out / "pcb.json").read_bytes())
    v = (
        [e for s in erc["sheets"] for e in s["violations"]]
        + drc["violations"]
        + drc["unconnected_items"]
        + drc["schematic_parity"]
    )
    layers = "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts"
    if any(dr.glob("*-In1_Cu.gbr")):
        layers += ",In1.Cu,In2.Cu"
    invoke(
        "pcb",
        "export",
        "gerbers",
        "--subtract-soldermask",
        "--check-zones",
        "--no-protel-ext",
        "--layers",
        layers,
        "-o",
        out,
        src,
    )
    invoke("pcb", "export", "drill", "--excellon-separate-th", "-o", out, src)
    a, b = 0, []
    for g in sorted(list(dr.glob("*.gbr")) + list(dr.glob("*.drl"))):
        alt = out / g.name
        if not alt.exists():
            b.append("missing " + g.name)
            continue
        n, m = norm(g), norm(alt)
        if n != m:
            b.append(g.name[len(src.stem) :])
            delta = list(difflib.unified_diff(n, m, n=1))[:32]
            (out / (g.name + ".diff")).write_text("\n".join(delta), encoding="utf8")
        else:
            a += 1
    print(
        dr.name,
        src.parent.name,
        collections.Counter((e["type"], e["severity"]) for e in v),
        a,
        b,
        flush=True,
    )


with c.ThreadPoolExecutor(3) as pool:
    list(pool.map(audit, d.glob("*/*/*.kicad_pcb")))
