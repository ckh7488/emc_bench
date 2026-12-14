"""Validate the results against independent SPICE decks at the worst loaded paths."""
from model import HERE, OUT, rows, save, np, old, RX, rx_models, evaluate
from cable import candidate, at_receiver
import robustness as sweep
from crosscheck import solve


def summary(records):
    a5=[r for r in records if r["uH"]=="5"]
    a50=[r for r in records if r["uH"]=="50"]
    def worst(k,sub=records,cmp=max):
        return cmp(float(x[k]) for x in sub)
    return dict(rows=len(records),J5_fails=sum(int(r["J5_ok"])==0 for r in records),
        joint_fails=sum(int(r["overall_ok"])==0 for r in records),
        loss_low_dB=worst("J5max_dB"),loss_high_dB=worst("J5high_dB",a5),
        Z5_pct=worst("Z",a5),Z50_pct=worst("Z",a50),phase_deg=worst("phase",a50),
        isolation_dB=worst("iso",a50,min))


def check_spice(r,metric):
    design=r["design"]
    p=sweep.parameters(r["group"],int(r["V"]),int(r["index"]))
    old.DATA,(y0,h)=sweep.build(p,design)
    u=int(r["uH"])
    path,=[a for a in old.DATA["paths"] if a["code"]==[u,r["port"],r["mode"]]]
    f=old.F[::15]
    if u==50:
        f=f[f<=30e6]
    Y=old.reduce_lisn(path,f,0,p["C6_uF"])
    delay=r[metric+"_ns"]
    fixture=[]
    if delay=="J5":
        y=.02
        end="J5_50R"
    else:
        end="05A"
        line="rx"
        if float(delay)>0:
            fixture.append(f"Ttest rx 0 recv 0 Z0={p['Z0']} TD={delay}n")
            line="recv"
        if sweep.DESIGNS[design][0]=="J1":
            fixture.extend([f"Rcl {line} nc1 1","Lcl nc1 nc2 .8n",f"Ccl nc2 0 {p['D13_pF']}p"])
        src=RX
        for i in range(1,5):
            src=src.replace(f" c{i} 100n", f" c{i} {100+5*p['rx_sign']}n")
        fixture.extend([src,f"X05 {line} out RX4"])
        y=sweep.port(f,y0[::15][:len(f)],p["Z0"])[1+int(2*float(delay))]
    def net(source):
        return solve((old.DATA,path,end,source),p["C6_uF"],fixture)
    gain,current=net("dut")
    z=-1/current
    z_calc=1/(Y[:,0,0]-Y[:,0,3]**2/(Y[:,3,3]+y))
    dz=max(abs(z_calc-z))
    result=dict(design=design,metric=metric,uH=u,group=p["group"],V=p["V"],index=p["index"],
                port=r["port"],mode=r["mode"],ns=delay,Z0=p["Z0"],points=len(f),Z_delta_ohm=f"{dz:.6e}",
                iso_delta_dB="")
    assert dz<.001,result
    if u==50:
        iso=old.chain(Y,y,np.ones(len(f)),f,r["mode"],u)[3]
        dg=max(max(abs(iso[:,i]+old.db(net(src)[0])-old.db(gain))) for i,src in enumerate(("src","halt")))
        assert dg<.001,(result,dg)
        result["iso_delta_dB"]=f"{dg:.6e}"
    return result


def stress():
    """Re-run both archived geometry extremes on each candidate, outside the part tolerance study."""
    rx=rx_models()
    out=[]
    for design,(location,trim) in sweep.DESIGNS.items():
        for sign in (-1,1):
            pf=1.2 if sign>0 else 4.
            rs,rp=sweep.PICKUP.get(design,(4.7,620))
            opts=dict(trace=1+.15*sign,plane=1-.15*sign,cp=550,rs=rs/4.7,rp=rp/620)
            data=candidate(location,pf,trim,opts)
            response={0:at_receiver(rx[0],pf if location=="J1" else 0)}
            records=list(evaluate(data,"geometry"+str(sign),"paths",3,0,response,True))
            assert len(records)==24
            bad=[r for r in records if r["status"]=="FAIL"]
            out.append(dict(design=design,series_pct=sign*15,shunt_pct=-sign*15,diode_pF=pf,
                            failures=len(bad),max_Z5_pct=max(r["max_Z_pct"] for r in records if r["uH"]==5),
                            max_Z50_pct=max(r["max_Z_pct"] for r in records if r["uH"]==50)))
    save("joint_stress.csv",out)


def verify():
    totals=[]
    checks=[]
    sweep.init(rx_models())
    inputs=rows(OUT/"joint_inputs.csv")
    assert len(inputs)==len(list(sweep.trials()))
    for q,case in zip(inputs,sweep.trials()):
        for k,v in sweep.parameters(*case).items():
            assert (q[k]==v if isinstance(v,str) else abs(float(q[k])-v)<1e-6),(case,k)
    for design in sweep.DESIGNS:
        data=rows(OUT/f"joint_{design}.csv")
        keys={(a["group"],a["V"],a["index"],u,j,m) for a in inputs
              for u in ("5","50") for j in ("J3","J4") for m in ("+","-")}
        for r in data:
            assert r["design"]==design and int(r["points"])==(10786 if r["uH"]=="5" else 2986)
            keys.remove(tuple(r[k] for k in ("group","V","index","uH","port","mode")))
            ok=float(r["J5max_dB"])<=1 and float(r["J5_Z_pct"])<=20
            if r["uH"]=="50":
                ok=ok and float(r["J5_phase_deg"])<=11.5 and float(r["J5_iso_dB"])>=40
            else:
                ok=ok and float(r["J5high_dB"])<=2
            assert int(r["J5_ok"])==int(ok)
            ok=ok and float(r["Z"])<=20
            if r["uH"]=="50":
                ok=ok and float(r["phase"])<=11.5 and float(r["iso"])>=40
            assert int(r["overall_ok"])==int(ok)
        assert not keys
        for group in ("all","mixed","ends","stack","cable","cross","extra"):
            subset=data if group=="all" else [r for r in data if r["group"]==group]
            totals.append(dict(design=design,group=group,**summary(subset)))
        for u,k in (("5","Z"),("50","Z"),("50","phase"),("50","iso")):
            comparator=min if k=="iso" else max
            key=comparator([r for r in data if r["uH"]==u], key=lambda r:float(r[k]))
            checks.append(check_spice(key,k))
    save("joint_summary.csv",totals)
    save("joint_spice.csv",checks)
    print(len(checks),"loaded-path comparisons passed on the independent 150 kHz SPICE grid")
    for q in totals:
        if q["group"]=="all":
            print(q)


def trial():
    from check_assembly import parse, first, items
    board=parse(HERE/"lisn_main.kicad_pcb")
    fp={first(obj,"property")[2]:obj for obj in items(board,"footprint")}
    assembly={r["ref"]:r["method"] for r in rows(HERE/"assembly.csv")}
    changes=rows(HERE/"trial_56.csv")
    assert [r["ref"] for r in changes]==["C14","C15"] and assembly["D13"]=="SMT"
    for r in changes:
        k=r["ref"]
        assert assembly[k]==r["baseline"]=="DNP" and r["trial_method"]=="HAND"
        assert float(r["nominal_pF"])==sweep.DESIGNS["local56"][1] and r["tolerance_pct"]=="5"
        assert "1206" in fp[k][1] and "dnp" in first(fp[k],"attr")
        pads=items(fp[k],"pad")
        assert len(pads)==2 and all("F.Mask" in first(p,"layers") and
                                    "F.Paste" not in first(p,"layers") for p in pads)
    assert len(rows(OUT/"trim_pulses.csv"))==24
    for tag in ("local56","moved82"):
        assert all(x["overall_ok"]=="1" for x in rows(OUT/f"joint_{tag}.csv"))
    old_points={(q["uH"],q["terminal"],q["mode"],float(q["MHz"])):float(q["loss_dB"])
                for q in rows(OUT/"samples.csv") if q["end"]=="J5_50R"}
    for pt in rows(OUT/"vendor_points.csv"):
        key=(pt["uH"],pt["port"],pt["mode"],float(pt["MHz"]))
        if pt["design"]=="M23" and pt["bias"]=="24V_est":
            assert abs(old_points[key]-float(pt["J5_dB"]))<1e-6
    print("C14/C15 and D13, base loss table and trial results verified")


if __name__=="__main__":
    verify()
    stress()
    trial()
