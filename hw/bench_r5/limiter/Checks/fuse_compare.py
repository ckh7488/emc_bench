"""Unfired series fuse screening. Cold DCR ONLY. Not a model of opening time, parasitics, or a production change."""
from model import *
parts={0:0,10:80,15:44,31:16,50:3.52,62:2.55}
def trial(c):
 ma,place,state,dbm=c
 rf=parts[ma];m=model()
 if state=='both_open':m=m[:m.index('Ld1 ')] + '.ends RX4\n'
 f=30e6;T=1/f
 pk=2*math.sqrt(.1*10**(dbm/10))
 ports='Xrx a b RX4\nRfus sense a '+str(rf or 1e-6)+'\nVamp in sense 0\nRload b 0 50' if place=='before' else 'Xrx in a RX4\nRfus a sense '+str(rf or 1e-6)+'\nVamp sense b 0\nRload b 0 50'
 a=spice(f"""fuse series path 30MHz screening
{m}
.temp 25
.options reltol=.00003 trtol=4 abstol=1e-11 itl4=150
Bsig gen 0 v={pk}*sin(2*pi*{f}*time)*min(1,time*{f}*.25)
Rsrc gen in 50
{ports}
.control
set wr_singlescale
set numdgt=13
tran {T/240} {T*20} {T*14} {T/180}
wrdata output.dat v(b) i(Vamp)
quit
.endc
.end
""")
 assert a[-1,0]*f>19.999
 y,i=[np.interp(np.linspace(18,20,2048,endpoint=False),a[:,0]*f,a[:,j])for j in (1,2)]
 db=10*np.log10(np.mean(y*y)/.05)
 cur=np.sqrt(np.mean(i*i))*1000
 return [ma,rf,round(20*math.log10(1+rf/100),4),place,state,dbm,round(db,5),round(cur,5),round(cur/ma,5) if ma else '']
if __name__=='__main__':
 cases=list(itertools.product(parts,['before','after'],['normal','both_open'],[-40,10,20]))
 with futures.ThreadPoolExecutor(4)as t:rows=list(t.map(trial,cases))
 table('fuse_screen.csv','rated_mA cold_Ohm matched_series_dB position state available_dBm total_out_dBm fuse_mArms I_over_rating',rows)
 for row in rows:
  if row[3]=='before' and row[5]==20:print(row)
