// Pixel-art textures, all drawn in code at 16-64 px so they stay chunky under the 3x upscale.
import * as THREE from 'three';

// deterministic rng, so every render is identical
export function rng(seed = 1) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6D2B79F5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const col = (h, k = 1) => {
  const r = (h >> 16) & 255, g = (h >> 8) & 255, b = h & 255;
  const c = (v) => Math.max(0, Math.min(255, Math.round(v * k)));
  return `rgb(${c(r)},${c(g)},${c(b)})`;
};

export function makeTextures() {
  const rnd = rng(777);
  const px = (g, x, y, c, w = 1, h = 1) => { g.fillStyle = c; g.fillRect(x, y, w, h); };

  // canvas -> nearest-filtered, repeating, non-mipmapped texture
  const tex = (w, h, draw) => {
    const cv = document.createElement('canvas');
    cv.width = w; cv.height = h;
    const g = cv.getContext('2d');
    g.imageSmoothingEnabled = false;
    draw(g, w, h);
    const t = new THREE.CanvasTexture(cv);
    t.magFilter = THREE.NearestFilter;
    t.minFilter = THREE.NearestFilter;
    t.generateMipmaps = false;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  };
  const noise = (g, x0, y0, w, h, base, jit) => {
    for (let y = y0; y < y0 + h; y++) for (let x = x0; x < x0 + w; x++) {
      px(g, x, y, col(base, 1 + (rnd() * 2 - 1) * jit));
    }
  };

  const T = {};

  // Giraffe hide: cream ground under a field of chestnut patches. They sit on a jittered grid,
  // vary in size and are drawn as rounded blobs with a gap of cream all round - the brick layout
  // used before shifted half a cell every row, which on a five-sided neck read as tiger stripes.
  const skin = (w, h, cols, rows, seed, tint = 0xa8582a) => {
    const r2 = rng(seed);
    return tex(w, h, (g) => {
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) px(g, x, y, col(0xefd39a, 0.95 + r2() * 0.1));
      const cw = w / cols, ch = h / rows;
      const blob = (cx, cy, rw, rh) => {
        for (let y = Math.floor(cy - rh * 1.25); y <= Math.ceil(cy + rh * 1.25); y++) {
          for (let x = Math.floor(cx - rw * 1.25); x <= Math.ceil(cx + rw * 1.25); x++) {
            const dx = (x - cx) / rw, dy = (y - cy) / rh;
            // a polygon-ish edge: the radius wobbles with angle, and a touch with position
            const a = Math.atan2(dy, dx);
            const wob = 1 - 0.16 * Math.sin(a * 3 + r2() * 2.2) - 0.1 * Math.sin(a * 5 + r2() * 2);
            if (dx * dx + dy * dy < wob * wob) {
              px(g, ((x % w) + w) % w, ((y % h) + h) % h, col(tint, 0.9 + r2() * 0.18));
            }
          }
        }
      };
      for (let ry = 0; ry < rows; ry++) {
        for (let rx = 0; rx < cols; rx++) {
          // jitter the centre and the patch size; never a lattice, never a stripe
          const jx = (r2() - 0.5) * cw * 0.5, jy = (r2() - 0.5) * ch * 0.5;
          const cx = (rx + 0.5) * cw + jx, cy = (ry + 0.5) * ch + jy;
          blob(cx, cy, cw * (0.28 + r2() * 0.12), ch * (0.26 + r2() * 0.12));
          if (r2() < 0.35) {          // an extra small patch in the gap, off-centre
            blob(cx + cw * (r2() - 0.5) * 0.9, cy + ch * (r2() - 0.5) * 0.9, cw * 0.13, ch * 0.12);
          }
        }
      }
    });
  };
  T.neck = skin(32, 64, 4, 7, 11);
  T.body = skin(48, 32, 6, 4, 23);
  T.leg = skin(16, 32, 2, 5, 37);
  T.darkFur = tex(16, 16, (g) => {                   // muzzle and mane
    noise(g, 0, 0, 16, 16, 0x6b3f22, 0.1);
    for (let k = 0; k < 20; k++) px(g, rnd() * 16 | 0, rnd() * 15 | 0, col(0x4f2c15), 1, 2);
  });
  T.mane = tex(16, 16, (g) => {                      // stiff rusty mane, vertical bristles
    for (let x = 0; x < 16; x++) {
      const b = [0xb56a2c, 0x9c5522, 0xc47a35][x % 3];
      for (let y = 0; y < 16; y++) px(g, x, y, col(b, 0.9 + rnd() * 0.2));
    }
    for (let x = 0; x < 16; x += 3) px(g, x, 0, col(0x703c15), 1, 16);
  });
  T.hoof = tex(8, 8, (g) => noise(g, 0, 0, 8, 8, 0x3b302a, 0.14));
  T.horn = tex(8, 8, (g) => noise(g, 0, 0, 8, 8, 0x8c7a5c, 0.1));

  T.fur = tex(16, 16, (g) => {                       // cream ground fur (muzzle bridge, ears, tail)
    noise(g, 0, 0, 16, 16, 0xefd39a, 0.05);
    for (let k = 0; k < 18; k++) px(g, rnd() * 16 | 0, rnd() * 16 | 0, col(0xe3c284, 0.96 + rnd() * 0.08));
  });

  T.grass = tex(32, 32, (g) => {                     // dry savanna grass
    for (let y = 0; y < 32; y++) for (let x = 0; x < 32; x++) {
      const r = rnd();
      const base = r < 0.42 ? 0xb5a24f : r < 0.72 ? 0x9c8c41 : r < 0.9 ? 0xc7b566 : 0x7d7136;
      px(g, x, y, col(base, 0.94 + rnd() * 0.12));
    }
    for (let k = 0; k < 60; k++) {               // little tufts
      const x = rnd() * 31 | 0, y = rnd() * 30 | 0;
      px(g, x, y, col(0xd8c878), 1, 2);
    }
    for (let k = 0; k < 10; k++) px(g, rnd() * 32 | 0, rnd() * 32 | 0, col(0x6d5f30), 2, 1);
  });
  T.dirt = tex(32, 32, (g) => {                      // reddish earth under the grass
    for (let y = 0; y < 32; y++) for (let x = 0; x < 32; x++) {
      const r = rnd();
      px(g, x, y, col(r < 0.5 ? 0x9a6a42 : r < 0.8 ? 0x8a5d38 : 0xa97a4d, 0.95 + rnd() * 0.1));
    }
    for (let k = 0; k < 24; k++) px(g, rnd() * 32 | 0, rnd() * 32 | 0, col(0x6f4a2e), 2, 1);
  });
  T.acaciaLeaf = tex(16, 16, (g) => {                // flat-topped acacia canopy
    for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) {
      const r = rnd();
      px(g, x, y, col(r < 0.45 ? 0x4c6231 : r < 0.75 ? 0x5d7639 : r < 0.92 ? 0x3d4f28 : 0x6e8843, 0.92 + rnd() * 0.16));
    }
  });
  T.bark = tex(16, 16, (g) => {
    for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) px(g, x, y, col(x % 4 === 0 ? 0x4a3a2a : 0x6b5540, 0.9 + rnd() * 0.18));
  });

  T.sky = tex(4, 64, (g) => {                        // dusk sky gradient, banded on purpose
    const stops = [0x3b2a55, 0x4e3464, 0x6a3d6b, 0x8c4868, 0xb25a5f, 0xd3764f, 0xec9852, 0xf6b862, 0xfbd07e];
    for (let y = 0; y < 64; y++) {
      const f = (y / 63) * (stops.length - 1);
      const i = Math.min(stops.length - 2, Math.floor(f));
      const k = f - i;
      const a = stops[i], b = stops[i + 1];
      const mix = (s) => Math.round((((a >> s) & 255) * (1 - k) + ((b >> s) & 255) * k));
      const c = `rgb(${mix(16)},${mix(8)},${mix(0)})`;
      for (let x = 0; x < 4; x++) px(g, x, y, c);
    }
  });
  T.sun = tex(16, 16, (g) => {                       // banded low sun disc
    for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) {
      const d = Math.hypot(x - 7.5, y - 7.5);
      if (d > 7.6) continue;
      const band = Math.floor((y / 16) * 5);
      px(g, x, y, col([0xfff3c4, 0xffe08a, 0xffcf72, 0xf7b45c, 0xef9e50][band] || 0xfff3c4));
    }
  });
  T.cloud = tex(16, 8, (g) => {
    for (let y = 0; y < 8; y++) for (let x = 0; x < 16; x++) {
      const n = Math.sin(x * 1.4 + y * 2.1) + Math.sin(x * 0.7 - y * 1.3);
      if (n > 0.2) px(g, x, y, col(y < 4 ? 0x6a4670 : 0x8a5878, 0.94 + rnd() * 0.1));
    }
  });
  T.star = tex(4, 4, (g) => {
    px(g, 1, 0, col(0xfff7dd), 2, 4); px(g, 0, 1, col(0xfff7dd), 4, 2); px(g, 1, 1, col(0xffffff), 2, 2);
  });

  T.water = tex(32, 32, (g) => {                     // still water with a few dusk glints
    noise(g, 0, 0, 32, 32, 0x3a4a63, 0.08);
    for (let k = 0; k < 16; k++) {
      const y = rnd() * 32 | 0, x = rnd() * 26 | 0;
      px(g, x, y, col(0x9a7a86, 0.9 + rnd() * 0.2), 3 + (rnd() * 6 | 0), 1);
    }
    for (let k = 0; k < 6; k++) px(g, rnd() * 32 | 0, rnd() * 32 | 0, col(0xd9a86a), 2, 1);
  });
  T.puff = tex(16, 16, (g) => {                      // a round dust puff, soft edges
    for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) {
      const d = Math.hypot(x - 7.5, y - 7.5) / 8;
      if (d < 1) px(g, x, y, `rgba(214,180,132,${(1 - d * d) * 0.9})`);
    }
  });
  T.glowRed = tex(32, 32, (g) => {
    const gr = g.createRadialGradient(16, 16, 0, 16, 16, 16);
    gr.addColorStop(0, 'rgba(255,120,90,0.95)');
    gr.addColorStop(0.45, 'rgba(220,50,40,0.45)');
    gr.addColorStop(1, 'rgba(160,20,20,0)');
    g.fillStyle = gr; g.fillRect(0, 0, 32, 32);
  });
  T.glowWarm = tex(32, 32, (g) => {
    const gr = g.createRadialGradient(16, 16, 0, 16, 16, 16);
    gr.addColorStop(0, 'rgba(255,240,200,0.95)');
    gr.addColorStop(0.5, 'rgba(255,200,120,0.35)');
    gr.addColorStop(1, 'rgba(255,160,80,0)');
    g.fillStyle = gr; g.fillRect(0, 0, 32, 32);
  });

  return T;
}
