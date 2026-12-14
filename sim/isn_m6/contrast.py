"""Compare the recorded responses at the same frequencies. Isolate the two physical changes."""
from suite import *
rows=[]
for version,path in [('M5','../isn_m5/results/m5_curves.csv'),('M6','results/m6_curves.csv')]:
 for k in keys:
  r=[a for a in csv.DictReader(open(path)) if a['name']=='nominal_'+k]
  a=np.array([[float(v[t])for t in ('MHz','Z_real','Z_imag','H_real','H_imag')]for v in r]);f=a[:,0]
  z=a[:,1]+1j*a[:,2];h=20*np.log10(abs(a[:,3]+1j*a[:,4]))
  b=f<=30;ref=(f>=30)&(f<=80);q=(f>=49)&(f<=53);Z=abs(z)
  o=np.where(ref&((Z<105)|(Z>210)))[0];x=z[b][-1];s=z[ref][-1];w=2*np.pi*80e-6
  c105=(np.sqrt(max(0,1/105**2-(1/s).real**2))-(1/s).imag)/w
  rows.append(dict(version=version,mode=k,Z_min=min(Z[b]),Z_max=max(Z[b]),H30=h[b][-1],slope30=2*np.pi*30e-6*abs(x)*x.imag,first_ref_out_MHz=f[o[0]] if len(o) and k[0]=='D' else '',Zref_min=min(Z[ref]),Zref_max=max(Z[ref]),H80=h[ref][-1],Z49_53_min=min(Z[q]),Z49_53_max=max(Z[q]),swing49_53_dB=np.ptp(h[q]),phase30=np.angle(x,deg=True),phase80=np.angle(s,deg=True),Z80=abs(s),Z80plus1=abs(1/(1/s+1j*w)),Z80plus2=abs(1/(1/s+2j*w)),cap_to_105_pF=c105 if k[0]=='D' and abs(s)>105 else '',peak_MHz=f[ref][Z[ref].argmax()]))
save('comparison.csv',rows)
# Counterfactuals use the M6 extraction and omit any re-tuning.
samples=[]
for label,kw in [('M5_values',dict(trial_L=1800,trial_sh=(270,39),fitpart=(392,392,1500,56,56))),('shield_only',dict(trial_L=1800,fitpart=(392,392,1500,56,56))),
                 ('A_on_M6',dict(trial_L=1200,fitpart=(392,392,1000,18,18))),('B_on_M6',dict(trial_L=820,fitpart=(392,392,5600,4.7,4.7)))]:
 for k in keys:
  v,_=sweep(k,label,step=50,**kw)
  samples.append(v)
save('layout_trial.csv',samples)
