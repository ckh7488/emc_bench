"""KiCad 10, netlist, hand-work, selection and copper checks for LISN M2.1."""
import csv
import json
import shutil
import sys
import subprocess
import xml.etree.ElementTree as ET
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from shapely import union_all
from shapely.geometry import box, MultiPoint
from shapely.affinity import translate, rotate
from verify import ROOT,OLD,PCB,OUT,call,save,BOMS
sys.path[:0]=[str(ROOT/'tools'),str(OLD/'Scripts')]
from compare_board_copper import compare
from sx import read,parts,get,val,uq,ref,prop,at,xyz

def access(footprints,changed):
    # Two-dimensional approach from the toe of each pad. Conservative rectangular
    # envelopes of neighbouring front courtyards, no assumption about tool angle.
    def angle(fp):
        return float((get(fp,'at')+[0])[3])
    def world(fp,shape):
        return translate(rotate(shape,-angle(fp),origin=(0,0)),*at(fp))
    def courtyard(fp):
        vertices=[]
        for shape in fp:
            if not isinstance(shape,list) or val(shape,'layer')!='F.CrtYd':
                continue
            if shape[0] in ('fp_line','fp_rect'):
                vertices.extend([xyz(shape,'start'),xyz(shape,'end')])
            else:
                assert shape[0]=='fp_poly'
                vertices.extend(tuple(map(float,pt[1:3])) for pt in parts(get(shape,'pts'),'xy'))
        assert vertices
        return world(fp,MultiPoint(vertices).envelope)
    envelopes={r:courtyard(fp) for r,fp in footprints.items()}
    rows=[]
    for refdes in changed:
        fp=footprints[refdes]
        for pad in parts(fp,'pad'):
            x,y=at(pad)
            assert y==0 and x!=0
            tip=x+(.5 if x>0 else -.5)*xyz(pad,'size')[0]
            def clearance(start,stop):
                x,y=start
                u,v=stop
                dx,dy=(.75,0) if x==u else (0,.75)
                strip=world(fp,box(min(x,u)-dx,min(y,v)-dy,max(x,u)+dx,max(y,v)+dy))
                origin=world(fp,box(x-dx-.00001,y-dy-.00001,x+dx+.00001,y+dy+.00001))
                gap,nearest=min([(15,'')]+[(origin.distance(geom),k)
                    for k,geom in envelopes.items() if k!=refdes and geom.intersects(strip)])
                return round(gap,3),nearest
            gap,obstacle=clearance((tip,0),(tip+(15 if x>0 else -15),0))
            y=xyz(pad,'size')[1]/2
            row=dict(ref=refdes,pad=uq(pad[1]),strip_width_mm=1.5,
                     end_mm=gap,end_next=obstacle)
            for side,sign in [('side_A',-1),('side_B',1)]:
                gap,obstacle=clearance((x,y*sign),(x,(y+15)*sign))
                row[side+'_mm']=gap
                row[side+'_next']=obstacle
            rows.append(row)
    assert len(rows)==24
    save('access.csv',rows)


def topology(doc):
    return {v.get('ref')+'.'+v.get('pin'):n.get('name') for n in doc.findall('nets/net') for v in n.findall('node')}

def verify_board(d):
    board='lisn_main.kicad_pcb'
    sch='lisn_main.kicad_sch'
    proj=d/'KiCad/lisn01'
    shutil.copytree(PCB,proj)
    checks=d/'Checks'
    checks.mkdir()
    call(['kicad-cli','pcb','drc','--schematic-parity','--refill-zones','--all-track-errors',
          '--format','json','--exit-code-violations','-o','drc.json',board],proj)
    call(['kicad-cli','sch','erc','--format','json','--exit-code-violations','-o','erc.json',sch],proj)
    call(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(checks/'net1.xml'),sch],proj)
    drc=json.loads((proj/'drc.json').read_text())
    erc=json.loads((proj/'erc.json').read_text())
    assert not (drc['violations'] or drc['unconnected_items'] or drc['schematic_parity'])
    assert not any(p['violations'] for p in erc['sheets'])
    assert (OLD/'KiCad/lisn01/lisn_main.kicad_dru').read_bytes()==(PCB/'lisn_main.kicad_dru').read_bytes()
    assert (OLD/'KiCad/lisn01/lisn_main.kicad_pro').read_bytes()==(PCB/'lisn_main.kicad_pro').read_bytes()
    net=ET.parse(checks/'net1.xml')
    assert topology(net)==topology(ET.parse(OLD/'Checks/net1.xml'))
    new=read(PCB/board)
    old=read(OLD/'KiCad/lisn01'/board)
    footprints={ref(t):t for t in parts(new,'footprint')}
    prev={ref(t):t for t in parts(old,'footprint')}
    bom={r['Ref']:r for r in csv.DictReader((PCB/'BOM.csv').open(encoding='utf-8-sig'))}
    assert set(footprints)==set(prev)==set(bom)=={t.get('ref') for t in net.findall('components/comp')}
    changed=[]
    for r,fp in sorted(footprints.items()):
        rec=bom[r]
        comp=net.find('components/comp[@ref="'+r+'"]')
        assert get(prev[r],'at')==get(fp,'at')
        assert rec['Value']==comp.findtext('value')==uq(prop(fp,'Value')[2]),r
        assert rec['Footprint']==comp.findtext('footprint')==uq(fp[1]),r
        assert rec['MPN_if_specified']==comp.findtext('fields/field[@name="MPN"]','')==(uq(prop(fp,'MPN')[2]) if prop(fp,'MPN') else ''),r
        assert (rec['KiCad_DNP']=='yes')==('dnp' in get(fp,'attr',[])),r
        old_mpn=uq(prop(prev[r],'MPN')[2]) if prop(prev[r],'MPN') else ''
        if rec['MPN_if_specified']!=old_mpn:
            assert not ('dnp' in get(fp,'attr',[]))
            assert len(parts(fp,'pad'))==2 and val(fp,'layer')=='F.Cu'
            if r.startswith('C'):
                assert rec['MPN_if_specified']=='C5750X7R2A475K230KA'
                assert [at(p) for p in parts(fp,'pad')]==[(-2.8,0),(2.8,0)]
                assert all(xyz(p,'size')==(1.3,4.8) for p in parts(fp,'pad'))
            else:
                assert '1206_' in rec['Footprint']
                assert rec['Value']==str(BOMS['M2.1']['rt' if r in ('R35','R37') else 'rd'])+'R'
            changed.append(r)
    assert set(changed)==set('C2 C3 C4 C5 R13 R14 R15 R16 R17 R18 R35 R37'.split())
    access(footprints,changed)
    # Reuse the M2 selection-check program, using this netlist and its untouched ISN fixture.
    for file in ('base_signal_segments.txt','net2.xml'):
        shutil.copy(OLD/'Checks'/file,checks/file)
    shutil.copytree(OLD/'KiCad/ethernet02',d/'KiCad/ethernet02')
    res=subprocess.check_output([sys.executable,str(OLD/'Scripts/validation.py')],cwd=d,text=True)
    assert res.count('LISN ')==8 and 'NETLIST CHECKS PASS 1' in res
    local=union_all([box(at(footprints[r])[0]-4,at(footprints[r])[1]-5,
                         at(footprints[r])[0]+4,at(footprints[r])[1]+5) for r in ('C2','C3','C4','C5')])
    delta=compare(OLD/'KiCad/lisn01'/board,PCB/board,local)
    diff=[x for x in delta if x['whole_delta_mm2']>1e-6]
    assert all(x['outside_delta_mm2']<1e-6 for x in delta),[x for x in delta if x['outside_delta_mm2']>=1e-6]
    save('copper_diff.csv',diff)
    status=dict(kicad=drc['kicad_version'],ERC=0,DRC=0,unconnected=0,parity=0,
         rules_unchanged=True,footprints=len(footprints),nets_unchanged=True,changed=changed,
         switch_valid=8,switch_mismatch=8,tracks=len(parts(new,'segment')),vias=len(parts(new,'via')),
         sha256={n:sha256((PCB/n).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for n in [board,sch,'BOM.csv']})
    (OUT/'checks.json').write_text(json.dumps(status,indent=2)+'\n')
    print(status)

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp:
        verify_board(Path(tmp))
