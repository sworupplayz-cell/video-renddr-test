// The edit: eight shots, 9:16, roughly 30 s. Everything is timed against the voiceover through
// `timing.json` (written by tools/build_timing.py), which gives each shot its start and end.
// Animations use the shot's own duration, so a slower or faster read of the script still works.
import * as THREE from 'three';
import { makeGiraffe, makePerson, makeAcacia, makeRock, makeTuft, makeAntelope } from './giraffe.js';
import { makeStage, makeTreeline, scatter, FOG } from './world.js';
import { ramp, easeInOut, easeOut, lerp, clamp, V, cam, place, drift, kf, frame } from './anim.js';

// ---------- small props ----------
function waterhole(T, M, { r = 2.4 } = {}) {
  const g = new THREE.Group();
  const hole = new THREE.Mesh(new THREE.CircleGeometry(r, 24), M.basic({ map: T.water }));
  hole.rotation.x = -Math.PI / 2; hole.position.y = 0.02; g.add(hole);
  const rim = new THREE.Mesh(new THREE.RingGeometry(r * 0.98, r * 1.18, 24), M.lam({ map: T.dirt, color: 0x8a6440 }));
  rim.rotation.x = -Math.PI / 2; rim.position.y = 0.015; g.add(rim);
  return g;
}

function dust(T, M, { count = 7, size = 0.5, seed = 3 } = {}) {
  const r = scatter(seed);
  const g = new THREE.Group();
  const parts = [];
  const mat = M.basic({ map: T.puff, transparent: true, opacity: 0, depthWrite: false });
  for (let i = 0; i < count; i++) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(size, size), mat.clone());
    const a = r() * Math.PI * 2;
    m.position.set(Math.cos(a) * r() * 0.4, 0.1 + r() * 0.3, Math.sin(a) * r() * 0.4);
    m.rotation.z = r() * 6.28;
    g.add(m);
    parts.push({ m, vx: Math.cos(a) * (0.5 + r()), vy: 0.5 + r() * 0.8, vz: Math.sin(a) * (0.5 + r()), s: 0.6 + r() * 0.8 });
  }
  return { g, parts };
}

function eyes(M) {
  const g = new THREE.Group();
  const mat = M.basic({ color: 0xffdc6a, transparent: true, opacity: 0 });
  for (const s of [-1, 1]) {
    const e = new THREE.Mesh(new THREE.PlaneGeometry(0.05, 0.03), mat);
    e.position.set(s * 0.075, 0, 0);
    g.add(e);
  }
  return g;
}

// a walking cycle for one giraffe; phase in radians, amp 0..1
function walk(g, phase, amp = 1) {
  g.setPose({
    ...g.pose,
    fL: [Math.sin(phase) * 0.34 * amp, 0, 0],
    fR: [Math.sin(phase + Math.PI) * 0.34 * amp, 0, 0],
    bL: [Math.sin(phase + Math.PI) * 0.26 * amp, 0, 0],
    bR: [Math.sin(phase) * 0.26 * amp, 0, 0],
  });
}

export function buildShots({ T, M, timing }) {
  const stage = (opts) => makeStage(T, M, opts);
  const treeline = (seed = 5) => makeTreeline(T, M, { seed });
  const acacia = (o) => makeAcacia(T, M, o);
  const giraffe = (o) => makeGiraffe(T, M, o);
  const rock = (o) => makeRock(M, o);
  const tuft = (o) => makeTuft(T, M, o);
  const antelope = () => makeAntelope(T, M);

  // ================================================================= SHOT 1, the question
  function shot1({ dur }) {
    const s = stage(); const scene = s.scene;
    scene.add(treeline(5));
    const g = giraffe({ legLen: 1.72 }); g.root.position.set(0, 0, 0); g.root.rotation.y = -1.15; scene.add(g.root);
    g.setPose({ neck: [0.22, 0, 0.05], neck2: [-0.2, 0, 0], head: [-0.08, 0.25, 0], tail: [0.3, 0, 0] });
    // a second one further off, half lost in the haze, so we know they are a herd
    const g2 = giraffe({ legLen: 1.62 }); g2.root.position.set(-9, 0, -14); g2.root.rotation.y = -0.9; g2.root.scale.setScalar(0.98); scene.add(g2.root);
    const a1 = acacia({ h: 4.6, spread: 2.2, seed: 2 }); a1.position.set(7.5, 0, -9); scene.add(a1);
    const a2 = acacia({ h: 3.4, spread: 1.7, seed: 6 }); a2.position.set(-13, 0, -8); scene.add(a2);
    for (let i = 0; i < 16; i++) {
      const t = tuft({ s: 0.6 + (i % 5) * 0.2, seed: i + 1 });
      const side = i % 2 ? -1 : 1;
      t.position.set(side * (2.6 + (i % 7) * 0.85), 0, -1.4 - (i % 5) * 1.15);   // behind the subject
      scene.add(t);
    }
    const c = cam(38);
    const head = V(0, 3.5, 0);
    return {
      scene, camera: c,
      update(t) {
        const k = easeInOut(ramp(t, 0, dur));
        const dz = drift(t, 1, 2);
        place(c, [lerp(-3.0, -2.2, k) + dz[0], lerp(1.15, 1.5, k) + dz[1], lerp(6.4, 5.4, k) + dz[2]], [0, 2, 0]);
        frame(c, [0, 0, 0], g.topY(), { fill: 0.74 });     // the whole animal, head to hoof
        // ears flick, tail swishes, a slow breath
        g.j.earL.rotation.z = 0.2 + 0.25 * Math.max(0, Math.sin(t * 2.2));
        g.j.earR.rotation.z = -0.2 - 0.25 * Math.max(0, Math.sin(t * 2.2 + 1.6));
        g.j.tail.rotation.z = 0.35 + 0.12 * Math.sin(t * 1.7);
        g.j.head.rotation.x = -0.08 + 0.03 * Math.sin(t * 1.1);
        return { exposure: 1.0 };
      },
    };
  }

  // ================================================================= SHOT 2, the food is up there
  function shot2({ dur }) {
    const s = stage(); const scene = s.scene;
    scene.add(treeline(9));
    const tree = acacia({ h: 7.2, spread: 3.4, seed: 4 }); tree.position.set(0, 0, 0); scene.add(tree);
    const g = giraffe({ legLen: 1.85 }); g.root.position.set(3.2, 0, 1.2); g.root.rotation.y = 2.5; scene.add(g.root);
    const c = cam(46);
    const leafBits = [];
    {
      const lm = M.lam({ color: 0x5d7639, side: THREE.DoubleSide });
      for (let i = 0; i < 14; i++) {
        const p = new THREE.Mesh(new THREE.PlaneGeometry(0.16, 0.1), lm);
        p.visible = false; scene.add(p); leafBits.push({ p, ph: i * 0.37 });
      }
    }
    // the head is buried in the canopy: the shot starts on leaves and finds the eye
    return {
      scene, camera: c,
      update(t) {
        const k = easeInOut(ramp(t, 0.06 * dur, 0.92 * dur));
        const reach = ramp(t, 0, 0.35 * dur) * 0.35;                 // the neck lifts into the crown
        g.setPose({ neck: [0.16 - reach, 0, 0.14], neck2: [-0.18 + reach * 0.7, 0, 0.12], head: [-0.55, 0.15, 0], tail: [0.3, 0, 0] });
        g.j.head.rotation.x = -0.55 + 0.07 * Math.sin(t * 3.2);      // chewing
        const dz = drift(t, 1, 4);
        const hp = g.headWorld();
        place(c, [lerp(6.6, 5.2, k) + dz[0], lerp(3.4, 3.9, k) + dz[1], lerp(6.2, 4.6, k) + dz[2]],
          [1.2, 3.4, 0.6]);
        // aim between the crown it is eating and its own shoulders: leaves on top, animal below
        frame(c, [1.2, 0, 0.6], 7.4, { fill: 0.8 });
        for (const b of leafBits) {                                    // leaves knocked loose
          const tt = (t * 0.55 + b.ph) % 1;
          const vis = t > 0.25 * dur;
          b.p.visible = vis;
          if (!vis) continue;
          b.p.position.set(2.3 + Math.sin(b.ph * 9) * 1.1, 6.6 - tt * 4.6, 1.2 + Math.cos(b.ph * 5) * 0.9);
          b.p.rotation.set(tt * 6 + b.ph, tt * 4, b.ph * 3);
        }
        return { exposure: 1.02 };
      },
    };
  }

  // ================================================================= SHOT 3, reach = dinner
  function shot3({ dur }) {
    const s = stage(); const scene = s.scene;
    scene.add(treeline(13));
    const gT = giraffe({ legLen: 1.9 }); gT.root.position.set(-1.5, 0, 0); gT.root.rotation.y = 2.15; scene.add(gT.root);
    const gS = giraffe({ legLen: 1.42 }); gS.root.position.set(-4.6, 0, -0.5); gS.root.rotation.y = 1.9; scene.add(gS.root);
    const a = acacia({ h: 7.6, spread: 3.6, seed: 8 }); a.position.set(0.3, 0, -0.4); scene.add(a);
    const an = antelope(); an.position.set(3.4, 0, 1.5); an.rotation.y = 2.6; scene.add(an);
    // the man, standing right beside the tall giraffe so the comparison is the picture
    const man = makePerson(T, M, {}); man.position.set(1.25, 0, 0.9); man.rotation.y = -0.45; scene.add(man);
    const c = cam(44);
    return {
      scene, camera: c,
      update(t) {
        const k = easeInOut(ramp(t, 0, dur));
        const eat = (t * 0.9) % 1;
        gT.setPose({ neck: [0.16 - 0.5 * Math.min(1, eat * 2), 0, 0.18], neck2: [0.25, 0, 0.14], head: [-0.5, 0.2, 0], tail: [0.3, 0, 0] });
        gS.setPose({ neck: [0.16 - 0.15, 0, 0.1], neck2: [-0.15, 0, 0.05], head: [-0.3, 0.35, 0], tail: [0.4, 0, 0] });
        gS.j.head.rotation.x = -0.3 + 0.08 * Math.sin(t * 2.4);
        an.head.rotation.x = -0.5 + 0.1 * Math.sin(t * 3);
        // the man looks up at the head, and raises an arm to point at it
        man.head.rotation.x = -0.42 + 0.05 * Math.sin(t * 1.3);
        const point = ramp(t, 0.15 * dur, 0.45 * dur);
        man.armL.rotation.z = 0.12 + point * 2.05;
        man.armL.rotation.x = -point * 0.5;
        const dz = drift(t, 1, 6);
        // low and close on the man, then tilt up the neck to the head: the reveal is the scale
        const lift = easeInOut(ramp(t, 0.12 * dur, 0.8 * dur));
        place(c, [lerp(-4.6, -5.0, k) + dz[0], lerp(0.9, 2.3, lift) + dz[1], lerp(8.4, 6.6, k) + dz[2]],
          [lerp(0.4, 2.1, lift), lerp(1.5, 3.1, lift), 0.4]);
        // the man at the left of the frame, the neck running up the right: the comparison is the shot.
        // The width is what has to hold both of them on every beat, so it is set generously.
        frame(c, [0.1, 0, 0.4], lerp(2.3, 4.7, lift), { fill: 0.84, bias: 0.04, width: 4.2 });
        return { exposure: 1.0 };
      },
    };
  }

  // ================================================================= SHOT 4, the price of height: drinking
  function shot4({ dur }) {
    const s = stage({ sun: [12, 2.2, -20], sunSize: 5.4 });
    const scene = s.scene;
    s.light.hemi.intensity = 0.85; s.light.key.intensity = 1.7;
    scene.fog = new THREE.Fog(0x6b4636, 20, 60);
    scene.add(treeline(21));
    const wh = waterhole(T, M, { r: 2.6 }); wh.position.set(0.6, 0, -0.4); scene.add(wh);
    const g = giraffe({ legLen: 1.75 }); g.root.position.set(0.6, 0, 0.9); g.root.rotation.y = 3.6; scene.add(g.root);
    const eyesG = eyes(M); eyesG.position.set(5.2, 0.55, -3.4); scene.add(eyesG);
    const c = cam(42);
    return {
      scene, camera: c,
      update(t) {
        const k = easeInOut(ramp(t, 0, dur));
        // splayed front legs, neck folded down to the water
        g.setPose({
          neck: [-1.05, 0, 0.1], neck2: [-0.55, 0, 0.05], head: [-0.5, 0, 0],
          fL: [0.28, 0, 0.32], fR: [0.28, 0, -0.32], bL: [-0.05, 0, 0], bR: [-0.02, 0, 0],
          tail: [0.2, 0, 0.2],
        });
        g.j.head.rotation.x = -0.5 + 0.05 * Math.sin(t * 1.4);
        eyesG.children.forEach((e, i) => { e.material.opacity = 0.55 + 0.25 * Math.sin(t * 1.1 + i); });
        eyesG.lookAt(c.position);
        const dz = drift(t, 0.8, 3);
        place(c, [lerp(4.6, 3.7, k) + dz[0], lerp(0.75, 0.95, k) + dz[1], lerp(5.4, 4.3, k) + dz[2]],
          [lerp(0.9, 0.8, k), lerp(1.5, 1.35, k), 0]);
        return { exposure: 0.92 };
      },
    };
  }

  // ================================================================= SHOT 5, the pump (2 lines: the heart + the fire hose)
  function shot5({ dur }) {
    const s = stage({ sun: [10, 3, -16] });
    const scene = s.scene;
    s.light.hemi.intensity = 1.0;
    scene.add(treeline(17));
    const g = giraffe({ legLen: 1.8 }); g.root.position.set(0, 0, 0); g.root.rotation.y = 2.7; scene.add(g.root);
    const a = acacia({ h: 5.6, spread: 2.4, seed: 11 }); a.position.set(-13, 0, -11); scene.add(a);

    // the diagram layer: a glowing heart on the chest and a column of light up the neck
    const heart = new THREE.Group();
    const hm = new THREE.Mesh(new THREE.IcosahedronGeometry(0.24, 1), M.basic({ color: 0x8a1d22, transparent: true, opacity: 0.9 }));
    hm.scale.set(1, 1.15, 0.7); heart.add(hm);
    const glow = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 1.5), M.basic({ map: T.glowRed, transparent: true, opacity: 0.55, depthWrite: false }));
    heart.add(glow);
    scene.add(heart);

    // a red pipe that follows the neck, with bright slugs of "blood" marching up it
    // the pipe is drawn neck-segment by neck-segment, so it lies along the animal's neck instead
    // of cutting a straight chord through the air beside it
    const pipe = new THREE.Group(); scene.add(pipe);
    const tubeMat = M.basic({ color: 0x8f1f26, transparent: true, opacity: 0.9 });
    const segs = [];
    for (let i = 0; i < 2; i++) {
      const t = new THREE.Mesh(new THREE.CylinderGeometry(0.026, 0.03, 1, 5), tubeMat);
      pipe.add(t); segs.push(t);
    }
    const slugs = [];
    for (let i = 0; i < 6; i++) {
      const sl = new THREE.Mesh(new THREE.CylinderGeometry(0.042, 0.042, 0.13, 5), M.basic({ color: 0xff6a52 }));
      sl.visible = false; pipe.add(sl); slugs.push(sl);
    }
    const c = cam(40);
    const chestW = new THREE.Vector3(), headW = new THREE.Vector3();
    const nA = new THREE.Vector3(), nB = new THREE.Vector3(), nC = new THREE.Vector3();
    const UP = V(0, 1, 0);
    // one cylinder stretched between two points
    const span = (mesh, a, b2) => {
      const d = b2.clone().sub(a);
      mesh.position.copy(a).addScaledVector(d, 0.5);
      mesh.scale.set(1, Math.max(0.001, d.length()), 1);
      mesh.quaternion.setFromUnitVectors(UP, d.clone().normalize());
      return d;
    };
    return {
      scene, camera: c,
      update(t) {
        const p = clamp(t / dur);
        // the animal breathes, and the beat gets harder as the camera climbs
        const beatT = t * (1.6 + 1.6 * p);
        const beat = Math.pow(Math.max(0, Math.sin(beatT * Math.PI * 2)), 6);
        // a slow neck swing, so the shot has a moving silhouette as well as the diagram
        const sway = 0.10 * Math.sin(t * 0.9);
        g.setPose({ neck: [0.2 + sway, 0, 0.06], neck2: [-0.2 - sway * 0.7, 0, 0], head: [-0.1, 0.1, 0], tail: [0.32, 0, 0] });
        g.j.head.rotation.x = -0.1 + 0.02 * Math.sin(t);
        g.root.updateMatrixWorld(true);
        chestW.copy(g.j.body.localToWorld(V(0, 0.12, 0.30)));
        headW.copy(g.j.head.localToWorld(V(0, 0.02, 0.10)));
        // the neck's own joints: shoulder -> neckB -> head. The pipe rides these.
        nA.copy(g.j.neck.localToWorld(V(0, 0.04, -0.02)));
        nB.copy(g.j.neck2.localToWorld(V(0, 0.02, -0.01)));
        nC.copy(g.j.head.localToWorld(V(0, -0.10, -0.02)));
        heart.position.copy(chestW);
        heart.scale.setScalar(0.55 + 0.3 * beat);
        glow.scale.setScalar(0.55 + 0.3 * beat);
        glow.material.opacity = 0.3 + 0.4 * beat;
        // the two segments of the pipe, up the neck
        span(segs[0], nA, nB);
        span(segs[1], nB, nC);
        // slugs march shoulder -> head along the two segments
        const path = [nA, nB, nC];
        const segLen = [nA.distanceTo(nB), nB.distanceTo(nC)];
        const total = segLen[0] + segLen[1];
        for (let i = 0; i < slugs.length; i++) {
          const u = ((beatT * 0.42 + i / slugs.length) % 1) * total;
          slugs[i].visible = p > 0.14;
          const a = u <= segLen[0] ? nA : nB;
          const b2 = u <= segLen[0] ? nB : nC;
          const f = (u <= segLen[0] ? u : u - segLen[0]) / Math.max(0.001, u <= segLen[0] ? segLen[0] : segLen[1]);
          // a small outward offset so the blood reads against the fur, not inside it
          const side = V(0.055, 0, 0.055);
          slugs[i].position.copy(a).lerp(b2, f).add(side);
          slugs[i].quaternion.copy(segs[u <= segLen[0] ? 0 : 1].quaternion);
          slugs[i].scale.setScalar(0.65 + 0.5 * Math.sin(Math.min(1, f) * Math.PI));
        }
        // camera: low on the chest, then a crane up the neck for the second line
        const k1 = easeInOut(ramp(t, 0.42 * dur, 0.8 * dur));
        const k2 = easeInOut(ramp(t, 0, 0.4 * dur));
        const dz = drift(t, 0.6, 7);
        const chestCam = V(3.5, 1.55, 3.2), headCamA = V(3.1, 2.7, 2.9), headCamB = V(2.6, 3.5, 2.4);
        const pos = [0, 1, 2].map((i) => lerp(lerp(chestCam.getComponent(i), headCamA.getComponent(i), k2), headCamB.getComponent(i), k1));
        place(c, [pos[0] + dz[0], pos[1] + dz[1], pos[2] + dz[2]], [chestW.x, chestW.y, chestW.z]);
        // then keep chest and head both inside the top and bottom of the frame
        const mid = chestW.clone().lerp(headW, 0.5);
        const low = Math.min(chestW.y, headW.y) - 0.3;
        frame(c, [mid.x, low, mid.z], Math.abs(headW.y - chestW.y) + 1.25, { fill: 0.82 });
        return { exposure: 0.95 + 0.05 * beat };
      },
    };
  }

  // ================================================================= SHOT 6, necking
  function shot6({ dur }) {
    const s = stage({ sun: [-14, 2.6, -12] }); const scene = s.scene;
    scene.add(treeline(23));
    // a wider pair, both turned side-on to the camera, so the neck arcs read across the frame
    const A = giraffe({ legLen: 1.8 }); A.root.position.set(-1.6, 0, 0); A.root.rotation.y = Math.PI / 2; scene.add(A.root);
    const B = giraffe({ legLen: 1.74 }); B.root.position.set(1.6, 0, 0.1); B.root.rotation.y = -Math.PI / 2; scene.add(B.root);
    const cs = dust(T, M, { count: 9, size: 0.9, seed: 4 }); cs.g.position.set(1.1, 0, 0); scene.add(cs.g);
    const c = cam(34);
    const IMPACT = 0.56;   // fraction of the shot where the necks land
    return {
      scene, camera: c,
      update(t) {
        const p = clamp(t / dur);
        // wind up slowly, land at IMPACT in slow motion, then recover
        const swing = kf(p, [[0, 0], [0.32, -0.55], [0.46, 0.5], [IMPACT, 1.15], [IMPACT + 0.14, 1.1], [0.85, 0.35], [1, 0.3]]);
        const lean = kf(p, [[0, 0], [0.4, -0.05], [IMPACT, 0.1], [1, 0.04]]);
        // A hauls its neck up and back, then lashes it down and across; B braces and is hit.
        const wind = Math.max(0, -swing), lash = Math.max(0, swing);
        A.setPose({
          neck: [0.25 - 0.55 * wind + 0.75 * lash, 0.10, 0.30 - 0.55 * lash],
          neck2: [-0.10 - 0.55 * wind + 0.35 * lash, 0, 0.22 - 0.5 * lash],
          head: [-0.15 - 0.25 * wind + 0.3 * lash, 0, 0.15 - 0.4 * lash],
          tail: [0.2, 0, 0], body: [lean, 0, 0], fL: [0.1, 0, 0], fR: [-0.08, 0, 0],
        });
        B.setPose({
          neck: [0.20 + 0.18 * lash, -0.10, -0.28 + 0.22 * lash],
          neck2: [-0.15 - 0.30 * lash, 0, -0.22 + 0.16 * lash],
          head: [-0.10 - 0.22 * lash, 0, -0.15 + 0.3 * lash],
          tail: [0.4, 0, 0], body: [lean * 0.6, 0, 0], fL: [-0.06, 0, 0], fR: [0.09, 0, 0],
        });
        const hit = clamp((p - IMPACT) / 0.22);
        for (const d of cs.parts) {
          d.m.material.opacity = Math.max(0, 0.75 * (1 - hit) * clamp((p - IMPACT + 0.06) / 0.08));
          d.m.position.set(d.m.position.x + d.vx * 0.02, 0.15 + d.vy * hit * 1.2, d.m.position.z + d.vz * 0.02);
          d.m.scale.setScalar(1 + hit * 2.2 * d.s);
          d.m.lookAt(c.position);
        }
        const sh = hit < 0.4 ? Math.sin(hit * 30) * 0.035 * (1 - hit) : 0;
        const dz = drift(t, 1, 8);
        place(c, [4.6 + dz[0] + sh, 2.0 + dz[1] + sh * 0.6, 5.6 + dz[2]], [0, 2.7, 0.05]);
        frame(c, [0, 0, 0.05], 4.6, { fill: 0.86, width: 4.6 });
        return { exposure: 0.97 };
      },
    };
  }

  // ================================================================= SHOT 7, the mother and the newborn
  function shot7({ dur }) {
    const s = stage({ sun: [8, 2.8, -14] }); const scene = s.scene;
    scene.add(treeline(29));
    const mom = giraffe({ legLen: 1.82 }); mom.root.position.set(-0.9, 0, -0.2); mom.root.rotation.y = 1.25; scene.add(mom.root);
    const calf = giraffe({ legLen: 0.72, bodyLen: 0.62, tall: -0.22 }); calf.root.position.set(0.9, 0, 0.4); calf.root.rotation.y = 1.7; scene.add(calf.root);
    const c = cam(40);
    return {
      scene, camera: c,
      update(t) {
        const p = clamp(t / dur);
        // calf pushes itself up over the second line
        const up = ramp(t, 0.34 * dur, 0.62 * dur);
        const wob = Math.sin(t * 7.5) * 0.06 * up * (1 - ramp(t, 0.62 * dur, 0.95 * dur));
        calf.root.rotation.z = wob;
        calf.root.position.y = -0.55 * (1 - easeOut(up));
        calf.setPose({ neck: [0.3 - 0.25 * up, 0.1, 0.1], neck2: [-0.3 + 0.2 * up, 0, 0], head: [-0.2, 0.3, 0], fL: [0.5 * (1 - up), 0, 0], fR: [0.6 * (1 - up), 0, 0], bL: [-0.3 * (1 - up), 0, 0], bR: [-0.25 * (1 - up), 0, 0], tail: [0.5, 0, 0] });
        calf.j.earL.rotation.z = 0.3 + 0.2 * Math.sin(t * 3.1);
        calf.j.earR.rotation.z = -0.3 - 0.2 * Math.sin(t * 3.1 + 1.2);
        // the mother's head comes down and nudges the calf's back at the "nudge" beat
        const nudge = Math.sin(clamp((t - 0.22 * dur) / (0.35 * dur)) * Math.PI);
        mom.setPose({ neck: [0.2 + 0.55 * nudge, 0.05, 0.05], neck2: [-0.2 - 0.4 * nudge, 0, 0], head: [-0.2, 0.15, 0], tail: [0.3, 0, 0] });
        mom.j.head.rotation.x = -0.2 - 0.25 * nudge;
        const dz = drift(t, 0.8, 9);
        place(c, [lerp(4.4, 3.9, easeInOut(p)) + dz[0], lerp(1.45, 1.25, p) + dz[1], lerp(4.6, 4.2, p) + dz[2]], [0, 1.6, 0.1]);
        frame(c, [0, 0, 0.1], 4.35, { fill: 0.88, width: 3.4 });
        return { exposure: 1.02 };
      },
    };
  }

  // ================================================================= SHOT 8, payoff: silhouettes against the sun
  function shot8({ dur }) {
    const s = stage({ sun: [1, 1.55, -26], sunSize: 9 });
    const scene = s.scene;
    s.light.key.intensity = 1.5; s.light.hemi.intensity = 0.9;
    scene.fog = new THREE.Fog(0xa9683f, 30, 90);
    const g = giraffe({ legLen: 1.86 }); g.root.position.set(-0.4, 0, 0); g.root.rotation.y = 1.55; scene.add(g.root);
    const calf = giraffe({ legLen: 0.95, bodyLen: 0.7, tall: -0.16 }); calf.root.position.set(-2.6, 0, 0.6); calf.root.rotation.y = 1.62; scene.add(calf.root);
    const a = acacia({ h: 5.8, spread: 3.0, seed: 14 }); a.position.set(-8.5, 0, -16); scene.add(a);
    const a2 = acacia({ h: 4.2, spread: 2.2, seed: 18 }); a2.position.set(7.5, 0, -20); scene.add(a2);
    scene.add(treeline(31));
    const c = cam(30);
    return {
      scene, camera: c,
      update(t) {
        const p = clamp(t / dur);
        const walkP = t * 2.2;
        walk(g, walkP, 0.6);
        g.j.neck.rotation.x = 0.2 + 0.04 * Math.sin(walkP * 0.5);
        g.j.tail.rotation.z = 0.32 + 0.1 * Math.sin(t * 2.4);
        walk(calf, walkP + 0.7, 0.7);
        calf.root.rotation.z = 0.02 * Math.sin(walkP);
        g.root.position.x = -1.0 + p * 0.9;
        calf.root.position.x = -3.2 + p * 1.0;
        const dz = drift(t, 1, 11);
        place(c, [lerp(2.0, 2.2, p) + dz[0], lerp(1.4, 1.6, p) + dz[1], lerp(6.2, 5.4, p) + dz[2]], [0, 2.4, 0]);
        // the payoff holds the pair large against the sunset: silhouettes, not dots on a horizon
        frame(c, [-0.8, 0, 0], 4.7, { fill: 0.9, width: 4.2 });
        return { exposure: 1.06 };
      },
    };
  }

  const makers = [shot1, shot2, shot3, shot4, shot5, shot6, shot7, shot8];
  // timing.json: { shots: [{start, end}], captions, duration, sfx }
  return {
    duration: timing.duration,
    captions: timing.captions,
    sfx: timing.sfx || [],
    shots: timing.shots.map((sh, i) => ({ start: sh.start, end: sh.end, build: makers[i] })),
  };
}
