"""Electrostatic differential check for a grounded plane below the board.
Measure the input group Maxwell diagonal with all other PCB conductors at 0 V.
This is a lumped delta-C projection, not a full model of the mounting structure.
"""
import numpy as np,re
from scipy.fft import fftfreq,rfftfreq,rfft2,irfft2
import extract as es
from suite import *

def kernel(n,dx,h):
 # For each Fourier mode, invert the four-sheet electrostatic DtN operator.
 # Air is open above. Below B.Cu it is open or terminated at a PEC at -h.
 er=4.6; thickness=np.array([.2104,1.065,.2104])
 k=2*np.pi*np.hypot(fftfreq(n,dx)[:,None],rfftfreq(n,dx)[None,:]);k[0,0]=1
 self_c=[er*k/np.tanh(k*t) for t in thickness]
 mutual=[-er*k/np.sinh(k*t) for t in thickness]
 diag=[self_c[0]+k,self_c[0]+self_c[1],self_c[1]+self_c[2],self_c[2]+(k if not h else k/np.tanh(k*h))]
 # LDL' factorization, four unit right-hand sides.
 g=np.empty((4,4,*k.shape),dtype='f')
 ell=[]
 for i in range(3):
  ell.append(mutual[i]/diag[i]);diag[i+1]-=ell[i]*mutual[i]
 for j in range(4):
  b=[float(i==j) for i in range(4)]
  for i in range(3):b[i+1]=b[i+1]-ell[i]*b[i]
  for i in range(3,-1,-1):
   b[i]=b[i]/diag[i]-(ell[i]*b[i+1] if i<3 else 0)
   g[i,j]=b[i]
   # Uniform mode. In free air solve in the zero-total-charge subspace.
   g[i,j,0,0]=h+sum(thickness[max(i,j):])/er
 assert np.max(abs(g-g.transpose(1,0,2,3)))<1e-5
 return g

def solve(m,idx,grp,frac,G,h,hot,dx):
 def project(v):return v if h else v-v.mean(dtype='d').astype('f')
 z=np.zeros_like(m,dtype='f')
 def green(q):
  z.ravel()[idx]=q
  a=rfft2(z,workers=1)
  b=np.einsum('ijxy,jxy->ixy',G,a,optimize=False)
  return project(irfft2(b,workers=1).ravel()[idx])
 def pre(v):
  return project(v-(frac*np.bincount(grp,weights=v).astype('f'))[grp])
 goal=project(hot.astype('f'))
 q=np.zeros_like(goal);r=goal;p=pre(goal);rr=p@r;rr0=r@r
 for step in range(700):
  w=green(p);al=rr/(w@p);q+=al*p;r=r-al*w
  if r@r<1e-9*rr0:break
  b=pre(r);rr2=r@b;p=b+(rr2/rr)*p;rr=rr2
 q=project(q)
 e=np.linalg.norm(green(q)-goal)/np.linalg.norm(goal)
 assert e<.0008,e
 return q[hot].sum(dtype='d')*dx*dx*8.8541878128e-3,float(e)

def project(board,grid,sizes,groups):
 d=json.loads((OUT/(grid+'.json')).read_text())
 assert d['sha256']==hashlib.sha256(board.read_bytes()).hexdigest()
 n=d['N'];dx=d['pitch'];names=d['net'];es.codes={x:i+1 for i,x in enumerate(names)}
 m=es.raster(es.read(board),n,dx,d['shift'])
 idx=np.flatnonzero(m.ravel())
 grp=(idx%(n*n)//(3*n))*((n+2)//3)+(idx%n)//3
 frac=((1-.025*dx/.25)/np.maximum(1,np.bincount(grp))).astype('f')
 ref={};out=[]
 for h in sizes:
  G=kernel(n,dx,h)
  for pairs in groups:
   ids=[i+1 for i,x in enumerate(names) if (re.fullmatch('/(?:EUT_RJ_|AC_)?P[1-'+str(pairs)+'][+-]',x) if pairs else x=='/SH_EUT')]
   cap,e=solve(m,idx,grp,frac,G,h,np.isin(m.ravel()[idx],ids),dx)
   if h==0:
    ref[pairs]=cap
    assert abs(d['grounded_pF'][str(pairs)]-cap)<.02,(pairs,cap,d['grounded_pF'])
   delta=cap-ref[pairs]
   assert delta>-.003
   for mode in (['D'+str(pairs)]if pairs else ['S4','S2']):
    a=np.loadtxt(OUT/('nominal_'+mode+'.dat'))
    z=a[:,3]+1j*a[:,4];f=a[:,0]/1e6
    zz=1/(1/z+2j*np.pi*f*delta*1e-6)
    val=abs(zz[f<=30]);hi=abs(zz[(f>=30)&(f<=80)])
    item=dict(grid=grid,mode=mode,h_mm=h,Cgroup_pF=cap,delta_pF=delta,residual=e,
              Z_min=val.min(),Z_max=val.max(),Z80=hi[-1],ext_min=hi.min(),ext_max=hi.max())
    out.append(item)
    print(grid,h,mode,*[round(float(q),4) for q in [cap,delta,val.min(),val.max(),hi[-1],e]],flush=True)
  del G
 return out

if __name__=='__main__':
 board=Path('../../hw/isn/isn_t8_m6/isn_t8.kicad_pcb')
 rows=project(board,'geo',[0,5,10,20],[4,2,0])
 rows+=project(board,'med',[0,10],[4])
 save('plate.csv',rows)
