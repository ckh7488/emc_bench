"""Parametric M9 guards and ganged keys. Local frame is KiCad x,-y, z=0 at top copper. Dimensions mm."""
from common import *
import cadquery as cq
from math import hypot
OUT=Path('work/Mechanical');OUT.mkdir(exist_ok=True)
for s in ('STEP','Print','Assembly'):(OUT/s).mkdir(exist_ok=True)
def box(x,y,w,h,z0,z1):return cq.Solid.makeBox(w,h,z1-z0,cq.Vector(x-w/2,-y-h/2,z0))
def rect(x1,y1,x2,y2,z0,z1):return box((x1+x2)*.5,(y1+y2)*.5,x2-x1,y2-y1,z0,z1)
def cyl(x,y,d,z0,z1):return cq.Solid.makeCylinder(d*.5,z1-z0,cq.Vector(x,-y,z0))
def join(*items):
 return items[0].fuse(*items[1:]).clean() if len(items)>1 else items[0]
def slotcover(roof,xy,z,skirts):
 shell=join(roof,*skirts,*[cyl(x,y,6.15,0,z+.5) for x,y in xy])
 return shell.cut(*[cyl(x,y,3.05,-.5,z+4)for x,y in xy]).clean()
def move(a,x,y,z=0):return a.translate((x,-y,z))
def swbar(xs,reach):
 # Keep the lever tops free of adhesive. Nominal clearance in Y is 0.275 per side.
 c=(xs[0]+xs[-1])/2
 core=box(c,0,xs[-1]-xs[0]+5.5,4.85,3.95,7.55)
 handle=box(c,0,reach,5.9,7.5,10.25)
 return join(core,handle).cut(*[box(x,0,2.55,2.05,3.65,6.03) for x in xs]).clean()
def parts3():
 A={}
 A['02_Pair_bar']=swbar([51,71,89,107,125],18)
 A['02_Source_bar']=swbar([142,158.8],10)
 roof=rect(43.85,75,163.25,105.2,11.1,13.6)
 A['02_Selector_guard']=slotcover(roof,[(47,78),(47,101),(136.75,80.75),(136.75,102),(160,79),(160,101)],11.1,[rect(44,79,45.7,100,2.4,11.4),rect(161.55,80,163.2,100,3,11.4),rect(48,79.5,159.7,81.1,2.8,11.4),rect(48,97,159.7,98.6,7.25,11.4)])
 return A
def buildboard(i):
 board=read(Path('../../hw/isn/isn_t8_m9/isn_t8.kicad_pcb'))
 gr=get(board,'gr_rect');base=rect(*xyz(gr,'start'),*xyz(gr,'end'),-1.6,0)
 blocks={};drills=[];fs={ref(t):t for t in parts(board,'footprint')}
 for name,f in fs.items():
  x,y=at(f);a=(get(f,'at')+[0])[3];a=float(a)
  for pd in parts(f,'pad'):
   if get(pd,'drill'):
    try:dia=float(val(pd,'drill'))
    except: continue
    drills.append(cyl(*globalpt(f,pd),dia,-2,.33))
  if name.startswith('H'):continue
  def add(st,x1,y1,w,h,z1,z0=.01):
   if val(f,'layer')=='B.Cu':z0,z1=-1.6-z1,-1.6-z0
   blocks[name+st]=box(x1,y1,w,h,z0,z1)
  if name.startswith('SW'):add('',x,y,3.5,8.5,3.5);continue
  if name in ('L12','L13','L14','L15') or name in [f'L{j}'for j in range(21,30)]:
   add('',x,y,2.79,2.92,2.03);continue
  if name in ['L'+str(k)for k in range(1,12)]:
   if name!='L11':add('',x,y,6.5,9.0,6.5)
   else:add('',x,y,2.16,3.56,1.52)
   continue
  if name=='J20':
   add('',x+1,y,6.3,5,10.5);add('_lead',x+1,y,7.4,6.2,29,10.5);continue
  # Remaining envelopes conservatively use all pad bounds.
  pts=[]
  for pd in parts(f,'pad'):
   u,v=globalpt(f,pd);w,h=xyz(pd,'size')
   if float((get(pd,'at')+[0])[3])%180:w,h=h,w
   pts.extend([(u-w/2,v-h/2),(u+w/2,v+h/2)])
  if pts:
   xs,ys=zip(*pts);hgt=2
   if name.startswith('J'):hgt=14
   if i==2 and name in ('J1','J5'):
    add('',98,46.315 if name=='J1'else 140.685,16.03,21.49,14);continue
   add('',(min(xs)+max(xs))*.5,(min(ys)+max(ys))*.5,max(xs)-min(xs),max(ys)-min(ys),hgt)
 return base.cut(*drills).clean(),blocks,fs
def setup(i,cfg,A):
 x,y=cfg; moving={};acc={};fixed={}
 fixed={'02_Selector_guard':A['02_Selector_guard']}
 p=89.6+x;q=89.9+y
 moving['02_Pair_bar']=move(A['02_Pair_bar'],0,p);moving['02_Source_bar']=move(A['02_Source_bar'],0,q)
 for j,x1 in enumerate([51,71,89,107,125,142,158.8]):
  acc['lever'+str(j)]=box(x1,p if j<5 else q,1.5,1.5,3.5,5.5)
 return fixed,moving,acc
def overlap(a,b):
 v=a.BoundingBox();w=b.BoundingBox()
 return all(min(getattr(v,i+'max'),getattr(w,i+'max'))-max(getattr(v,i+'min'),getattr(w,i+'min'))>1e-5 for i in 'xyz')
def check(g,h,errs):
 for k,a in g.items():
  for l,b in h.items():
   if k==l or not overlap(a,b):continue
   vol=a.intersect(b).Volume()
   if vol>.00001:errs.add((k,l,round(vol,5)))
def export(A):
 for k,p in A.items():
  assert p.isValid() and len(p.Solids())==1,(k,p.isValid(),len(p.Solids()))
  cq.exporters.export(p,str(OUT/'STEP'/(k+'.step')))
  s=p.rotate((0,0,0),(1,0,0),180)
  B=s.BoundingBox();s=s.translate((-B.xmin,-B.ymin,-B.zmin))
  s.exportStl(str(OUT/'Print'/(k+'.stl')),tolerance=.02,angularTolerance=.1)
def render(i,base,b,fix,mov,acc):
 assembly=cq.Assembly(name='M9')
 def put(obj,name,col,alpha=1):
  assembly.add(obj,name=name,color=cq.Color(*[int(col[z:z+2],16)/255 for z in (0,2,4)],alpha))
 put(base,'PCB','14514B')
 put(cq.Compound.makeCompound(list(b.values())),'Part_envelopes','45545A')
 for k,g in fix.items():put(g,k,'95C4C1',.34)
 for k,g in mov.items():put(g,k,'C0452B'if 'red'in k else '8E9EA5'if 'grey'in k else 'F1AF42'if 'Range'in k else '198DA3')
 put(cq.Compound.makeCompound(list(acc.values())),'Contacts','312D34')
 assembly.export(str(OUT/'Assembly'/('0%d_envelopes.step'%i)))
if __name__=='__main__':
 A={k:v for k,v in parts3().items() if k.startswith('02_')};export(A)
 results=[]
 for i in (2,):
  base,b,fs=buildboard(i)
  seen=set()
  for j,cfg in enumerate(itertools.product([-1,1],repeat=2)):
   fix,mov,acc=setup(i,cfg,A)
   if not j:render(i,base,b,fix,mov,acc)
   errs=set()
   if not j:
    check(fix,b,seen)
    check({k:v for k,v in b.items() if k in {f'R{i}' for i in range(62,73)} | {f'C{i}'for i in range(31,39)} or k in ("L12","L13","L14","L15","R60","R61","C12","C14") or k in {f'{u}{q}'for u in 'LC' for q in range(21,30)}},b,seen)
   check(mov,b,errs);check(mov,acc,errs);check(mov,mov,errs);check(fix,mov,errs);check(fix,acc,errs)
   check(acc,acc,errs)
   check(acc,{k:q for k,q in b.items()if not (k.startswith('JP')or k.startswith('SW'))},errs)
   results.append([i,cfg,sorted(errs|seen)])
   print(i,cfg,sorted(errs|seen),flush=True)
 for x,y in itertools.product([i/4 for i in range(-4,5)],repeat=2):
  if abs(x)==abs(y)==1:continue
  F,M,T=setup(2,(x,y),A)
  errs=set();check(M,b,errs);check(M,T,errs);check(M,M,errs);check(F,M,errs);check(F,T,errs);check(F,b,errs)
  results.append(['travel',[x,y],sorted(errs)])
 assert len(results)==81
 (OUT/'intersections.json').write_text(json.dumps(results,indent=1))
 assert not any(i[-1] for i in results),results
