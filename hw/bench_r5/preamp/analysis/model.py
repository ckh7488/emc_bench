"""50-ohm reciprocal passive networks A and B on either side of U8. No model for enclosure coupling."""
from network import *
data=np.genfromtxt(R/'chip_7pt.csv',delimiter=',',names=True).reshape((9,7))
assert np.all(data['MHz']==f) and np.allclose(np.stack([data[0][k] for k in ('MHz','G','ISO','RI','RO','NF','OP1')],1),chip)
assert set(zip(data['T'][:,0],data['I'][:,0]))==set(itertools.product([-45,25,85],[64,80,96]))
def dc(i):
 assert 64<=i<=80
 c=data[1].copy()
 for k in ('G','ISO','RI','RO','NF','OP1','I'):c[k]+=(data[0][k]-data[1][k])*(i-64)/16
 c['K']=np.nan;c['D']=np.nan
 return c
def mags(c):
 return lin(-c['RI']),lin(-c['RO']),lin(c['G']-c['ISO'])
def bounds(A,B,c=data[0]):
 a,b,p=mags(c)
 def rl(x,y,u,v):
  r=u+p*abs(y[0])/(1-v*abs(y[0]))
  den=1-abs(x[2])*r
  assert np.all(den>0)
  return -db(abs(x[0])+abs(x[1])**2*r/den)
 return rl(A,B,a,b),rl(B[::-1],A[::-1],b,a)
def metrics(A,B,c):
 a,b,p=mags(c)
 x=abs(A[2])*a;y=abs(B[0])*b;h=abs(A[2]*B[0])*p
 lo=(1-x)*(1-y)-h;hi=(1+x)*(1+y)+h
 assert np.all(lo>0)
 G=c['G']+db(A[1]*B[1])
 NF=-db(A[1])+10*np.log10(10**(c['NF']/10)+(1/abs(B[1])**2-1)/10**(c['G']/10))
 return (G,G-db(hi),G-db(lo),*bounds(A,B,c),c['ISO']-db(A[1]*B[1])+db(lo),NF,c['OP1']+db(B[1]))
def disk(M,r):
 # Maximum reflection at port 2 looking into reciprocal M with |Gamma_1| <= r.
 u,v,w=M
 den=1-abs(u)**2*r*r
 assert np.all(den>0)
 return abs(w+v*v*np.conj(u)*r*r/den)+abs(v)**2*r/den
def budget(A,B,c,rs,rl):
 # Extra output wave returned to input at J2/J3: a1=Gs*b1 + eps*b2, a2=Gl*b2.
 # Lower bound on full determinant without eps, normalized by |A21 S21 B21|.
 a,b,p=mags(c)
 x=disk(A,rs);y=disk(B[::-1],rl)
 assert np.all(x<=1+1e-9) and np.all(y<=1+1e-9)
 margin=(1-a*x)*(1-b*y)-p*x*y
 safe=(1-abs(A[0])*rs)*(1-abs(B[2])*rl)*margin/(abs(A[1]*B[1])*lin(c['G']))
 assert np.all(margin>0)
 return x,y,margin,-db(safe)
