"""Electrostatic check of four copper sheets, air above and below. No packaged parts, through barrels or solder mask."""
from common import *
from shapely.geometry import Polygon,LineString,box,Point
from shapely import intersects_xy,prepare
from scipy.fft import rfft2,irfft2,fftfreq,rfftfreq
import numpy as np,hashlib
layers=("F.Cu","In1.Cu","In2.Cu","B.Cu")
def raster(board,N,dx,dxshift=0):
 # codes: 1 = reference, 2 and up = independent net indices
 M=np.zeros((4,N,N),np.uint8)
 x=97.5+(np.arange(N)-N*.5+dxshift)*dx
 y=93.5+(np.arange(N)-N*.5+dxshift)*dx
 def paint(a,lay,net):
  if lay not in layers or a.is_empty:return
  i=layers.index(lay)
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
  for ly in (layers[0],layers[3]):paint(Point(*at(t)).buffer(float(val(t,'size'))*.5),ly,val(t,'net'))
 for f in parts(board,'footprint'):
  for t in parts(f,'pad'):
   if t[2]=='np_thru_hole':continue
   u,v=globalpt(f,t);w,h=xyz(t,'size')
   if float((get(t,'at')+[0])[3])%180:w,h=h,w
   a=Point(u,v).buffer(w/2) if t[3]=='circle' else box(u-w/2,v-h/2,u+w/2,v+h/2)
   for ly in layers:
    if t[2]=='thru_hole' or ly==val(f,'layer'):paint(a,ly,val(t,'net'))
 return M
def solver(N,dx,d=.25,core=1.,eps=4.2):
 # Fourier response per unit surface charge / epsilon0, thickness in mm; periodic lateral boundary
 k=2*np.pi*np.hypot(fftfreq(N,dx)[:,None],rfftfreq(N,dx)[None,:]);k[0,0]=1
 # Fourier-domain Dirichlet-to-Neumann matrix. Split the symmetric stack into
 # even (insulated midplane) and odd (grounded midplane) half-stacks, invert.
 A=k*(1+eps/np.tanh(k*d));B=-k*eps/np.sinh(k*d)
 mid=np.tanh(k*core/2)
 vv=[]
 for i,t in enumerate((mid,1/mid)):
  D=k*eps*(1/np.tanh(k*d)+t)
  scale=1/(A*D-B*B)
  h=np.array([D,-B,A])*scale
  h[:,0,0]=np.array([d,-d,d])/(4*eps) if i==0 else np.array([d+core/2,core/2,core/2])/eps
  vv.append((h*.5).astype("f"))
 (a,b,c),(u,w,y)=vv
 lib=None
 if Path("work/field.so").exists():
  import ctypes as ct
  lib=ct.CDLL("./work/field.so")
  lib.init.restype=ct.c_void_p
  ker=np.ascontiguousarray(vv)
  state=ct.c_void_p(lib.init(N,ct.c_void_p(ker.ctypes.data)))
 def solve(M,n,other):
  active=M==n
  idx=np.where((active|(M==1) if not other else M>0).ravel())[0]
  hot=active.ravel()[idx]
  goal=hot.astype('f');goal-=goal.mean(dtype='d')
  g=np.zeros_like(M,dtype='f')
  def green(v):
   if lib:
    result=np.empty_like(v)
    lib.op(state,len(idx),ct.c_void_p(idx.ctypes.data),ct.c_void_p(v.ctypes.data),ct.c_void_p(result.ctypes.data))
    return result
   g.ravel()[idx]=v
   z=rfft2(g,workers=1)
   s,t=z[0]+z[3],z[1]+z[2]
   h,j=z[0]-z[3],z[1]-z[2]
   E=a*s+b*t;O=u*h+w*j
   z[0]=E+O;z[3]=E-O
   E=b*s+c*t;O=w*h+y*j
   z[1]=E+O;z[2]=E-O
   o=irfft2(z,workers=1).ravel()[idx]
   return o-o.mean(dtype='d').astype('f')
  # Preconditioner for low spatial frequencies. SPD block projection on
  # the active 3x3 cells spanning the stack. Project the mean to zero again.
  group=((idx%(N*N)//(3*N))*((N+2)//3)+(idx%N)//3)
  weights=.025*dx/.25
  frac=((1-weights)/np.maximum(1,np.bincount(group))).astype("f")
  def pre(v):
   z=v-(frac*np.bincount(group,weights=v).astype("f"))[group]
   return z-z.mean(dtype="d").astype("f")
  q=np.zeros_like(goal);r=goal;p=pre(goal);rr=p@r;rr0=r@r
  for k in range(1,351):
   t=green(p);step=rr/(t@p)
   q+=step*p;r=r-step*t
   if r@r<1e-8*rr0:break
   z=pre(r);nrr=z@r
   p=z+nrr/rr*p;rr=nrr
  q-=q.mean(dtype='d').astype('f')
  err=green(q)-goal
  return np.bincount(M.ravel()[idx],weights=q,minlength=M.max()+1)[1:]*(dx*dx*8.8541878128e-3), k, np.linalg.norm(err)/np.linalg.norm(goal)
 return solve,(lambda:lib.clearField(state) if lib else None)

def run(source,out,N,period,shift):
 global codes
 p=read(source);dx=period/N
 # All witness conductors, unconnected metal and the reference share the AC boundary.
 names=['/GND']+sorted([uq(a[1]) for a in set((0,g[1]) for f in parts(p,"footprint")for pad in parts(f,"pad")for g in parts(pad,"net")) if uq(a[1]).startswith('/') and not uq(a[1]).startswith(('/IND_','/GND'))])
 codes={s:i+1 for i,s in enumerate(names)}
 print('grid',N,'pitch',dx,'nets',len(names),flush=True)
 M=raster(p,N,dx,shift)
 assert all(np.bincount(M.ravel(),minlength=len(names)+1)[1:])
 digest=hashlib.sha256(M.tobytes()+Path(__file__).read_bytes()+str((names,N,period,shift,get(get(p,"setup"),"stackup"))).encode()).hexdigest()
 if Path(out).exists():
  old=json.loads(Path(out).read_text())
  if old.get("raster_sha256")==digest:
   old["sha256"]=hashlib.sha256(Path(source).read_bytes()).hexdigest()
   Path(out).write_text(json.dumps(old,indent=1));print("same stack, grid and nets, using field cache");return
 ss,release=solver(N,dx);data=[];res=[]
 for j in range(1,len(names)+1):
  values,k,e=ss(M,j,True)
  res.append(float(e));data.append(values)
  if j%10==1:print(j,names[j-1],k,e,values[j-1],flush=True)
 release()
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
 Path(out).write_text(json.dumps(dict(raster_sha256=digest,file=Path(source).name,sha256=hashlib.sha256(Path(source).read_bytes()).hexdigest(),N=N,period=period,pitch=dx,shift=shift,net=names,residual=max(res),reciprocity_max_pF=float(abs(a-a.T).max()),correction_max_pF=float(abs(A-a).max()),grounded_pF=K,raw_pF=np.round(a,7).tolist(),matrix_pF=np.round(A,7).tolist()),indent=1))
if __name__=='__main__':
 run(sys.argv[1],sys.argv[2],int(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]))
