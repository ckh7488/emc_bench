"""Whole-board comparisons and deliberate corner tests. Run from sim/isn_m4."""
from board_ac import *
from evalnet import limits
D=Path('results');D.mkdir(exist_ok=True)
def save(filename,items):
 names=list(dict.fromkeys(k for a in items for k in a))
 with (D/filename).open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=names);w.writeheader()
  for a in items:w.writerow({k:round(float(x),7)if isinstance(x,float)else x for k,x in a.items()})
def suite(group):
 rows=[];curves=[];mesh=[];traces={}
 def sweep(name,m,source='D',**kw):
  data,f,s=run(name,mode=m,src=source,**kw)
  info=dict(**data,mode=m,output=source)
  if not kw.get('dm'):
   band=f<=30.0000001
   z=s[:,1];ht=s[:,0]/z;Y=1/z
   for high in [0,5,10,15]:
    lo,hi=limits(Y[band],f[band],0,high)
    info['margin_extra_%dpF'%high]=min(lo-130,170-hi)
   info['slope30_ohm_pF']=2*np.pi*30e-6*abs(z[band][-1])*z[band][-1].imag
   info['H30to80_min_dB']=min(20*np.log10(abs(ht[(f>=30)&(f<=80)])))
   info['H30to80_max_dB']=max(20*np.log10(abs(ht[(f>=30)&(f<=80)])))
   if name.startswith('nominal') or name.startswith('base_'):
    for j in range(0,len(f),1 if kw.get('step')==250 else 5):
     curves.append(dict(name=name,MHz=f[j],Z_real=z[j].real,Z_imag=z[j].imag,H_real=ht[j].real,H_imag=ht[j].imag))
   traces[name]=(f,z,ht)
  rows.append(info)
 def states():
  return [(4,'D'),(2,'D'),(4,'S'),(2,'S')]
 if group=='compare':
  for m,s in states():
   for grid in ['base','lo','hi']:
    sweep(grid+'_'+s+str(m),m,s,old=grid=='base',grid=grid,step=50)
  save('baseline.csv',rows);save('m3_curves.csv',curves)
 elif group=='cases':
  for m,s in states():
   for key,c in [
    ('cm_short',dict(ae=0)),('cm_open',dict(ae=1e9)),('plate10_extra',dict(plate=1)),
    ('terminal',dict(rj=False)),('low_caps',dict(pin=.2,contact=.15)),('high_caps',dict(pin=1,contact=.7)),
    ('trace_low',dict(cscale=.85,lscale=.8,output=49)),('trace_high',dict(cscale=1.15,lscale=1.2,output=51)),
    ('coupled_high',dict(cond=.6,pin=1,contact=.7,plate=1,cscale=1.15,lscale=1.2,output=51)),
    ('coupled_low',dict(cond=1.4,pin=.2,contact=.15,cscale=.85,lscale=.8,output=49)),
    ('shield_J4',dict(shield_j4=True))]:
    if (s=='S' and key.startswith('cm_')) or (s=='D' and key=='shield_J4'):continue
    sweep(key+'_'+s+str(m),m,s,grid='hi',**c)
  save('corners.csv',rows)
 elif group=='dm':
  for m,s in states():
   for pair in range(1,5):
    for case,params in ([('m3',dict(old=True)),('m4',{})]+([('no_k',dict(kpair=0)),('leak',dict(leak=.16)),('m4_tb',dict(rj=False))] if m==4 and s=='D'else [])):
     sweep(case+'_'+s+str(m)+'_p'+str(pair),m,s,dm=pair,grid='lo',**params)
  save('differential.csv',rows)
 elif group=='final':
  for grid in ('lo','hi','fin'):
   obj=json.loads((OUT/(grid+'.json')).read_text())
   mesh.append(dict(grid=grid,**{key:obj[key]for key in ('N','pitch','period','shift','residual','reciprocity_max_pF','correction_max_pF')},**{'pF_'+k:v for k,v in obj['grounded_pF'].items()}))
  save('field.csv',mesh)
  for m,s in states():
   k=s+str(m)
   sweep('nominal_'+k,m,s,grid='fin',step=10,tight=True)
   for grid in ('hi','fin'):
    sweep('repeat_'+grid+k,m,s,grid=grid,step=50)
    f,z,h=traces['nominal_'+k];fr,zr,hr=traces['repeat_'+grid+k];b=fr<=30.000001
    assert np.allclose(f[::5],fr)
    rows[-1]['max_Zmag_delta']=max(abs(abs(z[::5][b])-abs(zr[b])))
    rows[-1]['max_H_delta_dB']=max(abs(20*np.log10(abs(hr[b]/h[::5][b]))))
   # Direct geometry convergence, identical frequency/model settings.
   _,z,h=traces['repeat_hi'+k]
   rows[-1]['mesh_only_Zmag_delta']=max(abs(abs(z[b])-abs(zr[b])))
   rows[-1]['mesh_only_H_delta_dB']=max(abs(20*np.log10(abs(hr[b]/h[b]))))
  save('nominal.csv',rows)
  rows.clear()
  for grid in ('lo','hi','fin'):
   sweep('compound_'+grid,4,grid=grid,step=50,tight=True,cond=.6,pin=1,contact=.7,plate=1,cscale=1.15,lscale=1.2,output=51)
  save('compound.csv',rows);save('m4_curves.csv',curves)
if __name__=='__main__':
 for group in sys.argv[1:] or ('compare','cases','dm','final'):suite(group)
