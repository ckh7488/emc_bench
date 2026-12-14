"""Check a single C12 replacement over both modes, both loads and both vendor models.
The trial number is shared across scenarios. This is a finite screen at 5 mm, not an adjustment rule.
"""
from corners import *
def fit(job):
 k,lf,src=job
 b=build(k,'RJ_1pF',lf)
 assert 'CC12 c_C12 0 2.2p' in [' '.join(line)for line in b.ckt]
 u=np.zeros((b.n,1));u[b.i['c_c12']]=1
 b.rhs=np.c_[b.rhs,u];b.pick.append(b.i['c_c12'])
 sols=solve_many(b,f,sources[src],list(opts.values()))
 out=[]
 for (case,kw),a in zip(opts.items(),sols):
  initial=2.2*pert(kw).get('C12',1.)
  for cap in (0,3.3,4.7,5.6,6.2,6.8,8.2,10,12):
   dt=.25 if cap<10 else .01*cap
   for c in ((cap-dt,cap,cap+dt)if cap else (initial,)):
    d=2j*np.pi*f*(c-initial)*1e-12
    res=a[:,:3,:2]-(d/(1+a[:,3,2]*d))[:,None,None]*a[:,:3,2:]*a[:,3:,0:2]
    if case in ('bank08','lot09','nominal') and c in (8.2,12):
     idx=[0,22,-1]
     args=dict(kw);args['alter']=dict(args.get('alter',{}),C12=1.)
     exact=build(k,'RJ_1pF',lf,trim={'C12':c},**args).run(f[idx],sources[src][idx])
     assert abs(exact-res[idx]).max()<1e-4
    for load,(z,h)in responses(res,f,k):
     if load=='RC' and lf=='open':continue
     mn,mx,s10,s5=geometry(k)
     y=1/z
     lo,hi=limits(y,f,mn,mx+s5)
     phi=max(abs(np.angle(y+2j*np.pi*f*e*1e-12,deg=True)).max()for e in [mn,mx+s5])
     loss=-db(h)
     out.append((case,cap,lo,hi,phi,loss.min(),loss.max()))
 print(job,'complete',flush=True)
 return out

def main(src):
 global opts,sources,f
 init(src)
 opts={'nominal':{},**dict(trials())}
 f=np.unique(np.r_[150000:501000:10000,600000:30000001:100000])
 sources=loadsets(f)
 jobs=list(itertools.product(('D2','D4'),('open','linked'),sources))
 groups={}
 with Pool(4)as p:
  for block in p.imap(fit,jobs):
   for test,c,*val in block:groups.setdefault((test,c),[]).append(val)
 rows=[]
 for (trial,c),g in groups.items():
  assert len(g)==(12 if not c else 36)
  lo,_,_,a,_=np.min(g,0);_,hi,phi,_,b=np.max(g,0)
  rows.append(dict(trial=trial,C12_pF=c or 'factory',Zmin=lo,Zmax=hi,phase_abs=phi,loss_min=a,loss_max=b,
   inside=int(lo>=130 and hi<=170 and phi<=20 and a>=8.5 and b<=10.5)))
 save('one_part.csv',rows)
 def subset(x):return {r['trial']for r in rows if r['inside']and r['C12_pF']in x}
 for caps in [('factory',),(4.7,),(6.2,),(8.2,),(12,),("factory",3.3,4.7,5.6,6.2,6.8,8.2,10,12)]:print(caps,len(subset(caps)),flush=True)
 print('Unresolved',set(opts)-subset([r['C12_pF']for r in rows]))
if __name__=='__main__':main(sys.argv[1])
