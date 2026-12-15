"""Split the validated engineering pack by supplier and reconcile finished purchase files."""
import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from package_r5 import ROOT, QUOTE, OUTPUT, DETAIL, bom, csv_bytes
import panel_02
import panel_05

require = bom.require
JLC = "JLC_PCB_070809.zip"
OEM = "외주_PCB_SMT_010205.zip"
BOOK = "EMC_R5_BOM.xlsx"
BRIEF = "00_제작사양.pdf"
SMT = ("01_LISN", "02_ISN2", "02_ISN4", "05_RX")
PRODUCTION = {
    "01_LISN": {"":"01_LISN"},
    "02_ISN": {"P2_":"02_ISN2", "P4_":"02_ISN4"},
    "05_RX": {"A_":"05A", "B_":"05B"},
}
BARE = ("07_PAD", "08_OSL", "09_COIL")
TEST = "RG3216P-1000-B-T1"
SHARED = "RC1206FR-0749R9L"



def read_csv(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))


def check_brief(raw, index):
    from pypdf import PdfReader
    doc = PdfReader(io.BytesIO(raw))
    require(len(doc.pages)==1, "one-page vendor brief")
    text = " ".join(doc.pages[0].extract_text().split())
    for r in index:
        size = f"{float(r['W_mm']):g} × {float(r['H_mm']):g}"
        row = f"{r['qty']}장 {size} {r['layers']}층 {r['SMT_per_board']}곳 {r['finished_pcs']}장"
        require(row in text, "brief vs production quantities", row)
    require(all(k in text for k in [
        "3장 175곳 5장", "라우터", "탭 5곳", "탭 2곳", "180°", "0.35 mm", "1.651 mm",
        "2.19~2.29 mm", "1.86 mm", "SMT_BOM.csv", "SMT_POS.csv", "‘SMT’ + ‘별도 납품’",
        "CSV 수량 포함", "품번별로", "FR-4", "1.6 mm", "외층 동박 35 µm", "내층 동박 15.2 µm",
        "프리프레그 상·하 각 0.2104 mm", "코어 절연층 1.065 mm", "가능한 적층표",
        "01·02번은 무연 HASL", "05번은 가능한 표면처리", "표면처리 후 기판 두께 범위"
    ]), "fabrication brief")


def jig_r2(raw):
    """Label the JLC copy. Keep the original comparison pack and all geometry intact."""
    result = io.BytesIO()
    with ZipFile(io.BytesIO(raw)) as src, ZipFile(result, "w") as dst:
        for name in src.namelist():
            data = src.read(name)
            if name.endswith(".gbr"):
                data, count = re.subn(rb"(?m)^(%TF\.ProjectId,[^,\r\n]+,[^,\r\n]+,)(?:rev\?|R2)\*%",
                                      rb"\1R2*%", data)
                require(count == 1, name, "unexpected Gerber project revision")
            elif name.endswith(".gbrjob"):
                data, count = re.subn(rb'("Revision":\s*)"(?:rev\?|R2)"', rb'\1"R2"', data)
                require(count == 1, name, "unexpected job revision")
            dst.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    return result.getvalue()


def r5_files():
    scope = bom.rows(QUOTE / "scope.csv")
    require(tuple(r["code"] for r in scope) == SMT + BARE, "board set")
    index = []
    for r in scope:
        if r["code"] in SMT and r["code"]!="02_ISN4":
            item = {k:r[k] for k in list(r)[:9]}
            item.update(qty=1,finished_pcs=r["qty"])
            if r["code"]=="02_ISN2":
                item.update(code="02_ISN",W_mm="236.0",xmin_mm="0.0",ymin_down_mm="0.0",
                            SMT_per_board=82,nMPN_per_board=21,finished_pcs=2)
            if r["code"]=="05_RX":
                item.update(W_mm="78.0",SMT_per_board=24)
            index.append(item)
    brief = (QUOTE/"RFQ_supplier.pdf").read_bytes()
    check_brief(brief,index)
    oem = {BRIEF:brief, "index.csv": csv_bytes(index)}
    jlc = {"00_먼저_읽기.txt": """R5   |   07 · 08 · 09 모두 R2   |   JLC 기판만 제작
바깥 압축을 풀고 각 PCB.zip을 한 종류씩 업로드합니다. 세 종류 모두 부품 실장 없이 주문합니다.
1세트에 각 1장을 사용합니다. 주문 최소 수량에 따른 여분은 조립 수량에서 제외했습니다.
공통 사양은 2층 FR-4, 공칭 1.6 mm입니다. 각 파일에 Gerber X2, 외곽과 Excellon 드릴이 있습니다.
07_PAD    45 × 60 mm   임피던스 변환
08_OSL    90 × 55 mm   교정용 종단
09_COIL   75 × 40 mm   코일 지그
가공 확인 사항
에지 SMA는 표면처리를 포함한 장착부 실두께와 접지 다리 사이 최소 간격 1.651 mm를 대조합니다.
08 바나나 잭 장착부는 최소 1.60 mm입니다. 공칭 두께만으로 두 조건을 보장할 수 없습니다.
08 바나나 잭 구멍의 양쪽 평면, 헤더 완성 홀 Ø1.10±0.05 mm와 09 코일 홀 Ø1.80 mm를 확인합니다.
""".replace("\n", "\r\n").encode("utf-8-sig")}
    with ZipFile(QUOTE / "EMC_RFQ_8.zip") as src:
        require(src.testzip() is None, "source CRC")
        for c in (*PRODUCTION,*BARE):
            name = c+"_PCB.zip"
            prefix = "EMC_RFQ_8/"+c+"/"
            if c in BARE:
                jlc[name] = jig_r2(src.read(prefix+name))
            elif c=="02_ISN":
                oem.update({c+"/"+part:raw for part,raw in panel_02.delivery().items()})
            elif c=="05_RX":
                oem.update({c+"/"+part:raw for part,raw in panel_05.delivery().items()})
            else:
                for part in (name, c+"_SMT_F_Paste.gbr", "SMT_BOM.csv", "SMT_POS.csv"):
                    oem[c+"/"+part] = src.read(prefix+part)
    return {JLC:jlc, OEM:oem}


def check_pcb(code, raw, layers):
    with ZipFile(io.BytesIO(raw)) as pcb:
        suffixes = ["F_Cu.gbr","B_Cu.gbr","F_Mask.gbr","B_Mask.gbr","F_Silkscreen.gbr","B_Silkscreen.gbr",
                    "Edge_Cuts.gbr","PTH.drl","NPTH.drl","job.gbrjob"]
        if layers == 4:
            suffixes.extend(["In1_Cu.gbr", "In2_Cu.gbr"])
        require(pcb.testzip() is None and sorted(n.rsplit("-",1)[1] for n in pcb.namelist()) == sorted(suffixes)
                and all(f.file_size for f in pcb.infolist()), code,"PCB layers or drill")


def reconcile(files):
    locations = {}
    supplier, manual = {}, {}
    pack = {}
    audit = []
    index = read_csv(files[OEM]["index.csv"])
    require([(row["code"],int(row["qty"]),int(row["finished_pcs"]),int(row["SMT_per_board"])) for row in index]==
            [("01_LISN",1,1,69),("02_ISN",1,2,82),("05_RX",1,2,24)],"vendor production units")
    for unit in index:
        c = unit["code"]
        parts = {n.split("/",1)[1]:raw for n,raw in files[OEM].items() if n.startswith(c+"/")}
        check_pcb(c,parts[c+"_PCB.zip"],int(unit["layers"]))
        if c=="02_ISN":
            panel_02.inspect_cam(parts)
        elif c=="05_RX":
            panel_05.inspect_cam(parts)
        labels = {}
        groups = read_csv(parts["SMT_BOM.csv"])
        require(len(groups)==len({x["Manufacturer_Part_Number"] for x in groups})==int(unit["nMPN_per_board"]),c)
        for x in groups:
            refs = x["References"].split()
            require(len(refs)==int(x["Quantity"]),c,x)
            for label in refs:
                require(label not in labels,"duplicate SMT",c,label)
                labels[label] = x["Manufacturer_Part_Number"]
        pos = read_csv(parts["SMT_POS.csv"])
        require(len(pos)==len(labels)==int(unit["SMT_per_board"]) and {p["Ref"]:p["MPN"] for p in pos}==labels
                and all(p["Side"]=="top" for p in pos),c,"CPL")
        paste = parts[c+"_SMT_F_Paste.gbr"].decode("utf-8")
        require(set(re.findall(r"%TO\.[CP],([^,*%]+)",paste))==set(labels)
                and paste.count("D03*")=={"01_LISN":167,"02_ISN":176,"05_RX":60}[c],c,"stencil")
        for label,mpn in labels.items():
            prefix, = [s for s in PRODUCTION[c] if label.startswith(s)]
            key = (PRODUCTION[c][prefix],label.removeprefix(prefix))
            require(key not in supplier,c,label)
            supplier[key] = ("SMT",mpn)
    for s in bom.rows(QUOTE/"scope.csv"):
        c = s["code"]
        boards = ("05A","05B") if c=="05_RX" else (c,)
        require(len(boards)==int(s["qty"]),c,"quantity")
        if c in BARE:
            check_pcb(c,files[JLC][c+"_PCB.zip"],int(s["layers"]))
        for r in bom.rows(QUOTE/c/"assembly.csv"):
            if r["Method"] in ("DNP","MECH"):
                continue
            for board in boards:
                key = (board, r["Ref"])
                require(key not in locations, key)
                locations[key] = (r["Method"],r["MPN"] or "수제")
        for b in boards:
            method = {"02_ISN2":"02 패널 좌측 · 180°","02_ISN4":"02 패널 우측 · 0°",
                      "05A":"05 패널 좌측 · 외주 SMT","05B":"05 패널 우측 · 외주 SMT"}.get(b)
            audit.append([b,method or ("외주 PCB + SMT" if c in SMT else "JLC 기판만"),int(s["SMT_per_board"]),
                          int(s["HAND"]),int(s["DNP"]),int(s["MECH"])])
    main, extras, order = Counter(),Counter(),Counter()
    for r in bom.rows(QUOTE/"assembly_check.csv"):
        b,ref,m = r["보드"],r["위치"],r["주 부품 MPN"]
        n = int(r["해당 위치 주 부품 수량"])
        require((b,ref) not in manual, "duplicate HAND",b,ref)
        manual[b,ref] = ("HAND",m)
        if m!="수제":
            main[m]+=n
            label = ref if n==1 else f"{ref} ×{n}"
            pack.setdefault((b,m,"주 부품"),[]).append((label,n))
    require(not supplier.keys() & manual.keys(), "duplicate allocation")
    require(supplier | manual == locations, "missing, extra or mismatched", locations.items() ^ (supplier|manual).items())
    require((len(supplier),len(manual),sum(main.values()))==(175,87,88),"scope")
    for row in audit:
        b = row[0]
        require(row[2:4]==[sum(k[0]==b for k in source) for source in (supplier,manual)],b)
    smt = Counter(m for method,m in supplier.values())
    require(len(smt)==57, "SMT purchase rows")
    board_names = [row[0] for row in audit]
    for row in bom.rows(QUOTE/"hand_order.csv"):
        m = row["제조사 품번"]
        if row["구분"]=="규격 구매":
            order[bom.WIRE] += int(row["1세트 필요량"])
            extras[bom.WIRE] += int(row["1세트 필요량"])
            pack["01_LISN",bom.WIRE,"선재"] = [("L7~L10 · 코일 4개용",int(row["1세트 필요량"]))]
            continue
        if not m:
            if row["품명·사양"].startswith("공심 코일 2.5"):
                require(row["1세트 필요량"]=="4" and sum(v[1]=="수제" for v in manual.values())==4,"wound coils")
            # Other unnumbered supplies and drawings stay in the internal assembly kit.
            continue
        order[m]+=int(row["1세트 필요량"])
        if row["구분"]!="주 부품":
            count = int(row["1세트 필요량"])
            extras[m]+=count
            if m=="261":
                destinations = [("01_LISN","J20"),("02_ISN2","J20"),("02_ISN4","J20")]
            elif m in ("009021N00006000185","VC-687-16"):
                destinations = [("02_ISN2","SW1"),("02_ISN4","SW1")]
            else:
                prefix,refs = row["보드·위치별 배분"].split(" ",1)
                destinations = [(next(b for b in board_names if b.startswith(prefix+"_")),refs)]
            require(count%len(destinations)==0, m,"accessory split")
            for board,refs in destinations:
                pack.setdefault((board,m,"부속"),[]).append((refs,count//len(destinations)))
    require(main+extras==order and len(order)==30 and set(smt)&set(order)=={SHARED}, "hand quantities")
    require(order[bom.WIRE]==bom.WIRE_METRES and order["RJE591885401"]==4 and order["RJHSE5380"]==1, "wire and RJ45 quantities")
    require({k for k,v in supplier.items() if v[1]==SHARED}=={("01_LISN",r) for r in ("R21","R24","R30","R31")}
            and manual["08_OSL","R5"][1]==SHARED and order[SHARED]==1 and order[TEST]==2, "shared part")
    catalogue = bom.rows(QUOTE/"BOM.csv")
    require(len(catalogue)==len(set(order)|set(smt))==86, "85 MPNs and one wire specification")
    purchase = []
    parts = {r["제조사 품번"]:r for r in catalogue}
    require(set(parts)==set(order)|set(smt), "unmatched manufacturer number")
    for m,r in parts.items():
        test = 5 if m==TEST else 0
        require([int(r[k]) for k in ("별도 납품","위탁 실장","수작업 주 부품","부속 및 자재","검증용","업체 조달 합계")]==
                [order[m]+test,smt[m],main[m],extras[m],test,order[m]+test+smt[m]],m)
        purchase.append([m,r["제조사"],order[m]+smt[m]+test,r["단위"],smt[m],order[m]+test,
                         main[m],extras[m],test,r["사양"]])
    purchase.sort(key=lambda r:(r[0]!=SHARED,r[0]!=TEST,not r[5],r[1],r[0]))
    wire = next(r for r in purchase if r[0]==bom.WIRE)
    purchase.remove(wire)
    purchase.insert(4,wire)
    pack["검증",TEST,"시험선"]=[("직렬 1개 + 병렬 4개",5)]
    packing,packed = [],Counter()
    for (b,m,kind),items in sorted(pack.items()):
        count = sum(n for label,n in items)
        packed[m]+=count
        packing.append([b,m,count,parts[m]["단위"],kind,parts[m]["사양"]," · ".join(label for label,n in items)])
    require(packed==order+Counter({TEST:5}) and len(packed)==30, "loose parts by bag")
    require({b for b,m,k in pack}==set(board_names)|{"검증"}, "missing bag")
    require(all((b,m,"주 부품") in pack for (b,ref),(method,m) in manual.items()
                if m!="수제"), "missing by board")
    audit.append(["합계","7종 8장",*[sum(r[j] for r in audit) for j in range(2,6)]])
    # Preserve both quantities on the same row if an MPN is also delivered loose.
    supplier_rows = [[r[1],r[0],r[9],r[3],r[4],r[5]] for r in sorted(purchase,key=lambda r:not r[4])]
    return {"purchase":purchase, "packing":packing, "audit":audit, "supplier":supplier_rows}


def check_excel(path, data):
    from openpyxl import load_workbook
    with ZipFile(path) as z:
        require(z.testzip() is None,"XLSX CRC")
    # Some XLSX writers omit the dimension element. Read actual cells before checking bounds.
    book = load_workbook(path)
    try:
        require(book.sheetnames==["BOM"], "only the supplier sheet belongs in the RFQ")
        sheet = book["BOM"]
        last = 5+len(data["supplier"])
        require(sheet.max_column==7 and sheet.max_row==last, "supplier table size")
        require([t.ref for t in sheet.tables.values()]==[f"B5:G{last}"], "supplier filter range")
        header,*entries = sheet.iter_rows(min_row=5,min_col=2,values_only=True)
        require(header==("제조사","품번","사양","단위","SMT","별도 납품"), "supplier headers")
        for actual,expected in zip(entries,data["supplier"],strict=True):
            require(list(actual)==expected, "vendor BOM",actual,expected)
    finally:
        book.close()


def check_detail(data):
    from openpyxl import load_workbook
    book = load_workbook(DETAIL,read_only=True,data_only=True)
    tabs = {"전체 조달":"purchase","별도 납품":"packing","기판 대조":"audit"}
    require(book.sheetnames==list(tabs), "internal workbook sheets")
    for title,key in tabs.items():
        sheet = book[title]
        entries = list(sheet.iter_rows(min_row=7,min_col=2,max_col=len(data[key][0])+1,values_only=True))
        entries = [list(row) for row in entries if any(v is not None for v in row)]
        require(len(entries)==len(data[key]),title,len(entries))
        for actual,expected in zip(entries,data[key]):
            require(actual==expected, title,actual,expected)
    book.close()
    book = load_workbook(DETAIL,read_only=True)
    last = 6 + len(data["purchase"])
    for c,formula in [(4,"=SUM(F{0}:G{0})"),(7,"=SUM(H{0}:J{0})")]:
        require([row[0] for row in book["전체 조달"].iter_rows(min_row=7,min_col=c,max_col=c,max_row=last,values_only=True)]==
                [formula.format(i) for i in range(7,last+1)],"internal quantity formulas")
    book.close()


def verify(folder, expected):
    actual = {}
    expected = {JLC:expected[JLC],OEM:{**expected[OEM],BOOK:(folder/BOOK).read_bytes()}}
    for name, members in expected.items():
        with ZipFile(folder/name) as archive:
            require(archive.testzip() is None and sorted(archive.namelist())==sorted(members),name)
            actual[name] = {n:archive.read(n) for n in members}
            require(actual[name]==members,"outdated order files",name)
    require(sum(n.endswith("_PCB.zip") for n in actual[OEM])==3 and
            not any(n.startswith(BARE) or n.lower().endswith((".step",".md")) for n in actual[OEM]), "internal item in vendor scope")
    data = reconcile(actual)
    check_excel(folder/BOOK,data)
    check_detail(data)
    print(f"Verified 7 types / 8 PCBs, 175 SMT + 87 hand, 0 missing / repeated / misassigned; 85 vendor MPNs, 57 SMT / 29 packed (1 shared), verification +5, wire {bom.WIRE_METRES} m.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path)
    p.add_argument("--check", action="store_true")
    p.add_argument("--workbook",type=Path)
    args = p.parse_args()
    bom.check()
    files = r5_files()
    if args.data:
        args.data.write_text(json.dumps(reconcile(files),ensure_ascii=False),encoding="utf-8")
        return
    if not args.check:
        with TemporaryDirectory(dir=OUTPUT) as tmp:
            folder = Path(tmp)
            (folder/BOOK).write_bytes((args.workbook or OUTPUT/BOOK).read_bytes())
            for name,members in files.items():
                with ZipFile(folder/name,"w") as archive:
                    for n,raw in members.items():
                        archive.writestr(ZipInfo(n),raw,compress_type=ZIP_DEFLATED)
                    if name==OEM:
                        archive.writestr(ZipInfo(BOOK),(folder/BOOK).read_bytes(),compress_type=ZIP_DEFLATED)
            verify(folder, files)
            for name in [*files,*([BOOK] if args.workbook else [])]:
                (folder/name).replace(OUTPUT/name)
    verify(OUTPUT,files)


if __name__=="__main__":
    main()
