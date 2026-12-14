"""Summarize verified R5 calculations. Plain Python 3."""
import csv, json, math, hashlib
from pathlib import Path
R=Path(__file__).resolve().parent
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
bom={r['ref']:r['mpn_candidate']for r in read(R.parent/'BOM.csv')}
assert len(bom)==97 and all(r['fit']=='FIT' for r in read(R.parent/'BOM.csv'))
assert not {'D3','D4','R36','R37','R38','R39'}.intersection(bom)
assert len(read(R/'tolerance_r52.csv'))==23
assert len(read(R/'tolerance_r53.csv'))==13
assert bom['L9']=='744760027A' and bom['R34']=='ERJP08F1300V'
assert bom['D1']=='LTST-C150KRKT' and bom['L8']=='744760033A'
assert bom['L7']=='1206CS-270XGRC' and bom['R35']=='ERJP06F27R0V'
assert bom['C32']=='C0805C479C5GACTU'
assert hashlib.sha256((R/'RX4.lib').read_bytes()).hexdigest()=='67c19f2c6f44894fb250165206f23ddeab8eaadd4efc5c07ac1bb4ccab0bea6c'
gain=read(R/'gain.csv');cases=read(R/'large.csv')
assert len(gain)==7 and len(cases)==664 and len(read(R/'tolerance.csv'))==27
# All archived faults and RF_EQ injections predate the R5.2 DNP build.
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
prior=[float(r['R5_2_dB']) for r in gain]
g=[float(r['R5_3_dB']) for r in gain]
single=[r for r in rows if r[0]=='R5' and r[2]>=1 and r[3] not in ('none','R37_R39_short')]+[r for r in rows if r[0]=='R5' and r[2]==1]
assert 19.6<min(prior)<19.8 and 20.3<max(prior)<20.5
assert 19.7<min(g)<19.9 and 20.5<max(g)<20.7
before=[float(r['R5_1_dB']) for r in gain]
assert 13<min(before)<13.1 and 14.3<max(before)<14.5
assert mx(select())<4 and max(r[10] for r in single)<4
assert mx(select(mode='R4',fault='R37_short',term='M4stress',limit=108))>4
assert mx(select(level=21))>4
def attenuation(sh,rs):
 return 20*math.log10((2+rs/50+2*rs/sh+100/sh+50*rs/sh**2)/2)
s=dict(revision='R5.3',small_signal_dB=[min(g),max(g)],fixed_pad=False,
       DNP=[],RF_protection_verified=False,
       historical_R5_2=dict(matching_loss_dB=attenuation(680,6.6),DNP=['D3','D4']),
       historical_R5_1_only=dict(split_pad_dB=attenuation(124,47.4),
       Pav20dBm=dict(J3_50R_max_dBm=mx(select()),M4stress_to108_max_dBm=mx(select(term='M4stress',limit=108)),
       M4stress_extrapolated_max_dBm=mx(select(term='M4stress')),single_fault_M4stress_to108_max_dBm=max(r[8]for r in single),single_fault_M4stress_extrapolated_max_dBm=max(r[10]for r in single)),
       transient_cases=len(cases)))
print(s)
(R.parent/'verify/model.json').write_bytes((json.dumps(s,indent=2)+'\n').encode('ascii'))
