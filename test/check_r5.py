"""Offline consistency tests. No hardware access, no writes to the project."""
import csv
import hashlib
import io
import json
import math
import re
import shutil
import subprocess
import sys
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
        self.assertEqual({x["ID"] for x in results}, {"01","02-2P","02-4P","05A+05B","07","08","09"})
        self.assertEqual(len(results), 7)
        self.assertEqual(sum(int(x["Qty"]) for x in results), 8)
        history = rows(Q / "archive/CAD_checks_13.csv")
        self.assertEqual(len(history), 12)
        retired = [x for x in history if x["ID"] in {"12","13","14","15","16"}]
        self.assertEqual(len(retired), 5)
        checked = results + retired
        quoted = {x["PCB"] for x in checked}
        self.assertIn("lisn/M24/lisn_main.kicad_pcb", quoted)
        # The trial board is documented separately. No other unlisted board is expected.
        trial = "lisn/M23/lisn_main.kicad_pcb"
        self.assertNotIn(trial, quoted)
        self.assertEqual(quoted | {trial, "lisn/LISN_M22a/lisn_main.kicad_pcb", "limiter/RX_M4/RX_M4.kicad_pcb"}, {p.relative_to(R).as_posix() for p in R.rglob("*.kicad_pcb")})
        for x in checked:
            board = R / x["PCB"]
            with self.subTest(board=x["ID"]):
                self.assertEqual(digest(board), x["PCB_SHA256"])
                self.assertEqual(digest(board.with_suffix(".kicad_sch")), x["Schematic_SHA256"])
                for key in ("ERC", "DRC", "Unconnected", "Schematic_parity"):
                    self.assertEqual(int(x[key]), 0, key)
                self.assertEqual(int(x["Qty"]), 2 if x["ID"] == "05A+05B" else 1)

    def test_lisn_trial_is_separate(self):
        trial = R / "lisn/M23"
        self.assertNotIn(digest(trial / "lisn_main.kicad_pcb"), {x["PCB_SHA256"] for x in rows(Q / "scope.csv")})
        quoted = {x["Ref"]: x["Method"] for x in rows(Q / "01_LISN/assembly.csv")}
        candidate = {x["ref"]: x["method"] for x in rows(trial / "assembly.csv")}
        self.assertEqual((quoted["C6"], candidate["C6"]), ("SMT", "SMT"))
        for ref in ("C14", "C15"):
            self.assertEqual((quoted[ref], candidate[ref]), ("HAND", "DNP"))
        self.assertCountEqual([(x["ref"], x["trial_method"], float(x["nominal_pF"]))
                               for x in rows(trial / "trial_56.csv")],
                              [("C14", "HAND", 5.6), ("C15", "HAND", 5.6)])
        summary = {x["design"]: x for x in rows(trial / "results/joint_summary.csv") if x["group"] == "all"}
        for name in ("M23", "local56"):
            cases = rows(trial / f"results/joint_{name}.csv")
            self.assertEqual(len(cases), int(summary[name]["rows"]))
            self.assertEqual(sum(x["overall_ok"] == "0" for x in cases), int(summary[name]["joint_fails"]))
            self.assertAlmostEqual(max(float(x["Z"]) for x in cases if x["uH"] == "5"),
                                   float(summary[name]["Z5_pct"]), places=5)

        stress = rows(trial / "results/joint_stress.csv")
        worst = max(float(x["max_Z5_pct"]) for x in stress if x["design"] == "local56")
        self.assertAlmostEqual(worst, 21.4706579)
        self.assertEqual([round(float(summary[k]["Z5_pct"]),2) for k in ("M23","local56")],[26.13,15.60])

    def test_m24_m42_chain(self):
        cad = {x["ID"]:x["PCB"] for x in rows(R/"CAD_checks.csv")}
        self.assertEqual(cad["05A+05B"],"limiter/RX_M42/RX_M4.kicad_pcb")
        a = {r["Ref"]:r for r in rows(Q / "01_LISN/assembly.csv")}
        self.assertEqual(a["U1"]["MPN"],"LTC4359CS8#PBF")
        for ref in ("C14","C15"):
            self.assertEqual(a[ref]["Value"],"5p6")
        for ref in ("R26","R27","R29"):
            self.assertEqual(a[ref]["Method"],"DNP")
        pre = rows(Q/"16_AMP/assembly.csv")
        self.assertEqual({x["Ref"] for x in pre if x["Method"]=="HAND"},{"J2","J3","J4"})
        rx = {x["Ref"]:x["Value"] for x in rows(Q/"05_RX/assembly.csv")}
        self.assertEqual([rx[r] for r in ("R3","R4","R5")],["68R1","154R","68R1"])
        rr=R/"lisn/M24/results"
        data=rows(rr/"joint_local56.csv")
        self.assertEqual(len(data),3328)
        self.assertTrue(all(x["overall_ok"]=="1" and float(x["Z"])<=20 and float(x["J5max_dB"])<=1 for x in data))
        z=[max(float(x["Z"]) for x in data if x["uH"]==k) for k in ("5","50")]
        self.assertTrue(all(float(x["iso"])>=40 and float(x["phase"])<=11.5 for x in data if x["uH"]=="50"))
        self.assertTrue(all(float(x["J5high_dB"])<=2 for x in data if x["uH"]=="5"))
        stress=rows(rr/"joint_stress.csv")
        worst=max(float(x["max_Z5_pct"]) for x in stress if x["design"]=="local56")
        self.assertGreater(worst,20)
        self.assertEqual({x["series_pct"] for x in stress if x["design"] in ("trim33","trim82") and x["failures"]=="0"},{"-15","15"})
        for path in (ROOT/"spec/boards/01_LISN.md", ROOT/"spec/spec.md",R/"README.md",R/"lisn/README.md"):
            for n in (*z,worst):
                self.assertIn(f"{n:.2f}%",path.read_text(encoding="utf8"))
        rx42=R/"limiter/RX_M42"
        loss=[-20*math.log10(math.hypot(float(x["S21_re"]),float(x["S21_im"]))) for x in rows(rx42/"S.csv")]
        self.assertEqual((len(loss),round(min(loss),3),round(max(loss),3)), (10786,16.087,16.136))
        self.assertEqual(len(rows(rx42/"CW_50.csv")),238)
        self.assertEqual(digest(rx42/"S.csv"),rows(R/"isn/M42/inputs.csv")[0]["sha256"])
        for pair in ("2","4"):
            for key in ("M4_0.00m","M4_0.46m"):
                row, = [x for x in rows(R/"isn/M42/stress.csv") if x["pairs"]==pair and x["load"]==key]
                self.assertEqual([int(row[k]) for k in ("n_cases","main_ok","both_ok")], [1920]*3)
        checks=rows(rr/"pad_pulses.csv")
        self.assertEqual(len(checks),8)
        for l in ("5","50"):
            cases={int(x["pad_dB"]):x for x in checks if x["uH"]==l}
            self.assertLess(float(cases[16]["out_Vpk"]),float(cases[12]["out_Vpk"]))
            self.assertAlmostEqual(float(cases[16]["DUT_max_V"]),float(cases[12]["DUT_max_V"]),places=3)

    def test_matched_lisn_reference(self):
        folder = R / "lisn/comparison"
        data = {file.stem: rows(file) for file in (folder/"results").glob("*.csv")}
        self.assertEqual(sum(map(len, data.values())), 1230)
        # Compare cases with the same external network, not limits on a physical sensor.
        model_order = [("direct", "0")] + [(name, u) for name in ("Tek", "M24", "trial") for u in ("5","50")]
        scenarios = {}
        for group in ("grid", "current", "partial", "ramps"):
            for idx in range(0, len(data[group]), 7):
                block = data[group][idx:idx+7]
                self.assertEqual([(x["model"],x["uH"]) for x in block], model_order)
                for field in "V A C_uF edge_us side end event source wire_nH esr step_ns remaining_A".split():
                    self.assertEqual(len({x.get(field) for x in block}), 1, field)
                first = block[0]
                self.assertFalse(first["load_Vpk"])
                self.assertTrue(all(x["load_Vpk"] for x in block[1:]))
                self.assertTrue(all((x["V"]=="24") == bool(x["over_28p8_us"]) for x in block))
                case = tuple(first.get(k,"0") for k in "event V A remaining_A C_uF edge_us".split())
                self.assertNotIn(case, scenarios)
                scenarios[case] = block
        self.assertEqual(len(scenarios),108)
        stress = scenarios[("fall","24","2.5","0","0.1","1")]
        partial = scenarios[("fall","24","0.32","0.1","10","100")]
        self.assertEqual([round(float(stress[i]["peak_V"]),2) for i in (0,2,4,6)],
                         [25.81,77.39,71.72,28.14])
        self.assertEqual([round(float(partial[i]["peak_V"]),3) for i in (2,4)], [24.397,24.349])
        self.assertAlmostEqual(float(stress[4]["load_Vpk"]), .159, places=3)
        self.assertEqual({(x["side"],x["end"]) for x in data["rf"]},
                         {(side,end) for side in "+-" for end in ("50R","05A")})
        self.assertIn("1,230행", (folder/"README.md").read_text(encoding="utf8"))

    def test_selected_assembly_and_dynamic_envelope(self):
        results = R / "lisn/M24/results"
        events = rows(results / "edges.csv")
        self.assertEqual(len(events), 72)
        # Compare the operating release separately from the source ramp.
        for event, field, first, last in (("fall", "DUT_max_V", 71.90, 24.50),
                                         ("on", "DUT_max_V", 36.54, 24.28),
                                         ("off", "DUT_min_V", -12.60, -.35)):
            group = sorted((r for r in events if r["event"] == event and r["line"] == "+"
                            and r["uH"] == "50" and r["DUT_uF"] == ("0.1" if event == "fall" else "10")
                            and r["A"] == ("2.5" if event == "fall" else "0.32")),
                           key=lambda r: int(r["edge_us"]))
            self.assertEqual(len(group), 3)
            self.assertAlmostEqual(float(group[0][field]), first, places=2)
            self.assertAlmostEqual(float(group[-1][field]), last, places=2)
        # Retain the matched 16 + 05A comparison as a regression for the earlier model.
        stages = rows(R / "preamp/analysis/r54.csv")
        self.assertEqual([int(r["MHz"]) for r in stages], [30, 50, 100, 108])
        self.assertEqual(stages[0]["AMP_M42_dB"], "")
        for key, expected in [("AMP_M42_dB", 4.0649), ("BYP_M42_dB", -16.2038)]:
            self.assertAlmostEqual(float(stages[2][key]), expected, places=4)
        stress = rows(R / "isn/M42/shield.csv")
        for key in ("M4_0.00m_Rs", "M4_0.46m_Rs"):
            r, = [line for line in stress if line["load"] == key]
            self.assertEqual((r["n"], r["pass_Z"]), ("972", "972"))
            self.assertGreaterEqual(float(r["Zmin_ohm"]), 130)

    def test_windows_spice_console(self):
        import importlib.util
        import os
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("spice_batch", R / "spice_batch.py")
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            for name, subsystem in (("ngspice.exe", 2), ("ngspice_con.exe", 3)):
                # Synthetic PE headers only. The test launches no executable.
                data = bytearray(256)
                data[0:2] = b"MZ"
                data[60] = 80
                data[80:82] = b"PE"
                data[80 + 24 + 68] = subsystem
                (folder / name).write_bytes(data)
                self.assertEqual(runner._console_exe(folder / name), subsystem == 3)
            if os.name == "nt":
                with patch.dict(os.environ, {"NGSPICE": str(folder / "ngspice.exe")}), \
                        patch.object(subprocess, "run") as spawn:
                    runner.run_spice("-b", "deck.cir", cwd=folder)
                    self.assertEqual(Path(spawn.call_args.args[0][0]), folder / "ngspice_con.exe")
                    self.assertTrue(spawn.call_args.kwargs["creationflags"] & subprocess.CREATE_NO_WINDOW)
                    (folder / "ngspice_con.exe").unlink()
                    with self.assertRaises(FileNotFoundError):
                        runner.run_spice("-b", "deck.cir", cwd=folder)
                    spawn.assert_called_once()

    def test_evidence_index(self):
        results = rows(ROOT / "test/results_r5.csv")
        self.assertEqual(len({x["path_in_hw_bench_r5"] for x in results}), len(results))
        guide = (ROOT / "test/documents.md").read_text(encoding="utf-8")
        self.assertIn(f"결과표 {len(results)}개", guide)
        for x in results:
            path = R / x["path_in_hw_bench_r5"]
            with self.subTest(report=x["path_in_hw_bench_r5"]):
                self.assertEqual(digest(path), x["sha256"])
                self.assertEqual(len(rows(path)), int(x["data_rows"]))

        sources = {}
        inputs = rows(ROOT / "test/cases_r5.csv")
        self.assertEqual(len(inputs), len({x["id"] for x in inputs}))
        self.assertIn(f"{len(inputs):,}행", guide)
        for x in inputs:
            name = x["hw/bench_r5 아래 원본"]
            if name not in sources:
                sources[name] = rows(R / name)
            index = int(x["헤더 포함 행"]) - 2
            self.assertTrue(0 <= index < len(sources[name]), x["id"])
            record = sources[name][index]
            for pair in x["저장된 입력과 분류값"].split(" | "):
                key, value = pair.split("=", 1)
                self.assertEqual(record[key], value, (x["id"], name, key))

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
        self.assertEqual(len(parts), 97)
        self.assertTrue(parts.keys().isdisjoint({"R36", "R37", "R38", "R39", "D3", "D4"}))
        pcb = (R / "preamp/kicad/Preamp_GALI74.kicad_pcb").read_text(encoding="utf-8")
        self.assertNotRegex(pcb, r'\(gr_text\s+"(?:R3[6-9]|D[34])"')
        self.assertEqual(parts["D1"], "LTST-C150KRKT")
        self.assertEqual((parts["L7"], parts["L8"]), ("1206CS-270XGRC", "744760033A"))
        self.assertEqual((parts["R35"], parts["C32"]), ("ERJP06F27R0V", "C0805C479C5GACTU"))
        self.assertTrue(all(x["fit"] == "FIT" for x in rows(R / "preamp/BOM.csv")))
        assembly = rows(Q / "16_AMP/assembly.csv")
        self.assertEqual({x["Ref"]: x["MPN"] for x in assembly}, parts)
        self.assertEqual({x["Method"] for x in assembly}, {"HAND", "SMT"})
        pads = rows(R / "preamp/verify/pads.csv")
        self.assertEqual({(x["ref"], x["pin"]) for x in pads if x["net"] == "RF_EQ"},
                         {("K2", "14"), ("R35", "2"), ("C32", "2")})
        self.assertEqual(len(rows(a / "tolerance_r53.csv")), 13)
        self.assertEqual((parts["L9"], parts["R34"]), ("744760027A", "ERJP08F1300V"))
        self.assertEqual(len(rows(a / "gain.csv")), 7)
        samples = {int(x["MHz"]): x for x in rows(a / "probe_band.csv")}
        self.assertEqual((min(samples), max(samples)), (30, 3000))
        self.assertEqual(samples[30]["R5_3_AMP_dB"], "")
        for freq, ref in [(100, 20.2), (500, 20.0), (1000, 19.8)]:
            x = samples[freq]
            self.assertEqual(float(x["TBWA2_20_dB"]), ref)
            self.assertAlmostEqual(float(x["R5_3_AMP_dB"])-ref, float(x["delta_vs_TBWA2_dB"]), places=3)
        for freq, sample in samples.items():
            self.assertEqual(sample["RX4_model"], "in_band" if freq <= 108 else "extrapolated")
            self.assertEqual(sample["use"], "core" if freq <= 1000 else "exploratory")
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

    def test_purchase_bom(self):
        subprocess.run([sys.executable, "-B", ROOT / "tools/package_r5.py", "--check"], check=True)
        subprocess.run([sys.executable, "-B", ROOT / "tools/order_r5.py", "--check"], check=True)

    def test_jlc_revision_only(self):
        with ZipFile(Q / "EMC_RFQ_8.zip") as source, ZipFile(ROOT / "output/r5/JLC_PCB_070809.zip") as out:
            for code in ("07_PAD", "08_OSL", "09_COIL"):
                name = code + "_PCB.zip"
                original = source.read(f"EMC_RFQ_8/{code}/{name}")
                with ZipFile(io.BytesIO(original)) as old, ZipFile(io.BytesIO(out.read(name))) as new:
                    self.assertCountEqual(old.namelist(), new.namelist())
                    for item in old.namelist():
                        expected = old.read(item)
                        if item.endswith(".gbr"):
                            expected = expected.replace(b",rev?*%", b",R2*%")
                            self.assertIn(b",R2*%", new.read(item))
                        elif item.endswith(".gbrjob"):
                            expected = expected.replace(b'"Revision": "rev?"', b'"Revision": "R2"')
                            self.assertIn(b'"Revision": "R2"', new.read(item))
                        self.assertEqual(new.read(item), expected, item)

    def test_quote_contents(self):
        scope = rows(Q / "scope.csv")
        self.assertEqual(len(scope), 7)
        self.assertCountEqual([(x["PCB_SHA256"], x["qty"]) for x in scope],
                              [(x["PCB_SHA256"], x["Qty"]) for x in rows(R / "CAD_checks.csv")])
        self.assertEqual({x["Board"] for x in rows(Q / "model_results.csv")}, {x["code"] for x in scope})
        report = ROOT / "ai/work/R5_PCB_USAGE_REVIEW.md"
        self.assertIn(digest(Q / "EMC_RFQ_8.zip"), report.read_text(encoding="utf-8").split("## 이전 대조 기록")[0])
        audit = {x["board"]: x for x in rows(ROOT / "ai/work/R5_PCB_USAGE_CHECKS.csv")}
        self.assertTrue({x["code"] for x in scope} <= set(audit))
        boards = placements = flashes = 0
        with ZipFile(Q / "EMC_RFQ_8.zip") as outer:
            self.assertIsNone(outer.testzip())
            base = "EMC_RFQ_8/"
            allowed = {base + "00_RFQ.md", base + "index.csv"}
            self.assertEqual(outer.read(base + "00_RFQ.md"), (Q / "RFQ.md").read_bytes())
            index = list(csv.DictReader(io.StringIO(outer.read(base + "index.csv").decode("utf-8-sig"))))
            self.assertEqual(len(index), len(scope))
            for rec, idx in zip(scope, index):
                self.assertEqual(idx, {key: rec[key] for key in idx})
                code = rec["code"]
                qty, n = int(rec["qty"]), int(rec["SMT_per_board"])
                for source, target in (("qty", "qty"), ("SMT_per_board", "smt_per_board"),
                                       ("flashes", "paste_d03_per_board"), ("PCB_SHA256", "PCB_SHA256")):
                    self.assertEqual(rec[source], audit[code][target], (code, source))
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
        self.assertEqual((boards, placements, flashes), (8, 175, 403))

    def test_control_host(self):
        with tempfile.TemporaryDirectory() as d:
            src = R / "preamp/control"
            files = [str(src / name) for name in ("amp.c", "test.c")]
            if not shutil.which("cc") and shutil.which("cl"):
                # Keep MSVC object files in the same temporary directory as the binary.
                exe = Path(d) / "amp_test.exe"
                command = ["cl", "/nologo", "/std:c11", "/W4", "/WX", "/TC", *files, "/Fe:" + str(exe)]
            else:
                exe = Path(d) / "amp_test"
                command = ["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic", *files, "-o", str(exe)]
            subprocess.run(command, cwd=d, check=True)
            subprocess.run([str(exe)], cwd=d, check=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
