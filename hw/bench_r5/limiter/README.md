# 05A·B 수신 리미터 M4.2

두 장에 동일한 [PCB](RX_M42/RX_M4.kicad_pcb)와 [회로](RX_M42/RX_M42.pdf)를 쓴다. 각 판은 SMT 12곳과 손납땜 SMA 2개다. [두 장 합계](BOM.csv) · [한 장의 위치별 부품](Positions.csv) · [첫 연결](../../../doc/EMC_Map.html#guide/safe)

05A J1에는 01 J5 또는 16 J3 중 하나를 연결한다. 05B J1은 02 J10 전용이다. 양쪽 모두 J2가 출력이다. J1과 J2의 외피는 공통이다. 외피 전류, DUT의 전압과 16의 입력은 보호 범위 밖이다.

## 첫 실장과 감쇠 선택

J1 → C1·3 병렬 → D1·2와 D3 → C2·4 병렬 → R3·4·5 → J2 순이다. 각 커패시터는 100 nF다. R3과 R5는 [68.1 Ω](https://www.digikey.com/en/products/detail/yageo/RC1206FR-0768R1L/729062) 병렬, R4는 [154 Ω](https://www.digikey.com/en/products/detail/yageo/RC1206FR-07154RL/728563) 직렬로 조립한다. 출력에서 본 DC 저항은 패드 때문에 약 52 Ω이다. 단순 개방을 기대하면 정상품을 불량으로 판정할 수 있다.

| 공칭 | R3·5 / R4 (Ω) | 05 단독 CW 출력 (dBm) | 01 연동 5 / 50 µH의 J2 피크 (V) |
|---|---|---:|---:|
| 6 dB | 150 / 37.4 | +0.34 | 0.767 / 0.513 |
| 10 dB | 95.3 / 71.5 | −3.70 | 0.482 / 0.322 |
| 12 dB | 84.5 / 93.1 | −5.61 | 0.387 / 0.259 |
| 16 dB | 68.1 / 154 | −9.69 | 0.242 / 0.161 |

[지속파 계산](../lisn/M24/results/pads.csv)은 10 MHz에서 가용 +20 dBm인 50 Ω 신호원을 05에 넣었다. [과도 계산](../lisn/M24/results/pad_pulses.csv)은 24 V, 2.5 A → 0 A, 1 µs, DUT 0.1 µF, ESR 0.05 Ω, +선, 5 ns 동축과 J5 D13을 포함했다. 이 부하 급감은 [상용기와 비교한 가정 사례](../lisn/comparison/README.md)로 센서 실측이나 의무 재현 조건에 해당하지 않는다. 표의 05B는 동일 조립이라는 뜻이다. 02에 01의 전원 펄스를 가정하지 않는다.

**초도는 16 dB**다. 12 dB는 감도에 약 4 dB 유리하지만 위의 지속파 예시에서 [LibreVNA SA 상한 −5 dBm](https://github.com/jankae/LibreVNA/blob/master/Documentation/UserManual/specsheet.tex#L107-L116)까지 약 0.61 dB만 남는다. 다이오드 모델이 바뀌면 넘어갈 수 있다. 16 dB도 과도 보호 보증은 없다. 부품값을 바꾸면 채널을 재표기하고 해당 채널의 모든 연결에서 아래 절차를 반복한다.

## 수신기 연결 전

1. 전원을 끄고 방전한다. SMA 외피와 USB 접지의 경로를 확인한다. J1과 J2 간 DC 차단, 각 커패시터 묶음과 다이오드의 단락·개방을 확인한다. 두 케이블을 뺀 뒤 J1 중심과 외피 사이는 약 1 MΩ이다. J2 중심과 외피 사이는 R5 ∥ (R4 + R3) ∥ R2로 약 52.1 Ω이다. 충전이 끝난 뒤 읽는다. J2에 정격에 맞는 50 Ω 시험 부하 하나를 단다. 50 Ω 입력을 병렬로 더하면 25 Ω이 된다.
2. 저레벨 기준 신호에서 S11·S21을 채널별로 저장한다. [소신호 계산](RX_M42/S.csv) 150 kHz~108 MHz, 50 Ω에서 삽입손실 16.087~16.136 dB다. 108 MHz 초과는 실측으로 새로 정한다. [238개 정현파 계산](RX_M42/CW_50.csv)에는 결함 가정도 포함된다. 계산 입력을 실물 시험 정격으로 쓰지 않는다.
3. 낮은 전압·전류와 모의 부하부터 시작한다. 실제 센서·수신기는 분리한다. 정격과 대역폭이 맞는 계측 경로에서 기동·종료, 부하 변화, 증폭·우회마다 J1·클램프·패드 앞·J2의 DC, RMS, 피크, 폭, 반복, 발열과 복귀를 확인한다. 입력이 달라지면 반복한다. 접지형 스코프의 외피를 띄우지 않는다.
4. [RF 포트 +10 dBm 초과 금지](https://github.com/jankae/LibreVNA/blob/master/Documentation/UserManual/manual.tex#L177-L181)를 펄스 허용치로 환산할 수 없다. 0.3 V나 0.5 V를 통과 기준으로 사용하지 않는다. 정격과 오차를 대조할 수 없는 사건은 수신기를 물리적으로 분리한 시험 부하에서만 측정한다. [BAT15-04W](https://www.infineon.com/part/BAT15-04W)의 순방향 110 mA를 임의 펄스 허용치로 해석하지 않는다. 표의 5 µH 조건은 가지 하나에 약 275 mA 피크가 계산되므로 이 조건으로 바로 실험하지 않는다.

## 수신과 종료

무전원에서 정격 50 Ω 부하와 검증된 수신 경로를 전환할 수 있게 연결한다. 전환 자체의 개방 시간과 과도까지 시험 부하로 확인한다. 전원·모드 변경 때는 수신기와 분리된 부하 쪽으로 둔다. 전환 수단이 없으면 시험 부하 검증까지만 한다. 동축을 통전 중에 바꿔 끼우지 않는다.

안정 후 검증된 조건에 한해 수신한다. 같은 RBW·검파·평균 조건에서 배경, 최소 기준 신호, 과입력 시 왜곡을 확인한다. 선형성 진단 예로 05 앞에 검증된 10 dB 감쇠기를 무전원에서 추가하고 재측정한다. 피크 변화가 실측 삽입손실과 불확도 내에서 맞는지 비교한다. 바닥에 묻힌 피크와 시간에 따라 바뀐 신호는 제외한다. 앞단에서 이미 생긴 고조파는 이 시험만으로 구분할 수 없다.

종료 전 시험 부하로 복귀하고 전원을 끈다. 과부하가 의심되면 기준 응답을 다시 잰다. 변화가 반복 오차를 넘으면 직류 누설, 다이오드와 패드부터 확인한다. 감쇠를 낮추는 조정은 과도·감도·왜곡을 모두 검증한 범위에서만 채택한다.

## 모델 재현

[PCB 기생성분](RX_M42/pcb.md), [SPICE 등가회로](RX_M42/RX4.lib)와 [주파수별 결과](RX_M42/S.csv)를 함께 본다. KiCad 10, Python 3.12, NumPy, Shapely, ngspice 47을 썼다. Windows는 ngspice_con.exe를 PATH에 추가하거나 NGSPICE에 해당 경로를 지정한다. [실행 코드](../spice_batch.py)는 콘솔을 띄우지 않는다. 이 폴더에서 PowerShell로 다음을 실행한다. 환경변수를 생략하면 Checks의 구판 모델을 사용한다.

    $env:R5_M42 = "1"
    python -B Checks/pcb_parasitics.py RX_M42/RX_M4.kicad_pcb --out-json RX_M42/pcb.json --out-md RX_M42/pcb.md
    kicad-cli sch export netlist --format kicadxml -o RX_M42/RX_M4.net.xml RX_M42/RX_M4.kicad_sch
    kicad-cli sch erc --format json -o RX_M42/erc.json RX_M42/RX_M4.kicad_sch
    kicad-cli pcb drc --refill-zones --schematic-parity --all-track-errors --format json -o RX_M42/drc.json RX_M42/RX_M4.kicad_pcb
    python -B Checks/model.py
    python -B Checks/nonlinear.py
    python -B ../lisn/M24/pulses.py

RX_M4 폴더와 Checks에 남아 있는 기존 수치표는 M4.1 이력이다. 위의 M4.2에는 저항 한 개마다 1 nH와 0.15 pF를 가정했다. 다이오드 열 파괴·정전기 내성과 실제 부품 편차를 보증하지 않는다.
