"""Gravy's coat, all of it clay: a solid body, and on it thousands of strands, laid side by side and over each other (strands.py). Nothing is cut out of the body but a few fine scratches; a dark line is the place where two strands meet.

    ../../tools/venv/bin/python fur.py [grid step, 0.00125 for the real one, 0.002 for a quick look] [--head, --feet: only his head or only his front legs, for a look at the strokes there]

Reads raw/form.npz, raw/field.npz and raw/field-head.npz, writes raw/clay.npz: the whole skin in one piece, and for every point which stroke it belongs to and how high it lies.
"""
import sys
from types import SimpleNamespace
from multiprocessing import get_context, shared_memory
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from skimage import measure
import feet, ridges, strands
from bodies import WALKS, stands as room
from form import CREASES, OUT, SIT, eared, height, cut, hall, lived_in, mouth_line, measures, paws, smooth, tooled_eye, union
from helpers import fine as small, flow, noise, places, ramp, unit, spread, still
if SIT: import bodies; figure = bodies.own()
import yawning                                                         # only for the one that yawns: where a spot was while his mouth was shut

FINE = float(sys.argv[1]) if len(sys.argv) > 1 else .00125
ONLY = "--head" in sys.argv; FEET = "--feet" in sys.argv
WILD = dict(tuft=1., tilt=1., stray=.25, bald=1., loose=.5, lap=.2, hand=1.)                # how irregular his coat is: the tufts, how far a stroke strays from its neighbours, the ones that run onto the nose, the bald smears, the loose ends and crumbs, the tongues of rust over the dark clay, the marks of a hand in the smooth clay. 0 would be a comb, 1 is what his pictures measure
CUTS = .80                                                            # so many strokes have a cut beside them
rng = np.random.default_rng(5); FIELD, WAS, MESH = {}, [], {}; UP = np.array([float(height(*k) - height(0., 0., 0.)) for k in np.eye(3)])      # which way is up from the floor


def where(p, d, proud):
    """How long a stroke is, how wide, how high, and how many there are, at every spot of the skin."""
    x, y, z = p.T; ay = np.abs(y); muzzle, _, leg, eye, head = places(p, d, proud); plain, raw_leg = muzzle, leg; muzzle = muzzle + .034 * noise(p, .040, 90); leg = leg + .010 * noise(p, .05, 91) + .012 * np.sign((x - .17 * SIT) * y) + .006 * np.sign(y)
    X, _, Z = p.T if SIT else room(p).T; torso = 1 - ramp(.12, .34, X + .25 * (Z - .7 - .1 * (not SIT))); neck = np.exp(-(((x - .26) / .11) ** 2 + ((z - .66) / .15) ** 2)) if SIT else np.exp(-(((X - .29) / .13) ** 2 + ((Z - .74) / .20) ** 2))      # on his neck and down his chest the strokes are longest
    long = .070 + .012 * ramp(.42, .28, Z) * torso + .010 * ramp(-.45, -.68, X) + .014 * neck; wide = np.full(len(p), .0098) + .0012 * ramp(-.45, -.68, X) - .0015 * neck
    cheek = ramp(.90, .78, z) * ramp(.05, .11, ay); crown = ramp(.97, 1.03, z) * ramp(.44, .36, x)
    long = long * (1 - head) + head * (.042 + .022 * cheek + .010 * crown); wide = wide * (1 - head) + head * (.0076 + .0015 * cheek + .0010 * crown)
    if SIT: long, wide, head = figure.strokes(p, long, wide, head)
    muzzle = muzzle - .030 * ramp(.88, .96, z); bare = .38 * ramp(-.055, .000, muzzle) + .62 * ramp(-.012, .046, muzzle); shin = .35 * ramp(-.110, .000, leg) + .65 * ramp(-.022, .060, leg); eye_ = eye + .24 * noise(p, .016, 137); lids = .35 * ramp(-.30, -.04, eye_ + .30 * noise(p, .050, 95)) + .65 * ramp(-.13, .05, eye_ + .18 * noise(p, .035, 96)); ear = np.maximum(ramp(.009, .021, proud), eared(p)[0]); sole = figure.under(p) if SIT else ramp(.05, .02, Z); half, mid = d["mouth"][:2]; lips = ramp(.52, .57, x) * ramp(half * 1.45, half * 1.12, ay) * ramp(mid + .040, mid + .024, z) * ramp(mid - .050, mid - .034, z); lips = np.maximum(lips, ramp(1.25, .85, np.sqrt(((x - d["spots"][2][0] + .018) / .046) ** 2 + ((z - mid) / .024) ** 2)))      # nothing grows on the lips or in the mouth, and for a finger's breadth behind the corner it is bare too
    lips = np.maximum(lips, ramp(.012, .004, hall(x, y, z, d["mouth"][2], d["mouth"][1])))      # nor on the palate and the cheeks inside
    if "home" in d: lips = np.maximum(ramp(.010, .006, yawning.room(p, d)), ramp(.030, .020, yawning.rim(p, d)))
    calm = np.maximum.reduce([bare, shin, lids, ear, sole, lips]); long = long * (1 - .30 * calm) * (1 + .22 * noise(p, .10, 92)); wide = wide * (1 - .46 * calm) * (1 + .16 * noise(p, .07, 93))
    high = (1 - calm ** 1.8 - .30 * shin * (1 - shin)) * (1 + .30 * noise(p, .13, 94)); edge = np.maximum.reduce([ramp(-.075, -.030, muzzle) * ramp(.036 + .034 * ramp(.865, .905, z), .004, muzzle), ramp(-.52, -.34, eye) * ramp(-.05, -.18, eye), .25 * ramp(-.15, -.09, leg) * ramp(-.005, -.030, leg)]) * (1 - lips) * (1 - ear) * (1 - sole); many = np.where(calm < .92, 1 - .55 * calm ** 2.5, 0)
    m = measures()["ear"]; root = np.exp(-((np.sqrt((x - m[0]) ** 2 + (z - m[2]) ** 2 + (ay - m[1]) ** 2) / m[3] - 1.4) / .7) ** 2); wild = np.clip(np.maximum.reduce([.50 + 0 * x, head, neck, root]) * (1 - .30 * cheek * head) * (.85 + .55 * noise(p, .14, 149)), 0, 1.2)      # the head, the neck and the roots of the ears are the wildest
    bald = WILD["bald"] * ramp(.30, .52, noise(p, .052, 150)) * np.clip(wild + .1, 0, 1); high = high * (1 - .55 * bald); many = many * (1 - .45 * bald)      # here and there the thumb slipped over it
    c = combed(p, d, plain, eye, leg, head, ear, lips, cheek, crown, np.maximum(bald, sole), long, wide); return dict(shin=raw_leg, plain=plain, sole=sole, lips=lips, wild=wild, bald=bald, long=long, wide=wide, high=np.clip(high, 0, 1.4), many=many * (1 - (.72 + .28 * ramp(-.16, -.07, plain)) * c["comb"]), calm=calm, head=head * (1 - calm), edge=np.maximum(edge * (1 - .94 * c["comb"]), figure.grazed(p)) if SIT else edge * (1 - .94 * c["comb"]), **c)


def combed(p, d, muzzle, eye, leg, head, ear, lips, cheek, crown, bald, long, wide):
    """He is not covered with strokes, he is combed: long cuts side by side, and the clay between them stands in round cords. How long they are at every spot, how far apart, how deep, how many. Towards the nose, the lids and the feet they get finer and shallower first, over a hand's breadth, then fewer, and the last ones are only grazes. In the last finger's breadth before the nose they are no cords any more but short dashes, straight and crisp, one here and one there in flat clay. The border is no line: the smooth clay reaches back into the coat in tongues."""
    x, y, z = still(p, d).T; at = muzzle + .010 * noise(p, .045, 90) + .008 * noise(p * (.45, 1, 1), .017, 151) + .006 * ramp(.28, .60, noise(p * (.55, 1, 1), .026, 152)) + np.interp(z, [.70, .775, .855, .915, .96], [-.004, -.016, -.004, -.004, .004]); lid = eye + .20 * noise(p, .030, 95)
    near = np.maximum.reduce([ramp(-.060 + .036 * ramp(.90, .84, z), .046 - .012 * ramp(.90, .86, z), at), ramp(-.50, .02, lid), ramp(-.12, -.008, leg), ear, lips]); graze = np.maximum.reduce([ramp(.000, .066 - .034 * ramp(.905, .865, z), at), ramp(.655, .688, x + .006 * noise(p, .030, 188)) * ramp(.885, .860, z), ramp(-.20, .10, lid), ramp(-.055, .000, leg), ear, lips, ramp(.072, .050, np.linalg.norm(p - d["spots"][1] * np.c_[np.ones(len(p)), np.sign(p[:, 1]), np.ones(len(p))], axis=1))]); face = ramp(.30, .70, head); flat = ramp(-.066, -.020, at) * face * (1 - np.maximum.reduce([ear, lips, ramp(-.40, .0, lid), ramp(-.10, .0, leg)])); on = 1 - ear      # the cords run round an ear and up to its edge, on the bowl itself there are none
    brow = ramp(.925, .960, z) * ramp(.27, .32, x) * face * (1 - np.maximum(ear, lips)); q_ = dict(comb=on, c_flat=flat, c_deep=np.maximum(.72 * (1 - near) + .28 * (1 - graze), .50 * flat * (graze < .90)) * (1 - .80 * bald) * (1 + .22 * noise(p, .09, 144)), c_many=on * (graze < .95) * (1 - .55 * bald) * (1 - .80 * ramp(.000, .032, at) * flat) * (1 - .45 * ramp(-.12, -.03, leg)), c_long=(face * (.050 + .022 * cheek) + (1 - face) * .98 * long * (1 - .45 * ramp(-.13, -.03, leg))) * (1 - .30 * near) * (1 - .42 * ramp(-.010, .045, at)) * (1 + .15 * noise(p, .10, 145)), c_wide=(.0060 * face + .0072 * (1 - face)) * (1 + .24 * noise(p, .06, 146)) * (1 - .34 * near) * (1 + .9 * graze ** 1.5) * (1 + .6 * bald) * (1 + .30 * flat), out=at, c_cord=.66 + .34 * np.maximum(ramp(.91, .83, z), 1 - face) + .22 * noise(p, .08, 147))
    short = np.maximum(brow, ramp(-.085, -.045, at) * face * .7); q_["c_long"] = q_["c_long"] * (1 - short) + .0190 * short; q_["c_wide"] = q_["c_wide"] * (1 - .8 * short) + .0056 * .8 * short; q_["c_deep"] = q_["c_deep"] * (1 + .55 * brow * (1 - graze)); return q_      # on his forehead and in the last finger's breadth before the nose: many short dark dashes, as long as a grain of rice, all one way


# How many degrees his strokes on the side of the head stand steeper than flow() has them, seen through the cameras of six of his pictures: a row for every height from .70 up in steps of .05, a column for every .06 from the ear (x .30) to the nose. It is low on the cheek that it counts
TURN = np.array([[0, -4, 0, 24, 40, 20, 4, -6], [3, 3, 4, 17, 36, 17, 4, -3], [2, 8, 7, 5, 14, 13, 16, 4], [-3, 7, 4, 2, 11, 5, 11, 0], [4, 4, 2, -5, 0, 2, 9, 4], [-6, -7, -3, -5, -3, 2, 2, 2], [-7, -8, -3, -3, 0, -1, 0, 0]], float)


def way(p, n, wild):
    """Which way it lies: down the body, with a cowlick on the crown and ruffles where the thumb slipped. And it lies in tufts: every hand's breadth of it leans a little its own way, clumps towards its tip or parts from it."""
    f = np.concatenate([flow(a, b) for a, b in zip(np.array_split(p, 12), np.array_split(n, 12))]); k = (np.exp(-((p[:, 0] - .30) / .07) ** 2) * ramp(.95, 1.0, p[:, 2]))[:, None]; f = f + k * np.array([-.25, .55, .4]); f = unit(f - (f * n).sum(1, keepdims=True) * n)
    a = (.26 * noise(p, .13, 104) + .16 * noise(p, .05, 105) - np.radians(map_coordinates(TURN, [(p[:, 2] - .70) / .05, (p[:, 0] - .30) / .06], order=1, mode="nearest")) * ramp(.22, .32, p[:, 0]) * ramp(.60, .70, p[:, 2]) * np.sign(p[:, 1]) * ramp(.02, .07, np.abs(p[:, 1])))[:, None]; f = unit(f * np.cos(a) + np.cross(n, f) * np.sin(a))
    r = np.random.default_rng(71); some = r.choice(len(p), min(len(p), 40000), replace=False); tree = cKDTree(p[some]); free = np.ones(len(some), bool); seat = []
    for i in range(len(some)):
        if free[i]: seat.append(some[i]); free[tree.query_ball_point(p[some[i]], .044)] = False
    seat = np.array(seat); lean, clump = r.normal(0, .15, len(seat)), r.uniform(-.20, .55, len(seat)); far, i = cKDTree(p[seat]).query(p, k=5, workers=-1); g = np.exp(-(far / .026) ** 2) + 1e-9; side = ((p[:, None] - p[seat][i]) * np.cross(n[seat], f[seat])[i]).sum(2) / .030; a = (WILD["tuft"] * wild * (g * (lean[i] - clump[i] * side)).sum(1) / g.sum(1))[:, None]; return unit(f * np.cos(a) + np.cross(n, f) * np.sin(a))


def parts(p):
    """Which piece of clay a spot is on, if his body says so (mass): a thigh that is pressed against his side has strokes of its own, and none runs over the fold between them."""
    return np.concatenate([figure.mass(figure.there(q)) for q in np.array_split(p, 12)]) if SIT and hasattr(figure, "mass") else None


def calmer(f, n, t, p, d, proud):
    """On the body the strokes lie side by side in long lines, a hand's breadth all one way: what wiggles in less than that is evened out. On the head every little turn is his own."""
    a = spread(t if parts(p) is None else np.concatenate([t[np.ptp(parts(p)[t], 1).max(1) < .2], np.arange(len(f))[:, None].repeat(3, 1)]), len(f)); g = f.copy()      # but not across a fold
    for _ in range(90): g = a @ g; g = g - (g * n).sum(1, keepdims=True) * n
    k = ramp(.70, .30, places(p, d, proud)[4])[:, None]; return unit(f * (1 - k) + unit(g) * k)


def sow(v, t, n, f, w, rng=rng):
    """Where the strokes begin: at random, but never two in the same place. The space round one is long and narrow, like the stroke itself."""
    a, b, c = (v[t[:, k]] for k in range(3)); area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2; m = lambda q: q[t].mean(1); each = .34 * m(w["long"]) * .92 * m(w["wide"]); weight = area * m(w["many"]) / each; k = int(weight.sum() * 5)
    i = rng.choice(len(t), k, p=weight / weight.sum()); r = np.sort(rng.random((k, 2)), 1); r = np.stack([r[:, 0], r[:, 1] - r[:, 0], 1 - r[:, 1]], 1); at = np.einsum("ij,ijk->ik", r, v[t[i]]); own = t[i, 0]
    A, B = .29 * w["long"][own], .68 * w["wide"][own]; tree = cKDTree(at); F, S = f[own], np.cross(n[own], f[own]); free = np.ones(k, bool); keep = []
    for j in range(k):
        if not free[j]: continue
        keep.append(j); q = np.array(tree.query_ball_point(at[j], A[j])); o = at[q] - at[j]; free[q[((o @ F[j]) / A[j]) ** 2 + ((o @ S[j]) / B[j]) ** 2 < 1]] = False
    keep = np.array(keep); return at[keep], own[keep]


def lay(tree, v, n, f, root, long, bend, steps=8, tilt=0., own=None, stiff=.5):
    """Along the skin, wherever the coat runs. Gives the line on the skin and the way up at every step. tilt: how far one goes its own way, across the others. own: a way of its own for each, whatever the coat does. stiff: how much one keeps the way it has, a tool does not follow every whim of the coat."""
    q = root.copy(); tilt = np.broadcast_to(tilt, len(q))
    for _ in range(3): i = tree.query(q, workers=-1)[1]; q = q - ((q - v[i]) * n[i]).sum(1, keepdims=True) * n[i]      # the root was set back in a straight line: down onto the skin with it
    F, N = f[i] if own is None else own, n[i]; P, U = [q.copy()], [N.copy()]
    for k in range(1, steps):
        s = np.cross(N, F); d = unit(F + s * (tilt + bend * (k / steps - .35))[:, None]); q = q + d * (long / (steps - 1))[:, None]; i = tree.query(q, workers=-1)[1]; N = unit(.45 * N + .55 * n[i]); F = unit(stiff * F + (1 - stiff) * f[i]) if own is None else d; q = q - ((q - v[i]) * n[i]).sum(1, keepdims=True) * n[i]; P.append(q.copy()); U.append(N.copy())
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


def scratches(v, t, n, f, w, tree, d, h, K):
    """Where the coat ends the tool only grazed the clay: thin shallow lines that run out into the smooth parts, further and further apart. And the few small folds under his eyes. Gives those of the legs as strokes for plough(), the others as cuts."""
    r = np.random.default_rng(41); root, own = sow(v, t, n, f, dict(long=np.full(len(v), .030), wide=np.full(len(v), .0086), many=w["edge"])); keep = r.random(len(own)) < .30 + .70 * w["edge"][own]; root, own = root[keep], own[keep]; top = np.flatnonzero((h[:, 0] > .53) & (h[:, 0] < .69) & (h[:, 2] > .872) & (w["calm"] > .72)); far = r.choice(top, 70, replace=False); far[-5:] = seats(np.random.default_rng(43), v, top, .034, tree, 5); root, own = np.r_[root, v[far]], np.r_[own, far]; k = len(own); L = r.normal(.027, .008, k).clip(.012, .046); L[-70:] = r.uniform(.012, .046, 70)      # and scratches up the bridge of the nose, the last five of them real cuts, long and thin
    graze = lay(tree, v, n, f, root - f[own] * (.45 * L)[:, None], L, r.normal(0, .34, k), 20); T = np.linspace(0, 1, 8); much = r.uniform(.70, 1.25, k) * (1 - .30 * w["calm"][own]); much[-5:] = (.60, .78, .66, .72, .60); L[-5:] = (.020, .052, .030, .044, .026); legs = K["on"][own] > .5; line, up = lay(tree, v, n, f, root - f[own] * (.45 * L)[:, None], L, r.normal(0, .34, k)); line, up, much_ = line[~legs], up[~legs], much[~legs]; wide = (.00150 * much_)[:, None] * np.interp(T, [0, .3, .6, 1], [.35, 1, 1, .35])[None]
    soft = lambda: r.normal(1, .16, (k, 20)).clip(.5, 1.5); fine = dict(line=graze[0], up=graze[1], long=L, side=np.where(r.random(k) < .75, 1., -1.) * np.sign(np.cross(graze[1][:, 10], graze[0][:, -1] - graze[0][:, 0]) @ UP + 1e-9), deep=.0011 * much, steep=.0010 * much ** .5, wide=.0021 * much, torn=r.normal(0, .00016, (k, 20)), rough=soft(), slack=soft(), head=.25 * L, skew=0 * L, tail=np.full(k, .7), fade=np.ones(k), slim=np.full(k, .6), cord=np.zeros(k, bool), point=np.ones(k), lip=.00035 * much, fall=np.full(k, .0020), round_=np.full(k, 1.5), swell=0 * L, dip=0 * L, dip_wide=np.full(k, .004), over=np.full(k, .3), curl=0 * L, streak=np.zeros((k, 24)), reach=np.full(k, .0062), big=np.zeros(k, bool), turn=1.4 + r.random(k)); fine = {a: b[legs] for a, b in fine.items()}; folds = []
    for s in (1, -1):
        e, R = (d["look"][0 if s > 0 else 1][0], d["look"][0 if s > 0 else 1][1:]) if "look" in d else (d["spots"][0] * (1, s, 1), d["turn"][0 if s > 0 else 1]); ahead = 1 if R[0][0] > 0 else -1; x = T
        for pts, _, _ in CREASES:                                       # the same ones that lie in the form, once more with a fine tool
            q = np.array(pts) + r.normal(0, .0010, (len(pts), 2)); q = q[[0, len(q) // 2, -1]]; q = np.stack([np.interp(x, [0, .5, 1], q[:, j]) - (4 * x * (1 - x)) * 0 for j in (0, 1)], 1); q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4; g = e + np.stack([ahead * q[:, 0], q[:, 1], np.full(len(x), .058)], 1) @ R
            for _ in range(4): i = tree.query(g)[1]; g = g - ((g - v[i]) * n[i]).sum(1, keepdims=True) * n[i]
            folds.append((g, n[tree.query(g)[1]]))
    line, up = np.concatenate([line, np.stack([a for a, _ in folds])]), np.concatenate([up, np.stack([b for _, b in folds])]); wide = np.concatenate([wide, np.repeat(.0015 * np.interp(T, [0, .5, 1], [.4, 1, .4])[None], len(folds), 0)]); high = np.r_[np.full(len(much_), .00105), np.full(len(folds), .00125)]
    much = np.r_[much_, np.full(len(folds), .81)]; low = np.r_[np.full(len(much_), .0034), np.full(len(folds), .0009)]; high[len(much_) - 5:len(much_)], low[len(much_) - 5:len(much_)] = .0004, .0012
    return fine, (line + up * (high[:, None] + low[:, None] * np.abs(2 * T - 1)[None] ** 2.4)[..., None], up, wide, np.full(wide.shape, .0027) * (much ** .5)[:, None])


def packed(line, room, order, least, busy=None, turns=(1, .58)):
    """Every cut runs until it comes too near to one that is there already, and stops: so they lie side by side a cord's width apart, no two on top of each other and no bare plate between them. busy: where one may not run at all. Gives the cut, and from which step to which."""
    k, m, _ = line.shape; flat = line.reshape(-1, 3); near = cKDTree(flat).query_ball_point(flat, room.ravel(), workers=-1); taken = np.zeros(k * m, bool); busy = taken.copy() if busy is None else busy; out = []; done = np.zeros(k, bool)
    for i, few in [(i, few) for few in turns for i in order]:      # the long ones first, then short fine ones where there is still room
        if done[i]: continue
        best, start = (0, 0), 0
        for q in range(m + 1):
            if q == m or busy[i * m + q] or taken[near[i * m + q]].any():
                if q - start > best[1] - best[0]: best = (start, q)
                start = q + 1
        if best[1] - best[0] >= few * least[i]: done[i] = True; taken[i * m + best[0]:i * m + best[1]] = True; out.append((i, best[0], best[1] - 1))
    return np.array(out)


def astray(r, k, wild):
    """How far strokes lean out of their row: most of them a little, one in twelve a lot."""
    return WILD["tilt"] * wild * np.where(r.random(k) < .08, r.normal(0, .36, k), r.normal(0, .085, k))


def hand(p, n, w, d, proud):
    """How the tool was held, at every spot of his body: how far apart the marks lie, how long, how deep they are and how many. Measured on four of his pictures: on the body a mark is 3 to 5 cm long and a good centimetre wide, and there is more calm clay than marks. They lie in drifts, thick on the flank and the nape, thin on the haunch, the shoulder and the upper arm. Only down the throat and the chest there are long furrows side by side (front), and there everything hangs straight down (breast)."""
    at = places(p, d, proud); low = ramp(-.26, -.07, at[2]); up_ = unit(UP); up = n @ up_; ahead = unit(np.array((1., 0, 0)) - up_[0] * up_); under = ramp(-.35, -.90, up); thigh = ramp(-.36, -.50, p[:, 0]) * ramp(.62, .48, p[:, 2]); neck = w.get("neck", at[4]); breast = ramp(.42, .84, n @ ahead + .16 * noise(p, .055, 211)) * ramp(.10, .20, p[:, 0]) * ramp(-.05, -.13, at[2]) * (1 - neck if SIT else ramp(.80, .60, p[:, 2] + .07 * noise(p * (1, 1, .4), .035, 212))); neck = neck * (1 - breast); torn = neck + .22 * noise(p, .040, 209, 2) * ramp(0, .25, neck); on, skull = ramp(1., .62, torn), ramp(.02, .50, torn)      # over the neck the cuts of the head go over into the marks of the body: for a hand's width there are both, one in between the other, and neither ends on a line
    hang = np.maximum(breast, ramp(.20, .12, np.abs(p[:, 1])) * ramp(.10, .20, p[:, 0]) * ramp(-.05, -.13, at[2]) * ramp(.25, -.05, up) * (1 - w.get("neck", at[4]) if SIT else ramp(.80, .60, p[:, 2]))); lean = .28 * ramp(.10, .24, np.abs(p[:, 1])) * np.sign(p[:, 1])      # also on the round of it, between his front legs; further out they spread a little, like a bib
    front = ramp(.47, .83, n @ ahead + .18 * noise(p, .06, 210)) * ramp(.10, .20, p[:, 0]) * ramp(-.10, -.20, at[2]) * ramp(-.50, -.22, up); limb = np.exp(-((at[2] + .20) / .09) ** 2) * ramp(.35, .75, np.abs(n[:, 1]))
    rest = np.maximum.reduce([.85 * ramp(.02, .48, noise(p, .075, 532, 2) + .10 * limb - .25 * front), w["sole"]]); slip = w["bald"]      # there are whole places that he left nearly calm
    gap = w["c_wide"] / (1 + .6 * slip) * (1.90 + .42 * on) * (1 - .22 * low) * (1 - .08 * thigh) * (1 - .40 * front) * (1 + .20 * noise(p, .09, 201)); long = w["c_long"] * (.92 - .02 * on) * (1 - .12 * low) * (1 - .15 * thigh) * (1 - .20 * under) * (1 - .15 * rest) * (1 + 1.1 * front) * (1 + .20 * noise(p, .12, 202)); deep = w["c_deep"] / (1 - .8 * slip) * .0125 * (1 + .30 * ramp(.1, .7, up)) * (1 - .15 * low) * (1 - .30 * under) * (1 - .30 * rest) * (1 - .30 * front) * (1 + .30 * noise(p, .07, 207))
    fade = (1 - w["calm"]) ** .8 * (1 - w["sole"]) * ramp(.034, -.034, at[2]) * (1 - .30 * under); near = (w["c_deep"] / .90).clip(0, 1.15) * (1 - w["calm"]) ** .5      # towards the nose, the lids and the feet the strands get lower, until the last ones hardly stand off the clay
    cords = (.0068 * on * fade + .0044 * (1 - on) * near) * (1 - .45 * slip) * (1 + .30 * noise(p, .09, 213) + .34 * noise(p, .030, 218)).clip(.3, 1.9) * (1 - .62 * ramp(.42, .74, noise(p, .050, 216))); wave = (.0138 * on + .0100 * (1 - on)) * (1 - .14 * low) * (1 - .10 * thigh) * (1 + .16 * noise(p, .08, 214) + .24 * noise(p, .030, 218)).clip(.62, 1.6); roll = (.084 * on + .86 * w["c_long"] * (1 - on)) * (1 - .25 * low) * (1 + .35 * front) * (1 + .20 * noise(p, .12, 215))      # his strands: how high, how far from one to the next, how long; here and there a hand leaned on him and pressed them flat
    q = small(p, d, at[0], at[3]) * (1 - on); cords, wave, roll = cords * (1 - .16 * (1 - on)) * (1 - .38 * q), wave * (1 - .20 * (1 - on)) * (1 - .40 * q), roll * (1 - .14 * (1 - on)) * (1 - .66 * q)
    dash = np.maximum.reduce([ramp(-.066, -.040, at[0]), ramp(-.62, -.34, at[3]), ramp(.930, .965, p[:, 2]) * ramp(.36, .41, p[:, 0])]) * (1 - on); cords = cords * (1 - dash)      # there no strand lies on him: the last finger's breadth before the nose, round the eyes and all over the forehead the tool only made short dark dashes in flat clay, as on his very first pictures. Rolls of clay there look like wet worms
    return dict(cords=cords, wave=wave, roll=roll, gap=gap, long=long, deep=deep, many=w["c_many"] / (1 - .55 * slip) * (1 - .35 * under) * (1 - .60 * rest) * on, rest=rest, on=on, skull=skull, front=front, breast=breast, hang=hang, lean=lean)


def hung(f, n, K):
    """On his breast the strokes hang straight down, on both sides alike: left to themselves they swirled there and met in the middle in a V."""
    up = unit(UP); side = unit(np.cross(up, (1., 0, 0))); down = np.cross(side, n) + .05 * (-up + (n @ up)[:, None] * n) + K["lean"][:, None] * (side - (n @ side)[:, None] * n); b = K["hang"][:, None]; f = unit(f * (1 - b) + unit(down) * b); return unit(f - (f * n).sum(1, keepdims=True) * n)      # straight as one sees it from the front; what falls simply runs to the lowest spot between his legs, from both sides


def single(line, L):
    """No two strokes of the comb end in the same pit, or the two look like an M or a fork. From the longest to the shortest: one that ends where another ends, or right on another, stops a little earlier, and if that does not help it is left out. Which are kept, and from where to where."""
    m = line.shape[1]; T = np.linspace(0, 1, m); pick = lambda g, s, e: np.stack([np.interp(s + (e - s) * np.linspace(0, 1, 2 * m), T, g[:, c]) for c in range(3)], 1); gap = lambda p, q: np.linalg.norm(p[:, None] - q[None], axis=2).min(); near = cKDTree(line.mean(1)).query_ball_point(line.mean(1), .06); done, part = {}, np.zeros((len(L), 2))
    for a in np.argsort(-L):
        rest = [done[b] for b in near[a] if b in done]
        for s, e in ((0, 1), (.15, 1), (0, .85), (.15, .85), (.3, 1), (0, .7), (.3, .85), (.15, .7), (.45, 1), (0, .55)):
            q = pick(line[a], s, e)
            if rest and ((e - s) * L[a] < .008 or gap(q[[0, -1]], np.concatenate([g[[0, -1]] for g in rest])) < .0046 or gap(q[[0, -1]], np.concatenate(rest)) < .0032 or gap(np.concatenate([g[[0, -1]] for g in rest]), q) < .0032): continue
            done[a] = q; part[a] = s, e; break
    print("single", len(done), "of", len(L), flush=True); return np.array(sorted(done)), part


def comb(v, t, n, f, w, tree, d, K):
    """The cuts on his head. Every one is a slit in a shallow trough, so that the clay beside it is round and not a plate with holes in it. Thin where the tool goes in, thin where it comes out, and a short one is never deep and never wide, or it would be a hole. No two are alike: bold ones next to fine ones, some split, some cross their neighbour, and a few run out onto the nose, much further than the rest."""
    r = np.random.default_rng(61); m = 18; T = np.linspace(0, 1, 8); root, own = sow(v, t, n, f, dict(long=.60 * w["c_long"], wide=.62 * w["c_wide"], many=w["c_many"] * K["skull"]), r); k = len(own); wild = w["wild"][own]
    L = w["c_long"][own] * np.exp(r.normal(0, .56, k) * wild).clip(.30, 2.6); bold = np.exp(r.normal(0, .32, k) * wild).clip(.5, 2.); tilt = astray(r, k, wild); bend = r.normal(0, .26, k) * (1 - .6 * w["c_flat"][own]) + WILD["tilt"] * (r.random(k) < .06) * r.normal(0, .8, k); line, up = lay(tree, v, n, f, root - f[own] * (.45 * L)[:, None], L, bend, m, tilt); here = tree.query(line, workers=-1)[1]
    i, a, b = packed(line, w["c_wide"][here] * bold[:, None], np.argsort(-L * r.uniform(.35, 1, k)), np.ceil(1 + (m - 1) * (.0185 / L).clip(.40, .95))).T; few = np.zeros(len(i))
    j = r.choice(len(i), int(.02 * len(i))); j = j[w["c_flat"][here[i[j], m // 2]] < .1]; mid = (.35 * a[j] + .65 * b[j]).astype(int); at, seat = line[i[j], mid], here[i[j], mid]; far = L[i[j]] * r.uniform(.35, .7, len(j)); lean = tilt[i[j]] + np.sign(r.normal(0, 1, len(j))) * r.uniform(.22, .48, len(j)); more = [(at, seat, far, lean, bold[i[j]] * .8, np.zeros(len(j)))]      # one splits
    j = r.choice(k, int(.03 * len(i))); j = j[(K["skull"][own[j]] > .8) & (w["c_flat"][own[j]] < .1)]; far = r.uniform(.016, .034, len(j)); more.append((root[j] - f[own[j]] * (.45 * far)[:, None], own[j], far, np.sign(r.normal(0, 1, len(j))) * r.uniform(.30, .65, len(j)), r.uniform(.6, 1.1, len(j)), np.zeros(len(j))))      # one crosses its neighbour
    q = v * (1, 1, 1) - d["spots"][1] * np.c_[np.ones(len(v)), np.sign(v[:, 1]), np.ones(len(v))]; out = np.flatnonzero((w["out"] > .012) & (w["out"] < .040 + .035 * ramp(.865, .905, v[:, 2])) & (w["comb"] > .5) & (np.linalg.norm(q, axis=1) > .066) & (v[:, 2] > .785)); j = []
    for g in r.choice(out, 400, replace=False, p=(lambda g: g / g.sum())(np.exp(-w["out"][out] / .034) * (1 + 2 * ramp(.89, .92, v[out, 2])))):
        if len(j) < 52 * WILD["stray"] and all(np.linalg.norm((v[g] - v[h]) * (.5, 1, 1)) > .013 for h in j): j.append(g)
    j = np.array(j, int); far = r.uniform(.017, .036, len(j)); more.append((v[j] - f[j] * (.3 * far)[:, None], j, far, r.normal(0, .22, len(j)), r.uniform(.5, .8, len(j)), r.uniform(.08, .32, len(j)) * np.exp(-w["out"][j] / .08)))      # and these run out onto the nose
    at, seat, far, lean, stout, some = (np.concatenate(g) for g in zip(*more)); l2, u2 = lay(tree, v, n, f, at, far, r.normal(0, .35, len(far)), m, lean); line, up, L, bold, a, b, few, i = np.concatenate([line, l2]), np.concatenate([up, u2]), np.r_[L, far], np.r_[bold, stout], np.r_[a, 0 * seat], np.r_[b, 0 * seat + m - 1], np.r_[few, some], np.r_[i, k + np.arange(len(far))]
    u = a[:, None] + (b - a)[:, None] * T[None]; q = np.minimum(u.astype(int), m - 2); u = (u - q)[..., None]; line, up = (g[i[:, None], q] * (1 - u) + g[i[:, None], q + 1] * u for g in (line, up)); up = unit(up); L = L[i] * (b - a) / (m - 1); bold = bold[i][:, None]
    ok, part = single(line, L); line, up, few, L, bold, part = (g[ok] for g in (line, up, few, L, bold, part)); u = (part[:, :1] + (part[:, 1:] - part[:, :1]) * T[None]) * 7; q = np.minimum(u.astype(int), 6); u = (u - q)[..., None]; line, up = (np.take_along_axis(g, q[..., None], 1) * (1 - u) + np.take_along_axis(g, q[..., None] + 1, 1) * u for g in (line, up)); L = L * (part[:, 1] - part[:, 0]); k = len(L); near = tree.query(line, workers=-1)[1]; room = (w["c_wide"][near] / .0060).clip(.5, 1.6)
    ahead = unit(np.gradient(line, axis=1)); wave = r.normal(0, .00070, line.shape[:2]); wave[:, 0] = 0; line = line + (np.cross(up, ahead) * wave[..., None]); a, b = r.uniform(.22, .62, k)[:, None], r.uniform(.40, .74, k)[:, None]; body = np.clip(np.minimum(.03 + .97 * T[None] / a, .05 + .95 * (1 - T[None]) / (1 - np.maximum(b, a + .02))), 0, 1)
    deep = (np.maximum(w["c_deep"][near], few[:, None]) * np.exp(r.normal(-.06, .46, k)).clip(.28, 2.)[:, None] * (L / .040).clip(.30, 1.10)[:, None] ** 1.1).clip(.02, None); size = (deep ** .5 * body ** .85 * bold ** .8).clip(None, 1.7); deep = (deep * body).clip(.02, 1.5)
    cord = w["c_cord"][near].clip(.35, 1.1); flat = w["c_flat"][near]; slit = np.minimum(.00165 * size * room.clip(.5, 1) ** .5, .042 * L[:, None] + .0002).clip(max(.0010, .8 * FINE)); return line + up * (.0009 * deep.clip(None, 1) + .0006 * (1 - deep).clip(0, None))[..., None], up, slit, .0019 * deep + .0009, line + up * (.0012 * size)[..., None], (np.minimum(.0043 * size * room.clip(.5, 1.2), .078 * L[:, None] + .0004) * (1 - .45 * flat)).clip(.0014, .0078), (.0010 * cord * deep ** 1.1 + .0004 * size) * (1 - .76 * flat), np.concatenate([line + np.cross(up, ahead) * q for q in (.0036, -.0036)])


def down(line, v, n, tree):
    """Lines near him, set down on his skin."""
    for _ in range(2): i = tree.query(line, workers=-1)[1]; line = line - ((line - v[i]) * n[i]).sum(2, keepdims=True) * n[i]
    return line


def carved(v, t, n, f, w, tree, K, there):
    """The coat of his body, the way it is in his pictures: calm clay, and in it separate marks of a knife that was pushed in, tilted and drawn out again. They lie side by side but none runs into the next one, no two are of one length or one depth, and there are places with hardly any. None runs over what is there already. Gives a list of strokes for plough()."""
    r = np.random.default_rng(61); m = 20; T = np.linspace(0, 1, m); gap, long = K["gap"], K["long"]
    if not SIT: j = tree.query(v * (1, -1, 1), workers=-1)[1]; g = np.where(v[:, 1:2] < 0, f[j] * (1, -1, 1), f); g = g - (g * n).sum(1, keepdims=True) * n; one = (K["on"] * (ramp(.26, .40, height(*v.T)) if WALKS else 1))[:, None]; f = unit(f * (1 - one) + unit(g) * one)      # his right side is combed like his left one, but for his legs when he walks
    a = ((.42 * (1 - .65 * K["hang"]) * noise(v, .036, 208, 2) - (0 if SIT else np.radians(13) * ramp(-.34, -.06, v[:, 0]) * ramp(.20, .04, v[:, 0]) * ramp(.35, .75, np.abs(n[:, 1])) * np.sign(v[:, 1]))) * K["on"])[:, None]; f = f * np.cos(a) + np.cross(n, f) * np.sin(a); MESH["ridges"] = rows = ridges.Ridges(v, n, f, K["cords"], K["wave"], unit(UP), parts(v), K["hang"]); MESH["fur"] = furred(v, t, n, f, w, tree, K, rows); root, own = sow(v, t, n, f, dict(long=.40 * long, wide=.40 * gap, many=K["many"]), r); k = len(own); wild = w["wild"][own]
    L = long[own] * np.exp(r.normal(0, .42, k)).clip(.4, 2.); tilt = astray(r, k, wild) * (.030 / L).clip(.15, 1) + r.normal(0, .07, k); line, up = lay(tree, v, n, f, root - f[own] * (.45 * L)[:, None], L, r.normal(0, .26, k) * (.045 / L).clip(.3, 1), m, tilt, stiff=.45); line = down(rows.valley(line), v, n, tree); order = np.argsort(-L * r.uniform(.5, 1, k)); on = parts(line.reshape(-1, 3)); cut_off = lambda a, b: (lambda u, j: (lambda q: tuple(g[j, q] * (1 - (u - q)[..., None]) + g[j, q + 1] * (u - q)[..., None] for g in (line, up)))(np.minimum(u.astype(int), m - 2)))(a[:, None] + (b - a)[:, None] * T[None], np.arange(len(a))[:, None])
    if on is not None:                                                  # a stroke ends where a fold begins
        on = on.reshape(k, m, -1); over = np.abs(on - on[:, m // 2, None]).max(2) > .45; at = np.arange(m); a, b = np.where(over & (at < m // 2), at + 1, 0).max(1), np.where(over & (at > m // 2), at - 1, m - 1).min(1); line, up = cut_off(a, b); L = L * np.maximum(b - a, 1) / (m - 1); order = order[(b - a)[order] >= 4]
    here = tree.query(line, workers=-1)[1]; busy = (K["rest"][here] > np.where(r.random(k) < .38, 2, r.uniform(.25, .9, k))[:, None]) | (cKDTree(there).query(line, distance_upper_bound=.02, workers=-1)[0] < .30 * gap[here]); room = .60 * gap[here] * np.exp(r.normal(0, .34, k)).clip(.5, 1.9)[:, None]; i, a, b = packed(line, room, order, np.ceil(1 + (m - 1) * np.maximum(.70, (1.6 * gap[own] / L).clip(0, .95))), busy.ravel(), (1, .62)).T; line, up = line[i], up[i]; line, up = cut_off(a, b); L = L[i] * (b - a) / (m - 1); main = len(i)
    lots = [[line, up, L, np.zeros(main, int)]]
    def more(at, seat, far, lean, kind): l, u = lay(tree, v, n, f, at - f[seat] * (.45 * far)[:, None], far, r.normal(0, .3, len(far)), m, lean, stiff=.72); return [l, u, far, np.full(len(far), kind)]
    at, seat = sow(v, t, n, f, dict(long=3.2 * gap, wide=1.6 * gap, many=K["many"] * ramp(-.30, .30, noise(v, .05, 205)) * (1 - .6 * K["rest"])), r); lots.append(more(at, seat, 1.5 * gap[seat] * np.exp(r.normal(0, .5, len(seat))).clip(.35, 2.4), r.normal(0, .16, len(seat)), 1))      # and fine ones between them
    line, up, L, fine = (np.concatenate(g) for g in zip(*lots)); return stroke(v, n, tree, K, line, up, L, fine > 0, r), main


def furred(v, t, n, f, w, tree, K, rows):
    """The strands of his fur, all over him: where they lie, how long, how wide and how high each of them is. They go on in the order of the coat, side by side in rows, and none runs over the fold between two pieces of him."""
    r = np.random.default_rng(301); m = strands.STEPS; high, wave, roll = K["cords"], K["wave"], K["roll"]; root, own = sow(v, t, n, f, dict(long=.86 * roll, wide=1.10 * wave, many=(high > .0004).astype(float)), r); k = len(own)
    L = roll[own] * np.exp(r.normal(0, .46, k)).clip(.34, 2.2); tilt = np.where(r.random(k) < .07, r.normal(0, .42, k), r.normal(0, .09, k)); line, up = lay(tree, v, n, f, root - f[own] * (.45 * L)[:, None], L, r.normal(0, .30, k), m, tilt, stiff=.6); near = rows.valley(line, .42, True); line = down(line + (near - line) * r.uniform(.55, 1., k)[:, None, None], v, n, tree); here = tree.query(line, workers=-1)[1]
    on = parts(line.reshape(-1, 3)); high = high[here]
    if on is not None: on = on.reshape(k, m, -1); high = high * (np.abs(on - on[:, m // 2, None]).max(2) < .45)
    half = .60 * wave[here] * np.exp(r.normal(0, .28, k)).clip(.5, 1.7)[:, None]; print("strands", k, flush=True); flat = 1 - K["on"][own]; return strands.Strands(line, n[here], np.minimum(half * (1 + .16 * flat[:, None]), .22 * L[:, None]), high, L, r, flat)


def stroke(v, n, tree, K, line, up, L, fine, r):
    """The shape of every single one: how wide, how deep, how round the clay beside it. The knife went in blunt and deep at one end, tilted, so that the lower side is a steep dark wall with a thin lip of clay pushed up along it, and the upper side comes down to it gently (on top of his back the steep one is the one next to the spine: from the side one sees it dark); then it was drawn out to nothing. It was one tool, but the hand made them deeper and shallower all the time, and nothing quite straight."""
    k, m, _ = line.shape; T = np.linspace(0, 1, m); mid = tree.query(line[:, m // 2], workers=-1)[1]; gap, deep0, rest = K["gap"][mid], K["deep"][mid], K["rest"][mid]; size = gap / .0170; side = np.cross(up[:, m // 2], unit(line[:, -1] - line[:, 0])); s = np.sign(side @ unit(UP) + .5 * side[:, 1] * np.sign(line[:, m // 2, 1]) + .35 * noise(line[:, m // 2], .10, 203) + r.normal(0, .18, k)); s[s == 0] = 1
    kind = np.where(~fine & (r.random(k) < K["front"][mid]), 3, r.choice(3, k, p=(.20, .62, .18))); pick = lambda *q: np.choose(kind, [r.uniform(*j, k) for j in q]); soft = lambda: (lambda g: np.stack([np.interp(T * 6, range(7), q) for q in g]))(r.normal(0, 1, (k, 7))); cord = kind == 3      # a gouge with a round bottom, a knife held at a slant, a slit; and on his chest a furrow between two strands
    full = np.where(fine, (.22 * gap * np.exp(r.normal(0, .25, k))).clip(.0030, None), pick((.50, .75), (.60, 1.00), (.28, .42), (.95, 1.30)) * gap * np.exp(r.normal(0, .12, k))); full = np.where(fine, 1., .45) * np.minimum(full, .30 * L); share = np.where(fine, r.uniform(.3, .5, k), pick((.30, .44), (.15, .26), (.35, .5), (.36, .54)))      # how wide it is, and how much of that is the lower side
    deep = np.where(fine, .16, pick((.50, .75), (.62, .95), (.50, .80), (.85, 1.15))) * deep0 * np.exp(r.normal(0, np.where(fine, .4, .34))).clip(.4, 1.7) * np.where(fine, 1, np.minimum(L / (2.4 * gap), 1.12) ** .6); deep = np.minimum(np.where(fine, 1., .40) * deep, .62 * full)
    wall = np.where(fine, share * full, np.minimum(np.maximum(share * full, 1.6 * FINE), .5 * full))      # never steeper than the grid can follow, or the wall gets teeth
    torn = (soft() + .20 * r.normal(0, 1, (k, m))) * (np.where(fine, .0002, np.where(r.random(k) < .14, .0010, .0005)) * size)[:, None]; torn[:, 0] = 0      # now and then the clay tore
    return dict(line=line, up=up, long=L, side=s, deep=deep, steep=wall, wide=full - wall, torn=torn, rough=(1 + np.where(cord, .42, .12)[:, None] * soft()).clip(.15, 1.7), slack=(1 + .10 * soft()).clip(.5, 1.5), head=np.where(cord, r.uniform(.28, .42, k) * L, np.minimum(np.exp(r.uniform(.2, 1.5, k)) * full + .001, .42 * L)), skew=np.where(fine | cord, 0, r.uniform(-.2, 1.2, k)), tail=np.where(cord, r.uniform(.50, 1., k), r.uniform(.75, 1., k)), fade=np.where(fine, .9, r.uniform(.6, 1.0, k)), slim=np.where(cord, .60, r.uniform(.5, .9, k)), cord=cord, point=np.where(cord, 2., np.where(fine, 1., r.uniform(1., 2.6, k))), round_=np.where(fine, 1.5, pick((1.8, 2.4), (-2.4, -1.4), (1.2, 1.7), (-3.0, -2.2))),
                lip=np.where(fine, .0002, pick((.0004, .0010), (.0010, .0024), (.0003, .0008), (.0002, .0009))) * size.clip(.4, 1.1), fall=r.uniform(.0024, .0048, k), swell=np.where(fine, .0001, pick((0, .0005), (0, .0006), (0, .0005), (.0002, .0010))) * size.clip(.4, 1.1), dip=np.where(cord, .36, .26) * deep, dip_wide=np.where(fine, .20, .40) * gap * r.uniform(.85, 1.2, k), over=r.uniform(0, .8, k), curl=np.where(fine | cord | (r.random(k) > .22), 0, r.uniform(.0004, .0012, k)) * size.clip(.4, 1.1), streak=r.normal(0, .00007, (k, 24)) * size.clip(.5, 1)[:, None], reach=np.maximum(1.1 * full, .80 * gap) + .002, big=~fine, turn=r.random(k) + .35 * fine)


def plough(job):
    """The tool goes over one slice of the smooth skin. First the clay sinks a little along every cut, so that what stands between two of them is a round cord and not a plate. Then stroke after stroke, in the order the hand made them; a later one cuts through the edges of the earlier ones. This is done on the skin itself and not in the grid, because an edge in the grid can never be sharper than its step. Gives how far out every point lies afterwards, how far it was pushed aside, the way onto an edge that is nearer than snap, and which stroke's lower edge, upper edge and bottom it is next to, and how far from them."""
    c, S, snap = job; q, n, h = MESH["q"][c], MESH["n"][c], MESH["h"][c].copy(); push, move, who, far_ = (np.full((len(q), 3), x) for x in (0., 0., -1., 1.)); near, low = np.full(len(q), 1.), np.zeros(len(q)); m = S["line"].shape[1]; tree = cKDTree(q); steps = np.linspace(0, 1, m); seen = []
    for j in range(len(S["long"])):
        P, U, L = S["line"][j], S["up"][j], S["long"][j]; c = np.unique(np.concatenate(tree.query_ball_point(P, S["reach"][j] + .5 * L / (m - 1)))).astype(int)
        if not len(c): seen.append(None); continue
        A, D = P[:-1], np.diff(P, axis=0); ll = (D * D).sum(1); o = q[c][:, None] - A[None]; t = np.clip(np.einsum("ijk,jk->ij", o, D) / ll, 0, 1); o = o - t[..., None] * D[None]; i = (o * o).sum(2).argmin(1); r = np.arange(len(c)); t, o = t[r, i], o[r, i]; u = t[:, None]; F = unit(np.gradient(P, axis=0)); F = unit(F[i] * (1 - u) + F[i + 1] * u); N = unit(U[i] * (1 - u) + U[i + 1] * u); side = np.cross(N, F) * S["side"][j]; faces = (n[c] * N).sum(1) > .2
        e, over, s = (o * side).sum(1), (o * F).sum(1), (i + t) / (m - 1); low[c] += S["dip"][j] * np.exp(-(e ** 2 + over ** 2) / S["dip_wide"][j] ** 2) * np.clip(5 * s + .4, 0, 1) * np.clip(1.3 - s, 0, 1) * faces; seen.append((c, e, over, s, side, faces, (i == 0) & (t == 0), i, t))
    cap = .0080; low = -cap * (1 - np.exp(-low / cap)) + MESH["cord"][job[0]]; h = h + low
    for j, it in enumerate(seen):
        if it is None: continue
        c, e, over, s, side, faces, first, i_, t_ = it; L = S["long"][j]; on = ((np.abs(over) < .0006) | ((i_ > 0) | (t_ > 0)) & ((i_ < len(S["line"][j]) - 2) | (t_ < 1))) & faces; g = lambda a: np.interp(s, steps, S[a][j]); x = s * L; ahead = np.sqrt(np.clip(1 - np.clip(1 - (x - S["skew"][j] * e) / S["head"][j], 0, 1) ** 2, 0, 1)) ** S["point"][j]; tail = np.clip((L - x) / (S["tail"][j] * L), 0, 1)      # wide open and deep at once, and out slowly to nothing; most begin as a point too. on: beside the stroke, not before or behind it; on the outside of a bend belongs to it, or a wedge of clay would stand there with an edge
        e = e + g("torn"); D_ = S["deep"][j] * ahead * tail ** S["fade"][j] * g("rough"); wide = ahead * tail ** S["slim"][j] * g("slack"); a, b = S["steep"][j] * wide + 1e-5, S["wide"][j] * wide + 1e-5; D_ = D_ * np.clip((a + b) / .0018 - .5, 0, 1); p = S["round_"][j]
        inside, z = on & (e > -a) & (e < b), -a - e; was, f, much = h[c], low[c], np.clip(D_ / .0030, 0, 1.2) * ramp(0, .9, x / S["head"][j]); lip, swell, far = S["lip"][j] * much, S["swell"][j] * much, .45 * S["dip_wide"][j]; top = lip + .5 * swell      # how high the clay stands on the lower edge, and on the upper one
        rise = on * np.where(z >= 0, lip * np.exp(-np.maximum(z, 0) / S["fall"][j]) + .5 * swell * np.exp(-(z / (1.4 * far)) ** 2), np.where(e < 0, top, swell * np.exp(-((e - b) / far) ** 2))); now = was + rise * np.clip((.0030 - was + low[c]) / .0025, 0, 1); streak = np.interp(np.abs(e) / .0009, range(24), S["streak"][j]) * np.clip(b / .003 - .5, 0, 1) * np.clip(6 * (1 - e / b), 0, 1)
        flat = S["round_"][j] < 0 and not S["cord"][j]; wall, floor = f + (now - f) * (np.abs(e / a) if flat else (e / a) ** 2) - D_ * (np.clip(1 - np.abs(e) / a, 0, 1) ** -p if S["cord"][j] else 1 - np.clip(np.abs(e) / a, 0, 1) ** (p if p > 0 else 1.)), f + (now - f) * (e / b) ** 2 + streak - D_ * (1 - np.clip(np.abs(e) / b, 0, 1) ** p if p > 0 else np.clip(1 - e / b, 0, 1) ** -p); over_ = now - np.where(e < 0, wall, floor); now = np.where(inside, now - np.maximum(over_, 0), now)      # both sides end exactly on the clay that was there, so its edge is one line. The knife's own side is flat: on a round one every point of the grid between the edge and the bottom would be a tooth
        if S["curl"][j]: front = np.where(first, -over, 1.); now = now + S["curl"][j] * np.exp(-((front - .0010) / .0016) ** 2) * np.exp(-(e / (.5 * (S["wide"][j] + S["steep"][j]))) ** 2) * faces      # where the tool went in, the clay rolled up a little
        thin = a + b < 1.2 * FINE; some = on & (D_ > .0006) & ~thin & (not S["cord"][j]); lines = [(np.where(e > -a, -np.minimum(e + a, 1.2 * over_), z), some), (np.where(e < b, np.minimum(b - e, 1.6 * over_), b - e), some), (-e, on & (D_ > .0002))]      # where the cut begins on the lower side and on the upper one, and the line where it is deepest
        gone = c[inside & (over_ > .0003)]; move[gone] = 0; near[gone] = 1.; who[gone] = -1; far_[gone] = 1.      # an edge that a later stroke took away
        for k, (z_, some) in enumerate(lines):
            hit = some & (np.abs(z_) < np.minimum(2.2 * FINE, np.abs(far_[c, k]))); who[c[hit], k] = S["id"][j]; far_[c[hit], k] = z_[hit]
            hit = some & (np.abs(z_) < np.minimum(snap, near[c])); near[c[hit]] = np.abs(z_[hit]); move[c[hit]] = z_[hit, None] * side[hit]
        h[c] = now; push[c] += (lip * np.where(z >= 0, np.exp(-np.maximum(z, 0) / S["fall"][j]), np.where(e < 0, (e / a) ** 2, 0.)) * on * S["over"][j])[:, None] * side
    return h, push, move, who, far_


def seamed(q, t, who, far):
    """Wherever a side of a triangle crosses an edge or the bottom of a cut, it gets a point exactly there, and the triangle is parted: so an edge is a line of points however coarse the grid was, and has no teeth."""
    for k in range(3):
        n, e = len(q), np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]).astype(np.int64), 1); a, b = far[e[:, 0], k], far[e[:, 1], k]; hit = (who[e[:, 0], k] >= 0) & (who[e[:, 0], k] == who[e[:, 1], k]) & (a * b < 0) & (np.minimum(np.abs(a), np.abs(b)) > .03 * FINE); key, back = np.unique(e[hit, 0] * n + e[hit, 1], return_inverse=True); at = np.full(len(e), -1, np.int64); at[hit] = back.ravel() + n; m = at.reshape(3, -1).T; many = (m >= 0).sum(1)
        u, w = key // n, key % n; f = (far[u, k] / (far[u, k] - far[w, k]))[:, None]; q = np.concatenate([q, q[u] * (1 - f) + q[w] * f]); own = np.where(who[u] == who[w], who[u], -1); new = far[u] * (1 - f) + far[w] * f; new[:, k] = 0; who, far = np.concatenate([who, own]), np.concatenate([far, new]); out = [t[many == 0]]; g, x = t[many == 3], m[many == 3]
        out += [np.stack(i, 1) for i in ((g[:, 0], x[:, 0], x[:, 2]), (x[:, 0], g[:, 1], x[:, 1]), (x[:, 2], x[:, 1], g[:, 2]), (x[:, 0], x[:, 1], x[:, 2]))]
        for i in range(3):
            one = (many == 1) & (m[:, i] >= 0); g, x = np.roll(t[one], -i, 1), m[one, i]; out += [np.stack((g[:, 0], x, g[:, 2]), 1), np.stack((x, g[:, 1], g[:, 2]), 1)]
            two = (many == 2) & (m[:, i] < 0); g, x = np.roll(t[two], -i - 1, 1), np.roll(m[two], -i - 1, 1); out += [np.stack((x[:, 0], g[:, 1], x[:, 1]), 1), np.stack((g[:, 0], x[:, 0], x[:, 1]), 1), np.stack((g[:, 0], x[:, 1], g[:, 2]), 1)]
        t = np.concatenate(out).astype(np.int32)
    return q, t


def along(q, flat, s):
    """Every pair of triangles is cut the other way where that is shorter: so their sides run along an edge and along the bottom of a cut and not across it, or a crisp edge would have teeth. flat: the same points before the tool came, there nothing may turn over."""
    for _ in range(7):
        rough = np.flatnonzero(np.ptp(np.linalg.norm(q[s] - q[np.roll(s, 1, 1)], axis=2), axis=1) > .0002); t = s[rough].astype(np.int64); e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); top, own = np.concatenate([t[:, 2], t[:, 0], t[:, 1]]), np.tile(np.arange(len(t)), 3); key = e.min(1) * len(q) + e.max(1); o = np.argsort(key, kind="stable"); same = np.flatnonzero(key[o[1:]] == key[o[:-1]]); i, j = o[same], o[same + 1]
        a, b, c, d = e[i, 0], e[i, 1], top[i], top[j]; long = lambda x, y: np.linalg.norm(q[x] - q[y], axis=1); gain = long(a, b) - long(c, d); k = np.flatnonzero(gain > .12 * long(a, b)); i, j, a, b, c, d, gain = (x[k] for x in (i, j, a, b, c, d, gain)); face = lambda x, y, z: np.cross(flat[y] - flat[x], flat[z] - flat[x]); N = face(a, b, c) + face(b, a, d); size = (N * N).sum(1); ok = ((face(c, a, d) * N).sum(1) > .12 * size) & ((face(d, b, c) * N).sum(1) > .12 * size)
        near = np.minimum(c, d) * len(q) + np.maximum(c, d); at = np.searchsorted(key[o], near).clip(max=len(o) - 1); ok &= key[o][at] != near; i, j, a, b, c, d, gain = (x[ok] for x in (i, j, a, b, c, d, gain)); best = np.zeros(len(t)); np.maximum.at(best, own[i], gain); np.maximum.at(best, own[j], gain); k = (gain == best[own[i]]) & (gain == best[own[j]]); s[rough[own[i[k]]]], s[rough[own[j[k]]]] = np.stack([c, a, d], 1)[k], np.stack([d, b, c], 1)[k]
        if k.sum() < 200: break
    return s


def tooled(q, s, S, tree, n, skin):
    """All the strokes over the whole skin. skin(q): how high a point lies over the bare form before that. The ridges are there first (ridges.py), and every cut goes in from their valleys. Gives the new points, triangles, and the height of every point."""
    def over(snap):
        MESH.update(q=q, n=unit(sum(n[i] * (1 / (far + 1e-6))[:, None] for far, i in zip(*(k.T for k in tree.query(q, k=3, workers=-1))))), h=skin(q), cord=np.zeros(len(q))); MESH["cord"] = strands.heights(MESH["fur"], q, MESH["n"]) + .22 * ridges.heights(MESH["ridges"], q); parts = np.array_split(np.argsort(q[:, 0]), 84); jobs = []
        for c in parts: x = q[c]; lo, hi = x.min(0) - .022, x.max(0) + .022; on = ((S["line"].max(1) > lo) & (S["line"].min(1) < hi)).all(1); jobs.append((c, {a: b[on] for a, b in S.items()}, snap))
        with get_context("fork").Pool(14) as pool: res = pool.map(plough, jobs, chunksize=1)
        out = [np.zeros((len(q), *a.shape[1:])) for a in res[0]]
        for c, g in zip(parts, res):
            for a, b in zip(out, g): a[c] = b
        return out
    S = dict(S, id=np.arange(len(S["long"]))); q = q + over(.22 * FINE)[2]; q, s = seamed(q, s, *over(0)[3:]); h, push = over(0)[:2]; flat, q = q, q + MESH["n"] * (h - MESH["h"])[:, None] + push; return q, along(q, flat, s), h


def burr(combs, tree, v, n):
    """What the tool pushed aside on his head: along one side of a cut now and then a thin raised edge of clay, never even (on every cut it would make hollow plates of the round cords), and at the end, where the tool came out, a torn lip or a crumb now and then."""
    r = np.random.default_rng(91); line, up, dip, low = combs[4], combs[1], combs[5], combs[6]; k = len(line); T = np.linspace(0, 1, 8); ahead = unit(np.gradient(line, axis=1)); s = np.sign(r.normal(.25, 1, k)); much = np.exp(r.normal(-.15, .45, k)).clip(.3, 1.8)[:, None] * (low / .0032).clip(0, 1.15) * r.uniform(.70, 1.30, (k, 8)); some = np.flatnonzero((r.random(k) < .20) & (low.max(1) > .0020))
    edge = line + np.cross(up, ahead) * (s[:, None] * (.92 * dip + .0006))[..., None]; i = tree.query(edge, workers=-1)[1]; edge = edge - ((edge - v[i]) * n[i]).sum(2, keepdims=True) * n[i]; half = (.0014 + .0009 * much) * np.interp(T, [0, .2, .8, 1], [.5, 1, 1, .7])[None]; a = (edge + up * (.0009 * much - .0013)[..., None])[some], up[some], half[some], (.0011 + .0006 * much)[some]
    end = np.flatnonzero((r.random(k) < .10) & (low.max(1) > .0022)); m = np.linspace(-.5, 1, 8)[None, :, None]; L = r.uniform(.0025, .0060, len(end)); turn = r.normal(0, .5, len(end))[:, None]; way_ = unit(ahead[end, -1] + np.cross(up, ahead)[end, -1] * turn); b = line[end, -1][:, None] + m * (way_ * L[:, None])[:, None] + up[end, -1][:, None] * (.0002 + .0008 * r.random((len(end), 1, 1)) * (m + .5)), np.repeat(up[end, -1:], 8, 1), r.uniform(.0012, .0021, len(end))[:, None] * np.interp(T, [0, .4, 1], [.6, 1, .6])[None], r.uniform(.0010, .0016, len(end))[:, None] * np.ones((1, 8))
    return [np.concatenate(q) for q in zip(a, b)]


def crumbs(q, s, h, S, n):
    """What the tool left behind on the body: a few crumbs and little rolls of clay, most of them at the tip of a strand, pressed flat so that none stands off the outline."""
    r = np.random.default_rng(91); L = MESH["fur"]; k = len(L.line); j = r.choice(np.flatnonzero(L.high.max(1) > .0035), int(.035 * k), replace=False); at = np.where((r.random(len(j)) < .7)[:, None], L.line[j, -1], L.line[j, r.integers(3, strands.STEPS, len(j))]); tree = cKDTree(q)
    seat = tree.query(at + r.normal(0, .0025, at.shape), workers=-1)[1]; half = np.exp(r.normal(np.log(.0020), .35, len(j))).clip(.0012, .0044); turn = unit(r.normal(0, 1, (len(j), 3))); slim = r.uniform(.30, 1, len(j)); tall = r.uniform(.35, .85, len(j)); near = tree.query_ball_point(q[seat], half / slim * 1.05, workers=-1); up = np.zeros(len(q))
    for i, c in enumerate(near): o = q[c] - q[seat[i]]; u = o @ turn[i]; d2 = ((o * o).sum(1) - u * u + (u * slim[i]) ** 2) / half[i] ** 2; up[c] = np.maximum(up[c], tall[i] * half[i] * np.sqrt(np.clip(1 - d2 ** 1.6, 0, 1)))
    return q + n * up[:, None], h + up


def loose(v, t, n, f, w, tree, K):
    """What lies on top of the coat: small tufts of cords that clump at their tips, with ends that stand up a little but never leave the clay (one that hung over a cut was a loop in the air), so that the outline of his head is not a line; and crumbs and rolls of clay that the tool left behind. Behind the ears there is nothing of it, the outline of his body is one calm line, and nothing hangs from his chin."""
    r = np.random.default_rng(81); T = np.linspace(0, 1, 8); free = (w["calm"] < .04) & (w["bald"] < .3) & (n[:, 2] > -.25); chance = np.where(free, w["wild"] ** 3, 0) * (.4 + 2.5 * ramp(.60, .95, n[:, 2]) * w["head"] + 1.5 * np.exp(-((v[:, 0] - .16) / .09) ** 2) * ramp(.75, .95, v[:, 2])); a, b, c = (v[t[:, k]] for k in range(3)); area = np.linalg.norm(np.cross(b - a, c - a), axis=1); g = chance[t[:, 0]] * area; seat = t[r.choice(len(t), int(80 * WILD["loose"]), p=g / g.sum()), 0]; seat = seat[K["on"][seat] < .5]
    each = r.integers(1, 5, len(seat)); own = np.repeat(seat, each); place = np.concatenate([np.arange(q) - (q - 1) / 2 for q in each]) * r.uniform(.8, 1.3, len(own)); L = np.repeat(r.uniform(.020, .044, len(seat)), each) * r.uniform(.65, 1.25, len(own)); half = r.uniform(.0019, .0033, len(own)); side = np.cross(n[own], f[own]); root = v[own] + side * (place * .0062)[:, None] - f[own] * (L * r.uniform(.3, .6, len(own)))[:, None]
    line, up = lay(tree, v, n, f, root, L, r.normal(0, .45, len(own)), 8, -place * r.uniform(.05, .22, len(own)) + np.repeat(r.normal(0, .22, len(seat)), each)); wide = half[:, None] * np.interp(T, [0, .25, .6, .88, 1], [.45, .9, 1, .72, .34])[None]; rise = np.repeat(r.uniform(.2, 1, len(seat)) ** 1.5, each) * r.uniform(.4, 1.1, len(own)); lift = (np.interp(T, [0, .25, .6, 1], [-1.3, -.25, .05, .30])[None] * half[:, None]) + rise[:, None] * .0046 * T[None] ** 2.6; lift = np.minimum(lift, .50 * wide); first = line + up * lift[..., None], up, wide, .80 * wide
    g = np.where(free, w["wild"], 0)[t[:, 0]] * area; own = t[r.choice(len(t), int(45 * WILD["loose"]), p=g / g.sum()), 0]; own = own[K["on"][own] < .5]; k = len(own); roll = r.random(k) < .35; L = np.where(roll, r.uniform(.007, .014, k), r.uniform(.0012, .0040, k)); half = np.where(roll, r.uniform(.0012, .0020, k), r.uniform(.0010, .0019, k)); line, up = lay(tree, v, n, f, v[own], L, r.normal(0, .8, k), 8, r.uniform(-1.3, 1.3, k)); wide = half[:, None] * np.interp(T, [0, .3, .7, 1], [.7, 1, .95, .6])[None] * r.uniform(.85, 1.15, (k, 8))
    return [np.concatenate(q) for q in zip(first, (line + up * (.35 * half)[:, None, None], up, wide, .85 * wide))]


def uphill(v, n, s, who, tree):
    """Which way the border is crossed: along the skin, from the coat to the smooth clay."""
    g = np.zeros((len(v), 3)); i = tree.query(v[who], k=60, workers=-1)[1]; e = v[i] - v[who][:, None]; ds = s[i] - s[who][:, None]; g[who] = np.linalg.solve(np.einsum("ijk,ijl->ikl", e, e) + 1e-7 * np.eye(3), np.einsum("ijk,ij->ik", e, ds)[..., None])[..., 0]; g = g - (g * n).sum(1, keepdims=True) * n; return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)


def seats(r, v, who, gap, tree, most=9999):
    """Spots at random, none nearer to another one than the gap."""
    free = np.zeros(len(v), bool); free[who] = True; out = []
    for i in r.permutation(who):
        if len(out) >= most: break
        if free[i]: out.append(i); free[tree.query_ball_point(v[i], gap)] = False
    return np.array(out, int)


def laps(v, n, f, w, tree, d):
    """Where the coat ends, the rust clay lies over the dark one: a thumb drew it out in tongues, some pointed and some blunt, no two of one length, every one with an edge and a little thickness; and here and there the dark reaches up between them. Broad flat ones on the legs that run out into it, a few fine ones on the nose."""
    r = np.random.default_rng(101); T = np.linspace(0, 1, 8); all_ = []
    holes = np.min([np.linalg.norm(v - d["spots"][1] * (1, s, 1), axis=1) for s in (1, -1)], 0)
    for s, gap, first, (mean, off, most), fat, thick, odds, own, ok, stub, pale, rise in ((w["plain"], .0072, (-.040, -.018), (.001, .009, .024), (.0023, .0040), (.0011, .0018), .74, .75, (v[:, 2] > .775) & (w["lips"] < .05) & (holes > .056), .75, (1., 1.), .25),):
        near = np.flatnonzero((np.abs(s) < .10) & ok); up = uphill(v, n, s, near, tree); same = np.sign((up * f).sum(1, keepdims=True) + 1e-9); g = unit(rise * up + (1 - rise) * same * f + 1e-9); i = seats(r, v, near[(s[near] > first[0]) & (s[near] < first[1])], gap, tree); i = i[(r.random(len(i)) < odds * WILD["lap"]) & (noise(v[i], .042, 161) > -.42)]
        patch = noise(v[i], .042, 161); k = len(i); blunt = r.random(k) < stub; end = (mean + off * r.normal(0, 1, k) + .030 * patch - .006 * blunt).clip(-.014, most); L = (end - s[i] + .010).clip(.014, .11); half = r.uniform(*fat, k) * np.where(blunt, 1.75 if own < .5 else 1.1, 1.); high = r.uniform(*thick, k)
        line, top = lay(tree, v, n, g, v[i] - g[i] * .010, L, r.normal(0, .30, k), 8, r.normal(0, .10, k)); wide = half[:, None] * np.where(blunt[:, None], np.interp(T, [0, .2, .8, .93, 1], [.75, 1, 1, .95, .72])[None], np.interp(T, [0, .2, .5, .8, 1], [.75, 1, .94, .72, .40])[None]) * r.uniform(.84, 1.16, (k, 8)); H = high[:, None] * np.ones(8)[None]; lift = -H * np.interp(T, [0, .25, .8, 1], [1.5, .42, .36, .58])[None]
        all_.append((line + top * lift[..., None], top, wide, H, np.where(r.random(k) < (.3 if own < .5 else .5), r.uniform(.45, .88, k), 1.)[:, None] * (1 - (1 - r.uniform(*pale, k))[:, None] * np.interp(np.linspace(0, 1, 28), [.30, 1], [0, 1])[None])))      # on the legs it was rubbed thinner and thinner, until the dark clay shows through
    return [np.concatenate(q) for q in zip(*all_)]


def tips(v, n, f, w, tree, home):
    """In front of an ear the coat does not stop at the edge: some thick strokes hang over it, one below the other, their ends free above the dark hollow."""
    r = np.random.default_rng(109); T = np.linspace(0, 1, 8); _, off, _, _, flat = eared(home); near = np.flatnonzero(np.abs(off) < .07); up = uphill(v, n, -off, near, tree); back_ = uphill(v, n, -flat[:, 0].clip(-3, 3), near, tree); g = unit(.45 * up + .80 * back_ + 1e-9); i, half = [], []
    for s in (1, -1):
        at = near[(home[near, 1] * s > 0) & (flat[near, 0] > .1) & (np.abs(off[near] - .013) < .004)]; b = .16
        while b > -1.05: h = r.uniform(.0037, .0056); i.append(at[np.argmin(np.hypot(flat[at, 1] - b, 20 * (off[at] - .013)))]); half.append(h); b -= (2 * h + r.uniform(.0006, .0030)) / measures()["ear"][3]
    i, half = np.array(i), np.array(half); k = len(i); high = r.uniform(.0016, .0025, k); over = np.where(r.random(k) < .70, r.uniform(.001, .007, k), r.uniform(-.001, .006, k)); back = r.uniform(.014, .030, k); L = off[i] + over + back
    line, top = lay(tree, v, n, g, v[i] - g[i] * back[:, None], L, r.normal(0, .10, k), 8, r.normal(0, .07, k)); free = (T[None] * L[:, None] - (back + off[i])[:, None] + .0085).clip(0, None)      # past the edge a stroke goes straight on: it does not fall into the hollow
    for j in range(k):
        q = np.flatnonzero(free[j] > 0)
        if len(q) and q[0] > 1: e = q[0] - 1; way_ = unit(unit(line[j, e] - line[j, max(e - 3, 0)]) + .06 * top[j, e]); line[j, q] = line[j, e] + way_ * (T[q] - T[e])[:, None] * L[j]; top[j, q] = top[j, e]
    wide = half[:, None] * np.interp(T, [0, .25, .60, .85, 1], [.60, .95, 1, .78, .42])[None] * r.uniform(.90, 1.10, (k, 8)); H = high[:, None] * np.interp(T, [0, .3, .8, 1], [.8, 1, .95, .70])[None]; lift = H * np.interp(T, [0, .25, .7, 1], [-1.3, -.35, .12, .05])[None]
    return line + top * lift[..., None], top, wide, H, np.ones((k, 28))


def folds(v, n, f, w, tree, d):
    """Fine marks in the smooth clay. Where it is hollow it was bent and pressed: creases across the ankle and in the clefts between the toes, one often beside another. Down the shins a tool slid now and then and left a few furrows side by side. And small nicks round the nostrils and over the lips."""
    r = np.random.default_rng(103); T = np.linspace(0, 1, 8); who = np.flatnonzero((w["shin"] > .006) & (w["sole"] < .4)); i = tree.query(v[who], k=44, workers=-1)[1]; a = unit(f[who] - (f[who] * n[who]).sum(1, keepdims=True) * n[who] + 1e-9); b = np.cross(n[who], a); two = lambda q: np.stack([(q * a[:, None]).sum(2), (q * b[:, None]).sum(2)], 2)
    E, D = two(v[i] - v[who][:, None]), two(n[i] - n[who][:, None]); S = np.linalg.solve(np.einsum("ijk,ijl->ikl", E, E) + 1e-9 * np.eye(2), np.einsum("ijk,ijl->ikl", E, D)); val, vec = np.linalg.eigh((S + S.transpose(0, 2, 1)) / 2); hollow = np.zeros(len(v)); hollow[who] = -val[:, 0]; along = np.zeros((len(v), 3)); along[who] = vec[:, 0, 1:2] * a + vec[:, 1, 1:2] * b      # how hollow, and which way the valley runs
    at, way_, far, half, deep = [], [], [], [], []; put = lambda p, g, L, h, q: (at.append(p), way_.append(g), far.append(L), half.append(h), deep.append(q))
    for j in seats(r, v, np.flatnonzero(hollow > 9), .0300, tree, int(4 * WILD["hand"])):
        g = along[j] * np.sign(r.normal(0, 1)); L = r.uniform(.009, .026); side = np.cross(n[j], g); m = 1 + (r.random() < .55) + (r.random() < .25)
        for q in range(m): h = r.uniform(.0011, .0017); put(v[j] - g * L * r.uniform(.3, .7) + side * (q * r.uniform(.0030, .0046)), unit(g + side * r.normal(0, .16)), L * (1 - .25 * q) * r.uniform(.8, 1.2), h, r.uniform(.0006, .0012))
    for j in seats(r, v, np.flatnonzero((w["shin"] > .014) & (w["shin"] < .12) & (hollow < 6) & (w["sole"] < .1)), .060, tree, int(8 * WILD["hand"])):
        side = np.cross(n[j], f[j]); L = r.uniform(.014, .044); turn = r.normal(0, .18)
        for q in range(r.integers(1, 6)): put(v[j] + side * (q * r.uniform(.0024, .0036)) - f[j] * L * r.uniform(.2, .8), unit(f[j] + side * (turn + r.normal(0, .05))), L * r.uniform(.5, 1.1), r.uniform(.0010, .0014), r.uniform(.0004, .0008))
    for s_ in (1, -1):
        o = np.linalg.norm(v - d["spots"][1] * (1, s_, 1), axis=1); ring = np.flatnonzero((o > .034) & (o < .058) & (w["plain"] > .03) & (v[:, 1] * s_ > 0) & (w["lips"] < .1)); lip = np.flatnonzero((v[:, 2] > d["mouth"][1] + .022) & (v[:, 2] < d["mouth"][1] + .075) & (w["plain"] > .035) & (v[:, 1] * s_ > .024))
        for j in np.r_[seats(r, v, ring, .030, tree, 1), seats(r, v, lip, .022, tree, 1)]: g = unit(np.cross(n[j], r.normal(0, 1, 3))); put(v[j], g, r.uniform(.0045, .0110), r.uniform(.0011, .0016), r.uniform(.0014, .0024))
    at, way_, far, half, deep = (np.array(q) for q in (at, way_, far, half, deep)); line, up = lay(tree, v, n, f, at, far, r.normal(0, .55, len(at)), 8, own=way_); return line + up * .0006, up, half[:, None] * np.interp(T, [0, .3, .65, 1], [.45, 1, .95, .40])[None], deep[:, None] * np.interp(T, [0, .25, .7, 1], [.35, 1, .8, .30])[None]


def pushed(v, n, f, w, tree, d, K):
    """The form of the smooth clay was found with the fingers: shallow dents of a thumb with the clay pushed up at one end of them, and nothing quite even; and so is the calm clay between the marks on his body. How far out or in, for every spot of the skin."""
    r = np.random.default_rng(107); legs = ramp(-.010, .020, w["shin"]) * (1 - w["sole"]); body = K["on"] * ramp(-.02, -.10, w["shin"]) * (1 - w["sole"]); nose = ramp(.010, .045, w["plain"]) * (1 - w["lips"]); out = legs * .0006 * noise(v, .060, 171) + nose * (.0007 * noise(v, .046, 173) + .00025 * noise(v, .016, 174)) + body * (.0010 * noise(v, .055, 175) + .0004 * noise(v, .022, 176)); holes = np.min([np.linalg.norm(v - d["spots"][1] * (1, s, 1), axis=1) for s in (1, -1)], 0)
    for who, gap, most, size, deep in ((np.flatnonzero((legs > .8) & (w["shin"] > .012)), .055, 14, (.014, .022), (.0003, .0007)), (np.flatnonzero((nose > .9) & (holes > .045)), .040, 12, (.014, .022), (.0002, .0006)), (np.flatnonzero(body > .9), .060, 90, (.018, .030), (.0006, .0014))):
        for j in seats(r, v, who, gap, tree, int(most * WILD["hand"])):
            a = r.uniform(*size); b = a * r.uniform(.55, .85); g = unit(f[j] + np.cross(n[j], f[j]) * r.normal(0, .5)); side = np.cross(n[j], g); i = np.array(tree.query_ball_point(v[j], 1.7 * a)); i = i[(n[i] @ n[j]) > .2]; e = v[i] - v[j]; x, y = e @ g / a, e @ side / b; q = np.hypot(x, y); out[i] += r.uniform(*deep) * WILD["hand"] * (-(1 - np.minimum(q, 1) ** 2) ** 2 + .38 * np.exp(-((q - 1.10) / .22) ** 2) * ramp(.1, .9, x)) * np.maximum.reduce([legs, nose, body])[i]
    return out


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
        w = [ramp(lo[0] + .01, lo[0] + .06, q[0]), ramp(lo[1] + .010, lo[1] + .045, q[1]) * ramp(hi[1] - .010, hi[1] - .045, q[1]), ramp(lo[2] + .01, lo[2] + .06, q[2])]; w = (w[0][:, None, None] * w[1][None, :, None] * w[2][None, None]).astype(np.float32); out[tuple(r)] += (f - out[tuple(r)]) * w
    return feet.sharp(out, ax, paws, WAS, finer)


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
    skin = union(body, coat, .0026); P, U, W, H = (L[k] for k in ("cut", "cut_up", "cut_wide", "cut_deep")); [stamp(gap, near, ax, P[j], U[j], W[j], H[j], .0004) for j in cuts]
    P, U, W, H = (L[k] for k in ("dip", "dip_up", "dip_wide", "dip_deep")); x0, x1 = P[..., 0].min(1) - .010, P[..., 0].max(1) + .010; dip = np.full(body.shape, .05, np.float32); [stamp(dip, near, ax, P[j], U[j], W[j], H[j], .0016) for j in np.flatnonzero((x1 > ax[0][0]) & (x0 < ax[0][-1]))]; skin = cut(skin, dip, .0026)
    P, U, W, H = (L[k] for k in ("lap", "lap_up", "lap_wide", "lap_deep")); x0, x1 = P[..., 0].min(1) - .016, P[..., 0].max(1) + .016; over = np.full(body.shape, .05, np.float32); [stamp(over, near, ax, P[j], U[j], W[j], H[j], .0004) for j in np.flatnonzero((x1 > ax[0][0]) & (x0 < ax[0][-1]))]; skin = union(skin, over, .0005)
    full = gaussian_filter(np.clip(cut(skin, gap, .0011), -.012, .012), .60, truncate=3.); vol[a:b] = full[a - a0:a - a0 + b - a]; mem.close(); return a      # nothing finer than the grid is left, or it would come out as stitches


def main():
    FIELD.update({k: np.load(OUT / f"{k}.npz")["f"] for k in ("field", "field-head")}); s_ = np.load(OUT / "field.npz"); WAS.extend(feet.before(SimpleNamespace(**{k: (s_["lo"][i] + s_["step"] * np.arange(n, dtype=np.float32)).reshape([-1 if i == j else 1 for j in range(3)]) for i, (k, n) in enumerate(zip("xyz", FIELD["field"].shape))}), paws, float(s_["step"]))); d = dict(np.load(OUT / "form.npz")); v, t = d["even"].astype(np.float64), d["t"]; n = d["n"].astype(np.float64); step, lo = float(d["step"]), d["lo"].astype(np.float64); proud = d["proud"]; inward = (np.einsum("ij,ij->i", n, v - v.mean(0)).mean() < 0); n = -n if inward else n
    home = d.get("home", v).astype(np.float64); w = where(home, d, proud); w = yawning.rubbed(w, v, home, places(home, d, proud)[4]) if "home" in d else w; w["head"] = w["head"] * (1 - .70 * w["comb"]); K = hand(home, n, w, d, proud); w["many"] = w["many"] * (1 - w["comb"] * ramp(0, .35, K["on"])); f = way(home, n if "home" not in d else d["upright"].astype(np.float64), w["wild"])
    if "home" in d: f = np.einsum("aij,aj->ai", d["turned"], f); f = yawning.way(v, n, unit(f - (f * n).sum(1, keepdims=True) * n))      # the coat turned along when his mouth opened
    f = hung(calmer(f, n, t, home, d, proud), n, K); root, own = sow(v, t, n, f, w); k = len(root); tree = cKDTree(v); wild = w["wild"][own]; L = w["long"][own] * np.exp(rng.normal(0, 1, k) * (.14 + .24 * wild)).clip(.40, 2.); W = w["wide"][own] * np.exp(rng.normal(0, 1, k) * (.14 + .14 * wild)).clip(.55, 1.8); high = w["high"][own] * rng.normal(1, .22, k).clip(.35, 1.7)
    line, up = lay(tree, v, n, f, root - f[own] * (.45 * L)[:, None], L, rng.normal(0, .42, k) * (1 - .45 * w["head"][own]), 8, astray(np.random.default_rng(35), k, wild)); T = np.linspace(0, 1, line.shape[1])
    fat = np.interp(T, [0, .16, .45, .72, .90, 1], [.36, .80, 1.0, .90, .58, .20]); wide = .5 * W[:, None] * fat[None] * 1.18; melt = 1 - w["head"][own]; thick = np.maximum((.78 - .24 * melt)[:, None] * wide, .0011)
    lift = (np.interp(T, [0, .30, .70, 1], [-1.10, -.10, .42, .22])[None] * (1 - melt[:, None]) + np.interp(T, [0, .30, .65, 1], [-1.10, -.12, .12, -.62])[None] * melt[:, None]) * (.5 * W * .60)[:, None] + (rng.random(k) < .16)[:, None] * T[None] ** 3 * (.26 * W * (1 - .7 * melt) * np.clip(high, 0, 1) ** 2)[:, None]; lift = lift - (1 - np.clip(high, 0, 1.3))[:, None] * (.50 * W)[:, None] - ramp(.72, .98, w["calm"][tree.query(line, workers=-1)[1]]) * W[:, None]      # towards the smooth parts they sink in until nothing is left, and one that runs on into them goes under there
    seen = ((lift + thick > .0004).sum(1) >= 6) & (np.linalg.norm(line[:, -1] - line[:, 0], axis=1) > .78 * L) & ((proud[tree.query(line, workers=-1)[1]] > .012).mean(1) < .28); line, up, lift, wide, thick, wide_, melt = (q[seen] for q in (line, up, lift, wide, thick, W, melt)); k = len(line)      # one that shows only its tip would be a pimple, one that curled up a wart; and in the bowl of the ear there are only a few tips at its front edge
    skin = line; lift = lift - ((.30 - .13 * w["head"][own[seen]]) * wide_ - .15 * melt * wide_)[:, None] * (1 - w["calm"][own[seen]])[:, None]; lift = lift - (.75 * ((lift + thick).max(1) - .0026).clip(0, None) * w["comb"][own[seen]] * K["skull"][own[seen]])[:, None]; line = line + up * lift[..., None];      # under the comb none stands out much, or a cut beside it leaves a torn flake
    line = line - np.minimum(height(*np.moveaxis(line, -1, 0)) - thick - .001, 0)[..., None] * UP
    own = own[seen]; H, calm = w["head"][own], w["calm"][own]; odds = CUTS * (.86 + .14 * H) * (1 - .15 * (1 - H) * ramp(.10, .55, noise(line[:, 4], .15, 130))) * (.50 + .50 * ((wide_ / .0098 - .55) / .35).clip(0, 1)) * (1 - calm) ** .6 * (calm < .84) * (1 - w["comb"][own]) * (1 - .6 * w["bald"][own]); side = np.where(rng.random(k) < .5, 1, -1)
    one, two = np.flatnonzero(rng.random(k) < odds), np.flatnonzero(rng.random(k) < odds * (.56 * H + .34 * (1 - H))); j = np.r_[one, two]; s = np.r_[side[one], -side[two]]
    a = rng.uniform(.04, .45, len(j)) * (1 - .45 * H[j]); e = np.minimum(a + rng.uniform(.22, .80, len(j)) * (1 - .25 * H[j]) + .16 + .18 * H[j], 1); u = a[:, None] + (e - a)[:, None] * T[None]; g = u * (len(T) - 1); i0 = np.minimum(g.astype(int), len(T) - 2); g = (g - i0)[..., None]; q = skin[j[:, None], i0] * (1 - g) + skin[j[:, None], i0 + 1] * g; n1 = up[j[:, None], i0]      # a cut runs along the side of a stroke, where it meets the next one: a dark line that comes up out of the clay at both ends. On the head they are longer, finer and on both sides: ridges, not holes
    ahead = unit(np.gradient(q, axis=1)); was = home[tree.query(q, workers=-1)[1]] if "home" in d else q; calm, H = calm[j], H[j]; size = (wide_[j] / .0098).clip(.5, 1.15); much = np.exp(rng.normal(-.06, .30, len(j))).clip(.62, 1.55) * (1 - .25 * calm) * size; cw = np.maximum((.0019 * (1 - .22 * H) + .0010 * (1 - H)) * much, max(.00125, .8 * FINE))[:, None] * (H[:, None] * np.interp(T, [0, .35, .6, 1], [.28, .92, 1, .32])[None] + (1 - H)[:, None] * np.interp(T, [0, .30, .70, .90, 1], [.18, .62, 1, .86, .34])[None]); cut_ = q + np.cross(n1, ahead) * (s * .5 * wide_[j] * rng.uniform(.85, 1.25, len(j)))[:, None, None] + (n1 * (.0030 * size[:, None] + .0045 * np.abs(2 * T - 1)[None] ** 2.2)[..., None]); cw = cw * np.random.default_rng(31).uniform(.86, 1.14, cw.shape); ragged = np.random.default_rng(32).normal(0, .00036, cw.shape); ragged[:, [0, -1]] = 0; cut_ = cut_ + (np.cross(n1, ahead) * ragged[..., None]); ch = .0060 * (1.32 - .28 * H)[:, None] * (much[:, None] * size[:, None]) ** .75 * (1 - .10 * np.exp(-(((was[..., 0] - .235) / .10) ** 2 + ((was[..., 2] - .80) / .20) ** 2))) * (1 - .72 * np.exp(-((np.abs(was[..., 1]) - d["mouth"][0] - .014) / .038) ** 2 - ((was[..., 2] - d["mouth"][1]) / .040) ** 2) * ramp(.48, .54, was[..., 0])) * (1 - .92 * ramp(.25, .85, w["calm"][tree.query(q, workers=-1)[1]])); stay = apart(cut_, cw, H); print("cuts", len(j), "stay", stay.sum(), flush=True); cut_, n1, cw, ch, q, ahead, calm, H, j = (k_[stay] for k_ in (cut_, n1, cw, ch, q, ahead, calm, H, j)); fine, more = scratches(v, t, n, f, w, tree, d, home, K); print("scratches", len(fine["long"]), flush=True)
    r2 = np.random.default_rng(33); g = np.flatnonzero((r2.random(len(j)) < .085 * (1 - .55 * H)) & (calm < .35) & (w["comb"][own][j] < .2)); m = np.linspace(-.5, .5, line.shape[1])[None, :, None]; big = r2.uniform(.0011, .0021, len(g))[:, None]; spin = unit(r2.normal(0, 1, (len(g), 3))); at_ = q[g, -1] + n1[g, -1] * .0012 + ahead[g, -1] * .0010      # where the tool came out of the clay it left a crumb now and then
    line = np.concatenate([line, at_[:, None] + m * (spin * big * 1.7)[:, None]]); up = np.concatenate([up, np.repeat(n1[g, -1:], line.shape[1], 1)]); wide = np.concatenate([wide, np.repeat(big, line.shape[1], 1)]); thick = np.concatenate([thick, np.repeat(.8 * big, line.shape[1], 1)])
    # no cut runs through a stroke that hangs over his ear: it would be eaten to a thread
    more = [np.concatenate(k) for k in zip(more, folds(v, n, f, w, tree, d))]; hangs = tips(v, n, f, w, tree, home); lap = [np.concatenate(q) for q in zip(laps(v, n, f, w, tree, d), hangs)]; push = pushed(v, n, f, w, tree, d, K); print("laps", len(lap[0]), "marks", len(more[0]), flush=True); head = comb(v, t, n, f, w, tree, d, K); head = yawning.off(head, w, tree) if "rubbed" in w else head; whole = cKDTree(hangs[0][:, 3:].reshape(-1, 3)).query(head[0], workers=-1)[0].min(1) > .0060; head = tuple(q[np.r_[whole, whole]] if len(q) == 2 * len(whole) else q[whole] for q in head); print("left out at the ears", int((~whole).sum()), flush=True); combs, main_ = carved(v, t, n, f, w, tree, K, head[7].reshape(-1, 3)); combs, fine = (yawning.off(g, w, tree) if "rubbed" in w else g for g in (combs, fine)); bare = ~combs["big"] | (K["cords"][tree.query(combs["line"][:, 10], workers=-1)[1]] < .001); S = {a: np.concatenate([b[bare], fine[a]]) for a, b in combs.items()};      # where strands lie no knife goes in: it would leave holes
    order = np.argsort(S["turn"]); print("combed", len(head[0]), "carved", main_, "all", len(order), flush=True); line, up, wide, thick = (np.concatenate(k) for k in zip((line, up, wide, thick), loose(v, t, n, f, w, tree, K), burr(head, tree, v, n))); cut_, n1, cw, ch = (np.concatenate(k) for k in zip((cut_, n1, cw, ch), more, head[:4])); bare = K["cords"][tree.query(cut_[:, 3], workers=-1)[1]] < .001; cut_, n1, cw, ch = (g[bare] for g in (cut_, n1, cw, ch)); print("cuts left where no strands lie", int(bare.sum()), flush=True)
    some = np.linspace(0, strands.STEPS - 1, 8).round().astype(int); cords, over = MESH["fur"].line[:, some], MESH["fur"].up[:, some]      # for paint.py: every strand is one roll of clay
    np.savez(OUT / "strokes.npz", lap=lap[0].astype(np.float32), lap_up=lap[1].astype(np.float32), lap_wide=lap[2].astype(np.float32), lap_deep=lap[3].astype(np.float32), dip=head[4].astype(np.float32), dip_up=head[1].astype(np.float32), dip_wide=head[5].astype(np.float32), dip_deep=head[6].astype(np.float32), cut=cut_.astype(np.float32), cut_up=n1.astype(np.float32), cut_wide=cw.astype(np.float32), cut_deep=ch.astype(np.float32), cords=cords.astype(np.float32), line=line.astype(np.float32), up=up.astype(np.float32), soft=np.r_[.0013 + .0030 * melt, np.full(len(wide) - len(melt), .0013)].astype(np.float32), wide=wide.astype(np.float32), thick=thick.astype(np.float32)); print("strokes", k, flush=True)
    shape, at0 = tuple(int((q - 1) * step / FINE) + 1 for q in FIELD["field"].shape), lo
    if ONLY: a, b = (np.round((np.array(q) - lo) / FINE).astype(int) for q in ((.13, -.25, .60), (.758, .25, 1.12))); shape, at0 = tuple(int(q) for q in b - a), lo + a * FINE
    if FEET: g = v[(w["shin"] > -.075) & (v[:, 0] > .05) & (v[:, 0] < .62)]; a, b = (np.round((np.array(q) - lo) / FINE).astype(int) for q in (g.min(0) - .012, g.max(0) + .012)); a = np.maximum(a, 0); shape, at0 = tuple(int(q) for q in b - a), lo + a * FINE
    mem = shared_memory.SharedMemory(create=True, size=int(np.prod(shape, dtype=np.int64)) * 4); vol = np.ndarray(shape, np.float32, buffer=mem.buf)
    try:
        jobs = []; size = 24; ends = [(q[..., 0].min(1) - .018, q[..., 0].max(1) + .018) for q in (line, cut_)]
        for a in range(0, shape[0], size): b = min(a + size, shape[0]); jobs.append((mem.name, shape, a, b, at0, *[np.flatnonzero((x1 > at0[0] + a * FINE) & (x0 < at0[0] + b * FINE)) for x0, x1 in ends]))
        with get_context("fork").Pool(14) as pool: list(pool.imap_unordered(press, jobs))
        vol[..., 0] = np.maximum(vol[..., 0], vol[..., 0] if ONLY or FEET else .0005); print("pressed", shape, flush=True); q, s, _, _ = measure.marching_cubes(vol, 0, spacing=(FINE,) * 3)
    finally: mem.close(); mem.unlink()
    q = q + at0; part = connected_components(coo_matrix((np.ones(len(s)), (s[:, 0], s[:, 1])), (len(q),) * 2) + coo_matrix((np.ones(len(s)), (s[:, 1], s[:, 2])), (len(q),) * 2))[1]; big = part == np.bincount(part).argmax(); at = np.cumsum(big) - 1; s = at[s[big[s[:, 0]]]]; q = q[big]
    back = tree.query(q, workers=-1)[1]; near_, free = spread(s, len(q)), (1 - .60 * np.maximum(w["head"], w["comb"])[back])[:, None]
    for _ in range(6): q = q + .50 * free * (near_ @ q - q); q = q - .53 * free * (near_ @ q - q)      # a ridge thinner than the grid comes out as a row of stitches: ripples as short as a triangle are ironed out, and nothing shrinks
    g = np.load(OUT / "field-head.npz"); g_, top_ = g["lo"], g["lo"] + float(g["step"]) * (np.array(FIELD["field-head"].shape) - 1)
    def skin(q):      # the same two builds with the same soft change between them as in form(): with a hard one a step ran through every cut over his shoulder
        base = map_coordinates(FIELD["field"], ((q - lo) / step).T, order=1); w_ = ramp(g_[0] + .01, g_[0] + .06, q[:, 0]) * ramp(g_[1] + .010, g_[1] + .045, q[:, 1]) * ramp(top_[1] - .010, top_[1] - .045, q[:, 1]) * ramp(g_[2] + .01, g_[2] + .06, q[:, 2]); i = np.flatnonzero(w_ > 0); base[i] += (map_coordinates(FIELD["field-head"], ((q[i] - g_) / float(g["step"])).T, order=1) - base[i]) * w_[i]; return base
    q, s, base = tooled(q, s, {a: b[order] for a, b in S.items()}, tree, n, skin); fill = strands.closed(base, s, q, cKDTree(MESH["fur"].line.reshape(-1, 3)).query(q, workers=-1)[0] > .012); q, base = q + MESH["n"] * fill[:, None], base + fill; q, base = crumbs(q, s, base, S, MESH["n"]); back = tree.query(q, workers=-1)[1]; print("tooled", len(q), len(s), flush=True)
    line, up, thick = np.r_[line, cords], np.r_[up, over], np.r_[np.where((w["comb"][tree.query(line[:, 3], workers=-1)[1]] > .5)[:, None], -9., thick), np.full(cords.shape[:2], .001)]; fine = np.linspace(.08, 1, 28); u = fine * (len(T) - 1); i0 = np.minimum(u.astype(int), len(T) - 2); u = (u - i0)[None, :, None]; top = line + up * thick[..., None]; mid = (top[:, i0] * (1 - u) + top[:, i0 + 1] * u).reshape(-1, 3); near = cKDTree(mid).query(q, workers=-1)[1]; which, along = near // 28, fine[near % 28]
    g = np.linspace(0, 1, 28); u = g * 7; i0 = np.minimum(u.astype(int), 6); u = (u - i0)[None, :]; mid, sure = ((a[:, i0] * (1 - u.reshape(u.shape + (1,) * (a.ndim - 2))) + a[:, i0 + 1] * u.reshape(u.shape + (1,) * (a.ndim - 2))).reshape((-1,) + a.shape[2:]) for a in (lap[0], lap[2])); far, i = cKDTree(mid).query(q, k=6, distance_upper_bound=.030, workers=-1); ok = np.isfinite(far); i = np.where(ok, i, 0); o = q[:, None] - mid[i]; up_ = lap[1][i // 28, 3]; o = o - (o * up_).sum(2, keepdims=True) * up_; r_ = np.where(ok, np.linalg.norm(o, axis=2) / sure[i], 9.); best = r_.argmin(1); g = np.arange(len(q)); over = ramp(1.05, .88, r_[g, best]) * lap[4].ravel()[i[g, best]]      # how much a spot belongs to a tongue of rust
    far, i = tree.query(q, k=4, workers=-1); g = 1 / (far + 1e-5); g /= g.sum(1, keepdims=True); out = unit((n[i] * g[..., None]).sum(1)) * (push[i] * g).sum(1)[:, None]
    now, was = (q, yawning.homes(q, d)) if "home" in d else (lived_in(q.astype(np.float64)), q)
    now = now - unit((n[i] * g[..., None]).sum(1)) * (tooled_eye(was, d, now) + (yawning.creased(was) if "home" in d else 0))[:, None]      # last of all the fold over the lid and the creases under the eye, with a sharp tool
    np.savez(OUT / "clay.npz", lap=over.astype(np.float32), v=(now + out).astype(np.float32), even=was.astype(np.float32), t=s.astype(np.int32), height=base.astype(np.float32), comb=w["comb"][back].astype(np.float32), stroke=which.astype(np.int32), along=along.astype(np.float32), calm=w["calm"][back].astype(np.float32), proud=proud[back].astype(np.float32)); print("points", len(q), "faces", len(s), flush=True)


if __name__ == "__main__":
    main()
