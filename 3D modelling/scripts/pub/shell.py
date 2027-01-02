# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The building: walls, floors, beams, stairs, windows, doors, the front, the roof. Nothing that can be carried away."""
import math
import numpy as np
from mathutils import Vector, Matrix

import kit as k, stuff as s
from kit import T, rot, at, Bag, room, box, slab, lathe, pipe, wall, floor
from plan import *

WHITE = (226, 224, 214); DARK = (22, 30, 28); RUST = (168, 59, 21); CREAM = (222, 204, 168); GREEN = (38, 52, 44)


# ---- windows and doors ----

def sash(M, w, h, across=3, up=4, open_=0., curtain=None):
    """An English sash window in its box, its front to -y, standing on z = 0 of M. Two frames that slide past each other."""
    P = s.paint(WHITE, .55, "window paint", .4); g = Bag(); gl = Bag(); b = .055
    for sg in (1, -1): g.box((.09, .14, h), M @ T(sg * (w / 2 - .045), .07, h / 2), .004, 1)
    g.box((w, .14, .06), M @ T(0, .07, h - .03), .004, 1); g.box((w + .16, .26, .055), M @ T(0, .02, -.02), .008, 1)
    iw, half = w - .18, (h - .06) / 2 + .02
    for q, (y, z0) in enumerate(((.045, half - .04 - open_ * 0), (.095, 0 + open_))):
        for sg in (1, -1): g.box((b, .038, half), M @ T(sg * (iw - b) / 2, y, z0 + half / 2), .003, 1); g.box((iw, .038, b), M @ T(0, y, z0 + half / 2 + sg * (half - b) / 2), .003, 1)
        for i in range(1, across): g.box((.018, .03, half - b), M @ T(-iw / 2 + b / 2 + (iw - b) * i / across, y, z0 + half / 2), .002, 1)
        for j in range(1, up // 2): g.box((iw - b, .03, .018), M @ T(0, y, z0 + b / 2 + (half - b) * j / (up // 2)), .002, 1)
        gl.quad([M @ Vector(p) for p in ((-iw / 2, y, z0), (iw / 2, y, z0), (iw / 2, y, z0 + half), (-iw / 2, y, z0 + half))])
    g.done("sash window", P); gl.done("panes", s.pane()); lathe("sash catch", [(0, 0), (.014, 0), (.014, .012), (.005, .02), (.008, .035), (0, .04)], s.brass(.1), M @ T(0, .12, half - .01) @ rot(90, "X"))


def leaf(objects, hinge, swing):
    """This door can move: in the browser it opens when somebody comes near."""
    for o in objects: o["leaf"] = [*hinge, swing]


def door(M, w, h, mat, panes=False, turn=0, lock=1, rows=((.12, .62), (.78, .95)), thick=.045, glass=None, plate=True, swing=0):
    """A panelled door hung at x = 0 of M, opening round it, front to -y."""
    D = M @ rot(turn); g = Bag(); st = .11; ins = Bag(); here = set(k._here[0].objects)
    g.box((st, thick, h), D @ T(st / 2, 0, h / 2), .003, 1); g.box((st, thick, h), D @ T(w - st / 2, 0, h / 2), .003, 1); zs = [0] + [z * h for r in rows for z in r] + [h]
    for a, b in zip(zs[::2], zs[1::2]): g.box((w - 2 * st, thick, b - a), D @ T(w / 2, 0, (a + b) / 2), .003, 1)
    for i, (a, b) in enumerate(rows):
        a, b = a * h, b * h; cols = 1 if (panes and i == len(rows) - 1) else 2; cw = (w - 2 * st - (cols - 1) * .09) / cols
        if cols == 2: g.box((.09, thick, b - a), D @ T(w / 2, 0, (a + b) / 2), .003, 1)
        for c in range(cols):
            cx = st + cw / 2 + c * (cw + .09)
            if panes and i == len(rows) - 1:
                ins.quad([D @ Vector(p) for p in ((cx - cw / 2, 0, a), (cx + cw / 2, 0, a), (cx + cw / 2, 0, b), (cx - cw / 2, 0, b))], [(0, 0), (1, 0), (1, 1), (0, 1)])
            else: g.box((cw + .01, .016, b - a + .01), D @ T(cx, 0, (a + b) / 2), .001, 1); g.box((cw - .07, .030, b - a - .07), D @ T(cx, 0, (a + b) / 2), .010, 1)
    g.done("door", mat); ins.done("door glass", glass or s.pane(dull=.35))
    for sg in (1, -1):
        K = D @ T(w - st / 2, sg * thick / 2, h * .47) @ rot(-90 * sg, "X"); lathe("door knob", [(0, -.002), (.026, -.002), (.026, .004), (.009, .008), (.009, .030), (.026, .042), (.030, .056), (.022, .068), (0, .072)], s.brass(.2), K)
        if plate: slab_ = box("finger plate", (.07, .003, .28), s.brass(.3), D @ T(w - st / 2, sg * (thick / 2 + .001), h * .60), .001)
    for z in (.2, h - .25): box("hinge", (.012, .05, .10), s.iron(.2), D @ T(0, 0, z), .003)
    if swing: leaf(set(k._here[0].objects) - here, M.translation, swing)


def galley(M, w, h, mat, swing):
    """The swing door of a kitchen: a round window, a brass plate to push and one for the boots, nothing to turn."""
    g, here, br, r, cz, t = Bag(), set(k._here[0].objects), s.brass(.35), .15, 1.50, .045; c = r + .03; part = lambda x0, x1, z0, z1: g.box((x1 - x0, t, z1 - z0), M @ T((x0 + x1) / 2, 0, (z0 + z1) / 2), .004, 1, long=2); part(0, w, 0, cz - c); part(0, w, cz + c, h); part(0, w / 2 - c, cz - c, cz + c); part(w / 2 + c, w, cz - c, cz + c); n = 24
    for i in range(n):
        q = [(math.cos(a), math.sin(a)) for a in (2 * math.pi * i / n, 2 * math.pi * (i + 1) / n)]; out = [(x * c / max(abs(x), abs(z)), z * c / max(abs(x), abs(z))) for x, z in q]
        for sg in (1, -1): p = [(q[0][0] * r, q[0][1] * r), out[0], out[1], (q[1][0] * r, q[1][1] * r)]; g.quad([M @ Vector((w / 2 + x, -sg * t / 2, cz + z)) for x, z in p[::sg]], [(cz + z, x) for x, z in p[::sg]], .5)
    g.done("door", mat); P = M @ T(w / 2, 0, cz) @ rot(90, "X"); lathe("door glass", [(0, 0), (r, 0)], s.pane(dull=.1), P, 0, 32); lathe("porthole", [(r - .004, -t / 2 - .008), (r + .012, -t / 2 - .016), (r + .032, -t / 2 - .010), (r + .036, -t / 2 + .002), (r, -t / 2 + .004), (r, t / 2 - .004), (r + .036, t / 2 - .002), (r + .032, t / 2 + .010), (r + .012, t / 2 + .016), (r - .004, t / 2 + .008), (r - .004, -t / 2 - .008)], br, P, .003, 40)
    for sg in (1, -1): box("kick plate", (w - .05, .003, .24), br, M @ T(w / 2, sg * (t / 2 + .001), .16), .001); box("push plate", (.09, .003, .30), br, M @ T(w - .09, sg * (t / 2 + .001), 1.06), .001); [lathe("bolt", [(0, 0), (.007, 0), (.005, .004), (0, .005)], br, P @ rot(a) @ T(r + .022, 0, sg * (t / 2 + .010)) @ (rot(180, "X") if sg < 0 else T()), 0, 8) for a in range(0, 360, 60)]
    for z in (.2, h - .25): box("hinge", (.012, .05, .10), s.iron(.2), M @ T(0, 0, z), .003)
    leaf(set(k._here[0].objects) - here, M.translation, swing)


def lining(M, w, h, mat, deep=.16, wide=.09, head=True):
    """The frame round a doorway, front to -y, the opening from x = 0 to w."""
    g = Bag()
    for y in (-deep / 2 - .012, deep / 2 + .012):
        for x in (-wide / 2, w + wide / 2): g.box((wide, .025, h + wide), M @ T(x, y, (h + wide) / 2), .005, 2)
        g.box((w + 2 * wide, .028, wide), M @ T(w / 2, y, h + wide / 2), .005, 2)
    for x in (.008, w - .008): g.box((.016, deep, h), M @ T(x, 0, h / 2), .002, 1)
    g.box((w, deep, .016), M @ T(w / 2, 0, h - .008), .002, 1); g.done("door frame", mat)


# ---- the walls ----

def walls():
    br, cr = s.brick("london"), s.plaster(CREAM, .7); wc, day = s.plaster((214, 206, 188), .3), s.plaster((206, 200, 186), .25); mk, us = s.emulsion((238, 236, 230), "Miko's white wall", 1.7), s.emulsion((156, 154, 149), "their grey wall", 1.3); mid = 5.475; old = s.brick("cellar"); wt = s.glazed((226, 220, 204), (.15, .075), "kitchen tile"); top = Z["attic"] - .02
    # outside: front
    room("outside, front"); f = FRONT
    wall("front, bar", (W, 0), (0, 0), 0, 3.0, OUT, [(W - b, W - a, c, d) for a, b, c, d in f["windows"]] + [(W - f["door"][1], W - f["door"][0], 0, f["door"][3])], cr, br, corner=(OUT, OUT)); F = Z["rooms"]
    wall("front, rooms", (W, 0), (0, 0), 3.0, top + .75, OUT, [(W - b, W - a, F + .28, F + 2.38) for a, b in f["sash"]], [(W - mid, us), (W, mk)], br, corner=(OUT, OUT))
    room("outside, side"); d = SIDE; KZ = 3.25
    wall("side, bar", (W, D), (W, 0), 0, 3.0, OUT, [(D - b, D - a, c, e) for a, b, c, e in d["bar"] + d["kitchen"]] + [(D - d["yard"][1], D - d["yard"][0], 0, d["yard"][3])], cr, br)
    wall("side, rooms", (W, HOUSE), (W, 0), 3.0, top + .75, OUT, [(HOUSE - b, HOUSE - a, F + .28, F + 2.38) for a, b in d["sash"]] + [(HOUSE - d["corridor"][1], HOUSE - d["corridor"][0], F + .7, F + 2.2)], [(HOUSE - 5.675, day), (HOUSE, us)], br); wall("side, kitchen parapet", (W, D), (W, HOUSE), 3.0, 3.75, OUT, [], br, br)
    room("outside, neighbour"); fy0, fy1 = FIRE; wall("party wall, bar", (0, 0), (0, D), 0, 3.0, OUT, [(fy0, fy1, 0, 1.95)], cr, br); wall("party wall, rooms", (0, 0), (0, WING), 3.0, top + .75, OUT, [], [(5.675, mk), (WING, day)], br)
    room("outside, back"); wall("back wall", (0, D), (W, D), 0, 3.75, OUT, [(4.1, 4.98, 0, 2.1)], wc, br, corner=(OUT, OUT)); wall("house, back", (5.73, HOUSE), (W, HOUSE), 3.0, top + .5, .3, [(1.97, 2.97, F + .9, F + 2.2)], day, br, foot=False, corner=(0, OUT - .004)); wall("wing, back", (0, WING), (5.7, WING), 3.0, top - .1, .3, [(BATH[0], BATH[1], F + BATH[2], F + BATH[3]), (3.55, 4.4, F + .8, F + 2.2)], day, br, foot=False, corner=(OUT, .2)); wall("wing, side", (5.7, WING), (5.7, HOUSE), 3.0, top - .1, .2, [], day, br, foot=False)
    # inside, ground floor
    room("walls, bar"); wall("bar, back wall", (0, SALOON), (W, SALOON), 0, 3.0, IN, [(.45, 2.95, 0, 2.3), (3.52, 4.42, 0, 2.08), (PASS[0], PASS[1], PASS[2], PASS[3]), (*GALLEY, 0, 2.08)], cr, cr); wall("back room | women", (0, 11.5), (3.3, 11.5), 0, 3.0, IN, [], cr, wc); wall("women | men", (0, 13.05), (3.3, 13.05), 0, 3.0, .12, [], wc, wc)
    wall("hall, left", (3.3, D), (3.3, 7.75), 0, 3.0, IN, [(D - 12.85, D - 12.1, 0, 2.05), (D - 14.3, D - 13.55, 0, 2.05)], wc, cr); wall("hall | kitchen", (5.55, D), (5.55, 7.75), 0, 3.0, IN, [(D - 13.95, D - 13.1, 0, 2.08)], cr, wt)
    # first floor
    room("walls, rooms"); wall("rooms | corridor", (0, 5.6), (W, 5.6), F, CEIL["rooms"], IN, [(3.95, 4.8, F, F + 2.12), (6.2, 7.05, F, F + 2.12)], [(mid, mk), (W, us)], day); wall("Miko | them", (5.4, 5.6), (5.4, 0), F, CEIL["rooms"], IN, [], mk, us); wall("corridor, back", (0, 7.05), (5.7, 7.05), F, CEIL["rooms"], IN, [(1.2, 2.0, F, F + 2.12), (3.45, 5.6, F, CEIL["rooms"] - .25)], day, day); wall("bathroom wall", (3.3, WING), (3.3, HOUSE), F, CEIL["rooms"], IN, [], day, day)
    # cellar
    room("cellar, front"); c = Z["cellar"]; wall("cellar, front", (W, 0), (0, 0), c, -.3, .5, [(W - 3.0, W - .9, c + 1.55, -.55), (W - 10.1, W - 8.0, c + 1.55, -.55)], old, old); wall("cellar, left", (0, 0), (0, D), c, -.3, .5, [], old, old); room("cellar, right"); wall("cellar, right", (W, D), (W, 0), c, -.3, .5, [], old, old); room("walls, cellar")
    wall("cellar | workshop", (0, SALOON), (W, SALOON), c, -.3, IN, [(TUN[0] - .95, TUN[0] + .95, c, c + 2.04)], old, old); wall("cellar, end", (0, 13.9), (5.7, 13.9), c, -.3, .4, [], old, old); wall("cellar | stairs", (4.5, 13.0), (4.5, 7.75), c, -.02, .1, [], old, old); wall("stairs, right", (5.55, 13.9), (5.55, 7.75), c, -.02, .15, [], old, old); wall("stairs, front", (5.55, 7.75), (4.6, 7.75), c, -.3, .1, [], old, old)


def floors():
    F, A, c = Z["rooms"], Z["attic"], Z["cellar"]; dark, lime = s.elm(), s.plaster((216, 198, 160), .9, "ceiling"); st = STAIR
    room("floor, bar"); k.seed(1); hall = (st["x0"] - .02, st["top"], st["x1"], st["bottom"]); k.boards("bar floor", 0, 1.35, W, 5.1, 0, dark, "x", .22, 2.4, gap=.004, uneven=.0048); k.flags("flagstones by the door", 0, 0, W, 1.35, 0, s.stone(wet=.6, slabs=True), .52, fine=.0055); k.flags("flagstones by the bar", 0, 5.1, W, SALOON + .02, 0, s.stone(wet=.6, slabs=True), .56, fine=.0055, seed_=5); k.boards("back room floor", 0, SALOON, 3.35, 11.55, 0, dark, "y", .2)
    chk = lambda i, j: (i + j) % 2; k.tiles("kitchen floor", 5.62, SALOON, W, D, 0, [s.quarry(), s.quarry((44, 36, 34))], .20, .004, pick=chk); k.flags("hall floor", 3.35, SALOON, 5.62, st["top"], 0, s.stone(wet=.4, slabs=True), .5, fine=.0055, holes=[], seed_=8); k.flags("hall floor, side", 3.35, st["top"], hall[0], D, 0, s.stone(wet=.4, slabs=True), .5, fine=.0055, seed_=9); k.flags("hall floor, back", hall[0], st["bottom"], 5.62, D, 0, s.stone(wet=.4, slabs=True), .5, fine=.0055, seed_=10)
    k.tiles("women's floor", 0, 11.6, 3.35, 13.1, 0, [s.quarry((206, 198, 180)), s.quarry((36, 44, 48))], .10, .003, pick=lambda i, j: int(i % 3 == 1 and j % 3 == 1)); k.tiles("men's floor", 0, 13.1, 3.35, D, 0, [s.quarry((206, 198, 180)), s.quarry((36, 44, 48))], .10, .003, pick=lambda i, j: int(i % 3 == 1 and j % 3 == 1))
    mo = s.plain((92, 82, 70) if k.LIGHT else (96, 78, 58), .95, "mortar"); lo = 0 if k.LIGHT else -.036      # under the slabs of the film version it lies deep: their joints are filled by kit.flags()
    [floor("under the floor", x0, a, x1, b, -.045 if k.SIMPLE else q if q < -.02 else -.010 if k.LIGHT else -.011, mo, [(st["x0"] - .02, st["top"], st["x1"] + .02, st["bottom"])] if b == D and x0 == 3.35 else []) for x0, x1, a, b, q in ((0, W, 0, 1.35, lo), (0, W, 1.35, 5.1, -.030), (0, W, 5.1, SALOON, lo), (0, 3.35, SALOON, D, 0), (3.35, 5.62, SALOON, D, lo), (5.62, W, SALOON, D, 0))]; room("floor, cellar"); floor("under the flags", 0, 0, W, 13.95, c - (.045 if k.SIMPLE else .009 if k.LIGHT else .019), mo)
    room("cut edges"); jo = s.beam(); [(slab("edge", (0, -.03, z0), (W, -.001, z1), m), slab("edge", (W + .001, 0, z0), (W + .03, y, z1), m)) for z0, z1, y, m in ((-.32, -.025, D, s.brick("cellar")), (3.0, F - .025, HOUSE, jo), (CEIL["rooms"], A - .025, HOUSE, jo))]      # what the saw shows in the picture of the open house
    room("ceiling, bar"); lan = LANTERN; floor("ceiling, bar", 0, 0, W, SALOON + .1, 3.0, lime, up=False); floor("ceiling, back room", 0, SALOON, 3.35, 11.55, 3.0, lime, up=False); floor("ceiling, hall", 3.35, SALOON, 5.62, D, 3.0, lime, [(*hall[:3], WING)], up=False); floor("ceiling, wc", 0, 11.55, 3.35, D, 3.0, s.plaster((224, 220, 208), .3), up=False); floor("ceiling, kitchen", 5.62, SALOON, W, D, 3.0, s.plaster((224, 220, 208), .5), [lan], up=False)
    g = Bag(); sb = s.beam(); k.seed(12)
    for i, x in enumerate(np.arange(.25, W, .46)): wavy("joist", (x, 0, 2.935), (x + k.R.uniform(-.02, .02), SALOON, 2.935), .105, .13, sb, i, 26)
    for i, x in enumerate(np.arange(.35, 3.3, .46)): wavy("joist", (x, 7.72, 2.935), (x, 11.52, 2.935), .105, .13, sb, 40 + i, 16)
    wavy("great beam", (0, 3.7, 2.76), (W, 3.7, 2.76), .30, .30, sb); wavy("beam over the bar", (0, SALOON - .18, 2.76), (W, SALOON - .18, 2.76), .26, .26, sb); wavy("beam, front", (0, .16, 2.80), (W, .16, 2.80), .24, .24, sb)
    room("floor, rooms"); k.seed(3); pb = s.painted(); k.boards("Miko's floor", 0, 0, 5.45, 5.65, F, s.wood((146, 120, 92), (84, 62, 44), .06, .7, "bedroom boards, scrubbed", .8, .7, carved=True, vary=.62, mended=.05), "x", .23, 2.6, gap=.0055, uneven=.0042); k.boards("their floor", 5.45, 0, W, 5.65, F, s.wood((146, 120, 92), (84, 62, 44), .06, .7, "bedroom boards, scrubbed", .8, .7, carved=True, vary=.62, mended=.05), "x", .23, 2.6, gap=.0055, uneven=.0042); k.boards("corridor floor", 0, 5.65, W, HOUSE, F, dark, "x", .18); k.boards("landing floor", 3.3, HOUSE, 4.6, WING, F, dark, "y", .18); k.boards("landing", 4.6, HOUSE, 5.7, st["top"], F, dark, "y", .18); floor("under the bathroom tiles", 0, HOUSE, 3.3, WING, F - (.045 if k.SIMPLE else .010), s.plain((92, 82, 70), .95, "mortar")); k.tiles("bathroom floor", 0, HOUSE - .15, 3.3, WING, F, [s.quarry((214, 206, 188)), s.quarry((40, 48, 50))], .165, .003, pick=lambda i, j: (i + j) % 2)
    if k.SIMPLE: floor("under the boards", 0, 0, W, HOUSE, F - .045, mo); floor("under the landing", 3.3, HOUSE, 5.7, st["top"], F - .045, mo); floor("under the landing, side", 3.3, st["top"], 4.6, WING, F - .045, mo); room("floor, attic"); floor("under the attic boards", 0, 0, W, HOUSE - .02, A - .045, mo, [HATCH])
    room("ceiling, rooms"); wh = s.plaster((228, 222, 208), .25, "white ceiling"); floor("ceiling, rooms", 0, 0, W, HOUSE, CEIL["rooms"], wh, [HATCH], up=False); floor("ceiling, wing", 0, HOUSE, 5.7, WING, CEIL["rooms"], wh, up=False)
    room("floor, attic"); k.seed(4); k.boards("attic floor", 0, 0, W, HOUSE - .02, A, s.wood((122, 108, 92), (68, 57, 47), 0., .4, "attic boards", .7, .6, carved=True), "x", .24, 3.4, gap=.007, holes=[HATCH], uneven=.004)
    room("floor, cellar"); k.seed(5); k.flags("workshop floor", 0, 0, W, SALOON + .15, c, s.stone((112, 104, 94), .9), .52, fine=.0085, seed_=21); k.flags("beer cellar floor", 0, SALOON + .15, 5.6, 13.95, c, s.stone((104, 94, 82), .9), .6, fine=.0085, seed_=22)


def wavy(name, a, b, wide, high, mat, seed=0, n=40, **how):
    """A tree squared with an adze: no side is straight, no edge is sharp. In the film version every cut of it is real."""
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); up = np.array((0, 0, 1.)) if abs(d[2]) < .9 else np.array((1., 0, 0)); side = np.cross(up, d); side /= np.linalg.norm(side); up = np.cross(d, side); seed = seed + int(abs(a.sum() + b.sum()) * 100); r = np.random.default_rng(seed); g = Bag(); c = .17; L = np.linalg.norm(b - a); film = not k.LIGHT and min(wide, high) > .05; n = int(L / .013) + 2 if film else n
    ring = [(-1, -1 + c), (-1, 1 - c), (-1 + c, 1), (1 - c, 1), (1, 1 - c), (1, -1 + c), (1 - c, -1), (-1 + c, -1), (-1, -1 + c)]; t = np.linspace(0, 1, n); f = lambda: np.interp(t, np.linspace(0, 1, 11), r.normal(0, .055 * min(wide, high), 11)) + (0 if film else np.repeat(r.normal(0, .016 * min(wide, high), n // 3 + 1), 3)[:n]); w1, w2, h1, h2 = f(), f(), f(), f(); P = np.zeros((n, 9, 3)); UV = np.zeros((n, 9, 2)); u = np.r_[0, np.cumsum([math.dist((p[0] * wide / 2, p[1] * high / 2), (q[0] * wide / 2, q[1] * high / 2)) for p, q in zip(ring, ring[1:])])]
    for j, (x, z) in enumerate(ring): P[:, j] = a + np.outer(t * L, d) + np.outer(x * wide / 2 + np.where(x < 0, w1, w2), side) + np.outer(z * high / 2 + np.where(z < 0, h1, h2), up); UV[:, j] = np.stack([t * L, np.full(n, u[j])], -1)
    if film:
        import carve
        m = int(u[-1] / .0042) + 1; at_ = np.linspace(0, u[-1], m); j = np.clip(np.searchsorted(u, at_, "right") - 1, 0, 7); q = ((at_ - u[j]) / (u[j + 1] - u[j]))[None, :, None]; D, C = carve.grain(L, u[-1], n, m, seed, **{"cracks": 1 + (L > .9) + (L > 2.) + int(L / 4), "knots": max(1, int(L * .5)), "lines": .85, "bites": 0, "hewn": .72, "long": (1., 2.3), **how}); g.grid(carve.onto(P[:, j] * (1 - q) + P[:, j + 1] * q, D), np.stack(np.broadcast_arrays((t * L)[:, None], at_[None]), -1), .37, close=True)
    else:
        for j in range(8): g.grid(P[:, j:j + 2], UV[:, j:j + 2], .37)
    for e, sg in ((0, 1), (-1, -1)): q = P[e]; [g.quad([q[0], q[i], q[i + 1], q[7]][::sg]) for i in (1, 3, 5)]
    o = g.done(name, mat); return carve.told(o, [C]) if film else o


# ---- vaults ----

def vaults():
    """The cellar: six groin vaults on two pillars, older than the house on top of them."""
    room("ceiling, cellar"); c = Z["cellar"]; bx, by = W / 3, SALOON / 2; spring, rise = c + 1.50, CEIL["cellar"] - c - 1.50; n = 24 if k.LIGHT else 56; B = s.brick("cellar"); V_ = B if k.LIGHT else s.claybrick("cellar", sheet=True); g = Bag(); rib = Bag()
    prof = lambda t: rise * math.sqrt(max(0, 1 - (2 * t - 1) ** 2))                    # half an ellipse over one bay
    arc = np.r_[0, np.cumsum([math.hypot(1 / n, 0) for _ in range(n)])]; ts = [.5 - .5 * math.cos(math.pi * i / n) for i in range(n + 1)]; al = [0]
    pw = .26
    for a, b in zip(ts, ts[1:]): al.append(al[-1] + math.hypot((b - a) * (bx - 2 * pw), prof(b) - prof(a)))
    for i in range(3):
        for j in range(2):
            x0, x1, y0, y1 = i * bx + (pw if i else 0), (i + 1) * bx - (pw if i < 2 else 0), j * by + (pw if j else 0), (j + 1) * by - (pw if j < 1 else 0)
            for tri in range(4):                                                      # four curved triangles meet in the middle
                P = np.zeros((n + 1, n // 2 + 1, 3)); UV = np.zeros((n + 1, n // 2 + 1, 2))
                for a in range(n + 1):
                    t = ts[a]
                    for q in range(n // 2 + 1):
                        m = min(t, 1 - t) * q / (n // 2)
                        if tri in (0, 2): x, y = x0 + t * (x1 - x0), (y0 + m * (y1 - y0)) if tri == 0 else (y1 - m * (y1 - y0)); UV[a, q] = (y, al[a])
                        else: y, x = y0 + t * (y1 - y0), (x0 + m * (x1 - x0)) if tri == 1 else (x1 - m * (x1 - x0)); UV[a, q] = (x, al[a])
                        P[a, q] = (x, y, spring + prof(t))
                masonry_(g, P, UV, tri in (0, 3))
    m = s.steel(1.)
    # the arches between the bays, on the pillars and against the walls
    for i in range(1, 3):
        for j in range(2): arch(g, (i * bx, j * by + (pw if j else 0)), (i * bx, (j + 1) * by - (pw if j < 1 else 0)), spring, prof, 2 * pw, n, ts)
    for i in range(3): arch(g, (i * bx + (pw if i else 0), by), ((i + 1) * bx - (pw if i < 2 else 0), by), spring, prof, 2 * pw, n, ts)
    g.done("vaults", V_); p = Bag(); st = s.stone((122, 112, 98), .3)
    for i in (1, 2):
        x, y = i * bx, by
        if not k.LIGHT: __import__("masonry").pillar("pillar", x, y, pw, c + .14, spring - .07)
        for b, a in () if not k.LIGHT else (((x + pw, y - pw), (x - pw, y - pw)), ((x + pw, y + pw), (x + pw, y - pw)), ((x - pw, y + pw), (x + pw, y + pw)), ((x - pw, y - pw), (x - pw, y + pw))): wall("pillar", a, b, c, spring + .3, .002 if k.LIGHT else .04, [], B, B)
        p.box((.66, .66, .14), T(x, y, c + .07), .02, 2); p.box((.62, .62, .09), T(x, y, spring - .03), .02, 2)
    for i in (1, 2):
        for y, sg in ((0, 1), (SALOON, -1)): p.box((.56, .16, .09), T(i * bx, y + sg * .08, spring - .03), .02, 2); wall("pier", *(((i * bx + pw, y + .14), (i * bx - pw, y + .14)) if sg > 0 else ((i * bx - pw, y - .14), (i * bx + pw, y - .14))), c, spring + .02, .14, [], B, B)
    p.done("caps and feet", st); room("ceiling, beer cellar"); g = Bag(); half = 4.5; nn = 30; P = np.zeros((2, nn + 1, 3)); UV = np.zeros((2, nn + 1, 2)); u = 0
    for a in range(nn + 1):
        t = a / nn; x = t * half; z = c + 1.7 + 1.1 * math.sin(math.pi * t) ** .7; u += 0 if a == 0 else math.hypot(half / nn, z - P[0, a - 1, 2]); P[0, a], P[1, a] = (x, 7.75, z), (x, 13.9, z); UV[0, a], UV[1, a] = (0, u), (6.15, u)
    masonry_(g, np.swapaxes(P, 0, 1), np.swapaxes(UV, 0, 1), False); g.done("cellar vault", V_); floor("stairs, under the hall", 4.6, 12.6, 5.55, 13.9, -.3, s.plaster((150, 136, 112), 1.), up=False)


def masonry_(g, P, UV, flip):
    """The film version is really laid, brick by brick; the others show a picture of it."""
    if k.LIGHT: g.grid(P, UV, .5, flip=flip); return
    import masonry; masonry.sheet(g, P, UV, flip, **masonry.CELLAR)


def arch(g, a, b, spring, prof, wide, n, ts):
    """The underside of an arch from a to b."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); d /= L; m = np.array((-d[1], d[0])) * wide / 2; P = np.zeros((n + 1, 3, 3)); UV = np.zeros((n + 1, 3, 2)); u = 0
    for i, t in enumerate(ts):
        q = a + d * L * t; z = spring + prof(t); u += 0 if i == 0 else math.dist((*q, z), P[i - 1, 1])
        for j, sg in enumerate((-1, 0, 1)): P[i, j] = (*(q + sg * m), z); UV[i, j] = (sg * wide / 2, u)
    masonry_(g, P, UV, False)


# ---- stairs ----

def runner(st, n, go, up, wide=.62):
    """A carpet up the stairs, as every house like this one has: wool, over every nose, and a brass rod in every corner to hold it. It ends under the nose of the landing."""
    room("stairs, carpet"); x = (st["x0"] + st["x1"]) / 2 + .015; q = .003; L = []
    for i in range(n): y, z0, z1 = st["bottom"] - i * go, i * up, (i + 1) * up; L += [(y + q, z0 + q), (y + q, z1 - .032 - q), (y + .027 + q, z1 - .032 - q), (y + .027 + q, z1 + q)]
    L = np.array(L[:-2]); far = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]; d = far[-1]; br = s.brass(.35)
    if k.LIGHT:
        g = Bag(); m = s.shown("runner.png", rough=.95); H = .006
        for (ya, za), (yb, zb), a, b in zip(L, L[1:], far / d, far[1:] / d): o = np.array((zb - za, -(yb - ya))); o = o / np.linalg.norm(o) * H; g.quad([(x + wide / 2, ya + o[0], za + o[1]), (x - wide / 2, ya + o[0], za + o[1]), (x - wide / 2, yb + o[0], zb + o[1]), (x + wide / 2, yb + o[0], zb + o[1])], [(1, a), (0, a), (0, b), (1, b)], .5)
        g.done("stair carpet", m)
    else:
        import cellar
        t = np.linspace(0, d, int(d / .002)); P = np.stack([np.interp(t, far, L[:, i]) for i in (0, 1)], 1); K = np.hanning(13); K /= K.sum(); E = np.pad(P, ((6, 6), (0, 0)), "edge"); P = np.stack([np.convolve(E[:, i], K, "valid") for i in (0, 1)], 1); D = np.gradient(P, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True); N = np.stack([D[:, 1], -D[:, 0]], 1)
        on = lambda V: np.stack([x + V[:, 0], *(np.interp(V[:, 1], t, P[:, i]) + V[:, 2] * np.interp(V[:, 1], t, N[:, i]) for i in (0, 1))], -1); cellar.needlework("runner.png", wide, d, T(), on, 672)
    for i in range(n):
        y, z = st["bottom"] - i * go + .018, i * up + .017; pipe("stair rod", [(x - wide / 2 - .035, y, z), (x + wide / 2 + .035, y, z)], .0065, br, curve=False, sides=6 if k.LIGHT else 16)
        for sg in (1, -1): k.ball("rod end", .0115, br, T(x + sg * (wide / 2 + .042), y, z), seg=6 if k.LIGHT else 12); box("rod eye", (.012, .024, .020), br, T(x + sg * (wide / 2 + .020), y - .008, z), .003)



def stairs():
    st = STAIR; n, x0, x1 = st["steps"], st["x0"], st["x1"]; go = (st["bottom"] - st["top"]) / n; ok, wh = s.oak(), s.paint((206, 198, 180), .4); tread = s.wood((128, 82, 48), (60, 34, 19), .35, .8, "stair treads", 1., 1.2)
    room("stairs, up"); up = Z["rooms"] / n; g, w, bal = Bag(), Bag(), Bag()
    for i in range(n):
        y = st["bottom"] - i * go; z = (i + 1) * up; g.box((x1 - x0 + .03, go + .03, .032), T((x0 + x1) / 2 - .01, y - go / 2 + .012, z - .016), .008, 2, long=0); w.box((x1 - x0, .018, up - .03), T((x0 + x1) / 2, y - .009, z - up / 2 - .016), .001, 1, long=0)
        for q in (.25, .75): yy = y - go * q; k.lathe("", [(.012, 0), (.012, .10), (.019, .13), (.019, .15), (.011, .19), (.017, .36), (.010, .58), (.017, .64), (.012, .67), (.012, .86 - (q - .25) * up * .5 + (q - .25) * up)], None, T(x0 + .02, yy, z), .002, 10, bag=bal)
    g.done("treads", tread); w.done("risers", wh); bal.done("balusters", ok); a, b = Vector((x0 + .02, st["bottom"], up + .84)), Vector((x0 + .02, st["top"], Z["rooms"] + .88)); pipe("handrail", [a, b], .032, s.seat(), curve=False, sides=16, flat=.8)
    for y, z in ((st["bottom"] + .03, 0), (st["top"] - .03, Z["rooms"])): box("newel post", (.095, .095, 1.12), ok, T(x0 + .02, y, z + .56), .008); lathe("newel cap", [(0, 0), (.055, 0), (.061, .008), (.061, .016), (.044, .026), (.031, .036), *[(.054 * math.cos(q), .088 + .054 * math.sin(q)) for q in np.linspace(-.95, math.pi / 2, 5 if k.LIGHT else 22)]], ok, T(x0 + .02, y, z + 1.12), .004, None if k.LIGHT else 72)
    g = Bag()                                                             # the string, and the panelled side under it
    y0, y1 = st["bottom"], st["top"]; sl = Z["rooms"] / (y0 - y1); P = lambda y, z, x=x0 - .01: (x, y, z); L = 24
    for i in range(L):
        ya, yb = y0 - (y0 - y1) * i / L, y0 - (y0 - y1) * (i + 1) / L; za, zb = (y0 - ya) * sl, (y0 - yb) * sl; g.quad([P(ya, za - .10), P(yb, zb - .10), P(yb, zb + .24), P(ya, za + .24)][::-1], [(ya, 0), (yb, 0), (yb, .3), (ya, .3)][::-1], .3)
        g.quad([P(ya, za - .10, x1), P(yb, zb - .10, x1), P(yb, zb - .10), P(ya, za - .10)], None, .4)
    g.box((.032, .80, .345), T(x0 - .030, st["top"] + .34, 3.140), .004, 1, long=1)      # the trimmer: where the stairs go through the ceiling no daylight comes past them
    g.done("string", ok); room("hall, panelling"); X = 4.55                 # the wall under the stairs. One of its panels is a door (JIB)
    g = Bag(); ys = [7.75, JIB[0], JIB[1], 9.15, 9.85, 10.55, 11.25, 11.95, st["bottom"]]
    for a, b in zip(ys, ys[1:]):
        h = lambda y: min(3.0, max(0, (st["bottom"] - y) * sl - .10)) if y > st["top"] else 3.0
        ha, hb = h(a), h(b)
        if max(ha, hb) < .1: continue
        jib = a == JIB[0]; w = b - a; whole = g; g = Bag() if jib else g
        for sg_x in ((X + .04,) if not jib else ()): g.quad([(sg_x, b, 0), (sg_x, a, 0), (sg_x, a, ha), (sg_x, b, hb)], [(0, b), (0, a), (ha, a), (hb, b)], .3); g.quad([(sg_x + .03, a, 0), (sg_x + .03, b, 0), (sg_x + .03, b, hb), (sg_x + .03, a, ha)], None, .35)
        m = min(ha, hb)
        if m > .5:
            tops = [(.16, min(m - .08, .95))] + ([(1.05, min(m - .08, 2.05))] if m > 1.35 else []) + ([(2.15, m - .10)] if m > 2.55 else []); D = T(0, 0, 0)
            if jib: D = T(X + .02, JIB[0], 0) @ rot(-7) @ T(-(X + .02), -JIB[0], 0)     # it was left open by a hand's width
            for q0, q1 in tops:
                if jib and q0 > 2: D = T()
                g.box((.022, w - .16, q1 - q0 - .05), D @ T(X + .022, (a + b) / 2, (q0 + q1) / 2), .009, 2, long=2)
                for yy in (a + .04, b - .04): g.box((.045, .078, q1 - q0 + .10), D @ T(X + .024, yy, (q0 + q1) / 2), .003, 1, long=2)
                for zz in (q0 - .02, q1 + .02): g.box((.045, w - .004, .085), D @ T(X + .024, (a + b) / 2, zz), .003, 1, long=1)
            if jib: g.box((.012, w, 2.08), D @ T(X + .046, (a + b) / 2, 1.05), .002, 1, long=2)
            g.box((.06, w, .16), (D if jib else T()) @ T(X + .02, (a + b) / 2, .08), .006, 1, long=1)
        if jib: leaf([g.done("the hidden door", ok)], (X + .02, JIB[0], 0), -80); g = whole
    g.done("panelling under the stairs", ok)
    runner(st, n, go, up)
    room("stairs, down"); dn = -Z["cellar"] / n; g = Bag(); so = s.stone((120, 108, 92), .8); g.box((x1 - x0, st["top"] - 7.75, .05), T((x0 + x1) / 2, (st["top"] + 7.75) / 2, -.025), .004, 1)
    for i in range(n): y = st["top"] + i * go; z = -(i + 1) * dn; g.box((x1 - x0, go + .04, dn + .03), T((x0 + x1) / 2, y + go / 2, z - dn / 2 + .01), .016, 2)
    g.done("stone steps", so); pipe("rope rail", [(x1 - .05, st["top"] + (st["bottom"] - st["top"]) * t, .85 + Z["cellar"] * t - (.05 * math.sin(math.pi * ((t * 5) % 1)))) for t in np.linspace(0, 1, 31)], .016, s.cloth((150, 118, 76), 300, .2, "rope"), sides=10); [pipe("rope ring", [(x1 + .02, st["top"] + (st["bottom"] - st["top"]) * t, .85 + Z["cellar"] * t), (x1 - .05, st["top"] + (st["bottom"] - st["top"]) * t, .85 + Z["cellar"] * t)], .009, s.brass(.6), curve=False) for t in np.linspace(0, 1, 6)]
    room("landing"); g = Bag(); rail = Bag(); y = st["top"]; F = Z["rooms"]
    for q in np.arange(y + .1, WING, .115): k.lathe("", [(.012, 0), (.012, .10), (.019, .13), (.011, .19), (.017, .36), (.010, .58), (.017, .66), (.012, .69), (.012, .9)], None, T(x0 - .02, q, F), .002, 10, bag=g)
    g.done("landing balusters", ok); pipe("landing rail", [(x0 - .02, y, F + .92), (x0 - .02, WING, F + .92)], .032, s.seat(), curve=False, sides=16, flat=.8)


# ---- the ladder to the attic ----

def ladder():
    """The trapdoor by the back wall of the corridor, and the folding ladder that hangs from it."""
    room("ladder"); x0, y0, x1, y1 = HATCH; F, C, A = Z["rooms"], CEIL["rooms"], Z["attic"]; P, wd = s.paint(WHITE, .4, "window paint", .4), s.pine(); g = Bag(); ym = (y0 + y1) / 2
    for y in (y0, y1): g.box((x1 - x0 + .1, .03, A - C + .03), T((x0 + x1) / 2, y, (A + C) / 2), .003, 1)
    for x in (x0, x1): g.box((.03, y1 - y0, A - C + .03), T(x, ym, (A + C) / 2), .003, 1)
    for y in (y0 - .03, y1 + .03): g.box((x1 - x0 + .2, .08, .02), T((x0 + x1) / 2, y, C - .01), .003, 1)
    for x in (x0 - .05, x1 + .05): g.box((.08, y1 - y0, .02), T(x, ym, C - .01), .003, 1)
    H = T(x0 + .02, ym, C) @ rot(62, "Y"); g.box((x1 - x0 - .03, y1 - y0 - .03, .028), H @ T((x1 - x0) / 2, 0, 0), .004, 1); g.done("trapdoor", P); g = Bag(); top, foot = Vector((x0 + .10, ym, A - .05)), Vector((x0 + 1.52, ym, F)); d = foot - top; L = d.length; M = T(*top) @ rot(math.degrees(math.atan2(-d.z, d.x)), "Y")
    for y in (-.2, .2): g.box((L, .032, .085), M @ T(L / 2, y, 0), .006, 1)
    for i in range(1, 11): g.box((.095, .38, .024), M @ T(L * i / 10.8, 0, 0) @ rot(-math.degrees(math.atan2(-d.z, d.x)), "Y"), .005, 1)
    g.done("ladder", wd)
    for y in (-.23, .23): pipe("ladder stay", [M @ Vector((.55, y, 0)), (x0 + .62, ym + y, C - .02)], .008, s.steel(.3), curve=False); box("ladder hinge", (.09, .012, .09), s.steel(.2), M @ T(L * .52, y, 0), .004)
    pipe("cord", [(x1 - .5, ym + .1, C - .75), (x1 - .5, ym + .11, C - 1.05)], .003, s.cloth((220, 214, 200), 300, .2, "cord")); lathe("cord knob", [(0, 0), (.012, .004), (.016, .02), (.008, .04), (0, .042)], s.brass(.1), T(x1 - .5, ym + .11, C - 1.09))


# ---- doors and windows in their places ----

def openings():
    ok, F = s.oak(), Z["rooms"]; pub = s.paint(DARK, .75, "pub front", .35); etched = s.shown("etched.png", rough=.4) if False else s.pane((226, 232, 226), .55)
    room("outside, front")
    for a, b in FRONT["sash"]: sash(T((a + b) / 2, -OUT + .06, F + .28), b - a, 2.10, 3, 4)
    room("outside, side"); sd = SIDE
    for a, b in sd["sash"]: sash(T(W + OUT - .06, (a + b) / 2, F + .28) @ rot(90), b - a, 2.10, 3, 4)
    a, b = sd["corridor"]; sash(T(W + OUT - .06, (a + b) / 2, F + .7) @ rot(90), b - a, 1.5, 2, 4)
    a, b, z0, z1 = sd["kitchen"][0]; sash(T(W + OUT - .06, (a + b) / 2, z0) @ rot(90), b - a, z1 - z0, 4, 2)
    room("outside, back"); sash(T(8.2, HOUSE + .24, F + .9) @ rot(180), 1.0, 1.3, 2, 4); sash(T(3.975, WING + .24, F + .8) @ rot(180), .85, 1.4, 2, 4); sash(T(sum(BATH[:2]) / 2, WING + .24, F + BATH[2]) @ rot(180), BATH[1] - BATH[0], BATH[3] - BATH[2], 2, 4)
    room("doors, bar"); lining(T(3.52, SALOON + IN / 2, 0), .9, 2.08, ok, IN); door(T(3.55, SALOON + IN / 2, 0), .84, 2.05, ok, True, 78, glass=etched); a, b = GALLEY; lining(T(a, SALOON + IN / 2, 0), b - a, 2.08, ok, IN); galley(T(a + .03, SALOON + IN / 2, 0), b - a - .06, 2.05, s.paint(GREEN, .5), 90)
    lining(T(5.55 + IN / 2, 13.1, 0) @ rot(90), .85, 2.08, s.paint(GREEN, .5), IN); door(T(5.55 + IN / 2, 13.13, 0) @ rot(90), .79, 2.05, s.paint(GREEN, .5), False, 0, swing=-86)
    for y, n in ((12.1, "women"), (13.55, "men")): lining(T(3.3 + IN / 2, y, 0) @ rot(90), .75, 2.05, ok, IN); door(T(3.3 + IN / 2, y + .02, 0) @ rot(90), .71, 2.02, ok, False, 38 if n == "women" else 0, swing=40 if n == "women" else 76)
    lining(T(4.1, D + .1, 0), .88, 2.1, s.paint(GREEN, .5), .2); door(T(4.13, D + .1, 0), .82, 2.07, s.paint(GREEN, .5), True)
    room("doors, rooms"); w = s.paint((214, 208, 194), .5, "bedroom doors", .4); lining(T(3.95, 5.675, F), .85, 2.12, w, IN); door(T(3.98, 5.675, F), .79, 2.09, w, False, -100); lining(T(6.2, 5.675, F), .85, 2.12, w, IN); door(T(7.02, 5.675, F) @ rot(180), .79, 2.09, w, False, 100); lining(T(1.2, 7.125, F), .8, 2.12, w, IN); door(T(1.23, 7.125, F), .74, 2.09, w, False, swing=84)
    room("outside, side"); a, b, z0, z1 = sd["yard"]; lining(T(W + .17, a, 0) @ rot(90), b - a, z1, pub, OUT); door(T(W + .17, a + .03, 0) @ rot(90), b - a - .06, z1 - .03, pub)


# ---- the front ----

def shopfront(M, L, holes, doorway=None, name="pub front", letters=None, small=None):
    """The timber front of a pub on a wall that runs along x, front to -y: tiled below the windows, columns between them, a broad board for the name."""
    dk, tl, au = s.paint(DARK, .75, "pub front", .35), s.glazed(RUST), s.gilt(); g, t, gl = Bag(), Bag(), Bag(); bx = lambda x0, x1, y0, y1, z0, z1, r=.006, bag=None: (bag or g).box((x1 - x0, y1 - y0, z1 - z0), M @ T((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), r, 1 if k.LIGHT else 2)
    solid = []; x = 0
    for h in sorted(holes + ([doorway] if doorway else [])): solid.append((x, h[0])); x = h[1]
    solid.append((x, L)); 
    def tiled(x0, x1, z0, z1, y=-.05): t.quad([M @ Vector(p) for p in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))], [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], .5); bx(x0, x1, y + .001, 0, z0, z1, .001)
    for h in holes:                                                         # under and round every window
        x0, x1, z0, z1 = h; tiled(x0 - .02, x1 + .02, .16, z0 - .06); bx(x0 - .1, x1 + .1, -.13, .05, z0 - .06, z0, .012); bx(x0 - .1, x1 + .1, -.10, 0, 0, .16, .01)
        n = 3; w = (x1 - x0) / n; tz = z1 - .52
        for i in range(n + 1): xx = x0 + i * w; bx(max(x0, xx - .035), min(x1, xx + .035), .02, .11, z0, z1)
        bx(x0, x1, .02, .11, z0, z0 + .07); bx(x0, x1, .02, .11, z1 - .06, z1); bx(x0, x1, .01, .12, tz - .035, tz + .035)
        for i in range(n):
            a, b = x0 + i * w + .035, x0 + (i + 1) * w - .035; gl.quad([M @ Vector(p) for p in ((a, .065, z0 + .07), (b, .065, z0 + .07), (b, .065, tz), (a, .065, tz))]); cols = [(178, 62, 24), (224, 168, 60), (52, 92, 84)]
            for j in range(4):
                aa, bb = a + (b - a) * j / 4, a + (b - a) * (j + 1) / 4; q = Bag(); q.quad([M @ Vector(p) for p in ((aa, .065, tz + .035), (bb, .065, tz + .035), (bb, .065, z1 - .06), (aa, .065, z1 - .06))]); q.done("coloured glass", s.pane(cols[(i + j) % 3] if j in (0, 3) else (226, 206, 150), .5)); bx(bb - .006, bb + .006, .055, .075, tz + .035, z1 - .06, .001) if j < 3 else None
    for x0, x1 in solid:                                                    # columns
        w = x1 - x0
        if w < .1: continue
        tiled(x0 + .02, x1 - .02, .16, .74); bx(x0, x1, -.10, 0, 0, .16, .01); bx(x0 + .02, x1 - .02, -.07, 0, .74, 2.62); bx(x0, x1, -.12, 0, .74, .82, .014); bx(x0, x1, -.12, 0, 2.52, 2.62, .014); m = max(1, round(w / .5)); q = (w - .04) / m
        for i in range(m): a = x0 + .02 + i * q; bx(a + .06, a + q - .06, -.085, -.06, .95, 2.40, .012); bx(a + .10, a + q - .10, -.10, -.08, 1.0, 2.35, .012)
    bx(-.05, L + .05, -.10, 0, 2.62, 2.72, .012); bx(0, L, -.06, 0, 2.72, 3.30, .004); bx(-.08, L + .08, -.20, 0, 3.30, 3.36, .012); bx(-.12, L + .12, -.27, 0, 3.36, 3.41, .014); bx(-.14, L + .14, -.30, .02, 3.41, 3.43, .004); g.done(name, dk); t.done(name + ", tiles", tl); gl.done(name + ", glass", s.pane())
    for x in np.arange(.1, L, .22): box("dentil", (.09, .06, .05), dk, M @ T(x, -.13, 3.27), .004) if not k.LIGHT else None
    if letters: k.letters("the name", letters, .50, au, M @ T(L / 2, -.075, 3.005), "PlayfairDisplaySC-Black", .035, .006, space=1.18)
    for sm, x in small or []: k.letters("small letters", sm, .15, au, M @ T(x, -.07, 3.01), "IMFeENsc28P", .012, .003, space=1.1)
    for z in (2.765, 3.255): slab_ = box("gold line", (L - .3, .008, .012), au, M @ T(L / 2, -.062, z), .003)


def front():
    room("outside, front"); M = T(0, -OUT, 0); f = FRONT; dk = s.paint(DARK, .75, "pub front", .35); shopfront(M, W, [(a, b, c, d) for a, b, c, d in f["windows"]], (f["door"][0], f["door"][1], 0, 2.62), "pub front", "RELIABURGER", [("Fine Ales", 1.35), ("Good Burgers", W - 1.45)])
    a, b, _, h = f["door"]; lining(M @ T(a, .17, 0), b - a, 2.14, dk, .34, .02); g = Bag(); g.box((b - a, .09, .07), M @ T((a + b) / 2, .17, 2.17), .005, 2); g.done("door head", dk); fan = Bag(); m = (a + b) / 2; fan.quad([M @ Vector(p) for p in ((a, .17, 2.20), (b, .17, 2.20), (b, .17, h), (a, .17, h))]); fan.done("fanlight", s.pane((240, 214, 160), .3))
    for i in range(7): t = math.pi * (i + .5) / 7; pipe("fan bar", [(m + .10 * math.cos(t), -OUT + .165, 2.21 + .08 * math.sin(t)), (m + .85 * math.cos(t), -OUT + .165, min(h, 2.21 + .60 * math.sin(t)))], .008, dk, curve=False)
    door(M @ T(a + .02, .17, 0), (b - a) / 2 - .03, 2.12, dk, True, -72, glass=s.pane((230, 232, 222), .45)); door(M @ T(b - .02, .17, 0) @ rot(180), (b - a) / 2 - .03, 2.12, dk, True, 0, glass=s.pane((230, 232, 222), .45))
    room("outside, side"); sd = SIDE; shopfront(T(W + OUT, 0, 0) @ rot(90), 6.6, [(p, q, c, d) for p, q, c, d in sd["bar"]], None, "side front", "RELIABURGER")
    # iron baskets under the tall windows, a stone band, the cornice
    room("outside, front"); F = Z["rooms"]; ir = s.black(); st = s.stone((198, 190, 172), 0., "portland stone")
    for a, b in f["sash"]:
        for x in np.arange(a - .02, b + .03, .075): pipe("bar", [(x, -OUT - .16, F + .24), (x, -OUT - .16, F + .56)], .006, ir, curve=False, sides=6)
        for z in (F + .30, F + .56): pipe("rail", [(a - .05, -OUT, z), (a - .05, -OUT - .16, z), (b + .05, -OUT - .16, z), (b + .05, -OUT, z)], .010, ir, curve=False)
        box("sill", (b - a + .24, .20, .07), st, T((a + b) / 2, -OUT - .04, F + .235), .008); lintel((a + b) / 2, -OUT - .004, F + 2.38, b - a)
    top = Z["attic"] + .73; box("coping", (W + .8, .46, .08), st, T(W / 2, -OUT / 2, top + .04), .012); box("cornice", (W + .74, .12, .16), st, T(W / 2, -OUT - .05, Z["attic"] + .05), .03)
    room("outside, side"); box("coping, side", (.30, HOUSE + .1, .08), st, T(W + OUT / 2 + .08, HOUSE / 2, top + .04), .012); box("cornice, side", (.12, HOUSE + .1, .16), st, T(W + OUT + .05, HOUSE / 2, Z["attic"] + .05), .03)


def lintel(x, y, z, w):
    """Bricks set on end in a flat arch, a little redder than the wall."""
    g = Bag(); n = int(w / .075) + 4
    for i in range(n): u = (i + .5) / n - .5; g.box((.066, .014, .225), T(x + u * (w + .28), y, z + .115) @ rot(u * 38, "Y"), .003, 1)
    g.done("flat arch", s.plain((150, 74, 48), .85, "rubbed brick"))


# ---- the roof ----

def roof():
    """Steep below, shallow above, slates on oak: the attic of a London house. The front hides it behind a wall."""
    A = Z["attic"]; pts = [(.10, A + .15), (1.05, A + 2.05), (HOUSE / 2, A + 3.0), (HOUSE - 1.05, A + 2.05), (HOUSE - .10, A + .15)]; sl = s.stone((64, 68, 76), .2, "roof slate", 2.); bm = s.beam()
    room("roof"); g = Bag(); k.seed(31); dorm = [(2.0, 3.2), (7.8, 9.0)]
    for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
        L = math.hypot(y1 - y0, z1 - z0); up = z1 > z0; low, high = ((y0, z0), (y1, z1)) if up else ((y1, z1), (y0, z0)); gap = .57 if k.SIMPLE else .19; n = int(L / gap); dy, dz = (high[0] - low[0]) / L, (high[1] - low[1]) / L; steep = abs(dz) > .7; front_ = low[0] < 1
        for i in range(n):
            t = i * L / n; x = -.1 - (.15 if i % 2 else 0)
            while x < W + .1:
                w = .90 if k.SIMPLE else .30
                if not (steep and front_ and any(a - .12 < x + w / 2 < b + .12 for a, b in dorm) and .3 < t < 1.75):
                    c = (x + w / 2, low[0] + dy * (t + .16), low[1] + dz * (t + .16)); sg = 1 if up else -1; ang = math.degrees(math.atan2(dz, dy * sg)); N = Vector((0, -dz * sg, dy * sg)) * (1 if dy * sg > 0 else -1); g.box((w - .006, gap + .17, .008), T(*c) @ T(*(N * (.125 if k.SIMPLE else .065))) @ rot(math.degrees(math.atan2(dz, dy)), "X") @ rot(-2.2 if True else 0, "X") @ rot(k.R.uniform(-.5, .5)), .002, 1, long=0)
                x += w
    g.done("slates", sl); under = Bag()
    for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
        for a, b, e0, e1 in ([(0, 2.0, 0, 1), (3.2, 7.8, 0, 1), (9.0, W, 0, 1), (2.0, 3.2, .86, 1), (7.8, 9.0, .86, 1), (2.0, 3.2, 0, .16), (7.8, 9.0, 0, .16)] if (y0 < 1 and z1 > z0 and y1 < 2) else [(0, W, 0, 1)]):
            ya, za, yb, zb = y0 + (y1 - y0) * e0, z0 + (z1 - z0) * e0, y0 + (y1 - y0) * e1, z0 + (z1 - z0) * e1; under.quad([(a, ya, za + .05), (a, yb, zb + .05), (b, yb, zb + .05), (b, ya, za + .05)], [(0 + a, 0), (a, 1), (b, 1), (b, 0)])
    under.done("boards under the slates", s.wood((118, 90, 64), (62, 44, 30), 0., 0., "roof boards", .8)); box("ridge", (W + .2, .24, .05), s.plain((120, 124, 128), .5, "lead", .6), T(W / 2, HOUSE / 2, A + 3.09), .02)
    # timbers
    room("roof timbers"); rf = Bag()
    for x in np.arange(.18, W, .42):
        for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
            if y0 < 1 and z1 > z0 and y1 < 2 and any(a - .05 < x < b + .05 for a, b in dorm): continue
            L = math.hypot(y1 - y0, z1 - z0); rf.box((.065, L + .05, .10), T(x, (y0 + y1) / 2, (z0 + z1) / 2 - .02) @ rot(math.degrees(math.atan2(z1 - z0, y1 - y0)), "X"), .008, 1, long=1)
    for x in [q for a, b in dorm for q in (a - .01, b + .01)]: rf.box((.085, 2.16, .13), T(x, .575, A + 1.10 - .01) @ rot(math.degrees(math.atan2(1.90, .95)), "X"), .008, 1, long=1)      # beside the dormers, where the others stop
    rf.done("rafters", bm)
    for y in (.15, HOUSE - .15): slab("eaves board", (0, y - .014, A - .01), (W, y + .014, A + .33), s.elm(), .006, long=0)      # no daylight under the edge of the roof
    for x in (2.6 + 1.05, W / 2 + 1.85):                                     # two trusses
        wavy("post", (x, 1.15, A), (x, 1.15, A + 2.0), .17, .17, bm); wavy("post", (x, HOUSE - 1.15, A), (x, HOUSE - 1.15, A + 2.0), .17, .17, bm); wavy("tie beam", (x, .9, A + 2.02), (x, HOUSE - .9, A + 2.02), .17, .20, bm); wavy("king post", (x, HOUSE / 2, A + 2.1), (x, HOUSE / 2, A + 2.95), .15, .15, bm)
        for sg in (1, -1): wavy("brace", (x, HOUSE / 2 + sg * 2.38, A + 1.25), (x, HOUSE / 2 + sg * 1.65, A + 1.95), .09, .12, bm); wavy("strut", (x, HOUSE / 2 + sg * .1, A + 2.2), (x, HOUSE / 2 + sg * 1.2, A + 2.62), .08, .10, bm)
    for y in (1.05, HOUSE - 1.05): wavy("purlin", (0, y, A + 1.98), (W, y, A + 1.98), .14, .14, bm)
    wavy("ridge beam", (0, HOUSE / 2, A + 2.90), (W, HOUSE / 2, A + 2.90), .07, .18, bm)
    room("roof"); ld = s.plain((120, 124, 128), .5, "lead", .6)
    for a, b in dorm:                                                       # dormers
        m = (a + b) / 2; y = .32; sash(T(m, y - .02, A + .62), 1.0, 1.15, 2, 4); [box("dormer cheek", (.08, e, 1.3 / 6 - .004), s.oak(), T(x, y + .02 + e / 2, A + .53 + (i + .5) * 1.3 / 6), .006, long=1) for x in (a + .04, b - .04) for i in range(6) for e in (.05 + (i + .3) * 1.3 / 12,)]; box("dormer roof", (b - a + .2, .88, .06), ld, T(m, y + .285, A + 1.86), .02); box("dormer foot", (b - a, .14, .3), s.painted(), T(m, y + .06, A + .44), .01)
    for x, o in ((-.17, "neighbour"), (W + .17, "side")):                      # the ends; the inner face stands .04 in front of the plaster that comes up from the bedrooms
        room("outside, " + ("neighbour" if x < 0 else "side")); g = Bag(); fr = [(0, A - .1), *pts, (HOUSE, A - .1)]; c = (HOUSE / 2, A)
        for sd in (-1, 1):
            xx = x + sd * (.21 if sd * x < 0 else .17); q = [(xx, y, z + .35) if A < z else (xx, y, z) for y, z in fr]
            for i in range(0, len(q) - 1): p = [q[i], q[i + 1], (xx, q[i + 1][1], A - .1), (xx, q[i][1], A - .1)]; g.quad(p if sd < 0 else p[::-1], [(w_[1], w_[2]) for w_ in (p if sd < 0 else p[::-1])], .5)
        for i in range(len(fr) - 1): (y0, z0), (y1, z1) = fr[i], fr[i + 1]; e = lambda z: z + .35 if z > A else z; l, r = x - (.17 if x < 0 else .21), x + (.21 if x < 0 else .17); g.quad([(l, y0, e(z0)), (r, y0, e(z0)), (r, y1, e(z1)), (l, y1, e(z1))], None, .5)
        g.done("gable", s.brick("london"))
    room("chimney"); box("chimney", (.62, 1.5, 2.2), s.brick("london"), T(.10, 4.2, A + 3.0), .006); box("chimney top", (.74, 1.62, .12), s.stone((168, 156, 138), 0.), T(.10, 4.2, A + 4.05), .02)
    for y in (3.75, 4.2, 4.65): lathe("chimney pot", [(.12, 0), (.13, .04), (.105, .10), (.095, .42), (.12, .46), (.12, .50), (.085, .50), (.085, .05)], s.plain((172, 92, 56), .85, "terracotta"), T(.10, y, A + 4.1))
    # behind: the wing and the kitchen
    room("roof, back"); lan = LANTERN; floor("wing roof", -.2, HOUSE, 5.9, WING + .4, A - .05, ld); floor("kitchen roof", 5.7, HOUSE, W + .1, D + .2, 3.28, ld, [lan]); floor("hall roof", -.2, WING, 5.7, D + .2, 3.28, ld); x0, y0, x1, y1 = lan; g, gl = Bag(), Bag(); zz, r = 3.28, .75; wh = s.paint(WHITE, .55, "window paint", .4); m = (x0 + x1) / 2
    for x in (x0, x1): g.box((.1, y1 - y0 + .1, .32), T(x, (y0 + y1) / 2, 3.14), .006, 1)
    for y in (y0, y1): g.box((x1 - x0 + .1, .1, .32), T(m, y, 3.14), .006, 1)
    for y in np.linspace(y0, y1, 6):
        for sg in (1, -1): a, b = Vector((m + sg * (x1 - x0) / 2, y, zz)), Vector((m, min(max(y, y0 + .7), y1 - .7), zz + r)); d = b - a; g.box((.045, .06, d.length), Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4(), .005, 1)
    g.box((.06, y1 - y0 - 1.3, .08), T(m, (y0 + y1) / 2, zz + r), .006, 1); g.done("roof light", wh); ya, yb = y0 + .7, y1 - .7
    for p in ([(x0, y0, zz), (x0, y1, zz), (m, yb, zz + r), (m, ya, zz + r)], [(x1, y1, zz), (x1, y0, zz), (m, ya, zz + r), (m, yb, zz + r)]): gl.quad(p[::-1])
    for p in ([(x0, y0, zz), (x1, y0, zz), (m, ya, zz + r), (m, ya, zz + r)], [(x1, y1, zz), (x0, y1, zz), (m, yb, zz + r), (m, yb, zz + r)]): gl.quad(p)
    gl.done("roof light glass", s.pane())


def ground():
    """The street, and the earth the cellar was dug into (only for the picture of the whole house)."""
    room("street"); k.seed(41); st = s.stone((128, 120, 108), .7, "pavement"); y = -OUT; k.flags("pavement", -16.6, y - 2.5, W + OUT + 2.2, y, -.0, st, .62, holes=[(.8, y - .75, 3.1, y - .02), (7.9, y - .75, 10.2, y - .02), (4.75, y - 1.75, 6.25, y - .55)], seed_=33); k.flags("pavement, side", W + OUT, y, W + OUT + 2.2, D + 1, 0, st, .62, seed_=34); g = Bag()
    for x in np.arange(-16.6, W + OUT + 2.3, .9): g.box((.89, .16, .22), T(x + .45, y - 2.58, -.09), .02, 2)
    for yy in np.arange(y - 2.5, D + .6, .9): g.box((.16, .89, .22), T(W + OUT + 2.28, yy + .45, -.09), .02, 2)
    g.box((1.78, .36, .16), T(5.5, y + .165, -.07), .014, 2); [g.box(q, T(5.5 + a, y - b, -.095), .014, 2) for q, a, b in (((1.96, .54, .16), 0, .27), ((.24, 1.24, .16), .87, 1.15), ((.24, 1.24, .16), -.87, 1.15), ((1.96, .40, .16), 0, 1.97))]      # the doorstep, and the frame of the flap the barrels go down
    g.box((.42, .42, .20), T(W + OUT - .20, y + .20, .06), .012, 2); g.done("kerb", s.stone((150, 146, 140), .5, "granite")); g = Bag(); r = k.R
    if k.SIMPLE: g.quad([(-16.6, y - 6.4, -.12), (13.7, y - 6.4, -.12), (13.7, y - 2.66, -.12), (-16.6, y - 2.66, -.12)])
    for i in range(int(30.2 / .13) + 1) if not k.SIMPLE else ():
        for j in range(int(3.7 / .20)): g.box((.118, .188, .12), T(-16.6 + i * .13, y - 2.76 - j * .20 - (.10 if i % 2 else 0), -.18 + r.uniform(-.005, .005)) @ rot(r.uniform(-1.6, 1.6), "X") @ rot(r.uniform(-2, 2), "Y"), .012 if k.LIGHT else .028, 1)
    g.done("cobbles", s.stone((74, 72, 72), .95, "setts"))
    ir = s.black()                                                         # light for the workshop: two gratings, and the flap the barrels go down
    for x0, x1 in ((.8, 3.1), (7.9, 10.2)):
        for x in np.arange(x0 + .02, x1, .055): box("grating", (.012, .72, .035), ir, T(x, y - .385, -.02), .002)
        for yy in (y - .03, y - .385, y - .74): box("grating", (x1 - x0, .02, .045), ir, T((x0 + x1) / 2, yy, -.022), .002)
    for i, sg in enumerate((-1, 1)):
        for q in range(5): box("cellar flap", (.142, 1.18, .05), s.wood((92, 68, 48), (44, 30, 22), .1, .6, "flap"), T(5.5 + sg * (.075 + q * .148), y - 1.15, -.025), .004)
        for yy in (y - .75, y - 1.55): box("strap", (.70, .05, .008), ir, T(5.5 + sg * .37, yy, .004), .002)
        lathe("ring", [(.05, 0), (.062, 0), (.062, .01), (.05, .01), (.05, 0)], ir, T(5.5 + sg * .14, y - 1.15, .006))
    room("light shafts"); wt = s.glazed((214, 210, 196), (.15, .075), "white tile")
    for x0, x1 in ((.8, 3.1), (7.9, 10.2)): c = Z["cellar"]; wall("shaft", (x1, y - .75), (x0, y - .75), c + 1.4, -.04, .1, [], wt, wt); wall("shaft", (x0, y - .75), (x0, .0 - .5), c + 1.4, -.04, .1, [], wt, wt); wall("shaft", (x1, -.5), (x1, y - .75), c + 1.4, -.04, .1, [], wt, wt); floor("shaft floor", x0, y - .75, x1, -.5, c + 1.55, s.stone(), up=True)


def earth():
    room("earth"); c = Z["cellar"]; m = s.earth(); x0, x1, y0, y1 = -.5, W + .5, -OUT - .9, D + .35
    slab("bed", (x0 - .4, y0, c - .9), (x1, y1, c - .06), m, .05); slab("earth, left", (x0 - .4, y0, c - .06), (x0, y1, -.10), m, .02); slab("earth, back", (5.72, 7.78, c - .06), (x1, y1, -.10), m, .02); slab("earth, behind the cellar", (x0, 14.35, c - .06), (5.72, y1, -.10), m, .02)


def build():
    walls(); floors(); vaults(); stairs(); ladder(); openings(); front(); roof(); ground(); earth()
