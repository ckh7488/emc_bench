# R5 제작 데이터 독립 대조

> 2026-12-15: 이 검사는 [보관한 13장 ZIP](../../hw/bench_r5/quote/archive/EMC_RFQ_13.zip)을 재현한다. 현행 제작 범위는 [7종 8장](../../hw/bench_r5/quote/README.md)이다.
**12종 13장, 2026-12-14**　[최종 검토와 시험 순서](../R5_PROCEDURE_REVIEW.md) · [검사한 ZIP](../../hw/bench_r5/quote/archive/EMC_RFQ_13.zip) · [설계별 수량과 해시](results/boards.csv) · [수작업 94곳 체크시트](assembly_check.csv)

기존 보고서의 판정을 입력으로 쓰지 않았다. PCB의 부품과 패드를 다시 읽고 견적 ZIP의 제조층에서 실제 전도 경로를 복원했다. 수량은 같은 05가 두 장인 한 세트 기준이다. 전기 연결과 가공 파일은 중복된 05를 한 번만 센 12개 설계 기준이다.

| 확인 | 새로 읽은 결과 |
|---|---|
| [도면 재출력](results/replot.txt) | KiCad 10.0.0으로 영역을 채우고 전체 트랙, ERC·DRC, 회로도 일치와 미배선을 확인했다. 12종 오류 0건. 생성 시각·도구 표시를 분리한 Gerber·드릴 122개가 일치했다. |
| [실제 연결](results/metal.txt) | 전기 패드 1,395개, 드릴·슬롯 1,966개 중 도금 1,898개. 네트 이름 359개에서 의도한 네트 타이 4개를 합쳐 355개 그룹. 예상 밖의 단락, 단선과 누락된 도금 고리 0건. |
| [위탁·자체 조립](results/mount.txt) | 위탁 269곳, 자체 조립 주 부품 94곳, SMA 25개. 위탁 페이스트 출력 723회, 16 J1 공유 위치 4쌍 제외 실제 개구 719곳. 개구 위의 비아와 패드 밖 돌출을 찾지 못했다. J1 슬롯 4곳은 별도 납땜한다. |
| [동박 간격](results/gaps.csv) · [공칭 간섭](results/pose.txt) | 변경한 01의 7곳은 0.660~0.950 mm, 16의 USB 고정 홀과 앞면 동박은 최소 0.2005 mm다. 01 보호대와 선택기 공칭 정지 위치에서 겹침이 없었다. |

[최종 동박·드릴 확대](board_detail.svg) · [네트별 대조](results/metal.csv) · [견적 압축 해시와 조립 대조](../../ai/work/R5_PCB_USAGE_REVIEW.md)

## 동작을 따라간 범위

1. [동박 재구성](metal.py)에서는 Gerber의 네트 이름을 연결 근거로 쓰지 않는다. 층별 동박에서 드릴을 빼고 도금 홀에서 층을 잇는다. 01의 전원 −와 GND, 12~14의 PICKUP과 GND는 각 NT1에서 이어져야 한다. 원호는 다각형으로 근사하고 도금 접촉 판정에 0.002 mm 여유를 썼다.
2. [조작 재생](trace.py)에서는 도금으로 이어진 그룹에 실제 소자·점퍼·스위치·릴레이의 접속을 추가한다. [01의 8가지 설정과 02의 두 조립 방식, 05·07~09·12~16](results/trace.txt)을 확인했다. LED 전류와 실제 RF 도통은 독립적이다.
3. [축약 회로](transient.py)에서 50 Ω 시험 부하로 [부하 급감 48건](results/step.csv)과 [10 MHz 입력 24건](results/cw.csv)을 계산했다. [PCB에서 추출한 M4.2와 01 연동 계산](../../hw/bench_r5/lisn/M24/results/pad_pulses.csv)은 별도 모델이다. [비교 파형](pulse_trace.svg)은 후자의 전압을 그린 것이다.
4. [제어 로직 재생](events.c)은 정상 종료, 종료 도중 승압·바이어스 이상, 기록 중 정지, 고장 상태 재요청, 긴급 차단을 [6건](results/events.txt)으로 확인했다. [MCU 빌드와 시운전](../../hw/bench_r5/preamp/control/f072/README.md)은 별도다.

## 다시 실행하기

저장소 루트에서 Visual Studio 개발자 PowerShell을 사용했다. KiCad 10.0.0의 pcbnew와 ngspice.dll, Python 3.12, gerbonara 1.6.3, Shapely 2.1.2, NetworkX 3.6.1, NumPy 2.4.4, Gmsh 4.15.2와 MSVC가 필요하다. KiCad 위치는 KICAD_BIN으로 지정할 수 있다. cl이 없으면 제어 재생이 빠진다. 창 없는 DLL로 회로를 계산한다. 별도 ngspice 프로세스를 사용하는 R5 모델은 Windows에서 ngspice_con.exe를 사용한다.

    python -B test/r5_independent/run.py
    python -B test/check_r5_walkthrough.py
    python -B test/check_r5.py

실행마다 별도 temp/r5_direct_* 폴더에 출력된다. R5_RUN 환경변수에 해당 폴더를 지정하고 [diagram.py](diagram.py)를 실행하면 그 폴더에 동박 확대도가 생긴다. [plot_pulses.py](plot_pulses.py)는 저장된 +선 파형과 전체 해석의 최대치를 비교하고 이 폴더의 파형도를 갱신한다.

이 검사는 제조 공차·납땜 브리지·열·절연 등급·실물 권선·실제 통신과 RF 내량을 증명하지 않는다. [업체 질의와 현장 시험](../R5_PROCEDURE_REVIEW.md)을 구분해 기록한다.
