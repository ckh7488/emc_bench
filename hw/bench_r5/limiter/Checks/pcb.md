# PCB Parasitics Report: `RX_M4`

- **File**: `RX_M4/RX_M4.kicad_pcb` (`sha256: fa84cb35abc8...`)
- **Outline**: `38.00 × 38.00 mm` (`1444.0 mm²`), KiCad `10.0`
- **Stackup Model**: `h_sub = 1.5 mm`, `t_cu = 0.035 mm`, `eps_r = 4.2`, `h_plate = 10.0 mm` (ref `15.0 mm`)
- **GND Pours**: `F.Cu = 1290.8 mm²`, `B.Cu = 1391.3 mm²` (GND nets: `GND`)
- **Counts**: `7` non-GND nets, `3` nets > 10 mm, `15` footprints, `21` segments, `64` vias

## Traces > 10 mm (Series L & R)

| Net | Total Len (mm) | Mean W (mm) | Over GND | Vias | Total L (nH) | Total R_dc (Ω) | C_total (pF) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `/RF_CLAMP` | 26.16 | 0.37 | 100% | 0 | 17.83 | 0.0374 | 2.424 |
| `/IN_SMA` | 15.15 | 0.35 | 100% | 0 | 10.42 | 0.0222 | 1.845 |
| `/RF_OUT` | 15.15 | 0.35 | 100% | 0 | 10.42 | 0.0222 | 1.846 |

## All Non-GND Nets (Capacitance & Trace Summary)

| Net | Pads | Len (mm) | C_opp (pF) | C_same (pF) | C_plate10 (pF) | C_via/THT (pF) | **C_total (pF)** | C_plate15 (pF) | L_tot (nH) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `/RF_CLAMP` | 7 | 26.16 | 1.872 | 0.552 | 0.000 | 0.000 | **2.424** | 0.000 | 17.83 |
| `/RF_OUT` | 4 | 15.15 | 1.396 | 0.434 | 0.016 | 0.000 | **1.846** | 0.016 | 10.42 |
| `/IN_SMA` | 4 | 15.15 | 1.396 | 0.433 | 0.016 | 0.000 | **1.845** | 0.016 | 10.42 |
| `unconnected-(D3-NC-Pad3)` | 1 | 0.00 | 0.096 | 0.044 | 0.000 | 0.000 | **0.139** | 0.000 | 0.00 |
| `unconnected-(D3-I{slash}O-Pad6)` | 1 | 0.00 | 0.096 | 0.030 | 0.000 | 0.000 | **0.126** | 0.000 | 0.00 |
| `unconnected-(D3-NC-Pad4)` | 1 | 0.00 | 0.096 | 0.030 | 0.000 | 0.000 | **0.126** | 0.000 | 0.00 |
| `unconnected-(D3-VP-Pad5)` | 1 | 0.00 | 0.096 | 0.019 | 0.000 | 0.000 | **0.115** | 0.000 | 0.00 |
