"""The rows in which his strands lie (strands.py): side by side, they fork, run into each other and end, like the ridges of a fingerprint. Very low, they are also pressed into the body itself, so that nothing between two strands is bare and flat.

How it is found: a wave runs across the way the coat lies. Every spot of a loose net over his skin has a crest of its own, and the spots agree with their neighbours, as far as the skin lets them, where the next crest is. Where they cannot agree, a ridge forks or ends: nobody has to draw those.
"""
import numpy as np
from multiprocessing import get_context
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree

from helpers import noise, ramp, unit


class Ridges:
    """v, n, f: the skin, the way out and the way the coat runs. much: how high the ridges are at every spot, 0 for none, in metres of his. wave: how far it is from one to the next. parts: which piece of clay a spot is on, no ridge runs over the fold between two. up: from below a ridge is steep, from above it comes down gently. free_: where the coat hangs in one direction (his breast) the ridges lean in tufts, one hand's breadth this way and the next one that way, or they would hang there like a curtain."""
    def __init__(self, v, n, f, much, wave, up, parts=None, free_=None, seed=211, agree=16, stray=.13):
        r = np.random.default_rng(seed); some = np.flatnonzero(much > 1e-5); gap = .62 * float(np.median(wave[some])); order = r.permutation(some); tree = cKDTree(v[order]); free = np.ones(len(order), bool); keep = []
        for i in range(len(order)):
            if free[i]: keep.append(order[i]); free[tree.query_ball_point(v[order[i]], gap)] = False
        k = np.array(keep); self.p = v[k] + r.normal(0, .15 * gap, (len(k), 3)); self.n, self.f = n[k], f[k]; a = (stray * (noise(v[k], .034, seed, 1) + .6 * r.normal(0, 1, len(k))) + (0 if free_ is None else .30 * free_[k] * noise(v[k], .042, seed + 2, 1)))[:, None]; self.f = self.f * np.cos(a) + np.cross(self.n, self.f) * np.sin(a); self.p -= ((self.p - v[k]) * self.n).sum(1, keepdims=True) * self.n; self.s = unit(np.cross(self.n, self.f)); self.w, self.much, self.part = wave[k] * np.exp(.26 * noise(v[k], .050, seed + 1, 1)), much[k], None if parts is None else parts[k]; self.gap = gap; self.tree = cKDTree(self.p); self.v, self.vn, self.vpart, self.vtree = v, n, parts, cKDTree(v)
        self.lean = np.clip(1.6 * (self.s @ up) + .5 * self.s[:, 1] * np.sign(self.p[:, 1]), -1, 1) * .8                # which side of a ridge is the steep one
        far, i = self.tree.query(self.p, k=20, workers=-1); far, i = far[:, 1:], i[:, 1:]; g = np.exp(-(far / (1.5 * gap)) ** 2) * self.same(i, self.n, self.part); e = self.p[:, None] - self.p[i]; turn = 2 * np.pi * (e * (self.s[:, None] / self.w[:, None, None] + self.s[i] / self.w[i][..., None])).sum(2) / 2
        # a crest is followed further along the coat than across it, so ridges are long
        a = csr_matrix(((g * np.exp(1j * turn)).ravel(), (np.arange(len(k)).repeat(19), i.ravel())), (len(k),) * 2); z = np.exp(2j * np.pi * r.random(len(k)))
        for j in range(agree):      # not until all of them agree: then he would be combed like a doormat
            q = a @ z; z = .35 * z + .65 * q / np.maximum(np.abs(q), 1e-9); z /= np.maximum(np.abs(z), 1e-9)
        self.z = z; self.loud = r.normal(0, 1, len(k)); self.top = r.normal(0, 1, len(k)); print("ridges from", len(k), "spots, they agree", round(float(np.mean(np.abs(a @ z) / np.maximum(np.asarray(abs(a).sum(1)).ravel(), 1e-9))), 3), flush=True)

    def same(self, i, n, part):
        """What lies on the other side of a fold or of an ear does not count as near."""
        g = np.clip((self.n[i] * n[:, None]).sum(2), 0, 1) ** 2
        return g if part is None else g * np.exp(-(np.abs(self.part[i] - part[:, None]).max(2) / .3) ** 2)

    def at(self, q):
        """For spots of the skin: where on the wave they are (-pi to pi, 0 is the bottom of a valley), how sure that is, how far it is to the next ridge, which way that lies, and how open the valley is here."""
        own = self.vtree.query(q)[1]; n = self.vn[own]; part = None if self.vpart is None else self.vpart[own]; far, i = self.tree.query(q, k=14); e = q[:, None] - self.p[i]; g = np.exp(-(far / (1.05 * self.gap)) ** 2) * self.same(i, n, part) + 1e-12; w = g / g.sum(1, keepdims=True)
        z = (w * self.z[i] * np.exp(2j * np.pi * (e * self.s[i]).sum(2) / self.w[i])).sum(1); a, b = (e * self.f[i]).sum(2), (e * self.s[i]).sum(2); l = np.exp(-(a / .020) ** 2 - (b / (.42 * self.w[i])) ** 2) * g ** .25; l = l / np.sqrt((l * l).sum(1, keepdims=True) + 1e-9); mean = lambda x: (w * x[i]).sum(1)
        return np.angle(z), np.abs(z), mean(self.w), (w[..., None] * self.s[i]).sum(1), (l * self.loud[i]).sum(1), (l * self.top[i]).sum(1), mean(self.much) * np.clip(4 * np.exp(-(far[:, 0] / (1.5 * self.gap)) ** 2), 0, 1), mean(self.lean)

    def height(self, q):
        """How far out the clay stands, for spots of the skin: round on top, a narrow valley, one side steeper than the other. A valley opens and closes along its way, so what one sees are strokes and not furrows."""
        phase, sure, wave, _, loud, top, much, lean = self.at(q); phase = phase + .42 * noise(q, .013, 215, 1) + .20 * noise(q, .0055, 216, 1); u = (phase / (2 * np.pi)) % 1.; c = .5 + .26 * lean; t = np.where(u < c, u / c, (1 - u) / (1 - c)); t = (np.sqrt(t * t + .0225) - .15) / .8612; up = 1 - (1 - np.clip(t, 0, 1)) ** (2.6 + 1.2 * np.clip(noise(q, .045, 217, 1), -1, 1.5))      # torn a little on both sides, here round and there flat
        open_ = np.clip(.84 + .62 * loud, .04, 1.55) * np.clip(1.6 * sure, 0, 1) ** .7; return much * ((up - .74) * open_ + .26 * top)

    def valley(self, line, reach=.62, crest=False):
        """Lines on the skin (strokes, steps, 3), each moved sideways into the valley next to its middle, and then along that one. crest: onto the ridge instead."""
        k, m, _ = line.shape; q = line.reshape(-1, 3); phase, sure, wave, s, _, _, much, _ = (x.reshape(k, m, *x.shape[1:]) for x in self.at(q)); phase = np.unwrap(phase + np.pi * crest, axis=1); mid = m // 3; phase = phase - 2 * np.pi * np.round(phase[:, mid:mid + 1] / (2 * np.pi)); off = -phase / (2 * np.pi) * wave
        for _ in range(3): off[:, 1:-1] = (off[:, :-2] + 2 * off[:, 1:-1] + off[:, 2:]) / 4
        off = np.clip(off, -reach * wave, reach * wave) * np.clip(much / .0008, 0, 1) * np.clip(2.2 * sure - .3, 0, 1); return line + unit(s) * off[..., None]


HELD = {}


def _some(q): return HELD["r"].height(q)


def heights(r, q):
    """The same for all of him, on every core."""
    HELD["r"] = r
    with get_context("fork").Pool(14) as pool: return np.concatenate(pool.map(_some, np.array_split(q, 280), chunksize=2))
