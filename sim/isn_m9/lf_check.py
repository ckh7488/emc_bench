"""Independent dense LF verification by direct ngspice replay of the vendor macro."""
from second import vendor_deck,spice
from scenarios import change_ae
from stress import *
from testbench import *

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


def run(src,vendor):
 init(src)
 macro=vendor_deck(vendor)[2]
 rows=[]
 for k in ('D4','D2'):
  for option in ('open','linked'):
   b=build(k,'RJ',option)
   body=net_direct(k,macro,Path('work/model_'+str(os.getpid())+'.cir'))
   assert body.count('Rend aecm 0 25\n')==1
   for n in (0.9,1.,1.1):
    path=body.replace('Rend aecm 0 25\n',f'Rend aecm tail {75/int(k[1])}\nCpeer tail 0 {n}n\n')
    f,z,h=direct(path,'directlf',True)
    sets=loadsets(f)
    for name,s in sets.items():
     pred,ht=change_ae(b.run(f,s),f,75/int(k[1])+1/(2j*np.pi*f*n*1e-9))
     if name=='rev22a':
      assert abs(z[::50]-pred[::50]).max()<1e-4
      extra=dict(diff_ohm=max(abs(pred-z)),diff_dB=max(abs(db(h)-db(ht))))
      pred,ht=z,h
     else:extra={}
     rows.append(dict(mode=k,lf=option,peer_nF=n,model=name,Z150=abs(pred[0]),Zmin=abs(pred).min(),min_kHz=f[abs(pred).argmin()]/1e3,Zmax=abs(pred).max(),phase_abs=abs(np.angle(pred,deg=True)).max(),loss_lo=-db(ht).max(),loss_hi=-db(ht).min(),**extra))
   print(rows[-1],flush=True)
 save('lf_direct.csv',rows)
if __name__=='__main__':run(*sys.argv[1:])
