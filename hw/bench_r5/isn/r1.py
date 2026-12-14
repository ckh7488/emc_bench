"""R1 2P and 4P small-signal model, derived from ISN_R1/sim/network.py.
Reduced matrices and original 50-ohm records in r1_input.npz.
Rs accepts complex load arrays at J10. See README.md.
"""
from pathlib import Path
import numpy as np
folder=Path(__file__).resolve().parent
with np.load(folder/'r1_input.npz') as src: data={k:src[k] for k in src.files}
F=data['F']
def reduced4(k,src):
 return data[f'{k}_{src}']
def db(x):
 return 20*np.log10(np.maximum(abs(x),1e-15))
def choke(w,L,C,P):
 return .18+1/(1/(w*L*1e-3)+w*C*1e-12+1/P)
def step(y,ys,h=0):
 a,b,c,d=y
 x=1/(a+h+ys)
 return (ys*(a+h)*x,b*ys*x,c*ys*x,d-b*c*x),x
def defaults(k):
 return dict(Ci=7 if k==2 else 9,Lp=60,Co=26 if k==2 else 31,Cx=.02,L=0.85,C=4,P=3500,L2=.85,C2=4,P2=3500,L3=.85,C3=4,P3=3500,Rt=47.5 if k==2 else 53.6,Ct=43 if k==2 else 39,Ls=212 if k==2 else 232,Rd=220 if k==2 else 390,Rm=240 if k==2 else 430,Cd=22,Cm=10,Rs=50,Ca=4*k,Cw=3*k,Cb=4*k,Re=1.2)
def calc(k,src='WE4',idx=slice(None),ae=25,**p):
 assert set(p).issubset(defaults(k)) and src in ('WE4','LT4')
 s=defaults(k);s.update(p)
 Ci,Lp,Co,Cx,L,C,P,L2,C2,P2,L3,C3,P3,Rt,Ct,Ls,Rd,Rm,Cd,Cm,Rs,Ca,Cw,Cb,Re=s.values()
 w=F[idx]*2j*np.pi
 z3=choke(w,L3,C3,P3)
 yy=reduced4(k,src)[idx]*k
 va,vb,vc,vd=(yy[:,i,j] for i,j in [(0,0),(0,1),(1,0),(1,1)])
 a,b,c,d=(1/z3,-1/z3,-1/z3,1/z3+w*Ca*1e-12)
 x=1/(vd+a+w*Cw*1e-12)
 y=(va-vb*x*vc,-vb*b*x,-c*x*vc,d-b*c*x)
 u=2*k/(Rm+1/(w*Cm*1e-9)+w*2.5e-9)+w*Cb*1e-12
 y,_=step(y,1/choke(w,L2,C2,P2),u)
 load=1/(1/Rs+w*Co*1e-12)
 zm=choke(w,L,C,P)-.18
 zs=1/(1/Rt+w*Ct*1e-12)+Re+w*Ls*1e-9+load
 zp=1/(1/zm+1/zs)
 zpri=.1+w*Lp*1e-9+zp
 sh=2*k/(Rd+1/(w*Cd*1e-9)+w*2.5e-9)+w*Cb*1e-12
 (a,b,c,d),x=step(y,1/zpri,sh)
 cc=w*Cx*1e-12
 a=a+cc+w*Ci*1e-12;b=b-cc;c=c-cc;d=d+cc
 v=-c/(d+1/ae)
 z=1/(a+b*v)
 h=(1-x*(1/zpri-y[1]*v))*zp/zpri*load/zs
 iso=-db(b/(a+1/150))
 return z,h,iso
def metrics(k,src='WE4',idx=slice(None),**p):
 f=F[idx];z,h,u=calc(k,src,idx,**p)
 z,h,u=np.broadcast_arrays(z,h,u)
 lo=f<=30e6; x=abs(z);t=np.abs(np.angle(z,deg=True));l=-db(h)
 q=np.searchsorted(f,[.15e6,1.5e6,30e6]);assert np.all(f[q]==[.15e6,1.5e6,30e6])
 return np.array([x[...,lo].min(-1),x[...,lo].max(-1),t[...,lo].max(-1),l[...,lo].min(-1),l[...,lo].max(-1),x[...,~lo].min(-1),x[...,~lo].max(-1),t[...,~lo].max(-1),l[...,~lo].min(-1),l[...,~lo].max(-1),*[u[...,i] for i in q]])
def margin(m):
 a,b,c,d,e,f,g,h,i,j,x,y,z=m
 return np.array([np.minimum.reduce([a-130,170-b,f-105,210-g]),20-np.maximum(c,h),np.minimum.reduce([d-8.5,10.5-e,i-7.5,11.5-j]),np.minimum.reduce([x-35,y-55,z-55])])

# Independent 8-node check of complex RF loads on both receiver models.
def mna(k,src,Rs):
 # Magnetically isolated 1:1 load referred to a floating branch, RF V is relative to D.
 p=defaults(k);s=2j*np.pi*F
 A=np.zeros((len(F),8,8),complex)
 # E=0, after primary leakage=1, D=2, M=3, Y=4, A=5, EQ=6, RF=7
 def stamp(i,j,g):
  A[:,i,i]+=g
  if j!=None:A[:,j,j]+=g;A[:,i,j]-=g;A[:,j,i]-=g
 stamp(0,5,s*p['Cx']*1e-12);stamp(0,None,s*p['Ci']*1e-12)
 stamp(0,1,1/(.1+s*60e-9));stamp(1,2,1/(s*.85e-3)+s*4e-12+1/3500)
 stamp(1,6,1/p['Rt']+s*p['Ct']*1e-12)
 stamp(6,7,1/(1.2+s*p['Ls']*1e-9));stamp(7,2,1/Rs+s*p['Co']*1e-12)
 for a,b,c in [(2,'Rd',22),(3,'Rm',10)]:stamp(a,None,2*k/(p[b]+s*2.5e-9+1/(s*c*1e-9))+s*k*4e-12)
 blk=1/(.18+1/(1/(s*.85e-3)+s*4e-12+1/3500))
 stamp(2,3,blk);stamp(4,5,blk)
 A[:,3:5,3:5]+=k*reduced4(k,src)
 stamp(4,None,3*k*s*1e-12);stamp(5,None,4*k*s*1e-12)
 def run(drv,term,load):
  Y=A.copy()
  Y[:,term,term]+=1/load
  return np.linalg.solve(Y,np.broadcast_to(np.eye(8)[:,[drv]],(len(F),8,1)))[:,:,0]
 v=run(0,5,25);t=run(5,0,150)
 z,h,iso=calc(k,src,Rs=Rs)
 diff=[float(np.max(abs(x-y))) for x,y in [(z,v[:,0]),(h,(v[:,7]-v[:,2])/v[:,0]),(iso,db(t[:,5]/t[:,0]))]]
 assert max(diff)<1e-6
 return max(diff)
