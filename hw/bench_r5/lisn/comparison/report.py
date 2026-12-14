"""Check matched cases and render the offline comparison from the checked CSVs."""
import csv
from dataclasses import asdict
import json
import math
from compare import cases, OUT, HERE, MODELS

COUNTS = dict(grid=336, current=168, partial=168, ramps=84, rf=96, wiring=224, sensitivity=86, tail=56, fit=12)


def number(x):
    try:
        return float(x)
    except ValueError:
        return x or None


def check():
    groups = {}
    for name,n in COUNTS.items():
        with (OUT/(name+".csv")).open(encoding="utf-8") as f:
            data = [{k:number(v) for k,v in r.items()} for r in csv.DictReader(f)]
        jobs = list(cases(name))
        assert len(data) == len(set(jobs)) == n
        for q, row in zip(jobs,data):
            for k, v in asdict(q).items():
                assert row.get(k,0) == v, (q,k)
            assert all(math.isfinite(v) for v in row.values() if isinstance(v,float))
            assert row["min_V"] <= row["start_V"] <= row["peak_V"]
            assert 0 <= row["half_us"] <= row["half_total_us"]+1e-7
            assert (row["over_28p8_us"] is None) == (q.V==60)
            assert (row["load_Vpk"] is None) == (q.uH==0)
            assert (row["BAT_Apk"] is not None) == (q.uH!=0 and q.end=="05A")
            assert (row["D13_Apk"] is not None) == (q.model in ("M24","trial"))
        groups[name] = data
    lookup = {}
    output = []
    for name in ("grid","current","partial","ramps"):
        data = groups[name]
        for i in range(0,len(data),7):
            rs = data[i:i+7]
            assert [(r["model"],r["uH"]) for r in rs] == MODELS
            for k in "V A remaining_A C_uF edge_us side end event source wire_nH esr step_ns sections".split():
                assert len({r.get(k) for r in rs}) == 1
            r = rs[0]
            key = (r["V"],r["event"],r["A"],r.get("remaining_A",0),r["C_uF"],r["edge_us"])
            assert key not in lookup
            lookup[key] = rs
            if name in ("grid","current","partial"):
                assert abs(r["start_V"]-(r["V"]-.09*r["A"]))<1e-6
                assert abs(rs[1]["start_V"]-(r["V"]-.17*r["A"]))<1e-6
                assert abs(rs[2]["start_V"]-(r["V"]-.18*r["A"]))<1e-6
            fields = "peak_V min_V half_us RF_Vpk load_Vpk load_half_us".split()
            output.append([*key,[[a[k] for k in fields] for a in rs]])
    diffs = []
    for x in groups["sensitivity"]+groups["tail"]:
        if x["step_ns"] != 5 and x["tail"] == 1:
            continue
        y = lookup[x["V"],"fall",x["A"],0,x["C_uF"],x["edge_us"]][MODELS.index((x["model"],x["uH"]))]
        diffs.append([abs((x[k] or 0)-(y[k] or 0)) for k in ("peak_V","load_Vpk","half_us")])
    peak, load, span = map(max,zip(*diffs))
    assert peak < .0062 and load < .00037 and span < .18
    full = [r for k,r in lookup.items() if k[1]=="fall" and k[3]==0]
    for u, j in ((5,1),(50,2)):
        deltas = [r[j+2]["peak_V"]-r[j]["peak_V"] for r in full]
        print(u, len(deltas), "pairs, delta V", min(deltas),max(deltas))
    print(sum(COUNTS.values()),"rows. Peak, load, width deltas",peak,load,span)
    return output


PAGE = """<!DOCTYPE html>
<html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>01 LISN · 전원 과도 비교</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f0f5f6;color:#163549;font:16px/1.55 'Malgun Gothic',system-ui,sans-serif;word-break:keep-all}
main{margin:auto;max-width:1060px;padding:28px 22px}small,footer{color:#486171}header{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}
header b{color:#006a62;letter-spacing:1.3px;font-size:13px}h1{margin:18px 0 3px;letter-spacing:-.04em;font-size:clamp(25px,4vw,36px)}
p{margin:6px 0 18px}section{background:#fff;border:1px solid #dce7e9;border-radius:14px;margin-top:16px;padding:19px 21px}
.controls, .choices{display:flex;flex-wrap:wrap;gap:10px}label{flex:1;min-width:125px;font-size:13px;font-weight:700;color:#496270}
label.wide{flex:1.7;min-width:190px}select,button{font:inherit;border:1px solid #bdced0;border-radius:6px;padding:9px;background:white;color:#163549;cursor:pointer}
select{width:100%;display:block;margin-top:5px;color:#102f3a;font-size:15px}select:disabled{color:#637780;background:#edf1f3}
button{color:#006557;font-weight:700;font-size:14px;background:#ecf7f4}button:hover,button:focus{background:#d4eee8}h2{font-size:19px;margin:0 0 5px}
#finding{border-left:4px solid #05776d;background:#e0f2ed;padding:12px 16px;font-weight:700;margin-top:14px}
#context{margin:12px 0 0;color:#475d67}#bars{margin:12px 0 18px}.bar{display:grid;grid-template-columns:157px 1fr 100px;align-items:center;gap:12px;margin-bottom:9px}
.track{height:18px;background:#eef3f4;border-radius:3px;overflow:hidden}.ink{height:100%;border-radius:3px}.bar b{text-align:right;font-variant-numeric:tabular-nums}
table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}th,td{text-align:right;padding:9px 5px;border-bottom:1px solid #e2eaeb}
th{color:#4b6575}td:first-child,th:first-child{text-align:left}tr.ours{background:#e4f5ef;color:#005e55;font-weight:700}footer{font-size:13px;padding:14px 0 0}footer p{margin:5px 0}
a{color:#00685e}#legend{font-size:13px;margin:10px 0 0}#metric{max-width:240px}#colhead{margin-top:12px}
@media(max-width:690px){main{padding:15px 11px}section{padding:14px 12px}.bar{grid-template-columns:103px 1fr 80px;font-size:13px;gap:6px}.choices{gap:6px}button{font-size:12px;padding:7px}table,tbody,tr,td{display:block}thead{display:none}tr{padding:5px 8px;border:1px solid #dae5e7;margin-top:8px;border-radius:7px}td{display:flex;justify-content:space-between;padding:4px}td:first-child{font-weight:bold}td:not(:first-child)::before{content:attr(data-label);color:#476275}td:last-child{border:0}}
</style>
<main>
<header><b>EMC BENCH　/　01 LISN　/　M2.4</b><small>회로 시뮬레이션 · 실측 및 안전 승인 전</small></header>
<h1>부하가 줄면 센서 전압은 얼마나 오를까?</h1>
<p>전원 직결, Tekbox 공개 회로, 현재 기판, 미채택 검토안을 같은 전원과 배선에서 비교합니다.</p>
<div class="choices">
<button data-preset="0">부분 부하 예시</button><button data-preset="1">기존 극단 가정</button><button data-preset="2">1 A · 10 µF 비교</button><button data-preset="3">전원 켜기</button><button data-preset="4">전원 끄기</button>
</div>
<section><div class="controls">
<label>전원<select id="v"></select></label><label>선당 인덕턴스<select id="l"></select></label>
<label class="wide">사건<select id="event"></select></label><label>입력 실효 용량<select id="c"></select></label><label>전체 변화 시간<select id="s"></select></label>
</div><p id="context"></p><div id="finding" aria-live="polite"></div></section>
<section><header><h2>경로별 계산 결과</h2><select aria-label="표시할 물리량" id="metric"><option value="0">센서 최고 전압 (V)</option><option value="1">센서 최저 전압 (V)</option><option value="2">상승분의 반높이 폭 (µs)</option><option value="3">RF 포트 피크 (V)</option><option value="4">05A 뒤 부하 피크 (mV)</option><option value="5">05A 뒤 반높이 폭 (µs)</option></select></header>
<div id="bars"></div><table><thead><tr id="colhead"></tr></thead><tbody id="data"></tbody></table>
<p id="legend">폭은 최대 상승분의 절반을 넘는 주 봉우리의 길이입니다. 기준은 전원 설정값입니다. 05A 뒤는 절댓값 피크의 절반을 씁니다. 막대는 선택한 수치의 절댓값에 비례합니다.</p></section>
<footer>
<p>선택한 +선에 5 ns 동축과 05A, 출력에 50 Ω 한 개를 연결한 계산입니다. −선은 내부 49.9 Ω 또는 외부 50 Ω입니다. 직결에는 RF 경로가 없습니다.</p>
<p>둘 다 센서 실측 전입니다. 28.8 V를 센서 내량으로 쓰지 않습니다. 검토안은 제작 데이터에서 제외했습니다. 수신기의 펄스 허용치와 계측 경로는 따로 확인합니다.</p>
<p><a href="https://www.tekbox.com/product/TBL0510-1_Manual.pdf#page=2">TBL0510-1 원리도</a> · <a href="https://www.tekbox.com/product/TBL5016-1_LISN-Manual.pdf#page=3">TBL5016-1 원리도</a> · <a href="README.md">비교 근거</a> · <a href="SENSOR.md">센서 측정</a> · <a href="../../../../output/pdf/EMC_R5_Procedure.pdf">절차서</a></p></footer>
</main>
<script>
const rows=__DATA__;
const $=id=>document.getElementById(id), controls=['v','l','event','c','s'];
const events={'fall:0.32:0.1':'0.32 → 0.10 A','fall:1:0.32':'1 → 0.32 A','fall:0.32:0':'0.32 → 0 A','fall:1:0':'1 → 0 A','fall:2.5:0':'2.5 → 0 A','on:0.32:0':'전원 켜기','off:0.32:0':'전원 끄기','start_load:0.32:0':'저항 부하 투입'};
function select(id,items,label,desired){
 const el=$(id); el.replaceChildren(...items.map(x=>new Option(label(x),x)));
 if(items.includes(desired))el.value=desired;el.disabled=items.length===1;
}
const titles=['경로','최고 V','최저 V','센서 폭 µs','RF 피크 V','05A 뒤 mV','부하 폭 µs'];
$('colhead').innerHTML=titles.map(h=>'<th>'+h+'</th>').join('');
const num=(v,i)=>v===null?'해당 없음':(v*(i===4?1000:1)).toFixed(i===2||i===5?2:3);
function render(preset){
 if(preset){
  select('v',[24,60],x=>x+' V',24);select('l',[5,50],x=>x+' µH',50);
  select('event',Object.keys(events),x=>events[x],preset[0]);
 }
 const v=+$('v').value,u=+$('l').value,e=$('event').value;
 const matches=rows.filter(r=>r[0]===v && r.slice(1,4).join(':')===e);
 select('c',[...new Set(matches.map(r=>r[4]))],x=>x+' µF',preset?preset[1]:+$('c').value);
 const candidates=matches.filter(r=>r[4]===+$('c').value);
 select('s',candidates.map(r=>r[5]),x=>x+' µs',preset?preset[2]:+$('s').value);
 const r=candidates.find(r=>r[5]===+$('s').value),j=u===5?1:2;
 const set=[0,j,j+2,j+4].map(i=>r[6][i]),names=['전원 직결',u===5?'TBL0510-1*':'TBL5016-1','현행 M2.4','미채택 검토안'];
 const off=r[1]==='off',fall=r[1]==='fall',k=off?1:0,d=set[2][k]-set[1][k];
 $('finding').textContent='센서 '+(off?'최저':'최고')+' 전압　현행 '+num(set[2][k],k)+' V　/　공개 회로 '+num(set[1][k],k)+' V　/　차이 '+(d>0?'+':'')+d.toFixed(3)+' V';
 $('context').textContent=(fall?'전원은 유지하고 부하 전류만 줄였습니다. ':('저항 '+(v/.32)+' Ω 기준입니다. 전원 차단 시 실제 역류 제어는 생략했습니다. '))+(u===5?'* BNC 보호 소자가 없는 공개 구성입니다. 기본형의 클램프 특성은 미공개입니다.':'각 선 50 µH · CON7 닫힘 · CON6 열림. 원리도의 150 kHz 전달비가 제조사 교정표와 달라 피크는 추정값입니다.');
 const m=+$('metric').value,lim=Math.max(...set.map(a=>Math.abs(a[m])))||1;
 const colors=['#7591a1','#235a87','#008477','#987549'];
 $('bars').innerHTML=set.map((a,i)=>'<div class="bar"><span>'+names[i]+'</span><div class="track"><div class="ink" style="background:'+colors[i]+';width:'+100*Math.abs(a[m])/lim+'%"></div></div><b>'+num(a[m],m)+'</b></div>').join('');
 $('data').innerHTML=set.map((a,i)=>'<tr class="'+(i===2?'ours':'')+'"><td>'+names[i]+'</td>'+a.map((x,k)=>'<td data-label="'+titles[k+1]+'">'+num(x,k)+'</td>').join('')+'</tr>').join('');
}
const presets=[['fall:0.32:0.1',10,100],['fall:2.5:0',.1,1],['fall:1:0',10,1],['on:0.32:0',10,100],['off:0.32:0',10,100]];
document.querySelectorAll('button').forEach(b=>b.onclick=()=>{const i=+b.dataset.preset;$('metric').value=i===4?'1':'0';render(presets[i])});
controls.concat('metric').forEach(c=>$(c).onchange=()=>render());
render(presets[0]);
</script></html>
"""

if __name__ == "__main__":
    payload = json.dumps(check(), separators=(",",":"), allow_nan=False)
    (HERE/"compare.html").write_text(PAGE.replace("__DATA__",payload),encoding="utf8",newline="\n")
