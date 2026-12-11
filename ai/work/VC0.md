STATUS: done

# VC0: Standalone 3D Electrostatic Solver (`laplace_3d.py`) & Automated 6-Item PCB V-Check (`vcheck.py`)

- **산출물 (Exclusive write paths):**
  - [tools/laplace_3d.py](file:///d:/emc_bench/tools/laplace_3d.py) — 독립 실행 3D 유한체적(FV) 정전용량 솔버 (`∇·(ε ∇V) = 0`, `C_eff = 2W / V²`)
  - [tools/vcheck.py](file:///d:/emc_bench/tools/vcheck.py) — 6대 자동 검증 + 제작 DFM 하드 게이트 + `--check-signoff` 커밋 게이트 CLI
  - [tools/vcheck_boards.json](file:///d:/emc_bench/tools/vcheck_boards.json) — 판넬 2 전 9종 보드 검증 프로파일 (`spec/spec.md`, `design/design.md`, `ai/work/P3.md`, `V1`–`V4` 기준)
  - 스크래치 검증 산출물: `temp/VC0/` (`laplace_bench.json`, `lisn_{pos,neg}_3d.json`, `test_lisn_vcheck.{md,json}`, `test_ctrl_vcheck.{md,json}`, `test_all9_vcheck.{md,json}`, `test_coiljig_3d_vcheck.{md,json}`)
- **독립성 확인:** `tools/laplace_3d.py` 및 `tools/vcheck.py` 내 `temp/` import **0건** (Python 3.12.6 stdlib + `numpy 2.4.4` + `shapely 2.1.2` + `tools.pcb_parasitics`만 사용; `scipy`/`pyamg` 미설치 환경에서 순수 NumPy 3D 기하 다중격자 MG-PCG 백엔드로 동작).

---

## 1. `tools/laplace_3d.py` 구현 및 검증 벤치마크

### 1.1 물리 모델 및 수치 솔버
- **기하·물리 계승 (`temp/claude_emc/laplace.py` → `tools/pcb_parasitics.py` 직독):**
  - 하부 벤치 금속 기준판 `z = -plate_mm` (기본 `-10.0 mm`) Dirichlet `V = 0`; 나머지 외곽 5면 Neumann.
  - FR-4 유전체 `z ∈ [0, h_sub]` (`h_sub = 1.5 mm`, `eps_r = 4.2` 기본, `--eps-r` 지정 가능): `z = 0.0` (`B.Cu`)과 `z = 1.5 mm` (`F.Cu`)에 정확한 격자 평면을 배치하고, 사분-복셀 적분으로 경계면 연속 FV 면 컨덕턴스 `(gx, gy, gz)`를 조립.
  - `.kicad_pcb`의 실저장 `B.Cu` / `F.Cu` GND 채움 폴리곤 (`V = 0`, Shapely 2.x `contains_xy` 호환).
  - 대상 네트 패드(`F.Cu`/`B.Cu`/THT 배럴, 0.5 mm 안티패드 이격 반영) 및 배선 세그먼트 (`V = 1.0`).
  - 선택적 3D 원통형 공심 코일 셸 (`--coils-json` 또는 Python API): 축 방향 선형 전위 `v0 → v1` 및 패드→코일 하단 수직 리드 포스트 반영.
- **솔버 백엔드:**
  - `scipy.sparse` + `pyamg` 설치 시 CSR + PyAMG CG 고속 경로 자동 선택.
  - 기본 내장 순수 NumPy 백엔드: 대칭 Red-Black Gauss-Seidel 스무더 + 정확한 삼선형 보간/전치 제한(`R = P^T`)으로 엄밀히 SPD인 V-cycle 전처리 공액구배법(**MG-PCG**, `float64`).

### 1.2 해석적 벤치마크 (`python -B tools/laplace_3d.py --self-test`, EXIT 0)

| 벤치마크 | 이론값 `C_ana` (pF) | 해석값 `C_num` (pF) | 상대 오차 (%) | 기준 (`< 5%`) | 미지수 | 반복 | 상대 잔차 | 실행시간 (s) |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| 평행판 커패시터 (`20×20 mm`, `d=1.5 mm`, `ε_r=4.2`) | `9.9167` | `9.9167` | **`0.00%`** | **PASS** | 2,023 | 5 | `4.26e-08` | `0.02` |
| 무한 접지면 위 원판 (`R=10 mm`, `d=5 mm`, Love 정확해) | `1.2897` | `1.2595` | **`2.35%`** | **PASS** | 1,330,023 | 6 | `5.24e-07` | `2.80` |
| 동축 원통 커패시터 (`r_in=5`, `r_out=20`, `L=20 mm`) | `0.8026` | `0.7821` | **`2.56%`** | **PASS** | 42,264 | 9 | `8.77e-07` | `0.28` |

### 1.3 실물 보드 3D 해석 검증 (`grid_mm = 1.0 mm`, `plate_mm = 10.0 mm`, `eps_r = 4.2`)

| 보드 | 대상 네트 | 3D 코일 사양 | `C_eff` (pF) | 기준 | 미지수 | 반복 | 상대 잔차 | 실행시간 (s) |
|---|---|---|---:|---|---:|---:|---:|---:|
| `lisn_main` | `/POS_2U5` | `L7`, `L8` (`r=10.7`, `w=1.4`, `axis_z=13.0 mm`) | **`1.673`** | `< 1.7 pF`, `< 15 s` (**PASS**) | 857,502 | 13 | `2.40e-07` | `3.82` |
| `lisn_main` | `/NEG_2U5` | `L9`, `L10` (`r=10.7`, `w=1.4`, `axis_z=13.0 mm`) | **`1.540`** | `< 1.7 pF`, `< 15 s` (**PASS**) | 857,499 | 13 | `3.73e-07` | `3.89` |
| `coil_jig` | `/DUT_P1` | `J3.2→J3.1` Ø20 mm 공심 코일 (`axis_z=13.0 mm`) | **`5.210`** | 참고 (`V4` `F.Cu` GND 결합 확인) | 617,499 | 10 | `3.46e-07` | `2.04` |
| `coil_jig` | `/DUT_P2` | `J3.1→J3.2` Ø20 mm 공심 코일 (`axis_z=13.0 mm`) | **`5.210`** | 대칭 `ΔC = 0.000 pF` | 617,499 | 10 | `3.45e-07` | `2.07` |

- `lisn_main` `/POS_2U5 = 1.673 pF`, `/NEG_2U5 = 1.540 pF`는 Claude R2 3D 기준(`< 1.7 pF`)과 일치하며 각 **< 4초** 내에 수렴 완료.
- `coil_jig` `/DUT_P1, /DUT_P2 = 5.210 pF`를 `2.5 µH` DUT 코일과 조합한 공진 범위(`40.09–49.00 MHz`)는 `V4`의 1포트 `SRF_raw = 39.1–40.5 MHz` 발견과 정합.

---

## 2. `tools/vcheck.py` CLI 및 6대 자동 검증 규칙

### 2.1 CLI 인터페이스
- **단일 보드 검증:**
  `python -B tools/vcheck.py <board.kicad_pcb> --board <board_id> --out <ai/work/<ID>_vcheck.md> [--out-json <out.json>] [--run-3d] [--signoff-json <notes.json>] [--append]`
- **다중 보드 일괄 검증 (예: `H3` 지그 5종 통합 보고서):**
  `python -B tools/vcheck.py --boards limiter2,iec100_term,lpad_150_50,osl_starjig,coil_jig --out <ai/work/H3_vcheck.md> [--out-json <out.json>] [--run-3d]`
- **커밋 게이트 검증 (`EXIT 0` / `EXIT 1`):**
  `python -B tools/vcheck.py --check-signoff <ai/work/<ID>_vcheck.md>`
  - 보고서 내 모든 보드 섹션의 **항목 6 = PASS**이고, 항목 1–5의 모든 표시(`계산 대상`/`표시`/`FLAG`/`FAIL`) 행에 공백·`-`·`TODO`·`TBD`·`미기재`가 아닌 1줄 판정 근거가 기재된 경우에만 `EXIT 0` 반환.

### 2.2 6대 자동 검사 기준
1. **항목 1 (주요 마디 숨은 L·C):** `f_max`에서 `ω·L_max / Z_local > 10%` 또는 `ω·C_max·Z_local > 10%`이면 `계산 대상` 표시 (`--run-3d` 시 3D `C_eff` 우선 적용).
2. **항목 2 (대역 내 숨은 L·C 공진):** 각 주요 마디 self-LC 및 `vcheck_boards.json`의 부품 L×마디 C 쌍에 대해 최악 `[min, max]` 공진 범위 `[f_res_min, f_res_max]`가 `[f_min, f_max]`와 겹치면 `표시`.
3. **항목 3 (RF·측정 선 아래 GND 끊김):** 반대층 GND 피복률 `< 99%`이면서 비차폐 배선 길이 `> 0.5 mm`이면 `표시`.
4. **항목 4 (외부 유입선):**
   - **(4a)** 커넥터 유입 핀 네트에 커패시터(`C*`)가 없거나 패드 끝-끝 최단 거리 `> 5.0 mm`이면 `표시` (중심 거리 병기).
   - **(4b)** 외부 유입선(aggressor) vs RF·측정선(victim) 동층 병행(`간격 ≤ 1.0 mm`, `cos ≥ 0.97`, 누적 겹침 `≥ 5.0 mm`) 또는 `F.Cu`/`B.Cu` 면대면 중첩(`≥ 1.0 mm²`)이면 `표시`.
5. **항목 5 (짝 선 대칭):** `|ΔL| > 2.0 mm` 또는 `|ΔC| > 0.5 pF`이면 `표시` (총길이 또는 명시적 핀-핀 분기 모두 지원).
6. **항목 6 (제작 DFM 하드 게이트 — `FAIL` 시 커밋 금지):**
   - **(6a)** 최소 선폭 `< 0.15 mm` → `FAIL`
   - **(6b)** 동층 이종네트 구리 간격 `< 0.15 mm` (`tol 1e-3 mm`) → `FAIL`
   - **(6c)** 비존 구리(패드·트랙·비아)–실제 `Edge.Cuts` 외곽 이격 `< 0.25 mm` (`tol 1e-3 mm`) → `FAIL`
   - **(6d)** 판넬 분리 방식 vs `< 0.5 mm` 감지 엣지 커넥터 간섭 (`v-cut` 금지, SMA 변 전면 탭 금지, `OSL_StarJig` 조건부 비SMA 탭 구간과 SMA 구리 간격 `≥ 2.0 mm` 검증) → `FAIL`

---

## 3. 판넬 2 전 9종 보드 스모크 테스트 결과

### 3.1 전 9종 항목 6(DFM) 전수 검사 및 항목 1–5 표시 건수 요약 (`ALL9_EXIT=0`, 오탐 0건)

| 보드 ID | 최소 선폭 (6a) | 최소 이종간격 (6b) | 비존-외곽 (6c) | 감지 엣지커넥터 (6d) | 항목 6 | 항목 1–5 표시 (1 / 2 / 3 / 4a / 4b / 5) |
|---|---:|---:|---:|---|---|---|
| `lisn_main` *(3D)* | `0.250 mm` | `0.240 mm` | `0.250 mm` | `bottom:[J5]` | **PASS** | **46** (`18 / 6 / 12 / 6 / 2 / 2`) |
| `isn_t8` | `0.270 mm` | `0.230 mm` | `0.250 mm` | `right:[J10]` | **PASS** | **45** (`11 / 3 / 27 / 1 / 1 / 2`) |
| `bms_isn` | `0.400 mm` | `0.300 mm` | `0.250 mm` | `bottom:[J3]` | **PASS** | **15** (`6 / 4 / 5 / 0 / 0 / 0`) |
| `ctrl_common` | `0.180 mm` | `0.200 mm` | `1.050 mm` | 없음 (USB-C `1.70 mm`) | **PASS** | **23** (`10 / 3 / 7 / 3 / 0 / 0`) |
| `limiter2` | `0.600 mm` | `0.200 mm` | `0.250 mm` | `top:[J1], bottom:[J2]` | **PASS** | **8** (`5 / 3 / 0 / 0 / 0 / 0`) |
| `iec100_term` | `0.500 mm` | `0.250 mm` | `0.250 mm` | `left:[J1,3,5,7], right:[J2,4,6,8]` | **PASS** | **10** (`8 / 1 / 1 / 0 / 0 / 0`) |
| `lpad_150_50` | `1.000 mm` | `0.300 mm` | `0.250 mm` | `left:[J1,3], right:[J2,4]` | **PASS** | **4** (`4 / 0 / 0 / 0 / 0 / 0`) |
| `osl_starjig` | `0.500 mm` | `0.250 mm` | `0.250 mm` | `4변 6SMA (상·하 비SMA 탭 통과)` | **PASS** | **12** (`8 / 0 / 4 / 0 / 0 / 0`) |
| `coil_jig` *(3D)* | `1.200 mm` | `0.250 mm` | `0.250 mm` | `left:[J1], right:[J2]` | **PASS** | **10** (`4 / 2 / 4 / 0 / 0 / 0`) |

- **판넬 2 전 9종 모두 항목 6 = PASS (실패 0건, 오탐 0건).**

### 3.2 `--check-signoff` 커밋 게이트 동작 검증

| 테스트 케이스 | 대상 파일 | 기대 종료코드 | 실제 종료코드 | 확인 결과 |
|---|---|---:|---:|---|
| 미기재(`TODO` 46건 잔존) | `temp/VC0/test_lisn_vcheck.md` | `1` | **`1`** | `flagged(1-5)=46, signed=0` → 커밋 차단 PASS |
| 전 46건 1줄 근거 기재 + 항목 6 PASS | `temp/VC0/test_lisn_signed.md` | `0` | **`0`** | `flagged(1-5)=46, signed=46, item6=PASS` → 통과 PASS |
| 전 46건 기재했으나 항목 6 = FAIL | `temp/VC0/test_lisn_hardfail.md` | `1` | **`1`** | `item6=FAIL` 하드 게이트 차단 PASS |
| `--signoff-json` 자동 주입 (`lpad_150_50`) | `temp/VC0/test_lpad_signed.md` | `0` | **`0`** | `flagged(1-5)=4, signed=4, item6=PASS` → 통과 PASS |
| `tools/` 내 `temp/` import 전수 검사 | `tools/laplace_3d.py`, `tools/vcheck.py` | `0`건 | **`0`건** | 완전 독립 실행 확인 PASS |
