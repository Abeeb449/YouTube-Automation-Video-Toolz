/**
 * Ships and boats of the whaling age for the live 3D stage, built from simple shapes like the other props:
 *   whaleship  a three-masted whaleship of about 1820 (the Essex: 27 m on deck): a black hull with a painted band,
 *              three masts with square sails, a bowsprit with jibs, rigging, whaleboats hanging from davits, the
 *              brick tryworks on deck. It can be struck (a jolt and a shudder), stove in at the bow, settle bow
 *              first, turn, and capsize, each on a word of the narration.
 *   whaleboat  an open whaleboat (8.5 m, pointed at both ends) with its crew of six: five pull the oars, the officer
 *              steers with a long oar at the stern. It rows along a path, its harpooner can throw and the line can
 *              be cut, a blow can smash a hole in it, a man can bail; under sail with its stores for a long voyage.
 *   camrig     a camera on a line in the deep sea, its flash firing, with a bait hanging below it.
 *   book       a closed book with its title on the cover.
 * Each moves by a formula of time; the times are seconds (the narrator's words are turned into seconds beforehand).
 */
import * as THREE from 'three';
import {keyTime, ramp, rnd, V3} from './math';
import type {Env} from './world';
import {softDot} from './props';
import type {Prop, PropSpec} from './props';

const DEG = Math.PI / 180;
const std = (color: string, rough = 0.7, extra: Partial<THREE.MeshStandardMaterialParameters> = {}) =>
  new THREE.MeshStandardMaterial({color: new THREE.Color(color), roughness: rough, ...extra});
const when = (v: number | undefined, dur: number, fallback = 1e9) => (v === undefined ? fallback : keyTime({at: v}, dur, fallback));

/* ------------------------------------------------------------------------------------------------ hulls */
type HullOpts = {L: number; B: number; sheer: (u: number) => number; beam: (u: number) => number; draft: (u: number) => number;
  colour: (y: number, side: number, u: number) => THREE.Color; stations?: number; transom?: boolean};

/** A hull lofted from cross-sections from the stern (u = 0) to the bow (u = 1): x along the length, y up from the
 * waterline, z across (port at -z). Each section runs from the port gunwale down round the bilge to the keel and up
 * to the starboard gunwale. */
const hullGeometry = (o: HullOpts): THREE.BufferGeometry => {
  const N = o.stations ?? 40;
  const prof: [number, number][] = [[1.0, 1.0], [1.02, 0.55], [1.0, 0.0], [0.93, -0.35], [0.75, -0.68], [0.45, -0.9], [0.12, -1.0]];
  const K = prof.length * 2;
  const pos: number[] = [];
  const col: number[] = [];
  const idx: number[] = [];
  for (let i = 0; i <= N; i++) {
    const u = i / N;
    const x = -o.L / 2 + o.L * u;
    const b = o.beam(u), h = o.sheer(u), d = o.draft(u);
    const sec: [number, number][] = [];
    for (const [w, v] of prof) sec.push([-w * b, v >= 0 ? v * h : v * d]);
    for (let k = prof.length - 1; k >= 0; k--) sec.push([prof[k][0] * b, prof[k][1] >= 0 ? prof[k][1] * h : prof[k][1] * d]);
    for (const [z, y] of sec) {
      pos.push(x, y, z);
      const c = o.colour(y, Math.sign(z), u);
      col.push(c.r, c.g, c.b);
    }
  }
  for (let i = 0; i < N; i++) for (let k = 0; k < K - 1; k++) {
    const a = i * K + k, b2 = i * K + k + 1, c = (i + 1) * K + k, d2 = (i + 1) * K + k + 1;
    idx.push(a, c, b2, b2, c, d2);
  }
  if (o.transom) {                         // close the square stern
    const c0 = pos.length / 3;
    pos.push(-o.L / 2, o.sheer(0) * 0.4, 0);
    const c = o.colour(1, 0, 0);
    col.push(c.r, c.g, c.b);
    for (let k = 0; k < K - 1; k++) idx.push(c0, k + 1, k);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
};

/** A flat deck inside the gunwales, at height y. */
const deckGeometry = (L: number, beam: (u: number) => number, y: number, inset = 0.92, from = 0.0, to = 1.0) => {
  const shape = new THREE.Shape();
  const n = 30;
  for (let i = 0; i <= n; i++) { const u = from + (to - from) * (i / n); const x = -L / 2 + L * u; i ? shape.lineTo(x, beam(u) * inset) : shape.moveTo(x, beam(u) * inset); }
  for (let i = n; i >= 0; i--) { const u = from + (to - from) * (i / n); shape.lineTo(-L / 2 + L * u, -beam(u) * inset); }
  const g = new THREE.ShapeGeometry(shape);
  g.rotateX(Math.PI / 2);                  // shape's y → -z… keep the deck level at height y
  g.translate(0, y, 0);
  return g;
};

/** A sail: a curved sheet from a top edge (width w0) down to a bottom edge (width w1), h tall, bellied toward +x. */
const sailGeometry = (w0: number, w1: number, h: number, belly: number, tri = false) => {
  const g = new THREE.PlaneGeometry(1, 1, 10, 8);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const a = p.getX(i) + 0.5, v = p.getY(i) + 0.5;           // across 0..1, up 0..1
    const w = tri ? w1 * (1 - v) : w1 + (w0 - w1) * v;
    const z = (a - 0.5) * w;
    const y = -h * (1 - v);
    const x = belly * Math.sin(Math.PI * a) * Math.sin(Math.PI * Math.min(1, v * 1.1 + 0.05)) * (tri ? 0.8 : 1);
    p.setXYZ(i, x, y, z);
  }
  g.computeVertexNormals();
  return g;
};

const lineSegments = (pairs: [V3, V3][], color = '#1c1814', opacity = 0.85) => {
  const pos: number[] = [];
  for (const [a, b] of pairs) pos.push(...a, ...b);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  return new THREE.LineSegments(g, new THREE.LineBasicMaterial({color: new THREE.Color(color), transparent: opacity < 1, opacity}));
};

const spar = (r0: number, r1: number, len: number, mat: THREE.Material) => new THREE.Mesh(new THREE.CylinderGeometry(r1, r0, len, 8), mat);

/* ------------------------------------------------------------------------------------------------ sailors */
const COATS = ['#3b4a5c', '#5a4636', '#2f3a2f', '#6b5a43', '#41372f', '#7a6a55', '#2d3440', '#5c4a3a'];
const SKINS = ['#c9a58a', '#8d5e43', '#e1bfa3', '#6b4532', '#b88b6c'];

type Sailor = {g: THREE.Group; body: THREE.Object3D; armL: THREE.Object3D; armR: THREE.Object3D; head: THREE.Object3D};

/** A seaman of 1820, simple and solid: trousers, a short jacket, a hat. pose: stand · sit (on a thwart) */
const sailor = (i: number, pose = 'stand', hat = true): Sailor => {
  const g = new THREE.Group();
  const coat = std(COATS[i % COATS.length], 0.85);
  const skin = std(SKINS[i % SKINS.length], 0.8);
  const trousers = std(i % 3 === 0 ? '#d8cfbd' : '#2b2a2c', 0.9);
  const sit = pose === 'sit';
  const legs = new THREE.Mesh(new THREE.CapsuleGeometry(0.11, sit ? 0.32 : 0.5, 4, 8), trousers);
  if (sit) { legs.rotation.z = Math.PI / 2; legs.position.set(0.22, 0.12, 0); } else legs.position.y = 0.37;
  const hips = sit ? 0.18 : 0.62;
  const body = new THREE.Group();
  body.position.y = hips;
  const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.16, 0.36, 4, 8), coat);
  torso.position.y = 0.3;
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.11, 12, 10), skin);
  head.position.y = 0.72;
  body.add(torso, head);
  if (hat) {
    const h = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.12, 0.1, 10), std(i % 2 ? '#1e1d1b' : '#4a3f33', 0.9));
    h.position.y = 0.83;
    const brim = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.02, 12), h.material as THREE.Material);
    brim.position.y = 0.78;
    body.add(h, brim);
  }
  const arm = (side: number) => {
    const a = new THREE.Group();
    const upper = new THREE.Mesh(new THREE.CapsuleGeometry(0.05, 0.48, 4, 6), coat);
    upper.position.y = -0.28;
    const hand = new THREE.Mesh(new THREE.SphereGeometry(0.055, 8, 6), skin);
    hand.position.y = -0.58;
    a.add(upper, hand);
    a.position.set(0, 0.52, side * 0.2);
    body.add(a);
    return a;
  };
  const armR = arm(1), armL = arm(-1);
  g.add(legs, body);
  return {g, body, armL, armR, head};
};

/* ------------------------------------------------------------------------------------------------ motion */
type Ev = {at?: number; d?: number; [k: string]: any};

/** A ship's or boat's place and attitude at time t: rocking on the swell, struck, turning, settling, capsizing. */
const motion = (s: PropSpec, dur: number, size: number) => {
  const sw = s.swell ?? 1;
  const hits: Ev[] = s.hits ?? [];
  const turns: Ev[] = s.turns ?? [];
  const path: {at?: number; u?: number; p: V3}[] | undefined = s.path;
  const keys = path?.map((k, i) => ({t: keyTime(k, dur, (i / Math.max(1, path.length - 1)) * dur), p: k.p})).sort((a, b) => a.t - b.t);
  const posAt = (t: number): THREE.Vector3 => {
    if (!keys?.length) return new THREE.Vector3(...((s.pos ?? [0, 0, 0]) as V3));
    if (t <= keys[0].t) return new THREE.Vector3(...keys[0].p);
    for (let i = 0; i < keys.length - 1; i++) {
      const a = keys[i], b = keys[i + 1];
      if (t <= b.t) {
        const f = (t - a.t) / Math.max(1e-6, b.t - a.t);
        const e = f * f * (3 - 2 * f);
        return new THREE.Vector3(...a.p).lerp(new THREE.Vector3(...b.p), keys.length > 2 ? f : e);
      }
    }
    return new THREE.Vector3(...keys[keys.length - 1].p);
  };
  const stopAt = hits.length ? Math.min(...hits.map((h) => keyTime(h, dur, 1e9))) : 1e9;
  return (t: number) => {
    const p = posAt(t);
    let heading = (s.heading ?? 0) * DEG;
    if (keys && keys.length > 1) {
      const a = posAt(Math.max(0, t - 0.4)), b = posAt(t + 0.4);
      if (a.distanceTo(b) > 0.02) heading = Math.atan2(-(b.z - a.z), b.x - a.x);
    }
    for (const tr of turns) heading += (tr.by ?? 0) * DEG * ramp(t, keyTime(tr, dur, 0), tr.d ?? 6, 'inOut');
    // under way: forward along the heading at `speed` m/s, until a blow stops her
    const sp = s.speed ?? 0;
    if (sp) {
      const run = Math.min(t, stopAt) + (t > stopAt ? (1 - Math.exp(-(t - stopAt) * 3)) / 3 : 0);
      p.x += Math.cos(heading) * sp * run;
      p.z -= Math.sin(heading) * sp * run;
    }
    let roll = Math.sin(t * 0.37 + size) * 0.022 * sw;
    let pitch = Math.sin(t * 0.45 + 1.3) * 0.012 * sw;
    p.y += Math.sin(t * 0.6 + size * 0.3) * 0.12 * sw * Math.min(1, 10 / size);
    for (const h of hits) {                // struck: thrown back, heeled, and a shudder that dies away
      const dt = t - keyTime(h, dur, 1e9);
      if (dt <= 0) continue;
      const pw = h.power ?? 1;
      const env = Math.exp(-dt * 1.3);
      p.x -= Math.cos(heading) * 0.5 * pw * (1 - Math.exp(-dt * 6));
      p.z += Math.sin(heading) * 0.5 * pw * (1 - Math.exp(-dt * 6));
      roll += pw * (0.05 * Math.exp(-dt * 0.9) * Math.sin(dt * 3.1) + 0.012 * env * Math.sin(dt * 37));
      pitch += pw * (0.02 * Math.exp(-dt * 1.2) * Math.sin(dt * 4.2) + 0.008 * env * Math.sin(dt * 29 + 1));
      p.y += pw * 0.08 * env * Math.sin(dt * 23);
    }
    if (s.sink) {                          // settling bow first
      const k = ramp(t, keyTime(s.sink, dur, 1e9), s.sink.d ?? 20, 'inOut');
      pitch -= (s.sink.pitch ?? 6) * DEG * k;
      p.y -= (s.sink.settle ?? 1.2) * k;
    }
    if (s.capsize) {                       // over on her side
      const k = ramp(t, keyTime(s.capsize, dur, 1e9), s.capsize.d ?? 8, 'inOut');
      roll += (s.capsize.side ?? 1) * (s.capsize.roll ?? 82) * DEG * k;
      p.y -= (s.capsize.settle ?? 2.2) * k;
    }
    return {p, heading, roll, pitch};
  };
};

const place = (g: THREE.Group, m: {p: THREE.Vector3; heading: number; roll: number; pitch: number}) => {
  g.rotation.order = 'YZX';
  g.position.copy(m.p);
  g.rotation.set(m.roll, m.heading, m.pitch);
};

/* ------------------------------------------------------------------------------------------------ whaleboat */
const boatHull = (L: number, B: number, outside: string, band: string) => {
  const beam = (u: number) => (B / 2) * Math.pow(Math.max(0, Math.sin(Math.PI * u)), 0.62);
  const sheer = (u: number) => 0.62 + 0.42 * Math.pow(Math.abs(u - 0.5) * 2, 2.4);
  const draft = (u: number) => 0.34 * Math.pow(Math.max(0, Math.sin(Math.PI * u)), 0.45) + 0.04;
  const out = new THREE.Color(outside), bnd = new THREE.Color(band), bottom = new THREE.Color('#3b3833');
  const geo = hullGeometry({L, B, sheer, beam, draft, stations: 28,
    colour: (y, _s, u) => (y < -0.02 ? bottom : y > sheer(u) - 0.12 ? bnd : out)});
  return {geo, beam, sheer};
};

export const whaleboat = (s: PropSpec, env: Env, dur: number): Prop => {
  const g = new THREE.Group();
  const L = s.length ?? 8.5;
  const B = s.beam ?? 1.9;
  const {geo, beam, sheer} = boatHull(L, B, s.color ?? '#e6e1d4', s.band ?? '#2f5873');
  g.add(new THREE.Mesh(geo, new THREE.MeshStandardMaterial({vertexColors: true, roughness: 0.6, side: THREE.DoubleSide})));
  const inside = new THREE.Mesh(deckGeometry(L, beam, 0.12, 0.86, 0.08, 0.92), std('#8b8274', 0.85, {side: THREE.DoubleSide}));
  g.add(inside);
  const wood = std('#9a8160', 0.8);
  const thwartX = [0.30, 0.15, 0.0, -0.15, -0.30].map((f) => f * L);
  for (const x of thwartX) {
    const u = (x + L / 2) / L;
    const th = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.05, beam(u) * 1.9), wood);
    th.position.set(x, 0.42, 0);
    g.add(th);
  }
  const points: Record<string, V3> = {bow: [L / 2, sheer(1) * 0.9, 0], stern: [-L / 2, sheer(0) * 0.9, 0], mid: [0, 0.6, 0]};
  const sail = !!s.sail;
  const crewN = Math.min(6, s.crew ?? 6);
  const rowing = s.rowing ?? (!sail && crewN > 0);
  const rate = s.stroke ?? 0.55;                // strokes a second
  const oarMat = std('#c9b48a', 0.7);
  const men: {sl: Sailor; oar?: THREE.Group; side: number; x: number; role: string}[] = [];
  const harpoonAt = when(s.throwAt, dur);
  const holeAt = when(s.holeAt, dur);
  for (let i = 0; i < crewN; i++) {
    const role = i === crewN - 1 ? 'officer' : i === 0 && s.harpoon ? 'harpooner' : s.bail && i === 2 ? 'bailer' : 'oar';
    const x = role === 'officer' ? -0.43 * L : thwartX[Math.min(i, 4)];
    const sl = sailor(i + (s.seed ?? 0), role === 'officer' || role === 'harpooner' ? 'stand' : 'sit');
    const side = i % 2 ? 1 : -1;
    sl.g.position.set(x - (role === 'oar' || role === 'bailer' ? 0.25 : 0), role === 'officer' || role === 'harpooner' ? 0.12 : 0.36, role === 'oar' ? -side * 0.18 : 0);
    sl.g.rotation.y = role === 'oar' || role === 'bailer' ? Math.PI : 0;     // oarsmen face the stern
    g.add(sl.g);
    let oar: THREE.Group | undefined;
    if (role === 'oar' && (rowing || s.oars)) {
      oar = new THREE.Group();
      const len = 4.2 + 0.4 * (i % 2);
      const shaft = spar(0.035, 0.03, len, oarMat);
      shaft.rotation.x = Math.PI / 2;
      shaft.position.z = len * 0.36;
      const blade = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.02, 0.9), oarMat);
      blade.position.z = len * 0.36 + len / 2 - 0.4;
      oar.add(shaft, blade);
      const u = (x + L / 2) / L;
      oar.position.set(x, sheer(u) + 0.02, side * beam(u));
      oar.scale.z = side;
      g.add(oar);
    }
    if (role === 'harpooner') points.harpooner = [x, 1.9, 0];
    if (role === 'officer') {
      points.officer = [x, 1.9, 0];
      const steer = new THREE.Group();
      const sh = spar(0.04, 0.035, 6.0, oarMat);
      sh.rotation.z = Math.PI / 2;
      sh.position.x = -2.4;
      steer.add(sh);
      steer.position.set(-L / 2 + 0.3, sheer(0) + 0.1, 0);
      steer.rotation.z = 0.24;                  // trailing back and down into the water
      g.add(steer);
    }
    men.push({sl, oar, side, x, role});
  }
  // the harpoon and its line
  let harpoon: THREE.Group | undefined;
  let line: THREE.Line | undefined;
  const target = new THREE.Vector3(...((s.target ?? [L / 2 + 8, 0, 0]) as V3));
  if (s.harpoon) {
    harpoon = new THREE.Group();
    const iron = spar(0.03, 0.025, 2.6, std('#6d5a40', 0.6));
    iron.rotation.z = Math.PI / 2;
    const tip = new THREE.Mesh(new THREE.ConeGeometry(0.06, 0.3, 6), std('#55585c', 0.4, {metalness: 0.6}));
    tip.rotation.z = -Math.PI / 2;
    tip.position.x = 1.4;
    harpoon.add(iron, tip);
    g.add(harpoon);
    const lg = new THREE.BufferGeometry();
    lg.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, 0, 0, 0], 3));
    line = new THREE.Line(lg, new THREE.LineBasicMaterial({color: '#e8e0c8'}));
    line.frustumCulled = false;
    g.add(line);
  }
  // the hole a blow smashed in the side, and the jackets stuffed into it
  const hole = new THREE.Group();
  const holeX = s.holeX ?? 0.12 * L, holeSide = s.holeSide ?? -1;
  {
    const u = (holeX + L / 2) / L;
    const patch = new THREE.Mesh(new THREE.CircleGeometry(0.32, 9), std('#0d0b0a', 0.9, {side: THREE.DoubleSide}));
    patch.scale.set(1.5, 0.75, 1);
    patch.position.set(holeX, 0.12, holeSide * (beam(u) * 0.99 + 0.01));
    patch.rotation.y = holeSide > 0 ? 0 : Math.PI;
    hole.add(patch);
    for (let k = 0; k < 6; k++) {          // splintered planks bent outward
      const pl = new THREE.Mesh(new THREE.BoxGeometry(0.45 + 0.3 * rnd(k * 3.3), 0.06, 0.025), std('#d8d1bf', 0.8));
      pl.position.set(holeX + (rnd(k * 1.7) - 0.5) * 0.7, 0.1 + (rnd(k * 2.9) - 0.5) * 0.35, holeSide * (beam(u) + 0.06));
      pl.rotation.set(0, (rnd(k * 4.1) - 0.5) * 0.8, (rnd(k * 5.3) - 0.5) * 1.2);
      hole.add(pl);
    }
    points.hole = [holeX, 0.15, holeSide * beam(u)];
    hole.visible = false;
    g.add(hole);
  }
  const jacketsAt = when(s.jacketsAt, dur);
  const jackets = new THREE.Group();
  for (let k = 0; k < 4; k++) {
    const j = new THREE.Mesh(new THREE.SphereGeometry(0.16, 8, 6), std(COATS[(k * 3) % COATS.length], 0.95));
    const u = (holeX + L / 2) / L;
    j.position.set(holeX + (k - 1.5) * 0.18, 0.18 + 0.05 * (k % 2), holeSide * (beam(u) - 0.1));
    j.scale.set(1.2, 0.8, 0.7);
    jackets.add(j);
  }
  jackets.visible = false;
  g.add(jackets);
  // splash when the hole is smashed
  const splashN = 260;
  const spos = new Float32Array(splashN * 3);
  const sgeo = new THREE.BufferGeometry();
  sgeo.setAttribute('position', new THREE.BufferAttribute(spos, 3));
  const smat = new THREE.PointsMaterial({color: 0xffffff, size: 0.22, transparent: true, opacity: 0.9, depthWrite: false, map: softDot()});
  const splash = new THREE.Points(sgeo, smat);
  splash.frustumCulled = false;
  splash.visible = false;
  g.add(splash);
  // under sail: a short mast and a spritsail
  if (sail) {
    const mast = spar(0.07, 0.05, 5.0, wood);
    mast.position.set(0.22 * L, 2.7, 0);
    const cloth = new THREE.Mesh(sailGeometry(2.0, 3.0, 3.8, 0.45), std('#e3d9c0', 0.95, {side: THREE.DoubleSide}));
    cloth.position.set(0.22 * L - 0.1, 5.0, 0);
    cloth.rotation.y = -Math.PI / 2 + (s.sailAngle ?? 0.35);
    g.add(mast, cloth);
    points.sail = [0.22 * L, 4.2, 0];
  }
  // stores for a long voyage: casks of water, bags of bread, giant tortoises
  if (s.cargo) {
    const cask = std('#7a5a3a', 0.8);
    const bag = std('#cbb995', 0.95);
    const shell = std('#4a4436', 0.75);
    for (let k = 0; k < 3; k++) {
      const c = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.24, 0.55, 10), cask);
      c.rotation.x = Math.PI / 2;
      c.position.set(0.07 * L + k * 0.5 - 0.5, 0.36, (k - 1) * 0.42);
      g.add(c);
    }
    for (let k = 0; k < 4; k++) {
      const b = new THREE.Mesh(new THREE.SphereGeometry(0.26, 10, 8), bag);
      b.scale.set(1.2, 0.7, 0.9);
      b.position.set(-0.22 * L + (k % 2) * 0.55, 0.32, (k < 2 ? -0.35 : 0.35));
      g.add(b);
    }
    for (let k = 0; k < (s.tortoises === false ? 0 : 2); k++) {        // giant tortoises: a high domed shell, the head and legs drawn in
      const tg = new THREE.Group();
      const dome = new THREE.Mesh(new THREE.SphereGeometry(0.3, 14, 10, 0, Math.PI * 2, 0, Math.PI / 2), shell);
      dome.scale.set(1.15, 0.85, 1.0);
      const head = new THREE.Mesh(new THREE.SphereGeometry(0.075, 8, 6), std('#5b5446', 0.8));
      head.position.set(0.37, 0.06, 0);
      tg.add(dome, head);
      tg.position.set(0.22 * L - 0.55 * k, 0.16, (k ? 0.3 : -0.3));
      tg.rotation.y = k ? 2.4 : 0.6;
      g.add(tg);
    }
    points.cargo = [0.05 * L, 0.6, 0];
    points.tortoise = [0.22 * L, 0.45, -0.3];
  }
  const move = motion(s, dur, L);
  const onDeck = !!s.onDeck;
  return {group: g, points, update: (t) => {
    const m = move(t);
    if (onDeck) { m.roll = 0; m.pitch = 0; m.p.y = (s.pos ?? [0, 0, 0])[1]; }
    place(g, m);
    const ph = t * rate * Math.PI * 2;
    for (const man of men) {
      if (man.role === 'oar' && man.oar && rowing) {
        const k = ph + man.x * 0.05;
        man.oar.rotation.y = -man.side * 0.42 * Math.sin(k);                  // sweep
        man.oar.rotation.x = man.side * (0.1 + 0.13 * Math.cos(k));          // blade in the water on the pull
        man.sl.body.rotation.z = 0.32 * Math.sin(k);                          // lean back on the pull
        man.sl.armL.rotation.z = man.sl.armR.rotation.z = 1.3 + 0.35 * Math.sin(k);
      } else if (man.role === 'oar' && man.oar) {
        man.oar.rotation.y = -man.side * 0.9; man.oar.rotation.x = -man.side * 0.15;
      }
      if (man.role === 'bailer' && t > holeAt) {
        const k = Math.sin((t - holeAt) * 4.2);
        man.sl.body.rotation.z = 0.5 + 0.35 * k;
        // bent down: the arms reach to the bottom of the boat; upright: they swing forward to throw the water out
        man.sl.armR.rotation.z = man.sl.armL.rotation.z = 0.85 - 0.65 * k;
      }
      if (man.role === 'officer') man.sl.armR.rotation.x = -0.9;
      if (man.role === 'harpooner') {
        const raised = t < harpoonAt ? 1 : 1 - ramp(t, harpoonAt, 0.3, 'out');
        man.sl.armR.rotation.z = 2.6 * raised + 0.3;
        man.sl.body.rotation.z = -0.15 * raised + 0.35 * ramp(t, harpoonAt - 0.15, 0.25, 'out') * (1 - ramp(t, harpoonAt + 0.6, 0.6, 'soft'));
      }
    }
    if (harpoon && line) {
      const hand = new THREE.Vector3(...(points.harpooner as V3)).add(new THREE.Vector3(0.2, 0.1, 0.25));
      g.updateMatrixWorld(true);
      const tl = g.worldToLocal(target.clone());
      const f = t < harpoonAt ? 0 : ramp(t, harpoonAt, 0.55, 'out');
      const hp = hand.clone().lerp(tl, f);
      hp.y += Math.sin(Math.PI * f) * 1.5;
      harpoon.position.copy(hp);
      const dir = tl.clone().sub(hand).normalize();
      harpoon.rotation.set(0, Math.atan2(-dir.z, dir.x), Math.asin(Math.max(-1, Math.min(1, dir.y))) - 0.3 * (1 - f) + 0.6 * (1 - f) * 0);
      harpoon.visible = f < 0.995;
      const cut = when(s.cutAt, dur);
      const pa = line.geometry.attributes.position as THREE.BufferAttribute;
      const bow = new THREE.Vector3(...(points.bow as V3));
      pa.setXYZ(0, bow.x, bow.y, bow.z);
      pa.setXYZ(1, hp.x, hp.y, hp.z);
      pa.needsUpdate = true;
      line.visible = t > harpoonAt && t < cut;
    }
    hole.visible = t > holeAt;
    jackets.visible = t > jacketsAt;
    const dt = t - holeAt;
    splash.visible = dt > 0 && dt < 2.6;
    if (splash.visible) {
      const hp = points.hole as V3;
      for (let i = 0; i < splashN; i++) {
        const d = Math.max(0, dt - rnd(i * 6.1) * 0.2);
        const a = rnd(i * 1.3) * 6.28;
        spos[i * 3] = hp[0] + Math.cos(a) * (1 + 3 * rnd(i * 2.2)) * d;
        spos[i * 3 + 1] = Math.max(-0.1, hp[1] + (3 + 6 * rnd(i * 3.7)) * d - 4.9 * d * d);
        spos[i * 3 + 2] = hp[2] + holeSide * (0.5 + 2.5 * rnd(i * 4.4)) * d + Math.sin(a) * 0.6 * d;
      }
      sgeo.attributes.position.needsUpdate = true;
      smat.opacity = 0.9 * (1 - ramp(t, holeAt + 1.2, 1.3, 'soft'));
    }
  }};
};

/* ------------------------------------------------------------------------------------------------ whaleship */
export const whaleship = (s: PropSpec, env: Env, dur: number): Prop => {
  const g = new THREE.Group();
  const L = s.length ?? 27;
  const B = s.beam ?? 7.4;
  const beam = (u: number) => {
    const f = u < 0.62 ? 0.8 + 0.2 * Math.sin((Math.PI / 2) * Math.min(1, u / 0.45)) : Math.pow(Math.max(0, 1 - Math.pow((u - 0.62) / 0.38, 2.0)), 0.55);
    return (B / 2) * f;
  };
  const sheer = (u: number) => 2.3 + 0.9 * Math.pow(Math.max(0, u - 0.55) / 0.45, 2) + 0.35 * Math.pow(Math.max(0, 0.25 - u) / 0.25, 2);
  const draft = (u: number) => 3.3 - 1.4 * Math.pow(Math.max(0, u - 0.82) / 0.18, 1.6);
  const black = new THREE.Color('#141414'), band = new THREE.Color('#d9d2bd'), copper = new THREE.Color('#7b4f33');
  const hull = new THREE.Mesh(hullGeometry({L, B, sheer, beam, draft, stations: 48, transom: true,
    colour: (y, _s, u) => (y < -0.05 ? copper : (y > sheer(u) - 1.05 && y < sheer(u) - 0.55 && u > 0.05 && u < 0.93) ? band : black)}),
  new THREE.MeshStandardMaterial({vertexColors: true, roughness: 0.55, side: THREE.DoubleSide}));
  g.add(hull);
  // false gunports painted on the band
  const portM = std('#121212', 0.6);
  for (let k = 0; k < 9; k++) for (const sd of [-1, 1]) {
    const u = 0.1 + k * 0.09;
    const p = new THREE.Mesh(new THREE.PlaneGeometry(0.55, 0.38), portM);
    p.position.set(-L / 2 + L * u, sheer(u) - 0.8, sd * (beam(u) * 1.02 + 0.03));
    p.rotation.y = sd > 0 ? 0 : Math.PI;
    g.add(p);
  }
  const deckY = (u: number) => sheer(u) - 0.95;
  const deck = new THREE.Mesh(deckGeometry(L, beam, deckY(0.5), 0.94, 0.01, 0.97), std('#a7885f', 0.85, {side: THREE.DoubleSide}));
  g.add(deck);
  const wood = std('#6b5238', 0.75);
  const sparM = std('#3d2f22', 0.7);
  const D = deckY(0.5);
  // masts: fore, main, mizzen
  const masts = [{x: 0.30 * L, H: 24, w: 1.0}, {x: 0.04 * L, H: 27, w: 1.08}, {x: -0.25 * L, H: 20, w: 0.72}];
  const sailM = std('#ece3cb', 0.95, {side: THREE.DoubleSide});
  const furlM = std('#d9cfb4', 0.95);
  const rig: [V3, V3][] = [];
  const sails = s.sails ?? 'full';               // full · top (topsails only) · furled · none
  const brace = (s.brace ?? 32) * DEG;          // the yards turned this far to catch the wind
  masts.forEach((m, mi) => {
    const mast = spar(0.36, 0.11, m.H, sparM);
    mast.position.set(m.x, D + m.H / 2, 0);
    g.add(mast);
    for (const f of [0.42, 0.7]) {               // the tops: small platforms on the mast
      const top = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.12, 2.2 * m.w), wood);
      top.position.set(m.x, D + m.H * f, 0);
      g.add(top);
    }
    const yards = mi === 2 ? [0.5, 0.72, 0.88] : [0.33, 0.57, 0.78, 0.92];
    const widths = yards.map((f) => (17 - 13 * Math.pow(f, 1.4)) * m.w);
    const braced = new THREE.Group();          // the yards turned to the wind about the mast
    braced.position.x = m.x;
    braced.rotation.y = brace;
    g.add(braced);
    const bx = (dx: number, z: number): [number, number] => [m.x + dx * Math.cos(brace) + z * Math.sin(brace), -dx * Math.sin(brace) + z * Math.cos(brace)];
    yards.forEach((f, yi) => {
      const y = D + m.H * f;
      const yard = spar(0.16, 0.16, widths[yi], sparM);
      yard.rotation.x = Math.PI / 2;
      yard.position.set(0.4, y, 0);
      braced.add(yard);
      const below = yi === 0 ? (mi === 2 ? null : D + 2.6) : D + m.H * yards[yi - 1] + 0.3;
      const isTop = yi === 1 || yi === 2;
      const set = sails === 'full' || (sails === 'top' && isTop);
      if (below !== null && set && !(mi === 2 && yi === 0)) {
        const h = y - below - 0.2;
        const w1 = yi === 0 ? widths[0] * 0.92 : widths[yi - 1] * 0.96;
        const sail = new THREE.Mesh(sailGeometry(widths[yi] * 0.96, w1, h, 0.8 + h * 0.12), sailM);
        sail.position.set(0.6, y - 0.15, 0);
        braced.add(sail);
      } else if (below !== null && (sails === 'furled' || sails === 'top') && widths[yi] > 3) {
        const furl = spar(0.24, 0.24, widths[yi] * 0.9, furlM);
        furl.rotation.x = Math.PI / 2;
        furl.position.set(0.55, y - 0.18, 0);
        braced.add(furl);
      }
      for (const sd of [-1, 1]) { const [lx, lz] = bx(0.4, sd * widths[yi] / 2); rig.push([[lx, y, lz], [m.x, y + m.H * 0.08, 0]]); }      // lifts
    });
    // shrouds down to the chains on each side, and a stay forward
    for (const sd of [-1, 1]) for (let k = 0; k < 4; k++) {
      const cx = m.x - 1.0 + k * 0.6;
      const u = (cx + L / 2) / L;
      rig.push([[m.x, D + m.H * 0.42, 0], [cx, sheer(u), sd * beam(u)]]);
      if (k < 3) rig.push([[m.x, D + m.H * 0.7, 0], [m.x - 0.4 + k * 0.4, D + m.H * 0.42, sd * 1.1 * m.w]]);
    }
    for (const sd of [-1, 1]) {                  // backstays from the masthead to the side further aft
      const cx = m.x - 3.5;
      const u = (cx + L / 2) / L;
      rig.push([[m.x, D + m.H * 0.95, 0], [cx, sheer(u), sd * beam(u)]]);
    }
  });
  // bowsprit and jib boom, the stays to them, the jibs
  const bowX = L / 2, bowY = sheer(1);
  const bs = spar(0.28, 0.1, 11, sparM);
  bs.rotation.z = -Math.PI / 2 + 0.3;
  bs.position.set(bowX + 5.2 * Math.cos(0.3) - 0.8, bowY + 5.2 * Math.sin(0.3), 0);
  g.add(bs);
  const jibEnd: V3 = [bowX - 0.8 + 10.4 * Math.cos(0.3), bowY + 10.4 * Math.sin(0.3), 0];
  const fore = masts[0];
  rig.push([[fore.x, D + fore.H * 0.72, 0], jibEnd], [[fore.x, D + fore.H * 0.95, 0], jibEnd], [[masts[1].x, D + masts[1].H * 0.7, 0], [fore.x, D + fore.H * 0.42, 0]],
           [[masts[2].x, D + masts[2].H * 0.7, 0], [masts[1].x, D + masts[1].H * 0.42, 0]], [jibEnd, [bowX, 0.4, 0]]);
  if (sails === 'full') {
    for (const [f, inset] of [[0.72, 0], [0.92, 3.2]] as [number, number][]) {
      const top: V3 = [fore.x, D + fore.H * f, 0];
      const foot: V3 = [jibEnd[0] - inset * 0.8, jibEnd[1] - inset * 0.25, 0];
      const tack: V3 = [fore.x + 2.2, D + 2.0 + inset * 0.5, 0];
      const geo = new THREE.BufferGeometry();
      const pts: number[] = [];
      const n = 6;
      for (let i = 0; i < n; i++) for (let j = 0; j < n - i; j++) {
        const P = (a: number, b: number) => {
          const c = 1 - a - b;
          const bul = 0.9 * a * b * c * 9;
          return [top[0] * c + foot[0] * a + tack[0] * b, top[1] * c + foot[1] * a + tack[1] * b, bul];
        };
        const a0 = i / n, b0 = j / n, d = 1 / n;
        pts.push(...P(a0, b0), ...P(a0 + d, b0), ...P(a0, b0 + d));
        if (j < n - i - 1) pts.push(...P(a0 + d, b0), ...P(a0 + d, b0 + d), ...P(a0, b0 + d));
      }
      geo.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
      geo.computeVertexNormals();
      g.add(new THREE.Mesh(geo, sailM));
    }
  }
  g.add(lineSegments(rig));
  // the tryworks: the brick ovens where blubber was boiled into oil
  const tw = new THREE.Mesh(new THREE.BoxGeometry(2.6, 1.3, 2.4), std('#8a3d2b', 0.9));
  tw.position.set(0.18 * L, D + 0.65, 0);
  g.add(tw);
  for (const sd of [-1, 1]) {
    const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.42, 0.5, 12), std('#1d1c1b', 0.5, {metalness: 0.4}));
    pot.position.set(0.18 * L, D + 1.45, sd * 0.6);
    g.add(pot);
  }
  // the wheel at the stern, and a helmsman (the boy at the helm)
  const wheel = new THREE.Mesh(new THREE.TorusGeometry(0.55, 0.05, 6, 16), wood);
  wheel.position.set(-0.41 * L, D + 1.2, 0);
  wheel.rotation.y = Math.PI / 2;
  g.add(wheel);
  const points: Record<string, V3> = {
    bow: [bowX, bowY, 0], stern: [-L / 2, sheer(0), 0], deck: [0, D + 1, 0], helm: [-0.41 * L, D + 1.6, 0], deckBoat: [-0.105 * L + 0.9, D + 0.7, 2.8],
    masthead: [masts[1].x, D + masts[1].H * 0.93, 0], lookout: [masts[1].x, D + masts[1].H * 0.93, 0], foremast: [fore.x, D + fore.H * 0.5, 0],
    mainmast: [masts[1].x, D + 6, 0], tryworks: [0.18 * L, D + 1.4, 0], jib: [jibEnd[0], jibEnd[1], 0],
    impact: [0.36 * L, -0.4, (s.impactSide ?? 1) * beam(0.86)], forechains: [fore.x, sheer(0.8), (s.impactSide ?? 1) * beam(0.8)],
    waterline: [0, 0, (s.impactSide ?? 1) * beam(0.5)], pumps: [masts[1].x - 1.2, D + 1.0, 0], keel: [0, -3.2, 0],
  };
  const crew: Sailor[] = [];
  const nCrew = s.crew ?? 8;
  for (let i = 0; i < nCrew; i++) {
    const sl = sailor(i + 3, 'stand');
    const u = 0.15 + 0.7 * rnd(i * 2.3 + 0.4);
    sl.g.position.set(-L / 2 + L * u, deckY(u), (rnd(i * 4.7) - 0.5) * beam(u) * 1.3);
    sl.g.rotation.y = rnd(i * 6.1) * 6.28;
    g.add(sl.g);
    crew.push(sl);
  }
  const helmsman = sailor(1, 'stand');
  helmsman.g.position.set(-0.41 * L - 0.6, D, 0);
  g.add(helmsman.g);
  if (s.lookout ?? true) {                      // the lookout in the hoops at the main masthead
    const lk = sailor(7, 'stand');
    lk.g.position.set(masts[1].x + 0.35, D + masts[1].H * 0.9, 0);
    lk.g.rotation.y = s.lookoutFace ?? 0;
    lk.armR.rotation.z = 2.4;
    g.add(lk.g);
  }
  // the stove boat hauled up on deck, canvas nailed over its hole from `patchAt`
  let patch: THREE.Mesh | undefined;
  if (s.deckBoat) {
    const db = boatHull(8.0, 1.8, '#e6e1d4', '#2f5873');
    const grp = new THREE.Group();
    grp.add(new THREE.Mesh(db.geo, new THREE.MeshStandardMaterial({vertexColors: true, roughness: 0.6, side: THREE.DoubleSide})));
    grp.position.set(-0.105 * L, D + 0.45, 1.9);      // between the main and mizzen masts, to starboard
    grp.rotation.set(0, 0.08, 0.06);
    const hole = new THREE.Mesh(new THREE.CircleGeometry(0.3, 9), std('#0d0b0a', 0.9, {side: THREE.DoubleSide}));
    hole.scale.set(1.5, 0.75, 1);
    hole.position.set(0.9, 0.12, db.beam(0.6) + 0.02);
    grp.add(hole);
    patch = new THREE.Mesh(new THREE.PlaneGeometry(1.3, 0.75), std('#d9cfb1', 0.95, {side: THREE.DoubleSide}));
    patch.position.set(0.9, 0.14, db.beam(0.6) + 0.05);
    patch.visible = false;
    grp.add(patch);
    g.add(grp);
    for (let k = 0; k < 3; k++) {               // men at work round it
      const sl = sailor(k + 20, 'stand');
      sl.g.position.set(-0.105 * L + 0.9 + (k - 1) * 0.8, D, 1.9 - db.beam(0.6) - 0.6);
      sl.g.rotation.y = -Math.PI / 2;
      sl.body.rotation.z = 0.45;
      g.add(sl.g);
      crew.push(sl);
    }
  }
  const patchAt = when(s.patchAt, dur);
  const pumpers: Sailor[] = [];
  if (s.pumps) for (let k = 0; k < 4; k++) {
    const sl = sailor(k + 11, 'stand');
    sl.g.position.set(masts[1].x - 1.2 + (k % 2) * 0.9, D, k < 2 ? -0.8 : 0.8);
    sl.g.rotation.y = k < 2 ? 0 : Math.PI;
    g.add(sl.g);
    pumpers.push(sl);
  }
  // whaleboats hanging from davits: three to larboard (port), one to starboard aft
  const davitBoats: {grp: THREE.Group; y0: number; delay: number}[] = [];
  const nb = s.boats ?? 3;
  const slots = [[0.62, -1], [0.38, -1], [0.14, -1], [0.16, 1]] as [number, number][];
  const bh = boatHull(8.0, 1.8, '#e6e1d4', '#2f5873');
  const lowerAt = when(s.lowerAt, dur);
  // the three boats go down one after another (1.2 s apart, 3 s each); in a short shot the whole lowering is
  // quickened so the last boat is in the water at least 0.4 s before the cut
  const lowerK = Math.min(1, Math.max(0.3, (dur - 0.4 - lowerAt) / 5.4));
  for (let k = 0; k < Math.min(4, nb); k++) {
    const [u, sd] = slots[k];
    const grp = new THREE.Group();
    const bm = new THREE.Mesh(bh.geo, new THREE.MeshStandardMaterial({vertexColors: true, roughness: 0.6, side: THREE.DoubleSide}));
    grp.add(bm);
    const y0 = sheer(u) + 0.3;
    grp.position.set(-L / 2 + L * u, y0, sd * (beam(u) + 1.1));
    g.add(grp);
    for (const dx of [-3.0, 3.0]) {
      const dv = spar(0.08, 0.06, 2.6, wood);
      dv.position.set(-L / 2 + L * u + dx, sheer(u) + 1.1, sd * (beam(u) + 0.5));
      dv.rotation.x = sd * 0.5;
      g.add(dv);
    }
    davitBoats.push({grp, y0, delay: k < 3 ? k * 1.2 * lowerK : 99});
  }
  // the bow stove in: a black hole at the waterline, planks splintered outward
  const stove = new THREE.Group();
  {
    const sd = s.impactSide ?? 1;
    const u = 0.9;
    const patch = new THREE.Mesh(new THREE.CircleGeometry(1.0, 10), std('#050505', 0.9, {side: THREE.DoubleSide}));
    patch.scale.set(1.6, 0.9, 1);
    patch.position.set(-L / 2 + L * u, -0.3, sd * (beam(u) + 0.05));
    patch.rotation.y = sd > 0 ? 0.35 : Math.PI - 0.35;
    stove.add(patch);
    for (let k = 0; k < 10; k++) {
      const pl = new THREE.Mesh(new THREE.BoxGeometry(1.4 + rnd(k * 2.1), 0.22, 0.08), std(k % 3 ? '#1c1a18' : '#7b4f33', 0.8));
      pl.position.set(-L / 2 + L * u + (rnd(k * 1.1) - 0.5) * 1.8, -0.3 + (rnd(k * 3.1) - 0.5) * 1.4, sd * (beam(u) + 0.2));
      pl.rotation.set((rnd(k * 5.5) - 0.5) * 0.6, (rnd(k * 4.4) - 0.5) * 0.9, (rnd(k * 6.6) - 0.5) * 1.4);
      stove.add(pl);
    }
    stove.visible = false;
    g.add(stove);
  }
  const stoveAt = when(s.stoveAt, dur);
  const move = motion(s, dur, L);
  // foam where the hull meets the water
  const foamM = new THREE.MeshBasicMaterial({color: '#ffffff', transparent: true, opacity: 0.35, depthWrite: false});
  const foam = new THREE.Mesh(new THREE.RingGeometry(1, 1.25, 48), foamM);
  foam.rotation.x = -Math.PI / 2;
  foam.scale.set(L * 0.52, B * 0.62, 1);
  foam.position.y = 0.05;
  if (env.scene && (s.foam ?? true)) env.scene.add(foam);
  return {group: g, points, update: (t) => {
    const m = move(t);
    place(g, m);
    foam.position.set(m.p.x, 0.06, m.p.z);
    foam.rotation.z = m.heading;
    foam.visible = g.visible && m.p.y > -2 && Math.abs(m.roll) < 0.8;
    foamM.opacity = 0.25 + 0.1 * Math.sin(t * 1.3);
    stove.visible = t > stoveAt;
    if (patch) patch.visible = t > patchAt;
    for (const b of davitBoats) {
      const k = ramp(t, lowerAt + b.delay, 3.0 * lowerK, 'inOut');
      b.grp.position.y = b.y0 - (b.y0 - 0.25) * k;
    }
    pumpers.forEach((p, i) => {
      const k = Math.sin(t * 3.2 + (i % 2) * Math.PI);
      p.body.rotation.z = 0.35 + 0.3 * k;
      p.armL.rotation.z = p.armR.rotation.z = 1.2 + 0.5 * k;
    });
    crew.forEach((c, i) => { c.head.rotation.y = Math.sin(t * 0.4 + i) * 0.4; });
  }};
};

/* ------------------------------------------------------------------------------------------------ deep-sea camera */
/** A camera hanging on a line in the deep sea (the 2004 giant squid photographs: a camera and a bait on a line,
 * 900 m down), its flash firing every `every` seconds; the bait hangs `drop` metres below it. */
export const camrig = (s: PropSpec, _env: Env, dur: number): Prop => {
  const g = new THREE.Group();
  const lineM = new THREE.MeshBasicMaterial({color: '#cfd8dc', transparent: true, opacity: 0.55});
  const up = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 60, 4), lineM);
  up.position.y = 30;
  const drop = s.drop ?? 4;
  const down = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, drop, 4), lineM);
  down.position.y = -drop / 2;
  const house = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.7, 14), std('#2b2f33', 0.4, {metalness: 0.5}));
  house.rotation.z = Math.PI / 2;
  house.position.set(0, 0.3, 0);
  const lens = new THREE.Mesh(new THREE.CircleGeometry(0.11, 14), std('#0a1418', 0.1, {metalness: 0.8}));
  lens.position.set(0.36, 0.3, 0);
  lens.rotation.y = Math.PI / 2;
  const flashM = new THREE.MeshStandardMaterial({color: '#eaf6ff', emissive: new THREE.Color('#eaf6ff'), emissiveIntensity: 0.2});
  const flash = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.2, 0.2), flashM);
  flash.position.set(0.25, 0.62, 0);
  const light = new THREE.PointLight('#dff2ff', 0, 40, 1.2);
  light.position.set(0.6, 0.6, 0);
  g.add(up, down, house, lens, flash, light);
  const every = s.every ?? 2.2;
  const t0 = when(s.firstAt, dur, 0.6);
  return {group: g, points: {camera: [0, 0.3, 0], bait: [0, -drop, 0], flash: [0.25, 0.62, 0]}, update: (t) => {
    const dt = t - t0;
    const k = dt < 0 ? 0 : Math.exp(-((dt % every) * 9));
    flashM.emissiveIntensity = 0.2 + 6 * k;
    light.intensity = (s.power ?? 600) * k;
    g.rotation.y = Math.sin(t * 0.3) * 0.15;
  }};
};

/* ------------------------------------------------------------------------------------------------ book */
/** A closed book standing or lying, its title, author and year printed on the cover. */
export const book = (s: PropSpec, _env: Env, _dur: number): Prop => {
  const g = new THREE.Group();
  const W = s.width ?? 0.15, H = s.height ?? 0.23, T = s.thick ?? 0.04;
  const cv = document.createElement('canvas');
  cv.width = 512; cv.height = Math.round(512 * H / W);
  const c = cv.getContext('2d')!;
  c.fillStyle = s.cover ?? '#3a2a1e';
  c.fillRect(0, 0, cv.width, cv.height);
  c.strokeStyle = s.ink ?? '#d9b46a';
  c.lineWidth = 6;
  c.strokeRect(24, 24, cv.width - 48, cv.height - 48);
  c.fillStyle = s.ink ?? '#d9b46a';
  c.textAlign = 'center';
  const lines: string[] = (s.title ?? 'TITLE').split('|');
  let y = cv.height * 0.3;
  c.font = `bold ${s.titleSize ?? 58}px serif`;
  for (const ln of lines) { c.fillText(ln, cv.width / 2, y); y += (s.titleSize ?? 58) * 1.15; }
  c.font = `italic 34px serif`;
  if (s.author) c.fillText(s.author, cv.width / 2, cv.height * 0.72);
  c.font = `30px serif`;
  if (s.year) c.fillText(String(s.year), cv.width / 2, cv.height * 0.84);
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  const side = std(s.cover ?? '#3a2a1e', 0.8);
  const pages = std('#efe6cf', 0.9);
  const mats = [pages, side, pages, pages, new THREE.MeshStandardMaterial({map: tex, roughness: 0.75}), side];
  const b = new THREE.Mesh(new THREE.BoxGeometry(W, H, T), mats);
  b.position.y = H / 2;
  g.add(b);
  return {group: g, points: {cover: [0, H * 0.55, T / 2], top: [0, H, 0]}, update: (t) => { g.rotation.y = (s.spin ?? 0) * t * DEG + (s.heading ?? 0) * DEG; }};
};
