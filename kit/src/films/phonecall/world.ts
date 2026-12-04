// 3D Pawn Storytelling World: "THE PHONE CALL FROM TOMORROW" (2:13 AM Apartment Diorama)
// Pure Three.js — glossy pawns, glowing 2:13 clock, smartphone, front door with peephole, hinged bedroom door.
import * as THREE from 'three';
import { canvasTexture } from '../../engine/paint';

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

export const MARK = V(0, 0, 0);
export const LAMP = V(3.0, 0, 2.0);
export const SUN_DIR = V(0.4, 0.7, 0.5).normalize();
export const MOON_DIR = V(0.35, 0.55, -0.76).normalize();
export const MOON_SKY = V(-0.285, 0.31, -0.905).normalize();

function mat(color: string, roughness = 0.35, metalness = 0.05, emissive?: string, emissiveIntensity = 0) {
  return new THREE.MeshStandardMaterial({
    color,
    roughness,
    metalness,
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

/** Glossy 3D Pawn Actor with tremble, lean, and smooth hopping */
export class PawnActor {
  group = new THREE.Group();
  bodyGroup = new THREE.Group();

  constructor(color: string, headColor = '#f5ebe0', scale = 1) {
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
    const body = new THREE.Mesh(new THREE.LatheGeometry(pts, 20), mat(color, 0.22, 0.08));
    body.castShadow = true;
    body.receiveShadow = true;
    this.bodyGroup.add(body);

    const head = new THREE.Mesh(new THREE.SphereGeometry(0.28, 18, 18), mat(headColor, 0.28, 0.02));
    head.position.set(0, 1.28, 0);
    head.castShadow = true;
    this.bodyGroup.add(head);

    const eyeM = mat('#14161f', 0.15, 0.1);
    const lEye = new THREE.Mesh(new THREE.SphereGeometry(0.046, 10, 10), eyeM);
    lEye.position.set(-0.09, 1.31, 0.245);
    const rEye = new THREE.Mesh(new THREE.SphereGeometry(0.046, 10, 10), eyeM);
    rEye.position.set(0.09, 1.31, 0.245);
    this.bodyGroup.add(lEye, rEye);
  }

  place(x: number, z: number, rotY: number, t: number, opts?: { tremble?: number; hop?: number; leanX?: number }) {
    this.group.visible = true;
    const tr = opts?.tremble ?? 0;
    const jitterX = tr ? Math.sin(t * 42) * 0.03 * tr : 0;
    const jitterZ = tr ? Math.cos(t * 37) * 0.02 * tr : 0;
    const hopY = opts?.hop ? Math.abs(Math.sin(t * 6)) * 0.18 * opts.hop : 0;
    const breath = 1 + Math.sin(t * 2.4) * 0.02;

    this.group.position.set(x + jitterX, 0.28 + hopY, z + jitterZ);
    this.group.rotation.set(0, rotY, 0);
    this.bodyGroup.scale.set(1 / Math.sqrt(breath), breath, 1 / Math.sqrt(breath));
    this.bodyGroup.rotation.set(opts?.leanX ?? 0, 0, tr ? Math.sin(t * 35) * 0.04 * tr : 0);
  }
}

export interface World {
  lampLight: THREE.PointLight;
  lampGlass: THREE.MeshStandardMaterial;
  windowGlass: THREE.MeshStandardMaterial;
  daniel: PawnActor;
  phoneGroup: THREE.Group;
  phoneScreenMat: THREE.MeshBasicMaterial;
  setPhoneState: (state: 'ringing' | 'ended') => void;
  frontDoor: THREE.Group;
  bedroomDoorPivot: THREE.Group;
  bedroomGlow: THREE.PointLight;
}

export function buildWorld(scene: THREE.Scene): World {
  const root = new THREE.Group();
  scene.add(root);

  // Dark moody studio floor
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(200, 200), mat('#12151f', 0.9));
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  root.add(floor);

  const woodBase = mat('#2a221d', 0.65);
  const aptFloor = mat('#4b3d33', 0.65);
  const wallM = mat('#2e3446', 0.75);
  const rugM = mat('#3a4866', 0.85);
  const sofaM = mat('#242a38', 0.8);
  const doorM = mat('#5c3d28', 0.55);
  const brassM = mat('#d4a338', 0.25, 0.75);

  // =========================================================================
  // 2:13 AM APARTMENT TABLETOP DIORAMA (x = 0, z = 0)
  // =========================================================================
  box(10.4, 0.5, 9.6, woodBase, root, 0, 0, 0);
  box(9.6, 0.06, 8.8, aptFloor, root, 0, 0.26, 0, false);
  box(4.8, 0.04, 3.6, rugM, root, 0, 0.30, 0.4, false); // living room rug

  // Back wall (z = -4.2) with FRONT DOOR opening at x = 0
  box(3.5, 3.6, 0.3, wallM, root, -3.05, 2.08, -4.2);
  box(3.5, 3.6, 0.3, wallM, root, 3.05, 2.08, -4.2);
  box(2.6, 0.9, 0.3, wallM, root, 0, 3.43, -4.2); // header above front door

  // Left wall (x = -4.65) with BEDROOM DOOR opening at z = 0.6
  box(0.3, 3.6, 3.8, wallM, root, -4.65, 2.08, -2.3);
  box(0.3, 3.6, 2.6, wallM, root, -4.65, 2.08, 3.1);
  box(0.3, 0.9, 2.4, wallM, root, -4.65, 3.43, 0.6); // header above bedroom door

  // Dark empty hallway floor outside the front door (for Scene 7 peephole reveal!)
  box(4.5, 0.06, 3.5, mat('#1c1f28', 0.8), root, 0, 0.25, -6.2, false);

  // FRONT DOOR (at x = 0, z = -4.15) with brass peephole & knob
  const frontDoor = new THREE.Group();
  frontDoor.position.set(0, 0.28, -4.15);
  root.add(frontDoor);
  box(2.1, 2.7, 0.16, doorM, frontDoor, 0, 1.35, 0);
  // Brass peephole & handle
  const peep = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.2, 12), brassM);
  peep.rotation.x = Math.PI / 2;
  peep.position.set(0, 1.65, 0);
  frontDoor.add(peep);
  const knob = new THREE.Mesh(new THREE.SphereGeometry(0.09, 10, 10), brassM);
  knob.position.set(0.75, 1.15, 0.14);
  frontDoor.add(knob);

  // BEDROOM DOOR ON HINGE PIVOT (at x = -4.55, z = -0.45, opens inward into the room!)
  const bedroomDoorPivot = new THREE.Group();
  bedroomDoorPivot.position.set(-4.55, 0.28, -0.45);
  root.add(bedroomDoorPivot);
  box(0.14, 2.7, 2.0, mat('#462e20', 0.55), bedroomDoorPivot, 0, 1.35, 1.0);
  const bKnob = new THREE.Mesh(new THREE.SphereGeometry(0.08, 10, 10), brassM);
  bKnob.position.set(0.12, 1.15, 1.75);
  bedroomDoorPivot.add(bKnob);

  // Eerie crimson light inside the bedroom behind the door (ramps up in Scene 10!)
  const bedroomGlow = new THREE.PointLight('#ff2233', 0, 10, 1.5);
  bedroomGlow.position.set(-6.0, 2.0, 0.6);
  root.add(bedroomGlow);

  // Sofa & Side Table on the right side (x = 2.6, z = 0.8)
  box(1.5, 0.75, 3.2, sofaM, root, 3.4, 0.66, 0.6);
  box(0.4, 1.25, 3.2, sofaM, root, 4.0, 0.91, 0.6);
  box(1.1, 0.75, 1.1, mat('#3d2c22', 0.6), root, 2.6, 0.66, -1.8); // side table

  // Glowing 2:13 AM Digital Alarm Clock on the side table
  const clockTex = canvasTexture(256, 128, (c) => {
    c.fillStyle = '#0a0b10'; c.fillRect(0, 0, 256, 128);
    c.fillStyle = '#ff2a3c'; c.font = '900 84px monospace';
    c.textAlign = 'center'; c.textBaseline = 'middle';
    c.fillText('2:13', 128, 66);
  });
  box(0.7, 0.36, 0.3, mat('#151720', 0.4), root, 2.6, 1.22, -2.0);
  const clockFace = new THREE.Mesh(new THREE.PlaneGeometry(0.64, 0.30), new THREE.MeshBasicMaterial({ map: clockTex }));
  clockFace.position.set(2.6, 1.22, -1.84);
  root.add(clockFace);

  // Glowing Smartphone (vibrates & switches between "MY NUMBER" and "CALL ENDED")
  const ringTex = canvasTexture(128, 256, (c) => {
    c.fillStyle = '#0d1b2a'; c.fillRect(0, 0, 128, 256);
    c.fillStyle = '#38bdf8'; c.font = 'bold 20px sans-serif';
    c.textAlign = 'center';
    c.fillText('INCOMING', 64, 60);
    c.fillStyle = '#ffffff'; c.font = '900 22px sans-serif';
    c.fillText('MY NUMBER', 64, 105);
    c.fillStyle = '#22c55e';
    c.beginPath(); c.arc(64, 185, 26, 0, Math.PI * 2); c.fill();
  });
  const endTex = canvasTexture(128, 256, (c) => {
    c.fillStyle = '#090a0f'; c.fillRect(0, 0, 128, 256);
    c.fillStyle = '#ef4444'; c.font = 'bold 20px sans-serif';
    c.textAlign = 'center';
    c.fillText('CALL ENDED', 64, 128);
  });

  const phoneGroup = new THREE.Group();
  phoneGroup.position.set(2.35, 1.08, -1.45);
  root.add(phoneGroup);
  box(0.32, 0.05, 0.58, mat('#181a24', 0.3, 0.4), phoneGroup, 0, 0, 0);
  const phoneScreenMat = new THREE.MeshBasicMaterial({ map: ringTex });
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(0.28, 0.52), phoneScreenMat);
  screen.rotation.x = -Math.PI / 2;
  screen.position.y = 0.028;
  phoneGroup.add(screen);

  const setPhoneState = (state: 'ringing' | 'ended') => {
    phoneScreenMat.map = state === 'ringing' ? ringTex : endTex;
    phoneScreenMat.needsUpdate = true;
  };

  // Daniel (Glossy Navy-Blue 3D Pawn)
  const daniel = new PawnActor('#2b4c7e', '#f5ebe0', 1.05);
  root.add(daniel.group);

  const lampGlass = mat('#a8d8ff', 0.2, 0, '#60a5fa', 1.5);
  const windowGlass = lampGlass;
  const lampLight = new THREE.PointLight('#60a5fa', 10, 14, 1.5);
  lampLight.position.set(2.4, 2.8, -1.4);
  root.add(lampLight);

  return { lampLight, lampGlass, windowGlass, daniel, phoneGroup, phoneScreenMat, setPhoneState, frontDoor, bedroomDoorPivot, bedroomGlow };
}
