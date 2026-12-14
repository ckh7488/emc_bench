"""Export the review BOM from KiCad, including the two exclusive connector link populations."""
from pathlib import Path
import xml.etree.ElementTree as ET
from common import *
import csv,hashlib
D=Path('results')
hw=Path('../../hw/isn/isn_t8_m9')
net=ET.parse('work/net.xml')
ordered=sorted(net.findall('components/comp'),key=lambda t:re.sub(r'\d+',lambda z:z[0].zfill(3),t.get('ref')))
def md(p):return hashlib.sha256(p.read_bytes()).hexdigest()
b=read(hw/'isn_t8.kicad_pcb')
fs={ref(e):e for e in parts(b,'footprint')}
group=collections.defaultdict(list)
def role(k):
 n=int(re.search(r'\d+',k)[0])
 if k.startswith('J'):return {1:'센서 RJ45',5:'통신 상대 RJ45',4:'센서 실드와 GND',8:'상대 GND',20:'독립 5 V 표시 전원',10:'측정 SMA'}.get(n,'직접 배선 단자')
 if k=='L29':return '후면 공통 위상 보정 코일'
 if k=='R62':return '후면 공진 감쇠'
 if k=='C12':return '후면 위상 미세 조정'
 if k=='C14':return '후면 직렬 보상'
 if k in ('R71','R72'):return '저주파 두 묶음의 접지 연결 · 선택'
 if k.startswith('R') and 63<=n<=70:return '저주파 상대편 감쇠'
 if k.startswith('C') and 31<=n<=38:return '저주파 직류 차단'
 if k.startswith('R'):return '측정 분압' if n<=16 else '경로 선택 링크' if n<=48 else '검사용 미실장' if n<=56 else '실드 분압' if n<59 else '비선택 출력 종단' if n==59 else '2쌍 고저항 귀환' if n<80 else '표시 전류 제한'
 if k.startswith('C'):return '직류 차단' if n<=11 else '실드 보상' if n==13 else '데이터 공통 출력 보상' if n<21 else '4쌍 전용 저항 병렬 보상'
 if k.startswith('L'):return '공통모드 초크' if n<11 else '실드 보상'if n==11 else '페어별 공용 보상' if n<21 else '4쌍 전용 위상 보상'
 if k.startswith('D'):return '표시 전원 보호' if n==80 else '모드 표시 LED'
 if k.startswith('SW'):return '페어 선택' if n<5 else '측정 신호 선택' if n==5 else '표시용 연동 접점'
 return '고정 구멍'
with (D/'bom.csv').open('w',encoding='utf-8-sig',newline='')as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['Ref','Function','Value','MPN','Footprint','Side','Status_RJ','Status_TB','X_mm','Y_mm'])
 for t in ordered:
  k=t.get('ref');dnp=t.find("property[@name='dnp']") is not None
  h=t.findtext('footprint');status='DNP' if dnp else 'mechanical' if k.startswith('H')else 'fit'
  alt='fit' if dnp else 'DNP'
  if not re.fullmatch('R(1[789]|[23][0-9]|4[0-8])',k):alt=status
  if k in ['R'+str(i)for i in range(63,73)]+['C'+str(i)for i in range(31,39)]:alt='DNP'
  part=t.findtext("fields/field[@name='MPN']",'')
  side=val(fs[k],'layer')[0]
  assert part or status!='fit',k
  value=t.findtext('value')
  w.writerow([k,role(k),value,part,h,side,status,alt,*at(fs[k])])
  group[(part,value,role(k),side,status,alt)].append(k)
with (D/'parts.csv').open('w',encoding='utf-8-sig',newline='')as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['MPN','Value','Function','Side','RJ_count','TB_count','Refs'])
 for (mpn,v,what,z,p,q),refs in group.items():
  w.writerow([mpn,v,what,z,len(refs)*(p=='fit'),len(refs)*(q=='fit'),' '.join(refs)])
for n in ('erc.json','drc.json','validate.log','Mechanical/intersections.json'):
 target=D/Path(n).name;target.write_text(Path('work/'+n).read_text().rstrip()+'\n')
audit=dict(board=md(hw/'isn_t8.kicad_pcb'),schematic=md(hw/'isn_t8.kicad_sch'),footprints=len(fs),segments=len(parts(b,'segment')),vias=len(parts(b,'via')),nets=len(net.findall('nets/net')),labels=len(ordered),rear=sorted(k for k in fs if val(fs[k],'layer')=='B.Cu'))
(D/'geometry.json').write_text(json.dumps(audit,indent=1)+'\n')
print(audit)
