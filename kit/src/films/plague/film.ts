// The starter film: one place, one actor, four shots (the first two joined into one camera move), 8.5 s, in a day
// look and a night look (StarterDay and StarterNight run this same file). A TEMPLATE to start a new film from: the machinery is the worked example's
// (films/mill/film.ts) cut to the minimum; the place, the actor and the shots are placeholders.
// Change for your story (marked YOURS): W (your words), the cast in the constructor, the shot list, and the light
// in looks.ts and the sets in world.ts.
// Keep: the Shot fields, the camera helpers, join(), frame()'s motion blur and dissolves, the ink pass and the grade.
import * as THREE from 'three';
import { Core, DEFAULT_GRADE, Grade } from '../../engine/core';
import { Actor, Pose } from '../../engine/cast';
import { Sky } from '../../engine/sky';
import { easeInOutCubic, easeInOutSine, easeOutCubic, lerp, noise1, remap, smoothstep } from '../../engine/util';
import { Word } from '../../types';
import { buildWorld, LAMP, MARK, MOON_SKY, SHRINE_CENTER, STAGE_POS, World } from './world';
import { EnvKind, Look, LOOKS, Mode, skyLight, TRIM } from './looks';
import words from './words.json';

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const D = 9 / 30; // a dissolve's length: 9 frames (mill round 94: the reference's are 5 to 9)
/** fov is vertical, in degrees. A 9x16 frame is 0.56 as wide as it is tall: line things up in depth, not side by side. */
export interface Cam { pos: THREE.Vector3; tgt: THREE.Vector3; fov?: number; roll?: number }

// ---------------------------------------------------------------- shots
export interface Shot {
  id: string; // a name you'll recognise in the logs
  a: number; // start and end, seconds: always from W
  b: number;
  dissolve?: boolean; // comes in on a dissolve of D (else a cut): keep them for changes of place
  look: Look;
  cam: (t: number) => Cam;
  act?: (t: number, f: Film) => void; // place the cast (f.put) and move anything that moves
  blur?: number; // motion-blur subframes at quality 1 (default 2, raised on fast moves)
  shutter?: number; // in frames; unset = adaptive (blur only on fast moves)
  shutterMax?: number; // a ceiling on the adaptive shutter: a face stays readable through a fast move
  grade?: (t: number) => Partial<Grade>; // on top of the look's grade
  aperture?: number; // depth of field (0, the default, is off); the focus is where the camera aims
  hand?: number; // the handheld wobble's strength (1 = default, 0 = locked off)
  focus?: (t: number) => number; // a focus distance override, metres
  part?: (t: number) => Shot; // set by join(): the part on screen at t, for its look, action, lens and handheld
  mix?: (t: number) => { A: Shot; B: Shot; k: number } | null; // set by join(): inside the move, both parts and how far along
}

// ---------------------------------------------------------------- joins: two shots as one camera move
// The reference's cut rate is usually far under one cut per line (the worked example's reference 5.5 to 21 a minute;
// a starter film that cuts on every line measured 36). A join turns a cut into a camera move: shot A until `at`, then
// a move of `blend` seconds into shot B, the cast switching to B's places at `at`, inside the move's motion blur.
// What reverse-video's cut detector still counts as a cut (all found by measuring, none visible on stills):
// - a move under about 0.7 s (a 0.3 s whip measured as a hard cut): keep `blend` at 0.7 to 1.4 s;
// - the light switching in one frame inside a smooth move: here the whole look blends inside the move (every light,
//   the cast's tint, the fog, bloom, depth of field and the grade), so give each shot its own look freely;
// - someone vanishing in front of the lens when the cast switch: put the same people in both shots, or keep the
//   path clear of them (`lift` cranes the camera over heads on the way);
// - a camera that turns 100 degrees or more: a slid aim point passes under the lens and the move looks at the floor;
//   `turn` turns the camera on the short arc instead. Only where the aims are far apart: turning every join made
//   more hard cuts, not fewer.
// Check a join on the measured render (scripts/cutspots.py on its work folder, or the detector's cut list), never on
// stills: three rounds of a test film "passed" on stills a few frames apart and the detector still counted the cut.
/** Two shots as one camera move into B, centred on `at` (seconds, from W). */
function join(A: Shot, B: Shot, at: number, blend = 0.9, lift = 0, turn = false): Shot {
  const cam = (t: number): Cam => {
    if (t <= at - blend / 2) return A.cam(t);
    if (t >= at + blend / 2) return B.cam(t);
    const k = easeInOutCubic(remap(t, at - blend / 2, at + blend / 2));
    const ca = A.cam(t);
    const cb = B.cam(t);
    const pos = ca.pos.clone().lerp(cb.pos, k);
    pos.y += lift * Math.sin(Math.PI * k); // a crane over heads on the way
    const da = ca.tgt.clone().sub(ca.pos);
    const db = cb.tgt.clone().sub(cb.pos);
    let tgt = ca.tgt.clone().lerp(cb.tgt, k);
    if (turn && da.angleTo(db) > 1.75) {
      // yaw on the short arc, pitch and aim distance, from the moving camera
      const la = da.length();
      const lb = db.length();
      const ya = Math.atan2(da.x, da.z);
      let dy = Math.atan2(db.x, db.z) - ya;
      while (dy > Math.PI) dy -= 2 * Math.PI;
      while (dy < -Math.PI) dy += 2 * Math.PI;
      const yaw = ya + dy * k;
      const pitch = lerp(Math.asin(da.y / la), Math.asin(db.y / lb), k);
      tgt = pos.clone().add(V(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch)).multiplyScalar(lerp(la, lb, k)));
    }
    return { pos, tgt, fov: lerp(ca.fov ?? 50, cb.fov ?? 50, k), roll: lerp(ca.roll ?? 0, cb.roll ?? 0, k) };
  };
  const mix = (t: number): { A: Shot; B: Shot; k: number } | null => {
    if (Math.abs(t - at) < blend / 2) return { A, B, k: easeInOutCubic(remap(t, at - blend / 2, at + blend / 2)) };
    const x = t < at ? A : B;
    return x.mix ? x.mix(t) : null;
  };
  // a joined shot can join again: part and mix look inside
  const part = (t: number): Shot => {
    const x = t < at ? A : B;
    return x.part ? x.part(t) : x;
  };
  return { ...A, id: `${A.id} + ${B.id}`, b: B.b, dissolve: A.dissolve, cam, part, mix, blur: Math.max(A.blur ?? 2, B.blur ?? 2, 3) };
}
/** Join the shot whose id starts with `id` to the one after it, in place. */
function joinAt(L: Shot[], id: string, at: number, blend = 0.9, lift = 0, turn = false) {
  const i = L.findIndex((x) => x.id.startsWith(id));
  if (i < 0 || i + 1 >= L.length) throw new Error(`starter: no shot "${id}" with a shot after it to join`);
  L.splice(i, 2, join(L[i], L[i + 1], at, blend, lift, turn));
}

// ---------------------------------------------------------------- camera helpers. mill also has bez (a curved move),
// keyPath (one camera through many keyframes) and shake (impacts): copy them from films/mill/film.ts as you need them
/** A straight move from p0 to p1 between times a and b. */
function move(t: number, a: number, b: number, p0: THREE.Vector3, p1: THREE.Vector3, ease = easeInOutCubic) {
  return p0.clone().lerp(p1, ease(remap(t, a, b)));
}
/** A slow gimbal drift: a little life in a camera that would otherwise sit still. */
function drift(p: THREE.Vector3, t: number, k = 1) {
  return p.clone().add(V(noise1(t * 0.6, 11) * 0.03 * k, noise1(t * 0.5, 12) * 0.02 * k, noise1(t * 0.55, 13) * 0.03 * k));
}
/** Handheld: a small aim and roll wobble at 2 to 6 Hz, the same angle near or far. renderShot applies it to every
 *  shot at the shot's `hand` (mill: the reference's frame-to-frame jitter is 0.5 to 2.5% of the frame's width). */
function handheld(c: Cam, t: number, k = 1) {
  const d = c.pos.distanceTo(c.tgt);
  const a = 0.006 * k;
  const yaw = (noise1(t * 2.4, 21) + 0.6 * noise1(t * 5.5, 22)) * a;
  const pitch = (noise1(t * 2.2, 23) + 0.6 * noise1(t * 4.7, 24)) * a * 0.8;
  const fw = c.tgt.clone().sub(c.pos).normalize();
  const r = fw.clone().cross(V(0, 1, 0)).normalize();
  const u = r.clone().cross(fw).normalize();
  c.tgt = c.tgt.clone().addScaledVector(r, yaw * d).addScaledVector(u, pitch * d);
  c.roll = (c.roll ?? 0) + noise1(t * 1.2, 25) * 0.005 * k;
  return c;
}

// ---------------------------------------------------------------- the word times we cut on (YOURS: your words)
const WORDS = words as Word[];
/** When the nth saying of a word starts, in words.json. It throws if the word isn't there: after a new script or take,
 *  fix W and every shot follows (each shot's a, b and action times come from W, never from raw seconds). */
function at(w: string, n = 0) {
  const hit = WORDS.filter((x) => x.w === w)[n];
  if (!hit) throw new Error(`starter: "${w}" (#${n}) is not in words.json: update W in film.ts`);
  return hit.s;
}
const W = {
  open: 0,
  notCel: at('But', 0),
  gaveOut: at('gave'),
  stranger: at('And', 0),
  weeks: at('Within'),
  musicians: at('They'),
  shrine: at('Eventually'),
  strangest: at('But', 2),
  townFull: at('A', 1),
  end: WORDS[WORDS.length - 1].e + 0.65,
};
export const DURATION = W.end;

/** Lip sync on the words (mill's viseme): a new mouth shape every 2 frames inside a word (1 closed smile, 2 small open,
 *  3 teeth, 4 "O"), a closed smile between. Only for a character saying the words; a narrator off screen needs none. */
function mouth(t: number) {
  for (const x of WORDS) {
    if (t < x.s - 0.03 || t >= x.e) continue;
    const k = Math.floor((t - x.s + 0.03) * 15);
    const h = Math.abs(Math.sin(k * 12.9898 + x.s * 78.233) * 43758.5453) % 1;
    return k === 0 ? 2 : h < 0.4 ? 3 : h < 0.65 ? 2 : h < 0.85 ? 4 : 1;
  }
  return 1;
}

const HEAD = MARK.clone().add(V(0, 1.24, 0)); // the host's face: a 1.5 m actor's head centre is at 0.82 of his height
const WALK_TO = V(1.75, 0, 2.05); // where he walks to in shot 3, towards the lamp post

/** Helper: energetic uncontrollable dancing pose (no mouth lip-sync — pure 3rd-person storytelling). */
function dancePose(t: number, phase: number, speed = 1): Pose {
  const s = t * 5.2 * speed + phase;
  return {
    face: Math.sin(s * 0.5) > 0.2 ? 'determined' : 'neutral',
    arms: Math.sin(s) > 0 ? 'up' : 'shrug',
    armsFrom: 'down',
    armsK: 1,
    walk: t * 2.6 * speed + phase,
    bob: Math.abs(Math.sin(s)) * 14,
    tilt: Math.sin(s * 0.8) * 0.22,
    turn: Math.sin(s * 0.4) * 0.5,
  };
}

/** Helper: collapsed/exhausted pose on the cobblestones. */
function collapsedPose(): Pose {
  // A large whole-body lean rotates the head beyond the actor's 512 px canvas and slices it vertically.
  // A low, shortened slump with a lolling head reads as collapsed without clipping any part of the sprite.
  return { face: 'sleepy', arms: 'down', tilt: 0.45, lean: 0.08, squash: 0.82, bob: -18 };
}

/** The 8-shot cinematic 3rd-person storytelling list for DancingPlague (56 s). */
function shots(L: Look): Shot[] {
  const S: Shot[] = [
    {
      // Shot 1: Wide twilight crane down the 1518 European street as the lone woman walks out & begins dancing
      id: 'wide: 1518 European town street',
      a: W.open, b: W.notCel, look: L,
      hand: 0.35,
      cam: (t) => {
        const k = easeInOutSine(remap(t, W.open, W.notCel + 0.3));
        return {
          pos: drift(V(4.2, 4.2, 11.5).lerp(V(1.8, 1.8, 5.8), k), t),
          tgt: V(0, 2.2, -2.0).lerp(V(0, 1.1, 1.0), k),
          fov: lerp(54, 46, k),
        };
      },
      act: (t, f) => {
        f.world.stage.visible = false;
        const walkK = easeInOutSine(remap(t, W.open + 2.0, W.notCel - 0.5));
        const pos = V(lerp(-3.2, 0, walkK), 0, lerp(1.2, 1.5, walkK));
        f.put('woman', pos, walkK < 0.85 ? { face: 'neutral', arms: 'down', walk: t * 1.6, turn: 0.4 } : dancePose(t, 0, 0.8));
      },
    },
    {
      // Shot 2: Tight tracking shot — she can't stop dancing until her body finally gives out & collapses!
      id: 'woman: dancing until collapse',
      a: W.notCel, b: W.stranger, look: L,
      aperture: 3.5,
      shutterMax: 0.25,
      hand: 1.2,
      cam: (t) => {
        const dropK = smoothstep(W.gaveOut - 0.1, W.gaveOut + 0.5, t);
        return {
          pos: move(t, W.notCel, W.stranger, V(1.6, 1.5, 4.0), V(1.2, lerp(1.4, 0.85, dropK), 3.3), easeInOutSine),
          tgt: V(0, lerp(1.1, 0.45, dropK), 1.5),
          fov: 42,
        };
      },
      act: (t, f) => {
        f.world.stage.visible = false;
        const collapsed = t >= W.gaveOut;
        const y = collapsed ? -0.45 * smoothstep(W.gaveOut, W.gaveOut + 0.45, t) : 0;
        f.put('woman', V(0, y, 1.5), collapsed ? collapsedPose() : dancePose(t, 0, 1.25));
      },
    },
    {
      // Shot 3: More people step into the street and start joining her
      id: 'joining: more townsfolk enter',
      a: W.stranger, b: W.weeks, look: L, dissolve: true,
      hand: 0.9,
      cam: (t) => ({
        pos: move(t, W.stranger, W.weeks, V(-2.8, 1.7, 5.5), V(-1.6, 2.0, 6.8), easeInOutSine),
        tgt: V(0, 1.2, 0.5),
        fov: 50,
      }),
      act: (t, f) => {
        f.world.stage.visible = false;
        f.put('woman', V(0, 0, 1.5), dancePose(t, 0, 1.1));
        const k1 = easeInOutSine(remap(t, W.stranger + 0.3, W.weeks - 0.5));
        f.put('d1', V(lerp(-3.5, -1.6, k1), 0, 0.8), dancePose(t, 1.3, 1.0));
        f.put('d2', V(lerp(3.6, 1.7, k1), 0, 0.4), dancePose(t, 2.7, 1.15));
        f.put('d3', V(lerp(-2.5, -0.8, k1), 0, -1.4), dancePose(t, 4.1, 0.95));
      },
    },
    {
      // Shot 4: Hundreds dancing uncontrollably in the streets, some collapsed from exhaustion
      id: 'crowd: streets filled with dancers',
      a: W.weeks, b: W.musicians, look: L,
      hand: 1.35,
      cam: (t) => ({
        pos: move(t, W.weeks, W.musicians, V(3.2, 3.8, 7.8), V(-2.6, 3.2, 6.2), easeInOutSine),
        tgt: V(0, 1.1, -1.2),
        fov: 56,
      }),
      act: (t, f) => {
        f.world.stage.visible = false;
        f.put('woman', V(0, 0, 1.2), dancePose(t, 0, 1.35));
        f.put('d1', V(-2.0, 0, 0.4), dancePose(t, 1.1, 1.4));
        f.put('d2', V(1.9, 0, 0.2), dancePose(t, 2.4, 1.3));
        f.put('d3', V(-1.1, 0, -2.0), dancePose(t, 3.8, 1.45));
        f.put('d4', V(1.4, 0, -2.4), dancePose(t, 5.2, 1.25));
        // Two exhausted dancers collapsed on the cobblestones
        f.put('d5', V(-2.4, -0.45, -1.0), collapsedPose());
        f.put('d6', V(2.3, -0.45, 1.8), collapsedPose());
      },
    },
    {
      // Shot 5: Authorities bring musicians on a wooden stage — situation becomes more disturbing
      id: 'musicians: wooden stage in the square',
      a: W.musicians, b: W.shrine, look: L, dissolve: true,
      hand: 1.2,
      cam: (t) => ({
        pos: move(t, W.musicians, W.shrine, V(2.4, 2.2, 2.8), V(0.8, 1.8, -0.8), easeInOutSine),
        tgt: STAGE_POS.clone().add(V(0, 1.4, 0)),
        fov: 52,
      }),
      act: (t, f) => {
        f.world.stage.visible = true;
        // Musicians playing energetically on stage
        f.put('m1', STAGE_POS.clone().add(V(-0.7, 0.65, 0.2)), { face: 'determined', arms: Math.sin(t * 10) > 0 ? 'up' : 'point', bob: Math.sin(t * 10) * 6, turn: 0.2 });
        f.put('m2', STAGE_POS.clone().add(V(1.1, 0.65, 0.1)), { face: 'smirk', arms: Math.sin(t * 9 + 1) > 0 ? 'shrug' : 'up', bob: Math.sin(t * 9) * 6, turn: -0.2 });
        // Frantic crowd dancing in front of the stage
        f.put('woman', V(-1.4, 0, -2.2), dancePose(t, 0, 1.55));
        f.put('d1', V(0.2, 0, -2.5), dancePose(t, 1.7, 1.6));
        f.put('d2', V(1.6, 0, -2.0), dancePose(t, 3.1, 1.5));
        f.put('d3', V(-0.6, 0, -0.8), dancePose(t, 4.5, 1.5));
      },
    },
    {
      // Shot 6: Candlelit stone religious shrine — somber, eerie atmosphere
      id: 'shrine: candlelit stone sanctuary',
      a: W.shrine, b: W.strangest, look: L, dissolve: true,
      hand: 0.45,
      cam: (t) => ({
        pos: move(t, W.shrine, W.strangest, SHRINE_CENTER.clone().add(V(2.8, 2.2, 5.2)), SHRINE_CENTER.clone().add(V(-1.2, 1.8, 4.2)), easeInOutSine),
        tgt: SHRINE_CENTER.clone().add(V(0, 1.6, -1.2)),
        fov: 48,
      }),
      act: (t, f) => {
        f.world.stage.visible = false;
        f.put('woman', SHRINE_CENTER.clone().add(V(0, 0.4, 0.2)), { face: 'sleepy', arms: 'down', tilt: 0.08, turn: 0 });
        f.put('d1', SHRINE_CENTER.clone().add(V(-1.3, 0.25, 1.0)), { face: 'neutral', arms: 'down', turn: 0.25 });
        f.put('d2', SHRINE_CENTER.clone().add(V(1.3, 0.25, 1.0)), { face: 'neutral', arms: 'down', turn: -0.25 });
      },
    },
    {
      // Shot 7: Haunting return to the 1518 street — nobody knows what caused it
      id: 'mystery: lone dancer in the lantern light',
      a: W.strangest, b: W.townFull, look: L, dissolve: true,
      hand: 0.6,
      cam: (t) => ({
        pos: move(t, W.strangest, W.townFull, V(-2.2, 1.4, 5.2), V(2.0, 1.6, 4.8), easeInOutSine),
        tgt: V(0, 1.2, 0.5),
        fov: 46,
      }),
      act: (t, f) => {
        f.world.stage.visible = false;
        f.put('woman', V(0, 0, 0.8), dancePose(t, 0, 0.9));
        f.put('d1', V(-1.8, 0, -2.5), dancePose(t, 2.0, 0.85));
        f.put('d2', V(1.8, 0, -3.2), dancePose(t, 3.5, 0.85));
      },
    },
    {
      // Shot 8: Epic closing crane up & pull-back over the moonlit 1518 European town
      id: 'end: moonlit 1518 town pull-back',
      a: W.townFull, b: W.end, look: L,
      hand: 0.35,
      cam: (t) => ({
        pos: move(t, W.townFull, W.end + 0.3, V(2.6, 2.0, 6.5), V(5.5, 5.8, 15.5), easeOutCubic),
        tgt: move(t, W.townFull, W.end + 0.3, V(0, 1.6, 0), V(0, 3.6, -4.0), easeOutCubic),
        fov: 52,
      }),
      act: (t, f) => {
        f.world.stage.visible = false;
        f.put('woman', V(0, 0, 1.0), dancePose(t, 0, 1.0));
        f.put('d1', V(-1.9, 0, -0.5), dancePose(t, 1.4, 1.0));
        f.put('d2', V(1.8, 0, -1.2), dancePose(t, 2.8, 1.0));
        f.put('d3', V(-0.9, 0, -3.0), dancePose(t, 4.0, 1.0));
        f.put('d4', V(1.2, 0, -3.6), dancePose(t, 5.1, 1.0));
      },
    },
  ];
  joinAt(S, 'wide', W.notCel, 0.9);
  return S;
}

/** Blend two looks (or grades) k of the way from a to b: numbers, number arrays, '#rrggbb' colours and Vector3s blend,
 *  plain objects (the sky) blend field by field, everything else (envKind, the shadow box) switches at halfway. */
function blendObj(a: object, b: object, k: number): object {
  const A = a as Record<string, unknown>;
  const B = b as Record<string, unknown>;
  const o: Record<string, unknown> = { ...(k < 0.5 ? A : B) };
  for (const key of Object.keys(B)) {
    const x = A[key];
    const y = B[key];
    if (typeof x === 'number' && typeof y === 'number') o[key] = lerp(x, y, k);
    else if (Array.isArray(x) && Array.isArray(y) && key !== 'shadow') o[key] = y.map((v: number, i: number) => lerp(x[i] as number, v, k));
    else if (typeof x === 'string' && typeof y === 'string' && /^#[0-9a-f]{6}$/i.test(x) && /^#[0-9a-f]{6}$/i.test(y)) o[key] = '#' + new THREE.Color(x).lerp(new THREE.Color(y), k).getHexString();
    else if (x instanceof THREE.Vector3 && y instanceof THREE.Vector3) o[key] = x.clone().lerp(y, k).normalize();
    else if (x && y && typeof x === 'object' && typeof y === 'object' && !Array.isArray(x) && !(x instanceof THREE.Vector3)) o[key] = blendObj(x, y, k);
  }
  return o;
}

// ---------------------------------------------------------------- the film
type Who = 'woman' | 'd1' | 'd2' | 'd3' | 'd4' | 'd5' | 'd6' | 'm1' | 'm2'; // YOURS: one name per character

export class Film {
  core: Core;
  scene = new THREE.Scene();
  world: World;
  sky = new Sky();
  cast: Record<Who, Actor>;
  hemi = new THREE.HemisphereLight();
  key = new THREE.DirectionalLight('#ffffff', 1);
  fog = new THREE.FogExp2('#000000', 0.01);
  env: Record<EnvKind, THREE.Texture>;
  readonly shots: Shot[];
  private trim: Partial<Grade>;
  private placed = new Set<Who>();
  private redraw = true;
  private curT = 0;
  private probeCams = [new THREE.PerspectiveCamera(), new THREE.PerspectiveCamera()];

  static create(canvas: HTMLCanvasElement, o: { width: number; height: number; scale: number }, mode: Mode) {
    return new Film(canvas, o, mode);
  }

  private constructor(canvas: HTMLCanvasElement, o: { width: number; height: number; scale: number }, mode: Mode) {
    this.core = new Core(canvas, o);
    this.shots = shots(LOOKS[mode]);
    this.trim = TRIM[mode];
    this.env = skyLight(this.core.renderer);
    const s = this.scene;
    s.fog = this.fog;
    s.add(this.hemi, this.key, this.key.target, this.sky.mesh);
    this.key.castShadow = true;
    this.key.shadow.mapSize.set(4096, 4096);
    this.key.shadow.bias = -0.0003;
    this.key.shadow.normalBias = 0.025;
    this.key.shadow.camera.near = 1;
    this.key.shadow.camera.far = 140;
    this.sky.mat.uniforms.uMoonDir.value.copy(MOON_SKY);
    this.world = buildWorld(s);
    // YOURS: the cast. Design your own (engine.md, "The cast"): colours, hat, hair, height, extras and a seed
    this.cast = {
      woman: new Actor({ body: '#8e3232', shirt: '#f0e6d2', hat: 'none', hatColor: '#3b2416', hair: '#3b2416', scarf: '#d4a259', blush: true, height: 1.48, seed: 101 }),
      d1: new Actor({ body: '#3f6a58', shirt: '#e8dfc8', hat: 'flatcap', hatColor: '#4a3525', hair: '#5a3a22', height: 1.54, seed: 102 }),
      d2: new Actor({ body: '#4b5578', shirt: '#ece5d5', hat: 'none', hatColor: '#2a1d15', hair: '#2a1d15', scarf: '#a84438', height: 1.50, seed: 103 }),
      d3: new Actor({ body: '#7c5a38', shirt: '#e6dcc5', hat: 'flatcap', hatColor: '#3a322c', hair: '#8c6239', height: 1.56, seed: 104 }),
      d4: new Actor({ body: '#63435c', shirt: '#f2ead8', hat: 'none', hatColor: '#4a2e1b', hair: '#4a2e1b', height: 1.46, seed: 105 }),
      d5: new Actor({ body: '#4f5d42', shirt: '#dfd5be', hat: 'none', hatColor: '#2e2219', hair: '#2e2219', height: 1.52, seed: 106 }),
      d6: new Actor({ body: '#854e3c', shirt: '#ebe2ce', hat: 'none', hatColor: '#694426', hair: '#694426', height: 1.49, seed: 107 }),
      m1: new Actor({ body: '#9a6b2f', shirt: '#f4ecd8', hat: 'flatcap', hatColor: '#7a2828', hair: '#3d281a', scarf: '#c94038', height: 1.53, seed: 108 }),
      m2: new Actor({ body: '#36586e', shirt: '#f0e8d6', hat: 'flatcap', hatColor: '#2d3f4f', hair: '#5c3c24', height: 1.55, seed: 109 }),
    };
    for (const a of Object.values(this.cast)) {
      s.add(a.mesh, a.blob);
      a.hide();
    }
    this.core.collect(s); // last: every mesh built so far gets its normal material for the ink pass
  }

  /** Place a character with its feet at p, facing the camera, in a Pose (engine/cast.ts: face, arms, turn, walk, talk). */
  put(who: Who, p: THREE.Vector3, pose: Pose, flip = false) {
    const a = this.cast[who];
    a.place(p.x, p.y, p.z, this.core.camera, flip);
    if (this.redraw) a.draw(this.alive(who, pose)); // drawn once a frame, not per motion-blur subframe
    this.placed.add(who);
  }

  /** Nobody is ever still: a slow sway, breathing and a blink every 3.2 s, each actor on his own phase. */
  private alive(who: Who, pose: Pose): Pose {
    const T = this.curT;
    const ph = 1.7 * (Object.keys(this.cast).indexOf(who) + 1);
    const closed = pose.face === 'laugh' || pose.face === 'sleepy' || pose.face === 'blow';
    return {
      ...pose,
      tilt: (pose.tilt ?? 0) + 0.05 * Math.sin(T * 1.6 + ph) + 0.02 * Math.sin(T * 3.3 + 2 * ph),
      lean: (pose.lean ?? 0) + 0.02 * Math.sin(T * 1.05 + 3 * ph),
      bob: (pose.bob ?? 0) + 2.5 * Math.sin(T * 2.3 + ph),
      blink: pose.blink || (!closed && (T + ph * 0.61) % 3.2 < 0.09),
    };
  }

  /** The shots on screen at t and their weights (two during a dissolve). */
  private shotsAt(t: number): [Shot, number][] {
    const out: [Shot, number][] = [];
    const S = this.shots;
    for (let i = 0; i < S.length; i++) {
      const s = S[i];
      const inD = s.dissolve ? D / 2 : 0;
      const outD = S[i + 1]?.dissolve ? D / 2 : 0;
      if (t < s.a - inD || t >= s.b + outD) continue;
      let w = 1;
      if (inD > 0 && t < s.a + inD) w = remap(t, s.a - inD, s.a + inD);
      if (outD > 0 && t > s.b - outD) w = Math.min(w, 1 - remap(t, s.b - outD, s.b + outD));
      if (w > 0.001) out.push([s, w]);
    }
    if (!out.length) out.push([S[S.length - 1], 1]);
    return out;
  }

  private setLook(look: Look, cam: Cam) {
    const s = this.scene;
    this.hemi.color.set(look.hemiSky);
    this.hemi.groundColor.set(look.hemiGround);
    this.hemi.intensity = look.hemi;
    s.environment = this.env[look.envKind];
    s.environmentIntensity = look.env;
    this.key.color.set(look.keyColor);
    this.key.intensity = look.key;
    const [cx, cz, half] = look.shadow;
    this.key.target.position.set(cx, 0, cz);
    this.key.position.set(cx, 0, cz).addScaledVector(look.keyDir, 60);
    const sc = this.key.shadow.camera;
    if (sc.right !== half) {
      sc.left = sc.bottom = -half;
      sc.right = sc.top = half;
      sc.updateProjectionMatrix();
    }
    this.fog.color.set(look.fog);
    this.fog.density = look.fogDensity;
    const u = this.sky.mat.uniforms;
    const k = look.sky;
    u.uTop.value.set(k.top);
    u.uHorizon.value.set(k.horizon);
    u.uBottom.value.set(k.bottom);
    u.uCloudCol.value.set(k.cloudCol);
    [u.uClouds.value, u.uStars.value, u.uMoon.value, u.uBands.value, u.uRanges.value] = [k.clouds, k.stars, k.moon, k.bands, 0];
    this.sky.mesh.position.copy(cam.pos); // the dome follows the camera: it's at infinity
    // the set's practicals (YOURS: whatever your set lights up)
    const w = this.world;
    w.lampLight.intensity = 10 * look.lamp; // decay 2 (world.ts): it pools on the wall and the cobbles, the rest stays blue
    w.lampGlass.emissiveIntensity = 3.2 * look.lamp;
    w.windowGlass.emissiveIntensity = 1.3 * look.lamp;
    w.windowGlass.color.set(look.lamp > 0 ? '#2a2420' : '#6a7480'); // at night the room glows; by day it's dim glass
    for (const a of Object.values(this.cast)) {
      (a.colorMat.uniforms.uTint.value as THREE.Color).setRGB(...look.tint);
      (a.colorMat.uniforms.uRim.value as THREE.Color).setRGB(0, 0, 0); // a warm rim from a fire (mill's blast): off
    }
  }

  /** Point a camera along a Cam (the film's camera, or a probe for the shutter). */
  private aim(q: THREE.PerspectiveCamera, c: Cam) {
    q.fov = c.fov ?? 50;
    q.updateProjectionMatrix();
    q.position.copy(c.pos);
    q.up.set(0, 1, 0);
    q.lookAt(c.tgt);
    if (c.roll) q.rotateZ(c.roll);
    q.updateMatrixWorld();
  }

  /** How far the picture moves over the shutter, in output pixels: the most-moving of 27 probe points 2.5, 5 and 15 m
   *  out along the frame's rays (mill round 64). Drives the adaptive shutter and the number of subframes. */
  private shutterPx(shot: Shot, t0: number, t1: number) {
    const { W: w, H } = this.core;
    const [a, b] = this.probeCams;
    for (const [q, tt] of [[a, t0], [b, t1]] as [THREE.PerspectiveCamera, number][]) {
      q.aspect = w / H;
      this.aim(q, handheld(shot.cam(tt), tt, shot.hand ?? 1));
    }
    let px = 0;
    for (const nx of [-0.8, 0, 0.8])
      for (const ny of [-0.8, 0, 0.8])
        for (const d of [2.5, 5, 15]) {
          const v = V(nx, ny, 0.5).unproject(a).sub(a.position).normalize().multiplyScalar(d).add(a.position);
          const p0 = v.clone().project(a);
          const p1 = v.clone().project(b);
          if (Math.abs(p1.z) <= 1) px = Math.max(px, Math.hypot(((p1.x - p0.x) * w) / 2, ((p1.y - p0.y) * H) / 2));
        }
    return px;
  }

  private renderShot(shot: Shot, t: number, weight: number) {
    // a thumbnail can set its own fixed camera (Film.tsx's `thumbCam` prop); unset for the film
    const tc = (globalThis as { __thumbCam?: { pos: number[]; tgt: number[]; fov: number } | null }).__thumbCam;
    // a joined shot: the part on screen for the action, lens and handheld; inside the move, the two looks blended
    const bl = this.blendAt(shot, t);
    const p: Shot = { ...(shot.part ? shot.part(t) : shot), look: bl.look, aperture: bl.aperture };
    const cam = tc ? { pos: V(tc.pos[0], tc.pos[1], tc.pos[2]), tgt: V(tc.tgt[0], tc.tgt[1], tc.tgt[2]), fov: tc.fov } : handheld(shot.cam(t), t, p.hand ?? 1);
    this.aim(this.core.camera, cam); // before act: put() turns the cast to face this camera
    this.placed.clear();
    this.curT = t;
    p.act?.(t, this);
    for (const k of Object.keys(this.cast) as Who[]) if (!this.placed.has(k)) this.cast[k].hide();
    this.sky.mat.uniforms.uTime.value = t; // the clouds drift
    this.setLook(p.look, cam);
    this.scene.updateMatrixWorld();
    this.core.view(this.scene, weight, {
      clear: new THREE.Color(p.look.clear),
      ink: p.look.ink,
      inkFar: 60,
      bloom: p.look.bloom,
      bloomThreshold: p.look.bloomThreshold,
      focus: p.focus ? p.focus(t) : cam.pos.distanceTo(cam.tgt),
      aperture: p.aperture ?? 0,
    });
  }

  /** The look at t: a plain shot's own; inside a join's move, the two parts' looks blended (numbers, colours,
   *  directions and the sky), so the light never switches in one frame (the detector counts that as a cut). */
  private blendAt(s0: Shot, t: number): { look: Look; aperture: number } {
    const m = s0.mix ? s0.mix(t) : null;
    if (!m) {
      const x = s0.part ? s0.part(t) : s0;
      return { look: x.look, aperture: x.aperture ?? 0 };
    }
    const a = this.blendAt(m.A, t);
    const b = this.blendAt(m.B, t);
    return { look: blendObj(a.look, b.look, m.k) as Look, aperture: lerp(a.aperture, b.aperture, m.k) };
  }

  /** Draw the frame at t seconds. quality 0: one subframe (stills, previews); 1: each shot's motion blur. */
  frame(t: number, fps: number, quality: number) {
    const shots = this.shotsAt(t);
    // a dissolve's two shots go into two accumulators, are graded on their own and mixed on screen (mill round 79)
    const two = shots.length === 2;
    this.core.begin();
    shots.forEach(([shot, w], li) => {
      this.core.setLayer(two ? li : 0);
      let n = quality > 0 ? shot.blur ?? 2 : 1;
      // the adaptive shutter (mill rounds 91 and 109): 0.15 of a frame on slow moves rising to 0.3 on fast ones (25 to
      // 70 px a frame), so drifts stay crisp and whips streak; enough subframes to sit at most 5 px apart (up to 24)
      const fast = shot.shutter === undefined && quality > 0 ? smoothstep(25, 70, this.shutterPx(shot, t - 0.5 / fps, t + 0.5 / fps)) : 0;
      const shutter = Math.min(shot.shutterMax ?? 1, shot.shutter ?? lerp(0.15, 0.3, fast)) / fps;
      if (n > 1) n = Math.max(n, Math.min(24, Math.ceil(this.shutterPx(shot, t - shutter / 2, t + shutter / 2) / 5)));
      for (let s = 0; s < n; s++) {
        this.redraw = s === 0;
        this.renderShot(shot, n > 1 ? t + ((s + 0.5) / n - 0.5) * shutter : t, (two ? 1 : w) / n);
      }
    });
    this.core.setLayer(0);
    const gradeOf = (s0: Shot): Grade => {
      const m = s0.mix ? s0.mix(t) : null;
      if (m) return blendObj(gradeOf(m.A), gradeOf(m.B), m.k) as Grade; // inside a join's move the grade travels too
      const s = s0.part ? s0.part(t) : s0;
      const g: Grade = { ...DEFAULT_GRADE, ...s.look.grade, ...(s.grade ? s.grade(t) : {}) };
      for (const k of ['exposure', 'gamma', 'lift', 'contrast', 'sat'] as const) g[k] = (g[k] ?? 1) * (this.trim[k] ?? 1);
      return g;
    };
    if (two) {
      const [[s0, w0], [s1, w1]] = shots;
      this.core.finish(gradeOf(s0), gradeOf(s1), w1 / Math.max(1e-6, w0 + w1));
    } else this.core.finish(gradeOf(shots[0][0]));
  }

  dispose() {
    this.core.dispose();
  }
}
