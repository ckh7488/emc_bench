# 재현 방법

묶음을 복제하고 복제본 최상위에서 실행합니다. 실행하면 해당 출력 파일을 다시 만듭니다. Python 3.12, NumPy, SciPy, Shapely 2.2, CadQuery 2.7, KiCad CLI 10.0.8, ngspice 39와 openEMS 0.0.35를 사용했습니다. 실행 파일은 별도로 설치해야 합니다.

```sh
python Scripts/validation.py
python Scripts/fit.py
python Scripts/gauge.py
python Scripts/ac.py > screen.log
python Scripts/mixed.py > mixed.log
python Scripts/capacitance.py > capacitance.log
```

validation은 묶음에 담긴 회로 연결 내역과 기판을 확인합니다. base_signal_segments.txt는 대조에 사용한 이전 02의 신호 구간만 담습니다. 기판 파일을 수정했다면 KiCad에서 회로도와 PCB를 먼저 대조하고 XML을 다시 내보냅니다. KiCad CLI 예시는 아래와 같습니다. 두 프로젝트 모두 같은 방법입니다.

```sh
p=KiCad/lisn01/lisn_main
kicad-cli pcb drc --exit-code-violations --format json --schematic-parity --refill-zones -o Checks/DRC1.json "$p.kicad_pcb"
kicad-cli sch erc --exit-code-violations --format json -o Checks/ERC1.json "$p.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o Checks/net1.xml "$p.kicad_sch"
p=KiCad/ethernet02/isn_t8/isn_t8
kicad-cli pcb drc --exit-code-violations --format json --schematic-parity --refill-zones -o Checks/DRC2.json "$p.kicad_pcb"
kicad-cli sch erc --exit-code-violations --format json -o Checks/ERC2.json "$p.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o Checks/net2.xml "$p.kicad_sch"
```

기구 원본과 간섭 검사표를 모두 재생성하려면 `python Scripts/mechanical.py`를 먼저 실행합니다. STEP은 기판 위쪽을 Z=0으로 두고 기판 좌표의 Y를 반전했습니다. 조립용 STEP의 회로 부품은 간섭 확인을 위해 단순화한 외형입니다.

## openEMS

첫 번째 묶음은 MUR, 두 번째 묶음은 PML 6칸과 확장된 공기층입니다. 뒤쪽 계산이 앞쪽의 XML을 읽습니다. 각 케이스에는 입력 PCB의 SHA-256을 기록했습니다. 원본 출력의 분석만 하려면 마지막 명령만 실행하세요. 알려진 수렴 한계는 상위 폴더의 EM_status.txt에 기록했습니다.

```sh
python Scripts/em_run.py LP 0.30 5400 2
python Scripts/em_run.py LN 0.30 5400 2
python Scripts/em_run.py I2 0.25 4100 2
python Scripts/em_run.py I4 0.25 6200 2
python Scripts/em_pml.py I2_250
python Scripts/em_pml.py I4_250
python Scripts/em_pml.py LP_300
python Scripts/em_pml.py LN_300
python Scripts/analyze.py
```

펄스와 프로브의 신호가 있는지 확인한 뒤 관측 시간의 75%, 90%, 100% 구간을 사용하여 비교합니다. 시간창을 바꾸며 나타나는 차이는 정확도 보증에 사용할 수 없습니다. raw 데이터와 별도로 저장된 openems.csv의 수치는 실제 계측 보정에 사용할 수 없습니다.
