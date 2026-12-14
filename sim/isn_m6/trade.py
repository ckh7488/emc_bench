"""Change just the compensation L/R in both modes. No board or fitted BOM edits."""
from suite import *
def main():
 records=[]
 # Fixed C=1 pF. Check nominal and the same end of the lot ranges for both candidates.
 cap=next(float(r['delta_pF'])for r in csv.DictReader(open('results/plate.csv')) if r['grid']=='geo' and r['h_mm']=='10' and r['mode']=='D4')
 for k in ['D4','D2']:
  for L,rg in [(560,1500),(620,1800)]:
   for j,p,t in [('center',.5,.30),('higher',.65,.4),('lower',.35,.2)]:
    for tag in ['standard','lot10','lot21']:
     kw={} if tag=='standard' else dict(trials(k))[tag]
     info,(f,z,h)=sweep(k,f'trade_{L}_{j}_{tag}',step=50,trial_L=L,fitpart=(392,392,rg,1,1),pin=p,contact=t,**kw)
     info.update(trial=tag,L_nH=L,R_ohm=rg,jack=j)
     if k=='D4':
      lo,hi=fab_range(k)
      mask=(f>=30)&(f<=80)
      info.update(plate10_ext_min=limits(1/z[mask],f[mask],lo+cap,hi+cap)[0])
     records.append(info)
 save('trade.csv',records)
if __name__=='__main__':main()
