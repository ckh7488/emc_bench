"""M6 netlist and population on M5 copper. Only the metal pattern changes here."""
import extract as es
import importlib.util
spec=importlib.util.spec_from_file_location('m6_trace','trace.py')
metal=importlib.util.module_from_spec(spec)
spec.loader.exec_module(metal)
from suite import *
def main():
 board=Path('../../hw/isn/isn_t8_m5/isn_t8.kicad_pcb')
 metal.main(str(board),OUT/'m5_ex.json')
 older=list(csv.DictReader(open('../isn_m5/results/field.csv')))
 items=[]
 for r in older:
  dest=OUT/('m5_'+r['grid']+'.json')
  es.run(board,dest,int(r['N']),float(r['period']),float(r['shift']))
  d=json.loads(dest.read_text())
  assert d['raster_sha256']==r['raster_sha256']
  mat=np.array(d['matrix_pF'])
  def cap(prefix):
   return -sum(mat[i,0] for i,name in enumerate(d['net']) if name.startswith(prefix))
  items.append(dict(grid=r['grid'],pitch_mm=d['pitch'],m5_mid_pF=cap('/MID_'),m5_wire_pF=cap('/P'),m5_raster_sha256=d['raster_sha256']))
 save('midpoint.csv',items)
 save('old_copper.csv',[sweep(k,'old_copper',copper_prefix='m5_',step=50)[0]for k in keys])
if __name__=='__main__':main()
