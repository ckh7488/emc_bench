"""Two copper sheet electrostatic sensitivity for the LISN. No connectors, barrels or components.
Uses the same periodic Fourier kernel as hw/manual_m2/Scripts/capacitance.py.
A unit plane-pair problem checks scale. Neither spectral convergence nor magnetic coupling is implied.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.fft import rfft2,irfft2,fftfreq,rfftfreq
from shapely import intersects_xy,prepare
from verify import ROOT,PCB,save,OUT
sys.path.insert(0,str(ROOT/'tools'))
from compare_board_copper import board_copper

def copper(p,n,dx,shift):
    m=np.zeros((2,n,n),np.uint8)
    x=103+(np.arange(n)-n/2+shift)*dx
    y=94+(np.arange(n)-n/2+shift)*dx
    def paint(shape,ly,net):
        if ly not in ('F.Cu','B.Cu') or shape.is_empty:
            return
        code={'/GND':1,'/SUP_POS':3,'/SUP_NEG':4,'/EUT_POS':5,'/EUT_NEG':6,
              '/RF_OUT':7,'/FUSED':8,'/PROT_POS':9}.get(net,2)
        a,b,c,d=shape.bounds
        i,j=np.searchsorted(x,[a-1e-7,c+1e-7])
        k,l=np.searchsorted(y,[b-1e-7,d+1e-7])
        prepare(shape)
        use=intersects_xy(shape,x[None,i:j],y[k:l,None])
        seg=m[int(ly=='B.Cu'),k:l,i:j]
        assert not np.any(use & (seg>=3)&(seg!=code)),(net,shape.bounds)
        seg[use]=code
    for (net,ly),shapes in p.items():
        for shape in shapes:
            paint(shape,ly,net)
    return m

def solve(m,dx,hot):
    n=m.shape[1]
    k=2*np.pi*np.hypot(fftfreq(n,dx)[:,None],rfftfreq(n,dx)[None,:])
    k[0,0]=1
    a=np.tanh(.75*k)
    plus=1/(k*(1+4.2*a));minus=1/(k*(1+4.2/a))
    plus[0,0]=0;minus[0,0]=1.5/(2*4.2)
    kernel=np.array([plus,minus])
    idx=np.flatnonzero(m)
    codes=m.ravel()[idx]
    g=np.zeros(m.shape)
    def potential(v):
        g.ravel()[idx]=v
        t=np.stack([g[0]+g[1],g[0]-g[1]])
        t=irfft2(rfft2(t,workers=2)*kernel,workers=2)
        w=np.stack([t[0]+t[1],t[0]-t[1]]).ravel()[idx]*.5
        return w-w.mean()
    delta=(codes==hot).astype(float)
    delta-=delta.mean()
    q=np.zeros_like(delta)
    d=r=delta
    norm0=rr=r@r
    for count in range(1,401):
        field=potential(d)
        step=rr/(d@field)
        q+=step*d
        r=r-step*field
        rr2=r@r
        if rr2<1e-14*norm0:break
        d=r+rr2/rr*d
        rr=rr2
    res=np.linalg.norm(potential(q)-delta)/np.linalg.norm(delta)
    assert res<1e-6
    pf=np.bincount(codes,weights=q,minlength=10)*dx**2*8.8541878128e-3
    assert abs(pf.sum())<1e-6
    return pf,count,res

if __name__=='__main__':
    m=np.ones((2,64,64),np.uint8)
    m[0]=3
    assert abs(solve(m,.5,3)[0][3]/(32**2*8.8541878128e-3*4.2/1.5)-1)<1e-7
    p=board_copper(PCB/'lisn_main.kicad_pcb')
    results=[]
    for n,dx,shift in [(512,.5,.1),(768,1/3,.5),(1024,.25,0)]:
        m=copper(p,n,dx,shift)
        for hot in (5,6):
            pf,it,res=solve(m,dx,hot)
            row=dict(pitch_mm=round(dx,6),shift=shift,eut='+' if hot==5 else '-',iterations=it,
                     relative_residual=f'{res:.3e}',shunt_pF=round(float(pf[hot]),5),
                     SUP_POS_fF=round(float(-1000*pf[3]),3),SUP_NEG_fF=round(float(-1000*pf[4]),3),
                     other_EUT_fF=round(float(-1000*pf[11-hot]),3),
                     FUSED_fF=round(float(-1000*pf[8]),3),PROT_POS_fF=round(float(-1000*pf[9]),3))
            print(row,flush=True)
            results.append(row)
    OUT.mkdir(exist_ok=True)
    save('electrostatic.csv',results)
