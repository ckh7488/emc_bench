"""Port location study. AC models only, no changes to the shared limiter or BOM."""
from model import network, old, np, rx_models, save, cases, evaluate


def candidate(location,pf,trim,opts):
    data=network(clamp=pf or 3,add_p=trim,add_n=trim,**opts)
    if location!="J5":
        k=data["branches"].index(["D13_3","0",1,.8,pf or 3])
        for path in data["paths"]+data["supply"]:
            if k in path["rlc"]:
                path["rlc"].remove(k)
    return data


def at_receiver(pair,pf):
    y,h=pair
    if pf:
        s=2j*np.pi*old.F
        y=y+1/(1+s*.8e-9+1/(s*pf*1e-12))
    return y,h


def run():
    rx=rx_models()
    result=[]
    scenarios=[("J5",1.2,0),("J5",3,0),("none",0,0),("J1",1.2,0),("J1",3,0)]
    scenarios+=[("J1",pf,c) for pf in (1.2,3) for c in (6.46,6.8,7.14)]
    for name,group,bulk,tol,opts in cases():
        if name not in ("24V_est","bias60_est","filter_stress"):
            continue
        for location,pf,trim in scenarios:
            old.DATA=candidate(location,pf,trim,opts)
            yr,hr=at_receiver(rx[tol],pf if location=="J1" else 0)
            for p in old.DATA[group]:
                u,j,m=p["code"]
                if m not in ("+","-") or (group=="supply" and p["baseline"]["case"]!=name):
                    continue
                n=len(old.F) if u==5 else 2986
                f=old.F[:n]
                Y=old.reduce_lisn(p,f,0,bulk)
                for delay in [None]+[i/2 for i in range(21)]:
                    if delay is None:
                        y,h=.02,np.ones(n)
                    else:
                        th=2j*np.pi*f*delay*1e-9
                        c,s=np.cosh(th),np.sinh(th)
                        d=c+50*yr[:n]*s
                        y,h=(yr[:n]*c+.02*s)/d,hr[:n]/d
                    z=1/(Y[:,0,0]-Y[:,0,3]*Y[:,3,0]/(Y[:,3,3]+y))
                    ratios=z/old.refz(u,f)
                    mag=100*abs(abs(ratios)-1)
                    w=np.argmax(mag)
                    ok=mag[w]<=20
                    lo=hi=phase=iso=""
                    if u==50 or delay is None:
                        loss,mx,ph,isolation,_=old.chain(Y,y,h,f,m,u)
                        assert abs(mx-mag[w])<1e-6
                        if u==50:
                            phase,iso=ph,isolation.min()
                            ok=ok and phase<=11.5 and iso>=40
                        if delay is None:
                            lo=loss[f<=30e6].max()
                            hi=loss[f>30e6].max() if u==5 else ""
                            ok=ok and lo<=1 and (u==50 or hi<=2)
                    result.append(dict(case=name,clamp=location,diode_pF=pf,C14_C15_pF=trim,
                        uH=u,terminal=j,mode=m,delay_ns="J5_50R" if delay is None else delay,
                        max_Z_pct=mag[w],worst_Z_MHz=f[w]/1e6,phase_deg=phase,iso_dB=iso,
                        J5_to30_dB=lo,J5_above30_dB=hi,passed=int(ok)))
    save("cable.csv",result)
    for loc,pf,trim in scenarios:
        q=[r for r in result if (r["clamp"],r["diode_pF"],r["C14_C15_pF"])==(loc,pf,trim)]
        assert len(q)==3*8*22
        p=max(q,key=lambda r:r["max_Z_pct"])
        print(loc,pf,trim,"fail",sum(1-r["passed"] for r in q),"max Z",round(p["max_Z_pct"],4),
              p["case"],p["uH"],p["terminal"],p["mode"],p["delay_ns"],p["worst_Z_MHz"])


def corners():
    rx=rx_models()
    results=[]
    for name,group,bulk,tol,opts in cases():
        if not name.startswith(("end_","mix_")):
            continue
        data=candidate("J1",3,6.8,opts)
        response={tol:at_receiver(rx[tol],3)}
        results.extend(evaluate(data,name,group,bulk,tol,response,True))
    save("moved_corners.csv",results)
    print("J1 + 6.8 pF",len(results),"failures",sum(p["status"]=="FAIL" for p in results))


if __name__=="__main__":
    run()
    corners()
