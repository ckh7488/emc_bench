"""Run from the checkout root. Keep CAD exports and compiled files outside the design tree."""

import csv
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    root = here.parents[1]
    os.chdir(root)
    (root / "temp").mkdir(exist_ok=True)
    d = Path(tempfile.mkdtemp(prefix="r5_direct_", dir=root / "temp"))
    print(d, flush=True)
    os.environ["R5_RUN"] = str(d)
    os.environ["PYTHONUTF8"] = "1"
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    k = Path(os.environ.get("KICAD_BIN", "C:/Program Files/KiCad/10.0/bin"))
    package = root / "hw/bench_r5/quote/archive/EMC_RFQ_13.zip"
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    print("ZIP SHA256", digest)

    def execute(log, *args):
        with (d / (log + ".txt")).open("wb") as out:
            proc = subprocess.run(args, stdout=out, stderr=subprocess.STDOUT, check=False)
        if proc.returncode:
            raise RuntimeError(f"{log} failed. Inspect {out.name}")
        print(log, "done", flush=True)

    execute("kicad", k / "python.exe", here / "export.py")
    for name in ("replot", "metal", "mount", "geometry", "diagram", "trace", "pose", "transient"):
        execute(name, sys.executable, here / (name + ".py"))
    metal = (d / "metal.txt").read_text(encoding="utf8").splitlines()
    assert len(metal) == 12
    for line in metal:
        assert "bad [] opens []" in line and "missing-ring 0 zones delta {}" in line, line
        code = line.split()[0]
        bridge = {"01_LISN": "[['/GND', '/SUP_NEG']]"}
        bridge.update({k: "[['/PICKUP', 'GND']]" for k in ("12_H20", "13_H10", "14_H05")})
        assert f"bridged {bridge.get(code, '[]')} " in line, line
    replot = (d / "replot.txt").read_text(encoding="utf8").splitlines()
    assert len(replot)==12 and all("Counter()" in line and line.endswith(" []") for line in replot)
    assert sum(int(line.split()[-2]) for line in replot) == 122
    with (d / "gaps.csv").open() as stream:
        gaps = list(csv.DictReader(stream))
    for code, count, minimum in [("01_LISN", 7, 0.60), ("16_AMP", 6, 0.20)]:
        distances = [float(r["planar_distance_mm"]) for r in gaps if r["board"] == code]
        assert len(distances) == count and min(distances) >= minimum, (code, distances)
    mount = (d / "mount.txt").read_text(encoding="utf8").splitlines()
    assert mount[-1]=="total 269 94 723 openings 719 SMA 25"
    assert all("via [] overhang {}" in line for line in mount[:-1])
    ctrl = root / "hw/bench_r5/preamp/control"
    if shutil.which("cl"):
        execute(
            "compile",
            "cl",
            "/nologo",
            "/std:c11",
            "/W4",
            "/I" + str(ctrl),
            str(ctrl / "amp.c"),
            str(here / "events.c"),
            "/Fo" + str(d) + "\\",
            "/Fe:" + str(d / "events.exe"),
        )
        execute("events", d / "events.exe")
        cases=(d / "events.txt").read_text(encoding="utf8").split("# ")[1:]
        assert len(cases)==6
        for i in (1,2,4,5):
            assert cases[i].strip().splitlines()[-1].split()[1:3]==["TRIP","0000"]
        assert cases[3].strip().splitlines()[-1].split()[1:3]==["RELAY_OFF","1110"]
    else:
        print("MSVC not on PATH. Control replay skipped.")
    assert hashlib.sha256(package.read_bytes()).hexdigest() == digest
    print("Inspect the event, DRC, fit and network reports in", d)
