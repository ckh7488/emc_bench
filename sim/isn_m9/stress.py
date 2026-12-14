"""All eight chokes use the same source model. Keep explicit mounting perturbations separate from catalog tolerance."""
from calculate import *
from scipy.stats import qmc
from board_ac import make
import itertools
def fixture(k,**kw):
 import os
 t='var_'+str(os.getpid())
 make(t,mode=int(k[1]),src=k[0],step=250,**kw)
 return Board('work/'+t+'.cir')
def presets(k):
 yield 'RJ',{}
 yield 'RJ_high',dict(pin=.65,contact=.40)
 yield 'RJ_low',dict(pin=.35,contact=.20)
 yield 'RJ_1pF',dict(pin=1,contact=.7)
 yield 'TB',dict(rj=False,shield_j4=k[0]=='S')
def trials():
 import xml.etree.ElementTree as ET
 x=ET.parse('work/net.xml')
 p=float(x.find("components/comp[@ref='C12']/value").text.split()[0])
 ctrim=.25/p if p<10 else .01
 def lf(sign):return {**{f'R{i}':1+.01*sign for i in range(63,71)},**{f'C{i}':1+.05*sign for i in range(31,39)}}
 for i,(l,c,r,b,o) in enumerate(itertools.product([-1,1],repeat=5)):
  w=dict(cmult=1+.01*c,lmult=1+.02*l,rmult=1+.001*r,lsh=1+.02*l,csh=1+(.1/4.7)*c,rsh=1+.01*r)
  yield 'lot%02d'%i,dict(**w,cblock=1+.05*b,rterm=1+.01*o,alter=dict(lf(b),C12=1+c*ctrim,C14=1+c*.01,L29=1+l*.02,R62=1+r*.01))
 specs=([(f'R{j}',.001) for j in [*range(1,17),60,61]]+[(f'L{j}',.02)for j in (*range(11,16),*range(21,29))]+[(f'C{j}',.01) for j in (14,*range(21,29))]+
  [(f'C{j}',.05)for j in (*range(1,9),10,11)]+[('C13',.1/4.7)]+[(f'R{j}',.01)for j in (57,58,59)])
 specs.extend([('C12',ctrim),('R62',.01),('L29',.02)]+[(f'C{j}',.05)for j in range(31,39)]+[(f'R{j}',.01)for j in range(63,71)])
 for i,(l,x,a,t) in enumerate(itertools.product([-1,1],repeat=4)):
  parts={f'L{q}':1+.02*l for q in range(12,16)}
  parts.update({f'L{q}':1+.02*x for q in range(21,29)})
  parts.update({f'C{q}':1+.01*a for q in [12,14]})
  parts.update({f'C{q}':1+.01*t for q in range(21,29)})
  parts.update(C12=1+ctrim*a,L29=1+.02*x,R62=1+.01*l)
  yield 'bank%02d'%i,dict(alter=parts)
 mat=qmc.Sobol(d=len(specs),scramble=True,seed=1213).random_base2(5)*2-1
 for i,coords in enumerate(mat):
  yield 'mix%02d'%i,dict(alter={r:1+t*u for (r,t),u in zip(specs,coords)})
 for i,(lt,ct,rt,cp) in enumerate(itertools.product([-1,1],repeat=4)):
  yield 'trim%02d'%i,dict(alter=dict(L29=1+.02*lt,C14=1+.01*ct,R62=1+.01*rt,C12=1+ctrim*cp))
 for sign in (1,-1):
  skew={f'R{63+i}':1+sign*(-1)**i*.01 for i in range(8)}
  skew.update({f'C{31+i}':1+sign*(-1)**i*.05 for i in range(8)})
  yield 'skew'+str(sign),dict(alter=skew)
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
  row[label+'_phase']=max(max(abs(np.angle(1/(y+2j*np.pi*f[p]*v*1e-12),deg=True)))for v in (low,up+e))
  row[label+'_min'],row[label+'_max']=limits(y,f[p],low,up+e)
 row.update(phase30=float(np.angle(z[f==30e6][0],deg=True)),loss30=loss[f==30e6][0])
 return row
def test(k,f,s,tag,params,name,x):
 b=fixture(k,**params,**x)
 z,h=cm(b.run(f,s))
 return dict(mode=k,setup=tag,trial=name,**metrics(k,f,z,h))
