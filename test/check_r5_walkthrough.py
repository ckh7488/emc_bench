"""Check the operating sheets against the R5 PCB pads and hand-assembly data.

This checks connectivity with the stated contacts closed. It cannot measure
isolation, contact travel, RF behaviour, pulse withstand or actual continuity.
"""
import csv
import re
import runpy
import unittest
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HW = ROOT / "hw/bench_r5"
CAD = runpy.run_path(str(HW / "isn/check_assembly.py"))
GUIDE = (ROOT / "doc/EMC_Map.html").read_text(encoding="utf8").split("const desk=(()=>{")[1]


def read(file):
    with (HW / file).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


@lru_cache(None)
def board(code):
    ledger = "quote/archive/CAD_checks_13.csv" if code in {"12","13","14","15","16"} else "CAD_checks.csv"
    row, = [r for r in read(ledger) if r["ID"] == code]
    tree = CAD["sexp"]((HW / row["PCB"]).read_text(encoding="utf8"))
    return {CAD["props"](f)["Reference"]: f for f in CAD["allof"](tree, "footprint")}


def pin(code, ref):
    item, number = ref.split(".")
    return CAD["net"](board(code)[item], number)


def flags(code, ref):
    return CAD["get"](board(code)[ref], "attr")


def connected(edges, start):
    nodes = {start}
    while True:
        size = len(nodes)
        for a, b in edges:
            if a in nodes or b in nodes:
                nodes.update((a, b))
        if len(nodes) == size:
            return nodes


class Walkthrough(unittest.TestCase):
    def nets(self, code, pins, expected):
        self.assertEqual([pin(code, p) for p in pins.split()], expected.split(), (code, pins))

    def test_01_power(self):
        self.nets("01", "J1.1 J1.2 J2.1 J2.2", "SUP_POS SUP_NEG SUP_POS SUP_NEG")
        self.nets("01", "J3.1 J3.2 J4.1 J4.2", "EUT_POS EUT_NEG EUT_POS EUT_NEG")
        self.nets("01", "NT1.1 NT1.2 J5.2", "SUP_NEG GND GND")
        self.assertIn("1,2", CAD["get"](board("01")["NT1"], "net_tie_pad_groups"))
        self.nets("01", "F1.1 F1.2 Q1.3 Q1.2 C7.1 C7.3 C8.1 C8.3",
                  "SUP_POS FUSED FUSED PROT_POS PROT_POS FIL_POS SUP_NEG FIL_NEG")
        parts = {r["ref"]: r["method"] for r in read("lisn/M24/assembly.csv")}
        hand = {ref for ref in board("01") if "dnp" in flags("01", ref) and parts[ref] == "HAND"}
        self.assertEqual(hand, {"L7", "L8", "L9", "L10"})
        for rail, first, last, link in (("POS", 1, 7, 1), ("NEG", 4, 9, 2)):
            chain = [f"L{i}" for i in (first, first+1, first+2, last, last+1)]
            edges = [(pin("01", r+".1"), pin("01", r+".2")) for r in chain]
            self.assertEqual(edges[0][0], "FIL_"+rail)
            self.assertEqual(edges[-1][1], "EUT_"+rail)
            self.assertEqual([e[1] for e in edges[:-1]], [e[0] for e in edges[1:]])
            self.assertEqual(tuple(pin("01", f"JP{link}.{i}") for i in (1, 2)),
                             (edges[0][0], edges[2][1]))
            # The intended current path excludes the 1 kΩ damping resistors.
            for i in (3, 4):
                self.assertNotIn("EUT_"+rail, connected(edges[:i]+edges[i+1:], "FIL_"+rail))

    def test_01_selectors(self):
        self.nets("01", "J20.1 J20.2 D80.2 D80.1", "IND_IN IND_0V IND_IN IND_5V")
        self.nets("01", "JP4.1 T1.6 JP4.2 T1.4", "HYB_B HYB_B HYB_A HYB_A")
        self.nets("01", "R25.1 R25.2 R28.1 R28.2 J5.1", "RF_BUS RF_PAD_IN RF_PAD_IN RF_OUT RF_OUT")
        contacts = lambda ref, a, b: (pin("01", f"{ref}.{a}"), pin("01", f"{ref}.{b}"))
        leds = {}
        for i in range(81, 87):
            self.nets("01", f"R{i}.2 D{i}.2 D{i}.1", f"IND_A{i} IND_A{i} IND_0V")
            leds[i] = pin("01", f"R{i}.1")
        modes = (("+선", "RF_LINE_P", "RF_LINE_N", "R31"),
                 ("−선", "RF_LINE_N", "RF_LINE_P", "R30"),
                 ("CM 합", "RF_CM", "RF_DM", "R24"),
                 ("DM 차", "RF_DM", "RF_CM", "R21"))
        for i, (mode, selected, other, term) in enumerate(modes):
            # Read bridge pairs from the actual printable table.
            row, = re.findall(r"'" + re.escape(mode) + r"\|([^']+)'", GUIDE)
            gray, red, lamp, load = row.split("|")
            self.assertEqual(load, term)
            rf, a, b, c, d = re.fullmatch(r"(JP[56]) (\d)–(\d), (\d)–(\d)", red).groups()
            links = [contacts(rf, a, b), contacts(rf, c, d)]
            self.assertEqual(connected(links, "RF_BUS"), {"RF_BUS", selected})
            self.assertEqual(connected(links, other), {other, pin("01", term+".1")})
            self.assertEqual(pin("01", term+".2"), "GND")
            self.assertEqual(CAD["props"](board("01")[term])["Value"], "49R9")
            if i >= 2:
                self.nets("01", "JP5.2 JP5.4", "RF_LINE_P RF_LINE_N")
                self.assertIn("JP4.1과 JP5.2를 잇고 JP4.2와 JP5.4", GUIDE)
            sel, a, b = re.fullmatch(r"(JP1[67]) (\d)–(\d)", lamp).groups()
            for j, (l, r) in enumerate((("JP10", "JP12"), ("JP11", "JP13"))):
                self.assertIn(l+"과 "+r, GUIDE)
                aux = [contacts(k, 1, 2) for k in (l, r, gray.split()[-1])]
                aux.append(contacts(sel, a, b))
                live = connected(aux, "IND_5V")
                self.assertEqual({k for k, net in leds.items() if net in live}, {81+j, 83+i})
                self.assertTrue(all(n.startswith("IND_") for n in live))

    def test_02_windings_and_switch(self):
        for count in (2, 4):
            code = f"02-{count}P"
            rows = read(f"isn/ISN_{count}P/winding.csv")
            self.assertEqual(len(rows), 2*count)
            for r in rows:
                n = r["line"]
                for end, contact in (("RJ", "J"), ("TB", "B")):
                    for side, xf in (("EUT", "T1"), ("AE", "T3")):
                        endpoint = r[end+" "+side]
                        self.assertEqual(pin(code, endpoint), pin(code, xf+"."+contact+n))
                        self.assertEqual("dnp" in flags(code, endpoint.split(".")[0]), end=="TB")
                for left, right in (("T1.P"+n,"T2.I"+n), ("T2.O"+n,r["CMC in"]),
                                    (r["CMC out"],"T3.P"+n)):
                    self.assertEqual(pin(code, left), pin(code, right))
                self.assertEqual(r["CMC in"].split(".")[0], r["CMC out"].split(".")[0])
            pairs = ["·".join(r["line"] for r in rows if int(r["pair"]) == i) or "미연결"
                     for i in range(1, 5)]
            self.assertIn(f"'{count}P|" + "|".join(pairs) + "'", GUIDE)
            active = {int(r["line"]) for r in rows}
            for jack, prefix in (("J1", "E"), ("J5", "A")):
                for n in range(1, 9):
                    net = pin(code, f"{jack}.{n}")
                    if n in active:
                        self.assertEqual(net, prefix+str(n))
                    else:
                        self.assertTrue(net.startswith("unconnected-"))
            for j, prefix, numbers in [(2, "EB", "6321"), (6, "AB", "6321"),
                                       (3, "EB", "8754"), (7, "AB", "8754")]:
                if count == 2 and j in (3, 7):
                    self.assertNotIn(f"J{j}", board(code))
                    continue
                self.assertEqual([pin(code, f"J{j}.{i}") for i in range(1,5)], [prefix+n for n in numbers])
            self.nets(code, "J1.SH J4.1 J5.SH J8.1 J10.1 J10.2", "ES ES GND GND RF GND")
            self.nets(code, "J20.1 J20.2 R52.1 R52.2", "IND_IN IND0 DUMMY GND")
            for j in ("J4", "J8"):
                self.assertTrue(pin(code, j+".2").startswith("unconnected-"))
            self.nets(code, "SW1.2 SW1.5 SW1.8", "RF DUMMY IND5")
            self.nets(code, "SW1.3 SW1.6 SW1.9 R82.1 D82.2 R82.2", "DAT SH DLED DLED AN1 AN1")
            self.nets(code, "SW1.1 SW1.4 SW1.7 R83.1 D83.2 R83.2", "SH DAT SLED SLED AN2 AN2")

    def test_05_lisn_isn(self):
        self.assertIn("01 J5 → 05A J1, 05A J2 → 정격 50 Ω 시험 부하", GUIDE)
        self.assertIn("J10 → 05B J1, 05B J2 → 독립 정격 50 Ω 시험 부하", GUIDE)
        code = "05A+05B"
        self.nets(code, "J1.1 J1.2 J2.1 J2.2", "IN_SMA GND RF_OUT GND")
        for ref in ("C1","C3"):
            self.nets(code, ref+".1 "+ref+".2", "IN_SMA RF_CLAMP")
        for ref in ("C2","C4"):
            self.nets(code, ref+".1 "+ref+".2", "RF_CLAMP PAD_IN")
        self.nets(code, "R3.1 R3.2 R4.1 R4.2 R5.1 R5.2", "PAD_IN GND PAD_IN RF_OUT RF_OUT GND")
        for ref in ("D1","D2"):
            self.nets(code, ref+".1 "+ref+".2 "+ref+".3", "GND GND RF_CLAMP")

    def test_archived_16(self):
        self.nets("16","J4.1 J4.2 J4.3 J4.4", "V33 SWDIO SWCLK GND")
        self.nets("16","U1.10 U1.11 U1.12 U1.13", "ADC_9V ADC_POST ADC_BOOST ADC_VBUS")
        self.nets("16", "J2.1 K1.6 K1.20 K2.20 K2.6 J3.1",
                  "PROBE PROBE BYPASS BYPASS RECEIVER RECEIVER")
        self.nets("16", "K1.14 L9.1 K2.14 R35.2 C32.2", "AMP_IN AMP_IN RF_EQ RF_EQ RF_EQ")
        self.nets("16", "J1.A1 J1.B1 J2.2 J3.2 J1.SH R3.1 R3.2", "GND GND GND GND SHIELD SHIELD GND")
        self.nets("16", "K1.11 K2.11 U2.16 U2.1 U1.18 U1.20 R7.1 D1.2",
                  "K_SINK K_SINK K_SINK RLY_EN RLY_EN STAT_LED STAT_LED LED_A")
        self.nets("16", "TP5.1 TP4.1 TP2.1 TP3.1", "V5 BOOST V9 POST")
        self.assertFalse(set(board("16")) & {"D3","D4","R36","R37","R38","R39"})

    def test_07_to_09(self):
        for i, label in enumerate("AB"):
            self.nets("07", f"J{1+2*i}.1 J{2+2*i}.1", f"{label}_150 {label}_50")
            for j in (1, 2):
                r = j+4*i
                self.nets("07", f"R{r}.1 R{r}.2 R{r+2}.1 R{r+2}.2",
                          f"{label}_150 {label}_50 {label}_50 GND")
        self.nets("08", "J1.1 J2.1 J8.1 J9.1 J10.1 J10.2", "BAN_SIG "*5+"GND")
        self.nets("08", "J8.2 R5.1 J9.2 R2.1", "CAL_50_NODE CAL_50_NODE CAL_150_NODE CAL_150_NODE")
        for n in range(1, 9):
            self.assertEqual(pin("08", f"J4.{n}"), pin("08","J6.1"))
        self.nets("08", "J4.SH J5.1 J5.2", "RJ45_SH RJ45_SH GND")
        self.nets("09", "J1.1 J3.1 J2.1 J3.2 TP8.1 TP9.1",
                  "DUT_P1 DUT_P1 DUT_P2 DUT_P2 CAL_THRU CAL_THRU")

    def test_archived_probes(self):
        for code in ("12", "13", "14"):
            self.nets(code, "J1.1 NT1.1 NT1.2 J1.2", "PICKUP PICKUP GND GND")
            self.assertEqual(CAD["get"](board(code)["NT1"], "net_tie_pad_groups")[1].replace(" ", ""), "1,2")
        self.nets("15", "J1.1 TP1.1 J1.2", "PICKUP PICKUP GND")
        self.assertNotIn("NT1", board("15"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
