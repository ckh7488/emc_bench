"""Exact finite-rank updates of the raw components. Includes all mutual C, both choke stages and the full routing.
Verify the result against freshly stamped circuit solves. Do not infer production yield from these samples.
"""
import testbench as tb
from testbench import *
from board import units,csc_matrix,splu
from functools import lru_cache
from time import time
def pert(x):
 m=dict(x.get('alter',{}))
 def factor(keys,key):
  for j in keys:m[j]=m.get(j,1.)*x.get(key,1.)
 factor([f'R{i}'for i in [*range(1,17),60,61]],'rmult')
 factor(['R57','R58'],'rsh');factor(['R59'],'rterm')
 factor([f'L{i}'for i in [*range(12,16),*range(21,29)]],'lmult')
 factor(['L11'],'lsh')
 factor(['C13'],'csh')
 factor([f'C{i}'for i in range(21,29)],'cmult')
 factor([f'C{i}'for i in [*range(1,9),10,11]],'cblock')
 return {k:v for k,v in m.items()if v!=1.}
def stamps(b,xx):
 # Select the exact internal nodes of each changed element. Pad capacitance, ESR, winding loss remain in circuit.
 elements={r[0]:r for r in b.ckt}
 names=sorted({k for z in xx for k in z})
 edges=[];kept=[]
 for k in names:
  key=k if k.startswith('L') and k!='L11' or k.startswith('C') and (int(k[1:])<=11 or int(k[1:])>=31) else k[0]+k
  if key not in elements:
   assert k in [f'R{r}'for r in range(63,71)]+[f'C{r}'for r in range(31,39)]
   continue
  a,x,y,z=elements[key]
  edges.append((b.i[x.lower()],b.i[y.lower()],units(z)));kept.append(k)
 u=np.zeros((b.n,len(edges)),complex)
 for j,(x,y,t)in enumerate(edges):
  if x>=0:u[x,j]=1
  if y>=0:u[y,j]=-1
 types=np.array([k[0] for k in kept])
 t=np.array([e[2] for e in edges]);mult=np.array([[v.get(k,1.)for k in kept] for v in xx])
 delta=np.where(types=='C',mult-1,1/mult-1)
 return u,types,t,delta
def solve_many(b,f,s,kw):
 xx=[pert(x)for x in kw];u,types,t,d=stamps(b,xx)
 rhs=np.c_[b.rhs,u]
 n=b.rhs.shape[1]
 # A current applied across each chosen part gives the voltages needed for
 # (Y+U d Uᵀ)^-1 B = X - Y^-1 U (I+d UᵀY^-1 U)^-1 d UᵀX.
 out=np.empty((len(kw),len(f),len(b.pick),n),complex)
 bundles={}
 for j,row in enumerate(d):
  ix=tuple(np.nonzero(row)[0]);bundles.setdefault(ix,[]).append(j)
 batches=[(np.asarray(ids),np.asarray(ix),d[np.ix_(ids,ix)])for ix,ids in bundles.items()if len(ix)]
 for i,(fr,ym) in enumerate(zip(f,sy(s))):
  w=2j*np.pi*fr
  y=b.r+b.c*w+b.l/w+b.s/(b.k*np.sqrt(max(fr,1e6)))
  y[b.tz]+=ym.ravel()[b.ix]
  mat=csc_matrix((y,b.inds,b.ptr),shape=(b.n,b.n))
  res=splu(mat).solve(rhs)
  pick=res[b.pick];dc=u.T@res
  out[:,i]=pick[:,:n]
  unit=np.where(types=='L',1/(w*t),np.where(types=='C',w*t,1/t))
  for ids,ix,dx in batches:
   v=(dx*unit[ix])[...,None]
   M=dc[np.ix_(ix,ix+n)]
   x=np.linalg.solve(np.eye(len(ix))+v*M,v*dc[ix,:n])
   out[ids,i]-=pick[:,ix+n]@x
 return out
def run(job):
 k,tag,lf=job
 b=build(k,tag,lf,grid=mesh)
 results=[];audit=[]
 for src,S in ss.items():
  arr=solve_many(b,f,S,list(opts.values()))
  for j,(name,v) in enumerate(opts.items()):
   if name in ('nominal','lot17','mix07','bank04','trim06','skew-1'):
    idx=np.where(np.isin(f,[150000,200000,15e6,30e6,80e6]))[0]
    ref=build(k,tag,lf,grid=mesh,**v).run(f[idx],S[idx])
    err=abs(ref-arr[j,idx]).max()
    audit.append(dict(mode=k,setup=tag,lf=lf,model=src,case=name,points=len(idx),max_error=err))
    assert err<1.e-4,(job,name,err)
   for entry in lowpt(k,tag,lf,src,f,arr[j],dict(trial=name)):
    results.append(entry)
 print('done',job,flush=True)
 return results,audit
def relevant(row):
 # The optional links are intended for the RC example at the remote end.
 return row['load']!='RC' or row['lf']=='linked'
def limit(rows):
 result={}
 for name,fn in [('Z_min',min),('Z_max',max),('phase_abs_max',max),('plate10_min',min),('plate10_max',max),('plate10_phase',max),('loss_lo',min),('loss_hi',max),('plate5_phase',max)]:
  r=fn(rows,key=lambda x:float(x[name]));result[name]=r[name];result[name+'_at']='/'.join(r[k]for k in ('setup','lf','load','trial'))
 return result
def matrix(file,which,workers,short=False):
 global opts,ss,f,mesh
 init(file);mesh=which
 opts={'nominal':{},**dict(trials())}
 f=np.unique(np.r_[150000,160000,170000,180000,200000,250000,350000,500000:30000001:500000,35000000:80000001:5000000])
 ss=loadsets(f)
 jobs=[(k,t,l) for k in modes for t,_ in presets(k) for l in (['omit'] if t=='TB'else ['open','linked'])]
 if short:jobs=[('D4','RJ_1pF','linked'),('D4','RJ_low','open'),('D2','RJ_low','open'),('D4','TB','omit'),('D2','TB','omit'),('D4','RJ','open')]
 results=[];checks=[]
 with Pool(workers)as pool:
  for r,q in pool.imap(run,jobs):
   results.extend(r);checks.extend(q)
 path='work/'+which+'_' if short else 'out/'
 def export(name,rows):
  save('../'+path+name+'.csv',rows)
 export('stress',results);export('direct_check',checks)
 summary=[]
 for k in modes:
  for src in ss:
   sub=[r for r in results if r['mode']==k and r['model']==src]
   if not sub:continue
   typ=[r for r in sub if relevant(r)]
   groups={'all':typ,'25':[r for r in typ if r['load']!='RC'],'RC_linked':[r for r in typ if r['load']=='RC'],'RC_open':[r for r in sub if r['load']=='RC' and r['lf']=='open'],'RC_TB':[r for r in sub if r['load']=='RC' and r['lf']=='omit']}
   groups.update({l:[r for r in typ if r['setup']==l]for l,_ in presets(k)})
   for lab,rows in groups.items():
    if not rows:continue
    b=limit(rows)
    summary.append(dict(mode=k,model=src,condition=lab,count=len(rows),**b))
    if lab=='all':print(k,src,*[round(b[n],3)for n in ('plate10_min','plate10_max','plate10_phase','loss_lo','loss_hi')],flush=True)
 export('bounds',summary)
 if not short:Path('out/inputs.json').write_text(json.dumps(dict(cases=opts,fixtures=dict(presets('D4')),frequencies_Hz=f.tolist()),indent=1)+'\n')
if __name__=='__main__':
 matrix(sys.argv[1],sys.argv[2]if len(sys.argv)>2 else 'fin',int(os.environ.get('ISN_PROCESSES',5)),len(sys.argv)>2)
