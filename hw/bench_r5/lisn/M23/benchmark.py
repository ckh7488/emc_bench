"""Compare selected DUT-to-RF loss points. No extrapolation from the vendor calibration tables."""
from model import old, np, save
from cable import candidate
from robustness import DESIGNS, PICKUP

# Positive loss convention. Frequency in MHz. Tekbox TBL0510-1 table 1 (1 uF)
# and TBL5016-1 table 2 (50 ohm parallel 50 uH). Links in ROBUSTNESS.md.
REFERENCE={5:{.15:.29,.5:.10,1:.10,10:.17,30:.34,50:.51,80:.96,100:1.44},
           50:{.15:.56,.5:.07,1:.03,10:.04,30:.08}}


def readout(path,f,bulk,open_supply):
    y=old.reduce_lisn(path,f,0,bulk)
    # Force 1 V at the DUT. The only input branch is the connector's series R and L.
    a=y[:,1:,1:].copy()
    a[:,-1,-1]+=.02
    if open_supply:
        v=np.linalg.solve(a,-y[:,1:,:1])[:,:,0]
    else:
        v=np.zeros((len(f),3),complex)
        v[:,2]=-y[:,3,0]/a[:,2,2]
    currents=y[:,0,0]+(y[:,0,1:]*v).sum(axis=1)
    branch,=[old.DATA["branches"][i] for i in path["rlc"] if "eut" in old.DATA["branches"][i][:2]]
    assert branch[0]=="eut" and branch[4]==0
    pad=1-currents*(branch[2]+2j*np.pi*f*branch[3]*1e-9)
    return -old.db(v[:,2]),-old.db(v[:,2]/pad)


def main():
    out=[]
    for design,(location,trim) in DESIGNS.items():
        for bias in ("24V_est","zero_bias"):
            rs,rp=PICKUP.get(design,(4.7,620))
            old.DATA=candidate(location,3,trim,dict(cp=1450 if bias=="24V_est" else 2200,rs=rs/4.7,rp=rp/620))
            for path in old.DATA["paths"]:
                u,j,m=path["code"]
                if m not in ("+","-"):
                    continue
                f=np.array(list(REFERENCE[u]))*1e6
                bulk=6 if bias=="24V_est" else 10
                terminal,edge=readout(path,f,bulk,False)
                open_in,open_edge=readout(path,f,bulk,True)
                for i,(mhz,ref) in enumerate(REFERENCE[u].items()):
                    out.append(dict(design=design,bias=bias,uH=u,port=j,mode=m,MHz=mhz,
                                    vendor_loss_dB=ref,J5_dB=terminal[i],delta_dB=terminal[i]-ref,
                                    pad_J5_dB=edge[i],source_open_J5_dB=open_in[i],
                                    source_open_pad_J5_dB=open_edge[i]))
    assert len(out)==len(DESIGNS)*2*4*sum(map(len,REFERENCE.values()))
    save("vendor_points.csv",out)
    for design in DESIGNS:
        for u in (5,50):
            pts=[q for q in out if q["bias"]=="24V_est" and q["uH"]==u and q["design"]==design]
            print(design,u,"DUT 24 V model (dB)")
            for mhz in REFERENCE[u]:
                a=[q["J5_dB"] for q in pts if q["MHz"]==mhz]
                print(mhz,REFERENCE[u][mhz],round(min(a),4),round(max(a),4))


if __name__=="__main__":
    main()
