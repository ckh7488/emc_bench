"""Two LISN lines together. Drive both supply inputs in turn with both DUT ports loaded.
Separate from the single-path tolerance count. No magnetic or cable coupling model.
"""
from itertools import product
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from network import make, reference, db
from verify import BOMS, OUT, FREQ, ROOT, PCB, call, save, data


def pair(nets,u,side,j,**kw):
    opts=dict(paired=True,**BOMS['M2.1'],**kw)
    a,(e,h,o)=make(nets,u,side,j,**opts)
    other,(x,y)=make(nets,u,'-' if side=='+' else '+',j,idle=True,**opts)
    a.rc.extend(other.rc)
    a.branch('J3_1','J3_2',c=.08)
    # Assumed unselected contact parasitic, plus direct coupling in both directions.
    a.branch('JP5_3','JP5_4' if side=='+' else 'JP5_2',c=.5)
    for k in (1,2):
        a.branch(f'J{j}_{k}',f'J{j-2}_{3-k}',c=kw['mutual'])
    a.branch(x,'0',50)
    return a,(e,h,y,o)


def analyse(a,ports,f):
    e,h,y,o=ports
    g=a.reduce(f,ports)
    # Include node O in Schur reduction. Its 50 ohm receiver is already in the circuit.
    d=sum(g[o].values())
    tap=np.array([g[i].get(o,0*f)/d for i in ports[:3]])
    Y=np.empty((len(f),3,3),complex)
    for i,p in enumerate(ports[:3]):
        for j,q in enumerate(ports[:3]):
            Y[:,i,j]=(sum(g[p].values()) if p==q else -g[p].get(q,0))-d*tap[i]*tap[j]
    z=1/Y[:,0,0]
    vdf=-db(tap[0])
    return z,vdf,Y,tap


def transfer(Y,tap,driven,termination):
    G=np.diag([.02,.02,.02])
    G[3-driven,3-driven]=termination
    v=np.linalg.inv(Y+G)[:,:,driven]*.04
    return v[:,0],(tap.T*v).sum(axis=1)


def cross(d,a,ports,driven,e,o):
    # Check both drives with a separate ngspice run using the same element values.
    src=ports[driven]
    alt=ports[3-driven]
    net=a.spice((ports[0],src,ports[3]),True)
    (d/'model.cir').write_text(net.replace('.control',f'Ralt {alt} 0 50\n.control'))
    _,ee,oo=data(d)
    delta=max(abs(e-ee).max(),abs(o-oo).max())
    assert delta<1e-6
    return f'{delta:.3e}'


def run(d):
    call([sys.executable,str(ROOT/'tools/pcb_parasitics.py'),str(PCB/'lisn_main.kicad_pcb'),
          '--out-json','geometry.json','--plate-mm','15'],d)
    nets=json.loads((d/'geometry.json').read_text())['nets']
    rr=[];samples=[]
    for u,side,j in product([5,50],'+-',[3,4]):
        mask=FREQ<=(108 if u==5 else 30)*1e6
        f=FREQ[mask]
        for case,kwargs in [
           ('bias_est',dict(bulk=2.5,feed=.4,shield=.35,mutual=.1)),
           ('low_L',dict(bulk=1.8,feed=.25,shield=1,mutual=.1,mag=.9,air=.9,rf=1.01,rc=.99,cap=95)),
           ('high_L',dict(bulk=1.8,feed=.25,shield=1,mutual=.1,mag=1.1,air=1.1,rf=.99,rc=.99,cap=95))]:
            a,ports=pair(nets,u,side,j,**kwargs)
            z,vdf,Y,tap=analyse(a,ports,FREQ)
            ref=z[mask]/reference(f,u)
            for drive,other in product([1,2],['50R','short','open']):
                e,o=transfer(Y,tap,drive,{'50R':.02,'short':1000.,'open':1e-9}[other])
                delta=cross(d,a,ports,drive,e,o) if other=='50R' and case=='bias_est' else ''
                iso=-db(e[mask]) if u==5 else -db(o[mask])-vdf[mask]
                assert np.all(np.isfinite(iso))
                idx=int(np.argmin(iso))
                tag=dict(uH=u,RF=side,terminal='J'+str(j),case=case,
                         driven=side if drive==1 else ('+' if side=='-' else '-'),other=other)
                rr.append(dict(**tag,max_mag_pct=round(100*max(abs(abs(ref)-1)),5),
                    max_phase_deg=round(max(abs(np.angle(ref,deg=True))),5) if u==50 else '',
                    isolation_dB=round(iso[idx],5),at_MHz=f[idx]/1e6,ngspice_delta=delta))
                if other=='50R' and drive==1:
                    for mhz in (.15,.5,1,2,5,10,20,30,50,80,100,108):
                        if mhz*1e6<=f[-1]:
                            k=np.searchsorted(f,mhz*1e6)
                            samples.append(dict(**tag,MHz=mhz,iso_dB=round(iso[k],4),VDF_dB=round(vdf[k],4)))
    # No probability weighting. Compare the small board-only estimate and larger
    # hypotheses for installed components and wiring, keeping the filter constant.
    gaps=[]
    for u,side,j in product([5,50],'+-',[3,4]):
        end=108 if u==5 else 30
        freq=np.array([.15,1,5,10,20,30,50,80,100,108])
        freq=freq[freq<=end]
        for cap in [.0005,.001,.003,.01,.03,.1]:
            a,ports=pair(nets,u,side,j,bulk=2.5,feed=.4,shield=.35,mutual=cap)
            _,vdf,Y,tap=analyse(a,ports,freq*1e6)
            e,o=transfer(Y,tap,1,.02)
            iso=-db(e) if u==5 else -db(o)-vdf
            for mhz,loss in zip(freq,iso):
                gaps.append(dict(uH=u,RF=side,terminal='J'+str(j),direct_pF=cap,
                                 MHz=mhz,isolation_dB=round(loss,4)))
    save('coupling.csv',gaps)
    assert len(rr)==144 and sum(bool(r['ngspice_delta']) for r in rr)==16
    save('paired.csv',rr)
    save('paired_samples.csv',samples)
    for u in [5,50]:
        for key in ('bias_est','low_L','high_L'):
            for same in (True,False):
                rows=[r for r in rr if r['uH']==u and (r['RF']==r['driven'])==same and r['case']==key]
                print(u,key,'same' if same else 'cross',min(r['isolation_dB'] for r in rows),
                      max(r['max_mag_pct'] for r in rows),max(r['max_phase_deg'] for r in rows))

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    with TemporaryDirectory() as path:
        run(Path(path))
