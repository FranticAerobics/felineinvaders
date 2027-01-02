# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Fire, the way it is made on a table with two hands: every flame is a fat slab of yellow clay, pulled to a soft tip; a strip of orange is pressed onto its middle and a smaller one of red onto that, both dragged upwards with a thumb; the logs are rolled sausages with bark scratched into them and a swirl at the cut end; the embers are squashed lumps; the stones are two greys that were not kneaded through.

Nothing here is a flat cut-out or a see-through flame. A flame has a front, a back and a thickness, and what belongs together is pressed together: the seams are smoothed, not hidden.
"""
import math, random
from math import cos, sin, pi
import bpy
import numpy as np
from mathutils import Vector, noise
import kit as k
import stuff as s
from kit import T, rot, Bag

WIDE = ([0, .03, .09, .18, .30, .42, .55, .68, .80, .90, .97, 1], [0, .40, .70, .92, 1., .97, .84, .66, .49, .36, .24, 0])                                      # half the width of a flame, from its foot to its tip


class Tongue:
    """One lump of a flame. foot: where it starts, across and up. lean: how far its tip has gone across. bend: how it sways on the way. thick: against its width."""
    def __init__(self, h, w, foot=(0, 0), lean=0., bend=0., ph=0., thick=.46, out=0.): self.h, self.w, self.foot, self.lean, self.bend, self.ph, self.thick, self.out = h, w, foot, lean, bend, ph, thick, out
    def mid(self, u): return self.foot[0] + self.lean * u ** 1.7 + self.bend * self.w * np.sin(5.4 * u + self.ph) * u
    def wide(self, u): return self.w * np.interp(u, *WIDE)
    def deep(self, u): return np.maximum(self.w * self.thick * np.interp(u, *WIDE) ** .62, 0)
    def front(self, u): return self.out * (1 - .6 * u)

    def skin(self, rows, cols):
        u = (1 - np.cos(np.linspace(0, pi, rows))) / 2; a = np.linspace(0, 2 * pi, cols + 1); w, d = self.wide(u)[:, None], self.deep(u)[:, None]; fat = lambda q: np.sign(q) * np.abs(q) ** .82                                                # not an ellipse: a slab with round edges
        return np.stack([self.mid(u)[:, None] + w * fat(np.cos(a)), self.front(u)[:, None] - d * fat(np.sin(a)), np.repeat((self.foot[1] + self.h * u)[:, None], cols + 1, 1)], -1), u, a

    def told(self, p):
        """For a spot: how far it is inside this lump (1 in the middle line, 0 at the rim), how high up (0 to 1), and where across (-1 to 1)."""
        u = np.clip((p[:, 2] - self.foot[1]) / self.h, 0, 1); s = (p[:, 0] - self.mid(u)) / (self.wide(u) + .12 * self.w); return np.clip(1 - np.abs(s), 0, 1) * np.interp(u, [0, .10, .30, .62, .86, 1], [.55, .85, 1., .86, .30, 0]), u, np.clip(s, -1.2, 1.2)


def pressed(lumps, grain):
    """Several lumps become one piece of clay: pressed together, the seams smoothed with a thumb."""
    v, f, c = [], [], 0
    for t in lumps: P, *_ = t.skin(40, 28); a, b = P.shape[0], P.shape[1] - 1; P = P[:, :-1]; w = np.arange(a * b).reshape(a, b); q = np.roll(w, -1, 1); v.append(P.reshape(-1, 3)); f.append(np.stack([w[:-1], q[:-1], q[1:], w[1:]], -1).reshape(-1, 4) + c); c += a * b
    me = bpy.data.meshes.new("lumps"); me.from_pydata(np.concatenate(v).tolist(), [], np.concatenate(f).tolist()); me.update(); o = bpy.data.objects.new("lumps", me); sc = bpy.data.scenes.new("pressing"); sc.collection.objects.link(o); m = o.modifiers.new("one piece", "REMESH"); m.mode = "VOXEL"; m.voxel_size = grain; layer = sc.view_layers[0]; layer.update(); e = o.evaluated_get(layer.depsgraph); r = e.to_mesh()
    V = np.empty(len(r.vertices) * 3); r.vertices.foreach_get("co", V); V = V.reshape(-1, 3); F = np.array([p.vertices[:] for p in r.polygons if len(p.vertices) == 4], int); e.to_mesh_clear(); bpy.data.scenes.remove(sc); bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); many = np.maximum(np.bincount(E[:, 0], minlength=len(V)), 1)[:, None]
    for _ in range(max(3, round(.011 / grain))): V = V * .45 + .55 * np.stack([np.bincount(E[:, 0], V[E[:, 1], i], len(V)) for i in range(3)], 1) / many
    return V, F


def turned_out(V, F):
    """The direction every spot looks in."""
    P = V[F]; n = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]); return (lambda N: N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12))(np.stack([np.bincount(F.ravel(), np.repeat(n[:, i], 4), len(V)) for i in range(3)], 1))


def dented(V, N, seed, much, size):
    """Thumbs and a table: soft dents, no two alike."""
    return V + N * (much * np.array([noise.noise(Vector(p) / size + Vector((seed * 3.1, seed, 0))) + .5 * noise.noise(Vector(p) / size * 2.3 + Vector((0, seed * 1.7, 5))) for p in V]))[:, None]


def smeared(V, N, lumps, seed):
    """The strips of orange and red: real layers, a millimetre or two thick, with a torn edge that runs up the flame, and the furrows a thumb leaves. Gives the spots, and for every spot how red it is."""
    tell = [t.told(V) for t in lumps]; best = np.argmax([a for a, *_ in tell], 0); pick = lambda i: np.choose(best, [q[i] for q in tell]); inside, u, across = pick(0), pick(1), pick(2); side = np.where(N[:, 1] < 0, 0., 7.); Q = np.stack([across * 2.6 + best * 5.3 + seed, u * 1.25, side], 1)
    many = lambda f, o: np.array([noise.noise(Vector((a * f, b * f ** .62, c + o))) for a, b, c in Q]); tear, comb, slow = many(1.5, 0), many(4.6, 3), many(.7, 11); edge = lambda x, a, w: np.clip((x - a) / w + .5, 0, 1); e = inside + .30 * tear + .05 * comb; orange, red = edge(e, .34, .13), edge(e + .20 * slow, .62, .16); red = red * orange
    thumb = np.zeros(len(V)); R = np.random.default_rng(int(seed * 100) + 3)
    for i in range(len(lumps)):                                              # and then the thumb itself, three to five times up the middle, each time pushing a little clay to its rim
        for side_ in (0., 7.):
            for u0 in np.linspace(.13, .66, 5 if lumps[i].h > .45 else 4 if lumps[i].h > .25 else 3): far = np.hypot((across - R.uniform(-.24, .24)) / R.uniform(.34, .48), (u - u0 - R.uniform(-.03, .03)) / R.uniform(.058, .078)); thumb += ((best == i) & (side == side_)) * (-np.exp(-far ** 2 * 1.1) + .42 * np.exp(-((far - 1.45) / .36) ** 2))
    return V + N * (.0036 * orange + .0040 * red + .0078 * thumb + (.0009 * comb + .0006 * many(9.5, 5)) * (.4 + .6 * orange))[:, None] * np.clip(lumps[0].w / .08, .5, 1.3), .5 * orange + .5 * red, u


def flame(M, h, w, seed=0, horns=(), lean=0., bend=.16, name="clay fire"):
    """A flame, its foot at M, flat side to the y axis. h: how tall, w: half as wide as it is. horns: smaller flames pressed into its side, each (across in w, foot in h, tall in h, wide in w, lean in w, how far in front in w)."""
    q = random.Random(seed * 13 + 5); lumps = [Tongue(h, w, lean=lean * w, bend=bend, ph=q.uniform(0, 6))] + [Tongue(h * b[2], w * b[3], (w * b[0], h * b[1]), b[4] * w, bend, q.uniform(0, 6), .52, -w * (b[5] if len(b) > 5 else .0)) for b in horns]; g = Bag()
    if k.SIMPLE:
        for t in lumps: P, u, a = t.skin(6, 6); g.grid(P, np.stack(np.broadcast_arrays(np.zeros((1, len(a))), u[:, None]), -1), None, close=True)
        return g.done(name, s.clayfire(), M)
    V, F = pressed(lumps, .009 if k.LIGHT else max(.0022, min(.0032, h / 110))); N = turned_out(V, F); V = dented(V, N, seed, min(.0042, w * .05), .034); N = turned_out(V, F); V, hot, high = smeared(V, N, lumps, seed * 2.37); N = turned_out(V, F)
    g.add(V, F, np.stack([hot, high], 1)[F.ravel()], N[F.ravel()], q.random()); return g.done(name, s.clayfire(), M)


def log(M, L, R, seed=0, name="clay log", kind=0):
    """A rolled sausage of brown clay, its middle at M, along z. The bark was scratched in with a tool, line by line; at the ends a strip of cream and grey was rolled up."""
    q = random.Random(seed * 7 + 3); n, m = (12, 18) if k.LIGHT else (150, 170); g = Bag(); z = np.linspace(-L / 2, L / 2, n); a = np.linspace(0, 2 * pi, m + 1); e = np.minimum(1, (L / 2 - np.abs(z)) / (R * .34)); end = .80 + .20 * np.sqrt(np.clip(1 - (1 - e) ** 2, 0, 1))
    A, Z = np.meshgrid(a, z); r = R * end[:, None] * (1 + .050 * np.sin(2 * A + 2.1 * Z / R * .3 + seed) + .035 * np.sin(3 * A - 1.3 * Z / R * .5 + 2 * seed) + .030 * np.sin(1.9 * Z / R + seed)); deep = np.zeros_like(r)
    if not k.LIGHT:
        for i in range(64):                                                  # scratches: short and long, each its own way, a ridge of pushed-up clay beside every one
            c, z0, l, d, by, wob, ph = q.uniform(0, 2 * pi), q.uniform(-.5, .5) * L, q.uniform(.10, .42) * L, q.uniform(.03, .085) * R, q.uniform(.045, .10), q.uniform(.02, .10), q.uniform(0, 6); off = (A - c - wob * np.sin(Z / R * 1.1 + ph) + pi) % (2 * pi) - pi; on = np.clip((l / 2 - np.abs(Z - z0)) / (.035 * L), 0, 1); deep += on * d * (-np.exp(-(off / by) ** 2) + .38 * np.exp(-((np.abs(off) - 2.0 * by) / (.8 * by)) ** 2))
        for i in range(3):                                                   # a knot or two
            c, z0 = q.uniform(0, 2 * pi), q.uniform(-.36, .36) * L; far = np.hypot(((A - c + pi) % (2 * pi) - pi) * R, (Z - z0) * .7) / (R * .34); deep += R * .10 * np.exp(-far ** 2) * np.cos(far * 5.5)
    r = r + deep * np.clip(e * 1.6, 0, 1)[:, None]; P = np.stack([r * np.cos(A), r * np.sin(A), Z], -1); g.grid(P, np.stack([A * R, Z], -1), None, 0, close=True)
    for side in (0, -1):                                                     # the cut end: a raised swirl
        rim = P[side]; t = np.linspace(1, 0, 3 if k.LIGHT else 46)[:, None, None]; sg = 1 if side else -1; C = rim.mean(0); D = C + (rim - C) * t; far = t[..., 0]; turn = (A[0][None] * sg / (2 * pi) + far * 3.1) % 1
        if not k.LIGHT: D[..., 2] += sg * R * (.060 * np.sin(pi * turn) ** .7 + .05 * (1 - far ** 2)) * np.clip((1 - far) * 9, 0, 1)
        g.grid(D, np.stack(np.broadcast_arrays(far * np.cos(A[0] * sg), far * np.sin(A[0] * sg)), -1) * .4 + (4. + seed % 7, 0), None, 1, flip=side == 0, close=True)
    return g.done(name, [s.bark(kind), s.swirl()], M)


def lay(a, b, R, seed=0, name="clay log"):
    """A log from a to b."""
    a, b = Vector(a), Vector(b); return log(T(*((a + b) / 2)) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4(), (b - a).length, R, seed, name)


def lump(g, M, r, seed, squash=(1., 1., .8), mat=0, rough=.22):
    """A ball rolled in the hand and set down hard."""
    if k.SIMPLE: k.ball("", r, None, M, squash, g, mat); return
    n, m = (7, 10) if k.LIGHT else (22, 34); t, a = np.linspace(.0001, pi - .0001, n), np.linspace(0, 2 * pi, m + 1); A, B = np.meshgrid(a, t); D = np.stack([np.sin(B) * np.cos(A), np.sin(B) * np.sin(A), -np.cos(B)], -1); k_ = np.array([[1 + rough * (noise.noise(Vector(p) * 1.15 + Vector((seed * 2.3, seed, 1))) + .45 * noise.noise(Vector(p) * 2.7 + Vector((seed, 4, seed * 1.9)))) for p in row] for row in D]); k_[:, -1] = k_[:, 0]; k_[0], k_[-1] = k_[0].mean(), k_[-1].mean(); P = D * k_[..., None] * r * np.array(squash); mm = np.array(M); P = P @ mm[:3, :3].T + mm[:3, 3]; g.grid(P, np.stack([A * r, B * r], -1) + seed * .7, None, mat, close=True)


def embers(spots, M=None, name="clay embers"):
    """Lumps of glowing and of burnt clay. spots: (x, y, z, size)."""
    g = Bag(); q = random.Random(len(spots))
    for i, (x, y, z, r) in enumerate(spots): lump(g, T(x, y, z) @ rot(q.uniform(0, 360)) @ rot(q.uniform(-35, 35), "X"), r, i, (q.uniform(.85, 1.2), q.uniform(.8, 1.1), q.uniform(.62, .85)), 0 if q.random() < .68 else 1, .30)
    return g.done(name, [s.clayember(), s.marbled((44, 38, 36), (84, 76, 72), "burnt clay")], M)


def stones(spots, name="clay stones"):
    """A row of round stones, each rolled from two greys. spots: (x, y, z, size)."""
    g = Bag(); q = random.Random(7 * len(spots))
    for i, (x, y, z, r) in enumerate(spots): lump(g, T(x, y, z) @ rot(q.uniform(0, 360)) @ rot(q.uniform(-9, 9), "X"), r, i + 50, (q.uniform(.90, 1.02), q.uniform(.78, .96), q.uniform(.56, .74)), 0, .24)
    return g.done(name, s.marbled())


def ring_of_stones(x, y, a, b, far, r, gaps=()):
    """Stones set down one beside the other round the front of a hearth: they touch, none of them sits in its neighbour."""
    w = np.linspace(-far, far, 800); P = np.stack([x + a * np.cos(w), y + b * np.sin(w)], 1); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; at, size = 0., r.uniform(.062, .080); spots = []
    while at < L[-1]: i = int(np.searchsorted(L, at)); any(abs(P[i, 1] - q) < size + .018 for q in gaps) or spots.append((P[i, 0], P[i, 1], .035 + .58 * size, size)); nxt = r.uniform(.050, .090); at += 1.07 * (size + nxt); size = nxt
    return stones(spots)


def candle(M, h, r, seed=0):
    """The flame of a candle: a bead of the same clay, rolled to a point."""
    g = Bag(); q = random.Random(seed); n, m = (9, 9) if k.LIGHT else (26, 25); u, a = np.linspace(0, 1, n), np.linspace(0, 2 * pi, m); wide = r * np.interp(u, *WIDE); sway = r * .35 * np.sin(4.4 * u + q.uniform(0, 6)) * u
    g.grid(np.array([[(cos(b) * w + o, sin(b) * w, v * h) for b in a] for v, w, o in zip(u, wide, sway)]), np.array([[(.15 + .75 * max(0, sin(pi * min(1, v * 1.5))) * (.5 + .5 * sin(3 * b)), .25 + .75 * v) for b in a] for v in u]), None, close=True); o = g.done("flame", s.clayfire(1.5), M); o.visible_shadow = False; return o

