"""Compare RF clamp locations, keeping 01 and 05A CAD and all other components fixed."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from model import rx_models, save, evaluate
from cable import candidate, at_receiver
from protection import event


def small_signal():
    rx=rx_models()
    summary=[]
    for placement in ("J5","none","J1"):
        for pf in ([0] if placement=="none" else [1.2,3.]):
            data=candidate(placement,pf,0,{})
            y,h=at_receiver(rx[0],pf if placement=="J1" else 0)
            result=list(evaluate(data,"location","paths",6,0,{0:(y,h)},True))
            for u,t in product((5,50),("J5_50R","05A","05A_5ns")):
                group=[q for q in result if q["uH"]==u and q["end"]==t]
                assert len(group)==4
                summary.append(dict(clamp=placement,pF=pf,uH=u,end=t,
                    loss_to30_max_dB=max(q["loss_to_30_dB"] for q in group),
                    loss_above30_max_dB=max(q["loss_above_30_dB"] for q in group),
                    max_Z_pct=max(q["max_Z_pct"] for q in group),
                    max_phase_deg=max(q["max_phase_deg"] for q in group) if u==50 else "",
                    iso_min_dB=min(q["iso_dB"] for q in group),
                    fails=sum(q["status"]=="FAIL" for q in group)))
    save("clamp_ac.csv",summary)
    print("AC comparison",len(summary),flush=True)


def pulse(args):
    job,clamp,n,trim=args
    r=event(job,clamp,n,trim)
    r.setdefault("J1_mVpk",r["J5_mVpk"])
    return dict(clamp=clamp,cable_sections=n,C14_C15_pF=trim,**r)


def pulses():
    jobs=[(24,.32,50,'+',.1,1,'fall',5),(24,.32,50,'+',10,1,'fall',5),
          (24,.32,5,'+',.1,1,'fall',5),(24,.32,50,'+',10,100,'on',5),
          (24,.32,50,'+',10,1000,'on',5),(60,2.5,50,'+',.1,1,'fall',5),
          (60,2.5,50,'+',10,1,'fall',5)]
    runs=list(product(jobs,("J5","none","J1"),(0,8),[0]))
    runs+=list(product([jobs[0],jobs[3]],("J5","none","J1"),[16],[0]))
    runs+=list(product(jobs,["J1"],[8],[6.8]))
    with ThreadPoolExecutor(5) as pool:
        result=list(pool.map(pulse,runs))
    for k in range(0,6*len(jobs),6):
        # At zero length, J5 and J1 are the same node.
        assert result[k]["load_mVpk"]==result[k+4]["load_mVpk"]
    save("clamp_events.csv",result)
    print("Pulse comparison",len(result))


if __name__=="__main__":
    small_signal()
    pulses()
