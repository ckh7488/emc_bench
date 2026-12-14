"""Compare the two recorded sweep traces on a common 50 kHz frequency grid."""
import csv, numpy as np
from suite import save
rows=[]
for version,path in [('M4','../isn_m4/results/m4_curves.csv'),('M5','results/m5_curves.csv')]:
 for k in ('D4','D2','S4','S2'):
  r=[a for a in csv.DictReader(open(path)) if a['name']=='nominal_'+k]
  a=np.array([[float(v[t])for t in ('MHz','Z_real','Z_imag','H_real','H_imag')]for v in r]);f=a[:,0]
  z=a[:,1]+1j*a[:,2];h=20*np.log10(abs(a[:,3]+1j*a[:,4]))
  b=f<=30;ref=(f>=30)&(f<=80);q=(f>=49)&(f<=53);Z=abs(z)
  o=np.where(ref&((Z<105)|(Z>210)))[0]
  x=z[b][-1]
  rows.append(dict(version=version,mode=k,Z_min=min(Z[b]),Z_max=max(Z[b]),H30=h[b][-1],slope30=2*np.pi*30e-6*abs(x)*x.imag,first_ref_out_MHz=f[o[0]] if len(o) else '',Zref_min=Z[ref].min(),Zref_max=Z[ref].max(),H80=h[ref][-1],Z49_53_min=Z[q].min(),Z49_53_max=Z[q].max(),swing49_53_dB=np.ptp(h[q])))
save('comparison.csv',rows)
