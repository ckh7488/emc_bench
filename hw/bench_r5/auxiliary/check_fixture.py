"""Static geometry, component and transfer checks. No connection to instruments.

Python 3.10+. Run with --write to regenerate model.csv. Nominal lumped calculations
only, independent of board parasitics. verify.py separately uses KiCad for parity.
"""
from pathlib import Path
import csv, io, itertools, math, re, sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
NAMES = {'07':'lpad_150_50','08':'osl_starjig','09':'coil_jig'}
SMA = '142-0701-851'
PI = math.pi

def parse(path):
    stack=[[]]
    for token in re.findall(r'"(?:\\.|[^"\\])*"|[^\s()"]+|[()]',path.read_text(encoding='utf8')):
        if token=='(':
            stack.append([])
        elif token==')':
            node=stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(token.strip('"'))
    assert len(stack)==1 and len(stack[0])==1
    return stack[0][0]

def find(node,name):
    return [x for x in node[1:] if isinstance(x,list) and x[0]==name]

def get(node,name):
    return find(node,name)[0]

def point(node,name='at'):
    return tuple(map(float,get(node,name)[1:3]))

def check_return_via(pcb, fp):
    # Same-net copper can pass DRC even when the drill opens inside a hand-solder pad.
    pad=next(p for p in find(fp,'pad') if p[1]=='2')
    if get(pad,'net')[1]!='GND':
        return
    x,y=point(fp)
    at=get(fp,'at')
    angle=math.radians(float(at[3]) if len(at)>3 else 0)
    c,s=math.cos(angle),math.sin(angle)
    px,py=point(pad)
    w,h=point(pad,'size')
    distances=[]
    for via in find(pcb,'via'):
        vx,vy=point(via)
        dx,dy=vx-x,vy-y
        u,v=c*dx-s*dy-px,s*dx+c*dy-py
        gap=math.hypot(max(abs(u)-w/2,0),max(abs(v)-h/2,0))
        assert gap-float(get(via,'size')[1])/2>=.25-1e-6, (x,y,vx,vy)
        if get(via,'net')[1]=='GND':
            distances.append(math.hypot(u,v))
    assert distances and math.isclose(min(distances),1.2375,abs_tol=1e-6), (x,y)


def check_cad():
    nets={}
    values={}
    for board,name in NAMES.items():
        d=ROOT/name
        p=parse(d/(name+'.kicad_pcb'))
        xml=ET.parse(d/(name+'.net.xml'))
        bom={r['ref']:r for r in csv.DictReader((d/'assembly.csv').open(encoding='utf-8-sig'))}
        refs={get(f,'property')[2]:f for f in find(p,'footprint')}
        parts={c.get('ref'):c for c in xml.findall('.//comp')}
        assert bom.keys()==refs.keys()==parts.keys(),board
        expected={'07':12,'08':24,'09':4}
        assert sum(r['method']=='HAND' for r in bom.values())==expected[board]
        pads={}
        for ref,fp in refs.items():
            c=parts[ref]
            mpn=c.findtext('fields/field[@name="MPN"]') or ''
            assert c.findtext('footprint')==fp[1],(board,ref)
            assert bom[ref]['mpn']==mpn and bom[ref]['method']==('HAND' if mpn else 'MECH')
            if ref.startswith('R'):
                check_return_via(p,fp)
                values[board,ref]=float(c.findtext('value').split('_')[0].replace('R','.'))
            for pad in find(fp,'pad'):
                if find(pad,'net'):
                    pads.setdefault(ref+'.'+pad[1],set()).add(get(pad,'net')[1])
            if mpn==SMA:
                assert not any(get(x,'layer')[1].endswith('SilkS') for x in find(fp,'fp_line'))
                holes=[z for z in find(fp,'pad') if z[2]=='thru_hole']
                assert len(holes)==6
                for pad in holes:
                    x,y=point(pad)
                    assert abs(y)+float(get(pad,'drill')[1])/2<=3.31 and pad[1]=='2'
                for pad in find(fp,'pad'):
                    if pad[2]=='smd' and pad[1]=='2':
                        x,y=point(pad)
                        w,h=point(pad,'size')
                        assert min(x+w/2,4.75)-max(0,x-w/2)>4.19
                        assert min(abs(y)+h/2,4.76)-max(3.75,abs(y)-h/2)>.79
            if mpn=='61300211121':
                a,b=find(fp,'pad')
                assert math.isclose(math.dist(point(a),point(b)),2.54)
                assert all(float(get(pad,'drill')[1])==1.1 for pad in [a,b])
        nodes={}
        for net in xml.findall('.//net'):
            netname=net.get('name')
            for pin in net.findall('node'):
                key=pin.get('ref')+'.'+pin.get('pin')
                assert pads[key]=={netname},(board,key)
                nodes[key]=netname.lstrip('/')
        assert nodes.keys()==pads.keys()
        nets[board]=nodes
        if board=='08':
            banana=refs['J1']
            assert len(find(banana,'fp_arc'))==4
            assert len(find(banana,'fp_line'))==4
            assert math.dist(*[point(z) for z in find(banana,'pad')])==20
            assert all(get(z,'layer')[1]=='Edge.Cuts' for z in find(banana,'fp_arc')+find(banana,'fp_line'))
            assert {nodes['J4.'+str(i)] for i in range(1,9)}=={'RJ45_CM'}
            assert nodes['J4.SH']=='RJ45_SH'
        if board=='09':
            test=find(refs['J3'],'pad')
            assert len(test)==2
            target=[(-13.325,9.35),(13.325,-9.35)]
            assert [point(z) for z in test]==target
            assert [float(get(z,'drill')[1]) for z in test]==[1.8,1.8]
            lisn=ROOT.parent/'lisn/LISN_M22a/lisn_main.kicad_pcb'
            if lisn.exists():
                coil=[f for f in find(parse(lisn),'footprint') if get(f,'property')[2] in ('L7','L8','L9','L10')]
                assert len(coil)==4
                for f in coil:
                    assert [point(z) for z in sorted(find(f,'pad'),key=lambda z:z[1])]==target
            ko=next(x for x in find(p,'zone') if find(x,'keepout'))
            assert set(get(ko,'layers')[1:])=={'F.Cu','B.Cu'}
            assert get(get(ko,'keepout'),'copperpour')[1]=='not_allowed'
            assert len([x for x in find(p,'segment') if 'DUT' in get(x,'net')[1]])==4
        print(board,'parts',len(bom),'signal/pad identities',len(nodes),'PASS')
    def net(board,name,refs):
        assert {k for k,v in nets[board].items() if v==name}==set(refs.split()),(board,name)
    for n,r in {'A_150':'J1.1 R1.1 R2.1','A_50':'J2.1 R1.2 R2.2 R3.1 R4.1','B_150':'J3.1 R5.1 R6.1','B_50':'J4.1 R5.2 R6.2 R7.1 R8.1'}.items():
        net('07',n,r)
    for n,r in {'AUX_150_BUS':'J3.1 R3.1 R4.1','BAN_SIG':'J1.1 J2.1 J8.1 J9.1 J10.1','CAL_50_NODE':'J8.2 R5.1','CAL_150_NODE':'J9.2 R2.1','RJ45_SH':'J4.SH J5.1','SMA_150_LOAD':'J7.1 R1.1','STAR_C':'R6.2 R7.2 R8.2 R9.2 R10.2 R11.2','STAR_P1':'J11.1 R6.1 R7.1','STAR_P2':'J12.1 R8.1 R9.1','STAR_P3':'J13.1 R10.1 R11.1'}.items():
        net('08',n,r)
    assert all(nets['08'][key]=='GND' for key in ['J1.2','J5.2','J10.2'])
    for n,r in {'DUT_P1':'J1.1 J3.1','DUT_P2':'J2.1 J3.2','CAL_50R':'TP7.1 R1.1 R2.1','CAL_THRU':'TP8.1 TP9.1'}.items():
        net('09',n,r)
    assert nets['09']['TP6.1']=='GND' and nets['09']['TP5.1'].startswith('unconnected')
    return {k:[values[k,'R'+str(i)]for i in range(1,num+1)] for k,num in [('07',8),('08',11),('09',2)]}

def parallel(a,b):
    return a*b/(a+b)

def db(x):
    return 20*math.log10(abs(x))

def lpad(r):
    # ABCD = series R followed by a shunt conductance. Voltage ratios
    # refer to the loaded input terminal of the network, not open-source voltage.
    rs=parallel(*r[:2])
    rp=parallel(*r[2:])
    sh=parallel(50,rp)
    forward=rs+sh
    reverse=parallel(rs+150,rp)
    s21=2*math.sqrt(150*50)/(50*(1+rs/rp)+rs+150*50/rp+150)
    return dict(Rseries=rs,Rshunt=rp,Z150=forward,Z50=reverse,IL_dB=-db(s21),
                V150to50_dB=db(sh/forward),V50to150_dB=db(150/(150+rs)))

def calculate(values):
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerow(['board','case','quantity','value','unit'])
    def row(b,k,name,val,unit):
        w.writerow([b,k,name,f'{val:.8f}',unit])
    assert values['07'][:4]==values['07'][4:]==[150,680,75,330]
    assert values['08']==[150]*4+[49.9]+[34.8]*6
    assert values['09']==[100,100]
    r=values['07'][:4]
    corners=[lpad([a*b for a,b in zip(r,c)])for c in itertools.product([.99,1.01],repeat=4)]
    for k,v in lpad(r).items():
        unit='dB' if k.endswith('_dB') else 'ohm'
        row('07','nominal',k,v,unit)
        row('07','corner_min',k,min(a[k]for a in corners),unit)
        row('07','corner_max',k,max(a[k]for a in corners),unit)
    q=values['08']
    for ref,val in [('J8',q[4]),('J9',q[1]),('J10',0),('J7',q[0]),('J3',parallel(*q[2:4]))]:
        row('08',ref,'R',val,'ohm')
        row('08',ref,'Gamma_50',(val-50)/(val+50),'ratio')
    r=parallel(q[5],q[6])
    row('08','star','Zin_two_ports_50',r+(r+50)/2,'ohm')
    row('08','star','loss_two_ports_50',-db(100/(3*(50+r))),'dB')
    row('09','TP7','R',parallel(*values['09']),'ohm')
    # Idealized resonator for a sensitivity study, not guaranteed coil geometry.
    for L in (2.25e-6,2.5e-6,2.75e-6):
        c=1/((2*PI*120e6)**2*L)
        case=f'{L*1e6:.2f}uH'
        row('09',case,'total_C_for_120MHz',c*1e12,'pF')
        row('09',case,'f_if_extra_0.10pF',1/(2*PI*math.sqrt(L*(c+1e-13)))*1e-6,'MHz')
    for mhz in (.5,1,2,5,120):
        omega=2*PI*mhz*1e6
        L=2.5e-6
        cap=1/((2*PI*120e6)**2*L)
        z=1/(1/(1+1j*omega*L)+1j*omega*cap)
        s21=100/(100+z)
        assert abs(100*(1/s21-1)-z)<1e-6
        row('09',str(mhz)+'MHz','series_1ohm_S21',db(s21),'dB')
    return out.getvalue()

if __name__=='__main__':
    path=ROOT/'model.csv'
    calc=calculate(check_cad())
    if '--write' in sys.argv:
        path.write_text(calc,encoding='utf-8')
    assert path.read_text(encoding='utf-8')==calc
    print('PASS · static CAD / BOM / topology / ideal model')
