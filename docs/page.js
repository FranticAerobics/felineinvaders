// What the logo does on the page: it looks at the pointer, breathes, blinks, and minds being poked.
import { Logo, Spring, light } from "./logo.js";

const $ = q => document.querySelector(q), root = document.documentElement, box = $(".logo"), canvas = $("canvas"), beam = $(".beam");
const { sin, cos, min, max, abs, hypot, random, PI } = Math, clamp = (x, a, b) => min(b, max(a, x));
const SKIES = ["#ff1a6b", "#00d9ff", "#bbff00"];                                       // the logo's own colours

// An antenna is a ball on a springy stem. It has no will of its own: it only moves because the head under it does, and lags behind.
// foot: where the stem leaves the head (units of the logo, from the middle). stem: from there to the middle of the ball. leans: to the left is plus
class Antenna {
  constructor(foot, stem, leans, hz) { Object.assign(this, { foot, stem, leans, w: 2 * PI * hz, side: 0, front: 0, vs: 0, vf: 0 }) }
  // ax, ay, az: how the head speeds up at the foot of the stem
  step(dt, ax, ay, az) {
    const t = this.leans + this.side, k = 2.7 / this.stem, stiff = x => this.w * this.w * x * (1 + 8 * x * x), drag = 2 * .115 * this.w;          // the further it bends the harder it pulls back
    this.vs += ((sin(t) * ay + cos(t) * ax) * k - stiff(this.side) - drag * this.vs) * dt; this.vf += ((sin(this.front) * ay - az) * k - stiff(this.front) - drag * this.vf) * dt; this.side += this.vs * dt; this.front += this.vf * dt;
  }
  get bend() { return [.44 * Math.tanh(this.side / .44), .44 * Math.tanh(this.front / .44)] }
}

async function start() {
  const L = await Logo(canvas, "logo.bin"), S = structuredClone(L.still), N = L.LETTERS.length, CATS = ["lime", "cyan"];
  const turn = new Spring(.9, .8), nod = new Spring(.9, .8), dip = new Spring(1.5, .3), hop = { lime: new Spring(1.9, .3), cyan: new Spring(2.1, .3) }, letters = L.LETTERS.map(() => new Spring(2.6, .28));
  const feel = { lime: new Antenna([-170, 212, 57], 148, .2, 2.3), cyan: new Antenna([258, 212, 57], 92, -.25, 2.8) }, lids = { lime: 1.6, cyan: 2.9 }, later = []; hop.lime.kick = hop.cyan.kick = 0;
  let to = [0, 0], since = -9, drag = null, sky = 0, fading = 0, last = 0, time = 0, woke = 0, skip = false, unit = 1;

  // How sharp: the canvas has exactly the pixels of the screen it is on, and sits exactly on them. The logo is drawn up to twice as big as that, and brought down for calm edges.
  // A machine that cannot keep up gets a smaller drawing; the canvas stays as it is.
  const touch = matchMedia("(pointer: coarse)").matches, strong = navigator.hardwareConcurrency >= 8 && (navigator.deviceMemory ?? 8) >= 8, most = touch ? 1500 : strong ? 2500 : 2000; let easy = 0, count = 0, sum = 0, slow = 0, before = 0;
  const size = () => {
    const d = devicePixelRatio || 1, r = box.getBoundingClientRect(), n = Math.round(r.width / 881 * 1160 * d), on = (from, at) => Math.round(at * d) / d - from; if (!n) return;
    unit = r.width / 881; const y = r.top + scrollY; canvas.style.cssText = `width:${n / d}px;height:${n / d}px;transform:none;left:${on(r.left, r.left + r.width / 2 - n / d / 2)}px;top:${on(y, y + r.height / 2 - n / d / 2)}px`;
    if (canvas.width != n) canvas.width = canvas.height = n; L.sharp = max(.5, min(2, max(1, most / n)) * .75 ** easy);
  };
  const pace = dt => {
    if (time < 2 || time - woke > 40 || dt > .4 || (sum += dt, ++count < 45)) return; const mean = sum / count; count = sum = 0; slow = mean > .026 ? slow + 1 : 0;      // a page that is still loading is slow for other reasons
    if (before > 0 && mean > before * .85) { easy = 0; before = -1; size() }             // less did not help, so it is not the logo that is slow
    else if (before >= 0 && slow > 1 && easy < 4) { before = mean; easy++; slow = 0; size() } else if (before > 0) before = 0;
  };
  const again = () => { size(); L.draw(S) }; new ResizeObserver(again).observe(box); addEventListener("resize", again); size(); const home = L.draw(S);          // home: where the light leaves the saucer when nothing moves

  // ---- what a poke does
  // a jump: down on its haunches first, then off. A cat that is in the air already only gets a push
  const push = (who, v) => { const h = hop[who]; h.kick += v - h.v; h.v = v };
  const jump = (who, power = 1) => { const h = hop[who]; lids[who] = time; if (h.x > 3) push(who, min(h.v + 260 * power, 560)); else { push(who, -210 * power); later.push([time + .08, () => push(who, 600 * power)]) } };
  const ripple = (from, power = 1) => letters.forEach((l, i) => later.push([time + abs(i - from) * .035, () => l.v += 15 * power * .93 ** abs(i - from)]));
  const LEFT = [[67, 214, 354, 479, 547, 719], [48, 107, 264, 334, 460, 572, 668, 773]];
  function poke(x, y) {                                                                 // in pixels of the drawn logo
    if (hypot((x - 509) / 172, (y - 146) / 104) < 1) { dip.v -= 260; sky = (sky + 1) % SKIES.length; root.style.setProperty("--sky", SKIES[sky]); $("meta[name=theme-color]").content = SKIES[sky]; fading = time + 1; feel.lime.vs -= 1.7; feel.cyan.vs += 1.7 }
    else if (y > 594 && y < 938) { const row = y < 780 ? 0 : 1, c = LEFT[row], i = max(0, c.filter(l => l < x + 12).length - 1); ripple(i + (row ? 6 : 0)) }
    else if (hypot(x - 300, y - 420) < 205 || hypot(x - 282, y - 133) < 62 || (x > 90 && x < 480 && y > 200 && y < 600)) jump("lime");
    else if (hypot(x - 700, y - 430) < 200 || hypot(x - 746, y - 188) < 60 || (x > 510 && x < 885 && y > 230 && y < 600)) jump("cyan");
  }
  const spot = e => { const r = canvas.getBoundingClientRect(); return [(e.clientX - r.left - r.width / 2) / unit + 466, (e.clientY - r.top - r.height / 2) / unit + 488] };
  addEventListener("pointermove", e => {
    woke = time;
    if (drag) { const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.far = max(drag.far, hypot(dx, dy)); if (e.pointerType != "mouse") { to = [clamp(drag.t + dx * .0042, -.42, .42), clamp(drag.n + dy * .003, -.13, .24)]; since = time; return } }
    if (e.pointerType == "mouse") { const r = box.getBoundingClientRect(), x = (e.clientX - r.left - r.width / 2) / innerWidth * 2, y = (e.clientY - r.top - r.height / 2) / innerHeight * 2; to = [clamp(x, -1, 1) * .4, clamp(y, -.6, 1) * .2]; since = time }
  });
  box.addEventListener("pointerdown", e => drag = { x: e.clientX, y: e.clientY, t: turn.x, n: nod.x, far: 0 });
  addEventListener("pointerup", e => { if (drag && drag.far < 9) { woke = time; poke(...spot(e)) } drag = null }); addEventListener("pointercancel", () => drag = null);
  root.addEventListener("pointerleave", () => since = min(since, time - 2));

  // ---- one picture
  function pose(dt) {
    time += dt; for (let i = later.length; i--;) if (later[i][0] <= time) later.splice(i, 1)[0][1]();
    const w = clamp(1 - (time - since - 2.5) / 2, 0, 1), it = .2 * sin(time * .62), im = .05 * sin(time * .9 + 1) + .015, tt = it + (to[0] - it) * w, nn = im + (to[1] - im) * w; let steps = Math.ceil(dt * 240);
    for (const h = dt / steps; steps--;) {
      const v = CATS.map(k => hop[k].v - hop[k].kick), t0 = turn.v, n0 = nod.v; turn.step(h, tt); nod.step(h, nn); dip.step(h); letters.forEach(l => l.step(h));
      const t = (turn.v - t0) / h, n = (nod.v - n0) / h; CATS.forEach((k, i) => { hop[k].step(h); const [x, y, z] = feel[k].foot, up = (hop[k].v - v[i]) / h; hop[k].kick = 0; feel[k].step(h, (z + 90) * t, up - z * n, y * n - x * t + up * .3) });
    }
    if (time < fading) S.feline = light(getComputedStyle(root).backgroundColor.match(/[\d.]+/g).slice(0, 3).map(Number));      // the word FELINE has the colour of the page, also while that fades
    S.time = time; S.turn = turn.x; S.nod = nod.x; S.ufo = [3 * sin(time * 1.05), max(-34, 5 * sin(time * 1.7) + dip.x), .022 * sin(time * 1.3) - turn.v * .05, max(0, -dip.x) * .004]; S.beam = .09; S.lamps = [0, 1, 2].map(i => .8 * max(0, sin(time * 3.2 - i * .9)) ** 6); S.letters = letters.map(l => clamp(l.x, -.35, 1.6));
    for (const k of CATS) {
      const c = S[k], x = hop[k].x; c.hop = 70 * Math.tanh(max(0, x) / 70); c.squash = clamp(-x * .0036, 0, .07) - clamp(x * .0007, 0, .025); c.feel = feel[k].bend;
      const b = time - lids[k]; c.lids = b < 0 ? 0 : b < .07 ? b / .07 : b < .11 ? 1 : b < .21 ? 1 - (b - .11) / .1 : 0; if (b > .25) lids[k] = time + (random() < .18 ? .08 : 2 + random() * 4.5);
    }
    const [x, y] = L.draw(S); beam.style.transform = `translate(${((x - home[0]) * unit).toFixed(2)}px,${((home[1] - y) * unit).toFixed(2)}px) skewX(${(-turn.x * 7).toFixed(2)}deg)`;
  }
  let seen = true; new IntersectionObserver(e => seen = e.at(-1).isIntersecting).observe(box);
  function frame(now) {
    if (L.gl.isContextLost()) { box.classList.remove("alive"); return }
    requestAnimationFrame(frame); const dt = (now - last) / 1000; if (dt < .0125 || !seen) return;      // 60 pictures a second are enough, and none while the reader is further down
    if (time - woke > 40 && (skip = !skip)) return;                                       // nobody is looking any more: half of them
    last = now; pace(dt); pose(min(dt, .05));
  }
  pose(0); box.classList.add("alive"); [[.25, () => ripple(0, .8)], [.45, () => jump("lime", .8)], [.62, () => jump("cyan", .8)]].forEach(([t, f]) => later.push([time + t, f]));
  requestAnimationFrame(t => { last = t; requestAnimationFrame(frame) }); globalThis.logo = { L, S, pose, poke, jump, ripple, turn, nod, feel, hop, size };
}

// people who asked their device for less motion, or for less data, keep the still picture
if (!matchMedia("(prefers-reduced-motion: reduce)").matches && !navigator.connection?.saveData) start().catch(e => console.info("The logo stays a picture:", e.message));
