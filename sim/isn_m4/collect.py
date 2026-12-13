"""Produce an assembly review BOM, a small audit index and the CAD reports. No machine-ready production data."""
from pathlib import Path
import xml.etree.ElementTree as ET
from common import *
import csv,hashlib
D=Path('results')
hw=Path('../../hw/isn/isn_t8_m4')
net=ET.parse('work/net.xml')
ordered=sorted(net.findall('components/comp'),key=lambda t:re.sub(r'\d+',lambda z:z[0].zfill(3),t.get('ref')))
def md(p):return hashlib.sha256(p.read_bytes()).hexdigest()
with (D/'bom.csv').open('w',encoding='utf-8-sig',newline='')as f:
 w=csv.writer(f);w.writerow(['Ref','Value','MPN','Footprint','Status_RJ'])
 for t in ordered:
  key=t.get('ref');dnp=t.find("property[@name='dnp']") is not None
  h=t.findtext('footprint');status='DNP' if dnp else 'mechanical' if key.startswith('H')else 'fit'
  w.writerow([key,t.findtext('value'),t.findtext("fields/field[@name='MPN']",''),h,status])
for n in ('erc.json','drc.json','validate.log','Mechanical/intersections.json'):
 target=D/Path(n).name;shutil.copyfile('work/'+n,target)
b=read(hw/'isn_t8.kicad_pcb')
audit=dict(board=md(hw/'isn_t8.kicad_pcb'),schematic=md(hw/'isn_t8.kicad_sch'),footprints=len(parts(b,'footprint')),segments=len(parts(b,'segment')),vias=len(parts(b,'via')),nets=len(net.findall('nets/net')),labels=len(ordered))
(D/'geometry.json').write_text(json.dumps(audit,indent=1)+'\n')
print(audit)
