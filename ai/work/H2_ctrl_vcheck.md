# PCB 자동 V-Check 보고서 (6대 검증 항목)

- 생성 도구: `tools/vcheck.py` (기준: `tools/vcheck_boards.json`, `tools/pcb_parasitics.py`, `tools/laplace_3d.py`)
- 커밋 게이트: `python -B tools/vcheck.py --check-signoff <this_file.md>` (항목 6 전 보드 `PASS` 및 항목 1–5 모든 표시 행에 `TODO` 없는 1줄 근거 필수)

---

## Board: `ctrl_common` — CTRL_COMMON (CTRL_1 LISN / CTRL_2 ISN_T8 USB Controller)

- **PCB**: `hw\ctrl\ctrl_common\ctrl_common.kicad_pcb` (`sha256: edfb4f6286b3...`, `60.00 x 45.00 mm`)
- **Spec IDs**: `U1, U2, U3, U4` | **측정 대역**: `0.15–108.0 MHz`
- **환경 모델**: `h_sub=1.5 mm`, `t_cu=0.035 mm`, `eps_r=4.2`, `plate=10.0 mm`, `3D Laplace=OFF`
- **항목 6 판정:** PASS (`HARD GATE — FAIL 시 커밋 금지`)
- **항목 1–5 표시 건수:** `22`건 (`1:10`, `2:3`, `3:7`, `4a:2`, `4b:0`, `5:0`)

### 항목 1 — 주요 마디 숨은 L·C (`> 10%` 임피던스 기준 → `계산 대상`)

| 대상 네트 | f_max (MHz) | Z_local (Ω) | L_max (nH) | C_max (pF) | ωL/Z (%) | ωCZ (%) | 출처 | 판정 | 판정 근거 (spec 대입 결과 또는 영향 없음 근거 1줄) |
|---|---:|---:|---:|---:|---:|---:|---|---|---|
| `/USB_DP` | 108.00 | 45.0 | 4.07 | 5.31 | 6.1% | 16.2% | PCB (0.31)+5.00 | 계산 대상 | USB 2.0 FS 12 Mbps(f_fund=6 MHz, t_r=4–20 ns; 108 MHz는 보수적 플래그): L1→U1 5.085 mm(Δ=0.244 mm, 비아 0, 100% GND, C_PCB=0.31 pF) + USBLC6+DLW31SN900SQ2L로 U1 신호 무결성 충분 |
| `/USB_DM` | 108.00 | 45.0 | 4.26 | 5.31 | 6.4% | 16.2% | PCB (0.31)+5.00 | 계산 대상 | USB 2.0 FS 12 Mbps(f_fund=6 MHz, t_r=4–20 ns; 108 MHz는 보수적 플래그): L1→U1 5.329 mm(Δ=0.244 mm, 비아 0, 100% GND, C_PCB=0.31 pF) + USBLC6+DLW31SN900SQ2L로 U1 신호 무결성 충분 |
| `/USB_DP_CON` | 108.00 | 45.0 | 9.95 | 3.61 | 15.0% | 11.0% | PCB (0.61)+3.00 | 계산 대상 | USB 2.0 FS 12 Mbps J1→U3→L1 구간 11.39 mm(총합 16.64 mm, Δ=0.271 mm, C_PCB=0.61 pF, L=9.95 nH): 12 Mbps 기준 λ/100 미만 초단구간이며 USBLC6+DLW31SN으로 U1 충족 |
| `/USB_DM_CON` | 108.00 | 45.0 | 8.87 | 3.57 | 13.4% | 10.9% | PCB (0.57)+3.00 | 계산 대상 | USB 2.0 FS 12 Mbps J1→U3→L1 구간 10.09 mm(총합 16.37 mm, Δ=0.271 mm, C_PCB=0.57 pF, L=8.87 nH): 12 Mbps 기준 λ/100 미만 초단구간이며 USBLC6+DLW31SN으로 U1 충족 |
| `/ADC_V` | 10.00 | 1000.0 | 41.53 | 2.25 | 0.3% | 14.1% | PCB (2.25) | 계산 대상 | 정적/저속 DC(<10 Hz) LISN 전압 계측선: MCU 입력 C12(100 nF 1206) RC 필터 장착으로 C_PCB=2.25 pF는 100 nF 대비 0.002% 수준, L4/U2 계측 영향 없음 |
| `/ADC_I` | 10.00 | 1000.0 | 45.61 | 2.22 | 0.3% | 13.9% | PCB (2.22) | 계산 대상 | 정적/저속 DC(<10 Hz) LISN INA241A3 전류 계측선: MCU 입력 C13(100 nF 1206) RC 필터 장착으로 C_PCB=2.22 pF는 100 nF 대비 0.002% 수준, L4/U2 계측 영향 없음 |
| `/ADC_T1` | 10.00 | 1000.0 | 56.35 | 3.92 | 0.3% | 24.6% | PCB (3.92) | 계산 대상 | 정적/저속 DC(<10 Hz) LISN NTC1 온도 계측선: MCU 입력 C14(100 nF 1206) RC 필터 장착으로 C_PCB=3.92 pF는 100 nF 대비 0.004% 수준, L4/U2 계측 영향 없음 |
| `/ADC_T2` | 10.00 | 1000.0 | 57.11 | 3.24 | 0.4% | 20.3% | PCB (3.24) | 계산 대상 | 정적/저속 DC(<10 Hz) LISN NTC2 온도 계측선: MCU 입력 C15(100 nF 1206) RC 필터 장착으로 C_PCB=3.24 pF는 100 nF 대비 0.003% 수준, L4/U2 계측 영향 없음 |
| `/+5V_VBUS` | 108.00 | 50.0 | 66.01 | 6.70 | 89.6% | 22.7% | PCB (6.70) | 계산 대상 | DC 전원 레일(최악 CTRL_1 304.7 mA / CTRL_2 212.3 mA < 500 mA, 7ch TBD62003+10 kΩ 풀다운 U4 보장): C16(100 nF, /VBUS_RAW, J1 2.31 mm)+FB1(FBMH3216HM221NT)+C1(10 µF)+C3(1 µF)+C2(100 nF, J2.1 4.35 mm) 다단 디커플링으로 안정 |
| `/+3V3` | 108.00 | 50.0 | 146.71 | 16.20 | 199.1% | 55.0% | PCB (16.20) | 계산 대상 | AP2112K-3.3 DC 로직 레일: C4(10 µF)+C9(4.7 µF)+C5/C6/C7(100 nF ×3) 분산 디커플링 및 FB2+C8/C10 아날로그 분리 적용(J2.3 리본 출구는 수신측 LISN U2 인접 100 nF 존재·정적 DC 2.8–4.0 mA로 조치 불필요) |

### 항목 2 — 숨은 L·C 공진 주파수가 측정 대역 안 (`[f_res_min, f_res_max]` ∩ `[f_min, f_max]`)

| 대상 LC 쌍 | L 범위 (nH) | C 범위 (pF) | 공진 범위 (MHz) | 대역 (MHz) | 판정 | 판정 근거 (spec 대입 결과 또는 영향 없음 근거 1줄) |
|---|---|---|---|---|---|---|
| C1 (10 uF) x ESL on /+5V_VBUS | 1.00–1.50 | 8000000.00–10000000.00 | 1.30–1.78 | 0.15–108.00 | 표시 | 10 µF 1206 MLCC 고유 SRF(1.30–1.78 MHz)이나 병렬 C3(1 µF)·C2(100 nF), 입구 C16(100 nF) 및 FB1(220 Ω@100 MHz) 댐핑이 고주파 임피던스를 보완하며 RF 측정선과 무관한 DC 전원 레일로 영향 없음 |
| C12-C15 (100 nF) x ESL on ADC inputs | 1.00–1.20 | 95000.00–105000.00 | 14.18–16.33 | 0.15–108.00 | 표시 | 100 nF 1206 필터 캡 고유 SRF(14.18–16.33 MHz)이나 대상 신호가 <10 Hz 정적 DC(V/I/NTC)이고 LISN 직렬 소스 저항으로 댐핑돼 L4/U2 계측 영향 없음 |
| self-LC /+3V3 | 132.04–161.38 | 14.58–17.82 | 93.85–114.70 | 0.15–108.00 | 표시 | 무부하 배선 총 L·C 단순 공진(93.85–114.70 MHz)이나 실회로에서 C4(10 µF)·C9(4.7 µF)·C5/C6/C7(100 nF ×3) 분산 디커플링과 38개 GND 비아·B.Cu 솔리드 접지면이 댐핑해 공진 미발생 |

### 항목 3 — RF·측정 선 아래 GND 면 끊김 (`over_gnd < 99%` & 비차폐 `> 0.5 mm`)

| 네트 | 총 길이 (mm) | GND 피복 (%) | 비차폐 길이 (mm) | 판정 | 판정 근거 (spec 대입 결과 또는 영향 없음 근거 1줄) |
|---|---:|---:|---:|---|---|
| `/USB_DP` | 5.08 | 100.0% | 0.00 | 통과 | 자동 통과 |
| `/USB_DM` | 5.33 | 100.0% | 0.00 | 통과 | 자동 통과 |
| `/USB_DP_CON` | 11.39 | 83.4% | 1.89 | 표시 | J1 USB-C 패드/앵커 및 U3(USBLC6) 패드 인접 1.89 mm 국부 갭(L1→U1 100% GND): USB 2.0 FS 12 Mbps(λ/20 >85 mm) 기준 1.89 mm는 전기적 길이 미미해 U1 영향 없음 |
| `/USB_DM_CON` | 10.09 | 82.1% | 1.80 | 표시 | J1 USB-C 패드/앵커 인접 1.80 mm 국부 갭(L1→U1 100% GND): USB 2.0 FS 12 Mbps(λ/20 >85 mm) 기준 1.80 mm는 전기적 길이 미미해 U1 영향 없음 |
| `/ADC_V` | 44.53 | 70.3% | 13.23 | 표시 | 정적/저속 DC(<10 Hz) 계측선으로 B.Cu 점퍼/J2 THT 안티패드 횡단(13.23 mm); MCU 입력 C12(100 nF) 저역필터 및 4b 병행 0건 확인으로 L4/U2 영향 없음 |
| `/ADC_I` | 49.75 | 73.8% | 13.01 | 표시 | 정적/저속 DC(<10 Hz) 계측선으로 B.Cu 점퍼/J2 THT 안티패드 횡단(13.01 mm); MCU 입력 C13(100 nF) 저역필터 및 4b 병행 0건 확인으로 L4/U2 영향 없음 |
| `/ADC_T1` | 53.71 | 63.8% | 19.44 | 표시 | 정적/저속 DC(<10 Hz) 계측선으로 B.Cu 점퍼/J2 THT 안티패드 횡단(19.44 mm); MCU 입력 C14(100 nF) 저역필터 및 4b 병행 0건 확인으로 L4/U2 영향 없음 |
| `/ADC_T2` | 65.90 | 85.0% | 9.85 | 표시 | 정적/저속 DC(<10 Hz) 계측선으로 B.Cu 점퍼/J2 THT 안티패드 횡단(9.85 mm); MCU 입력 C15(100 nF) 저역필터 및 4b 병행 0건 확인으로 L4/U2 영향 없음 |
| `/+3V3_A` | 21.87 | 40.2% | 13.07 | 표시 | FB2(FBMH3216)→U1.9(VDDA) 10.24 mm B.Cu 배선으로 반대층 F.Cu GND 부재이나 정적 DC 아날로그 전원(<1 mA)이며 C8(100 nF)+C10(1 µF) 디커플링으로 잡음 억제, 영향 없음 |

### 항목 4a — 외부 유입선 커넥터 입구 5 mm 이내 커패시터 유무

| 유입 핀 (네트) | 최근접 캡 | 패드 끝 거리 (mm) | 중심 거리 (mm) | 판정 | 판정 근거 (spec 대입 결과 또는 영향 없음 근거 1줄) |
|---|---|---:|---:|---|---|
| J1.A4,A9,B4,B9 (/VBUS_RAW) | `C16.1` | 2.31 | 3.69 | 통과 | 자동 통과 |
| J2.1 (/+5V_VBUS) | `C2.1` | 4.35 | 6.10 | 통과 | 자동 통과 |
| J2.3 (/+3V3) | `C6.1` | 24.12 | 25.66 | 표시 | 조치 불필요(수신측 LISN U2 인접 100 nF 존재, CTRL_2 미사용 NC, 정적 DC 2.8–4.0 mA) |
| J3.1 (/+3V3) | `C7.1` | 11.29 | 13.31 | 표시 | J3(J_SWD)는 펌웨어 디버그 전용 헤더로 정상 EMC 측정 시 케이블 미접속(개방) 상태이므로 외부 유입 경로 없음(최근접 C7 11.29 mm, U1–U4 영향 없음) |
| J4.1 (/+3V3) | `C4.1` | 4.36 | 6.49 | 통과 | 자동 통과 |

### 항목 4b — 외부 유입선 vs 측정 경로 병행 (`≤ 1 mm`, `≥ 5 mm`) / 면대면 중첩 (`≥ 1 mm²`)

| 쌍 (유입선 vs 측정선) | 병행 길이 (mm) | 최소 간격 (mm) | 면대면 중첩 (mm²) | 판정 | 판정 근거 (spec 대입 결과 또는 영향 없음 근거 1줄) |
|---|---:|---:|---:|---|---|
| (외부 유입선 vs RF·측정선 병행/중첩 없음) | 0.00 | — | 0.00 | 통과 | 자동 통과 |

### 항목 5 — 짝 선 대칭 (`|ΔL| > 2.0 mm` 또는 `|ΔC| > 0.5 pF`)

| 짝 선 | L_A / L_B (mm) | ΔL (mm) | C_A / C_B (pF) | ΔC (pF) | 판정 | 판정 근거 (spec 대입 결과 또는 영향 없음 근거 1줄) |
|---|---|---:|---|---:|---|---|
| USB_DP / USB_DM (L1->U1) | 5.08 / 5.33 | 0.24 | 0.306 / 0.312 | 0.006 | 통과 | 자동 통과 |
| USB_DP_CON / USB_DM_CON (J1->L1) | 11.39 / 10.09 | 1.30 | 0.613 / 0.569 | 0.044 | 통과 | 자동 통과 |

### 항목 6 — 제작(DFM) 자동 실패 판정: **PASS**

| ID | 검사 항목 | 실측치 | 기준 | 판정 | 상세 |
|---|---|---|---|---|---|
| 6a | 최소 선폭 (>= 0.15 mm) | 0.180 mm | >= 0.15 mm | **PASS** |  |
| 6b | 동층 이종네트 최소 간격 (>= 0.15 mm) | 0.200 mm | >= 0.15 mm | **PASS** | F.Cu J1.A1(GND) <-> J1.B9(/VBUS_RAW) |
| 6c | 비존 구리-외곽(Edge.Cuts) 최소 이격 (>= 0.25 mm) | 1.050 mm | >= 0.25 mm | **PASS** | F.Cu trk(/+5V_VBUS) |
| 6d | 판넬 분리 방식 vs 엣지 커넥터 간섭 | milling+mousebite \| 감지 엣지커넥터: 없음 | V-cut 금지(엣지<0.5mm), SMA 변 탭 금지 | **PASS** | 탭 허용변: ['bottom', 'left', 'right', 'top'] |

---

## 첫 제작 기본 검사

- 검사 기준: `[Claude 추가 지시 — 2026-12-11]` 항목 A1(전 IC/커넥터/극성 부품 3중 핀-아웃 교차 검증) + 항목 A2(`J2` 키잉 박스 헤더 `61201621621` 교체 및 3-보드 16/16핀 교차 검증) + `[Claude 최종 지시 — 2026-12-11]` §2(`U3` `USBLC6-2SC6` 핀 5 `/VBUS_RAW` 인접 **`C16` 100 nF 1206 추가 반영**) 및 §4(전 항목 재검증)
- 자동 검증 스크립트: `temp/H2-CTRL-basic/audit_a1.py`, `temp/H2-CTRL-basic/inspect_a2.py`, `temp/H2-CTRL-final/verify_c16.py` | KiCad 10.0.0 ERC `0/0`, DRC `--refill-zones --save-board --schematic-parity` `0/0/0/0`

### 항목 A1 — 핀-아웃 3중 교차 검증표 (회로도 기호 ↔ PCB 풋프린트 패드·좌표 ↔ 제조사 데이터시트)

- **결과 요약:** `U1`(48/48), `U2`(16/16, `I1↔O1`..`I7↔O7` 역순 대칭 확인), `J1`(16핀 + 4 THT 실드, `CC1`/`CC2` 독립 5.1 kΩ 풀다운 `R1`/`R2`, KiCad 10 스톡 `USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal` 패드 좌표 100% 일치), `U4`(5/5), `U3`(6/6, 핀 5 `/VBUS_RAW` 인접 `C16` 100 nF 추가 반영), `D1`/`D2`(패드 1=K 캐소드 실크 C-브래킷/Fab 모따기, 패드 2=A 애노드), `L1`(4/4 CM 초크 장축 1↔4 / 2↔3), `SW1`(SPST-NO DFU 버튼) **전 핀 100% 일치 (불일치 0건, 블로커 0건)**.
- 참고: `CTRL_COMMON`은 별도 `BOARD_ID` 하드웨어 핀 없이 STM32 96-bit UID로 `CTRL_1`/`CTRL_2`를 식별하며, 예비 `PA4–PA7`은 `J4`(`J_SPARE`)로 인출된다. 기타 수동소자(`R1–R16`, `C1–C16` MLCC — **이번 판 `/VBUS_RAW` `C16` 100 nF 50 V 1206 X7R `C1206C104K5RACTU` `BOM-67` 포함**, `FB1–FB2`)는 모두 무극성 1206 패키지이다.

| 부품 | 핀 | 회로도 기호 | 풋프린트 패드 (상대좌표 mm) | 연결 네트 | 데이터시트 기능 | 대조 결과 |
|---|---|---|---|---|---|---|
| `U1` STM32F072CBT6 (LQFP-48) | `1` | `VBAT` | Pad `1` `(-4.1625, -2.75)` | `/+3V3` | VBAT (Backup supply -> +3V3) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `2` | `PC13` | Pad `2` `(-4.1625, -2.25)` | `NC` (`no_connect`) | PC13 (GPIO, NC) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `3` | `PC14` | Pad `3` `(-4.1625, -1.75)` | `NC` (`no_connect`) | PC14-OSC32_IN (GPIO, NC) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `4` | `PC15` | Pad `4` `(-4.1625, -1.25)` | `NC` (`no_connect`) | PC15-OSC32_OUT (GPIO, NC) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `5` | `PF0` | Pad `5` `(-4.1625, -0.75)` | `NC` (`no_connect`) | PF0-OSC_IN (GPIO, NC; HSI48 crystalless) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `6` | `PF1` | Pad `6` `(-4.1625, -0.25)` | `NC` (`no_connect`) | PF1-OSC_OUT (GPIO, NC) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `7` | `NRST` | Pad `7` `(-4.1625, 0.25)` | `/NRST` | NRST (Active-low reset; R5 10k pull-up + C11 100nF) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `8` | `VSSA` | Pad `8` `(-4.1625, 0.75)` | `GND` | VSSA (Analog GND) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `9` | `VDDA` | Pad `9` `(-4.1625, 1.25)` | `/+3V3_A` | VDDA (Analog 3.3V via FB2 + C8/C10) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `10` | `PA0` | Pad `10` `(-4.1625, 1.75)` | `/ADC_V` | PA0 / ADC_IN0 (LISN Voltage /ADC_V + C12) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `11` | `PA1` | Pad `11` `(-4.1625, 2.25)` | `/ADC_I` | PA1 / ADC_IN1 (LISN ISENSE /ADC_I + C13) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `12` | `PA2` | Pad `12` `(-4.1625, 2.75)` | `/ADC_T1` | PA2 / ADC_IN2 (LISN NTC1 /ADC_T1 + C14) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `13` | `PA3` | Pad `13` `(-2.75, 4.1625)` | `/ADC_T2` | PA3 / ADC_IN3 (LISN NTC2 /ADC_T2 + C15) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `14` | `PA4` | Pad `14` `(-2.25, 4.1625)` | `/SPARE_PA4` | PA4 / ADC_IN4 (Spare J4.3) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `15` | `PA5` | Pad `15` `(-1.75, 4.1625)` | `/SPARE_PA5` | PA5 / ADC_IN5 (Spare J4.4) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `16` | `PA6` | Pad `16` `(-1.25, 4.1625)` | `/SPARE_PA6` | PA6 / ADC_IN6 (Spare J4.5) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `17` | `PA7` | Pad `17` `(-0.75, 4.1625)` | `/SPARE_PA7` | PA7 / ADC_IN7 (Spare J4.6) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `18` | `PB0` | Pad `18` `(-0.25, 4.1625)` | `/DRV_IN1` | PB0 (Relay CH1 /DRV_IN1 -> U2.1 + R10 10k) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `19` | `PB1` | Pad `19` `(0.25, 4.1625)` | `/DRV_IN2` | PB1 (Relay CH2 /DRV_IN2 -> U2.2 + R11 10k) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `20` | `PB2` | Pad `20` `(0.75, 4.1625)` | `/STAT_LED_DRV` | PB2 (Status LED /STAT_LED_DRV -> R9 1k -> D2) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `21` | `PB10` | Pad `21` `(1.25, 4.1625)` | `NC` (`no_connect`) | PB10 (GPIO, NC) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `22` | `PB11` | Pad `22` `(1.75, 4.1625)` | `NC` (`no_connect`) | PB11 (GPIO, NC) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `23` | `VSS` | Pad `23` `(2.25, 4.1625)` | `GND` | VSS (Digital GND) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `24` | `VDD` | Pad `24` `(2.75, 4.1625)` | `/+3V3` | VDD (Digital 3.3V) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `25` | `PB12` | Pad `25` `(4.1625, 2.75)` | `NC` (`no_connect`) | PB12 (GPIO, NC) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `26` | `PB13` | Pad `26` `(4.1625, 2.25)` | `NC` (`no_connect`) | PB13 (GPIO, NC) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `27` | `PB14` | Pad `27` `(4.1625, 1.75)` | `NC` (`no_connect`) | PB14 (GPIO, NC) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `28` | `PB15` | Pad `28` `(4.1625, 1.25)` | `NC` (`no_connect`) | PB15 (GPIO, NC) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `29` | `PA8` | Pad `29` `(4.1625, 0.75)` | `NC` (`no_connect`) | PA8 (GPIO, NC) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `30` | `PA9` | Pad `30` `(4.1625, 0.25)` | `NC` (`no_connect`) | PA9 (GPIO, NC) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `31` | `PA10` | Pad `31` `(4.1625, -0.25)` | `NC` (`no_connect`) | PA10 (GPIO, NC) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `32` | `PA11` | Pad `32` `(4.1625, -0.75)` | `/USB_DM` | PA11 / USB_DM (/USB_DM <- L1.4 <- U3.6/1 <- J1.A7/B7) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `33` | `PA12` | Pad `33` `(4.1625, -1.25)` | `/USB_DP` | PA12 / USB_DP (/USB_DP <- L1.3 <- U3.4/3 <- J1.A6/B6) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `34` | `PA13` | Pad `34` `(4.1625, -1.75)` | `/SWDIO` | PA13 / SWDIO (J3.2) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `35` | `VSS` | Pad `35` `(4.1625, -2.25)` | `GND` | VSS (Digital GND) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `36` | `VDDIO2` | Pad `36` `(4.1625, -2.75)` | `/+3V3` | VDDIO2 (Independent I/O 3.3V -> +3V3) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `37` | `PA14` | Pad `37` `(2.75, -4.1625)` | `/SWCLK` | PA14 / SWCLK (J3.3) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `38` | `PA15` | Pad `38` `(2.25, -4.1625)` | `NC` (`no_connect`) | PA15 (GPIO, NC) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `39` | `PB3` | Pad `39` `(1.75, -4.1625)` | `/DRV_IN3` | PB3 (Relay CH3 /DRV_IN3 -> U2.3 + R12 10k) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `40` | `PB4` | Pad `40` `(1.25, -4.1625)` | `/DRV_IN4` | PB4 (Relay CH4 /DRV_IN4 -> U2.4 + R13 10k) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `41` | `PB5` | Pad `41` `(0.75, -4.1625)` | `/DRV_IN5` | PB5 (Relay CH5 /DRV_IN5 -> U2.5 + R14 10k) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `42` | `PB6` | Pad `42` `(0.25, -4.1625)` | `/DRV_IN6` | PB6 (Relay CH6 /DRV_IN6 -> U2.6 + R15 10k) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `43` | `PB7` | Pad `43` `(-0.25, -4.1625)` | `/DRV_IN7` | PB7 (Relay CH7 /DRV_IN7 -> U2.7 + R16 10k) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `44` | `BOOT0` | Pad `44` `(-0.75, -4.1625)` | `/BOOT0` | BOOT0 (R7 10k GND + R6 1k <- SW1 DFU -> +3V3) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `45` | `PB8` | Pad `45` `(-1.25, -4.1625)` | `NC` (`no_connect`) | PB8 (GPIO, NC) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `46` | `PB9` | Pad `46` `(-1.75, -4.1625)` | `NC` (`no_connect`) | PB9 (GPIO, NC) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `47` | `VSS` | Pad `47` `(-2.25, -4.1625)` | `GND` | VSS (Digital GND) | **일치** |
| `U1` STM32F072CBT6 (LQFP-48) | `48` | `VDD` | Pad `48` `(-2.75, -4.1625)` | `/+3V3` | VDD (Digital 3.3V) | **일치** |
| `U2` TBD62003AFWG-EL (SOIC-16) | `1` | `I1` | Pad `1` `(-2.475, -4.445)` | `/DRV_IN1` | I1 (CH1 Input <- PB0 + R10 10k; pairs with O1=Pin 16) | **일치** |
| `U2` TBD62003AFWG-EL (SOIC-16) | `2` | `I2` | Pad `2` `(-2.475, -3.175)` | `/DRV_IN2` | I2 (CH2 Input <- PB1 + R11 10k; pairs with O2=Pin 15) | **일치** |
| `U2` TBD62003AFWG-EL (SOIC-16) | `3` | `I3` | Pad `3` `(-2.475, -1.905)` | `/DRV_IN3` | I3 (CH3 Input <- PB3 + R12 10k; pairs with O3=Pin 14) | **일치** |
| `U2` TBD62003AFWG-EL (SOIC-16) | `4` | `I4` | Pad `4` `(-2.475, -0.635)` | `/DRV_IN4` | I4 (CH4 Input <- PB4 + R13 10k; pairs with O4=Pin 13) | **일치** |
| `U2` TBD62003AFWG-EL (SOIC-16) | `5` | `I5` | Pad `5` `(-2.475, 0.635)` | `/DRV_IN5` | I5 (CH5 Input <- PB5 + R14 10k; pairs with O5=Pin 12) | **일치** |
| `U2` TBD62003AFWG-EL (SOIC-16) | `6` | `I6` | Pad `6` `(-2.475, 1.905)` | `/DRV_IN6` | I6 (CH6 Input <- PB6 + R15 10k; pairs with O6=Pin 11) | **일치** |
| `U2` TBD62003AFWG-EL (SOIC-16) | `7` | `I7` | Pad `7` `(-2.475, 3.175)` | `/DRV_IN7` | I7 (CH7 Input <- PB7 + R16 10k; pairs with O7=Pin 10) | **일치** |
| `U2` TBD62003AFWG-EL (SOIC-16) | `8` | `GND` | Pad `8` `(-2.475, 4.445)` | `GND` | GND (Substrate Ground) | **일치** |
| `U2` TBD62003AFWG-EL (SOIC-16) | `9` | `COM` | Pad `9` `(2.475, 4.445)` | `/+5V_VBUS` | COM (Freewheeling clamp diode cathode -> +5V_VBUS) | **일치** |
| `U2` TBD62003AFWG-EL (SOIC-16) | `10` | `O7` | Pad `10` `(2.475, 3.175)` | `/RLY_7` | O7 (CH7 Sink Output -> /RLY_7 -> J2.16; pairs with I7=Pin 7) | **일치** |
| `U2` TBD62003AFWG-EL (SOIC-16) | `11` | `O6` | Pad `11` `(2.475, 1.905)` | `/RLY_6` | O6 (CH6 Sink Output -> /RLY_6 -> J2.14; pairs with I6=Pin 6) | **일치** |
| `U2` TBD62003AFWG-EL (SOIC-16) | `12` | `O5` | Pad `12` `(2.475, 0.635)` | `/RLY_5` | O5 (CH5 Sink Output -> /RLY_5 -> J2.13; pairs with I5=Pin 5) | **일치** |
| `U2` TBD62003AFWG-EL (SOIC-16) | `13` | `O4` | Pad `13` `(2.475, -0.635)` | `/RLY_4` | O4 (CH4 Sink Output -> /RLY_4 -> J2.8; pairs with I4=Pin 4) | **일치** |
| `U2` TBD62003AFWG-EL (SOIC-16) | `14` | `O3` | Pad `14` `(2.475, -1.905)` | `/RLY_3` | O3 (CH3 Sink Output -> /RLY_3 -> J2.7; pairs with I3=Pin 3) | **일치** |
| `U2` TBD62003AFWG-EL (SOIC-16) | `15` | `O2` | Pad `15` `(2.475, -3.175)` | `/RLY_2` | O2 (CH2 Sink Output -> /RLY_2 -> J2.6; pairs with I2=Pin 2) | **일치** |
| `U2` TBD62003AFWG-EL (SOIC-16) | `16` | `O1` | Pad `16` `(2.475, -4.445)` | `/RLY_1` | O1 (CH1 Sink Output -> /RLY_1 -> J2.5; pairs with I1=Pin 1) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `A1` | `GND` | Pad `A1` `(-3.2, -3.68)` | `GND` | GND (paired w/ B12 at (-3.2,-3.68)) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `A12` | `GND` | Pad `A12` `(3.2, -3.68)` | `GND` | GND (paired w/ B1 at (+3.2,-3.68)) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `A4` | `VBUS` | Pad `A4` `(-2.4, -3.68)` | `/VBUS_RAW` | VBUS (paired w/ B9 at (-2.4,-3.68) -> /VBUS_RAW + C16 100nF) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `A5` | `CC1` | Pad `A5` `(-1.25, -3.68)` | `/USB_CC1` | CC1 (independent R1 5.1 kΩ pulldown -> GND) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `A6` | `D+` | Pad `A6` `(-0.25, -3.68)` | `/USB_DP_CON` | D+ (tied w/ B6 -> /USB_DP_CON) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `A7` | `D-` | Pad `A7` `(0.25, -3.68)` | `/USB_DM_CON` | D- (tied w/ B7 -> /USB_DM_CON) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `A8` | `SBU1` | Pad `A8` `(1.25, -3.68)` | `NC` (`no_connect`) | SBU1 (NC, no_connect) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `A9` | `VBUS` | Pad `A9` `(2.4, -3.68)` | `/VBUS_RAW` | VBUS (paired w/ B4 at (+2.4,-3.68) -> /VBUS_RAW + C16 100nF) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `B1` | `GND` | Pad `B1` `(3.2, -3.68)` | `GND` | GND (paired w/ A12 at (+3.2,-3.68)) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `B12` | `GND` | Pad `B12` `(-3.2, -3.68)` | `GND` | GND (paired w/ A1 at (-3.2,-3.68)) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `B4` | `VBUS` | Pad `B4` `(2.4, -3.68)` | `/VBUS_RAW` | VBUS (paired w/ A9 at (+2.4,-3.68) -> /VBUS_RAW + C16 100nF) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `B5` | `CC2` | Pad `B5` `(1.75, -3.68)` | `/USB_CC2` | CC2 (independent R2 5.1 kΩ pulldown -> GND) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `B6` | `D+` | Pad `B6` `(0.75, -3.68)` | `/USB_DP_CON` | D+ (tied w/ A6 -> /USB_DP_CON) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `B7` | `D-` | Pad `B7` `(-0.75, -3.68)` | `/USB_DM_CON` | D- (tied w/ A7 -> /USB_DM_CON) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `B8` | `SBU2` | Pad `B8` `(-1.75, -3.68)` | `NC` (`no_connect`) | SBU2 (NC, no_connect) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `B9` | `VBUS` | Pad `B9` `(-2.4, -3.68)` | `/VBUS_RAW` | VBUS (paired w/ A4 at (-2.4,-3.68) -> /VBUS_RAW + C16 100nF) | **일치** |
| `J1` USB4105-GF-A (USB-C 16P+4SH) | `SH` | `SHIELD` | Pad `SH` `(-4.32,-3.105), (-4.32,1.075), (4.32,-3.105), (4.32,1.075)` | `/USB_SHIELD` | SHIELD (4x THT oval stakes -> /USB_SHIELD -> R3 0Ω -> GND) | **일치** |
| `U4` AP2112K-3.3TRG1 (SOT-23-5) | `1` | `VIN` | Pad `1` `(-1.1375, -0.95)` | `/+5V_VBUS` | VIN (5V Input -> /+5V_VBUS + C3 1µF) | **일치** |
| `U4` AP2112K-3.3TRG1 (SOT-23-5) | `2` | `GND` | Pad `2` `(-1.1375, 0)` | `GND` | GND (Ground) | **일치** |
| `U4` AP2112K-3.3TRG1 (SOT-23-5) | `3` | `EN` | Pad `3` `(-1.1375, 0.95)` | `/LDO_EN` | EN (Active-high Enable -> R4 10k -> /+5V_VBUS) | **일치** |
| `U4` AP2112K-3.3TRG1 (SOT-23-5) | `4` | `NC` | Pad `4` `(1.1375, 0.95)` | `NC` (`no_connect`) | NC (No internal connection, no_connect) | **일치** |
| `U4` AP2112K-3.3TRG1 (SOT-23-5) | `5` | `VOUT` | Pad `5` `(1.1375, -0.95)` | `/+3V3` | VOUT (3.3V 600mA Output -> /+3V3 + C4 10µF) | **일치** |
| `U3` USBLC6-2SC6 (SOT-23-6) | `1` | `I/O1` | Pad `1` `(-1.1375, -0.95)` | `/USB_DM_CON` | I/O1 (Line 1 ESD pass-through w/ Pin 6 -> /USB_DM_CON) | **일치** |
| `U3` USBLC6-2SC6 (SOT-23-6) | `2` | `GND` | Pad `2` `(-1.1375, 0)` | `GND` | GND (ESD return ground) | **일치** |
| `U3` USBLC6-2SC6 (SOT-23-6) | `3` | `I/O2` | Pad `3` `(-1.1375, 0.95)` | `/USB_DP_CON` | I/O2 (Line 2 ESD pass-through w/ Pin 4 -> /USB_DP_CON) | **일치** |
| `U3` USBLC6-2SC6 (SOT-23-6) | `4` | `I/O2` | Pad `4` `(1.1375, 0.95)` | `/USB_DP_CON` | I/O2 (Line 2 ESD pass-through w/ Pin 3 -> /USB_DP_CON) | **일치** |
| `U3` USBLC6-2SC6 (SOT-23-6) | `5` | `VBUS` | Pad `5` `(1.1375, 0)` | `/VBUS_RAW` | VBUS (5V Rail clamp -> /VBUS_RAW + C16 100nF local decoupling) | **일치** |
| `U3` USBLC6-2SC6 (SOT-23-6) | `6` | `I/O1` | Pad `6` `(1.1375, -0.95)` | `/USB_DM_CON` | I/O1 (Line 1 ESD pass-through w/ Pin 1 -> /USB_DM_CON) | **일치** |
| `D1` PWR_LED (LED_1206) | `1` | `K` | Pad `1` `(-1.4, 0)` | `GND` | K Cathode (silk C-bracket / Fab chamfer -> GND) | **일치** |
| `D1` PWR_LED (LED_1206) | `2` | `A` | Pad `2` `(1.4, 0)` | `/PWR_LED_A` | A Anode (<- R8 1k <- /+3V3, ~1.3 mA PWR_LED) | **일치** |
| `D2` STAT_LED (LED_1206) | `1` | `K` | Pad `1` `(-1.4, 0)` | `GND` | K Cathode (silk C-bracket / Fab chamfer -> GND) | **일치** |
| `D2` STAT_LED (LED_1206) | `2` | `A` | Pad `2` `(1.4, 0)` | `/STAT_LED_A` | A Anode (<- R9 1k <- PB2 /STAT_LED_DRV, active-HIGH ~1.3 mA) | **일치** |
| `L1` DLW31SN900SQ2L (1206 4P) | `1` | `1` | Pad `1` `(-1.325, -0.575)` | `/USB_DM_CON` | Coil 1 In (3.2mm long axis 1<->4: /USB_DM_CON) | **일치** |
| `L1` DLW31SN900SQ2L (1206 4P) | `2` | `2` | Pad `2` `(-1.325, 0.575)` | `/USB_DP_CON` | Coil 2 In (3.2mm long axis 2<->3: /USB_DP_CON) | **일치** |
| `L1` DLW31SN900SQ2L (1206 4P) | `3` | `3` | Pad `3` `(1.325, 0.575)` | `/USB_DP` | Coil 2 Out (3.2mm long axis 2<->3: /USB_DP -> U1.33) | **일치** |
| `L1` DLW31SN900SQ2L (1206 4P) | `4` | `4` | Pad `4` `(1.325, -0.575)` | `/USB_DM` | Coil 1 Out (3.2mm long axis 1<->4: /USB_DM -> U1.32) | **일치** |
| `SW1` PTS645SM43SMTR92 (6×6 SMD) | `1` | `1` | Pad `1` `(-3.98,-2.25), (3.98,-2.25)` | `/+3V3` | SPST Terminal 1 (2x shorted pads y=-2.25 -> /+3V3) | **일치** |
| `SW1` PTS645SM43SMTR92 (6×6 SMD) | `2` | `2` | Pad `2` `(-3.98,2.25), (3.98,2.25)` | `/BOOT0_SW` | SPST Terminal 2 (2x shorted pads y=+2.25 -> /BOOT0_SW -> R6 1k -> BOOT0) | **일치** |

### 항목 §2 — `U3` (`USBLC6-2SC6`) 핀 5 `/VBUS_RAW` 인접 `C16` (`100 nF 1206`) 추가 반영

| 검사 항목 | 사양 / 실측치 | 기준 | 판정 |
|---|---|---|---|
| 부품 사양 (`C16`) | `100nF` 50 V X7R 1206 MLCC · MPN `C1206C104K5RACTU` · `Capacitor_SMD:C_1206_3216Metric` · `BOM_ID = BOM-67` | ST `USBLC6-2SC6` 데이터시트 권장 회로 (이번 판 반영) | **반영 완료** |
| 연결 및 배치 좌표 | `C16.1`=`/VBUS_RAW` `(10.725, 26.40)`, `C16.2`=`GND` `(13.675, 26.40)` (`C16` 중심 `(12.20, 26.40, 0°)`; `R2` `(11.50, 30.30, 90°)`로 `1.50 mm` 하향 조정해 코트야드 `0.47 mm` 확보) | `U3` 핀 5 직인접 & 코트야드 겹침 0건 | **일치** |
| `J1` `VBUS` / `U3.5` 이격 | `C16.1`↔`J1.A9/B4` 패드 끝 **`2.31 mm`** (중심 `3.69 mm`), `C16.1`↔`U3.5` 패드 끝 **`2.32 mm`** (중심 `3.81 mm`) | 항목 4a `≤ 5.0 mm` → **`통과` 승격** | **통과** |
| 전용 GND 비아 | `0.3/0.6 mm` GND 비아 `(14.800, 26.400)` — `C16.2` GND 패드 끝→비아 중심 **`0.55 mm`** (링 끝 `0.25 mm`, `0.40 mm` 직결 스텁) | `≤ 1.0 mm` | **충족** |
| USB 차동쌍 & DRC/ERC | `/USB_DP` `5.085 mm` vs `/USB_DM` `5.329 mm` (Δ=`0.244 mm`, 비아 0, 100% GND 무변경) · ERC `0/0`, DRC `0/0/0/0` | 무훼손 & 0 위반 | **PASS (exit 0)** |

### 항목 A2 — `J2` 키잉 박스 헤더(`61201621621`) 교체 및 코트야드·기구 간섭 해소

| 검사 항목 | 변경 전 | 변경 후 (`61201621621`) | 대조 결과 |
|---|---|---|---|
| 풋프린트 / MPN / DigiKey | `PinHeader_2x08_P2.54mm_Vertical` / `61301621121` (비키잉) | `Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical` / `61201621621` / `732-2095-ND` (키잉 박스 헤더) | **교체 완료** |
| `J2` 배치 좌표 및 코트야드 | `(53.50, 13.60, 0°)` / `F.CrtYd [51.73..57.82, 11.83..33.15]` | `(53.50, 13.60, 0°)` 유지 / `F.CrtYd [49.82..59.72, 8.00..36.98]` (`60×45 mm` 기판 내 완전 수용) | **일치** |
| 인접 부품 재배치 (코트야드 겹침 해소) | `C2`(48.80,12.20), `D2`(48.80,8.00), `R9`(43.80,8.00), `C13`(49.30,35.80) | `C2`(47.40,12.20,90°; `J2.1` 패드 끝 `4.35 mm ≤ 5 mm` 유지), `D2`(47.20,8.00,180°) + `R9`(41.80,8.00,0°), `C13`(49.55,39.50,-90°; 외곽 이격 `1.45 mm ≥ 0.25 mm`) | **DRC 코트야드 0건** |
| M3 접지 홀 `H2` / `H4` 기구 이격 | `H2(55.5,4.5)`, `H4(55.5,40.5)` (Ø5.5 mm 나사머리 r=2.75 mm, Ø6.5 mm 패드 r=3.25 mm) | `H2`→슈라우드 외벽 `4.00 mm` (**나사머리 이격 `1.25 mm`**, 패드 `0.75 mm`); `H4`→슈라우드 외벽 `4.02 mm` (**나사머리 이격 `1.27 mm`**, 패드 `0.77 mm`) | **기준(`≥ 1.2 mm`) 충족** |
| KiCad 10 CLI 독립 검증 | ERC 0/0, DRC 0/0/0/0 | `sch erc` **오류 0 / 경고 0**, `pcb drc --refill-zones --save-board --schematic-parity` **위반 0 / 경고 0 / 미연결 0 / 패리티 0** | **PASS (exit 0)** |

### 마스터 3-보드 16/16핀 `J_CTRL` 교차 검증표 (`CTRL J2` ↔ `LISN J_CTRL1` ↔ `ISN_T8 J9`)

- 넷리스트 근거: `CTRL_COMMON J2` (`Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical`), `LISN_MAIN J_CTRL1` (`Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical`), `ISN_T8 J9` (`Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical`).
- **키잉 1:1 직결(미러 반전 0건) 검증:** 양단 보드 모두 동일한 수직 키잉 박스 헤더 **`61201621621` (`Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical`, DIN 41651 / IEC 60603-13)**를 사용하면 상면(체결면) 기준 홀수열(`1,3,5,7,9,11,13,15`) 외벽 중앙에 키잉 노치가 위치하고 핀 1이 좌상단`(0,0)`에 고정된다. 표준 직결형(straight-through) 16심 키잉 IDC 플랫 리본 케이블(양단 IDC 소켓의 키잉 돌기가 동일 방향이고 1번 적색선이 양단 소켓 핀 1 삼각형에 일치)을 양단에 체결하면 리본 도체 `k`가 양단 커넥터의 정확히 **핀 `k` ↔ 핀 `k` (`k = 1..16`)**에 1:1 연결되며, 좌우 미러 반전이나 180° 역삽입(`+5V_VBUS`↔`RLY_7` 단락)이 물리적으로 완전 차단된다.

| 핀 | `CTRL_COMMON J2` 네트 | `LISN_MAIN J_CTRL1` 네트 | `ISN_T8 J9` 네트 | 직결 IDC 케이블 매핑 | 대조 결과 |
|---:|---|---|---|---|---|
| **1** | `/+5V_VBUS` | `/+5V_VBUS` | `/+5V_VBUS` | Pin 1 ↔ Pin 1 (도체 #1) | **1:1 일치** |
| **2** | `GND` | `/GND` | `/GND` | Pin 2 ↔ Pin 2 (도체 #2) | **1:1 일치** |
| **3** | `/+3V3` | `/+3V3` | `NC` (미사용) | Pin 3 ↔ Pin 3 (도체 #3) | **1:1 일치** |
| **4** | `GND` | `/GND` | `/GND` | Pin 4 ↔ Pin 4 (도체 #4) | **1:1 일치** |
| **5** | `/RLY_1` | `/RLY_1` | `/RLY_1` | Pin 5 ↔ Pin 5 (도체 #5) | **1:1 일치** |
| **6** | `/RLY_2` | `/RLY_2` | `/RLY_2` | Pin 6 ↔ Pin 6 (도체 #6) | **1:1 일치** |
| **7** | `/RLY_3` | `/RLY_3` | `/RLY_3` | Pin 7 ↔ Pin 7 (도체 #7) | **1:1 일치** |
| **8** | `/RLY_4` | `/RLY_4` | `NC` (미사용) | Pin 8 ↔ Pin 8 (도체 #8) | **1:1 일치** |
| **9** | `/ADC_V` | `/ADC_V` | `NC` (미사용) | Pin 9 ↔ Pin 9 (도체 #9) | **1:1 일치** |
| **10** | `/ADC_I` | `/ADC_I` | `NC` (미사용) | Pin 10 ↔ Pin 10 (도체 #10) | **1:1 일치** |
| **11** | `/ADC_T1` | `/ADC_T1` | `NC` (미사용) | Pin 11 ↔ Pin 11 (도체 #11) | **1:1 일치** |
| **12** | `/ADC_T2` | `/ADC_T2` | `NC` (미사용) | Pin 12 ↔ Pin 12 (도체 #12) | **1:1 일치** |
| **13** | `/RLY_5` | `/RLY_5` | `NC` (미사용) | Pin 13 ↔ Pin 13 (도체 #13) | **1:1 일치** |
| **14** | `/RLY_6` | `/RLY_6` | `NC` (미사용) | Pin 14 ↔ Pin 14 (도체 #14) | **1:1 일치** |
| **15** | `GND` | `/GND` | `/GND` | Pin 15 ↔ Pin 15 (도체 #15) | **1:1 일치** |
| **16** | `/RLY_7` | `/RLY_7` | `NC` (미사용) | Pin 16 ↔ Pin 16 (도체 #16) | **1:1 일치** |
