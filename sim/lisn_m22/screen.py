"""LISN M2.2a paired-line AC screen. No I/O to hardware. All shunt pads are DNP by default."""
from pathlib import Path
import csv,itertools as it,json,sys,subprocess
from tempfile import TemporaryDirectory
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OLD=HERE.parent/'lisn_m21'
PCB=ROOT/'hw/lisn/lisn_m22'
OUT=HERE/'out'
sys.path.insert(0,str(OLD))
from verify import call, FREQ, batches, independent
from paired import pair, cross
from network import db,reference
from rework import assembly, scenario

def save(file,rows):
    OUT.mkdir(exist_ok=True)
    with (OUT/file).open('w',newline='',encoding='utf8') as fh:
        out=csv.DictWriter(fh,fieldnames=list(rows[0]),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)

def extract(d,path=PCB,height=1.5):
    call([sys.executable,str(ROOT/'tools/pcb_parasitics.py'),str(path/'lisn_main.kicad_pcb'),
          '--out-json','geometry.json','--plate-mm','15','--h-sub-mm',str(height)],d)
    return json.loads((d/'geometry.json').read_text())['nets']

def pads(a,*,empty=.06,hf=(0,0),balance=(0,0),level=(0,0),bulk_add=0):
    # Pad-to-plane C lives in extracted geometry. Allow extra fringing across each gap.
    for k in range(2):
        for pad in [f'C{12+k}_1',f'C{14+k}_1',f'R{39+k}_1']:
            a.branch(pad,'0',c=empty)
        if hf[k]:
            a.branch(f'C{12+k}_1','0',.05,2.4,hf[k])
        if balance[k]:
            a.branch(f'C{14+k}_1','0',.05,2.4,balance[k])
        if level[k]:
            a.branch(f'R{39+k}_1','0',level[k],2)
    a.branch('C6_1','0',c=2*empty)
    if bulk_add:
        a.branch('C6_1','0',.0034,2.8,bulk_add*1e6)

def responses(a,ports,f):
    # Matched 50 ohm sources and both EUT lines terminated for transmission.
    # Both supply ports shorted for Z, with the non-selected EUT line terminated.
    e,h,y,o=ports
    g=a.reduce(f,ports)
    def yij(x,z):
        return sum(g[x].values()) if x==z else -g[x].get(z,0)
    den=yij(o,o)
    p,q,r=[-yij(x,o)/den for x in (e,h,y)]
    A=yij(e,e)-den*p*p
    B=yij(e,h)-den*p*q
    C=yij(e,y)-den*p*r
    D=yij(h,h)-den*q*q+.02
    E=yij(h,y)-den*q*r
    F=yij(y,y)-den*r*r+.02
    z=1/A
    A=A+.02
    det=A*(D*F-E*E)-B*(B*F-E*C)+C*(B*E-C*D)
    k=.04/det
    eh=k*(C*E-B*F)
    ey=k*(B*E-C*D)
    hh=k*(A*F-C*C)
    hy=k*(B*C-A*E)
    yy=k*(A*D-B*B)
    return z,-db(p),eh,ey,p*eh+q*hh+r*hy,p*ey+q*hy+r*yy

def score(a,ports,f,u,cases,tag,side,j,which,check=None):
    z,loss,e,alt,o,oalt=responses(a,ports,f)
    delta=''
    if check is not None:
        delta=max(float(cross(check,a,ports,idx,v,r)) for idx,v,r in [(1,e,o),(2,alt,oalt)])
        assert delta<1e-6
    n=np.searchsorted(f,(108 if u==5 else 30)*1e6,side='right')
    x=f[:n]
    def asrows(v):
        return np.broadcast_to(v,(len(cases),len(f)))[:,:n]
    m=asrows(z)/reference(x,u)
    err=100*(abs(m)-1)
    ph=np.angle(m,deg=True)
    loss=asrows(loss)
    iso=-db(asrows(e)) if u==5 else -db(asrows(o))-loss
    opposite=-db(asrows(alt)) if u==5 else -db(asrows(oalt))-loss
    assert np.all(np.isfinite(err+ph+iso+opposite+loss))
    for i,case in enumerate(cases):
        mi=np.argmax(abs(err[i]))
        pi=np.argmax(abs(ph[i]))
        ai=np.argmin(iso[i])
        def rounded(v):
            return round(float(v),5)
        val=abs(err[i,mi])<=20 and (u==5 or abs(ph[i,pi])<=11.5)
        yield dict(board=which,uH=u,group=tag,case=case,RF=side,EUT='J'+str(j),
            pts=n,peak_mag_pct=rounded(err[i,mi]),mag_MHz=x[mi]/1e6,
            peak_phase_deg=rounded(ph[i,pi]),phase_MHz=x[pi]/1e6,
            min_iso_dB=rounded(iso[i,ai]),iso_MHz=x[ai]/1e6,cross_dB=rounded(min(opposite[i])),
            iso100_dB=rounded(iso[i,np.searchsorted(x,1e8)]) if u==5 else '',
            min_vdf_dB=rounded(loss[i].min()),max_vdf_dB=rounded(loss[i].max()),
            z_ok=int(val),iso_ok=int(min(iso[i].min(),opposite[i].min())>=40) if u==50 else '',
            spice_delta=delta)

def group(rows,key=('board','uH','group')):
    ans=[]
    keys=list(dict.fromkeys(tuple(row[k] for k in key) for row in rows))
    for g in keys:
        rr=[r for r in rows if tuple(r[k] for k in key)==g]
        u=rr[0]['uH']
        def peak(k):return max(abs(r[k]) for r in rr)
        def lo(k):return min(r[k] for r in rr)
        ans.append(dict(zip(key,g),runs=len(rr),mag_pct=peak('peak_mag_pct'),
              phase_deg=peak('peak_phase_deg') if u==50 else '',min_iso_dB=lo('min_iso_dB'),
              min_cross_dB=lo('cross_dB'),iso100_dB=lo('iso100_dB'),vdf_min=lo('min_vdf_dB'),
              vdf_max=peak('max_vdf_dB'),z_fail=sum(r['z_ok']==0 for r in rr),
              iso_fail=sum(r['iso_ok']==0 for r in rr) if u==50 else ''))
    return ans

def envelope(d,nets):
    rows=[]
    for u,side,j in it.product((50,5),'+-',[3,4]):
        norm=FREQ[FREQ<=(108 if u==5 else 30)*1e6]
        for k,names,opts in it.chain(batches(),independent()):
            if k=='sensitivity' and names[0]=='other_open':
                continue  # both sources are already explicit
            opt=dict(mutual=.0005)
            opt.update(opts)
            a,ports=pair(nets,u,side,j,**opt)
            pads(a)
            exact=k=='nominal'
            f=FREQ if exact else norm
            if k=='individual':
                f=np.unique(np.r_[norm[:86],norm[85::10],norm[-1]])
            key='base' if k in ('nominal','tolerance') else k
            rows.extend(score(a,ports,f,u,names,key,side,j,'M2.2a',d if exact else None))
        print('checked',u,side,j,len(rows),flush=True)
    save('envelope.csv',rows)
    save('summary.csv',group(rows))
    assert sum(r['spice_delta']!='' for r in rows)==8

if __name__=='__main__':
    with TemporaryDirectory() as temp:
        d=Path(temp)
        envelope(d,extract(d))
