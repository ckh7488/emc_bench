# EMC 벤치 작업과 인계

**2026-12-15 · v2.6**　[사용자 요구사항](../spec/spec.md) · [현재 상태](STATE.md) · [설계 검증](../design/design.md)

| 작업 | 상태 | 참조 |
|---|---|---|
| 사용자 명세와 그림 사용법 | [v2.6 원본](../doc/EMC_Spec.html)과 [R5 사용 절차서](../doc/EMC_Map.html) · [인쇄본·부록](../output/pdf/EMC_R5_Procedure.pdf) | [문서 검사](../test/documents.md) |
| 01 | M2.4 실장과 코일 선별 | [조립](../hw/bench_r5/lisn/ORDER.md) |
| 01 조정 | 실제 임피던스·위상·차단량 대조 | [시험과 조정](../hw/bench_r5/lisn/README.md) |
| 02 | 비PoE ISN R1.2 두 판. 2쌍·4쌍별 조립 및 링크 실측 전 | [02 권선과 실장](../hw/bench_r5/isn/build.md) |
| 05A·B | M4.2 두 장, 실물 검증 전 | [수신기 보호](../spec/boards/05_Limiter.md) |
| 07~09 | R2 기구, 핀과 계산 | [지그](../hw/bench_r5/auxiliary/README.md) |
| 구매 및 조립 | 업체가 조달 가능한 PCB 외 자재도 포함한다. 85품번과 에나멜선 총 10 m(발송본 4 m). 위탁 175곳, 수작업 87곳 | [구매표](../output/r5/EMC_R5_BOM.xlsx) · [조립 ZIP](../output/r5/EMC_R5_Assembly_8.zip) · [계산 근거](../hw/bench_r5/quote/models.md) |
| 견적 요청 | 7종 8장 중 외주 5장 견적을 12월 15일 요청했다. 02 적층, 05 표면처리, 완성 두께와 수급 회신 확인 | [발송본](../output/r5/BMS_테스트_보드_견적자료.zip) · [현행 ZIP 대조](work/R5_PCB_USAGE_REVIEW.md) |

## 작업 원칙

- 사용자가 정하는 요구사항과 보드 구현을 구분한다. 새 목표를 합의 없이 확정하거나 낮추지 않는다. 다른 작업자의 변경은 보존하고 작업 경로를 분리한다.
- [요구사항 원본](../doc/EMC_Spec.html#common)과 [현재 상태](STATE.md)를 먼저 읽는다. 텍스트 명세는 원본에서 자동 생성한다. 현행 작업에는 v2.6을 적용한다. [설계·수량표](../hw/bench_r5/README.md)에서 가견적과 후속 시험 후보를 구분한다. 아래의 과거 일정, 대상 보드, 도면과 승인 상태는 이전 세대에 한정한다.
- 전기·기구 설계가 바뀌면 회로도·기판 연결, ERC·DRC, 실장과 기생성분, 부품 정격 및 검증 방법을 함께 확인한다. 자동 검사 결과와 실측 여부를 따로 기록한다.
- 임시 작업은 `temp/`, 기존 업무 인계는 `ai/work/`에 둔다. `ai/ref/`는 비공개로 유지한다. 과거 비교 자료와 기존 검증 스크립트를 삭제하지 않는다.

### RF 설계 판정과 작업 중단 기준

1. [공통 명세](../spec/spec.md)의 필수 조건, 상용기 참고값, 가상 스트레스를 구분한다. 현재 부품 배치를 새 설계의 의무로 옮기지 않는다. 실제 사용 중 장비 보호와 필수 측정 성능을 먼저 확인한다.
2. 상용기와는 01 J5, 02 J10에서 같은 대역·종단·측정 방향·보호 옵션끼리 비교한다. 보호용 고정 감쇠가 들어간 구성에 같은 저손실·이득을 다시 요구하지 않는다. 명목 감쇠량을 빼서 통과시키지 않는다. ISN의 분배 손실과 정합·종단은 측정 기능이다.
3. VNA의 최종 RF 보호는 05가 맡는다. 05에 감쇠를 둘 수 있으며 01·02의 중복 제한이나 일괄 제거를 의무화하지 않는다. 05A는 01 J5 전용, 05B는 02 J10 전용이다. 전원·역극성·바이어스·USB 보호는 유지한다. PC는 접지·역급전·돌입전류를 따로 확인한다.
4. 부품 최적화 전에 같은 경로에서 보호에 필요한 최소 감쇠와 감도에 허용되는 최대 감쇠를 비교한다. 범위가 겹치지 않으면 같은 구성의 값 탐색을 멈추고 충돌 조건과 구조 대안을 보고한다. 입력 근거가 부족하면 미확인으로 기록하고 다음 판단을 바꿀 최소 시험을 지정한다. 새 근거가 없는 반복 계산은 중단한다.
5. 초도는 정격 50 Ω 부하와 검증된 별도 계측 경로를 쓴다. 05는 DUT 전압과 USB·SMA 외피 귀환 전류를 제한하지 못한다.

---

<details>
<summary>2026-12-12까지의 기록 펼치기 · 구형 제어기와 당시 판넬에 한정</summary>

## Conflict rules

1. **Exclusive write paths.**
   - Each task may write only the paths in its `writes` column, plus `temp/<ID>/` for scratch.
   - No two open tasks share a write path.
   - Everything else is read-only for that task.
2. **Single-writer files.** Only the orchestrator writes:
   - `ai/STATE.md`, `ai/TASKS.md`, `README.md`
   - `doc/index.html`, `doc/reports.json`
   - `doc/reports/emc-bench-flow/flow-data.js`
3. **Handoff instead of shared edits.**
   - A task records its results, its facts for STATE, and its open issues in its own `ai/work/<ID>.md`.
   - The orchestrator merges these into `ai/STATE.md` and the status column here.
   - Once merged, the orchestrator may delete the `ai/work/` file.
4. **Git: only the orchestrator commits.**
   - Workers never run `checkout`, `reset`, `stash`, `pull` or `commit` in the shared working copy.
   - If workers need branches, the orchestrator gives each its own `git worktree`.
5. **Never edit** `spec/` (owner only), `doc/assets/` or `doc/_template/`.
6. **Reading order.**
   - Every worker reads `spec/spec.md`, `ai/STATE.md` and its task row first.
   - Doc tasks also read `doc/STYLE.md`.
   - Mark unverified facts `[unverified]`.
7. **When to stop.** Stop and report in `ai/work/<ID>.md` only if the spec contradicts itself or the task cannot proceed.

## V-check completion gate (mandatory for all `hw/` board tasks `H*`)

모든 `hw/` 보드 작업(`H*`)의 완료 조건에 **`V-check 통과`**를 **`ERC = 0` · `DRC = 0` (`--schematic-parity`)과 같은 급**의 필수 조건으로 적용한다.

- **실행 도구**: `tools/vcheck.py` (`tools/pcb_parasitics.py` + `tools/laplace_3d.py` 3D 정전 용량 + `tools/vcheck_boards.json`)로 보드마다 자동 실행해 `ai/work/<ID>_vcheck.md`를 생성하고, `python -B tools/vcheck.py --check-signoff ai/work/<ID>_vcheck.md` 종료 코드 `0`을 통과해야 커밋할 수 있다.
- **자동 검사 6항목 (스크립트 자동 판정)**:
  1. **주요 마디 숨은 L·C**: 최고 주파수에서 `ωL` 또는 `1/(ωC)`(션트 결합 `ωC·Z_local`)가 그 자리 임피던스의 **10% 초과** → **`계산 대상`**으로 표시.
  2. **대역 내 공진**: 숨은 L·C 공진 주파수가 측정 대역 안 → 표시.
  3. **RF·측정 선 아래 GND 면 끊김** → 표시.
  4. **외부 유입선(USB, 리본, 전원)**: 커넥터 입구 **5 mm 이내 커패시터 유무**, 측정 경로와 **1 mm 이내로 5 mm 이상 병행** → 표시.
  5. **짝 선(`+/−`, `P/N`, `H/L`) 대칭**: 길이 차 **> 2 mm** 또는 용량 차 **> 0.5 pF** → 표시.
  6. **제작(DFM) 자동 실패**: 선폭·간격 **< 0.15 mm**, 판 가장자리 **< 0.25 mm**, 판넬 분리 방식과 엣지 커넥터 충돌 → **실패**.
  7. **커넥터 핀 배치 검사 (`tools/gen_pinmap.py`)**: 세 보드 `J_CTRL` 16핀 신호와 키 홈, 9종 기판의 회로도–기판 커넥터 연결, 외부 단자 극성을 대조한다. 리본 번호에서 `ADC_*`의 앞뒤 핀에 `RLY_*`가 오거나 핀 대조가 한 건이라도 다르면 실패한다.
- **판정·커밋 규칙**:
  - **6번 또는 7번 실패 시 커밋 금지** (`--check-signoff` 비정상 종료).
  - **1~5번 표시 항목**은 빠짐없이 `"spec 합격 조건 대입 결과"` 또는 `"영향 없음 근거 한 줄"` 중 하나를 `ai/work/<ID>_vcheck.md`에 적어야 커밋 가능(`TODO`/공란 잔존 시 `--check-signoff` 실패).
  - 불확실한 값은 **`[min, max]` 범위**로 넣고 **최악값**으로 판정하며, 시험 환경(**아래 10 mm 금속 기준판, 케이블**)을 모델에 포함한다.
- **Claude R 관문 규칙**: **Claude는 R 관문(R2·R3)에서 `ai/work/<ID>_vcheck.md`의 표시(flagged) 항목만 검토한다.**
- **첫 제작 기본 검사 (2026-12-11 추가, 12/17 거버 전 필수 · `ai/work/<ID>_vcheck.md`에 수록)**:
  - **A1 (최우선 — 핀 배치 대조)**: 모든 능동·극성 부품의 `"회로도 기호 ↔ 풋프린트 ↔ 데이터시트 핀 표"` 작성 (불일치 0건 필수; 발견 시 즉시 작업 중단 후 보고).
  - **A2 (보드 간 연결)**: `J_CTRL` 2×8 헤더를 키 달린 2.54 mm 박스 헤더(`61201621621`, `Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical`)로 통일(`LISN_MAIN`, `ISN_T8`, `CTRL_COMMON` 3종 보드 / 판넬 2 실물 4개) 및 16/16 핀 대조 표 유지.
  - **A3 (`spec` 실크 문구)**: 필수 경고 실크(`LISN` `"MAX 60 V DC / 2.5 A"`, `ISN_T8` `"PoE 금지"`, `Limiter2` `"증폭기 직결 금지"`) 존재 확인.
  - **B4/B5 (전류·전압·순간 충격 — 민서 확인 항목)**: `G2RL-1-E` 접점 정격·코일 선 `1.4 mm Cu`·USB 전류 예산, 60 V 경로 부품 정격 여유 표(`SMCJ60CA` 최대 클램프 `96.8 V` 대비), `EUT 60 V` 계단 켜짐 시 `J5` 최대 전압·전력 계산(`LibreVNA` 한계 `+10 dBm` 대비, 초과 시 `"EUT 전원 조작 시 40 dB 감쇠기 필수"` 추가).
  - **C6/C7 (민서 확정)**: 지그 5종 GND 패드 통째 연결 유지(스포크 변경 없음, 열풍기 예열 손납땜·L-패드부터), 전원 없을 때 기본 상태(`U4`) 현행 유지.

## Tasks

| ID | Task | Needs | Writes (exclusive) | Suggest | Status |
|---|---|---|---|---|---|
| G1 | Sourcing for LISN 60 V (CO-1 §1) | – | `ai/work/G1.md` | Gemini | done |
| G2 | Sourcing for preamp/comb USB and review fixes | – | `ai/work/G2.md` | Gemini | done |
| G3 | 1206 replacements for 0805 rows | – | `ai/work/G3.md` | Gemini | done |
| G4 | 5 V DPDT pair-mode relays (+ PhotoMOS alt) for unified ISN_T8 | – | `ai/work/G4.md` | Gemini | done |
| P1 | Review of STATE and this board | – | `ai/work/P1.md` | GPT 6.2 sol xhigh (CLI) | done |
| P3 | Panel re-split (Addendum 3: shrunk P2 to 304×295 mm, 9 panels/sheet; V-cut 금지·밀링+탭) | – | `ai/work/P3.md` | GPT + Gemini | done (DFM 탭 금지 변) |
| P4 | Design numbers table (approved 2026-12-11 + R3 통과·L5 120 nH·D5 항목 7·예산 전환 기준) | – | `design/design.md` | Gemini | done (R3 rev10) |
| P2 | 12/14 견적(초크 11개, 자재표 94행·564개, 판넬 1 금액 고정 문구) | R3 | `ai/work/P2.md`, `hw/panel2/out/emc_bench_panel2_quote_20261214.zip` | GPT | 12/14 발송 준비 완료 |
| D1 | Landing page + flow page shell | – | `doc/reports/emc-bench-flow/` (except `flow-data.js`) | GPT (assigned: Opus 5.5 → fallback sonnet) | done |
| D2 | Schedule page | – | `doc/reports/emc-bench-schedule/` | Opus xhigh (CLI) | done |
| D3 | BOM page (v2.2 R3 정합: 93행·557개·$815.94 + BOM-97 L5 + R3 §5 전환 기준 + 원문 RFQ) | P2-L5 | `doc/reports/emc-bench-bom/` | GPT 6.2 sol xhigh (CLI) | done (R3 rev8) |
| D4 | 3D usage guide (Full 10 products + 7 scenes + 9 KiCad GLBs refreshed · R3 상태 반영 → Gate R4) | – | `tools/export_3d.py`, `doc/reports/emc-bench-guide-3d/` | Gemini | done (GLB 5종 재갱신 완료 · R4 ready) |
| D5 핀맵 | 기판에서 자동 추출한 9보드 54커넥터 204핀 2방향 안내와 V-check 항목 7 | R3 | `doc/reports/emc-bench-pinmap/` | Gemini | 완료 (항목 7 통과 · Chrome 6폭 0오류) |
| D5 배선 | 작업대 3차원 연결도와 조립도·A4 PDF 14장 | D5 핀맵 | `tools/wiring.yaml`, `doc/reports/emc-bench-wiring/`, `ai/work/D5.md` | GPT | W3·W4 D판 반영, 84/84행 일치, 크롬 6개 폭 오류 0건. 장치 결합품·길이 실측 대기 |
| 사용 한계 지도 | 판정·참고·사용 금지 구간, A4 한계표 8장, 1월 교정과 컴퓨터 화면 표시 제안 | 명세 v1.1 | `design/design.md`, `doc/reports/emc-bench-adapter-limits/` | GPT | 문서 완료 · 실물 교정은 1월 |
| R3 | 판넬 2 D판 (`304×295 mm`, 11개 윤곽·9종, 분리 탭 39개, 실장 좌표 262자리) | H1–H3 | `hw/panel2/`, `tools/build_panel2.py`, `ai/work/R3.md` | GPT | D판 생성 완료, Claude 재검토 대기. 12/17 제작 승인본 C판 |
| H1 | LISN schematic + layout (C14 6.8 pF 5µH 8코너 통과 · 60V U4/1ms 과도 통과 · 0 ERC/DRC) | R2 | `hw/lisn/`, `sim/lisn/` | GPT + Gemini | done (R3 통과 · 거버 출력 완료) |
| H2 | Unified ISN_T8 (L5 120 nH 확정·744272222 보류 해제) + BMS_ISN + CTRL_COMMON (C16 100 nF) | G4, P4, R2 | `hw/isn/`, `hw/ctrl/` | GPT + Gemini | done (R3 통과 · 거버 출력 완료) |
| H3 | Limiter2 (NUP2114 교정), L-pads, OSL jig, IEC 100 Ω (274 Ω), CoilJig (양면 컷아웃) — 5/5 실크 0건 | P4, R1 | `hw/fixtures/` | Gemini | done (R3 통과 · 실크 0건 · 거버 출력 완료) |
| H4 | Panel 1 boards (USB control, balun/SOLT, probes, preamp, comb, cal line, rulers) | H1–H3 done | `hw/probe/`, `hw/comb/`, `fw/` | GPT | later |
| V0 | Shared ngspice-45.2 CLI runner + standalone KiCad 10.0 PCB parasitic extractor | – | `tools/run_ngspice.py`, `tools/pcb_parasitics.py`, `ai/work/V0.md` | Gemini | done |
| V1 | LISN parasitic-extracted ngspice verification (C14 6.8pF 반영 5µH 8/8 통과·60V U4/1ms 통과) | V0, H1 | `sim/lisn/`, `ai/work/V1.md` | GPT 6.2 + Gemini | done (위반 0건 · 50µH 1월 실측 선별) |
| V2 | Unified ISN_T8 parasitic-extracted ngspice verification (I4 킵아웃·L5 재시뮬: 실드 4/4·2P 110nH 4/4 통과) | V0, H2 | `sim/isn_t8/`, `ai/work/V2.md` | Opus xhigh + Gemini | done (재시뮬 완료 · U4 예외 확정) |
| V3 | 2-wire BMS_ISN parasitic-extracted ngspice verification (CM 30 MHz, Diff CAN/RS-485, min/max) | V0, H2 | `sim/bms_isn/`, `ai/work/V3.md` | Gemini | done (위반 0건) |
| V4 | Panel 2 fixtures 5종 parasitic-extracted ngspice verification (IEC100 274Ω·CoilJig 2L 컷아웃 재시뮬) | V0, H3 | `sim/fixtures/`, `ai/work/V4.md` | Gemini | done (5/5 위반 0건) |
| VC0 | Migrate `laplace.py` 3D solver + build `tools/vcheck.py` 6-rule gate & `vcheck_boards.json` | V0 | `tools/laplace_3d.py`, `tools/vcheck.py`, `tools/vcheck_boards.json`, `ai/work/VC0.md` | Gemini | done |
| VC1 | Run V-check (`--run-3d`) & signoff for `H1` (`LISN_MAIN`) | VC0, H1, V1 | `ai/work/H1_vcheck.md` | Gemini | done (Item6 PASS · 45/45 signed · 보류 0건) |
| VC2 | Run V-check & signoff for `H2` (`ISN_T8`, `BMS_ISN`, `CTRL_COMMON`) | VC0, H2, V2, V3 | `ai/work/H2_isn_t8_vcheck.md`, `ai/work/H2_bms_vcheck.md`, `ai/work/H2_ctrl_vcheck.md` | Gemini | done (3/3 Item6 PASS · 82/82 signed · 보류 0건) |
| VC3 | Run V-check (`--run-3d` CoilJig) & signoff for `H3` (Panel 2 fixtures 5종) | VC0, H3, V4 | `ai/work/H3_vcheck.md` | Gemini | done (5/5 Item6 PASS · 44/44 signed · 보류 0건) |

## Task details

**G1 · LISN 60 V sourcing.** Candidates for each item:
- TVS SMCJ58CA (or equivalent)
- 100 V reverse-polarity controller: LM5050-1 (SOT-23-6) or LTC4359 (MSOP-8)
- MOSFET ≥ 150 V DPAK as a fallback
- High-side current amp with CM ≥ 80 V: INA240 (TSSOP-8) or INA290
- NTC in 1206
- ≥ 100 V caps in the existing footprints

Also check that the G2RL-1-E can break 60 V DC / 2.5 A.

For every candidate give: MPN, package, key rating with the datasheet page, DigiKey/Mouser stock and price, link. No 0402, QFN, BGA or CSP.

**G2 · Preamp/comb USB and review fixes.** Same format as G1. Items:
- STM32F072 USB block parts for the preamp and the comb
- Boost converter for the GALI-74+ bias from USB 5 V
- 2× HF3 for the preamp bypass
- Mux for comb spacing
- MC10EPT20 level shifter (reviewer fix: it is missing in BOM v1)

**G3 · 1206 replacements.** For BOM-13, 19, 20, 57 and 66 in `ai/bom_v1.csv`, find a 1206 part with equal or better RF behaviour. If no 1206 part works, say why.

**P1 · Review.** Read `ai/STATE.md` and this file, then answer:
- Is the plan workable?
- Is sending only Panel 2 on 12/17 (Panel 1 in late Dec) right?
- How much of the schematic and layout work can AI realistically finish by 12/17, and with which tool (KiCad scripting, SKiDL, …)?
- What did the plan miss?

**P3 · Panel re-split.**
- Panel 2 is the 12/17 send and Panel 1 the late-Dec send.
- Add the coil measurement jig (spec S2) and 2 L-shaped coordinate rulers (spec P4).
- Check that each panel still fits its size.
- Output: unit list with x, y, w×h per panel.

**P4 · design.md.**
- One table covering every spec ID: spec ID → design number(s) → board → test method and pass value.
- Use STATE §4 and CO-1 (STATE §5).
- Header line: "DRAFT, not binding until owner approves".

**P2 · BOM v2.**
- Apply the G1–G3 picks, CO-1 and the P3 panels.
- Reconcile the v1 total: the leader reported $676.67, but the rows sum to $694.71.
- `P2_rfq.txt`: vendor quote request in Korean, based on the RFQ in git `f989cea` (BOM report §4), with the two-date gerber plan.

**D1–D4 · doc pages.** Follow `doc/STYLE.md`.
- D1: landing (`doc/index.html` and `reports.json`). Ask the orchestrator to write these, or write them once if it has assigned them to D1. Also builds the flow page.
  - Flow page shows: the current stage out of 6 (요구사항 확정 → BOM·견적 → 회로·배치 → 거버·발주 → 제작·수령 → 검증), next actions with owners, and a log of events.
  - Its data comes from `flow-data.js` (`window.FLOW = {...}`), which the orchestrator maintains.
- D2: schedule from STATE §8, showing who does what each day, with the panel-2-first proposal clearly marked as a proposal.
- D3: BOM page with a version history that grows over time (v1, v2, …), the current table filterable by board group, and flags for rows that must change or need checking.
- D4: expanded interactive three.js guide (vendored, no CDN) with (1) 제품별 3D 보기 (8 products, P3 board sizes, frameless PCB with bottom copper ground, 4 corner M3 holes, edge connectors on metal plate, hover side panel without floating labels, click functional block → zoom + inline SVG schematic), (2) 쓰는 법 단계 보기 (6 scenes, step 1→N camera + cable/connector highlight, Step 1 always "시험 대상을 끈 채로 바탕 노이즈 측정"), (3) top notice "형태 예시입니다. 최종 설계 아님" + KiCad 3D export swap hook (`hw/`). Initial sample first: LISN + ISN T4.

## Claude review gates (the owner calls Claude)

> **V-check 검토 규칙:** Claude는 `R2`·`R3` 관문에서 `ai/work/<ID>_vcheck.md`의 **표시(flagged) 항목만 검토**한다.

| Gate | When | What Claude checks |
|---|---|---|
| R1 | P2 and P3 done, before Monday quotes | BOM v2 and panels vs spec, CO-1 complete, budget — **PASSED (conditional) 2026-12-11** |
| R2 | H1 done (ERC=0, DRC=0, V-check pass) | LISN `ai/work/H1_vcheck.md` flagged items vs spec/EMC — **PASSED (conditional) 2026-12-11; pre-R3 EUT tap + DFM complete** |
| R3 | 12/17 시제품 발주용 C판 | Claude 판넬 검토 통과. 개별 제작 기판 검사와 V-check 통과. [제작용 최종 ZIP 기록](work/R3.md) |
| R4 | any time | `doc/` against `doc/STYLE.md` and whether the owner can follow the flow |

</details>
