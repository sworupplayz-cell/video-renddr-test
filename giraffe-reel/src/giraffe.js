// A low-poly giraffe, built from boxes, tapered cylinders and cones. Everything is in world units
// (1 unit = 1 m), +z is the direction it faces, y = 0 is the ground.
//
// The model is a bag of pivots, so a shot can rotate the neck, swing the legs, nod the head or
// flick the ears and tail. `legLen` lets the same model stand young (short) or adult (tall).
import * as THREE from 'three';

const frustum = (wTop, wBot, h, dz, mat) => {
  // 4-sided tapered cylinder = a chunky low-poly limb
  const geo = new THREE.CylinderGeometry(wTop / Math.SQRT2, wBot / Math.SQRT2, h, 4, 1);
  geo.rotateY(Math.PI / 4);
  geo.scale(1, 1, dz);
  return new THREE.Mesh(geo, mat);
};

export function makeGiraffe(T, M, { legLen = 1.62, bodyLen = 1.0, tall = 0, maneDroop = 0 } = {}) {
  const pat = (t, rep) => {
    const m = M.lam({ map: t.clone() });
    m.map.needsUpdate = true;
    m.map.repeat.set(rep[0], rep[1]);
    return m;
  };
  const mats = {
    fur: M.lam({ map: T.fur }),
    neck: pat(T.neck, [1, 1]),
    body: pat(T.body, [1, 1]),
    leg: pat(T.leg, [1, 1]),
    dark: M.lam({ map: T.darkFur }),
    mane: M.lam({ map: T.mane }),
    hoof: M.lam({ map: T.hoof }),
    horn: M.lam({ map: T.horn }),
    eye: M.basic({ color: 0x110c09 }),
    glint: M.basic({ color: 0xfff6e0 }),
  };

  const box = (parent, w, h, d, mat, x, y, z, rx = 0, ry = 0, rz = 0) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    m.position.set(x, y, z); m.rotation.set(rx, ry, rz); parent.add(m); return m;
  };

  const root = new THREE.Group();
  const g = { root, mats };
  const j = {};
  g.j = j;

  // ---------- horns (ossicones) + ears, on a head group ----------
  const headG = new THREE.Group();
  j.head = headG;

  const H = 0.34;                      // head box size
  box(headG, 0.20, H, 0.30, mats.neck, 0, 0, 0);
  box(headG, 0.17, 0.12, 0.17, mats.dark, 0, -0.13, 0.15);              // muzzle
  box(headG, 0.15, 0.05, 0.15, mats.dark, 0, -0.20, 0.16);              // chin
  for (const s of [-1, 1]) {
    box(headG, 0.022, 0.022, 0.012, mats.eye, s * 0.098, 0.055, 0.115);
    box(headG, 0.009, 0.009, 0.012, mats.glint, s * 0.092, 0.068, 0.121);
    // ossicones: two short stems with knobs on top
    const horn = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.026, 0.16, 5), mats.horn);
    horn.position.set(s * 0.065, 0.235, -0.02); headG.add(horn);
    const knob = new THREE.Mesh(new THREE.IcosahedronGeometry(0.042, 0), mats.mane);
    knob.position.set(s * 0.065, 0.325, -0.02); headG.add(knob);
    // ears
    const ear = new THREE.Group(); ear.position.set(s * 0.11, 0.16, -0.01); headG.add(ear);
    const e = new THREE.Mesh(new THREE.ConeGeometry(0.06, 0.15, 4), mats.neck);
    e.position.set(s * 0.06, 0.02, 0); e.rotation.z = -s * 1.15; ear.add(e);
    j[s > 0 ? 'earL' : 'earR'] = ear;
  }

  // ---------- neck (a 2-part chain hanging off the shoulders) ----------
  const shoulder = new THREE.Group();
  shoulder.position.set(0, 0.30, 0.44 * bodyLen);      // sits on the barrel, not legLen above it
  const neckA = new THREE.Group(); shoulder.add(neckA); j.neck = neckA;
  {
    const a = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.11, 0.95, 5, 1), mats.neck);
    a.scale.z = 1.25; a.position.y = 0.46; neckA.add(a);
    // mane ridge down the back of segment A
    const ma = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.95, 0.10), mats.mane);
    ma.position.set(0, 0.46, -0.13); neckA.add(ma);
  }
  const neckB = new THREE.Group(); neckB.position.y = 0.92; neckA.add(neckB); j.neck2 = neckB;
  {
    const b = new THREE.Mesh(new THREE.CylinderGeometry(0.062, 0.082, 0.62 + tall, 5, 1), mats.neck);
    b.scale.z = 1.25; b.position.y = 0.3 + tall / 2; neckB.add(b);
    const mb = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.6 + tall, 0.09), mats.mane);
    mb.position.set(0, 0.3 + tall / 2, -0.1); neckB.add(mb);
  }
  headG.position.y = 0.62 + tall + 0.18;
  neckB.add(headG);

  // ---------- body ----------
  const body = new THREE.Group(); body.position.set(0, legLen + 0.09, -0.15 * bodyLen); root.add(body); j.body = body;
  const barrel = frustum(0.52, 0.46, 1.05 * bodyLen, 0.62, mats.body);
  barrel.rotation.z = Math.PI / 2; barrel.scale.z = 1.0; barrel.position.set(0, 0.10, 0);
  body.add(barrel);
  {
    // a second tapered block = the shoulder and the rump, so the silhouette is not a plain tube
    const sh = frustum(0.5, 0.44, 0.34, 0.66, mats.body);
    sh.rotation.z = Math.PI / 2; sh.position.set(0, 0.12, 0.4 * bodyLen); body.add(sh);
    const rp = frustum(0.46, 0.42, 0.3, 0.62, mats.body);
    rp.rotation.z = Math.PI / 2; rp.position.set(0, 0.1, -0.42 * bodyLen); body.add(rp);
  }

  // ---------- the neck again, so it hangs off the body (rebuild cleanly) ----------
  // (kept the shoulder group in `body` so the neck follows the body when it leans)
  body.add(shoulder);

  // ---------- legs ----------
  const legs = {};
  for (const s of [1, -1]) for (const fb of [1, -1]) {
    const key = (fb > 0 ? 'f' : 'b') + (s > 0 ? 'L' : 'R');
    const hip = new THREE.Group();
    hip.position.set(s * 0.20, 0.02, fb * 0.33 * bodyLen);
    body.add(hip);
    const upper = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.065, legLen - 0.12, 5), mats.leg);
    upper.position.y = -(legLen - 0.12) / 2; hip.add(upper);
    const knee = new THREE.Group(); knee.position.y = -(legLen - 0.12); hip.add(knee);
    const lower = new THREE.Mesh(new THREE.CylinderGeometry(0.058, 0.05, 0.14, 5), mats.leg);
    lower.position.y = -0.07; knee.add(lower);
    const hoof = new THREE.Mesh(new THREE.CylinderGeometry(0.062, 0.075, 0.09, 5), mats.hoof);
    hoof.position.y = -0.17; knee.add(hoof);
    legs[key] = { hip, knee };
  }
  g.legs = legs;

  // ---------- tail ----------
  const tail = new THREE.Group(); tail.position.set(0, 0.16, -0.56 * bodyLen); body.add(tail); j.tail = tail;
  const t1 = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.026, 0.6, 4), mats.neck);
  t1.position.y = -0.3; tail.add(t1);
  const tuft = new THREE.Mesh(new THREE.ConeGeometry(0.05, 0.14, 5), mats.dark);
  tuft.position.y = -0.63; tuft.rotation.x = Math.PI; tail.add(tuft);

  // soft contact shadow so the animal does not float
  const sh = new THREE.Mesh(
    new THREE.CircleGeometry(0.72, 10),
    M.basic({ color: 0x000000, transparent: true, opacity: 0.22, depthWrite: false }),
  );
  sh.rotation.x = -Math.PI / 2; sh.position.y = 0.012; sh.scale.set(1.25, 0.7, 1); root.add(sh);

  // ---------- posing helpers ----------
  const setPose = (p = {}) => {
    // neutral: neck leaning back a touch, head level on top
    j.neck.rotation.set(p.neck?.[0] ?? 0.16, p.neck?.[1] ?? 0, p.neck?.[2] ?? 0);
    j.neck2.rotation.set(p.neck2?.[0] ?? -0.18, p.neck2?.[1] ?? 0, p.neck2?.[2] ?? 0);
    j.head.rotation.set(p.head?.[0] ?? -0.1, p.head?.[1] ?? 0, p.head?.[2] ?? 0);
    j.tail.rotation.set(p.tail?.[0] ?? 0.35, p.tail?.[1] ?? 0, p.tail?.[2] ?? 0);
    j.body.rotation.set(p.body?.[0] ?? 0, p.body?.[1] ?? 0, p.body?.[2] ?? 0);
    j.shoulder?.rotation.set(p.shoulder?.[0] ?? 0, p.shoulder?.[1] ?? 0, p.shoulder?.[2] ?? 0);
    for (const [k, l] of Object.entries(legs)) {
      l.hip.rotation.set(p[k]?.[0] ?? 0, 0, 0);
    }
  };
  g.setPose = setPose;
  setPose();

  // the height of the horn tips, in the model's own frame: a shot frames on this, not a guess
  g.topY = () => {
    root.updateMatrixWorld(true);
    return headG.localToWorld(new THREE.Vector3(0, 0.34, -0.02)).y - root.position.y;
  };

  // world-space head position (for framing checks and camera targets)
  g.headWorld = (v = new THREE.Vector3()) => {
    root.updateMatrixWorld(true);
    return headG.localToWorld(v.set(0, 0.1, 0.1));
  };
  return g;
}

// ---------- a cartoon cartoon-adjacent person, mostly a silhouette + a scarf ----------
export function makePerson(T, M, { shirt = 0xc4533a, pants = 0x3b4a63, skin = 0x9c6a45, hat = null } = {}) {
  const mats = {
    shirt: M.lam({ color: shirt }), pants: M.lam({ color: pants }),
    skin: M.lam({ color: skin }), dark: M.lam({ color: 0x1f1a17 }),
    hat: M.lam({ color: hat ?? 0x8a6a3a }),
  };
  const g = new THREE.Group();
  const body = new THREE.Group(); g.add(body); g.body = body;
  const box = (parent, w, h, d, mat, x, y, z, ry = 0) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    m.position.set(x, y, z); m.rotation.y = ry; parent.add(m); return m;
  };
  const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.15, 0.55, 6), mats.shirt);
  torso.position.y = 1.03; body.add(torso);
  const head = new THREE.Group(); head.position.set(0, 1.44, 0); body.add(head); g.head = head;
  const skull = new THREE.Mesh(new THREE.IcosahedronGeometry(0.13, 1), mats.skin); head.add(skull);
  g.face = new THREE.Group(); head.add(g.face);
  box(g.face, 0.03, 0.03, 0.02, mats.dark, 0.05, 0.02, 0.115);
  box(g.face, 0.03, 0.03, 0.02, mats.dark, -0.05, 0.02, 0.115);
  box(g.face, 0.06, 0.012, 0.02, mats.dark, 0, -0.055, 0.12);
  if (hat !== null) {
    const h = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.16, 0.1, 6), mats.hat);
    h.position.y = 0.13; head.add(h);
    const brim = new THREE.Mesh(new THREE.CylinderGeometry(0.23, 0.23, 0.02, 8), mats.hat);
    brim.position.y = 0.085; head.add(brim);
  }
  for (const s of [1, -1]) {
    const arm = new THREE.Group(); arm.position.set(s * 0.2, 1.26, 0); body.add(arm);
    arm.rotation.z = s * 0.12;
    const a = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.04, 0.6, 5), mats.shirt);
    a.position.y = -0.28; arm.add(a);
    const hand = new THREE.Mesh(new THREE.IcosahedronGeometry(0.045, 0), mats.skin);
    hand.position.y = -0.6; arm.add(hand);
    g[s > 0 ? 'armL' : 'armR'] = arm;
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.045, 0.85, 5), mats.pants);
    leg.position.set(s * 0.085, 0.42, 0); body.add(leg);
    const shoe = box(body, 0.1, 0.06, 0.2, mats.dark, s * 0.085, 0.03, 0.045);
    shoe.name = 'shoe';
  }
  const sh = new THREE.Mesh(new THREE.CircleGeometry(0.36, 8),
    M.basic({ color: 0x000000, transparent: true, opacity: 0.22, depthWrite: false }));
  sh.rotation.x = -Math.PI / 2; sh.position.y = 0.01; g.add(sh);
  return g;
}

// ---------- a tiny acacia: the savanna's signature tree ----------
export function makeAcacia(T, M, { h = 3.2, spread = 1.5, seed = 3 } = {}) {
  const r = (() => { let s = seed; return () => ((s = (s * 16807) % 2147483647) / 2147483647); })();
  const bark = M.lam({ map: T.bark });
  const leaf = M.lam({ map: T.acaciaLeaf });
  const g = new THREE.Group();
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.10, 0.17, h * 0.55, 5), bark);
  trunk.position.y = h * 0.275; trunk.rotation.z = 0.12; g.add(trunk);
  const crotch = new THREE.Group(); crotch.position.set(-0.05, h * 0.55, 0); g.add(crotch);
  for (let i = 0; i < 3; i++) {
    const a = (i / 3) * Math.PI * 2 + 0.4;
    const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.09, h * 0.4, 4), bark);
    arm.position.set(Math.cos(a) * h * 0.11, h * 0.18, Math.sin(a) * h * 0.11);
    arm.rotation.set(Math.sin(a) * 0.55, 0, -Math.cos(a) * 0.55);
    crotch.add(arm);
  }
  // flat umbrella canopy: overlapping low cylinders
  const top = new THREE.Group(); top.position.y = h * 0.78; g.add(top);
  const n = 5;
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2 + 0.2;
    const rad = i === 0 ? 0 : spread * (0.45 + r() * 0.3);
    const disc = new THREE.Mesh(new THREE.CylinderGeometry(spread * (0.5 + r() * 0.25), spread * (0.42 + r() * 0.2), 0.28 + r() * 0.16, 6), leaf);
    disc.position.set(Math.cos(a) * rad, (r() - 0.5) * 0.22, Math.sin(a) * rad * 0.8);
    top.add(disc);
  }
  const crown = new THREE.Mesh(new THREE.CylinderGeometry(spread * 0.75, spread * 0.6, 0.3, 7), leaf);
  crown.position.y = 0.08; top.add(crown);
  return g;
}

// ---------- rocks, grass tufts, an antelope ----------
export function makeRock(M, { s = 0.6, seed = 1 } = {}) {
  const r = (() => { let x = seed; return () => ((x = (x * 16807) % 2147483647) / 2147483647); })();
  const geo = new THREE.DodecahedronGeometry(s, 0);
  const p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) {
    p.setXYZ(i, p.getX(i) * (0.8 + r() * 0.4), p.getY(i) * (0.5 + r() * 0.3), p.getZ(i) * (0.8 + r() * 0.4));
  }
  geo.computeVertexNormals();
  const m = new THREE.Mesh(geo, M.lam({ color: 0x8b8070 }));
  return m;
}

export function makeTuft(T, M, { s = 0.5, seed = 1, dry = true } = {}) {
  const r = (() => { let x = seed; return () => ((x = (x * 16807) % 2147483647) / 2147483647); })();
  const g = new THREE.Group();
  const mat = M.lam({ color: dry ? 0xc9b566 : 0x8a9c4a, side: THREE.DoubleSide });
  for (let i = 0; i < 5; i++) {
    const blade = new THREE.Mesh(new THREE.ConeGeometry(0.03 * s, 0.55 * s * (0.6 + r() * 0.8), 3), mat);
    const a = r() * Math.PI * 2, rr = r() * 0.12 * s;
    blade.position.set(Math.cos(a) * rr, blade.geometry.parameters.height / 2, Math.sin(a) * rr);
    blade.rotation.set((r() - 0.5) * 0.5, r() * 3, (r() - 0.5) * 0.5);
    g.add(blade);
  }
  return g;
}

export function makeAntelope(T, M) {
  const mat = M.lam({ color: 0xb08a5c });
  const belly = M.lam({ color: 0xe6d6b8 });
  const dark = M.lam({ color: 0x342a22 });
  const g = new THREE.Group();
  const body = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.26, 0.62), mat);
  body.position.y = 0.62; g.add(body);
  const bel = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.08, 0.56), belly);
  bel.position.y = 0.5; g.add(bel);
  const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.07, 0.34, 4), mat);
  neck.position.set(0, 0.82, 0.3); neck.rotation.x = -0.5; g.add(neck);
  const head = new THREE.Group(); head.position.set(0, 0.98, 0.42); g.add(head); g.head = head;
  const skull = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.11, 0.24), mat); head.add(skull);
  const sn = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.07, 0.1), belly); sn.position.set(0, -0.02, 0.15); head.add(sn);
  for (const s of [1, -1]) {
    const horn = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.018, 0.22, 4), dark);
    horn.position.set(s * 0.035, 0.14, -0.02); horn.rotation.x = -0.25; head.add(horn);
    const ear = new THREE.Mesh(new THREE.ConeGeometry(0.03, 0.1, 3), mat);
    ear.position.set(s * 0.08, 0.03, -0.03); ear.rotation.z = -s * 1.1; head.add(ear);
  }
  for (const s of [1, -1]) for (const fb of [1, -1]) {
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.02, 0.52, 4), mat);
    leg.position.set(s * 0.1, 0.28, fb * 0.22); g.add(leg);
  }
  const tail = new THREE.Mesh(new THREE.ConeGeometry(0.03, 0.14, 4), dark);
  tail.position.set(0, 0.66, -0.34); tail.rotation.x = 0.6; g.add(tail);
  const sh = new THREE.Mesh(new THREE.CircleGeometry(0.3, 8),
    M.basic({ color: 0x000000, transparent: true, opacity: 0.2, depthWrite: false }));
  sh.rotation.x = -Math.PI / 2; sh.position.y = 0.008; sh.scale.set(1.3, 0.8, 1); g.add(sh);
  return g;
}
