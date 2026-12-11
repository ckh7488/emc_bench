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
  const DELIVERY = { vendor: "업체 실장", loose: "미실장 동봉" };
  const VENDOR_BOARDS = { LISN_MAIN: "LISN", CTRL_1: "LISN", ISN_T8: "ISN", BMS_ISN: "ISN", CTRL_2: "ISN" };
  const PANEL_2_BOARDS = new Set([
    ...Object.keys(VENDOR_BOARDS), "Limiter2_1", "Limiter2_2", "150_50_LPad_x2", "OSL_StarJig", "IEC100_Term", "CoilJig"
  ]);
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
  const parseAllocation = text => text ? Object.fromEntries(text.split(";").filter(Boolean).map(entry => {
    const [key, count] = entry.split(":");
    return [key, Number(count)];
  })) : {};
  const groupCodes = Object.keys(GROUPS);
  const comparisonFields = [
    ["품번", row => row.mpn],
    ["설명", row => row.description],
    ["외형 규격", row => row.package],
    ["실장 방식·판넬", row => row.assembly],
    ["조달 기록", row => row.source_stock.replace(/\s*\[unverified\]/gi, "")],
    ["단가", row => row.price],
    ["규격 수", row => Number(row.n_values)],
    ["묶음별 배정", row => groupCodes.map(group => row.allocation[group] ?? 0).join("/")],
    ["수량", row => row.quantity],
    ["개당 수삽 핀", row => Number(row.tht_pins_per_unit)],
    ["기판별 배정", row => row.board_usage],
    ["업체 실장", row => row.vendorQty],
    ["미실장 동봉", row => row.looseQty]
  ];

  function groupQuantity(row, group, delivery) {
    const total = row.allocation[group] ?? 0;
    const vendor = row.vendorByGroup[group] ?? 0;
    if (delivery === "vendor") return vendor;
    if (delivery === "loose") return total - vendor;
    return total;
  }

  function groupAmounts(rows, delivery) {
    return Object.fromEntries(groupCodes.map(group => [
      group, rows.reduce((amount, row) => amount + groupQuantity(row, group, delivery) * row.price, 0)
    ]));
  }

  const versions = window.BOM_VERSIONS.map(version => {
    const rows = version.rows.map(row => {
      const reviewNotes = row.notesKo ?? row.notes ?? [];
      const boardUsage = parseAllocation(row.board_usage);
      const vendorQty = row.vendor_asm_qty == null ? null : Number(row.vendor_asm_qty);
      const looseQty = row.loose_qty == null ? null : Number(row.loose_qty);
      const vendorByGroup = {};
      const panels = new Set();
      for (const [name, count] of Object.entries(boardUsage)) {
        const boards = name.split("+");
        for (const board of boards) panels.add(PANEL_2_BOARDS.has(board) ? "P2" : "P1");
        // Board assignments scope group totals. Fully loose rows include the LISN fuse.
        const vendorGroup = VENDOR_BOARDS[boards[0]];
        if (vendorQty > 0 && vendorGroup) vendorByGroup[vendorGroup] = (vendorByGroup[vendorGroup] ?? 0) + count;
      }
      const historicalPanel = row.assembly === "DNP-Loose" ? "loose" : row.assembly.split("-").at(-1);
      return {
        ...row,
        reviewNotes,
        price: amountFromUsd(row.unit_usd),
        quantity: Number(row.qty_total),
        allocation: parseAllocation(row.qty_by_group),
        boardUsage,
        panel: panels.size > 1 ? "BOTH" : [...panels][0] ?? historicalPanel,
        vendorQty,
        looseQty,
        vendorByGroup,
        searchText: searchable([row.id, row.mpn, row.nameKo, row.description, ...Object.keys(boardUsage), ...reviewNotes].join(" "))
      };
    });
    const counts = {
      quantity: 0, total: 0, smt: 0, thtPins: 0, loose: 0,
      vendorQty: 0, vendorTotal: 0, looseQty: 0, looseTotal: 0
    };
    for (const row of rows) {
      counts.quantity += row.quantity;
      counts.total += row.price * row.quantity;
      if (row.assembly.startsWith("SMT-")) counts.smt += row.vendorQty ?? row.quantity;
      counts.thtPins += (row.vendorQty ?? row.quantity) * Number(row.tht_pins_per_unit);
      if (row.vendorQty === null) {
        if (row.panel === "loose") counts.loose += row.quantity;
      } else {
        counts.vendorQty += row.vendorQty;
        counts.vendorTotal += row.vendorQty * row.price;
        counts.looseQty += row.looseQty;
        counts.looseTotal += row.looseQty * row.price;
      }
    }
    const groupTotals = groupAmounts(rows);
    return {
      ...version,
      rows,
      ...counts,
      hasDeliverySplit: rows.every(row => row.vendorQty !== null && row.looseQty !== null),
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
  const deliveryFilter = byId("delivery-filter");
  const searchFilter = byId("search-filter");
  const selectFilters = [groupFilter, statusFilter, panelFilter, deliveryFilter];
  const assembly = byId("assembly");
  const assemblyNotes = assembly.querySelectorAll("[data-assembly-version]");
  const resetFilters = byId("reset-filters");
  const tableFrame = byId("table-frame");
  const tableBody = byId("part-rows");
  const splitColumns = document.querySelectorAll(".split-column, .split-heading");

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

  function summaryRow(label, values) {
    const row = element("tr");
    const heading = element("th", label);
    heading.scope = "row";
    row.append(heading, ...values.map(value => element("td", value, "numeric")));
    return row;
  }

  function renderBudget() {
    const scenarios = current.budgetScenarios ?? [];
    const moreScenarios = current.budgetMoreScenarios ?? [];
    const scale = current.budgetScale;
    const budget = byId("budget");
    budget.hidden = scenarios.length === 0;
    byId("budget-link").hidden = budget.hidden;
    byId("budget-scale").hidden = !scale;
    byId("budget-cue").textContent = scale
      ? "막대 양끝은 저가와 고가입니다. 제작 총액은 부가세 포함이며 단위는 원입니다."
      : "견적 전 제작 총액 추정치입니다. 부가세를 포함했으며 단위는 원입니다.";
    const summary = byId("budget-summary");
    summary.textContent = current.budgetSummary ?? "";
    summary.hidden = !summary.textContent;
    const fallback = byId("budget-fallback");
    fallback.textContent = current.budgetFallback ?? "";
    fallback.hidden = !fallback.textContent;
    byId("budget-note").textContent = current.budgetNote ?? "";
    byId("budget-more").hidden = moreScenarios.length === 0;
    const position = amount => `${100 * (amount - scale.min) / (scale.max - scale.min)}%`;
    if (scale) {
      for (const key of ["min", "max"]) byId(`budget-${key}`).textContent = won(scale[key]);
      byId("budget-target").textContent = `${won(scale.target)} 목표`;
      byId("budget-limit").textContent = `${won(scale.limit)} 상한`;
      budget.style.setProperty("--budget-target", position(scale.target));
      budget.style.setProperty("--budget-limit", position(scale.limit));
    }

    function scenarioItem({ name, detail, low, mid, high }) {
      const item = element("li", "", "budget-scenario");
      const heading = element("div", "", "budget-heading");
      const values = element("dl", "", "budget-values");
      for (const [label, value] of [["저가", low], ["중간", mid], ["고가", high]]) {
        const overLimit = scale && value > scale.limit;
        const valueBox = element("div", "", overLimit ? "budget-over-limit" : "");
        const amount = element("dd", value.toLocaleString("ko-KR"));
        amount.append(element("span", "원", "budget-unit"));
        valueBox.append(element("dt", overLimit ? `${label} · 한도 초과` : label), amount);
        values.append(valueBox);
      }
      heading.append(element("h3", name), values);
      item.append(heading);
      if (scale) {
        const track = element("div", "", "budget-track");
        track.setAttribute("aria-hidden", "true");
        track.style.setProperty("--budget-low", position(low));
        track.style.setProperty("--budget-mid", position(mid));
        track.style.setProperty("--budget-high", position(high));
        track.append(element("span", "", "budget-range"), element("span", "", "budget-mid"));
        item.append(track);
      }
      if (detail) item.append(element("p", detail, "scenario-detail"));
      return item;
    }

    byId("budget-rows").replaceChildren(...scenarios.map(scenarioItem));
    byId("budget-more-rows").replaceChildren(...moreScenarios.map(scenarioItem));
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
    const laterVersions = versions.slice(versions.indexOf(current) + 1);
    const archived = laterVersions.some(version => version.source === current.source);
    source.replaceChildren(archived ? "보관한 원본 " : "원본 ", element("code", current.source));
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
      // Use the selected quote's part number when a historical part was superseded.
      const showPriorMpn = !current.rfq && before && after && before.mpn !== after.mpn;
      const partNumber = showPriorMpn ? `${before.mpn} → ${after.mpn}` : row.mpn;
      part.append(element("p", partNumber, "change-note"));
      const fromQty = before?.quantity ?? 0;
      const toQty = after?.quantity ?? 0;
      const amount = toQty * (after?.price ?? 0) - fromQty * (before?.price ?? 0);
      const values = element("div", "", "change-values");
      values.append(element("strong", usdDelta(amount)), element("span", `${fromQty} → ${toQty}개`));
      for (const [version, snapshot] of [[reference, before], [current, after]]) {
        if (snapshot?.vendorQty != null) {
          values.append(element("span", `${version.version} 실장 ${snapshot.vendorQty} · 동봉 ${snapshot.looseQty}개`));
        }
      }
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
      byId("change-lists").replaceChildren();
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
      const fields = comparisonFields.filter(([, value]) => {
        const from = value(before);
        const to = value(after);
        return from != null && to != null && from !== to;
      }).map(([label]) => label);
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
    const split = current.hasDeliverySplit;
    const stats = [
      stat("목록 규모", `${current.rows.length}행 · ${current.quantity}개`,
        split ? "기본 ②안 부품 1세트" : `표면 실장 ${current.smt}점 · 수삽·고주파 단자 ${current.thtPins}핀 · 동봉 ${current.loose}개`),
      stat("순부품가 (USD)", usd(current.total),
        reported === null ? "단가 × 수량" : `기존 보고서 ${usd(reported)} · 차이 ${usdDelta(difference)}`,
        split ? flag("estimate", "[미검증]") : null)
    ];
    const estimate = current.budgetScenarios?.[0] ?? current.estimateKrw;
    if (split) {
      const vendorNote = current.smtTypes
        ? `능동 보드 5개 · 표면 실장 ${current.smt}점·${current.smtTypes}종 · 수삽·엣지 SMA ${current.vendorQty - current.smt}개 · 납땜 ${current.thtPins}핀`
        : "판넬 2 왼쪽 능동 보드 5개";
      stats.push(
        stat(DELIVERY.vendor, `${current.vendorQty}개 · ${usd(current.vendorTotal)}`, vendorNote),
        stat(DELIVERY.loose, `${current.looseQty}개 · ${usd(current.looseTotal)}`, "판넬 2 오른쪽 지그 6개·퓨즈와 판넬 1·여유분")
      );
    } else if (estimate) {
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
    assembly.hidden = !split;
    byId("assembly-link").hidden = assembly.hidden;
    for (const note of assemblyNotes) note.hidden = note.dataset.assemblyVersion !== current.version;
    const iecSeries = current.rows.find(row => row.id === "BOM-88");
    byId("iec-series-resistor").textContent = iecSeries?.mpn ?? "";
    byId("rfq-panel-1-terms").textContent = current.rfq?.panel1Terms ?? "";
    byId("rfq-text").textContent = current.rfq?.text ?? "";
    const optionA = current.optionA;
    if (optionA) {
      const addOn = amountFromUsd(optionA.addUsd);
      byId("option-a-parts").textContent =
        `키트 부품 ${optionA.qty}개 동봉분은 ${usdDelta(addOn)}입니다. 옵션 A 포함 예상 합계는 ${current.quantity + optionA.qty}개 · ${usd(current.total + addOn)}이며, 이 중 동봉은 ${current.looseQty + optionA.qty}개 · ${usd(current.looseTotal + addOn)}입니다.`;
    } else {
      byId("option-a-parts").textContent = "키트 부품 31개는 $48.57 추가 예상입니다.";
    }
    byId("delivery-field").hidden = !split;
    byId("legacy-loose-option").hidden = split;
    if (!split) deliveryFilter.value = "";
    if (split && panelFilter.value === "loose") panelFilter.value = "";
    tableFrame.classList.toggle("table-frame--split", split);
    for (const column of splitColumns) column.hidden = !split;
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

  function renderRow(row, { count, group, quantityLabel, amountLabel }) {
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
    const boards = Object.entries(row.boardUsage);
    if (boards.length) {
      const details = element("details", "", "board-usage");
      const list = element("ul", "", "group-use");
      for (const [board, quantity] of boards) list.append(element("li", `${board.replaceAll("+", " + ")} ${quantity}개`));
      details.append(element("summary", "기판별 배정"), list);
      usage.append(details);
    }

    const numbers = [[quantityLabel, `${count}개`]];
    if (current.hasDeliverySplit) {
      const vendor = group ? groupQuantity(row, group, "vendor") : row.vendorQty;
      const loose = group ? groupQuantity(row, group, "loose") : row.looseQty;
      numbers.push([DELIVERY.vendor, `${vendor}개`], [DELIVERY.loose, `${loose}개`]);
    }
    numbers.push(
      ["단가", unitFormat.format(row.price / DOLLAR_SCALE)],
      [amountLabel, usd(count * row.price)]
    );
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
    const { value: delivery } = deliveryFilter;
    const terms = searchable(searchFilter.value).trim().split(/\s+/).filter(Boolean);
    const rows = current.rows.filter(row =>
      (!status || row.status === status) && (!panel || row.panel === panel)
      && terms.every(term => row.searchText.includes(term))
    );
    const amounts = groupAmounts(rows, delivery);
    for (const bar of chartBars) {
      const amount = amounts[bar.group];
      bar.button.setAttribute("aria-pressed", String(group === bar.group));
      bar.value.textContent = usd(amount);
      bar.fill.style.width = current.chartMax ? `${amount / current.chartMax * 100}%` : "0%";
    }

    const amountLabel = group ? "묶음 합계" : "행 합계";
    const quantityLabel = delivery ? "선택 수량" : "수량";
    const visibleRows = [];
    let total = 0;
    let quantity = 0;
    for (const row of rows) {
      const count = group ? groupQuantity(row, group, delivery) : delivery ? row[`${delivery}Qty`] : row.quantity;
      if (!count) continue;
      total += count * row.price;
      quantity += count;
      visibleRows.push(renderRow(row, { count, group, quantityLabel, amountLabel }));
    }
    tableBody.replaceChildren(...visibleRows);
    byId("amount-heading").textContent = amountLabel;
    byId("quantity-heading").textContent = quantityLabel;
    byId("delivery-cue").hidden = !delivery;
    const scope = [DELIVERY[delivery], GROUPS[group]].filter(Boolean);
    byId("filter-result").textContent = [...scope, `${current.rows.length}개 품목 중 ${visibleRows.length}개`,
      `수량 ${quantity}개`, usd(total)].join(" · ");
    byId("empty-result").hidden = visibleRows.length > 0;
    tableFrame.hidden = visibleRows.length === 0;
    tableFrame.scrollTop = 0;
    resetFilters.disabled = !group && !status && !panel && !delivery && !searchFilter.value;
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
  for (const filter of selectFilters) filter.addEventListener("change", renderParts);
  searchFilter.addEventListener("input", renderParts);
  resetFilters.addEventListener("click", () => {
    for (const filter of [...selectFilters, searchFilter]) filter.value = "";
    renderParts();
    groupFilter.focus();
  });
  renderVersion();
})();
