"""Two independent insertions plus frequency-by-frequency ngspice replay at six anchor frequencies."""
from calculate import *
import subprocess
def legacy(net):
 stem=net.stem;dom,k=stem.split('_')
 text=net.read_text()
 # Restrict control statements to the frozen M8 data cards.
 tag=('nominal_'if dom=='cm'else'nom_p1_')+k
 return tag,text

def spice(name,txt):
 p=Path('work')/(name+'.cir');p.write_text(txt);d=p.with_suffix('.dat');d.unlink(missing_ok=True)
 r=subprocess.run(['ngspice','-b',p.name],cwd=p.parent,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=False)
 log=r.stdout.decode(errors='replace');p.with_suffix('.log').write_text(log)
 if r.returncode or not d.exists() or re.search('warning|error|singular|failed|aborted',log,re.I):raise RuntimeError(log[:980])
 m=np.loadtxt(d,ndmin=2)
 return m[:,0],m[:,1::2]+1j*m[:,2::2]
def acpoint(net,f,S):
 # At this one frequency a G stamp supplies Re(Y) V, an isolated
 # 1 nF capacitor and F stamp supply j Im(Y) V, using I(E)=-j w C V.
 adm=sy(S)
 cards=['.subckt cm_choke_2m2 a b c d']
 for j,src in enumerate('abcd'):
  cards.extend([f'E{j} x{j} 0 {src} 0 1',f'C{j} x{j} 0 1n'])
  for i,sink in enumerate('abcd'):
   v=adm[i,j]
   cards.extend([f'G{i}_{j} {sink} 0 {src} 0 {v.real:.16g}',f'F{i}_{j} {sink} 0 E{j} {-v.imag/(2*np.pi*f*1e-9):.16g}'])
 cards+=['.ends cm_choke_2m2']
 tag,data=legacy(net)
 wr=next(t for t in data.splitlines() if t.startswith('wrdata ')).replace(tag+'.dat','independent.dat')
 base=data[:data.index('.subckt')]+ '\n'.join(cards)+data.split('.ends cm_choke_2m2')[1].split('.control')[0]
 spec={line.split()[0]:float(line.split()[3])/1000 for line in data.splitlines() if line.startswith("RskinL")}
 assert len(spec)==12
 cmds=['.control','set numdgt=13','set wr_singlescale']+[f'alter {j} = {coef*np.sqrt(max(f,1e6)):.14g}' for j,coef in spec.items()]
 return spice('independent',base+'\n'+'\n'.join(cmds+[f'ac lin 1 {f:.15g} {f:.15g}',wr,'quit','.endc','.end','']))[1][0]
def check(path):
 f0,s0,sha=load_file(path)
 a=np.array([150000,2500000,10000000,30000000,80000000,100000000],float)
 f=np.unique(np.r_[a,f0[(f0>=a.min())&(f0<=a.max())][::14]])
 s=interp(f0,s0,f)
 outlist=[]
 for net in sorted(Path('net').glob('*.cir')):
  b=Board(net); c=Board(net,True)
  tag,txt=legacy(net)
  # Only the control statements of the local M8 export are used here.
  fref,r=spice(tag,txt)
  ix=np.unique(np.r_[np.linspace(0,len(fref)-1,101).round().astype(int),np.searchsorted(fref,a)])
  test=b.run(fref[ix],estimate(fref[ix]),True)
  base_err=abs(test[:,:,0]-r[ix]).max()
  v=b.run(f,s);w=c.run(f,s)
  y_err=abs(v-w).max()
  q=np.searchsorted(f,a)
  independent=np.array([acpoint(net,f[k],s[k])for k in q])
  sp_err=abs(independent-v[q,:,0]).max()
  bound=2e-7 if b.dm else 1e-4
  print(net.stem,len(ix),base_err,y_err,sp_err,flush=True)
  assert max(base_err,y_err,sp_err)<bound
  outlist.append(dict(path=net.stem,old_n=len(ix),old_error=base_err,wave_n=len(f),wave_error=y_err,new_spice_n=len(q),new_spice_error=sp_err))
 save('verification.csv',outlist)
if __name__=='__main__':check(sys.argv[1])
