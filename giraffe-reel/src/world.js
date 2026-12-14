// The savanna set: a banded dusk sky with a low sun and stars, a flat dry plain, acacia trees,
// rocks, grass tufts, a herd of antelope and a jeep. Every shot gets its own copy, so a camera can
// be placed anywhere without another shot's props getting in the way.
import * as THREE from 'three';

export const FOG = 0x8c5a3c;

function hash(n) { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }

export function makeStage(T, M, { sun = [10, 3.2, -18], sunSize = 6.5 } = {}) {
  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(FOG, 26, 70);
  const sky = new THREE.Group();
  scene.add(sky);

  // sky dome with a banded dusk gradient
  const dome = new THREE.Mesh(
    new THREE.SphereGeometry(140, 20, 12),
    M.basic({ map: T.sky, side: THREE.BackSide, fog: false, depthWrite: false }),
  );
  dome.renderOrder = -20;
  sky.add(dome);

  // low sun: a glowing quad with a few halo bands
  const sunDir = new THREE.Vector3(...sun).normalize();
  const sunG = new THREE.Group();
  sunG.position.copy(sunDir).multiplyScalar(120);
  sky.add(sunG);
  const disc = new THREE.Mesh(new THREE.PlaneGeometry(sunSize, sunSize), M.basic({ map: T.sun, transparent: true, fog: false, depthWrite: false }));
  disc.renderOrder = -19;
  sunG.add(disc);
  for (let i = 0; i < 3; i++) {
    const halo = new THREE.Mesh(
      new THREE.CircleGeometry(sunSize * (0.75 + i * 0.35), 16),
      M.basic({ color: [0xffcf8a, 0xf2ad72, 0xd98a66][i], transparent: true, opacity: 0.22 - i * 0.06, fog: false, depthWrite: false }),
    );
    halo.renderOrder = -19.5;
    sunG.add(halo);
  }

  // stars in the top half of the sky
  const starGeo = [];
  for (let i = 0; i < 90; i++) {
    const az = hash(i * 3.1) * Math.PI * 2;
    const el = 0.35 + hash(i * 7.7) * 1.0;
    const v = new THREE.Vector3(Math.cos(az) * Math.cos(el), Math.sin(el), Math.sin(az) * Math.cos(el)).multiplyScalar(130);
    starGeo.push(v);
  }
  const starMat = M.basic({ map: T.star, transparent: true, fog: false, depthWrite: false });
  for (const v of starGeo) {
    const s = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 1.4), starMat);
    s.position.copy(v); s.lookAt(0, 0, 0); s.renderOrder = -18;
    sky.add(s);
  }

  // a couple of long dusk clouds
  for (let i = 0; i < 5; i++) {
    const c = new THREE.Mesh(new THREE.PlaneGeometry(24, 6), M.basic({ map: T.cloud, transparent: true, opacity: 0.7, fog: false, depthWrite: false }));
    const a = -0.5 + i * 0.32;
    c.position.set(Math.cos(a) * 100, 34 + hash(i) * 14, Math.sin(a) * 100);
    c.lookAt(0, c.position.y, 0); c.renderOrder = -19;
    sky.add(c);
  }

  // the plain: a 500 m disc of dry grass. Rings keep its rings from being a checkerboard.
  const ground = new THREE.Mesh(new THREE.CircleGeometry(260, 40, 0, Math.PI * 2), M.lam({ map: T.grass }));
  ground.rotation.x = -Math.PI / 2;
  ground.material.map.repeat.set(90, 90);
  ground.receiveShadow = true;
  ground.userData.ground = true;          // the shadow pass skips it as a caster
  scene.add(ground);

  const light = {
    hemi: new THREE.HemisphereLight(0xffd2a0, 0x4a3320, 1.15),
    key: new THREE.DirectionalLight(0xffb877, 0.85),
    fill: new THREE.DirectionalLight(0x7a90c0, 0.5),
  };
  light.key.position.set(...sun).multiplyScalar(0.6);
  light.fill.position.set(-8, 12, 10);

  // The dusk sun sits so low that a shadow map from its own direction would throw 30 m shadows and
  // run off the edge of the frame. So the shadows come from a second, steeper sun of the same
  // warmth: it only carries the shadow pass, and because it is one light among three the shadows
  // read as soft contact darkening rather than black cut-outs.
  const lowDir = new THREE.Vector3(...sun).normalize();
  const sunLight = new THREE.DirectionalLight(0xffc187, 2.25);
  sunLight.position.set(lowDir.x * 9, 16, lowDir.z * 9);
  sunLight.target.position.set(0, 0, 0);
  sunLight.castShadow = true;
  const sc = sunLight.shadow.camera;
  sc.left = sc.bottom = -10; sc.right = sc.top = 10; sc.near = 0.5; sc.far = 60;
  sc.updateProjectionMatrix();                 // an ortho frustum is only read when it is rebuilt
  sunLight.shadow.mapSize.set(1024, 1024);
  sunLight.shadow.bias = -0.0009; sunLight.shadow.normalBias = 0.06;
  scene.add(light.hemi, light.key, light.key.target, light.fill, sunLight, sunLight.target);
  light.sun = sunLight;

  // keep the sky centred on the camera
  const skyFollow = (cam) => { sky.position.copy(cam.position); };
  scene.userData.sky = sky;                    // main.js keeps the dome centred on the camera
  return { scene, sky, light, dome, sun, sunDir, skyFollow, ground };
}

// scatter helpers, all deterministic
export function scatter(seed) {
  const r = (() => { let s = seed; return () => ((s = (s * 16807) % 2147483647) / 2147483647); })();
  return r;
}

// A distant treeline: flat low-poly acacia silhouettes on the horizon, cheap and far away.
export function makeTreeline(T, M, { count = 26, radius = [80, 150], seed = 5 } = {}) {
  const g = new THREE.Group();
  const r = scatter(seed);
  const trunkMat = M.lam({ color: 0x4a3524, fog: true });
  const leafMat = M.lam({ color: 0x4c4a28, fog: true });
  for (let i = 0; i < count; i++) {
    const a = r() * Math.PI * 2;
    const d = radius[0] + r() * (radius[1] - radius[0]);
    const h = 3.4 + r() * 3.6;
    const x = Math.cos(a) * d, z = Math.sin(a) * d;
    const tr = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.26, h * 0.6, 4), trunkMat);
    tr.position.set(x, h * 0.3, z); g.add(tr);
    const cd = new THREE.Mesh(new THREE.CylinderGeometry(h * (0.5 + r() * 0.2), h * (0.32 + r() * 0.12), 0.5, 6), leafMat);
    cd.position.set(x, h * 0.68, z); g.add(cd);
  }
  return g;
}

// ground clutter around a subject: rocks and dry tufts
export function makeClutter(T, M, { rocks = 0, tufts = 0, cx = 0, cz = 0, spread = 4, seed = 9, dark = 0 } = {}) {
  const g = new THREE.Group();
  const r = scatter(seed);
  return { g, add(rockFn, tuftFn) {
    for (let i = 0; i < rocks; i++) {
      const m = rockFn({ s: 0.25 + r() * 0.6, seed: 100 + i * 7 });
      m.position.set(cx + (r() - 0.5) * spread * 2, 0.02, cz + (r() - 0.5) * spread * 2);
      m.rotation.y = r() * 6.28;
      if (dark) m.material = M.lam({ color: dark });
      g.add(m);
    }
    for (let i = 0; i < tufts; i++) {
      const m = tuftFn({ s: 0.5 + r() * 0.9, seed: 200 + i * 13 });
      m.position.set(cx + (r() - 0.5) * spread * 2.4, 0, cz + (r() - 0.5) * spread * 2.4);
      g.add(m);
    }
    return g;
  } };
}
