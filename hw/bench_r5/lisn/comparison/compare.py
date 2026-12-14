"""Matched, offline LISN load steps. No instrument connection or CAD changes."""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, replace
from functools import lru_cache
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "M24"))
from verify import model as m, rx
import protection as pt
import numpy as np

RX = (rx / "RX4.lib").read_text(encoding="utf8")
D13 = pt.CORE.split(".subckt TT1")[0]
OUT = HERE / "results"
T0 = 20
MODELS = [("direct", 0)] + list(product(("Tek", "M24", "trial"), (5, 50)))


@dataclass(frozen=True)
class Case:
    model: str
    uH: int
    V: int = 24
    A: float = 2.5
    C_uF: float = .1
    edge_us: int = 1
    side: str = "+"
    end: str = "05A"
    event: str = "fall"
    source: str = "normal"
    wire_nH: float = 100
    esr: float = .05
    step_ns: float = 50
    port: str = "J3"
    option: str = "base"
    sections: int = 8
    tail: float = 1
    remaining_A: float = 0


def fixture(q):
    # Floating source, same local negative input bond and leads for all variants.
    v0 = 0 if q.event == "on" else q.V
    v1 = 0 if q.event == "off" else q.V
    r, l = {"normal": (.05, 100), "stiff": (.005, 10), "soft": (.2, 500),
            "oneway": (.05, 100)}[q.source]
    lines = [f"Vdc raw rtn PWL(0 {v0} {T0}u {v0} {T0+q.edge_us}u {v1})"]
    if q.source == "oneway":
        # Sensitivity: idealized non-sinking supply and finite local reservoir.
        lines.extend([f"Bpos raw reg I=max(v(raw,reg),0)/{r}", "Rleak reg rtn 10meg",
                      "Rout reg co .02", "Cout co rtn 100u"])
    else:
        lines.append(f"Rps raw reg {r}")
    for sign, rail in zip("pn", ("reg", "rtn")):
        lines += [f"Rin{sign} {rail} s{sign} .01", f"Lin{sign} s{sign} in{sign} {l}n",
                  f"Rto{sign} out{sign} w{sign} .01", f"Lto{sign} w{sign} dut{sign} {q.wire_nH}n"]
    lines += [f"Rcap dutp cap {q.esr}", f"Cdut cap dutn {q.C_uF}u"]
    if q.event == "fall":
        lines.append(f"Iload dutp dutn PWL(0 {q.A} {T0}u {q.A} {T0+q.edge_us}u {q.remaining_A})")
    elif q.event == "start_load":
        # Conductance ramps from zero. There is no current source forcing negative terminal voltage.
        lines += [f"Vctl ct 0 PWL(0 0 {T0}u 0 {T0+q.edge_us}u 1)", f"Bload dutp dutn I=v(dutp,dutn)*{q.A/q.V}*v(ct)"]
    else:
        lines.append(f"Rdut dutp dutn {q.V/q.A}")
    return lines


def commercial(q):
    # V1.0 Fig. 1 and V1.7 Picture 1. No invented diode/GDT knee for TBL0510-1.
    lines = ["Rbond inn g 1m", "Lbond g 0 1n"]
    if q.model == "direct":
        return lines + ["Vp inp outp 0", "Vn inn outn 0"]
    cs, cc, dcr = (1, .1, .040) if q.uH == 5 else (8, .5, .045)
    if q.option == "fit150":
        # Hypothetical single pole matching ONE published voltage ratio. Not a BOM estimate.
        h = 10**(-(0.29 if q.uH == 5 else 0.56)/20)
        cc = 1e6 / (2*np.pi*150000*(1000/21)*np.sqrt(h**-2 - 1))
    if q.option == "lower_dcr":
        dcr = .005
    for s in "pn":
        # Shared plate, both hot paths in series with the respective conductors.
        lines += [f"Cs{s} in{s} 0 {cs}u", f"Rl{s} in{s} a{s} {dcr}",
                  f"Lmain{s} a{s} out{s} {q.uH}u", f"Ccouple{s} out{s} tap{s} {cc}u",
                  f"Rbleed{s} tap{s} 0 1k"]
        if q.option == "hp":
            assert q.uH == 50
            lines.append(f"Lhp{s} tap{s} 0 1m")
        if q.option == "same_D13":
            assert q.uH == 5
            lines += [f"Xtest{s} tap{s} 0 xp{s} xn{s} BAV99_LIMITER", f"Vtest{s} xp{s} xn{s} 0"]
    active, idle = ("p", "n") if q.side == "+" else ("n", "p")
    return lines + [f"Vmeas tap{active} rf 0", f"Ridle tap{idle} 0 50"]


@lru_cache(None)
def board(u, side, port, v, variant, trim):
    # Use the project power-path RLC estimate, M2.4 BOM, bias estimates and explicit nonlinear D13.
    cp, c6, bulk, feed = (1450, 6, 3.6, .70) if v == 24 else (550, 3, 2.5, .40)
    if variant == "nominal_C":
        cp, c6, bulk, feed = 2200, 10, 4.7, 1
    d = m.network(add_p=trim, add_n=trim, cp=cp, cn=2200)
    p = next(p for p in d["paths"] if p["code"] == [u, port, side])
    # The inactive DUT's 50 ohm load belongs only in the *AC* fixture.
    parts = [d["branches"][i] for i in p["rlc"]]
    parts.remove(["ealt", "0", 50, 0, 0])
    parts.remove(["D13_3", "0", 1, .8, 3])
    parts.append(["C6_1", "0", .0034, 2.8, c6*1e6])
    pins = ["inp", "inn", "outp", "outn"] if side == "+" else ["inn", "inp", "outn", "outp"]
    names = dict(zip(["src", "halt", "eut", "ealt"], pins), rx="rf")
    assert all(any(a == tag and b == node for a,b,*_ in parts) for tag,node in
               zip(("src","halt","eut","ealt"),[k+"_"+n for k in (("J1" if port=="J3" else "J2"),port) for n in ("12" if side=="+" else "21")]))
    lines = []
    for k, (a,b,r,l,c) in enumerate(parts):
        if a in ("C2_1", "C3_1", "C4_1", "C5_1") and c == 4700000:
            c = bulk*1e6
        if a in ("Y7","Y8") and c == 955000:
            c = feed*1e6
        a, b = names.get(a,a), names.get(b,b)
        elements = [(z,x) for z,x in (("R",r),("L",l*1e-9),("C",c*1e-12)) if x]
        for j,(z,x) in enumerate(elements):
            dst = b if j == len(elements)-1 else f"mid{k}_{j}"
            lines.append(f"{z}{k} {a} {dst} {x:.14g}")
            a = dst
    for i in (17,18):
        x = f"v(D{i}_1,D{i}_2)"
        lines.append(f"Btv{i} D{i}_1 D{i}_2 I=(max({x}-41.2,0)-max(-{x}-41.2,0))/5")
    return lines + ["XD13 D13_3 0 plus minus BAV99_LIMITER", "Vbav plus minus 0"]


def frozen_trial():
    # Frozen exploratory full-winding bidirectional steering circuit. No layout or BOM change.
    lines = [f".model Dsr D(Is={np.exp(-1.05/.045)} N=1.74 Rs=.35 Cjo=2p tt=5n bv=75 ibv=2u)"]
    for i in (0,1):
        lines += [f"Rret{i} JP{i+1}_1 ra{i} .06", f"Lret{i} ra{i} rb{i} 80n",
                  f"Le{i} C{12+i}_1 ea{i} 4n", f"Vd{i} ea{i} da{i} 0",
                  f"Rdec{i} rb{i} rc{i} .1", f"Ldec{i} rc{i} rd{i} 3n", f"Cdec{i} rd{i} 0 1.4u"]
        for z in "ab":
            lines += [f"Dcatch{i}{z} da{i} rb{i} Dsr", f"Dup{i}{z} rb{i} da{i} Dsr"]
    return lines


def deck(q):
    ours = q.model in ("M24","trial")
    lines = ["* Paired comparison, floating DC supply, local bond, no connected receiver", D13, *fixture(q)]
    obs = dict(dut="v(dutp,dutn)", pin="v(inp,inn)", lug="v(outp,outn)", src="i(vdc)")
    if ours:
        lines += board(q.uH, q.side, q.port, q.V, q.option, 0 if q.model == 'trial' else 5.6)
        obs.update(d13="i(vbav)", vb="v(xd13.n_junc)", c10="v(c10_1,c10_2)", c11="v(c11_1,c11_2)",
                   d17="v(d17_1,d17_2)", d18="v(d18_1,d18_2)", rp="v(r35_1,r35_2)", rn="v(r37_1,r37_2)",
                   rail="v(q1_2)", p1="v(jp1_1,jp2_1)")
        if q.model == "trial":
            lines += frozen_trial()
            obs.update(i0="i(vd0)", i1="i(vd1)", v0="v(da0,rb0)", v1="v(da1,rb1)")
    else:
        lines += commercial(q)
    if q.uH:
        lines.append(pt.line_sections(q.sections).replace("j5 ", "rf "))
        obs.update(rf="v(rf)", cable="v(j1)")
        if q.end == "05A":
            lines += [RX, "Xlimit j1 recv RX4", "Rload recv 0 50"]
            obs.update(load="v(recv)", i1b="i(v.xlimit.vs1)", i2b="i(v.xlimit.vs2)",
                       v1b="v(xlimit.dd1)", v2b="v(xlimit.dd2)")
        else:
            assert q.end == "50R"
            lines.append("Rload j1 0 50")
    tol = " abstol=1n" if q.event == "start_load" or q.source == "oneway" else ""
    end = T0 + q.edge_us + q.tail*max(360, 180*np.sqrt(q.C_uF))
    lines += [".options method=gear reltol=2e-5"+tol, ".control", "set wr_singlescale", "set numdgt=11",
              f"tran {q.step_ns}n {end:.9g}u 0 {q.step_ns}n", "wrdata data.dat " + " ".join(obs.values()),
              "quit", ".endc", ".end"]
    return "\n".join(lines)+"\n", obs, end


def width(t, x, level):
    """Total time and width of the lobe containing the maximum, linearly interpolated."""
    high = x > level
    if not high.any():
        return 0., 0.
    k, = np.where(high[1:] != high[:-1])
    crossing = t[k] + (t[k+1]-t[k])*(level-x[k])/(x[k+1]-x[k])
    edges = np.r_[t[0] if high[0] else [], crossing, t[-1] if high[-1] else []].reshape(-1,2)
    spans = edges[:,1]-edges[:,0]
    return sum(spans), spans[np.searchsorted(edges[:,1],t[x.argmax()])]


def solve(q, waveform=False):
    net, obs, end = deck(q)
    t, *vectors = m.old.spice(net)
    t = t*1e6-T0
    assert t[-1] > end-T0-.001 and np.all(np.diff(t)>0), q
    x = dict(zip(obs,vectors,strict=True))
    if waveform:
        return t, x
    e = x["dut"]
    delta = e.max()-q.V
    over, main = width(t,e,q.V+delta/2) if delta>1e-5 else (0,0)
    pk = lambda y: float(np.max(np.abs(y)))
    uj = lambda y: np.trapezoid(y,t)
    inputs = asdict(q)
    if not q.remaining_A and q.option != "fit150":
        inputs.pop("remaining_A")
    row = dict(**inputs, end_us=t[-1], start_V=e[0], min_V=min(e), peak_V=max(e), excess_V=delta,
               at_us=t[e.argmax()], half_us=main, half_total_us=over,
               over_28p8_us=width(t,e,28.8)[0] if q.V == 24 else "",
               supply_max_V=max(x["pin"]), terminal_max_V=max(x["lug"]), supply_Apk=pk(x["src"]),
               final_V=e[-1], last20us_Vpp=np.ptp(e[t>t[-1]-20]))
    if q.uH:
        assert abs(x["rf"][0])<.001, q
        y = x["load" if q.end == "05A" else "cable"]
        row.update(RF_Vpk=pk(x["rf"]), cable_Vpk=pk(x["cable"]), load_Vpk=pk(y),
                   load_half_us=width(t,abs(y),pk(y)/2)[1], load_uJ=uj(y*y/50),
                   load_over_1V_us=width(t,abs(y),1)[0])
        if q.end == "05A":
            row.update(BAT_Apk=max(pk(x["i1b"]),pk(x["i2b"])),
                       BAT_uJ=max(uj(x["i1b"]*x["v1b"]),uj(x["i2b"]*x["v2b"])))
    if "d13" in x:
        i = x["d13"]
        row.update(D13_Apk=pk(i), D13_uJ=uj(i*x["vb"]), D13_over_0p5A_us=width(t,abs(i),.5)[0],
                   C10_Vpk=pk(x["c10"]), C11_Vpk=pk(x["c11"]), D17_18_Vpk=max(pk(x["d17"]),pk(x["d18"])),
                   R35_37_uJ=max(uj(x["rp"]**2),uj(x["rn"]**2))/4.7,
                   Q1_D_Vpk=pk(x["rail"]), FIL_Vpk=pk(x["p1"]))
    if "i0" in x:
        row.update(trial_Apk=max(pk(x["i0"]),pk(x["i1"])),
                   trial_uJ=max(uj(x["i0"]*x["v0"]),uj(x["i1"]*x["v1"])))
    return row


def cases(group):
    def matched(**kw):
        for label,u in MODELS:
            yield Case(label,u,**kw)
    if group == "grid":
        for v,i,c,s in product((24,60),(.32,2.5),(.1,1,10,100),(1,100,500)):
            yield from matched(V=v,A=i,C_uF=c,edge_us=s)
    elif group == "current":
        for v,c,s in product((24,60),(.1,1,10,100),(1,10,100)):
            yield from matched(V=v,A=1,C_uF=c,edge_us=s)
    elif group == "rf":
        for v,(i,c,s),sign,end in product((24,60),((.32,10,100),(2.5,.1,1)), "+-", ("50R","05A")):
            for q in matched(V=v,A=i,C_uF=c,edge_us=s,side=sign,end=end):
                if q.uH: yield q
    elif group == "wiring":
        for v,(i,c,s),source,nH in product((24,60),((.32,10,100),(2.5,.1,1)),
                 ("normal","stiff","soft","oneway"), (10,400)):
            yield from matched(V=v,A=i,C_uF=c,edge_us=s,source=source,wire_nH=nH)
    elif group == "ramps":
        for v,k,s in product((24,60),("on","off","start_load"),(100,2000)):
            yield from matched(V=v,A=.32,C_uF=10,edge_us=s,event=k,step_ns=100)
    elif group == "partial":
        # Continued operation and a partial load reduction instead of complete removal.
        for v, (i,j), c, s in product((24,60), ((.32,.1),(1,.32)), (1,10,100), (10,100)):
            yield from matched(V=v,A=i,remaining_A=j,C_uF=c,edge_us=s)
    elif group == "fit":
        for v,u,(i,j,c,s) in product((24,60),(5,50),((.32,.1,10,100),(2.5,0,.1,1),(1,0,10,1))):
            yield Case("Tek",u,V=v,A=i,remaining_A=j,C_uF=c,edge_us=s,option="fit150")
    elif group == "tail":
        # Check whether later ringing alters the peak or the main-lobe width.
        for v,c,s in product((24,60),(1,10),(1,100)):
            yield from matched(V=v,C_uF=c,edge_us=s,tail=6)
    elif group == "sensitivity":
        for v in (24,60):
            for q in matched(V=v):
                if q.model == "Tek":
                    yield replace(q, option="hp" if q.uH==50 else "same_D13")
                    if q.uH == 50: yield replace(q, option="lower_dcr")
                if q.model in ("M24","trial"):
                    yield replace(q, option="nominal_C")
                    yield replace(q, port="J4")
                    yield replace(q, esr=.2)
                yield replace(q, step_ns=5, sections=16)
                yield replace(q, step_ns=10)
                yield replace(q, A=.32,C_uF=10,edge_us=100,step_ns=10)
                yield replace(q, C_uF=100,tail=2)


def run(group, workers):
    jobs = list(cases(group))
    if not jobs:
        raise ValueError(f"Unknown comparison group {group!r}")
    path = OUT / (group+".csv")
    OUT.mkdir(exist_ok=True)
    with ThreadPoolExecutor(workers) as pool, path.with_suffix(".tmp").open("w",newline="",encoding="utf8") as dst:
        fields = None
        for i,r in enumerate(pool.map(solve,jobs),1):
            if fields is None:
                fields = list(r)+("RF_Vpk cable_Vpk load_Vpk load_half_us load_uJ load_over_1V_us BAT_Apk BAT_uJ "
                               "D13_Apk D13_uJ D13_over_0p5A_us C10_Vpk C11_Vpk D17_18_Vpk R35_37_uJ "
                               "Q1_D_Vpk FIL_Vpk trial_Apk trial_uJ").split()
                w = csv.DictWriter(dst,list(dict.fromkeys(fields)),lineterminator="\n")
                w.writeheader()
            w.writerow({k: round(float(x),8) if isinstance(x,(float,np.floating)) else x for k,x in r.items()})
            if i%28 == 0:
                print(group,i,len(jobs),flush=True)
                dst.flush()
    path.with_suffix(".tmp").replace(path)
    print(path.name,len(jobs),flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--workers", type=int, default=8)
    cli.add_argument("groups", nargs="*", default=["grid","current","rf","ramps","wiring","sensitivity","partial","tail","fit"])
    args = cli.parse_args()
    for name in args.groups:
        run(name, args.workers)
