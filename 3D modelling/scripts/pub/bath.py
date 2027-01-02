# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The one bathroom upstairs, and two households share it. A British one: a bath on claws under the window, two taps to every basin and never the right one, a cistern up by the ceiling, and a light on a string."""
import math, random
import numpy as np
from mathutils import Vector

import bar, bench, kit as k, stuff as s
import masonry
from kit import T, rot, Bag, room, prop, place, box, slab, lathe, pipe, ball, lamp, sheet
from plan import *

cos, sin, pi = math.cos, math.sin, math.pi; LEFT, RIGHT, BACK, FRONT_ = 90, -90, 0, 180
F, CE = Z["rooms"], CEIL["rooms"]; X1, Y0, Y1 = 3.3, HOUSE, WING
CREAM_, GREEN, RUST, TEAL = (228, 221, 202), (52, 92, 82), (176, 70, 34), (66, 112, 116)


def clad(z0, z1, off, mat, name, laid_=None, size=(.15, .075)):
    """A skin on all four walls, with the door and the window left out of it."""
    w0, w1, a, b = BATH; cut = lambda hs: [(p, q, max(F + z0, u), min(F + z1, v)) for p, q, u, v in hs if v > F + z0 and u < F + z1]
    for p, q, hs in (((off, Y0), (off, Y1), []), ((0, Y1 - off), (X1, Y1 - off), cut([(w0, w1, F + a, F + b)])), ((X1 - off, Y1), (X1 - off, Y0), []), ((X1, Y0 + off), (0, Y0 + off), cut([(X1 - 2.0, X1 - 1.2, F, F + 2.12)]))): (k.wall(name, p, q, F + z0, F + z1, off, hs, mat, mat) if laid_ is None else masonry.tiled(name, p, q, F + z0, F + z1, off, hs, mat, laid_, size))


def tub(M):
    """Cast iron, painted outside, white inside, and the rim rolled over by hand."""
    n = 28 if k.LIGHT else 200; out = [(.30, .12, .150), (.58, .21, .158), (.69, .275, .205), (.755, .325, .34), (.795, .355, .50), (.825, .380, .560)]; roll = [(.825, .380, .560), (.868, .420, .572), (.886, .436, .598), (.872, .424, .624), (.838, .392, .622), (.806, .362, .590), (.772, .334, .44), (.710, .290, .30), (.60, .215, .225), (.30, .10, .205)]
    def skin(name, line, mat):
        L = k.smooth(line, 8); a = np.linspace(0, 2 * pi, n + 1); e = 2 / 2.5; sg = lambda q: np.sign(q) * np.abs(q) ** e; high = .070 * np.clip((cos_(a)), 0, 1) ** 2                       # one end is higher: there one leans back
        P = np.array([np.stack([l[0] * sg(np.cos(a)), l[1] * sg(np.sin(a)), l[2] + high * np.clip((l[2] - .2) / .4, 0, 1)], -1) for l in L]); z = P[..., 2:]; w = 0 if k.LIGHT else .0075 * (np.sin(3 * a + 1.1 + 6 * z[..., 0]) + .8 * np.sin(7 * a - 9 * z[..., 0] + 2) + .6 * np.sin(13 * a + 21 * z[..., 0]) * np.sin(5 * a) + .35 * np.sin(29 * a - 34 * z[..., 0]))[..., None]; P = P * (np.array((1, 1, 0)) * (1 + w) + np.array((0, 0, 1))) + (0 if k.LIGHT else np.array((0, 0, 1)) * (.0036 * (np.sin(4 * a + .6) + .6 * np.sin(11 * a) + .35 * np.sin(23 * a + 1)) * np.clip((z[..., 0] - .40) / .15, 0, 1))[..., None]); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; g = Bag(); g.grid(P, np.stack(np.broadcast_arrays(a[None] * .55, u[:, None]), -1), .5, close=True); return g.done(name, mat, M)
    cos_ = np.cos; skin("bath", out, s.enamel(GREEN, .5, "bath paint", .6)); skin("bath, inside", roll, s.enamel((240, 235, 222), .9, "bath enamel", .12)); br = s.brass(.4)
    for x in (-.56, .56):
        for y in (-1, 1): pipe("claw foot", [(x, y * .20, .215), (x * 1.06, y * .30, .17), (x * 1.10, y * .325, .09), (x * 1.06, y * .30, .035)], .026, br, M, flat=1.5, taper=.7); ball("claw", .036, br, M @ T(x * 1.06, y * .30, .030), (1.1, 1.1, .82), seg=8 if k.LIGHT else 14)
    r = random.Random(4); g = Bag(); m = 16 if k.LIGHT else 60; P = np.array([[((u - .5) * 1.50, (v - .5) * .64, .535 + .012 * sin(9 * u + 4 * v) + .010 * sin(13 * v - 7 * u)) for u in np.linspace(0, 1, m)] for v in np.linspace(0, 1, m // 2)]); R2 = lambda x, y: (abs(x) / .79) ** 2.5 + (abs(y) / .345) ** 2.5
    for p in P.reshape(-1, 3): q = R2(p[0], p[1]); f = min(1, q ** (-1 / 2.5)) if q > 0 else 1; p[0] *= f; p[1] *= f
    foam = s.plain((244, 242, 234), .8, "foam"); g.grid(P, P[..., :2], .5)
    for _ in range(40 if k.SIMPLE else 190 if k.LIGHT else 620):                                   # the foam is little balls of white clay, pushed together
        a, q = r.uniform(0, 2 * pi), r.random() ** .5; x, y = .70 * q * cos(a), .285 * q * sin(a); k.ball("", (q_ := .011 + .046 * r.random() ** 3.2), None, T(x, y, .540 + r.uniform(0, .020) - q_ * .35), (1, 1, .86), bag=g, seg=4 if k.LIGHT else 11)
    was = set(k._here[0].objects); g.done("foam", foam, M); bench.kneaded(was, .045, .0045, 3); place("duck", M @ T(-.30, .02, .575) @ rot(-35))
    # the taps stand on the floor behind it, with a hand shower like an old telephone
    y = .50; br = s.tapbrass(.25); was = set(k._here[0].objects); [pipe("pipe", [(q, y, 0), (q, y, .74)], .013, br, M, curve=False) for q in (-.085, .085)]; [lathe("rose", [(0, 0), (.034, 0), (.032, .008), (.014, .014), (0, .014)], br, M @ T(q, y, 0), .002) for q in (-.085, .085)]; pipe("mixer", [(-.12, y, .74), (.12, y, .74)], .021, br, M, curve=False); [lathe("mixer cap", [(.0195, -.016), (.0250, -.014), (.0262, -.006), (.0250, .002), (.0215, .010), (.0120, .0165), (0, .0185)], br, M @ T(q * .12, y, .74) @ rot(q * 90, "Y"), .002) for q in (1, -1)]; [lathe("collar", [(.0125, 0), (.0190, .001), (.0200, .006), (.0190, .011), (.0125, .012)], br, M @ T(q, y, .708), .001) for q in (-.085, .085)]; pipe("spout", [(0, y, .74), (0, y - .09, .76), (0, y - .16, .75), (0, y - .175, .70)], .016, br, M)
    for q in (-.085, .085): cross(M @ T(q, y, .76), s.tapbrass(1.), q < 0)
    pipe("cradle", [(0, y, .74), (0, y, .86)], .010, br, M, curve=False); pipe("cradle", [(-.055, y, .895), (-.04, y, .865), (.04, y, .865), (.055, y, .895)], .008, br, M); pipe("hand shower", [(-.13, y - .01, .885), (-.05, y, .905), (.06, y, .905), (.13, y - .01, .885)], .014, s.china((236, 230, 214)), M); lathe("hand shower head", [(0, 0), (.038, 0), (.040, .008), (.016, .034), (0, .036)], br, M @ T(-.145, y - .012, .852), .003); pipe("hose", [(.13, y - .01, .88), (.20, y + .01, .74), (.19, y + .02, .52), (.08, y + .02, .47), (.02, y + .01, .60), (.01, y, .72)], .008, s.tapbrass(.45), M, steps=10) if k.LIGHT else ringed([(.13, y - .01, .88), (.20, y + .01, .74), (.19, y + .02, .52), (.08, y + .02, .47), (.02, y + .01, .60), (.01, y, .72)], .0078, s.tapbrass(.45), M); bench.kneaded(was, .040, .0016, 5)


def ringed(pts, r, mat, M):
    """A hose of metal: ring after ring, wound by hand, and none quite as far from the next."""
    L = k.smooth(pts, 24); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; s_ = np.arange(0, q[-1], .0009); L = np.stack([np.interp(s_, q, L[:, i]) for i in range(3)], 1); d = np.gradient(L, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); a = np.cross(d[0], (1., 0, 0)); A = [a / np.linalg.norm(a)]
    for i in range(1, len(L)): a = A[-1] - d[i] * np.dot(A[-1], d[i]); A.append(a / np.linalg.norm(a))
    A = np.array(A); B = np.cross(d, A); w = np.linspace(0, 2 * pi, 25); far = r * (.86 + .22 * np.abs(np.sin(pi * (s_ / .0078 + .22 * np.sin(s_ / .031) + .12 * np.sin(s_ / .013)))) ** .7); g = Bag(); g.grid(L[:, None] + far[:, None, None] * (A[:, None] * np.cos(w)[None, :, None] + B[:, None] * np.sin(w)[None, :, None]), np.stack(np.broadcast_arrays(s_[:, None], w[None] * r), -1), .5, close=True); g.done("hose", mat, M)
    for p, v in ((L[0], d[0]), (L[-1], d[-1])): import scrappy; lathe("hose end", [(0, -.012), (.0120, -.012), (.0130, -.008), (.0130, .008), (.0120, .012), (0, .012)], mat, M @ scrappy.frame(p, v, (1, 0, 0)), .001)


def cross(M, br, hot):
    """A cross-head tap with a button of china in the middle."""
    lathe("tap", [(0, 0), (.017, 0), (.018, .008), (.010, .022), (.010, .046), (0, .050)], br, M, .002); [pipe("cross", [(x, y, .050), (-x, -y, .050)], .0065, br, M, curve=False) for x, y in ((.036, 0), (0, .036))]; [ball("cross end", .009, br, M @ T(x, y, .050), seg=6) for x, y in ((.038, 0), (-.038, 0), (0, .038), (0, -.038))]; lathe("button", [(0, .050), (.011, .050), (.011, .058), (0, .060)], s.enamel((196, 52, 34) if hot else (48, 92, 150), .8, "tap button", 0.), M, .002)


def props():
    wh = s.china((238, 233, 220))
    with prop("duck"):
        y_ = s.plain((240, 186, 44), .55, "duck"); k.ball("duck", .046, y_, T(0, 0, .030), (1.25, .95, .78), seg=7 if k.LIGHT else 16); k.ball("duck head", .030, y_, T(.040, 0, .082), (1, .95, .95), seg=7 if k.LIGHT else 16); k.ball("beak", .012, s.plain((226, 98, 34), .5, "beak"), T(.070, 0, .078), (1.3, 1, .5), seg=6); pipe("duck tail", [(-.046, 0, .040), (-.066, 0, .060)], .014, y_, curve=False, taper=.4); [k.ball("eye", .0042, s.plain((22, 18, 16), .25, "eye"), T(.060, q * .016, .090), seg=5) for q in (1, -1)]
    with prop("toothbrush"): pipe("brush", [(0, 0, 0), (0, 0, .15)], .0045, s.plain((206, 84, 52), .4, "brush, red"), curve=False, flat=.7); box("bristles", (.008, .013, .026), s.plain((240, 238, 228), .9, "bristles"), T(0, .008, .140), .002)
    with prop("toothbrush, green"): pipe("brush", [(0, 0, 0), (0, 0, .15)], .0045, s.plain((62, 128, 104), .4, "brush, green"), curve=False, flat=.7); box("bristles", (.008, .013, .026), s.plain((240, 238, 228), .9, "bristles"), T(0, .008, .140), .002)
    with prop("toothbrush, blue"): pipe("brush", [(0, 0, 0), (0, 0, .15)], .0045, s.plain((58, 104, 158), .4, "brush, blue"), curve=False, flat=.7); box("bristles", (.008, .013, .026), s.plain((240, 238, 228), .9, "bristles"), T(0, .008, .140), .002)
    with prop("big basin"): lathe("basin", [(0, .004), (.10, .004), (.17, .05), (.205, .125), (.222, .135), (.218, .148), (.198, .146), (.182, .125), (.155, .060), (.09, .022), (0, .018)], wh, None, .006, squash=.84); lathe("plug", [(0, .018), (.020, .018), (.018, .024), (0, .025)], s.brass(.2), None, .002)


def towel(M, wide, front, back, mat, seed=0, rail=.011):
    """Hung over a rail, M in the middle of the rail, front to -y."""
    n = front + back + pi * rail
    def f(u, v):
        d = v * n; x = (u - .5) * wide * (1 - .03 * sin(pi * v)) + .004 * sin(9 * v + seed); w = .006 * sin(2 * pi * 2.5 * u + seed) + .004 * sin(2 * pi * 5 * u + 2 * seed)
        if d < back: return (x, rail + .003 + w * (1 - d / back), -(back - d))
        if d < back + pi * rail: a = (d - back) / rail; return (x, rail * cos(a) * 1.2, rail * sin(a) * 1.2)
        q = d - back - pi * rail; return (x, -rail - .003 + w * min(1, q / front), -q)
    sheet("towel", f, 30, 44, mat, M, (wide, n), .008)


def build():
    props(); room("bathroom"); wh, br, ok, wp = s.china((238, 233, 220)), s.brass(.4), s.oak(), s.paint((222, 216, 202), .5, "bedroom woodwork", .4); tl, tr = s.glazed(CREAM_, (.15, .075), "bathroom tile"), s.glazed(GREEN, (.15, .15), "border tile", 0.)
    clad(0, .12, .026 if k.SIMPLE else .016, tr, "tile foot", s.glaze(GREEN), (.15, .12)); clad(.12, 1.20, .020 if k.SIMPLE else .012, tl, "tiles", s.glaze(CREAM_)); clad(1.20, 1.29, .026 if k.SIMPLE else .018, tr, "tile border", s.glaze(GREEN), (.15, .09)); clad(1.29, CE - F, .020 if k.SIMPLE else .004, s.plaster((170, 188, 176), .3, "bathroom wall"), "painted wall")
    # the window, its sill, half a curtain, and the bath under it
    w0, w1, a, b = BATH; wm = (w0 + w1) / 2; ww = w1 - w0; g = Bag(); [g.box((.07, .03, b - a + .08), T(x, Y1 - .030, F + (a + b) / 2 + .03), .006, 2, long=2) for x in (w0 - .035, w1 + .035)]; g.box((ww + .20, .035, .09), T(wm, Y1 - .032, F + b + .045), .008, 2, long=0); g.box((ww + .24, .23, .035), T(wm, Y1 - .085, F + a - .012), .010, 3, long=0); g.done("window lining", wp)
    z = F + a + .66; pipe("curtain rod", [(w0 - .02, Y1 - .065, z), (w1 + .02, Y1 - .065, z)], .007, br, curve=False); [ball("rod end", .013, br, T(x, Y1 - .065, z), seg=7) for x in (w0 - .03, w1 + .03)]
    sheet("half curtain", lambda u, v: (wm + (u - .5) * (ww + .01), Y1 - .065 + .013 * sin(2 * pi * 11 * u) * (.5 + .6 * v), z + .012 - v * .60), 110, 10, s.cloth((232, 222, 196), 420, .5, "half curtain", RUST, .12), None, (ww * 1.5, .62)); place("pot plant", T(w0 + .12, Y1 - .152, F + a + .006), .42)
    tub(T(wm + .12, 10.76, F) @ rot(180)); lies = lambda u, v: (wm + .05 + (u - .5) * .78, 9.93 + (v - .5) * .46, F + .012 + .004 * sin(11 * u + 3) * sin(9 * v) + .003 * sin(31 * u) * sin(27 * v)); k.sheet("bath mat", lies, 60, 40, s.wool((196, 96, 58), "bath mat"), None, (.78, .46), .009)
    if not k.LIGHT: yarn = lambda *c: s.cloth(c, 300, .5, "thread"); __import__("bench").knitted("bath mat, knitted", lies, None, 30, 22, (yarn(196, 96, 58), yarn(188, 92, 54), yarn(226, 212, 184)), lambda i, j: 2 if j in (3, 18) else 0, 7)
    P = T(.42, 10.28, F); place("low stool", P @ rot(20)); q = P @ T(0, 0, .440); box("soap", (.075, .05, .026), s.plain((150, 178, 120), .5, "soap"), q @ T(.05, -.03, .014) @ rot(24), .010, 3); k.ball("sponge", .052, s.wool((222, 178, 92), "sponge"), q @ T(-.05, .03, .034), (1.15, .85, .68), seg=8)
    # left: one long stand, two basins, two mirrors: theirs and Miko's
    was = set(k._here[0].objects); y0, y1, d, H = 8.20, 9.72, .50, .82; slab("stand top", (0, y0, F + H - .04), (d, y1, F + H), s.stone((206, 198, 184), .6, "marble", 2.), .008, long=1); pn = s.paint(TEAL, .5, "washstand", 1.); g = Bag(); [g.box((.05, .05, H - .04), T(x, y, F + (H - .04) / 2), .006, 2, long=2) for x in (d - .045, .045) for y in (y0 + .045, (y0 + y1) / 2, y1 - .045)]; g.box((.03, y1 - y0 - .06, .15), T(d - .045, (y0 + y1) / 2, F + H - .115), .004, 2, long=1); [g.box((d - .08, .03, .15), T(d / 2, y, F + H - .115), .004, 2, long=0) for y in (y0 + .045, y1 - .045)]; g.box((d - .06, y1 - y0 - .05, .025), T(d / 2, (y0 + y1) / 2, F + .20), .004, 2, long=1); g.done("washstand", pn); bench.kneaded(was, .11, .0032, 31)
    for i, (y, brushes) in enumerate(((y0 + .40, ("toothbrush, blue",)), (y1 - .40, ("toothbrush", "toothbrush, green")))):
        place("big basin", T(.275, y, F + H - .012)); ball("knob", .014, br, T(d - .020, y, F + H - .115), seg=8)
        for q in (-.085, .085): P = T(.055, y + q, F + H); pipe("tap post", [(0, 0, 0), (0, 0, .125)], .011, br, P, curve=False); cross(P @ T(0, 0, .120), br, q < 0); pipe("spout", [(0, 0, .095), (.05, 0, .112), (.085, 0, .100), (.092, 0, .075)], .009, br, P)
        m = T(.022, y, F + 1.655) @ rot(LEFT); mw, mh = .44, .60; k.picture("mirror", mw, mh, s.mirror(.2), m); k.frame("mirror frame", mw, mh, s.walnut() if i else s.pine(), m, .045, .035); place("wall lantern", T(.004, y, F + 2.24) @ rot(LEFT), .8) if False else None
        x, yy = .10, y + (.245 if i == 0 else -.245); place("mug", T(x, yy, F + H) @ rot(40 * i)); [place(n, T(x + .006 * j, yy + .012 * (j * 2 - 1), F + H + .012) @ rot(50 + 90 * j) @ rot(9 * (1 if j else -1), "X")) for j, n in enumerate(brushes)]
    pipe("waste", [(.275, y0 + .40, F + H - .05), (.275, y0 + .40, F + .58), (.275, y1 - .40, F + .58), (.275, y1 - .40, F + H - .05)], .020, br, curve=False); pipe("waste", [(.275, (y0 + y1) / 2, F + .58), (.275, (y0 + y1) / 2, F + .48), (.02, (y0 + y1) / 2, F + .46)], .020, br); [box("folded towel", (.30, .34, .055), m_, T(.25, (y0 + y1) / 2 + .30, F + .24 + i * .058) @ rot(3 * i - 2), .022, 3) for i, m_ in enumerate((s.cloth((224, 214, 190), 500, .6, "towel"), s.cloth((188, 92, 54), 500, .6, "towel"), s.cloth((224, 214, 190), 500, .6, "towel")))]
    lamp("light over the basins", "AREA", T(.16, (y0 + y1) / 2, F + 2.30), 9, (1, .80, .60), 1.2, .08, tag="evening house")
    # right: the throne with its cistern, a radiator with the towels of both households over it
    place("wc", T(X1, 8.05, F) @ rot(RIGHT)); place("loo brush", T(X1 - .14, 8.44, F)); pipe("paper holder", [(X1 - .02, 7.56, F + .78), (X1 - .09, 7.56, F + .78), (X1 - .09, 7.44, F + .78)], .007, br); lathe("paper", [(.018, -.05), (.052, -.05), (.052, .05), (.018, .05), (.018, -.05)], s.paper((240, 236, 226)), T(X1 - .09, 7.50, F + .78) @ rot(90, "X"), .003)
    y = 9.35; place("radiator", T(X1 - .016, y, F) @ rot(RIGHT)); q = X1 - .135; pipe("towel rail", [(X1 - .01, y - .44, F + 1.06), (q, y - .44, F + 1.06), (q, y + .44, F + 1.06), (X1 - .01, y + .44, F + 1.06)], .011, br, curve=False); [towel(T(q, y + yy, F + 1.06) @ rot(RIGHT), .34, .355, .30, m_, i * 2.) for i, (yy, m_) in enumerate(((-.215, s.cloth(TEAL, 500, .6, "towel")), (.205, s.cloth((188, 92, 54), 500, .6, "towel"))))]
    bar.framed("deck-gravy-bath.png", .46, X1, 9.35, F + 1.80, RIGHT, 1.3, s.walnut(), .04, .5); place("laundry", T(.38, 7.62, F) @ rot(20), .92)
    # above: a globe of milk glass, and its string
    x, y = wm, 9.0; lathe("light rose", [(0, 0), (.06, 0), (.055, -.016), (.02, -.03), (0, -.03)][::-1], br, T(x, y, CE), .003); pipe("light rod", [(x, y, CE - .02), (x, y, CE - .30)], .008, br, curve=False); lathe("gallery", [(0, 0), (.05, 0), (.056, .02), (.03, .035), (0, .04)], br, T(x, y, CE - .335), .003); ball("milk glass globe", .125, s.glow((255, 226, 186), 1.5, "milk glass"), T(x, y, CE - .43), seg=10 if k.LIGHT else 24); q = lamp("bathroom globe", "POINT", T(x, y, CE - .60), 26, (1, .82, .62), .13, tag="evening house"); x, y = 2.20, 7.42; lathe("pull switch", [(0, 0), (.040, 0), (.038, -.022), (.012, -.032), (0, -.032)][::-1], wh, T(x, y, CE), .003); pipe("light cord", [(x, y, CE - .03), (x + .004, y, F + 1.34)], .0028, s.cloth((226, 220, 204), 300, .2, "cord"), curve=False); lathe("cord end", [(0, 0), (.010, .004), (.014, .022), (.006, .046), (0, .048)], s.pine(), T(x + .004, y, F + 1.295))
    q = lamp("sky at the window", "AREA", k.aim((wm, Y1 + .03, F + 1.55), (wm, 9.0, F + .55)), 74, (.86, .93, 1), ww, 1.2, tag="day"); q.visible_camera = q.visible_glossy = q.visible_transmission = False; q = lamp("bathroom light", "AREA", T(1.65, 9.3, CE - .05), 18, (1, .88, .74), 2.2, 2.6, tag="evening house day"); q.visible_camera = q.visible_glossy = q.visible_transmission = False
