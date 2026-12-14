"""Direct full-circuit comparisons under identical geometry and fixed commercial-value alternatives."""
from stress import *
def run(file):
 f0,s0,sha=load_file(file);assert sha==EXPECTED
 f=np.unique(np.r_[f0[(f0>=.15e6)&(f0<=.21e6)],150000,250000:80000001:250000]);s=interp(f0,s0,f)
 data=[];curves=[]
 for label,vals,primary,aux,bridge in [('M8',(383,357,220000,36,36),1500,1800,11),('2p_damping',(383,357,910,36,36),1500,1800,11),('less_L',(374,365,220000,30,33),1300,2200,12),('no_shunt',(383,357,220000,0,0),1500,1800,11),('first_layout',(357,412,4700,33,33),1500,2700,12)]:
  for k in ['D4','D2']:
   for tag in ['RJ','RJ_high','RJ_1pF']:
    z,h=cm(fixture(k,fitpart=vals,trial_L=primary,variant=(aux,bridge),**dict(presets(k))[tag]).run(f,s))
    if tag=='RJ' and label in ['M8','2p_damping','less_L']:
     for fr,val,x in zip(f,z,h):
      if fr==150000 or fr%250000==0:curves.append(dict(case=label,mode=k,MHz=fr/1e6,ohm=abs(val),phase_deg=np.angle(val,deg=True),loss_dB=-db(x)))
    span=(f>=30e6)&(f<=80e6)
    data.append(dict(case=label,mode=k,setup=tag,R1=vals[0],R2=vals[1],R60=vals[2],C12=vals[3],C14=vals[4],L12=primary,L21=aux,C21=bridge,peak_freq=f[span][abs(z[span]).argmax()]/1e6,**metrics(k,f,z,h)))
 save('candidates.csv',data);save('candidate_curves.csv',curves)
if __name__=='__main__':run(sys.argv[1])
