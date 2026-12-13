#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
design=../../hw/isn/isn_t8_m4/isn_t8
mkdir -p work results
kicad-cli sch erc --format json --exit-code-violations -o work/erc.json "$design.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o work/net.xml "$design.kicad_sch"
kicad-cli pcb drc --format json --schematic-parity --refill-zones --exit-code-violations -o work/drc.json "$design.kicad_pcb"
python3 validate.py | tee work/validate.log
python3 mechanical.py
python3 collect.py
python3 ../../tools/pcb_parasitics.py "$design.kicad_pcb" --plate-mm 10 --out-json work/ex.json >work/trace.log
python3 choose.py
python3 stress.py
python3 extract.py "$design.kicad_pcb" work/lo.json 576 180 .47
python3 extract.py "$design.kicad_pcb" work/hi.json 768 180 .23
python3 extract.py "$design.kicad_pcb" work/fin.json 864 180 .50
python3 suite.py
python3 overlay.py
python3 review.py
python3 audit.py
