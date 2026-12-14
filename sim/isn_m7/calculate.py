"""Use the supplied 4-port at its own sample frequencies plus a linear complex interpolation.
The first four letters of a case in the file names identify its loading model.
"""
from board import *
import time,csv,json,sys
from pathlib import Path
from scipy.signal import find_peaks
out=Path('out');out.mkdir(exist_ok=True)
modes=('D4','D2','S4','S2')
def save(file,items):
 with (out/file).open('w',encoding='utf-8',newline='')as h:
  w=csv.DictWriter(h,fieldnames=list(dict.fromkeys(k for r in items for k in r)),lineterminator='\n')
  w.writeheader()
  for a in items:w.writerow({k:float('%.10g'%x)if isinstance(x,(float,np.floating))else x for k,x in a.items()})
def project(s):
 # Diagnostic two-terminal-per-mode projection. Not an authorized de-embedding.
 p=np.eye(4)-np.ones((4,4))/4
 y=p@sy(s)@p
 return np.linalg.solve(np.eye(4)+50*y,np.eye(4)-50*y)
def balanced(s):
 i=[1,0,3,2]
 return (s+s[:,i][:,:,i])/2
def interp_cases(f0,s0,f):
 v=interp(f0,s0,f)
 return dict(raw=v,old=estimate(f),passive=interp(f0,clean(s0),f),balanced=balanced(v),floating=project(v))
def grid(f0,dense=False):
 return np.unique(np.r_[f0[(f0>=.15e6)&(f0<=100e6)],np.array([.15,.2,.3,.5,1,2,2.5,5,10,12.5,15,20,25,30,31.25,40,50,60,62.5,70,80,90,100])*1e6,np.arange(150000,100000001,50000)if dense else []])
def result(source,models=None):
 f0,s0,sha=load_file(source)
 for tag in models or ['raw','old','passive','balanced','floating']:
  f=grid(f0,tag in ['raw','old'])
  s=interp_cases(f0,s0,f)[tag]
  for typ in ['cm','dm']:
   for key in modes:
    if tag in ('passive','balanced','floating') and (key not in ('D4','D2')or(typ=='dm'and tag=='floating')):continue
    b=Board(f'net/{typ}_{key}.cir')
    t=time.time();a=b.run(f,s)
    np.savez('work/'+tag+'_'+typ+'_'+key+'.npz',f=f,a=a)
    print(tag,typ,key,len(f),round(time.time()-t,1),flush=True)
if __name__=='__main__':result(sys.argv[1],sys.argv[2:])
