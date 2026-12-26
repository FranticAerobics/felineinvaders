"""Gravy's coat, strand by strand: a soft undercoat, longer hair over it, tufts that part and fall over each other, and nowhere a line where it ends.

    ../../tools/venv/bin/python groom.py [how many, 1 is all of them]

Reads raw/skin.npz, writes raw/groom.npz: the strands with the spot on the flat map where each one grows, and raw/paint.npz: colour, wetness and more for every point of the skin.
"""
import sys
import numpy as np
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from form import OUT, opening, px
from helpers import flow, noise, normals, places, ramp, spread, unit
from skin import in_eye, lid_edges, line_of_mouth, nose_pad, on_nail, straight

rng = np.random.default_rng(2)
lin = lambda *c: (np.array(c) / 255.) ** 2.2
FOX, HONEY, DARK, GREY, SHIN, FOOT = lin(132, 78, 52), lin(192, 140, 102), lin(62, 38, 28), lin(86, 67, 57), lin(100, 68, 51), lin(72, 53, 43)


def where(p, d, proud, air, near):
    """What grows where. How long, how close, how thick; how much of the hair and of the skin is grey-brown, and how dark the legs are."""
    x, y, z = p.T; ay = np.abs(y); muzzle, outer, leg, eye, head = places(p, d, proud); muzzle = muzzle + .016 * noise(p, .035, 90); leg = leg + .022 * noise(p, .06, 91) + .010 * noise(p, .018, 89)
    ear = near(ramp(-.004, .014, proud)); torso = 1 - ramp(.12, .34, x + .25 * (z - .7))
    long = .070 + .024 * ramp(.42, .28, z) * torso + .012 * ramp(-.45, -.68, x) - .010 * ramp(.78, .90, z) * torso              # the belly and the rump long, the back a little shorter
    chest = np.exp(-(((x - .27) / .12) ** 2 + ((z - .56) / .13) ** 2)) * ramp(.20, .05, ay); long = long + .030 * chest           # a ruff on his chest
    long = long * (1 - head) + head * (.030 + .034 * ramp(.86, .70, z) * ramp(.52, .36, x) + .018 * np.exp(-((x - .30) / .06) ** 2) * ramp(.95, 1.01, z)); long *= 1 + .24 * noise(p, .10, 92) + .12 * noise(p, .035, 93)      # full cheeks, a mop on the crown; uneven, as hair is
    bare = ramp(-.17, .070, muzzle); long = long * (1 - bare) ** 1.25 + .0068 * bare                                            # shorter and shorter towards the nose, a down on it
    shin = ramp(-.25, .165, leg); long = long * (1 - shin) ** 1.30 + .0170 * shin * (.28 + .72 * ramp(.035, .12, z)) * (1 + .30 * noise(p, .045, 84))              # and all the way down the legs
    lids = ramp(-1.1, .10, eye); long = long * (1 - lids) + .0040 * lids; long = long * (1 - ear) + .0038 * ear
    nose = nose_pad(p) ; lip = np.exp(-(np.maximum(np.abs(z - line_of_mouth(y, d)) - .003, 0) / .006) ** 2) * ramp(.55, .60, x) * ramp(d["mouth"][0] * 1.25, d["mouth"][0] * .9, ay)
    many = 1 + 3.6 * ramp(.034, .008, long); many *= (1 - .985 * nose) * (1 - .93 * lip) * (1 - .30 * ramp(.10, .20, leg)) * ramp(.010, .040, z) * (1 - .25 * lids) * (1 - .45 * ear) * ramp(.42, .62, air)
    for s in (1, -1): a, b, o = in_eye(p, d, s); over, under, dist = lid_edges(a, b, o, s); edge = np.maximum(over / 1.45, under) + .030 * noise(p, .006, 86) + .025 * noise(p, .016, 85); here = (o > 0) * (np.hypot(a, b) < .075) * (dist < .085); many *= 1 - here * np.maximum(ramp(.150, .050, edge), .62 * ramp(.75, .25, edge)); long = long * (1 - .45 * here * ramp(.60, .10, edge))      # the edge of the lids is bare, and thinly haired round it
    for m in d["nails"]: many *= 1 - on_nail((p - m[:3]) @ np.stack([m[3:6], m[6:9], m[9:12]]).T)
    legs = ramp(-.085, .175, leg); cheek = ramp(.90, .74, z) * ramp(.030, .095, ay); bridge = ramp(.075, .015, ay) * ramp(.86, .95, z); mask = muzzle - .052 * cheek + .030 * bridge + .012 * np.sign(y) * ramp(.02, .08, ay) + .060 * noise(p, .085, 103) + .022 * noise(p, .030, 104)      # the dark of the muzzle runs up the bridge of the nose and gives way to red on the cheeks, in patches, never along a line
    grey = np.maximum(ramp(-.165, .085, mask) * (1 - .46 * ramp(.862, .935, z) * (1 - nose)), .92 * ear); return dict(long=long, many=np.clip(many, 0, None), grey=grey, legs=legs, nose=nose, lip=lip, head=head, ear=ear, lids=lids, muzzle=muzzle, leg=leg, chest=chest)


def shade(z, legs, grey, red):
    """From red to the warm brown of the legs, nearly black at the toes; grey-brown on the muzzle."""
    low = SHIN + (FOOT - SHIN) * ramp(.16, .05, z)[:, None]; c = red + (low - red) * legs[:, None]; return c + (GREY - c) * grey[:, None]


def paint(p, n, w, d, air, pits):
    """The skin: grey-brown and leathery where it is bare, warm under the hair; darker round the nose, warmer on the lips, dark in the folds."""
    x, y, z = p.T; col = shade(z, w["legs"], w["grey"], np.tile(lin(106, 66, 49), (len(p), 1)))
    col = col * (1 + .14 * noise(p, .055, 95) + .09 * noise(p, .014, 96) + .07 * noise(p, .005, 97, 2))[:, None]
    dark = (w["nose"] * (1 + .25 * noise(p, .03, 98)))[:, None]; col = col * (1 - .40 * np.clip(dark, 0, 1)); warm = np.exp(-(((z - .752) / .030) ** 2)) * ramp(.58, .64, x) * (1 - w["nose"]); col = col + (lin(140, 99, 79) - col) * (.42 * warm)[:, None]
    lips = np.exp(-((z - line_of_mouth(y, d)) / .0050) ** 2) * ramp(.56, .60, x) * ramp(d["mouth"][0] * 1.3, d["mouth"][0] * .9, np.abs(y)); col = col + (lin(78, 52, 45) - col) * (.70 * lips)[:, None]; rim, damp, flesh = np.zeros(len(p)), np.zeros(len(p)), np.zeros(len(p))
    for s in (1, -1):
        a, b, o = in_eye(p, d, s); rho = np.hypot(a / 1.15, b * 1.35); over, under, out_ = lid_edges(a, b, o, s); edge = np.maximum(over, under); here = (o > 0) * (np.hypot(a, b) < .062) * (out_ < .075); rim = np.maximum(rim, here * (.55 * ramp(.34, .02, edge) + .45 * ramp(.10, .01, edge))); damp = np.maximum(damp, here * np.maximum(ramp(.0520, .0500, out_), .26 * ramp(.14, .03, edge))); fold = here * (.42 * np.exp(-((over - .245 - .03 * np.sin(a * 60 + s)) / .035) ** 2) + .38 * np.exp(-((over - .62 - .04 * np.sin(a * 55 + 1)) / .045) ** 2) + .25 * np.exp(-((under - .185 - .025 * np.sin(a * 80 + s)) / .030) ** 2)) * ramp(.060, .036, np.abs(a)); col = col * (1 - fold)[:, None]; flesh = np.maximum(flesh, np.exp(-(((a - .0405) / .0085) ** 2 + ((b + .0125) / .0070) ** 2)) * ((o > .010) & (o < .0285)))
        col = col * (1 - .24 * (o > 0) * np.exp(-((rho - .040) / .016) ** 2))[:, None]
    col = col + (lin(66, 45, 37) - col) * (.92 * rim)[:, None]; col = col + (lin(116, 66, 58) - col) * flesh[:, None]; spots = np.clip(noise(p, .012, 99, 2) - .55, 0, 1) * np.maximum(w["grey"], w["legs"]); col = col * (1 - .8 * spots)[:, None]
    pore = cKDTree(pits).query(p, distance_upper_bound=.01, workers=-1)[0]; col = col * (1 - .55 * np.exp(-(np.minimum(pore, 1) / .0019) ** 2))[:, None]
    ear = w["ear"][:, None]; col = col * (1 - ear) + ear * (lin(112, 82, 69) * (1 + .13 * noise(p, .02, 100))[:, None]); nail = np.zeros(len(p))
    for m in d["nails"]: nail = np.maximum(nail, on_nail((p - m[:3]) @ np.stack([m[3:6], m[6:9], m[9:12]]).T))
    col = col + (lin(66, 52, 43) * (1 + .22 * noise(p * (1, 4, 1), .018, 101))[:, None] - col) * (.95 * nail)[:, None]; col = col * (.42 + .58 * ramp(.18, .80, air))[:, None]
    half, mid, front = d["mouth"]; inside = ramp(1.0, .86, np.sqrt(((x - front + .080) / .100) ** 2 + (y / .061) ** 2 + ((z - mid) / .039) ** 2)) * ramp(front - .012, front - .024, x) * ramp(.62, .45, air); col = col + (lin(104, 62, 57) * (1 + .15 * noise(p, .008, 102))[:, None] - col) * inside[:, None]      # the mouth from the inside
    wet = np.clip(.30 * w["nose"] * (1 + .35 * noise(p, .02, 87)) + .95 * np.maximum(damp, flesh) + .55 * lips + .42 * nail + .75 * inside, 0, 1); return np.clip(col, .001, 1), wet, nail


def way(p, n):
    """Which way it lies: down the body, with a cowlick on the crown, a whorl on his left thigh, and ruffles."""
    f = np.concatenate([flow(a, b) for a, b in zip(np.array_split(p, 12), np.array_split(n, 12))])
    k = (np.exp(-((p[:, 0] - .30) / .07) ** 2) * ramp(.95, 1.0, p[:, 2]))[:, None]; f = f + k * np.array([-.25, .75, .5])      # a cowlick: on the crown it lies to his left
    f = f - (f * n).sum(1, keepdims=True) * n; f = unit(f); a = (.34 * noise(p, .12, 104) + .30 * noise(p, .055, 105) + .20 * noise(p, .022, 106))[:, None]; return unit(f * np.cos(a) + np.cross(n, f) * np.sin(a))


def grow(tree, v, n, f, root, long, stand, bend, steps):
    """Along the skin and slowly away from it: a strand hugs the body it grows on. Gives points: strands x steps x 3."""
    q = root.copy(); out = np.empty((len(root), steps, 3), np.float32); i = tree.query(q, workers=-1)[1]; fk = f[i]; nk = n[i]; out[:, 0] = q - nk * .0008; T = np.linspace(0, 1, steps)
    for k in range(1, steps):
        t = T[k]; side = np.cross(nk, fk); d = unit(fk + side * (bend * (t - .3))[:, None]); q = q + d * (long * (T[k] - T[k - 1]) * (.80 + .25 * t))[:, None]; i = tree.query(q, workers=-1)[1]
        nk = unit(.55 * nk + .45 * n[i]); fk = unit(.45 * fk + .55 * f[i]); q = q - ((q - v[i]) * n[i]).sum(1, keepdims=True) * n[i]; out[:, k] = q + nk * (long * stand * (1 - np.exp(-2.6 * t)) / .926 * (1 - .22 * t * t))[:, None]
    return out


def whiskers(v, t, uv, n, p, d, fine, tree):
    """The stiff ones, each on its own: whiskers out of their pits, lashes, a few long hairs over the eyes and on the chin. No two alike, and one is broken off."""
    r = np.random.default_rng(21); steps = 14; T = np.linspace(0, 1, steps); face = np.zeros(len(v), int); face[t.ravel()] = np.repeat(np.arange(len(t)), 3); at, line, thick, tint = [], [], [], []
    def add(spot, way, long, fat, droop, c, curl=0.):
        i = tree.query(spot)[1]; q = v[i]; way = unit(np.array(way, float)[None])[0]; side = unit(np.cross(way, (0, 0, 1))[None])[0]; s_ = T * long
        line.append(q - way * .0015 + way[None] * s_[:, None] + np.array([0, 0, -1])[None] * (droop * long * T ** 2)[:, None] + side[None] * (curl * long * T ** 2)[:, None]); at.append(i); thick.append(fat); tint.append(c)
    def sweep(spot, way, long, fat, bend, c):
        i = tree.query(spot)[1]; q = v[i]; way = unit(np.array(way, float)[None])[0]; d_ = way[None] + bend[None] * (T ** 1.3)[:, None]; d_ = unit(d_); step_ = d_ * (long / (steps - 1)); line.append(q - way * .0015 + np.r_[np.zeros((1, 3)), np.cumsum(step_[:-1], 0)]); at.append(i); thick.append(fat); tint.append(c)
    pits = fine["pits"]
    for k, q in enumerate(pits):
        if k % 2: continue                                              # fourteen on each side, every one on its own
        i = tree.query(q)[1]; s = np.sign(q[1]); high = (q[2] - .765) / .035; way = 1.0 * n[i] + np.array([-.30, .55 * s, .16 * high + r.normal(0, .035)]); long = r.uniform(.085, .165) * (.62 if abs(q[1]) < .055 else 1.); long = .024 if k == 16 else long
        sweep(q, way, long, r.uniform(.00052, .00070), np.array([-.62 + r.normal(0, .06), 0, -.20 + .12 * high + r.normal(0, .05)]), lin(46, 34, 29) if r.random() < .5 else lin(176, 156, 138))
    for s in (1, -1):
        e = np.array(d["eyes"][0 if s > 0 else 1]); T3 = d["turn"][0 if s > 0 else 1]; ahead = 1 if T3[0][0] > 0 else -1; put = lambda a, b, o: e + T3.T @ np.array([ahead * a, b, o])
        a_, b_, o_ = in_eye(p, d, s); over, under, dist = lid_edges(a_, b_, o_, s); air = (o_ > .008) & (over > .015) & (over < .05) & (over > under) & (dist > .0525) & (dist < .06)
        for k in range(24):                                             # lashes on the back two thirds of the upper lid, hanging out over the eye
            a = np.interp(k + r.normal(0, .5), [0, 23], [-.037, .014]); own = np.flatnonzero(air & (np.abs(a_ - a) < .0022))
            if len(own) == 0: continue
            i = r.choice(own); add(v[i], T3.T @ np.array([ahead * (a * 14 + r.normal(0, .16)), -.62 + r.normal(0, .14), 1.]), r.uniform(.010, .019) * (1.15 if a < -.01 else .8), .00021, r.uniform(-.35, .05), lin(38, 26, 21))
        for k in range(5): add(put(-.026 + .013 * k + r.normal(0, .002), .053 + r.normal(0, .003), .035), T3.T @ np.array([ahead * (-.85 + r.normal(0, .12)), .50 + r.normal(0, .12), .75]), r.uniform(.026, .058), .00027, r.uniform(.15, .45), lin(150, 112, 84))
    for k in range(9): add((r.uniform(.56, .62), r.uniform(-.05, .05), .665), (r.uniform(-.1, .6), r.normal(0, .5), -1), r.uniform(.018, .045), .00036, .1, lin(60, 44, 36))
    at = np.array(at); f = face[at]; own = (t[f] == at[:, None]); spot = (uv[f] * own[..., None]).sum(1); return dict(w_p=np.array(line, np.float32), w_uv=spot.astype(np.float32), w_thick=np.array(thick, np.float32), w_tint=np.array(tint, np.float32))


def main():
    share = float(sys.argv[1]) if len(sys.argv) > 1 else 1.; d = dict(np.load(OUT / "form.npz")); s = np.load(OUT / "skin.npz"); fine = np.load(OUT / "fine.npz"); v, t, uv = s["v"].astype(np.float64), s["t"], s["uv"]
    proud = fine["proud"][cKDTree(fine["v"]).query(v, workers=-1)[1]]; n = normals(v, t).astype(np.float64); a = spread(t, len(v)); sm = n
    for _ in range(12): sm = unit(sm + a @ sm)      # the hair does not follow every wrinkle
    air = s["air"]; m = a.copy().tocsr(); m.data[:] = 1; count = np.maximum(np.asarray(m.sum(1)).ravel(), 1)
    def near(q):
        """The hollow of an ear belongs to the ear: whatever part of the head the ears cut off from the rest is filled in."""
        out = np.flatnonzero(q < .5); part = connected_components(m[out][:, out])[1]; q = q.copy(); q[out[part != np.bincount(part).argmax()]] = 1
        for _ in range(3): q = q + .5 * (a @ q - q)
        return q
    p = straight(v); w = where(p, d, proud, air, near); col, wet, nail = paint(p, n, w, d, air, straight(fine["pits"])); f = way(p, sm)
    tears = []
    for k, s_ in ((0, 1), (1, -1)):
        A = np.linspace(-.0355, .0395, 26); low = opening(A, s_)[1] + .0009; r = float(d["ball"]) + .0004; ahead = 1 if d["turn"][k][0][0] > 0 else -1; tears.append(np.array(d["eyes"][k]) + np.stack([ahead * A, low, np.sqrt(r * r - A * A - low * low)], 1) @ d["turn"][k])
    np.savez(OUT / "paint.npz", tears=np.array(tears), col=col.astype(np.float32), wet=wet.astype(np.float32), nail=nail.astype(np.float32), leather=w["nose"].astype(np.float32), grey=w["grey"].astype(np.float32), rest=p.astype(np.float32), ear=w["ear"].astype(np.float32), long=w["long"].astype(np.float32))
    T = cKDTree(v); many = w["many"]
    tri = v[t]; area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2; weight = area * many[t].mean(1); total = int(share * 265_000 * weight.sum()); print("skin", area.sum().round(2), "strands", total, flush=True)
    which = np.sort(rng.choice(len(t), total, p=weight / weight.sum())); r = np.sort(rng.uniform(size=(total, 2)), 1); b = np.stack([r[:, 0], r[:, 1] - r[:, 0], 1 - r[:, 1]], 1); at = lambda q: (q[t[which]] * (b[..., None] if q.ndim > 1 else b)).sum(1)
    root = at(v); long = at(w["long"]); head = at(w["head"]); grey = at(w["grey"]); legs = at(w["legs"]); ear = at(w["ear"]); chest = at(w["chest"]); spot = (uv[which] * b[..., None]).sum(1)
    kind = rng.choice(3, total, p=(.34, .62, .04)); kind = np.where(long < .012, 1, kind); own = np.choose(kind, (rng.uniform(.42, .68, total), rng.normal(.98, .10, total), rng.normal(1.22, .10, total))) * long; stand = np.choose(kind, (.62, .42, .78)) * rng.uniform(.8, 1.25, total) * (1 - .25 * head) * (1 + .30 * chest)
    # tufts: large ones, and small ones in them
    P = at(p); tuft = []
    for size, seed in ((.40, 1), (.17, 2)):
        gap = np.clip(size * long, .0032, None); c = rng.choice(total, int((1 / (gap ** 2 * many[t[which]].mean(1) * 265_000)).sum() * .95), replace=False, p=(lambda q: q / q.sum())(1 / np.maximum(gap, .003) ** 2 / np.maximum(many[t[which]].mean(1), .05))); m = cKDTree(root[c]).query(root + rng.normal(0, 1, root.shape) * (.16 * gap)[:, None], workers=-1)[1]; tuft.append((c, m)); print("tufts", len(c), flush=True)
    steps = 9; strand = grow(T, v, sm, f, root, own, stand, rng.normal(0, .30, total), steps); tt = np.linspace(0, 1, steps)
    for (c, m), hold, power in zip(tuft, ((.30, .86), (.20, .72)), (1.35, 1.1)):
        k = len(c); lead = grow(T, v, sm, f, root[c], long[c] * rng.normal(1.04, .10, k), .46 * rng.uniform(.6, 1.6, k) * (1 + .3 * chest[c]), rng.normal(0, .65, k), steps); grip = (rng.uniform(*hold, k)[m] * np.clip(own / np.maximum(long, 1e-6), 0, 1) ** .7)[:, None] * tt[None] ** power; grip = np.where((kind == 2)[:, None], grip * .25, grip)
        far = np.clip(own / np.maximum(long, 1e-6), .3, 1.15)[:, None] * tt[None] * (steps - 1); lo = np.clip(np.floor(far).astype(int), 0, steps - 2); fr = (far - lo)[..., None]; L = lead[m]; j = np.arange(total)[:, None]; goal = L[j, lo] * (1 - fr) + L[j, lo + 1] * fr + (root - root[c][m])[:, None] * (1 - .80 * tt[None, :, None]); strand += (goal - strand) * grip[..., None]
    wob = rng.uniform(0, 6.3, (total, 3)); strand += (np.sin(tt[None, :, None] * rng.uniform(5, 11, (total, 1, 1)) + wob[:, None]) * tt[None, :, None] * (.020 * own * (1 + 1.2 * (kind == 0)))[:, None, None]).astype(np.float32)
    # nothing goes under the skin
    flat = strand[:, 1:].reshape(-1, 3); i = T.query(flat, workers=-1)[1]; up = ((flat - v[i]) * sm[i]).sum(1); need = np.repeat(np.minimum(.0016, .10 * own), steps - 1); flat += sm[i] * np.clip(need - up, 0, .02)[:, None]; strand[:, 1:] = flat.reshape(total, -1, 3); strand[..., 2] = np.maximum(strand[..., 2], .0015)
    # the colours change from tuft to tuft and from hair to hair; grey hairs mingle with the red ones long before the skin turns grey
    big = rng.normal(0, 1, len(tuft[0][0]))[tuft[0][1]]; one = rng.normal(0, 1, total); cloud = noise(P, .16, 110); mix = lambda q, by: np.clip(q + rng.normal(0, by, total) * np.clip(4 * q * (1.15 - q), 0, 1), 0, 1); legs, grey = mix(legs, .30), mix(grey, .33)
    back = ramp(.62, .90, P[:, 2]) * ramp(.16, .02, np.abs(P[:, 1]) + .05 * cloud) * (1 - .55 * head); pale = ramp(.44, .30, P[:, 2]) * ramp(-.03, -.12, at(w["leg"])) + .55 * head * ramp(.86, .74, P[:, 2]); coat = FOX + (lin(104, 60, 41) - FOX) * (.75 * back)[:, None] + (lin(160, 106, 74) - FOX) * (.65 * pale)[:, None]      # darker along the spine, paler on the belly and the cheeks
    c = shade(P[:, 2], legs, grey, coat) * np.exp(.11 * big + .13 * one + .12 * cloud)[:, None]; m = np.maximum(grey, legs); guard = rng.random(total) < (.06 + .16 * back) * (1 - ear); c = np.where(guard[:, None], DARK * np.exp(.2 * one)[:, None], c)
    tip = c * 1.05 + (HONEY * np.exp(.10 * one)[:, None] - c) * (np.where(guard, .0, .30 + .10 * big.clip(-1, 1)) * (1 - .75 * m) * ramp(.002, .016, long))[:, None]; thick = np.where(kind == 0, .00036, np.where(kind == 2, .00042, .00050)) * np.clip(long / .045, .03, 1.05) ** .60 * rng.uniform(.75, 1.25, total) * np.where(guard, 1.15, 1)
    extra = whiskers(v, t, uv, n, p, d, fine, T)
    np.savez(OUT / "groom.npz", **extra, p=strand.astype(np.float32), uv=spot.astype(np.float32), root=c.clip(.001, 1).astype(np.float32), tip=tip.clip(.001, 1).astype(np.float32), thick=thick.astype(np.float32), kind=kind.astype(np.int8)); print("done", strand.shape, "longest", own.max().round(3))


if __name__ == "__main__":
    main()
