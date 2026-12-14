import numpy as np, hashlib, re
from pathlib import Path
from scipy.interpolate import interp1d
def load_file(path):
 b=Path(path).read_bytes()
 raw=b.decode('cp1252',errors='replace')
 hdr=raw[:raw.index('#')]
 assert re.search('P/N: *744272222',hdr)
 assert re.search('Port 1.*1 .*2 .*Port 3',hdr) and re.search('Port 2.*4 .*3 .*Port 4',hdr)
 lines=[x.partition('!')[0].strip()for x in raw.splitlines() if x.partition('!')[0].strip()]
 assert lines[0].upper().split()==['#','HZ','S','RI','R','50']
 a=np.asarray([float(y)for line in lines[1:]for y in line.split()]).reshape(-1,33)
 f=a[:,0];S=(a[:,1::2]+1j*a[:,2::2]).reshape(-1,4,4)
 assert len(f)==801 and (np.diff(f)>0).all() and f[0]==1e4 and f[-1]==1e9 and np.isfinite(a).all()
 return f,S,hashlib.sha256(b).hexdigest()
def db(v):return 20*np.log10(np.maximum(abs(v),1e-25))
Q=np.array([[1,-1,0,0],[0,0,1,-1],[1,1,0,0],[0,0,1,1]])/np.sqrt(2)
def mixed(s):return Q@s@Q.T
def passivity(s):return np.linalg.svd(s,compute_uv=False)[:,0]
def clean(s): # Alternative for sensitivity only
 v=(s+s.swapaxes(-1,-2))/2
 u,r,p=np.linalg.svd(v)
 return (u*np.minimum(1,r)[:,None,:])@p
def sy(s):
 return np.linalg.solve(np.eye(4)+s,np.eye(4)-s)/50
def interp(f,s,d):return interp1d(f,s,axis=0,kind='linear',bounds_error=True)(d)
def estimate(f):
 # Reference from the existing two-section coupled choke, expressed in even/odd modes.
 w=2j*np.pi*f; K=1-.0506e-6/.0022
 y=np.zeros((len(f),4,4),complex)
 for sign in [1,-1]:
  L=.0022*(1+sign*K)
  z=.20+1/(1/7599.68026+1/(w*L*.0444366783))+1/(1/12581.87444+1/(w*L*.9555633217))
  g=1/z+w*1.989418605e-12
  a=np.array([1,sign,-1,-sign])/np.sqrt(2)
  y+=g[:,None,None]*np.outer(a,a)
 for a in [[1,-1,0,0],[0,0,1,-1]]:y+=(w*2.50e-12)[:,None,None]*np.outer(a,a)
 return np.linalg.solve(np.eye(4)+50*y,np.eye(4)-50*y)
if __name__=='__main__':
 import sys
 f,s,sha=load_file(sys.argv[1]);print(sha,len(f),f[0],f[-1])
 for a,b in [(.15,30),(30,80),(80,100)]:
  mask=(f>=a*1e6)&(f<=b*1e6)
  q=s[mask];p=passivity(q)
  print(a,b,len(p),p.min(),p.max(),(p>1).sum(),(p>1.01).sum(),'nonrecip',abs(q-q.transpose(0,2,1)).max(),'cond',np.linalg.cond(np.eye(4)+q).max())
 m=np.array([.15,.3,.5,1,2,2.5,5,10,15,20,25,30,40,50,60,70,80,90,100])*1e6
 a=interp(f,s,m)
 for typ,r in [('old',estimate(m)),('4p',a)]:
  t=mixed(r);print(typ,'MHz Sdd21 Sdd11 Scc21 Scc11 Scd21 Scd11 |Y(1,2,3,4) sum|')
  for v,y,mt in zip(m,t,sy(r)):print('%5.2f'%(v/1e6),*[round(float(z),2) for z in db(y[[1,0,3,2,3,2],[0,0,2,2,0,0]])],'{:6.1f}u'.format(abs(mt.sum())*1e6))
EXPECTED='0954baad8214feb1e73359b3c173c8fd66c611c87faf5b794a002dc428d9d507'
