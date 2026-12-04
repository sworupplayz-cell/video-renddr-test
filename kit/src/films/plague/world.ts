// 1518 European Town ("The Town That Danced Until It Collapsed") 3D World:
// 1. Cobblestone medieval street lined with half-timbered houses & glowing lanterns (x = 0, z = 0)
// 2. Wooden musicians' stage with medieval drum (x = 0, z = -5.5, toggled on for the musicians beat)
// 3. Candlelit stone religious shrine with altar & glowing candles (x = 22, z = 0)
import * as THREE from 'three';
import { boxUVs, canvasTexture, paint, planeUVs } from '../../engine/paint';
import { rng } from '../../engine/util';

const R = rng(1518);
const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

export const MARK = V(0, 0, 1.5);
export const LAMP = V(3.4, 0, 2.5);
export const STAGE_POS = V(0, 0, -5.5);
export const SHRINE_CENTER = V(22, 0, 0);
export const SUN_DIR = V(0.5, 0.78, 0.42).normalize();
export const MOON_DIR = V(0.35, 0.55, -0.76).normalize();
export const MOON_SKY = V(-0.285, 0.31, -0.905).normalize();

function mesh(g: THREE.BufferGeometry, m: THREE.Material | THREE.Material[], parent: THREE.Object3D, x = 0, y = 0, z = 0, shadow = true) {
  const o = new THREE.Mesh(g, m);
  o.position.set(x, y, z);
  o.castShadow = shadow;
  o.receiveShadow = true;
  parent.add(o);
  return o;
}

function box(w: number, h: number, d: number, m: THREE.Material | THREE.Material[], parent: THREE.Object3D, x: number, y: number, z: number) {
  const g = new THREE.BoxGeometry(w, h, d);
  boxUVs(g, w, h, d, R);
  return mesh(g, m, parent, x, y, z);
}

function warmWinTex() {
  return canvasTexture(128, 128, (c) => {
    const g = c.createRadialGradient(64, 64, 6, 64, 64, 90);
    g.addColorStop(0, '#fff2c2');
    g.addColorStop(0.5, '#e8a850');
    g.addColorStop(1, '#5c341e');
    c.fillStyle = g;
    c.fillRect(0, 0, 128, 128);
    c.strokeStyle = '#2a1a12';
    c.lineWidth = 8;
    c.strokeRect(4, 4, 120, 120);
    c.beginPath();
    c.moveTo(64, 0); c.lineTo(64, 128);
    c.moveTo(0, 64); c.lineTo(128, 64);
    c.stroke();
  });
}

export interface World {
  lampLight: THREE.PointLight;
  lampGlass: THREE.MeshStandardMaterial;
  windowGlass: THREE.MeshStandardMaterial;
  /** Wooden musicians' stage (shown when authorities bring musicians) */
  stage: THREE.Group;
}

export function buildWorld(scene: THREE.Scene): World {
  const root = new THREE.Group();
  scene.add(root);

  const cobbles = paint('cobbles', { seed: 15, grime: 0.25, bump: 1.3 });
  const plaster = paint('plaster', { base: '#e2d2b5', seed: 17, grime: 0.45 });
  const plaster2 = paint('plaster', { base: '#d6bfa0', seed: 23, grime: 0.4 });
  const wood = paint('wood', { base: '#462c1c', seed: 10, grime: 0.2 });
  const tiles = paint('tiles', { base: '#7a3c2e', seed: 9, grime: 0.2, rotate: true });
  const stone = paint('stone', { base: '#7f7b72', seed: 31, grime: 0.4, bump: 1.4 });
  const iron = new THREE.MeshStandardMaterial({ color: '#202226', roughness: 0.6, metalness: 0.6 });
  const gold = new THREE.MeshStandardMaterial({ color: '#e5b84b', roughness: 0.3, metalness: 0.8 });

  const winTex = warmWinTex();
  const windowGlass = new THREE.MeshStandardMaterial({ map: winTex, emissive: '#ffbe66', emissiveMap: winTex, emissiveIntensity: 1.2, roughness: 0.3 });
  const lampGlass = new THREE.MeshStandardMaterial({ color: '#ffd88a', emissive: '#ffaa38', emissiveIntensity: 2.2, roughness: 0.2 });

  // Ground: cobbled European town square
  const groundG = new THREE.PlaneGeometry(180, 180);
  planeUVs(groundG, 180, 180);
  groundG.rotateX(-Math.PI / 2);
  mesh(groundG, cobbles, root, 0, 0, 0, false);

  // Helper to build a half-timbered 1518 European house
  function buildHouse(x: number, z: number, w: number, h: number, d: number, rotY: number, alt = false) {
    const g = new THREE.Group();
    g.position.set(x, 0, z);
    g.rotation.y = rotY;
    root.add(g);

    // Stone base + plaster upper
    box(w, 1.1, d, stone, g, 0, 0.55, 0);
    box(w + 0.16, h - 1.1, d + 0.16, alt ? plaster2 : plaster, g, 0, 1.1 + (h - 1.1) / 2, 0);

    // Dark timber framing beams on front face
    const fz = d / 2 + 0.11;
    for (const bx of [-w / 2, 0, w / 2]) {
      box(0.16, h - 1.0, 0.08, wood, g, bx, 1.0 + (h - 1.0) / 2, fz);
    }
    for (const by of [1.15, h * 0.58, h]) {
      box(w + 0.22, 0.16, 0.1, wood, g, 0, by, fz);
    }
    // Glowing windows
    for (const wx of [-w * 0.26, w * 0.26]) {
      mesh(new THREE.PlaneGeometry(0.75, 0.9), windowGlass, g, wx, h * 0.74, fz + 0.03, false);
    }
    // Steep pitched roof
    const roofH = 2.4;
    const slope = Math.atan2(roofH, d / 2 + 0.3);
    const run = (d / 2 + 0.45) / Math.cos(slope);
    for (const s of [1, -1]) {
      const slab = box(w + 0.7, 0.15, run, tiles, g, 0, h + roofH / 2 - 0.1, s * (d / 4 + 0.15));
      slab.rotation.x = s * slope;
    }
  }

  // =========================================================================
  // 1. 1518 EUROPEAN TOWN STREET (left & right half-timbered houses + backdrop)
  // =========================================================================
  buildHouse(-6.2, 2.0, 4.6, 5.2, 4.2, Math.PI / 2, false);
  buildHouse(-6.4, -3.2, 4.8, 6.0, 4.4, Math.PI / 2, true);
  buildHouse(-6.2, -8.5, 4.6, 5.4, 4.2, Math.PI / 2, false);

  buildHouse(6.2, 2.0, 4.6, 5.6, 4.2, -Math.PI / 2, true);
  buildHouse(6.4, -3.2, 4.8, 5.0, 4.4, -Math.PI / 2, false);
  buildHouse(6.2, -8.5, 4.6, 6.2, 4.2, -Math.PI / 2, true);

  // Backdrop medieval guildhall at the far end of the square
  buildHouse(0, -11.5, 9.5, 7.2, 4.8, 0, false);

  // Street lantern posts
  for (const [lx, lz] of [[3.5, 2.5], [-3.5, -2.5], [3.5, -6.5]] as [number, number][]) {
    box(0.14, 3.6, 0.14, iron, root, lx, 1.8, lz);
    box(0.5, 0.08, 0.08, iron, root, lx - Math.sign(lx) * 0.25, 3.55, lz);
    box(0.32, 0.45, 0.32, lampGlass, root, lx - Math.sign(lx) * 0.42, 3.25, lz);
  }

  // =========================================================================
  // 2. WOODEN MUSICIANS' STAGE (z = -5.5, toggled on for the musicians beat)
  // =========================================================================
  const stage = new THREE.Group();
  stage.position.copy(STAGE_POS);
  root.add(stage);
  box(5.4, 0.65, 2.8, wood, stage, 0, 0.325, 0);
  // Wooden backdrop posts + awning bar
  box(0.16, 2.8, 0.16, wood, stage, -2.4, 1.8, -1.1);
  box(0.16, 2.8, 0.16, wood, stage, 2.4, 1.8, -1.1);
  box(5.2, 0.18, 0.18, wood, stage, 0, 3.1, -1.1);
  // Medieval bass drum on stage
  const drum = mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.55, 16), wood, stage, -1.1, 1.05, 0.3);
  drum.rotation.z = Math.PI / 2;

  // =========================================================================
  // 3. CANDLELIT RELIGIOUS SHRINE (x = 22, z = 0)
  // =========================================================================
  const shrine = new THREE.Group();
  shrine.position.copy(SHRINE_CENTER);
  root.add(shrine);

  // Raised stone sanctuary steps
  box(7.5, 0.25, 6.5, stone, shrine, 0, 0.125, 0);
  box(5.5, 0.25, 4.5, stone, shrine, 0, 0.375, -0.4);

  // Stone shrine back wall + side pillars
  box(6.2, 5.4, 0.7, stone, shrine, 0, 2.7, -2.6);
  box(0.85, 5.0, 0.85, stone, shrine, -2.6, 2.5, -0.5);
  box(0.85, 5.0, 0.85, stone, shrine, 2.6, 2.5, -0.5);
  box(6.4, 0.7, 3.0, stone, shrine, 0, 5.2, -1.5);

  // Stone altar + golden cross
  box(2.2, 1.15, 0.9, stone, shrine, 0, 1.05, -1.4);
  box(0.14, 1.35, 0.1, gold, shrine, 0, 2.25, -1.4);
  box(0.85, 0.14, 0.1, gold, shrine, 0, 2.55, -1.4);

  // Glowing candles on the altar and steps
  for (const [cx, cy, cz] of [
    [-0.75, 1.75, -1.2], [0.75, 1.75, -1.2],
    [-0.45, 1.72, -1.1], [0.45, 1.72, -1.1],
    [-1.6, 0.65, 0.6], [1.6, 0.65, 0.6],
  ] as [number, number, number][]) {
    mesh(new THREE.CylinderGeometry(0.05, 0.06, 0.28, 8), plaster, shrine, cx, cy, cz);
    mesh(new THREE.SphereGeometry(0.065, 8, 8), lampGlass, shrine, cx, cy + 0.18, cz, false);
  }

  const lampLight = new THREE.PointLight('#ffaa44', 18, 16, 1.5);
  lampLight.position.set(0, 3.6, 1.5);
  root.add(lampLight);

  return { lampLight, lampGlass, windowGlass, stage };
}
