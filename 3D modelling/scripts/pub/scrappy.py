# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Scrappy, who cooks here: an orange drum on one wheel, four arms, and a cream head with a small screen for a face. He is made after his own pictures: the slides of Reliaburger (the ones without the cook's hat) for every measure,
his first sheet (concepts/Reliaburger characters/scrappy-4.png) for the back and the faces. Painted clay for the drum and the head, old cast metal for everything that turns, a real tyre, cables of braided cloth.

He faces -y. His right is -x. He is 1.62 m tall. pose() says where the hands are; the elbows follow. His face is a panel of LCD dots under a pane of glass: MOODS in pictures.py are what it can show, and in the browser it looks at whoever comes in.
"""
import math, random, zlib
from math import cos, sin, pi
import numpy as np
from mathutils import Matrix, Vector
import kit as k, stuff as s
from kit import T, rot, Bag, box, lathe, pipe, ball, prop, place, room

R = .178                                                                    # the drum
SHOULDER = {"upper": 1.170, "lower": .881}                                  # how high the two pairs of arms sit
LOW, STEER = .012, -9.                                                       # his wheel hangs that much lower than his drum was measured from, and is never quite straight


KNOCKS = (("z", 1.256, .020), ("z", .811, .016), ("z", .548, .030), ("x", -.0995, .011, .845, 1.225), ("x", .0943, .011, .845, 1.225), *(("p", sg * R, 0, z, .088) for sg in (1, -1) for z in (1.170, .881)), *(("p", sin(math.radians(a)) * R, -cos(math.radians(a)) * R, z, .024) for a in (-27, 24) for z in (1.207, 1.030, .858)), *(("p", sin(math.radians(a)) * R, -cos(math.radians(a)) * R, z, .026) for a in (40, -42) for z in (1.226, .834)))      # rims, the edge of the panel, rivets, shoulders: nobody knocks him in the middle
def orange(): return s.potclay((198, 98, 56), "robot orange clay", .48, .95, .65, worn=1., spots=KNOCKS)
def lighter(): return s.potclay((216, 110, 48), "robot orange clay, panel", .45, .8, .65, worn=.9, spots=KNOCKS)
NICKS = ((.1135, -.1370, .0300, .0054), (.1120, -.1380, .0205, .0032), (.0985, -.1440, -.0745, .0070), (.0895, -.1450, -.0800, .0038), (-.1130, -.1380, -.0330, .0036), (-.0990, -.1440, .0745, .0050), (-.0660, -.1100, -.1230, .0078), (-.0530, -.1120, -.1240, .0042), (.1180, -.0640, -.1080, .0062), (.0620, -.1200, .1200, .0034), (-.1500, -.0500, -.0700, .0066))      # where his head has met a door frame or a shelf: seven knocks, some took two flakes
def cream(): return s.potclay((226, 202, 158), "robot cream clay", .46, .58, .95, .62, nicks=tuple((*(float(q) for q in skull(np.array(p[:3]))), p[3]) for p in NICKS), neck=(0, .018, -.134, .098))
def metal(): return s.oldmetal((206, 192, 168))
def redder(): return s.oldmetal((178, 146, 114))
def brown(): return s.cloth((140, 104, 82), 500, .3, "braided cable")
def grime(): return s.plain((34, 20, 14), .8, "dirt in the seam")


# ---- shapes ----

def frame(o, z, y):
    """A place whose z looks along z, and whose y comes as near to y as it can."""
    z, y = Vector(z).normalized(), Vector(y); y = (y - z * y.dot(z)).normalized(); x = y.cross(z); return Matrix(((x.x, y.x, z.x, o[0]), (x.y, y.y, z.y, o[1]), (x.z, y.z, z.z, o[2]), (0, 0, 0, 1)))


def skin(name, P, mat, M=None, UV=None, close=True):
    """A surface from rows of points, always with its outside out."""
    P = np.asarray(P, float); q = P[:, :-1] if close else P; c = q.reshape(-1, 3).mean(0); N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); out = float(((P - c) * N).sum()) < 0
    if UV is None: a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[len(P) // 2], axis=0), axis=1))]; b = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1))]; UV = np.stack(np.meshgrid(a, b), -1)
    if mat.name.startswith("old pewter") and not k.LIGHT:                     # nobody casts a smooth arm: flats from the file, and a knock for every door frame he met
        n = np.linalg.norm(N, axis=-1, keepdims=True); N = np.where(n > 1e-14, N / np.maximum(n, 1e-14), 0) * (-1 if out else 1)
        if close: m = N[:, 0] + N[:, -1]; N[:, 0] = N[:, -1] = m / np.maximum(np.linalg.norm(m, axis=-1, keepdims=True), 1e-9)
        size = np.ptp(P.reshape(-1, 3), axis=0); r = np.random.default_rng(zlib.crc32(f"{name} {size.sum():.4f}".encode())); K = r.normal(size=(5, 3)); K = K / np.linalg.norm(K, axis=1)[:, None] * (2 * pi / r.uniform(.022, .060, 5))[:, None]; thin = float(np.sort(size)[1]); q = np.sin(P @ K.T + r.uniform(0, 6, 5)).sum(-1) / 2.2; D = min(.0007, thin * .016) * (q - 1.1 * np.clip(q - .30, 0, 1))
        for _ in range(int(np.clip(size.max() / .016, 2, 11))): at_ = P[r.integers(len(P)), r.integers(P.shape[1])]; w = min(r.uniform(.0040, .0095), thin * .30); d = np.linalg.norm((P - at_) * r.uniform(.6, 1.4, 3), axis=-1) / w; D = D - w * r.uniform(.09, .17) * (np.exp(-d ** 2 * 1.4) - .20 * np.exp(-((d - 1.3) / .32) ** 2))
        P = P + N * D[..., None]
    g = Bag(); g.grid(P, UV, .5, flip=out, close=close); return g.done(name, mat, M)


def rounded(line, r, step):
    """A line of points with its corners rubbed round, in even steps."""
    P = np.array(line, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; m = max(12, int(d[-1] / step)); q = np.linspace(0, d[-1], m); L = np.stack([np.interp(q, d, P[:, i]) for i in range(P.shape[1])], 1); w = max(1, int(r / (d[-1] / m)))
    K = np.hanning(2 * w + 1) if w > 1 else np.ones(1); K = K / K.sum(); E = np.pad(L, ((w, w), (0, 0)), "reflect", reflect_type="odd") if w > 1 else L; return np.stack([np.convolve(E[:, i], K, "valid") for i in range(P.shape[1])], 1), q


def wavy(a, z, n=0): return .55 * np.sin(3 * a + 1.3 + n) * np.sin(7 * z + n) + .30 * np.sin(5 * a - 9 * z + 2 * n) + .25 * np.sin(9 * a + 23 * z + n) + .16 * np.sin(17 * a - 41 * z + 3 * n)


def turned(name, line, mat, M=None, r=.004, wob=.0011, n=0, sides=150, step=.0018, dents=()):
    """Turned, but by hand: a lathe in the light house; here the corners are rubbed round and nothing is quite a circle. dents: where somebody bumped into it, (degrees from the front, how high, how wide, how deep)."""
    if k.LIGHT: return lathe(name, line, mat, M, r, None if k.SIMPLE else 52 if max(p[0] for p in line) > .1 else 18)
    L, q = rounded(line, r, step); L[:, 0] = np.maximum(L[:, 0], 0); a = np.linspace(0, 2 * pi, sides + 1); rr = L[:, :1] + wob * wavy(a[None], L[:, 1:], n) * np.clip(L[:, :1] / .06, 0, 1)
    for da, dz, wide, deep in dents: q_ = np.hypot(((a[None] - math.radians(da - 90) + pi) % (2 * pi) - pi) * R, L[:, 1:] - dz) / wide; rr = rr - deep * (np.exp(-q_ ** 2 * 1.6) - .22 * np.exp(-((q_ - 1.25) / .3) ** 2))
    X = np.stack([rr * np.cos(a), rr * np.sin(a), np.repeat(L[:, 1:], sides + 1, 1) + .4 * wob * np.sin(4 * a + n) * (L[:, :1] > .01)], -1)
    return skin(name, X, mat, M, np.stack(np.broadcast_arrays(a[None] * max(.02, L[:, 0].max()), q[:, None]), -1))


def loft(name, S, mat, M=None, r=.005, p=6., sides=96, step=.0016):
    """Cut from a block and filed: S says (height, half as wide, half as deep) from one end to the other."""
    S = [(S[0][0], 0, 0), *S, (S[-1][0], 0, 0)]; a = np.linspace(0, 2 * pi, (13 if k.LIGHT else sides) + 1); c, d = np.abs(np.cos(a)), np.abs(np.sin(a))
    if k.LIGHT: L = np.array(S, float)
    else: L, _ = rounded(S, r, step); L[:, 1:] = np.maximum(L[:, 1:], 1e-5)
    w, h = np.maximum(L[:, 1:2], 1e-5), np.maximum(L[:, 2:], 1e-5); rr = ((c / w) ** p + (d / h) ** p) ** (-1 / p); return skin(name, np.stack([rr * np.cos(a), rr * np.sin(a), np.repeat(L[:, :1], len(a), 1)], -1), mat, M)


def cast(name, o, n, d, r1, far, r2, h1, h2, mat, e=.005, seam=True):
    """A cast lever: round and fat at o, where its axle n goes through, and running out along d to a smaller end."""
    d = Vector(d); n = Vector(n).normalized(); d = (d - n * d.dot(n)).normalized(); M = frame(o, n, n.cross(d)); m = 10 if k.LIGHT else 64
    def ring(dn, y, sg):
        a, b = max(r1 - dn, 4e-5), max(r2 - dn, 4e-5); t = math.acos(np.clip((a - b) / far, -.98, .98)); A = np.r_[np.linspace(-t, t, m), np.linspace(t, 2 * pi - t, m)]; C = np.r_[np.full(m, far), np.zeros(m)]; rr = np.r_[np.full(m, b), np.full(m, a)]; X = C + rr * np.cos(A); Y = rr * np.sin(A); return np.stack([X, Y, sg * (np.interp(X, (0, far), (h1, h2)) + y)], -1)
    if k.LIGHT: half = [(0, -e), (e, 0), (max(r1, r2), 0)]
    else: half = ([(0, None), (0, -.78), (.0016, -.70), (.0016, -.66), (0, -.58)] if seam else [(0, None)]) + [(e * (1 - cos(q)), -e + e * sin(q)) for q in np.linspace(0, pi / 2, 8)] + [(e * 1.25, 0), (r1 * .45, 0), (max(r1, r2), 0)]
    y = lambda v: v if v is None or v > -.1 else v * h1; rows = []
    for sg in (-1, 1):
        part = [ring(dn, y(v), sg) for dn, v in half if v is not None]; rows += part[::-1] if sg < 0 else part
    return skin(name, np.array(rows), mat, M)


def screw(M, r, mat, high=.006, turn=35, slot=True):
    """A screw with a fat round head and one slot, as in an old lamp. M: z looks out."""
    lathe("screw head", [(0, 0), (r, 0), (r, high * .55), (r * .86, high * .9), (r * .5, high), (0, high)], mat, M, .0012, None if k.LIGHT else 48)
    if slot and not k.LIGHT: box("slot of the screw", (r * 1.66, r * .17, high * .5), grime(), M @ T(0, 0, high * .80) @ rot(turn), .0003)


def on_drum(a, z, out=0.):
    """A place on the drum: a degrees from the front (towards his left), z up; -y looks out of it."""
    w = math.radians(a); return T(sin(w) * (R + out), -cos(w) * (R + out), z) @ rot(a)


def patch(name, a0, a1, z0, z1, high, mat, corner=.016, edge=.006):
    """A plate laid on the drum and rubbed down at its edge."""
    na, nz = (13, 7) if k.LIGHT else (150, 170); m = .0015; L = math.radians(a1 - a0) * R; u, v = np.meshgrid(np.linspace(-m, L + m, na), np.linspace(z0 - m, z1 + m, nz)); dx, dz = np.minimum(u, L - u), np.minimum(v - z0, z1 - v); inside = np.minimum(dx, dz); c = (dx < corner) & (dz < corner); inside = np.where(c, corner - np.hypot(corner - dx, corner - dz), inside)
    t = np.clip((inside + .0005) / edge, -1, 1); h = np.where(t > 0, high * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)), -.004); rr = R + h + (0 if k.LIGHT else .0005) * wavy(u * 9, v, 2); w = math.radians(a0) + u / R; g = Bag(); g.grid(np.stack([np.sin(w) * rr, -np.cos(w) * rr, v], -1), np.stack([u, v], -1), .5); return g.done(name, mat)


def band(name, a0, a1, z0, z1, r0, r1, mat, M=None):
    """A strip of metal bent round the drum."""
    n = 6 if k.LIGHT else 40; w = np.radians(np.linspace(a0, a1, n)); e = min(.0016, (z1 - z0) / 4, (r1 - r0) / 4); C = [(r0, z0), (r1 - e, z0), (r1, z0 + e), (r1, z1 - e), (r1 - e, z1), (r0, z1), (r0, z0)]; P = np.array([[(sin(q) * r, -cos(q) * r, z) for q in w] for r, z in C]); g = Bag(); g.grid(P, np.stack(np.broadcast_arrays(w[None] * R, np.linspace(0, .05, len(C))[:, None]), -1), .5)
    for i, sg in ((0, 1), (-1, -1)): p = [P[j, i] for j in (0, 1, 4, 5)]; g.quad(p[::sg], None, .5)
    return g.done(name, mat, M)


def threaded(a, b, r, mat, turns, name="thread"):
    """A rod with a thread cut in it, from a to b."""
    a, b = Vector(a), Vector(b); M = frame(a, b - a, (0, 1, 0) if abs((b - a).normalized().y) < .9 else (1, 0, 0)); L = (b - a).length; lathe("rod", [(0, 0), (r * .90, 0), (r * .90, L), (0, L)], mat, M, 0, 8 if k.LIGHT else 32)
    if not k.LIGHT: q = np.linspace(0, 1, turns * 22); pipe(name, [(r * .93 * cos(2 * pi * turns * i), r * .93 * sin(2 * pi * turns * i), L * (.01 + .98 * i)) for i in q], L / turns * .33, mat, M, curve=False, sides=7)


# ---- the wheel and what holds it ----

AXLE = T(0, 0, .188 - LOW) @ rot(90, "Y")


def wheel():
    """What turns. Its axle is z."""
    me, rb = metal(), s.plain((36, 33, 28), .62, "tyre rubber"); ax = Matrix(); Rw, half, bead = .188, .066, .100; n, m = (28, 9) if k.LIGHT else (960, 110); t = np.linspace(-1, 1, m); body = (1 - np.abs(t) ** 3.1) ** (1 / 2.3); x = t * half; rad = bead + (Rw - bead) * np.clip(body, 0, 1); a = np.linspace(0, 2 * pi, n + 1); A, X = np.meshgrid(a, x); Q = np.repeat(rad[:, None], n + 1, 1)
    if not k.LIGHT:                                                          # the tread: rows of blocks, each row half a block further than its neighbour
        top, ax_, run = np.clip((Q - .166) / .008, 0, 1), np.abs(X), A * Rw + .004 * np.sign(X); zig = .0024 * np.sign(np.sin(run * 2 * pi / .0345)); groove = lambda v, w: np.exp(-(v / w) ** 4); row = np.where(ax_ < .0215, 0, np.where(ax_ < .0430, .5, .12)); blocks = groove(((run / .0345 + row + .10 * np.sin(ax_ * 120)) % 1 - .5) * .0345, .0019) * (ax_ > .0016); rings = np.maximum.reduce([groove(ax_, .0013), groove(ax_ - .0215 - zig, .0019), groove(ax_ - .0430 + zig, .0019)]); Q = Q - .0046 * top * np.maximum(rings, blocks) + .0007 * np.sin(5 * A + 8 * X) + .0005 * np.sin(13 * A)
        side = np.abs(X) > .044; Q = Q + .0011 * side * (np.exp(-((Q - .146) / .0016) ** 2) + np.exp(-((Q - .126) / .0016) ** 2))
    g = Bag(); g.grid(np.stack([Q * np.cos(A), Q * np.sin(A), X], -1), np.stack([A * Rw, X], -1), .5, close=True, flip=True); g.done("tyre", rb, ax)
    for sg in (1, -1):
        H = ax @ rot(0 if sg > 0 else 180, "X"); turned("rim", [(.024, .020), (.050, .020), (.056, .024), (.074, .025), (.082, .028), (.086, .046), (.092, .054), (.1005, .057), (.1045, .053), (.1020, .042)], redder(), H, .002, .0005, sg, 96)
        for i in range(5): q = i * 2 * pi / 5 + .3; lathe("rim hole", [(0, 0), (.0085, 0), (.0085, .0012), (0, .0012)], s.plain((20, 17, 15), .8, "inside"), H @ T(.065 * cos(q), .065 * sin(q), .0246), 0); ball("rim bolt", .0048, me, H @ T(.065 * cos(q + .63), .065 * sin(q + .63), .025), (1, 1, .8), seg=8)
        turned("hub", [(0, .077), (.019, .077), (.024, .070), (.026, .044), (.034, .034), (.036, .019), (0, .019)], me, H, .002, .0004, 3, 60)


def frame_and_fork():
    """One flat bar, bent over the tyre, and the two threaded rods he levels himself with."""
    me = metal(); G0 = T(0, 0, -LOW); G1 = Matrix()
    c0, rc, top = .310, .093, 24; arc = [(-rc * cos(q), 0, c0 + rc * sin(q) * 1.02) for q in np.linspace(0, pi, 7 if k.LIGHT else top)]; L = np.array([(-rc, 0, .150), (-rc, 0, .20), (-rc, 0, .26), *arc, (rc, 0, .26), (rc, 0, .20), (rc, 0, .150)]); L = k.smooth(L, 3) if not k.LIGHT else L; d = np.gradient(L, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); N = np.stack([-d[:, 2], 0 * d[:, 0], d[:, 0]], -1); u = np.abs(np.linspace(-1, 1, len(L))); wd = np.interp(u, [0, .35, .7, 1], [.038, .038, .037, .037]); th = np.interp(u, [0, .5, 1], [.0140, .0120, .0118])
    c = np.linspace(0, 2 * pi, 13 if k.LIGHT else 65); rr = ((np.abs(np.cos(c)) / th[:, None]) ** 7 + (np.abs(np.sin(c)) / wd[:, None]) ** 7) ** (-1 / 7); P = L[:, None] + N[:, None] * (rr * np.cos(c))[..., None] + np.array((0, 1., 0)) * (rr * np.sin(c))[..., None]; P = np.concatenate([P[:1].mean(1, keepdims=True).repeat(len(c), 1), P, P[-1:].mean(1, keepdims=True).repeat(len(c), 1)]); skin("fork", P, me, G0)
    for sg in (1, -1):
        B = G0 @ T(sg * .1045, 0, .188) @ rot(sg * 90, "Y"); lathe("axle washer", [(0, 0), (.0265, 0), (.0265, .004), (0, .004)], me, B, .001); lathe("axle nut", [(0, .004), (.0225, .004), (.0225, .019), (.0205, .021), (0, .021)], me, B, .001, 6); o = lambda z: tuple(B @ Vector((0, 0, z))); threaded(o(.020), o(.040), .0115, me, 5)
        x = sg * .098; loft("fork ear", [(.356, .025, .029), (.382, .025, .029)], me, G0 @ T(x + sg * .002, 0, 0), .004, 5); lathe("nut", [(0, .3815), (.0195, .3815), (.0195, .396), (0, .396)], s.brass(.5), G0 @ T(x, 0, 0) @ rot(17 * sg), .0015, 6); threaded(G1 @ Vector((x, 0, .395 - LOW)), G1 @ Vector((x, 0, .503)), .0135, metal(), 23); loft("lug", [(.498, .021, .024), (.524, .021, .024)], me, G1 @ T(x, 0, 0), .004, 5)
    turned("stem", [(0, .545), (.108, .545), (.1085, .537), (.104, .529), (.090, .523), (.086, .512), (.072, .506), (.064, .498), (.062, .484), (.055, .476), (.037, .474), (.0355, .462), (.0355, .440 - LOW), (.0375, .428 - LOW), (.046, .417 - LOW), (.058, .408 - LOW), (0, .404 - LOW)], me, None, .003, .0005, 1, 120)


def body():
    og, hi, me, dk = orange(), lighter(), metal(), grime()
    lathe("inside of the drum", [(R - .016, .556), (R - .016, 1.262)], dk, None, 0, 14 if k.SIMPLE else 48)
    turned("drum, below", [(0, .541), (.140, .541), (.160, .543), (.166, .551), (R - .001, .553), (R, .562), (R + .0015, .70), (R + .0005, .806), (R - .007, .811)], og, None, .004, .0017, 1, 260, dents=((-22, .665, .042, .0080), (58, .625, .032, .0060), (-118, .70, .05, .007)))
    turned("drum", [(R - .007, .8145), (R + .0008, .819), (R - .0005, .90), (R, 1.05), (R + .0008, 1.18), (R, 1.247), (R - .007, 1.2515)], og, None, .004, .0017, 2, 260, dents=((49, .965, .040, .0080), (-52, 1.090, .034, .0068), (66, 1.17, .027, .0050), (-60, .885, .036, .0066), (160, 1.0, .05, .008)))
    turned("lid", [(R - .007, 1.255), (R + .002, 1.259), (R + .0025, 1.272), (R - .006, 1.289), (.154, 1.303), (.124, 1.312), (.085, 1.317), (.040, 1.319), (0, 1.319)], og, None, .007, .0011, 3, 200)
    if not k.LIGHT: turned("foot ring", [(R - .010, .5645), (R + .0022, .566), (R + .0022, .571), (R - .010, .5725)], dk, None, .001, .0006, 1, 120)
    patch("panel", -34, 32, .838, 1.230, .0050, hi, .020)
    for a, z in ((-27, 1.207), (24, 1.207), (-27, 1.030), (24, 1.030), (-27, .858), (24, .858), (40, 1.226), (40, .834), (-42, 1.226), (-42, .834), (150, 1.222), (210, 1.222)): ball("rivet", .0072, og, on_drum(a, z, .0045 if abs(a) < 30 else .0), (1, .66, 1), seg=12)
    # the gauge: how hungry everybody is
    G = on_drum(-3, 1.136, .003); Q = G @ rot(90, "X"); br = s.brass(.45); lathe("gauge", [(0, 0), (.050, 0), (.0525, .003), (.0525, .026), (.050, .0315), (.0455, .032), (.0438, .0245), (0, .0245)], br, Q, .002, None if k.LIGHT else 110); lathe("gauge face", [(.0440, .0248), (0, .0248)], s.plain((230, 224, 208), .5, "gauge face"), Q, 0); ink = s.plain((32, 26, 24), .6, "ink"); g = Bag()
    for i in range(25): q = math.radians(-135 + i * 270 / 24); big = i % 4 == 0; g.box((.0016 if big else .0008, .0004, .0074 if big else .0040), G @ T(0, -.0251, 0) @ rot(math.degrees(q), "Y") @ T(0, 0, .0365), 0, 1)
    g.done("gauge marks", ink); N = G @ T(0, -.0268, 0) @ rot(40, "Y"); g = Bag(); g.box((.0030, .0009, .040), N @ T(0, 0, .012), .0003, 1); g.done("needle", ink); ball("needle hub", .0060, ink, N, (1, .4, 1), seg=8)
    # the slot where the tickets come out, and the one on the other side that nobody remembers the use of
    band("slot", 29, 86, .764, .786, R - .004, R + .0022, s.plain((16, 12, 11), .7, "inside")); band("slot lip", 27, 90, .7320, .7645, R - .002, R + .014, me); [ball("slot screw", .0042, me, on_drum(a, .748, .014), (1, .5, 1), seg=8) for a in (31, 86)]; band("slot", -80, -46, .766, .782, R - .004, R + .0022, s.plain((16, 12, 11), .7, "inside"))


def boot(a, z, up):
    """The hood a bundle of cables goes into: screwed on the drum, open to the side the cables come from."""
    me = metal(); M = on_drum(a, z); loft("cable hood", [(-.0135, .0255, .0185), (.0060, .0250, .0180), (.0135, .0215, .0150)], me, M @ T(0, -.0135, 0) @ rot(0 if up else 180, "X"), .0040, 5.); [screw(M @ T(q * .0165, -.0312, .0015 if up else -.0015) @ rot(90, "X"), .0046, s.brass(.5), .0028, 40 + 60 * q) for q in (1, -1)]


def back():
    """What nobody sees from the front: two brackets that once held something, and his cables, tied up in bundles."""
    me = metal(); [boot(*q) for q in ((122, 1.222, True), (99, .696, False), (258, 1.088, True), (106, 1.094, True))]
    for a in (162, 198):
        sg = 1 if a < 180 else -1; M = on_drum(a, .952, .002); box("bracket", (.046, .005, .084), me, M @ T(0, -.001, 0), .0015); box("bracket, folded", (.005, .046, .080), me, M @ T(sg * .0205, -.024, 0), .0015); [screw(M @ T(-sg * .004, -.0035, z) @ rot(90, "X"), .0078, s.brass(.5), .005, 20 + 300 * z) for z in (-.026, .026)]
    way = lambda pts: [tuple(on_drum(a, z, o).translation) for a, z, o in pts]; one = [(122, 1.222, .0125), (122, 1.200, .0125), (122, 1.150, .015), (123, 1.095, .016), (131, 1.048, .016), (150, 1.030, .017), (168, 1.026, .018), (180, .992, .018), (181, .935, .018), (173, .845, .017), (150, .772, .017), (126, .752, .017), (106, .744, .016), (99, .728, .014), (99, .708, .0125), (99, .698, .0125)]; two = [(258, 1.090, .0125), (258, 1.066, .0125), (255, 1.02, .022), (246, .970, .026), (226, .893, .022), (200, .852, .038), (184, .846, .044), (163, .852, .042), (140, .893, .024), (126, .958, .018), (113, 1.015, .017), (106, 1.055, .014), (106, 1.078, .0125), (106, 1.096, .0125)]
    for path, n0, held in ((one, 0, (.30, .62, .90)), (two, 3, (.20, .52))):
        P = k.smooth(way(path), 10); run = np.gradient(P, axis=0); run /= np.linalg.norm(run, axis=1, keepdims=True); bundle = []
        for i, (c, da, dz) in enumerate((((140, 104, 82), 0, 0), ((104, 92, 86), .0112, .0008), ((166, 122, 92), .0056, .0008))[:2 if k.SIMPLE else 3]):
            out = P * (1, 1, 0); out = out / (np.linalg.norm(out, axis=1, keepdims=True) + 1e-9); beside = np.cross(run, out); beside /= np.linalg.norm(beside, axis=1, keepdims=True); t = np.linspace(0, 6, len(P)); w = .0004 * np.sin(t * 1.9 + i * 2)[:, None]; Q = P + out * (.0096 * (i == 2) + w) + beside * (da - .0056 + dz * np.cos(t + n0))[:, None]; pipe("back cable", [tuple(q) for q in Q[::1 if not k.LIGHT else 3]], .0052, s.cloth(c, 500, .3, "braided cable"), curve=False, sides=None if k.LIGHT else 14); bundle.append(Q)
        if k.SIMPLE: continue
        m = np.mean(bundle, 0)
        for h in held: i = int(h * (len(m) - 1)); lathe("cable tie", [(.0121, -.0045), (.0141, -.0045), (.0141, .0045), (.0121, .0045), (.0121, -.0045)], s.plain((196, 184, 164), .5, "cable tie"), frame(m[i], m[min(i + 1, len(m) - 1)] - m[i - 1], (0, 0, 1)), .001, None if k.LIGHT else 32)



# ---- the head ----

HEAD, TIP = (.1575, .1560, .1340), 9.                                         # half as wide, as deep, as tall; how far he bows
EX, EZ, Z0, PW = .1060, .0810, -.0010, 3.1                                   # his screen


def skull(d, up=0.):
    """Where a line from the middle of the head in the direction d comes out of it: a box rubbed round, a little wider below than above."""
    d = np.asarray(d, float); a, b, c = HEAD; n = 3.35; r = (np.abs(d[..., 0] / a) ** n + np.abs(d[..., 1] / b) ** n + np.abs(d[..., 2] / c) ** n) ** (-1 / n); p = d * r[..., None]; x, y, z = p[..., 0] * (1. - .055 * p[..., 2] / c), p[..., 1], p[..., 2] * (1. + .045 * p[..., 1] / b)
    w = 0 if k.LIGHT else .0008 * (np.sin(21 * x + 1) * np.sin(17 * z + 2) + .6 * np.sin(37 * y + 20 * x) + .4 * np.sin(51 * z - 30 * y + 1)); m = 1 + (w + up) / (np.linalg.norm(p, axis=-1) + 1e-9); return np.stack([x * m, y * m, z * m], -1)


def face(x, z, out=0.):
    """The point on the front of the head at x, z."""
    x, z = np.asarray(x, float), np.asarray(z, float); y = np.full(np.broadcast(x, z).shape, -HEAD[1]); t = np.stack(np.broadcast_arrays(x, y, z), -1); want = t[..., [0, 2]]
    for _ in range(16): p = skull(t); t = t.copy(); t[..., [0, 2]] += (want - p[..., [0, 2]]) * .9; t[..., 1] = p[..., 1]
    p = skull(t); p[..., 1] -= out; return p


def opening(a, less=0.):
    """The edge of the screen: a round-cornered oblong. less: that much smaller."""
    c, d = np.abs(np.cos(a)), np.abs(np.sin(a)); r = ((c / (EX - less)) ** PW + (d / (EZ - less)) ** PW) ** (-1 / PW) * (1 + (0 if k.SIMPLE else .0065 * np.sin(3 * a + 1.1) + .0045 * np.sin(5 * a + 2.6))); return r * np.cos(a), Z0 + r * np.sin(a)


def head(M, mood="glad"):
    cr, me = cream(), metal(); n, m = (10, 5) if k.SIMPLE else (48, 16) if k.LIGHT else (260, 190); a = np.linspace(0, 2 * pi, n + 1); X, Z = opening(a, .0015); E = face(X, Z); u = E / np.linalg.norm(E, axis=1, keepdims=True); q = np.array((0, 1., 0)); th = np.arccos(np.clip(u @ q, -1, 1)); rows = []
    for i, b in enumerate((.011, .007, .0035, .0012)): e = E.copy(); e[:, 1] += b; e[:, [0, 2]] = (e[:, [0, 2]] - (0, Z0)) * (1 - .006 * (3 - i)) + (0, Z0); rows += [e] if not k.LIGHT else []
    for t in np.linspace(0, 1, m) ** 1.0: v = np.sin((1 - t) * th)[:, None] * u + np.sin(t * th)[:, None] * q; v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-12; rows.append(skull(v))
    P = np.array(rows)
    for at_, wide, deep in () if k.LIGHT else (((.112, .070, .088), .046, .0085), ((-.128, .030, -.072), .032, .0046)): q = np.linalg.norm(P - skull(np.array(at_)), axis=-1, keepdims=True) / wide; P = P - P / (np.linalg.norm(P, axis=-1, keepdims=True) + 1e-9) * deep * (np.exp(-q ** 2 * 1.7) - .20 * np.exp(-((q - 1.25) / .30) ** 2)) * np.clip((P[..., 1:2] + .10) / .05, 0, 1)      # two knocks, well behind his face
    for at_, wide, deep in () if k.LIGHT else (((-.140, -.062, .060), .021, .0017), ((-.146, -.020, .012), .019, .0014), ((.020, -.118, .128), .020, .0015), ((-.075, -.095, .122), .018, .0013), ((.150, -.070, .030), .021, .0017), ((.148, -.030, -.035), .019, .0014), ((.030, -.130, -.122), .019, .0014), ((.060, .010, .140), .023, .0018)): q = np.linalg.norm(P - skull(np.array(at_)), axis=-1, keepdims=True) / wide; P = P - P / (np.linalg.norm(P, axis=-1, keepdims=True) + 1e-9) * deep * (np.exp(-q ** 4 * .9) - .30 * np.exp(-((q - 1.25) / .25) ** 2))      # thumbs, while he was still soft
    skin("head", P, cr, M, np.stack([P[..., 0] + P[..., 1] * .6, P[..., 2] + P[..., 1] * .5], -1))
    b = np.linspace(0, 2 * pi, 13 if k.SIMPLE else 49 if k.LIGHT else 161); rim = lambda less, out: [tuple(p) for p in face(*opening(b, less), out)]; pipe("screen rim", rim(0, .0010), .0054, me, M, curve=False, closed=True, sides=6 if k.LIGHT else 20)
    Y = float(max(p[1] for p in rim(.006, 0))) + .0035                                    # the panel is flat, so it lies as deep as the corners of the rim
    if k.SIMPLE: rr = np.linspace(0, 1, 2)[:, None]; x, z = opening(b); P = face(x * rr, Z0 + (z - Z0) * rr, .002); g = Bag(); g.grid(P, P[..., [0, 2]], .5, close=True); g.done("dark screen", s.darkscreen(), M); return smile(M)
    pipe("gasket", rim(.0062, -.0022), .0034, s.plain((24, 20, 18), .55, "gasket"), M, curve=False, closed=True, sides=5 if k.LIGHT else 12); x, z = opening(b, .0066); F = face(x, z); g = Bag(); g.grid(np.array([F + (0, .0005, 0), np.stack([x, np.full(len(b), Y), z], 1)]), np.zeros((2, len(b), 2)), .5, close=True); g.done("wall of the screen", s.plain((18, 16, 16), .7, "inside"), M)
    rr = np.linspace(0, 1, 2 if k.LIGHT else 4)[:, None]; x, z = opening(b, .0062); X, Z = x * rr, Z0 + (z - Z0) * rr; P = np.stack([X, np.full(X.shape, Y), Z], -1); g = Bag(); g.grid(P, np.stack([X / (2 * EX) + .5, (Z - Z0) / (2 * EZ) + .5], -1), .5, close=True, flip=False); o = g.done("lcd panel", s.lcd(mood), M)
    rr = np.linspace(0, 1, 5 if k.LIGHT else 40)[:, None]; x, z = opening(b, .0050); P = face(x * rr, Z0 + (z - Z0) * rr, .0006); P[..., 1] -= .0044 * (1 - rr ** 2.4); g = Bag(); g.grid(P, P[..., [0, 2]], .5, close=True); g.done("pane over the screen", s.pane((214, 220, 222), 0., "pane of the screen") if k.LIGHT else s.pane((206, 212, 214), 0., "pane of the screen"), M)


def smile(M):
    """In the simple house his face is two strips of light."""
    u = np.linspace(0, pi, 9)
    for sg in (1, -1): x, z = .0250 * np.cos(u), .0235 * np.sin(u); g = Bag(); rows = np.array([face(sg * .0430 + x * f, -.0090 + z * h, .0060) for f, h in ((1, 1), (.80, .42))])[::-1]; g.grid(rows, rows[..., [0, 2]], .5); g.done("smile", s.glow((96, 200, 255), 5.5, "smile light"), M)


# ---- the arms ----

def elbow(a, b, l1, l2, to):
    """Where the elbow is: a and b are given, and which way it points."""
    a, b = Vector(a), Vector(b); d = b - a; L = min(d.length, (l1 + l2) * .9995); d.normalize(); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(0, l1 * l1 - x * x)); t = Vector(to); t = (t - d * t.dot(d)).normalized(); return a + d * x + t * h


def hand(W, me, thumb, curl=(12, 16, 12), spread=5, grip=(28, 22), turn=(54, 24)):
    """Three fingers and a thumb. W: z along the fingers, the palm looks along -y. thumb: 1 for a right hand, -1 for a left one."""
    ball("wrist ball", .0160, me, W, seg=8 if k.LIGHT else 18); lathe("wrist collar", [(0, .008), (.0150, .008), (.0215, .012), (.0215, .024), (.0180, .028), (0, .028)], me, W, .0015, 8); loft("palm", [(.026, .027, .0145), (.042, .040, .0172), (.070, .0445, .0180), (.106, .0430, .0165)], me, W, .0045, 9.); J = redder()
    def finger(F, lens, w, bends, deep=.0112):
        for i, (l, q) in enumerate(zip(lens, bends)):
            F = F @ rot(q, "X"); wi = w - .0013 * i; lathe("knuckle", [(0, -wi * .52), (.0078, -wi * .52), (.0088, -wi * .45), (.0088, wi * .45), (.0078, wi * .52), (0, wi * .52)], J, F @ rot(90, "Y"), .0008, 8 if k.LIGHT else 24)
            last = i == len(lens) - 1; loft("finger", [(.0030, wi * .41, deep * .80), (.0070, wi * .47, deep * .95), (l * .70, wi * .46, deep * .90), (l - (.002 if last else .0035), wi * (.34 if last else .44), deep * (.62 if last else .84))], me, F, .0038, 5., 48); F = F @ T(0, 0, l); deep *= .94
    for j in (-1, 0, 1): finger(W @ T(j * .0292, .001, .110) @ rot(j * spread, "Y"), (.044, .036, .030) if j == 0 else (.041, .034, .028), .0255, curl)
    finger(W @ T(thumb * .040, -.004, .052) @ rot(thumb * turn[0], "Y") @ rot(turn[1], "X") @ rot(-thumb * 20), (.043, .038), .0245, (4, grip[0]), .0118)


JOIN = .250                                                                 # how far from his middle a shoulder turns
LEN = {"upper": (.322, .310), "lower": (.250, .325)}                        # from the shoulder to the elbow, from there to the wrist
CX, CY = -.848, .530                                                        # on which side of an arm its cable runs


def shoulder(side, kind):
    """What of an arm belongs to the drum: a washer of cream clay and a short neck."""
    q = 1. if kind == "upper" else .90; me, jo = metal(), redder(); O = frame((side * (R - .004), 0, SHOULDER[kind]), (side, 0, 0), (0, 0, 1)); turned("shoulder washer", [(0, 0), (.050 * q, 0), (.0585 * q, .004), (.0590 * q, .012), (.0540 * q, .0215), (.0440 * q, .0240), (.0385 * q, .0200), (.0370 * q, .0130), (0, .0130)], s.potclay((228, 204, 168), "washer clay", .6, .5, .5, 0.), O, .004, .0006, side, 90)


def tongue():
    """The half of a shoulder that turns in the drum: a flat tongue with a round eye (here), its foot in the washer. z looks out of the drum, y is the axle of the hinge."""
    jo = redder(); turned("foot of the tongue", [(0, -.0655), (.0300, -.0655), (.0300, -.0560), (.0262, -.0525), (0, -.0515)], jo, None, .0022, .0003, 2, 60); loft("tongue", [(-.0560, .0225, .0112), (-.0300, .0205, .0112), (.0020, .0200, .0110)], jo, None, .0018, 7.); lathe("eye of the tongue", [(0, -.0110), (.0335, -.0110), (.0335, .0110), (0, .0110)], jo, frame((0, 0, 0), (0, 1, 0), (0, 0, 1)), .0015, None if k.LIGHT else 72)


def fork(kind):
    """The other half: two cheeks that hold the eye (here) between them, a block that keeps them apart, and the socket the arm is fixed in. z runs along the arm, y is the axle. A shoulder is this hinge, turning in the drum: whatever he does, no part of it goes through another."""
    me, jo = metal(), redder(); Y, Z = Vector((0, 1, 0)), Vector((0, 0, 1)); loft("block in the fork", [(.0500, .0245, .0112), (.0620, .0205, .0112), (.0780, .0155, .0112)], jo, None, .0015, 6.)
    for sg in (1, -1):
        cast("cheek of the shoulder", Y * (sg * .0178), Y, Z, .0430, .070, .0180, .0060, .0042, me, .0032, False); screw(frame(Y * (sg * .0233), Y * sg, Z), .0265, jo, .0085, 31 * sg + 24 + 20 * (kind == "upper")); screw(frame(Vector((0, sg * .0219, .0570)), Y * sg, Z), .0062, s.brass(.5), .0034, 70 * sg)
    turned("socket of the arm", [(0, .0735), (.0300, .0735), (.0306, .0770), (.0306, .0920), (.0285, .0960), (.0285, .1040), (.0262, .1070), (0, .1070)], me, None, .0018, .0004, 3, 72)


def upper_arm(kind):
    """From the shoulder (here) to the elbow (along z). y is the axle of the elbow."""
    me, jo = metal(), redder(); l1 = LEN[kind][0]; I, Y, Z = Matrix(), Vector((0, 1, 0)), Vector((0, 0, 1)); E = Z * l1
    if kind == "upper":
        turned("arm", [(0, .0960), (.0205, .0960), (.0208, .114), (.0215, .132), (.0186, .144), (.0182, l1 - .124), (.0235, l1 - .120), (.0240, l1 - .100), (.0215, l1 - .096), (.0310, l1 - .091), (.0325, l1 - .086), (.0325, l1 - .070), (.0270, l1 - .062), (0, l1 - .060)], me, I, .0018, .0004, 1, 72)
    else: turned("arm", [(0, .0960), (.0240, .0960), (.0240, .112), (.0250, l1 - .110), (.0262, l1 - .104), (.0305, l1 - .100), (.0305, l1 - .092), (.0280, l1 - .089), (.0330, l1 - .085), (.0330, l1 - .068), (.0270, l1 - .061), (0, l1 - .059)], me, I, .0018, .0004, 1, 72)
    ring = RING[kind]; lathe("clamp", [(.0170, ring - .0085), (.0278, ring - .0085), (.0278, ring + .0085), (.0170, ring + .0085)], me, I, .0015, None if k.LIGHT else 60); ear(ring, .0260); plug(ring - .0440, .0360, True)
    for sg in (1, -1): cast("elbow cheek", E + Y * (sg * .0215), Y, -Z, .0420, .060, .0130, .0075, .0065, jo, .0030, False); screw(frame(E + Y * (sg * .0285), Y * sg, Z), .0255, me, .0085, 48 * sg + 20)


def forearm(kind):
    """From the elbow (here) to the wrist (along z). y is the axle of the elbow."""
    me, jo = metal(), redder(); l2 = LEN[kind][1]; I, e = Matrix(), l2 - .012; cast("elbow tongue", (0, 0, 0), (0, 1, 0), (0, 0, 1), .0355, .060, .0255, .0125, .0125, me, .0025, False)
    turned("forearm", [(0, .046), (.0270, .046), (.0335, .052), (.0335, .062), (.0290, .065), (.0290, .083), (.0318, .086), (.0318, .094), (.0225, .100), (.0218, e - .066), (.0222, e - .050), (.0262, e - .046), (.0268, e - .008), (.0225, e), (0, e + .001)], me, I, .0018, .0004, 4, 72); lathe("band", [(.0200, e - .0665), (.0278, e - .0665), (.0278, e - .0525), (.0200, e - .0525)], me, I, .0015, None if k.LIGHT else 60); ear(e - .0595, .0265); plug(e - .0235, .0350, False); lathe("neck of the wrist", [(0, e - .002), (.0125, e - .002), (.0115, l2), (0, l2)], jo, I, .001)


def plug(z, r, up):
    """Where a cable begins or ends: a brass plug soldered to the arm, its mouth up the arm or down."""
    lathe("plug of the cable", [(0, 0), (.0070, 0), (.0086, .0020), (.0086, .0245), (.0074, .0265), (0, .0265)], s.brass(.45), T(CX * r, CY * r, z) @ rot(0 if up else 180, "X"), .001, 10 if k.LIGHT else 32)


RING = {"upper": .134, "lower": .128}                                       # the clamp its cable comes through first


def ear(z, r0): box("cable ear", (.017, .026, .017), metal(), frame((CX * (r0 + .006), CY * (r0 + .006), z), (0, 0, 1), (CX, CY, 0)), .003)


SHAPES = {"hold": dict(curl=(8, 10, 8), spread=3, turn=(38, 30), grip=(34, 0)), "flat": dict(curl=(-2, 4, 6), spread=6, turn=(52, -4), grip=(16, 0)), "fist": dict(curl=(84, 86, 74), spread=1, turn=(22, 62), grip=(44, 0)), "hang": dict(curl=(20, 26, 18), spread=4, turn=(44, 22), grip=(24, 0)), "open": dict(curl=(4, 6, 6), spread=9, turn=(52, 6), grip=(-12, 0))}
ARMS = ((1, "lower"), (-1, "lower"), (-1, "upper"), (1, "upper"))           # the order everything about his arms is told in
NECK = Vector((0, -.006, 1.352))                                            # where his head turns


def parts():
    """What he is put together from, each a thing of its own: a puppet, not a statue. His hands are changed for others when they hold something else, as one does with puppets."""
    with prop("scrappy body"):
        body(); back(); [shoulder(*q) for q in ARMS]; lathe("neck", [(0, 1.316), (.0345, 1.316), (.0330, 1.322), (.0325, 1.376), (0, 1.376)], s.plain((46, 34, 27), .55, "neck leather"), None, .001)
    with prop("scrappy fork"): frame_and_fork()
    with prop("scrappy wheel"): wheel()
    for kind in LEN:
        with prop(f"scrappy tongue, {kind}"): tongue()
        with prop(f"scrappy fork of the arm, {kind}"): fork(kind)
        with prop(f"scrappy arm, {kind}"): upper_arm(kind)
        with prop(f"scrappy forearm, {kind}"): forearm(kind)
    for name, how in SHAPES.items():
        for side in (1, -1):
            with prop(f"scrappy hand, {name} {'left' if side > 0 else 'right'}"): hand(Matrix.Scale(1.08, 4), metal(), -side, **how)
    with prop("double on a plate"): plate(Matrix()); double(T(0, 0, .0098) @ rot(8)); flag(T(0, 0, .1703) @ rot(33), .221)
    for name, bites in (("bitten", BITES[:2]), ("half", BITES[:4]), ("last bite", BITES)):
        with prop(f"double on a plate, {name}"): plate(Matrix()); double(T(0, 0, .0098) @ rot(8), bites); crumbs(len(bites))
    with prop("empty plate"): plate(Matrix()); crumbs(9)


def face_part(mood):
    name = f"scrappy head, {mood}"
    if name not in k._props:
        with prop(name): head(T(0, -.024, .128), mood)
    return name


def hinge(side, u, n):
    """Which way the axle of a shoulder lies: square to the arm and to the line out of the drum, so that the tongue turns in the drum and the fork on the tongue. u: along the arm; n: the axle of the elbow, for an arm that points straight out."""
    x = Vector((side, 0, 0)); a = x.cross(u); return a.normalized() if a.length > .04 else (n - x * n.dot(x)).normalized()


def solve(arms, head=(2., TIP, 0.), mood="glad", roll=0., steer=STEER):
    """A pose: for each arm (wrist, which way the elbow points, fingers, palm, shape of the hand); head: turned, bowed, tipped. Gives every part and its place."""
    out = [("scrappy body", Matrix()), ("scrappy fork", rot(steer)), ("scrappy wheel", rot(steer) @ AXLE @ rot(roll)), (face_part(mood), T(*NECK) @ rot(head[0]) @ rot(head[1], "X") @ rot(head[2], "Y"))]; cables = []
    for (side, kind), (wrist, to, fingers, palm, shape) in zip(ARMS, arms):
        J, W = Vector((side * JOIN, 0, SHOULDER[kind])), Vector(wrist); l1, l2 = LEN[kind]; d = W - J
        if d.length > (l1 + l2) * .998: W = J + d * ((l1 + l2) * .998 / d.length); d = W - J                       # he cannot reach further than his arms are long
        to = Vector(to); n = to.cross(d).normalized(); E = elbow(J, W, l1, l2, to); U, F = frame(J, E - J, n), frame(E, W - E, n); H = frame(W, fingers, -Vector(palm)); u = (E - J).normalized(); y = hinge(side, u, n); out += [(f"scrappy tongue, {kind}", frame(J, (side, 0, 0), y)), (f"scrappy fork of the arm, {kind}", frame(J, u, y)), (f"scrappy arm, {kind}", U), (f"scrappy forearm, {kind}", F), (f"scrappy hand, {shape} {'left' if side > 0 else 'right'}", H)]; cables.append((U, F))
    return out, cables


def flow(pts, steps=8):
    """A line that runs smoothly through points that do not stand evenly (centripetal Catmull-Rom, the same curve the browser draws): no corners where a long stretch meets a short one."""
    P = [np.array(p, float) for p in pts]; Q = [2 * P[0] - P[1], *P, 2 * P[-1] - P[-2]]; out = []
    for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]):
        u, v, w = (max(1e-4, np.linalg.norm(q - p) ** .5) for p, q in ((a, b), (b, c), (c, d))); m = (b - a) / u - (c - a) / (u + v) + (c - b) / v; n = (c - b) / v - (d - b) / (v + w) + (d - c) / w; m, n = m * v, n * v
        out += [b + m * t + (3 * (c - b) - 2 * m - n) * t * t + (2 * (b - c) + m + n) * t ** 3 for t in (j / steps for j in range(steps))]
    return [tuple(q) for q in (*out, P[-1])]


def cable_line(i, U, F, A=None):
    """The cable of arm i: out of its plug below the shoulder, through the ear on the clamp, round the outside of the elbow on an arc that no bend can flatten, through the ear at the wrist and into the other plug. It hangs on nothing but the arm, so no pose can pull it through him."""
    side, kind = ARMS[i]; l1, l2 = LEN[kind]; e, z = l2 - .012, RING[kind]; u, f = (lambda x, y, z: U @ Vector((x, y, z))), (lambda x, y, z: F @ Vector((x, y, z))); E = F.translation; on, off = u(-.0660, .004, l1 - .004) - E, f(-.0660, .004, .004) - E; mid = (on + off).normalized(); arc = [E + .0675 * q.normalized() for q in (on + mid * .0675, mid, off + mid * .0675)]
    return flow([u(CX * .0360, CY * .0360, z - .026), u(CX * .0360, CY * .0360, z), u(CX * .0370, CY * .0370, z + .016), u(-.052, .010, (z + l1) * .5), E + on, *arc, E + off, f(CX * .057, CY * .057, .085), f(CX * .038, CY * .038, e - .125), f(CX * .0350, CY * .0350, e - .0595), f(CX * .0350, CY * .0350, e - .040)], 4 if k.LIGHT else 8)


def assemble(spec, M=None):
    """Put him together in one pose, somewhere."""
    M = M or Matrix(); out, cables = solve(**spec); [place(n, M @ Q) for n, Q in out]
    for i, (U, F) in enumerate(cables): pipe("arm cable", cable_line(i, U, F), .0062, brown(), M, curve=False, sides=None if k.LIGHT else 16)


# ---- what he serves ----

def crumb(a, z, n):
    """Mince: lumps of every size, none of them in a row."""
    r = np.random.default_rng(n); o = 0
    for _ in range(26): f = r.integers(14, 95); o = o + np.sin(f * a + r.uniform(0, 6.28) + r.uniform(-1, 1) * f * 9 * z) * np.sin(r.uniform(120, 900) * z + r.uniform(0, 6.28) + 2 * np.sin(r.integers(2, 9) * a))
    return o / 3.6


TILT = T(.0030, -.0035, .0012) @ rot(3.0, "X") @ rot(2.2, "Y")                   # nobody puts the lid on straight
THUMBS = ((-64, 52, .25, .0115), (-22, 60, .19, .0085), (52, 54, .24, .0105), (150, 56, .26, .0115), (-150, 50, .22, .0095), (102, 62, .18, .0080))      # where it was held: degrees round, degrees from the top, how wide, how deep


def thumbed(P):
    """The dents of two hands in the lid of the bun."""
    if k.SIMPLE: return P
    c = np.array((0, 0, .085)); d = P - c; far = np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9; u = d / far; deep = 0
    for w, top, wide, much in THUMBS: w, top = math.radians(w), math.radians(top); q = np.arccos(np.clip(u @ np.array((sin(top) * cos(w), sin(top) * sin(w), cos(top))), -1, 1)) / wide; deep = deep + much * (np.exp(-q ** 3 * 1.2) - .30 * np.exp(-((q - 1.32) / .24) ** 2))
    P = P - u * np.asarray(deep)[..., None] * np.clip((P[..., 2:] - .100) / .012, 0, 1); w = np.arctan2(P[..., 1], P[..., 0]); r = np.hypot(P[..., 0], P[..., 1]); up = np.clip((P[..., 2] - .100) / .05, 0, 1); return P + np.stack([0 * r, 0 * r, up * (.0050 * np.sin(w + .8) * r / .1 + .0022 * np.sin(2 * w + 2.1) * (r / .1) ** 2)], -1)      # higher on one side: it was rolled in two hands


def pressed(P, M_=None):
    """The lid again, with a little bed for every seed and the marks of a modelling tool round its lower edge."""
    P = thumbed(P)
    if k.LIGHT: return P
    for p, _ in SEEDS_: q = np.linalg.norm(P - p, axis=-1, keepdims=True) / .0060; P = P - np.array((0, 0, 1.)) * (.0021 * np.exp(-q ** 4 * 1.1) - .0008 * np.exp(-((q - 1.3) / .30) ** 2))
    w, r, q = np.arctan2(P[..., 1], P[..., 0]), np.hypot(P[..., 0], P[..., 1]), random.Random(4); a = 0.
    while a < 2 * pi - .10:
        d = ((w - a + pi) % (2 * pi) - pi) * .11; z = .1035 + q.uniform(-.0012, .0024); f = q.uniform(.0018, .0040) * np.exp(-(d / q.uniform(.0030, .0046)) ** 4) * np.exp(-((P[..., 2] - z) / .0052) ** 2) * (r > .09); P = P - np.stack([np.cos(w) * f, np.sin(w) * f, 0 * f], -1); a += q.uniform(.11, .27)
    return P


def seeds(M, bites=()):
    """Sesame: thirty-odd grains of pale clay, pressed in one by one."""
    r, g = random.Random(8), Bag(); n, m = (4, 5) if k.LIGHT else (12, 18)
    for C, N in SEEDS_:
        if bitten(C[:2], bites): continue
        A = frame(C - N * (0 if k.LIGHT else .0007), N, (cos(r.uniform(0, 6)), sin(r.uniform(0, 6)), .01)); b, c = np.meshgrid(np.linspace(0, 2 * pi, m + 1), np.linspace(0, pi, n)); long = r.uniform(.0042, .0060); thin = 1 - .30 * np.cos(c); P = np.stack([long * .56 * thin * np.sin(c) * np.cos(b), long * np.cos(c), long * .40 * np.sin(c) * np.sin(b)], -1); A = np.array(A); P = P @ A[:3, :3].T + A[:3, 3]; g.grid(P, np.stack([b, c], -1) * .004, r.random(), close=True, flip=True)
    g.done("sesame", s.plain((240, 220, 172), .55, "sesame"), M)


def sown():
    """Where the seeds lie on the lid, and which way is up there."""
    r, done, out = random.Random(8), [], []; up = lambda p: np.interp(np.linalg.norm(p), (0, .030, .060, .088, .106), (.1613, .1603, .1558, .1448, .1278))
    while len(done) < 32:
        w, q = r.uniform(0, 2 * pi), .096 * math.sqrt(r.random()); p = np.array((q * cos(w), q * sin(w)))
        if any(np.linalg.norm(p - o) < .0140 for o in done) or q < .012: continue
        done.append(p); C, X, Y = (thumbed(np.array((*(p + o), up(p + o)))) for o in ((0, 0), (.003, 0), (0, .003))); N = np.cross(X - C, Y - C); out.append((C, N / np.linalg.norm(N)))
    return out


SEEDS_ = sown()
def rings_of(bites): return [(x + d * cos(q), y + d * sin(q), r) for x, y in bites for d, q, r in ((0, 0, .046), *((.030, i * 1.05 + 9 * x, .0225) for i in range(6)))]
def bitten(p, bites):
    """Is this spot gone, or so near the edge of a bite that a seed would hang in the air?"""
    c = np.array(LAST); e = np.asarray(p) - c; far = np.linalg.norm(e) + 1e-9; u = e / far
    for x, y, r in rings_of(bites):
        o = np.array((x, y)) - c; along = u @ o; h = o @ o - along ** 2
        if h < r * r and along > 0 and far > along - math.sqrt(r * r - h) - .005: return True
    return False


def double(M, bites=()):
    """The double, as on the slide: two of everything, tall, and a toasted bun that somebody brushed with egg."""
    was = set(k._here[0].objects); bun, meat, cheese = s.brioche(), s.plain((116, 70, 48), .62, "patty"), s.plain((240, 164, 38), .46, "cheese"); a = np.linspace(0, 2 * pi, (24 if k.LIGHT else 420) + 1)
    def round_(name, line, mat, r, n, rough=0., wob=.0016, v=None, press=None, at=Matrix()):
        L, q = (np.array(line, float), None) if k.LIGHT else rounded(line, r, .0012); L[:, 0] = np.maximum(L[:, 0], 0); g = (wavy(a[None], L[:, 1:] * 9, n) * wob + (rough * crumb(a, L[:, 1:] + L[:, :1] * .6, n) if not k.LIGHT else 0)) * np.clip(L[:, :1] / .05, 0, 1); rr = L[:, :1] + g; hgt = np.repeat(L[:, 1:], len(a), 1) + (.5 * rough * np.sin(31 * a + 400 * L[:, :1]) * np.clip(L[:, :1] / .07, 0, 1) ** 2 if not k.LIGHT else 0); lo, hi = v or (L[:, 1].min(), L[:, 1].max()); P = np.stack([rr * np.cos(a), rr * np.sin(a), hgt], -1); skin(name, press(P) if press else P, mat, M @ at, np.stack(np.broadcast_arrays(a[None] * .1, L[:, 1:] - lo), -1))
    round_("bun, below", [(0, 0), (.096, 0), (.108, .006), (.111, .016), (.107, .026), (0, .027)], bun, .005, 1, .0002, .0042, v=(0, .060)); round_("bun, above", [(0, .097), (.100, .097), (.1115, .102), (.1125, .112), (.106, .128), (.088, .145), (.060, .156), (.030, .1605), (0, .1615)], bun, .008, 2, .0002, .0034, v=(.092, .1615), press=pressed, at=TILT); None if k.SIMPLE else seeds(M @ TILT, bites)
    for z, n in ((.0255, 3), (.0560, 5)): round_("patty", [(0, z), (.097, z), (.1065, z + .006), (.1085, z + .014), (.1050, z + .024), (.096, z + .027), (0, z + .027)], meat, .006, n, .0024, .0034)
    for z, turn, n in ((.0530, 24, 1), (.0835, 68, 2)):                       # a square slice on a round patty: what sticks out has gone soft and hangs
        m = 9 if k.LIGHT else 150; t = np.linspace(-1, 1, m); X, Y = np.meshgrid(t, t); S_ = np.clip((np.maximum(np.abs(X), np.abs(Y)) - .90) / .10, 0, 1); h = .0945; c = .05; X, Y = X * (1 + .034 * np.sin(5.2 * Y + 3 * n) + .026 * np.sin(11 * Y + n)), Y * (1 + .034 * np.sin(4.7 * X + n) + .026 * np.sin(9 * X + 2 * n)); X, Y = X * np.sqrt(1 - c * Y * Y / 2) * h, Y * np.sqrt(1 - c * X * X / 2) * h; r = np.hypot(X, Y) + 1e-9; q = np.maximum(r - .1000, 0); bend = np.clip(q / .010, 0, 1); rr = np.where(q > 0, .1000 + .0108 * np.sin(bend * pi / 2) + .06 * np.maximum(q - .010, 0), r); dz = np.where(q > 0, -.0085 * (1 - np.cos(bend * pi / 2)) - .96 * np.maximum(q - .010, 0), 0); w = np.arctan2(Y, X)
        P = np.stack([rr * np.cos(w), rr * np.sin(w), z + .0026 + dz + .0008 * np.sin(5 * w + n)], -1); out = np.stack([np.cos(w) * np.sin(bend * pi / 2), np.sin(w) * np.sin(bend * pi / 2), np.cos(bend * pi / 2)], -1); Q = P - np.stack([np.cos(w) * .0026 * bend, np.sin(w) * .0026 * bend, .0026 * (1 - bend)], -1); f_ = np.sqrt(1 - S_ ** 2)[..., None]; thick = ((.0026 + .0034 * bend) if k.LIGHT else (.0034 + .0042 * bend + .0011 * np.sin(23 * X / h + 9 * Y / h + n) * bend))[..., None]; P, Q = Q + out * thick * (.5 + .5 * f_), Q + out * thick * (.5 - .5 * f_); g = Bag(); g.grid(P, np.stack([X, Y], -1), .5)
        if not k.LIGHT:
            g.grid(Q, np.stack([X, Y], -1), .5, flip=True)
            for p_, q_, f in ((P[0], Q[0], True), (P[-1], Q[-1], False), (P[:, 0], Q[:, 0], False), (P[:, -1], Q[:, -1], True)): g.grid(np.array([p_, q_]), np.zeros((2, m, 2)), .5, flip=f)
        g.done("cheese", cheese, M @ rot(turn))
    for i, q in enumerate((.3, 1.5, 2.7, 3.9, 5.2)): turned("pickles", [(0, 0), (.029, 0), (.031, .0015), (.0305, .0042), (.028, .0050), (0, .0046)], s.plain((126, 130, 44), .30, "pickles"), M @ T(.073 * cos(q), .073 * sin(q), .0862) @ rot(3 * (-1) ** i, "X"), .001, .0008, i, 60)
    for r, x, y, zz in ((.094, .006, .002, .0912), (.082, -.014, .010, .0922), (.070, .008, -.014, .0918)): turned("onion", [(r - .010, 0), (r, 0), (r + .0012, .0025), (r, .0052), (r - .010, .0052), (r - .0108, .0026), (r - .010, 0)], s.plain((138, 44, 92), .26, "onion ring"), M @ T(x, y, zz), .001, .0014, int(r * 1000), 110)
    if bites: eat({o for o in k._here[0].objects} - was, M, bites)


LAST = (-.052, .018)                                                        # the last of it is left about here
BITES = [(.118, -.030), (.112, .046), (.066, -.100), (.064, .104), (.062, .006), (.012, -.090), (.010, .085)]


def eat(things, M, bites):
    """Bites: whatever is inside one is pushed back to its edge, as a thumb does it with clay. Seen from the last mouthful, so that nothing folds over."""
    rings = rings_of(bites); I, c = M.inverted(), np.array(LAST)
    for o in things:
        if o.type != "MESH": continue
        A = np.array(I @ o.matrix_basis); B = np.linalg.inv(A); me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); w = v.reshape(-1, 3).astype(float) @ A[:3, :3].T + A[:3, 3]; d = w[:, :2] - c; far = np.linalg.norm(d, axis=1) + 1e-9; u = d / far[:, None]; most = np.full(len(w), 9.)
        for x, y, r in rings:
            e = np.array((x, y)) - c; along = u @ e; h = e @ e - along ** 2; hit = (h < r * r) & (along > 0); most = np.where(hit, np.minimum(most, along - np.sqrt(np.maximum(r * r - h, 0))), most)
        w[:, :2] = c + u * np.minimum(far, np.maximum(most, .004))[:, None]; me.vertices.foreach_set("co", (w @ B[:3, :3].T + B[:3, 3]).astype(np.float32).ravel()); me.normals_split_custom_set([(0, 0, 0)] * len(me.loops)); me.update()      # the light falls on the new shape


def crumbs(n):
    """What is left beside it."""
    r = random.Random(n); g = Bag(); [g.box([r.uniform(.003, .0085) for _ in range(3)], T(r.gauss(.055, .035), r.gauss(0, .055), .0125) @ rot(r.uniform(0, 360)) @ rot(r.uniform(-30, 30), "X"), .0012, 1) for _ in range(3 * n)]; g.done("crumbs", s.plain((206, 140, 78), .8, "crumbs"))


def plate(M): turned("plate", [(0, 0), (.098, 0), (.104, .0015), (.122, .008), (.190, .0285), (.1985, .0320), (.2000, .0345), (.1970, .0365), (.188, .0345), (.120, .0140), (.104, .0105), (0, .0095)], s.china((236, 234, 228)), M, .002, .0005, 3, 200)


def flag(M, long=.34):
    """Reliaburger's own: a white sleeve on a stick, and a swallowtail."""
    pipe("skewer", [(0, 0, -.06), (0, 0, long)], .0038, s.pine(), M, curve=False, sides=8 if k.LIGHT else 20); w, h = .136, .088; z0 = long - h - .002; lathe("flag sleeve", [(.0036, z0 - .001), (.0052, z0 - .001), (.0052, z0 + h + .001), (.0036, z0 + h + .002), (0, z0 + h + .002)], s.plain((238, 234, 224), .6, "paper sleeve"), M, 0, None if k.LIGHT else 28); nu, nv = (5, 3) if k.LIGHT else (60, 31); u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); far = w * (1 - .22 * (1 - np.abs(2 * v - 1))); g = Bag(); g.grid(np.stack([.004 + u * far, .006 * np.sin(5.2 * u + .8 * v) * u, z0 + h * v - .004 * u * u], -1), np.stack([u * w, v * h], -1), .5); o = g.done("flag", s.potclay((202, 84, 28), "flag clay", .6, .2, .5), M); m = o.modifiers.new("thick", "SOLIDIFY"); m.thickness = .0018


def serving(big=1., mood="glad"):
    """As on the slide: the two lower hands hold the plate, the upper right one plants the flag, the last arm hangs."""
    P = Vector((-.335, -.545, .792)) if big > 1.1 else Vector((-.300, -.500, .792)); z = P.z + .1703 * big; arms = []
    for f, to in (((-.86, -.50, 0), (.55, -.35, -.9)), ((.55, -.83, 0), (-.7, .5, -1.))): f = Vector(f).normalized(); arms.append((P - f * (.233 + .072 * big) + Vector((0, 0, -.0142)), to, f, (0, 0, 1), "flat"))      # the fingertips under the foot of the plate
    f, p = Vector((-.80, -.56, .12)).normalized(), Vector((.57, -.82, 0)).normalized(); arms.append((Vector((P.x, P.y, z + .054 * big)) - f * .0983 - p * .0292, (-1., .55, -.7), f, p, "fist"))
    arms.append(((.404, -.060, .616), (.5, .87, 0), (-.24, -.17, -.95), (-.78, .62, .0), "hang")); return dict(arms=arms, mood=mood), P


def pose(mood="glad", big=1.25, M=None):
    if "scrappy body" not in k._props: parts()
    M = M or Matrix(); spec, P = serving(big, mood); assemble(spec, M); place("double on a plate", M @ T(*P), big)


def build():
    parts(); room("Scrappy"); pose(big=1., M=T(7.95, 9.60, LOW) @ rot(34)); import act; [place(n, M, act.BIG) for n, M in (("double on a plate", act.raw(act.ONE)), ("double on a plate, half", act.raw(act.TWO)), ("double on a plate", act.raw(act.GRILL)))]
