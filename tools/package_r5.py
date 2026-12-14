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
BOOK = OUTPUT / "EMC_R5_BOM.xlsx"
KIT = OUTPUT / "EMC_R5_Assembly_13.zip"
sys.path.insert(0, str(QUOTE))
import bom


def check_workbook():
    # Read cached Excel values so an unrecalculated workbook cannot replace the checked BOM.
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with ZipFile(BOOK) as z:
        strings = []
        if "xl/sharedStrings.xml" in z.namelist():
            strings = ["".join(s.itertext()) for s in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        cells = {}
        for cell in sheet.iter(ns+"c"):
            value = cell.findtext(ns+"v")
            if value is not None:
                cells[cell.get("r")] = strings[int(value)] if cell.get("t") == "s" else value
    keys = ["제조사 품번", "제조사", "직접 구매", "위탁 실장", "1세트 합계", "단위",
            "자체 주 부품", "부속 및 자재", "사양"]
    records = bom.rows(QUOTE / "BOM.csv")
    expected = {r[keys[0]]: [r[k] for k in keys] for r in records}
    actual = {}
    for address in cells:
        if re.fullmatch("B[0-9]+", address) and int(address[1:]) >= 7:
            row = [cells[c+address[1:]] for c in "BCDEFGHIJ"]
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
    yield "00_통합구매표.xlsx", BOOK.read_bytes()
    yield "00_통합구매표.csv", (QUOTE / "BOM.csv").read_bytes()
    yield "00_자체조립_구매표.csv", (QUOTE / "hand_order.csv").read_bytes()
    yield "00_수작업_94곳_체크시트.csv", csv_bytes(bom.rows(bom.HAND))
    yield "00_사용절차서_15쪽.pdf", (ROOT / "output/pdf/EMC_R5_Procedure.pdf").read_bytes()
    for file in ("doc/EMC_Map.html", "doc/EMC_Spec.html"):
        yield file, (ROOT / file).read_text(encoding="utf-8").encode()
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
    for board, file in [("01_LISN", "lisn/M24/LISN_M24.pdf"), ("05_RX", "limiter/RX_M42/RX_M42.pdf"),
                        ("16_AMP", "preamp/Preamp_R5.pdf")]:
        yield board+"/"+Path(file).name, (BENCH / file).read_bytes()
    for source, name, stop in [
        ("lisn/ORDER.md", "01_LISN/조립과_첫_권선.txt", None),
        ("isn/build.md", "02_두_기판_공통_권선과_조립.txt", "### 구판"),
        ("limiter/README.md", "05_RX/두_장_연결과_보호.txt", "## 모델 재현"),
        ("auxiliary/README.md", "07_08_09_조립과_교정.txt", "## 재현"),
        ("probes/README.md", "12_13_14_15_연결과_보호.txt", "## 파일 열기"),
        ("preamp/HARDWARE.md", "16_AMP/조립.txt", None),
        ("preamp/TEST.md", "16_AMP/실장과_검사.txt", None),
        ("preamp/coordination.md", "16_AMP/우회와_증폭.txt", None),
        ("preamp/control/f072/README.md", "16_AMP/control/f072/시운전.txt", None),
    ]:
        yield name, instructions(BENCH / source, stop)
    control = BENCH / "preamp/control"
    for pattern in ("*.c", "*.h", "f072/*.py", "f072/*.c", "f072/*.h", "f072/*.ld"):
        for path in sorted(control.glob(pattern)):
            yield "16_AMP/control/"+path.relative_to(control).as_posix(), path.read_text(encoding="utf-8").encode()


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
    bom.require(sum(n.endswith("/assembly.csv") for n in files) == 12 and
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
