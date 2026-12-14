"""Conductive divider concept only. CadQuery, coordinates KiCad X,-Y, board top Z=0.
Not a printable insulating cover or a validated clearance specification.
"""
from screen import *
from verify import OLD as M2
import os,shutil

def run(d):
    sys.path.insert(0,str(M2/'Scripts'))
    shutil.copytree(PCB,d/'KiCad')
    os.chdir(d)
    from mechanical import cq,rect,cyl,box,check,buildboard,setup
    step=PCB/'Optional_divider.step'
    wall=rect(55.25,118.5,55.75,182.5,1,48)
    caps={}
    for y in (123,178):
        foot=(cq.Workplane('XZ',origin=(0,-y+4,0)).moveTo(47.9,0).lineTo(54.75,0)
               .radiusArc((55.75,1),-1).lineTo(55.25,1)
               .radiusArc((54.75,.5),.5).lineTo(47.9,.5).close().extrude(8).val())
        wall=wall.fuse(foot).cut(cyl(51.5,y,3.4,-1,1)).clean()
        caps['head'+str(y)]=cyl(51.5,y,6.0,.51,3.7)
    assert wall.isValid() and len(wall.Solids())==1
    cq.exporters.export(wall,str(d/'test.step'))
    sheet=cq.importers.importStep(str(d/'test.step')).val()
    assert sheet.isValid() and len(sheet.Solids())==1
    assert abs(sheet.Volume()-wall.Volume())<1e-4
    B,blocks,fs=buildboard(1)
    blocks['C6']=box(21,72,6.9,5,.01,5.1)
    blocks['J2']=box(44.54,146,10.3,9.2,.01,14)
    blocks['J2']=blocks['J2'].fuse(box(44.54,160,10.3,20,3,9))
    blocks['C12']=box(114,106,1.8,4.1,.01,2)
    A={p.stem:cq.importers.importStep(str(p)).val() for p in (M2/'Mechanical/STEP').glob('01_*.step')}
    rows=[]
    for u,m in it.product((5,50),['+','-','CM','DM']):
        fixed,moving,acc=setup(1,(u,m),A)
        added=dict(divider=sheet,**caps)
        err=set()
        for g,h in [(added,blocks),(added,fixed),(added,moving),(added,acc),(added,added),
                    (fixed,blocks),(moving,blocks),(moving,acc),(moving,moving),
                    (fixed,moving),(fixed,acc),(acc,acc),
                    (acc,{k:v for k,v in blocks.items() if not k.startswith('JP')})]:
            check(g,h,err)
        check({k:blocks[k] for k in ['J2','C6','C12','C13','C14','C15','R39','R40']},blocks,err)
        assert not err,err
        rows.append(dict(uH=u,mode=m,intersections=len(err),guard_gap_mm=round(sheet.distance(A['01_RF_guard']),3),
                         J2_gap_mm=round(sheet.distance(blocks['J2']),3),volume_mm3=round(sheet.Volume(),3)))
    save('clearance.csv',rows)
    if '--export' in sys.argv:
        step.write_text('\n'.join(x.rstrip() for x in (d/'test.step').read_text().splitlines())+'\n')
    else:
        actual=cq.importers.importStep(str(step)).val()
        assert abs(actual.Volume()-sheet.intersect(actual).Volume())<1e-4
        assert abs(sheet.Volume()-actual.Volume())<1e-4
    print(rows[0])

if __name__=='__main__':
    here=Path.cwd()
    with TemporaryDirectory() as td:
        try: run(Path(td))
        finally: os.chdir(here)
