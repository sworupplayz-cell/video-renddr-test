// Small animation helpers: easings, keyframes, camera placement, handheld drift.
import * as THREE from 'three';

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
export const easeOut = (t) => 1 - (1 - clamp(t)) ** 3;
export const easeIn = (t) => clamp(t) ** 3;
export const easeInOut = (t) => { t = clamp(t); return t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2; };
// smoothstep-shaped ramp between a and b
export const ramp = (t, a, b) => smooth(clamp((t - a) / (b - a)));

// keyframes: [[time, value | array], ...] with an easing
export function kf(t, keys, ease = smooth) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 0; i < keys.length - 1; i++) {
    const [t0, v0] = keys[i], [t1, v1] = keys[i + 1];
    if (t <= t1) {
      const k = ease((t - t0) / (t1 - t0));
      return Array.isArray(v0) ? v0.map((x, j) => lerp(x, v1[j], k)) : lerp(v0, v1, k);
    }
  }
  return keys[keys.length - 1][1];
}

export const V = (x, y, z) => new THREE.Vector3(x, y, z);

export function cam(fov = 40) {
  return new THREE.PerspectiveCamera(fov, 360 / 640, 0.05, 400);
}

export function place(c, pos, look, roll = 0) {
  c.position.set(pos[0], pos[1], pos[2]);
  c.up.set(Math.sin(roll), Math.cos(roll), 0);
  c.lookAt(look[0], look[1], look[2]);
}

// a slow handheld float, in metres
export function drift(t, amp = 1, seed = 0) {
  const f = (a, b, c) => Math.sin(t * a + seed) * 0.5 + Math.sin(t * b + seed * 2.3) * 0.3 + Math.sin(t * c + seed * 4.1) * 0.2;
  return [f(0.9, 2.1, 4.3) * 0.004 * amp, f(1.3, 2.7, 5.1) * 0.004 * amp, f(0.7, 1.7, 3.7) * 0.003 * amp];
}

// camera on a dolly path with a look-at target, both keyframed
export function dolly(c, t, path, look, fov) {
  const p = kf(t, path), l = kf(t, look);
  if (fov != null) { c.fov = fov; c.updateProjectionMatrix(); }
  place(c, p, l);
}

// Frame a subject by its full height instead of a guessed look-at point. Given the subject's
// foot/base point, its height in metres, and how far into the frame it should sit (0 = centre),
// this returns the look-at point and pulls the camera back if the subject would not fit the
// 9:16 frame at that distance. Stops heads being cropped off the top of the shot.
export function frame(c, base, height, { fill = 0.78, bias = 0.0 } = {}) {
  const mid = [base[0], base[1] + height * 0.5, base[2]];
  const d = new THREE.Vector3(c.position.x - mid[0], c.position.y - mid[1], c.position.z - mid[2]);
  const dist = d.length();
  // vertical half-frame at that distance, in metres
  const half = Math.tan((c.fov * Math.PI) / 360) * dist;
  const need = (height * 0.5) / fill;
  if (need > half && half > 1e-4) {
    d.multiplyScalar(need / half);
    c.position.set(mid[0] + d.x, mid[1] + d.y, mid[2] + d.z);
  }
  const look = [mid[0], mid[1] + height * bias, mid[2]];
  c.lookAt(look[0], look[1], look[2]);
  return look;
}
