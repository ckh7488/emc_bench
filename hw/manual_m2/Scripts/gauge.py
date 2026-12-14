"""A4 on-paper visual sanity check, true board units, no fabrication layer."""
from common import *
out=['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297"><rect width="210" height="297" fill="white"/><g font-family="Arial,Noto Sans KR,Malgun Gothic,sans-serif">']
add=out.append
def label(x,y,t,size=3.1,c='#1a3a41',al='start'):
 add(f'<text font-size="{size}" x="{x}" y="{y}" fill="{c}" text-anchor="{al}">{t}</text>')
def rect(x,y,w,h,col='#fff',stroke='#72928a',bw=.18):
 add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" stroke="{stroke}" stroke-width="{bw}" fill="{col}"/>')
def dot(x,y,d,col,stroke):
 add(f'<circle cx="{x}" cy="{y}" r="{d/2}" fill="{col}" stroke="{stroke}" stroke-width=".12"/>')
def draw(i,x0,y0,w,h,u,v):
 p=read(Path('cad/out'if Path('cad/out').exists()else 'KiCad')/Path(dirs(i)[1]+'.kicad_pcb').relative_to('out'))
 rect(u,v,w,h,'#f6faf8')
 for f in parts(p,'footprint'):
  k=ref(f)
  if not k.startswith(('JP','SW','H','D8','J20'))or k=='D80':continue
  x,y=at(f)
  if not x0<x<x0+w or not y0<y<y0+h:continue
  l,r=x-x0+u,y-y0+v
  if k.startswith('SW'):rect(l-1.75,r-4.25,3.5,8.5,'#eaf0f0','#335449',.15)
  for t in parts(f,'pad'):
   a,b=globalpt(f,t);a+=u-x0;b+=v-y0
   j,m=xyz(t,'size')
   if float((get(t,'at')+[0])[3])%180:j,m=m,j
   if t[3]=='circle':dot(a,b,j,'#abc9bb','#135b54')
   else:rect(a-j/2,b-m/2,j,m,'#abe2d3'if uq(t[1])!='1' else '#e2ac6a','#174b42',.11)
   if get(t,'drill'):dot(a,b,float(val(t,'drill')),'white','#174b42')
  if k in ('JP4','JP5','JP6'):label(l+8,r+.3,k,1.95)
  elif k.startswith('H'):pass
  elif k.startswith('SW'):label(l,r-5,k,2.15,al='middle')
  elif k in ('JP1','JP2'):label(l+6,r+.5,k,2.2)
  elif k.startswith('D'):label(l,r+3.3,k,1.65,al='middle')
  elif k=='JP15':label(l+5,r+.6,k,1.85)
  elif k in ('JP16','JP17'):label(l,r+3.6,k,1.85,al='middle')
  elif k=='JP3':label(l,r+4.7,k,1.9,al='middle')
  elif k=='J20':label(l+1,r-2.4,k,1.9,al='middle')
  else:label(l,r-2.1,k,1.88,al='middle')
label(15,16,'EMC  /  M2.0     선택기 위치 대조용',5.2)
label(15,23,'A4 세로 · 실제 크기 100% · 페이지 맞춤 해제 · 기판 윗면 기준',3.1)
label(15,29,'출력 후 기준선부터 다시 확인해. 홀 가공·납땜용 도면으로 쓸 수 없어.',3.05)
for j in range(11):
 rect(15+10*j,34,.16,3.5 if j%5==0 else 2,'#103730','none')
rect(15,35.5,100,.2,'#103730','none')
label(121,36.6,'100 mm',3.25)
label(15,48,'01   LISN   /   양 선 동시 선택',4.2)
draw(1,54,31,53,92,15,53)
label(79,63,'위쪽 금속 소켓  ·  5 µH',3.6)
label(79,69,'아래쪽 절연 구멍  ·  50 µH 보관',3.6)
label(79,80,'JP1 · JP2　링크 피치 5.08 mm',3.1)
label(79,86,'두 열의 이동 거리 7.62 mm / 양 선 간격 54 mm',3.1)
label(79,92,'표시용 점퍼의 중심과 주 링크의 중심 간격 14.69 mm',3.1)
label(79,107,'구멍 간격 확인용이야. 삽입력이나 접촉 상태는',3.1)
label(79,113,'실물 소켓과 링크를 끼운 다음 확인해야 해.',3.1)
label(79,132,'주황색은 각 부품의 1번 사각 패드야.',3.1)
label(15,156,'01   LISN   /   RF 선택',4.2)
draw(1,54,137,106,41,15,161)
label(129,172,'회색　JP3 또는 JP4 ↔ JP5',3.1)
label(129,179,'빨강　JP5 또는 JP6',3.1)
label(129,188,'JP4의 중앙은 비워 둬.',3.1)
label(129,195,'점퍼 피치 2.54 mm',3.1)
label(15,216,'02   ISN   /   쌍 수와 RF 경로',4.2)
draw(2,36,67,130,42,15,221)
label(151,230,'스위치 7개',3.1)
label(151,236,'단자 피치 2.50 mm',3.1)
label(151,242,'양쪽 열 간격 4.40 mm',3.1)
label(151,248,'손잡이 이동 2.00 mm',3.1)
label(15,274,'도면에는 선택기, 표시부와 덮개 장착 구멍만 보여. 스위치 1번 단자는 왼쪽 위야.',3.1)
label(15,281,'가공 전 제조사 도면과 실제 부품을 함께 대조해. 이 도면으로 전기적 성능을 판정할 수 없어.',3.1)
add('</g></svg>')
Path('Fit_A4.svg').write_text(''.join(out).replace('재 확인','다시 확인'))
