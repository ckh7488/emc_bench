# emc_bench

In-house EMC pre-compliance bench, built entirely as PCBs. Measuring instrument: LibreVNA.

## Layout

| Path | Content | Authority |
|---|---|---|
| `spec/spec.md` | top-level requirements (Korean, owner only) | **binding** |
| `design/` | numbers table: spec ID → value → board → test (owner-approved) | **binding** |
| `ai/STATE.md` | constraints, decisions, pending change order, gaps, open questions | reference |
| `ai/bom_v1.csv` | BOM draft, pre-CO-1 | reference |
| `ai/TASKS.md` | task board for the orchestrator: tasks, exclusive write paths, review gates | reference |
| `ai/work/` | one handoff file per task (`<ID>.md`), merged into STATE by the orchestrator | reference |
| `ai/ref/` | reference materials (git-ignored, read-only, confidential) | none |
| `doc/` | owner-facing pages in ATLAS style; rules in `doc/STYLE.md` | reference |
| `temp/` | AI scratch space; git-ignored, owner deletes it at any time | none |
| `hw/{lisn,isn,probe,comb,fixtures}` | schematics and layouts | output |
| `sim/{lisn,isn_t8,bms_isn,fixtures}` | parasitic-extracted ngspice netlists (`.cir`) | output |
| `tools/` | reusable scripts (3D GLB export, ngspice runner, PCB parasitic extractor, 3D Laplace solver, V-check gate) | tool |
| `fw/` | shared USB firmware | output |
| `sw/` | LibreVNA automation (later) | output |
| `test/` | real measurement results | output |

## Rules for AI agents

1. Read `spec/spec.md`, `ai/STATE.md` and `ai/TASKS.md` first.
2. Only `spec/` and `design/` are binding. `spec/` overrides `design/`.
3. Stop and ask the owner only when the binding docs contradict each other or work cannot proceed.
4. Keep docs few. Do not add new report files: results go to your task's `ai/work/<ID>.md`, and the orchestrator merges them into `ai/STATE.md`. Raw logs and scratch work go in `temp/`.
5. Do not edit `spec/`. Follow the conflict rules at the top of `ai/TASKS.md` (exclusive write paths, single-writer files, only the orchestrator commits).
6. `doc/`: owner-facing pages. Follow `doc/STYLE.md` (ATLAS design) exactly.
7. `temp/`: put all scratch work here (logs, test scripts, downloads, half-done files). Create it if missing.
   - Nothing outside `temp/` may depend on it; the owner will delete the whole folder.
   - Never leave scratch files anywhere else.
8. `ai/ref/`: read-only confidential reference folder (git-ignored). Nobody edits it, commits it, or copies its numbers, tables, or prose into repository or `doc/` files.

## Schedule

| Date | Milestone |
|---|---|
| 2026-12-17 | core gerbers: LISN, ISN T4, protection, USB control, 2-wire ISN, cal boards |
| late 2026-12 | probes, comb, probe cal line |
| 2027-01 | delivery, photo evidence, acceptance tests |
