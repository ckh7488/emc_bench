"""Replicate selected tolerance endpoints on fine frequency grids, including original S4P frequencies."""
from stress import *
def replay(path):
 f0,s0,sha=load_file(path);assert sha==EXPECTED
 coarse=list(csv.DictReader((out/'stress.csv').open()))
 assert len(coarse)==4*5*64
 f=grid(f0,True); f=f[(f<=30e6)|(f==80e6)|((f<=80e6)&(f%1e6==0))]
 s=interp(f0,s0,f)
 rows=[]
 for k in modes:
  subset=[x for x in coarse if x['mode']==k]
  def edge(pool,op,key):return op(pool,key=lambda x:float(x[key]))
  witness=[edge(subset,min,'plate10_min'),edge(subset,max,'plate10_max'),edge(subset,min,'Z_min'),edge(subset,max,'Z_max')]
  # At low f there are raw samples between 150 and 250 kHz. Include at least one
  # lower endpoint at nominal RJ and the upper endpoint at the alternate connector.
  witness+=[edge([x for x in subset if x['setup']=='RJ'],min,'Z_min'),edge([x for x in subset if x['setup']=='TB'],max,'Z_max')]
  for tag,trial in sorted(set((w['setup'],w['trial'])for w in witness)):
   r=test(k,f,s,tag,dict(presets(k))[tag],trial,dict(trials())[trial]);rows.append(r)
   print(k,tag,trial,len(f),r['plate10_min'],r['plate10_max'],flush=True)
 save('retest.csv',rows)
if __name__=='__main__':replay(sys.argv[1])
