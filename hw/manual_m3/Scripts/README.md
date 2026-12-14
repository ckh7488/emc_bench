# 계산 재현

Python 3.12, KiCad CLI 10.0.8, ngspice 39, openEMS 0.0.35를 사용했다. Python 패키지는 requirements.txt에 기록했다. 필요한 해석 프로그램은 PATH에 등록한다. 기존 결과 보존을 위해 압축을 별도 경로에 한 번 더 풀어 그 복사본의 최상위에서 실행한다. Windows에서는 python3를 python으로 바꿀 수 있다.

## 포함된 결과 대조

```sh
python3 Scripts/validation.py
python3 Scripts/fingerprint.py
python3 Scripts/equiv.py
python3 Scripts/waves.py
```

validation은 저장된 net2.xml, KiCad 보고서와 PCB를 읽는다. 기판을 편집했다면 KiCad에서 ERC와 DRC를 실행하고 회로도 네트리스트를 새로 뽑는다. 기본 풋프린트 라이브러리와 프로젝트의 두 로컬 라이브러리를 함께 등록한다. 프로젝트 검사에서 비활성화된 항목은 보고서의 ignored_checks에 남겼다.

```sh
kicad-cli sch erc --format json -o Checks/ERC.json KiCad/ethernet02/isn_t8/isn_t8.kicad_sch
kicad-cli pcb drc --format json --schematic-parity --refill-zones -o Checks/DRC.json KiCad/ethernet02/isn_t8/isn_t8.kicad_pcb
kicad-cli sch export netlist --format kicadxml -o Checks/net2.xml KiCad/ethernet02/isn_t8/isn_t8.kicad_sch
```

## 계산 다시 실행

```sh
python3 Scripts/ac3.py
python3 Scripts/robust.py
python3 Scripts/verify.py
python3 Scripts/linecheck.py
python3 Scripts/capacitance.py
python3 Scripts/mechanical.py
```

ac3는 회로식과 ngspice 검출망 결과를 주파수 전 구간에서 대조한다. 초크의 추가 어드미턴스는 두 계산 모두 evalnet의 근사다. CSV에는 일부 주파수만 기록했고 NPZ에는 전체 점의 입력 용량 추가 전 어드미턴스 y, 전달함수 h와 MHz 단위 f가 있다. robust는 표본마다 한 조립값을 고르고 verify는 그 선택을 유지한 채 전체 주파수 점을 검사한다. full.csv에서 양수는 한계까지 남은 Ω 값이다. 마지막 두 열은 pF와 nH다. 조립값 후보는 계산용이며 대체 인덕터 손실과 전기적 정격을 별도로 검증한다.

## 국소 차동 해석

포함된 EM은 초기에 중단한 진단 자료다. Pulse가 목표에 도달한 해석이다. 새 복사본에서 다음 순서로 미분 가우시안 해석을 실행할 수 있다. 앞의 두 명령은 형상 XML만 만든다. 원본과 최종 재생성 형상 대조는 덮어쓰기 전에 실행한다.

```sh
python3 Scripts/dm_em.py I2 0.25 30000 2 M3 --xml
python3 Scripts/dm_em.py I4 0.25 30000 2 M3 --xml
python3 Scripts/pulse.py M3_I2_250
python3 Scripts/pulse.py M3_I4_250
python3 Scripts/waves.py
```

dm_em의 --xml을 생략하면 초기 가우시안 해석을 다시 실행한다. 최초 중단 시점은 재현할 필요가 없다. Pulse의 전압과 전류는 각자 기록한 시간 축에서 푸리에 변환하며 100 Ω 차동 기준을 적용한다. 전압원과 부하 부근의 상세 형상, 접점 높이, 손실의 근사에 따라 결과가 달라질 수 있다. 다른 파형의 통과 조건을 원래 파형에 소급하지 않는다.
