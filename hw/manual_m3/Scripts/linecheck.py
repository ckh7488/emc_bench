from pathlib import Path
from xsect import calc
from itertools import product
import csv,numpy as np
def lines():
 with Path('Checks/line.csv').open('w')as f:
  w=csv.writer(f);w.writerow(('case','width_mm','gap_mm','Dk','mask_um','copper_um','min_pitch_um','Zdiff_ohm','Eeff','pF_per_m'))
  for tag,wid,g in [('M2 wide',1.2,.55),('M2 neck',.90,.45),('M3',1.05,.3)]:
   for dx in [.016,.01,.006,.004,.0025]:
    a,b,c=calc(wid,g,dx=dx)
    print(tag,dx,round(a,4),round(b,5),round(c,5),flush=True)
    w.writerow([tag,wid,g,4.2,15,35,dx*1e3,a,b,c])
  values=[]
  for shift,er,msk,cu in product([-.03,.03],[4.,4.5],[.010,.025],[.03,.04]):
   wid=1.05+shift;g=.3-shift
   a,b,c=calc(wid,g,er=er,tm=msk,th=cu,dx=.005);values.append(a)
   w.writerow(['M3 tolerance',wid,g,er,msk*1e3,cu*1e3,5,a,b,c])
  print('M3 stress range',round(min(values),4),round(max(values),4))
if __name__=='__main__':lines()
