"""Run from the checkout root. Keep CAD exports and compiled files outside the design tree."""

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
    package = root / "hw/bench_r5/quote/EMC_RFQ_13.zip"
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    print("ZIP SHA256", digest)

    def execute(log, *args):
        with (d / (log + ".txt")).open("wb") as out:
            proc = subprocess.run(args, stdout=out, stderr=subprocess.STDOUT, check=False)
        if proc.returncode:
            raise RuntimeError(f"{log} failed. Inspect {out.name}")
        print(log, "done", flush=True)

    execute("kicad", k / "python.exe", here / "export.py")
    for name in ("replot", "metal", "mount", "geometry", "trace", "pose", "transient"):
        execute(name, sys.executable, here / (name + ".py"))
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
    else:
        print("MSVC not on PATH. Control replay skipped.")
    assert hashlib.sha256(package.read_bytes()).hexdigest() == digest
    print("Inspect the event, DRC, fit and network reports in", d)
