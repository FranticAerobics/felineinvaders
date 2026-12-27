"""Small things the skin and the coat share: soft clouds, neighbours on a net of triangles, which way the fur runs, and what is where on him."""
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree
from pathlib import Path
from form import OUT, eyes, px

unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def noise(p, size, seed, octaves=3):
    """Soft clouds, about -1 to 1."""
    r = np.random.default_rng(seed); out = 0; amp = 1; tot = 0
    for o in range(octaves):
        g = gaussian_filter(r.standard_normal((64, 64, 64)), .8, mode="wrap"); g /= g.std() * 2
        out = out + amp * map_coordinates(g, (p / size * 2 ** o + 13.7 * o).T, order=1, mode="grid-wrap"); tot += amp; amp *= .5
    return out / tot


def finer(v, t, more):
    """Every triangle becomes four. More: a number for every point, which goes along."""
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1); key = e[:, 0].astype(np.int64) * len(v) + e[:, 1]
    k, back = np.unique(key, return_inverse=True); mid = (v[k // len(v)] + v[k % len(v)]) / 2; more = np.concatenate([more, (more[k // len(v)] + more[k % len(v)]) / 2]); m = back.reshape(3, -1) + len(v)
    a, b, c = t.T; return np.concatenate([v, mid]), np.concatenate([np.stack(q, 1) for q in ((a, m[0], m[2]), (m[0], b, m[1]), (m[2], m[1], c), (m[0], m[1], m[2]))]).astype(np.int32), more


def spread(t, n):
    i = np.concatenate([t[:, 0], t[:, 1], t[:, 2]]); j = np.concatenate([t[:, 1], t[:, 2], t[:, 0]])
    a = coo_matrix((np.ones(len(i) * 2, np.float32), (np.concatenate([i, j]), np.concatenate([j, i]))), (n, n)).tocsr(); a.data[:] = 1
    return diags(1 / np.asarray(a.sum(1)).ravel()).astype(np.float32) @ a


def normals(v, t):
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); n = np.stack([np.bincount(t.ravel(), np.repeat(f[:, k], 3), len(v)) for k in range(3)], 1)
    return unit(n).astype(np.float32)


# which way the coat runs: a spot on the side view of the sheet, and the direction there (x, out to the side, z)
WAY = [((1320, 150), (-1, .05, .25)), ((1230, 90), (-1, .1, .12)), ((1120, 60), (-1, .1, -.02)), ((1020, 90), (-1, .1, -.45)), ((1300, 300), (-1, .3, -.80)), ((1290, 420), (-1, .2, -.95)), ((1200, 330), (-1, .1, -1.0)),
       ((1200, 460), (-1, 0, -1.15)), ((1130, 260), (-1, .1, -.72)), ((1050, 330), (-.7, 0, -.90)), ((960, 230), (-.85, .1, -.65)), ((1090, 450), (-.6, .1, -.85)), ((950, 420), (-.6, 0, -.85)), ((860, 300), (-.85, .15, -.55)),
       ((1090, 600), (-.15, .1, -1)), ((980, 620), (-.35, 0, -1)), ((880, 520), (-.55, 0, -.9)), ((1000, 760), (-.3, 0, -1)), ((800, 700), (-.35, 0, -1)), ((760, 250), (-1, .2, -.3)), ((700, 420), (-.8, .1, -.65)), ((640, 620), (-.75, 0, -.65)),
       ((600, 220), (-1, .25, -.12)), ((450, 200), (-1, .3, -.10)), ((500, 420), (-.95, .1, -.42)), ((450, 600), (-.8, 0, -.6)), ((560, 800), (-1, 0, -.2)), ((420, 810), (-1, 0, -.2)), ((300, 230), (-1, .3, -.35)), ((300, 420), (-.8, .1, -.62)),
       ((170, 320), (-.7, .2, -.75)), ((90, 450), (-.25, .1, -1)), ((80, 620), (.0, .05, -1)), ((250, 640), (-.45, 0, -.9)), ((180, 780), (-.15, 0, -1)), ((270, 800), (-.3, 0, -1)), ((790, 860), (-.1, 0, -1)), ((190, 880), (0, 0, -1)), ((800, 960), (0, 0, -1)), ((200, 980), (0, 0, -1))]


COAT = dict(np.load(Path(__file__).resolve().parent / "coat.npz"))            # on his head: read out of seven of his pictures and laid on the skin (likeness/)


def seen(p):
    """Which way the clay runs on his head in his own pictures, the same on both sides, and how sure that is."""
    side = np.where(p[:, 1] < 0, -1, 1); q = p.copy(); q[:, 1] = np.abs(p[:, 1]); d, i = cKDTree(COAT["at"]).query(q, k=16, workers=-1); g = np.exp(-(d / .013) ** 2) * COAT["sure"][i]; f = (g[..., None] * COAT["way"][i]).sum(1); much = np.linalg.norm(f, axis=1); f = f / np.maximum(much, 1e-9)[:, None]; f[:, 1] *= side; return f, ramp(.10, .90, much)


def flow(p, n):
    at = np.array([[*px(*a)] for a, _ in WAY], np.float32); d = unit(np.array([b for _, b in WAY], float)).astype(np.float32)
    w = np.exp(-(((p[:, None, [0, 2]] - at[None]) / .085) ** 2).sum(-1)) + 1e-9 / (((p[:, None, [0, 2]] - at[None]) ** 2).sum(-1) + 1e-4)
    f = (w[..., None] * d[None]).sum(1) / w.sum(1)[:, None]; f[:, 1] *= np.sign(p[:, 1]) * ramp(0, .06, np.abs(p[:, 1]))
    chest = ramp(px(960, 0)[0], px(1080, 0)[0], p[:, 0]) * ramp(px(0, 440)[1], px(0, 540)[1], p[:, 2]); f = f * (1 - chest)[:, None] + chest[:, None] * np.array([-.1, 0, -1])
    own, sure = seen(p); f = unit(f - (f * n).sum(1, keepdims=True) * n); own = own - (own * n).sum(1, keepdims=True) * n; f = unit(f * (1 - sure)[:, None] + unit(own) * sure[:, None])
    turn = (1 - .62 * sure) * .34 * noise(p, .11, 3) + (1 - .45 * sure) * (.30 + .16 * ramp(.23, .37, p[:, 0])) * noise(p, .045, 4); f = unit(f - (f * n).sum(1, keepdims=True) * n); return f * np.cos(turn)[:, None] + np.cross(n, f) * np.sin(turn)[:, None]


def places(p, d, proud):
    """What is where, each as a distance that is above zero inside: smooth muzzle, ears, lower legs, the lids round the eye; and how much of a head it is (finer strokes)."""
    x, y, z = p.T; q = noise(p, .05, 11) * .010 + noise(p, .012, 12, 2) * .006
    top = ramp(.84, .93, z); edge = np.interp(z, [.62, .698, .722, .80, .85, .92], [.614, .618, .650, .664, .668, .655]) * (1 - top) + top * (.552 + .060 * np.minimum(np.abs(y) / .07, 1.5) ** 2)      # it runs up the bridge of the nose to between the eyes, and is narrow on the sides
    muzzle = x - edge + q * 1.2
    outer = proud - .0085 + q * .35                                    # an ear is what stands out of the head
    leg = np.interp(x, [-.65, -.55, -.46, -.35], [.166, .174, .174, .191]) - z + q * 1.8
    e = eyes(dict(eye=d["spots"][0])); m = p * np.array([1, 1, 1.]); m[:, 1] = np.abs(y); u = (m - e["at"]) @ e["turn"][1].T
    ahead, up = u[:, 0] * np.sign(e["turn"][1][0][0]), u[:, 1] + .001; long = np.where(ahead > 0, .060, .051); tall = .048 + .013 * ramp(.012, -.020, up)
    eye = 1 - np.sqrt((ahead / long) ** 2 + (up / tall) ** 2) + 9 * (u[:, 2] < -.02) * -1 + q * 4      # the strokes come down to the fold of the lid and up to its back corner; under it and in front the thumb went further
    return muzzle, outer, leg, eye, ramp(px(900, 0)[0], px(1060, 0)[0], x + .35 * (z - .8))
