"""Generate the self-contained Korean review, including vector copper paths directly from KiCad."""
from common import *
import csv,html
D=Path('results')
board=read('../../hw/isn/isn_t8_m4/isn_t8.kicad_pcb')
def cls(net):
 net=net.lstrip('/')
 if net.startswith('SH_'):return 'sh'
 if net in ('CM_NODE_RF','TAP1','TAP2'):return 'cm'
 if net=='P2_LINK':return 'aux'
 if net in ('TAP3','TAP4'):return 'tap'
 if net=='SMA_OUT':return 'rf'
 if net.startswith(('EUT_RJ','AC_','P','A_P','B_P')):
  j=re.search('P([1-4])',net)
  if j:return 'p'+j[1]
 return 'bg'
def picture():
 art=['<svg class="board" viewBox="19 24 157 123" role="img" aria-label="KiCad 배선과 실장 위치, 위에서 본 모습">','<rect x="25" y="30" width="145" height="111" rx="2" fill="#114744" stroke="#103937" stroke-width=".7"/>']
 for layer in ['B.Cu','F.Cu']:
  for t in parts(board,'segment'):
   if val(t,'layer')!=layer:continue
   x,y=xyz(t,'start');a,b=xyz(t,'end');w=float(val(t,'width'))
   art.append(f'<path class="{cls(val(t,"net"))}" d="M{x:g} {y:g}L{a:g} {b:g}" stroke-width="{w:g}"/>')
 def label(x,y,txt,color='white',fs=2.6,weight=650):
  art.append(f'<text x="{x:g}" y="{y:g}" text-anchor="middle" dominant-baseline="central" font-size="{fs}" fill="{color}" font-weight="{weight}">{txt}</text>')
 def rect(x,y,w,h,c,r=.2):
  art.append(f'<rect x="{x-w/2:g}" y="{y-h/2:g}" width="{w:g}" height="{h:g}" rx="{r}" fill="{c}"/>')
 for f in parts(board,'footprint'):
  k=ref(f);x,y=at(f)
  art.append(f'<g><title>{k} · {html.escape(uq(prop(f,"Value")[2]))}</title>')
  for t in parts(f,'pad'):
   u,v=globalpt(f,t);w,h=xyz(t,'size')
   if float((get(t,'at')+[0])[3])%180:w,h=h,w
   rect(u,v,w,h,'#bcaa78',r=(min(w,h)/2 if t[3]=='circle'else .12))
   if val(t,'drill'):rect(u,v,float(val(t,'drill')),float(val(t,'drill')),'#edf4f2',2.25)
  if k in ['J1','J5']:
   rect(97,y if k=='J1'else 132,15.9,15.6,'#bfcfc9',1);rect(97,34.6 if k=='J1'else 136,12.8,5.8,'#173331')
   label(97,40 if k=='J1'else 131,k,'#153533',3.2)
  elif k in ['J2','J3','J4','J6','J7','J8','J20']:
   pts=[globalpt(f,t)[0] for t in parts(f,'pad')];label(sum(pts)/len(pts),y+(4.6 if y<42 else -4.2),k)
  elif k.startswith('SW'):
   rect(x,y,3.6,8.5,'#0a302e');rect(x,y,2,5,'#bbe1d6')
   label(x,y-7,k,'#ddfcf3',2.3)
  elif k=='J10':
   rect(168,89.9,7,5,'#dab276');rect(172,89.9,4,6,'#c09857');label(165,95,'J10')
  elif k.startswith('L'):
   if int(k[1:])<=10:
    rect(x,y,6.2,6.9,'#102d2c');label(x,y,k,'#bacac8',2.2)
   else:
    rect(x,y,3.1,3.4,'#fbe2aa')
    label(x,y+3.65 if k!='L11'else y-3.65,k,'#ffe1a0',2.35)
  elif k in ['C12','C14','C13']:
   rect(x,y,1.18,1.9,'#fff4c9')
  elif k.startswith('D')and k!='D80':
   art.append(f'<circle class="{k}" cx="{x}" cy="{y}" r="1.15"/>')
  art.append('</g>')
 for x,y,txt in [(97,26.5,'J1  ·  시험 대상'),(97,144.3,'J5  ·  통신 상대'),(98,101,'C12 + C14'),(164,77,'C13'),(162,45,'실드')]:
  label(x,y,txt,'#143c38' if y<30 or y>141 else '#ffdfa6',2.65)
 art.append('</svg>')
 return ''.join(art)
def read_rows(n):
 with (D/(n+'.csv')).open() as fp:return list(csv.DictReader(fp))
def data():
 curves={}
 for filename in ['overlay']:
  for v in read_rows(filename):
   k=v['name'];f=float(v['MHz'])
   if f>80.001 or (int(round(20*f))%4 and f>.16 and abs(f-30)>.01):continue
   curves.setdefault(k,[]).append([round(float(v[q]),6)for q in ('MHz','Z_real','Z_imag','H_real','H_imag')])
 return dict(curves=curves,stress=json.loads((D/'stress.json').read_text()),nominal=read_rows('nominal'),compound=read_rows('compound'),mesh=read_rows('field'),corners=read_rows('corners'))
Path('review.html').write_text(Path('view.template.html').read_text().replace('<!--PCB-->',picture()).replace('/*payload*/',json.dumps(data(),ensure_ascii=False,separators=(',',':'))))
