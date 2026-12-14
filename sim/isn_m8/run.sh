#!/usr/bin/env bash
set -euo pipefail
if (( $# < 1 || $# > 2 )); then
 echo 'usage: ./run.sh path/to/744272222.s4p [path/to/WE-SL5.lib-or-zip]' >&2
 exit 2
fi
sample=$(realpath "$1")
vendor=""
if (( $# == 2 )); then vendor=$(realpath "$2");fi
cd "$(dirname "$0")"
test -s "$sample"

export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=../../hw/isn/isn_t8_m8/isn_t8
mkdir -p work results net out
kicad-cli sch erc --format json --exit-code-violations -o work/erc.json "$d.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o work/net.xml "$d.kicad_sch"
kicad-cli pcb drc --all-track-errors --schematic-parity --format json --exit-code-violations --refill-zones -o work/drc.json "$d.kicad_pcb"
python3 validate.py |tee work/validate.log
python3 mechanical.py
python3 collect.py
python3 trace.py
kicad-cli sch export pdf -o work/ISN_M8_schematic.pdf "$d.kicad_sch"
rm -f work/field.so
if command -v g++ >/dev/null;then
 g++ -fPIC -shared -O3 -march=native -fopenmp-simd field.cc -l:libfftw3f.so.3 -o work/field.so || rm -f work/field.so
fi
python3 extract.py "$d.kicad_pcb" work/geo.json 576 180 .47
python3 extract.py "$d.kicad_pcb" work/med.json 720 180 .23
python3 extract.py "$d.kicad_pcb" work/fin.json 864 180 .52
python3 prepare.py "$sample"
python3 calculate.py "$sample" raw old passive balanced floating
python3 inspect_ac.py
python3 diagnostic.py "$sample"
python3 matrix.py "$sample"
python3 scenarios.py "$sample"
python3 ae_variant.py "$sample"
python3 alts.py "$sample"
if [[ -n "$vendor" ]]; then
  python3 second.py "$vendor"
  python3 matrix.py "$sample" alt
  python3 model_check.py "$sample" "$vendor"
  python3 paired_paths.py "$sample" "$vendor"
  python3 model_lab.py work/ISN_M8_Models.html
  python3 hand_check.py "$sample" "$vendor"
  python3 hand_map.py work/ISN_M8_Hand.html
else
  echo "WE-SL5 secondary model not supplied. Only the 4-port file was checked."
fi
