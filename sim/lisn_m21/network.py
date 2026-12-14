"""Passive small-signal screening network, direct path only. SI except where indicated.
PCB graph uses pad-to-pad tree estimates from tools/pcb_parasitics.py.
A separate ngspice calculation checks the nodal solver against the same RLC list.
"""
from itertools import combinations
import numpy as np

def db(x):
    return 20*np.log10(np.maximum(abs(x),1e-18))

def reference(f, u):
    s=2j*np.pi*f
    if u==50:
        return 1/(1/50+1/(s*50e-6))
    # AN model: (1 kΩ || 50 Ω) behind a 100 nF series capacitor. Check vs E.1 table.
    return 1/(1/(s*5e-6)+1/(1/.021+1/(s*100e-9)))

class Network:
    def __init__(self):
        self.rc=[]
    def branch(self,x,y,r=0,l=0,c=0):
        # ohms, nH, pF; R,L,C in series
        if not (np.any(r) or np.any(l) or np.any(c)):
            raise ValueError((x,y))
        self.rc.append((x,y,r,l,c))
    def reduce(self,f,ports):
        s=2j*np.pi*f
        g={}
        def add(x,y,v):
            for a,b in ((x,y),(y,x)):
                d=g.setdefault(a,{})
                d[b]=d.get(b,0)+v
        for x,y,r,l,c in self.rc:
            z=r+s*1e-9*l
            if np.any(c):
                z=z+1/(s*1e-12*c)
            add(x,y,1/z)
        # Scalar Schur complements, batched over every frequency/scenario.
        drop=set(g)-set(ports)-{'0'}
        while drop:
            x=min(drop,key=lambda n:(len(g[n]),n))
            drop.remove(x)
            d=g.pop(x)
            sm=sum(d.values())
            for y in d:
                del g[y][x]
            for a,b in combinations(sorted(d),2):
                add(a,b,d[a]*d[b]/sm)
        return g
    def spice(self,ports,isolation=False):
        net=['* LISN direct path, small-signal only']
        for k,(a,b,r,l,c) in enumerate(self.rc):
            elems=[(p,x) for p,x in [('R',r),('L',l*1e-9),('C',c*1e-12)] if x]
            for i,(tag,v) in enumerate(elems):
                y=b if i==len(elems)-1 else f'n{k}_{i}'
                net.append(f'{tag}{k} {a} {y} {v:.12g}')
                a=y
        e,h,o=ports
        if isolation:
            net+=['Vsrc acsrc 0 AC 2',f'Rsrc acsrc {h} 50',f'Reut {e} 0 50']
        else:
            net+=[f'Vshort {h} 0 0',f'Itest 0 {e} AC 1']
        net+=['.control','set numdgt=12','set wr_vecnames','set wr_singlescale',
             'ac lin 10786 150k 108meg',f'wrdata sweep.txt real(v({e})) imag(v({e})) real(v({o})) imag(v({o}))',
             'quit','.endc','.end']
        return '\n'.join(net)+'\n'

def make(nets,u,side,terminal,*,rd=120,rt=27,rs=39,cap=100,mag=1,air=1,srf=140,bulk=4.7,
         line=1,plane=1,link=9,lead=1,ct=4.3,clamp=3,rc=1,rf=1,extra=.0,
         mutual=0,off=False,body=1.6,connector=True,other_open=False,
         shield=0,feed=.955,series=1,loss=.036,core=1,rd_air=1000,spread=None,paired=False,idle=False):
    """One direct pickup by default. paired.py adds the second pickup and interline coupling.
    EUT connector plane unless specified.
    'mutual' models direct source-to-EUT feedthrough (pF), not magnetic coupling.
    RF output voltages are across an ideal 50 ohm receiver at J5.
    """
    assert paired or not idle
    a=Network()
    b=a.branch
    pos=side=='+'
    n='POS' if pos else 'NEG'
    j=1 if pos else 2
    k=0 if pos else 3
    E='eut'; H='src'; O='rx'
    if idle:
        E,H="ealt","halt"
    # Explicitly separate DC connector parasitics from PCB. The unused connector stays mounted.
    def pad(t):
        return t.replace('.','_')
    def wire(net):
        row=nets['/'+net]
        edges=row['trace']['branches']
        total=sum(z['length_mm'] for z in edges)
        for z in edges:
            p,q=[pad(z[v]) for v in ('from_pad','to_pad')]
            b(p,q,max(z['R_dc_ohm'],1e-5),line*z['L_nH'])
            c=plane*row['capacitance']['C_total_pF']*z['length_mm']/total/2
            b(p,'0',c=c); b(q,'0',c=c)
    local=('EUT_'+n,'DAMP_'+n,'FIL_'+n,n+'_15U',n+'_30U',n+'_45U',n+'_2U5',
           'TAP_'+n[0],'RF_LINE_'+n[0])
    common=('RF_BUS','RF_OUT','RF_PAD_IN','SUP_NEG','SUP_POS','FUSED','PROT_POS')
    for net in local+(('RF_TERM_'+n[0],) if idle else common):
        wire(net)
    if not idle:
        # Power filter, conducting FET approximation; NT1 is a physical copper bond.
        b('NT1_1','0',.001,1.0)
        b('F1_1','F1_2',.03,20)
        b('Q1_3','Q1_2',1e8 if off else .042,2)
        b('Q1_3','Q1_2',c=1100)
        b('D1_1','D1_2',c=800)
        b('D6_1','D6_2',c=400)
        b('R1_1','R1_2',4700)
        for m in (7,8):
            b(f'C{m}_1',f'Y{m}',.0016,.156)
            b(f'Y{m}',f'C{m}_3',.0016,.156)
            b(f'Y{m}','0',.0111,.013+shield,feed*1e6)
            if not paired and m!=6+j:
                b(f'C{m}_3','0',.018,8,bulk*1e6)
    if not paired:
        for h in (1,2):
            b(f'J{h}_{3-j}','0',.001 if h==terminal-2 and not other_open else 1e9,1)
    p=f'J{terminal}_{j}'
    connector_l=(7 if terminal==3 else 5)*lead if connector else .01
    b(E,p,.005,connector_l)
    b(H,f'J{terminal-2}_{j}',.005,connector_l)
    for h in (3,4):
        b(f'J{h}_{j}','0',c=(1.25 if h==3 else 0.85)*lead)
    if np.any(extra):
        b(p,'0',c=extra)
    if np.any(mutual):
        b(p,f'J{terminal-2}_{j}',c=mutual)
    # 4.7 uF bulk plus damping; effective C under DC bias is an assumption.
    ci=2*j
    b(f'C{ci}_1','0',.02,1.2+shield,bulk*1e6)
    b(f'C{ci+1}_1','0',.02,1.2+shield,bulk*1e6)
    b(f'R{j+3}_1',f'R{j+3}_2',1,2)
    tol=spread if spread is not None else {}
    for i in range(3):
        m=i+k+1
        x,y=f'L{m}_1',f'L{m}_2'
        b(x,y,.00286,15000*mag*tol.get(f'L{m}',1))
        b(x,y,c=1e12/((2*np.pi*16e6)**2*15e-6)*core)
        b(f'R{m+12}_1',f'R{m+12}_2',rd*rc*tol.get(f'R{m+12}',1),.8)
        b(f'R{m+12}_1',f'R{m+12}_2',c=.09)
    b(f'D{16+j}_1',f'D{16+j}_2',c=ct)
    if u==5:
        b(f'JP{j}_1',f'JP{j}_2',.02,link)
    else:
        b(f'JP{j}_1',f'JP{j}_2',c=1)
    for i in (5+2*j,6+2*j):
        x,y=f'L{i}_1',f'L{i}_2'
        actual=air*tol.get(f'L{i}',1)
        b(x,y,loss/2,2500*actual)
        b(x,y,c=1e12/((2*np.pi*srf*1e6)**2*2.5e-6*actual))
        b(x,'0',c=body/2); b(y,'0',c=body/2)
    b(f'R{31+j}_1',f'R{31+j}_2',rd_air*rc*tol.get(f'R{31+j}',1),.8)
    # Pickup + the selected jumper + the existing attenuator, BAV99 in small signal.
    b(f'C{j+9}_1',f'C{j+9}_2',.02,series,cap*1e3)
    if idle:
        for m,r,y in ((33+2*j,rt,f'R{33+2*j}_2'),(34+2*j,rs,'0'),(29+j,49.9,'0')):
            assert f"R{m}.1" in {pad for label in local+('RF_TERM_'+n[0],)
                       for edge in nets['/'+label]['trace']['branches']
                       for pad in (edge['from_pad'],edge['to_pad'])}
            b(f'R{m}_1',y,r*rf*tol.get(f'R{m}',1),.8*series)
            b(f'R{m}_1',y,c=.09)
        b(f'JP5_{2*j}',f'JP5_{4*j-3}',.035,6*lead)
        b(f'JP5_{2*j}','0',c=.7*lead)
        return a,(E,H)
    for m,r in ((33+2*j,rt),(34+2*j,rs),(25,24.9),(26,49.9),(27,221),(28,23.7),(29,221)):
        y='0' if m in (34+2*j,26,27,29) else f'R{m}_2'
        b(f'R{m}_1',y,r*rf*tol.get(f'R{m}',1),.8*series)
        b(f'R{m}_1',y,c=.09)
    b(f'JP5_{2*j}','JP5_3',.035,6*lead)
    b('JP5_3','0',c=1.4*lead)
    b(f'JP5_{2*j}','0',c=.7*lead)
    b('D13_3','0',1,.8,clamp)
    b('J5_1',O,.01,1)
    b(O,'0',50)
    return a,(E,H,O)

def solve(a,ports,f):
    e,h,o=ports
    g=a.reduce(f,ports)
    # port equations I=YV, eliminate the already loaded RF receiver.
    d=sum(g[o].values())
    p=g[e].get(o,0)/d
    q=g[h].get(o,0)/d
    A=sum(g[e].values())-d*p*p
    B=-g[e].get(h,0)-d*p*q
    D=sum(g[h].values())-d*q*q
    # impedance with supply short and with 50 ohm supply
    z=1/A
    z50=1/(A-B*B/(D+.02))
    # 2 V open/50 Ω gives 1 V into a matched reference load
    vsrc=.04/(D+.02-B*B/(A+.02))
    ve=-B*vsrc/(A+.02)
    vout=p*ve+q*vsrc
    return z,p,ve,vout,z50
