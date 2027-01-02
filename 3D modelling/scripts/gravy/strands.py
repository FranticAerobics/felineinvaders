"""His fur lies ON him. The body underneath is one solid piece of clay that never changes, and on it lie strands: little rolls of clay, laid down one after the other, thin at the root, fullest past the middle, with a tip that stands off the body. Every strand covers the root of the next one, like shingles. What looks like a dark cut is only the place where two strands meet; nothing is cut into the body.

ridges.py says where they lie side by side: every strand is laid along the nearest crest there, so they run in rows that fork and end, and not like spilled matches.
"""
import heapq
import numpy as np
from multiprocessing import get_context
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from helpers import noise, unit

STEPS = 12


class Strands:
    """line, up: the strands on the skin and the way out (strands, steps, 3). wide, high: half the width and the height at their fullest, at every step, in metres of his. n: a random generator."""
    def __init__(self, line, up, wide, high, long, r, flat=0.):
        k = len(line); s = np.linspace(0, 1, STEPS)[None]; some = lambda a, b: r.uniform(a, b, k)[:, None]; full = some(.28, .52)
        rise = np.clip(s / full, 0, 1) ** some(.6, 1.1); end = np.clip((1 - s) / (1 - full), 0, 1); fall = end ** some(.40, .85); slim = np.interp(s[0], [0, .35, 1], [.50, .97, 1.])[None] * (.10 + .90 * end ** some(.45, .90))      # it runs out into a tip, some long and fine and some torn off short
        swell = 1 + .09 * np.stack([np.interp(s[0] * 4, range(5), g) for g in r.normal(0, 1, (k, 5))])      # no roll of clay is of one thickness
        self.line, self.up, self.long = line, up, long; self.wide = wide * slim * swell.clip(.6, 1.4); self.high = high * rise * fall * np.exp(r.normal(0, .26, k)).clip(.5, 1.6)[:, None]; self.lean = r.uniform(-.38, .38, k); self.round = r.uniform(.55, .95, k); self.flat = flat + np.zeros(k)      # flat, 0 to 1: on his head they are pressed flat on top and lie close, so that only a narrow dark line stays between two of them; on his body they are round


def _slice(job):
    c, on = job; S, q, n = HELD["s"], HELD["q"][c], HELD["n"][c]; h = np.zeros(len(q)); tree = cKDTree(q); melt = HELD["melt"]
    for j in on:
        P, U = S.line[j], S.up[j]; half = S.wide[j].max(); near = tree.query_ball_point(P, half * 1.1 + .55 * S.long[j] / (STEPS - 1)); near = np.unique(np.concatenate(near)).astype(int)
        if not len(near): continue
        A, D = P[:-1], np.diff(P, axis=0); ll = (D * D).sum(1) + 1e-12; o = q[near][:, None] - A[None]; t = np.clip(np.einsum("ijk,jk->ij", o, D) / ll, 0, 1); o = o - t[..., None] * D[None]; i = (o * o).sum(2).argmin(1); r = np.arange(len(near)); t, o = t[r, i], o[r, i]
        N = unit(U[i] * (1 - t[:, None]) + U[i + 1] * t[:, None]); F = unit(D[i]); e, over = (o * np.cross(N, F)).sum(1), (o * F).sum(1); g = lambda a: a[i] * (1 - t) + a[i + 1] * t; w, H = g(S.wide[j]), g(S.high[j]); x = np.hypot(e, over) / w * np.sign(e); m = .5 * S.lean[j]; x = np.where(x > m, (x - m) / (1 - m), (x - m) / (1 + m)); new = H * np.clip(1 - np.abs(x) ** (2.2 + 2.2 * S.flat[j]), 0, 1) ** S.round[j] * ((n[near] * N).sum(1) > .2) * (np.abs((o * N).sum(1)) < .012)
        old = h[near]; h[near] = np.where(new > 1e-6, np.maximum(old, new) + .25 * melt * np.clip(1 - np.abs(old - new) / melt, 0, 1) ** 2 * np.clip(new / melt, 0, 1), old)      # the thumb went over it once: where two meet they are melted a little
    return h


HELD = {}


def heights(s, q, n, melt=.0009):
    """How high the strands stand over the body, for every point of the skin."""
    HELD.update(s=s, q=q, n=n, melt=melt); parts = np.array_split(np.argsort(q[:, 0]), 98); a, b = s.line.min(1), s.line.max(1); pad = s.wide.max(1)[:, None] * 1.2 + .004; a, b = a - pad, b + pad; jobs = []
    for c in parts: lo, hi = q[c].min(0), q[c].max(0); jobs.append((c, np.flatnonzero(((b > lo) & (a < hi)).all(1))))
    out = np.zeros(len(q))
    with get_context("fork").Pool(14) as pool:
        for c, h in zip(parts, pool.map(_slice, jobs, chunksize=1)): out[c] = h
    return out


def closed(h, t, q, dry, small=.018, large=.032):
    """How much clay goes into the holes. Where strands lean together they leave a little pit between them, closed on every side, and a coat full of those looks perforated. As if water ran in from the parts without strands (dry): what it cannot run out of is a pit. The short ones are filled nearly to the brim, the long gaps, that follow the strands, stay."""
    n = len(h); a, b = np.r_[t[:, 0], t[:, 1], t[:, 2]], np.r_[t[:, 1], t[:, 2], t[:, 0]]; A = coo_matrix((np.ones(2 * len(a), np.int8), (np.r_[a, b], np.r_[b, a])), (n, n)).tocsr(); ptr, to, H = A.indptr.tolist(), A.indices.tolist(), h.tolist(); done, water = [False] * n, h.tolist(); edge = [(H[i], i) for i in np.flatnonzero(dry).tolist()]
    for _, i in edge: done[i] = True
    heapq.heapify(edge)
    while edge:
        w, i = heapq.heappop(edge)
        for j in to[ptr[i]:ptr[i + 1]]:
            if not done[j]: done[j] = True; water[j] = max(w, H[j]); heapq.heappush(edge, (water[j], j))
    deep = np.array(water) - h; wet = deep > .0003; on = wet[a] & wet[b]; who = connected_components(coo_matrix((np.ones(on.sum(), np.int8), (a[on], b[on])), (n, n)), directed=False)[1]; i = np.flatnonzero(wet); _, k = np.unique(who[i], return_inverse=True); m = k.max() + 1; lo, hi = np.full((m, 3), 9.), np.full((m, 3), -9.); np.minimum.at(lo, k, q[i]); np.maximum.at(hi, k, q[i]); size = np.linalg.norm(hi - lo, axis=1)
    fill = np.zeros(n); fill[i] = .85 * deep[i] * np.clip((large - size[k]) / (large - small), 0, 1); print("pits filled", int((size < small).sum()), "of", m, flush=True); S = coo_matrix((np.ones(len(a) * 2), (np.r_[a, b], np.r_[b, a])), (n, n)).tocsr(); S = S.multiply(1 / np.maximum(np.asarray(S.sum(1)), 1)).tocsr()
    for _ in range(3): fill = .5 * fill + .5 * (S @ fill)
    return fill
