"""Receiver clamp removal tests on the same sine and layout model as large.py. Writes only coordination.csv."""
import concurrent.futures, csv, functools
from pathlib import Path
import large
root=Path(__file__).resolve().parent
def evaluate(mode):
 jobs=[(20,f,'R5','high',sites,'M4stress',fault)for f in (50,100,108,200,400,600,800,1000)for sites,fault in [(2,'none'),(1,'none'),(2,'R37_short'),(2,'R39_short')]]
 jobs+=[(p,f,'BYPASS','high',0,'M4stress','none')for f in (50,100,108,200,400,600,800,1000)for p in (-8,0,10,20)]
 results=[]
 with concurrent.futures.ThreadPoolExecutor(4)as pool:
  for ans in pool.map(functools.partial(large.run,rx_state=mode),jobs):
   p,f,path,profile,count,load,fault,eq,dbm,mv,*_=ans
   results.append([mode,'J2' if path=='BYPASS' else 'RF_EQ',p,f,path,count,fault,dbm,mv])
 return results
if __name__=='__main__':
 allrows=sum([evaluate(mode) for mode in ['normal','D1_open','both_open']],[])
 with (root/'coordination.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow('M4_fault source_node source_dBm MHz path amp_clamps amp_fault load_dBm peak_mV'.split());w.writerows(allrows)
 baseline={(float(r['Pav_dBm']),float(r['MHz']),r['mode'],int(r['sites']),r['fault']):float(r['Load_dBm']) for r in csv.DictReader((root/'large.csv').open()) if r['termination']=='M4stress' and r['case']=='high'}
 for m,n,p,f,path,sites,fault,z,pk in allrows:
  if m=='normal':assert abs(z-baseline[p,f,path,sites,fault])<.0001
 for key in dict.fromkeys((r[4],r[5],r[6],r[2]) for r in allrows):
  print(key,[max(r[-2]for r in allrows if (r[4],r[5],r[6],r[2])==key and r[0]==mode and r[3]<=108) for mode in ('normal','D1_open','both_open')])
