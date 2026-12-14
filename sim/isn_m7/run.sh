#!/usr/bin/env bash
set -euo pipefail
if (( $# < 1 || $# > 2 )); then
 echo 'usage: ./run.sh path/to/744272222.s4p [path/to/WE-SL5.lib]' >&2
 exit 2
fi
sample=$(realpath "$1")
vendor=""
if (( $# == 2 )); then vendor=$(realpath "$2");fi
cd "$(dirname "$0")"
test -s "$sample"

export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=../../hw/isn/isn_t8_m7/isn_t8
mkdir -p work results net out
kicad-cli sch erc --format json --exit-code-violations -o work/erc.json "$d.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o work/net.xml "$d.kicad_sch"
kicad-cli pcb drc --all-track-errors --schematic-parity --format json --exit-code-violations --refill-zones -o work/drc.json "$d.kicad_pcb"
python3 validate.py |tee work/validate.log
python3 mechanical.py
python3 collect.py
python3 trace.py
kicad-cli sch export pdf -o work/ISN_M7_schematic.pdf "$d.kicad_sch"
rm -f work/field.so
if command -v g++ >/dev/null;then
 g++ -fPIC -shared -O3 -march=native -fopenmp-simd field.cc -l:libfftw3f.so.3 -o work/field.so || rm -f work/field.so
fi
python3 extract.py "$d.kicad_pcb" work/geo.json 576 180 .47
python3 extract.py "$d.kicad_pcb" work/med.json 720 180 .23
python3 extract.py "$d.kicad_pcb" work/fin.json 864 180 .52
python3 prepare.py "$sample"
python3 calculate.py "$sample" raw old passive balanced floating
python3 inspect_ac.py "$sample"
python3 diagnostic.py "$sample"
python3 stress.py "$sample"
python3 replay.py "$sample"
python3 options.py "$sample"
python3 margin.py "$sample"
python3 threshold.py "$sample"
if [[ -n "$vendor" ]]; then
 python3 second.py "$vendor"
 python3 secondary_stress.py
 python3 audit.py --second
else
 echo "Skipped the separate LTspice comparison. Previously stored secondary files are not part of this run."
 python3 audit.py
fi
