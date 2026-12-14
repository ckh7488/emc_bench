"""Try to recommend a *shared* pair of parts from observable H only.
Does not use injected mismatch parameters for ranking. Measurements must be referred
to the EUT terminals with the same phase and reference impedance for both lines.
"""
from fit import *
from modal import *
from screen import *

def leak(h,mode):
    p,n=h[...,0],h[...,1]
    return (n-p)/(n+p) if mode=='CM' else (n+p)/(n-p)

def predictors(nets):
    terms={}; keys=[]
    for u,j,m in PATHS:
        f=grid(u)
        model=solve_y(y_matrix(circuit(nets,u,j,m),f))
        raw=leak(model[1][:,0],m)
        # Local incremental sensitivity for one pF and one mS. Include mixed signs via both sides.
        steps=[(3.3,0,0,0),(0,3.3,0,0),(0,0,1000,0),(0,0,0,1000)]
        slope=np.array([(leak(adjust(model,f,part)[1],m)-raw)/size for part,size in zip(steps,[3.3,3.3,1,1])])
        for i,x in enumerate(f):
            k=f'{u}/J{j}/{m}/{x/1e6:g}'
            terms[k]=dict(target=REF[x/1e6][m=='DM'],
                          grad=[[round(v.real,11),round(v.imag,11)] for v in slope[:,i]])
            keys.append(k)
    (OUT/'gradients.json').write_text(json.dumps(terms,separators=(',',':'))+'\n')
    vec=np.array([[c,d,1000/r if r else 0,1000/s if s else 0] for c,d,r,s in COMB])
    delta=vec@np.array([np.array(t['grad'])@[1,1j] for t in terms.values()]).T
    target=np.array([t['target'] for t in terms.values()])
    return delta,target,keys

def cases():
    for k,row in enumerate(csv.DictReader((OUT/'fit.csv').open())):
        yield row['case'],tuple(float(row[key]) for key in ('dr','dc','N_extra_pF'))
    for sign in (1,-1):
        for dev in (.005,.01,.015,.02):
            yield ('pos' if sign>0 else 'neg')+'_dc'+str(dev),(sign*.01,sign*dev,3 if sign>0 else 0)

def run(d,nets):
    delta,target,keys=predictors(nets)
    records=[]; fake={}
    for label,case in cases():
        mats=[]; raw=[]
        for u,j,m in PATHS:
            f=grid(u)
            model=solve_y(y_matrix(circuit(nets,u,j,m,*case),f))
            mats.append((model,f,m))
            raw.extend(leak(model[1][:,0],m))
        raw=np.array(raw)
        if label in ('nominal','opposed','matched_caps','reverse_matched'):
            fake[label]={k:[v.real,v.imag] for k,v in zip(keys,raw)}
        # Only the observable imbalance is used by the recommender.
        estimate=(-db(raw+delta)-target).min(axis=1)
        i=int(estimate.argmax())
        part=COMB[i]
        tested=np.hstack([leak(adjust(a,f,part)[1],m) for a,f,m in mats])
        actual=min(-db(tested)-target)
        records.append(dict(case=label,C14=part[0],C15=part[1],R39=part[2],R40=part[3],
                     before_dB=round(estimate[0],4),predicted_dB=round(estimate[i],4),
                     actual_model_dB=round(actual,4)))
    save('blind.csv',records)
    (OUT/'synthetic.json').write_text(json.dumps(fake,separators=(',',':'))+'\n')

if __name__=='__main__':
    with TemporaryDirectory() as td:
        d=Path(td)
        run(d,extract(d))
