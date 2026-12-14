"""For a dense replay miss, evaluate a small fixed set of alternative 1206 parts.
Keep the original pass/fail table alongside this second check.
"""
import confirm as cf
from corners import *
def main(src):
 init(src)
 base=list(csv.DictReader(open('out/confirmation.csv')))
 remain={r['trial']for r in base}-{r['trial']for r in base if r['inside']=='1' and r['gap_mm']=='5'}
 import testbench as tb1
 cf.f=np.unique(np.r_[150000:501000:1000,525000:30000001:25000,grid(tb1.source[0])])
 cf.f=cf.f[cf.f<=30e6];cf.ss=loadsets(cf.f)
 cases={}
 cf.chosen={}
 for k,v in trials():
  if k not in remain:continue
  for i,candidate in enumerate([('3.9','factory'),('factory','10'),('factory','12'),('3.3','10')]):
   key=k+'_'+str(i)
   cf.chosen[key]=candidate
   cases[key]=v
 cf.table={n:a for n,a in cf.cases(cases) if n[1]=='adjusted'}
 groups={}
 if cf.table:
  with Pool(4)as p:
   for block in p.imap(cf.test,itertools.product(('D2','D4'),('open','linked'),cf.ss)):
    for (idx,_,_),v in block:groups.setdefault(idx,[]).append(v)
 choices={}
 rows=[]
 for key,g in groups.items():
  t=key.split('_')[0]
  cap,r=cf.chosen[key];lo,_,_,a,_=np.min(g,0);_,hi,phi,_,b=np.max(g,0)
  assert len(g)==(36 if 'factory'in (cap,r) else 108)
  row=dict(trial=t,stage='alternative',gap_mm=5,C12_pF=cap,R62_ohm=r,samples=len(cf.f),load_combinations=len(g),
    Zmin=lo,Zmax=hi,phase_abs=phi,loss_min=a,loss_max=b,inside=int(lo>=130 and hi<=170 and phi<=20 and a>=8.5 and b<=10.5))
  rows.append(row)
  if row['inside']:choices.setdefault(t,[]).append(row)
 if rows:save('alternates.csv',rows)
 chosen=[]
 for k in sorted({r['trial']for r in base}):
  for gap in (10,5):
   items=[r for r in base if r['trial']==k and r['gap_mm']==str(gap)and int(r['inside'])]
   if gap==5:items+=choices.get(k,[])
   if items:
    best=max(items,key=lambda r:(int(r['C12_pF']=='factory')+int(r['R62_ohm']=='factory'),cf.margin(r)))
    chosen.append(best)
 save('selected.csv',chosen)
 print(len(chosen),'of 198 trial/spacings covered. Unresolved 5 mm',sorted(remain-set(choices)))
if __name__=='__main__':main(sys.argv[1])
