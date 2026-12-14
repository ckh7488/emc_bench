"""Freeze all fixture decks using the KiCad netlist and extracted geometry."""
from board_ac import make, OUT
from calculate import *
from shutil import copyfile
def prepare(path):
 f0,s0,sha=load_file(path)
 assert sha==EXPECTED,'Input file hash does not match the evaluated fixture'
 Path('net').mkdir(exist_ok=True)
 for key in modes:
  for label,tag,x in [('cm','nominal_',0),('dm','nom_p1_',1)]:
   make(tag+key,mode=int(key[1]),src=key[0],dm=x,step=50,tight=True)
   copyfile(OUT/(tag+key+'.cir'),Path('net')/(label+'_'+key+'.cir'))
 m=json.loads(Path('results/geometry.json').read_text())
 m.update(input_s4p_sha256=sha,part='744272222',port_to_pin=[1,4,2,3],reference_ohm=50,points=len(f0),first_Hz=f0[0],last_Hz=f0[-1])
 for name in ('geo','med','fin'):
  d=json.loads((OUT/(name+'.json')).read_text())
  m[name]=dict(raster=d['raster_sha256'],pitch_mm=d['pitch'],residual=d['residual'])
  assert m['board']==d['sha256']
 Path('out/sources.json').write_text(json.dumps(m,indent=1)+'\n')
if __name__=='__main__':prepare(sys.argv[1])
