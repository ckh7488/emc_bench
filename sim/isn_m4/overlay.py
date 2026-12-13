"""Sample measured ports in the simulated decks at common frequency coordinates for the review page."""
from pathlib import Path
import numpy as np
from suite import save
curves=[]
for path in ['D4','D2','S4','S2']:
 for label in ['base','lo']:
  name=label+'_'+path
  data=np.loadtxt('work/'+name+'.dat')
  for line in data:
   f=line[0]/1e6
   if f>80.0001 or (f>.16 and round(20*f)%4):continue
   z=line[3]+1j*line[4];ht=(line[1]+1j*line[2])/z
   curves.append(dict(name=name,MHz=f,Z_real=z.real,Z_imag=z.imag,H_real=ht.real,H_imag=ht.imag))
  assert curves[-1]['MHz']==80.
save('overlay.csv',curves)
