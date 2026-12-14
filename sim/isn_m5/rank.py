"""Rank physical fixed values on the reduced model, then revisit finalists in the unreduced circuit."""
from choose import *
def evaluate(grid,x):
 rows=[x]
 for m in (4,2):
  t=np.load(OUT/f'k{m}_{grid}.npz')
  f=t['f']/1e6;mask=f<=30;ref=f>=30
  z,h=calc(t['Z'],t['f'],x)
  zz=abs(z);db=20*np.log10(abs(h))
  mm=zz[:,mask].min(1);mx=zz[:,mask].max(1)
  phase=np.abs(np.angle(z[:,mask],deg=True)).max(1)
  slope=2*np.pi*30e-6*zz[:,mask][:,-1]*z[:,mask][:,-1].imag
  margin=np.minimum(mm-130,170-mx)
  rmin=zz[:,ref].min(1);rmax=zz[:,ref].max(1)
  depth=db[:,ref].min(1)
  err=np.max(abs(db[:,mask]+9.5424),axis=1)
  # Impedance headroom first, then avoid phase error/sensitivity, and bounds in the exploratory extension.
  cost=(np.maximum(0,9-margin)**2+.42*abs(phase)+np.maximum(0,phase-10)*.9+1.8*err+
      np.maximum(0,abs(slope)-.5)*6+.11*np.maximum(0,110-rmin)+.06*np.maximum(0,rmax-200)+
      .18*np.maximum(0,-depth-18)+np.maximum(0,-margin)*40)
  rows.append(np.stack([mm,mx,phase,slope,rmin,rmax,depth,err,cost],axis=1))
 score=rows[1][:,-1]*1.5+rows[2][:,-1]+np.abs(x[:,0]-x[:,1])*.006
 return np.column_stack([score,*rows])
def main(grid):
 R=[365,374,383,392,402,412,422]
 x=np.array(list(itertools.product(R,R,[470,560,680,820,1000,1500,2200,4700],[10,15,18,22,27,33,39,43,47,51,56,62,68],list(models))))
 # Reject combinations whose low-frequency pickoff alone misses the design window.
 x=x[((x[:,0]+x[:,1])>=742)&((x[:,0]+x[:,1])<=832)]
 r=np.concatenate([evaluate(grid,x[i:i+96])for i in range(0,len(x),96)])
 r=r[r[:,0].argsort()]
 chosen=np.flatnonzero((r[:,1:6]==[392,392,1500,56,1800]).all(1))
 subset=np.unique(np.r_[chosen,:20,[np.flatnonzero(r[:,5]==j)[0]for j in models],np.flatnonzero(r[:,1]==r[:,2])[:4]])
 cols=['min','max','phase','slope30','ref_min','ref_max','ref_Hmin','err','cost']
 np.savetxt('results/shortlist.csv',r[subset],fmt='%.5g',delimiter=',',comments='',header=','.join(['score','Ra','Rb','Rg','pF_each','nH']+[k+'_'+j for k in ('D4','D2')for j in cols]))
 print(len(x),'candidates',flush=True)
 np.save(OUT/'all.npy',r)
if __name__=='__main__':main(sys.argv[1])
