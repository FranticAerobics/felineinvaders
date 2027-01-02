# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Under the pub. The front half of the secret is a beer cellar like any other. Behind the biggest cask is the workshop where the robot was made."""
import math, random
import numpy as np
from mathutils import Vector, Matrix

import kit as k, stuff as s, things, kitchen
from kit import T, rot, Bag, room, prop, place, box, slab, lathe, pipe, ball, lamp, wall
from plan import *

LEFT, RIGHT, BACK, FRONT_ = 90, -90, 0, 180
C = Z["cellar"]; BX, BY = W / 3, SALOON / 2; SPRING, RISE = C + 1.50, CEIL["cellar"] - C - 1.50; PW = .26
RUST, ORANGE, GREEN, COLD, WARM = (168, 59, 21), (244, 148, 99), (38, 62, 58), (150, 214, 255), (255, 178, 104)
cos, sin, pi = math.cos, math.sin, math.pi
DROP, NARROW = (.10, .93) if k.SIMPLE else (.012, 1.)                                          # how far the light strips stay off the ribs: the simple vault has few corners
def arc(t): return SPRING + RISE * math.sqrt(max(0, 1 - (2 * t - 1) ** 2))
def torus(name, R_, r, mat, M=None, n=72, bag=None, sides=None): return pipe(name, [(R_ * cos(a), R_ * sin(a), 0) for a in np.linspace(0, 2 * pi, 24 if k.LIGHT else n)], r, mat, M, curve=False, bag=bag, sides=sides)


# ---- the door that is a cask ----

def round_hole(g, cx, cz, R_, x0, x1, z0, z1, y, front=True):
    """A flat wall with a round hole. front: seen from -y."""
    n = 16 if k.LIGHT else 48
    def q(p): p = [(a, y, b) for a, b in p]; g.quad(p if front else p[::-1], [(v[0], v[2]) for v in (p if front else p[::-1])], .5)
    q([(x0, z0), (cx - R_, z0), (cx - R_, z1), (x0, z1)]); q([(cx + R_, z0), (x1, z0), (x1, z1), (cx + R_, z1)])
    for i in range(n): a, b = (cx - R_ + 2 * R_ * j / n for j in (i, i + 1)); ha, hb = (math.sqrt(max(0, R_ ** 2 - (v - cx) ** 2)) for v in (a, b)); q([(a, cz + ha), (b, cz + hb), (b, z1), (a, z1)]); q([(a, z0), (b, z0), (b, cz - hb), (a, cz - ha)])


def tun():
    """From the beer cellar: the biggest cask in Southwark, and the tap even works. From the workshop: a round steel door."""
    room("the cask that is a door"); cx, R_ = TUN; cz = C + R_ - .03; r = R_ - .10; oakk = s.wood((132, 88, 52), (62, 38, 24), .15, .8, "old staves", .9); ir, br, st, dk = s.iron(.6), s.brass(.4), s.steel(.6), s.paint((44, 52, 56), .5, "steel paint", .5); y0, y1 = SALOON, SALOON + IN
    g = Bag(); round_hole(g, cx, cz, r, cx - .96, cx + .96, C, C + 2.05, y0 - .004); g.done("round frame", dk); g = Bag(); round_hole(g, cx, cz, r, cx - .96, cx + .96, C, C + 2.05, y1 + .004, False); g.done("wall round the cask", s.brick("cellar")); X = T(cx, 0, cz) @ rot(-90, "X")
    lathe("tunnel", [(r, y1 + .52), (r, y0 - .06), (r + .09, y0 - .06), (r + .09, y0 - .02)], st, X, .008, 96); [lathe("bolt", [(0, 0), (.022, 0), (.022, .012), (.012, .02), (0, .02)], br, T(cx + (r + .045) * cos(a), y0 - .06, cz + (r + .045) * sin(a)) @ rot(90, "X"), .002, 8) for a in np.linspace(0, 2 * pi, 25)[:-1] if sin(a) > -.86]; lathe("light in the frame", [(r - .006, y0 + .03), (r - .006, y0 + .045)], s.glow(COLD, 6., "cold strip"), X, 0, 96); slab("tread", (cx - .55, y0 - .12, C), (cx + .55, y1 + .5, C + .025), s.steel(.7), .004)
    g = Bag(); n = 40                                                     # the body of the cask, standing out into the cellar
    for i in range(n):
        a = np.linspace(i * 2 * pi / n + .004, (i + 1) * 2 * pi / n - .004, 3); P = np.array([[(cx + (R_ + .02 + .05 * t) * cos(v), y1 + .52 * (1 - t), cz + (R_ + .02 + .05 * t) * sin(v)) for v in a] for t in (0, .5, 1)]); g.grid(P, np.stack(np.broadcast_arrays(np.array([0, .26, .52])[:, None], a[None]), -1), None); g.quad([(cx + r * cos(a[0]), y1 + .52, cz + r * sin(a[0])), (cx + (R_ + .02) * cos(a[0]), y1 + .52, cz + (R_ + .02) * sin(a[0])), (cx + (R_ + .02) * cos(a[2]), y1 + .52, cz + (R_ + .02) * sin(a[2])), (cx + r * cos(a[2]), y1 + .52, cz + r * sin(a[2]))][::-1])
    g.done("cask", oakk); [lathe("hoop", [(R_ + .02 + .05 * (1 - (y - y1) / .52) + .001, y - .035), (R_ + .02 + .05 * (1 - (y - y1) / .52) + .008, y - .035), (R_ + .02 + .05 * (1 - (y - y1) / .52) + .007, y + .035), (R_ + .02 + .05 * (1 - (y - y1) / .52), y + .035)], ir, X, .001, 96) for y in (y1 + .47, y1 + .28, y1 + .08)]
    [slab("chock", (cx + q * .72 - .12, y1 + .02, C), (cx + q * .72 + .12, y1 + .50, C + .26), s.beam(), .012) for q in (1, -1)]
    # the head of the cask, open on its hinge
    D = T(cx - r + .01, y1 + .50, cz) @ rot(62) @ T(r - .01, 0, 0); g = Bag(); nn = 11; rr = r - .012
    for i in range(nn): a, b = -rr + 2 * rr * i / nn, -rr + 2 * rr * (i + 1) / nn; m = (a + b) / 2; L = 2 * math.sqrt(rr * rr - min(abs(a), abs(b)) ** 2 * .5 - m * m * .5) if True else 0; L = 2 * math.sqrt(max(.01, rr * rr - m * m)); g.box((b - a - .004, .035, L * .992), T(m, 0, 0), .003, 1, long=2)
    g.done("cask head", oakk, D); [box("batten", (1.36, .03, .14), oakk, D @ T(0, .03, z), .006, long=0) for z in (.42, -.42)]; lathe("tap", [(0, 0), (.035, 0), (.035, .02), (.022, .04), (.022, .20), (0, .20)], br, D @ T(0, .017, -.42 + .02) @ rot(-90, "X"), .004); pipe("tap spout", [(0, .20, -.40), (0, .25, -.42), (0, .25, -.50)], .016, br, D); box("tap key", (.12, .018, .018), br, D @ T(0, .17, -.335), .005); pipe("tap stem", [(0, .17, -.40), (0, .17, -.335)], .008, br, D, curve=False); k.letters("the year", "1694", .26, s.gilt(), D @ T(0, .0195, .12) @ rot(180), "OldStandard-Bold", .004, .001); k.letters("what it says", "Do not tap", .10, s.gilt(), D @ T(0, .0195, -.08) @ rot(180), "IMFeENit28P", .003, .001)
    lathe("steel back", [(0, -.052), (rr - .03, -.052), (rr - .01, -.045), (rr - .01, -.018), (0, -.018)], dk, D @ rot(-90, "X"), .006, 96); torus("wheel", .20, .015, br, D @ T(0, -.13, 0) @ rot(90, "X")); [pipe("spoke", [(0, -.13, 0), (.2 * cos(a), -.13, .2 * sin(a))], .010, br, D, curve=False) for a in (.3, .3 + 2 * pi / 3, .3 + 4 * pi / 3)]; lathe("axle", [(0, .05), (.05, .05), (.05, .07), (.02, .08), (.02, .15), (0, .155)], br, D @ rot(90, "X"), .004); [(pipe("lock bar", [(.10 * cos(a), -.07, .10 * sin(a)), ((rr - .03) * cos(a), -.07, (rr - .03) * sin(a))], .018, st, D, curve=False), box("lock guide", (.09, .05, .09), br, D @ T((rr - .14) * cos(a), -.07, (rr - .14) * sin(a)) @ rot(-math.degrees(a), "Y"), .008)) for a in (0, pi / 2, pi, 3 * pi / 2)]


def beer_cellar():
    room("beer cellar"); r = random.Random(5); bm, ir, br, st = s.beam(), s.iron(.6), s.brass(.4), s.steel(.6); x = .52; g = Bag()
    for q in (.22, .78): g.box((.12, 4.1, .14), T(q, 11.35, C + .40), .012, 2, long=1)
    [g.box((.80, .12, .33), T(.50, y, C + .165), .012, 2, long=0) for y in (9.45, 10.7, 11.95, 13.2)]; g.done("stillage", bm)
    for i in range(7): y = 9.62 + i * .575; place("cask on its side", T(.74, y, C + .47) @ rot(LEFT), 1.02); k.picture("chalk", .12, .08, s.slate(), T(.79, y, C + .47 + .43) @ rot(LEFT) @ rot(-8, "X")) if False else None
    for x, y, n, sc in ((3.95, 8.25, "barrel", 1), (.42, 8.25, "barrel", .95), (3.95, 8.25, "firkin", 1)): place(n, T(x, y, C + (.848 if n == "firkin" else 0)) @ rot(r.uniform(0, 360)), sc)
    with prop("steel keg"): lathe("keg", [(0, .02), (.17, .02), (.185, .05), (.185, .16), (.195, .175), (.185, .19), (.185, .34), (.195, .355), (.185, .37), (.185, .48), (.17, .51), (.05, .52), (0, .52)], st, None, .008); [lathe("rim", [(.165, z), (.180, z), (.180, z + .055), (.165, z + .055), (.165, z)], st, None, .004) for z in (0, .49)]; lathe("coupler", [(0, .52), (.03, .52), (.03, .58), (.012, .60), (.012, .66), (0, .66)], br, None, .003); torus("band", .1865, .004, s.enamel(RUST), T(0, 0, .265))
    [place("steel keg", T(4.02, 9.75 + i * .58, C)) for i in range(3)]
    top = CEIL["cellar"] - .02; [pipe("beer line", [(4.02, y, C + .64), (4.04, y, C + .86), (4.20, y, C + 1.02), (4.40, y, C + 1.10), (4.44, y, C + 1.26)], .0075, s.plastic((120, 40, 26))) for y in (9.75, 10.33, 10.91)]; [pipe("beer line", [(4.44, y, C + 1.26), (4.44, y, top)], .0075, s.plastic((120, 40, 26)), curve=False) for y in (9.75, 10.33, 10.91)]      # one line each, straight up to the bar
    box("cooler", (.50, .62, .62), s.enamel((214, 208, 190), .8, "cooler", .4), T(4.16, 12.30, C + 1.55), .03, 3); [box("slot", (.004, .44, .018), s.black(), T(3.908, 12.30, C + 1.40 + i * .045), .002) for i in range(6)]; box("cooler light", (.004, .02, .02), s.glow((90, 255, 150), 5., "led"), T(3.908, 12.52, C + 1.78), .002); [slab("bracket", (3.95, y, C + 1.20), (4.45, y + .04, C + 1.24), s.black(), .003) for y in (12.05, 12.52)]
    for x, y, z, a, n in ((3.42, 13.42, 0, 4, "shut crate"), (3.42, 13.42, .35, -3, "crate")): place(n, T(x, y, C + z) @ rot(a))
    [place(r.choice(["bottle, rum", "bottle, whisky", "bottle, port"]), T(3.42 + b * .13 - .065, 13.42 + a * .11 - .11, C + .37)) for a in range(3) for b in range(2)]; place("rope coil", T(3.02, 8.44, C)); [place("wall lantern", T(x, y, C + 1.92) @ rot(a)) for x, y, a in ((4.5, 9.25, RIGHT), (4.5, 11.3, RIGHT), (.0, 8.75, LEFT))]
    [slab("shelf", (.02, y, C + 1.62), (.26, y + 1.2, C + 1.65), bm, .006) for y in (10.0, 11.6)]; [place(n, T(.14, y, C + 1.65) @ rot(y * 90)) for n, y in (("bottle, port", 10.15), ("bottle, port", 10.30), ("tankard", 10.9), ("bottle, whisky", 11.75), ("jar, pickles", 12.35))]
    M = T(2.25, 13.9, C) ; box("notice", (.60, .02, .42), s.slate(), M @ T(0, -.02, 1.55), .005); k.frame("notice frame", .58, .40, s.oak(), M @ T(0, -.03, 1.55), .03, .02); k.letters("notice", "Nothing to see here.", .055, s.plain((226, 222, 208), .95, "chalk"), M @ T(0, -.034, 1.60), "CaveatBrush-Regular", .001, 0); k.letters("notice", "Just beer.", .075, s.plain((226, 222, 208), .95, "chalk"), M @ T(0, -.034, 1.49), "CaveatBrush-Regular", .001, 0)
    q = lamp("cellar light", "AREA", T(2.2, 11, C + 2.55), 70, (1, .74, .48), 1.6, 4.); q.visible_camera = q.visible_glossy = False
    room("stairs, down")                                                     # nobody carries a cask down in the dark: a lamp at the top, one half way, one at the foot
    for y in (9.05, 11.2, 13.25): z = max(C, C * (y - STAIR["top"]) / (STAIR["bottom"] - STAIR["top"])); place("wall lantern", T(STAIR["x1"], y, z + 2.12) @ rot(RIGHT)); q = lamp("stair light", "POINT", T(STAIR["x1"] - .22, y, z + 2.0), 15, (1, .74, .48), .12, tag="evening house night"); q.visible_camera = q.visible_glossy = False


# ---- the workshop ----

def lights_():
    room("workshop, light"); cold, br, co = s.tube((70, 166, 255), 1.5, "cold strip"), s.brass(.4), s.copper(.3)
    def strip(p): __import__("bench").cold_wire(p) if not k.SIMPLE else pipe("strip on the rib", p, .0085, cold, curve=False, sides=8)
    for i in (1, 2):                                                        # a line of light along every rib
        for j in (0, 1):
            y0, y1 = j * BY + (PW if j else .14), (j + 1) * BY - (PW if j < 1 else .14)
            pts = [(i * BX, y0 + (y1 - y0) * (.5 + (t - .5) * NARROW), arc(t) - DROP) for t in np.linspace(.0, 1., 14 if k.LIGHT else 40)]; strip(pts)
            for t, a in ((.18, 50), (.5, 0), (.82, -50)): lamp("rib light", "AREA", T(i * BX, y0 + (y1 - y0) * t, arc(t) - .05) @ rot(a, "X"), 2.4, (.50, .78, 1), .5, .8)
    for i in range(3):
        x0, x1 = i * BX + (PW if i else .02), (i + 1) * BX - (PW if i < 2 else .02)
        strip([(x0 + (x1 - x0) * (.5 + (t - .5) * NARROW), BY, arc(t) - DROP) for t in np.linspace(0, 1, 14 if k.LIGHT else 40)])
        for t, a in ((.2, -50), (.8, 50)): lamp("rib light", "AREA", T(x0 + (x1 - x0) * t, BY, arc(t) - .05) @ rot(a, "Y"), 2.4, (.50, .78, 1), .8, .5)
    __import__("bench").hang_it() if not k.SIMPLE else None
    for x, y0, y1 in ((.35, .2, 7.4), (10.65, .2, 7.4)): [pipe("conduit", [(x + q * .05, y0, SPRING + .62 + abs(x - 5.5) * 0), (x + q * .05, y1, SPRING + .62)], .014, co, curve=False) for q in (0, 1, 2)]
    for x0, x1 in ((.9, 3.0), (8.0, 10.1)): lamp("light from the street", "AREA", k.aim(((x0 + x1) / 2, -.80, -.12), ((x0 + x1) / 2, 1.3, C + .4)), 300, (.80, .90, 1), 1.9, .5, tag="day house"); lamp("street light through the grating", "AREA", k.aim(((x0 + x1) / 2, -.80, -.12), ((x0 + x1) / 2, 1.3, C + .4)), 16, (1, .74, .46), 1.9, .5, tag="evening night")


    q = lamp("the cellar itself", "AREA", T(5.5, 3.8, C + 2.2), 14, (.66, .82, 1), 9.5, 6.4); q.visible_camera = q.visible_glossy = q.visible_transmission = False


def drum(M, hatch=True):
    """The body of a robot, before there is a robot in it."""
    dr, st, br, bk = s.enamel(ORANGE, .75, "drum orange", 1.), s.steel(.6), s.brass(.4), s.black(); lathe("drum", [(0, 0), (.20, 0), (.235, .02), (.235, .06), (.238, .064), (.235, .068), (.235, .60), (.238, .604), (.235, .608), (.235, .67), (.205, .70), (.10, .715), (.10, .70), (0, .70)], dr, M, .008); lathe("neck hole", [(.0, .716), (.082, .716), (.085, .722), (.105, .722), (.105, .712)], st, M, .002)
    for z in (.14, .54): [box("strap", (.10, .010, .045), st, M @ rot(a) @ T(.0, -.238, z), .003) for a in (90, -90)]
    if hatch:
        box("the inside", (.24, .012, .30), s.plain((16, 14, 14), .8, "inside"), M @ T(0, -.231, .36), .01); g = Bag(); r = random.Random(4); [g.box((.05, .02, .03), T(r.uniform(-.08, .08), -.238, .26 + r.random() * .2), .003, 1) for _ in range(7)]; g.done("works", br, M); [box("led", (.006, .004, .006), s.glow((255, 150, 70), 8., "led") if i % 3 else s.glow((90, 255, 150), 8., "led"), M @ T(-.08 + i * .023, -.2405, .475), .001) for i in range(8)]; k.frame("hatch rim", .22, .28, st, M @ T(0, -.232, .36), .016, .018); box("hatch, open", (.23, .010, .29), dr, M @ T(.125, -.24, .36) @ rot(-112) @ T(.115, 0, 0), .012)
        for i, c in enumerate(((196, 52, 32), (40, 40, 44), (222, 176, 60), (60, 120, 160), (40, 40, 44))): x = -.07 + i * .035; pipe("wire", [(x, -.236, .30 + .02 * i), (x * 1.3, -.30, .24), (x * 1.7, -.31 - .01 * i, .10), (x * 2.2, -.27, -.05 - .04 * i), (x * 2.6, -.30, -.20 - .03 * i)], .0045, s.rubber() if c[0] == 40 else s.plastic(c), M, sides=8)


def head(M, face="screen-question.png"):
    """A head without anybody in it: cream enamel, a dark glass, two ears."""
    cr, st = s.enamel((236, 224, 192), .85, "head cream", .3), s.steel(.4); box("head", (.36, .28, .27), cr, M @ T(0, 0, .16), .10, 10); box("bezel", (.27, .06, .19), st, M @ T(0, -.125, .165), .028, 6); box("face", (.245, .05, .165), s.plastic((10, 14, 24)), M @ T(0, -.133, .165), .023, 6); k.picture("what it thinks", .20, .125, s.shown(face, 1.6), M @ T(0, -.1590, .165)); [lathe("ear", [(0, 0), (.045, 0), (.045, .018), (.036, .024), (0, .024)], st, M @ T(sg * .175, .01, .165) @ rot(sg * 90, "Y"), .004) for sg in (1, -1)]


def arm(P, turn, a1, a2, a3, tip="spark"):
    """A workshop arm: three joints, brass where it turns."""
    en, br, st, bk = s.enamel((52, 86, 80), .85, "arm green", .4), s.brass(.35), s.steel(.4), s.rubber(); M = P @ rot(turn); lathe("arm foot", [(0, 0), (.16, 0), (.16, .04), (.11, .07), (.10, .20), (.12, .22), (.12, .26), (0, .26)], en, M, .008); lathe("foot ring", [(.121, .225), (.126, .23), (.126, .25), (.121, .255)], br, M, .001); J = M @ T(0, 0, .34)
    def joint(J, r): lathe("joint", [(0, -.09), (r, -.09), (r + .008, -.08), (r + .008, .08), (r, .09), (0, .09)], en, J @ rot(90, "Y"), .008); [lathe("cap", [(0, 0), (r * .7, 0), (r * .7, .010), (r * .3, .016), (0, .016)], br, J @ T(sg * .09, 0, 0) @ rot(sg * 90, "Y"), .002) for sg in (1, -1)]
    joint(J, .085); J = J @ rot(a1, "X"); box("upper arm", (.11, .10, .62), en, J @ T(0, 0, .34), .03, 3); [pipe("ram", [(q * .075, -.05, .06), (q * .075, -.05, .58)], .012, st, J, curve=False) for q in (1, -1)]; J = J @ T(0, 0, .68); joint(J, .070); J = J @ rot(a2, "X"); lathe("forearm", [(0, .04), (.055, .04), (.050, .20), (.042, .46), (0, .46)], en, J, .006); lathe("forearm ring", [(.050, .42), (.056, .42), (.054, .46), (.044, .46)], br, J, .002); J = J @ T(0, 0, .52); joint(J @ Matrix.Scale(.62, 4), .070); J = J @ rot(a3, "X"); lathe("wrist", [(0, 0), (.03, .02), (.03, .10), (.018, .13), (.010, .19), (0, .19)], st, J, .004); pipe("hose", [tuple((J.inverted() @ M @ Vector(p))) for p in ((0, .10, .30), (.10, .16, .62), (.12, .10, 1.0))] + [(.05, .05, -.05), (.03, .02, .06)], .012, bk, J)
    if tip == "spark": ball("spark", .012, s.glow((190, 220, 255), 90., "spark"), J @ T(0, 0, .20), seg=8); lamp("spark", "POINT", J @ T(0, 0, .215), 5, (.72, .86, 1), .012)
    else: [pipe("finger", [(0, 0, .17), (sg * .035, 0, .20), (sg * .028, 0, .27)], .006, br, J, flat=1.6) for sg in (1, -1)]


def cradle():
    """Where it was made: a round stage between the two pillars, a hoist, a ring of light."""
    room("the cradle"); x, y = 5.5, BY; M = T(x, y, C); st, br, co, dk = s.steel(.7), s.brass(.45), s.copper(.3), s.paint((44, 52, 56), .5, "steel paint", .5); __import__("bench").record(M); lathe("spindle", [(0, .139), (.150, .139), (.150, .158), (.142, .165), (0, .165)], st, M, .003)
    lathe("column", [(0, .165), (.14, .165), (.14, .20), (.07, .24), (.055, .60), (.09, .66), (.09, .70), (0, .70)], st, M, .008); [pipe("claw", [(.07 * cos(a), .07 * sin(a), .64), (.24 * cos(a), .24 * sin(a), .66), (.275 * cos(a), .275 * sin(a), .76), (.262 * cos(a), .262 * sin(a), .90)], .017, br, M) for a in np.arange(pi / 4, 2 * pi, pi / 2)]; drum(M @ T(0, 0, .72) @ rot(-18))
    top = CEIL["cellar"] - .02 - C; Zr = 2.12; torus("ring of light", .74, .040, br, M @ T(0, 0, Zr), 96, sides=16); lathe("ring of light", [(.700, Zr - .041), (.780, Zr - .041)], s.glow((255, 214, 168), 4.2, "ring light"), M, 0, 96); [pipe("rod", [(.74 * cos(a), .74 * sin(a), Zr + .03), (.10 * cos(a), .10 * sin(a), top)], .008, br, M, curve=False) for a in (.5, .5 + 2 * pi / 3, .5 + 4 * pi / 3)]; lamp("ring of light", "AREA", M @ T(0, 0, Zr - .06), 42, (1, .88, .72), 1.4)
    lathe("hoist", [(0, 0), (.08, 0), (.10, .03), (.10, .20), (.06, .24), (0, .24)], s.enamel(RUST), M @ T(0, 0, top - .26), .01); g = Bag(); n = 24 if k.LIGHT else 34; [k.pipe("", [(.0115 * cos(t), 0, .019 * sin(t)) for t in np.linspace(0, 2 * pi, 9)], .0032, None, T(0, 0, 1.52 + i * (top - .27 - 1.52) / n) @ rot(90 * (i % 2)), curve=False, bag=g, sides=5) for i in range(n)]; g.done("chain", st, M); pipe("hoist hook", [(0, 0, 1.52), (.02, 0, 1.49), (0, 0, 1.455), (-.02, 0, 1.47)], .007, st, M)
    arm(M @ T(-.80, .30, .14), 71, -9, 91, 28, "spark"); arm(M @ T(.76, -.30, .14), -112, -15.5, 113, 2.5, "fingers")
    for a in (0, 90, 180, 270):                                             # copper tape on the slabs, as for a circuit on paper: to the pillars and the benches
        L = 2.6 if a % 180 else 1.42; tape = Bag(); n = 6 if k.LIGHT else 90; u = np.linspace(1.16, L, n); tape.grid(np.array([[(q, w + .004 * sin(3 * q + a), .0055 + .0016 * sin(23 * q + a) + .0012 * sin(61 * q)) for q in u] for w in (.024, .008, -.008, -.024)]), np.array([[(q, w) for q in u] for w in (.024, .008, -.008, -.024)]), .5, flip=True); tape.done("copper tape", co, M @ rot(a))
    box("steps", (.60, .28, .07), dk, M @ T(0, -1.32, .035), .01)


def desk():
    """An old front door on two barrels. Where Miko sits until somebody shouts that supper is ready."""
    room("Miko's desk"); ok, br, bk = s.oak(), s.brass(.4), s.black(); X, Y = 9.25, 7.02; Hh = .80; gr = s.paint((52, 86, 80), .5, "an old front door", .8); g = Bag(); g.box((2.15, .82, .034), T(X, Y, C + Hh - .02), .006, 2, long=0); [g.box((2.15, .11, .046), T(X, Y + q, C + Hh - .02), .005, 2, long=0) for q in (-.355, .355, 0)]; [g.box((.12, .82, .046), T(X + q, Y, C + Hh - .02), .005, 2, long=1) for q in (-1.015, -.18, 1.015)]; g.done("old front door", gr); box("glass on the door", (2.15, .82, .006), s.pane((214, 230, 226)), T(X, Y, C + Hh + .006), .002); k.letters("house number", "42", .12, br, T(X - .60, Y + .18, C + Hh + .003) @ rot(-90, "X"), "OldStandard-Bold", .002, .0005); lathe("letter box knob", [(0, 0), (.03, 0), (.036, .02), (.02, .04), (0, .042)], br, T(X + .88, Y - .05, C + Hh), .005)
    [place("barrel", T(X + q, Y, C) @ rot(q * 50), .87) for q in (-.78, .78)]; H = C + Hh + .010; screens = [("screen-code.png", .92, .55, 0, 1.62, 0), ("screen-map.png", .60, .39, -.90, 1.56, 16), ("screen-waves.png", .44, .33, .80, 1.48, -14)]
    for i, (f, w, h, x, z, a) in enumerate(screens):
        P = T(X + x - .1, SALOON - .36 + abs(a) * -.004, C + z) @ rot(a) @ rot(4 if z > 1.8 else -2, "X"); im = {"screen-waves.png": 1.33, "screen-question.png": 1.1}.get(f)
        if i in (2, 4): box("old screen", (w + .10, .28, h + .10), s.plastic((196, 186, 160)), P @ T(0, .152, 0), .035, 4); k.frame("bezel", w, h, s.plastic((60, 58, 54)), P @ T(0, -.006, 0), .02, .02)
        else: box("screen", (w + .025, .03, h + .025), s.plastic((18, 18, 20)), P @ T(0, .018, 0), .008, 2); k.frame("brass rim", w + .004, h + .004, br, P @ T(0, .004, 0), .010, .016) if i % 2 else None
        k.picture("on the screen", w, h, s.shown(f, 2.0), P @ T(0, -.001, 0)); q = P.translation; pipe("screen arm", [(q.x, q.y + (.27 if i == 2 else .018), q.z), (q.x + .05, SALOON - .12, q.z - .04), (X - .1 + x * .4, SALOON - .07, C + 1.7)], .011, br); lathe("knuckle", [(0, -.025), (.022, -.025), (.022, .025), (0, .025)], br, T(q.x, q.y + (.30 if i == 2 else .045), q.z), .003)
    pipe("post", [(X - .1, SALOON - .07, C + 1.0), (X - .1, SALOON - .07, C + 1.86)], .022, br, curve=False); [pipe("post foot", [(X - .1, SALOON + .02, C + z), (X - .1, SALOON - .07, C + z)], .016, br, curve=False) for z in (1.08, 1.80)]; lamp("light of the screens", "AREA", T(X - .1, SALOON - .50, C + 1.7) @ rot(90, "X"), 15, (.62, .82, 1), 1.6, .8).visible_glossy = False
    K = T(X - .08, Y - .16, H) @ rot(2); box("keyboard", (.40, .15, .022), s.walnut(), K @ T(0, 0, .011), .006, 2); g, h = Bag(), Bag(); [(h if (i, j) in ((0, 0), (13, 3), (6, 1)) else g).box((.022, .022, .012), K @ T(-.175 + i * .0262 + j * .004 - .006, .05 - j * .027, .028) , .004, 2) for i in range(14) for j in range(4)]; g.done("keys", s.plain((236, 226, 200), .4, "keys")); h.done("keys", s.enamel(RUST)); box("space bar", (.14, .020, .012), s.plain((236, 226, 200), .4, "keys"), K @ T(0, -.060, .028), .004); [torus("key ring", .010, .0012, br, K @ T(-.175 + i * .0262 + j * .004 - .006, .05 - j * .027, .034), 12, sides=5) for i in range(14) for j in range(4)] if False else None; box("mouse", (.058, .10, .034), s.plastic((226, 218, 196)), K @ T(.29, -.01, .017), .016, 4)
    place("mug", T(X + .46, Y + .04, H) @ rot(40)); things.books(3, T(X - .88, Y + .16, H), 5, .16, .20, .14); box("notebook", (.17, .24, .018), s.leather((52, 40, 34)), T(X - .42, Y - .20, H + .009) @ rot(12), .004); k.picture("page", .15, .22, s.paper((238, 230, 208)), T(X - .42, Y - .20, H + .0185) @ rot(12) @ rot(-90, "X")); pipe("pencil", [(X - .47, Y - .25, H + .023), (X - .36, Y - .16, H + .023)], .0036, s.plain((224, 160, 50), .5, "pencil"), curve=False, sides=6); 
    L = T(X - 1.0, Y - .28, H); lathe("lamp foot", [(0, 0), (.075, 0), (.075, .018), (.02, .03), (0, .03)], s.enamel((52, 86, 80)), L, .005); pipe("lamp arm", [(0, 0, .02), (.02, .05, .34), (.22, .02, .56)], .008, br, L, curve=False); lathe("lamp shade", [(.02, .10), (.035, .09), (.075, .0), (.072, .0), (.030, .085), (.015, .092)], s.enamel((52, 86, 80)), L @ T(.27, .01, .47) @ rot(-18, "Y"), .003); ball("bulb", .022, s.glow(WARM, 14., "small bulb"), L @ T(.275, .01, .505), seg=8); lamp("desk lamp", "SPOT", L @ T(.275, .01, .49) @ rot(-10, "Y"), 14, (1, .74, .46), .03, spot=110, soft=.7)
    # his chair: an armchair, cut down and put on wheels
    import bar; Q = T(X - .05, Y - .86, C) @ rot(166); le = s.leather((92, 48, 28), "brown leather"); bar.cushion("chair seat", .56, .54, .12, le, Q @ T(0, 0, .50)); bar.cushion("chair back", .54, .66, .13, le, Q @ T(0, .29, .88) @ rot(80, "X"), .3, 1); [pipe("chair arm", [(q * .27, .22, .62), (q * .33, .10, .70), (q * .33, -.20, .70), (q * .28, -.24, .52)], .018, s.walnut(), Q) for q in (1, -1)]; lathe("chair post", [(0, .10), (.03, .10), (.03, .34), (.10, .42), (.10, .44), (0, .44)], br, Q, .004)
    for i in range(5): a = i * 2 * pi / 5; pipe("chair leg", [(0, 0, .13), (.17 * cos(a), .17 * sin(a), .11), (.30 * cos(a), .30 * sin(a), .07)], .018, br, Q, taper=.8); ball("castor", .030, s.rubber(), Q @ T(.30 * cos(a), .30 * sin(a), .032), (.5, 1, 1), seg=8)
    rug("rug-blue.png", X - .05, Y - .72, 2.3, 1.5, C, 3)


def rug(file, x, y, w, d, z, turn=0):
    """A woven carpet, a little rumpled, with a fringe."""
    if not k.LIGHT: return needlework(file, w, d, T(x, y, z) @ rot(turn))
    m = s.shown(file, rough=.95); n = 8 if k.LIGHT else 40; g = Bag(); r = random.Random(int(x * 10)); P = np.array([[((u - .5) * w, (v - .5) * d, .010 + .003 * sin(9 * u + 5 * v) + .002 * sin(23 * v - 7 * u)) for u in np.linspace(0, 1, n)] for v in np.linspace(0, 1, n)]); UV = np.array([[(u, v) for u in np.linspace(0, 1, n)] for v in np.linspace(0, 1, n)]); g.grid(P, UV); M = T(x, y, z) @ rot(turn); g.done("rug", m, M)


def needlework(file, w, d, M, bend=None, rows=None):
    """The rug of the film house: stitched in thick wool, row by row, and every stitch is one colour. The picture only says which. bend: takes (across, along, high) to where that is."""
    a, b = .0175, d / rows if rows else .0125; nx, ny = int(w / a), rows or int(d / b); q = np.random.default_rng(int(w * 1000) + ny); fx, fy = 5, 4; X, Y = np.linspace(-w / 2, w / 2, nx * fx + 1), np.linspace(-d / 2, d / 2, ny * fy + 1)
    j = np.minimum(np.arange(len(Y)) // fy, ny - 1); tall = q.uniform(.0050, .0074, (ny + 1, nx + 2)); gx, gy = np.meshgrid(X, Y); u = (gx + w / 2) / w * nx + (j[:, None] % 2) * .5; i = np.clip(np.floor(u - 1e-6).astype(int), 0, nx + 1); p = (u - i) * 2 - 1; v_ = (gy + d / 2) / d * ny; o = (v_ - np.floor(v_ - 1e-9 * (v_ > 0))) * 2 - 1
    lie = .010 + .003 * np.sin(9 * (gx / w + .5) + 5 * (gy / d + .5)) + .002 * np.sin(23 * (gy / d + .5) - 7 * (gx / w + .5)); up = tall[j[:, None], i] * np.sqrt(np.clip(1 - .86 * np.abs(p) ** 3, 0, 1)) * np.sqrt(np.clip(1 - .90 * np.abs(o) ** 2.4, 0, 1)); V = np.stack([gx + .0016 * np.sin(7 * gy + 2), gy + .0025 * np.sin(4 * gx + 1), lie + up], -1).reshape(-1, 3)
    if bend: V = bend(np.stack([V[:, 0], V[:, 1] + d / 2, up.reshape(-1) + .002], -1))        # a carpet that climbs the stairs
    c = np.arange(V.shape[0]).reshape(len(Y), len(X)); F = np.stack([c[:-1, :-1], c[:-1, 1:], c[1:, 1:], c[1:, :-1]], -1).reshape(-1, 4); J, I = np.divmod(np.arange(len(F)), len(X) - 1); row = np.minimum(J // fy, ny - 1); half = (row % 2) * .5; at = np.floor((I + .5) / fx + half) - half + .5
    uv = np.stack([np.clip(at / nx, .002, .998), (row + .5) / ny], -1); k.raw("rug", V, F, np.repeat(uv[:, None], 4, 1).reshape(-1, 2), None, (q.random((ny, nx + 2)))[row, np.floor((I + .5) / fx + half).astype(int)], [s.stitched(file)], M=M)
    if bend: return
    k.rope("fringe", [(sg * (w / 2 + .004 + .052 * (z if t % 2 else 1 - z)), -d / 2 + (t + .12 + .5 * z) * d / 150 + .002 * math.sin(t * 2.7), .010 - .004 * z) for sg in (1,) for t in range(150) for z in (0., .5, 1.)], .0026, M, curve=False, mat=s.hemp((206, 192, 160)), frayed=0.); k.rope("fringe", [(-(w / 2 + .004 + .052 * (z if t % 2 else 1 - z)), -d / 2 + (t + .12 + .5 * z) * d / 150 + .002 * math.sin(t * 3.1), .010 - .004 * z) for t in range(150) for z in (0., .5, 1.)], .0026, M, curve=False, mat=s.hemp((206, 192, 160)), frayed=0.)


def cluster():
    """A kitchen dresser with a computer on every shelf, where the plates used to be."""
    room("the dresser"); ok, br, co = s.oak(), s.brass(.35), s.copper(.3); x0, x1 = 4.12, 6.88; Y = SALOON; w = x1 - x0; m = (x0 + x1) / 2; slab("dresser", (x0, Y - .50, C + .06), (x1, Y, C + .86), ok, .005); k.panelling("dresser doors", (x1, Y - .50), (x0, Y - .50), C + .08, C + .84, ok, wide=.56, stile=.07, skirting=0, cap=False); slab("dresser top", (x0 - .03, Y - .54, C + .86), (x1 + .03, Y, C + .90), ok, .010, long=0); [ball("knob", .015, br, T(x, Y - .54, C + .56)) for x in np.arange(x0 + .47, x1, .55)]
    g = Bag(); zs = [.90, 1.24, 1.58, 1.92, 2.26]; [g.box((.03, .30, 1.42), T(x, Y - .15, C + .90 + .71), .004, 1, long=2) for x in (x0 + .015, x0 + w / 3, x0 + 2 * w / 3, x1 - .015)]; [g.box((w, .30, .024), T(m, Y - .15, C + z), .004, 1, long=0) for z in zs[1:]]; g.box((w + .10, .36, .05), T(m, Y - .18, C + 2.32), .012, 2, long=0); g.done("dresser shelves", ok); r = random.Random(44); cs = [s.plastic((226, 218, 196)), s.plastic((40, 42, 46)), s.steel(.3), s.enamel((52, 86, 80)), s.enamel(RUST)]; leds = [s.glow((90, 255, 150), 7., "led"), s.glow((255, 170, 70), 7., "led"), s.glow((120, 200, 255), 7., "led")]; cab = [s.plastic(c) for c in ((196, 62, 36), (226, 180, 64), (52, 120, 128), (230, 226, 214), (40, 40, 44))]; L = [Bag() for _ in leds]; bod = [Bag() for _ in cs]; port = Bag()
    for row, z in enumerate(zs[:-1]):
        for bay in range(3):
            xa = x0 + bay * w / 3 + .05; 
            if (row, bay) in ((3, 1),): [lathe("plate", [(0, 0), (.075, 0), (.085, .004), (.128, .016), (.124, .019), (.085, .009), (0, .008)], s.shown("beermat.png") if False else s.china((214, 224, 230)), T(xa + .14 + i * .27, Y - .06, C + z + .140) @ rot(78, "X"), .002) for i in range(3)]; continue
            x = xa
            while x < xa + w / 3 - .16:
                b = r.choice((.052, .052, .07, .095)); h = r.choice((.20, .23, .25)); c = r.randrange(5) if r.random() < .35 else r.randrange(3); bod[c].box((b - .006, .19, h), T(x + b / 2, Y - .15, C + z + .013 + h / 2), .006, 2); port.box((b * .5, .004, .016), T(x + b / 2, Y - .247, C + z + .05), .001, 1); [L[r.randrange(3) if r.random() < .5 else 0].box((.005, .003, .005), T(x + b / 2 - .012 + q * .012, Y - .2465, C + z + h - .02), .001, 1) for q in range(3) if r.random() < .8]
                if r.random() < .85 and not k.LIGHT: x2 = x + b / 2; sw = r.uniform(.03, .08); pipe("cable", [(x2, Y - .245, C + z + .05), (x2, Y - .285, C + z + .045), (x2 + sw, Y - .30, C + z + .018), (x2 + sw + .12, Y - .285, C + z + .020), (min(x2 + .35, xa + w / 3 - .10), Y - .275, C + z + .022)], .0042, r.choice(cab), sides=6)
                x += b
    [b.done("computers", c) for b, c in zip(bod, cs)]; port.done("ports", s.plastic((14, 14, 16))); [b.done("leds", c) for b, c in zip(L, leds)]
    for z in zs[1:]: box("shelf strip", (w - .1, .006, .004), s.glow(WARM, 5., "strip"), T(m, Y - .29, C + z - .015), .0005)
    lamp("dresser light", "AREA", T(m, Y - .42, C + 1.9) @ rot(60, "X"), 10, (1, .72, .44), 2.4, .1); P = T(m, Y - .30, C + 2.02); box("plate", (.70, .012, .13), br, T(m, Y - .372, C + 2.32), .003) if False else None; k.letters("name on the dresser", "Twenty-nine small computers", .075, s.gilt(), T(m, Y - .366, C + 2.32), "IMFeENit28P", .004, .001)
    for i in range(6): x = x0 + .2 + i * .08; pipe("copper pipe", [(x, Y - .12, C + 2.34), (x, Y - .12, C + 2.46 + i * .02), (x - .1 - i * .02, Y - .12, C + 2.56 + i * .02) if False else (x, Y - .10, C + 2.75)], .013, co, curve=False)
    t = T(m + 1.05, Y - .30, C + .90); lathe("fan", [(0, 0), (.12, 0), (.12, .06), (0, .06)], s.plastic((40, 42, 46)), t @ T(0, 0, .13) @ rot(90, "X"), .006); [torus("grille", q, .003, br, t @ T(0, -.064, .13) @ rot(90, "X"), 40, sides=6) for q in (.035, .065, .095, .118)]; box("fan foot", (.14, .08, .015), ok, t @ T(0, -.03, .008), .003)


def bench():
    """The workbench, where the daylight comes down from the pavement."""
    room("the workbench"); bm, ok, br, st, ir = s.butcher(), s.oak(), s.brass(.4), s.steel(.5), s.iron(.5); x0, x1 = .42, 3.32; y1 = .80; H = C + .90; r = random.Random(33); slab("bench top", (x0, .02, H - .09), (x1, y1, H), bm, .008, long=0); g = Bag(); [g.box((.13, .13, .81), T(x, y, C + .405), .01, 2, long=2) for x in (x0 + .12, x1 - .12) for y in (.12, y1 - .12)]; g.box((x1 - x0 - .2, .10, .16), T((x0 + x1) / 2, y1 - .12, C + .72), .008, 2); g.box((x1 - x0 - .1, .66, .04), T((x0 + x1) / 2, .41, C + .20), .006, 2, long=0); g.done("bench", s.beam())
    for i in range(3): x = .95 + i * .72; box("bench drawer", (.62, .03, .15), ok, T(x, y1 - .05, C + .72), .008, 2); pipe("cup handle", [(x - .05, y1 - .03, C + .72), (x - .03, y1 + .0, C + .715), (x + .03, y1 + .0, C + .715), (x + .05, y1 - .03, C + .72)], .006, br)
    place("shut crate", T(.85, .42, C + .22)); place("crate", T(1.55, .42, C + .22)); box("tool box", (.60, .32, .26), s.enamel(RUST, .7, "tool box", .7), T(2.5, .42, C + .35), .02, 3); pipe("tool box handle", [(2.35, .42, C + .48), (2.37, .42, C + .54), (2.63, .42, C + .54), (2.65, .42, C + .48)], .010, st)
    V = T(3.02, y1 - .02, H); box("vice", (.20, .14, .10), s.enamel((40, 66, 90), .7, "vice blue", .8), V @ T(0, -.06, .05), .02, 3); box("vice jaw", (.20, .05, .16), s.enamel((40, 66, 90), .7, "vice blue", .8), V @ T(0, -.03, .10), .012, 3); box("vice jaw", (.20, .05, .16), s.enamel((40, 66, 90), .7, "vice blue", .8), V @ T(0, .06, .10), .012, 3); pipe("vice screw", [(0, -.05, .04), (0, .20, .04)], .014, st, V, curve=False); pipe("vice bar", [(-.12, .19, .04), (.12, .19, .04)], .007, st, V, curve=False); [ball("bar end", .012, st, V @ T(q * .12, .19, .04), seg=8) for q in (1, -1)]
    # tools on a board, each with its shape painted behind it; it hangs below the shaft
    B = T(1.95, .035, C + 1.22) @ rot(180); box("tool board", (2.0, .02, .50), s.paint((214, 204, 178), .3, "tool board", .4), B, .004); tools = Bag(); hd = Bag(); sh = Bag()
    for i in range(13):
        x = -.90 + i * .15; L = .17 + .10 * ((i * 7) % 5) / 5; kind = i % 4
        sh.box((.045 if kind else .09, .001, L + .16), B @ T(x, -.0105, .0), .002, 1); hd.box((.024, .022, .12), B @ T(x, -.026, -.02 - L / 2), .008, 2)
        if kind == 0: tools.box((.095, .028, .035), B @ T(x, -.03, L / 2 + .02), .005, 2); tools.box((.014, .012, L), B @ T(x, -.026, .02), .003, 1)
        elif kind == 1: tools.box((.010, .010, L), B @ T(x, -.026, .05), .003, 1)
        elif kind == 2: [tools.box((.012, .010, L), B @ T(x + q * .012, -.026, .05) @ rot(q * 4, "Y"), .003, 1) for q in (1, -1)]
        else: tools.box((.030, .003, L), B @ T(x, -.026, .05), .001, 1)
    tools.done("tools", st); hd.done("handles", s.enamel(RUST)); sh.done("shapes of tools", s.plain((156, 146, 122), .8, "shape"))
    # on the bench: a scope, an iron, a lens, a head
    S = T(.78, .30, H) @ rot(172); box("oscilloscope", (.40, .34, .30), s.enamel((206, 198, 176), .6, "scope", .4), S @ T(0, 0, .16), .02, 3); k.picture("trace", .20, .16, s.shown("screen-waves.png", 2.2), S @ T(-.075, -.1715, .19)); k.frame("scope bezel", .20, .16, s.plastic((30, 30, 32)), S @ T(-.075, -.172, .19), .014, .014); [lathe("knob", [(0, 0), (.017, 0), (.015, .02), (0, .021)], s.plastic((30, 30, 32)), S @ T(.08 + (i % 2) * .06, -.171, .09 + (i // 2) * .07) @ rot(90, "X"), .003) for i in range(6)]; head(T(1.52, .36, H - .022) @ rot(186)); drum_bits = None; L = T(2.05, .16, H); lathe("lens foot", [(0, 0), (.07, 0), (.07, .02), (0, .03)], ir, L, .005); pipe("lens arm", [(0, 0, .02), (0, .0, .36), (.02, .243, .462)], .009, br, L, curve=False); torus("lens rim", .085, .012, s.enamel((52, 86, 80)), L @ T(.02, .32, .49) @ rot(20, "X")); lathe("lens", [(0, -.006), (.05, -.004), (.08, 0), (.05, .004), (0, .006)], s.glass(), L @ T(.02, .32, .49) @ rot(20, "X"), 0); torus("lens light", .072, .003, s.glow((255, 236, 206), 12., "lens light"), L @ T(.02, .32, .482) @ rot(20, "X")); lamp("lens light", "AREA", L @ T(.02, .32, .47) @ rot(20, "X"), 5, (1, .9, .76), .15)
    box("board being made", (.17, .12, .003), s.plain((30, 92, 62), .35, "circuit board"), T(2.08, .50, H + .012) @ rot(8), .002); g = Bag(); [g.box((r.choice((.012, .02, .028)), r.choice((.010, .018)), .006), T(2.08 + r.uniform(-.07, .07), .50 + r.uniform(-.045, .045), H + .016) @ rot(8), .001, 1) for _ in range(20)]; g.done("parts", s.plastic((24, 24, 26))); 
    # drawers, ninety of them, on the left wall
    D = T(0, 1.55, C) @ rot(LEFT); box("chest of small drawers", (1.24, .24, .845), ok, D @ T(0, -.12, 1.2225), .006); g, q, kn = Bag(), Bag(), Bag(); [(g.box((.112, .012, .082), D @ T(-.555 + i * .1234, -.243, .85 + j * .0915), .004, 2), kn.box((.018, .014, .010), D @ T(-.555 + i * .1234, -.254, .835 + j * .0915), .004, 2), q.quad([tuple(D @ T(-.555 + i * .1234, 0, .868 + j * .0915) @ Vector(p)) for p in ((-.035, -.2497, -.011), (.035, -.2497, -.011), (.035, -.2497, .011), (-.035, -.2497, .011))])) for i in range(10) for j in range(9)]; g.done("drawers", s.seat()); kn.done("knobs", br); q.done("labels", s.paper((236, 226, 196))); box("chest below", (1.24, .40, .78), s.paint(GREEN, .5, "kitchen paint", .6), D @ T(0, -.20, .40), .008)
    Hm = T(W - .25, 4.70, C + .98) @ rot(RIGHT)                          # on the shelf across the room, where the old drum was
    lathe("diving helmet", [(0, 0), (.22, 0), (.235, .02), (.20, .05), (.14, .08), (.13, .11), (.165, .16), (.18, .24), (.165, .33), (.11, .40), (.04, .425), (0, .43)], s.copper(.5), Hm @ Matrix.Scale(.95, 4), .01); [(torus("porthole", .062, .012, br, Hm @ Matrix.Scale(.95, 4) @ rot(a) @ T(0, -.170, .24) @ rot(90, "X")), lathe("porthole glass", [(0, 0), (.06, 0), (.05, .008), (0, .010)], s.plastic((14, 20, 26)), Hm @ Matrix.Scale(.95, 4) @ rot(a) @ T(0, -.168, .24) @ rot(90, "X"), 0)) for a in (0, 90, -90)]


def hologram():
    """A burger that is only light: turned, taken apart, argued with."""
    room("the burger of light"); X, Y = 9.17, 1.75; M = T(X, Y, C); br, ok, dk = s.brass(.4), s.oak(), s.paint((44, 52, 56), .5, "steel paint", .5); place("barrel", M, 1.02); lathe("table top", [(0, .88), (.46, .88), (.47, .895), (.46, .915), (0, .915)], ok, M, .006); lathe("projector", [(0, .915), (.21, .915), (.22, .935), (.18, .955), (.13, .975), (.12, .99), (0, .99)], br, M, .004); lathe("projector lens", [(0, .991), (.10, .991), (.06, 1.0), (0, 1.004)], s.glow((255, 180, 110), 7., "projector"), M, 0); [torus("rings", q, .004, dk, M @ T(0, 0, .957), 60, sides=6) for q in (.15, .17)]
    ho = s.hologram(); lay = [("bun", 1.06, [(0, 0), (.17, 0), (.20, .02), (.20, .055), (.18, .075), (0, .075)]), ("patty", 1.21, [(0, 0), (.19, 0), (.205, .02), (.205, .045), (.19, .06), (0, .06)]), ("tomato", 1.42, [(0, 0), (.17, 0), (.18, .012), (.17, .024), (0, .024)]), ("bun, above", 1.60, [(0, 0), (.19, 0), (.21, .03), (.195, .085), (.14, .145), (.06, .175), (0, .18)])]
    for n, z, line in lay: lathe("light, " + n, line, ho, M @ T(0, 0, z), .010, 64)
    k.sheet("light, cheese", lambda u, v: ((u - .5) * .40, (v - .5) * .40, 1.335 - .05 * max(0, (max(abs(u - .5), abs(v - .5)) * 2 - .74) / .26)), 24, 24, ho, M @ rot(20)); A = np.linspace(0, 2 * pi, 97); P = np.array([[(cos(a) * q * (1 + .05 * sin(9 * a)), sin(a) * q * (1 + .05 * sin(9 * a)), 1.51 + (q > .15) * .014 * sin(13 * a)) for a in A] for q in (.02, .16, .225)]); g = Bag(); g.grid(P, P[..., :2], .5, close=True); g.done("light, lettuce", ho, M); li = s.glow((255, 150, 80), 3.5, "thin light"); [torus("thin ring", q, .0014, li, M @ T(0, 0, z), 96, sides=5) for q, z in ((.27, 1.03), (.25, 1.85), (.30, 1.44))]; [pipe("pointer", [(q * .21, 0, z), (q * .34, 0, z + .03), (q * .46, 0, z + .03)], .0013, li, M @ rot(-32), curve=False, sides=5) for q, z in ((1, 1.24), (-1, 1.36), (1, 1.66), (-1, 1.10))]
    [k.letters("note", t, .034, li, M @ rot(-32) @ T(q * .47, 0, z + .03), "SpecialElite-Regular", .0004, 0, "LEFT" if q > 0 else "RIGHT") for t, q, z in (("must not fall apart", 1, 1.24), ("ask Aleksandra", -1, 1.36), ("sesame: 212", 1, 1.66), ("warm, not hot", -1, 1.10))]; lamp("light of the burger", "POINT", M @ T(0, 0, 1.4), 9, (1, .52, .24), .16)


def plans():
    """The wall where the idea was: drawings, pins, and string."""
    room("the wall of plans"); M = T(W, 2.0, C + 1.42) @ rot(RIGHT); cork, br, r = s.plain((168, 122, 78), .95, "cork"), s.brass(.2), random.Random(8); box("board", (3.0, .025, 1.36), cork, M @ T(0, -.02, 0), .004); k.frame("board frame", 2.98, 1.34, s.oak(), M @ T(0, -.03, 0), .06, .035); pins = []; files = [("blueprint.png", .92, -.60, .06), ("menu.png", .34, .42, .30), ("screen-map.png", .44, 1.06, .24), ("portrait-scrappy.png", .24, -1.28, .18), ("quiz.png", .24, .34, -.34), ("chart.png", .50, 1.00, -.28)]
    from os.path import join; import bpy
    for f, w, x, z in files: m = s.shown(f); im = next(n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE"); h = w * im.size[1] / im.size[0]; P = M @ T(x, -.036 - h * .0135 - r.random() * .004, z) @ rot(r.uniform(-4, 4), "Y") @ rot(1.5, "X"); k.picture("drawing", w, h, m, P); p = P @ Vector((0, -.004, h / 2 - .015)); pins.append(p); ball("pin", .008, s.enamel(RUST), T(*p), seg=8)
    st = s.plain((186, 40, 26), .8, "red string"); [pipe("string", [pins[a], tuple((Vector(pins[a]) + Vector(pins[b])) / 2 + Vector((-.012, 0, -.03))), pins[b]], .0022, st, sides=5) for a, b in ((3, 0), (0, 1), (1, 2), (0, 4), (4, 5))]
    for y in (1.1, 2.9): D = T(W, y, C + 2.32) @ rot(RIGHT); pipe("lamp arm", [(0, 0, 0), (0, -.20, .05), (0, -.36, -.02)], .009, br, D); lathe("lamp shade", [(.018, .09), (.03, .08), (.085, .0), (.08, .0), (.026, .074), (.014, .08)], s.enamel((52, 86, 80)), D @ T(0, -.37, -.10) @ rot(24, "X"), .003); lamp("light on the plans", "SPOT", k.aim(D @ Vector((0, -.38, -.05)), M @ Vector((0, 0, -.1)) * .35 + (M @ Vector(((2.0 - y) * -1, 0, -.1))) * .65), 24, (1, .78, .52), .04, spot=100, soft=.8)


def shelves_():
    """Along the right wall, further in: things that are nearly something."""
    room("things that are nearly something"); ok, st, br, ir = s.beam(), s.steel(.5), s.brass(.4), s.iron(.4); r = random.Random(71); X = W; y0, y1 = 3.90, 6.05
    for z in (.42, .98, 1.52): slab("shelf", (X - .46, y0, C + z - .04), (X, y1, C + z), ok, .006, long=1)
    [slab("post", (X - .46, y, C), (X - .39, y + .07, C + 1.90), ok, .006, long=2) for y in (y0, (y0 + y1) / 2 - .035, y1 - .07)]; [head(T(X - .26, y, C + 1.498) @ rot(RIGHT + a), f) for y, a, f in ((4.15, 8, "screen-question.png"), (5.45, -14, "screen-waves.png"))]; drum(T(X - .25, 4.80, C + .98) @ rot(RIGHT) @ rot(90, "Y") @ T(-.235, 0, -.35), False) if False else None
    [place(n, T(X - .24, y, C + z) @ rot(a)) for n, y, z, a in (("shut crate", 5.35, .0, 88), ("crate", 4.30, .42, 90), ("crate", 5.45, .42, 90))]; [torus("coil", .10 - i * .005, .012, s.plastic(c), T(X - .24, 5.18 + .25 * i, C + .992), 40, sides=8) for i, c in enumerate(((196, 62, 36), (226, 180, 64), (52, 120, 128)))]
    [torus("gear", .055 + .012 * i, .012, br, T(X - .16, 4.95 + i * .02, C + 1.60 + .04 * i) @ rot(90, "Y") @ rot(10 * i, "X"), 24) for i in range(3)]; [pipe("spare arm", [(X - .2 - .02 * i, 5.70 + .1 * i, C + 1.518), (X - .22, 5.70 + .1 * i, C + 1.72), (X - .10, 5.72 + .1 * i, C + 1.90)], .018, st if i else s.copper(.4)) for i in range(3)]
    # a machine that prints, slowly, half a bun
    P = T(X - .55, 6.36, C) @ rot(RIGHT); place("barrel", P @ T(0, .12, 0), .86) if False else None; box("printer table", (.62, .60, .74), s.paint(GREEN, .5, "kitchen paint", .6), P @ T(0, 0, .37), .01); g = Bag(); [g.box((.035, .035, .62), T(a * .27, b * .27, 1.05), .004, 1) for a in (1, -1) for b in (1, -1)]; [g.box((.575, .035, .035), T(0, b * .27, z), .004, 1) for b in (1, -1) for z in (.757, 1.345)]; [g.box((.035, .575, .035), T(a * .27, 0, z), .004, 1) for a in (1, -1) for z in (.757, 1.345)]; g.done("printer frame", br, P); box("bed", (.40, .40, .012), s.plastic((20, 20, 22)), P @ T(0, 0, .82), .003); box("bed foot", (.16, .16, .076), st, P @ T(0, 0, .777), .004); [torus("layer", .115 * math.sqrt(1 - (i / 22) ** 2 * .6), .0042, s.plain((206, 122, 54), .5, "printed"), P @ T(0, 0, .831 + i * .0068), 48, sides=6) for i in range(13 if not k.LIGHT else 6)]; pipe("rail", [(-.27, 0, 1.0), (.27, 0, 1.0)], .008, st, P, curve=False); [pipe("rail, side", [(a * .27, -.27, 1.0), (a * .27, .27, 1.0)], .008, st, P, curve=False) for a in (1, -1)]; box("print head", (.06, .06, .07), s.enamel(RUST), P @ T(.10, 0, .985), .008); lathe("nozzle", [(0, 0), (.004, 0), (.012, .02), (0, .02)], br, P @ T(.10, 0, .928)); box("printer light", (.40, .012, .006), s.glow((255, 226, 190), 9., "printer light"), P @ T(0, -.25, 1.325), .001); lamp("printer light", "AREA", P @ T(0, -.2, 1.31), 5, (1, .88, .72), .4, .05)


def prototypes():
    """Every burger that led to this one, under glass."""
    room("earlier burgers"); ok, br, gl = s.oak(), s.brass(.3), s.glass((240, 244, 242), .0, "bell jar"); y0, y1 = 4.18, 7.30; X = 0; r = random.Random(3)
    for z in (1.10, 1.66): slab("shelf", (0, y0, C + z - .035), (.34, y1, C + z), ok, .006, long=1); [box("bracket", (.26, .04, .14), s.black(), T(.13, y, C + z - .105), .008) for y in (y0 + .2, (y0 + y1) / 2, y1 - .2)]; box("strip", (.006, y1 - y0 - .1, .010), s.glow(WARM, 6., "strip"), T(.300, (y0 + y1) / 2, C + z - .042), .0005)
    names = ["No. 1  burnt", "No. 2  raw", "No. 3  fell apart", "No. 4  too honest", "No. 5  hummed", "No. 6  nearly", "No. 7  square", "No. 8  exploded", "No. 9  sad", "No. 10  good"]; dark = s.plain((26, 20, 18), .9, "burnt")
    for at_, i in enumerate((0, 2, 5, 6, 7, 9)):                                # six of the ten; the others are in the log book
        n = names[i]; row, c = divmod(at_, 3); y = y0 + .52 + c * 1.04; P = T(.17, y, C + (1.66, 1.10)[row]); lathe("foot", [(0, 0), (.115, 0), (.12, .008), (.12, .028), (.105, .036), (0, .036)], s.walnut(), P, .004); lathe("bell jar", [(.100, .036), (.100, .17), (.085, .225), (.045, .255), (.012, .262), (.012, .275), (.018, .285), (.010, .297), (0, .298)], gl, P, .010).visible_shadow = False; Q = P @ T(0, 0, .036)
        if i == 0: lathe("burnt", [(0, 0), (.05, 0), (.055, .02), (.05, .05), (.03, .07), (0, .072)], dark, Q, .012)
        elif i == 2: [box("bits", (.05, .04, .014), s.plain(c_, .5, "bits"), Q @ T(r.uniform(-.045, .045), r.uniform(-.045, .045), .01 + j * .008) @ rot(r.uniform(0, 360)) @ rot(r.uniform(-20, 20), "X"), .006) for j, c_ in enumerate(((190, 112, 48), (74, 40, 26), (104, 156, 48), (240, 164, 36), (190, 112, 48)))]
        elif i == 6: [box("square burger", (.10, .10, h), s.plain(c_, .5, "bits"), Q @ T(0, 0, z), .006, 2) for z, h, c_ in ((.012, .022, (190, 112, 48)), (.034, .018, (74, 40, 26)), (.046, .005, (240, 164, 36)), (.066, .034, (190, 112, 48)))]
        elif i == 7: [box("crumb", (.012, .012, .008), s.plain((190, 112, 48) if j % 2 else (74, 40, 26), .7, "bits"), Q @ T(.07 * cos(j * 2.4) * (j % 5) / 5, .07 * sin(j * 2.4) * (j % 5) / 5, .004), .003) for j in range(24)]
        else: things.burger(Q @ rot(i * 40) @ Matrix.Diagonal((1, 1, (.8 if i == 8 else 1), 1)))
        lamp("light on a burger", "SPOT", k.aim((.62, y, C + (1.66, 1.10)[row] + .52), (.17, y, C + (1.66, 1.10)[row] + .08)), 9, (1, .80, .56), .02, spot=34, soft=.6); k.letters("label", n, .030, s.gilt(), T(.343, y, C + (1.66, 1.10)[row] - .017) @ rot(LEFT), "IMFeENit28P", .001, .0002)
    [place("cask on its side", T(.42, y, C) @ rot(LEFT), 1.1) for y in (4.75, 5.40)]; place("barrel", T(.38, 6.95, C), 1.0); place("rope coil", T(.55, 6.15, C)); st = s.iron(.7); [ball("cannon ball", .075, st, T(.30 + (i % 3) * .152 + (.076 if i > 5 else 0), 5.42 + (i // 3 % 2) * .15 + (.07 if i > 5 else 0), C + .075 + (.125 if i > 5 else 0)), seg=12) for i in range(8)] if False else None


def anchor():
    room("the anchor"); ir = s.iron(.8, .4, .8); M = T(3.72, 7.18, C) @ rot(8) @ rot(-10, "X") if False else T(7.36, .32, C) @ rot(180) @ rot(8, "X"); pipe("shank", [(0, 0, .06), (0, 0, 1.45)], .040, ir, M, curve=False, taper=.8); pipe("arms", [(-.48, 0, .40), (-.34, 0, .14), (0, 0, .04), (.34, 0, .14), (.48, 0, .40)], .042, ir, M); [box("fluke", (.17, .05, .22), ir, M @ T(q * .46, 0, .36) @ rot(q * 28, "Y"), .02, 2) for q in (1, -1)]; pipe("stock", [(-.42, 0, 1.28), (.42, 0, 1.28)], .034, s.beam(), M, curve=False); torus("ring", .09, .016, ir, M @ T(0, 0, 1.55) @ rot(90, "X")); [ball("cannon ball", .075, s.iron(.7), T(6.55 + (i % 3) * .152 + (.076 if i > 5 else 0), .24 + (i // 3 % 2) * .15 + (.07 if i > 5 else 0), C + .075 + (.125 if i > 5 else 0)), seg=12) for i in range(8)]


def build():
    if "crate" not in k._props: things.build()
    if "jar, pickles" not in k._props: kitchen.food()
    tun(); beer_cellar(); lights_(); cradle(); desk(); cluster(); bench(); hologram(); plans(); shelves_(); prototypes(); anchor()
