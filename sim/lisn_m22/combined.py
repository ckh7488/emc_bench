"""Regression with nominal modal adjustment and the weak filter recovery on the same board.
A fixed 5.6 pF here is a regression case, not the initial BOM.
"""
from screen import *
from modal import circuit,adjust,results,solve_y,y_matrix
from holdout import REF,EXTRA

def run(d):
    nets=extract(d)
    rows=[]
    for u,side,j in it.product((50,5),'+-',[3,4]):
        for tag,names,opts in batches():
            if tag!='derated' and names[0]!='filter_stress':
                continue
            f=FREQ[FREQ<=(108 if u==5 else 30)*1e6]
            a,ports=pair(nets,u,side,j,**opts)
            pads(a,bulk_add=1.8 if tag=='sensitivity' else 0,balance=(0,5.6))
            rows.extend(score(a,ports,f,u,names,'C6_C15' if tag=='sensitivity' else 'C15',side,j,'2L'))
    save('combined.csv',rows)
    save('combined_summary.csv',group(rows))
    # Assess holding a nominal trim when transformer/connection assumptions change.
    # Probe the second winding pair with a small added terminal load or lead inductance.
    sensitivity=[]
    for u,j,m in it.product([5,50],[3,4],['CM','DM']):
        for knob in ['reference','extra_cap_1pF','extra_lead_2nH','extra_C6','HF_pair_4.7pF']:
            a=circuit(nets,u,j,m)
            if knob=='extra_cap_1pF':
                a.branch('T1_4','0',c=1)
            if knob=='extra_lead_2nH':
                i=next(k for k,v in enumerate(a.rc) if v[:2]==('JP5_4','JP4_2'))
                a.rc[i]=('JP5_4','JP4_2',.035,11,0)
            if knob=='extra_C6':
                a.branch('C6_1','0',.0034,2.8,1.8e6)
            if knob=='HF_pair_4.7pF':
                for v in ('C12_1','C13_1'):
                    a.branch(v,'0',.05,2.4,4.7)
            vals={x:v[m=='DM'] for x,v in sorted({**REF,**EXTRA}.items()) if u==5 or x<=30}
            f=np.array(list(vals))*1e6
            y,h=adjust(solve_y(y_matrix(a,f)),f,(0,5.6,0,0))
            rejection,loss,z,ph,*_=results(y,h,f,u,m)
            difference=rejection-np.array(list(vals.values()))
            sensitivity.append(dict(test=knob,uH=u,conn='J'+str(j),mode=m,
                         min_margin_dB=round(min(difference),4),MHz=f[difference.argmin()]/1e6,
                         mag_pct=round(abs(z).max(),4),phase_deg=round(abs(ph).max(),4)))
    save('retention.csv',sensitivity)

if __name__=='__main__':
    with TemporaryDirectory() as td:
        run(Path(td))
