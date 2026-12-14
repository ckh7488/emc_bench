"""Assess local DM response separately from CM. Preserve incomplete Gaussian results as diagnostics."""
from pathlib import Path
import re, numpy as np, json, csv
freq=np.array([1,5,10,20,30,50,80,100,125,250,500])
def field(p):
 txt=(p/'solver.log').read_text()
 events=re.findall(r'Timestep:\s*(\d+).*?Energy:.*?\(\s*(-?\s*[.\d]+)dB\)',txt)
 series=[[int(t),float(d.replace(' ',''))] for t,d in events]
 assert not any(u in txt.lower() for u in ['unused primitive','abort','nan detected'])
 done=re.search(r'Time for (\d+) iterations',txt);assert not done or int(done[1])==series[-1][0]
 mode='Pulse' in str(p)
 tdb=series[-1][1]
 data=dict(steps=series[-1][0],end_db=tdb,trace=series,normal_exit=bool(done),criterion_met=bool(done and tdb<=-50))
 u,i,v,j=[np.loadtxt(p/q,comments='%').T for q in ['u0','i0','u1','i1']]
 data['capture_ns']=1e9*u[0,-1]
 et=np.loadtxt(p/'et')[:,1];data['net_area_ratio']=abs(et.sum())/abs(et).sum()
 def transfer(frac):
  def ft(x):
   n=int(len(x[0])*frac)
   return np.exp(-2j*np.pi*freq[:,None]*1e6*x[0,:n])@x[1,:n]
  a,b,c,d=map(ft,(u,i,v,j));inc=a+100*b
  return 2*c/inc,(a-100*b)/inc,abs((c+100*d)/c),20*np.log10(abs(inc)/max(abs(inc)))
 sm=transfer(1.)[0];rows=[]
 for q in (.75,.9,1):
  s,r,e,illum=transfer(q)
  err=20*np.log10(abs(s/sm));pe=np.angle(s/sm,deg=True)
  if q==.75:
   w=(freq>=10)&(freq<=125)
   data['variation_db']=max(abs(err[w]));data['variation_deg']=max(abs(pe[w]))
  for k,f in enumerate(freq):rows.append([p.parent.name,p.name,q,f,20*np.log10(abs(s[k])),np.angle(s[k],deg=True),20*np.log10(abs(r[k])),e[k],illum[k],err[k],pe[k]])
 data['s21']=(20*np.log10(abs(sm))).tolist()
 data['s11']=(20*np.log10(abs(transfer(1.)[1]))).tolist()
 return data,rows,sm
def report():
 out={'MHz':freq.tolist()};raw={}
 with open('Checks/localDM.csv','w') as fp:
  table=csv.writer(fp);table.writerow('excitation tag fraction MHz S21_dB S21_deg S11_dB relative_load_current_error input_relative_dB delta_dB delta_deg'.split())
  for tag in ['I2','I4']:
   out[tag]={};raw[tag]={}
   for kind in ['EM','Pulse']:
    path=Path(kind)/('M3_'+tag+'_250')
    d,rows,s=field(path)
    raw[tag][kind]=s;out[tag][kind]=d;table.writerows(rows)
    print(tag,kind,d['steps'],d['end_db'],d['criterion_met'],'S21_30dB %.5g'%d['s21'][4],'delta_dB/deg 75-100%',round(d['variation_db'],6),round(d['variation_deg'],6))
   r=raw[tag]['EM']/raw[tag]['Pulse'];r=r[(freq>=10)&(freq<=125)]
   out[tag]['diagnostic_difference_dB']=max(abs(20*np.log10(abs(r))))
 Path('Checks/fields.json').write_text(json.dumps(out,indent=1))
if __name__=='__main__':report()
