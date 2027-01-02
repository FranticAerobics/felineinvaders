# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Brickwork as on a model: every brick is its own slab of clay, pressed out of a mould, set by hand into soft mortar. No two are as long, as flat or as deep, here and there a thumb went in and a corner is gone.

Only the film version has it. The light and the simple house show the same walls with s.brick().
"""
import math
import numpy as np
import kit as k
import stuff as s


def steps(l, n):
    """Across a brick: close together at its edges, where it turns round."""
    e = np.array([0, .0012, .0038, .0085]); m = np.linspace(.016, l - .016, n) if l > .05 else np.linspace(l * .35, l * .65, 3); e = e if l > .05 else e * l / .05; return np.r_[e, m, l - e[::-1]]


RISE = np.array([0., .46, .80, .965])


def brick(g, r, place, l, h, out, mat=0, big=1., rough=1., fine=.022, chip=0.):
    """One brick, l long and h high, its lower left corner at the origin of place(x, out, z). big: how wide the dents are; a slab has more of them, and wider ones. fine: how far apart its points are. chip: how wide a corner is missing."""
    x, z = (steps(l, 9), steps(h, 4)) if big == 1 else (steps(l, max(9, int(l / fine))), steps(h, max(9, int(h / fine)))); ex, ez = (np.r_[RISE, np.ones(len(q) - 8), RISE[::-1]] for q in (x, z)); X, Z = np.meshgrid(x, z); up = 1 - np.minimum(1, np.hypot(1 - ex[None], 1 - ez[:, None])); D = np.zeros_like(X)
    for _ in range(r.integers(1, 4) if big == 1 else int(6 + 30 * l * h)): a, b, w = r.uniform(0, l), r.uniform(0, h), r.uniform(.014, .034) * big; D -= r.uniform(.0010, .0036) * np.exp(-((X - a) ** 2 + 1.5 * (Z - b) ** 2) / w ** 2)
    D += r.uniform(-.0030, .0030) + (X / l - .5) * r.uniform(-.0045, .0045) + (Z / h - .5) * r.uniform(-.0040, .0040); wob = lambda q: .0011 * np.sin(q * r.uniform(28, 60) + r.uniform(0, 6)) + .0008 * np.sin(q * r.uniform(70, 120) + r.uniform(0, 6))
    if r.random() < (.30 if rough <= 1 else .55): cx, cz = r.choice((0, l)), r.choice((0, h)); q = r.uniform(.010, .026) * big ** .5; up = up - .8 * np.exp(-((X - cx) ** 2 + (Z - cz) ** 2) / q ** 2)
    if chip:                                                                 # a corner knocked off long ago: a slanting break, sharp on top, rough inside
        cx, cz, a, b = r.choice((0, l)), r.choice((0, h)), chip * r.uniform(.7, 1.3), chip * r.uniform(.7, 1.3); t = np.abs(X - cx) / a + np.abs(Z - cz) / b + .10 * np.sin(X * 90 + 3) * np.sin(Z * 110) + .05 * np.sin(X * 210 - Z * 170); up = np.where(t < 1, np.minimum(up, .80 - .62 * (1 - t) + .05 * np.sin(X * 260) * np.sin(Z * 230)), up)
    D = D * rough; P = place(X + wob(Z) * (1 - 2 * X / l) * -1, out * up + D * np.clip(up * 1.6, 0, 1), Z + wob(X) * (1 - 2 * Z / h) * -1); off = r.random(2) * 9; g.grid(P, np.stack([X + off[0], Z + off[1]], -1), float(r.random()), mat)


def without(a, b, no):
    """What is left of a stretch when some are taken out of it."""
    out = [(a, b)]
    for p, q in no: out = [t for u, v in out for t in ((u, min(v, p)), (max(u, q), v)) if t[1] - t[0] > .022]
    return out


def courses(name, a, b, z0, z1, kind="red", size=(.225, .075), gap=.012, out=.019, no=None, seed=0, first=0, rough=1., mats=None):
    """A wall laid in front of the plane from a to b (x, y), on the right hand when walking from a to b, as in kit.wall(). no(z0, z1): the stretches where a course leaves room for a hole."""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); d = (b - a) / L; n = np.array((d[1], -d[0])); r = np.random.default_rng(seed + int(L * 1000)); g, m = k.Bag(), k.Bag(); rows = max(1, round((z1 - z0) / size[1])); H = (z1 - z0) / rows
    at = lambda s_, t_, z_: np.stack([a[0] + d[0] * s_ + n[0] * t_, a[1] + d[1] * s_ + n[1] * t_, z_], -1)
    for i in range(rows):
        lo = z0 + i * H; gone = no(lo, lo + H) if no else []; q = -size[0] * (.5 * ((i + first) % 2)) + r.uniform(-.012, .012) * rough ** 2; cuts_ = [q]
        while cuts_[-1] < L: cuts_.append(cuts_[-1] + size[0] * r.uniform(1 - .07 * rough ** 2, 1 + .07 * rough ** 2))
        for p0, p1 in zip(cuts_, cuts_[1:]):
            for u, v in without(max(0, p0), min(L, p1), gone):
                gu, gv = (gap * r.uniform(.35, .68) for _ in range(2)); gz, gt = (gap * r.uniform(.35, .65) for _ in range(2)); gu, gv = (0 if u < 1e-6 else gu), (0 if v > L - 1e-6 else gv)
                if v - u - gu - gv > .018: brick(g, r, lambda X, T_, Z: at(u + gu + X, T_, lo + gz + Z), v - u - gu - gv, H - gz - gt, out, rough=rough)
                X, Z = np.meshgrid(np.linspace(u, v, max(3, int((v - u) / .016))), np.linspace(lo, lo + H, 7)); m.grid(at(X, out * .50 + .0016 * np.sin(61 * X + 17 * Z) + .0013 * np.sin(140 * Z - 33 * X) + .0010 * np.sin(170 * X + 90 * Z), Z), np.stack([X, Z], -1), .5)
    one, two = mats or (s.claybrick(kind), s.claybrick(kind, True)); m.done(name + ", mortar", two); return g.done(name, one)


def ring(name, cx, sp, r0, rise, y, M, kind="london", n=23, size=(.19, .05), out=.034, seed=0):
    """Bricks on their ends round an arch: each one whole, each a little crooked. cx, sp: the middle of the arch and the height it starts from."""
    g = k.Bag(); r = np.random.default_rng(seed + 3); A = np.linspace(.035, math.pi - .035, n)
    for i, a in enumerate(A):
        c, s_ = math.cos(a), math.sin(a); foot = np.array((cx + r0 * c, sp + r0 * rise * s_)); up = np.array((c * rise, s_)); up /= np.linalg.norm(up); side = np.array((up[1], -up[0])); l = size[0] * r.uniform(.94, 1.06); nxt = np.hypot((A[1] - A[0]) * r0 * math.sin(a), (A[1] - A[0]) * r0 * rise * math.cos(a)); w0, w1 = nxt - .010, nxt * (1 + l / r0 * .8) - .010; lean = r.uniform(-.022, .022)
        def place(X, T_, Z): w = w0 + (w1 - w0) * X / l; q = foot[:, None, None] + up[:, None, None] * X + side[:, None, None] * ((Z / .05 - .5) * w + lean * X); return np.stack([q[0], y - T_, q[1]], -1)
        brick(g, r, place, l, .05, out * r.uniform(.9, 1.1))
    return g.done(name, s.claybrick(kind), M)


CELLAR = dict(size=(.29, .105), gap=.022, deep=.036, step=.0105, soft=.024, wild=2.1)      # the old bricks under the house: thick, uneven, far apart


def pillar(name, x, y, half, z0, z1, kind="cellar", high=.105, gap=.021, out=.036):
    """A square pillar laid brick on brick: at every corner one sees the end of a brick, in turns from the one side and from the other."""
    r = np.random.default_rng(int(x * 100)); g, m = k.Bag(), k.Bag(); rows = max(1, round((z1 - z0) / high)); H = (z1 - z0) / rows; core = half - out * .55; m.box((2 * core, 2 * core, z1 - z0), k.T(x, y, (z0 + z1) / 2), .004, 1)
    for i in range(rows):
        for f in range(4):
            c, s_ = round(math.cos(f * math.pi / 2)), round(math.sin(f * math.pi / 2)); long = (f + i) % 2 == 0; e = half if long else half - out - gap * .4; cuts = [-e, r.uniform(-.03, .03), e] if long else [-e, -e * .42 + r.uniform(-.03, .03), e * .50 + r.uniform(-.03, .03), e]; stand = r.uniform(-.003, .003)
            for u, v in zip(cuts, cuts[1:]):
                a, b = u + (0 if u == -e else gap * r.uniform(.35, .6)), v - (0 if v == e else gap * r.uniform(.35, .6)); lo, hi = z0 + i * H + gap * r.uniform(.35, .6), z0 + (i + 1) * H - gap * r.uniform(.35, .6); more = stand + (r.uniform(.004, .010) if r.random() < .10 else 0)
                brick(g, r, lambda X, O, Z: np.stack([x + c * (a + X) + s_ * (half - out + more + O), y + s_ * (a + X) - c * (half - out + more + O), lo + Z], -1), b - a, hi - lo, out, big=1.25, rough=1.5)
    m.done(name + ", mortar", s.claybrick(kind, True)); return g.done(name, s.claybrick(kind))


def sheet(g, P, UV, flip=False, mat=0, size=(.225, .075), gap=.013, deep=.016, seed=0, step=.0075, soft=.0095, wild=1.):
    """Any surface, a wall or a vault, laid in bricks: P (rows, cols, 3) and UV in metres, the height along the rows. The bricks stay where the surface was, the mortar goes back; at its rim the surface stays closed."""
    P, UV = np.asarray(P, float), np.asarray(UV, float); H = size[1]; v = UV[:, 0, 1]; lines = np.concatenate([(i + np.array([0, .05, .10, .17, .28, .42, .58, .72, .83, .90, .95])) * H for i in range(math.floor(v[0] / H), math.ceil(v[-1] / H) + 1)]); lines = np.r_[v[0], v[0] + .002, lines[(lines > v[0] + .004) & (lines < v[-1] - .004)], v[-1] - .002, v[-1]]
    n = max(2, math.ceil(np.abs(np.diff(UV[..., 0], axis=1)).sum(1).max() / step)); i = np.interp(lines, v, np.arange(len(v))); j = np.linspace(0, P.shape[1] - 1, n + 1); i0, j0 = np.minimum(i.astype(int), len(v) - 2), np.minimum(j.astype(int), P.shape[1] - 2); wi, wj = (i - i0)[:, None, None], (j - j0)[None, :, None]
    fine = lambda Q: (Q[i0][:, j0] * (1 - wj) + Q[i0][:, j0 + 1] * wj) * (1 - wi) + (Q[i0 + 1][:, j0] * (1 - wj) + Q[i0 + 1][:, j0 + 1] * wj) * wi
    X, W = fine(P), fine(UV); U, V = W[..., 0], W[..., 1]; h = lambda a, b, q: np.modf(np.abs(np.sin(a * 127.1 + b * 311.7 + q * 74.7 + seed) * 43758.5453))[0]; row = np.floor(V / H + 1e-9); x = U / size[0] + .5 * (row % 2) + .09 * (h(row, 1, 2) - .5); one = np.floor(x); fx, fz = (x - one) * size[0], V - row * H; r = lambda q: h(one, row, q)
    ragged = 1 + 1.3 * (wild > 1); wob = lambda q, k_: ragged * (.0011 * np.sin(q * 43 + 6.28 * r(k_)) + .0007 * np.sin(q * 97 + 6.28 * r(k_ + 1))); side = lambda d: np.sqrt(np.clip(1 - (1 - np.clip(d / soft, 0, 1)) ** 2, 0, 1)); dx = np.minimum(fx - gap * (.3 + .5 * r(3)), size[0] - fx - gap * (.3 + .5 * r(4))) + wob(fz * 2, 5); dz = np.minimum(fz - gap * (.3 + .4 * r(7)), H - fz - gap * (.3 + .4 * r(8))) + wob(fx, 9)
    up = 1 - np.minimum(1, np.hypot(1 - side(dx), 1 - side(dz))); up = up - .8 * (r(11) < (.24 if wild == 1 else .46)) * np.exp(-((fx - size[0] * (r(12) < .5)) ** 2 + (fz - H * (r(13) < .5)) ** 2) / ((.012 + .014 * r(14)) * (1 if wild == 1 else 1.7)) ** 2); up = np.clip(up, 0, 1); own = wild * ((r(15) - .5) * .0062 + (fx / size[0] - .5) * (r(16) - .5) * .0085 + (fz / H - .5) * (r(17) - .5) * .0075) + (wild > 1) * (r(27) < .07) * .009
    for q in (18, 21): own = own - wild * (.0005 + .0032 * r(q)) * np.exp(-((fx - size[0] * r(q + 1)) ** 2 + 1.5 * (fz - H * r(q + 2)) ** 2) / .024 ** 2)
    t = -deep * .62 * (1 - up) + own * up + (1 - up) * (.0016 * np.sin(61 * U + 17 * V) + .0012 * np.sin(140 * V - 33 * U)); rim = np.ones(t.shape); rim[0] = rim[-1] = 0; rim[:, 0] = rim[:, -1] = 0; t = t * rim; N = np.cross(np.gradient(X, axis=1), np.gradient(X, axis=0)); N = N / (np.linalg.norm(N, axis=2, keepdims=True) + 1e-12) * (-1 if flip else 1); N[np.linalg.norm(np.gradient(X, axis=1), axis=2) < 1e-6] = 0
    g.grid(X + N * t[..., None], W, .5, mat, flip=flip, cut=np.stack([1 - np.clip(up * 2.2, 0, 1), r(30), r(31)], -1))


def tiled(name, a, b, z0, z1, thick, holes, flat, glaze, size=(.15, .075), grout=(104, 92, 78)):
    """Glazed tiles on a wall. In the film every tile was rolled, cut and set by hand; else it is a drawing of tiles. a, b, holes as in kit.wall(); the front of the tiles is there, the wall is thick behind it."""
    if k.LIGHT: return k.wall(name, a, b, z0, z1, thick, holes, flat, flat)
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); back = np.array((-d[1], d[0])) * (thick - .0006)
    return courses(name, a + back, b + back, z0, z1, None, size, .0046, thick, lambda lo, hi: [(p - .004, q + .004) for p, q, u, v in holes if u < (lo + hi) / 2 < v], int(abs(a[0] * 31 + b[1] * 17 + z0 * 7)), 0, .42, (glaze, s.plain(grout, .9, "mortar")))
