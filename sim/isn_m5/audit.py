"""Fail closed on incomplete, stale or non-finite screens. Keep numerical limits visible."""
from common import *
import hashlib, csv, numpy as np
D=Path('results')
def table(name):
 with (D/(name+'.csv')).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def data(name):return json.loads((D/(name+'.json')).read_text())
g=data('geometry')
for ref,ext in [('board','pcb'),('schematic','sch')]:
 path=Path('../../hw/isn/isn_t8_m5/isn_t8.kicad_'+ext)
 assert g[ref]==hashlib.sha256(path.read_bytes()).hexdigest()
assert g['rear']==['C12','C14','L12','L13','L14','L15','R60','R61']
assert len(data('intersections'))==81 and all(not t[-1]for t in data('intersections'))
assert not any(data('drc')[k]for k in ('violations','unconnected_items','schematic_parity'))
assert not any(f['violations']for f in data('erc')['sheets'])
for k,n in [('nominal',16),('m5_curves',7992),('tolerance',408),('replay',8),('other',30),('differential',28),('leakage',24),('comparison',8),('diff_section',18),('thickness',9),('field',3),('bom',123)]:
 rows=table(k);assert len(rows)==n,(k,n,len(rows))
 assert not any(str(t).lower()in ('nan','inf','-inf')for row in rows for t in row.values())
for a in table('field'):
 key=a['grid']
 f=json.loads((Path('work')/(key+'.json')).read_text())
 assert f['sha256']==g['board'] and len(f['net'])==95 and f['residual']<.001
 assert f['raster_sha256']==a['raster_sha256']
 m=np.array(f['matrix_pF'])
 assert abs(m-m.T).max()<1e-6 and abs(m.sum(0)).max()<1e-4
for k in ('D4','D2','S4','S2'):
 for family in ('lot','mix','lf'):
  a=[t for t in table('tolerance')if t['mode']==k and t['family']==family]
  assert len(a)==34 and len({t['trial']for t in a})==32 and len([t for t in a if int(t['resolution_kHz'])==10])==2
  lo=min(float(t['fab_min'])for t in a);hi=max(float(t['fab_max'])for t in a)
  print(k,family,round(lo,2),round(hi,2),'within' if lo>=130 and hi<=170 else 'outside')
assert all(p['MPN'] for p in table('bom') if 'fit'in [p['Status_RJ'],p['Status_TB']])
assert '%%' not in Path('review.html').read_text()
print('Data and model provenance checked')
