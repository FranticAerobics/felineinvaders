# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The attic: everything the house could not throw away. Dust, slates, two small windows, and a model of the pub."""
import math, random
import bpy, numpy as np
from mathutils import Vector, Matrix

import kit as k, stuff as s, things, bar
from kit import T, rot, Bag, room, prop, place, box, slab, lathe, pipe, ball, lamp
from plan import *

A = Z["attic"]; cos, sin, pi = math.cos, math.sin, math.pi
RUST = (168, 59, 21)


def trunk(M, w=.95, d=.52, h=.40, c=(92, 48, 28), lid=0.):
    le, ok, br = s.leather(c, "trunk"), s.wood((150, 108, 70), (92, 60, 36), .2, .7, "trunk wood"), s.brass(.5); box("trunk", (w, d, h), le, M @ T(0, 0, h / 2), .014, 2); L = M @ T(0, d / 2, h) @ rot(-lid, "X") @ T(0, -d / 2, 0); n = 14 if k.LIGHT else 60; P = np.array([[((u - .5) * w, d / 2 * cos(a), .15 * sin(a) + .02) for u in (0, .5, 1)] for a in np.linspace(0, pi, n)]); g = Bag(); g.grid(P, P[..., :2], .5, flip=True); g.done("trunk lid", le, L); g = Bag()
    for q in (1, -1): g.grid(np.array([[(q * w / 2, d / 2 * cos(a) * t, (.15 * sin(a)) * t + .02) for t in (0, 1)] for a in np.linspace(0, pi, n)]), np.zeros((n, 2, 2)), .5, flip=q > 0)
    g.done("trunk end", le, L); g = Bag()
    for x in (-w * .36, 0, w * .36):
        g.box((.05, .012, h), M @ T(x, -d / 2 - .004, h / 2), .003, 1, long=2)
        a = np.linspace(0, pi, 9 if k.LIGHT else 48); u = [(-.025, 0), (-.025, .010), (-.0245, .0105), (-.023, .012), (-.022, .0122), (.022, .0122), (.023, .012), (.0245, .0105), (.025, .010), (.025, 0)]; N = np.stack([np.cos(a) / (d / 2), np.sin(a) / .15], -1); N /= np.linalg.norm(N, axis=1, keepdims=True); P = np.array([[(x + q, (d / 2 + .002) * cos(v) + o * n_[0], .152 * sin(v) + .020 + o * n_[1]) for q, o in u] for v, n_ in zip(a, N)]); m_ = np.array(L); g.grid(P @ m_[:3, :3].T + m_[:3, 3], np.array([[(v * .24, q) for q, o in u] for v in a]), .5, flip=True)
    g.done("trunk ribs", ok); [box("corner", (.07, .07, .07), br, M @ T(a * (w / 2 - .028), b * (d / 2 - .028), z), .012, 2) for a in (1, -1) for b in (1, -1) for z in (.03, h - .03)]; box("lock", (.10, .014, .11), br, M @ T(0, -d / 2 - .010, h - .04), .008); pipe("trunk handle", [(w / 2, -.08, h * .6), (w / 2 + .03, -.06, h * .56), (w / 2 + .03, .06, h * .56), (w / 2, .08, h * .6)], .010, s.leather((52, 40, 34)), M)


def dust_sheet(M, w, d, things_, seed=0):
    """Something under a sheet. things_: (x, y, half wide, half deep, high). The cloth lies on top of them, falls almost straight down in folds, and spreads on the floor."""
    r = random.Random(seed); ph = r.uniform(0, 6); n = 48 if k.LIGHT else 170
    def f(u, v):
        x, y = (u - .5) * w, (v - .5) * d; a = math.atan2(y, x); best = 0.
        for bx, by, hx, hy, h in things_:
            q = (max(0, abs(x - bx) - hx) ** 3 + max(0, abs(y - by) - hy) ** 3) ** (1 / 3); fold = 1 + .22 * sin(7 * a + ph + bx * 5) if k.LIGHT else 1 + .34 * sin(13 * a + ph + bx * 5) + .16 * sin(29 * a + 2 * ph); t = q / (.055 + .17 * h * fold); z = h * (1 - t * t * (3 - 2 * t)) if t < 1 else 0.; z -= .03 * h * (1 - min(1, q / .03)) * 0; best = max(best, z + .010 * sin(8 * x + ph) * sin(7 * y) * (q <= 0))
        return (x * (1 + .04 * sin(6 * a + ph)), y * (1 + .04 * sin(7 * a)), max(.008 + .008 * abs(sin(9 * a + ph + 6 * math.hypot(x, y))), best))
    k.sheet("dust sheet", f, n, n, s.cloth((214, 208, 194), 420, .4, "dust sheet"), M, (w, d), .004)


def gramophone(M):
    br, ok = s.brass(.5), s.oak(); box("gramophone", (.38, .38, .18), ok, M @ T(0, 0, .09), .012, 2); box("gramophone top", (.42, .42, .025), ok, M @ T(0, 0, .19), .010, 2); lathe("record", [(0, .205), (.145, .205), (.145, .209), (0, .209)], s.plain((14, 14, 15), .25, "record"), M @ T(-.02, 0, 0), .001); lathe("record label", [(0, .2095), (.045, .2095), (0, .2098)], s.enamel(RUST), M @ T(-.02, 0, 0), 0)
    pts = k.smooth([(.12, .16, .20), (.13, .20, .34), (.10, .16, .50), (.0, .02, .60), (-.12, -.16, .66), (-.24, -.33, .72)], 6); rad = np.interp(np.linspace(0, 1, len(pts)), [0, .4, .7, .88, 1], [.014, .024, .060, .13, .225]); d = np.gradient(pts, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); up = np.array((0, 0, 1.)); W_ = np.linspace(0, 2 * pi, 49); P = []
    for p, dd, q in zip(pts, d, rad): a = np.cross(dd, up); a /= np.linalg.norm(a); b = np.cross(dd, a); P.append([p + (a * cos(t) + b * sin(t)) * q * (1 + .05 * abs(sin(4.5 * t)) * (q > .05)) for t in W_])
    g = Bag(); g.grid(np.array(P), np.stack(np.broadcast_arrays(np.linspace(0, 1, len(pts))[:, None], W_[None] * .1), -1), .5, close=True); o = g.done("horn", br, M); m = o.modifiers.new("thick", "SOLIDIFY"); m.thickness = .003; pipe("crank", [(.19, 0, .10), (.27, 0, .10), (.27, 0, .02), (.31, 0, .02)], .007, s.steel(.6), M, curve=False)


def old_machines():
    """What ran everything in 2014. Nobody dares to throw it out, in case it still does."""
    r = random.Random(4); M = T(9.75, 5.55, A) @ rot(-24); bk, st = s.plastic((38, 38, 42)), s.steel(.8); g = Bag(); [g.box((.05, .05, 1.10), T(a * .29, b * .33, .55), .004, 1) for a in (1, -1) for b in (1, -1)]; [g.box((.63, .71, .03), T(0, 0, z), .004, 1) for z in (.015, 1.10)]; g.done("rack", bk, M)
    for i in range(9):
        if i in (3, 6): continue
        z = .09 + i * .108; box("old server", (.52, .62, .088), st, M @ T(0, -.02 - (.09 if i == 5 else 0), z), .003); v = Bag(); [v.box((.010, .003, .055), T(-.20 + j * .019, -.331 - (.09 if i == 5 else 0), z), .001, 1) for j in range(17)]; v.done("vents", bk, M); box("led", (.007, .003, .007), s.glow((90, 255, 150), 7., "led") if i == 7 else s.plain((40, 60, 44), .4, "led off"), M @ T(.21, -.332 - (.09 if i == 5 else 0), z), .001)
    box("label", (.17, .002, .06), s.paper((236, 226, 196)), M @ T(-.10, -.334, .09 + 7 * .108), .001); k.letters("label", "do not unplug", .026, s.plain((30, 30, 34), .8, "ink"), M @ T(-.10, -.3355, .09 + 7 * .108), "CaveatBrush-Regular", .0003, 0); B = M @ T(0, 0, 1.097); be = s.plastic((206, 196, 166)); box("old computer", (.42, .40, .36), be, B @ T(0, .02, .20), .025, 3); k.frame("bezel", .29, .22, s.plastic((90, 86, 78)), B @ T(0, -.182, .235), .016, .02); box("dark glass", (.29, .012, .22), s.plastic((22, 28, 26)), B @ T(0, -.180, .235), .006); box("slot", (.13, .004, .008), bk, B @ T(.08, -.181, .055), .001)


def small_pub():
    """The pub, one to sixteen. It stands on a table under the window, and there is light in it."""
    room("the small pub"); M = T(2.62, 1.62, A); ok = s.oak(); box("model table", (1.10, 1.24, .035), ok, M @ T(0, 0, .70), .010, 2, long=1); [lathe("leg", [(0, 0), (.022, 0), (.034, .30), (.026, .56), (.036, .68), (0, .68)], ok, M @ T(a * .46, b * .53, 0), .004) for a in (1, -1) for b in (1, -1)]; box("model board", (.98, 1.12, .02), s.stone((74, 72, 72), .95, "setts"), M @ T(0, 0, .728), .003); sc = 1 / 16; place_ = M @ T(-W / 2 * sc, -D / 2 * sc + .02, .739) @ Matrix.Scale(sc, 4)
    for n in ("outside, front", "outside, side", "outside, neighbour", "outside, back", "roof", "roof, back", "chimney"):
        c = bpy.data.collections.get(n)
        if not c: continue
        o = bpy.data.objects.new("small " + n, None); o.instance_type = "COLLECTION"; o.instance_collection = c; k.link(o); o.matrix_world = place_
    box("small light", (.55, .55, .004), s.glow((255, 186, 112), 2.6, "small light"), M @ T(-.02, -.06, .748), 0); lamp("light in the small pub", "POINT", M @ T(-.10, -.25, .84), .5, (1, .70, .40), .02); lamp("light in the small pub", "POINT", M @ T(.12, -.25, .84), .5, (1, .70, .40), .02); pipe("brush", [(.30, -.50, .742), (.44, -.38, .745)], .004, s.pine(), M, curve=False)


def heap():
    room("attic"); r = random.Random(15); trunk(T(4.36, 1.25, A) @ rot(8));
    for x, y, z, a, n, q in ((1.05, 5.65, 0, 12, "shut crate", 1.25), (1.68, 5.80, 0, -6, "shut crate", 1.2), (1.32, 5.72, .43, 30, "crate", 1.2), (6.80, 5.93, 0, 4, "shut crate", 1.3), (6.84, 5.92, .455, -9, "shut crate", 1.1)): place(n, T(x, y, A + z) @ rot(a), q)
    place("barrel", T(2.35, 5.85, A)); place("ship lantern", T(2.35, 5.85, A + .86) @ rot(20)); place("rope coil", T(1.32, 5.72, A + .82), .9); place("windsor", T(8.50, 5.85, A) @ rot(195)); place("piano stool", T(.95, 1.75, A) @ rot(40)); gramophone(T(4.36, 1.25, A + .575) @ rot(20)); old_machines()
    dust_sheet(T(5.66, 1.46, A) @ rot(172), 1.5, 1.5, [(0, .30, .34, .07, .98), (-.34, .02, .06, .30, .62), (.34, .02, .06, .30, .62), (0, -.02, .32, .32, .44)], 3); dust_sheet(T(10.05, 1.95, A) @ rot(-64), 1.5, 1.3, [(0, .10, .20, .12, 1.62), (.02, .10, .27, .15, .40)], 8)
    # the old sign, from before the name
    S = T(1.55, 3.35, A) @ rot(60) @ rot(-12, "X"); g = Bag(); [g.box((.215, .035, 1.05), T(-.43 + i * .217, 0, .55) @ rot(r.uniform(-.4, .4), "Y"), .006, 2, long=2) for i in range(5)]; g.done("old sign", s.paint((52, 74, 60), .3, "old sign", 1.), S); k.letters("old sign", "Burgers", .25, s.paint((222, 190, 110), .3, "old gold", 1.), S @ T(0, -.019, .74), "PlayfairDisplaySC-Black", .004, .001); k.letters("old sign", "mostly", .17, s.paint((222, 190, 110), .3, "old gold", 1.), S @ T(0, -.019, .46), "IMFeENit28P", .004, .001); k.letters("old sign", "est. 1694", .10, s.paint((222, 190, 110), .3, "old gold", 1.), S @ T(0, -.019, .22), "IMFeENsc28P", .003, .001)
    # charts in a barrel, a birdcage, a sewing machine, a globe, a sledge
    place("chart barrel", T(3.30, 5.70, A), 1.15); place("tall ship", T(1.68, 5.80, A + .49) @ rot(18), 1.15)
    B = T(4.55, 1.95, A); g = Bag(); [k.pipe("", [(.17 * cos(a), .17 * sin(a), .02), (.17 * cos(a), .17 * sin(a), .34), (.10 * cos(a), .10 * sin(a), .47), (0, 0, .52)], .0028, None, bag=g, sides=5) for a in np.linspace(0, 2 * pi, 21)[:-1]]; [k.pipe("", [(.171 * cos(a), .171 * sin(a), z) for a in np.linspace(0, 2 * pi, 30)], .004, None, curve=False, bag=g, sides=6) for z in (.02, .18, .34)]; k.pipe("", [(.035 * cos(a), 0, .555 + .035 * sin(a)) for a in np.linspace(0, 2 * pi, 16)], .004, None, curve=False, bag=g, sides=6); g.done("birdcage", s.brass(.8), B); lathe("cage floor", [(0, 0), (.18, 0), (.185, .02), (0, .02)], s.oak(), B, .004)
    G = T(7.62, 2.0, A); place("low stool", G); lathe("globe foot", [(0, 0), (.09, 0), (.09, .015), (.02, .03), (.014, .10), (0, .10)], s.brass(.5), G @ T(0, 0, .438), .004); ball("globe", .15, globe(), G @ T(0, 0, .708) @ rot(23, "Y"), seg=24); pipe("meridian", [(.165 * cos(a), 0, .708 + .165 * sin(a)) for a in np.linspace(-pi / 2 - .1, pi / 2 + .1, 24)], .006, s.brass(.5), G)
    X = T(9.05, 3.55, A) @ rot(80); g = Bag(); [(k.pipe("", [(-.60, q * .20, .22), (.45, q * .20, .22), (.62, q * .20, .30), (.66, q * .20, .42), (.55, q * .20, .46)], .012, None, bag=g), k.pipe("", [(-.60, q * .20, .012), (.42, q * .20, .012), (.60, q * .20, .08), (.66, q * .20, .42)], .012, None, bag=g), [k.pipe("", [(x, q * .20, .012), (x, q * .20, .22)], .010, None, bag=g, curve=False) for x in (-.45, 0, .38)]) for q in (1, -1)]; [g.box((1.05, .085, .016), T(-.08, -.19 + i * .095, .24), .003, 1, long=0) for i in range(5)]; g.done("sledge", s.wood((150, 108, 70), (92, 60, 36), .2, .7, "trunk wood"), X)
    [bar.framed(f, h, x, y, A + h / 2 + .045, a, q, s.gilt(), .05, 9, glass=False) for f, h, x, y, a, q in (("chart.png", .60, .25, 4.05, 96, 2000 / 1400),)]; place("wheel", T(10.72, 3.6, A + .62) @ rot(-90) @ rot(-9, "X"), .95); place("half hull", T(4.10, 1.95, A) @ T(0, 0, .13), .8) if False else None
    # the only bulb in the house that does not listen
    pipe("flex", [(5.0, 3.6, A + 2.75), (5.0, 3.6, A + 1.98)], .004, s.cloth((120, 40, 24), 600, .2, "flex"), curve=False, sides=8); lathe("socket", [(0, 0), (.018, 0), (.018, .05), (.008, .06), (0, .06)], s.brass(.8), T(5.0, 3.6, A + 1.93), .002); ball("bare bulb", .034, s.glow((255, 196, 120), 12., "bare bulb"), T(5.0, 3.6, A + 1.895), (1, 1, 1.25), seg=12); lamp("bare bulb", "POINT", T(5.0, 3.6, A + 1.89), 96, (1, .74, .44), .035); x0, y0, x1, y1 = HATCH; g = Bag(); [g.box((.05, .05, .92), T(x, y, A + .46), .005, 1) for x in (x0 - .08, x1 + .08) for y in (y0 - .06,)]; [g.box((x1 - x0 + .21, .035, .05), T((x0 + x1) / 2, y0 - .06, A + z), .005, 1, long=0) for z in (.48, .90)]; [g.box((.035, y1 - y0 + .1, .05), T(x1 + .08, (y0 + y1) / 2, A + z), .005, 1, long=1) for z in (.48, .90)]; g.done("rail round the hole", s.beam())
    q = lamp("the attic itself", "AREA", T(5.5, 3.6, A + 2.2), 25, (1, .84, .66), 6, 2.5); q.visible_camera = q.visible_glossy = q.visible_transmission = False
    for x in (2.6, 8.4): q = lamp("sky at the dormer", "AREA", k.aim((x, .46, A + 1.25), (x + .3, 3.4, A + .1)), 240, (.90, .95, 1), .95, .8, tag="day"); q.visible_camera = q.visible_glossy = q.visible_transmission = False


def cobweb(O, a, b, seed=0, arms=7, rings=6):
    """A web in a corner, of sewing thread: O is the corner, a and b are where it holds on to the two timbers. The arms run out from the corner, the rings hang between them and sag."""
    if k.SIMPLE: return
    r = random.Random(seed); O, a, b = (np.array(q, float) for q in (O, a, b)); g = Bag(); th = .0022 if k.LIGHT else .0013; arms = 5 if k.LIGHT else arms; rings = 4 if k.LIGHT else rings; ends = []
    for i in range(arms): t = i / (arms - 1); q = a * (1 - t) + b * t; ends.append(q + (O - q) * (.30 * math.sin(pi * t) + (r.uniform(-.05, .05) if 0 < i < arms - 1 else 0)))
    for e in ends: k.pipe("", [O, O + (e - O) * .5 + np.array((0, 0, -.006)), e], th, None, bag=g, sides=4 if k.LIGHT else 6, steps=4)
    for j in range(rings):
        f = .22 + .74 * j / (rings - 1)
        for i, (p, q) in enumerate(zip(ends, ends[1:])):
            if r.random() < .10: continue                                   # a web this old has holes
            u, v = (O + (e - O) * min(1, f + r.uniform(-.025, .025)) for e in (p, q)); m = (u + v) / 2 + (O - (u + v) / 2) * .16 + np.array((0, 0, -.004)); k.pipe("", [u, m, v], th * .8, None, bag=g, sides=4 if k.LIGHT else 6, steps=4)
    k.pipe("", [ends[arms // 2], ends[arms // 2] + np.array((.01, .01, -.10)), ends[arms // 2] + np.array((-.004, .02, -.21))], th, None, bag=g, sides=4, steps=4); g.done("cobweb", s.cloth((206, 200, 188), 420, .4, "thread"))


def spider(x, y, top, z):
    """She is a bead on two bits of wire, and comes down on her own thread."""
    if k.SIMPLE: return
    pipe("cobweb", [(x, y, top), (x, y, z + .02)], .0022 if k.LIGHT else .0013, s.cloth((206, 200, 188), 420, .4, "thread"), curve=False, sides=4); bk = s.plain((30, 24, 24), .22, "bead"); ball("spider", .024, bk, T(x, y, z), (1, 1, 1.15), seg=16); ball("spider", .014, bk, T(x, y, z - .034), seg=12); g = Bag()
    for i in range(8): a = pi * (i + .5) / 4 + .2; c, d = cos(a), sin(a); k.pipe("", [(x + .012 * c, y + .012 * d, z - .016), (x + .045 * c, y + .045 * d, z + .016), (x + .068 * c, y + .068 * d, z - .030)], .0022, None, bag=g, sides=5, steps=3)
    g.done("spider legs", s.steel(.9))


def webs():
    room("attic"); ym = HOUSE / 2
    for n, x in enumerate((W / 2 + 1.85, 2.6 + 1.05)):                       # between post, brace and tie beam of both trusses
        for sg, low, far in ((-1, .56, .60), (1, .42, .48)): y = ym + sg * 2.36; cobweb((x, y, A + 1.915), (x, y, A + 1.915 - low), (x, y - sg * far, A + 1.915), seed=n * 2 + (sg > 0))
    spider(W / 2 + 1.85, 4.55, A + 1.93, A + 1.50)


@s.once
def globe():
    x = s.Mix("globe"); m = x.noise(5.5, 5, own=False, where=x.node("ShaderNodeTexCoord").outputs["Object"] if False else x.pos); land = x.ramp(m, .50, .53); return x.done(x.mix(land, s.lin(92, 126, 130), s.lin(196, 164, 104)), .35, m, .001)


def build():
    if "crate" not in k._props: things.build()
    if "piano stool" not in k._props: bar.piano()
    small_pub(); heap(); webs()
