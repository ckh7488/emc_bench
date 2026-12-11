STATUS: done

## 2026-12-12 이중 초크 후보 · 회로와 배치

- 한 쌍마다 744272222 두 개를 직렬로 연결했다. `L1→L7`, `L2→L8`, `L3→L9`, `L4→L10`이며 권선은 모두 `1(•)→2`, `4(•)→3` 방향이다. 새 쌍내 선로는 각각 3.40 mm로 길이 차 0.00 mm다. 기존 선택용 미실장 `R49–R56`은 첫 번째 초크의 우회 패드로 남겼다.
- 두 번째 초크 열과 보조 장비 쪽 커넥터를 상면에 배치했다. 보드 크기는 **145 × 111 mm**다. 보조 장비 쪽 커넥터 및 배선은 11 mm 이동했고 기존 양선 길이를 확보했다. `K3` 정상 닫힘 접점의 2쌍 `L6` 우회와 4쌍 직렬 연결을 확인했다.
- KiCad `--severity-all` ERC·DRC·미연결·회로도–기판 패리티 각각 0건, 10개 커넥터·56핀 대조 불일치 0건, V-check 항목 6·7 통과와 1–5 표시 46건 서명을 확인했다. 공통모드 계산 통과 및 통신 성능 확인 대기 상태다. [전기 결과](V2.md) · [기판 원본과 V-check](../../hw/panel2/out/emc_bench_panel2_r3_c_candidate_sources.zip)

## 2026-12-12 R3 후속판 2종 검증 — 제작판 보류

- `L6`을 `CM_NODE → CM_NODE_COMP`에 추가하고 `L5`를 `CM_NODE_COMP → CM_NODE_RF`에 연결했다. `K3.2`(평상시 닫힘)는 `CM_NODE_COMP`, `K3.3`(공통점)과 `K6.4`는 `CM_NODE`다. `K3`가 꺼진 2쌍 모드는 `L6` 우회, 켜진 4쌍 모드는 `L6` 직렬이다.
- `150 nH` 비교판은 이더넷 데이터선과 외곽을 유지했다. `100 nH` 개선판은 합류 배선을 `104.633 → 99.934 mm`로 줄이고 하부 접지 컷아웃을 조정했다. 두 판은 `145 × 100 mm`로 데이터선과 커넥터 좌표를 유지한다. ERC·DRC·미연결·회로도–기판 패리티 각 0건이다.
- 4쌍 `150 nH` 비교판은 `176.07 Ω`로 30 MHz 상한을 초과한다. `100 nH` 개선판은 공칭 초크 모델에서 0.15–30 MHz를 통과했고, 초크 인덕턴스 하한 공차에서 150 kHz `124.28 Ω`로 미달해 제작판 확정을 보류했다. [시뮬레이션](V2.md) · [서명 검증](H2_isn_t8_vcheck.md) · [비교용 판넬 패키지](R3.md)

## `[Claude R3 검토]` §1·§2 완료 — `744272222` 보류 해제 및 `L5` (`BOM-97`, `120 nH`) 확정 (2026-12-11, `H2-ISN-L5`)

**→ `[Claude R3 검토]` §1(`744272222` `KiCad #2711` 확인 완료로 Gerber 보류 해제)과 §2(`L5`를 `BOM-97` Abracon `AISC-1206-R12J-T` `120 nH ±5%` 1206 세라믹 와이어와운드 RF 인덕터로 확정, PCB 동박 0건 변경)를 완료하고 KiCad 10 ERC 0/0, DRC 0/0/0/0, `sim/isn_t8/*.cir` 12/12 EXIT 0, `vcheck.py --check-signoff` EXIT 0을 달성했습니다.** 상세 비교표 및 전체 수치는 [V2 보고서](V2.md)와 [V-Check 보고서](H2_isn_t8_vcheck.md)에 수록했습니다.

1. **§1 — `744272222` Gerber 보류 해제 (`KiCad #2711` 확정):**
   - `L1–L4` (`744272222`, Würth `WE-SL5` 2.2 mH) 권선 핀아웃 `1(•)–2 / 4(•)–3`, `rot=0.0°`, 1번 핀 실크 L마크 `-Y`, 차동 스큐 `ΔL = 0.000 mm`가 KiCad `#2711` / MR `!4446` / 공식 데이터시트와 일치함을 확정하고 기존 Gerber 보류를 공식 해제했습니다.
2. **§2 — `L5` 1206 RF 인덕터 확정 (`BOM-97`, Abracon `AISC-1206-R12J-T`, 0 PCB 동박 변경):**
   - **재고 검증 및 선정:** 1206 세라믹 와이어와운드 RF 인덕터는 표준 E12 계열(`100 nH → 120 nH`)로 정확한 `110 nH` 1206 실재고가 없음을 확인하고, `100 nH`/`110 nH`(설계 목표)/`120 nH`(및 `±5%`) ngspice 비교를 수행해 **Abracon `AISC-1206-R12J-T`** (`120 nH ±5%`, `DCR ≤ 0.30 Ω`, `SRF ≥ 1100 MHz`, `Q ≥ 60 @ 300 MHz`, `I_r = 800 mA`, **Mouser `815-AISC-1206-R12J-T` 실재고 ~1,947개, `$0.71 USD`/1개**; DigiKey `535-12418-1-ND`)를 `BOM-97`로 최종 확정했습니다(검증 대체품: Coilcraft `1206CS-121XGRC` 120 nH ±2% Mouser `994-1206CS-121XGRC` ~1,008개 `$1.55`, Abracon `AISC-1206-R10J-T` 100 nH ±5% DigiKey `535-12417-1-ND` 2,667개 `$0.59`).
   - **회로도 · PCB 갱신 (동박 0 변경):** `hw/isn/isn_t8/isn_t8.kicad_sch`·`isn_t8.kicad_pcb`의 `L5` `(152.15, 93.0, rot=90°)` 속성만 `Value = "120nH 5% 1206"`, `MPN = "AISC-1206-R12J-T"`, `BOM_ID = "BOM-97"`, `Datasheet`/`Description`으로 갱신했습니다(`tools/pcb_parasitics.py` 101개 전 넷 기생값 변동 `0.000000`, 최종 PCB SHA256 `D9C95B18B5844D16F5EBC139FBE16F784EB1F0FF83A7B50356C1DC34D9075CD7`).
3. **전 12종 `sim/isn_t8/*.cir` 갱신 · 재시뮬 (`12/12 EXIT 0`) 및 검증 결과:**
   - **2쌍 `I4` (`0.15–30 MHz`, `130–170 Ω`) — 4/4 전 코너 PASS:** `MIN SH` **`145.35–158.76 Ω`** (`VDF 9.59–9.65 dB`), `MIN OP` **`148.17–160.69 Ω`** (`VDF 9.59–9.66 dB`), `MAX SH` **`141.00–142.49 Ω`** (`VDF 9.54–9.60 dB`), `MAX OP` **`147.99–151.42 Ω`** (`VDF 9.56–9.60 dB`). `±5%` 공차 극값(`114–126 nH`) 포함 시에도 **`140.10–161.56 Ω`** (`VDF 9.54–9.67 dB`) 4/4 PASS.
   - **실드 `I4` (`0.15–30 MHz`) — 4/4 전 코너 PASS:** `MIN TB 149.31–150.13 Ω` (`VDF 9.55 dB`), `MIN RJ 150.21–152.37 Ω` (`VDF 9.56–9.62 dB`), `MAX TB 141.39–150.18 Ω` (`VDF 9.54–9.55 dB`), `MAX RJ 146.22–150.27 Ω` (`VDF 9.56–9.59 dB`); `I3` 격리 **`−80.17..−26.07 dB`** (열화 0 PASS).
   - **4쌍 `I4` (`0.15–30 MHz`, 4× `744272222` 유지):** `MIN SH/OP` **`136.46–142.24 Ω` / `140.06–150.78 Ω`** (`VDF 9.58–9.59 dB`) **2/2 PASS**; **`MAX SH/OP` `98.14–134.73 Ω` / `112.24–150.98 Ω`** (`VDF 9.45–9.60 dB`) — **`1월 실측 확인 항목`** 으로 투명 기록.
   - **이더넷 100 MHz `I1`:** 4쌍 `62.5 MHz S_dd21 = −0.61..−0.90 dB`, `100 MHz −1.02..−1.40 dB`, LCL `≥ 58.9–71.0 dB` (2쌍 `≥ 59.1–85.6 dB`) — **열화 0 PASS**.
   - **KiCad 10 & V-Check:** `sch export netlist` EXIT 0, `sch erc` **0/0 (EXIT 0)**, `pcb drc --refill-zones --save-board --schematic-parity` **0/0/0/0 (EXIT 0)**, `vcheck.py` Item 6 **PASS** · Item 7 **PASS** · `45/45` 서명 · `--check-signoff` **EXIT 0**, `*.lck` **0건**.

---

## 최종 §1c·§1d·§4 반영 및 재검증 완료 (2026-12-11, `H2-ISN-final`)

**→ `[Claude 최종 지시 — 2026-12-11]` §1c(`ISN_T8 I4` EUT `B.Cu` GND 킵아웃, `/SH_EUT` 단축·킵아웃 `C=1.990 pF ≤ 5.2 pF`, `/CM_NODE` 직렬 `1206` 인덕터 사이트 `L5` `BOM-65` `0R` 실장), §1d(`U4` 하드웨어 무변경·무전원 2쌍 기본 유지, `spec U4` ISN 예외 문구 민서 직접 수정), §4(`H2_isn_t8_vcheck.md` 정리·재검증)를 완료하고 KiCad 10 ERC 0/0, DRC 0/0/0/0, `sim/isn_t8/*.cir` 12/12 EXIT 0, `vcheck.py --check-signoff` EXIT 0을 달성했습니다.** 상세 수정 전·후 시뮬표는 [V2 보고서](V2.md)와 [V-Check 보고서](H2_isn_t8_vcheck.md)에 수록했습니다.

1. **§1c-1 — EUT 측 `B.Cu` GND 킵아웃 (`4× 744272222` 유지):**
   - `/EUT_RJ_P1±..P4±`, `/P1±../P4±`, `/AC_P1±..P4±` (및 `C1–C8`, `R1–R16`, `K1–K4`) 직하에 `B.Cu` `(copperpour not_allowed)` 킵아웃 영역을 추가(`x ∈ [60.5, 131.8..133.0], y ∈ [34.5, 100.2]`).
   - `L1–L4` (`1(•)–2 / 4(•)–3`, `rot=0.0°`, 1번 핀 실크), 차동 스큐 **`0.000 mm`**, `C9` (`+5V_VBUS`, GND 비아 `0.70 mm`), `J9` (`61201621621`), `J10` (외곽 이격 `0.250 mm`), `"PoE 금지"` 양측 실크를 100% 보존했습니다.
   - `B.Cu` GND 면은 `J5.SH`·`J4.2`·`J8`·`J9.2/4/15`·`K5`·`K6`·`J10`·`R59`·`H1–H4`를 잇는 **단일 비분리 폴리곤 1개 (`8870.0 mm²`, 고립 아일랜드 0건)** 로 유지됩니다.
   - EUT 8선 PCB 대지용량(`/P`+`/EUT_RJ`+`/AC_P`): **`51.85 pF → 11.513 pF`** (`−77.8%`), `/P1±..P4±` 8선 합 **`33.25 pF → 7.710 pF`** (`0.964 pF/선`, `ΔC=0.000 pF`), 2쌍 4선 합 **`5.710 pF`**.
2. **§1c-2 — `/SH_EUT` 단축 및 킵아웃 (`C = 1.990 pF ≤ 5.2 pF` 달성):**
   - `R57`/`R58` (`200 Ω / 2 W`)을 `y=53.0 mm → 44.5 mm` (`J4.1` 인접)로 이동하고 기존 이중 병렬 배선(`144.73 mm`)을 `J1.SH` 단거리 `B.Cu` 호핑(킵아웃 내 비아 2개) + 단일 `F.Cu` 경로(`y=31.8 mm`, 총 **`91.22 mm`**) 및 하부 `B.Cu` GND 킵아웃으로 정리했습니다.
   - 추출 `/SH_EUT` 대지용량(`--plate-mm 10.0`): **`10.484 pF → 1.990 pF`** (`−81.0%`, 기준 `≤ 5.2 pF` 여유 충족).
3. **§1c-3 — `/CM_NODE` 직렬 `1206` 인덕터 사이트 `L5` (`BOM-65`, Rev 1 `0 Ω` 실장):**
   - `hw/isn/isn_t8/isn_t8.kicad_sch`·`isn_t8.kicad_pcb`에 **`L5`** (`Resistor_SMD:R_1206_3216Metric`, Value `0R (110nH_TBD)`, MPN `RC1206JR-070RL`, `BOM_ID = BOM-65`)를 `(152.15, 93.0, rot=90°)` (`K6`–`K5` 사이 코트야드 여유 양측 `0.87 mm`)에 배치하고 `/CM_NODE` 합류점과 `K5.2` (`/CM_NODE_RF`) 사이에 직렬 연결했습니다. Rev 1은 `0 Ω` 실장이며, 1월 1차 실측 후 필요 시 `110 nH` 1206 인덕터로 교체 가능합니다.
4. **§1d — `U4` (하드웨어 변경 없음):**
   - 추가 릴레이 없이 무전원 기본 = 2쌍 측정 상태를 유지합니다(`spec U4` ISN 예외 문구는 민서 직접 수정).
5. **재추출 · 재시뮬 (`sim/isn_t8/*.cir` 12/12 EXIT 0) 및 §4 검증 결과:**
   - **실드 모드 (`I4` ≥130 Ω)**: 전 4코너 **PASS** (`MIN TB 149.31–150.13 Ω`·`RJ 150.21–152.37 Ω`, **`MAX TB 141.39–150.18 Ω`** `[기존 129.31 Ω FAIL → +12.08 Ω 개선]`·`RJ 146.22–150.27 Ω`, `VDF 9.54–9.62 dB`, `I3` 격리 `−80.17..−26.07 dB`).
   - **2쌍 CM 모드 (`I4` 130–170 Ω)**: `L5 = 0 Ω`에서 `MIN SH/OP` **`144.39 / 146.19 Ω`**, `MAX OP` **`134.85 Ω`** (3/4 PASS), `MAX SH` **`125.80 Ω`** (`+26.84 Ω` 개선, `≤26.5 MHz ≥130 Ω`); **`L5 = 110 nH` 후보에서는 4/4 전 코너 `139.56–159.34 Ω` (`VDF 9.54–9.65 dB`) PASS**.
   - **4쌍 CM 모드 (4× `744272222` 유지, 기록)**: `L5 = 0 Ω` `MIN 123.45–150.65 Ω` / `MAX 89.72–150.73 Ω` (`+31.0~+50.1 Ω` 개선); `L5 = 110 nH` **`MIN 135.23–150.88 Ω` PASS** / `MAX 97.36–151.13 Ω`.
   - **이더넷 100 MHz `I1`**: 4쌍 `62.5 MHz S_dd21 = −0.61..−0.90 dB`, `100 MHz −1.02..−1.40 dB`, LCL `59.5–71.5 dB` — 열화 0 확인 PASS.
   - **KiCad 10 & V-Check**: `sch export netlist` EXIT 0, `sch erc` **0/0 (EXIT 0)**, `pcb drc --refill-zones --save-board --schematic-parity` **0/0/0/0 (EXIT 0)**, `vcheck.py` 항목 6 **PASS** + `45/45` 서명 + 금지 문구(`차기`/`Rev2`/`Rev 2`/`[위반 · 수정 대기]`) **0건** + `--check-signoff` **EXIT 0**, `*.lck` **0건**.

---

## 첫 제작 기본 검사 및 수정 완료 (2026-12-11, `H2-A-basic` / `H2-A-fix`)

**→ Item A1(`L1–L4` `744272222` 치명적 핀아웃 불일치 적발·수정 완료), Item A2(`J9` 키드 박스 헤더 `61201621621` 교체 및 `C9` 코트야드 보정), Item A3(`"PoE 금지"` 양측 실크 확인)을 모두 완료하고 KiCad 10 ERC 0/0, DRC 0/0/0/0, `vcheck.py` 항목 6 PASS 및 `--check-signoff` EXIT 0을 달성했습니다.** 상세 전수 대조표와 16/16 핀 표는 [V-Check 보고서](H2_isn_t8_vcheck.md) `## 첫 제작 기본 검사`에 수록했습니다.

1. **Item A1 — `L1–L4` (`744272222`, Würth Elektronik `WE-SL5` 2.2 mH CMC) 핀아웃 수정 및 전 부품 검증 PASS:**
   - **적발 원인:** `WE-SL5` (`744272xxx`, 10.0 × 8.7 × 6.5 mm) 공식 데이터시트(KiCad MR `!4446` / Issue `#2711` / 커밋 `82029cb4`, 원문 도면 `temp/H2-A-basic/wesl5_img2.png`)의 실제 권선은 **권선 ① `1(•)–2` (`7.62 mm`)**, **권선 ② `4(•)–3` (`7.62 mm`)**, 권선 간 절연 `1–4`·`2–3` (`6.22 mm`, 1000 VAC)이나, 기존 회로도 기호(`isn_t8_local:744272222`)와 PCB `90°` 배치가 `WE-SL5 HC` (`744273xxx`)의 `1–4 / 2–3` 핀배열을 오적용해 실장 시 4쌍 모두 차동쌍 단락 및 EUT–AE 개방이 발생하는 상태였습니다.
   - **수정 적용:**
     - `hw/isn/isn_t8/isn_t8_local.kicad_sym` 및 `isn_t8.kicad_sch` 내장 `744272222` 기호를 **`1(•)—2`**, **`4(•)—3`**(EUT 측 극성 도트 명시)으로 수정하고 `L1–L4`를 **`Pin 1(•)=/Pn+`, `Pin 2=/AE_Pn+`, `Pin 4(•)=/Pn-`, `Pin 3=/AE_Pn-`** 으로 정합.
     - `hw/isn/isn_t8/isn_t8.kicad_pcb`에서 `L1–L4`를 **`90.0° → 0.0°`** 로 회전(EUT `y=96.7 mm`, AE `y=104.3 mm`, 남북 직선 흐름·교차 0건)하고 `L1–L4` 및 `R49–R56` 우회 트랙을 좌우 완전 대칭(`ΔL = 0.00 mm`, `ΔC = 0.000 pF`)으로 재배선.
     - `hw/isn/isn_t8_local.pretty/744272222.kicad_mod` 및 PCB 내장 `L1–L4`의 잘못된 `F.SilkS` 1번 핀 L마크(`y=+2.15..+5.25`)를 `F.Fab` 모따기와 일치하는 **Pad 1 측(`y=-2.15..-5.25`)** 으로 보정.
   - **타 전 부품 전수 대조 PASS:** `K1–K4` (`IM03GR`, TE `108-98001` & KiCad `Relay:IM03`: 1=`+`, 8=`−`, 2/3/4=NC1/COM1/NO1, 7/6/5=NC2/COM2/NO2), `K5–K6` (`G6K-2F-RF-DC5`, Omron p.4 Top View: 1=`+`, 8=`−`, 2/3/4=NC1/COM1/NO1, `SH` 2탭=`/GND`), `D1` (`S1B-13-F`, `DS16003`: Pad 1=`K`/`+5V_VBUS`, Pad 2=`A`/`RLY_3`; 타 극성 소자 없음), `J1–J8` (`RJHSE5380` 개구부 방향·T568 페어·실드 분리/접지 및 `1984633`·`1729128`), `J10` (`142-0701-851`), `C9` 전수 일치 확인.
2. **Item A2 — `J9` 키드 박스 헤더 (`61201621621`) 교체 및 `C9` 코트야드 정합:**
   - `hw/isn/isn_t8/isn_t8.kicad_sch`·`isn_t8.kicad_pcb`·`isn_t8_local.kicad_sym`의 `J9`를 KiCad 10 기본 **`Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical`** (Value/MPN=`61201621621`, DigiKey=`732-2095-ND`)로 교체, 위치 `(151.0, 66.0, rot=-90°)` 유지(`F.CrtYd` `x ∈ [127.62, 156.60], y ∈ [62.32, 72.22]`), `J_CTRL` 실크 텍스트 `y=61.8 → 60.8` 미세 이동으로 실크 겹침 0건 확보.
   - `C9`를 `(158.8, 71.0)` → **`(159.1, 71.0)`** (`+0.30 mm`), 전용 GND 비아를 `(161.55, 71.0)` → **`(161.85, 71.0)`** 로 이동해 `J9–C9` 코트야드 간격 **0.20 mm** 및 `C9.2` 패드 끝–GND 비아 중심 거리 **0.70 mm (`≤ 1.0 mm`)** 유지.
   - `hw/ctrl/ctrl_common/ctrl_common.net.xml` `CTRL J2` (`61201621621`)와 **16/16 핀 1:1 정합** 및 홀수 핀 측 키 노치 방향 일치(표준 스트레이트 1:1 IDC 리본 케이블 직결) 확인.
3. **Item A3 — `F.SilkS` `"PoE 금지"` 양측 확인 PASS:**
   - EUT 측 `(48.0, 47.8, 0.0)` mm, AE 측 `(48.0, 112.0, 0.0)` mm 양쪽 모두 존재 확인.
4. **최종 자동 검증 결과 (`H2-A-fix`):**
   - `kicad-cli sch export netlist --format kicadxml`: **EXIT 0**
   - `kicad-cli sch erc --format json --exit-code-violations`: **오류 0, 경고 0 (EXIT 0)**
   - `kicad-cli pcb drc --refill-zones --save-board --schematic-parity --format json --exit-code-violations`: **위반 0, 미연결 0, 회로도 패리티 0 (EXIT 0)**
   - `temp/H2-A-basic/verify_isn_t8_basic.py`: **PASS (EXIT 0)** (`Zcm=150.5 Ω`, `VDF=9.57 dB`, `VBUS=188.9/223.3 mA`, `L1–L4` `1(•)–2 / 4(•)–3`·`rot=0.0°`·1번 핀 실크, `J9` `61201621621` 16/16=`CTRL J2`, `C9` 간격 `0.20 mm`·GND 비아 `0.70 mm`, `"PoE 금지"` 양측, 최대 차동 스큐 `|ΔL|=0.0000 mm`)
   - `tools/vcheck.py` + `tools/vcheck.py --check-signoff ai/work/H2_isn_t8_vcheck.md`: **항목 6 PASS, 항목 1–5 45/45 근거 서명 완료, EXIT 0**
   - 실행·시각 증거: `temp/H2-A-basic/` (`apply_fix.py`, `fix_drc_warnings.py`, `verify_isn_t8_basic.py`, `verify_basic_result.json`, `erc.json`, `drc.json`, `signoffs.json`, `vcheck_out.json`, `crop_L1_L4.png`, `crop_J9_C9.png`, `crop_sch_L1_L4.png`, `crop_sch_J9.png`, `wesl5_img2.png`), `hw/isn/isn_t8/*.lck` 0건.

---

## 기존 결과 요약 (2026-12-11 Rev1)

**→ 통합 `ISN_T8` Rev1 회로도와 145 × 100 mm, 2층 PCB를 작성했습니다.** Panel 2 업체 SMT·THT 실장용입니다. EUT·AE 맞은편 가장자리에 각 `RJHSE5380`, `1984633` 2개, `1729128` 1개를 배치했습니다. 모서리 4곳의 M3 접지 홀은 드릴 Ø3.2 mm, 동박 Ø6.5 mm입니다. 양쪽 `PoE 금지` 한글과 보드명을 F.SilkS 출력에서 확인했습니다. [회로도](../../hw/isn/isn_t8/isn_t8.kicad_sch), [PCB](../../hw/isn/isn_t8/isn_t8.kicad_pcb), [KiCad 프로젝트](../../hw/isn/isn_t8/isn_t8.kicad_pro), [XML 넷리스트](../../hw/isn/isn_t8/isn_t8.net.xml)

**→ 최초 실장은 RJ45 링크 16개와 초크 4개입니다.** 단자대로 바꿀 때는 양쪽 RJ45 0 Ω 링크를 제거하고 대응하는 단자대 링크 16개를 실장합니다. 초크 우회 비교는 `L1–L4` 실장·`R49–R56` 미실장 상태와, `L1–L4` 제거·`R49–R56` 실장 상태를 비교합니다. RJ45 와이어 페어는 1/2, 3/6, 4/5, 7/8입니다. AE 실드는 GND에 본딩하고 EUT 실드는 결합 저항 쪽으로 분리했습니다.

## 통합 ISN_T8 회로·릴레이 배치·VBUS 확인

| `RLY_3` | 사용 접점과 분기 | 50 Ω 수신기 포함 공통모드 임피던스 |
| --- | --- | --- |
| OFF, 무전원 기본 2쌍 | K1·K2 NC → A, 4선 × 402 Ω. K3·K4 NC 개방 | 402/4 + 50 = **150.5 Ω** |
| ON, 4쌍 | K1–K4 NO → B, 8선 × 804 Ω | 804/8 + 50 = **150.5 Ω** |

**→ 각 선로는 100 nF·100 V C0G와 402 Ω·0.1% 2개를 거칩니다.** `IM03GR` 각 극의 COM은 `CM_NODE`에 연결했습니다. 수신 전압비는 두 모드 모두 **0.33223**, 분배계수는 **9.57 dB**입니다. `L1–L4`는 `744272222` 2.2 mH, 830 mA, 누설 인덕턴스 130 nH typ입니다. [Würth 데이터시트](https://www.we-online.com/components/products/datasheet/744272222_valid_from_2026-02-06.pdf)

**→ 릴레이 4개는 P3의 72 × 22 mm 영역에 놓았습니다.** 보드 로컬 중심은 (46, 58), (64, 58), (82, 58), (100, 58) mm이며 코트야드 간격은 9.50 mm입니다. 1.20 mm 폭·0.55 mm 간격의 차동 트렁크와 대칭 CM 분기를 사용했습니다. RJ45·단자대 분기의 쌍 내 중심선 길이 차는 각각 **0.01 mm 미만**이며 수직 비아 길이를 제외한 값입니다. B.Cu GND 면에 `CM_NODE` 버스의 로컬 포어 금지 영역을 뒀습니다. 스택업은 총 1.60 mm, 외층 2 oz 기준입니다. [G4](G4.md), [P3-rev](P3.md)

**→ K5(`RLY_1`)는 SMA 입력을 고르고 K6(`RLY_2`)는 반대 경로를 49.9 Ω으로 종단합니다.** OFF/OFF는 데이터 측정·실드 종단, ON/ON은 실드 측정·데이터 종단입니다. RF 인가를 멈춘 상태에서 두 출력을 함께 전환합니다. 실드 결합은 `CRM2512-FX-2000ELF` 200 Ω·2 W 두 개 병렬로 100 Ω입니다. [Omron 데이터시트](https://omronfs.omron.com/en_US/ecb/products/pdf/en-g6k_2f_rf.pdf)

**→ `J_CTRL`은 J9이며 공통 16핀 `CTRL_2` 1:1 정합을 위해 2×8 (16핀) 헤더(`61301621121` / `Connector_PinHeader_2.54mm:PinHeader_2x08_P2.54mm_Vertical`)로 상향했습니다(R2 #2).** 1–12번은 기존과 100% 동일합니다(1:`+5V_VBUS`, 2:`GND`, 3:`+3V3` NC, 4:`GND`, 5:`RLY_1`, 6:`RLY_2`, 7:`RLY_3`, 8:`RLY_4` NC, 9–12:`NC`). 추가된 13–16번은 **13:`NC`**(LISN `RLY_5/LINE_MODE` 미사용), **14:`NC`**(LISN `RLY_6/PM_SEL` 미사용), **15:`GND`**(보드 `B.Cu` GND 면 직결), **16:`NC`**(예비 `RLY_7`)로 배선하고 모든 미사용 핀에 KiCad 무접속(no-connect) 플래그를 배치했습니다. K1–K4 코일은 1번·8번을 각각 `+5V_VBUS`·`RLY_3`에 4병렬로 연결했고, D1 `S1B-13-F`의 캐소드를 `+5V_VBUS`에 뒀습니다. K5·K6 환류는 CTRL_2 `TBD62003` COM의 `+5V_VBUS` 연결을 회로도에 명시했습니다.

**→ R3 사전 구조 노이즈·DFM 보완(H2-A-dfm)으로 `+5V_VBUS` 로컬 디커플링 커패시터 `C9`를 추가하고 `J10` 동박-기판 외곽 간격을 재확인했습니다.** 기존 커패시터가 `C1`–`C8`임을 확인한 뒤, **`C9` (`100nF 50V X7R`, `BOM-67`, MPN `C1206C104K5RACTU`, `Capacitor_SMD:C_1206_3216Metric`)** 1개를 회로도와 PCB의 `/+5V_VBUS`–`/GND` 사이에 추가했습니다. 기존 배선 변경 없이 `J9` 1번 핀 `(151.0, 66.0) mm` 인접 `/+5V_VBUS` 비아 `(156.0, 71.0) mm`에 직결 탭(0.45 mm `F.Cu` 스터브 1.325 mm)으로 연결하고, **`C9` 중심 `(158.8, 71.0) mm` (보드 로컬 `(133.8, 41.0) mm`, 0°)** 에 배치했습니다. GND 패드(우측 가장자리 `x = 160.85 mm`) 옆 **`(161.55, 71.0) mm`에 전용 `0.3/0.6 mm` GND 비아**를 배치해 패드 가장자리–비아 중심 거리 **0.70 mm** (동박 가장자리 간 0.40 mm, 기준 `≤ 1.0 mm` 만족)로 `B.Cu` GND 면에 직결했습니다. `/SH_NODE`와 최소 1.48 mm, `/CM_NODE` 킵아웃과 25.47 mm, 차동 페어와 24.98 mm 이격해 침범 0건입니다. 또한 `J10` (`142-0701-851`, 중심 `(170.0, 89.9) mm`) 전 패드의 기판 외곽(`x = 170.0 mm`) 동박 이격이 최소 **0.250 mm** (`≥ 0.25 mm`)임을 확인했습니다.

**→ CTRL_2 활성 VBUS는 공칭 188.9 mA, 최악 223.3 mA 계산값입니다.** 동시 여자, 5.25 V·코일 저항 −10% 조건에서 500 mA 대비 여유는 **276.7 mA**입니다. 열거 전 코일 OFF 기준은 34.4 mA 공칭, 43.0 mA 최대입니다. [G4 예산](G4.md)

## KiCad 10.0 ERC/DRC 검증 결과

- `temp/H2-A/verify_isn_t8_math.py` 실행 통과(EXIT 0). KiCad XML을 읽어 16핀 `J9`(`61301621121`, 1–12번 유지·15번 `GND`·13/14/16번 `NC`), 분기·접점·종단·코일·VBUS와 두 모드 계산을 재확인했습니다.
- `temp/H2-A-dfm/audit_dfm.py` 실행 통과(EXIT 0). `C9` (`100nF 50V X7R`, `BOM-67`, `C1206C104K5RACTU`)의 `/+5V_VBUS`·`/GND` 접속, 중심 `(158.8, 71.0) mm`, 전용 `0.3/0.6 mm` GND 비아 `(161.55, 71.0) mm` (패드 가장자리–비아 중심 0.70 mm ≤ 1.0 mm), `J10` 동박–기판 외곽 이격 **0.250 mm** (≥ 0.25 mm), 기존 신호/RF/전원 배선 변경 0건, `.lck` 파일 0건을 검증했습니다.
- `sch export netlist --format kicadxml` 성공(EXIT 0). `sch erc --format json --exit-code-violations`는 **오류 0, 경고 0** (EXIT 0)입니다.
- `pcb drc --refill-zones --save-board --schematic-parity --format json --exit-code-violations`는 **오류 0, 경고 0, 미연결 0, 회로도 패리티 0** (EXIT 0)입니다. 채워진 구리면을 PCB에 저장했고 `J9` 핀 15 및 `C9` 전용 GND 비아가 `B.Cu` GND 면에 직결됨을 확인했습니다.
- 실행 증거는 로컬 `temp/H2-A/` (`math.json`, `breakout_skew.json`, `ISN_T8_silk.svg`, `gerber/`) 및 `temp/H2-A-dfm/` (`erc.json`, `drc.json`, `audit_dfm.py`, `audit_dfm.json`, `sch_c9_crop.png`, `pcb_fcu_crop.png`)에 있습니다.

## STATE.md 반영 사항

**→ §6·§8·§9 병합용.** H2-A / H2-A-hdr / H2-A-dfm 완료. 통합 2층 ISN_T8 Rev1 파일과 XML 넷리스트 갱신(`J9` `J_CTRL` 헤더 2×6 → 2×8 16핀 `61301621121` 상향, 1–12번 100% 유지, 15번 `GND`, 13/14/16번 `NC`; R3 사전 DFM 보완으로 `J9` 1번 핀 인접 `+5V_VBUS` 디커플링 `C9` `100nF 50V X7R` 1206 `BOM-67`을 `(158.8, 71.0) mm`에 기존 배선 변경 없이 추가하고 전용 `0.3/0.6 mm` GND 비아를 패드 가장자리 0.70 mm 거리에 배치, `J10` 동박–기판 외곽 ≥ 0.25 mm 확인). P3 릴레이 배치 및 무전원 2쌍·데이터 기본 적용. 명목 150.5 Ω·9.57 dB, CTRL_2 VBUS 188.9/223.3 mA. 재검증 결과 ERC·DRC·미연결·회로도 패리티 모두 0. 1 GbE 부품 등급과 1월 시제품 검증을 열린 항목으로 유지합니다.

## 미검증 / 결정 필요 사항

**→ [unverified] R2/R3 1 GbE 커넥터 등급.** Amphenol `RJHSE5380`의 공개 등급은 **100BASE-T**, Phoenix Contact `1984633`은 **100 Mbit/s**입니다. 1월에 **4쌍 1 GbE와 2쌍 100 Mb/s**를 각각 RJ45와 단자대에서 직결·삽입 비교해 양방향 협상 속도, CRC/FCS·프레임 손실·재협상을 기록합니다. R2/R3에서 1 GbE 보증이 필요하거나 링크가 기준을 벗어나면, **동일 랜드 패턴의 차폐 Cat5e/Cat6 RJ45**를 핀·앵커·실드 탭·케이스 치수까지 대조하고 R3 전에 교체 여부를 결정합니다. 단자대의 1 GbE 사용 범위는 별도로 판단합니다. [Amphenol RJHSE5380](https://www.amphenol-cs.com/product/rjhse5380.html), [Phoenix Contact 1984633](https://www.phoenixcontact.com/en-us/products/printed-circuit-board-terminal-pt-15-4-35-h-1984633?type=pdf#page=2)

**→ [unverified] RF와 CTRL_2 통합 시험.** 양 모드 150 ± 20 Ω·분배·LCL·실드 격리, 초크 A/B와 차동 임피던스 100 Ω 목표를 실측합니다. 150 kHz–30 MHz와 9.5 ± 1.0 dB는 시험 후보입니다. SMA의 계산 기준은 외부 50 Ω 수신기입니다. 수신기 미접속 시 U4의 포트 S11 판정은 R2에서 확인합니다. CTRL_2의 RLY_3 병렬 싱크 구현과 4.5 V·50 °C 구동, 열거 전·USB 해제 기본 상태, RF 인가 중 전환 차단 및 PC 상태 일치도 함께 확인합니다. [승인 설계](../../design/design.md), [G4](G4.md)

