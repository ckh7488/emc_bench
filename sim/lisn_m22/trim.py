"""Study reversible interventions on LISN M2.2. Virtual layer sweeps use the same copper."""
from screen import *
from rework import studies

def options():
    for s,_ in studies():
        name=s['name']
        yield s,'as_built',{}
        if name in ('loss','higher_loss','high_z','bias'):
            for v in ('centre470','all270','all330','all470'):
                yield s,v,{}
        if name=='weak_c':
            for c in (.7,1.8,2.5):
                yield s,'C6_eff_'+str(c),dict(bulk_add=c)
            yield s,'c2_low',{}
            yield s,'c3_typ',{}
        if name=='bias':
            for gap in (.02,.25,.5):
                yield s,'gap_'+str(gap),dict(empty=gap)
    for bias in [0,10,20,30]:
        for pf in (0,2.2,4.7,8.2,12):
            yield dict(scenario('extra_L_'+str(bias)),extra_L=bias),'C12+13_'+str(pf),dict(hf=(pf,pf))

def run(d):
    rows=[]
    for h in (1.5,.4,.2):
        nets=extract(d,height=h)
        if h==1.5:
            conditions=list(options())
        else:
            conditions=[(s,'as_built',{}) for s,_ in studies() if s['name'] in ('bias','high_z','weak_c')]
        for s,v,kwargs in conditions:
            for u,side,j in it.product((5,50),'+-',[3,4]):
                a,ports=assembly(nets,u,side,j,s,v)
                pads(a,**kwargs)
                for i,(x,y,r,l,c) in enumerate(a.rc):
                    if x in ('eut','ealt') and y[0]=='J':
                        a.rc[i]=(x,y,r,l+s.get('extra_L',0),c)
                    if v in ('all330','all470') and x in {f'R{k}_1' for k in range(13,19)} and r:
                        a.rc[i]=(x,y,r*int(v[3:])/180,l,c)
                check=h==1.5 and side=='+' and j==3 and v in ('centre470','C6_eff_1.8','C12+13_4.7')
                f=FREQ if check or u==5 else FREQ[FREQ<=30e6]
                rows.extend(score(a,ports,f,u,[s['name']],s['name'],side,j,
                                  ('2L' if h==1.5 else 'proxy_h'+str(h))+' '+v,d if check else None))
        print(h,len(rows),flush=True)
    save('actions.csv',rows)
    save('trim.csv',group(rows))

if __name__=='__main__':
    with TemporaryDirectory() as td:
        run(Path(td))
