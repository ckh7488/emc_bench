import csv
import io
import json
import zipfile
from collections import Counter
from pathlib import Path

from metal import Point, copper, d, gb, item, sh

z = zipfile.ZipFile("hw/bench_r5/quote/archive/EMC_RFQ_13.zip")


q = Path("hw/bench_r5/quote")

sms = hand = op = unique_openings = 0
purchases = Counter()
raw = json.loads((d / "raw.json").read_text(encoding="utf-8"))
index = {
    r["code"]: r for r in csv.DictReader(io.StringIO(z.read("EMC_RFQ_13/index.csv").decode("utf-8-sig")))
}
assert set(raw) == set(index) and len(index) == 12 and sum(int(r["qty"]) for r in index.values()) == 13
for code, parts in raw.items():
    qty = int(index[code]["qty"])
    dr = d / code
    rows = {x["Ref"]: x for x in csv.DictReader((q / code / "assembly.csv").open(encoding="utf-8-sig"))}
    manual = {k: v["MPN"] for k, v in rows.items() if v["Method"] == "HAND"}
    hand += len(manual) * qty
    for v in manual.values():
        purchases[v] += qty
    smt = {k: v["MPN"] for k, v in rows.items() if v["Method"] == "SMT"}
    assert len(smt) == int(index[code]["SMT_per_board"]) and len(set(smt.values())) == int(
        index[code]["nMPN_per_board"]
    )
    for ref, row in rows.items():
        assert parts[ref]["fp"] == row["Footprint"]
        assert parts[ref]["v"] == row["Value"], (code, ref, row["Value"], parts[ref]["v"])
    if not smt:
        continue

    def data(name, code=code):
        return z.read("EMC_RFQ_13/" + code + "/" + name).decode("utf-8-sig")

    bom = {}
    for row in csv.DictReader(io.StringIO(data("SMT_BOM.csv"))):
        refs = row["References"].split()
        assert int(row["Quantity"]) == len(refs)
        for ref in refs:
            assert ref not in bom
            bom[ref] = row["Manufacturer_Part_Number"]
    pos = {}
    for row in csv.DictReader(io.StringIO(data("SMT_POS.csv"))):
        ref = row["Ref"]
        assert ref not in pos and row["Side"] == "top"
        pos[ref] = row["MPN"]
        pc = parts[ref]
        assert row["Package"] == pc["fp"]
        for c, v in [("X_mm", "x"), ("Y_mm", "y"), ("Rotation_deg", "angle")]:
            assert abs(float(row[c]) - pc[v]) < 0.00001, (code, ref, c, row[c], pc[v])
    assert pos == bom == smt
    sms += qty * len(pos)
    paste = gb.GerberFile.from_string(data(code + "_SMT_F_Paste.gbr"))
    assert {o.attrs[".C"][0] for o in paste.objects} == set(pos)
    op += len(paste.objects) * qty
    flashes = Counter((o.attrs[".C"][0], o.x, o.y) for o in paste.objects)
    duplicates = [(ref, n) for (ref, _, _), n in flashes.items() if n > 1]
    assert duplicates == ([("J1", 2)] * 4 if code == "16_AMP" else []), (code, duplicates)
    if code == "16_AMP":
        assert sum(ref == "J1" for ref, _, _ in flashes) == 12
    unique_openings += len(flashes) * qty
    fm = copper(next(dr.glob("*F_Mask.gbr")))
    fc = copper(next(dr.glob("*F_Cu.gbr")))
    holes = [
        item(a)
        for b in dr.glob("*.drl")
        for o in gb.ExcellonFile.open(b).objects
        for a in o.to_primitives(gb.MM)
    ]
    ht = sh.STRtree(holes)
    joined = fc.intersection(fm)
    sh.prepare(joined)
    missed, extra = {}, []
    for o in paste.objects:
        ref = o.attrs[".C"][0]
        s = sh.union_all([item(a) for a in o.to_primitives(gb.MM)])
        assert joined.covers(Point(o.x, o.y)), (code, ref, o.x, o.y)
        clips = ht.query(s, predicate="intersects")
        if len(clips):
            extra.append(
                (ref, o.x, o.y, round(sum(holes[i].intersection(s).area for i in clips) / s.area, 5))
            )
        if not joined.covers(s):
            f = round(s.difference(joined).area / s.area, 4)
            if f > 0.001:
                missed[ref] = max(missed.get(ref, 0), f)
    print(
        code,
        "refs",
        len(smt),
        len(manual),
        "paste",
        len(paste.objects),
        "via",
        extra,
        "overhang",
        missed,
        flush=True,
    )
assert unique_openings == 719
print("total", sms, hand, op, "openings", unique_openings, "SMA", purchases["142-0701-851"])
