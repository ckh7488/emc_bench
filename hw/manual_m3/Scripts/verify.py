"""Recheck all scenarios at the full 10 kHz spacing. Never change any part across frequencies or 2P/4P modes."""
from robust import *
import time
def check():
 N=4096;X=draws(N);order=np.arange(N)
 f=np.arange(15,3001)[:,None]/100
 data=np.genfromtxt(O/'samples.csv',names=True,delimiter=',')
 out={};metrics={}
 def go(m,rev='M3',trim=False):
  name=rev+'_'+('SH'if m==0 else str(m))+('_trim25' if trim else '')
  res=[]
  for q in np.array_split(order,128):
   x={k:v[q] for k,v in X.items()}
   l=data['candidateL6_25'][q] if trim else 47
   c=data['candidateC12_25'][q] if trim else 82
   res.append(evaluate(m,rev,x,f,c,l))
  res=np.concatenate(res,axis=-1)
  out[name]=report(name,res,N)
  for j,h in enumerate([20,25,30]):
   metrics[name+'_'+str(h)]=np.minimum(res[j,0]-130,170-res[j,1])
 for rev in ['M3','M2']:
  for m in [2,4,0]:go(m,rev)
  if rev=='M3':
   for m in [2,4]:go(m,rev,True)
   for h in ['20','25','30']:
    both=np.minimum(metrics['M3_2_trim25_'+h],metrics['M3_4_trim25_'+h])
    out['joint_trim25_'+h]=dict(samples=N,failed=int(sum(both<0)),min_margin=float(both.min()))
    print('2P and 4P, same C12 and L6, fit for 25 then tested through',h,'pF',out['joint_trim25_'+h],flush=True)
  (O/'full.json').write_text(json.dumps(out,indent=2))
 metrics.update(c12=data['candidateC12_25'],l6=data['candidateL6_25'])
 np.savetxt(O/'full.csv',np.stack(list(metrics.values()),axis=1),delimiter=',',comments='',header=','.join(metrics),fmt='%.9g')
if __name__=='__main__':check()
