#!/usr/bin/env python3
"""Sync the offline user spec, LISN/ISN comparisons, text views and agent handoff.

Run from any directory. Requires Python 3.10+ and lxml.
Use --check to verify a checkout without modifying it. --zip takes a path.
"""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import html

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "doc/EMC_Spec.html"
MAP = ROOT / "doc/EMC_Map.html"
RESULTS = ROOT / "sim/isn_80/out"
GROUPS = {"lisn":"LISN", "isn":"ISN", "probe":"프로브", "comb":"Comb", "coil":"코일 검사"}
REFERENCE_FREQ = (.15, 1.5, 30, 37.15, 62.5, 80)
BOARD_PAGES = {
    "lisn":["01_LISN", "05_Limiter", "06_Attenuator", "09_CoilJig"],
    "isn":["02_ISN", "07_LPad", "08_OSL", "10_Balun", "11_DiffCal", "05_Limiter", "06_Attenuator"],
    "probe":["12_H20", "13_H10", "14_H05", "15_EProbe", "16_Preamp", "17_ProbeCal", "19_Ruler", "05_Limiter","06_Attenuator"],
    "comb":["18_Comb","05_Limiter","06_Attenuator"],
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

def lisn_data(doc):
    target=json.loads(doc.get_element_by_id('lisn-comparison-v22').text)
    part=doc.get_element_by_id('lgoals')
    labels=clean(part)
    check(target['status']=='provisional_engineering_target', 'LISN status')
    check(target['manual_rework_inch']['minimum_replace']=='0805','rework')
    a,b=target['comparison']
    check(a['MHz']==[.15,108] and a['phase_error_deg'] is None and a['reference_end_MHz']==100,'5 uH')
    check(b['MHz']==[.15,30] and b['phase_error_deg']==11.5 and b['min_isolation_dB']==40,'50 uH')
    for band in (a,b):
        check(band['Z_error_pct']==20 and band['url'] in part.xpath('.//a/@href') and band['reference'].split()[-1] in labels,'Tekbox reference')
    out=ROOT/'sim/lisn_m21/out'
    with (out/'summary.csv').open(encoding='utf8') as stream:
        rows={(r['rev'],int(r['uH']),r['group']):r for r in csv.DictReader(stream)}
    with (out/'coupling.csv').open(encoding='utf8') as stream:
        coupling=list(csv.DictReader(stream))
    with (out/'paired.csv').open(encoding='utf8') as stream:
        pair=list(csv.DictReader(stream))
    check(len(pair)==144 and sum(bool(r['ngspice_delta']) for r in pair)==16,'paired LISN sources')
    check(all(float(r['isolation_dB'])>=40 for r in pair if r['uH']=='50'),'paired 50 uH isolation')
    checks=json.loads((out/'checks.json').read_text())
    check(checks['ERC']==checks['DRC']==checks['unconnected']==checks['parity']==0,'LISN board checks')
    for name,digest in checks['sha256'].items():
        check(sha256((ROOT/'hw/lisn/lisn_m21'/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==digest,'LISN board changed: '+name)
    board=(ROOT/'hw/lisn/lisn_m21/lisn_main.kicad_pcb').read_text(encoding='utf8')
    coords={}
    for fp in board.split('\n\t(footprint ')[1:]:
        name=re.search(r'\(property "Reference" "([^"]+)"',fp)
        xy=re.search(r'\(at (-?[0-9.]+) (-?[0-9.]+)',fp)
        if name and xy:
            coords[name.group(1)]=[float(x) for x in xy.groups()]
    groups=[['R'+str(i) for i in range(13,19)],['R35','R37'],['C2','C3','C4','C5']]
    check(sorted(sum(groups,[]))==checks['changed'],'LISN highlights')
    data={'pos':[[coords[k] for k in group] for group in groups]}
    for band in (a,b):
        u=band['uH']
        row=rows['M2.1',u,'base']
        prev=rows['M2',u,'base']
        stress=rows['M2.1',u,'sensitivity']
        derate=rows['M2.1',u,'derated']
        check(row['runs']=='132' and derate['runs']=='128','LISN case counts')
        def peak(r):
            return max(abs(float(r['min_pct'])),abs(float(r['max_pct'])))
        data[u]=v=dict(part=band['reference'],band='0.15~'+str(band['MHz'][1]),mag=f"{peak(row):.2f}",
             loss=f"{float(row['vdf_min_dB']):.2f}~{float(row['vdf_max_dB']):.2f}",
             iso=f"{float(derate['min_iso_dB']):.2f}",stress=f"{float(stress['min_iso_dB']):.2f}",
             prev=f"{float(prev['max_abs_deg']) if u==50 else peak(prev):.2f}",
             now=f"{float(row['max_abs_deg']) if u==50 else peak(row):.2f}",
             lim=11.5 if u==50 else 20,span=15 if u==50 else 24)
        check(v['mag']+'%' in labels,'LISN magnitude')
        if u==5:
            for pf,key in [(.01,'light'),(.1,'heavy')]:
                vals=[float(r['isolation_dB']) for r in coupling
                      if float(r['MHz'])==100 and r['uH']=='5' and float(r['direct_pF'])==pf]
                check(len(vals)==4,'LISN 100 MHz coupling cases')
                v[key]=f"{min(vals):.2f}"
        if u==50:
            v['phase']=v['now']
            check(v['prev']+'°' in labels and v['now']+'°' in labels,'LISN phase')
            check(derate['iso_fail']=='0' and int(stress['iso_fail'])==2,'LISN isolation result changed')
        for g in ('base','individual','derated','sensitivity'):
            rec=rows['M2.1',u,g]
            check(rec['mag_fail']=='0' and rec['phase_fail'] in ('','0'),'review LISN limits')
    return target,data

def body(doc, config):
    lines = ["# EMC 벤치 사용자 요구사항", "",
        f"**v2.2 · {config['date']} · 설계 검토 중**　[화면용 명세](../doc/EMC_Spec.html) · [그림으로 보는 사용법](../doc/EMC_Map.html) · [보드별 문서](boards/)","",
        "이 문서와 화면용 명세는 같은 사용자 요구사항이다. 사용자와 합의한 변경은 화면용 명세에 먼저 반영하고 `python tools/sync_bench_docs.py`로 이 문서를 갱신한다. 보드별 설계 선택은 사용자 요구와 잠정 가정의 범위를 바꾸지 않는 한 보드 문서에 기록한다.",
        "",
        "설계 가정은 후보를 비교할 기준이다. 계산만으로 실물 성능, 제작, 발주 또는 통전이 승인되지 않는다. ISN 비교는 비PoE 이더넷을 다룬다. 보호가 검증될 때까지 실제 PC와 계측기를 분리한다.", ""]
    for key, group in GROUPS.items():
        part = doc.get_element_by_id(key)
        lines += ["## "+group+" · "+clean(part.xpath('.//h1')[0]), "",
                  f"[명세 화면](../doc/EMC_Spec.html#{key}) · [사용 절차](../doc/EMC_Map.html#use/{key}/1)", ""]
        if key == "lisn":
            goal=doc.get_element_by_id('lgoals')
            lines += ["### 잠정 설계 가정", "", clean(goal.xpath('.//p[@class="lref"]')[0]), ""]
            for index,tr in enumerate(goal.xpath('.//tr')):
                cells=[]
                for cell in tr:
                    link=cell.find('a')
                    cells.append('['+clean(link).replace(' ↗','')+']('+link.get('href')+')' if link is not None else clean(cell))
                lines.append('| '+' | '.join(cells)+' |')
                if not index:
                    lines.append('|---|---|---|')
            lines += ["",clean(goal.xpath('.//p[@class="lrule"]')[0]),"",
                      "[M2.1 회로와 확인 조건](boards/01_LISN.md) · [수치 데이터](../design/LISN_Target.json) · [계산과 한계](../sim/lisn_m21/README.md)",""]
        if key == "isn":
            lines += ["### 잠정 설계 가정", "",
                "제조사 4포트 모델을 반영한 전체 회로가 [Teseq ISN T8-Cat6]("+config["reference_url"]+")의 아래 공개 조건을 만족하도록 설계한다. 비실드 2쌍과 4쌍을 각각 검증한다. 4포트는 초크의 단자 네 개를 가리킨다. 30 MHz는 첫 대역에 포함한다. 실드는 별도 기준이다.", "",
                matrix(doc), "",
                "[초크 모델과 판정 조건](boards/02_ISN.md) · [설계자에게 전달할 내용](../design/ISN_Handoff.md) · [수치 데이터](../design/ISN_Target.json)", ""]
        lines += ["| 항목 | 사용자 요구사항 |", "|---|---|"]
        for item in part.xpath('.//div[@class="req"]'):
            lines.append("| "+clean(item.find("dt"))+" | "+clean(item.find("dd"))+" |")
        lines += ["", "관련 기판　"+" · ".join(f"[{board_title(s)}](boards/{s}.md)" for s in BOARD_PAGES[key]), ""]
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
    field = page.split("const field=(()=>{",1)[1]
    for token in ["4단 회전식","복전 시 출력 OFF","기동·복구 때는 항상", "판넬 2 D판","04C"]:
        check(token not in field,token)
    for token in ["J20","M2.1 윗면","M9 윗면","JP10 · JP12","SW1~4","05B","P2","저장 설정과 전원이 정상이면 자동 출력합니다","전원과 저장 설정","검증 전","비실드 RJ45","4포트 · 우선","±20°"]:
        check(token in field,token)
    for f in set(v for items in BOARD_PAGES.values() for v in items):
        check((ROOT/"spec/boards"/(f+".md")).exists(), f)
    for key in GROUPS:
        check(key in field and doc.xpath(f'//article[@id="{key}"]'), key)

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
    ltarget,ldata=lisn_data(doc)
    data=samples()
    pre,post='/*LISN_DATA*/','/*LISN_END*/'
    a=page.index(pre)+len(pre)
    page=page[:a]+json.dumps(ldata,ensure_ascii=False,separators=(',',':'))+page[page.index(post,a):]
    manual=ltarget['manual_rework_inch']
    check(manual==config['manual_rework_inch'] and manual['remove_only']==['0603'],'hand rework rule')
    for item in [text,clean(doc.get_element_by_id('lisn')),clean(doc.get_element_by_id('isn')),page,
                 (ROOT/'spec/boards/01_LISN.md').read_text(encoding='utf8'),(ROOT/'spec/boards/02_ISN.md').read_text(encoding='utf8')]:
        check('0805 이상' in item and '0603' in item,'manual rework')
    check('M2.1 윗면' in page and 'id="lisd"' in page and "jump('ltarget'" in page,'LISN dialog')
    goals=s[s.index('<div class="goals">'):s.index('<div class="designside">')].strip()
    a=page.index('<div class="goals">',page.index('id="goaldlg"'))
    b=page.index('<div id="panel21">',a)
    page=page[:a]+goals+page[b:]
    a=page.index('const comparison=')+len('const comparison=')
    b=page.index(';\nconst fDemo=',a)
    page=page[:a]+json.dumps(data,ensure_ascii=False,separators=(',',':'))+page[b:]
    evidence(doc,config,data,page,text)
    files = {MAP:page,ROOT/'spec/spec.md': body(doc, config),
             ROOT/'design/LISN_Target.json':json.dumps(ltarget,ensure_ascii=False,indent=2)+'\n',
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
            for p in (SPEC,MAP,ROOT/'design/LISN_Target.json',ROOT/'design/ISN_Target.json',ROOT/'design/ISN_Handoff.md'):
                out.write(p,p.name)
            for f in ('summary.csv','filter_limit.csv','curves.csv','checks.json','paired.csv','coupling.csv'):
                out.write(ROOT/'sim/lisn_m21/out'/f,'data/lisn/'+f)
            for f in ('curves.csv','isolation.csv','extra.csv','summary_tests.csv','proposals.csv'):
                out.write(RESULTS/f,'data/'+f)
            out.write(RESULTS.parent/'ISN_80_Study.html','ISN_80_Study.html')
            out.writestr('README.txt','두 HTML을 같은 폴더에 풀고 EMC_Spec.html부터 연다. LISN_Target.json과 data/lisn은 LISN M2.1 자료다. ISN_Handoff.md는 독립 검토 요청문이다.\nISN_80_Study.html은 기존 계산의 근거다. 현행 조건은 EMC_Spec.html과 ISN_Target.json을 따른다.\ncurves.csv에서 prototype M1 및 M9가 기판별 계산이다. isolation.csv는 상대편 차단량이다.\nproposals.csv의 tap과 sense는 가정한 A와 B다. extra.csv의 feed_0p15는 직접 결합 0.15 pF 가정이다.\nsummary_tests.csv의 건수는 선정한 매개변수 사례 수다. 실측이나 생산 수율을 뜻하지 않는다.\n전체 회로 및 계산 자료는 https://github.com/ckh7488/emc_bench 의 hw, sim/isn_m9, sim/isn_80에 있다.\n')
    print("EMC v2.2 verified: 5 procedures, 17 board specifications, LISN M2.1 and 48 ISN frequency/model points.")
if __name__=='__main__':
    main()
