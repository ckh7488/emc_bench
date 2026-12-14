"""Ideal, reciprocal 1:1 / half-primary LISN transformer network. This is NOT a measured CMRR."""
import subprocess, numpy as np,csv
from pathlib import Path
o=Path('Mixed');o.mkdir(exist_ok=True)
def run(mode,offset,stim):
 # inputs are stiff sources at the EUT taps. T1.4(-) is dotted, T1.6(+), T1.5 feeds T2.4. T2.5 grounded.
 net=['* M2 LISN modal sign and imbalance study']
 for pol,sign in [('p',1),('n',-1)]:
  e=sign*offset
  net.extend(f'''V{pol} e{pol} 0 AC {int(pol==stim)}
C{pol} e{pol} a{pol} {100*(1+.05*e)}n
Rt{pol} a{pol} b{pol} {27*(1+.01*e)}
Rs{pol} b{pol} 0 {39*(1-.01*e)}
T{pol} b{pol} 0 c{pol} 0 Z0=50 TD=260p
L{pol} c{pol} {pol} 10n
Cs{pol} {pol} 0 {1.4+(3*offset if pol=='n'else 0)}p'''.splitlines())
 net.extend('''Ecm c100 cx p 0 1
Ecx cx 0 n 0 1
Edm d100 0 n p 1
Fpc p 0 Ecm -1
Fpd p 0 Edm 1
Fnc n 0 Ecm -1
Fnd n 0 Edm -1
R19 c100 c_sel 71.5
R20 c_sel 0 71.5
R22 d100 d_sel 71.5
R23 d_sel 0 71.5'''.splitlines())
 a,b=('c','d') if mode=='CM' else ('d','c')
 net.extend(f'''Rother {b}_sel 0 49.9
R25 {a}_sel pad 24.9
R26 pad 0 49.9
R27 pad 0 221
R28 pad out 23.7
R29 out 0 221
Cclamp out 0 3p
Rrx out 0 50
.control
set numdgt=12
set wr_singlescale
ac lin 10786 150k 108meg
wrdata temp.txt real(v(out)) imag(v(out))
quit
.endc
.end'''.splitlines())
 path=o/(mode+str(offset)+'_'+stim+'.cir')
 path.write_text('\n'.join(net)+'\n')
 with path.with_suffix('.log').open('w')as f:subprocess.run(['ngspice','-b',path.name],cwd=o,stdout=f,stderr=subprocess.STDOUT,check=True)
 hz,re,im=np.loadtxt(o/'temp.txt').T;(o/'temp.txt').unlink()
 return hz,re+1j*im
def db(x):return 20*np.log10(np.maximum(np.abs(x),1e-16))
with (o/'modal.csv').open('w')as file:
 w=csv.writer(file);w.writerow('state assumed_imbalance freq_Hz Hplus_Re Hplus_Im Hminus_Re Hminus_Im desired_dB cross_dB'.split())
 for mode in ['CM','DM']:
  for delta in [0,1]:
   f,p=run(mode,delta,'p')
   fn,n=run(mode,delta,'n')
   assert np.allclose(f,fn) and np.isfinite(p+n).all()
   wanted,leak=(p+n,p-n) if mode=='CM' else (p-n,p+n)
   if not delta:
    assert max(abs(leak))<1.e-8
    assert np.real(wanted[85])*(1 if mode=='CM'else -1)>0
   print(mode, 'offset',delta,'desired at 1 MHz',round(db(wanted[85]),3),'dB phase',round(np.angle(wanted[85],deg=True),3),'deg', 'minimum ideal-device separation' if delta else 'cancellation by algebra',round(min(db(wanted)-db(leak)),2)if delta else 'n/a')
   for i in range(len(f)):
    if i%10==0 or round(f[i])%1000000==0:w.writerow([mode,delta,f[i],p[i].real,p[i].imag,n[i].real,n[i].imag,db(wanted[i]),db(leak[i]) if delta else 'ideal_zero'])
