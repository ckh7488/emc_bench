# doc/ rules: owner-facing pages in ATLAS style

Every HTML page in `doc/` must follow the owner's ATLAS design. The source of truth is `DESIGN.md` and `AGENTS.md` in the repo `ckh7488/showcase` (also live at ckh7488.github.io/showcase). Read `DESIGN.md` before making or restyling a page. This file is the short version, adapted to this repo.

## 1. Layout

```
doc/
  index.html              landing: list of pages, newest first (like the ATLAS "Collections" list)
  reports.json            one entry per page: slug, title, date, one-line summary, status
  assets/theme.v1.css     ATLAS theme, unchanged copy (do not edit)
  assets/favicon.svg      ATLAS "A" mark
  _template/              starting point: copy index.html + report.css into a new report folder
  reports/<slug>/index.html   one page = one folder; its JS, data, images, vendor libs live inside it
```

- Slugs are lowercase kebab-case and start with `emc-bench-`.
- Living pages keep a fixed slug: `emc-bench-flow`, `emc-bench-schedule`, `emc-bench-bom`, `emc-bench-guide-3d`.
- One-off reports use `emc-bench-YYYYMMDD-topic`.
- This layout mirrors ATLAS. A finished page can be copied to `showcase/reports/<slug>/` without path changes; at publish time, only the back link text changes to `← ATLAS`.

## 2. Mandatory

- Load `../../assets/theme.v1.css`, then the page's own `report.css`. Use the `--sc-*` tokens and never invent a new palette.
  - page `#f4f6f7`, surface `#fff`, ink `#172e33`, muted `#5f737b`, line `#d9e1e4`, accent `#197d71`, accent bg `#eaf4f1`, dark 3D stage `#172e33`.
- Title `<page title> | ATLAS`. Favicon `../../assets/favicon.svg`.
- Top bar: back link `← EMC 벤치` to `../../index.html`, a small tag, and a short table of contents.
- Order of the page:
  1. intro: title, date, one-sentence purpose
  2. the core interactive visual, early
  3. evidence and results
  4. details folded in `<details>`
- It must open by double-click (`file://`). No CDN and no absolute paths. Libraries such as three.js are copied into the page folder (`reports/<slug>/vendor/`).
- Write in Korean, readable by a high-school student. Pictures first, short text.
- Every item must make sense alone, with no unexplained abbreviations: write "LISN 60 V 상향", not "CO-1 §1".
- Before a picture that needs reading, put one sentence saying what to look at.
- Mark data status visibly: measured, simulated, assumed, or `[미검증]`. Never make a result look stronger than it is.
- Use color plus a name or symbol for meaning, never color alone.

## 3. Interaction (from ATLAS DESIGN.md)

- Every control must change real information. No decorative buttons, no aimless animation.
- 3D: rotate, wheel zoom, select or isolate parts, and a reset view.
  - Use realistic part shapes, not abstract blocks.
  - No floating labels covering parts; show names in a side panel on hover or click.
  - Only the 3D stage may be dark.
- Show only computed or measured points. Do not interpolate data that does not exist.
- Selection states must be visible. Pages must work by keyboard and on a phone.

## 4. Who edits what

- `doc/index.html` and `doc/reports.json`: single writer (orchestrator), or the task that owns them in `ai/TASKS.md`.
- `doc/reports/<slug>/`: only the task that owns that slug.
- `doc/assets/` and `doc/_template/`: nobody, unless the owner asks.

## 5. Check before handing over

- Open `doc/index.html` by double-click, go into the page, and come back.
- All controls work. Nothing loads from the internet.
- Each control's effect on the information is obvious.
- No unexplained abbreviations remain.
- It looks like the same family as ckh7488.github.io/showcase.
