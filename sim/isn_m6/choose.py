"""Explore BOM values using a multiport reduction of the same ngspice circuit.
The final suite always solves the populated netlist again without this reduction."""
from board_ac import *
import re
def ports(grid,m):
 t=f'k{m}_{grid}'
 make(t,mode=m,grid=grid,trial_sh=(47,4.7))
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
def after(z,Y,idx,keep):
 a=z[:,idx,:][:,:,idx]
 b=z[:,idx,:][:,:,keep]
 c=z[:,keep,:][:,:,idx]
 d=z[:,keep,:][:,:,keep]
 dy=Y-.01
 return d-(c*dy[:,None,:])@np.linalg.solve(a*dy[:,None,:]+np.eye(len(idx)),b)
def evaluate(z,f,ra,rb,l,rl,rg,cap):
 s=2j*np.pi*f;idx=list(range(1,17))+list(range(19,23))
 Y=np.empty((len(f),20),complex);Y[:,0:16:2]=1/ra; Y[:,1:16:2]=1/rb
 L,C,R,dcr,k=models[l]
 vv=1/(dcr+1/(1/(k*np.sqrt(f)+s*L*1e-9)+1/(R+1/(s*C*1e-12))))
 if rl:vv+=1/rl
 Y[:,16:]=vv[:,None]
 u=after(z,Y,idx,[0,17,18,23,24,25])
 def reduce(z,dy):
  # ports 1/2 both shunted by dy. remove both, new 0, former 3..N
  keep=[0]+list(range(3,z.shape[-1]));D=z[...,keep,:][...,keep];t=z[...,keep,1:3];r=z[...,1:3,:][...,keep]
  a=1+dy*z[...,1,1];b=dy*z[...,1,2];c=dy*z[...,2,1];d=1+dy*z[...,2,2]
  g=dy/(a*d-b*c)
  return D-g[...,None,None]*(t[...,0:1]*(d[...,None,None]*r[...,0:1,:]-b[...,None,None]*r[...,1:2,:])+t[...,1:2]*(a[...,None,None]*r[...,1:2,:]-c[...,None,None]*r[...,0:1,:]))
 zG=reduce(u[None],(1/rg[:,None]-.01))
 zC=reduce(zG[None],cap[:,None,None]*s*1e-12-.01)
 zz=zC[...,0,0];h=zC[...,1,0]/zz
 return zz,h
def metrics(z,h,f):
 Z=abs(z); H=20*np.log10(abs(h)); P=np.abs(np.angle(z,deg=True));lo=f<=30e6;hi=f>=30e6
 def diag(x,m):return [x[...,m].min(-1),x[...,m].max(-1)]
 ZZ=1/(1/z+(2j*np.pi*f*5e-12))
 return np.stack([*diag(Z,lo),P[...,lo].max(-1),*diag(H,lo),*diag(Z,hi),*diag(H,hi),P[...,hi].max(-1),abs(ZZ[...,lo]).min(-1),abs(ZZ[...,lo]).max(-1),np.ptp(H[...,hi],axis=-1),H[...,-1],Z[...,-1]],-1)

def sweep_values(grid='fin',resistor_test=False):
 # Reference choices are separate from the only populated BOM.
 for m in [4,2]:
  ports(grid,m)
 ze=[]
 for m in [4,2]:
  ar=np.load(OUT/f'k{m}_{grid}.npz')
  ze.append((np.pad(ar['Z'],((0,0),(0,0),(0,1))),ar['f']))
 gvals=np.array([560,680,750,820,910,1000,1100,1200,1300,1500,1600,1800,2000,2200,2400,2700,3000,3300,3900,4700,5600,6800,8200,10000])
 cvals=np.array([0.,0.5,1.,1.5,2.2,2.7,3.3,3.9,4.7,5.6,6.8,8.2,9.1,10.,11.,12.,13.,14.,15.,16.,18.,20.,22.,24.,27.])
 rows=[]
 ra_values=[348,357,365,374,383,392,402,412,422,432,442]
 rb_values=[324,340,348,357,365,374,383,392,402,412,422,432,442,453,464]
 total=0
 for L in (330,390,470,560,620,680,750,820,910,1000,1200,1300):
  for ra,rb,rl in itertools.product(ra_values,rb_values,([1000,3300,6800] if resistor_test else [0])):
   if not 728<=ra+rb<=840:continue
   if resistor_test and (ra!=rb or ra not in (365,374,383,392,402,412)):continue
   raw=[metrics(*evaluate(z,f,ra,rb,L,rl,gvals,cvals),f) for z,f in ze]
   ok=np.ones((len(cvals),len(gvals)),bool)
   total+=ok.size
   for t in raw: ok&=(t[:,:,0]>=130)&(t[:,:,1]<=170)&(t[:,:,2]<22)&(t[:,:,5]>=100)&(t[:,:,6]<220)&(t[:,:,7]>-16)
   j,i=np.where(ok)
   if len(i):rows.append(np.column_stack([np.full(len(i),p)for p in (L,ra,rb,rl)]+[gvals[i],cvals[j]]+[t[j,i]for t in raw]))
  print('searched',L,total,flush=True)
 return np.concatenate(rows),total
if __name__=='__main__':
 for rl in [False,True]:
  rows,total=sweep_values(sys.argv[1],rl)
  np.savez(OUT/('search_'+sys.argv[1]+str(int(rl))+'.npz'),rows=rows,n=total)
