"""Complex two-input model. Legacy coupled winding assumptions, not a measured transformer.
Inputs are the two actual EUT port voltages. DM sign is minus line minus plus line.
"""
from screen import *
import copy

# TBLM2 manual v1.3 table 1. Rejection relative to each wanted response, in dB.
REF={.15:(43.48,45.08),1:(52.38,44.66),30:(46.64,41.25),100:(32.49,32.19)}
MODEL=ROOT/'sim/lisn/lisn_transient_60v.cir'
WIND=['T1_4','T1_5','T1_6','T1_3','T1_2','0','T2_4','0','T2_6','T2_3','T2_2','0']
TRIM=['C14_1','C15_1','R39_1','R40_1']
PORTS=['eut','ealt','rx']+TRIM+list(dict.fromkeys(n for n in WIND if n!='0'))

def imbalance(a,dr,dc,stray):
    for i,(x,y,r,l,c) in enumerate(a.rc):
        if x in ('C10_1','C11_1') and y in ('C10_2','C11_2') and c>1e4:
            c*=1+(1 if x=='C10_1' else -1)*dc
        if x in ('R35_1','R36_1','R37_1','R38_1') and r in (30,39):
            r*=1+(1 if x in ('R35_1','R38_1') else -1)*dr
        a.rc[i]=(x,y,r,l,c)
    if stray:
        a.branch('JP5_4','0',c=stray)

def circuit(nets,u,j,mode,dr=0,dc=0,stray=0):
    a,_=assembly(nets,u,'+',j,scenario('bias'),'as_built')
    pads(a)
    imbalance(a,dr,dc,stray)
    # Remove direct and idle links, their parasitics and the non-driven line load.
    a.rc=[(x,y,r,l,c) for x,y,r,l,c in a.rc if not
          (x.startswith('JP5_') and (y.startswith('JP5_') or (y=='0' and c in (.7,1.4)))) and not (x=='ealt' and y=='0')]
    # Supply AC short condition for terminal-voltage measurements.
    a.rc=[('0' if x in ('src','halt') else x,y,r,l,c) for x,y,r,l,c in a.rc]
    for name in ('HYB_A','HYB_B','RF_CM_CT','RF_CM_100','RF_DM_100','RF_CM','RF_DM','RF_TERM_CM','RF_TERM_DM'):
        row=nets['/'+name]
        edges=row['trace']['branches']
        total=sum(z['length_mm'] for z in edges)
        for z in edges:
            p,q=[z[v].replace('.','_') for v in ('from_pad','to_pad')]
            a.branch(p,q,max(z['R_dc_ohm'],1e-5),z['L_nH'])
            for t in (p,q):
                a.branch(t,'0',c=row['capacitance']['C_total_pF']*z['length_mm']/total/2)
    for i in (1,2):
        a.branch(f'JP5_{i*2}',f'JP4_{i}',.035,9)
        a.branch(f'JP5_{i*2}','0',c=.7)
        a.branch(f'JP4_{i}','0',c=.7)
        a.branch(f'JP5_{i*2}','JP5_3',c=.2)
    for i in range(19,25):
        a.branch(f'R{i}_1',f'R{i}_2' if i in (19,22) else '0',49.9 if i in (21,24) else 71.5,.8)
        a.branch(f'R{i}_1',f'R{i}_2' if i in (19,22) else '0',c=.09)
    sel=2 if mode=='CM' else 4
    a.branch(f'JP6_{sel}','JP6_3',.035,6)
    a.branch(f'JP6_{6-sel}',f'JP6_{5 if sel==2 else 1}',.035,6)
    a.branch(f'JP6_{6-sel}','JP6_3',c=.5)
    a.branch('JP6_3','0',c=1.4)
    return a

def y_matrix(a,f):
    # Eliminate all linear parts except the four trim nodes, windings, inputs and output.
    g=a.reduce(f,PORTS)
    n=len(PORTS)
    Y=np.zeros((len(f),n,n),complex)
    for i,k in enumerate(PORTS):
        if k in g:
            for j,t in enumerate(PORTS):
                Y[:,i,j]=sum(g[k].values()) if k==t else -g[k].get(t,0)
    unit=np.eye(n)
    def v(x):
        return unit[PORTS.index(x)] if x!='0' else np.zeros(n)
    s=2j*np.pi*f[:,None,None]
    # Each of four *half* windings in the previous subcircuit has lh.
    M=np.full((4,4),.99998240716)
    np.fill_diagonal(M,1.)
    wind_y=np.linalg.inv(.225*np.eye(4)+s*497.36357218e-6*M)
    for start in (0,6):
        p,t,b,o,m,z=[v(w) for w in WIND[start:start+6]]
        A=np.asarray([p-t,t-b,o-m,m-z])
        Y+=A.T@wind_y@A
        for vec,ad in ((p-o,s*.5e-12),(b-z,s*.5e-12),(p-b,s*.6e-12+.0001),
                       (o-z,s*.6e-12),(t,1e-9),(m,1e-9)):
            Y+=ad*np.outer(vec,vec)
    return Y

def solve_y(Y):
    U=np.linalg.inv(Y[:,2:,2:])
    B=Y[:,2:,:2]
    W=-U@B
    # Y at the two EUT ports, J5 terminated; Vout and Vtrim for both unit drives.
    return Y[:,:2,:2]+B.transpose(0,2,1)@W,W[:,:5],U[:,:5,:5]

def trim_ad(f,choice):
    s=2j*np.pi*f[:,None]
    c1,c2,r1,r2=choice
    c=np.array([c1,c2])*1e-12
    r=np.array([r1,r2])
    return np.hstack([s*c/(1+s*c*(.05+s*2.4e-9)),(r>0)/(np.where(r>0,r,1)+s*2e-9)])

def adjust(model,f,choice):
    Y,W,U=model
    D=trim_ad(f,choice)
    # Solve the four new trim currents with the untrimmed node impedance matrix.
    I=np.linalg.solve(np.eye(4)+D[:,:,None]*U[:,1:,1:],D[:,:,None]*W[:,1:,:])
    return Y+W[:,1:,:].transpose(0,2,1)@I,(W[:,0:1,:]-U[:,0:1,1:]@I)[:,0,:]

def results(Y,H,f,u,mode):
    p,n=H.T
    cm,dm=p+n,n-p
    w,x=(cm,dm) if mode=='CM' else (dm,cm)
    Z=1/(Y[:,[0,1],[0,1]]-Y[:,[0,1],[1,0]]*Y[:,[1,0],[0,1]]/(Y[:,[1,0],[1,0]]+.02))
    dev=Z/reference(f,u)[:,None]
    return db(w)-db(x),-db(w),100*(abs(dev)-1),np.angle(dev,deg=True),w,x

def cross_spice(a,d,choice):
    # Run the original transformer subcircuit as an independent algebra check.
    old=MODEL.read_text()
    sub='.subckt TT1_KK81'+old.split('.subckt TT1_KK81')[1].split('.ends TT1_KK81')[0]+'.ends TT1_KK81'
    a=copy.deepcopy(a)
    for i,v in enumerate(choice):
        if v:
            a.branch(TRIM[i],'0',.05,2.4,v) if i<2 else a.branch(TRIM[i],'0',v,2)
    body=a.spice(('eut','src','rx')).split('Vshort')[0]
    model=body+next(l for l in old.splitlines() if l.startswith('.param kh='))+'\n'+sub+'\n'
    model+='XT1 '+' '.join(WIND[:6])+' TT1_KK81\nXT2 '+' '.join(WIND[6:])+' TT1_KK81\n'
    h=[]; y=[]
    for k in (1,0):
        circuit=model+f'''Vp eut 0 AC {k}
Vn ealt 0 AC {1-k}
.control
set numdgt=12
set wr_singlescale
ac lin 2158 150k 108meg
wrdata compare.txt v(rx) i(Vp) i(Vn)
quit
.endc
.end
'''
        (d/'test.cir').write_text(circuit)
        (d/'compare.txt').unlink(missing_ok=True)
        call(['ngspice','-b','test.cir'],d)
        f,r,i,rp,ip,rn,inn=np.loadtxt(d/'compare.txt').T
        h.append(r+1j*i)
        y.append([-rp-1j*ip,-rn-1j*inn])
    return f,np.array(y).T,np.array(h).T

if __name__=='__main__':
    with TemporaryDirectory() as temp:
        d=Path(temp)
        nets=extract(d)
        for mode in ('CM','DM'):
            a=circuit(nets,5,3,mode)
            f,y,h=cross_spice(a,d,(2.2,0,0,2200))
            z,t=adjust(solve_y(y_matrix(a,f)),f,(2.2,0,0,2200))
            print(mode,abs(z-y).max(),abs(t-h).max())
            assert max(abs(z-y).max(),abs(t-h).max())<1e-6
            for dr,dc,stray in ((0,0,0),(.01,.05,3)):
                a=circuit(nets,5,3,mode,dr,dc,stray)
                q=results(*adjust(solve_y(y_matrix(a,f)),f,(0,0,0,0)),f,5,mode)
                print(mode,dr,[(round(min(v.flatten()),2),round(max(v.flatten()),2)) for v in q[:4]],q[0][[0,17,597,1997]])
