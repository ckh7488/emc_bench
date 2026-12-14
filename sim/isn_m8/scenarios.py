"""Conditional checks beyond the component matrix. Every added C or K is an explicit assumption."""
from stress import *
def change_ae(ans,f,ae):
 # Remove 25 ohm shunt, then reconnect the new AE load via the exact nodal rank-one update.
 delta=1/ae-1/25
 alpha=delta*ans[:,2,0]/(1+delta*ans[:,2,1])
 a=ans[:,:,0]-alpha[:,None]*ans[:,:,1]
 return a[:,1],a[:,0]/a[:,1]
def run(source):
 f0,s0,sha=load_file(source);assert sha==EXPECTED
 rows=[];curves=[];p_limit=[];variants=[];isolation=[]
 for key in ('D4','D2'):
  f,a=np.load('work/raw_cm_'+key+'.npz').values()
  pair=int(key[-1])
  m=f<=30e6;w=2j*np.pi*f
  for tag,load in [('standard25',25.),('short',.001),('resistive150',150.),('open',1e9),('rc',75/pair+1/(w*1e-9))]:
   z,h=change_ae(a,f,load)
   if tag=='standard25':assert abs(z-cm(a)[0]).max()<1e-9
   bad=m&((abs(z)<130)|(abs(z)>170))
   rows.append(dict(mode=key,AE=tag,z150=abs(z[0]),phase150=np.angle(z[0],deg=True),lastZoutside_kHz=f[bad].max()/1000 if bad.any() else '',**metrics(key,f,z,h)))
   if tag in ('standard25','rc'):
    for k in np.where(f<=.5e6)[0]:
     curves.append(dict(mode=key,AE=tag,kHz=f[k]/1e3,ohm=abs(z[k]),deg=np.angle(z[k],deg=True)))
  # Dense nominal only, independent rank-one cross-check with direct terminal value
  z,h=change_ae(a,f,150.)
  sel=np.flatnonzero(np.isin(f,[.15e6,.5e6,3e6,30e6,80e6]))
  z2,h2=cm(fixture(key,ae=150).run(f[sel],interp(f0,s0,f[sel])))
  assert abs(z[sel]-z2).max()<1e-4 and abs(h[sel]-h2).max()<1e-6
  # Optional location/mutual-coupling sensitivities, not sourced component distributions.
  fp=np.unique(np.r_[150000,200000,500000:30000001:500000,32000000:80000001:2000000])
  sp=interp(f0,s0,fp)
  work=[('native',{}),('grid576',dict(grid='geo')),('grid720',dict(grid='med')),('receiver49',dict(output=49)),('receiver51',dict(output=51)),('return6nH',dict(return_L=6)),('pinOnly',dict(pin=1)),('switchOnly',dict(contact=.70)),('noExtraL',dict(alter={f'L{n}':.0001 for n in range(21,29)})),('noBridgeC',dict(alter={f'C{n}':.0001 for n in range(21,29)})),('noOutputC',dict(alter={'C12':.0001,'C14':.0001}))]
  for tag,kw in work:
   zz,hh=cm(fixture(key,**kw).run(fp,sp));variants.append(dict(mode=key,case=tag,**metrics(key,fp,zz,hh)))
  for tag,pairs in [('adjacent',[(22,23),(24,25),(26,27)]),('across',[(12,21),(13,23),(14,25),(15,27)])]:
   for k in (-.05,-.02,.02,.05):
    path=Path('work/coupled.cir')
    src=Path('net/cm_'+key+'.cir').read_text()
    extra='\n'.join(f'Kcheck{j} L{l} L{ll} {k}' for j,(l,ll)in enumerate(pairs))
    path.write_text(src.replace('.control',extra+'\n.control'))
    zz,hh=cm(Board(path,extra_pairs=len(pairs)).run(fp,sp));variants.append(dict(mode=key,case=tag+str(k),**metrics(key,fp,zz,hh)))
  # Coherent forward common-mode drive from the AE end, EUT shunt 150.
  vs=a[:,:,1]-a[:,:,0]*(a[:,1,1]/(150+a[:,1,0]))[:,None]
  for u in (.15,.5,1,5,10,20,30,50,80):
   j=np.where(f==u*1e6)[0][0]
   isolation.append(dict(mode=key,MHz=u,ae_to_eut_db=db(vs[j,1]/vs[j,2]),ae_to_rx_db=db(vs[j,0]/vs[j,2]),eut_to_ae_db=db(a[j,2,0]/a[j,1,0])))
 save('termination.csv',rows);save('lf.csv',curves);save('assumptions.csv',variants);save('ae_ratio.csv',isolation)
 f=np.array([30e6]);s=interp(f0,s0,f)
 for contact in (.2,.30,.40,.5,.60,.7):
  for pin in (.35,.5,.60,.65,.675,.70,.75,.80,.90,1.):
   for n in ('nominal','lot04','lot06','lot20','lot22'):
    ar={} if n=='nominal' else dict(trials())[n]
    z=cm(fixture('D4',pin=pin,contact=contact,**ar).run(f,s))[0][0]
    # Maximum additional shunt C to reach -20 degrees for this frequency and fixture.
    y=1/z;limit=(y.real*np.tan(np.deg2rad(20))-y.imag)/(2*np.pi*30e6)*1e12
    shift=geometry('D4');u=shift[1]+shift[2]
    p_limit.append(dict(pin_pF=pin,open_pF=contact,trial=n,Z30=abs(z),phase30_deg=np.angle(z,deg=True),additional_pF_to_minus20=limit,plate10_deg=np.angle(1/(y+2j*np.pi*30e6*1e-12*u),deg=True)))
 save('phase_boundary.csv',p_limit)
if __name__=='__main__':run(sys.argv[1])
