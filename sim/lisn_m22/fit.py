"""Choose one passive trim per specimen across both inductances, connectors and CM/DM.
An optimistic inverse test. This knows the imposed imbalance. Validate independent points.
"""
from modal import *
from screen import *
C=[0,.5,1,1.5,2.2,2.7,3.3,3.9,4.7,5.6,6.8,8.2]
R=[0,680,820,910,1000,1100,1200,1300,1500,1800,2200,2700,3300,3900,4700,5600,6800,8200,10000,15000,22000]
def choices():
    for c,r in it.product(C+[ -p for p in C[1:]],R+[-v for v in R[1:]]):
        yield max(c,0),max(-c,0),max(r,0),max(-r,0)
COMB=list(choices())
PATHS=list(it.product((5,50),(3,4),('CM','DM')))
def grid(u):
    return np.array([k for k in REF if k<=(108 if u==5 else 30)])*1e6
def search(nets,case):
    margin=np.full(len(COMB),1e3)
    where=[]
    for u,j,m in PATHS:
        f=grid(u)
        Y,W,U=solve_y(y_matrix(circuit(nets,u,j,m,*case),f))
        d=np.array([trim_ad(f,v) for v in COMB])
        I=np.linalg.solve(np.eye(4)+d[:,:,:,None]*U[:,1:,1:],d[:,:,:,None]*W[:,1:,:])
        p,n=np.moveaxis((W[:,0:1,:]-U[:,0:1,1:]@I)[:,:,0,:],-1,0)
        rejection=(1 if m=='CM' else -1)*(db(p+n)-db(p-n))
        target=[REF[x/1e6][m=='DM'] for x in f]
        margin=np.minimum(margin,(rejection-target).min(axis=1))
    best=np.argmax(margin)
    return COMB[best],margin[0],margin[best]

def run(d,nets):
    summary=[]; detailed=[]; direct=[]; audits=[]
    for label,case in [('nominal',(0,0,0)),('load_N',(0,0,3)),('opposed',(.01,.05,3)),
                       ('matched_caps',(.01,.0025,3)),('reverse',(-.01,-.05,0)),
                       ('reverse_matched',(-.01,-.0025,0))]:
        winner,before,after=search(nets,case)
        print(label,winner,round(before,3),round(after,3),flush=True)
        summary.append(dict(case=label,dr=case[0],dc=case[1],N_extra_pF=case[2],
                    C14_pF=winner[0],C15_pF=winner[1],R39_ohm=winner[2],R40_ohm=winner[3],
                    before_dB=round(before,4),after_dB=round(after,4)))
        for u,j,m in PATHS:
            f=FREQ[FREQ<=(108 if u==5 else 30)*1e6]
            a=circuit(nets,u,j,m,*case)
            model=solve_y(y_matrix(a,f))
            for state,choice in [('raw',COMB[0]),('fitted',winner)]:
                y,h=adjust(model,f,choice)
                if label=='nominal' and state=='fitted':
                    x,ys,hs=cross_spice(a,d,choice)
                    idx=np.searchsorted(x,f[::5])
                    assert np.allclose(x[idx],f[::5])
                    diff=max(abs(ys[idx]-y[::5]).max(),abs(hs[idx]-h[::5]).max())
                    assert diff<1e-6
                    audits.append(dict(uH=u,J=j,mode=m,max_delta=round(float(diff),14)))
                re,loss,ze,ph,w,un=results(y,h,f,u,m)
                assert np.isfinite(re+loss).all()
                detail=dict(case=label,state=state,uH=u,connector='J'+str(j),mode=m,
                    rejection_min=round(re.min(),4),min_MHz=f[re.argmin()]/1e6,
                    wanted_loss_min=round(loss.min(),4),wanted_loss_max=round(loss.max(),4),
                    max_mag_pct=round(abs(ze).max(),4),max_phase_deg=round(abs(ph).max(),4))
                for freq in list(REF)+[108]:
                    detail['dB_'+str(freq)]=round(re[np.searchsorted(f,freq*1e6)],4) if f[-1]>=freq*1e6 else ''
                detailed.append(detail)
        for u,j,side in it.product((5,50),(3,4),'+-'):
            f=FREQ[FREQ<=(108 if u==5 else 30)*1e6]
            a,ports=assembly(nets,u,side,j,scenario('bias'),'as_built')
            imbalance(a,*case)
            pads(a,balance=winner[:2],level=winner[2:])
            direct.extend(score(a,ports,f,u,[label],label,side,j,'2L'))
    save('fit.csv',summary)
    save('modal.csv',detailed)
    save('modal_audit.csv',audits)
    save('direct_after_fit.csv',direct)
    save('direct_summary.csv',group(direct))
if __name__=='__main__':
    with TemporaryDirectory() as td:
        d=Path(td)
        run(d,extract(d))
