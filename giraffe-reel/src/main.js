// The renderer: 360x640 canvas, nearest-neighbour upscaled to 1080x1920, captions and fades in DOM.
// window.renderAt(t) draws one frame at t seconds; window.DURATION is the whole film.
import * as THREE from 'three';
import { RW, RH, SCALE, makeMaterials } from './ps1.js';
import { makeTextures } from './textures.js';
import { buildShots } from './shots.js';

const W = RW * SCALE, H = RH * SCALE;

const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(RW, RH, false);          // internal resolution
renderer.toneMapping = THREE.NoToneMapping;
renderer.shadowMap.enabled = true;         // the key light casts; without this every animal floats
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
canvas.style.width = W + 'px';
canvas.style.height = H + 'px';

const T = makeTextures();
const M = makeMaterials();
const timing = window.TIMING;

const film = buildShots({ T, M, timing });
const built = new Map();
const getShot = (i) => {
  if (!built.has(i)) built.set(i, film.shots[i].build({ dur: film.shots[i].end - film.shots[i].start, T, M }));
  return built.get(i);
};

window.DURATION = film.duration;

const capEl = document.getElementById('cap');
const subEl = document.getElementById('sub');
const fadeEl = document.getElementById('fade');

function applyCaption(t) {
  const i = film.captions.findLastIndex((c) => t >= c[0]);
  const c = i >= 0 ? film.captions[i] : null;
  const next = film.captions[i + 1];
  let op = 1;
  if (!c || (c[2] != null && t >= c[2])) op = 0;
  else if (next && t >= next[0] - 0.12) op = (next[0] - t) / 0.12;      // hand over to the next caption
  const text = op > 0 ? c[1] : '';
  capEl.textContent = text;
  capEl.style.opacity = op;
  // the second copy is opt-in through body.subs: it is a still-frame overlay for the page, never
  // part of the render, and it must not inherit #cap's opacity
  if (document.body.classList.contains('subs')) {
    subEl.textContent = text;
    subEl.style.opacity = op;
  } else {
    subEl.textContent = '';
    subEl.style.opacity = 0;
  }
}

// the caption state for a time, so other surfaces (the Colab page) can draw the same caption
window.getCaption = (t) => {
  const i = film.captions.findLastIndex((c) => t >= c[0]);
  const c = i >= 0 ? film.captions[i] : null;
  const next = film.captions[i + 1];
  let op = 1;
  if (!c || (c[2] != null && t >= c[2])) op = 0;
  else if (next && t >= next[0] - 0.12) op = (next[0] - t) / 0.12;
  return { text: op > 0 ? c[1] : '', opacity: Math.max(0, Math.min(1, op)) };
};
window.getFade = (t) => {
  let f = 0;
  for (const [a, b, c2, d] of (film.fades || [])) {
    if (t >= a && t < d) f = Math.max(f, t < b ? (t - a) / (b - a) : t < c2 ? 1 : (d - t) / (d - c2));
  }
  return f;
};

window.renderAt = (t) => {
  let idx = film.shots.findIndex((s) => t >= s.start && t < s.end);
  if (idx < 0) idx = film.shots.length - 1;
  const def = film.shots[idx];
  const shot = getShot(idx);
  const r = shot.update(t - def.start, t) || {};
  const cam = shot.camera;
  // the sky follows the camera; its sun and stars were placed in the stage's own frame
  shot.scene.userData.sky?.position.copy(cam.position);
  cam.aspect = RW / RH;
  cam.updateProjectionMatrix();
  renderer.render(shot.scene, cam);
  applyCaption(t);
  fadeEl.style.opacity = window.getFade(t);   // dip to black at every cut the script marks
  return idx;
};

// every solid surface takes part in the shadow pass: the sky and the glow sprites (basic
// materials) stay out of it, and so does the plain, which would only shadow itself
function shadowify(scene) {
  scene.traverse((o) => {
    if (!o.isMesh || !o.material || o.material.isMeshBasicMaterial) return;
    if (o.userData.ground) return;
    o.castShadow = true;
    o.receiveShadow = true;
  });
}

// pre-build every shot once, so a mid-film frame renders as fast as the first
for (let i = 0; i < film.shots.length; i++) {
  const shot = getShot(i);
  shadowify(shot.scene);
}

window.ready = Promise.race([
  document.fonts.ready.then(() => true),
  new Promise((ok) => setTimeout(() => ok(true), 2500)),   // a font that never loads must not stall a render
]);

const qs = new URLSearchParams(location.search);
if (qs.has('t')) {
  window.ready.then(() => window.renderAt(parseFloat(qs.get('t'))));
} else if (!qs.has('render')) {
  // live preview: click to play; the mixed soundtrack is out/soundtrack.wav next to index.html
  const audio = new Audio('audio_preview.wav');   // tools/build_audio.py copies the mix here
  let t0 = null;
  document.body.addEventListener('click', () => {
    audio.currentTime = 0;
    audio.play().catch(() => {});
    t0 = performance.now();
  });
  const loop = () => {
    const t = t0 ? ((performance.now() - t0) / 1000) % window.DURATION : 0;
    window.renderAt(t);
    requestAnimationFrame(loop);
  };
  window.ready.then(loop);
}
