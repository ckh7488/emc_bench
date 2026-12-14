"""25 C fixed 50-ohm available sine level into added branch. No MMIC compression, relay or fault transients."""
import csv, itertools, math, os, re, tempfile, hashlib, concurrent.futures
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from spice_batch import run_spice
R=Path(__file__).resolve().parent
pads={'R4':(124.,47.5),'R5':(124.,47.4),'BYPASS':(None,None)}
# VF at 1 & 10 mA, forward slope inferred from 10/50 mA, C0, total inductance incl. RF arm and board, ohmic sense
cases={'nom':(.25,.35,5.8,.30,2.15,0),'high':(.32,.41,5.8,.35,2.8,.01),'low':(.16,.25,5.8,.28,1.8,-.01)}
def diode(c):
    v1,v2,rd,cp,ind,t=c
    nvt=(v2-v1-.009*rd)/(math.log(10)-.009/.04*math.log(5))
    rs=rd-nvt*math.log(5)/.04
    iss=.001/math.expm1((v1-.001*rs)/nvt)
    return nvt/.0256926,rs,iss
def dbm(v):return 10*math.log10(20*v*v)
def line(prefix,src,dst,ps,n=1):
    """50 ohm lossless delay approximated by n pi sections. Each mm is 5.934 ps."""
    delay=ps*1e-12/n
    elements=[]
    u=src
    for k in range(n):
        v=dst if k==n-1 else f'{prefix}_{k}'
        elements += [f'C{prefix}{k}a {u} 0 {delay/100}',f'L{prefix}{k} {u} {v} {delay*50}',f'C{prefix}{k}b {v} 0 {delay/100}']
        u=v
    return '\n'.join(elements)+'\n'
def run(j,rx_state="normal"):
    assert rx_state in ("normal","D1_open","both_open")
    level,mhz,mode,case,sites,load,fail=j
    n,rs,iss=diode(cases[case])
    v1,v2,rd,cp,ind,t=cases[case]
    f=mhz*1e6
    measures=f'from={8/f} to={16/f}'
    meter={'rmsout':'rms v(j3)','rmsrx':'rms v(rx)','vmax':'max v(rx)','vmin':'min v(rx)'}
    net=''
    if mode=='BYPASS':
        # Matched lossless input source presented at J3 as a conservative comparison for a sine.
        net='Rsrc v j3 50\n'
    else:
        net='Rsrc v a 50\n'
        sh,series=pads[mode]
        resistors={'R36':sh*(1+t),'R38':sh*(1+t),'R37':series*(1-t)/(2 if mode=='R5' else 1)}
        if mode=='R5':resistors['R39']=resistors['R37']
        if fail in ('R37_R39_short','R37_R39_open'):
            resistors['R37']=resistors['R39']=.005 if fail.endswith('short') else 1e9
        elif fail.startswith('R'):
            name,failure=fail.split('_')
            assert name in resistors
            resistors[name]=.005 if failure=='short' else 1e9
        for name,a,b in [('R36','a','0'),('R37','b','y'),('R39','s','w'),('R38','out','0')]:
            if name not in resistors:continue
            value=resistors[name]
            num=name[1:]
            mid='m'+num
            sr=b!='0'
            net+=f'{name} {a} {mid} {value}\nL{num} {mid} {b} {.64 if sr else 1.25}n\n'
            net+=f'Cr{num} {a} {b} {.08 if sr else .12}p\nCa{num} {a} 0 .18p\n'
            if sr:net+=f'Cb{num} {b} 0 .18p\n'
            meter['p'+num]=f"avg par('v({a},{mid})*v({a},{mid})/{value}')"
        net+=line('a','a','d',3.61*5.934)+line('b','d','b',3.4875*5.934)
        net+='Cfp d 0 .48p\n'
        if mode=='R5':
            net+=line('split','y','s',3.125*5.934)+line('end','w','out',(1.575+math.sqrt(2)*1.825)*5.934)
        else:net+=line('end','y','out',3.40*5.934)
        net+=f'.model LMT D(N={n} IS={iss} RS={rs} CJO={cp}p VJ=0.55 M=0.33)\n'
        for k in range(1,sites+1):
            net+=f'Ld{k} d zz{k} {ind}n\nVs{k} zz{k} z{k} 0\nDa{k} z{k} 0 LMT\n'
            if not (fail=='D4_half_open' and k==2):net+=f'Db{k} 0 z{k} LMT\n'
            if fail=='D4_short' and k==2:net+='Rdshort z2 0 .005\n'
            meter[f'ip{k}']=f'max i(Vs{k})'
            meter[f'in{k}']=f'min i(Vs{k})'
            meter[f'pd{k}']=f"avg par('v(z{k})*i(Vs{k})')"
        delay=50+5.934*(7.45+4.2395+(3.125 if mode=='R5' else 0))
        if load=='50R':
            # Match removes the effect of a lossless 50-ohm line.
            net+='Vthru out j3 0\n'
        else:net+=line('rx','out','j3',delay,4)
    if load.startswith('M4'):
        model=(R/'RX4.lib').read_text()
        if load=='M4stress':
            assert case=='high'
            assert model.count('IS=1.433217952e-07 RS=4 N=1.08182389 CJO=0.3p')==2
            model=model.replace('IS=1.433217952e-07 RS=4 N=1.08182389 CJO=0.3p',f'IS={iss} RS={rs} N={n} CJO={cp}p').replace('1.75n','2.4n')
        # Omit only the failed devices. RF path and ESD capacitance are retained.
        if rx_state=="D1_open": model=model[:model.index("Ld1 ")]+model[model.index("Ld2 "):]
        if rx_state=="both_open": model=model[:model.index("Ld1 ")]+".ends RX4\n"
        net+=model+'\nXm4 j3 rx RX4\n'
    else:net+='Vout j3 rx 0\n'
    deck=f"""* Added preamp output network. 25 C. Available level reference = RF_EQ (AMP) or J2 (BYPASS).
.temp 25
.option tnom=25 method=gear maxord=2 reltol=0.0001
Vsrc v 0 sin(0 {2*math.sqrt(.1*10**(level/10))} {f})
{net}
Rload rx 0 50
.tran {1/f/160} {16/f} 0 {1/f/160}
"""
    for key,value in meter.items():deck+=f'.measure tran {key} {value} {measures}\n'
    deck+='.end\n'
    with tempfile.TemporaryDirectory()as tmp:
        Path(tmp,'d.cir').write_text(deck)
        r=run_spice('-n','-b','d.cir',cwd=tmp,capture_output=True,text=True)
        if r.returncode:raise ValueError(j,r.stderr[-500:])
        pattern=r'^('+'|'.join(meter)+r')\s*=\s*([0-9.\-e+]+)'
        m={key:float(val)for key,val in re.findall(pattern,r.stdout,re.M)}
        if len(m)!=len(meter):raise ValueError(j,m,r.stderr[-500:])
        z=[dbm(m['rmsout']),dbm(m['rmsrx']),max(m['vmax'],-m['vmin'])*1000]
        for k in (1,2):z+=[1000*max(m.get('ip'+str(k),0),-m.get('in'+str(k),0)),1000*m.get('pd'+str(k),0)]
        z += [1000*m.get('p'+k,0)for k in ('36','37','39','38')]
        return (*j,*[round(a,5) for a in z])
if __name__=='__main__':
    assert hashlib.sha256((R/'RX4.lib').read_bytes()).hexdigest()=='67c19f2c6f44894fb250165206f23ddeab8eaadd4efc5c07ac1bb4ccab0bea6c'
    mhz=[50,100,108,200,400,600,800,1000]
    jobs=list(itertools.product([-30,-12,-6,-3,0,10,16,18,20,21],mhz,['R5'],cases,[2],['50R'],['none']))
    jobs+=list(itertools.product([20],mhz,['R4'],['nom','high'],[2],['50R'],['none','R37_short']))
    jobs+=list(itertools.product([20],mhz,['R4'],['high'],[2],['M4stress'],['none','R37_short']))
    jobs+=list(itertools.product([-12,0,20],mhz,['R5'],['nom','high'],[2],['M4'],['none']))
    faults=['none','R36_open','R37_open','R37_short','R39_open','R39_short','R38_open','D4_half_open','D4_short','R37_R39_short']
    jobs+=list(itertools.product([20],mhz,['R5'],['high'],[2],['50R','M4stress'],faults))
    jobs+=list(itertools.product([20],mhz,['R5'],['high'],[1,0],['50R','M4stress'],['none']))
    jobs+=list(itertools.product([20],mhz,['R5'],['nom'],[2],['50R','M4'],['R37_short','R39_short']))
    jobs+=list(itertools.product([20],mhz,['R5'],['nom'],[1],['50R','M4'],['none']))
    jobs+=list(itertools.product([-12,-8,0,4,10,20],mhz,['BYPASS'],['high'],[0],['50R','M4stress'],['none']))
    rows=list(dict.fromkeys(jobs))
    with concurrent.futures.ThreadPoolExecutor(6)as pool, (R/'large.csv').open('w',newline='')as out:
        w=csv.writer(out);w.writerow('Pav_dBm MHz mode case sites termination fault J3_50R_equiv_dBm Load_dBm Load_abs_peak_mV D3_branch_peak_mA D3_avg_mW D4_branch_peak_mA D4_avg_mW R36_avg_mW R37_avg_mW R39_avg_mW R38_avg_mW'.split())
        for ans in pool.map(run,rows):w.writerow(ans)
    print('transient cases:',len(rows))
