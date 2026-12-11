/*
 * parts-lib.js — EMC 벤치 3D 안내서 공용 부품 라이브러리 (D4-A)
 * 고전 <script> 로 읽습니다. import/export, fetch, CDN 없음. file:// 에서 동작합니다.
 *
 * 약속(공유 계약):
 *  - 1 Three.js 단위 = 10 mm. 금속 기준판 윗면 y = 0.
 *  - 모든 부품은 "자기 바닥 중심 = 원점(y = 0)" 으로 만들어집니다.
 *    작성자는 group.position.set(x, board.userData.boardTopY, z) 처럼 보드 윗면에 올리면 됩니다.
 *  - 커넥터(SMA, RJ45, 나사 단자대)의 결합면은 +Z 방향입니다. SMA·RJ45 는 로컬 z = 0 이 보드 끝선입니다.
 *  - 감쇠기(createAttenuator)는 축이 Z 방향, 원점이 몸통 중심입니다.
 *  - createBoard 는 원점이 기준판 윗면(y = 0)인 그룹을 돌려줍니다.
 *    보드 아랫면 y = standoffHeightMm/10, 윗면 = userData.boardTopY.
 */
(function () {
  'use strict';
  window.GUIDE3D_PRODUCTS = window.GUIDE3D_PRODUCTS || [];
  window.GUIDE3D_SCENES = window.GUIDE3D_SCENES || [];
  window.GUIDE3D_SCHEMATICS = window.GUIDE3D_SCHEMATICS || {};
  window.GUIDE3D_MODELS = window.GUIDE3D_MODELS || {}; // KiCad 3D 교체용 등록부 (app.js loadBoardModel 참고)

  var THREE = window.THREE;
  if (!THREE) { window.GUIDE3D_PARTS = null; return; }

  var U = 0.1; // mm -> 단위
  var PI = Math.PI;
  var FONT = '"Malgun Gothic","Apple SD Gothic Neo","Segoe UI",sans-serif';

  /* ------------------------------------------------------------------ */
  /* 공통 도우미                                                          */
  /* ------------------------------------------------------------------ */
  function num(v, d) { return (typeof v === 'number' && isFinite(v)) ? v : d; }

  function hexCss(c) { return '#' + ('000000' + (c >>> 0).toString(16)).slice(-6); }

  function makeCanvas(w, h) {
    var c = document.createElement('canvas');
    c.width = Math.max(2, Math.round(w)); c.height = Math.max(2, Math.round(h));
    return c;
  }

  function canvasTex(c, color) {
    var t = new THREE.CanvasTexture(c);
    if (color !== false) t.encoding = THREE.sRGBEncoding;
    t.anisotropy = 8;
    t.needsUpdate = true;
    return t;
  }

  // 결정적 난수 (매번 같은 모양)
  var seed = 1234567;
  function rnd() { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; }

  var texCache = {};
  function cachedTex(key, make) {
    if (!texCache[key]) { texCache[key] = make(); texCache[key].userData.cached = true; }
    return texCache[key];
  }

  // 결이 있는 금속(헤어라인) 질감
  function brushedTex(base, streak) {
    return cachedTex('brushed-' + base + '-' + streak, function () {
      var c = makeCanvas(512, 512), g = c.getContext('2d');
      g.fillStyle = base; g.fillRect(0, 0, 512, 512);
      for (var i = 0; i < 2600; i++) {
        var y = rnd() * 512, a = 0.03 + rnd() * 0.07;
        g.strokeStyle = (rnd() > 0.5 ? 'rgba(255,255,255,' : 'rgba(0,0,0,') + a + ')';
        g.lineWidth = 0.5 + rnd() * 1.2;
        g.beginPath(); var x = rnd() * 512; g.moveTo(x - 200, y); g.lineTo(x + 200 + rnd() * 200, y + (rnd() - 0.5) * 1.5); g.stroke();
      }
      var t = canvasTex(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
    });
  }

  function noiseTex(base, amount, key) {
    return cachedTex('noise-' + key, function () {
      var c = makeCanvas(256, 256), g = c.getContext('2d');
      g.fillStyle = base; g.fillRect(0, 0, 256, 256);
      for (var i = 0; i < 9000; i++) {
        var v = rnd();
        g.fillStyle = (v > 0.5 ? 'rgba(255,255,255,' : 'rgba(0,0,0,') + (rnd() * amount) + ')';
        g.fillRect(rnd() * 256, rnd() * 256, 1 + rnd() * 2, 1 + rnd() * 2);
      }
      var t = canvasTex(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
    });
  }

  var matCache = {};
  function stdMat(key, p) {
    if (!matCache[key]) matCache[key] = new THREE.MeshStandardMaterial(p);
    return matCache[key];
  }
  var M = {
    gold: function () { return stdMat('gold', { color: 0xd8ab4c, metalness: 1, roughness: 0.26 }); },
    brass: function () { return stdMat('brass', { color: 0xc49a45, metalness: 1, roughness: 0.34 }); },
    nickel: function () { return stdMat('nickel', { color: 0xc9ced3, metalness: 1, roughness: 0.28 }); },
    tin: function () { return stdMat('tin', { color: 0xd0d4d8, metalness: 1, roughness: 0.36, map: brushedTex('#d6d9dc', 1) }); },
    steel: function () { return stdMat('steel', { color: 0xa9b1b7, metalness: 1, roughness: 0.4 }); },
    copper: function () { return stdMat('copper', { color: 0xc87533, metalness: 0.95, roughness: 0.3 }); },
    dark: function () { return stdMat('dark', { color: 0x07090b, metalness: 0, roughness: 0.95 }); },
    blackPlastic: function () { return stdMat('blackPlastic', { color: 0x1d2024, metalness: 0, roughness: 0.55 }); },
    ptfe: function () { return stdMat('ptfe', { color: 0xf1efe8, metalness: 0, roughness: 0.45 }); },
    rubber: function () { return stdMat('rubber', { color: 0x15181a, metalness: 0, roughness: 0.9 }); },
    plastic: function (c, r) { return stdMat('plastic-' + c + '-' + (r || 0.5), { color: c, metalness: 0, roughness: r || 0.5 }); }
  };

  function mesh(geo, mat, x, y, z) {
    var m = new THREE.Mesh(geo, mat);
    m.position.set(x || 0, y || 0, z || 0);
    return m;
  }

  // 둥근 사각형 모양 (XY 평면, 중심 원점)
  function rrShape(w, h, r) {
    r = Math.max(0.0001, Math.min(r, w / 2 - 0.0001, h / 2 - 0.0001));
    var s = new THREE.Shape(), x = -w / 2, y = -h / 2;
    s.moveTo(x + r, y);
    s.lineTo(x + w - r, y); s.absarc(x + w - r, y + r, r, -PI / 2, 0, false);
    s.lineTo(x + w, y + h - r); s.absarc(x + w - r, y + h - r, r, 0, PI / 2, false);
    s.lineTo(x + r, y + h); s.absarc(x + r, y + h - r, r, PI / 2, PI, false);
    s.lineTo(x, y + r); s.absarc(x + r, y + r, r, PI, PI * 1.5, false);
    return s;
  }

  // 모서리가 둥근 상자: 폭 w(X) · 높이 h(Y) · 깊이 d(Z), 바닥 y = 0. 단위 = Three 단위
  function rbox(w, h, d, r, b) {
    b = Math.max(0, Math.min(b || 0, w / 4, h / 4, d / 4));
    var s = rrShape(w - 2 * b, d - 2 * b, Math.max((r || 0) - b, 0.0005));
    var g = new THREE.ExtrudeGeometry(s, {
      depth: Math.max(h - 2 * b, 0.0005), bevelEnabled: b > 0, bevelThickness: b, bevelSize: b,
      bevelSegments: 2, curveSegments: 5
    });
    g.rotateX(-PI / 2); g.translate(0, b, 0);
    return g;
  }

  // Z 축 방향 원통
  function cylZ(r, len, seg, r2) {
    var g = new THREE.CylinderGeometry(r2 == null ? r : r2, r, len, seg || 32);
    g.rotateX(PI / 2); return g;
  }
  function cylX(r, len, seg) {
    var g = new THREE.CylinderGeometry(r, r, len, seg || 32);
    g.rotateZ(PI / 2); return g;
  }

  // 위를 향한 얇은 데칼(인쇄면)
  function topDecal(w, d, tex, y) {
    var g = new THREE.PlaneGeometry(w, d); g.rotateX(-PI / 2);
    var m = new THREE.MeshStandardMaterial({ map: tex, transparent: true, roughness: 0.6, metalness: 0, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 });
    if (tex) tex.userData.disposable = true;
    return mesh(g, m, 0, y, 0);
  }

  function markAll(obj, key) { obj.traverse(function (n) { if (n.isMesh) n.userData[key] = true; }); return obj; }

  /* ------------------------------------------------------------------ */
  /* 1. tagPart                                                           */
  /* ------------------------------------------------------------------ */
  function ownerIsAncestorOrSelf(ownerUuid, obj) {
    var o = obj;
    while (o) { if (o.uuid === ownerUuid) return true; o = o.parent; }
    return false;
  }

  function applyTag(obj, info, weak) {
    if (!obj || !info) return obj;
    var pi = { id: info.id, name: info.name, role: info.role, caution: info.caution || '', blockId: info.blockId || '' };
    obj.userData.partInfo = pi;
    obj.userData.partWeak = !!weak;
    obj.traverse(function (n) {
      if (!n.isMesh) return;
      var ow = n.userData.partOwnerId;
      var free = !ow || ow === obj.uuid || n.userData.partWeak || ownerIsAncestorOrSelf(ow, obj);
      if (weak && ow && ow !== obj.uuid) free = false; // 기본(약한) 이름표는 빈 곳에만
      if (!free) return;
      n.userData.partInfo = pi;
      n.userData.partOwnerId = obj.uuid; // 객체 참조 대신 uuid 저장 → clone() 안전
      n.userData.partWeak = !!weak;
    });
    return obj;
  }

  function tagPart(obj, info) { return applyTag(obj, info, false); }

  /* ------------------------------------------------------------------ */
  /* 2. 금속 기준 접지판                                                    */
  /* ------------------------------------------------------------------ */
  function createReferencePlate(wMm, dMm) {
    var w = num(wMm, 300), d = num(dMm, 200), W = w * U, D = d * U, T = 0.4, B = 0.06;
    var g = new THREE.Group(); g.name = 'reference-plate';

    var bodyMat = new THREE.MeshStandardMaterial({ color: 0x9aa4aa, metalness: 0.9, roughness: 0.38, map: brushedTex('#b7bfc4', 1) });
    var body = mesh(rbox(W, T, D, 0.35, B), bodyMat, 0, -T, 0);
    g.add(body);

    // 윗면: 헤어라인 + 10 mm 격자
    var ppm = Math.min(4, 2048 / Math.max(w, d));
    var c = makeCanvas(w * ppm, d * ppm), x = c.getContext('2d');
    x.fillStyle = '#a3abb0'; x.fillRect(0, 0, c.width, c.height);
    for (var i = 0; i < c.height * 2.2; i++) {
      var yy = rnd() * c.height;
      x.strokeStyle = (rnd() > 0.5 ? 'rgba(255,255,255,' : 'rgba(40,50,55,') + (0.04 + rnd() * 0.08) + ')';
      x.lineWidth = 0.6 + rnd();
      var xs = rnd() * c.width;
      x.beginPath(); x.moveTo(xs - c.width * 0.4, yy); x.lineTo(xs + c.width * 0.4, yy); x.stroke();
    }
    for (var gx = 0; gx <= w + 0.01; gx += 10) {
      var major = Math.round(gx) % 50 === 0;
      x.strokeStyle = major ? 'rgba(23,46,51,0.30)' : 'rgba(23,46,51,0.14)';
      x.lineWidth = major ? 1.6 : 1;
      x.beginPath(); x.moveTo(gx * ppm, 0); x.lineTo(gx * ppm, c.height); x.stroke();
    }
    for (var gz = 0; gz <= d + 0.01; gz += 10) {
      var majorZ = Math.round(gz) % 50 === 0;
      x.strokeStyle = majorZ ? 'rgba(23,46,51,0.30)' : 'rgba(23,46,51,0.14)';
      x.lineWidth = majorZ ? 1.6 : 1;
      x.beginPath(); x.moveTo(0, gz * ppm); x.lineTo(c.width, gz * ppm); x.stroke();
    }
    var tex = canvasTex(c); tex.userData.disposable = true;
    var topG = new THREE.PlaneGeometry(W - 2 * B, D - 2 * B); topG.rotateX(-PI / 2);
    var top = mesh(topG, new THREE.MeshStandardMaterial({ map: tex, metalness: 0.55, roughness: 0.55 }), 0, 0.001, 0);
    g.add(top);

    // 모서리 접지 단자 (앞 오른쪽): 볼트 + 링 단자 + 녹황색 접지선
    var lug = new THREE.Group();
    lug.add(mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.04, 32), M.nickel(), 0, 0.02, 0)); // 와셔
    var ring = mesh(new THREE.TorusGeometry(0.32, 0.09, 10, 28), M.copper(), 0, 0.07, 0); ring.rotation.x = PI / 2; lug.add(ring);
    var tongue = mesh(new THREE.BoxGeometry(0.5, 0.06, 0.9), M.copper(), 0, 0.07, -0.65); lug.add(tongue);
    var barrel = mesh(cylZ(0.17, 0.7, 20), M.copper(), 0, 0.15, -1.3); lug.add(barrel);
    lug.add(mesh(new THREE.CylinderGeometry(0.4, 0.4, 0.28, 6), M.steel(), 0, 0.24, 0)); // 육각 너트
    lug.add(mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.62, 16), M.steel(), 0, 0.31, 0)); // 볼트 끝
    var wirePts = [[0, 0.15, -1.6], [0, 0.16, -2.6], [-0.6, 0.15, -3.6], [-1.6, 0.14, -4.1]].map(function (p) { return new THREE.Vector3(p[0], p[1], p[2]); });
    var wire = mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(wirePts), 40, 0.14, 10, false),
      new THREE.MeshStandardMaterial({ color: 0x3f9a3a, roughness: 0.5, map: stripeTex() }));
    lug.add(wire);
    lug.position.set(W / 2 - 1.4, 0, D / 2 - 1.4);
    lug.rotation.y = -PI / 4;
    g.add(lug);

    g.userData.isReferencePlate = true;
    g.userData.wMm = w; g.userData.dMm = d;
    markAll(g, 'isPlate');
    applyTag(g, { id: 'reference-plate', name: '금속 기준 접지판', role: '측정 장비와 보드의 접지를 한 판으로 묶어, 측정할 때마다 같은 기준 전위를 만듭니다.', caution: '모서리 접지 단자를 측정 장비 접지에 꼭 연결하고, 판 위에 다른 금속 조각을 올려두지 않습니다.' }, true);
    return g;
  }

  function stripeTex() {
    return cachedTex('stripe-gy', function () {
      var c = makeCanvas(64, 256), x = c.getContext('2d');
      x.fillStyle = '#3f9a3a'; x.fillRect(0, 0, 64, 256);
      x.fillStyle = '#e3c93a';
      for (var i = 0; i < 6; i++) { x.save(); x.translate(0, i * 48); x.transform(1, 0.6, 0, 1, 0, 0); x.fillRect(0, 0, 64, 18); x.restore(); }
      var t = canvasTex(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(6, 1); return t;
    });
  }

  /* ------------------------------------------------------------------ */
  /* 3. 회로 기판 (외함 없음)                                               */
  /* ------------------------------------------------------------------ */
  function holeLayout(w, d) {
    var inset = 4, list = [];
    if (Math.min(w, d) < 20) { // 가는 보드(프로브 등)는 긴 축 양끝 2개
      if (w >= d) { list.push([-w / 2 + inset, 0], [w / 2 - inset, 0]); }
      else { list.push([0, -d / 2 + inset], [0, d / 2 - inset]); }
      return list;
    }
    list.push([-w / 2 + inset, -d / 2 + inset], [w / 2 - inset, -d / 2 + inset], [-w / 2 + inset, d / 2 - inset], [w / 2 - inset, d / 2 - inset]);
    return list;
  }

  function createBoard(o) {
    o = o || {};
    var w = num(o.wMm, 100), d = num(o.dMm, 80), t = num(o.thicknessMm, 1.6);
    var so = num(o.standoffHeightMm, 8), maskColor = (o.maskColor == null) ? 0x175a45 : o.maskColor;
    var W = w * U, D = d * U, T = t * U, y0 = so * U, y1 = y0 + T;
    var holeR = 1.6 * U, padR = 3.0 * U;
    var holes = holeLayout(w, d); // mm, [x, z]
    var g = new THREE.Group(); g.name = 'board';

    function outline() {
      var s = rrShape(W, D, 0.2);
      holes.forEach(function (h) { var p = new THREE.Path(); p.absarc(h[0] * U, -h[1] * U, holeR, 0, PI * 2, true); s.holes.push(p); });
      return s;
    }

    // 기판 심재 (측면에 FR-4 결)
    var core = new THREE.ExtrudeGeometry(outline(), { depth: T, bevelEnabled: false, curveSegments: 20 });
    core.rotateX(-PI / 2); core.translate(0, y0, 0);
    var edgeMat = new THREE.MeshStandardMaterial({ color: 0xb9b182, roughness: 0.8, metalness: 0 });
    var capMat = new THREE.MeshStandardMaterial({ color: 0x0f3a2c, roughness: 0.8, visible: false }); // 윗/아랫면은 마스크·구리 면이 맡음
    var coreMesh = new THREE.Mesh(core, [capMat, edgeMat]); g.add(coreMesh);

    // 윗면: 솔더 마스크 + 실크 인쇄
    var ppm = Math.min(8, 2048 / Math.max(w, d));
    var c = makeCanvas(w * ppm, d * ppm), x = c.getContext('2d');
    var mc = hexCss(maskColor);
    x.fillStyle = mc; x.fillRect(0, 0, c.width, c.height);
    for (var n = 0; n < c.width * c.height / 60; n++) { // 마스크 미세 결
      x.fillStyle = (rnd() > 0.5 ? 'rgba(255,255,255,' : 'rgba(0,0,0,') + (rnd() * 0.05) + ')';
      x.fillRect(rnd() * c.width, rnd() * c.height, 2, 2);
    }
    // 가장자리 접지 비아 울타리 (EMC 보드 특징)
    var step = 4, viaR = 0.45 * ppm;
    function via(px, py) {
      x.fillStyle = 'rgba(255,255,255,0.18)'; x.beginPath(); x.arc(px, py, viaR * 1.7, 0, PI * 2); x.fill();
      x.fillStyle = 'rgba(0,0,0,0.45)'; x.beginPath(); x.arc(px, py, viaR * 0.8, 0, PI * 2); x.fill();
    }
    for (var vx = 7; vx <= w - 7; vx += step) { via(vx * ppm, 2.2 * ppm); via(vx * ppm, (d - 2.2) * ppm); }
    for (var vz = 7; vz <= d - 7; vz += step) { via(2.2 * ppm, vz * ppm); via((w - 2.2) * ppm, vz * ppm); }
    // 실크 외곽선
    x.strokeStyle = 'rgba(245,248,246,0.85)'; x.lineWidth = Math.max(1, 0.25 * ppm);
    x.strokeRect(3.4 * ppm, 3.4 * ppm, (w - 6.8) * ppm, (d - 6.8) * ppm);
    holes.forEach(function (h) {
      x.beginPath(); x.arc((h[0] + w / 2) * ppm, (h[1] + d / 2) * ppm, 3.6 * ppm, 0, PI * 2); x.stroke();
    });
    var fs = Math.max(2.4, Math.min(5, d * 0.05, w * 0.05)) * ppm;
    if (o.silkTitle) {
      x.fillStyle = 'rgba(248,250,248,0.95)';
      x.font = '700 ' + fs + 'px ' + FONT; x.textBaseline = 'top';
      x.fillText(String(o.silkTitle), 9 * ppm, 5.2 * ppm, (w * 0.55) * ppm);
      x.font = '400 ' + (fs * 0.55) + 'px ' + FONT;
      x.fillText('형태 예시 · 최종 설계 아님', 9 * ppm, 5.2 * ppm + fs * 1.15, (w * 0.5) * ppm);
    }
    if (o.silkWarn) {
      var wf = fs * 0.78; x.font = '800 ' + wf + 'px ' + FONT;
      var label = String(o.silkWarn), tw = Math.min(x.measureText(label).width, w * 0.42 * ppm);
      var bw = tw + wf * 2.4, bh = wf * 1.6, bx = (w - 9) * ppm - bw, by = 5 * ppm;
      x.fillStyle = 'rgba(250,250,246,0.97)';
      x.beginPath(); if (x.roundRect) x.roundRect(bx, by, bw, bh, wf * 0.25); else x.rect(bx, by, bw, bh); x.fill();
      // 경고 삼각형
      x.fillStyle = mc; x.beginPath();
      x.moveTo(bx + wf * 0.35, by + bh * 0.8); x.lineTo(bx + wf * 0.95, by + bh * 0.18); x.lineTo(bx + wf * 1.55, by + bh * 0.8); x.closePath(); x.fill();
      x.fillStyle = 'rgba(250,250,246,1)'; x.font = '900 ' + (wf * 0.62) + 'px ' + FONT; x.textAlign = 'center';
      x.fillText('!', bx + wf * 0.95, by + bh * 0.33);
      x.textAlign = 'left'; x.fillStyle = mc; x.font = '800 ' + wf + 'px ' + FONT; x.textBaseline = 'middle';
      x.fillText(label, bx + wf * 1.9, by + bh / 2 + wf * 0.04, tw);
    }
    var silk = canvasTex(c); silk.userData.disposable = true;
    silk.repeat.set(1 / W, 1 / D); silk.offset.set(0.5, 0.5);
    var topGeo = new THREE.ShapeGeometry(outline(), 20); topGeo.rotateX(-PI / 2);
    var maskMat = new THREE.MeshPhysicalMaterial({ map: silk, roughness: 0.55, metalness: 0, clearcoat: 0.2, clearcoatRoughness: 0.4 });
    var topMesh = mesh(topGeo, maskMat, 0, y1, 0); g.add(topMesh);

    // 아랫면: 전체 구리 접지면
    var cc = makeCanvas(Math.min(1024, w * 4), Math.min(1024, d * 4)), cx = cc.getContext('2d');
    cx.fillStyle = '#f2e6dc'; cx.fillRect(0, 0, cc.width, cc.height);
    for (var k = 0; k < cc.width * cc.height / 30; k++) {
      cx.fillStyle = (rnd() > 0.5 ? 'rgba(255,255,255,' : 'rgba(90,40,10,') + (rnd() * 0.12) + ')';
      cx.fillRect(rnd() * cc.width, rnd() * cc.height, 1 + rnd() * 3, 1);
    }
    var cppm = cc.width / w;
    cx.fillStyle = 'rgba(200,205,210,0.95)'; // 주석 도금 비아
    for (var bx2 = 7; bx2 <= w - 7; bx2 += step) { [2.2, d - 2.2].forEach(function (zz) { cx.beginPath(); cx.arc(bx2 * cppm, zz * cppm, 0.8 * cppm, 0, PI * 2); cx.fill(); }); }
    for (var bz2 = 7; bz2 <= d - 7; bz2 += step) { [2.2, w - 2.2].forEach(function (xx) { cx.beginPath(); cx.arc(xx * cppm, bz2 * cppm, 0.8 * cppm, 0, PI * 2); cx.fill(); }); }
    var ctex = canvasTex(cc); ctex.userData.disposable = true;
    ctex.repeat.set(1 / W, 1 / D); ctex.offset.set(0.5, 0.5);
    var botGeo = new THREE.ShapeGeometry(outline(), 20); botGeo.rotateX(PI / 2);
    var copperMat = new THREE.MeshStandardMaterial({ color: 0xb87333, map: ctex, metalness: 0.92, roughness: 0.36, side: THREE.FrontSide });
    var botMesh = mesh(botGeo, copperMat, 0, y0, 0); g.add(botMesh);
    botMesh.userData.isGroundPlane = true;

    // 모서리 M3 구멍 + 황동 패드 + 육각 지지대
    var padGeo = new THREE.RingGeometry(holeR, padR, 40); padGeo.rotateX(-PI / 2);
    var padGeoB = new THREE.RingGeometry(holeR, padR, 40); padGeoB.rotateX(PI / 2);
    var barrelGeo = new THREE.CylinderGeometry(holeR * 0.995, holeR * 0.995, T, 32, 1, true);
    var standoffH = Math.max(0.01, y0 - 0.001);
    var hexGeo = new THREE.CylinderGeometry(0.2887, 0.2887, standoffH, 6);
    var boreGeo = new THREE.CircleGeometry(0.13, 24); boreGeo.rotateX(-PI / 2);
    var holeMat = new THREE.MeshStandardMaterial({ color: 0xc49a45, metalness: 1, roughness: 0.35, side: THREE.DoubleSide });
    holes.forEach(function (h) {
      var hx = h[0] * U, hz = h[1] * U;
      g.add(mesh(padGeo, M.brass(), hx, y1 + 0.0012, hz));
      g.add(mesh(padGeoB, M.brass(), hx, y0 - 0.0012, hz));
      g.add(mesh(barrelGeo, holeMat, hx, y0 + T / 2, hz));
      if (so > 0) {
        var st = mesh(hexGeo, M.brass(), hx, standoffH / 2, hz); st.rotation.y = PI / 6; g.add(st);
        g.add(mesh(boreGeo, M.dark(), hx, standoffH + 0.0004, hz)); // 나사산 구멍(어두운 관통부)
      }
    });

    markAll(g, 'isBoardBase');
    g.userData.boardTopY = y1;
    g.userData.boardBottomY = y0;
    g.userData.wMm = w; g.userData.dMm = d;
    g.userData.holesMm = holes;
    applyTag(g, { id: 'board', name: '회로 기판', role: '부품을 올리고 배선하는 판입니다. 아랫면 전체가 구리 접지면입니다.', caution: '모서리 M3 나사 구멍 4곳은 금속 지지대로 기준판에 접지됩니다.' }, true);
    return g;
  }

  /* ------------------------------------------------------------------ */
  /* 4. 엣지 SMA 커넥터 (결합 방향 +Z, z = 0 이 보드 끝선)                    */
  /* ------------------------------------------------------------------ */
  function createSMA() {
    var g = new THREE.Group(); g.name = 'sma';
    var gold = M.gold();
    var axisY = 0.03;
    g.add(mesh(new THREE.BoxGeometry(0.95, 0.95, 0.2), gold, 0, axisY, 0.1)); // 사각 플랜지
    var barrelLen = 0.82;
    g.add(mesh(cylZ(0.3, barrelLen, 40), gold, 0, axisY, 0.2 + barrelLen / 2)); // 나사 배럴
    var ringGeo = new THREE.TorusGeometry(0.305, 0.014, 6, 36);
    for (var i = 0; i < 13; i++) { var r = mesh(ringGeo, gold, 0, axisY, 0.27 + i * 0.055); g.add(r); }
    g.add(mesh(cylZ(0.205, 0.04, 32), M.ptfe(), 0, axisY, 0.2 + barrelLen - 0.035)); // 유전체
    g.add(mesh(cylZ(0.06, 0.06, 16), gold, 0, axisY, 0.2 + barrelLen - 0.02)); // 중심 소켓
    g.add(mesh(cylZ(0.025, 0.065, 12), M.dark(), 0, axisY, 0.2 + barrelLen - 0.012));
    // 보드를 끼우는 접지 다리 (윗면 2, 아랫면 2) + 중심 핀
    var legGeo = new THREE.BoxGeometry(0.13, 0.03, 0.45);
    [-0.33, 0.33].forEach(function (lx) {
      g.add(mesh(legGeo, gold, lx, 0.015, -0.225));
      g.add(mesh(legGeo, gold, lx, -0.16 - 0.015, -0.225));
    });
    g.add(mesh(new THREE.BoxGeometry(0.076, 0.025, 0.42), gold, 0, 0.0125, -0.21));
    g.userData.matingDir = '+Z';
    return g;
  }

  /* ------------------------------------------------------------------ */
  /* 5. 바나나 잭 한 쌍 (빨강 +, 검정 −), 간격 19 mm                         */
  /* ------------------------------------------------------------------ */
  function bananaJack(color) {
    var j = new THREE.Group();
    j.add(mesh(new THREE.CylinderGeometry(0.62, 0.62, 0.22, 6), M.nickel(), 0, 0.11, 0)); // 육각 너트
    j.add(mesh(new THREE.CylinderGeometry(0.66, 0.66, 0.03, 32), M.nickel(), 0, 0.235, 0)); // 와셔
    var prof = [[0.001, 0], [0.55, 0], [0.55, 0.12], [0.62, 0.16], [0.62, 0.42], [0.47, 0.48], [0.47, 1.1], [0.52, 1.15], [0.52, 1.3], [0.24, 1.32], [0.21, 1.28], [0.21, 0.9], [0.001, 0.9]]
      .map(function (p) { return new THREE.Vector2(p[0], p[1]); });
    var body = new THREE.Mesh(new THREE.LatheGeometry(prof, 40),
      stdMat('banana-' + color, { color: color, metalness: 0, roughness: 0.32, side: THREE.DoubleSide }));
    body.position.y = 0.25; j.add(body);
    var sleeve = new THREE.CylinderGeometry(0.205, 0.205, 0.38, 24, 1, true);
    j.add(mesh(sleeve, stdMat('nickel-ds', { color: 0xc9ced3, metalness: 1, roughness: 0.3, side: THREE.DoubleSide }), 0, 0.25 + 1.1, 0));
    j.add(mesh(new THREE.CircleGeometry(0.2, 20).rotateX(-PI / 2), M.dark(), 0, 0.25 + 0.92, 0));
    var lip = mesh(new THREE.TorusGeometry(0.23, 0.025, 8, 32), M.nickel(), 0, 0.25 + 1.315, 0); lip.rotation.x = PI / 2; j.add(lip);
    // 가로 전선 구멍
    j.add(mesh(cylX(0.11, 0.98, 16), M.dark(), 0, 0.25 + 0.75, 0));
    return j;
  }
  function createBananaPair() {
    var g = new THREE.Group(); g.name = 'banana-pair';
    var red = bananaJack(0xc62828); red.position.x = -0.95; red.name = 'banana-red'; red.userData.polarity = '+';
    var blk = bananaJack(0x1c1c1e); blk.position.x = 0.95; blk.name = 'banana-black'; blk.userData.polarity = '-';
    g.add(red, blk);
    g.userData.spacingMm = 19;
    return g;
  }

  /* ------------------------------------------------------------------ */
  /* 6. 차폐형 RJ45 잭 (개구부 +Z, z = 0 이 앞면)                              */
  /* ------------------------------------------------------------------ */
  function createRJ45() {
    var g = new THREE.Group(); g.name = 'rj45';
    var W = 1.6, H = 1.35, D = 2.1, oW = 1.17, oY0 = 0.2, oY1 = 1.02, fD = 0.62;
    var plast = M.blackPlastic(), shield = M.nickel();
    // 검정 하우징
    g.add(mesh(new THREE.BoxGeometry(W - 0.04, H - 0.02, D - fD), plast, 0, (H - 0.02) / 2, -fD - (D - fD) / 2));
    var side = (W - 0.04 - oW) / 2;
    [-1, 1].forEach(function (s) { g.add(mesh(new THREE.BoxGeometry(side, H - 0.02, fD), plast, s * (oW / 2 + side / 2), (H - 0.02) / 2, -fD / 2)); });
    g.add(mesh(new THREE.BoxGeometry(oW, H - 0.02 - oY1, fD), plast, 0, oY1 + (H - 0.02 - oY1) / 2, -fD / 2));
    g.add(mesh(new THREE.BoxGeometry(oW, oY0, fD), plast, 0, oY0 / 2, -fD / 2));
    g.add(mesh(new THREE.BoxGeometry(oW, oY1 - oY0, 0.02), M.dark(), 0, (oY0 + oY1) / 2, -fD + 0.012)); // 안쪽 벽
    g.add(mesh(new THREE.BoxGeometry(0.42, 0.16, 0.25), M.dark(), 0, oY0 - 0.06, -0.12)); // 걸쇠 홈
    // 금도금 접점 8개
    var cGeo = new THREE.BoxGeometry(0.04, 0.012, 0.46);
    for (var i = 0; i < 8; i++) {
      var cm = mesh(cGeo, M.gold(), -0.357 + i * 0.102, oY1 - 0.12, -0.36); cm.rotation.x = -0.42; g.add(cm);
    }
    // 금속 차폐 외피
    g.add(mesh(new THREE.BoxGeometry(W, 0.02, D), shield, 0, H, -D / 2));
    [-1, 1].forEach(function (s) { g.add(mesh(new THREE.BoxGeometry(0.02, H, D), shield, s * W / 2, H / 2, -D / 2)); });
    g.add(mesh(new THREE.BoxGeometry(W, H, 0.02), shield, 0, H / 2, -D));
    // 앞면 차폐 테두리
    var fz = 0.006;
    g.add(mesh(new THREE.BoxGeometry(W, H - oY1, 0.012), shield, 0, oY1 + (H - oY1) / 2, fz));
    [-1, 1].forEach(function (s) { g.add(mesh(new THREE.BoxGeometry(side + 0.02, oY1 - oY0 + 0.1, 0.012), shield, s * (oW / 2 + (side + 0.02) / 2), (oY0 + oY1) / 2, fz)); });
    // 상태 표시 LED (녹색·노랑)
    g.add(mesh(new THREE.BoxGeometry(0.2, 0.12, 0.02), new THREE.MeshStandardMaterial({ color: 0x3ad06a, emissive: 0x1d7a3a, emissiveIntensity: 0.6, roughness: 0.3 }), -W / 2 + 0.2, 0.1, 0.013));
    g.add(mesh(new THREE.BoxGeometry(0.2, 0.12, 0.02), new THREE.MeshStandardMaterial({ color: 0xf2c43a, emissive: 0x7a5a10, emissiveIntensity: 0.6, roughness: 0.3 }), W / 2 - 0.2, 0.1, 0.013));
    // 옆 차폐 고정 탭 (보드 관통) + 윗면 접지 스프링
    [-1, 1].forEach(function (s) {
      g.add(mesh(new THREE.BoxGeometry(0.03, 0.3, 0.32), shield, s * (W / 2 + 0.015), -0.1, -0.5));
      g.add(mesh(new THREE.BoxGeometry(0.03, 0.3, 0.32), shield, s * (W / 2 + 0.015), -0.1, -1.6));
      var sp = mesh(new THREE.BoxGeometry(0.22, 0.02, 0.35), shield, s * 0.45, H + 0.03, -0.25); sp.rotation.x = 0.15; g.add(sp);
    });
    g.userData.matingDir = '+Z';
    return g;
  }

  /* ------------------------------------------------------------------ */
  /* 7. 나사 단자대 (녹색, 전선 입구 +Z)                                       */
  /* ------------------------------------------------------------------ */
  function createScrewTB(pins, pitchMm) {
    pins = Math.max(1, Math.round(num(pins, 2))); var p = num(pitchMm, 5.08) * U;
    var W = pins * p, H = 1.0, D = 0.85;
    var g = new THREE.Group(); g.name = 'screw-tb';
    var green = M.plastic(0x1f8a4c, 0.48);
    g.add(mesh(rbox(W, H * 0.62, D, 0.03, 0.015), green, 0, 0, 0)); // 앞쪽 낮은 부분
    g.add(mesh(rbox(W, H, D * 0.62, 0.03, 0.015), green, 0, 0, -D * 0.19)); // 뒤쪽 나사 탑
    var ringGeo = new THREE.RingGeometry(0.115, 0.158, 28); ringGeo.rotateX(-PI / 2);
    var headGeo = new THREE.CylinderGeometry(0.115, 0.115, 0.03, 28);
    var slotGeo = new THREE.BoxGeometry(0.2, 0.02, 0.035);
    var holeGeo = new THREE.BoxGeometry(0.33, 0.3, 0.012);
    for (var i = 0; i < pins; i++) {
      var x = -W / 2 + p * (i + 0.5), sz = -D * 0.19;
      g.add(mesh(ringGeo, M.dark(), x, H + 0.0008, sz));
      g.add(mesh(headGeo, M.nickel(), x, H - 0.012, sz));
      var sl = mesh(slotGeo, M.dark(), x, H + 0.0035, sz); sl.rotation.y = 0.5; g.add(sl);
      g.add(mesh(holeGeo, M.dark(), x, 0.3, D / 2 + 0.002)); // 전선 입구
      g.add(mesh(new THREE.BoxGeometry(0.26, 0.05, 0.014), M.nickel(), x, 0.39, D / 2 + 0.004)); // 클램프 판
      if (i > 0) g.add(mesh(new THREE.BoxGeometry(0.03, 0.06, D * 0.62), green, x - p / 2, H + 0.03, sz)); // 칸막이
    }
    g.userData.wireDir = '+Z';
    return g;
  }

  /* ------------------------------------------------------------------ */
  /* 8. 릴레이                                                             */
  /* ------------------------------------------------------------------ */
  function relayLabel() {
    var c = makeCanvas(256, 128), x = c.getContext('2d');
    x.strokeStyle = 'rgba(235,238,236,0.85)'; x.fillStyle = 'rgba(235,238,236,0.85)'; x.lineWidth = 3;
    x.strokeRect(14, 30, 34, 56); // 코일 기호
    x.beginPath(); x.moveTo(14, 86); x.lineTo(48, 30); x.stroke();
    x.beginPath(); x.moveTo(70, 80); x.lineTo(110, 52); x.stroke(); // 접점 기호
    x.beginPath(); x.arc(70, 80, 4, 0, PI * 2); x.fill(); x.beginPath(); x.arc(114, 80, 4, 0, PI * 2); x.fill();
    x.font = '700 22px ' + FONT; x.fillText('RELAY', 130, 54);
    x.font = '400 17px ' + FONT; x.fillText('COIL 5 VDC', 130, 82);
    return canvasTex(c);
  }
  function createRelay(wMm, dMm, hMm, color) {
    var W = num(wMm, 29) * U, D = num(dMm, 12.7) * U, H = num(hMm, 15.7) * U;
    var col = (color == null) ? 0x222831 : color;
    var g = new THREE.Group(); g.name = 'relay';
    var body = M.plastic(col, 0.42);
    var base = 0.04;
    g.add(mesh(rbox(W, H * 0.86, D, 0.06, 0.02), body, 0, base, 0));
    g.add(mesh(rbox(W - 0.03, H * 0.14, D - 0.03, 0.05, Math.min(0.05, H * 0.05)), body, 0, base + H * 0.86 - 0.005, 0)); // 경사 윗뚜껑
    g.add(mesh(new THREE.BoxGeometry(W + 0.006, 0.012, D + 0.006), M.dark(), 0, base + H * 0.84, 0)); // 이음선
    var lab = topDecal(W * 0.8, D * 0.7, relayLabel(), base + H + 0.0015); g.add(lab);
    var footGeo = new THREE.BoxGeometry(0.12, base, 0.12);
    [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(function (s) { g.add(mesh(footGeo, M.blackPlastic(), s[0] * (W / 2 - 0.1), base / 2, s[1] * (D / 2 - 0.1))); });
    var pinGeo = new THREE.BoxGeometry(0.05, 0.05, 0.03);
    for (var i = 0; i < 4; i++) { [-1, 1].forEach(function (s) { g.add(mesh(pinGeo, M.tin(), -W * 0.35 + i * W * 0.233, 0.02, s * (D / 2 - 0.01))); }); }
    return g;
  }

  /* ------------------------------------------------------------------ */
  /* 9. 공심 코일 (진짜 나선, 축 = X, 플랜지가 보드에 닿음)                        */
  /* ------------------------------------------------------------------ */
  function createAirCoil(diameterMm, lengthMm, turns) {
    var R = num(diameterMm, 20) * U / 2, L = num(lengthMm, 36) * U, N = Math.max(1, num(turns, 16));
    var wireR = Math.min(0.065, (L / N) * 0.34);
    var flangeR = R + 0.18, axisY = flangeR;
    var g = new THREE.Group(); g.name = 'air-coil';
    // 보빈 (반투명 아이보리)
    var bob = new THREE.MeshStandardMaterial({ color: 0xefe4c8, roughness: 0.45, metalness: 0, transparent: true, opacity: 0.58, depthWrite: false });
    g.add(mesh(cylX(R - wireR * 1.05, L + 0.12, 48), bob, 0, axisY, 0));
    var flMat = new THREE.MeshStandardMaterial({ color: 0xe9dcbc, roughness: 0.5, transparent: true, opacity: 0.8 });
    [-1, 1].forEach(function (s) { g.add(mesh(cylX(flangeR, 0.1, 48), flMat, s * (L / 2 + wireR + 0.08), axisY, 0)); });
    // 나선 권선
    var pts = [], seg = Math.round(N * 36);
    for (var i = 0; i <= seg; i++) {
      var t = i / seg, a = 2 * PI * N * t;
      pts.push(new THREE.Vector3(-L / 2 + L * t, axisY - R * Math.cos(a), R * Math.sin(a)));
    }
    var copper = M.copper();
    var helix = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), seg * 2, wireR, 8, false), copper);
    helix.name = 'winding'; g.add(helix);
    // 리드 2개 (아래로 꺾여 보드 관통)
    [-1, 1].forEach(function (s) {
      var ex = s * L / 2, ey = axisY - R;
      var lp = [[ex, ey, 0], [ex + s * 0.03, ey - 0.06, 0], [ex + s * 0.05, Math.max(0.02, ey * 0.4), 0], [ex + s * 0.05, -0.2, 0]]
        .map(function (q) { return new THREE.Vector3(q[0], q[1], q[2]); });
      g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(lp), 16, wireR, 8, false), copper));
    });
    g.userData.axis = 'X';
    return g;
  }

  /* ------------------------------------------------------------------ */
  /* 10. 대형 SMD 인덕터 / 공통모드 초크                                        */
  /* ------------------------------------------------------------------ */
  function createInductorChip(wMm, dMm, hMm, color) {
    var W = num(wMm, 28) * U, D = num(dMm, 28) * U, H = num(hMm, 18) * U;
    var col = (color == null) ? 0x2e343a : color;
    var g = new THREE.Group(); g.name = 'inductor';
    var ferrite = new THREE.MeshStandardMaterial({ color: col, roughness: 0.78, metalness: 0.15, map: noiseTex('#c8ccd0', 0.25, 'ferrite') });
    var hb = H * 0.42;
    g.add(mesh(rbox(W, hb, D, 0.08, 0.02), ferrite, 0, 0.01, 0)); // 아래 코어
    g.add(mesh(rbox(W * 0.985, H - hb - 0.01, D * 0.985, 0.1, 0.04), ferrite, 0, hb + 0.012, 0)); // 위 덮개 코어
    g.add(mesh(new THREE.BoxGeometry(W * 0.99, 0.008, D * 0.99), M.dark(), 0, hb + 0.008, 0)); // 코어 틈
    // 권선이 살짝 보이는 구리 띠 (앞뒤)
    [-1, 1].forEach(function (s) { g.add(mesh(new THREE.BoxGeometry(W * 0.5, hb * 0.35, 0.01), M.copper(), 0, hb * 0.55, s * (D / 2 + 0.004))); });
    // 은색 측면 단자 (±X)
    [-1, 1].forEach(function (s) {
      g.add(mesh(new THREE.BoxGeometry(0.025, H * 0.34, D * 0.62), M.tin(), s * (W / 2 + 0.012), H * 0.17 + 0.005, 0));
      g.add(mesh(new THREE.BoxGeometry(W * 0.18, 0.02, D * 0.62), M.tin(), s * (W / 2 - W * 0.09 + 0.012), 0.01, 0));
    });
    var c = makeCanvas(256, 256), x = c.getContext('2d');
    x.fillStyle = 'rgba(230,232,230,0.8)'; x.font = '700 46px ' + FONT; x.textAlign = 'center';
    x.fillText('L', 128, 116); x.font = '400 30px ' + FONT; x.fillText('POWER', 128, 160);
    x.beginPath(); x.arc(40, 40, 10, 0, PI * 2); x.fill();
    g.add(topDecal(W * 0.7, D * 0.7, canvasTex(c), H + 0.012));
    return g;
  }

  /* ------------------------------------------------------------------ */
  /* 11. 집적회로 (갈매기 날개 리드)                                            */
  /* ------------------------------------------------------------------ */
  function createIC(wMm, dMm, hMm, pinsPerSide) {
    var W = num(wMm, 6) * U, Dall = num(dMm, 5) * U, H = num(hMm, 1.75) * U, n = Math.max(1, Math.round(num(pinsPerSide, 4)));
    var lead = Math.min(0.1, Dall * 0.18), D = Math.max(0.05, Dall - 2 * lead);
    var g = new THREE.Group(); g.name = 'ic';
    var epoxy = M.plastic(0x26292d, 0.78);
    var stand = Math.min(0.012, H * 0.08);
    g.add(mesh(rbox(W, H - stand, D, 0.012, Math.min(0.01, H * 0.1)), epoxy, 0, stand, 0));
    var dot = mesh(new THREE.CircleGeometry(Math.min(W, D) * 0.08, 20).rotateX(-PI / 2), M.plastic(0x4a4f55, 0.9), -W / 2 + Math.min(W, D) * 0.18, H + 0.0008, D / 2 - Math.min(W, D) * 0.18);
    g.add(dot);
    var pitch = Math.min(0.127, W * 0.86 / n), lw = pitch * 0.33, lt = Math.min(0.02, H * 0.12);
    var yMid = H * 0.42;
    var sh = new THREE.BoxGeometry(lw, lt, lead * 0.35), dn = new THREE.BoxGeometry(lw, yMid, lt), ft = new THREE.BoxGeometry(lw, lt, lead * 0.5);
    for (var i = 0; i < n; i++) {
      var x = -pitch * (n - 1) / 2 + pitch * i;
      [-1, 1].forEach(function (s) {
        g.add(mesh(sh, M.tin(), x, yMid, s * (D / 2 + lead * 0.175)));
        g.add(mesh(dn, M.tin(), x, yMid / 2 + lt / 2, s * (D / 2 + lead * 0.35)));
        g.add(mesh(ft, M.tin(), x, lt / 2, s * (D / 2 + lead * 0.6)));
      });
    }
    return g;
  }

  /* ------------------------------------------------------------------ */
  /* 12. RF 차폐 캔                                                         */
  /* ------------------------------------------------------------------ */
  function createShieldCan(wMm, dMm, hMm) {
    var W = num(wMm, 31) * U, D = num(dMm, 31) * U, H = num(hMm, 3.5) * U, t = 0.02;
    var g = new THREE.Group(); g.name = 'shield-can';
    var tin = M.tin();
    // 아래 프레임 벽
    g.add(mesh(new THREE.BoxGeometry(W, H - 0.02, t), tin, 0, (H - 0.02) / 2, D / 2 - t / 2));
    g.add(mesh(new THREE.BoxGeometry(W, H - 0.02, t), tin, 0, (H - 0.02) / 2, -D / 2 + t / 2));
    g.add(mesh(new THREE.BoxGeometry(t, H - 0.02, D), tin, W / 2 - t / 2, (H - 0.02) / 2, 0));
    g.add(mesh(new THREE.BoxGeometry(t, H - 0.02, D), tin, -W / 2 + t / 2, (H - 0.02) / 2, 0));
    // 위 덮개 (환기 구멍 무늬)
    var c = makeCanvas(512, Math.round(512 * D / W)), x = c.getContext('2d');
    x.fillStyle = '#d4d8db'; x.fillRect(0, 0, c.width, c.height);
    for (var i = 0; i < 1400; i++) { x.strokeStyle = 'rgba(255,255,255,' + (rnd() * 0.12) + ')'; var yy = rnd() * c.height; x.beginPath(); x.moveTo(0, yy); x.lineTo(c.width, yy); x.stroke(); }
    x.fillStyle = 'rgba(25,30,34,0.85)';
    var gap = c.width / 14;
    for (var gx = gap; gx < c.width - gap * 0.5; gx += gap) for (var gy = gap; gy < c.height - gap * 0.5; gy += gap) {
      var cxp = c.width / 2, cyp = c.height / 2;
      if (Math.abs(gx - cxp) < c.width * 0.18 && Math.abs(gy - cyp) < c.height * 0.18) continue; // 흡착 집기 자리
      x.beginPath(); x.arc(gx, gy, gap * 0.18, 0, PI * 2); x.fill();
    }
    x.strokeStyle = 'rgba(80,88,94,0.6)'; x.lineWidth = 3; x.strokeRect(8, 8, c.width - 16, c.height - 16);
    var ctex = canvasTex(c); ctex.userData.disposable = true;
    var lidMat = new THREE.MeshStandardMaterial({ color: 0xffffff, map: ctex, metalness: 0.95, roughness: 0.32 });
    var lid = new THREE.Mesh(new THREE.BoxGeometry(W + 0.04, 0.02, D + 0.04), [tin, tin, lidMat, tin, tin, tin]);
    lid.position.y = H; g.add(lid);
    var sk = 0.12;
    g.add(mesh(new THREE.BoxGeometry(W + 0.04, sk, 0.01), tin, 0, H - sk / 2, D / 2 + 0.02));
    g.add(mesh(new THREE.BoxGeometry(W + 0.04, sk, 0.01), tin, 0, H - sk / 2, -D / 2 - 0.02));
    g.add(mesh(new THREE.BoxGeometry(0.01, sk, D + 0.04), tin, W / 2 + 0.02, H - sk / 2, 0));
    g.add(mesh(new THREE.BoxGeometry(0.01, sk, D + 0.04), tin, -W / 2 - 0.02, H - sk / 2, 0));
    var dimp = new THREE.SphereGeometry(0.025, 10, 8);
    [-0.3, 0.3].forEach(function (f) {
      g.add(mesh(dimp, tin, f * W, H - sk / 2, D / 2 + 0.022)); g.add(mesh(dimp, tin, f * W, H - sk / 2, -D / 2 - 0.022));
      g.add(mesh(dimp, tin, W / 2 + 0.022, H - sk / 2, f * D)); g.add(mesh(dimp, tin, -W / 2 - 0.022, H - sk / 2, f * D));
    });
    return g;
  }

  /* ------------------------------------------------------------------ */
  /* 13. 칩 저항·커패시터 (길이 방향 X)                                        */
  /* ------------------------------------------------------------------ */
  function createPassive(sizeCode, color) {
    var dims = String(sizeCode) === '2512' ? [6.4, 3.2, 0.9, 0.8] : [3.2, 1.6, 0.7, 0.5];
    var L = dims[0] * U, Wd = dims[1] * U, H = dims[2] * U, cap = dims[3] * U;
    var col = (color == null) ? 0x2a2f36 : color;
    var g = new THREE.Group(); g.name = 'passive-' + sizeCode;
    g.add(mesh(new THREE.BoxGeometry(L - 2 * cap + 0.002, H * 0.94, Wd * 0.98), M.plastic(col, 0.6), 0, H * 0.47 + 0.001, 0));
    [-1, 1].forEach(function (s) { g.add(mesh(new THREE.BoxGeometry(cap, H, Wd), M.tin(), s * (L / 2 - cap / 2), H / 2, 0)); });
    return g;
  }

  /* ------------------------------------------------------------------ */
  /* 14. 계측기 상자 (LibreVNA, 전원 장치, 시험 대상, PC)                       */
  /* ------------------------------------------------------------------ */
  function createInstrumentBox(o) {
    o = o || {};
    var w = num(o.wMm, 160), d = num(o.dMm, 110), h = num(o.hMm, 45);
    var W = w * U, D = d * U, H = h * U, feet = 0.22;
    var bodyColor = (o.bodyColor == null) ? 0x243339 : o.bodyColor, accent = (o.accentColor == null) ? 0x197d71 : o.accentColor;
    var text = String(o.frontText || '');
    var g = new THREE.Group(); g.name = 'instrument';
    var shell = new THREE.MeshStandardMaterial({ color: bodyColor, roughness: 0.55, metalness: 0.3, map: noiseTex('#d8dcdf', 0.18, 'powder') });
    g.add(mesh(rbox(W, H, D, Math.min(0.25, W * 0.05), 0.05), shell, 0, feet, 0));
    // 고무 발
    var fg = new THREE.CylinderGeometry(0.28, 0.32, feet, 20);
    [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(function (s) { g.add(mesh(fg, M.rubber(), s[0] * (W / 2 - 0.5), feet / 2, s[1] * (D / 2 - 0.5))); });
    // 윗면 환기 슬롯
    var vc = makeCanvas(512, 256), vx = vc.getContext('2d');
    vx.fillStyle = 'rgba(0,0,0,0.55)';
    for (var i = 0; i < 18; i++) { vx.fillRect(60 + i * 22, 70, 9, 120); }
    var vent = topDecal(W * 0.6, D * 0.45, canvasTex(vc), feet + H + 0.002);
    vent.position.z = -D * 0.15; g.add(vent);

    // 앞 패널 인쇄
    var lower = text.toLowerCase();
    var isVNA = /vna|분석|analy/.test(lower), isPSU = /전원|psu|power|supply/.test(lower), isPC = /pc|컴퓨터|노트북|switch|스위치/.test(lower);
    var pw = W - 0.3, ph = H - 0.3, ppu = Math.min(160, 1600 / pw);
    var c = makeCanvas(pw * ppu, ph * ppu), x = c.getContext('2d');
    x.fillStyle = '#1b2427'; x.fillRect(0, 0, c.width, c.height);
    x.fillStyle = hexCss(accent); x.fillRect(0, 0, c.width, Math.max(4, c.height * 0.06));
    var hasDisplay = pw > 6;
    var dispW = hasDisplay ? c.width * 0.42 : 0, dispH = c.height * 0.56, dx0 = c.width * 0.05, dy0 = c.height * 0.22;
    if (hasDisplay) {
      x.fillStyle = '#0b1214'; x.fillRect(dx0, dy0, dispW, dispH);
      x.strokeStyle = 'rgba(120,150,150,0.4)'; x.lineWidth = 2; x.strokeRect(dx0, dy0, dispW, dispH);
      x.strokeStyle = 'rgba(102,217,192,0.15)'; x.lineWidth = 1;
      for (var gx = 1; gx < 8; gx++) { x.beginPath(); x.moveTo(dx0 + dispW * gx / 8, dy0); x.lineTo(dx0 + dispW * gx / 8, dy0 + dispH); x.stroke(); }
      for (var gy = 1; gy < 5; gy++) { x.beginPath(); x.moveTo(dx0, dy0 + dispH * gy / 5); x.lineTo(dx0 + dispW, dy0 + dispH * gy / 5); x.stroke(); }
      x.fillStyle = 'rgba(229,240,236,0.75)'; x.font = '600 ' + (dispH * 0.15) + 'px ' + FONT; x.textBaseline = 'middle';
      if (isPSU) { x.textAlign = 'center'; x.font = '700 ' + (dispH * 0.26) + 'px ' + FONT; x.fillText('--.- V', dx0 + dispW / 2, dy0 + dispH * 0.33); x.fillText('-.-- A', dx0 + dispW / 2, dy0 + dispH * 0.7); x.textAlign = 'left'; }
      else if (isVNA) { x.fillText('측정값 없음 (예시 화면)', dx0 + dispW * 0.06, dy0 + dispH * 0.5); }
      else if (isPC) { x.fillText('제어 프로그램', dx0 + dispW * 0.06, dy0 + dispH * 0.5); }
    }
    x.textBaseline = 'alphabetic'; x.textAlign = 'left';
    var tx0 = hasDisplay ? dx0 + dispW + c.width * 0.05 : c.width * 0.06;
    var fs = Math.min(c.height * 0.2, c.width * 0.07);
    x.fillStyle = '#eef4f2'; x.font = '700 ' + fs + 'px ' + FONT;
    x.fillText(text, tx0, c.height * 0.36, c.width - tx0 - c.width * 0.04);
    x.fillStyle = 'rgba(200,215,212,0.7)'; x.font = '400 ' + (fs * 0.5) + 'px ' + FONT;
    x.fillText('형태 예시', tx0, c.height * 0.36 + fs * 0.8);
    var ptex = canvasTex(c); ptex.userData.disposable = true;
    var panel = mesh(new THREE.PlaneGeometry(pw, ph), new THREE.MeshStandardMaterial({ map: ptex, roughness: 0.5, metalness: 0.1 }), 0, feet + H / 2, D / 2 + 0.003);
    g.add(panel);
    // 상태 LED + 포트 베젤 (실제 입체)
    var ports = [];
    var py = feet + H * 0.28;
    g.add(mesh(new THREE.SphereGeometry(0.07, 14, 10), new THREE.MeshStandardMaterial({ color: 0x5fe08a, emissive: 0x2fc060, emissiveIntensity: 1.2 }), tx0 / ppu - pw / 2 + 0.1, feet + H * 0.72, D / 2 + 0.02));
    g.add(mesh(new THREE.SphereGeometry(0.07, 14, 10), new THREE.MeshStandardMaterial({ color: 0x7fd8ff, emissive: 0x2b8fc4, emissiveIntensity: 0.8 }), tx0 / ppu - pw / 2 + 0.32, feet + H * 0.72, D / 2 + 0.02));
    if (isPSU) {
      var bp = createBananaPair(); bp.rotation.x = PI / 2; bp.scale.setScalar(0.8); bp.position.set(W / 2 - 1.6, py + 0.1, D / 2); g.add(bp);
      ports.push(new THREE.Vector3(W / 2 - 1.6 - 0.76, py + 0.1, D / 2 + 1.2), new THREE.Vector3(W / 2 - 1.6 + 0.76, py + 0.1, D / 2 + 1.2));
    } else {
      var nP = isPC ? 1 : 2;
      for (var k = 0; k < nP; k++) {
        var px = W / 2 - 0.9 - k * 1.3;
        g.add(mesh(cylZ(0.42, 0.06, 32), M.nickel(), px, py, D / 2 + 0.03));
        if (isPC) {
          g.add(mesh(new THREE.BoxGeometry(0.6, 0.45, 0.04), M.dark(), px, py, D / 2 + 0.06));
        } else {
          g.add(mesh(cylZ(0.3, 0.6, 32), M.gold(), px, py, D / 2 + 0.33));
          g.add(mesh(cylZ(0.2, 0.02, 24), M.ptfe(), px, py, D / 2 + 0.635));
        }
        ports.push(new THREE.Vector3(px, py, D / 2 + 0.65));
      }
    }
    g.userData.frontPorts = ports; // 로컬 좌표: 케이블 시작점으로 쓰기 좋음
    g.userData.heightY = feet + H;
    return g;
  }

  /* ------------------------------------------------------------------ */
  /* 15. 동축 감쇠기 (축 = Z, 원점 = 중심)                                     */
  /* ------------------------------------------------------------------ */
  function createAttenuator(label) {
    var lab = String(label == null ? '20 dB' : label);
    var g = new THREE.Group(); g.name = 'attenuator';
    var bodyLen = 1.7;
    g.add(mesh(cylZ(0.4, bodyLen, 6), M.nickel(), 0, 0, 0));
    // 인쇄 띠
    var c = makeCanvas(256, 512), x = c.getContext('2d');
    x.fillStyle = '#1e2a2e'; x.fillRect(0, 0, 256, 512);
    x.fillStyle = '#f2f5f3';
    for (var k = 0; k < 3; k++) {
      x.save(); x.translate(42 + k * 86, 256); x.rotate(-PI / 2);
      x.font = '800 54px ' + FONT; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(lab, 0, -8);
      x.font = '400 26px ' + FONT; x.fillText('50 Ω · 감쇠기', 0, 30);
      x.restore();
    }
    var t = canvasTex(c); t.userData.disposable = true;
    var bandGeo = new THREE.CylinderGeometry(0.407, 0.407, 1.05, 6, 1, true); bandGeo.rotateX(PI / 2);
    g.add(mesh(bandGeo, new THREE.MeshStandardMaterial({ map: t, roughness: 0.5, metalness: 0.2, side: THREE.DoubleSide }), 0, 0, 0));
    // 수(+Z): 금색 육각 너트
    g.add(mesh(cylZ(0.42, 0.42, 6), M.gold(), 0, 0, bodyLen / 2 + 0.21));
    g.add(mesh(cylZ(0.24, 0.02, 24), M.ptfe(), 0, 0, bodyLen / 2 + 0.43));
    g.add(mesh(cylZ(0.03, 0.12, 10), M.gold(), 0, 0, bodyLen / 2 + 0.47));
    // 암(−Z): 나사 배럴
    g.add(mesh(cylZ(0.3, 0.55, 32), M.gold(), 0, 0, -bodyLen / 2 - 0.275));
    var rg = new THREE.TorusGeometry(0.305, 0.013, 6, 32);
    for (var i = 0; i < 8; i++) g.add(mesh(rg, M.gold(), 0, 0, -bodyLen / 2 - 0.05 - i * 0.06));
    g.add(mesh(cylZ(0.2, 0.02, 24), M.ptfe(), 0, 0, -bodyLen / 2 - 0.56));
    g.userData.lengthUnits = bodyLen + 0.42 + 0.55;
    return g;
  }

  /* ------------------------------------------------------------------ */
  /* 16. 케이블                                                            */
  /* ------------------------------------------------------------------ */
  function createCable(pointsArray, radiusMm, color) {
    var pts = (pointsArray || []).map(function (p) { return Array.isArray(p) ? new THREE.Vector3(p[0], p[1], p[2]) : new THREE.Vector3(p.x, p.y, p.z); });
    if (pts.length < 2) pts = [new THREE.Vector3(0, 0, 0), new THREE.Vector3(0.01, 0, 0)];
    if (pts.length === 2) pts.splice(1, 0, pts[0].clone().lerp(pts[1], 0.5));
    var curve = new THREE.CatmullRomCurve3(pts, false, 'centripetal');
    var r = num(radiusMm, 2.5) * U;
    var segs = Math.max(48, Math.min(600, Math.round(curve.getLength() * 12)));
    var m = new THREE.Mesh(new THREE.TubeGeometry(curve, segs, r, 12, false),
      new THREE.MeshStandardMaterial({ color: (color == null) ? 0x222222 : color, roughness: 0.55, metalness: 0.05 }));
    m.name = 'cable';
    m.userData.isCable = true;
    return m;
  }

  /* ------------------------------------------------------------------ */
  /* 17. 기능 블록 테두리                                                    */
  /* ------------------------------------------------------------------ */
  function createBlockZone(wMm, dMm, colorHex) {
    var W = num(wMm, 30) * U, D = num(dMm, 30) * U, col = (colorHex == null) ? 0x66d9c0 : colorHex;
    var g = new THREE.Group(); g.name = 'block-zone';
    var y = 0.015, lw = 0.06, th = 0.006;
    var lineMat = new THREE.MeshStandardMaterial({ color: col, emissive: col, emissiveIntensity: 0.35, roughness: 0.6, transparent: true, opacity: 0.9 });
    g.add(mesh(new THREE.BoxGeometry(W, th, lw), lineMat, 0, y, D / 2 - lw / 2));
    g.add(mesh(new THREE.BoxGeometry(W, th, lw), lineMat, 0, y, -D / 2 + lw / 2));
    g.add(mesh(new THREE.BoxGeometry(lw, th, D - 2 * lw), lineMat, W / 2 - lw / 2, y, 0));
    g.add(mesh(new THREE.BoxGeometry(lw, th, D - 2 * lw), lineMat, -W / 2 + lw / 2, y, 0));
    var cl = Math.min(W, D) * 0.18, cw = lw * 2.2;
    [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(function (s) { // 모서리 꺾쇠
      g.add(mesh(new THREE.BoxGeometry(cl, th * 1.6, cw), lineMat, s[0] * (W / 2 - cl / 2), y + 0.002, s[1] * (D / 2 - cw / 2)));
      g.add(mesh(new THREE.BoxGeometry(cw, th * 1.6, cl), lineMat, s[0] * (W / 2 - cw / 2), y + 0.002, s[1] * (D / 2 - cl / 2)));
    });
    var fillG = new THREE.PlaneGeometry(W, D); fillG.rotateX(-PI / 2);
    var fill = mesh(fillG, new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0.07, depthWrite: false }), 0, y - 0.004, 0);
    fill.castShadow = false; g.add(fill);
    markAll(g, 'isBlockZone');
    return g;
  }

  window.GUIDE3D_PARTS = {
    version: 'D4-A 2026-12-11',
    unitMm: 10,
    tagPart: tagPart,
    createReferencePlate: createReferencePlate,
    createBoard: createBoard,
    createSMA: createSMA,
    createBananaPair: createBananaPair,
    createRJ45: createRJ45,
    createScrewTB: createScrewTB,
    createRelay: createRelay,
    createAirCoil: createAirCoil,
    createInductorChip: createInductorChip,
    createIC: createIC,
    createShieldCan: createShieldCan,
    createPassive: createPassive,
    createInstrumentBox: createInstrumentBox,
    createAttenuator: createAttenuator,
    createCable: createCable,
    createBlockZone: createBlockZone
  };
})();
