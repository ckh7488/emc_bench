"""Fail on stale inputs or stale coverage. Report electrical exceptions without changing thresholds."""
import csv, json, hashlib
from pathlib import Path
D=Path('results')
def read(name):return json.loads((D/(name+'.json')).read_text())
def table(name):
 with (D/(name+'.csv')).open()as f:return list(csv.DictReader(f))
g=read('geometry')
for k,ext in [('board','pcb'),('schematic','sch')]:
 b=Path('../../hw/isn/isn_t8_m4/isn_t8.kicad_'+ext)
 assert g[k]==hashlib.sha256(b.read_bytes()).hexdigest()
for key in ['lo','hi','fin']:
 a=json.loads(Path('work/'+key+'.json').read_text())
 assert a['sha256']==g['board'] and len(a['net'])==94 and a['residual']<.00025
for key,count in dict(corners=38,nominal=12,compound=3,differential=44,field=3,candidates=110,stress=32).items():
 rows=table(key);assert len(rows)==count,(key,len(rows))
assert len(read('intersections'))==81 and all(not x[-1]for x in read('intersections'))
for group in ['nominal','corners','compound']:
 print(group,[(v['name'],float(v['Z_min']),float(v['Z_max'])) for v in table(group) if float(v['Z_min'])<130 or float(v['Z_max'])>170])
assert all(abs(float(v['Z_min'])-float(v['Z_max']))>0 for v in table('nominal'))
for fn in D.glob('*.csv'):
 fn.write_bytes(fn.read_bytes().replace(b'\r\n',b'\n'))
print('Complete input and coverage audit. See results for limits and exceptions.')
