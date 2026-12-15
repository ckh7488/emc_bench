"""Reconcile orderable R5 parts to the existing circuits. Small signal, no hardware access."""
import argparse
from hashlib import sha256
import io
from pathlib import Path
import sys
from urllib.request import urlopen
from zipfile import ZipFile

from bom import H, Q, catalog, rows, write, require, check

sys.path[:0] = [str(H / f) for f in ("lisn/M23", "isn", "preamp/analysis")]
import model as lisn
import numpy as np
from network import ext, db, par
import r1
from verify_link import get_s, path

S = H / "limiter/RX_M42/S.csv"
GALI = "https://www.minicircuits.com/pages/s-params/GALI-74+_S2P.zip"
S2P = {64: "0ab1ae91c7b72bda9d69510d9fd02287e4bc72afbc273dcf0a938d549802d424",
       80: "a49e7b95f87c86da73884180501bd8ef3510e20a8009451cd1909382724353f0"}
PARTS = catalog()
RESULT = []


class Assembly:
    def __init__(self, board):
        self.board = board
        self.mpn = {r["Ref"]: r["MPN"] for r in rows(Q / board / "assembly.csv")
                    if r["Method"] in ("SMT", "HAND")}

    def expect(self, refs, mpn):
        for ref in refs.split():
            require(self.mpn[ref] == mpn, self.board, ref, "review model for", self.mpn[ref])

    def value(self, ref, unit="ohm"):
        p = PARTS[self.mpn[ref]]
        require(p["Unit"] == unit, self.board, ref, p)
        return float(p["Nominal"])

    def add(self, case, parameter, value, unit="ohm"):
        require(np.isfinite(value), self.board, case, parameter)
        ratio = 10**(value/20) if unit == "dB" else None
        RESULT.append(dict(Board=self.board, Case=case, Parameter=parameter,
                           Value=f"{value:.6f}", Unit=unit,
                           Voltage_ratio="" if ratio is None else f"{ratio:.6f}"))


def receiver():
    b = Assembly("05_RX")
    b.expect("D1 D2", "BAT1504WH6327XTSA1")
    b.expect("D3", "NUP2114UCMR6T1G")
    b.expect("C1 C2 C3 C4", "GRM31C5C2A104JA01L")
    b.expect("J1 J2", "142-0701-851")
    for file, digest in [(S, "20ea70e94446a6be1ed94b9b7af6bf5791d7a74aaf19da2267e13acf6588e640"),
                         (S.with_name("RX4.lib"), "0b85d07c5eee757dc94845bd0e9b383f8bdc428e13e6a94fa17fb065d4227b8d")]:
        require(sha256(file.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == digest,
                "review the M4.2 network and its S parameters together", file)
    values = {t[0]: t[-1] for t in map(str.split, S.with_name("RX4.lib").read_text().splitlines()) if t}
    for i in range(1, 5):
        ref = f"C{i}"
        require(values[ref] == f"{b.value(ref, 'nF'):g}n", ref)
    for i in range(1, 6):
        ref = f"R{i}"
        require(b.value(ref) == float(values[ref].replace("Meg", "e6")), ref)
    a, r, c = (b.value(k) for k in ("R3", "R4", "R5"))
    # Matched 50-ohm source and load. The S file also includes the diodes, board and blocking caps.
    z = par(c, 50.)
    zin = par(a, z+r)
    b.add("pad_only", "Zin", zin)
    b.add("pad_only", "S21", db(2*zin/(50+zin)*z/(z+r)), "dB")
    f, sr, si, tr, ti, ur, ui = np.loadtxt(S, delimiter=",", skiprows=1).T
    require(np.array_equal(f, lisn.old.F), "frequency grid")
    g, t, u = sr+1j*si, tr+1j*ti, ur+1j*ui
    b.add("0.15-108MHz", "S21_min", db(t).min(), "dB")
    b.add("0.15-108MHz", "S21_max", db(t).max(), "dB")
    return f, g, t, u


def pickup(rx):
    b = Assembly("01_LISN")
    b.expect("C10 C11", "C3216X7S2A225K160AB")
    b.expect("L1 L2 L3 L4 L5 L6", "SER2918H-153KL")
    b.expect("R2", "35212K0FT")
    require(b.value("R2") == 2000 and b.value("C6", "uF") == 10, "01 DC network")
    require(b.value("R35") == b.value("R37") and b.value("R36") == b.value("R38"), "01 pickup")
    f, g, t, u = rx
    response = {0: (.02*(1-g)/(1+g), t/(1+g))}
    # TDK chart, approximate ordinate changes. Only C10 sees the positive operating bias.
    for v, name, group, c6 in [(24, "24V_est", "paths", 6.), (60, "bias60_est", "supply", 3.)]:
        factor = 1+np.interp(v, [16, 25, 50, 65], [-.15, -.33, -.65, -.75])
        cp = b.value("C10", "uF")*1000*factor
        b.add(f"{v}V", "C10_est", cp/1000, "uF")
        net = lisn.network(cp=cp, cn=b.value("C11", "uF")*1000, mag=b.value("L1", "uH")/15,
                            rs=b.value("R35")/4.7, rp=b.value("R36")/620,
                            add_p=b.value("C14", "pF"), add_n=b.value("C15", "pF"))
        results = list(lisn.evaluate(net, name, group, c6, 0, response, True))
        for mode in (5, 50):
            case = f"{v}V_{mode}uH"
            direct = [r for r in results if r["uH"] == mode and r["mode"] in ("+", "-")]
            j5 = [r for r in direct if r["end"] == "J5_50R"]
            require(len(j5) == 4 and len(direct) == 12, "direct LISN ports")
            b.add(case, "max_abs_Z_error_all_loads", max(r["max_Z_pct"] for r in direct), "%")
            b.add(case, "J5_transfer_min_to_30MHz", -max(r["loss_to_30_dB"] for r in j5), "dB")
            if mode == 5:
                b.add(case, "J5_transfer_min_above_30MHz", -max(r["loss_above_30_dB"] for r in j5), "dB")


def isn(k):
    b = Assembly(f"02_ISN{k}")
    b.expect(" ".join(f"L{i}" for i in range(1, k+1)), "744272222")
    b.expect("T1 T2 T3", "T60004-L2030-W676")
    b.expect("L51", "1206CS-101XGRC" if k == 2 else "1206CS-121XGRC")
    cfg = {}
    for name, base, unit in [("Rd", "R1", "ohm"), ("Rm", "R3", "ohm"),
                             ("Cd", "C1", "nF"), ("Cm", "C3", "nF")]:
        pins = "1236" if k == 2 else "12345678"
        b.expect(" ".join(base+i for i in pins), b.mpn[base+"1"])
        cfg[name] = b.value(base+"1", unit)
    # Ls and Co also contain winding and mounting estimates. Do not add the parts twice.
    cfg.update(Rt=b.value("R51"), Ct=b.value("C51", "pF"),
               Ls=112+b.value("L51", "nH"), Co=4+b.value("C52", "pF"))
    ref = rows(H / "isn/M42/nominal.csv")
    g, t = get_s(S)
    for cable in (0., .46):
        case = f"M4_{cable:.2f}m"
        zload, h = path(g, t, cable)
        metrics = r1.metrics(k, "WE4", Rs=zload, **cfg)
        old = next(x for x in ref if x["model"] == "WE4" and int(x["pairs"]) == k and x["load"] == case)
        for key, idx, unit in [("Zmin_ohm", 0, "ohm"), ("Zmax_ohm", 1, "ohm"),
                               ("absphase_deg", 2, "deg"), ("lossmin_dB", 3, "dB"),
                               ("lossmax_dB", 4, "dB"), ("iso30_dB", 12, "dB")]:
            require(abs(float(old[key])-metrics[idx]) < 1e-5, b.board, case, key, "review nominal.csv")
            if unit == "dB":
                b.add(case, {3:"transfer_max", 4:"transfer_min", 12:"leakage_30MHz"}[idx], -metrics[idx], unit)
            else:
                b.add(case, key.split("_")[0], metrics[idx], unit)


def fixtures():
    b = Assembly("07_PAD")
    for offset in (0, 4):
        r1, r2, r3, r4 = [b.value(f"R{i+offset}") for i in range(1, 5)]
        rs, rp = par(r1, r2), par(r3, r4)
        b.add(f"R{1+offset}-R{4+offset}", "Zin_50_load", rs+par(rp, 50))
        b.add(f"R{1+offset}-R{4+offset}", "Zout_150_source", par(rs+150, rp))
    b = Assembly("08_OSL")
    for ref, x in [("J7", b.value("R1")), ("J9", b.value("R2")), ("J8", b.value("R5")),
                   ("J3", par(b.value("R3"), b.value("R4")))]:
        b.add(ref, "load", x)
    a, c, d = (par(b.value(f"R{i}"), b.value(f"R{i+1}")) for i in (6, 8, 10))
    b.add("star", "Zin_both_50", a+par(c+50, d+50))
    b = Assembly("09_COIL")
    b.add("TP7", "load", par(b.value("R1"), b.value("R2")))


def legacy_probes():
    for code in ("12_H20", "13_H10", "14_H05", "15_E"):
        Assembly(code).expect("J1", "142-0701-851")


def chip(archive, mhz, current):
    samples = []
    for ma, digest in S2P.items():
        data = archive.read(f"GALI-74+___{ma}mA___Plus25degC.S2P")
        require(sha256(data).hexdigest() == digest and b"# MHz S DB R 50" in data,
                "review new Mini-Circuits data", ma)
        a = np.loadtxt(io.BytesIO(data), comments=("!", "#"))
        freq = a[:, 0]
        require(freq.min() <= min(mhz) and freq.max() >= max(mhz) and np.all(np.diff(freq) > 0),
                "GALI-74+ range")
        s = 10**(a[:, 1::2]/20)*np.exp(1j*np.deg2rad(a[:, 2::2]))
        samples.append(np.array([np.interp(mhz, freq, t) for t in s.T]))
    require(64 <= current <= 80, "bias outside interpolation")
    return samples[0] + (current-64)/16*(samples[1]-samples[0])


def cascade(x, y):
    # Touchstone order S11, S21, S12, S22. Retain both directions of a nonreciprocal amplifier.
    a, b, c, d = x
    e, f, g, h = y
    z = 1-d*e
    return a+c*e*b/z, f*b/z, c*g/z, h+f*d*g/z


def reciprocal(s):
    return s[0], s[1], s[1], s[2]


def amp(rx, local):
    b = Assembly("16_AMP")
    for ref, mpn in [("U8", "GALI-74+"), ("C28 C29", "C0805C104K5RACTU"),
                     ("K1 K2", "1462051-2"), ("L4", "744777924"), ("L5", "B82422A1103K100"),
                     ("L6", "1206CS-471XGRC"), ("L7", "1206CS-270XGRC"),
                     ("L8", "744760033A"), ("L9", "744760027A"), ("J2 J3", "142-0701-851")]:
        b.expect(ref, mpn)
    require(b.value("C28", "nF") == 100 and b.value("L4", "uH") == 470
            and b.value("L5", "uH") == 10 and b.value("L6", "nH") == 470, "bias or block model")
    opts = dict(l9=b.value("L9", "nH"), match=b.value("L8", "nH"), match_dcr=.08,
                eq=(b.value("R34"), b.value("L7", "nH")), trim=(b.value("R35"), b.value("C32", "pF")),
                rv=b.value("R30"), rd1=b.value("R31"), rd2=b.value("R32"), rb=b.value("R33"))
    # Approximate magnitude and ESR from KEMET p.2, in ohms. Above resonance the reactance is positive.
    mhz = np.array([50, 100, 108, 200, 300, 500, 700, 900, 1000], dtype=float)
    mag = np.array([.058, .19, .21, .42, .67, 1.18, 1.70, 2.36, 2.76])
    esr = np.array([.025, .035, .037, .055, .075, .12, .20, .31, .37])
    z = esr + 1j*np.sqrt(mag**2-esr**2)
    if local:
        data = local.read_bytes()
    else:
        with urlopen(GALI, timeout=30) as stream:
            data = stream.read()
    with ZipFile(io.BytesIO(data)) as archive:
        gali = chip(archive, mhz, 75.67)

    def compute(**kwargs):
        a, out, byp, _ = ext(mhz, **opts, **kwargs)
        return cascade(cascade(reciprocal(a), gali), reciprocal(out)), reciprocal(byp)

    baseline, _ = compute()
    updated, bypass = compute(block_z=z)
    high_l5, _ = compute(block_z=z, l5_dcr=1.60)
    high_l9, _ = compute(block_z=z, l9_dcr=.08)
    f, g, t, u = rx
    valid = (mhz*1e6 >= f[0]) & (mhz*1e6 <= f[-1])
    idx = np.searchsorted(f, mhz[valid]*1e6)
    require(np.array_equal(f[idx], mhz[valid]*1e6), "05 grid")

    def joined(net):
        return cascade([v[valid] for v in net], (g[idx], t[idx], t[idx], u[idx]))[1]

    chain, byp = joined(updated), joined(bypass)
    for i, freq in enumerate(mhz):
        case = f"{freq:g}MHz"
        for key, s in [("AMP_generic_cap", baseline[1]), ("AMP_KEMET", updated[1]),
                       ("cap_change", updated[1]/baseline[1]), ("BYP", bypass[1]),
                       ("L5_DCR_change", high_l5[1]/updated[1]), ("L9_DCR_change", high_l9[1]/updated[1])]:
            b.add(case, key, db(s[i]), "dB")
        if valid[i]:
            j = valid[:i].sum()
            b.add(case, "AMP_with_05", db(chain[j]), "dB")
            b.add(case, "BYP_with_05", db(byp[j]), "dB")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", action="store_true", help="check the archived 13-board model including the preamp")
    parser.add_argument("--gali", type=Path, help="original Mini-Circuits S2P ZIP for offline use")
    parser.add_argument("--check", action="store_true", help="compare to the checked-in calculation")
    args = parser.parse_args()
    if args.gali and not args.legacy:
        parser.error("--gali requires --legacy")
    check()
    rx = receiver()
    if args.legacy:
        legacy_probes()
        amp(rx, args.gali)
    for k in (2, 4):
        isn(k)
    fixtures()
    pickup(rx)
    output = Q / "model_results.csv"
    if args.legacy:
        output = Q / "archive/model_results_13.csv"
    else:
        require({r["Board"] for r in RESULT} == {r["code"] for r in rows(Q / "scope.csv")}, "model scope")
    if args.check or args.legacy:
        require(rows(output) == RESULT, "review differences in", output.name)
    else:
        write(output, RESULT)
    print(len(RESULT), "calculated values. No physical measurements.")


if __name__ == "__main__":
    main()
