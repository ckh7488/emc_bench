from common import *
import hashlib
def fingerprint(path):
 p=read(path);shape=[]
 for k in ('zone','segment','via','arc'):
  for t in parts(p,k):
   rm(t,'uuid')
   shape.append(dump(t))
 for t in parts(p,'footprint'):
  item=[ref(t),uq(t[1]),get(t,'at'),val(t,'layer')]
  pts=[]
  for pd in parts(t,'pad'):
   rm(pd,'uuid');pts.append(dump(pd))
  shape.append(json.dumps([item,sorted(pts)]))
 print('PCB',hashlib.sha256(Path(path).read_bytes()).hexdigest(),'geometry',hashlib.sha256(json.dumps(sorted(shape)).encode()).hexdigest(),len(shape))
 return set(shape)
if __name__=='__main__':
 a=fingerprint('KiCad/ethernet02/isn_t8/isn_t8.kicad_pcb')
 if len(sys.argv)>1:
  b=fingerprint(sys.argv[1])
  print('different objects',len(a^b));assert a==b
