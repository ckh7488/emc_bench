/*
 * products-panel1.js — 설계 전 보드 3종(근접장 프로브·프리앰프, 콤 제너레이터, 공통 USB 제어 보드)
 *                      및 발룬·교정 보드 판넬 1 예시 부품 보강 (D4-Stage2)
 * 고전 <script> IIFE. fetch / ES 모듈 / CDN 없음. file:// 더블클릭에서 동작합니다.
 *
 * 기구 공통 규칙:
 *  - 1 Three.js 단위 = 10 mm. 금속 기준판 윗면 y = 0.
 *  - 모든 보드는 외함 없이 모서리 M3 황동 스페이서 15 mm (1.5 단위) 위에 놓입니다.
 *  - 보드 아랫면 전체는 구리 접지면이며, 모든 커넥터는 보드 가장자리에 배치합니다.
 */
(function () {
  'use strict';

  window.GUIDE3D_PRODUCTS = window.GUIDE3D_PRODUCTS || [];
  window.GUIDE3D_SCHEMATICS = window.GUIDE3D_SCHEMATICS || {};
  window.GUIDE3D_KICAD_CONFIGS = window.GUIDE3D_KICAD_CONFIGS || {};

  var SCHEM = window.GUIDE3D_SCHEMATICS;
  var U = 0.1; // 1 mm = 0.1 Three.js units
  var STANDOFF_MM = 15;
  var FONT = '"Malgun Gothic","Apple SD Gothic Neo","Segoe UI",sans-serif';

  /* --------------------------------------------------------------------------
   * SVG 회로도 생성 도우미 (ATLAS 팔레트, 440 × 210)
   * -------------------------------------------------------------------------- */
  function svgWrap(id, title, subtitle, desc, body) {
    return [
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 210" role="img" aria-label="' + title + '. ' + desc + '">',
      '  <title>' + title + '</title>',
      '  <desc>' + desc + '</desc>',
      '  <defs>',
      '    <marker id="' + id + '-arr" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" orient="auto">',
      '      <path d="M0 0l8 4-8 4z" fill="#197d71"/>',
      '    </marker>',
      '  </defs>',
      '  <rect x="0" y="0" width="440" height="210" rx="8" fill="#ffffff" stroke="#d9e1e4" stroke-width="1.2"/>',
      '  <g font-family="system-ui, \'Malgun Gothic\', sans-serif" fill="#172e33">',
      '    <text x="14" y="21" font-size="11.2" font-weight="700">' + title + '</text>',
      '    <text x="426" y="21" text-anchor="end" font-size="8.6" fill="#5f737b">' + subtitle + '</text>',
      '    <line x1="14" y1="29" x2="426" y2="29" stroke="#d9e1e4" stroke-width="1"/>',
      body,
      '  </g>',
      '</svg>'
    ].join('\n');
  }

  function svgBox(x, y, w, h, lines, opt) {
    opt = opt || {};
    var fill = opt.fill || (opt.accent ? '#eaf4f1' : (opt.warn ? '#fdf4ec' : (opt.dark ? '#172e33' : '#ffffff')));
    var stroke = opt.stroke || (opt.warn ? '#cf752d' : (opt.dark ? '#172e33' : '#197d71'));
    var textCol = opt.dark ? '#ffffff' : '#172e33';
    var subCol = opt.dark ? '#eaf4f1' : (opt.warn ? '#cf752d' : '#5f737b');
    var dash = opt.dashed ? ' stroke-dasharray="4 2"' : '';
    var y0 = y + h / 2 - (lines.length - 1) * 6.5 + 3.5;
    var tspans = lines.map(function (ln, idx) {
      var col = idx === 0 ? textCol : subCol;
      var fw = idx === 0 ? '700' : '500';
      var fs = idx === 0 ? '9.2' : '8.0';
      return '<tspan x="' + (x + w / 2) + '" dy="' + (idx ? 13 : 0) + '" fill="' + col + '" font-weight="' + fw + '" font-size="' + fs + '">' + ln + '</tspan>';
    }).join('');
    return '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="5" fill="' + fill + '" stroke="' + stroke + '" stroke-width="1.3"' + dash + '/>' +
           '<text x="' + (x + w / 2) + '" y="' + y0 + '" text-anchor="middle">' + tspans + '</text>';
  }

  function svgArrow(id, d, dashed) {
    return '<path d="' + d + '" fill="none" stroke="#197d71" stroke-width="1.7"' + (dashed ? ' stroke-dasharray="4 3"' : '') + ' marker-end="url(#' + id + '-arr)"/>';
  }

  function svgBanner(y, text, isWarn) {
    var fill = isWarn ? '#fdf4ec' : '#172e33';
    var stroke = isWarn ? '#cf752d' : '#172e33';
    var col = isWarn ? '#cf752d' : '#ffffff';
    return '<rect x="14" y="' + y + '" width="412" height="24" rx="4" fill="' + fill + '" stroke="' + stroke + '" stroke-width="1.2"/>' +
           '<text x="220" y="' + (y + 15.5) + '" text-anchor="middle" font-size="8.6" font-weight="700" fill="' + col + '">' + text + '</text>';
  }

  /* --------------------------------------------------------------------------
   * 3D 공통 소형 부품 생성 도우미
   * -------------------------------------------------------------------------- */
  function makeCanvasTex(THREE, w, h, drawFn) {
    if (typeof document === 'undefined') return null;
    var c = document.createElement('canvas');
    c.width = w;
    c.height = h;
    var ctx = c.getContext && c.getContext('2d');
    if (!ctx) return null;
    drawFn(ctx, w, h);
    var tex = new THREE.CanvasTexture(c);
    if (THREE.sRGBEncoding) tex.encoding = THREE.sRGBEncoding;
    tex.anisotropy = 4;
    tex.userData = { disposable: true };
    tex.needsUpdate = true;
    return tex;
  }

  function addTrace(THREE, parent, x1, z1, x2, z2, y, wMm, colorHex) {
    var dx = x2 - x1, dz = z2 - z1;
    var len = Math.sqrt(dx * dx + dz * dz);
    if (len < 0.005) return null;
    var mesh = new THREE.Mesh(
      new THREE.BoxGeometry(len, 0.014, (wMm || 0.7) * U),
      new THREE.MeshStandardMaterial({ color: colorHex || 0xd6a84a, metalness: 0.76, roughness: 0.28 })
    );
    mesh.position.set((x1 + x2) / 2, y + 0.008, (z1 + z2) / 2);
    mesh.rotation.y = -Math.atan2(dz, dx);
    parent.add(mesh);
    return mesh;
  }

  function createUsbC(THREE) {
    var g = new THREE.Group();
    g.name = 'usb-c-receptacle';
    var shellMat = new THREE.MeshStandardMaterial({ color: 0xc5ccd2, metalness: 0.85, roughness: 0.26 });
    var darkMat = new THREE.MeshStandardMaterial({ color: 0x121619, roughness: 0.85 });
    var tongueMat = new THREE.MeshStandardMaterial({ color: 0x262c32, roughness: 0.6 });
    var shell = new THREE.Mesh(new THREE.BoxGeometry(0.90, 0.32, 0.74), shellMat);
    shell.position.y = 0.16;
    g.add(shell);
    var cavity = new THREE.Mesh(new THREE.BoxGeometry(0.82, 0.22, 0.10), darkMat);
    cavity.position.set(0, 0.16, 0.34);
    g.add(cavity);
    var tongue = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.05, 0.32), tongueMat);
    tongue.position.set(0, 0.16, 0.20);
    g.add(tongue);
    // 결합 방향 +Z
    return g;
  }

  function createTactButton(THREE, capColor) {
    var g = new THREE.Group();
    g.name = 'tact-button';
    var baseMat = new THREE.MeshStandardMaterial({ color: 0x22272c, roughness: 0.6 });
    var metalMat = new THREE.MeshStandardMaterial({ color: 0xc2c8ce, metalness: 0.85, roughness: 0.28 });
    var capMat = new THREE.MeshStandardMaterial({ color: capColor || 0x1b2024, roughness: 0.48 });
    var base = new THREE.Mesh(new THREE.BoxGeometry(0.60, 0.22, 0.60), baseMat);
    base.position.y = 0.11;
    g.add(base);
    var topPlate = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.04, 0.62), metalMat);
    topPlate.position.y = 0.23;
    g.add(topPlate);
    var cap = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.18, 0.16, 20), capMat);
    cap.position.y = 0.32;
    g.add(cap);
    return g;
  }

  function createLed(THREE, colorHex, glow) {
    var g = new THREE.Group();
    var body = new THREE.Mesh(
      new THREE.BoxGeometry(0.32, 0.11, 0.16),
      new THREE.MeshStandardMaterial({ color: 0xe6eae8, roughness: 0.5 })
    );
    body.position.y = 0.055;
    g.add(body);
    var lens = new THREE.Mesh(
      new THREE.BoxGeometry(0.18, 0.08, 0.14),
      new THREE.MeshStandardMaterial({
        color: colorHex,
        emissive: colorHex,
        emissiveIntensity: glow ? 0.85 : 0.22,
        roughness: 0.28
      })
    );
    lens.position.y = 0.12;
    g.add(lens);
    return g;
  }

  function createHeader2x8(THREE) {
    var g = new THREE.Group();
    g.name = 'j-ctrl-2x8';
    var bodyMat = new THREE.MeshStandardMaterial({ color: 0x1c2126, roughness: 0.55, metalness: 0.08 });
    var darkMat = new THREE.MeshStandardMaterial({ color: 0x0d1013, roughness: 0.85 });
    var goldMat = new THREE.MeshStandardMaterial({ color: 0xd9b24c, metalness: 0.88, roughness: 0.22 });
    // 2x8 2.54 mm 박스 헤더 (폭 약 23.0 mm × 깊이 8.8 mm × 높이 8.6 mm)
    var W = 2.30, H = 0.86, D = 0.88;
    var outer = new THREE.Mesh(new THREE.BoxGeometry(W, H, D), bodyMat);
    outer.position.y = H / 2;
    g.add(outer);
    var recess = new THREE.Mesh(new THREE.BoxGeometry(W - 0.22, 0.52, D - 0.22), darkMat);
    recess.position.y = H - 0.24;
    g.add(recess);
    // 극성 키 홈 (앞면 중앙)
    var notch = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.50, 0.14), darkMat);
    notch.position.set(0, H - 0.24, D / 2 - 0.04);
    g.add(notch);
    var pinGeo = new THREE.BoxGeometry(0.064, 0.62, 0.064);
    for (var col = 0; col < 8; col++) {
      for (var row = 0; row < 2; row++) {
        var pin = new THREE.Mesh(pinGeo, goldMat);
        pin.position.set(-0.889 + col * 0.254, 0.56, -0.127 + row * 0.254);
        g.add(pin);
      }
    }
    return g;
  }

  function createOpenShieldFrame(THREE, wMm, dMm, hMm) {
    // 31x31 mm RF 차폐 프레임(벽면만 세워 내부 초고속 부품이 또렷이 보이도록 구성)
    var g = new THREE.Group();
    g.name = 'rf-shield-frame';
    var W = wMm * U, D = dMm * U, H = (hMm || 3.8) * U, t = 0.05;
    var tin = new THREE.MeshStandardMaterial({ color: 0xcfd5da, metalness: 0.88, roughness: 0.30 });
    var wallN = new THREE.Mesh(new THREE.BoxGeometry(W, H, t), tin); wallN.position.set(0, H / 2, -D / 2 + t / 2); g.add(wallN);
    var wallS = new THREE.Mesh(new THREE.BoxGeometry(W, H, t), tin); wallS.position.set(0, H / 2, D / 2 - t / 2); g.add(wallS);
    var wallW = new THREE.Mesh(new THREE.BoxGeometry(t, H, D), tin); wallW.position.set(-W / 2 + t / 2, H / 2, 0); g.add(wallW);
    var wallE = new THREE.Mesh(new THREE.BoxGeometry(t, H, D), tin); wallE.position.set(W / 2 - t / 2, H / 2, 0); g.add(wallE);
    // 위 테두리 립 + 덮개 걸림 클립 표현
    var lipW = 0.14;
    var lN = new THREE.Mesh(new THREE.BoxGeometry(W, 0.02, lipW), tin); lN.position.set(0, H, -D / 2 + lipW / 2); g.add(lN);
    var lS = new THREE.Mesh(new THREE.BoxGeometry(W, 0.02, lipW), tin); lS.position.set(0, H, D / 2 - lipW / 2); g.add(lS);
    var lW = new THREE.Mesh(new THREE.BoxGeometry(lipW, 0.02, D), tin); lW.position.set(-W / 2 + lipW / 2, H, 0); g.add(lW);
    var lE = new THREE.Mesh(new THREE.BoxGeometry(lipW, 0.02, D), tin); lE.position.set(W / 2 - lipW / 2, H, 0); g.add(lE);
    return g;
  }

  function createSot89Amp(THREE) {
    var g = new THREE.Group();
    g.name = 'gali-74-amp';
    var epoxy = new THREE.MeshStandardMaterial({ color: 0x202429, roughness: 0.65 });
    var tin = new THREE.MeshStandardMaterial({ color: 0xd2d7dc, metalness: 0.85, roughness: 0.28 });
    var body = new THREE.Mesh(new THREE.BoxGeometry(0.45, 0.15, 0.25), epoxy);
    body.position.y = 0.08;
    g.add(body);
    // 넓은 방열 접지 탭 (뒤쪽) + 다리 3개 (앞쪽)
    var tab = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.05, 0.16), tin);
    tab.position.set(0, 0.025, -0.17);
    g.add(tab);
    [-0.15, 0, 0.15].forEach(function (lx) {
      var leg = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.05, 0.14), tin);
      leg.position.set(lx, 0.025, 0.17);
      g.add(leg);
    });
    return g;
  }

  function createCrystalOsc(THREE) {
    var g = new THREE.Group();
    var cer = new THREE.MeshStandardMaterial({ color: 0x3a322d, roughness: 0.72 });
    var lid = new THREE.MeshStandardMaterial({ color: 0xd9be72, metalness: 0.84, roughness: 0.26 });
    var base = new THREE.Mesh(new THREE.BoxGeometry(0.70, 0.11, 0.50), cer);
    base.position.y = 0.055;
    g.add(base);
    var top = new THREE.Mesh(new THREE.BoxGeometry(0.64, 0.05, 0.44), lid);
    top.position.y = 0.135;
    g.add(top);
    return g;
  }

  function createBalunTransformer(THREE) {
    // Coilcraft WBC2-1TLC 1:2 광대역 RF 변압기 (약 5.8 × 5.8 × 3.8 mm)
    var g = new THREE.Group();
    g.name = 'balun-wbc2-1tlc';
    var baseMat = new THREE.MeshStandardMaterial({ color: 0x262b30, roughness: 0.62 });
    var coreMat = new THREE.MeshStandardMaterial({ color: 0x3b4046, roughness: 0.75, metalness: 0.22 });
    var wireMat = new THREE.MeshStandardMaterial({ color: 0xc97b38, metalness: 0.88, roughness: 0.30 });
    var goldMat = new THREE.MeshStandardMaterial({ color: 0xd8b152, metalness: 0.85, roughness: 0.25 });
    var base = new THREE.Mesh(new THREE.BoxGeometry(0.58, 0.08, 0.58), baseMat);
    base.position.y = 0.04;
    g.add(base);
    var core = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.26, 20), coreMat);
    core.rotation.z = Math.PI / 2;
    core.position.y = 0.22;
    g.add(core);
    [-0.08, 0.0, 0.08].forEach(function (wx) {
      var ring = new THREE.Mesh(new THREE.TorusGeometry(0.225, 0.018, 8, 20), wireMat);
      ring.rotation.y = Math.PI / 2;
      ring.position.set(wx, 0.22, 0);
      g.add(ring);
    });
    [-0.22, 0, 0.22].forEach(function (px) {
      [-0.28, 0.28].forEach(function (pz) {
        var pad = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.03, 0.10), goldMat);
        pad.position.set(px, 0.02, pz);
        g.add(pad);
      });
    });
    return g;
  }

  /* --------------------------------------------------------------------------
   * L자 좌표 자 (Ruler_L1 / Ruler_L2 · 45 × 45 mm, 팔 폭 10 mm, 5 mm 격자)
   * -------------------------------------------------------------------------- */
  function createRulerL(THREE, labelText, standoffMm) {
    var g = new THREE.Group();
    g.name = 'ruler-l-' + (labelText || 'L1');
    var L = 4.5, arm = 1.0, T = 0.16;
    var y0 = (standoffMm || 0) * U;

    // L자 윤곽: 위쪽 가로 팔(45x10 mm) + 왼쪽 세로 팔(10x45 mm)
    var s = new THREE.Shape();
    s.moveTo(-L / 2, -L / 2);
    s.lineTo(-L / 2 + arm, -L / 2);
    s.lineTo(-L / 2 + arm, L / 2 - arm);
    s.lineTo(L / 2, L / 2 - arm);
    s.lineTo(L / 2, L / 2);
    s.lineTo(-L / 2, L / 2);
    s.closePath();

    var bodyGeo = new THREE.ExtrudeGeometry(s, { depth: T, bevelEnabled: false });
    bodyGeo.rotateX(-Math.PI / 2);
    bodyGeo.translate(0, y0, 0);
    var mat = new THREE.MeshStandardMaterial({ color: 0x164c3d, roughness: 0.55, metalness: 0.05 });
    var mesh = new THREE.Mesh(bodyGeo, mat);
    g.add(mesh);

    // 윗면 5 mm 눈금 + A/B/C × 1/2/3 실크 인쇄 데칼
    var tex = makeCanvasTex(THREE, 360, 360, function (ctx, w, h) {
      ctx.clearRect(0, 0, w, h);
      // 가로 팔 (z = -L/2 .. -L/2 + arm -> canvas top y=0..80)
      ctx.fillStyle = '#164c3d';
      ctx.fillRect(0, 0, w, 80);
      ctx.fillRect(0, 0, 80, h);
      ctx.strokeStyle = '#f2f6f4';
      ctx.lineWidth = 3;
      // 5 mm 눈금 (45 mm = 360 px -> 8 px/mm -> 5 mm = 40 px)
      for (var i = 0; i <= 9; i++) {
        var p = i * 40;
        var tick = (i % 2 === 0) ? 24 : 14;
        ctx.beginPath(); ctx.moveTo(p, 80); ctx.lineTo(p, 80 - tick); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(80, p); ctx.lineTo(80 - tick, p); ctx.stroke();
      }
      ctx.fillStyle = '#ffffff';
      ctx.font = '700 22px ' + FONT;
      ctx.textAlign = 'center';
      ctx.fillText('1', 120, 34);
      ctx.fillText('2', 200, 34);
      ctx.fillText('3', 280, 34);
      ctx.fillText('A', 30, 130);
      ctx.fillText('B', 30, 210);
      ctx.fillText('C', 30, 290);
      ctx.font = '700 18px ' + FONT;
      ctx.fillText(labelText || 'L1', 40, 44);
    });
    if (tex) {
      var topPlane = new THREE.Mesh(
        new THREE.PlaneGeometry(L, L),
        new THREE.MeshStandardMaterial({ map: tex, transparent: true, roughness: 0.5, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 })
      );
      topPlane.rotation.x = -Math.PI / 2;
      topPlane.position.y = y0 + T + 0.005;
      g.add(topPlane);
    }

    if (standoffMm > 0) {
      var stMat = new THREE.MeshStandardMaterial({ color: 0xc89f48, metalness: 0.78, roughness: 0.30 });
      var stGeo = new THREE.CylinderGeometry(0.22, 0.22, y0, 6);
      [[-1.85, -1.85], [1.85, -1.85], [-1.85, 1.85]].forEach(function (pt) {
        var st = new THREE.Mesh(stGeo, stMat);
        st.position.set(pt[0], y0 / 2, pt[1]);
        g.add(st);
      });
    }
    return g;
  }

  /* --------------------------------------------------------------------------
   * 근접장 프로브 단품 (H20-1 / H10-1 / H05-1 / E-1 · 길이 115 mm)
   * -------------------------------------------------------------------------- */
  function createNearFieldProbe(THREE, PARTS, spec) {
    var g = new THREE.Group();
    g.name = 'probe-' + spec.id;
    var wMm = spec.wMm;
    var lenMm = 115;
    var W = wMm * U;
    var L = lenMm * U;
    var T = 0.16;
    var y0 = (spec.liftMm != null ? spec.liftMm : STANDOFF_MM) * U;
    var yTop = y0 + T;

    // 4층 프로브 막대 본체 (뒤쪽 82 mm 손잡이 + 앞쪽 루프/팁 헤드)
    var handleLen = (spec.type === 'E') ? 9.4 : (L - spec.loopDiaMm * U - 0.4);
    var handleZ = (L / 2) - handleLen / 2;
    var pcbMat = new THREE.MeshStandardMaterial({ color: 0x12493b, roughness: 0.52, metalness: 0.06 });
    var copperMat = new THREE.MeshStandardMaterial({ color: 0xc9823c, metalness: 0.88, roughness: 0.28 });
    var goldMat = new THREE.MeshStandardMaterial({ color: 0xdfb958, metalness: 0.82, roughness: 0.26 });

    var handle = new THREE.Mesh(new THREE.BoxGeometry(Math.min(W, 1.15), T, handleLen), pcbMat);
    handle.position.set(0, y0 + T / 2, handleZ);
    g.add(handle);

    // 하단 전체 구리 차폐면 표시
    var botCopper = new THREE.Mesh(new THREE.BoxGeometry(Math.min(W, 1.15) * 0.96, 0.015, handleLen * 0.96), copperMat);
    botCopper.position.set(0, y0 - 0.008, handleZ);
    botCopper.userData.isGroundPlane = true;
    g.add(botCopper);

    // 윗면 이름 + QR 코드 실크 데칼
    var tex = makeCanvasTex(THREE, 128, 512, function (ctx, cw, ch) {
      ctx.fillStyle = '#12493b';
      ctx.fillRect(0, 0, cw, ch);
      ctx.strokeStyle = 'rgba(245,250,248,0.85)';
      ctx.lineWidth = 4;
      ctx.strokeRect(6, 6, cw - 12, ch - 12);
      // QR 코드 블록 (하단)
      var qx = 24, qy = 330, qs = 80;
      ctx.fillStyle = '#ffffff';
      ctx.fillRect(qx, qy, qs, qs);
      ctx.fillStyle = '#12181c';
      var cell = 8;
      for (var r = 1; r < 9; r++) {
        for (var c2 = 1; c2 < 9; c2++) {
          if (((r * 7 + c2 * 13 + spec.seed) % 3) === 0 || (r <= 3 && c2 <= 3) || (r <= 3 && c2 >= 6) || (r >= 6 && c2 <= 3)) {
            ctx.fillRect(qx + c2 * cell, qy + r * cell, cell - 1, cell - 1);
          }
        }
      }
      // 이름 실크 (세로 회전)
      ctx.save();
      ctx.translate(cw / 2, 180);
      ctx.rotate(-Math.PI / 2);
      ctx.fillStyle = '#ffffff';
      ctx.font = '800 34px ' + FONT;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(spec.label, 0, -10);
      ctx.font = '600 18px ' + FONT;
      ctx.fillStyle = '#bfeae0';
      ctx.fillText(spec.subLabel, 0, 22);
      ctx.restore();
    });
    if (tex) {
      var silk = new THREE.Mesh(
        new THREE.PlaneGeometry(Math.min(W, 1.15) * 0.94, handleLen * 0.94),
        new THREE.MeshStandardMaterial({ map: tex, roughness: 0.5 })
      );
      silk.rotation.x = -Math.PI / 2;
      silk.position.set(0, yTop + 0.004, handleZ);
      g.add(silk);
    }

    // 앞쪽 루프(H20/H10/H05) 또는 노출 전기장 팁(E-1)
    if (spec.type === 'H') {
      var outerR = (spec.loopDiaMm * U) / 2;
      var innerR = Math.max(0.14, outerR - 0.18);
      var loopZ = -L / 2 + outerR + 0.05;
      var ringShape = new THREE.Shape();
      ringShape.absarc(0, 0, outerR, 0, Math.PI * 2, false);
      var hole = new THREE.Path();
      hole.absarc(0, 0, innerR, 0, Math.PI * 2, true);
      ringShape.holes.push(hole);
      var loopGeo = new THREE.ExtrudeGeometry(ringShape, { depth: T, bevelEnabled: false, curveSegments: 32 });
      loopGeo.rotateX(-Math.PI / 2);
      var loopMesh = new THREE.Mesh(loopGeo, pcbMat);
      loopMesh.position.set(0, y0, loopZ);
      g.add(loopMesh);

      // 차폐 슬릿이 있는 동박 루프 링
      var cuRing = new THREE.Mesh(new THREE.TorusGeometry((outerR + innerR) / 2, 0.035, 8, 32, Math.PI * 1.92), copperMat);
      cuRing.rotation.x = Math.PI / 2;
      cuRing.rotation.z = 0.13;
      cuRing.position.set(0, yTop + 0.015, loopZ);
      g.add(cuRing);

      // 목 연결부
      var neckLen = Math.max(0.3, (handleZ - handleLen / 2) - (loopZ + outerR * 0.75));
      var neck = new THREE.Mesh(new THREE.BoxGeometry(0.42, T, neckLen + 0.35), pcbMat);
      neck.position.set(0, y0 + T / 2, loopZ + outerR + neckLen / 2 - 0.1);
      g.add(neck);
    } else {
      // E-1 전기장 노출 팁
      var taper = new THREE.Mesh(new THREE.BoxGeometry(0.38, T, 1.5), pcbMat);
      taper.position.set(0, y0 + T / 2, -L / 2 + 1.1);
      g.add(taper);
      var tip = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 0.04, 24), goldMat);
      tip.position.set(0, yTop + 0.015, -L / 2 + 0.30);
      g.add(tip);
      var tipPin = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.42, 12), goldMat);
      tipPin.rotation.x = Math.PI / 2;
      tipPin.position.set(0, y0 + T / 2, -L / 2 + 0.08);
      g.add(tipPin);
    }

    // 뒷끝 (+Z) 50 Ω 엣지 SMA 커넥터
    var sma = PARTS.createSMA();
    sma.position.set(0, yTop, L / 2);
    g.add(sma);

    // 기준판 위 전시용 15 mm 황동 M3 지지대 2개 (앞·뒤)
    if (y0 > 0.05) {
      var stMat = new THREE.MeshStandardMaterial({ color: 0xc89f48, metalness: 0.78, roughness: 0.30 });
      var stGeo = new THREE.CylinderGeometry(0.20, 0.20, y0, 6);
      [L / 2 - 1.2, handleZ - handleLen / 2 + 0.9].forEach(function (sz) {
        var st = new THREE.Mesh(stGeo, stMat);
        st.position.set(0, y0 / 2, sz);
        g.add(st);
      });
    }

    return g;
  }

  /* --------------------------------------------------------------------------
   * 재사용 보드 조립 함수 (제품 보기 + 사용 장면 공용)
   * -------------------------------------------------------------------------- */
  function buildPreampBoard(THREE, PARTS, highlightMap) {
    var g = new THREE.Group();
    g.name = 'preamp-gali74-board';
    var bd = PARTS.createBoard({
      wMm: 90,
      dMm: 60,
      thicknessMm: 1.6,
      standoffHeightMm: STANDOFF_MM,
      maskColor: 0x135344,
      silkTitle: 'PREAMP GALI-74+ 90×60',
      silkWarn: '자체 USB-C · 무전원 우회'
    });
    var topY = bd.userData.boardTopY || 1.66;
    g.add(bd);
    if (highlightMap) {
      PARTS.tagPart(bd, {
        id: 'preamp-pcb',
        name: '신호 증폭기 보드 (Preamp_GALI74 · 90 × 60 mm)',
        role: '판넬 1 (4층 기판) 설계 전 형태 예시입니다. 자체 USB-C 전원·제어, 저잡음 9 V 승압 전원, 무전원 우회 릴레이 2개, GALI-74+ 증폭기를 한 보드에 담았습니다.',
        caution: '전원이 꺼지거나 USB가 빠지면 릴레이 2개가 50 Ω 직통 우회 경로를 자동으로 유지합니다. 기준판 M3 스페이서 15 mm.'
      });
      highlightMap['preamp-pcb'] = bd;
    }

    function place(obj, x, z, yaw, info) {
      obj.position.set(x, topY, z);
      if (yaw) obj.rotation.y = yaw;
      if (info) {
        PARTS.tagPart(obj, info);
        if (highlightMap && info.id) highlightMap[info.id] = obj;
      }
      g.add(obj);
      return obj;
    }

    // 1) 좌우 엣지 50 Ω SMA (입력 -X, 출력 +X)
    var smaIn = place(PARTS.createSMA(), -4.5, 0.9, -Math.PI / 2, {
      id: 'preamp-sma-in',
      name: '증폭기 입력 나사식 동축 단자 (IN · 50 Ω SMA)',
      role: '근접장 프로브에서 나온 약한 고주파 신호가 들어오는 왼쪽 가장자리 입력 단자입니다.',
      caution: '강한 송신 신호를 바로 넣지 마세요. 약한 근접장 프로브 신호 전용입니다.',
      blockId: 'preamp-bypass'
    });
    var smaOut = place(PARTS.createSMA(), 4.5, 0.9, Math.PI / 2, {
      id: 'preamp-sma-out',
      name: '증폭기 출력 나사식 동축 단자 (OUT · 50 Ω SMA)',
      role: '증폭되거나 우회된 50 Ω 신호를 분석기(LibreVNA)로 보내는 오른쪽 가장자리 출력 단자입니다.',
      blockId: 'preamp-bypass'
    });

    // 2) 뒷변 (-Z) 자체 USB-C + 보호 + STM32F072 + MCP1661 10V 승압 + MIC5209 9V LDO
    var usbC = place(createUsbC(THREE), -2.4, -2.75, Math.PI, {
      id: 'preamp-usbc',
      name: '자체 USB-C 단자 (USB4105 · 전원·제어 겸용)',
      role: '측정용 PC와 USB-C 케이블 한 가닥으로 연결해 5 V 전원을 받고 증폭 켜기/우회 명령을 받습니다.',
      caution: '전원선 측정기(LISN) 제어 보드와 전원을 공유하지 않고 독립 USB-C로 동작합니다(활성 약 302 mA).',
      blockId: 'preamp-power'
    });
    place(PARTS.createIC(7.0, 7.0, 1.6, 12), -2.2, -1.2, 0, {
      id: 'preamp-mcu',
      name: '제어 칩 (STM32F072CBT6 · LQFP-48)',
      role: '드라이버 없는 USB 직렬 통신으로 PC 명령을 받아 우회 릴레이와 증폭기 전원을 켜고 끕니다.',
      blockId: 'preamp-power'
    });
    place(PARTS.createIC(3.0, 3.0, 1.1, 3), 0.2, -1.7, 0, {
      id: 'preamp-boost',
      name: '10 V 승압 변환기 (MCP1661) + 10 µH 인덕터',
      role: 'USB 5 V 전원을 10 V로 올려 저잡음 9 V 정전압기 앞단에 공급합니다. RF 경로와 최대한 띄워 배치합니다.',
      caution: '스위칭 잡음이 RF 선로에 타지 않도록 π형 필터와 MIC5209 9 V 정전압기를 거칩니다.',
      blockId: 'preamp-power'
    });
    place(PARTS.createInductorChip(4.2, 4.2, 2.0, 0x32383e), 1.1, -1.7, 0, {
      id: 'preamp-boost-l',
      name: '승압 인덕터 (SRN4018-100M · 10 µH)',
      role: 'MCP1661 승압 회로에서 에너지를 저장해 10 V를 만드는 차폐형 파워 인덕터입니다.',
      blockId: 'preamp-power'
    });
    place(PARTS.createIC(4.9, 3.9, 1.75, 4), 2.3, -1.7, 0, {
      id: 'preamp-ldo9v',
      name: '저잡음 9 V 정전압기 (MIC5209YM)',
      role: '승압된 10 V의 스위칭 리플을 깨끗하게 걸러 GALI-74+ 증폭기에 안정적인 9 V를 공급합니다.',
      blockId: 'preamp-power'
    });
    place(PARTS.createIC(9.9, 3.9, 1.75, 8), -0.4, -0.4, 0, {
      id: 'preamp-driver',
      name: '릴레이 구동 칩 (TBD62003)',
      role: 'STM32F072 제어 신호를 받아 고주파 우회 릴레이 2개의 5 V 코일을 구동합니다.',
      blockId: 'preamp-bypass'
    });

    // 3) 무전원 우회 릴레이 2개 (HF3 ×2) + 직통 50 Ω 우회선
    place(PARTS.createRelay(14.6, 7.0, 8.5, 0xd8d9d2), -2.5, 0.9, 0, {
      id: 'preamp-rly-in',
      name: '입력 무전원 우회 릴레이 (HF3 · 1462051-2)',
      role: '전원이 꺼지면 입력 SMA를 50 Ω 직통 우회 선로로 잇고, 켜면 GALI-74+ 증폭 경로로 보냅니다.',
      caution: 'USB가 빠져도 자동으로 50 Ω 수동 우회가 유지됩니다.',
      blockId: 'preamp-bypass'
    });
    place(PARTS.createRelay(14.6, 7.0, 8.5, 0xd8d9d2), 2.5, 0.9, 0, {
      id: 'preamp-rly-out',
      name: '출력 무전원 우회 릴레이 (HF3 · 1462051-2)',
      role: '입력 릴레이와 함께 동작해 우회 선로 또는 증폭기 출력을 출력 SMA로 연결합니다.',
      blockId: 'preamp-bypass'
    });
    // 앞쪽 직통 우회 50 Ω 선로
    addTrace(THREE, g, -4.3, 0.9, -3.2, 0.9, topY, 1.1, 0xd8b152);
    addTrace(THREE, g, -1.8, 1.3, -1.8, 2.1, topY, 1.1, 0x66d9c0);
    addTrace(THREE, g, -1.8, 2.1, 1.8, 2.1, topY, 1.1, 0x66d9c0);
    addTrace(THREE, g, 1.8, 2.1, 1.8, 1.3, topY, 1.1, 0x66d9c0);
    addTrace(THREE, g, 3.2, 0.9, 4.3, 0.9, topY, 1.1, 0xd8b152);

    // 4) GALI-74+ 증폭기 + 3단 댐핑 바이어스 티 (470 µH · 10 µH · 470 nH) + 1 nF 직류 차단
    place(createSot89Amp(THREE), 0.0, 0.75, 0, {
      id: 'preamp-gali74',
      name: '광대역 신호 증폭기 (GALI-74+ · 약 25 dB)',
      role: '약 4.8 V / 80 mA로 동작하며 근접장 프로브의 미세 잡음 신호를 크게 키워 분석기 바닥 잡음 위로 끌어올립니다.',
      caution: '50 MHz 미만 대역 이득과 잡음은 시제품에서 실측 검증합니다.',
      blockId: 'preamp-rf'
    });
    place(PARTS.createPassive('1206', 0xd1ad7a), -0.95, 0.75, 0, {
      id: 'preamp-c-in',
      name: '입력 직류 차단 커패시터 (1 nF 100 V C0G)',
      role: '증폭기 내부 직류 바이어스가 프로브 쪽으로 새어 나가지 않도록 막습니다.',
      blockId: 'preamp-rf'
    });
    place(PARTS.createPassive('1206', 0xd1ad7a), 0.95, 0.75, 0, {
      id: 'preamp-c-out',
      name: '출력 직류 차단 커패시터 (1 nF 100 V C0G)',
      role: '증폭기 출력에 실린 4.8 V 직류를 막고 고주파 신호만 출력 릴레이로 보냅니다.',
      blockId: 'preamp-rf'
    });
    // 3단 바이어스 티 코일 3개 (470 nH -> 10 uH -> 470 uH)
    var biasGrp = new THREE.Group();
    var l1 = PARTS.createPassive('1206', 0x456b80); l1.position.set(0.45, 0, 0.25); biasGrp.add(l1);
    var l2 = PARTS.createPassive('1206', 0x3b5870); l2.position.set(0.95, 0, -0.25); biasGrp.add(l2);
    var l3 = PARTS.createInductorChip(4.0, 4.0, 2.2, 0x2f353b); l3.position.set(1.75, 0, -0.60); biasGrp.add(l3);
    place(biasGrp, 0.2, 0.1, 0, {
      id: 'preamp-biastee',
      name: '3단 댐핑 바이어스 티 (470 nH · 10 µH · 470 µH)',
      role: '고주파 신호는 전원선으로 새지 않게 막으면서 9 V 직류 전류(80 mA)만 증폭기 출력 핀에 공급합니다.',
      blockId: 'preamp-rf'
    });
    addTrace(THREE, g, -1.8, 0.75, 1.8, 0.75, topY, 0.9, 0xd8b152);

    // 블록 테두리 존 (제품 보기일 때만)
    if (highlightMap) {
      var pz1 = PARTS.createBlockZone(66, 20, 0x577c96); pz1.position.set(-0.2, topY + 0.01, -1.65); g.add(pz1);
      var pz2 = PARTS.createBlockZone(80, 18, 0xcf752d); pz2.position.set(0.0, topY + 0.01, 1.45); g.add(pz2);
      var pz3 = PARTS.createBlockZone(30, 18, 0x197d71); pz3.position.set(0.2, topY + 0.01, 0.45); g.add(pz3);
    }

    g.userData.topY = topY;
    g.userData.smaIn = smaIn;
    g.userData.smaOut = smaOut;
    g.userData.usbC = usbC;
    return g;
  }

  function buildProbeCalLine(THREE, PARTS, highlightMap) {
    var g = new THREE.Group();
    g.name = 'probe-cal-line';
    var bd = PARTS.createBoard({
      wMm: 100,
      dMm: 65,
      thicknessMm: 1.6,
      standoffHeightMm: STANDOFF_MM,
      maskColor: 0x185c4a,
      silkTitle: 'PROBE CAL LINE 100×65',
      silkWarn: '50 Ω 교정 선로 (Thru·Open·Short)'
    });
    var topY = bd.userData.boardTopY || 1.66;
    g.add(bd);
    // 3개 50 Ω 기준 선로: Thru(위), Open(중간), Short(아래)
    [-1.4, 0.0, 1.4].forEach(function (lz, idx) {
      var sL = PARTS.createSMA(); sL.position.set(-5.0, topY, lz); sL.rotation.y = -Math.PI / 2; g.add(sL);
      if (idx === 0) {
        var sR = PARTS.createSMA(); sR.position.set(5.0, topY, lz); sR.rotation.y = Math.PI / 2; g.add(sR);
        addTrace(THREE, g, -4.8, lz, 4.8, lz, topY, 1.8, 0xd8b152);
      } else if (idx === 1) {
        addTrace(THREE, g, -4.8, lz, 2.2, lz, topY, 1.8, 0xd8b152);
      } else {
        addTrace(THREE, g, -4.8, lz, 2.6, lz, topY, 1.8, 0xd8b152);
        var shortBar = new THREE.Mesh(
          new THREE.BoxGeometry(0.18, 0.04, 0.65),
          new THREE.MeshStandardMaterial({ color: 0xd8b152, metalness: 0.85, roughness: 0.25 })
        );
        shortBar.position.set(2.65, topY + 0.02, lz);
        g.add(shortBar);
      }
    });
    if (highlightMap) {
      PARTS.tagPart(g, {
        id: 'probe-cal-line',
        name: '50 Ω 프로브 교정 선로 보드 (ProbeCalLine · 100 × 65 mm)',
        role: '통과(Thru)·개방(Open)·단락(Short) 50 Ω 선로 위에서 프로브 4종의 자기장·전기장 응답과 교정표를 만듭니다.',
        caution: '자기장 프로브는 단락에서, 전기장 프로브는 개방에서 신호가 크게 나와야 정상입니다. 기준판 M3 스페이서 15 mm.',
        blockId: 'probe-set'
      });
      highlightMap['probe-cal-line'] = g;
    }
    g.userData.topY = topY;
    return g;
  }

  function buildCombBoard(THREE, PARTS, highlightMap) {
    var g = new THREE.Group();
    g.name = 'comb-gen-board';
    var bd = PARTS.createBoard({
      wMm: 75,
      dMm: 55,
      thicknessMm: 1.6,
      standoffHeightMm: STANDOFF_MM,
      maskColor: 0x165446,
      silkTitle: 'COMB GEN 75×55',
      silkWarn: '부팅 기본 출력 OFF'
    });
    var topY = bd.userData.boardTopY || 1.66;
    g.add(bd);
    if (highlightMap) {
      PARTS.tagPart(bd, {
        id: 'comb-pcb',
        name: '콤 제너레이터 보드 (CombGen · 75 × 55 mm)',
        role: '판넬 1 (4층 1 oz) 설계 전 형태 예시입니다. 16/8/4/2/1 MHz 간격의 기준 신호를 내보내 측정 장비와 케이블 상태를 1분 안에 자가 점검합니다.',
        caution: '전원을 켰을 때 항상 출력이 꺼진(OFF) 상태로 시작합니다. 기준판 M3 스페이서 15 mm.'
      });
      highlightMap['comb-pcb'] = bd;
    }

    function place(obj, x, z, yaw, info) {
      obj.position.set(x, topY, z);
      if (yaw) obj.rotation.y = yaw;
      if (info) {
        PARTS.tagPart(obj, info);
        if (highlightMap && info.id) highlightMap[info.id] = obj;
      }
      g.add(obj);
      return obj;
    }

    // 왼쪽 끝 (-X): USB-C + 보호 + STM32F072 + 2개 AP2112K LDO (MCU용 + RF/ECL 전용 EN 풀다운)
    var usbC = place(createUsbC(THREE), -3.55, -0.6, -Math.PI / 2, {
      id: 'comb-usbc',
      name: 'USB-C 단자 (USB4105 · PC 제어 또는 보조배터리 전원)',
      role: 'PC에 USB-C 케이블 한 가닥으로 연결해 전원과 원격 제어를 함께 처리하거나, 보조배터리로 독립 동작할 수 있습니다.',
      caution: '전류 예산: 대기 약 25 mA, 출력 시 약 177 mA.',
      blockId: 'comb-power'
    });
    place(PARTS.createIC(7.0, 7.0, 1.6, 12), -2.0, -0.8, 0, {
      id: 'comb-mcu',
      name: '제어 칩 (STM32F072CBT6 · LQFP-48)',
      role: 'USB 명령과 앞면 버튼 4개를 읽어 주파수 간격(16/8/4/2/1 MHz), 파형(네모파/좁은 펄스), 출력 켜기/끄기를 제어합니다.',
      blockId: 'comb-power'
    });
    place(PARTS.createIC(3.0, 2.8, 1.1, 3), -2.5, 0.85, 0, {
      id: 'comb-ldo-mcu',
      name: '제어 칩 전용 3.3 V 정전압기 (AP2112K #1)',
      role: 'STM32F072와 상태 LED에 깨끗한 3.3 V를 상시 공급합니다.',
      blockId: 'comb-power'
    });
    place(PARTS.createIC(3.0, 2.8, 1.1, 3), -1.4, 0.85, 0, {
      id: 'comb-ldo-rf',
      name: '고주파 전용 3.3 V 정전압기 (AP2112K #2 · 부팅 꺼짐)',
      role: '제어 칩과 분리된 두 번째 정전압기입니다. 100 kΩ 풀다운 저항으로 부팅·리셋·USB 해제 시 항상 고주파 출력을 끕니다.',
      caution: '사용자가 출력 버튼이나 PC 명령을 내리기 전에는 절대 신호가 나오지 않습니다.',
      blockId: 'comb-power'
    });

    // 앞쪽 가장자리 (+Z): 6x6 mm 버튼 4개 + 상태 LED 8개
    var btnMeta = [
      { id: 'comb-btn-out', x: -2.6, col: 0xcf752d, name: '출력 켜기/끄기 버튼 (OUTPUT)', role: '보조배터리로 단독 쓸 때 고주파 출력을 켜거나 끕니다.' },
      { id: 'comb-btn-step', x: -1.65, col: 0x197d71, name: '주파수 간격 선택 버튼 (16/8/4/2/1 MHz)', role: '빗살 신호 간격을 16, 8, 4, 2, 1 MHz 순으로 바꿉니다.' },
      { id: 'comb-btn-wave', x: -0.7, col: 0x3b6078, name: '파형 선택 버튼 (네모파 / 좁은 펄스)', role: '홀수 고조파가 강한 네모파와 전 대역 빗살을 만드는 3–5 ns 좁은 펄스를 바꿉니다.' },
      { id: 'comb-btn-dfu', x: 0.25, col: 0x262c32, name: '펌웨어 갱신 버튼 (DFU)', role: 'USB를 통해 펌웨어를 갱신할 때 누르는 버튼입니다.' }
    ];
    btnMeta.forEach(function (b) {
      place(createTactButton(THREE, b.col), b.x, 2.05, 0, {
        id: b.id, name: b.name, role: b.role, blockId: 'comb-power'
      });
    });

    var ledGrp = new THREE.Group();
    var ledCols = [0xcf752d, 0x2ec46a, 0x2ec46a, 0x2ec46a, 0x2ec46a, 0x2ec46a, 0x66d9c0, 0x66d9c0];
    for (var li = 0; li < 8; li++) {
      var led = createLed(THREE, ledCols[li], li === 1 || li === 6);
      led.position.set(-2.75 + li * 0.44, 0, 0);
      ledGrp.add(led);
    }
    place(ledGrp, 0, 1.42, 0, {
      id: 'comb-leds',
      name: '상태 표시 LED 8개 (출력 · 5개 간격 · 2개 파형)',
      role: '현재 출력 켜짐 여부, 선택된 빗살 간격(16/8/4/2/1 MHz), 파형(네모파/펄스)을 눈으로 바로 확인합니다.',
      blockId: 'comb-power'
    });

    // 오른쪽 31x31 mm RF 차폐 프레임 내부: 16 MHz XO + SN74LV393 + 8:1 MUX + 펄스 성형 + MC10EPT20 + MC10EP16
    place(createOpenShieldFrame(THREE, 31, 31, 3.8), 1.45, -0.35, 0, {
      id: 'comb-shield',
      name: '31 × 31 mm 고주파 차폐 프레임',
      role: '발진기와 초고속 출력 회로에서 나오는 불필요한 복사 잡음을 가둬 50 Ω SMA 단자로만 정밀한 신호가 나가게 합니다.',
      blockId: 'comb-output'
    });

    place(createCrystalOsc(THREE), 0.45, -1.25, 0, {
      id: 'comb-xo',
      name: '16 MHz 정밀 발진기 (ASV-16.000MHZ · ±20 ppm)',
      role: '모든 빗살 주파수의 기준이 되는 16 MHz 수정 발진기입니다.',
      blockId: 'comb-clock'
    });
    place(PARTS.createIC(8.6, 5.8, 1.5, 7), 0.55, -0.25, 0, {
      id: 'comb-div',
      name: '이진 분주기 (SN74LV393) + 8:1 선택기 (SN74CBTLV3251)',
      role: '16 MHz를 2배씩 나눠 16·8·4·2·1 MHz 5개 주파수를 만들고 8:1 선택기로 하나를 고릅니다.',
      blockId: 'comb-clock'
    });
    place(PARTS.createIC(3.6, 3.0, 1.2, 3), 0.75, 0.70, 0, {
      id: 'comb-shaper',
      name: '좁은 펄스 성형 · 파형 선택 (SN74LVC1G08 · NC7SZ14 · 1G3157)',
      role: '약 3–5 나노초 폭의 좁은 펄스를 만들어 높은 주파수까지 빗살 고조파가 고르게 뻗도록 성형합니다.',
      blockId: 'comb-clock'
    });
    place(PARTS.createIC(4.9, 3.9, 1.5, 4), 1.95, -0.55, 0, {
      id: 'comb-ept20',
      name: '고속 신호 변환기 (MC10EPT20)',
      role: '일반 디지털 논리 신호를 초고속 차동 신호(LVPECL)로 변환합니다.',
      blockId: 'comb-output'
    });
    place(PARTS.createIC(4.9, 3.9, 1.5, 4), 1.95, 0.40, 0, {
      id: 'comb-ep16',
      name: '고속 출력 구동기 (MC10EP16 · LVPECL)',
      role: '매우 빠른 상승 시간으로 수백 MHz까지 선명한 빗살 스펙트럼을 구동합니다.',
      caution: '50 Ω 정합 저항 아래 2층 접지면 국부 제거(안티패드)를 적용해 고주파 반사를 줄입니다.',
      blockId: 'comb-output'
    });
    place(PARTS.createPassive('1206', 0xd1ad7a), 2.75, 0.40, 0, {
      id: 'comb-dcblock',
      name: '50 Ω 종단 · 100 pF 직류 차단 (1206 C0G)',
      role: '출력 임피던스를 50 Ω에 맞추고 직류 성분을 막아 SMA 단자로 안전하게 내보냅니다.',
      blockId: 'comb-output'
    });
    addTrace(THREE, g, 2.25, 0.40, 3.70, 0.40, topY, 1.0, 0xd8b152);

    // 오른쪽 끝 (+X): 50 Ω 엣지 SMA 출력
    var smaOut = place(PARTS.createSMA(), 3.75, 0.40, Math.PI / 2, {
      id: 'comb-sma',
      name: '50 Ω 기준 신호 출력 단자 (SMA)',
      role: '16/8/4/2/1 MHz 빗살 기준 신호를 동축 케이블로 분석기(LibreVNA)에 내보냅니다.',
      caution: '부팅 시 기본 꺼짐 상태입니다. 출력 ON 전 감쇠기나 분석기 한도를 확인하세요.',
      blockId: 'comb-output'
    });

    if (highlightMap) {
      var cz1 = PARTS.createBlockZone(34, 44, 0x577c96); cz1.position.set(-1.6, topY + 0.01, 0.35); g.add(cz1);
      var cz2 = PARTS.createBlockZone(15, 29, 0x197d71); cz2.position.set(0.65, topY + 0.01, -0.35); g.add(cz2);
      var cz3 = PARTS.createBlockZone(16, 29, 0xcf752d); cz3.position.set(2.25, topY + 0.01, -0.35); g.add(cz3);
    }

    g.userData.topY = topY;
    g.userData.usbC = usbC;
    g.userData.smaOut = smaOut;
    return g;
  }

  function buildCtrlBoard(THREE, PARTS, highlightMap, labelTitle) {
    var g = new THREE.Group();
    g.name = 'ctrl-common-board';
    var bd = PARTS.createBoard({
      wMm: 60,
      dMm: 45,
      thicknessMm: 1.6,
      standoffHeightMm: STANDOFF_MM,
      maskColor: 0x1b5e50,
      silkTitle: labelTitle || 'CTRL 60×45 (16P)',
      silkWarn: 'USB-C · 2×8 공통 헤더'
    });
    var topY = bd.userData.boardTopY || 1.66;
    g.add(bd);
    if (highlightMap) {
      PARTS.tagPart(bd, {
        id: 'ctrl-pcb',
        name: '공통 USB 제어 보드 (CTRL_1 · CTRL_2 · 60 × 45 mm)',
        role: '전원선 측정기(CTRL_1)와 통합 이더넷 측정기(CTRL_2)에 똑같이 쓰는 공통 2층 제어 보드입니다. H2-CTRL KiCad 배치 완료 후 자동으로 실물 3D로 전환됩니다.',
        caution: '무전원·USB 해제 시 모든 릴레이 출력이 꺼짐(안전 기본 상태)을 유지합니다. 기준판 M3 스페이서 15 mm.'
      });
      highlightMap['ctrl-pcb'] = bd;
    }

    function place(obj, x, z, yaw, info) {
      obj.position.set(x, topY, z);
      if (yaw) obj.rotation.y = yaw;
      if (info) {
        PARTS.tagPart(obj, info);
        if (highlightMap && info.id) highlightMap[info.id] = obj;
      }
      g.add(obj);
      return obj;
    }

    // 왼쪽 끝 (-X): USB-C + ESD + 필터 + AP2112K 3.3V LDO
    var usbC = place(createUsbC(THREE), -2.80, 0.0, -Math.PI / 2, {
      id: 'ctrl-usbc-port',
      name: 'USB-C 단자 (USB4105 · 5.1 kΩ 인식 저항)',
      role: '측정용 데스크톱 PC와 연결해 5 V 전원(열거 전 ≤100 mA, 활성 <500 mA)과 문자 명령을 주고받습니다.',
      caution: '양면 어느 방향으로 꽂아도 동작하도록 CC1/CC2 5.1 kΩ 저항을 갖추었습니다.',
      blockId: 'ctrl-usb'
    });
    place(PARTS.createIC(3.0, 2.8, 1.0, 3), -1.85, -0.55, 0, {
      id: 'ctrl-esd',
      name: 'USB 정전기 보호 소자 (USBLC6-2SC6) · 공통모드 필터',
      role: 'USB 데이터 선의 정전기와 잡음을 막아 측정 보드 간섭을 줄입니다.',
      blockId: 'ctrl-usb'
    });
    place(PARTS.createIC(3.0, 2.8, 1.1, 3), -1.85, 0.75, 0, {
      id: 'ctrl-ldo',
      name: '3.3 V 정전압기 (AP2112K-3.3)',
      role: 'USB 5 V를 안정적인 3.3 V로 낮춰 제어 칩과 아날로그 기준 전원에 공급합니다.',
      blockId: 'ctrl-usb'
    });

    // 중앙: STM32F072 LQFP-48 + DFU 버튼 + 상태 LED
    place(PARTS.createIC(7.0, 7.0, 1.6, 12), -0.30, -0.15, 0, {
      id: 'ctrl-stm32',
      name: '주 제어 칩 (STM32F072CBT6 · LQFP-48)',
      role: '외부 수정 발진기 없이 윈도우·리눅스에서 드라이버 없이 바로 인식되며, 보드 고유 번호(96비트)와 전압·전류·온도 4채널을 읽습니다.',
      blockId: 'ctrl-mcu'
    });
    place(createTactButton(THREE, 0x262c32), -0.45, 1.45, 0, {
      id: 'ctrl-dfu-btn',
      name: '펌웨어 갱신 버튼 (DFU)',
      role: '별도 프로그래머 없이 USB-C로 펌웨어를 바로 올릴 때 누릅니다.',
      blockId: 'ctrl-mcu'
    });
    var leds = new THREE.Group();
    leds.add(createLed(THREE, 0x2ec46a, true));
    var l2 = createLed(THREE, 0x66d9c0, true); l2.position.x = 0.48; leds.add(l2);
    place(leds, -1.55, 1.55, 0, {
      id: 'ctrl-status-leds',
      name: '전원 · 통신 상태 LED',
      role: '3.3 V 전원 정상과 PC 명령 수신 상태를 표시합니다.',
      blockId: 'ctrl-mcu'
    });

    // 오른쪽: TBD62003 7채널 드라이버 + 2×8 16핀 J_CTRL 헤더
    place(PARTS.createIC(10.0, 4.0, 1.75, 8), 1.05, -0.25, Math.PI / 2, {
      id: 'ctrl-tbd62003',
      name: '7채널 릴레이 구동 칩 (TBD62003AFWG)',
      role: '7개의 오픈드레인 출력(RLY_1~RLY_7)으로 전원선·이더넷 측정기의 5 V 릴레이 코일을 안전하게 구동합니다.',
      caution: '전원이 꺼지면 모든 출력이 끊어져(OFF) 측정기가 안전 기본 상태로 돌아갑니다.',
      blockId: 'ctrl-io'
    });
    var jCtrl = place(createHeader2x8(THREE), 2.30, 0.0, Math.PI / 2, {
      id: 'ctrl-jctrl',
      name: '공통 16핀 제어 헤더 (J_CTRL · 2×8 · 2.54 mm)',
      role: '전원(+5V, +3.3V, GND), 릴레이 7채널(RLY_1~7), 계측 4채널(전압·전류·온도 2개)을 한 케이블로 측정 보드에 연결합니다.',
      caution: 'LISN(+선·−선 개별 선택 포함 16핀)과 통합 ISN_T8(1~12핀 호환) 모두 같은 케이블로 연결합니다.',
      blockId: 'ctrl-io'
    });
    addTrace(THREE, g, -2.3, 0, -0.9, 0, topY, 0.6, 0xd8b152);
    addTrace(THREE, g, 0.2, 0, 1.8, 0, topY, 0.6, 0x66d9c0);

    if (highlightMap) {
      var z1 = PARTS.createBlockZone(18, 34, 0x577c96); z1.position.set(-2.05, topY + 0.01, 0); g.add(z1);
      var z2 = PARTS.createBlockZone(18, 34, 0x197d71); z2.position.set(-0.25, topY + 0.01, 0.2); g.add(z2);
      var z3 = PARTS.createBlockZone(21, 36, 0xcf752d); z3.position.set(1.75, topY + 0.01, 0); g.add(z3);
    }

    g.userData.topY = topY;
    g.userData.usbC = usbC;
    g.userData.jCtrl = jCtrl;
    return g;
  }

  /* --------------------------------------------------------------------------
   * Panel 1 발룬(Balun2P · 80×55) & 차동 교정(SOLT_100R · 80×55) 보드 상부 부품 장식
   * -------------------------------------------------------------------------- */
  function decorateBalun2PTop(THREE, PARTS, parent, topY) {
    // 1:2 발룬 2채널 (50 Ω 단일종단 SMA 2개 ↔ 100 Ω 차동 쌍 SMA 4개)
    [-1.2, 1.2].forEach(function (lz) {
      var sIn = PARTS.createSMA(); sIn.position.set(-4.0, topY, lz); sIn.rotation.y = -Math.PI / 2; parent.add(sIn);
      var tr = createBalunTransformer(THREE); tr.position.set(-0.6, topY, lz); parent.add(tr);
      var sP = PARTS.createSMA(); sP.position.set(4.0, topY, lz - 0.55); sP.rotation.y = Math.PI / 2; parent.add(sP);
      var sN = PARTS.createSMA(); sN.position.set(4.0, topY, lz + 0.55); sN.rotation.y = Math.PI / 2; parent.add(sN);
      addTrace(THREE, parent, -3.8, lz, -0.9, lz, topY, 1.1, 0xd8b152);
      addTrace(THREE, parent, -0.3, lz - 0.18, 1.4, lz - 0.55, topY, 0.75, 0x66d9c0);
      addTrace(THREE, parent, 1.4, lz - 0.55, 3.8, lz - 0.55, topY, 0.75, 0x66d9c0);
      addTrace(THREE, parent, -0.3, lz + 0.18, 1.4, lz + 0.55, topY, 0.75, 0x66d9c0);
      addTrace(THREE, parent, 1.4, lz + 0.55, 3.8, lz + 0.55, topY, 0.75, 0x66d9c0);
      // 1206 정합 보정 저항 패드
      var rPad = PARTS.createPassive('1206', 0x343a40); rPad.position.set(1.2, topY, lz); parent.add(rPad);
    });
  }

  function decorateSolt100Top(THREE, PARTS, parent, topY) {
    // 4개 교정 레인: Open(개방), Short(단락), 100 Ω Load(정밀 부하), 2x-Thru(직결)
    var lanes = [-1.65, -0.55, 0.55, 1.65];
    lanes.forEach(function (lz, idx) {
      var sL = PARTS.createSMA(); sL.position.set(-4.0, topY, lz); sL.rotation.y = -Math.PI / 2; parent.add(sL);
      if (idx === 0) {
        // Open
        addTrace(THREE, parent, -3.8, lz - 0.12, -0.6, lz - 0.12, topY, 0.6, 0xd8b152);
        addTrace(THREE, parent, -3.8, lz + 0.12, -0.6, lz + 0.12, topY, 0.6, 0xd8b152);
      } else if (idx === 1) {
        // Short
        addTrace(THREE, parent, -3.8, lz - 0.12, 0.2, lz - 0.12, topY, 0.6, 0xd8b152);
        addTrace(THREE, parent, -3.8, lz + 0.12, 0.2, lz + 0.12, topY, 0.6, 0xd8b152);
        var sh = new THREE.Mesh(
          new THREE.BoxGeometry(0.16, 0.04, 0.42),
          new THREE.MeshStandardMaterial({ color: 0xd8b152, metalness: 0.85, roughness: 0.25 })
        );
        sh.position.set(0.24, topY + 0.02, lz);
        parent.add(sh);
      } else if (idx === 2) {
        // 100 Ω 0.1% 차동 부하 (RG3216P-1000-B-T1)
        addTrace(THREE, parent, -3.8, lz - 0.12, 0.0, lz - 0.12, topY, 0.6, 0xd8b152);
        addTrace(THREE, parent, -3.8, lz + 0.12, 0.0, lz + 0.12, topY, 0.6, 0xd8b152);
        var r100 = PARTS.createPassive('1206', 0x264b6e);
        r100.rotation.y = Math.PI / 2;
        r100.position.set(0.25, topY, lz);
        parent.add(r100);
      } else {
        // 2x-Thru (양단 SMA 직결 차동 선로)
        var sR = PARTS.createSMA(); sR.position.set(4.0, topY, lz); sR.rotation.y = Math.PI / 2; parent.add(sR);
        addTrace(THREE, parent, -3.8, lz - 0.12, 3.8, lz - 0.12, topY, 0.65, 0x66d9c0);
        addTrace(THREE, parent, -3.8, lz + 0.12, 3.8, lz + 0.12, topY, 0.65, 0x66d9c0);
      }
    });
  }

  function buildBalun2PBoard(THREE, PARTS, highlightMap) {
    var g = new THREE.Group();
    g.name = 'balun2p-board';
    var bd = PARTS.createBoard({
      wMm: 80, dMm: 55, thicknessMm: 1.6, standoffHeightMm: STANDOFF_MM,
      maskColor: 0x1b4e5a, silkTitle: 'BALUN 1:2 (80×55)', silkWarn: '판넬 1 · 50↔100 Ω'
    });
    var topY = bd.userData.boardTopY || 1.66;
    g.add(bd);
    decorateBalun2PTop(THREE, PARTS, g, topY);
    g.userData.topY = topY;
    if (highlightMap) highlightMap['balun2p-board'] = g;
    return g;
  }

  function buildSolt100Board(THREE, PARTS, highlightMap) {
    var g = new THREE.Group();
    g.name = 'solt100r-board';
    var bd = PARTS.createBoard({
      wMm: 80, dMm: 55, thicknessMm: 1.6, standoffHeightMm: STANDOFF_MM,
      maskColor: 0x1e4c56, silkTitle: 'SOLT 100Ω (80×55)', silkWarn: '개방·단락·100Ω·2×Thru'
    });
    var topY = bd.userData.boardTopY || 1.66;
    g.add(bd);
    decorateSolt100Top(THREE, PARTS, g, topY);
    g.userData.topY = topY;
    if (highlightMap) highlightMap['solt100r-board'] = g;
    return g;
  }

  /* ==========================================================================
   * 1. 인라인 SVG 기능 블록 회로도 등록
   * ========================================================================== */

  // --- 근접장 프로브 4종 + 신호 증폭기(프리앰프) ---
  SCHEM['preamp-power'] = svgWrap('preamp-power', '자체 USB-C 전원 · 10 V 승압 · 저잡음 9 V 정전압기', 'Option 1 독립 제어 · ~302 mA',
    '자체 USB-C에서 5 V를 받아 STM32F072 제어 칩과 MCP1661 10 V 승압 회로를 구동하고, 파이 필터와 MIC5209 9 V 저잡음 정전압기를 거쳐 증폭기에 깨끗한 전원을 공급합니다.',
    svgBox(14, 44, 84, 78, ['USB-C 5 V', 'USB4105', '정전기 보호', '독립 전원'], { accent: true }) +
    svgBox(112, 44, 96, 40, ['제어 칩', 'STM32F072', 'USB 직렬·96비트 UID']) +
    svgBox(112, 92, 96, 44, ['10 V 승압', 'MCP1661 + 10 µH', 'RF 구역과 격리'], { warn: true }) +
    svgBox(224, 92, 90, 44, ['π형 잡음 필터', '스위칭 리플', '1차 제거']) +
    svgBox(330, 92, 96, 44, ['9 V 정전압기', 'MIC5209YM', '저잡음 80 mA'], { dark: true }) +
    svgArrow('preamp-power', 'M98 64H110') +
    svgArrow('preamp-power', 'M98 108H110') +
    svgArrow('preamp-power', 'M208 114H222') +
    svgArrow('preamp-power', 'M314 114H328') +
    svgBanner(154, '전원선 측정기(LISN)와 전원을 공유하지 않고 자체 USB-C로 동작 (대기 30 mA / 활성 302 mA)', false)
  );

  SCHEM['preamp-bypass'] = svgWrap('preamp-bypass', '무전원 우회 릴레이 2개 (HF3 ×2 · 자동 50 Ω 직통)', 'USB 해제 시 안전 우회',
    '입력과 출력에 고주파 릴레이 2개(HF3)를 배치해, 전원이 꺼지거나 USB 케이블이 빠지면 신호가 증폭기를 거치지 않고 50 Ω 우회 선로로 바로 통과합니다.',
    svgBox(14, 54, 72, 66, ['입력 단자', '50 Ω SMA', '프로브 연결'], { accent: true }) +
    svgBox(102, 54, 90, 66, ['입력 릴레이', 'HF3 #1', '꺼짐: 우회', '켜짐: 증폭'], { warn: true }) +
    svgBox(208, 42, 100, 36, ['50 Ω 직통 우회선', '무전원 기본 경로'], { accent: true }) +
    svgBox(208, 92, 100, 36, ['GALI-74+ 증폭', 'PC 명령 시 선택'], { dark: true }) +
    svgBox(324, 54, 102, 66, ['출력 릴레이 → OUT', 'HF3 #2 + 50 Ω SMA', '분석기(LibreVNA)'], { warn: true }) +
    svgArrow('preamp-bypass', 'M86 87H100') +
    svgArrow('preamp-bypass', 'M192 70L206 60') +
    svgArrow('preamp-bypass', 'M192 102L206 110', true) +
    svgArrow('preamp-bypass', 'M308 60L322 72') +
    svgArrow('preamp-bypass', 'M308 110L322 100', true) +
    svgBanner(152, '강한 신호 탐색 시에는 릴레이를 꺼 우회로 먼저 측정하고, 약한 신호에서만 증폭을 켭니다', false)
  );

  SCHEM['preamp-rf'] = svgWrap('preamp-rf', 'GALI-74+ 광대역 증폭기 · 3단 댐핑 바이어스 티', '4.8 V / 80 mA · 1 nF 직류 차단',
    '입출력 1 nF 100 V 커패시터로 직류를 차단하고, 470 nH·10 µH·470 µH 3단 댐핑 바이어스 티로 넓은 대역에서 고주파 누설 없이 전류를 공급합니다.',
    svgBox(14, 52, 78, 62, ['입력 차단', '1 nF 100 V', 'C0G 1206'], { accent: true }) +
    svgBox(108, 52, 104, 62, ['GALI-74+ 증폭기', '약 25 dB 이득', '동작 4.8 V / 80 mA'], { dark: true }) +
    svgBox(228, 52, 84, 62, ['출력 차단', '1 nF 100 V', 'C0G 1206'], { accent: true }) +
    svgBox(328, 52, 98, 62, ['출력 릴레이', '50 Ω 정합', '분석기로 전달']) +
    svgBox(140, 126, 200, 34, ['3단 댐핑 바이어스 티 (9 V → 4.8 V)', '470 nH · 10 µH · 470 µH 직렬'], { warn: true }) +
    svgArrow('preamp-rf', 'M92 83H106') +
    svgArrow('preamp-rf', 'M212 83H226') +
    svgArrow('preamp-rf', 'M312 83H326') +
    svgArrow('preamp-rf', 'M218 126V114', true) +
    svgBanner(170, '50 MHz 미만 대역 이득·잡음과 전체 우회 손실은 시제품 제작 후 실측 검증 예정', true)
  );

  SCHEM['probe-set'] = svgWrap('probe-set', '근접장 프로브 4종 · 50 Ω 교정 선로 · L자 좌표 자', 'P1–P5 위치 탐색 세트',
    '큰 20 mm 자기장 루프로 넓게 훑고 10 mm·5 mm 루프와 전기장 팁으로 원인을 좁히며, 50 Ω 교정 선로와 5 mm 눈금 L자 자로 재현성을 확보합니다.',
    svgBox(14, 42, 96, 92, ['자기장 프로브 3종', 'H20-1 (20 mm)', 'H10-1 (10 mm)', 'H05-1 (5 mm)', '단락에서 최대'], { accent: true }) +
    svgBox(122, 42, 90, 92, ['전기장 프로브', 'E-1 노출 팁', '전압 변동 탐지', '개방에서 최대', 'QR 이름표']) +
    svgBox(224, 42, 96, 92, ['50 Ω 교정 선로', 'ProbeCalLine', 'Thru·Open·Short', '프로브 4종 각각', '교정표 작성'], { warn: true }) +
    svgBox(332, 42, 94, 92, ['L자 좌표 자 ×2', 'Ruler_L1 / L2', '5 mm 눈금', 'A/B/C × 1/2/3', '높이 mm 기록'], { dark: true }) +
    svgBanner(150, '측정 파일에 프로브 ID(QR)·프리앰프 상태·스페이서 높이(mm)·좌표 4항목을 함께 기록합니다', false)
  );

  // --- 콤 제너레이터 (CombGen) ---
  SCHEM['comb-power'] = svgWrap('comb-power', 'USB-C 전원 · 부팅 기본 꺼짐 제어 · 버튼 4개 · LED 8개', '이중 3.3 V 정전압기',
    '제어 칩용 정전압기와 고주파/ECL용 두 번째 정전압기를 분리하고 100 kΩ 풀다운을 두어 전원을 켜도 항상 출력이 꺼진 상태로 시작합니다.',
    svgBox(14, 46, 86, 78, ['USB-C 1가닥', 'PC 제어 또는', '보조배터리', '활성 ~177 mA'], { accent: true }) +
    svgBox(114, 42, 102, 40, ['제어 칩 전원', 'AP2112K #1 (3.3 V)', 'STM32F072 상시']) +
    svgBox(114, 90, 102, 46, ['고주파 전용 전원', 'AP2112K #2 (3.3 V)', '100 kΩ 풀다운 OFF'], { warn: true }) +
    svgBox(232, 42, 194, 40, ['조작 버튼 4개 + 상태 LED 8개', '출력 · 간격(5) · 파형(2) · 펌웨어(DFU)'], { accent: true }) +
    svgBox(232, 90, 194, 46, ['고속 발진 · 출력 회로 전원 공급', '명시적 ON 명령·버튼 전까지 항상 0 V'], { dark: true }) +
    svgArrow('comb-power', 'M100 62H112') +
    svgArrow('comb-power', 'M100 108H112') +
    svgArrow('comb-power', 'M216 62H230') +
    svgArrow('comb-power', 'M216 113H230') +
    svgBanner(152, '부팅·리셋·USB 연결 끊김 시 고주파 출력이 자동으로 꺼져 분석기 입력을 보호합니다', false)
  );

  SCHEM['comb-clock'] = svgWrap('comb-clock', '16 MHz 정밀 발진 · 분주 · 8:1 선택 · 좁은 펄스 성형', '16 / 8 / 4 / 2 / 1 MHz · 2파형',
    '16 MHz ±20 ppm 수정 발진기를 분주기(SN74LV393)와 8:1 선택기로 5가지 간격으로 나누고, 네모파 또는 3–5 ns 좁은 펄스로 성형합니다.',
    svgBox(14, 48, 84, 74, ['16 MHz 발진기', '±20 ppm 정밀', '기준 주파수'], { accent: true }) +
    svgBox(112, 48, 92, 74, ['이진 분주기', 'SN74LV393', '16·8·4·2·1 MHz', '5단계 생성']) +
    svgBox(218, 48, 92, 74, ['8:1 선택기', 'SN74CBTLV3251', 'PC 또는 버튼', '간격 1개 선택'], { accent: true }) +
    svgBox(324, 48, 102, 74, ['파형 성형 · 선택', '네모파(홀수 고조파)', '3–5 ns 좁은 펄스', '(전 대역 빗살)'], { dark: true }) +
    svgArrow('comb-clock', 'M98 85H110') +
    svgArrow('comb-clock', 'M204 85H216') +
    svgArrow('comb-clock', 'M310 85H322') +
    svgBanner(148, '좁은 펄스 모드는 1 MHz~수백 MHz 전 구간에 균일한 빗살 기준선을 만들어 경로 점검에 유리합니다', false)
  );

  SCHEM['comb-output'] = svgWrap('comb-output', '초고속 차동 출력(LVPECL) · 50 Ω 종단 · 31×31 mm 차폐', 'MC10EPT20 → MC10EP16 → SMA',
    'MC10EPT20과 MC10EP16 초고속 칩으로 날카로운 구형파·펄스를 만들고, 50 Ω 정합 종단과 100 pF 직류 차단(하단 접지 안티패드)을 거쳐 SMA로 내보냅니다.',
    svgBox(14, 48, 90, 74, ['변환기', 'MC10EPT20', '논리 → 고속 차동'], { accent: true }) +
    svgBox(118, 48, 94, 74, ['고속 구동기', 'MC10EP16', '빠른 상승 시간', '고주파 빗살 유지'], { dark: true }) +
    svgBox(226, 48, 102, 74, ['50 Ω 정합 · 차단', 'Vcc−2 V 종단', '100 pF C0G 1206', '2층 접지 컷아웃'], { warn: true }) +
    svgBox(342, 48, 84, 74, ['50 Ω 출력', '엣지 SMA', '31×31 mm', '금속 차폐'], { accent: true }) +
    svgArrow('comb-output', 'M104 85H116') +
    svgArrow('comb-output', 'M212 85H224') +
    svgArrow('comb-output', 'M328 85H340') +
    svgBanner(148, '1분 이내 자동 스캔(LibreVNA)으로 저장된 1호기 기준 스펙트럼과 비교해 정상/이상을 판정합니다', false)
  );

  // --- 공통 USB 제어 보드 (CTRL_1 / CTRL_2) ---
  SCHEM['ctrl-usb'] = svgWrap('ctrl-usb', 'USB-C 입력 · 정전기 보호 · 3.3 V 정전압기', '열거 전 ≤100 mA · 활성 <500 mA',
    'USB4105 커넥터와 양면 인식용 5.1 kΩ 저항, USBLC6 정전기 보호, 공통모드 필터를 거쳐 5 V 릴레이 전원과 3.3 V 제어 칩 전원을 공급합니다.',
    svgBox(14, 48, 86, 74, ['USB-C 단자', 'USB4105-GF-A', 'CC 5.1 kΩ ×2', '양면 접속'], { accent: true }) +
    svgBox(114, 48, 98, 74, ['보호 · 필터', 'USBLC6 정전기', 'DLW31SN 90 Ω', 'FBMH3216 비드']) +
    svgBox(226, 42, 92, 38, ['+5V_VBUS', '16핀 헤더 공급', '릴레이 코일용'], { warn: true }) +
    svgBox(226, 88, 92, 40, ['3.3 V 정전압기', 'AP2112K-3.3', '제어 칩 · ADC'], { accent: true }) +
    svgBox(332, 48, 94, 74, ['STM32F072', '및 16핀 헤더', '안정 전원 공급'], { dark: true }) +
    svgArrow('ctrl-usb', 'M100 85H112') +
    svgArrow('ctrl-usb', 'M212 64H224') +
    svgArrow('ctrl-usb', 'M212 106H224') +
    svgArrow('ctrl-usb', 'M318 64L330 74') +
    svgArrow('ctrl-usb', 'M318 106L330 96') +
    svgBanner(148, '윈도우·리눅스 기본 USB 직렬 통신(CDC) 지원 — 별도 드라이버 설치 없이 바로 연결됩니다', false)
  );

  SCHEM['ctrl-mcu'] = svgWrap('ctrl-mcu', 'STM32F072 주 제어 칩 · 펌웨어 버튼 · 4채널 계측', '크리스털리스 USB · 96비트 UID',
    '외부 수정 없이 USB 통신을 처리하는 STM32F072가 문자 명령을 해석하고, 보드 고유 번호(96비트)와 전압·전류·온도 2채널(LISN)을 읽어 돌려줍니다.',
    svgBox(14, 46, 114, 80, ['아날로그 입력 4채널', 'ADC_V (0–70 V)', 'ADC_I (INA241A3)', 'ADC_T1 / T2 (온도)'], { accent: true }) +
    svgBox(146, 46, 146, 80, ['주 제어 칩', 'STM32F072CBT6', '줄 단위 문자 명령·응답', '96비트 고유 번호(UID)'], { dark: true }) +
    svgBox(310, 46, 116, 80, ['안전 인터록 · DFU', 'I > 0.1 A 전환 거부', '센서 이상 시 거부', '펌웨어 갱신 버튼'], { warn: true }) +
    svgArrow('ctrl-mcu', 'M128 86H144') +
    svgArrow('ctrl-mcu', 'M292 86H308') +
    svgBanner(148, '상태 조회 1회로 릴레이 모드(LISN 4모드 · ISN 4쌍/2쌍·실드)와 센서값을 한 번에 읽습니다', false)
  );

  SCHEM['ctrl-io'] = svgWrap('ctrl-io', '7채널 릴레이 구동기(TBD62003) · 16핀 공통 헤더(2×8)', 'CTRL_1(LISN) · CTRL_2(ISN_T8) 공용',
    'TBD62003 7채널 오픈드레인 싱크 드라이버로 16핀 2×8 공통 헤더의 RLY_1~RLY_7을 구동합니다. 무전원·미접속 시 모든 코일이 꺼짐(OFF)으로 유지됩니다.',
    svgBox(14, 44, 116, 84, ['TBD62003AFWG', '7채널 싱크 구동', '+5V → RLY_n 방식', '무전원 시 모두 OFF'], { accent: true }) +
    svgBox(146, 44, 134, 84, ['공통 2×8 16핀 헤더', '1–4: +5V/GND/+3V3', '5–8: RLY_1..4', '9–12: ADC_V/I/T1/T2', '13–16: RLY_5/6/GND/7'], { dark: true }) +
    svgBox(296, 44, 130, 40, ['CTRL_1 → LISN', '5/50 µH · CM/DM/+/-'], { warn: true }) +
    svgBox(296, 90, 130, 38, ['CTRL_2 → ISN_T8', '4쌍/2쌍 · 데이터/실드'], { accent: true }) +
    svgArrow('ctrl-io', 'M130 86H144') +
    svgArrow('ctrl-io', 'M280 68H294') +
    svgArrow('ctrl-io', 'M280 106H294') +
    svgBanner(148, 'ISN_T8은 핀 1–12 계약을 유지하며 16핀 헤더로 결합 — 전원·통신 측정기 2종에 동일 보드 사용', false)
  );

  // balun-cal 의 판넬 1 회로도도 한층 선명하게 보강
  SCHEM['cal-panel1'] = svgWrap('cal-panel1', '판넬 1 1:2 발룬(Balun2P) · 100 Ω 차동 교정(SOLT_100R)', '80 × 55 mm ×2 · 4층 설계 전 예시',
    '50 Ω 단일종단을 100 Ω 차동으로 바꾸는 WBC2-1TLC 1:2 발룬과 100 Ω 차동 개방·단락·정밀 부하·2×Thru 교정 보드로 스루 잔류 손실 0 dB를 확인합니다.',
    svgBox(14, 44, 136, 84, ['1:2 발룬 (Balun2P)', 'WBC2-1TLC (0.2–500 MHz)', '50 Ω SMA ↔ 100 Ω 차동', '80 × 55 mm (형태 예시)'], { accent: true }) +
    svgBox(166, 44, 146, 84, ['100 Ω 차동 교정', 'SOLT_100R (80 × 55 mm)', 'Open · Short · 100 Ω 0.1%', '2×Thru 직결 기준선'], { warn: true }) +
    svgBox(328, 44, 98, 84, ['검증 목표', '교정 후 스루', '잔류 손실 0 dB', '반복성 확인'], { dark: true }) +
    svgArrow('cal-panel1', 'M150 86H164') +
    svgArrow('cal-panel1', 'M312 86H326') +
    svgBanner(148, '판넬 2 교정 지그 2종(L-패드·OSL)은 KiCad 실물 완료 · 판넬 1 발룬/SOLT 2종은 12월 말 제작 예정', false)
  );

  /* ==========================================================================
   * 2. 제품 3종 등록 (probe-preamp, comb, ctrl) + CTRL 자동 KiCad GLB 업그레이드 설정
   * ========================================================================== */

  // 2-1) 근접장 프로브 4종 + 신호 증폭기(프리앰프)
  window.GUIDE3D_PRODUCTS.push({
    id: 'probe-preamp',
    name: '근접장 프로브 4종 + 신호 증폭기(프리앰프)',
    shortName: '근접장 프로브·증폭기',
    status: 'ready',
    sizeMm: '115 × 72 mm (프로브 4종) · 90 × 60 mm (증폭기) · 100 × 65 mm (교정 선로)',
    panelNote: '판넬 1 (4층 1 oz · 12월 말 발송 · 직접 납땜 · M3 스페이서 15 mm)',
    specIds: 'P1–P5, U1–U4',
    summary: '자기장 루프 프로브 3종(20·10·5 mm)과 전기장 팁 프로브 1종, 자체 USB-C 전원·무전원 우회 릴레이를 갖춘 GALI-74+ 증폭기, 50 Ω 교정 선로, 5 mm 격자 L자 좌표 자 2장 묶음입니다.',
    kicadModel: {
      source: 'procedural',
      glbPath: 'hw/panel1/probe_preamp/ (판넬 1 설계 전 · 형태 예시)',
      note: '판넬 1 설계 완료 시 KiCad 실물 3D로 교체 예정'
    },
    defaultCamera: { pos: [14.5, 19.5, 22.5], target: [0.5, 1.8, -0.5] },
    blocks: [
      { id: 'preamp-power', name: 'USB 전원 · 승압 · 저잡음 9 V', role: '자체 USB-C(5 V)에서 제어 칩과 MCP1661 승압 + MIC5209 9 V 저잡음 전원을 만듭니다.', camera: { pos: [6.5, 9.2, 10.5], target: [5.5, 1.8, 3.2] } },
      { id: 'preamp-bypass', name: '무전원 우회 릴레이 2개 (HF3)', role: '전원 OFF 또는 USB 해제 시 50 Ω 직통 우회를 자동으로 유지합니다.', camera: { pos: [6.0, 8.2, 12.8], target: [5.5, 1.8, 5.5] } },
      { id: 'preamp-rf', name: 'GALI-74+ 증폭 · 3단 바이어스 티', role: '약한 근접장 프로브 신호를 증폭하고 3단 바이어스 티로 고주파 누설을 막습니다.', camera: { pos: [7.8, 7.2, 10.8], target: [5.7, 1.8, 4.9] } },
      { id: 'probe-set', name: '프로브 4종 · 교정 선로 · L자 자', role: 'H20/H10/H05/E-1 프로브와 50 Ω 교정 선로, 맞물린 L자 좌표 자 2장 구성입니다.', camera: { pos: [-9.5, 14.5, 16.5], target: [-4.5, 1.8, -1.5] } }
    ],
    build: function (THREE, PARTS) {
      var group = new THREE.Group();
      var highlightMap = {};
      var plate = PARTS.createReferencePlate(330, 235);
      PARTS.tagPart(plate, {
        id: 'probe-ref-plate',
        name: '금속 기준 접지판 (M3 스페이서 15 mm)',
        role: '프로브 4종, 신호 증폭기(Preamp_GALI74), 50 Ω 교정 선로, L자 좌표 자 2장을 기준판 위에 배치했습니다.',
        caution: '모든 보드는 기준판 위 15 mm M3 황동 스페이서로 띄워 접지합니다.'
      });
      group.add(plate);
      highlightMap['reference-plate'] = plate;

      // 왼쪽 영역: 근접장 프로브 4종 (H20-1, H10-1, H05-1, E-1)
      var probeSpecs = [
        { id: 'h20', label: 'H20-1', subLabel: '20 mm 자기장', type: 'H', wMm: 24, loopDiaMm: 20, x: -11.4, seed: 3, role: '가장 감도가 높은 20 mm 자기장 루프입니다. 보드 전체를 넓게 훑어 잡음이 강한 구역을 찾을 때 씁니다.' },
        { id: 'h10', label: 'H10-1', subLabel: '10 mm 자기장', type: 'H', wMm: 16, loopDiaMm: 10, x: -8.6, seed: 7, role: '중간 크기의 10 mm 자기장 루프입니다. 20 mm로 찾은 구역을 더 좁힐 때 씁니다.' },
        { id: 'h05', label: 'H05-1', subLabel: '5 mm 정밀 자기장', type: 'H', wMm: 12, loopDiaMm: 5, x: -6.4, seed: 11, role: '5 mm 정밀 자기장 루프입니다. ±2.5 mm 단위로 잡음이 나오는 특정 배선과 부품을 짚어냅니다.' },
        { id: 'e1',  label: 'E-1',   subLabel: '전기장 노출 팁', type: 'E', wMm: 11, loopDiaMm: 0, x: -4.4, seed: 17, role: '끝부분이 노출된 전기장 탐침입니다. 고속 스위칭 전압 노드(개방에서 최대 응답)를 찾습니다.' }
      ];
      probeSpecs.forEach(function (sp) {
        var pr = createNearFieldProbe(THREE, PARTS, sp);
        pr.position.set(sp.x, 0, -2.3);
        PARTS.tagPart(pr, {
          id: 'probe-' + sp.id,
          name: '근접장 프로브 ' + sp.label + ' (' + sp.subLabel + ' · 115 × ' + sp.wMm + ' mm)',
          role: sp.role,
          caution: '손잡이 QR 이름표(' + sp.label + ')를 측정 소프트웨어에 기록해 해당 교정표를 자동 적용하세요.',
          blockId: 'probe-set'
        });
        group.add(pr);
        highlightMap['probe-' + sp.id] = pr;
      });

      // 오른쪽 앞: 신호 증폭기 (Preamp_GALI74 · 90 × 60 mm)
      var preamp = buildPreampBoard(THREE, PARTS, highlightMap);
      preamp.position.set(5.5, 0, 4.6);
      group.add(preamp);

      // 오른쪽 뒤: 50 Ω 교정 선로 (ProbeCalLine · 100 × 65 mm)
      var calLine = buildProbeCalLine(THREE, PARTS, highlightMap);
      calLine.position.set(5.0, 0, -4.8);
      group.add(calLine);

      // 중앙 앞: 맞물린 L자 좌표 자 2장 (Ruler_L1 + 180° 회전 Ruler_L2 · 45 × 45 mm)
      var rulerGrp = new THREE.Group();
      var r1 = createRulerL(THREE, 'L1', STANDOFF_MM);
      r1.position.set(-0.65, 0, -0.65);
      rulerGrp.add(r1);
      var r2 = createRulerL(THREE, 'L2', STANDOFF_MM);
      r2.rotation.y = Math.PI;
      r2.position.set(0.65, 0, 0.65);
      rulerGrp.add(r2);
      rulerGrp.position.set(-7.6, 0, 8.1);
      PARTS.tagPart(rulerGrp, {
        id: 'probe-rulers',
        name: 'L자 좌표 자 2장 (Ruler_L1 / Ruler_L2 · 45 × 45 mm)',
        role: '폭 10 mm 팔 2개가 직각으로 만난 L자 자입니다. 5 mm 눈금과 A/B/C × 1/2/3 좌표가 인쇄되어 있으며, 판넬 1에서는 180° 맞물려 배치합니다.',
        caution: '대책 전후 비교 시 같은 좌표와 스페이서 높이(mm)를 그대로 재현하는 기준 도구입니다.',
        blockId: 'probe-set'
      });
      group.add(rulerGrp);
      highlightMap['probe-rulers'] = rulerGrp;

      return { group: group, highlightMap: highlightMap, source: 'procedural', glbMeshCount: 0 };
    }
  });

  // 2-2) 콤 제너레이터 (CombGen · 75 × 55 mm)
  window.GUIDE3D_PRODUCTS.push({
    id: 'comb',
    name: '콤 제너레이터 (일정 간격 기준 신호원 · CombGen)',
    shortName: '콤 제너레이터',
    status: 'ready',
    sizeMm: '75 × 55 mm',
    panelNote: '판넬 1 (4층 1 oz · 12월 말 발송 · 직접 납땜 · M3 스페이서 15 mm)',
    specIds: 'C1–C4, U1–U4',
    summary: '16·8·4·2·1 MHz 일정 간격의 네모파 또는 3–5 ns 좁은 펄스를 내보내 측정 경로와 분석기(LibreVNA)를 1분 안에 자가 점검합니다. USB-C 한 가닥 또는 보조배터리로 동작하며 부팅 시 출력은 항상 꺼져 있습니다.',
    kicadModel: {
      source: 'procedural',
      glbPath: 'hw/panel1/comb_gen/ (판넬 1 설계 전 · 형태 예시)',
      note: '판넬 1 설계 완료 시 KiCad 실물 3D로 교체 예정'
    },
    defaultCamera: { pos: [7.8, 10.2, 11.4], target: [0, 1.7, 0] },
    blocks: [
      { id: 'comb-power', name: 'USB-C 전원 · 부팅 꺼짐 · 버튼·LED', role: '분리된 고주파용 3.3 V 정전압기(EN 풀다운)로 부팅 시 항상 출력 꺼짐을 보장합니다.', camera: { pos: [-5.4, 7.2, 7.2], target: [-1.5, 1.8, 0.5] } },
      { id: 'comb-clock', name: '16 MHz 발진 · 분주 · 펄스 성형', role: '16 MHz ±20 ppm 발진기에서 5개 간격과 네모파·좁은 펄스를 만듭니다.', camera: { pos: [1.5, 6.8, 6.2], target: [0.7, 1.8, -0.3] } },
      { id: 'comb-output', name: '고속 LVPECL 출력 · 31×31 차폐', role: 'MC10EPT20·MC10EP16 고속 구동기와 50 Ω 종단, 31×31 mm 차폐 프레임입니다.', camera: { pos: [6.4, 6.8, 6.6], target: [2.2, 1.8, 0.1] } }
    ],
    build: function (THREE, PARTS) {
      var group = new THREE.Group();
      var highlightMap = {};
      var plate = PARTS.createReferencePlate(185, 150);
      PARTS.tagPart(plate, {
        id: 'comb-ref-plate',
        name: '금속 기준 접지판 (M3 스페이서 15 mm)',
        role: '콤 제너레이터 보드를 15 mm 황동 스페이서로 띄워 접지합니다.',
        caution: '기준판 M3 스페이서 ≥ 15 mm 공통 기구 규칙을 적용합니다.'
      });
      group.add(plate);
      highlightMap['reference-plate'] = plate;

      var comb = buildCombBoard(THREE, PARTS, highlightMap);
      group.add(comb);
      return { group: group, highlightMap: highlightMap, source: 'procedural', glbMeshCount: 0 };
    }
  });

  // 2-3) 공통 USB 제어 보드 (CTRL_1 / CTRL_2 · 60 × 45 mm)
  //      window.GUIDE3D_GLB_B64['ctrl'] 이 추가되는 즉시 코드 수정 없이 KiCad 실물로 자동 업그레이드!
  window.GUIDE3D_KICAD_CONFIGS['ctrl'] = {
    glbId: 'ctrl',
    widthMm: 60,
    heightMm: 45,
    holeInsetMm: 4.0,
    standoffMm: STANDOFF_MM,
    plateWMm: 165,
    plateDMm: 135,
    boardInfo: {
      id: 'ctrl-kicad-pcb',
      name: '공통 USB 제어 보드 (CTRL_1 / CTRL_2 · KiCad 실물)',
      role: '60 × 45 mm 2층 기판입니다. USB-C, STM32F072, TBD62003 7채널 드라이버, 2×8 16핀 공통 제어 헤더를 갖춰 LISN과 통합 ISN_T8을 동일 보드로 제어합니다.',
      caution: '무전원·USB 해제 시 모든 릴레이 코일 OFF 유지 · 기준판 M3 스페이서 ≥ 15 mm'
    },
    partMap: {
      'J1': { id: 'ctrl-k-usb', name: 'USB-C 단자 (USB4105)', role: 'PC와 USB-C로 연결해 5 V 전원과 직렬 명령을 주고받습니다.', blockId: 'ctrl-usb' },
      'U1': { id: 'ctrl-k-mcu', name: '주 제어 칩 (STM32F072CBT6)', role: '드라이버 없는 USB 직렬 통신과 4채널 ADC, 96비트 UID를 처리합니다.', blockId: 'ctrl-mcu' },
      'U2': { id: 'ctrl-k-ldo', name: '3.3 V 정전압기 (AP2112K-3.3)', role: 'USB 5 V를 안정적인 3.3 V로 낮춥니다.', blockId: 'ctrl-usb' },
      'U3': { id: 'ctrl-k-drv', name: '7채널 릴레이 구동 칩 (TBD62003AFWG)', role: '16핀 헤더의 RLY_1~RLY_7 오픈드레인 싱크 출력을 구동합니다.', blockId: 'ctrl-io' },
      'J_CTRL': { id: 'ctrl-k-hdr', name: '공통 16핀 제어 헤더 (2×8 · 2.54 mm)', role: '전원, 릴레이 7채널, ADC 4채널을 측정 보드로 전달합니다.', blockId: 'ctrl-io' }
    },
    hitZones: [
      { id: 'kzone-ctrl-usb', blockId: 'ctrl-usb', name: 'USB-C · 정전기 보호 · 3.3 V 정전압기 구역', role: 'USB4105 단자, 5.1 kΩ 저항, USBLC6 보호, 필터, AP2112K 3.3 V 구역입니다.', xMm: -20, zMm: 0, wMm: 18, dMm: 34, hMm: 4.5, color: 0x577c96 },
      { id: 'kzone-ctrl-mcu', blockId: 'ctrl-mcu', name: 'STM32F072 · DFU 버튼 · ADC 계측 구역', role: '주 제어 칩, 펌웨어 갱신 버튼, 상태 LED, 4채널 아날로그 계측 구역입니다.', xMm: -2, zMm: 0, wMm: 18, dMm: 34, hMm: 4.5, color: 0x197d71 },
      { id: 'kzone-ctrl-io',  blockId: 'ctrl-io',  name: 'TBD62003 7채널 · 16핀 공통 제어 헤더 구역', role: '7채널 릴레이 구동기 및 LISN·ISN_T8 공통 2×8 16핀 제어 헤더 구역입니다.', caution: '무전원 시 모든 릴레이 OFF 안전 상태 유지.', xMm: 18, zMm: 0, wMm: 21, dMm: 36, hMm: 6.5, color: 0xcf752d }
    ]
  };

  window.GUIDE3D_PRODUCTS.push({
    id: 'ctrl',
    name: '공통 USB 제어 보드 (CTRL_1 · CTRL_2 · 16핀 헤더)',
    shortName: 'USB 제어 보드',
    status: 'ready',
    sizeMm: '60 × 45 mm (×2장 제작)',
    panelNote: '판넬 2 (2층 1 oz · 외주 실장 · 16핀 공통 헤더 · M3 스페이서 15 mm)',
    specIds: 'U1–U4',
    summary: '측정용 데스크톱 PC와 USB-C로 연결해 전원선 측정기(CTRL_1)와 통합 이더넷 측정기(CTRL_2)의 릴레이와 계측 센서를 원격 제어하는 공통 2층 보드입니다. H2-CTRL 실물 내보내기 시 자동으로 KiCad 실물로 표시됩니다.',
    kicadModel: {
      source: 'kicad-gltf',
      glbId: 'ctrl',
      glbPath: 'models/ctrl.glb (hw/ctrl/ctrl_common.kicad_pcb · 내보내기 시 자동 실물 전환)',
      note: 'H2-CTRL 완료 후 models/ctrl.glb.js 생성 시 코드 수정 없이 KiCad 실물로 자동 업그레이드'
    },
    defaultCamera: { pos: [6.8, 8.8, 10.2], target: [0, 1.7, 0] },
    blocks: [
      { id: 'ctrl-usb', name: 'USB-C · 보호 · 3.3 V 전원', role: 'USB4105 양면 인식, 정전기 보호, 잡음 필터, AP2112K 3.3 V 정전압기입니다.', camera: { pos: [-5.2, 6.2, 5.8], target: [-2.0, 1.7, 0] } },
      { id: 'ctrl-mcu', name: 'STM32F072 · DFU · 계측', role: '드라이버 없는 USB 직렬 통신, 96비트 고유 번호, 펌웨어 버튼, 4채널 계측입니다.', camera: { pos: [0.5, 6.4, 6.0], target: [-0.2, 1.7, 0.2] } },
      { id: 'ctrl-io',  name: 'TBD62003 7채널 · 16핀 헤더', role: '7개 릴레이 싱크 구동기와 LISN·ISN 공용 2×8 16핀 헤더입니다.', camera: { pos: [5.4, 6.5, 6.2], target: [1.8, 1.8, 0] } }
    ],
    build: function (THREE, PARTS) {
      var group = new THREE.Group();
      var highlightMap = {};
      var plate = PARTS.createReferencePlate(165, 135);
      PARTS.tagPart(plate, {
        id: 'ctrl-ref-plate',
        name: '금속 기준 접지판 (M3 스페이서 15 mm)',
        role: '공통 USB 제어 보드를 15 mm 황동 스페이서로 띄워 기준판에 고정합니다.',
        caution: '기준판 M3 스페이서 ≥ 15 mm 규칙을 적용합니다.'
      });
      group.add(plate);
      highlightMap['reference-plate'] = plate;

      var ctrl = buildCtrlBoard(THREE, PARTS, highlightMap, 'CTRL 60×45 (16P)');
      group.add(ctrl);
      return { group: group, highlightMap: highlightMap, source: 'procedural', glbMeshCount: 0 };
    }
  });

  /* ==========================================================================
   * 3. 기존 balun-cal 제품 내 판넬 1 예시 보드(Balun2P, SOLT_100R) 3D 부품 보강
   *    (products-panel2.js 를 수정하지 않고 깔끔하게 상부 부품만 추가)
   * ========================================================================== */
  (function enhanceBalunCalProduct() {
    var list = window.GUIDE3D_PRODUCTS || [];
    for (var i = 0; i < list.length; i++) {
      if (list[i] && list[i].id === 'balun-cal' && typeof list[i].build === 'function') {
        var origBuild = list[i].build;
        list[i].build = function (THREE, PARTS) {
          return Promise.resolve(origBuild.call(this, THREE, PARTS)).then(function (res) {
            if (!res || !res.highlightMap) return res;
            var balunBd = res.highlightMap['cal-balun2p-planned'];
            if (balunBd) {
              balunBd.position.x = -5.4;
              var bTop = (balunBd.userData && balunBd.userData.boardTopY) || 1.66;
              decorateBalun2PTop(THREE, PARTS, balunBd, bTop);
              PARTS.tagPart(balunBd, {
                id: 'cal-balun2p-planned',
                name: '1:2 차동 변환 발룬 보드 (Balun2P · 80 × 55 mm · 형태 예시)',
                role: 'WBC2-1TLC 광대역 1:2 발룬 2채널로 50 Ω 단일종단(왼쪽)과 100 Ω 차동(오른쪽)을 변환합니다. 판넬 1(4층 · 12월 말) 설계 전 형태 예시입니다.',
                caution: '명목 대역 0.2–500 MHz · 기준판 M3 스페이서 15 mm.',
                blockId: 'cal-panel1'
              });
            }
            var soltBd = res.highlightMap['cal-solt100-planned'];
            if (soltBd) {
              soltBd.position.x = 5.4;
              var sTop = (soltBd.userData && soltBd.userData.boardTopY) || 1.66;
              decorateSolt100Top(THREE, PARTS, soltBd, sTop);
              PARTS.tagPart(soltBd, {
                id: 'cal-solt100-planned',
                name: '100 Ω 차동 교정 보드 (SOLT_100R · 80 × 55 mm · 형태 예시)',
                role: '개방(Open)·단락(Short)·100 Ω 0.1% 차동 부하·2×Thru 직결 4개 레인으로 100 Ω 차동 기준면을 교정합니다. 판넬 1(4층 · 12월 말) 설계 전 형태 예시입니다.',
                caution: '교정 후 별도 검증 스루 잔류 손실 0 dB 목표 · 기준판 M3 스페이서 15 mm.',
                blockId: 'cal-panel1'
              });
            }
            return res;
          });
        };
        break;
      }
    }
  })();

  /* ==========================================================================
   * 4. scenes-extra.js 공용 재사용 빌더 내보내기
   * ========================================================================== */
  window.GUIDE3D_PANEL1_BUILDERS = {
    STANDOFF_MM: STANDOFF_MM,
    createUsbC: createUsbC,
    createTactButton: createTactButton,
    createLed: createLed,
    createHeader2x8: createHeader2x8,
    createRulerL: createRulerL,
    createNearFieldProbe: createNearFieldProbe,
    buildPreampBoard: buildPreampBoard,
    buildProbeCalLine: buildProbeCalLine,
    buildCombBoard: buildCombBoard,
    buildCtrlBoard: buildCtrlBoard,
    buildBalun2PBoard: buildBalun2PBoard,
    buildSolt100Board: buildSolt100Board
  };
})();
