// Detailed 3D Pawn Storytelling World: "THE PRISONER WHO WAS PAID TO ESCAPE"
// Fully enclosed interiors (ceilings + back walls — no sky visible inside!), painted stone/brick/wood textures,
// real prison cell props (bunk, pillow, blanket, dirt pile, barred window, ceiling lights), barbed-wire yard, & enclosed apartment hallway.
import * as THREE from 'three';
import { boxUVs, canvasTexture, paint, planeUVs } from '../../engine/paint';
import { rng } from '../../engine/util';

const R = rng(777);
const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

export const MARK = V(0, 0, 0);
export const LAMP = V(3.0, 0, 2.0);
export const YARD_CENTER = V(24, 0, 0);
export const APT_CENTER = V(48, 0, 0);
export const SUN_DIR = V(0.45, 0.78, 0.42).normalize();
export const MOON_DIR = V(0.35, 0.55, -0.76).normalize();
export const MOON_SKY = V(-0.285, 0.31, -0.905).normalize();

function mat(color: string, roughness = 0.35, metalness = 0.08, emissive?: string, emissiveIntensity = 0) {
  return new THREE.MeshStandardMaterial({
    color,
    roughness,
    metalness,
    ...(emissive ? { emissive, emissiveIntensity } : {}),
  });
}

function box(w: number, h: number, d: number, m: THREE.Material | THREE.Material[], parent: THREE.Object3D, x = 0, y = 0, z = 0, shadow = true) {
  const g = new THREE.BoxGeometry(w, h, d);
  boxUVs(g, w, h, d, R);
  const o = new THREE.Mesh(g, m);
  o.position.set(x, y, z);
  o.castShadow = shadow;
  o.receiveShadow = true;
  parent.add(o);
  return o;
}

/** Glossy handcrafted 3D Pawn Actor (orange jumpsuit prisoner or dark-navy guard with cap) */
export class PawnActor {
  group = new THREE.Group();
  bodyGroup = new THREE.Group();

  constructor(color: string, headColor = '#f5ebe0', scale = 1, hasCap = false) {
    this.group.add(this.bodyGroup);
    this.group.scale.setScalar(scale);

    const pts = [
      new THREE.Vector2(0.0, 0.0),
      new THREE.Vector2(0.40, 0.0),
      new THREE.Vector2(0.40, 0.12),
      new THREE.Vector2(0.32, 0.20),
      new THREE.Vector2(0.24, 0.55),
      new THREE.Vector2(0.15, 0.90),
      new THREE.Vector2(0.22, 0.96),
      new THREE.Vector2(0.14, 1.02),
      new THREE.Vector2(0.0, 1.02),
    ];
    const body = new THREE.Mesh(new THREE.LatheGeometry(pts, 20), mat(color, 0.24, 0.08));
    body.castShadow = true;
    body.receiveShadow = true;
    this.bodyGroup.add(body);

    const head = new THREE.Mesh(new THREE.SphereGeometry(0.28, 18, 18), mat(headColor, 0.28, 0.02));
    head.position.set(0, 1.28, 0);
    head.castShadow = true;
    this.bodyGroup.add(head);

    if (hasCap) {
      const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.28, 0.14, 14), mat('#0f172a', 0.45));
      cap.position.set(0, 1.54, 0);
      const visor = box(0.36, 0.04, 0.22, mat('#0f172a', 0.45), this.bodyGroup, 0, 1.48, 0.22, false);
      visor.rotation.x = 0.1;
      this.bodyGroup.add(cap);
    }

    const eyeM = mat('#14161f', 0.15, 0.1);
    const lEye = new THREE.Mesh(new THREE.SphereGeometry(0.046, 10, 10), eyeM);
    lEye.position.set(-0.09, 1.31, 0.245);
    const rEye = new THREE.Mesh(new THREE.SphereGeometry(0.046, 10, 10), eyeM);
    rEye.position.set(0.09, 1.31, 0.245);
    this.bodyGroup.add(lEye, rEye);
  }

  place(x: number, y: number, z: number, rotY: number, t: number, opts?: { hop?: number; phase?: number; tremble?: number }) {
    this.group.visible = true;
    const hop = opts?.hop ?? 0;
    const ph = opts?.phase ?? 0;
    const tr = opts?.tremble ?? 0;
    const cycle = (t * 4.0 + ph) % 1;
    const hopY = hop ? Math.sin(cycle * Math.PI) * 0.36 * hop : 0;
    const stretch = hop ? 1 + (Math.sin(cycle * Math.PI) - 0.35) * 0.2 * hop : 1 + Math.sin(t * 2.3 + ph) * 0.02;
    const squash = 1 / Math.sqrt(stretch);

    this.group.position.set(x + (tr ? Math.sin(t * 40) * 0.025 * tr : 0), y + hopY, z);
    this.group.rotation.set(0, rotY, 0);
    this.bodyGroup.scale.set(squash, stretch, squash);
    this.bodyGroup.rotation.z = hop ? Math.sin(t * 8.0 + ph) * 0.12 * hop : 0;
  }

  hide() {
    this.group.visible = false;
  }
}

export interface World {
  lampLight: THREE.PointLight;
  lampGlass: THREE.MeshStandardMaterial;
  windowGlass: THREE.MeshStandardMaterial;
  prisoner: PawnActor;
  guard1: PawnActor;
  guard2: PawnActor;
  cellDoorPivot: THREE.Group;
  envelope: THREE.Mesh;
  noteCard: THREE.Group;
}

export function buildWorld(scene: THREE.Scene): World {
  const root = new THREE.Group();
  scene.add(root);

  // Gritty painted materials
  const concrete = paint('stone', { base: '#6e737d', seed: 11, grime: 0.45, bump: 1.2 });
  const darkConcrete = paint('stone', { base: '#4a4e57', seed: 19, grime: 0.55, bump: 1.4 });
  const cellFloorM = paint('slabs', { base: '#555a63', seed: 23, grime: 0.45, bump: 1.0 });
  const brick = paint('brick', { base: '#6b4a42', seed: 31, grime: 0.4, bump: 1.2 });
  const wood = paint('wood', { base: '#5c3c28', seed: 14, grime: 0.25 });
  const aptWallM = paint('plaster', { base: '#596070', seed: 41, grime: 0.35 });
  const ironM = mat('#1c2028', 0.35, 0.75);
  const chromeM = mat('#cbd5e1', 0.25, 0.85);
  const dirtM = mat('#3b2c20', 0.95, 0);
  const fluoM = mat('#e0f2fe', 0.1, 0, '#bae6fd', 2.2);
  const warmLampM = mat('#fef08a', 0.15, 0, '#facc15', 2.0);
  const paperM = mat('#e2e8f0', 0.6, 0);

  // =========================================================================
  // SET 1: FULLY ENCLOSED PRISON CELL BLOCK (x = 0, z = 0) — NO SKY VISIBLE!
  // =========================================================================
  const cellFloorG = new THREE.PlaneGeometry(14, 14);
  planeUVs(cellFloorG, 14, 14);
  cellFloorG.rotateX(-Math.PI / 2);
  const cellFloor = new THREE.Mesh(cellFloorG, cellFloorM);
  cellFloor.position.set(0, 0.28, 1.0);
  cellFloor.receiveShadow = true;
  root.add(cellFloor);

  // Full enclosed concrete ceiling (y = 4.2) + back, left, right, and far corridor walls!
  box(14, 0.4, 14, darkConcrete, root, 0, 4.3, 1.0, false); // CEILING!
  box(14, 4.4, 0.4, darkConcrete, root, 0, 2.2, -3.8); // Back cell wall
  box(14, 4.4, 0.4, darkConcrete, root, 0, 2.2, 7.6);  // Far corridor wall behind camera
  box(0.4, 4.4, 14, concrete, root, -4.6, 2.2, 1.5);   // Left wall
  box(0.4, 4.4, 14, concrete, root, 4.6, 2.2, 1.5);    // Right wall

  // Hanging industrial fluorescent prison ceiling lights
  for (const lz of [-1.6, 2.4]) {
    box(2.2, 0.12, 0.35, ironM, root, 0, 4.05, lz, false);
    box(2.0, 0.08, 0.22, fluoM, root, 0, 3.96, lz, false);
  }
  const cellLight = new THREE.PointLight('#cfe8ff', 16, 14, 1.4);
  cellLight.position.set(0, 3.6, -1.2);
  root.add(cellLight);
  const corrLight = new THREE.PointLight('#ffdf9e', 14, 14, 1.4);
  corrLight.position.set(0, 3.6, 2.6);
  root.add(corrLight);

  // Heavy Iron Prison Bars (z = 0.6) — left & right fixed sections ONLY (doorway x=-1.1..1.1 stays completely clear!)
  for (const bx of [-4.0, -3.35, -2.7, -2.05, -1.4, 1.4, 2.05, 2.7, 3.35, 4.0]) {
    const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, 3.8, 10), ironM);
    bar.position.set(bx, 2.18, 0.6);
    bar.castShadow = true;
    root.add(bar);
  }
  box(9.2, 0.22, 0.22, ironM, root, 0, 3.95, 0.6); // top header beam above doorway
  // Crossbars on left & right fixed sections ONLY (never blocking the open doorway!)
  box(3.1, 0.14, 0.18, ironM, root, -2.85, 1.85, 0.6);
  box(3.1, 0.14, 0.18, ironM, root, 2.85, 1.85, 0.6);
  box(0.28, 0.45, 0.24, ironM, root, 1.32, 1.65, 0.6); // heavy iron lockbox on right post

  // Hinged Iron Cell Door (pivots open when unlocked!)
  const cellDoorPivot = new THREE.Group();
  cellDoorPivot.position.set(-1.1, 0.28, 0.6);
  root.add(cellDoorPivot);
  for (const dx of [0.2, 0.65, 1.1, 1.55, 2.0]) {
    const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, 3.55, 10), ironM);
    bar.position.set(dx, 1.78, 0);
    bar.castShadow = true;
    cellDoorPivot.add(bar);
  }
  box(2.15, 0.16, 0.16, ironM, cellDoorPivot, 1.1, 0.18, 0);
  box(2.15, 0.14, 0.14, ironM, cellDoorPivot, 1.1, 1.55, 0);
  box(2.15, 0.16, 0.16, ironM, cellDoorPivot, 1.1, 3.5, 0);

  // Prison Cell Props: Iron Bunk Bed with mattress, pillow & blanket + Metal Sink/Toilet + Dirt Pile & Tunnel Hole
  box(2.4, 0.14, 1.15, ironM, root, -2.8, 1.15, -2.8);
  for (const [lx, lz] of [[-3.9, -3.3], [-1.7, -3.3], [-3.9, -2.3], [-1.7, -2.3]]) {
    box(0.08, 1.6, 0.08, ironM, root, lx, 1.08, lz);
  }
  box(2.2, 0.22, 1.0, mat('#cbd5e1', 0.85), root, -2.8, 1.32, -2.8); // mattress
  box(0.55, 0.18, 0.75, mat('#f1f5f9', 0.9), root, -3.55, 1.48, -2.8); // pillow
  box(1.2, 0.24, 1.04, mat('#475569', 0.9), root, -2.3, 1.35, -2.8); // folded blanket

  // Metal prison sink & toilet on the right wall
  box(0.65, 0.55, 0.55, chromeM, root, 3.8, 0.56, -3.1);
  box(0.75, 0.25, 0.55, chromeM, root, 3.8, 1.35, -3.2);

  // Secret Tunnel Hole + Excavated Dirt Mound beneath the bunk
  const tunnelHole = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.62, 0.08, 16), mat('#050608', 0.95));
  tunnelHole.position.set(-2.2, 0.30, -1.5);
  root.add(tunnelHole);
  const dirtMound = new THREE.Mesh(new THREE.ConeGeometry(0.55, 0.35, 12), dirtM);
  dirtMound.position.set(-1.3, 0.44, -1.8);
  root.add(dirtMound);

  // =========================================================================
  // SET 2: GRITTY PRISON YARD, BARBED-WIRE WALL & WATCHTOWER (x = 24, z = 0)
  // =========================================================================
  const yard = new THREE.Group();
  yard.position.copy(YARD_CENTER);
  root.add(yard);

  const yardFloorG = new THREE.PlaneGeometry(24, 24);
  planeUVs(yardFloorG, 24, 24);
  yardFloorG.rotateX(-Math.PI / 2);
  const yardFloor = new THREE.Mesh(yardFloorG, cellFloorM);
  yardFloor.position.set(0, 0.26, 0);
  yardFloor.receiveShadow = true;
  yard.add(yardFloor);

  // Tall Textured Concrete Outer Perimeter Wall (z = -3.8) + Coiled Barbed Wire along the top!
  box(18, 3.8, 0.7, darkConcrete, yard, 0, 2.15, -3.8);
  for (let wx = -7.5; wx <= 7.5; wx += 0.9) {
    const coil = new THREE.Mesh(new THREE.TorusGeometry(0.28, 0.03, 6, 12), ironM);
    coil.position.set(wx, 4.25, -3.8);
    coil.rotation.y = 0.4;
    yard.add(coil);
  }
  // Guard Watchtower with glass cabin & unlit searchlight housing
  box(2.2, 5.4, 2.2, concrete, yard, 3.6, 2.95, -3.4);
  box(2.6, 1.4, 2.6, ironM, yard, 3.6, 6.2, -3.4);
  box(2.7, 0.7, 2.7, mat('#1e293b', 0.2, 0.5), yard, 3.6, 6.2, -3.4, false); // dark glass cabin
  box(3.0, 0.3, 3.0, darkConcrete, yard, 3.6, 7.0, -3.4); // watchtower roof

  // Tunnel exit grate in the yard
  const yardHole = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.62, 0.08, 16), mat('#050608', 0.95));
  yardHole.position.set(-2.6, 0.30, 2.6);
  yard.add(yardHole);

  // =========================================================================
  // SET 3: FULLY ENCLOSED APARTMENT HALLWAY (x = 48, z = 0) — NO SKY VISIBLE!
  // =========================================================================
  const apt = new THREE.Group();
  apt.position.copy(APT_CENTER);
  root.add(apt);

  box(12, 0.1, 12, wood, apt, 0, 0.26, 0, false); // wooden hallway floor
  box(12, 0.4, 12, aptWallM, apt, 0, 4.2, 0, false); // FULL CEILING!
  box(12, 4.2, 0.4, aptWallM, apt, 0, 2.2, -3.0); // Front apartment wall
  box(12, 4.2, 0.4, aptWallM, apt, 0, 2.2, 6.5);  // Opposite hallway wall
  box(0.4, 4.2, 12, aptWallM, apt, -4.4, 2.2, 1.5);
  box(0.4, 4.2, 12, aptWallM, apt, 4.4, 2.2, 1.5);

  // Warm hallway ceiling pendant light
  const aptBulb = new THREE.Mesh(new THREE.SphereGeometry(0.22, 12, 12), warmLampM);
  aptBulb.position.set(0, 3.75, -0.8);
  apt.add(aptBulb);
  const aptLight = new THREE.PointLight('#ffdca8', 18, 14, 1.4);
  aptLight.position.set(0, 3.4, -0.6);
  apt.add(aptLight);

  // Apartment Front Door ("4B") with wooden frame, brass knob & welcome mat
  box(2.15, 2.95, 0.2, mat('#3d281a', 0.6), apt, 0, 1.75, -2.82); // door frame
  box(1.9, 2.8, 0.16, wood, apt, 0, 1.68, -2.76);
  const knob = new THREE.Mesh(new THREE.SphereGeometry(0.08, 10, 10), mat('#eab308', 0.25, 0.8));
  knob.position.set(0.7, 1.45, -2.62);
  apt.add(knob);
  box(1.6, 0.05, 0.9, mat('#7c5a3c', 0.9), apt, 0, 0.31, -1.7, false);

  // White Envelope waiting on the mat
  const envelope = box(0.65, 0.04, 0.42, paperM, apt, 0, 0.35, -1.65, false);

  // Floating Photo / Handwritten Note Card
  const photoTex = canvasTexture(256, 180, (c) => {
    c.fillStyle = '#e2e8f0'; c.fillRect(0, 0, 256, 180);
    c.fillStyle = '#1e293b'; c.fillRect(14, 14, 228, 132);
    c.fillStyle = '#090b10';
    c.beginPath(); c.ellipse(128, 128, 52, 16, 0, 0, Math.PI * 2); c.fill();
    c.fillStyle = '#ea580c';
    c.beginPath(); c.arc(128, 66, 16, 0, Math.PI * 2); c.fill();
    c.beginPath(); c.moveTo(114, 118); c.lineTo(142, 118); c.lineTo(134, 80); c.lineTo(122, 80); c.fill();
    c.fillStyle = '#334155'; c.font = 'bold 14px monospace'; c.textAlign = 'center';
    c.fillText('SURVEILLANCE PHOTO', 128, 166);
  });
  const noteTex = canvasTexture(320, 220, (c) => {
    c.fillStyle = '#fef9c3'; c.fillRect(0, 0, 320, 220);
    c.strokeStyle = '#ca8a04'; c.lineWidth = 8; c.strokeRect(10, 10, 300, 200);
    c.fillStyle = '#18181b'; c.font = 'bold 26px sans-serif'; c.textAlign = 'center';
    c.fillText('Thank you for', 160, 74);
    c.fillText('showing us how', 160, 114);
    c.fillText('to escape.', 160, 154);
  });

  const noteCard = new THREE.Group();
  noteCard.position.set(0, 1.55, -0.4);
  noteCard.visible = false;
  apt.add(noteCard);
  const frontPlane = new THREE.Mesh(new THREE.PlaneGeometry(1.25, 0.88), new THREE.MeshBasicMaterial({ map: photoTex }));
  frontPlane.position.z = 0.02;
  const backPlane = new THREE.Mesh(new THREE.PlaneGeometry(1.25, 0.88), new THREE.MeshBasicMaterial({ map: noteTex }));
  backPlane.rotation.y = Math.PI;
  backPlane.position.z = -0.02;
  noteCard.add(frontPlane, backPlane);

  // =========================================================================
  // CAST: Orange Jumpsuit Prisoner + 2 Navy-Blue Guard Pawns
  // =========================================================================
  const prisoner = new PawnActor('#ea580c', '#f5ebe0', 1.0);
  const guard1 = new PawnActor('#1e293b', '#f5ebe0', 1.08, true);
  const guard2 = new PawnActor('#1e293b', '#f5ebe0', 1.08, true);
  for (const p of [prisoner, guard1, guard2]) {
    root.add(p.group);
    p.hide();
  }

  const lampGlass = warmLampM;
  const windowGlass = fluoM;
  const lampLight = new THREE.PointLight('#fbbf24', 12, 16, 1.5);
  lampLight.position.set(24, 5.5, 1.5);
  root.add(lampLight);

  return { lampLight, lampGlass, windowGlass, prisoner, guard1, guard2, cellDoorPivot, envelope, noteCard };
}
