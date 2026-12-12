// Director: turns a scene plan (JSON) into rendered frames — any topic, not just the office.
// A plan is written per video: sets, cast, camera moves and captions, with timings taken from the
// narration clips. Nothing here is office-specific; the office film is just one plan.
//
// Plan shape (see ../plans/README.md and ../plans/reply-all.plan.json):
// {
//   "title": "...", "fps": 30, "size": [1080, 1920],
//   "timeline": "film/lines-en.json",            // optional: line starts/ends written by timeline.py
//   "sets": { "office": {kind:"interior", ...}, "street": {kind:"outdoor", ...} },
//   "cast": [{ "id":"r", "look":"vest", "scale":0.8 }, ...],
//   "shots": [{ "t0":0, "t1":9.3, "set":"office", "camera":{...}, "actors":[...], "cards":[...], "caption":true }]
// }
let dofOnReset = null;

export async function runPlan(C, plan) {
  dofOnReset = C.dof ? () => C.dof(0, 0) : null;   // resetScene() clears main's dofOn; the director keeps its own
  const { THREE, SR, Q, scene, post, camera, renderer, U, WW, HH, look, dof, sun, hemi, setLook, resetScene, V, clamp, eio, lerp, base, O } = C;
  const { build } = C.sets;
  const face = C.face, idle = C.idle, place = C.place, arm = C.arm, Lw = C.Lw, dirW = C.dirW, headC0 = C.headC;
  const FY = C.FY;
  // a character without its head node would report a local-space point, which silently throws the
  // camera. Ask for the world position of the root instead, and never trust a bone that is missing.
  const headC = (ch) => {
    const p = ch && ch.head ? headC0(ch) : null;
    if (!p || !Number.isFinite(p.z) || Math.abs(p.x) + Math.abs(p.z) > 60) {
      const v = new THREE.Vector3();
      (ch && ch.root ? ch.root : scene).getWorldPosition(v);
      v.y += 1.4;
      return v;
    }
    return p;
  };

  // ---------- captions: from the plan's timeline (word-level), else from the words file ----------
  const lines = plan.timeline ? await fetch(`./${plan.timeline}`).then(r => r.ok ? r.json() : []).catch(() => []) : [];
  const words = plan.words ? await fetch(`./${plan.words}`).then(r => r.ok ? r.json() : []).catch(() => []) : [];
  const CAP = words.length ? words : lines.flatMap(l => (l.words || []));
  const T0 = lines.length ? lines[0].start : 0;
  const TEND = lines.length ? lines[lines.length - 1].end + 0.5 : Math.max(...plan.shots.map(s => s.t1)) + 0.5;

  // ---------- cast: every character uses the same rig, so faces, ink and noodle limbs match ----------
  const LOOKS = {
    hoodie: { jacket: '#3d5a9c', jacket2: '#2d4478', details: ['hoodie'], hat: 'cap', hatCol: '#e43a2a', capBack: true },
    vest: { jacket: '#2f3542', jacket2: '#1f2430', pattern: ['vest', '#252a35'], details: ['tie', 'vestBtn', 'hanky'], tieCol: '#c8352f', hankyCol: '#f2cf2c' },
    boss: { jacket: '#232733', jacket2: '#151823', pattern: ['vest', '#1b1e28'], details: ['tie', 'vestBtn', 'hanky'], tieCol: '#e0b23a', hankyCol: '#f4f0e6' },
    polo: { jacket: '#2fa36b', jacket2: '#23805a', details: ['polo'], collarCol: '#ffffff', logoCol: '#f2cf2c' },
    orange: { jacket: '#ee7a10', jacket2: '#b85a08', style: 'tunic', details: ['buttons'], btn: '#6a3208', pattern: ['plaid', '#c95f06'], hat: 'cap', hatCol: '#e43a2a' },
    yellow: { jacket: '#f2cf2c', jacket2: '#c9a516', style: 'tunic', details: ['collar'], collarCol: '#ee5d9f', pattern: ['dots', '#f39ac2'] },
    leader: { jacket: '#8a5634', jacket2: '#5e3a22', style: 'tunic', civil: true, details: ['buttons', 'belt'], btn: '#f1e3c4', beltCol: '#3a2416', pattern: ['pinstripe', '#c08a5a'], hat: 'nonla', moust: true },
    teal: { jacket: '#2fb3a6', jacket2: '#1f8379', details: ['buttons', 'belt'], pattern: ['dots', '#d8fff6'] },
    // neutral everyperson: grey tee, nothing to read into — good for a narrator or a group
    plain: { jacket: '#8e9aa8', jacket2: '#6f7b89', style: 'tunic', details: ['collar'], collarCol: '#e8edf2' },
    red: { jacket: '#d94b3f', jacket2: '#a93429', details: ['buttons'], pattern: ['plaid', '#b83a30'] },
    green: { jacket: '#3f9e57', jacket2: '#2c7740', style: 'tunic', details: ['collar'], collarCol: '#f1f6ee' },
    navy: { jacket: '#31456b', jacket2: '#22304d', details: ['buttons', 'belt'], beltCol: '#151d2e' },
    plum: { jacket: '#7b4a8f', jacket2: '#5b3469', style: 'tunic', details: ['buttons'], pattern: ['dots', '#a97fbc'] },
    tan: { jacket: '#c79a63', jacket2: '#a37b48', style: 'tunic', details: ['collar'], collarCol: '#fdf6ea' },
  };
  const CAST = new Map();
  (plan.cast || []).forEach((c, i) => {
    if (typeof c.look === 'string' && !LOOKS[c.look]) console.warn(`plan: unknown look "${c.look}" (cast ${c.id}) — expected one of ${Object.keys(LOOKS).join(', ')}`);
    const look = typeof c.look === 'string' ? LOOKS[c.look] || LOOKS.plain : c.look || LOOKS.plain;
    const ch = SR.build({ ...base, ...look });
    ch.root.scale.setScalar(c.scale ?? 0.8); ch.root.rotation.order = 'YXZ'; ch.phase = i * 0.37;
    face(ch, 'calm'); scene.add(ch.root);
    CAST.set(c.id, { ch, cfg: c });
  });

  // ---------- 2D layer ----------
  const out2 = document.createElement('canvas'); out2.width = WW; out2.height = HH;
  const og = out2.getContext('2d'); const S = WW / 1080;
  const backOut = x => { x = clamp(x); const k = 1.7; return 1 + (k + 1) * Math.pow(x - 1, 3) + k * Math.pow(x - 1, 2); };
  const caption = (t) => {
    let w = null, nx = null;
    for (let i = 0; i < CAP.length; i++) if (t >= CAP[i].start - 0.02) { w = CAP[i]; nx = CAP[i + 1]; }
    if (!w || t > Math.min(nx ? nx.start - 0.02 : 1e9, (w.end ?? w.start + 0.4) + 0.3)) return;
    const txt = String(w.w || '').replace(/[“”"]/g, ''); if (!txt) return;
    const p = backOut((t - w.start + 0.02) / 0.12);
    og.save(); og.translate(WW / 2, HH * 0.78); og.scale(S * (0.8 + 0.2 * p), S * (0.8 + 0.2 * p));
    og.font = '96px InterB'; og.textAlign = 'center'; og.textBaseline = 'middle'; og.lineJoin = 'round';
    const k = Math.min(1, 880 / og.measureText(txt).width); og.scale(k, k);
    og.lineWidth = 20; og.strokeStyle = '#000'; og.strokeText(txt, 0, 0); og.fillStyle = '#fff'; og.fillText(txt, 0, 0); og.restore();
  };
  const card = (text, a, t, b, y = 300, sz = 118, colr = '#ffe36b') => {
    if (t < a || t > b) return; const k = backOut((t - a) / 0.3) * clamp((b - t) / 0.25); if (k <= 0.01) return;
    og.save(); og.translate(WW / 2, y * S); og.scale(k * S, k * S); og.rotate(-0.03);
    og.font = `${sz}px Anton`; og.textAlign = 'center'; og.textBaseline = 'middle'; og.lineJoin = 'round';
    og.lineWidth = sz * 0.2; og.strokeStyle = '#000'; og.strokeText(text, 0, 0); og.fillStyle = colr; og.fillText(text, 0, 0); og.restore();
  };

  // ---------- camera presets: exact repetitions of a shot are hard cuts, not drift ----------
  // keeps the camera inside the room it is shooting: walls are solid boxes, so a camera that
  // steps outside one frames nothing but the wall's back face
  const safeLook = (p, tg, fov) => {
    const spec = built[activeSet]?.spec || {};
    if ((spec.kind || 'interior') === 'interior') {
      const mx = (spec.w ?? 18) / 2 - 0.9, zb = (spec.zb ?? -26) + 0.9, zf = (spec.zf ?? -11) - 0.9;
      p.x = Math.min(mx, Math.max(-mx, p.x)); p.z = Math.min(zf, Math.max(zb, p.z));
      p.y = Math.min((spec.h ?? 4.2) + FY - 0.35, Math.max(FY + 0.7, p.y));
    }
    look(p, tg, fov);
  };
  let activeSet = null;
  // Frame a group: back the camera off until every actor in the shot fits the 9:16 frame. A room
  // limits how far back it can go, so when the distance is out of reach the lens widens instead —
  // a slightly wider lens is a far smaller lie than cropping the cast out of the frame.
  const fitGroup = (heads, center, fov, dirX = 0, dirZ = 1) => {
    if (!heads.length) return null;
    const vHalf = (fov * Math.PI / 180) / 2, aspect = WW / HH;
    const halfW = Math.max(0.85, ...heads.map(h => Math.abs(h.x - center.x))) + 0.5;
    const halfH = Math.max(0.75, ...heads.map(h => Math.abs(h.y - center.y))) + 0.4;
    const dNeed = Math.max(halfW / (Math.tan(vHalf) * aspect), halfH / Math.tan(vHalf));
    const room = built[activeSet]?.spec;
    let d = Math.min(8.5, Math.max(3.2, dNeed * 1.04)), fovOut = fov;
    if (room && (room.kind || 'interior') === 'interior') {
      const mx = (room.w ?? 18) / 2 - 1.0, zb = (room.zb ?? -26) + 1.0, zf = (room.zf ?? -11) - 1.0;
      const zMax = Math.max(2.4, Math.min(zf - center.z, 8.0));
      if (dNeed > zMax) {
        d = zMax;
        fovOut = Math.min(72, 2 * Math.atan(Math.max(halfW / (aspect * d), halfH / d)) * 180 / Math.PI);
      }
      const len = Math.hypot(dirX, dirZ) || 1;
      return { p: V(Math.min(mx, Math.max(-mx, center.x + (dirX / len) * d)), center.y + 0.3,
                    Math.min(zf, Math.max(zb, center.z + (dirZ / len) * d))), fov: fovOut };
    }
    const len = Math.hypot(dirX, dirZ) || 1;
    return { p: V(center.x + (dirX / len) * d, center.y + 0.3, center.z + (dirZ / len) * d), fov: fovOut };
  };
  const cameraAt = (shot, t, subject, heads = []) => {
    const c = shot.camera || {};
    const u = c.to || c.dolly
      ? eio(clamp((t - shot.t0) / Math.max(0.01, (c.dur || (shot.t1 - shot.t0)))))
      : 0;
    const mix = (a, b) => (b === undefined ? a : lerp(a, b, u));
    const target = (c.target ? V(...c.target) : subject ? subject.clone() : V(0, 1.2, -18));
    switch (c.type) {
      case 'wide': {
        const fov0 = mix(c.fov ?? 52, c.fovTo);
        let tgt = c.target ? V(...c.target) : subject || target;
        if (!c.target && heads.length > 1) {   // centre the shot on the cast, not on one actor
          const g = heads.reduce((a, h) => a.add(h), V(0, 0, 0)).multiplyScalar(1 / heads.length);
          tgt = g;
        }
        const d0 = c.from ? [c.from[0] - tgt.x, c.from[2] - tgt.z] : [0, 1];
        const fit = fitGroup(heads, tgt, fov0, d0[0], d0[1]);
        if (fit) safeLook(fit.p, tgt.clone().add(V(0, -0.35, 0)), fit.fov); else safeLook(V(mix(c.from?.[0] ?? 0, c.to?.[0]), mix(c.from?.[1] ?? 3.4, c.to?.[1]), mix(c.from?.[2] ?? -10, c.to?.[2])), tgt, fov0);
        break; }
      case 'tracking': { const a = V(...(c.from || [-2, 1.6, -12])), b = V(...(c.to || [2, 1.6, -12])); safeLook(a.lerp(b, u), target, c.fov ?? 44); break; }
      case 'push': safeLook(V(...(c.from || [0.5, 1.7, -14])), target, mix(c.fov ?? 46, c.fovTo ?? 38)); break;
      case 'close': { const h = subject || target; safeLook(h.clone().add(V(...(c.offset || [0.7, -0.35, 3.0]))), h.clone().add(V(...(c.aim || [0, -0.1, 0]))), c.fov ?? 40); break; }
      case 'reaction': {
        if (c.punch) { const k = clamp((t - shot.t0) / 0.25); const h = subject || target;
          safeLook(h.clone().add(V(...(c.offset || [0.9, 0.1, 2.4]))), h.clone().add(V(...(c.aim || [0, 0, 0]))), lerp(c.fov ?? 44, (c.fov ?? 44) - 10, eio(k))); }
        else { const h = subject || target; safeLook(h.clone().add(V(...(c.offset || [1.0, -0.1, 3.4]))), h.clone().add(V(...(c.aim || [0, -0.15, 0]))), c.fov ?? 42); }
        break; }
      case 'orbit': {
        const r = mix(c.r0 ?? 5, c.r1 ?? 3.4), h = subject || target;
        // an orbit swings round the subject, so two actors can line up along the sight line and
        // hide each other. Pick the offset that keeps their heads furthest apart across the frame.
        let dA = 0;
        if (heads.length > 1) {
          let best = -1;
          for (let k = 0; k <= 24; k++) {
            const off = -Math.PI + (k / 24) * Math.PI * 2, A = mix(c.a0 ?? 0.6, c.a1 ?? -0.4) + off;
            const right = V(Math.cos(A), 0, -Math.sin(A));   // camera right, i.e. across the frame
            const proj = heads.map(p => (p.x - h.x) * right.x + (p.z - h.z) * right.z);
            const s = Math.max(...proj) - Math.min(...proj);
            if (s > best) { best = s; dA = off; }
          }
        }
        const a = mix(c.a0 ?? 0.6, c.a1 ?? -0.4) + dA;
        safeLook(h.clone().add(V(Math.sin(a) * r, mix(c.y ?? 1.9), Math.cos(a) * r)), h.clone().add(V(0, -0.12, 0)), c.fov ?? 44); break; }
      case 'crane': {   // lift and pull back: two points define the path, and the distance to the
        // subject is kept proportional to the field of view, so widening never eats the subject
        const h = subject || target;
        const A = V(...(c.from || [0, 4.2, -10])), B = V(...(c.to || [0, 1.6, -14]));
        const k = Math.max(0.45, 1 + 0.022 * (mix(c.fov ?? 54, c.fovTo ?? 54) - (c.fov ?? 54)));
        const p = A.clone().lerp(B, u).sub(h).multiplyScalar(k).add(h);
        safeLook(p, h, mix(c.fov ?? 54, c.fovTo ?? 44)); break; }
      case 'static': safeLook(V(...(c.from || [0, 1.7, -13])), target, c.fov ?? 46); break;
      case 'still': {   // locked-off: no drift, the shot is exactly what the plan says
        const tgt = c.target ? V(...c.target) : (subject || target);
        safeLook(V(...(c.from || [0, 1.6, -15])), tgt.clone(), c.fov ?? 46); break; }
      case 'intro': {   // slow lift + push from the set's wide side to the subject
        const h = subject || target;
        safeLook(V(lerp(c.x ?? -7, c.x2 ?? -2.4, eio(u)), lerp(c.y ?? 4.4, c.y2 ?? 2.6, eio(u)), lerp(c.z ?? -9.5, c.z2 ?? -13.5, eio(u))),
          h.clone().add(V(0, c.aimY ?? -0.25, 0)), mix(c.fov ?? 56, c.fovTo ?? 48)); break; }
      default: safeLook(V(...(c.from || [0, 2.4, -11])), target, c.fov ?? 48);
    }
    if (c.dof) dof(camera.position.distanceTo(target), c.dof); else dofOnReset?.();
  };

  // ---------- actors: stand/sit/walk/point/type/celebrate at a position, optionally looking at someone ----------
  const act = (a, t, shot) => {
    const entry = CAST.get(a.who); if (!entry) return null;
    const { ch } = entry;
    const p = a.at || [0, 0];
    const ry = a.face ? Math.atan2((a.face[0] - p[0]), (a.face[1] - p[1])) : (a.ry ?? 0);
    const pose = a.pose || 'stand';
    if (pose === 'walk') { const u = eio(clamp((t - shot.t0) / (a.dur || 2))); place(ch, lerp(a.from[0], p[0], u), lerp(a.from[1], p[1], u), ry, C.FY); SR.clipAt(ch, 'walk', t * (a.speed || 1)); }
    else { place(ch, p[0], p[1], ry, C.FY); if (pose === 'sit') C.sitPose?.(ch, t); else idle(ch, t * 0.9); }
    if (a.mood) face(ch, a.mood);
    // speaking: flappy mouth while one of the actor's lines is audible
    if (a.say) { const on = a.say.some(([s0, e0]) => t >= s0 && t <= e0);
      if (on) face(ch, Math.floor(t * 8) % 2 ? 'talk' : (a.mood && a.mood !== 'calm' ? a.mood : 'flat')); }
    if (pose === 'point') { const T = a.target ? V(...a.target) : V(0, 1.4, p[1] - 3); const s = 'Right'; const sh = SR.wp(ch.bone(s + 'Arm'));
      arm(ch, s, sh.clone().add(T.clone().sub(sh).normalize().multiplyScalar(0.62)), dirW(ch, -1, -0.3, 0)); }
    if (pose === 'type') { arm(ch, 'Left', Lw(ch, 0.17, 1.0 + 0.02 * Math.sin(t * 24), 0.5), dirW(ch, 0, 0, 1)); arm(ch, 'Right', Lw(ch, -0.17, 1.0 + 0.02 * Math.sin(t * 29), 0.5), dirW(ch, 0, 0, 1)); }
    if (pose === 'celebrate') { const w = Math.sin(t * 9); arm(ch, 'Left', Lw(ch, 0.35, 1.95 + 0.08 * w, 0.15), dirW(ch, 1, 0.2, -0.4)); arm(ch, 'Right', Lw(ch, -0.35, 1.95 - 0.08 * w, 0.15), dirW(ch, -1, 0.2, -0.4)); }
    SR.updateLimbs(ch); return ch;
  };

  // ---------- sets: only the active one is visible ----------
  const built = {};
  for (const [name, spec] of Object.entries(plan.sets || {})) built[name] = await build(spec);

  const frame = (t) => {
    setLook(plan.look || 'day'); resetScene();
    CAST.forEach(({ ch }) => (ch.root.visible = false));
    const shot = plan.shots.find(s => t >= s.t0 && t < s.t1) || plan.shots[plan.shots.length - 1];
    activeSet = shot.set;
    if (shot.bg) U.uBg?.value?.copy?.(new THREE.Color(shot.bg));
    const active = built[shot.set];
    Object.entries(built).forEach(([n, b]) => { b.group.visible = n === shot.set; });
    if (shot.bgColor) scene.background = new THREE.Color(shot.bgColor);
    else if ((built[shot.set]?.spec?.kind || 'interior') === 'outdoor') scene.background = new THREE.Color(built[shot.set].spec.horizon || '#cfe3f2');
    // actors
    let subject = null;
    for (const a of shot.actors || []) {
      const ch = act(a, t, shot);
      if (ch && (a.focus || !subject)) subject = a.focus ? headC(ch) : subject;
    }
    // no focus flag: frame whoever is in this shot, never a character standing elsewhere
    if (!subject) {
      const first = (shot.actors || []).map(a => CAST.get(a.who)).find(Boolean) || CAST.values().next().value;
      subject = first ? headC(first.ch) : V(0, 1.2, -18);
    }
    const heads = (shot.actors || []).map(a => CAST.get(a.who)).filter(Boolean).map(e => headC(e.ch));
    cameraAt(shot, t, subject, heads);
    if (Q.has('dbg')) console.log('dbg', shot.set, 'cam', camera.position.toArray().map(v => v.toFixed(2)).join(','),
      'subj', subject && subject.toArray().map(v => v.toFixed(2)).join(','),
      Object.entries(built).map(([n, b]) => n + ':' + b.group.children.length + (b.group.visible ? '+' : '-')).join(' '));
    // light: one warm key + cool fill, retargeted to the shot
    const f = subject.clone(); sun.target.position.copy(f); sun.position.copy(f).addScaledVector(C.SUNDIR, 60);
    hemi.intensity = plan.hemi ?? 0.5;
    const sc = sun.shadow.camera; sc.left = sc.bottom = -12; sc.right = sc.top = 12; sc.near = 1; sc.far = 140; sc.updateProjectionMatrix();
    U.uSat.value = plan.grade?.sat ?? 1.16; U.uCon.value = plan.grade?.con ?? 1.2; U.uWarm.value = plan.grade?.warm ?? 0.07; U.uVig.value = plan.grade?.vig ?? 0.6;
    renderer.toneMappingExposure = shot.exp ?? plan.grade?.exp ?? 0.46;
    U.uTime.value = t; post.render();
    og.clearRect(0, 0, WW, HH); og.drawImage(renderer.domElement, 0, 0, WW, HH);
    for (const c of shot.cards || []) card(c.text, c.a ?? shot.t0, t, c.b ?? shot.t1, c.y ?? 300, c.sz ?? 110, c.color ?? '#ffe36b');
    if (shot.caption !== false) caption(t);
    return out2.toDataURL('image/jpeg', 0.92);
  };

  // render.cjs asks for a chunk: &plan=<url>&t0=…&dur=…
  // a chunk asks for a window: &t0=..&dur=.. (t0 may legitimately be 0)
  const dur = Q.has('dur') ? +Q.get('dur') : (TEND - T0), t0 = Q.has('t0') ? +Q.get('t0') : T0;
  window.DUR = dur;
  window.frame = (local) => frame(t0 + local);
  window.ready = true;
}
