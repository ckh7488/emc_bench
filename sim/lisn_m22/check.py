"""Verify schematic, copper, BOM and handwork access. Run from a complete git checkout."""
from screen import *
import check_board as previous
from check_board import (shutil,ET,sha256,read,parts,ref,at,uq,get,val,prop,topology,xyz)
from verify import OLD as M2,PCB as M21

NEW={'C6':'FIL_POS','C12':'EUT_POS','C13':'EUT_NEG','C14':'RF_LINE_P',
     'C15':'RF_LINE_N','R39':'RF_LINE_P','R40':'RF_LINE_N'}
def verify(d):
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
    for ext in ('dru','pro'):
        file='lisn_main.kicad_'+ext
        assert (M21/file).read_bytes()==(PCB/file).read_bytes()
    net=ET.parse(checks/'net1.xml')
    gold=topology(ET.parse(M2/'Checks/net1.xml'))
    for k,n in NEW.items():
        gold[k+'.1']='/'+n
        gold[k+'.2']='/GND'
    assert gold['U1.5']=='unconnected-(U1-~{SHDN}-Pad5)'
    assert gold['U1.4']==gold['U1.2']=='/FUSED'
    gold['U1.5']=gold['U1.4']
    gold.update({'H13.1':'/GND','H14.1':'/GND'})
    assert topology(net)==gold
    new=read(PCB/board)
    old=read(M21/board)
    fs={ref(t):t for t in parts(new,'footprint')}
    prev={ref(t):t for t in parts(old,'footprint')}
    bom={r['Ref']:r for r in csv.DictReader((PCB/'BOM.csv').open(encoding='utf-8-sig'))}
    assert all('1%' in bom[r]['Assembly_note'] for r in ['C10','C11'])
    assert set(fs)==set(prev)|set(NEW)|{'H13','H14'}==set(bom)=={t.get('ref') for t in net.findall('components/comp')}
    for r,fp in sorted(fs.items()):
        rec=bom[r]
        comp=net.find('components/comp[@ref="'+r+'"]')
        if r in ('J1','J2'):
            x,y=at(prev[r])
            assert at(fp)==(x-5,y)
        elif r in prev:
            assert get(prev[r],'at')==get(fp,'at')
        if r in NEW:
            assert 'dnp' in get(fp,'attr',[]) and val(fp,'layer')=='F.Cu'
            assert len(parts(fp,'pad'))==2
            assert ('2220' if r=='C6' else '1206') in uq(fp[1])
            assert not any('Paste' in str(get(p,'layers')) for p in parts(fp,'pad'))
        assert rec['Value']==comp.findtext('value')==uq(prop(fp,'Value')[2]),r
        assert rec['Footprint']==comp.findtext('footprint')==uq(fp[1]),r
        assert rec['MPN_if_specified']==comp.findtext('fields/field[@name="MPN"]','')==(uq(prop(fp,'MPN')[2]) if prop(fp,'MPN') else ''),r
        assert (rec['KiCad_DNP']=='yes')==('dnp' in get(fp,'attr',[])),r
    access=[]
    previous.save=lambda file,rows:access.extend(rows)
    previous.access(fs,list(NEW)+['C2','C3','R14','R17','R35'])
    extra=['C10','C11','R13','R15','R16','R18','R36','R37','R38','C4','C5','C2']
    previous.access(fs,extra)
    access=access[:-2]
    save('access.csv',access)
    for file in ('base_signal_segments.txt','net2.xml'):
        shutil.copy(M2/'Checks'/file,checks/file)
    shutil.copytree(M2/'KiCad/ethernet02',d/'KiCad/ethernet02')
    res=subprocess.check_output([sys.executable,str(M2/'Scripts/validation.py')],cwd=d,text=True)
    assert res.count('LISN ')==8 and 'NETLIST CHECKS PASS 1' in res
    status=dict(kicad=drc['kicad_version'],ERC=0,DRC=0,unconnected=0,parity=0,rules_unchanged=True,
         footprints=len(fs),existing_pin_changes={'U1.5':'/FUSED'},trim=list(NEW),moved=['J1','J2'],
         switch_valid=8,switch_mismatch=8,tracks=len(parts(new,'segment')),vias=len(parts(new,'via')),
         sha256={n:sha256((PCB/n).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for n in [board,sch,'BOM.csv']})
    (OUT/'checks.json').write_text(json.dumps(status,indent=2)+'\n')
    print(status)

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp:
        verify(Path(tmp))
