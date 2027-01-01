import { readFileSync } from 'node:fs'; import { gzipSync, brotliCompressSync } from 'node:zlib'; import { load, HEAD } from './web/feline.js';
const wasm = readFileSync('web/feline.wasm'), glb = new Uint8Array(readFileSync(process.argv[2])), ms = (n, f) => { const a = []; for (let i = 0; i < n; i++) { const t = performance.now(); f(i); a.push(performance.now() - t) } a.sort((x, y) => x - y); return `${a[n >> 1].toFixed(4)} ms middle, ${a[n * .99 | 0].toFixed(4)} ms slowest in a hundred` };
console.log(`program ${(wasm.length / 1024).toFixed(0)} KB, ${(gzipSync(wasm).length / 1024).toFixed(0)} KB gzipped, ${(brotliCompressSync(wasm).length / 1024).toFixed(0)} KB brotli`);
let t = performance.now(); const g = await load(wasm); console.log(`starts in ${(performance.now() - t).toFixed(1)} ms`);
t = performance.now(); const h = g.open(glb); console.log(`reads the cat (${(glb.length / 1e6).toFixed(1)} MB) in ${(performance.now() - t).toFixed(1)} ms; ${g.count(h, 0)} parts, ${g.count(h, 1)} bones, memory ${(g.memory.buffer.byteLength / 1e6).toFixed(0)} MB`);
const step = g.frame(h); let f; for (let i = 0; i < 300; i++) f = step(1 / 60, 0, 1, true, 0, .2, 4, 1.6);
console.log('one frame of the whole game:', ms(5000, i => f = step(1 / 60, Math.sin(i / 50), Math.cos(i / 70), i % 400 > 200, i / 300, .2, 4, 1.6)));
if (![...f].every(Number.isFinite)) throw Error('a number is broken'); console.log('100 characters posed:', ms(300, i => g.crowd(h, 100, i / 60)));
console.log(`memory after 5,300 frames ${(g.memory.buffer.byteLength / 1e6).toFixed(0)} MB`);
// Does the foot that stands stay where it is? Its bone in the world, once at a walk and once at a jog, while it is the lower one.
const n = new DataView(glb.buffer, glb.byteOffset).getUint32(12, true), j = JSON.parse(new TextDecoder().decode(glb.subarray(20, 20 + n))), sk = j.skins[0], acc = j.accessors[sk.inverseBindMatrices], view = j.bufferViews[acc.bufferView], undo = new Float32Array(glb.slice(28 + n + (view.byteOffset ?? 0) + (acc.byteOffset ?? 0)).buffer, 0, acc.count * 16);
const order = Array.from({ length: g.count(h, 1) }, (_, i) => i), balls = ['ball_l', 'ball_r'].map(b => sk.joints.findIndex(k => j.nodes[k].name == b));
const rest = balls.map(b => { const m = undo.subarray(b * 16, b * 16 + 16), t = [m[12], m[13], m[14]]; return [0, 1, 2].map(r => -(m[r * 4] * t[0] + m[r * 4 + 1] * t[1] + m[r * 4 + 2] * t[2])) });
const by = (m, p) => [0, 1, 2].map(r => m[r] * p[0] + m[4 + r] * p[1] + m[8 + r] * p[2] + m[12 + r]);
for (const [name, run] of [['walk', false], ['jog', true]]) {
  // some way that no crate stands in
  let f; for (let look = 0; look < 6.2; look += .1) { const go = g.frame(g.open(glb)); f = Array.from({ length: 340 }, () => go(1 / 120, 0, 1, run, look, .2, 4, 1.6).slice()).slice(100); const speeds = f.map(f => f[35]); if (Math.min(...speeds) > .3 && Math.min(...speeds) > .97 * Math.max(...speeds)) break; f = null }
  if (!f) throw Error('no free way'); 
  const feet = f.map(f => balls.map((b, s) => by(f.subarray(16, 32), by(f.subarray(HEAD + b * 16, HEAD + b * 16 + 16), rest[s])))), low = Math.min(...feet.flat().map(p => p[1])) + .014;
  let slide = 0, way = 0; for (let i = 1; i < f.length; i++) for (const s of [0, 1]) if (feet[i][s][1] < low && feet[i - 1][s][1] < low) { slide += Math.hypot(feet[i][s][0] - feet[i - 1][s][0], feet[i][s][2] - feet[i - 1][s][2]); way += f[i][35] / 120 }
  console.log(`${name}: ${f.at(-1)[35].toFixed(2)} m a second, a standing foot slides ${(slide / way * 100).toFixed(0)} cm in each metre`);
}
