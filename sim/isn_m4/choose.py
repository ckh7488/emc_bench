"""Discrete pre-screen. Each row uses one fixed BOM throughout. No per-draw selection."""
from stress import *
def choose():
 X=draws();XX={**X,**extra(4096)}
 f=np.unique(np.r_[.15,.27,.5,1,2.5,np.arange(4,24,2),np.arange(24,30.01,.5)])[:,None]
 def stats(m,**kw):
  result=[]
  for D in (X,XX):
   a=score('M4',m,f,D,**kw)
   result+=[int(np.count_nonzero((x<130)|(y>170))) for x,y in a[[0,2,3]]]
  return result
 with (OUT/'candidates.csv').open('w')as out:
  c=csv.writer(out);c.writerow(['R2_ohm','C12_pF','L16_nH']+[m+'_'+group+'_'+str(t) for m in ('4P','2P')for group in ('paired','expanded')for t in (13,25,30)])
  for cap in [94,91,82,100,75]:
   for L in [3900,3300]:
    a=stats(2,C=cap,L=L)
    for r in (316,324,332,340,348,357,365,374,383,392,402):
     c.writerow([r,cap,L,*stats(4,R2=r,C=cap),*a]);out.flush()
if __name__=='__main__':choose()
