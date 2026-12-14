"""M1, M9 and passive damping. No changes to KiCad. Run from experiment root with S set."""
from quick import *
import sys
from old.m1_ac import make as oldmake
from old.m1_board import Board as Old
def csvout(name,rows):
 with open('out/'+name+'.csv','w')as file:
  t=csv.DictWriter(file,fieldnames=list(rows[0]))
  t.writeheader();t.writerows(rows)
def zap(r):
 q,n=re.subn(r'(?m)^C([1-8]) (.+) 100.0n$',r'C\1 \2 0.000001p',r)
 assert n==8
 return q
def circ(gen,m,disable=False,**kw):
 genold=gen=='M1'
 wd=Path.cwd()
 if genold:os.chdir('old')
 try:
  tag=gen+'_'+str(m)+('_no_tap'if disable else '')
  (oldmake if genold else make)(tag,mode=m,step=250,**kw)
  p=Path('work/'+tag+'.cir')
  if disable:p.write_text(zap(p.read_text()))
  return (Old if genold else Board)(p)
 finally:os.chdir(wd)
def curves(name,k,m,f,z,h):
 return [dict(prototype=name,pairs=k,model=m,MHz=float(t/1e6),ohm=abs(a),deg=np.angle(a,deg=True),loss_dB=-db(v)) for t,a,v in zip(f,z,h)]
def chk(z,h,f):
 lo=f<=30e6
 l=-db(h);v=abs(z);t=np.angle(z,deg=True)
 ok=(v>=np.where(lo,130,105))&(v<=np.where(lo,170,210))&(abs(t)<=20)&(abs(l-9.5)<=np.where(lo,1,2))
 return dict(first_out_MHz=min(f[~ok]/1e6,default=''),lo_ok=int(ok[lo].all()),hi_ok=int(ok[~lo].all()),zmin_lo=v[lo].min(),zmax_lo=v[lo].max(),abs_phase_lo=abs(t[lo]).max(),maxloss_lo=l[lo].max(),minloss_lo=l[lo].min(),zmin_hi=v[~lo].min(),zmax_hi=v[~lo].max(),abs_phase_hi=abs(t[~lo]).max(),maxloss_hi=l[~lo].max(),fpeak_hi=f[~lo][l[~lo].argmax()]/1e6,minloss_hi=l[~lo].min(),**{p+str(freq):fn[np.searchsorted(f,freq*1e6)] for freq in [30,37.15,70,80]for p,fn in [('Z',v),('ph',t),('dB',l)]})
def solve(job):
 gen,k,mod=job
 f=np.unique(np.r_[150000.:80000001:50000,150000.:501000:1000]);w=2j*np.pi*f
 s=loadsets(f)[mod]
 a=circ(gen,k,True).run(f,s)
 z,h=cm(a);g=(1/z).real
 b=circ(gen,k)
 rows=[];summary=[];bounds=[];cmpts=[]
 for j,t in enumerate(f/1e6):
  if t in [.15,1.5,10,20,30,37.15,40,50,60,65,70,75,80]:
   bounds.append(dict(prototype=gen,pairs=k,model=mod,MHz=t,open_pickup_Z=abs(z[j]),G_mS=g[j]*1e3,parallel_Z_ceiling=1/g[j],incl_power_bound=1/(g[j]+10**(-(10.5 if t<=30 else 11.5)/10)/50)))
 # Extract passive CM two-port with fixed 25 ohm termination removed.
 Y=np.linalg.inv(a[:,1:,:])
 Y[:,1,1]-=1/25
 np.savez_compressed(f'out/{gen}_{k}_{mod}_open.npz',f=f,Y=Y)
 def record(tag,z,h,savecurves=True):
  u=chk(z,h,f)
  summary.append(dict(prototype=tag,pairs=k,model=mod,**u))
  if savecurves:rows.extend(curves(tag,k,mod,f,z,h))
 orig=b.run(f,s)
 record(gen,*cm(orig))
 yy=np.linalg.inv(orig[:,1:,:])
 for j in np.searchsorted(f,[150e3,1.5e6,30e6,80e6]):
  cmpts.append(dict(board=gen,pairs=k,model=mod,MHz=f[j]/1e6,dB=-db(yy[j,0,1]/(yy[j,0,0]+1/150))))
 if gen=='M9':
  ports=[[('pl29_1','pl29_2')],[('pc12_1','0')],[('pc14_1','pc14_2')]]
  T=transfer(b,f,s,ports)
  for i,label in enumerate(('coil','ground','C14')):
   for r in [10,22,33,47,50,56,62,68,75,82,91,100,110,120,130,150,160,180,200,220,270,330,390,470,560,680,820,1000,1500,2200,3300,4700]:
    dy=np.zeros((len(f),3),complex)
    dy[:,i]=1/(r+w*.6e-9)+w*.05e-12
    z,h=compute(T,dy)
    record(label+str(r),z,h,(r in [68,100,150] and i==0)or (r==100 and i==1))
    if r==100 and i==0:
     t=Path('work/M9_'+str(k)+'.cir')
     p=Path(f'work/parallel_{k}_{mod}.cir')
     p.write_text(t.read_text().replace('.control','Rnew pl29_1 px 100\nLnew px pl29_2 0.60n\nCnew pl29_1 pl29_2 0.05p\n.control'))
     sel=np.searchsorted(f,np.array([.15,1,10,30,37.15,50,70,80])*1e6)
     aa,bb=cm(Board(p).run(f[sel],s[sel]))
     print(k,mod,'max change vs explicit net',max(abs(aa-z[sel])),max(abs(bb-h[sel])),flush=True)
     assert max(abs(aa-z[sel]))<1e-4 and max(abs(bb-h[sel]))<1e-6
 return (rows,summary,bounds,cmpts)
def grouped(gk):
 return [solve((*gk,mod)) for mod in ('S4P','rev22a')]
if __name__=='__main__':
 jobs=list(itertools.product(('M1','M9'),(4,2)))
 with Pool(4) as pool:
  x=[r for t in pool.map(grouped,jobs) for r in t]
 for idx,name in enumerate(['curves','summary','bound','isolation']):csvout(name,[a for t in x for a in t[idx]])

