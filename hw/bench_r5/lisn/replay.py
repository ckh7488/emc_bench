"""Offline LISN M2.2a + RX M4 in a 50-ohm test load. No instrument I/O."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from spice_batch import run_spice
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from itertools import combinations,product
import csv,hashlib,json,os,subprocess,argparse
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np

HERE=Path(__file__).resolve().parent
DATA=json.loads((HERE/'input.json').read_text())
DC_MODEL=(HERE/'transient.inc').read_text()
F=np.arange(150000.,108000001.,10000.)
# External separator comparison points used by upstream holdout.py, CM then DM.
TARGET={.15:(43.48,45.08),.25:(45.63,45.47),.5:(48.04,45.26),.75:(51.13,44.60),
        1:(52.38,44.66),5:(54.32,44.50),10:(53.13,44.08),20:(49.88,42.44),
        30:(46.64,41.25),40:(43.30,40.27),50:(40.78,38.29),60:(39.89,38.09),
        70:(36.58,35.80),80:(35.,34.69),90:(33.88,33.77),100:(32.49,32.19)}
def write(file,rows):
    with open(OUT/file,'w',newline='',encoding='utf-8')as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader()
        for r in rows:w.writerow({k:round(float(t),6) if type(t) in (float,np.float64) else t for k,t in r.items()})

def spice(deck,temp=25):
    deck=deck.replace(".control",f".temp {temp}\n.control",1)
    with TemporaryDirectory() as d:
        (Path(d)/'test.cir').write_text(deck)
        s=run_spice('-b','test.cir',cwd=d,
                         stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        if s.returncode or 'aborted' in s.stdout or 'Error:' in s.stdout.split('Circuit:')[-1]:raise ValueError(s.stdout[-1200:])
        x=np.loadtxt(Path(d)/'data.dat')
        assert np.isfinite(x).all()
        return x.T

def rx_response():
    # Force a voltage on RX J1, record normalized voltage at J2 and input admittance.
    deck=f"""* approximate RLC response of the RX board with a 50-ohm load
{RX}
Xlimit rx out {SUB}
Vtest rx 0 DC 0 AC 1
Rload out 0 50
.control
set wr_singlescale
set numdgt=12
ac lin 10786 150k 108Meg
wrdata data.dat v(out) i(Vtest)
quit
.endc
.end
"""
    f,vr,vi,ir,ii=spice(deck)
    assert np.allclose(f,F,atol=.01,rtol=0)
    return -(ir+1j*ii),vr+1j*vi

def db(x):return 20*np.log10(np.maximum(abs(x),1e-18))
def refz(u,f):
    s=2j*np.pi*f
    if u==50:return 1/(1/50+1/(s*50e-6))
    return 1/(1/(s*5e-6)+1/(1/.021+1/(s*100e-9)))

def reduce_lisn(p,f,trim,bulk=0):
    # Series R/L/C branches in parallel. Eliminate internal nodes by Schur complements.
    u,conn,m=p['code']
    direct=m in ('+','-')
    terminals=['eut','src','halt','rx'] if direct else ['eut','ealt','rx']
    coils=[['T1_4','T1_5','T1_6','T1_3','T1_2','0'],['T2_4','0','T2_6','T2_3','T2_2','0']]
    ports=terminals.copy()
    if not direct:ports.extend(t for w in coils for t in w if t!='0')
    y={};s=2j*np.pi*f
    def branch(a,b,v):
        for n,pair in [(a,b),(b,a)]:
            d=y.setdefault(n,{})
            d[pair]=d.get(pair,0)+v
    for k in p['rlc']:
        a,b,r,l,c=DATA['branches'][k]
        branch(a,b,1/(r+s*l*1e-9+(1/(s*c*1e-12) if c else 0)))
    if trim:branch('C15_1','0',1/(.05+s*2.4e-9+1/(s*trim*1e-12)))
    if bulk:branch('C6_1','0',1/(.0034+s*2.8e-9+1/(s*bulk*1e-6)))
    drop=set(y)-set(ports)-{'0'}
    while drop:
        k=min(drop,key=lambda a:(len(y[a]),a));drop.remove(k)
        d=y.pop(k);s0=sum(d.values())
        for a in d:del y[a][k]
        for a,b in combinations(sorted(d),2):branch(a,b,d[a]*d[b]/s0)
    n=len(ports);M=np.zeros((len(f),n,n),complex)
    for i,a in enumerate(ports):
        if a not in y:continue
        for j,b in enumerate(ports):M[:,i,j]=sum(y[a].values()) if a==b else -y[a].get(b,0)
    if direct:return M
    def unit(t):return np.eye(n)[ports.index(t)] if t!='0' else np.zeros(n)
    # Coupled windings are shared with upstream modal.py; no empirical T1/T2 S-parameters.
    L=np.full((4,4),.99998240716);np.fill_diagonal(L,1.)
    Yw=np.linalg.inv(.225*np.eye(4)+s[:,None,None]*497.36357218e-6*L)
    for wind in coils:
        a,b,c,d,e,g=map(unit,wind)
        B=np.array([a-b,b-c,d-e,e-g])
        M+=B.T@Yw@B
        for q,v in ((a-d,s*.5e-12),(c-g,s*.5e-12),(a-c,s*.6e-12+.0001),
                    (d-g,s*.6e-12),(b,1e-9),(e,1e-9)):
            M+=np.broadcast_to(v,(len(f),))[:,None,None]*np.outer(q,q)
    return M[:,:3,:3]-M[:,:3,3:]@np.linalg.solve(M[:,3:,3:],M[:,3:,:3])

def chain(Y,y,h,f,m,u):
    # Last port J5 is loaded with Y_rx while H_rx converts terminal voltage to J2 voltage.
    g=Y[:,-1,-1]+y
    t=-Y[:,-1,:-1]/g[:,None]
    W=Y[:,:-1,:-1]-g[:,None,None]*t[:,None,:]*t[:,:,None]
    if m in ('+','-'):
        z=(1/W[:,0,0])[:,None]
        gain=t[:,0]*h
        # 50-ohm terminations on both supplies and EUT sides for isolation.
        v=np.linalg.inv(W+.02*np.eye(3))[:,:,1:]*.04
        iso=-db(v[:,0]) if u==5 else -db((t[:,None,:]@v)[:,0]*h[:,None])+db(gain)[:,None]
        sep=None
    else:
        z=1/(W[:,[0,1],[0,1]]-W[:,[0,1],[1,0]]**2/(W[:,[1,0],[1,0]]+.02))
        c,d=(t[:,0]+t[:,1])*h,(t[:,1]-t[:,0])*h
        gain,leak=(c,d) if m=='CM' else (d,c)
        sep=db(gain)-db(leak)
        iso=None
    ratio=z/refz(u,f)[:,None]
    return -db(gain),np.max(100*abs(abs(ratio)-1)),np.max(abs(np.angle(ratio,deg=True))),iso,sep

def ac():
    yn,hn=rx_response()
    if sfile.is_file():
        # An independent source of impedance from the RX module's 50-ohm S-parameters.
        frequency,sr,si,tr,ti,*_=np.loadtxt(sfile,delimiter=',',skiprows=1).T
        assert np.array_equal(frequency,F)
        g=sr+1j*si
        dr=np.max(abs(yn-.02*(1-g)/(1+g)))
        dt=np.max(abs(hn-(tr+1j*ti)/(1+g)))
        assert dr<1e-7 and dt<1e-6,(dr,dt)
        print('checked RX S-parameters',len(F),'points, max dY and dH',dr,dt,flush=True)
    out=[];samples=[]
    for p in DATA['paths']:
        u,j,m=p['code']
        f=F[F<=(108 if u==5 else 30)*1e6];n=len(f)
        for cap in [0.,5.6]:
            Y=reduce_lisn(p,f,cap)
            terms=[('50R',.02,np.ones(len(f))),('RX_M4',yn[:n],hn[:n])]
            # Stress only. Lossless 50-ohm interconnect, 5 ns one-way (about 1 m at 2e8 m/s).
            theta=2j*np.pi*f*5e-9
            d=np.cosh(theta)+50*yn[:n]*np.sinh(theta)
            terms.append(('RX_M4_5ns',(yn[:n]*np.cosh(theta)+.02*np.sinh(theta))/d,hn[:n]/d))
            for name,y,h in terms:
                loss,mag,phase,iso,sep=chain(Y,y,h,f,m,u)
                if name=='50R':
                    base=loss
                    if not cap:
                        row=p['baseline']
                        if sep is None:
                            expected=np.array([float(row[a])for a in ('min_vdf_dB','max_vdf_dB','peak_mag_pct','peak_phase_deg','min_iso_dB','cross_dB')])
                            actual=np.array([loss.min(),loss.max(),mag,phase,iso[:,0].min(),iso[:,1].min()])
                        else:
                            expected=np.array([float(row[a])for a in ('wanted_loss_min','wanted_loss_max','max_mag_pct','max_phase_deg','rejection_min')])
                            actual=np.array([loss.min(),loss.max(),mag,phase,sep.min()])
                        assert np.allclose(actual,abs(expected),atol=.002,rtol=0),(p['code'],expected,actual)
                ratios=[(sep[int(round((x-.15)*100))]-v[m=='DM'],x)for x,v in TARGET.items() if x*1e6<=f[-1]] if sep is not None else []
                key=dict(uH=u,terminal=j,mode=m,C15_pF=cap,end=name)
                row=dict(key,points=n,loss_min_dB=loss.min(),loss_max_dB=loss.max(),added_min_dB=(loss-base).min(),added_max_dB=(loss-base).max(),max_Z_err_pct=mag,max_phase_err_deg=phase,
                    iso_min_dB=''if iso is None else iso.min(),separator_margin_dB=min(ratios)[0] if ratios else '',
                    sep_worst_MHz=min(ratios)[1] if ratios else '',sep_checks=len(ratios),sep_below=sum(a<0 for a,b in ratios))
                out.append(row)
                if cap or name=='RX_M4_5ns':continue
                for x in [.15,1,10,30,50,100,108]:
                    if x*1e6>f[-1]:continue
                    i=int(round((x-.15)*100));level=loss[i]
                    samples.append(dict(key,MHz=x,loss_dB=level,output_dBm_at_1mVrms=60-106.98970004-level,
                       rejection_dB='' if sep is None else sep[i]))
    write('ac.csv',out);write('sensitivity.csv',samples)
    power(yn,hn)
    print('AC sweeps, original baselines matched',len(out),len(DATA['paths']),flush=True)

def power(yn,hn):
    # Source isolation at reduced effective capacitance. C6 starts unpopulated.
    f=F[F<=30e6];rows=[]
    for p in DATA['supply']:
        u,j,m=p['code'];a=p['assumed'];r=p['baseline']
        for bulk in ([0,1.8] if r['case']=='filter_stress' else [0]):
            Y=reduce_lisn(p,f,0,bulk)
            for name,y,h in [('50R',.02,np.ones(len(f))),('RX_M4',yn[:len(f)],hn[:len(f)])]:
                loss,mag,phase,iso,_=chain(Y,y,h,f,m,u)
                if name=='50R' and not bulk:
                    assert abs(iso[:,0].min()-float(r['min_iso_dB']))<.002
                    assert abs(iso[:,1].min()-float(r['cross_dB']))<.002
                rows.append(dict(uH=u,terminal=j,mode=m,end=name,case=r['case'],filter_uF=a['bulk'],
                    feed_uF=a['feed'],added_C6_uF=bulk,loss_min_dB=loss.min(),loss_max_dB=loss.max(),
                    max_Z_err_pct=mag,max_phase_err_deg=phase,iso_dB=iso[:,0].min(),cross_dB=iso[:,1].min(),
                    worst_MHz=f[iso.min(axis=1).argmin()]/1e6,iso_above_40=int(iso.min()>=40)))
    write('power.csv',rows)
    print('power sensitivity sweeps',len(rows),flush=True)

def make_tone(p,fMHz,vrms,cycles=20):
    # At J3/J4 prescribe the actual terminal voltage. Other supply terminals AC-grounded.
    _,j,m=p['code']
    peak=vrms*np.sqrt(2)
    card=[DC_MODEL,RX,f'Xlimit rx recv {SUB}','Rload recv 0 50',f'Vplus eut 0 SIN(0 {peak} {fMHz}Meg)']
    if m in ('+','-'):card+=['Vsrc src 0 0','Vhalt halt 0 0']
    else:
        card += [f'Vother ealt 0 SIN(0 {peak if m=="CM" else -peak} {fMHz}Meg)',
                 'XT1 T1_4 T1_5 T1_6 T1_3 T1_2 0 TT1_KK81','XT2 T2_4 0 T2_6 T2_3 T2_2 0 TT1_KK81']
    for i,k in enumerate(p['rlc']):
        a,b,r,l,c=DATA['branches'][k]
        if [a,b,r,l,c]==['D13_3','0',1,.8,3]:
            card+=['XD13 D13_3 0 plus minus BAV99_LIMITER','Vsense plus minus 0'];continue
        elements=[(x,y)for x,y in [('R',r),('L',l*1e-9),('C',c*1e-12)] if y]
        for h,(x,y) in enumerate(elements):
            end=b if h==len(elements)-1 else f'k{i}_{h}'
            card.append(f'{x}{i} {a} {end} {y:.13e}');a=end
    dt=1e-6/fMHz/128
    card.append(f""".options method=gear reltol=2e-5
.control
set numdgt=12
set wr_singlescale
tran {dt} {cycles*1e-6/fMHz} {(cycles-9)*1e-6/fMHz} {dt}
wrdata data.dat v(rx) v(recv)
quit
.endc
.end""")
    return '\n'.join(card)+'\n'
def tone(job):
    i,fMHz,vrms=job;p=DATA['paths'][i];u,j,m=p['code']
    t,a,b=spice(make_tone(p,fMHz,vrms))
    n=4*128;x=np.arange(n*2);c=np.exp(-2j*np.pi*x[:n]/128)
    def read(v):
        u=np.interp(t[-1]+(x-2*n+1)*1e-6/fMHz/128,t,v)
        amp=np.sqrt(2)*abs(u.reshape(2,n)@c)/n
        return amp[1],db(amp[1]/amp[0]),np.sqrt(np.mean(u[-n:]**2)),abs(u[-n:]).max()
    r,dr,_,_=read(a);v,dv,total,pk=read(b)
    return dict(uH=u,terminal=j,mode=m,MHz=fMHz,line_Vrms=vrms,J5_mVrms=r*1e3,fund_mVrms=v*1e3,total_mVrms=1e3*total,pk_mVpk=pk*1e3,
                loss_dB=db(vrms/v),fund_dBm=db(v)+10*np.log10(20),total_dBm=db(total)+10*np.log10(20),settle_delta_dB=dv)

def tones(pool):
    # Four J3, 5 uH modes. Full RLC model with nonlinear BAV99 in place of its 3 pF proxy.
    cases=list(product(range(4),[1,30],[.001,.1,.5,1.,2.]))
    rows=list(pool.map(tone,cases))
    for row in rows:
        ref=next(k for k in rows if (row['mode'],row['MHz'],.001)==(k['mode'],k['MHz'],k['line_Vrms']))
        row['extra_loss_dB']=row['loss_dB']-ref['loss_dB']
        row['margin_to_minus8_dB']=-8-row['total_dBm']
        row['margin_to_minus5_dB']=-5-row['total_dBm']
    write('tone.csv',rows)
    print('tones',len(rows),'max final 4-cycle drift (dB)',round(max(abs(r['settle_delta_dB'])for r in rows),5),flush=True)

def event(job):
    code,attached,step,temp=job
    supply,start,u,mode,cap,fall=code
    # The DC path and load are the upstream M2.2a reduced sensitivity model.
    deck=DC_MODEL+f"""
Vdc v 0 {supply}
Rp v fp .08
Rn 0 fn .03
Xp fp zp ep tp line
Xn fn zn en tn line
Iload ep en PWL(0 {start} 20u {start} {20+fall}u .1)
Resr ep x .05
Cdut x en {cap}u
"""
    for k in 'pn':
        deck+=(f'Rjp{k} f{k} link{k} .02\nLjp{k} link{k} z{k} 9n\n' if u==5 else f'Cjp{k} f{k} z{k} 1p\n')
    if mode in ('+','-'):
        selected,idle=('tp','tn') if mode=='+' else ('tn','tp')
    else:
        deck+="""XT1 tn ct tp d100 nc1 0 TT1_KK81
XT2 ct 0 nc2 c100 nc3 0 TT1_KK81
R19 c100 cm 71.5
R20 cm 0 71.5
R22 d100 dm 71.5
R23 dm 0 71.5
"""
        selected,idle=('cm','dm') if mode=='CM' else ('dm','cm')
    load=f'{RX}\nXlimit j5 recv {SUB}\nRload recv 0 50' if attached else 'Rload j5 0 50'
    read='recv' if attached else 'j5'
    deck+=f"""Ridle {idle} 0 49.9
Rpick {selected} pin .035
Lpick pin q 10n
R25 q pad 24.9
R26 pad 0 49.9
R27 pad 0 221
R28 pad j5 23.7
R29 j5 0 221
XD13 j5 0 plus minus BAV99_LIMITER
Vsense plus minus 0
{load}
.options method=gear reltol=1e-5
.control
set numdgt=12
set wr_singlescale
tran {step}n 500u 0 {step}n
wrdata data.dat v(ep,en) v(j5) v({read})
quit
.endc
.end
"""
    t,e,j,r=spice(deck,temp)
    assert t[-1]>=499.99e-6 and abs(e[0]-supply)<1. and abs(j[0])<1e-3
    return dict(V=supply,start_A=start,temp_C=temp,uH=u,mode=mode,Ceff_uF=cap,fall_us=fall,step_ns=step,
                EUT_min_V=e.min(),EUT_max_V=e.max(),J5_Vpk=abs(j).max(),
                load_mVpk=1000*abs(r).max(),load_max_mV=1000*r.max(),load_min_mV=1000*r.min(),
                peak_after_us=t[abs(r).argmax()]*1e6-20,positive=int(e.min()>0))

def transient(pool):
    def key(r):
        return (int(r['V']),float(r['start_A']),int(r['uH']),r['path'],float(r['Ceff_uF']),int(r['fall_us']))
    codes=[(v,i,*t)for v,i in [(24,.32),(24,2.5),(60,2.5)]for t in product([5,50],['+','-','CM','DM'],[.1,1,10,100],[1,100])]
    baseline={key(r):(float(r['J5_50ohm_Vpk']),float(r['EUT_diff_min_V'])) for r in csv.DictReader(open(HERE/'original_50ohm.csv'))}
    checks=[c for c in codes if c[3]=='+' and c[5]==1]
    assert len(checks)==24
    for c,r in zip(checks,pool.map(event,[(c,False,40,27)for c in checks])):
        assert abs(r['J5_Vpk']-baseline[c][0])<.0001
    print('matched 50 ohm controls',len(checks),flush=True)
    rows=[]
    for c,r in zip(codes,pool.map(event,[(c,False,40,25)for c in codes])):
        baseline[c]=(r['J5_Vpk'],r['EUT_min_V'])
    print('50 ohm controls at 25 C',len(codes),flush=True)
    for c,r in zip(codes,pool.map(event,[(c,True,40,25)for c in codes])):
        rows.append(dict(r,baseline_mVpk=1000*baseline[c][0],baseline_positive=int(baseline[c][1]>0)))
        if len(rows)%32==0:print('transient',len(rows),flush=True)
    write('transient.csv',rows)
    selected=[]
    for v,i,u in product([24,60],[.32,2.5],[5,50]):
        subset=[k for k,c in enumerate(codes)if c[:3]==(v,i,u) and rows[k]['positive'] and rows[k]['baseline_positive']]
        if not subset:continue
        for metric in ('load_mVpk','EUT_max_V'):
            k=max(subset,key=lambda k:rows[k][metric])
            if k not in selected:selected.append(k)
    refined=[]
    for k,r in zip(selected,pool.map(event,[(codes[k],True,5,25)for k in selected])):
        refined.append(dict(r,delta_load_mVpk=r['load_mVpk']-rows[k]['load_mVpk'],delta_EUT_max_V=r['EUT_max_V']-rows[k]['EUT_max_V']))
    write('refined.csv',refined)
    print('refined cases',len(refined),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',type=Path,default=HERE.parent/'limiter/Checks/RX4.lib')
    parser.add_argument('--subckt',default='RX4')
    parser.add_argument('--out',type=Path,default=HERE)
    parser.add_argument('--jobs',type=int,default=3)
    parser.add_argument('--test',choices=['ac','transient','tone','all'],default='all')
    args=parser.parse_args()
    OUT=args.out.resolve()
    OUT.mkdir(parents=True,exist_ok=True)
    SUB=args.subckt
    sfile=args.model.with_name('S.csv')
    RX=args.model.read_text()
    if RX.strip().splitlines()[-1].strip().lower()=='.end':RX='\n'.join(RX.strip().splitlines()[:-1])
    digest=hashlib.sha256(args.model.read_bytes()).hexdigest()
    print('model',args.model.name,'sha256',digest,flush=True)
    if args.test in ('all','ac'): ac()
    with ThreadPoolExecutor(args.jobs) as pool:
        if args.test in ('all','tone'):tones(pool)
        if args.test in ('all','transient'):transient(pool)

    if args.test=='all':
        assert hashlib.sha256(args.model.read_bytes()).hexdigest()==digest
        artifacts=['input.json','original_50ohm.csv','transient.inc','replay.py']
        sources=[HERE/q for q in artifacts]+[args.model]
        if sfile.is_file():sources.append(sfile)
        generated=[OUT/q for q in ('ac.csv','sensitivity.csv','power.csv','tone.csv','transient.csv','refined.csv')]
        sha={file.name:hashlib.sha256(file.read_bytes()).hexdigest()for file in sources+generated}
        (OUT/'checksums.json').write_text(json.dumps(sha,indent=2)+'\n')
