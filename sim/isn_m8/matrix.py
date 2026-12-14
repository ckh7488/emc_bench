"""Full circuit screens. No reduced-order search models are used for reporting."""
from stress import *
import os
from multiprocessing import Pool
def solve(task):
 k,tag,case,dense=task
 kw=dict(presets(k))[tag]
 if case!='nominal':kw.update(cases[case])
 f,s=sets[dense]
 z,h=cm(fixture(k,**kw).run(f,s))
 return dict(mode=k,setup=tag,trial=case,**metrics(k,f,z,h))
def bound(r):
 d={}
 for item in ['Z_min','Z_max','phase_abs_max','loss_lo','loss_hi','phase30','plate10_min','plate10_max','plate10_phase','plate5_min','plate5_max','plate5_phase','pcb_min','pcb_max','pcb_phase']:
  fn=min if item.endswith(('_min','_lo','30')) else max
  e=fn(r,key=lambda a:a[item])
  d[item]=float(e[item]);d[item+'_at']=e['setup']+'/'+e['trial']
 return d
def perform(file,workers=4,second=False):
 global sets,cases
 cases=dict(trials())
 if second:
  f0,s0=np.load('work/lt.npz').values();order=[0,1,3,2];s0=s0[:,order][:,:,order];prefix='alt_'
 else:
  f0,s0,sha=load_file(file);assert sha==EXPECTED;prefix=''
 fine=grid(f0,True)
 coarse=np.unique(np.r_[f0[(f0>150000)&(f0<175000)],150000,200000,250000,500000:30000001:500000,35000000:80000001:5000000])
 sets=[(f,interp(f0,s0,f))for f in [coarse,fine[fine<=80e6]]]
 pop=list(modes) if not second else ['D4','D2']
 (out/(prefix+'inputs.json')).write_text(json.dumps(dict(trials=cases,fixtures={k:dict(presets(k))for k in pop}),indent=1)+'\n')
 base=[(k,t,c,0)for k in pop for t,_ in presets(k) for c in ['nominal',*cases]]
 with Pool(workers) as pool:
  rows=[]
  for i,r in enumerate(pool.imap(solve,base,chunksize=6)):
   rows.append(r)
   if i%300==0:print(i,len(base),r['mode'],r['setup'],flush=True)
  save(prefix+'stress.csv',rows)
  repeat=set()
  for k in pop:
   for tags in [('RJ','RJ_high','RJ_low','TB'),('RJ_1pF',)]:
    group=[a for a in rows if a['mode']==k and a['setup'] in tags]
    for par,val in bound(group).items():
     if par.endswith('_at'):repeat.add((k,*val.split('/'),1))
  print('retest',len(repeat),flush=True)
  dense=list(pool.imap(solve,sorted(repeat)))
  save(prefix+'retest.csv',dense)
 rows+=dense
 table=[]
 for k in pop:
  for tag in ['all','usual']+[t for t,_ in presets(k)]:
   group=[a for a in rows if a['mode']==k and (a['setup']==tag or tag=='all' or (tag=='usual' and a['setup']!='RJ_1pF'))]
   b=dict(mode=k,name=tag,**bound(group));table.append(b)
   if tag in ('all','usual'):print(k,tag,*(round(b[n],4)for n in ('plate10_min','plate10_max','phase_abs_max','plate10_phase','loss_lo','loss_hi')),flush=True)
 save(prefix+'bounds.csv',table)
if __name__=='__main__':perform(sys.argv[1],int(os.getenv('ISN_PROCESSES','4')),len(sys.argv)>2)
