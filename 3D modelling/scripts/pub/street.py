# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""London outside the windows: the houses across the road, the railway on its arches, and the new city behind the roofs."""
import math, random
import numpy as np
from mathutils import Vector

import kit as k, stuff as s, shell
from kit import T, rot, Bag, room, box, slab, lathe, pipe, lamp, wall, floor
from plan import *

Y0, X0 = -9.1, 17.2                                                         # the front of the houses opposite; the face of the viaduct


@s.once
def lit(power):
    """A lit room seen from the street: a lamp somewhere in it, and what stands on the shelves dark against the wall behind. Never quite the same twice."""
    x = s.Mix(f"somebody is home {power}"); g = x.node("ShaderNodeSeparateXYZ", {0: x.uv}); u, v = g.outputs[0], g.outputs[1]; fract = lambda q: x.maths("FRACT", q); spot = x.maths("POWER", x.maths("ADD", x.maths("POWER", x.maths("SUBTRACT", u, x.add(.25, x.mul(x.rnd, .9))), 2.), x.maths("POWER", x.maths("SUBTRACT", v, 1.05), 2.)), .5); lamp_ = x.ramp(spot, 0., 1.6, 1., .30)
    row = x.maths("FLOOR", x.mul(v, 2.3)); hv = fract(x.mul(v, 2.3)); uu = x.add(x.mul(u, 8.5), x.mul(row, .37), x.mul(x.noise(1.3, 2), .8)); one = x.node("ShaderNodeSeparateColor", {0: x.node("ShaderNodeTexWhiteNoise", {"Vector": x.node("ShaderNodeCombineXYZ", {0: x.maths("FLOOR", uu), 1: row, 2: x.rnd}).outputs[0]}, noise_dimensions="3D").outputs[1]}).outputs
    wide = x.add(.20, x.mul(one[1], .26)); tall = x.mul(x.ramp(one[0], .22, .24), x.add(.22, x.mul(one[0], .50))); mid = x.maths("ABSOLUTE", x.maths("SUBTRACT", fract(uu), .5)); body = x.mul(x.ramp(x.maths("SUBTRACT", mid, x.mul(wide, x.ramp(x.maths("DIVIDE", hv, x.add(tall, .001)), .62, .80, 1., .45))), .05, -.03), x.ramp(x.maths("SUBTRACT", hv, tall), .03, -.02)); board = x.ramp(hv, .06, .03); thing = x.maths("MAXIMUM", body, board)
    k_ = x.mul(lamp_, x.ramp(thing, 0., 1., 1., .20)); x.give(x.b.inputs["Emission Color"], x.mix(x.mul(thing, one[2]), s.lin(255, 172, 96), s.lin(200, 88, 48))); x.give(x.b.inputs["Emission Strength"], x.mul(k_, power)); return x.done(s.lin(20, 16, 12), .5)


def house(x, w, floors, kind, seed, shop=None):
    """One narrow London house, its front towards the pub (that is, to +y)."""
    r = random.Random(seed); H = 3.3 + floors * 2.9; n = max(2, int(w / 1.75)); hs = []; M = T(x, Y0, 0) @ rot(180); g = Bag()
    m = s.brick(kind) if kind in ("london", "red", "white") else s.plaster(kind, .5, "stucco")
    for f in range(floors):
        for i in range(n): c = (i + .5) * w / n; hs.append((c - .5, c + .5, 3.3 + f * 2.9 + .55, 3.3 + f * 2.9 + 2.25 - (.35 if f == floors - 1 else 0)))
    door = (w - 1.25, w - .3, 0, 2.5); win = (.35, w - 1.6, .75, 2.55); hs += [door, win]; wall("house opposite", (x + w, Y0), (x, Y0), 0, H, .35, [(w - b, w - a, c, d) for a, b, c, d in hs], m, m); wp = s.paint((224, 218, 204), .5, "window paint", .3); fr = s.paint(shop or (40, 44, 48), .6, "shop front", .3); warm, dark = [], []
    for a, b, c, d in hs[:-2]:
        X = x + (a + b) / 2; on = r.random() < .45; (warm if on else dark).append((X, b - a, c, d))
        if not k.LIGHT:
            for q in (0, 1): g.box((b - a, .05, .05), T(X, Y0 - .1, c + q * (d - c - .05) + .025), .004); g.box((.05, .05, d - c), T(X + (q - .5) * (b - a - .05), Y0 - .1, (c + d) / 2), .004)
            g.box((b - a, .05, .05), T(X, Y0 - .1, (c + d) / 2), .004); g.box((.022, .04, d - c), T(X, Y0 - .1, (c + d) / 2), .003)
        g.box((b - a + .2, .14, .08), T(X, Y0 + .04, c - .04), .008)
    g.done("window frames", wp)
    for group, mat, on in ((warm, lit(r.choice((.8, 1.2))), 1), (dark, s.plain((16, 20, 26), .12, "dark room"), 0)):
        q = Bag(); [q.quad([(X + b / 2, Y0 - .16, c), (X - b / 2, Y0 - .16, c), (X - b / 2, Y0 - .16, d), (X + b / 2, Y0 - .16, d)]) for X, b, c, d in group]; q.done("rooms", mat)
        if on and not k.LIGHT:                                     # curtains, half drawn
            cu = Bag(); [cu.box((b * .24, .03, d - c), T(X + e * b * .36, Y0 - .13, (c + d) / 2), .01) for X, b, c, d in group for e in (1, -1)]; cu.done("curtains", s.cloth(r.choice([(150, 62, 44), (72, 86, 92), (182, 152, 96)]), 400, .3, "curtain"))
    f = Bag(); a, b, c, d = win; X = x + (a + b) / 2; f.box((w - .06, .14, .52), T(x + w / 2, Y0 + .05, 2.85), .012); f.box((w + .02, .24, .07), T(x + w / 2, Y0 + .08, 3.14), .012); f.box((b - a + .1, .12, .62), T(X, Y0 + .04, .40), .01); [f.box((.10, .13, 2.6), T(x + q, Y0 + .04, 1.3), .01) for q in (.2, w - .16, w - 1.42)]; [f.box((.035, .06, d - c), T(x + a + (b - a) * i / 3, Y0 - .08, (c + d) / 2), .004) for i in range(4)]; [f.box((.9, .06, z), T(x + (door[0] + door[1]) / 2, Y0 - .16, zz), .01) for z, zz in ((2.5, 1.25),)]; f.done("shop front", fr); q = Bag(); q.quad([(x + b, Y0 - .2, c), (x + a, Y0 - .2, c), (x + a, Y0 - .2, d), (x + b, Y0 - .2, d)]); q.done("shop", lit(.7 if seed % 2 else .25)); box("parapet", (w, .42, .10), s.stone((190, 182, 164), .1, "coping"), T(x + w / 2, Y0 - .12, H + .05), .01)
    names = ["Rope & Twine", "Second-Hand Books", "Tea Merchant", "Cobbler", "Maps & Charts", "Cycles"]; k.letters("shop name", names[seed % 6], .26, s.gilt(), T(x + w / 2 - .1, Y0 + .135, 2.85) @ rot(180), "IMFeENsc28P", .006, .001); [lathe("chimney pot", [(0, 0), (.11, 0), (.09, .4), (.11, .42), (.09, .46), (0, .46)], s.plain((172, 96, 62), .8, "pot"), T(x + .4 + i * .26, Y0 - 1.6, H + 1.0), .01) for i in range(3)]; box("stack", (1.0, .6, 1.4), s.brick("london"), T(x + .65, Y0 - 1.6, H + .3), .01)


def neighbours():
    """The houses either side, and the far end of the side street: the same kind of house, set down the other way round."""
    room("street, neighbours")
    for i, (w, fl, kind, shop, x1, front) in enumerate(((5.0, 2, "red", (38, 58, 66), -OUT, -OUT), (5.4, 3, (206, 196, 172), (112, 36, 30), -5.36, -OUT), (4.8, 2, "london", (46, 70, 54), -10.76, -OUT), (5.6, 2, "red", (34, 38, 52), 17.4, 24.), (5.2, 3, (188, 186, 176), (92, 58, 36), 11.8, 24.))):
        with k.prop(f"neighbour {i}"): house(0, w, fl, kind, 10 + i, shop); H = 3.3 + fl * 2.9; slab("the rest of it", (.01, Y0 - 9, 2.75), (w - .01, Y0 - .37, H - .02), s.brick("london"), .01); slab("the rest of it", (.95, Y0 - 9, 0), (w - .01, Y0 - .37, 2.76), s.brick("london"), .01)
        k.place(f"neighbour {i}", T(x1, front + Y0, 0) @ rot(180))
    [k.place(f"neighbour {i}", T(-16.7, y, 0) @ rot(-90) @ T(0, -Y0, 0)) for i, y in ((4, .6), (3, -4.6), (1, -10.2))]      # the street turns a corner there
    floor("the rest of London", -160, -60, 180, 220, -.26, s.plain((44, 42, 42), .95, "far ground"), [(-.34, -1.2, W + .34, D + .3)])


def viaduct():
    """The railway has stood on brick arches here since the 1830s. One arch keeps its light on."""
    room("street, railway"); br, st = s.brick("london"), s.stone((150, 142, 126), .4, "coping"); g = Bag(); span, pier, H, spring = 5.2, 1.3, 7.0, 2.6; ys = -8.2; n = 14 if k.LIGHT else 30; R_ = span / 2
    for i in range(5):
        y0 = ys + i * (span + pier); g.quad([(X0, y0 + pier, 0), (X0, y0, 0), (X0, y0, H), (X0, y0 + pier, H)]); g.box((.18, pier + .1, .22), T(X0 - .02, y0 + pier / 2, spring), .01); c = y0 + pier + R_
        for j in range(n):
            a, b = (math.pi * q / n for q in (j, j + 1)); ya, yb = c + R_ * math.cos(a), c + R_ * math.cos(b); za, zb = spring + R_ * math.sin(a) * .95, spring + R_ * math.sin(b) * .95; g.quad([(X0, ya, za), (X0, yb, zb), (X0, yb, H), (X0, ya, H)], [(ya, za), (yb, zb), (yb, H), (ya, H)]); g.quad([(X0, yb, zb), (X0, ya, za), (X0 + 4, ya, za), (X0 + 4, yb, zb)], [(0, R_ * b), (0, R_ * a), (4, R_ * a), (4, R_ * b)])
        for y, sg in ((c - R_, 1), (c + R_, -1)): q = [(X0, y, 0), (X0 + 4, y, 0), (X0 + 4, y, spring), (X0, y, spring)]; g.quad(q if sg < 0 else [q[1], q[0], q[3], q[2]], [(0, 0), (4, 0), (4, spring), (0, spring)])
        w = Bag(); w.quad([(X0 + 1.2, c + R_, 0), (X0 + 1.2, c - R_, 0), (X0 + 1.2, c - R_, 5.1), (X0 + 1.2, c + R_, 5.1)]); w.done("inside the arch", s.paint([(52, 66, 74), (120, 46, 28), (44, 60, 50), (60, 56, 52), (90, 84, 70)][i], .3, "arch doors", .5)); [box("door plank", (.03, .025, 4.6), s.black(), T(X0 + 1.19, c + q * .52, 2.3), .003) for q in range(-4, 5)]
        if i in (1, 3): q = Bag(); q.quad([(X0 + 1.17, c + 1.3, 1.0), (X0 + 1.17, c - 1.3, 1.0), (X0 + 1.17, c - 1.3, 2.4), (X0 + 1.17, c + 1.3, 2.4)]); q.done("a window in the arch", lit(.45)); lamp("arch light", "AREA", T(X0 + .5, c, 3.4), 30, (1, .72, .42), 1.4, tag="evening night")
    box("coping", (.5, 5 * (span + pier), .2), st, T(X0 + .1, ys + 2.5 * (span + pier), H), .02); g.done("viaduct", br); [pipe("railing", [(X0 + .1, ys, H + z), (X0 + .1, ys + 32, H + z)], .025, s.black(), curve=False, sides=8) for z in (.6, 1.1)]


def lamp_post(x, y):
    ir = s.black(); lathe("lamp post", [(0, 0), (.16, 0), (.16, .10), (.11, .16), (.10, .55), (.13, .60), (.07, .72), (.055, 2.9), (.075, 2.95), (.05, 3.02), (.035, 3.35), (0, 3.35)], ir, T(x, y, 0), .006); pipe("ladder bar", [(x - .32, y, 3.05), (x + .32, y, 3.05)], .018, ir, curve=False); k.place("street lantern", T(x, y, 3.36), 1.25)


TOWERS = ((-16, 118, 20, 20, 118, .45), (22, 150, 22, 18, 74, .9), (-52, 150, 28, 20, 66, 1.), (52, 140, 18, 22, 92, .8), (4, 190, 16, 16, 96, .95))


def cards():
    """The new city, cut out of painted card with a knife: every window a hole, tracing paper behind some of them, and a torch inside."""
    r = np.random.default_rng(5); inks = [(66, 84, 102), (88, 98, 108), (58, 74, 84), (92, 88, 92), (70, 92, 96)]; warm, gone = Bag(), Bag()
    for (x, y, w, d, h, tw), ink in zip(TOWERS, inks):
        g = Bag(); tip = r.uniform(-.030, .030, 2); q = [np.array((x + a * w / 2 * t + tip[0] * z, y + b * d / 2 * t + tip[1] * z, z)) for z, t in ((0, 1), (h, tw)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; nz = round(h / 5.0)
        for i in range(4):
            j = (i + 1) % 4; L = w if i % 2 == 0 else d; nx = round(L / 3.6); n = np.cross(q[j] - q[i], q[4 + i] - q[i]); n /= np.linalg.norm(n); at = lambda s_, t_, o=0.: (q[i] * (1 - s_) + q[j] * s_) * (1 - t_) + (q[4 + i] * (1 - s_) + q[4 + j] * s_) * t_ - n * o
            for a in range(nx):
                for b in range(nz):
                    c = [at((a + u) / nx, (b + v) / nz) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]; e = np.clip(r.normal(0, .036, 8), -.085, .085); o_ = [((a + u + e[m_]) / nx, (b + v + e[m_ + 4]) / nz) for m_, (u, v) in enumerate(((.20, .24), (.80, .24), (.80, .80), (.20, .80)))]; f = [at(*p) for p in o_]; f_ = [at(*p, .55) for p in o_]
                    for m_ in range(4): m2 = (m_ + 1) % 4; g.quad([c[m_], c[m2], f[m2], f[m_]], None, .5, 0); g.quad([f[m_], f[m2], f_[m2], f_[m_]], None, .5, 1)
                    (warm if r.random() < .30 else gone).quad(f_, None, float(r.random()))
        for i in range(4):                                                  # where two sheets meet, the white inside of the card shows, and the glue has held better here than there
            j = (i + 1) % 4; n = np.cross(q[j] - q[i], q[4 + i] - q[i]); n /= np.linalg.norm(n); zs = np.linspace(0, 1, 15); a_ = [q[i] * (1 - t) + q[4 + i] * t for t in zs]; u_ = (q[j] - q[i]) / np.linalg.norm(q[j] - q[i]); wide = r.uniform(.25, .62, 15)
            for m_ in range(14): g.quad([a_[m_] + n * .05, a_[m_] + u_ * wide[m_] + n * .05, a_[m_ + 1] + u_ * wide[m_ + 1] + n * .05, a_[m_ + 1] + n * .05], None, .5, 1)
        g.quad([q[4], q[5], q[6], q[7]]); g.done("tower of card", [s.card(ink), s.plain((206, 196, 176), .9, "paper")])
    warm.done("tracing paper, a torch behind it", s.glow((255, 196, 120), .16, "somebody is home, far")); gone.done("dark card", s.plain((18, 22, 30), .9, "paper"))


def cotton():
    """Clouds: cotton wool, pulled apart with two hands and hung on fishing line."""
    import fire
    wool = s.cotton(); q = random.Random(12); line = Bag()
    for i, (x, y, z, L) in enumerate(((-13, 84, 62, 15), (17, 96, 84, 20), (38, 92, 58, 13), (-34, 100, 92, 18))):
        g = Bag(); n = 9
        for j in range(n): t = j / (n - 1) * 2 - 1; fire.lump(g, T(x + t * L * .5, y + q.uniform(-1, 1), z + q.uniform(-.06, .10) * L + .10 * L * (1 - t * t)), L * (.085 + .10 * (1 - t * t)) * q.uniform(.85, 1.2), i * 20 + j, (1.25, .8, .82), 0, .42)
        o = g.done("cotton wool", wool); k.smooth_by(o) if hasattr(k, "smooth_by") else None
        for t in (-.28, .30): pipe("", [(x + t * L, y, z), (x + t * L * .96, y, z + 90)], .035, None, curve=False, sides=5, bag=line)
    for x, e, c_ in ((-26, 13500, (1, .70, .52)), (34, 7500, (.64, .72, 1))): q_ = lamp("torch on the clouds", "AREA", k.aim((x, 52, 40), (x * .2, 96, 74)), e, c_, 9, 9, tag="evening night"); q_.visible_camera = q_.visible_glossy = q_.visible_transmission = False
    line.done("fishing line", s.plain((150, 150, 158), .4, "paper"))


def moon():
    """The moon is a mother-of-pearl button, on a thread."""
    import bench
    M = T(8.5, 130, 128) @ rot(90, "X") @ rot(20); o = bench.button(5.2, 0, s.pearl()); o.matrix_world = M; dk = s.plain((26, 30, 44), .9, "paper"); [lathe("hole in the moon", [(0, 0), (.62, 0)], dk, M @ T(1.35 * math.cos(a), 1.35 * math.sin(a), .03), 0, 32) for a in (math.pi / 4 + i * math.pi / 2 for i in range(4))]; [pipe("thread in the moon", [(1.35 * math.cos(a), 1.35 * math.sin(a), .05), (0, 0, .42), (-1.35 * math.cos(a), -1.35 * math.sin(a), .05)], .16, s.plain((168, 70, 44), .8, "paper"), M) for a in (math.pi / 4, 3 * math.pi / 4)]; pipe("thread of the moon", [(8.5, 130, 128), (8.5, 130, 210)], .05, s.plain((190, 184, 170), .6, "paper"), curve=False, sides=5)


def city():
    """Far away: glass, and a crane, because there is always a crane."""
    room("street, city"); m = city_glass(); g = Bag(); r = random.Random(9)
    if not k.LIGHT: cards(); cotton(); moon()
    for x, y, w, d, h, tw in () if not k.LIGHT else TOWERS:
        q = [np.array(((x + a * w / 2 * t, y + b * d / 2 * t, z))) for z, t in ((0, 1), (h, tw)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for i in range(4): j = (i + 1) % 4; L = w if i % 2 == 0 else d; g.quad([q[i], q[j], q[4 + j], q[4 + i]], [(0, 0), (L, 0), (L * (1 + tw) / 2, h), (L * (1 - tw) / 2, h)], r.random())
        g.quad([q[4], q[5], q[6], q[7]])
    g.done("towers", m); ir = s.plain((60, 60, 62), .6, "crane"); cx, cy, H = 24, 118, 92; pipe("crane", [(cx, cy, 0), (cx, cy, H + 6)], .8, ir, curve=False, sides=4); pipe("jib", [(cx - 34, cy, H + 9), (cx + 12, cy, H - 1)], .5, ir, curve=False, sides=4); pipe("stay", [(cx - 20, cy, H + 6), (cx, cy, H + 6), (cx + 10, cy, H)], .12, ir, curve=False, sides=4); [k.ball("red light", .55, s.glow((255, 30, 14), 3., "crane light"), T(x, cy - 1, z), seg=8) for x, z in ((cx - 34, H + 10), (cx, H + 7.5))]


@s.once
def city_glass():
    x = s.Mix("towers"); u = x.node("ShaderNodeSeparateXYZ", {0: x.uv}); a, b = x.maths("FLOOR", x.mul(u.outputs[0], .9)), x.maths("FLOOR", x.mul(u.outputs[1], .28)); n = x.node("ShaderNodeTexWhiteNoise", {"Vector": x.node("ShaderNodeCombineXYZ", {0: a, 1: b, 2: x.rnd}).outputs[0]}, noise_dimensions="3D").outputs[0]; line = x.mul(x.ramp(x.maths("FRACT", x.mul(u.outputs[1], .28)), .18, .22), x.ramp(x.maths("FRACT", x.mul(u.outputs[0], .9)), .06, .10)); on = x.mul(x.ramp(n, .70, .72), line)
    x.give(x.b.inputs["Emission Color"], s.lin(255, 208, 150)); x.give(x.b.inputs["Emission Strength"], x.mul(on, .16)); return x.done(x.mix(line, s.lin(34, 42, 52), s.lin(70, 92, 112)), .15, Metallic=.4)


def build():
    room("lights"); q = k.lamp("day on the houses opposite", "AREA", k.aim((3, -2.2, 7.5), (3, -10, 3.5)), 900, (.95, .97, 1), 18, 5, tag="day"); q.visible_camera = q.visible_glossy = q.visible_transmission = False      # what this side of the street gives back at noon
    if not k.LIGHT: k.seed(77)
    room("street, opposite"); st = s.stone((128, 120, 108), .7, "pavement"); x = -8.0
    for w, fl, kind, seed, shop in ((5.2, 2, "red", 3, (38, 58, 66)), (4.6, 3, (206, 196, 172), 1, (112, 36, 30)), (5.4, 2, "london", 2, (46, 70, 54)), (4.8, 3, "red", 4, (34, 38, 52)), (5.0, 2, (176, 188, 190), 5, (92, 58, 36)), (4.6, 2, "london", 6, (120, 92, 40))): house(x, w, fl, kind, seed, shop); x += w
    room("street"); k.flags("pavement opposite", -16.6, Y0, X0, Y0 + 2.4, 0, st, .62, seed_=44); floor("road, under", -16.6, Y0, X0 + 4, -OUT, -.24, s.plain((40, 38, 36), .95, "road")); floor("road, side", W + OUT, -OUT, X0 + 4, 30, -.24, s.plain((40, 38, 36), .95, "road")); g = Bag(); r = k.R
    for i in range(int((X0 - W - OUT - 2.3) / .20)):
        for j in range(int(26 / .13)) if not k.LIGHT else []: g.box((.188, .118, .12), T(W + OUT + 2.42 + i * .20, -3.1 + j * .13, -.18 + r.uniform(-.005, .005)) @ rot(r.uniform(-1.6, 1.6), "X"), .028, 1)
    for i in range(int((X0 - 13.6) / .13)):
        for j in range(18) if not k.LIGHT else []: g.box((.118, .188, .12), T(13.69 + i * .13, -3.15 - j * .20 - (.1 if i % 2 else 0), -.18 + r.uniform(-.005, .005)), .028, 1)
    g.done("setts", s.stone((74, 72, 72), .95, "setts")); viaduct(); neighbours(); city(); room("street"); lamp_post(-1.2, -2.5); lamp_post(12.6, -2.45); room("street, opposite"); lamp_post(5.6, Y0 + 2.0); room("street"); ir = s.black()
    for x in (3.0, 4.2, 6.8, 8.0): lathe("bollard", [(0, 0), (.13, 0), (.13, .06), (.115, .08), (.10, .55), (.115, .58), (.09, .62), (.085, .82), (.105, .86), (.10, .90), (.055, .93), (.06, .97), (.045, 1.02), (0, 1.03)], ir, T(x, -2.55, 0), .008)      # old ship's cannon, buried nose down: that is what London did with them
