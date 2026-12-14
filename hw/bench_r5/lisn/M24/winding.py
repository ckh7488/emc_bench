"""Check the first 01 air coil against the M2.4 network. See ../ORDER.md.

Reuses the existing 05A S-parameters. No SPICE runs, file writes or hardware I/O.
"""
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "M23"))
import model
from model import np


def estimate(diameter_mm, turns, length_mm):
    # Wheeler (2), then Medhurst Table V for the two winding aspect ratios.
    r = diameter_mm / 2
    uh = (r * turns)**2 / (25.4 * (9*r + 10*length_mm))
    aspect = length_mm / diameter_mm
    if not 1 <= aspect <= 3:
        raise ValueError("Outside the excerpt of Table V")
    h = np.interp(aspect, [1, 1.5, 2, 2.5, 3], [.46, .47, .50, .56, .61])
    pf = h * diameter_mm / 10
    mhz = 1000 / (2 * math.pi * math.sqrt(uh * pf))
    print(f"D={diameter_mm:g} mm, N={turns:g}, span={length_mm:g} mm "
          f"-> {uh:.4f} uH, {pf:.4f} pF, {mhz:.2f} MHz (estimate)")
    return uh, pf


def check(uh, pf, ohm):
    path = HERE.parents[1] / "limiter/RX_M42/S.csv"
    f, sr, si, tr, ti, *_ = np.loadtxt(path, delimiter=",", skiprows=1).T
    assert np.array_equal(f, model.old.F)
    s11 = sr + 1j*si
    rx = {0: (.02*(1-s11)/(1+s11), (tr+1j*ti)/(1+s11))}
    for name, group, c6, tol, options in model.cases():
        if name not in ("24V_est", "bias60_est"):
            continue
        net = model.network(add_p=5.6, add_n=5.6, **options)
        net[group] = [p for p in net[group] if p["code"][2] in ("+", "-")]
        # The two bias models can reference different branch indices.
        for ref in ("L7", "L8", "L9", "L10"):
            coils = [b for b in net["branches"] if b[:2] == [ref+"_1", ref+"_2"]]
            assert coils and all((b[3] > 0) != (b[4] > 0) for b in coils)
            for b in coils:
                b[2:] = [ohm, 1000*uh, 0] if b[3] else [0, 0, pf]
        rows = list(model.evaluate(net, name, group, c6, tol, rx, True))
        for mode in (5, 50):
            results = [x for x in rows if x["uH"] == mode]
            assert len(results) == 12  # 2 lines x 2 EUT connectors x 3 loads
            z = max(x["max_Z_pct"] for x in results)
            print(f"{name}, {mode} uH: max |Z| error {z:.4f}%")
            for x in results:
                if x["status"] != "PASS":
                    raise ValueError(x)


if __name__ == "__main__":
    estimate(21.5, 16, 30)
    check(*estimate(11, 25.5, 26.65), ohm=.02687)
