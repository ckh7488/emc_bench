# R5 문서와 설계 파일 검증

**2026-12-15 · 명세 v2.6 · 시제품 견적 요청 7종 8장, 위탁 실장 175곳**　[문서 목록](../doc/index.html) · [한눈에 보기](../hw/bench_r5/EMC_13_R5.html) · [보드별 설계와 수량](../hw/bench_r5/README.md)

**실물 확인은 정격 시험 부하에서 시작한다.** [현행 시험 조건](README.md)에서 실측과 계산을 구분한다.

## 자료가 다를 때 확인할 원본

| 확인할 내용 | 기준 자료 | 적용 범위 |
|---|---|---|
| 사용자 요구사항 | [EMC Spec](../doc/EMC_Spec.html) | [텍스트 명세](../spec/spec.md)는 자동 생성한다. [지도](../doc/EMC_Map.html)에는 공통 기준·기준 제품과 ISN 목표 표를 동기화한다. |
| 보드와 수량 | [현행 CAD 검사표](../hw/bench_r5/CAD_checks.csv) · [견적 수량표](../hw/bench_r5/quote/scope.csv) | 수량표와 PCB 해시·수량이 일치하는 7종이다. 01 M2.4, 02 R1.2 두 종류, 05 M4.2 두 장, 07~09 R2 |
| 위탁 실장 | [외주 PCB·SMT](../output/r5/외주_PCB_SMT_010205.zip) · [JLC 전용](../output/r5/JLC_PCB_070809.zip) · [ZIP과 기판 대조](../ai/work/R5_PCB_USAGE_REVIEW.md) | 01 단품은 69곳, 02 패널은 82곳(32+50), 05 패널은 24곳(12+12)이다. 외주 ZIP의 SMT BOM과 좌표를 각각 한 번만 적용한다. |
| 구매와 조립 | [업체 조달표](../output/r5/EMC_R5_BOM.xlsx) · [사내 조립 ZIP](../output/r5/EMC_R5_Assembly_8.zip) | 262곳에서 위탁 175곳, 수작업 87곳을 대조한다. 업체 조달 85품번 중 SMT는 57품번, 별도 납품은 29품번이다. 공통 품번은 수량을 나눠 배정한다. |
| 품번별 계산 | [제조사 자료와 적용 범위](../hw/bench_r5/quote/models.md) · [결과](../hw/bench_r5/quote/model_results.csv) | 현행 7종 50행이다. [이전 13장 구성의 검사·계산](../hw/bench_r5/quote/archive/README.md)은 따로 보관한다. 이 표의 공칭값과 공차·과도 계산을 구분한다. |
| 시험과 결과 | [입력 조건](cases_r5.csv) · [결과 목록](results_r5.csv) · [별도 M2.3 비교](../hw/bench_r5/lisn/M23/ROBUSTNESS.md) | 입력 2,374행과 원본의 지정 행·열을 대조하고, 현행과 이전 CAD 검사표를 포함한 결과표 87개의 행 수와 SHA-256을 확인했다. M2.3 계산은 두 목록과 별도로 관리한다. |

01 M2.4는 C14·C15 각 5.6 pF를 달고 고정 감쇠를 05 M4.2로 옮겼다. 05A·B 모두 R3·R5 68.1 Ω, R4 154 Ω이다. 02 R1.2 두 판은 SW1에 Ø1.90 mm 홀을 쓴다.

## 절차서와 PCB 대조

[변경 전 회로 검토 이력](R5_PROCEDURE_REVIEW.md)에는 01 U1·C7 수정 후 7곳의 Gerber 간격, 사용하지 않는 전원 단자의 병렬 연결, 수제 코일 네 개와 표시 점퍼, 02 실드·권선, 05 보호 조건을 정리했다. [절차 대조 검사](check_r5_walkthrough.py)는 KiCad의 패드 연결과 실제 절차서의 선택표를 읽는다. 실물 접점이나 RF 성능을 측정하지 않는다.

### 계산 실행 방식

R5의 Windows 배치 계산은 [콘솔판 실행 코드](../hw/bench_r5/spice_batch.py)로 창을 띄우지 않는다. 01 M2.4의 전원과 부하 경사 72건은 변경 전후 결과 파일이 같았다. 05 M4.2의 S11·S21도 10,786점에서 저장값과 복소수 각 성분 차이가 10⁻¹⁰ 미만이다.

구판 01 M2.2a의 replay.py는 실행 방식만 바뀌어 해당 소스 해시를 갱신했다. 같은 ngspice 47 콘솔에서 변경 전후 코드로 구판 정현파 40건을 재생한 결과는 일치했다. 과거 저장표와 이번 계산 사이에는 최대 0.002351 dB 차이가 있어 과거 결과 파일은 원본 그대로 보존했다.

## 화면 확인

[MAP](../doc/EMC_Map.html)은 기판 → 와이어링 다이어그램 → 사용법 순서다. 기본 화면은 01 기판이다. 부품면과 사선 그림은 R5 PCB 사본을 KiCad 10으로 렌더한 결과다. 실장표의 SMT·HAND 위치만 보이고 원본에 모델이 없는 부품은 렌더용 사본에 식별용 외형을 붙인다. 실장 부품 목록에서 원본과 참고 모델을 구분한다. 치수·끼움·권선 경로나 실물 조립 상태를 판정하는 용도로 쓰지 않는다.

| 확인한 항목 | 결과 |
|---|---|
| 기판과 배선 | 8장 선택, 단자·핀 표시, LISN·ISN·동시 경로의 선 10개 클릭, 2쌍·4쌍과 바나나·단자대 변경 확인 |
| 사용법 | 320·384·1150 px에서 15개 사례, 본문 13쪽, 신호 주입 6단계와 배선 4개, 01 점퍼·08 부하 선택, 단자 확대, 기록지 저장·초기화 확인 |
| 그림 예시 | LISN 12단계, ISN 14단계, 코일 10단계. 단자 보기 31개와 보정 계산·R1.2 계산표 확인 |
| 기준과 파일 | 공통 기준 12개, 기준 제품 3개, 구매표 85품번·실장 262곳, 현행 ZIP 7종 8장 대조 |

## 다시 확인하기

저장소 최상위에서 실행한다. Python 3.10 이상과 NumPy, lxml이 필요하다. 화면 검사는 Playwright와 Chromium을 사용하며 기존 실행 파일은 환경 변수 CHROMIUM으로 지정할 수 있다. 제어 코드 검사는 C11을 지원하는 cc 또는 cl이 필요하다. Windows에서는 Visual Studio Developer PowerShell에서 실행할 수 있다.

```sh
python -B tools/sync_bench_docs.py --check
python -B hw/bench_r5/quote/simulate_parts.py --check
python -B test/check_r5.py
python -B test/check_r5_walkthrough.py
python -B test/check_ui.py
```

1. [명세 동기화](../tools/sync_bench_docs.py)는 목록과 reports.json, 명세 버전, 가견적 수량, 현행 문서의 내부 파일 경로와 생성 결과를 비교한다. 원본 수정 후 `python -B tools/sync_bench_docs.py`로 텍스트 명세와 지도의 공통 영역·R1.2 계산표를 갱신한다. 사용 단계의 설명과 그림, 보드별 조립 조건, 목록은 직접 맞춘다. 내장 원본 SVG 5개는 색상과 배경을 제외한 도형 좌표를 원본과 대조한다. 이 검사는 화면의 배치나 실제 제품의 치수를 보증하지 않는다.
2. [기존 PCB 검사 이력](R5_PROCEDURE_REVIEW.md)와 [현행 수작업 장착표](../hw/bench_r5/quote/assembly_check.csv)를 확인한다. 12~16의 설계·계산·검사 기록과 이전 ZIP은 보관 자료다.
3. [화면 검사](check_ui.py)는 오프라인으로 목록에서 현행 화면을 열고 320·384·1150 px에서 절차와 표시를 확인한다. 실제 장비와 통신하지 않는다.
   - 13장 52단계에서 준비물과 센서 입력 측정, 05 시험 부하·차단과 방전·검증 후 수신 결선 그림, 피크 선별표를 확인한다. 배선도 W4·W9는 05A·05B에서 P1·P2로 이어지는 수신 경로를 구분한다.
   - [02쪽 5단계](../doc/EMC_Map.html#guide/safe/5)는 [05 설명서의 전 구간 선별](../hw/bench_r5/limiter/README.md)을 따른다. 계산 예시, 음의 피크 우세, 125.699 mV와 125.700 mV 경계, 오차 누락·부호·입력 형식, 13쪽 저장·초기화를 검사한다. 기동 펄스도 전 구간 상한에 포함한다. 포착 누락과 미확인 오차는 보류한다. 수치 결과는 통전 승인으로 저장하지 않는다.
   - [v1.6.5 설정 화면](https://github.com/jankae/LibreVNA/blob/v1.6.5/Software/PC_Application/LibreVNA-GUI/preferencesdialog.ui#L721-L733)과 [설정 반영 코드](https://github.com/jankae/LibreVNA/blob/v1.6.5/Software/PC_Application/LibreVNA-GUI/preferences.cpp#L374-L379)에서 부록 A2의 항목을 확인했다. [v1.6.5 Windows 배포본](https://github.com/jankae/LibreVNA/releases/tag/v1.6.5)을 장비 없이 실행했다. Window → Preferences → Acquisition 오른쪽 Vector Network Analyzer 구역의 첫 체크박스가 Always create the stimulus signal at all ports였다. 확인 당시 체크되어 있었고, 자동 연결도 선택돼 있었다. 설정을 적용하지 않고 닫았다. 실제 포트 송신·보호는 측정하지 않았다.
   - 부록 A6 A의 무전원 VNA 시험은 두 포트를 번갈아 구동한다. [v1.6.5 포트 선택](https://github.com/jankae/LibreVNA/blob/v1.6.5/Software/PC_Application/LibreVNA-GUI/VNA/vna.cpp#L1865-L1884)과 [역방향 값 누락 시 0을 넣는 교정 코드](https://github.com/jankae/LibreVNA/blob/v1.6.5/Software/PC_Application/LibreVNA-GUI/Calibration/calibration.cpp#L344-L376)를 참조한다. 실제 사용 버전과 [Signal ID 처리](https://github.com/jankae/LibreVNA/blob/master/Software/VNA_embedded/Application/SpectrumAnalyzer.cpp#L338-L390)를 대조한다.
   - [05 M4.2 모델](../hw/bench_r5/limiter/RX_M42/RX4.lib)을 ngspice로 역방향 계산했다. 25 °C, 1 MHz, J2의 50 Ω 소스 가용 −20 dBm(10 µW), J1의 50 Ω 종단에서 −36.09 dBm(0.246 µW, 3.51 mV RMS)이다. 이 소신호 결과는 실제 01·02 부하나 기동·종료의 보호 성능을 보증하지 않는다.

### 인쇄본 갱신

[화면과 인쇄의 공통 원본](../doc/EMC_Map.html)에서 `const desk`에 작업 순서와 그림을 둔다. [인쇄 도구](../tools/print_r5.py)는 Playwright의 Chromium으로 같은 HTML을 열어 [A4 절차서와 빈 기록지](../output/pdf/EMC_R5_Procedure.pdf)를 만든다. 화면을 수정한 뒤 저장소 루트에서 `python -B tools/print_r5.py`를 실행한다. 다른 곳에 시험 출력하려면 마지막 인수로 PDF 경로를 준다.

인쇄본은 본문 13쪽과 알려진 신호 검증 부록 A 6쪽으로 구성한다. 첫 장의 작업 4개는 04·06·08·10쪽으로 이동한다. 01·03쪽에서 A1 준비물, A2 무전원 점검, A3 전원선, A4 이더넷으로 바로 갈 수 있다. 한글과 단자 표시, 쪽 번호, 마지막 기록지의 빈칸을 확인한다. 기록지의 텍스트 저장은 작업 조건 요약용이다. [측정 데이터 형식 제안](../doc/measurement-data-format.md)과 주파수별 원본은 별도로 관리한다.

가견적 파일이나 계산표가 바뀌면 해당 원본에서 변경 이유와 새 결과를 먼저 확인한다. [PCB 대조 기록](../ai/work/R5_PCB_USAGE_REVIEW.md)과 결과 목록의 검증값은 대조를 마친 파일에 맞춰 갱신한다.

## 제작 자료 갱신

### 알려진 신호 검증 부록 A

[화면 부록](../doc/known-signal-check.html)은 추가 PCB 없이 사용하는 LISN·ISN 시험 지그, 부품 수량, 단자 연결과 입력 조건을 설명한다. [부록 PDF](../output/pdf/EMC_Known_Signal_Check.pdf)는 6쪽이며 `tools/print_r5.py`가 본문 뒤에 붙인다. 일반 화면의 본문 인쇄와 다운로드하는 본문+부록 PDF를 구분한다.

- `python -B tools/known_signal_check.py --check`: 기존 M2.4 무바이어스 근사·R1.2 WE4·M4.2 모델의 41개 명목값, 입력 파일 해시와 HTML 표를 대조한다. 실측·보호 승인·새 합격선을 만들지 않는다.
- `python -B tools/print_known_signal_check.py`: 부록만 출력한다. 여섯 페이지의 넘침, 한글과 배선 표시를 확인한다.
- 배선 대조: 01 J2의 SUP_NEG↔NT1↔J5 GND, J4의 EUT_POS/EUT_NEG 및 02 J1의 ES 실드, J5의 GND 실드, 2P/4P 사용 핀을 실제 PCB 패드와 확인했다.
- 화면 확인: 320·1150 px에서 가로 넘침 없음과 기존 수신·보정 절차에서 부록으로 가는 링크를 확인했다. 기록지 CSV에는 실측값을 미리 채우지 않았다.

### 제조·조립 묶음

아래 명령은 저장소 루트에서 실행한다. 바뀐 원본에 해당하는 단계부터 진행한다.

1. 기판이나 실장표가 바뀌면 KiCad 10과 Python의 `sexpdata`로 `python hw/bench_r5/check_projects.py`, `python hw/bench_r5/quote/build.py` 순으로 다시 만든다. 위탁 BOM, 좌표, 페이스트와 실제 제조층을 대조한다. 수량표만 갱신할 때는 `python hw/bench_r5/quote/bom.py`를 쓴다. 기판 그림은 KiCad 10의 3D 모델 라이브러리와 Python의 `numpy`, `Pillow`, `sexpdata`가 설치된 상태에서 `python tools/map_assembly.py`로 갱신한다. `--check`로 PCB 해시, 실장 위치와 14장의 그림을 대조한다.
2. `python hw/bench_r5/quote/bom.py --check`로 정격·수량·위치와 견적 ZIP을 검사한다. 외주 엑셀은 BOM 한 시트에서 SMT·별도 납품 수량을 확인한다. 사내 조립용 assembly_detail.xlsx는 전체 조달, 별도 납품, 기판 대조 세 시트를 확인한다. 기구 도면과 품번 없는 사내 준비물은 조립 ZIP에만 넣는다. 단품 설계나 실장표 변경 시 해당 패널을 `python tools/panel_02.py` 또는 `python tools/panel_05.py`로 갱신한다. 외주 ZIP을 갱신하려면 엑셀 수식을 재계산하고 저장한 뒤 `python tools/order_r5.py`를 실행한다. `python tools/order_r5.py --check`는 동봉한 엑셀, 수량, 포장 명세, 제조 파일과 JLC 기판 분리를 검산한다.
3. 구매 품번이나 모델이 바뀐 경우 [계산 재현 방법](../hw/bench_r5/quote/models.md#재현)에 따라 해당 모델의 유효 범위를 확인한다. 표의 단독·직결 기준을 구분한다.
4. `python tools/print_r5.py`로 화면과 같은 인쇄본을 만든다. `python tools/package_r5.py`로 [조립 ZIP](../output/r5/EMC_R5_Assembly_8.zip)을 갱신한다. `python tools/package_r5.py --check`는 구매표의 저장된 수량과 ZIP 안의 최신 절차서·도면·조립표를 대조한다.
5. `python tools/sync_bench_docs.py --check`와 `python test/check_ui.py`로 링크와 화면을 확인한다. 동기화 검사는 lxml, 화면 검사와 PDF 출력은 Playwright 및 Chromium을 사용한다.
