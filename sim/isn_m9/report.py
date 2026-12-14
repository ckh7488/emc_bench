"""Build the standalone walkthrough from the KiCad board and the numerical outputs."""
from access import generate,rows,Path,sys,json
from collections import defaultdict
from math import isclose
def get(n):
 return rows('out/'+n+'.csv')
def selected(r):
 return r['load']!='RC' or r['lf']=='linked'
def aggregate(a,plate='plate10'):
 return [round(fn(float(t[prop])for t in a),4)for fn,prop in [(min,plate+'_min'),(max,plate+'_max'),(max,plate+'_phase'),(min,'loss_lo'),(max,'loss_hi')]]
def main(path):
 fp=generate()
 board={k:v for k,v in fp.items() if v[1]=='B'or k[0]in 'HJ'}
 m8=Path('../isn_m8/out')
 data={'board':board,'old':{},'new':{},'low':{},'bounds':{},'curves':{},'changes':{},'coverage':[]}
 for r in rows(m8/'hand/parts.csv'):
  if r['change']=='factory':
   n=r['mode']+r['model']+dict(high_C='RJ_1pF',nominal='RJ')[r['setup']]
   data['old'][n]=[round(float(r[p]),4)for p in ('phase30','Z30','loss30')]
 for r in get('performance'):
  n=r['mode']+r['model']+r['setup']
  if r['load']=='25' and r['lf']=='open':
   data['new'][n]=[round(float(r[p]),4)for p in ('phase30','Z30','loss30')]
  if r['load']in ('RC','25')and r['setup']=='RJ':
   data['low'][r['mode']+r['model']+r['lf']+r['load']]=[round(float(r[p]),4)for p in ('Z150','phase30','loss30')]
 for r in get('lf_direct'):
  if float(r['peer_nF'])==1:
   key=r['mode']+r['model']+r['lf']+'RC'
   assert isclose(data['low'][key][0],float(r['Z150']),abs_tol=0.001)
   data['low'][key][0]=round(float(r['Z150']),4)
 stress=get('stress');dense=get('retest');nom=get('performance')
 assert len(stress)==10692 and len(dense)==88
 assert all(float(r['max_error'])<1e-4 for r in get('direct_check'))
 for mode in ('D4','D2','S4','S2'):
  a=[r for r in stress+dense+nom if selected(r)and r['mode']==mode]
  data['bounds'][mode]=[aggregate(a,p)for p in ('plate10','plate5')]
 print(data['bounds'])
 for nr,fn in enumerate([m8/'paired_curves.csv','out/curves.csv']):
  for r in rows(fn):
   if r['mode'][0]!='D'or r.get('setup','RJ')!='RJ'or r.get('lf','open')!='open'or r.get('load','25')!='25':continue
   k=r['mode']+r['model']+str(nr)
   if float(r['MHz'])>80:continue
   y=data['curves'].setdefault(k,[])
   assert abs(float(r['MHz'])-(.15+.05*len(y)))<1e-6
   y.append([round(float(r[t]),3)for t in ('deg','ohm','loss_dB')])
 assert len(data['curves'])==8 and all(len(z)==1598 for z in data['curves'].values())
 for r in get('rework'):
  if r['setup']=='RJ_1pF'and r['lf']=='linked' and r['load']=='RC':
   k=r['mode']+r['model']+'_'+r['C12_pF']+'_'+r['R62_ohm']
   data['changes'][k]=[round(float(r[p]),4)for p in ('plate5_phase','plate5_min','loss_hi','phase30')]
 tests=get('selected')
 grouped=[r for r in tests if int(r['gap_mm'])==5 and int(r['inside'])]
 assert len({r['trial']for r in tests if int(r['gap_mm'])==10 and int(r['inside'])})==99
 data['coverage']=[sum((r['C12_pF']!='factory')+(r['R62_ohm']!='factory')<=i for r in grouped)for i in range(3)]
 print('Conditional 5 mm screen',data['coverage'])
 text=Path('walkthrough.html.in').read_text(encoding='utf-8')
 Path(path).write_text(text.replace('@@DATA@@',json.dumps(data,separators=(',',':'),ensure_ascii=False,allow_nan=False)),encoding='utf-8')
if __name__=='__main__':main(sys.argv[1])
