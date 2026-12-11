// "Reply All" — the 60 s office film (?viewer=1&film=1), silent footage.
// Voice and captions are produced in ../film/ (timeline.py -> words-en.json) and muxed
// afterwards; .github/workflows/render-3d-film.yml renders the picture in parallel chunks.
//
// Beats follow film/lines-en.json: one narration line per beat.
//   1 office wide, 9 a.m.       2 the reply-all click      3 Ramesh at the printer
//   4 boss / accounts pile in   5 9,000 mails, server dies 6 the explainer
//   7 the switch, Monday again
//
// frame(t) is a pure function of t, so chunks render in any order:
//   &film=1&dur=2&t0=30  →  seconds 30–32 of the same timeline.
export async function setupReplyAll(C) {
  const { THREE, Q, SR, scene, post, camera, renderer, U, WW, HH, look, resetScene, setLook, dof, sun, hemi, W, place, base, idle, face, arm, Lw, dirW, V, clamp, eio, lerp, headC, SUNDIR, FY, O, OUTF, chief, ti, thua, ex } = C;

  // ---------- timing: film/timeline.py writes engine/film/lines-en.json (one beat per line) ----------
  const LINES = await (async () => {
    try { const r = await fetch('./film/lines-en.json'); if (r.ok) { const d = await r.json(); if (d.length) return d; } } catch {}
    return [{ start: 0, end: 60 }];
  })();
  const B = LINES.map(l => l.start);
  const DUR = LINES[LINES.length - 1].end + 0.4;   // a breath after the last word
  B.push(DUR);
  const BEATS = LINES.length;
  const dur = +Q.get('dur') || DUR;             // length of this render (one chunk)
  const t0 = +Q.get('t0') || 0;                 // where this chunk starts on the timeline
  const beatOf = t => { let i = 0; for (let k = 0; k < BEATS; k++) if (t >= B[k]) i = k; return i; };
  const u = (t, a, b) => clamp((t - a) / (b - a));

  // ---------- set + cast ----------
  const ZD = -22.9, CHZ = ZD - 0.55, DESKS = [-6.2, -2.1, 2.1, 6.2], ME = 2;   // Ramesh's desk = the skit's anchor
  const RX = DESKS[ME], BX = RX + 1.75;              // Ramesh's desk, and where the boss stands beside him
  const VEST = OUTF[1];                          // Ramesh: dark vest, red tie, yellow hanky
  const CREW = [[thua, 0], [ti, 1], [chief, 3]];
  // The boss: same rig as everyone (faces and ink work), taller and in a dark suit.
  const BOSS = SR.build({ ...base, jacket: '#232733', jacket2: '#151823', pattern: ['vest', '#1b1e28'], details: ['tie', 'vestBtn', 'hanky'], tieCol: '#e0b23a', hankyCol: '#f4f0e6' });
  BOSS.root.scale.setScalar(0.88); BOSS.phase = 5.1; BOSS.root.rotation.order = 'YXZ'; face(BOSS, 'serious'); scene.add(BOSS.root);
  const bossAt = (t, x, z, ry, mood = 'serious') => { place(BOSS, x, z, ry, FY); idle(BOSS, t * 0.9); face(BOSS, mood); SR.updateLimbs(BOSS); };

  // ---------- Xbot (bundled Mixamo rig) = the boss ----------
  // The model has no clothing (joints + body material only), so it is given a flat
  // office livery and kept out of extreme close-ups; the cartoon cast carries the faces.
  let X = null;
  {
    const { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js');
    const g = await new GLTFLoader().loadAsync('./assets/rigs/Xbot.glb');
    const root = g.scene, bb = new THREE.Box3().setFromObject(root), size = bb.getSize(V(0, 0, 0));
    root.scale.setScalar(1.82 / size.y);
    root.traverse(o => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.material = new THREE.MeshStandardMaterial({ color: '#39404d', roughness: 0.78, metalness: 0.03 }); } });
    root.visible = false; scene.add(root);
    const mixer = new THREE.AnimationMixer(root), A = {};
    for (const clip of g.animations) { A[clip.name] = mixer.clipAction(clip); A[clip.name].play(); A[clip.name].setEffectiveWeight(0); }
    if (A.idle) A.idle.setEffectiveWeight(1);
    const tmp = new THREE.Vector3();
    X = {
      root, A,
      at(t, x, z, ry, anim = 'idle') {
        for (const n in A) A[n].setEffectiveWeight(n === anim ? 1 : 0);
        const clip = (A[anim] || A.idle).getClip();
        mixer.setTime(clip ? t % clip.duration : 0);
        root.position.set(x, FY, z); root.rotation.y = ry; root.updateMatrixWorld(true);
        const hb = root.getObjectByName('Head') || root.getObjectByName('mixamorigHead');
        return hb ? hb.getWorldPosition(tmp.clone()) : V(x, FY + 1.6, z);
      },
    };
  }

  // ---------- the mail window: a canvas screen on the office desks ----------
  const mail = document.createElement('canvas'); mail.width = 640; mail.height = 400;
  const mg = mail.getContext('2d'), mailT = new THREE.CanvasTexture(mail); mailT.colorSpace = THREE.SRGBColorSpace;
  const drawMail = (subject, to, count, hot, dead = 0) => {
    mg.fillStyle = '#f4f6fa'; mg.fillRect(0, 0, 640, 400);
    mg.fillStyle = '#2b5cc8'; mg.fillRect(0, 0, 640, 58);
    mg.fillStyle = '#fff'; mg.font = 'bold 27px Inter, sans-serif'; mg.fillText(subject.slice(0, 30), 22, 38);
    mg.fillStyle = '#333'; mg.font = '23px Inter, sans-serif';
    mg.fillText('From: The Boss', 24, 104); mg.fillText(to, 24, 140);
    mg.fillStyle = '#111'; mg.font = 'bold 40px Inter, sans-serif'; mg.fillText(count, 24, 216);
    mg.fillStyle = '#667'; mg.font = '20px Inter, sans-serif'; mg.fillText('messages', 24, 246);
    const bt = (x, w, label, on) => { mg.fillStyle = on ? '#e8442a' : '#dde3ee'; mg.fillRect(x, 300, w, 62); mg.fillStyle = on ? '#fff' : '#223'; mg.font = 'bold 25px Inter, sans-serif'; mg.fillText(label, x + 16, 340); };
    bt(24, 168, 'Reply', false); bt(212, 262, 'Reply all', hot);
    if (dead > 0) {
      mg.fillStyle = `rgba(10,12,18,${0.92 * dead})`; mg.fillRect(0, 0, 640, 400);
      mg.fillStyle = '#98a2b3'; mg.font = 'bold 34px Inter, sans-serif'; mg.textAlign = 'center';
      mg.fillText('Mail server', 320, 172); mg.fillText('not responding', 320, 218); mg.textAlign = 'left';
    }
    mailT.needsUpdate = true;
  };
  const screenMat = new THREE.MeshBasicMaterial({ map: mailT, toneMapped: false });
  const deskScreens = DESKS.map(x => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(0.52, 0.33), screenMat);
    m.position.set(x, FY + 0.95, ZD - 0.05); m.rotation.y = Math.PI; m.visible = false; O.add(m); return m;
  });
  const bigScreen = new THREE.Mesh(new THREE.PlaneGeometry(1.05, 0.66), screenMat);
  bigScreen.position.set(ME, FY + 1.3, ZD - 0.12); bigScreen.rotation.y = Math.PI; bigScreen.visible = false; O.add(bigScreen);

  // ---------- 2D layer: word captions and cards, drawn after the 3D blit ----------
  const out2 = document.createElement('canvas'); out2.width = WW; out2.height = HH;
  const og = out2.getContext('2d'); const S = WW / 1080;
  const backOut = x => { x = clamp(x); const c = 1.7; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
  let WORDS = [];
  try { const r = await fetch('./film/words-en.json'); WORDS = r.ok ? await r.json() : []; } catch { WORDS = []; }

  const drawCaption = (t) => {
    let w = null, nx = null;
    for (let i = 0; i < WORDS.length; i++) if (t >= WORDS[i].start - 0.02) { w = WORDS[i]; nx = WORDS[i + 1]; }
    if (!w || t > Math.min(nx ? nx.start - 0.02 : 1e9, w.end + 0.32)) return;
    const txt = w.w.replace(/[“”"]/g, '');
    const p = backOut((t - w.start + 0.02) / 0.12);
    og.save(); og.translate(WW / 2, HH * 0.78); og.scale(S * (0.8 + 0.2 * p), S * (0.8 + 0.2 * p));
    og.font = '96px InterB'; og.textAlign = 'center'; og.textBaseline = 'middle'; og.lineJoin = 'round';
    const k = Math.min(1, 880 / og.measureText(txt).width); og.scale(k, k);
    og.lineWidth = 20; og.strokeStyle = '#000'; og.strokeText(txt, 0, 0);
    og.fillStyle = '#fff'; og.fillText(txt, 0, 0); og.restore();
  };
  const card = (text, a, t, b, y = 300, sz = 118, colr = '#ffe36b') => {
    if (t < a || t > b) return; const k = backOut((t - a) / 0.3) * clamp((b - t) / 0.25);
    if (k <= 0.001) return;
    og.save(); og.translate(WW / 2, y * S); og.scale(k * S, k * S); og.rotate(-0.03);
    og.font = `${sz}px Anton`; og.textAlign = 'center'; og.textBaseline = 'middle'; og.lineJoin = 'round';
    og.lineWidth = sz * 0.2; og.strokeStyle = '#000'; og.strokeText(text, 0, 0);
    og.fillStyle = colr; og.fillText(text, 0, 0); og.restore();
  };
  const overlays = (t, b) => {
    if (b === 2) card('SIX YEARS AGO', 15.2, t, 17.2, 250, 92, '#ffd24a');
    if (b === 3) {
      if (t < B[3] + 1.4) card('THE BOSS', B[3] + 0.25, t, B[3] + 1.5, 240, 96, '#ff8a5c');
      else if (t < B[3] + 3.1) card('ACCOUNTS', B[3] + 1.6, t, B[3] + 3.2, 240, 96, '#7cc6ff');
      else card('REPLY ALL', B[3] + 3.6, t, B[4] - 0.1, 230, 118, '#ff5a4a');
    }
    if (b === 4) {
      card('9,000', B[4] + 1.0, t, B[4] + 4.0, 250, 132, '#ffe36b');
      if (t > B[4] + 4.4) card('SERVER: GONE', B[4] + 4.5, t, B[5], 250, 96, '#ff6b5c');
    }
    if (b === 5) {
      card('300 × 300', B[5] + 0.6, t, B[5] + 3.4, 210, 110, '#ffe36b');
      card('= 90,000', B[5] + 3.6, t, B[5] + 7.2, 210, 122, '#ffd24a');
      card('A PHOTOCOPIER', B[5] + 7.6, t, B[5] + 11.4, 200, 82, '#9ee7c3');
      card('THAT MAILS EVERYONE', B[5] + 8.4, t, B[5] + 11.4, 288, 72, '#9ee7c3');
    }
    if (b === 6) {
      card('REPLY ALL: OFF', B[6] + 0.8, t, B[6] + 4.2, 230, 96, '#8ef0b8');
      card('MONDAY, 9 A.M.', B[6] + 5.0, t, DUR, 240, 92, '#ffe36b');
    }
    drawCaption(t);
  };

  // ---------- frame ----------
  const frame = (t) => {
    setLook('day'); resetScene();
    OUTF.forEach(c => (c.root.visible = false)); ex.forEach(c => (c.root.visible = false));
    X.root.visible = false; BOSS.root.visible = false; deskScreens.forEach(s => (s.visible = false)); bigScreen.visible = false;
    const b = beatOf(t);

    const deskPose = (c, i, mood = 'calm', amp = 1) => {
      place(c, DESKS[i], CHZ - 0.02, 0, FY); idle(c, t * 0.9);
      arm(c, 'Left', Lw(c, 0.17, 1.0 + 0.02 * amp * Math.sin(t * 23), 0.5), dirW(c, 0, 0, 1));
      arm(c, 'Right', Lw(c, -0.17, 1.0 + 0.02 * amp * Math.sin(t * 27 + 1), 0.5), dirW(c, 0, 0, 1));
      face(c, mood);
    };
    deskPose(VEST, ME); CREW.forEach(([c, i]) => deskPose(c, i));

    if (b === 0) {                                       // 1 — establish
      const k = eio(u(t, 1.0, 9.0));
      look(V(-7.6 + 3.8 * k, 3.9 - 1.2 * k, ZD + 10.5 - 3.2 * k), V(-2.4 + 4.2 * k, 1.25, ZD - 0.4), lerp(54, 46, k));
      dof(camera.position.distanceTo(V(0, 1.2, ZD - 0.3)), 0.008);
    } else if (b === 1) {                                // 2 — the click, mail window
      const k = eio(u(t, B[1], B[2]));
      place(VEST, DESKS[ME] + 0.02, CHZ, -0.18, FY); idle(VEST, t * 0.9);
      face(VEST, t < 11.5 ? 'smug' : 'wide');
      if (t > 11.0) arm(VEST, 'Right', Lw(VEST, -0.22, 0.99, 0.52));
      if (t > 11.45) arm(VEST, 'Right', Lw(VEST, -0.46, 0.94, 0.5));
      bigScreen.visible = true;
      drawMail('Meeting at 9 AM', 'To: Everyone (300 people)', t > 11.5 ? 'replied' : '1', t > 11.45);
      bigScreen.position.y = FY + 1.3 - 0.1 * clamp((t - 11.5) / 1.6);
      look(V(DESKS[ME] + 1.55 - 0.25 * k, 1.6, CHZ + 2.3 - 0.4 * k), V(DESKS[ME] - 0.05, 1.2, ZD - 0.15), lerp(44, 40, k));
      dof(camera.position.distanceTo(bigScreen.position), 0.01);
    } else if (b === 2) {                                // 3 — Ramesh and the printer, years ago
      const k = eio(u(t, B[2], B[2] + 3.4)), back = eio(u(t, 21.2, B[3]));
      const px = -8.2 + 0.0 * back, pz = ZD - 1.9;
      place(VEST, px, pz, 0.9, FY); idle(VEST, t);
      face(VEST, t < 18.3 ? 'serious' : 'smug');
      arm(VEST, 'Right', Lw(VEST, -0.05, lerp(1.45, 0.9, k), 0.62), dirW(VEST, -0.3, 0, 1));
      if (t > 20.6) { arm(VEST, 'Right', Lw(VEST, -0.5, 1.45, 0.4)); face(VEST, 'wide'); }
      look(V(px + 0.6, 1.45, pz + lerp(3.6, 2.6, back)), V(px - 0.1, 1.25, pz - 0.2), 42);
      dof(camera.position.distanceTo(V(px, 1.25, pz)), 0.012);
    } else if (b === 3) {                                // 4 — the boss, accounts, the floor
      const seg = u(t, B[3], B[4]);
      if (seg < 0.34) {
        bossAt(t, BX, CHZ - 0.15, -0.55, t < B[3] + 1.2 ? 'serious' : 'smug');
        const h = headC(BOSS);
        look(V(BX + 1.45, 1.66, CHZ + 2.9), h.clone().add(V(0, -0.03, 0)), 44);
        dof(camera.position.distanceTo(h), 0.016);
      } else if (seg < 0.68) {
        place(VEST, RX - 0.1, CHZ + 0.15, 0.35, FY); idle(VEST, t); face(VEST, 'grin');
        arm(VEST, 'Right', Lw(VEST, 0.05, 1.5 + 0.04 * Math.sin(t * 30), 0.4), dirW(VEST, -0.6, 0, 0.4));
        look(V(RX + 1.5, 1.6, CHZ + 2.4), headC(VEST), 40);
        dof(camera.position.distanceTo(headC(VEST)), 0.014);
      } else {
        deskScreens.forEach(s => (s.visible = true));
        X.root.visible = true; X.at(t, DESKS[3], CHZ - 0.15, Math.PI, 'idle');   // cameo: the boss's deputy, far end
        drawMail('Re: Meeting at 9 AM', 'To: Everyone (300 people)', '212', false);
        const k = u(t, B[3] + 3.6, B[4]);
        look(V(RX + 1.0, lerp(2.6, 3.4, k), ZD + lerp(7.4, 9.4, k)), V(RX + 1.2, 1.2, ZD - 0.2), 54);
        dof(camera.position.distanceTo(V(RX + 1.2, 1.2, ZD - 0.2)), 0.008);
      }
    } else if (b === 4) {                                // 5 — the flood, the server dies
      const flood = u(t, B[4], B[4] + 4.2), dead = u(t, B[4] + 4.4, B[5]);
      const n = Math.round(lerp(212, 9137, eio(flood)));
      drawMail('Re: Re: Re: Meeting at 9', 'To: Everyone (300 people)', n.toLocaleString('en-US'), false, dead);
      bigScreen.visible = true;
      if (dead < 0.5) {
        const k = eio(u(t, B[4], B[4] + 4.4));
        look(V(RX + 0.85 - 0.15 * k, 1.5 + 0.2 * k, ZD + 2.6 - 0.9 * k), V(RX - 0.1, 1.3, ZD - 0.15), lerp(46, 40, k));
        dof(camera.position.distanceTo(bigScreen.position), 0.012);
      } else {                                       // the floor watching the server die
        place(VEST, RX, CHZ, -0.1, FY); idle(VEST, t); face(VEST, 'pale');
        const h = headC(VEST);
        look(V(RX + 0.85, 1.55, CHZ + 1.45), h.clone().add(V(0, -0.05, 0)), 38);
        dof(camera.position.distanceTo(h), 0.02);
      }
    } else if (b === 5) {                                // 6 — the explainer
      const k = eio(u(t, B[5], B[5] + 13));
      look(V(RX - 0.5 + 1.1 * k, 1.78, CHZ + lerp(3.6, 2.7, k)), V(RX + 0.35, 1.32, CHZ - 0.05), 40);
      dof(camera.position.distanceTo(V(RX + 0.35, 1.32, CHZ)), 0.012);
    } else {                                             // 7 — switch off, then Monday again
      const k = u(t, B[6], B[6] + 3.2);
      place(VEST, RX, CHZ, -0.35, FY); idle(VEST, t * 0.8);
      face(VEST, t < B[6] + 4.4 ? 'calm' : 'smug');
      if (t < B[6] + 4.6) {                              // close on Ramesh, unimpressed
        look(V(RX + 0.75 + 0.3 * k, 1.62, CHZ + lerp(3.2, 2.7, k)), V(RX + 0.75, 1.3, CHZ), 44);
        dof(camera.position.distanceTo(V(RX + 0.75, 1.3, CHZ)), 0.014);
      } else {                                           // pull out: the whole floor, the boss included
        bossAt(t, BX, CHZ - 0.15, -0.95, 'calm');
        look(V(RX + 0.4, 3.2, ZD + 8.6), V(RX + 0.4, 1.2, ZD - 0.4), 54);
        dof(camera.position.distanceTo(V(RX + 0.4, 1.2, ZD - 0.4)), 0.008);
      }
    }

    // grade + light
    renderer.toneMappingExposure = 0.46; U.uSat.value = 1.16; U.uCon.value = 1.2; U.uWarm.value = 0.07; U.uVig.value = 0.6;
    if (b === 4) { U.uSat.value = 0.8; U.uCon.value = 1.32; renderer.toneMappingExposure = 0.4; }
    const f = V(0, 1, ZD - 0.3);
    sun.target.position.copy(f); sun.position.copy(f).addScaledVector(SUNDIR, 60);
    const sc = sun.shadow.camera; sc.left = sc.bottom = -11; sc.right = sc.top = 11; sc.near = 1; sc.far = 140; sc.updateProjectionMatrix();
    U.uTime.value = t; post.render();
    if (Q.has('dbg')) console.log('DBG t=' + t.toFixed(2) + ' cam=' + camera.position.toArray().map(n => n.toFixed(2)) + ' head=' + headC(VEST).toArray().map(n => n.toFixed(2)) + ' boss=' + (BOSS.root.visible ? headC(BOSS).toArray().map(n => n.toFixed(2)) : 'hidden'));

    og.clearRect(0, 0, WW, HH);
    og.drawImage(renderer.domElement, 0, 0, WW, HH);
    overlays(t, b);
    return out2.toDataURL('image/jpeg', 0.92);
  };

  window.DUR = dur;
  window.frame = (local) => frame(t0 + local);
  window.ready = true;
}
