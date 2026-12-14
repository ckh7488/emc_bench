"""Load-current fall with the DC circuit intact. Reduced ngspice sensitivity test, no hardware I/O."""
from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import product
import json
import numpy as np
from screen import ROOT, OUT, call, save

def models():
    base=(ROOT/'sim/lisn/lisn_transient_60v.cir').read_text()
    diode=base[base.index('.model D_BAV99_QR'):base.index('.ends BAV99_LIMITER')]+'.ends BAV99_LIMITER'
    hybrid=base[base.index('.subckt TT1_KK81'):base.index('.ends TT1_KK81')]+'.ends TT1_KK81'
    return f"""* M2.2a 01 LISN, current release into DUT capacitance
.param kh=0.99998240716 lh=497.36357218u cww=1.0p twr=0.45 tcself=0.6p
.param bavl=.8n bavr=1
{diode}
{hybrid}
* One 15 uH section. Core loss and saturation not modeled.
.subckt sec a b
Lsec a mid 15u
Rdc mid b .00286
Rdam a b 180
Cs a b 6.60p
.ends sec
.subckt air a b
Lair a mid 2.5u
Rdc mid b .018
Cs a b .517p
.ends air
* One side, from feedthrough output to EUT and RF pickup.
.subckt line f z e tap
Rbulk f b .02
Cbulk b 0 2.5u
Rdam f d 1.02
Cdam d 0 2.5u
Cfeed f 0 .4u
X1 f a1 sec
X2 a1 a2 sec
X3 a2 z sec
Ctv f z 4.3p
* Approximate knee only. Report excursions against the 37.8 V min breakdown separately.
Btv f z I=(max(v(f,z)-41.2,0)-max(v(z,f)-41.2,0))/5
X4 z a3 air
Rair z a3 1k
X5 a3 e air
Ctap e a4 100n
Rtap a4 tap 30
Rsh tap 0 39
.ends line
"""

def card(supply, mode, sel, cap, fall, delta, initial=2.5):
    assert mode in [5,50] and sel in ('+','-','CM','DM')
    # Source is a DC equivalent at FIL, not the real input controller.
    text=models()+f"""
Vdc v 0 {supply}
Rp v fp .08
Rn 0 fn .03
Xp fp zp ep tp line
Xn fn zn en tn line
Iload ep en PWL(0 {initial} 20u {initial} {20+fall}u .1)
Resr ep x .05
Cdut x en {cap}u
"""
    for i in 'pn':
        text+=(f'Rjp{i} f{i} link{i} .02\nLjp{i} link{i} z{i} 9n\n' if mode==5 else f'Cjp{i} f{i} z{i} 1p\n')
    if sel in ('+','-'):
        chosen,idle=('tp','tn') if sel=='+' else ('tn','tp')
    else:
        text+="""XT1 tn ct tp d100 nc1 0 TT1_KK81
XT2 ct 0 nc2 c100 nc3 0 TT1_KK81
R19 c100 cm 71.5
R20 cm 0 71.5
R22 d100 dm 71.5
R23 dm 0 71.5
"""
        chosen,idle=('cm','dm') if sel=='CM' else ('dm','cm')
    return text+f"""Ridle {idle} 0 49.9
Rpick {chosen} pin .035
Lpick pin q 10n
R25 q pad 24.9
R26 pad 0 49.9
R27 pad 0 221
R28 pad j5 23.7
R29 j5 0 221
XD13 j5 0 plus minus BAV99_LIMITER
Vsense plus minus 0
Rload j5 0 50
.options method=gear reltol=1e-5
.control
set numdgt=12
set wr_singlescale
tran {delta}n 500u 0 {delta}n
wrdata sample.dat v(ep,en) v(ep) v(en) v(j5) v(fp,zp) v(fn,zn) i(vsense) v(xp.a4) v(xn.a4)
quit
.endc
.end
"""

def sweep(d,supply,mode,sel,cap,fall,delta=40,initial=2.5,unidirectional=False,curves=None):
    text=card(supply,mode,sel,cap,fall,delta,initial)
    if unidirectional:
        # Sensitivity only. Instantaneous ideal reverse blocking, no control delays.
        text=text.replace('Rp v fp .08','Bsrc v fp I=max(v(v,fp),0)/.08')
    (d/'event.cir').write_text(text)
    data=d/'sample.dat'
    data.unlink(missing_ok=True)
    call(['ngspice','-b','event.cir'],d)
    t,v,p,n,r,x,y,a,tapp,tapn=np.loadtxt(data).T
    assert t[-1]>=.49999e-3 and np.isfinite(t+v+p+n+r+x+y+a+tapp+tapn).all()
    assert abs(v[0]-supply)<1.0 and abs(r[0])<.001
    if curves is not None:
        until={.1:20,1:50,10:155,100:480}[cap]
        samples=np.linspace(0,until,241)
        curves[f'{supply}_{mode}_{cap}']=dict(us=until,peak=round(float(v.max()),4),
            at=round(float(t[v.argmax()]*1e6)-20,4),values=np.interp(20+samples,t*1e6,v).round(4).tolist())
    def peak(x):
        return round(float(max(abs(x))),6)
    return dict(V=supply,uH=mode,path=sel,Ceff_uF=cap,fall_us=fall,start_A=initial,max_step_ns=delta,
        dc_V=round(float(v[0]),5),EUT_diff_max_V=round(float(v.max()),5),EUT_diff_min_V=round(float(v.min()),5),
        peak_after_us=round(float(t[v.argmax()]*1e6)-20,4),pos_max_V=peak(p),neg_abs_V=peak(n),
        J5_50ohm_Vpk=peak(r),TVS_abs_V=peak(np.maximum(abs(x),abs(y))),BAV99_Apk=peak(a),
        C10_abs_V=peak(p-tapp),C11_abs_V=peak(n-tapn))

def run(d):
    cases=list(product((60,24),(5,50),('+','-','CM','DM'),(.1,1,10,100),(1,100)))
    rows=[sweep(d,*case) for case in cases]
    save('load_fall.csv',rows)
    # Re-run worst voltage per mode at 5 ns plus a lower-current sensitivity case.
    tests=[]
    charts={}
    for mode in (5,50):
        for key in ('EUT_diff_max_V','J5_50ohm_Vpk'):
            index=max((i for i,r in enumerate(rows) if r['uH']==mode and r['V']==60),key=lambda i:rows[i][key])
            repeat=sweep(d,*cases[index],delta=5)
            err=abs(repeat[key]-rows[index][key])
            print(mode,key,index,rows[index][key],repeat[key],err)
            assert err<.01*rows[index][key]
            tests.append(dict(check=key,**repeat))
        for cap in (.1,1,10,100):
            for supply,start in [(60,2.5),(24,.32)]:
                base=sweep(d,supply,mode,'+',cap,1,initial=start,curves=charts)
                tests.append(dict(check='chart',**base))
                block=sweep(d,supply,mode,'+',cap,1,initial=start,unidirectional=True)
                tests.append(dict(check='ideal_reverse_block',**block))
                if supply==60:
                    assert base==rows[cases.index((60,mode,'+',cap,1))]
                assert block['EUT_diff_min_V']>0 and base['EUT_diff_min_V']>0
    (OUT/'load_chart.json').write_text(json.dumps(charts,separators=(',',':'))+'\n')
    save('load_fall_checks.csv',tests)

if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        run(Path(tmp))
