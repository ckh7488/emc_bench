"""Generate and solve local two-port geometry from ISN board files. Run from package root."""
from common import *
from shapely.geometry import Polygon,LineString,box,Point
from shapely.ops import unary_union
import numpy as np,xml.etree.ElementTree as E,hashlib
def simulate(tag,dx=.25,nt=30000,threads=2,rev="M3",generate=False):
 assert tag in ("I2","I4")
 target=Path('stage/KiCad' if rev=='M3' else 'base')
 if not target.exists():target=Path('KiCad' if rev=='M3' else 'Reference')
 f=target/'ethernet02/isn_t8/isn_t8.kicad_pcb'
 p=read(f);path=Path('EM')/(rev+'_'+tag+'_'+str(round(dx*1000)))
 path.mkdir(parents=True,exist_ok=True)
 d=E.Element('openEMS')
 def add(r,k,**kwargs):return E.SubElement(r,k,{u:str(v) for u,v in kwargs.items()})
 fd=add(d,'FDTD',NumberOfTimesteps=nt,endCriteria='1e-5',f_max=2.25e9)
 add(fd,'Excitation',Type=0,f0=0,fc=2.25e9)
 add(fd,'BoundaryCond',**{side:'PML_8' for side in ['xmin','xmax','ymin','ymax','zmin','zmax']})
 c=add(d,'ContinuousStructure',CoordSystem=0)
 g=add(c,'RectilinearGrid',DeltaUnit=.001,CoordSystem=0)
 # Actual first-pair window. Back ground absent here per ISN stack/zone.
 x0,y0=71,80
 clip=box(62.8,62.5,79.2,98.10)
 # Preserve the true gap between conductors. Coarsen the ambient-air mesh.
 def far(x):return x+dx*np.cumsum([1,1.22,1.45,1.75,2.2,2.7,3.2,3.8,4.5,5,5.6,6,6.4,6.8])
 offset=.15 if rev=='M3' else .275
 xx=np.arange(offset,8.5+dx/2,dx)
 x=np.r_[xx,far(xx[-1])]
 X=np.round(np.r_[-x[::-1],x],6)
 yy=np.arange(-round(18/dx),round(19/dx)+1)*dx
 Y=np.round(np.r_[-far(-yy[0])[::-1],yy,far(yy[-1])],6)
 Z=np.round(np.r_[-far(0)[::-1],np.linspace(0,1.5,round(1.5/dx)+1),1.5+far(0)],6)
 for nm,ar in zip('XYZ',[X,Y,Z]):add(g,nm+'Lines').text=','.join('%.7f'%v for v in ar)
 props=add(c,'Properties')
 def obj(ty,tag,**kw):return add(props,ty,Name=tag,**kw)
 def block(o,a,b,pr):
  t=add(add(o,'Primitives'),'Box',Priority=pr)
  for r,w in zip(['P1','P2'],[a,b]):add(t,r,**dict(zip('XYZ',np.round(np.array(w)-[x0,y0,0],7))))
 def metal(tag,lo,hi):block(obj('Metal',tag),snap(lo),snap(hi),18)
 def elem(name,lo,hi,dr,ohm):block(obj('LumpedElement',name,Direction=dr,Caps=1,R=ohm),snap(lo),snap(hi),30)
 def snap(a):
  return tuple(float(u[np.argmin(abs(u-(v-w)))])+w for u,v,w in zip((X,Y,Z),a,(x0,y0,0)))
 def port(i,lo,hi,dr,R):
  lo=snap(lo);hi=snap(hi)
  elem('P'+str(i),lo,hi,dr,R)
  if i==0:block(obj('Excitation','Pulse',Type=0,Excite=['-1,0,0','','0,0,-1'][dr]),lo,hi,dr+32)
  block(obj('ProbeBox','u'+str(i),Type=0,Weight=-1),lo,hi,40)
  mid=(np.array(lo)+hi)*.5
  block(obj('ProbeBox','i'+str(i),Type=1,Weight=1,NormDir=dr),mid,mid,40)
 mat=obj('Material','core');add(mat,'Property',Epsilon=4.2);block(mat,(x0-50,y0-50,0),(x0+50,y0+50,1.5),1)
 def polygons(geom,label,elev):
  buf=add(obj('Metal',label),'Primitives')
  def put(poly):
   if poly.is_empty:return
   if not isinstance(poly,Polygon):
    for sub in getattr(poly,'geoms',[]):put(sub)
    return
   if poly.area<.003:return
   if poly.interiors:
    lx,ly,hx,hy=poly.bounds
    z=Polygon(poly.interiors[0]).representative_point().x
    put(poly.intersection(box(lx-1,ly-1,z,hy+1)))
    put(poly.intersection(box(z,ly-1,hx+1,hy+1)));return
   el=add(buf,'Polygon',Priority=12,Elevation=elev,NormDir=2)
   for x,y in list(poly.exterior.coords)[:-1]:add(el,'Vertex',X1=round(x-x0,6),X2=round(y-y0,6))
  # GEOS chooses a different ring start after re-ordering footprints. Keep
  # the initial tangent vertex on the P1- pickoff so Douglas-Peucker (.015 mm)
  # makes the same corner on the post-DRC export. Only rotate existing points.
  def stable(r):
   if r.is_empty:return
   if not isinstance(r,Polygon):
    for item in r.geoms:stable(item)
    return
   xy=list(r.exterior.coords)[:-1]
   for h,(x,y) in enumerate(xy):
    sx,sy=(75.100637,87.213137) if tag=='I2' else (73.9,86.5)
    if abs(x-sx)<1.e-6 and abs(y-sy)<1.e-6:
     r=Polygon(xy[h:]+xy[:h],r.interiors);break
   put(r.simplify(.015,preserve_topology=True))
  stable(geom.intersection(clip))
 for zone in parts(p,'zone'):
  for i,t in enumerate(parts(zone,'filled_polygon')):
   poly=Polygon([list(map(float,xy[1:]))for xy in parts(get(t,'pts'),'xy')]).buffer(0)
   layer=val(t,'layer')
   if not poly.intersects(clip) or poly.intersection(clip).area<.003:continue
   polygons(poly,layer+str(i),1.5 if layer=='F.Cu' else 0)
 names={'P1+','P1-','AC_P1+','AC_P1-','A_P1+','A_P1-','B_P1+','B_P1-','CM_NODE','CM_NODE_COMP'}
 for ly,zz in [('F.Cu',1.5),('B.Cu',0)]:
  shapes=[]
  for t in parts(p,'segment'):
   if val(t,'net')[1:]not in names or val(t,'layer')!=ly:continue
   shapes.append(LineString([xyz(t,'start'),xyz(t,'end')]).buffer(float(val(t,'width'))/2,quad_segs=4))
  for f0 in parts(p,'footprint'):
   for t in parts(f0,'pad'):
    name=val(t,'net')[1:]
    if name not in names:continue
    if ly=='B.Cu' and t[2]=='smd':continue
    x,y=globalpt(f0,t);w,h=xyz(t,'size')
    if len(get(t,'at'))>3 and float(get(t,'at')[3])%180:w,h=h,w
    shapes.append(Point(x,y).buffer(w/2,quad_segs=6) if t[3]=='circle' else box(x-w/2,y-h/2,x+w/2,y+h/2))
    if t[2]=='thru_hole' and ly=='F.Cu' and clip.contains(Point(x,y)):
     metal(ref(f0)+'_'+uq(t[1]),(x-.32,y-.32,-.95),(x+.32,y+.32,10.14))
  if shapes:polygons(unary_union(shapes),ly+'traces',zz)
 for j,t in enumerate(parts(p,'via')):
  x,y=at(t)
  if val(t,'net')[1:] in names|{'GND'} and clip.contains(Point(x,y)):
   a=float(val(t,'size'))*.48
   metal('v'+str(j),(x-a,y-a,0),(x+a,y+a,1.5))
 fs={ref(ff):ff for ff in parts(p,'footprint')}
 def gap(refname):
  f0=fs[refname]
  t1,t2=parts(f0,'pad');x,y=globalpt(f0,t1);x2,y2=globalpt(f0,t2)
  assert x==x2 and y2>y
  low=y+xyz(t1,'size')[0]/2;high=y2-xyz(t2,'size')[0]/2
  return x,max(a for a in Y+y0 if a<low-1e-5),min(a for a in Y+y0 if a>high+1e-5)
 for side in [-1,1]:
  s=str(side)
  x,ya,yb=gap('C'+('1'if side==-1 else '2'))
  metal('cap'+s,(x-.3,ya,1.5),(x+.3,yb,1.5))
  for index in ([1,2]if side==-1 else [3,4]):
   u,l,h=gap('R'+str(index))
   ohm=float(uq(prop(fs['R'+str(index)],'Value')[2]).split()[0])
   elem('Tap'+str(index),(u,l,1.5),(u,h,1.5),1,ohm)
  u=71+side*2.2;dy=-2.5 if tag=='I2' else 2.5
  for i,y in enumerate([89.6,89.6+dy]):metal('pad'+s+str(i),(u-.25,y-.25,1.5),(u+.25,y+.25,2.75))
  metal('sw'+s,(u-.23,min(89.6,89.6+dy),2.75),(u+.23,max(89.6,89.6+dy),2.75))
 # Port 0 at the inner edges of each trace, port 1 at the choke's input lands
 port(0,(x0-offset,62.5,1.5),(x0+offset,62.5,1.5),0,100)
 end=min(z for z in X if z>=1.75-1e-6)
 port(1,(x0-end,96.7,1.5),(x0+end,96.7,1.5),0,100)
 E.ElementTree(d).write(path/'model.xml',encoding='utf-8',xml_declaration=True)
 (path/'case.json').write_text(json.dumps(dict(board=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),cell=dx,cells=len(X)*len(Y)*len(Z),case=tag,steps=nt),indent=2))
 if generate:return
 with open(path/'solver.log','w')as o:
  import time
  r=subprocess.Popen(['openEMS','model.xml','--numThreads='+str(threads)],cwd=path,stdout=o,stderr=subprocess.STDOUT)
  while r.poll() is None:
   time.sleep(1)
   log=(path/'solver.log').read_text()
   if 'Unused primitive' in log or (path/'stop').exists():
    r.terminate();r.wait();raise RuntimeError(str(path)+' inspect log')
  assert r.returncode==0
if __name__=='__main__':simulate(sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5],'--xml' in sys.argv)
