# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Things from the model maker's own desk. Somebody who builds a pub out of what lies about, and who works with computers, would not carve a radiator: there is a heat sink in the drawer. So here and there a thing of the house is another thing, used as it is: a floppy disk as a beer mat, a key from a keyboard as a footstool, a reel of thread with a button on it as a bar stool, lollipop sticks as the front of the bar, slices of a branch as table tops, a glowing wire along the ribs of the cellar, a record as the stage where the robot is built, thimbles and a table tennis ball as lamps, matchboxes as a chest of drawers, pencils as the legs of a desk.

Each one replaces something that was there; none is added. It has to do its work first and be funny second: one sits on it, a glass stands on it, a towel dries over it.
"""
import math
from math import cos, sin, pi
import numpy as np
from mathutils import Vector
import kit as k, stuff as s
from kit import T, rot, Bag, box, lathe, pipe, prop

RUST, TEAL, MUSTARD, CREAM = (168, 59, 21), (44, 104, 104), (198, 146, 52), (222, 212, 188)


def heat_sink():
    """A radiator: the cooler of an old server, stood on its edge. The same place on the wall as the cast-iron one it replaces, the same two valves."""
    with prop("radiator"):
        al, br, co = s.steel(.2), s.brass(.5), s.copper(.5); g = Bag(); W, n = .70, 12 if k.SIMPLE else 26
        g.plain((W, .026, .58), T(0, -.050, .37), .004, 1, None, 0, None, (0, 0))
        for i in range(n):                                                   # thin fins, here and there one was bent in the drawer
            x = -W / 2 + .006 + (W - .012) * i / (n - 1); lean = k.R.uniform(-1.4, 1.4) * (3 if k.R.random() < .12 else 1); g.plain((.0055, .125, .575), T(x, -.125, .37) @ rot(lean), .0014, 1, None, 0, None, (0, 0))
        for x in (-W / 2 + .05, W / 2 - .05): g.plain((.040, .13, .085), T(x, -.115, .042), .006, 1, None, 0, None, (0, 0))
        g.done("heat sink", al)
        for z in (.20, .54): pipe("heat pipe", [(-W / 2 - .012, -.125, z), (W / 2 + .012, -.125, z)], .010, co, curve=False)      # the copper pipes that carry the heat, as in the real ones
        x = W / 2; lathe("valve", [(0, 0), (.014, 0), (.014, .05), (.022, .055), (.022, .095), (.012, .105), (0, .105)], br, T(x + .035, -.125, .12), .003); pipe("pipe", [(x + .035, -.125, -.03), (x + .035, -.125, .13)], .008, co, curve=False); pipe("pipe", [(x - .005, -.125, .200), (x + .035, -.125, .200)], .010, br, curve=False); pipe("pipe", [(-x - .035, -.125, -.03), (-x - .035, -.125, .195), (-x + .005, -.125, .200)], .008, co, curve=False)


def floppies():
    """Beer mats. Somebody in this house had a box of them left."""
    for i, (name, c) in enumerate((("beer mat", (34, 36, 42)), ("beer mat, blue", (44, 74, 112)), ("beer mat, red", (150, 52, 34)), ("beer mat, grey", (176, 170, 156)))):
        with prop(name):
            w = .092; g = Bag(); g.plain((w, .094, .0030), T(0, 0, .0015), .0008, 1, None, 0, None, (0, 0)); g.done("floppy disk", s.plastic(c))
            k.picture("floppy label", .072, .050, s.shown(f"floppy-{i}.png"), T(0, -.019, .00315) @ rot(-90, "X")); g = Bag(); g.plain((.050, .030, .0036), T(.006, .0318, .0016), .0005, 1, None, 0, None, (0, 0)); g.done("floppy shutter", s.steel(.2)); g = Bag(); g.plain((.011, .021, .0002), T(.016, .0322, .0035), 0, 1, None, 0, None, (0, 0)); g.done("floppy window", s.plain((20, 20, 22), .7, "holes"))


def cap(name, word, colour, ink, W=.40, H=.33, size=.150):
    """A key from an old keyboard: wide at the foot, narrow and hollowed on top, its word moulded into it. Big enough to put one's feet on."""
    with prop(name):
        m = 28 if k.LIGHT else 128; a = np.linspace(0, 2 * pi, m + 1); e = 2 / 7.; sg = lambda q: np.sign(q) * np.abs(q) ** e; C, D = sg(np.cos(a)), sg(np.sin(a)); line = [(1., 0.), (1., .03), (.965, .30), (.86, .62), (.755, .90), (.735, .965), (.700, 1.)]; line = line if k.LIGHT else k.smooth(line, 6); g = Bag()
        side = np.array([np.stack([C * W / 2 * q, D * W / 2 * q + .018 * (1 - q) * 2, np.full(m + 1, H * z)], -1) for q, z in line]); g.grid(side, np.stack(np.broadcast_arrays(a[None] * W / 2, np.array([z for _, z in line])[:, None] * H), -1), .5, close=True)
        t = np.linspace(1, 0, 3 if k.SIMPLE else 5 if k.LIGHT else 22); mid = side[-1].mean(0); top = np.array([mid + (side[-1] - mid) * q - np.array((0, 0, 1)) * (.016 * (1 - q ** 2.4)) for q in t]); g.grid(top, top[..., :2], .5, close=True); g.done("key cap", s.plain(colour, .195, "key cap"))
        k.letters("key word", word, size, s.plain(ink, .195, "key cap"), T(-.012, float(mid[1]) + .018, H - .0135) @ rot(-90, "X"), "OldStandard-Bold", .008, .001)


def button(r, z, mat, holes=4):
    """A coat button: a rim, a hollow, four holes."""
    n, m = (7, 20) if k.LIGHT else (70, 160); t, a = np.linspace(1, 0, n), np.linspace(0, 2 * pi, m + 1); Tt, A = np.meshgrid(t, a, indexing="ij"); X, Y = r * .965 * Tt * np.cos(A), r * .965 * Tt * np.sin(A); Z = z + .006 * np.exp(-((Tt - .86) / .10) ** 2) - .010 * np.clip((.74 - Tt) / .12, 0, 1)
    if not k.LIGHT:
        for i in range(holes): h = pi / 4 + i * 2 * pi / holes; d = np.hypot(X - r * .25 * cos(h), Y - r * .25 * sin(h)); Z = Z - .030 / (1 + np.exp((d - r * .105) / .0016)) + .0022 * np.exp(-((d - r * .135) / .006) ** 2)
    g = Bag(); g.grid(np.stack([X, Y, Z], -1), np.stack([X, Y], -1), .5, close=True); lathe("", [(0, z - .034), (r * .90, z - .034), (r * .985, z - .024), (r, z - .010), (r * .965, z)], None, None, .002, bag=g); return g.done("coat button", mat)


def reels():
    """Bar stools: a wooden reel of sewing thread, and a button to sit on. The thread is wound, turn beside turn, and not all of it lies straight."""
    for name, c, b in (("bar stool, reel", RUST, CREAM), ("bar stool, reel, teal", TEAL, (150, 52, 34)), ("bar stool, reel, mustard", MUSTARD, (52, 74, 70))):
        with prop(name):
            wd, H = s.pine(), .755; g = Bag(); lathe("", [(0, 0), (.186, 0), (.190, .010), (.186, .030), (.120, .062), (.070, .074), (0, .074)], None, None, .004, bag=g); lathe("", [(0, H - .125), (.066, H - .125), (.110, H - .112), (.158, H - .082), (.163, H - .064), (.158, H - .050), (0, H - .050)], None, None, .004, bag=g); lathe("", [(.064, .07), (.064, H - .12)], None, None, 0, bag=g); g.done("reel", wd)
            z0, z1 = .078, H - .128; r = .0105; turns = int((z1 - z0) / (2 * r * .93)); full = lambda z: .108 + .014 * sin(pi * (z - z0) / (z1 - z0)) + .004 * sin(21 * z + len(name))
            if k.LIGHT: n = 5 if k.SIMPLE else 15; lathe("thread", [(full(z) + (0 if k.SIMPLE else .006 * (i % 2)), z) for i, z in enumerate(np.linspace(z0, z1, n))], s.cloth(c, 300, .4, "thread"), None, 0)
            else:
                q = np.linspace(0, 1, turns * 30); zz = z0 + (z1 - z0) * q; wob = .0022 * np.sin(q * turns * 2 * pi * .21) + .0016 * np.sin(q * 37); k.rope("thread", [((full(z) + .0035 * sin(.9 * i)) * cos(2 * pi * turns * v), (full(z) + .0035 * sin(.9 * i)) * sin(2 * pi * turns * v), z + w) for i, (v, z, w) in enumerate(zip(q, zz, wob))], r, None, False, len(q), s.cloth(c, 300, .5, "thread"), False, 3)
                pipe("thread end", [(full(z0 + .05) * cos(1.), full(z0 + .05) * sin(1.), z0 + .05), (.165 * cos(1.1), .165 * sin(1.1), .068), (.215 * cos(1.2), .215 * sin(1.2), .006), (.27 * cos(1.45), .27 * sin(1.45), .005)], .0045, s.cloth(c, 300, .5, "thread"))
            button(.176, H, s.plastic(b))


STAINS = ((176, 136, 92), (146, 100, 62), (122, 84, 54), (104, 72, 48), (84, 58, 42), (66, 48, 38))


def stains(): return [s.stick(c) for c in STAINS]


def sticks(g, place, x0, x1, z0, z1):
    """A panel of lollipop sticks side by side. At the size of the set, a sixth, a real one is as wide as a board of an old bar. Each was in another pot of stain. place(along, out, up) puts a point on the wall."""
    r = np.random.default_rng(int(abs(x0 * 977 + x1 * 131) * 10) + 5); n = max(2, round((x1 - x0) / .060)); w = (x1 - x0) / n; edge = lambda q: np.sqrt(np.clip(1 - (1 - np.clip(q, 0, 1)) ** 2, 0, 1)); q = np.linspace(0, pi / 2, 3 if k.LIGHT else 12)
    u = np.array([-1, -.86, .86, 1.]) if k.LIGHT else np.array([-1, -.985, -.95, -.90, -.82, -.6, -.3, 0, .3, .6, .82, .90, .95, .985, 1.])
    for i in range(n):
        off_ = r.random() < .15; hw = w / 2 - r.uniform(.0010, .0030) - .0036 * off_; c, lean = x0 + (i + .5) * w + r.uniform(-.0012, .0012), r.choice((-1, 1)) * r.uniform(.007, .011) if off_ else r.uniform(-.0045, .0045); lo, hi = z0 + r.uniform(.001, .012), z1 - r.uniform(.001, .016); d = hw * (1 - np.cos(q)); z = np.r_[lo + d, [] if k.LIGHT else np.linspace(lo + hw * 1.3, hi - hw * 1.3, 12), (hi - d)[::-1]]
        far = np.minimum(z - lo, hi - z); wide = hw * np.sqrt(np.clip(1 - (1 - np.clip(far / hw, 0, 1)) ** 2, 1e-6, 1)); thick = .0095 * r.uniform(.65, 1.75); up = np.minimum(edge((1 - np.abs(u))[None] * wide[:, None] / .0040), edge(far / .0040)[:, None]); t = (z - lo) / (hi - lo); bow = r.uniform(-.0018, .0030) * np.sin(pi * t)
        X = c + lean * (t - .5)[:, None] + u[None] * wide[:, None]; Z = np.broadcast_to(z[:, None], X.shape); off = r.random(2) * 9
        g.grid(place(X, .0085 + up * (thick + bow[:, None]), Z), np.stack([Z + off[0], X + off[1]], -1), float(r.random()), 1 + int(r.choice(6, p=(.06, .17, .27, .25, .15, .10))), flip=True)
        if not k.LIGHT:                                                      # a pin at either end
            for zz in (lo + hw * .9, hi - hw * .9):
                a, mid = np.linspace(0, 2 * pi, 13), c + lean * ((zz - lo) / (hi - lo) - .5); o, h = np.array([(.0050, -.001), (.0046, .0009), (.0026, .0017), (.0001, .0019)]).T[:, :, None]; g.grid(place(mid + o * np.cos(a), .0085 + thick + h + 0 * a, zz + o * np.sin(a)), np.stack([o * np.cos(a), o * np.sin(a)], -1), .5, 7, close=True, flip=True)


def bark_(r, a, zz, H, R0):
    """Plates of bark, each of its own width and height, with deep splits between them that do not run quite straight."""
    at = []; v = 0.
    while v < 2 * pi * R0 - .012: at.append(v); v += r.uniform(.016, .058)
    at = np.array([*at, 2 * pi * R0]); s_ = a[None] * R0 + .0060 * np.sin(zz / H * 3.1 + 5 * a[None]) + .0018 * np.sin(zz / H * 9 + 23 * a[None]); i = np.clip(np.searchsorted(at, s_, "right") - 1, 0, len(at) - 2); d = np.minimum(s_ - at[i], at[i + 1] - s_); tall = r.uniform(-.0012, .0050, len(at))[i]
    out = tall * np.clip(d / .004, 0, 1) - .0085 * np.exp(-(d / .0022) ** 2) + .0009 * np.sin(140 * a[None] + 210 * zz) + .0006 * np.sin(330 * a[None] - 90 * zz); out[:, -1] = out[:, 0]; return out


def kneaded(was, size, deep, seed=1):
    """Whatever was made since was = set(k._here[0].objects) has been between two fingers: soft flats and dents about size wide, deep at most. Film house only."""
    if k.LIGHT: return
    r = np.random.default_rng(seed); K = r.normal(size=(7, 3)); K = K / np.linalg.norm(K, axis=1)[:, None] * (2 * pi / size * r.uniform(.45, 1.1, 7))[:, None]; ph = r.uniform(0, 2 * pi, 7)
    for o in set(k._here[0].objects) - was:
        if o.type != "MESH" or not len(o.data.vertices): continue
        me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); n = np.empty(len(v) * 3, np.float32); me.vertex_normals.foreach_get("vector", n); A = np.array(o.matrix_basis); w = v @ A[:3, :3].T + A[:3, 3]
        q = np.sin(w @ K.T + ph); h = q[:, :4].sum(1) / 2.2 + .5 * q[:, 4] * q[:, 5]; d = deep * (.32 * h - np.clip(h - .35, 0, 1.1)); scale = np.linalg.norm(A[:3, :3], axis=0).mean(); v = v + n.reshape(-1, 3) * (d / scale)[:, None]; me.vertices.foreach_set("co", v.astype(np.float32).ravel())
        if me.has_custom_normals: me.normals_split_custom_set([(0, 0, 0)] * len(me.loops))
        me.update()


def slice_(name, R0, z0, z1, seed):
    """A table top: one slice of a branch, with its rings, the crack every slice gets when it dries, and the bark left on."""
    r = np.random.default_rng(seed); m, n = (48, 9) if k.LIGHT else (1080, 200); a = np.linspace(0, 2 * pi, m + 1); h = r.uniform(0, 2 * pi, 9); out = R0 * (.965 + .020 * np.sin(2 * a + h[0]) + .012 * np.sin(3 * a + h[1]) + .006 * np.sin(5 * a + h[2])); H = z1 - z0
    Tt, A = np.meshgrid(np.linspace(.003, 1, n), a, indexing="ij"); mid = np.array((cos(h[3]), sin(h[3]))) * .045; X, Y = mid[0] * (1 - Tt) + out * Tt * np.cos(A), mid[1] * (1 - Tt) + out * Tt * np.sin(A)
    age = Tt ** .88 * 23 + .55 * Tt * np.sin(3 * A + np.round(h[4])) + .30 * Tt * np.sin(7 * A + h[5] + 2 * Tt) + .12 * np.sin(17 * A + h[6]) * Tt; cut = np.zeros_like(X)
    for w0, start, turn in ((.0062, .05, h[7]), (.0030, .62, h[7] + 2.1), (.0026, .70, h[7] + 3.9), (.0022, .78, h[7] + 5.1)):
        d = np.abs((A - turn - .10 * np.sin(7 * Tt + turn) + pi) % (2 * pi) - pi) * Tt * R0; s_ = np.clip((Tt - start) / (1 - start), 0, 1); cut = np.maximum(cut, np.exp(-(d / (.0004 + w0 * s_ ** 1.2)) ** 2) * (Tt > start))
    age = age + .34 * np.sin(age * 1.7 + h[5]) + .22 * np.sin(age * .77 + h[6]); line = np.exp(-((age % 1 - .80) / .10) ** 2); Z = z1 - .00055 * line - .00035 * (1 + np.sin(310 * (X * cos(h[8]) + Y * sin(h[8])))) - .012 * cut - .0035 * np.exp(-(1 - Tt) * R0 / .004); g = Bag(); g.grid(np.stack([X, Y, Z], -1), np.stack([age / 40, A * .4], -1), float(r.random()), 0, flip=True, close=True, **({} if k.LIGHT else dict(cut=np.stack([cut, 0 * cut, 0 * cut], -1))))
    e = np.array([(-.10, 0., 0.), (-.004, 0., 0.), (.006, .10, 0.), (.0105, .30, 0.), (.0110, .56, 0.), (.0092, .76, 0.), (.0050, .87, 0.), (0., .905, 0.)]); e = e if k.LIGHT else k.smooth(list(e), 5); o, zz = e[:, :1], z0 + e[:, 1:2] * H
    rough = 0 if k.LIGHT else bark_(r, a, zz, H, R0) * np.clip(o / .006, 0, 1); q = out + o + rough
    g.grid(np.stack([q * np.cos(a), q * np.sin(a), np.broadcast_to(zz, q.shape)], -1), np.stack(np.broadcast_arrays(a[None] * R0, zz), -1), .5, 1, close=True); return g.done(name, [s.branch(), s.bark(2)])


def matchboxes(M, cols, rows, w, d, h, out=()):
    """A chest of drawers: matchboxes glued together and painted white, split pins for knobs, the striking strip still on the sides. Every child has made one. Back at y = 0, front to -y. out: which ones are not quite shut, and by how much."""
    r = np.random.default_rng(int(w * 1000)); card, strike, pin = s.brushed(), s.plain((98, 54, 44), .95, "striking strip"), s.brass(.3); bw, bh, t = w / cols, (h - .014) / rows, .011; sl, tr, st, kn = Bag(), Bag(hand=True), Bag(), Bag()
    def round_(A, B, rr, n):                                                 # round the outside of a box, n points a corner
        q = np.linspace(0, pi / 2, n); c = [(sx * (A - rr) + rr * np.cos(q + o), sy * (B - rr) + rr * np.sin(q + o)) for sx, sy, o in ((1, 1, 0), (-1, 1, pi / 2), (-1, -1, pi), (1, -1, 3 * pi / 2))]; X, Z = [], []
        for i in range(4): (x, z), (x1, z1) = c[i], c[(i + 1) % 4]; m = np.linspace(0, 1, 14)[1:-1]; X += [x, x[-1] + (x1[0] - x[-1]) * m]; Z += [z, z[-1] + (z1[0] - z[-1]) * m]
        X, Z = np.concatenate(X), np.concatenate(Z); return np.r_[X, X[0]], np.r_[Z, Z[0]]
    for i in range(cols):
        for j in range(rows):
            o = dict(out).get((i, j), 0.) + r.uniform(0, .006); P = M @ T(-w / 2 + (i + .5) * bw + r.uniform(-.0022, .0022), -d / 2 + r.uniform(-.005, .004), (j + .5) * bh) @ rot(r.uniform(-.5, .5)); A, B = bw / 2 - .0012, bh / 2 - .0012; m = np.array(P)
            if k.LIGHT:
                for a in (1, -1): sl.box((t, d, 2 * B), P @ T(a * (A - t / 2), 0, 0), .003, 1, long=1); sl.box((2 * A, d, t), P @ T(0, 0, a * (B - t / 2)), .003, 1, long=1)
            else:                                                            # the sleeve: folded card, a little swollen, its rim cut by eye
                X, Z = round_(A, B, .006, 5); ph = r.uniform(0, 6, 4); own = np.linspace(0, 2 * pi, len(X)); rim = .0016 * np.sin(3 * own + ph[0]) + .0009 * np.sin(11 * own + ph[1]); long = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Z)))]; lines = []
                for y, inn, rim_ in [(d / 2, 0, 0), *[(y, 0, 0) for y in np.linspace(d / 2 - .01, -d / 2 + .02, 9)], (-d / 2 + .004, 0, .6), (-d / 2 + .0012, .0012, 1), (-d / 2, .0035, 1), (-d / 2, t - .0035, 1), (-d / 2 + .0012, t - .0012, 1), (-d / 2 + .004, t, .6), (-d / 2 + .12, t, 0), (d / 2 - .03, t, 0)]:
                    fat = .0026 * math.cos(pi * y / d) * (inn < t / 2); X1, Z1 = X * (1 - inn / A), Z * (1 - inn / B); lines.append(np.stack([X1 + fat * np.sign(X1) * np.cos(pi / 2 * np.clip(Z1 / B, -1, 1)) * (np.abs(X1) > A * .96), y + rim * rim_, Z1 + fat * np.sign(Z1) * np.cos(pi / 2 * np.clip(X1 / A, -1, 1)) * (np.abs(Z1) > B * .96)], -1))
                L = np.array(lines); uv = np.stack([L[..., 1] + 3 * r.random(), np.broadcast_to(long, L.shape[:2]) + 3 * r.random()], -1); sl.grid(L @ m[:3, :3].T + m[:3, 3], uv, float(r.random()), close=True)
            Q = P @ T(0, -d / 2 + .0105 - o, 0) @ rot(r.uniform(-.7, .7), "Y"); tr.box((2 * (A - t) - .006, .017, 2 * (B - t) - .007), Q, .004, 2, long=0); lathe("", [(0, 0), (.0165, 0), (.0175, .002), (.0135, .0075), (.006, .0100), (0, .0104)], None, Q @ T(r.uniform(-.004, .004), -.0085, r.uniform(-.004, .004)) @ rot(90, "X"), .0008, 8 if k.LIGHT else 28, kn)
            if o > .02: [tr.box((.010, o + .03, 2 * (B - t) - .030), Q @ T(a * (A - t - .010), (o + .03) / 2, -.010), .002, 1, long=1) for a in (1, -1)]; tr.box((2 * (A - t) - .03, o + .03, .007), Q @ T(0, (o + .03) / 2, -(B - t) + .010), .001, 1)
            for a in (1, -1):
                if (i == 0 and a < 0) or (i == cols - 1 and a > 0): st.plain((.0022, d * .84, bh * .56), P @ T(a * (A + .0024), 0, 0), .0006, 1, None, 0, 1, (0, 0))
    tr.box((w + .012, d + .014, .0145), M @ T(0, -d / 2, h - .0072), .004, 2, long=0); sl.done("matchboxes", card); tr.done("white drawers", card); st.done("striking strip", strike); kn.done("split pins", pin)


def pencils(M, spots, H):
    """Table legs: pencils in white lacquer, sharpened, standing on their points."""
    pa, wo, le = Bag(), Bag(), Bag(); R_ = .027; n = 12 if k.LIGHT else 96; a = np.linspace(0, 2 * pi, n + 1); hexa = R_ * cos(pi / 6) / np.cos(a % (pi / 3) - pi / 6); hexa = np.minimum(hexa, R_ * .975); tip, up = .0035, (R_ - .0035) / .125; cone = lambda z: tip + up * z; zc = (hexa - tip) / up - .0015 * (1 + np.sin(3 * a + 1)) * (not k.LIGHT); r = np.random.default_rng(8)
    for x, y in spots:
        P = M @ T(x, y, 0) @ rot(r.uniform(0, 360)) @ rot(r.uniform(-1.1, 1.1), "X"); m = np.array(P); put = lambda q, z: np.stack([q * np.cos(a), q * np.sin(a), np.broadcast_to(z, np.broadcast_shapes(np.shape(z), a.shape))], -1) @ m[:3, :3].T + m[:3, 3]; t = np.linspace(0, 1, 2 if k.LIGHT else 30)[:, None]
        Z = np.concatenate([zc[None], zc + .0008 * np.ones_like(zc)[None], zc + .0008 + (H - zc - .0008) * t[1:]]); Q = np.concatenate([hexa[None] - .0008, np.broadcast_to(hexa, (len(Z) - 1, n + 1))]); pa.grid(put(Q, Z), np.stack(np.broadcast_arrays(Z, a[None] * R_), -1), float(r.random()), close=True)
        zl = .024 + .0016 * np.sin(3 * a + r.uniform(0, 6)); Z = zl + (zc - zl) * np.linspace(0, 1, 3 if k.LIGHT else 24)[:, None]; wo.grid(put(cone(Z) - (0 if k.LIGHT else .0006 * np.abs(np.sin(Z * 260 + 2 * a))), Z), np.stack(np.broadcast_arrays(Z, a[None] * R_), -1), float(r.random()), close=True); Z = np.array([0, .0004, .0016, 1.])[:, None] * np.array([1, 1, 1, 0])[:, None] + np.array([0, 0, 0, 1.])[:, None] * zl; le.grid(put(np.concatenate([np.array([.0001, .0022, .0036])[:, None] * np.ones(n + 1), cone(zl)[None]]), Z), np.stack(np.broadcast_arrays(Z, a[None] * R_), -1), .5, close=True)
    pa.done("pencils", s.plain((236, 233, 226), .30, "pencil lacquer")); wo.done("pencils, sharpened", s.wood((214, 172, 124), (150, 104, 64), .05, 0., "pencil wood", 2.)); le.done("pencils, lead", s.plain((46, 46, 50), .42, "graphite", .25))


def coil(M, r, thick=.0165):
    """A round rug: one long cotton rope wound round itself and sewn."""
    n = int((r - .02) / (2 * thick * .93)); q = np.linspace(.030, 1, n * (16 if k.LIGHT else 90)); a = 2 * pi * n * q; far = r * q * (1 + .006 * np.sin(3 * a + 1) + .004 * np.sin(7 * a)) ; wool = s.cloth((222, 216, 200), 260, .3, "cotton rope"); blue = s.cloth((92, 112, 124), 260, .3, "cotton rope, blue")
    if k.LIGHT:                                                             # rings in the place of the spiral, and the blue ones blue
        rings = 2 if k.SIMPLE else 1; p_ = r / n
        for m, i0, i1 in ((wool, 0, round(n * .80)), (blue, round(n * .80), round(n * .90)), (wool, round(n * .90), n)):
            line = [(i0 * p_, .010 if i0 else .024)] + [q_ for i in range(i0, i1) for q_ in (((i + .5) * p_, .030), ((i + 1) * p_, .018))] if rings == 1 else [(i0 * p_, .026), (i1 * p_, .026)]
            lathe("rope rug", line + ([(r, .012), (r - .01, 0)] if i1 == n else []), m, M, 0, 16 if k.SIMPLE else 44)
        return
    for m, a0, a1 in ((wool, 0., .80), (blue, .80, .90), (wool, .90, 1.01)): i = (q >= a0 * .999) & (q <= a1 + .0005); k.rope("rope rug", np.stack([far * np.cos(a), far * np.sin(a), thick + .0012 * np.sin(5 * a)], -1)[i], thick, M, False, 6, m)
    k.ball("rope rug", .019, wool, M @ T(0, 0, .016), (1, 1, .9), seg=16)      # the knot it starts from


_wire = []


def cold_wire(P):
    """A thin glowing wire along a rib of the vault, the kind one buys by the metre for costumes: tacked up every hand's breadth, hanging a little in between, a plug at either end."""
    P = np.asarray(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; r = np.random.default_rng(int(abs(P.sum()) * 1000)); at = lambda v: np.stack([np.interp(v, L, P[:, i]) for i in range(3)], -1); n = max(3, round(L[-1] / .30)); tacks = np.linspace(.03, L[-1] - .03, n + 1) + np.r_[0, r.uniform(-.035, .035, n - 1), 0]; v = np.linspace(0, L[-1], 24 if k.LIGHT else int(L[-1] / .012)); i = np.clip(np.searchsorted(tacks, v) - 1, 0, n - 1); u = np.clip((v - tacks[i]) / (tacks[i + 1] - tacks[i]), 0, 1); deep = r.uniform(.006, .020, n)[i]; C = at(v); C[:, 2] -= 4 * u * (1 - u) * deep; side = np.cross(P[-1] - P[0], (0, 0, 1.)); side /= np.linalg.norm(side); C += side * (r.uniform(-.010, .010, n)[i] * np.sin(pi * u))[:, None]
    if not _wire: _wire.extend((Bag(), Bag(), Bag()))
    pipe("", C, .0062, None, bag=_wire[0], curve=False, sides=5 if k.LIGHT else 10)
    for t in tacks: d = at(min(L[-1], t + .01)) - at(max(0, t - .01)); M = T(*map(float, at(t))) @ Vector(d).to_track_quat("Y", "Z").to_matrix().to_4x4(); _wire[1].plain((.030, .013, .0050), M @ T(0, 0, -.0060), .0012, 1, None, 0, None, (0, 0)); _wire[1].plain((.0045, .013, .016), M @ T(.0125, 0, .001), .001, 1, None, 0, None, (0, 0)); k.LIGHT or lathe("", [(0, 0), (.0035, 0), (.0030, .0018), (0, .0022)], None, M @ T(.009, 0, -.0083) @ rot(180, "X"), .0004, 10, _wire[2])
    for t, w in ((0, 1), (L[-1], -1)): d = at(abs(t - .02)) - at(t); M = T(*map(float, at(t))) @ Vector(d).to_track_quat("Y", "Z").to_matrix().to_4x4(); _wire[1].plain((.020, .052, .017), M @ T(0, -.010, 0), .004, 2, None, 0, None, (0, 0))


def hang_it():
    for g, n, m in zip(_wire, ("cold wire", "clips", "tacks"), (s.glow((84, 178, 255), 3.4, "cold wire light"), s.plastic((34, 36, 40)), s.brass(.3))): g.done(n, m)
    _wire.clear()


def tartan(i, j):
    """Which yarn a stitch is made of: 0 the ground, 1 the second colour, 2 the thin light line. Where one band crosses nothing, the two yarns take turns, as in a woven tartan."""
    if i % 12 == 9 or j % 16 == 12: return 2
    a, b = i % 12 in (2, 3, 4, 5), j % 16 in (3, 4, 5, 6, 7); return 1 if a and b else (i + j) % 2 if a or b else 0


def knitted(name, f, M, cols, rows, yarns, pick=tartan, seed=0):
    """Knitted, every stitch of it: two leaning strands of thick yarn to a stitch, one row hanging in the next, and a cord round the edge. f(u, v) is the cloth it follows, as in kit.sheet()."""
    r, q = np.random.default_rng(seed), np.linspace(0, 1, 241); S = np.array([[f(a, b) for a in q] for b in q], float); du, dv = np.gradient(S, axis=1), np.gradient(S, axis=0); N = np.cross(du, dv); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12
    def on(Q, a, b): a, b = np.clip(a, 0, 1) * 240, np.clip(b, 0, 1) * 240; i, j = np.minimum(b.astype(int), 239), np.minimum(a.astype(int), 239); y, x = (b - i)[..., None], (a - j)[..., None]; return (Q[i, j] * (1 - x) + Q[i, j + 1] * x) * (1 - y) + (Q[i + 1, j] * (1 - x) + Q[i + 1, j + 1] * x) * y
    wide = np.linalg.norm(np.diff(S[120], axis=0), axis=1).sum() / cols; t, way = np.linspace(0, 1, 11), np.linspace(0, 2 * pi, 10); up = np.sin(pi * t); bags = [Bag() for _ in yarns]
    for j in range(rows):
        for i in range(cols):
            fat = wide * .285 * r.uniform(.93, 1.10); g = bags[pick(i, j)]; dx, dy = r.normal(0, .035, 2)
            for side in (-1, 1):
                x, y = .5 + side * (.05 + .36 * t ** .85) + dx, -.34 + 1.30 * t + dy + .05 * side * r.normal(0, .5); a, b = (i + x) / cols, (j + y) / rows; C, n = on(S, a, b), on(N, a, b); C = C + n * (fat * (1.05 * up - .15))[:, None]; T_ = np.gradient(C, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True) + 1e-12; e = np.cross(T_, n); e /= np.linalg.norm(e, axis=1, keepdims=True) + 1e-12; h = np.cross(e, T_)
                R_ = (fat * (.66 + .34 * up))[:, None] * (1 + .13 * np.cos(2 * (way[None] - 3.4 * side * t[:, None]))); P = C[:, None] + e[:, None] * (R_ * np.cos(way))[..., None] + h[:, None] * (R_ * np.sin(way))[..., None]; g.grid(P, np.stack([np.broadcast_to(way * .004, R_.shape), np.broadcast_to(t[:, None] * .03, R_.shape)], -1), r.random(), close=True)
    for g, m in zip(bags, yarns): g.done(name, m, M)
    edge = [(a, 0) for a in q[::4]] + [(1, b) for b in q[4::4]] + [(a, 1) for a in q[::-4][1:]] + [(0, b) for b in q[::-4][1:-1]]; L = on(S, np.array([p[0] for p in edge]), np.array([p[1] for p in edge])) + .002 * on(N, np.array([p[0] for p in edge]), np.array([p[1] for p in edge])); k.rope(name + ", edge", [tuple(p) for p in L] + [tuple(L[0])], wide * .42, M, True, 4, yarns[2], False, 5)


def record(M):
    """The round stage is a record on its player: dots round the rim, a rubber mat, twelve inches of vinyl, a label."""
    lathe("platter", [(0, 0), (1.135, 0), (1.150, .012), (1.136, .088), (1.108, .104), (0, .104)], s.steel(.35), M, .006, 40 if k.SIMPLE else 64 if k.LIGHT else 192); lathe("rubber mat", [(0, .104), (1.085, .104), (1.085, .114), (0, .114)], s.plain((44, 46, 48), .8, "mat"), M, .003, 64 if k.LIGHT else 160)
    if not k.SIMPLE:
        g = Bag()
        for row, many in ((0, 90),) if k.LIGHT else ((0, 150), (1, 138), (2, 126)):
            z = .050 if k.LIGHT else .030 + row * .021
            for i in range(many): g.plain((.024, .005, .030) if k.LIGHT else (.014, .005, .013), rot(360 * (i + .5 * (row % 2)) / many) @ T(0, -1.1500 + .184 * (z - .012), z) @ rot(-10.4, "X"), .0015, 1, None, 0, None, (0, 0))
        g.done("dots of the platter", s.chrome(), M)
    if k.LIGHT: line = [(1.060, .114), (1.064, .134), (1.045, .1400), (.345, .1400)]
    else: q = np.arange(1.040, .350, -.0016); quiet = sum(np.exp(-((q - c) / .010) ** 2) for c in (1.034, .90, .74, .61, .47, .385, .36)); line = [(1.058, .114), (1.066, .126), (1.060, .1385), (1.046, .1405), *[(a_, .1400 + .0016 * sin(a_ * 2 * pi / .0125) * (1 - min(1, b_))) for a_, b_ in zip(q, quiet)], (.345, .1400)]
    lathe("record", line, s.plain((17, 17, 19), .24, "vinyl"), M, 0, 64 if k.LIGHT else 240); lathe("record label", [(.346, .1402), (.344, .1416), (0, .1416)], s.paper(RUST), M, 0, 48 if k.LIGHT else 160); N = M @ rot(38)
    for w, z, h in (("Reliaburger", .215, .066), ("Side A", -.250, .060), ("33 rpm", -.305, .036)): k.letters("words on the label", w, h, s.paper(CREAM), N @ T(0, z - h * .35, .1418) @ rot(-90, "X"), "PlayfairDisplaySC-Black", .0006, 0)


def thimble(M, r0=.118, r1=.088, H=.205):
    """A lamp shade: a thimble, upside up, with the dimples that hold the needle."""
    line = [(r0 + .004, 0), (r0 + .006, .004), (r0 + .004, .009), (r0, .012), (r0 - .002, .034), (r1 + .006, H * .62), (r1, H * .80), (r1 * .88, H * .92), (r1 * .58, H * .985), (0, H)]; mt = s.brass(.3, .5, .3)
    if k.LIGHT: lathe("thimble", [line[0], line[3], *line[5:]], mt, M, 0, 10 if k.SIMPLE else 24); return
    P = k.smooth([(a, b, 0) for a, b in line], 34)[:, :2]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = np.linspace(0, L[-1] - .002, 260); R_, Z = np.interp(q, L, P[:, 0]), np.interp(q, L, P[:, 1]); a = np.linspace(0, 2 * pi, 721); row = np.round((q - .052) / .0125); off = (q - .052) - row * .0125; many = np.maximum(4, np.round(2 * pi * np.interp(row * .0125 + .052, q, R_) / .0145)); ph = (a[None] / (2 * pi) * many[:, None] + .5 * (row[:, None] % 2)) % 1 - .5; d = np.hypot(ph * 2 * pi * R_[:, None] / many[:, None], off[:, None]); dip = .0034 * np.exp(-(d / .0036) ** 2) * (row >= 0)[:, None] * (q < L[-1] - .012)[:, None]
    t = np.gradient(np.stack([R_, Z], -1), axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); X = R_[:, None] - dip * t[:, 1:]; Zz = Z[:, None] + dip * t[:, :1]; g = Bag(); g.grid(np.stack([X * np.cos(a), X * np.sin(a), Zz], -1), np.stack(np.broadcast_arrays(a[None] * r0, q[:, None]), -1), .5, close=True); g.done("thimble", mt, M)


def ball_lamp(M, r, look):
    """A lamp for a room with little in it: a table tennis ball on a flex, its seam and its stamp still on it."""
    pipe("flex", [(0, 0, 0), (0, 0, -.30)], .004, s.cloth((120, 40, 24), 600, .2, "flex"), M, curve=False, sides=8); B = M @ T(0, 0, -.30 - r) @ rot(look) @ rot(9, "Y"); a = np.linspace(-pi / 2, pi / 2, 9 if k.SIMPLE else 25 if k.LIGHT else 181); lathe("table tennis ball", [((r + (0 if k.LIGHT else .0016 * math.exp(-(r * v / .0022) ** 2))) * cos(v), r * sin(v)) for v in a], s.pane((240, 238, 230), 1., "paper globe"), B, 0); lathe("collar", [(0, 0), (.022, 0), (.022, .012), (.010, .020), (0, .020)], s.brass(.3), M @ T(0, 0, -.304), .002); k.ball("bulb", .035, s.glow((255, 206, 144), 7., "bedroom bulb"), M @ T(0, 0, -.30 - r), seg=8)
    if k.SIMPLE: return
    ink = s.plain((58, 62, 70), .55, "plastic"); made = [k.letters("stamp", "40+", .070, ink, T(0, 0, -.050), "PlayfairDisplaySC-Black", .0006, 0)]
    for i in (-1, 0, 1): g = Bag(); p = [((.016 if j % 2 else .0066) * sin(j * pi / 5 + pi), (.016 if j % 2 else .0066) * cos(j * pi / 5 + pi)) for j in range(10)]; [g.quad([(i * .045, 0, .020), (i * .045 + p[j][0], 0, .020 + p[j][1]), (i * .045 + p[(j + 1) % 10][0], 0, .020 + p[(j + 1) % 10][1]), (i * .045 + p[(j + 2) % 10][0], 0, .020 + p[(j + 2) % 10][1])]) for j in range(1, 11, 2)]; made.append(g.done("stamp", ink))
    for o in made:                                                           # printed on a ball, so it bends round it
        m = np.array(o.matrix_world); n = len(o.data.vertices); P = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", P); P = P.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; h = r + .0007 - P[:, 1]; u, v = P[:, 0] / r, P[:, 2] / r; o.data.vertices.foreach_set("co", np.stack([h * np.cos(v) * np.sin(u), -h * np.cos(v) * np.cos(u), h * np.sin(v)], -1).astype(np.float32).ravel()); o.data.update(); o.matrix_world = B


def build(): heat_sink(); floppies(); cap("key cap", "Esc", (58, 82, 84), (228, 214, 182)); reels()
