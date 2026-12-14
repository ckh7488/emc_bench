"""Fault injection in RX4 clamp branches. Injected states are hypotheses, never diode destruction predictions."""
from model import *
def trial(c):
 mode,freq,power=c
 fault={'D1_short':'D1short','D1_open':'D1open','D2_short':'D2short','D2_open':'D2open','both_open':'D1open','D1_open_high':'D1open'}.get(mode,'')
 m=model('high'if mode=='D1_open_high'else'typ',fault=fault)
 if mode=='both_open':
  m=m[:m.index('Ld2 ')] + '.ends RX4\n'
 # Ground path at the contact and junction is never a mathematically perfect short. Nominal screening only.
 if fault.endswith('short'):
  m=re.sub(r'(?m)^Rsd([12]) (\w+) 0 .001$',r'Rsd\1 \2 gsc 0.1\nLsc gsc 0 1.75n',m)
 if mode=='isolated_short_example':
  # hypothetical settled protective contact. This contact is not present on M4.1.
  m=m.replace('Lj2 OUT ','Lj2 PreOut ').replace('.ends RX4','Cgap PreOut OUT .25p\nRbleed PreOut 0 1Meg\nRsp OUT sc 0.10\nLsp sc 0 1.75n\n.ends RX4')
 pk=2*math.sqrt(.1*10**(power/10));period=1/freq
 body=f"""M4.1 example 50-ohm source, 50-ohm receiver
{m}
.temp 25
.options reltol=.00003 trtol=4 abstol=1e-11 itl4=150
Bsig gen 0 v={pk}*sin(2*pi*{freq}*time)*min(1,time*{freq}*.25)
Rsrc gen in 50
Rload out 0 50
Xrx in out RX4
.control
set wr_singlescale
set numdgt=13
tran {period/240} {period*20} {period*14} {period/180}
wrdata output.dat v(out)
quit
.endc
.end
"""
 a=spice(body);assert a[-1,0]*freq>19.999
 y=np.interp(np.linspace(18,20,2048,endpoint=False),a[:,0]*freq,a[:,1])
 db=10*np.log10(np.mean(y*y)/.05)
 return [mode,freq,power,round(db,5),round(1000*max(abs(y)),5),round(10-db,5)]
if __name__=='__main__':
 cases=list(itertools.product(['normal','D1_open','D1_open_high','D2_open','both_open','D1_short','D2_short','isolated_short_example'],[150000,1000000,30000000,108000000],[-20,0,10,20]))
 with futures.ThreadPoolExecutor(4)as t:rows=list(t.map(trial,cases))
 table('fault_paths.csv','state Hz available_dBm total_out_dBm out_mVpk dB_below_plus10',rows)
 for row in rows:
  if row[1:3]==[30000000,20]:print(row)
