"""All results here are for hypothetical extensions, not for M1 / M9 bare boards."""
from models import *
from scipy.stats import qmc
from itertools import product
def csvout(name,rows):
 with open('out/'+name+'.csv','w')as file:
  t=csv.DictWriter(file,fieldnames=list(rows[0]))
  t.writeheader();t.writerows(rows)
def scheme(style,k):
 d=dict(design=style,Ci=7 if k==4 else 5)
 if style=='tap':d.update(gen='mid',Rt=105.5,rb=105.5,cb=18.8,Rm=220,Ls=270)
 else:d.update(gen='M9',Lp=40,Ls=230 if k==4 else 165,Rt=86.6 if k==4 else 68.1,rb=86.6 if k==4 else 68.1,cb=27 if k==4 else 33,Rm=330)
 return d
def summarize(f,z,h,dec):
 lo=f<=30e6
 l=-db(h);v=abs(z);t=abs(np.angle(z,deg=True))
 mean=lambda q:(q.min(axis=-1),q.max(axis=-1))
 pts=np.searchsorted(f,np.array([.15,1.5,30])*1e6)
 assert np.allclose(f[pts],np.array([.15,1.5,30])*1e6)
 a,b=mean(v[...,lo]);c,d=mean(v[...,~lo]);e,g=mean(l[...,lo]);i,j=mean(l[...,~lo]);p=t.max(axis=-1)
 decs=dec[...,pts]
 ok=((a>=130)&(b<=170)&(c>=105)&(d<=210)&(e>=8.5)&(g<=10.5)&(i>=7.5)&(j<=11.5)&(p<=20))
 reject=(decs>=np.array([35,55,55])).all(axis=-1)
 return dict(Zmin1=a,Zmax1=b,Zmin2=c,Zmax2=d,dBmin1=e,dBmax1=g,dBmin2=i,dBmax2=j,absPhase=p,iso015=decs[...,0],iso15=decs[...,1],iso30=decs[...,2],three=ok.astype(int),decouple=reject.astype(int),all4=(reject&ok).astype(int))
def variants(d,pts):
 # assumed ranges per input, uniform coverage. Not probability or vendor tolerances.
 a,b,c,e,g,h,i,j,k,l,m,n,o,p,q,r,s,t,u=[pts[:,v:v+1] for v in range(19)]
 tap=d['design']=='tap'
 x=d.copy()
 x.update(Ci=d['Ci']+a*1.5,C=3+b,Rp=4000+1500*c,L=1.4+.4*e,Co=3+g,feed=.025+.015*h,
  Rm=d['Rm']*(1+.01*i),Rx=50+j*.5,cb=d['cb']*(1+k*(.1/4.7 if tap else .01)),Rt=d['Rt']*(1+l*.001),rb=d['rb']*(1+l*.001),Ls=d['Ls']*(1+m*(.02 if tap else .08)),
  Ct=100+n*5,Cm=10+o*.5,cpad=1.2+p*.4)
 if not tap:x.update(Rd=150*(1+.01*n),Cd=22*(1+.05*p),Lp=40+q*20,C2=3+r,L2=1.4+.4*s,Rp2=4000+1500*t)
 return x
def verify():
 nom=[];data=[];var=[];edge=[];roll=[];sensitivity=[]
 for k,src,style in product([4,2],['S4P','rev22a'],['tap','sense']):
  params=scheme(style,k)
  head=dict(style=style,pairs=k,model=src)
  for ae in [25,150,'RC','short','open']:
   f,z,h,dec=analysis(k,src,ae=ae,**params)
   nom.append(dict(**head,ae=ae,**summarize(f,z,h,dec)))
   if ae==25:
    data.extend(dict(**head,MHz=t/1e6,ohm=abs(a),deg=np.angle(a,deg=True),loss_dB=-db(b),iso_dB=j)for t,a,b,j in zip(f,z,h,dec))
  for key,values in [('Ci',np.arange(1,20.01,.25)),('C',np.arange(1,14.01,.25)),('feed',np.arange(0,.201,.005)),('Ls',np.arange(50,601,5)),('Rp',np.arange(500,10001,250))]:
   ok=[]
   for v in values:
    y=summarize(*analysis(k,src,**{**params,key:v}))
    if y['all4']:ok.append(v)
    sensitivity.append(dict(**head,param=key,value=v,**y))
   edge.append(dict(**head,param=key,step=values[1]-values[0],first_ok=min(ok,default=''),last_ok=max(ok,default=''),n_ok=len(ok),sweep_lo=values[0],sweep_hi=values[-1]))
  # Spaced inputs for reproducibility; combinations explicitly include independent Ci, C, secondary L, receiver C extremes.
  pts=qmc.Sobol(d=19,seed=417,scramble=True).random_base2(8)*2-1
  extrema=np.zeros((128,19));extrema[:,[0,1,2,4,5,9,12]]=np.array(list(product([-1.,1.],repeat=7)))
  points2=qmc.Sobol(d=19,seed=718,scramble=True).random_base2(9)*2-1
  edges=np.zeros((1024,19));edges[:,[0,1,2,4,5,9,10,11,12,16]]=np.array(list(product([-1.,1.],repeat=10)))
  pts=np.vstack([pts,extrema,points2,edges])
  ans=[]
  for off in range(0,len(pts),32):
   d=variants(params,pts[off:off+32])
   arr=summarize(*analysis(k,src,ae=25,**d))
   for jj in range(32):
    ans.append(dict(**head,index=off+jj,**{('p'+str(j+1)):y for j,y in enumerate(pts[off+jj])},scenario='sobol' if off<256 or 384<=off<896 else 'corners',**{key:float(np.asarray(d[key]).reshape(-1)[jj]) if np.ndim(d[key]) else d[key] for key in ('Ci','C','Rp','L','Co','feed','Rm','Rx','cb','Rt','Ls','Cm')},**{key:v[jj]for key,v in arr.items()}))
  var+=ans
  roll.append(dict(**head,cases=len(ans),**{key:sum(a[key]for a in ans)for key in ('three','decouple','all4')},minZ1=min(a['Zmin1']for a in ans),maxZ1=max(a['Zmax1']for a in ans),minZ2=min(a['Zmin2']for a in ans),maxZ2=max(a['Zmax2']for a in ans),worstPhase=max(a['absPhase']for a in ans),lossLo1=min(a['dBmin1']for a in ans),lossHi1=max(a['dBmax1']for a in ans),lossLo2=min(a['dBmin2']for a in ans),lossHi2=max(a['dBmax2']for a in ans),isolation30=min(a['iso30']for a in ans)))
  print(list(head.values()),np.round(list(roll[-1].values())[3:],3),flush=True)
 for name,r in [('nominal',nom),('proposals',data),('tests',var),('summary_tests',roll),('boundary',edge),('sensitivity',sensitivity)]:csvout(name,r)
if __name__=='__main__':verify()

