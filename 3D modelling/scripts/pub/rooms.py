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


def bedding(M, w, l, linen, cover, blanket, folded=.42, high=.46, seed=0, slept=0., hang=1.):
    """What lies on a bedstead: head at y = 0, feet towards -y. The blanket hangs over the sides and is a little crooked. hang: how far down."""
    ph = seed * 1.7; box("mattress", (w, l, .24), s.cloth((230, 226, 214), 500, .3, "ticking"), M @ T(0, -l / 2 - .06, high - .12), .06, 5)
    hw, top = w / 2 + .012, high + .012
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
    for name, mat, many, thick, how in (("sheet", linen, n, 0, (.10, .05, l + .02, .0, .002, 0.)), ("quilt", cover, n, .012, (.30 * hang, folded + .10, l + .07, .055, .008, .025, 1)), ("turned down", linen, n // 2, .008, (.285 * hang, folded, folded + .34, .070, .008, .048, .9)), ("blanket", blanket, n // 2, .012, (.33 * hang, l - .72, l - .10, .062, .008, .050))): f, a, b, at = drape(*how); k.sheet(name, f, n, many, mat, M, (a, b), thick, at)


def framed(g, P, w, h, cols, rows=1, stile=.07, deep=.030):
    """Frame and panel, as a joiner makes it: P at the middle of the bottom edge, front to -y. Gives back the middle of every panel, and how wide and high it is."""
    cw, ch = (w - stile) / cols, (h - stile) / rows; g.box((w - .004, .012, h - .004), P @ T(0, -.006, h / 2), .002, 1, long=2); out = []
    [g.box((stile, deep + .002, h), P @ T(-w / 2 + stile / 2 + i * cw, -deep / 2, h / 2), .004, 2, long=2) for i in range(cols + 1)]; [g.box((w - .006, deep, stile), P @ T(0, -deep / 2, stile / 2 + j * ch), .004, 2, long=0) for j in range(rows + 1)]
    for i in range(cols):
        for j in range(rows): m = P @ T(-w / 2 + stile / 2 + (i + .5) * cw, 0, stile / 2 + (j + .5) * ch); g.box((cw - stile - .05, .022, ch - stile - .05), m @ T(0, -.011, 0), .009, 2, long=2); out.append((m @ T(0, -.022, 0), cw - stile - .05, ch - stile - .05))
    return out


def lunette(g, P, r):
    """Half a flower cut with a gouge: what every oak chest of four hundred years ago has along its top."""
    if k.SIMPLE: return
    n = 9 if k.LIGHT else 25; arc = lambda q: [(q * cos(a), 0, q * sin(a)) for a in np.linspace(0, pi, n)]; [pipe("", arc(q), d, None, P, curve=False, bag=g, flat=.8) for q, d in ((r, .0075), (r * .42, .0055))]
    [pipe("", [(r * .50 * cos(a), 0, r * .50 * sin(a)), (r * .88 * cos(a), 0, r * .88 * sin(a))], r * .085, None, P, curve=False, bag=g, flat=.6, taper=.55) for a in np.linspace(.22, pi - .22, 5)]


def arch(g, P, w, h):
    """An arch on two pillars with a flower under it, in the middle of a panel."""
    if k.SIMPLE: return
    r = w / 2 - .022; z = h / 2 - .022 - r; n = 9 if k.LIGHT else 25; [g.box((.024, .014, z + h / 2 - .02), P @ T(q * r, -.004, (z - h / 2 + .02) / 2), .004, 2, long=2) for q in (1, -1)]; [g.box((.040, .020, .016), P @ T(q * r, -.006, z), .004, 2, long=0) for q in (1, -1)]; [pipe("", [(q * cos(a), -.004, z + q * sin(a)) for a in np.linspace(0, pi, n)], d, None, P, curve=False, bag=g, flat=.8) for q, d in ((r, .010), (r * .78, .0045))]
    c = P @ T(0, -.004, z - r * .55); ball("", r * .13, None, c, (1, .6, 1), bag=g, seg=6 if k.LIGHT else 10); [ball("", r * .17, None, c @ rot(a, "Y") @ T(0, 0, r * .33), (.72, .42, 1.25), bag=g, seg=4 if k.LIGHT else 10) for a in range(0, 360, 60)]; pipe("", [(0, 0, -r * .2), (r * .05, 0, -r * .7), (0, 0, -r * 1.25 if z - r * 1.8 > -h / 2 else -r * .8)], r * .05, None, c, bag=g)


def twist(g, P, h, r=.021):
    """A leg like a stick of barley sugar."""
    if k.SIMPLE: g.box((r * 1.7, r * 1.7, h), P @ T(0, 0, h / 2), 0); return
    rows, n = (max(6, int(h / .022)), 10) if k.LIGHT else (int(h / .005), 28); z, a = np.linspace(0, h, rows), np.linspace(0, 2 * pi, n + 1); soft = np.minimum(1, np.minimum(z, h - z) / .035)[:, None]; q = r * (1 + .30 * soft * np.cos(2 * a[None] - 2 * pi * z[:, None] / .085)); Q = np.stack([q * np.cos(a), q * np.sin(a), np.repeat(z[:, None], n + 1, 1)], -1); m = np.array(P); g.grid(Q @ m[:3, :3].T + m[:3, 3], np.stack(np.broadcast_arrays(z[:, None], a[None] * r), -1), .4, close=True)


def joined(M, w, d, h, mat, knob, drawers=1, deep=.14):
    """An old table, pegged together and not glued: twisted legs, a rail all round near the floor, a drawer. Back at y = 0, front to -y; h is its top."""
    g = Bag(); X, Y = w / 2 - .045, d / 2 - .045; g.box((w + .03, d + .02, .030), M @ T(0, -d / 2, h - .015), .009, 3, long=0); g.box((w - .03, d - .03, deep), M @ T(0, -d / 2, h - .03 - deep / 2), .004, 1, long=0); low = .13
    for a in (1, -1):
        for b in (1, -1): P = M @ T(a * X, -d / 2 + b * Y, 0); g.box((.052, .052, deep + .03), P @ T(0, 0, h - .03 - (deep + .03) / 2), .004, 2, long=2); g.box((.050, .050, .075), P @ T(0, 0, low), .004, 2, long=2); lathe("", [(0, 0), (.016, 0), (.027, .016), (.027, .034), (.014, .052), (.019, .068), (.019, .095)], None, P, .002, bag=g); twist(g, P @ T(0, 0, low + .0375), h - .06 - deep - low - .0375)
        g.box((.026, 2 * Y - .04, .036), M @ T(a * X, -d / 2, low), .005, 2, long=1)
    g.box((2 * X, .026, .036), M @ T(0, -d / 2, low + .002), .005, 2, long=0); dw = (w - .10) / drawers; [g.box((dw - .025, .020, deep - .035), M @ T(-w / 2 + .05 + (i + .5) * dw, -d + .012, h - .03 - deep / 2), .006, 2, long=0) for i in range(drawers)]; g.done("old table", mat); [ball("drop handle", .012, knob, M @ T(-w / 2 + .05 + (i + .5) * dw, -d - .008, h - .03 - deep / 2), (1, .8, 1.3), seg=8) for i in range(drawers)]


def four_poster(M, w, l, mat):
    """The oldest thing in the house after the cellar: oak, turned and carved, and it has come up the stairs in pieces. Head at y = 0, feet towards -y. Nothing hangs on it, so the room stays light."""
    g = Bag(); X, y0, y1, H = w / 2 + .065, -.050, -(l + .175), 2.06; yl, ym = y0 - y1, (y0 + y1) / 2
    for q in (1, -1):
        g.box((.085, .085, H), M @ T(q * X, y0, H / 2), .006, 2, long=2); P = M @ T(q * X, y1, 0); g.box((.115, .115, .62), P @ T(0, 0, .31), .008, 2, long=2); g.box((.090, .090, .20), P @ T(0, 0, H - .10), .006, 2, long=2); g.box((.036, yl, .20), M @ T(q * X, ym, .33), .006, 2, long=1)
        lathe("", [(.030, .62), (.050, .625), (.054, .645), (.032, .665), (.030, .69), (.046, .72), (.076, .78), (.088, .845), (.086, .90), (.090, .905), (.090, .925), (.080, .95), (.058, .99), (.034, 1.02), (.030, 1.04), (.046, 1.052), (.046, 1.072), (.029, 1.09), (.033, 1.30), (.030, 1.58), (.026, 1.66), (.044, 1.68), (.046, 1.70), (.028, 1.72), (.040, 1.76), (.052, 1.80), (.036, 1.85), (.036, 1.87)], None, P, .003, bag=g)
        if not k.SIMPLE: [pipe("", [(.084 * cos(a), .084 * sin(a), .80), (.0905 * cos(a), .0905 * sin(a), .85), (.0875 * cos(a), .0875 * sin(a), .895)], .0085, None, P, bag=g, steps=2, sides=5 if k.LIGHT else 8) for a in np.arange(0, 2 * pi, pi / (4 if k.LIGHT else 7))]
    wide = 2 * X - .085; P = M @ T(0, y0 + .020, .42)                          # the head: three arches, and a row of half flowers over them
    for m, a, b in framed(g, P, wide, 1.02, 3, 1, .085, .036): arch(g, m, a, b)
    g.box((wide, .030, .22), P @ T(0, -.016, 1.13), .004, 2, long=0); n = 7; [lunette(g, P @ T((i - (n - 1) / 2) * wide / n, -.032, 1.045), wide / n / 2 - .012) for i in range(n)]; [g.box((wide + .02, d, .035), P @ T(0, -.02, z), .010, 3, long=0) for z, d in ((1.255, .075), (1.285, .055))]
    framed(g, M @ T(0, y1 + .018, .20), 2 * X - .115, .42, 4, 1, .070, .034)
    for q in (1, -1): g.box((.075, yl + .10, .12), M @ T(q * X, ym, H + .06), .006, 2, long=1)
    for y in (y0, y1): g.box((2 * X + .075, .078, .122), M @ T(0, y, H + .06), .006, 2, long=0)
    for q in (1, -1): g.box((.135, yl + .17, .034), M @ T(q * X, ym, H + .137), .012, 3, long=1)
    for y in (y0, y1): g.box((2 * X + .135, .138, .036), M @ T(0, y, H + .137), .012, 3, long=0)
    if not k.SIMPLE:                                                          # a row of eggs under the edge, each one cut by hand
        e = .15 if k.LIGHT else .075; r = random.Random(4); egg = lambda p: ball("", .026, None, M @ p @ T(r.uniform(-.003, .003), 0, r.uniform(-.002, .002)), (.95, .42, 1.25), bag=g, seg=5 if k.LIGHT else 10); [egg(T(x, y1 - .040, H + .078)) for x in np.arange(-X, X + .01, e)]; [egg(T(q * (X + .040), y, H + .078) @ rot(90)) for q in (1, -1) for y in np.arange(y1 + e, y0, e)]
    g.done("four-poster", mat)


def coffer(M, w, d, h, mat, ir):
    """A blanket chest. Back at y = 0, front to -y."""
    g = Bag(); [g.box((.085, .060, h - .035), M @ T(a * (w / 2 - .0425), y, (h - .035) / 2), .006, 2, long=2) for a in (1, -1) for y in (-.030, -d + .030)]; P = M @ T(0, -d + .034, .09); body = h - .035 - .09; g.box((w - .05, d - .09, body), M @ T(0, -d / 2, .09 + body / 2), .003, 1, long=0); band = .11
    for m, a, b in framed(g, P, w - .08, body - band, 3, 1, .065, .030): arch(g, m, a, b) if a < b * 1.05 else lunette(g, m @ T(0, -.002, -b * .28), b * .42)
    g.box((w - .08, .030, band), P @ T(0, -.015, body - band / 2), .004, 2, long=0); n = 9; [lunette(g, P @ T((i - (n - 1) / 2) * (w - .12) / n, -.031, body - band + .018), (w - .12) / n / 2 - .006) for i in range(n)]; [framed(g, M @ T(a * (w / 2 - .034), -d / 2, .09) @ rot(a * 90), d - .12, body, 1, 1, .06, .028) for a in (1, -1)]
    g.box((w + .05, d + .035, .036), M @ T(0, -d / 2 - .004, h - .018), .011, 3, long=0); g.done("old chest", mat); box("lock plate", (.085, .006, .105), ir, M @ T(0, -d - .0015, h - .115), .003, 2); box("hasp", (.026, .010, .085), ir, M @ T(0, -d - .022, h - .060), .004, 2)


def armoire(M, w, d, h, mat, ir, ajar=32):
    """An oak cupboard for clothes, panelled, with one door that has not closed since it was carried up here."""
    g = Bag(); z0, z1 = .13, h - .12; [g.box((.030, d - .02, z1 - z0), M @ T(a * (w / 2 - .015), -d / 2, (z0 + z1) / 2), .004, 2, long=2) for a in (1, -1)]; [g.box((w, d, .030), M @ T(0, -d / 2, z), .004, 1, long=0) for z in (z0, z1)]; g.box((w - .03, .016, z1 - z0), M @ T(0, -.010, (z0 + z1) / 2), .002, 1, long=2)
    g.box((w + .035, d + .020, .10), M @ T(0, -d / 2 - .004, .08), .010, 2, long=0); [g.box((.085, .085, .05), M @ T(a * (w / 2 - .04), y, .025), .010, 2) for a in (1, -1) for y in (-.05, -d + .045)]; [g.box((w + e, d + e * .6, t_), M @ T(0, -d / 2 - e * .18, z), .010, 3, long=0) for e, t_, z in ((.03, .07, z1 + .045), (.09, .032, z1 + .09), (.13, .024, z1 + .117))]; [framed(g, M @ T(a * (w / 2 + .001), -d / 2, z0 + .02) @ rot(a * 90), d - .03, z1 - z0 - .04, 1, 3, .065, .022) for a in (1, -1)]
    n = 9; [lunette(g, M @ T((i - (n - 1) / 2) * (w - .05) / n, -d - .016, z1 + .018), (w - .05) / n / 2 - .008) for i in range(n)]; dw, dh = w / 2 - .004, z1 - z0 - .035
    for a, turn in ((-1, 0), (1, ajar)):
        P = M @ T(a * w / 2, -d - .002, z0 + .018) @ rot(a * turn) @ T(-a * dw / 2, 0, 0); q = framed(g, P, dw, dh, 1, 3, .085, .030); m, x, y = q[2]; arch(g, m, x, y)
        box("lock", (.030, .004, .075), ir, P @ T(-a * (dw / 2 - .040), -.033, dh * .5), .002, 2); pipe("handle", [(-a * (dw / 2 - .040), -.036, dh * .5 + .020), (-a * (dw / 2 - .040), -.060, dh * .5), (-a * (dw / 2 - .040), -.036, dh * .5 - .020)], .0045, ir, P); [pipe("hinge", [(a * (dw / 2 - .004), -.034, z - .035), (a * (dw / 2 - .004), -.034, z + .035)], .007, ir, P, curve=False) for z in (.22, dh - .22)]
    g.done("old wardrobe", mat)


# ---- flat boxes that came in flat boxes ----

def flat_bed(M, w, l, mat):
    """White boards, screwed together on a Sunday: a plain head, a low foot, two drawers under the side."""
    g = Bag(hand=True); X = w / 2 + .045; g.box((2 * X + .05, .050, .98), M @ T(0, .005, .49), .005, 2, long=0); g.box((2 * X + .05, .036, .36), M @ T(0, -l - .125, .18), .005, 2, long=0); L = l + .10; y = -l / 2 - .063
    g.box((.030, L, .29), M @ T(-X, y, .205), .004, 2, long=1); g.box((.030, L, .055), M @ T(X, y, .322), .004, 2, long=1); g.box((.026, L, .030), M @ T(X, y, .045), .003, 1, long=1); g.box((2 * X - .06, L, .020), M @ T(0, y, .30), .002, 1, long=1); [g.box((.024, L / 2 - .010, .222), M @ T(X + o, y + q * L / 4, .178) @ rot(t), .005, 2, long=1) for q, o, t in ((1, .004, 0), (-1, .030, .9))]; g.done("white bed", mat)


def cubes(M, cols, rows, mat, size=.335, d=.38, t=.030):
    """An open shelf of square holes. Back at y = 0, front to -y. Gives back where the floor of hole (i, j) is."""
    g = Bag(hand=True); w, h = cols * (size + t) + t, rows * (size + t) + t; [g.box((t, d, h), M @ T(-w / 2 + t / 2 + i * (size + t), -d / 2, h / 2), .003, 2, long=2) for i in range(cols + 1)]; [g.box((w - .004, d - .004, t), M @ T(0, -d / 2, t / 2 + j * (size + t)), .003, 2, long=0) for j in range(rows + 1)]; g.done("white shelf", mat); return lambda i, j: M @ T(-w / 2 + t + size / 2 + i * (size + t), -d / 2, t + j * (size + t))


def pillow(M, w=.68, d=.44, mat=None): bar.cushion("pillow", w, d, .15, mat or s.cloth((236, 232, 222), 500, .3, "linen"), M, .5)


def curtains(M, w, h, mat, open_=.62, seed=0, rail=None, tied=True):
    """Two curtains on a brass rail, M in the middle of the window at the floor, front to -y."""
    br = rail or s.brass(.3); pipe("curtain rail", [(-w / 2 - .26, -.155, h), (w / 2 + .26, -.155, h)], .013, br, M, curve=False); [ball("rail end", .026, br, M @ T(q * (w / 2 + .28), -.155, h), seg=10) for q in (1, -1)]; [pipe("rail bracket", [(q * (w / 2 + .18), .024, h), (q * (w / 2 + .18), -.155, h)], .008, br, M, curve=False) for q in (1, -1)]
    for q in (1, -1):
        cw = (w / 2 + .20) * (1 - open_) + .10; n = 9; ph = seed + q
        def f(u, v): t = v; tie = 1 - .30 * tied * math.exp(-((t - .60) / .16) ** 2); x = q * (w / 2 + .22 - u * cw * tie); w_ = 2 * pi * n * (u + (0 if k.SIMPLE else .034 * sin(2 * pi * u * 1.7 + 2 * ph + .9 * t) + .018 * sin(2 * pi * u * 4.3 + ph - 1.6 * t))); fold = .032 * (1 + .42 * sin(2 * pi * u * 2.3 + 3 * ph)) * (sin(w_ + ph) + .35 * sin(2 * w_ + 2 * ph + .8 * t)) * (.60 + .62 * t) + .010 * sin(5 * u + 6 * t + ph) * t; return (x + .010 * sin(7 * t + ph) + .006 * sin(23 * t + 9 * u), -.155 + fold, h - .015 - t * (h - .035))
        k.sheet("curtain", f, 150 if k.LIGHT else 300, 34 if k.LIGHT else 90, mat, M, (cw * 2.2, h), .003); [lathe("curtain ring", [(.017, -.002), (.021, -.002), (.021, .002), (.017, .002), (.017, -.002)], br, M @ T(q * (w / 2 + .22 - (i + .5) / n * cw), -.155, h) @ rot(90, "Y"), 0) for i in range(n)]
        if tied: pipe("tie back", [(q * (w / 2 + .23), -.02, h * .42), (q * (w / 2 + .10), -.21, h * .40), (q * (w / 2 - .02 - cw * .45), -.195, h * .405)], .012, s.cloth((214, 190, 130), 300, .3, "tie"), M)


def net(M, w, h): k.sheet("net curtain", lambda u, v: ((u - .5) * w, -.03 + .008 * sin(60 * u), h * (1 - v)), 60, 4, s.pane((240, 240, 236), .35, "net"), M)


def skirting(x0, y0, x1, y1, holes=(), high=.17, rail=None, mat=None):
    """Round a room: a skirting board, and a picture rail."""
    w = mat or s.paint((222, 216, 202), .5, "bedroom woodwork", .4); g = Bag()
    for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        L = math.hypot(bx - ax, by - ay); d = ((bx - ax) / L, (by - ay) / L); n = (-d[1], d[0]); cut = sorted((h[0], h[1]) for h in holes if h[2] == (0 if ay == by == y0 else 1 if ax == bx == x1 else 2 if ay == by == y1 else 3)); s0 = 0; runs = []
        for a, b in cut: runs.append((s0, a)); s0 = b
        runs.append((s0, L)); ang = math.degrees(math.atan2(d[1], d[0]))
        for a, b in runs:
            m = (a + b) / 2; P = T(ax + d[0] * m + n[0] * .011, ay + d[1] * m + n[1] * .011, F) @ rot(ang); g.box((b - a, .022, high), P @ T(0, 0, high / 2), .004, 2, long=0); g.box((b - a, .030, .022), P @ T(0, .002, high - .02), .008, 2, long=0)
        if rail: P = T(ax + d[0] * L / 2 + n[0] * .012, ay + d[1] * L / 2 + n[1] * .012, F + rail) @ rot(ang); g.box((L, .024, .045), P, .010, 3, long=0)
    g.done("woodwork", w)


def table_lamp(M, foot, shade=(236, 220, 186), power=9, thimble=False):
    lathe("lamp foot", [(0, 0), (.065, 0), (.07, .012), (.03, .03), (.055, .09), (.062, .14), (.035, .20), (.012, .23), (.010, .30), (0, .30)], foot, M, .008); __import__("bench").thimble(M @ T(0, 0, .265)) if thimble else k.lathe("shade", [(.135, .27), (.078, .46), (.076, .46), (.133, .27)], s.pane(shade, .75, "lamp shade"), M, 0); [pipe("shade wire", [(0, 0, .296), ((.1165 if thimble else .124) * cos(a), (.1165 if thimble else .124) * sin(a), .298)], .0022, s.brass(.3), M, curve=False, sides=6) for a in (.4, .4 + 2 * pi / 3, .4 + 4 * pi / 3)]; ball("bulb", .028, s.glow((255, 200, 130), 10., "bedroom bulb"), M @ T(0, 0, .335), seg=8); lamp("bedside light", "POINT", M @ T(0, 0, .36), power, (1, .74, .46), .04, tag="evening night house"); lathe("smart ring", [(.0125, .245), (.014, .245), (.014, .25), (.0125, .25)], s.glow((70, 168, 172), .5, "smart ring"), M, 0)


def shirt(M, mat, seed=0, sleeves=1., long=.74):
    """A shirt on a hanger, front to -y; M is the hook of the hanger."""
    r = random.Random(seed); ph = r.uniform(0, 6); wd = s.pine(); pipe("hanger", [(-.21, 0, -.105), (0, 0, -.045), (.21, 0, -.105)], .009, wd, M); pipe("hook", [(0, 0, -.045), (0, 0, 0), (.018, 0, .022), (0, 0, .040), (-.018, 0, .025)], .0028, s.steel(.1), M)
    n = 40
    for sg in (1, -1):
        def body(u, v): hw = .075 + .155 * min(1, v / .07) ** .7 if v < .07 else .23 + .045 * min(1, (v - .07) * 1.4); x = (2 * u - 1) * hw; z = -.050 - .060 * (abs(x) / .23) ** 1.3 * (v < .5) * (1 - v * 2) - v * long * 1.0; return (x, -sg * (.016 + .050 * (1 - (2 * u - 1) ** 2) ** .5 * (.6 + .5 * v)) + .008 * sin(13 * x + ph + 5 * v) * v, z)
        k.sheet("shirt", body, n, n, mat, M, (1, 1)); 
        for q in (1, -1):
            def sleeve(u, v): c0, c1 = np.array((q * .215, 0, -.125)), np.array((q * .252, 0, -.36 if sleeves == 1 else -.66)); c = c0 + (c1 - c0) * v; a = (u - .5) * pi; wid = .085 - .030 * v; d = np.array((cos(.45) * q, 0, sin(.45))) if False else np.array((q * .90, 0, .43)); p = c + d * wid * sin(a); return (p[0], -sg * .035 * cos(a) + .004 * sin(20 * v + ph), p[2])
            k.sheet("sleeve", sleeve, 14, 14, mat, M, (.4, .4))
    if sleeves == 1: [k.sheet("collar", lambda u, v: (q * (.012 + .075 * u), -.030 - .030 * (1 - u) - .006 * v, -.045 + .012 * u - .055 * v * (1 - .3 * u)), 8, 5, mat, M, (.2, .2), .002) for q in (1, -1)]; [ball("button", .006, s.china(), M @ T(0, -.068 - .012 * i, -.20 - i * .095), (1, .5, 1), seg=6) for i in range(5)] if False else None


# ---- the rooms ----

WHITE, GREY = lambda: s.paint((234, 232, 226), .42, "white paint", .12), lambda: s.paint((140, 138, 133), .34, "grey paint", .12)
old_oak = lambda: s.wood((88, 58, 38), (30, 19, 12), .44, 1., "oak, old", 1.4, .15, 1., vary=.66)                     # four hundred years of wax


def windows():
    """What every bedroom window has: a sill inside, a lining, and curtains."""
    plain, linen = s.cloth((232, 230, 222), 420, 0., "white curtains"), s.cloth((214, 200, 174), 420, 0., "linen curtains")
    for i, (a, b) in enumerate(FRONT["sash"]):
        mine = i < 2; wh = WHITE() if mine else GREY(); room("Miko's room" if mine else "Mark and Aleksandra's room"); g = Bag(); m = (a + b) / 2; g.box((b - a + .24, .15, .035), T(m, .045, F + .27), .010, 3, long=0); [g.box((.08, .03, 2.14), T(x, .010, F + 1.35), .006, 2, long=2) for x in (a - .04, b + .04)]; g.box((b - a + .20, .035, .10), T(m, .012, F + 2.43), .010, 2, long=0); g.done("window lining", wh); P = T(m, .02, F) @ rot(180); curtains(P, b - a, 2.56, plain, .70, i, WHITE(), False) if mine else curtains(P, b - a, 2.56, linen, .66, i)
    room("Mark and Aleksandra's room"); (a, b), = SIDE["sash"]; m = (a + b) / 2; g = Bag(); g.box((.15, b - a + .24, .035), T(W - .045, m, F + .27), .010, 3, long=1); [g.box((.03, .08, 2.14), T(W - .010, y, F + 1.35), .006, 2, long=2) for y in (a - .04, b + .04)]; g.box((.035, b - a + .20, .10), T(W - .012, m, F + 2.43), .010, 2, long=1); g.done("window lining", GREY()); curtains(T(W - .02, m, F) @ rot(RIGHT), b - a, 2.50, linen, .66, 7)


def miko():
    """White, and hardly anything in it. All of it came in flat boxes and he put it together himself. The telescope did not."""
    room("Miko's room"); import bench; wh, pa, pale, br = WHITE(), s.brushed(), s.wood((206, 176, 134), (160, 124, 84), .2, .4, "pale ash", 1.1), s.brass(.3); ink = s.cloth((66, 86, 100), 300, .8, "Miko's blanket"); skirting(0, 0, 5.4, 5.6, [(.6, 1.45, 2)], high=.12, mat=wh)
    B = T(5.35, 2.55, F) @ rot(RIGHT); was = set(k._here[0].objects); flat_bed(B, 1.50, 2.25, pa); bench.kneaded(was, .13, .0042, 21); bedding(B, 1.50, 2.25, s.cloth((238, 236, 230), 500, .3, "linen"), s.cloth((226, 225, 220), 420, .5, "Miko's quilt"), ink, .46, seed=1, slept=.50, hang=.52); [pillow(B @ T(q * .36, -.27, .55) @ rot(4 * q) @ rot(12, "X")) for q in (1, -1)]
    N = T(5.36, 3.74, F) @ rot(RIGHT); bench.matchboxes(N, 1, 2, .44, .36, .50); table_lamp(N @ T(-.06, -.17, .50), s.china((236, 234, 228)), (244, 238, 224)); things.books(2, N @ T(.02, -.28, .50), 5, .15, .2, .13) if False else None
    bench.coil(T(1.98, 2.78, F), .84)
    # the chimney, and a small iron fireplace in it, painted over like everything else
    y0, y1 = 3.15, 4.85; slab("chimney breast", (0, y0, F), (.42, y1, CE), s.emulsion((238, 236, 230), "Miko's white wall", 1.7), .004); m = (y0 + y1) / 2; P = T(.42, m, F) @ rot(LEFT); box("fire surround", (.96, .05, .98), wh, P @ T(0, -.02, .49), .010); g = Bag(); [g.box((.13, .11, 1.06), P @ T(q * .54, -.05, .53), .010, 3, long=2) for q in (1, -1)]; g.box((1.34, .20, .05), P @ T(0, -.095, 1.10), .012, 3, long=0); g.box((1.20, .12, .11), P @ T(0, -.055, 1.02), .010, 2, long=0); g.done("mantelpiece", wh); ir = s.iron(.3, .3, .3)
    box("fire hole", (.46, .02, .50), s.plain((14, 12, 11), .95, "soot"), P @ T(0, -.040, .36), .10, 6); [pipe("bar", [(-.225, -.045, z), (-.18, -.10, z), (0, -.13, z), (.18, -.10, z), (.225, -.045, z)], .009, ir, P) for z in (.20, .26, .32)]; slab("bedroom hearth", (.42, m - .62, F), (.86, m + .62, F + .025), s.stone((150, 146, 138), .2, "hearth", 1.), .006); place("half hull", P @ T(0, -.018, 1.78), 1.0); place("lighthouse", P @ T(.44, -.10, 1.125) @ rot(20))
    # the desk by the window: a white board on four pencils
    D = T(1.55, .175, F) @ rot(180); H = .760; was = set(k._here[0].objects); g = Bag(hand=True); g.box((1.64, .70, .034), D @ T(0, -.36, H - .017), .004, 2, long=0); g.done("white desk", pa); bench.kneaded(was, .15, .0026, 22); bench.pencils(D, [(a * .745, -.36 + b * .285) for a in (1, -1) for b in (1, -1)], H - .034)
    place("laptop", D @ T(-.02, -.16, H) @ rot(5)); box("notebook", (.42, .28, .016), s.leather((52, 40, 34)), D @ T(.46, -.44, H + .008) @ rot(-6), .004); [k.picture("page", .20, .265, s.shown("blueprint.png") if q > 0 else s.paper((238, 230, 208)), D @ T(.46 + q * .101, -.44 - q * .01, H + .0175) @ rot(-6) @ rot(-90, "X")) for q in (1, -1)]; pipe("pencil", [(.60, -.56, H + .022), (.72, -.48, H + .022)], .004, s.plain((224, 160, 50), .5, "pencil"), D, curve=False, sides=6); L = D @ T(-.66, -.18, H)
    lathe("lamp foot", [(0, 0), (.08, 0), (.08, .018), (.02, .03), (0, .03)], s.enamel(RUST), L, .005); pipe("lamp arm", [(0, 0, .02), (-.05, -.05, .32), (.20, -.12, .52)], .008, br, L, curve=False); lathe("lamp shade", [(.02, .10), (.035, .09), (.075, 0), (.072, 0), (.030, .085), (.015, .092)], s.enamel(RUST), L @ T(.24, -.13, .43) @ rot(-20, "Y"), .003); lamp("desk lamp", "SPOT", L @ T(.245, -.13, .45), 12, (1, .74, .46), .03, spot=110, soft=.7, tag="evening night house"); ball("bulb", .02, s.glow((255, 200, 130), 10., "bedroom bulb"), L @ T(.245, -.13, .47), seg=8)
    [box("little computer", (.09, .06, .028), s.plastic((226, 218, 196) if i % 2 else (40, 42, 46)), D @ T(-.36 + i * .01, -.13, H + .015 + i * .031) @ rot(i * 5), .004) for i in range(3)]; [box("led", (.004, .003, .004), s.glow((90, 255, 150), 6., "led"), D @ T(-.34 + i * .01, -.1615, H + .015 + i * .031) @ rot(i * 5), 0) for i in range(3)]; place("windsor, pale", T(1.45, 1.36, F) @ rot(188))
    # a telescope at the other window; he says it is for the stars
    place("telescope", T(4.15, .86, F) @ rot(0 if k.LIGHT else -56), 1.)
    C = T(.015, 1.68, F) @ rot(LEFT); bench.matchboxes(C, 2, 3, 1.16, .46, .84, {(1, 2): .085}); bar.framed("blueprint.png", .62, 0, 1.68, F + 1.56, LEFT, 1.42, pale, .030, .3); place("pot plant", C @ T(-.40, -.22, .84), .62)
    E = C @ T(.10, -.25, .84); pipe("hex key", [(-.045, 0, .003), (.030, 0, .003), (.034, .002, .003), (.035, .022, .003)], .0032, s.steel(.3), E, curve=False, sides=6); [(lathe("screw", [(0, 0), (.0065, 0), (.0065, .003), (.0032, .006), (.0032, .034), (0, .040)], s.brass(.3), E @ T(x, y, .0065) @ rot(a) @ rot(90, "X"), .0005)) for x, y, a in ((.075, .010, 30), (.090, -.030, 100))]      # one key and two screws left over, as always
    # a shelf of eight holes, and not all of them full
    was = set(k._here[0].objects); at_ = cubes(T(.020, 2.715, F) @ rot(LEFT), 2, 4, pa); bench.kneaded(was, .12, .0040, 23); [things.books(n, at_(i, j) @ T(-.155, .04, 0), sd, .17, .25, .16) for i, j, n, sd in ((0, 1, 7, 11), (1, 2, 5, 23), (0, 3, 6, 37))]; place("firkin", at_(1, 1), .55); place("pot plant", at_(0, 2) @ T(.03, -.02, 0), .46); [box("grey box", (.300, .30, .24), s.cloth((150, 152, 152), 300, .3, "felt box"), at_(i, 0) @ T(0, 0, .12), .010, 3) for i in (0, 1)]; pipe("box loop", [(-.02, -.152, .15), (0, -.166, .135), (.02, -.152, .15)], .004, s.leather((142, 86, 48)), at_(1, 0))
    # clothes behind two plain doors
    K = T(2.95, 5.575, F); was = set(k._here[0].objects); g = Bag(hand=True); w, h, d = 1.16, 2.02, .58; g.box((w, d, h), K @ T(0, -d / 2, h / 2), .004, 2, long=2); [g.box((w / 2 - .005, .020, h - .065), K @ T(q * w / 4, -d - .012, h / 2 + .028), .004, 2, long=2) for q in (1, -1)]; g.done("white wardrobe", pa); bench.kneaded(was, .14, .0042, 24); [pipe("bar handle", [(q * .045, -d - .022, 1.02), (q * .045, -d - .048, 1.02), (q * .045, -d - .048, 1.20), (q * .045, -d - .022, 1.20)], .006, pale, K, curve=False) for q in (1, -1)]
    bar.framed("conf42.png", .62, 5.4, 2.55, F + 1.62, RIGHT, 1200 / 1700, pale, .028, .3)
    lamp("ceiling light", "POINT", T(2.7, 2.8, F + 2.25), 42, (1, .78, .54), .12, tag="evening house"); __import__("bench").ball_lamp(T(2.7, 2.8, CE), .20, 140)


def shade(M, c):
    """A paper globe under the ceiling."""
    pipe("flex", [(0, 0, 0), (0, 0, -.49)], .004, s.cloth((120, 40, 24), 600, .2, "flex"), M, curve=False, sides=8); g = Bag(); n = 14; R_ = .23; line = [(R_ * sin(pi * (i / (n * 4))), -.53 - R_ * .92 * cos(pi * (i / (n * 4)))) for i in range(3, n * 4 - 2)]; lathe("paper globe", [(q + .004 * (i % 4 == 0), z) for i, (q, z) in enumerate(line)], s.pane(c, 1., "paper globe"), M, 0); ball("bulb", .035, s.glow((255, 206, 144), 7., "bedroom bulb"), M @ T(0, 0, -.52), seg=8); lathe("globe cap", [(0, -.312), (.044, -.318), (.046, -.326), (0, -.330)], s.brass(.3), M, .002)


def theirs():
    """New grey paint, and old oak: a four-poster, a chest at its feet, a cupboard, a table with twisted legs, and the beam that was here first."""
    room("Mark and Aleksandra's room"); X0 = 5.55; oak, br, ir = old_oak(), s.brass(.35), s.iron(.4, .4, .4); r = random.Random(19); skirting(X0, 0, W, 5.6, [(W - 7.05 - 0, W - 6.2, 2)], rail=2.18, mat=GREY()); import shell
    shell.wavy("bedroom beam", (X0, 2.8, F + 2.68), (W, 2.8, F + 2.68), .26, .24, s.beam(), 31); shell.wavy("bedroom post", (X0 + .045, 2.8, F), (X0 + .045, 2.8, F + 2.58), .22, .19, s.beam(), 32); shell.wavy("bedroom brace", (X0 + .10, 2.8, F + 1.86), (X0 + .76, 2.8, F + 2.62), .12, .15, s.beam(), 33, 14)
    B = T(8.95, 5.575, F); four_poster(B, 1.80, 2.16, oak); bedding(B, 1.80, 2.16, s.cloth((238, 234, 224), 500, .3, "linen"), s.cloth((228, 220, 204), 420, .5, "their quilt"), s.cloth((176, 74, 40), 300, .8, "their blanket", (62, 92, 84), .30), .48, high=.50, seed=2, slept=.10, hang=.80); [pillow(B @ T(q * .45, -.30, .60) @ rot(5 * q) @ rot(14, "X")) for q in (1, -1)]; bar.cushion("small cushion", .42, .42, .13, s.cloth((62, 92, 84), 400, .6, "velvet, green"), B @ T(.10, -.52, .70) @ rot(14) @ rot(52, "X"), .5); bar.cushion("small cushion", .38, .38, .12, s.cloth((206, 122, 74), 400, .6, "velvet, rust"), B @ T(-.32, -.50, .68) @ rot(-16) @ rot(50, "X"), .5)
    for q in (1, -1): joined(B @ T(q * 1.30, 0, 0), .42, .38, .578, oak, br); table_lamp(B @ T(q * 1.30 + .04 * q, -.16, .578), s.china((62, 92, 84)) if q > 0 else s.china((206, 122, 74)), thimble=True)
    things.books(3, B @ T(-1.26, -.30, .578), 41, .15, .2, .13)
    from cellar import rug
    rug("rug-red.png", 8.85, 2.35, 3.1, 2.0, F, -2); room("Mark and Aleksandra's room")
    # the chest at the foot of the bed: a folded blanket, a hat
    C = T(8.93, 3.06, F); coffer(C, 1.22, .48, .52, oak, ir); wl = s.cloth((206, 176, 120), 260, .8, "folded blanket", (150, 96, 50), .22); [box("folded blanket", (.50 - .02 * i, .34 - .01 * i, .045), wl, C @ T(-.28 + .008 * i, -.24, .545 + i * .044) @ rot(3 - 4 * i), .021, 5) for i in range(3)]
    crown = lambda v: (.088 * v / .3, .098 + .012 * sin(pi / 2 * v / .3) ** 2) if v < .3 else (.088 + .032 * (v - .3) / .2, .11 - .10 * ((v - .3) / .2) ** 1.3) if v < .5 else (.12 + .16 * (v - .5), None); H_ = C @ T(.34, -.24, .527)
    k.sheet("straw hat", lambda u, v: ((q := crown(v))[0] * cos(2 * pi * u), q[0] * .92 * sin(2 * pi * u), .01 + .01 * sin(6 * pi * u) * (v - .5) * 2 if q[1] is None else q[1]), 48, 28, s.cloth((222, 190, 126), 300, .2, "straw"), H_, (1., .3), .003)
    lathe("hat band", [(.1235, .014), (.1150, .040), (.1120, .040), (.1205, .014), (.1235, .014)], s.cloth((40, 58, 66), 600, .3, "hat band"), H_ @ Matrix.Diagonal((1, .92, 1, 1)), .001)
    # the cupboard: one grey cardigan, and what he wears when nobody stops him
    A_ = T(X0 + .012, 1.14, F) @ rot(LEFT); armoire(A_, 1.34, .58, 2.04, oak, ir); pipe("rail", [(-.64, -.29, 1.80), (.64, -.29, 1.80)], .012, br, A_, curve=False); hw = s.shown("hawaii.png", rough=.9); cols = [s.cloth((206, 122, 74), 420, .4, "shirt"), s.cloth((62, 122, 124), 420, .4, "shirt"), s.cloth((222, 176, 80), 420, .4, "shirt")]
    for i in range(6): shirt(A_ @ T(.04 + i * .105, -.285 + r.uniform(-.006, .006), 1.776) @ rot(90 + r.uniform(-6, 6)) @ Matrix.Scale(.86, 4), s.cloth((142, 144, 146), 260, .8, "cardigan") if i == 4 else hw if i % 2 else cols[i // 2], i, 1. if i != 4 else 0., .72)
    # her table, between the windows
    D = T(8.15, .05, F) @ rot(180); H = .758; joined(D, 1.10, .46, H, oak, br, 2)
    pipe("mirror frame", [(.29 * cos(a), -.10, H + .44 + .36 * sin(a)) for a in np.linspace(0, 2 * pi, 61)], .020, s.gilt(), D, curve=False); mg = Bag(); mg.grid(np.array([[(.285 * t * cos(a), -.105, H + .44 + .355 * t * sin(a)) for a in np.linspace(0, 2 * pi, 49)] for t in (0.001, 1.)]), np.zeros((2, 49, 2)), .5, flip=False); mg.done("mirror glass", s.mirror(), D); box("mirror foot", (.30, .12, .03), s.gilt(), D @ T(0, -.12, H + .015), .010, 2); pipe("mirror stem", [(0, -.11, H + .02), (0, -.10, H + .085)], .014, s.gilt(), D, curve=False); [place(n, D @ T(x, y, H), sc) for n, x, y, sc in (("bottle, blue", -.34, -.16, .36), ("candle", .36, -.18, .7))]; lathe("powder", [(0, 0), (.045, 0), (.048, .03), (.02, .045), (.008, .05), (.01, .06), (0, .065)], s.china((222, 176, 160)), D @ T(.20, -.30, H), .004)
    lathe("stool", [(0, .40), (.18, .40), (.20, .42), (.20, .47), (.17, .50), (0, .505)], s.cloth((62, 92, 84), 400, .6, "velvet, green"), T(8.15, .92, F), .02); [pipe("stool leg", [(.14 * cos(a), .14 * sin(a), .41), (.18 * cos(a), .18 * sin(a), 0)], .015, oak, T(8.15, .92, F), curve=False, taper=.6) for a in np.arange(pi / 4, 7, pi / 2)]
    # a tall plant in the corner that gets the sun, and a few on the sills
    for x, y, sc, a in ((10.56, .46, 1.55, 0),): place("pot plant", T(x, y, F) @ rot(a), sc)
    [place("pot plant", T(x, .03, F + .29) @ rot(x * 99), .55) for x in (6.85,)]
    place("armchair", T(10.32, 1.95, F) @ rot(-62), .95); bar.framed("portrait-gravy.png", .56, X0, 3.72, F + 1.56, LEFT, 1000 / 1360, s.gilt(), .045, -.5)
    S = T(10.64, 4.58, F) @ rot(RIGHT + 6); box("suitcase", (.72, .46, .20), s.leather((142, 86, 48), "suitcase"), S @ T(0, 0, .10), .025, 3); box("suitcase", (.60, .40, .17), s.leather((62, 74, 70), "suitcase"), S @ T(.02, .0, .286) @ rot(5), .025, 3); [(box("strap", (.035, .47, .207), s.leather((52, 40, 34)), S @ T(q * .22, 0, .10), .004), box("clasp", (.05, .012, .03), br, S @ T(q * .22, -.236, .13), .003)) for q in (1, -1)]; [k.picture("travel label", .11, .11, s.shown(f), S @ T(x, y, .3755 if k.LIGHT else .3725) @ rot(a) @ rot(-90, "X")) for f, x, y, a in (("beermat.png", -.14, .06, 12), ("sreday.png", .06, -.05, -20), ("llmday.png", .18, .08, 30))]
    lamp("ceiling light", "POINT", T(8.3, 1.75, F + 2.42), 46, (1, .78, .54), .12, tag="evening house"); shade(T(8.3, 1.75, CE + .17), (240, 232, 214))      # high enough for two people of 2.01 m


def corridor():
    room("corridor"); y0, y1 = 5.75, 7.05; ok, br = s.oak(), s.brass(.3); P_ = 1200 / 1700; wh = s.paint((222, 216, 202), .5, "bedroom woodwork", .4); k.panelling("corridor panels", (11, y1), (5.7, y1), F, F + .95, s.paint(GREEN, .5, "panelling", .6), [], wide=.6, cap=True); k.panelling("corridor panels", (3.45, y1), (0, y1), F, F + .95, s.paint(GREEN, .5, "panelling", .6), [(3.45 - 2.09, 3.45 - 1.11, F, F + 2.1)], wide=.6); k.panelling("corridor panels", (0, y0), (11, y0), F, F + .95, s.paint(GREEN, .5, "panelling", .6), [(3.86, 4.89, F, F + 2.1), (6.11, 7.14, F, F + 2.1)], wide=.6)
    from cellar import rug
    for i, x in enumerate((2.6, 7.9)): rug("rug-red.png", x, 6.40, 2.7, .82, F, i); 
    [bar.framed(f, h, x, y1 if x < 5.7 else HOUSE, F + 1.56, BACK, q, m, .035, t) for f, h, x, q, m, t in (("deck-captain.png", .58, 2.72, .8, s.gilt(), -.4), ("deck-gravy-yawn.png", .50, 9.40, .8, s.walnut(), .3))]; [bar.framed(f, h, x, y0, F + 1.56, FRONT_, q, m, .035, t) for f, h, x, q, m, t in (("deck-robots.png", .50, 1.6, 1.3, s.walnut(), .3), ("deck-scrappy.png", .54, 5.50, .8, s.gilt(), -.3))]
    for x, y, a in ((3.20, y1, BACK), (6.42, HOUSE, BACK), (10.4, HOUSE, BACK), (7.9, y0, FRONT_)): place("wall lantern", T(x, y, F + 1.95) @ rot(a))
    box("side table", (.80, .28, .03), ok, T(9.4, y1 - .17, F + .80), .008, 2, long=0); [lathe("leg", [(0, 0), (.014, 0), (.024, .4), (.018, .78), (0, .78)], ok, T(9.4 + a * .35, y1 - .17 + b * .09, F), .003) for a in (1, -1) for b in (1, -1)]; place("pot plant", T(9.56, y1 - .17, F + .815), .7); place("ship bell", T(9.36, y1 - .17, F + .86), .5) if False else None; (a, b) = SIDE["corridor"]; m = (a + b) / 2; g = Bag(); g.box((.15, b - a + .2, .035), T(W - .045, m, F + .69), .010, 3, long=1); [g.box((.03, .07, 1.55), T(W - .010, y, F + 1.45), .006, 2, long=2) for y in (a - .035, b + .035)]; g.box((.035, b - a + .16, .09), T(W - .012, m, F + 2.25), .010, 2, long=1); g.done("window lining", wh)
    k.picture("bathroom", .26, .063, s.shown("plate-women.png", rough=.3), T(1.6, y1 - .06, F + 1.6)) if False else None; q = lamp("corridor light", "AREA", T(5.5, 6.4, CE - .05), 58, (1, .82, .62), 7, .6, tag="evening house day"); q.visible_camera = q.visible_glossy = False


def daylight():
    """Sky light helped in through the windows, the way a photographer would."""
    room("lights")
    for a, b in FRONT["sash"]: q = lamp("sky at the window", "AREA", k.aim(((a + b) / 2, -.05, F + 1.4), ((a + b) / 2, 3, F + 1.28)), 65, (.86, .93, 1), b - a, 1.9, tag="day"); q.visible_camera = q.visible_glossy = q.visible_transmission = False
    (a, b), = SIDE["sash"]; q = lamp("sky at the window", "AREA", k.aim((W + .05, (a + b) / 2, F + 1.4), (W - 3, (a + b) / 2, F + 1.28)), 65, (.86, .93, 1), b - a, 1.9, tag="day"); q.visible_camera = q.visible_glossy = q.visible_transmission = False


def build():
    if "crate" not in k._props: things.build()
    if "armchair" not in k._props: bar.armchair()
    if "jar, spice" not in k._props: import kitchen; kitchen.food()
    windows(); miko(); theirs(); corridor(); daylight()
