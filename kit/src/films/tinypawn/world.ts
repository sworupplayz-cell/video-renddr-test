// 3D Chess-Piece Storytelling World: "THE PAWN NOBODY WANTED"
// Pure Three.js — Tiny Pawn vs Giant King/Queen/Rook, Collapsing Bridge Canyon, Glowing Golden Lever!
import * as THREE from 'three';

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

export const MARK = V(0, 0, 0);
export const LAMP = V(4.0, 0, 3.0);
export const CANYON_CENTER = V(24, 0, 0);
export const SUN_DIR = V(0.55, 0.85, 0.45).normalize();
export const MOON_DIR = V(0.35, 0.55, -0.76).normalize();
export const MOON_SKY = V(-0.285, 0.31, -0.905).normalize();

function mat(color: string, roughness = 0.25, metalness = 0.08, emissive?: string, emissiveIntensity = 0) {
  return new THREE.MeshStandardMaterial({
    color,
    roughness,
    metalness,
    ...(emissive ? { emissive, emissiveIntensity } : {}),
  });
}

/** Handcrafted glossy 3D Chess Piece (tiny pawn, king, queen, or rook) */
export class ChessPiece {
  group = new THREE.Group();
  bodyGroup = new THREE.Group();

  constructor(kind: 'pawn' | 'king' | 'queen' | 'rook', color: string, scale = 1) {
    this.group.add(this.bodyGroup);
    this.group.scale.setScalar(scale);

    const m = mat(color, 0.22, 0.12);
    const accent = mat('#facc15', 0.2, 0.75);
    const eyeM = mat('#181920', 0.15, 0.1);

    const pts = [
      new THREE.Vector2(0.0, 0.0),
      new THREE.Vector2(0.45, 0.0),
      new THREE.Vector2(0.45, 0.14),
      new THREE.Vector2(0.35, 0.24),
      new THREE.Vector2(0.26, 0.65),
      new THREE.Vector2(0.18, 1.05),
      new THREE.Vector2(0.28, 1.12),
      new THREE.Vector2(0.18, 1.20),
      new THREE.Vector2(0.0, 1.20),
    ];
    const body = new THREE.Mesh(new THREE.LatheGeometry(pts, 20), m);
    body.castShadow = true;
    body.receiveShadow = true;
    this.bodyGroup.add(body);

    const headY = kind === 'rook' ? 1.42 : 1.48;
    if (kind === 'rook') {
      const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.28, 0.45, 16), m);
      cap.position.y = headY;
      cap.castShadow = true;
      this.bodyGroup.add(cap);
    } else {
      const head = new THREE.Mesh(new THREE.SphereGeometry(0.30, 18, 18), mat('#fff6eb', 0.25, 0.02));
      head.position.y = headY;
      head.castShadow = true;
      this.bodyGroup.add(head);
    }

    // Crown / Tiara for King & Queen
    if (kind === 'king') {
      const crossV = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.38, 0.1), accent);
      crossV.position.y = 1.94;
      const crossH = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.1, 0.1), accent);
      crossH.position.y = 1.98;
      this.bodyGroup.add(crossV, crossH);
    } else if (kind === 'queen') {
      const crown = new THREE.Mesh(new THREE.TorusGeometry(0.22, 0.06, 10, 18), accent);
      crown.rotation.x = Math.PI / 2;
      crown.position.y = 1.78;
      this.bodyGroup.add(crown);
    }

    // Expressive eyes (+z front)
    const lEye = new THREE.Mesh(new THREE.SphereGeometry(0.048, 10, 10), eyeM);
    lEye.position.set(-0.095, headY + 0.02, 0.27);
    const rEye = new THREE.Mesh(new THREE.SphereGeometry(0.048, 10, 10), eyeM);
    rEye.position.set(0.095, headY + 0.02, 0.27);
    this.bodyGroup.add(lEye, rEye);
  }

  place(x: number, y: number, z: number, rotY: number, t: number, opts?: { hop?: number; phase?: number; fallRot?: number }) {
    this.group.visible = true;
    const hop = opts?.hop ?? 0;
    const ph = opts?.phase ?? 0;
    const cycle = (t * 4.2 + ph) % 1;
    const hopY = hop ? Math.sin(cycle * Math.PI) * 0.45 * hop : 0;
    const stretch = hop ? 1 + (Math.sin(cycle * Math.PI) - 0.35) * 0.22 * hop : 1 + Math.sin(t * 2.4 + ph) * 0.025;
    const squash = 1 / Math.sqrt(stretch);

    this.group.position.set(x, y + hopY, z);
    this.group.rotation.set(opts?.fallRot ?? 0, rotY, (opts?.fallRot ?? 0) * 0.7);
    this.bodyGroup.scale.set(squash, stretch, squash);
    this.bodyGroup.rotation.z = hop ? Math.sin(t * 8.4 + ph) * 0.14 * hop : 0;
  }

  hide() {
    this.group.visible = false;
  }
}

export interface World {
  lampLight: THREE.PointLight;
  lampGlass: THREE.MeshStandardMaterial;
  windowGlass: THREE.MeshStandardMaterial;
  tiny: ChessPiece;
  king: ChessPiece;
  queen: ChessPiece;
  rook: ChessPiece;
  planks: THREE.Mesh[];
  leverPivot: THREE.Group;
  leverGlow: THREE.PointLight;
  spotlightDisc: THREE.Mesh;
}

export function buildWorld(scene: THREE.Scene): World {
  const root = new THREE.Group();
  scene.add(root);

  // Clean sunlit studio floor
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(260, 260), mat('#dbe7e4', 0.85));
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = -4.5; // deep below so the canyon drops visibly!
  floor.receiveShadow = true;
  root.add(floor);

  const woodFrame = mat('#5c3d28', 0.55);
  const lightSq = mat('#f4ead5', 0.5);
  const darkSq = mat('#8c6239', 0.55);
  const goldM = mat('#facc15', 0.2, 0.75, '#f59e0b', 0.6);

  // =========================================================================
  // SET 1: GIANT CHECKERBOARD TABLETOP (x = 0, z = 0)
  // =========================================================================
  const board = new THREE.Group();
  root.add(board);
  const frame = new THREE.Mesh(new THREE.BoxGeometry(10.8, 0.6, 10.8), woodFrame);
  frame.position.y = -0.3;
  frame.receiveShadow = true;
  frame.castShadow = true;
  board.add(frame);

  // 6x6 crisp checkerboard tiles
  for (let ix = 0; ix < 6; ix++) {
    for (let iz = 0; iz < 6; iz++) {
      const sq = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.08, 1.6), (ix + iz) % 2 === 0 ? lightSq : darkSq);
      sq.position.set(-4.0 + ix * 1.6, 0.04, -4.0 + iz * 1.6);
      sq.receiveShadow = true;
      board.add(sq);
    }
  }

  // Golden spotlight disc for the finale
  const spotlightDisc = new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.3, 0.06, 24), goldM);
  spotlightDisc.position.set(0, 0.09, 0);
  spotlightDisc.visible = false;
  board.add(spotlightDisc);

  // =========================================================================
  // SET 2: COMPETITION CANYON & COLLAPSING BRIDGE (x = 24, z = 0)
  // =========================================================================
  const canyon = new THREE.Group();
  canyon.position.copy(CANYON_CENTER);
  root.add(canyon);

  // Start cliff chessboard (z = +5.8) & Far finish cliff chessboard (z = -5.8)
  const startCliff = new THREE.Mesh(new THREE.BoxGeometry(8.5, 4.5, 4.4), woodFrame);
  startCliff.position.set(0, -2.25, 5.8);
  startCliff.receiveShadow = true;
  canyon.add(startCliff);
  const startTop = new THREE.Mesh(new THREE.BoxGeometry(8.0, 0.12, 4.0), lightSq);
  startTop.position.set(0, 0.06, 5.8);
  startTop.receiveShadow = true;
  canyon.add(startTop);

  const farCliff = new THREE.Mesh(new THREE.BoxGeometry(8.5, 4.5, 4.8), woodFrame);
  farCliff.position.set(0, -2.25, -6.0);
  farCliff.receiveShadow = true;
  canyon.add(farCliff);
  const farTop = new THREE.Mesh(new THREE.BoxGeometry(8.0, 0.12, 4.4), lightSq);
  farTop.position.set(0, 0.06, -6.0);
  farTop.receiveShadow = true;
  canyon.add(farTop);

  // 5 Animated Bridge Planks spanning z = +2.8 down to z = -2.8
  const plankM = mat('#b07d4f', 0.6);
  const planks: THREE.Mesh[] = [];
  for (let i = 0; i < 5; i++) {
    const p = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.22, 1.15), plankM);
    p.position.set(0, 0.0, 2.8 - i * 1.4);
    p.castShadow = true;
    p.receiveShadow = true;
    canyon.add(p);
    planks.push(p);
  }

  // Glowing Golden Lever on Stone Pedestal at the far side (z = -6.6)
  const ped = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.9, 1.1), mat('#7f8c8d', 0.6));
  ped.position.set(0, 0.5, -6.6);
  ped.castShadow = true;
  canyon.add(ped);

  const leverPivot = new THREE.Group();
  leverPivot.position.set(0, 0.95, -6.6);
  canyon.add(leverPivot);
  const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.9, 10), mat('#334155', 0.4, 0.6));
  rod.position.y = 0.45;
  leverPivot.add(rod);
  const handle = new THREE.Mesh(new THREE.SphereGeometry(0.18, 14, 14), goldM);
  handle.position.y = 0.92;
  leverPivot.add(handle);

  const leverGlow = new THREE.PointLight('#fbbf24', 12, 10, 1.5);
  leverGlow.position.set(24, 2.2, -6.6);
  root.add(leverGlow);

  // =========================================================================
  // CHESS PIECE CAST: Tiny Crimson Pawn vs Giant King, Queen, Rook
  // =========================================================================
  const tiny = new ChessPiece('pawn', '#e63946', 0.56);
  const king = new ChessPiece('king', '#1d3557', 1.38);
  const queen = new ChessPiece('queen', '#6d28d9', 1.28);
  const rook = new ChessPiece('rook', '#2a9d8f', 1.22);
  for (const p of [tiny, king, queen, rook]) {
    root.add(p.group);
    p.hide();
  }

  const lampGlass = goldM;
  const windowGlass = goldM;
  const lampLight = new THREE.PointLight('#fff4d6', 0, 14, 1.5);
  lampLight.position.set(0, 5, 0);
  root.add(lampLight);

  return { lampLight, lampGlass, windowGlass, tiny, king, queen, rook, planks, leverPivot, leverGlow, spotlightDisc };
}
