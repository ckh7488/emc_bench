/* Schedule page logic. Plain script: no fetch, no modules, no CDN. Data mirrors ai/STATE.md §8 (2026-12-11). */
(function () {
  'use strict';

  var OWNERS = { minseo: '민서', ai: '인공지능', vendor: '국내 제작 업체' };
  var SYMBOL = { minseo: '●', ai: '◆', vendor: '■' };
  var PANEL_TAG = { p2: '판넬 2', p1: '판넬 1', common: '공통' };
  /* status -> ASCII class + visible label (color is never the only cue) */
  var ST = {
    '확정': { cls: 'done', label: '✓ [확정]' },
    '진행': { cls: 'doing', label: '▶ [진행]' },
    '예정': { cls: 'plan', label: '○ [예정]' },
    '제안': { cls: 'prop', label: '⚑ [제안 · 미확정]' },
    '가정': { cls: 'assume', label: '△ [가정]' }
  };

  var DAYS = [
    { id: 'd1211', label: '12/11 (금)', sub: '오늘' },
    { id: 'd1213', label: '12/12~13', sub: '주말' },
    { id: 'd1214', label: '12/14 (월)', sub: '' },
    { id: 'd1215', label: '12/15 (화)', sub: '' },
    { id: 'd1216', label: '12/16 (수)', sub: '' },
    { id: 'd1217', label: '12/17 (목)', sub: '핵심 거버 발송일' },
    { id: 'dlate', label: '12월 말', sub: '12/18~31' },
    { id: 'djan', label: '2027년 1월', sub: '' }
  ];

  var SRC = 'AI 작업 기록(ai/STATE.md)의 일정표';

  /* scen: 'both' | 'A' (판넬 2만 먼저 발송, 제안) | 'B' (판넬 1·2 동시 발송, 가정) */
  var EVENTS = [
    { day: 'd1211', owner: 'minseo', panel: 'common', scen: 'both', st: '확정',
      text: '요구사항 문서 1.0판을 확정했다.',
      why: '최상위 요구사항 문서(spec/spec.md)의 확정일은 2026-12-11, 확정자는 민서입니다.' },
    { day: 'd1211', owner: 'ai', panel: 'common', scen: 'both', st: '진행',
      text: '여러 AI가 동시에 일을 시작: 부품 조사, 판넬 재분할, 계획 검토, 설계 숫자표, 문서 페이지.',
      why: '부품 조사 3건은 끝났고, 계획 검토·판넬 재분할·설계 숫자표·문서 페이지는 진행 중입니다(ai/TASKS.md).' },
    { day: 'd1213', owner: 'ai', panel: 'common', scen: 'both', st: '예정',
      text: '부품 목록 2판과 가견적 요청서(한국어)를 작성한다.',
      why: '12/14 오전이 마감이라 주말에 쓰는 것으로 거꾸로 계산한 계획입니다. [미검증]' },
    { day: 'd1214', owner: 'ai', panel: 'common', scen: 'both', st: '예정',
      text: '오전 마감: 부품 목록 2판과 가견적 요청서를 민서에게 넘긴다.',
      why: '업체에 월요일 안에 가견적을 요청하려면 이 서류가 먼저 있어야 합니다. 넘기기 전에 첫 번째 검토 관문(R1)을 거칩니다.' },
    { day: 'd1214', owner: 'minseo', panel: 'common', scen: 'both', st: '예정',
      text: '요청서를 확인하고 국내 업체 2~3곳에 가견적을 요청한다. “후불 결제만 가능”을 함께 알린다.',
      why: '돈은 먼저 낼 수 없고, 물건을 받은 뒤 전자세금계산서로 내는 후불만 가능합니다(민서가 정한 조건).' },
    { day: 'd1214', owner: 'vendor', panel: 'common', scen: 'both', st: '예정',
      text: '가견적을 작성한다(12/14~16).',
      why: SRC + ': 12/14~16에 국내 업체 2~3곳에서 가견적을 받습니다. 회신이 실제로 언제 올지는 업체에 달렸습니다. [미검증]' },
    { day: 'd1214', owner: 'ai', panel: 'p2', scen: 'both', st: '예정',
      text: '전원선 노이즈 측정기(LISN), 2쌍용 통신선 노이즈 측정기(ISN T4), 보호 회로의 회로도와 배치를 시작한다(12/14~15).',
      why: SRC + ': 12/14~15에 전원선 측정기, 2쌍용 통신선 측정기, 보호 회로, 부품 배치.' },
    { day: 'd1215', owner: 'ai', panel: 'p2', scen: 'both', st: '예정',
      text: '전원선·통신선 측정기와 보호 회로 배치를 마무리한다.',
      why: '전원선 측정기 회로도가 끝나야 두 번째 검토 관문(R2, 회로도 점검)을 받을 수 있습니다.' },
    { day: 'd1215', owner: 'ai', panel: 'p1', scen: 'B', st: '가정',
      text: '[동시 발송 시] 근접장 프로브, 프리앰프, 콤 제너레이터의 회로도·배치도 같은 시기에 병행해야 한다.',
      why: '판넬 1도 12/17에 보내려면 설계를 이틀 안에 끝내야 합니다. 지금 부품 목록에는 프리앰프와 콤 제너레이터에 USB 제어 부품이 없어 새로 넣어야 합니다.' },
    { day: 'd1215', owner: 'vendor', panel: 'common', scen: 'both', st: '예정',
      text: '가견적 회신을 보낸다.',
      why: '12/16까지 견적을 모아야 업체 선정과 후불 발주가 가능합니다. [미검증]' },
    { day: 'd1216', owner: 'ai', panel: 'p2', scen: 'both', st: '예정',
      text: '2선 통신선 측정기(자동차·산업용 통신선인 CAN·RS-485용)를 설계한다.',
      why: SRC + ': 12/16에 USB 제어 보드, 2선 통신선 측정기, 교정 보드.' },
    { day: 'd1216', owner: 'ai', panel: 'p2', scen: 'A', st: '제안',
      text: 'USB 제어 보드 3개와 교정 보드(발룬·기준 보드)를 설계하고, 판넬 2로 옮겨 싣는다.',
      why: '[제안 · 미확정] 일정표는 이 보드들을 12/17에 보내라고 하지만, 지금 판넬 목록에서는 판넬 1(12월 말)에 있습니다. 판넬 2만 먼저 보내려면 재분할에서 판넬 2로 옮겨야 하고, 판넬 크기에 맞는지는 아직 모릅니다. [미검증]' },
    { day: 'd1216', owner: 'ai', panel: 'p1', scen: 'B', st: '가정',
      text: '[동시 발송 시] USB 제어 보드, 교정 보드, 프로브 교정 선로, 콤 제너레이터 배치를 끝내고 검토를 받는다.',
      why: '동시 발송이면 판넬 1의 모든 설계가 이날 저녁까지 끝나야 합니다. 어려우면 일정표에 적힌 대비책(판넬 2만 먼저)으로 돌아갑니다.' },
    { day: 'd1216', owner: 'minseo', panel: 'common', scen: 'both', st: '예정',
      text: '받은 가견적을 비교해 업체를 고르고 후불로 발주(주문)한다.',
      why: SRC + ': 12/14 주간 안에 후불 발주. 업체 선정 기준(가격, 납기, 후불 가능 여부)은 민서가 정합니다.' },
    { day: 'd1217', owner: 'minseo', panel: 'p2', scen: 'A', st: '제안',
      text: '판넬 2의 핵심 거버를 업체에 보낸다(판넬 1은 12월 말).',
      why: '[제안 · 미확정] 12/17 핵심 거버: 전원선 측정기, 2쌍용 통신선 측정기, 보호 회로, USB 제어 보드, 2선 통신선 측정기, 교정 보드. 보내기 전에 세 번째 검토 관문(R3)을 거칩니다. “판넬 1이 12/17에 준비 안 되면 판넬 2만 먼저 보낸다”는 대비책은 일정표에 이미 있고, 이를 기본 계획으로 삼을지는 민서가 정합니다.' },
    { day: 'd1217', owner: 'minseo', panel: 'common', scen: 'B', st: '가정',
      text: '[동시 발송 시] 판넬 1과 판넬 2의 거버를 함께 보낸다.',
      why: '모든 설계가 12/17에 끝났을 때만 가능한 방식입니다. 발송 전 점검(R3) 범위도 두 판 모두로 넓어집니다.' },
    { day: 'd1217', owner: 'vendor', panel: 'p2', scen: 'A', st: '제안',
      text: '판넬 2 거버를 받아 제작을 시작한다.',
      why: '[제안 · 미확정] 제작 기간은 견적서에 적힌 값을 따릅니다. [미검증]' },
    { day: 'd1217', owner: 'vendor', panel: 'common', scen: 'B', st: '가정',
      text: '[동시 발송 시] 두 판넬 거버를 받아 제작을 시작한다.',
      why: '주문은 한 번으로 끝나지만 두 판 모두 같은 날 설계가 끝나 있어야 합니다.' },
    { day: 'dlate', owner: 'ai', panel: 'p1', scen: 'A', st: '제안',
      text: '근접장 프로브, 프리앰프, 콤 제너레이터, 프로브 교정 선로의 설계를 마무리한다.',
      why: '[제안 · 미확정] 판넬 1은 12월 말에 보낸다는 제안에 따른 일정입니다. 프리앰프와 콤 제너레이터에는 USB 제어 부품을 새로 넣습니다(부품 조사 완료).' },
    { day: 'dlate', owner: 'minseo', panel: 'p1', scen: 'A', st: '제안',
      text: '판넬 1의 거버를 두 번째로 보낸다.',
      why: '[제안 · 미확정] ' + SRC + ': “12월 말: 프로브, 콤 제너레이터, 프로브 교정 선로 거버”.' },
    { day: 'dlate', owner: 'vendor', panel: 'p1', scen: 'A', st: '제안',
      text: '판넬 1 거버를 받아 제작을 시작한다.',
      why: '[제안 · 미확정] 두 번째 주문이므로 가격과 납기를 견적 때 따로 물어봐야 합니다. [미검증]' },
    { day: 'djan', owner: 'vendor', panel: 'common', scen: 'A', st: '제안',
      text: '완성 기판을 납품한다(판넬 2가 먼저, 판넬 1은 뒤).',
      why: '[제안 · 미확정] 1월 안에 받는 것이 목표입니다. 납품일은 업체 견적 전에는 모릅니다. [미검증]' },
    { day: 'djan', owner: 'vendor', panel: 'common', scen: 'B', st: '가정',
      text: '[동시 발송 시] 완성 기판 두 판을 한꺼번에 납품한다.',
      why: '1월 안에 받는 것이 목표입니다. 납품일은 업체 견적 전에는 모릅니다. [미검증]' },
    { day: 'djan', owner: 'minseo', panel: 'common', scen: 'both', st: '예정',
      text: '물건을 받아 사진으로 증빙을 남긴다(2027년 1월 안).',
      why: '납품 사진 증빙은 1월 안에 해야 합니다. 직접 납땜한 것도 인정됩니다.' },
    { day: 'djan', owner: 'minseo', panel: 'p2', scen: 'both', st: '예정',
      text: '전원선 측정기용 5 µH 코일을 직접 감는다(권선).',
      why: '공기심 코일은 손으로 감도록 되어 있습니다. 측정 지그로 2.5 µH ± 10 %, 자기 공진 120 MHz 이상인지 확인합니다(요구사항 S2).' },
    { day: 'djan', owner: 'minseo', panel: 'common', scen: 'both', st: '예정',
      text: '이미 가진 측정 장비 LibreVNA로 완성 보드를 검증한다.',
      why: '완성 보드가 요구사항 표의 “됐는지 확인하는 법”을 만족하는지 측정합니다.' },
    { day: 'djan', owner: 'ai', panel: 'common', scen: 'both', st: '예정',
      text: '측정 결과를 정리하고 기록한다.',
      why: '검증 결과를 문서에 남기는 일입니다.' }
  ];

  var GATES = [
    { id: 'R1', day: 'd1214', when: '12/14(월) 오전, 가견적 요청 전', what: '부품 목록 2판과 판넬 구성이 요구사항에 맞는지, 변경 지시가 빠짐없이 들어갔는지, 예산이 맞는지 점검합니다.' },
    { id: 'R2', day: 'd1215', when: '12/15 전후 [예정], 전원선 측정기 회로도가 끝난 뒤', what: '전원선 노이즈 측정기 회로도가 요구사항과 설계 숫자에 맞는지 점검합니다.' },
    { id: 'R3', day: 'd1216', when: '12/16 저녁 [예정], 12/17 발송 전', what: '판넬 2의 거버와 부품 목록, 설계 규칙 검사 결과, 요구사항을 빠짐없이 채웠는지 점검합니다.' },
    { id: 'R4', day: 'd1211', when: '아무 때나', what: '이 문서 페이지들이 규칙에 맞는지, 민서가 흐름을 따라갈 수 있는지 점검합니다.', anytime: true }
  ];

  var CUTS = [
    { name: '노이즈 주입 키트', note: '요구사항 범위 밖의 선택 품목이라 가장 먼저 뺍니다. 넣을지 말지도 아직 민서가 정하지 않았습니다.' },
    { name: '4쌍 통신선 측정기 (ISN T8, 랜선 4쌍용)', note: '첫 크레인 시험에는 2쌍용(T4)이면 충분하다는 검토 의견이 있습니다.' },
    { name: '콤 제너레이터', note: '측정 경로 자가 점검용입니다. 빼면 점검을 손으로 해야 합니다.' },
    { name: '프리앰프', note: '약한 신호를 키우는 증폭기입니다. 마지막까지 남기려는 순서입니다.' }
  ];

  var SCEN = {
    A: { btn: '판넬 2만 12/17 발송', tag: '⚑ [제안 · 미확정]', head: '판넬 2만 12/17 발송 ⚑ [제안 · 미확정]' },
    B: { btn: '판넬 1·2 동시 발송', tag: '△ [가정]', head: '판넬 1·2 동시 발송 △ [가정]' }
  };

  var CMP = [
    { k: '12/17에 보내는 것',
      A: '판넬 2: 전원선 측정기, 통신선 측정기(2쌍·4쌍용), 2선 통신선 측정기, 리미터, 보조 기판들. 일정표상 12/17 마감인 USB 제어 보드 3개와 교정 보드는 지금 판넬 1에 있어 판넬 2로 옮겨야 함 [미검증]',
      B: '판넬 1 + 판넬 2 전부 (지금 목록 기준 보드 이름 19종, 재분할 전)' },
    { k: '12/17까지 끝내야 할 설계',
      A: '판넬 2의 보드들 + 옮겨 올 USB 제어·교정 보드',
      B: '위 전부 + 근접장 프로브, 프리앰프, 콤 제너레이터, 프로브 교정 선로. 프리앰프·콤에는 USB 제어를 새로 넣어야 함' },
    { k: '발주 횟수', A: '2번 (12/17, 12월 말)', B: '1번 (12/17)' },
    { k: '받는 시기', A: '판넬 2가 먼저, 판넬 1은 뒤 (목표: 1월 중)', B: '한꺼번에 (목표: 1월 중)' },
    { k: '큰 위험',
      A: '판 두 장을 따로 주문하면 비용이 더 들 수 있음 [미검증]. 프로브·콤이 늦게 도착',
      B: '설계가 12/17까지 안 끝나면 모든 보드가 같이 늦어짐. 발송 전 점검(R3) 시간도 부족' },
    { k: '되돌리기',
      A: '판넬 1이 더 일찍 준비되면 앞당겨 보낼 수 있음',
      B: '준비 안 된 판넬을 빼고 판넬 2만 보내는 대비책으로 바꿀 수 있음' }
  ];
  var CMP_NOTE = {
    A: '⚑ [제안 · 미확정] 판넬 2만 먼저 보내는 방식은 AI의 제안입니다. 비용 차이와 업체의 최소 주문 조건은 견적을 받아 봐야 알 수 있습니다.',
    B: '△ [가정] 동시 발송은 12/17까지 모든 설계가 끝났을 때만 쓸 수 있는 선택지입니다. 지금 상태로는 가능한지 확인되지 않았습니다.'
  };

  var state = { scen: 'A', owner: 'all', panel: 'all', gates: true, selected: null };

  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function clear(n) { while (n.firstChild) n.removeChild(n.firstChild); }

  function makeSeg(container, options, current, onPick) {
    if (container.children.length === options.length) {
      for (var i = 0; i < options.length; i++) {
        container.children[i].setAttribute('aria-pressed', String(options[i].value === current));
      }
      return;
    }
    options.forEach(function (o) {
      var b = el('button', null, o.label);
      b.type = 'button';
      b.setAttribute('aria-pressed', String(o.value === current));
      b.addEventListener('click', function () { onPick(o.value); });
      container.appendChild(b);
    });
  }

  function inScen(ev) { return ev.scen === 'both' || ev.scen === state.scen; }
  function visible(ev) {
    if (!inScen(ev)) return false;
    if (state.owner !== 'all' && ev.owner !== state.owner) return false;
    if (state.panel !== 'all' && ev.panel !== state.panel) return false;
    return true;
  }

  function pickScen(v) { state.scen = v; renderAll(); }

  function renderControls() {
    makeSeg($('ctl-scen'), [
      { value: 'A', label: SCEN.A.btn + ' ' + SCEN.A.tag },
      { value: 'B', label: SCEN.B.btn + ' ' + SCEN.B.tag }
    ], state.scen, pickScen);
    makeSeg($('ctl-owner'), [
      { value: 'all', label: '전체' }, { value: 'minseo', label: SYMBOL.minseo + ' 민서' },
      { value: 'ai', label: SYMBOL.ai + ' 인공지능' }, { value: 'vendor', label: SYMBOL.vendor + ' 국내 제작 업체' }
    ], state.owner, function (v) { state.owner = v; renderAll(); });
    makeSeg($('ctl-panel'), [
      { value: 'all', label: '전체' }, { value: 'p2', label: '판넬 2' },
      { value: 'p1', label: '판넬 1' }, { value: 'common', label: '공통' }
    ], state.panel, function (v) { state.panel = v; renderAll(); });
  }

  function renderTimeline(focusId) {
    var host = $('timeline');
    clear(host);
    var head = el('div', 'tl-head');
    head.appendChild(el('div', null, '날짜'));
    ['minseo', 'ai', 'vendor'].forEach(function (o) {
      head.appendChild(el('div', null, SYMBOL[o] + ' ' + OWNERS[o]));
    });
    host.appendChild(head);

    var shown = 0, total = 0;
    EVENTS.forEach(function (ev) { if (inScen(ev)) total++; });

    DAYS.forEach(function (d) {
      var row = el('div', 'day');
      var lab = el('div', 'day-label', d.label);
      if (d.sub) lab.appendChild(el('small', null, d.sub));
      row.appendChild(lab);
      ['minseo', 'ai', 'vendor'].forEach(function (o) {
        var cell = el('div', 'cell');
        cell.appendChild(el('div', 'cell-head', SYMBOL[o] + ' ' + OWNERS[o]));
        var n = 0;
        EVENTS.forEach(function (ev, i) {
          if (ev.day !== d.id || ev.owner !== o || !visible(ev)) return;
          n++; shown++;
          cell.appendChild(makeCard(ev, i));
        });
        if (!n) cell.appendChild(el('div', 'none', '— 할 일 없음'));
        row.appendChild(cell);
      });
      if (state.gates) {
        var gs = GATES.filter(function (g) { return g.day === d.id; });
        if (gs.length) {
          var gr = el('div', 'gaterow');
          gs.forEach(function (g) {
            var s = el('span', 'gate');
            s.appendChild(el('b', null, '◈ ' + g.id));
            s.appendChild(document.createTextNode(' 검토 관문 · Claude 점검' + (g.anytime ? ' (아무 때나)' : '') + ' · ' + g.when));
            gr.appendChild(s);
          });
          row.appendChild(gr);
        }
      }
      host.appendChild(row);
    });

    $('count').textContent = '지금 보기: ' + SCEN[state.scen].head + ' · 카드 ' + shown + '개 표시 / 이 방식의 전체 ' + total + '개'
      + (shown === 0 ? ' (조건에 맞는 카드가 없습니다. 필터를 바꿔 보세요)' : '');

    if (focusId != null) {
      var f = host.querySelector('[data-id="' + focusId + '"]');
      if (f) f.focus();
    }
  }

  function makeCard(ev, id) {
    var b = el('button', 'card pn-' + ev.panel + ' st-' + ST[ev.st].cls);
    b.type = 'button';
    b.setAttribute('data-id', String(id));
    b.setAttribute('aria-pressed', String(state.selected === id));
    b.appendChild(el('span', 'who o-' + ev.owner, SYMBOL[ev.owner] + ' ' + OWNERS[ev.owner]));
    b.appendChild(document.createElement('br'));
    b.appendChild(document.createTextNode(ev.text));
    var tags = el('div', 'tags');
    tags.appendChild(el('span', 'tag', PANEL_TAG[ev.panel]));
    tags.appendChild(el('span', 'tag t-' + ST[ev.st].cls, ST[ev.st].label));
    b.appendChild(tags);
    b.addEventListener('click', function () {
      state.selected = (state.selected === id) ? null : id;
      renderTimeline(id); renderDetail();
    });
    return b;
  }

  function renderDetail() {
    var box = $('detailbox');
    clear(box);
    if (state.selected != null && !visible(EVENTS[state.selected])) state.selected = null;
    if (state.selected == null) {
      box.appendChild(el('p', null, '카드를 누르면 “왜 이 날인지”와 근거가 여기에 나옵니다.'));
      return;
    }
    var ev = EVENTS[state.selected];
    var day = DAYS.filter(function (d) { return d.id === ev.day; })[0];
    var p = el('p');
    p.appendChild(el('strong', null, day.label + ' · ' + SYMBOL[ev.owner] + ' ' + OWNERS[ev.owner] + ' · ' + PANEL_TAG[ev.panel] + ' · ' + ST[ev.st].label));
    box.appendChild(p);
    box.appendChild(el('p', null, ev.text));
    box.appendChild(el('p', 'caption', '이유와 근거: ' + ev.why));
  }

  function renderCompare() {
    makeSeg($('cmp-btns'), [
      { value: 'A', label: SCEN.A.btn + ' ' + SCEN.A.tag },
      { value: 'B', label: SCEN.B.btn + ' ' + SCEN.B.tag }
    ], state.scen, pickScen);
    var t = $('cmp-table');
    clear(t);
    var thead = el('thead'), hr = el('tr');
    hr.appendChild(el('th', null, '항목'));
    ['A', 'B'].forEach(function (s) {
      hr.appendChild(el('th', state.scen === s ? 'hl' : null, (state.scen === s ? '✓ 선택됨 · ' : '') + SCEN[s].head));
    });
    thead.appendChild(hr);
    t.appendChild(thead);
    var tb = el('tbody');
    CMP.forEach(function (r) {
      var tr = el('tr');
      tr.appendChild(el('th', null, r.k));
      ['A', 'B'].forEach(function (s) {
        tr.appendChild(el('td', state.scen === s ? 'hl' : null, r[s]));
      });
      tb.appendChild(tr);
    });
    t.appendChild(tb);
    $('cmp-note').textContent = CMP_NOTE[state.scen];
  }

  function renderBudget() {
    var host = $('budget');
    clear(host);
    var MAX = 480;
    function pct(v) { return (v / MAX * 100) + '%'; }
    host.appendChild(el('div', 'axis'));
    var band = el('div', 'band');
    band.style.left = pct(263);
    band.style.width = ((438 - 263) / MAX * 100) + '%';
    host.appendChild(band);
    var bl = el('div', 'bandlabel', '[추정] 변경 전 범위 263~438만 원');
    bl.style.left = pct(263);
    host.appendChild(bl);
    [[350, 'm-mid', '중간 350'], [370, 'm-target', '목표 370 ▼'], [400, 'm-cap', '▼ 상한 400']].forEach(function (m) {
      var d = el('div', 'mark ' + m[1], m[2]);
      d.style.left = pct(m[0]);
      host.appendChild(d);
    });
    [0, 100, 200, 300, 400].forEach(function (v) {
      var t = el('div', 'tick', v + '만');
      t.style.left = pct(v);
      host.appendChild(t);
    });
  }

  function renderCuts() {
    var ol = $('cuts');
    clear(ol);
    CUTS.forEach(function (c) {
      var li = el('li');
      li.appendChild(el('strong', null, c.name));
      li.appendChild(el('small', null, c.note));
      ol.appendChild(li);
    });
  }

  function renderGatesList() {
    var host = $('gates-list');
    clear(host);
    GATES.forEach(function (g) {
      var c = el('div', 'gate-card');
      c.appendChild(el('b', null, '◈ ' + g.id));
      c.appendChild(el('small', null, g.when));
      c.appendChild(el('span', null, g.what));
      host.appendChild(c);
    });
  }

  function renderAll() {
    renderControls();
    renderTimeline();
    renderDetail();
    renderCompare();
  }

  $('ctl-gates').addEventListener('change', function (e) {
    state.gates = e.target.checked;
    renderTimeline();
  });

  renderAll();
  renderBudget();
  renderCuts();
  renderGatesList();
})();
