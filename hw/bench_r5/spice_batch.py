"""Run ngspice in the background. A Windows GUI build can pop up even in batch mode."""
import os
from pathlib import Path
import shutil
import subprocess


def _console_exe(path):
    # PE subsystem 3 is a console executable. CREATE_NO_WINDOW cannot hide a GUI build.
    try:
        with path.open("rb") as stream:
            if stream.read(2) != b"MZ":
                return False
            stream.seek(0x3C)
            header = int.from_bytes(stream.read(4), "little")
            stream.seek(header)
            if stream.read(4) != b"PE\x00\x00":
                return False
            stream.seek(header + 24 + 68)
            return stream.read(2) == b"\x03\x00"
    except OSError:
        return False


def _executable():
    explicit = os.environ.get("NGSPICE")
    if os.name != "nt":
        return explicit or "ngspice"
    for name in ([explicit] if explicit else ["ngspice_con", "ngspice"]):
        resolved = shutil.which(name)
        if not resolved:
            continue
        exe = Path(resolved).resolve()
        if _console_exe(exe):
            return str(exe)
        sibling = exe.with_name("ngspice_con.exe")
        if _console_exe(sibling):
            return str(sibling)
    raise FileNotFoundError("Set NGSPICE to ngspice_con.exe or add its directory to PATH.")


def run_spice(*args, cwd, **kwargs):
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    return subprocess.run([_executable(), *args], cwd=cwd, stdin=subprocess.DEVNULL, **kwargs)
