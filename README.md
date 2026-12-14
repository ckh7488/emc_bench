# EMC 사전시험 벤치

**R5 시제품은 12종 13장으로 구성한다.** 전원선과 비PoE 이더넷의 잡음을 비교하고 근접장 프로브로 발생 위치를 찾는다. 2026-12-14 제작본을 기준으로 2026-12-15에 사용 절차와 구매·조립 자료를 맞췄다. 발주, 제작 및 실물 시험은 진행 전이다.

[문서 목록](doc/index.html) · [구성 및 수신 전력 계산](hw/bench_r5/EMC_13_R5.html) · [사용 절차서](doc/EMC_Map.html) · [A4 인쇄본 15쪽](output/pdf/EMC_R5_Procedure.pdf)

## 한 세트 제작

| 순서 | 열 파일 | 사용 방법 |
|---|---|---|
| 1. 업체 견적 | [업체용 ZIP](hw/bench_r5/quote/EMC_RFQ_13.zip) · [업체 확인 사항](hw/bench_r5/quote/README.md) | 기판 12종 13장, 5종에 위탁 실장 269곳이다. 기판별 BOM과 좌표는 한 장 기준이며 05만 두 장 만든다. |
| 2. 직접 구매 | [구매표 엑셀](output/r5/EMC_R5_BOM.xlsx) · [통합 CSV](hw/bench_r5/quote/BOM.csv) | ‘직접 구매’가 1 이상인 30품번만 주문한다. ‘준비 자재’ 시트에서 자작품과 배선 등도 확인한다. |
| 3. 조립 | [사내 조립 ZIP](output/r5/EMC_R5_Assembly_13.zip) · [수작업 94곳](test/r5_independent/assembly_check.csv) | 위치별로 대조한다. 01의 공심 코일 4개는 직접 감아 09에서 확인하고 02는 각 기판의 권선표를 쓴다. |
| 4. 첫 시험 | [기판별 검사](test/R5_PROCEDURE_REVIEW.md) · [인쇄본](output/pdf/EMC_R5_Procedure.pdf) | 05 J2를 정격 50 Ω 시험 부하 하나로 종단한다. 보호와 감도, USB 전원과 접지 경로를 확인한 조건에서만 실제 VNA와 PC를 연결한다. |

위탁 104품번과 직접 구매 30품번에 같은 품번이 두 개 있어 전체는 **132품번**이다. 통합표에 각 기판의 수량을 이미 합산했다. 여분과 판매 최소 단위는 포함하지 않았다. [구매 품번 계산](hw/bench_r5/quote/models.md)은 부품 데이터에 따른 예상값이다. 조립 후 [실제 경로](test/README.md)의 보정값을 따로 기록한다.

## 측정 경로

| 대상 | 첫 시험에서의 연결 | 주의점 |
|---|---|---|
| 전원선 | 01 LISN M2.4 J5 → 05A J1 | 5 µH와 50 µH에서 두 선을 각각 확인한다. [센서 직결 기준](hw/bench_r5/lisn/comparison/SENSOR.md) · [상용기 비교](hw/bench_r5/lisn/comparison/README.md) |
| 이더넷 | 02 ISN R1.2 2쌍 또는 4쌍 J10 → 05B J1 | 비PoE 전용. 0.15~30 MHz 필수, 30 MHz 초과~80 MHz 참고 |
| 근접장 | 12~15 R3 중 하나 → 16 R5.4 J2 → J3 → 05A J1 | 기동 시 우회. 30 MHz~1 GHz에서 위치와 변화량을 비교한다. |

05A와 05B는 같은 무전원 리미터 M4.2 두 장이다. 05A에는 01 J5와 16 J3 중 하나만 연결한다. 16은 증폭·우회·무전원 모두 05A를 거친다. 적색 LED는 전원·바이어스 이상을 알린다. RF 과입력은 감지하지 않는다.

## 작업대에서 보는 순서

[첫 연결과 보호](doc/EMC_Map.html#guide/safe)에서 시험 부하로 확인할 사항을 읽고 [경로별 보정](doc/EMC_Map.html#guide/receive)을 확인한다. 기판 그림을 누르면 단자가 확대된다. 아래 쪽 번호는 A4 인쇄본과 같다.

| 작업 | 쪽 | 바로 열기 |
|---|---|---|
| 01 전원선 | 04~05 | [전원과 센서](doc/EMC_Map.html#guide/lisn) · [링크와 RF 점퍼표](doc/EMC_Map.html#guide/switch) |
| 02 비PoE 이더넷 | 06~07 | [2쌍·4쌍과 SW1](doc/EMC_Map.html#guide/isn) · [RJ45 핀과 실드](doc/EMC_Map.html#guide/cable) |
| 12~16 근접장 | 08~09 | [프로브 위치 재현](doc/EMC_Map.html#guide/probe) · [우회와 증폭](doc/EMC_Map.html#guide/amp) |
| 07~09 무전원 지그 | 10~12 | [08 기준 부하](doc/EMC_Map.html#guide/osl) · [07 변환 방향](doc/EMC_Map.html#guide/lpad) · [09 코일](doc/EMC_Map.html#guide/coil) |

[결과 판정](doc/EMC_Map.html#guide/result)과 [이상 대응·종료](doc/EMC_Map.html#guide/end)를 확인하고 [기록지](doc/EMC_Map.html#guide/record)를 조건별로 저장한다. 입력은 새로고침하면 지워진다. 화면은 실제 기판을 제어하지 않는다.

## 설계와 검증 자료

- [명세 v2.6](doc/EMC_Spec.html) · [텍스트 명세](spec/spec.md) · [보드별 설계와 수량](hw/bench_r5/README.md)
- [시험 조건](test/README.md) · [PCB와 제조 파일 대조](test/r5_independent/README.md) · [문서와 조립 ZIP 재현](test/documents.md)
- [작업 상태](ai/STATE.md) · [설계 판단 기준](AGENTS.md) · [설계 이력](design/design.md)

화면용 명세가 요구사항 원본이다. 사용자 승인 후 명세를 변경할 때만 `python tools/sync_bench_docs.py`로 텍스트 명세와 사용 절차서의 공통 기준을 갱신한다. `--check`는 파일을 바꾸지 않고 대조한다. 작업 파일은 `temp/`에 두고 `ai/ref/`는 비공개로 유지한다.
