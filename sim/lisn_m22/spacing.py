"""Comparative free-space electrostatics only. Coordinates in mm, results in fF.
Midpoint boundary elements with image plane below board. Conducting tabs replace posts.
The bare copper study is separate. Do not add these capacitances directly to that study.
"""
from screen import *
from scipy.spatial.distance import cdist
from scipy.linalg import solve

def study(h,dx,wall,cables=False):
    points=[]; labels=[]
    def strip(k,start,u,v,w,t):
        assert w%h==t%h==0
        for i,j in it.product(range(w//h),range(t//h)):
            points.append(np.array(start)+h*((i+.5)*np.array(u)+(j+.5)*np.array(v)))
            labels.append(k)
    if cables:
        for k,x in [(1,0),(3,dx)]:
            strip(k,(x-2,0,20),(1,0,0),(0,1,0),4,100)
    else:
        # Centered on the post/termination. Both connector sets mounted and tied by line.
        for k,x,y in [(1,11+dx,143),(2,31+dx,143),(1,42+dx,146),(2,47.08+dx,146),
                      (3,122,121),(4,142,121),(3,132,101),(4,132,106.08)]:
            strip(k,(x-2,y,0),(1,0,0),(0,0,1),4,20)
        if wall:
            strip(0,(55.5,118.5,0),(0,1,0),(0,0,1),64,48)
    p=np.array(points)
    mirror=p.copy()
    mirror[:,2]=-30-p[:,2]
    G=cdist(p,p)
    np.fill_diagonal(G,h/(4*np.arcsinh(1.)))
    G=1/G-1/cdist(p,mirror)
    P=(np.array(labels)[:,None]==np.arange(1,5)).astype(float)
    cap=P.T@solve(G,P,assume_a='pos')*1000/8.98755179
    assert np.max(abs(cap-cap.T))<1e-8
    return np.round(-cap[:2,2:],3)

def go():
    rows=[]
    for h in (4,2):
        for name,x,wall in [('previous',5,False),('M2.2',0,False),
                            ('M2.2_wall',0,True),('wider_30',-30,False),('wider_60',-60,False),
                            ('strips_12',12,False),('strips_90',90,False)]:
            c=study(h,x,wall,'strips' in name)
            rows.append(dict(case=name,pitch_mm=h,pp_fF=c[0,0],pn_fF=c[0,1],np_fF=c[1,0],nn_fF=c[1,1],max_fF=c.max()))
    save('spacing.csv',rows)

def copper_study():
    import field
    p=field.board_copper(PCB/'lisn_main.kicad_pcb')
    out=[]
    for n,dx,shift in [(512,.5,.1),(768,1/3,.5),(1024,.25,0)]:
        m=field.copper(p,n,dx,shift)
        for hot in (5,6):
            pf,k,res=field.solve(m,dx,hot)
            out.append(dict(pitch_mm=round(dx,6),shift=shift,eut='+' if hot==5 else '-',iterations=k,
                     relative_residual=f'{res:.3e}',shunt_pF=round(float(pf[hot]),5),
                     SUP_POS_fF=round(float(-1000*pf[3]),3),SUP_NEG_fF=round(float(-1000*pf[4]),3),
                     other_EUT_fF=round(float(-1000*pf[11-hot]),3),FUSED_fF=round(float(-1000*pf[8]),3),
                     PROT_POS_fF=round(float(-1000*pf[9]),3)))
        print(dx,flush=True)
    save('electrostatic.csv',out)
if __name__=='__main__':
    go()
    copper_study()
