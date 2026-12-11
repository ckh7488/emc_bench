(() => {
  "use strict";

  const limits = window.ADAPTER_LIMITS;
  const labels = {judge: "판정 가능", reference: "참고·진단", forbidden: "사용 금지"};
  const frequency = document.getElementById("frequency");
  const mode = document.getElementById("mode");
  const bands = document.getElementById("bands");
  const cards = document.getElementById("cards");
  const scale = (value) => 100 * Math.log(value / .15) / Math.log(108 / .15);

  function element(parent, tag, label, className) {
    const node = document.createElement(tag);
    if (label) node.textContent = label;
    if (className) node.className = className;
    parent.append(node);
    return node;
  }

  function renderBands() {
    const value = frequency.valueAsNumber;
    bands.replaceChildren();
    const axis = element(bands, "div", "", "axis");
    for (const tick of [.15, 1, 10, 30, 80, 108]) {
      const text = element(axis, "span", String(tick));
      text.style.left = `${scale(tick)}%`;
    }
    for (const item of limits) {
      const line = element(bands, "div", "", "band-row");
      const link = element(line, "a", item.name);
      link.href = `#${item.id}`;
      const bar = element(line, "div", "", item.map.length ? "track" : "track conditional");
      bar.setAttribute("aria-hidden", "true");
      const ranges = item.id === "lisn-modes" && mode.value === "50" ? [[.15, 30, "reference"]] : item.map;
      for (const [start, end, state] of ranges) {
        const seg = element(bar, "span", "", `segment ${state}`);
        seg.style.left = `${scale(start)}%`;
        seg.style.width = `${scale(end) - scale(start)}%`;
      }
      if (value >= .15 && value <= 108) {
        element(bar, "i", "", "cursor").style.left = `${scale(value)}%`;
      }
      // The first range includes its lower bound. Adjacent reference ranges start above 30 MHz.
      const found = ranges.find(([start, end], index) => value <= end && (index ? value > start : value >= start));
      const state = item.id === "near-field" ? "reference" : found?.[2] || "forbidden";
      const hasMap = ranges.length > 0;
      const conditional = item.id === "receiver" ? "연결 어댑터 기준" : "교정 범위 확인";
      const label = !frequency.validity.valid || !Number.isFinite(value) ? "주파수 입력" : hasMap ? labels[state] : conditional;
      element(line, "output", label, hasMap && label === labels[state] ? `result ${state}` : "result");
    }
  }

  for (const item of limits) {
    const card = element(cards, "article", "", "limit-card");
    card.id = item.id;
    element(card, "p", "EMC 벤치 · 사용 한계표 · 2026-12-12", "meta");
    element(card, "h3", item.name);
    const list = element(card, "dl");
    for (const [key, label] of Object.entries({...labels, uncertainty: "오차·확인 상태", action: "현장 사용 조건"})) {
      element(list, "dt", label, labels[key] ? key : "");
      element(list, "dd", item[key]);
    }
    const pdf = element(card, "a", "A4 PDF 받기", "print-link");
    pdf.href = `pdf/${item.id}.pdf`;
  }

  frequency.addEventListener("input", renderBands);
  mode.addEventListener("change", renderBands);
  renderBands();
})();
