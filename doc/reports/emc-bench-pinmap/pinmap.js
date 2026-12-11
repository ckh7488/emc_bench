(function () {
  "use strict";

  const DATA = window.PINMAP_DATA;
  if (!DATA) {
    const meta = document.getElementById("page-meta");
    if (meta) meta.textContent = "pinmap-data.js 데이터를 찾을 수 없습니다.";
    return;
  }

  const ESC_MAP = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  function esc(str) {
    return String(str == null ? "" : str).replace(/[&<>"']/g, (ch) => ESC_MAP[ch]);
  }

  // ATLAS-palette-aligned colors for SVG fill/stroke (uses CSS variables from theme.v1.css)
  const SIG_STYLE = {
    power:  { fill: "var(--sc-surface)",     stroke: "var(--sc-focus)",  text: "var(--sc-focus)",  sym: "⚡", label: "전원" },
    gnd:    { fill: "var(--sc-page)",        stroke: "var(--sc-ink)",    text: "var(--sc-ink)",    sym: "⏚", label: "접지" },
    relay:  { fill: "var(--sc-accent-soft)", stroke: "var(--sc-accent)", text: "var(--sc-accent)", sym: "⇄", label: "릴레이" },
    adc:    { fill: "var(--sc-surface)",     stroke: "var(--sc-rx)",     text: "var(--sc-ink)",    sym: "∿", label: "센서" },
    rf:     { fill: "var(--sc-page)",        stroke: "var(--sc-phy)",    text: "var(--sc-phy)",    sym: "◈", label: "고주파" },
    eth:    { fill: "var(--sc-accent-soft)", stroke: "var(--sc-tx)",     text: "var(--sc-ink)",    sym: "═", label: "이더넷" },
    bus:    { fill: "var(--sc-accent-soft)", stroke: "var(--sc-tx)",     text: "var(--sc-ink)",    sym: "═", label: "2선통신" },
    usb:    { fill: "var(--sc-accent-soft)", stroke: "var(--sc-tx)",     text: "var(--sc-ink)",    sym: "⇅", label: "USB" },
    shield: { fill: "var(--sc-page)",        stroke: "var(--sc-ground)", text: "var(--sc-ink)",    sym: "⛨", label: "실드" },
    debug:  { fill: "var(--sc-page)",        stroke: "var(--sc-muted)",  text: "var(--sc-ink)",    sym: "⌘", label: "디버그" },
    nc:     { fill: "var(--sc-page)",        stroke: "var(--sc-line)",   text: "var(--sc-muted)",  sym: "○", label: "미연결" },
  };

  function sigStyle(cls) {
    return SIG_STYLE[cls] || SIG_STYLE.rf;
  }

  function sigPillHtml(cls, labelKo, sym) {
    const st = sigStyle(cls);
    const s = sym || st.sym;
    const lbl = labelKo || st.label;
    return `<span class="sig-pill sig-${esc(cls)}">${esc(s)} ${esc(lbl)}</span>`;
  }

  function shortNet(net) {
    if (!net || net === "NC") return "NC";
    return String(net).replace(/^\//, "");
  }

  // Application state
  const state = {
    jctrlMode: "lisn", // "lisn" | "isn"
    jctrlPin: "1",
    boardId: "all",
    category: "all",
    query: "",
  };

  // ---------------------------------------------------------------------------
  // 1. Header & Summary KPIs
  // ---------------------------------------------------------------------------
  function renderSummary() {
    const s = DATA.summary;
    const ok = DATA.overall === "PASS";
    const tag = document.getElementById("top-tag");
    if (tag) {
      tag.textContent = ok
        ? "EMC 벤치 · 항목 7 검증 통과 (PASS)"
        : "EMC 벤치 · 항목 7 불일치 감지 (FAIL)";
      tag.classList.toggle("tag-fail", !ok);
    }

    const meta = document.getElementById("page-meta");
    if (meta) {
      meta.textContent =
        `자동 추출 시각: ${DATA.generated_at} · 기준: Panel 2 전체 ${s.boards_checked}종 기판 (.kicad_pcb + .net.xml) · 검증 도구: tools/gen_pinmap.py --check-item7`;
    }

    const kpi = document.getElementById("kpi-grid");
    if (kpi) {
      const cards = [
        {
          label: "V-check 항목 7 종합 판정",
          val: ok ? "✔ PASS" : "✕ FAIL",
          sub: ok
            ? `오류 0건 · 외부 단자 ${s.sanity_passed}/${s.sanity_total} 통과`
            : `불일치 ${s.failure_count}건 — 수정 전 커밋 금지`,
          fail: !ok,
        },
        {
          label: "추출 기판 · 커넥터 수",
          val: `${s.boards_checked}종 · ${s.connectors_total}개`,
          sub: `전체 외부·보드 간 단자 총 ${s.pins_total}핀 추출 완료`,
          fail: false,
        },
        {
          label: "보드 간 16핀 리본 대조 (J_CTRL)",
          val: `${s.jctrl_matched_pins}/${s.jctrl_total_pins} 일치`,
          sub: `${s.jctrl_status} · 61201621621 홀수 핀(-x) 키 홈 통일`,
          fail: s.jctrl_status !== "PASS",
        },
        {
          label: "회로도–기판 핀 일치 대조",
          val: `불일치 ${s.parity_mismatches}건`,
          sub: `회로도 대조 ${s.parity_boards_verified}종 · 기판 단독 ${s.parity_boards_pcb_only}종`,
          fail: s.parity_mismatches > 0,
        },
      ];
      kpi.innerHTML = cards
        .map(
          (c) => `
        <div class="kpi-card${c.fail ? " kpi-fail" : ""}">
          <span class="kpi-label">${esc(c.label)}</span>
          <span class="kpi-val">${esc(c.val)}</span>
          <span class="kpi-sub">${esc(c.sub)}</span>
        </div>`
        )
        .join("");
    }

    const pstrip = document.getElementById("parity-strip");
    if (pstrip) {
      const badges = DATA.boards
        .map((b) => {
          const par = b.parity;
          if (par.status !== "PASS") {
            return `<span class="badge st-fail">✕ ${esc(b.short_name)} 불일치 ${par.mismatches.length}건</span>`;
          }
          if (par.net_xml_exists) {
            return `<span class="badge st-pass">✔ ${esc(b.short_name)} 회로도·기판 일치 (${b.connector_count}개)</span>`;
          }
          return `<span class="badge st-pcb">◆ ${esc(b.short_name)} 기판 단독 (${b.connector_count}개)</span>`;
        })
        .join("");
      pstrip.innerHTML = `<strong>기판별 대조 상태:</strong> ${badges}`;
    }
  }

  // ---------------------------------------------------------------------------
  // 2. J_CTRL 16-pin IDC Ribbon Section (Dual SVGs + Interactive Table)
  // ---------------------------------------------------------------------------
  function buildIdcSvg(pins, viewMode, targetMode, selectedPin, interactive) {
    // viewMode: "board" (key notch LEFT, odd pins LEFT 1,3..15)
    //           "cable" (mirrored! key bump RIGHT, odd pins RIGHT 1,3..15, RED stripe on Pin 1)
    const W = 440;
    const H = 310;
    const boxX = 166;
    const boxW = 108;
    const boxY = 30;
    const boxH = 248;
    const startY = 58;
    const pitchY = 27.5;
    const leftColX = boxX + 34;
    const rightColX = boxX + boxW - 34;
    const isCable = viewMode === "cable";

    const byPin = {};
    pins.forEach((p) => {
      byPin[String(p.pin)] = p;
    });

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${
      isCable ? "16핀 리본 암커넥터 꽂는 면 정면도" : "16핀 리본 박스 헤더 보드 위 정면도"
    }">`;

    // Background guide header
    svg += `<text x="${W / 2}" y="18" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--sc-muted)">${
      isCable
        ? "리본 암커넥터 꽂는 면 (좌우 반전 · 키 돌기 오른쪽)"
        : "보드 실물 정면 (61201621621 · 키 홈 왼쪽)"
    }</text>`;

    // Red stripe ribbon visual on cable view (runs behind top-right odd-pin edge!)
    if (isCable) {
      svg += `<rect x="${boxX + boxW - 14}" y="26" width="14" height="${boxH + 14}" rx="2" fill="var(--sc-focus)" opacity="0.16"/>`;
      svg += `<line x1="${boxX + boxW - 3}" y1="28" x2="${boxX + boxW - 3}" y2="${boxY + boxH + 10}" stroke="var(--sc-focus)" stroke-width="3.5"/>`;
      svg += `<text x="${boxX + boxW + 12}" y="42" font-size="10.5" font-weight="800" fill="var(--sc-focus)">◀ 빨간 1번 선</text>`;
    }

    // Outer shroud housing
    svg += `<rect x="${boxX}" y="${boxY}" width="${boxW}" height="${boxH}" rx="6" fill="${
      isCable ? "var(--sc-page)" : "var(--sc-surface)"
    }" stroke="var(--sc-ink)" stroke-width="2.5"/>`;
    svg += `<rect x="${boxX + 9}" y="${boxY + 9}" width="${boxW - 18}" height="${boxH - 18}" rx="3" fill="var(--sc-surface)" stroke="var(--sc-line)" stroke-width="1.5"/>`;

    // Key notch (board: cutout on LEFT wall) vs Key bump (cable: protrusion on RIGHT wall)
    const notchY = boxY + boxH / 2 - 22;
    const notchH = 44;
    if (!isCable) {
      // Cutout gap on left wall
      svg += `<rect x="${boxX - 2}" y="${notchY}" width="13" height="${notchH}" fill="var(--sc-surface)"/>`;
      svg += `<path d="M${boxX} ${notchY} H${boxX + 9} V${notchY + notchH} H${boxX}" fill="none" stroke="var(--sc-ink)" stroke-width="2.5"/>`;
      svg += `<text x="${boxX - 6}" y="${notchY + notchH / 2 + 4}" text-anchor="end" font-size="10.5" font-weight="800" fill="var(--sc-focus)">키 홈 ◀</text>`;
      // Pin 1 silk triangle on left of pin 1
      svg += `<polygon points="${boxX - 16},${startY - 6} ${boxX - 16},${startY + 6} ${boxX - 5},${startY}" fill="var(--sc-focus)"/>`;
      svg += `<text x="${boxX - 20}" y="${startY - 10}" text-anchor="end" font-size="10.5" font-weight="800" fill="var(--sc-focus)">1번 시작</text>`;
    } else {
      // Key bump protruding on RIGHT wall
      svg += `<rect x="${boxX + boxW - 2}" y="${notchY}" width="11" height="${notchH}" rx="2" fill="var(--sc-focus)" stroke="var(--sc-ink)" stroke-width="2"/>`;
      svg += `<text x="${boxX + boxW + 14}" y="${notchY + notchH / 2 + 4}" text-anchor="start" font-size="10.5" font-weight="800" fill="var(--sc-focus)">▶ 키 돌기</text>`;
      // Pin 1 triangle on right of pin 1
      svg += `<polygon points="${boxX + boxW + 16},${startY - 6} ${boxX + boxW + 16},${startY + 6} ${boxX + boxW + 5},${startY}" fill="var(--sc-focus)"/>`;
    }

    // Draw all 16 pins
    for (let row = 0; row < 8; row++) {
      const cy = startY + row * pitchY;
      const oddPin = String(row * 2 + 1);
      const evenPin = String(row * 2 + 2);
      const pairs = isCable
        ? [
            { pin: evenPin, cx: leftColX, side: "left" },
            { pin: oddPin, cx: rightColX, side: "right" },
          ]
        : [
            { pin: oddPin, cx: leftColX, side: "left" },
            { pin: evenPin, cx: rightColX, side: "right" },
          ];

      pairs.forEach(({ pin, cx, side }) => {
        const info = byPin[pin] || { net_norm: "NC", signal_class: "nc", ctrl_net: "NC", lisn_net: "NC", isn_net: "NC" };
        // Determine effective signal & active state for J_CTRL target mode
        let dispNet = info.net_norm;
        let isUnused = false;
        let sigCls = info.signal_class || "rf";
        if (targetMode === "lisn" && info.lisn_net !== undefined) {
          dispNet = info.lisn_net;
        } else if (targetMode === "isn" && info.isn_net !== undefined) {
          dispNet = info.isn_net;
          if (dispNet === "NC") {
            isUnused = true;
            sigCls = "nc";
          }
        }
        const st = sigStyle(sigCls);
        const isSel = selectedPin && String(selectedPin) === pin;
        const isPin1 = pin === "1";

        const gAttr = interactive
          ? ` class="svg-pin-btn" data-jctrl-pin="${pin}" tabindex="0" role="button" aria-label="핀 ${pin} ${esc(dispNet)}"`
          : "";
        svg += `<g${gAttr}>`;

        // Selection ring
        if (isSel) {
          svg += `<circle cx="${cx}" cy="${cy}" r="13.5" fill="var(--sc-accent-soft)" stroke="var(--sc-focus)" stroke-width="2.2"/>`;
        }

        // Pad shape: Pin 1 is square (board) or square-bordered socket (cable)
        if (isPin1) {
          svg += `<rect x="${cx - 9.5}" y="${cy - 9.5}" width="19" height="19" rx="2" fill="${st.fill}" stroke="${st.stroke}" stroke-width="2.4"/>`;
        } else {
          svg += `<circle cx="${cx}" cy="${cy}" r="9.5" fill="${st.fill}" stroke="${st.stroke}" stroke-width="${
            isUnused ? "1.4" : "2"
          }"${isUnused ? ' stroke-dasharray="3 2"' : ""}/>`;
        }

        // Pin number inside circle/square
        svg += `<text x="${cx}" y="${cy + 3.8}" text-anchor="middle" font-size="10.5" font-weight="800" fill="${st.text}">${pin}</text>`;

        // Leader line & external label
        const labelX = side === "left" ? boxX - 18 : boxX + boxW + 18;
        const anchor = side === "left" ? "end" : "start";
        const lineStartX = side === "left" ? cx - 10 : cx + 10;
        const lineEndX = side === "left" ? boxX - 13 : boxX + boxW + 13;
        // Avoid overlapping key notch / key bump label in middle row (row 3 or 4)
        const skipMidLabel =
          (!isCable && side === "left" && (row === 3 || row === 4)) ||
          (isCable && side === "right" && (row === 3 || row === 4));
        const tx = skipMidLabel ? (side === "left" ? boxX - 58 : boxX + boxW + 62) : labelX;

        svg += `<line x1="${lineStartX}" y1="${cy}" x2="${lineEndX}" y2="${cy}" stroke="${
          isSel ? "var(--sc-focus)" : "var(--sc-line)"
        }" stroke-width="${isSel ? "1.8" : "1"}"/>`;
        svg += `<text x="${tx}" y="${cy + 3.5}" text-anchor="${anchor}" font-size="11" font-weight="${
          isSel ? "800" : isUnused ? "400" : "700"
        }" fill="${isSel ? "var(--sc-focus)" : st.text}">${esc(st.sym)} ${esc(shortNet(dispNet))}</text>`;
        svg += `</g>`;
      });
    }

    // Bottom footer cue
    svg += `<text x="${W / 2}" y="${H - 8}" text-anchor="middle" font-size="11" fill="var(--sc-muted)">${
      isCable
        ? "오른쪽 열: 홀수(1·3·5·7·9·11·13·15) · 왼쪽 열: 짝수(2·4·6·8·10·12·14·16)"
        : "왼쪽 열: 홀수(1·3·5·7·9·11·13·15) · 오른쪽 열: 짝수(2·4·6·8·10·12·14·16)"
    }</text>`;
    svg += `</svg>`;
    return svg;
  }

  function renderJctrl() {
    const jc = DATA.j_ctrl;
    if (!jc) return;

    // Mode toggle buttons
    const mwrap = document.getElementById("jctrl-mode-btns");
    if (mwrap) {
      const modes = [
        { id: "lisn", label: "제어 보드 1 ↔ 전원선 측정기(LISN) · 16핀 전체 사용" },
        { id: "isn", label: "제어 보드 2 ↔ 이더넷 측정기(ISN_T8) · 7핀 사용 / 9핀 미연결" },
      ];
      mwrap.innerHTML = modes
        .map(
          (m) =>
            `<button type="button" data-jmode="${m.id}" aria-pressed="${state.jctrlMode === m.id}">${esc(m.label)}</button>`
        )
        .join("");
      mwrap.querySelectorAll("button").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.jctrlMode = btn.dataset.jmode;
          renderJctrl();
        });
      });
    }

    // Render both SVGs
    const boardSvgEl = document.getElementById("jctrl-svg-board");
    const cableSvgEl = document.getElementById("jctrl-svg-cable");
    if (boardSvgEl) {
      boardSvgEl.innerHTML = buildIdcSvg(jc.pins, "board", state.jctrlMode, state.jctrlPin, true);
    }
    if (cableSvgEl) {
      cableSvgEl.innerHTML = buildIdcSvg(jc.pins, "cable", state.jctrlMode, state.jctrlPin, true);
    }

    // Wire interactive SVG pin clicks & keyboard selection
    document.querySelectorAll("#jctrl-svgs [data-jctrl-pin]").forEach((el) => {
      const selectPin = () => {
        state.jctrlPin = el.dataset.jctrlPin;
        renderJctrl();
      };
      el.addEventListener("click", selectPin);
      el.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          selectPin();
        }
      });
    });

    // Pin callout panel
    const callout = document.getElementById("jctrl-pin-callout");
    const pinfo = jc.pins.find((p) => String(p.pin) === String(state.jctrlPin)) || jc.pins[0];
    if (callout && pinfo) {
      const sideText = Number(pinfo.pin) % 2 === 1 ? "홀수 열 (보드 왼쪽 / 케이블 오른쪽 · 키 홈 쪽)" : "짝수 열 (보드 오른쪽 / 케이블 왼쪽)";
      const targetNet = state.jctrlMode === "lisn" ? pinfo.lisn_net : pinfo.isn_net;
      const targetName = state.jctrlMode === "lisn" ? "전원선 측정기(J_CTRL1)" : "이더넷 측정기(J9)";
      callout.innerHTML = `
        <strong>선택한 핀: ${esc(pinfo.pin)}번 (${esc(pinfo.label_ko)})</strong>
        ${sigPillHtml(pinfo.signal_class, pinfo.signal_label_ko, pinfo.signal_symbol)}
        <span>위치: ${esc(sideText)}</span>
        <span>신호 연결: 제어 보드(J2) <code>${esc(pinfo.ctrl_net)}</code> → ${esc(targetName)} <code>${esc(targetNet)}</code></span>
        <span>${esc(pinfo.desc_ko)}</span>
      `;
    }

    // 3-board mounting summary strip
    const bstrip = document.getElementById("jctrl-board-strip");
    if (bstrip && jc.connectors) {
      const items = [
        { bid: "ctrl_common", name: "공통 USB 제어 보드 (CTRL_1 / CTRL_2)" },
        { bid: "lisn_main", name: "전원선 잡음 측정기 (LISN_MAIN)" },
        { bid: "isn_t8", name: "통합 이더넷 잡음 측정기 (ISN_T8)" },
      ];
      bstrip.innerHTML = items
        .map(({ bid, name }) => {
          const c = jc.connectors[bid];
          if (!c) return "";
          const rotNote =
            c.at.rot === 0
              ? "회전 0° (정방향 세로 배치)"
              : `회전 ${c.at.rot}° (1번 삼각 표시·키 홈 확인 필수)`;
          return `
            <div class="jctrl-bcard">
              <strong>${esc(name)} · <code>${esc(c.ref)}</code></strong>
              <div class="bmeta">부품: <code>${esc(c.mpn)}</code> · ${esc(c.board_pos_ko)} (${c.at.x}, ${c.at.y} mm)</div>
              <div class="bmeta">${esc(rotNote)} · 키 홈: 홀수 핀(-x) 일치 ${c.notch_ok ? "✔" : "✕"}</div>
            </div>
          `;
        })
        .join("");
    }

    // 16-pin table
    const tbody = document.getElementById("jctrl-tbody");
    if (tbody) {
      tbody.innerHTML = jc.pins
        .map((p) => {
          const isSel = String(p.pin) === String(state.jctrlPin);
          const isNcInMode = state.jctrlMode === "isn" && p.isn_net === "NC";
          const padIcon = p.pin === "1" ? '<span class="pad-sq" title="1번 사각 패드"></span>' : '<span class="pad-rd" title="원형 패드"></span>';
          const statusBadge =
            p.status === "PASS"
              ? '<span class="badge st-pass">✔ 일치</span>'
              : '<span class="badge st-fail">✕ 불일치</span>';
          return `
            <tr class="row-click${isSel ? " row-sel" : ""}${isNcInMode ? " row-nc" : ""}" data-row-pin="${esc(p.pin)}" tabindex="0">
              <td class="pin-num">${padIcon}${esc(p.pin)}번</td>
              <td>${sigPillHtml(p.signal_class, p.signal_label_ko, p.signal_symbol)}</td>
              <td><code>${esc(p.ctrl_net)}</code></td>
              <td><code>${esc(p.lisn_net)}</code></td>
              <td><code>${esc(p.isn_net)}</code>${p.isn_net === "NC" ? " (미연결)" : ""}</td>
              <td>${statusBadge}</td>
              <td>${esc(p.desc_ko)}</td>
            </tr>
          `;
        })
        .join("");

      tbody.querySelectorAll("tr[data-row-pin]").forEach((tr) => {
        const pick = () => {
          state.jctrlPin = tr.dataset.rowPin;
          renderJctrl();
        };
        tr.addEventListener("click", pick);
        tr.addEventListener("keydown", (ev) => {
          if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            pick();
          }
        });
      });
    }
  }

  // ---------------------------------------------------------------------------
  // 3. Per-Connector Dual SVG Generators (All Connector Types!)
  // ---------------------------------------------------------------------------
  function buildUsbCSvg(conn, viewMode) {
    const W = 440;
    const H = 220;
    const isCable = viewMode === "cable";
    const byPin = {};
    conn.pins.forEach((p) => {
      byPin[p.pin] = p;
    });

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="USB-C 커넥터 ${isCable ? "플러그·입구 정면도" : "기판 위 실물 배치도"}">`;
    if (!isCable) {
      // Board top view of USB4105-GF-A footprint
      svg += `<text x="${W / 2}" y="18" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--sc-muted)">기판 위에서 본 USB-C 단자 (USB4105-GF-A · 회전 ${conn.at.rot}°)</text>`;
      // Outer metal shell
      svg += `<rect x="70" y="72" width="300" height="106" rx="8" fill="var(--sc-page)" stroke="var(--sc-ink)" stroke-width="2.2"/>`;
      // 4 THT shield legs (SH)
      [
        [62, 82],
        [62, 152],
        [366, 82],
        [366, 152],
      ].forEach(([sx, sy]) => {
        svg += `<rect x="${sx}" y="${sy}" width="12" height="22" rx="4" fill="var(--sc-surface)" stroke="var(--sc-ground)" stroke-width="2"/>`;
        svg += `<text x="${sx + 6}" y="${sy + 14}" text-anchor="middle" font-size="8.5" font-weight="800" fill="var(--sc-ink)">SH</text>`;
      });
      // Mouth opening at bottom (board edge)
      svg += `<line x1="88" y1="178" x2="352" y2="178" stroke="var(--sc-accent)" stroke-width="3" stroke-dasharray="6 4"/>`;
      svg += `<text x="${W / 2}" y="198" text-anchor="middle" font-size="11" font-weight="700" fill="var(--sc-accent)">▲ 케이블 꽂는 입구 (기판 가장자리 쪽)</text>`;

      // Rear SMD pads along top edge (ordered left to right from PCB local x: -3.20 .. +3.20)
      const order = ["A1/B12", "A4/B9", "B8", "A5", "B7", "A6", "A7", "B6", "A8", "B5", "A9/B4", "A12/B1"];
      const mapPin = ["A1", "A4", "B8", "A5", "B7", "A6", "A7", "B6", "A8", "B5", "A9", "A12"];
      const x0 = 88;
      const step = 24;
      order.forEach((lbl, idx) => {
        const px = x0 + idx * step;
        const p = byPin[mapPin[idx]] || { signal_class: "nc", net_norm: "NC" };
        const st = sigStyle(p.signal_class);
        const lblY = idx === 1 || idx === 10 ? 37 : 47;
        svg += `<rect x="${px - 8}" y="52" width="16" height="26" rx="2" fill="${st.fill}" stroke="${st.stroke}" stroke-width="1.8"/>`;
        svg += `<text x="${px}" y="${lblY}" text-anchor="middle" font-size="8" font-weight="700" fill="${st.text}">${esc(lbl)}</text>`;
        svg += `<text x="${px}" y="68" text-anchor="middle" font-size="8.5" font-weight="800" fill="${st.text}">${esc(st.sym)}</text>`;
      });

      // Key callout inside shell
      svg += `<text x="${W / 2}" y="118" text-anchor="middle" font-size="12" font-weight="800" fill="var(--sc-ink)">USB-C 16핀 (USB 2.0 FS)</text>`;
      svg += `<text x="${W / 2}" y="138" text-anchor="middle" font-size="11" fill="var(--sc-muted)">CC1(A5) · CC2(B5) 각각 독립 5.1 kΩ 접지 풀다운</text>`;
      svg += `<text x="${W / 2}" y="156" text-anchor="middle" font-size="11" fill="var(--sc-muted)">SH 금속 쉘 4핀 → /USB_SHIELD</text>`;
    } else {
      // Cable/plug mating face view (looking into USB-C mouth: A1..A12 top, B12..B1 bottom)
      svg += `<text x="${W / 2}" y="18" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--sc-muted)">USB-C 입구 정면 (위줄 A1→A12 · 아래줄 B12→B1 · 양면 대칭)</text>`;
      svg += `<rect x="44" y="42" width="352" height="126" rx="46" fill="var(--sc-page)" stroke="var(--sc-ink)" stroke-width="3"/>`;
      svg += `<rect x="70" y="96" width="300" height="18" rx="4" fill="var(--sc-surface)" stroke="var(--sc-phy)" stroke-width="1.8"/>`;
      const topRow = ["A1", "A4", "A5", "A6", "A7", "A8", "A9", "A12"];
      const botRow = ["B12", "B9", "B8", "B7", "B6", "B5", "B4", "B1"];
      const sx = 96;
      const step = 35.5;
      topRow.forEach((pn, i) => {
        const cx = sx + i * step;
        const p = byPin[pn] || { signal_class: "nc", net_norm: "NC" };
        const st = sigStyle(p.signal_class);
        svg += `<rect x="${cx - 13}" y="62" width="26" height="24" rx="3" fill="${st.fill}" stroke="${st.stroke}" stroke-width="1.8"/>`;
        svg += `<text x="${cx}" y="78" text-anchor="middle" font-size="9.5" font-weight="800" fill="${st.text}">${pn}</text>`;
        svg += `<text x="${cx}" y="56" text-anchor="middle" font-size="8.5" font-weight="700" fill="${st.text}">${esc(
          shortNet(p.net_norm).replace("USB_", "").replace("_CON", "").replace("VBUS_RAW", "5V")
        )}</text>`;
      });
      botRow.forEach((pn, i) => {
        const cx = sx + i * step;
        const p = byPin[pn] || { signal_class: "nc", net_norm: "NC" };
        const st = sigStyle(p.signal_class);
        svg += `<rect x="${cx - 13}" y="124" width="26" height="24" rx="3" fill="${st.fill}" stroke="${st.stroke}" stroke-width="1.8"/>`;
        svg += `<text x="${cx}" y="140" text-anchor="middle" font-size="9.5" font-weight="800" fill="${st.text}">${pn}</text>`;
        svg += `<text x="${cx}" y="160" text-anchor="middle" font-size="8.5" font-weight="700" fill="${st.text}">${esc(
          shortNet(p.net_norm).replace("USB_", "").replace("_CON", "").replace("VBUS_RAW", "5V")
        )}</text>`;
      });
      svg += `<text x="${W / 2}" y="198" text-anchor="middle" font-size="11" fill="var(--sc-muted)">위·아래 180° 뒤집어 꽂아도 전원(5V)·접지·D+/D−·CC가 자동으로 맞습니다</text>`;
    }
    svg += `</svg>`;
    return svg;
  }

  function buildRj45Svg(conn, viewMode) {
    const W = 440;
    const H = 220;
    const isCable = viewMode === "cable";
    const byPin = {};
    conn.pins.forEach((p) => {
      byPin[p.pin] = p;
    });
    const shPin = byPin["SH"] || { net_norm: "GND", signal_class: "shield" };
    const shSt = sigStyle(shPin.signal_class);

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="RJ45 이더넷 커넥터 ${isCable ? "입구 정면도" : "기판 위 실물 배치도"}">`;
    if (!isCable) {
      svg += `<text x="${W / 2}" y="18" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--sc-muted)">기판 위에서 본 RJ45 잭 (RJHSE5380 · 회전 ${conn.at.rot}°)</text>`;
      svg += `<rect x="64" y="34" width="312" height="132" rx="8" fill="var(--sc-page)" stroke="var(--sc-ink)" stroke-width="2.2"/>`;
      // Left & right SH shield pads
      [
        [44, 96],
        [396, 96],
      ].forEach(([cx, cy]) => {
        svg += `<circle cx="${cx}" cy="${cy}" r="12" fill="${shSt.fill}" stroke="${shSt.stroke}" stroke-width="2.2"/>`;
        svg += `<text x="${cx}" y="${cy + 3.5}" text-anchor="middle" font-size="9.5" font-weight="800" fill="${shSt.text}">SH</text>`;
      });

      // Staggered 2-row pads matching KiCad RJHSE5380: 1,3,5,7 top row (y=68), 2,4,6,8 bottom row (y=114)
      const xStart = 104;
      const dx = 33;
      for (let i = 1; i <= 8; i++) {
        const cx = xStart + (i - 1) * dx;
        const cy = i % 2 === 1 ? 74 : 114;
        const p = byPin[String(i)] || { net_norm: "", signal_class: "eth" };
        const st = sigStyle(p.signal_class);
        if (i === 1) {
          svg += `<rect x="${cx - 11}" y="${cy - 11}" width="22" height="22" rx="2" fill="${st.fill}" stroke="var(--sc-focus)" stroke-width="2.4"/>`;
        } else {
          svg += `<circle cx="${cx}" cy="${cy}" r="11" fill="${st.fill}" stroke="${st.stroke}" stroke-width="2"/>`;
        }
        svg += `<text x="${cx}" y="${cy + 4}" text-anchor="middle" font-size="11" font-weight="800" fill="${st.text}">${i}</text>`;
      }
      // Mouth opening
      svg += `<line x1="90" y1="166" x2="350" y2="166" stroke="var(--sc-accent)" stroke-width="3" stroke-dasharray="6 4"/>`;
      svg += `<text x="${W / 2}" y="186" text-anchor="middle" font-size="11" font-weight="700" fill="var(--sc-ink)">실드(SH) = ${esc(shPin.net_norm)} · 1번 사각 패드(왼쪽 위)</text>`;
      svg += `<text x="${W / 2}" y="204" text-anchor="middle" font-size="10.5" fill="var(--sc-muted)">표준 TIA-568 쌍: 1-2(쌍1) · 3-6(쌍2) · 4-5(쌍3) · 7-8(쌍4)</text>`;
    } else {
      svg += `<text x="${W / 2}" y="18" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--sc-muted)">RJ45 잭 입구 정면 (걸쇠 홈 위쪽 · 1번→8번 왼쪽에서 오른쪽)</text>`;
      // Outer metal shield frame
      svg += `<rect x="64" y="34" width="312" height="144" rx="8" fill="${shSt.fill}" stroke="${shSt.stroke}" stroke-width="3"/>`;
      // Latch cutout at top center
      svg += `<path d="M170 34 V52 H270 V34" fill="var(--sc-surface)" stroke="var(--sc-ink)" stroke-width="2"/>`;
      svg += `<text x="${W / 2}" y="47" text-anchor="middle" font-size="9.5" font-weight="700" fill="var(--sc-muted)">플러그 걸쇠(탭) 쪽</text>`;
      // 8 contacts left to right
      const x0 = 96;
      const dx = 35.5;
      for (let i = 1; i <= 8; i++) {
        const cx = x0 + (i - 1) * dx;
        const p = byPin[String(i)] || { net_norm: "", signal_class: "eth" };
        const st = sigStyle(p.signal_class);
        svg += `<rect x="${cx - 11}" y="64" width="22" height="54" rx="3" fill="${st.fill}" stroke="${
          i === 1 ? "var(--sc-focus)" : st.stroke
        }" stroke-width="${i === 1 ? "2.4" : "1.8"}"/>`;
        svg += `<text x="${cx}" y="88" text-anchor="middle" font-size="12" font-weight="800" fill="${st.text}">${i}</text>`;
        const shortLbl = shortNet(p.net_norm).replace(/^(EUT|AE)_RJ_/, "").replace("RJ45_CM", "CM");
        svg += `<text x="${cx}" y="108" text-anchor="middle" font-size="8.5" font-weight="700" fill="${st.text}">${esc(shortLbl)}</text>`;
      }
      // TIA-568 pair brackets underneath
      const pairs = [
        [1, 2, "쌍1", 132],
        [4, 5, "쌍3", 132],
        [7, 8, "쌍4", 132],
        [3, 6, "쌍2 (3-6 분할)", 152],
      ];
      pairs.forEach(([a, b, lbl, py]) => {
        const xa = x0 + (a - 1) * dx;
        const xb = x0 + (b - 1) * dx;
        svg += `<path d="M${xa} 120 V${py} H${xb} V120" fill="none" stroke="var(--sc-accent)" stroke-width="1.6"/>`;
        svg += `<text x="${(xa + xb) / 2}" y="${py + 12}" text-anchor="middle" font-size="9.5" font-weight="700" fill="var(--sc-accent)">${lbl}</text>`;
      });
      svg += `<text x="${W / 2}" y="202" text-anchor="middle" font-size="11" fill="var(--sc-muted)">외곽 금속 실드(SH) → ${esc(shPin.net_norm)}</text>`;
    }
    svg += `</svg>`;
    return svg;
  }

  function buildSmaSvg(conn, viewMode) {
    const W = 440;
    const H = 190;
    const isCable = viewMode === "cable";
    const p1 = conn.pins.find((p) => p.pin === "1") || { net_norm: "RF", signal_class: "rf" };
    const p2 = conn.pins.find((p) => p.pin === "2") || { net_norm: "GND", signal_class: "gnd" };
    const st1 = sigStyle(p1.signal_class);
    const st2 = sigStyle(p2.signal_class);

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="SMA 동축 커넥터 ${isCable ? "동축 정면도" : "기판 위 실물 배치도"}">`;
    if (!isCable) {
      svg += `<text x="${W / 2}" y="18" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--sc-muted)">기판 위에서 본 엣지 SMA 단자 (142-0701-851 · 회전 ${conn.at.rot}°)</text>`;
      // PCB area on left, board edge dashed line, SMA barrel extending right
      svg += `<rect x="44" y="38" width="196" height="114" rx="6" fill="var(--sc-accent-soft)" stroke="var(--sc-accent)" stroke-width="1.8"/>`;
      svg += `<line x1="240" y1="30" x2="240" y2="160" stroke="var(--sc-ink)" stroke-width="2.5" stroke-dasharray="6 4"/>`;
      svg += `<text x="240" y="174" text-anchor="middle" font-size="10.5" font-weight="700" fill="var(--sc-muted)">기판 외곽선 (Edge.Cuts)</text>`;
      // Ground legs (top & bottom)
      svg += `<rect x="176" y="48" width="64" height="22" rx="3" fill="${st2.fill}" stroke="${st2.stroke}" stroke-width="2"/>`;
      svg += `<rect x="176" y="120" width="64" height="22" rx="3" fill="${st2.fill}" stroke="${st2.stroke}" stroke-width="2"/>`;
      svg += `<text x="208" y="63" text-anchor="middle" font-size="10" font-weight="800" fill="${st2.text}">2번 GND</text>`;
      svg += `<text x="208" y="135" text-anchor="middle" font-size="10" font-weight="800" fill="${st2.text}">2번 GND</text>`;
      // Center RF pad (1번)
      svg += `<rect x="164" y="83" width="76" height="24" rx="3" fill="${st1.fill}" stroke="var(--sc-focus)" stroke-width="2.4"/>`;
      svg += `<text x="202" y="99" text-anchor="middle" font-size="10.5" font-weight="800" fill="${st1.text}">1번 ${esc(shortNet(p1.net_norm))}</text>`;
      // Trace leading left
      svg += `<line x1="80" y1="95" x2="164" y2="95" stroke="var(--sc-phy)" stroke-width="4"/>`;
      svg += `<text x="118" y="86" text-anchor="middle" font-size="10" font-weight="700" fill="var(--sc-phy)">50 Ω 선로</text>`;
      // Barrel & threads on right
      svg += `<rect x="240" y="64" width="26" height="62" fill="var(--sc-page)" stroke="var(--sc-ink)" stroke-width="2"/>`;
      svg += `<rect x="266" y="72" width="62" height="46" rx="2" fill="var(--sc-surface)" stroke="var(--sc-ink)" stroke-width="2"/>`;
      for (let tx = 276; tx <= 320; tx += 8) {
        svg += `<line x1="${tx}" y1="72" x2="${tx - 4}" y2="118" stroke="var(--sc-muted)" stroke-width="1.3"/>`;
      }
      svg += `<text x="344" y="99" font-size="11" font-weight="700" fill="var(--sc-ink)">SMA 암나사</text>`;
    } else {
      svg += `<text x="${W / 2}" y="18" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--sc-muted)">SMA 동축 단자 정면 (케이블 플러그를 돌려 끼우는 면)</text>`;
      const cx = 220;
      const cy = 98;
      // Outer threaded shell (GND)
      svg += `<circle cx="${cx}" cy="${cy}" r="54" fill="var(--sc-page)" stroke="var(--sc-ink)" stroke-width="3"/>`;
      svg += `<circle cx="${cx}" cy="${cy}" r="42" fill="var(--sc-surface)" stroke="var(--sc-ink)" stroke-width="2"/>`;
      // PTFE dielectric ring
      svg += `<circle cx="${cx}" cy="${cy}" r="30" fill="var(--sc-page)" stroke="var(--sc-line)" stroke-width="1.5"/>`;
      // Center contact (Pin 1 RF)
      svg += `<circle cx="${cx}" cy="${cy}" r="13" fill="${st1.fill}" stroke="var(--sc-focus)" stroke-width="2.6"/>`;
      svg += `<text x="${cx}" y="${cy + 4}" text-anchor="middle" font-size="11" font-weight="800" fill="${st1.text}">1</text>`;

      // Callout labels
      svg += `<line x1="${cx + 13}" y1="${cy}" x2="${cx + 92}" y2="${cy - 22}" stroke="var(--sc-focus)" stroke-width="1.8"/>`;
      svg += `<text x="${cx + 96}" y="${cy - 20}" font-size="11.5" font-weight="800" fill="var(--sc-focus)">중심 핀(1번): ${esc(shortNet(p1.net_norm))}</text>`;
      svg += `<text x="${cx + 96}" y="${cy - 4}" font-size="10.5" fill="var(--sc-muted)">50 Ω 고주파 신호</text>`;

      svg += `<line x1="${cx - 48}" y1="${cy + 20}" x2="${cx - 92}" y2="${cy + 34}" stroke="var(--sc-ink)" stroke-width="1.8"/>`;
      svg += `<text x="${cx - 96}" y="${cy + 34}" text-anchor="end" font-size="11.5" font-weight="800" fill="var(--sc-ink)">외곽 실드(2번): GND</text>`;
      svg += `<text x="${cx - 96}" y="${cy + 50}" text-anchor="end" font-size="10.5" fill="var(--sc-muted)">기준 접지 (나사 결합)</text>`;
      svg += `<text x="${W / 2}" y="176" text-anchor="middle" font-size="10.5" fill="var(--sc-muted)">동축 구조라 방향 구분 없이 중심(1번)↔외곽(2번)이 자동 결합됩니다</text>`;
    }
    svg += `</svg>`;
    return svg;
  }

  function buildLinearBoardAndCableSvg(conn, viewMode) {
    // Handles screw_tb, banana_2p, pin_header using ACTUAL board_xy orientation!
    const W = 440;
    const H = 205;
    const isCable = viewMode === "cable";
    const pins = conn.pins.slice();
    const n = pins.length;

    // Determine whether pins are laid out more horizontally or vertically on the board
    const xs = pins.map((p) => p.board_xy[0]);
    const ys = pins.map((p) => p.board_xy[1]);
    const spanX = Math.max(...xs) - Math.min(...xs);
    const spanY = Math.max(...ys) - Math.min(...ys);
    const isVert = spanY > spanX + 0.2;

    // Sort pins in visual board order (left->right if horizontal, top->bottom if vertical)
    const boardOrdered = pins.slice().sort((a, b) => {
      if (isVert) return a.board_xy[1] - b.board_xy[1] || a.board_xy[0] - b.board_xy[0];
      return a.board_xy[0] - b.board_xy[0] || a.board_xy[1] - b.board_xy[1];
    });

    // For cable/plug/wire-entry view:
    // - Horizontal mating face flips left <-> right (mirror across vertical axis)
    // - Vertical mating face facing the assembler also flips or keeps top/bottom?
    //   Wait: when looking straight into a vertical side-entry terminal (like BMS J1 on left edge or J2 on right edge),
    //   top stays top and bottom stays bottom, while for a top-entry pin header/banana plug flipped to look into the socket,
    //   left <-> right mirrors! Let's show the exact physically accurate view and clearly label the direction!
    const displayPins = isCable && !isVert ? boardOrdered.slice().reverse() : boardOrdered;

    const kindLabel =
      conn.kind === "banana_2p"
        ? "바나나 단자"
        : conn.kind === "screw_tb"
        ? "나사 단자대"
        : "핀헤더";

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(conn.ref)} ${kindLabel} ${isCable ? "케이블·플러그 쪽 정면도" : "보드 위 실물 배치도"}">`;

    const rotBadge = conn.at.rot !== 0 ? ` · 기판 회전 ${conn.at.rot}°` : "";
    if (!isCable) {
      svg += `<text x="${W / 2}" y="18" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--sc-muted)">보드 위에서 본 ${kindLabel} (${esc(conn.ref)}${rotBadge})</text>`;
    } else {
      const cableTitle =
        conn.kind === "screw_tb"
          ? isVert
            ? `전선을 꽂는 측면 입구 정면 (위→아래 순서 유지)`
            : `전선을 꽂는 입구 정면 (좌우 반전 · 나사 머리 위쪽)`
          : conn.kind === "banana_2p"
          ? `바나나 플러그 꽂는 면 정면 (좌우 반전)`
          : `암커넥터·점퍼 소켓 구멍 정면 (${isVert ? "위→아래 기준" : "좌우 반전"})`;
      svg += `<text x="${W / 2}" y="18" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--sc-muted)">${cableTitle}</text>`;
    }

    if (!isVert) {
      // Horizontal layout
      const housingW = Math.min(350, Math.max(160, n * 66));
      const hx = (W - housingW) / 2;
      const hy = 52;
      const hh = 72;
      svg += `<rect x="${hx}" y="${hy}" width="${housingW}" height="${hh}" rx="8" fill="${
        isCable ? "var(--sc-page)" : "var(--sc-surface)"
      }" stroke="var(--sc-ink)" stroke-width="2.2"/>`;

      const step = housingW / n;
      displayPins.forEach((p, idx) => {
        const cx = hx + step * (idx + 0.5);
        const cy = hy + hh / 2;
        const st = sigStyle(p.signal_class);
        const isPin1 = p.pin === "1";

        if (isCable && conn.kind === "screw_tb") {
          // Screw head above + wire entry square slot
          svg += `<circle cx="${cx}" cy="${hy + 15}" r="7" fill="var(--sc-surface)" stroke="var(--sc-muted)" stroke-width="1.4"/>`;
          svg += `<line x1="${cx - 4}" y1="${hy + 15}" x2="${cx + 4}" y2="${hy + 15}" stroke="var(--sc-muted)" stroke-width="1.4"/>`;
          svg += `<rect x="${cx - 14}" y="${cy - 4}" width="28" height="28" rx="4" fill="${st.fill}" stroke="${
            isPin1 ? "var(--sc-focus)" : st.stroke
          }" stroke-width="${isPin1 ? "2.4" : "2"}"/>`;
          svg += `<text x="${cx}" y="${cy + 14}" text-anchor="middle" font-size="12" font-weight="800" fill="${st.text}">${esc(p.pin)}</text>`;
        } else if (conn.kind === "banana_2p") {
          // Concentric banana jack / plug hole
          svg += `<circle cx="${cx}" cy="${cy}" r="22" fill="${st.fill}" stroke="${
            isPin1 ? "var(--sc-focus)" : st.stroke
          }" stroke-width="2.8"/>`;
          svg += `<circle cx="${cx}" cy="${cy}" r="11" fill="var(--sc-surface)" stroke="${st.stroke}" stroke-width="1.8"/>`;
          svg += `<text x="${cx}" y="${cy + 4}" text-anchor="middle" font-size="11.5" font-weight="800" fill="${st.text}">${esc(p.pin)}</text>`;
        } else {
          // Square pin 1 or round pin
          if (isPin1) {
            svg += `<rect x="${cx - 13}" y="${cy - 13}" width="26" height="26" rx="3" fill="${st.fill}" stroke="var(--sc-focus)" stroke-width="2.5"/>`;
          } else {
            svg += `<circle cx="${cx}" cy="${cy}" r="13" fill="${st.fill}" stroke="${st.stroke}" stroke-width="2"/>`;
          }
          svg += `<text x="${cx}" y="${cy + 4.5}" text-anchor="middle" font-size="12" font-weight="800" fill="${st.text}">${esc(p.pin)}</text>`;
        }

        // Pin 1 marker above
        if (isPin1) {
          svg += `<text x="${cx}" y="${hy - 8}" text-anchor="middle" font-size="10.5" font-weight="800" fill="var(--sc-focus)">▼ 1번</text>`;
        }
        // Signal name below
        const sNet = shortNet(p.net_norm);
        const fontSz = n >= 6 ? "9" : "10.5";
        svg += `<text x="${cx}" y="${hy + hh + 20}" text-anchor="middle" font-size="${fontSz}" font-weight="800" fill="${st.text}">${esc(st.sym)} ${esc(sNet)}</text>`;
        svg += `<text x="${cx}" y="${hy + hh + 35}" text-anchor="middle" font-size="9.5" fill="var(--sc-muted)">${esc(p.pin)}번 핀</text>`;
      });

      // Orientation note
      svg += `<text x="${W / 2}" y="${H - 8}" text-anchor="middle" font-size="10.5" fill="var(--sc-muted)">${
        isCable
          ? "케이블·전선을 내 쪽에서 바라본 순서 (보드 위 그림과 좌우 반전)"
          : `기판 위 실물 좌→우 순서: ${displayPins.map((p) => p.pin + "번").join(" → ")}`
      }</text>`;
    } else {
      // Vertical layout (e.g. BMS_ISN J1 / J2, vertical pin headers)
      const housingH = Math.min(132, Math.max(92, n * 48));
      const hy = 38 + (132 - housingH) / 2;
      const hw = 78;
      const hx = 136;
      svg += `<rect x="${hx}" y="${hy}" width="${hw}" height="${housingH}" rx="8" fill="${
        isCable ? "var(--sc-page)" : "var(--sc-surface)"
      }" stroke="var(--sc-ink)" stroke-width="2.2"/>`;

      const step = housingH / n;
      displayPins.forEach((p, idx) => {
        const cx = hx + hw / 2;
        const cy = hy + step * (idx + 0.5);
        const st = sigStyle(p.signal_class);
        const isPin1 = p.pin === "1";

        if (isCable && conn.kind === "screw_tb") {
          svg += `<rect x="${cx - 16}" y="${cy - 14}" width="32" height="28" rx="4" fill="${st.fill}" stroke="${
            isPin1 ? "var(--sc-focus)" : st.stroke
          }" stroke-width="${isPin1 ? "2.4" : "2"}"/>`;
        } else if (isPin1) {
          svg += `<rect x="${cx - 13}" y="${cy - 13}" width="26" height="26" rx="3" fill="${st.fill}" stroke="var(--sc-focus)" stroke-width="2.5"/>`;
        } else {
          svg += `<circle cx="${cx}" cy="${cy}" r="13" fill="${st.fill}" stroke="${st.stroke}" stroke-width="2"/>`;
        }
        svg += `<text x="${cx}" y="${cy + 4.5}" text-anchor="middle" font-size="12" font-weight="800" fill="${st.text}">${esc(p.pin)}</text>`;

        if (isPin1) {
          svg += `<text x="${hx - 10}" y="${cy + 4}" text-anchor="end" font-size="10.5" font-weight="800" fill="var(--sc-focus)">1번 ▶</text>`;
        } else {
          svg += `<text x="${hx - 10}" y="${cy + 4}" text-anchor="end" font-size="10.5" fill="var(--sc-muted)">${esc(p.pin)}번</text>`;
        }

        // Right-side signal label
        svg += `<line x1="${hx + hw}" y1="${cy}" x2="${hx + hw + 18}" y2="${cy}" stroke="var(--sc-line)" stroke-width="1.5"/>`;
        svg += `<text x="${hx + hw + 24}" y="${cy + 4}" font-size="11.5" font-weight="800" fill="${st.text}">${esc(st.sym)} ${esc(shortNet(p.net_norm))}</text>`;
      });

      svg += `<text x="${W / 2}" y="${H - 8}" text-anchor="middle" font-size="10.5" fill="var(--sc-muted)">${
        isCable
          ? "측면에서 전선 입구를 바라본 위→아래 순서"
          : `기판 위 실물 위→아래 순서: ${displayPins.map((p) => p.pin + "번(" + shortNet(p.net_norm) + ")").join(" / ")}`
      }</text>`;
    }

    svg += `</svg>`;
    return svg;
  }

  function buildCoilCradleSvg(conn, viewMode) {
    const W = 440;
    const H = 205;
    const isCable = viewMode === "cable";
    const byPin = {};
    conn.pins.forEach((p) => {
      byPin[p.pin] = p;
    });

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="공심 코일 거치 패드 ${isCable ? "코일 장착 안내도" : "기판 위 실물 배치도"}">`;
    if (!isCable) {
      svg += `<text x="${W / 2}" y="18" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--sc-muted)">기판 위에서 본 부품 거치 패드 (CoilJig J3 · 48×26 mm)</text>`;
      svg += `<rect x="46" y="34" width="348" height="136" rx="8" fill="var(--sc-page)" stroke="var(--sc-ink)" stroke-width="2"/>`;
      // Coil outline dashed
      svg += `<rect x="116" y="52" width="208" height="58" rx="10" fill="var(--sc-accent-soft)" stroke="var(--sc-accent)" stroke-width="1.8" stroke-dasharray="5 4"/>`;
      svg += `<text x="${W / 2}" y="85" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--sc-accent)">2.5 µH 공심 코일 거치 구간</text>`;

      const coords = [
        ["1", 80, 81],
        ["3", 128, 81],
        ["4", 312, 81],
        ["2", 360, 81],
        ["5", 80, 140],
        ["6", 360, 140],
      ];
      coords.forEach(([pn, cx, cy]) => {
        const p = byPin[pn] || { net_norm: "", signal_class: "rf" };
        const st = sigStyle(p.signal_class);
        svg += `<rect x="${cx - 14}" y="${cy - 14}" width="28" height="28" rx="4" fill="${st.fill}" stroke="${
          pn === "1" ? "var(--sc-focus)" : st.stroke
        }" stroke-width="2.2"/>`;
        svg += `<text x="${cx}" y="${cy + 4}" text-anchor="middle" font-size="11.5" font-weight="800" fill="${st.text}">${pn}</text>`;
      });
      svg += `<text x="104" y="114" text-anchor="middle" font-size="10" font-weight="700" fill="var(--sc-phy)">포트1 (1·3번)</text>`;
      svg += `<text x="336" y="114" text-anchor="middle" font-size="10" font-weight="700" fill="var(--sc-phy)">포트2 (2·4번)</text>`;
      svg += `<text x="148" y="144" font-size="10" font-weight="700" fill="var(--sc-ink)">5·6번 = 기준 접지(GND)</text>`;
    } else {
      svg += `<text x="${W / 2}" y="18" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--sc-muted)">측면에서 본 코일 리드 삽입 방향 (1-2번 42 mm / 3-4번 30 mm)</text>`;
      // PCB cross-section
      svg += `<rect x="44" y="138" width="352" height="18" rx="3" fill="var(--sc-accent-soft)" stroke="var(--sc-accent)" stroke-width="2"/>`;
      svg += `<text x="${W / 2}" y="151" text-anchor="middle" font-size="10" font-weight="700" fill="var(--sc-accent)">회로기판 (1.6 mm FR-4)</text>`;
      // Air coil windings
      svg += `<rect x="116" y="54" width="208" height="46" rx="14" fill="var(--sc-surface)" stroke="var(--sc-ink)" stroke-width="2.4"/>`;
      for (let wx = 136; wx <= 304; wx += 18) {
        svg += `<line x1="${wx}" y1="54" x2="${wx + 6}" y2="100" stroke="var(--sc-phy)" stroke-width="2.2"/>`;
      }
      // Leads dropping into pad 1 and pad 2
      svg += `<path d="M116 78 H84 V140" fill="none" stroke="var(--sc-focus)" stroke-width="3"/>`;
      svg += `<path d="M324 78 H356 V140" fill="none" stroke="var(--sc-phy)" stroke-width="3"/>`;
      svg += `<text x="84" y="128" text-anchor="end" font-size="10.5" font-weight="800" fill="var(--sc-focus)">1번(포트1) </text>`;
      svg += `<text x="356" y="128" text-anchor="start" font-size="10.5" font-weight="800" fill="var(--sc-phy)"> 2번(포트2)</text>`;
      svg += `<text x="${W / 2}" y="182" text-anchor="middle" font-size="10.5" fill="var(--sc-muted)">작은 부품(30 mm)은 안쪽 3–4번 패드에, 대형 코일(42 mm)은 바깥 1–2번 패드에 꽂습니다</text>`;
    }
    svg += `</svg>`;
    return svg;
  }

  function renderConnectorDualSvgs(conn) {
    if (conn.kind === "idc_2x8") {
      // Reuse IDC SVG builder with connector's own pins
      const mode = null;
      return {
        board: buildIdcSvg(conn.pins, "board", mode, null, false),
        cable: buildIdcSvg(conn.pins, "cable", mode, null, false),
        boardSub: `기판 정면 실물 · 1번 사각 패드 · 왼쪽 키 홈 (회전 ${conn.at.rot}°)`,
        cableSub: "리본 암커넥터 꽂는 면 · 좌우 반전 · 빨간 1번 선",
      };
    }
    if (conn.kind === "usb_c") {
      return {
        board: buildUsbCSvg(conn, "board"),
        cable: buildUsbCSvg(conn, "cable"),
        boardSub: `기판 위 풋프린트 실물 (회전 ${conn.at.rot}°)`,
        cableSub: "USB-C 입구 정면 (양면 대칭 · CC1/CC2 독립)",
      };
    }
    if (conn.kind === "rj45") {
      return {
        board: buildRj45Svg(conn, "board"),
        cable: buildRj45Svg(conn, "cable"),
        boardSub: `기판 위 2열 지그재그 패드 (회전 ${conn.at.rot}°)`,
        cableSub: "RJ45 입구 정면 (1→8번 · TIA-568 쌍 표시)",
      };
    }
    if (conn.kind === "sma") {
      return {
        board: buildSmaSvg(conn, "board"),
        cable: buildSmaSvg(conn, "cable"),
        boardSub: `기판 외곽 엣지 마운트 (회전 ${conn.at.rot}°)`,
        cableSub: "50 Ω 동축 단자 정면 (중심 1번 · 외곽 2번 접지)",
      };
    }
    if (conn.kind === "coil_cradle") {
      return {
        board: buildCoilCradleSvg(conn, "board"),
        cable: buildCoilCradleSvg(conn, "cable"),
        boardSub: "기판 위 6패드 거치 배치",
        cableSub: "측면에서 본 코일 리드 삽입 방향",
      };
    }
    return {
      board: buildLinearBoardAndCableSvg(conn, "board"),
      cable: buildLinearBoardAndCableSvg(conn, "cable"),
      boardSub: `기판 정면 실물 배치 (회전 ${conn.at.rot}°)`,
      cableSub: "케이블·전선·플러그를 꽂는 면 정면 기준",
    };
  }

  // ---------------------------------------------------------------------------
  // 4. Board Filter Tabs & Connector Cards
  // ---------------------------------------------------------------------------
  const CAT_FILTERS = [
    { id: "all", label: "전체 단자" },
    { id: "idc_2x8", label: "16핀 리본" },
    { id: "power_tb", label: "전원·나사 단자" },
    { id: "comm", label: "이더넷·2선 통신" },
    { id: "usb_dbg", label: "USB·디버그·점퍼" },
    { id: "sma", label: "고주파 SMA" },
  ];

  function matchesCategory(conn, catId) {
    if (catId === "all") return true;
    if (catId === "idc_2x8") return conn.kind === "idc_2x8";
    if (catId === "sma") return conn.kind === "sma";
    if (catId === "usb_dbg") return conn.kind === "usb_c" || conn.kind === "pin_header";
    if (catId === "comm") {
      return (
        conn.kind === "rj45" ||
        conn.category_ko.includes("이더넷") ||
        conn.category_ko.includes("2선")
      );
    }
    if (catId === "power_tb") {
      return (
        conn.kind === "banana_2p" ||
        conn.kind === "coil_cradle" ||
        (conn.kind === "screw_tb" && !conn.category_ko.includes("이더넷") && !conn.category_ko.includes("2선"))
      );
    }
    return true;
  }

  function renderBoardTabs() {
    const wrap = document.getElementById("board-tabs");
    if (!wrap) return;
    const totalConns = DATA.summary.connectors_total;
    const tabs = [
      {
        id: "all",
        name: "전체 9종 보드",
        sub: `커넥터 ${totalConns}개 전체 보기`,
      },
      ...DATA.boards.map((b) => ({
        id: b.board_id,
        name: b.short_name,
        sub: `${b.connector_count}개 단자 · ${b.size_mm[0]}×${b.size_mm[1]} mm`,
      })),
    ];

    wrap.innerHTML = tabs
      .map(
        (t) => `
      <button type="button" class="btab" role="tab" data-bid="${esc(t.id)}" aria-selected="${state.boardId === t.id}">
        <span class="bname">${esc(t.name)}</span>
        <span class="bsub">${esc(t.sub)}</span>
      </button>`
      )
      .join("");

    wrap.querySelectorAll("button[data-bid]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.boardId = btn.dataset.bid;
        renderBoardSection();
      });
    });
  }

  function renderCategoryFilters() {
    const wrap = document.getElementById("cat-filter-btns");
    if (!wrap) return;
    wrap.innerHTML = CAT_FILTERS.map(
      (c) =>
        `<button type="button" data-cat="${c.id}" aria-pressed="${state.category === c.id}">${esc(c.label)}</button>`
    ).join("");
    wrap.querySelectorAll("button[data-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.category = btn.dataset.cat;
        renderBoardSection();
      });
    });
  }

  function renderBoardSection() {
    renderBoardTabs();
    renderCategoryFilters();

    const boardsToShow =
      state.boardId === "all"
        ? DATA.boards
        : DATA.boards.filter((b) => b.board_id === state.boardId);

    // Summary box for selected board
    const sumBox = document.getElementById("board-summary-box");
    if (sumBox) {
      if (state.boardId === "all") {
        sumBox.innerHTML = `
          <div class="board-summary-head">
            <h3>Panel 2 전체 9종 보드</h3>
            <span class="badge st-pass">✔ 항목 7 ${esc(DATA.overall)}</span>
            <span class="badge st-pass">커넥터 ${DATA.summary.connectors_total}개 · 총 ${DATA.summary.pins_total}핀</span>
          </div>
          <p>위 보드 버튼을 누르면 원하는 기판 1장만 골라 볼 수 있고, 아래 단자 종류나 검색창으로 원하는 신호·커넥터를 바로 찾을 수 있습니다.</p>
        `;
      } else {
        const b = boardsToShow[0];
        const parBadge =
          b.parity.status !== "PASS"
            ? `<span class="badge st-fail">✕ 회로도 불일치 ${b.parity.mismatches.length}건</span>`
            : b.parity.net_xml_exists
            ? `<span class="badge st-pass">✔ 회로도·기판 일치 검증 완료</span>`
            : `<span class="badge st-pcb">◆ 기판 단독 추출 (.net.xml 미생성)</span>`;
        sumBox.innerHTML = `
          <div class="board-summary-head">
            <h3>${esc(b.ko_name)}</h3>
            ${parBadge}
            <span class="badge">기판 크기 ${b.size_mm[0]} × ${b.size_mm[1]} mm</span>
            <span class="badge">단자 ${b.connector_count}개 · ${b.pin_count}핀</span>
          </div>
          <p>${esc(b.role_ko)}</p>
        `;
      }
    }

    const q = state.query.trim().toLowerCase();
    const matched = [];
    boardsToShow.forEach((b) => {
      b.connectors.forEach((c) => {
        if (!matchesCategory(c, state.category)) return;
        if (q) {
          const hay = [
            b.board_id,
            b.ko_name,
            b.short_name,
            c.ref,
            c.value,
            c.mpn,
            c.title_ko,
            c.category_ko,
            ...c.pins.map((p) => `${p.pin} ${p.net_norm} ${p.desc_ko}`),
          ]
            .join(" ")
            .toLowerCase();
          if (!hay.includes(q)) return;
        }
        matched.push({ board: b, conn: c });
      });
    });

    const countEl = document.getElementById("conn-count");
    if (countEl) {
      countEl.textContent = `조건에 맞는 커넥터 ${matched.length}개를 표시하고 있습니다.`;
    }

    const listEl = document.getElementById("conn-list");
    if (!listEl) return;

    if (!matched.length) {
      listEl.innerHTML = `<div class="empty">조건에 맞는 커넥터가 없습니다. 다른 보드나 단자 종류를 선택해 보세요.</div>`;
      return;
    }

    listEl.innerHTML = matched
      .map(({ board, conn }) => {
        const svgs = renderConnectorDualSvgs(conn);
        const parBadge = board.parity.net_xml_exists
          ? '<span class="badge st-pass">✔ 회로도·기판 일치</span>'
          : '<span class="badge st-pcb">◆ 기판 단독 추출</span>';

        const rowsHtml = conn.pins
          .map((p) => {
            const padMark = p.is_pin1_square
              ? '<span class="pad-sq" title="사각 패드"></span>사각(1번)'
              : p.shape === "rect" || p.shape === "roundrect"
              ? '<span class="pad-sq" title="사각 패드"></span>사각'
              : '<span class="pad-rd" title="원형 패드"></span>원형';
            return `
              <tr class="${p.net_norm === "NC" ? "row-nc" : ""}">
                <td class="pin-num">${esc(p.pin)}</td>
                <td>${sigPillHtml(p.signal_class, p.signal_label_ko, p.signal_symbol)}</td>
                <td><code>${esc(p.net_norm)}</code></td>
                <td>${padMark}</td>
                <td>${esc(p.desc_ko)}</td>
              </tr>
            `;
          })
          .join("");

        return `
          <article class="conn-card">
            <div class="conn-head">
              <span class="conn-ref">${esc(conn.ref)}</span>
              <h3 class="conn-title">${esc(conn.title_ko)}</h3>
              <span class="badge">${esc(board.short_name)}</span>
              <span class="badge">${esc(conn.category_ko)}</span>
              ${parBadge}
            </div>
            <div class="conn-meta">
              <span>부품 번호: <code>${esc(conn.mpn || conn.value || "표준 부품")}</code></span>
              <span>풋프린트: <code>${esc(conn.footprint)}</code></span>
              <span>기판 위치: ${esc(conn.board_pos_ko)} (${conn.at.x}, ${conn.at.y} mm · 회전 ${conn.at.rot}°)</span>
              <span>총 ${conn.pin_count}핀 (패드 ${conn.pad_count}개)</span>
            </div>
            <div class="conn-caution"><strong>조립·배선 안내:</strong> ${esc(conn.caution_ko)}</div>
            <div class="dual-svg-grid">
              <figure class="svg-card">
                <figcaption>
                  <span class="view-badge view-board">보드 위에서 본 방향</span>
                  <span class="view-sub">${esc(svgs.boardSub)}</span>
                </figcaption>
                <div class="svg-wrap">${svgs.board}</div>
              </figure>
              <figure class="svg-card">
                <figcaption>
                  <span class="view-badge view-cable">케이블/플러그 쪽에서 본 방향</span>
                  <span class="view-sub">${esc(svgs.cableSub)}</span>
                </figcaption>
                <div class="svg-wrap">${svgs.cable}</div>
              </figure>
            </div>
            <div class="table-wrap">
              <table class="pin-table">
                <thead>
                  <tr>
                    <th>핀</th>
                    <th>기능 분류</th>
                    <th>회로 신호명</th>
                    <th>패드 모양</th>
                    <th>설명</th>
                  </tr>
                </thead>
                <tbody>${rowsHtml}</tbody>
              </table>
            </div>
          </article>
        `;
      })
      .join("");
  }

  // Search box listener
  const searchInput = document.getElementById("conn-search");
  if (searchInput) {
    searchInput.addEventListener("input", () => {
      state.query = searchInput.value || "";
      renderBoardSection();
    });
  }

  // Initial render
  renderSummary();
  renderJctrl();
  renderBoardSection();
})();
