# 01 LISN M2.3 검토용 설계

**[공차·케이블 동시 검토](ROBUSTNESS.md)**에서 기본안은 05A 연결 시 5 µH 임피던스 오차가 최대 26.13%였다. 첫 실측 비교에는 D13을 유지하고 C14·C15만 각각 5.6 pF로 바꾼 [시험 조립안](trial_56.csv)을 권한다. 416조건의 최대 오차는 5 µH 15.60%, 50 µH 16.22%다. 별도 배선 민감도 시험과 실물 검증은 구분한다. 아래 기본 조립표와 기존 계산은 보존했다.

기존 M2.2a의 +선·−선 J5 손실 17.49~17.71 dB를 줄이기 위해 같은 동박에서 감쇠망과 결합부를 변경했다. 이 폴더의 회로도와 BOM은 **D13을 J5에 남긴 후보**다. [05A 입력에 보호를 모으는 안](PROTECTION.md)은 비교용 모델이다. 제작·통전·수신기 연결은 승인 전이다. 기존 통합 견적은 M2.2a이며 여기의 실장표와 섞어 쓰지 않는다.

[판정 기준](../../../../spec/boards/01_LISN.md) · [회로도](lisn_main.kicad_sch) · [PCB](lisn_main.kicad_pcb) · [부품표](BOM.csv) · [조립 구분](assembly.csv) · [SMT 품번](SMT_BOM.csv) · [좌표](SMT_POS.csv) · [부품 출처](smt_sources.csv) · [수동 조립](../hand_parts.csv)

## 회로에서 바뀐 12곳

| 부품 | M2.3 후보 | 이유 |
|---|---|---|
| R25·R28, R26·R27·R29 | 직렬 두 곳 0 Ω, 병렬 세 곳 미실장 | 출력 고정 감쇠망 제거. 미실장 자리를 단락하면 안 된다. |
| R35·R37, R36·R38 | 직렬 4.7 Ω, 병렬 620 Ω | 50 Ω 종단과 05A 연결 시 양 선의 응답을 맞춘다. R30·R31의 반대 선 49.9 Ω 종단은 그대로다. |
| C10·C11 | [2.2 µF, 100 V X7S](https://product.tdk.com/en/system/files/dam/doc/product/capacitor/ceramic/mlcc/charasheet/c3216x7s2a225k160ab.pdf) | 05A의 직렬 DC 차단 용량과 함께 저주파 임피던스와 위상에 영향을 준다. DC 동작점별 실효 용량과 비선형성 확인이 필요하다. |
| C6 | [10 µF, 100 V X7S](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C5750X7S2A106K230KB) 실장 | 전원 필터의 실효 용량이 낮을 때 차단량을 확보한다. 기동 전류도 확인한다. |

C12~C15·R39·R40은 기본 미실장이다. 점퍼, 덮개, 5/50 µH 및 +/−/CM/DM 표시, 역극성 보호는 기존 설계와 같다. 기구와 소켓의 [제작 전 확인 사항](../ORDER.md)은 유효하다. 구판의 C10·C11 100 nF 선별 조건과 실장 수량은 적용하지 않는다.

## 설계 계산

[전체 요약](results/summary.csv) · [경로별 결과](results/ac.csv) · [주요 주파수](results/samples.csv) · [ngspice 교차 확인](results/spice_delta.csv)

24 V 가정에서 J3·J4와 양 선을 비교했다. J5 손실은 50 Ω 직접 종단, 보정 전 전압비 기준이다. 임피던스와 차단량에는 05A 직결과 50 Ω 무손실 편도 5 ns 선로를 거친 경우도 포함했다.

| 모드 | J5 손실 최대 | 크기 오차 최대 | 위상 오차 최대 | 전원 차단량 최소 |
|---|---|---|---|---|
| 5 µH | 150 kHz~30 MHz 0.8915 dB, 30 MHz 초과~108 MHz 0.9170 dB | 9.60% | 판정 제외 | 판정 제외 |
| 50 µH | 150 kHz~30 MHz 0.8800 dB | 8.35% | 6.21° | 55.67 dB |

- 기존 [RLC 추출값](../input.json)과 [05A 등가 회로](../../limiter/Checks/RX4.lib)를 사용했다. 10 kHz 간격으로 5 µH는 10,786점, 50 µH는 2,986점이다. 05A 입력 어드미턴스와 전달비는 [기존 S 데이터](../../limiter/Checks/S.csv)에 대조했다. 별도 ngspice AC 회로 32건으로 행렬 계산을 다시 확인했다. 두 계산은 같은 부품 모델을 쓴다.
- 24 V 가정의 C10/C11/C6는 1.45/2.2/6 µF, 60 V는 0.55/2.2/3 µF, 필터 저하는 0.35/2.2/1.2 µF다. 양 선의 섀시 기준 전위에 따라 달라진다. 24 V 모델은 기존 공칭 전원부를 유지했고 60 V 및 필터 저하에는 기존 전원부 저하 모델을 썼다. 필터 저하 가정의 50 µH 최소 차단량은 41.45 dB다.
- 64조합은 자성체 및 공심 코일 ±10%, 실효 용량 묶음, 직렬 저항 ±1%와 링크 1~50 mΩ, 병렬 저항 ±1%, 05A 차단 용량 ±5%를 두 끝값으로 조합했다. 별도 24조합은 부품별 끝값을 섞었다. 최대 크기 오차 17.66%, 50 µH 위상 오차 10.63°다. 보증 공차나 수율은 아니다.
- 기본 계산의 D13 등가 용량은 3 pF다. 1.2 pF로 바꾸면 24 V 모델의 5 µH 상위 대역 J5 손실은 최대 1.135 dB다. [케이블과 보호 위치](PROTECTION.md)에 따라서도 달라진다.
- 별도 민감도 시험에서 배선 직렬 인덕턴스 계수 1.15, 접지 기생 용량 계수 0.85, D13 1.2 pF를 가정했다. 5 µH 크기 오차가 최대 **33.48%로 12경로 미달**했다. 이 경우만 C14·C15 각 12 pF로 계산하면 7.69%다. 반대 방향으로 변하면 필요한 조정도 다르다. 실측 전 일괄 실장하지 않는다.
- CM·DM은 진단용이다. 실제 케이블·05A와 수신기 설정을 고정한 뒤 +선·−선을 주파수별로 교정하고 규격선 부근의 약한 신호를 잡음 바닥과 구별할 수 있어야 한다.

## 수신 경로와 전원

[정현파 64건](results/sine.csv) · [전원·부하 과도 112건](results/events.csv) · [시간 간격 재검사 12건](results/refined.csv)

5 µH, J3 +선, 1 MHz, 1 mV RMS에서 05A 뒤 50 Ω 전력은 약 −47.88 dBm이다. 0.5 V RMS 스트레스 예시는 +3.45 dBm으로 [수신기 예비 SA 사양](https://github.com/jankae/LibreVNA/blob/master/Documentation/UserManual/specsheet.tex#L646-L648)의 −5 dBm 상한을 넘는다. 이 입력을 정상 운용 조건으로 정한 적은 없다. 측정 한도와 과도 내량은 구분한다.

24 V에서 0.32 A가 1 µs 안에 0.10 A로 줄어드는 50 µH, +선 예시에서 DUT 실효 0.1 µF이면 DUT 최대 28.60 V, 05A 뒤 469.7 mVpk다. 10 µF이면 24.62 V와 44.85 mVpk다. 시험 부하에 대한 계산이며 실물 조건은 미정이다. 60 V·2.5 A, 0.1 µF, 1 µs 예시에서는 모드에 따라 DUT 전압이 최대 118.74 V까지 올라간다. 60 V 운전 근거로 사용할 수 없다.

[과도 모델](../transient.inc)은 전원 제어기, 실제 역류 차단 동작, 코일 포화, 파손 및 실제 부하 제어를 생략했다. 기동·차단은 강제 전압 램프, 부하 급감은 정전류원 가정이다. 24 V·2.5 A, 50 µH, 0.1 µF, 1 µs에서 CM·DM 두 건은 정전류 가정이 음전압을 만들어 유효 결과에서 제외했다. D13과 05A 다이오드가 고장 없이 버틴다는 보장은 없다.

## 재현

이 폴더에서 Python 3.12, NumPy 2.4, ngspice 47로 실행했다. 실행 파일은 PATH 또는 환경 변수 NGSPICE로 지정한다. 계측기 입출력은 없다.

```text
python -B model.py
python -B crosscheck.py
python -B protection.py
python -B compare.py
python -B cable.py
python -B check.py
python -B robustness.py
python -B benchmark.py
python -B trim_pulses.py
python -B audit.py
```

KiCad 10.0.8과 표준 라이브러리로 ERC, DRC, 미배선, 회로도 불일치 모두 0건이었다. 10.0.0에서는 원본과 후보 양쪽 모두 U1·C7의 연면거리 7건이 표시됐다. 기판 규칙과 동박을 변경하지 않았다. 118곳 중 위탁 69곳 31품번, 수동 25곳, 미실장 9곳, 기구 15곳이다. 앞면 페이스트 167개와 KiCad 실장 좌표, J5 실크를 대조했다.

```text
kicad-cli sch erc -o review.erc lisn_main.kicad_sch
kicad-cli pcb drc --schematic-parity -o review.drc lisn_main.kicad_pcb
kicad-cli pcb export pos --format csv --units mm --smd-only --exclude-dnp --side front -o pos.csv lisn_main.kicad_pcb
kicad-cli pcb export svg --mode-single --exclude-drawing-sheet --page-size-mode 2 -l F.Silkscreen,B.Silkscreen -o silk.svg lisn_main.kicad_pcb
python -B check.py --pos pos.csv --silk silk.svg
```
