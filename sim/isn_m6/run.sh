#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=../../hw/isn/isn_t8_m6/isn_t8
mkdir -p work results
kicad-cli sch erc --format json --exit-code-violations -o work/erc.json "$d.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o work/net.xml "$d.kicad_sch"
kicad-cli pcb drc --all-track-errors --schematic-parity --format json --exit-code-violations --refill-zones -o work/drc.json "$d.kicad_pcb"
python3 validate.py |tee work/validate.log
python3 mechanical.py
python3 collect.py
python3 trace.py
kicad-cli sch export pdf -o work/ISN_M6_schematic.pdf "$d.kicad_sch"
rm -f work/field.so
if command -v g++ >/dev/null;then
 g++ -fPIC -shared -O3 -march=native -fopenmp-simd field.cc -l:libfftw3f.so.3 -o work/field.so || rm -f work/field.so
fi
python3 extract.py "$d.kicad_pcb" work/geo.json 576 180 .47
python3 extract.py "$d.kicad_pcb" work/med.json 720 180 .23
python3 extract.py "$d.kicad_pcb" work/fin.json 864 180 .52
python3 fab.py
python3 choose.py fin
python3 shield.py fin
python3 rank.py fin
python3 suite.py
python3 leakage.py
python3 repeat.py
python3 contrast.py
python3 plate.py
python3 clearance.py
python3 trade.py
python3 old_copper.py
python3 review.py
python3 audit.py
