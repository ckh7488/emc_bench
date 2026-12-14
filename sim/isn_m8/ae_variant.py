"""Hypothesis only. Extra ground paths are not in the KiCad design or BOM."""
from scenarios import *
def review(file):
 f0,s0,sha=load_file(file);assert sha==EXPECTED
 f=np.unique(np.r_[150000:501000:1000,500000:30000001:50000,31000000:80000001:1000000]);s=interp(f0,s0,f)
 curves=[];rows=[]
 for key in ('D4','D2'):
  pair=int(key[-1]);jw=2j*np.pi*f
  nominal=Board('net/cm_'+key+'.cir').run(f,s)
  extra='\n'.join(f'Rcheck{i} a{i} trial{i} 1800\nCcheck{i} trial{i} 0 10n'for i in range(8))+'\n.control'
  src=Path('net/cm_'+key+'.cir').read_text()
  tmp=Path('work/extra_check.cir')
  tmp.write_text(src.replace('.control',extra))
  option=Board(tmp).run(f,s)
  bob=75/pair+1/(jw*1e-9)
  for tag,ans,load in [('baseline',nominal,25.),('rc',nominal,bob),('rc_damped',option,bob),('baseline_damped',option,25.)]:
   z,h=change_ae(ans,f,load)
   outside=(f<=30e6)&((abs(z)<130)|(abs(z)>170))
   rows.append(dict(mode=key,case=tag,Z150=abs(z[0]),lastZoutside_kHz=f[outside].max()/1000 if outside.any() else '',**metrics(key,f,z,h)))
   for j in range(351):
    curves.append(dict(mode=key,case=tag,kHz=f[j]/1000,ohm=abs(z[j]),deg=np.angle(z[j],deg=True),loss_dB=-db(h[j])))
 save('ae_variant.csv',rows);save('ae_lf_curves.csv',curves)
if __name__=='__main__':review(sys.argv[1])
