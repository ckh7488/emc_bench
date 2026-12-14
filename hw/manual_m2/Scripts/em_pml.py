# Independent boundary-condition sensitivity case for the same segment.
from pathlib import Path
import subprocess,xml.etree.ElementTree as E,sys,json
p=Path('em_ok')/sys.argv[1]
d=Path('em_pml')/p.name;d.mkdir(exist_ok=True,parents=True)
doc=E.parse(p/'model.xml')
for k in doc.find('./FDTD/BoundaryCond').attrib:doc.find('./FDTD/BoundaryCond').set(k,'PML_6')
Z=doc.find('.//ZLines');Z.text='-43,-36,-29,-22,-16,-12,'+Z.text+',27,34,41,48,55,62'
doc.find('./FDTD').set('NumberOfTimesteps','6000')
doc.write(d/'model.xml',encoding='utf-8',xml_declaration=True)
old=json.loads((p/'case.json').read_text())
old.update(steps=6000,boundary='PML_6',cells=int(len(Z.text.split(','))*len(doc.find('.//XLines').text.split(','))*len(doc.find('.//YLines').text.split(','))))
(d/'case.json').write_text(json.dumps(old,indent=1))
with (d/'solver.log').open('w')as o:
 subprocess.run(['openEMS','model.xml','--numThreads='+('3' if p.name=='I2_250' else '2')],stdout=o,stderr=subprocess.STDOUT,cwd=d,check=True)
