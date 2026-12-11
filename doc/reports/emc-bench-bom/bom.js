(() => {
  "use strict";

  const GROUPS = {
    LISN: "전원선 측정기(LISN)",
    ISN: "통신선 측정기(ISN)",
    balun_cal_pads: "발룬·교정·패드",
    probe_preamp: "프로브·프리앰프",
    comb: "콤 제너레이터",
    inject_kit: "주입 키트"
  };
  const PANELS = { P1: "판넬 1", P2: "판넬 2", BOTH: "양쪽", loose: "별도 구매·미실장" };
  const FLAGS = {
    fix: { symbol: "!", label: "반드시 수정" },
    check: { symbol: "?", label: "확인 필요" },
    ok: { symbol: "✓", label: "정상" },
    estimate: { symbol: "≈", label: "[추정]" }
  };
  // Quantity-tier prices can be fractions of a cent. Round only when displaying totals.
  const DOLLAR_SCALE = 1_000_000;
  const usdFormat = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
  const unitFormat = new Intl.NumberFormat("en-US", {
    style: "currency", currency: "USD", maximumFractionDigits: 6
  });
  const usdDeltaFormat = new Intl.NumberFormat("en-US", {
    style: "currency", currency: "USD", signDisplay: "exceptZero"
  });
  const countDeltaFormat = new Intl.NumberFormat("ko-KR", { signDisplay: "exceptZero" });
  const usd = amount => usdFormat.format(amount / DOLLAR_SCALE);
  const usdDelta = amount => usdDeltaFormat.format(amount / DOLLAR_SCALE);
  const won = amount => `${(amount / 10000).toLocaleString("ko-KR")}만 원`;
  const amountFromUsd = value => Math.round(Number(value) * DOLLAR_SCALE);
  const searchable = value => value.normalize("NFKC").toLowerCase();
  const groupCodes = Object.keys(GROUPS);

  function groupAmounts(rows) {
    return Object.fromEntries(groupCodes.map(group => [
      group, rows.reduce((amount, row) => amount + (row.allocation[group] ?? 0) * row.price, 0)
    ]));
  }

  const versions = window.BOM_VERSIONS.map(version => {
    const rows = version.rows.map(row => ({
      ...row,
      price: amountFromUsd(row.unit_usd),
      quantity: Number(row.qty_total),
      allocation: Object.fromEntries(row.qty_by_group.split(";").filter(Boolean).map(entry => {
        const [group, count] = entry.split(":");
        return [group, Number(count)];
      })),
      panel: row.assembly === "DNP-Loose" ? "loose" : row.assembly.split("-").at(-1),
      searchText: searchable([row.id, row.mpn, row.nameKo, row.description, ...(row.notes ?? [])].join(" "))
    }));
    return {
      ...version,
      rows,
      quantity: rows.reduce((sum, row) => sum + row.quantity, 0),
      total: rows.reduce((sum, row) => sum + row.price * row.quantity, 0),
      chartMax: Math.max(...Object.values(groupAmounts(rows)))
    };
  });
  let current = versions.at(-1);

  const byId = id => document.getElementById(id);
  const versionSelect = byId("version-select");
  const compareSelect = byId("compare-select");
  const groupFilter = byId("group-filter");
  const statusFilter = byId("status-filter");
  const panelFilter = byId("panel-filter");
  const searchFilter = byId("search-filter");
  const resetFilters = byId("reset-filters");
  const tableFrame = byId("table-frame");
  const tableBody = byId("part-rows");

  function element(tag, value = "", className = "") {
    const node = document.createElement(tag);
    if (value) node.textContent = value;
    if (className) node.className = className;
    return node;
  }

  function flag(status, label = FLAGS[status].label) {
    const badge = element("span", "", `flag flag--${status}`);
    const symbol = element("span", FLAGS[status].symbol, "flag-symbol");
    symbol.setAttribute("aria-hidden", "true");
    badge.append(symbol, label);
    return badge;
  }

  function stat(label, value, note, badge) {
    const statNode = element("div", "", "stat");
    const noteNode = element("dd", note, "stat-note");
    if (badge) noteNode.append(" ", badge);
    statNode.append(element("dt", label), element("dd", value, "stat-value"), noteNode);
    return statNode;
  }

  function renderEvidence(reported, difference) {
    const missing = current.missingItems ?? [];
    byId("missing-callout").hidden = missing.length === 0;
    byId("missing-title").textContent = `${current.version} 목록에 빠진 항목`;
    byId("missing-list").replaceChildren(...missing.map(item => {
      const li = element("li");
      li.append(element("strong", item.name), element("p", item.detail));
      return li;
    }));

    const source = byId("reconciliation-source");
    source.replaceChildren("원본 ", element("code", current.source));
    const values = [
      ["품목 수와 수량", `${current.rows.length}행 · 수량 합계 ${current.quantity}개`],
      ["단가 × 수량 합산", usd(current.total)]
    ];
    if (reported !== null) {
      values.push(["기존 보고서 합계", usd(reported)], ["차이 (행 합산 − 보고서)", usdDelta(difference)]);
    }
    byId("reconciliation-values").replaceChildren(...values.flatMap(([term, value]) => [
      element("dt", term), element("dd", value)
    ]));
    byId("reconciliation-notes").replaceChildren(...(current.reconciliationNotes ?? []).map(note => element("li", note)));
  }

  function renderComparison() {
    const comparison = versions.find(version => version.version === compareSelect.value);
    byId("comparison-result").textContent = comparison
      ? `${comparison.version} 대비 ${current.version} · 품목 ${countDeltaFormat.format(current.rows.length - comparison.rows.length)}개`
        + ` · 수량 ${countDeltaFormat.format(current.quantity - comparison.quantity)}개 · 부품값 ${usdDelta(current.total - comparison.total)}`
      : "";
  }

  function renderVersion() {
    byId("version-history").replaceChildren(...versions.map(version => {
      const item = element("li");
      const date = element("time", version.date);
      date.dateTime = version.date;
      if (version === current) item.setAttribute("aria-current", "true");
      item.append(element("strong", version.version), element("span", version.label), date);
      return item;
    }));

    const reported = current.reportedTotalUsd == null ? null : amountFromUsd(current.reportedTotalUsd);
    const difference = reported === null ? 0 : current.total - reported;
    const needsReconciliation = Math.round(difference / (DOLLAR_SCALE / 100)) !== 0;
    const stats = [
      stat("목록 규모", `${current.rows.length}개 품목`, `수량 합계 ${current.quantity}개`),
      stat("부품값 행별 합산", usd(current.total),
        reported === null ? "단가 × 수량" : `기존 보고서 ${usd(reported)} · 차이 ${usdDelta(difference)}`,
        needsReconciliation ? flag("check", "[확인 필요]") : null)
    ];
    if (current.estimateKrw) {
      const { low, mid, high } = current.estimateKrw;
      const range = `${(low / 10000).toLocaleString("ko-KR")}~${won(high)}`;
      stats.push(stat("부가세 포함 예상액", `약 ${won(mid)}`, range, flag("estimate")));
    }
    byId("version-stats").replaceChildren(...stats);

    const priorComparison = compareSelect.value;
    const others = versions.filter(version => version !== current);
    compareSelect.replaceChildren(new Option("비교 없음", ""), ...others.map(version => new Option(version.version, version.version)));
    if (others.some(version => version.version === priorComparison)) compareSelect.value = priorComparison;
    byId("comparison").hidden = others.length === 0;
    renderComparison();
    renderEvidence(reported, difference);
    renderParts();
  }

  const chartBars = groupCodes.map(group => {
    groupFilter.add(new Option(GROUPS[group], group));
    const bar = element("li");
    const button = element("button", "", "chart-button");
    const track = element("span", "", "chart-track");
    const fill = element("span", "", "chart-fill");
    const value = element("span", "", "chart-value");
    button.type = "button";
    button.setAttribute("aria-controls", "table-frame");
    track.setAttribute("aria-hidden", "true");
    track.append(fill);
    button.append(element("span", GROUPS[group], "chart-name"), track, value);
    button.addEventListener("click", () => {
      groupFilter.value = groupFilter.value === group ? "" : group;
      renderParts();
    });
    bar.append(button);
    byId("board-chart").append(bar);
    return { group, button, fill, value };
  });

  function renderRow(row, quantity, unitLabel) {
    const tr = element("tr");
    tr.setAttribute("role", "row");
    const item = tr.appendChild(element("th"));
    item.scope = "row";
    item.setAttribute("role", "rowheader");
    item.append(element("span", row.id, "part-id"), element("strong", row.mpn, "part-mpn"), row.nameKo);

    const usage = tr.insertCell();
    usage.className = "usage";
    const groups = element("ul", "", "group-use");
    for (const [group, count] of Object.entries(row.allocation)) {
      groups.append(element("li", `${GROUPS[group]} ${count}개`));
    }
    usage.append(groups, element("span", PANELS[row.panel], "panel-name"));

    const numbers = [
      ["수량", `${quantity}개`],
      ["단가", unitFormat.format(row.price / DOLLAR_SCALE)],
      [unitLabel, usd(quantity * row.price)]
    ];
    for (const [label, value] of numbers) {
      const cell = tr.insertCell();
      cell.className = "numeric";
      const mobileLabel = element("span", label, "mobile-label");
      mobileLabel.setAttribute("aria-hidden", "true");
      cell.append(mobileLabel, value);
    }

    const status = tr.insertCell();
    status.className = "row-status";
    status.append(flag(row.status));
    if (row.notes?.length) {
      const notes = element("div", "", "part-notes");
      notes.append(...row.notes.map(note => element("p", note)));
      status.append(notes);
    }
    for (const cell of tr.querySelectorAll("td")) cell.setAttribute("role", "cell");
    return tr;
  }

  function renderParts() {
    const { value: group } = groupFilter;
    const { value: status } = statusFilter;
    const { value: panel } = panelFilter;
    const terms = searchable(searchFilter.value).trim().split(/\s+/).filter(Boolean);
    const rows = current.rows.filter(row =>
      (!status || row.status === status) && (!panel || row.panel === panel)
      && terms.every(term => row.searchText.includes(term))
    );
    const amounts = groupAmounts(rows);
    for (const bar of chartBars) {
      const amount = amounts[bar.group];
      bar.button.setAttribute("aria-pressed", String(group === bar.group));
      bar.value.textContent = usd(amount);
      bar.fill.style.width = current.chartMax ? `${amount / current.chartMax * 100}%` : "0%";
    }

    const unitLabel = group ? "묶음 합계" : "행 합계";
    const visibleRows = group ? rows.filter(row => row.allocation[group] > 0) : rows;
    let total = 0;
    let quantity = 0;
    tableBody.replaceChildren(...visibleRows.map(row => {
      const count = group ? row.allocation[group] : row.quantity;
      total += count * row.price;
      quantity += count;
      return renderRow(row, count, unitLabel);
    }));
    byId("amount-heading").textContent = unitLabel;
    const scope = group ? `${GROUPS[group]} · ` : "";
    byId("filter-result").textContent = `${scope}${current.rows.length}개 품목 중 ${visibleRows.length}개 · 수량 ${quantity}개 · ${usd(total)}`;
    byId("empty-result").hidden = visibleRows.length > 0;
    tableFrame.hidden = visibleRows.length === 0;
    tableFrame.scrollTop = 0;
    resetFilters.disabled = !group && !status && !panel && !searchFilter.value;
  }

  versionSelect.replaceChildren(...versions.map(version => new Option(version.version, version.version)));
  byId("document-date").dateTime = current.date;
  byId("document-date").textContent = current.date;
  versionSelect.value = current.version;
  versionSelect.disabled = versions.length < 2;
  versionSelect.addEventListener("change", () => {
    current = versions.find(version => version.version === versionSelect.value);
    renderVersion();
  });
  compareSelect.addEventListener("change", renderComparison);
  for (const filter of [groupFilter, statusFilter, panelFilter]) filter.addEventListener("change", renderParts);
  searchFilter.addEventListener("input", renderParts);
  resetFilters.addEventListener("click", () => {
    for (const filter of [groupFilter, statusFilter, panelFilter, searchFilter]) filter.value = "";
    renderParts();
    groupFilter.focus();
  });
  renderVersion();
})();
