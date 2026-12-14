"""Fail closed on incomplete, stale or non-finite screens. Keep numerical limits visible."""
from common import *
import hashlib, csv, numpy as np
D=Path('results')
def table(name):
 with (D/(name+'.csv')).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def data(name):return json.loads((D/(name+'.json')).read_text())
g=data('geometry')
for item,ext in [('board','pcb'),('schematic','sch')]:
 path=Path('../../hw/isn/isn_t8_m6/isn_t8.kicad_'+ext)
 assert g[item]==hashlib.sha256(path.read_bytes()).hexdigest()
assert g['rear']==['C12','C14','L12','L13','L14','L15','R60','R61']
assert len(data('intersections'))==81 and all(not t[-1]for t in data('intersections'))
assert not any(data('drc')[k]for k in ('violations','unconnected_items','schematic_parity'))
assert not any(f['violations']for f in data('erc')['sheets'])
for k,n in [('nominal',16),('plate',18),('trade',36),('old_copper',4),('clearance',520),('m6_curves',7992),('tolerance',320),('replay',24),('other',54),('layout_trial',16),('shield',720),('search',2),('midpoint',3),('differential',28),('leakage',24),('comparison',8),('diff_section',18),('thickness',9),('field',3),('bom',123)]:
 rows=table(k);assert len(rows)==n,(k,n,len(rows))
 assert not any(str(t).lower()in ('nan','inf','-inf')for row in rows for t in row.values())
plate=[v for v in table('plate')if v['mode']=='D4' and v['h_mm']=='10']
assert {v['grid'] for v in plate}=={'geo','med'}
assert abs(float(plate[0]['delta_pF'])-float(plate[1]['delta_pF']))<.05
for jack in ('nominal','upper'):
 for h in ('0','5','10','20'):
  items=[a for a in table('clearance')if a['jack']==jack and a['h_mm']==h]
  assert len(items)==65 and sum(a['grid_kHz']=='10'for a in items)==1
  assert min(float(a['Z_min'])for a in items)>=130 and max(float(a['Z_max'])for a in items)<=170
for a in table('field'):
 key=a['grid']
 f=json.loads((Path('work')/(key+'.json')).read_text())
 assert f['sha256']==g['board'] and len(f['net'])==95 and f['residual']<.001
 assert f['raster_sha256']==a['raster_sha256']
 m=np.array(f['matrix_pF'])
 assert abs(m-m.T).max()<1e-6 and abs(m.sum(0)).max()<1e-4
for k in ('D4','D2','S4','S2'):
 for family in ('lot','mix','lf'):
  if family=='lf' and k[0]=='S':continue
  a=[t for t in table('tolerance')if t['mode']==k and t['family']==family]
  assert len(a)==32 and len({t['trial']for t in a})==32
  assert all(t['mesh']=='fin' and int(t['resolution_kHz'])==250 for t in a)
  a+=[t for t in table('replay')if t['mode']==k and t['trial'].startswith(family)]
  lo=min(float(t['fab_min'])for t in a);hi=max(float(t['fab_max'])for t in a)
  print(k,family,round(lo,2),round(hi,2))
  assert lo>=130 and hi<=170
 for grp in ('base','lf'):
  if grp=='lf' and k[0]=='S':continue
  for field,fn in [('fab_min',min),('fab_max',max),('ext_fab_min',min),('ext_fab_max',max)]:
   pick=fn([v for v in table('tolerance') if v['mode']==k and (v['family']=='lf')==(grp=='lf')],key=lambda v:float(v[field]))
   check=[t for t in table('replay')if t['mode']==k and t['group']==grp and t['field']==field]
   assert len(check)==1 and check[0]['trial']==pick['trial']
 nominal=next(a for a in table('nominal') if a['name']=='nominal_'+k)
 assert float(nominal['Z_min'])>=130 and float(nominal['Z_max'])<=170
 # Independently compare the network reduction to the populated, unreduced analysis.
 if k[0]=='D':
  row=next(r for r in table('shortlist')if r['case']=='populated')
  for key,ref_key,tol in [('Z80','Z80',.35),('H80','H80_dB',.08),('ext_max','Zref_max',.5)]:
   assert abs(float(row[k+'_'+key])-float(nominal[ref_key]))<tol,(k,key,row[k+'_'+key],nominal[ref_key])
  assert float(nominal['rise_dB'])<.05
  assert float(nominal['Zref_min'])>=105 and float(nominal['Zref_max'])<=210
  assert float(nominal['H_ref_min'])>=-11.5 and float(nominal['H_ref_max'])<=-7.5
for field in table('midpoint'):
 old=next(v for v in csv.DictReader(open('../isn_m5/results/field.csv')) if v['grid']==field['grid'])
 assert field['m5_raster_sha256']==old['raster_sha256']
bom=table('bom')
assert all(p['MPN']for p in bom if 'fit'in [p['Status_RJ'],p['Status_TB']])
pcb=read('../../hw/isn/isn_t8_m6/isn_t8.kicad_pcb')
fp={ref(f):f for f in parts(pcb,'footprint')}
assert len(fp)==len(bom)
for t in bom:
 f=fp[t['Ref']]
 assert uq(prop(f,'Value')[2])==t['Value'],t['Ref']
 if t['MPN']:assert uq(prop(f,'MPN')[2])==t['MPN'],t['Ref']
for key,mpn in {'L11':'AISC-1206-47NG-T','C12':'C0603C109B5GACTU','C13':'C0805C479B5GACTU','C14':'C0603C109B5GACTU',**{'L'+str(j):'1008CS-561XGRC' for j in range(12,16)}}.items():
 assert uq(prop(fp[key],'MPN')[2])==mpn
assert sum(int(r['evaluated'])for r in table('search'))==957600
assert '%%' not in Path('review.html').read_text()
print('Checked circuit, PCB, BOM, field solution, sampled tolerances, replay, search and nominal curves.')
