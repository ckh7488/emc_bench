"""Blinded changes in a grey link or transformer terminal. Test estimated and exact responses."""
from blind import *
from modal import *
from holdout import EXTRA
from screen import *

def stress(d):
    nets=extract(d)
    delta,target,_=predictors(nets)
    rows=[]
    for change in ('link_N','link_P','pin_N','pin_P','loss_N'):
        for value in ((1,2,4,6) if 'link' in change else (.5,1,2) if 'pin' in change else (.1,.3,.5)):
            samples=[];models=[];required=[]
            for u,j,m in PATHS:
                a=circuit(nets,u,j,m)
                if 'pin' in change:
                    a.branch('T1_4' if change.endswith('N') else 'T1_6','0',c=value)
                else:
                    key=('JP5_4','JP4_2') if change.endswith('N') else ('JP5_2','JP4_1')
                    i=next(i for i,b in enumerate(a.rc) if b[:2]==key)
                    a.rc[i]=(*key,.035+(value if 'loss' in change else 0),9+(value if 'link' in change else 0),0)
                table={k:v[m=='DM'] for k,v in sorted({**REF,**EXTRA}.items()) if u==5 or k<=30}
                f=np.array(list(table))*1e6
                model=solve_y(y_matrix(a,f))
                samples.extend(leak(model[1][:,0],m)[np.searchsorted(f,grid(u))])
                required.extend(table.values())
                models.append((model,f,m))
            score=(-db(delta+np.asarray(samples))-target).min(axis=1)
            best=COMB[score.argmax()]
            def verify(part):
                rejection=np.hstack([-db(leak(adjust(a,f,part)[1],m)) for a,f,m in models])
                return round(min(rejection-required),4)
            corners=[verify(tuple(x+(dc if x and i<2 else dr*x if i>=2 else 0) for i,x in enumerate(best)))
                    for dc,dr in it.product((-.1,.1),(-.01,.01))]
            rows.append(dict(change=change,extra=value,raw=verify(COMB[0]),fixed=verify((0,5.6,0,0)),
                    C14=best[0],C15=best[1],R39=best[2],R40=best[3],
                    predicted=round(score.max(),4),retuned=verify(best),corners=min(corners)))
    save('contact.csv',rows)
if __name__=='__main__':
    with TemporaryDirectory() as td:stress(Path(td))
