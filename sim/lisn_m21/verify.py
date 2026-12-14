"""Rebuild M2 and M2.1 direct-path screens from the current board. No hardware I/O."""
import csv
import itertools as it
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np
from network import make, solve, reference, db

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OLD=ROOT/'hw/manual_m2'
PCB=ROOT/'hw/lisn/lisn_m21'
OUT=HERE/'out'
BOMS={'M2':dict(rd=120,rt=27),'M2.1':dict(rd=180,rt=30)}
FREQ=np.arange(150000,108000001,10000,dtype=float)
POINTS={5:[.15,.2,.3,.4,.5,.7,1,1.5,2,2.5,3,4,5,7,10,15,20,30,50,100],
        50:[.15,.17,.2,.25,.3,.35,.4,.5,.6,.7,.8,.9,1,1.2,1.5,2,2.5,3,4,5,7,10,15,20,30]}
def save(name,rows):
    with (OUT/name).open('w',encoding='utf8',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def call(cmd,cwd):
    p=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True)
    if p.returncode:
        raise RuntimeError(p.stdout[-1500:]+'\n'+p.stderr[-1500:])
def data(directory):
    fn=directory/'sweep.txt'
    fn.unlink(missing_ok=True)
    call(['ngspice','-b','model.cir'],directory)
    f,x,y,h,j=np.loadtxt(fn,skiprows=1).T
    assert np.array_equal(f,FREQ) and np.isfinite(x+y+h+j).all()
    return f,x+1j*y,h+1j*j
def legacy(directory):
    rows=[]
    for rev,q in BOMS.items():
        for u,corner in it.product([5,50],['mid','lowL','highL','sweepC']):
            stem=f'L{u}_{corner}'
            net=(OLD/'AC'/(stem+'.cir')).read_text()
            assert net.count(' 120\n')==3 and 'R35 a b 27\n' in net
            net=net.replace(' 120\n',f" {q['rd']}\n").replace('R35 a b 27\n',f"R35 a b {q['rt']}\n")
            (directory/'model.cir').write_text(net.replace(stem+'.rawtxt','sweep.txt'))
            f,z,v=data(directory)
            pick=np.searchsorted(f,np.array(POINTS[u])*1e6)
            assert np.allclose(f[pick],np.array(POINTS[u])*1e6)
            for i in pick:
                d=z[i]/reference(f[i],u)
                err=100*(abs(d)-1)
                dp=np.angle(d,deg=True)
                rows.append(dict(rev=rev,uH=u,case=corner,MHz=f[i]/1e6,ohms=round(abs(z[i]),6),
                                 deg=round(np.angle(z[i],deg=True),5),error_pct=round(err,5),
                                 phase_error_deg=round(dp,5) if u==50 else '',
                                 mag_ok=int(abs(err)<=20),phase_ok=int(abs(dp)<=11.5) if u==50 else ''))
    save('legacy_points.csv',rows)
    assert sum(r['phase_ok']==0 for r in rows if r['rev']=='M2')==3
    for rev in BOMS:
        for u in (5,50):
            rr=[r for r in rows if r['rev']==rev and r['uH']==u]
            print('M2 netlists',rev,u,len(rr),'mag out',sum(r['mag_ok']==0 for r in rr),'phase out',sum(r['phase_ok']==0 for r in rr))

def crosscheck(directory,nets):
    checks=[]
    for u,side,j in it.product([5,50],'+-',[3,4]):
        a,ports=make(nets,u,side,j,**BOMS['M2.1'])
        z,t,y,v,_=solve(a,ports,FREQ)
        for isolated,pair in [(False,(z,z*t)),(True,(y,v))]:
            (directory/'model.cir').write_text(a.spice(ports,isolated))
            f,e,o=data(directory)
            delta=float(max(abs(e-pair[0]).max(),abs(o-pair[1]).max()))
            assert delta<1e-6,delta
            checks.append(dict(uH=u,side=side,terminal='J'+str(j),
              drive='source' if isolated else 'EUT',samples=len(f),max_abs_delta=f'{delta:.3e}'))
    save('ngspice.csv',checks)

def batches():
    yield 'nominal',['typ'],{}
    # All endpoints, grouped by part role. No yield or probability interpretation.
    items=list(it.product([-1,1],repeat=5))
    for start in range(0,len(items),4):
        block=items[start:start+4]
        m,w,c,r,d=np.array(block).T[:,:,None]
        tags=[''.join('H' if i>0 else 'L' for i in row) for row in block]
        base=dict(mag=1+.1*m,air=1+.1*w,cap=100+5*c,rf=1+.01*r,rc=1+.01*d)
        yield 'tolerance',tags,base
        yield 'derated',tags,dict(base,bulk=1.8,feed=.25,shield=1,mutual=.1)
    # Separate sweeps for geometry, bias and feedthrough. These are sensitivity assumptions.
    for name,kw in [
        ('rf_high',dict(air=1.1,mag=1.1,rf=.99,rc=.99,cap=95,lead=1.3,body=2.5,plane=1.15,line=1.15,ct=6,clamp=4,extra=1.5,link=16,srf=120)),
        ('rf_low',dict(air=.9,mag=.9,rf=.99,rc=1.01,cap=105,lead=.7,body=2.5,plane=1.15,line=.85,ct=6,extra=1.5,clamp=4,link=6,srf=120)),
        ('long',dict(air=1.1,mag=1.1,rf=1.01,rc=1.01,cap=95,lead=1.3,body=1,plane=.85,line=1.15,ct=3.2,link=16)),
        ('bias60_est',dict(bulk=2.5,feed=.4,shield=.35,mutual=.1)),
        ('filter_bias',dict(bulk=1.5,feed=.4,shield=.35,mutual=.1)),
        ('filter_bias_lowL',dict(bulk=1.5,feed=.4,shield=.35,mutual=.1,mag=.9,air=.9)),
        ('filter_stress',dict(bulk=.7,feed=.25,shield=1,mutual=.25,mag=.9,air=.9)),
        ('off',dict(off=True)), ('other_open',dict(other_open=True)),
        ('pcb_plane',dict(connector=False))]:
        yield 'sensitivity',[name],kw

def independent():
    # Repeatable, bounded, independent endpoint mixtures, checked separately at a reduced grid.
    rng=np.random.default_rng(20261214)
    for block in range(8):
        def sign():
            return rng.choice([-1,1],size=(8,1))
        spread={'L'+str(i):1+.1*sign() for i in range(1,11)}
        spread.update({'R'+str(i):1+.01*sign() for i in range(13,39)})
        yield 'individual',[f'mix{8*block+i:02}' for i in range(8)],dict(
              spread=spread,cap=100+5*sign(),srf=130+10*sign())

def metrics(nets,rev,u,side,j,group,names,kw,f,curves):
    z,t,y,v,z50=solve(*make(nets,u,side,j,**BOMS[rev],**kw),f)
    keep=(len(names),len(f))
    z,t,y,v,z50=[np.broadcast_to(x,keep) for x in (z,t,y,v,z50)]
    ref=reference(f,u)
    legacy_ref=1/(1/50+1/(2j*np.pi*f*u*1e-6))
    mag=100*(abs(z/ref)-1)
    phase=np.angle(z/ref,deg=True)
    err50=100*(abs(z50/ref)-1)
    loss=-db(t)
    src_eut=-db(y)
    src_rf=-db(v)
    adj=src_rf-loss  # remove total voltage division to avoid counting a pad as extra isolation
    assert all(np.isfinite(x).all() for x in (mag,phase,loss,src_eut,src_rf,adj,err50))
    for i,name in enumerate(names):
        row=dict(rev=rev,uH=u,side=side,terminal=f'J{j}',group=group,case=name,points=len(f))
        def peak(label,x,fn):
            idx=fn(x[i])
            row[label]=round(float(x[i,idx]),5)
            row[label+'_MHz']=float(f[idx]/1e6)
        peak('min_pct',mag,np.argmin);peak('max_pct',mag,np.argmax)
        peak('old_max_abs_pct',abs(100*(abs(z/legacy_ref)-1)),np.argmax)
        peak('max_abs_deg',abs(phase),np.argmax)
        peak('peak_pct_source50',abs(err50),np.argmax)
        peak('src_eut_dB',src_eut,np.argmin)
        peak('src_rf_dB',src_rf,np.argmin)
        peak('net_iso_dB',adj,np.argmin)
        row.update(phase150_deg=round(float(np.angle(z[i,0],deg=True)),5),
                   vdf_min_dB=round(float(loss[i].min()),5),vdf_max_dB=round(float(loss[i].max()),5),
                   mag_ok=int(np.max(abs(mag[i]))<=20),
                   phase_ok=int(np.max(abs(phase[i]))<=11.5) if u==50 else '',
                   net_iso40_ok=int(adj[i].min()>=40) if u==50 else '')
        if group=='nominal' or name in ('HHLHL','HHLLL','filter_bias_lowL','filter_stress'):
            idxs=set(range(0,len(f),100)) | {0,len(f)-1}
            idxs.update(np.searchsorted(f,np.array(POINTS[u])*1e6))
            for idx in sorted(idxs):
                curves.append(dict(rev=rev,uH=u,side=side,terminal=f'J{j}',case=name,MHz=f[idx]/1e6,
                   ohms=round(abs(z[i,idx]),5),ref_ohms=round(abs(ref[idx]),5),error_pct=round(mag[i,idx],5),
                   phase_deg=round(np.angle(z[i,idx],deg=True),5),delta_deg=round(phase[i,idx],5) if u==50 else '',
                   src_eut_dB=round(src_eut[i,idx],5),src_rf_dB=round(src_rf[i,idx],5),vdf_dB=round(loss[i,idx],5)))
        yield row

def sweep(nets):
    rows=[];curves=[]
    for rev,u in it.product(BOMS,(5,50)):
        lim=(108 if u==5 else 30)*1e6
        dense=FREQ[FREQ<=lim]
        sparse=np.unique(np.r_[dense[:86],dense[85::10],dense[-1]])
        for side,j in it.product('+-',[3,4]):
            for group,names,kw in it.chain(batches(),independent()):
                f=sparse if group=='individual' else dense
                rows.extend(metrics(nets[rev],rev,u,side,j,group,names,kw,f,curves))
        print('swept',rev,u,flush=True)
    save('sweeps.csv',rows)
    save('curves.csv',curves)
    grouped=[]
    for rev,u,group in it.product(BOMS,(5,50),('base','individual','derated','sensitivity')):
        rr=[x for x in rows if x['uH']==u and x['rev']==rev and (x['group'] in ('nominal','tolerance') if group=='base' else x['group']==group)]
        def extreme(field,fn=max):
            return fn(x[field] for x in rr)
        rec=dict(rev=rev,uH=u,group=group,runs=len(rr),min_pct=extreme('min_pct',min),max_pct=extreme('max_pct'),
            old_max_abs_pct=extreme('old_max_abs_pct'),max_abs_deg=extreme('max_abs_deg') if u==50 else '',
            vdf_min_dB=extreme('vdf_min_dB',min),vdf_max_dB=extreme('vdf_max_dB'),min_iso_dB=extreme('net_iso_dB',min),
            mag_fail=sum(x['mag_ok']==0 for x in rr),phase_fail=sum(x['phase_ok']==0 for x in rr) if u==50 else '',
            iso_fail=sum(x['net_iso40_ok']==0 for x in rr) if u==50 else '')
        grouped.append(rec)
        print(*rec.values())
    save('summary.csv',grouped)

def filter_limit(nets):
    # Search a DC-biased effective-capacitance floor at the limiting low endpoint.
    f=np.array([150000.])
    cap=np.arange(500,3001,10)[:,None]/1000
    rows=[]
    for j in (3,4):
        for feed in (.25,.4,.955):
            z,p,y,v,_=solve(*make(nets,50,'+',j,**BOMS['M2.1'],bulk=cap,feed=feed,shield=1,mutual=.1,
                                  mag=.9,air=.9,rf=1.01,rc=.99,cap=95),f)
            net_iso=(-db(v)+db(p))[:,0]
            assert np.all(np.diff(net_iso)>0)
            row=dict(terminal='J'+str(j),feed_uF=feed,first_bulk_uF=float(cap[np.argmax(net_iso>=40),0]))
            assert net_iso[0]<40<net_iso[-1]
            for c in (0.7,1.5,1.8,2.5):
                row[f'iso_{c:g}uF_dB']=round(float(net_iso[np.argmin(abs(cap[:,0]-c))]),4)
            rows.append(row)
    save('filter_limit.csv',rows)

def run():
    OUT.mkdir(exist_ok=True)
    with TemporaryDirectory() as td:
        d=Path(td)
        call([sys.executable,str(ROOT/'tools/pcb_parasitics.py'),str(PCB/'lisn_main.kicad_pcb'),
             '--out-json','geometry.json','--plate-mm','15'],d)
        nets=json.loads((d/'geometry.json').read_text())['nets']
        call([sys.executable,str(ROOT/'tools/pcb_parasitics.py'),str(OLD/'KiCad/lisn01/lisn_main.kicad_pcb'),
             '--out-json','before.json','--plate-mm','15'],d)
        before=json.loads((d/'before.json').read_text())['nets']
        save('board.csv',[dict(net=name,pads=n['pad_count'],mm=n['trace']['total_length_mm'],
            nH=n['trace']['total_L_nH'],pF=n['capacitance']['C_total_pF']) for name,n in sorted(nets.items())])
        legacy(d)
        crosscheck(d,nets)
        sweep({'M2':before,'M2.1':nets})
        filter_limit(nets)
if __name__=='__main__':
    run()
