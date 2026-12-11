STATUS: done

# Task H2-CTRL: 공용 2층 60 × 45 mm USB 제어 보드 (`CTRL_COMMON` = `CTRL_1` / `CTRL_2`, 16핀 `J_CTRL`)

- 작성일: 2026-12-11
- 기준 문서: [spec.md](../../spec/spec.md) (`U1–U4`), [STATE.md](../STATE.md) (`R1` + `R2` 2×8 16핀 `J_CTRL` 계약), [design.md](../../design/design.md), [G2.md](G2.md), [G3.md](G3.md), [G4.md](G4.md), [bom_v2.csv](../bom_v2.csv)
- 산출물: [ctrl_common.kicad_pro](../../hw/ctrl/ctrl_common/ctrl_common.kicad_pro), [ctrl_common.kicad_sch](../../hw/ctrl/ctrl_common/ctrl_common.kicad_sch), [ctrl_common.kicad_pcb](../../hw/ctrl/ctrl_common/ctrl_common.kicad_pcb), [ctrl_common.net.xml](../../hw/ctrl/ctrl_common/ctrl_common.net.xml), [ctrl_local.kicad_sym](../../hw/ctrl/ctrl_common/ctrl_local.kicad_sym), [ctrl_local.pretty/](../../hw/ctrl/ctrl_local.pretty/)

---

## 결과 요약

1. **Panel 2 외주 실장용 공용 제어 보드 `CTRL_COMMON` (`60.00 × 45.00 mm`, 2층 FR-4 1.6 mm) 설계 및 배선 완료.** 동일 PCB/PCBA 모델 1종으로 **`CTRL_1` (LISN R2 제어)** 및 **`CTRL_2` (통합 `ISN_T8` 제어)** 2매에 공통 적용한다.
2. **100% 수납땜 패키지 규칙 준수 (`0402 / 0603 / 0805 / QFN / BGA / CSP = 0건`).** `STM32F072CBT6` (`LQFP-48`), `TBD62003AFWG-EL` (`SOIC-16`), `AP2112K-3.3TRG1` (`SOT-23-5`), `USBLC6-2SC6` (`SOT-23-6`), `DLW31SN900SQ2L` (1206 4핀 CM 초크), `FBMH3216HM221NT` ×2 (1206 페라이트 비드), 전량 1206 저항/커패시터/LED, `USB4105-GF-A` (16핀 SMT + 4 THT 앵커), `PTS645SM43SMTR92` (6×6 mm SMD DFU 버튼), 2.54 mm THT 헤더 3종(`J_CTRL` 2×8, `J_SWD` 1×4, `J_SPARE` 1×6)으로 구성했다.
3. **KiCad 10.0.0 CLI 독립 검증 100% 통과 (`0 / 0 / 0 / 0`):**
   - **ERC (`sch erc --exit-code-violations`):** 오류 **0**, 경고 **0** (exit 0)
   - **DRC (`pcb drc --refill-zones --save-board --schematic-parity --exit-code-violations`):** 오류 **0**, 경고 **0**, 미연결 **0**, 회로도–PCB 패리티 문제 **0** (exit 0), `.lck` 파일 **0건**
   - **PCB 물리 사양:** 정확히 `60.00 × 45.00 mm`, 4모서리 M3 접지 홀 (`Ø3.2 mm` 드릴 / `Ø6.5 mm` GND 패드, 모서리 `4.5 mm` 중심), 전면 `B.Cu` 솔리드 GND 평면 + 능동/디커플링 SMD→B.Cu GND 비아 **38개**(부유 비아 0개; `C16` 전용 `0.3/0.6 mm` GND 비아 포함), 총 `1,553` 트랙 세그먼트 / `136` 비아, USB 차동쌍 매칭 길이 `/USB_DM = 5.329 mm` vs `/USB_DP = 5.085 mm` (`L1→U1` 비아 0개, Δ = `0.244 mm`; 커넥터 포함 총합 `16.367 mm` vs `16.638 mm`, Δ = `0.271 mm`).
   - **실크스크린:** `B.SilkS`에 `"CTRL_COMMON Rev1 60x45"`, `"CTRL_1(LISN) / CTRL_2(ISN)"`, `"J_CTRL 2x8 R2 | 5V VBUS / 3V3 / RLY1-7 / ADC"` 표기, `F.SilkS`에 `"DFU"`, `"J_CTRL"`, `"SWD"`, `"SPARE"`, `"PWR"`, `"STAT"` 배치(동박/솔더마스크 겹침 0건).
   - **첫 제작 기본 검사 및 최종 보강 (A1/A2 + §2/§4 완료, [H2_ctrl_vcheck.md](H2_ctrl_vcheck.md)):** `U1`(48핀)·`U2`(16핀 역순 `I1↔O1..I7↔O7`)·`J1`(16핀+4SH, 독립 5.1 kΩ `CC1/CC2`)·`U4`(5핀)·`U3`(6핀)·`D1/D2`(패드 1=K, 2=A)·`L1`·`SW1` 전 핀 3중 교차 검증 **불일치 0건**; `J2`를 키잉 박스 헤더 **`61201621621` (`732-2095-ND`, `Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical`)**로 교체(`C2/D2/R9/C13` 미세 이동, 코트야드 겹침 0건, `H2/H4` M3 나사머리 이격 `1.25 / 1.27 mm ≥ 1.2 mm`, 3-보드 16/16핀 직결 1:1 일치); ST `USBLC6-2SC6` 데이터시트 권장 회로에 따라 **`U3` 핀 5 (`/VBUS_RAW`) 직인접 `C16` (`100 nF / 50 V 1206 X7R`, `C1206C104K5RACTU`, `BOM-67`)** 및 전용 `0.3/0.6 mm` GND 비아(`C16.2` 패드 끝 `0.55 mm ≤ 1.0 mm`) 추가 반영(`J1` VBUS 패드 끝 `2.31 mm ≤ 5.0 mm`로 V-Check 항목 4a `/VBUS_RAW` **`통과` 승격**, `J2.3` `/+3V3`은 수신측 LISN U2 인접 100 nF 존재·CTRL_2 NC·정적 DC 2.8–4.0 mA로 조치 불필요); V-Check 항목 6 **PASS**, 지연/보류 문구 0건, `--check-signoff` **exit 0**.
4. **USB 500 mA VBUS 전류 예산 양 보드 모두 PASS ([verify_ctrl_vbus.py](../../temp/H2-CTRL/verify_ctrl_vbus.py)):**
   - **`CTRL_1` (LISN R2):** 열거 전/기본 `30.18 mA` 공칭 / `36.00 mA` 최악 (< 100 mA), 최악 유효 모드(`5 µH + −선`, `RLY_1+5+6`) **`260.46 mA` 공칭 / `304.66 mA` 최악** (여유 `195.34 mA`), **7개 전 코일 동시 여자 고장 조건**에서도 **`316.64 mA` 공칭 / `370.21 mA` 최악** (< 500 mA, 여유 `129.79 mA`) → **PASS**.
   - **`CTRL_2` (통합 `ISN_T8`):** 열거 전/기본 `27.38 mA` 공칭 / `32.00 mA` 최악 (< 100 mA), 최악 유효 모드(`4쌍 + 실드`, `RLY_1+2+3`) **`181.93 mA` 공칭 / `212.31 mA` 최악** (여유 `287.69 mA`; G4 보수적 LED 10/15 mA 기준 환산 시 `188.93 / 223.31 mA`) → **PASS**.

---

## STM32F072 핀맵 및 16핀 J_CTRL 계약

### 1) `STM32F072CBT6` (LQFP-48, `U1`) 전체 핀 할당 (충돌 0건)

| 기능 블록 | STM32 핀 | 핀 번호 | 네트명 | 연결 대상 및 보호/필터 소자 |
|---|---|---:|---|---|
| **USB FS (크리스털리스, U1)** | `PA11` | 32 | `/USB_DM` | `L1.4` (`DLW31SN900SQ2L`) ← `U3.6/1` (`USBLC6-2SC6`) ← `J1.A7/B7` |
| | `PA12` | 33 | `/USB_DP` | `L1.3` (`DLW31SN900SQ2L`) ← `U3.4/3` (`USBLC6-2SC6`) ← `J1.A6/B6` |
| **SWD 디버그 (`J3`)** | `PA13` | 34 | `/SWDIO` | `J3.2` (`J_SWD`, 1×4 2.54 mm: `1:+3V3, 2:SWDIO, 3:SWCLK, 4:GND`) |
| | `PA14` | 37 | `/SWCLK` | `J3.3` (`J_SWD`) |
| **리셋 & DFU 부트 (U1)** | `NRST` | 7 | `/NRST` | `R5` (`10 kΩ` → `+3V3`) + `C11` (`100 nF` → `GND`) |
| | `BOOT0` | 44 | `/BOOT0` | `R7` (`10 kΩ` → `GND`, 평상시 Flash 부트) + `R6` (`1 kΩ`) ← `SW1` (`PTS645SM43SMTR92` DFU 버튼 → `+3V3`, 누름 시 `3.00 V` ROM DFU) |
| **상태 LED** | `PB2` | 20 | `/STAT_LED_DRV` | `R9` (`1 kΩ`) → `D2` (`STAT_LED`, 활성 HIGH ~1.3 mA; `PC13` 3 mA VBAT 스위치 제한 회피) |
| **LISN 아날로그 계측 (`J2` 9–12)** | `PA0` (`ADC_IN0`) | 10 | `/ADC_V` | `J2.9` + `C12` (`100 nF` 1206 RC 필터 → `GND`) |
| | `PA1` (`ADC_IN1`) | 11 | `/ADC_I` | `J2.10` + `C13` (`100 nF` → `GND`) |
| | `PA2` (`ADC_IN2`) | 12 | `/ADC_T1` | `J2.11` + `C14` (`100 nF` → `GND`) |
| | `PA3` (`ADC_IN3`) | 13 | `/ADC_T2` | `J2.12` + `C15` (`100 nF` → `GND`) |
| **예비 ADC/GPIO 헤더 (`J4`)** | `PA4..PA7` (`ADC_IN4..7`, `SPI1`, `DAC`) | 14–17 | `/SPARE_PA4..7` | `J4.3..6` (`J_SPARE`, 1×6 2.54 mm: `1:+3V3, 2:GND, 3:PA4, 4:PA5, 5:PA6, 6:PA7`) |
| **7채널 릴레이 싱크 구동 (`U2` `TBD62003AFWG-EL`, U4)** | `PB0` | 18 | `/DRV_IN1` | `U2.1` (`I1`) + `R10` (`10 kΩ` 풀다운) → `U2.16` (`O1` = `/RLY_1` → `J2.5`) |
| | `PB1` | 19 | `/DRV_IN2` | `U2.2` (`I2`) + `R11` (`10 kΩ` 풀다운) → `U2.15` (`O2` = `/RLY_2` → `J2.6`) |
| | `PB3` | 39 | `/DRV_IN3` | `U2.3` (`I3`) + `R12` (`10 kΩ` 풀다운) → `U2.14` (`O3` = `/RLY_3` → `J2.7`) |
| | `PB4` | 40 | `/DRV_IN4` | `U2.4` (`I4`) + `R13` (`10 kΩ` 풀다운) → `U2.13` (`O4` = `/RLY_4` → `J2.8`) |
| | `PB5` | 41 | `/DRV_IN5` | `U2.5` (`I5`) + `R14` (`10 kΩ` 풀다운) → `U2.12` (`O5` = `/RLY_5` → `J2.13`) |
| | `PB6` | 42 | `/DRV_IN6` | `U2.6` (`I6`) + `R15` (`10 kΩ` 풀다운) → `U2.11` (`O6` = `/RLY_6` → `J2.14`) |
| | `PB7` | 43 | `/DRV_IN7` | `U2.7` (`I7`) + `R16` (`10 kΩ` 풀다운) → `U2.10` (`O7` = `/RLY_7` → `J2.16`) |
| **전원 및 디커플링** | `VBAT, VDD, VDDIO2` | 1, 24, 36, 48 | `/+3V3` | `U4` (`AP2112K-3.3TRG1`, `C3=1 µF`, `C4=10 µF`, `R4=10 kΩ` EN 풀업) + `C5/C6/C7=100 nF`, `C9=4.7 µF` |
| | `VDDA` | 9 | `/+3V3_A` | `FB2` (`FBMH3216HM221NT` from `+3V3`) + `C8=100 nF`, `C10=1 µF` |
| | `VSSA, VSS` | 8, 23, 35, 47 | `GND` | 직하 내측 GND 비아 4개로 `B.Cu` 솔리드 접지면에 직결 |
| **미사용 핀 (17핀)** | `PC13–15, PF0–1, PA8–10, PA15, PB8–15` | — | `NC` | 회로도 명시적 `no_connect` 처리 (ERC 0건) |

> **Spec U4 안전 기본 상태 보장:** STM32F072(Cortex-M0)은 JTAG이 없어 `PB0, PB1, PB3–PB7` 전 채널이 리셋·DFU·USB 열거 전 상태에서 고임피던스 입력이며, 7개 채널 모두 외부 `10 kΩ` 1206 풀다운(`R10–R16`)이 `TBD62003` 입력을 `0 V`로 고정한다. 따라서 무전원·리셋·DFU·USB 단절 시 `O1–O7`이 전부 하이-Z(OFF)가 되어 연결된 모든 릴레이 코일이 확실히 소자된다. `U2.9` (`COM`)는 `+5V_VBUS`에 직결되어 내장 클램프 다이오드(`50 V / 400 mA`)가 역기전력을 흡수한다.

### 2) 동결된 2×8 (16핀, 2.54 mm) 키잉 박스 헤더 `J_CTRL` (`J2`, `61201621621` / `732-2095-ND`) 계약

| 핀 | 네트명 | `CTRL_1` (LISN R2) 용도 | `CTRL_2` (통합 `ISN_T8`) 용도 | 핀 | 네트명 | `CTRL_1` (LISN R2) 용도 | `CTRL_2` (통합 `ISN_T8`) 용도 |
|---:|---|---|---|---:|---|---|---|
| **1** | `/+5V_VBUS` | 릴레이 코일 +5 V 전원 | 릴레이 코일 +5 V 전원 | **2** | `GND` | 전원/신호 접지 | 전원/신호 접지 |
| **3** | `/+3V3` | `INA241A3` + NTC 풀업 3.3 V | 미사용 (NC) | **4** | `GND` | 전원/신호 접지 | 전원/신호 접지 |
| **5** | `/RLY_1` | `G2RL-1-E` ×2 (5/50 µH, OFF=50 µH) | `G6K-2F-RF` #1 (데이터/실드) | **6** | `/RLY_2` | `HF3_A` (CM 선택) | `G6K-2F-RF` #2 (데이터/실드) |
| **7** | `/RLY_3` | `HF3_B` (DM 선택) | `IM03GR` ×4 병렬 (4쌍/2쌍, OFF=2쌍) | **8** | `/RLY_4` | 예비 (`TBD62003` ch4) | 예비 (NC) |
| **9** | `/ADC_V` | 0–70 V 분압 (`PA0` + 100 nF) | 미사용 (NC) | **10** | `/ADC_I` | `INA241A3` 전류 (`PA1` + 100 nF) | 미사용 (NC) |
| **11** | `/ADC_T1` | NTC1 공심 코일 (`PA2` + 100 nF) | 미사용 (NC) | **12** | `/ADC_T2` | NTC2 45 µH 뱅크 (`PA3` + 100 nF) | 미사용 (NC) |
| **13** | `/RLY_5` | `LINE_MODE`: `K_LINE`(`G6K`) + `K_OUT`(`HF3`) 병렬 | 미사용 (NC) | **14** | `/RLY_6` | `PM_SEL`: `K_PM`(`G6K`, +/− 선택) | 미사용 (NC) |
| **15** | `GND` | 접지 | 접지 | **16** | `/RLY_7` | 예비 (`TBD62003` ch7) | 예비 (NC; 필요 시 ch3 병렬 확장 가능) |

---

## CTRL_1(LISN R2) 및 CTRL_2(ISN_T8) USB 500 mA 전류 예산

산출 스크립트: [verify_ctrl_vbus.py](../../temp/H2-CTRL/verify_ctrl_vbus.py) → 결과 JSON: [vbus_budget.json](../../temp/H2-CTRL/vbus_budget.json)

- **기준 파라미터:** `STM32F072CBT6` (`24.3 mA` typ / `27.9 mA` max @ 48 MHz USB FS), `AP2112K-3.3` (`0.08 / 0.10 mA`), `PWR_LED + STAT_LED` (`1 kΩ` ×2 → `3.0 / 4.0 mA`), `LISN_MAIN` `+3V3` 센서(`INA241A3` + NTC ×2 → `2.8 / 4.0 mA`). 코일 정격(±10% 저항): `G2RL-1-E DC5` (`62.5 Ω`, `80.0 mA`), `HF3 1462051-2` (`178 Ω`, `28.1 mA`), `G6K-2F-RF-DC5` (`237 Ω`, `21.1 mA`), `IM03GR` (`178 Ω`, `28.1 mA`).

| 보드 / 동작 시나리오 | 코일 부하 구성 | 공칭 5.00 V 합계 | 최악 5.25 V / −10% R | 저전압 4.50 V | USB 한도 대비 여유(WC) | 판정 |
|---|---|---:|---:|---:|---:|---|
| **`CTRL_1` 열거 전 / 기본 안전 (50 µH)** | 모든 코일 OFF | `30.18 mA` | **`36.00 mA`** | `30.18 mA` | `64.00 mA` (< 100 mA) | **PASS** |
| **`CTRL_2` 열거 전 / 기본 안전 (2쌍+데이터)** | 모든 코일 OFF | `27.38 mA` | **`32.00 mA`** | `27.38 mA` | `68.00 mA` (< 100 mA) | **PASS** |
| **`CTRL_1` LISN R2: 50 µH + CM** | `RLY_2` (1× HF3) | `58.27 mA` | `68.77 mA` | `55.46 mA` | `431.23 mA` | **PASS** |
| **`CTRL_1` LISN R2: 50 µH + −선** | `RLY_5+6` (2× G6K + 1× HF3) | `100.46 mA` | `118.00 mA` | `93.43 mA` | `382.00 mA` | **PASS** |
| **`CTRL_1` LISN R2: 5 µH + CM/DM** | `RLY_1+2/3` (2× G2RL + 1× HF3) | `218.27 mA` | `255.44 mA` | `199.46 mA` | `244.56 mA` | **PASS** |
| **`CTRL_1` LISN R2: 5 µH + +선** | `RLY_1+5` (2× G2RL + 1× G6K + 1× HF3) | `239.37 mA` | `280.05 mA` | `218.45 mA` | `219.95 mA` | **PASS** |
| **`CTRL_1` LISN R2: 최악 유효 모드 (`5 µH + −선`)** | `RLY_1+5+6` (2× G2RL + 2× G6K + 1× HF3) | **`260.46 mA`** | **`304.66 mA`** | `237.43 mA` | **`195.34 mA`** (60.9%) | **PASS** |
| **`CTRL_1` LISN R2: 고장 (전 7코일 동시 ON)** | `RLY_1+2+3+5+6` (2× G2RL + 3× HF3 + 2× G6K) | **`316.64 mA`** | **`370.21 mA`** | `288.00 mA` | **`129.79 mA`** (74.0%) | **PASS** |
| **`CTRL_2` 통합 `ISN_T8`: 4쌍 + 데이터** | `RLY_3` (4× IM03GR) | `139.74 mA` | `163.09 mA` | `128.50 mA` | `336.91 mA` | **PASS** |
| **`CTRL_2` 통합 `ISN_T8`: 2쌍 + 실드** | `RLY_1+2` (2× G6K) | `69.57 mA` | `81.23 mA` | `65.35 mA` | `418.77 mA` | **PASS** |
| **`CTRL_2` 통합 `ISN_T8`: 최악 유효 모드 (`4쌍 + 실드`)** | `RLY_1+2+3` (2× G6K + 4× IM03GR) | **`181.93 mA`** | **`212.31 mA`** | `166.48 mA` | **`287.69 mA`** (42.5%) | **PASS** |

- **`TBD62003AFWG-EL` 채널별 싱크 전류 및 `VBUS = 4.50 V` 마진 (전 채널 500 mA 정격 대비 ≤ 37.3%):**
  - `CTRL_1 RLY_1` (2× `G2RL`): `160.00 mA` nom / `186.67 mA` WC (`37.3%`, IC 손실 `113.2 mW`), `4.5 V` WC 코일전압 **`4.002 V`** vs 동작보증 `3.50 V` (**`+0.502 V` PASS**).
  - `CTRL_1 RLY_5` (`K_LINE` + `K_OUT`): `49.19 mA` nom / `57.38 mA` WC (`11.5%`, `10.7 mW`), `4.5 V` WC 코일전압 **`4.334 V`** vs `4.00 V` (**`+0.334 V` PASS**).
  - `CTRL_2 RLY_3` (4× `IM03GR`, 1채널 구동): `112.36 mA` nom / `131.09 mA` WC (`26.2%`, `55.8 mW`), `4.5 V` WC 코일전압 **`4.138 V`** vs `3.75 V` (**`+0.388 V` PASS**; 공용 7채널 독립 구조 유지를 위해 `RLY_3`/`RLY_7`을 분리했으며, 50 °C 고온 최악 조건 여유가 필요하면 `ISN_T8` 측/케이블에서 미사용 핀 16 `RLY_7`을 `RLY_3`과 병렬 연결해 G4의 2채널 병렬 구동(`+0.11 V @ 50 °C`)을 그대로 구현 가능).
  - `CTRL_2 RLY_1/2` (1× `G6K-RF`): `21.10 mA` nom / `24.61 mA` WC (`4.9%`, `2.0 mW`), `4.5 V` WC 코일전압 **`4.427 V`** vs `4.00 V` (**`+0.427 V` PASS**).

---

## KiCad 10.0 ERC/DRC 및 BOM 대조 결과

### 1) KiCad 10.0.0 CLI 검증 로그 요약

| 검증 항목 | 실행 명령 | 결과 | 근거 파일 |
|---|---|---|---|
| XML 넷리스트 추출 | `kicad-cli sch export netlist --format kicadxml` | **성공 (exit 0)** · 50풋프린트 / 63네트 (`C16` 포함) | [ctrl_common.net.xml](../../hw/ctrl/ctrl_common/ctrl_common.net.xml) |
| 회로도 ERC | `kicad-cli sch erc --format json --exit-code-violations` | **오류 0, 경고 0 (exit 0)** | [erc.json](../../temp/H2-CTRL-final/erc.json) |
| PCB DRC + 패리티 | `kicad-cli pcb drc --refill-zones --save-board --schematic-parity --format json --exit-code-violations` | **오류 0, 경고 0, 미연결 0, 패리티 0 (exit 0)** | [drc.json](../../temp/H2-CTRL-final/drc.json) |
| 자동 V-Check + Signoff | `python -B tools/vcheck.py` + `--check-signoff` | **항목 6 PASS, 표시 22/22 서명 완료 (exit 0)** · `/VBUS_RAW` `통과` 승격 (`C16.1` `2.31 mm`) | [H2_ctrl_vcheck.md](H2_ctrl_vcheck.md) |
| 넷리스트·패키지 자동 검증 | `python temp/H2-CTRL/verify_netlist.py` | **PASS** (금지 패키지 0건, 38핵심 네트·16핀 `J_CTRL` 일치) | [verify_netlist.py](../../temp/H2-CTRL/verify_netlist.py) |
| 잠금 파일(`.lck`) 정리 | `hw/ctrl/` 전체 검사 | **0건** | — |
| 전·후면 플롯 | `kicad-cli pcb export svg` | 생성 완료 | [front.svg](../../temp/H2-CTRL/ctrl_common_front.svg) · [back.svg](../../temp/H2-CTRL/ctrl_common_back.svg) |

### 2) `ai/bom_v2.csv` 대조표 (`CTRL_COMMON` 1매 및 `CTRL_1 + CTRL_2` 2매 합계)

| BOM ID | MPN | 값 / 용도 | 패키지 | 1매 | **2매 (`CTRL_1+2`)** | `bom_v2.csv` 대비 상태 |
|---|---|---|---|---:|---:|---|
| `BOM-14` | `STM32F072CBT6` | MCU (`U1`) | LQFP-48 | 1 | **2** | **정확히 일치** (`CTRL_1:1; CTRL_2:1`) |
| `BOM-15` | `TBD62003AFWG-EL` | 7채널 릴레이 드라이버 (`U2`) | SOIC-16 | 1 | **2** | **정확히 일치** (`CTRL_1:1; CTRL_2:1`) |
| `BOM-16` | `AP2112K-3.3TRG1` | 3.3 V 600 mA LDO (`U4`) | SOT-23-5 | 1 | **2** | **정확히 일치** (`CTRL_1:1; CTRL_2:1`) |
| `BOM-17` | `USBLC6-2SC6` | USB ESD 보호 (`U3`) | SOT-23-6 | 1 | **2** | **정확히 일치** (`CTRL_1:1; CTRL_2:1`) |
| `BOM-18` | `USB4105-GF-A` | USB-C 16P+4THT (`J1`) | USB-C | 1 | **2** | **정확히 일치** (`CTRL_1:1; CTRL_2:1`) |
| `BOM-19` | `DLW31SN900SQ2L` | USB CM 초크 90 Ω (`L1`) | 1206 4P | 1 | **2** | **정확히 일치** (`CTRL_1:1; CTRL_2:1`) |
| `BOM-20` | `FBMH3216HM221NT` | 페라이트 비드 4 A (`FB1, FB2`) | 1206 | 2 | **4** | **정확히 일치** (`CTRL_1:2; CTRL_2:2`) |
| `BOM-65` | `RC1206FR-07(0R/1K/5K1/10K)L` | `R1–R16` (0 Ω×1, 1 kΩ×3, 5.1 kΩ×2, 10 kΩ×10) | 1206 | 16 | **32** | **정산 필요 (P2-rev3):** 공용 여유분 행에 7채널 풀다운(`10 kΩ` ×14) 등 실수량 반영 권고 |
| `BOM-67` | 1206 MLCC (`100 nF`×11 [`C16` 포함], `1 µF`×2, `4.7 µF`×1, `10 µF`×2) + `LTST-C230` LED ×2 | `C1–C16`, `D1–D2` (`PWR_LED`, `STAT_LED`) | 1206 | 18 | **36** | **정산 필요 (P2-rev3):** 공용 여유분 행 실수량(`C16` `C1206C104K5RACTU` +2ea 포함) 반영 및 `C1/C4` 10 µF는 1206 풋프린트에 맞춰 1206 10 µF 16 V X7R(예: `CL31B106KBHNNNE`) 지정 권고 |
| `BOM-68` / `BOM-79` | **`61201621621`** (2×8 키잉 박스 헤더, DigiKey `732-2095-ND`), `61300411121` (1×4), `61300611121` (1×6), `PTS645SM43SMTR92 LFS` | `J2` (`J_CTRL`), `J3` (`SWD`), `J4` (`SPARE`), `SW1` (`DFU`) | THT / 6×6 SMD | 4 | **8** | **R2/A2 정산 필요 (P2-rev3):** `J2` 키잉 박스 헤더 `61201621621` (`732-2095-ND`) ×2 + `PTS645` ×2를 최종 BOM에 반영 권고 |
| 기구 (비BOM) | `M3_GND` (`H1–H4`) | Ø3.2 / Ø6.5 mm 모서리 접지 홀 | THT 홀 | 4 | 8 | BOM 제외 (`exclude_from_bom`) |
| **합계** | — | **능동·수동 BOM 부품** (+기구 홀 4개) | **100% 손땜** | **46** | **92** | 능동 IC/코일/커넥터 7행 100% 일치; 공용 수동/헤더 3행 P2-rev3 실수량 정산 |

---

## STATE.md 반영 사항

오케스트레이터가 `ai/STATE.md` (`§6`, `§8`, `§9`)에 병합할 완료 요약:

- **H2-CTRL (`hw/ctrl/ctrl_common/`, `STATUS: done`)**: Panel 2 외주 실장용 공용 2층 **`60.00 × 45.00 mm`** USB 제어 보드 **`CTRL_COMMON`** (`CTRL_1` LISN + `CTRL_2` 통합 `ISN_T8` 공용) KiCad 10.0 회로도, 배선·구리채움 완료 PCB, XML 넷리스트 및 로컬 라이브러리(`hw/ctrl/ctrl_local.pretty/`) 완성.
- **독립 `kicad-cli` 10.0.0 검증 통과**: **ERC 오류 0·경고 0, DRC 오류 0·경고 0, 미연결 0, 회로도–PCB 패리티 0**, `.lck` 0건, 100% 수납땜 패키지(`0402/0603/0805/QFN/BGA/CSP = 0건`).
- **R2 16핀 2×8 `J_CTRL` 및 전 7채널 `TBD62003` + `10 kΩ` 풀다운 구현 완료**: `CTRL_1` 최악 유효 모드(`5 µH + −선`) **`260.46 mA` 공칭 / `304.66 mA` 최악**, 전 7코일 동시 ON 고장 시에도 **`316.64 / 370.21 mA` (< 500 mA PASS)**; `CTRL_2` 최악 유효 모드(`4쌍 + 실드`) **`181.93 mA` 공칭 / `212.31 mA` 최악 (< 500 mA PASS)**; 열거 전 기본 `30.18 / 27.38 mA` (< 100 mA PASS).
- **P2-rev3 / R3 BOM 정산 항목**: `BOM-14..20` 7개 핵심 행 100% 일치; 공용 여유분 `BOM-65`(1206 저항 32ea), `BOM-67`(1206 캡·LED 36ea — `C16` `C1206C104K5RACTU` +2ea 포함, `C1/C4` 1206 10 µF 16 V X7R 지정), `BOM-68`/`BOM-79`(`61201621621` 2×8 키잉 박스 헤더 `732-2095-ND` ×2, `61300411121` ×2, `61300611121` ×2, `PTS645SM43SMTR92 LFS` +2ea)을 R3 최종 BOM/RFQ에 반영.
- **첫 제작 기본 검사 및 최종 보강 (`H2-CTRL-basic` + `H2-CTRL-final`, 2026-12-11 A1/A2 + §2/§4 완료)**: `U1` 48핀·`U2` 16핀·`J1` 16핀+4SH·`U4` 5핀·`U3` 6핀·`D1/D2`·`L1`·`SW1` 전 핀 3중 교차 검증 불일치 0건; `J2`를 `Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical` (`61201621621`)로 교체(`C2/D2/R9/C13` 재배치, `H2/H4` 나사머리 이격 `1.25/1.27 mm`, 3-보드 16/16핀 직결 1:1 일치); `U3` 핀 5 (`/VBUS_RAW`) 직인접 **`C16` (`100 nF / 50 V 1206 X7R`, `C1206C104K5RACTU`, `BOM-67`)** 및 전용 `0.3/0.6 mm` GND 비아(`0.55 mm ≤ 1.0 mm`) 추가(`J1` VBUS 패드 끝 `2.31 mm ≤ 5.0 mm` → V-Check 항목 4a `/VBUS_RAW` `통과` 승격, `J2.3` `/+3V3` 조치 불필요, 지연/보류 문구 0건); KiCad 10 ERC `0/0`, DRC `--refill-zones --save-board --schematic-parity` `0/0/0/0`, `vcheck.py --check-signoff ai/work/H2_ctrl_vcheck.md` **EXIT 0**.

---

## 미검증 항목

1. **`[unverified]` Windows / Linux USB CDC 무드라이버 인식, 양방향 USB-C 삽입 및 ROM DFU 실물 시험 (U1–U3):** 2027년 1월 PCBA 수령 후 `SW1` (DFU 버튼)을 누른 채 USB-C 연결 → ST ROM DFU 펌웨어 주입 → Windows/Linux 양 OS에서 CDC 포트 인식, 96-bit STM32 UID 판독, 양면 플러그 반전 삽입 통신을 실측 검증한다.
2. **`[unverified]` `VBUS = 4.50 V` 저전압 및 고온(40–50 °C) 실부하 릴레이 절체 시험 (U1, U4, G4):** `TBD62003AFWG-EL`의 `V_IN = 3.3 V` 실측 `R_ON` 및 `CTRL_1` (`RLY_1` 2× `G2RL`, `RLY_5` `K_LINE+K_OUT`)·`CTRL_2` (`RLY_3` 4× `IM03GR`, `RLY_1/2` `G6K-RF`)의 `4.50 V` 동작 마진과 열거 전·리셋·USB 단절 시 모든 코일 OFF(U4) 및 돌입 전류를 오실로스코프·전류 프로브로 실측한다.
3. **`[unverified]` 펌웨어 인터록 및 텍스트 프로토콜 통합 검증 (U2, L5, I3):** `CTRL_1`의 `I > 0.1 A` / 센서 무효 시 LISN 모드 전환 거부 인터록, `CTRL_2`의 RF 인가 중 전환 차단 및 1회 상태 조회 응답 형식은 `fw/` 구현 및 1월 LISN/ISN 통합 시험에서 검증한다.
4. **`[unverified]` P2-rev3 공용 수동/헤더 BOM 실수량 정산:** 위 BOM 대조표에 기록한 `BOM-65/67/68/79` 및 1206 10 µF MLCC MPN 지정은 R3 직전 최종 BOM/RFQ 갱신 시 `LISN_MAIN` (R2 수정본) 및 `ISN_T8` (16핀 `J_CTRL` 갱신본)과 함께 일괄 정산한다.
