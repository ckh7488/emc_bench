"""Paired deterministic sensitivity scenarios. Each draw spans a continuous interval of EUT capacitance.
These are design stresses, not distributions of delivered parts."""
import json,csv
from pathlib import Path
from evalnet import *
from scipy.stats import qmc
O=Path('Stress');O.mkdir(exist_ok=True)
def draws(N=4096):
 ranges=dict(bus=(3,9),mid=(.18,.55),post=(1,3),stray=(18,52),mc=(.8,1.2),phi=(-10,10),rl=(49,51),L5=(.98,1.02),L6=(.98,1.02),L11=(.98,1.02),R1=(.999,1.001),R2=(.999,1.001),Rsh=(.99,1.01),cc=(.95,1.05),dcr=(.2,.80),ae=(10,65),c12=(.98,1.02),c13=(.98,1.02),straysh=(28,65),dcr6=(.06,.13),cp=(.12,.28))
 random=qmc.Sobol(len(ranges),seed=122024,scramble=True).random(N)
 X={k:a+u*(b-a)for (k,(a,b)),u in zip(ranges.items(),random.T)}
 (O/'ranges.json').write_text(json.dumps(ranges,indent=1))
 return X
def evaluate(m,rev,X,f,c=82,L=47,cs=39):
 kw={k:X[k]for k in ('bus','mid','post','mc','phi','rl','cc','dcr','ae','dcr6','cp')}
 kw['stray']=X['stray' if m else 'straysh']
 r=[402*X['R1'],402*X['R2'],100*X['Rsh']]
 if rev=='M3':
  p=[390*X['L5'],L*X['L6'],270*X['L11']]+r
  kw['post']=kw['post']+(c*X['c12']if m else cs*X['c13'])
 else:
  p=[120*X['L5'],120*X['L6'],0]+r
 y=1/calc(m,f,0,p,**kw,nd=True)
 return [limits(y,f,lo,hi)for lo,hi in [(3,20),(3,25),(3,30)]]
def report(key,R,N):
 res={}
 for i,(lo,hi) in zip((20,25,30),R):
  margin=np.minimum(170-hi,lo-130)
  res[i]=dict(n=N,bad=int(np.sum(margin<0)),min=float(lo.min()),max=float(hi.max()),p1_margin=float(np.percentile(margin,1)),badlow=int(np.sum(lo<130)),badhigh=int(np.sum(hi>170)),worst=int(margin.argmin()))
 if isinstance(key,str):print(key,'outside 20/25/30',*[v['bad']for v in res.values()],'25pF span',round(res[25]['min'],3),round(res[25]['max'],3),flush=True)
 return res
def main():
 N=4096;X=draws(N);freq=np.unique(np.r_[.15,.27,.5,.75,1.,2.5,np.arange(1,30.001,.25)])
 # Small chunks keep all samples, including the corners close to 130 ohms.
 def batch(m,rev,c=82,L=47,cs=39,ids=np.arange(N)):
  res=[]
  for rows in np.array_split(ids,max(1,len(ids)//256)):
   res.append(evaluate(m,rev,{k:v[rows] for k,v in X.items()},freq[:,None],c,L,cs))
  return np.concatenate(res,axis=-1)
 S={};base={};yout={}
 for rev in ['M2','M3']:
  for m in [2,4,0]:
   key=rev+'_'+(str(m)if m else 'SH')
   R=batch(m,rev)
   base[rev,m]=R;S[key]=report(key,R,N)
   for j,u in enumerate([20,25,30]):
    for k in (0,1):yout[f'{key}_{u}_'+('min','max')[k]]=R[j,k]
 def margin(q):return np.minimum(170-q[1],q[0]-130)
 for upper,idx in [(25,1)]:
  best=np.minimum(margin(base['M3',2][idx]),margin(base['M3',4][idx]))
  bL=np.full(N,47);bC=np.full(N,82)
  initial=int((best<0).sum())
  for C,L in [(75,39),(91,56),(68,33),(100,68),(82,39),(82,56),(68,47),(75,47),(91,47),(100,47),(75,56),(82,68),(68,56),(68,68),(75,68),(91,39),(91,68),(100,56),(68,39),(91,33),(91,27),(100,33),(100,27),(82,33),(82,27),(75,33),(75,27),(62,39),(62,47),(62,56),(62,68),(56,47),(56,56),(56,68),(51,47),(51,56),(51,68)]:
   sub=np.flatnonzero(best<3.)
   if len(sub)==0:break
   R2=batch(2,'M3',C,L,ids=sub)[idx];R4=batch(4,'M3',C,L,ids=sub)[idx]
   now=np.minimum(margin(R2),margin(R4));yes=sub[now>best[sub]]
   bL[yes]=L;bC[yes]=C;best[sub]=np.maximum(best[sub],now)
  S['pair_trim_'+str(upper)]=dict(before=initial,below_3ohm_before=int(np.count_nonzero(np.minimum(margin(base["M3",2][idx]),margin(base["M3",4][idx]))<3.)),below_3ohm_after=int((best<3.).sum()),changed=int(np.sum((bC!=82)|(bL!=47))),after=int((best<0).sum()),N=N)
  print('one common C12/L6 across 2P and 4P',upper,S['pair_trim_'+str(upper)],flush=True)
  yout['bestMargin_'+str(upper)]=best;yout['candidateC12_'+str(upper)]=bC;yout['candidateL6_'+str(upper)]=bL
 (O/'summary.json').write_text(json.dumps(S,indent=1))
 allcols=dict(**X,**yout);np.savetxt(O/'samples.csv',np.stack(list(allcols.values()),axis=1),fmt='%.9g',delimiter=',',comments='',header=','.join(allcols.keys()))
if __name__=='__main__':main()
