"""Gravy's skin: creases, pits and leather go into the bare form where he has no hair, then it is made light enough to act with.

    ../../tools/venv/bin/python skin.py            form.npz -> raw/fine.npz
    Blender -b --factory-startup --python light_skin.py      -> raw/skin.npz: 500,000 faces, most of them in the face, with a flat map
"""
import sys
import numpy as np
from scipy.spatial import cKDTree
from form import OUT, lived_in, measures, bend, opening
from helpers import finer, noise, normals, ramp, spread, unit


def straight(v):
    """Where a point was before he was bent out of true."""
    v = np.asarray(v, float); return 2 * v - lived_in(v)


def in_eye(p, d, s):
    """Along (to the nose), up, out, seen from the middle of the eyeball; s is the side."""
    k = 0 if s > 0 else 1; T = d["turn"][k]; q = (p - np.array(d["eye"]) * (1, s, 1)) @ T.T; q[:, 0] *= 1 if T[0][0] > 0 else -1; return q.T


def lid_edges(a, b, o, s):
    """How far a point is past the edge of the upper and of the lower lid, in radii of the eyeball: below zero is the open eye. And its distance from the middle of the ball."""
    r = .0498; at = np.clip(a, -.037, .042); up, low = opening(at, s); side = a - at
    return np.where(b > up, np.hypot(b - up, side), np.where(side == 0, b - up, np.abs(side))) / r, np.where(b < low, np.hypot(low - b, side), np.where(side == 0, low - b, np.abs(side))) / r, np.sqrt(a * a + b * b + o * o)


def line_of_mouth(y, d):
    from form import ODD
    half, mid, _ = d["mouth"]; ay = np.abs(y); u = ay / half; up = np.where(y > 0, ODD[1]["corner"], ODD[-1]["corner"])
    return mid + .0070 * np.exp(-((y - .003) / .013) ** 2) - .0040 * np.exp(-((ay - .036) / .022) ** 2) + up * np.clip(u, 0, 1.3) ** 3 + .0012 * np.sin(y * 60 + 1)


def cells(p, size, seed):
    """Leather: how far to the nearest and to the second nearest of many scattered seeds. Gives 0 in the furrow, 1 on the bump, and a number for each bump."""
    r = np.random.default_rng(seed); lo = p.min(0) - size; n = np.ceil((p.max(0) - lo) / size).astype(int) + 1; g = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1).reshape(-1, 3)
    c = lo + (g + r.uniform(.0, .95, g.shape)) * size; dist, i = cKDTree(c).query(p, k=2, workers=-1); return np.clip((dist[:, 1] - dist[:, 0]) / (.45 * size), 0, 1), r.uniform(0, 1, len(c))[i[:, 0]]


def nose_pad(p):
    """The bare, damp part of the nose: round the nostrils and between them, no further."""
    x, y, z = p.T; return ramp(.618, .672, x + .10 * (z - .85) + .008 * noise(p, .030, 88) + .004 * noise(p, .011, 87) - .10 * np.maximum(np.abs(y) - .060, 0)) * ramp(.776, .806, z + .006 * noise(p, .02, 86)) * ramp(.925, .885, z + .008 * noise(p, .03, 85))


def on_nail(u):
    """1 on the horn, 0 on the toe."""
    return (1 - ramp(.98, 1.07, np.sqrt((u[:, 0] / .0300) ** 2 + (u[:, 1] / .0146) ** 2 + (u[:, 2] / .0122) ** 2))) * ramp(-.0095, -.0050, u[:, 0]) * ramp(-.0085, -.0060, u[:, 2])


def creases(p, n, d):
    """How far the skin goes in (less than nothing) or out."""
    x, y, z = p.T; out = np.zeros(len(p)); face = np.flatnonzero((x > .30) & (z > .60)); q = p[face]; X, Y, Z = q.T; h = np.zeros(len(face)); ay = np.abs(Y)
    # round the eyes: fine folds that follow the lids, and little rays from both corners
    for s in (1, -1):
        a, b, o = in_eye(q, d, s); r = np.random.default_rng(3 + s); near = (o > -.01) & (np.hypot(a, b) < .13); th = np.arctan2(b * 1.25, a / 1.12); rho = np.hypot(a / 1.12, b * 1.25)
        for k in range(15):
            top = k < 7; rk = r.uniform(.030, .052) if top else r.uniform(.028, .074); mid = r.uniform(.6, 2.5) if top else -r.uniform(.5, 2.6); wide = r.uniform(.45, 1.0); wave = .0022 * np.sin(th * r.uniform(2, 5) + r.uniform(0, 6)) + .0012 * np.sin(th * r.uniform(7, 11) + r.uniform(0, 6))
            dt = np.angle(np.exp(1j * (th - mid))); h -= near * r.uniform(.0004, .0010) * np.exp(-((rho - rk - wave) / r.uniform(.0010, .0017)) ** 2) * np.exp(-(dt / wide) ** 4)
        for cx, cy, way, cnt in ((-.044, -.002, np.pi, 6), (.052, -.016, -.35, 4)):
            for k in range(cnt):
                t = way + r.uniform(-.75, .75); u = (a - cx) * np.cos(t) + (b - cy) * np.sin(t); w = -(a - cx) * np.sin(t) + (b - cy) * np.cos(t) + .05 * np.maximum(u, 0) ** 2 * r.normal(0, 60); L = r.uniform(.018, .040)
                h -= near * r.uniform(.0004, .0009) * np.exp(-(w / (.0010 + .02 * np.clip(u, 0, 1))) ** 2) * ramp(0, .006, u) * ramp(L, L * .3, u)
        # the lids: a thick roll along the edge, over the upper one two folds that follow it
        over, under, dist = lid_edges(a, b, o, s); shell = near * ramp(.0505, .0530, dist) * (np.abs(a - .002) < .062); fade = ramp(.056, .034, np.abs(a - .002)); top_ = shell * (over > under)
        h += top_ * fade * (.0016 * (1 + .35 * np.sin(a * 85 + s)) * np.exp(-((over - .10) / .095) ** 2) + .0010 * np.exp(-((over - .42) / .15) ** 2) - .0017 * np.exp(-((over - .245 - .03 * np.sin(a * 60 + s)) / .042) ** 2) - .0019 * np.exp(-((over - .62 - .04 * np.sin(a * 55 + 1)) / .050) ** 2) - .0012 * np.exp(-((over - .80 - .05 * np.sin(a * 48 + 2 * s)) / .035) ** 2))
        h += shell * (over <= under) * fade * (.0011 * (1 + .4 * np.sin(a * 110)) * np.exp(-((under - .070) / .055) ** 2) - .0018 * np.exp(-((under - .185 - .025 * np.sin(a * 80 + s)) / .030) ** 2) - .0014 * np.exp(-((under - .36 - .04 * np.sin(a * 60)) / .035) ** 2)); lid = near * ramp(.12, .07, np.maximum(over, under)); h = np.where(lid > .5, np.maximum(h, -.0004), h)
    # the nose: leather, coarse at the tip and finer up the bridge; the furrows of a real one
    nose = nose_pad(q); c1, own = cells(q * (1, 1, 1.15) + .0015 * noise(q, .012, 70)[:, None], .0066, 71); c2, _ = cells(q, .0031, 72)
    h += nose * (-.00085 * (1 - c1) ** 1.6 + .00025 * own - .00028 * (1 - c2) ** 2)
    bridge = ramp(.44, .58, X) * ramp(.90, .925, Z) * (1 - nose); h -= bridge * .00045 * np.clip(noise(q * (3.0, .8, 1), .030, 73), 0, 1) ** 1.5; side = ramp(.52, .60, X) * (1 - nose); h -= side * .00030 * np.clip(noise(q * (.8, 1, 3.2), .022, 74), 0, 1)
    # the lips: short lines that run up from the mouth, pits where the whiskers grow, each on its small mound
    gap = Z - line_of_mouth(Y, d); front = ramp(.57, .62, X); r = np.random.default_rng(5)
    for s in (1, -1):
        for k in range(26):
            y0 = s * r.uniform(.004, .072); L = r.uniform(.008, .024); up = gap > 0; g = np.abs(gap); lean = r.normal(0, .22); w = Y - y0 - lean * g - .0008 * np.sin(g * 400 + k); h -= front * (up if k % 3 else ~up) * r.uniform(.0003, .0008) * np.exp(-(w / .0010) ** 2) * ramp(L, L * .25, g) * ramp(.0, .002, g)
    pits = np.array(d["pits"]); t = cKDTree(pits); dist, _ = t.query(q, workers=-1, distance_upper_bound=.012); dist = np.where(np.isfinite(dist), dist, 1); h += .0007 * np.exp(-(dist / .0042) ** 2) - .0019 * np.exp(-(dist / .0014) ** 2)
    out[face] += h
    # the ears: thin skin with a few folds towards the root
    ear = d["proud_"] > .002; k = np.flatnonzero(ear); out[k] += -.0005 * np.clip(noise(p[k] * (1, 1, .5), .016, 80), 0, 1) ** 1.3 + .00018 * noise(p[k], .004, 81, 2)
    # the feet: folds across the knuckles and the ankles, scales on the toes
    k = np.flatnonzero(z < .24); 
    if not len(k): return out                                          # only a head
    q = p[k]; low = ramp(.24, .10, q[:, 2]); w = q[:, 2] * 1.0 + .35 * q[:, 0] + .010 * noise(q, .06, 82); band = np.abs(np.sin(w * np.pi / .0125 + 1.6 * noise(q, .03, 83))); c1, own = cells(q, .0074, 84)
    nail = np.zeros(len(k)); N = d["nails"]
    for m in N:
        u = (q - m[:3]) @ np.stack([m[3:6], m[6:9], m[9:12]]).T; nail = np.maximum(nail, on_nail(u))
    out[k] += (1 - nail) * low * (-.0010 * (1 - np.clip(band / .32, 0, 1)) ** 2 * ramp(-.3, .5, noise(q, .035, 85)) - .0007 * (1 - c1) ** 1.5 * ramp(.13, .05, q[:, 2]) + .00025 * own * ramp(.13, .05, q[:, 2])) + nail * .00022 * np.sin(q @ np.array([310., 260., 900.]))
    return out


def whisker_pits(v, n, d):
    """Five uneven rows on each upper lip."""
    r = np.random.default_rng(9); out = []; keep = np.flatnonzero((v[:, 0] > .54) & (v[:, 2] > .70) & (v[:, 2] < .83)); T = cKDTree(v[keep][:, 1:] * 1.0)
    side = v[keep]; ang = np.arctan2(np.abs(side[:, 1]), side[:, 0] - .56)      # how far round the muzzle
    for s in (1, -1):
        for row in range(5):
            for k in range(6 - (row == 0) - (row == 4)):
                A = .52 + .15 * k + .05 * row + r.normal(0, .022); H = .729 + .0165 * row + r.normal(0, .0018) + .003 * k; cost = ((ang - A) * .09) ** 2 + (side[:, 2] - H) ** 2 + 9 * (side[:, 1] * s < 0) + 9 * (n[keep][:, 0] < -.3); out.append(keep[cost.argmin()])
    return np.array(out)


def main():
    d = dict(np.load(OUT / "form.npz")); v, t = d["v"].astype(np.float64), d["t"]; a = spread(t, len(v))
    for k in (.6, -.62) * 3: v = v + k * (a @ v - v)
    n = normals(v, t); p = straight(v); pit = whisker_pits(p, n, d); d["pits"] = p[pit]
    big = finer(v, t, d["proud"]); v, t, proud = big; a = spread(t, len(v))
    for k in (.6, -.62) * 2: v = v + k * (a @ v - v)
    n = normals(v, t); p = straight(v); d["proud_"] = proud; h = creases(p, n, d); v = v + n * h[:, None]; v[:, 2] = np.maximum(v[:, 2], 0)
    np.savez(OUT / "fine.npz", v=v.astype(np.float32), t=t, proud=proud.astype(np.float32), pits=lived_in(d["pits"]).astype(np.float32), pit_way=normals(d["v"].astype(np.float64), d["t"])[pit]); print("fine", len(v), "points, deepest", h.min().round(4))


if __name__ == "__main__":
    main()
