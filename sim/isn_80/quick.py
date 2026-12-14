"""Baseline, shunt and loss screens on the frozen m9 copper."""
from testbench import *
from ports import transfer,compute
from shutil import copyfile
import os
src=os.environ['S']
init(src)
def bank(k,config,mod,f,lf='open',**kw):
 b=build(k,config,lf,**kw);s=loadsets(f)[mod];w=2j*np.pi*f
 p=[('pc12_1','0'),('pl29_1','pl29_2'),('pc14_1','pc14_2'),('pr62_1','0')]
 T=transfer(b,f,s,[[j]for j in p])
 for lab,i,vs in [('CM-to-GND',0,[1e13,1000,470,220,100,50]),('across-L29',1,[100,220,470,680,1000,2200,4700]),('across-C14',2,[100,220,470,1000,2200]),('series-R62',3,[15,22,33,47,68,82,100,150,220,330,470,1e7])]:
  for r in vs:
   delta=np.zeros((len(f),4),complex)
   delta[:,i]=(1/(r+w*.6e-9)-1/(6.8+w*.60e-9))if i==3 else (0 if r==1e13 else 1/(r+w*.6e-9)+w*.05e-12)
   z,h=compute(T,delta)
   yield (lab if r<1e13 else 'M9'),r,z,h
def simple(tag,f,s,**kw):
 make(tag,step=250,**kw)
 net=Path('work/'+tag+'.cir');t=net.read_text()
 t=re.sub(r'(?m)^C(\d) (.+) 100.0n$',r'C\1 \2 0.000001p',t)
 net.write_text(t);b=Board(net)
 a=b.run(f,s)
 return a
if __name__=='__main__':
 f=np.array([.15,.5,1,2,5,10,15,20,25,30,35,37.15,40,50,60,70,80])*1e6;w=2j*np.pi*f
 for tag,r,z,h in bank('D4','RJ','S4P',f):
  print(tag,r,*np.round([abs(z[9]),np.angle(z[9],deg=True),-db(h[9]),abs(z[11]),-db(h[11]),abs(z[-1]),np.angle(z[-1],deg=True),-db(h[-1])],2))
 for m,s in loadsets(f).items():
  b=simple('open',f,s);z,h=cm(b)
  print(m,'open input',np.round(np.c_[f/1e6,(1/z).real*1e3,1e12*(1/z).imag/w.imag,db(b[:,2,0]/z)],3))
