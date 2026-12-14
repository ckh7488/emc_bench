"""Rebuild limiting cases without matrix updates. Exercise the two accessible tuning sites."""
from testbench import *

def check(job):
 k,t,l,model,name=job
 b=build(k,t,l,**opts[name])
 return list(lowpt(k,t,l,model,f,b.run(f,ss[model]),dict(trial=name)))

def rework(job):
 k,t,l,c,r=job
 b=build(k,t,l,trim=dict(C12=c,R62=r))
 rows=[]
 for model,s in sets.items():
  a=b.run(ft,s)
  for entry in lowpt(k,t,l,model,ft,a,dict(C12_pF=c,R62_ohm=r)):
   rows.append(entry)
 return rows

def sweep(src,workers):
 global opts,f,ss,sets,ft
 init(src)
 opts={'nominal':{},**dict(trials())}
 with open('out/bounds.csv') as g:rs=list(csv.DictReader(g))
 jobs=set()
 for r in rs:
  if r['condition'] not in ('all','25','RC_linked'):continue
  for key,at in r.items():
   if not key.endswith('_at'):continue
   t,l,d,trial=at.split('/')
   jobs.add((r['mode'],t,l,r['model'],trial))
 import testbench as bench
 f=np.unique(np.r_[grid(bench.source[0],True),150000:501000:1000])
 f=f[f<=80e6]
 ss=loadsets(f)
 ft=np.unique(np.r_[150000:501000:5000,550000:80000001:50000])
 sets=loadsets(ft)
 tune=[(k,t,l,c,r)for k in ['D2','D4']for t,l in [('RJ','open'),('RJ_1pF','linked')]
       for c,r in [(1,6.8),(2.2,6.8),(3.3,6.8),(4.7,6.8),(2.2,4.7),(2.2,8.2),(2.2,10),(2.2,12)]]
 tune+=[(k,'RJ',l,2.2,6.8)for k in ('D2','D4')for l in ('oneA','oneB','linked','omit')]
 print('retained',len(jobs),'cases,',len(f),'points. Rear parts and links',len(tune),'cases',flush=True)
 with Pool(workers)as p:
  for n,fun,cases in [('retest',check,sorted(jobs)),('rework',rework,tune)]:
   outrows=[]
   for i,items in enumerate(p.imap(fun,cases)):
    outrows+=items
    if i%10==0:print(n,i,flush=True)
   save(n+'.csv',outrows)
if __name__=='__main__':sweep(sys.argv[1],int(os.environ.get('ISN_PROCESSES',5)))
