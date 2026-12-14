"""Use the project pad/branch extractor with an adjacent 4L reference and full-stack vias."""
from common import *
from shapely.geometry import Polygon
from shapely.ops import unary_union
sys.path.insert(0,'../../tools')
import pcb_parasitics as base
def main(src,output='work/ex.json'):
 p=read(src)
 ref={}
 for layer,near in [('F.Cu','In1.Cu'),('B.Cu','In2.Cu')]:
  ref[layer]=unary_union([Polygon([tuple(map(float,t[1:])) for t in parts(get(f,'pts'),'xy')]).buffer(0)
    for z in parts(p,'zone') if val(z,'net')=='/GND' for f in parts(z,'filled_polygon') if val(f,'layer')==near])
  assert ref[layer].area>5000
  print(layer,near,ref[layer].area)
 def segment(line,layer,width,gnd_opp,h_sub,eps_r,t_cu,plate_mm):
  length=line.length
  if length<=1e-9:return 0.,0.,0.,0.
  over=min(length,line.intersection(ref[layer]).length)
  L=over*base.microstrip_params(width,.2104,eps_r,t_cu)[3]
  L+=(length-over)*base.air_trace_ind_nh_mm(width,plate_mm+(h_sub if layer=='F.Cu' else 0))
  return length,over,L,base.RHO_CU_OHM_M*length*1e3/(width*t_cu)
 orig=base._segment_electrical
 try:
  base._segment_electrical=segment
  out=base.extract_board_parasitics(src,eps_r=4.6,h_sub_mm=1.5162)
 finally:base._segment_electrical=orig
 # Use only the graph and R/L. The legacy plate estimate is an optional separate stress.
 Path(output).write_text(json.dumps(out,indent=2))
if __name__=='__main__':main('../../hw/isn/isn_t8_m8/isn_t8.kicad_pcb')
