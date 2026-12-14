"""Compare a calibrated one-port Touchstone sweep with the frozen RJ45 prediction, without fitting.
Use only at the same sensor reference plane as the model. No automatic fixture correction.
"""
import argparse,csv,io
from pathlib import Path
import numpy as np

def parse(text):
 fmt=None;data=[]
 for line in text.splitlines():
  line=line.split('!')[0].strip()
  if not line:continue
  if line.startswith('#'):
   if fmt or data:raise ValueError('Expected one header before the data')
   tokens=line[1:].upper().split()
   if len(tokens)!=5 or tokens[1]!='S' or tokens[3]!='R':raise ValueError('Expected # [unit] S [RI|MA|DB] R 50')
   unit,_,fmt,_,ref=tokens
   if float(ref)!=50 or fmt not in ('RI','MA','DB'):raise ValueError('Use a 50-ohm S1P file in RI, MA or DB')
   factor=dict(HZ=1,KHZ=1e3,MHZ=1e6,GHZ=1e9)[unit]
  else:
   if not fmt or len(line.split())!=3:raise ValueError('Expected a Touchstone v1 one-port file')
   data.append([float(t) for t in line.split()])
 if len(data)<2 or not np.isfinite(data).all():raise ValueError('Missing or invalid samples')
 f,x,y=np.array(data).T;f=f*factor
 if not np.all(np.diff(f)>0) or f[0]<0:raise ValueError('Expected increasing frequencies')
 if fmt=='RI':gamma=x+1j*y
 else:
  if fmt=='MA' and np.any(x<0):raise ValueError('Negative linear magnitude')
  gamma=(10**(x/20) if fmt=='DB' else x)*np.exp(1j*np.deg2rad(y))
 if np.any(abs(1-gamma)<1e-10) or not np.isfinite(gamma).all():raise ValueError('Open or invalid input, check the reference plane')
 return f,50*(1+gamma)/(1-gamma)

def compare(mode,text):
 f,z=parse(text)
 with Path(__file__).with_name('out').joinpath('curves.csv').open()as g:
  pts=[(float(r['MHz'])*1e6,complex(float(r['z_real']),float(r['z_imag']))) for r in csv.DictReader(g) if r['model']=='S4P' and r['setup']=='RJ' and r['lf']=='open' and r['load'] in ('25','shield') and r['mode']==mode]
 freq,pred=map(np.asarray,zip(*pts))
 mask=(f>=150000)&(f<=30e6)
 if not mask.any():raise ValueError('No in-band measurements')
 known=f[mask];actual=z[mask]
 model=np.interp(known,freq,pred)
 result=io.StringIO();w=csv.writer(result,lineterminator='\n')
 w.writerow(['Hz','meas_ohm','meas_angle_deg','model_ohm','model_angle_deg','dmag_ohm','dphase_deg','margin_ohm','phase_margin_deg'])
 margin=np.minimum(abs(actual)-130,170-abs(actual))
 if np.any(abs(actual)<1e-8):raise ValueError('Zero impedance has no meaningful phase')
 phase=20-abs(np.angle(actual,deg=True))
 for row in zip(known,abs(actual),np.angle(actual,deg=True),abs(model),np.angle(model,deg=True),abs(actual)-abs(model),np.angle(actual/model,deg=True),margin,phase):
  w.writerow(['%.10g'%x for x in row])
 return result.getvalue(),known,margin,phase
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('mode',choices=['D4','D2','S4','S2'])
 p.add_argument('s1p',type=Path);p.add_argument('output',type=Path)
 a=p.parse_args()
 report,f,m,q=compare(a.mode,a.s1p.read_text(encoding='utf-8-sig'))
 with a.output.open('x',encoding='utf-8-sig',newline='')as h:h.write(report)
 print(f'관측 {f[0]/1e6:g}~{f[-1]/1e6:g} MHz, {len(m)}점 중 크기 범위 밖 {sum(m<0)}점. 최소 여유 {m.min():.3f} Ω')
 print(f'±20° 비교 범위 밖 {sum(q<0)}점. 최소 위상 여유 {q.min():.3f}°')
 print('측정한 지점만 비교했다. 측정 불확도와 보간 사이의 굴곡은 별도로 검토한다.')
