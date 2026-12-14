"""Geometry-based screening values only. No fitted gain, SNR, peak level or actual resonance."""
import sys
sys.dont_write_bytecode = True
import math
import csv
from verify import BASE, PROBES, field, child, nodes, read_board, xy

def arc_length(arc, radius):
    # The two arcs in each R2 board are shorter than 180 degrees.
    a, b, c = (xy(arc,k) for k in ('start','mid','end'))
    h = math.dist(a,b)+math.dist(b,c)
    assert h > math.dist(a,c) and radius>0
    return sum(2*radius*math.asin(math.dist(p,q)/(2*radius)) for p,q in [(a,b), (b,c)])

def aperture_flux(a, height):
    # Flux/(mu0 I) in mm for a circular upright loop centred over a long z-directed wire.
    # Bx = -mu0 I / (2 pi y) on the wire's vertical symmetry plane.
    # Integral of 2*sqrt(a^2-u^2)/(height+u) du from -a to +a gives
    # 2 pi * [height-sqrt(height^2-a^2)].
    return height - math.sqrt(height*height-a*a)

def row(name,diameter):
    board = read_board((BASE/name/(name+'.kicad_pcb')).read_text(encoding='utf-8'))
    stack = child(child(board,'setup'),'stackup')
    assert {float(field(z,'epsilon_r')) for z in nodes(stack,'layer')
            if z[1] in ('dielectric 1','dielectric 2')} == {4.2}
    a = diameter/2
    lengths = [math.dist(xy(z,'start'),xy(z,'end')) for z in nodes(board,'segment')
               if field(z,'layer') == 'In1.Cu']
    arcs = [arc_length(z,a) for z in nodes(board, 'arc')]
    length = sum(lengths) + sum(arcs)
    # Uniform Dk extrapolation only. Connector, slit, via, field fringing and cable excluded.
    f90 = 299792.458 / (4*length*math.sqrt(4.2))
    row1 = [name,round(length,3),round(f90,1),round(2*f90,1)]
    if not diameter:
        return row1 + ['']*5
    edge_to_apex = 115 - max(xy(z,k)[0] for z in nodes(board,'arc') for k in ('start','end'))
    h = edge_to_apex + 1.0 + a  # example only, 1 mm clearance under the PCB edge
    # RMS induced emf example at 1 MHz, 1 mA. A second case includes a nearby opposed line.
    k = (2*math.pi*1e6)*(4*math.pi*1e-7)*1e-3*1e-3*1e6
    wire = k*aperture_flux(a,h)
    pair = wire - k*aperture_flux(a,h+0.4)
    return row1 + [round(math.pi*a*a,3),round(40*math.log10(a/2.5),2),
                   round(h,2),round(wire,3),round(pair,3)]

if __name__ == '__main__':
    out = csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['ID','In1_path_mm','uniform_Dk_90deg_MHz','uniform_Dk_180deg_MHz',
                  'ideal_circle_mm2','uniform_B_EMF_rel_H05_dB','example_center_height_mm',
                  'example_single_wire_emf_uV','example_opposed_pair_emf_uV'])
    for name, (_, d) in PROBES.items():
        out.writerow(row(name,d))
