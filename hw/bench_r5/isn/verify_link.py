"""ISN R1 + M4 two-port. Linear passive receiving path, not a rating or signal source.
Run with Python 3.12, NumPy 2.3.5. No instrument or network communication.
"""
import argparse,csv,hashlib,itertools
from pathlib import Path
import numpy as np
from r1 import F,calc,data,db,defaults,folder,metrics,mna

SRC=('WE4','LT4')
IMPEDANCE=50.0
TEST_LENGTHS=(0.,.46)
LOW=F<=30e6
SPOT=np.searchsorted(F,[.15e6,1e6,1.5e6,10e6,30e6,50e6,80e6])
C0=299792458.
TO_DBUV=10*np.log10(50*1e9)
REFERENCE_DBM=-8.0  # Illustrative matched sinusoid, not an equipment rating.
DEF_S=folder.parent/'limiter/Checks/S.csv'
BRANCH=folder/'results'

def save(name,rows):
    assert rows
    def fmt(x):
        if isinstance(x,(float,np.floating)):
            assert np.isfinite(x)
            return format(x,'.10g')
        return x
    with (BRANCH/(name+'.csv')).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        for row in rows:w.writerow({k:fmt(v)for k,v in row.items()})

def get_s(file,with_s22=False):
    c=np.genfromtxt(file,delimiter=',',names=True,encoding='utf-8-sig')
    f=c['Hz']; assert np.all(np.diff(f)>0)
    assert f[0]<=F[0] and f[-1]>=F[-1], 'No extrapolation of limiter model'
    def interp(k):
        x=np.interp(F,f,c[k+'_re']+1j*c[k+'_im'])
        assert np.all(np.isfinite(x))
        return x
    g,t=interp('S11'),interp('S21')
    assert np.max(abs(g))<1 and np.max(abs(g)**2+abs(t)**2)<1.001, 'Passivity check failed at port 1'
    return (g,t,interp('S22')) if with_s22 else (g,t)

def path(g,t,m):
    # Reflection makes the outward and return trips. S21 divides incident waves with a matched load.
    x=np.exp(-2j*np.pi*F*(m/(.66*C0)))
    rho=g*x**2
    return IMPEDANCE*(1+rho)/(1-rho), t*x/(1+rho)

def loaded(g,t,u,m):
    # Reciprocal, linearized M4 only. Preserve each R1 sample's real output termination.
    def load(r):
        h=(r-IMPEDANCE)/(r+IMPEDANCE)
        gt=g+t*t*h/(1-u*h)
        return path(gt,t,m)[0]
    return load

def mismatch(g,t,u,m,k,src):
    # Illustrative output return loss. Each phase is a pointwise screen, not a broadband VNA model.
    rows=[]
    phase=np.arange(0,360,10)
    for rl in (35.,30.,25.,20.):
        gamma=10**(-rl/20)*np.exp(1j*np.deg2rad(phase[:,None]))
        r=IMPEDANCE*(1+gamma)/(1-gamma)
        val=metrics(k,src,Rs=loaded(g,t,u,m)(r))
        m0=limits(val)[:8]
        rows.append(dict(pairs=k,model=src,cable_m=m,RX_return_loss_dB=rl,
          phases=len(phase),main_ok=int(np.all(m0>=0,axis=0).sum()),
          Zmin_ohm=val[0].min(),Zmax_ohm=val[1].max(),absphase_max_deg=val[2].max(),
          loss_min_dB=val[3].min(),loss_max_dB=val[4].max(),iso30_min_dB=val[-1].min()))
    return rows

def limits(v):
    a,b,c,d,e,f,g,h,i,j,x,y,z=v
    return np.stack([a-130,170-b,20-c,d-8.5,10.5-e,x-35,y-55,z-55,f-105,210-g,20-h,i-7.5,11.5-j])
MARGINS='Zmin_ohm Zmax_ohm phase_deg loss_min_dB loss_max_dB iso015_dB iso15_dB iso30_dB upper_Zmin_ohm upper_Zmax_ohm upper_phase_deg upper_loss_min_dB upper_loss_max_dB'.split()
def summarise(name,met):
    m=limits(met)
    return dict(**name,main_ok=int(min(m[:8])>=0),upper_ok=int(min(m[8:])>=0),**dict(zip(
      'Zmin_ohm Zmax_ohm absphase_deg lossmin_dB lossmax_dB upper_Zmin_ohm upper_Zmax_ohm upper_absphase_deg upper_lossmin_dB upper_lossmax_dB iso015_dB iso15_dB iso30_dB'.split(),met)))

def monitor(k,mode,load,ct=None,l=None):
    # Original Sobol and deterministic corners; a case passes only if both choke model paths pass.
    q=data[f'p{k}']
    assert q.shape==(24,1920)
    ms=[]
    for i in range(0,q.shape[1],32):
        p={key:v[i:i+32,None] for key,v in zip(data['keys'],q)}
        if load is not None:p['Rs']=load(p['Rs']) if callable(load) else load
        if ct is not None:p['Ct']=p['Ct']*ct/defaults(k)['Ct']
        if l is not None:p['Ls']=p['Ls']+(l-(defaults(k)['Ls']-112))
        ms.append(np.minimum.reduce([limits(metrics(k,src,**p))for src in SRC]))
    m=np.hstack(ms)
    failed=m<0
    ok1=~failed[:8].any(0);ok2=~failed[8:].any(0)
    if load is None:
        assert np.array_equal(ok1&ok2,data[f'pass{k}']) and np.all(ok1&ok2)
    report=dict(pairs=k,load=mode,n_cases=m.shape[1],main_ok=int(ok1.sum()),upper_ok=int(ok2.sum()),both_ok=int((ok1&ok2).sum()),**dict(zip(MARGINS,m.min(1))))
    first=[]
    for j,lab in enumerate(MARGINS):
        n=int(np.sum(failed[j]));ii=np.argmin(m[j])
        first.append(dict(pairs=k,load=mode,margin=lab,fail=n,min_margin=m[j,ii],case_zero_based=int(ii)))
    print(k,mode,'main',report['main_ok'],'upper',report['upper_ok'],'both',report['both_ok'],flush=True)
    return report,first

def shield(zload):
    # SW1 selects SHIELD, C55 not populated. Co and Cs are the original R1 sweep ranges.
    f=F[LOW];w=2j*np.pi*f
    params=np.array(list(itertools.product([99.9,100.,100.1],[95,100,105],[15,30,60],[4,9,14,20],[2,4,6])))
    r,c,l,cs,co=params.T[:,:,None]
    xs=[zload(v) for v in (49.5,50.,50.5)] if callable(zload) else [zload]
    readings=[]
    for x in xs:
        load=1/(1/x[LOW]+w*co*1e-12)
        z0=load+r+1/(w*c*1e-9)+.1+w*l*1e-9
        z=1/(1/z0+w*cs*1e-12)
        d=db(z0/load)
        readings.append((np.all((abs(z)>=130)&(abs(z)<=170),axis=1).sum(),abs(z).min(),abs(z).max(),abs(np.angle(z,deg=True)).max(),d.min(),d.max()))
    ok,x,y,a,l,h=np.array(readings).T
    return dict(n=len(r)*len(xs),pass_Z=int(ok.sum()),Zmin_ohm=x.min(),Zmax_ohm=y.max(),absphase_max_deg=a.max(),VDF_Min_dB=l.min(),VDF_Max_dB=h.max())

def shield_nominal(mode,zr,ho):
    w=2j*np.pi*F
    load=1/(1/zr+w*4e-12)
    z0=load+100+1/(w*100e-9)+.1+w*30e-9
    z=1/(1/z0+w*9e-12)
    h=load/z0
    return [dict(load=mode,Hz=F[i],ES_ohm=abs(z[i]),ES_phase_deg=np.angle(z[i],deg=True),
      to_J10_dB=-db(h[i]),to_out_dB=-db(h[i]*ho[i])) for i in SPOT if LOW[i]]

def burst(hj,ho):
    # Band-limited Gaussian-envelope tone, explicitly zero outside the modelled span.
    fs=2e9;n=100000
    time=(np.arange(n)-n//2)/fs
    v=np.exp(-.5*(time/150e-9)**2)*np.cos(2*np.pi*10e6*time)
    fv=np.fft.rfftfreq(n,1/fs)
    spec=np.fft.rfft(v)
    spec[(fv<F.min())|(fv>30e6)]=0
    vpk=np.max(abs(np.fft.irfft(spec,n)))
    def peak(h):
        return np.max(abs(np.fft.irfft(spec*np.interp(fv,F,h,left=0,right=0),n)))/vpk
    return dict(EUT_mVpk=1.,J10_mVpk=peak(hj),out_mVpk=peak(ho))

def points(name,z,h,iso,zload,t):
    rows=[]
    for j in SPOT:
        x=h[j]*t[j]
        loss=-db(x)
        out_dbm=60-TO_DBUV-loss
        rows.append(dict(**name,Hz=F[j],J10_load_R_ohm=zload[j].real,J10_load_X_ohm=zload[j].imag,EUT_ohm=abs(z[j]),EUT_phase_deg=np.angle(z[j],deg=True),to_J10_dB=-db(h[j]),to_out_dB=loss,AE_isolation_dB=iso[j],AE_criterion_dB={150000.:35,1500000.:55,30000000.:55}.get(F[j],''),out_at_1mVrms_dBm=out_dbm,below_minus8_at_1mVrms_dB=REFERENCE_DBM-out_dbm,EUT_min_example_dBuV=TO_DBUV+loss-110+10))
    return rows

def main():
    global BRANCH
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--s',type=Path,default=DEF_S)
    ap.add_argument('--out',type=Path,default=BRANCH)
    ap.add_argument('--quick',action='store_true',help='Skip the 1920-case stress replay')
    a=ap.parse_args()
    BRANCH=a.out.resolve();BRANCH.mkdir(exist_ok=True,parents=True)
    g,t,u=get_s(a.s,True)
    links={'50ohm':(np.full(len(F),50.+0j),np.ones(len(F),complex))}
    links.update({f'M4_{m:.2f}m':path(g,t,m)for m in TEST_LENGTHS})
    varied={f'M4_{m:.2f}m_Rs':loaded(g,t,u,m) for m in TEST_LENGTHS}
    save('inputs',[dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for p in (a.s,folder/'r1_input.npz')])
    rows=[];detail=[];cables=[];dm=[];spike=[];shieldrows=[];shspot=[];leak=[];mism=[]
    mx=0
    for mode,(zr,ho) in links.items():
        shieldrows.append(dict(load=mode,**shield(zr)))
        shspot+=shield_nominal(mode,zr,ho)
        for k,src in itertools.product([2,4],SRC):
            z,h,iso=calc(k,src,Rs=zr)
            mx=max(mx,mna(k,src,zr))
            v=metrics(k,src,Rs=zr)
            name=dict(pairs=k,model=src,load=mode)
            if mode=='50ohm':
                assert np.max(abs(v-data[f'ref{k}_{src}']))<1e-7
                for f,il,rl in data[f'dm{k}_{src}']:
                    dm.append(dict(pairs=k,model=src,Hz=f,IL_dB=il,RL_dB=rl))
            for cx in (.02,.06,.10,.15):
                ii=metrics(k,src,Rs=zr,Cx=cx)
                leak.append(dict(**name,Cx_pF=cx,iso015_dB=ii[-3],iso15_dB=ii[-2],iso30_dB=ii[-1]))
            rows.append({**summarise(name,v),
                'total_dB_min':(-db(h[LOW]*ho[LOW])).min(),'total_dB_max':(-db(h[LOW]*ho[LOW])).max()})
            detail+=points(name,z,h,iso,zr,ho)
            spike.append(dict(**name,**burst(h,h*ho)))
    for m in np.unique(np.r_[np.arange(0,1.001,.05),.46]):
        zr,ho=path(g,t,m)
        for k,src in itertools.product([2,4],SRC):
            v=metrics(k,src,Rs=zr)
            cables.append(summarise(dict(pairs=k,model=src,cable_m=round(float(m),3)),v))
    for mode,load in [('R1_original_Rs',lambda r:np.full_like(F,r,dtype=float)),*varied.items()]:
        shieldrows.append(dict(load=mode,**shield(load)))
    for m,k,src in itertools.product(TEST_LENGTHS,[2,4],SRC):
        mism+=mismatch(g,t,u,m,k,src)
    for n,d in [('nominal',rows),('spot',detail),('shield',shieldrows),('shield_spot',shspot),('leakage',leak),('cable',cables),('dm_reference',dm),('burst',spike),('mismatch',mism)]:save(n,d)
    print('Independent MNA residual',mx,flush=True)
    if a.quick:return
    all_rows=[];fail=[]
    for k in (2,4):
        for mode,zr in [('R1_original_Rs',None),('exact_50ohm',links['50ohm'][0]),*[(k0,v0[0])for k0,v0 in list(links.items())[1:]],*varied.items()]:
            row,detail=monitor(k,mode,zr)
            all_rows.append(row);fail+=detail
            save('stress',all_rows);save('lowest_margin',fail)
if __name__=='__main__':main()
