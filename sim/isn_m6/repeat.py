"""Replay the endpoints of both bands on the full board with 10 kHz stepping."""
from suite import *
def replay():
 rows=[]
 for k in keys:
  params=dict(trials(k))
  pool=[r for r in csv.DictReader(open('results/tolerance.csv')) if r['mode']==k]
  for grp in ('base','lf'):
   group=[r for r in pool if (r['family']=='lf')==(grp=='lf')]
   if grp=='lf' and k[0]=='S':continue
   assert len(group)==(64 if grp=='base' else 32)
   cache={}
   for field,fn in [('fab_min',min),('fab_max',max),('ext_fab_min',min),('ext_fab_max',max)]:
    r=fn(group,key=lambda v:float(v[field]))
    key=r['trial']
    if key not in cache:
     cache[key]=sweep(k,'end_'+key,grid='fin',step=10,tight=True,**params[key])[0]
    a=dict(cache[key])
    a.update(trial=key,group=grp,field=field,coarse=float(r[field]),change=a[field]-float(r[field]))
    rows.append(a)
  save('replay.csv',rows)
if __name__=='__main__':replay()
