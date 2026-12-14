"""Recheck the revised trim options in the reduced transient model with a 50 ohm dummy."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from model import save
from protection import event
from robustness import DESIGNS


def run(job):
    design,u,mode,cap,v,start,kind,edge=job
    clamp,pf=DESIGNS[design]
    r=event((v,start,u,mode,cap,edge,kind,5),clamp,8,pf)
    return dict(design=design,**r)


if __name__=="__main__":
    jobs=[]
    for design in ("local56","moved82"):
        jobs.extend((design,u,m,c,24,.32,"fall",1) for u,m,c in product((5,50),("+","-"),(.1,10)))
        jobs.extend((design,50,"+",10,24,.32,"on",e) for e in (100,1000))
        jobs.extend((design,50,"+",c,60,2.5,"fall",1) for c in (.1,10))
    with ThreadPoolExecutor(4) as pool:
        r=list(pool.map(run,jobs))
    assert all(row["valid_load"] for row in r)
    save("trim_pulses.csv",r)
    print(len(r),"pulse cases, no physical safety verdict")
