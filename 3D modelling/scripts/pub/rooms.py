# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Upstairs, where the family lives: Miko's room, Mark and Aleksandra's room, and the corridor with the trapdoor. Daylight, linen, painted wood."""
import math, random
import numpy as np
from mathutils import Vector, Matrix

import kit as k, stuff as s, things, bar
from kit import T, rot, Bag, room, prop, place, box, slab, lathe, pipe, ball, lamp
from plan import *

LEFT, RIGHT, BACK, FRONT_ = 90, -90, 0, 180
F, CE = Z["rooms"], CEIL["rooms"]
RUST, GREEN = (168, 59, 21), (38, 62, 58)
cos, sin, pi = math.cos, math.sin, math.pi


def bed(M, w, l, wood, linen, cover, blanket, folded=.42, high=.46, rail=True, seed=0, slept=0.):
    """A made bed: head at y = 0, feet towards -y. The blanket hangs over the sides and is a little crooked."""
    ph = seed * 1.7; box("mattress", (w, l, .24), s.cloth((230, 226, 214), 500, .3, "ticking"), M @ T(0, -l / 2 - .06, high - .12), .06, 5); g = Bag()
    for y, h in ((-.03, 1.22), (-l - .09, .78)):
        [lathe("", [(0, 0), (.034, 0), (.036, .06), (.030, .10), (.034, h - .10), (.044, h - .06), (.028, h - .03), (.036, h), (.020, h + .04), (0, h + .045)], None, T(q * (w / 2 + .03), y, 0), .005, None, g) for q in (1, -1)]; g.box((w, .030, .09), T(0, y, h - .06), .012, 3, long=0); g.box((w, .030, .14), T(0, y, .32), .010, 2, long=0); n = max(5, int(w / .15)); [g.box((.055, .016, h - .42), T(-w / 2 + (i + .5) * w / n, y, .36 + (h - .42) / 2), .006, 2, long=2) for i in range(n)]
    [g.box((.032, l, .15), T(q * (w / 2 + .03), -l / 2 - .06, .30), .008, 2, long=1) for q in (1, -1)]; g.done("bedstead", wood, M); hw, top = w / 2 + .012, high + .012
    def drape(side, y0, y1, puff, amp, lift, back=0.):
        W2 = hw + side
        def f(u, v):
            x = (2 * u - 1) * W2; y = -(y0 + (y1 - y0) * v); e = min(1, max(0, (x / hw + .55) / 1.3)); y -= slept * back * e * e * (3 - 2 * e) * (1 - v if back == 1 else 1); wr = (1 + 2.2 * slept) * amp * (sin(5 * x + 3.1 * y + ph) + .7 * sin(9.3 * x - 6 * y + 1 + ph) + .5 * sin(17 * y + 4 * x + 2 * ph) + .35 * sin(27 * x + 13 * y)); q = abs(x) - hw - .018; z = top + lift + puff * max(0, 1 - (x / hw) ** 4) ** .5 + wr
            if q > -.05: t = min(1, (q + .05) / .10); z = z * (1 - t * t) + (top + lift - max(0, q)) * t * t
            if q > 0: x = math.copysign(hw + .022 + (.040 + .55 * lift) * min(1, q * 16) + .012 * sin(11 * y + ph) * min(1, q * 6), x); z = top + lift - q * .98
            if v > .97 and y1 > l: z -= (v - .97) * 2.4
            return (x + .010 * sin(3 * y + ph), y - .02 * sin(2.4 * x + ph) * (v > .02), z)
        at = np.r_[np.linspace(-hw + .06, hw - .06, 19), [q * (hw + .018 + e) for q in (1, -1) for e in (-.05, -.028, -.006, .012, .030, .055)], W2, -W2, W2 - .10, .10 - W2]; return f, 2 * W2, y1 - y0, (np.unique(np.clip(at / W2, -1, 1)) + 1) / 2 if k.LIGHT else None
    n = 26 if k.LIGHT else 130
    for name, mat, many, thick, how in (("sheet", linen, n, 0, (.10, .05, l + .02, .0, .002, 0.)), ("quilt", cover, n, .012, (.30, folded + .10, l + .07, .055, .008, .025, 1)), ("turned down", linen, n // 2, .008, (.285, folded, folded + .34, .070, .008, .048, .9)), ("blanket", blanket, n // 2, .012, (.33, l - .72, l - .10, .062, .008, .050))): f, a, b, at = drape(*how); k.sheet(name, f, n, many, mat, M, (a, b), thick, at)


def pillow(M, w=.68, d=.44, mat=None): bar.cushion("pillow", w, d, .15, mat or s.cloth((236, 232, 222), 500, .3, "linen"), M, .5)


def curtains(M, w, h, mat, open_=.62, seed=0):
    """Two curtains on a brass rail, M in the middle of the window at the floor, front to -y."""
    br = s.brass(.3); pipe("curtain rail", [(-w / 2 - .26, -.155, h), (w / 2 + .26, -.155, h)], .013, br, M, curve=False); [ball("rail end", .026, br, M @ T(q * (w / 2 + .28), -.155, h), seg=10) for q in (1, -1)]; [pipe("rail bracket", [(q * (w / 2 + .18), .024, h), (q * (w / 2 + .18), -.155, h)], .008, br, M, curve=False) for q in (1, -1)]
    for q in (1, -1):
        cw = (w / 2 + .20) * (1 - open_) + .10; n = 9; ph = seed + q
        def f(u, v): t = v; tie = 1 - .30 * math.exp(-((t - .60) / .16) ** 2); x = q * (w / 2 + .22 - u * cw * tie); fold = .032 * (sin(2 * pi * n * u + ph) + .35 * sin(4 * pi * n * u + 2 * ph)) * (.65 + .5 * t) ; return (x + .010 * sin(7 * t + ph), -.155 + fold, h - .015 - t * (h - .035))
        k.sheet("curtain", f, 150, 34, mat, M, (cw * 2.2, h), .003); [lathe("curtain ring", [(.017, -.002), (.021, -.002), (.021, .002), (.017, .002), (.017, -.002)], br, M @ T(q * (w / 2 + .22 - (i + .5) / n * cw), -.155, h) @ rot(90, "Y"), 0) for i in range(n)]
        pipe("tie back", [(q * (w / 2 + .23), -.02, h * .42), (q * (w / 2 + .10), -.21, h * .40), (q * (w / 2 - .02 - cw * .45), -.195, h * .405)], .012, s.cloth((214, 190, 130), 300, .3, "tie"), M)


def net(M, w, h): k.sheet("net curtain", lambda u, v: ((u - .5) * w, -.03 + .008 * sin(60 * u), h * (1 - v)), 60, 4, s.pane((240, 240, 236), .35, "net"), M)


def skirting(x0, y0, x1, y1, holes=(), high=.17, rail=None):
    """Round a room: a skirting board, and a picture rail."""
    w = s.paint((222, 216, 202), .5, "bedroom woodwork", .4); g = Bag()
    for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        L = math.hypot(bx - ax, by - ay); d = ((bx - ax) / L, (by - ay) / L); n = (-d[1], d[0]); cut = sorted((h[0], h[1]) for h in holes if h[2] == (0 if ay == by == y0 else 1 if ax == bx == x1 else 2 if ay == by == y1 else 3)); s0 = 0; runs = []
        for a, b in cut: runs.append((s0, a)); s0 = b
        runs.append((s0, L)); ang = math.degrees(math.atan2(d[1], d[0]))
        for a, b in runs:
            m = (a + b) / 2; P = T(ax + d[0] * m + n[0] * .011, ay + d[1] * m + n[1] * .011, F) @ rot(ang); g.box((b - a, .022, high), P @ T(0, 0, high / 2), .004, 2, long=0); g.box((b - a, .030, .022), P @ T(0, .002, high - .02), .008, 2, long=0)
        if rail: P = T(ax + d[0] * L / 2 + n[0] * .012, ay + d[1] * L / 2 + n[1] * .012, F + rail) @ rot(ang); g.box((L, .024, .045), P, .010, 3, long=0)
    g.done("woodwork", w)


def night_table(M, wood):
    box("table", (.44, .38, .035), wood, M @ T(0, -.20, .56), .008, 2, long=0); box("box", (.40, .34, .14), wood, M @ T(0, -.20, .47), .004); box("drawer", (.35, .02, .105), wood, M @ T(0, -.375, .47), .008, 2); ball("knob", .012, s.brass(.2), M @ T(0, -.395, .47), seg=8); [pipe("leg", [(a * .17, -.20 + b * .14, .42), (a * .19, -.20 + b * .16, 0)], .017, wood, M, curve=False, taper=.6) for a in (1, -1) for b in (1, -1)]


def table_lamp(M, foot, shade=(236, 220, 186), power=9):
    lathe("lamp foot", [(0, 0), (.065, 0), (.07, .012), (.03, .03), (.055, .09), (.062, .14), (.035, .20), (.012, .23), (.010, .30), (0, .30)], foot, M, .008); k.lathe("shade", [(.135, .27), (.078, .46), (.076, .46), (.133, .27)], s.pane(shade, .75, "lamp shade"), M, 0); ball("bulb", .028, s.glow((255, 200, 130), 10., "bedroom bulb"), M @ T(0, 0, .345), seg=8); lamp("bedside light", "POINT", M @ T(0, 0, .36), power, (1, .74, .46), .04, tag="evening night house"); lathe("smart ring", [(.0125, .245), (.014, .245), (.014, .25), (.0125, .25)], s.glow((120, 220, 255), 5., "smart ring"), M, 0)


def wardrobe(M, w, h, mat, d=.60):
    g = Bag(); g.box((w, d, h - .20), M @ T(0, -d / 2, (h - .20) / 2 + .10), .006, 2, long=2); g.box((w + .08, d + .05, .07), M @ T(0, -d / 2 - .012, h - .06), .018, 3, long=0); g.box((w + .04, d + .03, .11), M @ T(0, -d / 2 - .008, .055), .010, 2, long=0); g.done("wardrobe", mat); p, q = M @ Vector((w / 2 - .03, -d - .002, 0)), M @ Vector((-w / 2 + .03, -d - .002, 0)); base = (M.translation.z); 
    for a, b in ((-w / 2 + .03, -.004), (.004, w / 2 - .03)):
        P = M @ T((a + b) / 2, -d - .012, h / 2 + .02); box("door", (b - a, .024, h - .30), mat, P, .005, 2, long=2)
        for z, hh in ((.24, (h - .30) * .42), (-.52, (h - .30) * .26)): zz = z * (h - .30) / 1.7; k.frame("door panel", b - a - .20, hh, mat, P @ T(0, -.014, zz), .018, .016)
    [lathe("knob", [(0, 0), (.010, 0), (.012, .012), (.018, .022), (.012, .032), (0, .034)], s.brass(.2), M @ T(q, -d - .024, h * .52) @ rot(90, "X"), .002) for q in (.045, -.045)]


def shirt(M, mat, seed=0, sleeves=1., long=.74):
    """A shirt on a hanger, front to -y; M is the hook of the hanger."""
    r = random.Random(seed); ph = r.uniform(0, 6); wd = s.pine(); pipe("hanger", [(-.21, 0, -.105), (0, 0, -.045), (.21, 0, -.105)], .009, wd, M); pipe("hook", [(0, 0, -.045), (0, 0, 0), (.018, 0, .022), (0, 0, .040), (-.018, 0, .025)], .0028, s.steel(.1), M)
    n = 40
    for sg in (1, -1):
        def body(u, v): hw = .075 + .155 * min(1, v / .07) ** .7 if v < .07 else .23 + .045 * min(1, (v - .07) * 1.4); x = (2 * u - 1) * hw; z = -.050 - .060 * (abs(x) / .23) ** 1.3 * (v < .5) * (1 - v * 2) - v * long * 1.0; return (x, -sg * (.016 + .050 * (1 - (2 * u - 1) ** 2) ** .5 * (.6 + .5 * v)) + .008 * sin(13 * x + ph + 5 * v) * v, z)
        k.sheet("shirt", body, n, n, mat, M, (1, 1)); 
        for q in (1, -1):
            def sleeve(u, v): c0, c1 = np.array((q * .215, 0, -.125)), np.array((q * (.31 if sleeves == 1 else .285), 0, -.33 if sleeves == 1 else -.70)); c = c0 + (c1 - c0) * v; a = (u - .5) * pi; wid = .085 + .012 * v; d = np.array((cos(.45) * q, 0, sin(.45))) if False else np.array((q * .90, 0, .43)); p = c + d * wid * sin(a); return (p[0], -sg * .035 * cos(a) + .004 * sin(20 * v + ph), p[2])
            k.sheet("sleeve", sleeve, 14, 14, mat, M, (.4, .4))
    if sleeves == 1: [k.sheet("collar", lambda u, v: (q * (.012 + .075 * u), -.030 - .030 * (1 - u) - .006 * v, -.045 + .012 * u - .055 * v * (1 - .3 * u)), 8, 5, mat, M, (.2, .2), .002) for q in (1, -1)]; [ball("button", .006, s.china(), M @ T(0, -.068 - .012 * i, -.20 - i * .095), (1, .5, 1), seg=6) for i in range(5)] if False else None


# ---- the rooms ----

def windows():
    """What every bedroom window has: a sill inside, a lining, and curtains."""
    wh = s.paint((222, 216, 202), .5, "bedroom woodwork", .4)
    for i, (a, b) in enumerate(FRONT["sash"]):
        mine = i < 2; room("Miko's room" if mine else "Mark and Aleksandra's room"); g = Bag(); m = (a + b) / 2; g.box((b - a + .24, .15, .035), T(m, .045, F + .27), .010, 3, long=0); [g.box((.08, .03, 2.14), T(x, .010, F + 1.35), .006, 2, long=2) for x in (a - .04, b + .04)]; g.box((b - a + .20, .035, .10), T(m, .012, F + 2.43), .010, 2, long=0); g.done("window lining", wh); curtains(T(m, .02, F) @ rot(180), b - a, 2.56, s.cloth((74, 92, 106), 420, 0., "Miko's curtains") if mine else s.cloth((206, 122, 74), 420, 0., "their curtains"), .66, i)
    room("Mark and Aleksandra's room"); (a, b), = SIDE["sash"]; m = (a + b) / 2; g = Bag(); g.box((.15, b - a + .24, .035), T(W - .045, m, F + .27), .010, 3, long=1); [g.box((.03, .08, 2.14), T(W - .010, y, F + 1.35), .006, 2, long=2) for y in (a - .04, b + .04)]; g.box((.035, b - a + .20, .10), T(W - .012, m, F + 2.43), .010, 2, long=1); g.done("window lining", wh); curtains(T(W - .02, m, F) @ rot(RIGHT), b - a, 2.56, s.cloth((206, 122, 74), 420, 0., "their curtains"), .66, 7)


def miko():
    """Tidy, except the desk. The bed is longer than beds are."""
    room("Miko's room"); ok, wp, br, st = s.wood((168, 124, 80), (108, 72, 42), .3, .5, "ash"), s.paint((92, 106, 112), .5, "Miko's paint", .5), s.brass(.3), s.steel(.4); r = random.Random(9); skirting(0, 0, 5.4, 5.6, [(.6, 1.45, 2)], rail=2.18)
    B = T(5.36, 2.55, F) @ rot(RIGHT); bed(B, 1.50, 2.25, ok, s.cloth((232, 230, 222), 500, .3, "linen"), s.cloth((104, 122, 134), 420, .5, "Miko's quilt"), s.cloth((64, 78, 88), 300, .8, "Miko's blanket", (196, 176, 136), .34), .46, seed=1, slept=.62); [pillow(B @ T(q * .36, -.27, .55) @ rot(4 * q) @ rot(12, "X")) for q in (1, -1)]; night_table(T(5.36, 3.75, F) @ rot(RIGHT), ok); place("lighthouse", T(5.18, 3.80, F + .578) @ rot(-90)); things.books(3, T(5.04, 3.60, F + .578) @ rot(90), 5, .16, .2, .13); place("mug", T(5.05, 3.88, F + .578) @ rot(70)); bar.rug = None
    from cellar import rug
    rug("rug-grey.png", 3.15, 2.75, 2.5, 1.65, F, 90); room("Miko's room")
    # the chimney, and a small iron fireplace in it
    y0, y1 = 3.15, 4.85; mk = s.plaster((158, 168, 170), .2, "Miko's wall"); k.wall("chimney breast", (.42, y1), (.42, y0), F, CE, .42, [], mk, mk) if False else slab("chimney breast", (0, y0, F), (.42, y1, CE), mk, .004); m = (y0 + y1) / 2; ir = s.iron(.3, .3, .3); wh = s.paint((222, 216, 202), .5, "bedroom woodwork", .4); P = T(.42, m, F) @ rot(LEFT); box("fire surround", (.96, .05, .98), ir, P @ T(0, -.02, .49), .010); g = Bag(); [g.box((.13, .11, 1.06), P @ T(q * .54, -.05, .53), .010, 3, long=2) for q in (1, -1)]; g.box((1.34, .20, .05), P @ T(0, -.095, 1.10), .012, 3, long=0); g.box((1.20, .12, .11), P @ T(0, -.055, 1.02), .010, 2, long=0); g.done("mantelpiece", wh); box("fire hole", (.46, .02, .50), s.plain((14, 12, 11), .95, "soot"), P @ T(0, -.040, .36), .10, 6); [pipe("bar", [(-.20, -.08, z), (0, -.13, z), (.20, -.08, z)], .009, ir, P) for z in (.20, .26, .32)]; slab("bedroom hearth", (.42, m - .62, F), (.86, m + .62, F + .025), s.stone((96, 88, 78), .2, "hearth", 1.), .006); lathe("pine cones", [(0, .16), (.12, .17), (.14, .24), (0, .32)], s.wood((92, 62, 40), (44, 28, 18), 0., .2, "cones", 6.), P @ T(0, -.06, 0), .02)
    place("half hull", P @ T(0, .0, 1.66), 1.0); place("candle", P @ T(.44, -.10, 1.125)); place("ship lantern", P @ T(-.42, -.10, 1.125)); things.books(5, P @ T(.02, -.10, 1.125), 15, .15, .20, .13)
    # the desk by the window
    D = T(1.55, .175, F) @ rot(180); box("desk", (1.75, .72, .035), ok, D @ T(0, -.36, .755), .008, 2, long=0); box("desk frame", (1.63, .60, .11), wp, D @ T(0, -.36, .68), .005); [lathe("desk leg", [(0, 0), (.018, 0), (.030, .30), (.034, .62), (0, .62)], wp, D @ T(a * .78, -.36 + b * .27, 0), .003) for a in (1, -1) for b in (1, -1)]; [(box("desk drawer", (.46, .02, .085), wp, D @ T(q * .52, -.665, .68), .006, 2), ball("knob", .012, br, D @ T(q * .52, -.685, .68), seg=8)) for q in (-1, 0, 1)]; H = .773
    place("laptop", D @ T(-.02, -.14, H) @ rot(5)); box("notebook", (.42, .28, .016), s.leather((52, 40, 34)), D @ T(.44, -.46, H + .008) @ rot(-6), .004); [k.picture("page", .20, .265, s.shown("blueprint.png") if q > 0 else s.paper((238, 230, 208)), D @ T(.44 + q * .101, -.46 - q * .01, H + .0175) @ rot(-6) @ rot(-90, "X")) for q in (1, -1)]; pipe("pencil", [(.60, -.58, H + .022), (.72, -.50, H + .022)], .004, s.plain((224, 160, 50), .5, "pencil"), D, curve=False, sides=6); L = D @ T(-.68, -.18, H)
    lathe("lamp foot", [(0, 0), (.08, 0), (.08, .018), (.02, .03), (0, .03)], s.enamel(RUST), L, .005); pipe("lamp arm", [(0, 0, .02), (-.05, -.05, .32), (.20, -.12, .52)], .008, br, L, curve=False); lathe("lamp shade", [(.02, .10), (.035, .09), (.075, 0), (.072, 0), (.030, .085), (.015, .092)], s.enamel(RUST), L @ T(.24, -.13, .43) @ rot(-20, "Y"), .003); lamp("desk lamp", "SPOT", L @ T(.245, -.13, .45), 12, (1, .74, .46), .03, spot=110, soft=.7, tag="evening night house"); ball("bulb", .02, s.glow((255, 200, 130), 10., "bedroom bulb"), L @ T(.245, -.13, .47), seg=8)
    [box("little computer", (.09, .06, .028), s.plastic((226, 218, 196) if i % 2 else (40, 42, 46)), D @ T(-.40 + i * .02, -.14, H + .015 + i * .031) @ rot(i * 5), .004) for i in range(3)]; [box("led", (.004, .003, .004), s.glow((90, 255, 150), 6., "led"), D @ T(-.38 + i * .02, -.1715, H + .015 + i * .031) @ rot(i * 5), 0) for i in range(3)]; place("mug", D @ T(.74, -.26, H) @ rot(20)); place("burger plate", D @ T(-.40, -.52, H), .85); things.books(5, D @ T(.36, -.14, H), 27, .17, .25, .16); lathe("pencil pot", [(0, 0), (.035, 0), (.038, .09), (.034, .09), (.032, .006), (0, .006)], s.pewter(), D @ T(-.20, -.18, H), .002); [pipe("pencil", [(-.20, -.18, H + .01), (-.20 + .03 * cos(a), -.18 + .03 * sin(a), H + .17)], .0035, s.plain(c, .5, "pencil"), D, curve=False, sides=6) for a, c in ((0, (224, 160, 50)), (2, RUST), (4, (52, 92, 84)))]; place("windsor with arms", T(1.45, 1.39, F) @ rot(188))
    # a telescope at the other window; he says it is for the stars
    place("telescope", T(4.15, .86, F) @ rot(0 if k.LIGHT else -56), 1.)
    wardrobe(T(1.0, 5.58, F), 1.15, 2.05, wp) if False else wardrobe(T(2.95, 5.58, F), 1.20, 2.05, wp); [place(n, T(x, 5.28, F + 2.05) @ rot(a)) for n, x, a in (("shut crate", 2.72, 4), ("rope coil", 3.24, 0))]
    # books, floor to picture rail, on both sides of the chimney
    for y0_, y1_ in ((4.90, 5.55), (2.35, 3.10)):
        g = Bag(); [g.box((.27, .022, 2.0), T(.135, y, F + 1.0), .004, 1, long=2) for y in (y0_, y1_)]; zs = [.10, .46, .82, 1.16, 1.50, 1.80, 1.99]; [g.box((.27, y1_ - y0_, .022), T(.135, (y0_ + y1_) / 2, F + z), .004, 1, long=1) for z in zs]; g.done("bookcase", wp)
        for i, z in enumerate(zs[:-1]):
            if (i, y0_) in ((3, 2.35),): place("firkin", T(.14, 2.72, F + z + .011), .55); place("pot plant", T(.15, 2.95, F + z + .011), .42); continue
            things.books(int((y1_ - y0_) / .036) - r.randrange(4), T(.12, y0_ + .03, F + z + .011) @ rot(90), i * 7 + int(y0_ * 10), .17, min(.29, zs[i + 1] - z - .04), .18)
    P_ = 1200 / 1700; w, bk = ok, s.paint((22, 20, 19), .7, "black frame", .3); bar.framed("conf42.png", .62, 5.4, 1.10, F + 1.55, RIGHT, P_, bk, .03, .4); bar.framed("chart.png", .60, 5.4, 4.85, F + 1.60, RIGHT, 2000 / 1400, w, .035, -.5); bar.framed("wanted.png", .48, 2.86, 0, F + 1.62, FRONT_, P_, bk, .025, .8); bar.framed("blueprint.png", .62, 5.4, 2.55, F + 1.72, RIGHT, 1.42, w, .035, .3)
    [pipe("coat hook", [(4.96 + i * .12, 5.595, F + 1.70), (4.96 + i * .12, 5.52, F + 1.69), (4.96 + i * .12, 5.50, F + 1.74)], .007, br) for i in range(3)]; shirt(T(4.98, 5.47, F + 1.70) @ rot(4), s.cloth((64, 78, 88), 300, .8, "jumper"), 3, 0., .70); [box("boot", (.11, .31, .10), s.leather((52, 40, 34)), T(5.16 + q * .13, 5.32, F + .05) @ rot(q * 5), .04, 4) for q in (0, 1)] if False else None
    lamp("ceiling light", "POINT", T(2.7, 2.8, F + 2.25), 42, (1, .78, .54), .12, tag="evening house"); shade(T(2.7, 2.8, CE), (214, 220, 220))


def shade(M, c):
    """A paper globe under the ceiling."""
    pipe("flex", [(0, 0, 0), (0, 0, -.30)], .004, s.cloth((120, 40, 24), 600, .2, "flex"), M, curve=False, sides=8); g = Bag(); n = 14; R_ = .23; line = [(R_ * sin(pi * (i / (n * 4))), -.53 - R_ * .92 * cos(pi * (i / (n * 4)))) for i in range(3, n * 4 - 2)]; lathe("paper globe", [(q + .004 * (i % 4 == 0), z) for i, (q, z) in enumerate(line)], s.pane(c, .85, "paper globe"), M, 0); ball("bulb", .035, s.glow((255, 206, 144), 7., "bedroom bulb"), M @ T(0, 0, -.52), seg=8)


def theirs():
    """Warm, a little full, and there is always one more plant."""
    room("Mark and Aleksandra's room"); X0 = 5.55; wd, wp, br = s.walnut(), s.paint((214, 206, 188), .5, "cream paint", .5), s.brass(.35); r = random.Random(19); skirting(X0, 0, W, 5.6, [(W - 7.05 - 0, W - 6.2, 2)], rail=2.18)
    B = T(8.95, 5.56, F); bed(B, 1.86, 2.20, wd, s.cloth((238, 234, 224), 500, .3, "linen"), s.cloth((226, 206, 170), 420, .5, "their quilt"), s.cloth((176, 74, 40), 300, .8, "their blanket", (62, 92, 84), .30), .48, seed=2, slept=.10); [pillow(B @ T(q * .46, -.28, .56) @ rot(5 * q) @ rot(14, "X")) for q in (1, -1)]; bar.cushion("small cushion", .42, .42, .13, s.cloth((62, 92, 84), 400, .6, "velvet, green"), B @ T(.10, -.50, .66) @ rot(14) @ rot(52, "X"), .5); bar.cushion("small cushion", .38, .38, .12, s.cloth((206, 122, 74), 400, .6, "velvet, rust"), B @ T(-.32, -.48, .64) @ rot(-16) @ rot(50, "X"), .5)
    for q in (1, -1): night_table(B @ T(q * 1.26, 0, 0), wd); table_lamp(B @ T(q * 1.26 + .06 * q, -.18, .578), s.china((62, 92, 84)) if q > 0 else s.china((206, 122, 74)))
    things.books(3, B @ T(-1.26 - .12 + .16, -.30, .578), 41, .15, .2, .13); place("mug", B @ T(1.14, -.29, .578) @ rot(200)); bar.framed("voyage.png", .66, 8.45, 5.6, F + 1.75, BACK, 1200 / 1700, wd, .035, .5); bar.framed("portrait-gravy.png", .50, 9.0, 5.6, F + 1.78, BACK, 1000 / 1360, s.gilt(), .045, -.5); bar.framed("sreday.png", .60, 9.52, 5.6, F + 1.74, BACK, 1200 / 1700, wd, .035, .7)
    from cellar import rug
    rug("rug-red.png", 8.85, 2.55, 3.1, 2.0, F, -2); room("Mark and Aleksandra's room")
    # the rail: one grey cardigan, and what he wears when nobody stops him
    y0, y1, z = .75, 2.75, 1.78; [pipe("rail post", [(X0 + .32, y, .03), (X0 + .32, y, z)], .016, br, T(0, 0, F), curve=False) for y in (y0, y1)]; pipe("rail", [(X0 + .32, y0 - .04, z), (X0 + .32, y1 + .04, z)], .014, br, T(0, 0, F), curve=False); [pipe("rail foot", [(X0 + .06, y, .03), (X0 + .58, y, .03)], .016, br, T(0, 0, F), curve=False) for y in (y0, y1)]; slab("rail shelf", (X0 + .06, y0, F + .16), (X0 + .58, y1, F + .185), wd, .005, long=1); hw = [s.shown("hawaii.png", rough=.9)]
    cols = [s.cloth((206, 122, 74), 420, .4, "shirt"), s.cloth((62, 122, 124), 420, .4, "shirt"), s.cloth((222, 176, 80), 420, .4, "shirt"), s.cloth((230, 224, 210), 420, .4, "shirt")]
    for i in range(12): y = y0 + .14 + i * .155; m = s.cloth((142, 144, 146), 260, .8, "cardigan") if i == 9 else hw[0] if i % 3 == 0 else cols[i % 4]; shirt(T(X0 + .32, y + r.uniform(-.02, .02), F + z - .026) @ rot(r.uniform(-9, 9)), m, i, 1. if i != 9 else 0., .72)
    [box("shoe", (.27, .095, .085), s.leather(c), T(X0 + .32, y0 + .30 + i * .30 + q * .12, F + .228) @ rot(4 * q), .035, 4) for i, c in enumerate(((92, 48, 28), (40, 36, 34), (150, 96, 56), (86, 30, 20))) for q in (0, 1)]; [lathe("hat box", [(0, 0), (.19, 0), (.19, .20), (.195, .20), (.195, .24), (0, .245)], s.plain(c, .8, "hat box"), T(X0 + .30, y, F + 1.86) if False else T(X0 + .30, 3.20, F + z_), .006) for y, z_, c in ((3.2, 0, (62, 92, 84)), (3.2, .246, (214, 190, 150)))]; k.sheet("straw hat", lambda u, v: ((.04 + .16 * v) * cos(2 * pi * u) if v < .5 else (.12 + .16 * (v - .5)) * cos(2 * pi * u), (.04 + .16 * v) * sin(2 * pi * u) if v < .5 else (.12 + .16 * (v - .5)) * sin(2 * pi * u), .11 - .10 * max(0, (v - .3) / .2) if v < .5 else .01 + .01 * sin(6 * pi * u)), 48, 20, s.cloth((222, 190, 126), 300, .2, "straw"), T(X0 + .30, 3.20, F + .495), (1., .3), .003)
    # her table, between the windows
    D = T(8.15, .08, F) @ rot(180); box("dressing table", (1.12, .46, .035), wp, D @ T(0, -.24, .74), .010, 2, long=0); [(box("chest", (.32, .42, .42), wp, D @ T(q * .38, -.24, .51), .005), [(box("drawer", (.28, .02, .115), wp, D @ T(q * .38, -.452, .37 + j * .135), .007, 2), ball("knob", .011, br, D @ T(q * .38, -.470, .37 + j * .135), seg=8)) for j in range(3)], [lathe("leg", [(0, 0), (.014, 0), (.022, .30), (0, .30)], wp, D @ T(q * (.38 + e * .13), -.24 + f * .17, 0), .003) for e in (1, -1) for f in (1, -1)]) for q in (1, -1)]; H = .758
    pipe("mirror frame", [(.29 * cos(a), -.10, H + .44 + .36 * sin(a)) for a in np.linspace(0, 2 * pi, 61)], .020, s.gilt(), D, curve=False); mg = Bag(); mg.grid(np.array([[(.285 * t * cos(a), -.105, H + .44 + .355 * t * sin(a)) for a in np.linspace(0, 2 * pi, 49)] for t in (0.001, 1.)]), np.zeros((2, 49, 2)), .5, flip=False); mg.done("mirror glass", s.mirror(), D); box("mirror foot", (.30, .12, .03), s.gilt(), D @ T(0, -.12, H + .015), .010, 2); pipe("mirror stem", [(0, -.11, H + .02), (0, -.10, H + .085)], .014, s.gilt(), D, curve=False); [place(n, D @ T(x, y, H), sc) for n, x, y, sc in (("bottle, gin", -.36, -.16, .42), ("bottle, blue", -.28, -.20, .36), ("bottle, whisky", -.41, -.26, .34), ("jar, spice", .40, -.18, .55), ("candle", .32, -.24, .7))]; lathe("powder", [(0, 0), (.045, 0), (.048, .03), (.02, .045), (.008, .05), (.01, .06), (0, .065)], s.china((222, 176, 160)), D @ T(.20, -.33, H), .004); [k.torus if False else pipe("bangle", [(.032 * cos(a), .032 * sin(a), .004 + .006 * j) for a in np.linspace(0, 2 * pi, 24)], .0025, s.gilt() if j % 2 else s.copper(.1), D @ T(-.12, -.34, H), curve=False, sides=6) for j in range(4)]
    lathe("stool", [(0, .40), (.18, .40), (.20, .42), (.20, .47), (.17, .50), (0, .505)], s.cloth((206, 122, 74), 400, .6, "velvet, rust"), T(8.15, .98, F), .02); [pipe("stool leg", [(.14 * cos(a), .14 * sin(a), .41), (.18 * cos(a), .18 * sin(a), 0)], .015, wd, T(8.15, .98, F), curve=False, taper=.6) for a in np.arange(pi / 4, 7, pi / 2)]
    # plants wherever there is light
    for x, y, sc, a in ((10.62, .42, 1.55, 0), (10.18, .32, 1.05, 120), (10.72, 1.02, 1.0, 60), (5.98, .34, 1.35, 200)): place("pot plant", T(x, y, F) @ rot(a), sc)
    [place("pot plant", T(x, .03, F + .29) @ rot(x * 99), .55) for x in (6.55, 6.86, 7.18, 9.15, 9.45, 9.76)]; place("hanging basket", T(10.55, 3.95, F + 1.75), .9); pipe("basket cord", [(10.55, 3.95, F + 2.12), (10.55, 3.95, CE)], .005, s.cloth((214, 190, 130), 300, .3, "tie"), curve=False, sides=8)
    place("armchair", T(10.32, 2.05, F) @ rot(-62), .95); k.sheet("throw", lambda u, v: ((u - .5) * .62, -.30 + .52 * v, .60 + .34 * sin(pi * min(1, v * .85)) ** .6 + .006 * sin(18 * u + 5 * v)), 40, 40, s.cloth((62, 92, 84), 300, .8, "throw", (226, 206, 170), .16), T(10.32, 2.05, F) @ rot(-62) @ T(0, .36, -.02), (.62, .9), .01) if False else None; place("low stool", T(9.72, 1.62, F)); things.books(2, T(9.66, 1.62, F + .33 if False else F + .30), 51, .16, .2, .14) if False else None
    S = T(10.62, 4.55, F) @ rot(RIGHT + 6); [pipe("stand", [(-.3 * q, -.14, 0), (.3 * q, .14, .42)], .013, wd, S @ T(0, e * .17, 0), curve=False) for q in (1, -1) for e in (1, -1)] if False else None; box("suitcase", (.72, .46, .20), s.leather((142, 86, 48), "suitcase"), S @ T(0, 0, .10), .025, 3); box("suitcase", (.60, .40, .17), s.leather((62, 74, 70), "suitcase"), S @ T(.02, .0, .286) @ rot(5), .025, 3); [(box("strap", (.035, .47, .207), s.leather((52, 40, 34)), S @ T(q * .22, 0, .10), .004), box("clasp", (.05, .012, .03), br, S @ T(q * .22, -.236, .13), .003)) for q in (1, -1)]; [k.picture("travel label", .11, .11, s.shown(f), S @ T(x, y, .3755 if k.LIGHT else .3725) @ rot(a) @ rot(-90, "X")) for f, x, y, a in (("beermat.png", -.14, .06, 12), ("sreday.png", .06, -.05, -20), ("llmday.png", .18, .08, 30))]
    lamp("ceiling light", "POINT", T(8.3, 2.8, F + 2.25), 46, (1, .78, .54), .12, tag="evening house"); shade(T(8.3, 2.8, CE), (244, 226, 190))


def corridor():
    room("corridor"); y0, y1 = 5.75, 7.05; ok, br = s.oak(), s.brass(.3); P_ = 1200 / 1700; wh = s.paint((222, 216, 202), .5, "bedroom woodwork", .4); k.panelling("corridor panels", (11, y1), (5.7, y1), F, F + .95, s.paint(GREEN, .5, "panelling", .6), [], wide=.6, cap=True); k.panelling("corridor panels", (3.45, y1), (0, y1), F, F + .95, s.paint(GREEN, .5, "panelling", .6), [(3.45 - 2.09, 3.45 - 1.11, F, F + 2.1)], wide=.6); k.panelling("corridor panels", (0, y0), (11, y0), F, F + .95, s.paint(GREEN, .5, "panelling", .6), [(3.86, 4.89, F, F + 2.1), (6.11, 7.14, F, F + 2.1)], wide=.6)
    from cellar import rug
    for i, x in enumerate((1.9, 7.9)): rug("rug-red.png", x, 6.40, 2.7, .82, F, i); 
    place("chart barrel", T(10.55, y0 + .30, F)); room("corridor"); [bar.framed(f, h, x, y1 if x < 5.7 else HOUSE, F + 1.52, BACK, q, m, .035, t) for f, h, x, q, m, t in (("deck-gravy-asleep.png", .42, .55, 1.3, s.walnut(), .5), ("deck-captain.png", .56, 2.75, .8, s.gilt(), -.6), ("deck-gravy-burger.png", .46, 7.0, .8, s.walnut(), .4), ("deck-gravy-bath.png", .42, 9.05, 1.3, s.walnut(), .6), ("deck-gravy-yawn.png", .46, 9.68, .8, s.walnut(), -.4))]; [bar.framed(f, h, x, y0, F + 1.52, FRONT_, q, m, .035, t) for f, h, x, q, m, t in (("deck-scrappy.png", .50, 5.55, .8, s.gilt(), .5), ("deck-gravy-cart.png", .42, 8.6, 1.3, s.walnut(), -.5), ("deck-robots.png", .50, 1.6, 1.3, s.walnut(), .4), ("deck-fleet.png", .56, 9.72, 1.7, s.gilt(), -.3))]
    for x, y, a in ((3.05, y1, BACK), (6.42, HOUSE, BACK), (10.4, HOUSE, BACK), (3.2, y0, FRONT_), (7.6, y0, FRONT_)): place("wall lantern", T(x, y, F + 1.95) @ rot(a))
    box("side table", (.80, .28, .03), ok, T(9.4, y1 - .17, F + .80), .008, 2, long=0); [lathe("leg", [(0, 0), (.014, 0), (.024, .4), (.018, .78), (0, .78)], ok, T(9.4 + a * .35, y1 - .17 + b * .09, F), .003) for a in (1, -1) for b in (1, -1)]; place("pot plant", T(9.62, y1 - .17, F + .815), .7); place("candle", T(9.1, y1 - .17, F + .815)); place("ship bell", T(9.36, y1 - .17, F + .86), .5) if False else None; (a, b) = SIDE["corridor"]; m = (a + b) / 2; g = Bag(); g.box((.15, b - a + .2, .035), T(W - .045, m, F + .69), .010, 3, long=1); [g.box((.03, .07, 1.55), T(W - .010, y, F + 1.45), .006, 2, long=2) for y in (a - .035, b + .035)]; g.box((.035, b - a + .16, .09), T(W - .012, m, F + 2.25), .010, 2, long=1); g.done("window lining", wh); place("pot plant", T(W - .02, m, F + .71), .7)
    k.picture("bathroom", .26, .063, s.shown("plate-women.png", rough=.3), T(1.6, y1 - .06, F + 1.6)) if False else None; q = lamp("corridor light", "AREA", T(5.5, 6.4, CE - .05), 130, (1, .82, .62), 7, .6, tag="evening house day"); q.visible_camera = q.visible_glossy = False


def daylight():
    """Sky light helped in through the windows, the way a photographer would."""
    room("lights")
    for a, b in FRONT["sash"]: q = lamp("sky at the window", "AREA", k.aim(((a + b) / 2, -.03, F + 1.4), ((a + b) / 2, 3, F + .75)), 170, (.86, .93, 1), b - a, 1.9, tag="day"); q.visible_camera = q.visible_glossy = q.visible_transmission = False
    (a, b), = SIDE["sash"]; q = lamp("sky at the window", "AREA", k.aim((W + .03, (a + b) / 2, F + 1.4), (W - 3, (a + b) / 2, F + .75)), 170, (.86, .93, 1), b - a, 1.9, tag="day"); q.visible_camera = q.visible_glossy = q.visible_transmission = False


def build():
    if "crate" not in k._props: things.build()
    if "armchair" not in k._props: bar.armchair()
    if "jar, spice" not in k._props: import kitchen; kitchen.food()
    windows(); miko(); theirs(); corridor(); daylight()
