"""Same geometry/ports and PML boundary as dm_em, zero-integral broadband derivative pulse."""
from pathlib import Path
import sys,subprocess,json,xml.etree.ElementTree as E,time
def run(name,steps=20000):
 s=Path('EM')/name; d=Path('Pulse')/name; d.mkdir(exist_ok=True,parents=True)
 doc=E.parse(s/'model.xml');fd=doc.find('./FDTD');fd.set('NumberOfTimesteps',str(steps));fd.set('f_max','5e9')
 x=fd.find('Excitation');x.attrib.clear()
 expr='(t*1e9-0.8)/0.125'
 x.attrib.update(Type='10',f0='5e9',Function=f'-1.64872127*({expr})*exp(-0.5*({expr})^2)')
 doc.write(d/'model.xml',encoding='utf-8',xml_declaration=True)
 data=json.loads((s/'case.json').read_text());data.update(steps=steps,excitation='DoG sigma 125 ps, 800 ps centre')
 (d/'case.json').write_text(json.dumps(data,indent=2))
 if '--xml' in sys.argv:return
 with open(d/'solver.log','w')as file:
  r=subprocess.Popen(['openEMS','model.xml','--numThreads=2'],cwd=d,stdout=file,stderr=subprocess.STDOUT)
  while r.poll() is None:
   time.sleep(2)
   if 'Unused primitive' in (d/'solver.log').read_text() or (d/'stop').exists():r.terminate();r.wait();raise RuntimeError(str(d))
  assert r.returncode==0
if __name__=='__main__':run(sys.argv[1])
