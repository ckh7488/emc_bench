"""M8 RJ45 field options. Run from sim/isn_m8 after prepare.py and second.py.
Generated decks are temporary. No KiCad file or factory population is changed.
"""
import os,sys,csv,json,re
from pathlib import Path
from multiprocessing import Pool
from model_check import direct,net_direct,vendor_deck,change_ae
from stress import Board,load_file,interp,EXPECTED,make,cm,dm,db,np,metrics,trials

DST=Path('out/hand')
CASES=('factory','pads_only','external','asymmetry')
def write(name,rows):
 DST.mkdir(exist_ok=True,parents=True)
 with (DST/(name+'.csv')).open('w',newline='')as out:
  w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
  w.writeheader()
  for row in rows:w.writerow({k:float('%.10g'%v) if isinstance(v,(float,np.floating)) else v for k,v in row.items()})

def branch(option, dr=0., dc=0.):
 """Only R41..48 are fitted to the existing PCB. 2 groups of 4 off-board capacitors.
 Lead and return values are trial assumptions, not measured constants."""
 if option=='factory':return ''
 assert option in CASES or option=='ideal'
 lines=[]
 for i in range(8):
  j=i+41
  a,b,t=f'pr{j}_2',f'pr{j}_1',f'pj{6+i//4}_{i%4+1}'
  sign=1 if i%2==0 else -1
  skew=sign if option=='asymmetry' else 0
  r=1800*(1+dr+.01*skew)
  c=10*(1+dc+.05*skew)
  lines.extend([f'Roption{i} {a} xr{i} {r:.10g}',f'Loption{i} xr{i} {b} 0.60n',f'Coption{i} {a} {b} .05p'])
  if option=='pads_only':continue
  if option=='ideal':
   lines.append(f'Cex{i} {t} 0 {c:.10g}n')
   continue
  lines.extend([f'Cstray{i} {t} 0 {1+.5*skew}p',f'Llead{i} {t} xl{i} {20+10*skew}n',
    f'Rlead{i} xl{i} xc{i} 0.1',f'Cext{i} xc{i} com{i//4} {c:.10g}n'])
 if option in ('external','asymmetry'):
  for bank,ind in enumerate([80,30]):
   lines.extend([f'Lret{bank} com{bank} ret{bank} {ind*(2 if option=="asymmetry" else 1)}n',
                 f'Rret{bank} ret{bank} j8 0.05'])
  lines.append('Lshared j8 0 8n')
 return ''.join(row+'\n' for row in lines)

def deck(path,option,dr=0.,dc=0.,remove=()):
 orig=Path(path).read_text()
 for i in range(8):
  assert f'pr{41+i}_1' in orig and f'pr{41+i}_2' in orig and f'pj{6+i//4}_{i%4+1}' in orig
  assert not re.search('^RR'+str(41+i)+' ',orig,re.M)
 for c in remove:
  orig,n=re.subn(r'^[RLC]C'+str(c)+r' .*\n','',orig,flags=re.M)
  assert n==3
 src=orig.replace('.control',branch(option,dr,dc)+'.control')
 tmp=Path('work/hand_'+str(os.getpid())+'.cir')
 tmp.write_text(src)
 return Board(tmp)

def data(freq,model):
 if model=='S4P':return interp(sf,ss,freq)
 ix=np.searchsorted(lf,freq)
 assert np.array_equal(lf[ix],freq)
 return ls[ix]
def target(f,n,scale=1.):return 75/n+1/(2j*np.pi*f*(scale*1e-9))
def cmrow(k,f,z,h):
 m=metrics(k,f,z,h)
 return dict(points=len(f),Z150=abs(z[0]),Zmin=m['Z_min'],Zmax=m['Z_max'],phase_abs=m['phase_abs_max'],
             loss_min=m['loss_lo'],loss_max=m['loss_hi'],phase30=m['phase30'],Z30=m['Z30'],loss30=m['loss30'],
             Z80=m['Z80'],ref_peak=m['ref_max'],plate10_phase=m['plate10_phase'])
def normal(kind):
 typ,k=kind.split('_')
 rows=[];n=int(k[1]);p=Path('net/'+kind+'.cir')
 # 50 kHz step in the required band. 250 kHz in the upper diagnostic band + known peaks.
 f=lf[(lf<=30e6)|(lf%250000==0)|np.isin(lf,[61.65e6,67.1e6,41.75e6,47.85e6])]
 for case in CASES:
  b=deck(p,case)
  for model in ('S4P','rev22a'):
   a=b.run(f,data(f,model))
   info=dict(mode=k,option=case,model=model)
   if typ=='cm':
    rows.append(dict(**info,ae='25ohm' if k[0]=='D'else 'shield',**cmrow(k,f,*cm(a))))
    if k[0]=='D':
     rows.append(dict(**info,ae='peer_RC',**cmrow(k,f,*change_ae(a,f,target(f,n)))))
   else:
    th,rf,out=dm(a)
    for i in range(n):
     near=2*(a[:,1:9:2,i]-a[:,2:9:2,i])
     far=2*(a[:,9:17:2,i]-a[:,10:17:2,i])
     conv=a[:,9:17:2,i]+a[:,10:17:2,i]
     for top in (30,100):
      q=f<=top*1e6
      rows.append(dict(**info,pair=i+1,top_MHz=top,points=int(q.sum()),max_IL_dB=-db(th[q,i]).min(),
        min_RL_dB=-db(rf[q,i]).max(),NEXT_dB=db(np.delete(near[q],i,axis=1)).max(),
        FEXT_dB=db(np.delete(far[q],i,axis=1)).max(),far_common_dB=db(conv[q]).max(),RF_dB=db(out[q,i]).max()))
 print('done',kind,flush=True)
 return typ,rows

def low(k):
 # Fine LF sweep with macro directly in ngspice, independent of native LT sampling.
 f=np.arange(150000,500001,1000,dtype=float)
 n=int(k[1]);src=Path('net/cm_'+k+'.cir')
 base=net_direct(k,macro)
 rows=[]
 for case,dr,dc in [(a,0,0) for a in (*CASES,'ideal')]+[('external',r,c)for r in (-.01,.01)for c in (-.05,.05)]:
  b=deck(src,case,dr,dc)
  raw=b.run(f,data(f,'S4P'))
  lt=b.run(f[::50],data(f[::50],'rev22a'))
  for scale in ([.9,1.,1.1] if k=='D4'and case in ('factory','external')and dr==0 else [1.]):
   z,h=change_ae(raw,f,target(f,n,scale))
   body=base.replace('Rend aecm 0 25\n',f'Rend aecm endreturn {75/n}\nCend endreturn 0 {scale}n\n')
   assert body!=base
   ff,zz,hh=direct(body+branch(case,dr,dc),'hand_low_'+k,True)
   check=change_ae(lt,f[::50],target(f[::50],n,scale))
   assert np.array_equal(ff,f) and abs(zz[::50]-check[0]).max()<1e-4 and abs(hh[::50]-check[1]).max()<1e-6
   for model,v in [('S4P',z),('rev22a',zz)]:
    bad=(abs(v)<130)|(abs(v)>170)
    rows.append(dict(mode=k,option=case,model=model,peer_nF=scale,R_error=dr,C_error=dc,Z150=abs(v[0]),
      Zmin=abs(v).min(),min_kHz=f[abs(v).argmin()]/1000,Zmax=abs(v).max(),outside=int(bad.sum()),
      first_kHz=f[bad][0]/1000 if bad.any()else '',last_kHz=f[bad][-1]/1000 if bad.any()else ''))
 return rows

def rework(k):
 # Individual what-if tests, no values selected from simulation for assembly.
 rows=[];f=lf[(lf<=1e6)|((lf<=30e6)&(lf%250000==0))|(lf==80e6)]
 cases=[('factory',{},()),('rear_1u2',dict(trial_L=1200),()),('rear_1u8',dict(trial_L=1800),()),
  ('front_1u5',dict(variant=(1500,11)),()),('front_2u2',dict(variant=(2200,11)),()),
  ('remove_C12',{},(12,)),('remove_C14',{},(14,)),('remove_C21_28',{},tuple(range(21,29)))]
 for setup,extra in [('nominal',{}),('high_C',dict(pin=1.,contact=.7))]:
  for change,params,remove in cases:
   tag='hand_' + k
   make(tag,mode=int(k[1]),src='D',step=250,**extra,**params)
   b=deck('work/'+tag+'.cir','factory',remove=remove)
   for model in ('S4P','rev22a'):
    z,h=cm(b.run(f,data(f,model)))
    rows.append(dict(mode=k,setup=setup,change=change,model=model,**cmrow(k,f,z,h)))
 return rows

def sweep(arg):
 # Fixed BOM screen near the LF minimum and the top-band endpoint.
 k,option=arg;rows=[]
 f=lf[np.isin(lf,[150000.,200000.,250000.,300000.,500000.,1000000.,15000000.,30000000.,80000000.])]
 for case,kw in [('nominal',{}),*trials()]:
  tag='hand_trial_'+str(os.getpid())
  make(tag,mode=int(k[1]),src='D',step=250,**kw)
  b=deck('work/'+tag+'.cir',option)
  for model in ('S4P','rev22a'):
   a=b.run(f,data(f,model))
   z,h=change_ae(a,f,target(f,int(k[1])))
   rows.append(dict(mode=k,option=option,model=model,case=case,Z150=abs(z[0]),min_150_500=abs(z[:5]).min(),
               Z30=abs(z[-2]),phase30=np.angle(z[-2],deg=True),loss30=-db(h[-2])))
 return rows

def main(src,lt):
 global sf,ss,lf,ls,macro
 sf,ss,sha=load_file(src)
 assert sha==EXPECTED
 _,digest,macro=vendor_deck(lt)
 assert digest==json.loads(Path('out/secondary_source.json').read_text())['lf_sha256']
 lf,ltmatrix=np.load('work/lt.npz').values()
 order=[0,1,3,2];ls=ltmatrix[:,order][:,:,order]
 with Pool(int(os.environ.get('ISN_PROCESSES',3))) as pool:
  for name,worker,args in [('low',low,['D4','D2']),('parts',rework,['D4','D2']),
                          ('corners',sweep,[(k,a)for k in ['D4','D2'] for a in ('factory','external')])]:
   write(name,[r for blk in pool.map(worker,args)for r in blk]);print(name,'done',flush=True)
  merged={'cm':[],'dm':[]}
  for key,data_ in pool.map(normal,['cm_D4','cm_D2','cm_S4','cm_S2','dm_D4','dm_D2']):merged[key].extend(data_)
  for key,values in merged.items():write(key,values)
if __name__=='__main__':main(*sys.argv[1:3])
