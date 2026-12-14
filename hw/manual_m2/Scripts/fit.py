"""Read back CAD exchange files. Check nominal accessory travel, extraction and LED sightlines."""
from mechanical import *
import struct,collections,math
def audit():
 record={}
 A={}
 for f in sorted((OUT/'STEP').glob('*.step')):
  shape=cq.importers.importStep(str(f)).val()
  assert shape.isValid() and len(shape.Solids())==1
  A[f.stem]=shape
  raw=(OUT/'Print'/(f.stem+'.stl')).read_bytes()
  n=struct.unpack_from('<I',raw,80)[0]
  assert len(raw)==84+50*n
  edges=collections.Counter();rev=collections.Counter()
  vec=[]
  for i in range(n):
   xyz=struct.unpack_from('<9f',raw,84+50*i+12)
   a=[xyz[k:k+3] for k in range(0,9,3)]
   vec.extend(a)
   for p,q in zip(a,a[1:]+a[:1]):
    assert p!=q
    edges[tuple(sorted([p,q]))]+=1;rev[(p,q)]+=1
  print('STL',f.stem,n,'edge incidence',collections.Counter(edges.values()),flush=True)
  assert all(t==2 for t in edges.values()) and all(rev[(p,q)]==rev[(q,p)]for p,q in edges)
  x,y,z=zip(*vec);dims=[max(z)-min(z)for z in (x,y,z)]
  assert min(z)>-1e-5 and abs(min(z))<1e-4
  B=shape.BoundingBox();assert max(abs(a-b)for a,b in zip(dims,[B.xlen,B.ylen,B.zlen]))<.04
  record[f.stem]=dict(triangles=n,watertight=True,span_mm=[round(a,3)for a in dims])
 assert len(A)==8
 errors=set()
 for i in (1,2):
  base,b,fs=buildboard(i)
  F,M,T=setup(i,(5,'+')if i==1 else (-1,-1),A)
  zones={}
  for k,f in fs.items():
   if k.startswith('D8') and k!='D80':
    x,y=at(f);zones[k]=box(x,y,3.5,2.2,.1,40)
   if k.startswith('H') and int(k[1:])>=5:
    x,y=at(f)
    if i==1:
     xy={5:(61,47),6:(102,47),7:(61,102),8:(102,110),9:(60,142),10:(155,145),11:(60,165),12:(155,166)}
    else:xy={5:(47,78),6:(47,101),7:(136.75,80.75),8:(136.75,102),9:(160,79),10:(160,101)}
    assert math.dist((x,y),xy[int(k[1:])])<1e-4
    check({k:cyl(x,y,2.5,-2,28)},F,errors)
  check(zones,F,errors)
  print('LED and cover holes',i, list(zones),errors,flush=True)
  if i==1:
   for cfg in [(5,'+'),(50,'-'),(5,'CM'),(50,'DM')]:
    F,M,T=setup(i,cfg,A)
    for rise in [.5,2,4,6.25,9,14,20]:
     # simultaneous vertical extraction with open covers, positions fixed. Red may be lifted first.
     lifted={key:move(t,0,0,rise) for key,t in M.items()}
     check(lifted,b,errors)
     check({'earlyRed':lifted['01_RF_red']},{'grey':M['01_RF_grey']},errors)
     check(zones,lifted,errors)
    print('Lift samples',cfg,errors,flush=True)
  else:
   for sign in (-1,1):
    for dist in (0,.275,.40):
     F,M,T=setup(i,(sign,sign),A)
     lifted={k:move(t,0,sign*dist,0) for k,t in M.items()}
     check(lifted,F,errors);check(lifted,b,errors);check(lifted,zones,errors)
     if dist<=.275:check(lifted,T,errors)
     print('Side margin',sign,dist,errors,flush=True)
 print('issues',errors,flush=True)
 Path('fit-result.json').write_text(json.dumps({'exchange':record,'collisions':sorted(errors)},indent=2))
 assert not errors
if __name__=='__main__':audit()
