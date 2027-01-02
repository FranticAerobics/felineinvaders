# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The things that are already drawn in the newest Reliaburger deck (reliaburger/slides/originals), rebuilt in the round so that the pub belongs to the same world: thick carved wood, clay, old brass, frosted light.

Gravy himself is not made here. He is finished: ../gravy, models/gravy/gravy-lying.blend. guest() puts that very model in his bed.
"""
import math, os, random
import bpy, numpy as np
from mathutils import Matrix, Vector

import kit as k, stuff as s
from kit import T, rot, Bag, prop, place, box, slab, lathe, pipe, ball
from stuff import lin

cos, sin, pi = math.cos, math.sin, math.pi
GRAVY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../models/gravy/gravy-lying.blend")


# ---- cut by hand ----

@s.once
def carved(colour=(142, 94, 66), name="carved wood", deep=1.):
    """Wood as the deck has it: a warm brown, no varnish, and every line of the grain cut in with a tool."""
    x = s.Mix(f"{name} {colour} {deep}"); a = x.noise(1, 3, (.85, 13, 1), .9); b = x.noise(1, 2, (1.7, 30, 1), .5); far = lambda n, q: x.maths("ABSOLUTE", x.maths("SUBTRACT", x.maths("FRACT", x.mul(n, q)), .5)); big = x.ramp(far(a, 6.), .13, .0); small = x.ramp(far(b, 5.), .11, .0); cut = x.maths("MINIMUM", 1., x.add(x.mul(big, .95), x.mul(small, .45)))
    lump = x.noise(9, 2); c = x.shade(lin(*colour), x.add(.74, x.mul(x.maths("FRACT", x.mul(x.rnd, 7.3)), .34), x.mul(lump, .30))); c = x.mix(x.mul(cut, .40), c, lin(*(int(q * .36) for q in colour))); c = x.mix(x.mul(x.edge(.008), .60), c, lin(*(min(255, int(q * 1.34 + 16)) for q in colour))); c = x.mix(x.mul(x.corner(.03), .75), c, lin(*(int(q * .20) for q in colour)))
    return x.done(c, x.add(.66, x.mul(cut, .14)), x.add(x.mul(cut, -1.), x.mul(lump, .6)), .0038 * deep, soft=.006, **{"Specular IOR Level": .32})

red_wood = lambda: carved((150, 84, 54), "carved, red")
clay = once_clay = lambda c=(112, 68, 48): s.plain(c, .74, "brown clay")
dark_iron = lambda: s.metal((74, 74, 76), .50, "black iron, beaten", .9)


@s.once
def frosted(inner=(255, 232, 172), outer=(255, 158, 70), power=6.):
    """The glass of the lantern: white in the middle, orange at the rim."""
    x = s.Mix("frosted light"); f = x.node("ShaderNodeLayerWeight", Blend=.35) if False else x.node("ShaderNodeLayerWeight"); f.inputs["Blend"].default_value = .35; t = f.outputs["Facing"]; c = x.mix(x.ramp(t, .15, .85), lin(*inner), lin(*outer)); return x.done(lin(240, 220, 180), .35, **{"Emission Color": c, "Emission Strength": x.mul(x.ramp(t, .0, .95, 1., .22), power)})


def wave(p, seed=0, size=.10):
    """The unsteady hand: soft lumps, the same on both sides of an edge."""
    r = random.Random(seed); out = 0
    for i in range(7): q = 1 if i < 4 else 2.7; d = np.array([r.gauss(0, 1) for _ in range(3)]); d /= np.linalg.norm(d); out = out + np.sin(p @ d * 2 * pi / size * q * r.uniform(.6, 1.2) + r.uniform(0, 6)) / q
    return out / 4


def hewn(bag, size, M=None, r=.010, amp=.003, step=.035, seed=None, long=None, rnd=None):
    """A block cut with a knife: round edges, no straight line."""
    if k.SIMPLE: return bag.box(size, M, 0, 1, rnd, long=long)
    size = np.array(size, float); r = min(r, .45 * size.min()); core = size / 2 - r; sg_ = 2 if k.LIGHT else 4; th = np.tan(np.radians(np.linspace(0, 45, sg_))); seed = k.R.randrange(10 ** 6) if seed is None else seed; L = int(np.argmax(size)) if long is None else long; step = step * (3 if k.LIGHT else 1); rnd = k.R.random() if rnd is None else rnd; off = np.array((k.R.random() * 7, k.R.random() * 7))
    def line(c): n = max(2, int(2 * c / step) + 1); return np.r_[-c * np.ones(sg_), np.linspace(-c, c, n)[1:-1], c * np.ones(sg_)], np.r_[-th[::-1], np.zeros(n - 2), th]
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3; (pu, au), (pv, av) = line(core[u]), line(core[v]); U, V = np.meshgrid(pu, pv); AU, AV = np.meshgrid(au, av)
        for sg in (1, -1):
            d = np.zeros((*U.shape, 3)); d[..., ax] = sg; d[..., u] = AU; d[..., v] = AV; d /= np.linalg.norm(d, axis=2, keepdims=True); p = d * r; p[..., ax] += sg * core[ax]; p[..., u] += U; p[..., v] += V; q = p + d * (wave(p, seed) * amp)[..., None]; al, ac = (u, v) if u == L else (v, u); uv = np.stack([p[..., al], p[..., ac]], -1) if ax != L else np.stack([p[..., u] * .05, p[..., v]], -1)
            if M is not None: m = np.array(M); q = q @ m[:3, :3].T + m[:3, 3]
            bag.grid(q, uv + off + (0, .37 * ax + .11 * sg), rnd, flip=sg < 0)


# ---- what the deck shows ----

def crates():
    L, D, H = .56, .38, .32; r = random.Random(1)
    def sides(g):
        for i in range(3):
            z = (i + .5) * H / 3
            for sg in (1, -1): hewn(g, (L - .02, .024, H / 3 - .007), T(0, sg * (D / 2 - .012), z) @ rot(r.uniform(-.7, .7), "Y"), .007, .0028, long=0); hewn(g, (.024, D - .05, H / 3 - .007), T(sg * (L / 2 - .014), 0, z) @ rot(r.uniform(-.7, .7), "X"), .007, .0028, long=1)
        for a in (1, -1):
            for b in (1, -1): hewn(g, (.058, .036, H + .012), T(a * (L / 2 - .026), b * (D / 2 - .006), H / 2 + .004) @ rot(r.uniform(-.8, .8), "Y"), .009, .003, long=2); hewn(g, (.036, .052, H + .012), T(a * (L / 2 - .004), b * (D / 2 - .030), H / 2 + .004), .009, .003, long=2)
    with prop("crate"):
        g = Bag(); sides(g); [hewn(g, (L - .06, D / 4 - .006, .018), T(0, -D / 2 + (i + .5) * D / 4, .012), .006, .002, long=0) for i in range(4)]; g.done("crate", carved())
    with prop("shut crate"):
        g = Bag(); sides(g); [hewn(g, (L - .02, D / 4 - .004, .024), T(0, -D / 2 + (i + .5) * D / 4, H - .004) @ rot(r.uniform(-.5, .5)), .008, .0028, long=0) for i in range(4)]; [hewn(g, (.056, D + .012, .026), T(a * (L / 2 - .026), 0, H + .012) @ rot(r.uniform(-.6, .6)), .009, .003, long=1) for a in (1, -1)]; g.done("crate", carved())


def lantern():
    """Brown clay, two thick arms, a frosted belly full of light. The thin blue ring at the foot is the only thing in it that was made this century."""
    with prop("ship lantern"):
        cl = clay(); lathe("foot", [(0, 0), (.064, 0), (.069, .008), (.068, .024), (.060, .034), (.064, .044), (.063, .060), (.050, .074), (.044, .080), (.044, .088), (0, .088)], cl, None, .006)
        lathe("frosted glass", [(.036, .086), (.046, .100), (.053, .124), (.052, .150), (.044, .176), (.036, .192), (0, .192)], frosted(), None, .006).visible_shadow = False; lathe("collar", [(.040, .186), (.049, .188), (.050, .200), (.046, .206), (.046, .222), (.040, .230), (.030, .232), (.030, .240), (0, .240)], cl, None, .005); lathe("lid", [(.028, .240), (.050, .246), (.049, .254), (.032, .268), (.014, .274), (.012, .278), (.017, .286), (.012, .297), (0, .300)], cl, None, .005)
        [pipe("arm", [(q * .045, 0, .214), (q * .066, 0, .212), (q * .074, 0, .196), (q * .077, 0, .150), (q * .078, 0, .100), (q * .074, 0, .070), (q * .058, 0, .056)], .0085, cl, None, flat=1.3) for q in (1, -1)]; pipe("ring", [(.013 * cos(a), 0, .309 + .013 * sin(a)) for a in np.linspace(0, 2 * pi, 20)], .0032, cl, curve=False, sides=8)
        lathe("smart ring", [(.0695, .013), (.0705, .013), (.0705, .017), (.0695, .017)], s.glow((70, 168, 172), .5, "smart ring"), None, 0); k.lamp("lantern light", "POINT", T(0, 0, .14), 5.5, (1, .66, .36), .04, tag="evening house night")


def stick(bag, a, b, line):
    a, b = Vector(a), Vector(b); d = b - a; L = d.length; lathe("", [(0, 0), *((q, t * L) for q, t in line), (0, L)], None, Matrix.Translation(a) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4(), .004, 12 if k.LIGHT else 28, bag)


def wheel():
    with prop("wheel"):                                                      # front to -y
        X = rot(90, "X"); g = Bag(); N = 8; br = s.brass(.4)
        for r0, r1, z in ((.345, .435, .058), (.095, .135, .056)): lathe("", [(r0, -z / 2), (r1, -z / 2), (r1, z / 2), (r0, z / 2), (r0, -z / 2)], None, X, .014, 80, g, bent=True)
        lathe("", [(.360, .028), (.420, .028), (.420, .036), (.360, .036), (.360, .028)], None, X, .003, 80, g, bent=True)
        for i in range(N):
            a = i * 2 * pi / N; d = Vector((cos(a), 0, sin(a))); stick(g, d * .06, d * .37, [(.017, 0), (.017, .22), (.026, .32), (.019, .40), (.030, .58), (.018, .74), (.025, .84), (.017, 1)]); stick(g, d * .42, d * .60, [(.013, 0), (.014, .15), (.026, .42), (.025, .75), (.012, 1)]); b = a + pi / N; e = Vector((cos(b), 0, sin(b)))
            for h in (a, b): p = Vector((cos(h), 0, sin(h))) * .39; ball("pin", .011, br, T(p.x, -.036, p.z), (1, .5, 1), seg=8)
        lathe("", [(0, -.045), (.075, -.045), (.08, 0), (.075, .045), (0, .045)], None, X, .012, bag=g); g.done("wheel", red_wood()); lathe("hub", [(0, .044), (.052, .044), (.050, .054), (.030, .060), (.026, .068), (0, .070)], br, X, .004)


def barrel(name, r, h, big=1.18, staves=15, scrolls=0):
    with prop(name):
        g = Bag(); prof = lambda t: r * (1 + (big - 1) * sin(pi * t)); tt = np.linspace(0, 1, 9 if k.LIGHT else 25); w = 2 * pi / staves; rn = random.Random(int(r * 1000)); m = 4 if k.LIGHT else 9
        for i in range(staves):
            a0, a1 = i * w + rn.uniform(-.02, .02), (i + 1) * w; a = np.linspace(a0, a1, m); edge = np.abs(np.linspace(-1, 1, m)) ** 6; P = np.array([[(cos(q) * (prof(t) - .007 * e + .0016 * sin(9 * t + i * 2.1 + 3 * q)), sin(q) * (prof(t) - .007 * e + .0016 * sin(9 * t + i * 2.1 + 3 * q)), t * h) for q, e in zip(a, edge)] for t in tt]); g.grid(P, np.stack(np.broadcast_arrays(tt[:, None] * h + i * .37, a[None] * r), -1), None)
        for z, up in ((.035 * h, 0), ((.60 if scrolls else .965) * h, 1)):
            n = 6; rr = prof(z / h) * .965
            for i in range(n): x0, x1 = -rr + 2 * rr * i / n, -rr + 2 * rr * (i + 1) / n; q = (x0 + x1) / 2; L = 2 * math.sqrt(max(.0001, rr * rr - q * q)); hewn(g, (x1 - x0 - .002, L * .97, .024), T(q, 0, z), .006, .002, long=1)
        lathe("", [(prof(0) * .985, .03 * h), (prof(0) * .90, 0), (prof(0), 0)], None, None, .002, staves * 4, g); lathe("", [(prof(1) - .004, h), (prof(1) * .90, h), (prof(1) * .93, h * .97), (prof(.6) * .93, h * (.60 if scrolls else .955))], None, None, .003, staves * 4, g); g.done("staves", carved((150, 96, 66), "carved staves")); ir = dark_iron(); v = Bag()
        for t in (.055, .29, .71, .945):
            b = .050 * (h / .86) ** .5; q = lambda z: prof(min(1, max(0, z / h))); z = t * h; lathe("hoop", [(q(z - b / 2) - .002, z - b / 2), (q(z - b / 2) + .008, z - b / 2), (q(z + b / 2) + .008, z + b / 2), (q(z + b / 2) - .002, z + b / 2)], ir, None, .003, staves * 4)
            for i in range(6): a = i * pi / 3 + t * 5; p = q(z) + .009; ball("", .0075 * (h / .86) ** .5 * 1.2, None, T(p * cos(a), p * sin(a), z), bag=v, seg=6)
        v.done("rivets", ir)
        for i in range(scrolls):
            a = i * 2 * pi / scrolls + .4; q = r * .52; L = h * rn.uniform(.62, .80); w_ = r * rn.uniform(.20, .26); n = 14 if k.LIGHT else 60; M = T(q * cos(a), q * sin(a), h * .60) @ rot(math.degrees(a)) @ rot(rn.uniform(5, 15), "Y") @ rot(rn.uniform(0, 360))
            def roll(u, v): t = u * 3.1; q_ = w_ * (.52 + .48 * u) * (1 + .03 * sin(7 * v + i)); return (q_ * cos(t * 2 * pi), q_ * sin(t * 2 * pi), v * L + .004 * sin(5 * u * 6 + i))
            k.sheet("rolled chart", roll, n, 5, s.paper((226, 206, 166)), M, (.6, L), .003)


def tall_ship():
    """Two masts, nine sails. Bow to +x, keel on a stand. About as long as an arm."""
    with prop("tall ship"):
        wd, dk, sail, rope = carved((138, 86, 58), "carved, ship", .5), carved((96, 58, 40), "carved, ship, dark", .5), s.cloth((232, 222, 198), 900, .2, "sailcloth"), s.plain((96, 70, 48), .9, "rigging"); n = 16 if k.LIGHT else 60; g = Bag(); L = .62
        def hull(u, v): x = -L / 2 + L * u; w = .078 * min(1, (1.02 - u) * 2.6) ** .62 * (.80 + .20 * min(1, u * 4)); z = .02 + .105 * v + .055 * (abs(2 * u - 1.02) ** 2.2) * v; return np.array((x + .055 * v * u ** 3 - .02 * v * (1 - u) ** 3, w * (v ** .42), z))
        for sg in (1, -1): P = np.array([[hull(u, v) * (1, sg, 1) for u in np.linspace(0, 1, n)] for v in np.linspace(.001, 1, max(6, n // 3))]); g.grid(P, P[..., [0, 2]], .4, flip=sg > 0)
        P = np.array([[hull(0, v) * (1, t, 1) for t in np.linspace(-1, 1, 7)] for v in np.linspace(.001, 1, 6)]); g.grid(P, P[..., [1, 2]], .4); g.done("hull", wd); g = Bag(); deck = np.array([[(*(hull(u, .84) * (1, t, 1))[:2], hull(u, .84)[2]) for t in np.linspace(-1, 1, 5)] for u in np.linspace(0, 1, n)]); g.grid(deck, deck[..., :2], .6, flip=True); g.done("deck", carved((164, 118, 82), "carved, deck", .5)); g = Bag()
        for sg in (1, -1): [k.pipe("", [hull(u, v) * (1, sg * 1.02, 1) for u in np.linspace(0, 1, 14)], t, None, bag=g, sides=8) for v, t in ((1., .0065), (.80, .004), (.55, .003))]
        hewn(g, (.10, .11, .035), T(-.24, 0, .152), .006, .001); hewn(g, (.07, .07, .025), T(.02, 0, .135), .005, .001); k.pipe("", [(.27, 0, .165), (.50, 0, .235)], .008, None, bag=g, curve=False, taper=.45); masts = ((-.13, .58), (.12, .66))
        for x, h in masts: k.pipe("", [(x, 0, .10), (x - .012, 0, .10 + h)], .0095, None, bag=g, curve=False, taper=.45); hewn(g, (.035, .045, .008), T(x - .006, 0, .10 + h * .55), .003, .0006)
        def square(x, z, w, h_):
            k.pipe("", [(x + .010, -w / 2 - .02, z), (x + .010, w / 2 + .02, z)], .0052, None, bag=g, curve=False); m = 6 if k.LIGHT else 22; k.sheet("sail", lambda u, v: (x + .014 + .055 * sin(pi * min(1, .12 + .80 * v)) * (1 - .55 * (2 * u - 1) ** 2), (u - .5) * w * (1 + .10 * v), z - v * h_ + .014 * v * cos(pi * (2 * u - 1) * .9)), m, m, sail, None, (w, h_), .0016)
        for (x, h), W_ in zip(masts, (.24, .27)): square(x, .10 + h * .54, W_ * 1.12, h * .30); square(x - .004, .10 + h * .78, W_ * .92, h * .20); square(x - .008, .10 + h * .95, W_ * .66, h * .145)
        def jib(a, b, c): a, b, c = (Vector(q) for q in (a, b, c)); m = 5 if k.LIGHT else 16; k.sheet("sail", lambda u, v: a.lerp(b.lerp(c, u), v) + Vector((0, .030 * sin(pi * u) * sin(pi * v), 0)), m, m, sail, None, (.2, .3), .0016)
        jib((.115, 0, .70), (.44, 0, .235), (.19, 0, .245)); jib((.120, 0, .56), (.34, 0, .205), (.17, 0, .205)); jib((-.150, 0, .56), (-.40, 0, .245), (-.16, 0, .205)); g.done("spars", dk); g = Bag(); z = lambda x: hull((x + L / 2) / L, 1)
        for x, h in masts:
            for sg in (1, -1):
                feet = [z(x + d) * (1, sg, 1) for d in (-.045, -.015, .015)]; top = np.array((x - .006, 0, .10 + h * .56)); [k.pipe("", [f, top], .0012, None, bag=g, curve=False, sides=5) for f in feet]
                for i in range(1, 9): t = i / 10; k.pipe("", [f + (top - f) * t for f in (feet[0], feet[2])], .0008, None, bag=g, curve=False, sides=4)
            k.pipe("", [(x - .012, 0, .10 + h), (.49 if x > 0 else .115, 0, .235 if x > 0 else .60)], .0011, None, bag=g, curve=False, sides=5); k.pipe("", [(x - .012, 0, .10 + h), (-.31, 0, .20)], .0011, None, bag=g, curve=False, sides=5)
        g.done("rigging", rope); k.sheet("pennant", lambda u, v: (.106 - .075 * u, .006 * sin(6 * u), .768 - .026 * v * (1 - u) - .013 * u), 12, 4, s.enamel((244, 148, 99), .1, "orange flag", 0.), None, (.1, .03), .0012); g = Bag(); hewn(g, (.34, .12, .020), T(0, 0, -.045), .007, .0015); [hewn(g, (.022, .085, .085), T(x, 0, -.002), .007, .0012, long=2) for x in (-.11, .11)]; g.done("stand", dk)


def lighthouse():
    """A lamp for beside the bed."""
    with prop("lighthouse"):
        red, wh, gy = s.plain((176, 42, 32), .62, "red clay"), s.plain((232, 224, 208), .66, "white clay"), s.plain((92, 88, 84), .7, "grey clay"); R_ = lambda z: .066 - .072 * z; zs = [0, .052, .104, .156, .208, .255]
        lathe("rock", [(0, 0), (.088, 0), (.092, .010), (.076, .024), (0, .026)], gy, None, .008); [lathe("band", [(R_(a) * .5, .02 + a), (R_(a) + .001 * (i % 2), .02 + a), (R_(b) + .001 * (i % 2), .02 + b), (R_(b) * .5, .02 + b)], red if i % 2 == 0 else wh, None, .003) for i, (a, b) in enumerate(zip(zs, zs[1:]))]
        lathe("balcony", [(0, .272), (.050, .272), (.066, .286), (.066, .293), (0, .293)], gy, None, .004); g = Bag(); [k.pipe("", [(.062 * cos(a), .062 * sin(a), .29), (.062 * cos(a), .062 * sin(a), .315)], .0022, None, bag=g, curve=False, sides=6) for a in np.linspace(0, 2 * pi, 15)[:-1]]; k.pipe("", [(.062 * cos(a), .062 * sin(a), .315) for a in np.linspace(0, 2 * pi, 40)], .003, None, bag=g, curve=False, sides=8); [k.pipe("", [(.036 * cos(a), .036 * sin(a), .29), (.036 * cos(a), .036 * sin(a), .350)], .003, None, bag=g, curve=False, sides=6) for a in np.linspace(0, 2 * pi, 9)[:-1]]; g.done("railing", gy)
        lathe("light room", [(.031, .293), (.031, .350)], frosted(), None, 0).visible_shadow = False; lathe("dome", [(.0, .346), (.044, .346), (.045, .353), (.034, .372), (.014, .386), (.010, .390), (.012, .397), (.007, .406), (0, .408)], red, None, .004); g = Bag(); hewn(g, (.026, .012, .038), T(0, -.063, .042), .006, .0008); [hewn(g, (.013, .010, .016), T(0, -R_(z) - .001, .02 + z), .003, .0004) for z in (.130, .185)]; g.done("door", clay((70, 48, 40))); k.lamp("lighthouse light", "POINT", T(0, 0, .32), 9, (1, .72, .42), .03, tag="evening night house")


def telescope():
    """The one that was built from the deck before the pub was: ../props/telescope.py. The browser gets a lighter one."""
    f = os.path.join(os.path.dirname(GRAVY), "../telescope/telescope.blend")
    if k.LIGHT or not os.path.exists(f): return telescope_light()
    with bpy.data.libraries.load(f, link=False) as (a, b): b.objects = a.objects
    with prop("telescope") as c: [c.objects.link(o) for o in b.objects if o and o.type in ("MESH", "EMPTY", "CURVE")]


def telescope_light():
    with prop("telescope"):
        br, wd = s.brass(.45, .5, .6), red_wood(); g = Bag(); hd = Vector((0, 0, 1.14))
        for i in range(3):
            a = .4 + i * 2 * pi / 3; d, e = Vector((cos(a), sin(a), 0)), Vector((-sin(a), cos(a), 0)); foot, knee = d * .40, hd.lerp(d * .40, .52); [hewn(g, (.020, .030, (knee - hd).length + .06), Matrix.Translation((hd + e * q * .034).lerp(knee + e * q * .026, .5)) @ (hd - knee).to_track_quat("Z", "Y").to_matrix().to_4x4(), .006, .0012, long=2) for q in (1, -1)]; hewn(g, (.034, .034, (foot - knee).length + .10), Matrix.Translation(knee.lerp(foot, .46)) @ (knee - foot).to_track_quat("Z", "Y").to_matrix().to_4x4(), .008, .0014, long=2); lathe("joint", [(0, -.046), (.017, -.046), (.017, .046), (0, .046)], br, Matrix.Translation(knee) @ e.to_track_quat("Z", "Y").to_matrix().to_4x4(), .003); pipe("brace", [knee.lerp(foot, .35), (0, 0, .47)], .006, br, curve=False); lathe("shoe", [(.010, 0), (.021, .03), (.023, .07), (0, .072)], br, Matrix.Translation(foot) @ (hd - foot).to_track_quat("Z", "Y").to_matrix().to_4x4(), .003)
        g.done("tripod", wd); lathe("brace ring", [(0, .455), (.024, .455), (.024, .485), (0, .485)], br, None, .003); lathe("head", [(0, 1.09), (.060, 1.09), (.064, 1.12), (.050, 1.16), (.024, 1.18), (.020, 1.21), (0, 1.21)], br, None, .006); Q = T(0, 0, 1.262) @ rot(-10) @ rot(-22, "X") @ rot(90, "X")
        tube = [(0, -.46), (.030, -.46), (.034, -.452), (.034, -.425), (.026, -.418), (.026, -.27)]
        for z0, z1, q in ((-.27, -.02, .034), (-.02, .26, .043), (.26, .55, .052)): tube += [(q + .007, z0), (q + .007, z0 + .028), (q, z0 + .032), (q, z1 - .028), (q + .005, z1 - .024), (q + .005, z1)]
        lathe("telescope", tube + [(.064, .55), (.066, .585), (.058, .588), (.056, .56), (0, .56)], br, Q, .003); [lathe("rivet", [(0, 0), (.0045, 0), (.003, .003), (0, .0035)], br, Q @ rot(i * 60) @ T(q, 0, z) @ rot(90, "Y"), .001, 8) for i in range(6) for q, z in ((.0408, -.256), (.0498, -.006), (.0588, .274))]; pipe("fork", [(-.048, 0, 1.20), (-.052, 0, 1.262), (-.040, 0, 1.262)], .010, br, rot(-10), curve=False); pipe("fork", [(.048, 0, 1.20), (.052, 0, 1.262), (.040, 0, 1.262)], .010, br, rot(-10), curve=False)


def laptop():
    with prop("laptop"):                                                     # hinge at the back, y = 0, screen towards -y
        al, bk = s.metal((186, 188, 192), .36, "aluminium"), s.plastic((26, 26, 28)); box("laptop", (.34, .235, .014), al, T(0, -.118, .009), .007, 3); g = Bag(); [g.box((.0185, .0165, .003), T(-.143 + j * .0220 + .004 * (i % 2), -.040 - i * .0205, .0172), .002, 1) for i in range(5) for j in range(14 if i else 14)]; g.box((.12, .0165, .003), T(0, -.142, .0172), .002, 1, long=0); g.done("keys", bk); box("pad", (.10, .062, .001), s.metal((168, 170, 176), .28, "pad"), T(0, -.192, .0164), .0004); S = T(0, .002, .014) @ rot(-18, "X"); box("laptop lid", (.34, .009, .228), al, S @ T(0, 0, .114), .004, 2); box("bezel", (.332, .001, .220), bk, S @ T(0, -.0049, .114), .0004); k.picture("laptop screen", .312, .196, s.shown("screen-code.png", 1.3), S @ T(0, -.0058, .116)); k.letters("lid mark", "r/", .05, s.plain((168, 59, 21), .4, "lid mark"), S @ T(0, .0048, .12) @ rot(180), "PlayfairDisplaySC-Black", .0004, 0)


def build(): crates(); lantern(); wheel(); barrel("barrel", .25, .86); barrel("cask", .20, .60, 1.2, 14); barrel("firkin", .155, .44, 1.2, 13); barrel("chart barrel", .20, .52, 1.17, 14, 5); tall_ship(); lighthouse(); telescope(); laptop()


# ---- the one who is finished ----

PRESSED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gravy-underside.npz")


def underside(c, size=.80, up=.115, fine=.008, half=.80):
    """How high the lowest point of him is over every spot of his bed, in the bed's own metres. His cushion is pressed by this (bar.gravy). Written down, because the light house is built without him."""
    n = int(2 * half / fine); low = np.full(n * n, 9., np.float32)
    for o in c.all_objects:
        if o.type != "MESH": continue
        P = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", P); m = np.array(o.matrix_basis); P = (P.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]) * size; P = P[P[:, 2] < .25]; i = np.floor((P[:, :2] + half) / fine).astype(int); ok = ((i >= 0) & (i < n)).all(1); np.minimum.at(low, i[ok, 0] * n + i[ok, 1], P[ok, 2] + up)
    low = np.round(low.reshape(n, n), 4)
    if not os.path.exists(PRESSED) or not np.array_equal(np.load(PRESSED)["low"], low): np.savez_compressed(PRESSED, low=low, half=half)


def cushion(rest, touch=.185):
    """A pillow that somebody lies on: rest(x, y) is how it lies without him. Under him it meets him, as far up as it can reach; round him it stays plump. Gives a function of the height."""
    if not os.path.exists(PRESSED): return rest
    d = np.load(PRESSED); low, half = d["low"].astype(float), float(d["half"]); n = len(low); fine = 2 * half / n; a = (np.arange(n) + .5) * fine - half
    def least(F, by):
        for _ in range(by): Q = np.pad(F, 1, mode="edge"); F = np.min([Q[1 + i:n + 1 + i, 1 + j:n + 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)], axis=0)
        return F
    def soft(F, by): w = np.exp(-.5 * (np.arange(-12, 13) * fine / by) ** 2); w /= w.sum(); F = np.pad(F, 12, mode="edge"); F = np.apply_along_axis(np.convolve, 0, F, w, "valid"); return np.apply_along_axis(np.convolve, 1, F, w, "valid")
    low = least(low, 1); R_ = np.array([[rest(x, y) for y in a] for x in a]); him = low < 8; F = np.minimum(soft(np.where(him, np.minimum(low, touch), R_), .016), least(np.where(him, low, 9.), 1) + .004)
    def high(x, y):
        u, v = min(n - 1.001, max(0, (x + half) / fine - .5)), min(n - 1.001, max(0, (y + half) / fine - .5)); i, j = int(u), int(v); u, v = u - i, v - j; return float(F[i, j] * (1 - u) * (1 - v) + F[i + 1, j] * u * (1 - v) + F[i, j + 1] * (1 - u) * v + F[i + 1, j + 1] * u * v)
    return high


def guest(bed=(.82, 6.42), turn=-8, size=.80):
    """Gravy as he is: the clay model with all its strands, taken from his own file, untouched, asleep in his basket. A collection of his own, so that a frame can do without him."""
    if not os.path.exists(GRAVY): print("PUB: no models/gravy/gravy-lying.blend here, his bed stays empty (scripts/gravy/make.sh actor lying)"); return
    with bpy.data.libraries.load(GRAVY, link=False) as (a, b): b.collections = [c for c in a.collections if c == "Gravy"]; b.objects = [] if b.collections else a.objects
    c = b.collections[0] if b.collections else bpy.data.collections.new("Gravy")
    if not b.collections: [c.objects.link(o) for o in b.objects]
    underside(c, size); k.room("Gravy, asleep"); o = bpy.data.objects.new("Gravy, asleep", None); o.instance_type = "COLLECTION"; o.instance_collection = c; k.link(o); o.matrix_world = T(bed[0], bed[1], .115) @ rot(turn) @ Matrix.Scale(size, 4)


def his_light(bed=(.82, 6.42)):
    """The lamps of the pub would turn Gravy orange. So he has two small ones of his own, one behind him and one from the side of the fire, low enough that every strand throws its little shadow, and of the fire only a fifth: he stays the brown he was approved in."""
    c = bpy.data.collections.get("Gravy, asleep")
    if not c or not c.objects: return
    k.room("Gravy, asleep"); his = [k.lamp("Gravy's own light", "AREA", k.aim(at, (.90, 6.42, .36)), power, (.90, .95, 1.), size, tag="evening house night") for at, power, size in (((1.25, 7.15, 1.60), 9.5, .26), ((.20, 5.62, 1.55), 7., .18))]; him, rest = bpy.data.collections.new("lit by Gravy's own light"), bpy.data.collections.new("everything but Gravy")
    for o in [*c.objects, *bpy.data.collections["Gravy"].all_objects]:
        if o.type != "LIGHT": [q.objects.link(o) for q in (him, rest) if o.name not in q.objects]
    for q in rest.collection_objects: q.light_linking.link_state = "EXCLUDE"
    for o in his: o.light_linking.receiver_collection = him
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o not in his and "evening" in o.get("when", "") and not o.name.startswith("fire"): o.light_linking.receiver_collection = rest
    fire = bpy.data.objects.get("fire light")
    if fire: other = bpy.data.objects.new("fire light, not on him", fire.data.copy()); other.data.energy *= .78; fire.data.energy *= .22; other.matrix_world = fire.matrix_world; other["when"] = fire["when"]; fire.users_collection[0].objects.link(other); other.light_linking.receiver_collection = rest
