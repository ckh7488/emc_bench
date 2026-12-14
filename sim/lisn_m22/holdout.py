"""Unused TBLM2 spot frequencies and trim part tolerances. Same common parts for every path."""
from blind import *
from modal import *
from screen import *
# Derived wanted/leak ratios from TBLM2 Table 1. Not used in gradients or fitting.
EXTRA={.25:(45.63,45.47),.5:(48.04,45.26),.75:(51.13,44.60),
       5:(54.32,44.50),10:(53.13,44.08),20:(49.88,42.44),40:(43.30,40.27),
       50:(40.78,38.29),60:(39.89,38.09),70:(36.58,35.80),80:(35.00,34.69),90:(33.88,33.77)}
def run(d):
    nets=extract(d)
    results=[]
    for r,(label,case) in zip(csv.DictReader((OUT/'blind.csv').open()),cases(),strict=True):
        assert r['case']==label
        cap=np.array([float(r[k]) for k in ('C14','C15')])
        res=np.array([float(r[k]) for k in ('R39','R40')])
        opts=[('raw',np.zeros(4)),('fit',np.r_[cap,res])]
        for c,e in it.product([-1,1],[-1,1]):
            opts.append(('corners',np.r_[np.where(cap,cap+.1*c,0),res*(1+.01*e)]))
        score={s:[] for s,_ in opts}
        for u,j,m in PATHS:
            table={k:v for k,v in sorted({**REF,**EXTRA}.items()) if u==5 or k<=30}
            f=np.array(list(table))*1e6
            Y=solve_y(y_matrix(circuit(nets,u,j,m,*case),f))
            for state,value in opts:
                re=-db(leak(adjust(Y,f,value)[1],m))
                for k,response in zip(table,re):
                    score[state].append((response-table[k][m=='DM'],u,j,m,k))
        for state,T in score.items():
            worst,u,j,m,k=min(T)
            results.append(dict(case=label,state=state,n=len(T),uH=u,J=j,mode=m,MHz=k,
                min_margin_dB=round(worst,4),untrained_min_dB=round(min(t[0] for t in T if t[4] in EXTRA),4),
                below=sum(int(t[0]<0) for t in T)))
    save('holdout.csv',results)
if __name__=='__main__':
    with TemporaryDirectory() as td:run(Path(td))
