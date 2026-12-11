/*
 * glb-loader.js — KiCad 10.0 GLB 오프라인 로더 및 15 mm 지지대·블록 히트존 도우미 (D4-Stage1)
 * 고전 <script> IIFE. fetch / ES 모듈 / CDN 없음. file:// 더블클릭에서 동작합니다.
 *
 * 좌표 약속:
 *  - KiCad 10.0 GLB: 미터 단위, Y-up (PCB 바닥 y ≈ 0, 윗면 y ≈ 0.0015 m).
 *  - 본 뷰어: 1 Three.js 단위 = 10 mm → GLB 를 100배 스케일(1 m → 100 단위).
 *  - 금속 기준판 윗면 y = 0.
 *  - M3 황동 지지대 높이 = 15 mm (1.5 단위) — 바나나 잭 하단 너트 여유 공간 확보.
 */
(function () {
  'use strict';

  var STANDOFF_MM = 15;
  var U = 0.1; // 1 mm = 0.1 Three.js units

  function hasModel(id) {
    return !!(
      window.THREE &&
      window.THREE.GLTFLoader &&
      window.GUIDE3D_GLB_B64 &&
      typeof window.GUIDE3D_GLB_B64[id] === 'string' &&
      window.GUIDE3D_GLB_B64[id].length > 0
    );
  }

  function getMeta(id) {
    var m = window.GUIDE3D_GLB_MANIFEST && window.GUIDE3D_GLB_MANIFEST.models;
    return (m && m[id]) || null;
  }

  function b64ToBuffer(b64) {
    var clean = String(b64).replace(/^data:[^,]*,/, '');
    var bin = atob(clean);
    var len = bin.length;
    var out = new Uint8Array(len);
    for (var i = 0; i < len; i++) out[i] = bin.charCodeAt(i);
    return out.buffer;
  }

  function parseGlbRaw(THREE, id) {
    return new Promise(function (resolve, reject) {
      if (!hasModel(id)) {
        reject(new Error('GLB 데이터를 찾을 수 없습니다: ' + id));
        return;
      }
      var loader = new THREE.GLTFLoader();
      var buf;
      try {
        buf = b64ToBuffer(window.GUIDE3D_GLB_B64[id]);
      } catch (e) {
        reject(e);
        return;
      }
      loader.parse(buf, '', function (gltf) {
        resolve(gltf);
      }, function (err) {
        reject(err || new Error('GLTFLoader.parse 실패: ' + id));
      });
    });
  }

  function detectRole(obj, mat) {
    var s = (String(obj.name || '') + ' ' + String((obj.parent && obj.parent.name) || '')).toLowerCase();
    if (s.indexOf('_silkscreen') >= 0) return 'silk';
    if (s.indexOf('_soldermask') >= 0) return 'mask';
    if (s.indexOf('_pad') >= 0) return 'pad';
    if (s.indexOf('_copper') >= 0) return 'copper';
    if (s.indexOf('_via') >= 0) return 'via';
    if (s.indexOf('_pcb') >= 0) return 'pcb';

    // KiCad 10 GLB multi-primitive 노드는 이름이 '=>[0:1:1:N]'로 들어오므로 재질 RGBA/투명도 시그니처로 정확히 판별
    if (mat && mat.isMeshStandardMaterial && mat.color) {
      var r = mat.color.r, g = mat.color.g, b = mat.color.b;
      var op = mat.opacity;
      var met = mat.metalness;
      // Soldermask: linear RGBA ~ [0.08, 0.20, 0.14, 0.83] (transparent dark green)
      if (mat.transparent && op > 0.72 && op < 0.88 && g > r * 1.4 && g < 0.35) return 'mask';
      // Silkscreen: linear RGBA ~ [1.0, 1.0, 1.0, 0.90] (transparent white)
      if (mat.transparent && op > 0.86 && op < 0.94 && r > 0.9 && g > 0.9 && b > 0.9) return 'silk';
      // PCB core: linear RGBA ~ [0.42, 0.45, 0.29, 0.98] (alpha=0.98 FR-4 olive/beige)
      if (mat.transparent && op >= 0.95 && r > 0.32 && g > 0.35 && b > 0.18 && b < 0.38) return 'pcb';
      // Copper/Vias: linear RGBA ~ [0.70, 0.61, 0.0, 1.0], metalness=1.0
      if (!mat.transparent && met >= 0.9 && r > 0.55 && g > 0.45 && b < 0.12) return 'copper';
      // Exposed Pads (HASL/silver): linear RGBA ~ [0.50, 0.50, 0.50, 1.0], metalness=1.0
      if (!mat.transparent && met >= 0.9 && Math.abs(r - 0.5) < 0.08 && Math.abs(g - 0.5) < 0.08 && Math.abs(b - 0.5) < 0.08) return 'pad';
    }
    return 'part';
  }

  function enhanceGlbScene(THREE, scene) {
    var meshCount = 0;
    scene.traverse(function (obj) {
      if (!obj.isMesh) return;
      meshCount++;
      obj.userData.isGlbMesh = true;

      var origMats = Array.isArray(obj.material) ? obj.material : [obj.material];
      var role = detectRole(obj, origMats[0]);
      obj.userData.glbRole = role;
      if (role !== 'part') {
        obj.userData.isBoardBase = true;
      }

      var tuned = origMats.map(function (orig) {
        if (!orig) return orig;
        var m = orig.clone();
        if (m.isMeshStandardMaterial) {
          if (role === 'pcb') {
            // FR-4 심재: 반드시 불투명(transparent=false)으로 전환해 솔더마스크/실크를 덮는 정렬 오류 방지
            m.color.setHex(0x524f38);
            m.transparent = false;
            m.opacity = 1.0;
            m.depthWrite = true;
            m.metalness = 0.02;
            m.roughness = 0.85;
            m.envMapIntensity = 0.3;
            m.side = THREE.DoubleSide;
          } else if (role === 'copper' || role === 'via') {
            // 동박 배선·비아: 불투명 구리(솔더마스크 아래에서 윤곽이 자연스럽게 보임)
            m.color.setHex(0xc99638);
            m.transparent = false;
            m.opacity = 1.0;
            m.depthWrite = true;
            m.metalness = 0.62;
            m.roughness = 0.32;
            m.envMapIntensity = 1.1;
            m.side = THREE.DoubleSide;
          } else if (role === 'pad') {
            // 노출 패드(ENIG/HASL): 또렷한 금빛 광택
            m.color.setHex(0xdfb958);
            m.transparent = false;
            m.opacity = 1.0;
            m.depthWrite = true;
            m.metalness = 0.72;
            m.roughness = 0.24;
            m.envMapIntensity = 1.35;
            m.side = THREE.DoubleSide;
          } else if (role === 'mask') {
            // 솔더마스크: 깊은 에메랄드 PCB 녹색(낮은 반사광으로 흰 실크·금 패드 대비 극대화)
            m.color.setHex(0x0b3f2b);
            m.transparent = true;
            m.opacity = 0.90;
            m.depthWrite = false;
            m.metalness = 0.03;
            m.roughness = 0.62;
            m.envMapIntensity = 0.28;
            m.side = THREE.DoubleSide;
            m.polygonOffset = true;
            m.polygonOffsetFactor = -1;
            m.polygonOffsetUnits = -1;
          } else if (role === 'silk') {
            // 실크스크린: 솔더마스크 위 renderOrder=3에 선명한 흰색 글자·기호 표시
            m.color.setHex(0xffffff);
            m.transparent = false;
            m.opacity = 1.0;
            m.depthWrite = true;
            m.metalness = 0.0;
            m.roughness = 0.45;
            m.envMapIntensity = 0.3;
            m.side = THREE.DoubleSide;
            m.polygonOffset = true;
            m.polygonOffsetFactor = -3;
            m.polygonOffsetUnits = -3;
          } else {
            // 3D 부품 몸체: 어두운 배경(#172e33)에 묻히지 않도록 금속도/명도 하한 보정
            var hslC = { h: 0, s: 0, l: 0 };
            m.color.getHSL(hslC);
            if (hslC.l < 0.16) m.color.setHSL(hslC.h, hslC.s, 0.18);
            m.metalness = Math.min(m.metalness, 0.68);
            m.roughness = Math.max(0.28, Math.min(m.roughness, 0.85));
            m.envMapIntensity = m.metalness > 0.35 ? 1.25 : 0.85;
          }
        }
        return m;
      });
      if (role === 'mask') obj.renderOrder = 2;
      else if (role === 'silk') obj.renderOrder = 3;
      obj.material = Array.isArray(obj.material) ? tuned : tuned[0];
    });
    return meshCount;
  }

  function measurePcbBox(THREE, wrapper) {
    wrapper.updateMatrixWorld(true);
    var pcbBox = new THREE.Box3();
    var hasPcb = false;
    var tmp = new THREE.Box3();
    wrapper.traverse(function (o) {
      if (!o.isMesh || !o.geometry) return;
      var role = o.userData.glbRole;
      if (role !== 'pcb' && role !== 'mask') return;
      o.geometry.computeBoundingBox();
      tmp.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld);
      if (!hasPcb) { pcbBox.copy(tmp); hasPcb = true; }
      else pcbBox.union(tmp);
    });
    if (hasPcb && !pcbBox.isEmpty()) return pcbBox;
    return new THREE.Box3().setFromObject(wrapper);
  }

  function createBrassStandoffs(THREE, PARTS, wMm, dMm, insetMm, standoffMm, idPrefix) {
    var h = (standoffMm || STANDOFF_MM) * U;
    var ins = (typeof insetMm === 'number' && isFinite(insetMm)) ? insetMm : 4.5;
    var hx = Math.max(0.4, (wMm / 2 - ins) * U);
    var hz = Math.max(0.4, (dMm / 2 - ins) * U);
    var g = new THREE.Group();
    g.name = (idPrefix || 'board') + '-standoffs';

    var brassMat = new THREE.MeshStandardMaterial({ color: 0xc89f48, metalness: 0.78, roughness: 0.30 });
    var steelMat = new THREE.MeshStandardMaterial({ color: 0xb5bec4, metalness: 0.80, roughness: 0.34 });
    var hexGeo = new THREE.CylinderGeometry(0.29, 0.29, h, 6);
    var washerGeo = new THREE.CylinderGeometry(0.36, 0.36, 0.05, 20);
    var nutGeo = new THREE.CylinderGeometry(0.28, 0.28, 0.16, 6);

    [[-hx, -hz], [hx, -hz], [-hx, hz], [hx, hz]].forEach(function (pt) {
      var st = new THREE.Mesh(hexGeo, brassMat);
      st.position.set(pt[0], h / 2, pt[1]);
      st.rotation.y = Math.PI / 6;
      st.userData.isBoardBase = true;
      g.add(st);

      var wBot = new THREE.Mesh(washerGeo, steelMat);
      wBot.position.set(pt[0], 0.025, pt[1]);
      wBot.userData.isBoardBase = true;
      g.add(wBot);

      var nut = new THREE.Mesh(nutGeo, steelMat);
      nut.position.set(pt[0], h + 0.18 + 0.08, pt[1]);
      nut.userData.isBoardBase = true;
      g.add(nut);
    });

    PARTS.tagPart(g, {
      id: (idPrefix || 'board') + '-standoffs',
      name: 'M3 황동 스페이서 4곳 (높이 ' + (standoffMm || STANDOFF_MM) + ' mm)',
      role: '보드를 금속 기준판 위로 ' + (standoffMm || STANDOFF_MM) + ' mm 띄워 고정하고, 모서리 4곳 접지 홀을 기준판과 묶습니다.',
      caution: '기준판 M3 스페이서 ≥ 15 mm (바나나 잭 하단 너트 확보) 규칙을 적용합니다.'
    });
    return g;
  }

  function createInteractiveZone(THREE, wMm, dMm, hMm, colorHex) {
    var W = Math.max(0.4, wMm * U);
    var D = Math.max(0.4, dMm * U);
    var H = Math.max(0.08, (hMm || 3.0) * U);
    var col = colorHex == null ? 0x197d71 : colorHex;
    var g = new THREE.Group();
    g.name = 'glb-hit-zone';

    // 클릭·호버용 반투명 입체 박스 (평소엔 거의 투명해 실제 KiCad 실크·부품을 가리지 않음)
    var fillMat = new THREE.MeshStandardMaterial({
      color: col,
      emissive: 0x000000,
      emissiveIntensity: 0,
      transparent: true,
      opacity: 0.07,
      roughness: 0.6,
      metalness: 0,
      depthWrite: false
    });
    var fill = new THREE.Mesh(new THREE.BoxGeometry(W, H, D), fillMat);
    fill.position.y = H / 2;
    fill.userData.isBlockZone = true;
    fill.renderOrder = 5;
    g.add(fill);

    // 얇은 외곽 테두리 띠 (기능 블록 위치를 은은하게 안내)
    var edgeMat = new THREE.MeshStandardMaterial({
      color: col,
      emissive: col,
      emissiveIntensity: 0.18,
      transparent: true,
      opacity: 0.42,
      roughness: 0.5,
      metalness: 0,
      depthWrite: false
    });
    var bw = Math.min(0.08, Math.min(W, D) * 0.06);
    var bh = 0.02;
    var e1 = new THREE.Mesh(new THREE.BoxGeometry(W, bh, bw), edgeMat); e1.position.set(0, 0.015, D / 2 - bw / 2); e1.userData.isBlockZone = true; e1.renderOrder = 5;
    var e2 = new THREE.Mesh(new THREE.BoxGeometry(W, bh, bw), edgeMat); e2.position.set(0, 0.015, -D / 2 + bw / 2); e2.userData.isBlockZone = true; e2.renderOrder = 5;
    var e3 = new THREE.Mesh(new THREE.BoxGeometry(bw, bh, D), edgeMat); e3.position.set(W / 2 - bw / 2, 0.015, 0); e3.userData.isBlockZone = true; e3.renderOrder = 5;
    var e4 = new THREE.Mesh(new THREE.BoxGeometry(bw, bh, D), edgeMat); e4.position.set(-W / 2 + bw / 2, 0.015, 0); e4.userData.isBlockZone = true; e4.renderOrder = 5;
    g.add(e1, e2, e3, e4);
    return g;
  }

  function applyPartMap(PARTS, scene, partMap, highlightMap) {
    if (!partMap) return;
    var keys = Object.keys(partMap);
    if (!keys.length) return;
    scene.traverse(function (n) {
      if (!n.name) return;
      for (var i = 0; i < keys.length; i++) {
        var k = keys[i];
        if (n.name === k || n.name.indexOf(k + '_') === 0 || n.name.indexOf(k + ' ') === 0) {
          var info = partMap[k];
          PARTS.tagPart(n, info);
          if (highlightMap && info.id) highlightMap[info.id] = n;
          break;
        }
      }
    });
  }

  function seatSingleGlb(THREE, PARTS, gltf, cfg, highlightMap) {
    var boardGroup = new THREE.Group();
    boardGroup.name = 'kicad-board-' + cfg.glbId;

    var glbMeshCount = enhanceGlbScene(THREE, gltf.scene);

    var scaled = new THREE.Group();
    scaled.add(gltf.scene);
    scaled.scale.setScalar(cfg.unitScale || 100);
    if (cfg.rotateY) scaled.rotation.y = cfg.rotateY;
    boardGroup.add(scaled);

    var pcbBox = measurePcbBox(THREE, scaled);
    var c = pcbBox.getCenter(new THREE.Vector3());
    var sz = pcbBox.getSize(new THREE.Vector3());
    var standoffMm = cfg.standoffMm || STANDOFF_MM;
    var boardBottomY = standoffMm * U;
    var boardTopY = boardBottomY + Math.max(0.14, sz.y);

    scaled.position.set(-c.x, boardBottomY - pcbBox.min.y, -c.z);
    scaled.updateMatrixWorld(true);

    // 보드 전체에 기본(약한) 이름표 부여 후 부품/블록 태그 적용
    var wMm = cfg.widthMm || Math.round(sz.x * 10);
    var dMm = cfg.heightMm || Math.round(sz.z * 10);
    if (cfg.boardInfo) {
      PARTS.tagPart(scaled, cfg.boardInfo);
      if (highlightMap && cfg.boardInfo.id) highlightMap[cfg.boardInfo.id] = scaled;
    }

    // GLB 내 실제 RefDes 노드에 세부 부품 정보 연결
    applyPartMap(PARTS, gltf.scene, cfg.partMap, highlightMap);

    // 15 mm 황동 M3 지지대 4개 배치
    var standoffs = createBrassStandoffs(THREE, PARTS, wMm, dMm, cfg.holeInsetMm, standoffMm, cfg.glbId);
    boardGroup.add(standoffs);
    if (highlightMap) highlightMap[cfg.glbId + '-standoffs'] = standoffs;

    // 기능 블록 인터랙티브 히트존 추가 (마우스 호버 + 클릭 확대·회로도 열기)
    (cfg.hitZones || []).forEach(function (z) {
      var zone = createInteractiveZone(THREE, z.wMm, z.dMm, z.hMm || 4.0, z.color);
      zone.position.set((z.xMm || 0) * U, boardTopY + 0.01, (z.zMm || 0) * U);
      PARTS.tagPart(zone, {
        id: z.id,
        name: z.name,
        role: z.role,
        caution: z.caution || '',
        blockId: z.blockId || z.id
      });
      boardGroup.add(zone);
      if (highlightMap) highlightMap[z.id] = zone;
    });

    boardGroup.userData.wMm = wMm;
    boardGroup.userData.dMm = dMm;
    boardGroup.userData.boardBottomY = boardBottomY;
    boardGroup.userData.boardTopY = boardTopY;
    boardGroup.userData.glbMeshCount = glbMeshCount;
    return boardGroup;
  }

  function buildSingleBoard(THREE, PARTS, cfg) {
    return parseGlbRaw(THREE, cfg.glbId).then(function (gltf) {
      var root = new THREE.Group();
      root.name = 'kicad-product-' + cfg.glbId;
      var highlightMap = {};

      var boardGroup = seatSingleGlb(THREE, PARTS, gltf, cfg, highlightMap);
      var plateW = Math.max(150, (cfg.plateWMm || (boardGroup.userData.wMm + 85)));
      var plateD = Math.max(120, (cfg.plateDMm || (boardGroup.userData.dMm + 75)));
      var plate = PARTS.createReferencePlate(plateW, plateD);
      PARTS.tagPart(plate, {
        id: cfg.glbId + '-reference-plate',
        name: '금속 기준 접지판 (M3 스페이서 15 mm)',
        role: '금속 기준판 윗면이 높이 0이며, 보드를 15 mm 황동 지지대로 띄워 접지합니다.',
        caution: '기준판 M3 스페이서 ≥ 15 mm (바나나 잭 하단 너트 확보)를 지켜 쇼트를 막습니다.'
      });
      root.add(plate);
      highlightMap['reference-plate'] = plate;
      root.add(boardGroup);

      return {
        group: root,
        highlightMap: highlightMap,
        source: 'kicad-gltf',
        glbMeshCount: boardGroup.userData.glbMeshCount,
        note: ''
      };
    });
  }

  function buildMultiBoard(THREE, PARTS, cfg) {
    var boardsCfg = cfg.boards || [];
    return Promise.all(boardsCfg.map(function (b) {
      return parseGlbRaw(THREE, b.glbId).then(function (gltf) { return { cfg: b, gltf: gltf }; });
    })).then(function (loaded) {
      var root = new THREE.Group();
      root.name = 'kicad-multi-' + (cfg.id || 'multi');
      var highlightMap = {};
      var totalGlbMeshes = 0;

      var plate = PARTS.createReferencePlate(cfg.plateWMm || 260, cfg.plateDMm || 190);
      PARTS.tagPart(plate, {
        id: (cfg.id || 'multi') + '-reference-plate',
        name: '금속 기준 접지판 (M3 스페이서 15 mm)',
        role: '여러 교정·변환 보드를 한 금속 기준판 위에 15 mm 황동 지지대로 띄워 배치했습니다.',
        caution: '기준판 M3 스페이서 ≥ 15 mm (바나나 잭 하단 너트 확보)를 지켜 하단 너트 간섭을 막습니다.'
      });
      root.add(plate);
      highlightMap['reference-plate'] = plate;

      loaded.forEach(function (item) {
        var b = item.cfg;
        var bg = seatSingleGlb(THREE, PARTS, item.gltf, b, highlightMap);
        bg.position.set((b.offsetXMm || 0) * U, 0, (b.offsetZMm || 0) * U);
        root.add(bg);
        totalGlbMeshes += bg.userData.glbMeshCount || 0;
      });

      // 선택적: 판넬 1 설계 전 빈 보드(형태 예시) 함께 배치
      (cfg.plannedBoards || []).forEach(function (pb) {
        var bd = PARTS.createBoard({
          wMm: pb.wMm,
          dMm: pb.dMm,
          standoffHeightMm: STANDOFF_MM,
          maskColor: 0x3b4d54,
          silkTitle: pb.silkTitle || pb.name,
          silkWarn: '판넬 1 · 설계 전'
        });
        bd.position.set((pb.offsetXMm || 0) * U, 0, (pb.offsetZMm || 0) * U);
        PARTS.tagPart(bd, {
          id: pb.id,
          name: pb.name,
          role: pb.role,
          caution: pb.caution || '판넬 1(12월 말 발송) 보드로 아직 설계 전 형태 예시입니다.',
          blockId: pb.blockId || ''
        });
        root.add(bd);
        highlightMap[pb.id] = bd;
      });

      return {
        group: root,
        highlightMap: highlightMap,
        source: 'kicad-gltf',
        glbMeshCount: totalGlbMeshes,
        note: cfg.note || ''
      };
    });
  }

  window.GUIDE3D_GLB = {
    STANDOFF_MM: STANDOFF_MM,
    hasModel: hasModel,
    getMeta: getMeta,
    b64ToBuffer: b64ToBuffer,
    parseGlbRaw: parseGlbRaw,
    enhanceGlbScene: enhanceGlbScene,
    createBrassStandoffs: createBrassStandoffs,
    buildSingleBoard: buildSingleBoard,
    buildMultiBoard: buildMultiBoard
  };
})();
