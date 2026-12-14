# EMC 벤치

**R5 · 2026-12-14 · 명세 v2.6 · COMB 제외 12종 13장 모두 시제품 제작 권고**

[제작 판단·업체 확인 사항](hw/bench_r5/quote/README.md) · [업체용 가견적 ZIP · 위탁 실장 269곳](hw/bench_r5/quote/EMC_RFQ_13.zip) · [자체 조립 구매표](hw/bench_r5/quote/hand_order.csv) · [수작업 94곳 체크시트](test/r5_independent/assembly_check.csv)

[절차별 최종 검토](test/R5_PROCEDURE_REVIEW.md) · [R5 사용 절차서](doc/EMC_Map.html) · [인쇄본 PDF](output/pdf/EMC_R5_Procedure.pdf) · [문서 목록](doc/index.html) · [한눈에 보기](hw/bench_r5/EMC_13_R5.html) · [보드별 설계와 수량](hw/bench_r5/README.md) · [검증 현황](test/README.md)

전원선과 비PoE 이더넷의 잡음을 비교하고 근접장 프로브로 발생 위치를 찾는 사내 사전시험 벤치다. **발주·제작은 진행하지 않았다. 보호 검증 전까지 실제 VNA와 PC를 연결하지 않는다.** 이전 판넬의 제작 승인은 R5에 적용되지 않는다.

| 대상 | 가견적 기준 수신 경로 | 확인할 점 |
|---|---|---|
| 전원선 | 01 LISN M2.4 J5 → 05A | C14·15 각 5.6 pF. [상용기 비교](hw/bench_r5/lisn/comparison/README.md) · [센서 직결 기준 측정](hw/bench_r5/lisn/comparison/SENSOR.md) |
| 이더넷 | 02 ISN R1.2 2쌍 또는 4쌍 J10 → 05B | 비PoE 전용. 0.15~30 MHz 필수, 30 MHz 초과~80 MHz 참고 |
| 근접장 | 12~15 R3 중 하나 → 16 R5.4 J2 → J3 → 05A | 기동 시 우회. 30 MHz~1 GHz에서 위치와 변화량을 비교한다. |

05A와 05B는 같은 무전원 리미터 M4.2 두 장이다. 05A J1에는 01 J5와 16 J3 중 하나만 연결한다. 16은 증폭·우회·무전원 모두 05A를 거친다. 적색 LED는 전원·바이어스 이상을 알리며 RF 과입력을 감지하지 않는다.

**제작 기준**　01 M2.4는 C14·C15 각 5.6 pF를 달고 고정 감쇠를 05 M4.2로 옮겼다. 05A·B 모두 R3·R5 68.1 Ω, R4 154 Ω이다. 02 R1.2 두 판은 SW1에 Ø1.90 mm 홀을 쓴다. 16 R5.4는 전원 피드백을 포함해 94곳을 위탁한다. [초도 검사와 조정](test/R5_PROCEDURE_REVIEW.md)에서 확인한 항목과 남은 실측을 구분한다.

## 작업대에서 보는 순서

[첫 연결과 보호](doc/EMC_Map.html#guide/safe)에서 시험 부하로 확인할 사항을 읽고 [경로별 보정](doc/EMC_Map.html#guide/receive)을 확인한다. 기판 그림을 누르면 단자가 확대된다. 아래 쪽 번호는 A4 인쇄본과 같다.

| 작업 | 쪽 | 바로 열기 |
|---|---|---|
| 01 전원선 | 04~05 | [전원과 센서](doc/EMC_Map.html#guide/lisn) · [링크와 RF 점퍼표](doc/EMC_Map.html#guide/switch) |
| 02 비PoE 이더넷 | 06~07 | [2쌍·4쌍과 SW1](doc/EMC_Map.html#guide/isn) · [단자대와 실드 핀](doc/EMC_Map.html#guide/cable) |
| 12~16 근접장 | 08~09 | [프로브 위치 재현](doc/EMC_Map.html#guide/probe) · [우회와 증폭](doc/EMC_Map.html#guide/amp) |
| 07~09 무전원 지그 | 10~12 | [08 기준 부하](doc/EMC_Map.html#guide/osl) · [07 변환 방향](doc/EMC_Map.html#guide/lpad) · [09 코일](doc/EMC_Map.html#guide/coil) |

[결과 판정](doc/EMC_Map.html#guide/result)과 [이상 대응·종료](doc/EMC_Map.html#guide/end)를 확인하고 [기록지](doc/EMC_Map.html#guide/record)를 조건별로 저장한다. 입력은 새로고침하면 지워진다. 화면은 실제 기판을 제어하지 않는다.

## 검토 순서

1. [화면용 명세 v2.6](doc/EMC_Spec.html)와 [R5 사용 절차서](doc/EMC_Map.html)을 같은 폴더에 두고 연다. [텍스트 명세](spec/spec.md)는 화면용 명세에서 만든다. 상용기와는 05 앞에서 같은 조건으로 비교하고, 실제 감도와 보호는 케이블과 05를 포함해 확인한다.
2. [시험 조건](test/README.md)과 [입력 목록](test/cases_r5.csv)에서 실제 사용과 가상 고장을 구분한다. 05 J2에 독립 정격 50 Ω 시험 부하를 두고 정상 운전, 기동·정지, 부하 급변과 증폭·우회 전환을 검증한다. PC의 USB 전원과 접지 경로는 별도로 확인한다.
3. [조립 범위](hw/bench_r5/quote/README.md)와 [가견적 요청문](hw/bench_r5/quote/RFQ.md)을 [가견적 ZIP](hw/bench_r5/quote/EMC_RFQ_13.zip)과 대조한다. 업체 공정과 부품 수급을 확인한 뒤 발주를 판단한다.

## 자료 관리

[현재 상태](ai/STATE.md) · [작업 기준](ai/TASKS.md) · [설계와 검증](design/design.md) · [문서 검증 방법](test/documents.md)

- 화면용 명세가 요구사항 원본이다. 합의한 변경은 원본에 반영하고 `python tools/sync_bench_docs.py`로 텍스트 명세와 결선도의 공통 기준·ISN 목표 표를 맞춘다. `--check`는 변경 없이 확인한다.
- R5 실물 후보는 [hw/bench_r5](hw/bench_r5/)에 모았다. 과거 보드, 공통 제어기, 판넬과 승인 기록은 이력 확인용이다. [ISN M1·M9 비교](sim/isn_80/README.md)와 [비교 조건](design/ISN_Target.json)을 R1.2의 실측값으로 사용하지 않는다.
- `python tools/sync_bench_docs.py --zip temp/EMC_ISN_Handoff.zip`은 기존 ISN 비교 자료와 사용자 문서를 묶는다. R5 전체 설계는 이 저장소의 현재 버전을 사용한다.
- 임시 작업은 `temp/`에서 한다. `ai/ref/`는 비공개로 유지한다. 원본 제조사 모델을 확보하는 방법은 [기존 모델 안내](sim/isn_m9/README.md)에 있다.
