"""16 J2-J3 small-signal models. Keep R5.1 tolerance rows for the historical P03 index."""
from model import *
from large import pads, cases, diode


def options(key='R5.3',case='nom'):
 if key=='R5.3':
  return dict(l9=2.7,eq=(130,27),trim=(27,4.7),match=3.3,match_dcr=.08,p4=None)
 if key=='R5.2':
  return dict(l9=2.7,eq=(130,33),trim=(15,10),match=2.2,
              p4=(680,(3.3,3.3),680),sites=0,empty_pf=.24)
 assert key in ('R4','R5.1')
 sh,sr=pads['R5' if key=='R5.1' else 'R4']
 if key=='R5.1':sr=(sr/2,sr/2)
 n,rd,is0=diode(cases[case])
 *_,cv,ind,t=cases[case]
 l9,r34=(2.7,130) if key=='R5.1' else (3.3,150)
 return dict(l9=l9,eq=(r34,33),trim=(15,18),match=2.2,p4=(sh,sr,sh),conduct=is0/(n*.0256926),dv=cv,dp=ind-.45)


def evaluate(c,opts):
 a,b,by,_=ext(f,**opts)
 return metrics(a,b,c),by
c=dc(75.67)


def historical_p03():
 # 10 component tolerance axes and 3 diode fit cases, 9 available MMIC data sets. No joint probability implied.
 corners=np.array(list(itertools.product([-.20,.20],[.99,1.01],[.98,1.02],[-.20,.20],[.99,1.01],[.95,1.05],[.99,1.01],[.99,1.01],[.99,1.01],[.99,1.01])))
 l9,r34,l7,l8,r35,c32,r36,r37,r38,r39=corners.T[:,:,None]
 rows=[]
 for case in cases:
  opts=options('R5.1',case=case)
  opts.update(beta=1+l9/opts['l9'],dL=l7,dR=r34,ln=1+l8/2.2,tol=(r35,c32),p4=(124*r36,(23.7*r37,23.7*r39),124*r38))
  a,b,_,_=ext(f,**opts)
  for chipset in data:
   m=metrics(a,b,chipset)
   rows.append([case,chipset['T'][0],chipset['I'][0],m[0].min(),m[0].max(),m[1].min(),m[2].max(),m[3].min(),m[4].min(),m[6].max()])
 save('tolerance.csv','diode T_C I_mA min_dB max_dB min_phase_bound_dB max_phase_bound_dB min_RLin_bound_dB min_RLout_bound_dB max_NF_est_dB',rows)


def tolerance():
 # Change one value at a time. R5.3 has no output pad or diode lands.
 nominal=options()
 rows=[]
 def record(label,opts):
  m,_=evaluate(c,opts)
  rows.append([label,m[0].min(),m[0].max(),m[3].min(),m[4].min(),m[6].max()])
 record('nominal',nominal)
 for sign in (-1,1):
  pct=1+sign*.01
  changes={'L9':dict(beta=1+sign*.2/2.7),'L8':dict(ln=1+sign*.2/3.3),
           'L7':dict(dL=1+sign*.02),'R34':dict(dR=pct),
           'R35':dict(tol=(pct,1)),'C32':dict(tol=(1,1+sign*.25/4.7))}
  for key,opts in changes.items():
   record(key+('_low' if sign<0 else '_high'),dict(nominal,**opts))
 save('tolerance_r53.csv','parameter min_dB max_dB min_RLin_bound_dB min_RLout_bound_dB max_NF_est_dB',rows)


if __name__=='__main__':
 base,by=evaluate(c,r3)
 prev,_=evaluate(c,options('R4'))
 old,_=evaluate(c,options('R5.1'))
 last,_=evaluate(c,options('R5.2'))
 post,by2=evaluate(c,options())
 assert np.allclose(by,by2)
 save('gain.csv','MHz R3_dB R3_OP1_est_dBm R4_dB R5_1_dB R5_2_dB R5_3_dB R5_3_phase_low_dB R5_3_phase_high_dB R5_3_RLin_bound_dB R5_3_RLout_bound_dB R5_3_isolation_bound_dB R5_3_NF_est_dB bypass_dB',zip(f,base[0],base[7],prev[0],old[0],last[0],*post[:7],db(by[1])))
 m=np.genfromtxt(R/'M4_50_100.csv',names=True,delimiter=',')
 assert np.all(m['Hz']==f[:2]*1e6)
 rx=db(m['S21_re']+1j*m['S21_im'])
 save('cascade.csv','MHz J2_J3_AMP_dB J2_J3_BYP_dB M4_S21_dB AMP_M4_matched_dB BYP_M4_matched_dB',zip(f,post[0],db(by[1]),rx,post[0][:2]+rx,db(by[1])[:2]+rx))
 tolerance()
 if '--historical-p03' in sys.argv:historical_p03()
 print('16 R5.3:',len(f),'nominal points, one parameter at a time')
