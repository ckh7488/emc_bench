"""Optional hold-out equivalent circuit. WE-SL5 LTspice rev22a, not included. Exact source required for recomputation."""
from stress import *
from diagnostic import spice
import zipfile
def vendor_deck(path):
 if zipfile.is_zipfile(path):
  with zipfile.ZipFile(path) as z:
   entries=[item for item in z.infolist() if Path(item.filename).name.lower()=='we-sl5.lib' and item.file_size<1000000]
   if len(entries)!=1:raise ValueError('Expected a single WE-SL5.lib in the archive')
   b=z.read(entries[0])
   # The symbol in the original archive records physical pin number versus macro argument.
   syms=[t for t in z.infolist() if Path(t.filename).name.lower()=='we-sl5.asy' and t.file_size<100000]
   if syms:
    pairs=re.findall(rb'PINATTR PinName (\d+)\s+PINATTR SpiceOrder (\d+)',z.read(syms[0]))
    if sorted((int(order),int(pin)) for pin,order in pairs)!=[(1,1),(2,4),(3,3),(4,2)]:
     raise ValueError('Unexpected WE-SL5 symbol pin map')
 else:b=Path(path).read_bytes()
 # Original ZIP uses CRLF, while a text checkout can contain LF. Require the exact LF digest.
 original=hashlib.sha256(b).hexdigest()
 b=b.replace(b'\r\n',b'\n')
 if hashlib.sha256(b).hexdigest()!='989985c4e648ac89679830d6ec55ef62e2f495515b4a14bb11f5c81f90396d14':raise ValueError('Unexpected vendor file revision')
 lib=b.decode('utf-8')
 model='1087_744272222_2.2m'
 data=lib[lib.index('.SUBCKT  '+model):lib.index('.ends  '+model)+len('.ends  '+model)]
 # Expand static LTspice parameter cards into ngspice-compatible element values.
 coeff=dict(re.findall(r'(?m)^\+\s*(\w+)=([^\s]+)',data))
 assert len(coeff)==17
 data='\n'.join(['.subckt part 1 2 3 4']+[re.sub(r'\{(\w+)\}',lambda m:coeff[m[1]],line) for line in data.splitlines() if line[0] not in '.+']+['.ends part'])
 return original,hashlib.sha256(b).hexdigest(),data
def solve(path):
 original,lf_sha,data=vendor_deck(path)
 # Vendor macro terminals 1 -> 4, 2 -> 3. Excite one port at a time.
 # Incident wave = 1 V, source = 2 V, all four ports at 50 ohms.
 arrays=[]
 for j in range(4):
  name='part'+str(j)
  text=['* held out network',data,'X1 p1 p2 p3 p4 part','V0 src 0 AC 2']
  text.extend('R%d p%d %s 50'%(i+1,i+1,'src' if i==j else '0')for i in range(4))
  text+=['.control','set numdgt=13','set wr_singlescale','ac lin 1998 150k 100meg',
         'wrdata '+name+'.dat '+' '.join(f'real(v(p{i})) imag(v(p{i}))'for i in range(1,5)),'quit','.endc','.end','']
  f,v=spice(name,'\n'.join(text))
  arrays.append(v)
 s=np.stack(arrays,axis=2)-np.eye(4)
 assert abs(s-s.swapaxes(1,2)).max()<1e-6 and passivity(s).max()<1.00001
 assert abs(s[0,3,0]-s[0,2,0])>.94
 rows=[]
 (out/'secondary_source.json').write_text(json.dumps(dict(part="744272222",model="1087_744272222_2.2m",vendor_revision="rev22a",bytes_sha256=original,lf_sha256=lf_sha,points=len(f),lowest_Hz=f[0],highest_Hz=f[-1],port_to_lib_pin=[1,2,4,3],reciprocity=float(abs(s-s.swapaxes(1,2)).max()),max_singular_value=float(passivity(s).max())),indent=1)+'\n')
 np.savez("work/lt.npz",f=f,s=s)
 # Reverse all parts to check any ambiguity in the side assignment.
 for order in [[0,1,3,2],[3,2,0,1]]:
  ss=s[:,order][:,:,order]
  for k in modes:
   for tag,kw in (list(presets(k))[::4]if k[0]=='D' else [('RJ',{})]):
    make('second',mode=int(k[1]),src=k[0],step=250,**kw)
    board=Board('work/second.cir')
    ix=np.unique(np.r_[0:598:2,597,607:1597:20,1597])
    z,h=cm(board.run(f[ix],ss[ix]))
    rows.append(dict(model='rev22a',order=''.join(str(1+t)for t in order),mode=k,setup=tag,**metrics(k,f[ix],z,h)))
    r=rows[-1]
    print(k,order,tag,r['Z_min'],r['Z_max'],r['Z80'],flush=True)
 save('secondary_model.csv',rows)
if __name__=='__main__':solve(sys.argv[1])
