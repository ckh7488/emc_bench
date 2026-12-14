"""Rebuild equivalent circuits with separate circuit nodes. This checks arithmetic, not the ferrite assumption."""
from validation import *
def check(k,src,style):
 p=scheme(style,k)
 f,Y=raw(k,src,p['gen'])
 w=2j*np.pi*f
 A=np.zeros((len(f),8,8),complex)
 def sh(x,y,g):
  A[:,x,x]+=g
  if y is None:return
  A[:,y,y]+=g
  A[:,x,y]-=g
  A[:,y,x]-=g
 A[:,:2,:2]=Y
 # rear terminals 0,1 ; preblocking node 2 ; EUT 3 ; load 4
 sh(1,None,1/25)
 sh(3,1,w*.02e-12)
 sh(3,None,w*p['Ci']*1e-12)
 sh(0,None,2*k/(p['Rm']+w*1.5e-9+1/(w*10e-9)))
 sh(0,7,1/.2);sh(7,2,1/4000+w*3e-12+1/(w*1.4e-3))
 if style=='tap':
  sh(3,2,1e3)
  # node 2 is deliberately coalesced with EUT below
  sh(3,5,w*2*k*100e-9)
  sh(5,6,1/p['Rt']+w*p['cb']*1e-12)
  sh(6,None,w*1.2e-12)
  sh(6,4,1/(.6+w*p['Ls']*1e-9))
  sh(4,None,1/50+w*3e-12)
  sh(3,2,-1e3)
  A[:,3,:]+=A[:,2,:];A[:,:,3]+=A[:,:,2]
  A[:,2,:]=0;A[:,:,2]=0;A[:,2,2]=1
 else:
  sh(2,None,2*k/(150+w*1.5e-9+1/(w*22e-9)))
  sh(3,5,1/(.1+w*40e-9))
  sh(5,2,1/4000+w*3e-12+1/(w*1.4e-3))
  sh(5,6,1/p['Rt']+w*p['cb']*1e-12)
  sh(6,4,1/(.35+w*p['Ls']*1e-9))
  sh(4,2,1/50+w*3e-12)
 inv=np.linalg.inv(A)
 z=inv[:,3,3]
 h=(inv[:,4,3]-(inv[:,2,3] if style=='sense' else 0))/z
 A[:,3,3]+=1/150
 inv=np.linalg.inv(A)
 dec=-db(inv[:,3,1]/inv[:,1,1])
 _,z2,h2,dec2=analysis(k,src,**p)
 err=[max(abs(a-b))for a,b in [(z,z2),(h,h2),(dec,dec2)]]
 assert max(err)<1e-6,err
 return dict(style=style,model=src,pairs=k,n=len(f),max_Z_ohm=err[0],max_gain_abs=err[1],max_dec_dB=err[2])
def holdout(k,src,style):
 p=scheme(style,k)
 rows=[]
 for name,kw in [('nominal',{}),('larger_Ci',dict(Ci=13 if k==4 else 8)),('core_8pF',dict(C=8,C2=8)),('core_12pF',dict(C=12,C2=12)),('feed_0p15',dict(feed=.15)),('feed_0p10',dict(feed=.10)),('core_low_Rp',dict(Rp=1500,Rp2=1500)),('core_more_loss',dict(Rp=1000,Rp2=1000)),('added_Ci',dict(Ci=10 if k==4 else 7)),('combined',dict(C=6,C2=6,Ci=10 if k==4 else 7,feed=.08)),('no_blocker',dict(n=0))]:
  f,z,h,dec=analysis(k,src,**{**p,**kw})
  rows.append(dict(pairs=k,model=src,style=style,case=name,ph80=np.angle(z[-1],deg=True),Z80=abs(z[-1]),loss80=-db(h[-1]),**summarize(f,z,h,dec)))
 return rows
if __name__=='__main__':
 checks=[];ext=[]
 for k,src,style in product([4,2],['S4P','rev22a'],['tap','sense']):
  checks.append(check(k,src,style));ext+=holdout(k,src,style)
 csvout('checks',checks);csvout('extra',ext)
 print('independent nodal error',max(v['max_Z_ohm']for v in checks))
 for d in ext:
  if d['pairs']==4 and d['model']=='S4P':print(d['style'],d['case'],d['all4'],np.round([d['ph80'],d['Z80'],d['loss80'],d['iso30']],2))

