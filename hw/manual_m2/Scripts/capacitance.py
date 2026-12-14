"""Electrostatic check of two copper sheets in air, dielectric slab. No packaged parts, through barrels or solder mask."""
from common import *
from shapely.geometry import Polygon,LineString,box,Point
from shapely import intersects_xy,prepare
from scipy.fft import rfft2,irfft2,fftfreq,rfftfreq
import numpy as np,hashlib
def raster(board,N,dx,dxshift=0):
 # codes: 1 = reference, 2 = other, 3..6 = driven pair copper, including AC tap pad to first R
 M=np.zeros((2,N,N),np.uint8)
 x=97.5+(np.arange(N)-N*.5+dxshift)*dx
 y=85.5+(np.arange(N)-N*.5+dxshift)*dx
 def paint(a,lay,net):
  if lay not in ('F.Cu','B.Cu') or a.is_empty:return
  i=int(lay=='B.Cu')
  code=1 if net=='/GND' else 2
  k=re.fullmatch(r'/(?:EUT_RJ_|AC_)?P([1-4])[+-]',net)
  if k:code=2+int(k[1])
  xmin,ymin,xmax,ymax=a.bounds
  p,q=np.searchsorted(x,[xmin-1e-7,xmax+1e-7]);r,s=np.searchsorted(y,[ymin-1e-7,ymax+1e-7])
  prepare(a);b=intersects_xy(a,x[None,p:q],y[r:s,None])
  sub=M[i,r:s,p:q]
  if np.any((sub!=0)&(sub!=code)&b):raise RuntimeError([net,lay,a.bounds])
  sub[b]=code
 for z in parts(board,'zone'):
  for f in parts(z,'filled_polygon'):
   paint(Polygon([tuple(map(float,t[1:])) for t in parts(get(f,'pts'),'xy')]).buffer(0),val(f,'layer'),val(z,'net'))
 for t in parts(board,'segment'):paint(LineString([xyz(t,'start'),xyz(t,'end')]).buffer(float(val(t,'width'))/2),val(t,'layer'),val(t,'net'))
 for t in parts(board,'via'):
  for ly in ('F.Cu','B.Cu'):paint(Point(*at(t)).buffer(float(val(t,'size'))*.5),ly,val(t,'net'))
 for f in parts(board,'footprint'):
  for t in parts(f,'pad'):
   if t[2]=='np_thru_hole':continue
   u,v=globalpt(f,t);w,h=xyz(t,'size')
   if float((get(t,'at')+[0])[3])%180:w,h=h,w
   a=Point(u,v).buffer(w/2) if t[3]=='circle' else box(u-w/2,v-h/2,u+w/2,v+h/2)
   for ly in ('F.Cu','B.Cu'):
    if t[2]=='thru_hole' or ly==val(f,'layer'):paint(a,ly,val(t,'net'))
 return M
def solver(N,dx,h=1.5,eps=4.2):
 # Fourier response per unit surface charge / epsilon0, thickness in mm; periodic lateral boundary
 k=2*np.pi*np.hypot(fftfreq(N,dx)[:,None],rfftfreq(N,dx)[None,:]);k[0,0]=1
 a=np.tanh(k*h/2)
 plus=1/(k*(1+eps*a));minus=1/(k*(1+eps/a))
 plus[0,0]=0;minus[0,0]=h/(2*eps)
 kern=np.array([plus,minus],np.float32)
 def solve(M,n,other):
  active=(M>=3)&(M<=2+n)
  idx=np.where((active|(M==1) if not other else M>0).ravel())[0]
  hot=active.ravel()[idx]
  goal=hot.astype('f');goal-=goal.mean(dtype='d')
  g=np.zeros_like(M,dtype='f')
  def green(v):
   g.ravel()[idx]=v
   z=np.stack([g[0]+g[1],g[0]-g[1]])
   z=irfft2(rfft2(z,workers=2)*kern,workers=2)
   o=np.stack([z[0]+z[1],z[0]-z[1]]).ravel()[idx]*.5
   return o-o.mean(dtype='d').astype('f')
  q=np.zeros_like(goal);p=r=goal;rr=r@r;rr0=rr
  for k in range(1,241):
   t=green(p);step=rr/(t@p)
   q+=step*p;r=r-step*t
   nrr=r@r
   if nrr<1e-8*rr0:break
   p=r+nrr/rr*p;rr=nrr
  q-=q.mean(dtype='d').astype('f')
  err=green(q)-goal
  return dict(pairs=n,scenario='rest_to_ground' if other else 'rest_omitted',pitch_mm=dx,N=N,period_mm=round(N*dx,3),iterations=k,rel_residual=float(np.linalg.norm(err)/np.linalg.norm(goal)),maxerr_V=float(np.max(abs(err))),area_mm2=round(float(hot.sum()*dx*dx),3),cap_pF=round(float(np.sum(q[hot],dtype='d')*dx*dx*8.8541878128e-3),5))
 return solve
if __name__=='__main__':
 target=Path('cad/out'if Path('cad/out').exists() else 'KiCad')/'ethernet02/isn_t8/isn_t8.kicad_pcb'
 p=read(target);result=[]
 print('Input SHA256',hashlib.sha256(target.read_bytes()).hexdigest(),flush=True)
 # validation on a periodic, completely filled parallel plate
 n=128;dx=.25;st=solver(n,dx);m=np.ones((2,n,n),np.uint8);m[0]=3
 value=st(m,2,False)['cap_pF'];ideal=(dx*n)**2*8.8541878128e-3*4.2/1.5
 print('full plane check pF',value,ideal,flush=True);assert abs(value/ideal-1)<2e-6
 for N,dx,shift in [(480,.4,.0),(768,.25,.47),(960,.2,.0),(1152,.2,.5)]:
  M=raster(p,N,dx,shift);ss=solver(N,dx)
  for n in (2,4):
   for other in (False,True):
    v=ss(M,n,other);v['shift_cells']=shift;result.append(v)
    print(v,flush=True)
    Path('capacitance.json').write_text(json.dumps(result,indent=1))
