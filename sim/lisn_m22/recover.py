"""Repeat both original failures with the exact original input assumptions, one change only."""
from screen import *

def recover(d):
    nets=extract(d)
    out=[]
    tag,names,opts=next(batch for batch in batches() if 'filter_stress' in batch[1])
    for c in (0,.7,1.0,1.8,2.5):
        for u,side,j in it.product([50,5],'+-',[3,4]):
            a,ports=pair(nets,u,side,j,**opts)
            pads(a,bulk_add=c)
            crosscheck=c in (0,1.8) and u==50 and side=='+'
            out.extend(score(a,ports,FREQ,u,names,'C6_'+str(c),side,j,'M2.2a',d if crosscheck else None))
    assert sum(r['iso_ok']==0 for r in out if r['group']=='C6_0')==2
    save('recovery.csv',out)
    save('recovery_summary.csv',group(out))
if __name__=='__main__':
    with TemporaryDirectory() as temp:
        recover(Path(temp))
