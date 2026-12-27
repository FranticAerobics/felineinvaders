"""Gravy's coat, all of it clay: thousands of strokes melted into the body and into each other, with dark cuts pressed between them, as on his pictures.

    ../../tools/venv/bin/python fur.py [grid step, 0.00125 for the real one, 0.002 for a quick look]

Reads raw/form.npz, raw/field.npz and raw/field-head.npz, writes raw/clay.npz: the whole skin in one piece, and for every point which stroke it belongs to and how high it lies.
"""
import sys
from multiprocessing import get_context, shared_memory
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from skimage import measure
from form import OUT, cut, lived_in, mouth_line, measures, smooth, union
from helpers import flow, noise, places, ramp, unit, spread

FINE = float(sys.argv[1]) if len(sys.argv) > 1 else .00125
CUTS = .80                                                            # so many strokes have a cut beside them
rng = np.random.default_rng(5); FIELD = {}


def where(p, d, proud):
    """How long a stroke is, how wide, how high, and how many there are, at every spot of the skin."""
    x, y, z = p.T; ay = np.abs(y); muzzle, _, leg, eye, head = places(p, d, proud); muzzle = muzzle + .034 * noise(p, .040, 90); leg = leg + .038 * noise(p, .05, 91) + .012 * np.sign(x * y) + .006 * np.sign(y)
    torso = 1 - ramp(.12, .34, x + .25 * (z - .7)); neck = np.exp(-(((x - .26) / .11) ** 2 + ((z - .66) / .15) ** 2))
    long = .070 + .012 * ramp(.42, .28, z) * torso + .010 * ramp(-.45, -.68, x) + .014 * neck; wide = np.full(len(p), .0098) + .0012 * ramp(-.45, -.68, x) - .0015 * neck
    cheek = ramp(.90, .78, z) * ramp(.05, .11, ay); crown = ramp(.97, 1.03, z) * ramp(.44, .36, x)
    long = long * (1 - head) + head * (.042 + .022 * cheek + .010 * crown); wide = wide * (1 - head) + head * (.0076 + .0015 * cheek + .0010 * crown)
    muzzle = muzzle - .030 * ramp(.88, .96, z); bare = .38 * ramp(-.055, .000, muzzle) + .62 * ramp(-.012, .046, muzzle); shin = .35 * ramp(-.110, .000, leg) + .65 * ramp(-.022, .060, leg); eye_ = eye + .24 * noise(p, .016, 137); lids = .35 * ramp(-.30, -.04, eye_ + .30 * noise(p, .050, 95)) + .65 * ramp(-.13, .05, eye_ + .18 * noise(p, .035, 96)); ear = ramp(.009, .021, proud); sole = ramp(.05, .02, z); half, mid = d["mouth"][:2]; lips = ramp(.52, .57, x) * ramp(half * 1.45, half * 1.12, ay) * ramp(mid + .040, mid + .024, z) * ramp(mid - .050, mid - .034, z)      # nothing grows on the lips or in the mouth
    calm = np.maximum.reduce([bare, shin, lids, ear, sole, lips]); long = long * (1 - .30 * calm) * (1 + .22 * noise(p, .10, 92)); wide = wide * (1 - .46 * calm) * (1 + .16 * noise(p, .07, 93))
    high = (1 - calm ** 1.8 - .30 * shin * (1 - shin)) * (1 + .30 * noise(p, .13, 94)); edge = np.maximum.reduce([ramp(-.075, -.030, muzzle) * ramp(.078, .020, muzzle), ramp(-.52, -.34, eye) * ramp(-.05, -.18, eye), .8 * ramp(-.15, -.09, leg) * ramp(.075, .0, leg)]) * (1 - lips) * (1 - ear) * (1 - sole); many = np.where(calm < .92, 1 - .55 * calm ** 2.5, 0); return dict(long=long, wide=wide, high=np.clip(high, 0, 1.4), many=many, calm=calm, head=head * (1 - calm), edge=edge)


def way(p, n):
    """Which way it lies: down the body, with a cowlick on the crown and ruffles where the thumb slipped."""
    f = np.concatenate([flow(a, b) for a, b in zip(np.array_split(p, 12), np.array_split(n, 12))]); k = (np.exp(-((p[:, 0] - .30) / .07) ** 2) * ramp(.95, 1.0, p[:, 2]))[:, None]; f = f + k * np.array([-.25, .55, .4]); f = unit(f - (f * n).sum(1, keepdims=True) * n)
    a = (.26 * noise(p, .13, 104) + .16 * noise(p, .05, 105))[:, None]; return unit(f * np.cos(a) + np.cross(n, f) * np.sin(a))


def sow(v, t, n, f, w):
    """Where the strokes begin: at random, but never two in the same place. The space round one is long and narrow, like the stroke itself."""
    a, b, c = (v[t[:, k]] for k in range(3)); area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2; m = lambda q: q[t].mean(1); each = .34 * m(w["long"]) * .92 * m(w["wide"]); weight = area * m(w["many"]) / each; k = int(weight.sum() * 5)
    i = rng.choice(len(t), k, p=weight / weight.sum()); r = np.sort(rng.random((k, 2)), 1); r = np.stack([r[:, 0], r[:, 1] - r[:, 0], 1 - r[:, 1]], 1); at = np.einsum("ij,ijk->ik", r, v[t[i]]); own = t[i, 0]
    A, B = .29 * w["long"][own], .68 * w["wide"][own]; tree = cKDTree(at); F, S = f[own], np.cross(n[own], f[own]); free = np.ones(k, bool); keep = []
    for j in range(k):
        if not free[j]: continue
        keep.append(j); q = np.array(tree.query_ball_point(at[j], A[j])); o = at[q] - at[j]; free[q[((o @ F[j]) / A[j]) ** 2 + ((o @ S[j]) / B[j]) ** 2 < 1]] = False
    keep = np.array(keep); return at[keep], own[keep]


def lay(tree, v, n, f, root, long, bend, steps=8):
    """Along the skin, wherever the coat runs. Gives the line on the skin and the way up at every step."""
    q = root.copy()
    for _ in range(3): i = tree.query(q, workers=-1)[1]; q = q - ((q - v[i]) * n[i]).sum(1, keepdims=True) * n[i]      # the root was set back in a straight line: down onto the skin with it
    F, N = f[i], n[i]; P, U = [q.copy()], [N.copy()]
    for k in range(1, steps):
        s = np.cross(N, F); d = unit(F + s * (bend * (k / steps - .35))[:, None]); q = q + d * (long / (steps - 1))[:, None]; i = tree.query(q, workers=-1)[1]; N = unit(.45 * N + .55 * n[i]); F = unit(.5 * F + .5 * f[i]); q = q - ((q - v[i]) * n[i]).sum(1, keepdims=True) * n[i]; P.append(q.copy()); U.append(N.copy())
    return np.stack(P, 1), np.stack(U, 1)


def apart(line, wide, H):
    """Which cuts stay: two that run side by side with hardly any clay between them would leave a sliver with rings on it, like a finger. The tool never went there twice."""
    k, m, _ = line.shape; own = np.repeat(np.arange(k), m); tree = cKDTree(line.reshape(-1, 3)); near = tree.query_pairs(.0105, output_type="ndarray"); a, b = own[near].T; other = a != b; near, a, b = near[other], a[other], b[other]; room = np.linalg.norm(line.reshape(-1, 3)[near[:, 0]] - line.reshape(-1, 3)[near[:, 1]], axis=1) - wide.ravel()[near[:, 0]] - wide.ravel()[near[:, 1]]; tight = room < .0030 - .0034 * np.minimum(H[a], H[b])
    pair, times = np.unique(np.sort(np.c_[a, b][tight], 1), axis=0, return_counts=True); foes = [[] for _ in range(k)]
    for (i, j), c in zip(pair, times):
        if c >= 2: foes[i].append(j); foes[j].append(i)
    stay = np.ones(k, bool)
    for i in np.argsort(-wide.max(1)):
        if stay[i]: stay[foes[i]] = False
    return stay


def scratches(v, t, n, f, w, tree, d):
    """Where the coat ends the tool only grazed the clay: thin shallow lines that run out into the smooth parts, further and further apart. And the few small folds under his eyes."""
    r = np.random.default_rng(41); root, own = sow(v, t, n, f, dict(long=np.full(len(v), .030), wide=np.full(len(v), .0086), many=w["edge"])); keep = r.random(len(own)) < .30 + .70 * w["edge"][own]; root, own = root[keep], own[keep]; top = np.flatnonzero((v[:, 0] > .53) & (v[:, 0] < .69) & (v[:, 2] > .872) & (w["calm"] > .72)); far = r.choice(top, 70, replace=False); root, own = np.r_[root, v[far]], np.r_[own, far]; k = len(own); L = r.normal(.027, .008, k).clip(.012, .046); L[-70:] = r.uniform(.012, .046, 70)      # and scratches up the bridge of the nose, the last seven of them real cuts
    line, up = lay(tree, v, n, f, root - f[own] * (.45 * L)[:, None], L, r.normal(0, .34, k)); T = np.linspace(0, 1, line.shape[1]); much = r.uniform(.70, 1.25, k) * (1 - .30 * w["calm"][own]); much[-7:] = r.uniform(1.25, 1.7, 7); L[-7:] = r.uniform(.016, .026, 7)
    wide = (.00150 * much)[:, None] * np.interp(T, [0, .3, .6, 1], [.35, 1, 1, .35])[None]; high = np.full(k, .00105); folds = []
    for s in (1, -1):
        e, R = d["spots"][0] * (1, s, 1), d["turn"][0 if s > 0 else 1]; ahead = 1 if R[0][0] > 0 else -1; x = np.linspace(0, 1, line.shape[1])
        for pts in ([(-.032, -.0300), (-.006, -.0366), (.020, -.0346)], [(-.012, -.0396), (.012, -.0406), (.036, -.0315)], [(-.026, -.0385), (-.008, -.0442), (.010, -.0452)]):
            q = np.array(pts) + r.normal(0, .0012, (3, 2)); q = np.stack([np.interp(x, [0, .5, 1], q[:, j]) - (4 * x * (1 - x)) * 0 for j in (0, 1)], 1); q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4; g = e + np.stack([ahead * q[:, 0], q[:, 1], np.full(len(x), .058)], 1) @ R
            for _ in range(4): i = tree.query(g)[1]; g = g - ((g - v[i]) * n[i]).sum(1, keepdims=True) * n[i]
            folds.append((g, n[tree.query(g)[1]]))
    line, up = np.concatenate([line, np.stack([a for a, _ in folds])]), np.concatenate([up, np.stack([b for _, b in folds])]); wide = np.concatenate([wide, np.repeat(.0015 * np.interp(T, [0, .5, 1], [.4, 1, .4])[None], len(folds), 0)]); high = np.r_[high, np.full(len(folds), .00195)]
    spots = np.flatnonzero((v[:, 0] > .62) & (v[:, 2] > .78) & (w["calm"] > .93) & ((np.abs(v[:, 1]) > .026) | (v[:, 2] > .872))); at = []      # and shallow dents where a thumb pressed the nose into shape, never in the cleft of the lip, where it is thin
    for i in r.permutation(spots):
        if len(at) < 13 and all(np.linalg.norm(v[i] - v[j]) > .036 for j in at) and np.linalg.norm(v[i] * (1, np.sign(v[i, 1]), 1) - d["spots"][1]) > .044: at.append(i)
    at = np.array(at); size = r.uniform(.0120, .0175, len(at)); soft = lay(tree, v, n, f, v[at] - f[at] * (.5 * size)[:, None], size, r.normal(0, .3, len(at)))
    line, up, wide, high, much = np.concatenate([line, soft[0]]), np.concatenate([up, soft[1]]), np.concatenate([wide, np.repeat(size[:, None], len(T), 1)]), np.r_[high, np.full(len(at), .0043)], np.r_[much, np.full(len(folds), .81), np.full(len(at), 3.9)]; low = np.r_[np.full(len(wide) - len(at) - len(folds), .0034), np.full(len(folds), .0009), np.zeros(len(at))]
    return line + up * (high[:, None] + low[:, None] * np.abs(2 * T - 1)[None] ** 2.4)[..., None], up, wide, np.full(wide.shape, .0027) * (much ** .5)[:, None]


def finer(f, lo, step, axes):
    """The field of the form on a finer grid, one direction after the other, through four neighbours."""
    for k, q in enumerate(axes):
        n = f.shape[k]; u = np.clip((q - lo[k]) / step, 1, n - 2.001); i = np.floor(u).astype(int); t = (u - i).astype(np.float32); shape = [1, 1, 1]; shape[k] = -1; w = [(1 - t) ** 3 / 6, (3 * t ** 3 - 6 * t ** 2 + 4) / 6, (-3 * t ** 3 + 3 * t ** 2 + 3 * t + 1) / 6, t ** 3 / 6]
        f = sum(np.take(f, i + j - 1, axis=k) * w[j].reshape(shape) for j in range(4))
    return f


def form(ax):
    """The body without its coat on any grid; the head comes from its own finer build, and nobody sees where one becomes the other."""
    out = None
    for name in ("field", "field-head"):
        s = np.load(OUT / f"{name}.npz"); lo, step = s["lo"], float(s["step"]); hi = lo + step * (np.array(FIELD[name].shape) - 1)
        if out is None: r = [slice(None)] * 3
        else: r = [slice(*np.searchsorted(ax[k], (lo[k] + 3 * step, hi[k] - 3 * step))) for k in range(3)]
        q = [ax[k][r[k]] for k in range(3)]
        if min(map(len, q)) == 0: continue
        i = [(max(int((q[k][0] - lo[k]) / step) - 3, 0), int((q[k][-1] - lo[k]) / step) + 5) for k in range(3)]; f = finer(np.array(FIELD[name][tuple(slice(*j) for j in i)]), lo + step * np.array([j[0] for j in i]), step, q)
        if out is None: out = f; continue
        w = [ramp(lo[0] + .01, lo[0] + .06, q[0]), ramp(lo[1], lo[1] + .02, q[1]) * ramp(hi[1], hi[1] - .02, q[1]), ramp(lo[2] + .01, lo[2] + .06, q[2])]; w = (w[0][:, None, None] * w[1][None, :, None] * w[2][None, None]).astype(np.float32); out[tuple(r)] += (f - out[tuple(r)]) * w
    return out


def stamp(coat, near_him, ax, P, U, W, H, soft):
    """One stroke, a chain of flattened balls, joined to the ones that are there already."""
    pad = W.max() + .0045; lo, hi = P.min(0) - pad, P.max(0) + pad; r = [(max(int(np.ceil((lo[k] - ax[k][0]) / FINE)), 0), min(int((hi[k] - ax[k][0]) / FINE) + 1, len(ax[k]))) for k in range(3)]
    if any(e <= s for s, e in r): return
    at = tuple(slice(*q) for q in r); near = near_him[at]
    if not near.any(): return
    X = np.stack([q[near] for q in np.meshgrid(*[ax[k][at[k]] for k in range(3)], indexing="ij")], 1).astype(np.float32); best = np.full(len(X), .05, np.float32)
    for k in range(len(P) - 1):
        A, D = P[k], P[k + 1] - P[k]; ll = D @ D; o = X - A; q = np.clip(o @ D / ll, 0, 1); o = o - q[:, None] * D; F = D / np.sqrt(ll); N = U[k] - (U[k] @ F) * F; N /= np.linalg.norm(N); S = np.cross(N, F); w = W[k] + q * (W[k + 1] - W[k]); h = H[k] + q * (H[k + 1] - H[k])
        e, u, g = o @ S, o @ N, o @ F; k0 = np.sqrt((e / w) ** 2 + (u / h) ** 2 + (g / w) ** 2); k1 = np.sqrt((e / w ** 2) ** 2 + (u / h ** 2) ** 2 + (g / w ** 2) ** 2) + 1e-6; best = np.minimum(best, k0 * (k0 - 1) / k1)
    part = coat[at]; part[near] = union(part[near], best, soft); coat[at] = part


def press(job):
    """One slice of him: the body, every stroke that touches the slice, and then the cuts that the tool pressed between them."""
    name, shape, a, b, lo, strokes, cuts = job; mem = shared_memory.SharedMemory(name=name); vol = np.ndarray(shape, np.float32, buffer=mem.buf); L = dict(np.load(OUT / "strokes.npz")); a0, b0 = max(a - 4, 0), min(b + 4, shape[0]); ax = [lo[0] + FINE * np.arange(a0, b0), lo[1] + FINE * np.arange(shape[1]), lo[2] + FINE * np.arange(shape[2])]
    body = form(ax); near = np.abs(body) < .022; coat, gap = np.full(body.shape, .05, np.float32), np.full(body.shape, .05, np.float32)
    P, U, W, H = (L[k] for k in ("line", "up", "wide", "thick")); [stamp(coat, near, ax, P[j], U[j], W[j], H[j], L["soft"][j]) for j in strokes]
    P, U, W, H = (L[k] for k in ("cut", "cut_up", "cut_wide", "cut_deep")); [stamp(gap, near, ax, P[j], U[j], W[j], H[j], .0004) for j in cuts]
    full = gaussian_filter(np.clip(cut(union(body, coat, .0026), gap, .0009), -.012, .012), .60, truncate=3.); vol[a:b] = full[a - a0:a - a0 + b - a]; mem.close(); return a      # nothing finer than the grid is left, or it would come out as stitches


def main():
    FIELD.update({k: np.load(OUT / f"{k}.npz")["f"] for k in ("field", "field-head")}); d = dict(np.load(OUT / "form.npz")); v, t = d["even"].astype(np.float64), d["t"]; n = d["n"].astype(np.float64); step, lo = float(d["step"]), d["lo"]; proud = d["proud"]; inward = (np.einsum("ij,ij->i", n, v - v.mean(0)).mean() < 0); n = -n if inward else n
    w = where(v, d, proud); f = way(v, n); root, own = sow(v, t, n, f, w); k = len(root); tree = cKDTree(v); L = w["long"][own] * rng.normal(1, .17, k).clip(.55, 1.5); W = w["wide"][own] * rng.normal(1, .17, k).clip(.6, 1.5); high = w["high"][own] * rng.normal(1, .22, k).clip(.35, 1.7)
    line, up = lay(tree, v, n, f, root - f[own] * (.45 * L)[:, None], L, rng.normal(0, .42, k) * (1 - .45 * w["head"][own])); T = np.linspace(0, 1, line.shape[1])
    fat = np.interp(T, [0, .16, .45, .72, .90, 1], [.36, .80, 1.0, .90, .58, .20]); wide = .5 * W[:, None] * fat[None] * 1.18; melt = 1 - w["head"][own]; thick = np.maximum((.78 - .24 * melt)[:, None] * wide, .0011)
    lift = (np.interp(T, [0, .30, .70, 1], [-1.10, -.10, .42, .22])[None] * (1 - melt[:, None]) + np.interp(T, [0, .30, .65, 1], [-1.10, -.12, .12, -.62])[None] * melt[:, None]) * (.5 * W * .60)[:, None] + (rng.random(k) < .16)[:, None] * T[None] ** 3 * (.26 * W * (1 - .7 * melt) * np.clip(high, 0, 1) ** 2)[:, None]; lift = lift - (1 - np.clip(high, 0, 1.3))[:, None] * (.50 * W)[:, None] - ramp(.72, .98, w["calm"][tree.query(line, workers=-1)[1]]) * W[:, None]      # towards the smooth parts they sink in until nothing is left, and one that runs on into them goes under there
    seen = ((lift + thick > .0004).sum(1) >= 6) & (np.linalg.norm(line[:, -1] - line[:, 0], axis=1) > .78 * L); line, up, lift, wide, thick, wide_, melt = (q[seen] for q in (line, up, lift, wide, thick, W, melt)); k = len(line)      # one that shows only its tip would be a pimple, one that curled up a wart
    skin = line; lift = lift - ((.30 - .13 * w["head"][own[seen]]) * wide_ - .15 * melt * wide_)[:, None] * (1 - w["calm"][own[seen]])[:, None]; line = line + up * lift[..., None]; line[..., 2] = np.maximum(line[..., 2], thick + .001)
    own = own[seen]; H, calm = w["head"][own], w["calm"][own]; odds = CUTS * (.86 + .14 * H) * (1 - .15 * (1 - H) * ramp(.10, .55, noise(line[:, 4], .15, 130))) * (.50 + .50 * ((wide_ / .0098 - .55) / .35).clip(0, 1)) * (1 - calm) ** .6 * (calm < .84); side = np.where(rng.random(k) < .5, 1, -1)
    one, two = np.flatnonzero(rng.random(k) < odds), np.flatnonzero(rng.random(k) < odds * (.56 * H + .34 * (1 - H))); j = np.r_[one, two]; s = np.r_[side[one], -side[two]]
    a = rng.uniform(.04, .45, len(j)) * (1 - .45 * H[j]); e = np.minimum(a + rng.uniform(.22, .80, len(j)) * (1 - .25 * H[j]) + .16 + .18 * H[j], 1); u = a[:, None] + (e - a)[:, None] * T[None]; g = u * (len(T) - 1); i0 = np.minimum(g.astype(int), len(T) - 2); g = (g - i0)[..., None]; q = skin[j[:, None], i0] * (1 - g) + skin[j[:, None], i0 + 1] * g; n1 = up[j[:, None], i0]      # a cut runs along the side of a stroke, where it meets the next one: a dark line that comes up out of the clay at both ends. On the head they are longer, finer and on both sides: ridges, not holes
    ahead = unit(np.gradient(q, axis=1)); calm, H = calm[j], H[j]; size = (wide_[j] / .0098).clip(.5, 1.15); much = np.exp(rng.normal(-.06, .30, len(j))).clip(.62, 1.55) * (1 - .25 * calm) * size; cw = np.maximum((.0019 * (1 - .22 * H) + .0010 * (1 - H)) * much, max(.00125, .8 * FINE))[:, None] * (H[:, None] * np.interp(T, [0, .35, .6, 1], [.28, .92, 1, .32])[None] + (1 - H)[:, None] * np.interp(T, [0, .30, .70, .90, 1], [.18, .62, 1, .86, .34])[None]); cut_ = q + np.cross(n1, ahead) * (s * .5 * wide_[j] * rng.uniform(.85, 1.25, len(j)))[:, None, None] + (n1 * (.0030 * size[:, None] + .0045 * np.abs(2 * T - 1)[None] ** 2.2)[..., None]); cw = cw * np.random.default_rng(31).uniform(.86, 1.14, cw.shape); ragged = np.random.default_rng(32).normal(0, .00036, cw.shape); ragged[:, [0, -1]] = 0; cut_ = cut_ + (np.cross(n1, ahead) * ragged[..., None]); ch = .0060 * (1.32 - .28 * H)[:, None] * (much[:, None] * size[:, None]) ** .75 * (1 - .10 * np.exp(-(((q[..., 0] - .235) / .10) ** 2 + ((q[..., 2] - .80) / .20) ** 2))) * (1 - .72 * np.exp(-((np.abs(q[..., 1]) - d["mouth"][0] - .014) / .038) ** 2 - ((q[..., 2] - d["mouth"][1]) / .040) ** 2) * ramp(.48, .54, q[..., 0])) * (1 - .92 * ramp(.25, .85, w["calm"][tree.query(q, workers=-1)[1]])); stay = apart(cut_, cw, H); print("cuts", len(j), "stay", stay.sum(), flush=True); cut_, n1, cw, ch, q, ahead, calm, H, j = (k_[stay] for k_ in (cut_, n1, cw, ch, q, ahead, calm, H, j)); more = scratches(v, t, n, f, w, tree, d); print("scratches", len(more[0]), flush=True)
    r2 = np.random.default_rng(33); g = np.flatnonzero((r2.random(len(j)) < .085 * (1 - .55 * H)) & (calm < .35)); m = np.linspace(-.5, .5, line.shape[1])[None, :, None]; big = r2.uniform(.0011, .0021, len(g))[:, None]; spin = unit(r2.normal(0, 1, (len(g), 3))); at_ = q[g, -1] + n1[g, -1] * .0012 + ahead[g, -1] * .0010      # where the tool came out of the clay it left a crumb now and then
    line = np.concatenate([line, at_[:, None] + m * (spin * big * 1.7)[:, None]]); up = np.concatenate([up, np.repeat(n1[g, -1:], line.shape[1], 1)]); wide = np.concatenate([wide, np.repeat(big, line.shape[1], 1)]); thick = np.concatenate([thick, np.repeat(.8 * big, line.shape[1], 1)])
    cut_, n1, cw, ch = (np.concatenate(k) for k in zip((cut_, n1, cw, ch), more))
    np.savez(OUT / "strokes.npz", cut=cut_.astype(np.float32), cut_up=n1.astype(np.float32), cut_wide=cw.astype(np.float32), cut_deep=ch.astype(np.float32), line=line.astype(np.float32), up=up.astype(np.float32), soft=np.r_[.0013 + .0030 * melt, np.full(len(wide) - len(melt), .0013)].astype(np.float32), wide=wide.astype(np.float32), thick=thick.astype(np.float32)); print("strokes", k, flush=True)
    shape = tuple(int((q - 1) * step / FINE) + 1 for q in FIELD["field"].shape); mem = shared_memory.SharedMemory(create=True, size=int(np.prod(shape, dtype=np.int64)) * 4); vol = np.ndarray(shape, np.float32, buffer=mem.buf)
    try:
        jobs = []; size = 24; ends = [(q[..., 0].min(1) - .018, q[..., 0].max(1) + .018) for q in (line, cut_)]
        for a in range(0, shape[0], size): b = min(a + size, shape[0]); jobs.append((mem.name, shape, a, b, lo, *[np.flatnonzero((x1 > lo[0] + a * FINE) & (x0 < lo[0] + b * FINE)) for x0, x1 in ends]))
        with get_context("fork").Pool(14) as pool: list(pool.imap_unordered(press, jobs))
        vol[..., 0] = np.maximum(vol[..., 0], .0005); print("pressed", shape, flush=True); q, s, _, _ = measure.marching_cubes(vol, 0, spacing=(FINE,) * 3)
    finally: mem.close(); mem.unlink()
    q = q + lo; part = connected_components(coo_matrix((np.ones(len(s)), (s[:, 0], s[:, 1])), (len(q),) * 2) + coo_matrix((np.ones(len(s)), (s[:, 1], s[:, 2])), (len(q),) * 2))[1]; big = part == np.bincount(part).argmax(); at = np.cumsum(big) - 1; s = at[s[big[s[:, 0]]]]; q = q[big]
    back = tree.query(q, workers=-1)[1]; near_, free = spread(s, len(q)), (1 - .60 * w["head"][back])[:, None]
    for _ in range(6): q = q + .50 * free * (near_ @ q - q); q = q - .53 * free * (near_ @ q - q)      # a ridge thinner than the grid comes out as a row of stitches: ripples as short as a triangle are ironed out, and nothing shrinks
    base = map_coordinates(FIELD["field"], ((q - lo) / step).T, order=1); g = np.load(OUT / "field-head.npz"); top = np.flatnonzero((q[:, 0] > g["lo"][0] + .06) & (q[:, 2] > g["lo"][2] + .06)); base[top] = map_coordinates(FIELD["field-head"], ((q[top] - g["lo"]) / float(g["step"])).T, order=1); fine = np.linspace(.08, 1, 28); u = fine * (len(T) - 1); i0 = np.minimum(u.astype(int), len(T) - 2); u = (u - i0)[None, :, None]; top = line + up * thick[..., None]; mid = (top[:, i0] * (1 - u) + top[:, i0 + 1] * u).reshape(-1, 3); near = cKDTree(mid).query(q, workers=-1)[1]; which, along = near // 28, fine[near % 28]
    np.savez(OUT / "clay.npz", v=lived_in(q.astype(np.float64)).astype(np.float32), even=q.astype(np.float32), t=s.astype(np.int32), height=base.astype(np.float32), stroke=which.astype(np.int32), along=along.astype(np.float32), calm=w["calm"][back].astype(np.float32), proud=proud[back].astype(np.float32)); print("points", len(q), "faces", len(s), flush=True)


if __name__ == "__main__":
    main()
