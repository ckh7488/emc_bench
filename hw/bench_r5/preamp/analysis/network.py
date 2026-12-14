"""Engineering comparison, NOT measured S-parameters. All parameters in SI unless marked.
No invented MMIC phase. Bound the magnitude of the gain denominator with the triangle inequality.
"""
from pathlib import Path
import numpy as np, math, csv, itertools,sys
R=Path(__file__).resolve().parent
# Mini-Circuits GALI-74+_VIEW 25C 80 mA, tabulated magnitudes. MHz, gain,
# isolation, RL_i, RL_o, typical noise, output compression.
chip=np.array([[50,25.06,28.07,26.28,16.98,2.66,19.44],[100,24.98,28.10,25.79,16.72,2.82,19.71],[200,24.76,28.02,24.65,15.67,2.66,19.54],[400,24.20,27.89,23.04,13.97,2.73,19.51],[600,23.53,27.66,22.10,12.70,2.79,19.38],[800,22.82,27.43,21.36,11.67,2.86,19.29],[1000,22.04,27.20,20.69,10.97,2.84,18.95]])
f,g,iso,ri,ro,nf,p1=chip.T
def save(name,head,rows):
 with (R/name).open('w',newline='') as h:
  c=csv.writer(h);c.writerow(head.split())
  for row in rows:c.writerow([round(float(x),8) if isinstance(x,(np.floating,float)) else x for x in row])
def db(x):return 20*np.log10(np.maximum(np.abs(x),1e-15))
def lin(x):return 10**(x/20)
def par(*z):return 1/sum(1/a for a in z)
def mul(x,y):
 a,b,c,d=x;e,f,g,h=y
 return a*e+b*g,a*f+b*h,c*e+d*g,c*f+d*h
def cat(*ms):
 o=(1.,0.,0.,1.)
 for m in ms:o=mul(o,m)
 return o
def sc(m):
 a,b,c,d=m;b=b/50;c=c*50;n=a+b+c+d
 # all external networks are reciprocal
 return ((a+b-c-d)/n,2/n,(-a+b-c+d)/n)
def series(z):return 1.,z,0.,1.
def shunt(y):return 1.,0.,y,1.
def dist(gamma,z):
 return np.cosh(gamma),z*np.sinh(gamma),np.sinh(gamma)/z,np.cosh(gamma)
r2=dict(eq=(150.,33),trim=(15.,8.2),match=3.3)
r3=dict(**r2,l9=3.3)
revopts={'R2':r2,'R3':r3}
def ext(freq,z=50.132,kp=1.,loss=1.,kcap=1.,elec=1.,relay=1.,bias=1.,
        eq=(150.,33),dL=1.,dR=1.,hf_stress=None,rv=47.,rd1=150.,rd2=150.,
        trim=(15.,8.2),srf=1.,tol=(1.,1.),branch=1.,match=3.3,ln=1.,l9=0.,
        beta=1.,cbp=.30,stub=3.19,c9p=.17,rb=10000.,r2stub=False,hfVSWR='TE',p4=None,dv=0.30,dp=1.7,arm=1.49,sites=2,empty_pf=0.,conduct=1.9306e-6,match_dcr=None,
        block_z=None,l5_dcr=1.20,l9_dcr=None):
 # Loss model assumptions at 1 GHz: 0.14 dB/100 mm copper + 0.30 dielectric.
 w=2j*np.pi*freq*1e6;gh=freq/1000
 ee=3.165*elec
 ga=loss*(.14*np.sqrt(gh)+.30*gh)/8.68588964/100+w*np.sqrt(ee)/299792458/1000
 def tl(mm):return dist(ga*mm,z)
 def cp(pF):return shunt(w*pF*kp*1e-12)
 def vi():return cat(cp(.10),series(.008+w*.8e-9*kp),cp(.10))
 # Typical HF3 per-relay loss at 100,900,3000 MHz. Matched relay and 50 ps delay assumed.
 il=np.interp(freq,[100,900,3000],[.03,.12,.35])*relay
 hf=dist(il/8.68588964+w*50e-12,50)
 hf2=hf
 if hf_stress is not None:
  # Reciprocal two-port with orthogonal columns; VSWR does not add a second loss.
  # TE 108-98000 p3 50 ohm VSWR 1.05/1.20/1.20. Interpolate as a sensitivity case.
  vs=np.interp(freq,[100,900,3000],[1.05,1.20,1.20]) if hfVSWR=='TE' else 1+(hfVSWR-1)*np.minimum(gh,1.)
  mag=(vs-1)/(vs+1)
  ph=np.exp(-w*50e-12);t=lin(-il)*ph
  assert np.all(mag**2+abs(t)**2<=1+1e-9)
  def refl(phase,flip):
   s11=mag*np.exp(1j*gh*phase)
   s22=-np.conj(s11)*ph**2
   if flip:s11,s22=s22,s11
   return (((1+s11)*(1-s22)+t*t)/(2*t),50*((1+s11)*(1+s22)-t*t)/(2*t),
          ((1-s11)*(1-s22)-t*t)/(100*t),((1-s11)*(1+s22)+t*t)/(2*t))
  hf=refl(hf_stress[0],False);hf2=refl(hf_stress[1],True)
 # Aggregate extra parasitics per launch, contact and pad. No fixture de-embedding.
 sma=cat(series(.015+w*.22e-9*kp),cp(.14))
 run=7.45
 left=cat(sma,tl(run),cp(.10),hf,cp(.10))
 right=cat(cp(.10),hf2,cp(.10),tl(run),cp(.14),series(.015+w*.22e-9*kp))
 # Geometric distances between pad centres. Each package occupies its own inter-pad length.
 ab=.95
 C=1e-7*kcap
 cb=.18
 # A vendor part impedance replaces the component, keeping the two land parasitics.
 if block_z is None:block_z=.04+w*.65e-9*kp+1/(w*C)
 block=cat(cp(cb),series(block_z),cp(cb))
 # Coilcraft Document 158. Extra capacitance accounts for board loading at L6.
 def coil(p,scale=1.):
  r1s,r2s,cap,ind,k=p
  return r2s+par(r1s+1/(w*cap*1e-12),w*ind*1e-9*scale+k*1000*np.sqrt(freq))
 def eq2():
  Lvals={27:(14,.1,.082,29,.0000467),33:(10,.1,.131,35,.0000495),39:(12,.1,.086,39,.0000621),47:(14,.1,.115,47,.0000731),56:(13,.1,.107,56,.000090),68:(10,.2,.127,68,.000103),82:(12,.2,.089,83,.000130),100:(10,.2,.091,100,.000157),120:(18,.2,.052,118,.000173),150:(20,.3,.089,140,.000191)}
  R,L=eq
  # Model cold-end pad and branch ground return separately. Small series tracks lumped.
  zL=coil(Lvals[L],dL)
  zR=par(R*dR+w*1.45e-9*kp,1/(w*.78e-12*kp))
  return cat(cp(.52),shunt(1/(zL+zR)))
 def series2():
  if trim is None:return tl(1.9)
  rt,ct=trim
  # R35 in main trace. Two 3.6 mm traces to C32, lumped with the capacitor.
  zr=par(rt*tol[0]+w*.64e-9*kp,1/(w*.10e-12*kp))
  zc=.055+w*2.75e-9*kp*branch+1/(w*ct*1e-12*tol[1])
  return cat(cp(.53),series(par(zr,zc)),cp(.53))
 # Mounted choke sensitivity model, not vendor S2P. DCR assumptions in ohm.
 def choke(l,srf_mhz,dcr,damp):
  return par(dcr+w*l,1/(w*kp/(l*(2*np.pi*srf_mhz*1e6)**2)),damp)
 zl4=choke(470e-6,3.2,1.60,rd1)
 zl5=choke(10e-6,25,l5_dcr,rd2)
 fcp=(1/((550e6*2*np.pi)**2*470e-9)-.075e-12)
 zl6=par(coil((35,1.3,.075,470,.000602)),1/(w*fcp*kp*srf))
 # V9 alias rail treated as AC ground beyond R30.
 z1=par(rv+zl4,1/(w*4.0e-12*kp*bias))
 z2=par(zl5+z1,1/(w*3.0e-12*kp*bias))
 zf=zl6+z2
 line=tl(3.115)
 zin=(line[0]*zf+line[1])/(line[2]*zf+line[3])
 tee=cat(cp(.36),shunt(1/zin))
 def bleed(length):
  load=par(rb,1/(w*cbp*kp*1e-12))
  u=tl(length)
  return shunt((u[2]*load+u[3])/(u[0]*load+u[1]))
 def small_L(val,ratio,pad,rdc=None):
  dcr,q,sr={2.2:(.03,50,6.0),2.7:(.07,35,6.0),3.3:(.03,60,6.0),3.9:(.06,60,6.0),4.7:(.06,60,5.8)}[val]
  if rdc is not None:dcr=rdc
  i=val*1e-9
  esr=dcr+(2*np.pi*1e9*i/q-dcr)*np.sqrt(gh)
  zi=par(esr+w*i*ratio,1/(w/((sr*1e9*2*np.pi)**2*i)))
  return cat(cp(pad),series(zi),cp(pad))
 # A: K1 pad x=16.5, L9 pads 19.965/21.635, C28 24.625/26.525, U8 29.5.
 if l9:
  chain=cat(tl(3.465),small_L(l9,beta,c9p,l9_dcr),bleed(stub),tl(2.990),block,tl(2.975))
 else:
  # Retain prior lumped 0.48 pF. r2stub=True includes 1.5275 mm trace and .30 pF explicitly.
  ble=bleed(1.5275) if r2stub else cat(cp(.48),shunt(1/rb))
  chain=cat(tl(4),ble,tl(4.05),block,tl(3.05))
 A=sc(cat(left,chain,cp(.10)))
 # B: common start excluding AMP-only outputs, U8 pin 3, bias, C29, L8, L7/R34 shunt, R35||C32, K2.
 start=cat(tl(5.4-ab-.835),small_L(match,ln,.17,match_dcr),tl(5.6-.835))
 q=cat(start,eq2(),tl(5-.9125),series2(),tl(2.5-.9125))
 if p4 is None:
  # R5.3 R35.2 to K2.14 includes 1.5875 mm already in q.
  route=cat(tl(7.62*np.sqrt(2)+.88))
 else:
  sh,sr,end=p4
  def leg(r):
   z=par(r+w*.64e-9*kp,1/(w*.08e-12*kp))
   return cat(cp(.18),series(z),cp(.18))
  if isinstance(sr,tuple):
   pad=cat(leg(sr[0]),tl(3.125),leg(sr[1]),tl(1.575+np.sqrt(2)*1.825))
   run_to_K2=3.125+2.3975+np.sqrt(2)*1.3025
  else:
   pad=cat(leg(sr),tl(3.4))
   run_to_K2=4.24
  def grounded(v):return 1/par(v+w*1.25e-9*kp,1/(w*.12e-12*kp))
  def arms():
   if not sites:
    # Unpopulated D3/D4 still leave two open traces and two lands.
    aa=tl(arm)
    return cat(cp(2*empty_pf),shunt(2*aa[2]/aa[0]))
   dz=1/(2*conduct+w*2*dv*1e-12)+w*(dp)*1e-9
   aa=tl(arm)
   y=(aa[2]*dz+aa[3])/(aa[0]*dz+aa[1])
   return cat(cp(.24*sites),shunt(y*sites))
  route=cat(tl(1.4),cp(.17),shunt(grounded(sh)),tl(3.61),arms(),tl(3.4875),pad,cp(.18),shunt(grounded(end)),tl(run_to_K2))
 B=sc(cat(cp(.10),tl(.8),tee,tl(5.2-ab),block,q,route,right))
 bypass=sc(cat(left,tl(37.5),vi(),tl(1+7.62*np.sqrt(2)),vi(),tl(2.88),right))
 return A,B,bypass,zin
