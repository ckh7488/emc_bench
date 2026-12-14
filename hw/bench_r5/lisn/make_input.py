"""Optional. Rebuild frozen LISN inputs from the specified emc_bench checkout."""
from pathlib import Path
import hashlib,sys,json,itertools
from tempfile import TemporaryDirectory
from csv import DictReader
src=Path(sys.argv[1]).resolve()
here=Path(__file__).resolve().parent
mod=src/'sim/lisn_m22'
sys.path.insert(0,str(mod))
import screen,modal,release
def records(name):
    return list(DictReader(open(mod/'out'/name,encoding='utf-8-sig')))
def sha(file): return hashlib.sha256((src/file).read_bytes()).hexdigest()
parts=['tools/pcb_parasitics.py','hw/lisn/lisn_m22/lisn_main.kicad_pcb','sim/lisn/lisn_transient_60v.cir']
parts+=['sim/lisn_m21/'+k+'.py'for k in ('network','paired','verify','rework')]
parts+=['sim/lisn_m22/'+k+'.py'for k in ('screen','modal','release')]
parts+=['sim/lisn_m22/out/'+k+'.csv'for k in ('envelope','modal','load_fall','load_fall_checks')]
meta=dict(repo='ckh7488/emc_bench',rev='067a39a80d696fed2e6d981b9e454cd67c736847',sha256={p:sha(p)for p in parts})
direct={(int(a['uH']),a['EUT'],a['RF']):a for a in records('envelope.csv')if a['case']=='typ'}
mixed={(int(a['uH']),a['connector'],a['mode']):a for a in records('modal.csv')if a['case']=='nominal' and a['state']=='raw'}
with TemporaryDirectory() as d:nets=screen.extract(Path(d))
branches={};paths=[]
for u,j,route in itertools.product([5,50],[3,4],['+','-','CM','DM']):
    code=(u,'J'+str(j),route)
    if route in ('+','-'):
        a,_=screen.pair(nets,u,route,j,mutual=.0005)
        screen.pads(a)
        gold=direct[code]
    else:
        a=modal.circuit(nets,u,j,route)
        gold=mixed[code]
    rem=('rx','0',50,0,0)
    assert a.rc.count(rem)==1
    a.rc.remove(rem)
    use=[branches.setdefault(tuple(t),len(branches)) for t in a.rc]
    paths.append(dict(code=code,rlc=use,baseline=gold))
supply=[]
for kind,names,opts in screen.batches():
    case=names[0]
    if kind!='sensitivity' or case not in ('bias60_est','filter_stress'):continue
    for j,route in itertools.product([3,4],['+','-']):
        code=(50,'J'+str(j),route)
        a,_=screen.pair(nets,50,route,j,**opts)
        screen.pads(a)
        gold=next(q for q in records('envelope.csv')if q['case']==case and
                  (int(q['uH']),q['EUT'],q['RF'])==code)
        a.rc.remove(('rx','0',50,0,0))
        use=[branches.setdefault(tuple(t),len(branches)) for t in a.rc]
        supply.append(dict(code=code,rlc=use,baseline=gold,assumed=opts))
data=dict(provenance=meta,supply=supply,units=['from','to','R_ohm','L_nH','C_pF'],paths=paths,branches=list(branches))
(here/'input.json').write_text(json.dumps(data,separators=(',',':'),ensure_ascii=True)+'\n',encoding='utf-8')
(here/'transient.inc').write_text(release.models(),encoding='utf-8')
import csv
rows=[r for r in records('load_fall.csv')]+[r for r in records('load_fall_checks.csv')if r['check']=='chart'and r['V']=='24']
with open(here/'original_50ohm.csv','w',encoding='utf-8',newline='')as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]),extrasaction='ignore',lineterminator='\n')
    writer.writeheader();writer.writerows(rows)
print('LISN snapshots',len(branches),len(rows))
