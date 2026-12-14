"""M2.2a release review. No hardware access. Evaluate the same trim for all eight paths.
The 1% C pairing recommendation comes from the board BOM. R values are deterministic
tolerance examples and JP contact inductances are hypotheses from the existing contact study.
"""
import csv
from itertools import product
from pathlib import Path
import replay as c
import numpy as np

HERE=Path(__file__).resolve().parent
S=np.loadtxt(HERE.parent/'limiter/Checks/S.csv',delimiter=',',skiprows=1)
assert np.array_equal(S[:,0],c.F)
g=S[:,1]+1j*S[:,2]
YRX=.02*(1-g)/(1+g)
HRX=(S[:,3]+1j*S[:,4])/(1+g)
paths=[a for a in c.DATA['paths'] if a['code'][2] in ('CM','DM')]
base=[row[:] for row in c.DATA['branches']]

def measure(dc,dr,link,cap,r39=0,r40=0):
    # dr gives percent deviations in R35,36,37,38 order. dc is C10 minus C11, nF.
    b=[row[:] for row in base]
    for edge in b:
        a,z,r,l,pf=edge
        if a in ('C10_1','C11_1') and pf==100000:
            edge[4]+=dc*(500 if a=='C10_1' else -500)
        if a in ('R35_1','R36_1','R37_1','R38_1') and r in (30,39):
            edge[2]*=1+dr[int(a[1:3])-35]/100
        if z=='JP4_2' and a=='JP5_4':
            edge[3]+=link
    extra=[]
    for r,node in ((r39,'R39_1'),(r40,'R40_1')):
        if r:
            extra.append(len(b))
            b.append([node,'0',r,2,0])
    c.DATA['branches']=b
    values=[]
    for p in paths:
        u,j,m=p['code']
        ix=np.array([int(round((x-.15)*100)) for x in c.TARGET if u==5 or x<=30])
        freq=c.F[ix]
        target=np.array([t[m=='DM'] for f,t in c.TARGET.items() if u==5 or f<=30])
        a=dict(p,rlc=p['rlc']+extra)
        adm=c.reduce_lisn(a,freq,cap)
        loss,mag,phase,iso,sep=c.chain(adm,YRX[ix],HRX[ix],freq,m,u)
        values.extend(zip(sep-target,[u]*len(ix),[j]*len(ix),[m]*len(ix),freq/1e6))
    assert len(values)==100
    margin,u,j,m,mhz=min(values)
    return dict(C10_nF=100+dc/2,C11_nF=100-dc/2,
                R35_pct=dr[0],R36_pct=dr[1],R37_pct=dr[2],R38_pct=dr[3],
                JP4_N_extra_nH=link,C15_pF=cap,R39_ohm=r39,R40_ohm=r40,
                points=100,below=sum(int(v[0]<0) for v in values),
                min_margin_dB=round(float(margin),5),uH=u,terminal=j,mode=m,MHz=mhz)

def main():
    rows=[]
    def push(label,*args):
        row=dict(study=label,**measure(*args))
        rows.append(row)
        return row
    nominal=(0,)*4
    for cap in (0,5.6):
        q=push('nominal',0,nominal,0,cap)
        assert q['below']==(0 if cap else 32)
        assert abs(q['min_margin_dB']-(5.9513 if cap else -4.1720))<.001
        for dc in (-1,1):
            push('pair_only',dc,nominal,0,cap)
        for link in (1,2,4):
            push('link',0,nominal,link,cap)
    # Existing contact study candidate for an extra 2 nH at the negative contact.
    for cap in (3.2,3.3,3.4):
        for r in (5544,5600,5656):
            push('link_candidate',0,nominal,2,cap,r)
    for cap in (5.5,5.7):
        push('trim_tolerance',0,nominal,0,cap)
        for dc in (-1,1):
            push('pair_and_trim',dc,nominal,0,cap)
    for dc in (-1,1):
        for dr in product((-1,1),repeat=4):
            for cap in (0,5.6):
                push('pair_and_resistors',dc,dr,0,cap)
    c.DATA['branches']=base
    out=HERE/'trim.csv'
    with out.open('w',newline='',encoding='utf-8')as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print('matched prior baseline and nominal C15 case, scenarios',len(rows))
    for cap in (0,5.6):
        samples=[r for r in rows if r['study']=='pair_and_resistors' and r['C15_pF']==cap]
        print('C15 pF',cap,'all 100 points clear',sum(not r['below'] for r in samples),
              'of',len(samples),'worst dB',min(r['min_margin_dB']for r in samples))

if __name__=='__main__':
    main()
