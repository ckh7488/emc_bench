"""Reusable measurement ports. 0.15–30 MHz is the design band. 30–80 MHz is diagnostic."""
from stress import *
from scenarios import change_ae
from multiprocessing import Pool
import os
def init(file):
 global source,alt
 f,s,h=load_file(file)
 assert h==EXPECTED
 source=f,s
 d=np.load('work/lt.npz');order=[0,1,3,2]
 alt=d['f'],d['s'][:,order][:,:,order]
def loadsets(f):
 return {'S4P':interp(*source,f),'rev22a':interp(*alt,f)}
def build(k,setup,lf,dm=False,**params):
 tag='model_'+str(os.getpid())
 kw=dict(presets(k))[setup].copy();kw.update(params)
 make(tag,mode=int(k[1]),src=k[0],step=250,dm=int(dm),lf=lf,**kw)
 return Board('work/'+tag+'.cir')
def responses(a,f,k):
 yield '25' if k[0]=='D' else 'shield',cm(a)
 if k[0]=='D':
  yield 'RC',change_ae(a,f,75/int(k[1])+1/(2j*np.pi*f*1e-9))
def full(k,f,z,h):
 m=metrics(k,f,z,h)
 q=(f>=30e6)&(f<=80e6); l=-db(h[q]); rf=f[q]*1e-6
 return dict(**m,Z150=abs(z[0]),ref_loss_peak=l.max(),ref_dip_MHz=rf[l.argmax()],ref_max_MHz=rf[np.argmax(abs(z[q]))],loss42_5=float(-db(h[np.argmin(abs(f-42.5e6))])))
def lowpt(mode,setup,lf,src,f,arr,extra):
 for load,(z,h) in responses(arr,f,mode):
  yield dict(mode=mode,setup=setup,lf=lf,model=src,load=load,**extra,**full(mode,f,z,h))
def nominal(args):
 k,tag,lf,dm=args
 b=build(k,tag,lf,dm)
 rows=[];data=[];waves=[]
 for name,(f,s) in grids.items():
  a=b.run(f,s)
  meta=dict(model=name,mode=k,setup=tag,lf=lf)
  if not dm:
   rows.extend(lowpt(k,tag,lf,name,f,a,{}))
   if tag in ('RJ','RJ_1pF') and lf in ('linked','open'):
    for load,(z,h) in responses(a,f,k):
     for i in np.where((f<=80e6)&(np.mod(f,50000)==0))[0]:
      waves.append(dict(**meta,load=load,MHz=f[i]/1e6,z_real=z[i].real,z_imag=z[i].imag,ohm=abs(z[i]),deg=np.angle(z[i],deg=True),loss_dB=-db(h[i])))
  else:
   th,rf,rx=dm_signal(a);n=int(k[1])
   for i in range(n):
    near=2*(a[:,1:9:2,i]-a[:,2:9:2,i])
    far=2*(a[:,9:17:2,i]-a[:,10:17:2,i])
    conv=a[:,9:17:2,i]+a[:,10:17:2,i]
    for top in (30,100):
     q=f<=top*1e6
     data.append(dict(**meta,pair=i+1,top_MHz=top,max_IL=-db(th[q,i]).min(),min_RL=-db(rf[q,i]).max(),
       NEXT_dB=db(np.delete(near[q],i,axis=1)).max(),FEXT_dB=db(np.delete(far[q],i,axis=1)).max(),
       far_common_dB=db(conv[q]).max(),RF_feed_dB=db(rx[q,i]).max()))
 return rows,data,waves
dm_signal=dm
def nominal_sweep(file,workers=5):
 global grids
 init(file)
 f=grid(source[0],True);f=np.unique(np.r_[f,150000:501000:1000])
 grids={name:(f,t)for name,t in loadsets(f).items()}
 states=[('RJ','open'),('RJ','linked'),('RJ_1pF','open'),('RJ_1pF','linked'),('TB','omit')]
 jobs=[(k,t,l,False)for k in modes for t,l in states]+[(k,'RJ',l,True)for k in ('D4','D2')for l in ('open','linked','omit')]+[(k,'TB','omit',True)for k in ('D4','D2')]
 res=[[],[],[]]
 with Pool(workers)as p:
  for j,block in enumerate(p.imap(nominal,jobs)):
   print(j+1,jobs[j],flush=True)
   for a,b in zip(res,block):a.extend(b)
 for name,rows in zip(['performance','differential','curves'],res):save(name+'.csv',rows)
if __name__=='__main__':nominal_sweep(sys.argv[1],int(os.environ.get('ISN_PROCESSES',5)))
