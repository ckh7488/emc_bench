"""AC shunts at the midpoint of the two existing pairs of chokes. Nominal connection only, no new pad C."""
from compare import *
def body(k,R=470,dm=False):
 b=circ('M9',k,True,dm=int(dm))
 net='M9_'+str(k)+'_no_tap.cir'
 t=Path('work/'+net).read_text()
 lines=[]
 for i in range(8):
  lines.extend([f'Rmid{i} pl{i//2+1}_{i%2+2} rmp{i} {R}',f'Lmid{i} rmp{i} lmp{i} 1.5n',f'Cmid{i} lmp{i} 0 10n'])
 name=f'work/mid{k}_{R}_{int(dm)}.cir'
 Path(name).write_text(t.replace('.control','\n'.join(lines)+'\n.control'))
 return Board(name)
def task(k,dm=False):
 if dm:
  f=np.unique(np.r_[150000.:100000001:100000,100000000,30000000])
 else:f=np.unique(np.r_[150000.:80000001:50000,150000.:501000:1000])
 vb=body(k,470,dm=dm)
 for mod,s in loadsets(f).items():
  a=vb.run(f,s)
  if dm:
   far,near,_=dm_signal(a)
   print(k,mod,'rear only IL, RL',-db(far[:,:k]).min(),-db(near[:,:k]).max(),flush=True)
  else:
   Y=np.linalg.inv(a[:,1:,:])
   Y[:,1,1]-=1/25
   np.savez_compressed(f'out/mid_{k}_{mod}_open.npz',f=f,Y=Y)
if __name__=='__main__':
 for k in [4,2]:task(k)
 for k in [4,2]:task(k,True)

