from metal import Path, box, d, gb, item, json, sh
from zipfile import ZipFile
z = ZipFile(Path(__file__).resolve().parents[2] / "hw/bench_r5/quote/archive/EMC_RFQ_13.zip")
from html import escape
raw=json.loads((d/'raw.json').read_text(encoding='utf8'))
out=d/'board_detail.svg'
rows=['''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1035" viewBox="0 0 1200 1035" role="img" aria-label="R5 시제품 동박과 드릴, 페이스트 확대"><style>text{font-family:'Malgun Gothic','Noto Sans KR',sans-serif}</style><rect width="1200" height="1035" fill="#f4f6f9"/>''']
def text(x,y,t,size=17,color='#102f43',w=500,anchor='start'):
 rows.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{w}" text-anchor="{anchor}" fill="{color}">{escape(str(t))}</text>')
text(36,44,'R5   /   시제품 도면에서 확인한 네 곳',29,w=750)
text(1164,43,'01   LISN      ·      16   AMP',18,'#516679',600,'end')
text(36,76,'윗면에서 본 실장 위치와 가공 형상  ·  판마다 확대율이 다릅니다.  ①~④는 설계 검토용이며 제작 도면으로 쓰지 마세요.',16,'#455e71')
for i,(color,v) in enumerate([('#377e80','동박'),('#face75','노출 패드'),('#94c9ff','페이스트'),('#06141f','홀')]):
 x=[38,140,283,430,685][i]
 rows.append(f'<rect x="{x}" y="97" width="24" height="16" rx="3" fill="{color}"/>')
 text(x+35,111,v,16)
def gerber(file,clip):
 f=gb.GerberFile.open(file)
 return sh.union_all([v for o in f.objects for a in o.to_primitives(gb.MM) if (v:=item(a)).intersects(clip)]).intersection(clip)
def geom(g,color):
 for p in sh.get_parts(g.simplify(.002,preserve_topology=True)):
  if p.is_empty or p.geom_type!='Polygon':continue
  path=''.join('M'+' '.join(f'{X(x):.1f},{Y(-y):.1f}' for x,y in ring.coords)+'Z' for ring in [p.exterior]+list(p.interiors))
  rows.append(f'<path fill="{color}" fill-rule="evenodd" d="{path}"/>')
for n,(code,ref,cx,cy,s,title,msg,msg2) in enumerate([
('01_LISN','U1',16.35,88.35,49,'①   01  /  U1      SOIC-8 교체와 재배선','3번과 8번 주변, 5·6번 사이를 확인합니다.','앞면 동박 간격 5곳은 0.670~0.950 mm입니다.'),
('01_LISN','C7',30,78,80,'②   01  /  C7      접지 패드 양쪽 배선','중앙 2번과 왼쪽 PROT_POS, 오른쪽 FIL_POS의','앞면 동박 간격은 각각 0.660 mm입니다.'),
('16_AMP','J1',4.25,86.5,25.2,'③   16  /  J1      USB 고정 슬롯 4곳','실드 슬롯 4곳을 스텐실에서 빼고 따로 납땜합니다.','공유 위치를 한 번씩 세면 접점 개구는 12곳입니다.'),
('16_AMP','R15',75.8,94,30,'④   16  /  R15      승압 피드백 저항','R15와 R16은 모두 위탁 실장합니다.','R15 장착과 접속을 확인하기 전에는 승압하지 않습니다.')]):
 ox=35+(n%2)*580
 oy=136+(n//2)*443
 rows.append(f'<rect x="{ox}" y="{oy}" width="550" height="423" rx="13" fill="white" stroke="#d2dce5"/>')
 text(ox+18,oy+33,title,19,w=700)
 X=lambda x:ox+275+(x-cx)*s
 Y=lambda y:oy+193+(y-cy)*s
 clip=box(cx-255/s,-cy-139/s,cx+255/s,-cy+139/s)
 rows.append(f'<rect x="{ox+20}" y="{oy+54}" width="510" height="278" fill="#113d49"/>')
 dr=d/code
 fc=gerber(next(dr.glob('*F_Cu.gbr')),clip);fm=gerber(next(dr.glob('*F_Mask.gbr')),clip)
 geom(fc,'#377e80');geom(fc.intersection(fm),'#face75')
 holes=sh.union_all([item(a) for f in dr.glob('*.drl') for o in gb.ExcellonFile.open(f).objects for a in o.to_primitives(gb.MM)]).intersection(clip)
 if n>=2:
  ff=gb.GerberFile.from_string(z.read('EMC_RFQ_13/'+code+'/'+code+'_SMT_F_Paste.gbr').decode())
  past=sh.union_all([item(a) for o in ff.objects for a in o.to_primitives(gb.MM)]).intersection(clip)
  geom(past,'#94c9ff')
 geom(holes,'#06141f')
 if n>=2:assert holes.intersection(past).area < 1e-7
 if n<2:
  for a in raw[code][ref]['pads']:
   if a[0]:text(X(a[2]),Y(-a[3])+6,a[0],17,'#132b39',750,'middle')
 if n==2:
  rows.append(f'<path d="M{X(0)} {oy+54}v278" stroke="white" stroke-width="1.5" stroke-dasharray="5 4"/>')
  text(X(-.7),oy+197,'기판 끝',14,'white',600,'end')
 if n==3:
  for x,k in [(73.6,'R15'),(78,'R16')]:
   rows.append(f'<rect x="{X(x)-30}" y="{Y(95.5)-13}" width="60" height="26" rx="4" fill="#102638"/>')
   text(X(x),Y(95.5)+6,k,16,'white',700,'middle')

 text(ox+20,oy+368,msg,16,w=600)
 text(ox+20,oy+395,msg2,16,'#476175')
out.write_text('\n'.join(rows+['</svg>'])+'\n',encoding='utf8')
