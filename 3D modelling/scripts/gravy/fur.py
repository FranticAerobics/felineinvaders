"""Gravy's coat: thousands of grooves drawn with a tool in soft clay, side by side along the way his fur runs, with round ridges left between them; and the colours.

    ../../tools/venv/bin/python fur.py

Reads models/gravy/raw/form.npz, writes models/gravy/raw/gravy.npz: points, faces, a colour for every point, and how deep in a groove it lies.
"""
import sys
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree
from form import OUT, eyes, px

rng = np.random.default_rng(7)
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
WAY = [((1320, 150), (-1, .05, .25)), ((1230, 90), (-1, .1, .12)), ((1120, 60), (-1, .1, -.02)), ((1020, 90), (-1, .1, -.45)), ((1300, 300), (-1, .3, -.12)), ((1290, 420), (-1, .2, -.05)), ((1200, 330), (-1, .1, -.42)),
       ((1200, 460), (-1, 0, -.35)), ((1130, 260), (-1, .1, -.22)), ((1050, 330), (-.8, 0, -.75)), ((960, 230), (-.85, .1, -.65)), ((1090, 450), (-.6, .1, -.85)), ((950, 420), (-.6, 0, -.85)), ((860, 300), (-.85, .15, -.55)),
       ((1090, 600), (-.15, .1, -1)), ((980, 620), (-.35, 0, -1)), ((880, 520), (-.55, 0, -.9)), ((1000, 760), (-.3, 0, -1)), ((800, 700), (-.35, 0, -1)), ((760, 250), (-1, .2, -.3)), ((700, 420), (-.8, .1, -.65)), ((640, 620), (-.75, 0, -.65)),
       ((600, 220), (-1, .25, -.12)), ((450, 200), (-1, .3, -.10)), ((500, 420), (-.95, .1, -.42)), ((450, 600), (-.8, 0, -.6)), ((560, 800), (-1, 0, -.2)), ((420, 810), (-1, 0, -.2)), ((300, 230), (-1, .3, -.35)), ((300, 420), (-.8, .1, -.62)),
       ((170, 320), (-.7, .2, -.75)), ((90, 450), (-.25, .1, -1)), ((80, 620), (.0, .05, -1)), ((250, 640), (-.45, 0, -.9)), ((180, 780), (-.15, 0, -1)), ((270, 800), (-.3, 0, -1)), ((790, 860), (-.1, 0, -1)), ((190, 880), (0, 0, -1)), ((800, 960), (0, 0, -1)), ((200, 980), (0, 0, -1))]


def flow(p, n):
    at = np.array([[*px(*a)] for a, _ in WAY], np.float32); d = unit(np.array([b for _, b in WAY], float)).astype(np.float32)
    w = np.exp(-(((p[:, None, [0, 2]] - at[None]) / .085) ** 2).sum(-1)) + 1e-9 / (((p[:, None, [0, 2]] - at[None]) ** 2).sum(-1) + 1e-4)
    f = (w[..., None] * d[None]).sum(1) / w.sum(1)[:, None]; f[:, 1] *= np.sign(p[:, 1]) * ramp(0, .06, np.abs(p[:, 1]))
    chest = ramp(px(960, 0)[0], px(1080, 0)[0], p[:, 0]) * ramp(px(0, 440)[1], px(0, 540)[1], p[:, 2]); f = f * (1 - chest)[:, None] + chest[:, None] * np.array([-.1, 0, -1])
    turn = .34 * noise(p, .11, 3) + (.30 + .16 * ramp(.23, .37, p[:, 0])) * noise(p, .045, 4); f = unit(f - (f * n).sum(1, keepdims=True) * n); return f * np.cos(turn)[:, None] + np.cross(n, f) * np.sin(turn)[:, None]


def places(p, d, proud):
    """What is where, each as a distance that is above zero inside: smooth muzzle, ears, lower legs, the lids round the eye; and how much of a head it is (finer strokes)."""
    x, y, z = p.T; q = noise(p, .05, 11) * .010 + noise(p, .012, 12, 2) * .006
    top = ramp(.84, .93, z); edge = np.interp(z, [.62, .70, .80, .85, .92], [.580, .588, .606, .608, .580]) * (1 - top) + top * (.470 + .072 * np.minimum(np.abs(y) / .07, 1.5) ** 2)      # it runs up the bridge of the nose to between the eyes, and is narrow on the sides
    muzzle = x - edge + q * 1.2
    outer = proud - .0085 + q * .35                                    # an ear is what stands out of the head
    leg = np.interp(x, [-.62, -.52, -.43, -.32], [.226, .236, .234, .203]) - z + q * 1.8
    e = eyes(dict(eye=d["spots"][0])); m = p * np.array([1, 1, 1.]); m[:, 1] = np.abs(y); u = (m - e["at"]) @ e["turn"][1].T
    eye = 1 - np.sqrt((u[:, 0] / .064) ** 2 + ((u[:, 1] - .008) / .060) ** 2) + 9 * (u[:, 2] < -.02) * -1 + q * 4
    return muzzle, outer, leg, eye, ramp(px(900, 0)[0], px(1060, 0)[0], x + .35 * (z - .8))


def comb(v, way, grows, gap, long, sure=260_000):
    """Lines along the coat, each kept a finger's width from its neighbours: it starts where there is room and runs until it meets another. Gives points, directions, how far along the line, and which line."""
    tree = cKDTree(v); cell = float(gap.max()); room = {}; P, W, A, who = [], [], [], []; pick = rng.permutation(np.flatnonzero(grows > .12))[:sure]; big = rng.lognormal(0, .42, len(pick)); space = rng.uniform(.80, 1.30, len(pick)); bow = rng.normal(0, 5., len(pick))

    def close(q, r, me):
        a, b, c = int(q[0] // cell), int(q[1] // cell), int(q[2] // cell); r2 = r * r
        for i in (a - 1, a, a + 1):
            for j in (b - 1, b, b + 1):
                for k in (c - 1, c, c + 1):
                    for x, y, z, w in room.get((i, j, k), ()):
                        if w != me and (x - q[0]) ** 2 + (y - q[1]) ** 2 + (z - q[2]) ** 2 < r2: return True
        return False

    n = 0; h = .0032
    for i, l, bend, apart in zip(pick, big, bow, space):
        if close(v[i], gap[i] * apart, -1): continue
        arms = []
        for sign, share in ((1, .62), (-1, .38)):
            q = v[i].copy(); at = i; arm = []; steps = int(long[i] * l * share / h); f0 = None
            for k in range(steps):
                f = way[at] * sign
                if f0 is not None: f = .5 * f0 + .5 * f; f /= np.linalg.norm(f)
                f0 = f; q = q + f * h; _, at = tree.query(q); q = v[at] * .5 + q * .5
                if grows[at] < .05 or close(q, gap[at] * .42, -1): break
                arm.append((q, f * sign))
            arms.append(arm)
        line = [(a, b) for a, b in arms[1][::-1]] + [(v[i], way[i])] + arms[0]; m = len(line)
        if m < 5: continue
        for k, (a, b) in enumerate(line):
            P.append(a); W.append(b); A.append((k + .5) / m); who.append(n); room.setdefault((int(a[0] // cell), int(a[1] // cell), int(a[2] // cell)), []).append((*a, n))
        n += 1
    P, W, A, who = np.array(P), np.array(W), np.array(A), np.array(who); a, b = np.r_[0, np.arange(len(P) - 1)], np.r_[np.arange(1, len(P)), len(P) - 1]; a = np.where(who[a] == who, a, np.arange(len(P))); b = np.where(who[b] == who, b, np.arange(len(P)))
    for _ in range(4): P = np.where(((a != np.arange(len(P))) & (b != np.arange(len(P))))[:, None], .5 * P + .25 * (P[a] + P[b]), P)      # a steady hand
    return P, unit(P[b] - P[a]), A, who, n


def carve(v, n, todo, lines, wide, near=32):
    """How deep the clay lies under the ridges' tops (0 on top, 1 at the bottom of a groove), a lip on one side of every groove, and a shade that changes from ridge to ridge."""
    P, W, A, who, count = lines; laid = cKDTree(P); size = np.bincount(who, minlength=count); lean = rng.normal(0, 1, count); strong = np.clip(rng.lognormal(-.08, .30, count), .35, 1.35) * np.clip(size / 12, .5, 1)
    down = np.zeros(len(v), np.float32); lip = np.zeros(len(v), np.float32); mine = np.zeros(len(v), np.float32); shade = rng.normal(0, 1, count)
    for c in np.array_split(todo, 30):
        R = wide[c][:, None]; dist, i = laid.query(v[c], k=near, workers=-1, distance_upper_bound=float(wide[c].max()) * 1.6); ok = i < len(P); i = np.where(ok, i, 0)
        r = v[c][:, None] - P[i]; w = W[i]; along = (r * w).sum(-1); r = r - along[..., None] * w; side = (np.cross(n[c][:, None], w) * r).sum(-1); far = np.abs(side) + .35 * np.maximum(np.abs(along) - .0022, 0)
        s = A[i]; near_by = np.where(ok, np.exp(-(far / (.55 * R)) ** 2), 0) + 1e-6; taper = np.minimum(1, s / .22) ** .8 * np.minimum(1, (1 - s) / .34) ** .9 * strong[who[i]]
        skew = np.where(side * np.sign(lean[who[i]]) > 0, 1.35, .72); u = np.clip(np.sqrt((far / (R * skew)) ** 2 + (.0005 / R) ** 2), 0, 1)
        deep = np.where(ok, taper * (1 - np.sqrt(np.maximum(1 - (1 - u) ** 2, 0))), 0); b = deep.argmax(1); j = np.arange(len(c)); down[c] = deep[j, b]; mine[c] = (near_by * shade[who[i]]).sum(1) / (near_by.sum(1) + .20)
        lip[c] = np.where(ok, taper * np.exp(-((far / R - .75) / .42) ** 2) * (side * np.sign(lean[who[i]]) < 0), 0).max(1)
    return down, lip, mine


def main():
    d = np.load(OUT / "form.npz"); v0, t0 = d["v"].astype(np.float64), d["t"]; a0 = spread(t0, len(v0))
    for k in (.6, -.62) * 4: v0 = v0 + k * (a0 @ v0 - v0)
    n0 = normals(v0, t0); muzzle, outer, leg, eye, head = places(v0, d, d["proud"]); print("points", len(v0), flush=True)

    def coat(muzzle, outer, leg, eye): return (1 - ramp(-.034, .036, muzzle)) * (1 - ramp(-.010, .004, outer)) * (1 - ramp(-.050, .032, leg)) * (1 - ramp(-.30, .02, eye))
    def calm(p):                                                        # the top of the back and the rump: smoother clay with single dashes in it
        x, y, z = p.T; back = ramp(.66, .86, z + .25 * np.clip(-.45 - x, 0, 1) - .05 * noise(p, .16, 51)) * (1 - ramp(-.10, .12, x)) * .85
        face = .75 * np.exp(-(((x - .43) / .13) ** 2 + ((z - .93) / .10) ** 2)); return np.maximum(back, face)
    grows = coat(muzzle, outer, leg, eye); quiet = calm(v0); low = ramp(.40, .25, v0[:, 2]); size = (1 - .46 * head) * (1 - .22 * ramp(px(1180, 0)[0], px(1300, 0)[0], v0[:, 0])) * (1 - .22 * low)
    short = head * ramp(px(980, 0)[0], px(1120, 0)[0], v0[:, 0]); way = np.concatenate([flow(p, m) for p, m in zip(np.array_split(v0, 12), np.array_split(n0, 12))])
    lines = comb(v0, way, grows, .0136 * size * (1 + .42 * short) * (1 + .50 * quiet), .092 * size * (1 - .36 * short) * (1 - .50 * quiet) * (1 - .45 * np.maximum(ramp(-.06, .01, leg), ramp(-.05, .02, muzzle)))); print("grooves", lines[4], "points on them", len(lines[0]), flush=True)
    faint = np.maximum(grows, .40 * ramp(.090, .02, muzzle) * (1 - ramp(-.010, .004, outer)) * (1 - ramp(-.30, .02, eye)) * (v0[:, 0] > .3)); fine = comb(v0, way, faint, .0062 * size * (1 + .5 * quiet), .045 * size); print("fine ones", fine[4], flush=True)
    # onto the fine skin
    v, t, proud = finer(v0, t0, d["proud"]); a = spread(t, len(v))
    for k in (.6, -.62) * 3: v = v + k * (a @ v - v)
    n = normals(v, t); print("points", len(v), flush=True)
    muzzle, outer, leg, eye, head = places(v, d, proud); grows = coat(muzzle, outer, leg, eye); quiet = calm(v); low = ramp(.40, .25, v[:, 2])
    size = (1 - .46 * head) * (1 - .22 * ramp(px(1180, 0)[0], px(1300, 0)[0], v[:, 0])) * (1 - .22 * low); todo = np.flatnonzero(grows > .01); faint = np.maximum(grows, .40 * ramp(.090, .02, muzzle) * (1 - ramp(-.010, .004, outer)) * (1 - ramp(-.30, .02, eye)) * (v[:, 0] > .3))
    down, lip, mine = carve(v, n, todo, lines, .0084 * size * (1 + .18 * head) * (1 - .18 * quiet)); d2, _, _ = carve(v, n, np.flatnonzero(faint > .01), fine, .0024 * size, 16)
    tone = mine * ramp(.0, .06, grows); deep = .0150 * (.18 + .82 * size) * grows * (1 - .25 * quiet); high = -down + .34 * lip + .10 * tone * (1 - down)
    high = high + .5 * (a @ high - high); furrow = np.clip(down * 1.05, 0, 1) ** 2.2 * ramp(.05, .5, grows)
    lumps = noise(v, .11, 21) * .0032 * (1 - .6 * head) + noise(v, .035, 22) * .0010
    soft = 1 - ramp(-.30, .02, eye); thumb = np.sin((v @ unit(np.array([.4, .5, .75])) + .016 * noise(v, .05, 23)) * 2 * np.pi / .0058) * .00016 * ramp(.1, .6, noise(v, .07, 24)) * (1 - grows) * soft
    grain = rng.standard_normal(len(v)).astype(np.float32); grain = a @ (a @ grain); grain /= grain.std(); pits = -np.clip(noise(v, .010, 25, 2) - 1.0, 0, 1) * .0016 * (1 - grows)
    out = v + n * (deep * (high + .34) - .0030 * d2 * faint + (lumps + pits) * soft + thumb + grain * .00008 + soft * (1 - down) * (.00042 * noise(v, .0052, 26, 2) + .0007 * noise(v, .016, 27, 2)))[:, None]; out[:, 2] = np.maximum(out[:, 2], 0)
    # colours, as light: terracotta, and the grey-brown of muzzle, ears and feet
    lin = lambda *c: (np.array(c) / 255.) ** 2.2
    terra, warm, brown, foot = lin(140, 85, 60), lin(162, 105, 78), lin(105, 84, 71), lin(82, 60, 46)
    cloud = noise(v, .16, 31); col = terra + (warm - terra) * np.clip(.40 + .35 * cloud + .16 * tone, 0, 1)[:, None]; col *= (1 + .05 * tone + .05 * noise(v, .02, 32))[:, None]
    rub = noise(v, .006, 33, 2) * .010
    lock = .006 * tone; m = ramp(-.058, .030, muzzle + rub + lock)[:, None]; col = col * (1 - m) + m * (brown * (1 + .16 * noise(v, .06, 34) + .06 * noise(v, .012, 35))[:, None])
    under = ramp(.838, .752, v[:, 2] + .012 * noise(v, .05, 42)) * ramp(.704, .714, v[:, 2]) * ramp(.004, .020, np.abs(v[:, 1]) - .42 * np.clip(v[:, 2] - .752, 0, 1)); nose = ramp(.790, .830, v[:, 2]) * ramp(.60, .66, v[:, 0]) * (1 - ramp(.885, .925, v[:, 2]))
    lips = (under * m[:, 0] * .62)[:, None]; col = col * (1 - lips) + lips * lin(138, 98, 75); col = col * (1 - .30 * (nose * m[:, 0])[:, None])      # the upper lips are warmer, the nose round the nostrils is darker
    e = ramp(-.010, .004, outer + rub * .3)[:, None]; col = col * (1 - e) + e * lin(112, 84, 66) * (.92 + .10 * noise(v, .03, 36))[:, None]
    l = ramp(-.060, .034, leg + rub + lock)[:, None]; col = col * (1 - l) + l * (foot * (1 + .15 * noise(v, .06, 37) + .06 * noise(v, .012, 38))[:, None])
    lids = (ramp(-.25, .30, eye) * .75)[:, None]; col = col * (1 - lids) + lids * lin(140, 95, 71) * (1 - .10 * noise(v, .02, 41))[:, None]; rim = (ramp(.55, .80, eye) * .5)[:, None]; col = col * (1 - rim) + rim * lin(96, 60, 42)
    col = col * (1 - .62 * furrow ** 1.2)[:, None] * np.array([1, 1, 1])
    np.savez(OUT / "gravy.npz", v=out.astype(np.float32), t=t, col=np.clip(col, 0, 1).astype(np.float32), furrow=furrow.astype(np.float32), smooth=v.astype(np.float32), eye=d["eye"], ball=d["ball"])
    print("done", len(out), "points", len(t), "faces")


if __name__ == "__main__":
    main()
