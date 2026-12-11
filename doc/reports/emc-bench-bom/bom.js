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
  const budgetAmount = amount => (amount / 10000).toLocaleString("ko-KR", { maximumFractionDigits: 1 });
  const won = amount => `${budgetAmount(amount)}만 원`;
  const amountFromUsd = value => Math.round(Number(value) * DOLLAR_SCALE);
  const searchable = value => value.normalize("NFKC").toLowerCase();
  const groupCodes = Object.keys(GROUPS);
  const comparisonFields = [
    ["품번", row => row.mpn],
    ["설명", row => row.description],
    ["외형 규격", row => row.package],
    ["실장 방식·판넬", row => row.assembly],
    ["조달 기록", row => row.source_stock],
    ["단가", row => row.price],
    ["규격 수", row => Number(row.n_values)],
    ["묶음별 배정", row => groupCodes.map(group => row.allocation[group] ?? 0).join("/")],
    ["수량", row => row.quantity],
    ["개당 수삽 핀", row => Number(row.tht_pins_per_unit)]
  ];

  function groupAmounts(rows) {
    return Object.fromEntries(groupCodes.map(group => [
      group, rows.reduce((amount, row) => amount + (row.allocation[group] ?? 0) * row.price, 0)
    ]));
  }

  const versions = window.BOM_VERSIONS.map(version => {
    const rows = version.rows.map(row => {
      const reviewNotes = row.notesKo ?? row.notes ?? [];
      return {
        ...row,
        reviewNotes,
        price: amountFromUsd(row.unit_usd),
        quantity: Number(row.qty_total),
        allocation: Object.fromEntries(row.qty_by_group.split(";").filter(Boolean).map(entry => {
          const [group, count] = entry.split(":");
          return [group, Number(count)];
        })),
        panel: row.assembly === "DNP-Loose" ? "loose" : row.assembly.split("-").at(-1),
        searchText: searchable([row.id, row.mpn, row.nameKo, row.description, ...reviewNotes].join(" "))
      };
    });
    const counts = { quantity: 0, total: 0, smt: 0, thtPins: 0, loose: 0 };
    for (const row of rows) {
      counts.quantity += row.quantity;
      counts.total += row.price * row.quantity;
      if (row.assembly.startsWith("SMT-")) counts.smt += row.quantity;
      counts.thtPins += row.quantity * Number(row.tht_pins_per_unit);
      if (row.panel === "loose") counts.loose += row.quantity;
    }
    const groupTotals = groupAmounts(rows);
    return {
      ...version,
      rows,
      ...counts,
      groupTotals,
      chartMax: Math.max(...Object.values(groupTotals))
    };
  });
  let current = versions.at(-1);
  let reference = versions.at(-2);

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

  function summaryRow(label, values, detail) {
    const row = element("tr");
    const heading = element("th", label);
    heading.scope = "row";
    if (detail) heading.append(element("span", detail, "scenario-detail"));
    row.append(heading, ...values.map(value => element("td", value, "numeric")));
    return row;
  }

  function renderBudget() {
    const scenarios = current.budgetScenarios ?? [];
    byId("budget").hidden = scenarios.length === 0;
    byId("budget-link").hidden = scenarios.length === 0;
    byId("budget-note").textContent = current.budgetNote ?? "";
    byId("budget-rows").replaceChildren(...scenarios.map(({ name, detail, low, mid, high }) =>
      summaryRow(name, [low, mid, high].map(budgetAmount), detail)
    ));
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

  function changeList(entries) {
    const list = element("ul", "", "change-list");
    for (const { before, after, fields } of entries) {
      const row = after ?? before;
      const item = element("li");
      const part = element("div");
      part.append(element("span", row.id, "part-id"), element("strong", row.nameKo));
      if (fields) part.append(element("p", fields.join(" · "), "change-note"));
      const partNumber = before && after && before.mpn !== after.mpn ? `${before.mpn} → ${after.mpn}` : row.mpn;
      part.append(element("p", partNumber, "change-note"));
      const fromQty = before?.quantity ?? 0;
      const toQty = after?.quantity ?? 0;
      const amount = toQty * (after?.price ?? 0) - fromQty * (before?.price ?? 0);
      const values = element("div", "", "change-values");
      values.append(element("strong", usdDelta(amount)), element("span", `${fromQty} → ${toQty}개`));
      item.append(part, values);
      list.append(item);
    }
    return list;
  }

  function renderComparison() {
    const result = byId("comparison-result");
    byId("comparison-content").hidden = !reference;
    if (!reference) {
      result.textContent = "";
      return;
    }

    const beforeRows = new Map(reference.rows.map(row => [row.id, row]));
    const currentIds = new Set(current.rows.map(row => row.id));
    const added = [];
    const modified = [];
    for (const after of current.rows) {
      const before = beforeRows.get(after.id);
      if (!before) {
        added.push({ after });
        continue;
      }
      const fields = comparisonFields.filter(([, value]) => value(before) !== value(after)).map(([label]) => label);
      if (fields.length) modified.push({ before, after, fields });
    }
    const removed = reference.rows.filter(row => !currentIds.has(row.id)).map(before => ({ before }));
    const changes = [["추가", added], ["제외", removed], ["변경", modified]];
    const delta = usdDelta(current.total - reference.total);
    const counts = changes.map(([label, entries]) => `${label} ${entries.length}행`).join(" · ");
    result.replaceChildren(element("strong", `${reference.version} → ${current.version}`),
      ` · ${counts} · 수량 ${countDeltaFormat.format(current.quantity - reference.quantity)}개 · 부품값 `,
      element("strong", delta));

    byId("comparison-from").textContent = reference.version;
    byId("comparison-to").textContent = current.version;
    byId("comparison-groups").replaceChildren(...groupCodes.map(group => {
      const from = reference.groupTotals[group];
      const to = current.groupTotals[group];
      return summaryRow(GROUPS[group], [usd(from), usd(to), usdDelta(to - from)]);
    }));
    byId("comparison-total").replaceChildren(summaryRow("합계", [usd(reference.total), usd(current.total), delta]));

    const changedCount = added.length + removed.length + modified.length;
    byId("comparison-details").hidden = changedCount === 0;
    byId("change-summary").textContent = `변경 품목 ${changedCount}행 보기`;
    byId("change-lists").replaceChildren(...changes.flatMap(([label, entries]) =>
      entries.length ? [element("h4", `${label} ${entries.length}행`), changeList(entries)] : []
    ));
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
    const stats = [
      stat("목록 규모", `${current.rows.length}행 · ${current.quantity}개`,
        `표면 실장 ${current.smt}점 · 수삽·고주파 단자 ${current.thtPins}핀 · 동봉 ${current.loose}개`),
      stat("순부품가 (USD)", usd(current.total),
        reported === null ? "단가 × 수량" : `기존 보고서 ${usd(reported)} · 차이 ${usdDelta(difference)}`)
    ];
    const estimate = current.budgetScenarios?.[0] ?? current.estimateKrw;
    if (estimate) {
      const { low, mid, high } = estimate;
      const range = `${budgetAmount(low)}~${won(high)}`;
      stats.push(stat("부가세 포함 예상액", `약 ${won(mid)}`, range, flag("estimate")));
    }
    byId("version-stats").replaceChildren(...stats);

    const others = versions.filter(version => version !== current);
    if (reference === current) reference = versions[versions.indexOf(current) - 1] ?? others[0];
    compareSelect.replaceChildren(new Option("비교 없음", ""), ...others.map(version => new Option(version.version, version.version)));
    compareSelect.value = reference?.version ?? "";
    byId("comparison").hidden = others.length === 0;
    byId("document-date").dateTime = current.date;
    byId("document-date").textContent = current.date;
    renderComparison();
    renderBudget();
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
    if (row.reviewNotes.length) {
      const notes = element("div", "", "part-notes");
      notes.append(...row.reviewNotes.map(note => element("p", note)));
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
  versionSelect.value = current.version;
  versionSelect.disabled = versions.length < 2;
  versionSelect.addEventListener("change", () => {
    current = versions.find(version => version.version === versionSelect.value);
    renderVersion();
  });
  compareSelect.addEventListener("change", () => {
    reference = versions.find(version => version.version === compareSelect.value);
    renderComparison();
  });
  for (const filter of [groupFilter, statusFilter, panelFilter]) filter.addEventListener("change", renderParts);
  searchFilter.addEventListener("input", renderParts);
  resetFilters.addEventListener("click", () => {
    for (const filter of [groupFilter, statusFilter, panelFilter, searchFilter]) filter.value = "";
    renderParts();
    groupFilter.focus();
  });
  renderVersion();
})();
