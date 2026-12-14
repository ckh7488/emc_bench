"""Sample the 16 + 05A small-signal path. This cannot qualify pickup or protection."""
import argparse
import csv
from io import StringIO
import numpy as np

from small import options, c
from network import R, db, ext, f

# Mini-Circuits GALI-74+_VIEW, typical gain. See METHOD.md for scope.
EXT = np.loadtxt(StringIO("""# MHz G_64 G_80 at 25 C
1200 21.13 21.27
1400 20.42 20.57
1600 19.69 19.82
1800 19.02 19.16
2000 18.39 18.52
2200 17.78 17.92
2400 17.23 17.38
2600 16.69 16.80
2800 16.19 16.31
3000 15.71 15.84"""))


def rx(mhz):
    """Linearize the unmodified RX4.lib at zero bias and 25 °C. Both ports are 50 Ω."""
    import re
    net = (R / 'RX4.lib').read_text(encoding='ascii')
    aliases = {'0': None, 'IN': 0, 'OUT': 1}
    models = {}
    edges = []
    for line in net.splitlines():
        if line.startswith('.model'):
            assert re.search(r'CJO=[0-9.]+p ', line)
            models[line.split()[1]] = {n: float(v) for n,v in re.findall(r'(IS|RS|N|CJO)=([0-9.e+-]+)',line)}
            continue
        if not line or line[0] not in 'RCLDV':
            continue
        name,a,b,v = line.split()
        for n in (a,b):
            if n not in aliases:
                aliases[n]=len(aliases)-1
        if name.startswith('V'):
            assert v=='0' and aliases[b]==len(aliases)-2
            aliases[b]=aliases[a]
        else:
            edges.append((name[0],a,b,v))
    # Eliminate zero-volt current sensors before assigning matrix indices.
    ports=['IN','OUT']
    groups = {aliases[n]:i for i,n in enumerate(ports)}
    for _,a,b,_ in edges:
        for n in (a,b):
            if n!='0': groups.setdefault(aliases[n],len(groups))
    y=np.zeros((len(mhz), len(groups),len(groups)),dtype=complex)
    w=2j*np.pi*mhz*1e6
    for kind,a,b,v in edges:
        if kind=='D':
            d=models[v]
            y0=d['IS']/(d['N']*0.02569258)+w*d['CJO']*1e-12
            value=y0/(1+d['RS']*y0)
        else:
            suffix=next((s for s in ('Meg','p','n') if v.endswith(s)),'')
            val=float(v.removesuffix(suffix))*{'Meg':1e6,'p':1e-12,'n':1e-9,'':1.}[suffix]
            value=1/val if kind=='R' else (w*val if kind=='C' else 1/(w*val))
        for u,t in ((a,b),(b,a)):
            if u=='0': continue
            i=groups[aliases[u]]
            y[:,i,i]+=value
            if t!='0': y[:,i,groups[aliases[t]]]-=value
    y[:,0,0]+=.02
    y[:,1,1]+=.02
    i=np.zeros((len(groups),2))
    i[0,0]=i[1,1]=.04
    s=np.linalg.solve(y,np.broadcast_to(i,(len(mhz),*i.shape)))[:,:2]-np.eye(2)
    assert np.max(abs(s[:,0,1]-s[:,1,0]))<1e-6
    return s[:,0,0],s[:,1,0],s[:,1,1]



def compare():
    # No chip gain sample below 50 MHz. Leave AMP empty at 30 MHz.
    mhz = np.r_[30, f[:2], 108, f[2:4], 500, f[4:], EXT[:, 0]]
    gain = np.interp(mhz, np.r_[f, EXT[:, 0]],
                     np.r_[c['G'], EXT[:, 1] + (75.67-64)/16 * (EXT[:, 2]-EXT[:, 1])])
    mask = mhz >= 50
    gain[~mask] = np.nan
    a, b, by, _ = ext(mhz, **options())
    old_a, old_b, _, _ = ext(mhz, **options('R5.1'))
    prev_a, prev_b, _, _ = ext(mhz, **options('R5.2'))
    # Same direct copper as R5.3 with the R5.2 equalizer values left unchanged.
    direct_a, direct_b, _, _ = ext(mhz, **dict(options('R5.2'), p4=None))
    load = rx(mhz)
    # Check the port reduction and diode units against the archived ngspice data.
    ref = np.genfromtxt(R / 'M4_50_100.csv', names=True, delimiter=',')
    idx = np.isin(mhz, ref['Hz']/1e6)
    for key, s in zip(('S11','S21','S22'), load):
        np.testing.assert_allclose(s[idx], ref[key+'_re'] + 1j*ref[key+'_im'], atol=2e-5)
    old = gain + db(old_a[1]*old_b[1])
    amp = gain + db(a[1]*b[1])
    seven = np.genfromtxt(R / 'gain.csv', names=True, delimiter=',')
    np.testing.assert_allclose(amp[np.isin(mhz, f)], seven['R5_3_dB'], atol=1e-6)
    # Matched source and chip, direct connection at J3. No cable phase.
    def attach(out):
        return db(load[1] / (1-out[2]*load[0]))
    np.testing.assert_allclose(old[np.isin(mhz, f)], seven['R5_1_dB'], atol=1e-6)
    reference = {100:20.2, 500:20., 1000:19.8, 2000:19., 3000:17.6}
    target = np.array([reference.get(x,np.nan) for x in mhz])
    prev = gain + db(prev_a[1]*prev_b[1])
    np.testing.assert_allclose(prev[np.isin(mhz, f)], seven['R5_2_dB'], atol=1e-6)
    direct = gain + db(direct_a[1]*direct_b[1])
    columns = [target, old, prev, direct, amp, amp-target, db(by[1]), db(load[1]), amp + attach(b), db(by[1]) + attach(by)]
    table = StringIO()
    writer = csv.writer(table, lineterminator='\n')
    writer.writerow('MHz use RX4_model TBWA2_20_dB R5_1_AMP_dB R5_2_AMP_dB direct_old_EQ_dB R5_3_AMP_dB delta_vs_TBWA2_dB BYP_dB RX4_S21_dB R5_3_AMP_RX4_dB BYP_RX4_dB'.split())
    for i, freq in enumerate(mhz):
        writer.writerow([int(freq), 'core' if freq <= 1000 else 'exploratory',
                         'in_band' if freq <= 108 else 'extrapolated',
                         *[f'{x[i]:.4f}' if np.isfinite(x[i]) else '' for x in columns]])
    return table.getvalue()


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    path = R / 'probe_band.csv'
    result = compare()
    if cli.parse_args().check:
        if result != path.read_text(encoding='ascii'):
            raise SystemExit('probe_band.csv must be regenerated')
    else:
        path.write_bytes(result.encode('ascii'))
    print('16 + 05A sample points:', len(result.splitlines()) - 1)

