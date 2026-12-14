"""Keep competing settings and identify the design actually verified.
No simulated score is a compliance result. Use the unreduced circuit in suite.py."""
from choose import *
from suite import save
def rank(path):
 data=np.load(path);r=data['rows'];x=r[:,6:].reshape(-1,2,15)
 zlo=x[:,:,0].min(1);zhi=x[:,:,1].max(1)
 phase=x[:,:,2].max(1)
 lo=np.minimum(zlo-130,170-zhi)
 hi=np.minimum(x[:,:,5]-105,210-x[:,:,6]).min(1)
 hlo=np.minimum(x[:,:,3]+10.5,-8.5-x[:,:,4]).min(1)
 hhi=np.minimum(x[:,:,7]+11.5,-7.5-x[:,:,8]).min(1)
 valid=(lo>=0)&(hi>=0)&(hlo>=0)&(hhi>=0)&(phase<=20)
 # Compare the voltage and load windows on both data modes. Keep 80 MHz phase separate.
 # Penalize components added across each of four compensation coils only as a tie breaker.
 score=(1.2*np.maximum(0,9-lo)**2+np.maximum(0,10-hi)**2+.6*np.maximum(0,phase-17)**2
       +40*np.maximum(0,.25-hhi)**2+16*np.maximum(0,.2-hlo)**2
       +.018*np.maximum(0,x[:,1,6]-178)**2+.05*x[:,0,9]+.04*x[:,1,9]
       +.5*(r[:,1]!=r[:,2])+.2*(r[:,3]>0))
 assert valid.any()
 ids=np.flatnonzero(valid)
 def entry(i,label):
  out=dict(case=label,L_nH=r[i,0],Ra_ohm=r[i,1],Rb_ohm=r[i,2],parallel_R_ohm_or_0=r[i,3],damping_ohm=r[i,4],each_pF=r[i,5],primary_margin=lo[i],ext_margin=hi[i],primary_loss_margin=hlo[i],ext_loss_margin=hhi[i],score=score[i])
  for j,mode in enumerate(['D4','D2']):
   for a,b in zip(['low','high','maxphase','Hmin','Hmax','ext_min','ext_max','ext_Hmin','ext_Hmax','ext_phase','add5min','add5max','swing','H80','Z80'],x[i,j]):out[mode+'_'+a]=b
  return out
 rows=[]
 if not r[0,3]:
  final=np.flatnonzero((r[:,:6]==[560,392,392,0,1500,1]).all(1))
  assert len(final)==1
  rows.append(entry(final[0],'populated'))
  for l,c,rg in [(470,1,1500),(560,1,1300),(560,1,1800),(620,2.2,1500),(680,3.3,1800),(820,4.7,5600),(1200,18,1000)]:
   hit=np.flatnonzero((r[:,:6]==[l,392,392,0,rg,c]).all(1))
   if len(hit):rows.append(entry(hit[0],'alternative'))
 for i in ids[np.argsort(score[ids])[:8]]:rows.append(entry(i,'weighted'))
 for label,y in [('phase_80',x[:,0,9]),('low_loss',-hhi),('wide_Z',-hi),('low_peak',x[:,1,6])]:
  sub=ids[lo[ids]>=7]
  rows.append(entry(sub[np.argmin(y[sub])],label))
 return dict(parallel=bool(r[0,3]),evaluated=int(data['n']),prescreened=len(r),within_comparison=int(sum(valid))),rows
if __name__=='__main__':
 counts=[];rows=[]
 for j in range(2):
  meta,vals=rank(OUT/f'search_{sys.argv[1]}{j}.npz')
  print(meta)
  counts.append(meta);rows.extend(vals)
 save('search.csv',counts);save('shortlist.csv',rows)
