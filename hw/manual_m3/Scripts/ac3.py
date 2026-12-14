"""Run from the package root. All traces are calculations."""
from evalnet import *
from pathlib import Path
import csv,subprocess,json
out=Path('AC');out.mkdir(exist_ok=True)
def solve(rev,m):
 key=rev+'_'+(str(m)+'P' if m else 'SH')
 line=['* Coherent CM at the EUT, 1A AC. Choke branch is applied to resulting Y in Python.','Itest 0 port AC 1','Rdc port 0 1T','Cin port 0 25p','Cbus cm 0 6p']
 if m:
  for j in range(1,2*m+1):
   line.extend([f'Ct{j} port k{j} 100n',f'Re{j} k{j} u{j} .03',f'Le{j} u{j} v{j} 1.3n',f'Ra{j} v{j} n{j} 402'])
   if m==4:line.extend([f'Rb{j} n{j} tap{j} 402',f'Cm{j} n{j} 0 .30p'])
   line.append(f'Rsw{j} '+('tap' if m==4 else 'n')+str(j)+' cm .07')
  line+=['Ltrace cm b 30n','R6 b i .11','L6 i d '+('47n' if rev=='M3'else '120n'),'C6p b d .20p']
  if m==2:line+=['Rsel b j .07','Lsel j d 6n']
  line+=['R5 d e .45','L5 e rf '+('390n'if rev=='M3'else '120n'),'C5p d rf .20p']
 else:
  line+=['R57 port r 200','R58 port r 200','Rdcsh sh 0 1T','C10 r sh 100n','C11 sh cm 100n']
  if rev=='M3':line+=['Ltrace cm b 46n','R11 b e .45','L11 e rf 270n','C11p b rf .20p']
  else:line+=['Ltrace cm rf 46n']
 if rev=='M3':line.append('C12 rf 0 82p' if m else 'C13 rf 0 39p')
 line+=['Cout rf 0 2p','Rsource rf sel .07','Lsource sel out 6n','Rrx out 0 50','.control','set numdgt=12','set wr_vecnames','set wr_singlescale','ac lin 7986 150k 80meg','wrdata '+key+'.rawtxt real(v(port)) imag(v(port)) real(v(out)) imag(v(out))','quit','.endc','.end']
 p=out/(key+'.cir');p.write_text('\n'.join(line)+'\n')
 with p.with_suffix('.log').open('w') as fp:subprocess.run(['ngspice','-b',p.name],cwd=out,stdout=fp,stderr=subprocess.STDOUT,check=True)
 tmp=p.with_suffix('.rawtxt');F,R,I,O,P=np.loadtxt(tmp,skiprows=1).T;tmp.unlink()
 assert len(F)==7986 and F[-1]==80e6 and F[0]==150000
 f=F/1e6;z=R+1j*I;h=(O+1j*P)/z
 z=1/(1/z-1e-12)  # Remove DC reference used only for numerical stability
 if m:z=par(z,2*choke(f)/m+25)
 Z,H=net(rev,m,f,25)
 e1,e2=np.max(abs(z-Z)),np.max(abs(h-H))
 print(key,'ngspice + CM vs reduction. Max |dZ| ohm, |dH| V/V',e1,e2)
 assert e1<1e-6 and e2<1e-8
 return f,z,h
def summarize():
 dst={};idx=0
 with (out/'sweep.csv').open('w') as fp:
  table=csv.writer(fp);table.writerow('rev mode C_pF MHz absZ_ohm phase_deg output_dB pickup_phase_deg in_required_band in_window'.split())
  for m in (2,4,0):
   label=str(m) if m else 'S';dst[label]={}
   for rev in ('M2','M3'):
    f,z,h=solve(rev,m);k=f<=30;w=2*np.pi*f*1e-6
    y=1/z-1j*25*w
    def imp(c):return 1/(y+1j*w*c)
    a,b=limits(y[k],f[k]);a2,b2=limits(y[k],f[k],3,30)
    caplim=np.sqrt(np.maximum(0,1/130**2-y[k].real**2))/w[k]-y[k].imag/w[k]
    d=20*np.log10(abs(h));stat=dict(limits=[a,b],stress30=[a2,b2],pF_limit=caplim.min(),limit_MHz=f[k][np.argmin(caplim)],pickup=[min(d[k]),max(d[k])])
    stat['delta_20_25']=abs(imp(25)[k][-1])-abs(imp(20)[k][-1])
    stat['slope30at25']=(abs(imp(25.001)[k][-1])-abs(imp(24.999)[k][-1]))/.002
    if m:stat['simple25']=abs(simplified(m,f[k],25,rev)).min()
    stat['points']={}
    for c in (3,6,10,13,15,20,25,30,35,40):
     z=imp(c);small=abs(z[k]);err=np.where((small<130)|(small>170))[0]
     stat['points'][c]=[min(small),max(small),f[k][np.argmin(small)],None if len(err)==0 else f[err[0]]]
     for j in np.unique(np.r_[np.arange(0,len(f),10),np.where(f==np.rint(f))[0]]):
      table.writerow([rev,label,c,round(f[j],4),round(abs(z[j]),5),round(np.angle(z[j],deg=True),5),round(d[j],5),round(np.angle(h[j],deg=True),5),int(k[j]),int(130<=abs(z[j])<=170)])
    dst[label][rev]=stat
    print(rev,label,'3-25, 3-30, limit C, gain dB, slope, simple25',*[np.round(stat.get(x,np.nan),3)for x in ['limits','stress30','pF_limit','pickup','slope30at25','simple25']],flush=True)
    np.savez(out/(rev+'_'+label+'.npz'),f=f,y=y,h=h)
 (out/'bands.json').write_text(json.dumps(dst,indent=2))
if __name__=='__main__':summarize()
