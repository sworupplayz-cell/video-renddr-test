// Medieval Castle Traps 3D World:
// 1. Castle exterior with twin towers, battlements, red banners, and gatehouse arch (x=0, z=0)
// 2. Gatehouse trap box with animated iron portcullis (x=0, z=-1.5..-6.5)
// 3. Ceiling murder holes with animated falling stones/boiling water (x=0, z=-4.2, y=4.2)
// 4. Cutaway clockwise spiral staircase tower with uneven steps (x=18, z=0)
import * as THREE from 'three';
import { boxUVs, paint, planeUVs } from '../../engine/paint';
import { rng } from '../../engine/util';

const R = rng(41);
const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

export const MARK = V(0.2, 0, 3.2);
export const LAMP = V(4.2, 0, 3.6);
export const GATE_CENTER = V(0, 0, -4.0);
export const STAIR_CENTER = V(18, 0, 0);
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

export interface World {
  lampLight: THREE.PointLight;
  lampGlass: THREE.MeshStandardMaterial;
  windowGlass: THREE.MeshStandardMaterial;
  /** Iron portcullis group: y=0 is slammed shut, y=3.0 is raised */
  portcullis: THREE.Group;
  /** Falling stones/water from the murder holes */
  drops: THREE.Group;
}

export function buildWorld(scene: THREE.Scene): World {
  const root = new THREE.Group();
  scene.add(root);

  // Materials
  const stone = paint('stone', { base: '#8e8a80', seed: 11, grime: 0.35, bump: 1.4 });
  const darkStone = paint('stone', { base: '#615e57', seed: 19, grime: 0.45, bump: 1.5 });
  const cobbles = paint('cobbles', { seed: 5, grime: 0.15, bump: 1.2 });
  const wood = paint('wood', { base: '#5a3a26', seed: 10, grime: 0.2 });
  const iron = new THREE.MeshStandardMaterial({ color: '#24272c', roughness: 0.55, metalness: 0.65 });
  const slate = new THREE.MeshStandardMaterial({ color: '#394652', roughness: 0.7 });
  const bannerRed = new THREE.MeshStandardMaterial({ color: '#9c2424', roughness: 0.85, side: THREE.DoubleSide });
  const torchGlow = new THREE.MeshStandardMaterial({ color: '#ffae42', emissive: '#ff8c24', emissiveIntensity: 1.6, roughness: 0.4 });
  const waterMat = new THREE.MeshStandardMaterial({ color: '#a8d8ea', roughness: 0.2, metalness: 0.1, transparent: true, opacity: 0.82 });

  // Ground: grass + cobbled road leading into the castle gatehouse
  const grassG = new THREE.PlaneGeometry(300, 300);
  planeUVs(grassG, 300, 300);
  grassG.rotateX(-Math.PI / 2);
  mesh(grassG, paint('grass', { seed: 3, grime: 0 }), root, 0, 0, 0, false);

  const roadG = new THREE.PlaneGeometry(6.5, 28);
  planeUVs(roadG, 6.5, 28);
  roadG.rotateX(-Math.PI / 2);
  mesh(roadG, cobbles, root, 0, 0.015, 3, false);

  // =========================================================================
  // 1. MEDIEVAL CASTLE EXTERIOR & GATEHOUSE (x = 0, z = 0..-7)
  // =========================================================================
  const castle = new THREE.Group();
  root.add(castle);

  // Left and right massive curtain walls
  box(7.5, 6.5, 2.2, stone, castle, -6.2, 3.25, -1.2);
  box(7.5, 6.5, 2.2, stone, castle, 6.2, 3.25, -1.2);

  // Gatehouse upper wall above the 3.4m-high arch opening (opening is x: -1.7..1.7, y: 0..3.4)
  box(3.8, 3.6, 2.4, stone, castle, 0, 5.2, -1.2);
  // Side piers of the gatehouse
  box(1.2, 3.5, 2.6, darkStone, castle, -2.1, 1.75, -1.2);
  box(1.2, 3.5, 2.6, darkStone, castle, 2.1, 1.75, -1.2);

  // Battlements (crenellations) along the top of the castle wall
  for (let x = -9.4; x <= 9.4; x += 1.45) {
    box(0.85, 1.0, 0.75, stone, castle, x, 7.0, -0.35);
  }

  // Twin cylindrical corner towers with conical slate roofs & red banners
  for (const sx of [-1, 1]) {
    const tx = sx * 4.6;
    const tz = -0.2;
    const tower = mesh(new THREE.CylinderGeometry(1.85, 2.0, 9.2, 16), stone, castle, tx, 4.6, tz);
    tower.rotation.y = sx * 0.4;
    // Tower battlements ring
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2;
      box(0.7, 0.9, 0.5, darkStone, castle, tx + Math.cos(a) * 1.75, 9.5, tz + Math.sin(a) * 1.75);
    }
    // Conical roof
    mesh(new THREE.ConeGeometry(2.2, 3.4, 16), slate, castle, tx, 11.2, tz);
    // Arrow slits on tower
    box(0.18, 1.1, 0.3, iron, castle, tx, 5.4, tz + 1.85);
    box(0.18, 1.1, 0.3, iron, castle, tx, 3.1, tz + 1.85);
    // Red castle banner hanging from tower
    mesh(new THREE.PlaneGeometry(0.95, 2.8), bannerRed, castle, tx, 6.2, tz + 1.98, false);
  }

  // =========================================================================
  // 2. GATEHOUSE TRAP BOX & ANIMATED IRON PORTCULLIS (z = -1.2..-7.2)
  // =========================================================================
  // Narrow stone corridor walls (the "narrow stone box")
  box(0.9, 4.5, 6.2, darkStone, castle, -2.15, 2.25, -4.3);
  box(0.9, 4.5, 6.2, darkStone, castle, 2.15, 2.25, -4.3);
  // Inner rear gate (closed heavy oak door with iron bands)
  box(3.5, 3.8, 0.45, wood, castle, 0, 1.9, -7.2);
  for (const hy of [0.8, 1.9, 3.0]) {
    box(3.4, 0.14, 0.52, iron, castle, 0, hy, -7.2);
  }

  // Ceiling slab with 3 MURDER HOLE openings (gaps between stone beams at y = 4.2)
  box(4.8, 0.6, 1.6, darkStone, castle, 0, 4.3, -2.4);
  box(4.8, 0.6, 1.2, darkStone, castle, 0, 4.3, -4.4);
  box(4.8, 0.6, 1.8, darkStone, castle, 0, 4.3, -6.5);
  // Murder hole dark rims
  for (const mx of [-0.9, 0, 0.9]) {
    box(0.65, 0.25, 0.65, iron, castle, mx, 4.05, -3.5);
  }

  // Animated Iron Portcullis (at z = -1.0)
  const portcullis = new THREE.Group();
  portcullis.position.set(0, 0, -0.9);
  castle.add(portcullis);
  for (let px = -1.5; px <= 1.5; px += 0.5) {
    box(0.11, 3.5, 0.11, iron, portcullis, px, 1.75, 0);
    // Spike at the bottom of each bar
    const spike = mesh(new THREE.ConeGeometry(0.08, 0.35, 6), iron, portcullis, px, -0.05, 0);
    spike.rotation.x = Math.PI;
  }
  for (const py of [0.5, 1.3, 2.1, 2.9, 3.4]) {
    box(3.3, 0.12, 0.14, iron, portcullis, 0, py, 0);
  }

  // =========================================================================
  // 3. ANIMATED MURDER HOLE DROPS (falling stones & boiling water at z = -3.5)
  // =========================================================================
  const drops = new THREE.Group();
  drops.position.set(0, 0, -3.5);
  castle.add(drops);
  // Falling stones
  for (let i = 0; i < 6; i++) {
    const sx = ((i % 3) - 1) * 0.85;
    const sy = 1.2 + (i * 0.55) % 2.8;
    const sz = (i % 2 === 0 ? -0.15 : 0.18);
    mesh(new THREE.DodecahedronGeometry(0.24, 0), darkStone, drops, sx, sy, sz);
  }
  // Pouring boiling water streams
  for (const wx of [-0.9, 0, 0.9]) {
    mesh(new THREE.CylinderGeometry(0.12, 0.18, 3.6, 8), waterMat, drops, wx, 2.1, 0, false);
  }

  // =========================================================================
  // 4. CLOCKWISE SPIRAL STAIRCASE TOWER (x = 18, z = 0)
  // =========================================================================
  const stairGroup = new THREE.Group();
  stairGroup.position.copy(STAIR_CENTER);
  root.add(stairGroup);

  // Stone floor under the staircase tower
  mesh(new THREE.CylinderGeometry(3.2, 3.2, 0.12, 24), cobbles, stairGroup, 0, 0.06, 0, false);

  // Central stone pillar (the obstacle that pins a right-handed attacker's sword arm!)
  mesh(new THREE.CylinderGeometry(0.58, 0.62, 8.5, 16), darkStone, stairGroup, 0, 4.25, 0);

  // Curved back cutaway tower wall (180 degrees behind the stairs so camera can see inside clearly)
  const wallGeo = new THREE.CylinderGeometry(2.9, 2.9, 8.5, 20, 1, true, Math.PI * 0.75, Math.PI * 1.15);
  const wallMat = paint('stone', { base: '#7c776e', seed: 29, grime: 0.4, bump: 1.3 });
  wallMat.side = THREE.DoubleSide;
  mesh(wallGeo, wallMat, stairGroup, 0, 4.25, 0);

  // 22 clockwise ascending steps (angle decreases as y increases -> clockwise going up!)
  // Includes noticeably uneven step heights for the "uneven heights" narration beat
  let curY = 0.2;
  for (let i = 0; i < 22; i++) {
    const stepH = i % 4 === 2 ? 0.36 : i % 3 === 0 ? 0.19 : 0.26; // deliberately uneven!
    const angle = -i * 0.34 + 0.6; // clockwise going up
    const step = new THREE.Group();
    step.position.set(0, curY, 0);
    step.rotation.y = angle;
    box(2.15, stepH, 0.72, i % 2 === 0 ? stone : darkStone, step, 1.55, 0, 0);
    stairGroup.add(step);
    curY += stepH;
  }

  // Wall torches in the staircase tower & gatehouse
  const lampGlass = torchGlow;
  const windowGlass = torchGlow;
  const lampLight = new THREE.PointLight('#ff9c38', 0, 12, 1.5);
  lampLight.position.set(0, 3.2, -3.5);
  root.add(lampLight);

  return { lampLight, lampGlass, windowGlass, portcullis, drops };
}
