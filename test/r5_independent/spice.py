import ctypes as ct
import os
from pathlib import Path

import numpy as np

lib = Path(os.environ.get("KICAD_BIN", "C:/Program Files/KiCad/10.0/bin"))
cookie = os.add_dll_directory(str(lib))
sp = ct.CDLL(str(lib / "ngspice.dll"))


class Vec(ct.Structure):
    _fields_ = [
        ("name", ct.c_char_p),
        ("type", ct.c_int),
        ("flags", ct.c_short),
        ("real", ct.POINTER(ct.c_double)),
        ("imag", ct.c_void_p),
        ("length", ct.c_int),
    ]


@ct.CFUNCTYPE(ct.c_int, ct.c_char_p, ct.c_int, ct.c_void_p)
def char(s, n, v):
    if s.startswith(b"stderr"):
        print(s.decode(errors="replace"))
    return 0


sp.ngGet_Vec_Info.restype = ct.POINTER(Vec)
sp.ngSpice_Init(char, None, None, None, None, None, None)


def sim(circuit, names):
    lines = ["Isolated run"] + circuit.strip().splitlines() + [".end"]
    buf = (ct.c_char_p * (len(lines) + 1))(*(l.encode("ascii") for l in lines))
    sp.ngSpice_Command(b"destroy all")
    assert sp.ngSpice_Circ(buf) == 0
    assert sp.ngSpice_Command(b"run") == 0

    def get(key):
        v = sp.ngGet_Vec_Info(key.encode("ascii")).contents
        return np.ctypeslib.as_array(v.real, shape=(v.length,)).copy()

    return [get(n) for n in names.split()]


if __name__ == "__main__":
    w, y = sim("V1 p 0 2\nR1 p x 1k\nR2 x 0 1k\n.tran 10n 5u", "time v(x)")
    print(w[-1], y[-1])
