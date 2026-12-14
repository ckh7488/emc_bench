"""Offline inspection only. Accepts de-embedded, calibrated samples and link counter deltas.
No hardware access. No raw S11 or automatic correction. Exit 0 means sampled checks only.
"""
import math,csv,sys
from pathlib import Path
from collections import defaultdict
MODES={'L5+':108,'L5-':108,'L50+':30,'L50-':30,'I2':30,'I4':30,'ISH2':30,'ISH4':30}
HEADER='run,mode,freq_Hz,z_real_ohm,z_imag_ohm,ref_ohm,u_ohm,cal_id'
NETWORK='run,path,mbps,negotiated_mbps,duration_s,tx_frames,rx_frames,crc_errors,link_drops'
def rows(path,header):
 with open(path,encoding='utf-8-sig',newline='')as file:
  rd=csv.DictReader(file)
  if rd.fieldnames!=header.split(','):raise ValueError('Expected '+header)
  for i,row in enumerate(rd,2):
   if None in row or any(v is None or v.strip()=='' for v in row.values()):raise ValueError(f'Incomplete row {i}')
   yield [v.strip()for v in row.values()]
def number(x):
 v=float(x)
 if not math.isfinite(v):raise ValueError('Non-finite value')
 return v
def impedance(path):
 out=defaultdict(list)
 for run,m,hz,x,y,z,u,cal in rows(path,HEADER):
  if m not in MODES:raise ValueError(m)
  hz,x,y,z,u=map(number,[hz,x,y,z,u])
  if hz<=0 or z<=0 or u<0:raise ValueError('Invalid input or uncertainty')
  if m.startswith('I')and z!=150:raise ValueError('Use ref_ohm = 150 for ISN')
  low,high=(130.,170.)if m.startswith('I')else (.8*z,1.2*z)
  a=math.hypot(x,y);gap=min(a-low,high-a)
  status='OUTSIDE' if gap<0 else 'UNCERTAIN'if gap<u else 'INSIDE'
  out[run,m,cal].append((hz,status,gap-u,a))
 if not out:raise ValueError('No observations')
 ok=True
 for (run,m,cal),s in sorted(out.items()):
  b=sorted(t for t in s if 150000<=t[0]<=MODES[m]*1e6)
  if len(b)<2 or b[0][0]!=150000 or b[-1][0]!=MODES[m]*1e6:
   print(run,m,cal,'MISSING BAND ENDPOINTS');ok=False;continue
  intervals=[r[0]-l[0]for l,r in zip(b,b[1:])]
  if min(intervals)<=0:raise ValueError('Duplicate frequencies in run')
  worst=min(b,key=lambda x:x[2]);outside=[t for t in b if t[1]=='OUTSIDE']
  review=[t for t in b if t[1]=='UNCERTAIN']
  print(run,m,cal,'main_points',len(b),'extra_ignored',len(s)-len(b),'max_step_Hz',max(intervals),
        'outside',len(outside),'first_Hz',outside[0][0]if outside else '-','uncertain',len(review),
        'min_margin_incl_u_ohm',round(worst[2],5),'at_Hz',worst[0])
  if outside or review:ok=False
 print('Magnitude at provided samples only. No test for gaps, phase, transfer, safety or certification.')
 return ok
def link(path):
 group=defaultdict(dict)
 for run,k,spd,neg,sec,tx,rx,crc,drops in rows(path,NETWORK):
  spd,neg,tx,rx,crc,drops=map(int,[spd,neg,tx,rx,crc,drops]);sec=number(sec)
  if (spd not in (100,1000)or k not in ('direct','data','shield')or min(sec,tx)<=0 or min(rx,crc,drops,neg)<0 or rx>tx or k in group[run,spd]):raise ValueError('Invalid counter set or duplicate path')
  group[run,spd][k]=(tx-rx,crc,drops,neg,sec,tx)
 if not group:raise ValueError('No observations')
 ok=True
 for (run,spd),q in sorted(group.items()):
  if set(q)!={'direct','data','shield'}:
   print(run,spd,'INCOMPLETE direct/data/shield');ok=False;continue
  if any(q[k][4:]!=q['direct'][4:] for k in ('data','shield')):
   print(run,spd,'UNMATCHED duration or frame counts');ok=False
  for k,(miss,crc,drops,neg,sec,tx) in q.items():
   print(run,spd,k,'lost',miss,'CRC',crc,'drops',drops,'negotiated',neg,'seconds',sec,'frames',tx)
   if miss+crc+drops or spd!=neg:ok=False
 print('Compare matched traffic runs in each direction. Zero counted errors is not a BER guarantee.')
 return ok
if __name__=='__main__':
 if len(sys.argv)!=3 or sys.argv[1]not in ('z','link'):sys.exit('Usage: python check_bench.py z|link path_to_csv')
 try:ok=impedance(sys.argv[2]) if sys.argv[1]=='z'else link(sys.argv[2])
 except (OSError,ValueError)as e:sys.exit('DATA ERROR '+str(e))
 sys.exit(0 if ok else 2)
