"""Try R62 alone or with C12 on the same 5 mm cases where C12 alone was insufficient."""
import one_part as step
from corners import *
def main(src):
 init(src)
 with open('out/one_part.csv')as f:base=list(csv.DictReader(f))
 left={r['trial']for r in base}-{r['trial']for r in base if r['inside']=='1'}
 assert left
 step.f=np.unique(np.r_[150000:501000:10000,600000:30000001:100000])
 step.sources=loadsets(step.f)
 step.opts={}
 for name,kw in [('nominal',{}),*trials()]:
  if name not in left:continue
  for r in (8.2,10,12,15,16,18,20,22):
   for sign in (-1,0,1):
    x=dict(kw)
    x['alter']=dict(x.get('alter',{}),R62=r*(1+sign*.01)/6.8)
    step.opts[name,r,sign]=x
 groups={}
 jobs=list(itertools.product(('D2','D4'),('open','linked'),step.sources))
 with Pool(4)as p:
  for block in p.imap(step.fit,jobs):
   for (test,r,sign),c,*v in block:groups.setdefault((test,c,r),[]).append(v)
 rows=[]
 for (trial,c,r),g in groups.items():
  assert len(g)==(36 if not c else 108)
  lo,_,_,a,_=np.min(g,0);_,hi,phi,_,b=np.max(g,0)
  rows.append(dict(trial=trial,C12_pF=c or 'factory',R62_ohm=r,Zmin=lo,Zmax=hi,phase_abs=phi,loss_min=a,loss_max=b,
   inside=int(lo>=130 and hi<=170 and phi<=20 and a>=8.5 and b<=10.5)))
 save('two_parts.csv',rows)
 print('R62 sufficient',len({r['trial']for r in rows if r['C12_pF']=='factory' and r['inside']}))
 print('Unresolved',sorted(left-{r['trial']for r in rows if r['inside']}))
if __name__=='__main__':main(sys.argv[1])
