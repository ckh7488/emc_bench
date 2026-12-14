"""Generate and solve local two-port geometry from M2 boards. Run from package root."""
from common import *
from shapely.geometry import Polygon,LineString,box,Point
from shapely.ops import unary_union
import numpy as np,xml.etree.ElementTree as E,hashlib
def simulate(tag,dx,nt,threads=3):
 isn=tag[0]=='I'; neg=tag=='LN'; b=2 if isn else 1
 f=Path('cad/out' if Path('cad/out').exists() else 'KiCad')/Path(dirs(b)[1]+'.kicad_pcb').relative_to('out')
 p=read(f);path=Path('em_ok')/(tag+'_'+str(round(dx*1000)))
 path.mkdir(parents=True,exist_ok=True)
 d=E.Element('openEMS')
 def add(r,k,**kwargs):return E.SubElement(r,k,{u:str(v) for u,v in kwargs.items()})
 fd=add(d,'FDTD',NumberOfTimesteps=nt,endCriteria='1e-5',f_max=4e9)
 add(fd,'Excitation',Type=0,f0=0,fc=4e9)
 add(fd,'BoundaryCond',**{side:'MUR' for side in ['xmin','xmax','ymin','ymax','zmin','zmax']})
 c=add(d,'ContinuousStructure',CoordSystem=0)
 g=add(c,'RectilinearGrid',DeltaUnit=.001,CoordSystem=0)
 # tags LP/LN = single-ended jumper path. I2/I4 = differential path across 2/4-pair pickoff
 x0,y0=(71,80)if isn else (132,144)
 clip=box(62,61.3,80,98.05) if isn else (box(124,117.8,155,169.5) if neg else box(109,117.8,140,169.5))
 def arr(a,z):return np.round(np.arange(math.floor(a/dx),math.ceil(z/dx)+1)*dx,6)
 X=arr(-13,13) if isn else (arr(-12,27) if neg else arr(-27,12))
 Y=arr(-23,22) if isn else arr(-31,30)
 # prevent disappearance of thin MDI taps on coarse meshes
 if isn:
  X=arr(-13,13)
 dz=1.5/round(1.5/dx)
 Z=np.r_[-np.array([9,5.75,3.5,2,1,.45]),np.linspace(0,1.5,round(1.5/dx)+1),np.array([1.9,2.3,2.75,3.3,4.,5.,6.,7.,8.,9.,10.14,11.5,13.5,16.5,21.])]
 for nm,ar in zip('XYZ',[X,Y,Z]):add(g,nm+'Lines').text=','.join('%.7f'%v for v in ar)
 props=add(c,'Properties')
 def obj(ty,tag,**kw):return add(props,ty,Name=tag,**kw)
 def block(o,a,b,pr):
  t=add(add(o,'Primitives'),'Box',Priority=pr)
  for r,w in zip(['P1','P2'],[a,b]):add(t,r,**dict(zip('XYZ',np.round(np.array(w)-[x0,y0,0],7))))
 def metal(tag,lo,hi):block(obj('Metal',tag),lo,hi,18)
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
  put(geom.intersection(clip).simplify(.015,preserve_topology=True))
 for zone in parts(p,'zone'):
  for i,t in enumerate(parts(zone,'filled_polygon')):
   poly=Polygon([list(map(float,xy[1:]))for xy in parts(get(t,'pts'),'xy')]).buffer(0)
   layer=val(t,'layer')
   if not poly.intersects(clip):continue
   polygons(poly,layer+str(i),1.5 if layer=='F.Cu' else 0)
 names={'P1+','P1-','AC_P1+','AC_P1-','A_P1+','A_P1-','B_P1+','B_P1-','CM_NODE','CM_NODE_COMP'}if isn else {'RF_LINE_N','RF_LINE_P','RF_BUS','RF_TERM_N','RF_TERM_P','HYB_A','HYB_B','RF_CM','RF_DM','RF_TERM_CM','RF_TERM_DM'}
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
  polygons(unary_union(shapes),ly+'traces',zz)
 for j,t in enumerate(parts(p,'via')):
  x,y=at(t)
  if val(t,'net')[1:] in names|{'GND'} and clip.contains(Point(x,y)):
   a=float(val(t,'size'))*.48
   metal('v'+str(j),(x-a,y-a,0),(x+a,y+a,1.5))
 if isn:
  for side in [-1,1]:
   x=71+side*6.5;s=str(side)
   metal('cap'+s,(x-.28,74.525,1.5),(x+.28,77.475,1.5))
   for n,y in enumerate([81,87]):elem('Tap'+s+str(n),(x,y-.90,1.5),(x,y+.90,1.5),1,402)
   u=71+side*2.2;dy=-2.5 if tag=='I2' else 2.5
   for i,y in enumerate([89.6,89.6+dy]):metal('pad'+s+str(i),(u-.25,y-.25,1.5),(u+.25,y+.25,2.75))
   metal('sw'+s,(u-.23,min(89.6,89.6+dy),2.75),(u+.23,max(89.6,89.6+dy),2.75))
  port(0,(70.5,61.5,1.5),(71.5,61.5,1.5),0,100)
  port(1,(69.25,96.7,1.5),(72.75,96.7,1.5),0,100)
 else:
  for j,r in enumerate(([0,2] if neg else [1,3])):
   x=126.92+2.54*r
   metal('bridge'+str(j),(x,153.65,6.7),(x+2.54,154.35,7.3))
  port(0,(150 if neg else 114,120.4625,0),(150 if neg else 114,120.4625,1.5),2,50)
  port(1,(132,167.5375,0),(132,167.5375,1.5),2,50)
  for j,x in enumerate([126.92,137.08]):elem('Unused'+str(j),(x+(-1.04 if j==0 else 1.04),151,0),(x+(-1.04 if j==0 else 1.04),151,1.5),2,49.9)
  x=114 if neg else 150
  if clip.contains(Point(x,120.46)):elem('Other',(x,120.46,0),(x,120.46,1.5),2,50)
 E.ElementTree(d).write(path/'model.xml',encoding='utf-8',xml_declaration=True)
 (path/'case.json').write_text(json.dumps(dict(board=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),cell=dx,cells=len(X)*len(Y)*len(Z),case=tag,steps=nt),indent=2))
 with open(path/'solver.log','w')as o:
  import time
  r=subprocess.Popen(['openEMS','model.xml','--numThreads='+str(threads)],cwd=path,stdout=o,stderr=subprocess.STDOUT)
  while r.poll() is None:
   time.sleep(1)
   log=(path/'solver.log').read_text()
   if 'Unused primitive' in log or (path/'stop').exists():
    r.terminate();r.wait();raise RuntimeError(str(path)+' inspect log')
  assert r.returncode==0
if __name__=='__main__':simulate(sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]))
