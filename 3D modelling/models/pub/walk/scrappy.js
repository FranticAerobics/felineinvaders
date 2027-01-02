// Scrappy, who cooks here and brings the burgers. His round comes from scripts/pub/act.py, twelve pictures a second, as an animator moves a puppet: where he rolls, how he leans, which way every joint turns. What is live: his eyes, which find whoever comes in, the light on him, and that he waits when somebody stands in his way.
import * as THREE from 'three';
import * as LOOK from './full.js';

const DRUM = .178, CORDS = 26, ROUND = 7, CX = -.848, CY = .530, TAU = Math.PI * 2, clamp = (x, a, b) => Math.max(a, Math.min(b, x)), near = a => a - TAU * Math.round(a / TAU), soft = (a, b, k) => a + (b - a) * k;
const onDrum = (a, z, out) => { const w = a * Math.PI / 180; return new THREE.Vector3(Math.sin(w) * (DRUM + out), -Math.cos(w) * (DRUM + out), z); };

export class Scrappy {
  constructor(api) { Object.assign(this, api); this.all = new THREE.Group(); this.all.visible = false; this.scene.add(this.all); this.t = 0; this.rate = 1; this.door = 0; this.sets = {}; this.gaze = {w: 0, yaw: 0, nod: 0, x: 0, y: 0}; this.met = 0; this.waited = 0; this.age = 0; this.was = {}; }

  // ---- putting him together ----
  load(mode) { return this.sets[mode] ||= this.make(mode).catch(e => { delete this.sets[mode]; throw e; }); }
  async tell() {                                                              // the round: a column for every number, only what changed from picture to picture
    const [what, b] = await Promise.all([this.bytes('round.json').then(this.words), this.bytes('round.shape.json').then(this.unwrap)]), n = what.pictures, w = what.wide, d = new Int16Array(b), R = new Int16Array(n * w); for (let c = 0; c < w; c++) for (let i = 0, a = 0; i < n; i++) R[i * w + c] = a += d[c * n + i]; Object.assign(this, {what, n, w, R}); LOOK.load(what.film); this.stand();
  }
  stand() {                                                                   // the puppet: joint hangs on joint
    const g = (on, x = 0, y = 0, z = 0) => { const q = new THREE.Group(); q.position.set(x, y, z); on.add(q); return q; }, {shoulder, side, length, neck, low, arms, big} = this.what;
    this.body = g(this.all); this.fork = g(this.body); this.wheel = g(this.fork, 0, 0, .188 - low); this.head = g(this.body, ...neck); this.arms = arms.map(([s, kind]) => { const u = g(this.body, s * side, 0, shoulder[kind]), f = g(u, 0, 0, length[kind][0]), h = g(f, 0, 0, length[kind][1]); return {s, kind, u, f, h, l1: length[kind][0], l2: length[kind][1]}; }); this.plates = Array.from({length: 6}, () => { const p = g(this.all); p.scale.setScalar(big); return p; });
    this.light = LOOK.spot(); this.lights = this.plates.map(() => LOOK.spot()); this.face = LOOK.screenOf(); const mesh = (q, mat, on) => { const G = new THREE.BufferGeometry(); G.setAttribute('position', new THREE.Float32BufferAttribute(q.at, 3)); G.setAttribute('uv', new THREE.Float32BufferAttribute(q.uv, 2)); G.setAttribute('facing', new THREE.Float32BufferAttribute(q.up, 3)); const m = new THREE.Mesh(G, mat); on.add(m); return m; };
    mesh(this.what.face, this.face, this.head); this.glass = mesh(this.what.pane, LOOK.pane(this.light), this.head); this.glass.renderOrder = 3; const k = this.what.pane.at.length / 3; this.glass.geometry.setAttribute('tint', new THREE.Uint8BufferAttribute(Uint8Array.from({length: k * 4}, (_, i) => [214, 220, 222, 6][i % 4]), 4, true));
    const flat = new THREE.PlaneGeometry(2, 2); this.under = new THREE.Mesh(flat, LOOK.shade()); this.under.scale.setScalar(.36); this.under.renderOrder = 1; this.all.add(this.under); this.below = this.plates.map(() => { const m = new THREE.Mesh(flat, LOOK.shade()); m.scale.setScalar(.235); m.material.uniforms.dark.value = .9; m.material.uniforms.hole.value = .42; m.renderOrder = 1; this.all.add(m); return m; });
    this.cords = this.arms.map(() => { const G = new THREE.BufferGeometry(), v = CORDS * ROUND, ix = []; for (let i = 0; i < CORDS - 1; i++) for (let j = 0; j < ROUND; j++) { const a = i * ROUND + j, b = i * ROUND + (j + 1) % ROUND; ix.push(a, b, b + ROUND, a, b + ROUND, a + ROUND); } G.setIndex(ix); for (const q of ['position', 'facing']) G.setAttribute(q, new THREE.BufferAttribute(new Float32Array(v * 3), 3).setUsage(THREE.DynamicDrawUsage)); G.setAttribute('tint', new THREE.Uint8BufferAttribute(Uint8Array.from({length: v * 4}, (_, i) => [140, 104, 82, 0][i % 4]), 4, true)); G.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, 1), 1.2); const m = new THREE.Mesh(G); this.body.add(m); return m; });
  }
  async make(mode) {
    this.told ||= this.tell(); const m = this.rooms().find(q => q.who === 'Scrappy' && (q.kind === 'simple') === (mode === 'simple')); if (!m) throw Error('no Scrappy'); const [b, map] = await Promise.all([this.bytes(m.file), mode === 'simple' ? null : this.texture(`scrappy-${this.fine}.webp`), this.told]), g = this.shape(m, await this.unpack(m, b)), pieces = {};
    for (const [name, p] of Object.entries(m.parts)) { const q = new THREE.BufferGeometry(); q.attributes = g.attributes; q.index = g.index; q.boundingSphere = g.boundingSphere; q.setDrawRange(p.start, p.count); pieces[name.replace('scrappy ', '').replace(/^head.*/, 'head')] = {q, p}; }
    const plain = mode === 'simple' && LOOK.plain('Scrappy'), mat = plain || LOOK.puppet(this.light, map), cord = plain || LOOK.puppet(this.light, null, [.262, .138, .084]), put = (on, name, M = mat) => { const o = new THREE.Mesh(); o.material = M; o.userData.mode = mode; on.add(o); name && this.dress(o, pieces[name]); return o; };
    put(this.body, 'body'); put(this.fork, 'fork'); put(this.wheel, 'wheel'); put(this.head, 'head'); const hands = this.arms.map(a => { put(a.u, `arm, ${a.kind}`); put(a.f, `forearm, ${a.kind}`); return put(a.h); }), plates = this.plates.map((p, i) => put(p, null, plain || LOOK.puppet(this.lights[i], map))); this.was = {}; return {pieces, hands, plates, cord, mode};
  }
  dress(o, {q, p}) { o.geometry = q; o.position.set(...p.low); o.scale.set(...p.size); }

  /** Is he in the picture, and in which of his two looks? */
  async see(visible, mode) { this.all.visible = visible && !!this.now; const want = this.wanted = [visible, mode], set = await (this.sets[mode] || this.sets.simple || this.sets.full)?.catch(() => null); if (!set || this.wanted !== want) return; if (this.now !== set) { this.now = set; this.all.traverse(o => { if (o.userData.mode) o.visible = o.userData.mode === set.mode; }); this.cords.forEach(c => c.material = set.cord); this.was = {}; this.pose(); } this.all.visible = visible; }

  // ---- the round ----
  at(i, c) { return this.R[(i % this.n + this.n) % this.n * this.w + c]; }
  spot(i) { return [this.at(i, 0) / 2000, this.at(i, 1) / 2000]; }
  away(x, y) { return this.all.visible ? Math.hypot(this.body.position.x - x, this.body.position.y - y) : 9; }
  quat(q, i, c) { return q.set(this.at(i, c), this.at(i, c + 1), this.at(i, c + 2), this.at(i, c + 3)).normalize(); }
  /** Time goes on. who: the visitor {x, y, z}, or nobody (the camera is running: he minds his work). */
  go(dt, who) {
    if (!this.R) return; const i = Math.floor(this.t * this.what.fps), same = who && Math.abs(who.z) < 1; let stop = false;
    if (same) { const [x, y] = this.spot(i), here = Math.hypot(who.x - x, who.y - y); for (let s = 3; s < 14 && !stop; s += 2) { const [a, b] = this.spot(i + s), d = Math.hypot(who.x - a, who.y - b); stop = d < .68 && d < here - .02; } }
    this.rate = soft(this.rate, stop ? 0 : 1, Math.min(1, dt * (stop ? 9 : 3))); if (stop && this.rate < .03) this.rate = 0; this.waited = stop ? this.waited + dt : 0; this.t += dt * this.rate; this.age += dt; this.meet(dt, same ? who : null); this.pose();
  }
  meet(dt, who) {                                                             // somebody is here: first his eyes, then his head
    const g = this.gaze, i = Math.floor(this.t * this.what.fps), m = this.at(i, 68), busy = m === 3 || m === 4; let want = 0, a = 0, d = 9;
    if (who && this.body) { const q = this.body.quaternion, h = Math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z)), b = this.body.position; d = Math.hypot(who.x - b.x, who.y - b.y); a = near(Math.atan2(who.x - b.x, -(who.y - b.y)) - h); want = !busy && d < 3.6 && Math.abs(a) < (g.w > .5 ? 1.9 : 1.55) ? 1 : 0; }
    this.met = want ? this.met + dt : 0; g.w = soft(g.w, want, Math.min(1, dt * 5)); if (want) { const k = Math.min(1, dt * 4), yaw = clamp(a * .62, -.8, .8), up = Math.atan2(1.62 - 1.48, Math.max(.5, d)); g.yaw = soft(g.yaw, yaw, k); g.nod = soft(g.nod, -up * .5, k); g.x = soft(g.x, clamp((a - g.yaw) / .5, -1, 1), Math.min(1, dt * 10)); g.y = soft(g.y, clamp(up * 2, -1, 1), k); }
  }
  /** Everything to its place for the moment this.t. His joints move twelve times a second, his way across the floor twenty-four. */
  pose(t) {
    if (t !== undefined) { this.t = t; this.gaze.w = 0; } if (!this.now) return; const W = this.was, f = this.t * this.what.fps, i = Math.floor(f), half = f - i >= .5 ? .5 : 0, fresh = W.i !== i || t !== undefined, g = this.gaze;
    if (!fresh && W.half === half && g.w < .01 && !W.w) return; W.half = half; W.w = g.w > .01; const Q = this.q ||= new THREE.Quaternion(), P = this.p ||= new THREE.Vector3(), b = this.body, mm = c => this.at(i, c) / 2000;
    b.position.set(mm(0), mm(1), mm(2)); this.quat(b.quaternion, i, 3); const b0 = this.b0 ||= new THREE.Matrix4(), b1 = this.b1 ||= new THREE.Matrix4(); b.updateMatrix(); b0.copy(b.matrix).invert(); if (half) { b.position.lerp(P.set(this.at(i + 1, 0), this.at(i + 1, 1), this.at(i + 1, 2)).multiplyScalar(1 / 2000), .5); b.quaternion.slerp(this.quat(Q, i + 1, 3), .5); b.updateMatrix(); } b1.multiplyMatrices(b.matrix, b0);
    const r0 = this.at(i, 11) / 5000, r1 = this.at(i + 1, 11) / 5000, roll = r0 + near(r1 - r0) * half; this.wheel.quaternion.set(0, Math.SQRT1_2, 0, Math.SQRT1_2).multiply(Q.set(0, 0, Math.sin(roll / 2), Math.cos(roll / 2))); this.door = this.at(i, 71) / 9000;
    if (fresh) {
      W.i = i; this.quat(this.fork.quaternion, i, 7); this.arms.forEach((a, n) => { const c = 16 + n * 12; this.quat(a.u.quaternion, i, c); this.quat(a.f.quaternion, i, c + 4); this.quat(a.h.quaternion, i, c + 8); const s = `hand, ${this.what.hands[this.at(i, 64 + n)]} ${a.s > 0 ? 'left' : 'right'}`; if (a.shape !== this.now.mode + s) { a.shape = this.now.mode + s; this.dress(this.now.hands[n], this.now.pieces[s]); } this.cord(n); });
    }
    this.plates.forEach((p, n) => {                                           // what he holds goes with him, what stands on a table stays there
      const c = 72 + n * 8, kind = this.at(i, c); p.visible = kind >= 0; this.below[n].visible = false; if (kind < 0) return; p.position.set(mm(c + 1), mm(c + 2), mm(c + 3)); this.quat(p.quaternion, i, c + 4); const held = half && this.at(i + 1, c) >= 0 && Math.abs(this.at(i + 1, c + 1) - this.at(i, c + 1)) + Math.abs(this.at(i + 1, c + 2) - this.at(i, c + 2)) + Math.abs(this.at(i + 1, c + 3) - this.at(i, c + 3)) > 2; if (held) { p.position.applyMatrix4(b1); p.quaternion.premultiply(Q.setFromRotationMatrix(b1)); }
      const key = this.now.mode + kind; if (p.userData.kind !== key) { p.userData.kind = key; this.dress(this.now.plates[n], this.now.pieces[this.what.kinds[kind]]); } const x = Math.round(p.position.x * 20), y = Math.round(p.position.y * 20), at = `${x} ${y} ${LOOK.probeOf('bar').envOn.value + LOOK.probeOf('kitchen').envOn.value}`; if (p.userData.at !== at) { p.userData.at = at; this.lit(this.lights[n], p.position.x, p.position.y); }
      const still = [1, 2, 3].every(q => Math.abs(this.at(i + 2, c + q) - this.at(i, c + q)) < 3) && p.quaternion.w * p.quaternion.w + p.quaternion.z * p.quaternion.z > .999; if (still) { const s = this.below[n]; s.visible = true; s.position.copy(p.position); s.position.z += .0008; }
    });
    this.quat(this.head.quaternion, i, 12); if (g.w > .01) { Q.set(Math.sin(g.nod / 2), 0, 0, Math.cos(g.nod / 2)); const y = this.y ||= new THREE.Quaternion(); y.set(0, 0, Math.sin(g.yaw / 2), Math.cos(g.yaw / 2)).multiply(Q); this.head.quaternion.slerp(y, g.w); }
    this.under.position.set(b.position.x, b.position.y, b.position.z - this.what.low + .004); this.lit(this.light, b.position.x, b.position.y); this.think(i);
  }
  think(i) {                                                                  // what his face shows
    const u = this.face.uniforms, g = this.gaze, T = this.age; let m = this.at(i, 68), x = this.at(i, 69) / 1000, y = this.at(i, 70) / 1000, open = 1; const own = T % 3.7;
    if (g.w > .5) { m = this.waited > 2.5 && this.waited % 7 < 4.6 ? 2 : this.met < 1.7 || this.met % 11 > 9.4 ? 0 : 1; if (own < .17 && m < 2) m = 5; } x = soft(x, g.x, g.w); y = soft(y, g.y, g.w); if (u.mood.value !== m) { u.mood.value = m; this.since = T; } u.eye.value.set(Math.round(x * 24) / 24, Math.round(y * 24) / 24); u.open.value = open; u.age.value = Math.floor((T - (this.since || 0)) * 12) / 12;
  }
  lit(at, x, y) {                                                             // the nearest places where the light was measured
    LOOK.mirrors(at, y < 7.675 ? 'bar' : 'kitchen'); const L = this.what.lamps; if (!L?.length) return; let sum = 0; const A = this.sum ||= new Float32Array(36); A.fill(0); for (const r of L) { const d = (r[0] - x) ** 2 + (r[1] - y) ** 2; if (d > .5) continue; const k = (.5 - d) ** 2 / (d + .02); sum += k; for (let j = 0; j < 36; j++) A[j] += r[j + 2] * k; }
    if (!sum) { let r = L[0], far = 1e9; for (const q of L) { const d = (q[0] - x) ** 2 + (q[1] - y) ** 2; if (d < far) { far = d; r = q; } } for (let j = 0; j < 36; j++) A[j] = r[j + 2]; sum = 1; } at.lamp.value.forEach((v, j) => v.set(A[j * 3] / sum, A[j * 3 + 1] / sum, A[j * 3 + 2] / sum));
  }
  cord(n) {                                                                   // the cable of an arm: over the shoulder or out of his back, round the elbow, into the ear at the wrist (scrappy.py, cable_line)
    const a = this.arms[n], e = a.l2 - .012, M = this.m ||= new THREE.Matrix4(), N = this.m2 ||= new THREE.Matrix4(); a.u.updateMatrix(); a.f.updateMatrix(); M.copy(a.u.matrix); N.multiplyMatrices(M, a.f.matrix); const u = (x, y, z) => new THREE.Vector3(x, y, z).applyMatrix4(M), f = (x, y, z) => new THREE.Vector3(x, y, z).applyMatrix4(N), upper = a.kind === 'upper';
    const P = [...(upper && a.s > 0 ? [u(0, .030, .006), u(CX * .020, .048, .010), u(CX * .042, .026, .060), u(CX * .0355, CY * .0355, .132), u(CX * .030, CY * .030, .182)] : upper ? [onDrum(-120, 1.040, -.006), onDrum(-116, 1.058, .030), u(-.060, 0, .150)] : [onDrum(a.s * 118, .800, -.006), onDrum(a.s * 112, .796, .020)]), u(-.046, .010, a.l1 - .085), u(-.066, .004, a.l1 - .006), f(-.066, .004, .020), f(CX * .052, CY * .052, .095), f(CX * .030, CY * .030, e - .125), f(CX * .0345, CY * .0345, e - .0595), f(CX * .033, CY * .033, e - .040)];
    const c = new THREE.CatmullRomCurve3(P, false, 'centripetal'), G = this.cords[n].geometry, p = G.attributes.position.array, q = G.attributes.facing.array, T = new THREE.Vector3(), o = new THREE.Vector3(), A = new THREE.Vector3(.3, .2, 1), B = new THREE.Vector3();
    for (let i = 0, k = 0; i < CORDS; i++) { const s = i / (CORDS - 1); c.getPoint(s, o); c.getTangent(s, T); A.addScaledVector(T, -A.dot(T)).normalize(); B.crossVectors(T, A); for (let j = 0; j < ROUND; j++, k += 3) { const w = j / ROUND * TAU, x = Math.cos(w), y = Math.sin(w); for (const [d, v] of [[0, 'x'], [1, 'y'], [2, 'z']]) { q[k + d] = A[v] * x + B[v] * y; p[k + d] = o[v] + q[k + d] * .0062; } } } G.attributes.position.needsUpdate = G.attributes.facing.needsUpdate = true;
  }
}
