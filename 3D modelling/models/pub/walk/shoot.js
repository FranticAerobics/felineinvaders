// The camera: it floats, has four lenses, an iris and a focus, takes pictures and films. The lenses behave like anamorphic ones on a 16:9 picture: lamps out of focus become upright ovals, narrower towards the rim; straight lines bow a little; bright lights draw a soft streak sideways.
// The pub counts as a model at a sixth of its size (as in scripts/pub/lens.py), so the focus is as shallow as on a real miniature set. Every picture and film carries its shot inside: scripts/pub/shot.py takes it again in the film version.
import * as THREE from 'three';
import {pass, screenful, target, Glow, FILM, shared} from './full.js';

const $ = id => document.getElementById(id), V = x => ({value: x}), clamp = (x, a, b) => Math.max(a, Math.min(b, x)), MODEL = 6, LENSES = [20, 30, 35, 120], IRIS = [2.3, 2.8, 4, 5.6, 8, 11, 16, 22], BOW = {20: .050, 30: .030, 35: .024, 120: -.004}, FPS = 24, LONGEST = 60, LEVELS = [-3.25, 0, 3.3, 6.3];
const reach = f => f.mm * (1 + .35 * f.mm / 1000 / Math.max(f.focus, .25)), half = f => 18 / reach(f), iris = f => MODEL * f.mm / 1000 / f.stop / 2;      // half the width of the picture a metre away (a lens that focuses close also draws a little nearer); how far the opening reaches from its middle, in metres of pub
const blur = f => iris(f) / (2 * half(f) * .5625 * f.focus);                      // how large something endlessly far away is drawn, as a share of the height of the picture

// for every ray another spot of the opening, another place inside the dot, another moment: evenly spread however many there are
const spread = i => { const p = 1.1347241384015194, q = k => ((i + 1) * p ** -k + .5) % 1, a = q(1) * 2 * Math.PI, r = Math.sqrt(q(2)); return {u: Math.cos(a) * r, v: Math.sin(a) * r, x: q(3) - .5, y: q(4) - .5, t: q(5)}; };

const SHAPE = 'uniform float far_,sharp;float coc(float d){return far_*(1.-sharp/max(d,.05));}float eye(vec2 l){return 1.-smoothstep(.93,1.07,length(l-(at-.5)*vec2(.98,.56)));}float noise(vec2 q){return fract(52.9829189*fract(dot(q,vec2(.06711056,.00583715))));}';
class Bench {                                                                 // where a picture is developed
  constructor(w, h) {
    this.w = w; this.h = h; const F = shared.full32 ? THREE.FloatType : THREE.HalfFloatType, sum = () => target(w, h, {type: F, magFilter: THREE.NearestFilter, minFilter: THREE.NearestFilter}); this.one = target(w, h, {depthBuffer: true}); this.a = sum(); this.b = sum(); this.mean = target(w, h); this.glow = new Glow(); this.n = 0;
    this.add_ = screenful(`uniform sampler2D map,old;uniform vec2 lens;uniform float fill,first;${SHAPE}
      void main(){float c0=coc(texture2D(map,at).a),turn=noise(gl_FragCoord.xy)*6.2832;vec3 c=vec3(0.);float n=0.;for(int i=0;i<7;i++){float a=float(i)*2.39996+turn;vec2 o=sqrt(float(i)/6.5)*fill*vec2(cos(a),sin(a));vec4 q=texture2D(map,at+o*c0*vec2(.28125,1.));float w=eye(lens+o)*(i==0?1.:clamp(abs(coc(q.a))/max(abs(c0),1e-5)*2.5-1.,0.,1.));c+=q.rgb*w;n+=w;}gl_FragColor=first>.5?vec4(c,n):texture2D(old,at)+vec4(c,n);}`, {map: V(null), old: V(null), lens: V(new THREE.Vector2()), fill: V(.2), first: V(1), far_: V(0), sharp: V(1)});
    this.even = screenful('uniform sampler2D map;void main(){vec4 q=texture2D(map,at);gl_FragColor=vec4(q.rgb/max(q.a,1e-4),1.);}', {map: V(null)});
    this.last = screenful(`uniform sampler2D map,glow,wide;uniform float bow,time,flip,grain;${FILM}float speck(vec2 q){return fract(sin(dot(q,vec2(12.9898,78.233))+time)*43758.5453);}
      void main(){vec2 p=(flip>.5?vec2(at.x,1.-at.y):at)-.5;float r=dot(p*vec2(1.,.5625),p*vec2(1.,.5625))*4.;vec2 b=p*(1.+bow*(r-1.316)),e=b*.0010*r;vec3 c=vec3(texture2D(map,.5+b+e).r,texture2D(map,.5+b).g,texture2D(map,.5+b-e).b);
      c+=texture2D(glow,.5+b).rgb*.075+texture2D(wide,.5+b).rgb*vec3(.80,.90,1.)*.085;c*=mix(1.,.70,smoothstep(.30,1.45,r))*vec3(1.035,1.,.955);vec3 o=screen(film(c));o=mix(o,o*o*(3.-2.*o),.14);gl_FragColor=vec4(o+(speck(gl_FragCoord.xy)+speck(gl_FragCoord.xy+7.)-1.)*grain,1.);}`, {map: V(null), glow: V(null), wide: V(null), bow: V(0), time: V(0), flip: V(0), grain: V(.016)});
  }
  add(renderer, from, f, lens, fill) { const u = this.add_.uniforms; u.map.value = from.texture; u.old.value = this.a.texture; u.first.value = this.n ? 0 : 1; u.lens.value.set(lens.u, lens.v); u.fill.value = fill; u.far_.value = blur(f); u.sharp.value = f.focus; pass(renderer, this.add_, this.b); [this.a, this.b] = [this.b, this.a]; this.n++; }
  finish(renderer, f, to, flip = 0) { this.even.uniforms.map.value = this.a.texture; pass(renderer, this.even, this.mean); this.show(renderer, this.mean, f, to, flip); }
  show(renderer, from, f, to, flip = 0) { const [g, w] = this.glow.make(renderer, from, true), u = this.last.uniforms; u.map.value = from.texture; u.glow.value = g; u.wide.value = w; u.bow.value = BOW[f.mm] ?? .02; u.time.value = (shared.time.value * 24 | 0) % 97 * .37; u.flip.value = flip; pass(renderer, this.last, to); }
  dispose() { for (const t of [this.one, this.a, this.b, this.mean]) t.dispose(); this.glow.fit(8, 8); }
}

const TABLE = Uint32Array.from({length: 256}, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ n >>> 1 : n >>> 1; return n >>> 0; }), crc = b => { let c = ~0; for (const x of b) c = TABLE[(c ^ x) & 255] ^ c >>> 8; return ~c >>> 0; };
async function signed(blob, shot) {                                             // the shot travels inside the picture (a text field of the PNG) or the film (an empty box at its end)
  const b = new Uint8Array(await blob.arrayBuffer()), text = new TextEncoder().encode(JSON.stringify(shot)), be = (a, at, n) => new DataView(a.buffer).setUint32(at, n); if (blob.type !== 'image/png') { const h = new Uint8Array(8); be(h, 0, text.length + 8); h.set([102, 114, 101, 101], 4); return new Blob([b, h, text], {type: blob.type}); }
  const word = new TextEncoder().encode('tEXtshot\0'), body = new Uint8Array(word.length + text.length), h = new Uint8Array(4), t = new Uint8Array(4); body.set(word); body.set(text, word.length); be(h, 0, body.length - 4); be(t, 0, crc(body)); return new Blob([b.subarray(0, 33), h, body, t, b.subarray(33)], {type: blob.type});
}

export class Shoot {
  constructor(api) {
    Object.assign(this, api); this.on = false; this.at = {x: 0, y: 0, z: 0, yaw: 0, pitch: 0, mm: 35, stop: 5.6, focus: 2}; this.want = {yaw: 0, pitch: 0, focus: 2}; this.v = [0, 0, 0]; this.spot = null; this.auto = true; this.taken = []; this.n = 0; this.cam = new THREE.PerspectiveCamera(50, 16 / 9, .03, 400); this.cam.up.set(0, 0, 1); this.dot = null; shared.full32 = this.renderer.extensions.has('EXT_color_buffer_float');
    this.quick = screenful(`uniform sampler2D map;uniform float most;${SHAPE}
      void main(){vec4 me=texture2D(map,at);float c0=coc(me.a),a0=abs(c0),low=.0009,turn=noise(gl_FragCoord.xy)*6.2832;float w0=1./max(a0*a0,low*low);vec3 c=me.rgb*w0;float n=w0;
      for(int i=0;i<TAPS;i++){float a=float(i)*2.39996+turn,r=sqrt((float(i)+.5)/float(TAPS));vec2 o=r*vec2(cos(a),sin(a));vec4 q=texture2D(map,at+o*most*vec2(.28125,1.));float cs=coc(q.a),s=abs(cs);if(q.a>me.a)s=min(s,a0*1.3);float w=smoothstep(r*most-most*.16,r*most+most*.04,s)*eye(o*most/max(s,low)*sign(cs))/max(s*s,low*low);c+=q.rgb*w;n+=w;}gl_FragColor=vec4(c/n,1.);}`.replaceAll('TAPS', this.phone ? '26' : '64'), {map: V(null), most: V(.05), far_: V(0), sharp: V(1)});
    const click = (id, f) => $(id).addEventListener('click', () => { f(); this.renderer.domElement.focus(); }); for (const b of document.querySelectorAll('[data-mm]')) b.addEventListener('click', () => { this.lens(+b.dataset.mm); this.renderer.domElement.focus(); });
    click('wider', () => this.iris(-1)); click('narrower', () => this.iris(1)); click('sharp', () => this.own()); click('snap', () => this.snap()); click('record', () => this.record()); click('leave', () => this.stopFilming()); $('shelf').addEventListener('click', () => this.album()); $('planfilm').addEventListener('click', () => this.map()); $('put').addEventListener('click', () => $('shots').close()); $('shots').addEventListener('close', () => { for (const v of $('album').querySelectorAll('video')) v.pause(); this.renderer.domElement.focus(); });
    for (const [id, z] of [['higher', 1], ['lower', -1]]) { const b = $(id); b.addEventListener('pointerdown', e => { b.setPointerCapture(e.pointerId); this.push.z = z; }); for (const n of ['pointerup', 'pointercancel']) b.addEventListener(n, () => this.push.z = 0); }
    window.claude?.use?.('downloads').then(d => this.saver = d).catch(() => {});
  }

  // ---- on and off ----
  start(p) { this.on = true; document.body.classList.add('filming'); $('rig').hidden = false; $('lift').hidden = !this.touch; this.stand(p.x, p.y, p.z, p.yaw, p.pitch); this.auto = true; this.spot = null; this.fit(); this.signs(); this.say(this.touch ? 'Left thumb flies, right thumb looks. Tap what should be sharp.' : 'Fly with W A S D, Q and E for down and up. Click what should be sharp.', 9000); }
  stand(x, y, z, yaw, pitch) { Object.assign(this.at, {x, y, z, yaw, pitch}); Object.assign(this.want, {yaw, pitch}); this.v = [0, 0, 0]; this.spot = null; this.auto = true; this.age = 0; }
  stopFilming() { if (this.busy) { this.cancel = true; return; } if (this.reel) { this.reel = null; } this.on = false; document.body.classList.remove('filming'); $('rig').hidden = $('lift').hidden = $('mark').hidden = true; const c = this.renderer.domElement; c.style.cssText = ''; this.desk?.dispose(); this.live?.dispose(); this.desk = this.live = null; this.leave(this.at.x, this.at.y, this.at.z); this.left(); }
  fit() {                                                                     // the picture stays 16:9; the buttons stand below it, never on it
    if (!this.on) return; const W = innerWidth, H = innerHeight, rig = $('rig').offsetHeight, tall = H > W, room = H - rig, w = Math.floor(Math.min(W, room * 16 / 9)), h = Math.floor(w * 9 / 16), c = this.renderer.domElement; this.box = [Math.round((W - w) / 2), tall && this.touch ? Math.round(Math.min(64, (room - h) / 3)) : Math.round((room - h) / 2), w, h]; const [l, t] = this.box; c.style.cssText = `left:${l}px;top:${t}px;width:${w}px;height:${h}px`; document.body.classList.toggle('tall', tall && this.touch); document.body.style.setProperty('--below', t + h + 'px'); document.body.style.setProperty('--rig', H - t - h + 'px'); $('lift').style.top = (tall ? t + h + 14 : t + h / 2 - 54) + 'px';
    const d = Math.min(devicePixelRatio, this.phone ? 1.5 : 2, 1920 / w), q = Math.min(1, this.slow || 1); this.renderer.setPixelRatio(d * q); this.renderer.setSize(w, h, false); const s = new THREE.Vector2(); this.renderer.getDrawingBufferSize(s); if (this.desk?.w !== s.x || this.desk?.h !== s.y) { this.desk?.dispose(); this.live?.dispose(); this.desk = new Bench(s.x, s.y); this.live = target(s.x, s.y, {depthBuffer: true, samples: this.phone ? 0 : 4}); } this.age = 0;
  }

  // ---- lens, iris, focus ----
  lens(mm) { this.at.mm = mm; if (!this.chosen) this.at.stop = mm === 120 ? 11 : 5.6; this.age = 0; this.signs(); }
  iris(d) { this.chosen = true; this.at.stop = IRIS[clamp(IRIS.indexOf(this.at.stop) + d, 0, IRIS.length - 1)]; this.age = 0; this.signs(); }
  own() { this.auto = !this.auto; this.spot = null; this.age = 0; this.signs(); }
  pull(d) { this.auto = false; this.spot = null; this.want.focus = clamp(this.want.focus * Math.exp(clamp(d, -120, 120) * .0016), .15, 60); this.signs(); }
  tap(X, Y) { if (this.busy) return; const [l, t, w, h] = this.box, u = (X - l) / w, v = (Y - t) / h; if (u < 0 || u > 1 || v < 0 || v > 1) return; const p = [u - .5, v - .5], r = (p[0] ** 2 + (p[1] * .5625) ** 2) * 4, b = 1 + (BOW[this.at.mm] ?? .02) * (r - 1.316), d = this.depth(.5 + p[0] * b, .5 + p[1] * b); if (!(d < 200)) return; const q = this.ray(.5 + p[0] * b, .5 + p[1] * b); this.auto = false; this.spot = q.map((e, i) => [this.at.x, this.at.y, this.at.z][i] + e * d); this.signs(); const m = $('mark'); m.hidden = false; m.style.left = X + 'px'; m.style.top = Y + 'px'; m.classList.remove('on'); void m.offsetWidth; m.classList.add('on'); }
  ray(u, v) { const {yaw: a, pitch: p} = this.at, t = half(this.at), x = (u - .5) * 2 * t, y = (.5 - v) * 2 * t * .5625, c = Math.cos(p), s = Math.sin(p); return [Math.cos(a) * c + Math.sin(a) * x - Math.cos(a) * s * y, Math.sin(a) * c - Math.cos(a) * x - Math.sin(a) * s * y, s + c * y]; }      // as long as it takes to get one metre forward
  depth(u, v) {                                                               // how far away is the thing at this spot of the picture? One dot is drawn and read, glass counts too
    const {renderer: R, scene} = this; this.dot ||= target(1, 1, {type: shared.full32 ? THREE.FloatType : THREE.HalfFloatType, depthBuffer: true, magFilter: THREE.NearestFilter, minFilter: THREE.NearestFilter}); this.aim(this.at, {u: 0, v: 0, x: 0, y: 0}, 1, 1, [u, v]); const glass = []; scene.traverseVisible(o => { if (o.material?.transparent) { glass.push([o.material, o.material.blending]); o.material.blending = THREE.NoBlending; o.material.depthWrite = true; } });
    shared.raw.value = 1; const was = shared.probing.value; shared.probing.value = 2; R.setRenderTarget(this.dot); R.render(scene, this.cam); shared.probing.value = was; shared.raw.value = 0; for (const [m, b] of glass) { m.blending = b; m.depthWrite = false; } const a = shared.full32 ? new Float32Array(4) : new Uint16Array(4); R.readRenderTargetPixels(this.dot, 0, 0, 1, 1, a); return shared.full32 ? a[3] : THREE.DataUtils.fromHalfFloat(a[3]);
  }
  aim(f, s, w, h, dot) {                                                      // the camera moved to one spot of the lens opening; what is in focus stays where it is
    const c = this.cam, a = f.yaw, p = f.pitch, cp = Math.cos(p), t = half(f), ty = t * .5625, R = iris(f), du = s.u * R / 2, dv = s.v * R, rx = Math.sin(a), ry = -Math.cos(a), ux = -Math.cos(a) * Math.sin(p), uy = -Math.sin(a) * Math.sin(p), n = .03, k = n / f.focus;
    c.position.set(f.x + rx * du + ux * dv, f.y + ry * du + uy * dv, f.z + cp * dv); c.up.set(0, 0, 1); c.lookAt(c.position.x + Math.cos(a) * cp, c.position.y + Math.sin(a) * cp, c.position.z + Math.sin(p)); let l = (-t * f.focus - du) * k, r = (t * f.focus - du) * k, b = (-ty * f.focus - dv) * k, o = (ty * f.focus - dv) * k; const jx = s.x * 2 * t * n / w, jy = s.y * 2 * ty * n / h; if (dot) { const X = (dot[0] * 2 - 1) * t * n, Y = (1 - dot[1] * 2) * ty * n, e = t * n / 900; l = X - e; r = X + e; b = Y - e; o = Y + e; }
    c.projectionMatrix.makePerspective(l + jx, r + jx, o + jy, b + jy, n, 400); c.projectionMatrixInverse.copy(c.projectionMatrix).invert(); this.sky.position.copy(c.position);
  }

  // ---- flying ----
  look(dx, dy) { const k = clamp(half(this.at) / .6, .2, 1.2); this.want.yaw -= dx * k; this.want.pitch = clamp(this.want.pitch - dy * k, -1.5, 1.5); }
  key(e) {
    if (e.repeat && !/^Arrow/.test(e.code)) return /^(Space|KeyR|Digit)/.test(e.code); const i = ['Digit1', 'Digit2', 'Digit3', 'Digit4'].indexOf(e.code); if (i >= 0) { this.lens(LENSES[i]); return true; } if (e.target.closest?.('button') && (e.code === 'Space' || e.code === 'Enter')) return true;
    if (e.code === 'Space') { e.preventDefault(); this.snap(); return true; } if (e.code === 'KeyR') { this.record(); return true; } if (e.code === 'BracketLeft' || e.code === 'BracketRight') { this.iris(e.code === 'BracketLeft' ? -1 : 1); return true; } if (e.code === 'KeyF') { this.own(); return true; } if (e.code === 'Escape' || e.code === 'KeyC') { this.stopFilming(); return true; } return false;
  }
  fly(dt) {
    const h = this.held, k = clamp(half(this.at) / .5, .22, 1), fast = h(['ShiftLeft', 'ShiftRight']) ? 3.6 : 1.25, f = clamp(this.push.y + h(['KeyW']) - h(['KeyS']), -1, 1), s = clamp(this.push.x + h(['KeyD']) - h(['KeyA']), -1, 1), z = clamp(this.push.z + h(['KeyE']) - h(['KeyQ']), -1, 1), p = this.at, w = this.want, turn = .75 * k * dt; w.yaw += (h(['ArrowLeft']) - h(['ArrowRight'])) * turn; w.pitch = clamp(w.pitch + (h(['ArrowUp']) - h(['ArrowDown'])) * turn, -1.5, 1.5);
    const c = Math.cos(p.pitch), to = [(Math.cos(p.yaw) * c * f + Math.sin(p.yaw) * s) * fast * Math.sqrt(k), (Math.sin(p.yaw) * c * f - Math.cos(p.yaw) * s) * fast * Math.sqrt(k), (Math.sin(p.pitch) * f + z * .8) * fast * Math.sqrt(k)], e = 1 - Math.exp(-dt * 3.4); let moved = false;      // heavy, like a camera on a crane: it starts and stops softly
    this.v = this.v.map((q, i) => q + (to[i] - q) * e); if (Math.hypot(...this.v) > .004) { const [vx, vy, vz] = this.v.map(q => q * dt), ok = this.free; if (ok(p.x + vx, p.y + vy, p.z + vz)) { p.x += vx; p.y += vy; p.z += vz; } else { if (ok(p.x + vx, p.y, p.z)) p.x += vx; else this.v[0] = 0; if (ok(p.x, p.y + vy, p.z)) p.y += vy; else this.v[1] = 0; if (ok(p.x, p.y, p.z + vz)) p.z += vz; else this.v[2] = 0; } moved = true; } else this.v = [0, 0, 0];
    const g = 1 - Math.exp(-dt * 9), a = w.yaw - p.yaw, b = w.pitch - p.pitch; if (Math.abs(a) + Math.abs(b) > 1e-5) { p.yaw += a * g; p.pitch += b * g; moved = true; }
    if (this.spot) { const [X, Y, Z] = this.spot; w.focus = clamp((X - p.x) * Math.cos(p.yaw) * Math.cos(p.pitch) + (Y - p.y) * Math.sin(p.yaw) * Math.cos(p.pitch) + (Z - p.z) * Math.sin(p.pitch), .12, 60); } else if (this.auto && (moved || this.age < 3) && (this.look_ = (this.look_ || 0) + 1) % 6 === 1) { const d = this.depth(.5, .5); if (d > .1) w.focus = clamp(d, .15, 60); }
    const d = Math.log(w.focus / p.focus); if (Math.abs(d) > 1e-4) { p.focus *= Math.exp(d * (1 - Math.exp(-dt * 5))); moved = true; this.signs(); } return moved;
  }

  // ---- the picture one sees while looking for it ----
  frame(now, dt, place, swing) {
    if (this.busy) return; const p = this.at, level = LEVELS.filter(q => q <= p.z + .1).pop() ?? 0, moved = this.fly(dt), R = this.renderer; if (moved || this.reel || this.alive(this.zone(p.x, p.y, p.z))) this.age = 0;      // where somebody breathes or works, time goes on
    if (!this.age) { this.clock = (this.clock || 0) + dt; this.tick(this.clock); this.him.go(dt, null); } swing(p.x, p.y, level, dt); const doors = this.doors().join(); if (doors !== this.stood) { this.stood = doors; this.age = 0; } place(p.x, p.y, p.z); shared.level.value = this.full() && this.deep ? 1 : 0;
    if (this.reel) { const t = (now - this.reel.began) / 1000; this.reel.film.push({t, clock: this.clock, him: this.him.t, ...p, doors: this.doors()}); $('record').textContent = `Stop 0:${String(Math.floor(t)).padStart(2, '0')}`; if (t > LONGEST) this.record(); }
    if (!this.deep) { this.aim(p, {u: 0, v: 0, x: 0, y: 0}, 1, 1); R.setRenderTarget(null); R.render(this.scene, this.cam); this.age = 1; return; }
    if (this.age < 4) {                                                       // moving: one picture, blurred quickly
      this.aim(p, {u: 0, v: 0, x: 0, y: 0}, 1, 1); this.draw(this.live); const u = this.quick.uniforms, near = iris(p) / (2 * half(p) * .5625) * Math.abs(1 / p.focus - 1 / Math.max(.35, p.focus * .4)); u.map.value = this.live.texture; u.far_.value = blur(p); u.sharp.value = p.focus; u.most.value = clamp(Math.max(blur(p), near), .0012, .085); pass(R, this.quick, this.desk.mean); this.desk.show(R, this.desk.mean, p, null); this.desk.n = 0; this.pace(dt);
    } else if (this.desk.n < 384) { for (let i = 0; i < (this.phone ? 2 : 4); i++) this.ray_(this.desk, p, this.desk.n, 384); if (this.desk.n >= 20) this.desk.finish(R, p, null); }      // standing still: ray by ray, as through real glass, then the machine rests
    this.age++;
  }
  pace(dt) { const ms = dt * 1000; this.beat = (this.beat ?? 16) + (ms - (this.beat ?? 16)) * .05; this.calm = (this.calm || 0) + 1; if (this.calm > 50 && this.beat > 30 && (this.slow || 1) > .5) { this.slow = (this.slow || 1) * .8; this.calm = 0; this.beat = 16; this.fit(); } }
  draw(to) { shared.raw.value = 1; this.renderer.setRenderTarget(to); this.renderer.render(this.scene, this.cam); shared.raw.value = 0; }
  ray_(bench, f, i, of) { const s = spread(i); this.aim(f, s, bench.w, bench.h); this.draw(bench.one); bench.add(this.renderer, bench.one, f, s, 1.2 / Math.sqrt(of)); }

  // ---- taking pictures ----
  shot(name, frames) { return {name, room: this.zone(this.at.x, this.at.y, this.at.z), mm: frames[0].mm, stop: this.at.stop, squeeze: 2, him: frames.map(f => +(f.him ?? this.him.t).toFixed(3)), clock: frames.map(f => +(f.clock ?? this.clock ?? 0).toFixed(3)), frames: frames.map(f => [f.x, f.y, f.z, f.yaw * 180 / Math.PI, f.pitch * 180 / Math.PI, 0, reach(f), f.focus].map(q => +q.toFixed(4)))}; }
  title() { const z = this.zone(this.at.x, this.at.y, this.at.z); this.n++; return [`pub-${z}-${this.at.mm}mm-${new Date().toTimeString().slice(0, 8).replaceAll(':', '')}`, `${this.names(z)}, ${this.at.mm} mm, f/${this.at.stop}`]; }
  async pixels(bench, f) { const {w, h} = bench; this.paper ||= target(w, h, {type: THREE.UnsignedByteType}); if (this.paper.width !== w || this.paper.height !== h) this.paper.setSize(w, h); bench.finish(this.renderer, f, this.paper, 1); const b = new Uint8ClampedArray(w * h * 4); this.renderer.readRenderTargetPixels(this.paper, 0, 0, w, h, b); const c = this.sheet ||= document.createElement('canvas'); if (c.width !== w || c.height !== h) { c.width = w; c.height = h; } c.getContext('2d').putImageData(new ImageData(b, w, h), 0, 0); return c; }
  breathe() { return new Promise(r => { const t = setTimeout(r, 60); requestAnimationFrame(() => { clearTimeout(t); r(); }); }); }
  async snap() {
    if (this.busy || this.reel || !this.on) return; if (!this.deep) return this.say('This machine cannot develop pictures. Take a screenshot instead.'); this.busy = true; this.signs(); const f = {...this.at}, [name, text] = this.title(), b = $('snap'), many = this.phone ? 128 : 256, bench = this.phone ? new Bench(1920, 1080) : new Bench(2560, 1440);
    try { for (let i = 0; i < many;) { for (let k = 0; k < 8 && i < many; k++, i++) this.ray_(bench, f, i, many); b.style.setProperty('--done', i / many * 100 + '%'); await this.breathe(); } const c = await this.pixels(bench, f), blob = await signed(await new Promise(r => c.toBlob(r, 'image/png')), this.shot(name, [f])); await this.keep(name + '.png', blob, text); } catch (e) { console.error(e); this.say('The picture did not come out. Try again.'); }
    bench.dispose(); b.style.removeProperty('--done'); this.busy = false; this.age = 0; this.signs();
  }
  record() {
    if (this.busy) { this.cancel = true; return; } if (!this.on) return; if (!this.reel) { if (!this.deep) return this.say('This machine cannot develop films.'); this.reel = {film: [], began: performance.now()}; if (!window.VideoEncoder) this.tape(); return this.signs(); }
    const {film, tape} = this.reel; this.reel = null; this.signs(); if (tape) return tape.stop(); if (film.length > 6) this.develop(film);
  }
  tape() { const s = this.renderer.domElement.captureStream?.(FPS); if (!s || !window.MediaRecorder) return; const m = new MediaRecorder(s, {videoBitsPerSecond: 14e6}), parts = [], [name, text] = this.title(); m.ondataavailable = e => parts.push(e.data); m.onstop = () => this.keep(name + (m.mimeType.includes('mp4') ? '.mp4' : '.webm'), new Blob(parts, {type: m.mimeType.split(';')[0]}), text); m.start(); this.reel.tape = m; }      // an older browser films what is on the screen
  async develop(film) {                                                       // the way is known: now every frame is taken again, slowly, with the whole opening of the lens and half a frame of movement in it
    this.busy = this.developing = true; this.cancel = false; this.signs(); const end = film[film.length - 1].t, n = Math.max(2, Math.floor((end - film[0].t) * FPS)), [name, text] = this.title(), [w, h] = this.phone ? [1280, 720] : [1920, 1080], many = this.phone ? 12 : 28, bench = new Bench(w, h), b = $('record'); let j = 0, bad = null;
    const at = t => { while (j < film.length - 2 && film[j + 1].t < t) j++; while (j > 0 && film[j].t > t) j--; const a = film[j], c = film[j + 1], k = clamp((t - a.t) / Math.max(1e-4, c.t - a.t), 0, 1), o = {...a}; for (const q of ['x', 'y', 'z', 'yaw', 'pitch', 'focus', 'clock', 'him']) o[q] = a[q] + (c[q] - a[q]) * k; o.doors = a.doors.map((q, i) => q + (c.doors[i] - q) * k); return o; };
    try {
      const {Muxer, ArrayBufferTarget} = await import('https://cdn.jsdelivr.net/npm/mp4-muxer@5.1.5/build/mp4-muxer.min.mjs'), box = new Muxer({target: new ArrayBufferTarget(), video: {codec: 'avc', width: w, height: h, frameRate: FPS}, fastStart: 'in-memory'}), pen = new VideoEncoder({output: (c, m) => box.addVideoChunk(c, m), error: e => bad = e}), how = {width: w, height: h, bitrate: w > 1300 ? 18e6 : 9e6, framerate: FPS}; let codec; for (const q of ['avc1.640028', 'avc1.4d0028', 'avc1.42002a']) if ((await VideoEncoder.isConfigSupported({codec: q, ...how}).catch(() => 0)).supported) { codec = q; break; } if (!codec) throw Error('no encoder'); pen.configure({codec, ...how}); const frames = []; let zone = '';
      for (let i = 0; i < n && !this.cancel && !bad; i++) {
        const t = film[0].t + i / FPS, mid = at(t); frames.push(mid); const z = this.zone(mid.x, mid.y, mid.z); if (z !== zone) this.show(zone = z); this.hinges(mid.doors); this.tick(mid.clock); this.him.pose(mid.him); bench.n = 0; for (let k = 0; k < many; k++) { const s = spread(k); this.ray_(bench, {...at(t + (s.t - .5) / FPS / 2)}, k, many); } const c = await this.pixels(bench, mid), v = new VideoFrame(c, {timestamp: Math.round(i * 1e6 / FPS), duration: Math.round(1e6 / FPS)}); pen.encode(v, {keyFrame: i % 48 === 0}); v.close();
        bench.show(this.renderer, bench.mean, mid, null); b.style.setProperty('--done', (i + 1) / n * 100 + '%'); await this.breathe(); while (pen.encodeQueueSize > 6) await this.breathe();
      }
      if (bad) throw bad; if (!this.cancel) { await pen.flush(); box.finalize(); await this.keep(name + '.mp4', await signed(new Blob([box.target.buffer], {type: 'video/mp4'}), this.shot(name, frames)), `${text}, ${Math.round(n / FPS)} s`); } pen.state !== 'closed' && pen.close();
    } catch (e) { console.error(e); this.say('The film did not come out. Try a shorter one.'); }
    bench.dispose(); b.style.removeProperty('--done'); this.busy = this.cancel = this.developing = false; this.stand(this.at.x, this.at.y, this.at.z, this.at.yaw, this.at.pitch); this.show(this.zone(this.at.x, this.at.y, this.at.z)); this.signs();
  }

  // ---- keeping them ----
  async keep(name, blob, text) { const it = {name, blob, text, url: URL.createObjectURL(blob)}; this.taken.unshift(it); this.signs(); await this.save(it); }
  async save(it) { try { if (this.saver) await this.saver.save({filename: it.name, data: it.blob}); else { const a = document.createElement('a'); a.href = it.url; a.download = it.name; document.body.append(a); a.click(); a.remove(); } this.say(`Saved: ${it.text}`); } catch { this.say('Kept under Pictures, not saved to your machine yet'); } }
  album() { const box = $('album'); box.replaceChildren(...this.taken.map(it => { const f = document.createElement('figure'), v = document.createElement(it.blob.type.startsWith('video') ? 'video' : 'img'), c = document.createElement('figcaption'), b = document.createElement('button'); v.src = it.url; if (v.tagName === 'VIDEO') Object.assign(v, {controls: true, loop: true, playsInline: true, muted: true}); else v.alt = it.text; c.textContent = it.text; b.textContent = 'Save'; b.addEventListener('click', () => this.save(it)); f.append(v, c, b); return f; })); $('none').hidden = this.taken.length > 0; $('shots').showModal(); }

  signs() {
    const p = this.at, t = (id, s) => { if ($(id).textContent !== s) $(id).textContent = s; }; for (const b of document.querySelectorAll('[data-mm]')) b.setAttribute('aria-pressed', +b.dataset.mm === p.mm); t('stop', `f/${p.stop}`); t('sharp', `${this.auto ? 'Auto' : 'Focus'} ${p.focus < 9.95 ? p.focus.toFixed(1) : Math.round(p.focus)} m`); $('sharp').setAttribute('aria-pressed', this.auto);
    if (!this.reel) t('record', this.developing ? 'Cancel' : 'Record'); $('record').classList.toggle('live', !!this.reel); t('shelf', this.taken.length ? `Pictures ${this.taken.length}` : 'Pictures'); $('snap').disabled = this.busy || !!this.reel; $('wider').disabled = p.stop === IRIS[0]; $('narrower').disabled = p.stop === IRIS[IRIS.length - 1];
  }
}
