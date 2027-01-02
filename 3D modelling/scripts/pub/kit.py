# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""What the pub is put together from: boards, blocks, turned things, pipes, letters. Every surface carries its own measure in metres (a UV map), so wood has its grain along the board and bricks are the size of bricks.

LIGHT = True builds the same things with fewer points, for the browser. SIMPLE = True (with LIGHT) goes all the way: a handful of sides, nothing smaller than a thumb, one colour each.
"""
import math, random
import bpy, numpy as np
from mathutils import Matrix, Vector
from plan import CUTS

LIGHT = SIMPLE = False
R = random.Random(7)
_here = [None]
_props = {}


def seed(n): R.seed(n)
def T(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def rot(a, axis="Z"): return Matrix.Rotation(math.radians(a), 4, axis)
def at(x=0, y=0, z=0, turn=0, tip=0, roll=0): return T(x, y, z) @ rot(turn) @ rot(tip, "Y") @ rot(roll, "X")


# ---- where things go ----

def room(name, parent=None):
    """Everything made from now on belongs to this room."""
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); (bpy.data.collections[parent] if parent else bpy.context.scene.collection).children.link(c)
    _here[0] = c; return c


def link(o): (_here[0] or bpy.context.scene.collection).objects.link(o); return o


class prop:
    """with prop("stool"): ... builds a thing once, away from the scene. place("stool", M) puts one down."""
    def __init__(self, name): self.name = name
    def __enter__(self): self.old = _here[0]; self.c = bpy.data.collections.new("prop " + self.name); _props[self.name] = self.c; _here[0] = self.c; return self.c
    def __exit__(self, *a): _here[0] = self.old


KINDS, _turn = {"table": ("table", "table, second", "table, third"), "burger plate": ("burger plate", "burger plate, second", "burger plate, third"), "paper cup": ("paper cup", "paper cup, no lid", "paper cup, green"), "windsor": ("windsor", "windsor, dark", "windsor, second", "windsor, pale", "windsor, dark, second", "windsor, pale, second", "windsor, third"), "windsor with arms": ("windsor with arms", "windsor with arms, dark"), "bar stool": ("bar stool, reel", "bar stool, dark", "bar stool, reel, teal", "bar stool", "bar stool, reel, mustard"), "beer mat": ("beer mat", "beer mat, red", "beer mat, blue", "beer mat, grey")}, {}
def place(name, M=None, scale=1.):
    if name in KINDS: _turn[name] = i = _turn.get(name, -1) + 1; name = KINDS[name][i % len(KINDS[name])]       # nothing here is served twice the same
    o = bpy.data.objects.new(name, None); o.instance_type = "COLLECTION"; o.instance_collection = _props[name]; o.empty_display_size = .05; link(o); o.matrix_world = (M or Matrix()) @ Matrix.Scale(scale, 4); return o


def left_out(name, mat=None):
    """What the simple house does without. The rest of the script still gets a thing in its hand."""
    me = bpy.data.meshes.new(name); mat and me.materials.append(mat); me.uv_layers.new(name="m"); return bpy.data.objects.new(name, me)


def between(a, b): a, b = Vector(a), Vector(b); return T(*((a + b) / 2)) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4(), (b - a).length


# ---- meshes ----

class Bag:
    """Many simple pieces in one mesh. Each keeps a number of its own (rnd), so no two boards look alike."""
    def __init__(self, hand=False): self.v, self.f, self.uv, self.n, self.rnd, self.mat, self.count, self.cuts, self.wait, self.hand = [], [], [], [], [], [], 0, [], [], hand      # hand: its boxes are cut with a knife whatever they are painted with

    def add(self, v, f, uv, n, rnd=None, mat=0, cut=None):
        """v: points (k,3). f: quads (m,4). uv: per corner (m*4,2). n: normals per corner (m*4,3). cut: what carve.grain() says about each point."""
        self.cuts.append(np.zeros((len(v), 3)) if cut is None else np.reshape(cut, (-1, 3)))
        self.v.append(np.asarray(v, float)); self.f.append(np.asarray(f, int) + self.count); self.uv.append(np.asarray(uv, float)); self.n.append(np.asarray(n, float)); self.count += len(v)
        self.rnd.append(np.full(len(f), R.random() if rnd is None else rnd)); self.mat.append(np.full(len(f), mat, int))

    def box(self, size, M=None, r=.004, seg=1, rnd=None, mat=0, long=None):
        if SIMPLE and max(size) < (.04 if M is None else .04 / max(Matrix(M).to_scale())): return
        off = np.array((R.random() * 7, R.random() * 7)); rnd = R.random() if rnd is None else rnd; s_ = sorted(size)
        if not LIGHT and s_[0] >= .013 and s_[1] >= .028 and s_[2] >= .11 and not (_here[0] and _here[0].name.startswith("street")): self.wait.append((tuple(size), M, r, seg, rnd, mat, long, off)); return
        self.plain(size, M, r, seg, rnd, mat, long, off)

    def plain(self, size, M, r, seg, rnd, mat, long, off):
        v, f, uv, n = rbox(size, 0 if SIMPLE else r, seg, long)
        if M is not None: m = np.array(M); v = v @ m[:3, :3].T + m[:3, 3]; n = n @ m[:3, :3].T
        self.add(v, f, uv + off, n, rnd, mat)

    def carved(self, size, M, r, seg, rnd, mat, long, off):
        import carve
        L = int(np.argmax(size)) if long is None else long; P, C, UV = carve.block(size, L, r, rnd * 1e6 + off[0] * 1e4); m = np.array(M) if M is not None else np.eye(4); a, b = (L + 1) % 3, (L + 2) % 3; self.grid(P @ m[:3, :3].T + m[:3, 3], UV + off, rnd, mat, close=True, cut=C)
        for sg in (1, -1):
            p = np.zeros((4, 3)); p[:, L] = sg * (size[L] / 2 - .0009); p[:, a] = np.array((-1, 1, 1, -1)) * (size[a] / 2 - .0012); p[:, b] = np.array((-1, -1, 1, 1)) * (size[b] / 2 - .0012); self.quad((p @ m[:3, :3].T + m[:3, 3])[::sg], None, rnd, mat)

    def quad(self, p, uv=None, rnd=None, mat=0):
        p = np.asarray(p, float); a, b = p[1] - p[0], p[3] - p[0]; n = np.cross(a, b); n = n / (np.linalg.norm(n) + 1e-12)
        if uv is None: la, lb = np.linalg.norm(a), np.linalg.norm(b); uv = [(0, 0), (la, 0), (la, lb), (0, lb)]
        self.add(p, [(0, 1, 2, 3)], uv, np.tile(n, (4, 1)), rnd, mat)

    def grid(self, P, UV, rnd=0., mat=0, flip=False, close=False, cut=None):
        """A curved sheet: P (rows, cols, 3), UV (rows, cols, 2). Smooth."""
        P, UV = np.asarray(P, float), np.asarray(UV, float)
        if SIMPLE: rows, cols = few(P, 0, 9), np.unique(np.linspace(0, P.shape[1] - 1, min(P.shape[1], 9 if close or P.shape[1] > 9 else P.shape[1])).round().astype(int)); P = P[rows][:, cols]; UV = np.broadcast_to(UV, (*np.broadcast_shapes(UV.shape[:2], (rows.max() + 1, cols.max() + 1)), 2))[rows][:, cols]
        a, b = P.shape[:2]; du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0)
        if close: du[:, 0] = du[:, -1] = P[:, 1] - P[:, -2]
        N = np.cross(du, dv); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12
        for i, by in ((0, 1), (a - 1, a - 2)):                                  # a row that is a single point (the tip of a dome) looks where the row beside it looks
            if a > 2 and np.ptp(P[i], axis=0).max() < 1e-6: q = N[by].mean(0); N[i] = q / (np.linalg.norm(q) + 1e-12)
        w = np.arange(a * b).reshape(a, b); f = np.stack([w[:-1, :-1], w[:-1, 1:], w[1:, 1:], w[1:, :-1]], -1).reshape(-1, 4)
        if flip: f = f[:, ::-1]; N = -N
        self.add(P.reshape(-1, 3), f, np.asarray(UV, float).reshape(-1, 2)[f.ravel()], N.reshape(-1, 3)[f.ravel()], rnd, mat, cut)

    def done(self, name, mats, M=None):
        given = mats if isinstance(mats, (list, tuple)) else [mats]; wait, self.wait = self.wait, []
        for q in wait: m_ = given[min(q[5], len(given) - 1)]; (self.carved if self.hand or (m_ is not None and m_.get("cut")) else self.plain)(*q)
        if not self.v: return left_out(name) if SIMPLE else None
        o = raw(name, np.concatenate(self.v), np.concatenate(self.f), np.concatenate(self.uv), np.concatenate(self.n), np.concatenate(self.rnd), given, np.concatenate(self.mat), M); c = None if LIGHT else np.concatenate(self.cuts)
        if c is not None and c.any(): import carve; carve.told(o, [c])
        return o


def few(P, axis, most):
    """For the simple house: which rows of a surface matter. The straight parts go first."""
    Q = np.moveaxis(np.asarray(P, float), axis, 0).reshape(np.shape(P)[axis], -1); keep = [0, len(Q) - 1]; size = np.ptp(Q, axis=0).max() + 1e-9
    while len(keep) < min(most, len(Q)):
        keep.sort(); worst, at = 0, None
        for a, b in zip(keep, keep[1:]):
            if b - a < 2: continue
            t = np.linspace(0, 1, b - a + 1)[1:-1, None]; e = np.abs(Q[a + 1:b] - Q[a] * (1 - t) - Q[b] * t).max(1); i = int(e.argmax())
            if e[i] > worst: worst, at = e[i], a + 1 + i
        if at is None or worst < .05 * size: break
        keep.append(at)
    return np.array(sorted(set(keep)))


def cut(v, f, uv, n, rnd, mi, far):
    """Long faces become several, so that they can bend when the house settles."""
    v, f, uv, n, rnd, mi = np.asarray(v, float), np.asarray(f, int), np.asarray(uv, float).reshape(-1, 4, 2), np.asarray(n, float).reshape(-1, 4, 3), np.broadcast_to(np.asarray(rnd, float), len(f)), np.asarray(mi, int); P = v[f]; e = lambda a, b: np.linalg.norm(P[:, a] - P[:, b], axis=1)
    nu, nv = (np.maximum(1, np.ceil(np.maximum(a, b) / far)).astype(int) for a, b in ((e(0, 1), e(2, 3)), (e(1, 2), e(3, 0)))); many = nu * nv > 1
    if not many.any(): return v, f, uv.reshape(-1, 2), n.reshape(-1, 3), rnd, mi
    out = [[v], [f[~many]], [uv[~many].reshape(-1, 2)], [n[~many].reshape(-1, 3)], [rnd[~many]], [mi[~many]]]; c = len(v)
    for a, b in {(int(i), int(j)) for i, j in zip(nu[many], nv[many])}:
        k = np.flatnonzero((nu == a) & (nv == b)); s, t = np.meshgrid(np.linspace(0, 1, a + 1), np.linspace(0, 1, b + 1)); W = np.stack([(1 - s) * (1 - t), s * (1 - t), s * t, (1 - s) * t], -1).reshape(-1, 4); w = np.arange((a + 1) * (b + 1)).reshape(b + 1, a + 1); q = np.stack([w[:-1, :-1], w[:-1, 1:], w[1:, 1:], w[1:, :-1]], -1).reshape(-1, 4)
        p, u_, n_ = (np.einsum("ij,kjd->kid", W, z[k]) for z in (P, uv, n)); out[0].append(p.reshape(-1, 3)); out[1].append((q[None] + (np.arange(len(k)) * len(W))[:, None, None] + c).reshape(-1, 4)); c += len(k) * len(W); out[2].append(u_[:, q.ravel()].reshape(-1, 2)); out[3].append(n_[:, q.ravel()].reshape(-1, 3)); out[4].append(np.repeat(rnd[k], len(q))); out[5].append(np.repeat(mi[k], len(q)))
    return tuple(np.concatenate(q) for q in out)


def raw(name, v, f, uv, n, rnd, mats, mi=None, M=None):
    if np.shape(f)[1] == 4 and n is not None and not (_here[0] and _here[0].name.startswith(("prop ", "street"))): v, f, uv, n, rnd, mi = cut(v, f, uv, n, rnd, np.zeros(len(f)) if mi is None else mi, (1.3 if SIMPLE else .55 if LIGHT else .42) / (max(M.to_scale()) if M is not None else 1))
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); f = np.asarray(f, np.int32); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, f.shape[1], dtype=np.int32))
    if mi is not None: me.polygons.foreach_set("material_index", np.asarray(mi, np.int32))
    [me.materials.append(m) for m in mats]; me.uv_layers.new(name="m").data.foreach_set("uv", np.asarray(uv, np.float32).ravel()); a = me.attributes.new("rnd", "FLOAT", "FACE"); a.data.foreach_set("value", np.broadcast_to(np.asarray(rnd, np.float32), len(f)).copy()); me.update(); me.shade_smooth()
    if n is not None: me.normals_split_custom_set(np.asarray(n, np.float32).tolist())
    o = bpy.data.objects.new(name, me); link(o)
    if M is not None: o.matrix_world = M
    return o


_boxes = {}
def rbox(size, r=.004, seg=1, long=None):
    """A block with rounded edges and true normals. Its longest side carries the grain."""
    size = np.array(size, float); r = max(1e-5, min(r, .49 * size.min())); key = (tuple(np.round(size, 5)), round(r, 5), seg, long)
    if key in _boxes: return _boxes[key]
    if LIGHT and (r <= .016 or SIMPLE):                                                 # for the browser: six sides and no more
        V, F, U, N = [], [], [], []; L = int(np.argmax(size)) if long is None else long; h = size / 2
        for ax in range(3):
            for sg in (1, -1):
                u, v = (ax + 1) % 3, (ax + 2) % 3; p = np.zeros((4, 3)); p[:, ax] = sg * h[ax]; p[:, u] = np.array((-1, 1, 1, -1)) * h[u]; p[:, v] = np.array((-1, -1, 1, 1)) * h[v]; f = np.array((0, 1, 2, 3) if sg > 0 else (0, 3, 2, 1)); n = np.zeros((4, 3)); n[:, ax] = sg; along, across = (u, v) if u == L else (v, u)
                uv = np.stack([p[:, along], p[:, across]], -1) if ax != L else np.stack([p[:, u] * .05, p[:, v]], -1); uv[:, 1] += .37 * ax + .11 * sg; F.append(f[None] + 4 * len(V)); V.append(p); U.append(uv[f]); N.append(n)
        out = tuple(np.concatenate(x) for x in (V, F, U, N)); _boxes[key] = out; return out
    t = np.tan(np.radians(np.linspace(0, 45, seg + 1))); a = np.r_[-t[::-1], t]; s = np.r_[-np.ones(seg + 1), np.ones(seg + 1)]; k = len(a); core = size / 2 - r; V, F, U, N = [], [], [], []; c = 0; L = int(np.argmax(size)) if long is None else long
    I, J = np.meshgrid(np.arange(k), np.arange(k), indexing="ij"); w = np.arange(k * k).reshape(k, k); q = np.stack([w[:-1, :-1], w[1:, :-1], w[1:, 1:], w[:-1, 1:]], -1).reshape(-1, 4)
    for ax in range(3):
        for sg in (1, -1):
            u, v = (ax + 1) % 3, (ax + 2) % 3; d = np.zeros((k, k, 3)); d[..., ax] = sg; d[..., u] = a[I]; d[..., v] = a[J]; d /= np.linalg.norm(d, axis=2, keepdims=True); p = d * r; p[..., ax] += sg * core[ax]; p[..., u] += s[I] * core[u]; p[..., v] += s[J] * core[v]
            f = q if sg > 0 else q[:, ::-1]; along, across = (u, v) if u == L else (v, u); end = ax == L; uv = np.stack([p[..., along], p[..., across]], -1) if not end else np.stack([p[..., u] * .05, p[..., v]], -1); uv[..., 1] += .37 * ax + .11 * sg
            V.append(p.reshape(-1, 3)); F.append(f + c); U.append(uv.reshape(-1, 2)[f.ravel()]); N.append(d.reshape(-1, 3)[f.ravel()]); c += k * k
    out = tuple(np.concatenate(x) for x in (V, F, U, N)); _boxes[key] = out; return out


def box(name, size, mat, M=None, r=.004, seg=None, long=None):
    b = Bag(); b.box(size, None, r, seg or (1 if LIGHT else 3), long=long); return b.done(name, mat, M)


def slab(name, p0, p1, mat, r=.004, long=None):
    """A block from one corner to the other."""
    p0, p1 = Vector(p0), Vector(p1); return box(name, [abs(a - b) for a, b in zip(p0, p1)], mat, Matrix.Translation((p0 + p1) / 2), r, long=long)


def lathe(name, line, mat, M=None, r=.003, sides=None, bag=None, mi=0, squash=1., bent=False):
    """Turned on a lathe: (radius, height) from the bottom to the top. Corners are a little round."""
    if SIMPLE:
        big = max(p[0] for p in line)
        if max(2 * big, line[-1][1] - line[0][1]) * (max(M.to_scale()) if M is not None else 1) < .035: return None if bag is not None else left_out(name, mat)
        line = [line[i] for i in few(line, 0, 7)]; r = 0; sides = int(np.clip(big * 70, 6, 14)); sides += sides % 2
    P = [np.array(p, float) for p in line]; out = []; hard = []; n = len(P); steps = 1 if LIGHT else 3
    for i, p in enumerate(P):
        if i in (0, n - 1) or r <= 0: out.append(p); continue
        a, b = P[i - 1] - p, P[i + 1] - p; la, lb = np.linalg.norm(a) + 1e-9, np.linalg.norm(b) + 1e-9
        if abs(np.dot(a, b) / la / lb + 1) < .03: out.append(p); continue
        k = min(r, .45 * la, .45 * lb); a, b = p + a / la * k, p + b / lb * k; out += [(1 - t) ** 2 * a + 2 * t * (1 - t) * p + t * t * b for t in np.linspace(0, 1, steps + 1)]
    L = np.array(out); big = L[:, 0].max(); s = sides or (int(np.clip(big * 220, 12, 34)) if LIGHT else int(np.clip(big * 420, 20, 96))); ang = np.linspace(0, 2 * math.pi, s + 1); d = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]
    P3 = np.stack([L[:, :1] * np.cos(ang), L[:, :1] * np.sin(ang) * squash, np.repeat(L[:, 1:], s + 1, 1)], -1); UV = np.stack(np.broadcast_arrays(d[:, None], ang[None] * max(big, .01)), -1); UV = UV[..., ::-1] if bent else UV                       # bent: the grain runs round, as in the rim of a wheel
    # normals from the line itself, so flat rings stay flat
    g = np.diff(L, axis=0); g = np.stack([g[:, 1], -g[:, 0]], 1); g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-12; b = bag or Bag(); w = np.arange(s + 1)
    vn = np.zeros_like(L); vn[:-1] += g; vn[1:] += g; vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
    for i in range(len(L) - 1):
        if np.linalg.norm(L[i + 1] - L[i]) < 1e-7: continue
        n0 = vn[i] if np.dot(vn[i], g[i]) > .8 else g[i]; n1 = vn[i + 1] if np.dot(vn[i + 1], g[i]) > .8 else g[i]; f = np.stack([w[:-1], w[1:], w[1:] + s + 1, w[:-1] + s + 1], -1); rows = np.concatenate([P3[i], P3[i + 1]]); nn = np.concatenate([np.stack([q[0] * np.cos(ang), q[0] * np.sin(ang), np.full(s + 1, q[1])], -1) for q in (n0, n1)]); uu = rows[:, :2] if abs(g[i][1]) > .5 and mat and "velvet" in mat.name else np.concatenate([UV[i], UV[i + 1]])     # cloth lies flat over a round seat, it does not run to the middle
        if bag is not None and M is not None: m = np.array(M); rows = rows @ m[:3, :3].T + m[:3, 3]; nn = nn @ m[:3, :3].T
        b.add(rows, f, uu[f.ravel()], nn[f.ravel()], .5, mi)
    return None if bag is not None else b.done(name, mat, M)


def smooth(pts, steps=6):
    P = [np.array(p, float) for p in pts]
    if len(P) == 2: return np.array(P)
    Q = [2 * P[0] - P[1], *P, 2 * P[-1] - P[-2]]; out = []; steps = max(2, steps // 2) if LIGHT else steps
    for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]): out += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (i / steps for i in range(steps))]
    return np.array(out + [P[-1]])


def knife(a, z, seed, long=(.030, .075), bite=(.03, .12)):
    """What a pocket knife leaves of a round stick: flat cuts, one beside the other, each as long as one pull towards the thumb. How much of the radius is left, for every height z and every direction a."""
    r = np.random.default_rng(seed); K = max(8, int((z[-1] - z[0]) / .052 * 9)); at = np.arange(K) * 2.39996 + r.normal(0, .35, K); zk = z[0] + (z[-1] - z[0]) * (np.arange(K) + r.random(K)) / K; c = np.cos(a[None] - at[:, None]); D = 1 - r.uniform(*bite, K)[:, None] + .16 * ((z[None] - zk[:, None]) / r.uniform(*long, K)[:, None]) ** 2
    return np.minimum(1., (D[:, :, None] * np.where(c > .4, 1 / np.maximum(c, .4), 99.)[:, None, :]).min(0))


def pipe(name, pts, r, mat, M=None, curve=True, sides=None, flat=1., steps=6, bag=None, mi=0, taper=1., closed=False, cut=None):
    """A rod, a rail, a hose, a cable along a line. flat: how thick against how wide. taper: how thin it gets at its end. cut: whittled with a knife in the film version, and no two with the same number are different."""
    cut = None if LIGHT or SIMPLE else cut; L = smooth(pts, steps) if (curve or cut is not None) and len(pts) > 2 else np.array(pts, float)
    if cut is not None: q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; z_ = np.linspace(0, q[-1], max(12, int(q[-1] / .006))); L = np.stack([np.interp(z_, q, L[:, i]) for i in range(3)], 1); sides = max(sides or 0, 30)
    if SIMPLE:
        if r < .0045 and np.linalg.norm(np.diff(L, axis=0), axis=1).sum() < .6: return None if bag is not None else left_out(name, mat)
        r, sides = max(r, .004), 4 if r < .02 else 6; L = L[few(L, 0, 26 if closed else 9)]
    if closed: L = np.concatenate([L[:-1] if np.linalg.norm(L[0] - L[-1]) < 1e-6 else L]); L = np.concatenate([L, L[:1]])
    n = len(L); d = np.gradient(L, axis=0) if n > 2 else np.repeat((L[1:] - L[:1]), 2, 0)
    if closed: d[0] = d[-1] = L[1] - L[-2]
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12; s = sides or (6 if LIGHT else 12); ref = np.array((0, 0, 1.)) if abs(d[0, 2]) < .9 else np.array((1., 0, 0)); a = np.cross(d[0], ref); a /= np.linalg.norm(a); A = [a]
    for i in range(1, n): a = A[-1] - d[i] * np.dot(A[-1], d[i]); A.append(a / (np.linalg.norm(a) + 1e-12))
    A = np.array(A); B = np.cross(d, A); w = np.linspace(0, 2 * math.pi, s + 1); rr = r * np.linspace(1, taper, n)[:, None, None]; rr = rr * knife(w, z_, cut)[..., None] if cut is not None else rr; P = L[:, None] + rr * (A[:, None] * np.cos(w)[None, :, None] + B[:, None] * np.sin(w)[None, :, None] * flat); ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; UV = np.stack(np.broadcast_arrays(ln[:, None], w[None] * r), -1); b = bag or Bag()
    if bag is not None and M is not None: m = np.array(M); P = P @ m[:3, :3].T + m[:3, 3]
    b.grid(P, UV, None, mi, close=True)
    if not closed:
        for i, sg in ((0, -1), (-1, 1)):                             # the ends
            c = P[i, :-1].mean(0); nn = np.cross(P[i, 1] - c, P[i, 0] - c); ring = P[i, :-1]; k = len(ring); f = [(0, 1 + j, 1 + (j + 1) % k, 1 + (j + 1) % k) for j in range(k)]
            tri = np.array([(0, 1 + j, 1 + (j + 1) % k) for j in range(k)]); half = [(0, 1 + 2 * j, 1 + 2 * j + 1, 1 + (2 * j + 2) % k) for j in range(k // 2)]; dirn = d[i] * sg
            if bag is not None and M is not None: dirn = np.array(M)[:3, :3] @ dirn
            q = np.array(half); q = q if sg > 0 else q[:, ::-1]; pts2 = np.concatenate([[c], ring]); b.add(pts2, q, np.zeros((q.size, 2)), np.tile(dirn, (q.size, 1)), .5, mi)
    return None if bag is not None else b.done(name, mat, M)


def rope(name, pts, r, M=None, curve=True, steps=6, mat=None, frayed=0., seed=0):
    """Three strands laid round each other, as a ropemaker twists them: the turns are seen, and no two are quite as tight. frayed: how long the loose end is where they fall apart."""
    import stuff
    mat = mat or stuff.hemp(); L = smooth(pts, steps) if curve and len(pts) > 2 else np.array(pts, float); far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
    if SIMPLE or LIGHT and r < .009 or far[-1] < 4 * r: return pipe(name, L, r, mat, M, curve=False, sides=6 if LIGHT else 8)
    if LIGHT:                                                                # one skin with three lobes that go round: a rope still, with a tenth of the corners
        n = max(6, int(far[-1] / (r * 1.25))); s = np.linspace(0, far[-1], n); P = np.stack([np.interp(s, far, L[:, i]) for i in range(3)], 1); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12; ref = np.array((0, 0, 1.)) if abs(d[0, 2]) < .9 else np.array((1., 0, 0)); a = np.cross(d[0], ref); A = [a / np.linalg.norm(a)]
        for i in range(1, n): a = A[-1] - d[i] * np.dot(A[-1], d[i]); A.append(a / (np.linalg.norm(a) + 1e-12))
        A = np.array(A); B = np.cross(d, A); w = np.radians([0, 38, 82, 120, 158, 202, 240, 278, 322, 360]); far_ = np.tile([.70, 1., 1.], 4)[:10] * r; t = (s * 2 * math.pi / (7.4 * r))[:, None] + w[None]; g = Bag(); g.grid(P[:, None] + far_[None, :, None] * (np.cos(t)[..., None] * A[:, None] + np.sin(t)[..., None] * B[:, None]), np.stack(np.broadcast_arrays(s[:, None], w[None] * r), -1), .5, close=True); return g.done(name, mat, M)
    q = random.Random(seed + int(far[-1] * 1000)); n = max(8, int(far[-1] / (r * .62))); s = np.linspace(0, far[-1], n); P = np.stack([np.interp(s, far, L[:, i]) for i in range(3)], 1); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12; ref = np.array((0, 0, 1.)) if abs(d[0, 2]) < .9 else np.array((1., 0, 0)); a = np.cross(d[0], ref); A = [a / np.linalg.norm(a)]
    for i in range(1, n): a = A[-1] - d[i] * np.dot(A[-1], d[i]); A.append(a / (np.linalg.norm(a) + 1e-12))
    A = np.array(A); B = np.cross(d, A); turn = s * 2 * math.pi / (7.4 * r) + .45 * np.sin(s / (23 * r) + q.uniform(0, 6)) + .3 * np.sin(s / (9 * r) + q.uniform(0, 6)); loose = np.clip((s - far[-1] + frayed) / frayed, 0, 1) if frayed else np.zeros(n); fat = 1 + .05 * np.sin(s / (5.3 * r) + q.uniform(0, 6)); g = Bag()
    for i in range(3): w = turn + i * 2 * math.pi / 3; o = (r * .50 * fat * (1 + 2.6 * loose ** 1.5))[:, None]; pipe("", P + o * (np.cos(w)[:, None] * A + np.sin(w)[:, None] * B), r * .56, None, None, False, 9, bag=g, taper=.75 if frayed else 1.)
    return g.done(name, mat, M)


def ball(name, r, mat, M=None, squash=(1, 1, 1), bag=None, mi=0, seg=None):
    k = 4 if SIMPLE else seg or (8 if LIGHT else 20); line = [(r * math.sin(math.pi * i / k), -r * math.cos(math.pi * i / k)) for i in range(k + 1)]; S = Matrix.Diagonal((*squash, 1)); return lathe(name, line, mat, (M or Matrix()) @ S, 0, sides=2 * k, bag=bag, mi=mi)


def sheet(name, f, nu, nv, mat, M=None, size=(1, 1), thick=0., at=None):
    """A soft surface: f(u, v) with u and v from 0 to 1 gives a point. thick: a second skin under it. at: the places along u, when they are not to be even (cloths that lie on each other bend at the same places, or they come through each other)."""
    if LIGHT:                                                                # one skin (two so close together come through each other), and enough folds in what is big
        q = np.array([f(a, b) for a in (0, .5, 1) for b in (0, .5, 1)], float); thick = 0; nu, nv = (min(nu, 50), min(nv, 34)) if np.ptp(q, axis=0).max() > .5 else (max(4, nu // 3), max(4, nv // 3))
        if SIMPLE and at is None: nu, nv = (min(nu, 14), min(nv, 12)) if np.ptp(q, axis=0).min() > .45 else (min(nu, 7), min(nv, 5))      # what covers a whole chair has to keep the shape of it
    u, v = np.linspace(0, 1, nu + 1) if at is None else np.asarray(at), np.linspace(0, 1, nv + 1); P = np.array([[f(a, b) for a in u] for b in v], float); UV = np.array([[(a * size[0], b * size[1]) for a in u] for b in v]); b = Bag(); b.grid(P, UV)
    o = b.done(name, mat, M)
    if thick: m = o.modifiers.new("thick", "SOLIDIFY"); m.thickness = thick; m.offset = -1
    return o


_fonts = {}
def letters(name, text, size, mat, M=None, font="PlayfairDisplaySC-Black", deep=.01, edge=.002, align="CENTER", wide=1., space=1.):
    """Letters that stand on a wall, front to -y."""
    if SIMPLE and (size < .2 or name == "shop name"): return left_out(name, mat)
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../tools/fonts", font + ".ttf")
    if font not in _fonts: _fonts[font] = bpy.data.fonts.load(path)
    c = bpy.data.curves.new(name, "FONT"); c.body = text; c.font = _fonts[font]; c.size = size; c.align_x = align; c.align_y = "CENTER"; c.extrude = deep / 2 if not LIGHT or deep > .015 else 0; c.bevel_depth = 0 if LIGHT else edge; c.bevel_resolution = 0 if LIGHT else 2; c.resolution_u = (1 if size < .05 or font.startswith("IMFe") else 2) if LIGHT else 10; c.space_character = space
    t = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(t); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); me.materials.clear(); me.materials.append(mat); me.set_sharp_from_angle(angle=.6)
    if not me.uv_layers: me.uv_layers.new(name="m")
    me.uv_layers[0].name = "m"; o = bpy.data.objects.new(name, me); link(o); o.matrix_world = (M or Matrix()) @ rot(90, "X") @ Matrix.Diagonal((wide, 1, 1, 1)); return o


def laid(o, turn=0.):
    """Grain straight across a round top, instead of round and round it."""
    me = o.data; n = len(me.loops); vi = np.empty(n, np.int32); me.loops.foreach_get("vertex_index", vi); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)[vi]; fn = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get("normal", fn); fl = np.repeat(np.abs(fn.reshape(-1, 3)[:, 2]) > .4, n // len(me.polygons)); uv = np.empty(n * 2, np.float32); d = me.uv_layers["m"].data; d.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    c, s_ = math.cos(turn), math.sin(turn); uv[fl] = np.stack([co[:, 0] * c + co[:, 1] * s_, co[:, 1] * c - co[:, 0] * s_ + .07], -1)[fl]; d.foreach_set("uv", uv.ravel()); return o


def picture(name, w, h, mat, M=None):
    """A flat picture, front to -y, its UV from 0 to 1."""
    b = Bag(); b.quad([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [(0, 0), (1, 0), (1, 1), (0, 1)], .5); return b.done(name, mat, M)


def round_picture(name, r, mat, M=None, half=None):
    """A round picture, for a clock or a gauge: cut out of the square one, so that no corner looks out behind the rim. half: how much the whole square would measure from its middle, when it is not r."""
    b = Bag(); n = 24 if LIGHT else 72; h = half or r; p = [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n + 1)]; uv = lambda x, z: (min(1, max(0, .5 + x / h / 2)), min(1, max(0, .5 + z / h / 2)))
    for i in range(0, n, 2): q = [(0, 0), p[i], p[i + 1], p[i + 2]]; b.quad([(x, 0, z) for x, z in q], [uv(x, z) for x, z in q], .5)
    return b.done(name, mat, M)


# ---- walls ----

def wall(name, a, b, z0, z1, thick, holes, front, back, reveal=None, foot=True, corner=(0, 0)):
    """From a to b (x, y). Its front is on the right hand when walking from a to b; the thickness goes to the left. front may be two, [(how far, one), (the rest, other)], where two rooms share the wall. holes: (from, to, bottom, top), measured along it. foot=False: no underside, for a wall that stands on a ceiling. corner: how much further the back goes at each end, so that the outside of a house has a corner and not a notch."""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); d = (b - a) / L; n = np.array((d[1], -d[0])); hs = [h for h in holes if h[1] > 0 and h[0] < L]; half, front, rest = (front[0][0], front[0][1], front[1][1]) if isinstance(front, list) else (L, front, None)
    ends = [(q - a[i]) / d[i] for i in (0, 1) if LIGHT and abs(d[i]) > .999 for q in CUTS["xy"[i]]]; S = sorted({0, L, half, *[min(L, max(0, q)) for h in hs for q in h[:2]], *[q for q in ends if .01 < q < L - .01 and not any(abs(q - e) < .01 for h in hs for e in h[:2])]}); Zs = sorted({z0, z1, *[min(z1, max(z0, q)) for h in hs for q in h[2:4]], *[q for q in CUTS["z"] if LIGHT and z0 + .05 < q < z1 - .05]}); solid = lambda i, k: 0 <= i < len(S) - 1 and 0 <= k < len(Zs) - 1 and not any(h[0] <= (S[i] + S[i + 1]) / 2 <= h[1] and h[2] <= (Zs[k] + Zs[k + 1]) / 2 <= h[3] for h in hs)
    g = Bag(); P = lambda s, t, z: (*(a + d * s - n * t), z); off = a[0] * abs(d[0]) + a[1] * abs(d[1])
    real = [not LIGHT and q is not None and q.name.startswith("brick, ") and not (i and thick < .05) and not name.startswith(("party wall", "back wall", "side, kitchen")) for i, q in enumerate((front, back))]; of = [q.name.split(",")[1].split()[0] if on else None for q, on in zip((front, back), real)]
    if any(real): import masonry, stuff
    def laid_(p, uv, mi): p, uv = np.array(p, float)[[[0, 1], [3, 2]]], np.array(uv, float)[[[0, 1], [3, 2]]]; kind = of[mi == 1]; masonry.sheet(g, p, uv, False, mi, **(masonry.CELLAR if kind == "cellar" else dict(size=(.24, .084), step=.0115, soft=.0105)))
    for i in range(len(S) - 1):
        for k in range(len(Zs) - 1):
            if not solid(i, k): continue
            s0, s1, q0, q1 = S[i], S[i + 1], Zs[k], Zs[k + 1]; f_, in_ = (0, 2) if s0 < half - .001 else (3, 3); e0, e1 = s0 - corner[0] * (i == 0), s1 + corner[1] * (i == len(S) - 2); m0, m1 = 1 if e0 < s0 else in_, 1 if e1 > s1 else in_; sg = 1 if d.sum() > 0 else -1; u0, u1 = off + sg * s0, off + sg * s1
            (laid_ if real[0] and f_ == 0 else lambda p, uv, mi: g.quad(p, uv, .5, mi))([P(s0, 0, q0), P(s1, 0, q0), P(s1, 0, q1), P(s0, 0, q1)], [(u0, q0), (u1, q0), (u1, q1), (u0, q1)], f_); v0, v1 = off + sg * e0, off + sg * e1; (laid_ if real[1] else lambda p, uv, mi: g.quad(p, uv, .5, mi))([P(e1, thick, q0), P(e0, thick, q0), P(e0, thick, q1), P(e1, thick, q1)], [(v1, q0), (v0, q0), (v0, q1), (v1, q1)], 1)
            if not solid(i - 1, k): g.quad([P(e0, thick, q0), P(e0, 0, q0), P(e0, 0, q1), P(e0, thick, q1)], [(thick, q0), (0, q0), (0, q1), (thick, q1)], .5, m0)
            if not solid(i + 1, k): g.quad([P(e1, 0, q0), P(e1, thick, q0), P(e1, thick, q1), P(e1, 0, q1)], [(0, q0), (thick, q0), (thick, q1), (0, q1)], .5, m1)
            if not solid(i, k - 1) and (k or foot): g.quad([P(e0, 0, q0), P(e0, thick, q0), P(e1, thick, q0), P(e1, 0, q0)], None, .5, in_)
            if not solid(i, k + 1): g.quad([P(e0, 0, q1), P(e1, 0, q1), P(e1, thick, q1), P(e0, thick, q1)], None, .5, in_)
    return g.done(name, [stuff.claybrick(of[0], sheet=True) if real[0] else front, stuff.claybrick(of[1], sheet=True) if real[1] else back, reveal or front] + ([rest] if rest else []))


def floor(name, x0, y0, x1, y1, z, mat, holes=(), up=True):
    """A flat floor or ceiling with holes (x0, y0, x1, y1)."""
    X = sorted({x0, x1, *[min(x1, max(x0, q)) for h in holes for q in (h[0], h[2])]}); Y = sorted({y0, y1, *[min(y1, max(y0, q)) for h in holes for q in (h[1], h[3])]}); g = Bag()
    for a, b in zip(X, X[1:]):
        for c, d in zip(Y, Y[1:]):
            if any(h[0] <= (a + b) / 2 <= h[2] and h[1] <= (c + d) / 2 <= h[3] for h in holes): continue
            p = [(a, c, z), (b, c, z), (b, d, z), (a, d, z)]; p = p if up else p[::-1]; g.quad(p, [q[:2] for q in p], .5)
    return g.done(name, mat)


def planed(g, cuts, m, size, z, along, uneven):
    """One board of a floor in the film version: split along the grain, worn round at its edges, hollow in the middle where people walk."""
    import carve
    L, w = (size[0], size[1]) if along == "x" else (size[1], size[0]); rows, cols = max(8, int(L / .021) + 1), max(8, int(w / .0056) + 1); D, C = carve.grain(L, w * 1.25, rows, int(cols * 1.25) + 1, int(R.random() * 1e6), lines=.62, bites=.30, cracks=int(R.random() < .35), knots=int(R.random() < .7), bite=(.90, .052)); D, C = D[:, :cols], C[:, :cols]; a, c = np.linspace(-L / 2, L / 2, rows), np.linspace(-w / 2, w / 2, cols); A, B = np.meshgrid(a, c, indexing="ij"); near = np.minimum(w / 2 - np.abs(B), L / 2 - np.abs(A)); ph = R.uniform(0, 6); chip = np.zeros_like(A)
    for _ in range(int(L * 1.9 + R.random())): la, lb, sg, at_ = R.uniform(.018, .060), R.uniform(.006, .017), R.choice((-1, 1)), R.uniform(-L / 2, L / 2); chip = np.maximum(chip, R.uniform(.005, .012) * np.exp(-np.abs((A - at_) / la) ** 2.6 - ((w / 2 - sg * B) / lb) ** 2))      # a splinter gone
    Z_ = z + D * .8 - .0055 * np.exp(-near / .0042) + uneven * (.5 * np.sin(1.9 * A + ph) + (R.uniform(-1, 1) * A / L + R.uniform(-1.2, 1.2) * B / w)) - .0016 * (1 - (2 * B / w) ** 2) - chip; C[..., 0] = np.maximum(C[..., 0], np.clip(chip / .008, 0, .55)); X, Y = (m[0] + A, m[1] + B) if along == "x" else (m[0] + B, m[1] + A); P = np.stack([X, Y, Z_], -1); P = np.concatenate([P[:, :1] - (0, 0, .034), P, P[:, -1:] - (0, 0, .034)], 1); C[..., 1] = np.maximum(C[..., 1], .55 * np.exp(-((near - .005) / .005) ** 2)); dark = C[:, :1] * 0 + (1, 0, 0); C = np.concatenate([dark, C, dark], 1); V = np.r_[c[0] - .018, c, c[-1] + .018]; off = R.random() * 7
    g.grid(P, np.stack([np.repeat(a[:, None], len(V), 1) + off, np.repeat(V[None], rows, 0) + off], -1), None, flip=along != "x"); cuts.append(C); return True


def boards(name, x0, y0, x1, y1, z, mat, along="x", wide=.19, long=2.6, thick=.022, gap=.0025, holes=(), uneven=.0012):
    """A floor of boards, each its own piece, nailed down a little unevenly."""
    gap_ = gap; g = Bag(); nails = Bag(); cuts = []; a0, a1, c0, c1 = (x0, x1, y0, y1) if along == "x" else (y0, y1, x0, x1); c = c0
    while c < c1 - .01:
        w = min(wide * R.uniform(.72, 1.28), c1 - c); w = c1 - c if c1 - c - w < .05 else w; s = a0 - R.uniform(0, long * .8)
        while s < a1 - .01:
            l = long * R.uniform(.7, 1.2); p, q = max(s, a0), min(s + l, a1); s += l
            if q - p < .02: continue
            parts = [(p, q)]
            for h in holes:
                h0, h1, k0, k1 = (h[0], h[2], h[1], h[3]) if along == "x" else (h[1], h[3], h[0], h[2])
                if c + w / 2 < k0 or c + w / 2 > k1: continue
                parts = [r for a, b in parts for r in ((a, min(b, h0)), (max(a, h1), b)) if r[1] - r[0] > .02]
            for p, q in parts:
                if SIMPLE: q0 = [(p, c), (q - .006, c), (q - .006, c + w - .006), (p, c + w - .006)]; g.quad([(a, b, z) for a, b in q0] if along == "x" else [(b, a, z) for a, b in q0][::-1]); continue
                gap = gap_ * (.45 + 1.5 * (math.sin(p * 91.7 + c * 37.3) * .5 + .5)); m = ((p + q) / 2, c + w / 2); m = m if along == "x" else m[::-1]; sz = (q - p - gap, w - gap, thick) if along == "x" else (w - gap, q - p - gap, thick); film = not LIGHT and planed(g, cuts, m, sz, z + R.uniform(-uneven, uneven * .6) * 2, along, uneven)
                if film:                                                       # two nails wherever there is a joist under it
                    for s0 in np.r_[p + .035, np.arange(math.ceil((p + .3) / .92) * .92, q - .3, .92), q - .035] if q - p > .2 else ():
                        for c_ in (.22, .78): n0, n1 = s0 + R.uniform(-.007, .007), c + w * c_ + R.uniform(-.008, .008); lathe("", [(.0085, -.004), (.0080, .0006), (.0045, .0016), (0, .0017)], None, T(*((n0, n1) if along == "x" else (n1, n0)), z - .0012), 0, sides=9, bag=nails)
                if not film: g.box(sz, T(m[0], m[1], z - thick / 2 + R.uniform(-uneven, uneven * .6) * 2) @ rot(R.uniform(-.5, .5), "X" if along == "x" else "Y"), .0025, 1, long=0 if along == "x" else 1)
        c += w
    o = g.done(name, mat)
    if cuts and not LIGHT: import carve, stuff; o.data.attributes.remove(o.data.attributes["cut"]) if "cut" in o.data.attributes else None; carve.told(o, cuts)
    if nails.v: nails.done("floor nails", stuff.iron(.8, .5, .7))
    return o


def dressed(seed_, l, h, fine):
    """The top of a slab as the mason left it. York stone splits in layers, so there are low steps with crooked edges; on some slabs somebody went over it with a broad chisel, stroke beside stroke, and did not finish. Gives the height over every place."""
    r = np.random.default_rng(seed_); K = r.normal(size=(6, 2)); K = K / np.linalg.norm(K, axis=1)[:, None] * (2 * math.pi / np.array((.62, .40, .27, .15, .085, .050)) * r.uniform(.8, 1.25, 6))[:, None]; ph = r.uniform(0, 2 * math.pi, 8); A = np.array((1., .8, .5, .26, .15, .085)); high = r.uniform(.0011, .0019) * (1. if r.random() < .75 else .35); tooled = fine < .010 and r.random() < .48; t = r.choice((-1, 1)) * r.uniform(.25, 1.0); pitch = r.uniform(.015, .021); start = r.uniform(0, 1, 400); long_ = r.uniform(.055, .115, 400); deep = r.uniform(.0009, .0017, 400)
    def top(X, Z):
        q = X[..., None] * K[:, 0] + Z[..., None] * K[:, 1] + ph[:6]; F = (np.sin(q) * A).sum(-1) * 1.05 + 7; n = np.floor(F); f = np.clip((F - n - .5) / .055 + .5, 0, 1); D = (n + f * f * (3 - 2 * f) - 7) * high
        if tooled:
            u, v = X * math.cos(t) + Z * math.sin(t), (Z * math.cos(t) - X * math.sin(t)) / pitch + 90 + .16 * np.sin(X * 31 + ph[6]); i = np.clip(np.floor(v).astype(int), 0, 399); w = (u / long_[i] + start[i]) % 1.; stroke = np.clip(1 - np.abs(v - np.floor(v) - .5) / .40, 0, 1) ** .7 * np.clip(w / .10, 0, 1) * np.clip((.90 - w) / .34, 0, 1); D = D - deep[i] * stroke * np.clip((np.sin(X * 6.3 + ph[6]) + np.sin(Z * 7.1 + ph[7]) + .45) * 2.2, 0, 1)
        return D
    return top


def flags(name, x0, y0, x1, y1, z, mat, row=.55, gap=.008, holes=(), seed_=3, fine=.012):
    """Flagstones: rows of slabs, no two as long."""
    g = Bag(); r = random.Random(seed_); y = y0; laid = []
    while y < y1 - .02:
        h = min(row * r.uniform(.8, 1.2), y1 - y); h = y1 - y if y1 - y - h < .2 else h; x = x0 - r.uniform(0, .5)
        while x < x1 - .02:
            w = row * r.uniform(.8, 1.9); a, b = max(x, x0), min(x + w, x1); x += w
            if b - a < .03 or any(q[0] < (a + b) / 2 < q[2] and q[1] < y + h / 2 < q[3] for q in holes): continue
            if SIMPLE: g.quad([(a, y, z), (b - .01, y, z), (b - .01, y + h - .01, z), (a, y + h - .01, z)]); continue
            if not LIGHT and max(b - a, h) > .12:                              # a slab as it was split: hollows, rounded edges, here and there a corner gone
                import masonry, numpy as np_; lean, tip, low, g1, g2, g3, g4, tw = r.uniform(-.0068, .0068), r.uniform(-.0068, .0068), r.uniform(-.0045, .0015), *(gap * r.uniform(.2, 1.1) for _ in range(4)), r.uniform(-.007, .007); x_, y_ = a + g1, y + g3; l_, h_ = b - a - g1 - g2, h - g3 - g4; laid.append((x_, x_ + l_, y_, y_ + h_)); cut_ = dressed(int(a * 6151 + y * 98317) & 0xffffff, l_, h_, fine); masonry.brick(g, np_.random.default_rng(int(a * 7919 + y * 104729) & 0xffffff), lambda X, O, Z: np_.stack([x_ + X - tw * (Z - h_ / 2), y_ + Z + tw * (X - l_ / 2), z - .030 + O + cut_(X, Z) * np_.clip((O - .019) / .008, 0, 1) + low + lean * (X / l_ - .5) + tip * (Z / h_ - .5)], -1), l_, h_, .030, big=2.2, rough=1.25, fine=fine, chip=r.uniform(.05, .13) if r.random() < .30 and min(l_, h_) > .25 else 0); continue
            g.box((b - a - gap, h - gap, .05), T((a + b) / 2, y + h / 2, z - .025 + r.uniform(-.005, .002)) @ rot(r.uniform(-.32, .32), "X") @ rot(r.uniform(-.32, .32), "Y") @ rot(r.uniform(-.3, .3)), .011, 1 if LIGHT else 2)
        y += h
    if not LIGHT:                                                            # the joints were filled by hand: here almost to the top, there hardly
        import stuff; X, Y = np.meshgrid(np.linspace(x0, x1, int((x1 - x0) / .010) + 2), np.linspace(y0, y1, int((y1 - y0) / .010) + 2)); H = sum(c * np.sin(X * p + Y * q + o) for c, p, q, o in ((.0034, 5.1, 7.3, 1), (.0026, -11.7, 8.9, 4), (.0016, 31, -27, 2), (.0010, 73, 61, 0))); M_ = Bag(); H = np.clip(H, -.008, .0058)
        for a, b, c, d in laid: H[(X > a + .012) & (X < b - .012) & (Y > c + .012) & (Y < d - .012)] = -.030      # under a slab there is none: it would come up through the hollows
        M_.grid(np.stack([X, Y, z - .0105 + H], -1), np.stack([X, Y], -1), .5)
        if not holes: M_.done("joints", stuff.plain((96, 78, 58), .95, "mortar"))
    return g.done(name, mat)


def tiles(name, x0, y0, x1, y1, z, mats, size=.152, gap=.003, holes=(), pick=None):
    """A tiled floor; pick(i, j) says which of the materials."""
    if SIMPLE and size < .15: size *= 3; pick = None
    g = Bag(); nx, ny = math.ceil((x1 - x0) / size), math.ceil((y1 - y0) / size)
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = x0 + i * size, min(x0 + (i + 1) * size, x1), y0 + j * size, min(y0 + (j + 1) * size, y1)
            if b - a < .01 or d - c < .01 or any(q[0] < (a + b) / 2 < q[2] and q[1] < (c + d) / 2 < q[3] for q in holes): continue
            if SIMPLE: g.quad([(a, c, z), (b, c, z), (b, d, z), (a, d, z)], mat=pick(i, j) if pick else 0); continue
            if not LIGHT:                                                     # cut from a sheet of clay with a knife, and laid by eye
                import masonry; rr, x_, y_, z_, l1, l2, tw = np.random.default_rng(i * 7919 + j * 104729 + int(x0 * 31)), a + gap / 2, c + gap / 2, z - .016 + R.uniform(-.0022, .0010), R.uniform(-.0026, .0026), R.uniform(-.0026, .0026), R.uniform(-.007, .007); masonry.brick(g, rr, lambda X, O, Z: np.stack([x_ + X - tw * Z, y_ + Z + tw * X, z_ + O + l1 * (X / size - .5) + l2 * (Z / size - .5)], -1), b - a - gap, d - c - gap, .016, pick(i, j) if pick else 0, 1.5, .42); continue
            g.box((b - a - gap, d - c - gap, .016), T((a + b) / 2, (c + d) / 2, z - .008 + R.uniform(-.0016, .0006)) @ rot(R.uniform(-.3, .3), "X") @ rot(R.uniform(-.3, .3), "Y") @ rot(R.uniform(-.25, .25)), .0022, 1, mat=pick(i, j) if pick else 0)
    return g.done(name, mats)


def panelling(name, a, b, z0, z1, mat, holes=(), wide=.62, stile=.09, deep=.028, rail=None, cap=True, skirting=.16, rows=1, sticks=False):
    """Raised and fielded panels on a wall, from a to b (x, y); the room is on the left hand when walking from a to b."""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); d = (b - a) / L; n = np.array((-d[1], d[0])); g = Bag(hand=True); M = Matrix(((d[0], n[0], 0, a[0]), (d[1], n[1], 0, a[1]), (0, 0, 1, 0), (0, 0, 0, 1)))
    out = .020 if SIMPLE else 0                                             # the simple wall has few corners and would come through
    def bx(s0, s1, q0, q1, t0, t1, r=.003, long=None): t1 += out; g.box((s1 - s0, t1 - t0, q1 - q0), M @ T((s0 + s1) / 2, (t0 + t1) / 2, (q0 + q1) / 2), r, 1 if LIGHT else 2, long=long)
    runs = []; s = 0
    for h in sorted([h for h in holes if h[2] < z1 - .02]): runs.append((s, h[0])); s = h[1]
    runs.append((s, L))
    for s0, s1 in runs:
        if s1 - s0 < .05: continue
        k = max(1, round((s1 - s0) / wide)); w = (s1 - s0) / k; bx(s0, s1, z0, z1, 0, .008)
        if skirting: bx(s0, s1, z0, z0 + skirting, 0, deep + .012, .006, 0)
        low = z0 + (skirting or 0)
        if cap: bx(s0, s1, z1 - .035, z1, 0, deep + .035, .010, 0); bx(s0, s1, z1 - .06, z1 - .035, 0, deep + .015, .006, 0)
        top = z1 - (.06 if cap else 0); step = (top - low) / rows
        for q in range(rows + 1): zz = low + q * step; bx(s0, s1, max(low, zz - stile / 2), min(top, zz + stile / 2), 0, deep, .003, 0)
        for i in range(k + 1): c = s0 + i * w; bx(max(s0, c - stile / 2), min(s1, c + stile / 2), low, top, 0, deep, .003, 2)
        for i in range(k):
            for q in range(rows):
                x0, x1, y0, y1 = s0 + i * w + stile / 2 + .012, s0 + (i + 1) * w - stile / 2 - .012, low + q * step + stile / 2 + .012, low + (q + 1) * step - stile / 2 - .012
                if x1 - x0 < .06 or y1 - y0 < .06: continue
                if sticks and not SIMPLE: import bench; bench.sticks(g, lambda X, Y, Z: np.stack(np.broadcast_arrays(X, Y, Z), -1) @ np.array(M)[:3, :3].T + np.array(M)[:3, 3], x0 - .008, x1 + .008, y0 - .008, y1 + .008); continue
                e = min(.045, (x1 - x0) * .2, (y1 - y0) * .2); m = lambda x, y, z: tuple((M @ Vector((x, y + out, z))))      # the field stands out, its edge slopes
                if LIGHT: bx(x0 + e, x1 - e, y0 + e, y1 - e, 0, .022, .0015, 2)
                else:                                                         # the field is two or three boards, each from another plank
                    many = max(1, round((x1 - x0 - 2 * e) / .19)); at_ = [x0 + e + (x1 - x0 - 2 * e) * (t + (R.uniform(-.16, .16) if 0 < t < many else 0)) / many for t in range(many + 1)]; [bx(p + .0008, q_ - .0008, y0 + e, y1 - e, 0, .022 + R.uniform(-.0022, .0012), .0025, 2) for p, q_ in zip(at_, at_[1:])]
                o = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; h = [(x0 + e, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0 + e, y1 - e)]
                for t in range(4): u = (t + 1) % 4; g.quad([m(o[t][0], .009, o[t][1]), m(o[u][0], .009, o[u][1]), m(h[u][0], .0185, h[u][1]), m(h[t][0], .0185, h[t][1])][::-1])
    if sticks and not SIMPLE: import bench; return g.done(name, [mat, *bench.stains(), bench.s.brass(.4)])
    return g.done(name, mat)


def frame(name, w, h, mat, M=None, wide=.05, deep=.03, step=True):
    """A picture frame, front to -y, mitred by eye."""
    g = Bag()
    for s in (1, -1):
        g.box((w + 2 * wide, deep, wide), T(0, 0, s * (h + wide) / 2), .006, 2, long=0); g.box((wide, deep, h), T(s * (w + wide) / 2, 0, 0), .006, 2, long=2)
        if step: g.box((w + .012, deep * .8, .012), T(0, -deep * .02, s * (h / 2 - .001)), .003, 1, long=0); g.box((.012, deep * .8, h), T(s * (w / 2 - .001), -deep * .02, 0), .003, 1, long=2)
    return g.done(name, mat, M)


def lamp(name, kind, M, power, colour=(1, .72, .42), size=.1, size_y=None, spot=None, soft=.5, tag=None):
    if tag and "evening" in tag and colour[0] == 1 and colour[2] < .6 and not name.startswith(("fire", "furnace", "flame", "ember")): colour = tuple(q * .62 + w * .38 for q, w in zip(colour, (1, .90, .78)))      # warm, but Gravy has to stay the brown he is
    l = bpy.data.lights.new(name, kind); l.energy = power; l.color = colour; o = bpy.data.objects.new(name, l); link(o); o.matrix_world = M
    if kind == "AREA": l.size = size; l.shape = "RECTANGLE" if size_y else "DISK"; l.size_y = size_y or size
    elif kind == "SUN": l.angle = size
    else: l.shadow_soft_size = size
    if spot: l.spot_size = math.radians(spot); l.spot_blend = soft
    if tag: o["when"] = tag
    return o


def aim(p, q): p, q = Vector(p), Vector(q); return Matrix.Translation(p) @ (q - p).to_track_quat("-Z", "Y").to_matrix().to_4x4()
