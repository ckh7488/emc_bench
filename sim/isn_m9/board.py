"""Retain all board elements. Load eight complete 4-port matrices into a nodal solve."""
from touch import *
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import splu
def units(s):
 return float(s[:-1])*{'n':1e-9,'p':1e-12,'u':1e-6}[s[-1]] if s[-1] in 'npu' else float(s)
class Board:
 def __init__(self,path,wave=False,extra_pairs=0):
  # The exported netlist structure is checked and restricted. No execution of SPICE control code.
  self.wave=wave
  text=Path(path).read_text()
  self.dm='Vd0 'in text
  rows=[s.split()for s in text.split('.ends cm_choke_2m2')[1].split('.control')[0].splitlines()if s.strip() and not s.startswith('*')]
  self.ckt=rows
  self.k=float(next(r[3] for r in rows if r[0]=='RskinL12'))/1000
  assert sum(r[0].startswith('RskinL') for r in rows)==13
  self.schedule=[]
  for line in text.split('.control')[1].splitlines():
   if line.startswith('alter RskinL12 '):loss=float(line.split()[-1])
   if line.startswith('ac lin '):self.schedule.append((float(line.split()[-1][:-1])*1000,loss))
  self.i={'0':-1}
  def node(k):
   k=k.lower()
   if k.startswith('drive'):return -1
   if k not in self.i:self.i[k]=len(self.i)-1
   return self.i[k]
  self.node=node
  terms=[];X=[]
  def add(x,y,t,v,idx=0):
   if min(x,y)>=0:terms.append((x,y,t,v,idx))
  def stamp(a,b,c,d,t,g):
   for i,s in [(a,1),(b,-1)]:
    for j,h in [(c,1),(d,-1)]:add(i,j,t,g*s*h)
  induct={r[0]:[node(r[1]),node(r[2]),units(r[3])]for r in rows if r[0][0]=='L'}
  paired=set()
  for r in rows:
   if r[0][0]=='K':
    l1,l2=r[1:3]
    assert not paired.intersection([l1,l2])
    paired.update([l1,l2])
    a,b,L=induct[l1];c,d,M=induct[l2]
    N=float(r[3])*np.sqrt(L*M);det=L*M-N*N
    stamp(a,b,a,b,'l',M/det);stamp(c,d,c,d,'l',L/det)
    stamp(a,b,c,d,'l',-N/det);stamp(c,d,a,b,'l',-N/det)
  for r in rows:
   label=r[0];key=label[0]
   if key=='X':
    assert r[-1]=='cm_choke_2m2'
    assert r[1:-1]==[f'p{label[1:].lower()}_{k}' for k in [1,4,2,3]]
    X.append(list(map(node,r[1:-1])));continue
   if key in 'IKV' or label in paired:continue
   assert key in 'RCL' and len(r)==4,r
   a,b=node(r[1]),node(r[2]);v=units(r[3])
   if key=='C':stamp(a,b,a,b,'c',v)
   elif key=='L':stamp(a,b,a,b,'l',1/v)
   elif label.lower().startswith('rskin'):stamp(a,b,a,b,'s',1000*self.k/v)
   else:stamp(a,b,a,b,'r',1/v)
  assert len(X)==8 and len(paired)==28+2*extra_pairs
  self.chokes=X
  self.rev_node={v:k for k,v in self.i.items()}
  self.recv=node('receiver')
  self.port=None if self.dm else node('port')
  self.ae=self.i.get('aecm')
  if self.dm:
   assert all(('e'+str(i)) in self.i for i in range(8))
   pick=[node(y+str(x))for y in 'ea'for x in range(8)]
  self.base=len(self.i)-1
  for j in range(self.base):add(j,j,'r',1e-12)
  for i,pads in enumerate(X):
   for j,a in enumerate(pads):
    # Wave version uses u = incident voltage. 2u-V=50I, V=(1+S)u.
    if wave:
     u=self.base+4*i+j
     add(a,a,'r',-1/50);add(a,u,'r',2/50);add(u,a,'r',-1);add(u,u,'r',1)
    for k,b in enumerate(pads):
     if wave:add(u,self.base+4*i+k,'x',1,4*j+k)
     else:add(a,b,'x',1,4*j+k)
  self.n=n=self.base+32*wave
  z,t=np.unique([b*n+a for a,b,*_ in terms],return_inverse=True)
  self.inds=(z%n).astype('i')
  self.ptr=np.r_[0,np.cumsum(np.bincount(z//n,minlength=n))].astype('i')
  def vec(tag):return np.bincount(t,weights=[v if c==tag else 0 for a,b,c,v,ix in terms],minlength=len(z))
  self.r,self.l,self.c,self.s=map(vec,'rlcs')
  tx=[(t[i],ix) for i,(a,b,c,v,ix)in enumerate(terms)if c=='x']
  self.tz,self.ix=np.array(tx).T
  assert len(set(self.tz))==128
  if self.dm:
   # Four balanced sources, plus four common excitations for a mixed mode check.
   rhs=np.zeros((n,8),complex)
   for j in range(8):
    rhs[pick[j],j//2]=(.5 if j%2==0 else -.5)/50
    rhs[pick[j],4+j//2]=.5/50
   self.pick=np.array([self.recv]+pick)
  else:
   rhs=np.zeros((n,1+(self.ae is not None)),complex);rhs[self.port,0]=1.
   self.pick=[self.recv,self.port]
   if self.ae is not None:
    rhs[self.ae,1]=1; self.pick.append(self.ae)
  self.rhs=rhs
 def run(self,f,S,step_loss=False):
  if not self.wave:S=sy(S)
  a=np.array(self.schedule)
  skin=self.k*np.sqrt(np.maximum(f,1e6))
  if step_loss:skin=a[np.searchsorted(a[:,0],f),1]
  ans=np.zeros((len(f),len(self.pick),self.rhs.shape[1]),complex)
  for k,(w,y,r) in enumerate(zip(2j*np.pi*f,S,skin)):
   vals=self.r+self.c*w+self.l/w+self.s/r
   vals[self.tz]+=y.ravel()[self.ix]
   m=csc_matrix((vals,self.inds,self.ptr),shape=(self.n,self.n))
   ans[k]=splu(m).solve(self.rhs)[self.pick,:]
  assert np.isfinite(ans).all()
  return ans
def cm(ans):
 z=ans[:,1,0];gain=ans[:,0,0]/z
 return z,gain
def dm(ans):
 a=ans[:,1:9,:4];b=ans[:,9:17,:4]
 near=2*(a[:,::2]-a[:,1::2])-np.eye(4)
 far=2*(b[:,::2]-b[:,1::2])
 return np.diagonal(far,axis1=1,axis2=2),np.diagonal(near,axis1=1,axis2=2),2*ans[:,0,:4]
