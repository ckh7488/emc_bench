"""One R5 set. Reconcile placements, hand assembly and orderable manufacturer numbers."""
import argparse
import csv
import math
import re
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

Q = Path(__file__).resolve().parent
H = Q.parent
HAND = H.parents[1] / "test/r5_independent/assembly_check.csv"
WIRE = "에나멜선 (규격 구매)"
WIRE_METRES = 10  # Four 1 m blanks plus six for trial winding and rework.


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write(path, data):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def require(condition, *detail):
    if not condition:
        raise ValueError(detail)


def catalog():
    parts = {}
    for r in rows(Q / "parts.csv"):
        m = r["MPN"]
        require(m and m == m.strip() and m not in parts and r["Manufacturer"]
                and r["Description"] and r["Source"].startswith("https://"), "parts.csv", m)
        if r["Unit"] or r["Nominal"]:
            require(r["Unit"] and float(r["Nominal"]) >= 0, "value", m)
        parts[m] = r
    return parts


def check_value(board, r, part):
    """Compare the assembly shorthand (4K7, 2u2, 1n) with the catalog in SI units."""
    unit = part["Unit"]
    if not unit:
        return
    scales = {"": 1, "R": 1, "k": 1e3, "K": 1e3, "M": 1e6,
              "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3}
    kind = "R" if unit == "ohm" else {"F": "C", "H": "L"}[unit[-1]]
    prefix = "" if unit == "ohm" else unit[:-1]
    label = re.split(r"[\s_]", r["Value"])[0]
    match = re.fullmatch(r"(\d+(?:\.\d+)?)([RkKMpnum]?)(\d*)[HF]?", label)
    require(match and r["Ref"].startswith(kind), board, r["Ref"], label, unit)
    head, scale, tail = match.groups()
    actual = float(head + ("." + tail if tail else "")) * scales[scale]
    require(math.isclose(actual, float(part["Nominal"])*scales[prefix], rel_tol=1e-10),
            board, r["Ref"], r["MPN"], label, part["Description"])


def smt_bom(ass, parts):
    groups = defaultdict(list)
    for r in ass:
        if r["Method"] == "SMT":
            groups[r["MPN"]].append(r)
    result = []
    for m, group in groups.items():
        part = parts[m]
        packages = {r["Footprint"] for r in group}
        require(len(packages) == 1, m, packages)
        result.append(dict(Manufacturer_Part_Number=m, Quantity=str(len(group)),
                           References=" ".join(r["Ref"] for r in group),
                           Manufacturer=part["Manufacturer"], Description=part["Description"],
                           Package=packages.pop()))
    return result


def collect():
    parts = catalog()
    smt, manual, main, extra = Counter(), Counter(), Counter(), Counter()
    loc, other = defaultdict(list), defaultdict(list)
    units, needed = {}, {}
    for board in rows(Q / "scope.csv"):
        code, qty = board["code"], int(board["qty"])
        ass = rows(Q / code / "assembly.csv")
        require(len({a["Ref"] for a in ass}) == len(ass), code, "duplicate ref")
        physical = ["05A", "05B"] if code == "05_RX" else [code]
        require(len(physical) == qty, code, qty)
        for part in smt_bom(ass, parts):
            m = part["Manufacturer_Part_Number"]
            smt[m] += qty * int(part["Quantity"])
            loc[m].append(" ".join(["+".join(physical), part["References"]]))
        for a in ass:
            require(a["Method"] in ("SMT", "HAND", "DNP", "MECH"), code, a)
            if a["Method"] in ("SMT", "HAND") and a["MPN"]:
                check_value(code, a, parts[a["MPN"]])
            if a["Method"] == "HAND":
                for board_id in physical:
                    needed[board_id, a["Ref"]] = a["MPN"] or "수제"

    active_boards = {key[0] for key in needed}
    handmade = 0
    for r in rows(HAND):
        if r["보드"] not in active_boards: continue
        key, m = (r["보드"], r["위치"]), r["주 부품 MPN"]
        n = int(r["해당 위치 주 부품 수량"])
        require(n > 0 and needed.pop(key, None) == m, "assembly_check", key, m)
        if m == "수제":
            handmade += n
        else:
            manual[m] += n
    require(not needed, "missing HAND", needed)
    by_spec = []
    for r in rows(Q / "hand_order.csv"):
        m = r["제조사 품번"]
        if r["구분"] == "규격 구매":
            require(not m and r["단위"] == "m" and r["품명·사양"] == "도체 Ø0.90 mm 에나멜 동선"
                    and r["1세트 필요량"] == str(WIRE_METRES) and r["보드·위치별 배분"] == "01 L7~L10", "coil wire", r)
            by_spec.append(r)
            continue
        if not m:
            require(r["구분"] not in ("주 부품", "부속품"), "missing MPN", r)
            continue
        n = int(r["1세트 필요량"])
        require(n > 0 and units.setdefault(m, r["단위"]) == r["단위"], "units", r)
        bucket = main if r["구분"] == "주 부품" else extra
        bucket[m] += n
        other[m].append(r["보드·위치별 배분"] + f" ({n}{r['단위']})")
    require(manual == main, "hand_order.csv", manual - main, main - manual)
    require((sum(smt.values()), sum(manual.values()), handmade) == (175, 88, 4), "set counts")
    total = smt + main + extra
    require(set(total) <= set(parts), "MPN mismatch", set(total) ^ set(parts))
    data = []
    for m in sorted(total, key=lambda m: (not (main[m] + extra[m]), parts[m]["Manufacturer"], m)):
        p = parts[m]
        require(not smt[m] or units.get(m, "개") == "개", "placement unit", m)
        # The two 09 resistors stay on the board. A1 uses a separate reusable set.
        verification = 5 if m == "RG3216P-1000-B-T1" else 0
        if verification:
            other[m].append("검증용 시험선 직렬 1개 + 병렬 4개 (2P·4P 공용)")
        data.append({"제조사 품번": m, "제조사": p["Manufacturer"], "사양": p["Description"],
                     "업체 조달 합계": str(total[m]+verification), "단위": units.get(m, "개"),
                     "위탁 실장": str(smt[m]), "별도 납품": str(main[m]+extra[m]+verification),
                     "수작업 주 부품": str(main[m]), "부속 및 자재": str(extra[m]), "검증용": str(verification),
                     "별도 납품 용도": " / ".join(other[m]), "위탁 위치": " / ".join(loc[m]),
                     "출처": p["Source"]})
    require(len(by_spec) == 1, "one winding wire order")
    wire = by_spec[0]
    data.append({"제조사 품번": WIRE, "제조사": "지정 없음", "사양": wire["품명·사양"],
                 "업체 조달 합계": wire["1세트 필요량"], "단위": wire["단위"],
                 "위탁 실장": "0", "별도 납품": wire["1세트 필요량"], "수작업 주 부품": "0",
                 "부속 및 자재": wire["1세트 필요량"], "검증용": "0",
                 "별도 납품 용도": wire["보드·위치별 배분"] + " 공심 코일 4개용 선재", "위탁 위치": "",
                 "출처": "hw/bench_r5/lisn/ORDER.md"})
    return data


def check():
    data = collect()
    require(data == rows(Q / "BOM.csv"), "regenerate BOM.csv")
    active = [r for r in rows(HAND) if not re.match(r"1[2-6](?:_|$)", r["보드"])]
    require(len(active) == 87 and active == rows(Q / "assembly_check.csv"), "active hand checklist")
    parts = catalog()
    with ZipFile(Q / "EMC_RFQ_8.zip") as z:
        require(z.read("EMC_RFQ_8/00_RFQ.md") == (Q / "RFQ.md").read_bytes(), "RFQ.md")
        for s in rows(Q / "scope.csv"):
            c = next(c for c in rows(H / "CAD_checks.csv") if c["PCB_SHA256"] == s["PCB_SHA256"])
            code = s["code"]
            pcb = H / c["PCB"]
            require(c["PCB_SHA256"] == s["PCB_SHA256"] == sha256(pcb.read_bytes()).hexdigest()
                    and c["Schematic_SHA256"] == sha256(pcb.with_suffix(".kicad_sch").read_bytes()).hexdigest(),
                    code, "CAD")
            ass = rows(Q / code / "assembly.csv")
            expected = smt_bom(ass, parts)
            require(len(expected) == int(s["nMPN_per_board"]), code)
            if not expected:
                continue
            require(expected == rows(Q / code / "SMT_BOM.csv"), code, "SMT_BOM")
            pos = rows(Q / code / "SMT_POS.csv")
            require(Counter((p["Ref"], p["MPN"], p["Package"]) for p in pos) ==
                    Counter((r["Ref"], r["MPN"], r["Footprint"]) for r in ass if r["Method"] == "SMT"),
                    code, "SMT_POS")
            for name in ("SMT_BOM.csv", "SMT_POS.csv"):
                require(z.read(f"EMC_RFQ_8/{code}/{name}") == (Q / code / name).read_bytes(), code, name)
    print(len(data)-1, f"MPNs + {WIRE_METRES} m wire / 175 SMT / 88 hand parts + 4 handmade coils / BOM, CAD and RFQ agree")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify files without writing")
    if parser.parse_args().check:
        check()
    else:
        write(Q / "BOM.csv", collect())
        write(Q / "assembly_check.csv", [r for r in rows(HAND) if not re.match(r"1[2-6](?:_|$)", r["보드"])])
