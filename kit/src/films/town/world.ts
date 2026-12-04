// Authentic Roblox-style 3D World + R6 Blocky Character Rigs (4 sets, ultra-fast for GitHub Actions)
// 1. Roblox Suburban Neighborhood Street (x = -22, z = 0)
// 2. Roblox Classroom with Chalkboard & Desks (x = -22, z = -20)
// 3. Town School Exterior with Yellow School Bus (x = 0, z = 0)
// 4. School Hallway with Blue Lockers (x = 18, z = 0)
import * as THREE from 'three';
import { canvasTexture } from '../../engine/paint';

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

export const MARK = V(0, 0, 2.0);
export const LAMP = V(4.0, 0, 3.0);
export const SUBURB_CENTER = V(-22, 0, 0);
export const CLASSROOM_CENTER = V(-22, 0, -20);
export const HALLWAY_CENTER = V(18, 0, 0);
export const SUN_DIR = V(0.5, 0.8, 0.4).normalize();
export const MOON_DIR = V(0.35, 0.55, -0.76).normalize();
export const MOON_SKY = V(-0.285, 0.31, -0.905).normalize();

/** Classic Roblox plastic stud texture (lightweight 64x64 repeating canvas) */
function studTex(baseHex: string, repeatX = 1, repeatY = 1) {
  const tex = canvasTexture(64, 64, (c) => {
    c.fillStyle = baseHex;
    c.fillRect(0, 0, 64, 64);
    for (const [x, y] of [[16, 16], [48, 16], [16, 48], [48, 48]]) {
      c.fillStyle = 'rgba(255,255,255,0.14)';
      c.beginPath(); c.arc(x, y - 1, 9, 0, Math.PI * 2); c.fill();
      c.fillStyle = 'rgba(0,0,0,0.12)';
      c.beginPath(); c.arc(x, y + 1, 9, 0, Math.PI * 2); c.fill();
      c.fillStyle = baseHex;
      c.beginPath(); c.arc(x, y, 7.5, 0, Math.PI * 2); c.fill();
    }
  });
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  return tex;
}

function mat(color: string, roughness = 0.45, emissive?: string, emissiveIntensity = 0) {
  return new THREE.MeshStandardMaterial({
    color,
    roughness,
    ...(emissive ? { emissive, emissiveIntensity } : {}),
  });
}

function box(w: number, h: number, d: number, m: THREE.Material | THREE.Material[], parent: THREE.Object3D, x = 0, y = 0, z = 0, shadow = true) {
  const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m);
  o.position.set(x, y, z);
  o.castShadow = shadow;
  o.receiveShadow = true;
  parent.add(o);
  return o;
}

/** Iconic Roblox R6 face texture (wrapped on cylinder front) */
function faceTex(skin: string, expr: 'smile' | 'smirk' | 'shock' | 'angry') {
  return canvasTexture(256, 128, (c) => {
    c.fillStyle = skin;
    c.fillRect(0, 0, 256, 128);
    // Front face is centered at x = 128
    c.fillStyle = '#141418';
    if (expr === 'shock') {
      c.beginPath(); c.arc(106, 54, 10, 0, Math.PI * 2); c.fill();
      c.beginPath(); c.arc(150, 54, 10, 0, Math.PI * 2); c.fill();
      c.fillStyle = '#ffffff';
      c.beginPath(); c.arc(109, 50, 3.5, 0, Math.PI * 2); c.fill();
      c.beginPath(); c.arc(153, 50, 3.5, 0, Math.PI * 2); c.fill();
    } else {
      c.beginPath(); c.ellipse(108, 54, 6, 10, 0, 0, Math.PI * 2); c.fill();
      c.beginPath(); c.ellipse(148, 54, 6, 10, 0, 0, Math.PI * 2); c.fill();
      c.fillStyle = '#ffffff';
      c.beginPath(); c.arc(110, 50, 2.5, 0, Math.PI * 2); c.fill();
      c.beginPath(); c.arc(150, 50, 2.5, 0, Math.PI * 2); c.fill();
    }
    c.strokeStyle = '#141418';
    c.lineWidth = 5;
    c.lineCap = 'round';
    if (expr === 'angry') {
      c.beginPath(); c.moveTo(94, 36); c.lineTo(116, 44); c.stroke();
      c.beginPath(); c.moveTo(162, 36); c.lineTo(140, 44); c.stroke();
    } else if (expr === 'smirk') {
      c.beginPath(); c.moveTo(96, 38); c.lineTo(116, 36); c.stroke();
      c.beginPath(); c.moveTo(140, 40); c.lineTo(160, 33); c.stroke();
    }
    c.beginPath();
    if (expr === 'smile') {
      c.arc(128, 74, 16, 0.15 * Math.PI, 0.85 * Math.PI);
      c.stroke();
    } else if (expr === 'smirk') {
      c.moveTo(112, 84);
      c.quadraticCurveTo(132, 92, 150, 76);
      c.stroke();
    } else if (expr === 'shock') {
      c.fillStyle = '#221418';
      c.ellipse(128, 88, 11, 15, 0, 0, Math.PI * 2);
      c.fill();
    } else {
      c.moveTo(112, 92);
      c.quadraticCurveTo(128, 78, 144, 92);
      c.stroke();
    }
  });
}

function numberTex(num: string, color: string, bg: string) {
  return canvasTexture(256, 128, (c) => {
    c.clearRect(0, 0, 256, 128);
    c.fillStyle = bg;
    c.beginPath();
    c.roundRect(16, 16, 224, 96, 26);
    c.fill();
    c.strokeStyle = color;
    c.lineWidth = 7;
    c.stroke();
    c.fillStyle = color;
    c.font = '900 72px sans-serif';
    c.textAlign = 'center';
    c.textBaseline = 'middle';
    c.fillText(num, 128, 66);
  });
}

export interface BlockySpec {
  shirt: string;
  pants: string;
  skin: string;
  hair: string;
  expr: 'smile' | 'smirk' | 'shock' | 'angry';
  num: string;
  numColor?: string;
  scale?: number;
}

/** Classic Roblox R6 Articulated 3D Avatar */
export class BlockyAvatar {
  group = new THREE.Group();
  head: THREE.Group;
  lArm: THREE.Group;
  rArm: THREE.Group;
  lLeg: THREE.Group;
  rLeg: THREE.Group;
  badge: THREE.Mesh;
  badgeMat: THREE.MeshBasicMaterial;
  private altBadgeTex?: THREE.CanvasTexture;
  private mainBadgeTex: THREE.CanvasTexture;

  constructor(spec: BlockySpec) {
    this.group.scale.setScalar(spec.scale ?? 1);
    const skinM = mat(spec.skin, 0.4);
    const shirtM = mat(spec.shirt, 0.5);
    const pantsM = mat(spec.pants, 0.55);
    const hairM = mat(spec.hair, 0.6);

    // Legs (R6 chunky proportions)
    this.lLeg = new THREE.Group(); this.lLeg.position.set(-0.2, 0.72, 0);
    box(0.36, 0.72, 0.36, pantsM, this.lLeg, 0, -0.36, 0);
    this.group.add(this.lLeg);

    this.rLeg = new THREE.Group(); this.rLeg.position.set(0.2, 0.72, 0);
    box(0.36, 0.72, 0.36, pantsM, this.rLeg, 0, -0.36, 0);
    this.group.add(this.rLeg);

    // Torso (R6 2x2x1 brick)
    box(0.76, 0.74, 0.38, shirtM, this.group, 0, 1.09, 0);

    // Arms (R6 1x2x1 bricks)
    this.lArm = new THREE.Group(); this.lArm.position.set(-0.56, 1.42, 0);
    box(0.32, 0.72, 0.32, skinM, this.lArm, 0, -0.34, 0);
    box(0.34, 0.28, 0.34, shirtM, this.lArm, 0, -0.1, 0);
    this.group.add(this.lArm);

    this.rArm = new THREE.Group(); this.rArm.position.set(0.56, 1.42, 0);
    box(0.32, 0.72, 0.32, skinM, this.rArm, 0, -0.34, 0);
    box(0.34, 0.28, 0.34, shirtM, this.rArm, 0, -0.1, 0);
    this.group.add(this.rArm);

    // Classic Roblox Cylindrical Head
    this.head = new THREE.Group(); this.head.position.set(0, 1.48, 0);
    const fTex = faceTex(spec.skin, spec.expr);
    const sideM = new THREE.MeshStandardMaterial({ map: fTex, roughness: 0.38 });
    const headMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.29, 0.29, 0.52, 16), [sideM, skinM, skinM]);
    headMesh.position.set(0, 0.26, 0);
    headMesh.rotation.y = Math.PI; // face forward (+z)
    headMesh.castShadow = true;
    this.head.add(headMesh);

    // Blocky Roblox Hair
    box(0.62, 0.16, 0.62, hairM, this.head, 0, 0.54, -0.02);
    box(0.62, 0.34, 0.18, hairM, this.head, 0, 0.34, -0.24);
    this.group.add(this.head);

    // Floating Glowing Number Badge
    const nc = spec.numColor ?? '#38f2ff';
    this.mainBadgeTex = numberTex(spec.num, nc, 'rgba(10, 16, 30, 0.88)');
    this.badgeMat = new THREE.MeshBasicMaterial({ map: this.mainBadgeTex, transparent: true, side: THREE.DoubleSide });
    this.badge = new THREE.Mesh(new THREE.PlaneGeometry(0.96, 0.48), this.badgeMat);
    this.badge.position.set(0, 2.45, 0);
    this.group.add(this.badge);
  }

  setAltNumber(num: string, color: string) {
    this.altBadgeTex = numberTex(num, color, 'rgba(42, 6, 10, 0.94)');
  }

  useAltNumber(on: boolean) {
    if (!this.altBadgeTex) return;
    this.badgeMat.map = on ? this.altBadgeTex : this.mainBadgeTex;
    this.badgeMat.needsUpdate = true;
  }

  pose(x: number, y: number, z: number, rotY: number, t: number, opts?: { walk?: number; armsUp?: boolean; point?: boolean; headY?: number }) {
    this.group.visible = true;
    this.group.position.set(x, y, z);
    this.group.rotation.y = rotY;
    const w = opts?.walk ?? 0;
    const swing = w ? Math.sin(w * 7.5) * 0.65 : 0;
    this.lLeg.rotation.x = swing;
    this.rLeg.rotation.x = -swing;
    this.lArm.rotation.x = opts?.armsUp ? -2.4 : -swing * 0.8;
    this.rArm.rotation.x = opts?.armsUp ? -2.4 : opts?.point ? -1.45 : swing * 0.8;
    this.head.rotation.y = opts?.headY ?? Math.sin(t * 1.5) * 0.08;
    this.badge.position.y = 2.45 + Math.sin(t * 3.8 + x) * 0.08;
  }

  hide() {
    this.group.visible = false;
  }
}

export interface World {
  lampLight: THREE.PointLight;
  lampGlass: THREE.MeshStandardMaterial;
  windowGlass: THREE.MeshStandardMaterial;
  avatars: {
    leo: BlockyAvatar;
    friend: BlockyAvatar;
    teacher: BlockyAvatar;
    kid1: BlockyAvatar;
    kid2: BlockyAvatar;
    bully: BlockyAvatar;
  };
}

export function buildWorld(scene: THREE.Scene): World {
  const root = new THREE.Group();
  scene.add(root);

  // Classic Roblox Studded Green Baseplate
  const grassMat = new THREE.MeshStandardMaterial({ map: studTex('#56b349', 80, 80), roughness: 0.75 });
  const grass = new THREE.Mesh(new THREE.PlaneGeometry(240, 240), grassMat);
  grass.rotation.x = -Math.PI / 2;
  grass.receiveShadow = true;
  root.add(grass);

  const roadM = mat('#363a42', 0.85);
  const sideM = mat('#ced4de', 0.75);
  const stripeM = mat('#ffffff', 0.6);
  const winM = mat('#8ce0ff', 0.15, '#a8e8ff', 0.4);

  // =========================================================================
  // SET 1: ROBLOX SUBURBAN NEIGHBORHOOD (x = -22, z = 0)
  // =========================================================================
  const sub = new THREE.Group();
  sub.position.copy(SUBURB_CENTER);
  root.add(sub);
  box(20, 0.05, 5.5, roadM, sub, 0, 0.025, 5.5, false);
  box(20, 0.07, 3.0, sideM, sub, 0, 0.035, 1.5, false);
  for (let x = -8; x <= 8; x += 2.6) box(1.3, 0.06, 0.25, stripeM, sub, x, 0.03, 5.5, false);

  // 3 Bright Roblox Houses (Blue, Yellow, Coral)
  for (const [hx, col, roofCol] of [[-5.5, '#6ec6ff', '#2b59c3'], [0, '#ffe066', '#d9534f'], [5.5, '#ff9f80', '#2e8b57']] as [number, string, string][]) {
    box(4.2, 3.6, 4.0, mat(col, 0.5), sub, hx, 1.8, -2.5);
    const roof = new THREE.Mesh(new THREE.ConeGeometry(3.3, 2.0, 4), mat(roofCol, 0.55));
    roof.position.set(hx, 4.6, -2.5);
    roof.rotation.y = Math.PI / 4;
    roof.castShadow = true;
    sub.add(roof);
    box(1.0, 1.9, 0.15, mat('#5c3c24', 0.6), sub, hx, 0.95, -0.46);
    box(0.9, 0.9, 0.15, winM, sub, hx - 1.2, 2.3, -0.46, false);
    box(0.9, 0.9, 0.15, winM, sub, hx + 1.2, 2.3, -0.46, false);
  }

  // =========================================================================
  // SET 2: ROBLOX CLASSROOM (x = -22, z = -20)
  // =========================================================================
  const cls = new THREE.Group();
  cls.position.copy(CLASSROOM_CENTER);
  root.add(cls);
  box(10, 0.1, 10, mat('#e6d5b8', 0.6), cls, 0, 0.05, 0, false); // wooden floor
  box(10, 4.5, 0.3, mat('#f5f0e1', 0.7), cls, 0, 2.25, -4.5); // front wall
  box(0.3, 4.5, 10, mat('#efe8d5', 0.7), cls, -4.8, 2.25, 0);
  box(0.3, 4.5, 10, mat('#efe8d5', 0.7), cls, 4.8, 2.25, 0);
  // Green chalkboard with math
  const boardTex = canvasTexture(256, 128, (c) => {
    c.fillStyle = '#1e5631'; c.fillRect(0, 0, 256, 128);
    c.strokeStyle = '#8b5a2b'; c.lineWidth = 10; c.strokeRect(5, 5, 246, 118);
    c.fillStyle = '#ffffff'; c.font = 'bold 34px sans-serif';
    c.fillText('2 + 2 = 4', 46, 56);
    c.fillText('NO LIES!', 52, 100);
  });
  const board = new THREE.Mesh(new THREE.PlaneGeometry(4.6, 2.2), new THREE.MeshBasicMaterial({ map: boardTex }));
  board.position.set(0, 2.5, -4.3);
  cls.add(board);
  // Student desks
  for (const dx of [-2.0, 0, 2.0]) {
    box(1.3, 0.75, 0.8, mat('#c68b59', 0.6), cls, dx, 0.42, 0.8);
  }

  // =========================================================================
  // SET 3: TOWN SCHOOL EXTERIOR + YELLOW SCHOOL BUS (x = 0, z = 0)
  // =========================================================================
  box(26, 0.06, 5.5, sideM, root, 0, 0.03, 2.5, false);
  box(26, 0.04, 6.0, roadM, root, 0, 0.02, 8.2, false);
  for (let x = -8; x <= 8; x += 2.2) box(1.1, 0.05, 0.35, stripeM, root, x, 0.025, 8.2, false);

  box(14, 6.2, 6.0, mat('#d15b47', 0.65), root, 0, 3.1, -3.5);
  box(14.5, 0.5, 6.5, mat('#2b4570', 0.55), root, 0, 6.45, -3.5);
  box(4.2, 0.35, 1.8, mat('#2b4570', 0.55), root, 0, 3.4, 0.3);
  box(2.4, 2.8, 0.2, mat('#3b82f6', 0.45), root, 0, 1.4, -0.45);
  for (const wx of [-4.6, -2.8, 2.8, 4.6]) {
    box(1.3, 1.4, 0.15, winM, root, wx, 4.5, -0.46, false);
    box(1.3, 1.4, 0.15, winM, root, wx, 2.1, -0.46, false);
  }
  const signTex = canvasTexture(256, 64, (c) => {
    c.fillStyle = '#1e3a5f'; c.fillRect(0, 0, 256, 64);
    c.fillStyle = '#ffd166'; c.font = '900 36px sans-serif';
    c.textAlign = 'center'; c.textBaseline = 'middle';
    c.fillText('TOWN SCHOOL', 128, 34);
  });
  const sign = new THREE.Mesh(new THREE.PlaneGeometry(3.8, 0.95), new THREE.MeshBasicMaterial({ map: signTex }));
  sign.position.set(0, 4.35, -0.42);
  root.add(sign);

  // Classic Blocky Yellow School Bus parked at the curb!
  const bus = new THREE.Group();
  bus.position.set(-5.8, 0, 6.4);
  root.add(bus);
  box(5.2, 2.1, 2.2, mat('#facc15', 0.45), bus, 0, 1.45, 0);
  box(1.2, 1.2, 2.0, mat('#facc15', 0.45), bus, 3.1, 1.0, 0); // hood
  box(4.6, 0.7, 2.26, winM, bus, -0.1, 1.85, 0, false); // windows
  for (const [wx, wz] of [[-1.6, 1.1], [2.2, 1.1], [-1.6, -1.1], [2.2, -1.1]]) {
    box(0.85, 0.85, 0.3, mat('#18181b', 0.8), bus, wx, 0.45, wz);
  }

  // Blocky Roblox Trees
  for (const [tx, tz] of [[-8.5, 1.0], [8.5, 1.0], [-29, 2.0], [-15, 2.0]] as [number, number][]) {
    box(0.65, 2.2, 0.65, mat('#7a4e2d', 0.75), root, tx, 1.1, tz);
    box(2.5, 2.3, 2.5, mat('#34a853', 0.65), root, tx, 3.0, tz);
  }

  // =========================================================================
  // SET 4: SCHOOL HALLWAY & BLUE LOCKERS (x = 18, z = 0)
  // =========================================================================
  const hall = new THREE.Group();
  hall.position.copy(HALLWAY_CENTER);
  root.add(hall);
  box(7.0, 0.1, 14.0, mat('#e2e8f0', 0.45), hall, 0, 0.05, 0, false);
  box(0.3, 4.2, 14.0, mat('#f5f0dc', 0.65), hall, -3.5, 2.1, 0);
  box(0.3, 4.2, 14.0, mat('#f5f0dc', 0.65), hall, 3.5, 2.1, 0);
  box(7.2, 4.2, 0.3, mat('#e8e1c8', 0.65), hall, 0, 2.1, -7.0);
  const lockerM = mat('#2563eb', 0.4);
  for (let z = -5.5; z <= 3.5; z += 1.05) {
    box(0.65, 2.3, 0.95, lockerM, hall, -3.0, 1.2, z);
    box(0.65, 2.3, 0.95, lockerM, hall, 3.0, 1.2, z);
  }

  // =========================================================================
  // ROBLOX R6 CHARACTERS WITH FLOATING GLOWING NUMBERS
  // =========================================================================
  const leo = new BlockyAvatar({ shirt: '#f8fafc', pants: '#1e293b', skin: '#ffd59e', hair: '#231b17', expr: 'smirk', num: '0', numColor: '#4dff88' });
  leo.setAltNumber('999', '#ff2a3c');

  const friend = new BlockyAvatar({ shirt: '#2563eb', pants: '#1e293b', skin: '#ffd59e', hair: '#6b4226', expr: 'shock', num: '12', numColor: '#38f2ff' });
  const teacher = new BlockyAvatar({ shirt: '#9333ea', pants: '#334155', skin: '#f5c799', hair: '#4a3222', expr: 'smile', num: '50', numColor: '#ffd166', scale: 1.15 });
  const kid1 = new BlockyAvatar({ shirt: '#f59e0b', pants: '#374151', skin: '#ffd59e', hair: '#7c4a26', expr: 'smile', num: '12', numColor: '#38f2ff' });
  const kid2 = new BlockyAvatar({ shirt: '#ec4899', pants: '#1f2937', skin: '#e6b486', hair: '#1e1815', expr: 'smile', num: '20', numColor: '#38f2ff' });
  const bully = new BlockyAvatar({ shirt: '#ef4444', pants: '#18181b', skin: '#f0be8e', hair: '#1f1a17', expr: 'angry', num: '84', numColor: '#ff8c42', scale: 1.14 });

  const avatars = { leo, friend, teacher, kid1, kid2, bully };
  for (const av of Object.values(avatars)) {
    root.add(av.group);
    av.hide();
  }

  const lampGlass = mat('#ffffff', 0.2, '#ffffff', 1);
  const windowGlass = winM;
  const lampLight = new THREE.PointLight('#fff4e0', 0, 14, 1.5);
  lampLight.position.set(18, 3.6, 0);
  root.add(lampLight);

  return { lampLight, lampGlass, windowGlass, avatars };
}
