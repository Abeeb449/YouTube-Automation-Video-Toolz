/**
 * Things other than animals in a live 3D shot, built from simple shapes: a cage-diving boat, a rocky island, a shark
 * net, a bed of shark-skin scales, a row of orca teeth, a burst of spray, people, nets and hooks, marsh reeds. Each has an id, so labels can be pinned
 * to it, and moves by a formula of time.
 */
import * as THREE from 'three';
import {keyTime, ramp, rnd, V3} from './math';
import type {Env} from './world';
import {book, camrig, whaleboat, whaleship} from './ships';

export type PropSpec = {
  kind: 'boat' | 'island' | 'net' | 'denticles' | 'teeth' | 'spray' | 'longline' | 'person' | 'crowd' | 'hook' | 'seine'
    | 'hydrophones' | 'clicks' | 'tag' | 'bubbles' | 'plinth' | 'dna' | 'reeds' | 'whaleship' | 'whaleboat' | 'camrig' | 'book' | 'blow';
  id: string;
  pos?: V3;
  heading?: number;
  scale?: number;
  at?: number; u?: number;
  [k: string]: any;
};

export type Prop = {group: THREE.Group; update: (t: number) => void; points: Record<string, V3>};

const DEG = Math.PI / 180;

/** A soft round dot (bright centre fading to clear) for spray, mist and bubbles drawn as points: never a square. */
let dotTex: THREE.Texture | null = null;
export const softDot = (): THREE.Texture => {
  if (dotTex) return dotTex;
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const x = c.getContext('2d')!;
  const gr = x.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,1)');
  gr.addColorStop(0.45, 'rgba(255,255,255,0.75)');
  gr.addColorStop(1, 'rgba(255,255,255,0)');
  x.fillStyle = gr;
  x.fillRect(0, 0, 64, 64);
  dotTex = new THREE.CanvasTexture(c);
  return dotTex;
};
const std = (color: string, rough = 0.7, extra: Partial<THREE.MeshStandardMaterialParameters> = {}) => new THREE.MeshStandardMaterial({color: new THREE.Color(color), roughness: rough, ...extra});

/** A small cage-diving boat seen from above or below the water; `cage: true` hangs the steel cage at its side. */
const boat = (s: PropSpec): Prop => {
  const g = new THREE.Group();
  const L = s.length ?? 11;
  const hw = L * 0.155;
  // the hull is lofted from sections: beam, deck height (rising to the bow) and keel depth along its length
  const N = 28;
  const pos: number[] = [];
  const col: number[] = [];
  const idx: number[] = [];
  const white = new THREE.Color(s.color ?? '#eef1f3');
  const stripe = new THREE.Color('#1d3a5c');
  const bottom = new THREE.Color('#5c1f1c');
  const deckC = new THREE.Color('#b9a98a');
  const ring = (u: number) => {
    const x = -L / 2 + L * u;
    const taper = u < 0.55 ? 1 : Math.cos(((u - 0.55) / 0.45) * Math.PI * 0.5);
    const bm = hw * (0.88 + 0.12 * Math.sin(Math.PI * Math.min(1, u / 0.55))) * Math.pow(Math.max(taper, 0), 0.75);
    const deck = 1.05 + 0.75 * Math.pow(u, 2.2);
    const keel = -0.75 + 0.6 * Math.pow(Math.max(0, u - 0.6) / 0.4, 2);
    // port deck edge, port waterline, port chine, keel, starboard chine, waterline, deck edge, deck centre
    return [[x, deck, -bm], [x, 0.22, -bm * 0.97], [x, -0.25, -bm * 0.8], [x + (u > 0.9 ? 0.2 : 0), keel, 0], [x, -0.25, bm * 0.8], [x, 0.22, bm * 0.97], [x, deck, bm], [x, deck - 0.22, 0]];
  };
  const colours = [white, stripe, bottom, bottom, bottom, stripe, white, deckC];
  for (let i = 0; i <= N; i++) {
    ring(i / N).forEach((pt, k) => { pos.push(pt[0], pt[1], pt[2]); col.push(colours[k].r, colours[k].g, colours[k].b); });
  }
  for (let i = 0; i < N; i++) for (let k = 0; k < 8; k++) {
    const a = i * 8 + k, b2 = i * 8 + ((k + 1) % 8), c = (i + 1) * 8 + k, d = (i + 1) * 8 + ((k + 1) % 8);
    idx.push(a, c, b2, b2, c, d);
  }
  // close the stern
  const sc = pos.length / 3;
  pos.push(-L / 2, 0.4, 0); col.push(white.r, white.g, white.b);
  for (let k = 0; k < 8; k++) idx.push(sc, k, (k + 1) % 8);
  const hg = new THREE.BufferGeometry();
  hg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  hg.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  hg.setIndex(idx);
  hg.computeVertexNormals();
  g.add(new THREE.Mesh(hg, new THREE.MeshStandardMaterial({vertexColors: true, roughness: 0.45, side: THREE.DoubleSide})));
  const cabinGeo = new THREE.BoxGeometry(L * 0.26, 1.55, hw * 1.3);
  const cp = cabinGeo.attributes.position;
  for (let i = 0; i < cp.count; i++) if (cp.getY(i) > 0) cp.setX(i, cp.getX(i) - 0.28 * Math.sign(cp.getX(i)) - 0.12);       // walls lean in toward the roof
  cabinGeo.computeVertexNormals();
  const cabin = new THREE.Mesh(cabinGeo, std('#f4f5f6', 0.5));
  cabin.position.set(L * 0.12, 1.75, 0);
  g.add(cabin);
  const glass = new THREE.Mesh(new THREE.BoxGeometry(L * 0.235, 0.5, hw * 1.32), std('#101c24', 0.15));
  glass.position.set(L * 0.105, 2.05, 0);
  g.add(glass);
  const roof = new THREE.Mesh(new THREE.BoxGeometry(L * 0.3, 0.09, hw * 1.5), std('#dfe3e6', 0.6));
  roof.position.set(L * 0.1, 2.56, 0);
  g.add(roof);
  const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.04, 1.5, 6), std('#c9ced1', 0.4, {metalness: 0.6}));
  mast.position.set(L * 0.1, 3.3, 0);
  g.add(mast);
  const radar = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.1, 0.16), std('#f4f5f6', 0.5));
  radar.position.set(L * 0.1, 3.75, 0);
  g.add(radar);
  // rail posts and rail round the working deck at the stern
  const railMat = std('#c9ced1', 0.4, {metalness: 0.6});
  for (let i = 0; i <= 6; i++) for (const sd of [-1, 1]) {
    const x = -L / 2 + 0.3 + i * (L * 0.36 / 6);
    const post = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.75, 5), railMat);
    post.position.set(x, 1.45, sd * hw * 0.9);
    g.add(post);
  }
  for (const sd of [-1, 1]) {
    const rail = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, L * 0.36, 5), railMat);
    rail.rotation.z = Math.PI / 2;
    rail.position.set(-L / 2 + 0.3 + L * 0.18, 1.82, sd * hw * 0.9);
    g.add(rail);
  }
  // a few people on deck, for scale
  const jackets = ['#e8452c', '#f2c21c', '#2d6fb0', '#e8452c'];
  for (let i = 0; i < (s.crew ?? 4); i++) {
    const person = new THREE.Group();
    const legs = new THREE.Mesh(new THREE.CapsuleGeometry(0.12, 0.5, 4, 8), std('#1f2a33', 0.9));
    legs.position.y = 0.37;
    const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.15, 0.36, 4, 8), std(jackets[i % 4], 0.8));
    body.position.y = 1.0;
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.11, 10, 8), std('#c9a58a', 0.8));
    head.position.y = 1.44;
    person.add(legs, body, head);
    person.position.set(-L / 2 + 0.9 + i * 0.85, 0.95, (i % 2 ? 1 : -1) * hw * (0.25 + 0.3 * rnd(i * 3.1)));
    g.add(person);
  }
  const points: Record<string, V3> = {deck: [0, 1.2, 0], bow: [L / 2, 0.9, 0], cabin: [L * 0.08, 2.4, 0]};
  if (s.whaler) {               // a small harpoon whaler: a gun on a platform at the bow, a tall mast with a lookout's barrel
    const iron = std('#3a3c3e', 0.5, {metalness: 0.5});
    const ped = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.3, 0.9, 10), iron);
    ped.position.set(L * 0.42, 2.1, 0);
    const gun = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.12, 1.4, 10), iron);
    gun.rotation.z = -Math.PI / 2 + 0.12;
    gun.position.set(L * 0.42 + 0.55, 2.65, 0);
    const tall = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.09, 7.5, 8), std('#5a4a3a', 0.7));
    tall.position.set(L * 0.2, 5.0, 0);
    const nest = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.36, 0.8, 12, 1, true), std('#4a3d30', 0.8, {side: THREE.DoubleSide}));
    nest.position.set(L * 0.2, 8.2, 0);
    g.add(ped, gun, tall, nest);
    points.gun = [L * 0.42 + 0.9, 2.7, 0];
  }
  if (s.cutter) {               // a coast guard cutter: a white hull with the slanted red stripe, a tall bridge
    const red = std('#c8202a', 0.5);
    const stripe = new THREE.Mesh(new THREE.BoxGeometry(L * 0.05, 2.0, hw * 2.05), red);
    stripe.position.set(L * 0.28, 1.0, 0);
    stripe.rotation.z = -0.5;
    const narrow = new THREE.Mesh(new THREE.BoxGeometry(L * 0.015, 2.0, hw * 2.06), std('#1d3a5c', 0.5));
    narrow.position.set(L * 0.33, 1.0, 0);
    narrow.rotation.z = -0.5;
    const bridge = new THREE.Mesh(new THREE.BoxGeometry(L * 0.18, 1.6, hw * 1.2), std('#f4f5f6', 0.5));
    bridge.position.set(L * 0.1, 3.3, 0);
    const win = new THREE.Mesh(new THREE.BoxGeometry(L * 0.185, 0.45, hw * 1.22), std('#101c24', 0.15));
    win.position.set(L * 0.1, 3.6, 0);
    g.add(stripe, narrow, bridge, win);
  }
  if (s.cage) {
    const cg = new THREE.Group();
    const w = 3.2, h = 2.2, d = 1.1;
    const barMat = std('#b9c2c8', 0.35, {metalness: 0.75});
    const bar = (len: number) => new THREE.CylinderGeometry(0.03, 0.03, len, 6);
    for (let i = 0; i <= 10; i++) for (const z of [-d / 2, d / 2]) { const b = new THREE.Mesh(bar(h), barMat); b.position.set(-w / 2 + (w * i) / 10, 0, z); cg.add(b); }
    for (let i = 0; i <= 3; i++) for (const x of [-w / 2, w / 2]) { const b = new THREE.Mesh(bar(h), barMat); b.position.set(x, 0, -d / 2 + (d * i) / 3); cg.add(b); }
    for (const y of [-h / 2, 0, h / 2]) {
      for (const z of [-d / 2, d / 2]) { const b = new THREE.Mesh(bar(w), barMat); b.rotation.z = Math.PI / 2; b.position.set(0, y, z); cg.add(b); }
      for (const x of [-w / 2, w / 2]) { const b = new THREE.Mesh(bar(d), barMat); b.rotation.x = Math.PI / 2; b.position.set(x, y, 0); cg.add(b); }
    }
    const fl = new THREE.Mesh(new THREE.BoxGeometry(w, 0.28, 0.28), std('#f2c21c', 0.6));
    for (const z of [-d / 2, d / 2]) { const f = fl.clone(); f.position.set(0, h / 2 - 0.05, z); cg.add(f); }
    cg.position.set(-L * 0.12, -h / 2 + 0.25, hw + d / 2 + 0.15);
    g.add(cg);
    points.cage = [-L * 0.12, -h / 2 + 0.25, hw + d / 2 + 0.15];
  }
  return {group: g, points, update: (t) => { g.position.y = (s.pos?.[1] ?? 0) + Math.sin(t * 0.9 + (s.pos?.[0] ?? 0)) * 0.09; g.rotation.x = Math.sin(t * 0.7) * 0.025; g.rotation.z = Math.sin(t * 0.53 + 1) * 0.02; }};
};

/** A low rocky island (Dyer Island, Seal Island, the Farallones): bare rock, pale on top, surf round its shore. */
const island = (s: PropSpec, env: Env): Prop => {
  const g = new THREE.Group();
  const R = s.radius ?? 60;
  const H = s.height ?? 6;
  const el = s.stretch ?? 1.9;
  const pg = new THREE.PlaneGeometry(R * 2.6, R * 2.6, 180, 180);
  pg.rotateX(-Math.PI / 2);
  const p = pg.attributes.position;
  const n2 = (x: number, z: number) => Math.sin(x * 0.083 + 1.3) * Math.cos(z * 0.097 + 0.4) + 0.5 * Math.sin(x * 0.21 + z * 0.17 + 2.0) + 0.25 * Math.sin(x * 0.47 - z * 0.39);
  const fine = (x: number, z: number) => Math.sin(x * 1.3 + z * 0.9) * Math.cos(z * 1.7 - x * 0.6) + 0.5 * Math.sin(x * 2.9 - z * 2.3);
  const cols = new Float32Array(p.count * 3);
  const rock = new THREE.Color('#4a463f');
  const top = new THREE.Color(s.top ?? '#a39c8b');
  const pale = new THREE.Color('#d8d4c8');
  const c = new THREE.Color();
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), z = p.getZ(i);
    const d = Math.hypot(x / el, z) / (R / el) + 0.10 * n2(x, z);
    const dome = Math.max(0, 1 - d * d);
    const h = H * Math.pow(dome, 0.7) * (0.8 + 0.2 * n2(x * 1.7, z * 1.9)) + 0.18 * fine(x, z) * dome - 2.5 * Math.max(0, d - 0.92);
    p.setY(i, Math.max(-3, h));
    const k = Math.min(1, Math.max(0, h / H));
    c.lerpColors(rock, top, Math.pow(k, 0.8));
    c.lerp(pale, Math.max(0, 0.5 * fine(x * 0.7, z * 0.7)) * k);                 // pale streaks where the birds sit
    if (h < 0.7) c.multiplyScalar(0.55);                                        // wet rock at the waterline
    cols[i * 3] = c.r; cols[i * 3 + 1] = c.g; cols[i * 3 + 2] = c.b;
  }
  pg.computeVertexNormals();
  pg.setAttribute('color', new THREE.BufferAttribute(cols, 3));
  g.add(new THREE.Mesh(pg, new THREE.MeshStandardMaterial({vertexColors: true, roughness: 0.95})));
  // white water breaking round the shore
  const surf = new THREE.Mesh(
    new THREE.RingGeometry(R * 0.80, R * 1.12, 96, 1),
    new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: {uTime: env.shared.uTime},
      vertexShader: `varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform float uTime; varying vec3 vP;
        float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float n(vec2 p){ vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1.0, 0.0)), f.x), mix(h(i + vec2(0.0, 1.0)), h(i + vec2(1.0, 1.0)), f.x), f.y); }
        void main(){ float a = atan(vP.y, vP.x); float r = length(vP.xy) / ${R.toFixed(1)}; float edge = 0.93 + 0.06 * n(vec2(a * 9.0, uTime * 0.25)) + 0.03 * sin(uTime * 0.7 + a * 5.0);
          float foam = smoothstep(0.10, 0.0, abs(r - edge)) * (0.5 + 0.5 * n(vec2(a * 40.0, r * 30.0 - uTime * 0.6)));
          gl_FragColor = vec4(vec3(0.97), foam * 0.85);
#include <colorspace_fragment>
 }`,
    }),
  );
  surf.rotation.x = -Math.PI / 2;
  surf.scale.set(1, 1 / el, 1);              // the island is longer than it is wide
  surf.position.y = 0.12;
  g.add(surf);
  return {group: g, points: {top: [0, H, 0], shore: [R * 0.9, 0.3, 0]}, update: () => undefined};
};

/** A shark net off a swimming beach: a long curtain of mesh hanging from a line of floats, swaying. */
const net = (s: PropSpec, env: Env): Prop => {
  const g = new THREE.Group();
  const L = s.length ?? 60;
  const D = s.depth ?? 6;
  const mat = new THREE.ShaderMaterial({
    transparent: true, side: THREE.DoubleSide, depthWrite: false,
    uniforms: {uTime: env.shared.uTime, uFog: env.shared.uFogColor, uColor: {value: new THREE.Color(s.color ?? '#c9d6cf')}},
    vertexShader: `uniform float uTime; varying vec2 vUv; varying float vDist; void main(){ vUv = uv; vec3 p = position; float hang = 1.0 - uv.y; p.z += sin(uTime * 0.8 + p.x * 0.25) * 0.5 * hang + sin(uTime * 0.37 + p.x * 0.08) * 0.8 * hang; vec4 mv = modelViewMatrix * vec4(p, 1.0); vDist = -mv.z; gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform vec3 uFog; uniform vec3 uColor; varying vec2 vUv; varying float vDist;
      void main(){ vec2 cell = vec2(vUv.x * ${(L / 0.5).toFixed(1)}, vUv.y * ${(D / 0.5).toFixed(1)}); vec2 a = abs(fract(cell + vec2(cell.y * 0.5, 0.0)) - 0.5); float w = fwidth(cell.x) * 1.2 + 0.06;
        float line = max(smoothstep(0.5 - w, 0.5, a.x), smoothstep(0.5 - w, 0.5, a.y)); float edge = smoothstep(0.985, 1.0, vUv.y);
        float f = 1.0 - exp(-0.0009 * vDist * vDist); gl_FragColor = vec4(mix(uColor, uFog, clamp(f, 0.0, 1.0)), max(line * 0.75, edge) * (1.0 - 0.6 * clamp(f, 0.0, 1.0)));
#include <colorspace_fragment>
 }`,
  });
  const sheet = new THREE.Mesh(new THREE.PlaneGeometry(L, D, 80, 8), mat);
  sheet.position.y = -D / 2 - 0.2;
  sheet.frustumCulled = false;
  g.add(sheet);
  const floats = new THREE.InstancedMesh(new THREE.SphereGeometry(0.28, 12, 10), std('#f28a1c', 0.5), Math.floor(L / 3) + 1);
  const m4 = new THREE.Matrix4();
  for (let i = 0; i < floats.count; i++) { m4.makeTranslation(-L / 2 + i * 3, -0.05, 0); floats.setMatrixAt(i, m4); }
  g.add(floats);
  return {group: g, points: {mid: [0, -D / 2, 0], top: [0, 0, 0]}, update: () => undefined};
};

/** Shark skin under a microscope: rows of tiny tooth-shaped scales with three ridges, overlapping like roof tiles
 * and all pointing toward the tail. */
const denticles = (s: PropSpec): Prop => {
  const g = new THREE.Group();
  const nx = s.nx ?? 30, nz = s.nz ?? 26;
  // one scale: a shield that widens from its root and ends in three points, arched, with three ridges along it
  const geo = new THREE.PlaneGeometry(1, 1, 18, 14);
  const p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const u = p.getX(i) + 0.5;                      // 0 root → 1 tip (toward the tail)
    const v = p.getY(i) * 2;                        // -1 … 1 across
    const half = 0.50 * Math.sin(Math.PI * Math.min(1, 0.18 + u * 0.72)) * (1 - 0.35 * Math.max(0, u - 0.7) / 0.3);
    const tips = 0.16 * Math.max(0, u - 0.62) * (Math.cos(v * Math.PI * 2) * 0.5 + 0.5);       // three points at the back
    const x = (u + tips) * 1.5 - 0.3;
    const z = v * half;
    const ridge = 0.085 * (Math.cos(v * Math.PI * 2) * 0.5 + 0.5) * Math.sin(Math.PI * Math.min(1, u * 1.15));
    const arch = 0.13 * (1 - v * v) + 0.34 * u;     // rises toward the tip, so each scale lies over the next
    p.setXYZ(i, x, arch + ridge, z);
  }
  geo.computeVertexNormals();
  const mat = std(s.color ?? '#9aabb6', 0.34, {metalness: 0.12, side: THREE.DoubleSide});
  const mesh = new THREE.InstancedMesh(geo, mat, nx * nz);
  const m4 = new THREE.Matrix4();
  const q = new THREE.Quaternion();
  let k = 0;
  for (let ix = 0; ix < nx; ix++) for (let iz = 0; iz < nz; iz++) {
    const x = (ix - nx / 2) * 0.9 + (iz % 2) * 0.45;
    const z = (iz - nz / 2) * 0.56;
    q.setFromEuler(new THREE.Euler(0, (rnd(k * 1.3) - 0.5) * 0.14, (rnd(k * 2.1) - 0.5) * 0.06));
    m4.compose(new THREE.Vector3(x + (rnd(k * 4.7) - 0.5) * 0.06, 0.015 * rnd(k), z), q, new THREE.Vector3(1, 1, 1).multiplyScalar(0.93 + 0.14 * rnd(k * 3.3)));
    mesh.setMatrixAt(k++, m4);
  }
  g.add(mesh);
  const base = new THREE.Mesh(new THREE.PlaneGeometry(nx * 1.2, nz * 0.8), std('#56646d', 0.8));
  base.rotation.x = -Math.PI / 2;
  base.position.y = 0.0;
  g.add(base);
  return {group: g, points: {mid: [0, 0.3, 0], scale: [0.4, 0.45, 0]}, update: () => undefined};
};

/** A row of orca teeth, sharp at first and worn flat when `wear` arrives (teeth that have eaten a lot of shark). */
const teeth = (s: PropSpec, _env: Env, dur: number): Prop => {
  const g = new THREE.Group();
  const n = s.n ?? 9;
  const gum = new THREE.Mesh(new THREE.BoxGeometry(n * 0.95 + 1.2, 0.9, 1.15, 24, 4, 6), std('#8f5b60', 0.5));
  const gp = gum.geometry.attributes.position;
  for (let i = 0; i < gp.count; i++) {
    const x = gp.getX(i), y = gp.getY(i), z = gp.getZ(i);
    const round = 1 - 0.35 * Math.pow(Math.abs(z) / 0.575, 2.2);             // rounded across
    gp.setXYZ(i, x, (y > 0 ? y * round : y) - 0.02 * x * x * 0.2, z);
  }
  gum.geometry.computeVertexNormals();
  gum.position.y = -0.42;
  g.add(gum);
  const mat = std('#efe9d6', 0.35);
  const wearMat = std('#c9b58c', 0.6);
  const items: {tooth: THREE.Mesh; cap: THREE.Mesh}[] = [];
  for (let i = 0; i < n; i++) {
    const geo = new THREE.ConeGeometry(0.3, 1.5, 20, 12);
    geo.translate(0, 0.75, 0);
    const p = geo.attributes.position;
    for (let k = 0; k < p.count; k++) p.setX(k, p.getX(k) - 0.16 * Math.pow(p.getY(k) / 1.5, 2));          // curved back a little
    geo.computeVertexNormals();
    const tooth = new THREE.Mesh(geo, mat);
    tooth.position.set((i - (n - 1) / 2) * 0.95, 0, 0);
    const cap = new THREE.Mesh(new THREE.CircleGeometry(0.3, 20), wearMat);
    cap.rotation.x = -Math.PI / 2;
    cap.position.copy(tooth.position);
    cap.visible = false;
    g.add(tooth, cap);
    items.push({tooth, cap});
  }
  const t0 = s.wear !== undefined ? keyTime(typeof s.wear === 'object' ? s.wear : {at: s.wear}, dur, 0) : 1e9;
  const plane = new THREE.Plane(new THREE.Vector3(0, -1, 0), 1.6);
  mat.clippingPlanes = [plane];
  return {group: g, points: {tip: [0, 1.5, 0], row: [0, 0.4, 0]}, update: (t) => {
    const w = ramp(t, t0, s.wearD ?? 2.2, 'inOut');
    const top = 1.6 - 1.15 * w;                         // worn down to flat stumps
    g.updateMatrixWorld(true);
    const y = g.localToWorld(new THREE.Vector3(0, top, 0)).y;
    plane.constant = y;
    for (const it of items) { it.cap.visible = w > 0.02; it.cap.position.y = top - 0.002; it.cap.scale.setScalar(Math.max(0.05, 1 - top / 1.5) * 1.0 + 0.02); }
  }};
};

/** Spray thrown up where something breaks the surface. */
const spray = (s: PropSpec, _env: Env, dur: number): Prop => {
  const g = new THREE.Group();
  const n = s.n ?? 420;
  const pos = new Float32Array(n * 3);
  const vel = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    const a = rnd(i * 1.7) * 6.283;
    const sp = (2 + 7 * rnd(i * 2.9)) * (s.power ?? 1);
    const upv = (4 + 9 * rnd(i * 4.1)) * (s.power ?? 1);
    vel[i * 3] = Math.cos(a) * sp * 0.55; vel[i * 3 + 1] = upv; vel[i * 3 + 2] = Math.sin(a) * sp * 0.55;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const mat = new THREE.PointsMaterial({color: 0xffffff, size: 0.34, transparent: true, opacity: 0.9, depthWrite: false, map: softDot()});
  const pts = new THREE.Points(geo, mat);
  pts.frustumCulled = false;
  g.add(pts);
  const t0 = keyTime(s, dur, 0);
  return {group: g, points: {}, update: (t) => {
    const dt = t - t0;
    pts.visible = dt > 0 && dt < 3.2;
    if (!pts.visible) return;
    for (let i = 0; i < n; i++) {
      const d = Math.max(0, dt - rnd(i * 6.3) * 0.25);
      pos[i * 3] = vel[i * 3] * d; pos[i * 3 + 1] = Math.max(-0.2, vel[i * 3 + 1] * d - 4.9 * d * d); pos[i * 3 + 2] = vel[i * 3 + 2] * d;
    }
    geo.attributes.position.needsUpdate = true;
    mat.opacity = 0.9 * (1 - ramp(t, t0 + 1.6, 1.5, 'soft'));
  }};
};

/** A whale's blow: a cloud of mist breathed out of the blowhole. A sperm whale's single blowhole is at the front of
 * its head on the left, so its blow slants forward and to the left (`lean` degrees forward, `left` degrees left;
 * ride it on the whale: on {actor, point: blowhole}). One blow at each time in `times` (seconds). */
const blow = (s: PropSpec, _env: Env, dur: number): Prop => {
  const g = new THREE.Group();
  const n = s.n ?? 700;
  const pos = new Float32Array(n * 3);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const mat = new THREE.PointsMaterial({color: 0xf4f8fa, size: s.size ?? 0.6, transparent: true, opacity: 0.55, depthWrite: false, sizeAttenuation: true, map: softDot()});
  const pts = new THREE.Points(geo, mat);
  pts.frustumCulled = false;
  g.add(pts);
  const lean = (s.lean ?? 45) * DEG, left = (s.left ?? 18) * DEG;
  const dir = new THREE.Vector3(Math.sin(lean) * Math.cos(left), Math.cos(lean), -Math.sin(lean) * Math.sin(left)).normalize();
  const times: number[] = (s.times ?? [s.at ?? 0]).map((x: number | {at?: number; u?: number}) => (typeof x === 'number' ? keyTime({at: x}, dur, 0) : keyTime(x, dur, 0)));
  const vel: number[] = [];
  for (let i = 0; i < n; i++) {
    const sp = (6 + 7 * rnd(i * 2.3)) * (s.power ?? 1);
    const jx = (rnd(i * 3.7) - 0.5) * 0.45, jy = (rnd(i * 5.1) - 0.5) * 0.3, jz = (rnd(i * 7.3) - 0.5) * 0.45;
    vel.push((dir.x + jx) * sp, (dir.y + jy) * sp, (dir.z + jz) * sp);
  }
  return {group: g, points: {}, update: (t) => {
    let t0 = -1;
    for (const x of times) if (t >= x) t0 = x;
    const dt = t - t0;
    pts.visible = t0 >= 0 && dt < 4.5;
    if (!pts.visible) return;
    for (let i = 0; i < n; i++) {
      const d = Math.max(0, dt - rnd(i * 9.1) * 0.7);          // breathed out over most of a second
      const drag = (1 - Math.exp(-d * 1.6)) / 1.6;
      pos[i * 3] = vel[i * 3] * drag + (s.wind ?? 0.6) * d;
      pos[i * 3 + 1] = vel[i * 3 + 1] * drag - 0.35 * d * d;
      pos[i * 3 + 2] = vel[i * 3 + 2] * drag;
    }
    geo.attributes.position.needsUpdate = true;
    mat.size = (s.size ?? 0.6) * (1 + dt * 0.9);
    mat.opacity = 0.6 * ramp(t, t0, 0.15, 'out') * (1 - ramp(t, t0 + 1.2, 3.0, 'soft'));
  }};
};

/** A fishing longline: a main line near the surface with baited hooks hanging from it. */
const longline = (s: PropSpec): Prop => {
  const g = new THREE.Group();
  const L = s.length ?? 80;
  const lineMat = new THREE.MeshBasicMaterial({color: new THREE.Color('#d9e2e6'), transparent: true, opacity: 0.75});
  const main = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, L, 6), lineMat);
  main.rotation.z = Math.PI / 2;
  g.add(main);
  const n = Math.floor(L / 4);
  for (let i = 0; i <= n; i++) {
    const x = -L / 2 + i * 4;
    const len = 2.5 + rnd(i) * 1.5;
    const drop = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, len, 5), lineMat);
    drop.position.set(x, -len / 2, 0);
    const hook = new THREE.Mesh(new THREE.TorusGeometry(0.14, 0.03, 6, 14, Math.PI * 1.4), std('#c9ced1', 0.3, {metalness: 0.8}));
    hook.position.set(x, -len - 0.1, 0);
    const bait = new THREE.Mesh(new THREE.SphereGeometry(0.13, 8, 6), std('#8a3b33', 0.7));
    bait.position.set(x + 0.1, -len - 0.2, 0);
    g.add(drop, hook, bait);
    if (i % 4 === 0) { const fl = new THREE.Mesh(new THREE.SphereGeometry(0.3, 10, 8), std('#f2421c', 0.5)); fl.position.set(x, 0.9, 0); const rope = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, 0.9, 5), lineMat); rope.position.set(x, 0.45, 0); g.add(fl, rope); }
  }
  return {group: g, points: {mid: [0, -2, 0]}, update: () => undefined};
};

/* ------------------------------------------------------------------------------------------------- people */
const JACKETS = ['#e8452c', '#f2c21c', '#2d6fb0', '#e8eef2', '#3f8f4f', '#d9772b', '#7a4fa0', '#2a2f36'];

/** One person, simple and solid like a figure in a model: legs, body, head and two arms.
 * pose: stand · reach (one arm out over the water; it is pulled back at `pullAt`) · crouch · kneel · point. */
const figure = (pose: string, jacket: string, skin = '#c9a58a', dur = 10, s: PropSpec = {kind: 'person', id: ''}) => {
  const g = new THREE.Group();
  const legsM = std(s.trousers ?? '#1f2a33', 0.9);
  const coat = std(jacket, 0.8);
  const skinM = std(skin, 0.8);
  const low = pose === 'crouch' ? 0.45 : pose === 'kneel' ? 0.5 : 1.0;
  const legs = new THREE.Mesh(new THREE.CapsuleGeometry(0.12, 0.5 * low, 4, 8), legsM);
  legs.position.y = 0.37 * low;
  const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.16, 0.38, 4, 8), coat);
  body.position.y = 0.37 * low + 0.6;
  if (pose === 'crouch' || pose === 'kneel') { body.rotation.x = 0.0; body.rotation.z = -0.5; body.position.x = 0.1; }
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.115, 12, 10), skinM);
  head.position.set(pose === 'crouch' || pose === 'kneel' ? 0.32 : 0, body.position.y + 0.42, 0);
  g.add(legs, body, head);
  const arm = (side: number) => {
    const a = new THREE.Group();
    const upper = new THREE.Mesh(new THREE.CapsuleGeometry(0.055, 0.5, 4, 6), coat);
    upper.position.y = -0.3;
    const hand = new THREE.Mesh(new THREE.SphereGeometry(0.06, 8, 6), skinM);
    hand.position.y = -0.62;
    a.add(upper, hand);
    a.position.set(0, body.position.y + 0.22, side * 0.2);
    g.add(a);
    return a;
  };
  const right = arm(1);
  const left = arm(-1);
  left.rotation.z = 0.08;
  right.rotation.z = 0.08;
  if (pose === 'crouch' || pose === 'kneel') { left.rotation.z = right.rotation.z = 1.1; left.position.x = right.position.x = 0.3; }
  if (pose === 'point') right.rotation.z = 1.5;
  const t0 = s.reachAt !== undefined ? keyTime({at: s.reachAt}, dur, 0) : 0;
  const t1 = s.pullAt !== undefined ? keyTime({at: s.pullAt}, dur, 0) : 1e9;
  const update = (t: number) => {
    if (pose !== 'reach') return;
    const out = ramp(t, t0, 0.8, 'inOut') * (1 - ramp(t, t1, 0.35, 'out'));
    right.rotation.z = 0.08 + 1.45 * out;               // the arm swings forward and up to the horizontal
    body.rotation.z = -0.25 * out;
    // stepping back: away from the way the figure faces (its local +x)
    const back = 0.35 * ramp(t, t1, 0.35, 'out');
    g.position.x = (s.pos?.[0] ?? 0) - back * Math.cos((s.heading ?? 0) * DEG);
    g.position.z = (s.pos?.[2] ?? 0) + back * Math.sin((s.heading ?? 0) * DEG);
  };
  return {g, update, hand: (): V3 => [0.7, body.position.y + 0.22, 0.2]};
};

const person = (s: PropSpec, _env: Env, dur: number): Prop => {
  const f = figure(s.pose ?? 'stand', s.jacket ?? JACKETS[0], s.skin, dur, s);
  if (s.height) f.g.scale.setScalar(s.height / 1.75);
  return {group: f.g, points: {head: [0, 1.6, 0], hand: f.hand(), body: [0, 1.0, 0]}, update: f.update};
};

/** Many people in an area (rescuers on a beach): standing, crouching and kneeling, each facing `face` [x, z]. */
const crowd = (s: PropSpec, _env: Env, dur: number): Prop => {
  const g = new THREE.Group();
  const n = s.n ?? 40;
  const [x0, x1] = s.x ?? [-10, 10];
  const [z0, z1] = s.z ?? [0, 8];
  const face: number[] | undefined = s.face;
  const poses = s.poses ?? ['stand', 'stand', 'crouch', 'kneel', 'stand'];
  for (let i = 0; i < n; i++) {
    const f = figure(poses[i % poses.length], JACKETS[Math.floor(rnd(i * 2.7) * JACKETS.length)], ['#c9a58a', '#8d5e43', '#e1bfa3', '#6b4532'][i % 4], dur);
    const x = x0 + (x1 - x0) * rnd(i * 1.37 + 0.2);
    const z = z0 + (z1 - z0) * rnd(i * 3.11 + 0.7);
    f.g.position.set(x, s.y ?? 0, z);
    f.g.rotation.y = face ? Math.atan2(-(face[1] - z), face[0] - x) : rnd(i * 5.3) * 6.28;
    f.g.scale.setScalar(0.92 + 0.16 * rnd(i * 7.1));
    g.add(f.g);
  }
  return {group: g, points: {mid: [(x0 + x1) / 2, 1, (z0 + z1) / 2]}, update: () => undefined};
};

/* ----------------------------------------------------------------------------------------- fishing gear */
/** A single fishing line hanging from the surface, with a hook (and its bait) at `depth`. */
const hook = (s: PropSpec, env: Env): Prop => {
  const g = new THREE.Group();
  const D = s.depth ?? 4;
  const lineMat = new THREE.MeshBasicMaterial({color: new THREE.Color('#e6eef0'), transparent: true, opacity: 0.8});
  const ln = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, D, 5), lineMat);
  ln.position.y = -D / 2;
  const steel = std('#c9ced1', 0.25, {metalness: 0.85});
  const bend = new THREE.Mesh(new THREE.TorusGeometry(0.06, 0.009, 6, 18, Math.PI * 1.25), steel);
  bend.position.set(0.0, -D - 0.06, 0);
  bend.rotation.z = Math.PI * 0.9;
  const shank = new THREE.Mesh(new THREE.CylinderGeometry(0.009, 0.009, 0.12, 6), steel);
  shank.position.set(-0.06, -D + 0.0, 0);
  const barb = new THREE.Mesh(new THREE.ConeGeometry(0.018, 0.05, 6), steel);
  barb.position.set(0.058, -D - 0.02, 0);
  g.add(ln, bend, shank, barb);
  if (s.bait !== false) { const b = new THREE.Mesh(new THREE.SphereGeometry(0.05, 8, 6), std('#a9493c', 0.7)); b.position.set(0.04, -D - 0.08, 0); g.add(b); }
  return {group: g, points: {hook: [0, -D - 0.05, 0], line: [0, -D / 2, 0]}, update: (t) => { g.rotation.z = Math.sin(t * 0.7) * 0.05; g.rotation.x = Math.sin(t * 0.53 + 1) * 0.04; void env; }};
};

const netMaterial = (env: Env, color: string, cellsX: number, cellsY: number) => new THREE.ShaderMaterial({
  transparent: true, side: THREE.DoubleSide, depthWrite: false,
  uniforms: {uTime: env.shared.uTime, uFog: env.shared.uFogColor, uColor: {value: new THREE.Color(color)}},
  vertexShader: `uniform float uTime; varying vec2 vUv; varying float vDist; void main(){ vUv = uv; vec3 p = position; float hang = 1.0 - uv.y; p += normal * (sin(uTime * 0.8 + uv.x * 25.0) * 0.25 * hang); vec4 mv = modelViewMatrix * vec4(p, 1.0); vDist = -mv.z; gl_Position = projectionMatrix * mv; }`,
  fragmentShader: `uniform vec3 uFog; uniform vec3 uColor; varying vec2 vUv; varying float vDist;
    void main(){ vec2 cell = vec2(vUv.x * ${cellsX.toFixed(1)}, vUv.y * ${cellsY.toFixed(1)}); vec2 a = abs(fract(cell + vec2(cell.y * 0.5, 0.0)) - 0.5); float w = fwidth(cell.x) * 1.2 + 0.06;
      float line = max(smoothstep(0.5 - w, 0.5, a.x), smoothstep(0.5 - w, 0.5, a.y)); float edge = smoothstep(0.985, 1.0, vUv.y);
      float f = 1.0 - exp(-0.0009 * vDist * vDist); gl_FragColor = vec4(mix(uColor, uFog, clamp(f, 0.0, 1.0)), max(line * 0.75, edge) * (1.0 - 0.6 * clamp(f, 0.0, 1.0)));
#include <colorspace_fragment>
 }`,
});

/** A purse seine: a ring of net hanging from a circle of floats, closing round a school (radius R, depth D). */
const seine = (s: PropSpec, env: Env): Prop => {
  const g = new THREE.Group();
  const R = s.radius ?? 25;
  const D = s.depth ?? 12;
  const geo = new THREE.CylinderGeometry(R, R * (s.purse ?? 0.75), D, 96, 6, true);
  const sheet = new THREE.Mesh(geo, netMaterial(env, s.color ?? '#c9d6cf', (2 * Math.PI * R) / 0.6, D / 0.6));
  sheet.position.y = -D / 2 - 0.1;
  sheet.frustumCulled = false;
  g.add(sheet);
  const n = Math.round((2 * Math.PI * R) / 2.2);
  const floats = new THREE.InstancedMesh(new THREE.SphereGeometry(0.3, 10, 8), std('#f2c21c', 0.5), n);
  const m4 = new THREE.Matrix4();
  for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2; m4.makeTranslation(Math.cos(a) * R, 0.0, Math.sin(a) * R); floats.setMatrixAt(i, m4); }
  g.add(floats);
  return {group: g, points: {mid: [0, -D / 2, 0], rim: [R, 0, 0]}, update: () => undefined};
};

/* ---------------------------------------------------------------------------------------- research gear */
/** A string of underwater microphones (hydrophones) hanging from a buoy. */
const hydrophones = (s: PropSpec): Prop => {
  const g = new THREE.Group();
  const D = s.depth ?? 14;
  const k = s.n ?? 4;
  const lineMat = std('#d6dadc', 0.6);
  const ln = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, D, 5), lineMat);
  ln.position.y = -D / 2;
  const buoy = new THREE.Mesh(new THREE.SphereGeometry(0.35, 14, 10), std('#f2611c', 0.5));
  buoy.position.y = 0.1;
  g.add(ln, buoy);
  const points: Record<string, V3> = {buoy: [0, 0.2, 0]};
  for (let i = 0; i < k; i++) {
    const y = -D * (i + 1) / (k + 0.5);
    const h = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.42, 12), std('#f2c21c', 0.4, {metalness: 0.3}));
    h.position.y = y;
    const cap = new THREE.Mesh(new THREE.SphereGeometry(0.09, 10, 8), std('#2a2f36', 0.4));
    cap.position.y = y - 0.21;
    g.add(h, cap);
    points[`h${i + 1}`] = [0, y, 0];
  }
  points.mid = [0, -D / 2, 0];
  return {group: g, points, update: (t) => { g.rotation.z = Math.sin(t * 0.4) * 0.02; }};
};

/** Clicks of echolocation: shells of sound that leave a point every `period` seconds between `at` and `out`, grow and
 * fade. `dir` [x, y, z] narrows them to a forward beam (a cone of `spread` degrees). */
const clicks = (s: PropSpec, env: Env, dur: number): Prop => {
  const g = new THREE.Group();
  const n = 7;
  const spread = (s.spread ?? 60) * DEG;
  const geo = s.dir ? new THREE.SphereGeometry(1, 40, 20, 0, Math.PI * 2, 0, spread / 2) : new THREE.SphereGeometry(1, 40, 24);
  const shells: {m: THREE.Mesh; mat: THREE.ShaderMaterial}[] = [];
  for (let i = 0; i < n; i++) {
    const mat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, fog: false,
      uniforms: {uA: {value: 0}, uColor: {value: new THREE.Color(s.color ?? '#9fe8ff')}, uCos: {value: Math.cos(spread / 2)}, uBeam: {value: s.dir ? 1 : 0}},
      vertexShader: `varying vec3 vN; varying vec3 vV; varying float vY; void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.0); vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz); vY = normalize(position).y; gl_Position = projectionMatrix * mv; }`,
      // a wavefront, not a lens: bright where it is seen edge-on, fading out toward the open rim of a forward beam
      fragmentShader: `uniform float uA; uniform vec3 uColor; uniform float uCos; uniform float uBeam; varying vec3 vN; varying vec3 vV; varying float vY; void main(){ float rim = pow(1.0 - abs(dot(vN, vV)), 4.0); float edge = mix(1.0, smoothstep(uCos, mix(uCos, 1.0, 0.55), vY), uBeam); gl_FragColor = vec4(uColor, uA * (0.02 + 0.98 * rim) * edge);
#include <colorspace_fragment>
 }`,
    });
    const m = new THREE.Mesh(geo, mat);
    if (s.dir) m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(...(s.dir as V3)).normalize());
    m.frustumCulled = false;
    g.add(m);
    shells.push({m, mat});
  }
  const t0 = keyTime(s, dur, 0);
  const t1 = s.out !== undefined ? keyTime({at: s.out}, dur, dur) : dur;
  const period = s.period ?? 0.45;
  const range = s.range ?? 12;
  const speed = s.speed ?? 9;
  return {group: g, points: {}, update: (t) => {
    const last = Math.floor((t - t0) / period);
    for (let i = 0; i < n; i++) {
      const k = last - i;
      const born = t0 + k * period;
      const age = t - born;
      const r = age * speed;
      const alive = k >= 0 && born <= t1 && age >= 0 && r < range;
      shells[i].m.visible = alive;
      if (!alive) continue;
      shells[i].m.scale.setScalar(Math.max(0.05, r));
      shells[i].mat.uniforms.uA.value = (s.strength ?? 0.8) * (1 - r / range) * ramp(age, 0, 0.05, 'out');
    }
    void env;
  }};
};

/** A satellite tag: a small dark body with a thin antenna. Put it on an animal with `on: {actor, point}`; at `dropAt`
 * it comes off and sinks away. */
const tag = (s: PropSpec, _env: Env, dur: number): Prop => {
  const g = new THREE.Group();
  const inner = new THREE.Group();
  const k = s.size ?? 1;
  const body = new THREE.Mesh(new THREE.BoxGeometry(0.16 * k, 0.06 * k, 0.07 * k), std('#1d2024', 0.4));
  const ant = new THREE.Mesh(new THREE.CylinderGeometry(0.005 * k, 0.005 * k, 0.28 * k, 5), std('#2a2f36', 0.4));
  ant.position.set(-0.04 * k, 0.15 * k, 0);
  ant.rotation.z = 0.35;
  const dot = new THREE.Mesh(new THREE.SphereGeometry(0.018 * k, 8, 6), new THREE.MeshBasicMaterial({color: new THREE.Color('#ff3b2f')}));
  dot.position.set(0.05 * k, 0.035 * k, 0);
  inner.add(body, ant, dot);
  g.add(inner);
  const td = s.dropAt !== undefined ? keyTime({at: s.dropAt}, dur, 1e9) : 1e9;
  return {group: g, points: {tag: [0, 0.05, 0]}, update: (t) => {
    const d = Math.max(0, t - td);
    inner.position.set(-0.4 * d, -0.9 * d - 0.6 * d * d, 0.15 * d);
    inner.rotation.set(d * 2.1, d * 1.3, d * 2.7);
    (dot.material as THREE.MeshBasicMaterial).color.setHex(Math.floor(t * 2) % 2 ? 0xff3b2f : 0x5a1a16);
  }};
};

/** Bubbles rising from a point (air forced out through a blowhole) between `at` and `out`. */
const bubbles = (s: PropSpec, _env: Env, dur: number): Prop => {
  const g = new THREE.Group();
  const n = s.n ?? 160;
  const pos = new Float32Array(n * 3);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const mat = new THREE.PointsMaterial({color: 0xeaf8ff, size: (s.size ?? 0.07) * 1.6, transparent: true, opacity: 0.85, depthWrite: false, map: softDot()});
  const pts = new THREE.Points(geo, mat);
  pts.frustumCulled = false;
  g.add(pts);
  const t0 = keyTime(s, dur, 0);
  const t1 = s.out !== undefined ? keyTime({at: s.out}, dur, dur) : dur;
  return {group: g, points: {}, update: (t) => {
    for (let i = 0; i < n; i++) {
      const born = t0 + rnd(i * 1.9) * Math.max(0.1, t1 - t0);
      const age = t - born;
      if (age < 0 || age > 3) { pos[i * 3 + 1] = -999; continue; }
      const w = 0.08 + 0.12 * rnd(i * 3.3);
      pos[i * 3] = Math.sin(age * 6 + i) * w + (rnd(i * 5.1) - 0.5) * 0.12;
      pos[i * 3 + 1] = age * (0.9 + 0.6 * rnd(i * 2.2));
      pos[i * 3 + 2] = Math.cos(age * 5 + i) * w + (rnd(i * 6.7) - 0.5) * 0.12;
    }
    geo.attributes.position.needsUpdate = true;
  }};
};

/** A museum plinth: a pale block with a dark top and a small brass label on its front. */
const plinth = (s: PropSpec): Prop => {
  const g = new THREE.Group();
  const w = s.width ?? 1.2, h = s.height ?? 1.0, d = s.depth ?? 0.8;
  const block = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), std(s.color ?? '#d9d2c3', 0.85));
  block.position.y = h / 2;
  const top = new THREE.Mesh(new THREE.BoxGeometry(w * 1.04, 0.05, d * 1.04), std('#2a2420', 0.6));
  top.position.y = h + 0.025;
  const label = new THREE.Mesh(new THREE.BoxGeometry(w * 0.35, 0.12, 0.01), std('#b08d3c', 0.3, {metalness: 0.8}));
  label.position.set(0, h * 0.82, d / 2 + 0.006);
  g.add(block, top, label);
  return {group: g, points: {top: [0, h + 0.05, 0], label: [0, h * 0.82, d / 2]}, update: () => undefined};
};

/** A stretch of DNA: the twisted ladder, turning slowly. `marks` (rung numbers) light up at `markAt`; the rung at
 * `gap` fades away at `gapAt` (a letter missing from the code). */
const dna = (s: PropSpec, _env: Env, dur: number): Prop => {
  const g = new THREE.Group();
  const n = s.n ?? 24;
  const step = 0.34, r = 1.0, turn = 0.62;
  const ballGeo = new THREE.SphereGeometry(0.12, 12, 10);
  const back = std('#cfe6f2', 0.3, {emissive: new THREE.Color('#1c4a62'), emissiveIntensity: 0.6});
  const pal = ['#2d6fb0', '#e8452c', '#3f8f4f', '#f2c21c'];
  const rungs: {mesh: THREE.Mesh; mat: THREE.MeshStandardMaterial; base: THREE.Color}[] = [];
  const marks: number[] = s.marks ?? [];
  // the two backbones: smooth tubes winding round each other
  for (const sign of [1, -1]) {
    const pts: THREE.Vector3[] = [];
    for (let k = 0; k <= (n - 1) * 6; k++) {
      const i = k / 6;
      const a = i * turn;
      pts.push(new THREE.Vector3((i - (n - 1) / 2) * step, sign * Math.cos(a) * r, sign * Math.sin(a) * r));
    }
    g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), (n - 1) * 12, 0.07, 10, false), back));
  }
  for (let i = 0; i < n; i++) {
    const a = i * turn;
    const x = (i - (n - 1) / 2) * step;
    const p1 = new THREE.Vector3(x, Math.cos(a) * r, Math.sin(a) * r);
    const p2 = new THREE.Vector3(x, -Math.cos(a) * r, -Math.sin(a) * r);
    for (const p of [p1, p2]) { const b = new THREE.Mesh(ballGeo, back); b.position.copy(p); g.add(b); }
    const base = new THREE.Color(pal[Math.floor(rnd(i * 4.7) * 4)]);
    const mat = std('#ffffff', 0.4, {color: base.clone(), emissive: base.clone(), emissiveIntensity: 0.25});
    const rung = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 2 * r, 8), mat);
    rung.position.set(x, 0, 0);
    rung.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), p1.clone().sub(p2).normalize());
    g.add(rung);
    rungs.push({mesh: rung, mat, base});
  }
  const tm = s.markAt !== undefined ? keyTime({at: s.markAt}, dur, 0) : 1e9;
  const tg = s.gapAt !== undefined ? keyTime({at: s.gapAt}, dur, 0) : 1e9;
  const hot = new THREE.Color('#FDE302');
  return {group: g, points: {mid: [0, 0, 0], left: [-(n - 1) / 2 * step, 0, 0]}, update: (t) => {
    g.rotation.x = t * (s.spin ?? 0.35);
    rungs.forEach((rg, i) => {
      if (marks.includes(i)) {
        const k = ramp(t, tm + marks.indexOf(i) * 0.18, 0.4, 'out');
        rg.mat.color.copy(rg.base).lerp(hot, k);
        rg.mat.emissive.copy(rg.base).lerp(hot, k);
        rg.mat.emissiveIntensity = 0.25 + 1.2 * k * (0.75 + 0.25 * Math.sin(t * 5));
        rg.mesh.scale.set(1 + 0.6 * k, 1, 1 + 0.6 * k);
      }
      if (i === s.gap) { const k = ramp(t, tg, 0.6, 'inOut'); rg.mesh.visible = k < 0.98; rg.mesh.scale.setScalar(1 - k); }
    });
  }};
};

/** Marsh grass: clumps of tall thin blades standing in shallow water, swaying a little, and with `bank: [rx, rz, h]` a
 *  low mud bank at the prop's origin to stand on. Clumps are scattered over `x: [from, to]`, `z: [from, to]`. */
const reeds = (s: PropSpec): Prop => {
  const g = new THREE.Group();
  const [x0, x1] = (s.x as [number, number]) ?? [-12, 12];
  const [z0, z1] = (s.z as [number, number]) ?? [-12, -2];
  const n = s.n ?? 60;
  const H = s.height ?? 1.5;
  const per = 11;
  const blade = new THREE.ConeGeometry(0.022, 1, 3, 1, true);
  blade.translate(0, 0.5, 0);
  const uTime = {value: 0};
  const mat = new THREE.MeshStandardMaterial({roughness: 0.9, side: THREE.DoubleSide});
  mat.onBeforeCompile = (sh) => {        // the tips sway in the wind, the base stays put
    sh.uniforms.uTime = uTime;
    sh.vertexShader = 'uniform float uTime;\n' + sh.vertexShader.replace('#include <begin_vertex>',
      `#include <begin_vertex>
       vec4 wp = instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0);
       float sway = sin(uTime * 1.3 + wp.x * 0.7 + wp.z * 0.5) * 0.06 + sin(uTime * 2.3 + wp.x * 1.9) * 0.025;
       transformed.x += sway * position.y * position.y;`);
  };
  const mesh = new THREE.InstancedMesh(blade, mat, n * per);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), sc = new THREE.Vector3(), pp = new THREE.Vector3();
  const colA = new THREE.Color(s.color ?? '#9a9356'), colB = new THREE.Color('#5d6834'), cc = new THREE.Color();
  let k = 0;
  for (let i = 0; i < n; i++) {
    const cx = x0 + (x1 - x0) * rnd(i * 2 + 1), cz = z0 + (z1 - z0) * rnd(i * 2 + 2);
    for (let j = 0; j < per; j++) {
      const a = rnd(i * 31 + j * 7 + 3) * Math.PI * 2, r = 0.22 * rnd(i * 17 + j * 5 + 9);
      pp.set(cx + Math.cos(a) * r, s.y ?? -0.15, cz + Math.sin(a) * r);
      e.set((rnd(i * 7 + j * 11 + 1) - 0.5) * 0.4, a, (rnd(i * 5 + j * 13 + 2) - 0.5) * 0.4);
      q.setFromEuler(e);
      sc.set(1 + rnd(i * 3 + j * 19) * 0.8, H * (0.5 + 0.65 * rnd(i * 13 + j * 3 + 5)), 1);
      m.compose(pp, q, sc);
      mesh.setMatrixAt(k, m);
      cc.lerpColors(colA, colB, rnd(i * 3 + j * 23 + 4));
      mesh.setColorAt(k, cc);
      k++;
    }
  }
  g.add(mesh);
  if (s.bank) {
    const [rx, rz, bh] = s.bank as [number, number, number];
    const geo = new THREE.SphereGeometry(1, 48, 12, 0, Math.PI * 2, 0, Math.PI / 2);
    const bp = geo.attributes.position;
    for (let i = 0; i < bp.count; i++) {
      const x = bp.getX(i), z = bp.getZ(i);
      const wob = 1 + 0.12 * Math.sin(Math.atan2(z, x) * 3 + 1.1) + 0.07 * Math.sin(Math.atan2(z, x) * 7);
      bp.setXYZ(i, x * rx * wob, Math.pow(Math.max(0, bp.getY(i)), 0.45) * bh - 0.25, z * rz * wob);
    }
    geo.computeVertexNormals();
    g.add(new THREE.Mesh(geo, new THREE.MeshStandardMaterial({color: new THREE.Color(s.mud ?? '#4f4130'), roughness: 1})));
  }
  return {group: g, points: {top: [0, (s.bank as number[] | undefined)?.[2] ?? 0, 0]}, update: (t) => { uTime.value = t; }};
};

export const buildProp = (s: PropSpec, env: Env, dur: number): Prop => {
  const p = s.kind === 'boat' ? boat(s) : s.kind === 'island' ? island(s, env) : s.kind === 'net' ? net(s, env) : s.kind === 'denticles' ? denticles(s)
    : s.kind === 'teeth' ? teeth(s, env, dur) : s.kind === 'longline' ? longline(s) : s.kind === 'person' ? person(s, env, dur)
    : s.kind === 'crowd' ? crowd(s, env, dur) : s.kind === 'hook' ? hook(s, env) : s.kind === 'seine' ? seine(s, env)
    : s.kind === 'hydrophones' ? hydrophones(s) : s.kind === 'clicks' ? clicks(s, env, dur) : s.kind === 'tag' ? tag(s, env, dur)
    : s.kind === 'bubbles' ? bubbles(s, env, dur) : s.kind === 'plinth' ? plinth(s) : s.kind === 'dna' ? dna(s, env, dur)
    : s.kind === 'reeds' ? reeds(s) : s.kind === 'whaleship' ? whaleship(s, env, dur) : s.kind === 'whaleboat' ? whaleboat(s, env, dur)
    : s.kind === 'camrig' ? camrig(s, env, dur) : s.kind === 'book' ? book(s, env, dur) : s.kind === 'blow' ? blow(s, env, dur) : spray(s, env, dur);
  if (s.pos) p.group.position.set(s.pos[0], s.pos[1], s.pos[2]);
  if (s.heading) p.group.rotation.y = s.heading * DEG;
  if (s.tilt) p.group.rotation.x = s.tilt * DEG;
  if (s.scale) p.group.scale.setScalar(s.scale);
  return p;
};
