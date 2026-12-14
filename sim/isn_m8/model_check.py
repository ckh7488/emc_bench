"""M8 model comparison. Freeze KiCad and BOM. Read original vendor files locally."""
from second import vendor_deck,spice
from scenarios import change_ae
from stress import *
from multiprocessing import Pool
import os

def net_direct(key,model,path=None):
 # Schematic arguments on every X are pads 1,4,2,3. Actual .asy matches
 # pads 1,4,3,2 to arguments 1,2,3,4. Use the macro directly in ngspice.
 orig=(path or Path('net')/('cm_'+key+'.cir')).read_text().split('.control')[0]
 assert len(re.findall(r'^XL\d+ ',orig,re.M))==8
 for name in re.findall(r'^XL(\d+) ',orig,re.M):
  assert f'XL{name} pl{name}_1 pl{name}_4 pl{name}_2 pl{name}_3 cm_choke_2m2' in orig
 body=model.replace('.subckt part 1 2 3 4','.subckt cm_choke_2m2 1 2 4 3').replace('.ends part','.ends cm_choke_2m2')
 return orig.split('.subckt cm_choke_2m2')[0]+body+orig.split('.ends cm_choke_2m2')[1]

def direct(body,tag,low=False):
 ctrl=['.control','set numdgt=13','set wr_singlescale','set appendwrite']
 coef={x.split()[0]:float(x.split()[3])/1000 for x in body.splitlines() if x.startswith('RskinL')}
 for fr in ([150000.] if low else [150000.,200000.,1e6,2.5e6,10e6,20e6,30e6,50e6,61.65e6,80e6,100e6]):
  ctrl.extend(f'alter {part} = {k*np.sqrt(max(fr,1e6)):.15g}'for part,k in coef.items())
  ctrl.extend(['ac lin 351 150k 500k' if low else f'ac lin 1 {fr:g} {fr:g}',
               'wrdata '+tag+'.dat real(v(port)) imag(v(port)) real(v(receiver)) imag(v(receiver))','destroy $curplot'])
 f,x=spice(tag,body+'\n'+'\n'.join(ctrl+['quit','.endc','.end','']))
 return f,x[:,0],x[:,1]/x[:,0]

def dec(k,f,z,h):
 ki=(f>=30e6)&(f<=80e6)
 return dict(**metrics(k,f,z,h),Z150=abs(z[0]),angle150=np.angle(z[0],deg=True),peak_MHz=f[ki][abs(z[ki]).argmax()]/1e6,
             Zreal30=z[f==30e6][0].real,Zimag30=z[f==30e6][0].imag)
def do_mode(k):
 f0,s0,_=load_file(SFILE)
 f,s=np.load('work/lt.npz').values()
 order=[0,1,3,2];s=s[:,order][:,:,order]
 b=Board('net/cm_'+k+'.cir')
 alt=b.run(f,s)
 raw=b.run(f,interp(f0,s0,f))
 rows=[];curves=[];lf=[];tests=[];rc=[];wave=[]
 for tag,ans in [('S4P',raw),('rev22a',alt)]:
  z,h=cm(ans)
  rows.append(dict(model=tag,mode=k,**dec(k,f,z,h)))
  for ff,zz,hh in zip(f,z,h):
   curves.append(dict(model=tag,mode=k,MHz=ff/1e6,ohm=abs(zz),deg=np.angle(zz,deg=True),loss_dB=-db(hh),real=zz.real,imag=zz.imag))
  if tag=='S4P': continue
  model=vendor_deck(VFILE)[2]
  base=net_direct(k,model)
  fd,zd,hd=direct(base,'direct'+k)
  ix=np.searchsorted(f,fd);assert np.array_equal(f[ix],fd)
  for i,j in enumerate(ix):
   wave.append(dict(mode=k,MHz=f[j]/1e6,via_matrix_ohm=abs(z[j]),direct_ohm=abs(zd[i]),abs_error_ohm=abs(z[j]-zd[i]),phase_error_deg=np.angle(z[j]/zd[i],deg=True),loss_error_dB=db(h[j]/hd[i])))
  assert max(abs(zd-z[ix]))<1e-4 and max(abs(hd-h[ix]))<1e-6
  if k[0]=='S':continue
  # Same low-frequency grid. Use the original vendor model directly without 50 kHz interpolation.
  fl=np.arange(150000,500001,1000,dtype=float)
  fraw=interp(f0,s0,fl)
  pair=int(k[1])
  for damp in (False,True):
   extra=''.join(f'Rcheck{j} a{j} test{j} 1800\nCcheck{j} test{j} 0 10n\n'for j in range(8))if damp else ''
   if damp:
    tmp=Path('work/variant_ae_'+k+'.cir')
    tmp.write_text(Path('net/cm_'+k+'.cir').read_text().replace('.control',extra+'.control'))
    ac=Board(tmp)
   else:ac=b
   rawlow=ac.run(fl,fraw)
   for ae in (False,True):
    case=('rc'if ae else 'baseline')+('_damped'if damp else '')
    load=75/pair+1/(2j*np.pi*fl*1e-9) if ae else 25.
    zz,hh=change_ae(rawlow,fl,load)
    body=base+extra
    assert body.count('Rend aecm 0 25\n')==1
    if ae:body=body.replace('Rend aecm 0 25\n',f'Rend aecm ret {75/pair}\nCend ret 0 1n\n')
    fi,zi,hi=direct(body,'lf_'+k+'_'+case,True)
    assert np.array_equal(fl,fi)
    if not damp:
     zu,hu=change_ae(alt[:8],f[:8],75/pair+1/(2j*np.pi*f[:8]*1e-9) if ae else 25.)
     assert abs(zi[::50]-zu).max()<1e-4
    for src,values,transfer in [('S4P',zz,hh),('rev22a',zi,hi)]:
     bad=(abs(values)<130)|(abs(values)>170)
     rc.append(dict(model=src,mode=k,case=case,Z150=abs(values[0]),phase150=np.angle(values[0],deg=True),min_ohm=abs(values).min(),max_ohm=abs(values).max(),phase_abs_max=abs(np.angle(values,deg=True)).max(),first_outside_kHz=fl[bad][0]/1000 if bad.any() else '',last_outside_kHz=fl[bad][-1]/1000 if bad.any() else '',outside_count=bad.sum()))
     lf.extend(dict(model=src,mode=k,case=case,kHz=j/1e3,ohm=abs(t),deg=np.angle(t,deg=True),loss_dB=-db(y))for j,t,y in zip(fl,values,transfer))
 if k[0]=='D':
  # Diagnostic only. Remove admittance to reference, preserving relative currents.
  inds=np.where(np.isin(f,[150000,1e6,10e6,20e6,30e6,50e6,80e6]))[0]
  raw_s=interp(f0,s0,f[inds])
  for variant,ss in [('S4P',raw_s),('projected_S4P',project(raw_s)),('rev22a',s[inds])]:
   z,h=cm(b.run(f[inds],ss));GG=sy(ss).sum((1,2))
   for fr,z1,h1,g in zip(f[inds],z,h,GG):
    tests.append(dict(mode=k,model=variant,MHz=fr/1e6,shorted_terminals_uS_real=1e6*g.real,shorted_terminals_uS_imag=1e6*g.imag,equiv_shunt_pF=g.imag/(2*np.pi*fr*1e-12),Zmag=abs(z1),Zphase=np.angle(z1,deg=True),loss_dB=-db(h1)))
 print(k,'direct max error',max(r['abs_error_ohm']for r in wave),flush=True)
 return rows,curves,rc,lf,wave,tests

def run(src,vendor):
 global SFILE,VFILE
 SFILE=src;VFILE=vendor
 assert load_file(src)[2]==EXPECTED
 assert vendor_deck(vendor)[1]==json.loads((out/'secondary_source.json').read_text())['lf_sha256']
 with Pool(min(4,int(os.getenv('ISN_PROCESSES','3'))))as pool:allrows=pool.map(do_mode,modes)
 for file,series in zip(['paired','paired_curves','paired_ae','paired_ae_curves','direct_spice','reference_diagnostic'],zip(*allrows)):
  save(file+'.csv',[r for group in series for r in group])
if __name__=='__main__':run(sys.argv[1],sys.argv[2])
