// The Reliaburger pub, to walk through. Metres; z is up, as in the Blender file the house comes from (scripts/pub). How it looks: full.js. The camera: shoot.js. The cook: scrappy.js.
import * as THREE from 'three';
import * as LOOK from './full.js';
import {Shoot} from './shoot.js';
import {Scrappy} from './scrappy.js';

const $ = id => document.getElementById(id), canvas = $('view'), stage = $('stage'), still = matchMedia('(prefers-reduced-motion:reduce)').matches;
const W = 11, D = 14.6, SALOON = 7.6, HOUSE = 7.2, CELLAR = -3.25, ROOMS = 3.3, ATTIC = 6.3, HATCH = [5.5, 6.69], EYE = 1.62;
const touch = matchMedia('(pointer:coarse)').matches, phone = touch && Math.min(screen.width, screen.height) < 900, FINE = phone ? 's' : 'l';

// what each place is called, where one arrives, which way one looks (degrees, 0 = along the front to the right, 90 = away from the street)
const PLACES = {
  street: ['Outside', 3.2, -7.2, 0, 74], bar: ['The bar', 5.5, 1.0, 0, 96], back: ['The back room', 2.6, 8.35, 0, 140], hall: ['The hall', 4.1, 13.9, 0, -88], toilets: ['The toilets', 2.5, 12.75, 0, 196], kitchen: ['The kitchen', 6.6, 13.2, 0, -50],
  workshop: ['The workshop', 2.2, 6.9, CELLAR, -38], beer: ['The beer cellar', 3.4, 12.6, CELLAR, 225], corridor: ['The corridor', 1.2, 6.4, ROOMS, 0], miko: ["Miko's room", 4.4, 5.0, ROOMS, 232], theirs: ["Mark and Aleksandra's room", 6.4, 5.0, ROOMS, -50], bath: ['The bathroom', 2.2, 7.7, ROOMS, 104], attic: ['The attic', 7.4, 4.6, ATTIC, 205]};
const DOWN = ['bar', 'hall', 'back', 'kitchen', 'toilets', 'street', 'corridor', 'Gravy'], UP = ['corridor', 'miko', 'theirs', 'bath', 'hall', 'street', 'attic'];
const SEEN = {street: ['street', 'bar', 'back', 'hall', 'kitchen', 'miko', 'theirs', 'Gravy'], bar: DOWN, back: DOWN, hall: [...DOWN, 'workshop', 'beer'], toilets: DOWN, kitchen: DOWN, workshop: ['workshop', 'beer', 'hall', 'street'], beer: ['beer', 'workshop', 'hall'], corridor: UP, miko: UP, theirs: UP, bath: ['bath', 'corridor', 'street', 'hall'], attic: ['attic', 'corridor', 'street']};
const FIRST = ['street', 'bar', 'hall', 'Gravy', 'back', 'kitchen', 'toilets', 'corridor', 'workshop', 'beer', 'miko', 'theirs', 'bath', 'attic'], day = z => ['miko', 'theirs', 'corridor', 'bath', 'attic'].includes(z);
// the inside of every room: x, y and z, from and to. Where the camera may float, and what a shining thing throws back
const BOX = {bar: [0, W, 0, SALOON, 0, 3], back: [0, 3.3, 7.75, 11.5, 0, 3], hall: [3.45, 5.55, 7.75, D, 0, 3], toilets: [0, 3.3, 11.65, 13.05, 0, 3], toilets2: [0, 3.3, 13.17, D, 0, 3], kitchen: [5.7, W, 7.75, D, 0, 3], workshop: [0, W, 0, SALOON, CELLAR, -.38], beer: [0, 4.5, 7.75, 13.9, CELLAR, -.38], miko: [0, 5.4, 0, 5.6, ROOMS, 6.05], theirs: [5.55, W, 0, 5.6, ROOMS, 6.05], corridor: [0, W, 5.75, 7.05, ROOMS, 6.05], bath: [0, 3.3, HOUSE, 11.65, ROOMS, 6.05], attic: [0, W, .2, 7, ATTIC, 9.2], street: [-3.9, 13.6, -7.4, -.5, 0, 6.5]};

function zone(x, y, z) {
  if (x < -.9 || x > W + .06 || y < -.06 || y > D + .06) return 'street';
  if (z < -.3) return y < SALOON + .3 ? 'workshop' : 'beer';
  if (z >= ATTIC - .13) return 'attic';
  if (z >= ROOMS - .16) return y < 5.675 ? (x < 5.475 ? 'miko' : 'theirs') : y >= HOUSE - .075 && x < 3.375 ? 'bath' : 'corridor';
  if (y < SALOON + .075) return 'bar';
  if (x >= 5.62) return 'kitchen';
  return x >= 3.375 ? 'hall' : y < 11.575 ? 'back' : 'toilets';
}

// ---- the picture ----

const renderer = new THREE.WebGLRenderer({canvas, antialias: true, powerPreference: 'high-performance'}); renderer.toneMapping = THREE.NoToneMapping;
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(62, 1, .04, 400), walking = new LOOK.Walking(), deep = renderer.extensions.has('EXT_color_buffer_float') || renderer.extensions.has('EXT_color_buffer_half_float'); camera.up.set(0, 0, 1);
// the full house in six steps, from an old phone to a fast computer. It starts in the middle and finds its own step
const STEPS = [{level: 0, lens: 0, dots: .75}, {level: 0, lens: 0, dots: 1}, {level: 1, lens: 0, dots: 1}, {level: 1, lens: 4, dots: 1}, {level: 1, lens: 4, dots: 1.5}, {level: 1, lens: 4, dots: 2}], most = deep ? STEPS.length - 1 : 2;
const asked = () => decodeURIComponent(location.hash.slice(1)).split(/[,+]/), weak = (navigator.deviceMemory || 8) <= 2 || navigator.connection?.saveData; let mode = asked().includes('simple') || (weak && !asked().includes('full')) ? 'simple' : 'full', grade = phone ? 1 : Math.min(3, most), plainDots = Math.min(devicePixelRatio, phone ? 1.75 : 2), dots = 1;
const size = () => { const w = innerWidth, h = innerHeight; dots = mode === 'simple' ? plainDots : Math.min(devicePixelRatio, STEPS[grade].dots) * (STEPS[grade].dots < 1 ? .8 : 1); LOOK.shared.level.value = mode === 'full' ? STEPS[grade].level : 0; if (shoot?.on) return shoot.fit(); renderer.setPixelRatio(dots); renderer.setSize(w, h, false); camera.aspect = w / h; camera.fov = w < h ? 76 : 62; camera.updateProjectionMatrix(); }; addEventListener('resize', size);

const inside = {value: 0}, sky = LOOK.sky(inside); scene.add(sky);              // inside, a gap between two boards is dark and not a piece of sky

function city() {                                                             // glass towers behind the roofs, one window a pixel or two
  const paint = lit => { const c = document.createElement('canvas'); c.width = 64; c.height = 128; const g = c.getContext('2d'); g.fillStyle = lit ? '#141c2c' : '#5f7d99'; g.fillRect(0, 0, 64, 128); let s = 7; const r = () => (s = s * 16807 % 2147483647) / 2147483647; for (let y = 0; y < 32; y++) for (let x = 0; x < 16; x++) { const q = r(); g.fillStyle = lit ? (q > .72 ? '#f1d9a8' : '#1d2940') : `hsl(208 ${26 + q * 14}% ${50 + q * 16}%)`; g.fillRect(x * 4 + .6, y * 4 + 1, 2.9, 2.7); } const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; return t; };
  const night = LOOK.picture(paint(true)), noon = LOOK.picture(paint(false)), out = [];
  for (const [x, y, w, d, h, top] of [[-16, 118, 20, 20, 118, .45], [22, 150, 22, 18, 74, .9], [-52, 150, 28, 20, 66, 1], [52, 140, 18, 22, 92, .8], [4, 190, 16, 16, 96, .95]]) { const g = new THREE.CylinderGeometry(top * .7071, .7071, 1, 4, 1, true); g.rotateY(Math.PI / 4); g.rotateX(Math.PI / 2); const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 6, uv.getY(i) * h / 26); const m = new THREE.Mesh(g, night); m.scale.set(w, d, h); m.position.set(x, y, h / 2); scene.add(m); out.push(m); }
  return d => out.forEach(m => m.material = d ? noon : night);
}
const towers = city();

// ---- the rooms ----

const loaded = {}, meshes = [], doors = {}, mirrors = []; let rooms = [], pictures = {}, streets = [], got = 0, all = 1, simple = null, simpleReady = false;
async function bytes(url, count) { for (let i = 1; ; i++) { let n = 0; try { return await bytesOnce(url, k => { n += k; count?.(k); }); } catch (e) { count?.(-n); if (i > 4) throw e; await new Promise(r => setTimeout(r, 400 * i * i)); } } }      // a weak network gets four more tries
const words = b => JSON.parse(new TextDecoder().decode(b)), unwrap = b => { const t = atob(words(b)), out = new Uint8Array(t.length); for (let i = 0; i < t.length; i++) out[i] = t.charCodeAt(i); return new Response(new Blob([out]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); };      // the shapes travel as text, zipped
async function bytesOnce(url, count) { const r = await fetch(url); if (!r.ok) throw Error(url); if (!r.body) return await r.arrayBuffer(); const parts = [], q = r.body.getReader(); let n = 0; for (;;) { const {done, value} = await q.read(); if (done) break; parts.push(value); n += value.length; count?.(value.length); } const out = new Uint8Array(n); let at = 0; for (const p of parts) { out.set(p, at); at += p.length; } return out.buffer; }
async function texture(file, count, colour = true) { const b = await bytes(file, count), img = new Image(); img.src = URL.createObjectURL(new Blob([b], {type: 'image/webp'})); await img.decode(); const t = new THREE.Texture(img); t.colorSpace = colour ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.flipY = true; t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); t.needsUpdate = true; return t; }

const WIDE = {room: 8, simple: 6};                                            // how many numbers a corner has (glass: 8)
async function unpack(m, packed) {                                             // web.py (squeeze) backwards: bytes apart, differences, corners, triangles
  const s = new Uint8Array(await unwrap(packed)), c = m.corners, wide = WIDE[m.kind] || 8, n = m.triangles * 3, out = new ArrayBuffer(c * wide * 2 + n * 4), v = new Uint16Array(out, 0, c * wide), q = new Uint32Array(out, c * wide * 2, n);
  for (let w = 0; w < wide; w++) for (let k = 0, a = 0, lo = 2 * w * c, hi = lo + c; k < c; k++) v[k * wide + w] = a = a + s[lo + k] + (s[hi + k] << 8) & 65535;
  for (let k = 0, a = 0, p = c * wide * 2; k < n; k++) q[k] = a = a + (s[p + k] | s[p + n + k] << 8 | s[p + 2 * n + k] << 16 | s[p + 3 * n + k] << 24);
  return out;
}

const BALL = new THREE.Sphere(new THREE.Vector3(.5, .5, .5), .87);
function shape(m, buffer) {
  const g = new THREE.BufferGeometry(), wide = WIDE[m.kind] || 8, end = m.corners * wide * 2, put = (name, Kind, n, at, norm = true) => g.setAttribute(name, new THREE.InterleavedBufferAttribute(views[Kind.name] ||= new THREE.InterleavedBuffer(new Kind(buffer, 0, end / Kind.BYTES_PER_ELEMENT), wide * 2 / Kind.BYTES_PER_ELEMENT), n, at, norm)), views = {};
  put('position', Uint16Array, 3, 0); if (m.kind === 'room' || m.kind === 'puppet') { put('shine', Uint16Array, 1, 3, false); put('uv', Uint16Array, 2, 4); put('facing', Uint16Array, 2, 6); } else if (m.kind === 'simple') put('tint', Uint8Array, 4, 8); else { put('facing', Int8Array, 4, 8); put('tint', Uint8Array, 4, 12); }
  g.setIndex(new THREE.BufferAttribute(new Uint32Array(buffer, end, m.triangles * 3), 1)); g.boundingSphere = BALL; return g;
}
function hang(o, m, leaf) {                                                     // into the scene, or onto the hinges of its door
  o.scale.set(...m.size); o.position.set(...m.low); if (leaf) { const [x, y, z, a] = leaf, h = doors[`${x} ${y}`] ||= {h: new THREE.Group(), x, y, z, a: a * Math.PI / 180, open: 0}; if (!h.h.parent) { h.h.position.set(x, y, z); scene.add(h.h); } h.h.add(o); } else scene.add(o); meshes.push(o); o.visible = false; return o;
}

const bare = () => simple ||= (async () => {                                    // the simple house: one small file for all rooms
  const m = rooms.find(q => q.kind === 'simple' && !q.who); if (!m) throw Error('no simple house'); const g = shape(m, await unpack(m, await bytes(m.file, mode === 'simple' ? count : null)));
  for (const [name, p] of Object.entries(m.parts)) { const q = new THREE.BufferGeometry(); q.attributes = g.attributes; q.index = g.index; q.boundingSphere = BALL; q.setDrawRange(p.start, p.count); const o = new THREE.Mesh(q, LOOK.plain(name)); o.userData = {room: p.leaf ? 'leaf' : name, leaf: p.leaf, plain: true}; hang(o, p, p.leaf); }
  simpleReady = true; where = '';
})();

async function room(name, count) {
  if (loaded[name]) return loaded[name];
  return loaded[name] = (async () => {
    await Promise.all(rooms.filter(m => m.room === name).map(async m => {
      const pic = n => texture(`${n}-${FINE}.webp`, count), [b, t, t2] = await Promise.all([bytes(m.file, count), m.kind === 'room' ? pic(name === 'street' ? m.picture + '-evening' : m.picture) : 0, name === 'street' && m.kind === 'room' ? pic(m.picture + '-day') : 0]), at = m.leaf ? (m.leaf[2] > 1 ? 'corridor' : 'hall') : name === 'Gravy' ? 'bar' : name;
      const mat = m.kind === 'room' ? LOOK.walls(at, t, name === 'Gravy') : LOOK.glass(at), o = hang(new THREE.Mesh(shape(m, await unpack(m, b)), mat), m, m.leaf); o.userData = m; o.renderOrder = m.kind === 'room' ? 0 : 2; if (m.leaf) o.userData.turns = mat.uniforms.spin; if (t2) streets.push({mat, evening: t, day: t2}); if (m.kind !== 'room') { const q = hang(new THREE.Mesh(o.geometry, LOOK.stained()), m, m.leaf); q.userData = m; q.renderOrder = 1; } renderer.compile?.(o, camera, scene);
    })); loaded[name].done = true; where = ''; BOX[name] && mirrors.push(name);
  })();
}

const done = r => r === 'leaf' ? Object.keys(loaded).some(n => n.startsWith('leaf') && loaded[n].done) : loaded[r]?.done || (r !== 'Gravy' && !rooms.some(m => m.room === r));
function show(z) {                                                              // what one sees from a room, and whether it is day there
  const d = day(z), see = SEEN[z]; LOOK.shared.day.value = d ? 1 : 0; inside.value = z === 'street' || d ? 0 : 1; towers(d); for (const s of streets) s.mat.uniforms.map.value = d ? s.day : s.evening;
  for (const o of meshes) { const {room: r, leaf, plain} = o.userData, v = leaf ? (leaf[2] > 1 ? d && z !== 'attic' : !d && see.includes('bar')) : see.includes(r); o.visible = v && (plain ? mode === 'simple' || !done(r) : mode === 'full' && !!done(r)); }
  him.see(see.includes('bar'), mode);
}
function mirror() {                                                             // one room a frame gets its reflections, when there is time
  if (!mirrors.length || mode !== 'full' || !LOOK.shared.level.value || !deep) return; const r = mirrors.shift(), b = BOX[r], p = {street: [5.5, -3.6, 1.7], hall: [4.1, 11, 1.6], attic: [5.5, 3.6, 7.7], workshop: [5.5, 4, -1.8], corridor: [4.2, 6.4, 4.9]}[r] || [(b[0] + b[1]) / 2, (b[2] + b[3]) / 2, b[4] + 1.6];
  show(r); him.all.visible = false; sky.position.set(...p); LOOK.photograph(renderer, scene, r, p, r === 'street' ? [-60, -40, -.05] : [b[0], b[2], b[4]], r === 'street' ? [60, 60, 60] : [b[1], b[3], b[5]], phone ? 64 : 256); show(where || 'bar');
}

// ---- walking ----

let step = .07, cells = new Map(), where = '', climbing = null; const me = {x: 3.2, y: -7.2, z: 0, eye: EYE, yaw: Math.PI / 2, pitch: .06, sway: 0}, keys = new Set(), push = {x: 0, y: 0, z: 0};
const key = (i, j) => (i + 500) * 4096 + j + 500, floor = (x, y, z) => { let best = null; for (const h of cells.get(key(Math.round(x / step), Math.round(y / step))) || []) if (Math.abs(h - z) < .34 && (best === null || Math.abs(h - z) < Math.abs(best - z))) best = h; return best; };
function nearest(x, y, z) { let b = null, far = 1e9; for (const [k, hs] of cells) for (const h of hs) { if (Math.abs(h - z) > .6) continue; const X = (Math.floor(k / 4096) - 500) * step, Y = (k % 4096 - 500) * step, d = (X - x) ** 2 + (Y - y) ** 2; if (d < far) { far = d; b = [X, Y, h]; } } return b || [x, y, z]; }
function go(name, look = true) { const p = PLACES[name]; if (!p) return; [me.x, me.y, me.z] = nearest(p[1], p[2], p[3]); me.foot = me.z; if (look) { me.yaw = p[4] * Math.PI / 180; me.pitch = name === 'street' ? .17 : -.04; } where = ''; if (shoot.on) shoot.stand(me.x, me.y, me.z + EYE, me.yaw, me.pitch); }
const taken = (x, y) => { const d = me.z > -1 && me.z < 1 ? him.away(x, y) : 9; return d < .50 && d < him.away(me.x, me.y); };      // nobody walks through Scrappy
const held = q => q.some(n => keys.has(n)) ? 1 : 0;
function walk(dt) {
  let f = push.y, s = push.x; f += held(['KeyW', 'ArrowUp']) - held(['KeyS', 'ArrowDown']); s += held(['KeyD']) - held(['KeyA']); me.yaw += (held(['ArrowLeft', 'KeyQ']) - held(['ArrowRight', 'KeyE'])) * 1.9 * dt;
  const n = Math.hypot(f, s); if (n < .05) return; const v = (held(['ShiftLeft', 'ShiftRight']) ? 3.4 : 1.95) * Math.min(1, n) * dt, a = me.yaw + Math.atan2(-s, f);
  for (const t of [0, .4, -.4, .8, -.8, 1.2, -1.2]) { const c = Math.cos(t) * v, x = me.x + Math.cos(a + t) * c, y = me.y + Math.sin(a + t) * c, h = floor(x, y, me.z); if (h !== null && !taken(x, y)) { me.x = x; me.y = y; me.z = h; me.sway += c; return; } }
  for (let d = .07; d < .6; d += .07) for (const q of [1, -1]) {                // stuck at a door post: is there a way through a little to the side? Then drift towards it
    const at = e => [me.x - Math.sin(a) * q * e, me.y + Math.cos(a) * q * e]; let free = true; for (let e = .07; e < d + .01 && free; e += .07) free = floor(...at(e), me.z) !== null;
    const [px, py] = at(d); for (let e = .07; e < .5 && free; e += .07) free = floor(px + Math.cos(a) * e, py + Math.sin(a) * e, me.z) !== null;
    if (!free) continue;
    const [x, y] = at(Math.min(v * .7, d)), h = floor(x, y, me.z); if (h !== null && !taken(x, y)) { me.x = x; me.y = y; me.z = h; me.sway += v * .5; } return;
  }
}
/** May the camera be here? In the rooms, down to the floor; through a door and along the stairs wherever one can also walk; outside only in front of the house. */
function free(x, y, z) {
  for (const n in BOX) { const b = BOX[n]; if (x > b[0] + .06 && x < b[1] - .06 && y > b[2] + .06 && y < b[3] - .06 && z > b[4] + .035 && z < b[5] - .08) { if (n !== 'attic') return true; const d = Math.min(y, HOUSE - y); return z < ATTIC - .15 + (d < 1.05 ? .15 + (d - .1) * 2 : 2.05 + (d - 1.05) * .37); } }
  const i = Math.round(x / step), j = Math.round(y / step); for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const h of cells.get(key(i + a, j + b)) || []) if (z - h > .035 && z - h < 1.9) return true; return false;
}

const first = {value: true};
function place(x, y, z) {
  const now = zone(x, y, z); if (now === where) return; where = now; show(now); if (shoot.on) return;
  $('room').textContent = PLACES[now][0]; if (mode === 'full' && !loaded[now]?.done && !simpleReady && rooms.length) { say(`${PLACES[now][0]} is still on its way`, 60000); room(now).then(() => say('')); } else if (!first.value) say(''); first.value = false;
}

let quiet; const say = (t, ms = 5000) => { clearTimeout(quiet); if (!t) return $('hint').classList.remove('on'); $('hint').textContent = t; $('hint').classList.add('on'); quiet = setTimeout(() => $('hint').classList.remove('on'), ms); };

function ladder() {
  const near = Math.hypot(me.x - HATCH[0], me.y - HATCH[1]) < 1.7, up = where === 'corridor' && near, down = where === 'attic' && near; climbing = up ? 'attic' : down ? 'corridor' : null; const b = $('climb'); if (b.hidden === !climbing) return; b.hidden = !climbing; if (climbing) b.textContent = up ? 'Up the ladder' : 'Down the ladder';
}
const climb = () => { if (!climbing) return; const z = climbing === 'attic' ? ATTIC : ROOMS; [me.x, me.y, me.z] = nearest(climbing === 'attic' ? 6.6 : 4.5, climbing === 'attic' ? 5.4 : 6.4, z); me.foot = me.z; where = ''; };

// what moves by itself: the doors when somebody comes near, the fire, Gravy's breath. A breath takes four seconds: in, a moment's rest, out, a longer one; every now and then a deep one
const breath = t => { const k = Math.floor(t / 4.1), u = t / 4.1 - k, s = x => x * x * (3 - 2 * x); return (k % 9 === 7 ? 1.55 : .92 + .08 * Math.sin(k * 2.1)) * (u < .36 ? s(u / .36) : u < .42 ? 1 : u < .84 ? 1 - s((u - .42) / .42) ** .8 : 0); };
const swing = (x, y, z, dt) => {
  for (const d of Object.values(doors)) {
    const both = Math.abs(d.x - 6.31) < .7 && Math.abs(d.y - 7.75) < .25 && Math.abs(d.z) < 1, close = Math.abs(d.z - z) < 1 && Math.hypot(d.x - x, d.y + (both ? 0 : .35) - y) < (both ? 1.15 : 1.55); let open = close ? 1 : 0;
    if (both) { if (close && !d.way) d.way = y < d.y ? 1 : -1; if (!close) d.way = 0; if (close) open = d.way; if (him.all.visible && Math.abs(him.door) > .03) { d.open = d.way ? d.open + (Math.sign(him.door) - d.open) * Math.min(1, dt * 7) : him.door; continue; } }      // the door between the bar and the kitchen swings both ways, always away from who comes
    d.open += (open - d.open) * Math.min(1, dt * 4.5);
  } hinges();
};
const hinges = to => Object.values(doors).forEach((d, i) => { if (to) d.open = to[i] ?? d.open; d.h.rotation.z = d.a * d.open; for (const o of d.h.children) o.userData.turns?.value.set(Math.cos(d.a * d.open), Math.sin(d.a * d.open)); });
function tick(t) { const k = Math.floor(t * 10), n = q => { const s = Math.sin(q * 127.1) * 43758.5453; return (s - Math.floor(s)) * 2 - 1; }; LOOK.shared.time.value = t; LOOK.shared.flick.value = still ? 0 : .6 * n(k) + .4 * n(Math.floor(t * 3.3) + 50); if (!still) LOOK.shared.breath.value.set(breath(t), breath(t - .30), breath(t - .55)); }

const him = new Scrappy({scene, bytes, words, unwrap, unpack, shape, texture, fine: FINE, rooms: () => rooms});
const shoot = new Shoot({him, alive: z => !still && !!SEEN[z]?.includes('bar'), renderer, scene, camera, sky, zone, free, show, tick, hinges, say, size, held, push, keys, deep, phone, touch, names: z => PLACES[z][0], doors: () => Object.values(doors).map(d => d.open), dots: () => dots, full: () => mode === 'full', map: () => map(), leave(x, y, z) { const f = [CELLAR, 0, ROOMS, ATTIC].filter(q => q <= z + .1).pop() ?? 0;[me.x, me.y, me.z] = nearest(x, y, f); me.foot = me.z; where = ''; }}); size();

// a machine that stutters gets a simpler picture, one with time to spare a finer one, and never goes back to what was too much
let last = performance.now(), clock = 0, on = false, beat = 16, calm = 0, tooMuch = STEPS.length;
function pace(ms) {
  if (ms > 250 || Object.values(loaded).some(q => !q.done) || mirrors.length || document.hidden) return calm = 0; beat += (ms - beat) * .04; calm += ms; if (calm < 2500) return;
  if (mode === 'simple') { if (beat > 34 && plainDots > .75) { plainDots = Math.max(.75, plainDots * .75); calm = 0; beat = 16; size(); } return; }
  if (beat > 27 && grade > 0) { tooMuch = grade; grade--; calm = 0; beat = 16; size(); } else if (beat > 45 && !grade && !pace.told) { pace.told = true; say('The simple version runs faster here', 9000); } else if (beat < 18.5 && calm > 5000 && grade + 1 < tooMuch && grade < most && STEPS[grade + 1].dots <= Math.max(1, devicePixelRatio)) { grade++; calm = 0; beat = 16; size(); LOOK.shared.level.value && !LOOK.probeOf('bar').envOn.value && mirrors.push(...Object.keys(BOX).filter(n => loaded[n]?.done)); }
}
function frame(now) {
  const ms = now - last, dt = Math.min(.05, ms / 1000); last = now; requestAnimationFrame(frame); mirror();
  if (shoot.on) return shoot.frame(now, dt, place, swing);
  pace(ms); clock += dt; tick(still ? 0 : clock); if (on) walk(dt); if (on && !still) him.go(dt, me); place(me.x, me.y, me.z + .5); ladder(); me.foot = me.foot === undefined ? me.z : me.foot + (me.z - me.foot) * Math.min(1, dt * 11); const bob = still ? 0 : Math.sin(me.sway * 5.2) * .012; camera.position.set(me.x, me.y, me.foot + me.eye + bob); sky.position.copy(camera.position);
  const c = Math.cos(me.pitch); camera.lookAt(camera.position.x + Math.cos(me.yaw) * c, camera.position.y + Math.sin(me.yaw) * c, camera.position.z + Math.sin(me.pitch)); swing(me.x, me.y, me.z, dt);
  const s = STEPS[grade]; if (mode === 'full' && s.lens) walking.draw(renderer, scene, camera, Math.round(innerWidth * dots), Math.round(innerHeight * dots), s.lens); else { renderer.setRenderTarget(null); renderer.render(scene, camera); }
}

// ---- hands ----

const busy = () => $('plans').open || $('shots').open;
addEventListener('keydown', e => {
  if (busy() || e.metaKey || e.ctrlKey || e.altKey || !on) return; if (e.code === 'KeyM') return map(); if (e.code === 'KeyC' && !shoot.on) return film();
  if (shoot.on && shoot.key(e)) return; if ((e.code === 'Enter' || e.code === 'Space') && climbing && document.activeElement === canvas) return climb(); if (/^(Arrow|Key[WASDQE]|Shift)/.test(e.code)) { if (e.code.startsWith('Arrow')) e.preventDefault(); keys.add(e.code); }
});
addEventListener('keyup', e => keys.delete(e.code)); addEventListener('blur', () => keys.clear());
const fingers = new Map(), look = (dx, dy, q) => { if (shoot.on) return shoot.look(dx * q, dy * q); me.yaw -= dx * q; me.pitch = Math.max(-1.35, Math.min(1.35, me.pitch - dy * q)); };
stage.addEventListener('pointerdown', e => {
  canvas.focus({preventScroll: true}); stage.setPointerCapture(e.pointerId); const thumb = e.pointerType === 'touch' && e.clientX < innerWidth * .45 && ![...fingers.values()].some(f => f.thumb); fingers.set(e.pointerId, {x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t: performance.now(), thumb});
  if (thumb) { const s = $('stick'); s.hidden = false; s.style.left = e.clientX + 'px'; s.style.top = e.clientY + 'px'; s.firstElementChild.style.transform = ''; }
});
stage.addEventListener('pointermove', e => {
  if (document.pointerLockElement === canvas) return look(e.movementX, e.movementY, .0023); const f = fingers.get(e.pointerId); if (!f) return;
  if (f.thumb) { let x = e.clientX - f.x0, y = e.clientY - f.y0; const n = Math.hypot(x, y), m = Math.min(1, 46 / (n || 1)); x *= m; y *= m; push.x = x / 46; push.y = -y / 46; $('stick').firstElementChild.style.transform = `translate(${x}px,${y}px)`; } else look(e.clientX - f.x, e.clientY - f.y, e.pointerType === 'touch' ? .0056 : .0042);
  f.x = e.clientX; f.y = e.clientY;
});
const up = e => { const f = fingers.get(e.pointerId); if (f?.thumb) { push.x = push.y = 0; $('stick').hidden = true; } if (f && e.type === 'pointerup' && shoot.on && performance.now() - f.t < 350 && Math.hypot(e.clientX - f.x0, e.clientY - f.y0) < 7) shoot.tap(e.clientX, e.clientY); fingers.delete(e.pointerId); }; stage.addEventListener('pointerup', up); stage.addEventListener('pointercancel', up);
stage.addEventListener('wheel', e => { if (shoot.on) { e.preventDefault(); shoot.pull(e.deltaY); } }, {passive: false});
stage.addEventListener('dblclick', () => { if (shoot.on) return; try { canvas.requestPointerLock?.()?.catch?.(() => {}); } catch { /* not allowed here: dragging works */ } });
$('climb').addEventListener('click', () => { climb(); canvas.focus(); });
const film = () => { document.exitPointerLock?.(); $('room').hidden = $('tools').hidden = true; $('climb').hidden = true; shoot.clock = clock; shoot.start({x: me.x, y: me.y, z: me.foot + EYE, yaw: me.yaw, pitch: me.pitch}); where = ''; }; $('film').addEventListener('click', film);
shoot.left = () => { clock = shoot.clock; $('room').hidden = $('tools').hidden = false; where = ''; size(); canvas.focus(); };

// ---- full or simple ----

const LOOKS = {full: 'The light of the film. It adapts to your machine.', simple: 'Only shapes and colours. Runs on anything.'};
function choose(m) {
  mode = m; for (const b of document.querySelectorAll('[data-mode]')) b.setAttribute('aria-pressed', b.dataset.mode === m); $('look').textContent = m === 'full' ? 'Simple' : 'Full'; $('look').title = m === 'full' ? LOOKS.simple : LOOKS.full; if (!opened) $('how').textContent = LOOKS[m]; where = ''; calm = 0; size(); if (rooms.length) load();
}
for (const b of document.querySelectorAll('[data-mode]')) b.addEventListener('click', () => choose(b.dataset.mode)); $('look').addEventListener('click', () => { choose(mode === 'full' ? 'simple' : 'full'); canvas.focus(); });

// ---- the map ----

const FLOORS = [['Ground floor', 'plan-bar', ['bar', 'back', 'kitchen', 'toilets', 'hall'], z => z > -.5 && z < 2.5], ['First floor', 'plan-rooms', ['miko', 'theirs', 'corridor', 'bath'], z => z >= 2.5 && z < 5.5], ['Attic', 'plan-attic', ['attic'], z => z >= 5.5], ['Cellar', 'plan-cellar', ['workshop', 'beer'], z => z <= -.5]], AT = {bar: [5.5, 2.9], back: [1.65, 9.6], kitchen: [8.4, 11.2], toilets: [1.65, 13.0], hall: [4.6, 9.8], miko: [2.7, 2.9], theirs: [8.3, 2.9], corridor: [5.5, 6.4], bath: [1.65, 9.4], attic: [5.5, 3.6], workshop: [5.5, 3.8], beer: [2.3, 10.8]}, SHORT = {miko: 'Miko', theirs: 'Mark and Aleksandra', back: 'Back room', toilets: 'Toilets', hall: 'Hall', kitchen: 'Kitchen', bar: 'Bar', corridor: 'Corridor', bath: 'Bathroom', attic: 'Attic', workshop: 'Workshop', beer: 'Beer cellar'};
const spot = (x, y) => `left:${((x - 5.5) / 12.72 + .5) * 100}%;top:${(.5 - (y - 7.13) / 15.9) * 100}%`;
function map() {
  document.exitPointerLock?.(); const p = shoot.on ? shoot.at : me, h = shoot.on ? p.z - 1 : me.z;
  $('floors').innerHTML = FLOORS.map(([n, f, r, is]) => `<figure><figcaption>${n}</figcaption><div class="plan"><img src="${f}.webp" width="1200" height="1500" alt="${n}, seen from above without its ceiling">${r.map(q => `<button data-go="${q}" style="${spot(...AT[q])}">${SHORT[q]}</button>`).join('')}${is(h) && p.y > -.8 ? `<i style="${spot(p.x, p.y)}" title="You are here"></i>` : ''}</div></figure>`).join(''); $('plans').showModal();
}
$('map').addEventListener('click', map); $('shut').addEventListener('click', () => $('plans').close()); $('plans').addEventListener('close', () => canvas.focus());
$('floors').addEventListener('click', e => { const n = e.target.dataset?.go; if (n) { go(n); $('plans').close(); } });

// ---- opening time ----

const enter = $('enter'); let ready = false, opened = false, start = 'street', turn = 0;
function open() { if (!ready || opened) return; opened = on = true; $('door').classList.add('gone'); setTimeout(() => $('door').remove(), 1000); $('tools').hidden = false; canvas.focus(); say(touch ? 'Left thumb walks, right thumb looks' : 'Walk with W A S D or the arrow keys. Drag to look around.', 9000); }
enter.addEventListener('click', open);
const count = n => { got += n; if (!opened) enter.style.setProperty('--done', Math.min(100, got / all * 100) + '%'); };
async function load() {
  const mine = ++turn, leaves = rooms.filter(m => m.leaf).map(m => m.room), need = mode === 'simple' ? [] : [start, ...(start === 'street' ? ['bar', 'Gravy'] : []), ...leaves].filter(n => !loaded[n]?.done), weight = m => m.bytes + (m.picture ? (pictures[`${m.picture}-${FINE}`] ?? 0) + (pictures[`${m.picture}-evening-${FINE}`] ?? 0) + (pictures[`${m.picture}-day-${FINE}`] ?? 0) : 0);
  try {
    got = 0; all = mode === 'simple' ? (simpleReady ? 1 : rooms.find(m => m.kind === 'simple').bytes) : rooms.filter(m => need.includes(m.room)).reduce((n, m) => n + weight(m), 1); ready = false; count(0);
    if (mode === 'simple') { await bare(); await him.load('simple').catch(() => {}); } else { LOOK.shared.touch.value ||= await texture('touch.webp', null, false).then(t => { t.wrapS = t.wrapT = THREE.RepeatWrapping; return t; }); await Promise.all(need.map(n => room(n, count))); }
    if (mine !== turn) return; enter.style.setProperty('--done', '100%'); ready = true; if (start !== 'street') open(); where = ''; if (mode === 'simple') return;
    bare().catch(() => {}); him.load('full').catch(e => console.error(e)).then(() => where = ''); for (const n of FIRST) { if (mine !== turn) return; await room(n).catch(() => { delete loaded[n]; }); } mirrors.push(...Object.keys(BOX).filter(n => loaded[n]?.done));      // once more, now that every neighbour is there
  } catch (e) { console.error(e); if (mine === turn) $('how') ? $('how').textContent = 'The pub did not load. Reload the page to try again.' : say('This version did not load. Check the connection.', 9000); }
}
(async () => {
  const [r, s, w] = await Promise.all([bytes('rooms.json').then(words), bytes('sizes.json').then(words), bytes('ways.shape.json').then(unwrap)]); rooms = r; pictures = s; const c = new Int16Array(w); for (let i = 0; i < c.length; i += 3) { const k = key(c[i], c[i + 1]); cells.has(k) ? cells.get(k).push(c[i + 2] / 1000) : cells.set(k, [c[i + 2] / 1000]); }
  start = asked().find(q => PLACES[q]) || 'street'; go(start); choose(mode); requestAnimationFrame(frame);
})().catch(e => { console.error(e); $('how').textContent = 'The pub did not load. Reload the page to try again.'; });
addEventListener('hashchange', () => { const q = asked(); if (q.includes('simple') && mode !== 'simple') choose('simple'); if (q.includes('full') && mode !== 'full') choose('full'); go(q.find(n => PLACES[n])); });
window.pub = {him, me, go, loaded, PLACES, renderer, scene, camera, shoot, choose, look: LOOK, get state() { return {mode, grade, dots, beat, where, ready, simpleReady, mirrors: mirrors.length}; }, hold(g) { grade = g; tooMuch = g + 1; size(); }, open: () => { ready = true; open(); }};
