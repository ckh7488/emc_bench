"""Re-export CAM to a temporary folder. Compare final files with pads, BOM and assembly groups."""
from collections import Counter
import math
import re
from pathlib import Path
import sys
from screen import ROOT, PCB, OUT, TemporaryDirectory, call, csv, json, save
from check import read, parts, ref, at, get, uq, val, NEW

def angle(fp):
    a = get(fp,'at')
    return float(a[3]) if len(a)>3 else 0.

def pos(fp, pad):
    x,y = at(fp)
    u,v = at(pad)
    a = math.radians(angle(fp))
    return (round(x+u*math.cos(a)+v*math.sin(a),6),
            round(y-u*math.sin(a)+v*math.cos(a),6))

def holes(path):
    diam = {}
    tool = None
    result = Counter()
    for line in path.read_text().splitlines():
        if re.fullmatch(r'T\d+C[\d.]+',line):
            name,size = line.split('C')
            diam[name] = float(size)
        elif re.fullmatch(r'T\d+',line):
            tool = diam[line]
        elif line.startswith('X'):
            x,y = map(float,line[1:].split('Y'))
            result[(x,-y,tool)] += 1
    return result

def stencil(path):
    result = Counter()
    component = None
    for line in path.read_text().splitlines():
        if line.startswith('%TO.C,'):
            component = line[6:-2]
        if line.startswith('%TD'):
            component = None
        if line.endswith('D03*'):
            assert component
            m = re.fullmatch(r'X(-?\d+)Y(-?\d+)D03\*',line)
            result[(component,int(m[1])/1e6,-int(m[2])/1e6)] += 1
    return result

def profile(path):
    # KiCad 10 4.6 mm Gerber. Four mechanical holes have flat sides and circular ends.
    expected = Counter()
    def edge(a,b,ctr=None):
        return (*sorted((a,b)),ctr)
    outer = [(0,0),(206,0),(206,188),(0,188)]
    for a,b in zip(outer,outer[1:]+outer[:1]):
        expected[edge(a,b)] += 1
    for x,y in [(11,143),(31,143),(122,121),(142,121)]:
        pts = [(round(x+i*4.445,6),round(y+j*1.709790,6)) for i in (-1,1) for j in (-1,1)]
        for i in (0,2):
            expected[edge(pts[i],pts[i+1])] += 1
        for i in (0,1):
            expected[edge(pts[i],pts[i+2],(x,y))] += 1
    actual = Counter()
    for line in path.read_text().splitlines():
        if line in ('G01*','G02*','G03*'):
            mode = line
        if not line.startswith('X'):
            continue
        m = re.fullmatch(r'X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0([12])\*',line)
        x,y,i,j,d = [int(v) if v else 0 for v in m.groups()]
        end = (x/1e6,-y/1e6)
        if d==1:
            ctr = None
            if i or j:
                assert mode=='G02*' and abs(math.hypot(i,j)/1e6-4.7625)<1e-6
                ctr = (round(start[0]+i/1e6,6),round(start[1]-j/1e6,6))
                assert (start[0]<end[0]) == (start[1]<ctr[1])
            else:
                assert mode=='G01*'
            actual[edge(start,end,ctr)] += 1
        start = end
    assert actual==expected, (actual-expected,expected-actual)

def power_routes(pcb,fps):
    # Inspect the projected copper before drilling. A through hole joins its two faces only
    # at a real plated pad. This screen does not model barrel, solder or contact resistance.
    from shapely.geometry import Point
    sys.path.insert(0,str(ROOT/'tools'))
    import compare_board_copper as copper
    from collections import defaultdict
    shapes=copper.board_copper(pcb)
    anchors=defaultdict(list)
    for k in ['J1','J2','J3','J4','F1','Q1','C7','C8','JP1','JP2',*[f'L{i}' for i in range(1,11)]]:
        fp=fps[k]
        for pad in parts(fp,'pad'):
            name=val(pad,'net')
            if not name.startswith('/') or name in ('/GND','/GATE_DRV'):
                continue
            anchors[name].append((k,Point(pos(fp,pad)),pad[2]=='thru_hole'))
    assert len(anchors)==16
    for net,pins in anchors.items():
        clusters=[]
        for layer in ['F.Cu','B.Cu']:
            geom=copper.polygon_union(shapes.get((net,layer),[])).buffer(-.60)
            for poly in copper.pcb.iter_polygons(geom):
                ids={i for i,(_,point,pth) in enumerate(pins) if (pth or layer=='F.Cu') and poly.covers(point)}
                if not ids:
                    continue
                other=[]
                for connected in clusters:
                    if connected & ids:
                        ids |= connected
                    else:
                        other.append(connected)
                clusters=other+[ids]
        assert len(clusters)==1 and len(clusters[0])==len(pins), (net,clusters)
    return len(anchors)

def audit(d):
    pcb = PCB/'lisn_main.kicad_pcb'
    s = read(pcb)
    fps = {ref(fp):fp for fp in parts(s,'footprint')}
    bom = {r['Ref']:r for r in csv.DictReader((PCB/'BOM.csv').read_text(encoding='utf-8-sig').splitlines())}
    assert len(bom)==118 and bom.keys()==fps.keys()
    for args in [['gerbers','--layers','F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts','-o','./'],
                 ['drill','--format','excellon','--excellon-separate-th','--drill-origin','absolute','--excellon-units','mm','-o','./'],
                 ['pos','--format','csv','--units','mm','--side','both','--smd-only','--exclude-dnp','-o','positions.csv']]:
        call(['kicad-cli','pcb','export',*args,str(pcb)],d)
    rows = list(csv.DictReader((d/'positions.csv').read_text().splitlines()))
    placed = {r['Ref'] for r in rows}
    assert len(placed)==len(rows)==71
    paste = Counter()
    drill = {'PTH':Counter(),'NPTH':Counter()}
    for r,fp in fps.items():
        for pad in parts(fp,'pad'):
            xy = pos(fp,pad)
            if '"F.Paste"' in get(pad,'layers'):
                paste[r,*xy] += 1
            if get(pad,'drill'):
                kind = {'np_thru_hole':'NPTH','thru_hole':'PTH'}[pad[2]]
                drill[kind][(*xy,float(val(pad,'drill')))] += 1
    for via in parts(s,'via'):
        drill['PTH'][(*at(via),float(val(via,'drill')))] += 1
    for kind,expect in drill.items():
        actual = holes(d/f'lisn_main-{kind}.drl')
        assert actual==expect,(actual-expect,expect-actual)
    assert sorted(k[:2] for k in drill['PTH'] if k[2]==2.24)==[(x,y) for x in (86.15,91.23) for y in (39,93)]
    assert sorted(k[:2] for k in drill['NPTH'] if k[2]==1.6)==[(x,y) for x in (86.15,91.23) for y in (46.62,100.62)]
    profile(d/'lisn_main-Edge_Cuts.gm1')
    front = stencil(d/'lisn_main-F_Paste.gtp')
    assert not stencil(d/'lisn_main-B_Paste.gbp')
    assert front==paste,(front-paste,paste-front)
    assert {k[0] for k in paste}==placed and sum(paste.values())==171
    for r in rows:
        k = r['Ref']
        assert r['Side']=='top' and (float(r['PosX']),-float(r['PosY']))==at(fps[k])
        assert (float(r['Rot'])-angle(fps[k]))%360==0
        assert r['Val']==bom[k]['Value'] and r['Package']==bom[k]['Footprint'].split(':')[-1],k
    wound = {f'L{i}' for i in range(7,11)}
    mech = {f'H{i}' for i in range(1,15)}|{'NT1'}
    assert {r for r in bom if bom[r]['KiCad_DNP']=='yes'}==wound|set(NEW)
    manual = {'J1','J2','J3','J4','J5','J20','F1'}|{f'JP{i}' for i in [1,2,3,4,5,6,*range(10,18)]}
    note = {'F1':'0477005.MXP 1개와 01110501Z 클립 2개',
            'J5':'기판 가장자리 수동 납땜. 기판 두께와 접지 다리 확인',
            'JP3':'2핀 헤더 2개','JP4':'3핀 헤더의 중앙 핀 제거 후 실장'}
    for k in ('J1','J3'):
        note[k]='빨강·검정 한 쌍. 각 잭의 뒷단과 같은 극성의 전기 패드를 절연선으로 별도 연결'
    for k in ('JP1','JP2'):
        note[k]='H3185-05 2개를 도금 홀에 납땜. D3086-98 1개는 분리식. 비도금 홀은 보관 전용'
    for k in ('C10','C11'):
        note[k]='한 쌍의 실측 차이 1% 이내 권장. 별도 손실장할 때는 두 좌표와 스텐실도 조정'
    groups = [('표면실장',placed),('별도 조립',manual),('검사 후 장착 필수',wound),
              ('처음에는 비움',set(NEW)),('기판 형상',mech)]
    assert set.union(*(g for _,g in groups))==set(fps) and sum(len(g) for _,g in groups)==len(bom)
    save('assembly_groups.csv',[dict(group=label,ref=k,part=bom[k]['MPN_if_specified'] or bom[k]['Value'],
         note=note.get(k,bom[k]['Assembly_note'])) for label,g in groups for k in sorted(g,key=lambda k:(k.rstrip('0123456789'),int(re.search(r'\d+',k)[0])))])
    report = {'revision':'M2.2a','board_mm':[206,188],'double_D_cutouts':4,
             'holes_including_vias':{name:dict(sorted(Counter(k[2] for k in count.elements()).items())) for name,count in drill.items()},
             'projected_power_nets_at_0.60mm_inset':power_routes(pcb,fps),
             'F_Paste':sum(paste.values()),'B_Paste':0,'groups':{label:len(g) for label,g in groups},
             'scope':'CAD vs exported nominal dimensions, references, positions, rotations and paste centers. No tolerance, fit, solder quality or power approval.'}
    (OUT/'fabrication.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(report)
if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        audit(Path(tmp))
