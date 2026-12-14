"""Circuit-model comparison only. A 50 ohm resistor terminates every test."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import sys
import numpy as np
from verify import model, here, rx
import protection

model.OUT = here / "results"
base = (rx / "RX4.lib").read_text()
pads = {6: (150, 37.4), 10: (95.3, 71.5), 12: (84.5, 93.1), 16: (68.1, 154)}


def variant(db):
    a, b = pads[db]
    assert "R4 n9 p4 154" in base and "Ld1 n15 " in base
    return base.replace("p3 68.1", f"p3 {a}").replace("p5 68.1", f"p5 {a}").replace("p4 154", f"p4 {b}")


def tone(db):
    a, b = pads[db]
    z = 1 / (1/a + 1/50)
    zin = 1 / (1/a + 1/(z+b))
    loss = -20*np.log10(2*zin/(50+zin)*z/(b+z))
    deck = f"""05 standalone +20 dBm available, 10 MHz
{variant(db)}
Vsig src 0 sin(0 {2*np.sqrt(10)} 10meg)
Rs src rf 50
Xlim rf y RX4
Rload y 0 50
.control
set wr_singlescale
set numdgt=10
tran .2n 5u 3u .2n
wrdata data.dat v(y)
quit
.endc
.end
"""
    t, out = model.old.spice(deck)
    assert t[-1] >= 4.999e-6
    data = np.interp(np.linspace(4e-6, 5e-6, 4096, endpoint=False), t, out)
    return dict(dB=db, shunt_ohm=a, series_ohm=b, pad_loss_dB=loss, input_ohm=zin,
                dBm_out=10*np.log10(np.mean(data**2)/.05), Vpk_out=np.max(abs(data)))


def run(args):
    pad, u, side, cap, v, amps, event, edge, step = args
    deck = protection.event((v, amps, u, side, cap, edge, event, step), "J5", 8, 5.6, deck_only=True)
    deck = deck.replace(protection.RX, variant(pad)).replace("u .1)\n", "u 0)\n")
    deck = deck.replace("v(j1)\nquit", "v(j1) v(xlimit.n15) v(xlimit.n9) v(xlimit.dd1) v(xlimit.dd2) v(xd13.n_junc)\nquit")
    assert variant(pad) in deck and ("u 0)\n" in deck or event=="on")
    t, e, j, load, d1, d2, d13, _, rp, rn, port, clamp, pre, vd1, vd2, vbav = model.old.spice(deck)
    assert t[-1] >= (499.99+edge)*1e-6
    def pk(x): return np.max(abs(x))
    def uj(p): return np.sum((p[1:]+p[:-1])*.5*np.diff(t))*1e6
    if pad in (12, 16) and cap==.1 and event=="fall" and v==24 and side=="+" and amps==2.5 and step==5:
        # Keep the leading edge and baseline recovery on the same time axis.
        ix = np.unique(np.r_[np.arange(0,len(t),200),np.where((t>=18e-6)&(t<=50e-6))[0][::8],
                             np.argmax(abs(load)),np.argmax(e),np.argmin(e)])
        np.savetxt(model.OUT / f"wave_{pad}dB_{u}uH.csv",
                   np.column_stack([t*1e6,e,j,port,clamp,pre,load])[ix],delimiter=",",fmt="%.8g",
                   header="us,DUT_V,J5_V,J1_V,clamp_V,before_pad_V,J2_V", comments="")
    return dict(pad_dB=pad,uH=u,line=side,DUT_uF=cap,V=v,A=amps,event=event,edge_us=edge,step_ns=step,
                DUT_min_V=e.min(),DUT_max_V=e.max(),J5_Vpk=pk(j),J1_Vpk=pk(port),
                clamp_Vpk=pk(clamp),pad_input_Vpk=pk(pre),out_Vpk=pk(load),
                peak_us=t[np.argmax(abs(load))]*1e6,load_uJ=uj(load**2/50),
                BAT_Apk=max(pk(d1),pk(d2)),BAT_uJ=max(uj(d1*vd1),uj(d2*vd2)),
                D13_Apk=pk(d13),D13_uJ=uj(vbav*d13),R35_uJ=uj(rp*rp/4.7),R37_uJ=uj(rn*rn/4.7))


if __name__ == "__main__":
    model.save("pads.csv", [tone(x) for x in pads])
    jobs = [(db,u,"+",.1,24,2.5,"fall",1,5) for db,u in product(pads,[5,50])]
    jobs += [(16,u,s,c,v,i,"fall",1,20) for u,s,c,(v,i) in product(
        [5,50], "+-", [.1,1,10,100], [(24,.32),(24,2.5),(60,2.5)])]
    jobs += [(16,u,s,10,24,.32,k,100,20) for u,s,k in product([5,50], "+-", ["on","off"])]
    with ThreadPoolExecutor(4) as pool:
        for i in range(0,len(jobs),8):
            result = list(pool.map(run,jobs[i:i+8]))
            model.save("pad_pulses.csv" if i==0 else f"events_{i}.csv",result)
            print(i,max(r["out_Vpk"] for r in result),flush=True)
