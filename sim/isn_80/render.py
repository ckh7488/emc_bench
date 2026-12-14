from validation import *
from pathlib import Path
import json
def read(name):
 with open('out/'+name+'.csv')as file:
  return list(csv.DictReader(file))
curves={}
for r in read('curves')+read('proposals'):
 design=r.get('prototype',r.get('style'))
 if design not in ['M1','M9','coil100','ground100','tap','sense']:continue
 i=round(float(r['MHz'])*1e6)
 if i%250000 and i not in [150000,37150000]:continue
 t=curves.setdefault(r['pairs']+r['model'],{})
 x=t.setdefault(design,[])
 x.append([round(float(r[a]),4)for a in ('MHz','ohm','deg','loss_dB')])
rows={}
for k,s,m in product([4,2],['tap','sense'],['S4P','rev22a']):
 f=raw(k)[0]
 idx=np.searchsorted(f,80e6)
 for ci in np.arange(1,16.01,.25):
  cfg={**scheme(s,k),'Ci':ci}
  f,z,h,dec=analysis(k,m,**cfg)
  u=summarize(f,z,h,dec)
  rows.setdefault(str(k)+m,{}).setdefault(s,[]).append([ci,round(abs(z[idx]),3),round(np.angle(z[idx],deg=True),3),round(-db(h[idx]),3),int(u['all4']),round(u['absPhase'],3)])
d={'a':curves,'c':rows}
out=Path('ISN_80_Study.html')
out.write_text(Path('page.in').read_text().replace('DATA_HERE',json.dumps(d,ensure_ascii=False,separators=(',',':'))))
print(out,out.stat().st_size)

