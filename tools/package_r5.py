"""Build or check the internal R5 assembly kit. The supplier RFQ stays separate."""
import argparse
import csv
import io
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "hw/bench_r5"
QUOTE = BENCH / "quote"
OUTPUT = ROOT / "output/r5"
DETAIL = QUOTE / "assembly_detail.xlsx"
KIT = OUTPUT / "EMC_R5_Assembly_8.zip"
sys.path.insert(0, str(QUOTE))
import bom


def check_workbook():
    # Read cached Excel values so an unrecalculated workbook cannot replace the checked BOM.
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with ZipFile(DETAIL) as z:
        strings = []
        if "xl/sharedStrings.xml" in z.namelist():
            strings = ["".join(s.itertext()) for s in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        cells = {}
        for cell in sheet.iter(ns+"c"):
            value = cell.findtext(ns+"v")
            if value is not None:
                cells[cell.get("r")] = strings[int(value)] if cell.get("t") == "s" else value
    keys = ["제조사 품번", "제조사", "업체 조달 합계", "단위", "위탁 실장", "별도 납품",
            "수작업 주 부품", "부속 및 자재", "검증용", "사양"]
    records = bom.rows(QUOTE / "BOM.csv")
    expected = {r[keys[0]]: [r[k] for k in keys] for r in records}
    actual = {}
    for address in cells:
        if re.fullmatch("B[0-9]+", address) and int(address[1:]) >= 7:
            row = [cells[c+address[1:]] for c in "BCDEFGHIJK"]
            bom.require(row[0] not in actual, "duplicate workbook row", address)
            actual[row[0]] = row
    bom.require(actual == expected, "check Excel rows against BOM.csv",
                [m for m in actual.keys() | expected.keys() if actual.get(m) != expected.get(m)])


def csv_bytes(records):
    data = io.StringIO(newline="")
    writer = csv.DictWriter(data, fieldnames=list(records[0]))
    writer.writeheader()
    writer.writerows(records)
    return data.getvalue().encode("utf-8-sig")


def instructions(source, stop=None):
    text = source.read_text(encoding="utf-8-sig")
    if stop:
        bom.require(stop in text, "missing section boundary", source, stop)
        text = text.split(stop, 1)[0]
    # The unpacked kit does not contain the repository tree. Keep external source URLs.
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)",
                  lambda m: m[1]+(" ("+m[2]+")" if m[2].startswith("https://") else ""), text)
    text = re.sub(r"(?m)^#+ ", "", text).replace("**", "").replace(chr(96), "")
    return (text.strip()+"\n").replace("\n", "\r\n").encode("utf-8-sig")


def contents():
    yield "00_먼저_읽기.txt", instructions(QUOTE / "ASSEMBLY.md")
    yield "00_업체조달_납품대조.xlsx", DETAIL.read_bytes()
    yield "00_업체조달_품번대조.csv", (QUOTE / "BOM.csv").read_bytes()
    yield "00_수작업_배분메모.csv", (QUOTE / "hand_order.csv").read_bytes()
    yield "00_수작업_87곳_체크시트.csv", (QUOTE / "assembly_check.csv").read_bytes()
    yield "00_사용절차서_부록포함.pdf", (ROOT / "output/pdf/EMC_R5_Procedure.pdf").read_bytes()
    yield "output/pdf/EMC_R5_Procedure.pdf", (ROOT / "output/pdf/EMC_R5_Procedure.pdf").read_bytes()
    yield "00_알려진신호_검증부록.pdf", (ROOT / "output/pdf/EMC_Known_Signal_Check.pdf").read_bytes()
    yield "output/pdf/EMC_Known_Signal_Check.pdf", (ROOT / "output/pdf/EMC_Known_Signal_Check.pdf").read_bytes()
    # Keep the offline kit reproducible when Git checks text out with CRLF.
    for file in ("doc/known-signal-check.html", "doc/data/known-signal-expected.csv",
                 "doc/data/known-signal-models.json", "doc/data/known-signal-record.csv",
                 "spec/boards/01_LISN.md", "spec/boards/02_ISN.md",
                 "doc/EMC_Map.html", "doc/EMC_Spec.html", "doc/assets/r5-assembly.js",
                 "doc/assets/r5-map.js", "doc/assets/r5-steps.js", "doc/assets/r5-verify.js",
                 "doc/assets/r5-map.css"):
        yield file, (ROOT / file).read_text(encoding="utf-8").encode()
    for file in ("hw/bench_r5/isn/ISN_2P/winding.csv", "hw/bench_r5/isn/ISN_4P/winding.csv"):
        yield file, (ROOT / file).read_bytes()
    for image in sorted((ROOT / "doc/assets").glob("r5-*.webp")):
        yield image.relative_to(ROOT).as_posix(), image.read_bytes()
    for row in bom.rows(QUOTE / "scope.csv"):
        code = row["code"]
        parts = bom.rows(QUOTE / code / "assembly.csv")
        yield code+"/assembly.csv", csv_bytes([p for p in parts if p["Method"] != "DNP"])
    for path in sorted((BENCH / "lisn/Mechanical").glob("*.step")):
        yield "01_LISN/Mechanical/"+path.name, path.read_bytes()
    for pairs in (2, 4):
        wind = bom.rows(BENCH / f"isn/ISN_{pairs}P/winding.csv")
        pins = [{k.split(" / ")[0]: v.split(" / ")[0] for k, v in r.items()
                 if not k.startswith("TB ")} for r in wind]
        bom.require(len(pins) == 2*pairs, "winding table", pairs)
        for r in pins:
            wire = r["line"]
            bom.require(r["RJ EUT"] == "J1."+wire and r["RJ AE"] == "J5."+wire
                        and r["T1 start RJ"] == r["T3 finish RJ"] == "J"+wire, pairs, wire)
        yield f"02_ISN{pairs}/winding.csv", csv_bytes(pins)
    yield "02_ISN_T1_A4.pdf", (BENCH / "isn/ISN_T1_A4.pdf").read_bytes()
    for board, file in [("01_LISN", "lisn/M24/LISN_M24.pdf"), ("05_RX", "limiter/RX_M42/RX_M42.pdf")]:
        yield board+"/"+Path(file).name, (BENCH / file).read_bytes()
    for source, name, stop in [
        ("lisn/ORDER.md", "01_LISN/조립과_첫_권선.txt", None),
        ("isn/build.md", "02_두_기판_공통_권선과_조립.txt", "### 구판"),
        ("limiter/README.md", "05_RX/두_장_연결과_보호.txt", "## 모델 재현"),
        ("auxiliary/README.md", "07_08_09_조립과_교정.txt", "## 재현"),
    ]:
        yield name, instructions(BENCH / source, stop)


def verify(path, files):
    with ZipFile(path) as z:
        bom.require(sorted(z.namelist()) == sorted(files), "kit inventory")
        for name, data in files.items():
            bom.require(z.read(name) == data, "outdated kit entry", name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    bom.check()
    check_workbook()
    files = dict(contents())
    bom.require(sum(n.endswith("/assembly.csv") for n in files) == 7 and
                sum(n.endswith(".step") for n in files) == 5, "kit drawings")
    if not args.check:
        # Verify before replacing the last usable archive. Fixed timestamps avoid unrelated Git diffs.
        with TemporaryDirectory(dir=OUTPUT) as tmp:
            fresh = Path(tmp) / KIT.name
            with ZipFile(fresh, "w") as z:
                for name, data in files.items():
                    z.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
            verify(fresh, files)
            fresh.replace(KIT)
    verify(KIT, files)
    print("Excel, RFQ and assembly kit agree:", len(files), "files")


if __name__ == "__main__":
    main()
