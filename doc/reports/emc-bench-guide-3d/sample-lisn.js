(function () {
  window.GUIDE3D_PRODUCTS = window.GUIDE3D_PRODUCTS || [];
  window.GUIDE3D_SCENES = window.GUIDE3D_SCENES || [];
  window.GUIDE3D_SCHEMATICS = window.GUIDE3D_SCHEMATICS || {};

  const circuit = window.GUIDE3D_SCHEMATICS;
  const protect = "lisn-protect";
  const sense = "lisn-sense";
  const inductor = "lisn-inductor";
  const hybrid = "lisn-hybrid";

  const blockNames = {
    [protect]: "60 V 입력 보호 · 역전압 차단 블록",
    [sense]: "전압 · 전류 · 온도 계측 블록",
    [inductor]: "5 µH / 50 µH 인덕터 전환 블록",
    [hybrid]: "공통·차동모드 분리 및 측정 출력 블록"
  };

  function schematic(id, description, drawing) {
    return `<svg viewBox="0 0 440 210" xmlns="http://www.w3.org/2000/svg" role="img"
      aria-label="${blockNames[id]}. ${description}">
      <title>${blockNames[id]}</title>
      <desc>${description}</desc>
      <defs>
        <marker id="${id}-arrow" viewBox="0 0 8 8" refX="7" refY="4"
          markerWidth="5" markerHeight="5" orient="auto" markerUnits="strokeWidth">
          <path d="M0 0l8 4-8 4z" fill="#197d71"/>
        </marker>
      </defs>
      <rect width="440" height="210" rx="10" fill="#fff"/>
      <g font-family="system-ui, 'Malgun Gothic', sans-serif" fill="#172e33" font-size="14">
        <text x="15" y="27" font-size="18" font-weight="700">${blockNames[id]}</text>
        <path d="M15 36H425" stroke="#5f737b" stroke-opacity=".35"/>
        ${drawing}
      </g>
    </svg>`;
  }

  function node(x, y, width, height, lines, emphasis = false) {
    const firstLine = y + height / 2 - (lines.length - 1) * 9 + 5;
    return `<g>
      <rect x="${x}" y="${y}" width="${width}" height="${height}" rx="6"
        fill="${emphasis ? "#eaf4f1" : "#fff"}" stroke="#197d71" stroke-width="1.3"/>
      <text x="${x + width / 2}" y="${firstLine}" text-anchor="middle">
        ${lines.map((label, index) => `<tspan x="${x + width / 2}" dy="${index ? 18 : 0}"
          ${index ? 'font-size="13"' : 'font-weight="700"'}>${label}</tspan>`).join("")}
      </text>
    </g>`;
  }

  function arrow(id, path, dashed = false) {
    return `<path d="${path}" fill="none" stroke="#197d71" stroke-width="1.7"
      ${dashed ? 'stroke-dasharray="4 3"' : ""} marker-end="url(#${id}-arrow)"/>`;
  }

  circuit[protect] = schematic(protect,
    "5 A 퓨즈 뒤의 양방향 과전압 보호 소자 SMCJ60CA가 순간 과전압을 제한합니다. " +
    "LTC4359 제어기와 150 V IRFR4615 트랜지스터가 역전압을 차단하고, 4.7 kΩ 저항이 전원 차단 뒤 잔류 전압을 낮춥니다.",
    `${arrow(protect, "M89 82H102")}
     ${arrow(protect, "M182 82H218")}
     ${arrow(protect, "M200 82V122H112V139", true)}
     ${arrow(protect, "M334 113V139", true)}
     <circle cx="200" cy="82" r="3" fill="#197d71"/>
     ${node(14, 56, 75, 52, ["60 V 입력", "직류 전원"])}
     ${node(104, 56, 78, 52, ["5 A 퓨즈", "과전류 차단"])}
     ${node(220, 50, 206, 64, ["역전압 차단", "제어기 LTC4359", "150 V 트랜지스터 IRFR4615"], true)}
     ${node(14, 141, 196, 55, ["양방향 과전압 보호 소자", "SMCJ60CA"])}
     ${node(242, 141, 184, 55, ["4.7 kΩ 방전 저항", "전원을 끈 뒤 잔류 전압 감소"])}`);

  circuit[sense] = schematic(sense,
    "20 mΩ 전류 감지 저항과 INA241A3 증폭기로 전류를 읽습니다. " +
    "22:1 분배기로 읽은 전압과 인덕터 뱅크 및 공심 코일 옆 온도도 제어 보드로 전달합니다.",
    `${arrow(sense, "M145 69H161")}
     ${arrow(sense, "M304 69H326")}
     ${arrow(sense, "M304 121H326")}
     ${arrow(sense, "M304 173H326")}
     ${node(14, 47, 131, 44, ["20 mΩ", "전류 감지 저항"])}
     ${node(163, 47, 141, 44, ["고전압 전류 증폭기", "INA241A3"])}
     ${node(14, 99, 290, 44, ["22:1 전압 분배기", "전원 전압 0–70 V"])}
     ${node(14, 151, 290, 44, ["온도 센서 2개", "45 µH 인덕터 뱅크 옆 · 공심 코일 옆"])}
     ${node(328, 47, 98, 148, ["제어 보드", "전류", "전압", "온도"], true)}`);

  circuit[inductor] = schematic(inductor,
    "전원 측 45 µH 뱅크는 15 µH 인덕터 3개로 이루어지며 각각 330 Ω 저항으로 공진을 줄입니다. " +
    "8핀 G2RL-1-E 릴레이로 5 µH 모드에서 뱅크를 우회합니다. 두 직교 공심 코일은 각 2.5 µH입니다. " +
    "시험 대상에 부하 전류가 흐를 때 전환을 금지하고 0.1 A를 넘거나 센서가 이상하면 전환을 차단합니다.",
    `<path d="M25 102H52" stroke="#197d71" stroke-width="1.7"/>
     <path d="M52 102V58H337" fill="none" stroke="#197d71" stroke-width="1.7" stroke-dasharray="4 3"/>
     <circle cx="52" cy="102" r="3" fill="#197d71"/>
     <text x="17" y="87" font-size="13">전원 측</text>
     <text x="123" y="54" font-size="13">5 µH 모드에서 뱅크 우회</text>
     ${arrow(inductor, "M337 58V75", true)}
     ${arrow(inductor, "M52 102H72")}
     ${arrow(inductor, "M241 102H254")}
     ${arrow(inductor, "M337 126V136")}
     ${arrow(inductor, "M204 157H167")}
     ${node(74, 78, 167, 48, ["45 µH 인덕터 뱅크", "15 µH ×3 · 각 330 Ω 병렬"])}
     ${node(256, 78, 170, 48, ["모드 릴레이", "G2RL-1-E · 8핀"], true)}
     ${node(204, 138, 222, 40, ["직교 공심 코일 2.5 µH ×2"])}
     ${node(29, 138, 136, 40, ["시험 대상 측"])}
     <path d="M15 188v13" stroke="#cf752d" stroke-width="3"/>
     <text x="24" y="199" font-size="13" font-weight="700">0.1 A 초과 또는 센서 이상 시 전환 금지</text>`);

  circuit[hybrid] = schematic(hybrid,
    "+선과 −선의 100 nF 결합 커패시터를 거친 신호를 TT1-6-KK81+ 변압기 2개로 나눕니다. " +
    "HF3 고주파 릴레이 2개가 출력 경로를 선택하고 미선택 경로는 50 Ω으로 종단합니다. " +
    "내장 리미터를 지난 신호가 50 Ω 나사식 동축 단자(SMA)로 나옵니다.",
    `${arrow(hybrid, "M140 70H151")}
     ${arrow(hybrid, "M140 94H151")}
     ${arrow(hybrid, "M273 82H287")}
     ${arrow(hybrid, "M358 115V136")}
     ${arrow(hybrid, "M289 166H261")}
     ${node(14, 49, 126, 66, ["+선 / −선 결합", "100 nF", "커패시터"])}
     ${node(153, 49, 120, 66, ["하이브리드", "변압기 2개", "TT1-6-KK81+"])}
     ${node(289, 49, 137, 66, ["고주파 릴레이", "HF3 ×2", "미선택 50 Ω 종단"], true)}
     ${node(91, 138, 168, 55, ["50 Ω 측정 출력", "나사식 동축 단자 (SMA)"], true)}
     ${node(289, 138, 137, 55, ["내장 리미터", "과도 신호 제한"])}`);

  const boardSize = { wMm: 175, dMm: 125 };
  const boardSilk = { silkTitle: "LISN MAIN 175×125", silkWarn: "MAX 60 V DC / 2.5 A" };
  const standoffHeightMm = 15;
  const pcbThicknessMm = 1.6;
  const boardFront = boardSize.dMm / 20;
  const supplyJackX = -6.35;
  const loadJackX = 6.9;
  const jackZ = 5.28;
  const rfX = 2.9;
  const controlX = 3.65;
  const controlZ = -5.78;
  const colors = {
    board: 0x197d71,
    gold: 0xc79954,
    silver: 0xb5bec3,
    plastic: 0x23292c,
    ceramic: 0xe4d9c3,
    red: 0xb73934,
    black: 0x262d30
  };

  function addPart(PARTS, parent, highlightMap, part, id, name, role, caution, blockId) {
    if (highlightMap) {
      PARTS.tagPart(part, { id, name, role, caution, blockId });
      highlightMap[id] = part;
    }
    parent.add(part);
    return part;
  }

  function position(part, x, y, z, yaw = 0) {
    part.position.set(x, y, z);
    part.rotation.y = yaw;
    return part;
  }

  function box(THREE, parent, material, width, height, depth, x, y, z) {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(width, height, depth), material);
    mesh.position.set(x, y, z);
    parent.add(mesh);
    return mesh;
  }

  function cylinder(THREE, parent, material, radius, length, x, y, z, sides = 24) {
    const mesh = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, length, sides), material);
    mesh.position.set(x, y, z);
    parent.add(mesh);
    return mesh;
  }

  function createFuse(THREE, gold, silver) {
    const group = new THREE.Group();
    const ceramic = new THREE.MeshStandardMaterial({ color: colors.ceramic, roughness: 0.69 });
    const ceramicBody = cylinder(THREE, group, ceramic, 0.244, 1.4, 0, 0.37, 0);
    ceramicBody.rotation.z = Math.PI / 2;
    for (const x of [-0.85, 0.85]) {
      const ferrule = cylinder(THREE, group, silver, 0.254, 0.3, x, 0.37, 0);
      ferrule.rotation.z = Math.PI / 2;
      box(THREE, group, gold, 0.24, 0.065, 0.55, x, 0.033, 0);
      const clip = new THREE.Shape();
      clip.absarc(0, 0.37, 0.295, Math.PI * 0.84, Math.PI * 2.16, false);
      clip.absarc(0, 0.37, 0.255, Math.PI * 2.16, Math.PI * 0.84, true);
      clip.closePath();
      const spring = new THREE.Mesh(new THREE.ExtrudeGeometry(clip, { depth: 0.15, bevelEnabled: false, curveSegments: 20 }), gold);
      spring.rotation.y = Math.PI / 2;
      spring.position.x = x - 0.075;
      group.add(spring);
    }
    return group;
  }

  function createReverseTransistor(THREE, silver, plastic) {
    const group = new THREE.Group();
    box(THREE, group, silver, 0.56, 0.06, 0.65, 0, 0.03, -0.13);
    box(THREE, group, plastic, 0.65, 0.22, 0.55, 0, 0.14, 0);
    for (const x of [-0.228, 0.228]) {
      box(THREE, group, silver, 0.088, 0.045, 0.22, x, 0.023, 0.375);
    }
    return group;
  }

  function createSurgeDiode(THREE, silver, plastic) {
    const group = new THREE.Group();
    box(THREE, group, plastic, 0.66, 0.24, 0.59, 0, 0.134, 0);
    for (const side of [-1, 1]) {
      box(THREE, group, silver, 0.21, 0.055, 0.30, side * 0.388, 0.0275, 0);
    }
    return group;
  }

  function createLimiterDiode(THREE, silver, plastic) {
    const group = new THREE.Group();
    box(THREE, group, plastic, 0.29, 0.10, 0.13, 0, 0.061, 0);
    for (const x of [-0.095, 0.095]) {
      box(THREE, group, silver, 0.043, 0.03, 0.08, x, 0.02, 0.090);
    }
    box(THREE, group, silver, 0.043, 0.03, 0.08, 0, 0.02, -0.090);
    return group;
  }

  function createControlHeader(THREE, gold, plastic) {
    const group = new THREE.Group();
    box(THREE, group, plastic, 1.41, 0.12, 0.52, 0, 0.06, 0);
    for (const x of [-0.508, -0.254, 0, 0.254, 0.508]) {
      for (const z of [-0.127, 0.127]) {
        box(THREE, group, gold, 0.065, 0.34, 0.065, x, 0.24, z);
      }
    }
    return group;
  }

  function createModeRelay(THREE, gold, plastic) {
    const group = new THREE.Group();
    const lid = new THREE.MeshStandardMaterial({ color: 0x48413a, roughness: 0.7 });
    box(THREE, group, plastic, 2.89, 1.42, 1.27, 0, 0.71, 0);
    box(THREE, group, lid, 2.84, 0.15, 1.22, 0, 1.495, 0);
    // The eight through-hole pins form four pairs, with a wider gap at the coil end.
    for (const x of [-1.21, 0.29, 0.79, 1.29]) {
      for (const z of [-0.375, 0.375]) {
        box(THREE, group, gold, 0.087, 0.26, 0.046, x, -0.13, z);
      }
    }
    return group;
  }

  function addFrontSilk(THREE, board, top) {
    if (typeof document === "undefined") return;
    // The bank and coils hide the rear markings when the board is viewed from the front.
    const canvas = document.createElement("canvas");
    canvas.width = 576;
    canvas.height = 138;
    const ink = canvas.getContext("2d");
    ink.textBaseline = "middle";
    ink.fillStyle = "#f5faf7";
    ink.font = "700 48px system-ui, sans-serif";
    ink.fillText(boardSilk.silkTitle, 10, 36, 556);
    ink.font = "600 35px system-ui, sans-serif";
    ink.fillText(boardSilk.silkWarn, 10, 94, 556);
    const map = new THREE.CanvasTexture(canvas);
    map.encoding = THREE.sRGBEncoding;
    map.userData.disposable = true;
    const silk = new THREE.Mesh(new THREE.PlaneGeometry(4.66, 1.10),
      new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false }));
    silk.rotation.x = -Math.PI / 2;
    silk.position.set(-0.77, top + 0.006, 5.30);
    board.add(silk);
  }

  function buildLisnBoard(THREE, PARTS, highlightMap) {
    const group = new THREE.Group();
    const board = PARTS.createBoard({
      ...boardSize, ...boardSilk, thicknessMm: pcbThicknessMm, maskColor: colors.board, standoffHeightMm
    });
    const top = board.userData.boardTopY || 0.96;
    addFrontSilk(THREE, board, top);
    addPart(PARTS, group, highlightMap, board, "lisn-board", "전원선 노이즈 측정 보드 (LISN_MAIN)",
      "175 × 125 mm 기판을 접지면과 연결하고 모서리 네 곳에서 15 mm 황동 스페이서로 지지합니다.", "최대 직류 60 V / 2.5 A · 기준판 M3 스페이서 ≥ 15 mm");
    const mounted = (part, x, z, blockId, id, name, role, caution = "", yaw = 0) =>
      addPart(PARTS, group, highlightMap, position(part, x, top, z, yaw), id, name, role, caution, blockId);

    if (highlightMap) {
      const zones = [
        [protect, 46, 25, -5.96, 3.24, 0xcf752d],
        [sense, 27, 24, -1.90, 3.25, 0x5f737b],
        [inductor, 162, 77, 0.18, -2.00, 0x197d71],
        [hybrid, 46, 34, 2.30, 3.82, 0x197d71]
      ];
      for (const [id, width, depth, x, z, color] of zones) {
        addPart(PARTS, group, highlightMap,
          position(PARTS.createBlockZone(width, depth, color), x, top + 0.009, z),
          id, blockNames[id], "선택하면 이 기능 블록의 신호 경로를 볼 수 있습니다.", "", id);
      }
    }

    const gold = new THREE.MeshStandardMaterial({ color: colors.gold, metalness: 0.64, roughness: 0.33 });
    const silver = new THREE.MeshStandardMaterial({ color: colors.silver, metalness: 0.72, roughness: 0.31 });
    const plastic = new THREE.MeshStandardMaterial({ color: colors.plastic, roughness: 0.68 });

    const supplyJack = mounted(PARTS.createBananaPair(), supplyJackX, jackZ, protect, "supply-banana",
      "전원 입력 바나나 잭 (1581-02)", "빨강은 +선, 검정은 −선입니다.", "직류 60 V / 2.5 A 이하");
    mounted(PARTS.createScrewTB(2, 5.08), -3.63, 5.57, protect, "supply-terminal",
      "전원 입력 2핀 나사 단자 (1729128)", "5.08 mm 간격의 직류 전원 입력입니다.", "극성을 확인합니다.");
    const loadJack = mounted(PARTS.createBananaPair(), loadJackX, jackZ, inductor, "load-banana",
      "시험 대상 바나나 잭", "측정 보드를 통과한 직류를 시험 대상에 연결합니다.", "빨강 +선, 검정 −선");
    mounted(PARTS.createScrewTB(2, 5.08), 4.61, 5.57, inductor, "load-terminal", "시험 대상 2핀 나사 단자 (1729128)",
      "5.08 mm 간격의 시험 대상 장비 연결 단자입니다.", "최대 2.5 A");
    const rfSocket = mounted(PARTS.createSMA(), rfX, boardFront, hybrid, "lisn-sma",
      "50 Ω 나사식 동축 출력 (142-0701-851)", "내장 리미터를 지난 고주파 신호를 기판 앞쪽으로 냅니다.",
      "처음 안전을 확인할 때만 20 dB 감쇠기 두 개를 쓰고, 직결이 안전하다고 확인한 뒤에는 분석기에 바로 연결합니다.");
    mounted(createControlHeader(THREE, gold, plastic), controlX, controlZ, sense, "lisn-control-header",
      "제어 보드 연결 핀 (CTRL_1)", "전압·전류·온도 신호와 릴레이 제어를 제어 보드에 연결합니다.");

    mounted(createFuse(THREE, gold, silver), -6.71, 2.94, protect, "protect-fuse",
      "5 A 세라믹 퓨즈와 클립", "직경 5 mm, 길이 20 mm의 퓨즈가 입력 과전류를 차단합니다.");
    mounted(createSurgeDiode(THREE, silver, plastic), -4.95, 2.23, protect, "protect-tvs",
      "양방향 과전압 보호 소자 (SMCJ60CA)", "입력의 양방향 순간 과전압을 제한합니다.");
    mounted(PARTS.createIC(3, 3, 1.1, 4), -4.00, 2.38, protect, "protect-controller",
      "역전압 차단 제어기 (LTC4359)", "입력 극성에 맞춰 보호 트랜지스터를 제어합니다.");
    mounted(createReverseTransistor(THREE, silver, plastic), -4.39, 3.31, protect, "protect-mosfet",
      "150 V 역전압 차단 트랜지스터 (IRFR4615)", "표면 실장 패키지(DPAK)의 전력 트랜지스터가 역방향 전류를 막습니다.");
    mounted(PARTS.createPassive("2512", 0x3c3a31), -7.22, 4.06, protect, "protect-bleed",
      "4.7 kΩ 방전 저항", "전원을 끄면 전원선에 남은 전하를 방전합니다.");
    for (const [index, x] of [-6.31, -5.56, -4.81, -4.06].entries()) {
      const capacitor = PARTS.createPassive("2512", 0xcc9c67);
      capacitor.scale.set(5.7 / 6.4, 1.9, 5.0 / 3.2);
      mounted(capacitor, x, 4.16, protect, `protect-cap-${index + 1}`, `2220 세라믹 커패시터 ${index + 1}`,
        "100 V 정격의 4.7 µF 커패시터가 입력 전원을 거릅니다.");
    }

    mounted(PARTS.createPassive("2512", 0x7b7771), -2.59, 2.45, sense, "sense-shunt",
      "20 mΩ 전류 감지 저항", "작은 전압 강하를 만들어 전원선 전류를 측정합니다.");
    mounted(PARTS.createIC(4.9, 3.9, 1.75, 4), -1.46, 2.46, sense, "sense-amp",
      "고전압 전류 증폭기 (INA241A3)", "감지 저항 양단의 전압 차를 50배 증폭합니다.");
    for (const [index, [x, value]] of [[-2.63, "200 kΩ"], [-2.05, "10 kΩ"], [-1.47, "10 kΩ"]].entries()) {
      mounted(PARTS.createPassive("1206", 0x383933), x, 3.38, sense, `sense-divider-${index + 1}`,
        `전압 분배 저항 ${value} (${index + 1})`, "저항 세 개가 전원 전압을 22분의 1로 낮춰 제어 보드로 보냅니다.");
    }
    mounted(PARTS.createPassive("1206", 0x9b704d), -8.04, -1.38, sense, "sense-ntc-bank",
      "전원 인덕터 옆 온도 센서", "온도에 따라 달라지는 저항으로 45 µH 인덕터 뱅크 근처의 열을 읽습니다.");
    mounted(PARTS.createPassive("1206", 0x9b704d), 3.53, -1.65, sense, "sense-ntc-air",
      "공심 코일 옆 온도 센서", "온도에 따라 달라지는 저항으로 공심 코일 근처의 열을 읽습니다.");

    const bankColumns = [-6.17, -3.13, -0.09];
    for (const [row, line, z] of [[0, "+", -4.44], [1, "−", -1.42]]) {
      for (const [index, x] of bankColumns.entries()) {
        const number = index + 1;
        mounted(PARTS.createInductorChip(27.9, 27.9, 18.4, 0x373b3c), x, z, inductor,
          `inductor-bank-${row + 1}-${number}`, `${line}선 15 µH 전원 인덕터 ${number} (SER2918H)`,
          "같은 선의 인덕터 세 개를 직렬로 연결해 45 µH를 추가합니다.");
        mounted(PARTS.createPassive("1206", 0x424241), x, z + 1.52, inductor,
          `inductor-damp-${row + 1}-${number}`, `${line}선 330 Ω 댐핑 저항 ${number}`,
          "전원 인덕터와 병렬로 연결되어 공진을 줄입니다.");
      }
    }
    for (const [index, x, line] of [[1, -5.86, "+"], [2, -2.25, "−"]]) {
      mounted(createModeRelay(THREE, gold, plastic), x, 1.08, inductor,
        `inductor-relay-${index}`, `${line}선 8핀 모드 릴레이 (G2RL-1-E)`,
        "5 µH 모드에서 해당 선의 45 µH 인덕터 뱅크를 우회합니다.",
        "무부하 확인 후에만 전환합니다. 0.1 A 초과 또는 센서 이상 시 전환을 차단합니다.");
    }
    const firstCoil = PARTS.createAirCoil(20, 35, 16);
    const coilSize = new THREE.Box3().setFromObject(firstCoil).getSize(new THREE.Vector3());
    const alongX = coilSize.x >= coilSize.z ? 0 : Math.PI / 2;
    for (const [index, line, z] of [[1, "+", -3.63], [2, "−", 0.56]]) {
      for (const [axis, x, yaw] of [["x", 3.53, 0], ["z", 6.89, Math.PI / 2]]) {
        const coil = index === 1 && axis === "x" ? firstCoil : PARTS.createAirCoil(20, 35, 16);
        mounted(coil, x, z, inductor, `inductor-air-${index}-${axis}`,
          `${line}선 2.5 µH 공심 코일 (${axis.toUpperCase()} 방향)`,
          "직경 20 mm, 16회 권선입니다. 같은 선의 코일을 90°로 배치해 자기 결합을 줄입니다.",
          "권선 후 인덕턴스와 자기 공진 주파수를 측정합니다.", alongX + yaw);
      }
    }

    for (const [index, line, z] of [[1, "+", 2.53], [2, "−", 3.79]]) {
      mounted(PARTS.createPassive("1206", 0xd1ad7a), 0.42, z, hybrid, `hybrid-cap-${index}`,
        `${line}선 100 nF 결합 커패시터`, "직류를 막고 전원선의 고주파 노이즈를 변압기로 전달합니다.");
      mounted(PARTS.createIC(7.0, 5.6, 4.2, 3), 1.49, z, hybrid, `hybrid-transformer-${index}`,
        `하이브리드 변압기 ${index} (TT1-6-KK81+)`, "두 선의 신호를 합하거나 빼서 공통모드와 차동모드를 나눕니다.");
      mounted(PARTS.createRelay(14.6, 7.0, 8.5, 0xd6d7cf), 2.84, z, hybrid, `hybrid-relay-${index}`,
        `고주파 릴레이 ${index} (HF3)`, "공통모드·차동모드·+선·−선 가운데 읽을 경로를 고릅니다.");
      mounted(PARTS.createPassive("1206", 0x363738), 4.03, z, hybrid, `hybrid-termination-${index}`,
        `49.9 Ω 종단 저항 ${index}`, "선택되지 않은 측정 경로를 50 Ω에 가깝게 마감합니다.");
    }
    mounted(createLimiterDiode(THREE, silver, plastic), rfX, 4.95, hybrid, "hybrid-limiter",
      "내장 리미터 다이오드 (BAV99)", "측정 출력에서 순간적으로 큰 신호를 제한합니다.");

    return { group, top, supplyJack, loadJack, rfSocket };
  }

  window.GUIDE3D_PRODUCTS.push({
    id: "lisn",
    name: "전원선 노이즈 측정기 (LISN)",
    shortName: "전원선 측정기",
    status: "ready",
    sizeMm: "175 × 125 mm",
    panelNote: "판넬 2 (2층 2 oz · 12월 17일 핵심 거버)",
    specIds: "L1–L6",
    summary: "직류 장비에 전원을 공급하면서 전원선에 실린 노이즈를 측정합니다. 두 선에 같은 방향으로 실린 노이즈와 반대 방향으로 실린 노이즈를 나눠 볼 수 있습니다.",
    kicadModel: {
      source: "procedural",
      glbPath: "../../../hw/lisn/lisn_main.glb",
      note: "hw/lisn/ KiCad 3D 내보내기 생성 시 이 경로로 교체"
    },
    defaultCamera: { pos: [14, 15, 20], target: [0, 1.2, 0] },
    blocks: [
      { id: protect, name: blockNames[protect], role: "과전류와 순간 과전압을 제한하고 역극성 입력을 막습니다.",
        camera: { pos: [-9.2, 7.6, 10.0], target: [-5.88, 1.20, 3.65] } },
      { id: sense, name: blockNames[sense], role: "전압·전류와 두 코일 구역의 온도를 제어 보드로 보냅니다.",
        camera: { pos: [-0.8, 7.6, 7.7], target: [-1.87, 1.10, 2.95] } },
      { id: inductor, name: blockNames[inductor], role: "공심 코일에 전원 쪽 인덕터를 더해 5 µH 또는 50 µH를 선택합니다.",
        camera: { pos: [0.8, 17.8, 13.8], target: [0.18, 1.6, -1.85] } },
      { id: hybrid, name: blockNames[hybrid], role: "두 전원선의 노이즈를 나누고 선택한 경로를 동축 단자로 냅니다.",
        camera: { pos: [6.20, 7.95, 9.28], target: [2.47, 1.20, 3.82] } }
    ],
    build(THREE, PARTS) {
      const group = new THREE.Group();
      const highlightMap = {};
      addPart(PARTS, group, highlightMap, PARTS.createReferencePlate(260, 200), "lisn-reference-plate",
        "금속 기준판", "금속판 윗면이 높이 0이며 측정 접지의 기준입니다.");
      group.add(buildLisnBoard(THREE, PARTS, highlightMap).group);
      return { group, highlightMap };
    }
  });

  function createUsbSocket(THREE, parent, x, y, z, yaw = 0) {
    const port = new THREE.Group();
    port.name = "usb-socket";
    const shell = new THREE.MeshStandardMaterial({ color: colors.silver, metalness: 0.52, roughness: 0.42 });
    const interior = new THREE.MeshStandardMaterial({ color: colors.plastic, roughness: 0.68 });
    box(THREE, port, shell, 0.88, 0.30, 0.65, 0, 0, 0);
    box(THREE, port, interior, 0.71, 0.15, 0.012, 0, 0, 0.331);
    parent.add(position(port, x, y, z, yaw));
    return port;
  }

  function createMeasurementPc(THREE) {
    const group = new THREE.Group();
    const matte = new THREE.MeshStandardMaterial({ color: 0x30383c, roughness: 0.88 });
    const trim = new THREE.MeshStandardMaterial({ color: 0x1c2326, roughness: 0.72 });
    const glass = new THREE.MeshStandardMaterial({
      color: 0x254349, roughness: 0.38, emissive: 0x254349, emissiveIntensity: 0.25
    });
    const towerFront = 3.7;
    box(THREE, group, matte, 4.9, 11.9, 7.4, 0, 6.18, 0);
    box(THREE, group, trim, 4.65, 11.6, 0.18, 0, 6.18, towerFront + 0.09);
    box(THREE, group, trim, 4.65, 0.25, 6.9, 0, 0.125, 0);
    for (let i = 0; i < 7; i++) {
      box(THREE, group, matte, 3.42, 0.14, 0.045, 0, 5.1 + i * 0.50, towerFront + 0.18);
    }
    cylinder(THREE, group, matte, 0.25, 0.12, 0, 10.7, towerFront + 0.20)
      .rotation.x = Math.PI / 2;
    const vnaUsb = createUsbSocket(THREE, group, -0.85, 3.15, towerFront + 0.20);
    const ctrlUsb = createUsbSocket(THREE, group, 0.85, 3.15, towerFront + 0.20);

    const monitorX = 9.32;
    box(THREE, group, matte, 5.3, 0.28, 4.1, monitorX, 0.14, 0);
    box(THREE, group, matte, 0.83, 4.9, 0.58, monitorX, 2.59, 0);
    box(THREE, group, trim, 12.8, 7.6, 0.42, monitorX, 8.0, 0.30);
    box(THREE, group, glass, 12.16, 6.84, 0.025, monitorX, 8.1, 0.52);
    return { group, vnaUsb, ctrlUsb };
  }

  function createCraneControlPc(THREE) {
    const group = new THREE.Group();
    const steel = new THREE.MeshStandardMaterial({ color: 0x8a969d, metalness: 0.52, roughness: 0.57 });
    const door = new THREE.MeshStandardMaterial({ color: 0x68777f, metalness: 0.28, roughness: 0.62 });
    const dark = new THREE.MeshStandardMaterial({ color: 0x273439, roughness: 0.72 });
    box(THREE, group, steel, 10.5, 6.5, 4.2, 0, 3.25, 0);
    box(THREE, group, door, 10.05, 6.05, 0.18, 0, 3.25, 2.15);
    for (const x of [-5.35, 5.35]) {
      box(THREE, group, steel, 1.38, 6.3, 0.20, x, 3.15, -2.05);
      for (const y of [0.75, 5.55]) {
        cylinder(THREE, group, dark, 0.17, 0.14, x, y, -1.91, 8).rotation.x = Math.PI / 2;
      }
    }
    for (let i = 0; i < 6; i++) {
      box(THREE, group, dark, 0.18, 2.25, 0.04, -3.8 + i * 0.44, 3.38, 2.24);
    }
    box(THREE, group, dark, 3.20, 0.78, 0.10, 2.65, 5.08, 2.25);
    for (const [i, color] of [0x56c97e, 0xe1a34b, 0x6fbedf].entries()) {
      const led = new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.5 });
      cylinder(THREE, group, led, 0.15, 0.12, 1.78 + i * 0.87, 5.08, 2.33)
        .rotation.x = Math.PI / 2;
    }
    return group;
  }

  function frontOfSMA(THREE, socket, direction) {
    // The protruding barrel defines the cable attachment even when the socket is rotated.
    socket.updateWorldMatrix(true, true);
    let furthest = -Infinity;
    let tip;
    const axis = new THREE.Vector3(...direction);
    const projection = new THREE.Vector3(Math.abs(axis.x), 0, Math.abs(axis.z));
    socket.traverse((mesh) => {
      if (!mesh.isMesh) return;
      mesh.geometry.computeBoundingBox();
      const bounds = mesh.geometry.boundingBox.clone().applyMatrix4(mesh.matrixWorld);
      const near = bounds.getCenter(new THREE.Vector3());
      const extent = bounds.getSize(new THREE.Vector3());
      const distance = near.dot(axis) + extent.dot(projection) / 2;
      if (distance > furthest) {
        furthest = distance;
        tip = near.addScaledVector(axis, distance - near.dot(axis));
      }
    });
    return tip.toArray();
  }

  function buildScene(THREE, PARTS, options, firstConnection) {
    var sensorMode = (options && options.sensorMode) || window.GUIDE3D_SENSOR_MODE || "detailed";
    const group = new THREE.Group();
    const highlightMap = {};
    const add = (part, id, name, role, caution = "") =>
      addPart(PARTS, group, highlightMap, part, id, name, role, caution);
    const cable = (id, name, role, points, radius, color) =>
      add(PARTS.createCable(points, radius, color), id, name, role);
    const instrument = (options, x, z) => position(PARTS.createInstrumentBox(options), x, 0, z);
    const worldPoint = (part, local) => {
      part.updateWorldMatrix(true, false);
      return part.localToWorld(local).toArray();
    };
    const instrumentPort = (part, index, fallback) =>
      worldPoint(part, part.userData.frontPorts?.[index]?.clone() || new THREE.Vector3(...fallback));
    const usbMatingPoint = (socket) => worldPoint(socket, new THREE.Vector3(0, 0, 0.337));
    const frontApproach = ([x, y, z], distance = 0.64) => [x, y, z + distance];

    add(PARTS.createReferencePlate(560, 420), "bench-reference-plate", "측정 벤치 금속 기준판",
      "금속판을 측정 장비의 공통 접지 기준으로 씁니다.");

    const lisn = buildLisnBoard(THREE, PARTS);
    const lisnZ = -0.9;
    add(position(lisn.group, 0, 0, lisnZ), "lisn-board", "전원선 노이즈 측정 보드 (LISN_MAIN)",
      "175 × 125 mm 기판입니다. 시험 대상에 전원을 보내고, 전원선 노이즈는 순간 신호를 제한하는 내장 보호 회로를 거쳐 앞쪽 단자로 나옵니다.",
      "최대 직류 60 V / 2.5 A");

    const psu = instrument({
      wMm: 112, dMm: 103, hMm: 51, bodyColor: 0x596870, accentColor: 0x172e33, frontText: "24 V 전원 LRS-24"
    }, -19.4, -1.0);
    const psuPos = instrumentPort(psu, 0, [3.24, 1.75, 6.35]);
    const psuNeg = instrumentPort(psu, 1, [4.76, 1.75, 6.35]);
    add(psu, "dc-psu", "직류 전원 장치 (24 V · LRS-24-350 · 센서와 분리 배치)",
      "시험 대상 센서와 물리적으로 분리되어 왼쪽에 놓인 외부 직류 전원 장치입니다. LISN을 거쳐 센서에 전원을 공급합니다.",
      "LISN 정격은 최대 60 V / 2.5 A이며, 1월 시험은 사내 보유 24 V 전원(LRS-24-350)으로 진행합니다.");

    add(position(createCraneControlPc(THREE), 12.0, 0, -17.4), "crane-control-pc",
      "크레인 제어반 PC · 충돌방지 PC", "시험 대상 쪽 제어반에 장착해 크레인의 충돌방지 기능을 구동합니다.");

    var sensorObj = window.GUIDE3D_SENSOR
      ? (sensorMode === "generic" ? window.GUIDE3D_SENSOR.createGenericSensor(THREE, PARTS) : window.GUIDE3D_SENSOR.createDetailedSensor(THREE, PARTS))
      : PARTS.createInstrumentBox({ wMm: 120, dMm: 120, hMm: 140, bodyColor: 0x3b4d54, accentColor: 0x197d71, frontText: "시험 대상 센서" });
    const bottomLocal = sensorObj.userData.bottomConnectorLocal || [0, 0.25, 0];
    const sensorLift = window.GUIDE3D_SENSOR ? 0 : 1.65;
    sensorObj.position.set(18.7, sensorLift, 0);
    if (sensorLift) {
      // The fallback box needs clearance for a cable entering from below.
      const mountMetal = new THREE.MeshStandardMaterial({ color: 0x738287, metalness: 0.40, roughness: 0.64 });
      cylinder(THREE, sensorObj, mountMetal, 0.48, 0.24, 0, bottomLocal[1] - 0.07, 0, 12);
      const riser = new THREE.Group();
      for (const x of [-5.4, 5.4]) {
        box(THREE, riser, mountMetal, 1.1, sensorLift, 11.6, sensorObj.position.x + x, sensorLift / 2, sensorObj.position.z);
      }
      add(riser, "sensor-riser", "센서 받침대", "센서 밑에 전원선이 지나갈 공간을 확보합니다.");
    }
    add(sensorObj, "eut-sensor", "시험 대상 크레인 센서",
      "측정 보드에서 나온 직류 전원 +선과 −선이 센서 제어부의 하단 단자로 들어갑니다.");
    // The two-port models locate the power gland separately within the bottom connector assembly.
    const powerLocal = sensorObj.userData.powerConnectorLocal || bottomLocal;
    const sensorConnector = worldPoint(sensorObj, new THREE.Vector3(...powerLocal));
    const [sensorX, sensorY, sensorZ] = sensorConnector;
    const sensorBounds = new THREE.Box3().setFromObject(sensorObj, true);
    const sensorFront = Math.max(sensorBounds.max.z, sensorZ + 1.6);
    const sensorApproach = (side) => [
      [sensorX + side * 0.28, 0.45, sensorFront + 0.65],
      [sensorX + side * 0.28, 0.45, sensorZ + 1.05],
      [sensorX + side * 0.20, sensorY - 0.48, sensorZ + 0.03],
      sensorConnector
    ];

    const controller = PARTS.createBoard({
      wMm: 60, dMm: 45, thicknessMm: pcbThicknessMm, standoffHeightMm, maskColor: 0x226c61,
      silkTitle: "CTRL_1", silkWarn: "제어 보드"
    });
    const ctrlTop = controller.userData.boardTopY || 0.96;
    const ctrlZ = -10.86;
    const gold = new THREE.MeshStandardMaterial({ color: colors.gold, metalness: 0.64, roughness: 0.33 });
    const silver = new THREE.MeshStandardMaterial({ color: colors.silver, metalness: 0.72, roughness: 0.31 });
    const plastic = new THREE.MeshStandardMaterial({ color: colors.plastic, roughness: 0.68 });
    controller.add(position(PARTS.createIC(7, 7, 1.6, 10), -0.90, ctrlTop, 0.26));
    controller.add(position(PARTS.createIC(9.9, 3.9, 1.75, 8), 1.10, ctrlTop, -0.42));
    controller.add(position(createControlHeader(THREE, gold, plastic), 0, ctrlTop, 1.79));
    const ctrlUsb = createUsbSocket(THREE, controller, -2.86, ctrlTop + 0.16, -0.68, -Math.PI / 2);
    add(position(controller, controlX, 0, ctrlZ), "ctrl-board", "전압·전류·온도 제어 보드 (CTRL_1)",
      "60 × 45 mm 기판입니다. 측정 PC에 측정값을 보내고 코일 설정과 출력 경로를 바꿉니다.",
      "시험 대상을 끄고 전류가 0.1 A 이하일 때만 코일 설정을 바꿉니다.");

    const pc = createMeasurementPc(THREE);
    add(position(pc.group, -21.6, 0, -14.75), "measurement-pc", "측정용 고성능 데스크톱 PC",
      "LibreVNA의 주파수별 노이즈를 기록하고 CTRL_1에 코일 설정과 출력 경로를 보냅니다. CTRL_1이 읽은 전압·전류·온도도 확인합니다.");

    const jackPorts = (jack) => {
      jack.updateWorldMatrix(true, true);
      const top = new THREE.Box3().setFromObject(jack).max.y;
      return [-0.95, 0.95].map((offset) => [jack.position.x + offset, top, jack.position.z + lisnZ]);
    };
    const [supplyPos, supplyNeg] = jackPorts(lisn.supplyJack);
    const [loadPos, loadNeg] = jackPorts(lisn.loadJack);
    const jackApproach = ([x, y, z]) => [x, y + 0.47, z + 0.18];

    cable("cable-psu-pos", "직류 전원 +선", "빨간 케이블을 전원 장치와 측정 보드의 +단자에 연결합니다.", [
      psuPos, frontApproach(psuPos), [-15.60, 0.72, 6.50], [-14.21, 0.39, 6.71], [-11.22, 0.37, 6.81],
      [-8.52, 0.75, 6.20], jackApproach(supplyPos), supplyPos
    ], 1.55, colors.red);
    cable("cable-psu-neg", "직류 전원 −선", "검은 케이블을 전원 장치와 측정 보드의 −단자에 연결합니다.", [
      psuNeg, frontApproach(psuNeg), [-14.58, 1.54, 6.72], [-13.58, 0.48, 7.76],
      [-7.16, 0.45, 7.46], [-5.40, 1.02, 6.35], jackApproach(supplyNeg), supplyNeg
    ], 1.55, colors.black);
    cable("cable-eut-pos", "시험 대상 +선", "측정 보드의 +단자를 크레인 센서 하단 전원 단자의 +선에 연결합니다.", [
      loadPos, jackApproach(loadPos), [6.1, 1.08, 6.95], [8.55, 0.43, 8.80],
      [sensorX - 4.0, 0.45, sensorFront + 2.85], [sensorX - 0.75, 0.43, sensorFront + 2.24],
      ...sensorApproach(1)
    ], 1.55, colors.red);
    cable("cable-eut-neg", "시험 대상 −선", "측정 보드의 −단자를 크레인 센서 하단 전원 단자의 −선에 연결합니다.", [
      loadNeg, jackApproach(loadNeg), [8.33, 1.00, 5.75], [10.66, 0.42, 7.20],
      [sensorX - 4.1, 0.42, sensorFront + 1.43], [sensorX - 1.45, 0.44, sensorFront + 1.17],
      ...sensorApproach(-1)
    ], 1.55, colors.black);
    cable("cable-control", "측정 보드 제어 연결선", "전압·전류·온도 신호와 릴레이 제어를 두 기판 사이에 전달합니다.", [
      [controlX, lisn.top + 0.38, lisnZ + controlZ], [controlX, lisn.top + 0.48, -7.25],
      [controlX, lisn.top + 0.46, -8.58], [controlX, ctrlTop + 0.38, ctrlZ + 1.79]
    ], 1.20, 0x737879);
    const usbColor = 0x455c70;
    const pcCtrlPoint = usbMatingPoint(pc.ctrlUsb);
    const ctrlPoint = usbMatingPoint(ctrlUsb);
    cable("cable-usb-ctrl", "측정 PC ↔ CTRL_1 USB 케이블",
      "측정 PC가 제어 보드에 전원을 공급하고 측정값과 설정을 주고받습니다.", [
        pcCtrlPoint, frontApproach(pcCtrlPoint, 0.60), [-18.82, 1.35, -9.18], [-15.25, 0.43, -9.24],
        [-10.67, 0.40, -10.02], [-5.60, 0.44, -11.22], [-2.25, 0.46, -11.54],
        [ctrlPoint[0] - 0.68, ctrlPoint[1], ctrlPoint[2]], ctrlPoint
      ], 1.28, usbColor);

    const analyzer = instrument({
      wMm: 112, dMm: 67, hMm: 30, bodyColor: 0x2c373e, accentColor: 0x197d71, frontText: "LibreVNA"
    }, -11.7, 11.6);
    const vnaUsb = createUsbSocket(THREE, analyzer, -5.6, 1.2, -1.1, -Math.PI / 2);
    add(analyzer, "librevna", "주파수별 노이즈를 보는 분석기 (LibreVNA)",
      "노이즈가 어느 주파수에서 커지는지 그래프(스펙트럼)로 보여 줍니다.",
      "이 측정의 입력 한도는 −5 dBm(약 0.32 밀리와트)입니다.");
    const pcVnaPoint = usbMatingPoint(pc.vnaUsb);
    const vnaPoint = usbMatingPoint(vnaUsb);
    cable("cable-usb-vna", "측정 PC ↔ LibreVNA USB 케이블",
      "LibreVNA의 주파수별 측정값을 같은 측정 PC로 보냅니다.", [
        pcVnaPoint, frontApproach(pcVnaPoint, 0.57), [-24.25, 1.28, -8.73], [-26.50, 0.43, -7.90],
        [-26.60, 0.43, -4.35], [-26.47, 0.44, 4.72], [-25.30, 0.45, 8.35], [-21.63, 0.43, 10.49],
        [vnaPoint[0] - 0.60, vnaPoint[1], vnaPoint[2]], vnaPoint
      ], 1.28, usbColor);

    const lisnOutput = frontOfSMA(THREE, lisn.rfSocket, [0, 0, 1]);
    const analyzerInput = instrumentPort(analyzer, 1, [3.40, 1.06, 4.0]);
    const analyzerApproach = [
      [-5.35, 0.44, 17.84], [-7.63, 0.60, 17.21], frontApproach(analyzerInput, 0.55), analyzerInput
    ];
    const [outputX] = lisnOutput;

    if (firstConnection) {
      const addAttenuator = (number, inputZ, role, caution) => {
        const part = PARTS.createAttenuator("20 dB");
        const bounds = new THREE.Box3().setFromObject(part, true);
        part.position.set(outputX, -bounds.min.y, inputZ - bounds.min.z);
        add(part, `attenuator-${number}`, `20 dB 동축 감쇠기 ${number}`, role, caution);
        return {
          input: [outputX, part.position.y, inputZ],
          output: [outputX, part.position.y, part.position.z + bounds.max.z]
        };
      };
      const first = addAttenuator(1, 8.30,
        "감쇠 보드(IEC100_Term)의 첫 구간을 동축 감쇠기로 그렸습니다. 신호 전력을 100분의 1로 낮춥니다.",
        "감쇠기가 견딜 수 있는 전력과 순간 신호 크기를 먼저 확인합니다.");
      const second = addAttenuator(2, first.output[2],
        "감쇠 보드(IEC100_Term)의 두 번째 구간입니다. 둘을 이으면 40 dB, 신호 전력은 1만분의 1로 줄어듭니다.");
      cable("cable-rf-in", "측정 보드 → 감쇠기 동축 케이블", "50 Ω 출력에서 첫 번째 감쇠기로 신호를 보냅니다.", [
        lisnOutput, frontApproach(lisnOutput, 0.45), [outputX, first.input[1], first.input[2] - 0.40], first.input
      ], 1.40, colors.black);
      cable("cable-rf-out", "감쇠기 → 분석기 동축 케이블", "감쇠기 두 개를 거친 신호를 분석기 입력으로 보냅니다.", [
        second.output, frontApproach(second.output, 0.46), [1.70, 0.41, 16.0], [-2.45, 0.41, 17.6],
        ...analyzerApproach
      ], 1.40, colors.black);
    } else {
      cable("cable-rf-direct", "50 Ω 직결 동축 케이블",
        "전원선 측정 보드의 나사식 동축 단자(SMA)에서 LibreVNA 입력까지 바로 잇습니다.", [
          lisnOutput, frontApproach(lisnOutput), [1.62, 0.60, 8.8], [-1.60, 0.43, 11.05],
          [-3.48, 0.43, 14.45], ...analyzerApproach
        ], 1.40, colors.black);
    }

    return { group, highlightMap };
  }

  const benchCamera = { pos: [0, 61, 77], target: [0, 3, 0] };
  const rfCamera = { pos: [-2, 35, 50], target: [-4, 1, 8.6] };
  const measurementCamera = { pos: [-10, 44, 46], target: [-11, 3, -2.5] };

  window.GUIDE3D_SCENES.push({
    id: "scene-lisn-safety",
    name: "처음 연결 시 감쇠기 안전 확인 (전원선 40 dB)",
    status: "ready",
    specIds: "L1, L5, S1",
    summary: "전원선 노이즈 측정 보드(LISN) 안에서 순간적으로 큰 신호를 제한합니다. 처음 연결할 때만 20 dB 감쇠기 두 개(합계 40 dB)를 거쳐 분석기(LibreVNA)에 들어갈 신호를 확인합니다.",
    defaultCamera: benchCamera,
    steps: [
      {
        step: 1,
        title: "시험 대상을 끈 채로 바탕 노이즈 측정",
        desc: "직류 전원과 시험 대상을 모두 끕니다. LibreVNA를 켜고 20 dB 감쇠기 두 개(합계 40 dB)를 거친 상태에서 바탕 노이즈를 먼저 기록합니다.",
        highlightIds: ["lisn-board", "cable-rf-in", "attenuator-1", "attenuator-2", "cable-rf-out", "librevna"],
        camera: rfCamera
      },
      {
        step: 2,
        title: "직류 전원을 잇고 전압·전류·온도 확인",
        desc: "직류 전원을 끈 채 +단자와 −단자를 맞춰 연결합니다. 최대 60 V / 2.5 A이며 1월 시험은 24 V로 합니다. 측정 PC에 LibreVNA와 제어 보드(CTRL_1)를 각각 USB로 연결하고 전압·전류·온도 표시를 확인합니다.",
        highlightIds: ["dc-psu", "cable-psu-pos", "cable-psu-neg", "lisn-board", "ctrl-board", "cable-usb-ctrl", "cable-usb-vna", "measurement-pc", "librevna"],
        camera: measurementCamera
      },
      {
        step: 3,
        title: "순간 피크와 분석기 입력 한도 확인",
        desc: "감쇠기 뒤의 LibreVNA 자리에 50 Ω 시험용 부하를 연결합니다. 직류 전원과 시험 대상을 켜고 끌 때의 순간 피크를 별도 계측기로 잽니다. 입력 한도인 −5 dBm보다 충분히 낮으면 전원을 끄고 LibreVNA를 연결합니다. 다시 켜서 입력 피크가 같은 기준을 만족하는지 확인합니다.",
        highlightIds: ["eut-sensor", "crane-control-pc", "cable-eut-pos", "cable-eut-neg", "attenuator-1", "attenuator-2", "cable-rf-out", "librevna"],
        camera: benchCamera
      },
      {
        step: 4,
        title: "안전 확인 뒤 감쇠기를 빼고 직결",
        desc: "입력 피크가 기준을 만족하면 직류 전원과 시험 대상을 끄고 LibreVNA와 감쇠기를 분리합니다. 50 Ω 시험용 부하를 직결하고 켤 때와 끌 때를 포함한 최대 피크가 −5 dBm보다 충분히 낮은지 별도 계측기로 확인합니다. 확인이 끝나면 전원을 끄고 ‘LISN 평소 측정’ 장면대로 연결합니다.",
        highlightIds: ["cable-rf-in", "attenuator-1", "attenuator-2", "cable-rf-out", "librevna"],
        camera: rfCamera
      }
    ],
    build(THREE, PARTS, options) {
      return buildScene(THREE, PARTS, options, true);
    }
  });

  window.GUIDE3D_SCENES.push({
    id: "scene-lisn-normal",
    name: "LISN 센서 단품 시험 (평소 직결 측정)",
    status: "ready",
    specIds: "L1–L6",
    summary: "전원선 노이즈 측정 보드(LISN)의 나사식 동축 단자(SMA)에서 50 Ω 동축 케이블 하나로 분석기(LibreVNA)에 바로 연결합니다. 순간적으로 큰 신호는 보드 안의 보호 회로에서 제한합니다.",
    defaultCamera: benchCamera,
    steps: [
      {
        step: 1,
        title: "시험 대상을 끈 채로 바탕 노이즈 측정",
        desc: "처음 안전 확인을 마친 뒤 직류 전원과 시험 대상을 모두 끄고 50 Ω 동축 직결 상태에서 바탕 노이즈를 기록합니다. 감쇠기에서 40 dB 낮아진 약한 신호는 LibreVNA 자체 잡음에 묻힐 수 있어 평소에는 직결합니다.",
        highlightIds: ["lisn-board", "cable-rf-direct", "librevna"],
        camera: rfCamera
      },
      {
        step: 2,
        title: "시험 대상을 끈 상태에서 코일 설정 선택",
        desc: "시험 대상을 끈 무부하 상태에서 전류가 0.1 A 이하인지 확인합니다. 측정 PC에서 자동차용 5 µH(108 MHz까지) 또는 산업용 50 µH(30 MHz까지)를 고릅니다. 설정을 바꿨으면 전원을 끈 채 1단계 바탕값을 다시 잽니다.",
        highlightIds: ["lisn-board", "ctrl-board", "cable-control", "cable-usb-ctrl", "measurement-pc"],
        camera: measurementCamera
      },
      {
        step: 3,
        title: "시험 대상을 켜고 전압·전류·온도 확인",
        desc: "직류 전원과 시험 대상을 켜고 평소처럼 동작시킵니다. 측정 PC 화면에서 제어 보드가 읽은 전압·전류·온도를 확인합니다.",
        highlightIds: ["dc-psu", "eut-sensor", "crane-control-pc", "cable-eut-pos", "cable-eut-neg", "lisn-board", "ctrl-board", "cable-usb-ctrl", "measurement-pc"],
        camera: benchCamera
      },
      {
        step: 4,
        title: "바탕값과 주파수별 노이즈 비교",
        desc: "같은 연결과 분석기 설정에서 주파수별 노이즈 그래프(스펙트럼)를 1단계 바탕값과 비교합니다. 시험 대상을 켰을 때 노이즈가 커진 주파수를 기록합니다.",
        highlightIds: ["lisn-board", "cable-rf-direct", "librevna", "cable-usb-vna", "measurement-pc"],
        camera: measurementCamera
      },
      {
        step: 5,
        title: "측정 경로를 바꿔 노이즈가 실린 선 찾기",
        desc: "측정 PC에서 공통모드(두 선에 같은 방향으로 흐르는 노이즈), 차동모드(서로 반대 방향), +선, −선을 차례로 고릅니다. 노이즈가 커진 주파수를 각 경로에서 비교해 원인을 좁힙니다.",
        highlightIds: ["measurement-pc", "cable-usb-ctrl", "ctrl-board", "cable-control", "lisn-board", "cable-rf-direct", "librevna", "cable-usb-vna"],
        camera: measurementCamera
      }
    ],
    build(THREE, PARTS, options) {
      return buildScene(THREE, PARTS, options, false);
    }
  });
})();
