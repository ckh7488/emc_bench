"""Diagnostic estimate of the connector margin. Input capacitance vs. distributed pins are separate experiments."""
from stress import *
from scipy.optimize import brentq
def threshold(source):
 f0,s0,sha=load_file(source);assert sha==EXPECTED
 a=np.array([30e6]);s=interp(f0,s0,a)
 f,full=np.load('work/raw_cm_D4.npz').values()
 z,h=cm(full)
 rows=[]
 for label,kw in [('nominal',{}),('lot_19',dict(trials())['lot19']),('lot_22',dict(trials())['lot22'])]:
  for off in [.2,.3,.4,.7]:
   def load(pin):
    make('threshold',mode=4,src='D',step=250,pin=pin,contact=off,**kw)
    m=Board('work/threshold.cir')
    return cm(m.run(a,s))[0][0]
   for tag,pf in [('base',0),('stack_plus_10mm',sum(geometry('D4')[1:3]))]:
    def mag(pin):return abs(1/(1/load(pin)+2j*np.pi*30e6*pf*1e-12))
    cut=brentq(lambda pin:mag(pin)-130,.1,1.8)
    rows.append(dict(case=label,open_pF=off,setup=tag,delta_pF=pf,pin_threshold_pF=cut,Z30_at_035=mag(.35),Z30_at_050=mag(.50),Z30_at_065=mag(.65),Z30_at_100=mag(1.0)))
 save('connector_boundary.csv',rows)
 ix=f<=30e6
 print('Single cap (pF) for lower bound crossing',brentq(lambda c:min(abs(1/(1/z[ix]+2j*np.pi*f[ix]*c*1e-12)))-130,0,30))
if __name__=='__main__':threshold(sys.argv[1])
