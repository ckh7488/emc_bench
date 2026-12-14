"""Build a self-contained review/calibration page, artwork and locations from KiCad."""
import base64,math
from screen import *
from holdout import EXTRA,REF
from check import NEW
import sx
def getlisn():
 pp=sx.read(PCB/'lisn_main.kicad_pcb')
 a=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 206 198"><rect x=".3" y=".3" width="205.4" height="187.4" rx="2.5" fill="#124d48"/>']
 def rect(x,y,w,h,c,r=.6,s='none'):a.append(f'<rect x="{x-w/2:g}" y="{y-h/2:g}" width="{w:g}" height="{h:g}" rx="{r}" fill="{c}" stroke="{s}" stroke-width=".5"/>')
 def dot(x,y,r,c):a.append(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{c}"/>')
 def tx(x,y,t,z=3):a.append(f'<text x="{x:g}" y="{y:g}" font-size="{z}" font-family="sans-serif" font-weight="700" text-anchor="middle" fill="#e8f9eb">{t}</text>')
 ports={}
 for o in sx.parts(pp,'segment'):
  if sx.val(o,'layer')!='F.Cu':continue
  (x,y),(u,v)=sx.xyz(o,'start'),sx.xyz(o,'end')
  a.append(f'<path d="M{x:.2f},{y:.2f}L{u:.2f},{v:.2f}" stroke="#27756a" stroke-linecap="round" stroke-width="{sx.val(o,"width")}"/>')
 for f in sx.parts(pp,'footprint'):
  if sx.val(f,'layer')!='F.Cu':continue
  k=sx.ref(f);x,y=sx.at(f);deg=sx.get(f,'at')[3:];t=math.radians(float(deg[0])) if deg else 0
  ports[k]=[x,y]
  if k in NEW:
   a.append(f'<g transform="translate({x} {y}) rotate({-math.degrees(t)})">')
   for pd in sx.parts(f,'pad'):
    u,v=sx.at(pd)
    w,h=sx.xyz(pd,'size')
    rect(u,v,w,h,'#efc577',.14)
   a.append('</g>')
  elif k.startswith('J'):
   pads=[]
   for b in sx.parts(f,'pad'):
    i,j=sx.at(b);u=x+i*math.cos(t)+j*math.sin(t);v=y+j*math.cos(t)-i*math.sin(t)
    if sx.uq(b[1]):ports[k+'.'+sx.uq(b[1])]=[round(u,3),round(v,3)]
    pads.append((u,v))
   if k in ('J1','J3','J2','J4'):
    u=(pads[0][0]+pads[1][0])/2;v=(pads[0][1]+pads[1][1])/2
    ports[k]=[u,v]
    if k in ('J1','J3'):
     rect(x,y-3,37,20,'#203537',2,'#75938c')
     for i,(w,h) in enumerate(pads[:2]):
      dot(w,h,6.8,('#da5340','#101c25')[i]);dot(w,h,3.5,'#e4cda3');dot(w,h,2.15,'#263238')
    else:
     rect(u,v,9 if t else 12,12 if t else 9,'#3d9689',.6,'#97d0c6')
     for w,h in pads[:2]:dot(w,h,1.9,'#d3d4c9');rect(w,h,2.5,.55,'#536869')
    tx(u,v+12,k,3.6)
   else:
    ports[k]=[x,y]
    if k=='J5':
     rect(132,190,8,15,'#d2a552');rect(132,191,5,14,'#e9c987');ports[k]=[132,194]
     for u in range(192,198):rect(132,u,6,.4,'#997132')
    elif k=='J20':rect(61,110,6.4,4.6,'#f6f5eb')
    else:
     for w,h in pads:dot(w,h,1.4,'#dfc587');dot(w,h,.7,'#193438')
    tx(x,y-4,k,2.1)
  elif k in ('C2','C3','C4','C5'):
   rect(x,y,4.8,6.9,'#ece4cf')
   rect(x,y,5,4.3,'#c9aa78')
  elif k in ('R13','R14','R15','R16','R17','R18','R35','R37'):
   rect(x,y,1.7 if t else 4,4 if t else 1.7,'#fff1bb')
   rect(x,y,1.6 if t else 2.4,2.4 if t else 1.6,'#253639')
  elif k.startswith('H'):dot(x,y,2.5,'#b7b7a1');dot(x,y,1.4,'#f0f9fb')
  elif k.startswith('L') and k[1:].isdigit() and 1<=int(k[1:])<=6:
   rect(x,y,19 if t else 29,29 if t else 19,'#283738',2,'#8e9c91')
   dot(x,y,7,'#3c5155');tx(x,y+1.6,k,4)
  elif k in ['L7','L8','L9','L10']:
   for i in range(-4,5):
    rect(x+2.4*i if abs(math.cos(t))>.3 else x, y if abs(math.cos(t))>.3 else y+2.4*i,1.4 if abs(math.cos(t))>.3 else 16,16 if abs(math.cos(t))>.3 else 1.4,'#dfa366')
   tx(x,y+1,k,3)
  else:
   rect(x,y,3.4,2,'#dbcda3');rect(x,y,2.1,2,'#b2d7bd' if k.startswith('C') else '#293038')
 tx(26,177,'01 LISN  /  M2.2a',5)
 a.append('</svg>')
 return ports,''.join(a)

def build():
    ports,svg=getlisn()
    text=(HERE/'guide.html.in').read_text()
    data=dict(loc=ports,falls=json.loads((OUT/"load_chart.json").read_text()),gradients=json.loads((OUT/'gradients.json').read_text()),
              ref={('%g'%k):v for k,v in {**REF,**EXTRA}.items()},
              demo=json.loads((OUT/'synthetic.json').read_text()))
    text=text.replace('%%DATA%%',json.dumps(data,separators=(',',':'))).replace('%%SVG%%',svg)
    assert '%%' not in text
    (ROOT/'doc/LISN_M22.html').write_text(text)
if __name__=='__main__':build()
