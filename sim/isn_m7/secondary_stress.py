from stress import *
def run_secondary():
 f,s=np.load('work/lt.npz').values()
 order=[0,1,3,2];s=s[:,order][:,:,order]
 rows=[]
 for k in ('D2','D4'):
  for tag,kw in list(presets(k))[::4]:
   # Sweep the low and high edges where the secondary circuit has the least margin.
   take=np.array([0,1,3,7,17,37,97,197,297,397,497,557,577,587,593,595,597,997,1597])
   for name,args in trials():
    make('second',mode=int(k[1]),src=k[0],step=250,**kw,**args)
    b=Board('work/second.cir');z,h=cm(b.run(f[take],s[take]))
    rows.append(dict(mode=k,setup=tag,trial=name,**metrics(k,f[take],z,h)))
   selected=[r for r in rows if r['mode']==k and r['setup']==tag]
   n1=min(selected,key=lambda r:r['plate10_min'])['trial']
   n2=max(selected,key=lambda r:r['plate10_max'])['trial']
   for name in sorted({n1,n2}):
    make('second',mode=int(k[1]),src=k[0],step=250,**kw,**dict(trials())[name])
    b=Board('work/second.cir');ix=np.r_[0:598,607:1597:20,1597];z,h=cm(b.run(f[ix],s[ix]))
    r=dict(mode=k,setup=tag,trial=name,**metrics(k,f[ix],z,h));rows.append(r)
    print(k,tag,name,r['plate10_min'],r['plate10_max'],flush=True)
   save('secondary_stress.csv',rows)
if __name__=='__main__':run_secondary()
