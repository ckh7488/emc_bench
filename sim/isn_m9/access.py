"""Export a handwork overlay. Keep the baseline RJ45 manufacturer BOM and user-only parts separate."""
import csv,json,hashlib,sys
from pathlib import Path
import xml.etree.ElementTree as ET
from shapely.geometry import box
from common import read,val,ref,parts,at,xyz,get,globalpt
P=Path('out/hand')
HW=Path('../../hw/isn/isn_t8_m9')
def rows(file):
 with Path(file).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def write(file,rs):
 with (P/file).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=rs[0].keys(),lineterminator='\n')
  w.writeheader();w.writerows(rs)
def selection(start,end,s):return [s+str(i)for i in range(start,end+1)]
extra=['R71','R72']
control=['C12','R62','C14','L29']+extra
def generate():
 P.mkdir(parents=True,exist_ok=True)
 load=json.loads(Path('results/geometry.json').read_text())
 for prop,ext in (('board','pcb'),('schematic','sch')):
  assert hashlib.sha256((HW/('isn_t8.kicad_'+ext)).read_bytes()).hexdigest()==load[prop]
 board=read(HW/'isn_t8.kicad_pcb')
 net=ET.parse('work/net.xml')
 wires={n.get('ref')+'.'+n.get('pin'):s.get('name') for s in net.findall('nets/net') for n in s.findall('node')}
 dnp={c.get('ref') for c in net.findall('components/comp')if c.find("property[@name='dnp']")is not None}
 bom={r['Ref']:r for r in rows('results/bom.csv')}
 fp={ref(f):f for f in parts(board,'footprint')}
 xy={};sides={};pads={};plane={}
 assert set(fp)==set(bom)
 for k,f in fp.items():
  is_dnp=bom[k]['Status_RJ']=='DNP'
  assert (k in dnp)==is_dnp and ('dnp' in get(f,'attr',[]))==is_dnp
  xy[k]=at(f);sides[k]=val(f,'layer')[0];pads[k]=[]
  for pad in parts(f,'pad'):
   x,y=globalpt(f,pad);w,h=xyz(pad,'size')
   if float((get(pad,'at')+[0])[3])%180:w,h=h,w
   pads[k].append((x,y,w,h))
   b=box(x-w/2,y-h/2,x+w/2,y+h/2)
   for side in ('FB'if pad[2]!='smd'else sides[k]):
    plane.setdefault((k,side),[]).append(b)
 assert all(k in dnp and '1206' in bom[k]['Footprint'] for k in extra)
 assert all(k not in dnp for k in control[:4])
 assert all(sides[k]=='B' and len(pads[k])==2 for k in control)
 assert all(('1206' if k!='L29' else '1008CS') in bom[k]['Footprint'] for k in control)
 assert wires['J8.1']==wires['J8.2']=='/GND'
 clear=[]
 for k in control:
  values=sorted((a.distance(b),n) for (n,s),g in plane.items()if n!=k and s==sides[k] for b in g for a in plane[(k,s)])
  dist,other=values[0]
  clear.append(dict(ref=k,side=sides[k],x_from_left_mm=round(xy[k][0]-25,4),y_from_top_mm=round(xy[k][1]-38,4),
                    nearest=other,pad_gap_mm=round(dist,4),local_pad_width_mm=pads[k][0][2],local_pad_height_mm=pads[k][0][3]))
 write('access.csv',clear)
 base=[dict(Ref=k,Status=r['Status_RJ'],Function=r['Function'],Value=r['Value'] if r['Status_RJ']=='fit'else '',
    MPN=r['MPN'] if r['Status_RJ']=='fit'else '',Footprint=r['Footprint'],Side=r['Side'])for k,r in bom.items()]
 assert len(base)==159 and sum(t['Status']=='fit'for t in base)==123
 write('RJ45_factory_review.csv',base)
 # Classify by fitted device family. A larger connector or multi-pin choke
 # does not automatically qualify for the 2-terminal chip work rule.
 def limits(r):
  name=r['Footprint']
  if '1008CS' in name or '_1206' in name or '_2512' in name:return '탈부착'
  if '_0603' in name or '_0805' in name:return '제거만'
  return '개별 확인'
 clear_by_id={r['ref']:r for r in clear}
 fitted=[dict(Ref=r['Ref'],Function=r['Function'],Footprint=r['Footprint'],Side=r['Side'],
              Size_rule=limits(r),Neighbor=clear_by_id.get(r['Ref'],{}).get('nearest',''),
              Nearest_pad_gap_mm=clear_by_id.get(r['Ref'],{}).get('pad_gap_mm',''))
         for r in base if r['Status']=='fit']
 write('hand_limits.csv',fitted)
 write('manual_only.csv',[dict(Ref=k,Function=bom[k]['Function'],As_shipped=bom[k]['Status_RJ'],Value=bom[k]['Value'],MPN=bom[k]['MPN'],Side=sides[k],
   Action='실측 후 두 곳 함께 실장 또는 둘 다 비움' if k in extra else '필요시 한 곳만 변경하고 두 모드 재검사' if k in ('C12','R62')else '초도값 유지')for k in control])
 return {k:[xy[k],sides[k],pads[k]]for k in fp}
if __name__=='__main__':generate()
