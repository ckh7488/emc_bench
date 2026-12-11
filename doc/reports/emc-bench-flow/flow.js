(function () {
  "use strict";
  var F = window.FLOW || {};
  var stages = Array.isArray(F.stages) ? F.stages : [];
  var actions = Array.isArray(F.nextActions) ? F.nextActions : [];
  var gates = Array.isArray(F.reviewGates) ? F.reviewGates : [];
  var log = Array.isArray(F.log) ? F.log : [];

  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function clear(n) { while (n.firstChild) n.removeChild(n.firstChild); }
  function s(v) { return v == null ? "" : String(v); }

  // 상태 값 -> 표시 (색 + 기호 + 글자)
  var STAGE_ST = {
    done: { cls: "st-done", sym: "✔", label: "완료" },
    active: { cls: "st-active", sym: "●", label: "진행 중" },
    pending: { cls: "st-pending", sym: "○", label: "대기" }
  };
  function stageSt(v) {
    return STAGE_ST[v] || { cls: "st-warn", sym: "?", label: s(v) || "상태 미정" };
  }
  function actionSt(v) {
    v = s(v);
    if (v === "진행 중") return { cls: "st-active", sym: "●", label: v, card: "s-run" };
    if (v === "완료") return { cls: "st-done", sym: "✔", label: v, card: "s-done" };
    if (v === "대기") return { cls: "st-pending", sym: "○", label: v, card: "s-wait" };
    return { cls: "st-warn", sym: "?", label: v || "상태 미정", card: "s-wait" };
  }
  function gateSt(v) {
    v = s(v);
    if (/완료|통과|승인/.test(v)) return { cls: "st-done", sym: "✔", label: v, card: "g-ok" };
    if (/진행/.test(v)) return { cls: "st-active", sym: "●", label: v, card: "g-run" };
    if (v === "대기") return { cls: "st-pending", sym: "○", label: v, card: "g-wait" };
    return { cls: "st-warn", sym: "?", label: v || "상태 미정", card: "g-wait" };
  }
  function badge(st) { return el("span", "badge " + st.cls, st.sym + " " + st.label); }

  // 현재 단계 번호
  var current = typeof F.currentStage === "number" ? F.currentStage : -1;
  if (current < 0 || current >= stages.length) {
    for (var i = 0; i < stages.length; i++) if (stages[i].status === "active") { current = i; break; }
  }
  var selected = current >= 0 ? current : 0;

  // 단계 연결: stage(번호 또는 id)가 있으면 그것을, 없으면 기본 규칙을 쓴다
  function stageIndexOf(ref) {
    if (typeof ref === "number") return ref;
    for (var i = 0; i < stages.length; i++) if (stages[i].id === ref || stages[i].title === ref) return i;
    return -1;
  }
  var GATE_DEFAULT = { "1차 검토": "bom", "2차 검토": "layout", "3차 검토": "gerber" };
  function actionStages(a) {
    if (a.stage != null) return [stageIndexOf(a.stage)];
    return [current];
  }
  function gateMatches(g, idx) {
    if (g.stage != null) return stageIndexOf(g.stage) === idx;
    var d = GATE_DEFAULT[g.id];
    if (d) return stageIndexOf(d) === idx;
    return true; // 문서 검토 등은 모든 단계에 해당
  }

  // 머리말
  $("tag").textContent = "EMC 벤치 · 갱신 " + (F.updatedAt || "정보 없음");
  $("meta").textContent = "갱신 " + (F.updatedAt || "정보 없음") + " · 작성 AI Opus 5.5 · 데이터 flow-data.js (확인 전 일정은 “예정”으로 표기)";

  // ---------- 1. 6단계 ----------
  function renderSteps() {
    var ol = $("steps");
    clear(ol);
    if (!stages.length) { ol.appendChild(el("li", "empty", "단계 정보가 아직 없습니다.")); return; }
    stages.forEach(function (st, i) {
      var li = el("li");
      var b = el("button", "step " + stageSt(st.status).cls + (i === current ? " here" : ""));
      b.type = "button";
      b.setAttribute("aria-pressed", i === selected ? "true" : "false");
      b.appendChild(el("span", "no", (i + 1) + "단계"));
      b.appendChild(el("span", "nm", s(st.title)));
      b.appendChild(badge(stageSt(st.status)));
      if (i === current) b.appendChild(el("span", "now", "◀ 지금 여기"));
      b.addEventListener("click", function () {
        selected = i; renderSteps(); renderPanel();
        var again = $("steps").querySelector("[aria-pressed=true]");
        if (again) again.focus();
      });
      li.appendChild(b);
      ol.appendChild(li);
    });
  }

  function renderPanel() {
    var p = $("stage-panel");
    clear(p);
    var st = stages[selected];
    if (!st) { p.appendChild(el("p", "hint", "단계를 고르면 설명이 여기에 나옵니다.")); return; }
    var h = el("h3");
    h.appendChild(document.createTextNode((selected + 1) + "단계 · " + s(st.title) + " "));
    h.appendChild(badge(stageSt(st.status)));
    p.appendChild(h);
    p.appendChild(el("p", "", s(st.summary)));

    var acts = actions.filter(function (a) { return actionStages(a).indexOf(selected) >= 0; });
    p.appendChild(el("h4", "", "이 단계의 할 일 (" + acts.length + "건)"));
    if (acts.length) {
      var ul = el("ul");
      acts.forEach(function (a) {
        var li = el("li");
        li.appendChild(document.createTextNode(s(a.task) + " — " + s(a.owner) + " "));
        li.appendChild(badge(actionSt(a.state)));
        ul.appendChild(li);
      });
      p.appendChild(ul);
    } else {
      p.appendChild(el("p", "hint", "이 단계에 연결된 할 일이 아직 없습니다."));
    }
    if (acts.length && selected === current) {
      p.appendChild(el("p", "hint", "단계 정보가 없는 할 일은 지금 단계의 일로 보여 줍니다."));
    }

    var gs = gates.filter(function (g) { return gateMatches(g, selected); });
    p.appendChild(el("h4", "", "이 단계와 관련된 검토 (" + gs.length + "건)"));
    if (gs.length) {
      var ul2 = el("ul");
      gs.forEach(function (g) {
        var li = el("li");
        li.appendChild(document.createTextNode(s(g.id) + " · " + s(g.when) + " "));
        li.appendChild(badge(gateSt(g.status)));
        ul2.appendChild(li);
      });
      p.appendChild(ul2);
    } else {
      p.appendChild(el("p", "hint", "연결된 검토가 없습니다."));
    }
  }

  // ---------- 2. 다음 할 일 ----------
  var fOwner = "전체", fState = "전체";
  function uniq(arr) { return arr.filter(function (v, i) { return v && arr.indexOf(v) === i; }); }
  var owners = ["전체"].concat(uniq(actions.map(function (a) { return s(a.owner); })));
  var states = ["전체", "진행 중", "대기", "완료"];
  uniq(actions.map(function (a) { return s(a.state); })).forEach(function (v) { if (states.indexOf(v) < 0) states.push(v); });

  function buildButtons(host, list, getCur, setCur) {
    clear(host);
    list.forEach(function (name) {
      var b = el("button", "", name);
      b.type = "button";
      b.setAttribute("aria-pressed", name === getCur() ? "true" : "false");
      b.addEventListener("click", function () {
        setCur(name); buildAll();
        var again = host.querySelector("[aria-pressed=true]"); // 키보드 사용자를 위해 초점 유지
        if (again) again.focus();
      });
      host.appendChild(b);
    });
  }
  function count(field, val) {
    return actions.filter(function (a) { return val === "전체" || s(a[field]) === val; }).length;
  }
  function buildAll() {
    buildButtons($("f-owner"), owners, function () { return fOwner; }, function (v) { fOwner = v; });
    buildButtons($("f-state"), states, function () { return fState; }, function (v) { fState = v; });
    // 버튼에 건수 표시
    [].forEach.call($("f-owner").children, function (b, i) { b.textContent = owners[i] + " " + count("owner", owners[i]); });
    [].forEach.call($("f-state").children, function (b, i) { b.textContent = states[i] + " " + count("state", states[i]); });
    renderActions();
  }
  function renderActions() {
    var host = $("action-list");
    clear(host);
    var rows = actions.filter(function (a) {
      return (fOwner === "전체" || s(a.owner) === fOwner) && (fState === "전체" || s(a.state) === fState);
    });
    $("action-count").textContent = "전체 " + actions.length + "건 중 " + rows.length + "건 표시 (담당: " + fOwner + ", 상태: " + fState + ")";
    if (!rows.length) { host.appendChild(el("p", "empty", "조건에 맞는 할 일이 없습니다. 다른 버튼을 눌러 보세요.")); return; }
    rows.forEach(function (a) {
      var st = actionSt(a.state);
      var c = el("article", "card " + st.card);
      c.appendChild(el("h3", "", s(a.task)));
      var row = el("div", "row");
      row.appendChild(badge(st));
      row.appendChild(el("span", "", "담당 " + s(a.owner)));
      if (a.due) row.appendChild(el("span", "", "기한 " + s(a.due)));
      c.appendChild(row);
      if (a.detail) c.appendChild(el("p", "", s(a.detail)));
      host.appendChild(c);
    });
  }

  // ---------- 3. 검토 ----------
  function renderGates() {
    var ul = $("gate-list");
    clear(ul);
    if (!gates.length) { ul.appendChild(el("li", "empty", "검토 정보가 아직 없습니다.")); return; }
    gates.forEach(function (g) {
      var st = gateSt(g.status);
      var li = el("li", "gate " + st.card);
      var h = el("h3");
      h.appendChild(document.createTextNode(s(g.id) + " "));
      h.appendChild(badge(st));
      li.appendChild(h);
      var dl = el("dl");
      dl.appendChild(el("dt", "", "언제"));
      dl.appendChild(el("dd", "", s(g.when)));
      dl.appendChild(el("dt", "", "무엇을 확인"));
      dl.appendChild(el("dd", "", s(g.target)));
      li.appendChild(dl);
      ul.appendChild(li);
    });
  }

  // ---------- 4. 기록 ----------
  var newestFirst = true, query = "";
  function renderSort() {
    var host = $("log-sort");
    clear(host);
    [["최신순", true], ["오래된 순", false]].forEach(function (o) {
      var b = el("button", "", o[0]);
      b.type = "button";
      b.setAttribute("aria-pressed", newestFirst === o[1] ? "true" : "false");
      b.addEventListener("click", function () {
        newestFirst = o[1]; renderSort(); renderLog();
        var again = host.querySelector("[aria-pressed=true]");
        if (again) again.focus();
      });
      host.appendChild(b);
    });
  }
  function highlight(node, text) {
    if (!query) { node.textContent = text; return; }
    var low = text.toLowerCase(), q = query.toLowerCase(), pos = 0, at;
    clear(node);
    while ((at = low.indexOf(q, pos)) >= 0) {
      if (at > pos) node.appendChild(document.createTextNode(text.slice(pos, at)));
      node.appendChild(el("mark", "", text.slice(at, at + q.length)));
      pos = at + q.length;
    }
    if (pos < text.length) node.appendChild(document.createTextNode(text.slice(pos)));
  }
  function renderLog() {
    var host = $("log-list");
    clear(host);
    var q = query.toLowerCase();
    var rows = log.map(function (e, i) { return { e: e, i: i }; }).filter(function (r) {
      var t = (s(r.e.time) + " " + s(r.e.title) + " " + s(r.e.actor) + " " + s(r.e.detail)).toLowerCase();
      return !q || t.indexOf(q) >= 0;
    });
    // 시각 문자열 비교(같으면 입력 순서 유지)
    rows.sort(function (a, b) {
      var x = s(a.e.time), y = s(b.e.time);
      if (x === y) return a.i - b.i;
      return x < y ? -1 : 1;
    });
    if (newestFirst) rows.reverse();
    $("log-count").textContent = "전체 " + log.length + "건 중 " + rows.length + "건 표시 · " + (newestFirst ? "최신순" : "오래된 순");
    if (!rows.length) { host.appendChild(el("li", "empty", log.length ? "검색어에 맞는 기록이 없습니다." : "기록이 아직 없습니다.")); return; }
    rows.forEach(function (r) {
      var li = el("li");
      li.appendChild(el("time", "", s(r.e.time) + (r.e.actor ? " · " + s(r.e.actor) : "")));
      var h = el("h3"); highlight(h, s(r.e.title)); li.appendChild(h);
      if (r.e.detail) { var p = el("p"); highlight(p, s(r.e.detail)); li.appendChild(p); }
      host.appendChild(li);
    });
  }
  $("log-q").addEventListener("input", function (ev) { query = ev.target.value.trim(); renderLog(); });

  renderSteps();
  renderPanel();
  buildAll();
  renderGates();
  renderSort();
  renderLog();
})();
