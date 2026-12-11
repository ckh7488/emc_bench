/*
 * scenes-extra.js — 나머지 사용 장면 4종 (근접장 프로브, 콤 제너레이터, 코일 지그, 발룬 검증)
 * 고전 <script> IIFE. fetch / ES 모듈 / CDN 없음. file:// 더블클릭에서 동작합니다.
 *
 * 공통 규칙:
 *  - 모든 사용 장면의 1단계는 "시험 대상을 끈 채로 바탕 노이즈 측정"으로 시작합니다.
 *  - 금속 기준판 위 모든 보드는 M3 황동 스페이서 15 mm (1.5 단위) 위에 안착합니다.
 *  - KiCad 실물 GLB가 존재하는 보드(CoilJig, 150_50_LPad_x2, OSL_StarJig, ISN_T8, CTRL)는
 *    실물 GLB를 우선 배치하고, 없을 때만 코드 생성 예시로 안전 대체합니다.
 */
(function () {
  'use strict';

  window.GUIDE3D_SCENES = window.GUIDE3D_SCENES || [];

  var U = 0.1;
  var STANDOFF_MM = 15;
  var FONT = '"Malgun Gothic","Apple SD Gothic Neo","Segoe UI",sans-serif';

  // sample-isn.js 를 수정하지 않고 장면 제목만 최신 권장 명칭으로 통일
  (function syncIsnSceneTitle() {
    for (var i = 0; i < window.GUIDE3D_SCENES.length; i++) {
      if (window.GUIDE3D_SCENES[i] && window.GUIDE3D_SCENES[i].id === 'scene-isn') {
        window.GUIDE3D_SCENES[i].name = '크레인 시스템 시험 (통합 이더넷 2쌍 · 이중 PC)';
        break;
      }
    }
  })();

  /* --------------------------------------------------------------------------
   * 공용 벤치 장비 · GLB 적재 도우미
   * -------------------------------------------------------------------------- */
  function makeTex(THREE, w, h, fn) {
    if (typeof document === 'undefined') return null;
    var c = document.createElement('canvas');
    c.width = w; c.height = h;
    var ctx = c.getContext && c.getContext('2d');
    if (!ctx) return null;
    fn(ctx, w, h);
    var t = new THREE.CanvasTexture(c);
    if (THREE.sRGBEncoding) t.encoding = THREE.sRGBEncoding;
    t.userData = { disposable: true };
    t.needsUpdate = true;
    return t;
  }

  function createBenchPC(THREE, screenTitle, line1, line2) {
    var grp = new THREE.Group();
    grp.name = 'bench-measurement-pc';

    var towerMat = new THREE.MeshStandardMaterial({ color: 0x1b2329, roughness: 0.44, metalness: 0.42 });
    var bezelMat = new THREE.MeshStandardMaterial({ color: 0x13191d, roughness: 0.50, metalness: 0.35 });
    var standMat = new THREE.MeshStandardMaterial({ color: 0x3b474f, metalness: 0.72, roughness: 0.34 });
    var accentMat = new THREE.MeshStandardMaterial({ color: 0x197d71, emissive: 0x0e4f47, emissiveIntensity: 0.5 });
    var portMat = new THREE.MeshStandardMaterial({ color: 0xc2cbd1, metalness: 0.85, roughness: 0.25 });

    // 왼쪽 본체 타워
    var tower = new THREE.Group();
    var body = new THREE.Mesh(new THREE.BoxGeometry(3.8, 8.2, 7.2), towerMat);
    body.position.y = 4.2;
    tower.add(body);
    var strip = new THREE.Mesh(new THREE.BoxGeometry(0.18, 7.2, 0.14), accentMat);
    strip.position.set(-1.55, 4.2, 3.61);
    tower.add(strip);
    var usb1 = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.30, 0.20), portMat);
    usb1.position.set(-0.6, 1.5, 3.62);
    tower.add(usb1);
    var usb2 = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.30, 0.20), portMat);
    usb2.position.set(0.7, 1.5, 3.62);
    tower.add(usb2);
    tower.position.set(-4.0, 0, 0);
    grp.add(tower);

    // 오른쪽 와이드 모니터
    var mon = new THREE.Group();
    var base = new THREE.Mesh(new THREE.BoxGeometry(3.8, 0.18, 2.4), standMat);
    base.position.y = 0.09;
    mon.add(base);
    var neck = new THREE.Mesh(new THREE.BoxGeometry(0.72, 2.6, 0.44), standMat);
    neck.position.set(0, 1.4, -0.5);
    mon.add(neck);
    var frame = new THREE.Mesh(new THREE.BoxGeometry(8.8, 5.2, 0.34), bezelMat);
    frame.position.set(0, 4.7, -0.18);
    mon.add(frame);

    var tex = makeTex(THREE, 512, 300, function (ctx, w, h) {
      ctx.fillStyle = '#102026'; ctx.fillRect(0, 0, w, h);
      ctx.fillStyle = '#197d71'; ctx.fillRect(0, 0, w, 40);
      ctx.fillStyle = '#ffffff'; ctx.font = '700 22px ' + FONT;
      ctx.fillText(screenTitle || '측정용 고성능 데스크톱 PC', 18, 28);
      ctx.strokeStyle = 'rgba(102,217,192,0.35)'; ctx.lineWidth = 2;
      ctx.strokeRect(18, 56, 280, 162);
      ctx.strokeStyle = 'rgba(102,217,192,0.14)'; ctx.lineWidth = 1;
      for (var gx = 1; gx < 6; gx++) { ctx.beginPath(); ctx.moveTo(18 + gx * 46, 56); ctx.lineTo(18 + gx * 46, 218); ctx.stroke(); }
      for (var gy = 1; gy < 4; gy++) { ctx.beginPath(); ctx.moveTo(18, 56 + gy * 40); ctx.lineTo(298, 56 + gy * 40); ctx.stroke(); }
      ctx.fillStyle = '#66d9c0'; ctx.font = '600 17px ' + FONT;
      ctx.fillText(line1 || '● LibreVNA USB 연결', 314, 102);
      ctx.fillStyle = '#edaa65';
      ctx.fillText(line2 || '● 보드 제어 USB 연결', 314, 152);
      ctx.fillStyle = 'rgba(234,244,241,0.75)'; ctx.font = '500 15px ' + FONT;
      ctx.fillText('측정값 없음 (화면 예시)', 18, 260);
    });
    var scr = new THREE.Mesh(
      new THREE.PlaneGeometry(8.3, 4.7),
      tex ? new THREE.MeshStandardMaterial({ map: tex, roughness: 0.35 }) : new THREE.MeshStandardMaterial({ color: 0x16323a })
    );
    scr.position.set(0, 4.7, 0.0);
    mon.add(scr);
    mon.position.set(2.8, 0, -0.3);
    mon.rotation.y = -0.10;
    grp.add(mon);

    grp.userData.usbPort1Local = [-4.6, 1.5, 3.72];
    grp.userData.usbPort2Local = [-3.3, 1.5, 3.72];
    return grp;
  }

  function createPowerBank(THREE) {
    var g = new THREE.Group();
    g.name = 'portable-power-bank';
    var mat = new THREE.MeshStandardMaterial({ color: 0x2a353c, roughness: 0.45, metalness: 0.35 });
    var body = new THREE.Mesh(new THREE.BoxGeometry(6.8, 1.8, 12.2), mat);
    body.position.y = 0.9;
    g.add(body);
    var tex = makeTex(THREE, 256, 384, function (ctx, w, h) {
      ctx.fillStyle = '#243038'; ctx.fillRect(0, 0, w, h);
      ctx.fillStyle = '#197d71'; ctx.fillRect(0, 0, w, 24);
      ctx.fillStyle = '#eef4f2'; ctx.font = '700 28px ' + FONT; ctx.textAlign = 'center';
      ctx.fillText('5 V 보조배터리', w / 2, 130);
      ctx.fillStyle = '#9fd8cd'; ctx.font = '600 22px ' + FONT;
      ctx.fillText('독립 휴대 점검용', w / 2, 178);
      ctx.fillStyle = '#edaa65'; ctx.font = '600 20px ' + FONT;
      ctx.fillText('부팅 기본 출력 OFF', w / 2, 232);
    });
    if (tex) {
      var decal = new THREE.Mesh(
        new THREE.PlaneGeometry(6.2, 11.4),
        new THREE.MeshStandardMaterial({ map: tex, roughness: 0.45 })
      );
      decal.rotation.x = -Math.PI / 2;
      decal.position.y = 1.81;
      g.add(decal);
    }
    var ledMat = new THREE.MeshStandardMaterial({ color: 0x66d9c0, emissive: 0x2fb395, emissiveIntensity: 0.9 });
    for (var i = 0; i < 4; i++) {
      var dot = new THREE.Mesh(new THREE.SphereGeometry(0.11, 10, 8), ledMat);
      dot.position.set(-1.2 + i * 0.8, 1.84, 4.6);
      g.add(dot);
    }
    return g;
  }

  function loadGlbOrFallback(THREE, PARTS, glbId, cfg, fallbackFn) {
    var GLB = window.GUIDE3D_GLB;
    if (GLB && GLB.hasModel(glbId)) {
      return GLB.parseGlbRaw(THREE, glbId).then(function (gltf) {
        var wrap = new THREE.Group();
        wrap.name = 'scene-glb-' + glbId;
        var meshCount = GLB.enhanceGlbScene(THREE, gltf.scene);

        var scaled = new THREE.Group();
        scaled.add(gltf.scene);
        scaled.scale.setScalar(100);
        if (cfg.rotateY) scaled.rotation.y = cfg.rotateY;
        wrap.add(scaled);
        scaled.updateMatrixWorld(true);

        // PCB 바닥 기준 측정
        var pcbBox = new THREE.Box3(), tmp = new THREE.Box3(), hasPcb = false;
        scaled.traverse(function (o) {
          if (!o.isMesh || !o.geometry) return;
          var role = o.userData.glbRole;
          if (role !== 'pcb' && role !== 'mask') return;
          o.geometry.computeBoundingBox();
          tmp.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld);
          if (!hasPcb) { pcbBox.copy(tmp); hasPcb = true; } else pcbBox.union(tmp);
        });
        if (!hasPcb || pcbBox.isEmpty()) pcbBox.setFromObject(scaled);

        var c = pcbBox.getCenter(new THREE.Vector3());
        var sz = pcbBox.getSize(new THREE.Vector3());
        var y0 = STANDOFF_MM * U;
        scaled.position.set(-c.x, y0 - pcbBox.min.y, -c.z);
        scaled.updateMatrixWorld(true);

        var standoffs = GLB.createBrassStandoffs(THREE, PARTS, cfg.wMm, cfg.dMm, cfg.holeInsetMm || 4.5, STANDOFF_MM, glbId + '-sc');
        wrap.add(standoffs);

        wrap.userData.boardTopY = y0 + Math.max(0.16, sz.y);
        wrap.userData.glbMeshCount = meshCount;
        wrap.userData.isKicadReal = true;
        return wrap;
      }).catch(function () {
        var fb = fallbackFn();
        fb.userData.glbMeshCount = 0;
        return fb;
      });
    }
    var fb = fallbackFn();
    fb.userData.glbMeshCount = 0;
    return Promise.resolve(fb);
  }

  /* ==========================================================================
   * 장면 4: 근접장 프로브로 위치 찾기 (scene-probe · 5단계)
   * ========================================================================== */
  window.GUIDE3D_SCENES.push({
    id: 'scene-probe',
    name: '근접장 프로브로 위치 찾기',
    status: 'ready',
    specIds: 'P1–P5',
    summary: '금속 기준판 위에서 시험 대상 보드·센서에 L자 좌표 자와 일정 높이 스페이서를 고정하고, 큰 20 mm 자기장 루프에서 5 mm 루프·전기장 팁으로 좁혀 가며 잡음 발생 지점을 밀리미터 단위로 찾는 순서입니다. 약한 신호에서만 PC에서 신호 증폭기(프리앰프)를 켭니다.',
    defaultCamera: { pos: [0, 34, 46], target: [0, 2.2, 0] },
    steps: [
      {
        step: 1,
        title: '시험 대상을 끈 채로 바탕 노이즈 측정',
        desc: '24 V 전원 장치(LRS-24-350)와 시험 대상을 모두 끈 상태에서, 프로브→신호 증폭기(우회 상태)→분석기(LibreVNA) 경로의 바탕 노이즈를 먼저 기록합니다. 이 기준선이 있어야 시험 대상을 켰을 때 잡음이 올라오는 지점을 정확히 구분합니다.',
        highlightIds: ['meas-pc', 'cable-usb-vna', 'librevna', 'cable-preamp-vna', 'preamp-board', 'cable-probe-preamp', 'probe-h20'],
        camera: { pos: [-8, 22, 30], target: [-6, 1.8, 5] }
      },
      {
        step: 2,
        title: 'L자 좌표 자와 스페이서 고정 · 프로브 QR 기록',
        desc: '시험 대상 보드 모서리에 5 mm 눈금 L자 좌표 자(Ruler_L1)를 고정하고, 프로브 끝에 일정 높이 스페이서를 댑니다. 측정 PC 프로그램에 프로브 손잡이의 QR 이름(H20-1 등)과 높이를 기록해 해당 교정표를 자동 적용합니다.',
        highlightIds: ['dut-board', 'ruler-l1', 'probe-spacer', 'probe-h20', 'probe-fine', 'meas-pc'],
        camera: { pos: [8, 17, 18], target: [4.5, 2.0, -1.5] }
      },
      {
        step: 3,
        title: '큰 20 mm 자기장 루프로 대략적 구역 탐색',
        desc: '센서와 분리 배치된 24 V 전원(LRS-24-350)과 시험 대상을 켜고, 가장 감도가 높은 20 mm 자기장 루프(H20-1)로 보드 전체를 천천히 훑어 잡음이 강한 대략적 구역(예: B2)을 찾습니다. 신호가 너무 약할 때만 측정 PC에서 USB-C로 신호 증폭기(GALI-74+)를 켭니다.',
        highlightIds: ['dc-psu-lrs24', 'eut-sensor', 'dut-board', 'probe-h20', 'cable-probe-preamp', 'preamp-board', 'cable-usb-preamp', 'cable-preamp-vna', 'librevna', 'meas-pc'],
        camera: { pos: [2, 32, 42], target: [2, 2.2, 0] }
      },
      {
        step: 4,
        title: '5 mm 루프와 전기장 프로브로 원인 지점 특정',
        desc: '잡음이 큰 구역을 찾으면 5 mm 정밀 자기장 루프(H05-1)로 바꿔 ±2.5 mm 단위로 전류 고리를 좁히고, 전기장 프로브(E-1)로 스위칭 전압 노드를 구분해 정확한 원인 부품을 특정합니다.',
        highlightIds: ['dut-board', 'ruler-l1', 'probe-spacer', 'probe-fine', 'preamp-board', 'librevna'],
        camera: { pos: [10, 15, 16], target: [5.5, 2.0, -0.5] }
      },
      {
        step: 5,
        title: '대책 전후 같은 좌표·높이에서 비교 기록',
        desc: '페라이트·커패시터·배선 정리 등 대책을 적용한 뒤, L자 자의 같은 좌표와 같은 스페이서 높이에서 프로브를 다시 대고 측정 파일(프로브 ID · 증폭기 ON/OFF · 높이 · 좌표 4항목)을 대책 전과 비교합니다.',
        highlightIds: ['dut-board', 'ruler-l1', 'probe-spacer', 'probe-h20', 'probe-fine', 'librevna', 'meas-pc'],
        camera: { pos: [-2, 28, 36], target: [2, 2.0, -1.0] }
      }
    ],
    build: function (THREE, PARTS, options) {
      var B = window.GUIDE3D_PANEL1_BUILDERS;
      var sensorMode = (options && options.sensorMode) || window.GUIDE3D_SENSOR_MODE || 'detailed';
      var group = new THREE.Group();
      var highlightMap = {};

      function reg(obj, info) {
        PARTS.tagPart(obj, info);
        highlightMap[info.id] = obj;
        group.add(obj);
        return obj;
      }

      var plate = PARTS.createReferencePlate(560, 380);
      group.add(plate);
      highlightMap['reference-plate'] = plate;

      // 1) 측정용 고성능 데스크톱 PC (뒤 왼쪽)
      var pc = createBenchPC(THREE, '측정용 데스크톱 PC (프로브 스캔)', '● LibreVNA 스펙트럼', '● 프리앰프 USB-C 제어');
      pc.position.set(-16.5, 0, -11.5);
      reg(pc, {
        id: 'meas-pc',
        name: '측정용 고성능 데스크톱 PC (USB 2가닥)',
        role: 'LibreVNA로 근접장 스펙트럼을 기록하고, 자체 USB-C로 신호 증폭기(Preamp_GALI74)의 증폭/우회 모드를 원격 전환하며 프로브 교정표를 적용합니다.',
        caution: '측정 파일에 프로브 QR ID, 증폭기 상태, 스페이서 높이(mm), L자 자 좌표를 함께 저장하세요.'
      });

      // 2) 분석기 LibreVNA (앞 왼쪽)
      var vna = PARTS.createInstrumentBox({ wMm: 112, dMm: 67, hMm: 30, bodyColor: 0x2c373e, accentColor: 0x197d71, frontText: 'LibreVNA' });
      vna.position.set(-15.5, 0, 8.0);
      reg(vna, {
        id: 'librevna',
        name: '주파수 분석기 (LibreVNA)',
        role: '프로브가 포착한 국부 자기장·전기장 잡음을 주파수별 그래프로 표시합니다.',
        caution: '강한 신호원 가까이에서는 먼저 프리앰프 우회(OFF) 상태로 확인해 입력 한도(−5 dBm)를 지키세요.'
      });

      // 3) 신호 증폭기 Preamp_GALI74 (중앙 앞 · 15 mm 스페이서)
      var preamp = B.buildPreampBoard(THREE, PARTS, null);
      preamp.position.set(-1.5, 0, 8.2);
      reg(preamp, {
        id: 'preamp-board',
        name: '신호 증폭기 보드 (Preamp_GALI74 · 90 × 60 mm)',
        role: '자체 USB-C로 제어되는 GALI-74+ 증폭기입니다. 평소는 무전원 우회 릴레이 2개로 직통 통과하고, 약한 신호에서만 PC에서 증폭을 켭니다.',
        caution: '기준판 M3 황동 스페이서 15 mm 위에 안착합니다.'
      });

      // 4) 시험 대상 회로 보드 (중앙 오른쪽 · 15 mm 스페이서)
      var dutBoard = PARTS.createBoard({
        wMm: 100, dMm: 70, thicknessMm: 1.6, standoffHeightMm: STANDOFF_MM,
        maskColor: 0x264452, silkTitle: '시험 대상 보드 (DUT)', silkWarn: '근접장 탐색 대상'
      });
      var dTop = dutBoard.userData.boardTopY || 1.66;
      // 보드 위 스위칭 전원 IC·인덕터 예시 부품 배치
      var dIc = PARTS.createIC(8, 8, 1.6, 10); dIc.position.set(-1.2, dTop, -0.6); dutBoard.add(dIc);
      var dCoil = PARTS.createInductorChip(10, 10, 5.5, 0x343a40); dCoil.position.set(1.2, dTop, -0.5); dutBoard.add(dCoil);
      var dIc2 = PARTS.createIC(6, 5, 1.5, 6); dIc2.position.set(1.6, dTop, 1.4); dutBoard.add(dIc2);
      dutBoard.position.set(5.5, 0, -2.5);
      reg(dutBoard, {
        id: 'dut-board',
        name: '시험 대상 회로 보드 (스위칭 전원·제어부)',
        role: '근접장 프로브로 훑어 잡음이 나오는 정확한 부품과 배선을 찾는 대상 보드입니다.',
        caution: '기준판 M3 스페이서 15 mm로 띄워 고정하고 프로브가 금속 부품에 직접 닿지 않게 스페이서를 유지하세요.'
      });

      // 5) L자 좌표 자 (Ruler_L1 · 45x45 mm) — DUT 모서리에 밀착
      var ruler = B.createRulerL(THREE, 'L1', 0);
      ruler.position.set(3.2, dTop + 0.02, -3.7);
      reg(ruler, {
        id: 'ruler-l1',
        name: 'L자 좌표 자 (Ruler_L1 · 45 × 45 mm · 5 mm 눈금)',
        role: '5 mm 간격 눈금과 A/B/C × 1/2/3 좌표를 제공해 대책 전후 같은 위치를 정확히 다시 잴 수 있습니다.',
        caution: '테이프 등으로 보드 모서리에 고정해 측정 중 움직이지 않게 합니다.'
      });

      // 6) 일정 높이 스페이서 (비전도성 받침 블록)
      var spacer = new THREE.Mesh(
        new THREE.CylinderGeometry(0.42, 0.42, 0.50, 20),
        new THREE.MeshStandardMaterial({ color: 0xf1efe8, roughness: 0.48, transparent: true, opacity: 0.85 })
      );
      spacer.position.set(6.7, dTop + 0.25, -2.9);
      reg(spacer, {
        id: 'probe-spacer',
        name: '일정 높이 비전도성 스페이서 (높이 고정)',
        role: '프로브 루프와 보드 사이 거리를 항상 일정한 밀리미터 높이로 유지해 반복 측정 오차를 없앱니다.',
        caution: '프로브 높이가 1 mm만 달라져도 신호 크기가 크게 변하므로 반드시 스페이서 높이(mm)를 기록하세요.'
      });

      // 7) 활성 20 mm 자기장 프로브 (H20-1) — 스페이서 위에서 탐색 자세
      var h20 = B.createNearFieldProbe(THREE, PARTS, {
        id: 'h20-active', label: 'H20-1', subLabel: '20 mm 자기장', type: 'H', wMm: 24, loopDiaMm: 20, seed: 3, liftMm: 0
      });
      h20.position.set(6.7, dTop + 0.52, 1.8);
      h20.rotation.x = 0.06;
      reg(h20, {
        id: 'probe-h20',
        name: '20 mm 자기장 프로브 (H20-1 · 광역 탐색용)',
        role: '큰 20 mm 루프로 보드 전체에서 잡음이 가장 센 구역을 빠르게 찾아냅니다.',
        caution: '손잡이 QR 이름(H20-1)을 확인해 교정표와 일치시키세요.'
      });

      // 8) 정밀 프로브 대기 세트 (5 mm 루프 H05-1 + 전기장 E-1)
      var fineSet = new THREE.Group();
      var h05 = B.createNearFieldProbe(THREE, PARTS, {
        id: 'h05-stby', label: 'H05-1', subLabel: '5 mm 정밀', type: 'H', wMm: 12, loopDiaMm: 5, seed: 11, liftMm: 6
      });
      h05.position.set(-0.9, 0, 0);
      fineSet.add(h05);
      var e1 = B.createNearFieldProbe(THREE, PARTS, {
        id: 'e1-stby', label: 'E-1', subLabel: '전기장 팁', type: 'E', wMm: 11, loopDiaMm: 0, seed: 17, liftMm: 6
      });
      e1.position.set(0.9, 0, 0);
      fineSet.add(e1);
      fineSet.position.set(11.6, 0, 9.2);
      reg(fineSet, {
        id: 'probe-fine',
        name: '정밀 탐색 프로브 세트 (5 mm 루프 H05-1 · 전기장 E-1)',
        role: '20 mm 루프로 찾은 구역에서 5 mm 자기장 루프로 ±2.5 mm 단위 전류선을 짚어내고, 전기장 팁으로 고전압 스위칭 지점을 구분합니다.',
        caution: '프로브 교체 시마다 PC 소프트웨어에서 해당 프로브의 QR ID와 교정표를 바꿔 선택하세요.'
      });

      // 9) 시험 대상 크레인 센서 (공개용 스위치 대응) + 분리된 24 V 전원 장치 (LRS-24-350)
      var sensorObj = window.GUIDE3D_SENSOR
        ? (sensorMode === 'generic' ? window.GUIDE3D_SENSOR.createGenericSensor(THREE, PARTS) : window.GUIDE3D_SENSOR.createDetailedSensor(THREE, PARTS))
        : PARTS.createInstrumentBox({ wMm: 110, dMm: 110, hMm: 125, bodyColor: 0x3b4d54, accentColor: 0x197d71, frontText: '시험 대상 센서' });
      sensorObj.position.set(19.5, 0, 5.5);
      reg(sensorObj, {
        id: 'eut-sensor',
        name: '시험 대상 크레인 센서 (외부 24 V 전원과 분리)',
        role: '실제 동작 상태에서 제어부와 배선 주변의 근접장 잡음을 탐색하는 시험 대상 센서입니다. 화면 위 단추로 공개용 일반 상자로 바꿀 수 있습니다.',
        caution: '상부 회전부가 움직일 때 프로브나 케이블이 닿지 않도록 주의하세요.'
      });

      var psu = PARTS.createInstrumentBox({ wMm: 115, dMm: 95, hMm: 48, bodyColor: 0x596870, accentColor: 0xcf752d, frontText: '24 V 전원 LRS-24' });
      psu.position.set(19.0, 0, -11.5);
      reg(psu, {
        id: 'dc-psu-lrs24',
        name: '24 V 직류 전원 장치 (LRS-24-350 · 센서와 분리 배치)',
        role: '시험 대상 센서·보드에 24 V 직류 전원을 공급하는 별도 벤치 전원 장치입니다. 센서 본체와 물리적으로 떨어뜨려 전원 장치 자체 잡음과 구분합니다.',
        caution: '1단계 바탕 노이즈 측정 시 반드시 전원을 꺼 두세요.'
      });

      // 케이블 연결
      reg(PARTS.createCable([[-21.1, 1.5, -7.8], [-22.5, 0.45, -2.0], [-22.0, 0.45, 7.2], [-21.0, 1.2, 8.0]], 1.4, 0x3d556b), {
        id: 'cable-usb-vna', name: '측정 PC ↔ LibreVNA USB 케이블', role: '분석기 스펙트럼 데이터를 측정용 PC로 전달합니다.'
      });
      reg(PARTS.createCable([[-19.8, 1.5, -7.8], [-14.0, 0.5, -4.5], [-6.5, 0.5, 1.8], [-3.9, 1.8, 5.2]], 1.4, 0x197d71), {
        id: 'cable-usb-preamp', name: '측정 PC ↔ 프리앰프 USB-C 케이블', role: '신호 증폭기(Preamp_GALI74)에 독립 5 V 전원을 공급하고 증폭 ON/우회 OFF 명령을 보냅니다.'
      });
      reg(PARTS.createCable([[6.7, dTop + 0.55, 8.2], [5.8, 1.8, 11.2], [2.4, 1.2, 12.2], [-6.8, 1.4, 11.2], [-6.3, 1.7, 9.1]], 1.5, 0x1a1e22), {
        id: 'cable-probe-preamp', name: '프로브 → 프리앰프 입력 50 Ω 동축 케이블', role: '근접장 프로브의 SMA 출력에서 신호 증폭기 입력(IN)으로 신호를 전달합니다.'
      });
      reg(PARTS.createCable([[3.3, 1.7, 9.1], [4.5, 1.0, 13.6], [-4.5, 0.6, 14.5], [-12.0, 0.7, 13.4], [-12.2, 1.2, 11.9]], 1.5, 0x1a1e22), {
        id: 'cable-preamp-vna', name: '프리앰프 출력 → LibreVNA 50 Ω 동축 케이블', role: '증폭되거나 우회된 50 Ω 신호를 분석기 입력으로 보냅니다.'
      });

      return { group: group, highlightMap: highlightMap, source: 'procedural', glbMeshCount: 0 };
    }
  });

  /* ==========================================================================
   * 장면 5: 콤 제너레이터로 자가 점검 (scene-comb · 4단계)
   * ========================================================================== */
  window.GUIDE3D_SCENES.push({
    id: 'scene-comb',
    name: '콤 제너레이터로 자가 점검',
    status: 'ready',
    specIds: 'C1–C4, U1–U4',
    summary: '본격적인 제품 시험 전에 일정 간격 기준 신호원(콤 제너레이터)을 분석기(LibreVNA)에 연결해 케이블·감쇠기·분석기 전체 경로가 정상인지 1분 안에 자동 점검하는 순서입니다.',
    defaultCamera: { pos: [0, 28, 38], target: [0, 2.0, 0] },
    steps: [
      {
        step: 1,
        title: '시험 대상을 끈 채로 바탕 노이즈 측정',
        desc: '시험 대상과 콤 제너레이터 출력을 모두 끈(부팅 기본 OFF) 상태에서 LibreVNA와 동축 케이블 경로의 바탕 노이즈를 먼저 기록합니다.',
        highlightIds: ['meas-pc', 'cable-usb-vna', 'librevna', 'cable-comb-rf1', 'comb-atten', 'cable-comb-rf2', 'comb-board'],
        camera: { pos: [-4, 20, 28], target: [-2, 1.8, 5.5] }
      },
      {
        step: 2,
        title: 'USB-C 한 가닥 연결 (부팅 기본 출력 꺼짐 확인)',
        desc: '측정 PC에서 콤 제너레이터로 USB-C 케이블 한 가닥만 연결합니다(현장에서는 오른쪽 보조배터리로 독립 구동 가능). 전원이 들어와도 출력 LED가 꺼져 있고 고주파 출력이 나오지 않음을 확인합니다.',
        highlightIds: ['meas-pc', 'cable-usb-comb', 'comb-board', 'power-bank'],
        camera: { pos: [5, 22, 26], target: [4, 2.0, -1.5] }
      },
      {
        step: 3,
        title: 'PC 명령 또는 버튼으로 간격·파형 선택',
        desc: '측정 PC 명령(또는 앞면 버튼 4개)으로 빗살 간격(16·8·4·2·1 MHz)과 파형(네모파 / 3–5 ns 좁은 펄스)을 고르고 출력을 켭니다. 앞면 LED 8개 표시가 설정과 일치하는지 확인합니다.',
        highlightIds: ['meas-pc', 'cable-usb-comb', 'comb-board'],
        camera: { pos: [7, 18, 23], target: [4.2, 1.8, 3.5] }
      },
      {
        step: 4,
        title: '1분 자동 스캔으로 기준 스펙트럼과 정상·이상 판정',
        desc: '측정 PC가 LibreVNA로 60초 안에 전체 대역을 자동 스캔한 뒤, 저장해 둔 1호기 기준 스펙트럼과 빗살 주파수·크기·누락 여부를 비교해 정상/이상을 판정하고 출력을 자동으로 끕니다.',
        highlightIds: ['comb-board', 'cable-comb-rf1', 'comb-atten', 'cable-comb-rf2', 'librevna', 'cable-usb-vna', 'meas-pc'],
        camera: { pos: [0, 28, 38], target: [0, 2.0, 0] }
      }
    ],
    build: function (THREE, PARTS) {
      var B = window.GUIDE3D_PANEL1_BUILDERS;
      var group = new THREE.Group();
      var highlightMap = {};

      function reg(obj, info) {
        PARTS.tagPart(obj, info);
        highlightMap[info.id] = obj;
        group.add(obj);
        return obj;
      }

      var plate = PARTS.createReferencePlate(460, 320);
      group.add(plate);
      highlightMap['reference-plate'] = plate;

      var pc = createBenchPC(THREE, '측정용 데스크톱 PC (1분 자동 점검)', '● LibreVNA 1분 스캔', '● CombGen USB-C 제어');
      pc.position.set(-11.5, 0, -8.0);
      reg(pc, {
        id: 'meas-pc',
        name: '측정용 고성능 데스크톱 PC',
        role: '콤 제너레이터 ON/OFF·간격·파형 제어와 LibreVNA 스펙트럼 수집을 자동으로 묶어 60초 안에 정상/이상을 판정합니다.'
      });

      var vna = PARTS.createInstrumentBox({ wMm: 112, dMm: 67, hMm: 30, bodyColor: 0x2c373e, accentColor: 0x197d71, frontText: 'LibreVNA' });
      vna.position.set(-11.0, 0, 6.2);
      reg(vna, {
        id: 'librevna',
        name: '주파수 분석기 (LibreVNA)',
        role: '콤 제너레이터가 내보내는 일정 간격 빗살 신호를 스캔해 기준 스펙트럼과 비교합니다.',
        caution: '입력 한도(−5 dBm)를 지키도록 확인된 감쇠 경로를 사용하세요.'
      });

      var comb = B.buildCombBoard(THREE, PARTS, null);
      comb.position.set(7.5, 0, 4.8);
      reg(comb, {
        id: 'comb-board',
        name: '콤 제너레이터 (CombGen · 75 × 55 mm · 15 mm 스페이서)',
        role: '16·8·4·2·1 MHz 일정 간격 기준 신호원입니다. USB-C 한 가닥으로 전원과 제어를 함께 처리하며 부팅 시 출력은 항상 꺼져 있습니다.',
        caution: '전원 인가 직후 출력 LED 꺼짐을 확인하고, 시험이 끝나면 출력을 끕니다.'
      });

      var atten = PARTS.createAttenuator('20 dB');
      atten.rotation.y = Math.PI / 2;
      atten.position.set(-0.2, 0.85, 8.8);
      reg(atten, {
        id: 'comb-atten',
        name: '50 Ω 감쇠기 점검 구간 (20 dB · 보호 확인용)',
        role: '기준 스펙트럼 저장 당시와 같은 보호·감쇠 조건을 유지해 분석기 입력 한도를 지킵니다.',
        caution: '기준 스펙트럼과 같은 감쇠값을 써야 레벨 비교가 정확합니다.'
      });

      var pb = createPowerBank(THREE);
      pb.position.set(13.5, 0, -7.2);
      reg(pb, {
        id: 'power-bank',
        name: '5 V 보조배터리 (PC 없이 현장 독립 점검용)',
        role: 'PC가 없는 현장에서는 보조배터리와 콤 제너레이터 앞면 버튼 4개만으로 기준 신호를 켤 수 있습니다.',
        caution: '보조배터리 30–60초 자동 절전 여부는 시제품 시험에서 확인합니다.'
      });

      reg(PARTS.createCable([[-16.1, 1.5, -4.3], [-17.6, 0.45, 0.5], [-17.2, 0.45, 5.8], [-16.6, 1.1, 6.2]], 1.4, 0x3d556b), {
        id: 'cable-usb-vna', name: '측정 PC ↔ LibreVNA USB 케이블', role: '자동 스캔 명령과 스펙트럼 데이터를 주고받습니다.'
      });
      reg(PARTS.createCable([[-14.8, 1.5, -4.3], [-9.0, 0.5, -1.8], [-1.0, 0.5, 1.2], [3.6, 1.8, 4.2]], 1.4, 0x197d71), {
        id: 'cable-usb-comb', name: '측정 PC ↔ 콤 제너레이터 USB-C 케이블 (단일선)', role: '별도 전원 없이 USB-C 한 가닥으로 5 V 전원과 간격·파형 제어 명령을 함께 전달합니다.'
      });
      reg(PARTS.createCable([[11.8, 1.7, 5.2], [12.8, 1.1, 8.2], [6.5, 0.85, 9.2], [1.2, 0.85, 8.8]], 1.5, 0x1a1e22), {
        id: 'cable-comb-rf1', name: '콤 제너레이터 → 감쇠기 50 Ω 동축 케이블', role: '콤 제너레이터 SMA 출력에서 점검 경로로 기준 신호를 보냅니다.'
      });
      reg(PARTS.createCable([[-1.6, 0.85, 8.8], [-5.2, 0.65, 10.6], [-7.8, 0.85, 10.2], [-7.6, 1.1, 9.8]], 1.5, 0x1a1e22), {
        id: 'cable-comb-rf2', name: '감쇠기 → LibreVNA 50 Ω 동축 케이블', role: '기준 빗살 신호를 분석기 입력 단자로 연결합니다.'
      });

      return { group: group, highlightMap: highlightMap, source: 'procedural', glbMeshCount: 0 };
    }
  });

  /* ==========================================================================
   * 장면 6: 코일 측정 지그로 인덕턴스 확인 (scene-coil · 4단계 · 실물 KiCad GLB CoilJig 사용!)
   * ========================================================================== */
  window.GUIDE3D_SCENES.push({
    id: 'scene-coil',
    name: '코일 측정 지그로 인덕턴스 확인',
    status: 'ready',
    specIds: 'S2',
    summary: '전원선 측정기(LISN)에 실장할 2.5 µH 공심 코일을 직접 감은 뒤, KiCad 실물 코일 측정 지그(CoilJig)에 올려 유도 용량(2.5 µH ±10%)과 자기 공진 주파수(120 MHz 이상)를 확인하고 권선 간격을 맞추는 순서입니다.',
    defaultCamera: { pos: [0, 27, 36], target: [0, 2.0, 0] },
    steps: [
      {
        step: 1,
        title: '시험 대상을 끈 채로 바탕 노이즈 측정 및 지그 교정',
        desc: '시험 대상 코일을 올리지 않은 빈 상태에서 바탕 노이즈를 확인하고, 코일 측정 지그 하단의 개방(Open)·단락(Short)·50 Ω 부하·직결(Thru) 패드로 분석기 기준면을 교정해 지그 기생 성분을 제거합니다.',
        highlightIds: ['meas-pc', 'cable-usb-vna', 'librevna', 'cable-coil-p1', 'cable-coil-p2', 'coil-jig-board'],
        camera: { pos: [-3, 19, 26], target: [-1, 1.8, 5.2] }
      },
      {
        step: 2,
        title: '직접 감은 2.5 µH 공심 코일을 지그 중앙에 장착',
        desc: '직경 20 mm 보빈에 약 16회 감은 구리 공심 코일을 코일 측정 지그 중앙의 48 × 26 mm 거치대 패드(외측 42 mm 구멍 또는 내측 30 mm 패드)에 장착합니다.',
        highlightIds: ['coil-jig-board', 'dut-air-coil'],
        camera: { pos: [9.5, 11.5, 13.5], target: [6.8, 2.4, 4.5] }
      },
      {
        step: 3,
        title: '150 kHz~200 MHz 스윕으로 인덕턴스·자기 공진 확인',
        desc: '측정 PC에서 LibreVNA로 150 kHz~200 MHz 구간을 스윕해 저주파 유도 용량이 2.5 µH ±10%(2.25–2.75 µH) 안에 드는지, 첫 임피던스 피크인 자기 공진 주파수가 120 MHz 이상인지 확인합니다.',
        highlightIds: ['meas-pc', 'cable-usb-vna', 'librevna', 'cable-coil-p1', 'cable-coil-p2', 'coil-jig-board', 'dut-air-coil'],
        camera: { pos: [-2, 26, 35], target: [0, 2.0, 1.0] }
      },
      {
        step: 4,
        title: '권선 간격 미세 조정 후 합격 코일 4개를 LISN에 실장',
        desc: '권선 간격(피치)을 살짝 넓히거나 좁혀 2.5 µH 목표에 정확히 맞춘 뒤, 합격 판정을 받은 공심 코일 4개를 모아 전원선 측정기(LISN)에 직교(90°) 배치로 실장합니다.',
        highlightIds: ['dut-air-coil', 'coil-pass-tray'],
        camera: { pos: [12, 18, 16], target: [10, 2.0, -2.5] }
      }
    ],
    build: function (THREE, PARTS) {
      var group = new THREE.Group();
      var highlightMap = {};

      function reg(obj, info) {
        PARTS.tagPart(obj, info);
        highlightMap[info.id] = obj;
        group.add(obj);
        return obj;
      }

      var plate = PARTS.createReferencePlate(460, 320);
      group.add(plate);
      highlightMap['reference-plate'] = plate;

      var pc = createBenchPC(THREE, '측정용 데스크톱 PC (코일 검증)', '● 150 kHz–200 MHz 스윕', '● 목표 2.5 µH / ≥120 MHz');
      pc.position.set(-11.5, 0, -8.0);
      reg(pc, {
        id: 'meas-pc',
        name: '측정용 고성능 데스크톱 PC',
        role: 'LibreVNA 2포트 스윕 결과에서 코일 유도 용량(µH)과 자기 공진 주파수(MHz)를 계산해 합격을 판정합니다.'
      });

      var vna = PARTS.createInstrumentBox({ wMm: 112, dMm: 67, hMm: 30, bodyColor: 0x2c373e, accentColor: 0x197d71, frontText: 'LibreVNA' });
      vna.position.set(-11.0, 0, 6.0);
      reg(vna, {
        id: 'librevna',
        name: '벡터 회로망 분석기 (LibreVNA · 포트 1·2)',
        role: '150 kHz~200 MHz 대역을 스윕해 공심 코일의 유도 용량과 자기 공진 주파수를 정밀 측정합니다.'
      });

      // 합격 공심 코일 4개 보관 트레이 (뒤 오른쪽)
      var tray = new THREE.Group();
      var trayBase = new THREE.Mesh(
        new THREE.BoxGeometry(12.5, 0.35, 9.6),
        new THREE.MeshStandardMaterial({ color: 0x2a363c, roughness: 0.65 })
      );
      trayBase.position.y = 0.175;
      tray.add(trayBase);
      [[-2.8, -2.1], [2.8, -2.1], [-2.8, 2.1], [2.8, 2.1]].forEach(function (pt) {
        var c = PARTS.createAirCoil(20, 35, 16);
        c.position.set(pt[0], 0.35, pt[1]);
        tray.add(c);
      });
      tray.position.set(11.5, 0, -6.5);
      reg(tray, {
        id: 'coil-pass-tray',
        name: '합격 공심 코일 4개 대기 트레이 (LISN 실장용)',
        role: '2.5 µH ±10%와 자기 공진 120 MHz 이상을 통과한 코일 4개입니다. +선 2개와 −선 2개로 전원선 측정기(LISN)에 90° 직교 실장합니다.',
        caution: 'LISN에 실장한 뒤에도 전체 임피던스 곡선(5 µH 모드)을 다시 확인하세요.'
      });

      // 실물 KiCad GLB CoilJig 적재 (폴백 포함)
      return loadGlbOrFallback(THREE, PARTS, 'coil-jig', { wMm: 75, dMm: 40, holeInsetMm: 4.0 }, function () {
        var fb = PARTS.createBoard({ wMm: 75, dMm: 40, standoffHeightMm: STANDOFF_MM, silkTitle: 'COIL JIG 75×40', silkWarn: '48×26 DUT' });
        var top = fb.userData.boardTopY || 1.66;
        var sL = PARTS.createSMA(); sL.position.set(-3.75, top, -0.4); sL.rotation.y = -Math.PI / 2; fb.add(sL);
        var sR = PARTS.createSMA(); sR.position.set(3.75, top, -0.4); sR.rotation.y = Math.PI / 2; fb.add(sR);
        return fb;
      }).then(function (jig) {
        jig.position.set(6.8, 0, 4.5);
        var jTop = (jig.userData && jig.userData.boardTopY) || 1.66;
        var glbMeshes = (jig.userData && jig.userData.glbMeshCount) || 0;
        reg(jig, {
          id: 'coil-jig-board',
          name: '코일 측정 지그 (CoilJig · 75 × 40 mm' + (glbMeshes > 0 ? ' · KiCad 실물' : '') + ')',
          role: '중앙 48 × 26 mm 거치대와 하단 개방·단락·50 Ω·직결 교정 패드를 갖춘 Claude 검토 통과 지그입니다.',
          caution: '기준판 M3 황동 스페이서 15 mm 위에 안착합니다.'
        });

        // 지그 중앙 48x26 mm 거치대 위 손으로 감은 Ø20 mm 2.5 µH 공심 코일
        var dutCoil = PARTS.createAirCoil(20, 35, 16);
        dutCoil.position.set(6.8, jTop + 0.02, 4.1);
        reg(dutCoil, {
          id: 'dut-air-coil',
          name: '시험 대상 공심 코일 (직경 20 mm · 16회 · 목표 2.5 µH)',
          role: '직경 1.4 mm 구리선을 20 mm 보빈에 16회 감은 공심 코일입니다. 권선 간격(30–43 mm)을 미세 조정해 2.25–2.75 µH에 맞춥니다.',
          caution: '자기 공진 주파수(SRF)가 120 MHz 이상이어야 자동차용 108 MHz 대역까지 안정적으로 동작합니다.'
        });

        reg(PARTS.createCable([[-16.1, 1.5, -4.3], [-17.5, 0.45, 0.5], [-17.2, 0.45, 5.5], [-16.6, 1.1, 6.0]], 1.4, 0x3d556b), {
          id: 'cable-usb-vna', name: '측정 PC ↔ LibreVNA USB 케이블', role: '코일 스윕 데이터를 측정용 PC로 전달합니다.'
        });
        reg(PARTS.createCable([[-8.0, 1.1, 9.8], [-7.0, 0.65, 11.2], [-1.5, 0.65, 10.0], [1.6, 1.4, 5.2], [2.4, jTop + 0.05, 4.1]], 1.5, 0x1a1e22), {
          id: 'cable-coil-p1', name: 'LibreVNA 포트 1 → 지그 입력 50 Ω 동축 케이블', role: '분석기 송신 포트에서 코일 측정 지그 왼쪽 SMA로 측정 신호를 보냅니다.'
        });
        reg(PARTS.createCable([[11.2, jTop + 0.05, 4.1], [12.6, 1.2, 6.2], [11.2, 0.65, 12.2], [-2.5, 0.65, 13.0], [-6.6, 1.0, 10.6], [-6.7, 1.1, 9.8]], 1.5, 0x1a1e22), {
          id: 'cable-coil-p2', name: '지그 출력 → LibreVNA 포트 2 50 Ω 동축 케이블', role: '코일을 통과한 2포트 신호를 분석기 수신 포트로 돌려보냅니다.'
        });

        return {
          group: group,
          highlightMap: highlightMap,
          source: glbMeshes > 0 ? 'scene-kicad' : 'procedural',
          glbMeshCount: glbMeshes
        };
      });
    }
  });

  /* ==========================================================================
   * 장면 7: 발룬으로 통신선 측정기 검증 (scene-balun · 5단계 · 실물 KiCad GLB 3종 사용!)
   * ========================================================================== */
  window.GUIDE3D_SCENES.push({
    id: 'scene-balun',
    name: '발룬으로 통신선 측정기 검증',
    status: 'ready',
    specIds: 'I4, S3',
    summary: '1:2 차동 변환 발룬(Balun2P)과 100 Ω 차동 교정 보드(SOLT_100R), 그리고 판넬 2 KiCad 실물 지그(150↔50 Ω L-패드 · OSL 스타 지그)로 통합 이더넷 측정기(ISN_T8)의 2쌍(100메가)·4쌍(1기가) 모드 특성을 검증하는 순서입니다.',
    defaultCamera: { pos: [0, 35, 48], target: [0, 2.0, 0] },
    steps: [
      {
        step: 1,
        title: '시험 대상을 끈 채로 바탕 노이즈 측정 및 50 Ω 교정',
        desc: '모든 전원과 시험 대상을 끈 상태에서 LibreVNA의 바탕 노이즈를 기록하고, OSL 지그로 50 Ω 단일종단 기준면을 먼저 교정합니다.',
        highlightIds: ['meas-pc', 'cable-usb-vna', 'librevna', 'osl-board'],
        camera: { pos: [-8, 24, 34], target: [-6, 1.8, 2] }
      },
      {
        step: 2,
        title: '1:2 발룬과 100 Ω 교정 보드로 차동 기준면 교정',
        desc: '50 Ω 단일종단을 100 Ω 차동으로 바꾸는 1:2 발룬(Balun2P)과 100 Ω 차동 교정 보드(SOLT_100R: 개방·단락·100 Ω 부하·2×Thru)로 차동 기준면을 교정하고, 검증용 스루 잔류 손실이 0 dB인지 확인합니다.',
        highlightIds: ['librevna', 'cable-vna-balun', 'balun-board', 'cable-balun-solt', 'solt-board'],
        camera: { pos: [-2, 18, 28], target: [0, 1.8, 9.0] }
      },
      {
        step: 3,
        title: 'L-패드·OSL 지그로 통합 이더넷 측정기 2쌍 모드 검증',
        desc: '150↔50 Ω 임피던스 변환 L-패드와 OSL 기준면 지그를 거쳐 통합 이더넷 측정기(ISN_T8 · 무전원 기본 2쌍 100메가 모드)의 공통모드 임피던스(150 ± 20 Ω)와 분배 계수(약 9.5 dB)를 검증합니다.',
        highlightIds: ['librevna', 'cable-vna-lpad', 'lpad-board', 'osl-board', 'cable-lpad-isn', 'isn-t8-board', 'cable-isn-vna', 'ctrl2-board'],
        camera: { pos: [3, 28, 38], target: [4, 1.8, 0.5] }
      },
      {
        step: 4,
        title: 'PC에서 4쌍 모드(1기가비트)로 전환해 동일 기준 검증',
        desc: '측정용 PC에서 CTRL_2(USB-C · 16핀 헤더)로 통합 이더넷 측정기를 4쌍 모드(1기가비트)로 전환한 뒤, 동일하게 공통모드 임피던스(150 ± 20 Ω)·분배 계수(약 9.5 dB)·균형(LCL)을 모두 검증합니다.',
        highlightIds: ['meas-pc', 'cable-usb-ctrl2', 'ctrl2-board', 'cable-ctrl2-isn', 'isn-t8-board', 'cable-isn-vna', 'librevna'],
        camera: { pos: [8, 26, 32], target: [8, 2.0, -4.0] }
      },
      {
        step: 5,
        title: '검증 통과 기록 후 실전 크레인 시험에 투입',
        desc: '2쌍(100메가)과 4쌍(1기가) 양 모드의 교정·검증 데이터를 측정 PC에 기록하고, 합격한 통합 이더넷 측정기와 제어 보드를 실전 크레인 시스템 시험에 투입합니다.',
        highlightIds: ['meas-pc', 'isn-t8-board', 'ctrl2-board', 'lpad-board', 'osl-board', 'balun-board'],
        camera: { pos: [0, 35, 48], target: [0, 2.0, 0] }
      }
    ],
    build: function (THREE, PARTS) {
      var B = window.GUIDE3D_PANEL1_BUILDERS;
      var group = new THREE.Group();
      var highlightMap = {};

      function reg(obj, info) {
        PARTS.tagPart(obj, info);
        highlightMap[info.id] = obj;
        group.add(obj);
        return obj;
      }

      var plate = PARTS.createReferencePlate(580, 380);
      group.add(plate);
      highlightMap['reference-plate'] = plate;

      var pc = createBenchPC(THREE, '측정용 데스크톱 PC (발룬·ISN 검증)', '● LibreVNA 교정·검증', '● CTRL_2 2쌍↔4쌍 전환');
      pc.position.set(-18.5, 0, -11.5);
      reg(pc, {
        id: 'meas-pc',
        name: '측정용 고성능 데스크톱 PC (USB 2가닥)',
        role: 'LibreVNA 교정·검증 스윕을 수행하고 CTRL_2로 통합 이더넷 측정기의 2쌍/4쌍 모드를 전환해 양쪽 모드를 모두 검증합니다.'
      });

      var vna = PARTS.createInstrumentBox({ wMm: 112, dMm: 67, hMm: 30, bodyColor: 0x2c373e, accentColor: 0x197d71, frontText: 'LibreVNA' });
      vna.position.set(-18.5, 0, 8.2);
      reg(vna, {
        id: 'librevna',
        name: '벡터 회로망 분석기 (LibreVNA)',
        role: '50 Ω 교정, 100 Ω 차동 교정, 통합 이더넷 측정기 150 Ω 임피던스·분배·균형(LCL) 검증을 수행합니다.'
      });

      // 앞줄 판넬 1 예시 보드 2종: Balun2P + SOLT_100R (15 mm 스페이서)
      var balun = B.buildBalun2PBoard(THREE, PARTS, null);
      balun.position.set(-4.0, 0, 9.5);
      reg(balun, {
        id: 'balun-board',
        name: '1:2 차동 변환 발룬 보드 (Balun2P · 80 × 55 mm · 형태 예시)',
        role: '50 Ω 단일종단 포트를 100 Ω 차동 선로로 변환하는 WBC2-1TLC 기반 발룬 보드(0.2–500 MHz)입니다.',
        caution: '판넬 1(4층 · 12월 말) 제작 예정 보드입니다. 기준판 M3 스페이서 15 mm.'
      });

      var solt = B.buildSolt100Board(THREE, PARTS, null);
      solt.position.set(6.8, 0, 9.5);
      reg(solt, {
        id: 'solt-board',
        name: '100 Ω 차동 교정 보드 (SOLT_100R · 80 × 55 mm · 형태 예시)',
        role: '개방·단락·100 Ω 정밀 부하·2×Thru 기준 선로로 차동 경로를 교정하고 잔류 손실 0 dB를 확인합니다.',
        caution: '판넬 1(4층 · 12월 말) 제작 예정 보드입니다. 기준판 M3 스페이서 15 mm.'
      });

      // 실물 KiCad GLB 3종(+ CTRL 있으면 4종) 병렬 적재
      return Promise.all([
        loadGlbOrFallback(THREE, PARTS, 'lpad', { wMm: 45, dMm: 60, holeInsetMm: 4.0 }, function () {
          return PARTS.createBoard({ wMm: 45, dMm: 60, standoffHeightMm: STANDOFF_MM, silkTitle: 'L-PAD 45×60' });
        }),
        loadGlbOrFallback(THREE, PARTS, 'osl', { wMm: 90, dMm: 55, holeInsetMm: 4.5 }, function () {
          return PARTS.createBoard({ wMm: 90, dMm: 55, standoffHeightMm: STANDOFF_MM, silkTitle: 'OSL STAR 90×55' });
        }),
        loadGlbOrFallback(THREE, PARTS, 'isn-t8', { wMm: 145, dMm: 100, holeInsetMm: 5.0 }, function () {
          return PARTS.createBoard({ wMm: 145, dMm: 100, standoffHeightMm: STANDOFF_MM, silkTitle: 'ISN_T8 145×100', silkWarn: 'PoE 금지' });
        }),
        loadGlbOrFallback(THREE, PARTS, 'ctrl', { wMm: 60, dMm: 45, holeInsetMm: 4.0 }, function () {
          return B.buildCtrlBoard(THREE, PARTS, null, 'CTRL_2 60×45');
        })
      ]).then(function (boards) {
        var lpad = boards[0], osl = boards[1], isn = boards[2], ctrl2 = boards[3];
        var totalGlb = (lpad.userData.glbMeshCount || 0) + (osl.userData.glbMeshCount || 0) +
                       (isn.userData.glbMeshCount || 0) + (ctrl2.userData.glbMeshCount || 0);

        lpad.position.set(-4.5, 0, -1.5);
        reg(lpad, {
          id: 'lpad-board',
          name: '150 ↔ 50 Ω 임피던스 변환 L-패드 (150_50_LPad_x2' + (lpad.userData.glbMeshCount ? ' · KiCad 실물' : '') + ')',
          role: '50 Ω 분석기와 150 Ω 통신선 측정기 사이 임피던스를 최소 손실(9.98 dB)로 맞춥니다.',
          caution: 'Claude 검토 통과 실물 보드 · 기준판 M3 스페이서 15 mm.'
        });

        osl.position.set(4.2, 0, -1.5);
        reg(osl, {
          id: 'osl-board',
          name: 'OSL 기준면 · 50 Ω 스타 분배기 (OSL_StarJig' + (osl.userData.glbMeshCount ? ' · KiCad 실물' : '') + ')',
          role: '바나나·RJ45 8선 공통 단락 기준면과 3포트 50 Ω 저항성 스타 분배기를 제공합니다.',
          caution: '바나나 잭 하단 너트 여유용 15 mm M3 스페이서 필수.'
        });

        isn.position.set(17.8, 0, -0.5);
        reg(isn, {
          id: 'isn-t8-board',
          name: '통합 이더넷 측정기 (ISN_T8 · 145 × 100 mm' + (isn.userData.glbMeshCount ? ' · KiCad 실물' : '') + ')',
          role: '1장의 보드에서 2쌍(100메가·무전원 기본)과 4쌍(1기가) 모드를 모두 검증하는 통합 측정기입니다.',
          caution: '두 모드 모두 150 ± 20 Ω 및 분배 약 9.5 dB 기준 충족 여부를 확인합니다.'
        });

        ctrl2.position.set(16.0, 0, -11.5);
        reg(ctrl2, {
          id: 'ctrl2-board',
          name: '공통 USB 제어 보드 (CTRL_2 · 60 × 45 mm' + (ctrl2.userData.glbMeshCount ? ' · KiCad 실물' : '') + ')',
          role: '측정용 PC와 USB-C로 연결되어 통합 이더넷 측정기(ISN_T8)의 4쌍/2쌍 및 데이터/실드 릴레이를 전환합니다.'
        });

        // 케이블 연결
        reg(PARTS.createCable([[-23.1, 1.5, -7.8], [-24.8, 0.45, -1.0], [-24.5, 0.45, 7.6], [-24.0, 1.1, 8.2]], 1.4, 0x3d556b), {
          id: 'cable-usb-vna', name: '측정 PC ↔ LibreVNA USB 케이블', role: '교정·검증 스윕 데이터를 측정용 PC로 전달합니다.'
        });
        reg(PARTS.createCable([[-21.8, 1.5, -7.8], [-15.0, 0.5, -13.5], [-4.0, 0.5, -14.2], [8.0, 0.6, -13.6], [13.0, 1.7, -11.5]], 1.4, 0x197d71), {
          id: 'cable-usb-ctrl2', name: '측정 PC ↔ CTRL_2 USB-C 케이블', role: '4단계에서 통합 이더넷 측정기를 2쌍 모드에서 4쌍 모드(1기가비트)로 전환하는 제어 케이블입니다.'
        });
        reg(PARTS.createCable([[16.0, 2.0, -9.2], [16.5, 2.0, -7.2], [17.4, 2.0, -5.5]], 1.25, 0x737879), {
          id: 'cable-ctrl2-isn', name: 'CTRL_2 ↔ ISN_T8 16핀 제어 리본선', role: 'RLY_3(4쌍/2쌍 전환)와 RLY_1·2(데이터/실드 전환) 신호를 전달합니다.'
        });
        reg(PARTS.createCable([[-14.5, 1.1, 11.8], [-12.2, 0.8, 12.2], [-9.2, 1.4, 10.6], [-8.0, 1.7, 9.5]], 1.4, 0x1a1e22), {
          id: 'cable-vna-balun', name: 'LibreVNA → 발룬(Balun2P) 50 Ω 동축 케이블', role: '분석기 단일종단 포트를 1:2 차동 발룬 입력으로 연결합니다.'
        });
        reg(PARTS.createCable([[0.0, 1.7, 9.5], [1.4, 1.7, 9.5], [2.8, 1.7, 9.5]], 1.35, 0x2563eb), {
          id: 'cable-balun-solt', name: '발룬 ↔ 100 Ω 차동 교정 보드 연결선', role: '발룬의 100 Ω 차동 출력과 SOLT_100R 교정 레인을 잇습니다.'
        });
        reg(PARTS.createCable([[-13.2, 1.1, 11.6], [-11.5, 0.65, 5.5], [-9.0, 0.85, 0.5], [-6.8, 1.7, -1.5]], 1.4, 0x1a1e22), {
          id: 'cable-vna-lpad', name: 'LibreVNA → 150↔50 Ω L-패드 50 Ω 동축 케이블', role: '분석기 50 Ω 출력을 150 Ω 임피던스로 변환하는 L-패드로 보냅니다.'
        });
        reg(PARTS.createCable([[-2.2, 1.7, -1.5], [0.0, 1.8, -1.5], [8.8, 1.6, -1.5], [10.6, 1.7, -0.5]], 1.4, 0x2563eb), {
          id: 'cable-lpad-isn', name: 'L-패드 · OSL 기준면 → ISN_T8 검증선', role: '150 Ω 기준면 신호를 통합 이더넷 측정기 시험 대상 포트로 인가합니다.'
        });
        reg(PARTS.createCable([[17.8, 1.7, 4.6], [17.8, 1.0, 14.2], [5.0, 0.65, 15.8], [-11.0, 0.65, 15.2], [-15.8, 1.0, 12.2], [-15.8, 1.1, 11.6]], 1.4, 0x1a1e22), {
          id: 'cable-isn-vna', name: 'ISN_T8 출력 → LibreVNA 50 Ω 동축 케이블', role: '통합 이더넷 측정기 SMA 출력의 분배 전압(약 9.5 dB)을 분석기로 측정합니다.'
        });

        return {
          group: group,
          highlightMap: highlightMap,
          source: totalGlb > 0 ? 'scene-kicad' : 'procedural',
          glbMeshCount: totalGlb
        };
      });
    }
  });
})();
