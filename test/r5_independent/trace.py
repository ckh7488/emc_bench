"""Replay switch settings on islands reconstructed from the delivered copper."""

import csv
import itertools
import math
import os
from pathlib import Path

import networkx as nx

d = Path(os.environ["R5_RUN"])
pads = {}
for r in csv.DictReader((d / "metal.csv").open(encoding="utf-8")):
    pads.setdefault(r["code"], {}).setdefault(r["ref"] + "." + r["pin"], set()).add(int(r["island"]))
assert all(len(v) == 1 for board in pads.values() for v in board.values())


def select(code):
    global p
    p = {name: next(iter(nums)) for name, nums in pads[code].items()}


def same(*seq):
    assert len({p[s] for s in seq}) == 1, seq


def ends(ref, a, b):
    assert {p[ref + ".1"], p[ref + ".2"]} == {p[a], p[b]}, (ref, a, b)


def link(g, a, b, r=0):
    g.add_edge(p[a], p[b], weight=r)


def close(g, pairs):
    for a, b in pairs:
        link(g, a, b)


def through(g, ref):
    link(g, ref + ".1", ref + ".2")


def conn(g, a, b):
    return nx.has_path(g, p[a], p[b])


def par(*rr):
    return 1 / sum(1 / r for r in rr)


def net():
    g = nx.Graph()
    g.add_nodes_from(p.values())
    return g


select("01_LISN")
same("J1.1", "J2.1", "F1.1")
same("J1.2", "J2.2", "C8.1", "J5.2", "NT1.1", "NT1.2")
same("F1.2", "Q1.3", "U1.2", "U1.4", "U1.5")
same("U1.1", "Q1.1", "D4.1")
same("Q1.2", "C7.1", "R2.1")
same("R2.2", "U1.8")
same("J3.1", "J4.1", "C10.1")
same("J3.2", "J4.2", "C11.1")
g = net()
through(g, "F1")
close(g, [("Q1.3", "Q1.2"), ("C7.1", "C7.3"), ("C8.1", "C8.3")])
for j in range(1, 11):
    link(g, f"L{j}.1", f"L{j}.2", 15 if j <= 6 else 2.5)
for a, b in itertools.product([False, True], repeat=2):
    w = g.copy()
    if a:
        through(w, "JP1")
    if b:
        through(w, "JP2")
    assert not conn(w, "J2.1", "J2.2")
    assert not conn(w, "J4.1", "J4.2")
    for k, s in [(1, a), (2, b)]:
        assert nx.shortest_path_length(w, p[f"J2.{k}"], p[f"J4.{k}"], weight="weight") == (
            5 if s else 50
        )
        assert not conn(w, "J20.2", f"J4.{k}")
for s in (5, 50):
    for mode in ("+", "-", "CM", "DM"):
        w = net()
        for h in [10, 12] if s == 5 else [11, 13]:
            through(w, "JP" + str(h))
        same("J20.1", "D80.2")
        link(w, "D80.2", "D80.1")
        mix = mode in ("CM", "DM")
        j, key, aux = ("JP6", "JP15", "JP17") if mix else ("JP5", "JP14", "JP16")
        if mix:
            close(w, [("JP5.2", "JP4.1"), ("JP5.4", "JP4.2")])
        through(w, key)
        left = mode in ("+", "CM")
        link(w, aux + ".2", aux + (".3" if left else ".1"))
        for a, b in [(2, 3), (4, 5)] if left else [(1, 2), (3, 4)]:
            link(w, j + "." + str(a), j + "." + str(b))
        assert conn(w, "R25.1", j + (".2" if left else ".4"))
        assert conn(
            w,
            j + (".4" if left else ".2"),
            ("R24.1" if left else "R21.1") if mix else ("R31.1" if left else "R30.1"),
        )
        if mix:
            assert conn(w, "R35.2", "T1.6") and conn(w, "R37.2", "T1.4")
            same("T1.5", "T2.4")
            same("T1.3", "R22.1")
            same("T2.3", "R19.1")
            same("T1.1", "T2.1", "T2.5", "J5.2")
        lamps = []
        for i in range(81, 87):
            same(f"R{i}.2", f"D{i}.2")
            same(f"D{i}.1", "J20.2")
            if conn(w, "J20.1", f"R{i}.1"):
                lamps.append(i)
        assert lamps == [81 if s == 5 else 82, {"+": 83, "-": 84, "CM": 85, "DM": 86}[mode]]
        assert not conn(w, "J20.1", "J5.2")
        assert not conn(w, "J20.1", "R25.1")
        assert not conn(w, "J20.1", "JP1.1")
        print("01", s, mode, "LED", lamps)
zin = .025 + .025 + par(68.1, 154 + par(68.1, 50))
print("01 matched direct RF link ohms", zin, "tap load", 4.7 + par(620, zin), "other", 4.7 + par(620, 49.9))
print("01 ideal CM or DM arm", 71.5 + par(71.5, zin))
for code, pattern in [("02_ISN2", "ISN_2P"), ("02_ISN4", "ISN_4P")]:
    select(code)
    recipe = list(
        csv.DictReader((Path("hw/bench_r5/isn") / pattern / "winding.csv").open(encoding="utf-8-sig"))
    )
    for alt, mode in itertools.product([0, 1], ["DATA", "SHIELD"]):
        w = net()
        for row in recipe:
            a, b, c, d1, e, f, h1, h2, i, j, k, l, m, n = row.values()
            close(
                w,
                [
                    ("T1." + e.split(" / ")[alt], "T1." + f),
                    ("T2." + h1, "T2." + h2),
                    ("T3." + k, "T3." + l.split(" / ")[alt]),
                ],
            )
            assert (i, j) in [(f"L{a}.1", f"L{a}.2"), (f"L{a}.4", f"L{a}.3")]
            link(w, i, j)
            same("T1." + f, "T2." + h1)
            same("T2." + h2, i)
            same(j, "T3." + k)
        for u in recipe:
            for v in recipe:
                assert conn(w, u[("RJ EUT", "TB EUT")[alt]], v[("RJ AE", "TB AE")[alt]]) == (
                    u["line"] == v["line"]
                )
            assert not conn(w, u[("RJ EUT", "TB EUT")[alt]], u[("TB AE", "RJ AE")[alt]])
        for x in [2, 5, 8]:
            link(w, f"SW1.{x}", f"SW1.{x + (1 if mode == 'DATA' else -1)}")
        same("J10.1", "SW1.2")
        same("J10.2", "J5.SH", "R52.2")
        assert not conn(w, "J1.SH", "J5.SH")
        data = mode == "DATA"
        assert conn(w, "J10.1", "L51.2" if data else "R54.2")
        assert conn(w, "R52.1", "R54.2" if data else "L51.2")
        assert not conn(w, "J10.1", "R52.1")
        assert conn(w, "D80.1", "R82.1") == data and conn(w, "D80.1", "R83.1") != data
        print(code, ("RJ", "TB")[alt], mode, len(recipe), "independent lines")
select("05_RX")
for a in ("C1", "C3"):
    ends(a, "J1.1", "D1.3")
for a in ("C2", "C4"):
    ends(a, "D1.3", "R4.1")
ends("R3", "R4.1", "J2.2")
ends("R5", "R4.2", "J2.2")
same("R4.2", "J2.1")
assert len({p[k] for k in ("J1.1", "J2.1", "R4.1", "D1.3", "J2.2")}) == 5
same("D1.3", "D2.3", "D3.1")
same("D1.1", "D1.2", "D2.1", "D2.2", "D3.2", "J1.2", "J2.2")
assert len({p[k] for k in ("J1.1", "J2.1", "D1.3", "J2.2")}) == 4
ends("R1", "J1.1", "J1.2")
ends("R2", "J2.1", "J1.2")
print("05 DC blocked, two 200 nF banks, shunt diodes, output PI pad, shells bonded")
select("07_PAD")
for a, b, k in [("J1", "J2", 0), ("J3", "J4", 4)]:
    for i in [1, 2]:
        ends("R" + str(i + k), a + ".1", b + ".1")
    for i in [3, 4]:
        ends("R" + str(i + k), b + ".1", b + ".2")
same("J1.2", "J2.2", "J3.2", "J4.2")
assert len({p[f"J{j}.1"] for j in range(1, 5)}) == 4
rs, rp = par(150, 680), par(75, 330)
print(
    "07 150/50",
    rs + par(rp, 50),
    par(rs + 150, rp),
    -10 * math.log10(4 * 150 / 50 * (par(rp, 50) / (150 + rs + par(rp, 50))) ** 2),
)
select("08_OSL")
same("J6.1", *[f"J4.{i}" for i in range(1, 9)])
same("J4.SH", "J5.1")
same("J5.2", "J6.2")
same("J1.1", "J2.1", "J8.1", "J9.1", "J10.1")
same("J10.2", "J2.2")
for a, b in [("R1", "J7"), ("R2", "J9"), ("R3", "J3"), ("R4", "J3"), ("R5", "J8")]:
    ends(a, b + (".2" if b in ("J8", "J9") else ".1"), "J2.2")
for i in range(6):
    ends("R" + str(i + 6), "J" + str(11 + i // 2) + ".1", "R6.2")
print("08 all 8 short; 50/150 simultaneous", par(49.9, 150), "star input", 17.4 + par(67.4, 67.4))
select("09_COIL")
same("J1.1", "J3.1")
same("J2.1", "J3.2")
same("TP8.1", "TP9.1")
same("TP6.1", "J1.2", "J2.2")
for a in ["R1", "R2"]:
    ends(a, "TP7.1", "TP6.1")
assert len({p[f"TP{i}.1"] for i in (5, 6, 7, 8)} | {p["J3.1"], p["J3.2"]}) == 6
print("09 thru independent and two 100 ohm in parallel")
for name in ["12_H20", "13_H10", "14_H05", "15_E"]:
    select(name)
    assert (p["J1.1"] == p["J1.2"]) == (name != "15_E")
    if name == "15_E":
        same("J1.1", "TP1.1")
    print(name, "DC short", p["J1.1"] == p["J1.2"])
select("16_AMP")
same("J1.A1", "J2.2", "J3.2", "U8.2", "U8.4")
same("K1.1", "K2.1", "U2.9", "U5.1", "U4.1")
same("K1.11", "K2.11", "U2.16")
same("J2.1", "K1.6")
same("J3.1", "K2.6")
same("K1.20", "K2.20")
same("U1.18", "U2.1")
same("U1.19", "U5.3")
same("U1.21", "U2.2")
same("U1.22", "U7.1")
same("U6.3", "R15.2", "R16.1")
same("D2.1", "R15.1", "L3.1")
same("U7.4", "R18.2", "R19.1")
same("U7.3", "R18.1", "R30.1")
same("R19.2", "R20.1")
same("R16.2", "R20.2", "J1.A1")
same("L1.1", "J1.A7", "J1.B7")
same("L1.4", "U1.32")
same("L1.2", "J1.A6", "J1.B6")
same("L1.3", "U1.33")
for a, b in [("L9", "K1.14"), ("C28", "L9.2"), ("L8", "C29.2"), ("R35", "L8.2"), ("C32", "L8.2")]:
    same(a + ".1", b)
same("C28.2", "U8.1")
same("U8.3", "C29.1", "L6.2")
same("K2.14", "R35.2", "C32.2")
for f in (False, True):
    w = net()
    for k in ["K1", "K2"]:
        link(w, k + ".6", k + (".14" if f else ".20"))
    assert conn(w, "J2.1", "J3.1") != f
    assert conn(w, "J2.1", "L9.1") == f and conn(w, "J3.1", "R35.2") == f
    print("16 relay on", f, "bypass", not f)
print("16 DC targets", 1.227 * (1 + 71.5 / 10), 1.242 * (1 + (59 + 0.499) / 10))
