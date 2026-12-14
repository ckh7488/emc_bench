from trace_spectra import spectra
from pathlib import Path
import csv,json,re,hashlib,numpy as np
info=['EMC M2.0    openEMS 0.0.35','Diagnostic only. Last logged energy may precede end of run. Criterion -50 dB.','Case   recorded iteration   logged dB   status   capture ns   output current check at 30 MHz']
with open('openems.csv','w')as fo:
 w=csv.writer(fo);w.writerow(['boundary','case','cut','duration_ns','MHz','S21_est_dB','phase_deg','S11_abs','output_vi_residual','energy_converged'])
 for group in ['em_ok','em_pml']:
  for d in sorted(Path(group).iterdir()):
   if not d.is_dir():continue
   x=json.loads((d/'case.json').read_text());pcb=next(Path('KiCad').glob('**/'+x['board']))
   assert x['sha256']==hashlib.sha256(pcb.read_bytes()).hexdigest()
   log=(d/'solver.log').read_text()
   assert 'Speed:' in log and 'Time for ' in log and 'Unused primitive' not in log
   m=re.findall(r'Timestep:\s+(\d+).*?Energy:.*?\(\s*([-+\d. ]+)dB\)',log)[-1]
   dec=float(m[1].replace(' ',''))
   ok=dec<=-50 and 'Max. number of timesteps was reached' not in log
   for name in ['u0','u1','i0','i1']:
    a=np.loadtxt(d/name,comments='%')
    assert a.shape[0]>25 and np.isfinite(a).all() and np.max(abs(a[:,1]))>1.e-13
   for cut in [.75,.9,1.]:
    freq,s,phase,refl,err,ns=spectra(d,cut)
    assert np.isfinite([s,phase,refl,err]).all()
    for row in zip(freq,s,phase,refl,err):w.writerow(['MUR' if group=='em_ok'else 'PML6',d.name,cut,ns*cut,*row,int(ok)])
   info.append(f"{group}/{d.name}    {m[0]}    {dec:.2f}    {'DECAY_MET' if ok else 'NOT_CONVERGED'}    {ns:.4f}    {err[4]:.4g}")
Path('EM_status.txt').write_text('\n'.join(info)+'\n')
print(*info,sep='\n')
