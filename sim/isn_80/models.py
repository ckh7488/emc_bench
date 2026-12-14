"""Spec exploration. The common-core elements below are requirements, not a catalog part."""
import numpy as np
from functools import lru_cache
import csv
@lru_cache(None)
def raw(k=4,src='S4P',gen='M9'):
 z=np.load(f'out/{gen}_{k}_{src}_open.npz')
 return z['f'],z['Y']
def db(x):
 return 20*np.log10(np.maximum(abs(x),1e-18))
def section(Y,series,near=0,far=0):
 a,b,c,d=Y
 g=1/series
 x=1/(g+a+far)
 return (near+g*(a+far)*x,g*x*b,g*x*c,d-c*b*x),x
def analysis(k=4,src='S4P',gen='M9',design='tap',n=1,L=1.4,C=3,Rp=4000,Ci=None,Co=3,feed=.02,Rd=150,Rm=680,Rt=None,Lp=0,Ls=None,Ct=100,Cd=22,Cm=10,Rx=50,ae=25,idx=slice(None),L2=None,C2=None,Rp2=None,RC=0,cpad=1.2,rb=0,cb=0):
 f,Y=raw(k,src,gen)
 f=f[idx];Y=Y[idx]
 w=2j*np.pi*f
 if isinstance(ae,str) and ae=='RC':ae=75/k+1/(w*1e-9)
 if isinstance(ae,str) and ae=='short':ae=.1
 if isinstance(ae,str) and ae=='open':ae=1e8
 if Ci is None:Ci=6 if k==4 else 4
 if Ls is None:Ls=135 if k==4 else 80
 if Rt is None:Rt=94 if design=='tap' else (78 if k==4 else 61)
 # All active conductors are co-excited. Equivalent supply and return port currents are sums.
 y=(Y[:,0,0],Y[:,0,1],Y[:,1,0],Y[:,1,1])
 ys=2*k/(Rm+1/(w*Cm*1e-9)+w*1.5e-9)
 # One section sees total current (single aperture), not k copies in parallel.
 zd=.2+1/(1/(w*(L if L2 is None else L2)*1e-3)+w*(C if C2 is None else C2)*1e-12+1/(Rp if Rp2 is None else Rp2))
 for j in range(n):
  y,_=section(y,zd,0,ys)
 load=1/(1/Rx+w*Co*1e-12)
 if design=='tap':
  # M1-like resistive taps on each wire, effective RT after combining active branches.
  # A shunt C at the summing point and a shared coil before the 50 ohm receiver.
  # No claim that old copper is achievable at Ci.
  zout=load+Ls*1e-9*w+.6
  za=1/(1/zout+cpad*1e-12*w)
  zpick=Rt-rb+rb/(1+w*cb*1e-12*rb)+1/(2*k*Ct*1e-9*w)+za
  gain=za/zpick*load/zout
  a,b,c,d=y
  a=a+1/zpick
 elif design=='sense':
  # Ideal 1:1 ninth sense winding referred to the aggregate common-mode port.
  # Leakage is split between primary and secondary; direct bypass C includes winding and pads.
  zm=1/(1/(w*L*1e-3)+w*C*1e-12+1/Rp)
  zs=Rt-rb+rb/(1+w*cb*1e-12*rb)+.35+w*Ls*1e-9+load
  q=1/(1/zm+1/zs)
  zf=Lp*w*1e-9+q+.1
  sh=2*k/(Rd+1/(w*Cd*1e-9)+w*1.5e-9)
  (a,b,c,d),x=section(y,zf,0,sh)
 else:raise ValueError
 cross=w*feed*1e-12
 a=a+w*Ci*1e-12+cross
 b=b-cross;c=c-cross;d=d+cross
 va=-c/(d+1/ae)
 z=1/(a+b*va)
 if design=='sense':
  vn=x*(1/zf-y[1]*va)
  gain=(1-vn)*q/zf*load/zs
 dec=-db(b/(a+1/150))
 return f,z,gain,dec
def score(f,z,h,dec):
 lo=f<=30e6
 l=-db(h);v=abs(z);t=np.angle(z,deg=True)
 r=np.array([np.where(lo,130,105)-v,v-np.where(lo,170,210),(abs(t)-20),10*(abs(l-9.5)-np.where(lo,1,2))])
 pts=np.searchsorted(f,np.array([.15,1.5,30])*1e6)
 assert np.allclose(f[pts],np.array([.15,1.5,30])*1e6)
 return np.r_[r.max(),dec[pts],v[lo].min(),v[lo].max(),v[~lo].min(),v[~lo].max(),abs(t).max(),l[lo].min(),l[lo].max(),l[~lo].min(),l[~lo].max(),t[-1]]
if __name__=='__main__':
 for k in (4,2):
  for name in ('tap','sense'):
   for n in [0,1,2]:
    print(k,name,n,score(*analysis(k,design=name,n=n)).round(2))

