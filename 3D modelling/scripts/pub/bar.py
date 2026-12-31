# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The ground floor without the kitchen: the bar, the back room, the hall, the toilets, and what hangs on the front of the house."""
import math, random
import numpy as np
from mathutils import Vector, Matrix

import kit as k, stuff as s, things
from kit import T, rot, at, Bag, room, prop, place, box, slab, lathe, pipe, ball, sheet, lamp, aim
from plan import *

LEFT, RIGHT, BACK, FRONT_ = 90, -90, 0, 180                                  # which way a thing on that wall is turned


def framed(file, h, x, y, z, wall_, ratio, mat=None, wide=.045, tilt=0., glass=True, mount=0.):
    """A picture in a frame on a wall. It hangs a hair askew, like all of them. The top leans out a little."""
    w = h * ratio; M = T(x, y, z) @ rot(wall_) @ T(0, -.022, 0) @ rot(1.2, "X") @ rot(tilt, "Y"); k.frame("frame", w + 2 * mount, h + 2 * mount, mat or s.walnut(), M, wide, .032)
    if mount: k.picture("mount", w + 2 * mount, h + 2 * mount, s.paper((236, 228, 206)), M @ T(0, .001, 0))
    k.picture(file.split(".")[0], w, h, s.shown(file), M @ T(0, -.001 if mount else 0, 0))
    if glass and not k.LIGHT: k.picture("glass", w + 2 * mount, h + 2 * mount, s.pane(), M @ T(0, -.008, 0))


def picture_light(x, y, z, wall_, w=.34):
    """A brass arm over a picture, with a warm strip in it."""
    M = T(x, y, z) @ rot(wall_); br = s.brass(.4); pipe("picture light", [(0, -.01, 0), (0, -.10, .05), (0, -.19, .03)], .006, br, M); lathe("picture light", [(0, -w / 2), (.014, -w / 2), (.016, -w / 2 + .004), (.016, w / 2 - .004), (.014, w / 2), (0, w / 2)], br, M @ T(0, -.19, .025) @ rot(90, "Y"), .002); box("strip", (w * .86, .010, .004), s.glow((255, 190, 120), 9., "picture strip"), M @ T(0, -.184, .009) @ rot(20, "X"), .001)
    lamp("picture light", "AREA", M @ T(0, -.185, .003) @ rot(28, "X"), 2.6, (1, .76, .50), w * .8, .03, tag="evening house night")


def cushion(name, w, d, h, mat, M, puff=.35, buttons=0):
    """A stuffed cushion: fat in the middle, round at the edge."""
    n = 10 if k.LIGHT else 30; g = Bag()
    def f(u, v, sg):
        a, b = 2 * u - 1, 2 * v - 1; e = (1 - abs(a) ** 6) ** .5 * (1 - abs(b) ** 6) ** .5; z = sg * h / 2 * (.35 * (1 if e > 0 else 0) + .65 * e ** .55) * (1 + puff * .4 * (1 - a * a) * (1 - b * b))
        if buttons and sg > 0: q = min(math.hypot((a * w / 2 - bx), (b * d / 2 - by)) for bx, by in spots); z -= .022 * math.exp(-(q / .035) ** 2) + .006 * math.exp(-(q / .08) ** 2)
        return (a * w / 2 * (1 - .012 * (1 - e)), b * d / 2 * (1 - .012 * (1 - e)), z)
    spots = [((i + .5) * .19 - w / 2 + (.095 if j % 2 else 0), (j + .5) * .16 - d / 2) for i in range(int(w / .19) + 1) for j in range(int(d / .16))] if buttons else []
    nu, nv = max(n, int(w / (.06 if k.LIGHT else .022))), max(n, int(d / (.06 if k.LIGHT else .022))); u, v = .5 - .5 * np.cos(np.linspace(0, math.pi, nu)), .5 - .5 * np.cos(np.linspace(0, math.pi, nv)); u, v = (.35 * u + .65 * np.linspace(0, 1, nu)), (.35 * v + .65 * np.linspace(0, 1, nv))
    for sg in (1, -1): P = np.array([[f(a, b, sg) for a in u] for b in v]); g.grid(P, P[..., :2], .5, flip=sg < 0)
    g.done(name, mat, M); [ball("button", .008, mat, M @ T(x, y, h / 2 * 1.16 - .020), (1, 1, .5), seg=6) for x, y in spots if abs(x) < w / 2 - .05 and abs(y) < d / 2 - .04 and not k.LIGHT]


def armchair():
    """A club chair that has been by this fire since somebody's grandfather."""
    with prop("armchair"):
        L = s.leather((86, 30, 20)); box("seat frame", (.78, .76, .20), L, T(0, 0, .21), .05, 4); cushion("seat", .54, .60, .17, L, T(0, -.06, .385)); n = 14 if k.LIGHT else 44
        for sg in (1, -1):
            box("arm", (.15, .72, .34), L, T(sg * .335, -.02, .36), .05, 4); lathe("rolled arm", [(0, -.37), (.07, -.37), (.092, -.35), (.092, .33), (.07, .36), (0, .36)], L, T(sg * .345, -.01, .555) @ rot(90, "X"), .02); lathe("nails", [(.074, 0), (.080, .003), (.084, 0)], s.brass(.1), T(sg * .345, -.381, .555) @ rot(90, "X"), 0)
        cushion("back", .60, .56, .20, L, T(0, .27, .66) @ rot(78, "X"), .3, 1); box("back frame", (.76, .12, .62), L, T(0, .36, .58) @ rot(-10, "X"), .05, 4); lathe("rolled back", [(0, -.40), (.05, -.40), (.075, -.38), (.075, .38), (.05, .40), (0, .40)], L, T(0, .40, .90) @ rot(90, "Y"), .02)
        for x in (-.32, .32):
            for y in (-.30, .30): lathe("foot", [(0, 0), (.018, 0), (.030, .04), (.034, .08), (.026, .115), (0, .115)], s.walnut(), T(x, y, 0), .004)


def piano():
    """An upright from the 1880s: two candle arms, a fretwork panel, ivory that went yellow, and one ring where a glass stood."""
    with prop("piano"):
        w = s.walnut(); br = s.brass(.3); W2, D2, H2 = 1.48, .62, 1.27; g = Bag(); bx = lambda x0, x1, y0, y1, z0, z1, r=.006, sg=2, long=None: g.box((x1 - x0, y1 - y0, z1 - z0), T((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), r, sg, long=long); h = W2 / 2
        for sg in (1, -1): a, b = sorted((sg * h, sg * (h - .045))); bx(a, b, -.02, .30, 0, H2 - .03, .008); bx(a, b, -.33, -.02, .60, .80, .012); bx(a, b, -.33, -.02, 0, .06, .01); lathe("", [(.030, .06), (.036, .09), (.024, .13), (.042, .26), (.046, .36), (.026, .47), (.038, .52), (.032, .60)], None, T(sg * (h - .035), -.27, 0), .006, 28, g)
        bx(-h - .025, h + .025, -.05, .32, H2 - .03, H2, .010, 3); bx(-h, h, .27, .30, 0, H2 - .03); bx(-h + .045, h - .045, -.31, -.02, .60, .655); bx(-h + .045, h - .045, .0, .02, .08, .60, .003); bx(-h + .09, h - .09, -.012, .004, .14, .54, .010, 2); bx(-h + .045, h - .045, -.02, .06, 0, .08, .004)
        bx(-h + .045, h - .045, .02, .045, .80, H2 - .03, .003); bx(-h + .045, h - .045, -.005, .03, .775, .80, .003); bx(-h + .045, h - .045, -.355, -.33, .60, .67, .006)
        for c in (-.47, 0, .47):                                            # three panels, the outer ones with candles
            for a, b, q, z in ((c - .215, c + .215, .84, .865), (c - .215, c + .215, 1.17, 1.195)): bx(a, b, .008, .026, q, z, .004)
            for x in (c - .215, c + .195): bx(x, x + .02, .008, .026, .84, 1.195, .004)
        bx(-.30, .30, -.055, .015, .80, .815, .003); g.done("piano", w); fr = Bag(); cl = s.cloth((92, 30, 26), 700, .3, "silk")
        for c in (-.47, .47): k.picture("silk", .39, .30, cl, T(c, .017, 1.017))
        for c in (-.47, .47):                                               # a compass rose, cut out with a fretsaw
            for r0, r1 in ((.150, .128), (.052, .040)): k.pipe("", [(c + r0 * 1.12 * math.cos(q), .009, 1.017 + r0 * .84 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 40)], .006, None, curve=False, bag=fr, sides=6)
            for j in range(16): q = j * math.pi / 8; L = (.150, .098, .122, .098)[j % 4]; q0, q1 = q - .16, q + .16; fr.quad([(c + 1.12 * .046 * math.cos(q0), .008, 1.017 + .84 * .046 * math.sin(q0)), (c + 1.12 * L * math.cos(q), .008, 1.017 + .84 * L * math.sin(q)), (c + 1.12 * L * math.cos(q), .0079, 1.017 + .84 * L * math.sin(q)), (c + 1.12 * .046 * math.cos(q1), .008, 1.017 + .84 * .046 * math.sin(q1))][::-1])
        fr.done("fretwork", w); k.letters("maker", "Hold & Pray, London", .042, s.gilt(), T(0, .0085, .735), "IMFeENit28P", .001, .0003); sh = k.picture("music", .21, .30, s.shown("music.png"), T(-.11, -.022, .966) @ rot(-9, "X")); k.picture("music", .21, .30, s.shown("music.png"), T(.11, -.022, .966) @ rot(-9, "X"))
        iv, eb = Bag(), Bag(); x = -h + .06; kw = (W2 - .12) / 52; r = random.Random(5)
        for i in range(52): iv.box((kw - .0012, .15, .020), T(x + (i + .5) * kw, -.235, .690 + (-.004 if i in (17, 30) else 0) + r.uniform(-.0008, .0008)), .0018, 1); (i % 7 in (0, 2, 3, 5, 6)) and i < 51 and eb.box((.011, .095, .016), T(x + (i + 1) * kw, -.205, .704), .0025, 1)
        iv.done("ivory", s.plain((232, 218, 182), .28, "ivory")); eb.done("ebony", s.plain((16, 14, 14), .22, "ebony"))
        for c in (-.47, .47): pipe("candle arm", [(c, .005, 1.02), (c, -.05, .99), (c, -.12, .995), (c, -.13, 1.03)], .006, br); lathe("rose", [(0, 0), (.03, 0), (.026, .008), (0, .01)], br, T(c, .008, 1.02) @ rot(90, "X"), .002); lathe("pan", [(0, 0), (.032, .002), (.036, .010), (.012, .010), (.012, .035), (0, .035)], br, T(c, -.13, 1.03), .001); lathe("candle", [(0, 0), (.0105, 0), (.0105, .10), (0, .102)], s.plain((236, 226, 200), .5, "wax"), T(c, -.13, 1.06), .002); things.flame_at(T(c, -.13, 1.162), .034, .008); lamp("candle light", "POINT", T(c, -.13, 1.19), 1.2, (1, .55, .22), .01, tag="evening house")
        for x in (-.10, 0, .10): box("pedal", (.05, .15, .010), br, T(x, -.09, .055) @ rot(-6, "X"), .004)
        place("pint", T(.60, .12, H2)); place("candle", T(-.58, .14, H2)); things.books(6, T(-.40, .16, H2), 3, .19, .26, .18)
    with prop("piano stool"): lathe("seat", [(0, .47), (.17, .47), (.18, .485), (.17, .51), (0, .53)], s.cloth((92, 30, 26), 700, .6, "velvet"), None, .01); lathe("screw", [(0, .14), (.05, .14), (.055, .17), (.03, .22), (.045, .32), (.028, .38), (.028, .47), (0, .47)], s.walnut(), None, .004); g = Bag(); [pipe("", [(math.cos(a) * .03, math.sin(a) * .03, .22), (math.cos(a) * .13, math.sin(a) * .13, .17), (math.cos(a) * .21, math.sin(a) * .21, .03), (math.cos(a) * .25, math.sin(a) * .25, .018)], .018, None, bag=g, taper=.7) for a in (.5, .5 + 2 * math.pi / 3, .5 + 4 * math.pi / 3)]; g.done("legs", s.walnut())


def fireplace():
    room("fireplace"); y0, y1 = FIRE; m = (y0 + y1) / 2; b, dk = s.brick("red"), s.brick("fire"); st = s.stone((96, 88, 78), .2, "hearth", 1.); d = -.78
    k.wall("fire, back", (d, y0), (d, y1), 0, 2.6, .05, [], dk, dk); k.wall("fire, side", (0, y0), (d, y0 + .28), 0, 2.6, .05, [], dk, dk); k.wall("fire, side", (d, y1 - .28), (0, y1), 0, 2.6, .05, [], dk, dk); slab("hearth", (d, y0, -.06), (.62, y1, .035), st, .02); slab("chimney, inside", (d, y0, 2.58), (.02, y1, 2.62), s.plain((14, 12, 11), .95, "soot"), .001)
    for yy in (y0 - .24, y1): k.wall("fire, pier", (.10, yy + .24), (.10, yy), 0, 2.02, .10, [], b, b); k.wall("fire, pier", (0, yy), (.10, yy), 0, 2.02, .02, [], b, b); k.wall("fire, pier", (.10, yy + .24), (0, yy + .24), 0, 2.02, .02, [], b, b)
    import shell; shell.wavy("mantel beam", (.02, y0 - .42, 2.12), (.02, y1 + .42, 2.12), .34, .30, s.beam(), 3); box("mantel shelf", (.30, y1 - y0 + .9, .045), s.oak(), T(.13, m, 2.295), .008, long=1)
    ir = s.iron(.6, .3, .8); slab("fire back", (d + .01, m - .45, .05), (d + .05, m + .45, .85), ir, .02); g = Bag(); x = -.40
    for i in range(9): yy = m - .36 + i * .09; pipe("", [(x + .20, yy, .16), (x + .22, yy, .22), (x + .22, yy, .44)], .009, None, bag=g, curve=False, sides=8); pipe("", [(x - .18, yy, .15), (x + .21, yy, .15)], .009, None, bag=g, curve=False, sides=8)
    for z in (.24, .42): pipe("", [(x - .18, m - .40, z), (x + .22, m - .40, z), (x + .22, m + .40, z), (x - .18, m + .40, z)], .011, None, bag=g, curve=False)
    for sg in (1, -1): lathe("", [(0, 0), (.05, 0), (.05, .02), (.022, .04), (.022, .46), (.042, .49), (.046, .53), (.03, .57), (0, .58)], None, T(x + .24, m + sg * .43, .035), .004, 20, g); pipe("", [(x - .2, m + sg * .38, .035), (x - .2, m + sg * .38, .46)], .012, None, bag=g, curve=False)
    g.done("fire basket", ir); r = random.Random(4); em, ash, bark = s.ember(), s.plain((112, 106, 100), .95, "ash"), s.wood((70, 50, 38), (24, 17, 13), 0., .3, "logs", 1.5)
    c = Bag()
    for i in range(40 if k.LIGHT else 130): p = (x + r.uniform(-.15, .17), m + r.uniform(-.34, .34), .175 + r.random() * .08); q = r.uniform(.03, .06); c.box((q, q * r.uniform(.7, 1.2), q * .8), T(*p) @ rot(r.uniform(0, 360)) @ rot(r.uniform(0, 90), "X"), q * .3, 1)
    c.done("coals", em); a = Bag()
    for i in range(50): p = (x + r.uniform(-.25, .25), m + r.uniform(-.42, .42), .045); q = r.uniform(.02, .06); a.box((q, q, q * .4), T(*p) @ rot(r.uniform(0, 360)), q * .19, 1)
    a.done("ash", ash)
    for (yy, zz, tt, tl, L) in ((m - .02, .31, 82, 4, .62), (m + .03, .33, 100, -5, .58), (m, .40, 92, 9, .52)): lathe("log", [(0, -L / 2), (.052, -L / 2), (.060, -L / 2 + .02), (.056, 0), (.060, L / 2 - .02), (.050, L / 2), (0, L / 2)], bark, T(x + r.uniform(-.06, .07), yy, zz) @ rot(tt) @ rot(90 + tl, "Y"), .01)
    [things.flame_at(T(x + r.uniform(-.10, .10), m + (i - 5.5) * .055, .30 + r.uniform(0, .08)), r.uniform(.22, .48), r.uniform(.035, .06), 1, i) for i in range(12)]; lamp("fire light", "POINT", T(x + .10, m, .60), 26, (1, .40, .13), .16, tag="evening house night"); lamp("fire light, low", "POINT", T(.12, m, .30), 7, (1, .34, .09), .10, tag="evening house night")
    pipe("crane", [(d + .05, y0 + .42, .3), (d + .05, y0 + .42, 1.35)], .016, ir, curve=False); [pipe("crane eye", [(d - .06, y0 + .42, z), (d + .05, y0 + .42, z)], .012, ir, curve=False) for z in (.36, 1.22)]; pipe("crane arm", [(d + .05, y0 + .42, 1.32), (x, m - .28, 1.32)], .013, ir, curve=False); pipe("chain", [(x, m - .28, 1.32), (x, m - .28, 1.03)], .006, ir, curve=False); K = T(x, m - .28, .80); lathe("kettle", [(0, 0), (.085, 0), (.115, .03), (.12, .07), (.09, .13), (.05, .15), (.052, .158), (.02, .17), (.012, .19), (0, .195)], s.copper(.4), K, .006); pipe("spout", [(.10, 0, .06), (.16, 0, .09), (.18, 0, .15)], .014, s.copper(.4), K, taper=.6); pipe("bail", [(0, -.09, .13), (0, -.08, .21), (0, 0, .24), (0, .08, .21), (0, .09, .13)], .006, ir, K)
    for i, (yy, h) in enumerate(((y0 + .10, .62), (y0 + .17, .66), (y0 + .24, .60))): pipe("fire iron", [(.284, yy, .036), (.17, yy, h)], .006, ir, curve=False); lathe("knob", [(0, 0), (.012, .004), (.015, .02), (.008, .034), (0, .036)], s.brass(.1), T(.17, yy, h))
    lathe("log basket", [(0, 0), (.17, 0), (.21, .05), (.23, .30), (.22, .30), (.20, .06), (0, .02)], s.wood((150, 112, 66), (90, 60, 32), .1, .3, "wicker", 4.), T(.36, y1 - .05, .035), .01); [lathe("log", [(0, -.21), (.045, -.21), (.05, .21), (0, .21)], bark, T(.36 + r.uniform(-.09, .09), y1 - .05 + r.uniform(-.09, .09), .28) @ rot(r.uniform(-16, 16), "X") @ rot(r.uniform(-16, 16), "Y"), .008) for _ in range(6)]
    z = 2.318; place("candle", T(.14, y0 - .10, z)); place("candle", T(.14, y1 + .12, z), 1.1); place("tankard", T(.15, y0 + .30, z) @ rot(70)); place("tankard", T(.14, y0 + .46, z) @ rot(20)); things.books(5, T(.14, y1 - .10, z) @ rot(-90), 8, .16, .22, .14)
    room("on the walls, bar"); place("tall ship", T(.17, m, 2.318 + .055 * .72) @ rot(90), .72); [place("wall lantern", T(.105, yy, 1.86) @ rot(LEFT)) for yy in (y0 - .12, y1 + .12)]


def counter():
    c = COUNTER; x0, y0, y1, H = c["x0"], c["y0"], c["y1"], c["high"]; ok = s.oak(); room("counter"); X = W
    k.panelling("bar front", (X, y0 + .06), (x0 + .06, y0 + .06), 0, H - .05, ok, wide=.64, stile=.10, skirting=.18, cap=False); k.panelling("bar end", (x0 + .06, y0 + .06), (x0 + .06, y1 - .02), 0, H - .05, ok, wide=.6, stile=.10, skirting=.18, cap=False); slab("bar, inside", (x0 + .08, y0 + .08, .02), (X, y1 - .30, H - .06), s.wood((92, 64, 44), (44, 27, 18), .1, .3, "carcass"), .004)
    slab("counter", (x0 - .03, y0 - .05, H - .055), (X, y1, H - .012), ok, .012, long=0); pw = s.pewter(); slab("pewter top", (x0 + .02, y0 + .01, H - .014), (X, y1 - .05, H), pw, .004); br = s.brass(.6, .7, .35); pipe("foot rail", [(X - .02, y0 - .16, .20), (x0 - .05, y0 - .16, .20), (x0 - .16, y0 - .05, .20), (x0 - .16, y1 - .1, .20)], .024, br, curve=False, sides=20)
    for x in np.arange(x0 + .25, X, 1.05): pipe("rail bracket", [(x, y0 + .05, .20), (x, y0 - .16, .20)], .013, br, curve=False); lathe("collar", [(.024, -.03), (.031, -.02), (.031, .02), (.024, .03)], br, T(x, y0 - .16, .20) @ rot(90, "Y"), .003); lathe("corbel", [(0, 0), (.02, 0), (.034, .06), (.03, .10), (.05, .17), (0, .17)], ok, T(x, y0 + .01, H - .23), .006)
    pipe("strip under the edge", [(x0 + .1, y0 - .005, H - .066), (X, y0 - .005, H - .066)], .005, s.glow((255, 150, 72), 7., "strip"), curve=False, sides=8); lamp("light under the edge", "AREA", T((x0 + X) / 2, y0 - .03, H - .08), 6, (1, .58, .28), X - x0 - .3, .02, tag="evening house")
    with prop("beer pump"):                                                 # a hand pump: a pull, not a button
        box("pump box", (.11, .13, .10), ok, T(0, 0, .05), .012, 2); lathe("pump body", [(0, .10), (.042, .10), (.046, .115), (.030, .14), (.034, .20), (.026, .22), (0, .22)], br, None, .004); lathe("pull", [(.013, .22), (.015, .26), (.024, .30), (.018, .33), (.028, .40), (.031, .47), (.022, .535), (.012, .55), (0, .555)], s.china((228, 220, 200)), None, .004); lathe("band", [(.0265, .385), (.0300, .39), (.0310, .41), (.0285, .415)], s.gilt(), None, .001); pipe("swan neck", [(0, -.045, .145), (0, -.10, .16), (0, -.135, .14), (0, -.135, .03)], .009, br); lathe("sparkler", [(0, -.01), (.011, -.01), (.013, .02), (.009, .03)], br, T(0, -.135, .02), .001)
    names = [("Best", RUST_), ("Porter", (36, 26, 22)), ("Mild", (52, 74, 60)), ("Stout", (24, 24, 26))]
    for i, (n, col) in enumerate(names): x = 6.45 + i * .23; place("beer pump", T(x, y0 + .27, H)); lathe("pump clip", [(0, 0), (.05, 0), (.052, .004), (0, .006)], s.enamel(col, .9), T(x, y0 + .20, H + .19) @ rot(90, "X"), .002); k.letters("clip", n, .028, s.gilt(), T(x, y0 + .193, H + .19), "IMFeENsc28P", .001, .0003)
    slab("drip tray", (6.32, y0 + .05, H), (7.28, y0 + .20, H + .014), br, .004); [box("bar towel", (.46, .22, .006), s.cloth(RUST_ if i else (40, 56, 50), 500, .3, "towel"), T(5.75 + i * 2.5, y0 + .16, H + .003) @ rot(2 - i * 5), .003) for i in range(2)]
    with prop("tap tower"): lathe("tower", [(0, 0), (.06, 0), (.062, .01), (.038, .03), (.036, .30), (.044, .32), (.044, .40), (.03, .43), (0, .435)], br, None, .004); [(pipe("tap", [(0, 0, .36), (x, -.07, .36), (x, -.10, .33), (x, -.10, .28)], .010, br), lathe("tap pull", [(.008, 0), (.012, .04), (.017, .09), (.010, .12), (0, .125)], s.seat(), T(x, -.075, .37), .003)) for x in (-.06, .06)]; lathe("smart ring", [(.0365, .10), (.0385, .10), (.0385, .108), (.0365, .108)], s.glow((120, 220, 255), 5., "smart ring"), None, 0)
    place("tap tower", T(7.85, y0 + .30, H)); r = random.Random(3)
    for n, x, y in (("pint", 5.62, .30), ("stout", 6.86, .11), ("half drunk pint", 8.55, .22), ("empty glass", 8.70, .30), ("pint", 9.55, .18), ("wine glass", 9.70, .27)): place("beer mat", T(x, y0 + y, H) @ rot(r.uniform(0, 90))); place(n, T(x, y0 + y, H + .002))
    place("burger plate", T(9.15, y0 + .22, H) @ rot(20)); lathe("tip jar", [(0, 0), (.05, 0), (.055, .01), (.055, .11), (.04, .14), (.045, .15), (.04, .15), (.036, .138), (.050, .108), (.050, .012), (0, .012)], s.glass(), T(10.35, y0 + .2, H), .002); P = T(8.2, y0 + .42, H) @ rot(180); box("till foot", (.16, .16, .015), br, P @ T(0, 0, .008), .004); pipe("till neck", [(0, 0, .01), (0, .012, .235)], .012, br, P, curve=False); box("till", (.28, .016, .20), s.plastic((24, 24, 26)), P @ T(0, 0, .24) @ rot(-24, "X"), .008, 2); k.picture("till screen", .255, .175, s.shown("screen-kitchen.png", 1.6), P @ T(0, 0, .24) @ rot(-24, "X") @ T(0, -.0095, 0)); k.frame("till frame", .285, .205, br, P @ T(0, 0, .24) @ rot(-24, "X"), .012, .024)
    [place("bar stool", T(x, y0 - .42 + r.uniform(-.05, .05), 0) @ rot(r.uniform(0, 360))) for x in (5.55, 6.6, 7.65, 8.7, 9.75)]; [place("pendant", T(x, y0 + .22, 1.98)) for x in (5.9, 7.5, 9.1, 10.5)]; [pipe("flex", [(x, y0 + .22, 2.18), (x, y0 + .22, 2.9)], .004, s.cloth((120, 40, 24), 600, .2, "flex"), curve=False, sides=8) for x in (5.9, 7.5, 9.1, 10.5)]
    slab("flap", (x0 + .0, y1, H - .055), (x0 + .55, y1 + .82, H - .012), ok, .008, long=1); slab("flap post", (x0 + .02, y1 + .74, 0), (x0 + .12, y1 + .84, H - .06), ok, .01)


RUST_ = (168, 59, 21)
PANEL = (38, 62, 58)                                                       # the green of old ships and new paint charts


def back_bar():
    """Mirrors, bottles, and a light under every shelf."""
    room("back bar"); y1 = SALOON; y0 = COUNTER["back"]; ok = s.oak(); br = s.brass(.4); a, b = 5.05, 7.62
    for x0, x1 in ((5.05, 7.62), (7.62, 10.15)):
        slab("cupboards", (x0, y0 + .03, 0), (x1, y1, .92), ok, .004); k.panelling("cupboard doors", (x1, y0 + .03), (x0, y0 + .03), .06, .90, ok, wide=.55, stile=.08, skirting=0, cap=False); slab("back counter", (x0 - .02, y0, .92), (x1, y1, .965), ok, .010, long=0); [ball("knob", .013, br, T(x, y0 - .005, .62)) for x in np.arange(x0 + .47, x1, .55)]
    g = Bag(); bays = 3; w = (b - a) / bays
    for i in range(bays + 1): x = a + i * w; g.box((.085, .10, 1.62), T(min(max(x, a + .045), b - .045), y1 - .05, .965 + .81), .006, 2, long=2); lathe("", [(.030, 0), (.036, .03), (.024, .06), (.030, .50), (.024, 1.10), (.036, 1.14), (.036, 1.20)], None, T(min(max(x, a + .045), b - .045), y1 - .13, .97), .004, 24, g)
    g.box((b - a + .10, .26, .07), T((a + b) / 2, y1 - .13, 2.62), .012, 2); g.box((b - a + .04, .16, .16), T((a + b) / 2, y1 - .08, 2.50), .006, 2); g.box((b - a + .18, .32, .03), T((a + b) / 2, y1 - .16, 2.67), .010, 2); sh = [1.32, 1.66, 2.0]
    for z in sh[:]: g.box((b - a - .04, .20, .022), T((a + b) / 2, y1 - .11, z), .004, 1, long=0)
    g.done("back bar", ok); r = random.Random(8); kinds = ["bottle, gin", "bottle, rum", "bottle, whisky", "bottle, port", "bottle, blue"]; mr = s.mirror(.5, ((0., 1.), (0., 1.)))
    for i in range(bays): k.picture("mirror", w - .08, 1.44, mr, T(a + (i + .5) * w, y1 - .012, 1.70))
    for z in [.965] + [q + .011 for q in sh]:
        x = a + .11
        while x < b - .09:
            if abs(((x - a) / w) - round((x - a) / w)) * w > .085: place(r.choice(kinds) if z > 1 else r.choice(["empty glass", "wine glass", "tankard", "bottle, port"]), T(x, y1 - (.10 if z > 1 else .20) - r.uniform(0, .03), z) @ rot(r.uniform(-40, 40)))
            x += r.uniform(.088, .12)
    for z in sh: pipe("shelf light", [(a + .06, y1 - .19, z - .014), (b - .06, y1 - .19, z - .014)], .003, s.glow((255, 160, 84), 8., "strip"), curve=False, sides=6)
    lamp("shelf light", "AREA", T((a + b) / 2, y1 - .22, 1.95) @ rot(18, "X"), 7, (1, .62, .32), b - a - .3, .05, tag="evening house"); k.letters("over the bar", "Reliaburger", .20, s.gilt(), T((a + b) / 2, y1 - .165, 2.50), "PlayfairDisplaySC-Black", .012, .003, space=1.1)
    # the hatch to the kitchen: anyone can watch
    p0, p1, z0, z1 = PASS; g = Bag(); cw = .09
    for x in (p0 - cw / 2, p1 + cw / 2): g.box((cw, .05, z1 - z0 + 2 * cw), T(x, y1 - .02, (z0 + z1) / 2), .008, 2, long=2)
    g.box((p1 - p0 + .24, .07, .10), T((p0 + p1) / 2, y1 - .03, z1 + .05), .010, 2); g.done("hatch frame", ok); slab("pass", (p0 - .05, y1 - .16, z0 - .04), (p1 + .05, y1 + IN + .22, z0), s.steel(1.), .006); pipe("ticket rail", [(p0 - .02, y1 - .06, z1 - .05), (p1 + .02, y1 - .06, z1 - .05)], .008, br, curve=False); [k.picture("ticket", .07, .15, s.paper((240, 236, 222)), T(p0 + .25 + i * .21, y1 - .07, z1 - .13) @ rot(r.uniform(-3, 3), "Y")) for i in range(5)]
    [place("burger plate", T(x, y1 + .10, z0) @ rot(q)) for x, q in ((8.05, 0), (8.45, 40))]; lathe("bell", [(0, 0), (.045, 0), (.045, .008), (.038, .012), (.030, .032), (.006, .042), (.006, .05), (0, .052)], br, T(9.35, y1 - .06, z0), .002); k.picture("plate", .42, .103, s.shown("plate-kitchen.png", rough=.3), T((p0 + p1) / 2, y1 - .07, z1 + .05)); [lamp("light in the hatch", "SPOT", T(x, y1 + .1, z1 - .02), 14, (1, .60, .28), .04, spot=110, tag="evening house") for x in (8.2, 9.2)]
    slab("shelf over the hatch", (7.7, y1 - .30, 2.22), (10.1, y1, 2.25), ok, .005, long=0); [place("firkin", T(x, y1 - .03, 2.405) @ rot(90, "X")) for x in (7.95, 8.32, 8.69)]; place("ship lantern", T(9.15, y1 - .15, 2.25)); place("rope coil", T(9.7, y1 - .16, 2.25), .75); [box("bracket", (.03, .22, .16), s.black(), T(x, y1 - .11, 2.14), .008) for x in (7.85, 8.95, 10.0)]
    place("ship bell", T(5.085, y1 - .46, 2.02)); k.picture("last orders", .30, .073, s.shown("plate-orders.png", rough=.3), T(5.32, y1 - .315, 2.55))


def tube():
    """Orders travel by air: a brass and glass pipe from the tables to the grill."""
    room("order tube"); br, gl = s.brass(.3), s.glass((236, 240, 236), .02); y = SALOON - .34; z = 2.56; L = [(10.93, 3.10, .95), (10.93, 3.10, 2.42), (10.93, 3.26, z), (10.93, y - .16, z), (10.93, y, z), (10.78, y, z), (10.0, y, z), (9.86, y + .1, z), (9.86, SALOON + .5, z)]; pipe("tube", L, .043, gl, sides=20, steps=10); acc = k.smooth(L, 10)
    for i in range(0, len(acc), 6 if not k.LIGHT else 5): p = Vector(acc[i]); d = Vector(acc[min(i + 1, len(acc) - 1)] - acc[max(i - 1, 0)]).normalized(); lathe("collar", [(.0445, -.025), (.052, -.022), (.052, .022), (.0445, .025)], br, T(*p) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4(), .003)
    M = T(10.93, 3.10, .95); lathe("mouth", [(.044, -.08), (.075, -.08), (.075, -.02), (.052, .02), (.044, .05)], br, M, .004); box("mouth plate", (.05, .20, .34), s.oak(), T(10.97, 3.10, .92), .008); lathe("capsule", [(0, -.06), (.030, -.06), (.036, -.05), (.036, .05), (.030, .06), (0, .06)], s.copper(.2), T(10.93, 4.5, z) @ rot(90, "X"), .004)


def furniture():
    room("tables and chairs"); r = random.Random(17); sit = lambda x, y, a, name="windsor": place(name, T(x, y, 0) @ rot(a))
    def round_(x, y, angles, arms=(), R_=.60):
        place("table", T(x, y, 0) @ rot(r.uniform(0, 360)))
        for i, a in enumerate(angles): q = math.radians(a); d = R_ + r.uniform(-.03, .08); sit(x + d * math.cos(q), y + d * math.sin(q), a + 90 + 180 + r.uniform(-14, 14) + 180 * 0, "windsor with arms" if i in arms else "windsor")
    (a, b, c, d, e, f, g_) = TABLES; round_(*a[:2], (60, 125, 5)); round_(*b[:2], (20, 110, 200, 290), (1,)); round_(*c[:2], (-20, 75, 165, 255), (2,)); round_(*d[:2], (40, 130, 225, 315)); round_(*e[:2], (120, 180, 240))
    place("long table", T(f[0], f[1], 0)); place("bench", T(f[0], f[1] + .66, 0)); place("long table", T(g_[0], g_[1], 0) @ rot(90)); [sit(g_[0] + sg * .66, g_[1] + q, 90 * sg + 180 + 180 + r.uniform(-8, 8)) for sg in (1, -1) for q in (-.68, 0, .68)]; sit(g_[0], g_[1] + 1.38, 0, "windsor with arms"); place("armchair", T(1.62, 3.05, 0) @ rot(-128)); place("low stool", T(1.28, 3.75, 0)); H = .75
    lay = [(a, "pint", -.12, .05), (a, "half drunk pint", .13, -.08), (a, "beer mat", .02, .20), (b, "stout", .10, .12), (b, "pint", -.15, -.02), (b, "candle", .02, -.10), (c, "pint", .12, -.05), (c, "burger plate", -.10, .10), (d, "burger plate, half eaten", .08, .06), (d, "pint", -.17, -.06), (d, "wine glass", -.04, -.20), (e, "pint", -.13, .10), (e, "stout", .08, -.12), (e, "candle", .02, .12), (f, "burger plate", -.55, .12), (f, "burger plate", .30, -.14), (f, "pint", -.30, .20), (f, "pint", .55, -.02), (f, "candle", 0, .02), (f, "cutlery jar", .86, .16), (f, "sauce", .78, .20), (g_, "candle", 0, -.45), (g_, "candle", 0, .45), (g_, "cutlery jar", .1, 0), (g_, "sauce", -.02, .06), (g_, "tankard", -.2, -.3), (g_, "pint", .22, .55)]
    for t, n, x, y in lay:
        M = T(t[0] + x, t[1] + y, H)
        if n in ("pint", "stout", "half drunk pint", "wine glass"): place("beer mat", M @ rot(r.uniform(0, 90))); M = M @ T(0, 0, .002)
        place(n, M @ rot(r.uniform(0, 360)))
    L = s.leather((40, 62, 50), "green leather"); ok = s.oak()                 # seats in the windows, and one under the television
    for x0, x1 in ((1.25, 3.62), (7.3, 10.3)): slab("window seat", (x0, 0, 0), (x1, .44, .38), ok, .006, long=0); k.panelling("window seat front", (x1, .44), (x0, .44), 0, .37, ok, wide=.6, stile=.07, skirting=.08, cap=False) if False else None; n = 2; [cushion("cushion", (x1 - x0) / n - .01, .45, .10, L, T(x0 + (i + .5) * (x1 - x0) / n, .23, .425)) for i in range(n)]
    y0, y1 = 3.32, 5.12; slab("settle", (10.52, y0, 0), (W, y1, .36), ok, .006, long=1); cushion("settle seat", .52, y1 - y0 - .02, .13, L, T(10.76, (y0 + y1) / 2, .42)); cushion("settle back", y1 - y0 - .02, .62, .13, L, T(10.93, (y0 + y1) / 2, .80) @ rot(-90) @ rot(82, "X"), .3, 1); slab("settle top", (10.86, y0 - .02, 1.12), (W, y1 + .02, 1.17), ok, .008, long=1)


def gravy():
    """The best place in the house: a basket the size of a capybara, beside the fire."""
    room("Gravy's bed"); x, y = BED; wk = s.wood((158, 118, 70), (92, 62, 34), .12, .4, "wicker", 4.); g = Bag(); rx, ry = .66, .52; n = 10; q = 40 if k.LIGHT else 160; low = lambda a: 1 - .55 * math.exp(-((math.atan2(math.sin(a + .6), math.cos(a + .6))) / .5) ** 2)      # one side is lower, so that he need not climb
    for j in range(n): z = .025 + j * .024; k.pipe("", [((rx + .035 * j / n + .008 * math.sin(20 * a + j * math.pi)) * math.cos(a), (ry + .035 * j / n + .008 * math.sin(20 * a + j * math.pi)) * math.sin(a), min(z, z * low(a) + .02)) for a in np.linspace(0, 2 * math.pi, q)], .014, None, bag=g, curve=False, sides=8)
    for i in range(20): a = i * math.pi / 10; k.pipe("", [((rx - .01) * math.cos(a), (ry - .01) * math.sin(a), 0), ((rx + .04) * math.cos(a), (ry + .04) * math.sin(a), .25 * low(a))], .010, None, bag=g, curve=False, sides=8)
    M = T(x, y, 0) @ rot(-8); g.done("basket", wk, M); w = s.wool((206, 186, 150)); cl = s.cloth((150, 46, 26), 420, .6, "tartan", (38, 58, 52), .13); m = 24 if k.LIGHT else 90
    def bed(u, v): a, t = u * 2 * math.pi, v; r_ = random.Random(1); return (math.cos(a) * t * (rx - .02), math.sin(a) * t * (ry - .02), .05 + .13 * t ** 5 * low(a) + .018 * math.sin(3 * a + 5 * t) * t + .010 * math.sin(7 * a - 4 * t) * t + .03 * (1 - t) * math.cos(2 * a))
    sheet("mattress", bed, m, m // 2, w, M, (3, .6)); 
    def over(u, v):                                                         # the blanket lies in the basket, climbs over the side and hangs down
        px, py = (u - .5) * 1.12 + .30 + .03 * math.sin(6 * v), (v - .5) * .92 - .10; q = math.hypot(px / (rx + .015), py / (ry + .015)); a = math.atan2(py / ry, px / rx); rim = .262 * low(a) + .034; inside = .098 + .13 * min(1, q) ** 5 * low(a) + .010 * math.sin(9 * u + 4 * v) + .007 * math.sin(15 * v - 6 * u); t = min(1, max(0, (q - .80) / .16)); t = t * t * (3 - 2 * t); z = inside * (1 - t) + rim * t; hang = max(0, q - 1.09)
        if hang: s_ = 1.09 + .035 * (1 - math.exp(-hang * 30)); px, py, z = px * s_ / q, py * s_ / q, max(.02, rim - hang * .62)
        return (px, py, z)
    sheet("blanket", over, m, m, cl, M, (1.12, .92), .008); k.picture("name plate", .30, .073, s.shown("plate-gravy.png", rough=.3), M @ T(.10, -.60, .13) @ rot(4, "Y")) if False else None
    k.letters("his name", "Gravy", .085, s.gilt(), M @ T(.05, -.595, .10), "PlayfairDisplaySC-Black", .010, .002); lathe("bowl", [(0, 0), (.13, 0), (.15, .012), (.125, .075), (.115, .075), (.112, .02), (0, .018)], s.enamel((226, 218, 196)), T(x + .92, y + .28, 0), .005); r = random.Random(7); g = Bag(); [g.box((.06, .035, .012), T(x + .92 + r.uniform(-.06, .06), y + .28 + r.uniform(-.06, .06), .045 + r.random() * .05) @ rot(r.uniform(0, 360)) @ rot(r.uniform(-50, 50), "X"), .005, 1) for _ in range(26)]; g.done("lettuce", s.leaf((112, 164, 58)))


def walls_():
    ok = s.oak(); gn = s.paint(PANEL, .5, "panelling", .6); room("panelling, bar"); H = 1.22; y0, y1 = FIRE; f = FRONT["windows"]; dr = FRONT["door"]
    k.panelling("panelling, left", (0, SALOON), (0, 0), 0, H, gn, [(SALOON - y1 - .24, SALOON - y0 + .24, 0, 2)]); k.panelling("panelling, front", (0, 0), (W, 0), 0, H, gn, [(f[0][0] - .06, f[0][1] + .06, 0, 2), (dr[0] - .06, dr[1] + .06, 0, 2), (f[1][0] - .06, f[1][1] + .06, 0, 2)]); w0, w1 = SIDE["bar"][0][:2]; k.panelling("panelling, right", (W, 0), (W, COUNTER["y0"]), 0, H, gn, [(w0 - .06, w1 + .06, 0, 2)])
    for a, b in ((f[0][0], f[0][1]), (f[1][0], f[1][1])): k.panelling("panelling under the window", (a - .06, 0), (b + .06, 0), 0, .78, gn, cap=True)
    k.panelling("panelling under the window", (W, w0 - .06), (W, w1 + .06), 0, .78, gn); k.panelling("panelling, back", (5.0, SALOON), (0, SALOON), 0, H, gn, [(5.0 - 4.51, 5.0 - 3.43, 0, 2), (5.0 - 3.04, 5.0 - .36, 0, 2)]); g = Bag()
    for a, b, z0, z1 in ((*q,) for q in f):                                   # window linings, inside
        for x in (a - .035, b + .035): g.box((.09, .05, z1 - z0 + .12), T(x, .015, (z0 + z1) / 2 + .03), .008, 2, long=2)
        g.box((b - a + .22, .06, .10), T((a + b) / 2, .02, z1 + .05), .010, 2); g.box((b - a + .22, .16, .035), T((a + b) / 2, .06, z0 - .01), .008, 2)
    for y in (w0 - .035, w1 + .035): g.box((.05, .09, 1.94), T(W - .015, y, 1.74), .008, 2, long=2)
    g.box((.06, w1 - w0 + .22, .10), T(W - .02, (w0 + w1) / 2, 2.67), .010, 2); g.box((.16, w1 - w0 + .22, .035), T(W - .06, (w0 + w1) / 2, .79), .008, 2); g.done("window linings", ok)
    import shell                                                            # the low beam, and what it did to people
    shell.wavy("the low beam", (.30, SALOON + .06, BEAM + .15), (3.10, SALOON + .06, BEAM + .15), .26, .30, s.beam(), 9); [shell.wavy("beam post", (x, SALOON + .065, 0), (x, SALOON + .065, BEAM), .24, .20, s.beam(), int(x * 9)) for x in (.42, 2.98)]; k.wall("over the low beam", (.45, SALOON), (2.95, SALOON), BEAM + .24, 2.3, IN, [], s.plaster((222, 204, 168), .7), s.plaster((222, 204, 168), .7)); k.picture("mind your head", .40, .098, s.shown("plate-beam.png", rough=.3), T(1.7, SALOON - .085, BEAM + .16) @ rot(1.5, "Y")); cushion("the pad Miko nailed on", .44, .16, .05, s.leather((92, 26, 20)), T(2.35, SALOON - .085, BEAM + .05) @ rot(90, "X"), .3, 0)
    room("masts"); wd = s.wood((128, 90, 58), (62, 40, 26), .2, .8, "mast", .7, .6); ir = s.iron(.5)
    for x in (4.02, 7.6):
        lathe("mast", [(0, 0), (.125, 0), (.125, .05), (.115, 1.2), (.108, 2.62), (0, 2.62)], wd, T(x, 3.7, 0), .003); [lathe("mast hoop", [(.114, -.03), (.123, -.028), (.123, .028), (.114, .03)], ir, T(x, 3.7, z), .002) for z in (.12, 1.55, 2.35)]; n = 13; pipe("rope round the mast", [((.129) * math.cos(t), .129 * math.sin(t), .62 + t / (2 * math.pi) * .026) for t in np.linspace(0, 2 * math.pi * n, n * (10 if k.LIGHT else 26))], .0125, s.cloth((150, 118, 76), 300, .2, "rope"), T(x, 3.7, 0), curve=False, sides=8); lathe("mast shelf", [(.12, 1.10), (.26, 1.10), (.27, 1.115), (.26, 1.13), (.12, 1.13)], ok, T(x, 3.7, 0), .004); place("pint", T(x + .19, 3.7 - .02, 1.13)); [pipe("hook", [(x + math.cos(a) * .11, 3.7 + math.sin(a) * .11, 1.78), (x + math.cos(a) * .17, 3.7 + math.sin(a) * .17, 1.77), (x + math.cos(a) * .185, 3.7 + math.sin(a) * .185, 1.82)], .006, s.brass(.1)) for a in (.6, 2.2, 3.9, 5.3)]
    room("on the walls, bar"); P = 1200 / 1700; w, bk, gt = s.walnut(), s.paint((22, 20, 19), .7, "black frame", .3), s.gilt()
    framed("portrait-gravy.png", .52, 0, .34, 1.82, LEFT, 1000 / 1360, gt, .05, .6); framed("voyage.png", .78, 0, 1.02, 1.92, LEFT, P, w, .045, -.7); framed("deck-scrappy.png", .52, 0, 1.62, 1.98, LEFT, .8, gt, .05, .5); framed("launch.png", .70, 0, 2.20, 1.90, LEFT, P, bk, .04, .4)
    framed("history.png", .92, 0, 6.05, 1.92, LEFT, P, w, .05, -.4); framed("wanted.png", .62, 0, 6.88, 1.82, LEFT, P, bk, .035, 1.0); framed("recipe.png", .66, 6.84, 0, 1.90, FRONT_, 1100 / 1500, s.oak(), .05, .5, False); framed("corkboard.png", .48, 4.14, 0, 1.72, FRONT_, 1.5, s.pine(), .035, -.6, False)
    place("clock", T(3.235, SALOON, 2.12)); framed("quiz.png", .42, 4.74, SALOON, 1.82, BACK, .8, bk, .03, -1.); framed("mariners.png", .56, W, .46, 1.76, RIGHT, P, bk, .035, .7); framed("menu.png", .56, 4.72, SALOON - .02, 2.45, BACK, 1500 / 1050, s.oak(), .035, .3, False) if False else None
    [picture_light(0, yy, z, LEFT) for yy, z in ((.34, 2.20), (1.02, 2.42), (1.62, 2.36), (2.20, 2.36), (6.05, 2.50), (6.88, 2.22))]; picture_light(6.84, 0, 2.34, FRONT_); picture_light(4.14, 0, 2.05, FRONT_); picture_light(4.74, SALOON, 2.10, BACK); picture_light(W, .46, 2.12, RIGHT)
    name_board(); neon()
    x, y, z = TV; M = T(x, y, z) @ rot(RIGHT); box("television", (1.47, .045, .85), s.plastic((14, 14, 15)), M @ T(0, -.10, 0), .008, 2); k.picture("the match", 1.44, .81, s.shown("tv.png", 1.5), M @ T(0, -.1235, 0)); box("bracket", (.4, .08, .3), s.black(), M @ T(0, -.04, 0), .005); k.frame("frame of ship's timber", 1.49, .87, s.beam(), M @ T(0, -.095, 0), .10, .085); lamp("light of the match", "AREA", M @ T(0, -.16, 0) @ rot(90, "X"), 9, (.62, .92, .66), 1.4, .8, tag="evening house night"); box("television light", (.012, .003, .004), s.glow((255, 60, 40), 4., "led"), M @ T(.66, -.142, -.415), .001)
    [place("wall lantern", T(*p) @ rot(a)) for p, a in (((0, 2.60, 1.98), LEFT), ((0, 7.25, 1.98), LEFT), ((W, 3.05, 1.98), RIGHT) if False else ((W, 5.32, 2.0), RIGHT), ((4.48, 0, 2.0), FRONT_) if False else ((6.95, 0, 2.5), FRONT_), ((3.92, 0, 2.4), FRONT_))]
    room("chandeliers"); [place("chandelier", T(x, 3.7, 2.135) @ rot(q), .92) for x, q in ((2.35, 10), (5.82, 30), (9.05, 5))]; [box("hook", (.03, .03, .08), s.black(), T(x, 3.7, 2.64), .006) for x in (2.35, 5.82, 9.05)]; [place("block and tackle", T(x, y, 2.70) @ rot(q), .8) for x, y, q in ((.55, 6.6, 20), (10.3, .75, 70))]
    with prop("oar"): g = Bag(); things.stick(g, (0, 0, 0), (3.2, 0, 0), [(.016, 0), (.022, .05), (.024, .3), (.020, .7), (.018, 1)]); g.box((.75, .13, .016), T(3.45, 0, 0), .008, 2, long=0); g.done("oar", s.wood((188, 142, 92), (128, 84, 48), .4, .5, "oar", 1.)); [lathe("oar band", [(.0245, -.05), (.0255, -.05), (.0255, .05), (.0245, .05)], s.paint(RUST_, .5), T(x, 0, 0) @ rot(90, "Y"), 0) for x in (2.6, 2.75)]
    place("oar", T(.9, 1.86, 2.70) @ rot(3)); place("oar", T(5.4, 1.95, 2.70) @ rot(-3)); [pipe("rope", [(x, y - .05, 2.90), (x, y - .03, 2.70), (x, y, 2.672), (x, y + .03, 2.70), (x, y + .05, 2.90)], .008, s.cloth((150, 118, 76), 300, .2, "rope"), sides=8) for x, y in ((1.6, 1.9), (3.6, 1.98), (6.0, 1.92), (8.0, 1.8))]
    box("smart dial, plate", (.10, .012, .10), s.brass(.2), T(4.52, .006 + .03, 1.42), .004); lathe("smart dial", [(0, 0), (.034, 0), (.036, .006), (.034, .016), (0, .017)], s.plastic(), T(4.52, .045, 1.42) @ rot(-90, "X"), .002); lathe("smart ring", [(.037, 0), (.040, 0), (.040, .004), (.037, .004)], s.glow((255, 150, 72), 8., "smart dial"), T(4.52, .043, 1.42) @ rot(-90, "X"), 0)


def name_board():
    """A ship carries her name on her stern. This house carries it on the great beam, and it is the first thing one sees."""
    room("name board"); X, Y, Zb = 5.52, 3.7 - .16, 2.765; w = 3.05; ink, g = s.paint((20, 30, 34), .7, "name board", .35), s.gilt(); board = Bag(); board.box((w, .035, .262), T(0, 0, 0), .012, 2, long=0); [board.box((.05, .05, .29), T(q * (w / 2 - .01), -.004, 0), .012, 2, long=2) for q in (1, -1)]; M = T(X, Y - .012, Zb); board.done("name board", ink, M)
    for z in (.112, -.112): pipe("gilt line", [(-w / 2 + .06, -.020, z), (w / 2 - .06, -.020, z)], .006, g, M, curve=False, sides=10)
    k.letters("the name of the house", "RELIABURGER", .232, g, M @ T(0, -.024, -.004), "PlayfairDisplaySC-Black", .022, .004, space=1.16)
    for q in (1, -1):                                                       # a wave at each end, carved
        for r_, n in ((.052, 2.2), (.030, 1.6)): pipe("wave", [(q * (w / 2 - .17) + q * math.cos(t) * r_ * (1 - t / 16), -.026, math.sin(t) * r_ * (1 - t / 16) - .01) for t in np.linspace(0, 2 * math.pi * n * .75, 40)], .0075, g, M, curve=False, sides=8, taper=.5)
    lamp("light on the name", "AREA", T(X, Y - .42, Zb + .10) @ rot(-68, "X") @ rot(180, "Z") if False else k.aim((X, Y - .55, Zb + .13), (X, Y, Zb - .02)), 7, (1, .74, .46), w * .9, .03, tag="evening house night"); br = s.brass(.4); box("trough light", (w * .92, .022, .022), br, T(X, Y - .56, Zb + .15), .004); [pipe("arm", [(X + q, Y - .56, Zb + .16), (X + q, Y - .3, Zb + .19), (X + q, Y + .01, Zb + .15)], .006, br) for q in (-1.2, 0, 1.2)]


def neon():
    """The one new sign in the room: a burger, bent from glass tube by hand."""
    room("neon"); M = T(10.56, SALOON - .05, 2.42); o, gr, rd = s.glow((255, 120, 44), 7., "neon"), s.glow((120, 255, 150), 5., "neon"), s.glow((255, 70, 60), 6., "neon"); bun = [(-.17, 0, .02)] + [(-.17 * math.cos(t), 0, .02 + .13 * math.sin(t)) for t in np.linspace(.15, math.pi - .15, 14)] + [(.17, 0, .02), (-.17, 0, .02)]; pipe("neon", bun, .0065, o, M, curve=False, sides=10); pipe("neon", [(-.18 + .03 * i, 0, -.012 + (.012 if i % 2 else -.004)) for i in range(13)], .0055, gr, M, sides=10); pipe("neon", [(-.175, 0, -.045), (.175, 0, -.045), (.175, 0, -.065), (-.175, 0, -.065), (-.175, 0, -.045)], .0055, rd, M, curve=False, sides=10); pipe("neon", [(-.17, 0, -.09), (.17, 0, -.09), (.16, 0, -.13), (.13, 0, -.145), (-.13, 0, -.145), (-.16, 0, -.13), (-.17, 0, -.09)], .0065, o, M, curve=False, sides=10); [pipe("neon", [(x, 0, z), (x + .018, 0, z + .008)], .005, s.glow((255, 236, 200), 6., "neon"), M, curve=False, sides=8) for x, z in ((-.08, .08), (-.01, .115), (.06, .075), (.0, .06))]
    box("neon board", (.46, .012, .40), s.pane((200, 210, 210)), M @ T(0, .022, 0), .004); [pipe("standoff", [(x, .045, z), (x, -.002, z)], .004, s.chrome(), M, curve=False, sides=8) for x in (-.2, .2) for z in (-.17, .17)]; box("transformer", (.12, .05, .05), s.black(), M @ T(.12, .02, .25), .005); lamp("neon light", "AREA", M @ T(0, -.03, 0) @ rot(90, "X"), 4, (1, .45, .20), .3, .3, tag="evening house night day")


def back_room():
    room("back room"); ok = s.paint(PANEL, .5, "panelling", .6); [picture_light(0, yy, 2.45, LEFT) for yy in (8.55, 9.25, 9.95, 10.65)]; picture_light(3.3, 9.5, 2.48, RIGHT, .5); H = 1.22; k.panelling("panelling", (0, 11.5), (0, SALOON + IN), 0, H, ok); k.panelling("panelling", (3.3, 11.5), (0, 11.5), 0, H, ok); k.panelling("panelling", (3.3, SALOON + IN), (3.3, 11.5), 0, H, ok); P = 1200 / 1700; w, bk = s.walnut(), s.paint((22, 20, 19), .7, "black frame", .3)
    framed("sreday.png", .80, 0, 8.55, 1.95, LEFT, P, w, .045, .4); framed("llmday.png", .80, 0, 9.25, 1.95, LEFT, P, w, .045, -.5); framed("platformday.png", .80, 0, 9.95, 1.95, LEFT, P, w, .045, .3); framed("conf42.png", .80, 0, 10.65, 1.95, LEFT, P, w, .045, .8); framed("chart.png", .92, 3.3, 9.5, 1.92, RIGHT, 2000 / 1400, s.gilt(), .06, .3); place("wheel", T(1.65, 11.47, 2.02)); [place("wall lantern", T(x, 11.5, 2.0)) for x in (.55, 2.75)]; [place("wall lantern", T(3.3, y, 2.0) @ rot(RIGHT)) for y in (8.35, 10.75)]
    for y in (8.85, 10.25): place("pendant", T(1.65, y, 1.92)); pipe("flex", [(1.65, y, 2.12), (1.65, y, 2.9)], .004, s.cloth((120, 40, 24), 600, .2, "flex"), curve=False, sides=8)


def hall():
    room("hall"); ok = s.paint(PANEL, .5, "panelling", .6); k.panelling("panelling", (3.45, SALOON + IN), (3.45, D), 0, 1.22, ok, [(12.02 - 7.75, 12.93 - 7.75, 0, 2.1), (13.47 - 7.75, 14.38 - 7.75, 0, 2.1)]) if False else k.panelling("panelling", (3.45, D), (3.45, SALOON + IN), 0, 1.22, ok, [(D - 12.93, D - 12.02, 0, 2.1), (D - 14.38, D - 13.47, 0, 2.1)]); P = 1200 / 1700; bk = s.paint((22, 20, 19), .7, "black frame", .3)
    framed("mariners.png", .72, 3.45, 8.5, 1.85, LEFT, P, bk, .04, .5); framed("quiz.png", .66, 3.45, 9.4, 1.85, LEFT, .8, bk, .035, -.5); framed("chart.png", .60, 3.45, 10.5, 1.9, LEFT, 2000 / 1400, s.walnut(), .045, .4); [k.picture("door plate", .30, .073, s.shown(f"plate-{n}.png", rough=.3), T(3.45 + .004, y, 2.27) @ rot(LEFT)) for n, y in (("women", 12.475), ("men", 13.925))]
    for y in (9.0, 11.6): place("wall lantern", T(3.45, y, 2.05) @ rot(LEFT))
    place("pendant", T(4.4, 13.5, 2.1)); pipe("flex", [(4.4, 13.5, 2.3), (4.4, 13.5, 3.0)], .004, s.cloth((120, 40, 24), 600, .2, "flex"), curve=False, sides=8); [pipe("coat hook", [(3.46, y, 1.40), (3.53, y, 1.39), (3.55, y, 1.44)], .007, s.brass(.1)) for y in (11.05, 11.2, 11.35, 11.5)]


def toilets():
    """Two small rooms with high cisterns and a chain."""
    wh, br, dk = s.china(), s.brass(.3), s.wood((90, 48, 28), (44, 22, 14), .7, .4, "seat"); tl, tr = s.glazed((206, 214, 204), (.15, .075), "toilet tile"), s.glazed(RUST_, (.15, .15), "border tile", 0.); room("toilets")
    with prop("wc"):
        lathe("pan", [(0, 0), (.13, 0), (.14, .02), (.10, .10), (.11, .20), (.17, .34), (.19, .39), (.165, .395), (.13, .30), (0, .22)], wh, T(0, -.30, 0), .01, squash=1.25); lathe("seat", [(.12, .395), (.185, .395), (.195, .405), (.185, .42), (.13, .42), (.12, .395)], dk, T(0, -.30, 0), .006, squash=1.25); box("back", (.18, .16, .30), wh, T(0, -.09, .22), .03, 3); box("cistern", (.46, .20, .30), wh, T(0, -.105, 1.98), .02, 3); box("cistern lid", (.49, .22, .03), dk, T(0, -.108, 2.145), .008); pipe("flush pipe", [(0, -.06, 1.85), (0, -.05, 1.6), (0, -.05, .5), (0, -.09, .36)], .019, br); pipe("chain", [(.19, -.16, 1.96), (.19, -.16, 1.35)], .003, br, curve=False); lathe("pull", [(0, 0), (.012, .005), (.017, .04), (.011, .08), (0, .085)], wh, T(.19, -.16, 1.265))
        k.letters("maker", "Old Faithful", .045, s.plain((60, 90, 130), .3, "blue print"), T(0, -.2065, 1.98), "IMFeENit28P", .0005, 0)
    with prop("basin"): lathe("basin", [(0, -.02), (.10, -.02), (.21, .08), (.225, .10), (.205, .105), (.19, .08), (.09, .01), (0, .01)], wh, T(0, -.24, .78), .01, squash=.85); box("splash", (.46, .03, .20), wh, T(0, -.015, .93), .01, 2); [(lathe("tap", [(0, 0), (.014, 0), (.014, .05), (.02, .055), (.02, .065), (0, .07)], br, T(x, -.07, .88), .002), pipe("spout", [(x, -.07, .92), (x, -.12, .93), (x, -.14, .90)], .009, br)) for x in (-.11, .11)]; pipe("waste", [(0, -.24, .77), (0, -.24, .55), (0, -.10, .50), (0, 0, .50)], .018, br)
    for y0, y1, men in ((11.65, 13.05, 0), (13.17, D, 1)):
        for a, b in (((.012, y1), (.012, y0)), ((0, y0 + .012), (3.3, y0 + .012)), ((3.3, y1 - .012), (0, y1 - .012))):
            hs = []; k.wall("tiles", b, a, 0, 1.45, .012, hs, tl, tl); k.wall("tile border", b, a, 1.45, 1.60, .014, [], tr, tr)
        m = (y0 + y1) / 2; place("wc", T(.0, m, 0) @ rot(LEFT)); slab("partition", (1.25, y0, .1), (1.29, y0 + .42, 2.05), dk, .004); slab("partition", (1.25, y1 - .34, .1), (1.29, y1, 2.05), dk, .004); k_ = T(1.27, y0 + .42, .1); import shell; shell.door(k_ @ rot(90), .62, 1.95, dk, False, -58, thick=.035, plate=False); place("basin", T(2.0, y0, 0) @ rot(180) if not men else T(1.85, y0, 0) @ rot(180)); k.frame("mirror frame", .42, .56, br, T(2.0 if not men else 1.85, y0 + .02, 1.55) @ rot(180), .03, .03); k.picture("mirror", .42, .56, s.mirror(), T(2.0 if not men else 1.85, y0 + .018, 1.55) @ rot(180)); place("wall lantern", T(2.5, y0, 2.15) @ rot(180), .85); pipe("towel rail", [(2.35, y0 + .06, 1.05), (2.75, y0 + .06, 1.05)], .008, br, curve=False); [pipe("rail foot", [(x, y0 - .01, 1.05), (x, y0 + .06, 1.05)], .009, br, curve=False) for x in (2.37, 2.73)]; box("towel", (.26, .02, .42), s.cloth((214, 206, 184), 500, .4, "towel"), T(2.55, y0 + .062, .85), .008)
        if men: box("urinal", (.40, .30, .75), wh, T(2.55, y1 - .15, .78), .06, 4); box("urinal bowl", (.28, .08, .42), s.china((214, 210, 200)), T(2.55, y1 - .285, .78), .04, 4)
        lamp("toilet light", "AREA", T(1.6, m, 2.9), 14, (1, .80, .60), .5, tag="evening house day")


def outside():
    """What hangs on the front: the sign, two lanterns, the flowers, and swan-neck lamps for the golden name."""
    room("outside, front, signs"); ir = s.black(); br = s.brass(.4)
    for x in (1.35, 3.2, 4.55, 6.45, 7.8, 9.65): pipe("swan neck", [(x, -OUT - .1, 3.40), (x, -OUT - .16, 3.62), (x, -OUT - .42, 3.70), (x, -OUT - .56, 3.56), (x, -OUT - .56, 3.48)], .010, br); lathe("shade", [(.018, .10), (.03, .09), (.085, .02), (.088, .012), (.080, .015), (.026, .08), (.014, .088)], s.enamel((40, 74, 62), .9), T(x, -OUT - .56, 3.39) @ rot(-24, "X"), .002); lamp("light on the name", "SPOT", k.aim((x, -OUT - .56, 3.42), (x, -OUT - .02, 2.85)), 26, (1, .74, .46), .03, spot=120, soft=.8, tag="evening night"); k.ball("bulb", .022, s.glow((255, 200, 130), 14., "small bulb"), T(x, -OUT - .56, 3.42), seg=8)
    lamp("light at the door", "AREA", T(5.5, -OUT - .1, 2.55), 16, (1, .70, .42), 1.2, .2, tag="evening night")
    y = -OUT; sg = s.shown("sign.png", rough=.45); X = 5.5; Zs = 4.62
    pipe("sign arm", [(X, y, Zs + .62), (X, y - 1.12, Zs + .62)], .018, ir, curve=False); pipe("sign scroll", [(X, y, Zs + .95), (X, y - .25, Zs + .88), (X, y - .50, Zs + .66)], .012, ir); pipe("sign scroll", [(X, y, Zs + .30), (X, y - .20, Zs + .36), (X, y - .34, Zs + .60)], .012, ir); [pipe("sign ring", [(X, y - q, Zs + .62), (X, y - q, Zs + .50)], .008, ir, curve=False) for q in (.32, .96)]; g = s.gilt()
    box("sign board", (.05, .86, 1.09), s.paint((22, 30, 28), .6, "pub front"), T(X, y - .64, Zs - .05), .012, 2); [k.picture("sign", .80, 1.018, sg, T(X + q * .027, y - .64, Zs - .05) @ rot(q * 90)) for q in (1, -1)]; k.frame("sign frame", .80, 1.03, g, T(X, y - .64, Zs - .05) @ rot(90), .035, .075)
    for x in (4.15, 6.85): pipe("lantern arm", [(x, y, 3.92), (x, y - .30, 4.10), (x, y - .58, 4.02), (x, y - .62, 3.90)], .013, ir); place("street lantern", T(x, y - .62, 3.42), 1.05)
    for x in (.46, 3.98, 6.98, 10.55): pipe("basket arm", [(x, y - .1, 2.88), (x, y - .40, 2.92)], .010, ir, curve=False); place("hanging basket", T(x, y - .40, 2.48) @ rot(x * 77))
    for x in (4.05, 6.95): place("barrel", T(x, y - .42, 0)); place("pot plant", T(x, y - .42, .86), .9)
    room("street"); place("bench", T(2.2, y - .55, 0)); place("table", T(9.4, y - .95, 0)); [place("windsor", T(9.4 + sg_ * .66, y - .95, 0) @ rot(-90 * sg_ + 180)) for sg_ in (1, -1)] if False else None; M = T(7.55, y - 1.0, 0) @ rot(-14)
    for q in (1, -1): framed("menu.png", .66, *(M @ T(0, 0, 0)).translation, 0, 0, .7) if False else None; box("board", (.62, .025, 1.0), s.oak(), M @ T(0, q * .16, .49) @ rot(q * 16, "X"), .008); k.picture("menu", .54, .78, s.shown("recipe.png"), M @ T(0, q * .16, .52) @ rot(q * 16, "X") @ T(0, .0135, 0) @ rot(180) if q > 0 else M @ T(0, -.16, .52) @ rot(-16, "X") @ T(0, -.0135, 0))


def build():
    room("lights"); q = lamp("the room itself", "AREA", T(5.5, 3.8, 2.56), 55, (1, .78, .56), 9.5, 6.4, tag="evening house"); q.visible_camera = q.visible_glossy = q.visible_transmission = False      # what walls, tables and faces would send back
    things.build(); armchair(); piano(); walls_(); fireplace(); counter(); back_bar(); tube(); furniture(); gravy(); (k.LIGHT or __import__("canon").guest()); room("piano"); place("piano", T(PIANO[0] - .03, PIANO[1], 0) @ rot(LEFT)); place("piano stool", T(1.18, PIANO[1] + .05, 0)); back_room(); hall(); toilets(); outside()
