"""Select a lower and an upper bound per mode from the 64 primary tolerance samples.
Replay these exact components with finer field and frequency grids."""
from suite import *
def replay():
 rows=[]
 for k in keys:
  params=dict(trials(k))
  pool=[r for r in csv.DictReader(open('results/tolerance.csv')) if r['mode']==k and r['family']!='lf']
  assert len(pool)==68
  for field,fn in [('fab_min',min),('fab_max',max)]:
   r=fn(pool,key=lambda v:float(v[field]))
   key=r['trial'];a,_=sweep(k,'end_'+field+'_'+key,grid='fin',step=10,tight=True,**params[key])
   a.update(trial=key,medium=float(r[field]),change=a[field]-float(r[field]))
   rows.append(a)
 save('replay.csv',rows)
if __name__=='__main__':replay()
