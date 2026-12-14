#!/usr/bin/env python3
"""Sync the offline user spec, ISN calculator and text views. Verify the separate design records.

Run from any directory. Requires Python 3.10+ and lxml.
Use --check for a read-only comparison and --zip PATH for the ISN review package.
"""
import argparse
import csv
from html import escape
from hashlib import sha256
from zipfile import ZipFile, ZIP_DEFLATED
import json
from pathlib import Path
import re
import base64
import xml.etree.ElementTree as ET
from lxml import html

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "doc/EMC_Spec.html"
MAP = ROOT / "doc/EMC_Map.html"
RESULTS = ROOT / "sim/isn_80/out"
GROUPS = {"lisn":"LISN", "isn":"ISN", "probe":"프로브", "coil":"코일 검사"}
REFERENCE_FREQ = (.15, 1.5, 30, 37.15, 62.5, 80)
BOARD_PAGES = {
    "lisn":["01_LISN", "05_Limiter", "09_CoilJig"],
    "isn":["02_ISN", "07_LPad", "08_OSL", "05_Limiter"],
    "probe":["12_H20", "13_H10", "14_H05", "15_EProbe", "16_Preamp", "05_Limiter"],
    "coil":["09_CoilJig","01_LISN"]
}

def read_csv(name):
    with (RESULTS / name).open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)

def check(condition, what):
    if not condition:
        raise ValueError(what)

def samples():
    data = {}
    for row in read_csv("curves.csv"):
        if row["prototype"] not in ("M1", "M9"):
            continue
        freq = float(row["MHz"])
        if freq not in REFERENCE_FREQ:
            continue
        k = "-".join((row["prototype"], row["model"], row["pairs"]))
        points = data.setdefault(k, {})
        check(freq not in points, (k, freq))
        points[freq] = [round(float(row[v]), 6) for v in ("ohm", "deg", "loss_dB")]
    for row in read_csv("isolation.csv"):
        freq = float(row["MHz"])
        if freq in (.15, 1.5, 30):
            k = "-".join((row["board"], row["model"], row["pairs"]))
            data[k][freq].append(round(float(row["dB"]), 6))
    check(len(data) == 8, "M1/M9 × 2/4 pairs × two models")
    for k, points in data.items():
        check(set(points) == set(REFERENCE_FREQ), k)
        for freq, values in points.items():
            check(len(values) == (4 if freq <= 30 else 3), (k, freq))
    return {k:{f"{f:g}": pts[f] for f in REFERENCE_FREQ} for k, pts in data.items()}

def clean(node):
    return " ".join(node.text_content().split()).replace("|", "\\|")

def matrix(doc):
    rows = doc.xpath('//div[@class="goals"]//tr')
    lines = ["| "+" | ".join(clean(c) for c in row)+" |" for row in rows]
    lines.insert(1, "|---|---:|---:|")
    checks = [clean(node) for node in doc.xpath('//div[@class="goals"]//div[@class="checks"]/div')]
    lines += ["", "통신 상대에서 센서로 넘어오는 공통모드 잡음의 최소 차단량은 다음 세 점에서 확인한다.", ""]
    lines += ["- "+s.replace("MHz","MHz에서 ") for s in checks]
    return "\n".join(lines)

def board_title(stem):
    return (ROOT / "spec/boards" / (stem+".md")).read_text(encoding="utf8").splitlines()[0].removeprefix("# ")

def notes(part):
    lines = []
    for detail in part.xpath('.//details[@class="note"]'):
        lines += ["<details><summary>"+clean(detail.find("summary"))+"</summary>", ""]
        for p in detail.xpath(".//p"):
            label=clean(p.find("strong")) if p.find("strong") is not None else ""
            lines.append(("- **"+label+"**　" if label else "- ")+clean(p)[len(label):].strip())
        lines += ["","</details>", ""]
    return lines

def rules(doc):
    return [(clean(li.find(".//h3")), clean(li.find(".//p")))
            for li in doc.get_element_by_id("common").xpath('.//section[@class="rulegroup"]/ol/li')]

def references(doc):
    for item in doc.get_element_by_id("common").xpath('.//div[@class="model"]'):
        link = item.find("h3/a")
        required, reference = item.findall("p")
        check(clean(required.find("b"))=="R5 판정" and clean(reference.find("b"))=="참고", clean(link))
        yield (clean(item.find("h3/span")), clean(link), link.get("href"),
               clean(required).removeprefix("R5 판정 "), clean(reference).removeprefix("참고 "))

def map_scope(doc):
    # The walk-through also needs to work offline on its own.
    rows = [f"<li><b>{escape(title)}</b> {escape(value)}</li>" for title, value in rules(doc)]
    refs = [f'<p><b>{escape(key)} · <a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{escape(name)}</a></b>'
            f'<br><b>R5 판정</b> {escape(required)}<br><b>참고</b> {escape(reference)}</p>'
            for key, name, url, required, reference in references(doc)]
    return "\n".join(["<ol>", *rows, "</ol>", "<h3>기준 제품과 적용 범위</h3>", *refs])

def body(doc, config):
    common = doc.get_element_by_id("common")
    lines = ["# EMC 벤치 사용자 요구사항", "",
        f"**{config['document']} · {config['date']}**　[화면용 명세](../doc/EMC_Spec.html#common) · [R5 사용 절차서](../doc/EMC_Map.html) · [보드별 문서](boards/)","",
        "## "+clean(common.find(".//h1")), "",
        *[f"{i}. **{title}**　{value}" for i,(title,value) in enumerate(rules(doc),1)], ""]
    notice = common.xpath('.//div[@class="notice"]')[0]
    lines += [f"**{clean(notice.find('b'))}**　{clean(notice.find('p'))}", "",
              "### 기준 제품과 적용 범위", "",
              "| 측정 장치와 기준 제품 | R5 판정 | 참고 |", "|---|---|---|",
              *[f"| {key} · [{name}]({url}) | {required} | {reference} |"
                for key,name,url,required,reference in references(doc)], "",
              *notes(common)]
    for key, group in GROUPS.items():
        part = doc.get_element_by_id(key)
        heading = clean(part.xpath('.//h1')[0])
        guide = f"[사용 절차](../doc/EMC_Map.html#guide/{key}) · [그림 예시](../doc/EMC_Map.html#use/{key}/1)"
        lines += ["## "+(heading if heading.startswith(group+" · ") else group+" · "+heading), "",
                  f"[명세 화면](../doc/EMC_Spec.html#{key}) · {guide}", ""]
        if key == "isn":
            lines += ["### 비실드 데이터선 · 2쌍과 4쌍", "",
                clean(part.xpath('.//div[@class="goals"]/p')[0])+" 실드 경로는 별도 기준을 적용한다.", "",
                matrix(doc), "",
                "[기판별 판정과 조립 조건](boards/02_ISN.md)", ""]
        lines += ["| 항목 | 사용자 요구사항 |", "|---|---|"]
        for item in part.xpath('.//div[@class="req"]'):
            lines.append("| "+clean(item.find("dt"))+" | "+clean(item.find("dd"))+" |")
        lines += ["", "관련 기판　"+" · ".join(f"[{board_title(s)}](boards/{s}.md)" for s in BOARD_PAGES[key])]
        lines += notes(part)
    lines += ["---", "", "원본은 [화면용 명세](../doc/EMC_Spec.html)다. 변경 후 `python tools/sync_bench_docs.py`로 이 문서와 사용 절차의 공통 기준을 갱신한다."]
    return "\n".join(lines).strip()+"\n"

def evidence(doc, config, data, page, handoff):
    source = json.loads((RESULTS.parent.parent / "isn_m9/out/sources.json").read_text(encoding="utf-8"))
    check(config["status"] == "provisional_engineering_target", "review the ISN objective before changing status")
    check(config["model"]["sha256"] == source["input_s4p_sha256"] and source["input_s4p_sha256"] in handoff, "S4P file identity")
    check(config["pairs"] == [2,4] and config["model"]["port_to_pad"] == [1,4,2,3], "choke port order")
    check(config["CM_decoupling_AE_to_EUT_min_dB"] == {"0.15":35,"1.5":55,"30":55}, "decoupling points")
    expected = [(.15,30,True,[130,170],[8.5,10.5]),(30,80,False,[105,210],[7.5,11.5])]
    check(len(config["comparison"])==2, "ISN bands")
    check([band["r5_use"] for band in config["comparison"]]==["required","reference_only"], "ISN band roles")
    for band, (low,high,incl,z,loss) in zip(config["comparison"],expected):
        check((band['min_MHz'],band['max_MHz'],band['min_inclusive'],band['max_inclusive']) == (low,high,incl,True), "band edges")
        check(band['Z_magnitude_ohm']==z and band['Z_phase_deg']==[-20,20] and band['VDF_dB']==loss,"ISN limits")
        for v in (f"{z[0]}~{z[1]} Ω",f"{loss[0]}~{loss[1]} dB"):
            check(v in matrix(doc) and v in handoff and v in page,v)
    product = (ROOT / "spec/boards/02_ISN.md").read_text(encoding="utf-8")
    for token in ("130~170 Ω", "105~210 Ω", "±20°", "8.5~10.5 dB","7.5~11.5 dB", "35 dB", "55 dB"):
        check(token in product and token in handoff, ("ISN product spec",token))
    isn = clean(doc.get_element_by_id("isn"))
    for token in ["T8-Cat6","J20","실드","필수","참고","보호캡","55 dB","0.15","위상","80 MHz"]:
        check(token in isn and token in page, token)
    for token in ("M9", "복사", "openEMS", "전류 프로브"):
        check(token not in isn, ("design history in user spec", token))
    check("기성품" in isn and "기성품" in handoff and "off-the-shelf" in config["status_current"], "ISN stock hardware")
    check("보호용 고정 감쇠기" in isn and "05B" in isn and "SMA 외피" in isn, "ISN receiver protection")
    check("R1.2" in isn and "R1.2" in config["status_current"] and "격벽" not in isn, "ISN R1.2")
    for freq, limit in config["CM_decoupling_AE_to_EUT_min_dB"].items():
        check(f"{freq} MHz에서 {limit} dB 이상" in matrix(doc), ("AE isolation",freq))
    # Retain the independent historical checks in the engineering handoff.
    m9 = data["M9-S4P-4"]
    check(round(m9["30"][3],2)==19.01, "M9 30 MHz AE isolation")
    for freq in ("30","37.15","80"):
        for v in m9[freq]:
            check(f"{v:.2f}".replace("-","−") in handoff, (freq,v))
    for token in ['isn_t8_m9/isn_t8.kicad_pcb','isn_t8_m9/isn_t8.kicad_sch']:
        path = ROOT / 'hw/isn' / token
        # Git can check out these KiCad text files with CRLF on Windows.
        check(sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()==source['board' if token.endswith('pcb') else 'schematic'], token)

def current_samples():
    source = ROOT / "hw/bench_r5/isn/M42/nominal.csv"
    fields = ("Zmin_ohm", "Zmax_ohm", "absphase_deg", "lossmin_dB", "lossmax_dB",
              "iso015_dB", "iso15_dB", "iso30_dB")
    samples = {}
    with source.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["model"] == "WE4" and row["load"] in ("M4_0.00m", "M4_0.46m"):
                key = row["pairs"] + "-" + row["load"][3:-1]
                check(key not in samples, key)
                samples[key] = {field: float(row[field]) for field in fields}
    check(set(samples) == {"2-0.00","2-0.46","4-0.00","4-0.46"}, "ISN R1.2 samples")
    return samples

def check_receiver(doc, page):
    snap=json.JSONDecoder().raw_decode(page.split("const SNAP=",1)[1])[0]
    live=page.split("const field=(()=>{",1)[1]
    current = {"01","02-2P","02-4P","05A","05B","07","08","09","12","13","14","15","16"}
    check(set(snap["B"]) == current, "R5 board list")
    check({p.stem for p in (ROOT / "spec/boards").glob("*.md")} ==
          {name for names in BOARD_PAGES.values() for name in names}, "board pages")
    check(set(json.JSONDecoder().raw_decode(live.split("cases=",1)[1])[0]) == set(GROUPS), "walkthroughs")
    check('12종 13장' in page and '12종 13장' in clean(doc),'scope')
    check('05A에는' in page and '05B는' in page,'RX selection')
    probe = clean(doc.get_element_by_id('probe'))
    check('증폭·우회·무전원 모두 05A' in probe and '출력 제한은 선택 사항' in probe, '05A protects both paths')
    check('전원·바이어스 이상 시 증폭을 끄는 기능' in probe, 'amplifier shutdown')
    # Board comparisons and installed-path safety have different reference planes.
    models = list(references(doc))
    for key, _, _, required, _ in models[:2]:
        check('수신기 보호용 고정 감쇠를 뺀 구성' in required and 'J5 전달 손실' in required, key)
    check('J10(50 Ω)' in models[2][3] and '8.5~10.5 dB' in models[2][3], 'ISN division')
    check('J2에서 J3까지' in models[4][3] and '05A' in models[4][3] and '20.2 dB' in models[4][4], 'amplifier gain and sensitivity')
    common = clean(doc.get_element_by_id('common'))
    check(len(rules(doc))==12 and len(list(references(doc)))==5, 'R5 rules and comparison products')
    for token in ['별도 전원선 없이','큰 과입력에서는 VNA가 손상되지','제한하거나 끊는 방식 모두 허용','필요한 고정 감쇠는 경로별로 허용','05가 VNA의 최종 RF 보호','01 J5, 02 J10, 16 J2→J3','손실을 계산으로 빼서 합격 처리하지','독립 정격 50 Ω 시험 부하','최소 기준 신호','J2의 직류','단선','절대 전압','반복 편차','0603은 제거만','0805 이상은 탈부착','정전기']:
        check(token in common,('common',token))
    for token in ('고정 감쇠 패드 없이', '증폭부 자체의 과출력을 먼저 제한'):
        check(token not in common + probe, ('obsolete placement rule', token))
    for key in GROUPS:
        part=clean(doc.get_element_by_id(key))
        if key=='coil':
            check('송신 중인 포트' in part and '09 검사 지그' in part,'separate coil test')
            continue
        check(('05B' if key=='isn' else '05A') in part,key)
        for token in ['저항망','감쇠기 고장','LED 점검','감쇠 두 단','감쇠기 1단']:
            check(token not in part,(key,token))
    for token in ['감쇠기 1단','저항망 직류','RX M3','M3 전용','LED 점검','38.28 dB','06 → 05','저장한 경로를 복원','J8 두 핀','SW1~4','판넬 2 D판']:
        check(token not in live,token)
    for token in ['RX M4','M2.4','02 ISN R1.2','실드형 RJ45','M4.2 단독','프리앰프 R5.4','고정 감쇠기 없이','05 보호·감도','16.087~16.136','R5','RF 과입력 제한','아직 연결하지 않습니다']:
        check(token in live,token)
    check("if(v==='reamp'){m.amp=false;" in live,'restart')
    check('m.profile=!m.profile;m.amp=false' in live,'invalid conditions')
    for key in ['limiter','amp','h20','h10','h05','e']:
        img=snap['imgs'][key].split(',',1)[1]
        ET.fromstring(base64.b64decode(img,validate=True))
    check(snap['A']['limiter']=={'w':38,'h':38,'ports':{'J1':[19,0],'J2':[19,38]}},'M4 outline/ports')
    check(snap['B']['16']['code']=='Preamp_GALI74 · R5.4','current preamp assembly')
    check(snap['A']['amp']['w']==snap['A']['amp']['h']==110,'R5 outline')
    check(len([k for k in snap['B'] if k.startswith('05')])==2,'two copies')
    for k in ['05A','05B']:
        check('RX M4' in snap['B'][k]['code'],k)
    check('05A J1' in snap['P']['amp'][2]['desc'],'J3 output')
    for k in GROUPS:
        check(doc.get_element_by_id(k).xpath('.//h1'),k)
    for link in doc.xpath('//a/@href'):
        if link.startswith('http'):continue
        if link.startswith('#'):
            check(doc.get_element_by_id(link[1:],None) is not None,link)
        else:
            check((SPEC.parent/link.split('#')[0]).exists(),link)

def check_board_drawings(bench, screens):
    # The screens recolor KiCad SVGs and sometimes add a background behind the copper.
    sources = {path.name: path for path in bench.rglob("*.svg")}

    def shapes(svg):
        coordinates = "d points x y width height cx cy r rx ry transform".split()
        return [(element.tag.split("}")[-1], *(element.get(k) for k in coordinates))
                for element in ET.fromstring(svg).iter()
                if element.tag.split("}")[-1] in {"path", "circle", "ellipse", "polygon", "polyline", "rect"}]

    for screen, images, count in screens:
        matched = set()
        for url in images:
            if not url.startswith("data:image/svg+xml;base64,"):
                continue
            svg = base64.b64decode(url.split(",", 1)[1], validate=True)
            title = re.search(br"SVG Image created as ([^ ]+) date", svg)
            if not title or title[1].decode() not in sources:
                continue
            name = title[1].decode()
            expected = shapes(sources[name].read_bytes())
            actual = shapes(svg)
            if len(actual) == len(expected) + 1 and actual[0][0] == "rect":
                actual = actual[1:]
            check(actual == expected, (screen, name, "outdated drawing"))
            matched.add(name)
        check(len(matched) == count, (screen, "board drawings", matched))


def check_catalog(doc, page, config):
    directory = SPEC.parent
    catalog = json.loads((directory / "reports.json").read_text(encoding="utf8"))
    landing = html.fromstring((directory / "index.html").read_text(encoding="utf8"))
    cards = landing.xpath('//a[@class="card"]')
    check(len(catalog) == len(cards) == 3, "R5 document catalog")
    for record, card in zip(catalog, cards):
        path = record.get("path", f"reports/{record['slug']}/index.html")
        check(path == card.get("href") and (directory / path).is_file(), path)
        check(bool(card.xpath("ancestor::details")) == bool(record.get("archive")), ("archive", path))
        for key, field in [("date", ".//span[1]"), ("status", ".//span[2]"),
                           ("title", "./h2"), ("summary", "./p")]:
            check(clean(card.xpath(field)[0]) == record[key], (path, key))

    version = config["document"].split()[-1]
    check(version in clean(doc.find(".//header")) and version in clean(landing.find(".//main/section")), "spec version")
    check(version in html.fromstring(page).xpath('//span[@class="v21label"]/text()')[0], "map version")
    for record in catalog:
        if record.get("path") in (SPEC.name, MAP.name):
            check(version in record["status"], record["path"])

    bench = ROOT / "hw/bench_r5"
    with (bench / "quote/scope.csv").open(encoding="utf-8-sig", newline="") as stream:
        quote = list(csv.DictReader(stream))
    qty = sum(int(row["qty"]) for row in quote)
    smt = sum(int(row["qty"]) * int(row["SMT_per_board"]) for row in quote)
    overview = html.fromstring((bench / "EMC_13_R5.html").read_text(encoding="utf8"))
    counts = [f"{len(quote)}종", f"{qty}장", f"{smt}곳"]
    check(overview.xpath('//div[@class="metric"]/strong/text()') == counts, "overview vs quote")
    with (bench / "quote/BOM.csv").open(encoding="utf-8-sig", newline="") as stream:
        parts = list(csv.DictReader(stream))
    for n in (len(parts), *(sum(int(r[k]) > 0 for r in parts) for k in ("직접 구매", "위탁 실장"))):
        check(f"{n}품번" in clean(landing), ("catalog vs BOM", n))
    with (bench / "quote/model_results.csv").open(encoding="utf-8-sig", newline="") as stream:
        gains = {r["Parameter"]:float(r["Value"]) for r in csv.DictReader(stream)
                 if r["Board"] == "16_AMP" and r["Case"] == "100MHz" and r["Unit"] == "dB"}
    for key, node in [("AMP_with_05", "ampGain"), ("BYP_with_05", "bypassGain")]:
        cell = overview.get_element_by_id(node)
        check(float(cell.get("data-db")) == gains[key], ("overview slider", key))
        check(f"{abs(gains[key]):.2f} dB" in clean(cell), ("overview gain", key))
    for key in ("AMP_KEMET", "AMP_with_05"):
        gain = f"{gains[key]:.2f} dB"
        for text in [clean(overview), page.split("const desk=(()=>{", 1)[1],
                     (bench / "preamp/README.md").read_text(encoding="utf8"),
                     (ROOT / "test/R5_PROCEDURE_REVIEW.md").read_text(encoding="utf8")]:
            check(gain in text, ("purchase model at 100 MHz", key, gain))
    check(version in clean(overview.find(".//header")), "overview version")
    check_board_drawings(bench, [
        ("spec", doc.xpath("//img/@src"), 2),
        ("map", re.findall(r'data:image/svg\+xml;base64,[A-Za-z0-9+/=]+', page), 9),
        ("overview", overview.xpath("//img/@src"), 6),
    ])
    for text, name in [(clean(landing), "index"), (clean(overview), "overview"),
                       (page.split("const field=(()=>{", 1)[1], "map")]:
        for board in ("M2.4", "R1.2", "M4.2", "R5.4"):
            check(board in text, (name, board))
    for file in [ROOT / "README.md", bench / "README.md", bench / "quote/README.md",
                 ROOT / "ai/STATE.md", ROOT / "ai/TASKS.md", ROOT / "test/documents.md"]:
        text = file.read_text(encoding="utf8").split("<details>", 1)[0]
        check(all(count in text for count in counts), (file, counts))

    # A misspelled fragment in the standalone Map silently falls back to page 1.
    sheets = re.findall(r"^\s*doc\('([a-z]+)',", page.split("const desk=(()=>{", 1)[1], re.M)
    check(len(set(sheets)) == len(sheets) == 15, "R5 operating sheets")

    def check_local(file, link):
        if link.startswith(("http", "#", "data:")):
            return
        path, _, fragment = link.partition("#")
        check((file.parent / path).exists(), (file, link))
        if path.endswith(MAP.name) and fragment.startswith("guide/"):
            check(fragment[6:] in sheets, (file, link))

    for file, tree in [(SPEC, doc), (directory / "index.html", landing),
                       (bench / "EMC_13_R5.html", overview)]:
        for link in tree.xpath("//a/@href"):
            check_local(file, link)

    # The old panel records and the standalone ZIP have a different scope.
    files = [ROOT / "README.md", ROOT / "ai/STATE.md", ROOT / "ai/TASKS.md",
             ROOT / "spec/spec.md", directory / "measurement-data-format.md",
             *ROOT.glob("ai/work/R5*.md"), *ROOT.glob("spec/boards/*.md"),
             *ROOT.glob("test/*.md"), *ROOT.glob("design/*.md"), *bench.rglob("*.md")]
    for file in files:
        source = body(doc, config) if file == ROOT / "spec/spec.md" else file.read_text(encoding="utf8")
        text = source.split("<summary>2026-12-12까지의 기록", 1)[0]
        for link in re.findall(r'\]\(([^)]+)\)', text):
            check_local(file, link)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--zip",type=Path)
    args=parser.parse_args()
    s=SPEC.read_text(encoding="utf8")
    doc=html.fromstring(s)
    config=json.loads((ROOT/'design/ISN_Target.json').read_text(encoding='utf8'))
    text=(ROOT/'design/ISN_Handoff.md').read_text(encoding='utf8')
    page=MAP.read_text(encoding="utf8")
    data=samples()
    marker='<!-- r5-scope -->'
    a=page.index(marker)+len(marker)
    b=page.index('<!-- /r5-scope -->',a)
    page=page[:a]+"\n"+map_scope(doc)+"\n"+page[b:]
    goals=s[s.index('<div class="goals">'):s.index('<div class="designside">')].strip()
    a=page.index('<div class="goals">',page.index('id="goaldlg"'))
    b=page.index('<div id="panel21">',a)
    page=page[:a]+goals+page[b:]
    a=page.index('const comparison=')+len('const comparison=')
    b=page.index(';\nfunction compare21(',a)
    page=page[:a]+json.dumps(current_samples(),ensure_ascii=False,separators=(',',':'))+page[b:]
    evidence(doc,config,data,page,text)
    check_receiver(doc,page)
    check_catalog(doc,page,config)
    files = {MAP:page,ROOT/'spec/spec.md': body(doc, config)}
    for p, val in files.items():
        if p.exists() and p.read_text(encoding='utf8')==val:
            continue
        if args.check:
            raise SystemExit('Out of sync: '+str(p))
        p.write_bytes(val.encode('utf8'))
    if args.zip:
        args.zip.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(args.zip,'w',compression=ZIP_DEFLATED,compresslevel=9) as out:
            for p in (SPEC,MAP,ROOT/'design/ISN_Target.json',ROOT/'design/ISN_Handoff.md'):
                out.write(p,p.name)
            for f in ('curves.csv','isolation.csv','extra.csv','summary_tests.csv','proposals.csv'):
                out.write(RESULTS/f,'data/'+f)
            out.write(RESULTS.parent/'ISN_80_Study.html','ISN_80_Study.html')
            out.writestr('README.txt','두 HTML을 같은 폴더에 풀고 EMC_Spec.html부터 연다. ISN_Handoff.md는 독립 검토 요청문이다.\nISN_80_Study.html은 기존 계산의 근거다. 현행 조건은 EMC_Spec.html과 ISN_Target.json을 따른다.\ncurves.csv에서 prototype M1 및 M9가 기판별 계산이다. isolation.csv는 상대편 차단량이다.\nproposals.csv의 tap과 sense는 가정한 A와 B다. extra.csv의 feed_0p15는 직접 결합 0.15 pF 가정이다.\nsummary_tests.csv의 건수는 선정한 매개변수 사례 수다. 실측이나 생산 수율을 뜻하지 않는다.\n전체 회로 및 계산 자료는 https://github.com/ckh7488/emc_bench 의 hw, sim/isn_m9, sim/isn_80에 있다.\n')
    print(config['document'], "verified: catalog, R5 quote totals, 17 SVG drawings, local links, 15 operating sheets, 12 rules, 5 reference products, 4 walkthroughs and 4 ISN R1.2 cases.")
if __name__=='__main__':
    main()
