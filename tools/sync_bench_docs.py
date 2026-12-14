#!/usr/bin/env python3
"""Sync the offline user spec, ISN calculator, text views and agent handoff.

Run from any directory. Requires Python 3.10+ and lxml.
Use --check for a read-only comparison and --zip PATH for the ISN review package.
"""
import argparse
import csv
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
GROUPS = {"lisn":"LISN", "isn":"ISN", "probe":"프로브", "comb":"Comb", "coil":"코일 검사"}
REFERENCE_FREQ = (.15, 1.5, 30, 37.15, 62.5, 80)
BOARD_PAGES = {
    "lisn":["01_LISN", "05_Limiter", "09_CoilJig"],
    "isn":["02_ISN", "07_LPad", "08_OSL", "05_Limiter"],
    "probe":["12_H20", "13_H10", "14_H05", "15_EProbe", "16_Preamp", "05_Limiter"],
    "comb":["05_Limiter"],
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

def body(doc, config):
    lines = ["# EMC 벤치 사용자 요구사항", "",
        f"**v2.4 · {config['date']} · 설계 검토 중**　[화면용 명세](../doc/EMC_Spec.html) · [그림으로 보는 사용법](../doc/EMC_Map.html) · [보드별 문서](boards/)","",
        "이 문서와 화면용 명세는 같은 사용자 요구사항이다. 사용자와 합의한 변경은 화면용 명세에 먼저 반영하고 `python tools/sync_bench_docs.py`로 이 문서를 갱신한다. 보드별 설계 선택은 사용자 요구와 잠정 가정의 범위를 바꾸지 않는 한 보드 문서에 기록한다.",
        "",
        *[clean(p) for p in doc.xpath('//details[@class="r4scope"]/p')], "",
        "설계 가정은 후보를 비교할 기준이다. 계산만으로 실물 성능, 제작, 발주 또는 통전이 승인되지 않는다. 이번 비교는 비PoE 이더넷을 다룬다. 보호가 검증될 때까지 실제 PC와 계측기를 분리한다.", ""]
    for key, group in GROUPS.items():
        part = doc.get_element_by_id(key)
        lines += ["## "+group+" · "+clean(part.xpath('.//h1')[0]), "",
                  f"[명세 화면](../doc/EMC_Spec.html#{key}) · [사용 절차](../doc/EMC_Map.html#use/{key}/1)", ""]
        if key == "isn":
            lines += ["### 잠정 설계 가정", "",
                "제조사 4포트 모델을 반영한 전체 회로가 [Teseq ISN T8-Cat6]("+config["reference_url"]+")의 아래 공개 조건을 만족하도록 설계한다. 비실드 2쌍과 4쌍을 각각 검증한다. 4포트는 초크의 단자 네 개를 가리킨다. 30 MHz는 첫 대역에 포함한다. 실드는 별도 기준이다.", "",
                matrix(doc), "",
                "[초크 모델과 판정 조건](boards/02_ISN.md) · [설계자에게 전달할 내용](../design/ISN_Handoff.md) · [수치 데이터](../design/ISN_Target.json)", ""]
        lines += ["| 항목 | 사용자 요구사항 |", "|---|---|"]
        for item in part.xpath('.//div[@class="req"]'):
            lines.append("| "+clean(item.find("dt"))+" | "+clean(item.find("dd"))+" |")
        lines += ["", ("별도 18과 함께 쓰는 수신 기판　" if key=="comb" else "관련 기판　")+" · ".join(f"[{board_title(s)}](boards/{s}.md)" for s in BOARD_PAGES[key]), ""]
        for detail in part.xpath('.//details[@class="note"]'):
            lines += ["<details><summary>"+clean(detail.find("summary"))+"</summary>", ""]
            for p in detail.xpath(".//p"):
                label=clean(p.find("strong")) if p.find("strong") is not None else ""
                lines.append(("- **"+label+"**　" if label else "- ")+clean(p)[len(label):].strip())
            lines += ["","</details>", ""]
    return "\n".join(lines).strip()+"\n"

def evidence(doc, config, data, page, handoff):
    source = json.loads((RESULTS.parent.parent / "isn_m9/out/sources.json").read_text(encoding="utf-8"))
    check(config["status"] == "provisional_engineering_target", "review the ISN objective before changing status")
    check(config["model"]["sha256"] == source["input_s4p_sha256"] and source["input_s4p_sha256"] in handoff, "S4P file identity")
    check(config["pairs"] == [2,4] and config["model"]["port_to_pad"] == [1,4,2,3], "choke port order")
    check(config["CM_decoupling_AE_to_EUT_min_dB"] == {"0.15":35,"1.5":55,"30":55}, "decoupling points")
    expected = [(.15,30,True,[130,170],[8.5,10.5]),(30,80,False,[105,210],[7.5,11.5])]
    check(len(config["comparison"])==2, "ISN bands")
    for band, (low,high,incl,z,loss) in zip(config["comparison"],expected):
        check((band['min_MHz'],band['max_MHz'],band['min_inclusive'],band['max_inclusive']) == (low,high,incl,True), "band edges")
        check(band['Z_magnitude_ohm']==z and band['Z_phase_deg']==[-20,20] and band['VDF_dB']==loss,"ISN limits")
        for v in (f"{z[0]}~{z[1]} Ω",f"{loss[0]}~{loss[1]} dB"):
            check(v in matrix(doc) and v in handoff and v in page,v)
    product = (ROOT / "spec/boards/02_ISN.md").read_text(encoding="utf-8")
    for token in ("130~170 Ω", "105~210 Ω", "±20°", "8.5~10.5 dB","7.5~11.5 dB", "35 dB", "55 dB", "19.01 dB", "23.73 dB","29.47 dB"):
        check(token in product and token in handoff, ("ISN product spec",token))
    for token in ["T8-Cat6","J20","실드","잠정","4포트","55 dB","0.15","위상","PC","80 MHz"]:
        check(token in clean(doc.get_element_by_id("isn")) and token in page, token)
    m9 = data["M9-S4P-4"]
    check("19.01 dB" in clean(doc) and "19.01 dB" in handoff and round(m9["30"][3],2)==19.01, "30 MHz AE isolation")
    for freq in ("30","37.15","80"):
        for v in m9[freq]:
            check(f"{v:.2f}".replace("-","−") in clean(doc), (freq,v))
    for token in ['isn_t8_m9/isn_t8.kicad_pcb','isn_t8_m9/isn_t8.kicad_sch']:
        path = ROOT / 'hw/isn' / token
        check(sha256(path.read_bytes()).hexdigest()==source['board' if token.endswith('pcb') else 'schematic'], token)

def check_receiver(doc, page, data):
    snap=json.JSONDecoder().raw_decode(page.split("const SNAP=",1)[1])[0]
    live=page.split("const field=(()=>{",1)[1]
    check(len(data)==8 and all(len(rows)==6 for rows in data.values()),'legacy M1/M9 comparison')
    check(all(set(map(float,rows))==set(REFERENCE_FREQ) for rows in data.values()),'ISN frequencies')
    check('12종 13장' in page and '12종 13장' in clean(doc),'scope')
    check('05A에는' in page and '05B는' in page,'RX selection')
    check('증폭부 자체의 과출력을 먼저 제한' in clean(doc.get_element_by_id('probe')),'amp limits own output')
    for key in GROUPS:
        part=clean(doc.get_element_by_id(key))
        if key=='coil':
            check('송신 중인 포트' in part and '09 검사 지그' in part,'separate coil test')
            continue
        check(('05B' if key=='isn' else '05A') in part,key)
        for token in ['별도 전원선 없이','큰 과입력에서는 VNA가 손상되지','제한하거나 끊는 방식 모두 허용','고정 감쇠 패드 없이','정격 50 Ω 시험 부하','최소 기준 신호','J2의 직류','단선']:
            if token=='단선' and key in ['comb','probe']:
                continue
            check(token in part,(key,token))
        for token in ['저항망','감쇠기 고장','LED 점검','감쇠 두 단','감쇠기 1단']:
            check(token not in part,(key,token))
    for token in ['감쇠기 1단','저항망 직류','RX M3','M3 전용','LED 점검','38.28 dB','06 → 05','저장한 경로를 복원','J8 두 핀','SW1~4','판넬 2 D판']:
        check(token not in live,token)
    for token in ['RX M4','M2.2a','02 ISN R1','J4.2와 J8.2','M4.1 단독','−8 dBm','05 보호·감도','0.011~0.060','R5','전류 프로브','아직 연결하지 않습니다']:
        check(token in live,token)
    check("if(v==='reamp'){m.amp=false;" in live,'restart')
    check('m.profile=!m.profile;m.amp=false' in live,'invalid conditions')
    for key in ['limiter','amp','h20','h10','h05','e']:
        img=snap['imgs'][key].split(',',1)[1]
        ET.fromstring(base64.b64decode(img,validate=True))
    check(snap['A']['limiter']=={'w':38,'h':38,'ports':{'J1':[19,0],'J2':[19,38]}},'M4 outline/ports')
    check(snap['A']['amp']['w']==snap['A']['amp']['h']==110,'R5 outline')
    check(len([k for k in snap['B'] if k.startswith('05')])==2,'two copies')
    for k in ['05A','05B']:
        check('RX M4' in snap['B'][k]['code'],k)
    for k in ['W7','W9','G1','N2']:
        check('리미터' in str(snap['W'][k]),k)
    check('05A J1' in snap['P']['amp'][2]['desc'],'J3 output')
    for k in ['lisn','isn','probe','comb','coil']:
        check(doc.get_element_by_id(k).xpath('.//h1'),k)
    for link in doc.xpath('//a/@href'):
        if link.startswith('http'):continue
        if link.startswith('#'):
            check(doc.get_element_by_id(link[1:],None) is not None,link)
        else:
            check((SPEC.parent/link.split('#')[0]).exists(),link)
    for file in [*ROOT.glob('spec/boards/*.md'),*ROOT.glob('design/*.md')]:
        for link in re.findall(r'\]\(([^)]+)\)',file.read_text(encoding='utf8')):
            if link.startswith('http'):continue
            check((file.parent/link.split('#')[0]).exists() or link=='../spec.md',(file,link))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--zip",type=Path)
    args=parser.parse_args()
    s=SPEC.read_text(encoding="utf8")
    doc=html.fromstring(s)
    config=json.loads(doc.get_element_by_id("isn-comparison-v21").text)
    text=doc.xpath('//div[@class="askinner"]/textarea')[0].text_content().strip()
    page=MAP.read_text(encoding="utf8")
    data=samples()
    goals=s[s.index('<div class="goals">'):s.index('<div class="designside">')].strip()
    a=page.index('<div class="goals">',page.index('id="goaldlg"'))
    b=page.index('<div id="panel21">',a)
    page=page[:a]+goals+page[b:]
    a=page.index('const comparison=')+len('const comparison=')
    b=page.index(';\nconst fDemo=',a)
    page=page[:a]+json.dumps(data,ensure_ascii=False,separators=(',',':'))+page[b:]
    evidence(doc,config,data,page,text)
    check_receiver(doc,page,data)
    files = {MAP:page,ROOT/'spec/spec.md': body(doc, config),
             ROOT/'design/ISN_Handoff.md':"# 02 ISN 독립 검토 요청\n\n"+text.replace("\n• ","\n- ")+"\n",
             ROOT/'design/ISN_Target.json':json.dumps(config,ensure_ascii=False,indent=2)+"\n"}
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
    print("EMC v2.4 verified: R5 paths, 5 procedures and 48 historical comparison points.")
if __name__=='__main__':
    main()
