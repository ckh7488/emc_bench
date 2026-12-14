"""Small-signal comparison at the seven R3 data frequencies. R5 split network with R4 reference."""
from model import *
from large import pads, cases, diode
def options(key='R5',case='nom'):
 sh,sr=pads[key]
 if key=='R5':sr=(sr/2,sr/2)
 n,rd,is0=diode(cases[case])
 *_,cv,ind,t=cases[case]
 return dict(l9=3.3,eq=(150,33),trim=(15,18),match=2.2,p4=(sh,sr,sh),conduct=is0/(n*.0256926),dv=cv,dp=ind-.45)
def evaluate(c,opts):
 a,b,by,_=ext(f,**opts)
 return metrics(a,b,c),by
c=dc(75.67)
if __name__=='__main__':
 base,by=evaluate(c,r3)
 prev,by4=evaluate(c,options('R4'))
 post,by2=evaluate(c,options())
 assert np.allclose(by,by2)
 save('gain.csv','MHz R3_dB R3_OP1_est_dBm R4_dB R5_dB R5_phase_low_dB R5_phase_high_dB R5_RLin_bound_dB R5_RLout_bound_dB R5_isolation_bound_dB R5_NF_est_dB bypass_dB',zip(f,base[0],base[7],prev[0],*post[:7],db(by[1])))
 # Simple cascade term ignores source/mismatch interaction. Other M4 points omitted beyond its band.
 m=np.genfromtxt(R/'M4_50_100.csv',names=True,delimiter=',')
 assert np.all(m['Hz']==f[:2]*1e6)
 rx=db(m['S21_re']+1j*m['S21_im'])
 save('cascade.csv','MHz J2_J3_AMP_dB J2_J3_BYP_dB M4_S21_dB AMP_M4_matched_dB BYP_M4_matched_dB',zip(f,post[0],db(by[1]),rx,post[0][:2]+rx,db(by[1])[:2]+rx))
 # 10 component tolerance axes and 3 diode fit cases, 9 available MMIC data sets. No joint probability implied.
 corners=np.array(list(itertools.product([-.20,.20],[.99,1.01],[.98,1.02],[-.20,.20],[.99,1.01],[.95,1.05],[.99,1.01],[.99,1.01],[.99,1.01],[.99,1.01])))
 l9,r34,l7,l8,r35,c32,r36,r37,r38,r39=corners.T[:,:,None]
 rows=[]
 for case in cases:
  opts=options(case=case)
  opts.update(beta=1+l9/3.3,dL=l7,dR=r34,ln=1+l8/2.2,tol=(r35,c32),p4=(124*r36,(23.7*r37,23.7*r39),124*r38))
  a,b,_,_=ext(f,**opts)
  for chipset in data:
   m=metrics(a,b,chipset)
   rows.append([case,chipset['T'][0],chipset['I'][0],m[0].min(),m[0].max(),m[1].min(),m[2].max(),m[3].min(),m[4].min(),m[6].max()])
 save('tolerance.csv','diode T_C I_mA min_dB max_dB min_phase_bound_dB max_phase_bound_dB min_RLin_bound_dB min_RLout_bound_dB max_NF_est_dB',rows)
 print('small signal:',len(f),'points',len(corners)*len(cases)*len(data),'tolerance conditions at each frequency')
