"""Check purchase rows against the PCB and the previous RFQ. Geometry in mm.
Usage: python -B check_assembly.py [--silk combined-front-back.svg]
The optional KiCad SVG must use board coordinates and no drill sheet.
"""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
CAD = HERE / "LISN_M22a"

def parse(path):
    stack = [[]]
    for token in re.findall(r'"(?:\\.|[^"\\])*"|[^\s()"]+|[()]', path.read_text(encoding="utf-8")):
        if token == '(':
            stack.append([])
        elif token == ')':
            item = stack.pop()
            stack[-1].append(item)
        else:
            stack[-1].append(token.strip('"'))
    assert len(stack) == 1 and len(stack[0]) == 1
    return stack[0][0]

def items(obj, tag):
    return [x for x in obj[1:] if isinstance(x, list) and x[0] == tag]

def first(obj, tag, default=None):
    return next(iter(items(obj, tag)), default)

def records(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def check_silk(path):
    root = ElementTree.parse(path).getroot()
    # KiCad 10 paths in this SVG are straight line segments. The hidden text field
    # is ignored since KiCad provides the actual lettering as stroke paths.
    assert root.get("viewBox").startswith("0.0000 0.0000 205.")
    paths = root.findall(".//{*}path")
    assert paths
    boxes = []
    for tag in paths:
        geom = tag.get('d')
        assert set(re.findall(r'[A-Za-z]', geom)) <= {'M','L','Z'}
        points = re.findall(r'([+-]?\d+\.\d+)[,\s]+([+-]?\d+\.\d+)', geom)
        xx, yy = zip(*[(float(x), float(y)) for x,y in points])
        boxes.append((min(xx),max(xx),max(yy)))
    for tag in root.findall(".//{*}circle"):
        x,y,r = (float(tag.get(q)) for q in ('cx','cy','r'))
        boxes.append((x-r,x+r,y+r))
    # Expanded 11 x 5.2 mm region about the connector. Larger than both tabs.
    hits = [b for b in boxes if b[0] <= 137.5 and b[1] >= 126.5 and b[2] > 182.8]
    assert not hits, hits
    print("J5 silkscreen",len(paths),"paths, no tab overlaps")

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--silk', type=Path)
    args = p.parse_args()
    source = CAD / 'lisn_main.kicad_pcb'
    board = parse(source)
    meta = json.loads((HERE/'input.json').read_text())['provenance']['sha256']
    assert hashlib.sha256(source.read_bytes()).hexdigest() == meta['hw/lisn/lisn_m22/lisn_main.kicad_pcb']
    parts = items(board,'footprint')
    fp = {first(t,'property')[2]:t for t in parts}
    bom = {x['Ref']:x for x in records(CAD / 'BOM.csv')}
    assembly = records(CAD / 'assembly.csv')
    build = {x['ref']:x for x in assembly}
    assert list(assembly[0]) == ['ref','mpn','method','note']
    assert len(fp) == len(parts) == len(assembly) == len(build) == 118
    assert fp.keys() == bom.keys() == build.keys()
    for ref, part in fp.items():
        assert part[1] == bom[ref]['Footprint']
        assert ("dnp" in first(part,'attr',[])) == (bom[ref]['KiCad_DNP']=='yes')
    smt = {x['ref']:x['mpn'] for x in assembly if x['method']=='SMT'}
    assert smt == {ref:bom[ref]['MPN_if_specified'] for ref in smt}
    src = records(HERE/'smt_sources.csv')
    assert all(len(x['refs'].split()) == int(x['qty']) for x in src)
    assert smt == {ref:x['mpn'] for x in src for ref in x['refs'].split()}
    quote = HERE.parent/'quote/01_05_smt.csv'
    if quote.exists():
        q = [x for x in records(quote) if x['Board']=='01']
        assert len(q)==len(smt) and all(int(x['Qty'])==1 for x in q)
        assert smt=={x['Reference']:x['MPN'] for x in q}
    paste = Counter()
    for ref,obj in fp.items():
        for pad in items(obj,'pad'):
            assert 'B.Paste' not in first(pad,'layers')
            if 'F.Paste' in first(pad,'layers'):
                paste[ref]+=1
    assert set(paste)==set(smt) and sum(paste.values())==171
    counts = Counter(x['method'] for x in assembly)
    assert counts == {'SMT':71,'HAND':25,'DNP':7,'MECH':15}
    print("assembly",dict(counts),"SMT part numbers",len(src),"paste apertures",sum(paste.values()))
    manual = records(HERE/'hand_parts.csv')
    for ref, a in build.items():
        if a['method']=='HAND':
            assert any(ref in p['refs'].split() and a['mpn']==p['mpn'] for p in manual)
    def hole_positions(ref):
        obj=fp[ref]
        x,y=map(float,first(obj,'at')[1:3])
        assert len(first(obj,'at'))==3
        return sorted((p[2],round(x+float(first(p,'at')[1]),3),round(y+float(first(p,'at')[2]),3),
                       float(first(p,'drill')[1]))for p in items(obj,'pad'))
    for ref,y in [('JP1',39),('JP2',93)]:
        expected=[('thru_hole',x,y,2.24)for x in (86.15,91.23)]
        expected+=[('np_thru_hole',x,y+7.62,1.6)for x in (86.15,91.23)]
        assert hole_positions(ref)==sorted(expected),hole_positions(ref)
    assert all(len(hole_positions(f'H{i}'))==1 and hole_positions(f'H{i}')[0][-1]==2.7 for i in range(5,13))
    assert first(fp['J5'],'at')[1:]==['132','188']
    # Distance from the PCB edge to the nearest via copper in the full tab region.
    edge = []
    for via in items(board,'via'):
        x,y=map(float,first(via,'at')[1:3])
        radius=float(first(via,'size')[1])/2
        if abs(x-132)-radius<5.1:
            edge.append(188-y-radius)
    assert min(edge)>5.004
    print('J5 closest via edge (mm)',round(min(edge),3))
    for ref in ('T1','T2'):
        p6=next(q for q in items(fp[ref],'pad') if q[1]=='6')
        assert first(p6,'at')[1:3]==['-2.54','6.03']
        assert len(first(fp[ref],'at'))==3
    if args.silk:
        check_silk(args.silk)
    print('Assembly checks complete')

if __name__=='__main__':
    main()
