/*
 * app.js — EMC 벤치 3D 안내서 화면 엔진 (D4-A)
 * 고전 <script>. fetch/모듈/CDN 없음. file:// 더블클릭으로 열립니다.
 *
 * 데이터 계약:
 *  window.GUIDE3D_PRODUCTS[] : { id, name, shortName, status, sizeMm, panelNote, specIds, summary,
 *                               kicadModel:{source, glbPath, note}, defaultCamera:{pos,target},
 *                               blocks:[{id,name,role,camera:{pos,target}}], build(THREE, PARTS) -> {group, highlightMap} }
 *  window.GUIDE3D_SCENES[]   : { id, name, status, specIds, summary, defaultCamera,
 *                               steps:[{step,title,desc,highlightIds:[...], camera?:{pos,target}}], build(...) }
 *  window.GUIDE3D_SCHEMATICS : { [blockId]: "<svg ...>" | { title, svg } }
 *  window.GUIDE3D_MODELS     : { [productId]: { format:"glb-base64", data:"...", unitScale?, partMap? } }  (KiCad 3D 교체용)
 */
(function () {
  'use strict';
  var doc = document;
  function $(s, r) { return (r || doc).querySelector(s); }
  function el(tag, cls, text) { var e = doc.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }

  var panel2 = (window.GUIDE3D_BOARD_STATUS || {}).panel2;
  if (panel2) {
    $('#panel-package-status').textContent = '판넬 2 합판 패키지 · ' + panel2.status;
    $('#panel-package-items').textContent = panel2.items;
  }

  var THREE = window.THREE;
  var PARTS = window.GUIDE3D_PARTS;
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var rootCss = getComputedStyle(doc.documentElement);
  function token(name, fb) { var v = rootCss.getPropertyValue(name).trim(); return v || fb; }
  var COL = {
    accent: token('--sc-accent', '#197d71'), focus: token('--sc-focus', '#cf752d'), tx: token('--sc-tx', '#66d9c0'),
    stage: token('--sc-stage', '#172e33'), rx: token('--sc-rx', '#edaa65')
  };

  /* ------------------------------------------------------------------ */
  /* 제품·장면 목록 (판넬 2 실물 7종 + 설계 전 3종 = 총 10종)                  */
  /* ------------------------------------------------------------------ */
  var ROADMAP_PRODUCTS = [
    { id: 'lisn', aliases: ['lisn', 'lisn-main'], name: '전원선 노이즈 측정기 (선로 임피던스 안정화 회로망, LISN)', shortName: '전원선 측정기', sizeMm: '175 × 125 mm', specIds: 'L1–L6', panelNote: '판넬 2 (2층 · 외주 실장 · M3 스페이서 15 mm)', boards: [{ label: 'LISN MAIN 175×125', w: 175, d: 125 }], summary: '직류 전원선에 실린 잡음을 일정한 조건에서 꺼내 측정 장비로 보내는 보드입니다.' },
    { id: 'isn-t8', aliases: ['isn-t8', 'isnt8', 'isn_t8', 'isn'], name: '통합 이더넷 임피던스 안정화 회로망 (4쌍·2쌍 모드 전환)', shortName: '통합 이더넷 측정기', sizeMm: '145 × 100 mm', specIds: 'I1–I4, I6', panelNote: '판넬 2 (2층 · 4쌍/2쌍 1장 통합 · M3 스페이서 15 mm)', boards: [{ label: 'ISN T8 4P/2P 145×100', w: 145, d: 100 }], summary: '1기가비트 이더넷(선 4쌍)과 100메가비트 이더넷(선 2쌍 · 크레인용)을 보드 1장에서 PC 제어로 전환해 공통모드 잡음을 측정합니다. 전원이 꺼진 기본 상태는 2쌍 모드입니다.' },
    { id: 'bms-isn', aliases: ['bms-isn', 'isn-2wire', 'bmsisn'], name: '2선 통신선 측정기 (산업용 직렬 통신용 · BMS_ISN)', shortName: '2선 통신선 측정기', sizeMm: '80 × 55 mm', specIds: 'I4, I5', panelNote: '판넬 2 (2층 · 외주 실장 · M3 스페이서 15 mm)', boards: [{ label: 'BMS_ISN 80×55', w: 80, d: 55 }], summary: '배터리 관리 장치에서 쓰는 산업용 2선 직렬 통신(CAN·RS-485)에 실린 잡음을 측정하는 보드입니다.' },
    { id: 'limiter', aliases: ['limiter', 'limiter2'], name: '외장 리미터 (순간 과전압 보호 보드 · Limiter2)', shortName: '외장 리미터', sizeMm: '38 × 55 mm × 2장', specIds: 'S1', panelNote: '판넬 2 (2층 · 베어 기판 + 직접 납땜 · M3 스페이서 15 mm)', boards: [{ label: 'LIMITER 1', w: 38, d: 55 }, { label: 'LIMITER 2', w: 38, d: 55 }], summary: '갑자기 큰 전압이 들어와도 측정 장비 입력이 망가지지 않게 막아 주는 보호 보드입니다.' },
    { id: 'iec100', aliases: ['iec100', 'iec100-term', 'iec100term'], name: '감쇠기 포함 IEC100 보드 (20 dB ×2 감쇠기 · 종단 통합)', shortName: 'IEC100·감쇠기 보드', sizeMm: '65 × 100 mm', specIds: 'S1, I4, S3', panelNote: '판넬 2 (2층 · 베어 기판 + 직접 납땜 · M3 스페이서 15 mm)', boards: [{ label: 'IEC100_Term 65×100', w: 65, d: 100 }], summary: '초기 안전 확인용 20 dB 2 W 감쇠기 2구간(직렬 40 dB)과 50 Ω 4 W 더미, IEC 100 Ω 종단, 250 V 직류 차단기를 한 보드에 모았습니다.' },
    { id: 'coil-jig', aliases: ['coil-jig', 'coiljig'], name: '코일 측정 지그 (공심 코일 유도 용량 확인 · CoilJig)', shortName: '코일 측정 지그', sizeMm: '75 × 40 mm', specIds: 'S2', panelNote: '판넬 2 (2층 · 베어 기판 + 직접 납땜 · M3 스페이서 15 mm)', boards: [{ label: 'COIL JIG 75×40', w: 75, d: 40 }], summary: '전원선 측정기에 들어갈 공심 코일의 인덕턴스(코일 유도 용량)와 공진 주파수를 직접 재는 받침 보드입니다.' },
    { id: 'balun-cal', aliases: ['balun-cal', 'balun'], name: '발룬·교정 보드 (L-패드·OSL 실물 + 발룬·SOLT 예정)', shortName: '발룬·교정 보드', sizeMm: '45×60 + 90×55 (판넬 2) / 80×55 ×2 (판넬 1)', specIds: 'L2, I4, S3', panelNote: '판넬 2 지그 2종 KiCad 실물 · 판넬 1 발룬/SOLT 설계 전', boards: [{ label: 'L-PAD 45×60', w: 45, d: 60 }, { label: 'OSL STAR 90×55', w: 90, d: 55 }], summary: '150↔50 Ω 변환 L-패드, 바나나·랜 OSL 기준면 및 스타 분배기(판넬 2 KiCad 실물)와 1:2 발룬·100 Ω 교정 보드(판넬 1 예정)입니다.' },
    { id: 'ctrl', aliases: ['ctrl', 'ctrl-common', 'ctrl1', 'ctrl2'], name: '공통 USB 제어 보드 (CTRL_1 · CTRL_2 · 16핀 헤더)', shortName: 'USB 제어 보드', sizeMm: '60 × 45 mm × 2장', specIds: 'U1–U4', panelNote: '판넬 2 (2층 · 외주 실장 · 16핀 제어 헤더)', boards: [{ label: 'CTRL_1 60×45', w: 60, d: 45 }, { label: 'CTRL_2 60×45', w: 60, d: 45 }], summary: '측정용 PC와 USB-C로 연결해 전원선 측정기(LISN)와 이더넷 측정기(ISN_T8)의 릴레이와 센서를 원격 제어하는 공통 2층 보드입니다.' },
    { id: 'probe-preamp', aliases: ['probe-preamp', 'probes', 'near-field'], name: '근접장 프로브 4종 + 신호 증폭기(프리앰프)', shortName: '근접장 프로브·증폭기', sizeMm: '115 × 72 mm (프로브 4종) / 90 × 60 mm (증폭기)', specIds: 'P1–P5', panelNote: '판넬 1 (4층 구리 1 oz · 12월 말 발송)', boards: [{ label: 'H20', w: 24, d: 115 }, { label: 'H10', w: 16, d: 115 }, { label: 'H05', w: 12, d: 115 }, { label: 'E', w: 11, d: 115 }, { label: 'PREAMP 90×60', w: 90, d: 60 }], summary: '보드 위를 훑어 잡음이 나오는 위치를 찾는 자기장·전기장 탐침과, 약한 신호를 키우는 증폭기입니다.' },
    { id: 'comb', aliases: ['comb', 'comb-gen'], name: '콤 제너레이터 (일정 간격 기준 신호원)', shortName: '콤 제너레이터', sizeMm: '75 × 55 mm', specIds: 'C1–C4, U1–U4', panelNote: '판넬 1 (4층 구리 1 oz · 12월 말 발송)', boards: [{ label: 'COMB 75×55', w: 75, d: 55 }], summary: '일정한 간격의 주파수를 내보내 측정 장비가 제대로 동작하는지 스스로 점검하게 해 주는 신호원입니다.' }
  ];
  var ROADMAP_SCENES = [
    { id: 'scene-lisn-safety', aliases: ['scene-lisn-safety'], name: '처음 연결 시 감쇠기 안전 확인 (전원선 40 dB)', previewProduct: 'lisn', specIds: 'L1, L5, S1', summary: '처음 연결할 때만 20 dB 감쇠기 두 개(합계 40 dB)를 거쳐 순간 과전압이 분석기(LibreVNA) 입력 한도(−5 dBm) 아래인지 확인하는 순서입니다. 외장 리미터는 겹쳐 쓰지 않습니다.' },
    { id: 'scene-lisn-normal', aliases: ['scene-lisn-normal'], name: 'LISN 센서 단품 시험 (평소 직결 측정)', previewProduct: 'lisn', specIds: 'L1–L6', summary: '안전 확인을 마친 뒤 평소 측정에서는 전원선 측정기(LISN) 출력 단자에서 분석기(LibreVNA)로 50 Ω 동축 케이블 1개로 직결하고, 측정용 PC 1대가 분석기와 제어 보드를 USB 2가닥으로 함께 제어합니다.' },
    { id: 'scene-isn', aliases: ['scene-isn', 'scene-isn-t8', 'scene-isnt8'], name: '크레인 시스템 시험 (통합 이더넷 2쌍 · 이중 PC)', previewProduct: 'isn-t8', specIds: 'I1–I4, I6, S1', summary: '크레인 센서와 크레인 제어반 PC 사이 100메가 이더넷 선에 통합 측정기(ISN_T8)를 2쌍 모드로 끼우고, 측정용 데스크톱 PC 1대가 USB 2가닥으로 분석기와 제어 보드를 함께 제어하며 잡음을 잽니다.' },
    { id: 'scene-probe', aliases: ['scene-probe'], name: '근접장 프로브로 위치 찾기', previewProduct: 'probe-preamp', specIds: 'P1–P5', summary: '근접장 탐침(프로브)으로 보드 위를 천천히 훑어 잡음이 가장 센 위치를 찾는 순서입니다.' },
    { id: 'scene-comb', aliases: ['scene-comb'], name: '콤 제너레이터로 자가 점검', previewProduct: 'comb', specIds: 'C1–C4', summary: '측정 전에 일정 간격 기준 신호원(콤 제너레이터)으로 분석기와 케이블 경로가 정상인지 확인하는 순서입니다.' },
    { id: 'scene-coil', aliases: ['scene-coil'], name: '코일 측정 지그로 인덕턴스 확인', previewProduct: 'coil-jig', specIds: 'S2', summary: '지그를 교정한 뒤 공심 코일을 올려 2.25–2.75 µH 범위인지 확인하는 순서입니다.' },
    { id: 'scene-balun', aliases: ['scene-balun'], name: '발룬으로 통신선 측정기 검증', previewProduct: 'balun-cal', specIds: 'S3', summary: '차동 변환 보드(발룬)와 교정 보드로 이더넷 통신선 측정기의 특성을 확인하는 순서입니다.' }
  ];

  function normId(s) { return String(s || '').toLowerCase().replace(/[^a-z0-9]/g, ''); }
  function mergeList(roadmap, registered) {
    var used = [];
    var list = roadmap.map(function (r) {
      var keys = r.aliases.map(normId);
      var reg = null;
      (registered || []).forEach(function (p) { if (!reg && p && keys.indexOf(normId(p.id)) >= 0 && used.indexOf(p) < 0) reg = p; });
      if (reg) { used.push(reg); return { def: r, data: reg, ready: typeof reg.build === 'function' && reg.status !== 'planned' }; }
      return { def: r, data: null, ready: false };
    });
    (registered || []).forEach(function (p) { if (p && used.indexOf(p) < 0) list.push({ def: { id: p.id, name: p.name, shortName: p.shortName || p.name, sizeMm: p.sizeMm || '', specIds: p.specIds || '', summary: p.summary || '' }, data: p, ready: typeof p.build === 'function' }); });
    return list;
  }

  /* ------------------------------------------------------------------ */
  /* 보드 진행 상태·모델 구분 도우미 (board-status.js 연동)                    */
  /* ------------------------------------------------------------------ */
  var STATUS_META = {
    '설계 전':        { cls: 'st-pre',    pillCls: 'is-pre',    sym: '○' },
    '회로도':         { cls: 'st-sch',    pillCls: 'is-pre',    sym: '◐' },
    '배치 완료':      { cls: 'st-placed', pillCls: 'is-placed', sym: '●' },
    '재작업 중':      { cls: 'st-rework', pillCls: 'is-rework', sym: '↻' },
    'Claude 검토 통과': { cls: 'st-passed', pillCls: 'is-passed', sym: '✓' }
  };

  function getBoardStatus(id) {
    var store = window.GUIDE3D_BOARD_STATUS || {};
    var boards = store.boards || {};
    var entry = boards[id] || { status: '설계 전', modelKind: 'example', note: '' };
    var labels = store.modelLabels || { kicad: 'KiCad 실물', example: '형태 예시' };
    var meta = STATUS_META[entry.status] || STATUS_META['설계 전'];
    return {
      status: entry.status || '설계 전',
      modelKind: entry.modelKind === 'kicad' ? 'kicad' : 'example',
      modelLabel: labels[entry.modelKind === 'kicad' ? 'kicad' : 'example'] || (entry.modelKind === 'kicad' ? 'KiCad 실물' : '형태 예시'),
      note: entry.note || '',
      cls: meta.cls,
      pillCls: meta.pillCls,
      sym: meta.sym
    };
  }

  function hasDualView(productId) {
    var cfg = window.GUIDE3D_KICAD_CONFIGS && window.GUIDE3D_KICAD_CONFIGS[productId];
    return !!(cfg && window.GUIDE3D_GLB && window.GUIDE3D_GLB.hasModel(cfg.glbId));
  }

  /* ------------------------------------------------------------------ */
  /* 화면 요소                                                             */
  /* ------------------------------------------------------------------ */
  var ui = {
    tabs: [$('#tab-product'), $('#tab-scene')],
    productPicker: $('#product-picker'), scenePicker: $('#scene-picker'),
    sensorSwitch: $('#sensor-switch'), btnSensorDetailed: $('#btn-sensor-detailed'),
    btnSensorGeneric: $('#btn-sensor-generic'), sensorHint: $('#sensor-hint'),
    stageHead: $('#stage-head'), stageModelPill: $('#stage-model-pill'),
    stageStatusPill: $('#stage-status-pill'), stageReworkPill: $('#stage-rework-pill'),
    btnModelToggle: $('#btn-model-toggle'),
    cue: $('#reading-cue'), stage: $('#stage'), stageMsg: $('#stage-msg'),
    btnReset: $('#btn-reset'), btnBottom: $('#btn-bottom'), btnIsolate: $('#btn-isolate'),
    partSelect: $('#part-select'), blockBar: $('#block-bar'), stepBar: $('#step-bar'),
    badge: $('#model-badge'),
    sumTitle: $('#sum-title'), sumStatus: $('#sum-status'), sumBadges: $('#sum-badges'), sumStatusNote: $('#sum-status-note'),
    sumFacts: $('#sum-facts'), sumText: $('#sum-text'),
    insp: $('#inspector'), inspHead: $('#insp-head'), inspName: $('#insp-name'), inspRole: $('#insp-role'), inspCaution: $('#insp-caution'), inspBlock: $('#insp-block'),
    blockCard: $('#block-card'), blockName: $('#block-name'), blockRole: $('#block-role'), schem: $('#schem'),
    stepCard: $('#step-card'), stepNo: $('#step-no'), stepTitle: $('#step-title'), stepDesc: $('#step-desc'), stepChips: $('#step-chips'),
    note: $('#view-note')
  };

  var hasSensorLib = !!(window.GUIDE3D_SENSOR && typeof window.GUIDE3D_SENSOR.createDetailedSensor === 'function' && typeof window.GUIDE3D_SENSOR.createGenericSensor === 'function');
  var initialSensorMode = hasSensorLib ? (window.GUIDE3D_SENSOR_MODE === 'generic' ? 'generic' : 'detailed') : 'generic';
  window.GUIDE3D_SENSOR_MODE = initialSensorMode;

  var state = {
    mode: 'product', products: [], scenes: [], current: null, kind: 'product',
    hoverOwner: null, selectedOwner: null, blockId: null, stepIndex: -1,
    isolate: false, bottom: false, sensorMode: initialSensorMode,
    preferExample: false, lastSource: '', lastGlbMeshCount: 0
  };

  /* ------------------------------------------------------------------ */
  /* 3D 엔진                                                               */
  /* ------------------------------------------------------------------ */
  var V = { ok: false, renderer: null, scene: null, camera: null, controls: null, root: null, meshes: [], owners: {}, highlightMap: {}, tween: null, pulse: [], raf: 0, model: null };

  function stageMessage(html, isError) {
    ui.stageMsg.innerHTML = html;
    ui.stageMsg.hidden = !html;
    ui.stageMsg.classList.toggle('is-error', !!isError);
  }

  function webglAvailable() {
    try { var c = doc.createElement('canvas'); return !!(window.WebGLRenderingContext && (c.getContext('webgl2') || c.getContext('webgl') || c.getContext('experimental-webgl'))); }
    catch (e) { return false; }
  }

  function initViewer() {
    if (!THREE || !PARTS || !THREE.OrbitControls) {
      stageMessage('<strong>3D 그림을 그릴 도구를 불러오지 못했습니다.</strong><br>페이지 폴더의 <code>vendor/</code> 와 <code>parts-lib.js</code> 파일이 함께 있는지 확인해 주세요.', true);
      return false;
    }
    if (!webglAvailable()) {
      stageMessage('<strong>이 브라우저에서는 3D 그림(WebGL)을 쓸 수 없습니다.</strong><br>최신 크롬·엣지·파이어폭스에서 다시 열거나, 그래픽 가속을 켜 주세요. 아래 설명과 회로도는 그대로 읽을 수 있습니다.', true);
      return false;
    }
    var r;
    try { r = new THREE.WebGLRenderer({ antialias: true }); }
    catch (e) { stageMessage('<strong>3D 그림을 시작하지 못했습니다.</strong><br>그래픽 드라이버나 브라우저 설정을 확인해 주세요.', true); return false; }
    r.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    r.outputEncoding = THREE.sRGBEncoding;
    r.toneMapping = THREE.ACESFilmicToneMapping;
    r.toneMappingExposure = 1.02;
    r.shadowMap.enabled = true;
    r.shadowMap.type = THREE.PCFSoftShadowMap;
    r.domElement.setAttribute('aria-hidden', 'true');
    ui.stage.insertBefore(r.domElement, ui.stage.firstChild);
    V.renderer = r;

    var scene = new THREE.Scene();
    scene.background = new THREE.Color(COL.stage);
    scene.environment = buildEnvironment(r);
    V.scene = scene;

    var cam = new THREE.PerspectiveCamera(38, 1, 0.1, 400);
    cam.position.set(14, 15, 20);
    V.camera = cam;

    scene.add(new THREE.HemisphereLight(0xf0f8f5, 0x223338, 0.58));
    var sun = new THREE.DirectionalLight(0xffffff, 1.38);
    sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02;
    scene.add(sun); scene.add(sun.target); V.sun = sun;
    var fill = new THREE.DirectionalLight(0xcbeeff, 0.48); fill.position.set(-14, 11, -10); scene.add(fill);
    var under = new THREE.DirectionalLight(0xffe2c4, 0.0); under.position.set(4, -12, 6); scene.add(under); V.under = under;

    var ctl = new THREE.OrbitControls(cam, r.domElement);
    ctl.enableDamping = true; ctl.dampingFactor = 0.09;
    ctl.screenSpacePanning = true;
    ctl.minDistance = 1.5; ctl.maxDistance = 140;
    ctl.maxPolarAngle = Math.PI * 0.495;
    ctl.addEventListener('start', function () { V.tween = null; });
    if (ctl.listenToKeyEvents) ctl.listenToKeyEvents(ui.stage);
    V.controls = ctl;

    var ro = window.ResizeObserver ? new ResizeObserver(resize) : null;
    if (ro) ro.observe(ui.stage); else window.addEventListener('resize', resize);
    resize();
    bindPointer();
    V.ok = true;
    loop();
    return true;
  }

  // 금속이 금속답게 보이도록 작은 스튜디오 환경광을 즉석에서 만든다 (외부 파일 없음)
  function buildEnvironment(renderer) {
    try {
      var pm = new THREE.PMREMGenerator(renderer);
      var s = new THREE.Scene();
      var geo = new THREE.SphereGeometry(50, 32, 16);
      var pos = geo.attributes.position, cols = [];
      var top = new THREE.Color(0.62, 0.66, 0.68), mid = new THREE.Color(0.3, 0.34, 0.35), bot = new THREE.Color(0.05, 0.06, 0.07);
      for (var i = 0; i < pos.count; i++) {
        var y = pos.getY(i) / 50, c = new THREE.Color();
        if (y > 0) c.copy(mid).lerp(top, y); else c.copy(mid).lerp(bot, -y);
        cols.push(c.r, c.g, c.b);
      }
      geo.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
      s.add(new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
      function panel(w, h, x, y, z, k) {
        var m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(k, k, k), side: THREE.DoubleSide }));
        m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m);
      }
      panel(40, 14, 0, 42, 6, 2.0); panel(16, 26, 40, 14, 10, 1.1); panel(16, 26, -40, 12, -8, 0.7); panel(30, 8, 0, 10, -42, 0.8);
      var tex = pm.fromScene(s, 0.03).texture;
      pm.dispose();
      return tex;
    } catch (e) { return null; }
  }

  function resize() {
    if (!V.renderer) return;
    var w = ui.stage.clientWidth || 600, h = ui.stage.clientHeight || 420;
    V.renderer.setSize(w, h, false);
    V.renderer.domElement.style.width = '100%'; V.renderer.domElement.style.height = '100%';
    V.camera.aspect = w / h; V.camera.updateProjectionMatrix();
  }

  function loop() {
    V.raf = requestAnimationFrame(loop);
    var now = performance.now();
    if (V.tween) {
      var t = V.tween, k = clamp((now - t.start) / t.dur, 0, 1);
      var e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
      V.camera.position.lerpVectors(t.p0, t.p1, e);
      V.controls.target.lerpVectors(t.t0, t.t1, e);
      if (k >= 1) V.tween = null;
    }
    if (V.pulse.length) {
      var p = reduceMotion ? 0.45 : 0.22 + 0.33 * (0.5 + 0.5 * Math.sin(now / 260));
      for (var i = 0; i < V.pulse.length; i++) {
        var mats = V.pulse[i].mats;
        for (var j = 0; j < mats.length; j++) if (mats[j].emissive) mats[j].emissiveIntensity = p;
      }
    }
    V.controls.update();
    V.renderer.render(V.scene, V.camera);
  }

  function v3(a) { return Array.isArray(a) ? new THREE.Vector3(a[0], a[1], a[2]) : (a && a.isVector3 ? a.clone() : new THREE.Vector3(a.x, a.y, a.z)); }

  function flyTo(pos, target, ms) {
    if (!V.ok) return;
    var p1 = v3(pos), t1 = v3(target);
    if (reduceMotion || ms === 0) { V.camera.position.copy(p1); V.controls.target.copy(t1); V.tween = null; return; }
    V.tween = { p0: V.camera.position.clone(), t0: V.controls.target.clone(), p1: p1, t1: t1, start: performance.now(), dur: ms || 850 };
  }

  function boxOfMeshes(list) {
    var box = new THREE.Box3(), tmp = new THREE.Box3(), any = false;
    list.forEach(function (m) {
      if (!m.geometry) return;
      if (!m.geometry.boundingBox) m.geometry.computeBoundingBox();
      tmp.copy(m.geometry.boundingBox).applyMatrix4(m.matrixWorld);
      if (!any) { box.copy(tmp); any = true; } else box.union(tmp);
    });
    return any ? box : null;
  }

  function frameCamera(list, dir, pad) {
    if (V.root) V.root.updateMatrixWorld(true);
    var box = boxOfMeshes(list);
    if (!box) return null;
    var c = box.getCenter(new THREE.Vector3()), size = box.getSize(new THREE.Vector3());
    var radius = Math.max(0.6, size.length() / 2);
    var fov = V.camera.fov * Math.PI / 180, aspect = Math.max(0.5, V.camera.aspect);
    var fit = radius / Math.sin(fov / 2) / Math.min(1, aspect) * (pad || 1.05);
    var d = (dir ? v3(dir) : new THREE.Vector3(0.45, 0.78, 0.95)).normalize();
    return { pos: c.clone().add(d.multiplyScalar(fit)), target: c };
  }

  function bindPointer() {
    var cvs = V.renderer.domElement, ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
    var down = null, pending = null;
    function pick(ev) {
      var r = cvs.getBoundingClientRect();
      ndc.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(ndc, V.camera);
      var hits = ray.intersectObjects(V.meshes, false);
      for (var i = 0; i < hits.length; i++) {
        var m = hits[i].object;
        if (!visibleChain(m)) continue;
        if (m.userData.isBlockZone && !m.userData._owner) continue;
        if (state.bottom && m.userData.isPlate) continue;
        return m;
      }
      return null;
    }
    cvs.addEventListener('pointermove', function (ev) {
      if (ev.pointerType === 'touch') return;
      if (down && (Math.abs(ev.clientX - down.x) + Math.abs(ev.clientY - down.y) > 4)) return; // 드래그 중
      pending = ev;
      if (pick.busy) return;
      pick.busy = true;
      requestAnimationFrame(function () {
        pick.busy = false;
        if (!pending || !V.root) return;
        var m = pick(pending); pending = null;
        setHover(m ? m.userData._owner : null);
      });
    });
    cvs.addEventListener('pointerleave', function () { setHover(null); });
    cvs.addEventListener('pointerdown', function (ev) { down = { x: ev.clientX, y: ev.clientY, t: performance.now() }; });
    cvs.addEventListener('pointerup', function (ev) {
      if (!down) return;
      var moved = Math.abs(ev.clientX - down.x) + Math.abs(ev.clientY - down.y), dt = performance.now() - down.t;
      down = null;
      if (moved > 6 || dt > 700 || !V.root) return;
      var m = pick(ev);
      onPartClick(m ? m.userData._owner : null);
    });
  }

  function visibleChain(o) { while (o) { if (!o.visible) return false; o = o.parent; } return true; }

  /* ------------------------------------------------------------------ */
  /* 모델 적재 · 정리                                                        */
  /* ------------------------------------------------------------------ */
  function disposeRoot() {
    if (!V.root) return;
    V.scene.remove(V.root);
    V.root.traverse(function (o) {
      if (!o.isMesh) return;
      if (o.geometry) o.geometry.dispose();
      (Array.isArray(o.material) ? o.material : [o.material]).forEach(function (m) {
        if (!m) return;
        if (m.map && m.map.userData && m.map.userData.disposable) m.map.dispose();
        m.dispose();
      });
    });
    V.root = null; V.meshes = []; V.owners = {}; V.highlightMap = {}; V.pulse = [];
  }

  function resolveOwner(mesh) {
    var pid = mesh.userData.partOwnerId, info = mesh.userData.partInfo, o = mesh;
    if (pid) { while (o) { if (o.uuid === pid) return o; o = o.parent; } }
    var best = null; o = mesh;
    while (o) {
      var pi = o.userData && o.userData.partInfo;
      if (pi) { if (!info) { info = pi; best = o; } else if (pi.id === info.id) best = o; else if (best) break; }
      o = o.parent;
    }
    return best;
  }

  function installModel(result) {
    disposeRoot();
    var group = result.group;
    V.root = group; V.highlightMap = result.highlightMap || {};
    V.scene.add(group);
    group.updateMatrixWorld(true);
    var owners = {};
    var glbCount = 0;
    group.traverse(function (o) {
      if (!o.isMesh) return;
      if (o.userData.isGlbMesh) glbCount++;
      var mats = Array.isArray(o.material) ? o.material : [o.material];
      var cl = mats.map(function (m) {
        var c = m.clone();
        if (c.isMeshStandardMaterial && c.envMapIntensity === 1) c.envMapIntensity = c.metalness > 0.5 ? 1.0 : 0.45;
        c.userData._orig = { opacity: m.opacity, transparent: m.transparent, depthWrite: m.depthWrite, emissive: m.emissive ? m.emissive.clone() : null, emissiveIntensity: m.emissiveIntensity };
        return c;
      });
      o.material = Array.isArray(o.material) ? cl : cl[0];
      o.userData._mats = cl;
      o.castShadow = !o.userData.isPlate && !o.userData.isBlockZone && !o.userData.isGroundPlane;
      o.receiveShadow = !o.userData.isGroundPlane;
      var ow = resolveOwner(o);
      if (ow) {
        o.userData._owner = ow.uuid;
        if (!owners[ow.uuid]) owners[ow.uuid] = { obj: ow, info: ow.userData.partInfo || o.userData.partInfo, meshes: [] };
        owners[ow.uuid].meshes.push(o);
      } else o.userData._owner = null;
      V.meshes.push(o);
    });
    V.owners = owners;
    state.lastSource = result.source || '';
    state.lastGlbMeshCount = result.glbMeshCount || glbCount;
    fitShadow();
    fillPartSelect();
  }

  function fitShadow() {
    var box = new THREE.Box3().setFromObject(V.root);
    if (box.isEmpty()) return;
    var c = box.getCenter(new THREE.Vector3()), r = box.getSize(new THREE.Vector3()).length() / 2 + 1;
    V.sun.position.set(c.x + r * 0.45, c.y + r * 1.1, c.z + r * 0.6);
    V.sun.target.position.copy(c);
    var sc = V.sun.shadow.camera;
    sc.left = -r; sc.right = r; sc.top = r; sc.bottom = -r; sc.near = 0.5; sc.far = r * 4;
    sc.updateProjectionMatrix();
    V.bounds = { center: c, radius: r };
  }

  function normalizeBuild(r) {
    if (!r) throw new Error('build() 결과가 비었습니다');
    if (r.isObject3D) return { group: r, highlightMap: {} };
    if (!r.group || !r.group.isObject3D) throw new Error('build() 가 { group, highlightMap } 를 돌려주지 않았습니다');
    return { group: r.group, highlightMap: r.highlightMap || {} };
  }

  function b64ToBuffer(b64) {
    var bin = atob(String(b64).replace(/^data:[^,]*,/, '')), len = bin.length, out = new Uint8Array(len);
    for (var i = 0; i < len; i++) out[i] = bin.charCodeAt(i);
    return out.buffer;
  }

  // KiCad 에서 내보낸 3D(glTF) 장면을 기준판 위에 올리고, 참조 번호로 이름표를 붙인다.
  function wrapKicadScene(product, scene, entry) {
    var g = new THREE.Group(), hm = {};
    var model = new THREE.Group(); model.add(scene);
    model.scale.setScalar(entry.unitScale || 100); // KiCad glb 는 미터 단위 → 1 단위 = 10 mm
    g.add(model);
    model.updateMatrixWorld(true);
    var box = new THREE.Box3().setFromObject(model), c = box.getCenter(new THREE.Vector3());
    model.position.set(-c.x, (entry.boardBottomY == null ? 0.8 : entry.boardBottomY) - box.min.y, -c.z);
    var size = box.getSize(new THREE.Vector3());
    var plate = PARTS.createReferencePlate(size.x * 10 + 80, size.z * 10 + 70);
    g.add(plate); hm['reference-plate'] = plate;
    var pm = entry.partMap || {};
    scene.traverse(function (n) {
      var key = n.name && Object.keys(pm).filter(function (k) { return n.name === k || n.name.indexOf(k + '_') === 0 || n.name.indexOf(k + ' ') === 0; })[0];
      if (key) { PARTS.tagPart(n, pm[key]); hm[pm[key].id] = n; }
    });
    return { group: g, highlightMap: hm };
  }

  function buildProcedural(product, note) {
    var raw = product.build(THREE, PARTS);
    if (raw && typeof raw.then === 'function') {
      return raw.then(function (resolved) {
        var nr = normalizeBuild(resolved);
        nr.source = resolved.source || 'procedural';
        nr.glbMeshCount = resolved.glbMeshCount || 0;
        nr.note = resolved.note || note || '';
        return nr;
      });
    }
    var r = normalizeBuild(raw);
    r.source = raw.source || 'procedural';
    r.glbMeshCount = raw.glbMeshCount || 0;
    r.note = raw.note || note || '';
    return r;
  }

  /**
   * loadBoardModel(product, preferExample) → Promise<{ group, highlightMap, source, glbMeshCount, note }>
   * 1) window.GUIDE3D_KICAD_CONFIGS[product.id] 와 KiCad GLB가 있으면 기본으로 실물 GLB를 렌더링하고,
   *    사용자가 '예시 모형 보기'를 선택하면 product.build(THREE, PARTS) 예시 3D를 보여 준다.
   * 2) Panel 2 실물 제품(products-panel2.js)은 product.build()가 직접 GUIDE3D_GLB Promise를 반환한다.
   * 3) 레거시 window.GUIDE3D_MODELS[product.id] 훅도 그대로 유지한다.
   */
  function loadBoardModel(product, preferExample) {
    var kcfg = window.GUIDE3D_KICAD_CONFIGS && window.GUIDE3D_KICAD_CONFIGS[product.id];
    if (!preferExample && kcfg && window.GUIDE3D_GLB && window.GUIDE3D_GLB.hasModel(kcfg.glbId)) {
      return window.GUIDE3D_GLB.buildSingleBoard(THREE, PARTS, kcfg).catch(function (err) {
        if (window.console) console.warn('KiCad GLB 불러오기 실패, 예시 3D로 대체:', err);
        return buildProcedural(product, 'KiCad 실물 3D를 읽지 못해 예시 3D로 대신 표시합니다.');
      });
    }
    var km = product.kicadModel || {};
    if (!preferExample && km.source === 'kicad-gltf' && window.GUIDE3D_MODELS && window.GUIDE3D_MODELS[product.id]) {
      var entry = window.GUIDE3D_MODELS[product.id];
      if (THREE.GLTFLoader && entry && entry.data) {
        return new Promise(function (resolve, reject) {
          new THREE.GLTFLoader().parse(b64ToBuffer(entry.data), '', function (gltf) {
            var r = wrapKicadScene(product, gltf.scene, entry); r.source = 'kicad-gltf'; r.note = ''; resolve(r);
          }, reject);
        }).catch(function (err) {
          if (window.console) console.warn('KiCad 3D 불러오기 실패, 예시 3D로 대체:', err);
          return buildProcedural(product, 'KiCad 3D 파일을 읽지 못해 예시 3D로 대신 표시합니다.');
        });
      }
    }
    return Promise.resolve().then(function () { return buildProcedural(product); });
  }
  window.GUIDE3D_loadBoardModel = loadBoardModel;

  // 아직 3D 가 준비되지 않은 제품: P3 배치표 크기의 빈 보드만 줄지어 놓는다 (M3 스페이서 15 mm 적용)
  function buildPlaceholder(def, title) {
    var g = new THREE.Group(), hm = {};
    var gap = 22, total = 0, maxD = 0;
    if (!def.boards || !def.boards.length) def = { id: def.id, boards: [{ label: def.shortName || def.id, w: 100, d: 70 }] };
    def.boards.forEach(function (b) { total += b.w; maxD = Math.max(maxD, b.d); });
    total += gap * (def.boards.length - 1);
    var plate = PARTS.createReferencePlate(Math.max(200, total + 80), Math.max(140, maxD + 70));
    g.add(plate); hm['reference-plate'] = plate;
    var x = -total / 2;
    def.boards.forEach(function (b, i) {
      var bd = PARTS.createBoard({ wMm: b.w, dMm: b.d, standoffHeightMm: 15, silkTitle: b.w >= 40 ? b.label : '', silkWarn: b.w >= 60 ? '설계 전 · 형태 예시' : '' });
      bd.position.x = (x + b.w / 2) * 0.1;
      PARTS.tagPart(bd, { id: def.id + '-board-' + i, name: b.label + ' 빈 보드 (' + b.w + ' × ' + b.d + ' mm)', role: title + ' — 판넬 배치표(P3)의 보드 크기만 보여 줍니다. 부품은 아직 올리지 않았습니다.', caution: '설계 전 형태 예시입니다. 기준판 M3 스페이서 ≥ 15 mm (바나나 잭 하단 너트 확보) 규칙을 적용합니다.' });
      g.add(bd); hm[def.id + '-board-' + i] = bd;
      x += b.w + gap;
    });
    return { group: g, highlightMap: hm, source: 'placeholder', glbMeshCount: 0 };
  }

  /* ------------------------------------------------------------------ */
  /* 강조 표시                                                              */
  /* ------------------------------------------------------------------ */
  var tmpColor = null;
  function meshesOf(obj) {
    var out = [];
    (Array.isArray(obj) ? obj : [obj]).forEach(function (o) { if (o && o.traverse) o.traverse(function (n) { if (n.isMesh) out.push(n); }); });
    return out;
  }
  function ownerMeshes(uuid) { return uuid && V.owners[uuid] ? V.owners[uuid].meshes : []; }
  function blockMeshes(blockId) {
    var out = [];
    if (!blockId) return out;
    Object.keys(V.owners).forEach(function (k) { var ow = V.owners[k]; if (ow.info && ow.info.blockId === blockId) out = out.concat(ow.meshes); });
    return out;
  }
  function stepMeshes() {
    var step = currentStep(); if (!step) return [];
    var out = [];
    (step.highlightIds || []).forEach(function (id) { var o = V.highlightMap[id]; if (o) out = out.concat(meshesOf(o)); });
    return out;
  }

  function applyVisuals() {
    if (!V.root) return;
    if (!tmpColor) tmpColor = new THREE.Color();
    var stepSet = new Set(stepMeshes());
    var blockSet = new Set(blockMeshes(state.blockId));
    var selSet = new Set(ownerMeshes(state.selectedOwner));
    var hovSet = new Set(ownerMeshes(state.hoverOwner));
    var focusSet = selSet.size ? selSet : (blockSet.size ? blockSet : stepSet);
    var dimStrength = stepSet.size ? 0.2 : (blockSet.size ? 0.4 : 0);
    var isoActive = state.isolate && focusSet.size > 0;
    var focusCol = new THREE.Color(COL.focus), txCol = new THREE.Color(COL.tx), accCol = new THREE.Color(COL.accent);
    V.pulse = [];
    V.meshes.forEach(function (m) {
      var inStep = stepSet.has(m), inBlock = blockSet.has(m), inSel = selSet.has(m), inHov = hovSet.has(m);
      var keep = m.userData.isPlate || (state.kind === 'product' && (m.userData.isBoardBase || m.userData.isBlockZone));
      var lit = inStep || inBlock || inSel;
      m.visible = !(state.bottom && m.userData.isPlate) && !(isoActive && !focusSet.has(m) && !m.userData.isPlate);
      var dim = dimStrength > 0 && !lit && !keep;
      m.userData._mats.forEach(function (mat) {
        var o = mat.userData._orig;
        if (dim) { mat.transparent = true; mat.opacity = Math.min(o.opacity, dimStrength); mat.depthWrite = false; }
        else if (m.userData.isBlockZone && (inSel || inHov || inBlock)) {
          mat.transparent = true;
          mat.opacity = Math.max(o.opacity, inSel ? 0.28 : (inHov ? 0.22 : 0.18));
          mat.depthWrite = false;
        }
        else { mat.transparent = o.transparent; mat.opacity = o.opacity; mat.depthWrite = o.depthWrite; }
        if (!mat.emissive) return;
        if (inSel || inHov) { mat.emissive.copy(accCol); mat.emissiveIntensity = inSel ? 0.42 : 0.26; }
        else if (inBlock) { mat.emissive.copy(accCol); mat.emissiveIntensity = 0.2; }
        else if (inStep) { mat.emissive.copy(m.userData.isCable ? txCol : focusCol); mat.emissiveIntensity = 0.5; }
        else if (o.emissive) { mat.emissive.copy(o.emissive); mat.emissiveIntensity = o.emissiveIntensity; }
        mat.needsUpdate = true;
      });
      if (inStep && !inSel && !inHov) V.pulse.push({ mats: m.userData._mats });
    });
  }

  /* ------------------------------------------------------------------ */
  /* 옆 패널                                                               */
  /* ------------------------------------------------------------------ */
  function showInspector() {
    var uuid = state.hoverOwner || state.selectedOwner;
    var ow = uuid && V.owners[uuid];
    var info = ow && ow.info;
    if (!info) {
      ui.inspHead.textContent = '부품 살펴보기';
      ui.inspName.textContent = '부품을 고르지 않았습니다';
      ui.inspRole.textContent = '3D 그림의 부품 위에 마우스를 올리거나 눌러 보세요. 휴대폰에서는 부품을 한 번 누르면 됩니다. 아래 "부품 고르기" 목록으로도 고를 수 있습니다.';
      ui.inspCaution.hidden = true; ui.inspBlock.hidden = true;
      ui.insp.classList.remove('is-live');
      return;
    }
    ui.inspHead.textContent = state.hoverOwner ? '마우스를 올린 부품' : '고른 부품';
    ui.inspName.textContent = info.name || info.id;
    ui.inspRole.textContent = info.role || '역할 설명이 아직 없습니다.';
    ui.inspCaution.hidden = !info.caution;
    $('span', ui.inspCaution).textContent = info.caution || '';
    var blk = info.blockId && findBlock(info.blockId);
    ui.inspBlock.hidden = !blk;
    if (blk) ui.inspBlock.textContent = '기능 블록: ' + blk.name + (state.kind === 'product' ? ' · 누르면 회로도가 열립니다' : '');
    ui.insp.classList.add('is-live');
  }

  function findBlock(id) {
    var d = state.current && state.current.data;
    var blocks = (d && d.blocks) || [];
    for (var i = 0; i < blocks.length; i++) if (blocks[i].id === id) return blocks[i];
    return null;
  }

  function showBlockCard() {
    var show = state.kind === 'product';
    ui.blockCard.hidden = !show;
    if (!show) return;
    var blk = state.blockId && findBlock(state.blockId);
    if (!blk) {
      ui.blockName.textContent = state.current && state.current.ready && (state.current.data.blocks || []).length ? '기능 블록을 고르세요' : '기능 블록 회로도 준비 중';
      ui.blockRole.textContent = state.current && state.current.ready ? '3D 그림에서 부품을 누르거나 아래 블록 단추를 누르면, 그 부분으로 다가가 회로도를 여기에 보여 줍니다. (실물 → 확대 → 회로)' : '이 제품은 아직 부품 배치 전이라 회로도가 없습니다.';
      ui.schem.innerHTML = '';
      ui.schem.hidden = true;
      return;
    }
    ui.blockName.textContent = blk.name;
    ui.blockRole.textContent = blk.role || '';
    var s = window.GUIDE3D_SCHEMATICS && window.GUIDE3D_SCHEMATICS[blk.id];
    var svg = typeof s === 'string' ? s : (s && s.svg) || '';
    ui.schem.hidden = false;
    if (svg) {
      ui.schem.innerHTML = svg.replace(/\s+height=(["'])auto\1/gi, '');
      var svgEl = $('svg', ui.schem);
      if (svgEl) { svgEl.setAttribute('role', 'img'); if (!svgEl.getAttribute('aria-label')) svgEl.setAttribute('aria-label', blk.name + ' 회로도'); }
    } else {
      ui.schem.innerHTML = '';
      ui.schem.appendChild(el('p', 'muted', '이 블록의 회로도는 아직 등록되지 않았습니다.'));
    }
  }

  function currentStep() {
    if (state.kind !== 'scene' || !state.current || !state.current.ready) return null;
    var steps = state.current.data.steps || [];
    return steps[state.stepIndex] || null;
  }

  function showStepCard() {
    var isScene = state.mode === 'scene';
    ui.stepCard.hidden = !isScene;
    if (!isScene) return;
    var step = currentStep();
    ui.stepChips.innerHTML = '';
    if (!step) {
      ui.stepNo.textContent = state.current && state.current.ready ? '단계를 고르세요' : '예정';
      ui.stepTitle.textContent = state.current && state.current.ready ? '아래 단계 단추 1번부터 차례로 눌러 보세요' : '이 사용 장면은 아직 준비 중입니다';
      ui.stepDesc.textContent = state.current && state.current.ready ? '각 단계마다 시점이 옮겨 가고, 그 단계에서 연결하거나 확인할 장치와 케이블이 빛납니다.' : '초기 샘플(전원선·통합 이더넷)을 확인한 뒤 같은 방식으로 추가합니다. 지금은 관련 보드의 크기만 보여 줍니다.';
      return;
    }
    var steps = state.current.data.steps;
    ui.stepNo.textContent = '단계 ' + (state.stepIndex + 1) + ' / ' + steps.length;
    ui.stepTitle.textContent = step.title || '';
    ui.stepDesc.textContent = step.desc || '';
    (step.highlightIds || []).forEach(function (id) {
      var o = V.highlightMap[id];
      var info = o && (o.userData.partInfo || (meshesOf(o)[0] || { userData: {} }).userData.partInfo);
      var isCable = o && meshesOf(o).some(function (m) { return m.userData.isCable; });
      var chip = el('button', 'chip ' + (isCable ? 'chip-cable' : 'chip-device'));
      chip.type = 'button';
      chip.appendChild(el('span', 'chip-mark', isCable ? '〰' : '◆'));
      chip.appendChild(doc.createTextNode(info ? (info.name || id) : id));
      chip.title = (isCable ? '케이블' : '장치') + ' — 눌러서 자세히 보기';
      if (!o) { chip.disabled = true; chip.title = '3D 장면에서 찾지 못함'; }
      chip.addEventListener('click', function () {
        var ms = meshesOf(o); var ow = ms.length && ms[0].userData._owner;
        if (ow) { state.selectedOwner = ow; applyVisuals(); showInspector(); }
      });
      ui.stepChips.appendChild(chip);
    });
  }

  function showSummary() {
    var c = state.current; if (!c) return;
    var d = c.data || {}, def = c.def;
    ui.sumTitle.textContent = d.name || def.name;
    if (state.kind === 'product') {
      var st = getBoardStatus(def.id);
      if (ui.sumBadges) {
        ui.sumBadges.innerHTML = '';
        ui.sumBadges.appendChild(el('span', 'st-badge ' + st.cls, st.sym + ' ' + st.status));
        ui.sumBadges.appendChild(el('span', 'mk-badge ' + (st.modelKind === 'kicad' ? 'mk-kicad' : 'mk-example'), (st.modelKind === 'kicad' ? '■ ' : '□ ') + st.modelLabel));
      } else {
        ui.sumStatus.textContent = st.sym + ' ' + st.status;
        ui.sumStatus.className = 'status ' + (c.ready ? 'is-ready' : 'is-planned');
      }
      if (ui.sumStatusNote) {
        ui.sumStatusNote.hidden = !st.note;
        ui.sumStatusNote.textContent = st.note || '';
        ui.sumStatusNote.classList.toggle('is-rework', st.status === '재작업 중');
      }
    } else {
      if (ui.sumBadges) {
        ui.sumBadges.innerHTML = '';
        ui.sumBadges.appendChild(el('span', 'status ' + (c.ready ? 'is-ready' : 'is-planned'), c.ready ? '● 장면 준비됨' : '○ 예정'));
      } else {
        ui.sumStatus.textContent = c.ready ? '● 장면 준비됨' : '○ 예정';
        ui.sumStatus.className = 'status ' + (c.ready ? 'is-ready' : 'is-planned');
      }
      if (ui.sumStatusNote) ui.sumStatusNote.hidden = true;
    }
    ui.sumFacts.innerHTML = '';
    function fact(k, v) { if (!v) return; var dt = el('dt', '', k), dd = el('dd', '', v); ui.sumFacts.appendChild(dt); ui.sumFacts.appendChild(dd); }
    if (state.kind === 'product') {
      fact('보드 크기', d.sizeMm || def.sizeMm);
      fact('제작 판넬', d.panelNote || def.panelNote);
      fact('기준판 간격', 'M3 황동 스페이서 ≥ 15 mm (바나나 잭 하단 너트 확보)');
    }
    fact('요구사항 번호', d.specIds || def.specIds);
    ui.sumText.textContent = d.summary || def.summary || '';
    if (!c.ready) ui.sumText.textContent += ' 현재 설계 전 단계이며 판넬 배치표(P3) 기준 크기 예시만 표시합니다.';
  }

  function syncStageHead(result) {
    if (!ui.stageHead) return;
    var c = state.current;
    var isKicad = !!(result && result.source === 'kicad-gltf');
    var isSceneKicad = !!(result && result.source === 'scene-kicad');
    if (ui.stageModelPill) {
      if (isKicad) {
        ui.stageModelPill.textContent = '■ KiCad 실물 모델';
        ui.stageModelPill.className = 'stage-pill is-kicad';
      } else if (isSceneKicad) {
        ui.stageModelPill.textContent = '■ KiCad 실물 보드 포함 장면';
        ui.stageModelPill.className = 'stage-pill is-kicad';
      } else {
        ui.stageModelPill.textContent = state.kind === 'scene' ? '□ 작업대 형태 예시 장면' : '□ 형태 예시 모델';
        ui.stageModelPill.className = 'stage-pill is-example';
      }
    }
    if (state.kind === 'product' && c) {
      var st = getBoardStatus(c.def.id);
      if (ui.stageStatusPill) {
        ui.stageStatusPill.hidden = st.status === '재작업 중';
        ui.stageStatusPill.textContent = st.sym + ' ' + st.status;
        ui.stageStatusPill.className = 'stage-pill ' + st.pillCls;
      }
      if (ui.stageReworkPill) {
        ui.stageReworkPill.hidden = st.status !== '재작업 중';
        ui.stageReworkPill.textContent = '↻ 재작업 중 — 현재 2차 검토본 실물 표시';
      }
      if (ui.btnModelToggle) {
        var dual = hasDualView(c.def.id);
        ui.btnModelToggle.hidden = !dual;
        if (dual) {
          ui.btnModelToggle.textContent = state.preferExample ? 'KiCad 실물 보기' : '예시 모형 보기';
        }
      }
    } else {
      if (ui.stageStatusPill) ui.stageStatusPill.hidden = true;
      if (ui.stageReworkPill) ui.stageReworkPill.hidden = true;
      if (ui.btnModelToggle) ui.btnModelToggle.hidden = true;
    }
  }

  function showBadge(result) {
    syncStageHead(result);
    var c = state.current, d = (c && c.data) || {}, km = d.kicadModel || {};
    ui.badge.innerHTML = '';
    var srcText;
    if (!result) srcText = '3D 그림 없음';
    else if (result.source === 'kicad-gltf') srcText = 'KiCad 10.0 실물 3D 모델 (GLB 메시 ' + (state.lastGlbMeshCount || 0) + '개 · M3 스페이서 15 mm)';
    else if (result.source === 'scene-kicad') srcText = '작업대 사용 장면 3D (KiCad 실물 보드 메시 ' + (state.lastGlbMeshCount || 0) + '개 포함 · M3 스페이서 15 mm)';
    else if (result.source === 'placeholder') srcText = '설계 전 크기 예시 (M3 스페이서 15 mm)';
    else srcText = state.kind === 'scene' ? '작업대 형태 예시 3D (코드 생성 · M3 스페이서 15 mm)' : '형태 예시 3D 모델 (코드 생성 · M3 스페이서 15 mm)';
    ui.badge.appendChild(el('span', 'badge-dot', result && (result.source === 'kicad-gltf' || result.source === 'scene-kicad') ? '■' : '□'));
    ui.badge.appendChild(doc.createTextNode(' 현재 표시: ' + srcText));
    if (state.kind === 'product') {
      var meta = window.GUIDE3D_GLB && window.GUIDE3D_GLB.getMeta(km.glbId || c.def.id);
      if (meta && result && result.source === 'kicad-gltf') {
        ui.badge.appendChild(doc.createTextNode(' · 파일: '));
        ui.badge.appendChild(el('code', '', meta.file + ' (' + Math.round(meta.bytes / 1024) + ' KB)'));
      } else {
        ui.badge.appendChild(doc.createTextNode(' · 경로: '));
        var path = km.glbPath || ('hw/' + c.def.id + '/ (KiCad 3D 내보내기 예정)');
        ui.badge.appendChild(el('code', '', path));
      }
    } else if (state.kind === 'scene' && c && c.ready) {
      var modeLabel = state.sensorMode === 'generic'
        ? (hasSensorLib ? '공개용 일반 상자' : '공개용 일반 상자 (외부 파일 미포함 자동 대체)')
        : '상세 모형 (단순화 외형)';
      ui.badge.appendChild(doc.createTextNode(' · 센서 외형: ' + modeLabel));
    }
    if (result && result.note) { ui.badge.appendChild(el('span', 'badge-note', ' — ' + result.note)); }
  }

  /* ------------------------------------------------------------------ */
  /* 선택·블록·단계 동작                                                     */
  /* ------------------------------------------------------------------ */
  function setHover(uuid) {
    if (uuid === state.hoverOwner) return;
    state.hoverOwner = uuid;
    ui.stage.style.cursor = uuid ? 'pointer' : '';
    applyVisuals(); showInspector();
  }

  function onPartClick(uuid) {
    if (!uuid) {
      state.selectedOwner = null;
      if (state.kind === 'product') setBlock(null, false);
      setIsolate(false);
      applyVisuals(); showInspector(); syncPartSelect();
      return;
    }
    state.selectedOwner = uuid;
    var info = V.owners[uuid] && V.owners[uuid].info;
    if (state.kind === 'product' && info && info.blockId && findBlock(info.blockId)) setBlock(info.blockId, true);
    applyVisuals(); showInspector(); syncPartSelect();
  }

  function setBlock(id, move) {
    state.blockId = id;
    Array.prototype.forEach.call(ui.blockBar.querySelectorAll('button[data-block]'), function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-block') === id)); });
    showBlockCard();
    if (id && move !== false) {
      var blk = findBlock(id);
      var useAutoFrame = state.lastSource === 'kicad-gltf' && state.current && window.GUIDE3D_KICAD_CONFIGS && window.GUIDE3D_KICAD_CONFIGS[state.current.def.id];
      var cam = useAutoFrame
        ? (frameCamera(blockMeshes(id), [0.35, 0.85, 0.75], 1.2) || (blk && blk.camera && blk.camera.pos ? blk.camera : null))
        : (blk && blk.camera && blk.camera.pos ? blk.camera : frameCamera(blockMeshes(id), null, 1.0));
      if (cam) flyTo(cam.pos, cam.target);
    }
    applyVisuals();
  }

  function syncStepButtons(i) {
    var steps = (state.current && state.current.ready && state.current.data.steps) || [];
    Array.prototype.forEach.call(ui.stepBar.querySelectorAll('button[data-step]'), function (b) {
      var on = Number(b.getAttribute('data-step')) === i;
      b.setAttribute('aria-pressed', String(on));
      if (on) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current');
    });
    var prev = $('#step-prev'), next = $('#step-next');
    if (prev) prev.disabled = i <= 0;
    if (next) next.disabled = !steps.length || i >= steps.length - 1;
  }

  function setStep(i) {
    if (!state.current || !state.current.ready) return;
    var steps = state.current.data.steps || [];
    if (!steps.length) return;
    i = clamp(i, 0, steps.length - 1);
    state.stepIndex = i; state.selectedOwner = null;
    syncStepButtons(i);
    var step = steps[i];
    var cam = step.camera && step.camera.pos ? step.camera : frameCamera(stepMeshes(), null, 1.0);
    if (cam) flyTo(cam.pos, cam.target, 1000);
    applyVisuals(); showStepCard(); showInspector();
  }

  function setIsolate(on) {
    state.isolate = !!on;
    ui.btnIsolate.setAttribute('aria-pressed', String(state.isolate));
  }

  function setBottom(on) {
    state.bottom = !!on && !!V.ok;
    ui.btnBottom.setAttribute('aria-pressed', String(state.bottom));
    if (!V.ok) return;
    V.controls.maxPolarAngle = state.bottom ? Math.PI : Math.PI * 0.495;
    V.under.intensity = state.bottom ? 1.4 : 0;
    if (state.bottom) {
      var base = V.meshes.filter(function (m) { return m.userData.isBoardBase; });
      var cam = frameCamera(base.length ? base : V.meshes.filter(function (m) { return !m.userData.isPlate; }), [0.35, -0.95, 0.55], 0.95);
      if (cam) flyTo(cam.pos, cam.target);
      ui.note.textContent = '바닥 보기: 금속 기준판을 잠시 숨기고 보드 아랫면을 보여 줍니다. 아랫면 전체를 덮은 구리 접지면, 가장자리 접지 비아, 모서리 M3 나사 구멍과 황동 지지대를 확인하세요.';
    } else {
      ui.note.textContent = '';
      goDefaultCamera();
    }
    applyVisuals();
  }

  function goDefaultCamera(ms) {
    var d = state.current && state.current.data;
    var dc = d && d.defaultCamera;
    if (dc && dc.pos && state.current.ready) flyTo(dc.pos, dc.target || [0, 0, 0], ms);
    else {
      var cam = frameCamera(V.meshes.filter(function (m) { return !m.userData.isPlate; }), null, 1.0) || frameCamera(V.meshes);
      if (cam) flyTo(cam.pos, cam.target, ms);
    }
  }

  function resetView() {
    state.selectedOwner = null; state.hoverOwner = null;
    setIsolate(false);
    if (state.bottom) { state.bottom = false; ui.btnBottom.setAttribute('aria-pressed', 'false'); if (V.ok) { V.controls.maxPolarAngle = Math.PI * 0.495; V.under.intensity = 0; } ui.note.textContent = ''; }
    if (state.kind === 'product') setBlock(null, false);
    goDefaultCamera();
    applyVisuals(); showInspector(); syncPartSelect();
  }

  function fillPartSelect() {
    var s = ui.partSelect; s.innerHTML = '';
    s.appendChild(new Option('— 부품 고르기 —', ''));
    var groups = {};
    Object.keys(V.owners).forEach(function (k) {
      var ow = V.owners[k]; if (!ow.info || ow.obj.userData.isReferencePlate) return;
      var blk = ow.info.blockId && findBlock(ow.info.blockId);
      var gname = blk ? blk.name : '그 밖의 부품';
      (groups[gname] = groups[gname] || []).push(ow);
    });
    var names = Object.keys(groups).sort(function (a, b) { return (a === '그 밖의 부품') - (b === '그 밖의 부품'); });
    names.forEach(function (gn) {
      var og = doc.createElement('optgroup'); og.label = gn;
      groups[gn].sort(function (a, b) { return String(a.info.name).localeCompare(String(b.info.name), 'ko'); })
        .forEach(function (ow) { og.appendChild(new Option(ow.info.name || ow.info.id, ow.obj.uuid)); });
      s.appendChild(og);
    });
    s.disabled = !Object.keys(V.owners).length;
  }
  function syncPartSelect() { ui.partSelect.value = state.selectedOwner && V.owners[state.selectedOwner] ? state.selectedOwner : ''; }

  /* ------------------------------------------------------------------ */
  /* 제품·장면 전환 및 공개용 센서 모형 전환                                   */
  /* ------------------------------------------------------------------ */
  function syncSensorSwitchUI() {
    if (!ui.sensorSwitch) return;
    ui.sensorSwitch.hidden = state.mode !== 'scene';
    if (!hasSensorLib) {
      if (ui.btnSensorDetailed) {
        ui.btnSensorDetailed.disabled = true;
        ui.btnSensorDetailed.setAttribute('aria-pressed', 'false');
        ui.btnSensorDetailed.title = '상세 모형 파일(sensor-pala720.js)이 없어 사용할 수 없습니다.';
      }
      if (ui.btnSensorGeneric) ui.btnSensorGeneric.setAttribute('aria-pressed', 'true');
      if (ui.sensorHint) ui.sensorHint.textContent = '상세 모형 파일(sensor-pala720.js)이 빠져 있어 공개용 일반 상자로 자동 표시합니다.';
      return;
    }
    if (ui.btnSensorDetailed) {
      ui.btnSensorDetailed.disabled = false;
      ui.btnSensorDetailed.setAttribute('aria-pressed', String(state.sensorMode === 'detailed'));
    }
    if (ui.btnSensorGeneric) {
      ui.btnSensorGeneric.setAttribute('aria-pressed', String(state.sensorMode === 'generic'));
    }
    if (ui.sensorHint) {
      ui.sensorHint.textContent = state.sensorMode === 'detailed'
        ? '내부 검토용 단순화 외형 표시 중 · 외부 공개 시 일반 상자로 전환하세요'
        : '공개용 일반 상자 표시 중 · 전원·이더넷 하단 연결 위치는 동일합니다';
    }
  }

  function setSensorMode(nextMode) {
    var mode = (!hasSensorLib || nextMode === 'generic') ? 'generic' : 'detailed';
    if (mode === state.sensorMode) { syncSensorSwitchUI(); return; }
    state.sensorMode = mode;
    window.GUIDE3D_SENSOR_MODE = mode;
    syncSensorSwitchUI();
    if (state.kind === 'scene' && state.current && state.current.ready) {
      var savedCam = null;
      if (V.ok) {
        savedCam = V.tween
          ? { pos: V.tween.p1.clone(), target: V.tween.t1.clone() }
          : { pos: V.camera.position.clone(), target: V.controls.target.clone() };
      }
      openItem('scene', state.current, {
        preserveState: true,
        stepIndex: state.stepIndex,
        isolate: state.isolate,
        bottom: state.bottom,
        camera: savedCam
      });
    }
  }

  var loadToken = 0;
  function openItem(kind, item, opts) {
    opts = opts || {};
    var keep = !!opts.preserveState;
    state.kind = kind; state.current = item;
    state.selectedOwner = null; state.hoverOwner = null; state.blockId = null;
    if (!keep) {
      state.stepIndex = -1;
      state.preferExample = !!opts.preferExample;
      setIsolate(false);
      state.bottom = false; ui.btnBottom.setAttribute('aria-pressed', 'false'); ui.note.textContent = '';
      if (V.ok) { V.controls.maxPolarAngle = Math.PI * 0.495; V.under.intensity = 0; }
    }
    var picker = kind === 'product' ? ui.productPicker : ui.scenePicker;
    Array.prototype.forEach.call(picker.querySelectorAll('button[data-id]'), function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-id') === item.def.id)); });
    if (!keep) { renderBlockBar(); renderStepBar(); }
    showSummary(); showBlockCard(); showStepCard(); showInspector();
    ui.btnBottom.hidden = false;
    if (!V.ok) { showBadge(null); return; }
    var my = ++loadToken;
    stageMessage(keep ? '모형을 바꾸는 중…' : '3D 그림을 불러오는 중…');
    var job;
    try {
      if (item.ready && kind === 'product') job = loadBoardModel(item.data, state.preferExample);
      else if (item.ready) {
        job = Promise.resolve().then(function () {
          return item.data.build(THREE, PARTS, { sensorMode: state.sensorMode });
        }).then(function (raw) {
          var r = normalizeBuild(raw);
          r.source = raw.source || 'procedural';
          r.glbMeshCount = raw.glbMeshCount || 0;
          r.note = raw.note || '';
          return r;
        });
      }
      else {
        var pdef = kind === 'product' ? item.def : findDef(ROADMAP_PRODUCTS, item.def.previewProduct);
        job = Promise.resolve(buildPlaceholder(pdef || item.def, item.def.name));
      }
    } catch (e) { job = Promise.reject(e); }
    job.then(function (res) {
      if (my !== loadToken) { return; }
      installModel(res);
      stageMessage('');
      if (keep) {
        var steps = (item.data && item.data.steps) || [];
        state.stepIndex = (opts.stepIndex >= 0 && opts.stepIndex < steps.length) ? opts.stepIndex : -1;
        setIsolate(!!opts.isolate);
        state.bottom = !!opts.bottom;
        ui.btnBottom.setAttribute('aria-pressed', String(state.bottom));
        V.controls.maxPolarAngle = state.bottom ? Math.PI : Math.PI * 0.495;
        V.under.intensity = state.bottom ? 1.4 : 0;
        syncStepButtons(state.stepIndex);
        if (opts.camera && opts.camera.pos && opts.camera.target) {
          V.tween = null;
          V.camera.position.copy(opts.camera.pos);
          V.controls.target.copy(opts.camera.target);
          V.controls.update();
        } else {
          goDefaultCamera(0);
        }
        showBadge(res);
        applyVisuals(); showStepCard(); showInspector();
      } else {
        showBadge(res);
        applyVisuals(); showStepCard();
        goDefaultCamera(0);
        if (kind === 'scene' && item.ready && (item.data.steps || []).length) setTimeout(function () { if (my === loadToken && state.stepIndex < 0) setStep(0); }, reduceMotion ? 0 : 450);
      }
    }).catch(function (err) {
      if (my !== loadToken) return;
      if (window.console) console.error(err);
      disposeRoot();
      stageMessage('<strong>이 3D 그림을 만들다 문제가 생겼습니다.</strong><br>' + escapeHtml(String(err && err.message || err)) + '<br>다른 제품을 고르거나 페이지를 새로 고쳐 주세요.', true);
      showBadge(null);
    });
  }

  function findDef(list, id) { for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i]; return null; }
  function escapeHtml(s) { return s.replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }

  function renderBlockBar() {
    var bar = ui.blockBar; bar.innerHTML = '';
    var c = state.current;
    var show = state.kind === 'product';
    bar.hidden = !show;
    if (!show) return;
    var blocks = (c && c.ready && c.data.blocks) || [];
    bar.appendChild(el('span', 'bar-label', '기능 블록'));
    if (!blocks.length) { bar.appendChild(el('span', 'muted small', c && c.ready ? '등록된 블록이 없습니다.' : '예정 — 부품 배치 후 추가됩니다.')); return; }
    blocks.forEach(function (b, i) {
      var btn = el('button', 'pill');
      btn.type = 'button'; btn.setAttribute('data-block', b.id); btn.setAttribute('aria-pressed', 'false');
      btn.appendChild(el('span', 'pill-no', String(i + 1)));
      btn.appendChild(doc.createTextNode(b.name));
      btn.addEventListener('click', function () {
        if (state.blockId === b.id) { setBlock(null, false); goDefaultCamera(); }
        else { state.selectedOwner = null; setBlock(b.id, true); }
        showInspector(); syncPartSelect();
      });
      bar.appendChild(btn);
    });
  }

  function renderStepBar() {
    var bar = ui.stepBar; bar.innerHTML = '';
    var show = state.kind === 'scene';
    bar.hidden = !show;
    if (!show) return;
    var c = state.current, steps = (c && c.ready && c.data.steps) || [];
    if (!steps.length) { bar.appendChild(el('span', 'muted small', '단계 예정 — 초기 샘플 확인 후 추가됩니다.')); return; }
    var prev = el('button', 'step-nav', '← 이전'); prev.type = 'button'; prev.id = 'step-prev';
    prev.addEventListener('click', function () { setStep(state.stepIndex - 1); });
    bar.appendChild(prev);
    var ol = el('ol', 'step-list');
    steps.forEach(function (s, i) {
      var li = el('li');
      var b = el('button', 'step-btn'); b.type = 'button';
      b.setAttribute('data-step', String(i)); b.setAttribute('aria-pressed', 'false');
      b.appendChild(el('span', 'step-num', String(s.step || i + 1)));
      b.appendChild(el('span', 'step-name', s.title || ''));
      b.addEventListener('click', function () { setStep(i); });
      li.appendChild(b); ol.appendChild(li);
    });
    bar.appendChild(ol);
    var next = el('button', 'step-nav', '다음 →'); next.type = 'button'; next.id = 'step-next';
    next.addEventListener('click', function () { setStep(state.stepIndex < 0 ? 0 : state.stepIndex + 1); });
    bar.appendChild(next);
  }

  function renderPickers() {
    function make(container, list, kind) {
      container.innerHTML = '';
      list.forEach(function (item) {
        var b = el('button', 'pick ' + (item.ready ? 'is-ready' : 'is-planned'));
        b.type = 'button'; b.setAttribute('data-id', item.def.id); b.setAttribute('aria-pressed', 'false');
        var top = el('span', 'pick-top');
        top.appendChild(el('span', 'pick-name', kind === 'product' ? (item.def.shortName || item.def.name) : item.def.name));
        if (kind !== 'product') {
          top.appendChild(el('span', 'pick-tag', item.ready ? '● 장면' : '○ 예정'));
        }
        b.appendChild(top);
        if (kind === 'product') {
          var st = getBoardStatus(item.def.id);
          var badges = el('span', 'pick-badges');
          badges.appendChild(el('span', 'st-badge ' + st.cls, st.sym + ' ' + st.status));
          badges.appendChild(el('span', 'mk-badge ' + (st.modelKind === 'kicad' ? 'mk-kicad' : 'mk-example'), (st.modelKind === 'kicad' ? '■ ' : '□ ') + st.modelLabel));
          b.appendChild(badges);
          b.appendChild(el('span', 'pick-sub', item.def.sizeMm));
          b.setAttribute('aria-label', item.def.name + ', ' + item.def.sizeMm + ', ' + st.status + ', ' + st.modelLabel);
        } else {
          var sub = item.def.specIds ? '요구사항 ' + item.def.specIds : '';
          b.appendChild(el('span', 'pick-sub', sub));
          b.setAttribute('aria-label', item.def.name + (item.ready ? ', 사용 장면 준비됨' : ', 예정'));
        }
        b.addEventListener('click', function () { openItem(kind, item); });
        container.appendChild(b);
      });
    }
    make(ui.productPicker, state.products, 'product');
    make(ui.scenePicker, state.scenes, 'scene');
  }

  function setMode(mode, focusTab) {
    state.mode = mode;
    ui.tabs.forEach(function (t) {
      var on = t.getAttribute('data-mode') === mode;
      t.setAttribute('aria-selected', String(on)); t.tabIndex = on ? 0 : -1;
      if (on && focusTab) t.focus();
    });
    ui.productPicker.hidden = mode !== 'product';
    ui.scenePicker.hidden = mode !== 'scene';
    syncSensorSwitchUI();
    ui.cue.textContent = mode === 'product'
      ? '읽는 법: 부품에 마우스를 올리면 오른쪽에 이름·역할·주의사항이 뜨고, 부품이나 아래 블록 단추를 누르면 그 부분으로 다가가 회로도가 열립니다.'
      : '읽는 법: 단계 단추를 1번부터 누르면 시점이 옮겨 가고, 그 단계에서 연결할 장치(주황 ◆)와 케이블(청록 〰)이 빛나며 나머지는 흐려집니다.';
    var list = mode === 'product' ? state.products : state.scenes;
    var first = list.filter(function (x) { return x.ready; })[0] || list[0];
    if (first) openItem(mode, first);
  }

  function bindUI() {
    ui.tabs.forEach(function (t, i) {
      t.addEventListener('click', function () { if (state.mode !== t.getAttribute('data-mode')) setMode(t.getAttribute('data-mode')); });
      t.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
          e.preventDefault();
          var n = ui.tabs[(i + (e.key === 'ArrowRight' ? 1 : ui.tabs.length - 1)) % ui.tabs.length];
          setMode(n.getAttribute('data-mode'), true);
        }
      });
    });
    ui.btnReset.addEventListener('click', resetView);
    ui.btnBottom.addEventListener('click', function () { setBottom(!state.bottom); });
    if (ui.btnModelToggle) {
      ui.btnModelToggle.addEventListener('click', function () {
        if (state.kind !== 'product' || !state.current || !hasDualView(state.current.def.id)) return;
        openItem('product', state.current, { preferExample: !state.preferExample });
      });
    }
    if (ui.btnSensorDetailed) ui.btnSensorDetailed.addEventListener('click', function () { setSensorMode('detailed'); });
    if (ui.btnSensorGeneric) ui.btnSensorGeneric.addEventListener('click', function () { setSensorMode('generic'); });
    ui.btnIsolate.addEventListener('click', function () {
      if (!state.isolate && !state.selectedOwner && !state.blockId && state.stepIndex < 0) {
        ui.note.textContent = '먼저 부품·기능 블록·단계 중 하나를 고르면, 그것만 남기고 나머지를 숨깁니다.';
        return;
      }
      setIsolate(!state.isolate);
      ui.note.textContent = state.isolate ? '선택 부품만 보기: 고른 부품(또는 블록·단계에서 빛나는 것)과 기준판만 남겼습니다. 다시 누르면 모두 보입니다.' : '';
      applyVisuals();
    });
    ui.partSelect.addEventListener('change', function () {
      var uuid = ui.partSelect.value;
      if (!uuid) { onPartClick(null); return; }
      onPartClick(uuid);
      if (!(state.kind === 'product' && state.blockId && V.owners[uuid].info.blockId === state.blockId)) {
        var cam = frameCamera(ownerMeshes(uuid), null, 1.6);
        if (cam) flyTo(cam.pos, cam.target);
      }
    });
    doc.addEventListener('keydown', function (e) {
      if (state.mode !== 'scene' || !state.current || !state.current.ready) return;
      var tag = (e.target && e.target.tagName) || '';
      if (/INPUT|SELECT|TEXTAREA/.test(tag)) return;
      if (e.target === ui.stage || (e.target && ui.stage.contains(e.target))) return; // 무대 안 화살표는 시점 이동
      if (e.key === 'PageDown') { e.preventDefault(); setStep(state.stepIndex + 1); }
      if (e.key === 'PageUp') { e.preventDefault(); setStep(state.stepIndex - 1); }
    });
  }

  window.GUIDE3D_DEBUG = {
    getState: function () {
      var box = V.root ? new THREE.Box3().setFromObject(V.root) : null;
      return {
        mode: state.mode,
        kind: state.kind,
        currentId: state.current && state.current.def ? state.current.def.id : null,
        source: state.lastSource,
        glbMeshCount: state.lastGlbMeshCount,
        meshCount: V.meshes.length,
        ownerCount: Object.keys(V.owners).length,
        preferExample: state.preferExample,
        sensorMode: state.sensorMode,
        boundsMin: box ? box.min.toArray().map(function (v) { return Math.round(v * 100) / 100; }) : null,
        boundsMax: box ? box.max.toArray().map(function (v) { return Math.round(v * 100) / 100; }) : null
      };
    }
  };

  function start() {
    state.products = mergeList(ROADMAP_PRODUCTS, window.GUIDE3D_PRODUCTS);
    state.scenes = mergeList(ROADMAP_SCENES, window.GUIDE3D_SCENES);
    renderPickers();
    bindUI();
    initViewer();
    setMode('product');
  }

  if (doc.readyState === 'loading') doc.addEventListener('DOMContentLoaded', start); else start();
})();
