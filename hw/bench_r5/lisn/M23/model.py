"""M2.3 on retained M2.2a copper. Offline only, no instrument access."""
from pathlib import Path
from itertools import product
import copy
import csv
import os
import sys

os.environ["OPENBLAS_NUM_THREADS"] = "1"
HERE = Path(__file__).resolve().parent
PARENT = HERE.parent
sys.path.insert(0, str(PARENT))
import replay as old
import numpy as np

BASE = old.DATA
RX = (PARENT.parent / "limiter/Checks/RX4.lib").read_text(encoding="utf-8")
OUT = HERE / "results"
LINK = .025  # nominal resistance assumed for each 0 ohm jumper
EXPECTED = {
    "C6": ("10u / 100 V", "C5750X7S2A106K230KB"),
    "C10 C11": ("2u2 / 100 V", "C3216X7S2A225K160AB"),
    "R25 R28": ("0R", "RC1206JR-070RL"),
    "R26 R27 R29": ("DNP", ""),
    "R35 R37": ("4R7", "CRCW12064R70FKEAHP"),
    "R36 R38": ("620R", "RC1206FR-07620RL"),
}


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def save(name, data):
    OUT.mkdir(exist_ok=True, parents=True)
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(data[0]), lineterminator="\n")
        w.writeheader()
        for row in data:
            w.writerow({k: round(float(v), 7) if isinstance(v, (float, np.floating)) else v
                        for k, v in row.items()})


def rx_models():
    # The two 100 nF parallel pairs in 05A are initially checked against its own S file.
    old.SUB = "RX4"
    response = {}
    for tol in [0, -1, 1]:
        lib = RX
        for i in range(1, 5):
            lib = lib.replace(f" c{i} 100n", f" c{i} {100 + tol*5}n")
        old.RX = lib
        response[tol] = old.rx_response()
    old.RX = RX
    f, sr, si, tr, ti, *_ = np.loadtxt(
        PARENT.parent / "limiter/Checks/S.csv", delimiter=",", skiprows=1).T
    q = sr + 1j*si
    y, h = response[0]
    assert np.array_equal(f, old.F)
    assert max(abs(y - .02*(1-q)/(1+q))) < 1e-7
    assert max(abs(h - (tr+1j*ti)/(1+q))) < 1e-6
    return response


def loads(f, response, tol=0):
    yield "J5_50R", np.full(f.size, .02), np.ones(f.size)
    ix = np.searchsorted(old.F, f)
    assert np.array_equal(old.F[ix], f)
    y, h = (v[ix] for v in response[tol])
    yield "05A", y, h
    th = 2j*np.pi*f*5e-9
    d = np.cosh(th) + 50*y*np.sinh(th)
    yield "05A_5ns", (y*np.cosh(th) + .02*np.sinh(th))/d, h/d


def network(cp=1450, cn=2200, mag=1, air=1, rs=1, rp=1, link=LINK,
            trace=1, plane=1, clamp=3, add_p=0, add_n=0, spread=None):
    """Capacitances at operating bias, in nF. Retain the original reference impedance."""
    data = copy.deepcopy(BASE)
    spread = spread or {}
    seen = set()
    for branch in data["branches"]:
        a, b, r, l, c = branch
        ref = a.split("_")[0]
        if ref in {"R25","R28","R26","R27","R29","R35","R37","R36","R38"} and r >= 20:
            seen.add(ref)
            if ref in {"R26","R27","R29"}:
                # Keep the existing fringing branch and PCB pads, remove the resistor.
                branch[2:] = [0, 0, .06]
            elif ref in {"R25","R28"}:
                branch[2] = link
            elif ref in {"R35","R37"}:
                branch[2] = 4.7*rs*spread.get(ref, 1)
            else:
                branch[2] = 620*rp*spread.get(ref, 1)
        elif ref in ("C10","C11") and c == 100000:
            branch[4] = (cp if ref == "C10" else cn)*1000
            seen.add(ref)
        elif ref.startswith("L") and l in (15000, 2500):
            branch[3] *= (mag if l == 15000 else air)*spread.get(ref, 1)
        elif ref.startswith("L") and b.endswith("_2") and 0 < c < 1:
            branch[4] /= air*spread.get(ref, 1)
        elif ref.startswith("R") and r in (180, 1000, 49.9):
            branch[2] *= spread.get(ref, 1)
        elif a == "D13_3" and c == 3:
            branch[4] = clamp
        elif 0 < r < .1 and l and not c and not ref.startswith("L"):
            branch[3] *= trace
        elif b == "0" and not l and 0 < c < 4:
            branch[4] *= plane
    assert seen == set("C10 C11 R25 R26 R27 R28 R29 R35 R36 R37 R38".split())
    # Replay each biased feed model with the 5 uH link pair closed as well.
    links = {}
    for i,(a,b,r,l,c) in enumerate(BASE["branches"]):
        if a in ("JP1_1","JP2_1") and b==a[:-1]+"2" and r==.02 and l==9:
            links[a] = i
    assert len(links)==2
    for src in list(data["supply"]):
        p=copy.deepcopy(src)
        assert p["code"][0]==50
        p["code"][0]=5
        for j,k in enumerate(p["rlc"]):
            a,b,r,l,c=data["branches"][k]
            if a in links and b==a[:-1]+"2" and c==1:
                p["rlc"][j]=links[a]
        assert set(links.values()).issubset(p["rlc"])
        data["supply"].append(p)
    for i, value in enumerate((add_p, add_n)):
        if value:
            for p in data["paths"] + data["supply"]:
                p["rlc"].append(len(data["branches"]))
            data["branches"].append([f"C{14+i}_1", "0", .05, 2.4, value])
    return data


def cases():
    # No probability weights. The captured supply models already contain the L shifts.
    yield "24V_est", "paths", 6., 0, {}
    yield "zero_bias", "paths", 10., 0, dict(cp=2200)
    yield "bias60_est", "supply", 3., 0, dict(cp=550)
    yield "filter_stress", "supply", 1.2, -1, dict(cp=350)
    yield "both_low_C", "paths", 1.2, -1, dict(cp=350, cn=350)
    for s in (-1, 1):
        # This is a sensitivity test, not a manufacturing tolerance.
        yield "geometry"+str(s), "paths", 3., 0, dict(
            trace=1+.15*s, plane=1-.15*s, clamp=1.2 if s>0 else 4, cp=550)
    for pf in (11.4,12,12.6):
        yield f"trim_{pf}p", "paths", 3., 0, dict(
            trace=1.15, plane=.85, clamp=1.2, cp=550, add_p=pf, add_n=pf)
    for x in product((-1, 1), repeat=6):
        a, b, c, d, e, h = x
        name = "end_"+"".join("H" if k>0 else "L" for k in x)
        yield name, "paths", 1.2 if c<0 else 11, h, dict(
            mag=1+a*.1, air=1+b*.1, cp=350 if c<0 else 2420, cn=1980 if c<0 else 2420,
            rs=1+d*.01, rp=1+e*.01, link=.05 if d>0 else .001)
    rng = np.random.default_rng(2301)
    for i in range(24):
        spread = {f"L{j}": 1+.1*rng.choice([-1, 1]) for j in range(1,11)}
        spread.update({f"R{j}": 1+.01*rng.choice([-1, 1]) for j in range(13,39)})
        yield f"mix_{i:02d}", "paths", 3., (-1,1)[i%2], dict(
            cp=(350,1450,2420)[i%3], cn=(1980,2420)[i%2], spread=spread)


def evaluate(data, name, group, c6, tol, response, dense, samples=None):
    old.DATA = data
    for p in data[group]:
        u, j, mode = p["code"]
        if group == "supply" and p["baseline"]["case"] != name:
            continue
        direct = mode in ("+", "-")
        if not direct and name not in ("24V_est", "zero_bias"):
            continue
        f = old.F[old.F <= (108e6 if u==5 else 30e6)]
        if not dense:
            f = np.unique(np.r_[f[:86], f[85::25], 30e6, f[-1]])
        Y = old.reduce_lisn(p, f, 0, c6)
        for end, y, h in loads(f, response, tol):
            loss, mag, ph, iso, sep = old.chain(Y, y, h, f, mode, u)
            assert np.isfinite(loss).all() and np.isfinite(mag+ph)
            if direct:
                assert np.isfinite(iso).all()
            else:
                assert np.isfinite(sep).all()
            key = dict(case=name, uH=u, terminal=j, mode=mode, end=end)
            if samples is not None:
                for freq in (.15, .25, .5, 1, 10, 30, 30.01, 50, 80, 100, 108):
                    if freq*1e6 > f[-1]:
                        continue
                    i = np.searchsorted(f, freq*1e6)
                    samples.append(dict(**key, MHz=freq, loss_dB=loss[i],
                                        separation_dB="" if direct else sep[i]))
            lo = loss[f<=30e6].max()
            hi = loss[f>30e6].max() if u==5 else ""
            # Loss is tested only at J5. Loaded Z and isolation guard the real receiver path.
            ok = mag<=20 and (u==5 or (ph<=11.5 and iso.min()>=40)) if direct else None
            if direct and end=="J5_50R":
                ok = ok and lo<=1 and (u==50 or hi<=2)
            yield dict(**key, points=len(f), C6_eff_uF=c6, RX_C_pct=tol*5,
                       loss_min_dB=loss.min(), loss_to_30_dB=lo, loss_above_30_dB=hi,
                       max_Z_pct=mag, max_phase_deg=ph,
                       iso_dB=iso.min() if direct and u==50 else "",
                       min_sep_dB="" if direct else sep.min(),
                       status=("PASS" if ok else "FAIL") if direct else "DIAG")


def sweep():
    models = rx_models()
    results, samples = [], []
    for name, group, c6, tol, opts in cases():
        results.extend(evaluate(network(**opts), name, group, c6, tol, models, True,
                                samples if name=="24V_est" else None))
    save("ac.csv", results)
    save("samples.csv", samples)
    for tag in ("24V_est", "zero_bias", "bias60_est", "filter_stress", "both_low_C",
                "end_", "mix_", "geometry-1", "geometry1", "trim_"):
        rr = [q for q in results if q["case"].startswith(tag) and q["status"]!="DIAG"]
        print(tag, "rows",len(rr), "fail",sum(q["status"]=="FAIL" for q in rr),
              "Z", round(max(q["max_Z_pct"] for q in rr),3),
              "phase50",round(max(q["max_phase_deg"] for q in rr if q["uH"]==50),3),
              "iso50",round(min(q["iso_dB"] for q in rr if q["uH"]==50),3))
    return results


if __name__ == "__main__":
    sweep()

