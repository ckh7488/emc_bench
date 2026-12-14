"""Check modal sensitivity and a direct-channel edge on a dummy load. No equipment control."""
import csv
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import numpy as np
from verify import ROOT,OLD,OUT,BOMS,save,call

def modal(d):
    rows=[]
    src=(OLD/'Scripts/mixed.py').read_text()
    assert src.count('{27*')==1
    for rev,params in BOMS.items():
        (d/'modes.py').write_text(src.replace('{27*','{'+str(params['rt'])+'*'))
        call([sys.executable,'modes.py'],d)
        with (d/'Mixed/modal.csv').open() as stream:
            rr=list(csv.DictReader(stream))
        for mode in ('CM','DM'):
            wanted=[r for r in rr if r['state']==mode and r['assumed_imbalance']=='1']
            for u,fmax in ((5,108),(50,30)):
                rr1=[r for r in wanted if float(r['freq_Hz'])<=fmax*1e6]
                sep=lambda r: float(r['desired_dB'])-float(r['cross_dB'])
                worst=min(rr1,key=sep)
                rows.append(dict(rev=rev,mode=mode,uH=u,min_separation_dB=round(sep(worst),3),
                              at_MHz=float(worst['freq_Hz'])/1e6))
    save('mixed.csv',rows)

def step(d):
    # Reuse the project's assumed diode model. This is a forced EUT waveform,
    # not an application of 60 V to a signal generator or receiver.
    base=(ROOT/'sim/lisn/lisn_transient_60v.cir').read_text()
    diode=base[base.index('.model D_BAV99_QR'):base.index('.ends BAV99_LIMITER')]+'.ends BAV99_LIMITER'
    rows=[]
    for rev,params in BOMS.items():
        for rise,delta,stop in [('10n','0.25n','36u'),('10u','2n','55u'),('1m','20n','1.05m')]:
            circuit=f"""* Forced DC step at coupling tap. Direct to dummy test load, not a safety rating.
.param bavl=.8n bavr=1
{diode}
V0 v 0 PULSE(0 60 10n {rise} {rise} 2m 4m)
Rsrc v a .5
Lsrc a eut 10n
Ctap eut c 100n
Lesl c y 1n
Rt y b {params['rt']}
Rs b 0 39
Tpair b 0 p 0 Z0=50 TD=260p
Lpick p q 10n
Cpost q 0 1.4p
R25 q pad 24.9
R26 pad 0 49.9
R27 pad 0 221
R28 pad j5 23.7
R29 j5 0 221
XD13 j5 0 plus minus BAV99_LIMITER
Vsense plus minus 0
Rload j5 0 50
.options method=gear
.control
set numdgt=12
set wr_singlescale
tran {delta} {stop}
wrdata edge.txt v(j5) i(Vsense) v(y,b) v(q,pad)
quit
.endc
.end
"""
            if rise!='10n':
                # Equivalent low-frequency pi for 260 ps, 50 ohm line. Avoid forcing
                # subnanosecond steps to simulate millisecond edges.
                circuit=circuit.replace('Tpair b 0 p 0 Z0=50 TD=260p','C1t b 0 2.6p\nL1t b p 13n\nC2t p 0 2.6p')
            (d/'edge.cir').write_text(circuit)
            (d/'edge.txt').unlink(missing_ok=True)
            call(['ngspice','-b','edge.cir'],d)
            t,v,amp,rt,r25=np.loadtxt(d/'edge.txt').T
            assert t[-1]>=({'10n':36e-6,'10u':55e-6,'1m':1.05e-3}[rise])*.999 and np.isfinite(v).all()
            def uj(drop,r):
                pw=drop**2/r
                return round(float(np.sum((pw[:-1]+pw[1:])*.5*np.diff(t))*1e6),4)
            rows.append(dict(rev=rev,rise=rise,J5_Vpk=round(max(abs(v)),6),clamp_Apk=round(max(abs(amp)),6),
                tap_R_uJ=uj(rt,params['rt']),R25_uJ=uj(r25,24.9),load_uJ=uj(v,50)))
    save('edge.csv',rows)

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp:
        modal(Path(tmp))
        step(Path(tmp))
