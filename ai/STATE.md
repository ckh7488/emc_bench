# EMC 벤치 현재 상태

**2026-12-14 · R5 · 사용자 명세 v2.6**　[사용자 요구사항](../spec/spec.md) · [작업 상태](TASKS.md) · [검증 자료](../test/README.md)

- v2.6에서 상용기 비교는 05 앞의 보드 출력, 실제 감도와 보호는 05와 케이블을 포함한 경로로 구분했다. VNA 보호용 감쇠는 05에 우선 배치하고 경로별로 정한다. 현행 05는 고정 감쇠 미장착이며 16 R5.3에 수신기용 자체 제한은 없다. [설계 판정과 중단 기준](TASKS.md#rf-설계-판정과-작업-중단-기준)을 따른다.
- [R5 설계와 수량](../hw/bench_r5/README.md)은 **시제품 가견적 12종 13장, 위탁 실장 5종 253곳**이다. [현행 ZIP과 PCB 대조](work/R5_PCB_USAGE_REVIEW.md)를 확인한다. 06·10·11·17·18·19, 공통 제어기와 고정 판넬은 견적에서 제외했다. 제작과 통전은 승인 전이다.
- **01 견적은 M2.2a**다. 고정 감쇠망 포함 J5 손실은 계산상 17.49~17.71 dB다. 50 µH 전원 차단량은 공칭 49.28 dB, 필터 용량 저하 등 불리한 가정에서 36.29 dB로 목표 40 dB에 미달한다. [발주 검토](../hw/bench_r5/lisn/ORDER.md)에서 가공과 부품 조건을 확인한다.
- **01 후속 시험은 견적과 분리한다.** [M2.3 기본안과 C14·C15 각 5.6 pF 시험안](../hw/bench_r5/lisn/M23/ROBUSTNESS.md)은 D13을 J5에 유지한다. 공차와 케이블을 함께 바꾼 계산에서 5 µH 최대 오차는 기본안 26.13%, 시험안 15.60%였다. 3,328경로 중 미달은 각각 104개와 0개였다. 별도 배선 가정에서는 시험안도 5 µH 오차 21.47%로 미달했다. 05A로 D13을 옮긴 안은 계산 이력이다.
- 02 R1.1은 비PoE 2쌍·4쌍 전용 기판이다. [R1 신호 회로 계산](../hw/bench_r5/isn/README.md)과 R1.1의 실측을 구분한다. 비실드 DATA는 0.15~30 MHz 필수, 30 MHz 초과~80 MHz 참고다. 05A·05B는 같은 무전원 M4.1이다. 05A에는 01 J5 또는 16 J3 중 하나, 05B에는 02 J10만 연결한다.
- 07·08·09 R2는 변환기, 기준 부하, 코일 검사 지그다. [조립·교정 조건](../hw/bench_r5/auxiliary/README.md)을 따른다. 09의 양방향 교정은 수신용 05와 별도다.
- 12~15 R3은 급전부 접지 비아를 보강했다. 세트 기준 30 MHz~1 GHz에서 위치 재현과 상대 변화량을 확인한다. 150 kHz 이상 30 MHz 미만은 참고, 1 GHz 초과 3 GHz 이하는 확장 검토다. 17·19는 선택 사항이다.
- 16 R5.3은 J2→J3 약 20 dB 목표다. 고정 감쇠기와 다이오드 자리를 없애고 R35·C32에서 K2.14로 직접 배선했다. L7 27 nH, L8 3.3 nH, R35 27 Ω, C32 4.7 pF다. 50 Ω에서 100·500·1,000 MHz 계산 이득은 20.15·19.98·19.93 dB다. [경로 계산](../hw/bench_r5/preamp/analysis/probe_band.csv)에서 30 MHz 이상 50 MHz 미만의 증폭은 자료가 없고 05A의 108 MHz 초과 값은 외삽이다. R5.1 고장 계산은 이력이다.
- 16은 증폭·우회·무전원 모두 05A를 거친다. 적색 LED는 전원·바이어스 이상을 알리며 RF 출력은 감시하지 않는다. 제어 코드의 호스트 시험을 마쳤고 MCU와 USB 통합은 남았다.
- 시제품에서 사용할 실제 신호와 기동·정지, 증폭·우회 전환을 시험 부하에서 확인한다. 여러 부품의 동시 고장 가정은 비교용이다. 리미터가 타거나 영구 단락되어야 한다는 조건은 없다.
- [절차별 최종 검토](../test/R5_PROCEDURE_REVIEW.md)에서 12종의 결선과 선택표를 대조했다. KiCad 10.0.0으로 01 U1·C7의 연면거리 지적 7건을 재현했다. 제작 전 적용 규칙을 확인한다. 05는 실제 보호와 감도 검증 전까지 독립 정격 시험 부하만 연결한다.
- [가견적 전 확인 사항](../hw/bench_r5/quote/RFQ.md), [R5 절차서](../doc/EMC_Map.html), [첫 연결 검증](../doc/EMC_Map.html#guide/safe)을 함께 확인한다. 실물 검증 전 실제 계측기·PC 연결은 보류한다.

---

<details>
<summary>2026-12-12까지의 기록 펼치기 · 구형 제어기와 당시 판넬에 한정</summary>

## 2026-12-12 판넬 2 D판 재검토 대기

- 공통 제어 단자 재배치 완료. 접지 10·15번, 아날로그 계측 11–14번, 예비 릴레이 16번이다. 도면·회로도·기판 대조 16/16핀, 기판 9종 규칙 위반 0건. [핀 배치와 케이블](work/D5.md) · [검사 근거](work/R3_D_vcheck.md)
- D판 ZIP과 합판 원본 생성 완료. Claude 재검토 후 제작용 이름으로 교체한다. 12/17 제작 승인본은 C판이다. 견적은 수량 변경이 없어 기존 ZIP을 쓴다. [D판 제작 검토와 C판 승인 기록](work/R3.md)
- 측정 파일 형식은 민서 승인 전 제안이다. [측정 조건·신뢰 등급·CSV 예시](../doc/measurement-data-format.md)

## 2026-12-12 C판 제작 승인 및 W3 승인 이력

- **판넬 2 최종 확정(Claude 판넬 검토 통과).** 12/17 시제품용 C판은 `304 × 295 mm`, 통합 이더넷 측정기는 `145 × 111 mm`다. 시제품의 통신 오류 수를 1월에 측정한다. 비교판의 이전 전기 검증과 판넬은 이력으로 보관한다. [최종 제작 ZIP과 검토 수치](work/R3.md) · [시뮬레이션](work/V2.md)
- 12/14 견적에 초크 **11개(실장 9개, 미실장 동봉 2개)**를 반영했다. [견적 ZIP과 예산](work/P2.md)
- 민서가 승인한 W3의 길이를 0.5 m*로 갱신했다. W1–W10, W8A·W8B·W10A·W10B의 조립도 14장과 최종 이더넷 기판 기준 3차원 연결도를 반영했다. 기판 핀 대조 84/84행, 크롬 오프라인 6개 폭 오류 0건이다. 장치 쪽 결합품과 실물 배치 길이는 확인이 남았다. [3차원 연결도](../doc/reports/emc-bench-wiring/index.html) · [케이블별 배선 검증](work/D5.md)
- 어댑터별 주파수 사용 한계 지도와 A4 한계표 8장을 반영했다. 1월 시험 계획에는 통신 오류 수, 공통모드 임피던스·분배계수·격리, 전원선 측정기 특성과 전류 프로브 교정을 포함한다. [사용 한계 지도](../doc/reports/emc-bench-adapter-limits/index.html) · [1월 실측 계획](../design/design.md#2027년-1월-통합-이더넷-측정기-실측-및-보정)

---

## 1. Hard constraints (fixed by owner)

- Budget: KRW 4.0M **incl. VAT**, all of it spent as "PCB" (turnkey PCBA is allowed). Target ~3.7M; the rest is price buffer.
- Not purchasable: cables, power supplies, modules, metal enclosures, M12 connectors, anything that is not a PCB. No disguising non-PCB items as PCB.
- Payment: domestic e-tax invoice (bank transfer) or research-fund card. Normal order-then-pay is fine. Forbidden: depositing money with a vendor for work not yet specified. Delivery and photo evidence within Jan 2027.
- Evidence: photos of delivered hardware within Jan 2027. Self-soldered is acceptable.
- Rev 2 fixes are paid privately by the owner (JLCPCB etc.), so Rev 1 may leave footprints/options.
- Packages: no 0402, QFN, BGA, CSP. Use hand-solderable parts only (SOIC, TSSOP, LQFP-48, SOT-23/89, 1206, 2512, THT). Every part must be orderable at DigiKey/Mouser.
- Equipment on hand: LibreVNA (2-port, ~100 kHz–6 GHz; SA input max ≈ −5 dBm, absolute max +10 dBm; generator is CW only, no AM; SCPI over TCP), 500 MHz scope, function generator, Mean Well LRS-24-350, 3D printer, 1.5 sq solid wire (Cu ≈ 1.4 mm) for air coils.

## 2. Use case

- Pre-compliance with relative before/after comparison. This bench does not replace certification.
- First target is a crane sensor: a 13–20 m 8-core cable carries 2× 100BASE-TX pairs plus 24 V power pairs, with M12 at the sensor end. Load is ~24 V / 1 A, design max 2.5 A. Cable shield is unknown, so support both.
- Long term this is a general bench for all products (12/24/48 V DC, Ethernet, CAN, RS-422/485).
- Every board must be PC/AI-controllable over USB. Software comes later, but the hardware must not block it.

## 3. Boards in Rev 1

| Board | Spec IDs | Qty | Panel | Notes |
|---|---|---|---|---|
| LISN, dual (+/−), 5/50 µH, CM/DM hybrid, USB | L1–L6 | 1 | P2 | needs CO-1 §1 (60 V) |
| Ethernet ISN T4 (2-pair) | I1–I4, I6 | 1 | P2 | crane target |
| Ethernet ISN T8 (4-pair) | I1 | 1 | P2 | reviewer: per-line R must be 804 Ω (2×402), not 402 Ω |
| 2-wire ISN (CAN / CAN-FD / RS-422/485) | I5 | 1 | P2 | needs CO-1 §2 (DC block) |
| USB control boards | U1–U4 | 3 | P1 | LISN ×1, ISN ×2 |
| Near-field probes H20/H10/H5/E + probe cal line | P1, P2, P4, P5 | 1 set | P1 | |
| Preamp GALI-74+ with bypass | P3 | 1 | P1 | needs CO-1 §3 (USB, relays) |
| Comb generator | C1–C4 | 1 | P1 | needs CO-1 §4 (USB, buttons) |
| Limiter | S1 | 2 | P2 | see §4 limiter note |
| Coil / part measurement jig | S2 | 1 | ? | not found as a separate unit in BOM |
| 1:2 balun + 100 Ω diff SOLT / 2x-thru | S3 | 1 | P1 | |
| Aux passives (150↔50 L-pads, IEC 100 Ω, OSL jig, 17.4 Ω star splitter, attenuators, DC block) | support L2, I4, S3 | set | P2 | |
| Passive injection kit (power CDN, DPI, 6 dB 2 W pad) | outside spec scope | 1 | P2 | owner decision pending |

Excluded from Rev 1: enclosure, active injection chain (AM, PA, couplers), 24 V reference noise boards, balun auto-switch board, M12 adapter.

## 4. Design decisions to carry forward

**LISN**
- Chain from supply to EUT: fuse → bidirectional TVS → reverse-polarity ideal diode (controller + MOSFET) → supply filter → 45 µH bank (3× Coilcraft SER2918H-153KL, 330 Ω parallel damping each) → G2RL relay (bypasses the bank in 5 µH mode) → 5 µH air core → EUT.
- The 5 µH air core is 2× 2.5 µH coils placed orthogonally, hand-wound, with DNP pads only. A single 5 µH coil would resonate near 87 MHz.
- Coil build: Ø20 mm bobbin, ~16 turns, 1.4 mm Cu. Reviewer: Wheeler gives ~2.2 µH at 43 mm winding length and ~2.9 µH at 30 mm, so tune by pitch. Verify on the S2 jig (2.5 µH ±10 %, SRF ≥ 120 MHz).
- CM/DM split: 2× TT1-6-KK81+ hybrid. It runs simultaneously because SA mode has no phase. Reaching −45 dB needs ≤ 0.1 dB amplitude and ≤ 0.64° phase balance; measure it.
- Output select: HF3 RF relays, with unselected ports on 49.9 Ω. Do not use solid-state RF switches (weak below 150 kHz and to transients).

**ISN**
- Network: 0.1 % 402 Ω (Susumu RG3216P) + 100 nF C0G. AE-side CM choke is Würth 744272222; keep a 0 Ω bypass site for comparison.
- Shield mode uses a G6K-2F-RF relay and switches only with RF off.
- Connectors: RJ45 + terminal block + shield terminal on both sides. Symmetric 0 Ω links choose which connector is active.
- Targets: CM impedance 150 ± 20 Ω, division factor ≈ 9.5 dB. LCL 45–55 dB is a goal, not a requirement.

**Limiter**
- Reviewer: 2 W is +33 dBm; a 9 dB pad alone still leaves +24 dBm.
- The LibreVNA SA input is −5 dBm, so the first connection goes through ≥ 40 dB (spec S1: two attenuators).
- Measure transient peaks into a 50 Ω dummy before connecting the instrument.

**Comb**
- Chain: 16 MHz XO (≤ ±50 ppm) → SN74LV393 → MC10EPT20 level shift → MC10EP16 (LVPECL) → 50 Ω to Vcc−2 V → DC block → SMA.
- A mux selects 16/8/4/2/1 MHz spacing. Use a narrow pulse when all harmonics are needed.

**Preamp**
- GALI-74+ needs ~4.8 V / 80 mA bias, through a 3-stage damped bias tee.
- Gain below 50 MHz is unverified, so the bypass path is mandatory (spec P3).

**USB common (spec U1–U4)**
- STM32F072CBT6: crystal-less USB, flashed in-house over DFU, USB CDC.
- Line-based text commands. UID is readable. One status command returns relay states and sensor values together.
- DFU button. Spare ADC/GPIO on a 2.54 mm header.
- Relay driver is TBD62003 (not ULN2003: its ~0.9 V drop is too much at USB 5 V).
- Relay coils stay off before enumeration and on USB loss. Check worst-case VBUS (LISN coils ≈ 216 mA).

**Mechanical**
- Full bottom ground, M3 holes at 4 corners for a metal reference plate (**metal reference plate M3 standoff height ≥ 15 mm** to clear banana jack bottom nuts, confirmed 2026-12-11), connectors on one edge, a few standard outlines.

## 5. Change order CO-1 (sent to leader 12/11, no reply in repo yet)

**§1 LISN: raise to 60 V DC / 2.5 A**
- TVS: SMCJ36CA → SMCJ58CA (or equivalent).
- Reverse-polarity controller: 65 V class → 100 V class (LTC4359, LM5050-1). The TVS clamps at ~94 V, and a 65 V part fails first.
- MOSFET: keep 100 V if the margin against the ~94 V clamp is enough, otherwise move to 150 V.
- Current amplifier: high-side, CM ≥ 80 V (INA240 / INA290).
- Capacitors: all supply-side and port coupling caps ≥ 100 V.
- Mode relay: check that G2RL can break 60 V DC / 2.5 A. If it cannot, firmware rejects a mode switch when I > 0.1 A.
- Sensors, all on the supply side: voltage divider for 0–70 V, shunt with ≤ 0.1 V drop at 2.5 A, 2 NTCs (one near the air coil, one near the 45 µH bank).
- Silk: "MAX 60 V DC / 2.5 A".
- Pass: 2.5 A continuous at 60 V with no TVS leakage or heating, and an unchanged port impedance. V/I/T read within ±3 % of a DMM.

**§2 ISN**
- No PoE (silk "PoE 금지"). T4/T8 are transformer-coupled and stay unchanged.
- 2-wire ISN: add a series DC-block cap (≥ 1 µF, ≥ 100 V) between the common node and the receiver.
- Report the bus load with the ISN inserted (CAN min ≈ 45 Ω, RS-485 min 54 Ω).
- Pass: CM 150 ± 20 Ω and 9.5 dB unchanged; CAN 500 kbps and RS-485 error counts equal to direct connection; line DC unchanged.

**§3 Probe / preamp**
- Silk a name + QR per probe (H20-1, H10-1, H05-1, E-1). The name equals the calibration file name.
- Preamp/bypass switches on 2 HF3 relays; unpowered = bypass.
- Single USB cable. Add a boost converter if 5 V is short for the GALI bias.
- USB connection: option 1 is its own USB-C, option 2 is a cable to another board's spare GPIO. Report the cost difference.
- Add 2 L-shaped coordinate ruler boards (5 mm grid, A/B/C × 1/2/3) in spare panel space. Spacers stay as before.

**§4 Comb**
- Own USB-C; runs from a power bank.
- USB control of on/off, spacing and waveform.
- Buttons + LEDs for standalone use. Output is OFF at power-up.
- Regulated ECL supply. Store the first measured spectrum as the reference.

**§5 Default state** (unpowered or before enumeration): ports at 50 Ω, preamp bypassed, comb off, relay coils off.

**Report per item**
- Part changes (MPN, qty, Δprice) and affected boards/panels.
- How each pass criterion gets measured.
- Updated VAT-incl total (target 3.7M, cap 4.0M) and impact on 12/17.

## 6. BOM status

- `ai/bom_v1.csv` has 68 rows extracted from the leader report and is **pre-CO-1**.
- The leader reported $676.67 net. Recomputing unit × qty from the rows gives $694.71, so recheck.
- The leader's `consolidated_bom.csv` never reached this repo.

**Panels & Assembly (R1 ②안 + Addendum 3 unified ISN confirmed 2026-12-11)**
- P2 (12/17 send, **2L 1 oz / both sides 35 µm CONFIRMED 2026-12-11 — 2 oz comparison quote DELETED from RFQ**; rationale: H1 2.5 A ΔT ≈ 11.06 °C < 15 °C & drop ≈ 0.43 V, H3 2 W ≈ 76 °C, 1 oz favorable for CTRL LQFP-48 & USB-C fine pitch; **shrunk to `304 × 295 mm` via `P3-rev`**, 11 outlines / 9 unique models, **3×3 = 9 panels/980 mm sheet** vs prior 6):
  - **Vendor-assembled left zone (SMT + THT, 5 active units, 4 models)**: `LISN_MAIN` (175×125), **unified `ISN_T8` (145×100 mm, PC-switched 4-pair/2-pair mode; `ISN_T4` and `CTRL_3` DELETED!)**, `BMS_ISN` (80×55), `CTRL_1` (60×45, LISN), `CTRL_2` (60×45, unified ISN).
  - **Bare PCB + loose parts right zone (owner self-solders, 6 passive jig units, 5 models; 3 mm continuous vertical routing gap `x = 194–197 mm`)**: `150_50_LPad_x2`, `OSL_StarJig`, `IEC100_Term` (with baseline 20 dB ×2 attenuators for S1, 2512 2 W resistors + 4 SMA), `Limiter2_1`, `Limiter2_2`, `CoilJig`.
  - **Option A (+injection kit, quote only)**: `324 × 310 mm`, 14 outlines / 12 models, continuous vertical separation `x = 187–190 mm` (left 5 vendor SMT+THT / right 9 bare + loose), ALSO `3×3 = 9 panels/980 mm sheet` (2 mm horizontal margin — confirm with vendor).
- P1 (late-Dec send, 4L 1 oz, `245×194 mm`, 11 outlines / 10 models): **Bare PCB + loose parts (owner self-solders)**; Preamp Option 1 confirmed; add `+2` spare `STM32F072CBT6` and `+2` spare `USB4105-GF-A`.
- Each panel: 4 boards total (P2: 1 active-assembled + 3 bare; P1: 4 bare + 1 set loose parts + spares).
- **Unified `ISN_T8` pair-mode architecture (Addendum 3)**:
  - 4-pair mode (1G): 8 lines × `402 Ω × 2` series (`804 Ω/line`), all 8 to common node (`150.5 Ω`, ~9.5 dB).
  - 2-pair mode (100M, crane, **unpowered/pre-enum default**): Pairs 1&2 bypass 2nd `402 Ω` (`402 Ω/line` → `150.5 Ω`, ~9.5 dB); Pairs 3&4 disconnected from common node.
  - Switching: 4× small 5 V DPDT signal relays (8 symmetric poles, 1 per wire, on the **common-node side** after 1st `402 Ω` so RF relays are not needed; PhotoMOS ≤2 pF / linear / ≤2% impact allowed as evaluated alt; NO general MOSFETs/analog switches). All 4 coils driven by 1 `TBD62003` channel (`J_CTRL` Pin 7 `RLY_3`). Verify `CTRL_2` total VBUS < 500 mA. Retain 2× `G6K-2F-RF` data/shield RF relays on unified board. Jan tests verify CM 150 Ω, ~9.5 dB, LCL, and comm errors in BOTH modes.

**Setup-fee caution & RFQ targets (R1 2026-12-11)**
- Earlier setup-fee estimate may be low: public price tables quote **~70만 원** for single-side setup (<70 unique parts / <300 placements). Final budget decision uses actual vendor quotes.
- **Option B (T8 exclusion) DELETED** — `ISN_T8` is confirmed in baseline.
- Injection kit remains **Option A quote only** (owner decides after quote).
- Target vendors (owner sends Mon 12/14): **KMT (1st)**, **디바이스마트**, **아이씨뱅큐**. Quote options (updated 2026-12-11 — Panel 2 1 oz confirmed, 2 oz comparison deleted): (1) P2 active THT loose-parts delta, (2) Option A injection kit; separate line items for model-count fee, setup fee, and stencil.

**2×8 (16핀, 2.54 mm) 공통 제어 단자 D판.** 전체 핀 번호와 이더넷 측정기 연결은 [설계 표](../design/design.md#2026-12-12-판넬-2-d판-공통-제어-단자)에 있다. 릴레이 코일은 `+5V_VBUS → RLY_n`으로 연결하며 무전원 또는 미접속 상태에서 꺼진다.

**Deferred `[보류]` items (R2 2026-12-11)**
- `[보류]` LISN 60 VDC fuse interrupt rating (`0215005.MXP`) check → defer until **before purchasing a 60 V PSU** (`60 V 전원 구매 전 해결`, confirmed 2026-12-11; Jan acceptance uses in-house 24 V `LRS-24-350`).
- `[보류]` LISN SMA launch CPWG final trace-width verification → defer until PCB vendor stackup reply.
- **Software backlog (2026-12-11 §6)**: When saving measurement logs/results, record **ISN pair mode (`2-pair` / `4-pair`)** and **LISN mode (`5/50 µH`, `CM/DM/+선/−선/U4`)** together with the trace data.
- **R3 Gerber hold LIFTED (2026-12-11, Claude R3 PASS)**: Confirmed `744272222` (`WE-SL5`) `1(•)–2 / 4(•)–3` matches KiCad Library Issue `#2711` / MR `!4446`; `ISN_T8` & `BMS_ISN` Gerber hold lifted and Panel 2 (`304×295 mm`) R3 Gerber/Drill/CPL/ZIP package completed.
- **Budget decision rule (2026-12-11, Claude R3 §5)**: Decide after Monday 12/14 real vendor quotes; if total exceeds `4,000,000원`, move all **29 THT & edge-SMA parts** from vendor assembly to loose parts for 민서 hand-soldering (brings all 16 model scenarios under `4.0M`, max `3,994,268원`).

**Cost estimate (pre-CO-1)**
- VAT-incl: 2.63–4.38M, mid ≈ 3.50M.
- Mid per group (만원): LISN 62.3 · ISN 98.1 · balun/SOLT/pads 88.1 · probe/preamp/cal 62.1 · comb 14.6 · injection kit 24.4.

**RFQ draft**
- Lives in git (`f989cea`, BOM report §4).
- Regenerate it after CO-1. The old draft also dates final gerbers to 12/29–31, which conflicts with the 12/17 core-gerber plan.

**Known gaps vs spec**
1. L1: LISN protection parts are 36 V class.
2. P3, C2, C3: no MCU/USB for the preamp or comb (MCU qty 3 = LISN 1 + ISN 2).
3. P4: the L-shaped rulers are on no panel.
4. S2: no separate coil measurement jig unit is visible.
5. S1: the limiter is a 9 dB design.
6. The injection kit is in the BOM but outside the spec scope.
7. Panel vs dates: CTRL_1/2/3 and Balun/SOLT are due 12/17 but share P1 with probes and comb, which are due late Dec.
8. BOM-66 (and BOM-13, 19, 20, 57) used 0805 parts → **resolved by G3**: all 5 rows replaceable with 1206 (zero 0805 exceptions, Δ +$5.20–$5.38 USD).

## 7. Open questions for owner (updated after R1 + Addendum 3, 2026-12-11)

1. Is the crane cable shielded? (Hardware supports both either way.)
2. **Crane test noise-source direction (new open question)**: In the January crane test, is the suspected noise source the **PC / SMPS side** or the **crane sensor side**? This determines ISN orientation (EUT vs AE side) and the exact first live test setup.
3. **Answered (2026-12-11)**:
   - In-house cables/adapters confirmed: **LibreVNA SMA cables, SMA M-M adapters, USB-C data cables** (excluded from BOM).
   - In-house attenuators: **none** → `IEC100_Term` 20 dB ×2 attenuators (40 dB total, 2512 2 W Pi-pads) added to baseline for S1.
   - In-house PSU: **24 V (`LRS-24-350`)** used for Jan acceptance; 60 V continuous LISN load tests deferred (`보류(전원 구매 시)`), while LISN hardware stays 60 V / 2.5 A rated.
   - Owner self-solder tools confirmed: **flux, solder wick, hot air gun**.
   - **ISN T8**: **confirmed included** (Option B deleted).
   - **Injection kit**: **Option A quote only** — owner decides after seeing vendor quotes.
   - **Preamp USB**: **Option 1 (own USB-C + STM32F072)** confirmed.
   - **USB-loss relay hardware protection**: **deleted** (G2RL bypasses 45 µH bank, commutes ~0.14 mJ in tens of ns; keep firmware `I > 0.1 A` reject only).

## 8. Schedule

| When | What |
|---|---|
| 12/14–16 | quotes from 2–3 domestic vendors |
| 12/14–15 | LISN, ISN T4, protection, placement |
| 12/16 | USB control, 2-wire ISN, cal boards |
| 12/17 (Thu) | core gerbers: LISN, ISN T4, protection, USB control, 2-wire ISN, cal boards |
| week of 12/14 | PO (domestic e-tax invoice / research-fund card) |
| late Dec | probes, comb, probe cal line gerbers |
| Jan 2027 | delivery, photos, coil winding, LibreVNA acceptance |

- Fallback: if P1 is not ready on 12/17, send P2 first.
- Budget trim note (updated R1 2026-12-11): T8 is confirmed included (no Option B); injection kit is Option A quote only; ②안 self-solder split + P2 THT-loose / 1 oz copper quote options manage cost within 4.0M cap.

---

## 9. Completed work (merged from `ai/work/`)

- **D1** (Claude `[auto-fallback: sonnet]`): Built `doc/reports/emc-bench-flow/` (`index.html`, `report.css`, `flow.js`) in ATLAS offline `file://` format rendering `window.FLOW` (6-stage progress strip, dynamic owner/state filters, 4 review gates, chronological log). Supports optional `stage` field on `nextActions`/`reviewGates`. Browser visual/mobile check still `[unverified]`.
- **G1** (Gemini): Completed LISN 60 V / 2.5 A sourcing (`ai/work/G1.md`, **+$13.54 USD/LISN**):
  - TVS: `SMCJ60CA` ($1.03, DK 26k+, $V_R=60\text{ V}$, $V_C=96.8\text{ V}$) recommended over `SMCJ58CA` (leaks at 60 V continuous, DK 0 stock).
  - Reverse-polarity controller: `LTC4359CMS8#PBF` (MSOP-8, $7.77) + DS p.13 Fig.10 aux diodes (`MMSZ5231B-7-F`, `S1B-13-F`) for −72 V reverse / +100 V surge. **`LM5050-1` disqualified** (IN abs max −0.3 V, OR-ing only).
  - MOSFET: upgrade 100 V `IRLR3110ZTRPBF` → 150 V DPAK `IRFR4615TRLPBF` ($2.49, Δ+$0.06, +53 V clamp margin, 0.26 W @ 2.5 A).
  - Current sense: `INA241A3IDR` (SOIC-8, Gain 50, 110 V CM / 120 V abs max, $3.76) + `WSL2512R0200FEA` (20 mΩ 1% 1 W 2512, $0.49; 2.5 A → 50 mV / 2.50 V ADC; 0.1 A → 100 mV). `INA240` disqualified (DK 2027 ETA & 90 V abs max < TVS clamp); `INA290` SC70-5 secondary.
  - Sensors & divider: 2× TDK `B57621C5103J062` (1206 10 kΩ ±5% NTC, $1.07 ea); 0–70 V divider `TNPW1206200KBEEN` (200 kΩ 0.1% 200 V) + 2× `RT1206BRD0710KL` (10 kΩ 0.1%, 22:1 ratio).
  - **CRITICAL safety fixes**: (1) `BOM-44` 1.0 kΩ 2 W bleed resistor dissipates **3.6 W at 60 V** (burns up!) → replace with `CRM2512-FX-4701ELF` (4.7 kΩ 2 W, 0.77 W @ 60 V, Δ+$0.03); (2) Omron `G2RL-1-E` (DS J117-E1-17 p.4) breaks only **≈0.8 A @ 60 V DC** (<2.5 A) → **firmware `I > 0.1 A` interlock is MANDATORY**, and p.6 confirms `G2RL-1-E` is **8-pin** (not 5-pin as in `bom_v1.csv`).
  - Caps: `BOM-53/58/59` already ≥100 V (optional 250 V coupling cap `BOM-36` +$4.00); forbid `BOM-67` low-V caps on 60 V bus.
- **G2** (Gemini): Completed Preamp/Comb USB & review-fix sourcing (`ai/work/G2.md`, **+$79.01 USD total** = Preamp +$53.05 + Comb +$25.96):
  - Preamp USB Option 1 (own USB-C + `STM32F072CBT6`) vs Option 2 (spare GPIO/5 V cable): **Δ = +$11.62 USD**. **Strongly recommend Option 1** (Option 2 sharing LISN VBUS hits ~526 mA > 500 mA USB 2.0 limit and breaks standalone use/U3 UID).
  - Preamp bias from USB 5 V: `MCP1661T-E/OT` (SOT-23-5, 10 V) + `SRN4018-100M` + `B140-13-F` + π-LC → `MIC5209YM` (SOIC-8, 9.0 V low-noise LDO, 75 dB PSRR, saves ~45 mA VBUS vs `L78M09`; note `MIC5209` Vin max 16 V if 24 V external option is ever needed).
  - Preamp bypass: 2× TE HF3 `1462051-2` ($17.72 ea, 28.1 mA/ea, unpowered = NC-COM bypass; total BOM-03 qty 2 → 4). Active Preamp VBUS ~302 mA typ / ~325 mA @ 4.5 V (PASS <500 mA).
  - Comb USB/Mux/ECL: add `STM32F072CBT6`, USB CM choke, **2nd `AP2112K-3.3TRG1`** dedicated to RF/ECL with pulled-down `EN` (hardware-guaranteed Output OFF at power-up), 4× `PTS645SM43SMTR92 LFS` buttons, remove manual DIP `219-4LPST` (−$0.86); 8:1 spacing mux `SN74CBTLV3251DR` (1st) or `CD74AC151M96` (2nd, rejected slow `SN74LV4051A`); narrow pulse `SN74LVC1G08DBVR` + existing `NC7SZ14M5X` + 2:1 waveform switch `SN74LVC1G3157DBVR`; reviewer-missing **`MC10EPT20DG`** ($10.76, backup `MC100EPT20DG` $7.63); **BOM-24 XO fix** `ASV-16.000MHZ-E-T` (±100 ppm) → drop-in **`ASV-16.000MHZ-EJ-T`** (±20 ppm, Δ $0.00). Active Comb VBUS ~177 mA typ / ~25 mA standby (flag DNP power-bank keep-alive option for H4).
- **G3** (Gemini): Completed 0805→1206 replacements (`ai/work/G3.md`, **all 5 rows replaced with 1206, zero 0805 exceptions, Δ +$5.20–$5.38 USD**, also eliminates TDK NRND):
  - `BOM-13` → Coilcraft `1206CS-471XGRC` (Mouser $0.99, SRF 550 MHz typ, 490 mA, DCR 1.30 Ω; DK 1008 backup `744762247A`).
  - `BOM-19` (`ACM2012-900-2P-T002` is **NRND**) → Murata `DLW31SN900SQ2L` (Active 1206 4P, DK 76k+, $0.95 @1 / $0.781 @10; backup Würth `744232090`).
  - `BOM-20` → Taiyo Yuden `FBMH3216HM221NT` (1206, 220 Ω @ 100 MHz, 4.0 A, 20 mΩ DCR, DK $0.223 @10; backup `BLM31PG391SN1L`).
  - `BOM-57` → Yageo `CC1206JRNPO0BN102` (Active 1206 1 nF 100 V C0G, DK $0.31 @1 / $0.183 @10; avoid NRND `GRM3195C2A102JA01D`).
  - `BOM-66` → Yageo `RC1206FR-07(43R2/51R/95R3/120R/150R/0R)L` + Yageo `CC1206JRNPO9BN101` (1206 100 pF 50 V C0G, DK 36k+, $0.29 @1). **H4 layout rule**: place L2 GND antipad cutout under Panel 1 1206 RF resistors (RL 26.8–29.7 dB, |ΔAtten| ≤ 0.12 dB @ 1 GHz).
- **D2** (Claude Opus xhigh via CLI): Built & verified `doc/reports/emc-bench-schedule/` (`index.html`, `report.css`, `schedule.js`) in ATLAS offline `file://` format (day-by-day owner/panel timeline, `⚑ [제안 · 미확정]` badge on Panel-2-first proposal, Panel-2-only vs dual-panel comparison, budget bar + cut priority, R1–R4 gates). Note: completed right before the 14:39 payment-rule update (still mentions "후불 발주"; refresh during R4 if needed). Browser visual check `[unverified]`.
- **P1** (GPT 6.2 sol xhigh via CLI): Completed full plan & feasibility review (`ai/work/P1.md`):
  - **BOM v1 reconciliation solved**: `$694.71 − $676.67 = $18.04` is `BOM-60` (SMA ×41) priced at `$4.20` in CSV vs `$3.76` in archived model (`41 × $0.44`). Applying `$18.04` + G1–G3 (`$97.75–$97.93`) on the archived mid estimate puts rough pre-quote cost at **~372.5만 원** (slightly above 370만 원 target → treat injection kit as separate option).
  - **12/17 Panel 2-only verdict**: With current split, Panel 2 alone supports only passive/manual fixed-mode pre-tests (since `CTRL_1/2/3` and `Balun2P`/`SOLT_100R` sit on Panel 1). Recommend either moving core CTRL to 2L + securing early cal jig, OR explicitly limiting first-batch testing to manual fixed-mode until Panel 1 arrives. Also clarify panel qty = **4 total (1 assembled + 3 bare)**, not 5.
  - **Local CAD toolchain verified**: `KiCad 10.0.0` (`kicad-cli.exe` ERC/DRC/Gerber/Drill/Pos tested OK) + bundled Python 3.11.5 `pcbnew` (`C:\Program Files\KiCad\10.0\bin\python.exe`) + `Relay_THT:Relay_SPDT_Omron_G2RL-1-E` confirmed 8-pin (`10 → 16` THT pins for 2ea). Realistic 12/17 AI scope: native `.kicad_sch` s-expr drafts, footprint audit, initial placement, simple fixtures, automated ERC/DRC; manual human review/routing still needed for 60 V / 2.5 A creepage, ISN diff symmetry, and 50 Ω RF traces.
  - **Critical design/safety catches**: (1) `G2RL-1-E` coil de-energizing on **USB loss while 2.5 A flows** would break live DC — needs hardware/procedure safeguard before rated load; (2) G2 `MC10EPT20DG` D input is **pin 7** (pin 1 is NC, onsemi DS p.2); (3) LTC4359 Rev.F Fig.10 is on **p.12** (check D3 too); (4) 2-wire ISN 201 Ω/line gives **52.21 Ω** bus load with 2×120 Ω terminations (< RS-485 54 Ω min — verify); (5) S1 two external attenuators (≥40 dB) cannot be bought under PCB-only budget — verify in-house availability; (6) `fw/` & `CTRL`/cal board tasks need earlier scheduling before H4, and T8 ownership must be explicit in H2.
- **P4** (GPT 6.2 sol xhigh via CLI): Created `design/design.md` (`DRAFT, not binding until owner approves`) and `ai/work/P4.md` covering all **28/28** spec IDs (`L1–L6, I1–I6, P1–P5, C1–C4, S1–S3, U1–U4`) with G1–G3 verified numbers, test methods, pass values, conflict audit vs legacy BOM/CO-1, and owner sign-off checklist.
- **D3 (v1)** (GPT 6.2 sol xhigh via CLI): Built & Chrome-verified `doc/reports/emc-bench-bom/` (`index.html`, `report.css`, `bom-data.js`, `bom.js`) embedding all 68 v1 rows (458 pcs, $694.71 vs $676.67 flagged, 11 fix / 28 check / 29 ok) in offline `file://` ATLAS format with zero network requests and tested v2 version-switcher support. Ready for v2 append after `P2`.
- **P3** (GPT 6.2 sol xhigh via CLI): Completed verified panel re-split (`ai/work/P3.md`, `temp/P3/verify_panels.py` passed: 0 overlaps, ≥3.00 mm routing gap, 4 tooling holes + 3 fiducials):
  - **Panel 2 (12/17 send, 2L 2 oz, `339 × 310 mm`, 13 outlines / 10 unique models)**: `LISN_MAIN` (175×125), `ISN_T4` (100×145), `ISN_T8` (145×100), `BMS_ISN` (80×55), `Limiter2_1/2` (38×55 ×2), `150_50_LPad_x2` (45×60), `OSL_StarJig` (90×55), `IEC100_Term` (65×100, incl. 20 dB ×2 candidate space), **`CoilJig` (75×40, S2)**, and **`CTRL_1/2/3` (60×45 ×3, moved to common 2L PCB)**. Excludes injection kit from baseline (optional add-on expands Panel 2 to `363 × 323 mm`, +11,900 mm², +$48.57 direct parts).
  - **Panel 1 (late-Dec send, 4L 1 oz, `245 × 194 mm` ≤ 254×194, 11 outlines / 10 unique models)**: `Balun2P` (80×55), `SOLT_100R` (80×55), `Preamp_GALI74` (90×60, Option 1 USB+Boost+2×HF3), `H20-1`/`H10-1`/`H05-1`/`E-1` (115×72 group), `ProbeCalLine` (65×100), `CombGen` (55×75, USB+buttons+mux+ECL), and **nested `Ruler_L1/L2` (45×45 L-shape ×2, 4.24 mm separation, P4)**.
  - Panel qty clarified: **4 boards total per panel = 1 assembled + 3 bare** (confirm 10-model panel limit & panel-delivery rules with vendor). Dropping `ISN_T8` shrinks Panel 2 to `294 × 298 mm` (or `287 × 298 mm` with `CTRL_3`).
- **P2** (GPT 6.2 sol xhigh via CLI): Completed `ai/bom_v2.csv` (81 rows, 516 pcs, **$757.11 USD** net parts, verified via `temp/P2/verify_bom_v2.py`), `ai/work/P2.md`, and Korean vendor RFQ `ai/work/P2_rfq.txt`:
  - **v1 discrepancy reconciled**: `$694.71 − $676.67 = $18.04` (`BOM-60` SMA 41ea `$4.20` vs `$3.76`).
  - **Baseline VAT-incl KRW estimate** (full spec, excl. injection kit, incl. T8 + Preamp Opt.1 + 100% 1206 + CoilJig + L-rulers + CTRL on P2): low 2,843,308 / **mid 3,720,968** (+20,968 over 3.7M target, +279,032 below 4.0M cap) / high 4,622,132.
  - **Quote options in `P2_rfq.txt`**:
    - **Option A** (+injection kit, P2 → 363×323 mm, 16 units/13 models): $805.68, mid **3,895,724원**.
    - **Option B** (−ISN T8, P2 → 294×298 mm): $669.93, mid **3,431,567원** (−CTRL_3 too: 3,390,913원; defers I1 1 GbE).
    - **Option C** (SMT outsource + in-house THT/SMA soldering, full spec kept): $757.11, mid **3,406,918원** (−314,050원 vs turnkey).
  - Preamp USB Opt.1 vs Opt.2 Δ recalculated with 1206 choke/bead = **+$12.35 USD** (~24,268원 VAT incl).
  - **Gate R1 reached**: `P2` + `P3` complete. **Do NOT assign H1–H3 until 민서 approves R1.**
- **R1 Conditional Pass (2026-12-11, Claude R1 + 민서)**: `design/design.md` approved (minus USB-loss relay hw circuit; Jan acceptance at 24 V, 60 V load test deferred), Assembly ②안 confirmed, T8 confirmed (Option B deleted), `IEC100_Term` 20 dB ×2 attenuators (2512 2 W) added to baseline, +2 STM32/+2 USB-C Panel 1 spares added, RFQ targets KMT/디바이스마트/아이씨뱅큐 (Mon 12/14). Cleared to revise `design.md`/`P2`/`D3` and launch `H1`, `H2`, `H3` → next gate **R2** (LISN schematic).
- **P4-rev** (Gemini): Approved binding `design/design.md` (`승인됨 · 2026-12-11 · 민서`, `DRAFT` removed; USB-loss relay hw circuit deleted with 0.14 mJ commutation rationale; L1/L5 60 V load tests marked `보류(전원 구매 시)` with Jan 24 V acceptance; S1 `IEC100_Term` 20 dB ×2 2512-2W Pi-pads baseline; T8 & Preamp Option 1 & Assembly ②안 & 12-pin `J_CTRL` header recorded).
- **Addendum 3 (2026-12-11, 민서 + Claude)**: Unified `ISN_T4` and `ISN_T8` into one PC-switched 4-pair/2-pair `ISN_T8` (`145×100 mm`, 4× small 5 V DPDT signal relays on common-node side, default unpowered = 2-pair, `ISN_T4` & `CTRL_3` deleted, Panel 2 active boards `7 → 5`); fix `D4` LISN scene (split into one-time 40 dB safety check vs direct routine measurement — NO external `Limiter2` stacked on LISN!) and update `D4` ISN to unified board in 2-pair crane mode.
- **P4-rev2** (Gemini): Updated approved `design/design.md` (`I1–I4, I6, U1–U2, U4`, Panel 2 active 5 boards, `J_CTRL` Pin 7 `RLY_3` = ISN pair mode) for Addendum 3 unified `ISN_T8`.
- **D4 Update 2 & `ai/ref/` Security (2026-12-11)**: Added `ai/ref/` to `.gitignore` and `README.md` (read-only confidential reference; ZERO numbers/tables/text copied into repo or `doc/`). Updated `D4` scenes to show 1 measurement desktop PC connected via 2 USB cables (LibreVNA + CTRL), a visually distinct crane control panel PC (`충돌방지 PC`), and standalone `doc/reports/emc-bench-guide-3d/sensor-pala720.js` (simplified visual silhouette + public Ouster OS1-32 top, cables entering bottom connector) with a public-release generic-box switch.
- **G4** (Gemini): Completed unified `ISN_T8` pair-mode switching sourcing (`ai/work/G4.md`, verified via `temp/G4/verify_g4.py`):
  - **1st pick**: **TE/Axicom `IM03GR`** (`1-1462037-4`, SMD GW `10×6×5.65 mm`, KiCad 10 stock footprint `Relay_SMD:Relay_2P2T_10x6mm_TE_IMxxG`, 5 V / `28.1 mA` / `178 Ω` / `140 mW`, must-operate `≤3.75 V`, `Coff ≤ 1 pF`, `<50 mΩ`, DK 30k+ / Mouser 120k+, `$3.58 @1 / $3.19 @10` → 4× = **`$14.32 USD`**) + 1× local flyback diode **`S1B-13-F`** (`+$0.26`, shared with LISN). (Rejected `G6K-2F-DC5` due to 4.00 V 80% must-operate margin loss at 4.5 V/high-T + `$20.12`; PhotoMOS rejected: no low-Coff SOP Form-B for U4 unpowered 2-pair default, `AQY221N2S` `Ron` +2.08% > 2% & 3–5× cost.)
  - **`CTRL_2` USB VBUS budget PASS**: 2× `G6K-2F-RF-DC5` (42.2 mA) + 4× `IM03GR` (112.4 mA) + MCU/LED (34.4 mA) = **`188.9 mA` nominal / `223.3 mA` worst-case ≪ 500 mA** (pre-enum `34.4 mA` < 100 mA). Recommend paralleling 2 channels of `TBD62003` on `CTRL_2` internally for `RLY_3` ($0.00, keeps 12-pin `J_CTRL` unchanged) + local `S1B-13-F` on `ISN_T8`.
- **H3** (Gemini): Completed all 5 Panel 2 loose self-solder fixture KiCad 10.0 projects (`hw/fixtures/{limiter2,iec100_term,lpad_150_50,osl_starjig,coil_jig}` + shared local libs, `ai/work/H3.md`) — **ALL 5 PASS `kicad-cli` with 0 ERC errors, 0 ERC warnings, 0 DRC errors, 0 unconnected nets**:
  - `IEC100_Term` (`65×100 mm`): 2× identical 20 dB 2 W 2512 Pi-pads (`2× CRGP2512F120R ||` + `CRM2512-FX-2490ELF` 249 Ω + `2× CRGP2512F120R ||`) give **40.35 dB** 2-stage cascade (RL 43.0 dB, −7.34 dBm @ 2 W input < −5 dBm LibreVNA limit); hottest resistor 0.822 W (41% derated, ΔT +37 °C @ 2 oz / +50.9 °C @ 1 oz — both safe!).
  - Exact BOM v2.1 delta for `P2-rev2`: `CRGP2512F120R` ×8, `CRM2512-FX-2490ELF` ×2 (E24 backup `CRGP2512F240R`), Edge SMA `142-0701-851` +4, `BOM-36` +1 (250 V DC-block on `IEC100_Term`), `BOM-65` +2 (`330 Ω` on `lpad_150_50`).
  - `lpad_150_50` verified exact 150↔50 Ω match (`RL 57.7/63.1 dB`, IL `9.98 dB` vs `9.96 dB` theoretical min for 150↔50 Ω); `limiter2` verified `"증폭기 직결 금지"` silk; `coil_jig` verified 48×26 mm DUT cradle + on-board O/S/50 Ω/Thru cal strip.
- **D3 (v2)** (GPT 6.2 sol xhigh via CLI): Updated `doc/reports/emc-bench-bom/` to default to BOM v2 (81 rows, 516 pcs, $757.11, 56 ok / 25 check / 0 fix, 4 budget scenarios) while preserving v1 (68 rows, corrected $18.04 SMA reconciliation) and interactive v1→v2 diff (+17 / −4 / ~35, +$62.40). Verified via Python `Decimal`, `node --check`, and Chrome `file://` (0 console errors, 0 external requests, 6 viewport widths).
- **D4 (Addendum 3 & D4 Update 2 integrated)** (`D4-sensor` + `D4-fix-ISN` + `D4-fix-LISN` + `D4-fix-app`, GPT 6.2 sol + Gemini): Updated & Chrome `file://`-verified `doc/reports/emc-bench-guide-3d/` (`index.html`, `report.css`, `parts-lib.js`, `sensor-pala720.js`, `sample-lisn.js`, `sample-isn.js`, `app.js`, vendored `three@0.147.0`):
  - Top banner `"형태 예시입니다. 최종 설계 아님"` + KiCad 3D `.glb` swap hook preserved.
  - Products (2/8 ready): `lisn` (`175×125 mm`, 4 SVG blocks) and **unified 4-pair/2-pair `isn-t8`** (`145×100 mm`, 4× DPDT pair relays + 2× RF relays, 4 SVG blocks; deleted legacy `ISN T4` removed everywhere).
  - Usage scenes (3/7 ready, Step 1 always `"시험 대상을 끈 채로 바탕 노이즈 측정"`): split LISN into **`scene-lisn-safety`** (one-time 20 dB ×2 = 40 dB safety check, NO external Limiter2 stacked!) and **`scene-lisn-normal`** (direct 50 Ω coax to LibreVNA) + **`scene-isn`** (unified `ISN_T8` in 2-pair crane mode).
  - Dual-PC layout (1 measurement desktop PC with 2 USB cables → LibreVNA & CTRL + visually distinct crane control panel PC `충돌방지 PC`) and bottom-connector sensor routing (`sensor-pala720.js`, simplified visual silhouette + public Ouster OS1-32 top).
  - Public-release sensor switch (`상세 모형` ↔ `공개용 일반 상자`) preserves step/camera state and degrades gracefully to `generic` if `sensor-pala720.js` is omitted. Verified: `node --check` 5/5 PASS, Chrome `file://` 0 console errors / 0 exceptions / 0 external requests, 0 confidential `ai/ref/sensor/` strings.
- **P3-rev** (GPT 6.2 sol xhigh via CLI): Updated `ai/work/P3.md` and `temp/P3/verify_panels.py --alternatives` (0 overlaps across all 55 / 55 / 91 pair checks, ≥3.00 mm routing gap, 4 tooling holes + 3 fiducials):
  - **Panel 2 shrunk (`339×310 → 304×295 mm`, −14.66% gross area)** after deleting `ISN_T4` and `CTRL_3`: 11 outlines / 9 models, straight vertical separation (`x = 194–197 mm`) between left 5 vendor SMT+THT active units and right 6 bare+loose passive jigs; **980 mm working-sheet yield jumps `6 → 9 panels` (`3×3`, +50%)**, cutting proportional sheet cost by 33⅓% (330k → 220k원 VAT incl, or ~281.6k원 by area).
  - **Option A (+injection kit, quote only)**: shrunk `363×323 → 324×310 mm`, 14 outlines / 12 models, vertical separation (`x = 187–190 mm`), also fits `3×3 = 9 panels/980 mm sheet` (2 mm horizontal margin — confirm with vendor).
  - **Unified `ISN_T8` floorplan check**: 4× `IM03GR` courtyards (`8.5×10.5 mm`) fit cleanly in `72×22 mm` with `9.50 mm` spacing and 0 reservation overlaps. **Flagged for H2**: check 1 GbE rating of `RJHSE5380` (datasheet lists 100BASE-T) and `1984633` (100 Mbit/s).
- **H1 (`hw/lisn/`, `STATUS: blocked` — Gate R2 review package ready)** (GPT 6.2 sol xhigh via CLI): Completed `LISN_MAIN` (`175×125 mm`, 2L 2 oz, 60 V / 2.5 A rated) KiCad 10.0 schematic, routed PCB, netlist, local library, and SVG export (`ai/work/H1.md`):
  - **Independent `kicad-cli` 10.0.0 verification**: **0 ERC errors/warnings, 0 DRC errors/warnings, 0 unconnected items, 0 schematic–PCB parity issues** (87 parts, 62 nets, 63 GND vias, 32/32 power paths routed, min width `1.25 mm`, 0 `.lck` files).
  - **2 oz vs 1 oz copper thermal calc (2.5 A continuous, Brooks–Adam IPC-2152)**: `1 oz max ΔT = 11.06 °C` (5 µH copper loss `1.080 W`), `2 oz max ΔT = 5.53 °C` (loss `0.538 W`). **Recommends 2 oz baseline + 1 oz comparison quote** on Mon 12/14 RFQ (adopt 1 oz only after 24 V/2.5 A thermal equilibrium test).
  - **BLOCKED reason (Gate R2 decision required)**: Spec `L3` requires selecting 4 PC modes (`CM`, `DM`, `+선`, `−선`) AND Spec `U4` requires unpowered 50 Ω safe termination. With 2× SPDT HF3 (`1462051-2`) relays (`K3/K4`), the schematic implements `CM`, `DM`, and unpowered `49.87 Ω` termination, leaving `+선` and `−선` individual selection unimplemented.
  - **BOM deltas & R2 checks recorded for R2/R3**: `BAV99-QR` 1→2, `1729128` 1→2, `1581-02` 1→2 pairs, `S1B-13-F` 1→5, plus 12 `ADD` parts (LTC4359 Fig.10 `C1, D3, D4, D6, D7, R2` + RF attenuator/limiter `R9, R10, R25, R27, R28, R29`); verify `0215005.MXP` 60 V DC interrupt rating at R2.
- **P2-rev2 (`ai/bom_v2.csv`, `ai/work/P2.md`, `ai/work/P2_rfq.txt`)** (GPT 6.2 sol xhigh via CLI): Updated to **BOM v2.1** (verified `temp/P2/verify_bom_v2.py` EXIT 0, **Option B completely deleted**):
  - **Totals**: **84 rows · 480 pcs · $720.78 USD** net (`vendor_asm_qty`: 184 pcs / `$308.15` on Panel 2 left 5 active boards; `loose_qty`: 296 pcs / `$412.63` on Panel 2 right 6 jigs + Panel 1 + `+2 STM32F072CBT6` / `+2 USB4105-GF-A` spares; includes `G4` 4× `IM03GR` + 1× `S1B-13-F` and `H3` 20 dB ×2 attenuator + fixture deltas; excludes in-house cables/adapters). Option A add-on = `+$48.57` (`$769.35` total).
  - **VAT-incl KRW estimate `[unverified]` (3.7M target / 4.0M cap)**:
    - Baseline ②안 (archive setup): `2,167,897 / 2,730,858 / 3,331,352원`
    - **Baseline ②안 (public 70만 원 setup)**: `2,827,897 / 3,280,858 / 3,771,352원` (with whole-P2-sheet billing: high `3,925,352원`, still `74,648원` under 4.0M cap!)
    - **Option A (public 70만 원 setup)**: `2,917,374 / 3,376,300 / 3,873,612원` (whole-sheet high `4,027,612원` — `+27,612원` over cap; moving active THT to loose saves `~187,330원` mid / `113.9k–271.8k원`).
  - **Ready-to-send Mon 12/14 RFQ (`ai/work/P2_rfq.txt`)** for **KMT (1st), 디바이스마트, 아이씨뱅큐**: ②안 baseline (`304×295 mm`, 11 outlines/9 models, 4 panels, 1 left-zone assembled + 3 bare), 3 separate quote options (active THT loose delta, 2 oz vs 1 oz copper, Option A `324×310 mm`), itemized setup/model/stencil/AOI fees, and updated payment/Jan-2027 delivery terms. Note: `H1` BOM deltas (`S1B-13-F` +4, `ADD` 12 parts, etc.) held for post-R2/R3 final PO reconciliation.
- **H2-B (`hw/isn/bms_isn/`, `STATUS: done`)** (Gemini): Completed 2-wire `BMS_ISN` (`80×55 mm`, 2L, Vendor SMT+THT) KiCad 10.0 schematic, routed PCB, local library, and RS-485/CAN bus load analysis (`ai/work/H2_bms.md`, `temp/H2-B/bms_isn_analysis.py`):
  - **Independent `kicad-cli` 10.0.0 verification**: **0 ERC errors/warnings, 0 DRC errors/warnings, 0 unconnected items, 0 schematic–PCB parity issues** (exact `0.000 mm` differential skew across all pairs, local `B.Cu` keepout under `CM_NODE`, 12 populated BOM parts = exact 1:1 match to `ai/bom_v2.csv`, `Δ BOM = $0.00`, + 4 DNP 0 Ω bypass sites `R5–R8`, 0 `.lck` files).
  - **RS-485 ≥ 54 Ω DC bus load resolved**: `100 nF 100 V C0G` (`C1/C2`) ahead of each line's `201 Ω` (2× `402 Ω` ||) + `1 µF 100 V X7R` DC-block (`C3`) yields **`60.00 Ω` DC bus load** (`≥54 Ω` RS-485 & `≥45 Ω` CAN, `0.000 V` DC shift, `0 V` DC bias on `C3`), full-band `150 kHz–30 MHz` `|Z_CM| = 147.79–148.77 Ω` (`150 ± 20 Ω` PASS) and `VDF = 9.57–9.58 dB`, and resistive `52.21 Ω` AC transition load (`f_c = 7.92 kHz`, 7.4× RS-485 Rx margin, +16% CAN margin).
- **H2-A (`hw/isn/isn_t8/`, `STATUS: done`)** (GPT 6.2 sol xhigh via CLI): Completed unified 4-pair/2-pair PC-switched `ISN_T8` (`145×100 mm`, 2L 2 oz, Vendor SMT+THT) KiCad 10.0 schematic, routed PCB, local library, netlist, and math check (`ai/work/H2_isn_t8.md`, `temp/H2-A/verify_isn_t8_math.py`):
  - **Independent `kicad-cli` 10.0.0 verification**: **0 ERC errors/warnings, 0 DRC errors/warnings, 0 unconnected items, 0 schematic–PCB parity issues**, 0 `.lck` files, `< 0.01 mm` intra-pair breakout skew, local `B.Cu` keepout under `CM_NODE`, and both EUT/AE `"PoE 금지"` silk markings verified in silkscreen plot.
  - **Exact Addendum 3 + G4 compliance**: 4× `IM03GR` in `P3`'s `72×22 mm` zone (`9.50 mm` courtyard spacing) + local `S1B-13-F` on `RLY_3` (Pin 7), 2× `G6K-2F-RF-DC5` data/shield relays (`RLY_1/RLY_2`) with 49.9 Ω unselected termination, unpowered default = **2-pair Data mode**, BOTH modes calculate **`150.5 Ω` / `9.57 dB`** (`Vr/Ve = 0.33223`), and `CTRL_2` VBUS = **`188.9 mA` typ / `223.3 mA` max** (`276.7 mA` headroom under 500 mA).
  - **Flagged for R2/R3**: Check 1 GbE connector grade (`RJHSE5380` rated 100BASE-T, `1984633` rated 100 Mbit/s — verify whether to test in Jan or swap same-footprint Cat5e/Cat6 shielded RJ45 before R3).
- **D3-rev (v2.1)** (GPT 6.2 sol xhigh via CLI): Updated `doc/reports/emc-bench-bom/` to default to BOM v2.1 (84 rows, 480 pcs, `$720.78`, vendor 184 / `$308.15` vs loose 296 / `$412.63` delivery filter, 0 Option B mentions in v2.1, 700k setup scenarios, preserving v1 & v2 snapshots + diffs). Verified via Python `Decimal`, `node --check`, and Chrome `file://` (0 console errors, 0 external requests, 6 viewport widths).
- **R2 Conditional Pass (2026-12-11, Claude R2 + 민서)**: `H1(LISN)` passes conditionally once **L3 `+선`/`−선` individual selection** is added (`spec/spec.md` L3 unchanged):
  1. Add `K_LINE` (`G6K-2F-RF-DC5` DPDT ×1: Pole 1 `+선` NC→Hybrid A / NO→P; Pole 2 `−선` NC→Hybrid B / NO→N; unpowered=Hybrid), `K_PM` (`G6K-2F-RF-DC5` DPDT ×1: selects P or N to Direct Bus while terminating the unselected line in `49.9 Ω`), and `K_OUT` (TE HF3 `1462051-2` ×1: selects Hybrid Bus vs Direct Bus → Limiter → SMA, preserving existing `K3/K4` CM/DM HF3 and unpowered SMA 50 Ω U4). Drive `K_LINE`+`K_OUT` on `RLY_5` (`LINE_MODE`) and `K_PM` on `RLY_6` (`PM_SEL`). Verify 4 modes, unselected 50 Ω, unpowered SMA 50 Ω via netlist + S11 calc, and verify `CTRL_1` worst-case USB VBUS < 500 mA.
  2. Upgrade common `J_CTRL` header `2×6 (12-pin) → 2×8 (16-pin)` (`RLY_5`, `RLY_6`, `GND`, `RLY_7` on pins 13–16; `ISN_T8` keeps pins 1–12 unchanged, upgrades mating header to 2×8; reflected in new common `CTRL_1/2` board `hw/ctrl/`).
  3. Panel 2 copper `2 oz / 1 oz`: owner chooses after seeing vendor quote difference (`1 oz` also acceptable at ΔT ≈ `11.06 °C` @ 2.5 A).
  4. Deferred `[보류]`: 60 VDC fuse interrupt rating (until 60 V test) and SMA launch CPWG (until vendor stackup reply).
  5. Update BOM (`ai/bom_v2.csv`) & Mon 12/14 RFQ (`ai/work/P2_rfq.txt`) with `+2 G6K-2F-RF-DC5`, `+1 HF3`, `16-pin headers` (≈ `+13만 원`), then refresh `D3` BOM web page.
- **P4-rev3 (`design/design.md`, `ai/work/P4.md`)** (Gemini): Updated approved `design/design.md` with R2 conditional-pass decisions (L3 `K_LINE`/`K_PM` G6K ×2 + `K_OUT` HF3 ×1 + 49.9 Ω unselected termination + U4 unpowered 49.87 Ω SMA, 2×8 16-pin `J_CTRL`, `[보류]` 60 VDC fuse interrupt & SMA CPWG, 2 oz/1 oz quote-based owner choice; verified 28/28 spec IDs intact, `spec/spec.md` untouched).
- **Claude Independent Review of H3 (2026-12-11)**: **`H3` (`hw/fixtures/` 5 boards) PASSED (`Claude 검토 통과`)**. Pre-Gerber R3 checklist item: **거버 전 실크 겹침 정리**. Mechanical rule added: **기준판 스페이서 ≥ 15 mm (바나나 잭 하단 너트 간섭 방지)** (reflected in `STATE.md` & `D4`). RFQ pending addition: **판넬 1 금액 고정 조건 문장** (waiting for 민서's exact wording to insert into `ai/work/P2_rfq.txt`).
- **H2-A-hdr (`hw/isn/isn_t8/`, `STATUS: done`)** (Gemini): Upgraded `J9` (`J_CTRL`) on unified `ISN_T8` to **2×8 (16-pin, `61301621121`)** keeping pins 1–12 100% identical + pin 15 `GND` + pins 13/14/16 `NC`, preserving `0.00 mm` skew. Independent `kicad-cli`: **0 ERC / 0 DRC / 0 unconnected / 0 parity**, `verify_isn_t8_math.py` PASS, 0 `.lck` files.
- **P2-rev3 (`ai/bom_v2.csv`, `ai/work/P2.md`, `ai/work/P2_rfq.txt`, `STATUS: done`)** (GPT 6.2 sol xhigh via CLI): Updated to **BOM v2.2** reflecting R2 additions (`+2 G6K-2F-RF-DC5`, `+1 1462051-2` HF3, `4× 61301621121` 16-pin `J_CTRL` headers, `+2 49.9 Ω`, `+2 S1B-13-F`, `+16` THT pins → R2 delta `+$71.58` / `+140.7k원` parts / `+157.5k원` mid incl. labor; verified `verify_bom_v2.py` EXIT 0, 0 Option B):
  - **Totals**: **85 rows · 487 pcs · $792.36 USD** net (`vendor_asm_qty`: 191 pcs / `$379.73`; `loose_qty`: 296 pcs / `$412.63`; Option A `+$48.57` → `$840.93`).
  - **VAT-incl KRW `[unverified]` (3.7M target / 4.0M cap)**:
    - Baseline ②안 (archive setup): `2,311,998 / 2,888,389 / 3,503,570원`
    - **Baseline ②안 (public 70만 원 setup, 9-panel)**: `2,971,998 / 3,438,389 / 3,943,570원` (mid `< 3.7M`, standard high `< 4.0M`; whole-sheet high `4,097,570원`, THT-to-loose saves `118.3k / 195.3k / 283.3k원` → drops whole-sheet high to `3,814,320원`!).
    - Option A (public 70만 원 setup, 9-panel): `3,061,475 / 3,533,831 / 4,045,829원` (THT-to-loose whole-sheet high `3,916,579원`).
  - `P2_rfq.txt` updated for Mon 12/14 send (KMT 1st, 디바이스마트, 아이씨뱅큐; stock-check `G6K ×4`, `HF3 ×5`, `IM03GR ×4`; 2 oz / 1 oz owner chooses after quote). Pending verbatim insertion of 민서's **"판넬 1 금액 고정 조건"** sentence once provided.
- **D3-rev2 (v2.2)** (GPT 6.2 sol xhigh via CLI): Updated `doc/reports/emc-bench-bom/` to default to **BOM v2.2** (85 rows, 487 pcs, `$792.36` net, vendor 191 / `$379.73` vs loose 296 / `$412.63`, R2 delta `+$71.58` / `+7` pcs, Option A `$840.93`, 0 Option B in v2.2, preserving `v1`/`v2`/`v2.1` byte-for-byte with interactive diffs). Verified via Python `Decimal`, `node --check`, and Chrome `file://` (0 console errors, 0 exceptions, 0 external requests, 6 viewport widths).
- **Owner Decision — Panel 2 Copper 1 oz Confirmed (2026-12-11, 민서)**: Confirmed **Panel 2 = 1 oz (both sides 35 µm)** and **deleted the 2 oz comparison quote from RFQ** (rationale: H1 2.5 A ΔT ≈ 11.06 °C < 15 °C & drop ≈ 0.43 V, H3 2 W ≈ 76 °C, CTRL LQFP-48 & USB-C fine-pitch advantage). Updating `design/design.md`, `hw/lisn/` stackup, `P2` bare-PCB cost model & RFQ, and `D3` page.
- **D4 Stage 1 (`tools/export_3d.py`, `doc/reports/emc-bench-guide-3d/`, `ai/work/D4.md`)** (Gemini): Completed KiCad 10.0 GLB export pipeline and Stage 1 viewer upgrade (`node --check` 10/10 PASS, Chrome `file://` 0 console errors / 0 exceptions / 0 external reqs, 0 confidential strings):
  - Created reusable `tools/export_3d.py` exporting real KiCad 10.0 `.glb` + offline `.glb.js` wrappers (`models/manifest.js`, vendored `three@0.147.0` `vendor/GLTFLoader.js`, 0 `fetch()`). Exported 8 real KiCad GLBs (`1.5–4.0 MB` each: `lisn`, `isn-t8` [16-pin updated], `bms-isn`, `limiter`, `iec100`, `lpad`, `osl`, `coil-jig`).
  - Added orchestrator-owned `doc/reports/emc-bench-guide-3d/board-status.js` (status badges: `Claude 검토 통과` for H3 5 jigs, `배치 완료` for `isn-t8`/`bms-isn`, `재작업 중` for `lisn` until `H1-rev-wrap` refresh, `설계 전` for `ctrl`/`probe-preamp`/`comb`) + clear `KiCad 실물` vs `형태 예시` badges and 3D stage pills.
  - Applied mandatory **≥ 15 mm brass M3 standoffs** (banana jack bottom-nut clearance) across all KiCad & example boards, preserved hover inspection, clickable block SVG schematics, all 3 existing scenes, and public sensor switch. Ready for Stage 2 (`probe-preamp`, `comb`, Panel 1 `balun/SOLT` + remaining 4 scenes → Gate R4).
- **P4-rev4 (`design/design.md`, `ai/work/P4.md`)** (Gemini): Updated approved `design/design.md` with **Panel 2 1 oz (35 µm) confirmed** (2 oz comparison quote removed, full thermal & fine-pitch rationale), `H3` Claude pass + pre-Gerber silk cleanup, and `≥ 15 mm` metal reference plate M3 standoff rule (28/28 spec IDs intact, `spec/spec.md` untouched).
- **H1-rev / H1-rev-wrap (`hw/lisn/`, `ai/work/H1.md`, `STATUS: done`)** (GPT 6.2 sol + Gemini wrap): Completed R2 rework (`K_LINE` G6K + `K_PM` G6K with 49.9 Ω unselected termination + `K_OUT` HF3 + 2×8 16-pin `J_CTRL1` `RLY_5=LINE_MODE`/`RLY_6=PM_SEL`) AND confirmed **1 oz (35 µm)** copper stackup (0.035 mm Cu / 1.50 mm FR-4 core / 1.60 mm total):
  - **Independent `kicad-cli` 10.0.0 verification**: **0 ERC errors/warnings, 0 DRC errors/warnings, 0 unconnected items, 0 schematic–PCB parity issues**, 96 parts / 73 nets / 1,272 segments / 151 vias (88 GND vias), 0 `.lck` files.
  - **L3 5-mode RF verification (`verify_l3_modes.py` EXIT 0)**: Unpowered/U4 `49.873 Ω` (`−24.27 dB` worst S11), CM `−18.88 dB` (`52.72 dB` sep, DM→`49.9 Ω`), DM `−18.88 dB` (`52.72 dB` sep, CM→`49.9 Ω`), `+선` `−18.80 dB` (`51.86 dB` sep, N→`49.9 Ω`), `−선` `−18.80 dB` (`51.86 dB` sep, P→`49.9 Ω`).
  - **`CTRL_1` USB 500 mA budget PASS**: Pre-enum `31.89 / 40.93 mA` (<100 mA), worst valid `5 µH + −선` = **`263.46 / 311.21 mA`** (`188.79 mA` headroom), fault all-7-coils-ON = `321.36 / 378.92 mA` (`121.08 mA` headroom).
  - **1 oz thermal (32/32 paths, min width 1.25 mm @ 2.5 A)**: max ΔT = **`11.06 °C`** (<15 °C PASS), 5 µH drop **`0.432 V`** / `1.080 W`, 50 µH drop `0.331 V` / `0.829 W`. `[보류]` items retained: 60 VDC fuse interrupt rating (at 60 V test) and SMA CPWG final width (1 oz nominal ref `55.29 Ω` — confirm after vendor stackup reply).
- **P2-rev4 (`ai/work/P2.md`, `ai/work/P2_rfq.txt`, `STATUS: done`)** (GPT 6.2 sol xhigh via CLI): Applied **Panel 2 1 oz (35 µm) confirmed** and **deleted 2 oz comparison quote from `P2_rfq.txt`** (Section 2 now 2 options: active THT loose delta, Option A; BOM v2.2 unchanged at 85 rows / 487 pcs / `$792.36` net; `verify_bom_v2.py` EXIT 0):
  - 1 oz bare PCB factor (`5/6` reversing 20% 2 oz surcharge `[unverified]`) saves `24.4k / 36.7k / 51.3k원` (9-panel) or `36.7k / 55.0k / 77.0k원` (whole sheet) VAT incl.
  - Updated VAT-incl KRW (70만 원 public setup, 9-panel): Baseline ②안 `2,947,553 / 3,401,723 / 3,892,236원`; Option A `3,037,030 / 3,497,165 / 3,994,496원` (both < 4.0M cap!). Whole-sheet high `4,020,570원` (Option A `4,122,829원`) drops cleanly under 4.0M via THT-to-loose (`−118.3k / −195.3k / −283.3k원`). Still awaiting 민서's verbatim **"판넬 1 금액 고정 조건"** sentence for `P2_rfq.txt`.
- **H2-CTRL (`hw/ctrl/ctrl_common/`, `ai/work/H2_ctrl.md`, `STATUS: done`)** (Gemini): Completed common 2-layer `60.00 × 45.00 mm` Panel 2 USB control board (`CTRL_1` LISN R2 & `CTRL_2` unified `ISN_T8`):
  - **Independent `kicad-cli` 10.0.0 verification**: **0 ERC errors/warnings, 0 DRC errors/warnings, 0 unconnected items, 0 schematic–PCB parity issues**, 49 footprints (45 BOM parts + 4 M3 holes), 63 nets, 0 forbidden packages (`LQFP-48`, `SOIC-16`, `SOT-23-5/6`, `1206`, `USB-C`, `2.54 mm THT`), 0 `.lck` files, pure `F.Cu` USB diff pair `Δ = 0.244 mm`.
  - **16-pin `J_CTRL` (`61301621121`) + 7-ch `TBD62003AFWG-EL`**: all 7 inputs (`PB0, PB1, PB3–PB7`) have `10 kΩ` pull-downs guaranteeing U4 coils-OFF on reset/DFU/pre-enum; `COM → +5V_VBUS`; `ADC_V/I/T1/T2` on `PA0–PA3` + 100 nF filters; `J_SWD` (1×4) + `J_SPARE` (1×6 `PA4–PA7`); DFU `BOOT0` tactile button (`SW1`).
  - **USB 500 mA VBUS PASS (`verify_ctrl_vbus.py`)**: `CTRL_1` pre-enum `30.2 / 36.0 mA`, worst valid `5 µH + −선` `260.5 / 304.7 mA`, all-7-coils-ON fault `316.6 / 370.2 mA` (<500 mA); `CTRL_2` pre-enum `27.4 / 32.0 mA`, worst valid `4P+Shield` `181.9 / 212.3 mA` (<500 mA). `TBD62003` peak single-channel `186.7 mA` (37.3% of 500 mA/ch). Flagged `BOM-65/67/68/79` shared passive/header exact counts for R3 BOM reconciliation.
  - **ALL 9/9 Panel 2 unique board models** (`LISN_MAIN`, `ISN_T8`, `BMS_ISN`, `CTRL_COMMON`, + 5 `H3` fixtures) are now **0 ERC / 0 DRC / 0 unconnected / 0 parity**!
- **Claude EMC Review v2 (2026-12-11, supersedes v1)**:
  - **PASSED (`Claude 검토 통과`)**: `ISN_T8`, `BMS_ISN`, and 5 `H3` fixtures — routing, symmetry, and ground/via continuity verified OK. `CTRL_COMMON` (`hw/ctrl/ctrl_common/`) is complete (`5cc9a52`) and ready for the same Claude EMC review.
  - **`H1` (`LISN_MAIN`) EMC v2 rework (`H1-emc-v2` in progress)**: 3D electrostatic simulation shows mid-node (`POS_2U5`/`NEG_2U5`) capacitance = `+7.9 / −10.6 pF` as-is (`2.4 / 4.0 pF` even with coil GND removed → still resonates in 60 MHz band, L2 FAIL). Required 3 fixes:
    1. Add **2× `1 kΩ` (1206+, RF voltage only) parallel damping resistors across `L7` & `L9`** (supply-side 2.5 µH coils), placed right next to mid-node pads (`POS_2U5`/`NEG_2U5`) with long return to `POS_45U`/`NEG_45U` (reflect in `design.md` L2 & BOM `BOM-65` +2).
    2. **`L7–L10 + 10 mm` dual-layer (`B.Cu`/`F.Cu`) copper keepout** + adjacent coil-node pads minimizing `POS_2U5`/`NEG_2U5` lengths + separate `TH1`/`R11` GND routing.
    3. **Symmetric same-layer, same-length routing of `EUT_POS` and `EUT_NEG`** (fixing `7.5 vs 2.6 pF` → `−21 dB` DM→CM leakage at 108 MHz).
    - Expected: 5 µH within `−5%` to 108 MHz, 50 µH within `−4%` at 30 MHz (calc). **Focus Jan L2 test on 30–108 MHz.**
- **P4-rev5 (`design/design.md`, `ai/work/P4.md`, `STATUS: done`)** (Gemini): Updated approved `design/design.md` (`L2`, `L3`, Section 1/2) with Claude EMC Review v2 (`L7`/`L9` 1 kΩ parallel damping `R32`/`R33`, `L7–L10 + 10 mm` dual-layer keepout + adjacent pads + separate `TH1`/`R11` GND, `EUT_POS`/`EUT_NEG` same-layer/same-length symmetry, Jan L2 30–108 MHz focus, `ISN_T8`/`BMS_ISN`/`H3` EMC pass, `CTRL_COMMON` pending same EMC review; 28/28 spec IDs verified, `spec/spec.md` untouched).
- **P2-rev5 (`ai/bom_v2.csv`, `ai/work/P2.md`, `ai/work/P2_rfq.txt`, `STATUS: done`)** (GPT 6.2 sol xhigh via CLI): Added `+2 × RC1206FR-071KL` (`1 kΩ 1% 1206`, `BOM-65` `83→85`, `+$0.22`) for LISN `L7`/`L9` parallel damping (`R32`/`R33`): **85 rows · 489 pcs · $792.58 USD** net (vendor `193 pcs / $379.95 / 161 SMT`, loose `296 pcs / $412.63`; Option A `$841.15`; `verify_bom_v2.py` EXIT 0; 1 oz confirmed, 0 Option B, 0 2 oz quote). Public 70만 원 setup / 9-panel VAT-incl: Baseline ②안 `2,950,197 / 3,404,713 / 3,895,577원`; Option A `3,039,674 / 3,500,155 / 3,997,837원` (both < 4.0M cap). Pending 민서's verbatim `"판넬 1 금액 고정 조건"` wording for `P2_rfq.txt`.
- **D3-rev4 (v2.2 1 oz + EMC v2 sync)** (GPT 6.2 sol xhigh via CLI): Synced `doc/reports/emc-bench-bom/` `v2.2` to **85 rows · 489 pcs · $792.58** (vendor 193 / `$379.95` / 161 SMT, loose 296 / `$412.63`, Option A `$841.15`, all 16 1 oz VAT-incl budgets exact, 0 Option B, 0 2 oz quote, v1/v2/v2.1 preserved byte-for-byte). Verified via Python `Decimal`, `node --check`, and Chrome `file://` (6 widths, 0 console errors / 0 exceptions / 0 external reqs).
- **H1-emc-v2 (`hw/lisn/`, `ai/work/H1.md`, `STATUS: done`)** (GPT 6.2 sol + Gemini wrap): Completed ALL 3 Claude EMC Review v2 fixes on 1 oz R2 `LISN_MAIN`:
  - **Independent `kicad-cli` 10.0.0 verification**: **0 ERC errors/warnings, 0 DRC errors/warnings, 0 unconnected items, 0 schematic–PCB parity issues**, 98 parts / 73 nets / 1,262 segments / 151 vias, 0 `.lck` files.
  - **Fix 1 (`L7`/`L9` 1 kΩ damping)**: Added `R32`/`R33` (`RC1206FR-071KL`, 1 kΩ 1% 1206, `BOM-65`) in parallel with `L7`/`L9`, placed right beside mid-node pads (`POS_2U5` stub `4.08 mm`, `NEG_2U5` stub `3.85 mm`; supply legs `35.04 / 33.78 mm`).
  - **Fix 2 (`+10 mm` dual-layer keepout + adjacent coil-node pads + separate `TH1`/`R11` GND)**: `F.Cu`/`B.Cu` keepout `≥ 10.05 mm` around all 4 coil outlines (0 GND pour / 0 vias inside), 90° orthogonality preserved, `POS_2U5` cut `24.68 → 5.28 mm` (−78.6%) & `NEG_2U5` cut `52.25 → 7.71 mm` (−85.2%), dedicated `TH1`/`R11` return outside keepout.
  - **Fix 3 (Symmetric `EUT_POS`/`EUT_NEG`)**: `F.Cu`-only `1.40 mm`, **`98.219 vs 98.231 mm` (`ΔL = 0.012 mm`)**, `B.Cu` GND overlap `43.505 vs 43.539 mm²` (`ΔA = 0.034 mm²`, `2.415 vs 2.421 pF`), 108 MHz DM→CM leakage **`−80.68 dB`** (+59.7 dB vs −21 dB).
  - **Impedance, L3 & Thermal**: 1 oz 2.5 A thermal (`32/32` paths, min `1.25 mm`) max **ΔT = 11.06 °C** (5 µH `0.435 V / 1.089 W`); L3 5-mode & USB VBUS (`311.2 mA` worst valid / `378.9 mA` all-coils-ON < 500 mA) PASS; L2 damping sweep at `2.4 pF`: 5 µH `−2.70%` (≤ 5% PASS), 50 µH @ 30 MHz `−3.54%` (≤ 4% PASS); pre-shortening `4.0 pF` sensitivity: 5 µH `−4.19%` (PASS), 50 µH @ 30 MHz `−4.65%` (−4% threshold at `3.14 pF`, post-shortening 85.2% cut puts `NEG_2U5` ~`2.4–2.6 pF`). Focus Jan L2 measurement on **30–108 MHz**. Ready for Claude R2/EMC final review alongside `CTRL_COMMON`.
- **Claude R2 Review — Conditional Pass (2026-12-11, 1 pre-R3 layout fix on `LISN_MAIN`)**:
  - **PASSED**: Mid-node 3D electrostatic capacitance **`< +1.7 / −1.7 pF`** (down from `7.9 / 10.6 pF`) + `1 kΩ` damping OK; L3 5-mode & `49.9 Ω` termination OK; 16-pin `J_CTRL ↔ CTRL J2` 16/16 pin match OK; single-point GND OK; 1 oz thermal OK.
  - **1 Pre-R3 Fix (`H1-eut-tap` in progress — supersedes prior total-length EUT rule)**: Keep **"EUT terminal → C10/C11 tap"** and **"tap → K_LINE1 → T1 (HYB_A/HYB_B)"** short & symmetric (fixing `J3→tap +18 / −77 mm` & `HYB_A 10.7 / HYB_B 30.5 mm` → `−12 dB` @ 108 MHz):
    1. Place `C10`/`C11` symmetrically right next to `J3` banana pins (`≤ 5 mm` each), and place `J4` screw terminal right beside `J3` (`≤ 10 mm` to `C10`/`C11`).
    2. Delete the `EUT_NEG` circular detour loop around `J3` (no need to length-match coil→terminal power segments in series with 2.5 µH).
    3. Match `RF_LINE_P/N` to `|ΔL| ≤ 2 mm` AND `HYB_A/HYB_B` to `|ΔL| ≤ 2 mm`. Record exact segment lengths & lengths over `B.Cu` GND plane in `ai/work/H1.md`; keep 0 ERC / 0 DRC.
- **D3-rev3 (v2.2 1 oz confirmed)** (GPT 6.2 sol xhigh via CLI): Updated `doc/reports/emc-bench-bom/` to reflect **Panel 2 1 oz (35 µm) confirmed** (0 Option B, 0 "2 oz 비교" quotes in v2.2 DOM, 16-scenario 1 oz VAT-incl table, RFQ 2 separate options, 85 rows / 487 pcs / `$792.36` net, preserving v1/v2/v2.1 byte-for-byte). Verified via Python `Decimal`, `node --check`, and Chrome `file://` (0 console errors, 0 exceptions, 0 external requests, 6 viewport widths).
- **D4 Stage 2 + `ctrl.glb` (`doc/reports/emc-bench-guide-3d/`, `ai/work/D4.md`, `STATUS: done`)** (Gemini): Completed full 3D guide expansion — **10/10 live products** (0 placeholders; **9/9 Panel 2 boards loaded as real KiCad 10.0 GLBs** including `ctrl.glb` `3,822` meshes + Panel 1 procedural examples `probe-preamp`, `comb`, `Balun2P`/`SOLT_100R` with inline block SVGs) and **7/7 live usage scenes** (0 placeholders; all Step 1 = 바탕 노이즈 측정; `scene-coil` & `scene-balun` rendering live KiCad GLBs `1,160` & `10,004` meshes; LRS-24 separate from sensor; PALA720 public switch on all sensor scenes; 15 mm brass M3 standoffs). Updated `board-status.js` (`isn-t8`/`bms-isn`/H3 5종 = `Claude 검토 통과`, `ctrl` = `배치 완료`, `lisn` = `재작업 중` until `H1-emc-fix` refresh). Verified via `node --check` 13/13 PASS, offline/confidentiality audit 0 hits, and headless Chrome `file://` (`consoleErrors=0, exceptions=0, externalReqs=0`). Ready for Gate R4 once final `lisn.glb` refreshes after `H1-emc-fix`.
- **P4-rev6 (`design/design.md`, `ai/work/P4.md`, `STATUS: done`)** (Gemini): Replaced the superseded total-length `EUT_POS/NEG` routing rule in approved `design/design.md` with Claude R2's corrected EUT tap & RF path symmetry rule (`J3→C10/C11 ≤ 5 mm`, `J4→C10/C11 ≤ 10 mm`, delete `EUT_NEG` detour loop, `RF_LINE_P/N` & `HYB_A/HYB_B` each `|ΔL| ≤ 2 mm`, record lengths & over-GND lengths in `H1.md`), recorded all Claude R2 passed items (`< +1.7 / −1.7 pF`, `1 kΩ` damping, L3 5-mode, 16/16 `J_CTRL` match, single-point GND, 1 oz thermal), and verified 28/28 spec IDs intact (`spec/spec.md` untouched).
- **H1-eut-tap (`hw/lisn/lisn_main.kicad_pcb`, `ai/work/H1.md`, `STATUS: done`)** (GPT 6.2 sol + Gemini wrap): Completed Claude R2's 1 pre-R3 layout fix (EUT tap & RF path symmetry) on 1 oz `LISN_MAIN`:
  - **Independent `kicad-cli` 10.0.0 & script verification**: **0 ERC errors/warnings, 0 DRC errors/warnings, 0 unconnected items, 0 schematic–PCB parity issues**, 98 parts / 73 nets / 1,188 segments / 156 vias (88 GND vias), 0 `.lck` files, `verify_eut_tap_sym.py` **34/34 PASS**, `verify_l3_modes.py` PASS (5 modes + U4 `49.87 Ω` + USB VBUS worst valid `311.21 mA` / all-coils-ON `378.92 mA < 500 mA`), `copper_thermal_calc.py` **32/32 paths PASS** (1 oz max **ΔT = 11.06 °C**; deleting the `EUT_NEG` detour loop cut 5 µH loop copper loss **`1.089 → 1.007 W`** / **`435.5 → 402.8 mV`** and 50 µH **`0.837 → 0.756 W`** / **`335.0 → 302.4 mV`**).
  - **Verified segment lengths & lengths over `B.Cu` GND plane (all 5 RF/tap pairs `F.Cu`-only, 0 vias)**:
    - `J3 → C10/C11`: **`3.912 / 4.853 mm`** (`ΔL = 0.940 mm`, both `≤ 5 mm`; over `B.Cu` GND `1.441 / 2.450 mm`)
    - `J4 → C10/C11`: **`5.751 / 9.813 mm`** (`ΔL = 4.063 mm`, both `≤ 10 mm`; over `B.Cu` GND `3.059 / 7.813 mm`)
    - `RF_LINE_P/N` (`C10/C11 → K_LINE1`): **`18.522 / 19.494 mm`** (`|ΔL| = 0.972 mm ≤ 2 mm`; over `B.Cu` GND `18.522 / 16.601 mm`)
    - `HYB_A/B` (`K_LINE1 → T1`): **`22.964 / 22.254 mm`** (`|ΔL| = 0.710 mm ≤ 2 mm`; over `B.Cu` GND `22.395 / 22.254 mm`)
    - `P/N` (`K_LINE1 → K_PM1`): **`16.192 / 16.777 mm`** (`|ΔL| = 0.586 mm ≤ 2 mm`; over `B.Cu` GND `15.910 / 16.777 mm`)
    - `J3 → T1` total: **`45.398 / 46.600 mm`** (`ΔL = 1.203 mm`; over `B.Cu` GND `42.357 / 41.306 mm`, `Δ = 1.052 mm`)
    - `J4 → T1` total: **`47.237 / 51.561 mm`** (`ΔL = 4.325 mm`; over `B.Cu` GND `43.975 / 46.668 mm`)
    - `EUT_NEG` circular detour loop around `J3` deleted (`L8.2→J3.1` `53.218 mm` B.Cu / `L10.2→J3.2` `18.920 mm` F.Cu); all R2 passed items (`L7–L10 + 10.05 mm` keepout, `R32`/`R33` 1 kΩ, `POS_2U5` `5.28 mm` / `NEG_2U5` `7.71 mm`, `TH1`/`R11` GND, `NT1` single-point bond, 16-pin `J_CTRL1`) verified intact. Ready for Claude R2 final sign-off + `CTRL_COMMON` EMC check + R3 Panel 2 panelization approval.
- **V0 (`tools/run_ngspice.py`, `tools/pcb_parasitics.py`, `ai/work/V0.md`, `STATUS: done`)** (Gemini): Built and self-tested shared parasitic-verification toolchain:
  - `tools/run_ngspice.py`: wraps KiCad 10.0 `ngspice-45.2` 64-bit DLL (`wrdata` export, zero Windows x64 ABI struct risk, sequential run isolation, strict non-zero exit on SPICE errors; RC analytical error `1.68e-9`, coupled-inductor error `8.21e-10`).
  - `tools/pcb_parasitics.py`: standalone KiCad 10.0 `.kicad_pcb` extractor (`h_sub=1.50 mm`, `t_cu=0.035 mm`, `eps_r=4.2`, `h_plate=10.0 mm` metal plate + `15.0 mm` ref) computing 4-part `C_to_GND` (`C_opp` Hammerstad–Jensen, `C_same` AGM CPWG/CPW ≤3 mm, `C_plate10` air-microstrip/image-disk, `C_via_tht`) and `> 10 mm` trace `L_nH`/`R_dc` branches. Verified on `LISN_MAIN` (72 nets: `/POS_2U5 = 0.362 pF`, `/NEG_2U5 = 0.369 pF` PCB-only `< 1.7 pF`), `BMS_ISN` (10 nets: `/CM_NODE = 1.907 pF`), and `ISN_T8` (100 nets).
- **V3 (`sim/bms_isn/*.cir`, `ai/work/V3.md`, `STATUS: done`)** (Gemini): Completed parasitic-extracted ngspice verification of 2-wire `BMS_ISN` (4 standalone `.cir` files independently re-run via `tools/run_ngspice.py` EXIT 0, **0 spec violations**):
  - `I4` CM (`0.15–30 MHz`, AE short & open): `CM_MIN` `|Z_CM| = 141.77–150.66 Ω`, `VDF = 9.556–9.582 dB`; `CM_MAX` `|Z_CM| = 135.86–150.69 Ω` (`+5.86 Ω` margin above `130 Ω`), `VDF = 9.543–9.584 dB`.
  - `I5` Diff (`DC` + `1 kHz–100 MHz`): DC bus load `60.62–60.92 Ω ≥ 54 Ω` (RS-485) / `45 Ω` (CAN), `0.000 V` DC shift, CAN/RS-485 `100 kHz–10 MHz` `S_dd21 = −1.30..−1.36 dB` (`S_dd11 ≤ −18.14 dB`, `30 MHz` `DM→CM ≤ −53.5 dB`).
  - Non-violating resonances listed (no fix recs): `5.71–6.12 MHz` (`L1–MID–L2` CM dip `≥ 143.65 Ω`), `8.26–12.50 MHz` (`L1` SRF peak `≤ 146.04 Ω`), `0.34 MHz` (aux `100 pF` AE load dip `139.40 Ω`), `79.43 MHz` (`DIFF_MAX` out-of-band dip `−2.46 dB`).
- **V4 (`sim/fixtures/*.cir`, `ai/work/V4.md`, `STATUS: done`)** (Gemini): Completed parasitic-extracted ngspice verification of all 5 Panel 2 fixtures (10 standalone `.cir` files independently re-run via `tools/run_ngspice.py` EXIT 0, **2 spec violations found, 3 boards 0 violations**):
  - **VIOLATION #1 (`S2`, `CoilJig`, `min`/`max` all corners)**: Solid `F.Cu` (90.1%) + `B.Cu` (93.5%) GND pour right under the `J3` `48×26 mm` DUT cradle creates `/DUT_P1 = 5.575 pF`, `/DUT_P2 = 5.585 pF` + coil-to-GND coupling (`2.65–4.52 pF`), pulling a valid `2.5 µH / 150 MHz` coil's apparent SRF to `39.1–40.5 MHz` (1-port raw), `68.2–83.2 MHz` (1-port after O/S de-embed), and `107.1–120.0 MHz` (2-port `Z_ser`, with false-high `S21_null` `159.9–167.4 MHz`). **Smallest fix (0 BOM / 0 schematic change)**: add 2-layer (`F.Cu`+`B.Cu`) GND cutout under `J3` cradle (`x=12..63, y=1..30 mm`) → `/DUT_P1, /DUT_P2` drop `5.58 → 1.28 pF`, restoring `S21_null = 150.3 MHz`, `Z_ser` `133.0 MHz ≥ 120 MHz`, `L = 2.487 µH`.
  - **VIOLATION #2 (`S1`, `IEC100_Term` 2-stage attenuator, `281–500 MHz` upper tail)**: Passes `0.15–108 MHz` cleanly (`40.31–40.35 dB`, ±1% tol `40.02 dB`), dips below `40.0 dB` above `281 MHz` (`39.10–39.33 dB` at `500 MHz`; SA input stays `≤ −5.82 dBm ≤ −5 dBm`). **Smallest fix (0 PCB change)**: drop-in replace `R3, R8` `249 Ω → 274 Ω` 2 W 2512 (`CRM2512-FX-2740ELF`) → `≥ 40.10 dB` through `500 MHz` even at `max` + `−1%` tol.
  - **0-violation boards (3)**: `Limiter2` (`1–108 MHz` `IL 8.99–9.22 dB`, `RL ≥ 18.5 dB`), `150_50_LPad_x2` (`0.15–30 MHz` `|Z_in(150)| = 149.6–150.4 Ω`, `S21 = −9.98 dB`), `OSL_StarJig` (star imbalance `0.00001 dB / 0.0005°` @ `108 MHz`, `150 Ω` SMA `RL ≥ 21.2 dB`). Non-violating resonances listed (no fix recs): `IEC100` DC-block `7.03/7.22 MHz`, `Limiter2` passband center `3.29/3.87 MHz` & reverse zero-crossing `346/430 MHz`.
- **V1 (`sim/lisn/*.cir`, `ai/work/V1.md`, `STATUS: done`)** (GPT 6.2 + Gemini wrap): Completed parasitic-extracted ngspice verification of `LISN_MAIN` (8 standalone `.cir` files independently re-run via `tools/run_ngspice.py` EXIT 0, **1 confirmed spec violation + 1 conditional +10% tolerance-corner violation; `L3` & `U4` 0 violations**):
  - **CONFIRMED VIOLATION (`L2`, `5 µH` `−선`, `78.3–108 MHz`, `MIN`/`MAX` all corners)**: `+선` passes (`+12.7% ~ +17.4%` vs CISPR 25 `±20%`), but `−선` rises to **`68.50 Ω (+37.01%, MIN)` / `68.80 Ω (+37.62%, MAX)`** at `108 MHz`. Culprit: `/DIRECT_BUS` daisy-chain tail `K_PM1.2↔K_PM1.5` (`11.51 mm`, 2 vias, 46% `B.Cu` GND, **`L = 13.42 nH`** = **84.4%** of `−선` excess inductance). **Verified smallest fixes**: (1st) add **1× `6.8 pF` 1206 C0G shunt cap** at `K_OUT1.14` (`DIRECT_BUS`–GND) → `5 µH` all corners `−10.5% ~ +11.2%` (`±5%` cap tol all pass `−11.7% ~ +12.4%`), `50 µH` pass, `L3 < 0.06 dB`, `U4 0.00 dB`; (2nd, 0 BOM change) symmetric T-split `/DIRECT_BUS` (`≤ 7.9 nH`, 0 vias, restore `B.Cu` GND) → `+15.4% ~ +17.8%` PASS.
  - **CONDITIONAL TOLERANCE-CORNER VIOLATION (`L2`, `50 µH`, `150–164 kHz`)**: Nominal `50 µH` **PASSES** (`37.79–38.31 Ω`, `+15.5% ~ +17.1%` vs CISPR 16-1-2 `50 µH + 5 Ω`, `+10.2% ~ +11.7%` vs pure `50 µH`), while simultaneous `+10%` upper inductance corner (`55 µH`) reaches `+21.1% ~ +22.8%` (`40.16 Ω` vs `32.71 Ω` `50 µH + 5 Ω`; still passes pure `50 µH` at `+15.5% ~ +17.1%`). Culprit: `C10`/`C11` (`100 nF`, `X_C = −j10.6 Ω` @ 150 kHz) partially canceling `50 µH` susceptance. **Smallest fixes**: (1st, 0 BOM change) wind `L7–L10` to `2.35–2.50 µH` (`≤ 5.0 µH`) & screen total `≤ 51.5 µH` (`≤ +19.54%`); (2nd) raise `C10`/`C11` to `150 nF` (`+17.0%`) or `220 nF` (`+13.8%`).
  - **`L3` & `U4` (0 violations)**: `L3` all 4 modes dominant (`MIN` CM/DM `≥ 37.9 dB`, `+/− ≥ 49.8 dB`; `MAX` CM/DM `≥ 19.3 dB`, `+/− ≥ 42.7 dB`; unselected `49.95–50.85 Ω`, `S11 ≤ −27.65 dB`); `U4` unpowered SMA `45.80–49.88 Ω` (`S11 ≤ −18.70 dB`). Non-violating resonances listed (no fix recs): `50 µH` `15.4–17.7 MHz` dip (`−10.1% ~ −13.9%`), `2.24–2.57 MHz` broad peak, `L3` `1.1–4.4 MHz` passband peak & `0.17–2.68 MHz` crosstalk notches (`5 µH` & `U4`: 0 in-band resonances).
- **V2 (`sim/isn_t8/*.cir`, `ai/work/V2.md`, `STATUS: done`)** (Opus 5.5 + Gemini): Completed parasitic-extracted ngspice verification of unified `ISN_T8` (12 standalone `.cir` files independently re-run via `tools/run_ngspice.py` EXIT 0, **4 spec violations found: `I4` ×3, `U4` ×1; `I1` & `I3` isolation 0 violations**):
  - **VIOLATION #1 (`I4`, 4-pair CM `0.15–30 MHz`)**: Drops `< 130 Ω` from `4.04–9.27 MHz`, collapsing at `30 MHz` to **`75.14 / 76.40 Ω` (`MIN`)** and **`58.72 / 64.23 Ω` (`MAX`)** (`VDF = 9.43–9.58 dB` OK; choke `−40%` also hits `124.25 Ω @ 0.15 MHz`). Culprit: ~53–59 pF 8-wire EUT shunt C (`/P1±–P4±` `w=1.20 mm` trunk `30.0 pF` + `/EUT_RJ_*` `15.6 pF` + `/AC_P*` `3.0 pF` + `J1` pin-to-shield `4–10 pF`) + 4× parallel `744272222` chokes (`4× C_w_cm = 6–20 pF`, `R_p_cm/4`, `L_CM/4 = 550 µH`). Verified smallest fix: EUT-side `B.Cu` GND keepout + ~50% shorter EUT traces + single 8-wire CM choke + `110 nH` series compensation on `/CM_NODE` → `131.1–164.4 Ω` PASS across all 4P/2P corners.
  - **VIOLATION #2 (`I4`, 2-pair CM `0.15–30 MHz`)**: Drops `< 130 Ω` from `13.09–22.24 MHz`, reaching **`117.57 / 119.09 Ω` (`MIN`)** and **`98.96 / 106.10 Ω` (`MAX`)** at `30 MHz`. Resolved by the same EUT keepout + 8-wire choke fix.
  - **VIOLATION #3 (`I4`, Shield mode `MAX` at `J4.1`, `30 MHz`)**: Borderline miss **`129.31 Ω`** (`−0.69 Ω` below `130 Ω`; `MIN` & `J1.SH` pass). Culprit: `/SH_EUT` (`144.7 mm`, `10.484 pF`) + `J1` pin-to-shield. Smallest fix: move `R57/R58` closer + extend `B.Cu` keepout (halves `/SH_EUT` C → `137.32 Ω` PASS).
  - **VIOLATION #4 (`U4`, Unpowered SMA `50 Ω` termination, `0.15–30 MHz`)**: Coils OFF leaves `J10` (`SMA_OUT`) connected via `K5` NC directly to `/CM_NODE` (`110.5 Ω..17.6 kΩ` EUT open, `132–251 Ω` EUT 150 Ω, `93.7–100.7 Ω` EUT short). Smallest fix: 1× `G6K-2F-RF-DC5` between `K5.COM1` and `J10.1` (`NC → 49.9 Ω`, driven by spare `J9.8` `RLY_4`, `CTRL_2` worst VBUS `251.3 mA < 500 mA`) → `49.95–50.04 Ω`, `S11 ≤ −41.0 dB`.
  - **`I1` & `I3` (0 violations)**: 4-pair `S_dd21 = −0.52..−0.69 dB @ 62.5 MHz` (`−0.77..−1.62 dB @ 100 MHz`), `S_dd11 = −12.04..−17.38 dB @ 62.5 MHz`, true CISPR LCL `59.2–76.4 dB`; 2-pair `30 MHz` `S_dd21 = −0.61..−0.66 dB`, `S_dd11 ≤ −17.89 dB`; Data↔Shield isolation `−80.2..−26.4 dB`. Non-violating resonances listed (no fix recs): `0.72–0.86 MHz` CM choke parallel peak, `14.5–15.9 MHz` `C1–C8` SRF, `0.15–0.19 MHz` shield low-f extremum, `100–128 MHz` out-of-band diff LPF rolloff.
- **Claude Structural Noise & DFM Review Pass (2026-12-11, 2 pre-R3 fixes)**:
  - **PASSED**: Min clearance `0.2–0.25 mm`, min trace width `0.18 mm (CTRL) / 0.25 mm`, vias `0.3/0.6 mm` — standard process, zero extra cost; `60 V–GND 0.25 mm` maintained; fabrication tolerances (trace width/thickness/Dk) negligible.
  - **2 Pre-R3 Fixes**: (1) Add `+5V_VBUS` decoupling caps (`100 nF/50 V 1206 X7R`, `BOM-67` +3, no trace rerouting, GND via `≤ 1 mm`): `LISN_MAIN` ×2 (beside `J_CTRL1` pin 1 & `K3/K4/K_OUT1`), `ISN_T8` ×1 (beside `J9` pin 1); (2) Panel 2 depaneling = **V-cut 금지, 밀링+탭(마우스바이트), 탭은 SMA 변 금지**, and pull `LISN J5` SMA pad inward from `0.05 mm` to `≥ 0.25 mm` matching the other 7 edge-SMA boards.
- **P4-dfm (`design/design.md`, `ai/work/P4.md`, `STATUS: done`)** (Gemini): Recorded Claude Structural Noise & DFM Review Pass (`+5V_VBUS` decoupling ×3 `BOM-67`, V-cut 금지·밀링+탭 SMA 변 제외, `LISN J5 ≥ 0.25 mm`, standard DFM pass) across `design/design.md` (`L6`, `I2`, `U1`, `U4`, common section, Section 1), verified 28/28 spec IDs intact & `spec/spec.md` untouched (`verify_p4_dfm.py` EXIT 0).
- **P2-dfm (`ai/bom_v2.csv`, `ai/work/P2.md`, `ai/work/P2_rfq.txt`, `STATUS: done`)** (GPT 6.2 sol xhigh): Applied Claude DFM updates (`verify_bom_v2.py` EXIT 0, 0 Option B, 0 2 oz quote):
  - Added `+3 × 100 nF / 50 V 1206 X7R` to existing **`BOM-67`** (`55→58`, `LISN +2`, `ISN +1`, `+$1.05`, zero new BOM part types/feeder setup; `BOM-65` is 1206 resistors). Updated BOM v2.2 totals: **85 rows · 492 pcs · $793.63 USD** net (`vendor_asm_qty`: `196 pcs / $381.00 / 164 SMT`, `loose_qty`: `296 pcs / $412.63`; Option A `$842.20`).
  - Updated 1 oz VAT-incl KRW (public 70만 원 setup / 9-panel): Baseline ②안 `2,955,489 / 3,410,614 / 3,902,105원`; Option A `3,044,966 / 3,506,055 / 4,004,364원` (THT-to-loose saves `118.3k / 195.3k / 283.3k원`, keeping all high estimates well under 4.0M cap).
  - Updated `P2_rfq.txt`: **V-cut 금지, 밀링+탭(마우스바이트), 엣지 SMA 변 탭 금지, 전 8종 엣지 SMA 구리-외곽 ≥ 0.25 mm 통일** (still awaiting 민서's verbatim `"판넬 1 금액 고정 조건"` sentence).
- **P3-dfm (`ai/work/P3.md`, `STATUS: done`)** (Gemini): Audited all 11 Panel 2 units (`304×295 mm`) from actual `.kicad_pcb` SMA coordinates (`verify_panels.py --alternatives` EXIT 0, 0 overlaps, 3.00 mm gaps), updated stale 2 oz text to confirmed **양면 1 oz (35 µm)**, and added the complete **V-cut 금지 · 밀링+탭(마우스바이트) SMA-변 금지 표** (10/11 units have 2–4 wholly SMA-free edges; `OSL_StarJig` has SMAs on all 4 edges with two wide SMA-free CAM tab intervals documented: Top-left `x=207–237 mm` & Bottom `x=232–258 mm`, plus facing-SMA bridge prohibitions).
- **H2-A-dfm (`hw/isn/isn_t8/`, `ai/work/H2_isn_t8.md`, `STATUS: done`)** (Gemini): Added `C9` (`100 nF / 50 V 1206 X7R`, `C1206C104K5RACTU`, `BOM-67`) on `/+5V_VBUS` ↔ `/GND` beside `J9` pin 1 (`(158.8, 71.0) mm`, dedicated `0.3/0.6 mm` GND via `0.70 mm ≤ 1.0 mm` from pad edge, `0` existing traces altered, `J10` copper-to-edge `0.250 mm` confirmed). Independent `kicad-cli`: **0 ERC / 0 DRC / 0 unconnected / 0 parity**, `audit_dfm.py` & `verify_isn_t8_math.py` PASS, `0` `.lck` files.
- **H1-dfm (`hw/lisn/`, `ai/work/H1.md`, `STATUS: done`)** (Gemini): Completed both Claude Structural Noise & DFM pre-R3 fixes on `LISN_MAIN` (`98 → 100` parts, `73` nets, `0` power traces altered, `0` existing vias removed):
  - Added `C12` (`(13.50, 10.75) mm` beside `J_CTRL1` pin 1) and `C13` (`(89.50, 95.85) mm` at `K3`/`K4`/`K_OUT1` cluster), both `100 nF / 50 V 1206 X7R` (`C1206C104K5RACTU`, `BOM-67`) on `/+5V_VBUS` ↔ `/GND` with dedicated `0.3/0.6 mm` GND vias **`0.700 mm ≤ 1.0 mm`** from pad edge (`400 µm` copper-to-copper).
  - Pulled `J5` (`142-0701-851`) all 5 copper pads inward from `0.050 mm` to **`0.250 mm`** (`≥ 0.25 mm`) from `y = 125.000 mm` in both footprint library & PCB + enforced `edge_clearance (min 0.25mm)` in `lisn_main.kicad_dru`.
  - Independent `kicad-cli`: **0 ERC / 0 DRC / 0 unconnected / 0 parity**, `audit_dfm.py` **26/26 PASS** (incl. 34/34 EUT-tap symmetry, L3 5-mode, U4 `49.87 Ω`, USB VBUS `311.2 / 378.9 mA < 500 mA`), `0` `.lck` files.
- **D3-dfm (`doc/reports/emc-bench-bom/`, `STATUS: done`)** (GPT 6.2 sol xhigh): Synced `v2.2` BOM web page to `P2-dfm` (**85 rows · 492 pcs · $793.63 USD**, vendor `196 / $381.00 / 164 SMT`, loose `296 / $412.63`, Option A `$842.20`, all 16 1 oz VAT-incl budgets exact, V-cut 금지·밀링+탭·SMA 변 탭 금지·0.25 mm RFQ note, 0 Option B & 0 `2 oz 비교` in v2.2 DOM, `v1`/`v2`/`v2.1` byte-for-byte preserved). Verified via Python `Decimal`, `node --check`, and headless Chrome `file://` across 6 widths (0 console errors / 0 exceptions / 0 external reqs).
- **VC0 (`tools/laplace_3d.py`, `tools/vcheck.py`, `tools/vcheck_boards.json`, `ai/work/VC0.md`, `ai/TASKS.md` V-check gate, `STATUS: done`)** (Gemini): Migrated `temp/claude_emc/laplace.py` into standalone `tools/laplace_3d.py` (pure-NumPy geometric multigrid PCG + optional `scipy`/`pyamg`, 0.00% parallel-plate / 2.35% disk / 2.56% coax benchmark error; `LISN_MAIN` `/POS_2U5 = 1.673 pF`, `/NEG_2U5 = 1.540 pF` both `< 1.7 pF` in ~3.8 s; `CoilJig` `/DUT_P1, /DUT_P2 = 5.210 pF`) and built 6-rule automated V-check gate (`tools/vcheck.py` + `tools/vcheck_boards.json` covering all 9 Panel 2 boards, 9/9 Item 6 DFM PASS, `--check-signoff` commit blocker). Added mandatory **V-check completion gate** (equal tier to ERC/DRC) and Claude R-gate rule (`vcheck.md` flagged items only) to `ai/TASKS.md`.
- **VC1–VC3 (All 9 Panel 2 Boards V-check Reports, `STATUS: done`)** (Gemini): Generated and independently verified (`tools/vcheck.py --check-signoff` **5/5 EXIT 0**, **9/9 boards Item 6 DFM PASS**, **173/173 flagged items in 1–5 signed off with 0 `TODO`**, `hw/` untouched):
  - `ai/work/H1_vcheck.md` (`lisn_main`, `--run-3d`): Item 6 PASS (`w=0.250`, `clr=0.240`, `edge=0.250`), 3D `/POS_2U5 = 1.673 pF`, `/NEG_2U5 = 1.540 pF`, `46/46` signed (`L2 5 µH −선` & `50 µH +10%` explicitly marked `[위반 · 수정 대기]`).
  - `ai/work/H2_isn_t8_vcheck.md` (`isn_t8`): Item 6 PASS (`w=0.270`, `clr=0.230`, `edge=0.250`), `45/45` signed (`I4` 4P/2P/Shield & `U4` explicitly marked `[위반 · 수정 대기]`).
  - `ai/work/H2_bms_vcheck.md` (`bms_isn`): Item 6 PASS (`w=0.400`, `clr=0.300`, `edge=0.250`), `15/15` signed (**0 violations**).
  - `ai/work/H2_ctrl_vcheck.md` (`ctrl_common`): Item 6 PASS (`w=0.180`, `clr=0.200`, `edge=1.050`), `23/23` signed (USB FS 12 Mbps / VBUS / U4 pass; transparently notes 2 local 5 mm entry decoupling gaps on `/VBUS_RAW` & `J2.3 +3V3` for next rev).
  - `ai/work/H3_vcheck.md` (5 fixtures, `--run-3d` on `coil_jig`): 5/5 Item 6 PASS (`edge=0.250`), 3D `CoilJig` `/DUT_P1,P2 = 5.210 pF`, `44/44` signed (`Limiter2`/`LPad`/`OSL` **0 violations**; `CoilJig S2` & `IEC100 281–500M S1` marked `[위반 · 수정 대기]`).
- **First-Fab Basic Audit & Fixes (`[Claude 추가 지시 — 2026-12-11]`, `H1-basic`/`H1-D4-fix`, `H2-A-fix`, `H2-B-fix`, `H2-CTRL-basic`, `H3-basic`, `P2-box`/`P2-note-fix`, `P4-basic`, `D3-box`, `D4` GLB refresh, `STATUS: done`)**:
  - **CRITICAL ITEM A1 PIN-OUT CATCHES FIXED (0 mismatches left across all 9 Panel 2 boards!)**:
    1. **Würth `744272222` (`WE-SL5` 2.2 mH CMC) fatal pinout bug FIXED on BOTH `ISN_T8` (`L1–L4`) and `BMS_ISN` (`L2`)**: official `WE-SL5` (`744272xxx`) windings are **`1(•)—2` & `4(•)—3`** (`7.62 mm`, `1↔4` & `2↔3` 1000 VAC isolated; previously miswired as `1–4 / 2–3` `WE-SL5 HC`). Fixed symbol, schematic wiring (both dots on EUT/`MID` side), rotated `ISN_T8 L1–L4` `90°→0°` and `BMS_ISN L2` `0°→90°`, preserved exact **`ΔL = 0.000 mm`** differential skew, and aligned Pin-1 silkscreen mark with Pad 1. Verified `BMS_ISN L1` (`ACT1210-101-2P-TL00` `1–4 / 2–3`) PASS.
    2. **`LISN_MAIN` `D4` (`12 V V_GS` zener) package mismatch FIXED**: replaced `DDZ9699T-7` (`SOD-523`, 1.50–1.70 mm body on 1.50 mm inner pad gap) with **`DDZ9699S-7`** (`SOD-323`, Diodes Inc 12 V 200 mW ±5%, exact match to `Diode_SMD:D_SOD-323`, 0 PCB copper change). *(Note for R3 PO reconciliation: `D4` and other `H1` `BOM ID = ADD` auxiliary diodes `D3/D4/D6/D7` should be reconciled into final PO BOM.)*
    3. **All other active/polarized parts 100% PASS**: `LISN` 28/28 (`T1/T2` `TT1-6-KK81+` dot=4/3 & index=6, `G6K-2F-RF`, `HF3`, `G2RL-1-E`, `LTC4359`, `INA241A3`, Claude-verified `Q1 IRFR4615`, `D1–D16`), `ISN_T8` (`K1–K4` `IM03GR`, `K5–K6` `G6K-2F-RF`, `D1` `S1B-13-F`, `J1–J10`), `CTRL_COMMON` (`STM32F072` 48/48, `TBD62003` 16/16, `USB4105-GF-A` 16+4SH, `AP2112K-3.3` 5/5, `USBLC6-2SC6` 6/6, `D1/D2` LEDs), `Limiter2` (`D1` `BAV99-QR`, `D2` `BAS70-04`; minor non-copper symbol label note on `D3` `NUP2114UCMR6T1G` unused `no_connect` Pin 4/6 names swapped vs datasheet — 0 PCB/electrical defect).
  - **Item A2 (`J_CTRL` keyed box header `61201621621`) & Item A3 (spec silkscreen)**:
    - Replaced unshrouded `61301621121` with **Würth `61201621621`** (keyed 2×8 16-pin 2.54 mm vertical box header, `Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical`, DigiKey `732-2095-ND` `$0.60 @1`, Mouser `710-61201621621` `$0.63 @1`) on `LISN_MAIN J_CTRL1`, `ISN_T8 J9`, `CTRL_COMMON J2` (3 board models / 4 physical units on Panel 2). Relocated `LISN C12` to `(4.00, 14.525)` (`4.25 mm ≤ 5.0 mm` pad-edge to `J_CTRL1.1` → promoted V-check Item 4a to `통과`, GND via `0.65 mm`), nudged `ISN_T8 C9` `+0.30 mm` (`0.20 mm` courtyard gap, GND via `0.70 mm`), nudged `CTRL` `C2/D2/R9/C13` (`H2/H4` M3 clearance `1.25/1.27 mm`). Verified master 3-board 16/16 pin map (`1:+5V_VBUS, 2:GND, 3:+3V3(ISN NC), 4:GND, 5..8:RLY_1..4, 9..12:ADC_V/I/T1/T2, 13:RLY_5, 14:RLY_6, 15:GND, 16:RLY_7`) and 1:1 straight keyed IDC cable orientation.
    - Verified spec silkscreen: `LISN` `"MAX 60 V DC / 2.5 A"`, `ISN_T8` `"PoE 금지"` (both EUT/AE), `Limiter2` `"증폭기 직결 금지"` (both F/B).
  - **Items B4 & B5 (for 민서 confirmation) + Mandatory 40 dB Attenuator Rule**:
    - B4: `G2RL-1-E` `16 A` continuous / ~`0.7–0.8 A` DC breaking @ `60 VDC` (firmware `I > 0.1 A` refusal + `~0.14 mJ` bypass transfer), RF relays `0 A DC`, air-core coil **`1.4 mm Cu`**, USB worst valid `LISN 311.21 mA` / `ISN 223.3 mA ≤ 500 mA`.
    - B5: 60 V path margin vs `SMCJ60CA` `96.8 V` clamp (`U1`, `C2–C5/C7–C8/C10–C11`, `D5` rated `100 V` → `+3.2 V` tight margin; `F1` 60 VDC breaking `[보류]`). Standalone `ngspice .tran` **`sim/lisn/lisn_transient_60v.cir`** (EXIT 0, Nexperia `BAV99-QR` `RS=1.6 Ω`): `EUT 0→60 V` (`tr=10 ns`) direct to `50 Ω` LibreVNA reaches **`2.309 V_pk` (`+17.27 dBm` sine / `+20.28 dBm` inst, `I_D13=770 mA`, `t_50%=6.04 µs`)** on `+선`/`−선` (`1.17–1.62 V_pk` on `DM`/`CM`, `96.8 V` → `3.228 V_pk` / `+20.18 dBm` / `1.267 A` < `4 A` `I_FSM`) — **ALL active modes exceed LibreVNA `+10 dBm` (`1.00 V_pk`)**. With `40 dB` attenuator (`IEC100_Term`): `23.1 mV_pk` (`−22.73 dBm` @ `60 V`, `−19.82 dBm` @ `96.8 V`, safe). **Added `"EUT 전원 조작 시 40 dB 감쇠기(IEC100_Term) 필수"` (or U4/disconnected SMA) to `design/design.md` & `H1_vcheck.md`.**
  - **Items C6 & C7 (confirmed locked)**: C6 fixtures 5종 solid GND pads retained (no spokes; 민서 hot-air preheat hand-soldering from L-pad); C7 unpowered default (`U4`) retained.
  - **Updated BOM v2.2 (`P2-box`/`P2-note-fix`), `design/design.md` (`P4-basic`), `D3-box`, `D4` GLBs**:
    - `BOM-89` `61201621621` (`$0.60 × 4 = $2.40`, `Δ = −$1.60 USD`): **85 rows · 492 pcs · `$792.03 USD`** net (vendor `196 / $379.40 / 164 SMT`, loose `296 / $412.63`; Option A `523 / $840.60`). Public 70만 원 setup / 9-panel 1 oz VAT-incl: Baseline ②안 **`2,952,541 / 3,407,469 / 3,898,736원`**; Option A **`3,042,018 / 3,502,911 / 4,000,996원`**. Verified `verify_bom_v2.py` & `verify_p2_box.py` EXIT 0, `D3` Chrome 6 widths 0 errors, `D4` refreshed 4 GLBs (`lisn`, `isn-t8`, `bms-isn`, `ctrl`) Chrome 10/10 + 7/7 0 errors, all 4 modified boards ERC/DRC 0, all 5 `vcheck.py --check-signoff` EXIT 0 (`172/172` signed, `9/9` Item 6 PASS). **Paused before R3 Panel 2 panelization/Gerbers awaiting 민서's confirmation.**
- **Final V-check Decisions, Full BOM Reconciliation & Pre-R3 Sync (`[Claude 최종 지시 + 추가 지시 — 2026-12-11]`, `H1-final`, `H2-ISN-final`, `H2-CTRL-final`, `H3-final`, `P2-final`, `P4-final`, `D3-final`, `D4` GLB refresh, `STATUS: done — Gate R3 Ready`)**:
  - **§1a–1b `LISN_MAIN` (`H1-final`)**: Added `C14` (`6.8 pF 50 V C0G 1206`, `CC1206DRNPO9BN6R8`, DigiKey `311-1220-1-ND`) at `K_OUT1.14–GND` (GND via `0.600 mm ≤ 1.0 mm`; 101 footprints, 0 ERC/DRC). Post-`C14` `5 µH` re-sim: `MIN +선 [−5.15%, +5.04%]`, `−선 [−0.93%, +9.84%]`; `MAX +선 [−12.13%, +5.10%]`, `−선 [−0.38%, +7.12%]`; `L_bus ±30% × C14 ±0.5 pF` **8/8 corners PASS** (`+선 [−16.17%, +5.10%]`, `−선 [−3.83%, +19.82%]`); 0 regressions on `50 µH`, `L3`, `U4`. `50 µH +10%` corner: no board change (Jan `L1–L10`/`SER2918H` screening `≤ 51.5 µH`).
  - **`[Claude 추가]` #2–3 `LISN` 60 V Transient `(a)/(b)` & 100 V / F1**: `(a)` LISN 대기 (`U4`, all relays OFF) @ `0→60 V, tr=10 ns` → `5.25–5.38 mV_pk` (**`−35.4 dBm`**; even conservative `5× C_off` = `28.96 mV_pk` / `−17.8 dBm`, **27.8 dB margin** below `+10 dBm`). `(b)` Active measurement modes @ realistic `tr=1 ms` (`sim/lisn/lisn_transient_60v_1ms.cir`) → `+선/−선` `94.73 mV_pk` (`−10.47 / −7.46 dBm`, `I_D13 = 0 mA`, 17.5 dB margin), `DM −20.95 dBm`, `CM2 −14.94 dBm` (ALL SAFE). **Confirmed rule**: **`"EUT 전원 조작은 LISN 대기 모드에서(펌웨어 기본값), 최초 접속은 S1대로 40 dB 감쇠기"`**. `100 V` parts (`+3.2 V` vs `96.8 V` at 15.5 A surge): no change; `F1` 60 VDC breaking: `[보류: 60 V 전원 구매 전 해결]`.
  - **§1c–1d `ISN_T8` (`H2-ISN-final`)**: Added EUT-side `B.Cu` GND keepout (`51.85 → 11.513 pF`, −77.8%, 1 unbroken GND polygon), shifted `R57/R58` toward `J4.1/J1.SH` + extended keepout (`/SH_EUT 10.484 → 1.990 pF ≤ 5.2 pF`), and inserted `/CM_NODE` series `1206` site `L5` (`0 Ω` Rev 1, `110 nH` candidate post-Jan measurement; kept 4× `744272222`, no 8-wire choke; 0 ERC/DRC). Re-sim (`12/12` EXIT 0): **Shield 4/4 PASS** (`141.39–152.37 Ω`); **2-pair** `0 Ω` `MIN 144.39/146.19 Ω`, `MAX OP 134.85 Ω`, `MAX SH 125.80 Ω` (≥130 Ω to 26.5 MHz), **`110 nH` candidate 4/4 PASS (`139.56–159.34 Ω`)**; **4-pair** `0 Ω` `89.7–126.5 Ω` (`110 nH` `MIN` PASS `135.2–150.9 Ω`); `I1` 100 MHz Eth 0 degradation. **U4**: no hardware change (unpowered = 2-pair default kept; 민서 edits `spec U4` ISN exception text directly).
  - **§1e–1f `H3` Fixtures (`H3-final`)**: `IEC100_Term` `R3/R8` `249 → 274 Ω` (`CRGH2512F274R`, 0 copper change → `500 MHz` `40.376–40.666 dB`, worst `±1%` `40.103 dB ≥ 40 dB`, SA `≤ −7.09 dBm @ 2 W`); `CoilJig` 2-layer GND cutout under `J3` cradle (`2D 5.58 → 1.491 pF`, `3D Laplace 5.210 → 2.176 pF` → `S2` PASS: `L 2.48 µH`, `S21_null 150.32 MHz`, `Z_ser 130.64–133.02 MHz ≥ 120 MHz`, 0 BOM change; C6 solid GND pad connections retained). **0 violations across all 5 fixtures!**
  - **§2 `CTRL_COMMON` (`H2-CTRL-final`)**: Added `C16` (`100 nF 50 V 1206 X7R`, `BOM-67` +2 across `CTRL_1/2`) directly beside `U3.5` (`/VBUS_RAW`, `2.32 mm` to `U3.5`, `2.31 mm ≤ 5 mm` to `J1 VBUS`, GND via `0.55 mm ≤ 1 mm` → Item 4a `/VBUS_RAW` promoted to `통과`; `J2.3 +3V3` no local cap needed; principle locked: datasheet-recommended parts never deferred to Rev 2).
  - **§4 V-check Cleanup**: All 5 `*_vcheck.md` reports pass `tools/vcheck.py --check-signoff` (`171/171` signed, `9/9` Item 6 PASS) with **0 deferred/Rev2/waiting-fix strings** remaining.
  - **§5 `LISN L3` CM/DM Separation Rule & §6 Software Backlog (`P4-final` rev9)**: Recorded `TT1-6` ~33 dB (`≤ 50 MHz`) / ~20 dB (`108 MHz`) = Tekbox TBLM1 (19.5 dB), Jan S3 calibration measurement, exact rule `"큰 쪽 모드는 항상 신뢰. 작은 쪽은 두 모드 차이 ≤ (분리도 − 19 dB)일 때 ±1 dB 이내로 신뢰."`, compliance via `+선/−선` standalone & CM/DM diagnostic only, and SW backlog (`ISN 쌍 모드` + `LISN 모드` logged with measurements). 28/28 spec IDs intact, `spec/spec.md` untouched.
  - **§7–§8 & `[Claude 추가]` #4 Final BOM v2.2 & Mon 12/14 RFQ (`P2-final`, `D3-final`, `D4` GLBs)**:
    - Reconciled ALL missing `H1` `ADD` parts (`BOM-90..96`: `D3 BZG03C75-M3_A-08`, `C1 C1206C473K2RACTU`, `R2 CRM2512-FX-2001ELF`, `D4 DDZ9699S-7`, `D7 SMAT70A-13-F`, `D6 SMCJ85A`, `C14 CC1206DRNPO9BN6R8`) + real PCB qty reconciliation (`BAV99-QR`, `1729128`, `1581-02`, `S1B-13-F`, `BOM-65`, `BOM-67`, `CTRL C16 ×2`, `ISN L5 0 Ω`, `BOM-88 CRGH2512F274R`): **92 rows · 557 pcs · `$815.34 USD`** net (`vendor_asm_qty`: `261 pcs / $402.71`, **232 SMT placements / 60 types, 29 THT/edge-SMA / 179 pins**; `loose_qty`: `296 pcs / $412.63`; Option A `588 pcs / $863.91`).
    - Inserted 민서's **verbatim `"판넬 1 금액 고정 조건"`** 3-sentence text into `ai/work/P2_rfq.txt`.
    - **16 1 oz VAT-incl KRW scenarios (FLAGGING 4 HIGH TIERS > 4,000,000원)**:
      - Archive setup / 9-panel: Baseline `2,413,238 / 2,993,221 / 3,609,952원`; Option A `2,502,715 / 3,088,663 / 3,712,211원`
      - Public 70만 setup / 9-panel: Baseline SMT+THT `3,073,238 / 3,543,221 / **4,049,952원 (+49,952)**` (SMT-only `3,762,412원`); Option A SMT+THT `3,162,715 / 3,638,663 / **4,152,211원 (+152,211)**` (SMT-only `3,864,671원`)
      - Public 70만 setup / whole-sheet: Baseline SMT+THT `3,134,349 / 3,634,888 / **4,178,285원 (+178,285)**` (SMT-only `3,890,745원`); Option A SMT+THT `3,223,826 / 3,730,330 / **4,280,545원 (+280,545)**` (SMT-only `3,993,005원`)
      - THT/edge-SMA loose saves `119,900 / 198,220 / 287,540원`, bringing **ALL 4 over-cap high tiers safely below `4,000,000원`**!
    - Synced `doc/reports/emc-bench-bom/` (`D3-final`, Chrome 6 widths 0 errors) and refreshed 5 KiCad GLBs (`lisn`, `isn-t8`, `ctrl`, `iec100`, `coil-jig`; Chrome 10/10 + 7/7 0 errors). **Reached Gate R3 (awaiting Claude R3 review & 민서's visual confirmation of `744272222` datasheet page 1 Schematic before finalizing Panel 2 Gerbers).**
- **Claude R3 PASS & Complete Panel 2 Gerber Release + D5 Connector Pinmap (`H2-ISN-L5`, `H3-silk-cleanup`, `D5-pinmap`, `R3-panel2`, `P2-L5`, `P4-L5`, `D3-L5`, `D4` GLBs, `STATUS: done`)**:
  - **`H2-ISN-L5` (`ISN_T8 L5` confirmed RF inductor, `744272222` hold lifted)**: Selected verified in-stock E12 1206 ceramic wirewound RF inductor **Abracon `AISC-1206-R12J-T`** (`120 nH ±5%`, `DCR ≤ 0.30 Ω`, `SRF ≥ 1100 MHz`, `Q ≥ 60`, Mouser `815-AISC-1206-R12J-T` ~1,947 in stock @ **`$0.71 USD`**, DK `535-12418-1-ND`; verified drop-in alternates Coilcraft `1206CS-121XGRC` `$1.55` & Abracon `AISC-1206-R10J-T` 100 nH DK 2,667 @ `$0.59`, `BOM-97`, 0 PCB copper change). Full 12/12 `sim/isn_t8/*.cir` re-sim: **2-pair `I4` 4/4 PASS (`141.00–160.69 Ω`, `±5%` `140.10–161.56 Ω`) & `VDF = 9.54–9.66 dB` (`≈ 9.5 dB` preserved!)**, **Shield 4/4 PASS (`141.39–152.37 Ω`, `VDF 9.54–9.62 dB`)**, **4-pair `MIN` 2/2 PASS (`136.46–150.78 Ω`)**, **4-pair `MAX` (`98.14–134.73 Ω` / `112.24–150.98 Ω`, `VDF 9.45–9.60 dB`) recorded as `1월 실측 확인 항목`**, `I1` 100 MHz Eth 0 degradation. ERC/DRC `--severity-all` 0/0.
  - **`H3-silk-cleanup` (All 5 Panel 2 fixtures)**: Fixed `Limiter2 D3` (`NUP2114UCMR6T1G`) symbol Pin 4 (`NC`) & Pin 6 (`I/O`) names (100% A1 PASS) and eliminated all **35 silkscreen overlap/clipping warnings + all metadata parity warnings → 0** across all 5 fixtures with **5/5 identical copper hashes** (C6 solid GND pads & `CoilJig` 2L cutout untouched; all 9/9 Panel 2 boards now pass `--severity-all` ERC=0 & DRC `--schematic-parity`=0!).
  - **`D5-pinmap` (`tools/gen_pinmap.py`, `tools/vcheck.py` Item 7, `doc/reports/emc-bench-pinmap/`)**: Built auto-extractor covering all **9 boards / 54 connectors / 204 pins**, integrated **V-check Item 7** (hard fail on any inter-board `J_CTRL 16/16` mismatch, schematic–PCB connector mismatch, or external pin sanity failure; verified with 6/6 negative injection tests), and published offline ATLAS 2-view SVG pinmap page (**110 SVGs** showing both board-top & mating-cable-facing views, Chrome 6 widths 0 errors). Registered in `doc/index.html` and `doc/reports.json`.
  - **`R3-panel2` (`tools/build_panel2.py`, `hw/panel2/`, `ai/work/R3.md`)**: Built deterministic Panel 2 (`304.000 × 295.000 mm`, 11 units / 9 unique models, 2L 1 oz 1.6 mm FR-4, 8 mm L/R & 5 mm T/B rails, 4× Ø3.2 mm tooling holes, 3× global fiducials, **V-cut 금지 · 밀링 + 43 breakout tabs / 296 Ø0.5 mm mousebites**, **min mousebite-to-SMA = `7.45 mm ≥ 5.0 mm`**, **0 `F.Paste` apertures in right bare zone `x > 195.5 mm`**). Exported complete vendor ZIP **`hw/panel2/out/emc_bench_panel2_r3_gerber.zip`** (`1,247.2 KB`, 154 files: panel Gerbers/Drills, left-only CPL **260 placements**, left-only BOM **71 lines / 261 parts 1:1 vs `ai/bom_v2.csv`**, CAM SVG, Korean `README_CAM.txt`, plus 9 standalone board packages). Visually inspected top/bottom/paste/fab PNGs.
  - **`P2-L5`, `P4-L5`, `D3-L5`, `D4` GLBs**: Updated `ai/bom_v2.csv` (`BOM-97` `AISC-1206-R12J-T`, `BOM-65 −1` → **93 rows · 557 pcs · `$815.94 USD`**, vendor `261 / $403.31` [232 SMT / 61 types, 29 THT/edge-SMA / 179 pins], loose `296 / $412.63`; Option A `588 / $864.51`; public 70만 / 9-panel 1 oz VAT-incl: Baseline SMT+THT `3,074,344 / 3,544,400 / 4,051,215원`, SMT-only `3,763,675원`; max Option A SMT-only whole-sheet `3,994,268원 < 4.0M`), synced `design/design.md` (rev10, 28/28 spec IDs), `doc/reports/emc-bench-bom/` (Chrome 6 widths 0 errors), and 5 refreshed GLBs (`isn-t8`, `limiter`, `iec100`, `osl`, `coil-jig`; Chrome 10/10 + 7/7 0 errors; `board-status.js` all Panel 2 boards promoted to `Claude 검토 통과`). **Ready for Monday 12/14 RFQ & Thursday 12/17 Panel 2 Gerber dispatch!**

</details>
