"""Self-contained offline study of actual KiCad geometry and independent numerical results."""
from common import *
import csv,html
D=Path('results')
def tab(name,ext='csv'):
 with open(str(D/name)+'.'+ext,encoding='utf-8-sig')as f:return list(csv.DictReader(f))
board=read('../../hw/isn/isn_t8_m6/isn_t8.kicad_pcb')
def pair(net):
 m=re.search(r'(?:_|/)P([1-4])[+-]$',net)
 if m:return 'sig'+m[1]
 if net.startswith('/SH_'):return 'sh'
 if net.startswith('/DAMP'):return 'dam'
 if net.startswith('/TAP') or net in ('/CM_NODE_RF','/SMA_OUT'):return 'rf'
 if net.startswith('/IND_'):return 'aux'
 return 'rest'
def drawing(board):
 art=['<svg role="img" aria-label="기판 레이어별 배선" viewBox="22 32 154 123" id="pcb">','<rect x="25" y="38" width="145" height="111" rx=".6" fill="#102f31" stroke="#234b4b" stroke-width=".45"/>']
 def rect(x,y,w,h,c,r=0.16):
  art.append(f'<rect x="{x-w/2:g}" y="{y-h/2:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{c}"/>')
 def label(x,y,t,size=2.35,c='#fff5d9'):
  art.append(f'<text x="{x:g}" y="{y:g}" fill="{c}" text-anchor="middle" font-size="{size}" font-weight="700" dy=".35em">{t}</text>')
 for i,L in enumerate(['F.Cu','In1.Cu','In2.Cu','B.Cu']):
  art.append(f'<g class="lyr" id="ly{i}">')
  for z in parts(board,'zone'):
   for fp in parts(z,'filled_polygon'):
    if val(fp,'layer')!=L:continue
    a=' '.join('%.3f,%.3f'%tuple(map(float,v[1:]))for v in parts(get(fp,'pts'),'xy'))
    art.append(f'<polygon points="{a}" fill="#448983" fill-rule="evenodd"/>')
  for s in parts(board,'segment'):
   if val(s,'layer')!=L:continue
   x,y=xyz(s,'start');u,v=xyz(s,'end');net=val(s,'net')
   art.append(f'<path class="{pair(net)}" d="M{x:g},{y:g}L{u:g},{v:g}" stroke-width="{val(s,"width")}" stroke-linecap="round"><title>{html.escape(net)}</title></path>')
  for a in parts(board,'via'):
   x,y=at(a);rect(x,y,.65,.65,'#be9863',.4);rect(x,y,.30,.30,'#183836',.16)
  for f in parts(board,'footprint'):
   k=ref(f);x,y=at(f)
   art.append(f'<g><title>{k} · {html.escape(uq(prop(f,"Value")[2]))}</title>')
   for t in parts(f,'pad'):
    if t[2]=='smd' and L!=val(f,'layer'):continue
    u,v=globalpt(f,t);w,h=xyz(t,'size')
    if float((get(t,'at')+[0])[3])%180:w,h=h,w
    if t[2]!='np_thru_hole':rect(u,v,w,h,'#ceab79',min(w,h)*.5 if t[3]=='circle'else .12)
    if val(t,'drill'):rect(u,v,float(val(t,'drill')),float(val(t,'drill')),'#edf4f2',3)
   art.append('</g>')
  art.append('<g class="bodies">')
  if i==0:
   for f in parts(board,'footprint'):
    k=ref(f);x,y=at(f)
    if val(f,'layer')!=L:continue
    if k in ['J1','J5']:
     rect(x,46.315 if k=='J1'else 140.685,16.03,21.49,'#c9dcd5',.6)
     rect(x,40.5 if k=='J1'else 146,12.5,6.3,'#163e3f',.7)
     label(x,48 if k=='J1'else 139,k,3.4,'#123839')
    if k in ('J2','J3','J4','J6','J7','J8'):
     a=[globalpt(f,t)for t in parts(f,'pad')];u,v=map(lambda xx:sum(xx)/len(xx),zip(*a))
     label(u,v+(-4.4 if v>120 else 4.55),k)
    if k=='J20':label(x+1,y-4,'5V LED',2.25)
    if k=='J10':rect(169,89.9,7,5,'#e5b476');label(164,97,'J10')
    if k.startswith('SW'):
     rect(x,y,3.5,8.5,'#0b2222');rect(x,y,2,4.7,'#deeada');label(x,y-6.5,k,2.0)
    if k.startswith('L') and k!='L11':
     rect(x,y,6.5,7.1,'#092323');label(x,y,k,2.05)
    if k in ('D81','D82','D83','D84'):
     rect(x,y,2.5,1.7,'#85ee9b');label(x-1,y-3.1,dict(D81='100M',D82='1G',D83='DATA',D84='SH')[k],2.1)
   for j in range(1,5):label(51+18*j,69,'P'+str(j),2.3)
  if i==3:
   for x,k in [(62,'L12'),(80,'L13'),(98,'L14'),(116,'L15')]:
    rect(x,92.1,3,2.6,'#ffb85b');label(x,83 if x!=116 else 98,k,2.5)
   for x,k in [(114.9125,'R60'),(132.9125,'R61')]:
    rect(x,87.4,3.2,1.6,'#dd839e');label(x,82.3,k,2.5,'#ffb7c9')
   label(98,102.4,'C12 + C14',2.4)
  if i in (1,2):
   label(97,62,'EUT',4,'#9cc6c0');label(97,129,'GND',4)
  art.append('</g><rect class="focus" x="59.5" y="99.95" width="77.7" height="12.1" rx=".8" fill="#ffdc40" fill-opacity=".08" stroke="#ffdf63" stroke-width=".6" stroke-dasharray="1.2 .7"/></g>')
 art.append('</svg>')
 return ''.join(art)
def curve(path):
 by=collections.defaultdict(list)
 for r in csv.DictReader(open(path)):
  if float(r['MHz'])>80.00001 or not r['name'].startswith('nominal'):continue
  by[r['name'][-2:]].append([round(float(r[k]),6)for k in ('MHz','Z_real','Z_imag','H_real','H_imag')])
 return by
def render():
 c=dict(older=curve('../isn_m5/results/m5_curves.csv'),now=curve(D/'m6_curves.csv'))
 for k in ['comparison','layout_trial','leakage','replay','nominal','tolerance','other','differential','field','parts','thickness','diff_section','search','shortlist','midpoint','plate','clearance','trade','old_copper']:
  c[k]=tab(k)
 for i in ['geometry']:c[i]=json.loads((D/(i+'.json')).read_text())
 old=read('../../hw/isn/isn_t8_m5/isn_t8.kicad_pcb')
 c['nom5']=list(csv.DictReader(open('../isn_m5/results/nominal.csv')))
 c['diff5']=list(csv.DictReader(open('../isn_m5/results/differential.csv')))
 s=Path('view.template.html').read_text().replace('%%NEW%%',drawing(board)).replace('%%OLD%%',drawing(old).replace('id="pcb"','id="pcbold"').replace('id="ly','id="oldly')).replace('%%DATA%%',json.dumps(c,separators=(',',':'),ensure_ascii=False))
 Path('review.html').write_text(s)
if __name__=='__main__':render()
