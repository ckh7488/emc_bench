"""Board-level, frequency-domain model. Run from sim/isn_m9 after the geometry and connectivity steps.
Netlist supplies pin assignments. KiCad branch R/L and Maxwell mutual capacitances supply the interconnect.
This is an engineering screen with explicit model choices, not a full-wave or production acceptance test.
"""
import os,sys,math,csv,json,itertools,subprocess,hashlib
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict
import numpy as np
OUT=Path('work')
# (L nH, C pF, R1, R2, frequency-dependent loss coefficient).
# https://www.coilcraft.com/getmedia/8b8dc5bb-0e94-4194-b919-ac2586274005/spice_1008cs.pdf
models={330:(330,.132,20,1.1,.000284),390:(380,.138,27,1.1,.000349),470:(465,.156,31,1.2,.000427),560:(550,.172,36,1.30,.000518),620:(615,.143,37,1.40,.000574),
        680:(665,.139,37,1.50,.000610),750:(740,.138,44,1.50,.000690),
        820:(810,.135,41,1.60,.000810),910:(895,.155,53,1.70,.000780),
        1000:(975,.209,90,1.80,.000820),1200:(1215,.201,73,2,.00105),
        1300:(1300,.215,40,2.30,.00150),1500:(1515,.249,83,2.3,.00171),
        1800:(1825,.278,85,2.60,.00204),2200:(2200,.258,84,2.80,.00246),2700:(2700,.398,112,3.20,.00255)}
# AISC-1206. DCR max, SRF-based equivalent pF (fixture-dependent).
sh_models={47:(.13,.24),270:(.45,.20)}

def node(name):
 return 'p'+name.replace('.','_').lower()
def frequencies(step):
 if step<=50:return np.arange(150,100001,step)
 # Include 150 kHz, then use integer multiples of the accelerated step.
 return np.r_[150,np.arange(step,100001,step)]
def make(tag,mode=4,src='D',dm=0,ae=25,shield_j4=False,grid='fin',rj=True,
         contact=.30,pin=.50,plate=0,cscale=1,lscale=1,leak=.0506,cond=1,kpair=.44,
         add=0,output=50,step=50,tight=False,trial_L=None,trial_sh=None,fitpart=None,variant=None,lmult=1,cmult=1,rmult=1,rsh=1,rterm=1,cblock=1,lsh=1,csh=1,return_L=1.65,alter=None,copper_prefix="",lf="open",trim=None):
 inputs=OUT
 doc=ET.parse(inputs/'net.xml')
 values={a.get('ref'):a.findtext('value')for a in doc.findall('components/comp')}
 pads={a.get('ref')+'.'+a.get('pin'):n.get('name')for n in doc.findall('nets/net') for a in n.findall('node')}
 if trial_L:
  for t in range(12,16):values['L'+str(t)]=str(trial_L)+' nH'
 if variant:
  for t in range(21,29):
   values["L"+str(t)]=str(variant[0])+" nH"
   values["C"+str(t)]=str(variant[1])+" pF"
 if trial_sh:
  values['L11']=str(trial_sh[0])+' nH'
  values['C13']=str(trial_sh[1])+' pF'
 if fitpart:
  ra,rb,rg,ca,cb=fitpart
  for j in range(1,17):values['R'+str(j)]=str(ra if j%2 else rb)
  for j in (60,61):values['R'+str(j)]=str(rg)
  values.update(C12=str(ca),C14=str(cb))
 assert lf in ('open','linked','oneA','oneB','omit')
 if not rj:lf='omit'
 for r,v in (trim or {}).items():
  assert r in {'R62','L29','C12','C14'}
  values[r]=str(v)
 mult=lambda r:(alter or {}).get(r,1.)
 ground={s for s,k in pads.items()if k=='/GND'}
 N=lambda pad:'0' if pad in ground else node(pad)
 ex=json.loads((inputs/(copper_prefix+'ex.json')).read_text())
 data=json.loads((inputs/(copper_prefix+grid+'.json')).read_text())
 assert ex['board']['sha256']==data['sha256'], 'Re-run parasitic extraction'
 names=data['net'];cm=np.asarray(data['matrix_pF'])
 fit=Path('legacy.lib').read_text()
 fit=fit[fit.index('.subckt cm_choke_2m2'):fit.index('.ends cm_choke_2m2')+len('.ends cm_choke_2m2')]
 lines=['* 02 ISN '+tag+'   '+data['sha256'],'.option gmin=1e-14 rshunt=1e12',f'.param choke_lw={2.2*cond}m choke_ld={leak}u',fit]
 def elt(name,x,y,val):
  assert x!=y,(name,x,y)
  lines.append(f'{name} {x} {y} {val}')
 def rc(a,b,R,L,name):
  z='m'+name;elt('R'+name,a,z,max(.0002,R));elt('L'+name,z,b,str(max(L,.001))+'n')
 def cp(a,b,v,name):
  if v>0:elt('C'+name,a,b,f'{v:.9g}p')
 # Wire nodes at physical pads. Retain distributed resistance and inductance on the extracted pad tree.
 hubs={'/GND':'0'};count=0;couples=defaultdict(list);fallback=[];copper=[]
 for n in names[1:]:
  d=ex['nets'][n];a=d['trace'];pins=sorted(set(d['pads']));valid=set(p for p in pads if pads[p]==n)
  assert valid==set(pins),(n,pins,valid)
  if len(pins)==1:
   hubs[n]=N(pins[0]);continue
  branches=a['branches'].copy()
  if not branches:
   assert len(pins)==2
   fallback.append(n)
   branches=[dict(from_pad=pins[0],to_pad=pins[1],L_nH=a['total_L_nH'],R_dc_ohm=a['total_R_dc_ohm'])]
  attached=set();weights=defaultdict(float);edges=[]
  for h in branches:
   x,y=h['from_pad'],h['to_pad'];attached.update((x,y));edges.append((x,y))
   ix='b'+str(count);count+=1
   rc(N(x),N(y),h['R_dc_ohm'],lscale*h['L_nH'],ix)
   for v in (x,y):weights[v]+=h['L_nH']/2+.5
   if n.endswith(('+','-')) and ('_RJ_'in n or (n.startswith('/P') and len(n)==4)) and h['L_nH']>10:
    def role(v):
     t=v.split('.')[0][0]
     return ('A' if n.startswith('/AE')else 'E')+t
    couples[(n[:-1],tuple(sorted((role(x),role(y)))))].append((ix,role(x),role(y)))
  absent=valid-attached
  assert all(a.startswith('R') and 49<=int(a.split('.')[0][1:])<=56 for a in absent),(n,absent)
  seen={next(iter(attached))}
  for _ in edges:
   for u,v in edges:
    if u in seen or v in seen:seen.update((u,v))
  assert seen==attached,(n,seen,attached)
  hubs[n]=N(max(weights,key=weights.get))
  # Reference capacitance is divided across the pads. Mutual C joins central nodes conservatively.
  frac=cm[names.index(n),0]*-cscale+plate*d['capacitance']['C_plate_used_pF']
  for z,(pinid,w) in enumerate(weights.items()):cp(N(pinid),'0',frac*w/sum(weights.values()),f'pcb{count}_{z}')
 lines.append('* Fallback to whole trace L for two-pad nets '+repr(fallback))
 for j,g in enumerate(couples.values()):
  if len(g)==2 and kpair:
   (i,a,b),(k,c,d)=g
   lines.append(f'Kpair{j} L{i} L{k} '+str(kpair if a==c else -kpair))
 for j in range(1,len(names)):
  for k in range(1,j):
   v=-cm[j,k]*cscale
   if v>.0002:cp(hubs[names[j]],hubs[names[k]],v,f'x{j}_{k}')
 # Passive pick-off network. No independent taps on the EUT side are shorted by the solver.
 skin={}
 for r,v in values.items():
  if r[0] not in 'RCL' or not r[1:].isdigit() or int(r[1:])>=80:continue
  i=int(r[1:]);a,b=N(r+'.1'),N(r+'.2')
  if r.startswith('R'):
   if i in (71,72):
    if lf=='linked' or lf==('oneA' if i==71 else 'oneB'):
     rc(a,b,.025,2.3,r)
    elif lf!='omit':cp(a,b,.04,r+'fringe')
    continue
   if 63<=i<=70 and lf=='omit':continue
   if 17<=i<=56:
    if i>48 or ((25<=i<=32 or 41<=i<=48)==rj):continue
    rc(a,b,.02,.6,r)
   else:
    rr=float(v.split()[0])*(rsh if i in (57,58) else rterm if i==59 else 1. if 62<=i<=70 else rmult)*mult(r)
    rc(a,b,rr,.60,r);cp(a,b,.05,r+'par')
  if r in ('C12','C14') and (v=='DNP' or float(v.split()[0])==0):continue
  if r.startswith('C'):
   d='c_'+r
   if 31<=i<=38:
    if lf=='omit':continue
    rc(a,d,.04,1.30,r);elt(r,d,b,str(10*mult(r))+'n')
   elif i in [12,13,14] or 21<=i<=28:
    rc(a,d,.03,return_L+2.1 if i in (12,14) else .65,r)
    cp(d,b,float(v.split()[0])*(cmult if 21<=i<=28 else csh if i==13 else 1.)*mult(r),r)
   else:
    rc(a,d,.03,1.3,r);elt(r,d,b,str(100*cblock*mult(r))+'n')
  if r.startswith('L'):
   if i in (1,2,3,4,7,8,9,10):
    lines.append(f'X{r} '+ ' '.join(N(f'{r}.{p}')for p in [1,4,2,3])+' cm_choke_2m2')
   else:
    L=float(v.split()[0])*(1000 if 'uH' in v else 1)
    if i>=12:
     # Coilcraft 1008CS SPICE model, series R2 plus (Rvar+L) || (R1+C).
     L,pc,r1,rd,k=models[round(L)]
     elt('Rdc'+r,a,'wd'+r,rd);elt('Rskin'+r,'wd'+r,'ws'+r,k*1000)
     elt(r,'ws'+r,b,str(L*(1 if i==29 else lmult)*mult(r))+'n')
     elt('Rpar'+r,'wd'+r,'wc'+r,r1);cp('wc'+r,b,pc,'self'+r)
     skin['Rskin'+r]=k
    else:
     assert i==11
     res,pc=sh_models[round(L)]
     rc(a,b,res,L*lsh*mult(r),r);cp(a,b,pc,r+'self')
 for j in range(1,6):
  top=mode==2 if j<5 else src=='D'
  for x in (1,4):
   a,b,c=[N(f'SW{j}.{y}')for y in (x,x+1,x+2)]
   rc(b,a if top else c,.07,3,f'sw{j}_{x}')
   cp(b,c if top else a,contact,f'off{j}_{x}')
   cp(b,'0',contact/2,f'case{j}_{x}')
   assert a!=c
 # Coherent CM drive and a defined far-end common-mode node, or matched differential stimulus.
 rc(N('J10.1'),'receiver',.01,.5,'sma');elt('Rrx','receiver','0',output);cp(N('J10.1'),'0',.2,'sma')
 if not dm:lines.append('Itest 0 port DC 0 AC 1')
 if add and not dm:cp('port','0',add,'external')
 if not dm and src=='S':
  rc('port',N('J4.1' if shield_j4 else 'J1.SH'),.01,4,'sh_in')
 cp(N('J4.1'),'0',.5,'j4')
 jacks=[1,2,3,6,4,5,7,8]
 def connector(id,t):
  return next(k for k,v in pads.items() if v==t and k.startswith('J'))
 for j in range(1,5):
  active=j<=mode
  for x,s in enumerate('+-'):
   i=(j-1)*2+x
   label=f'P{j}{s}';a='e'+str(i);b='a'+str(i)
   for y,pair,corner,shield in [('e','EUT',a,N('J1.SH')),('a','AE',b,'0')]:
    p=connector(y,'/'+pair+('_RJ_' if rj else '_TB_')+label)
    rc(corner,N(p),.01,5 if rj else 4,'connector'+y+str(i));cp(N(p),shield if rj else '0',pin,y+'pin'+str(i))
   if not x:
    for y in ['a','e']:cp(y+str(i),y+str(i+1),.50,'jack'+y+str(i))
   if dm:
    srcnode='drive'+str(i)
    lines.append(f'Vd{i} {srcnode} 0 AC '+str(.5 if dm==j else 0)+(' 180' if x else ''))
    elt('Rsrc'+str(i),a,srcnode,50);elt('Rload'+str(i),b,'0',50)
   elif src=='D' and active:
    elt('Rjoin'+str(i),'port',a,.001);elt('Rae'+str(i),b,'aecm',.001)
   elif not x:
    for y in ['a','e']:elt('Rpark'+y+str(i),y+str(i),y+str(i+1),100)
 if not dm and src=='D':elt('Rend','aecm','0',max(ae,.001))
 lines+=['.control','set numdgt=11','set wr_singlescale','set appendwrite']
 entries=['receiver']+([y+str(i) for y in 'ea' for i in range(8)] if dm else ['port']+(['aecm'] if src=='D'else[]))
 # Hold Rvar in narrow frequency slices. Use exact Rvar at 30 MHz and 80 MHz.
 freq=frequencies(step)
 boundaries=[200,1000,1500,2000,3000,4000,5000,7000,9000,12000,15000,18000,21000,24000,27000,30000,30000+step,36000,43000,51000,60000,70000,80000,80000+step,90000,100010]
 if step>50:boundaries=sorted(set([200]+[a for a in boundaries if a>=2000]))
 if tight:boundaries=sorted(set(boundaries+list(range(1000,100001,500))))
 if not skin:boundaries=[200,100010]
 start=0
 for end in boundaries:
  chunk=freq[(freq>=start)&(freq<end)];start=end
  if not len(chunk):continue
  for dev,k in skin.items():lines.append(f'alter {dev} = {k*math.sqrt(max(1000,float(chunk.mean()))*1e3):.9g}')
  lines+=[f'ac lin {len(chunk)} {chunk[0]}k {chunk[-1]}k','wrdata '+tag+'.dat '+' '.join(f'real(v({i})) imag(v({i}))' for i in entries),'destroy $curplot']
 lines+=['quit','.endc','.end']
 (OUT/(tag+'.cir')).write_text('\n'.join(lines)+'\n')
 return count
def run(tag,**kw):
 nb=make(tag,**kw)
 (OUT/(tag+'.dat')).unlink(missing_ok=True)
 with (OUT/(tag+'.log')).open('w')as fp:subprocess.run(['ngspice','-b',tag+'.cir'],cwd=OUT,stdout=fp,stderr=subprocess.STDOUT,check=True)
 log=(OUT/(tag+'.log')).read_text()
 assert not any(q in log.lower() for q in ('warning','error','singular','failed','aborted')),log[:460]
 data=np.loadtxt(OUT/(tag+'.dat'),skiprows=0);f=data[:,0]*1e-6
 assert np.allclose(f,frequencies(kw.get('step',50))/1000,rtol=1e-9)
 assert np.isfinite(data).all() and abs(f[-1]-100)<1e-6
 sig=data[:,1::2]+1j*data[:,2::2]
 h=sig[:,0];info=dict(name=tag,branches=nb)
 db=lambda x:20*np.log10(np.maximum(1e-20,abs(x)))
 if kw.get('dm',0):
  j=kw['dm']-1
  near=sig[:,1:9:2]-sig[:,2:9:2];far=sig[:,9::2]-sig[:,10::2]
  mask=f<=100.0001;others=np.delete(near,j,axis=1)
  info.update(S21_min=db(far[:,j]*2)[mask].min(),S11_max=db(near[:,j]*2-1)[mask].max(),NEXT_max=db(others*2)[mask].max(),to_SMA_max=db(2*h)[mask].max())
 else:
  z=sig[:,1];m=f<=30.000001
  info.update(Z_min=abs(z)[m].min(),Z_max=abs(z)[m].max(),Z30=abs(z)[m][-1],H_min=db(h/z)[m].min(),H_max=db(h/z)[m].max(),phase_abs_max=abs(np.angle(z[m],deg=True)).max(),Z80=abs(z)[abs(f-80).argmin()])
  if sig.shape[1]>2:info['ae_dB']=float(db(sig[m,2]/z[m]).max())
 print(tag,*[k+'='+str(round(float(x),2)) for k,x in list(info.items())[2:]],flush=True)
 return info,f,sig
if __name__=='__main__':
 run('quick',mode=4)
