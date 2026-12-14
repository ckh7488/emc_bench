"""AC check of the matrix reduction against explicit series RLC elements in ngspice."""
from concurrent.futures import ThreadPoolExecutor
from model import RX, old, network, loads, rx_models, save, np


def solve(job,bulk=6,fixture=None):
    data, p, end, src = job
    count = 720 if p["code"][0]==5 else 200
    lines = ["* R5 LISN M2.3, AC only"]
    parts = [data["branches"][i] for i in p["rlc"]] + [["C6_1","0",.0034,2.8,bulk*1e6]]
    for k,(a,b,r,l,c) in enumerate(parts):
        el = [(kind,num) for kind,num in (("R",r),("L",l*1e-9),("C",c*1e-12)) if num]
        for j,(kind,num) in enumerate(el):
            dst = b if j==len(el)-1 else f"mid{k}_{j}"
            lines.append(f"{kind}{k} {a} {dst} {num:.14g}")
            a = dst
    out = "rx"
    if end=="05A":
        lines.extend(fixture if fixture else [RX, "X05 rx out RX4"])
        out = "out"
    lines.append(f"Rload {out} 0 50")
    if src=="dut":
        lines.extend(["Ve eut 0 DC 0 AC 1", "Vg src 0 0", "Vh halt 0 0"])
        current = "i(ve)"
    else:
        lines += ["Ve force 0 DC 0 AC 2", "Reut eut 0 50"]
        for s in ("src","halt"):
            lines.append(f"R{s} {s} {'force' if s==src else '0'} 50")
        current = "v(eut)"
    lines += [".control","set numdgt=12","set wr_singlescale",
              f"ac lin {count} 150k {150*count}k",f"wrdata data.dat v({out}) {current}",
              "quit",".endc",".end"]
    freq,vr,vi,ir,ii=old.spice("\n".join(lines)+"\n")
    assert np.allclose(freq,np.arange(1,count+1)*150000,rtol=0,atol=.001)
    return vr+1j*vi,ir+1j*ii


def run():
    response=rx_models()
    data=network()
    old.DATA=data
    checks=[]
    paths=[p for p in data["paths"] if p["code"][2] in ("+","-")]
    jobs=[(data,p,end,src) for p in paths for end in ("J5_50R","05A")
          for src in (("dut","src","halt") if p["code"][0]==50 else ("dut",))]
    with ThreadPoolExecutor(4) as pool:
        solutions=iter(list(pool.map(solve,jobs)))
    for p in paths:
        u,j,m=p["code"]
        f=old.F[::15]
        if u==50:
            f=f[f<=30e6]
        Y=old.reduce_lisn(p,f,0,6)
        for end,y,h in loads(f,response):
            if end=="05A_5ns":
                continue
            gain,current=next(solutions)
            loss,mag,ph,iso,_=old.chain(Y,y,h,f,m,u)
            z=-1/current
            ratio=z/old.refz(u,f)
            z_calc=1/(Y[:,0,0]-Y[:,0,3]*Y[:,3,0]/(Y[:,3,3]+y))
            err=dict(loss_dB=max(abs(loss+old.db(gain))),Z_ohm=max(abs(z-z_calc)),
                     Z_pct=abs(mag-max(100*abs(abs(ratio)-1))),
                     phase_deg=abs(ph-max(abs(np.angle(ratio,deg=True)))))
            if u==50:
                err["isolation_dB"]=max(max(abs(iso[:,i]+old.db(next(solutions)[0])-old.db(gain)))
                                        for i in range(2))
            assert max(err.values())<.001,(u,j,m,end,err)
            delta={k:f"{v:.6e}" for k,v in err.items()}
            delta.setdefault("isolation_dB","")
            checks.append(dict(uH=u,terminal=j,mode=m,end=end,points=len(f),**delta))
    save("spice_delta.csv",checks)
    print(len(jobs),"AC decks,",len(checks),"paths checked, all deviations < 0.001 in listed units")


if __name__=="__main__":
    run()
