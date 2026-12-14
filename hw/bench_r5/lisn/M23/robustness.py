"""Independent component and interconnect study, without changing any board."""
from concurrent.futures import ProcessPoolExecutor
import argparse
from model import old, np, save, rx_models, BASE
from cable import candidate, at_receiver

# D13 location, supplemental loading at C14/C15 in pF.
DESIGNS={"M23":("J5",0), "moved":("J1",6.8), "local_trim":("J5",4.7),
         "local56":("J5",5.6), "moved82":("J1",8.2),"lower_R":("J5",5.6),
         "jumper":("J5",5.6)}
PICKUP={"lower_R":(2.2,1500),"jumper":(.025,1000)}
DELAYS=np.arange(0.,10.01,.5)
BANK={}


def init(models):
    global BANK
    BANK=models


def trials():
    # No distributions or yield assumed. Cases point into a deterministic parameter table.
    for v in (24,60):
        for n in range(32):
            yield "mixed",v,n
        for n in range(16):
            yield "ends",v,n
        for n in range(32):
            yield "stack",v,n
        for n in range(16):
            yield "cable",v,n
        for n in range(64):
            yield "cross",v,n
        for n in range(48):
            yield "extra",v,n


def parameters(kind,v,n):
    # Signed factors in [-1,1]. L, RF resistors, DC-blocking capacitors and jumper R vary independently.
    rng=np.random.default_rng((671012 if kind=="extra" else 241214)+n)
    trial=rng.uniform(-1,1,42) if n<16 else rng.choice([-1.,1.],42)
    s,t,u,w,e=[1 if n&(1<<j) else -1 for j in range(5)]
    if kind not in ("mixed","extra"):
        trial[:10]=s
        trial[10:14]=[t,u,t,u]
        trial[14:16]=t
        trial[16:24]=w
        trial[24:]=w
    # Estimated operating capacitances. Same physical components for both polarities.
    cp,cn,c6,bulk,feed=((1450,2200,6.,3.6,.70) if v==24 else (550,2200,3.,2.5,.40))
    p=dict(group=kind,V=v,index=n)
    p.update({f"L{i+1}":1+.10*trial[i] for i in range(10)})
    p.update({f"R{j}":1+.01*trial[i] for i,j in enumerate([35,36,37,38,4,5,13,14,15,16,17,18,30,31,32,33],10)})
    for i,j in enumerate([2,3,4,5,6,7,8,10,11],26):
        c={6:c6,7:feed,8:feed,10:cp*.001,11:cn*.001}.get(j,bulk)
        p[f"C{j}_uF"]=c*(1+(.2 if j in (7,8) else .1)*trial[i])
    p.update(R25_ohm=.0255+.0245*trial[35], R28_ohm=.0255+.0245*trial[36],
             trim_p=1+.05*trial[37],trim_n=1+.05*trial[38],
             D13_pF=2.1+.9*trial[39],rx_sign=int(np.sign(trial[40])))
    p.update(Lscale=1.,Cscale=1.,Z0=50.,air_srf=140.,core_srf=16.,jp_nH=6.)
    if kind not in ("mixed","extra"):
        # Low operating C with both signs of L, at both extremes of receiver coupling.
        p.update(D13_pF=1.2 if t<0 else 3.,rx_sign=w)
        if kind=="stack":
            p.update(Lscale=1+.05*e,Cscale=1-.05*e,trim_p=1-.05*e,trim_n=1-.05*e)
        if kind=="cable":
            p.update(Z0=50+2*u,Lscale=1+.05*t,Cscale=1-.05*t)
        if kind=="cross":
            # Independent polarity of L, clamp C, receiver C, Z0, geometry, and trim.
            p.update(Lscale=1+.05*e,Cscale=1-.05*e,Z0=50+2*w,
                     trim_p=1.05 if n&32 else .95,trim_n=1.05 if n&32 else .95,rx_sign=u)
    if kind=="extra":
        # Different seed and wider model. The air coils may have SRF above or at the 09 limit.
        shifts=rng.uniform(-1,1,6) if n<16 else rng.choice([-1.,1.],6)
        p.update(Lscale=1+.05*shifts[0],Cscale=1+.05*shifts[1],Z0=50+2*shifts[2],
                 air_srf=140+20*shifts[3],core_srf=16+1.6*shifts[4],jp_nH=6+shifts[5])
    return p


def build(p,design):
    location,trim=DESIGNS[design]
    spread={k:v for k,v in p.items() if k[0] in ("L","R") and k[1:].isdigit()}
    rs,rp=PICKUP.get(design,(4.7,620))
    data=candidate(location,p["D13_pF"],0,dict(cp=p["C10_uF"]*1000,cn=p["C11_uF"]*1000,
                    spread=spread,rs=rs/4.7,rp=rp/620))
    for i,branch in enumerate(data["branches"]):
        a,b,r,l,c=BASE["branches"][i]
        ref=a.split("_")[0]
        if design=="jumper" and ref in ("R35","R37") and r==30:
            branch[2]=p["R25_ohm" if ref=="R35" else "R28_ohm"]
        elif ref in ("R25","R28") and r>=20:
            branch[2]=p[ref+"_ohm"]
        elif ref in ("R4","R5") and r==1:
            branch[2]=p[ref]
        elif ref in ("C2","C3","C4","C5") and c==4700000:
            branch[4]=p[ref+"_uF"]*1e6
        elif a in ("Y7","Y8") and b=="0" and c==955000:
            branch[4]=p["C"+a[1]+"_uF"]*1e6
        elif ref.startswith("L") and b==ref+"_2" and r==l==0 and c>0:
            if c<1:
                branch[4]*=(140/p["air_srf"])**2
            elif p["group"]=="extra":
                branch[4]*=(16/p["core_srf"])**2/p[ref]
        elif ref=="JP5" and r==.035 and l==6:
            branch[3]=p["jp_nH"]*p["Lscale"]
        elif r and r<.1 and l and not c and not (ref.startswith("L") and l>100):
            branch[3]*=p["Lscale"]
        elif b=="0" and not l and 0<c<4:
            branch[4]*=p["Cscale"]
    if trim:
        for i,scale in enumerate((p["trim_p"],p["trim_n"])):
            for path in data["paths"]:
                path["rlc"].append(len(data["branches"]))
            data["branches"].append([f"C{14+i}_1","0",.05,2.4,trim*scale])
    return data,at_receiver(BANK[p["rx_sign"]],p["D13_pF"] if location=="J1" else 0)


def port(f,y0,z0):
    # Direct 50 ohm load, then the same 05A behind 0..10 ns of lossless line.
    gamma=(1-z0*y0)/(1+z0*y0)
    delayed=gamma*np.exp(-4j*np.pi*1e-9*DELAYS[:,None]*f)
    return np.vstack([np.full(len(f),.02),(1-delayed)/(z0*(1+delayed))])


def calc(p,design,dense=True,verify=False):
    old.DATA,(y0,h)=build(p,design)
    for u in (5,50):
        n=10786 if u==5 else 2986
        idx=np.arange(n) if dense else np.unique(np.r_[:86,85:n:10,2985,n-1])
        f=old.F[idx]
        y=port(f,y0[idx],p["Z0"])
        for path in old.DATA["paths"]:
            uh,j,m=path["code"]
            if u!=uh or m not in ("+","-"):
                continue
            Y=old.reduce_lisn(path,f,0,p["C6_uF"])
            d=Y[:,3,3]+y
            q=Y[:,:3,3]
            z=1/(Y[:,0,0]-q[:,0]**2/d)
            ratio=z/old.refz(u,f)
            error=abs(abs(ratio)-1)*100
            loss=-old.db(q[:,0]/d[0])
            if u==50:
                phase=abs(np.angle(ratio,deg=True))
                # Solve the 3 terminated ports once. The fourth port is a rank-one update.
                invq=np.linalg.solve(Y[:,:3,:3]+.02*np.eye(3),q[:,:,None])[:,:,0]
                g=(q*invq).sum(axis=1)
                iso=-old.db(.04*abs(invq[:,1:]).max(axis=1)/q[:,0]*d/(d-g))
            assert np.isfinite(error).all() and np.isfinite(loss).all()
            if u==50:
                assert np.isfinite(phase).all() and np.isfinite(iso).all()
            if verify:
                for a in (0,1,11,21):
                    l0,er,ph,iso0,_=old.chain(Y,y[a],np.ones(len(f)),f,m,u)
                    assert abs(er-error[a].max())<1e-6
                    if a==0:
                        assert np.max(abs(l0-loss))<1e-6
                    if u==50:
                        assert abs(ph-phase[a].max())<1e-6
                        assert np.max(abs(iso0.min(axis=1)-iso[a]))<1e-6
            out=dict(design=design,group=p["group"],V=p["V"],index=p["index"],uH=u,
                     port=j,mode=m,points=len(f),J5max_dB=max(loss[f<=30e6]),
                     J5high_dB=max(loss[f>30e6]) if u==5 else "",
                     J5_Z_pct=error[0].max(),J5_phase_deg=phase[0].max() if u==50 else "",
                     J5_iso_dB=iso[0].min() if u==50 else "")
            for key,vals in (("Z",error),("phase",phase if u==50 else None),
                            ("iso",iso if u==50 else None)):
                for suffix in ("","_MHz","_ns"):
                    out[key+suffix]=""
                if vals is None:
                    continue
                a,b=np.unravel_index((np.argmin if key=="iso" else np.argmax)(vals),vals.shape)
                out[key]=vals[a,b]
                out[key+"_MHz"]=f[b]/1e6
                out[key+"_ns"]=DELAYS[a-1] if a else "J5"
            out["J5_ok"]=int(out["J5max_dB"]<=1 and out["J5_Z_pct"]<=20 and
                (out["J5high_dB"]<=2 if u==5 else out["J5_phase_deg"]<=11.5 and out["J5_iso_dB"]>=40))
            out["overall_ok"]=int(out["J5_ok"] and out["Z"]<=20 and
                (u==5 or (out["phase"]<=11.5 and out["iso"]>=40)))
            yield out


def solve(job):
    design,p,dense=job
    return list(calc(p,design,dense,verify=p["index"]==0 and p["group"]=="mixed" and p["V"]==24))


def run(designs,jobs,dense=True):
    params=[parameters(*x) for x in trials()]
    tasks=[(tag,p,dense) for tag in designs for p in params]
    with ProcessPoolExecutor(jobs,initializer=init,initargs=(rx_models(),)) as pool:
        r=[]
        for i,paths in enumerate(pool.map(solve,tasks),1):
            r+=paths
            if i%64==0:
                print(i,"of",len(tasks),flush=True)
    assert len(r)==len(tasks)*8
    if dense:
        save("joint_inputs.csv",params)
    for tag in designs:
        data=[q for q in r if q["design"]==tag]
        if dense:
            save(f"joint_{tag}.csv",data)
        for group in ("mixed","ends","stack","cable","cross","extra"):
            a=[q for q in data if q["group"]==group]
            b=[q for q in a if not q["overall_ok"]]
            print(tag,group,"fail rows",sum(1-q["J5_ok"] for q in a),len(b),"of",len(a),
                  "max Z",round(max(q["Z"] for q in a),3),
                  "phase",round(max(q["phase"] for q in a if q["uH"]==50),3),
                  "iso",round(min(q["iso"] for q in a if q["uH"]==50),3),flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--jobs",type=int,default=6)
    cli.add_argument("--quick",action="store_true")
    cli.add_argument("design",nargs="*")
    args=cli.parse_args()
    run(args.design or list(DESIGNS),args.jobs,not args.quick)
