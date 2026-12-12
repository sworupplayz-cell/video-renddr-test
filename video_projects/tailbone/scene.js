import * as THREE from 'three';

const WIDTH = 1080;
const HEIGHT = 1920;
const TAU = Math.PI * 2;
const UP = new THREE.Vector3(0, 1, 0);
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const smooth = (a, b, x) => { const q = clamp((x-a)/(b-a)); return q*q*(3-2*q); };
const mix = (a, b, q) => a + (b-a)*q;
const vec = (x,y,z) => new THREE.Vector3(x,y,z);

function standard(color, roughness=.72, extra={}) {
  return new THREE.MeshStandardMaterial({color, roughness, metalness:.02, ...extra});
}
function capsule(radius, length, material, radial=14) {
  return new THREE.Mesh(new THREE.CapsuleGeometry(radius, length, 5, radial), material);
}
function setBetween(mesh, a, b) {
  const delta = new THREE.Vector3().subVectors(b,a);
  mesh.position.copy(a).add(b).multiplyScalar(.5);
  mesh.quaternion.setFromUnitVectors(UP, delta.clone().normalize());
  mesh.scale.set(1, Math.max(.05,delta.length()), 1);
}
function taperedTube(curve, tubular=52, radial=12, radius=.07) {
  const frames=curve.computeFrenetFrames(tubular,false), positions=[], indices=[];
  for(let i=0;i<=tubular;i++) {
    const u=i/tubular, center=curve.getPointAt(u), r=radius*(1-.72*u);
    for(let j=0;j<=radial;j++) {
      const v=j/radial*TAU;
      const normal=frames.normals[i].clone().multiplyScalar(Math.cos(v));
      const binormal=frames.binormals[i].clone().multiplyScalar(Math.sin(v));
      const p=center.clone().add(normal.multiplyScalar(r)).add(binormal.multiplyScalar(r));
      positions.push(p.x,p.y,p.z);
    }
  }
  for(let i=0;i<tubular;i++) for(let j=0;j<radial;j++) {
    const a=i*(radial+1)+j, b=(i+1)*(radial+1)+j;
    indices.push(a,b,a+1,b,b+1,a+1);
  }
  const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
  g.setIndex(indices); g.computeVertexNormals(); return g;
}
function sphere(parent, position, scale, material, detail=22) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(1, detail, Math.max(12,Math.round(detail*.7))), material);
  m.position.set(...position); m.scale.set(...scale); parent.add(m); return m;
}
function tube(parent, points, radius, material, segments=48, radial=10) {
  const curve = new THREE.CatmullRomCurve3(points.map(p=>vec(...p)));
  const m = new THREE.Mesh(new THREE.TubeGeometry(curve,segments,radius,radial,false),material);
  parent.add(m); return m;
}
function opacityOf(root, value) {
  root.traverse(o=>{
    if (!o.isMesh) return;
    const mats=Array.isArray(o.material)?o.material:[o.material];
    for (const m of mats) { m.transparent=true; m.opacity=value; m.depthWrite=value>.45; }
  });
}

function makeHero() {
  const root=new THREE.Group();
  const fur=standard(0x69442e,.91), furHi=standard(0x8d6244,.9), skin=standard(0xb98562,.83);
  const dark=standard(0x191817,.32), eye=standard(0xf5dfb4,.32);
  const torso=sphere(root,[0,.48,0],[.47,.70,.32],fur,30);
  sphere(root,[0,1.42,.015],[.32,.36,.30],furHi,28);
  sphere(root,[0,1.22,.25],[.19,.12,.12],skin,24);
  sphere(root,[0,1.15,.31],[.12,.065,.075],furHi,20);
  for (const side of [-1,1]) {
    sphere(root,[side*.285,1.44,.09],[.085,.12,.075],skin,18);
    sphere(root,[side*.12,1.48,.275],[.038,.042,.028],eye,18);
    sphere(root,[side*.12,1.48,.302],[.020,.029,.016],dark,14);
    sphere(root,[side*.13,1.50,.317],[.007,.009,.005],standard(0xffffff,.18),10);
  }
  const pelvis=sphere(root,[0,-.08,0],[.39,.25,.28],fur,24);
  const shoulderPads=[]; const elbows=[]; const wrists=[]; const hands=[];
  const hipPads=[]; const knees=[]; const ankles=[]; const feet=[];
  for (const side of [-1,1]) {
    shoulderPads.push(sphere(root,[side*.40,1.02,0],[.18,.19,.19],fur,18));
    elbows.push(sphere(root,[side*.53,.54,.04],[.12,.12,.12],furHi,16));
    wrists.push(sphere(root,[side*.64,.13,.12],[.10,.10,.10],skin,16));
    hands.push(sphere(root,[side*.66,.04,.17],[.15,.09,.12],skin,16));
    hipPads.push(sphere(root,[side*.22,-.20,0],[.15,.19,.17],fur,18));
    knees.push(sphere(root,[side*.28,-.75,.03],[.12,.13,.13],furHi,16));
    ankles.push(sphere(root,[side*.30,-1.22,.05],[.09,.11,.10],skin,16));
    feet.push(sphere(root,[side*.33,-1.32,.15],[.21,.09,.15],skin,16));
  }
  const bones=[];
  for(let i=0;i<8;i++) bones.push(capsule(.105,.72,furHi,12));
  for(const b of bones) root.add(b);
  const tail=new THREE.Mesh(new THREE.BufferGeometry(),fur); root.add(tail);
  return {root,torso,pelvis,shoulderPads,elbows,wrists,hands,hipPads,knees,ankles,feet,bones,tail};
}

function makeSkeleton() {
  const root=new THREE.Group();
  const boneMat=standard(0xe4d8bc,.55,{emissive:0x161107,emissiveIntensity:.12});
  const brightMat=standard(0xffc66e,.36,{emissive:0xff8a21,emissiveIntensity:.72});
  const jointMat=standard(0xf4e6c7,.46);
  const skull=sphere(root,[0,1.48,.015],[.29,.34,.27],boneMat,28);
  sphere(root,[0,1.28,.21],[.18,.10,.12],jointMat,20);
  const spine=[];
  for(let i=0;i<12;i++) spine.push(sphere(root,[0,.97-i*.115,-.005],[.12-i*.002,.082,.105],jointMat,18));
  // Five paired ribs curve around the chest in true 3D, with a slim sternum.
  const ribMats=[];
  for(let i=0;i<6;i++) {
    const y=.83-i*.15, rx=.30+Math.sin(i/6*Math.PI)*.16, rz=.17;
    for(const side of [-1,1]) {
      const pts=[[0,y,.11],[side*rx*.45,y+.06,.15],[side*rx*.88,y-.02,.075],[side*rx,y-.17,-.015]];
      tube(root,pts,.034,boneMat,30,8);
    }
  }
  tube(root,[[0,.91,.18],[0,.64,.21],[0,.36,.20],[0,.08,.14]],.052,jointMat,36,10);
  tube(root,[[-.38,.96,0],[-.23,1.04,.04],[0,1.04,.05],[.23,1.04,.04],[.38,.96,0]],.045,boneMat,36,8);
  // Iliac wings and sacrum form an open pelvic ring around the coccyx.
  tube(root,[[-.39,-.36,0],[-.36,-.15,.06],[-.23,-.12,.11],[0,-.31,.14],[.23,-.12,.11],[.36,-.15,.06],[.39,-.36,0]],.072,jointMat,44,10);
  sphere(root,[0,-.20,.09],[.20,.22,.12],boneMat,22);
  const limbSegments=[];
  const joints=[]; const hands=[]; const feet=[];
  for(const side of [-1,1]) {
    for(let j=0;j<4;j++) { const m=capsule(j%2?.055:.075,.72,boneMat,12); root.add(m); limbSegments.push(m); }
    joints.push(sphere(root,[side*.28,.2,0],[.10,.11,.10],jointMat,16));
    joints.push(sphere(root,[side*.3,-.75,.02],[.085,.09,.08],jointMat,16));
    const hand=sphere(root,[side*.62,.09,.10],[.10,.15,.07],boneMat,18); hands.push(hand);
    const foot=sphere(root,[side*.31,-1.34,.11],[.16,.075,.11],boneMat,18); feet.push(foot);
  }
  const tailbone=[];
  for(let i=0;i<5;i++) {
    const m=capsule(.064-i*.008,.46,brightMat,12); root.add(m); tailbone.push(m);
  }
  const glow=new THREE.PointLight(0xffa92e,2.4,2.4,1.7); glow.position.set(0,-.55,.38); root.add(glow);
  const halo=new THREE.Mesh(new THREE.TorusGeometry(.22,.018,8,48),new THREE.MeshBasicMaterial({color:0xffc66e,transparent:true,opacity:.9}));
  halo.position.set(0,-.50,.28); root.add(halo);
  return {root,spine,limbSegments,joints,hands,feet,tailbone,glow,halo};
}

function makeTree() {
  const root=new THREE.Group();
  const bark=standard(0x493426,.98), branchMat=standard(0x654631,.95);
  const leafMats=[standard(0x296c4e,.9),standard(0x3b9163,.9),standard(0x71a66b,.92)];
  const trunk=new THREE.Mesh(new THREE.CylinderGeometry(.34,.48,5.2,18,2),bark); trunk.position.set(-1.75,.45,-.9); root.add(trunk);
  function branch(a,b,r) {
    const m=new THREE.Mesh(new THREE.CylinderGeometry(r*.72,r,b.distanceTo(a),12,1),branchMat);
    m.position.copy(a).add(b).multiplyScalar(.5); m.quaternion.setFromUnitVectors(UP,new THREE.Vector3().subVectors(b,a).normalize()); root.add(m); return m;
  }
  branch(vec(-1.65,1.15,-.9),vec(-.35,1.55,-.8),.16);
  branch(vec(-1.7,1.20,-.9),vec(-2.5,1.78,-.7),.19);
  branch(vec(-1.72,1.55,-.9),vec(-1.05,2.48,-.9),.13);
  branch(vec(-.35,1.55,-.8),vec(.42,1.95,-.85),.10);
  const rng=(()=>{let s=41;return()=>((s=(s*1664525+1013904223)>>>0)/4294967296)})();
  for(let i=0;i<54;i++) {
    const x=-2.65+rng()*3.25, y=1.55+rng()*1.30, z=-1.25+rng()*.8;
    const m=new THREE.Mesh(new THREE.SphereGeometry(.17+rng()*.13,18,13),leafMats[i%leafMats.length]);
    m.position.set(x,y,z); m.scale.set(1.25,.82,.95); root.add(m);
    m.userData.sway=(.7+rng()*1.1); m.userData.phase=rng()*TAU;
  }
  // A softly shaded distant trunk gives depth without hiding the character.
  return root;
}

function makeStage() {
  const scene=new THREE.Scene();
  scene.background=new THREE.Color(0x07121d);
  scene.fog=new THREE.FogExp2(0x07121d,.025);
  const hemi=new THREE.HemisphereLight(0x9dd8e3,0x2c1d17,2.25); scene.add(hemi);
  const key=new THREE.DirectionalLight(0xffd7a2,3.2); key.position.set(-3,5,6); scene.add(key);
  const rim=new THREE.DirectionalLight(0x2faeb8,2.4); rim.position.set(4,2,-5); scene.add(rim);
  const warm=new THREE.PointLight(0xff963c,1.25,10,1.7); warm.position.set(-2,1.5,2.8); scene.add(warm);
  const floor=new THREE.Mesh(new THREE.PlaneGeometry(30,30),new THREE.MeshStandardMaterial({color:0x0c1b23,roughness:1,metalness:0}));
  floor.rotation.x=-Math.PI/2; floor.position.y=-2.08; scene.add(floor);
  const ringMat=new THREE.MeshBasicMaterial({color:0x42ccd0,transparent:true,opacity:.12,side:THREE.DoubleSide});
  for(let i=0;i<4;i++) { const ring=new THREE.Mesh(new THREE.TorusGeometry(1.35+i*.56,.008,5,120),ringMat); ring.position.set(0,.30,-2.4); ring.scale.y=1.15; scene.add(ring); }
  const positions=[];
  let seed=29; const rand=()=>((seed=(seed*1103515245+12345)>>>0)/4294967296);
  for(let i=0;i<500;i++) positions.push((rand()-.5)*15,rand()*9-1.5,-3-rand()*10);
  const starGeo=new THREE.BufferGeometry(); starGeo.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
  const stars=new THREE.Points(starGeo,new THREE.PointsMaterial({color:0x9bd4d3,size:.022,transparent:true,opacity:.48,sizeAttenuation:true})); scene.add(stars);
  return {scene,hemi,key,rim,warm,stars};
}

function parseTime(s) { const [h,m,rest]=s.split(':');const [sec,ms]=rest.split(',');return +h*3600 + +m*60 + +sec + +ms/1000; }
async function loadCues() {
  const raw=await (await fetch('/subtitles.srt')).text();
  return raw.trim().split(/\n\s*\n/).map(block=>{
    const lines=block.trim().split(/\r?\n/); const [a,b]=lines[1].split(' --> ');
    return {start:parseTime(a),end:parseTime(b),text:lines.slice(2).join(' ')};
  });
}

export async function createScene() {
  const {scene,hemi,key,rim,warm,stars}=makeStage();
  const camera=new THREE.PerspectiveCamera(37,WIDTH/HEIGHT,.1,80);
  camera.position.set(2.8,1.3,8.4); camera.lookAt(0,.1,0);
  const renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,powerPreference:'high-performance'});
  renderer.setSize(WIDTH,HEIGHT,false); renderer.setPixelRatio(1);
  renderer.outputColorSpace=THREE.SRGBColorSpace;
  renderer.toneMapping=THREE.ACESFilmicToneMapping; renderer.toneMappingExposure=1.18;
  renderer.setClearColor(0x07121d,1);
  document.body.appendChild(renderer.domElement);

  const tree=makeTree(); scene.add(tree);
  const hero=makeHero(); scene.add(hero.root);
  const skeleton=makeSkeleton(); scene.add(skeleton.root);
  const subtitles=await loadCues();
  const subtitleEl=document.getElementById('subtitle');
  const kickerEl=document.getElementById('kicker');
  const titleEl=document.getElementById('title');
  const sceneEl=document.getElementById('scene-label');
  const calloutEl=document.getElementById('callout');
  const lineEl=document.querySelector('#callout-line line');
  const dotEl=document.querySelector('#callout-line circle');
  const coccyxWorld=vec(0,-.52,.27);
  const cameraKeys=[
    [0,[3.2,1.25,8.4],[.85,.12,0]],
    [7,[2.3,.8,7.5],[.85,.1,0]],
    [14,[-1.2,1.05,7.6],[.85,.08,0]],
    [21,[2.2,.5,7.3],[.85,.02,0]],
    [27,[2.3,.65,5.6],[.85,-.22,.05]],
    [33,[1.25,.15,4.25],[.85,-.42,.12]],
    [38.92,[.85,-.20,3.45],[.85,-.53,.20]],
  ];
  const cameraVec=(col,t)=>{
    let i=0;while(i<cameraKeys.length-2 && t>cameraKeys[i+1][0]) i++;
    const a=cameraKeys[i],b=cameraKeys[i+1],u=smooth(a[0],b[0],t);
    return vec(mix(a[col][0],b[col][0],u),mix(a[col][1],b[col][1],u),mix(a[col][2],b[col][2],u));
  };
  const header=document.getElementById('header');
  function frame(t) {
    const climb=smooth(0,9,t), upright=smooth(7,18,t);
    const transform=smooth(20,27,t), anatomy=smooth(23,28,t);
    hero.root.position.set(.85+.16*Math.sin(t*.43),-.05+.36*climb+.06*Math.sin(t*2.1),0);
    hero.root.scale.setScalar(1.12);
    hero.root.rotation.set(.015*Math.sin(t*.8),mix(.48,.06,upright)+.09*Math.sin(t*.34),mix(.55,0,upright));
    skeleton.root.position.copy(hero.root.position);
    skeleton.root.position.y+=.015*Math.sin(t*1.5);
    skeleton.root.scale.setScalar(1.12);
    skeleton.root.rotation.set(.01*Math.sin(t*.7),.06*Math.sin(t*.28),.015*Math.sin(t*.6));
    opacityOf(hero.root,Math.max(.001,1-transform));
    opacityOf(skeleton.root,Math.max(.001,anatomy));
    const treeFade=1-smooth(14,22,t); opacityOf(tree,Math.max(.001,treeFade));
    tree.children.forEach(o=>{if(o.userData.sway){o.rotation.z=.025*Math.sin(t*o.userData.sway+o.userData.phase);}});
    // Continuously articulated limbs: a climbing reach becomes a loose upright gait.
    const phase=t*2.9, reach=1-smooth(7,11,t);
    for(let i=0;i<2;i++) {
      const side=i===0?-1:1, armSwing=Math.sin(phase+i*Math.PI), legSwing=Math.sin(phase+i*Math.PI+Math.PI);
      const shoulder=vec(side*.40,1.02,0);
      const elbow=vec(side*(.52+.12*armSwing),.56+.14*Math.cos(phase+i*2),.04);
      const wrist=vec(side*(.58+.17*armSwing),.15+.16*Math.sin(phase+i*2.2),.16+.06*Math.cos(phase));
      const hand=vec(wrist.x+side*.09,wrist.y-.07,wrist.z+.04);
      hero.shoulderPads[i].position.copy(shoulder); hero.elbows[i].position.copy(elbow);
      hero.wrists[i].position.copy(wrist); hero.hands[i].position.copy(hand);
      setBetween(hero.bones[i*2],shoulder,elbow); setBetween(hero.bones[i*2+1],elbow,wrist);
      const hip=vec(side*.22,-.20,0);
      const knee=vec(side*(.27+.14*legSwing),-.72+.08*Math.cos(phase+i*2),.06);
      const ankle=vec(side*(.30+.22*legSwing),-1.18+.12*Math.max(0,legSwing),.12);
      hero.hipPads[i].position.copy(hip); hero.knees[i].position.copy(knee); hero.ankles[i].position.copy(ankle);
      hero.feet[i].position.set(ankle.x+side*.06,ankle.y-.09,ankle.z+.08);
      setBetween(hero.bones[4+i*2],hip,knee); setBetween(hero.bones[5+i*2],knee,ankle);
      // Skeleton limb lengths follow the very same motion beneath the dissolving fur.
      const s0=vec(side*.4,1.02,0), s1=vec(elbow.x,elbow.y,elbow.z), s2=vec(wrist.x,wrist.y,wrist.z);
      setBetween(skeleton.limbSegments[i*4],s0,s1); setBetween(skeleton.limbSegments[i*4+1],s1,s2);
      skeleton.hands[i].position.copy(s2);
      const h0=vec(side*.22,-.20,0), h1=vec(knee.x,knee.y,knee.z), h2=vec(ankle.x,ankle.y,ankle.z);
      setBetween(skeleton.limbSegments[i*4+2],h0,h1); setBetween(skeleton.limbSegments[i*4+3],h1,h2);
      skeleton.feet[i].position.set(h2.x+side*.06,h2.y-.09,h2.z+.08);
      skeleton.joints[i*2].position.copy(vec(side*.28,elbow.y,elbow.z));
      skeleton.joints[i*2+1].position.copy(knee);
    }
    // One unbroken, flexible tail: it sways during the climb and tapers away as the body stands upright.
    const tailLength=mix(1.25,.02,smooth(9,20,t));
    const tailPoints=[];
    for(let i=0;i<=14;i++) {
      const u=i/14, sway=Math.sin(t*3.1-u*3.6)*(.18+.10*Math.sin(t*.7));
      tailPoints.push(vec(u*tailLength,-.16-u*tailLength*.90+.30*Math.sin(u*Math.PI)+sway*u,.20+.18*Math.sin(u*Math.PI)+.10*Math.cos(t*2.2-u*2)*u));
    }
    const tailCurve=new THREE.CatmullRomCurve3(tailPoints);
    hero.tail.geometry.dispose();
    hero.tail.geometry=taperedTube(tailCurve,56,12,.075*Math.max(.01,tailLength/1.85));
    hero.tail.visible=tailLength>.04;
    // Vertebrae and coccyx stay in motion with a soft breathing rhythm.
    skeleton.spine.forEach((m,i)=>{m.position.x=.018*Math.sin(t*1.7+i*.42);});
    skeleton.tailbone.forEach((m,i)=>{
      const a=vec(.01*Math.sin(i*.3),-.40-i*.094,.15),b=vec(.012*Math.sin((i+1)*.3),-.49-(i+1)*.094,.20);
      setBetween(m,a,b);
    });
    const pulse=.65+.35*Math.sin(t*5.2);
    skeleton.glow.intensity=1.3+1.4*pulse; skeleton.halo.scale.setScalar(.72+.28*pulse);
    skeleton.halo.rotation.z=.14*Math.sin(t*1.4);
    tree.visible=true;

    // Continuous camera orbit/dolly; the closing move settles on the coccyx.
    const cam=cameraVec(1,t),look=cameraVec(2,t);
    cam.x+=.10*Math.sin(t*.38); cam.y+=.05*Math.sin(t*.53);
    camera.position.copy(cam); camera.lookAt(look);
    stars.rotation.y=.006*t; stars.position.x=.10*Math.sin(t*.15);
    key.intensity=2.8+.24*Math.sin(t*.8); warm.intensity=1.1+.35*Math.sin(t*1.7);
    const bgColor=new THREE.Color().setHSL(mix(.56,.60,anatomy),mix(.53,.43,anatomy),mix(.075,.095,anatomy));
    scene.background.copy(bgColor); scene.fog.color.copy(bgColor);
    hemi.intensity=mix(2.15,2.55,anatomy); rim.intensity=mix(2.2,3.1,anatomy);
    renderer.render(scene,camera);

    const cue=subtitles.find(c=>t>=c.start && t<c.end);
    subtitleEl.textContent=cue?cue.text:'';
    const titleFade=1-smooth(4.7,6.1,t); header.style.opacity=String(titleFade);
    sceneEl.textContent=t<9?'TREE-CLIMBING PRIMATES':t<19?'MILLIONS OF YEARS OF CHANGE':'HUMAN ANATOMY · COCCYX';
    const callAlpha=smooth(27,30,t);
    calloutEl.style.opacity=String(callAlpha);
    const point=coccyxWorld.clone().applyMatrix4(skeleton.root.matrixWorld).project(camera);
    const px=(point.x*.5+.5)*WIDTH, py=(-point.y*.5+.5)*HEIGHT;
    const labelX=px<WIDTH*.53?Math.min(WIDTH-330,px+95):Math.max(42,px-300);
    const labelY=clamp(py-82,680,1450);
    calloutEl.style.left=`${labelX}px`; calloutEl.style.top=`${labelY}px`;
    lineEl.setAttribute('x1',String(px)); lineEl.setAttribute('y1',String(py));
    lineEl.setAttribute('x2',String(labelX+(px<WIDTH*.53?0:270))); lineEl.setAttribute('y2',String(labelY+27));
    lineEl.style.opacity=String(callAlpha);
    dotEl.setAttribute('cx',String(px)); dotEl.setAttribute('cy',String(py)); dotEl.style.opacity=String(callAlpha);
    return true;
  }
  window.__tailboneFrame=frame;
  window.__tailboneReady=true;
  return {renderer,camera,scene,frame};
}
