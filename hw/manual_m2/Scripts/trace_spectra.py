from pathlib import Path
import numpy as np,csv,json
def spectra(d,cut):
 u,i,v,j=[np.loadtxt(d/f,comments='%').T for f in ('u0','i0','u1','i1')]
 freq=np.array([.15,.5,1,10,30,80,108,125,250,500,1000])*1e6
 def wave(trace):
  t,x=trace
  b=int(len(t)*cut)
  return np.mean(np.diff(t))*np.exp(-2j*np.pi*freq[:,None]*t[:b])@x[:b]
 U,I,V,J=map(wave,(u,i,v,j));r=100 if d.name.startswith('I')else 50
 s=2*V/(U+r*I)
 return freq/1e6,20*np.log10(np.abs(s)),np.angle(s,deg=True),abs((U-r*I)/(U+r*I)),abs(V+r*J)/abs(V),u[0][-1]*1e9
