// Data-driven sets for director.js: an interior shell + furniture placement, and an outdoor strip.
// Everything comes from the bundled CC0 kits (Kenney Furniture Kit, KayKit Furniture Bits), so a new
// topic only needs a palette and a prop list — no new assets.
export async function makeSets({ THREE, SR, scene, FY }) {
  const { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js');
  const GL = new GLTFLoader(), CACHE = {}, KS = {};
  const load = src => (CACHE[src] ||= GL.loadAsync(src));
  const kitScale = async kit => {
    if (KS[kit]) return KS[kit];
    const ref = kit === 'kenney' ? 'kenney/desk.glb' : 'kaykit/table_medium.gltf';
    const g = await load('./assets/props/' + ref); const b = new THREE.Box3().setFromObject(g.scene);
    return (KS[kit] = (kit === 'kaykit' ? 0.62 : 0.66) / (b.max.y - b.min.y));
  };
  // put(kit, name, x, z, ry, {k, y, cast}): the same conventions the office set uses
  const put = async (kit, name, x, z, ry = 0, o = {}, parent = scene) => {
    const src = `./assets/props/${kit}/${name}.${kit === 'kenney' ? 'glb' : 'gltf'}`;
    const g = await load(src); const k = (await kitScale(kit)) * (o.k || 1);
    const obj = g.scene.clone(true);
    obj.traverse(m => { if (!m.isMesh) return; const s0 = m.material; m.material = new THREE.MeshStandardMaterial({ color: s0.color ? s0.color.clone() : new THREE.Color('#fff'), map: s0.map || null, roughness: Math.max(0.45, s0.roughness ?? 0.7), metalness: Math.min(0.2, s0.metalness ?? 0) });
      m.castShadow = true; m.receiveShadow = true; });
    obj.name = name; obj.scale.setScalar(k); obj.rotation.y = ry;
    obj.position.set(x, o.y ?? FY, z);
    parent.add(obj);
    return obj;
  };

  // ---------- semantic furnishing: a story says what a place is, not which file to load ----------
  // furnished rooms reuse the kits, so a new topic only picks palette + a few nouns.
  const ITEMS = {
    couch: ['kaykit', 'couch_pillows', { k: 1.0 }], couch_plain: ['kaykit', 'couch', { k: 1.0 }],
    armchair: ['kaykit', 'armchair_pillows', { k: 1.0 }], chair: ['kaykit', 'chair_A', { k: 1.0 }],
    stool: ['kaykit', 'chair_stool', { k: 1.0 }], table: ['kaykit', 'table_medium', { k: 1.0 }],
    table_long: ['kaykit', 'table_medium_long', { k: 1.0 }], table_low: ['kaykit', 'table_low', { k: 1.0 }],
    table_small: ['kaykit', 'table_small', { k: 1.0 }], side_table: ['kenney', 'sideTable', {}],
    shelf: ['kaykit', 'shelf_B_large', { k: 1.0 }], shelf_decor: ['kaykit', 'shelf_B_large_decorated', { k: 1.0 }],
    shelf_small: ['kaykit', 'shelf_A_small', { k: 1.0 }], cabinet: ['kaykit', 'cabinet_medium_decorated', { k: 1.0 }],
    cabinet_small: ['kaykit', 'cabinet_small_decorated', { k: 1.0 }], rug: ['kaykit', 'rug_rectangle_A', { k: 1.0, flat: true }],
    rug_round: ['kaykit', 'rug_oval_A', { k: 1.0, flat: true }], rug_soft: ['kenney', 'rugRectangle', { k: 1.0, flat: true }],
    plant: ['kenney', 'pottedPlant', { k: 1.5 }], plant_small: ['kenney', 'plantSmall2', { k: 1.5 }],
    cactus: ['kaykit', 'cactus_medium_A', { k: 1.0 }], cactus_small: ['kaykit', 'cactus_small_A', { k: 1.0 }],
    lamp_floor: ['kenney', 'lampRoundFloor', {}], lamp_table: ['kenney', 'lampRoundTable', {}],
    tv: ['kenney', 'televisionModern', {}], tv_cab: ['kenney', 'cabinetTelevision', {}],
    desk: ['kenney', 'desk', {}], screen: ['kenney', 'computerScreen', {}], keyboard: ['kenney', 'computerKeyboard', {}],
    books: ['kenney', 'books', {}], bookcase: ['kenney', 'bookcaseOpen', {}], picture: ['kaykit', 'pictureframe_medium', { k: 1.0 }],
    mirror: ['kenney', 'bathroomMirror', {}], fridge: ['kenney', 'kitchenFridge', {}], stove: ['kenney', 'kitchenStove', {}],
    counter: ['kenney', 'kitchenBar', {}], toaster: ['kenney', 'toaster', {}], blender: ['kenney', 'kitchenBlender', {}],
    microwave: ['kenney', 'kitchenMicrowave', {}], sink: ['kenney', 'kitchenSink', {}], bed: ['kenney', 'bedDouble', {}],
    bench: ['kenney', 'bench', {}], coat_rack: ['kenney', 'coatRackStanding', {}], box: ['kenney', 'cardboardBoxClosed', {}],
    speaker: ['kenney', 'speaker', {}], ceiling_lamp: ['kenney', 'lampSquareCeiling', {}], wall_lamp: ['kenney', 'lampWall', {}],
  };
  // put one semantic item: furnish = [[noun, x, z, ry?, {k,y}?], ...]
  const furnishOne = async (f, group) => {
    const [noun, x = 0, z = -18, ry = 0, o = {}] = f;
    const it = ITEMS[noun];
    if (!it) { console.warn('unknown furnishing', noun); return null; }
    const [kit, name, base] = it;
    return put(kit, name, +x, +z, +ry || 0, { k: (base.k ?? 1) * (o.k ?? 1), y: o.y ?? (base.flat ? FY + 0.012 : undefined) }, group);
  };

  const cache = new Map();

  const mat = (c, o = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: o.r ?? 0.75, metalness: 0 });
  const box = (g, w, h, d, c, x, y, z, o = {}) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), o.mat || mat(c, o));
    m.position.set(x, y, z); m.castShadow = !!o.cast; m.receiveShadow = true; g.add(m); return m;
  };
  // floor texture: planks or tiles, tinted by the palette
  const floorTex = (c1, c2, planks) => {
    const cv = document.createElement('canvas'); cv.width = cv.height = 256;
    const g = cv.getContext('2d'); g.fillStyle = c1; g.fillRect(0, 0, 256, 256);
    g.fillStyle = c2;
    if (planks) for (let i = 0; i < 8; i++) { g.fillRect(0, i * 32, 256, 30); g.fillStyle = i % 2 ? c1 : c2; }
    else for (let x = 0; x < 256; x += 64) for (let y = 0; y < 256; y += 64) { if ((x + y) % 128) g.fillRect(x, y, 64, 64); }
    g.strokeStyle = 'rgba(0,0,0,0.08)'; g.lineWidth = 2;
    for (let i = 0; i <= 256; i += planks ? 32 : 64) { g.beginPath(); g.moveTo(0, i); g.lineTo(256, i); g.stroke(); if (!planks) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 256); g.stroke(); } }
    const t = new THREE.CanvasTexture(cv); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; return t;
  };

  // interior: floor, back + side walls, ceiling, skirting, strip lights, optional sun shafts and wall decor
  function interior(spec) {
    const g = new THREE.Group();
    const { w = 18, zb = -26, zf = -11, h = 4.2, wall = '#5f9a8c', side = '#c9a77c', floor = ['#b98552', '#a8754a'], planks = true,
      decor = 'board', sun = true } = spec;
    const zc = (zb + zf) / 2;
    const ft = floorTex(floor[0], floor[1], planks); ft.repeat.set(w / 3, (zf - zb) / 3);
    box(g, w, 0.1, zf - zb, '#fff', 0, FY - 0.05, zc, { mat: new THREE.MeshStandardMaterial({ map: ft, roughness: 0.5 }) });
    box(g, w, h, 0.2, wall, 0, FY + h / 2, zb);
    for (const sx of [-1, 1]) box(g, 0.2, h, zf - zb, side, sx * w / 2, FY + h / 2, zc);
    box(g, w, 0.1, zf - zb, '#fbf8f2', 0, FY + h + 0.05, zc,
      { mat: new THREE.MeshStandardMaterial({ color: '#fbf8f2', roughness: 0.9, metalness: 0, emissive: new THREE.Color('#f6efe4'), emissiveIntensity: 0.75 }) });
    box(g, w, 0.18, 0.06, '#8a6a4a', 0, FY + 0.09, zb + 0.12);
    // ceiling strips: unlit, so they read as the room's light source and lift the ceiling
    for (const x of [-w / 3, 0, w / 3]) box(g, 2.6, 0.06, 0.4, '#ffffff', x, FY + h - 0.05, zc + 1, { mat: new THREE.MeshBasicMaterial({ color: new THREE.Color(1.6, 1.6, 1.5) }) });
    // a soft fill from above: one interior shot should never be lit from one side only
    const fill = new THREE.PointLight('#fff0d8', 2.4, 26, 1.4); fill.position.set(0, FY + h - 0.5, zc + 1); g.add(fill)
    // a window with a sky-fill: gives an interior a light side and a readable outdoors
    if (spec.window !== false) {
      const wx = spec.windowX ?? -w / 4, ww = 3.0, wh = 1.9;
      const pane = new THREE.Mesh(new THREE.PlaneGeometry(ww, wh), new THREE.MeshBasicMaterial({ color: new THREE.Color(spec.sky ?? '#cfe6f8') }));
      pane.position.set(wx, FY + 2.2, zb + 0.11); g.add(pane);
      for (const [dw, dh, px, py] of [[ww + 0.16, 0.1, 0, wh / 2 + 0.03], [ww + 0.16, 0.1, 0, -wh / 2 - 0.03], [0.1, wh, -ww / 2 - 0.03, 0], [0.1, wh, ww / 2 + 0.03, 0], [0.07, wh, 0, 0]]) {
        const bar = new THREE.Mesh(new THREE.BoxGeometry(dw, dh, 0.08), mat('#f4f1ea')); bar.position.set(wx + px, FY + 2.2 + py, zb + 0.13); g.add(bar);
      }
    }
    // wall decor: a whiteboard with three coloured strokes (reads as "plan / chart" at any size) or a poster
    if (decor === 'board') {
      const bc = document.createElement('canvas'); bc.width = 512; bc.height = 288;
      const b = bc.getContext('2d'); b.fillStyle = '#fbfbf8'; b.fillRect(0, 0, 512, 288);
      b.strokeStyle = '#c9c9c2'; b.lineWidth = 8; b.strokeRect(4, 4, 504, 280);
      [['#d0503c', 0.34], ['#3d7be0', 0.55], ['#2fa36b', 0.72]].forEach(([c, y], i) => { b.strokeStyle = c; b.lineWidth = 9; b.beginPath(); b.moveTo(60 + i * 30, 288 * y); b.lineTo(300 + i * 60, 288 * y); b.stroke(); });
      const t = new THREE.CanvasTexture(bc); t.colorSpace = THREE.SRGBColorSpace;
      const board = new THREE.Mesh(new THREE.PlaneGeometry(3.4, 1.9), new THREE.MeshBasicMaterial({ map: t }));
      board.position.set(0.2, FY + 2.5, zb + 0.12); g.add(board);
      const clock = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.34, 0.06, 28), mat('#ffffff'));
      clock.rotation.x = Math.PI / 2; clock.position.set(5.4, FY + 2.9, zb + 0.15); g.add(clock);
      const rim = new THREE.Mesh(new THREE.TorusGeometry(0.34, 0.035, 8, 28), mat('#2a1612')); rim.position.copy(clock.position); g.add(rim);
    }
    if (decor === 'poster') {   // a framed print: two colour blocks, reads as "art" at any size
      const pc = document.createElement('canvas'); pc.width = 256; pc.height = 340;
      const q = pc.getContext('2d'); q.fillStyle = spec.poster?.[0] ?? '#f2c46b'; q.fillRect(0, 0, 256, 340);
      q.fillStyle = spec.poster?.[1] ?? '#2f6f7f'; q.beginPath(); q.arc(128, 150, 74, 0, 7); q.fill();
      q.fillStyle = spec.poster?.[2] ?? '#e0554a'; q.fillRect(40, 250, 176, 18);
      const t = new THREE.CanvasTexture(pc); t.colorSpace = THREE.SRGBColorSpace;
      // wall plate (lit) + printed plane (unlit) so a poster also catches the key light
      const plate = new THREE.Mesh(new THREE.BoxGeometry(1.42, 1.84, 0.05), mat('#f7f3ea')); plate.position.set(spec.posterX ?? 4.2, FY + 2.5, zb + 0.10); plate.castShadow = true; g.add(plate);
      const fr = new THREE.Mesh(new THREE.PlaneGeometry(1.3, 1.72), new THREE.MeshBasicMaterial({ map: t }));
      fr.position.set(spec.posterX ?? 4.2, FY + 2.5, zb + 0.14); g.add(fr);
    }
    // sun shaft + floor patch, warm, additive
    if (sun) {
      const grad = (() => { const c = document.createElement('canvas'); c.width = 4; c.height = 256; const x = c.getContext('2d');
        const gr = x.createLinearGradient(0, 0, 0, 256); gr.addColorStop(0, 'rgba(255,236,200,0.5)'); gr.addColorStop(0.6, 'rgba(255,226,180,0.18)'); gr.addColorStop(1, 'rgba(255,220,170,0)');
        x.fillStyle = gr; x.fillRect(0, 0, 4, 256); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
      const m = new THREE.MeshBasicMaterial({ map: grad, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
      for (const x of [-w / 3, w / 6]) {
        const geo = new THREE.BufferGeometry();
        geo.setAttribute('position', new THREE.Float32BufferAttribute([x - 1.1, FY + 3.2, zb + 0.3, x + 1.1, FY + 3.2, zb + 0.3, x + 1.6, FY + 0.02, zb + 6.2, x - 1.6, FY + 0.02, zb + 6.2], 3));
        geo.setIndex([0, 1, 2, 0, 2, 3]); geo.computeVertexNormals();
        const q = new THREE.Mesh(geo, m); q.renderOrder = 2; g.add(q);
      }
    }
    return { group: g, spec };
  }

  // outdoor strip: ground, sky band, a few trees/rocks from the kits, a distant horizon row
  function outdoor(spec) {
    const g = new THREE.Group();
    const { ground = '#8fae5a', horizon = '#cfe3f2', props = [], road = null, wall = null } = spec;
    const gm = new THREE.Mesh(new THREE.PlaneGeometry(160, 200, 1, 1), mat(ground, { r: 0.95 }));
    gm.rotation.x = -Math.PI / 2; gm.position.set(0, FY - 0.02, -40); gm.receiveShadow = true; g.add(gm);
    const sky = new THREE.Mesh(new THREE.PlaneGeometry(400, 220), new THREE.MeshBasicMaterial({ color: horizon, fog: false }));
    sky.position.set(0, 60, -150); g.add(sky);
    if (road) {   // a darker strip where the camera sits, so the ground reads as ground
      const rm = new THREE.Mesh(new THREE.PlaneGeometry(160, 10, 1, 1), mat(road, { r: 0.95 }));
      rm.rotation.x = -Math.PI / 2; rm.position.set(0, FY - 0.01, -9); rm.receiveShadow = true; g.add(rm);
    }
    if (wall) {   // a low back wall / fence line: keeps a wide shot from floating in a void
      const wm = new THREE.Mesh(new THREE.BoxGeometry(80, 1.1, 0.3), mat(wall, { r: 0.9 }));
      wm.position.set(0, FY + 0.55, -42); wm.receiveShadow = true; g.add(wm);
    }
    return { group: g, spec, props };
  }

  const scenery = (spec, item, g) => {
    // simple, kit-free scenery built from primitives so any palette works.
    // a plan writes scenery as ["tree", x, z, scale]; objects with the same names work too
    const k = Array.isArray(item) ? { kind: item[0], x: item[1], z: item[2], s: item[3] } : item;
    const { kind, x = 0, z = 0, s = 1 } = k;
    if (!kind) return;
    if (kind === 'tree') {
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.12 * s, 0.16 * s, 1.6 * s, 8), mat('#6b4a2f')); trunk.position.set(x, FY + 0.8 * s, z); trunk.castShadow = true; g.add(trunk);
      const crown = new THREE.Mesh(new THREE.SphereGeometry(0.85 * s, 12, 10), SR.toon('#3f7a44', { rim: 0.4 })); crown.position.set(x, FY + 2.1 * s, z); crown.castShadow = true; g.add(crown);
    } else if (kind === 'rock') {
      const r = new THREE.Mesh(new THREE.DodecahedronGeometry(0.5 * s), SR.toon(scenery.rockCol || '#8d8d88', { rim: 0.3 })); r.position.set(x, FY + 0.25 * s, z); r.scale.y = 0.7; r.castShadow = true; g.add(r);
    } else if (kind === 'bush') {
      const b = new THREE.Mesh(new THREE.SphereGeometry(0.52 * s, 9, 7), SR.toon('#3d7a3a', { rim: 0.12 }));
      b.position.set(x, FY + 0.3 * s, z); b.scale.set(1.25, 0.62, 1.05); b.castShadow = true; g.add(b);
    } else if (kind === 'postbox') {
      const box = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.5, 0.3), mat('#c0392b')); box.position.set(x, FY + 0.95, z); box.castShadow = true; g.add(box);
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.06, 0.7, 8), mat('#4a4640')); post.position.set(x, FY + 0.35, z); post.castShadow = true; g.add(post);
    } else if (kind === 'pole') {
      const p = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.07, 2.6, 6), mat('#5a5a5f')); p.position.set(x, FY + 1.3, z); g.add(p);
      const arm = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.07, 0.07), mat('#5a5a5f')); arm.position.set(x, FY + 2.5, z); g.add(arm);
    }
  };

  return {
    // build (or reuse) the set group for a scene spec
    async build(spec) {
      const key = JSON.stringify(spec);
      if (cache.has(key)) return cache.get(key);
      const built = spec.kind === 'outdoor' ? outdoor(spec) : interior(spec);
      scene.add(built.group);
      // furniture / props from the bundled kits
      // everything a set owns lives in its group, so hiding the group hides the set
      for (const f of spec.furnish || []) await furnishOne(f, built.group);
      for (const p of spec.props || []) {
        const [kit, name, x, z, ry = 0, o = {}] = p;
        if (kindIs(kit)) await put(kit, name, Number(x) || 0, Number(z) || 0, Number(ry) || 0, o || {}, built.group);
      }
      for (const k of spec.scenery || []) scenery(spec, k, built.group);
      cache.set(key, built);
      return built;
    },
    groupOf(built) { return built.group; },
  };
}

// only the bundled kits are addressable from a plan
function kindIs(kit) { return kit === 'kenney' || kit === 'kaykit'; }
