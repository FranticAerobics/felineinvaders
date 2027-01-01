// Looks at the page in Chrome, at the widths our rule asks for. node shots.mjs http://localhost:PORT/... OUTFOLDER
import { spawn } from 'node:child_process'; import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from 'node:fs'; import { tmpdir } from 'node:os';
const [url, out] = process.argv.slice(2), home = mkdtempSync(`${tmpdir()}/feline-`); mkdirSync(out, { recursive: true });
const chrome = spawn(process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${home}`, '--no-first-run', '--use-angle=metal', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const ws = new WebSocket(await new Promise((yes, no) => { let s = ''; chrome.stderr.on('data', d => { s += d; const m = s.match(/ws:\S+/); if (m) yes(m[0]) }); setTimeout(() => no(Error('Chrome did not start')), 15000).unref() })); await new Promise(r => ws.onopen = r);
let n = 0; const waits = new Map(), bad = []; ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { const w = waits.get(m.id); waits.delete(m.id); m.error ? w.no(Error(m.error.message)) : w.yes(m.result) } else if (m.method == 'Runtime.exceptionThrown') bad.push(m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text); else if (m.method == 'Runtime.consoleAPICalled' && m.params.type == 'error') bad.push(JSON.stringify(m.params.args)) };
const call = (method, params = {}, sessionId) => new Promise((yes, no) => { waits.set(++n, { yes, no }); ws.send(JSON.stringify({ id: n, method, params, sessionId })) });
try {
  const open = async (w, h, phone) => {
    const { targetId } = await call('Target.createTarget', { url: 'about:blank' }), { sessionId: s } = await call('Target.attachToTarget', { targetId, flatten: true }), run = async x => { const r = await call('Runtime.evaluate', { expression: x, awaitPromise: true, returnByValue: true }, s); if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description); return r.result.value };
    await call('Runtime.enable', {}, s); await call('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 2, mobile: !!phone }, s); if (phone) await call('Emulation.setTouchEmulationEnabled', { enabled: true }, s);
    await call('Page.navigate', { url }, s); await run(`new Promise((y, n) => { const t = setInterval(() => window.feline ? (clearInterval(t), y()) : 0, 50); setTimeout(() => n(Error(document.querySelector('#how')?.textContent)), 15000) })`);
    return { run, shot: async name => { await run('new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))'); const colours = await run(`(() => { const c = document.querySelector('canvas'), g = c.getContext('webgl2'), b = new Uint8Array(4), seen = new Set; for (let i = 0; i < 400; i++) { g.readPixels(c.width * (i % 20 + .5) / 20, c.height * ((i / 20 | 0) + .5) / 20, 1, 1, g.RGBA, g.UNSIGNED_BYTE, b); seen.add(b.join()) } return seen.size })()`); if (colours < 20) bad.push(`${w} ${name}: the picture is empty (${colours} colours)`); writeFileSync(`${out}/${w}-${name}.png`, Buffer.from((await call('Page.captureScreenshot', { format: 'png' }, s)).data, 'base64')) }, send: (m, a) => call(m, a, s), close: () => call('Target.closeTarget', { targetId }) };
  };
  // The speed first and alone, so that nothing else takes its time; then the widths, all at once.
  const one = await open(1440, 900, 0), chip = await one.run(`(() => { const g = document.createElement('canvas').getContext('webgl2'); return g.getParameter(g.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL) })()`);
  const work = await one.run(`(() => { const g = document.querySelector('canvas').getContext('webgl2'), dot = new Uint8Array(4), t = performance.now(); for (let i = 0; i < 60; i++) feline.take(1 / 60, { y: 1 }, 2, .2); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, dot); return (performance.now() - t) / 60 })()`);
  console.log(`drawn by ${chip}\none picture is ${work.toFixed(2)} ms of work, game and drawing together`); await one.close();
  await Promise.all([[360, 740, 1], [430, 932, 1], [650, 900, 1], [768, 1024, 1], [1024, 700, 0], [1440, 900, 0]].map(async ([w, h, phone]) => {
    const p = await open(w, h, phone); await p.run('feline.take(.6, {}, 2.6, .18)'); await p.shot('stands'); const at = await p.run('feline.take(1.2, { x: .5, y: .8, run: true }, 2.6, .18)'); await p.shot('runs');
    console.log(`${w} x ${h}: after 1.2 seconds at ${at.slice(0, 3).map(v => v.toFixed(2))}, ${at[3].toFixed(2)} m a second`); await p.close();
  }));
  // The controls, with real presses: a thumb on the left walks him, one on the right turns the camera, arrows and Shift make him run.
  const wait = ms => new Promise(r => setTimeout(r, ms)), where = p => p.run('(() => { const f = feline.now; return { x: f[28], z: f[30], speed: f[35], eye: f[32] } })()'), touch = (p, type, x, y) => p.send('Input.dispatchTouchEvent', { type, touchPoints: type == 'touchEnd' ? [] : [{ x, y }] });
  await Promise.all([(async () => {
    const p = await open(390, 844, 1); await wait(200); const a = await where(p); await touch(p, 'touchStart', 90, 600); await touch(p, 'touchMove', 90, 540); await wait(1200); const b = await where(p); await touch(p, 'touchEnd'); await wait(700); const c = await where(p); await touch(p, 'touchStart', 300, 500); for (let i = 1; i < 9; i++) await touch(p, 'touchMove', 300 - i * 12, 500); await touch(p, 'touchEnd'); await wait(200); const d = await where(p);
    if (!(b.z - a.z > .5)) bad.push(`the left thumb does not walk him (${a.z} to ${b.z})`); if (!(c.speed < .1)) bad.push(`he does not stop when the thumb goes (${c.speed})`); if (!(Math.abs(d.eye - c.eye) > .3)) bad.push(`the right thumb does not turn the camera (${c.eye} to ${d.eye})`); await p.close();
  })(), (async () => {
    const p = await open(1100, 700, 0), key = (type, code, key) => p.send('Input.dispatchKeyEvent', { type, code, key }); await wait(200); const a = await where(p); await key('keyDown', 'ShiftLeft', 'Shift'); await key('keyDown', 'ArrowUp', 'ArrowUp'); await wait(700); const b = await where(p); await key('keyUp', 'ArrowUp', 'ArrowUp'); await key('keyUp', 'ShiftLeft', 'Shift'); await wait(700); const c = await where(p);
    if (!(b.z - a.z > .5 && c.speed < .1)) bad.push(`the arrows do not run him (${a.z} to ${b.z}, then ${c.speed})`); await p.close();
  })()]);
  console.log(bad.length ? 'Controls: see below' : 'thumbs and arrows do what they should');
  if (bad.length) { console.log('Faults on the page:\n' + bad.join('\n')); process.exitCode = 1 }
} finally { ws.close(); chrome.kill(); await new Promise(r => chrome.once('exit', r)); rmSync(home, { recursive: true, force: true }) }
