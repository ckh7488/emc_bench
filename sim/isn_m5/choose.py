"""Explore BOM values using a multiport reduction of the same ngspice circuit.
The final suite always solves the populated netlist again without this reduction."""
from board_ac import *
import re
models={680:(665,.139,37,1.50,.000610),820:(810,.135,41,1.60,.000810),1000:(975,.209,90,1.80,.00082),1200:(1215,.201,73,2,.00105),1500:(1515,.249,83,2.3,.00171),1800:(1825,.278,85,2.60,.00204),2200:(2200,.258,84,2.80,.00246)}
def ports(grid,m):
 t=f'k{m}_{grid}'
 make(t,mode=m,grid=grid)
 rows=(OUT/(t+'.cir')).read_text().split('.control')[0].splitlines()
 # 24 adjustable loads. Use 100 ohm test terminations, then subtract their shunt admittances.
 ps=[('port','0')]+[('pr%d_1'%j,'mR%d'%j)for j in [*range(1,17),60,61]]+[('pl%d_1'%j,'pl%d_2'%j)for j in range(12,16)]+[('c_C12','0'),('c_C14','0')]
 txt=[a for a in rows if not re.match(r'^(Itest|RR(?:[1-9]|1[0-6]|6[01]) |(?:Rdc|Rskin|Rpar|Cself)?L1[2-5] |CC1[24] )',a)]
 txt+=[f'Rprobe{i} {x} {y} 100'for i,(x,y) in enumerate(ps) if i]
 names=['v('+x+(','+y if y!='0' else '')+')'for x,y in ps]+['v(receiver)']
 blocks=[]
 for i,(x,y) in enumerate(ps):
  fn=t+'.tmp'
  c=txt+[f'Iprobe {y} {x} dc 0 ac 1','.control','set numdgt=13','set wr_singlescale','set appendwrite']
  for sweep in ('1 150k 150k','10 1meg 10meg','35 12meg 80meg'):
   c+=['ac lin '+sweep,'wrdata '+fn+' '+' '.join(names),'destroy $curplot']
  c+=['quit','.endc','.end']
  (OUT/fn).unlink(missing_ok=True)
  (OUT/(t+'.cir')).write_text('\n'.join(c)+'\n')
  out=subprocess.run(['ngspice','-b',t+'.cir'],cwd=OUT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True).stdout.decode()
  assert not re.search(r'warning|error|singular|failed',out,re.I),out[:400]
  a=np.loadtxt(OUT/fn);blocks.append(a[:,1::2]+1j*a[:,2::2])
 z=np.stack(blocks,axis=2)
 assert z.shape==(46,26,25) and np.max(abs(z[:,:25]-z[:,:25].transpose(0,2,1)))<.0001
 np.savez(OUT/(t+'.npz'),Z=z,f=a[:,0])
def calc(z,f,x):
 s=2j*np.pi*f[None,:]
 a,b,r,c,l=x.T
 Y=np.empty((len(a),len(f),24),complex)
 Y[:,:,:16:2]=1/a[:,None,None];Y[:,:,1:16:2]=1/b[:,None,None]
 Y[:,:,16:18]=1/r[:,None,None]
 L,C,R,dcr,k=np.array([models[j] for j in l]).T[:,:,None]
 Y[:,:,18:22]=(1/(dcr+1/(1/(k*np.sqrt(f)+s*L*1e-9)+1/(R+1/(s*C*1e-12)))))[:,:,None]
 Y[:,:,22:]=(c[:,None]*s*1e-12)[:,:,None]
 D=Y-.01
 T=z[None,:,1:-1,1:]*D[:,:,None,:]
 ix=np.arange(24);T[:,:,ix,ix]+=1
 i=np.linalg.solve(T,z[None,:,1:-1,0,None])[...,0]*D
 def pick(k):return z[None,:,k,0]-np.einsum("bfi,fi->bf",i,z[:,k,1:])
 Z=pick(0)
 return Z,pick(-1)/Z
def scan(grid):
 for m in (4,2):
  t=OUT/f'k{m}_{grid}.npz'
  if not t.exists():ports(grid,m)
  b=np.load(t);f=b['f']
  x=np.array([[365,365,1500,47,1800]])
  z,h=calc(b['Z'],f,x)
  _,ff,s=run('cross'+str(m),mode=m,grid=grid,step=250,fitpart=[365,365,1500,47,47])
  ii=np.searchsorted(ff,f/1e6-.0001)
  print('spot',m,np.max(abs(z-s[ii,1])),np.max(abs(h-s[ii,0]/s[ii,1])),flush=True)
if __name__=='__main__':scan(sys.argv[1])
