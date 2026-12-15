"""Render R5 boards with KiCad 10. Temporary models never enter production CAD."""
import argparse
import csv
import hashlib
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import sexpdata as sx
import numpy as np
from PIL import Image
from map_models import model

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / 'hw/bench_r5'
DEST = ROOT / 'doc/assets'
KICAD = Path(os.environ.get('KICAD_ROOT','C:/Program Files/KiCad/10.0'))
LIB = KICAD / 'share/kicad/3dmodels'
KEYS = dict(zip(['01_LISN','02_ISN2','02_ISN4','05_RX','07_PAD','08_OSL','09_COIL'],
                ['lisn','isn2','isn4','limiter','lpad','osl','coil']))

def rows(p):
    with p.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def children(node, tag):
    return [v for v in node if isinstance(v, list) and str(v[0]) == tag]

def first(node, tag, default=None):
    found = children(node, tag)
    return found[0][1:] if found else default

def fit(f, key, ref, part, tmp):
    original=children(f,'model')
    if original and all(Path(m[1].replace('$'+'{KICAD10_3DMODEL_DIR}',LIB.as_posix())).is_file() for m in original):
        return 'cad'
    for v in original: f.remove(v)
    for attr in children(f,'attr'):
        if sx.Symbol('dnp') in attr: attr.remove(sx.Symbol('dnp'))
    def add(name,x=0,y=0,angle=0):
        if '/' in name:
            file=LIB/(name.replace('/','.3dshapes/')+'.step')
        else:
            file=tmp/(name+'.wrl')
            if not file.exists(): model(name).save(file)
        if not file.is_file(): raise FileNotFoundError(file)
        f.append(sx.loads(f'(model "{file.as_posix()}" (offset (xyz {x} {-y} 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 {angle})))'))
    fp=part['Footprint']
    if part['MPN']=='142-0701-851':
        add('sma',angle={'lisn':-90,'isn2':180,'isn4':180}.get(key,0))
    elif '1581' in fp: add('banana')
    elif fp=='1729128': add('TerminalBlock_Phoenix/TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal')
    elif fp.startswith('8P8C'): add('rj',angle=0 if ref=='J1' else 180)
    elif fp.startswith('RJ45_'): add('Connector_RJ/RJ45_Amphenol_RJHSE538X')
    elif fp=='PH2': add('Connector_JST/JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical')
    elif fp=='H1206':
        add('Resistor_SMD/R_1206_3216Metric' if ref.startswith('R') else 'Capacitor_SMD/C_1206_3216Metric')
    elif fp=='LED': add('LED_SMD/LED_1206_3216Metric')
    elif fp=='SMA_D': add('Diode_SMD/D_SMA')
    elif fp=='L1206': add('Inductor_SMD/L_1206_3216Metric')
    elif fp=='YFF31AH': add('Capacitor_SMD/C_1206_3216Metric')
    elif ref.startswith('JP'):
        for pad in children(f,'pad'):
            if not pad[1]: continue
            add('socket' if fp.startswith('D3086') else 'Connector_PinHeader_2.54mm/PinHeader_1x01_P2.54mm_Vertical',*first(pad,'at')[:2])
    elif ref.startswith('T') and key.startswith('isn'):
        add(('coresense' if ref=='T1' else 'core')+key[-1])
    else:
        add({'01110501Z_5x20_Pair':'fuse','SER2918H-153KL':'ser','2.5uH_AirCoil_DNP':'coil',
             'TT1-6-KK81+':'transformer','DYF0002A_L2':'tvs','WE_SL5':'sl5','NKK_3PDT':'toggle'}[fp])
    return 'reference'

def render(path,key,dim,tmp,quick):
    for side,rot in [('top','0,0,0'),('angle','-38,0,24')]:
        png=tmp/f'{key}-{side}.png'
        size=820 if quick else (2280 if side=='top' else 1800)
        zoom={'limiter':.60,'lpad':.85,'osl':.74,'coil':.73}.get(key,.87)
        if side=='angle': zoom=min(zoom,.66 if key=='lisn' else .76, .56 if key=='limiter' else .76)
        cmd=[str(KICAD/'bin/kicad-cli.exe'),'pcb','render','--width',str(size),'--height',str(size),
             '--rotate',rot,'--quality','basic' if quick else 'high','--background','transparent',
             '--zoom',str(zoom),'-o',str(png),str(path)]
        log=subprocess.run(cmd,capture_output=True,check=True)
        im=Image.open(png).convert('RGBA')
        bbox=im.getbbox()
        size=im.width
        print(key,side,size,bbox,dim,log.stderr.decode(errors='replace')[-180:],flush=True)
        if quick:
            preview=ROOT/'temp/map-restore'
            preview.mkdir(parents=True,exist_ok=True)
            im.save(preview/f'{key}-{side}.png')
            continue
        if min(bbox[0],bbox[1],size-bbox[2],size-bbox[3])<1: raise ValueError('clipped '+key)
        im.save(DEST/f'r5-{key}-{side}.webp',quality=94,method=5)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--quick',action='store_true')
    parser.add_argument('--index',action='store_true',help='rebuild the image index from completed renders')
    parser.add_argument('--only',nargs='+')
    args=parser.parse_args()
    data={}
    cad_by_hash={r['PCB_SHA256']:r for r in rows(BENCH/'CAD_checks.csv')}
    for scope in rows(BENCH/'quote/scope.csv'):
        key,cad=KEYS[scope['code']],cad_by_hash[scope['PCB_SHA256']]
        if args.only and key not in args.only: continue
        pcb=BENCH/cad['PCB']
        assert hashlib.sha256(pcb.read_bytes()).hexdigest()==scope['PCB_SHA256']
        board=sx.loads(pcb.read_text(encoding='utf8'))
        assembly={r['Ref']:r for r in rows(BENCH/'quote'/scope['code']/'assembly.csv') if r['Method'] in ('HAND','SMT')}
        parts=[]
        with TemporaryDirectory() as folder:
            tmp=Path(folder)
            for f in children(board,'footprint'):
                ref=next(p[2] for p in children(f,'property') if p[1]=='Reference')
                a=assembly.get(ref)
                if not a:
                    for m in children(f,'model'): f.remove(m)
                    continue
                pos=first(f,'at')
                x,y=float(pos[0])-float(scope['xmin_mm']),float(pos[1])-float(scope['ymin_down_mm'])
                origin=fit(f,key,ref,a,tmp)
                parts.append(dict(ref=ref,value=a['Value'],mpn=a['MPN'],method=a['Method'],x=x,y=y,origin=origin))
            assert len(parts)==len(assembly)
            if not args.check and not args.index:
                path=tmp/pcb.name
                path.write_text(sx.dumps(board),encoding='utf8')
                render(path,key,(float(scope['W_mm']),float(scope['H_mm'])),tmp,args.quick)
        if args.quick: continue
        files={s:hashlib.sha256((DEST/f'r5-{key}-{s}.webp').read_bytes()).hexdigest() for s in ('top','angle')}
        # Ignore shadows and overhanging connectors when registering edge cuts to pixels.
        with Image.open(DEST/f'r5-{key}-top.webp') as top:
            alpha=np.asarray(top.getchannel('A'))
            def span(v):
                hits=(v>140).sum(axis=0)
                edges=np.where(hits>.6*hits.max())[0]
                return int(edges[-1]-edges[0]+1)
            w,h=float(scope['W_mm']),float(scope['H_mm'])
            px,py=span(alpha),span(alpha.T)
            assert abs((px/py)/(w/h)-1)<.005, (key,px,py)
            plane=round(top.width*max(w,h)/max(px,py),4)
        data[key]=dict(parts=parts,cad=scope['PCB_SHA256'],images=files,plane=plane)
    if args.quick or args.only: return
    out=DEST/'r5-assembly.js'
    content='const ASSEMBLY='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n'
    if args.check:
        assert out.read_text(encoding='utf8')==content, 'Regenerate r5-assembly.js'
    else: out.write_text(content,encoding='utf8')
    print({k:len(v['parts']) for k,v in data.items()})

if __name__=='__main__': main()
