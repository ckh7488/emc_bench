"""Change both shield loading components and measure their effect on all four modes.
Use the same 80 MHz lossy inductor models when replacing the test terminations."""
from choose import *
from suite import save

def shport(key,grid):
 t='shield_'+key
 make(t,mode=int(key[1]),src=key[0],grid=grid,trial_L=560,fitpart=(392,392,1500,1,1),trial_sh=(47,4.7))
 rows=(OUT/(t+'.cir')).read_text().split('.control')[0].splitlines()
 ps=[('port','0'),('pl11_1','pl11_2'),('c_C13','0')]
 txt=[a for a in rows if not re.match(r'^(Itest|RL11 |LL11 |CL11self |CC13 )',a)]
 txt+=[f'Rprobe{i} {x} {y} 100'for i,(x,y) in enumerate(ps) if i]
 names=['v('+x+(','+y if y!='0' else '')+')'for x,y in ps]+['v(receiver)']
 blocks=[]
 for i,(x,y) in enumerate(ps):
  fn=t+'.tmp';c=txt+[f'Iprobe {y} {x} dc 0 ac 1','.control','set numdgt=13','set wr_singlescale','set appendwrite']
  for start,stop in [(.15,.15)]+[(j,j+4) for j in range(1,81,5)]:
   for index in range(12,16):
    c+=[f'alter RskinL{index} = {models[560][-1]*math.sqrt(0.5e6*(start+stop))}']
   c+=[f'ac lin {int(stop-start+1)} {start}meg {stop}meg','wrdata '+fn+' '+' '.join(names),'destroy $curplot']
  c+=['quit','.endc','.end']
  (OUT/fn).unlink(missing_ok=True)
  (OUT/(t+'.cir')).write_text('\n'.join(c)+'\n')
  out=subprocess.run(['ngspice','-b',t+'.cir'],cwd=OUT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True).stdout.decode()
  assert not re.search(r'warning|error|singular|failed',out,re.I),out[:400]
  a=np.loadtxt(OUT/fn);blocks.append(a[:,1::2]+1j*a[:,2::2])
 z=np.stack(blocks,axis=2)
 assert z.shape==(81,4,3)
 return np.pad(z,((0,0),(0,0),(0,1))),a[:,0]
def study(grid):
 # Abracon AISC-1206 table. The SRF is used as a proxy for parallel C.
 models_sh={10:(.09,4000),22:(.12,2200),33:(.12,1800),39:(.12,1800),
            47:(.13,1500),56:(.14,1450),68:(.26,1200),82:(.21,1200),
            100:(.30,1100),120:(.30,1100),150:(.31,750),270:(.56,730)}
 results=[]
 for k in ['D4','D2','S4','S2']:
  z,f=shport(k,grid);s=2j*np.pi*f
  for l,c in itertools.product(models_sh,[1,2.2,3.3,4.7,5.6,6.8,8.2,10,12,15,18,22,27,33,39]):
   rd,srf=models_sh[l];pc=1/(l*1e-9*(2*np.pi*srf*1e6)**2)
   Y=np.column_stack([1/(rd+s*l*1e-9)+s*pc,s*c*1e-12])
   T=after(z,Y,[1,2],[0,3])
   Z=T[:,0,0];h=T[:,1,0]/Z;v=metrics(Z,h,f)
   results.append(dict(mode=k,nH=l,pF=c,min_30=v[0],max_30=v[1],min_ext=v[5],max_ext=v[6],Z80=abs(Z[-1]),phase80=np.angle(Z[-1],deg=True),loss80=-v[13]))
 save('shield.csv',results)
if __name__=='__main__':study(sys.argv[1])
