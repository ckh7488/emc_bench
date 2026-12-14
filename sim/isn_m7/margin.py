"""Look for sensitivity to a change of model, uncertainty of the fixture, and CMC sample spread.
Non-catalog perturbations are deliberately labelled as diagnostics.
"""
from stress import *
def response(b,f,s4):
 # Local copy for distributed substitution, no edits to nominal model.
 import copy
 x=copy.copy(b);x.wave=True
 ix=x.ix.copy()
 for j,pos in enumerate(x.tz):
  a=x.rev_node[x.inds[pos]]
  pn=int(a[2:a.index('_')])
  ix[j]+=16*[1,2,3,4,7,8,9,10].index(pn)
 x.ix=ix
 return cm(x.run(f,np.stack([sy(t)for t in s4],axis=1)))
def low_frequency(s,f,scale):
 # Increment only an equivalent, ideal magnetic shunt at the CM terminals.
 # A stored S4P is one specimen. This is not a statistical distribution of 4-port data.
 v=np.array([1,1,-1,-1])*.5
 y=sy(s)+np.outer(v,v)*(1/scale-1)/(2j*np.pi*f[:,None,None]*.0022)
 return np.linalg.solve(np.eye(4)+50*y,np.eye(4)-50*y)
def changes(source):
 f0,s0,sha=load_file(source);assert sha==EXPECTED
 f=np.unique(np.r_[f0[(f0>=.15e6)&(f0<=.25e6)],150000,250000:30000001:250000,32000000:80000001:2000000])
 old=estimate(f);raw=interp(f0,s0,f)
 def variants():
  yield 'reference',raw
  yield 'LF_0.6',low_frequency(raw,f,.6)
  yield 'LF_1.4',low_frequency(raw,f,1.4)
  for ratio in (.9,.95,1.05,1.1):
   yield 'frequency_x'+str(ratio),interp(f0,s0,f*ratio)
  for ratio in (.25,.5,.75):
   yield 'weight_raw_'+str(ratio),ratio*raw+(1-ratio)*old
 rows=[]
 for k in ('D4','D2'):
  for setup,kw in list(presets(k))[:2]+[list(presets(k))[-1]]:
   b=Board('net/cm_'+k+'.cir') if not kw else None
   if not b:
    make('margin',mode=int(k[1]),src='D',step=250,**kw);b=Board('work/margin.cir')
   for label,v in variants():
    z,h=cm(b.run(f,v))
    rows.append(dict(mode=k,setup=setup,change=label,**metrics(k,f,z,h)))
   if not kw:
    for label,blocks in [('all',[raw]*8),('EUT_only',[raw]*4+[old]*4),('AE_only',[old]*4+[raw]*4),('alternating_5pct',[interp(f0,s0,f*r) for r in [.95,1.05]*4])]:
     z,h=response(b,f,blocks)
     if label=='all':
      assert np.max(abs(z-cm(b.run(f,raw))[0]))<1e-6
      continue
     rows.append(dict(mode=k,setup=setup,change=label,**metrics(k,f,z,h)))
   print(k,setup,'diagnostic',min(r['plate10_min']for r in rows if r['mode']==k),max(r['plate10_max']for r in rows if r['mode']==k),flush=True)
 save('diagnostic.csv',rows)
if __name__=='__main__':changes(sys.argv[1])
