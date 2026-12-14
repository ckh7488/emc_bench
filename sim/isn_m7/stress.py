"""Raw S4P for all 8 chokes. Keep explicit mounting perturbations separate from catalog tolerance."""
from calculate import *
from scipy.stats import qmc
from board_ac import make
import itertools
def fixture(k,**kw):
 make('variant',mode=int(k[1]),src=k[0],step=250,**kw)
 return Board('work/variant.cir')
def presets(k):
 yield 'RJ',{}
 yield 'RJ_high',dict(pin=.65,contact=.40)
 yield 'RJ_low',dict(pin=.35,contact=.20)
 yield 'RJ_1pF',dict(pin=1,contact=.7)
 yield 'TB',dict(rj=False,shield_j4=k[0]=='S')
def trials():
 for i,(l,c,r,b,o) in enumerate(itertools.product([-1,1],repeat=5)):
  w=dict(lmult=1+.02*l,rmult=1+.001*r,lsh=1+.02*l,csh=1+(.1/4.7)*c,rsh=1+.01*r)
  yield 'lot%02d'%i,dict(**w,cblock=1+.05*b,rterm=1+.01*o)
 specs=([(f'R{j}',.001) for j in [*range(1,17),60,61]]+[(f'L{j}',.02)for j in range(11,16)]+
  [(f'C{j}',.05)for j in (*range(1,9),10,11)]+[('C13',.1/4.7)]+[(f'R{j}',.01)for j in (57,58,59)])
 mat=qmc.Sobol(d=len(specs),scramble=True,seed=1213).random_base2(5)*2-1
 for i,coords in enumerate(mat):
  yield 'mix%02d'%i,dict(alter={r:1+t*u for (r,t),u in zip(specs,coords)})
def geometry(k):
 p=json.loads(Path('environment.json').read_text())[k]
 return p['thin'],p['thick'],p['gap10'],p['gap5']
def limits(y,f,low,high):
 w=2*np.pi*f*1e-12
 best=np.clip(-y.imag/w,low,high)
 floor=1/np.maximum(abs(y+1j*w*low),abs(y+1j*w*high))
 ceil=1/abs(y+1j*w*best)
 return floor.min(),ceil.max()
def metrics(k,f,z,h):
 p=f<=30e6;ref=(f>=30e6)&(f<=80e6)
 mag=abs(z);loss=-db(h);y=1/z[p]
 low,up,p10,p5=geometry(k)
 row=dict(samples=len(f),Z_min=min(mag[p]),Z_max=max(mag[p]),min_at_MHz=f[p][mag[p].argmin()]/1e6,max_at_MHz=f[p][mag[p].argmax()]/1e6,
          phase_abs_max=max(abs(np.angle(z[p],deg=True))),loss_lo=min(loss[p]),loss_hi=max(loss[p]),Z30=mag[f==30e6][0],Z80=mag[f==80e6][0],
          ref_min=min(mag[ref]),ref_max=max(mag[ref]),loss80=loss[f==80e6][0])
 for label,e in [('pcb',0),('plate10',p10),('plate5',p5)]:
  row[label+'_min'],row[label+'_max']=limits(y,f[p],low,up+e)
 return row
def test(k,f,s,tag,params,name,x):
 b=fixture(k,**params,**x)
 z,h=cm(b.run(f,s))
 return dict(mode=k,setup=tag,trial=name,**metrics(k,f,z,h))
def run(path):
 f0,s0,sha=load_file(path);assert sha==EXPECTED
 cases=list(trials())
 inputs=dict(trials=dict(cases),fixtures={k:dict(presets(k)) for k in modes})
 (out/'inputs.json').write_text(json.dumps(inputs,indent=1)+'\n')
 f=np.unique(np.r_[f0[(f0>150000) & (f0<175000)],150000,250000,500000:30000001:500000,35000000:80000001:5000000])
 s=interp(f0,s0,f)
 rows=[]
 for tag in ('RJ_1pF','TB','RJ','RJ_high','RJ_low'):
  for k in modes:
   kw=dict(presets(k))[tag]
   bunch=[test(k,f,s,tag,kw,n,x) for n,x in cases]
   rows.extend(bunch);save('stress.csv',rows)
   print(tag,k,len(rows),*[round(float(t),3)for t in [min(r['plate10_min']for r in bunch),max(r['plate10_max'] for r in bunch),max(r['loss_hi']for r in bunch)]],flush=True)
if __name__=='__main__':run(sys.argv[1])
