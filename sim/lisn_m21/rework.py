"""Counterfactuals on the M2.1 pads. Do not change the KiCad design, BOM or base cases.
Run from a checkout with the same dependencies as paired.py. No equipment control.
"""
import csv
import json
from itertools import product
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import numpy as np
from network import db, reference
from paired import pair, cross, transfer, analyse
from verify import ROOT, PCB, OUT, FREQ, call, save

# Values below are *effective*, not nominal or guaranteed. Do not fit the artificial
# Rp in hardware. It represents additional loss, not a measured Coilcraft parameter.
# Direct path of C2/C4 vs 1 ohm damping path of C3/C5 must remain distinct.
def scenario(name, *, m=1, w=1, rf=1, rc=1, cap=100, rp=0, pos=2.5, feed=.4, direct=.10, shield=.35):
    return dict(name=name,m=m,w=w,rf=rf,rc=rc,cap=cap,rp=rp,pos=pos,feed=feed,direct=direct,shield=shield)


def studies():
    yield scenario('bias'), ['as_built','centre470','all270','c2_typ','c2_low','c3_typ']
    yield scenario('near_zero_bias',pos=4.7,feed=.955), ['as_built','c2_zero']
    yield scenario('weak_c',pos=.7,feed=.25,m=.9,w=.9,rf=1.01,rc=.99,cap=95,shield=1), [
        'as_built','centre470','c2_typ','c2_low','c3_typ','c2_floor']
    yield scenario('loss',rp=180,m=1.1,w=1.1,rf=.99,rc=.99,cap=95,pos=1.8,feed=.25,shield=1), [
        'as_built','centre470','all270','c2_typ']
    yield scenario('higher_loss',rp=140,m=1.1,w=1.1,rf=.99,rc=.99,cap=95,pos=1.8,feed=.25,shield=1), [
        'as_built','centre470','all270']
    yield scenario('high_z',m=1.1,w=1.1,rf=1.01,rc=1.01,cap=95,pos=1.8,feed=.25,shield=1), [
        'as_built','centre470','all270','c2_typ']
    yield scenario('small_coupling',direct=.01), ['as_built','centre470','all270','c2_typ']


def assembly(nets,u,side,j,s,variant):
    scale={}
    if variant=='centre470':
        scale={'R14':470/180,'R17':470/180}
    if variant=='all270':
        scale={'R'+str(k):270/180 for k in range(13,19)}
    a,ports=pair(nets,u,side,j,bulk=4.7,feed=.955,mag=s['m'],air=s['w'],
               cap=s['cap'],rf=s['rf'],rc=s['rc'],mutual=s['direct'],shield=s['shield'],spread=scale)
    alt={'c2_zero':(2,10),'c2_typ':(2,4),'c2_low':(2,2),'c3_typ':(3,4),'c2_floor':(2,1.4)}
    replace,eff=alt.get(variant,(None,None))
    seen=set()
    for idx,(x,y,r,l,c) in enumerate(a.rc):
        if x in ('C2_1','C3_1','C4_1','C5_1') and y=='0' and c>1e5:
            k=int(x[1])
            seen.add(k)
            bulk=eff if k==replace else s['pos'] if k in (2,3) else 4.7
            # TDK simple models, extra 0.55 nH for assembly plus assumed local return.
            a.rc[idx]=(x,y,.0034 if k==replace else .0025,.65+.55+s['shield'],bulk*1e6)
        if x=='Y7' and y=='0' and c>1e5:
            seen.add(7)
            a.rc[idx]=(x,y,r,l,s['feed']*1e6)
    assert seen=={2,3,4,5,7}
    if s['rp']:
        for i in range(1,7):
            a.branch(f'L{i}_1',f'L{i}_2',s['rp'])
    return a,ports


def run(d):
    OUT.mkdir(exist_ok=True)
    call([sys.executable,str(ROOT/'tools/pcb_parasitics.py'),str(PCB/'lisn_main.kicad_pcb'),
            '--out-json','m21.json','--plate-mm','15'],d)
    nets=json.loads((d/'m21.json').read_text())['nets']
    rec=[];summary=[]
    for s,choices in studies():
        for variant,u in product(choices,(50,5)):
            end=30 if u==50 else 108
            n=np.searchsorted(FREQ,end*1e6,side='right')
            freq=FREQ[:n]
            rows=[]
            for side,j in product('+-',(3,4)):
                a,ports=assembly(nets,u,side,j,s,variant)
                check=u==50 and j==3 and side=='+' and s['name'] in ['weak_c','loss','high_z']
                z,loss,Y,tap=analyse(a,ports,FREQ if check else freq)
                div=z[:n]/reference(freq,u)
                phase=np.angle(div,deg=True)
                err=(abs(div)-1)*100
                vdf=loss[:n]
                e,o=transfer(Y,tap,1,.02)
                delta=cross(d,a,ports,1,e,o) if check else ''
                # 5 uH: isolation between the selected line and its own supply.
                # 50 uH: source to RF, corrected by VDF, both source polarities.
                direct=-db(e[:n]) if u==5 else -db(o[:n])-vdf
                rev=-db(transfer(Y,tap,2,.02)[1][:n])-vdf if u==50 else None
                assert np.isfinite(phase+err+vdf+direct).all()
                assert rev is None or np.isfinite(rev).all()
                rows.append(dict(case=s['name'],variant=variant,uH=u,side=side,connector='J'+str(j),
                        max_mag_pct=round(float(abs(err).max()),5),
                        mag_at_MHz=freq[np.argmax(abs(err))]/1e6,
                        phase_deg_signed=round(float(phase[np.argmax(abs(phase))]),5) if u==50 else '',
                        phase_at_MHz=freq[np.argmax(abs(phase))]/1e6 if u==50 else '',
                        iso_min_dB=round(float(direct.min()),5),
                        iso_at_MHz=freq[np.argmin(direct)]/1e6,
                        opposite_min_dB=round(float(rev.min()),5) if u==50 else '',
                        iso_100MHz_dB=round(float(direct[np.searchsorted(freq,1e8)]),5) if u==5 else '',
                        vdf_min_dB=round(float(vdf.min()),5),vdf_max_dB=round(float(vdf.max()),5),
                        ngspice_delta=delta))
            rec.extend(rows)
            def minimum(k):
                return min(r[k] for r in rows)
            summary.append(dict(case=s['name'],variant=variant,uH=u,
                    max_mag_pct=max(r['max_mag_pct'] for r in rows),
                    max_err_deg=max(abs(r['phase_deg_signed']) for r in rows) if u==50 else '',
                    iso_min_dB=minimum('iso_min_dB'),cross_min_dB=minimum('opposite_min_dB'),
                    iso_100MHz_dB=minimum('iso_100MHz_dB'),vdf_max_dB=max(r['vdf_max_dB'] for r in rows)))
        print(s['name'],len(rec),flush=True)
    assert len(rec)==232 and sum(bool(row['ngspice_delta']) for row in rec)==14
    save('rework.csv',rec)
    save('rework_summary.csv',summary)


if __name__=='__main__':
    with TemporaryDirectory() as td:
        run(Path(td))
