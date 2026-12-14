"""Offline consistency tests. No hardware access, no writes to the project."""
import csv
import hashlib
import io
import json
import math
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "hw" / "bench_r5"
Q = R / "quote"
RX = R / "limiter" / "Checks"


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Review(unittest.TestCase):
    def test_cad_reports_match_boards(self):
        results = rows(R / "CAD_checks.csv")
        self.assertEqual(len(results), 12)
        self.assertEqual({x["PCB"] for x in results},
                         {p.relative_to(R).as_posix() for p in R.rglob("*.kicad_pcb")})
        for x in results:
            board = R / x["PCB"]
            with self.subTest(board=x["ID"]):
                self.assertEqual(digest(board), x["PCB_SHA256"])
                self.assertEqual(digest(board.with_suffix(".kicad_sch")), x["Schematic_SHA256"])
                for key in ("ERC", "DRC", "Unconnected", "Schematic_parity"):
                    self.assertEqual(int(x[key]), 0, key)
                self.assertEqual(int(x["Qty"]), 2 if x["ID"] == "05A+05B" else 1)
        self.assertEqual(sum(int(x["Qty"]) for x in results), 13)

    def test_lisn_and_isn_use_same_receiver(self):
        lisn = R / "lisn"
        for name, sha in json.loads((lisn / "checksums.json").read_bytes()).items():
            path = (RX if name in ("S.csv", "RX4.lib") else lisn) / name
            self.assertEqual(digest(path), sha, name)
        self.assertEqual(len(rows(lisn / "tone.csv")), 40)
        self.assertEqual(len(rows(lisn / "transient.csv")), 192)
        self.assertEqual(len(rows(lisn / "refined.csv")), 9)
        isn = R / "isn"
        for item in rows(isn / "results/inputs.csv"):
            path = (RX if item["file"] == "S.csv" else isn) / item["file"]
            self.assertEqual(digest(path), item["sha256"], item["file"])
        # Nominal limiter and two cable lengths only. Sensitivity cases stay separate.
        data = rows(isn / "results/stress.csv")
        for pair in ("2", "4"):
            for load in ("M4_0.00m", "M4_0.46m"):
                matches = [x for x in data if x["pairs"] == pair and x["load"] == load]
                self.assertEqual(len(matches), 1)
                self.assertEqual([int(matches[0][k]) for k in ("n_cases", "main_ok", "both_ok")],
                                 [1920, 1920, 1920], (pair, load))

    def test_limiter_and_preamp(self):
        points = rows(RX / "S.csv")
        self.assertEqual(len(points), 10786)
        self.assertEqual([int(points[i]["Hz"]) for i in (0, -1)], [150000, 108000000])
        loss = [-20 * math.log10(math.hypot(float(x["S21_re"]), float(x["S21_im"])))
                for x in points]
        self.assertEqual((round(min(loss), 3), round(max(loss), 3)), (0.011, 0.060))
        a = R / "preamp/analysis"
        self.assertEqual(digest(RX / "RX4.lib"), digest(a / "RX4.lib"))
        self.assertEqual([x for x in points if int(x["Hz"]) in (50000000, 100000000)],
                         rows(a / "M4_50_100.csv"))
        parts = {x["ref"]: x["mpn_candidate"] for x in rows(R / "preamp/BOM.csv")}
        self.assertEqual(len(parts), 103)
        for ref in ("R37", "R39"):
            self.assertEqual(parts[ref], "RC0805FR-0723R7L")
        self.assertEqual(parts["D1"], "LTST-C150KRKT")
        self.assertEqual(len(rows(a / "gain.csv")), 7)
        self.assertEqual(len(rows(a / "large.csv")), 664)
        self.assertEqual(len(rows(a / "coordination.csv")), 192)
        self.assertEqual(len(rows(RX / "CW_50.csv")), 238)
        self.assertEqual(len(rows(RX / "fault_paths.csv")), 128)
        self.assertEqual(len(rows(RX / "fuse_screen.csv")), 72)

    def test_jigs_and_probes(self):
        self.assertEqual({x["board"] for x in rows(R / "auxiliary/model.csv")}, {"07","08","09"})
        probes = rows(R / "probes/inspection.csv")
        self.assertEqual({x["probe"] for x in probes}, {"H20-1", "H10-1", "H05-1", "E-1"})
        for x in probes:
            self.assertEqual(x["probe"], x["QR_decoded"])
            self.assertEqual(x["DC_expected"], "open" if x["probe"] == "E-1" else "short")
            self.assertGreater(float(x["body_edge_mm"]), 0)
            for key in ("ERC", "DRC", "unconnected", "parity"):
                self.assertEqual(x[key], "0")

    def test_quote_contents(self):
        scope = rows(Q / "scope.csv")
        self.assertEqual(len(scope), 12)
        self.assertEqual({x["PCB_SHA256"] for x in scope},
                         {x["PCB_SHA256"] for x in rows(R / "CAD_checks.csv")})
        boards = placements = flashes = 0
        with ZipFile(Q / "EMC_RFQ_13.zip") as outer:
            self.assertIsNone(outer.testzip())
            base = "EMC_RFQ_13/"
            allowed = {base + "00_RFQ.md", base + "index.csv"}
            self.assertEqual(outer.read(base + "00_RFQ.md"), (Q / "RFQ.md").read_bytes())
            index = list(csv.DictReader(io.StringIO(outer.read(base + "index.csv").decode("utf-8-sig"))))
            self.assertEqual(len(index), len(scope))
            for rec, idx in zip(scope, index):
                self.assertEqual(idx, {key: rec[key] for key in idx})
                code = rec["code"]
                qty, n = int(rec["qty"]), int(rec["SMT_per_board"])
                self.assertEqual(qty, 2 if code == "05_RX" else 1)
                boards += qty
                folder = base + code + "/"
                zpath = folder + code + "_PCB.zip"
                allowed.add(zpath)
                with ZipFile(io.BytesIO(outer.read(zpath))) as pcb:
                    self.assertIsNone(pcb.testzip())
                    gerbers = {s for s in pcb.namelist() if s.endswith(".gbr")}
                    job, = [s for s in pcb.namelist() if s.endswith(".gbrjob")]
                    self.assertEqual({f["Path"] for f in json.loads(pcb.read(job))["FilesAttributes"]}, gerbers)
                    self.assertEqual(len(gerbers), int(rec["layers"]) + 5, code)
                    self.assertTrue(any(s.endswith("-PTH.drl") for s in pcb.namelist()))
                smt = {x["Ref"]: x["MPN"] for x in rows(Q / code / "assembly.csv") if x["Method"] == "SMT"}
                self.assertEqual(len(smt), n, code)
                if not n:
                    continue
                for fn in ("SMT_BOM.csv", "SMT_POS.csv"):
                    allowed.add(folder + fn)
                    self.assertEqual(outer.read(folder + fn), (Q / code / fn).read_bytes())
                bom, pos = rows(Q / code / "SMT_BOM.csv"), rows(Q / code / "SMT_POS.csv")
                self.assertEqual(len(pos), n)
                self.assertEqual(len(bom), int(rec["nMPN_per_board"]))
                self.assertEqual(sum(int(x["Quantity"]) for x in bom), n)
                for x in bom:
                    self.assertEqual(len(x["References"].split()), int(x["Quantity"]))
                self.assertEqual({ref: x["Manufacturer_Part_Number"] for x in bom
                                  for ref in x["References"].split()}, smt)
                self.assertEqual({x["Ref"]: x["MPN"] for x in pos if x["Side"] == "top"}, smt)
                fname = folder + code + "_SMT_F_Paste.gbr"
                allowed.add(fname)
                paste = outer.read(fname).decode()
                self.assertEqual(set(re.findall(r"%TO\.[CP],([^,*%]+)", paste)), set(smt))
                self.assertEqual(paste.count("D03*"), int(rec["paste_pads"]))
                placements += n * qty
                flashes += paste.count("D03*") * qty
            self.assertCountEqual(outer.namelist(), sorted(allowed))
        self.assertEqual((boards, placements, flashes), (13, 259, 709))

    def test_control_host(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "amp_test"
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                            "amp.c", "test.c", "-o", str(exe)], cwd=R / "preamp/control", check=True)
            subprocess.run([str(exe)], check=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
