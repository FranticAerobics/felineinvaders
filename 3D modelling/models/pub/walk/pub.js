// The Reliaburger pub, to walk through. Metres; z is up, as in the Blender file the house comes from (scripts/pub).
import * as THREE from 'three';

const $ = id => document.getElementById(id), canvas = $('view'), still = matchMedia('(prefers-reduced-motion:reduce)').matches;
const W = 11, D = 14.6, SALOON = 7.6, HOUSE = 7.2, WING = 11.65, CELLAR = -3.25, ROOMS = 3.3, ATTIC = 6.3, HATCH = [5.5, 6.45], EYE = 1.62;
const phone = matchMedia('(pointer:coarse)').matches && Math.min(screen.width, screen.height) < 900, FINE = phone ? 's' : 'l';

// what each place is called, where one arrives, which way one looks (degrees, 0 = along the front to the right, 90 = away from the street)
const PLACES = {
  street: ['Outside', 3.2, -7.2, 0, 74], bar: ['The bar', 5.5, 1.0, 0, 96], back: ['The back room', 2.6, 8.35, 0, 140], hall: ['The hall', 4.1, 13.9, 0, -88], toilets: ['The toilets', 2.5, 12.75, 0, 196], kitchen: ['The kitchen', 6.6, 13.2, 0, -50],
  workshop: ['The workshop', 2.2, 6.9, CELLAR, -38], beer: ['The beer cellar', 3.4, 12.6, CELLAR, 225], corridor: ['The corridor', 1.2, 6.4, ROOMS, 0], miko: ["Miko's room", 4.4, 5.0, ROOMS, 232], theirs: ["Mark and Aleksandra's room", 6.4, 5.0, ROOMS, -50], attic: ['The attic', 7.4, 4.6, ATTIC, 205]};
const DOWN = ['bar', 'hall', 'back', 'kitchen', 'toilets', 'street', 'corridor', 'Gravy'], UP = ['corridor', 'miko', 'theirs', 'hall', 'street', 'attic'];
const SEEN = {street: ['street', 'bar', 'back', 'hall', 'kitchen', 'miko', 'theirs', 'Gravy'], bar: DOWN, back: DOWN, hall: [...DOWN, 'workshop', 'beer'], toilets: DOWN, kitchen: DOWN, workshop: ['workshop', 'beer', 'hall', 'street'], beer: ['beer', 'workshop', 'hall'], corridor: UP, miko: UP, theirs: UP, attic: ['attic', 'corridor', 'street']};
const FIRST = ['street', 'bar', 'hall', 'Gravy', 'back', 'kitchen', 'toilets', 'corridor', 'workshop', 'beer', 'miko', 'theirs', 'attic'], day = z => ['miko', 'theirs', 'corridor', 'attic'].includes(z);

function zone(x, y, z) {
  if (x < -.9 || x > W + .06 || y < -.06 || y > D + .06) return 'street';
  if (z < -.3) return y < SALOON + .3 ? 'workshop' : 'beer';
  if (z >= ATTIC - .13) return 'attic';
  if (z >= ROOMS - .16) return y < 5.675 ? (x < 5.475 ? 'miko' : 'theirs') : 'corridor';
  if (y < SALOON + .075) return 'bar';
  if (x >= 5.62) return 'kitchen';
  return x >= 3.375 ? 'hall' : y < 11.575 ? 'back' : 'toilets';
}

// ---- the picture ----

const renderer = new THREE.WebGLRenderer({canvas, antialias: true, powerPreference: 'high-performance'}); renderer.toneMapping = THREE.NoToneMapping; let fine = Math.min(devicePixelRatio, phone ? 1.75 : 2), slow = 0; renderer.setPixelRatio(fine);
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(62, 1, .04, 400); camera.up.set(0, 0, 1);
const size = () => { const w = innerWidth, h = innerHeight; renderer.setSize(w, h, false); camera.aspect = w / h; camera.fov = w < h ? 76 : 62; camera.updateProjectionMatrix(); }; addEventListener('resize', size); size();

const clock = {value: 0}, light = {value: 0}, inside = {value: 0};              // light: 0 in the evening, 1 by day. Inside, a gap between two boards is dark and not a piece of sky
const sky = new THREE.Mesh(new THREE.SphereGeometry(300, 32, 20), new THREE.ShaderMaterial({side: THREE.BackSide, depthWrite: false, uniforms: {day: light, inside}, vertexShader: 'varying float h;void main(){h=normalize(position).z;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader: 'varying float h;uniform float day,inside;void main(){float t=smoothstep(-.02,.62,h);vec3 e=mix(vec3(.42,.35,.50),vec3(.09,.25,.43),t),d=mix(vec3(.90,.91,.90),vec3(.70,.79,.87),t);gl_FragColor=vec4(mix(vec3(.035,.032,.03),mix(e,d,day),smoothstep(mix(-.13,-.004,inside),.004,h-inside*.16)),1.);}'})); sky.geometry.rotateX(Math.PI / 2); sky.renderOrder = -9; scene.add(sky);

function city() {                                                             // glass towers behind the roofs, one window a pixel or two
  const paint = lit => { const c = document.createElement('canvas'); c.width = 64; c.height = 128; const g = c.getContext('2d'); g.fillStyle = lit ? '#141c2c' : '#5f7d99'; g.fillRect(0, 0, 64, 128); let s = 7; const r = () => (s = s * 16807 % 2147483647) / 2147483647; for (let y = 0; y < 32; y++) for (let x = 0; x < 16; x++) { const q = r(); g.fillStyle = lit ? (q > .72 ? '#f1d9a8' : '#1d2940') : `hsl(208 ${26 + q * 14}% ${50 + q * 16}%)`; g.fillRect(x * 4 + .6, y * 4 + 1, 2.9, 2.7); } const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; return t; };
  const night = new THREE.MeshBasicMaterial({map: paint(true)}), noon = new THREE.MeshBasicMaterial({map: paint(false)}), out = [];
  for (const [x, y, w, d, h, top] of [[-16, 118, 20, 20, 118, .45], [22, 150, 22, 18, 74, .9], [-52, 150, 28, 20, 66, 1], [52, 140, 18, 22, 92, .8], [4, 190, 16, 16, 96, .95]]) { const g = new THREE.CylinderGeometry(top * .7071, .7071, 1, 4, 1, true); g.rotateY(Math.PI / 4); g.rotateX(Math.PI / 2); const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 6, uv.getY(i) * h / 26); const m = new THREE.Mesh(g, night); m.scale.set(w, d, h); m.position.set(x, y, h / 2); scene.add(m); out.push(m); }
  return d => out.forEach(m => m.material = d ? noon : night);
}
const towers = city();

// ---- the rooms ----

const loaded = {}, meshes = [], doors = {}, dirt = {}; let rooms = [], pictures = {}, streets = [], breathing, got = 0, all = 1, need = [];
async function bytes(url, count) { for (let i = 1; ; i++) { let n = 0; try { return await bytesOnce(url, k => { n += k; count?.(k); }); } catch (e) { count?.(-n); if (i > 4) throw e; await new Promise(r => setTimeout(r, 400 * i * i)); } } }      // a weak network gets four more tries
const words = b => JSON.parse(new TextDecoder().decode(b)), unwrap = b => { const t = atob(words(b)), out = new Uint8Array(t.length); for (let i = 0; i < t.length; i++) out[i] = t.charCodeAt(i); return new Response(new Blob([out]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); };      // the shapes travel as text, zipped
async function bytesOnce(url, count) { const r = await fetch(url); if (!r.ok) throw Error(url); if (!r.body) return await r.arrayBuffer(); const parts = [], q = r.body.getReader(); let n = 0; for (;;) { const {done, value} = await q.read(); if (done) break; parts.push(value); n += value.length; count?.(value.length); } const out = new Uint8Array(n); let at = 0; for (const p of parts) { out.set(p, at); at += p.length; } return out.buffer; }
async function texture(name, count) { const b = await bytes(`${name}-${FINE}.webp`, count), img = new Image(); img.src = URL.createObjectURL(new Blob([b], {type: 'image/webp'})); await img.decode(); const t = new THREE.Texture(img); t.colorSpace = THREE.SRGBColorSpace; t.flipY = true; t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); t.needsUpdate = true; return t; }

const GLASS = {transparent: true, depthWrite: false, side: THREE.DoubleSide, premultipliedAlpha: true, vertexShader: 'attribute vec4 tint;attribute vec4 facing;varying vec4 c;varying vec3 n,v;void main(){c=tint;n=normalize(facing.xyz);vec4 w=modelMatrix*vec4(position,1.);v=cameraPosition-w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}',
  fragmentShader: 'varying vec4 c;varying vec3 n,v;void main(){float f=pow(1.-abs(dot(normalize(n),normalize(v))),3.5);float a=c.a;gl_FragColor=vec4(c.rgb*a*.55+vec3(1.,.93,.82)*f*.30,clamp(a+f*.10,0.,1.));}'};
const FLAME = {transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: {t: clock}, vertexShader: 'attribute vec4 facing;uniform float t;varying vec3 n,v;void main(){vec4 w=modelMatrix*vec4(position,1.);float big=step(w.x,.4)*step(w.z,2.)*step(0.,w.z);float a=mix(.003,.014,big);w.x+=a*sin(t*7.+w.z*26.+w.y*9.);w.y+=a*sin(t*8.3+w.z*31.+w.x*7.);w.z+=a*.8*sin(t*6.1+w.y*17.);n=normalize(facing.xyz);v=cameraPosition-w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}',
  fragmentShader: 'varying vec3 n,v;void main(){float f=smoothstep(.1,.85,abs(dot(normalize(n),normalize(v))));gl_FragColor=vec4(mix(vec3(1.,.60,.27),vec3(1.,.94,.82),f),mix(.55,.97,f));}'};

async function unpack(m, packed) {                                             // web.py (squeeze) backwards: bytes apart, differences, corners, triangles
  const s = new Uint8Array(await unwrap(packed)), c = m.corners, wide = m.kind === 'room' ? 6 : 8, n = m.triangles * 3, out = new ArrayBuffer(c * wide * 2 + n * 4), v = new Uint16Array(out, 0, c * wide), q = new Uint32Array(out, c * wide * 2, n);
  for (let w = 0; w < wide; w++) for (let k = 0, a = 0, lo = 2 * w * c, hi = lo + c; k < c; k++) v[k * wide + w] = a = a + s[lo + k] + (s[hi + k] << 8) & 65535;
  for (let k = 0, a = 0, p = c * wide * 2; k < n; k++) q[k] = a = a + (s[p + k] | s[p + n + k] << 8 | s[p + 2 * n + k] << 16 | s[p + 3 * n + k] << 24);
  return out;
}

function shape(m, buffer) {
  const g = new THREE.BufferGeometry(), look = m.kind !== 'room', wide = look ? 16 : 12, end = m.corners * wide;
  if (look) { const p = new THREE.InterleavedBuffer(new Uint16Array(buffer, 0, m.corners * 8), 8), n = new THREE.InterleavedBuffer(new Int8Array(buffer, 0, end), 16), c = new THREE.InterleavedBuffer(new Uint8Array(buffer, 0, end), 16); g.setAttribute('position', new THREE.InterleavedBufferAttribute(p, 3, 0, true)); g.setAttribute('facing', new THREE.InterleavedBufferAttribute(n, 4, 8, true)); g.setAttribute('tint', new THREE.InterleavedBufferAttribute(c, 4, 12, true)); }
  else { const p = new THREE.InterleavedBuffer(new Uint16Array(buffer, 0, m.corners * 6), 6); g.setAttribute('position', new THREE.InterleavedBufferAttribute(p, 3, 0, true)); g.setAttribute('uv', new THREE.InterleavedBufferAttribute(p, 2, 4, true)); }
  g.setIndex(new THREE.BufferAttribute(new Uint32Array(buffer, end, m.triangles * 3), 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(.5, .5, .5), .87); return g;
}

async function room(name, count) {
  if (loaded[name]) return loaded[name];
  return loaded[name] = (async () => {
    await Promise.all(rooms.filter(m => m.room === name).map(async m => {
      const [b, t, t2] = await Promise.all([bytes(m.file, count), m.kind === 'room' ? texture(name === 'street' ? m.picture + '-evening' : m.picture, count) : 0, name === 'street' && m.kind === 'room' ? texture(m.picture + '-day', count) : 0]);
      const mat = m.kind === 'room' ? new THREE.MeshBasicMaterial({map: t, side: THREE.DoubleSide}) : new THREE.ShaderMaterial(m.kind === 'glass' ? GLASS : FLAME), o = new THREE.Mesh(shape(m, await unpack(m, b)), mat); o.scale.set(...m.size); o.position.set(...m.low); o.userData = m; o.renderOrder = m.kind === 'room' ? 0 : 2;
      if (t2) streets.push({mat, evening: t, day: t2});
      if (m.leaf) { const [x, y, z, a] = m.leaf, h = new THREE.Group(); h.position.set(x, y, z); h.add(o); scene.add(h); doors[m.name] = {h, x, y, z, a: a * Math.PI / 180, open: 0}; } else scene.add(o);
      if (name === 'Gravy') breathing = o;
      meshes.push(o); o.visible = false; renderer.compile?.(o, camera, scene);
    })); loaded[name].done = true; where = '';
  })();
}

// ---- walking ----

let step = .07, cells = new Map(), where = '', climbing = null; const me = {x: 3.2, y: -7.2, z: 0, eye: EYE, yaw: Math.PI / 2, pitch: .06, sway: 0}, keys = new Set(), push = {x: 0, y: 0};
const key = (i, j) => (i + 500) * 4096 + j + 500, floor = (x, y, z) => { let best = null; for (const h of cells.get(key(Math.round(x / step), Math.round(y / step))) || []) if (Math.abs(h - z) < .34 && (best === null || Math.abs(h - z) < Math.abs(best - z))) best = h; return best; };
function nearest(x, y, z) { let b = null, far = 1e9; for (const [k, hs] of cells) for (const h of hs) { if (Math.abs(h - z) > .6) continue; const X = (Math.floor(k / 4096) - 500) * step, Y = (k % 4096 - 500) * step, d = (X - x) ** 2 + (Y - y) ** 2; if (d < far) { far = d; b = [X, Y, h]; } } return b || [x, y, z]; }
function go(name, look = true) { const p = PLACES[name]; if (!p) return; [me.x, me.y, me.z] = nearest(p[1], p[2], p[3]); me.foot = me.z; if (look) { me.yaw = p[4] * Math.PI / 180; me.pitch = name === 'street' ? .17 : -.04; } where = ''; }
function walk(dt) {
  let f = push.y, s = push.x; const k = q => q.some(n => keys.has(n)) ? 1 : 0; f += k(['KeyW', 'ArrowUp']) - k(['KeyS', 'ArrowDown']); s += k(['KeyD']) - k(['KeyA']); me.yaw += (k(['ArrowLeft', 'KeyQ']) - k(['ArrowRight', 'KeyE'])) * 1.9 * dt;
  const n = Math.hypot(f, s); if (n < .05) return; const v = (keys.has('ShiftLeft') || keys.has('ShiftRight') ? 3.4 : 1.95) * Math.min(1, n) * dt, a = me.yaw + Math.atan2(-s, f);
  for (const t of [0, .4, -.4, .8, -.8, 1.2, -1.2]) { const c = Math.cos(t) * v, x = me.x + Math.cos(a + t) * c, y = me.y + Math.sin(a + t) * c, h = floor(x, y, me.z); if (h !== null) { me.x = x; me.y = y; me.z = h; me.sway += c; return; } }
  for (let d = .07; d < .6; d += .07) for (const q of [1, -1]) {                // stuck at a door post: is there a way through a little to the side? Then drift towards it
    const at = e => [me.x - Math.sin(a) * q * e, me.y + Math.cos(a) * q * e]; let free = true; for (let e = .07; e < d + .01 && free; e += .07) free = floor(...at(e), me.z) !== null;
    const [px, py] = at(d); for (let e = .07; e < .5 && free; e += .07) free = floor(px + Math.cos(a) * e, py + Math.sin(a) * e, me.z) !== null;
    if (!free) continue;
    const [x, y] = at(Math.min(v * .7, d)), h = floor(x, y, me.z); if (h !== null) { me.x = x; me.y = y; me.z = h; me.sway += v * .5; } return;
  }
}

function place() {
  const z = zone(me.x, me.y, me.z + .5); if (z === where) return; const first = where === '', old = where; where = z; const d = day(z); light.value = d ? 1 : 0; inside.value = z === 'street' || d ? 0 : 1; towers(d); for (const s of streets) s.mat.map = d ? s.day : s.evening;
  const see = SEEN[z]; for (const o of meshes) { const r = o.userData.room, leaf = o.userData.leaf, v = leaf ? !d && see.includes('bar') : see.includes(r); if (o.visible && !v && phone && o.material.map) o.material.map.dispose(); o.visible = v; }
  $('room').textContent = PLACES[z][0]; if (!loaded[z]?.done && rooms.length) { say(`${PLACES[z][0]} is still on its way`, 60000); room(z).then(() => say('')); } else if (!first || old) say('');
}

let quiet; const say = (t, ms = 5000) => { clearTimeout(quiet); if (!t) return $('hint').classList.remove('on'); $('hint').textContent = t; $('hint').classList.add('on'); quiet = setTimeout(() => $('hint').classList.remove('on'), ms); };

function ladder() {
  const near = Math.hypot(me.x - HATCH[0], me.y - HATCH[1]) < 1.7, up = where === 'corridor' && near, down = where === 'attic' && near; climbing = up ? 'attic' : down ? 'corridor' : null; const b = $('climb'); if (b.hidden === !climbing) return; b.hidden = !climbing; if (climbing) b.textContent = up ? 'Up the ladder' : 'Down the ladder';
}
const climb = () => { if (!climbing) return; const z = climbing === 'attic' ? ATTIC : ROOMS; [me.x, me.y, me.z] = nearest(climbing === 'attic' ? 6.6 : 4.5, climbing === 'attic' ? 5.4 : 6.4, z); me.foot = me.z; where = ''; };

let last = performance.now(), on = false;
function frame(now) {
  slow = Object.values(loaded).some(q => !q.done) ? -1000 : Math.max(Math.min(0, slow), slow + Math.min(100, now - last) - 42); if (slow > 1500 && fine > .75) { slow = 0; fine = Math.max(.75, fine * .8); renderer.setPixelRatio(fine); size(); }      // a slow machine gets fewer dots, not a slideshow
  const dt = Math.min(.05, (now - last) / 1000); last = now; clock.value = still ? 0 : now / 1000; if (on) walk(dt); place(); ladder();
  me.foot = me.foot === undefined ? me.z : me.foot + (me.z - me.foot) * Math.min(1, dt * 11); const bob = still ? 0 : Math.sin(me.sway * 5.2) * .012; camera.position.set(me.x, me.y, me.foot + me.eye + bob); sky.position.copy(camera.position);
  const c = Math.cos(me.pitch); camera.lookAt(camera.position.x + Math.cos(me.yaw) * c, camera.position.y + Math.sin(me.yaw) * c, camera.position.z + Math.sin(me.pitch));
  for (const d of Object.values(doors)) { const open = Math.abs(d.z - me.z) < 1 && Math.hypot(d.x - me.x, d.y + .35 - me.y) < 1.55 ? 1 : 0; d.open += (open - d.open) * Math.min(1, dt * 4.5); d.h.rotation.z = d.a * d.open; }
  if (breathing && !still) { const m = breathing.userData; breathing.scale.z = m.size[2] * (1 + .011 * Math.sin(now / 900)); }
  renderer.render(scene, camera); requestAnimationFrame(frame);
}

// ---- hands ----

addEventListener('keydown', e => { if ($('plans').open || e.metaKey || e.ctrlKey || e.altKey) return; if (e.code === 'KeyM') return map(); if ((e.code === 'Enter' || e.code === 'Space') && climbing && document.activeElement === canvas) return climb(); if (/^(Arrow|Key[WASDQE]|Shift)/.test(e.code)) { if (e.code.startsWith('Arrow')) e.preventDefault(); keys.add(e.code); } });
addEventListener('keyup', e => keys.delete(e.code)); addEventListener('blur', () => keys.clear());
const fingers = new Map(), look = (dx, dy, q) => { me.yaw -= dx * q; me.pitch = Math.max(-1.35, Math.min(1.35, me.pitch - dy * q)); };
canvas.addEventListener('pointerdown', e => {
  canvas.focus({preventScroll: true}); canvas.setPointerCapture(e.pointerId); const thumb = e.pointerType === 'touch' && e.clientX < innerWidth * .45 && ![...fingers.values()].some(f => f.thumb); fingers.set(e.pointerId, {x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, thumb});
  if (thumb) { const s = $('stick'); s.hidden = false; s.style.left = e.clientX + 'px'; s.style.top = e.clientY + 'px'; s.firstElementChild.style.transform = ''; }
});
canvas.addEventListener('pointermove', e => {
  if (document.pointerLockElement === canvas) return look(e.movementX, e.movementY, .0023); const f = fingers.get(e.pointerId); if (!f) return;
  if (f.thumb) { let x = e.clientX - f.x0, y = e.clientY - f.y0; const n = Math.hypot(x, y), m = Math.min(1, 46 / (n || 1)); x *= m; y *= m; push.x = x / 46; push.y = -y / 46; $('stick').firstElementChild.style.transform = `translate(${x}px,${y}px)`; } else look(e.clientX - f.x, e.clientY - f.y, e.pointerType === 'touch' ? .0056 : .0042);
  f.x = e.clientX; f.y = e.clientY;
});
const up = e => { const f = fingers.get(e.pointerId); if (f?.thumb) { push.x = push.y = 0; $('stick').hidden = true; } fingers.delete(e.pointerId); }; canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
canvas.addEventListener('dblclick', () => { try { canvas.requestPointerLock?.()?.catch?.(() => {}); } catch { /* not allowed here: dragging works */ } });
$('climb').addEventListener('click', () => { climb(); canvas.focus(); });

// ---- the map ----

const FLOORS = [['Ground floor', 'plan-bar', ['bar', 'back', 'kitchen', 'toilets', 'hall'], z => z > -.5 && z < 2.5], ['First floor', 'plan-rooms', ['miko', 'theirs', 'corridor'], z => z >= 2.5 && z < 5.5], ['Attic', 'plan-attic', ['attic'], z => z >= 5.5], ['Cellar', 'plan-cellar', ['workshop', 'beer'], z => z <= -.5]], AT = {bar: [5.5, 2.9], back: [1.65, 9.6], kitchen: [8.4, 11.2], toilets: [1.65, 13.0], hall: [4.6, 9.8], miko: [2.7, 2.9], theirs: [8.3, 2.9], corridor: [5.5, 6.4], attic: [5.5, 3.6], workshop: [5.5, 3.8], beer: [2.3, 10.8]}, SHORT = {miko: 'Miko', theirs: 'Mark and Aleksandra', back: 'Back room', toilets: 'Toilets', hall: 'Hall', kitchen: 'Kitchen', bar: 'Bar', corridor: 'Corridor', attic: 'Attic', workshop: 'Workshop', beer: 'Beer cellar'};
const spot = (x, y) => `left:${((x - 5.5) / 12.72 + .5) * 100}%;top:${(.5 - (y - 7.13) / 15.9) * 100}%`;
function map() {
  $('floors').innerHTML = FLOORS.map(([n, p, r, is]) => `<figure><figcaption>${n}</figcaption><div class="plan"><img src="${p}.webp" width="1200" height="1500" alt="${n}, seen from above without its ceiling">${r.map(q => `<button data-go="${q}" style="${spot(...AT[q])}">${SHORT[q]}</button>`).join('')}${is(me.z) && me.y > -.8 ? `<i style="${spot(me.x, me.y)}" title="You are here"></i>` : ''}</div></figure>`).join(''); $('plans').showModal();
}
$('map').addEventListener('click', map); $('shut').addEventListener('click', () => $('plans').close()); $('plans').addEventListener('close', () => canvas.focus());
$('floors').addEventListener('click', e => { const n = e.target.dataset?.go; if (n) { go(n); $('plans').close(); } });

// ---- opening time ----

const enter = $('enter'); let ready = false;
function open() { if (!ready) return; on = true; $('door').classList.add('gone'); setTimeout(() => $('door').remove(), 1000); canvas.focus(); say(phone || matchMedia('(pointer:coarse)').matches ? 'Left thumb walks, right thumb looks' : 'Walk with W A S D or the arrow keys. Drag to look around.', 9000); }
enter.addEventListener('click', open);
(async () => {
  try {
    const [r, s, w] = await Promise.all([bytes('rooms.json').then(words), bytes('sizes.json').then(words), bytes('ways.shape.json').then(unwrap)]); rooms = r; pictures = s; const c = new Int16Array(w); for (let i = 0; i < c.length; i += 3) { const k = key(c[i], c[i + 1]); cells.has(k) ? cells.get(k).push(c[i + 2] / 1000) : cells.set(k, [c[i + 2] / 1000]); }
    const to = location.hash.slice(1), start = PLACES[to] ? to : 'street'; go(start); requestAnimationFrame(frame);
    need = [start, ...(start === 'street' ? ['bar'] : []), ...rooms.filter(m => m.leaf).map(m => m.room)]; all = rooms.filter(m => need.includes(m.room)).reduce((n, m) => n + m.bytes + (m.picture ? (pictures[`${m.picture}-${FINE}`] ?? 0) + (pictures[`${m.picture}-evening-${FINE}`] ?? 0) + (pictures[`${m.picture}-day-${FINE}`] ?? 0) : 0), 1);
    const count = n => { got += n; enter.style.setProperty('--done', Math.min(100, got / all * 100) + '%'); }; await Promise.all(need.map(n => room(n, count))); enter.style.setProperty('--done', '100%'); ready = true; $('how').textContent = 'The door is open'; if (start !== 'street') open();
    for (const n of FIRST) await room(n).catch(() => { delete loaded[n]; });
  } catch (e) { console.error(e); $('how').textContent = 'The pub did not load. Reload the page to try again.'; }
})();
addEventListener('hashchange', () => go(location.hash.slice(1)));
window.pub = {me, go, loaded, PLACES, renderer, scene, camera, open: () => { ready = true; open(); }};
