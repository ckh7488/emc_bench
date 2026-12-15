"""Regenerate the 8-board RFQ after check_projects.py (KiCad 10, sexpdata)."""
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

import sexpdata as sx

import bom
from bom import rows, write

Q = Path(__file__).resolve().parent
H = Q.parent


def items(tree, name):
    return [x for x in tree if isinstance(x, list) and str(x[0]) == name]


def plot(src, dest, layers):
    subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "--subtract-soldermask",
                    "--check-zones", "--no-protel-ext", "--layers", layers, "-o", dest, src],
                   check=True, stdout=subprocess.DEVNULL)


def build(d):
    summary, parts_db = bom.collect(), bom.catalog()
    outer = d / "EMC_RFQ_8"
    outer.mkdir()
    scope, reports = rows(Q / "scope.csv"), rows(H / "CAD_checks.csv")
    reports = [next(r for r in reports if r["PCB_SHA256"] == s["PCB_SHA256"]) for s in scope]
    assert len(scope) == len(reports) == 7
    shutil.copy2(Q / "RFQ.md", outer / "00_RFQ.md")
    for rec, report in zip(scope, reports):
        code = rec["code"]
        src = H / report["PCB"]
        assert code[:2] == report["ID"][:2] and rec["qty"] == report["Qty"]
        assert all(report[k] == "0" for k in ("ERC", "DRC", "Unconnected", "Schematic_parity"))
        for key, p in [("PCB", src), ("Schematic", src.with_suffix(".kicad_sch"))]:
            assert hashlib.sha256(p.read_bytes()).hexdigest() == report[key + "_SHA256"]
        rec["PCB_SHA256"] = report["PCB_SHA256"]
        folder = outer / code
        folder.mkdir()
        out = d / code
        out.mkdir()
        layers = "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts"
        if rec["layers"] == "4":
            layers += ",In1.Cu,In2.Cu"
        plot(src, out, layers)
        subprocess.run(["kicad-cli", "pcb", "export", "drill", "--excellon-separate-th",
                        "-o", out, src], check=True, stdout=subprocess.DEVNULL)
        assert len(list(out.glob("*.gbr"))) == 5 + int(rec["layers"])
        with ZipFile(folder / (code + "_PCB.zip"), "w", ZIP_DEFLATED) as archive:
            for p in sorted(out.iterdir()):
                archive.write(p, p.name)
        ass = rows(Q / code / "assembly.csv")
        smt = [x for x in ass if x["Method"] == "SMT"]
        for method in ("HAND", "DNP", "MECH"):
            rec[method] = sum(x["Method"] == method for x in ass)
        if not smt:
            assert int(rec["SMT_per_board"]) == 0
            continue
        board = sx.loads(src.read_text(encoding="utf8"), nil=None, true=None)
        parts = {items(f, "property")[0][2]: f for f in items(board, "footprint")}
        refs = {r["Ref"] for r in smt}
        groups = bom.smt_bom(ass, parts_db)
        placements = []
        count = 0
        for r in smt:
            ref, mpn = r["Ref"], r["MPN"]
            f = parts[ref]
            assert mpn and f[1].split(":")[-1] == r["Footprint"], (code, ref, f[1])
            fields = {prop[1]: prop[2] for prop in items(f, "property")}
            assert fields.get("MPN", fields.get("MPN_candidate")) == mpn, (code, ref, mpn)
            assert items(f, "layer")[0][1] == "F.Cu"
            x, y, angle = (items(f, "at")[0][1:] + [0])[:3]
            placements.append(dict(Ref=ref, MPN=mpn, Package=r["Footprint"], X_mm=f"{x:.6f}",
                                   Y_mm=f"{-y:.6f}", Rotation_deg=f"{angle:.6f}", Side="top"))
        for ref, f in parts.items():
            for pad in items(f, "pad"):
                ls = items(pad, "layers")[0]
                if "F.Paste" in ls:
                    if ref in refs:
                        count += 1
                    else:
                        ls.remove("F.Paste")
        paste_src = d / (code + ".kicad_pcb")
        paste_src.write_text(sx.dumps(board), encoding="utf8")
        paste_dir = d / (code + "_stencil")
        paste_dir.mkdir()
        plot(paste_src, paste_dir, "F.Paste")
        g = next(paste_dir.glob("*.gbr"))
        paste = g.read_text(encoding="utf8")
        emitted = set(re.findall(r"%TO\.[CP],([^,*%]+)", paste))
        assert emitted == refs and count == paste.count("D03*"), (code, refs ^ emitted, count, paste.count("D03*"))
        shutil.copy2(g, folder / (code + "_SMT_F_Paste.gbr"))
        write(folder / "SMT_POS.csv", placements)
        write(folder / "SMT_BOM.csv", groups)
        rec.update(SMT_per_board=len(smt), nMPN_per_board=len(groups), paste_pads=count, flashes=count)
        print(code, len(smt), len(groups), count, flush=True)
    write(outer / "index.csv", [dict(list(r.items())[:9]) for r in scope])
    pack = d / "EMC_RFQ_8.zip"
    with ZipFile(pack, "w", ZIP_DEFLATED) as archive:
        for p in sorted(outer.rglob("*")):
            if p.is_file():
                archive.write(p, p.relative_to(d).as_posix())
    for p in outer.glob("*/SMT_*.csv"):
        shutil.copy2(p, Q / p.relative_to(outer))
    write(Q / "scope.csv", scope)
    shutil.copy2(pack, Q / pack.name)
    write(Q / "BOM.csv", summary)
    bom.check()
    print(hashlib.sha256(pack.read_bytes()).hexdigest())


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        build(Path(work))
