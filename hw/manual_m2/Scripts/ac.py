"""Screen candidate networks; sizing runs only, no measured compensation or safety certification."""
from pathlib import Path
import math,subprocess,numpy as np,csv,os
out=Path("AC");out.mkdir(exist_ok=True)
def lisn(u,case):
 # order: magnetic tolerance, handmade coil tolerance, first SRF in MHz, link L, line parasitic C, tap lead inductance, TVS junction capacitance
 d,t,f,link,pc,tap,ct={'mid':(1,1,140,9,5,12,4.3),'lowL':(.9,.9,125,6,3,5,3.2),'highL':(1.1,1.1,120,16,11,25,6),'sweepC':(1,1,120,16,16,30,6)}[case]
 L=2.5e-6*t;ci=1/((2*math.pi*f*1e6)**2*L)
 text=f'''* {u}uH {case}. Selected line with ideal AC source reference
Itest 0 port AC 1
Cground port 0 {pc}p
Lroute port end {tap}n
Rair end coil 0.036
La coil next {L}
Ca coil next {ci}
R32 next pos45 1000
Lb next pos45 {L}
Cb next pos45 {ci}
Ctsd pos45 0 {ct}p
'''
 for k in range(3):
  a,b=['pos45','s1','s2','0'][k:k+2]
  text+=f'''L{k+1} {a} w{k} {15*d}u
Rd{k} w{k} {b} 2.86m
Cw{k} {a} {b} {1/((2*math.pi*16e6)**2*15e-6)}
Rsh{k} {a} {b} 120
'''
 if u==5:text+=f'Llink pos45 mid {link}n\nRcontact mid 0 0.02\n'
 text+='''C10 port a 100n
R35 a b 27
R36 b 0 39
Tpair b 0 post 0 Z0=50 TD=260p
Lpick post common 10n
Cpost common 0 1.4p
R25 common pad 24.9
R26 pad 0 49.9
R27 pad 0 221
R28 pad out 23.7
R29 out 0 221
Cclamp out 0 3p
Rrx out 0 50
'''
 return text
def isn(m):
 if m=='shield':return '''* Shield with 50 ohm load
Itest 0 port AC 1
R57 port pre 200
R58 port pre 200
C10 pre mid 100n
C11 mid sh 100n
Lcontact sh out 6n
Rrx out 0 50
'''
 n=int(m);line=f'* {m} pairs; coherent equal voltage all conductors\nItest 0 port AC 1\n'
 for j in range(n*2):
  line+=f'Ct{j} port k{j} 100n\nRa{j} k{j} node{j} 402\n'
  if n==4:line+=f'Rb{j} node{j} tap{j} 402\n'
  line+=f'Rsw{j} '+('tap' if n==4 else 'node')+f'{j} cm .07\n'
 return line+f'Lcomp cm sw {120 if n==2 else 240}n\nLpost sw out 6n\nRrx out 0 50\n'
def solve(n,c,hi):
 file=out/(n+'.cir');lines=[c,'Vbias vref 0 0','.control','set numdgt=12','set wr_vecnames','set wr_singlescale',f'ac lin {int((hi-.15)*100+1.5)} 150k {hi}meg','wrdata '+n+'.rawtxt real(v(port)) imag(v(port)) real(v(out)) imag(v(out))','quit','.endc','.end']
 file.write_text('\n'.join(lines)+'\n')
 with open(file.with_suffix('.log'),'w') as o:subprocess.run(['ngspice','-b',file.name],cwd=out,stdout=o,stderr=subprocess.STDOUT,check=True)
 f,r,j,a,b=np.loadtxt(out/(n+'.rawtxt'),skiprows=1).T
 assert abs(f[0]-150000)<.01 and abs(f[-1]-hi*1e6)<.01
 (out/(n+'.rawtxt')).unlink()
 return f,r+1j*j,a+1j*b
def span(z):return [round(float(np.min(z)),3),round(float(np.max(z)),3)]
rows=[]
def record(n,f,Z,T,ref,L,H,top):
 g=np.abs(Z)/ref
 mask=f<=top*1e6+.1
 ok=(g>=L)&(g<=H)
 errs=np.where((~ok)&mask)[0]
 print(n,len(f),span(abs(Z[mask])),span((g[mask]-1)*100),'outside',len(errs),('first %.3f MHz'%(f[errs[0]]/1e6)) if len(errs) else '')
 for i in range(len(f)):
  if i%10==0 or abs(f[i]/1e6-round(f[i]/1e6))<1e-6 or i==len(f)-1:
   rows.append([n,f[i]/1e6,round(abs(Z[i]),6),round(np.angle(Z[i],deg=True),4),round(ref[i],6),round(100*(g[i]-1),5),round(20*np.log10(abs(T[i]/Z[i])),5),int(mask[i]),int(ok[i])])
for u in (5,50):
 for case in ('mid','lowL','highL','sweepC'):
  n='L%d_'%u+case
  f,Z,T=solve(n,lisn(u,case),108)
  ref=abs(1/(1/50+1/(2j*np.pi*f*u*1e-6)))
  record(n,f,Z,T,ref,.8,1.2,108 if u==5 else 30)
for m in ('2','4','shield'):
 n='I'+m
 f,Z,T=solve(n,isn(m),80)
 record(n,f,Z,T,np.full(len(f),150),130/150,170/150,30)
 if m=='shield':continue
 # common-mode sensitivity. Shunt at EUT represents net stray C. Two chokes in series for each pair, in parallel across N pairs
 for C in (3,10,20,25,30,40):
  csvn=n+'_cm_'+str(C)+'pF'
  fc=np.array([.15,.27,1,2.5,10,30,80,100])*1e6
  mag=np.array([2000,3300,6000,7500,4000,1350,500,400])
  phi=np.array([78,62,33,0,-48,-70,-79,-80])
  ff=np.log(f)
  mag1=np.exp(np.interp(ff,np.log(fc),np.log(mag)))
  ph=np.deg2rad(np.interp(ff,np.log(fc),phi))
  # the phase interpolation and extra points are assumptions, NOT an imported s4p
  zcommon=mag1*np.exp(1j*ph)
  zeq=1/(1/Z+1/(2*zcommon/int(m)+25)+2j*np.pi*f*C*1e-12)
  record(csvn,f,zeq,T*zeq/Z,np.full(len(f),150),130/150,170/150,30)
with open(out/'screens.csv','w') as fo:
 w=csv.writer(fo);w.writerow('case MHz abs_Z_ohm phase_deg reference_ohm relative_pct pickup_dB in_main_band in_window'.split());w.writerows(rows)
