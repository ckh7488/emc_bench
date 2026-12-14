"""CM reduction for engineering screening. All capacitances given in pF unless stated, L in nH. No proprietary S4P is assumed."""
import numpy as np
fc=np.array([.15,.27,1,2.5,10,30,80,100])
mag=np.array([2000,3300,6000,7500,4000,1350,500,400])
phase=np.array([78,62,33,0,-48,-70,-79,-80])
def choke(f,mul=1,deg=0):
 fm=np.log(f)
 a=np.exp(np.interp(fm,np.log(fc),np.log(mag)))
 z=mul*a*np.exp(1j*np.deg2rad(np.clip(np.interp(fm,np.log(fc),phase)+deg,-89,89)))
 return z
def par(a,b):return 1/(1/a+1/b)
def calc(m,f,C,params, *,bus=6,mid=.30,post=2.,stray=30,mc=1,phi=0,rl=50.,lc=1.,rc=1.,cc=1.,dcr=.45,ae=25,nd=False, dcr6=.11, cp=.20):
 # m 0: shield. params=[common base L, incremental L, shield L, resistor1, resistor2, shield R equivalent]
 l0,l1,lsh,r1,r2,rsh=params[:6]
 s=2j*np.pi*1e6*f
 def byc(x,c):return x/(1+s*1e-12*c*x)
 def ind(n,rd):return byc(rd+s*lc*n*1e-9,cp)
 # contact, nominal 50 ohm reference, selector output. Damping if specified.
 vout=1/(1+s*1e-12*post*(rl+.07+s*6e-9))
 zout=byc(rl+.07+s*6e-9,post)
 if m==0:
  zlw=np.where(np.asarray(lsh)>0,ind(lsh,dcr),0)
 else:
  zlw=ind(l0,dcr)
  if m==4:zlw+=ind(l1,dcr6)
  if m==2:zlw+=par(ind(l1,dcr6),.07+s*6e-9)
 # assembly path partial inductance & lumped capacitance upstream of correction
 zr=zout+zlw+s*stray*1e-9
 zb=byc(zr,bus)
 if m:
  # AC pick-off leg. R2 end is selected only for 4P, first node has mid pad C.
  zcouple=1/(s*100e-9*cc)+.03+s*1.3e-9
  k=2*m
  if m==4:
   zj=r2*rc/k + .07/k+zb
   za=byc(zj,mid*k)
   zl=(r1*rc+zcouple)/k+za
   vout=vout*rl/zr*za/(zl*zj)
  else:
   zl=(r1*rc+zcouple+.07)/k+zb
   vout=vout*rl/(zr*zl)
  zcm=2*choke(f,mc,phi)/m+ae
  z=par(zl,zcm)
 else:
  zl=rsh*rc+2/(s*100e-9*cc)+zb
  z=zl
  vout=vout*rl/(zr*zl)
 z=byc(z,C)
 if nd:return z
 return z,vout*zb

def net(rev,m,f,C=0,*,c12=82,c13=39,l6=47,**kw):
 if rev=='M2':
  parts=[120,120,0,402,402,100];post=0
 else:
  assert rev=='M3'
  parts=[390,l6,270,402,402,100];post=c12 if m else c13
 kw.setdefault('stray',30 if m else 46)
 kw['post']=kw.get('post',2.)+post
 return calc(m,f,C,parts,**kw)
def limits(y,f,low=3,high=25):
 # |Z| vs shunt C at one f has a single maximum, minima are at the endpoints
 w=2*np.pi*f*1e-6
 best=np.clip(-y.imag/w,low,high)
 floor=1/np.maximum(abs(y+1j*w*low),abs(y+1j*w*high))
 ceil=1/abs(y+1j*w*best)
 return floor.min(axis=0),ceil.max(axis=0)
def simplified(m,f,c,rev):
 s=2j*np.pi*f*1e6
 tap=(1/(s*100e-9)+402*(m//2)+.07)/(2*m)
 load=50+s*6e-9
 if rev=='M2':Z=tap+s*120e-9*(m//2)+load
 else:Z=tap+s*(390+int(m==4)*47)*1e-9+1/(1/load+s*82e-12)
 return 1/(1/Z+1/(2*choke(f)/m+25)+s*1e-12*c)
