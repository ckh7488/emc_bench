"""Sensitivity check. Apply a grounded sheet increment to both jack models.
The capacitance increment is local to the CM input. This does not model adjacent cables.
"""
from suite import *

def main():
 sheets=[r for r in csv.DictReader(open(D/'plate.csv')) if r['mode']=='D4' and r['grid']=='geo']
 assert len(sheets)==4
 items=[]
 def record(tag,jack,info,curves,step):
  f,z,h=curves
  a=f<=30;b=(f>=30)&(f<=80);y=1/z
  low,high=fab_range('D4')
  for r in sheets:
   cap=float(r['delta_pF'])
   def extreme(m):return limits(y[m],f[m],low+cap,high+cap)
   lo,hi=extreme(a);cl,ch=extreme(b)
   items.append(dict(jack=jack,trial=tag,grid_kHz=step,h_mm=r['h_mm'],plate_pF=cap,Z_min=lo,Z_max=hi,ext_min=cl,ext_max=ch))
 for jack,pin,off in [('nominal',.5,.3),('upper',.65,.40)]:
  # Compare both scenarios on identical part combinations and substrate thickness bounds.
  for tag,kw in trials('D4'):
   if tag.startswith('lf'):continue
   if jack=='nominal':
    data=np.loadtxt(OUT/(tag+'_D4.dat'))
    record(tag,jack,None,(data[:,0]*1e-6,data[:,3]+1j*data[:,4],None),250)
   else:
    record(tag,jack,*sweep('D4','env_'+tag,step=250,pin=pin,contact=off,**kw),250)
  low=min((v for v in items if v['jack']==jack and v['h_mm']=='10'),key=lambda x:x['ext_min'])
  tag=low['trial']
  record(tag,jack,*sweep('D4','envcheck_'+jack+'_'+tag,step=10,tight=True,pin=pin,contact=off,**dict(trials('D4'))[tag]),10)
 save('clearance.csv',items)
 for jack in ['nominal','upper']:
  for r in sheets:
   v=[a for a in items if a['jack']==jack and a['h_mm']==r['h_mm']]
   print(jack,r['h_mm'],*[round(fn(a[k]for a in v),2)for k,fn in [('Z_min',min),('Z_max',max),('ext_min',min),('ext_max',max)]])
if __name__=='__main__':main()
