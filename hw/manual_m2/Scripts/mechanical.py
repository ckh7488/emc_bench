"""Parametric M2 guards and ganged keys. Local frame is KiCad x,-y, z=0 at top copper. Dimensions mm."""
from common import *
import cadquery as cq
from math import hypot
OUT=Path('Mechanical');OUT.mkdir(exist_ok=True)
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
 # Cover over the two 01 jumper links with clearance over L5. Dog-leg clears LED power and J4.
 roof=join(rect(57.6,34.6,105.4,105.45,23.9,26.55),rect(84,105.25,105.4,113.42,23.9,26.55))
 skirts=[]
 for y in (39,93):
  for x in [66.75,98.5]:skirts.append(box(x,y+3.81,1.8,14.55,3.7,24.5))
  for dy in (-3.96,11.58):
   if (dy>0 and y==39) or (dy<0 and y==93):
    skirts.extend([box(x,y+dy,9.6,1.32,4.45,24.5) for x in [71.55,92.45]])
   else:skirts.append(box(81.6,y+dy,29.55,1.32,4.45,24.5))
 A['01_Range_guard']=slotcover(roof,[(61,47),(102,47),(61,102),(102,110)],23.9,skirts)
 # One carrier for BOTH polarities and both LED position shunts. Socket shoulder .95, jumper stack 2.54+6.3.
 span=box(82,27,8.5,57.7,19.75,23.12)
 tiers=[];cut=[]
 for y in [0,54]:
  tiers.extend([box(82,y,26.4,5.3,14,20.1),box(88.69,y,11.85,5.3,8.12,14.4),box(74,y,7.2,4.8,4.7,14.4)])
  cut.extend([box(88.69,y,9.95,3.62,8,13.90),box(74,y,5.36,2.66,4.5,9.08)])
 A['01_Range_bridge']=join(span,*tiers).cut(*cut).clean()
 # RF positions follow JP5/JP6 and JP16/17 at x = 28 mm centre distance.
 A['01_RF_red']=join(box(-13,0,39.0,4.12,9.08,12.4),box(0,0,11.90,3.92,4.35,9.8),box(-28,0,6.75,3.92,4.35,9.8),box(-14,0,13.5,5.0,12.0,15.0)).cut(box(0,0,10.42,2.66,4.15,9.13),box(-28,0,5.36,2.66,4.15,9.13)).clean()
 # Grey = two vertical shunts plus the isolated key which gates direct / mixed lamps.
 A['01_RF_grey']=join(box(-24,-4.73,6.75,3.92,4.35,10),box(-17,-4.73,18.1,4.0,9.08,12.4),box(-9,-2.365,4.9,8.73,9.08,12.4),box(-3.4,0,15.9,4.1,9.08,12.4),box(0,0,9.42,7.18,4.35,12.4),box(-16,-4.73,11.0,4,12,15)).cut(box(-24,-4.73,5.36,2.66,4.15,9.13),box(0,1.27,1.48,1.60,4,9.45),*[box(x,0,2.66,5.36,4.15,9.13) for x in (-2.54,2.54)]).clean()
 roof=rect(56.85,138.75,158.15,168.08,15.8,18.30).fuse(box(155,166,6.35,6.35,15.8,18.30))
 A['01_RF_guard']=slotcover(roof,[(60,142),(155,145),(60,165),(155,166)],15.8,[rect(57,143,58.8,164,2.8,16.3),rect(156.25,145,158,165,2.8,16.3),rect(62,139.1,153,140.9,10.3,16.3),rect(62,167.28,152.6,168.08,5.4,16.3)])
 A['02_Pair_bar']=swbar([51,71,89,107,125],18)
 A['02_Source_bar']=swbar([142,158.8],10)
 roof=rect(43.85,75,163.25,105.2,11.1,13.6)
 A['02_Selector_guard']=slotcover(roof,[(47,78),(47,101),(136.75,80.75),(136.75,102),(160,79),(160,101)],11.1,[rect(44,79,45.7,100,2.4,11.4),rect(161.55,80,163.2,100,3,11.4),rect(48,79.5,159.7,81.1,2.8,11.4),rect(48,97,159.7,98.6,7.25,11.4)])
 return A
def buildboard(i):
 board=read(next(Path('cad/out' if Path('cad/out').exists()else 'KiCad').glob('**/'+('lisn_main' if i==1 else 'isn_t8')+'.kicad_pcb')))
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
  def add(st,x1,y1,w,h,z1,z0=.01):blocks[name+st]=box(x1,y1,w,h,z0,z1)
  if name in ('J1','J3')and i==1:
   for off in [-10,10]:
    drills.append(cyl(x+off,y,9.52,-2,.4).intersect(box(x+off,y,8.89,11,-2,.4)))
    blocks[name+str(off)]=cyl(x+off,y,12.7,.01,15)
   continue
  if name in ('JP1','JP2'):
   for off in [-2.54,2.54]:blocks[name+str(off)]=cyl(x+off,y,3.5,.01,.95)
   continue
  if name.startswith('JP'):
   for pd in parts(f,'pad'):
    u,v=globalpt(f,pd)
    add('_'+uq(pd[1]),u,v,.64,.64,8.64,2.54)
    add('_base'+uq(pd[1]),u,v,2.54,2.54,2.54)
   if name=='JP4':add('_baseC',x,y,2.54,2.54,2.54)
   continue
  if name.startswith('SW'):add('',x,y,3.5,8.5,3.5);continue
  if name.startswith('T'):add('',x,y,7.9,7.5,8);continue
  if name in ['L'+str(k)for k in range(1,11)]:
   if i==1:
    if int(name[1:])<7:
     u,v=rot(0,2.025,a);w,h=27.9,23.85
     add('',x+u,y+v,*((h,w) if a%180 else (w,h)),17.78)
    else:add('',x,y,*((21.5,31) if a%180 else (31,21.5)),22.0)
   elif name not in ['L5','L6']:add('',x,y,6.5,9.0,6.5)
   else:add('',x,y,1.8,3.4,1.8)
   continue
  if name=='J20':
   add('',x+1,y,6.3,5,10.5);add('_lead',x+1,y,7.4,6.2,29,10.5);continue
  if i==1 and name=='J4':
   add('',132,103.54,9.1,10.2,12)
   for dy in [101,106.08]:add('_lead'+str(dy),118,dy,19,4,8,3.5)
   continue
  # Remaining envelopes conservatively use all pad bounds.
  pts=[]
  for pd in parts(f,'pad'):
   u,v=globalpt(f,pd);w,h=xyz(pd,'size')
   if float((get(pd,'at')+[0])[3])%180:w,h=h,w
   pts.extend([(u-w/2,v-h/2),(u+w/2,v+h/2)])
  if pts:
   xs,ys=zip(*pts);hgt=2
   if name.startswith('J'):hgt=14
   if name in ['C2','C3','C4','C5'] and i==1:hgt=5.1
   if name=='F1':hgt=10
   if name=='Q1':hgt=5
   if i==2 and name in ('J1','J5'):
    add('',97,39 if name=='J1'else 132,16,16,14);continue
   add('',(min(xs)+max(xs))*.5,(min(ys)+max(ys))*.5,max(xs)-min(xs),max(ys)-min(ys),hgt)
 return base.cut(*drills).clean(),blocks,fs
def setup(i,cfg,A):
 x,y=cfg; moving={};acc={};fixed={}
 if i==1:
  fixed={'01_Range_guard':A['01_Range_guard'],'01_RF_guard':A['01_RF_guard']}
  y1=39+7.62*(x==50);moving['01_Range_bridge']=move(A['01_Range_bridge'],0,y1)
  xr=132+(1.27 if y in ('+','CM') else -1.27);yr=154 if y in ('+','-') else 164.16
  xg=92 if y in ('+','-')else 132
  moving['01_RF_red']=move(A['01_RF_red'],xr,yr);moving['01_RF_grey']=move(A['01_RF_grey'],xg,152.73)
  for k in [0,54]:
   acc['black'+str(k)]=box(88.69,y1+k,9.5,3.2,.95,13.65)
   acc['rangeAUX'+str(k)]=box(74,y1+k,5,2.3,2.54,8.84)
  for j in [-2.54,2.54]:
   acc['red'+str(j)]=box(xr+j,yr,5,2.3,2.54,8.84)
   acc['grey'+str(j)]=box(xg+j,152.73,2.3,5,2.54,8.84)
  acc['redAUX']=box(xr-28,yr,5,2.3,2.54,8.84)
  acc['greyAUX']=box(xg-24,148,5,2.3,2.54,8.84)
 else:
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
 assembly=cq.Assembly(name='M2')
 def put(obj,name,col,alpha=1):
  assembly.add(obj,name=name,color=cq.Color(*[int(col[z:z+2],16)/255 for z in (0,2,4)],alpha))
 put(base,'PCB','14514B')
 put(cq.Compound.makeCompound(list(b.values())),'Part_envelopes','45545A')
 for k,g in fix.items():put(g,k,'95C4C1',.34)
 for k,g in mov.items():put(g,k,'C0452B'if 'red'in k else '8E9EA5'if 'grey'in k else 'F1AF42'if 'Range'in k else '198DA3')
 put(cq.Compound.makeCompound(list(acc.values())),'Contacts','312D34')
 assembly.export(str(OUT/'Assembly'/('0%d_envelopes.step'%i)))
if __name__=='__main__':
 A=parts3();export(A)
 results=[]
 for i in (1,2):
  base,b,fs=buildboard(i)
  seen=set()
  for j,cfg in enumerate(itertools.product([5,50],['+','-','CM','DM']) if i==1 else itertools.product([-1,1],[-1,1])):
   fix,mov,acc=setup(i,cfg,A)
   if not j:render(i,base,b,fix,mov,acc)
   errs=set()
   if not j:check(fix,b,seen)
   check(mov,b,errs);check(mov,acc,errs);check(mov,mov,errs);check(fix,mov,errs);check(fix,acc,errs)
   check(acc,acc,errs)
   check(acc,{k:q for k,q in b.items()if not (k.startswith('JP')or k.startswith('SW'))},errs)
   results.append([i,cfg,sorted(errs|seen)])
   print(i,cfg,sorted(errs|seen),flush=True)
 if True:
  for v in [-.75,-.5,-.25,0,.25,.50,.75]:
   F,M,T=setup(2,(v,v),A)
   errs=set();check(M,b,errs);check(M,T,errs);check(M,M,errs)
   results.append(['travel',v,sorted(errs)])
 (OUT/'intersections.json').write_text(json.dumps(results,indent=1))
 assert not any(i[-1] for i in results),results
