"""Export circuit results, and compare with the prior BOM on the same copper."""
from stress import *
def same_copper(path):
 f0,s0,sha=load_file(path);assert sha==EXPECTED
 f=grid(f0,True);s=interp(f0,s0,f)
 for k in modes:
  make('previous',mode=int(k[1]),src=k[0],step=50,trial_L=560,fitpart=(392,392,1500,1,1))
  for tag,values in [('raw',s),('old',estimate(f))]:
   b=Board('work/previous.cir')
   a=b.run(f,values)
   np.savez('work/m6_'+tag+'_cm_'+k+'.npz',f=f,a=a)
def report():
 summary=[];curves=[];pairs=[];extras=[]
 for tag in ('m6_old','m6_raw','raw','old','balanced','passive','floating'):
  for k in modes:
   prefix=Path('work')/(tag+'_cm_'+k+'.npz')
   if k[0]=='S'and tag in ('passive','balanced','floating'):continue
   f,a=np.load(prefix).values();z,h=cm(a);mag=abs(z)
   row=dict(model=tag,mode=k,**metrics(k,f,z,h))
   for m in (30,80):
    i=np.flatnonzero(f==m*1e6)[0]
    row['phase'+str(m)]=np.angle(z[i],deg=True)
    row['loss'+str(m)]=-db(h[i])
    if a.shape[1]>2:row['to_AE_'+str(m)]=db(a[i,2,0]/z[i])
   outside=np.where(((mag<130)|(mag>170))&(f<=30e6))[0]
   row['first_out_MHz']=f[outside[0]]/1e6 if len(outside) else ''
   summary.append(row)
   if tag in ('m6_old','m6_raw','raw'):
    j=f<=30e6
    for cap in (0,.5,1,2,3,4,5,6,7,8,10):
     zz=1/(1/z+2j*np.pi*f*cap*1e-12)
     extras.append(dict(model=tag,mode=k,extra_pF=cap,Z_min=min(abs(zz[j])),Z_max=max(abs(zz[j])),Z30=abs(zz[f==30e6][0]),Z80=abs(zz[f==80e6][0])))
    for t in np.where((f<=80e6)&((np.mod(f,250000)==0)|(f==150000)))[0]:
     curves.append(dict(model=tag,mode=k,MHz=f[t]/1e6,z_real=z[t].real,z_imag=z[t].imag,h_real=h[t].real,h_imag=h[t].imag))
   if tag in ('raw','old','passive','balanced'):
    f,a=np.load('work/'+tag+'_dm_'+k+'.npz').values()
    ins,refl,leak=dm(a);n=int(k[1])
    for i in range(n):
     near=2*(a[:,1:9:2,i]-a[:,2:9:2,i])
     far=2*(a[:,9:17:2,i]-a[:,10:17:2,i])
     nxt=np.delete(near,i,axis=1);fxt=np.delete(far,i,axis=1)
     for high in (30,80,100):
      sel=f<=high*1e6
      pairs.append(dict(model=tag,mode=k,driven_pair=i+1,high_MHz=high,through_min_dB=min(db(ins[sel,i])),reflection_max_dB=max(db(refl[sel,i])),NEXT_max_dB=db(nxt[sel]).max(),FEXT_max_dB=db(fxt[sel]).max(),sma_max_dB=max(db(leak[sel,i]))))
 save('summary.csv',summary);save('curves.csv',curves);save('differential.csv',pairs);save('extra_C.csv',extras)
if __name__=='__main__':
 if len(sys.argv)>1:same_copper(sys.argv[1])
 report()
