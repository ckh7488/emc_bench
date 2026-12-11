(() => {
  'use strict';

  const data = window.WIRING_DATA;
  const byId = (id) => document.getElementById(id);
  const orderedCables = [...data.cables].sort((a, b) => a.id.localeCompare(b.id, 'en', { numeric: true }));
  const cableById = new Map(orderedCables.map((cable) => [cable.id, cable]));
  const cableButtons = new Map();
  const drawingThumb = new Image();
  const cableList = byId('cable-list');
  const hoverName = byId('hover-name');
  const publicMode = byId('public-mode');
  let selected = cableById.get('W3');
  let hoverTarget = null;
  let updateScene = () => {};

  drawingThumb.width = 1188;
  drawingThumb.height = 840;
  byId('svg-link').append(drawingThumb);
  const date = byId('drawing-date');
  date.dateTime = data.meta.created;
  date.textContent = data.meta.created;

  function showHover(target) {
    if (hoverTarget === target) return;
    hoverTarget = target;
    hoverName.textContent = target?.label || `${selected.id} · ${selected.short_name}`;
    for (const [id, button] of cableButtons) {
      button.classList.toggle('is-hovered', id === target?.cableId);
    }
    updateScene();
  }

  function selectCable(id) {
    selected = cableById.get(id);
    const drawing = data.drawings[id];
    const status = byId('selected-status');
    hoverName.textContent = `${id} · ${selected.short_name}`;
    byId('selected-title').textContent = selected.drawing_no;
    status.textContent = drawing ? selected.status_ko : '3D 배치 예시';
    status.dataset.ready = Boolean(drawing);
    const stops = [selected.from.display, selected.via?.display, selected.to.display].filter(Boolean);
    byId('selected-endpoints').textContent = stops.join(stops.length > 2 ? ' → ' : ' ↔ ');
    byId('selected-summary').textContent = selected.summary_ko;
    byId('drawing-length').textContent = drawing
      ? `${selected.length_label} mm · ${data.meta.assumed_length_note}`
      : '배치 예시';
    byId('drawing-content').hidden = !drawing;
    if (drawing) {
      drawingThumb.alt = `${id} A4 가로 조립도`;
      drawingThumb.src = drawing.svg_rel;
      byId('svg-link').href = drawing.svg_rel;
      byId('show-drawing').href = drawing.svg_rel;
      byId('pdf-link').href = drawing.pdf_rel;
      byId('pdf-link').download = `${drawing.drawing_no}.pdf`;
    }
    for (const [buttonId, button] of cableButtons) {
      button.setAttribute('aria-pressed', String(buttonId === id));
    }
    showPinRows([id, ...(selected.members || [])].flatMap((key) => data.drawings[key]?.live_pins || []));
    updateScene();
  }

  for (const cable of orderedCables) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'cable-button';
    button.dataset.cable = cable.id;
    button.title = cable.short_name;
    button.setAttribute('aria-label', `${cable.id} ${cable.short_name}`);
    const mark = document.createElement('span');
    mark.className = 'cable-mark';
    mark.style.setProperty('--cable-color', cable.color_hex);
    mark.setAttribute('aria-hidden', 'true');
    button.append(mark, cable.id);
    button.addEventListener('click', () => selectCable(cable.id));
    cableButtons.set(cable.id, button);
    cableList.append(button);
  }
  selectCable(selected.id);

  function showPinRows(rows) {
    const body = byId('pin-rows');
    body.replaceChildren();
    const matchCount = rows.filter((pin) => pin.matched).length;
    const matchStatus = data.item7.passed ? '통과' : '실패';
    byId('pin-title').textContent = `${selected.id} 핀 대조`;
    byId('pin-result').textContent = `기판 단자와 배선 정의 ${matchCount}/${rows.length}행 일치 · V-check 항목 7 ${matchStatus}`;
    for (const pin of rows) {
      const row = document.createElement('tr');
      const pinNumber = document.createElement('th');
      pinNumber.scope = 'row';
      pinNumber.textContent = pin.leg === selected.id ? pin.pin : `${pin.leg} · ${pin.pin}`;
      row.append(pinNumber);
      for (const side of ['from', 'to']) {
        const cell = document.createElement('td');
        cell.textContent = [pin[`${side}_pin`], pin[`net_${side}_pcb`]].filter(Boolean).join(' · ');
        cell.title = pin[`${side}_label`];
        row.append(cell);
      }
      const wire = document.createElement('td');
      wire.textContent = [pin.desc, pin.color, pin.awg].filter((value) => value && value !== '—').join(' · ');
      row.append(wire);
      body.append(row);
    }
  }
  for (const part of Object.values(data.meta.mpn_verification)) {
    const row = document.createElement('li');
    row.append(`${part.mpn} · ${part.desc} `);
    for (const [label, url] of [['제조사 도면', part.manufacturer_url], ['판매 페이지', part.distributor_url]]) {
      const link = document.createElement('a');
      link.href = url;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.textContent = label;
      row.append(link, ' ');
    }
    byId('part-sources').append(row);
  }

  const THREE = window.THREE;
  const parts = window.GUIDE3D_PARTS;
  const glb = window.GUIDE3D_GLB;
  const host = byId('canvas-host');
  const unitsPerMm = 0.1;
  const toWorld = (mm) => new THREE.Vector3(...mm).multiplyScalar(unitsPerMm);
  const radians = THREE.MathUtils.degToRad;

  function addBox(group, sizeMm, positionMm, color, metalness = 0.12) {
    const size = toWorld(sizeMm);
    const geometry = new THREE.BoxGeometry(size.x, size.y, size.z);
    const material = new THREE.MeshStandardMaterial({ color, roughness: 0.53, metalness });
    const mesh = new THREE.Mesh(geometry, material);
    mesh.position.copy(toWorld(positionMm));
    group.add(mesh);
    return mesh;
  }

  function addCylinder(group, radiusMm, heightMm, positionMm, color, segments) {
    const radius = radiusMm * unitsPerMm;
    const geometry = new THREE.CylinderGeometry(radius, radius, heightMm * unitsPerMm, segments);
    const material = new THREE.MeshStandardMaterial({ color, roughness: 0.46, metalness: 0.45 });
    const mesh = new THREE.Mesh(geometry, material);
    mesh.position.copy(toWorld(positionMm));
    group.add(mesh);
    return mesh;
  }

  function makeInstrument(device) {
    const [width, height, depth] = device.size_mm;
    const group = new THREE.Group();
    const housing = {
      pc: 0x29383f, psu: 0xaab6ba, vna: 0x274b67, ae: 0x324449, bus: 0x3d5752,
    };
    addBox(group, device.size_mm, [0, height / 2, 0], housing[device.kind], device.kind === 'psu' ? 0.46 : 0.18);
    addBox(group, [width - 2, height - 2, 1], [0, height / 2, depth / 2], 0x23343b);
    if (device.kind === 'psu') {
      for (let slot = -4; slot <= 4; slot += 1) {
        addBox(group, [3, 0.4, depth * .56], [slot * 8, height + .1, 0], 0x354449);
      }
      addBox(group, [46, 10, 4], [0, 18, depth / 2], 0x33373a);
    }
    if (device.kind === 'pc') {
      addBox(group, [68, 2.5, 22], [0, height + .4, 0], 0x313e42);
      addBox(group, [12, 2.5, 1], [width * .28, height * .71, depth / 2 + .4], 0x62c8aa);
    }
    if (device.kind === 'vna') {
      addBox(group, [width - 1, 2, depth + 1], [0, height + .25, 0], 0x537fa1);
    }
    return group;
  }

  function makeSensor(device) {
    const [width, height, depth] = device.size_mm;
    const group = new THREE.Group();
    const generic = new THREE.Group();
    const silhouette = new THREE.Group();
    addBox(generic, [width * .82, height, depth * .78], [0, height / 2, 0], 0x82999f);
    addBox(generic, [width * .85, 6, depth * .81], [0, height - 3, 0], 0x3c555d);
    addBox(silhouette, [width * .82, 33, depth * .78], [0, 16.5, 0], 0x789196);
    const sensorRadius = Math.min(width, depth) * .43;
    addCylinder(silhouette, sensorRadius, height - 33, [0, (height + 33) / 2, 0], 0x788c94, 24);
    addCylinder(silhouette, sensorRadius + 1, 30, [0, height * .66, 0], 0x243a41, 24);
    group.add(generic, silhouette);
    publicMode.addEventListener('change', applyMode);
    function applyMode() {
      generic.visible = publicMode.checked;
      silhouette.visible = !publicMode.checked;
      updateScene();
    }
    applyMode();
    return group;
  }

  function makePlug(port) {
    const group = new THREE.Group();
    let leadLength = 4;
    switch (port.style) {
      case 'idc_16':
        addBox(group, [9, 9, 27], [0, -8.1, 0], 0x17272b);
        addBox(group, [7.4, 5.4, 24.8], [0, -1.1, 0], 0x30494c);
        addBox(group, [1.4, 2, 6], [-4.1, 0.7, 0], 0x79c8b5);
        leadLength = 0;
        break;
      case 'usb_c':
        addBox(group, [8.5, 2.8, 4], [0, 0, 0], 0xbac7cd, .65);
        addBox(group, [9.4, 4.6, 8], [0, 0, 4.5], 0x2c4b5e);
        leadLength = 8;
        break;
      case 'rj45':
        addBox(group, [15, 11, 11], [0, 0, -4.5], 0xa1b1b8, .52);
        addBox(group, [11.5, 7.8, 11], [0, 0, 4.4], 0x4f80a3);
        addBox(group, [5, 1.5, 6], [0, 4, 6], 0x8dc4e0);
        leadLength = 9;
        break;
      case 'sma': {
        const seat = addCylinder(group, 3.5, 6, [0, 0, -2.6], 0xb5a06a, 12);
        const collar = addCylinder(group, 4, 6.5, [0, 0, 2.4], 0xd1ae60, 6);
        seat.rotation.x = collar.rotation.x = Math.PI / 2;
        leadLength = 5;
        break;
      }
      case 'power_term':
        addBox(group, [12, 5, 5], [0, -1.5, 0], 0x3c4142);
        addCylinder(group, 2.9, 7, [-3.8, .6, 0], 0xcd634a, 12);
        addCylinder(group, 2.9, 7, [3.8, .6, 0], 0x292e30, 12);
        leadLength = 0;
        break;
      case 'two_wire':
        addBox(group, [10, 7, 6], [0, -.5, 1.8], 0x528168);
        addBox(group, [1, 1, 5], [0, 3, 2], 0xa8bba8);
        break;
    }
    group.position.copy(toWorld(port.point_mm));
    group.rotation.y = radians(port.heading_deg);
    const lead = new THREE.Vector3(0, 0, leadLength * unitsPerMm);
    lead.applyAxisAngle(new THREE.Vector3(0, 1, 0), group.rotation.y).add(group.position);
    return { group, lead };
  }

  async function buildScene() {
    const loading = byId('scene-loading');
    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'low-power' });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.35));
    renderer.outputEncoding = THREE.sRGBEncoding;
    const canvas = renderer.domElement;
    canvas.setAttribute('aria-hidden', 'true');
    host.prepend(canvas);
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x172e33);
    const camera = new THREE.PerspectiveCamera(42, 1, .5, 500);
    const controls = new THREE.OrbitControls(camera, canvas);
    controls.enableDamping = false;
    controls.minDistance = 12;
    controls.maxDistance = 260;
    controls.maxPolarAngle = Math.PI * .49;

    scene.add(new THREE.HemisphereLight(0xeaf6ff, 0x596d6c, 1.65));
    const sun = new THREE.DirectionalLight(0xfff3dc, 1.4);
    sun.position.set(-25, 55, 26);
    scene.add(sun);
    const fill = new THREE.DirectionalLight(0xbce8f3, .6);
    fill.position.set(33, 27, -28);
    scene.add(fill);

    const bench = data.bench;
    const boardDevices = Object.values(bench.devices).filter((device) => device.kind === 'glb');
    const [plateWidth, plateDepth] = bench.plate_mm;
    const boardGroup = await glb.buildMultiBoard(THREE, parts, {
      id: 'wiring',
      plateWMm: plateWidth,
      plateDMm: plateDepth,
      boards: boardDevices.map((device) => ({
        glbId: device.glb_id, widthMm: device.size_mm[0], heightMm: device.size_mm[2],
        standoffMm: bench.standoff_mm, offsetXMm: device.pos_mm[0], offsetZMm: device.pos_mm[2],
      })),
    });
    boardGroup.group.children.filter((child) => child.name.startsWith('kicad-board-')).forEach((child, index) => {
      child.rotation.y = radians(boardDevices[index].rot_y_deg);
      child.position.y = boardDevices[index].pos_mm[1] * unitsPerMm;
    });
    scene.add(boardGroup.group);

    const pickTargets = [];
    const hiddenMaterial = new THREE.MeshBasicMaterial({ visible: false });
    for (const device of Object.values(bench.devices)) {
      if (device.kind !== 'glb') {
        const model = device.kind === 'sensor' ? makeSensor(device) : makeInstrument(device);
        model.position.copy(toWorld(device.pos_mm));
        model.rotation.y = radians(device.rot_y_deg);
        scene.add(model);
      }
      const size = toWorld(device.size_mm);
      const deviceHit = new THREE.Mesh(new THREE.BoxGeometry(size.x, size.y, size.z), hiddenMaterial);
      const boardLift = device.kind === 'glb' ? bench.standoff_mm * unitsPerMm : 0;
      deviceHit.position.copy(toWorld(device.pos_mm)).y += size.y / 2 + boardLift;
      deviceHit.rotation.y = radians(device.rot_y_deg);
      deviceHit.userData.target = { label: device.short_name };
      deviceHit.updateMatrixWorld(true);
      pickTargets.push(deviceHit);
    }

    const cableViews = new Map();
    for (const cable of orderedCables) {
      const group = new THREE.Group();
      const color = new THREE.Color(cable.color_hex);
      const wireMaterial = new THREE.MeshStandardMaterial({ color, roughness: .55 });
      const target = { cableId: cable.id, label: `${cable.id} · ${cable.short_name}` };
      const picks = [];
      for (const segment of cable.render_segments) {
        const start = makePlug(segment.start);
        const end = makePlug(segment.end);
        group.add(start.group, end.group);
        const points = [start.lead, ...segment.waypoints_mm.map(toWorld), end.lead];
        const curve = new THREE.CatmullRomCurve3(points, false, 'centripetal');
        const segments = Math.max(20, points.length * 10);
        const radius = cable.tube_radius_mm * unitsPerMm;
        group.add(new THREE.Mesh(new THREE.TubeGeometry(curve, segments, radius, 9, false), wireMaterial));
        const hitTube = new THREE.Mesh(new THREE.TubeGeometry(curve, segments, radius + .28, 7, false), hiddenMaterial);
        for (const mesh of [hitTube, ...start.group.children, ...end.group.children]) {
          mesh.userData.target = target;
          picks.push(mesh);
        }
        hitTube.updateMatrixWorld(true);
      }
      group.name = cable.id;
      scene.add(group);
      cableViews.set(cable.id, { cable, group, color, wireMaterial, picks });
    }
    scene.updateMatrixWorld(true);

    const aim = new THREE.Vector3(0, 4, 0);
    const eye = new THREE.Vector3(.07, .91, 1).normalize();
    const cameraRight = new THREE.Vector3(0, 1, 0).cross(eye).normalize();
    const cameraUp = new THREE.Vector3().crossVectors(eye, cameraRight);
    const sceneBounds = new THREE.Box3(new THREE.Vector3(-plateWidth * .051, -.8, -plateDepth * .052),
      new THREE.Vector3(plateWidth * .051, 8, plateDepth * .052));
    const corners = [];
    for (const x of [sceneBounds.min.x, sceneBounds.max.x]) {
      for (const z of [sceneBounds.min.z, sceneBounds.max.z]) {
        corners.push(new THREE.Vector3(x, 0, z));
      }
    }
    const sensor = bench.devices.SENSOR;
    for (const x of [-sensor.size_mm[0] / 2, sensor.size_mm[0] / 2]) {
      corners.push(toWorld([sensor.pos_mm[0] + x, sensor.size_mm[1], sensor.pos_mm[2]]));
    }

    function resetCamera() {
      const halfVertical = Math.tan(radians(camera.fov / 2));
      const halfHorizontal = halfVertical * camera.aspect;
      const distance = Math.max(...corners.map((corner) => {
        const relative = corner.clone().sub(aim);
        const framing = 1.075 * Math.max(Math.abs(relative.dot(cameraRight)) / halfHorizontal,
          Math.abs(relative.dot(cameraUp)) / halfVertical);
        return relative.dot(eye) + framing;
      }));
      camera.position.copy(aim).addScaledVector(eye, distance);
      controls.target.copy(aim);
      controls.update();
      render();
    }

    const render = () => renderer.render(scene, camera);
    controls.addEventListener('change', render);
    byId('reset-camera').addEventListener('click', resetCamera);

    let visibleCablePicks = [];
    updateScene = () => {
      const alternative = cableById.get('W10');
      const showAlternative = selected.id.startsWith(alternative.id);
      visibleCablePicks = [];
      for (const { cable, group, color, wireMaterial, picks } of cableViews.values()) {
        group.visible = cable.id !== alternative.id || showAlternative;
        if (cable.id === alternative.alternative_to && showAlternative) group.visible = false;
        const isHovered = cable.id === hoverTarget?.cableId;
        const isSelected = cable.id === selected.id || selected.members?.includes(cable.id);
        wireMaterial.color.copy(color);
        if (isSelected) wireMaterial.color.lerp(new THREE.Color(0x88edcc), .55);
        if (isHovered) wireMaterial.color.lerp(new THREE.Color(0xf4da96), .55);
        wireMaterial.emissive.copy(wireMaterial.color);
        wireMaterial.emissiveIntensity = isHovered ? .52 : isSelected ? .26 : 0;
        if (group.visible) visibleCablePicks.push(...picks);
      }
      render();
    };

    const ray = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    function hitTest(event) {
      const rect = canvas.getBoundingClientRect();
      pointer.set((event.clientX - rect.left) / rect.width * 2 - 1,
        1 - (event.clientY - rect.top) / rect.height * 2);
      ray.setFromCamera(pointer, camera);
      const cableHit = ray.intersectObjects(visibleCablePicks, false)[0];
      if (cableHit) return cableHit.object.userData.target;
      return ray.intersectObjects(pickTargets, false)[0]?.object.userData.target || null;
    }

    let pressed = null;
    canvas.addEventListener('pointerdown', (event) => {
      if (event.isPrimary && event.button === 0) pressed = [event.clientX, event.clientY];
    });
    canvas.addEventListener('pointermove', (event) => {
      if (pressed) return;
      const target = hitTest(event);
      canvas.style.cursor = target?.cableId ? 'pointer' : 'grab';
      showHover(target);
    });
    canvas.addEventListener('pointerup', (event) => {
      const tap = pressed && Math.hypot(event.clientX - pressed[0], event.clientY - pressed[1]) < 5;
      pressed = null;
      if (!tap) return;
      const target = hitTest(event);
      if (target?.cableId) selectCable(target.cableId);
    });
    canvas.addEventListener('pointerleave', () => showHover(null));
    canvas.addEventListener('pointercancel', () => { pressed = null; });

    function resize() {
      renderer.setSize(host.clientWidth, host.clientHeight, false);
      camera.aspect = host.clientWidth / host.clientHeight;
      camera.updateProjectionMatrix();
      resetCamera();
    }
    new ResizeObserver(resize).observe(host);
    resize();
    updateScene();
    loading.hidden = true;
    host.dataset.ready = 'true';
  }

  buildScene().catch((error) => {
    byId('scene-loading').textContent = '3D 모델을 열 수 없습니다. 아래에서 케이블과 도면을 선택할 수 있습니다.';
    host.dataset.ready = 'false';
    console.error(error);
  });
})();
