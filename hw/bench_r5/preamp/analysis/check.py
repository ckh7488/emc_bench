"""Summarize verified R5 calculations. Plain Python 3."""
import csv, json, math, hashlib
from pathlib import Path
R=Path(__file__).resolve().parent
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
bom={r['ref']:r['mpn_candidate']for r in read(R.parent/'BOM.csv')}
assert len(bom)==103
assert bom['R36']==bom['R38']=='RC0805FR-07124RL'
assert bom['R37']==bom['R39']=='RC0805FR-0723R7L'
assert bom['D3']==bom['D4']=='BAT1504WH6327XTSA1'
assert bom['D1']=='LTST-C150KRKT' and bom['L8']=='744760022A' and bom['C32']=='C0805C180J5GACTU'
assert hashlib.sha256((R/'RX4.lib').read_bytes()).hexdigest()=='67c19f2c6f44894fb250165206f23ddeab8eaadd4efc5c07ac1bb4ccab0bea6c'
gain=read(R/'gain.csv');cases=read(R/'large.csv')
assert len(gain)==7 and len(cases)==664 and len(read(R/'tolerance.csv'))==27
def select(level=20,mode='R5',sites=2,fault='none',case='high',term='50R',limit=1000):
 return [r for r in cases if (r['mode'],int(r['Pav_dBm']),int(r['sites']),r['fault'],r['case'],r['termination'])==(mode,level,sites,fault,case,term) and int(r['MHz'])<=limit]
def mx(rows,key='Load_dBm'):return max(float(r[key]) for r in rows)
rows=[]
def collect(**kw):
 v=[]
 for term in ('50R','M4stress'):
  for limit in (108,1000):
   d=select(term=term,limit=limit,**kw)
   assert len(d)==(3 if limit==108 else 8)
   v+= [mx(d),mx(d,'Load_abs_peak_mV')]
 rows.append([kw.get('mode','R5'),kw.get('level',20),kw.get('sites',2),kw.get('fault','none'),*v])
for fault in ('none','R37_short'):collect(mode='R4',fault=fault)
for fault in ('none','R36_open','R37_short','R39_short','R37_open','R39_open','R38_open','D4_half_open','D4_short','R37_R39_short'):collect(fault=fault)
for sites in [1,0]:collect(sites=sites)
for level in (-12,-8,0,4,10,20):collect(mode='BYPASS',level=level,sites=0)
with (R/'faults.csv').open('w',newline='')as o:
 w=csv.writer(o);w.writerow('mode Pav_dBm packages fault'.split()+[f'{term}_{lim}_{metric}' for term in ['J3','M4stress']for lim in ['to108','to1000']for metric in ['max_dBm','max_peak_mV']]);w.writerows(rows)
g=[float(r['R5_dB']) for r in gain]
single=[r for r in rows if r[0]=='R5' and r[2]>=1 and r[3] not in ('none','R37_R39_short')]+[r for r in rows if r[0]=='R5' and r[2]==1]
assert 13<min(g)<13.1 and 14.3<max(g)<14.5
assert mx(select())<4 and max(r[10] for r in single)<4
assert mx(select(mode='R4',fault='R37_short',term='M4stress',limit=108))>4
assert mx(select(level=21))>4
v=math.sqrt(.05*10**(-8/10));i=v*(1/50+1/124)
p=i*i*23.7*1000
s=dict(small_signal_dB=[min(g),max(g)],split_pad_dB=20*math.log10((2+47.4/50+2*47.4/124+100/124+50*47.4/124**2)/2),
       matched_minus8dBm=dict(Vrms=v,mA=i*1000,per_resistor_mW=p,pct_of_125mW=p/125*100),
       Pav20dBm=dict(J3_50R_max_dBm=mx(select()),M4stress_to108_max_dBm=mx(select(term='M4stress',limit=108)),
       M4stress_extrapolated_max_dBm=mx(select(term='M4stress')),single_fault_M4stress_to108_max_dBm=max(r[8]for r in single),single_fault_M4stress_extrapolated_max_dBm=max(r[10]for r in single)),
       transient_cases=len(cases))
print(s)
(R.parent/'verify/model.json').write_text(json.dumps(s,indent=2)+'\n')
