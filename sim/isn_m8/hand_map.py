"""Export a handwork overlay. Keep the baseline RJ45 manufacturer BOM and user-only parts separate."""
import csv,json,hashlib,sys
from pathlib import Path
import xml.etree.ElementTree as ET
from shapely.geometry import box
from common import read,val,ref,parts,at,xyz,get,globalpt
P=Path('out/hand')
HW=Path('../../hw/isn/isn_t8_m8')
def rows(file):
 with Path(file).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def write(file,rs):
 with (P/file).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=rs[0].keys(),lineterminator='\n')
  w.writeheader();w.writerows(rs)
def selection(start,end,s):return [s+str(i)for i in range(start,end+1)]
extra=selection(41,48,'R')
rj=selection(33,40,'R')
front=selection(21,28,'L');back=selection(12,15,'L')
caps=selection(21,28,'C')+['C12','C14']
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
 assert all(k not in dnp and '1008CS' in bom[k]['Footprint']for k in front+back)
 assert all('0603' in bom[k]['Footprint'] for k in caps)
 assert all(sides[k]=='F' for k in extra+front) and all(sides[k]=='B' for k in back)
 assert wires['J8.1']==wires['J8.2']=='/GND'
 for i,k in enumerate(extra):
  term=f'J{6+i//4}.{1+i%4}'
  assert wires[k+'.1']==wires[term]
  assert wires[k+'.2']==wires[rj[i]+'.2']
  assert wires[rj[i]+'.1']==wires['J5.'+str([1,2,3,6,4,5,7,8][i])]
  assert rj[i]not in dnp and bom[rj[i]]['Value']=='0 Ω'
  assert len(pads[k])==2 and len(pads[rj[i]])==2
 order=sorted(extra+rj,key=lambda k:xy[k][0])
 assert [[k in extra for k in order[i:i+4]]for i in range(0,16,4)]==[[True,False,False,True]]*4
 clear=[]
 for k in extra+front+back+caps:
  values=sorted((a.distance(b),n) for (n,s),g in plane.items()if n!=k and s==sides[k] for b in g for a in plane[(k,s)])
  dist,other=values[0]
  clear.append(dict(ref=k,side=sides[k],x_from_left_mm=round(xy[k][0]-25,4),y_from_top_mm=round(xy[k][1]-38,4),
                    nearest=other,pad_gap_mm=round(dist,4),local_pad_width_mm=pads[k][0][2],local_pad_height_mm=pads[k][0][3]))
 assert [x['pad_gap_mm']for x in clear[:8]]==[1.65]*8 and [x['pad_gap_mm']for x in clear[8:16]]==[.70]*8
 write('access.csv',clear)
 def role(k):
  if k in extra:return '비움 · RJ45 초도 미실장'
  if k in rj:return 'RJ45 상대편 0 Ω 연결 유지'
  return bom[k]['Function']
 base=[dict(Ref=k,Status=r['Status_RJ'],Function=role(k),Value=r['Value'] if r['Status_RJ']=='fit'else '',
    MPN=r['MPN'] if r['Status_RJ']=='fit'else '',Footprint=r['Footprint'],Side=r['Side'])for k,r in bom.items()]
 assert len(base)==139 and sum(t['Status']=='fit'for t in base)==105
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
 assert [sum(r['Size_rule']==tag for r in fitted) for tag in ('탈부착','제거만','개별 확인')]==[60,19,26]
 write('hand_limits.csv',fitted)
 write('manual_only.csv',[dict(Source='OPTION ONLY',Ref=k,Value='1.8 kΩ ±1%',Package='1206',Candidate='RC1206FR-071K8L',
  External_terminal=f'J{6+i//4}.{1+i%4}',One_external_C_per_line='10 nF ±5% 검토용 · 정격과 절연 미확정',
  Return='J8 GND · 그룹 귀환',Keep_0ohm=rj[i]) for i,k in enumerate(extra)])
 controls={k:dict(pos=xy[k],pads=pads[k],side=sides[k])for k in fp if k in set(extra+rj+front+back+caps+selection(1,16,'R')+['R60','R61']+selection(1,4,'SW')+selection(7,10,'L'))}
 a=rows(P/'low.csv')
 compare={w:[float(next(v for v in a if v['mode']=='D4' and v['model']==m and v['option']==w and float(v['R_error'])==float(v['C_error'])==0 and float(v['peer_nF'])==1.)['Z150']) for m in ['S4P','rev22a']]for w in ['factory','pads_only','external']}
 b=rows(P/'parts.csv')
 coils={change:[float(next(v for v in b if v['mode']=='D4'and v['model']=='S4P'and v['setup']==setup and v['change']==change)['phase30'])for setup in ['nominal','high_C']] for change in ['factory','front_1u5','front_2u2','rear_1u2','rear_1u8','remove_C12']}
 tested=[v for v in rows(P/'corners.csv') if v['mode']=='D4' and v['option']=='external']
 cases=len({v['case'] for v in tested})
 assert len(tested)==2*cases and cases==81
 minimum=min(float(v['min_150_500']) for v in tested)
 return dict(cases=cases,minimum=minimum,cad=controls,order=order,gaps={r['ref']:r for r in clear},compare=compare,coils=coils)
if __name__=='__main__':
 d=generate()
 target=Path(sys.argv[1] if len(sys.argv)>1 else 'work/ISN_M8_Hand.html')
 s=Path('hand_map.html.in').read_text().replace('<!--CAD-->',json.dumps(d,separators=(',',':')))
 target.write_text(s,encoding='utf-8')
 print('RJ45 DNP 8, links 8, coils 12, manual pads verified. Wrote',target)
