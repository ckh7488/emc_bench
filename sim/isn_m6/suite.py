"""Independent netlist re-solve. Do not use search scores to claim acceptance of any mode."""
from board_ac import *
from scipy.stats import qmc
D=Path('results')
grids=('geo','med','fin')
keys=('D4','D2','S4','S2')
def limits(y,f,low,high):
 w=2*np.pi*f*1e-6
 best=np.clip(-y.imag/w,low,high)
 floor=1/np.maximum(abs(y+1j*w*low),abs(y+1j*w*high))
 ceil=1/abs(y+1j*w*best)
 return floor.min(),ceil.max()
def save(filename,items):
 cols=list(dict.fromkeys(k for a in items for k in a))
 with (D/filename).open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=cols,lineterminator='\n');w.writeheader()
  for a in items:w.writerow({k:round(float(x),8)if isinstance(x,float)else x for k,x in a.items()})
def fab_range(k):
 a=[float(r['delta_pF'])for r in csv.DictReader(open('results/thickness.csv')) if r['pairs']==('0'if k[0]=='S'else k[1])]
 return min(a),max(a)
def sweep(k,name,**kw):
 m=int(k[1]);pr=k[0]
 tag=name+'_'+k
 data,f,s=run(tag,mode=m,src=pr,**kw)
 info=dict(**data,mode=k)
 if kw.get('dm'):return info,None
 b=f<=30.000001;hi=(f>=30)&(f<=80.000001)
 z=s[:,1];h=s[:,0]/z
 Z=abs(z);db=20*np.log10(abs(h))
 n=np.where(b)[0][-1];assert abs(f[n]-30)<1e-6
 info.update(min_at=f[b][Z[b].argmin()],max_at=f[b][Z[b].argmax()],slope30=2*np.pi*30e-6*Z[n]*z[n].imag,
             Zref_min=min(Z[hi]),Zref_max=max(Z[hi]),H_ref_min=min(db[hi]),H_ref_max=max(db[hi]))
 a,c=limits(1/z[b],f[b],*fab_range(k))
 u,v=limits(1/z[hi],f[hi],*fab_range(k))
 idx=np.nonzero(hi)[0][-1]
 assert abs(f[idx]-80)<1e-6
 info.update(fab_min=a,fab_max=c,ext_fab_min=u,ext_fab_max=v,
    Zpeak_MHz=f[hi][Z[hi].argmax()],Zlow_MHz=f[hi][Z[hi].argmin()],
    phase30_deg=np.angle(z[n],deg=True),phase80_deg=np.angle(z[idx],deg=True),
    H30_dB=db[n],H80_dB=db[idx],rise_dB=max(db[hi]-np.minimum.accumulate(db[hi])),
    peak_over_80_ohm=max(Z[hi])-Z[idx],
    slope80=2*np.pi*80e-6*Z[idx]*z[idx].imag,
    parallel_1pF_Z80=abs(1/(1/z[idx]+2j*np.pi*80e-6)),
    parallel_2pF_Z80=abs(1/(1/z[idx]+4j*np.pi*80e-6)))
 if s.shape[1]>2:
  info.update(to_AE_30=20*np.log10(abs(s[n,2]/z[n])),to_AE_80=20*np.log10(abs(s[idx,2]/z[idx])))

 for high in [0,5,10,15]:
  lo,up=limits(1/z[b],f[b],0,high)
  info['margin_extra_%dpF'%high]=min(lo-130,170-up)
 return info,(f,z,h)
def nominal():
 result=[];curves=[];fields=[]
 for grid in grids:
  d=json.loads((OUT/(grid+'.json')).read_text())
  matrix=np.array(d['matrix_pF'])
  def to_ground(prefix):
   return -sum(matrix[i,0] for i,name in enumerate(d['net']) if name.startswith(prefix))
  fields.append(dict(grid=grid,mid_ground_pF=to_ground('/MID_'),wire_ground_pF=to_ground('/P'),**{i:d[i] for i in ('N','period','pitch','shift','residual','reciprocity_max_pF','correction_max_pF','raster_sha256')},**{'pF_'+k:v for k,v in d['grounded_pF'].items()}))
 save('field.csv',fields)
 for k in keys:
  info,(f,z,h)=sweep(k,'nominal',step=10,tight=True)
  result.append(info)
  for j in range(0,len(f),5):
   curves.append(dict(name='nominal_'+k,MHz=f[j],Z_real=z[j].real,Z_imag=z[j].imag,H_real=h[j].real,H_imag=h[j].imag))
  comp=[]
  for grid in grids:
   small,(a,x,y)=sweep(k,'same_'+grid,grid=grid,step=50)
   assert np.allclose(a,f[::5]);b=a<=30.0001
   comp.append((small,x,y))
  for r,x,y in comp:
   r.update(deltaZ_ext=max(abs(abs(x[(a>=30)&(a<=80)])-abs(comp[-1][1][(a>=30)&(a<=80)]))),
     deltaZ_mesh=max(abs(abs(x[b])-abs(comp[-1][1][b]))),deltaH_mesh=max(abs(20*np.log10(abs(y[b]/comp[-1][2][b])))),
     deltaZ_reference=max(abs(abs(x[b])-abs(z[::5][b]))),deltaH_reference=max(abs(20*np.log10(abs(y[b]/h[::5][b])))))
   result.append(r)
 save('nominal.csv',result);save('m6_curves.csv',curves)
def nominal_options():
 rows=[]
 for k in keys:
  for v,kw in [('terminal',dict(rj=False)),('pin_low',dict(pin=.35)),('pin_high',dict(pin=.65)),
      ('contact_020',dict(contact=.2)),('contact_040',dict(contact=.4)),
      ('jack_low',dict(pin=.35,contact=.2)),('jack_high',dict(pin=.65,contact=.4)),
      ('contact_low',dict(pin=.2,contact=.15)),('contact_high',dict(pin=1,contact=.7)),('plate10',dict(plate=1)),('amp_return',dict(return_L=6)),('short',dict(ae=0)),('open',dict(ae=1e9)),('shield_terminal',dict(shield_j4=True)),('sourceZ',dict(output=51))]:
   if (k.startswith('S')and v in ['short','open'])or(k.startswith('D') and v=='shield_terminal'):continue
   r,_=sweep(k,v,**kw);rows.append(r)
 save('other.csv',rows)
def dm():
 rows=[]
 for k in keys:
  for j in range(1,5):
   for case,params in ([('nom',{})]+([('no_k',dict(kpair=0)),('leak',dict(leak=.16)),('tb',dict(rj=False))] if k=='D4'else [])):
    r,_=sweep(k,case+'_p'+str(j),dm=j,step=50,**params);rows.append(r)
 save('differential.csv',rows)
def trials(k):
 data=k.startswith('D')
 # Same lot endpoints for part groups. Low-frequency L of the choke is sampled separately.
 for i,(l,c,r,b,o) in enumerate(itertools.product([-1,1],repeat=5)):
  # Include the non-selected shield network in the same-lot corners.
  w=dict(lmult=1+.02*l,cmult=1+.1*c,rmult=1+.001*r,lsh=1+.02*l,csh=1+(.1/4.7)*c,rsh=1+.01*r)
  yield 'lot%02d'%i,dict(**w,cblock=1+.05*b,rterm=1+.01*o)
 # Split signs and interior samples per physical part to include mismatch. Uniform coverage is not a yield model.
 specs=([(f'R{j}',.001) for j in [*range(1,17),60,61]]+[(f'L{j}',.02)for j in range(11,16)]+
  [(f'C{j}',.05)for j in (*range(1,9),10,11)]+[('C12',.1),('C13',.1/4.7),('C14',.1)]+[(f'R{j}',.01)for j in (57,58,59)])
 mat=qmc.Sobol(d=len(specs),scramble=True,seed=1213).random_base2(5)*2-1
 for i,coords in enumerate(mat):
  yield 'mix%02d'%i,dict(alter={r:1+t*u for (r,t),u in zip(specs,coords)})
 # WE 100 kHz inductance sweep is not a guarantee on Zcm(f).
 if not data:return
 for s,v in [('lo',.6),('hi',1.4)]:
  for i,(l,c,r,b) in enumerate(itertools.product([-1,1],repeat=4)):
   yield 'lf'+s+str(i),dict(cond=v,lmult=1+.02*l,cmult=1+.1*c,rmult=1+.001*r,cblock=1+.05*b,
       lsh=1+.02*l,csh=1+(.1/4.7)*c,rsh=1+.01*r)
def tolerance(grid='fin'):
 rows=[];scenarios={}
 for k in keys:
  params=dict(trials(k));scenarios[k]=params
  for group in ('lot','mix','lf'):
   if group=='lf' and k[0]=='S':continue
   part=[]
   for tag,kw in params.items():
    if not tag.startswith(group):continue
    row,_=sweep(k,tag,grid=grid,step=250,**kw)
    row.update(family=group,trial=tag,resolution_kHz=250,mesh=grid)
    rows.append(row);part.append(row)
  save('tolerance.csv',rows)
 (D/'inputs.json').write_text(json.dumps(scenarios,indent=1)+'\n')
if __name__=='__main__':
 for key in sys.argv[1:] or ['nominal','options','dm','tolerance']:
  {'nominal':nominal,'options':nominal_options,'dm':dm,'tolerance':tolerance}[key]()
