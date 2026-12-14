"""Cold reconstruction of the selected LISN line and limiter. All sources synthetic."""

import csv
import itertools
import os
from pathlib import Path

from spice import np, sim

d = Path(os.environ["R5_RUN"])


def rx(isat):
    return f"""C1rx rf a 100n
C3rx rf a 100n
C2rx a pi 100n
C4rx a pi 100n
R3rx pi 0 68.1
R4rx pi y 154
R5rx y 0 68.1
R1rx rf 0 1Meg
R2rx y 0 1Meg
D1a a 0 bat
D1b 0 a bat
D2a a 0 bat
D2b 0 a bat
C3d a 0 1p
Rrx y 0 50
.model bat D(is={isat}n N=1.02 Rs=6 Cjo=0.3p)
"""


def cw(db, isat):
    peak = 2 * np.sqrt(2 * 50 * 0.001 * 10 ** (db / 10))
    net = f"""Vrf gen 0 SIN(0 {peak} 10Meg)
Rs gen rf 50
{rx(isat)}
.tran .4n 6u 0 .4n
"""
    t, out = sim(net, "time v(y)")
    assert t[-1] >= 5.999e-6
    a = np.linspace(4e-6, 6e-6, 5000, endpoint=False)
    v = np.interp(a, t, out)
    return 10 * np.log10(np.mean(v**2) / 50 * 1000), np.max(abs(v))


def netlist(mode, load, v, c, tf):
    rail = []
    for k in ("p", "n"):
        x = "v" if k == "p" else "0"
        if mode == 50:
            for i in range(3):
                b = k + str(i)
                rail += [f"L{k}{i} {x} {b} 15u", f"R{k}{i} {x} {b} 180"]
                x = b
        rail += [
            f"L{k}7 {x} {k}7 2.5u",
            f"R{k}7 {x} {k}7 1000",
            f"L{k}8 {k}7 {k}8 2.5u",
            f"C{k}1 {k}8 {k}tap 2.2u",
            f"R{k}35 {k}tap {k}line 4.7",
            f"R{k}36 {k}line 0 620",
            f"C{k}trim {k}line 0 5.6p",
        ]
    strings = "\n".join(rail)
    return f"""Vs v 0 {v}
{strings}
Idut p8 n8 PWL(0 {load} 1u {load} {1 + tf}u 0)
Cdut p8 n8 {c}u
R31 nline 0 49.9
R25 pline r 0.001
R28 r rf 0.001
D13a rf 0 bav
D13b 0 rf bav
.model bav D(is=2n N=1.8 Rs=2 Cjo=1.5p)
{rx(90)}
.tran 20n 200u 0 20n
"""


def step(mode, load, v, c, tf):
    net = netlist(mode, load, v, c, tf)
    t, p, n, y, rf, cn = sim(net, "time v(p8) v(n8) v(y) v(rf) v(ptap)")
    assert t[-1] > 199.9e-6
    return [np.min(p - n), np.max(p - n), np.max(abs(y)), np.max(abs(rf)), np.max(abs(p - cn))]


if __name__ == "__main__":
    with (d / "cw.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["available_dBm", "BAT_Is_nA", "load_total_dBm", "load_Vpk"])
        for a, b in itertools.product([-30, -10, -5, -3, 0, 3, 10, 20], [45, 90, 180]):
            w.writerow([a, b, *np.round(cw(a, b), 5)])
    with (d / "step.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "range_uH",
                "load_A",
                "source_V",
                "C_uF",
                "fall_us",
                "diff_min_V",
                "diff_max_V",
                "after05_Vpk",
                "at_J5_Vpk",
                "C10_abs_Vpk",
            ]
        )
        for args in itertools.product([5, 50], [0.5, 2.5], [24, 60], [0.1, 1, 10], [1, 10]):
            w.writerow([*args, *np.round(step(*args), 5)])
    (d / "test_case.cir").write_text(
        "R5 step\n" + netlist(50, 0.5, 24, 1, 1) + ".end\n", encoding="ascii"
    )
