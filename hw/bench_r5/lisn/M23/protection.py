"""Nonlinear 01 M2.3 checks using the existing switch, core and 05A models."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import argparse
import numpy as np
from model import PARENT, RX, save, network, old

# The source/controller, DUT load, and response of real parts are not known.
# Use a sensitivity envelope and a 50 ohm dummy, never instrument I/O.
SPICE = (PARENT / 'transient.inc').read_text(encoding='utf8')
CORE = SPICE.split('* One side,')[0]
EXTRA = 'i(v.xlimit.vs1) i(v.xlimit.vs2) i(vsense)'


def tone(job):
    idx, freq, rms = job
    path = old.DATA["paths"][idx]
    u, terminal, mode = path["code"]
    deck = old.make_tone(path, freq, rms, cycles=24)
    deck = deck.replace('v(recv)\nquit', f'v(recv) {EXTRA}\nquit')
    t, j, v, d1, d2, d13 = old.spice(deck)
    period = 1e-6 / freq
    assert t[-1] >= 23.99*period
    ts = np.linspace(t[-1]-8*period, t[-1], 4096, endpoint=False)
    sample = np.interp(ts,t,v).reshape(2,-1)
    level = 10*np.log10(np.mean(sample**2,axis=1)/.05)
    pk = t > t[-1]-4*period
    def peak(x):
        return 1000*np.max(abs(x[pk]))
    return dict(uH=u, terminal=terminal, mode=mode, MHz=freq, line_Vrms=rms,
                J5_mVpk=peak(j), load_mVpk=peak(v), load_dBm=level[1],
                BAT_max_mApk=max(peak(d1),peak(d2)), D13_mApk=peak(d13),
                delta_last_4_cycles_dB=level[1]-level[0])


def simulate_tones(pool):
    # Same J3, 5 uH +/- input levels as the previous stress study, plus actual band edges.
    old.DATA = network()
    old.SUB, old.RX = "RX4", RX
    for p in old.DATA["paths"]:
        p["rlc"].append(len(old.DATA["branches"]))
    old.DATA["branches"].append(["C6_1","0",.0034,2.8,6e6])
    jobs = list(product([0,1], [1,30], [.001,.08,.1,.5,1.,2.]))
    jobs += [(i, f, a) for i,p in enumerate(old.DATA['paths']) if p["code"][2] in ("+","-")
             for f in [.15,108 if p["code"][0]==5 else 30] for a in (.001,.08)]
    jobs += list(product([2,3],[1,30],[.001,.08]))
    results = list(pool.map(tone,jobs))
    save('sine.csv', results)
    print("CW", len(results), "max final drift dB",max(abs(q["delta_last_4_cycles_dB"]) for q in results), flush=True)


def line_sections(count):
    # 50 ohm line, 5 ns one way. Divide Z0*td, td/Z0 and 0.1 ohm into pi sections.
    net=[]
    for k in range(count):
        a="j5" if k==0 else f"ncab{k}"
        b="j1" if k==count-1 else f"ncab{k+1}"
        net.extend([f"Cleft{k} {a} 0 {50/count}p", f"Rcable{k} {a} rcab{k} {.1/count}",
                    f"Lcable{k} rcab{k} {b} {250/count}n", f"Cright{k} {b} 0 {50/count}p"])
    return "\n".join(net)


def event(job, clamp="J5", cable=0, trim_pf=0, deck_only=False):
    v, start, u, mode, cap, edge, kind, step = job
    cp, cn, c6 = (1450, 2200, 6) if v==24 else (550, 2200, 3)
    # Mirror the M2.2a reduced two-line model. C6 is on the + input only.
    line = SPICE.split('* One side,')[1].split('\n',1)[1]
    line = line.replace('.subckt line f z e tap','.subckt line f z e tap params: cpk=2.2u')
    line = line.replace('Ctap e a4 100n','Ctap e a4 {cpk}')
    line = line.replace('Rtap a4 tap 30','Rtap a4 tap 4.7').replace('Rsh tap 0 39','Rsh tap 0 620')
    assert 'Rsh tap 0 620' in line and 'Rtap a4 tap 4.7' in line and '{cpk}' in line
    deck = CORE + line + f"""
Rp v fp .08
Rn 0 fn .03
C6 fp 0 {c6}u
Xp fp zp ep tp line cpk={cp}n
Xn fn zn en tn line cpk={cn}n
Resr ep x .05
Cdut x en {cap}u
"""
    if trim_pf:
        deck += f"C14 tp 0 {trim_pf}p\nC15 tn 0 {trim_pf}p\n"
    if kind=='fall':
        deck += f"Vdc v 0 {v}\nIload ep en PWL(0 {start} 20u {start} {20+edge}u .1)\n"
    else:
        a,b = (0,v) if kind=='on' else (v,0)
        deck += f"Vdc v 0 PWL(0 {a} 20u {a} {20+edge}u {b})\nRdut ep en {v/start}\n"
    for k in 'pn':
        deck += (f"Rjp{k} f{k} link{k} .02\nLjp{k} link{k} z{k} 9n\n" if u==5 else f"Cjp{k} f{k} z{k} 1p\n")
    if mode in ('+','-'):
        selected, idle = ('tp','tn') if mode=='+' else ('tn','tp')
    else:
        deck += """XT1 tn ct tp d100 nc1 0 TT1_KK81
XT2 ct 0 nc2 c100 nc3 0 TT1_KK81
R19 c100 cm 71.5
R20 cm 0 71.5
R22 d100 dm 71.5
R23 dm 0 71.5
"""
        selected, idle = ('cm','dm') if mode=='CM' else ('dm','cm')
    end = 500 + edge
    assert clamp in ("J5","none","J1")
    rx_in = "j1" if cable else "j5"
    wire = line_sections(cable)
    diode = ("RidleSense plus 0 1Meg" if clamp=="none" else
             f"XD13 {'j5' if clamp=='J5' else rx_in} 0 plus minus BAV99_LIMITER")
    deck += f"""Ridle {idle} 0 49.9
Rpick {selected} pin .035
Lpick pin q 10n
R25 q pad .025
R28 pad j5 .025
{wire}
{diode}
Vsense plus minus 0
{RX}
Xlimit {rx_in} recv RX4
Rload recv 0 50
.options method=gear reltol=2e-5
.control
set numdgt=12
set wr_singlescale
tran {step}n {end}u 0 {step}n
wrdata data.dat v(ep,en) v(j5) v(recv) {EXTRA} i(vdc) v(xp.a4,tp) v(xn.a4,tn) v({rx_in})
quit
.endc
.end
"""
    if deck_only:
        return deck
    t,e,j,b,d1,d2,d13,src,rp,rn,port = old.spice(deck)
    assert t[-1]>= (end-.01)*1e-6 and abs(j[0])<.001
    if kind=="fall":
        assert abs(e[0]-v)<1
    def peak(x):
        return np.max(abs(x))
    def energy(p):
        return np.sum((p[1:]+p[:-1])*.5*np.diff(t))*1e6
    return dict(kind=kind,V=v,A=start,uH=u,mode=mode,DUT_uF=cap,edge_us=edge,step_ns=step,
                DUT_min_V=e.min(),DUT_max_V=e.max(),J5_mVpk=peak(j)*1e3,load_mVpk=peak(b)*1e3,
                load_uJ=energy(b*b/50),BAT_max_mApk=1e3*max(peak(d1),peak(d2)),D13_mApk=1e3*peak(d13),
                supply_Apk=peak(src),R35_uJ=energy(rp*rp/4.7),R37_uJ=energy(rn*rn/4.7),
                valid_load=int(kind!='fall' or e.min()>0),
                **({"J1_mVpk":peak(port)*1e3} if cable else {}))


def events(pool):
    jobs = [(24,.32,u,m,c,t,'fall',40) for u,m,c,t in
            product([5,50],['+','-','CM','DM'],[.1,1,10,100],[1,100])]
    jobs += [(v,2.5,u,m,c,1,'fall',40) for v,u,m,c in
             product([24,60],[5,50],['+','-','CM','DM'],[.1,10])]
    jobs += [(24,.32,u,m,10,t,k,50) for u,m,t,k in
             product([5,50],['+','-'],[100,1000],['on','off'])]
    results = list(pool.map(event,jobs))
    save("events.csv",results)
    print("Events",len(results),flush=True)
    selected = set()
    for kind in ("fall","on","off"):
        for v,a in ((24,.32),(24,2.5),(60,2.5)):
            subset = [i for i,q in enumerate(results) if q["kind"]==kind and q["valid_load"] and q["V"]==v and q["A"]==a]
            if subset:
                for k in ("load_mVpk","DUT_max_V","BAT_max_mApk"):
                    selected.add(max(subset,key=lambda i:results[i][k]))
    selected=sorted(selected)
    check = list(pool.map(event,[(*jobs[i][:-1],5) for i in selected]))
    for i,q in zip(selected,check):
        for k in ("load_mVpk","DUT_max_V","BAT_max_mApk"):
            q['delta_'+k] = q[k]-results[i][k]
    save("refined.csv",check)
    print("Refined",len(check),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument("--jobs",type=int,default=4)
    parser.add_argument("--only",choices=["sine","events","all"],default="all")
    args=parser.parse_args()
    with ThreadPoolExecutor(args.jobs) as pool:
        if args.only!="events":
            simulate_tones(pool)
        if args.only!="sine":
            events(pool)

