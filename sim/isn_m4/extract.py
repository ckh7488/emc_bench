"""Electrostatic check of two copper sheets in air, dielectric slab. No packaged parts, through barrels or solder mask."""
from common import *
from shapely.geometry import Polygon,LineString,box,Point
from shapely import intersects_xy,prepare
from scipy.fft import rfft2,irfft2,fftfreq,rfftfreq
import numpy as np,hashlib
def raster(board,N,dx,dxshift=0):
 # codes: 1 = reference, 2 and up = independent net indices
 M=np.zeros((2,N,N),np.uint8)
 x=97.5+(np.arange(N)-N*.5+dxshift)*dx
 y=85.5+(np.arange(N)-N*.5+dxshift)*dx
 def paint(a,lay,net):
  if lay not in ('F.Cu','B.Cu') or a.is_empty:return
  i=int(lay=='B.Cu')
  code=codes.get(net,1)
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
  active=M==n
  idx=np.where((active|(M==1) if not other else M>0).ravel())[0]
  hot=active.ravel()[idx]
  goal=hot.astype('f');goal-=goal.mean(dtype='d')
  g=np.zeros_like(M,dtype='f')
  def green(v):
   g.ravel()[idx]=v
   z=np.stack([g[0]+g[1],g[0]-g[1]])
   z=irfft2(rfft2(z,workers=1)*kern,workers=1)
   o=np.stack([z[0]+z[1],z[0]-z[1]]).ravel()[idx]*.5
   return o-o.mean(dtype='d').astype('f')
  q=np.zeros_like(goal);p=r=goal;rr=r@r;rr0=rr
  for k in range(1,351):
   t=green(p);step=rr/(t@p)
   q+=step*p;r=r-step*t
   nrr=r@r
   if nrr<1e-8*rr0:break
   p=r+nrr/rr*p;rr=nrr
  q-=q.mean(dtype='d').astype('f')
  err=green(q)-goal
  return np.bincount(M.ravel()[idx],weights=q,minlength=M.max()+1)[1:]*(dx*dx*8.8541878128e-3), k, np.linalg.norm(err)/np.linalg.norm(goal)
 return solve

def run(source,out,N,period,shift):
 global codes
 p=read(source);dx=period/N
 # All witness conductors, unconnected metal and the reference share the AC boundary.
 names=['/GND']+sorted([uq(a[1]) for a in set((0,g[1]) for f in parts(p,"footprint")for pad in parts(f,"pad")for g in parts(pad,"net")) if uq(a[1]).startswith('/') and not uq(a[1]).startswith(('/IND_','/GND'))])
 codes={s:i+1 for i,s in enumerate(names)}
 print('grid',N,'pitch',dx,'nets',len(names),flush=True)
 M=raster(p,N,dx,shift)
 assert all(np.bincount(M.ravel(),minlength=len(names)+1)[1:])
 ss=solver(N,dx);data=[];res=[]
 for j in range(1,len(names)+1):
  values,k,e=ss(M,j,True)
  res.append(float(e));data.append(values)
  if j%10==1:print(j,names[j-1],k,e,values[j-1],flush=True)
 a=np.stack(data)
 b=np.maximum(0,-(a+a.T)/2)
 # Maxwell coefficients become a reciprocal network. Restore zero row sums exactly.
 A=np.diag(b.sum(axis=1))-b
 K={}
 for count in (2,4,0):
  group=[int((re.fullmatch(r'/(?:EUT_RJ_|AC_)?P([1-'+str(count)+r'])[+-]',x) is not None) if count else x=='/SH_EUT') for x in names]
  K[str(count)]=float(group@A@np.array(group))
 # Raw off-diagonal clipping and reciprocity errors are kept for reproducibility.
 print(K,flush=True)
 Path(out).write_text(json.dumps(dict(file=Path(source).name,sha256=hashlib.sha256(Path(source).read_bytes()).hexdigest(),N=N,period=period,pitch=dx,shift=shift,net=names,residual=max(res),reciprocity_max_pF=float(abs(a-a.T).max()),correction_max_pF=float(abs(A-a).max()),grounded_pF=K,raw_pF=np.round(a,7).tolist(),matrix_pF=np.round(A,7).tolist()),indent=1))
if __name__=='__main__':
 run(sys.argv[1],sys.argv[2],int(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]))
