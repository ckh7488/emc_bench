"""Two interpretations of typical fixture Ls. Both are sensitivity models for differential operation."""
from suite import *
rows=[]
for nh in (65,130):
 for mode in ['D4','D2']:
  for j in range(1,5):
   row,_=sweep(mode,f'ls{nh}_p{j}',dm=j,leak=nh/1000)
   rows.append(row)
for mode in keys:
 for nh in [65,130]:
  a,_=sweep(mode,f'ls{nh}',leak=nh/1000)
  rows.append(a)
save('leakage.csv',rows)
