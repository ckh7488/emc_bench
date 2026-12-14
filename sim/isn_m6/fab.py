"""Envelope from the board shop. Differential straight line and CM tests are different experiments."""
import extract as es
from xsect import calc
from scipy.optimize import brentq
from common import *
from shapely.geometry import Polygon
import numpy as np,csv
def write(name,rows):
 with Path('results/'+name+'.csv').open('w',newline='')as fp:
  w=csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def diff():
 def line(w,t):return calc(w,1.35-w,er=4.6,mask=3.8,t=t,tm=.015,th=.035,dx=.006)
 rows=[]
 for thickness in [1.60,1.44,1.76]:
  d=1.5162+thickness-1.6
  for label,width in [('laid_out',1.05),('Z90',None),('Z100',None),('Z110',None),('uncontrolled_narrow',.84),('uncontrolled_wide',1.26)]:
   if width is None:width=brentq(lambda w:line(w,d)[0]-float(label[1:]),.84,1.23,xtol=.00015)
   Z,ee,C=line(width,d)
   rows.append(dict(scenario=label,finished_board_mm=thickness,width_mm=round(width,4),gap_mm=round(1.35-width,4),Zdiff=round(Z,3),er_eff=round(ee,5),C_odd_pF_m=round(C,3)))
 write('diff_section',rows)
def caps(grid='geo'):
 path='../../hw/isn/isn_t8_m6/isn_t8.kicad_pcb'
 d=json.loads(Path(f'work/{grid}.json').read_text())
 names=d['net'];es.codes={x:i+1 for i,x in enumerate(names)}
 n,dx,sh=d['N'],d['pitch'],d['shift']
 M=es.raster(read(path),n,dx,sh)
 rows=[]
 # Entire finished thickness change assigned to the core as one explicit approximation.
 # The combined-conductor excitation is a CM capacitance proxy, not a new general-purpose field matrix.
 for T in [1.6,1.44,1.76]:
  solve,free=es.solver(n,dx,core=1.065+T-1.60)
  for j in [4,2,0]:
   ids=[i+1 for i,x in enumerate(names)if (re.fullmatch('/(?:EUT_RJ_|AC_)?P[1-'+str(j)+'][+-]',x) if j else x=='/SH_EUT')]
   group=np.where(np.isin(M,ids),2,(M!=0).astype('uint8')).astype('uint8')
   val,k,e=solve(group,2,True)
   assert e<.002
   if T==1.6:assert abs(val[1]-d['grounded_pF'][str(j)])<.015
   nom=next((q['pF']for q in rows if q['pairs']==j),val[1])
   rows.append(dict(pairs=j,finished_board_mm=T,core_mm=round(1.065+T-1.6,4),pF=round(val[1],6),delta_pF=round(val[1]-nom,6),residual=round(float(e),7)))
   print(rows[-1],flush=True)
  free()
 write('thickness',rows)
if __name__=='__main__':
 diff();caps()
