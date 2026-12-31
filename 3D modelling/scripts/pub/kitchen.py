# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The kitchen, where the robot cooks: the furnace, the range, the grill at the hatch, and a rack of spare hands."""
import math, random
import numpy as np
from mathutils import Vector, Matrix

import kit as k, stuff as s, things
from kit import T, rot, Bag, room, prop, place, box, slab, lathe, pipe, ball, lamp, wall
from plan import *

LEFT, RIGHT, BACK, FRONT_ = 90, -90, 0, 180
X0, X1, Y0, Y1 = 5.70, 11.0, 7.75, 14.6
RUST, ORANGE, GREEN = (168, 59, 21), (244, 148, 99), (38, 62, 58)
cos, sin, pi = math.cos, math.sin, math.pi


def arched(g, x0, x1, z0, z1, cx, r, sill, spring, y, rise=1., n=None):
    """A flat front (facing -y) with an arched hole in it."""
    n = n or (10 if k.LIGHT else 28); q = lambda a, b, c, d: g.quad([(a, y, c), (b, y, c), (b, y, d), (a, y, d)], [(a, c), (b, c), (b, d), (a, d)], .5)
    q(x0, cx - r, z0, z1); q(cx + r, x1, z0, z1)
    if sill > z0: q(cx - r, cx + r, z0, sill)
    for i in range(n): a, b = (pi - pi * j / n for j in (i, i + 1)); xa, xb = cx + r * cos(a), cx + r * cos(b); za, zb = spring + r * rise * sin(a), spring + r * rise * sin(b); g.quad([(xa, y, za), (xb, y, zb), (xb, y, z1), (xa, y, z1)], [(xa, za), (xb, zb), (xb, z1), (xa, z1)], .5)


def tunnel(g, cx, r, sill, spring, y0, y1, rise=1.):
    """The inside of that hole, going back from y0 to y1, and its end."""
    n = 10 if k.LIGHT else 28; line = [(cx - r, sill), (cx - r, spring)] + [(cx + r * cos(a), spring + r * rise * sin(a)) for a in np.linspace(pi, 0, n + 1)[1:-1]] + [(cx + r, spring), (cx + r, sill), (cx - r, sill)]; u = 0
    for (a, za), (b, zb) in zip(line, line[1:]): L = math.hypot(b - a, zb - za); g.quad([(a, y0, za), (a, y1, za), (b, y1, zb), (b, y0, zb)][::-1], [(u, y0), (u, y1), (u + L, y1), (u + L, y0)][::-1], .5); u += L
    top = spring + r * rise; g.quad([(cx - r, y1, sill), (cx + r, y1, sill), (cx + r, y1, top), (cx - r, y1, top)], [(cx - r, sill), (cx + r, sill), (cx + r, top), (cx - r, top)], .5)


def furnace():
    """Old Reliable: bricks, an iron mouth, a copper hood. It has not gone out since anybody can remember."""
    M = T(8.5, Y1, 0); room("furnace"); b, f, ir, co, br, st = s.brick("red"), s.brick("fire"), s.iron(.5, .3, .8), s.copper(.35), s.brass(.35), s.stone((120, 110, 96), .2, "hearth", 1.); w, d, H = 1.45, 1.35, 1.92; r = random.Random(12)
    g = Bag(); 
    # the front in two storeys: the wood below, the fire above
    arched(g, -w, w, 0, .78, 0, .56, .05, .42, -d, .42); arched(g, -w, w, .78, H, 0, .56, .86, 1.16, -d, .78); [g.quad(p, [(q[1], q[2]) for q in p], .5) for p in ([(w, -d, 0), (w, 0, 0), (w, 0, H), (w, -d, H)], [(-w, 0, 0), (-w, -d, 0), (-w, -d, H), (-w, 0, H)])]; g.done("furnace", b, M)
    g = Bag(); tunnel(g, 0, .56, .86, 1.16, -d, -.18, .78); g.done("furnace, inside", f, M); g = Bag(); tunnel(g, 0, .56, .05, .42, -d, -.45, .42); g.done("wood store", b, M)
    box("sill", (1.62, .22, .07), st, M @ T(0, -d - .05, .819), .012); box("foot", (2 * w + .08, .10, .10), st, M @ T(0, -d - .03, .05), .012); box("shelf", (2 * w + .16, d + .10, .08), st, M @ T(0, -d / 2 - .03, H + .02), .014)
    for rr, z0, sp, rise, n in ((.62, .90, 1.16, .80, 15), ):                   # a ring of bricks on their ends round the mouth
        g = Bag(); [g.box((.075, .05, .19), T((rr + .035) * cos(a), -d - .008, sp + (rr * rise + .06) * sin(a)) @ rot(90 - math.degrees(a), "Y"), .006, 2) for a in np.linspace(.04, pi - .04, 23)]; g.done("ring of bricks", s.brick("london"), M)
    fr = [(-.56, 1.16)] + [(.56 * cos(a), 1.16 + .56 * .78 * sin(a)) for a in np.linspace(pi, 0, 24)][1:-1] + [(.56, 1.16)]; pipe("iron mouth", [(-.56, -d - .02, .87)] + [(x, -d - .02, z) for x, z in fr] + [(.56, -d - .02, .87)], .024, ir, M, curve=False, flat=1.)
    # two iron doors, one standing open
    for sg, turn in ((1, 0), (-1, 118)):
        D = M @ T(sg * .55, -d - .035, 0) @ rot(turn * -sg); g = Bag(); n = 12; pts = [(0, .88)] + [(-sg * .54 * (1 - cos(a)) if False else sg * (-.545 + .545 * cos(a)), 1.16 + .43 * sin(a)) for a in np.linspace(0, pi / 2, n)] + [(-sg * .545, .88)]
        for (xa, za), (xb, zb) in zip(pts[1:-1], pts[2:-1]):
            for y, fl in ((-.018, sg > 0), (.018, sg < 0)): q = [(xa, y, .88), (xb, y, .88), (xb, y, zb), (xa, y, za)]; q = q if not fl else q[::-1]; g.quad(q, None, .5)
        g.done("furnace door", ir, D); pipe("door edge", [(0, 0, .88), (0, 0, 1.16)] + [(x, 0, z) for x, z in pts[2:-1]] + [(-sg * .545, 0, .88), (0, 0, .88)], .016, ir, D, curve=False); [pipe("hinge", [(0, -.03, z), (-sg * .36, -.03, z)], .014, ir, D, curve=False) for z in (.98, 1.18)]; [ball("rivet", .013, ir, D @ T(-sg * (.06 + .1 * i), -.045, z), seg=6) for i in range(4) for z in (.98, 1.18)]
        lathe("mica window", [(0, 0), (.075, 0), (.075, .006), (0, .008)], s.glow((255, 116, 30), 9., "mica"), D @ T(-sg * .30, -.018, 1.32) @ rot(90, "X"), 0); lathe("window ring", [(.070, 0), (.098, 0), (.100, .012), (.074, .016), (.070, 0)], br, D @ T(-sg * .30, -.018, 1.32) @ rot(90, "X"), .003); [pipe("window bar", [(-sg * .30 + x, -.035, 1.25), (-sg * .30 + x, -.035, 1.39)], .005, br, D, curve=False, sides=8) for x in (-.03, .03)]; pipe("door handle", [(-sg * .47, -.02, 1.05), (-sg * .47, -.075, 1.06), (-sg * .47, -.075, 1.20), (-sg * .47, -.02, 1.21)], .011, br, D)
    c = Bag()
    for i in range(50 if k.LIGHT else 190): p = (r.uniform(-.48, .48), r.uniform(-.75, -.25), .90 + r.random() * .10); q = r.uniform(.03, .065); c.box((q, q * r.uniform(.7, 1.2), q * .8), T(*p) @ rot(r.uniform(0, 360)) @ rot(r.uniform(0, 90), "X"), q * .3, 1)
    c.done("coals", s.ember(), M); bark = s.wood((70, 50, 38), (24, 17, 13), 0., .3, "logs", 1.5); [lathe("log", [(0, -.3), (.05, -.3), (.056, .28), (0, .3)], bark, M @ T(q * .2, -.46 + abs(q) * .07, 1.02 + .05 * (q == 0)) @ rot(q * 18) @ rot(90, "Y"), .01) for q in (-1, 0, 1)]
    [things.flame_at(M @ T(r.uniform(-.38, .38), -.45 + r.uniform(-.12, .12), .98), r.uniform(.22, .46), r.uniform(.035, .06), 1, i + 40) for i in range(13)]; lamp("furnace light", "POINT", M @ T(0, -.62, 1.22), 46, (1, .40, .13), .14); lamp("furnace glow", "SPOT", M @ T(0, -d + .06, 1.22) @ rot(90, "X") @ rot(8, "X"), 60, (1, .42, .15), .3, spot=130, soft=.9)
    logs = Bag(); [lathe("", [(0, 0), (.055 * q, 0), (.058 * q, .5), (0, .5)], None, T(-.46 + i * .115 + (j % 2) * .055, -1.28, .11 + j * .098) @ rot(-90, "X"), .006, 14, logs) for j in range(4) for i in range(9 - j % 2) for q in (r.uniform(.8, 1.02),) if abs(-.46 + i * .115) < .50 - max(0, j - 2) * .09]; logs.done("firewood", s.wood((186, 142, 94), (112, 76, 48), 0., .2, "cut wood", 1.2), M)
    # the hood, the plate with its name, the chimney
    g = Bag(); a0, a1, z0, z1 = (1.30, d + .16), (.42, .60), H + .06, 3.02; lo = [(-a0[0], -a0[1]), (a0[0], -a0[1]), (a0[0], 0), (-a0[0], 0)]; hi = [(-a1[0], -a1[1] - .1), (a1[0], -a1[1] - .1), (a1[0], 0), (-a1[0], 0)]; m_ = 10
    for i in (0, 1, 3):
        j = (i + 1) % 4; P = np.array([[np.array((*(np.array(lo[i]) * (1 - u) + np.array(lo[j]) * u), 0)) * (1 - e(t)) + np.array((*(np.array(hi[i]) * (1 - u) + np.array(hi[j]) * u), 0)) * e(t) + np.array((0, 0, z0 + .16 + (z1 - z0 - .16) * t)) for u in (0, 1)] for e in (lambda t: 1 - (1 - t) ** 1.9,) for t in np.linspace(0, 1, m_)]); g.grid(P, np.stack(np.broadcast_arrays(np.array([0., 2.])[None], np.linspace(0, 1, m_)[:, None]), -1))
    g.done("copper hood", co, M); box("hood band", (2 * a0[0] + .03, a0[1] + .015, .17), co, M @ T(0, -a0[1] / 2, z0 + .08), .008); [pipe("hood rail", [(-a0[0] - .02, -a0[1] - .02, z), (a0[0] + .02, -a0[1] - .02, z)], .010, br, M, curve=False) for z in (z0 + .015, z0 + .155)]; [ball("rivet", .010, br, M @ T(x, -a0[1] - .008, z0 + .085), seg=6) for x in np.linspace(-a0[0] + .06, a0[0] - .06, 9) if abs(x) > .45]
    box("name plate", (.98, .014, .15), s.paint((20, 30, 34), .7, "name board", .35), M @ T(0, -a0[1] - .010, z0 + .085), .005); k.letters("its name", "Old Reliable", .125, s.gilt(), M @ T(0, -a0[1] - .022, z0 + .088), "PlayfairDisplaySC-Black", .010, .002); pipe("rail under the hood", [(-1.2, -d - .09, 1.83), (1.2, -d - .09, 1.83)], .011, br, M, curve=False); [pipe("rail foot", [(q, -d + .02, 1.83), (q, -d - .09, 1.83)], .011, br, M, curve=False) for q in (-1.12, 1.12)]
    # a copper boiler beside it, gauges, valves: the hot water of the whole house
    B = M @ T(-1.86, -.42, 0); lathe("boiler", [(0, .30), (.20, .30), (.27, .36), (.27, 1.72), (.20, 1.84), (.06, 1.90), (.05, 1.96), (0, 1.96)], co, B, .03); [lathe("band", [(.272, z - .02), (.281, z - .02), (.281, z + .02), (.272, z + .02)], br, B, .002) for z in (.46, 1.03, 1.60)]; [pipe("leg", [(.2 * cos(a), .2 * sin(a), .33), (.25 * cos(a), .25 * sin(a), 0)], .018, ir, B, curve=False) for a in (.8, 2.4, 3.9, 5.5)]
    pipe("pipe", [(0, 0, 1.95), (0, 0, 2.42), (.10, .10, 2.52), (.42, .10, 2.52), (.56, .10, 2.40), (.56, .10, 2.02)], .020, co, B); pipe("pipe", [(.27, .10, .62), (.42, .10, .62)], .020, co, B, curve=False); pipe("pipe up", [(0, 0, 2.4), (-.12, .2, 2.62), (-.12, .3, 3.0)], .016, br, B)
    def gauge(G, rr=.075): lathe("gauge", [(0, 0), (rr, 0), (rr + .006, .01), (rr + .006, .035), (rr - .006, .042), (rr - .008, .030), (0, .030)], br, G @ rot(90, "X"), .003); k.picture("dial", 1.62 * rr, 1.62 * rr, s.shown("clock.png", rough=.3), G @ T(0, -.032, 0)); pipe("needle", [(0, -.036, 0), (rr * .6 * cos(.9), -.036, rr * .6 * sin(.9))], .002, s.plain(RUST, .5, "needle"), G, curve=False, sides=6)
    gauge(B @ T(0, -.272, 1.32)); gauge(B @ T(0, -.272, .75), .055); gauge(M @ T(-1.05, -d - .002, 1.45), .085); gauge(M @ T(1.05, -d - .002, 1.45), .085)
    for x, z, a in ((-1.05, 1.08, 20), (1.05, 1.08, 50)): V = M @ T(x, -d - .002, z); pipe("valve stem", [(0, 0, 0), (0, -.09, 0)], .010, br, V, curve=False); k.pipe("valve wheel", [(.072 * cos(t), -.09, .072 * sin(t)) for t in np.linspace(0, 2 * pi, 28)], .008, s.enamel(RUST), V, curve=False); [pipe("spoke", [(0, -.09, 0), (.07 * cos(t), -.09, .07 * sin(t))], .005, s.enamel(RUST), V, curve=False, sides=6) for t in (math.radians(a), math.radians(a) + 2.09, math.radians(a) + 4.19)]
    for x in (-1.05, 1.05): pipe("pipe on the front", [(x, -d - .03, 1.12), (x, -d - .03, 1.36)], .012, br, M, curve=False); pipe("pipe on the front", [(x, -d - .03, .2), (x, -d - .03, 1.02)], .012, br, M, curve=False)
    pipe("peel", [(1.30, -d - .10, .02), (1.36, -d + .02, 1.62)], .014, s.pine(), M, curve=False); box("peel blade", (.30, .012, .40), s.pine(), M @ T(1.375, -d + .035, 1.78) @ rot(-4, "X"), .005); pipe("poker", [(1.18, -d - .12, .02), (1.20, -d + .02, 1.25)], .008, ir, M, curve=False)
    box("smart dial", (.10, .02, .10), s.plastic(), M @ T(1.28, -d - .012, 1.22), .01); k.picture("smart dial", .08, .08, s.shown("screen-kitchen.png", 1.4), M @ T(1.28, -d - .024, 1.22))


def pans():
    ir, co, st, br = s.iron(.35, .4, .5), s.copper(.25), s.steel(.35), s.brass(.2)
    with prop("frying pan"): lathe("pan", [(0, 0), (.105, 0), (.135, .042), (.139, .042), (.110, -.004), (0, -.004)], ir, T(0, 0, .005), .004); pipe("handle", [(.130, 0, .036), (.20, 0, .058), (.33, 0, .062)], .011, ir, flat=.45)
    for n, r, h, m in (("copper pan", .10, .10, co), ("small copper pan", .075, .08, co), ("big copper pan", .135, .13, co), ("steel pan", .11, .12, st)):
        with prop(n): lathe("pan", [(0, 0), (r - .006, 0), (r, .008), (r, h), (r + .006, h + .003), (r - .004, h + .002), (r - .004, .008), (0, .004)], m, None, .003); pipe("handle", [(r - .002, 0, h * .8), (r + .05, 0, h * .9), (r + .20, 0, h * 1.02)], .008, br if m is co else st, flat=.5); [ball("rivet", .005, br, T(r + .004, y, h * .8), seg=5) for y in (-.012, .012)]
    with prop("stock pot"): lathe("pot", [(0, 0), (.150, 0), (.158, .01), (.158, .26), (.166, .265), (.154, .265), (.152, .012), (0, .008)], st, None, .004); [pipe("ear", [(sg * .156, -.04, .21), (sg * .195, -.03, .215), (sg * .195, .03, .215), (sg * .156, .04, .21)], .007, st) for sg in (1, -1)]; lathe("stock", [(0, .21), (.152, .21)], s.plain((132, 78, 36), .12, "stock"), None, 0); pipe("ladle", [(.05, .02, .18), (.12, .05, .34), (.15, .06, .40)], .006, st)
    with prop("pot with a lid"): lathe("pot", [(0, 0), (.13, 0), (.140, .012), (.146, .13), (.152, .135), (.14, .15), (.06, .175), (.015, .18), (.012, .195), (.022, .205), (.02, .215), (0, .218)], s.enamel((52, 86, 80)), None, .005); [pipe("ear", [(sg * .142, -.03, .11), (sg * .178, -.02, .112), (sg * .178, .02, .112), (sg * .142, .03, .11)], .008, s.enamel((52, 86, 80))) for sg in (1, -1)]
    with prop("ladle"): lathe("bowl", [(0, 0), (.03, .006), (.042, .03), (.040, .031), (.028, .010), (0, .004)], st, T(0, -.03, -.36), .002); pipe("stem", [(0, .012, -.33), (0, .012, -.02), (0, .004, .0), (0, -.012, -.004)], .004, st)
    with prop("skimmer"): lathe("plate", [(0, 0), (.045, 0), (.048, .004), (0, .005)], st, T(0, 0, -.34) @ rot(90, "X"), .001); pipe("stem", [(0, .004, -.30), (0, .012, -.02), (0, .004, .0), (0, -.012, -.004)], .004, st)
    with prop("whisk"): [pipe("wire", [(0, 0, -.14), (.032 * cos(a), .032 * sin(a), -.24), (.018 * cos(a), .018 * sin(a), -.31), (0, 0, -.325)], .0012, st, sides=5) for a in np.linspace(0, 2 * pi, 11)[:-1]]; pipe("handle", [(0, 0, -.15), (0, 0, -.01)], .009, st, curve=False); pipe("loop", [(0, 0, -.01), (.008, 0, .004), (0, 0, .014), (-.008, 0, .004), (0, 0, -.01)], .002, st)
    with prop("knife"): b = Bag(); b.box((.21, .0022, .045), T(.115, 0, 0), .0008, 1); b.done("blade", s.steel(.1)); box("handle", (.12, .018, .026), s.walnut(), T(-.05, 0, .008), .006, 2)
    with prop("plates"): [lathe("plate", [(0, 0), (.075, 0), (.085, .004), (.130, .016), (.134, .019), (.126, .019), (.085, .009), (0, .008)], s.china(), T(random.Random(i).uniform(-.002, .002), 0, i * .0095), .002) for i in range(9)]
    with prop("bowl"): lathe("bowl", [(0, 0), (.06, 0), (.065, .01), (.135, .09), (.150, .125), (.156, .128), (.145, .128), (.125, .09), (.055, .015), (0, .012)], s.enamel((232, 224, 204)), None, .003); lathe("rim", [(.150, .124), (.158, .127), (.150, .131)], s.enamel((58, 88, 110)), None, .001)
    with prop("balance"): lathe("foot", [(0, 0), (.09, 0), (.09, .012), (.03, .022), (.016, .05), (.012, .26), (.02, .28), (0, .30)], br, None, .004); pipe("beam", [(-.19, 0, .265), (0, 0, .285), (.19, 0, .245)], .006, br); [(lathe("dish", [(0, 0), (.05, .004), (.080, .022), (.076, .022), (.048, .008), (0, .004)], br, T(x, 0, z), .001), [pipe("chain", [(x + .07 * cos(a), .07 * sin(a), z + .02), (x, 0, z + .16)], .0016, br, curve=False, sides=5) for a in (.5, 2.6, 4.7)]) for x, z in ((-.19, .105), (.19, .085))]


def food():
    r = random.Random(2)
    with prop("tomato"): lathe("tomato", [(0, 0), (.02, .001), (.036, .014), (.040, .030), (.032, .050), (.014, .056), (.004, .052), (0, .052)], s.plain((192, 42, 24), .22, "tomato"), None, .006); [pipe("leaf", [(0, 0, .053), (.012 * cos(a), .012 * sin(a), .058), (.022 * cos(a), .022 * sin(a), .053)], .002, s.leaf(), taper=.2, sides=5) for a in np.linspace(0, 5, 5)]
    with prop("onion"): lathe("onion", [(0, 0), (.016, 0), (.040, .020), (.042, .034), (.026, .060), (.006, .072), (.004, .095), (0, .096)], s.plain((186, 116, 52), .35, "onion"), None, .006)
    with prop("lettuce"):
        for i in range(8 if k.LIGHT else 22):
            a = i * 2.4; R_ = .045 + .0032 * i; tilt = 14 + i * 2.6; k.sheet("leaf", lambda u, v: ((u - .5) * .15 * (sin(pi * min(1, v * .9 + .1)) ** .6), -.012 * cos((u - .5) * 3) - .02 * v * v + .010 * sin(16 * u + 9 * v + i) * v, v * .15), 8, 8, s.leaf((118, 170, 66)), T(0, 0, .006) @ rot(math.degrees(a)) @ T(0, -.012 - .001 * i, 0) @ rot(tilt, "X"))
    with prop("bun"): lathe("bun", [(0, 0), (.046, 0), (.056, .012), (.054, .030), (.040, .050), (.020, .059), (0, .061)], s.plain((196, 118, 52), .42, "bun"), None, .010)
    with prop("cheese"): lathe("cheese", [(0, 0), (.15, 0), (.155, .008), (.155, .092), (.15, .10), (0, .10)], s.plain((222, 160, 60), .5, "cheese wheel"), None, .01)
    with prop("tray of buns"):
        st = s.steel(.5); box("tray", (.62, .42, .008), st, T(0, 0, .004), .003); [box("rim", q, st, T(*p), .003) for q, p in (((.62, .008, .02), (0, .21, .012)), ((.62, .008, .02), (0, -.21, .012)), ((.008, .42, .02), (.31, 0, .012)), ((.008, .42, .02), (-.31, 0, .012)))]; [place("bun", T(-.23 + i * .115, -.12 + j * .12, .008) @ rot(r.uniform(0, 360)), r.uniform(.94, 1.04)) for i in range(5) for j in range(3)]
    for n, c in (("jar, flour", (232, 224, 206)), ("jar, beans", (150, 74, 46)), ("jar, pickles", (106, 124, 46)), ("jar, spice", (178, 82, 28))):
        with prop(n):
            lathe("jar", [(0, 0), (.050, 0), (.054, .008), (.054, .125), (.044, .142), (.044, .150), (.041, .150), (.041, .140), (.050, .124), (.050, .010), (0, .008)], s.glass(), None, .003); lathe("filling", [(0, .009), (.0495, .009), (.0495, .108), (0, .112)], s.plain(c, .8, "filling"), None, .003); lathe("lid", [(0, .150), (.049, .150), (.049, .166), (.044, .172), (0, .174)], s.brass(.3) if "spice" in n or "pick" in n else s.oak(), None, .003); lathe("label", [(.0545, .045), (.0545, .085)], s.paper((236, 226, 196)), None, 0)
    with prop("sack"):
        def sk(u, v): a = u * 2 * pi; q = .185 * (1 + .10 * sin(3 * a) + .05 * sin(7 * a + 1)) * (sin(pi * min(1, .12 + v * .80)) ** .45); q = q * (1 if v < .80 else 1 - (v - .8) * 2.2); q = max(q, .07) if v > .8 else q; return (q * cos(a), q * sin(a) * .86, .52 * v + .012 * sin(5 * a) * v)
        k.sheet("sack", sk, 60, 40, s.cloth((172, 138, 92), 260, .2, "sacking"), None, (1.1, .55)); pipe("string", [(.075 * cos(a), .065 * sin(a), .435) for a in np.linspace(0, 2 * pi, 20)], .005, s.cloth((120, 84, 50), 300, .1, "string"), sides=6)
    with prop("string of onions"): [place("onion", T(.035 * cos(i * 2.2), -.04 + .03 * sin(i * 2.2), -.08 - i * .05) @ rot(r.uniform(120, 220), "X"), .9) for i in range(11)]; pipe("string", [(0, -.03, 0), (0, -.03, -.62)], .006, s.cloth((172, 138, 92), 260, .2, "sacking"))
    with prop("potatoes"): [ball("potato", .034, s.plain((172, 128, 76), .8, "potato"), T(r.uniform(-.13, .13), r.uniform(-.09, .09), .30 + r.uniform(0, .05)) @ rot(r.uniform(0, 360)), (1.4, 1, .9), seg=10) for _ in range(26)]


def cooker():
    """The range: cast iron, six flames, three ovens, brass rails polished every night by somebody who does not get tired."""
    with prop("range"):
        bk, br, ir, st = s.enamel((30, 34, 36), .9, "range enamel"), s.brass(.3), s.iron(.35, .3, .4), s.steel(.4); L, d, H = 3.0, .74, .90; box("body", (L, d - .05, H - .12), bk, T(0, -d / 2 + .02, .08 + (H - .12) / 2), .012); box("plinth", (L - .06, d - .12, .10), ir, T(0, -d / 2 + .03, .05), .004); box("top", (L + .03, d, .045), ir, T(0, -d / 2, H - .02), .010); box("front lip", (L + .03, .10, .10), st, T(0, -d + .01, H - .10), .008)
        for i in range(3):
            x = -1.0 + i * 1.0; box("oven door", (.86, .035, .50), bk, T(x, -d + .02, .40), .015, 3); k.frame("door rim", .74, .38, st, T(x, -d + .002, .40), .012, .014); pipe("rail", [(x - .36, -d - .05, .66), (x + .36, -d - .05, .66)], .013, br, curve=False); [pipe("post", [(x + q, -d, .66), (x + q, -d - .05, .66)], .009, br, curve=False) for q in (-.33, .33)]; box("drawer", (.86, .03, .07), bk, T(x, -d + .02, .115), .008)
            if i == 1: box("window", (.42, .008, .20), s.glow((255, 140, 50), 1.6, "oven window"), T(x, -d - .001, .41), .01); k.letters("maker", "Reliaburger", .05, br, T(x, -d - .003, .555), "IMFeENsc28P", .003, .0008)
            else: k.letters("maker", ("Pies", "", "Puddings")[i], .055, br, T(x, -d - .003, .42), "IMFeENit28P", .003, .0008)
        for i in range(9): K = T(-1.32 + i * .33, -d - .042, H - .10) @ rot(90, "X"); lathe("knob", [(0, 0), (.024, 0), (.026, .008), (.022, .026), (0, .028)], s.plastic((24, 24, 26)), K, .003); lathe("knob ring", [(.026, -.004), (.031, -.004), (.031, .003), (.026, .003)], br, K, .001); box("mark", (.004, .018, .002), s.glow(ORANGE if i % 3 == 0 else (230, 220, 200), 1.2, "mark"), K @ T(0, .010, .0285), 0)
        for i in range(3):                                                  # six burners
            for j in range(2):
                x, y = -1.05 + i * .56, -.20 - j * .33; B = T(x, y, H); lathe("burner", [(0, .0), (.055, 0), (.055, .012), (.040, .020), (0, .020)], ir, B, .003); g = Bag(); [pipe("", [(.035 * cos(a), .035 * sin(a), .035), (.125 * cos(a), .125 * sin(a), .035), (.135 * cos(a), .135 * sin(a), .004)], .006, None, curve=False, bag=g, sides=6) for a in np.linspace(0, 2 * pi, 9)[:-1]]; k.pipe("", [(.13 * cos(a), .13 * sin(a), .034) for a in np.linspace(0, 2 * pi, 24)], .006, None, curve=False, bag=g, sides=6); g.done("grate", ir, B)
                if (i, j) in ((0, 0), (1, 1), (2, 0)): lathe("gas", [(.050, .012), (.066, .018), (.070, .030), (.060, .034), (.048, .022)], s.glow((70, 130, 255), 2.4, "gas"), B, 0)
        box("hot plate", (.92, .58, .022), s.iron(.2, .15, .2), T(.94, -.37, H + .012), .006); slab("splash back", (-L / 2, -.02, H), (L / 2, 0, 1.62), s.steel(.6), .003); slab("shelf", (-L / 2, -.24, 1.60), (L / 2, 0, 1.625), s.steel(.6), .004, long=0); pipe("shelf rail", [(-L / 2 + .02, -.24, 1.67), (L / 2 - .02, -.24, 1.67)], .008, br, curve=False); [box("bracket", (.02, .22, .10), s.steel(.6), T(x, -.11, 1.55), .004) for x in (-1.45, -.5, .5, 1.45)]
        place("stock pot", T(-1.05, -.20, H + .04)); place("frying pan", T(-.49, -.53, H + .036) @ rot(-70)); g = Bag(); [g.box((.12, .022, .006), T(-.49 + (i - 1) * .04, -.53, H + .052) @ rot(82 + i * 6), .002, 1) for i in range(3)]; g.done("bacon", s.plain((158, 52, 40), .4, "bacon")); place("pot with a lid", T(.07, -.20, H + .04)); place("steel pan", T(-1.05, -.53, H + .036) @ rot(-120)); place("copper pan", T(.08, -.53, H + .036) @ rot(-60)); place("big copper pan", T(.72, -.36, H + .024) @ rot(-100)); K = T(1.18, -.32, H + .024)
        lathe("kettle", [(0, 0), (.095, 0), (.105, .012), (.11, .06), (.075, .125), (.045, .138), (.046, .145), (.012, .155), (.010, .17), (0, .172)], s.enamel((226, 218, 198)), K, .006); pipe("spout", [(.095, 0, .05), (.14, 0, .08), (.155, 0, .125)], .014, s.enamel((226, 218, 198)), K, taper=.6); pipe("bail", [(-.06, 0, .12), (-.055, 0, .20), (0, 0, .225), (.055, 0, .20), (.06, 0, .12)], .006, s.black(), K)
        for i in range(5): place("plates", T(-1.28 + i * .30, -.13, 1.625)); 
        for i, n in enumerate(("jar, spice", "jar, spice", "jar, beans", "jar, flour", "jar, pickles", "jar, spice", "jar, flour")): place(n, T(.30 + i * .17, -.12, 1.625) @ rot(i * 50))
        for i, n in enumerate(("ladle", "skimmer", "whisk", "ladle", "skimmer")): place(n, T(.55 + i * .17, -.045, 1.52))
        pipe("tool rail", [(.45, -.045, 1.525), (1.35, -.045, 1.525)], .006, br, curve=False)
    room("range"); place("range", T(X0, 10.36, 0) @ rot(LEFT)); g = Bag(); a, b = (8.90, 11.82), (9.6, 11.1); x = X0
    lo, hi = [(x, a[0]), (x + .85, a[0]), (x + .85, a[1]), (x, a[1])], [(x, b[0]), (x + .40, b[0]), (x + .40, b[1]), (x, b[1])]; [g.quad([(*lo[i], 2.22), (*lo[i + 1], 2.22), (*hi[i + 1], 2.86), (*hi[i], 2.86)]) for i in range(3)]; st = s.steel(.5); g.done("hood", st); slab("hood edge", (x, a[0], 2.10), (x + .87, a[1], 2.23), st, .008); slab("flue", (x, b[0], 2.85), (x + .40, b[1], 3.0), st, .004); pipe("hood rail", [(x + .88, a[0] + .1, 2.165), (x + .88, a[1] - .1, 2.165)], .010, s.brass(.3), curve=False); box("strip", (.03, 2.6, .006), s.glow((255, 216, 168), 9., "work light"), T(x + .42, 10.36, 2.098), .001); lamp("light over the range", "AREA", T(x + .42, 10.36, 2.09), 46, (1, .84, .64), .2, 2.6)


def grill():
    """At the hatch, so that everybody at the bar can watch supper being made."""
    room("grill"); st, br, bt = s.steel(.5), s.brass(.3), s.butcher(); xa, xb = 7.35, 10.0; y0, y1 = Y0, Y0 + .74; H = .90
    slab("counter", (xa, y0, H - .05), (xb, y1, H), st, .006); slab("shelf below", (xa + .03, y0 + .04, .28), (xb - .03, y1 - .05, .31), st, .004); [slab("leg", (x - .025, y - .025, 0), (x + .025, y + .025, H - .05), st, .004) for x in (xa + .05, (xa + xb) / 2, xb - .05) for y in (y0 + .06, y1 - .06)]; box("grill plate", (1.12, .56, .030), s.iron(.15, .2, .3), T(8.28, y0 + .39, H + .015), .006); [box("rim", q, st, T(*p), .003) for q, p in (((1.16, .012, .07), (8.28, y0 + .10, H + .035)), ((.012, .57, .07), (7.71, y0 + .39, H + .035)), ((.012, .57, .07), (8.85, y0 + .39, H + .035)))]; box("fat drawer", (.40, .02, .06), st, T(8.28, y1 - .014, H - .10), .004)
    [(lathe("knob", [(0, 0), (.022, 0), (.024, .008), (.018, .026), (0, .028)], s.plastic((24, 24, 26)), T(7.85 + i * .09, y1 + .002, H - .025) @ rot(-90, "X"), .003)) for i in range(3)]; r = random.Random(6); pt = s.plain((78, 42, 27), .42, "patty on the grill"); chs = s.plain((240, 164, 36), .35, "cheese")
    for i in range(4):
        for j in range(3):
            P = T(7.88 + i * .165 + r.uniform(-.008, .008), y0 + .24 + j * .155 + r.uniform(-.008, .008), H + .030); 
            if j == 2 and i > 1: lathe("bun, toasting", [(0, 0), (.050, 0), (.054, .008), (.050, .016), (0, .020)], s.plain((224, 170, 98), .6, "toast"), P, .004); continue
            lathe("patty", [(0, 0), (.054, 0), (.060, .008), (.056, .020), (.030, .024), (0, .023)], pt, P, .006)
            if (i + j) % 3 == 0: k.sheet("cheese", lambda u, v: ((u - .5) * .105, (v - .5) * .105, .026 - .020 * max(0, max(abs(u - .5), abs(v - .5)) * 2 - .72) / .28), 8, 8, chs, P @ rot(r.uniform(0, 90)), thick=.003)
    [place("bun", T(8.62 + (i % 2) * .115, y0 + .22 + (i // 2) * .12, H + .03)) for i in range(6)]
    for i, (n, c) in enumerate((("lettuce", (118, 170, 66)), ("tomatoes", (190, 44, 26)), ("onions", (236, 224, 220)), ("pickles", (110, 128, 48)))):      # tins of everything
        x = 9.08 + i * .20; box("tin", (.18, .30, .11), st, T(x, y0 + .22, H + .02), .008, 2); g = Bag(); 
        for q in range(16 if k.LIGHT else 44): g.box((.05, .05, .006) if i else (.07, .045, .003), T(x + r.uniform(-.058, .058), y0 + .22 + r.uniform(-.115, .115), H + .075 + r.random() * .022) @ rot(r.uniform(0, 360)) @ rot(r.uniform(-28, 28), "X"), .002, 1)
        g.done(n, s.leaf(c) if i == 0 else s.plain(c, .25, n))
    box("board", (.60, .30, .03), bt, T(9.38, y0 + .56, H + .015), .006); place("burger plate", T(9.24, y0 + .56, H + .03), .92); place("knife", T(9.60, y0 + .56, H + .034) @ rot(60) @ rot(90, "X")); place("burger plate", T(8.05, y0 - .02, 1.08) @ rot(150)) if False else None
    with prop("heat lamp"): co = s.copper(.2); lathe("shade", [(.012, .24), (.028, .235), (.045, .20), (.085, .06), (.092, .02), (.090, 0), (.086, .02), (.078, .06), (.038, .195), (.012, .22)], co, None, .004); ball("bulb", .040, s.glow((255, 96, 40), 10., "heat lamp"), T(0, 0, .055), seg=10); pipe("cord", [(0, 0, .24), (0, 0, .95)], .005, s.cloth((120, 40, 24), 600, .2, "flex"), curve=False, sides=8); lamp("heat lamp", "SPOT", T(0, 0, .02), 24, (1, .46, .22), .05, spot=100, soft=.6)
    [place("heat lamp", T(x, y0 + .30, 2.02)) for x in (7.95, 8.45, 8.95)]; pipe("rail", [(7.4, y0 + .02, 2.02), (9.95, y0 + .02, 2.02)], .010, br, curve=False); [k.picture("ticket", .07, .16, s.paper((240, 236, 222)), T(7.9 + i * .23, y0 + .035, 1.945) @ rot(180) @ rot(r.uniform(-3, 3), "Y")) for i in range(7)]; [place("sauce", T(8.98 + i * .07, y0 + .06, H)) for i in range(2)]; [place("plates", T(x, y0 + .4, .31)) for x in (7.7, 8.0, 8.3)]; [place(n, T(x, y0 + .4, .31)) for n, x in (("stock pot", 8.95), ("bowl", 9.35), ("bowl", 9.35), ("pot with a lid", 9.72))]
    pipe("order tube", [(9.86, Y0 - .02, 2.56), (9.86, Y0 + .10, 2.56), (9.86, Y0 + .16, 2.48), (9.86, Y0 + .16, 2.02)], .043, s.glass((236, 240, 236), .02), sides=20, steps=10); lathe("order bell", [(.044, 0), (.052, .01), (.052, .06), (.044, .07)], br, T(9.86, Y0 + .16, 1.98), .003); box("order basket", (.16, .16, .10), br, T(9.86, Y0 + .14, 1.86), .02); place("small bell", T(0, 0, 0)) if False else None
    M = T(7.24, Y0, 1.55) @ rot(180); box("screen", (.62, .035, .42), s.plastic((20, 20, 22)), M @ T(0, -.06, 0), .010, 2); k.picture("screen", .57, .385, s.shown("screen-kitchen.png", 1.5), M @ T(0, -.0785, 0)); k.frame("brass rim", .57, .385, br, M @ T(0, -.075, 0), .014, .014); box("bracket", (.12, .06, .12), s.black(), M @ T(0, -.02, 0), .006)


def island():
    room("island"); bt, gn, br, ir = s.butcher(), s.paint(GREEN, .55, "kitchen paint", .6), s.brass(.3), s.black(); cx, cy = 8.5, 10.75; w, d, H = 2.3, 1.05, .92; g = Bag(); top = Bag()
    for i in range(int(w / .06)): 
        for j in range(3): top.box((.0592, d / 3 - .0005, .08), T(cx - w / 2 + .03 + i * .06 + .006, cy - d / 2 + d / 6 + j * d / 3, H - .04), .0015, 1, long=1)
    top.done("block", bt); [g.box((.09, .09, H - .08), T(cx + a * (w / 2 - .10), cy + b * (d / 2 - .10), (H - .08) / 2), .008, 2) for a in (-1, 0, 1) for b in (-1, 1)]; g.box((w - .2, d - .2, .035), T(cx, cy, .26), .005, 2); [g.box((w - .2, .025, .14), T(cx, cy + b * (d / 2 - .10), H - .15), .004, 1) for b in (-1, 1)]; [g.box((.025, d - .2, .14), T(cx + a * (w / 2 - .10), cy, H - .15), .004, 1) for a in (-1, 1)]; g.done("island", gn); [pipe("rail foot", [(cx - w / 2 - .05, cy + q, .78), (cx - w / 2 + .10, cy + q, .78)], .011, br, curve=False) for q in (-.37, .37)]; pipe("towel rail", [(cx - w / 2 - .05, cy - .4, .78), (cx - w / 2 - .05, cy + .4, .78)], .010, br, curve=False); box("towel", (.02, .34, .44), s.cloth((222, 214, 196), 460, .4, "tea towel", RUST, .10), T(cx - w / 2 - .055, cy + .06, .57), .008)
    r = random.Random(14); z = H
    box("board", (.56, .36, .035), s.walnut(), T(cx - .42, cy - .22, z + .018) @ rot(6), .008); place("knife", T(cx - .30, cy - .36, z + .038) @ rot(8) @ rot(90, "X")); [place("tomato", T(cx - .55 + (i % 3) * .085, cy - .20 + (i // 3) * .09, z + .035) @ rot(i * 60), .95) for i in range(5)]; [lathe("slice", [(0, 0), (.034, 0), (.036, .003), (.034, .006), (0, .006)], s.plain((198, 54, 34), .2, "slice"), T(cx - .30 + i * .03, cy - .16 + r.uniform(-.006, .006), z + .037 + i * .0035) @ rot(-9, "Y"), .001) for i in range(4)]
    [place("lettuce", T(cx + x, cy + y, z) @ rot(q), 1.05) for x, y, q in ((-.92, .22, 0), (-.72, .32, 90))]; place("cheese", T(cx + .02, cy + .28, z)); box("wedge", (.10, .05, .09), s.plain((240, 186, 84), .5, "cheese inside"), T(cx + .22, cy + .24, z + .045) @ rot(20), .004); place("bowl", T(cx + .46, cy + .24, z), 1.2); lathe("dough", [(0, .09), (.10, .10), (.15, .13), (.13, .18), (.07, .205), (0, .21)], s.plain((236, 218, 178), .7, "dough"), T(cx + .46, cy + .24, z), .02); place("balance", T(cx + .92, cy + .20, z) @ rot(24), 1.05)
    [place("burger plate", T(cx + .18 + i * .31, cy - .28 + r.uniform(-.02, .02), z) @ rot(r.uniform(0, 360)), 1.0) for i in range(3)]; [place("onion", T(cx - .98 + i * .07, cy - .05 + (i % 2) * .06, z)) for i in range(3)]; place("cutlery jar", T(cx - .28, cy + .36, z)); place("jar, pickles", T(cx - .42, cy + .38, z)); fl = Bag(); [fl.box((.02, .012, .0006), T(cx + .46 + r.gauss(0, .10), cy + .02 + r.gauss(0, .05), z + .0006) @ rot(r.uniform(0, 360)), 0, 1) for _ in range(0 if k.LIGHT else 60)]; fl.done("flour", s.plain((240, 236, 226), .95, "flour"))
    place("crate", T(cx - .72, cy, .278)); [ball("carrot", .02, s.plain((222, 110, 34), .5, "carrot"), T(cx - .72 + r.uniform(-.12, .12), cy + r.uniform(-.06, .06), .50 + r.random() * .05) @ rot(r.uniform(-30, 30)), (6, 1, 1), seg=8) for _ in range(9)] if False else None; place("stock pot", T(cx - .12, cy - .1, .278), 1.15); place("big copper pan", T(cx + .30, cy, .278) @ rot(40), 1.3); place("bowl", T(cx + .78, cy - .02, .278), 1.3)
    # a rack of copper over it, hung from two bars across the roof light
    Z = 2.12; rx, ry = .98, .34; k.pipe("rack", [(cx + rx * cos(a), cy + ry * (abs(sin(a)) ** .7) * math.copysign(1, sin(a)), Z) for a in np.linspace(0, 2 * pi, 60)], .013, ir, curve=False); [pipe("rack bar", [(cx + x, cy - ry * .93, Z), (cx + x, cy + ry * .93, Z)], .007, ir, curve=False, sides=8) for x in (-.62, -.31, 0, .31, .62)]; [pipe("chain", [(cx + a * .7, cy + b * .28, Z), (cx + a * .7, cy + b * .28, 3.12)], .005, ir, curve=False, sides=8) for a in (-1, 1) for b in (-1, 1)]; [pipe("bar across the light", [(LANTERN[0] - .14, cy + b * .28, 3.12), (LANTERN[2] + .52, cy + b * .28, 3.12)], .013, ir, curve=False) for b in (-1, 1)]
    for i, (n, sc) in enumerate((("copper pan", 1), ("big copper pan", 1), ("small copper pan", 1), ("frying pan", 1), ("copper pan", 1.15), ("small copper pan", 1), ("big copper pan", .95), ("copper pan", 1), ("frying pan", .9), ("small copper pan", 1.1))):
        a = i * 2 * pi / 10 + .2; x, y = cx + rx * cos(a), cy + ry * (abs(sin(a)) ** .7) * math.copysign(1, sin(a)); ln = {"copper pan": .30, "big copper pan": .335, "small copper pan": .275, "frying pan": .33}[n] * sc; pipe("hook", [(x, y, Z + .014), (x + .010, y, Z), (x, y, Z - .03), (x, y, Z - .055)], .003, ir, sides=6); place(n, T(x, y, Z - .05 - ln) @ rot(r.uniform(0, 360)) @ rot(-90, "Y") @ T(0, 0, -sc * {"copper pan": .102, "big copper pan": .1326, "small copper pan": .0816, "frying pan": .062}[n]), sc)
    with prop("kitchen pendant"): lathe("shade", [(.015, .22), (.04, .215), (.07, .17), (.17, .05), (.20, .02), (.205, .0), (.20, .006), (.165, .044), (.06, .16), (.015, .20)], s.enamel((232, 226, 208), .9), None, .004); lathe("neck", [(.016, .21), (.024, .21), (.024, .27), (.008, .29), (0, .29)], br, None, .002); ball("bulb", .045, s.glow((255, 214, 164), 9., "kitchen bulb"), T(0, 0, .06), seg=10); lamp("kitchen light", "SPOT", T(0, 0, .02), 62, (1, .84, .62), .06, spot=140, soft=.8, tag="evening night house"); pipe("flex", [(0, 0, .28), (0, 0, 1.1)], .005, s.cloth((120, 40, 24), 600, .2, "flex"), curve=False, sides=8)
    [place("kitchen pendant", T(x, y, 2.42)) for x, y in ((6.95, 9.9), (6.95, 12.0), (10.15, 9.6), (10.15, 12.0))]


def sink_side():
    """The wet side: a stone sink under the window, a dresser of plates, and a fridge the size of a wardrobe."""
    room("sink and fridge"); gn, bt, br, wh = s.paint(GREEN, .55, "kitchen paint", .6), s.butcher(), s.brass(.35), s.china(); y0, y1 = 8.35, 11.02; d = .64; M = T(X1, 0, 0); H = .90
    [slab("cupboard", (X1 - d + .04, a, .08), (X1, b, h), gn, .004) for a, b, h in ((y0, 9.62, H - .04), (9.62, 10.48, H - .30), (10.48, y1, H - .04))]; [k.panelling("doors", (X1 - d + .04, a), (X1 - d + .04, b), .08, h, gn, wide=.45, stile=.06, skirting=0, cap=False) for a, b, h in ((y0, 9.62, H - .04), (9.62, 10.48, H - .30), (10.48, y1, H - .04))]; slab("plinth", (X1 - d + .08, y0, 0), (X1, y1, .08), s.black(), .003); sy = (9.62, 10.48)
    for a, b in ((y0 - .02, sy[0]), (sy[1], y1 + .02)): slab("worktop", (X1 - d - .01, a, H - .04), (X1, b, H), bt, .006, long=1)
    slab("worktop behind", (X1 - .10, sy[0], H - .04), (X1, sy[1], H), bt, .004, long=1); S0, S1 = (X1 - d - .03, sy[0]), (X1 - .10, sy[1]); [slab("sink", a, b, wh, .014) for a, b in (((S0[0], S0[1], H - .26), (S0[0] + .045, S1[1], H + .005)), ((S1[0] - .045, S0[1], H - .26), (S1[0], S1[1], H + .005)), ((S0[0], S0[1], H - .26), (S1[0], S0[1] + .045, H + .005)), ((S0[0], S1[1] - .045, H - .26), (S1[0], S1[1], H + .005)), ((S0[0], S0[1], H - .28), (S1[0], S1[1], H - .22)))]; k.letters("maker", "Royal Wash", .045, s.plain((60, 90, 130), .3, "blue print"), T(S0[0] - .0006, 10.05, H - .12) @ rot(RIGHT), "IMFeENit28P", .0005, 0); lathe("water", [(0, 0), (.3, 0)], s.glass((214, 232, 236), .02), T(X1 - .39, 10.05, H - .13), 0, squash=1.2) if False else None
    for y in (9.93, 10.17): lathe("tap", [(0, 0), (.02, 0), (.022, .01), (.012, .03), (.012, .13), (0, .14)], br, T(X1 - .055, y, H), .003); [pipe("cross", [(X1 - .055 + a * .035, y + b * .035, H + .145), (X1 - .055 - a * .035, y - b * .035, H + .145)], .006, br, curve=False) for a, b in ((1, 0), (0, 1))]
    pipe("spout", [(X1 - .055, 9.93, H + .07), (X1 - .055, 10.17, H + .07)], .012, br, curve=False); pipe("spout", [(X1 - .055, 10.05, H + .07), (X1 - .055, 10.05, H + .30), (X1 - .12, 10.05, H + .36), (X1 - .22, 10.05, H + .32), (X1 - .23, 10.05, H + .25)], .012, br)
    for i in range(9): lathe("plate", [(0, 0), (.075, 0), (.085, .004), (.130, .016), (.126, .019), (.085, .009), (0, .008)], wh, T(X1 - .33, 10.60 + i * .035, H + .15) @ rot(82, "X"), .002)
    rk = Bag(); [pipe("", [(X1 - .5, 10.565 + i * .035, H + .012), (X1 - .5, 10.565 + i * .035, H + .12)], .004, None, curve=False, bag=rk, sides=6) for i in range(11)]; [pipe("", [(X1 - .16, 10.565 + i * .035, H + .012), (X1 - .16, 10.565 + i * .035, H + .12)], .004, None, curve=False, bag=rk, sides=6) for i in range(11)]; [pipe("", [(x, 10.55, H + .012), (x, 10.93, H + .012)], .005, None, curve=False, bag=rk, sides=6) for x in (X1 - .5, X1 - .33, X1 - .16)]; rk.done("plate rack", s.pine())
    box("mixer foot", (.20, .32, .04), s.enamel((52, 86, 80)), T(X1 - .32, 8.72, H + .02), .02, 3); box("mixer post", (.12, .10, .26), s.enamel((52, 86, 80)), T(X1 - .32, 8.84, H + .16), .04, 4); lathe("mixer head", [(0, -.18), (.05, -.18), (.075, -.12), (.08, .08), (.055, .14), (0, .15)], s.enamel((52, 86, 80)), T(X1 - .32, 8.74, H + .33) @ rot(90, "X"), .03); lathe("mixer bowl", [(0, .0), (.05, 0), (.085, .06), (.095, .14), (.090, .14), (.08, .06), (.045, .008), (0, .006)], s.steel(.2), T(X1 - .32, 8.66, H + .042), .003); lathe("mixer hook", [(.008, .14), (.012, .20), (.02, .25), (0, .26)], s.steel(.2), T(X1 - .32, 8.66, H + .03)); lathe("mixer dial", [(0, 0), (.022, 0), (.020, .014), (0, .015)], s.chrome(), T(X1 - .405, 8.80, H + .32) @ rot(-90, "Y"), .002)
    for y, n in ((9.32, "pot plant"), (10.78, "pot plant"), (9.62, "pot plant")): place(n, T(X1 + .02, y, 1.56), .55)
    ok = s.oak()
    for z in (1.42, 1.78, 2.14):
        slab("shelf", (X1 - .22, 7.92, z - .025), (X1, 8.98, z), ok, .004, long=1); r = random.Random(int(z * 100))
        for i in range(8): place(r.choice(["jar, flour", "jar, beans", "jar, pickles", "jar, spice", "jar, spice"]), T(X1 - .11, 8.02 + i * .122, z) @ rot(r.uniform(0, 360)), r.uniform(.9, 1.12))
        box("strip", (.006, 1.0, .004), s.glow((255, 216, 168), 6., "shelf strip"), T(X1 - .20, 8.45, z - .028), .0005)
    # the fridge
    F = T(X1 - .02, 11.62, 0) @ rot(RIGHT); cr, ch = s.enamel((226, 216, 190), .95, "fridge", .15), s.chrome(); box("fridge", (1.02, .70, 1.86), cr, F @ T(0, -.36, .97), .09, 6); box("fridge foot", (.94, .58, .08), s.black(), F @ T(0, -.34, .04), .01)
    for z0, z1 in ((.14, 1.22), (1.25, 1.86)): box("fridge door", (.99, .07, z1 - z0), cr, F @ T(0, -.725, (z0 + z1) / 2), .034, 5); pipe("fridge handle", [(-.42, -.765, (z0 + z1) / 2 - .10), (-.42, -.815, (z0 + z1) / 2 - .08), (-.42, -.815, (z0 + z1) / 2 + .10), (-.42, -.765, (z0 + z1) / 2 + .12)], .013, ch, F)
    k.letters("fridge", "Frosty", .11, ch, F @ T(.16, -.765, 1.66), "IMFeENit28P", .006, .0015); r = random.Random(3)
    for x, z, w, h, m in ((.05, 1.02, .16, .20, s.shown("menu.png")), (.26, .96, .14, .10, s.shown("corkboard.png")), (-.12, .92, .10, .13, s.shown("quiz.png")), (.12, .74, .19, .13, s.shown("blueprint.png"))): k.picture("on the fridge", w, h, m, F @ T(x, -.7665 if k.LIGHT else -.7625, z) @ rot(r.uniform(-7, 7), "Y")); lathe("magnet", [(0, 0), (.011, 0), (.010, .007), (0, .008)], s.enamel(RUST if x > 0 else (52, 92, 84)), F @ T(x, -.767 if k.LIGHT else -.763, z + h / 2 - .012) @ rot(90, "X"), .002)
    place("crate", F @ T(-.18, -.34, 1.90)); place("bowl", F @ T(.26, -.36, 1.90))


HANDS = ("Tongs", "Turner", "Whisk", "Ladle", "Tap", "Claw")


def hands():
    """Where the robot charges, and where he hangs the hands he is not using."""
    room("Scrappy's corner"); br, st, ok, ir, dr, bk = s.brass(.3), s.steel(.35), s.oak(), s.black(), s.enamel(ORANGE, .8, "drum orange", .5), s.rubber(); M = T(X0, 12.44, 0) @ rot(LEFT); 
    box("board", (.98, .035, .62), ok, M @ T(0, -.018, 1.80), .008, 2, long=0); k.frame("board rim", .96, .60, br, M @ T(0, -.030, 1.80), .012, .018); k.letters("whose hands", "Scrappy", .075, s.gilt(), M @ T(0, -.038, 2.05), "PlayfairDisplaySC-Black", .006, .0015)
    for i in range(6):
        P = M @ T(-.40 + i * .16, -.085, 1.93); pipe("peg", [(0, .06, 0), (0, -.03, .004)], .009, br, P, curve=False); lathe("cuff", [(0, 0), (.024, 0), (.030, .006), (.031, .05), (.027, .056), (0, .056)], st if i % 2 else br, P @ T(0, 0, -.062), .004); [lathe("cuff ring", [(.0312, z), (.0335, z + .002), (.0312, z + .005)], bk, P @ T(0, 0, -.062), 0) for z in (.012, .034)]; Q = P @ T(0, 0, -.062)
        if i == 0: [pipe("tong", [(sg * .010, 0, 0), (sg * .035, 0, -.09), (sg * .012, 0, -.19)], .006, st, Q, flat=2.) for sg in (1, -1)]
        if i == 1: pipe("stem", [(0, 0, 0), (0, 0, -.09)], .007, st, Q, curve=False); box("blade", (.085, .004, .11), st, Q @ T(0, 0, -.145), .002); [box("slot", (.008, .0046, .07), bk, Q @ T(x, 0, -.145), .0005) for x in (-.022, 0, .022)]
        if i == 2: place("whisk", Q @ T(0, 0, .13), .95)
        if i == 3: place("ladle", Q @ T(0, 0, .14), .95)
        if i == 4: lathe("tap handle", [(.010, 0), (.012, -.03), (.022, -.06), (.024, -.09), (.014, -.115), (0, -.12)][::-1], s.seat(), Q, .004); lathe("tap", [(0, 0), (.020, 0), (.024, .012), (.020, .03), (0, .032)], br, Q @ T(0, 0, -.15), .003); pipe("tap spout", [(0, 0, -.135), (0, -.03, -.14), (0, -.04, -.175)], .007, br, Q)
        if i == 5: lathe("claw stem", [(0, -.10), (.020, -.10), (.024, -.08), (.014, -.05), (.012, 0)], br, Q, .003); [pipe("claw", [(sg * .012, 0, -.09), (sg * .045, 0, -.115), (sg * .040, 0, -.165), (sg * .012, 0, -.19)], .007, br, Q, flat=1.8) for sg in (1, -1)]
        k.letters("label", HANDS[i], .022, s.gilt(), M @ T(-.40 + i * .16, -.037, 1.535), "IMFeENit28P", .001, .0002)
    lathe("charging plate", [(0, 0), (.36, 0), (.36, .022), (.33, .034), (0, .034)], s.iron(.3, .2, .2), M @ T(0, -.46, 0), .006); lathe("charging ring", [(.285, .034), (.300, .034), (.300, .037), (.285, .037)], s.glow(ORANGE, 7., "charging ring"), M @ T(0, -.46, 0), 0); [box("foot plate", (.10, .22, .006), br, M @ T(x, -.46, .037), .002) for x in (-.09, .09)]
    box("dock", (.34, .10, .72), s.enamel((52, 86, 80), .9), M @ T(0, -.05, .80), .03, 4); box("dock band", (.35, .105, .04), br, M @ T(0, -.05, .52), .006); lathe("dial", [(0, 0), (.075, 0), (.080, .010), (.074, .024), (.066, .016), (0, .016)], br, M @ T(0, -.10, 1.00) @ rot(90, "X"), .003); k.picture("dial face", .118, .118, s.shown("screen-kitchen.png", 1.3), M @ T(0, -.1168, 1.00)); pipe("cable", [(.08, -.10, .70), (.12, -.18, .62), (.20, -.17, .46), (.24, -.14, .60), (.22, -.12, .84), (.15, -.12, .86)], .011, bk, M); lathe("plug", [(0, 0), (.024, 0), (.026, .05), (.014, .06), (0, .06)], dr, M @ T(.08, -.10, .70) @ rot(-90, "X") @ T(0, 0, -.02), .003); lamp("charging light", "POINT", M @ T(0, -.46, .10), 1.6, (1, .52, .24), .25)
    box("shoe brush", (.05, .14, .045), ok, M @ T(.42, -.16, .022), .008); lathe("oil can", [(0, 0), (.05, 0), (.052, .01), (.045, .07), (.015, .10), (0, .10)], s.copper(.3), M @ T(-.44, -.16, 0), .004); pipe("oil spout", [(0, 0, .09), (.03, 0, .15), (.09, 0, .20)], .005, s.copper(.3), M @ T(-.44, -.16, 0), taper=.4)


def corners():
    room("kitchen corners"); st, ok, r = s.steel(.4), s.oak(), random.Random(21)
    B = T(10.52, Y1 - .30, 0); [pipe("rack post", [(a * .33, b * .22, 0), (a * .33, b * .22, 1.86)], .014, st, B, curve=False) for a in (1, -1) for b in (1, -1)]; [pipe("runner", [(a * .33, -.22, z), (a * .33, .22, z)], .007, st, B, curve=False, sides=8) for a in (1, -1) for z in np.arange(.30, 1.85, .22)]; [place("tray of buns", B @ T(0, 0, z + .007)) for z in np.arange(.30, 1.80, .22)]; [ball("wheel", .035, s.rubber(), B @ T(a * .33, b * .22, .035), (.5, 1, 1), seg=8) for a in (1, -1) for b in (1, -1)]
    for x, y, a in ((6.02, 14.25, 20), (6.0, 13.87, 100)): place("sack", T(x, y, 0) @ rot(a)); 
    place("potatoes", T(6.02, 14.25, .14)); [slab("shelf", (5.72, Y1 - .26, z - .025), (6.38, Y1, z), ok, .004, long=0) for z in (1.45, 1.82)]; [place(n, T(5.86 + i * .19, Y1 - .13, z)) for z, q in ((1.45, ("jar, flour", "jar, beans", "bowl")), (1.82, ("pot with a lid", "jar, pickles"))) for i, n in enumerate(q)]; place("string of onions", T(5.72, 8.35, 2.2) @ rot(LEFT)); place("string of onions", T(5.72, 8.60, 2.1) @ rot(LEFT), .9)
    place("crate", T(10.62, 12.45, 0) @ rot(88)); place("crate", T(10.0, 13.5, 0) @ rot(10)) if False else None
    [place("lettuce", T(10.62 + r.uniform(-.09, .09), 12.45 + r.uniform(-.14, .14), .16 + r.random() * .05) @ rot(i * 70), .9) for i in range(5)]


def walls_():
    room("walls, kitchen"); tl, bd = s.glazed((226, 220, 204), (.15, .075), "kitchen tile"), s.glazed(RUST, (.15, .15), "border tile", 0.); p0, p1, z0, z1 = PASS; w0, w1, a, b = SIDE["kitchen"][0]; d0, d1, _, dh = SIDE["yard"]
    for A, B, hs in (((X1, Y0 + .012), (X0, Y0 + .012), [(X1 - 10.95, X1 - 10.22, 0, 2.08), (X1 - p1, X1 - p0, z0, z1)]), ((X1 - .012, Y1), (X1 - .012, Y0), [(Y1 - w1, Y1 - w0, a, b), (Y1 - d1, Y1 - d0, 0, dh)]), ((X0, Y1 - .012), (X1, Y1 - .012), [])): wall("tiles", A, B, 0, 2.2, .012, hs, tl, tl); wall("tile border", A, B, 2.2, 2.35, .014, [h for h in hs if h[3] > 2.2], bd, bd)
    wall("tile border", (X0 + .003, Y0), (X0 + .003, Y1), 2.2, 2.35, .002, [], bd, bd) if False else None
    ok = s.oak(); y = Y0 + .02; g = Bag(); cw = .08; [g.box((cw, .05, z1 - z0 + 2 * cw), T(x, y, (z0 + z1) / 2), .008, 2, long=2) for x in (p0 - cw / 2, p1 + cw / 2)]; g.box((p1 - p0 + .2, .06, .09), T((p0 + p1) / 2, y, z1 + .045), .008, 2); g.done("hatch frame", ok); q = lamp("the kitchen itself", "AREA", T(8.4, 11.2, 2.9), 60, (1, .86, .70), 4.4, 5.6, tag="evening house"); q.visible_camera = q.visible_glossy = q.visible_transmission = False


def build():
    if "crate" not in k._props: things.build()
    pans(); food(); walls_(); furnace(); cooker(); grill(); island(); sink_side(); hands(); corners()
