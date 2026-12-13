"""M3/M4 paired CM screening, fixed parts. From sim/isn_m4, python3 stress.py.
Cases are deterministic stresses. Counts are not yield estimates.
"""
from pathlib import Path
import numpy as np, csv, json
from scipy.stats import qmc
from evalnet import choke,calc,limits
OUT=Path('results');OUT.mkdir(exist_ok=True)
def draws(N=4096):
 ranges=dict(bus=(3,9),mid=(.18,.55),post=(1,3),stray=(18,52),mc=(.8,1.2),phi=(-10,10),rl=(49,51),L5=(.98,1.02),L6=(.98,1.02),L11=(.98,1.02),R1=(.999,1.001),R2=(.999,1.001),Rsh=(.99,1.01),cc=(.95,1.05),dcr=(.2,.80),ae=(10,65),c12=(.98,1.02),c13=(.98,1.02),straysh=(28,65),dcr6=(.06,.13),cp=(.12,.28))
 random=qmc.Sobol(len(ranges),seed=122024,scramble=True).random(N)
 X={k:a+u*(b-a)for (k,(a,b)),u in zip(ranges.items(),random.T)}
 (OUT/'ranges.json').write_text(json.dumps(ranges,indent=1)+'\n')
 return X
bands=[(6,13),(3,20),(3,25),(3,30)]
def evaluate(rev,m,f,x,R2=324,C=94,L=3900):
 if rev=='M3' or m==0:
  pars=[390*x['L5'],47*x['L6'],270*x['L11'],402*x['R1'],402*x['R2'],100*x['Rsh']]
  args={k:x[k] for k in ('bus','mid','mc','phi','rl','cc','dcr','ae','dcr6','cp')}
  args['stray']=x['stray' if m else 'straysh']
  args['post']=x['post']+(82*x['c12'] if m else 39*x['c13'])
  return 1/calc(m,f,0,pars,**args,nd=True)
 p=2j*np.pi*f*1e-6;n=p*1000
 # Paired 47 pF 1% C0G parts, same normalized draw as M3. Both shift together.
 # Symmetric CM equivalent. Upper stress deliberately shifts all four 1.8 uH windings together.
 # Nominal collector-to-receiver portion about 80 nH from the pad tree including SW5.
 frac=x.get('fraction',.5);out=x.get('lout',80)
 zload=x['rl']+.07+n*(6+out)
 zc=1/(p*C*(1+(x['c12']-1)*.5))+.03+n*x.get('lg',6)
 zmain=1/(1/zload+1/zc+x['post']*p)+n*x['stray']
 zb=1/(1/zmain+p*x['bus']*(1-frac))
 # Coilcraft 1008CS SPICE table. Below 1 MHz, retain the 1 MHz skin term as a bound.
 root=np.sqrt(np.maximum(f,1)*1e6)*x.get('skin',1)
 def winding(l,cp,rp,rd,K,mul):
  return rd+1/(1/(K*root+n*l*mul)+1/(rp+1/(p*cp*x.get('parC',1))))

 yL=4/winding(1825,.278,85,2.60,.00204,x['L5'])
 if m==2:
  aux={3300:(3300,.285,134,3.4,.00327),3900:(3900,.401,121,3.6,.00423)}[L]
  yL+=1/winding(*aux,x['L6'])
 zt=1/(1/(1/yL+zb)+p*x['bus']*frac)
 if m==4:
  zt=1/(1/(zt+(R2*x['R2']+.07)/8)+8*p*x['mid'])
 else:zt+=.07/4
 zt+=(402*x['R1']+1/(p*1e5*x['cc'])+.03+n*1.3)/(2*m)
 return 1/zt+1/(2*choke(f,x['mc'],x['phi'])/m+x['ae'])
def extra(N):
 # Deliberate model-risk challenge, including correlated loss and upper self-C. No fitting.
 bounds=dict(fraction=(.35,.65),lout=(60,100),lg=(3,10),skin=(.65,1.35),parC=(.7,1.3))
 a=qmc.Sobol(len(bounds),scramble=True,seed=4372).random(N)
 (OUT/'expanded.json').write_text(json.dumps(bounds,indent=1)+'\n')
 return {k:l+v*(u-l) for (k,(l,u)),v in zip(bounds.items(),a.T)}
def score(rev,m,f,X,**options):
 allcases=[];N=len(X['mc'])
 for start in range(0,N,48):
  x={k:a[start:start+48]for k,a in X.items()}
  y=evaluate(rev,m,f,x,**options)
  allcases.append([limits(y,f,a,b)for a,b in bands])
 return np.concatenate(allcases,axis=-1)
def screen():
 N=4096;X=draws(N);ex=extra(N)
 F=np.arange(15,3001)[:,None]/100
 report={};rows=[]
 for rev,m in [('M3',4),('M4',4),('M3',2),('M4',2),('M3',0),('M4',0),('wide',4),('wide',2)]:
  name=rev+'_'+(str(m)+'P'if m else 'SH')
  arr=score(rev,m,F,X if rev!='wide' else dict(**X,**ex))
  for bounds,(lo,hi) in zip(bands,arr):
   margin=np.minimum(lo-130,170-hi);i=margin.argmin();key=name+'_%d_%d'%bounds
   report[key]=dict(cases=N,bad=int((margin<0).sum()),low=int((lo<130).sum()),high=int((hi>170).sum()),min_ohm=float(lo.min()),max_ohm=float(hi.max()),p1_margin=float(np.percentile(margin,1)),worst_index=int(i))
   rows.append([key,report[key]['bad'],float(lo.min()),float(hi.max())])
  print(name,*[r[1] for r in rows[-4:]],'3-25 pF',rows[-2][2:],flush=True)
  (OUT/'stress.json').write_text(json.dumps(report,indent=1)+'\n')
 assert [report['M3_4P_3_'+str(k)]['bad']for k in (20,25,30)]==[67,102,1792]
 assert [report['M3_2P_3_'+str(k)]['bad'] for k in (20,25,30)]==[0,0,55]
 with (OUT/'stress.csv').open('w')as f:
  a=csv.writer(f);a.writerow(('model_mode_pF','outside_of_4096','min_ohm','max_ohm'));a.writerows(rows)
if __name__=='__main__':screen()
