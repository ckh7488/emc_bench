"""Perturb only M4 for the four requested comparisons, keeping R1's original 4P samples."""
import argparse
import csv
import hashlib
import sys
import tempfile
from pathlib import Path

import numpy as np
from verify_link import BRANCH, C0, DEF_S, F, SRC, TEST_LENGTHS, calc, data, get_s, limits, loaded, metrics, monitor, path, save, shield

CASES=[("typ08","typ",.8),("typ125","typ",1.25),("low10","low",1.),("high10","high",1.)]

def low_at_30(g,t,u,m):
    i=np.atleast_1d(np.searchsorted(F,30e6))
    p={key:v[:,None] for key,v in zip(data["keys"],data["p4"])}
    r=p["Rs"]
    gamma=(r-50)/(r+50)
    refl=(g[i]+t[i]**2*gamma/(1-u[i]*gamma))*np.exp(-4j*np.pi*F[i]*m/(.66*C0))
    p["Rs"]=50*(1+refl)/(1-refl)
    z=np.minimum.reduce([abs(calc(4,src,idx=i,**p)[0]) for src in SRC])[:,0]
    return np.flatnonzero(z<130)

def run(folder):
    BRANCH.mkdir(exist_ok=True)
    with DEF_S.with_name("AC_sensitivity.csv").open(encoding="utf-8-sig") as f:
        reference=list(csv.DictReader(f))
    rows=[]
    for stem,profile,scale in CASES:
        p=folder/(stem+".csv")
        g,t,u=get_s(p,True)
        z30=path(g,t,0)[0][np.searchsorted(F,30e6)]
        ref=next(row for row in reference if row["profile"]==profile and float(row["L_factor_C_inverse"])==scale)
        assert abs(z30-complex(float(ref["R30_ohm"]),float(ref["X30_ohm"])))<1e-5
        for m in TEST_LENGTHS:
            term=loaded(g,t,u,m)
            nom=np.minimum.reduce([limits(metrics(4,model,Rs=term(50.))) for model in SRC])
            res,worst=monitor(4,f"{stem}_{m:.2f}m_Rs",term)
            counts={r["margin"]:r["fail"] for r in worst}
            sh=shield(term)
            lows=low_at_30(g,t,u,m)
            rows.append(dict(profile=profile,L_factor_C_inverse=scale,cable_m=m,
                R30_ohm=z30.real,X30_ohm=z30.imag,
                nominal_main_ok=int(nom[:8].min()>=0),nominal_upper_ok=int(nom[8:].min()>=0),
                nominal_Zmin_ohm=130+nom[0],nominal_upper_absphase_deg=20-nom[10],
                n_cases=res["n_cases"],main_ok=res["main_ok"],upper_ok=res["upper_ok"],both_ok=res["both_ok"],
                Zmin_ohm=130+res["Zmin_ohm"],Zlow_fail=counts["Zmin_ohm"],
                upper_absphase_deg=20-res["upper_phase_deg"],upper_phase_fail=counts["upper_phase_deg"],
                min_upper_loss_dB=7.5+res["upper_loss_min_dB"],max_upper_loss_dB=11.5-res["upper_loss_max_dB"],
                upper_loss_fail=counts["upper_loss_min_dB"]+counts["upper_loss_max_dB"],
                shield_n=sh["n"],shield_ok=sh["pass_Z"],shield_min_ohm=sh["Zmin_ohm"],
                Z30_below130_case_zero_based=" ".join(map(str,lows)),
                file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
            print("Zmin",rows[-1]["Zmin_ohm"],"upper abs phase",rows[-1]["upper_absphase_deg"],"shield",sh["pass_Z"],sh["Zmin_ohm"],flush=True)
    save("m4_sensitivity",rows)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir",type=Path,help="Folder containing typ08, typ125, low10 and high10 CSV files")
    args=parser.parse_args()
    if args.dir:
        run(args.dir.resolve())
    else:
        sys.path.insert(0,str(DEF_S.parent))
        from model import export_variants
        with tempfile.TemporaryDirectory() as temp:
            export_variants(Path(temp))
            run(Path(temp))
