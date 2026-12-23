// What the logo does on the page: it looks at the pointer, breathes, blinks, and minds being poked.
import { Logo, Spring } from "./logo.js";

const $ = q => document.querySelector(q), root = document.documentElement, box = $(".logo"), canvas = $("canvas"), beam = $(".beam");
const { sin, cos, min, max, abs, hypot, random, PI } = Math, clamp = (x, a, b) => min(b, max(a, x));
const SKIES = ["#ff1a6b", "#00d9ff", "#bbff00"];                                       // the logo's own colours

async function start() {
  const L = await Logo(canvas, "logo.bin"), S = structuredClone(L.still), N = L.LETTERS.length;
  const turn = new Spring(.9, .8), nod = new Spring(.9, .8), dip = new Spring(1.5, .3), hop = { lime: new Spring(1.9, .3), cyan: new Spring(2.1, .3) }, letters = L.LETTERS.map(() => new Spring(2.6, .28));
  const feel = { lime: [new Spring(2.3, .07), new Spring(2, .07)], cyan: [new Spring(2.7, .07), new Spring(2.3, .07)] }, lids = { lime: 1.6, cyan: 2.9 }, later = [];
  let to = [0, 0], since = -9, drag = null, sky = 0, last = 0, time = 0, woke = 0, skip = false, unit = 1;

  // drawn at twice the size, so that edges are clean on any screen; less on a machine that cannot keep up
  let sharp = 2, count = 0, sum = 0, before = 0;
  const size = () => { const w = canvas.clientWidth; canvas.width = canvas.height = min(1900, Math.round(w * sharp)); unit = w / 1160 };
  const pace = dt => {
    if (dt > .4 || (sum += dt, ++count < 45)) return; const mean = sum / count; count = sum = 0;
    if (before && mean > before * .85) { sharp = 2; before = -1; size() }                // less did not help, so it is not the logo that is slow
    else if (before >= 0 && mean > .026 && sharp > 1) { before = mean; sharp -= .5; size() } else if (before > 0) before = 0;
  };
  new ResizeObserver(() => { size(); L.draw(S) }).observe(canvas); size();

  // ---- what a poke does
  const jump = (who, power = 1) => { hop[who].v += 430 * power; lids[who] = time; feel[who][0].v += (random() < .5 ? -1 : 1) * 3.4 * power; feel[who][1].v -= 4 * power };
  const ripple = (from, power = 1) => letters.forEach((l, i) => later.push([time + abs(i - from) * .035, () => l.v += 15 * power * .93 ** abs(i - from)]));
  const LEFT = [[67, 214, 354, 479, 547, 719], [48, 107, 264, 334, 460, 572, 668, 773]];
  function poke(x, y) {                                                                 // in pixels of the drawn logo
    if (hypot((x - 509) / 172, (y - 146) / 104) < 1) { dip.v -= 260; sky = (sky + 1) % SKIES.length; root.style.setProperty("--sky", SKIES[sky]); $("meta[name=theme-color]").content = SKIES[sky]; feel.lime[0].v += 1.6; feel.cyan[0].v -= 1.6 }
    else if (y > 594 && y < 938) { const row = y < 780 ? 0 : 1, c = LEFT[row], i = max(0, c.filter(l => l < x + 12).length - 1); ripple(i + (row ? 6 : 0)) }
    else if (hypot(x - 300, y - 420) < 205 || hypot(x - 282, y - 133) < 62 || (x > 90 && x < 480 && y > 200 && y < 600)) jump("lime");
    else if (hypot(x - 700, y - 430) < 200 || hypot(x - 746, y - 188) < 60 || (x > 510 && x < 885 && y > 230 && y < 600)) jump("cyan");
  }
  const spot = e => { const r = canvas.getBoundingClientRect(); return [(e.clientX - r.left - r.width / 2) / unit + 466, (e.clientY - r.top - r.height / 2) / unit + 488] };
  addEventListener("pointermove", e => {
    woke = time;
    if (drag) { const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.far = max(drag.far, hypot(dx, dy)); if (e.pointerType != "mouse") { to = [clamp(drag.t + dx * .0042, -.5, .5), clamp(drag.n + dy * .003, -.16, .26)]; since = time; return } }
    if (e.pointerType == "mouse") { const r = box.getBoundingClientRect(), x = (e.clientX - r.left - r.width / 2) / innerWidth * 2, y = (e.clientY - r.top - r.height / 2) / innerHeight * 2; to = [clamp(x, -1, 1) * .44, clamp(y, -.6, 1) * .2]; since = time }
  });
  box.addEventListener("pointerdown", e => drag = { x: e.clientX, y: e.clientY, t: turn.x, n: nod.x, far: 0 });
  addEventListener("pointerup", e => { if (drag && drag.far < 9) { woke = time; poke(...spot(e)) } drag = null }); addEventListener("pointercancel", () => drag = null);
  root.addEventListener("pointerleave", () => since = min(since, time - 2));

  // ---- one picture
  function pose(dt) {
    time += dt; for (let i = later.length; i--;) if (later[i][0] <= time) later.splice(i, 1)[0][1]();
    const w = clamp(1 - (time - since - 2.5) / 2, 0, 1), it = .2 * sin(time * .62), im = .05 * sin(time * .9 + 1) + .015, tt = it + (to[0] - it) * w, nn = im + (to[1] - im) * w; let steps = Math.ceil(dt * 240);
    for (const h = dt / steps; steps--;) {
      const v0 = turn.v, n0 = nod.v; turn.step(h, tt); nod.step(h, nn); dip.step(h); letters.forEach(l => l.step(h));
      for (const k of ["lime", "cyan"]) { const u0 = hop[k].v; hop[k].step(h); feel[k][0].v += (turn.v - v0) * 1.1; feel[k][1].v += (nod.v - n0) * 1.3 - (hop[k].v - u0) * .0022; feel[k][0].step(h); feel[k][1].step(h) }
    }
    S.time = time; S.turn = turn.x; S.nod = nod.x; S.ufo = [3 * sin(time * 1.05), 5 * sin(time * 1.7) + dip.x, .022 * sin(time * 1.3) - turn.v * .05, dip.x * .004]; S.beam = .09; S.lamps = [0, 1, 2].map(i => .8 * max(0, sin(time * 3.2 - i * .9)) ** 6); S.letters = letters.map(l => clamp(l.x, -.35, 1.6));
    for (const k of ["lime", "cyan"]) {
      const c = S[k], x = hop[k].x; c.hop = max(0, x); c.squash = clamp(-x * .0028, 0, .07) - clamp(x * .0006, 0, .02); c.feel = [clamp(feel[k][0].x, -.42, .42), clamp(feel[k][1].x, -.5, .5)];
      const b = time - lids[k]; c.lids = b < 0 ? 0 : b < .07 ? b / .07 : b < .11 ? 1 : b < .21 ? 1 - (b - .11) / .1 : 0; if (b > .25) lids[k] = time + (random() < .18 ? .08 : 2 + random() * 4.5);
    }
    const [x, y] = L.draw(S); beam.style.transform = `translate(${((x - 41.6) * unit).toFixed(2)}px,${((280.7 - y) * unit).toFixed(2)}px) skewX(${(-turn.x * 7).toFixed(2)}deg)`;
  }
  function frame(now) {
    if (L.gl.isContextLost()) { box.classList.remove("alive"); return }
    requestAnimationFrame(frame); const dt = (now - last) / 1000; if (dt < .0125) return;    // 60 pictures a second are enough
    if (time - woke > 40 && (skip = !skip)) return;                                       // nobody is looking any more: half of them
    last = now; pace(dt); pose(min(dt, .05));
  }
  pose(0); box.classList.add("alive"); [[.25, () => ripple(0, .8)], [.45, () => jump("lime", .8)], [.62, () => jump("cyan", .8)]].forEach(([t, f]) => later.push([time + t, f]));
  requestAnimationFrame(t => { last = t; requestAnimationFrame(frame) }); globalThis.logo = { L, S, pose, poke, jump, ripple, turn, nod };
}

// people who asked their device for less motion, or for less data, keep the still picture
if (!matchMedia("(prefers-reduced-motion: reduce)").matches && !navigator.connection?.saveData) start().catch(e => console.info("The logo stays a picture:", e.message));
