# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Things that stand in more than one room. Each is built once (kit.prop) and put down with kit.place. All stand on z = 0 and look to -y."""
import math, random
import numpy as np
from mathutils import Vector, Matrix

import kit as k, stuff as s, fire
from kit import T, rot, at, Bag, prop, place, box, lathe, pipe, ball, sheet

cos, sin, pi = math.cos, math.sin, math.pi
LEG = [(0, 0), (.011, 0), (.014, .05), (.018, .12), (.012, .15), (.020, .17), (.012, .19), (.019, .27), (.021, .34), (.014, .41), (.011, .455)]


def between(a, b): a, b = Vector(a), Vector(b); return Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4(), (b - a).length


def stick(bag, a, b, line, sides=12, bend=0.):
    """A turned stick from a to b; line says how it swells on the way (radius, share of the way)."""
    M, L = between(a, b); q = random.Random(round(sum(7.3 * v * (i + 1) for i, v in enumerate((*a, *b))), 4)); fat = q.uniform(.88, 1.16)
    if not k.LIGHT and not k.SIMPLE:                                         # in the film version with a real knife
        n = max(16, int(L / .0055)); z = np.linspace(0, L, n); w = np.linspace(0, 2 * pi, 31); t, r = np.array(sorted((min(1, max(0, t + (q.uniform(-.018, .018) if 0 < t < 1 else 0))), r * fat * q.uniform(.94, 1.07)) for r, t in line)).T; r0 = np.interp(z / L, t, r); r0 = np.convolve(np.pad(r0, 2, "edge"), (.1, .2, .4, .2, .1), "valid"); r0 = np.r_[1e-5, r0, 1e-5]; z = np.r_[0, z, L]; rr = r0[:, None] * k.knife(w, z, q.randrange(1 << 30), bite=(.05, .17)); m = np.array(M); X = np.stack([rr * np.cos(w) + bend * np.sin(pi * z / L)[:, None], rr * np.sin(w), np.repeat(z[:, None], len(w), 1)], -1); bag.grid(X @ m[:3, :3].T + m[:3, 3], np.stack(np.broadcast_arrays(z[:, None], w[None] * .02), -1), None, close=True); return
    lathe("", [(r * fat * q.uniform(.94, 1.07), min(1, max(0, t + (q.uniform(-.018, .018) if 0 < t < 1 else 0))) * L) for r, t in line], None, M, .002, sides, bag)      # whittled, so no two are alike


SPINDLE = [(.0055, 0), (.0075, .35), (.0085, .45), (.0055, 1)]
TURNED = [(.012, 0), (.015, .12), (.020, .30), (.013, .36), (.021, .40), (.013, .44), (.020, .62), (.022, .78), (.015, .92), (.012, 1)]


def gouged(P, t, seed):
    """A seat as the gouge left it: shallow scoops, one over the other, mostly along the grain."""
    r = np.random.default_rng(seed); deep = np.zeros(P.shape[:2]); K = 120
    for x, y, a, w, l, d in zip(r.uniform(-.25, .25, K), r.uniform(-.24, .24, K), r.normal(0, .35, K), r.uniform(.016, .026, K), r.uniform(.040, .075, K), r.uniform(.0012, .0026, K)):
        u, v = P[..., 0] - x, P[..., 1] - y; deep = np.maximum(deep, d * (1 - ((u * cos(a) + v * sin(a)) / w) ** 2 - ((v * cos(a) - u * sin(a)) / l) ** 2))
    P = P.copy(); P[..., 2] -= deep * (1 - t[:, None] ** 10); return P


def chairs():
    dark, pale = s.wood((62, 42, 30), (26, 17, 12), .32, 1., "chairs, dark", 1.3, rubbed=("disc", .06, .20), whittled=1.), s.wood((184, 148, 104), (112, 78, 48), .16, 1., "chairs, pale", 1.3, rubbed=("disc", .06, .20), whittled=1.); wd = s.seat(); blue = s.potclay((78, 106, 112), "chairs, painted", .58, .5, .4, 1., .9, (168, 118, 74), spots=(("z", .185, .026), ("z", .965, .045), ("z", .012, .030), ("y", -.205, .030, .425, .470), ("p", 0, .02, .445, .16)), bare=.135)      # bought one by one over the years
    for name, arms, wd_, big in (("windsor", 0, wd, 1.), ("windsor, second", 0, blue, .985), ("windsor, third", 0, wd, 1.02), ("windsor, dark", 0, dark, 1.035), ("windsor, dark, second", 0, dark, .99), ("windsor, pale", 0, pale, .965), ("windsor, pale, second", 0, pale, 1.01), ("windsor with arms", 1, wd, 1.), ("windsor with arms, dark", 1, dark, 1.03)):
        with prop(name):
            q_ = random.Random(name); o_ = lambda v: q_.uniform(-v, v); g = Bag(); W, D, H = (.44, .42, .45) if not arms else (.54, .45, .44); skew, tall = o_(.030), 1 + o_(.045)                                # every chair came out a little different
            n, rings = (20, 5) if k.LIGHT else (168, 54)                       # the seat: a saddle hollowed out by hand
            def top(a, t): x, y = cos(a) * t, sin(a) * t; return (x * W / 2 * (1 + .06 * sin(a) * -1), y * D / 2, H - .016 * (1 - abs(t - .55) / .55) * (1 if t < 1 else 0) + .010 * max(0, -y) * (1 - min(1, abs(x) * 4)) - .010 * t ** 8)
            A = np.linspace(0, 2 * pi, n + 1); t = np.linspace(0, 1, rings + 1); P = np.array([[top(a, q) for a in A] for q in t]); P = P if k.LIGHT else gouged(P, t, q_.randrange(9999)); g.grid(P, np.stack([P[..., 1], P[..., 0]], -1), .4, close=True); und = P[-1]; e = np.stack([und, und - [0, 0, .018], und * [.93, .93, 1] - [0, 0, .034]]); g.grid(e, np.stack([np.broadcast_to(A * .25, e.shape[:2]), e[..., 2]], -1), .4, close=True)
            leg = [(-.15, -.13, -.21, -.20), (.15, -.13, .21, -.20), (-.13, .13, -.18, .21), (.13, .13, .18, .21)]; j = []
            leg = [tuple(v + o_(.008 if i < 2 else .016) for i, v in enumerate(l)) for l in leg]
            for x0, y0, x1, y1 in leg: stick(g, (x1, y1, 0), (x0, y0, H - .02), TURNED); j.append([Vector((x1, y1, 0)).lerp(Vector((x0, y0, H - .02)), q) for q in (.38, .45)])
            stick(g, j[0][0], j[2][0], [(.008, 0), (.014, .5), (.008, 1)]); stick(g, j[1][0], j[3][0], [(.008, 0), (.014, .5), (.008, 1)]); stick(g, (j[0][0] + j[2][0]) / 2, (j[1][0] + j[3][0]) / 2, [(.008, 0), (.014, .3), (.011, .5), (.014, .7), (.008, 1)])
            hoop = [(-W * cos(pi * q) * (.325 + .165 * sin(pi * q)), D * .335 + .15 * sin(pi * q), H - .012 + ((.50 if not arms else .56) * tall + .012) * sin(pi * q) ** .62) for q in np.linspace(0, 1, 19)]; hoop = [(x + skew * (z - H) * 2 + .006 * sin(9 * z + skew * 99), y, z) for x, y, z in hoop]; pipe("", hoop, .0125, None, bag=g, curve=False, flat=.85, sides=10, cut=q_.randrange(9999))
            bent = q_.sample(range(2, 7), 2); bow = q_.choice((-1, 1)) * .009
            for i in range(1, 8): q = i / 8; fat_ = q_.uniform(.82, 1.24); x = -W * .36 + W * .72 * q; h = min(hoop, key=lambda p: abs(p[0] - x * 1.12) if p[2] > H + .15 else 9); stick(g, (x + o_(.007), D * .40 - .02 * abs(q - .5) + o_(.005), H - .01), h, [(r_ * fat_, t_) for r_, t_ in SPINDLE], 8, bend=bow if i in bent else 0.)
            if arms:
                arm = [(-.27, -.12, H + .23), (-.285, .02, H + .235), (-.25, .17, H + .24), (-.12, .25, H + .245), (.12, .25, H + .245), (.25, .17, H + .24), (.285, .02, H + .235), (.27, -.12, H + .23)]; pipe("", arm, .021, None, bag=g, flat=.55, cut=q_.randrange(9999))
                for sg in (1, -1): stick(g, (sg * .22, -.10, H - .01), (sg * .272, -.09, H + .225), [(.010, 0), (.018, .4), (.010, .55), (.015, .75), (.009, 1)]); [stick(g, (sg * (.21 - .02 * i), .02 + i * .07, H - .01), (sg * (.283 - .025 * i), .03 + i * .08, H + .23), SPINDLE, 8) for i in range(2)]
            g.done(name, wd_, Matrix.Diagonal((big, 2 - big, big, 1)))
    for name, wd, H in (("bar stool", wd, .76), ("bar stool, dark", dark, .735)):
      with prop(name):
        g = Bag(); lathe("", [(0, H - .035), (.155, H - .035), (.172, H - .020), (.170, H), (.150, H + .006), (0, H - .004)], None, None, .008, bag=g); f = []
        for i in range(4): a = pi / 4 + i * pi / 2; p, q = Vector((cos(a) * .20, sin(a) * .20, 0)), Vector((cos(a) * .115, sin(a) * .115, H - .03)); stick(g, p, q, TURNED); f.append((p, q))
        for z in (.26, .48): r = [a.lerp(b, z / H) for a, b in f]; [stick(g, r[i], r[(i + 1) % 4], [(.008, 0), (.012, .5), (.008, 1)], 10) for i in range(4)]
        g.done("bar stool", wd); c = Bag(); lathe("", [(.150, H + .004), (.158, H + .02), (.140, H + .045), (.08, H + .058), (0, H + .06)], None, None, .01, bag=c); c.done("stool cushion", s.leather()); lathe("nails", [(.158, H - .001), (.161, H + .004), (.158, H + .010)], s.brass(.2), None, 0)
    with prop("low stool"):
        g = Bag(); H = .44; lathe("", [(0, H - .03), (.15, H - .03), (.168, H - .015), (.160, H), (0, H - .004)], None, None, .008, bag=g)
        for i in range(3): a = i * 2 * pi / 3; stick(g, (cos(a) * .19, sin(a) * .19, 0), (cos(a) * .10, sin(a) * .10, H - .02), TURNED)
        g.done("low stool", wd)


def tables():
    top = s.wood((112, 66, 36), (46, 24, 14), .42, .9, "table top", 1.1, 0., 0., 0., carved=True); laid_ = s.wood((112, 66, 36), (46, 24, 14), .42, .9, "round top", 1.1, 1.0, 1., 1., boards=.146, rubbed=("rim", .20, .33))
    for kind, name_ in enumerate(("table", "table, second", "table, third")):
      with prop(name_):                                                     # cast iron, three legs, as in every pub since 1880
        ir = s.black(); g = Bag()
        for i in range(3):
            a = pi / 2 + i * 2 * pi / 3; d = Vector((cos(a), sin(a), 0)); P = [d * .20 + Vector((0, 0, .715)), d * .235 + Vector((0, 0, .60)), d * .15 + Vector((0, 0, .42)), d * .16 + Vector((0, 0, .27)), d * .27 + Vector((0, 0, .10)), d * .315 + Vector((0, 0, .03))]; pipe("", P, .021, None, bag=g, flat=.7, taper=.9)
            lathe("", [(0, 0), (.030, 0), (.034, .015), (.026, .035), (0, .042)], None, Matrix.Translation(d * .32), .006, bag=g); lathe("", [(0, -.012), (.045, -.012), (.050, 0), (.045, .012), (0, .012)], None, Matrix.Translation(d * .235 + Vector((0, 0, .60))) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4(), .004, 24, bag=g)
            pipe("", [d * .15 + Vector((0, 0, .42)), d * .10 + Vector((0, 0, .50)), d * .04 + Vector((0, 0, .47)), d * .06 + Vector((0, 0, .41))], .010, None, bag=g, taper=.5)
        lathe("", [(0, .30), (.10, .30), (.112, .31), (.10, .322), (0, .322)], None, None, .004, bag=g); lathe("", [(.14, .355), (.152, .355), (.152, .375), (.14, .375), (.14, .355)], None, None, .002, bag=g); lathe("", [(0, .705), (.24, .705), (.24, .716), (0, .716)], None, None, .003, bag=g); g.done("iron foot", ir)
        k.laid(lathe("table top", [(0, .716), (.335, .716), (.345, .724), (.345, .742), (.335, .75), (0, .75)], laid_, None, .005), .4) if k.SIMPLE else __import__("bench").slice_("table top", .345, .712, .750, 11 + kind)
    with prop("long table"):
        g = Bag(); L, W, H = 2.10, .78, .75; n = 4
        for i in range(n): g.box((L + k.R.uniform(-.004, .004), W / n - .002, .045), T(0, -W / 2 + (i + .5) * W / n, H - .0225 + k.R.uniform(-.001, .001)), .006, 2, long=0)
        for sg in (1, -1):
            g.box((.07, W - .10, .08), T(sg * .80, 0, .04), .014, 2, long=1); g.box((.07, W - .14, .06), T(sg * .80, 0, H - .075), .008, 2, long=1)
            for y in (-.17, .17): lathe("", [(.045, .08), (.05, .10), (.05, .13), (.032, .16), (.058, .30), (.062, .38), (.036, .50), (.05, .54), (.05, .64), (.045, H - .10)], None, T(sg * .80, y, 0), .006, 28, g)
        g.box((1.60, .06, .09), T(0, 0, .22), .008, 2, long=0)
        for sg in (1, -1): g.box((.045, .10, .03), T(sg * .86, 0, .22), .004, 1)
        g.done("long table", top)
    with prop("bench"):
        g = Bag(); g.box((1.9, .30, .045), T(0, 0, .435), .010, 2, long=0)
        for sg in (1, -1): g.box((.05, .27, .41), T(sg * .74, 0, .205) @ rot(sg * 4, "Y"), .008, 2, long=2)
        g.box((1.42, .035, .10), T(0, 0, .34), .006, 1, long=0); g.done("bench", s.oak())


def burger(M, seed=5, bitten=False, tall=1.):
    """What it is all about. Every one is built by a different hurry: another lean, another bun. bitten: somebody has started."""
    r = random.Random(seed); ph = [r.uniform(0, 6) for _ in range(6)] if seed != 5 else [1, 2, .5, 1, 2, 0]; tan_ = r.uniform(-14, 14); bun = s.plain((190 + tan_, 112 + tan_, 48 + tan_ * .6), .42, "bun"); n = 96 if not k.LIGHT else (60 if bitten else 28) if not k.SIMPLE else (36 if bitten else 20); A = np.linspace(0, 2 * pi, n + 1)
    bite = [(Vector((.012 + q * .024, -.068 + abs(q) * .010)), .034) for q in (-1, 0, 1)]
    def lim(a):                                                             # how far from the middle there is still burger
        if not bitten: return 1.
        out = 1.; d = Vector((cos(a), sin(a)))
        for c, q in bite: b_ = d.dot(c); D = b_ * b_ - c.length_squared + q * q; out = min(out, b_ - math.sqrt(D)) if D > 0 and b_ > 0 else out
        return out
    LIM = np.array([lim(a) for a in A]); lean = lambda i: (r.uniform(-.004, .004), r.uniform(-.004, .004)) if seed != 5 else (0, 0)
    def turned(name, line, mat, z0=0., tilt=0.):
        L = []
        for i, p in enumerate(line):                                          # round the corners of the line, as a lathe would
            p = np.array(p, float)
            if i in (0, len(line) - 1): L.append(p); continue
            u, v = np.array(line[i - 1]) - p, np.array(line[i + 1]) - p; q = min(.007, .45 * np.linalg.norm(u), .45 * np.linalg.norm(v)); u, v = p + u / np.linalg.norm(u) * q, p + v / np.linalg.norm(v) * q; L += [(1 - w) ** 2 * u + 2 * w * (1 - w) * p + w * w * v for w in (0, .33, .67, 1)]
        ox, oy = lean(0); R_ = np.array([[min(p[0] * (1 + .018 * sin(2 * a + ph[0]) + .012 * sin(3 * a + ph[1])), q) for a, q in zip(A, LIM)] for p in L]); dent = random.Random(len(line) * 31 + seed); u_ = np.linspace(0, 1, len(L))[:, None]; R_ = R_ * (1 - sum(.045 * np.exp(-(((A - dent.uniform(0, 2 * pi) + pi) % (2 * pi) - pi) ** 2 / .07 + (u_ - dent.uniform(.35, .8)) ** 2 / .012)) for _ in range(7))); Z = np.array([p[1] for p in L])[:, None]; P = np.stack([R_ * np.cos(A) + ox, R_ * np.sin(A) + oy, z0 + Z * tall + tilt * R_ * np.sin(A + ph[2])], -1); g = Bag(); g.grid(P, np.stack([R_, np.broadcast_to(A * .05, R_.shape)], -1), .5, close=True); g.done(name, mat, M)
        if bitten:                                                          # the crumb inside, where the teeth went
            hit = [i for i in range(n + 1) if LIM[i] < line[1][0] * .97]
            if hit:
                lo, hi = min(p[1] for p in line), lambda q: max(np.interp(q, [p[0] for p in line[::-1]][:], [p[1] for p in line[::-1]]) if line[-1][0] < .01 and line[-1][1] > line[0][1] else line[-1][1], .004); q_ = np.linspace(0, 1, 6); W_ = np.array([[(cos(A[i]) * (LIM[i] + .0006 + .0012 * sin(40 * u + i)) + ox, sin(A[i]) * (LIM[i] + .0006 + .0012 * sin(40 * u + i)) + oy, z0 + (lo + (hi(LIM[i]) - lo) * (.10 + .84 * u)) * tall) for i in hit] for u in q_]); g = Bag(); g.grid(W_, W_[..., [0, 2]], .3); g.done("crumb", s.plain((236, 204, 146), .85, "crumb"), M)
    turned("bun, below", [(0, 0), (.046, 0), (.053, .006), (.053, .016), (.048, .020), (0, .020)], bun)
    def ring(name, r0, z, thick, mat, wave, lift, drop=0.):
        ox, oy = lean(1); rows = []; W = lambda a, k_, p: sin(k_ * a + p); f = lambda a: 1 + wave * (W(a, 5, ph[3]) + W(a, 9, ph[4]) * .6)
        for t_, dz in ((0, thick), (.6, thick), (1, thick * .8), (1.0, 0), (.6, 0)): rows.append([(cos(a) * min(r0 * t_ * (f(a) if t_ > .8 else 1), q + .002) + ox, sin(a) * min(r0 * t_ * (f(a) if t_ > .8 else 1), q + .002) + oy, (z + dz) * tall + (t_ > .8) * (lift * W(a, 11, ph[5]) - drop * abs(cos(2 * a + (ph[0] if seed != 5 else 0))) ** 3)) for a, q in zip(A, LIM)])
        P = np.array(rows); g = Bag(); g.grid(P, P[..., :2], .5, close=True); g.done(name, mat, M)
    ring("lettuce", .061, .020, .003, s.leaf((104, 156, 48)), .06, .0045); ring("patty", .056, .025, .017, s.plain((74, 40, 26), .6, "patty"), .03, .0015); ring("cheese", .060, .042, .003, s.plain((240, 164, 36), .38, "cheese"), .02, .001, .013); ring("tomato", .050, .045, .006, s.plain((186, 40, 26), .25, "tomato"), .01, .0005)
    turned("bun, above", [(0, .050), (.052, .050), (.057, .058), (.054, .074), (.040, .092), (.020, .101), (0, .103)], bun, 0., 0. if seed == 5 else .07); g = Bag()
    for i in range(12 if k.LIGHT else 60):
        a, h = i * 2.4 + ph[1], .15 + .8 * r.random(); q = .054 * h
        if q < lim(a) - .003: z = (.103 - .040 * h ** 2.6) * tall + (0 if seed == 5 else .07) * q * sin(a + ph[2]); g.box((.0042, .0026, .0016), T(cos(a) * q, sin(a) * q, z) @ rot(r.uniform(0, 360)) @ rot(h * 45, "Y"), .0008, 1)
    g.done("sesame", s.plain((240, 220, 170), .5, "sesame"), M)


def tableware():
    gl, beer, head, stout, cr = s.blown(), s.resin((228, 150, 44), "bitter"), s.plain((240, 226, 192), .7, "froth"), s.plain((22, 12, 9), .08, "stout"), s.plain((232, 210, 164), .6, "cream")
    for name, liquid, froth, full in (("pint", beer, head, .86), ("stout", stout, cr, .92), ("half drunk pint", beer, head, .45), ("empty glass", None, None, 0)):
        with prop(name):
            lathe("glass", [(0, 0), (.0285, 0), (.0300, .0002), (.0306, .0012), (.031, .004), (.036, .09), (.041, .112), (.0405, .122), (.043, .150), (.0415, .150), (.0385, .121), (.0388, .111), (.0335, .09), (.0288, .010), (0, .010)], gl, None, .0012)
            if liquid:
                h = .010 + full * .130; rr = lambda z: np.interp(z, [.004, .09, .112, .122, .15], [.0304, .0354, .0404, .0399, .0424]); zs = [z for z in (.010, .05, .09, .111, .121) if z < h - .012] + [h - .012]; lathe("beer", [(0, .0102)] + [(rr(z) - .0002, z) for z in zs] + [(0, h - .012)], liquid, None, 0); lathe("froth", [(0, h - .012), (rr(h - .012) - .0002, h - .012), (rr(h) - .0002, h + .002), (rr(h) * .8, h + .004), (0, h + .003)], froth, None, .001)
    with prop("wine glass"): lathe("foot", [(.0345, .0004), (.0350, .0012), (.0345, .0019), (.030, .0030), (.018, .0058), (.0085, .0105), (.0056, .0165)], gl, None, 0); lathe("stem", [(.0056, .0165), (.0046, .024), (.0042, .046), (.0048, .068), (.0078, .080), (.0120, .0855)], s.solid_glass(), None, 0); lathe("wine glass", [(.0120, .0855), (.022, .094), (.036, .117), (.038, .14), (.031, .175), (.030, .175), (.0365, .14), (.034, .119), (.020, .0975), (.008, .090), (0, .0885)], gl, None, .001)
    with prop("tankard"):
        pw = s.pewter(); lathe("tankard", [(0, 0), (.052, 0), (.054, .008), (.046, .016), (.043, .10), (.042, .13), (.0445, .134), (.041, .134), (.040, .10), (.042, .018), (0, .014)], pw, None, .002); pipe("handle", [(.043, 0, .118), (.075, 0, .120), (.088, 0, .085), (.075, 0, .045), (.045, 0, .032)], .0055, pw)
    for name, seed, chips, x0, turn, flag, tall in (("burger plate", 5, 26, -.025, 0, 1, 1.), ("burger plate, second", 11, 34, -.034, 70, 0, .92), ("burger plate, third", 23, 17, -.012, 200, 1, 1.09), ("burger plate, half eaten", 31, 8, -.030, 10, 0, .97)):
        with prop(name):
            r = random.Random(seed - 2); eaten = "half" in name; q = 1 + (seed % 4 - 1) * .012; lathe("plate", [(0, 0), (.075 * q, 0), (.085 * q, .004), (.132 * q, .016), (.136 * q, .020), (.128 * q, .020), (.085 * q, .010), (0, .009)], s.china() if seed != 11 else s.china((214, 224, 230)), None, .002); burger(T(x0, .01, .009) @ rot(turn), seed, eaten, tall); g = Bag()
            for i in range(chips // 2 if k.LIGHT else chips): g.box((r.uniform(.009, .013), .011, r.uniform(.035, .078)), T(.078 + r.gauss(0, .013), r.gauss(0, .026 if not eaten else .034), .018 + r.random() * (.026 if not eaten else .008)) @ rot(r.uniform(0, 360)) @ rot(r.uniform(58, 94), "Y"), .002, 1)
            g.done("chips", s.plain((222, 168, 78), .55, "chips"))
            if flag: pipe("flag stick", [(x0, .01, .08 * tall), (x0 + .004 * (seed % 3 - 1), .012, .162)], .0014, s.pine(), curve=False, sides=6); k.sheet("flag", lambda u, v: (x0 + .003 + .042 * u, .012 + .003 * math.sin(5 * u + seed), .160 - .026 * v + .013 * (2 * v - 1) * u * (u > .6) * -.6), 10, 4, s.plain((228, 112, 48), .7, "orange flag"), None, (.04, .03), .001)
            else: [lathe("gherkin", [(0, 0), (.011, 0), (.012, .0015), (.011, .003), (0, .003)], s.plain((112, 132, 52), .3, "gherkin"), T(.02 + i * .017, -.082 - i * .004, .0125) @ rot(8 * i, "X"), .001, 18) for i in range(3)]
            if eaten: g = Bag(); [g.box([r.uniform(.002, .006) for _ in range(3)], T(r.gauss(.01, .045), r.gauss(-.05, .03), .0125) @ rot(r.uniform(0, 360)), .0006, 1) for _ in range(26)]; g.done("crumbs", s.plain((214, 160, 92), .8, "crumbs")); k.lathe("sauce", [(0, .0102), (.020, .0104), (.023, .0098)], s.plain((150, 22, 14), .2, "ketchup"), T(.060, -.062, 0), 0, 24)
    with prop("candle"): lathe("candle stick", [(0, 0), (.048, 0), (.050, .006), (.018, .012), (.009, .03), (.015, .05), (.009, .07), (.018, .085), (.018, .095), (.011, .095), (.011, .085), (0, .085)], s.brass(.2), None, .003); lathe("candle", [(0, .085), (.0105, .085), (.0105, .20), (.008, .205), (0, .204)], s.plain((236, 226, 200), .5, "wax"), None, .002); fire.candle(T(0, 0, .203), .036, .0092)
    with prop("cutlery jar"):
        lathe("jar", [(0, 0), (.045, 0), (.048, .01), (.046, .12), (.050, .13), (.043, .13), (.041, .012), (0, .012)], s.enamel((232, 226, 208)), None, .003)
        for i in range(8): a = i * .8; pipe("fork", [(cos(a) * .015, sin(a) * .015, .02), (cos(a) * .036, sin(a) * .036, .20)], .004, s.steel(.2), curve=False, sides=6, flat=.4)
    with prop("sauce"): lathe("bottle", [(0, 0), (.027, 0), (.029, .01), (.029, .10), (.012, .15), (.011, .17), (0, .17)], s.plain((150, 22, 14), .2, "ketchup"), None, .004); lathe("cap", [(.012, .165), (.015, .168), (.014, .188), (.004, .20), (0, .20)], s.plain((236, 232, 222), .4, "cap"), None, .002)
    bottles = [("bottle, gin", (208, 228, 220), [(.036, 0), (.038, .02), (.038, .17), (.016, .215), (.014, .27)], (228, 214, 180)), ("bottle, rum", (96, 48, 18), [(.045, 0), (.047, .02), (.046, .12), (.030, .17), (.013, .20), (.013, .26)], (196, 170, 116)), ("bottle, whisky", (196, 120, 40), [(.037, 0), (.039, .01), (.039, .19), (.030, .215), (.014, .235), (.014, .29)], (232, 224, 200)), ("bottle, port", (24, 34, 22), [(.037, 0), (.038, .02), (.038, .19), (.018, .225), (.014, .30)], (214, 200, 168)), ("bottle, blue", (46, 92, 140), [(.034, 0), (.036, .02), (.036, .21), (.016, .24), (.015, .29)], (232, 230, 222))]
    for name, c, line, lab in bottles:
        with prop(name): h = line[-1][1]; lathe("bottle", [(0, 0), *line, (line[-1][0] + .003, h - .012), (line[-1][0] + .003, h), (0, h)], s.glass(c, .02), None, .005); r = line[1][0] + .0006; lathe("label", [(r, .05), (r, .135 if h > .27 else .10)], s.paper(lab), None, 0); lathe("cork", [(0, h), (.011, h), (.012, h + .022), (0, h + .022)], s.brass(.1) if "gin" in name else s.plain((58, 36, 24), .7, "cork"), None, .002)
    with prop("mug"): lathe("mug", [(0, 0), (.036, 0), (.040, .006), (.041, .085), (.042, .092), (.038, .092), (.037, .010), (0, .009)], s.enamel((236, 230, 216)), None, .003); pipe("handle", [(.040, 0, .078), (.066, 0, .074), (.068, 0, .036), (.041, 0, .022)], .005, s.enamel((236, 230, 216)), flat=1.4); lathe("tea", [(0, .078), (.0375, .078)], s.plain((122, 74, 40), .1, "tea"), None, 0)


# ---- light ----

SMART = (255, 190, 122)
def bulb(M, power=30., big=1., colour=SMART):
    """Clear thin glass, one warm thread of light bent twice inside it, and the thin ring that gives it away: it listens to the house. The room is lit by lamps nobody sees; this one only has to look lit."""
    N = M @ Matrix.Scale(big, 4); n = 24 if k.LIGHT else 48
    lathe("bulb", [(.0145, 0), (.0150, .012), (.026, .036), (.0405, .062), (.0445, .080), (.0405, .098), (.026, .112), (.011, .1168), (.0042, .1195), (.0030, .1235), (.0014, .1262), (0, .1266)], s.thin_glass(), N, .008, n).visible_shadow = False; lathe("stem", [(0, .0), (.0075, .002), (.0055, .016), (.0030, .026), (0, .028)], s.thin_glass(), N, .001, 12).visible_shadow = False
    p = lambda t: ((.0175 * sin(2 * pi * t * 1.5 + .3) * (.55 + .45 * sin(pi * t))), .0085 * cos(2 * pi * t * 1.5) * sin(pi * t), .034 + .050 * sin(pi * t) + .004 * cos(6 * pi * t)); pts = [p(t) for t in np.linspace(0, 1, 16 if k.LIGHT else 70)]; pipe("thread of light", pts, .00125, s.glow((255, 112, 26), power * .085), N, curve=False, sides=8)
    [pipe("wire", [(q * .0022, 0, .020), Vector(p(0 if q > 0 else 1))], .0005, s.steel(.1), N, curve=False, sides=5) for q in (1, -1)]; lathe("socket", [(0, -.045), (.0165, -.045), (.0185, -.04), (.0185, -.030), (.0170, -.027), (.0185, -.024), (.0185, -.006), (.0165, 0), (0, 0)], s.brass(.1), N, .002); lathe("smart ring", [(.0188, -.020), (.0198, -.020), (.0198, -.0165), (.0188, -.0165)], s.glow((70, 168, 172), .5, "smart ring"), N, 0)


def lights():
    br, ir = s.brass(.5), s.black()
    with prop("chandelier"):                                                 # an old ship's wheel, hung flat on ropes, with eight smart bulbs
        wd = s.oak(); g = Bag(); N = 8
        for r0, r1, z in ((.44, .50, .045), (.13, .17, .04)): lathe("", [(r0, -z / 2), (r1, -z / 2), (r1, z / 2), (r0, z / 2), (r0, -z / 2)], None, None, .006, 24 if k.LIGHT else 72, g, bent=True)
        for i in range(N): a = i * 2 * pi / N; d = Vector((cos(a), sin(a), 0)); stick(g, d * .06, d * .47, [(.016, 0), (.016, .2), (.024, .4), (.014, .55), (.020, .8), (.015, 1)]); stick(g, d * .49, d * .66, [(.012, 0), (.012, .15), (.020, .5), (.017, .8), (.008, 1)])
        lathe("", [(0, -.05), (.075, -.05), (.08, -.02), (.08, .02), (.075, .05), (0, .05)], None, None, .008, bag=g); g.done("old wheel", wd)
        for z in (-.025, .025): lathe("brass ring", [(.450, z - .005), (.490, z - .005), (.490, z + .005), (.450, z + .005), (.450, z - .005)], br, None, .002)
        g, p = Bag(), Bag()                                                  # the rim is eight pieces of oak, pegged together
        for i in range(N):
            a = (i + .5) * 360 / N; J = rot(a) @ T(.470, 0, 0); g.box((.0655, .0045, .0485), J, .001, 1)
            for q in (-.030, .030): lathe("", [(0, 0), (.0065, 0), (.006, .004), (0, .005)], None, J @ T(.0315, q, 0) @ rot(90, "Y"), .001, 8, p)
        g.done("joints", s.plain((24, 16, 12), .9, "shadow")); p.done("pegs", s.pine())
        lathe("cap", [(0, .05), (.05, .05), (.052, .06), (.02, .075), (.012, .10), (0, .10)], br, None, .003)
        for i in range(N): a = (i + .5) * 2 * pi / N; p = (.47 * cos(a), .47 * sin(a)); lathe("cup", [(0, .02), (.012, .02), (.03, .032), (.036, .046), (0, .046)], br, T(*p, 0), .002); bulb(T(*p, .09), 60., .9)
        for i in range(4): a = (i + .25) * pi / 2; k.rope("rope", [(.46 * cos(a), .46 * sin(a), .02), (0, 0, .62)], .010, curve=False, seed=i)
        lathe("ring", [(.022, .60), (.032, .60), (.032, .625), (.022, .625), (.022, .60)], ir, None, .002); [k.lamp("light of a bulb", "POINT", T(.47 * cos(a), .47 * sin(a), .165), 6.9, (1, .66, .36), .035, tag="evening house") for a in [(i + .5) * 2 * pi / N for i in range(N)]]; k.lamp("chandelier, down", "AREA", T(0, 0, -.06), 15, (1, .66, .36), .8, tag="evening house")
    with prop("wall lantern"): place("ship lantern", T(0, -.15, -.30)); pipe("bracket", [(0, 0, -.06), (0, -.05, .02), (0, -.12, .035), (0, -.15, .005)], .009, ir); lathe("rose", [(0, 0), (.045, 0), (.048, .006), (.03, .014), (0, .016)], ir, T(0, 0, -.06) @ rot(90, "X"), .003)
    with prop("pendant"):                                                    # over the counter: old ship's glass, new light
        lathe("shade", [(.012, .16), (.03, .155), (.06, .13), (.115, .04), (.118, .03), (.113, .03), (.108, .04), (.055, .124), (.026, .148), (.012, .15)], s.enamel((40, 74, 62), .9), None, .003); lathe("shade, inside", [(.105, .035), (.055, .118), (.02, .142)], s.plain((240, 232, 210), .3, "white enamel"), None, .003); lathe("neck", [(.012, .15), (.018, .15), (.018, .20), (.008, .215), (0, .215)], br, None, .002); bulb(T(0, 0, .145) @ rot(180, "X") @ T(0, 0, .045), 60., .8); k.lamp("pendant light", "SPOT", T(0, 0, .06), 80, (1, .70, .40), .05, spot=125, soft=.45, tag="evening house")
    with prop("street lantern"):
        g = Bag(); q = Bag(); b0, b1, z0, z1 = .10, .15, 0, .40; c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for i in range(4):
            a, b = c[i], c[(i + 1) % 4]; pipe("", [(a[0] * b0, a[1] * b0, z0), (a[0] * b1, a[1] * b1, z1)], .009, None, curve=False, bag=g); q.quad([(a[0] * b0, a[1] * b0, z0), (b[0] * b0, b[1] * b0, z0), (b[0] * b1, b[1] * b1, z1), (a[0] * b1, a[1] * b1, z1)])
            for z, w in ((z0, b0), (z1, b1)): pipe("", [(a[0] * w, a[1] * w, z), (b[0] * w, b[1] * w, z)], .011, None, curve=False, bag=g)
        lathe("", [(.225, z1), (.20, z1 + .03), (.07, z1 + .16), (.075, z1 + .20), (.02, z1 + .24), (.012, z1 + .30), (0, z1 + .31)], None, rot(45), .004, 4, g); lathe("", [(0, -.02), (.10, -.02), (.14, 0), (0, 0)], None, rot(45), .002, 4, g); g.done("street lantern", ir); q.done("lantern panes", s.pane((255, 236, 200), .25)); bulb(T(0, 0, .10), 90., 1.4); k.lamp("street light", "POINT", T(0, 0, .2), 40, (1, .74, .46), .06, tag="evening night")


# ---- the sea, and the cellar ----

def sea():
    with prop("cask on its side"): place("cask", T(0, -.30, .245) @ rot(-90, "X")); lathe("shive", [(0, 0), (.03, 0), (.028, .014), (0, .016)], s.pine(), T(0, 0, .482)); lathe("tap", [(0, 0), (.012, 0), (.012, .10), (0, .10)], s.brass(.1), T(0, -.295, .07) @ rot(90, "X"), .002); pipe("spout", [(0, -.37, .07), (0, -.385, .06), (0, -.385, .02)], .008, s.brass(.1)); box("tap handle", (.05, .010, .010), s.brass(.1), T(0, -.35, .095), .003); lathe("stem", [(0, .07), (.005, .07), (.005, .095), (0, .095)], s.brass(.1), T(0, -.35, 0), .001)
    with prop("half hull"):                                                  # half a ship on a board, as shipwrights made them before there were drawings
        box("board", (1.0, .022, .26), s.oak(), None, .006); wd, dk = s.wood((168, 112, 66), (110, 64, 36), .6, .3, "hull", 1.6), s.paint((132, 46, 26), .5, "hull paint", .2); n = 14 if k.LIGHT else 40; g = Bag(); lo = Bag()
        def hull(u, v): x = -.42 + .84 * u; w = .072 * (sin(pi * min(1, u * .93 + .05)) ** .55) * (1 - (1 - v) ** 2.4) ** .8; z = -.085 + v * .15 + .035 * (2 * u - 1) ** 2 * v; return (x + .05 * v * (u > .5) * (2 * u - 1), -.011 - w, z)
        for a, b, bag in ((0, .5, lo), (.5, 1, g)): P = np.array([[hull(u, v) for u in np.linspace(0, 1, n)] for v in np.linspace(a, b, n // 3)]); bag.grid(P, P[..., [0, 2]], .5)
        dq = [hull(u, 1) for u in np.linspace(0, 1, n)]; [g.quad([p, q, (q[0], -.011, q[2]), (p[0], -.011, p[2])], None, .6) for p, q in zip(dq, dq[1:])]; g.done("hull", wd); lo.done("hull below the water", dk)
        for x, h in ((-.20, .07), (.05, .085), (.26, .06)): pipe("mast", [(x, -.045, .07), (x, -.045, .07 + h)], .0035, s.oak(), curve=False)
    with prop("block and tackle"):
        for z in (0, -.55):
            for sg in (1, -1): lathe("cheek", [(0, 0), (.05, 0), (.062, .008), (.05, .016), (0, .016)], s.seat(), T(sg * .018 - .008, 0, z) @ rot(90, "Y"), .004, squash=1.); lathe("sheave", [(0, -.012), (.045, -.012), (.038, 0), (.045, .012), (0, .012)], s.brass(.1), T(0, 0, z) @ rot(90, "Y"), .002)
        for x in (-.008, .004): k.rope("rope", [(x, -.045, 0), (x, -.045, -.55)], .007, curve=False); k.rope("rope", [(x, .045, 0), (x, .045, -.55)], .007, curve=False, seed=2)
        pipe("hook", [(0, 0, -.61), (0, 0, -.68), (.03, 0, -.72), (0, 0, -.75), (-.03, 0, -.72)], .007, s.iron(.2)); pipe("eye", [(0, 0, .06), (0, 0, .16)], .006, s.iron(.2), curve=False)
    with prop("rope coil"):
        P = []; r = random.Random(4)
        for i in range(8 * (10 if k.LIGHT else 28)): t = i / (10 if k.LIGHT else 28); a = 2 * pi * t; q = .17 + .02 * sin(t * 2.1) + r.uniform(-.002, .002); P.append((cos(a) * q, sin(a) * q, .016 + .024 * (t % 4) + .001 * sin(9 * a)))
        k.rope("rope coil", P, .013, curve=False, frayed=.05)
    with prop("ship bell"):
        br = s.brass(.3, .7, .3); lathe("bell", [(.115, 0), (.118, .006), (.100, .03), (.076, .08), (.068, .13), (.055, .155), (.02, .165), (0, .166), (0, .158), (.05, .148), (.062, .128), (.070, .08), (.094, .03), (.110, 0)], br, None, .003); lathe("clapper", [(0, -.02), (.014, -.015), (.012, .0), (.004, .01), (.003, .15), (0, .15)], s.iron(.1), None, .002); k.rope("pull", [(0, 0, -.02), (.004, 0, -.12), (0, 0, -.24)], .0065); ball("knot", .014, s.cloth((150, 118, 76), 300, .2, "rope"), T(0, 0, -.25)); pipe("bracket", [(0, 0, .166), (0, 0, .20), (0, .10, .215), (0, .20, .20)], .010, br); lathe("rose", [(0, 0), (.045, 0), (.04, .012), (0, .012)], br, T(0, .20, .20) @ rot(90, "X"), .003)
    with prop("clock"):                                                      # an Act of Parliament clock: big face, short trunk
        g = Bag(); lathe("", [(0, 0), (.30, 0), (.305, .02), (.28, .045), (.262, .045), (.262, .025), (0, .025)], None, rot(90, "X"), .006, bag=g); g.box((.20, .040, .38), T(0, -.020, -.455), .008, 2, long=2); g.box((.25, .055, .035), T(0, -.028, -.655), .010, 2); g.done("clock case", s.paint((16, 18, 18), .8, "japanned", .3)); k.round_picture("clock face", .264, s.shown("clock.png", rough=.4), T(0, -.0265, 0), .26); pipe("hour hand", [(0, -.034, 0), (.055, -.034, .115)], .006, s.gilt(), curve=False, flat=.3, taper=.4); pipe("minute hand", [(0, -.038, 0), (-.20, -.038, .045)], .005, s.gilt(), curve=False, flat=.3, taper=.3); lathe("boss", [(0, 0), (.012, 0), (.01, .008), (0, .01)], s.gilt(), T(0, -.036, 0) @ rot(90, "X"), .001); k.letters("clock maker", "Reliaburger", .05, s.gilt(), T(0, -.0415, -.44), "IMFeENit28P", .002, .0005)


def plants():
    with prop("hanging basket"):
        r = random.Random(11); lathe("basket", [(0, -.16), (.08, -.15), (.15, -.08), (.18, 0), (.17, 0), (.14, -.07), (0, -.14)], s.plain((78, 60, 36), .95, "moss"), None, .01); g, f1, f2 = Bag(), Bag(), Bag(); n = 90 if k.LIGHT else 420
        for i in range(n):
            a, t = r.uniform(0, 2 * pi), r.random() ** .5; dr = r.uniform(0, .34) if t > .7 and r.random() < .6 else 0; p = (cos(a) * (.23 * t + dr * .12), sin(a) * (.23 * t + dr * .12), .10 * (1 - t * t) + r.uniform(-.02, .05) - dr); M = T(*p) @ rot(math.degrees(a)) @ rot(r.uniform(10, 95), "Y") @ rot(r.uniform(-40, 40), "X"); L = r.uniform(.03, .05); (g if i % 5 else (f1 if r.random() < .6 else f2)).quad([M @ Vector(q) for q in ((-L * .1, -L * .32, 0), (L * .55, -L * .42, .004), (L, 0, 0), (L * .35, L * .42, .004))])
        g.done("leaves", s.leaf()); f1.done("flowers", s.plain((206, 84, 40), .6, "petals")); f2.done("flowers", s.plain((238, 222, 200), .6, "petals"))
        for i in range(3): a = i * 2 * pi / 3; pipe("chain", [(cos(a) * .175, sin(a) * .175, 0), (0, 0, .42)], .003, s.black(), curve=False, sides=6)
    with prop("pot plant"):
        lathe("pot", [(0, 0), (.075, 0), (.10, .15), (.112, .155), (.112, .18), (.098, .18), (.092, .15), (0, .15)], s.plain((172, 92, 56), .85, "terracotta"), None, .004); g = Bag(); r = random.Random(2)
        for i in range(24): a = r.uniform(0, 2 * pi); h = r.uniform(.25, .55); o = r.uniform(.08, .26); st = [Vector((cos(a) * o * t ** 1.6, sin(a) * o * t ** 1.6, .15 + h * (t - .35 * t ** 3))) for t in np.linspace(0, 1, 8)]; [g.quad([p + Vector((-sin(a), cos(a), 0)) * w0, p - Vector((-sin(a), cos(a), 0)) * w0, q - Vector((-sin(a), cos(a), 0)) * w1, q + Vector((-sin(a), cos(a), 0)) * w1]) for p, q, w0, w1 in zip(st, st[1:], [.03 * sin(pi * (j + .3) / 7.6) for j in range(7)], [.03 * sin(pi * (j + 1.3) / 7.6) for j in range(7)])]
        g.done("leaves", s.leaf((48, 92, 50)))


def books(n, M, seed=0, low=.17, high=.27, deep=.17):
    """A row of books along x."""
    r = random.Random(seed); x = 0; cols = [(92, 34, 26), (38, 56, 48), (40, 48, 74), (120, 86, 44), (64, 44, 34), (150, 132, 96), (28, 28, 30), (168, 59, 21)]; bags = {}
    pg = Bag()
    for i in range(n):
        w, h = r.uniform(.018, .045), r.uniform(low, high); c = r.choice(cols); L = M @ T(x + w / 2, 0, h / 2) @ rot(r.uniform(0, 5) if r.random() < .15 else 0, "Y"); bags.setdefault(c, Bag()).box((w, deep, h), L, .003, 1, long=2); pg.box((w * .8, deep * .96, h * 1.004), L @ T(0, .006, 0), .001, 1); x += w + .001
    for c, b in bags.items(): b.done("books", s.plain(c, .62, "bookcloth"))
    pg.done("pages", s.paper()); return x


def build():
    import canon; canon.build(); chairs(); tables(); tableware(); lights(); sea(); plants(); __import__("bench").build()
