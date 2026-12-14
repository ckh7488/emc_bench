# PCB Parasitics Report: `RX_M4`

- **File**: `hw\bench_r5\limiter\RX_M42\RX_M4.kicad_pcb` (`sha256: b50d60a13ac2...`)
- **Outline**: `38.00 × 38.00 mm` (`1444.0 mm²`), KiCad `10.0`
- **Stackup Model**: `h_sub = 1.5 mm`, `t_cu = 0.035 mm`, `eps_r = 4.2`, `h_plate = 10.0 mm` (ref `15.0 mm`)
- **GND Pours**: `F.Cu = 1279.3 mm²`, `B.Cu = 1391.3 mm²` (GND nets: `GND`)
- **Counts**: `8` non-GND nets, `3` nets > 10 mm, `18` footprints, `25` segments, `66` vias

## Traces > 10 mm (Series L & R)

| Net | Total Len (mm) | Mean W (mm) | Over GND | Vias | Total L (nH) | Total R_dc (Ω) | C_total (pF) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `/RF_CLAMP` | 22.56 | 0.38 | 100% | 0 | 15.24 | 0.0313 | 2.200 |
| `/IN_SMA` | 15.15 | 0.35 | 100% | 0 | 10.42 | 0.0222 | 1.845 |
| `/RF_OUT` | 12.96 | 0.30 | 100% | 0 | 9.26 | 0.0215 | 1.692 |

## All Non-GND Nets (Capacitance & Trace Summary)

| Net | Pads | Len (mm) | C_opp (pF) | C_same (pF) | C_plate10 (pF) | C_via/THT (pF) | **C_total (pF)** | C_plate15 (pF) | L_tot (nH) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `/RF_CLAMP` | 7 | 22.56 | 1.713 | 0.488 | 0.000 | 0.000 | **2.200** | 0.000 | 15.24 |
| `/IN_SMA` | 4 | 15.15 | 1.396 | 0.433 | 0.016 | 0.000 | **1.845** | 0.016 | 10.42 |
| `/RF_OUT` | 4 | 12.96 | 1.268 | 0.408 | 0.016 | 0.000 | **1.692** | 0.016 | 9.26 |
| `/PAD_IN` | 4 | 7.05 | 0.828 | 0.207 | 0.000 | 0.000 | **1.036** | 0.000 | 4.75 |
| `unconnected-(D3-NC-Pad3)` | 1 | 0.00 | 0.096 | 0.044 | 0.000 | 0.000 | **0.139** | 0.000 | 0.00 |
| `unconnected-(D3-I{slash}O-Pad6)` | 1 | 0.00 | 0.096 | 0.030 | 0.000 | 0.000 | **0.126** | 0.000 | 0.00 |
| `unconnected-(D3-NC-Pad4)` | 1 | 0.00 | 0.096 | 0.030 | 0.000 | 0.000 | **0.126** | 0.000 | 0.00 |
| `unconnected-(D3-VP-Pad5)` | 1 | 0.00 | 0.096 | 0.019 | 0.000 | 0.000 | **0.115** | 0.000 | 0.00 |
