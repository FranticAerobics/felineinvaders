// The Feline Invaders logo as a solid thing: 34,000 points in logo.bin, drawn with plain WebGL.
// One unit is one pixel of the drawn logo; x to the right, y up, z towards you; the middle of the logo is 0,0.
// How logo.bin is made: "3D modelling/scripts/feline-invaders" in this repository.

const FRAME = 1160, CAM = 2800;                       // the canvas shows a square of 1160 units, seen from 2800 units away
const lin = h => [1, 3, 5].map(i => { const c = parseInt(h.slice(i, i + 2), 16) / 255; return c > .04045 ? ((c + .055) / 1.055) ** 2.4 : c / 12.92 });

// ---------------------------------------------------------------- the file

async function unpack(url) {
  const r = await fetch(url); if (!r.ok) throw Error(url + " " + r.status);
  const b = new Uint8Array(await new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
  const n = new DataView(b.buffer).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(b.subarray(4, 4 + n))); let at = 4 + n;
  const [edge, tri, ...rest] = head.streams.map(([small, big]) => {          // one byte each; 255 means: take the next one from the list of big ones
    const lo = b.subarray(at, at += small), hi = new Uint16Array(b.slice(at, at += 2 * big).buffer); let i = 0, j = 0; return () => { const v = lo[i++]; return v < 255 ? v : hi[j++] };
  });
  const total = head.parts.reduce((s, p) => s + p[2], 0), points = new Int16Array(total * 4), looks = new Int16Array(total * 4), index = new Uint16Array(3 * head.parts.reduce((s, p) => s + p[3], 0)), parts = []; let base = 0, io = 0;
  for (const [name, mat, nv, nt] of head.parts) {
    const K = new Int32Array(nv * 7), edges = [], first = io; let c = 0;
    const add = (p, q, r) => {                                               // a new point: guessed from its neighbours, plus the small difference that is in the file
      for (let k = 0; k < 7; k++) {
        const v = rest[k](), d = v & 1 ? -(v + 1 >> 1) : v >> 1; let g = 0;
        if (q >= 0) g = k > 2 ? K[p * 7 + k] + K[q * 7 + k] >> 1 : K[p * 7 + k] + K[q * 7 + k] - K[r * 7 + k]; else if (p >= 0) g = K[p * 7 + k];
        if (q >= 0 && k < 3 && Math.abs(g - K[p * 7 + k]) > 1200) g = K[p * 7 + k];
        K[c * 7 + k] = g + d;
      }
      return c++;
    };
    for (let t = 0; t < nt; t++) {
      const e = edge(); let i, j, k;
      if (e) { const [u, v, w] = edges[edges.length - e]; i = v; j = u; const d = tri(); k = d ? c - d : add(i, j, w) }
      else { const one = () => { const d = tri(); return d ? c - d : add(c - 1, -1, -1) }; i = one(); j = one(); k = one(); edges.push([i, j, k]) }
      edges.push([j, k, i], [k, i, j]); if (edges.length > 400) edges.splice(0, 300);
      index[io++] = base + i; index[io++] = base + j; index[io++] = base + k;
    }
    for (let i = 0; i < nv; i++) {
      const o = (base + i) * 4, k = i * 7; for (let j = 0; j < 3; j++) points[o + j] = K[k + j]; points[o + 3] = K[k + 6];
      let x = K[k + 3] / 127, y = K[k + 4] / 127; const z = 1 - Math.abs(x) - Math.abs(y); if (z < 0) [x, y] = [(1 - Math.abs(y)) * (x < 0 ? -1 : 1), (1 - Math.abs(x)) * (y < 0 ? -1 : 1)];
      const l = 32767 / Math.hypot(x, y, z); looks[o] = x * l; looks[o + 1] = y * l; looks[o + 2] = z * l; looks[o + 3] = K[k + 5] * 520;
    }
    parts.push({ name, mat, first: first * 2, count: io - first }); base += nv;
  }
  return { points, looks, index, parts, step: head.q };
}

// ---------------------------------------------------------------- what things are made of
// base colour, metal, how blurred it mirrors, clear coat, blur of the coat, glint of the bare material, glow

const PINK = lin("#ff1a6b"), M = {
  black: { base: [.0012, .0012, .0015], blur: .75, glint: .008 },
  gloss: { base: [.001, .001, .0015], blur: .1, glint: .02 },
  lime: { base: lin("#bbff00"), coat: .6, blur: .5 }, cyan: { base: lin("#00d9ff"), coat: .6, blur: .5 },
  pink: { base: PINK, metal: 1, blur: .14 }, silver: { base: [.95, .95, .96], metal: 1, blur: .1 },
  bow: { base: PINK, coat: .8 }, star: { base: PINK, coat: .7, glow: .12 }, lamp: { base: PINK, coat: .8, glow: .55 }, lamp0: { base: PINK, coat: .5 },
  beam: { base: [1, 1, 1], glow: .75 }, white: { base: [.95, .95, .95], coat: .8, glow: .22 }, nose: { base: lin("#f6aac6"), coat: .5 }, tongue: { base: lin("#fbe5ea"), coat: .5 },
};

// the studio it stands in: five lamps. middle, half width, half height, soft edge, power, colour, turned by
const LAMPS = [[[-.52, .62, .60], .30, .20, .05, 3.4, [1, .985, .95], -14], [[.35, .93, .18], .75, .07, .04, 3, [1, 1, 1], 0], [[.93, .12, .34], .055, .62, .035, 3, [1, 1, 1], -6], [[-.96, -.08, .22], .05, .55, .035, 2.2, [.72, .95, 1], 5], [[.12, -.90, .42], .62, .07, .05, 1.5, [1, .62, .78], 0]];
// the same studio as a dull surface sees it (spherical harmonics)
const SOFT = [[2.0465, 2.0294, 2.0375], [.421, .4461, .4278], [.9542, .9423, .9433], [.0132, -.0062, -.0036], [-.0266, -.0219, -.0204], [.1003, .1083, .1015], [.0274, .0276, .0247], [-.0306, -.0329, -.0313], [-.0227, -.0085, -.0102]];

const VERT = `attribute vec4 a,b;uniform mat4 m;uniform mat3 r;uniform vec4 f;varying vec3 n,e;varying float s,y;
void main(){vec3 p=a.xyz/STEP,q=b.xyz;float w=a.w/255.;
if(w>0.){float c=cos(f.z*w),z=sin(f.z*w);vec2 d=p.xy-f.xy;d=vec2(c*d.x-z*d.y,z*d.x+c*d.y);q.xy=vec2(c*q.x-z*q.y,z*q.x+c*q.y);c=cos(f.w*w);z=sin(f.w*w);vec2 g=vec2(c*d.y-z*(p.z-57.),z*d.y+c*(p.z-57.));p=vec3(f.x+d.x,f.y+g.x,57.+g.y);q.yz=vec2(c*q.y-z*q.z,z*q.y+c*q.z);}
y=p.y;s=b.w;vec3 v=r*(m*vec4(p,1.)).xyz;n=r*(mat3(m)*q);e=vec3(-v.xy,CAM-v.z);w=(CAM-v.z)/CAM;gl_Position=vec4(v.xy/HALF,(w-1.)*4.,w);}`;

const FRAG = `precision highp float;varying vec3 n,e;varying float s,y;uniform vec3 base,up,sh[9],lm[5],lr[5],lu[5],lc[5],ls[5];uniform vec4 k;uniform vec3 g;
float ss(float a,float b,float x){x=clamp((x-a)/(b-a),0.,1.);return x*x*(3.-2.*x);}
vec3 room(vec3 d,float f){float h=pow(ss(.02-f*.2,.95+f*.05,d.z),.8);vec3 c=vec3(.1+.1*ss(-.6,.9,d.y)+(.86+.16*d.y)*h);for(int i=0;i<5;i++){float t=ls[i].z+f*.5,o=step(0.,dot(d,lm[i]));c+=lc[i]*(o/(1.+f*2.2)*ss(-t,t,ls[i].x-abs(dot(d,lr[i])))*ss(-t,t,ls[i].y-abs(dot(d,lu[i]))));}return c;}
void main(){vec3 N=normalize(n),V=normalize(e);float c=max(dot(N,V),.001),F=pow(1.-c,5.);vec3 R=reflect(-V,N);
float ao=clamp(s,0.,1.),in_=ss(-.62,.28,dot(R,up)),so=in_*clamp(ss(.0,.55,ao+.12),0.,1.);
vec3 D=max(sh[0]*.282095+sh[1]*(.488603*N.y)+sh[2]*(.488603*N.z)+sh[3]*(.488603*N.x)+sh[4]*(1.092548*N.x*N.y)+sh[5]*(1.092548*N.y*N.z)+sh[6]*(.315392*(3.*N.z*N.z-1.))+sh[7]*(1.092548*N.x*N.z)+sh[8]*(.546274*(N.x*N.x-N.y*N.y)),0.);
vec3 o;if(k.x>.5){o=(base+(1.-base)*F)*room(R,k.y)*mix(.05,1.,so);}
else{vec3 A=max(vec3(ao),((ao*(2.0404*base-.3324)+(-4.7951*base+.6417))*ao+(2.7552*base+.6903))*ao);o=base*D*A;
if(k.z>0.)o=o*(1.-k.z*(.0255+.9745*F))+k.z*(.0255+.9745*F)*room(R,.03)*so;if(k.w>0.)o+=(k.w+(1.-k.w)*F*.35)*room(R,k.y)*so;}
o+=base*g.x;if(g.y>0.)o*=1.-g.y*(.5+.5*sin(y*.045+g.z));
float m=max(max(o.r,o.g),max(o.b,1e-5)),t=m<.86?m:1.-.14*exp((.86-m)/.14);o*=t/m;m=.8*ss(1.05,4.2,m)*(k.x>.5&&base.g<.1?.45:1.);o=mix(o,vec3(t),m);
o=mix(1.055*pow(max(o,1e-5),vec3(1./2.4))-.055,o*12.92,step(o,vec3(.0031308)));gl_FragColor=vec4(o,1.);}`;

// ---------------------------------------------------------------- small mathematics

const { sin, cos, exp, PI, min, max, hypot, random } = Math, unit = v => { const l = hypot(...v); return v.map(x => x / l) }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
// move to (x,y,z); turn by `roll`, lean by `nod`, stretch by sx, sy; all of it around the point (cx,cy,cz)
function place(x = 0, y = 0, z = 0, roll = 0, nod = 0, sx = 1, sy = 1, cx = 0, cy = 0, cz = 0) {
  const c = cos(roll), s = sin(roll), a = cos(nod), b = sin(nod), m = [c * sx, a * s * sx, b * s * sx, 0, -s * sy, a * c * sy, b * c * sy, 0, 0, -b, a, 0, 0, 0, 0, 1];
  m[12] = cx + x - m[0] * cx - m[4] * cy - m[8] * cz; m[13] = cy + y - m[1] * cx - m[5] * cy - m[9] * cz; m[14] = cz + z - m[2] * cx - m[6] * cy - m[10] * cz; return m;
}
const times = (a, b) => { const o = Array(16).fill(0); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 4; k++) o[j * 4 + i] += a[k * 4 + i] * b[j * 4 + k]; return o };
class Spring { constructor(hz, wobble) { this.w = 2 * PI * hz; this.d = 2 * wobble * this.w; this.x = this.v = 0 } step(dt, to = 0) { this.v += ((to - this.x) * this.w * this.w - this.v * this.d) * dt; this.x += this.v * dt; return this.x } }

// ---------------------------------------------------------------- the thing itself

const EYES = { lime_eye_l: [-174, 88, 176, -.42], lime_eye_r: [-62, 108, 163, .92], cyan_eye_l: [143, 96, 168, -1.0], cyan_eye_r: [251, 67, 178, .42] };       // middle, and how the eye slants
const LETTERS = "top_F top_E top_L top_I top_N top_E2 low_i low_n low_v low_a low_d low_e low_r low_s".split(" ");
const side = n => /^(back_)?lime/.test(n) ? "lime" : /^(back_)?cyan|^tongue|bow/.test(n) ? "cyan" : /ufo|lamp/.test(n) ? "ufo" : n == "beam" ? "beam" : LETTERS.includes(n) ? "letter" : n == "back_letters" ? "words" : "disc";
const OFF = { lime: [-140, -218], cyan: [215, -218] };                                // what a cat stands on

export async function Logo(canvas, url) {
  const gl = canvas.getContext("webgl", { antialias: true, alpha: true, premultipliedAlpha: true, powerPreference: "low-power" }); if (!gl) throw Error("no WebGL");
  const data = await unpack(url), make = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS) && !gl.isContextLost()) throw Error(gl.getShaderInfoLog(s)); return s };
  const P = gl.createProgram(); gl.attachShader(P, make(gl.VERTEX_SHADER, VERT.replace("STEP", data.step + ".").replaceAll("CAM", CAM + ".").replace("HALF", FRAME / 2 + "."))); gl.attachShader(P, make(gl.FRAGMENT_SHADER, FRAG)); gl.bindAttribLocation(P, 0, "a"); gl.bindAttribLocation(P, 1, "b"); gl.linkProgram(P); if (!gl.getProgramParameter(P, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(P)); gl.useProgram(P);
  [data.points, data.looks].forEach((d, i) => { gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.SHORT, i > 0, 0, 0) });
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, data.index, gl.STATIC_DRAW); gl.enable(gl.DEPTH_TEST); gl.clearColor(0, 0, 0, 0);
  const u = n => gl.getUniformLocation(P, n), U = Object.fromEntries("m r f base up k g".split(" ").map(n => [n, u(n)]));
  gl.uniform3fv(u("sh"), SOFT.flat()); const L = LAMPS.map(([m, w, h, e, p, col, turn]) => { m = unit(m); const r0 = unit(cross(Math.abs(m[1]) < .92 ? [0, 1, 0] : [0, 0, -1], m)), u0 = cross(m, r0), a = turn * PI / 180; return { m, r: r0.map((x, i) => x * cos(a) + u0[i] * sin(a)), u: u0.map((x, i) => x * cos(a) - r0[i] * sin(a)), c: col.map(x => x * p), s: [w, h, e] } });
  for (const [n, k] of [["lm", "m"], ["lr", "r"], ["lu", "u"], ["lc", "c"], ["ls", "s"]]) gl.uniform3fv(u(n), L.flatMap(l => l[k]));
  for (const p of data.parts) { p.side = side(p.name); p.look = M[p.name.startsWith("star") ? "star" : p.mat] }

  // pose: everything that moves, all of it 0 when the logo stands as it is drawn
  const still = { nod: 0, turn: 0, time: 0, ufo: [0, 0, 0, 0], lime: { hop: 0, squash: 0, feel: [0, 0], lids: 0 }, cyan: { hop: 0, squash: 0, feel: [0, 0], lids: 0 }, letters: LETTERS.map(() => 0), lamps: [0, 0, 0], beam: 0 };
  function draw(s) {
    const w = canvas.width, h = canvas.height; gl.viewport(0, 0, w, h); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); const a = cos(s.nod), b = sin(s.nod), c = cos(s.turn), d = sin(s.turn), R = [c, b * d, -a * d, 0, a, b, d, -b * c, a * c];        // nod after turn
    gl.uniformMatrix3fv(U.r, false, R); gl.uniform3f(U.up, R[6], R[7], R[8]); const [ux, uy, ur, un] = s.ufo, G = { ufo: place(ux, uy, 0, ur, un, 1, 1, 43, 300, 107), beam: [1, 0, 0, 0, ux / 494, 1 + uy / 494, 0, 0, 0, 0, 1, 0, ux * 212 / 494, uy * 212 / 494, 0, 1], disc: place(), words: place() };
    for (const k of ["lime", "cyan"]) { const q = s[k]; G[k] = place(0, q.hop, q.hop * .35, 0, 0, 1 + q.squash, 1 - q.squash, OFF[k][0], OFF[k][1], 30) }
    for (const p of data.parts) {
      let m = G[p.side], glow = p.look.glow || 0, wave = 0; const l = p.look, cat = s[p.side];
      if (p.side == "letter") { const v = s.letters[LETTERS.indexOf(p.name)]; m = place(0, v * 14, v * 46, 0, -v * .22, 1, 1, 0, p.name[0] == "t" ? -284 : -426, 150) }
      if (EYES[p.name] && cat.lids) { const [x, y, z, t] = EYES[p.name], f = place(0, 0, 0, t, 0, 1, 1, x, y, z), i = place(0, 0, 0, -t, 0, 1, 1, x, y, z), q = place(0, 0, 0, 0, 0, 1, 1 - .94 * cat.lids, x, y, z); m = times(m, times(f, times(q, i))) }
      if (p.name.startsWith("lamp_")) glow += s.lamps["lcr".indexOf(p.name[5])];
      if (p.name == "beam") wave = s.beam;
      gl.uniformMatrix4fv(U.m, false, m); gl.uniform4f(U.f, ...(p.side == "lime" ? [-140, 183, ...cat.feel] : p.side == "cyan" ? [246, 188, ...cat.feel] : [0, 0, 0, 0])); gl.uniform3fv(U.base, l.base); gl.uniform4f(U.k, l.metal || 0, l.blur || 0, l.coat || 0, l.glint || 0); gl.uniform3f(U.g, glow, wave, s.time * 5);
      gl.drawElements(gl.TRIANGLES, p.count, gl.UNSIGNED_SHORT, p.first);
    }
    // where the light leaves the saucer now, in units of the logo (for the beam on the page)
    const T = G.ufo, x = 40, y = 270, z = 107, q = [0, 1, 2].map(i => T[i] * x + T[4 + i] * y + T[8 + i] * z + T[12 + i]), v = [0, 1, 2].map(i => R[i] * q[0] + R[3 + i] * q[1] + R[6 + i] * q[2]), f = CAM / (CAM - v[2]); return [v[0] * f, v[1] * f];
  }
  return { gl, draw, still, LETTERS, data };
}
export { Spring };
