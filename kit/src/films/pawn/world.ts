// Complete 3D Pawn Storytelling World: "The Town That Danced Until It Collapsed" (1518)
// Pure Three.js — handcrafted glossy pawns, tabletop dioramas, fast 1024x1024 shadows.
import * as THREE from 'three';

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

export const MARK = V(0, 0, 0);
export const LAMP = V(4.0, 0, 3.0);
export const SHRINE_CENTER = V(18, 0, 0);
export const SUN_DIR = V(0.55, 0.85, 0.45).normalize();
export const MOON_DIR = V(0.35, 0.55, -0.76).normalize();
export const MOON_SKY = V(-0.285, 0.31, -0.905).normalize();

function mat(color: string, roughness = 0.25, metalness = 0.05, emissive?: string, emissiveIntensity = 0) {
  return new THREE.MeshStandardMaterial({
    color,
    roughness,
    metalness,
    ...(emissive ? { emissive, emissiveIntensity } : {}),
  });
}

/** Glossy, handcrafted 3D Chess-Pawn character with squash-and-stretch, hopping, and collapse */
export class PawnActor {
  group = new THREE.Group();
  bodyGroup = new THREE.Group();

  constructor(color: string, headColor = '#fff6eb', scale = 1) {
    this.group.add(this.bodyGroup);
    this.group.scale.setScalar(scale);

    const pts = [
      new THREE.Vector2(0.0, 0.0),
      new THREE.Vector2(0.42, 0.0),
      new THREE.Vector2(0.42, 0.12),
      new THREE.Vector2(0.34, 0.20),
      new THREE.Vector2(0.26, 0.55),
      new THREE.Vector2(0.16, 0.92),
      new THREE.Vector2(0.24, 0.98),
      new THREE.Vector2(0.15, 1.04),
      new THREE.Vector2(0.0, 1.04),
    ];
    const body = new THREE.Mesh(new THREE.LatheGeometry(pts, 20), mat(color, 0.22, 0.08));
    body.castShadow = true;
    body.receiveShadow = true;
    this.bodyGroup.add(body);

    const head = new THREE.Mesh(new THREE.SphereGeometry(0.29, 18, 18), mat(headColor, 0.28, 0.02));
    head.position.set(0, 1.30, 0);
    head.castShadow = true;
    this.bodyGroup.add(head);

    const eyeM = mat('#1a1b22', 0.15, 0.1);
    const lEye = new THREE.Mesh(new THREE.SphereGeometry(0.048, 10, 10), eyeM);
    lEye.position.set(-0.095, 1.33, 0.255);
    const rEye = new THREE.Mesh(new THREE.SphereGeometry(0.048, 10, 10), eyeM);
    rEye.position.set(0.095, 1.33, 0.255);
    this.bodyGroup.add(lEye, rEye);
  }

  /** Bouncy squash-and-stretch hopping! */
  hop(x: number, z: number, rotY: number, t: number, phase: number, energy = 1, baseY = 0.28) {
    this.group.visible = true;
    const cycle = (t * 3.8 + phase) % 1;
    const hopY = Math.sin(cycle * Math.PI) * 0.42 * energy;
    const stretch = 1 + (Math.sin(cycle * Math.PI) - 0.35) * 0.22 * energy;
    const squash = 1 / Math.sqrt(stretch);

    this.group.position.set(x, baseY + hopY, z);
    this.group.rotation.set(0, rotY + Math.sin(t * 4.5 + phase) * 0.35 * energy, 0);
    this.bodyGroup.scale.set(squash, stretch, squash);
    this.bodyGroup.rotation.set(0, 0, Math.sin(t * 7.6 + phase) * 0.18 * energy);
  }

  /** Calm standing with gentle breathing */
  stand(x: number, z: number, rotY: number, t: number, phase: number, baseY = 0.28) {
    this.group.visible = true;
    const breath = 1 + Math.sin(t * 2.4 + phase) * 0.025;
    this.group.position.set(x, baseY, z);
    this.group.rotation.set(0, rotY, 0);
    this.bodyGroup.scale.set(1 / Math.sqrt(breath), breath, 1 / Math.sqrt(breath));
    this.bodyGroup.rotation.set(0, 0, Math.sin(t * 1.6 + phase) * 0.03);
  }

  /** Smoothly tip over sideways onto the plaza (k: 0 = upright, 1 = fallen on side) */
  collapse(x: number, z: number, rotY: number, k: number, baseY = 0.28) {
    this.group.visible = true;
    const clamped = Math.max(0, Math.min(1, k));
    this.group.position.set(x, baseY + clamped * 0.26, z);
    this.group.rotation.set(0, rotY, 0);
    this.bodyGroup.scale.set(1, 1, 1);
    this.bodyGroup.rotation.set(0, 0, -clamped * (Math.PI / 2));
  }

  hide() {
    this.group.visible = false;
  }
}

export interface World {
  lampLight: THREE.PointLight;
  lampGlass: THREE.MeshStandardMaterial;
  windowGlass: THREE.MeshStandardMaterial;
  stage: THREE.Group;
  pawns: PawnActor[];
}

export function buildWorld(scene: THREE.Scene): World {
  const root = new THREE.Group();
  scene.add(root);

  // Clean pastel studio floor
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(240, 240), mat('#d8e2dc', 0.85));
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  root.add(floor);

  const woodM = mat('#c89f72', 0.55);
  const darkWoodM = mat('#6e4a2e', 0.65);
  const stoneM = mat('#e9e4db', 0.7);
  const shrineStoneM = mat('#b8b2a6', 0.65);
  const goldM = mat('#eab308', 0.25, 0.7);
  const candleGlowM = mat('#ffcf66', 0.2, 0.0, '#ffaa33', 2.0);

  // =========================================================================
  // DIORAMA 1: 1518 EUROPEAN TOWN TABLETOP BOARD (x = 0, z = 0)
  // =========================================================================
  const base = new THREE.Mesh(new THREE.BoxGeometry(12.2, 0.5, 12.2), woodM);
  base.receiveShadow = true;
  base.castShadow = true;
  root.add(base);

  const plaza = new THREE.Mesh(new THREE.BoxGeometry(11.2, 0.06, 11.2), stoneM);
  plaza.position.set(0, 0.26, 0);
  plaza.receiveShadow = true;
  root.add(plaza);

  // Cozy miniature stylized European houses around the back & sides
  const houseSpecs: [number, number, string, string, number][] = [
    [-3.8, -3.7, '#f4d5b0', '#c85a46', 2.6],
    [0.0, -4.1, '#e8d5c4', '#4a6fa5', 3.2],
    [3.8, -3.7, '#f2e2c4', '#d97757', 2.5],
    [-4.1, 0.2, '#e2d4c0', '#7a5c4a', 2.4],
    [4.1, 0.2, '#ebd9c5', '#b55248', 2.7],
  ];
  for (const [hx, hz, wallCol, roofCol, h] of houseSpecs) {
    const g = new THREE.Group();
    g.position.set(hx, 0.28, hz);
    root.add(g);
    const body = new THREE.Mesh(new THREE.BoxGeometry(2.3, h, 2.1), mat(wallCol, 0.55));
    body.position.y = h / 2;
    body.castShadow = true;
    body.receiveShadow = true;
    g.add(body);
    const roof = new THREE.Mesh(new THREE.ConeGeometry(1.9, 1.35, 4), mat(roofCol, 0.5));
    roof.position.y = h + 0.67;
    roof.rotation.y = Math.PI / 4;
    roof.castShadow = true;
    g.add(roof);
  }

  // Stylized toy trees
  for (const [tx, tz] of [[-4.2, 3.6], [4.2, 3.6], [-2.1, -4.5], [2.1, -4.5]]) {
    const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.16, 0.9, 10), darkWoodM);
    trunk.position.set(tx, 0.72, tz);
    trunk.castShadow = true;
    root.add(trunk);
    const leaves = new THREE.Mesh(new THREE.SphereGeometry(0.62, 14, 14), mat('#5ea862', 0.55));
    leaves.position.set(tx, 1.45, tz);
    leaves.castShadow = true;
    root.add(leaves);
  }

  // Wooden Musicians' Stage (toggled visible in Scene 5)
  const stage = new THREE.Group();
  stage.position.set(0, 0.28, -2.0);
  root.add(stage);
  const deck = new THREE.Mesh(new THREE.BoxGeometry(4.4, 0.45, 2.0), darkWoodM);
  deck.position.y = 0.225;
  deck.castShadow = true;
  deck.receiveShadow = true;
  stage.add(deck);
  // Miniature medieval bass drum on stage
  const drum = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.35, 0.45, 14), mat('#b5653d', 0.5));
  drum.position.set(0, 0.8, 0.2);
  drum.rotation.z = Math.PI / 2;
  drum.castShadow = true;
  stage.add(drum);

  // =========================================================================
  // DIORAMA 2: MINIATURE STONE RELIGIOUS SHRINE BOARD (x = 18, z = 0)
  // =========================================================================
  const shrine = new THREE.Group();
  shrine.position.copy(SHRINE_CENTER);
  root.add(shrine);

  const sBase = new THREE.Mesh(new THREE.BoxGeometry(10.5, 0.5, 10.5), woodM);
  sBase.receiveShadow = true;
  sBase.castShadow = true;
  shrine.add(sBase);

  const sFloor = new THREE.Mesh(new THREE.BoxGeometry(9.6, 0.06, 9.6), mat('#dad4c8', 0.7));
  sFloor.position.y = 0.26;
  sFloor.receiveShadow = true;
  shrine.add(sFloor);

  // Stone shrine sanctuary arch & altar
  const sBack = new THREE.Mesh(new THREE.BoxGeometry(5.6, 4.2, 0.6), shrineStoneM);
  sBack.position.set(0, 2.38, -2.6);
  sBack.castShadow = true;
  sBack.receiveShadow = true;
  shrine.add(sBack);

  for (const px of [-2.4, 2.4]) {
    const pillar = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.36, 4.0, 12), shrineStoneM);
    pillar.position.set(px, 2.28, -0.6);
    pillar.castShadow = true;
    shrine.add(pillar);
  }
  const sRoof = new THREE.Mesh(new THREE.BoxGeometry(6.0, 0.5, 2.8), mat('#5c677d', 0.55));
  sRoof.position.set(0, 4.5, -1.6);
  sRoof.castShadow = true;
  shrine.add(sRoof);

  const altar = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.9, 0.9), stoneM);
  altar.position.set(0, 0.73, -1.6);
  altar.castShadow = true;
  shrine.add(altar);

  // Golden Cross on altar
  const crossV = new THREE.Mesh(new THREE.BoxGeometry(0.14, 1.1, 0.1), goldM);
  crossV.position.set(0, 1.72, -1.6);
  const crossH = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.14, 0.1), goldM);
  crossH.position.set(0, 1.95, -1.6);
  shrine.add(crossV, crossH);

  // Glowing Candles
  for (const [cx, cy, cz] of [[-0.7, 1.32, -1.4], [0.7, 1.32, -1.4], [-1.5, 0.45, 0.6], [1.5, 0.45, 0.6]]) {
    const wax = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.07, 0.28, 8), stoneM);
    wax.position.set(cx, cy, cz);
    shrine.add(wax);
    const flame = new THREE.Mesh(new THREE.SphereGeometry(0.075, 8, 8), candleGlowM);
    flame.position.set(cx, cy + 0.18, cz);
    shrine.add(flame);
  }

  // =========================================================================
  // 12 GLOSSY 3D PAWN ACTORS
  // 0: Lead Crimson Woman | 1..9: Townspeople | 10..11: Musicians (Royal Gold/Blue)
  // =========================================================================
  const colors = [
    '#d63a49', // 0: lead woman (crimson)
    '#2b7a78', '#e09f3e', '#3a6ea5', '#7b5ea7', '#e76f51',
    '#4f772d', '#c96480', '#577590', '#f4a261',
    '#d4a017', '#1d3557', // 10, 11: musicians
  ];
  const pawns = colors.map((c, i) => {
    const p = new PawnActor(c, '#fff6eb', i === 0 ? 1.08 : 0.95);
    root.add(p.group);
    p.hide();
    return p;
  });

  const lampGlass = candleGlowM;
  const windowGlass = candleGlowM;
  const lampLight = new THREE.PointLight('#ffcf86', 0, 14, 1.5);
  lampLight.position.set(18, 3.2, -0.5);
  root.add(lampLight);

  return { lampLight, lampGlass, windowGlass, stage, pawns };
}
