"""Does a simple rear rework fix a failing 5 mm plate experiment?
Evaluate both data settings using the same part change, contact loading and lot.
Swapped parts use nominal values. No yield claim.
"""
from corners import *
def execute(job):
 k,lot=job
 initial=opts[lot]
 trials=[]
 for change in changes:
  alter={**initial.get('alter',{}),**{name:v/nom[name]for name,v in change.items()}}
  trials.append({**initial,'alter':alter})
 b=build(k,'RJ_1pF','linked')
 rows=[]
 for src,s in ss.items():
  ans=solve_many(b,f,s,trials)
  for changed,v,a in zip(changes,trials,ans):
   data=next(t for t in lowpt(k,'RJ_1pF','linked',src,f,a,dict(trial=lot))if t['load']=='RC')
   score=max(130-data['plate5_min'],data['plate5_max']-170,data['plate5_phase']-20,8.5-data['loss_lo'],data['loss_hi']-10.5)
   rows.append(dict(**data,swaps=len(changed),choice='+'.join(str(name)+'='+str(val)for name,val in changed.items())or 'factory',inside5mm=int(score<=0)))
 return rows
def main(file):
 global changes,opts,ss,f,nom
 init(file)
 nom=dict(C12=2.2,C14=22,R62=6.8)
 changes=[{}]
 import itertools
 for c,d,r in itertools.product([None,1,3.3,4.7,6.8,8.2,10,12,15,18,22],[None,18,20,24],[None,3.3,4.7,5.6,8.2,10,12,15]):
  t={key:val for key,val in zip(nom,(c,d,r))if val is not None}
  if 1<=len(t)<=2:changes.append(t)
 opts={'nominal':{},**dict(trials())}
 f=np.unique(np.r_[150000:501000:10000,600000:30000001:100000,30250000:80000001:250000])
 ss=loadsets(f)
 with Pool(2)as pool:rows=sum(pool.map(execute,[(k,c)for k in ('D4','D2')for c in ('nominal','bank08','lot09','bank14')]),[])
 save('recovery.csv',rows)
 for case in ('nominal','bank08','lot09','bank14'):
  g=[r for r in rows if r['trial']==case]
  cand={r['choice'] for r in g if r['inside5mm']}-{r['choice']for r in g if not r['inside5mm']}
  print(case,len(cand),sorted(cand,key=lambda c:(c.count('+'),c))[:12],flush=True)
if __name__=='__main__':main(sys.argv[1])
