"""Keep the bench impedance gate separate from comparisons and physical validation."""
from calculate import *
def rows(name):
 with open('out/'+name+'.csv',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def audit(secondary):
 import hashlib
 hw=Path('../../hw/isn/isn_t8_m7/')
 src=json.loads((out/'sources.json').read_text())
 for label,ext in [('board','pcb'),('schematic','sch')]:
  assert src[label]==hashlib.sha256((hw/('isn_t8.kicad_'+ext)).read_bytes()).hexdigest()
 assert src['input_s4p_sha256']==EXPECTED
 assert src['footprints']==123 and src['vias']==65
 assert not any(v[-1]for v in json.loads(Path('results/intersections.json').read_text()))
 with open('results/bom.csv',encoding='utf-8-sig')as handle:
  parts={v['Ref']:v for v in csv.DictReader(handle)}
 assert len(parts)==123
 for ref in ('C12','C14'):
  assert parts[ref]['Status_RJ']==parts[ref]['Status_TB']=='DNP'
 for k in ('D4','D2','S2','S4'):
  d=Path('net/cm_'+k+'.cir').read_text().splitlines()
  assert not any(t.startswith(('CC12 ','CC14 '))for t in d)
  assert sum(t.startswith('XL')for t in d)==8
  for r in (60,61):
   assert float(next(t for t in d if t.startswith('RR'+str(r)+' ')).split()[-1])==910
 assert len(rows('verification'))==8 and all(float(a['new_spice_error'])<1e-5 for a in rows('verification'))
 active=[v for v in rows('summary') if v['model']=='raw']
 assert len(active)==4 and all(int(v['samples'])==2447 for v in active)
 main=rows('stress');dense=rows('retest')
 assert len(main)==1280 and len(set((r['mode'],r['trial'],r['setup'])for r in main))==1280
 assert set(r['mode']for r in dense)==set(modes)
 assert len(rows('differential'))==108
 # A known failing design must still be detected. No change to the frequency or impedance limits.
 old=next(r for r in rows('summary')if r['model']=='m6_raw' and r['mode']=='D4')
 assert float(old['Z30'])<130 and float(old['first_out_MHz'])<30
 assert all(r['first_out_MHz']=='' for r in active)
 assert all(float(t['plate10_min'])>=130 and float(t['plate10_max'])<=170 for t in rows('diagnostic'))
 assert all(float(t['plate10_min'])>=130 and float(t['plate10_max'])<=170 for t in rows('options') if t['setup'] not in ('first_choice','populated','R_only','L_only','L_without_C'))
 from compare_s1p import compare
 for mode in modes:
  records=[r for r in rows('curves') if r['model']=='raw' and r['mode']==mode and float(r['MHz'])<=30]
  z=np.array([complex(float(r['z_real']),float(r['z_imag'])) for r in records])
  gamma=(z-50)/(z+50)
  fake='# MHz S RI R 50\n'+'\n'.join(f"{r['MHz']} {g.real} {g.imag}"for r,g in zip(records,gamma))
  _,_,margin=compare(mode,fake)
  assert len(margin)==121 and np.allclose(margin,np.minimum(abs(z)-130,170-abs(z)),atol=1e-7,rtol=0)
 assert sum(compare('D4','# Hz S RI R 50\n150000 .5 0\n30000000 .6 0')[2]<0)==1
 samples=[('S4P_nominal',active),('S4P_lot_and_mix',main+dense)]
 if secondary:
  b=rows('secondary_stress')
  assert len(b)>=260 and len(rows('secondary_model'))==12
  samples+=[('WE_LTC_nominal',rows('secondary_model')),('WE_LTC_lot_and_mix',b)]
 evidence=[]
 for family,pool in samples:
  for k in modes:
   ss=[v for v in pool if v['mode']==k]
   if not ss:continue
   def pick(key,method):
    return method(ss,key=lambda d:float(d[key]))
   x='Z' if family.endswith('nominal') else 'plate10'
   left=pick(x+'_min',min);right=pick(x+'_max',max)
   lo=float(left[x+'_min']);hi=float(right[x+'_max'])
   entry=dict(family=family,mode=k,rows=len(ss),min_ohm=lo,max_ohm=hi,margin=min(lo-130,170-hi),lower_setup=left.get('setup','RJ'),lower_trial=left.get('trial','nominal'),upper_setup=right.get('setup','RJ'),upper_trial=right.get('trial','nominal'),loss_max_dB=max(float(v['loss_hi'])for v in ss),phase_abs_max_deg=max(float(v['phase_abs_max']) for v in ss))
   evidence.append(entry)
   print(family,k,len(ss),round(lo,4),round(hi,4),'margin',round(entry['margin'],3))
 save('bounds.csv',evidence)
 assert all(r['margin']>=0 for r in evidence), 'impedance magnitude gate exceeded'
 print('Impedance magnitude only. No unit measurements, link certification, production or instrument approval.')
if __name__=='__main__':audit('--second' in sys.argv)
