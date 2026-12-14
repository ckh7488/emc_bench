"""Illustrative 25 C steady sine response. Not transient, power, failure or ESD ratings.
python model.py && python nonlinear.py. Requires ngspice on PATH and NumPy >= 2.
"""
from model import *
from collections import Counter
import sys
def bom():
    a=Counter();p=[]
    for z in xml.findall('components/comp'):
        ref=z.get('ref');part=m[ref];case=z.findtext('footprint').split(':')[-1]
        if not ref.startswith('H'):
            assert part
            a[part,case]+=1
            p.append([ref,z.findtext('value'),part,case,2])
    assert sum(a.values())==(14 if pad16 else 11)
    assert m['D1']==m['D2']=='BAT1504WH6327XTSA1' and m['D3']=='NUP2114UCMR6T1G'
    assert all(m['C'+str(k)]=='GRM31C5C2A104JA01L'for k in range(1,5))
    assert m['R1']==m['R2']=='CRGP2512F1M0'
    table('../BOM.csv' if pad16 else 'historical_BOM.csv','MPN Package Per_board For_05A_05B',[(x,y,k,k*2) for (x,y),k in a.items()])
    table('../Positions.csv' if pad16 else 'historical_Positions.csv','Reference Value MPN Package Qty_05A_05B',p)
def screen():
    assert Path('RX4.lib').read_text()==model()
    rows=[]
    for co in ['typ','low','high']:
        for rf in (1.,0.8,1.25):
            f,L,B,z=stats(ac(model(co,rf)))
            i=np.argmin(abs(f-30e6))
            rows.append([co,rf,min(L),max(L),min(B),z[i].real,z[i].imag])
    table('AC_sensitivity.csv','profile L_factor_C_inverse min_IL_dB max_IL_dB min_RL_dB R30_ohm X30_ohm',rows)
    f,L,B,z=stats(ac(model(),sw='lin 1001 108Meg 1G'))
    table('AC_extra_not_qualified.csv','Hz loss_dB RL_dB Rin_ohm Xin_ohm',zip(f,L,B,z.real,z.imag))
    print('AC model at 1GHz (outside validation band):',L[-1],B[-1],z[-1])
def tone(test):
    co,hz,db=test
    if co=='split':sm=model(split=True)
    elif co in ('low','high','typ'):sm=model(co)
    else:sm=model(fault=co)
    ix=[n for n in [1,2] if f'Vs{n} ' in sm]
    extra=' '.join(f'i(v.xrx.vs{n}) v(xrx.dd{n})' for n in ix)
    pk=2*(2*.05*10**(db/10))**.5
    per=1/hz
    # Allow zero-mean conditions after a smooth 4-period ramp. Last 4 periods integrated independently.
    data=spice(f"""RX4 power sweep
{sm}
.temp 25
.options reltol=0.00002 abstol=1e-11 itl4=140 trtol=5
Bsig gen 0 v={pk:.14g}*sin(2*pi*{hz}*time)*min(1,time*{hz}*0.25)
Rsrc gen in 50
Rload out 0 50
Xrx in out RX4
.control
set wr_singlescale
set numdgt=13
tran {per/240} {per*20} {per*14} {per/180}
wrdata output.dat v(out) {extra}
quit
.endc
.end
""")
    assert data[-1,0]>19.999*per
    phase=data[:,0]*hz
    def window(start):
        u=np.linspace(start,start+2,2048,endpoint=False)
        v=np.column_stack([np.interp(u,phase,c)for c in data[:,1:].T])
        return u,v
    u,t=window(18);y=t[:,0]
    y0=window(16)[1][:,0]
    err=abs(10*np.log10(np.mean(y*y)/np.mean(y0*y0)))
    rms=np.mean(y*y)**.5
    power=10*np.log10(rms*rms/.05)
    fund=np.sqrt(2)*abs(np.mean(y*np.exp(-2j*np.pi*u)))
    one=10*np.log10(fund*fund/.05)
    di=1000*np.max(abs(t[:,1::2]))
    pd=1000*np.max(np.mean(t[:,1::2]*t[:,2::2],axis=0))
    return [co,hz,db,power,one,np.max(abs(y))*1000,rms*1000,di,pd,err]
def main():
    bom();screen()
    samples=[(co,int(f*1e6),db) for co in ['typ','low','high','split','D1open','D2open','C1short','C2short','C1open','C2open']
        for f in ([.15,1,10,30,50,80,100,108]if co=='typ'else[.15,30,108])
        for db in ([-40,-20,-12,-10,-8,-5,0,5,10,16,20] if co in ['typ','low','high'] else [-20,0,10,20])]
    with futures.ThreadPoolExecutor(4)as pool:rows=list(pool.map(tone,samples))
    table('CW_50.csv','profile Hz input_avail_dBm out_total_dBm out_fund_dBm out_mVpk out_mVrms max_branch_mApk max_branch_avg_mW last_windows_dB',rows)
    print(len(rows),'tones, max last windows diff dB',max(r[-1]for r in rows))
    for r in rows:
        if r[0]=='typ' and r[1]==30000000:print('30MHz',*(round(v,4)for v in r[2:]))
if __name__=='__main__':main()
