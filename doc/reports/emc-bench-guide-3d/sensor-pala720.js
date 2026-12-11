/*
 * sensor-pala720.js — 시험 대상 센서 3D 모형 (단순화 외형 + 공개용 일반 모형 전환)
 * 고전 <script> IIFE. import/export, fetch, CDN 없음. parts-lib.js 직후에 불러옵니다.
 *
 * 공유 계약:
 *  - 1 Three.js 단위 = 10 mm. 센서 바닥은 기준판 윗면 y = 0 에 정확히 닿습니다.
 *  - window.GUIDE3D_SENSOR.createDetailedSensor(THREE, PARTS)
 *  - window.GUIDE3D_SENSOR.createGenericSensor(THREE, PARTS)
 *  - 두 모형 모두 동일한 하단 커넥터 로컬 좌표를 userData 에 제공합니다:
 *      group.userData.bottomConnectorLocal = [0, 1.55, 0]
 *      group.userData.powerConnectorLocal  = [-0.85, 1.55, 0]
 *      group.userData.ethConnectorLocal    = [0.85, 1.55, 0]
 *    → 상세/공개용 모형을 전환해도 전원·이더넷 케이블이 끊기거나 어긋나지 않습니다.
 */
(function () {
  'use strict';

  var PI = Math.PI;
  var FONT = '"Malgun Gothic","Apple SD Gothic Neo","Segoe UI",sans-serif';

  // 상세 모형과 공개용 일반 모형이 공유하는 하단 커넥터 기준 좌표 (단위: 10 mm)
  var CONNECTOR_TIP_Y = 1.55;
  var HOUSING_BOTTOM_Y = 2.05;
  var POWER_X = -0.85;
  var ETH_X = 0.85;

  function applyConnectorMeta(group, mode) {
    group.userData.sensorMode = mode;
    group.userData.bottomConnectorLocal = [0, CONNECTOR_TIP_Y, 0];
    group.userData.powerConnectorLocal = [POWER_X, CONNECTOR_TIP_Y, 0];
    group.userData.ethConnectorLocal = [ETH_X, CONNECTOR_TIP_Y, 0];
  }

  function safeTag(PARTS, obj, info) {
    if (PARTS && typeof PARTS.tagPart === 'function') {
      PARTS.tagPart(obj, info);
    } else if (obj && info) {
      obj.userData.partInfo = info;
    }
    return obj;
  }

  function addMesh(parent, THREE, geo, mat, x, y, z) {
    var m = new THREE.Mesh(geo, mat);
    m.position.set(x || 0, y || 0, z || 0);
    parent.add(m);
    return m;
  }

  function roundedRectShape(THREE, w, h, r) {
    var radius = Math.max(0.01, Math.min(r || 0.1, w / 2 - 0.01, h / 2 - 0.01));
    var s = new THREE.Shape();
    var x = -w / 2;
    var y = -h / 2;
    s.moveTo(x + radius, y);
    s.lineTo(x + w - radius, y);
    s.absarc(x + w - radius, y + radius, radius, -PI / 2, 0, false);
    s.lineTo(x + w, y + h - radius);
    s.absarc(x + w - radius, y + h - radius, radius, 0, PI / 2, false);
    s.lineTo(x + radius, y + h);
    s.absarc(x + radius, y + h - radius, radius, PI / 2, PI, false);
    s.lineTo(x, y + radius);
    s.absarc(x + radius, y + radius, radius, PI, PI * 1.5, false);
    return s;
  }

  function makeRoundedBoxGeo(THREE, w, h, d, r, bevel) {
    var b = Math.max(0, Math.min(bevel || 0, w / 4, h / 4, d / 4));
    var shape = roundedRectShape(THREE, w - 2 * b, d - 2 * b, Math.max((r || 0) - b, 0.01));
    var geo = new THREE.ExtrudeGeometry(shape, {
      depth: Math.max(h - 2 * b, 0.01),
      bevelEnabled: b > 0,
      bevelThickness: b,
      bevelSize: b,
      bevelSegments: 2,
      curveSegments: 8
    });
    geo.rotateX(-PI / 2);
    geo.translate(0, b, 0);
    return geo;
  }

  function makeMaterials(THREE) {
    var opticalMat;
    if (THREE.MeshPhysicalMaterial) {
      opticalMat = new THREE.MeshPhysicalMaterial({
        color: 0x090d14,
        metalness: 0.22,
        roughness: 0.08,
        clearcoat: 1.0,
        clearcoatRoughness: 0.06
      });
    } else {
      opticalMat = new THREE.MeshStandardMaterial({
        color: 0x090d14,
        metalness: 0.35,
        roughness: 0.1
      });
    }

    return {
      darkAnodized: new THREE.MeshStandardMaterial({ color: 0x24282e, metalness: 0.42, roughness: 0.52 }),
      darkBody: new THREE.MeshStandardMaterial({ color: 0x1e2228, metalness: 0.28, roughness: 0.58 }),
      controlShell: new THREE.MeshStandardMaterial({ color: 0x2c3239, metalness: 0.52, roughness: 0.44 }),
      accentCollar: new THREE.MeshStandardMaterial({ color: 0x283654, metalness: 0.56, roughness: 0.38 }),
      silverMachined: new THREE.MeshStandardMaterial({ color: 0xb7bec5, metalness: 0.74, roughness: 0.32 }),
      finSilver: new THREE.MeshStandardMaterial({ color: 0x959ea7, metalness: 0.8, roughness: 0.28 }),
      heatsinkCore: new THREE.MeshStandardMaterial({ color: 0x353b43, metalness: 0.68, roughness: 0.38 }),
      brassActuator: new THREE.MeshStandardMaterial({ color: 0xc8ac55, metalness: 0.78, roughness: 0.3 }),
      steel: new THREE.MeshStandardMaterial({ color: 0xc5ccd2, metalness: 0.88, roughness: 0.26 }),
      rubber: new THREE.MeshStandardMaterial({ color: 0x16191d, metalness: 0.04, roughness: 0.88 }),
      blackRecess: new THREE.MeshStandardMaterial({ color: 0x080a0d, metalness: 0.0, roughness: 0.94 }),
      opticalGlass: opticalMat,
      powerRing: new THREE.MeshStandardMaterial({ color: 0xc44832, metalness: 0.2, roughness: 0.45 }),
      ethRing: new THREE.MeshStandardMaterial({ color: 0x2675a8, metalness: 0.2, roughness: 0.45 }),
      genericShell: new THREE.MeshStandardMaterial({ color: 0x45525a, metalness: 0.35, roughness: 0.52 }),
      genericTrim: new THREE.MeshStandardMaterial({ color: 0x263138, metalness: 0.45, roughness: 0.45 }),
      genericAccent: new THREE.MeshStandardMaterial({ color: 0x197d71, metalness: 0.25, roughness: 0.42 }),
      ledGreen: new THREE.MeshStandardMaterial({ color: 0x5fe08a, emissive: 0x25a852, emissiveIntensity: 0.9, roughness: 0.25 }),
      ledBlue: new THREE.MeshStandardMaterial({ color: 0x6fd0ff, emissive: 0x1f82bd, emissiveIntensity: 0.8, roughness: 0.25 })
    };
  }

  /* ------------------------------------------------------------------ */
  /* 공용 하단 커넥터 글랜드 (전원 + 이더넷, 아래 방향 -Y 결합)               */
  /* ------------------------------------------------------------------ */
  function buildBottomConnectors(THREE, PARTS, mat) {
    var group = new THREE.Group();
    group.name = 'sensor-bottom-connectors';

    // 하우징 바닥 커넥터 보강판 (y = 2.00 ~ 2.06)
    var plateGeo = makeRoundedBoxGeo(THREE, 2.75, 0.06, 1.15, 0.42, 0.015);
    addMesh(group, THREE, plateGeo, mat.darkAnodized, 0, HOUSING_BOTTOM_Y - 0.055, 0);

    var ports = [
      { name: 'power-gland', x: POWER_X, ringMat: mat.powerRing },
      { name: 'eth-gland', x: ETH_X, ringMat: mat.ethRing }
    ];

    var flangeGeo = new THREE.CylinderGeometry(0.42, 0.42, 0.09, 24);
    var hexNutGeo = new THREE.CylinderGeometry(0.36, 0.36, 0.14, 6);
    var ringGeo = new THREE.CylinderGeometry(0.315, 0.315, 0.06, 24);
    var barrelGeo = new THREE.CylinderGeometry(0.28, 0.24, 0.16, 24);
    var bootGeo = new THREE.CylinderGeometry(0.23, 0.19, 0.12, 20);
    var faceGeo = new THREE.CircleGeometry(0.16, 20);
    faceGeo.rotateX(PI / 2);

    ports.forEach(function (p) {
      var sub = new THREE.Group();
      sub.name = p.name;
      // 위쪽(y = 2.05)에서 아래쪽 끝면(y = 1.55)까지 수직 하향
      addMesh(sub, THREE, flangeGeo, mat.steel, p.x, 1.99, 0);
      addMesh(sub, THREE, hexNutGeo, mat.silverMachined, p.x, 1.88, 0);
      addMesh(sub, THREE, ringGeo, p.ringMat, p.x, 1.79, 0);
      addMesh(sub, THREE, barrelGeo, mat.rubber, p.x, 1.69, 0);
      addMesh(sub, THREE, bootGeo, mat.darkAnodized, p.x, 1.61, 0);
      addMesh(sub, THREE, faceGeo, mat.blackRecess, p.x, CONNECTOR_TIP_Y, 0);
      group.add(sub);
    });

    safeTag(PARTS, group, {
      id: 'eut-sensor',
      name: '센서 하단 전원·이더넷 커넥터',
      role: '직류 전원선(왼쪽)과 이더넷 통신선(오른쪽)이 제어부 원통 바닥면으로 수직 연결되는 하단 커넥터입니다.',
      caution: '전원과 통신 커넥터를 반대로 끼우지 않도록 확인하고, 케이블이 받침 다리에 끼이지 않게 바닥 아래로 정리합니다.'
    });
    return group;
  }

  /* ------------------------------------------------------------------ */
  /* 상세 모형: 단순화 실루엣 + Ouster OS1-32 공개 외형                      */
  /* ------------------------------------------------------------------ */
  function createDetailedSensor(THREE, PARTS) {
    THREE = THREE || window.THREE;
    PARTS = PARTS || window.GUIDE3D_PARTS;

    var root = new THREE.Group();
    root.name = 'eut-sensor-detailed';
    var mat = makeMaterials(THREE);

    // 루트 기본 이름표 (단계 칩 및 전체 강조 시 표시)
    safeTag(PARTS, root, {
      id: 'eut-sensor',
      name: '시험 대상 센서 (크레인용 회전 라이다 센서)',
      role: '전원선과 이더넷선을 바닥 커넥터로 연결해 전자파 노이즈를 측정하는 시험 대상 센서입니다.',
      caution: '시험 중 상부 회전부와 라이다 광학 창에 손이나 케이블이 닿지 않게 거리를 유지합니다.'
    });

    /* 1. 받침 다리 (양옆 슬롯형 지지 브래킷, y = 0.00 ~ 4.35) */
    var legsGroup = new THREE.Group();
    legsGroup.name = 'sensor-support-legs';

    var padGeo = new THREE.BoxGeometry(1.38, 0.08, 2.34);
    var footGeo = new THREE.BoxGeometry(1.48, 0.28, 2.40);
    var railGeo = new THREE.BoxGeometry(0.38, 3.82, 0.44);
    var rungGeo = new THREE.BoxGeometry(0.38, 0.42, 1.56);
    var shoulderGeo = new THREE.BoxGeometry(0.96, 0.36, 2.34);
    var gussetGeo = new THREE.BoxGeometry(0.50, 0.46, 0.36);
    var boltHeadGeo = new THREE.CylinderGeometry(0.11, 0.11, 0.10, 12);
    var sideBoltGeo = new THREE.CylinderGeometry(0.10, 0.10, 0.12, 12);
    sideBoltGeo.rotateZ(PI / 2);

    [-1, 1].forEach(function (side) {
      var leg = new THREE.Group();
      leg.name = side < 0 ? 'leg-left' : 'leg-right';

      // 고무 패드 (정확히 y = 0 에 밀착) + 외측 고정 발판
      addMesh(leg, THREE, padGeo, mat.rubber, side * 4.55, 0.04, 0);
      addMesh(leg, THREE, footGeo, mat.darkAnodized, side * 4.50, 0.22, 0);

      // 발판 체결 볼트 2개
      [-0.72, 0.72].forEach(function (bz) {
        addMesh(leg, THREE, boltHeadGeo, mat.steel, side * 4.74, 0.40, bz);
      });

      // 수직 슬롯형 프레임 (앞·뒤 기둥 + 가로 보 3개 → 직사각 개구부 2개)
      addMesh(leg, THREE, railGeo, mat.darkAnodized, side * 3.92, 2.27, -0.96);
      addMesh(leg, THREE, railGeo, mat.darkAnodized, side * 3.92, 2.27, 0.96);
      addMesh(leg, THREE, rungGeo, mat.darkAnodized, side * 3.92, 0.57, 0);
      addMesh(leg, THREE, rungGeo, mat.darkAnodized, side * 3.92, 2.15, 0);
      addMesh(leg, THREE, rungGeo, mat.darkAnodized, side * 3.92, 3.92, 0);

      // 발판-기둥 보강 리브
      [-0.96, 0.96].forEach(function (gz) {
        addMesh(leg, THREE, gussetGeo, mat.darkAnodized, side * 4.22, 0.56, gz);
      });

      // 상단 내측 결합 어깨 (원뿔 하부 칼라에 체결)
      addMesh(leg, THREE, shoulderGeo, mat.darkAnodized, side * 3.56, 4.14, 0);
      [-0.72, 0.72].forEach(function (sz) {
        addMesh(leg, THREE, sideBoltGeo, mat.steel, side * 4.08, 4.14, sz);
      });

      legsGroup.add(leg);
    });

    safeTag(PARTS, legsGroup, {
      id: 'eut-sensor',
      name: '센서 받침 다리',
      role: '센서 본체를 기준 접지판 위에 안정적으로 세우고, 아래 제어부와 하단 커넥터가 바닥에서 떠 있도록 케이블 공간을 확보합니다.',
      caution: '양쪽 발판이 기준판 위에 수평으로 놓였는지 확인하고, 다리 사이로 케이블을 여유 있게 빼냅니다.'
    });
    root.add(legsGroup);

    /* 2. 아래 제어부 원통 (y = 2.05 ~ 3.92, 다리 사이 공중 현수) */
    var controlGroup = new THREE.Group();
    controlGroup.name = 'sensor-control-housing';

    // 하부 원통 본체 + 바닥 모따기 캡
    addMesh(controlGroup, THREE, new THREE.CylinderGeometry(2.74, 2.70, 1.66, 44), mat.controlShell, 0, 2.98, 0);
    addMesh(controlGroup, THREE, new THREE.CylinderGeometry(2.70, 2.48, 0.14, 44), mat.darkAnodized, 0, 2.12, 0);
    addMesh(controlGroup, THREE, new THREE.CylinderGeometry(2.94, 2.88, 0.24, 44), mat.darkAnodized, 0, 3.78, 0);

    // 바닥 둘레 고정 나사 6개 + 상부 결합 러그 6개
    var lugGeo = new THREE.BoxGeometry(0.62, 0.24, 0.54);
    var screwGeo = new THREE.CylinderGeometry(0.08, 0.08, 0.08, 10);
    for (var k = 0; k < 6; k++) {
      var ang = (k * PI) / 3 + PI / 6;
      var lx = Math.cos(ang) * 2.96;
      var lz = Math.sin(ang) * 2.96;
      var lug = addMesh(controlGroup, THREE, lugGeo, mat.darkAnodized, lx, 3.78, lz);
      lug.rotation.y = -ang;
      addMesh(controlGroup, THREE, screwGeo, mat.steel, Math.cos(ang) * 3.04, 3.63, Math.sin(ang) * 3.04);
      addMesh(controlGroup, THREE, screwGeo, mat.steel, Math.cos(ang) * 2.22, 2.04, Math.sin(ang) * 2.22);
    }

    safeTag(PARTS, controlGroup, {
      id: 'eut-sensor',
      name: '센서 하부 제어부 하우징',
      role: '전원 입력과 이더넷 통신 인터페이스를 처리하는 하부 원통형 제어부입니다.',
      caution: '전원이 인가된 상태에서 하부 하우징 커버를 열지 않습니다.'
    });
    root.add(controlGroup);

    /* 3. 하단 전원·이더넷 커넥터 (y = 1.55 ~ 2.05) */
    root.add(buildBottomConnectors(THREE, PARTS, mat));

    /* 4. 원뿔형 몸통 (y = 3.86 ~ 7.98) */
    var bodyGroup = new THREE.Group();
    bodyGroup.name = 'sensor-conical-body';

    // 하부 강조 칼라 링 (남색 계열 아노다이징 띠)
    addMesh(bodyGroup, THREE, new THREE.CylinderGeometry(3.30, 3.38, 0.52, 48), mat.accentCollar, 0, 4.14, 0);

    // 원뿔형 몸통 선반 회전체 (부드러운 어깨 곡선)
    var coneProfile = [
      [3.32, 4.38],
      [3.32, 4.92],
      [3.24, 5.26],
      [2.64, 6.48],
      [2.12, 7.22],
      [1.86, 7.50],
      [1.76, 7.72],
      [1.62, 7.88],
      [1.46, 7.94],
      [0.01, 7.94]
    ].map(function (pt) { return new THREE.Vector2(pt[0], pt[1]); });
    var coneGeo = new THREE.LatheGeometry(coneProfile, 48);
    addMesh(bodyGroup, THREE, coneGeo, mat.darkBody, 0, 0, 0);

    // 원뿔 하부 둘레 보강 리브 8개 (입체 실루엣 강조)
    var ribGeo = new THREE.BoxGeometry(0.34, 1.45, 0.46);
    for (var r = 0; r < 8; r++) {
      var ra = (r * PI) / 4 + PI / 8;
      var rib = new THREE.Mesh(ribGeo, mat.darkAnodized);
      var rad = 3.14;
      rib.position.set(Math.cos(ra) * rad, 5.08, Math.sin(ra) * rad);
      rib.rotation.y = -ra;
      rib.rotation.z = 0.22;
      bodyGroup.add(rib);
    }

    // 상단 밀봉 칼라 링
    addMesh(bodyGroup, THREE, new THREE.CylinderGeometry(1.48, 1.52, 0.14, 40), mat.silverMachined, 0, 7.98, 0);

    safeTag(PARTS, bodyGroup, {
      id: 'eut-sensor',
      name: '센서 원뿔형 몸통',
      role: '내부 회전 구동축과 배선을 보호하며 상부 회전 팔과 하부 제어부를 연결하는 원뿔형 본체입니다.',
      caution: '몸통 상단 회전 경계면에 이물질이나 케이블이 끼이지 않도록 주의합니다.'
    });
    root.add(bodyGroup);

    /* 5. 하모닉 드라이브 및 회전 구동 허브 (y = 8.04 ~ 9.18) */
    var actuatorGroup = new THREE.Group();
    actuatorGroup.name = 'sensor-harmonic-drive';

    // 사각 어댑터 베이스 + 모서리 볼트 4개
    addMesh(actuatorGroup, THREE, makeRoundedBoxGeo(THREE, 2.54, 0.24, 2.54, 0.28, 0.04), mat.darkAnodized, 0, 8.04, 0);
    [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(function (c) {
      addMesh(actuatorGroup, THREE, boltHeadGeo, mat.steel, c[0] * 0.96, 8.31, c[1] * 0.96);
    });

    // 하모닉 드라이브 원통 드럼 (황금빛/황동 톤 금속 하우징 + 상·하 플랜지)
    addMesh(actuatorGroup, THREE, new THREE.CylinderGeometry(1.18, 1.24, 0.18, 36), mat.brassActuator, 0, 8.37, 0);
    addMesh(actuatorGroup, THREE, new THREE.CylinderGeometry(1.02, 1.06, 0.56, 36), mat.brassActuator, 0, 8.70, 0);
    addMesh(actuatorGroup, THREE, new THREE.CylinderGeometry(0.92, 0.92, 0.14, 36), mat.steel, 0, 9.02, 0);

    // 출력 플랜지 볼트 8개
    var tinyBoltGeo = new THREE.CylinderGeometry(0.055, 0.055, 0.08, 8);
    for (var b = 0; b < 8; b++) {
      var ba = (b * PI) / 4;
      addMesh(actuatorGroup, THREE, tinyBoltGeo, mat.darkAnodized, Math.cos(ba) * 0.72, 9.10, Math.sin(ba) * 0.72);
    }

    safeTag(PARTS, actuatorGroup, {
      id: 'eut-sensor',
      name: '하모닉 드라이브 회전 구동부',
      role: '상부 회전 팔과 라이다를 정밀한 각도로 회전시키는 감속 구동부입니다.',
      caution: '전원이 켜진 상태에서 회전 구동부를 손으로 억지로 돌리지 않습니다.'
    });
    root.add(actuatorGroup);

    /* 상부 회전 조립체 컨테이너 (살짝 비스듬히 배치해 측면·정면 모두 잘 보이도록 구성) */
    var upperPivot = new THREE.Group();
    upperPivot.name = 'sensor-upper-pivot';
    upperPivot.rotation.y = 0.22;
    root.add(upperPivot);

    /* 6. 회전 팔 / 상부 회전 지지대 (y = 9.08 ~ 14.20) */
    var armGroup = new THREE.Group();
    armGroup.name = 'sensor-rotating-arm';

    // 하단 가로 크로스바 (하모닉 드라이브 출력 플랜지 위)
    addMesh(armGroup, THREE, makeRoundedBoxGeo(THREE, 4.18, 0.34, 1.94, 0.24, 0.04), mat.silverMachined, 0, 9.08, 0);

    // 양옆 U자형 회전 지지 팔 (ExtrudeGeometry로 부드러운 상단 원호 성형)
    var armShape = new THREE.Shape();
    armShape.moveTo(-0.96, 0.0);
    armShape.lineTo(0.96, 0.0);
    armShape.lineTo(1.48, 2.86);
    armShape.absarc(0, 2.86, 1.48, 0, PI, false);
    armShape.lineTo(-0.96, 0.0);

    var armGeo = new THREE.ExtrudeGeometry(armShape, {
      depth: 0.34,
      bevelEnabled: true,
      bevelThickness: 0.05,
      bevelSize: 0.05,
      bevelSegments: 2,
      curveSegments: 24
    });
    armGeo.rotateY(PI / 2);
    armGeo.translate(-0.17, 9.30, 0);

    var hubBossGeo = new THREE.CylinderGeometry(0.72, 0.76, 0.30, 28);
    hubBossGeo.rotateZ(PI / 2);
    var armPinGeo = new THREE.CylinderGeometry(0.16, 0.16, 0.12, 16);
    armPinGeo.rotateZ(PI / 2);

    [-1, 1].forEach(function (side) {
      addMesh(armGroup, THREE, armGeo, mat.silverMachined, side * 1.92, 0, 0);
      addMesh(armGroup, THREE, hubBossGeo, mat.darkAnodized, side * 1.66, 12.16, 0);
      addMesh(armGroup, THREE, armPinGeo, mat.steel, side * 2.16, 12.16, 0);
      // 팔 하단 체결 볼트
      [-0.55, 0.55].forEach(function (pz) {
        addMesh(armGroup, THREE, sideBoltGeo, mat.darkAnodized, side * 2.15, 9.52, pz);
      });
    });

    // 중앙 내부 회전 배선 루프 (라이다 하단 ↔ 구동 허브 중앙 연결)
    var loopPts = [
      new THREE.Vector3(0.28, 9.40, -0.20),
      new THREE.Vector3(0.46, 10.05, -0.78),
      new THREE.Vector3(0.18, 10.65, -0.92),
      new THREE.Vector3(-0.34, 10.48, -0.58),
      new THREE.Vector3(-0.42, 10.82, -0.15)
    ];
    var loopCurve = new THREE.CatmullRomCurve3(loopPts);
    addMesh(armGroup, THREE, new THREE.TubeGeometry(loopCurve, 32, 0.13, 10, false), mat.rubber, 0, 0, 0);

    safeTag(PARTS, armGroup, {
      id: 'eut-sensor',
      name: '상부 회전 팔 (라이다 지지대)',
      role: '하모닉 드라이브의 회전력을 상부 라이다로 전달하고 라이다 양끝을 단단히 지지하는 회전 팔입니다.',
      caution: '측정 중 회전 반경 안에 프로브나 공구가 들어오지 않도록 주변을 비워 둡니다.'
    });
    upperPivot.add(armGroup);

    /* 7. 위쪽 라이다 — Ouster OS1-32 공개 외형 (가로축 원통, y 중심 = 12.16) */
    var lidarGroup = new THREE.Group();
    lidarGroup.name = 'sensor-lidar-os1';
    lidarGroup.position.set(0, 12.16, 0);

    // 중앙 광학 센서 창 (유광 짙은 흑색 유리 띠)
    var opticalGeo = new THREE.CylinderGeometry(1.66, 1.66, 1.46, 48);
    opticalGeo.rotateZ(PI / 2);
    addMesh(lidarGroup, THREE, opticalGeo, mat.opticalGlass, 0, 0, 0);

    // 광학 창 양쪽 무광 흑색 베젤 링
    var bezelGeo = new THREE.CylinderGeometry(1.71, 1.71, 0.14, 48);
    bezelGeo.rotateZ(PI / 2);
    addMesh(lidarGroup, THREE, bezelGeo, mat.darkAnodized, -0.79, 0, 0);
    addMesh(lidarGroup, THREE, bezelGeo, mat.darkAnodized, 0.79, 0, 0);

    // 양쪽 끝 방열판 코어 + 방사형 냉각 핀 24매씩 (Ouster OS1-32 고유 외형)
    var coreGeo = new THREE.CylinderGeometry(1.36, 1.36, 0.70, 40);
    coreGeo.rotateZ(PI / 2);
    var capGeo = new THREE.CylinderGeometry(1.32, 1.32, 0.08, 36);
    capGeo.rotateZ(PI / 2);
    var finGeo = new THREE.BoxGeometry(0.66, 0.42, 0.065);
    var finCount = 24;

    [-1, 1].forEach(function (side) {
      var hx = side * 1.21;
      addMesh(lidarGroup, THREE, coreGeo, mat.heatsinkCore, hx, 0, 0);
      addMesh(lidarGroup, THREE, capGeo, mat.darkAnodized, side * 1.56, 0, 0);

      for (var i = 0; i < finCount; i++) {
        var fa = (i * PI * 2) / finCount;
        var fin = new THREE.Mesh(finGeo, mat.finSilver);
        var fr = 1.50;
        fin.position.set(hx, Math.cos(fa) * fr, Math.sin(fa) * fr);
        fin.rotation.x = fa;
        lidarGroup.add(fin);
      }
    });

    // 라이다 하단-후면 케이블 인출 소켓
    addMesh(lidarGroup, THREE, new THREE.CylinderGeometry(0.20, 0.22, 0.32, 16), mat.darkAnodized, -0.42, -1.42, -0.15);

    safeTag(PARTS, lidarGroup, {
      id: 'eut-sensor',
      name: '상부 라이다 (Ouster OS1-32 공개 외형)',
      role: '양끝 방사형 방열 핀과 중앙 흑색 광학 창을 갖춘 회전식 3차원 라이다 센서 모듈입니다.',
      caution: '중앙 광학 창에 지문이나 긁힘이 생기지 않게 만지지 않으며, 측정 시 방열 핀 통풍을 가리지 않습니다.'
    });
    upperPivot.add(lidarGroup);

    applyConnectorMeta(root, 'detailed');
    return root;
  }

  /* ------------------------------------------------------------------ */
  /* 공개용 일반 모형 (외부 공개용 일반 산업 센서 박스, 동일 하단 커넥터 좌표)   */
  /* ------------------------------------------------------------------ */
  function makeGenericPanelTexture(THREE) {
    if (typeof document === 'undefined' || !document.createElement) return null;
    var c = document.createElement('canvas');
    c.width = 512;
    c.height = 384;
    var ctx = c.getContext('2d');
    if (!ctx) return null;

    ctx.fillStyle = '#1b252a';
    ctx.fillRect(0, 0, c.width, c.height);
    ctx.fillStyle = '#197d71';
    ctx.fillRect(0, 0, c.width, 20);

    ctx.strokeStyle = 'rgba(160,190,195,0.28)';
    ctx.lineWidth = 3;
    ctx.strokeRect(20, 38, c.width - 40, c.height - 58);

    ctx.fillStyle = '#eef5f3';
    ctx.font = '700 42px ' + FONT;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('시험 대상 센서', c.width / 2, 132);

    ctx.fillStyle = '#9fd8cd';
    ctx.font = '600 26px ' + FONT;
    ctx.fillText('공개용 일반 모형 (EUT)', c.width / 2, 188);

    ctx.fillStyle = 'rgba(215,228,226,0.78)';
    ctx.font = '400 22px ' + FONT;
    ctx.fillText('하단 입력: 직류 전원 · 이더넷', c.width / 2, 266);

    // 하단 커넥터 방향 화살표 안내
    ctx.strokeStyle = '#66d9c0';
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(c.width / 2, 300);
    ctx.lineTo(c.width / 2, 336);
    ctx.moveTo(c.width / 2 - 12, 322);
    ctx.lineTo(c.width / 2, 338);
    ctx.lineTo(c.width / 2 + 12, 322);
    ctx.stroke();

    var tex = new THREE.CanvasTexture(c);
    if (THREE.sRGBEncoding !== undefined) tex.encoding = THREE.sRGBEncoding;
    tex.anisotropy = 4;
    tex.needsUpdate = true;
    tex.userData.disposable = true;
    return tex;
  }

  function createGenericSensor(THREE, PARTS) {
    THREE = THREE || window.THREE;
    PARTS = PARTS || window.GUIDE3D_PARTS;

    var root = new THREE.Group();
    root.name = 'eut-sensor-generic';
    var mat = makeMaterials(THREE);

    safeTag(PARTS, root, {
      id: 'eut-sensor',
      name: '시험 대상 센서 (공개용 일반 모형)',
      role: '외부 공개용 화면에서 특정 제품 형상을 가리고 동일한 배선 위치만 보여 주는 일반 산업용 센서 모형입니다.',
      caution: '전원선과 이더넷선 연결 위치는 상세 모형과 동일하게 바닥 커넥터로 들어갑니다.'
    });

    /* 1. 4개 지지 다리 / 스탠드오프 (y = 0.00 ~ 2.05, 하단 케이블 공간 확보) */
    var standoffsGroup = new THREE.Group();
    standoffsGroup.name = 'generic-standoffs';

    var rubberPadGeo = new THREE.CylinderGeometry(0.46, 0.50, 0.10, 20);
    var footFlangeGeo = new THREE.CylinderGeometry(0.44, 0.48, 0.18, 20);
    var postGeo = new THREE.CylinderGeometry(0.30, 0.34, 1.78, 20);

    [[-3.6, -2.35], [3.6, -2.35], [-3.6, 2.35], [3.6, 2.35]].forEach(function (p) {
      addMesh(standoffsGroup, THREE, rubberPadGeo, mat.rubber, p[0], 0.05, p[1]);
      addMesh(standoffsGroup, THREE, footFlangeGeo, mat.darkAnodized, p[0], 0.19, p[1]);
      addMesh(standoffsGroup, THREE, postGeo, mat.silverMachined, p[0], 1.16, p[1]);
    });

    safeTag(PARTS, standoffsGroup, {
      id: 'eut-sensor',
      name: '시험 대상 센서 (공개용 일반 모형) · 지지 다리',
      role: '센서 본체를 기준판 위에 띄워 바닥 커넥터로 전원선과 이더넷선이 들어가도록 공간을 확보합니다.',
      caution: '네 다리가 기준 접지판에 흔들림 없이 닿도록 놓습니다.'
    });
    root.add(standoffsGroup);

    /* 2. 하단 커넥터 (상세 모형과 완전히 동일한 좌표!) */
    root.add(buildBottomConnectors(THREE, PARTS, mat));

    /* 3. 산업용 센서 본체 상자 (y = 2.05 ~ 9.65, 폭 9.4 × 깊이 6.6) */
    var boxGroup = new THREE.Group();
    boxGroup.name = 'generic-enclosure';

    var mainBoxGeo = makeRoundedBoxGeo(THREE, 9.4, 7.6, 6.6, 0.45, 0.12);
    addMesh(boxGroup, THREE, mainBoxGeo, mat.genericShell, 0, HOUSING_BOTTOM_Y, 0);

    // 상·하단 보호 테두리 띠
    addMesh(boxGroup, THREE, makeRoundedBoxGeo(THREE, 9.64, 0.34, 6.84, 0.48, 0.06), mat.genericTrim, 0, HOUSING_BOTTOM_Y + 0.02, 0);
    addMesh(boxGroup, THREE, makeRoundedBoxGeo(THREE, 9.64, 0.34, 6.84, 0.48, 0.06), mat.genericTrim, 0, HOUSING_BOTTOM_Y + 7.24, 0);

    // 양측 방열 슬롯 장식
    var finStripGeo = new THREE.BoxGeometry(0.14, 0.18, 4.4);
    [-1, 1].forEach(function (side) {
      for (var i = 0; i < 6; i++) {
        addMesh(boxGroup, THREE, finStripGeo, mat.genericTrim, side * 4.74, 3.6 + i * 0.85, 0);
      }
    });

    // 전면 명판 패널 + 상태 LED 2개
    var panelTex = makeGenericPanelTexture(THREE);
    var panelMat = panelTex
      ? new THREE.MeshStandardMaterial({ map: panelTex, roughness: 0.45, metalness: 0.1 })
      : mat.genericTrim;
    addMesh(boxGroup, THREE, new THREE.PlaneGeometry(7.2, 5.2), panelMat, 0, 5.85, 3.32);

    addMesh(boxGroup, THREE, new THREE.SphereGeometry(0.14, 14, 10), mat.ledGreen, -3.15, 8.75, 3.34);
    addMesh(boxGroup, THREE, new THREE.SphereGeometry(0.14, 14, 10), mat.ledBlue, -2.65, 8.75, 3.34);

    safeTag(PARTS, boxGroup, {
      id: 'eut-sensor',
      name: '시험 대상 센서 (공개용 일반 모형)',
      role: '공개용 안내 화면에서 사용하는 표준화된 산업용 센서 외함입니다.',
      caution: '측정 조건은 상세 모형과 동일하며, 전원 및 통신선 배치를 확인하는 데 사용합니다.'
    });
    root.add(boxGroup);

    /* 4. 상단 일반 센서 헤드 캡 (y = 9.65 ~ 12.60) */
    var capGroup = new THREE.Group();
    capGroup.name = 'generic-sensor-head';

    addMesh(capGroup, THREE, new THREE.CylinderGeometry(2.35, 2.55, 0.42, 36), mat.genericTrim, 0, 9.86, 0);
    addMesh(capGroup, THREE, new THREE.CylinderGeometry(2.15, 2.15, 1.85, 36), mat.opticalGlass, 0, 11.00, 0);
    addMesh(capGroup, THREE, new THREE.CylinderGeometry(2.26, 2.26, 0.24, 36), mat.genericAccent, 0, 12.04, 0);
    addMesh(capGroup, THREE, new THREE.CylinderGeometry(2.18, 2.26, 0.42, 36), mat.genericTrim, 0, 12.37, 0);

    safeTag(PARTS, capGroup, {
      id: 'eut-sensor',
      name: '시험 대상 센서 (공개용 일반 모형) · 상부 센서 헤드',
      role: '공개용 모형의 일반화된 상부 계측부입니다.',
      caution: '상부 센서 창 앞을 가리지 않도록 측정 장비와 케이블을 배치합니다.'
    });
    root.add(capGroup);

    applyConnectorMeta(root, 'generic');
    return root;
  }

  window.GUIDE3D_SENSOR = {
    createDetailedSensor: createDetailedSensor,
    createGenericSensor: createGenericSensor
  };
})();
