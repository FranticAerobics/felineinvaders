// Draws with WebGL 2, which every browser of the last years has.
const SKINNED = `#version 300 es
precision highp float; precision highp sampler2D;
layout(location=0) in vec3 at; layout(location=1) in vec3 up; layout(location=2) in vec2 uv; layout(location=3) in uvec4 bone; layout(location=4) in vec4 much;
uniform mat4 cam, body; uniform sampler2D bones; out vec3 n, w; out vec2 t;
mat4 b(uint i) { int k = int(i) * 4; return mat4(texelFetch(bones, ivec2(k, 0), 0), texelFetch(bones, ivec2(k + 1, 0), 0), texelFetch(bones, ivec2(k + 2, 0), 0), texelFetch(bones, ivec2(k + 3, 0), 0)); }
void main() { mat4 m = body * (b(bone.x) * much.x + b(bone.y) * much.y + b(bone.z) * much.z + b(bone.w) * much.w); vec4 p = m * vec4(at, 1); w = p.xyz; n = mat3(m) * up; t = uv; gl_Position = cam * p; }`;
const PLAIN = `#version 300 es
precision highp float;
layout(location=0) in vec3 at; layout(location=1) in vec3 up; uniform mat4 cam; uniform vec4 place; out vec3 n, w; out vec2 t;
void main() { vec3 p = at * place.w + place.xyz; w = p; n = up; t = at.xz; gl_Position = cam * vec4(p, 1); }`;
// One warm lamp, a cool sky, and a soft dark spot under him and under every crate.
const LIGHT = `#version 300 es
precision highp float;
in vec3 n, w; in vec2 t; uniform vec3 eye, him; uniform vec4 tint; uniform int kind; uniform sampler2D skin; uniform vec4 crates[10]; out vec4 o;
void main() {
  vec3 c = kind == 0 ? pow(texture(skin, t).rgb, vec3(2.2)) : tint.rgb; vec3 m = normalize(n), v = normalize(eye - w), l = normalize(vec3(.5, .9, .35));
  float shade = 1.;
  if (kind == 1) { shade *= mix(.45, 1., smoothstep(.1, .6, distance(w.xz, him.xz))); for (int i = 0; i < 10; i++) { vec2 d = abs(w.xz - crates[i].xz) - crates[i].w; shade *= mix(.5, 1., smoothstep(-.05, .3, length(max(d, 0.)) + min(max(d.x, d.y), 0.))); } float s = step(0., sin(w.x * 3.14159) * sin(w.z * 3.14159)); c *= .93 + .07 * s; }
  vec3 lit = c * (max(dot(m, l), 0.) * vec3(1.7, 1.55, 1.3) + mix(vec3(.28, .24, .24), vec3(.5, .55, .65), m.y * .5 + .5)) * shade;
  if (kind != 1) lit += pow(1. - max(dot(m, v), 0.), 3.) * .12;
  lit = mix(lit, vec3(.055, .05, .075), smoothstep(9., 24., distance(w, eye)));
  o = vec4(pow(lit / (lit + .9) * 1.55, vec3(1. / 2.2)), 1);
}`;

// The colour far away, as LIGHT makes it out of its last mix: behind everything stands the same one, so that the floor has no edge.
const SKY = [.055, .05, .075].map(v => (v / (v + .9) * 1.55) ** (1 / 2.2));

export function painter(canvas) {
  const gl = canvas.getContext('webgl2', { antialias: true, preserveDrawingBuffer: true }); if (!gl) throw Error('This needs WebGL 2.');
  const part = (kind, text) => { const s = gl.createShader(kind); gl.shaderSource(s, text); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s)); return s };
  const program = vs => { const p = gl.createProgram(); gl.attachShader(p, part(gl.VERTEX_SHADER, vs)); gl.attachShader(p, part(gl.FRAGMENT_SHADER, LIGHT)); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p)); const at = {}; return { p, u: name => at[name] ??= gl.getUniformLocation(p, name) } };
  const skinned = program(SKINNED), plain = program(PLAIN), bones = gl.createTexture(), parts = []; let crates = new Float32Array(40);
  const shape = (points, order, lay) => { const v = gl.createVertexArray(); gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, points, gl.STATIC_DRAW); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, order, gl.STATIC_DRAW); lay(); return v };
  const box = (() => { const p = [], o = []; for (const a of [0, 1, 2]) for (const s of [-1, 1]) { const k = p.length / 6, n = [0, 0, 0]; n[a] = s; for (const [u, v] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const q = [0, 0, 0]; q[a] = s; q[(a + 1) % 3] = u; q[(a + 2) % 3] = v; p.push(...q, ...n) } o.push(k, k + 1, k + 2, k, k + 2, k + 3) } return shape(new Float32Array(p), new Uint32Array(o), () => { for (const i of [0, 1]) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 3, gl.FLOAT, false, 24, i * 12) } }) })();
  const floor = shape(new Float32Array([-1, 0, -1, 0, 1, 0, 1, 0, -1, 0, 1, 0, 1, 0, 1, 0, 1, 0, -1, 0, 1, 0, 1, 0]), new Uint32Array([0, 1, 2, 0, 2, 3]), () => { for (const i of [0, 1]) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 3, gl.FLOAT, false, 24, i * 12) } });
  return {
    async dress(game, h) {
      const pictures = await Promise.all(Array.from({ length: game.count(h, 2) }, async (_, i) => createImageBitmap(new Blob([game.copy(h, 2 + 5, i)]), { colorSpaceConversion: 'none' })));
      const on = pictures.map(b => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, b); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAX_LOD, 1); return t });
      for (let i = 0; i < game.count(h, 0); i++) { const order = game.copy(h, 5, i); parts.push({ n: order.length / 4, skin: on[game.count(h, 6, i)], v: shape(game.copy(h, 4, i), order, () => { for (const [k, n, type, at] of [[0, 3, gl.FLOAT, 0], [1, 3, gl.FLOAT, 12], [2, 2, gl.FLOAT, 24], [4, 4, gl.UNSIGNED_BYTE, 36]]) { gl.enableVertexAttribArray(k); gl.vertexAttribPointer(k, n, type, k == 4, 56, at) } gl.enableVertexAttribArray(3); gl.vertexAttribIPointer(3, 4, gl.UNSIGNED_BYTE, 56, 32) }) }) }
      crates = game.crates(h); gl.bindTexture(gl.TEXTURE_2D, bones); for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.NEAREST);
    },
    draw(f) {
      const d = Math.min(devicePixelRatio, 2), W = canvas.clientWidth * d | 0, H = canvas.clientHeight * d | 0; if (canvas.width != W || canvas.height != H) { canvas.width = W; canvas.height = H }
      gl.viewport(0, 0, W, H); gl.clearColor(...SKY, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST);
      const both = ({ p, u }) => { gl.useProgram(p); gl.uniformMatrix4fv(u('cam'), false, f, 0, 16); gl.uniform3f(u('eye'), f[32], f[33], f[34]); gl.uniform3f(u('him'), f[28], f[29], f[30]); gl.uniform4fv(u('crates'), crates) };
      both(plain); gl.uniform1i(plain.u('kind'), 1); gl.uniform4f(plain.u('tint'), .33, .26, .3, 1); gl.uniform4f(plain.u('place'), 0, 0, 0, 40); gl.bindVertexArray(floor); gl.drawElements(gl.TRIANGLES, 6, gl.UNSIGNED_INT, 0);
      gl.uniform1i(plain.u('kind'), 2); gl.bindVertexArray(box); for (let i = 0; i < crates.length; i += 4) { gl.uniform4f(plain.u('tint'), .52, .25, .1 + i * .002, 1); gl.uniform4f(plain.u('place'), crates[i], crates[i + 1], crates[i + 2], crates[i + 3]); gl.drawElements(gl.TRIANGLES, 36, gl.UNSIGNED_INT, 0) }
      both(skinned); gl.uniform1i(skinned.u('kind'), 0); gl.uniformMatrix4fv(skinned.u('body'), false, f, 16, 16); gl.uniform1i(skinned.u('bones'), 1); gl.uniform1i(skinned.u('skin'), 0);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, bones); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, (f.length - 36) / 4, 1, 0, gl.RGBA, gl.FLOAT, f, 36); gl.activeTexture(gl.TEXTURE0);
      for (const p of parts) { gl.bindTexture(gl.TEXTURE_2D, p.skin); gl.bindVertexArray(p.v); gl.drawElements(gl.TRIANGLES, p.n, gl.UNSIGNED_INT, 0) }
    },
  };
}
