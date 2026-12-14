"""R5. Screen R1 or investigate reversible retuning on the 4P assembly without changing the PCB.

Run with Python 3.12, NumPy and ngspice on PATH, or --variants from the limiter check.
"""
import argparse, csv, hashlib, itertools, sys, tempfile
from pathlib import Path

import numpy as np
from verify_link import BRANCH, DEF_S, F, LOW, SRC, TEST_LENGTHS, data, db, get_s, limits, loaded, metrics, save
from sensitivity import CASES

BASE={str(s):v[:,None] for s,v in zip(data['keys'],data['p4'])}
LOW_IDS=np.array([1442,1443,1446,1447,1458,1459,1462,1463])
ID=np.arange(1920)

def assess(term,ids,kind):
    """Compute each limiting margin at every frequency and both common-mode models."""
    margins=[]
    for start in range(0,len(ids),32):
        batch=ids[start:start+32]
        p={k:v[batch] for k,v in BASE.items()}
        p['Rs']=term(p['Rs'])
        if kind=='Ci_bound_9pF':
            # This is a model sensitivity perturbation. Only derived Ci, never a suggested shunt.
            p['Ci']=np.minimum(9.,p['Ci'])
        variants=[p]
        if kind=='R51_56R2':variants=[dict(p,Rt=56.2*a)for a in (.999,1,1.001)]
        if kind=='C51_36pF':variants=[dict(p,Ct=36*a)for a in (.99,1,1.01)]
        if kind=='L51_150nH':variants=[dict(p,Ls=p['Ls']+150*a-120)for a in (.98,1,1.02)]
        margins.append(np.minimum.reduce([limits(metrics(4,src,**v))for src in SRC for v in variants]))
    return np.hstack(margins)

def data_row(name,cable,group,tool,m):
    main=(m[:8].min(0)>=0)
    upper=(m[8:].min(0)>=0)
    a=m.min(1)
    return dict(RX=name,cable_m=cable,scope=group,case=tool,count=m.shape[1],
                main=int(main.sum()),reference=int(upper.sum()),both=int((main&upper).sum()),
                Zmin_ohm=130+a[0],Zmax_ohm=170-a[1],abs_phase_deg=20-a[2],
                loss_min_dB=8.5+a[3],loss_max_dB=10.5-a[4],min_AE_margin_dB=min(a[5:8]),
                upper_Zmin_ohm=105+a[8],upper_Zmax_ohm=210-a[9],upper_abs_phase_deg=20-a[10],
                upper_loss_min_dB=7.5+a[11],upper_loss_max_dB=11.5-a[12])

def shield_rows(name,cable,term,r54):
    rows=[]
    w=2j*np.pi*F[LOW]
    partial=[]
    settings=list(itertools.product([.999,1.,1.001],[95,100,105],[15,30,60],[4,9,14,20],[2,4,6]))
    a,c,l,cs,co=np.array(settings).T[:,:,None]
    for rs in (49.5,50.,50.5):
        z=term(rs)[LOW]
        load=1/(1/z+w*co*1e-12)
        branch=load+r54*a+.1+1/(w*c*1e-9)+w*l*1e-9
        es=1/(1/branch+w*cs*1e-12)
        h=db(branch/load)
        partial.append(np.column_stack((cs[:,0],abs(es).min(1),abs(es).max(1),h.min(1),h.max(1))))
    values=np.vstack(partial)
    for group,raw in [('all',values),('Cs_le_14pF',values[values[:,0]<=14])]:
        _,lo,hi,dl,dh=raw.T
        rows.append(dict(RX=name,cable_m=cable,shield=group,R54_ohm=r54,count=len(raw),
                    passed=int(np.sum((lo>=130)&(hi<=170))),Zmin_ohm=min(lo),Zmax_ohm=max(hi),
                    loss_min_dB=min(dl),loss_max_dB=max(dh)))
    return rows

def run(variants):
    BRANCH.mkdir(exist_ok=True)
    baseline=list(csv.DictReader((BRANCH/'m4_sensitivity.csv').open()))
    rows=[]; shields=[]
    files=[('nominal',DEF_S)]+[(label,variants/(label+'.csv')) for label,_,_ in CASES]
    for name,path in files:
        if name!='nominal':
            ref=next(r for r in baseline if r['file']==path.name)
            assert hashlib.sha256(path.read_bytes()).hexdigest()==ref['sha256']
        g,t,u=get_s(path,True)
        for m in TEST_LENGTHS:
            term=loaded(g,t,u,m)
            print(name,m,flush=True)
            values=assess(term,ID,'Ci_bound_9pF')
            untouched=BASE['Ci'][:,0]<=9.
            rows.append(data_row(name,m,'all','Ci_bound_9pF',values))
            rows.append(data_row(name,m,'as_sampled','Ci_le_9pF',values[:,untouched]))
            for tool in ('R1','R51_56R2','C51_36pF','L51_150nH'):
                rows.append(data_row(name,m,'eight_low_Z',tool,assess(term,LOW_IDS,tool)))
            for r in (100,102):
                shields+=shield_rows(name,m,term,r)
    # Blanket changes are checked separately. These are not the assembly defaults.
    for m in TEST_LENGTHS:
        term=loaded(*get_s(DEF_S,True),m)
        for tool in ('R51_56R2','L51_150nH'):
            rows.append(data_row('nominal',m,'all',tool,assess(term,ID,tool)))
    save('trim_data',rows);save('trim_shield',shields)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variants',type=Path)
    args=parser.parse_args()
    if args.variants:run(args.variants.resolve())
    else:
        sys.path.insert(0,str(DEF_S.parent))
        from model import export_variants
        with tempfile.TemporaryDirectory() as folder:
            export_variants(Path(folder))
            run(Path(folder))
