"""Compare unchanged copper against the M6 values. Other rows are diagnostics, not lot statistics."""
from stress import *
def run_options(path):
 f0,s0,sha=load_file(path);assert sha==EXPECTED
 rows=[]
 for k in modes:
  freq=np.unique(np.r_[150000,500000:30000001:500000,32e6:80000001:2e6])
  s=interp(f0,s0,freq)
  setup=[('nominal',{}),('TB',dict(rj=False,shield_j4=k[0]=='S')),('jack_high',dict(pin=.65,contact=.4)),('jack_low',dict(pin=.35,contact=.2)),('receiver_49',dict(output=49)),('receiver_51',dict(output=51)),('coarse',dict(grid='geo')),('mid',dict(grid='med'))]
  if k[0]=='D':
   setup.extend([('AE_short',dict(ae=0)),('AE_150',dict(ae=150)),('AE_open',dict(ae=1e9)),('jack_outside_high',dict(pin=1,contact=.70)),('jack_outside_low',dict(pin=.20,contact=.15)),('return6',dict(return_L=6)),('populated',dict(fitpart=(374,412,1300,8.2,8.2))),('first_choice',dict(fitpart=(374,392,1500,4.7,4.7))),('R_only',dict(trial_L=560,fitpart=(374,412,910,1,1))),('L_without_C',dict(fitpart=(392,392,1500,0,0))),('L_only',dict(fitpart=(392,392,1500,1,1)))])
  for tag,kw in setup:
   make('option',mode=int(k[1]),src=k[0],step=250,**kw)
   b=Board('work/option.cir')
   z,h=cm(b.run(freq,s))
   r=dict(mode=k,setup=tag,**metrics(k,freq,z,h))
   print(k,tag,*np.round([r['Z_min'],r['Z_max'],r['Z30'],r['Z80']],2),flush=True)
   rows.append(r)
 save('options.csv',rows)
if __name__=='__main__':run_options(sys.argv[1])
