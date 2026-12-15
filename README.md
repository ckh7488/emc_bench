# EMC 사전시험 벤치

**R5 시제품은 7종 8장으로 구성한다.** 전원선 LISN과 비PoE 이더넷 ISN의 잡음을 측정한다. 2026-12-15에 [BMS 테스트 보드 견적 자료](output/r5/BMS_테스트_보드_견적자료.zip)를 발송했다. 업체의 공정·수급 확인과 실물 검증이 남았다.

[문서 목록](doc/index.html) · [R5 구성](hw/bench_r5/EMC_13_R5.html) · [사용 절차서](doc/EMC_Map.html) · [A4 인쇄본·부록](output/pdf/EMC_R5_Procedure.pdf)

## 한 세트 제작

| 순서 | 열 파일 | 사용 방법 |
|---|---|---|
| 1. 업체 견적 | [발송한 ZIP](output/r5/BMS_테스트_보드_견적자료.zip) · [제작 조건](hw/bench_r5/quote/README.md) | 업체가 01 단품, 02 패널, 05 패널 각 1장에 총 175곳을 실장한다. 02와 05를 각각 두 장으로 분리해 총 5장을 납품한다. BOM 전량을 조달하고 별도 납품분은 품번별로 동봉한다. |
| 2. JLC 기판 | [JLC PCB ZIP](output/r5/JLC_PCB_070809.zip) | 발주처는 07·08·09 빈 기판만 주문한다. 압축을 풀고 세 종류의 PCB.zip을 각각 업로드한다. 한 세트에는 각 1장을 사용한다. |
| 3. 조립 | [사내 조립 ZIP](output/r5/EMC_R5_Assembly_8.zip) · [수작업 87곳](hw/bench_r5/quote/assembly_check.csv) | 위치별로 대조한다. 01의 공심 코일 4개는 직접 감아 09에서 확인하고 02는 각 기판의 권선표를 쓴다. |
| 4. 첫 시험 | [기판별 검사](test/README.md) · [인쇄본](output/pdf/EMC_R5_Procedure.pdf) | 05 J2를 정격 50 Ω 시험 부하 하나로 종단한다. 보호와 감도, USB 전원과 접지 경로를 확인한 조건에서만 실제 VNA와 PC를 연결한다. |

업체가 조달할 수 있는 케이블·선재 등도 구매 대상이다. [업체 조달 BOM](output/r5/EMC_R5_BOM.xlsx)은 **부품 85품번과 도체 Ø0.90 mm 에나멜 동선 10 m** 기준이다. 기존 발송본에서 선재만 4 m에서 총 10 m로 늘렸다. 02의 RJ45 잭은 4개, 08용은 1개를 주문한다. [사내 준비 목록](hw/bench_r5/quote/ASSEMBLY.md)에 권선·체결·시험 자재를 구분했다. 57품번은 SMT, 29품번은 별도 납품이며 RC1206FR-0749R9L은 01 실장 4개와 08 동봉 1개를 합쳐 5개다. 100 Ω은 09용 2개와 시험선용 5개를 합쳐 7개다. [신호 주입 검증](doc/EMC_Map.html#verify/lisn/1)은 무전원 배선을 사용한다. 선재 외 여분과 판매 최소 단위는 포함하지 않았다. [구매 품번 계산](hw/bench_r5/quote/models.md)은 부품 데이터에 따른 예상값이다. 조립 후 [실제 경로](test/README.md)의 보정값을 따로 기록한다.

## 측정 경로

| 대상 | 첫 시험에서의 연결 | 주의점 |
|---|---|---|
| 전원선 | 01 LISN M2.4 J5 → 05A J1 | 5 µH와 50 µH에서 두 선을 각각 확인한다. [센서 직결 기준](hw/bench_r5/lisn/comparison/SENSOR.md) · [상용기 비교](hw/bench_r5/lisn/comparison/README.md) |
| 이더넷 | 02 ISN R1.2 2쌍 또는 4쌍 J10 → 05B J1 | 비PoE 전용. 0.15~30 MHz 필수, 30 MHz 초과~80 MHz 참고 |

05A와 05B는 같은 무전원 리미터 M4.2 두 장이다. 05A에는 01 J5, 05B에는 선택한 02 J10을 연결한다.

## 작업대에서 보는 순서

[MAP](doc/EMC_Map.html)은 **기판 → 와이어링 다이어그램 → 사용법** 순서다. 부품이 표시된 기판에서 단자를 고르고, 배선의 선을 눌러 양쪽 단자와 핀을 확인한다.

[첫 연결과 보호](doc/EMC_Map.html#guide/safe)에서 시험 부하로 확인할 사항을 읽고 [경로별 보정](doc/EMC_Map.html#guide/receive)을 확인한다. 기판 그림을 누르면 단자가 확대된다. 아래 쪽 번호는 A4 인쇄본과 같다.

| 작업 | 쪽 | 바로 열기 |
|---|---|---|
| 01 전원선 | 04~05 | [전원과 센서](doc/EMC_Map.html#guide/lisn) · [링크와 RF 점퍼표](doc/EMC_Map.html#guide/switch) |
| 02 비PoE 이더넷 | 06~07 | [2쌍·4쌍과 SW1](doc/EMC_Map.html#guide/isn) · [RJ45 핀과 실드](doc/EMC_Map.html#guide/cable) |
| 07~09 무전원 지그 | 08~10 | [08 기준 부하](doc/EMC_Map.html#guide/osl) · [07 변환 방향](doc/EMC_Map.html#guide/lpad) · [09 코일](doc/EMC_Map.html#guide/coil) |

[결과 판정](doc/EMC_Map.html#guide/result)과 [이상 대응·종료](doc/EMC_Map.html#guide/end)를 확인하고 [기록지](doc/EMC_Map.html#guide/record)를 조건별로 저장한다. 입력은 새로고침하면 지워진다. 화면은 실제 기판을 제어하지 않는다.

## 설계와 검증 자료

- [명세 v2.6](doc/EMC_Spec.html) · [텍스트 명세](spec/spec.md) · [보드별 설계와 수량](hw/bench_r5/README.md)
- [시험 조건](test/README.md) · [PCB와 제조 파일 대조 이력](test/r5_independent/README.md) · [문서와 조립 ZIP 재현](test/documents.md)
- [작업 상태](ai/STATE.md) · [설계 판단 기준](AGENTS.md) · [설계 이력](design/design.md)

화면용 명세가 요구사항 원본이다. 사용자 승인 후 명세를 변경할 때만 `python tools/sync_bench_docs.py`로 텍스트 명세와 사용 절차서의 공통 기준을 갱신한다. `--check`는 파일을 바꾸지 않고 대조한다. 작업 파일은 `temp/`에 두고 `ai/ref/`는 비공개로 유지한다.
