"""Small-signal comparison using exact network at a chosen set of ports, optional symmetric projection."""
import os
from board import *
from board_ac import make,models
f0,s0,sha=load_file(os.environ['S'])
MHz=np.array([.15,.17,.19,.23,.3,.5,1,2,4,7,10,13,16,19,21,23,25,27,28.5,30,40,50,60,70,80])
def ZL(w,L,v=1):
 a,p,r,d,k=models[L];return d+1/(1/(a*1e-9*v*w+k*np.maximum(w.imag/(2*np.pi),1e6)**.5)+1/(r+1/(p*w*1e-12)))
def YR(w,r):return 1/(r+w*.6e-9)
def transfer(board,f,s,ports):
 b=board
 a=sy(s)
 mat=np.zeros((b.n,1+len(ports)),complex);mat[b.port,0]=1.
 for j,ps in enumerate(ports):
  for x,y in ps:
   for k,n in ((x,1),(y,-1)):
    if k!='0':mat[b.i[k],j+1]+=n/len(ps)**.5
 out=[]
 for w,y in zip(2j*np.pi*f,a):
  vals=b.r+b.c*w+b.l/w+b.s/(b.k*np.sqrt(max(w.imag/(2*np.pi),1e6)))
  vals[b.tz]+=y.ravel()[b.ix]
  m=csc_matrix((vals,b.inds,b.ptr),shape=(b.n,b.n))
  response=splu(m).solve(mat)
  out.append(np.r_[response[[b.recv,b.port,b.ae]],mat[:,1:].T@response])
 return np.array(out)
def compute(T,delta):
 v=np.linalg.solve(np.eye(T.shape[-1]-1)+T[...,3:,1:]*delta[...,None,:],T[...,3:,:1])
 resp=T[...,:3,0]-(T[...,:3,1:]@(v*delta[...,None]))[...,0]
 return resp[...,1],resp[...,0]/resp[...,1]
def cc(t,p):
 return [(f'p{t}{j}_1',f'p{t}{j}_2') for j in p]
def group(m,allports=False):
 g=[cc('r',range(k,k+8,2))for k in (1,2,9,10)]+[cc('l',[12,13]),cc('l',[14,15])]+[[(f'pr{i}_1','0') for i in (60,61)],[(f'pc{i}_1','0')for i in (12,14)]]
 return g
class Case:
 def __init__(self,m,mhz=MHz,full=False,lt=None,**kw):
  make('opt'+str(m),mode=m,src='D',step=250,**kw)
  b=Board('work/opt'+str(m)+'.cir');self.m=m;self.F=mhz
  self.b=b
  f=mhz*1e6;g=group(m)
  self.w=2j*np.pi*f
  self.G=g
  self.S=interp(f0,s0,f) if lt is None else lt
  self.T=transfer(b,f,self.S,[[p]for a in g for p in a] if full else g)
  self.full=full
 def solve(self,l=1200,r=374,q=412,d=910,c=0,ca=0,cb=0,l2=None,pad=0):
  w=self.w
  z=ZL(w,1200)
  ad=YR(w,r)-YR(w,374)+w*ca*1e-12
  bd=YR(w,q)-YR(w,412)+w*cb*1e-12
  ld=1/ZL(w,l)-1/z
  yd=YR(w,d)-YR(w,910)
  par=np.broadcast_arrays(ad,bd,ad,bd,ld,ld if not l2 else 1/ZL(w,l2)-1/z,yd,w*(c/2)*1e-12/(1+(w*1.65e-9+.03)*w*(c/2)*1e-12))
  delta=np.stack(par,axis=-1)
  if self.full:delta=np.repeat(delta,[len(a)for a in self.G],axis=-1)
  return compute(self.T,delta)
def metrics(z,h,mask=MHz<=30):
 f=z[...,mask]
 return np.stack([abs(f).min(-1),abs(f).max(-1),abs(f[...,-1]),np.angle(f[...,-1],deg=True),abs(np.angle(f,deg=True)).max(-1),-db(h[...,mask]).max(-1),-db(h[...,mask]).min(-1),abs(z[...,-1])],-1)
if __name__=='__main__':
 for m in (4,2):
  case=Case(m)
  B=Case(m,full=True)
  for t in [(1200,), (1800,360,350,1200,56),(1500,374,316,1300,1,0,8),(1000,365,320,4700,0,0,20)]:
   aa=metrics(*case.solve(*t));ab=metrics(*B.solve(*t))
   print(m,t,'max error',round(max(abs(aa-ab)),4),ab.round(3))

