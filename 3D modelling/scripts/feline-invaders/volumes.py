"""Step 3: every piece of the logo as a solid body (parts/<name>.npz: points, directions, triangles), in pixels of the sheet, z towards the viewer.
Seen straight on, each piece ends exactly where the file says; only the depth is new.
  python volumes.py [step in pixels, 1 for a try, .7 for the real thing] [only these,parts]"""
import json, os, sys, time
import place
import numpy as np, shapely
from multiprocessing import Pool
from scipy import sparse
from scipy.ndimage import map_coordinates, spline_filter, gaussian_filter
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree
from shapely.geometry import shape, Polygon
from shapely.ops import unary_union
from skimage.measure import marching_cubes

J = json.load(open("layers.json")); G = {k: shape(g) for k, g in J["shapes"].items()}
polys = lambda g: [q for q in (g.geoms if hasattr(g, "geoms") else [g]) if q.geom_type == "Polygon" and not q.is_empty]
full = lambda g: unary_union([Polygon(q.exterior) for q in polys(g)])
close = lambda g, d: g.buffer(d, quad_segs=32).buffer(-d, quad_segs=32)
clean = lambda g, d=.6: g.buffer(-d, quad_segs=16).buffer(d, quad_segs=16)
step_ = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))


def edge_distance(g, x, y):
    """distance to the outline, below zero inside; exact, measured to the outline's straight bits"""
    A, B = [], []
    for q in polys(g):
        for r in (q.exterior, *q.interiors):
            c = np.array(r.coords)[:, :2]; d = np.hypot(*np.diff(c, axis=0).T); t = np.r_[0, np.cumsum(d)]; n = max(8, int(t[-1] / .5)); u = np.unique(np.r_[t, np.linspace(0, t[-1], n)])
            c = np.c_[np.interp(u, t, c[:, 0]), np.interp(u, t, c[:, 1])]; A.append(c[:-1]); B.append(c[1:])
    A, B = np.concatenate(A), np.concatenate(B); T = cKDTree((A + B) / 2); P = np.c_[x.ravel(), y.ravel()]; best = np.full(len(P), 1e9); _, near = T.query(P, k=4)
    for k in range(4):
        a, b = A[near[:, k]], B[near[:, k]]; e = b - a; t = np.clip(((P - a) * e).sum(1) / np.maximum((e * e).sum(1), 1e-12), 0, 1); best = np.minimum(best, np.hypot(*(P - a - e * t[:, None]).T))
    shapely.prepare(g); return np.where(shapely.contains_xy(g, P[:, 0], P[:, 1]), -best, best).reshape(x.shape)


def puffed(g, sd, x0, y0, h):
    """a balloon of this outline: the square of its height (a circle gives a ball). Below zero outside, and smooth across the edge."""
    ins = sd < 0; idx = -np.ones(sd.shape, int); idx[ins] = np.arange(ins.sum()); n = ins.sum(); iy, ix = np.nonzero(ins); k = idx[iy, ix]; R, C, V = [k], [k], [np.full(n, 4.)]
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        j = idx[np.clip(iy + dy, 0, sd.shape[0] - 1), np.clip(ix + dx, 0, sd.shape[1] - 1)]; ok = j >= 0; R.append(k[ok]); C.append(j[ok]); V.append(np.full(ok.sum(), -1.))
    u = spsolve(sparse.csc_matrix((np.concatenate(V), (np.concatenate(R), np.concatenate(C))), (n, n)), np.full(n, h * h)); U = np.zeros(sd.shape); U[ins] = u
    d = -sd; band = (d > 1.6 * h) & (d < 9 * h); W = np.where(band, U / np.maximum(d, 1e-6), 0); s = 2.2; num = gaussian_filter(W, s); den = gaussian_filter(band.astype(float), s); far = den < 1e-4   # near the edge: distance times a calm slope
    if far.any():
        from scipy.ndimage import distance_transform_edt as edt
        _, (a, b) = edt(far, return_indices=True); num, den = num[a, b], den[a, b]
    slope = np.maximum(num / np.maximum(den, 1e-9), .02); t = step_((d / h - 1.8) / 4); return 4 * (np.where(d > 0, U, 0) * t + d * slope * (1 - t))


def both(a, b, r):
    """inside a and inside b, the edge between them rounded"""
    return np.minimum(np.maximum(a + r, b + r), 0) + np.hypot(np.maximum(a + r, 0), np.maximum(b + r, 0)) - r


class Part:
    """flat fields on a grid, and a rule that makes a body of them"""
    def __init__(s, name, mat, area, h, pad=7):
        s.name, s.mat, s.h, s.under = name, mat, h, None; x0, y0, x1, y1 = area.bounds; s.x0, s.y0 = x0 - pad, y0 - pad; nx, ny = int((x1 - x0 + 2 * pad) / h) + 2, int((y1 - y0 + 2 * pad) / h) + 2
        s.x, s.y = np.meshgrid(s.x0 + np.arange(nx) * h, s.y0 + np.arange(ny) * h); s.F = {}; s.S = {}
    def dist(s, key, g): s.F[key] = edge_distance(g, s.x, s.y); return s.F[key]
    def puff(s, key, g, top=None, weight=None):
        U = puffed(g, edge_distance(g, s.x, s.y), s.x0, s.y0, s.h)
        if weight is not None: U = U * weight(s.x, s.y)
        if top: H = np.sqrt(np.maximum(U, 0)); U = np.where(U > 0, (top(H) if callable(top) else top * np.tanh(H / top)) ** 2, U)
        s.F[key] = U; return U
    def slope(s, key): gy, gx = np.gradient(s.F[key], s.h); s.F[key + "x"], s.F[key + "y"] = gx, gy
    def at(s, x, y):
        if not s.S: s.S = {k: spline_filter(v, order=3) for k, v in s.F.items()}
        c = [(y - s.y0) / s.h, (x - s.x0) / s.h]; return {k: map_coordinates(v, c, order=3, mode="nearest", prefilter=False) for k, v in s.S.items()}
    def solid(s, rule, planes):
        f = rule({k: v[..., None].astype(np.float32) for k, v in s.F.items()}, np.asarray(planes, np.float32)[None, None], s.x[..., None], s.y[..., None]); f = np.pad(np.broadcast_to(f, (*s.x.shape, len(planes))), 1, constant_values=5.)
        v, t, _, _ = marching_cubes(np.ascontiguousarray(f, np.float32), 0.); v -= 1; pl = np.r_[planes[0] - (planes[1] - planes[0]), planes, planes[-1] + planes[-1] - planes[-2]]
        p = np.c_[s.x0 + v[:, 1] * s.h, s.y0 + v[:, 0] * s.h, np.interp(v[:, 2] + 1, np.arange(len(pl)), pl)]; g = lambda q: rule(s.at(q[:, 0], q[:, 1]), q[:, 2], q[:, 0], q[:, 1])
        def dirs(q, e=.12):
            n = np.stack([g(q + e * np.eye(3)[k]) - g(q - e * np.eye(3)[k]) for k in range(3)], 1) / (2 * e); return n
        for _ in range(2):                                                    # onto the surface itself: no steps from the grid
            n = dirs(p); m = np.linalg.norm(n, axis=1); move = -g(p) / np.maximum(m, .2) ** 2; p = p + np.clip(move * m, -.5 * s.h, .5 * s.h)[:, None] * n / np.maximum(m, 1e-9)[:, None]
        n = dirs(p); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]; fn = np.cross(b - a, c - a); flip = (fn * n[t].mean(1)).sum(1) < 0; t[flip] = t[flip][:, ::-1]
        os.makedirs("parts", exist_ok=True); np.savez("parts/" + s.name, p=p.astype(np.float32), n=n.astype(np.float32), f=t.astype(np.int32), mat=s.mat); print(f"{s.name:14} {s.mat:8} {len(p):8} points, z {p[:, 2].min():6.1f} to {p[:, 2].max():6.1f}", flush=True)


rise = lambda a, b, h: np.linspace(a, b, max(2, int(round((b - a) / h)) + 1))
# ---------------------------------------------------------------- how deep things are, in pixels
DISC, FIG, UFO, WORDS = (-24, 34), (-4, 62), (-12, 48), (6, 150)     # the saucer hangs level with the cats, a little further back: its beam goes straight down between them, and when it dips it goes behind their ears
EQ = 57                          # where the balloons have their widest line: just inside the black under them
LIP, DEEP = 3.2, 5.5             # the rounded lip along every black line in a face, and how deep the line lies
relief = lambda a, b: lambda H: a * np.tanh(H / a) + b * H                     # a cushion: up at the edge, then calm. A full ball would hide the far eye as soon as the head turns
HEAD, CHEST = relief(50, .16), relief(30, .1)
# the antennas: the middle of the stem where it leaves the head, the same just under the ball, and which strip belongs to it (left and right of the ball, left and right of the stem)
FEEL = dict(lime=((296, 276), (279, 190), (214, 346), (244, 337)), cyan=((724, 276), (737, 238), (684, 810), (683, 768)))
def feeler(name, x, y):
    """how far along the stem a point is: 0 where the stem leaves the head, 1 at the ball and all of the ball"""
    g = "lime" if name in ("back_lime", "lime_head", "lime_head_core") else "cyan" if name in ("back_cyan", "cyan_head", "cyan_head_core") else None
    if not g: return np.zeros(np.shape(x))
    (x0, y0), (x1, y1), ball, stem = FEEL[g]; dx, dy = x1 - x0, y1 - y0; t = ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy); t = np.clip((t - .08) / .92, 0, 1); up = y < y1 + 5; own = np.where(up, (x > ball[0]) & (x < ball[1]), (x > stem[0]) & (x < stem[1])) & (y < y0 + 1); return t * own


def block(name, g, lo, hi, r, h, mat="black"):
    s = Part(name, mat, g, h); s.dist("d", g); m = min(r + 2, (hi - lo) / 2); pl = np.unique(np.r_[rise(lo - 2, lo + m, h), rise(hi - m, hi + 2, h)])
    s.solid(lambda F, z, x, y: both(np.maximum(z - hi, lo - z), F["d"], r), pl)


def head(name, D, island, top, h, mat, weight=None, lift=None):
    """the coloured skin of a cat, with the black lines cut into it, and the black body under it"""
    cuts = clean(D.difference(island)); s = Part(name, mat, D, h); s.puff("u", D, top, weight); s.slope("u"); s.dist("c", cuts); peak = np.sqrt(max(s.F["u"].max(), 1)); pl = rise(EQ - 8, EQ + peak + 4, h)
    def near(F, z): q = (z - EQ); return (q * q * np.sign(np.maximum(q, 0) + 1e-9) * (q > 0) - F["u"]) / np.sqrt(F["ux"] ** 2 + F["uy"] ** 2 + 4 * np.maximum(q, 0) ** 2 + 4.)
    s.solid(lambda F, z, x, y: np.maximum(both(near(F, z), -F["c"], LIP), EQ - 7 - z), pl); s.name, s.mat = name + "_core", "black"; s.solid(lambda F, z, x, y: np.maximum(near(F, z) + DEEP, EQ - 7 - z), pl)
    return s, near


def on_face(s, near, name, mat, g, h, k, top, sink=DEEP + 1.5, over=None, k_over=0):
    """something small and round that sits on the face: an eye, a nose"""
    p = Part(name, mat, g if over is None else over, min(h, .6)); q = s.at(p.x, p.y); p.F.update(u=q["u"], ux=q["ux"], uy=q["uy"]); p.puff("e", g, top); hi = EQ + np.sqrt(np.maximum(p.F["u"][p.F["e"] > 0], 0)).max() + top + 8; lo = EQ + np.sqrt(np.maximum(p.F["u"][p.F["e"] > -40], 0)).min() - 10
    if over is not None: p.puff("o", over, None)
    if over is not None: hi += np.sqrt(np.maximum(p.F["o"] * k_over, 0)).max(); lo = EQ - 6
    lens = (lambda F: np.sqrt(np.maximum(F["o"] * k_over, 0))) if over is not None else (lambda F: 0); K = (lambda e: k(np.sqrt(np.maximum(e, 0))) ** 2) if callable(k) else (lambda e: e * k); soft = .3 if callable(k) else k
    def rule(F, z, x, y): a = near(F, z) - lens(F); e = np.where(F["e"] > 0, K(F["e"]), F["e"] * 3.); return np.maximum((a * np.abs(a) - e) / np.sqrt(4 * a * a + 30 * soft), -a - sink)     # outside its outline it drops away at once
    p.under = lambda F, z, x, y: near(F, z) - lens(F); p.solid(rule, rise(max(lo, EQ - 6), hi, min(h, .6))); return p


BUTTON = lambda H: 4.5 * np.tanh(H / 5) + .16 * H             # a nose, a tongue
COIN = lambda H: 2.6 * np.tanh(H / 4) + .12 * H               # the white of an eye: as thick as a coin, with a round rim, on top of the black


def job(a):
    kind, h = a; t = time.time()
    if kind == "disc": block("disc", G["disc"], *DISC, 15, h)
    if kind == "back_lime": block("back_lime", G["back_lime"], *FIG, 11, h)
    if kind == "back_cyan": block("back_cyan", G["back_cyan"], *FIG, 11, h)
    if kind == "back_ufo": block("back_ufo", G["back_ufo"], *UFO, 12, h)
    if kind == "back_letters": block("back_letters", G["back_letters"], *WORDS, 13, h)
    if kind.startswith("letter:"): k = kind[7:]; block(("low_" if k.islower() else "top_") + k, G[k], WORDS[1] - 4, WORDS[1] + 34, 9, h * .8, "pink" if k in ("F", "E", "L", "I", "N", "E2") else "silver")
    if kind == "beam":                                             # a shaft of light: it comes out over the saucer's belly and goes down between the cats just behind their black edge, one straight line seen from the side
        g = G["beam_full"]; s = Part("beam", "beam", g, h); s.dist("d", g); c = np.array(g.exterior.coords)[:4]; y0, y1 = c[0, 1], c[2, 1]; low = lambda y: step_((y - 246) / 54); half = lambda y: np.interp(y, [y0, y1], [(c[1, 0] - c[0, 0]) / 2, (c[2, 0] - c[3, 0]) / 2]); mid = lambda y: np.interp(y, [y0, y1], [(c[1, 0] + c[0, 0]) / 2, (c[2, 0] + c[3, 0]) / 2])
        front = lambda x, y: 47 + 9 * (1 - low(y)) - (2 + 14 * low(y)) * (1 - np.sqrt(np.maximum(1 - np.clip((x - mid(y)) / half(y), -1, 1) ** 2, 0)))
        s.solid(lambda F, z, x, y: both(np.maximum(z - front(x, y), front(x, y) - 16 - z), F["d"], 3), rise(12, 64, h))
    if kind == "stars":
        for k in ("star_l", "star_r"):
            s = Part(k, "pink", G[k], h * .7); s.dist("d", G[k]); s.F["d"] = gaussian_filter(s.F["d"], .5 / h); s.solid(lambda F, z, x, y: np.maximum((z - DISC[1] + 1 + 1.25 * F["d"]) / 1.6, DISC[1] - 5 - z), rise(DISC[1] - 6, DISC[1] + 26, h * .7))
    if kind == "ufo":
        top = UFO[1]; g = G["ufo_belly"].buffer(-2.5, quad_segs=48); b = Part("ufo_belly", "gloss", g, h); b.puff("b", g, 16); under = lambda F: np.sqrt(np.maximum(F["b"], 0) * .3)
        for k, u, mat, cap in (("ufo_ring", 1.5, "silver", 30), ("ufo_dome", 1.9, "silver", 46), ("lamp_l", .6, "lamp", 30), ("lamp_c", .6, "lamp", 30), ("lamp_r", .6, "lamp", 30)):
            g = clean(G[k], 3) if k == "ufo_ring" else G[k]; s = Part(k, mat, g, h * .8); s.puff("u", g, cap); s.F["b"] = b.at(s.x, s.y)["b"] if mat == "lamp" else 0 * s.x; hi = np.sqrt(s.F["u"].max() * u) + under(s.F).max(); s.under = lambda F, z, x, y: z - top - under(F)        # the lamps sit on the belly, not in it
            s.solid(lambda F, z, x, y: np.maximum(((z - top - under(F)) * np.abs(z - top - under(F)) - F["u"] * u) / np.sqrt(4 * (z - top - under(F)) ** 2 + 60), top + under(F) - 5 - z), rise(top - 6, top + hi + 4, h * .8))
        b.S = {}; b.under = lambda F, z, x, y: z - top + 0 * x; b.solid(lambda F, z, x, y: np.maximum(((z - top) * np.abs(z - top) - np.where(F["b"] > 0, F["b"] * .3, F["b"])) / np.sqrt(4 * (z - top) ** 2 + 30), top - 4 - z), rise(top - 5, top + 14, h))
    if kind == "lime":
        g = G["lime_head"]; D = full(close(full(g), 12)); s, near = head("lime_head", D, g, HEAD, h, "lime"); holes = [Polygon(r) for r in polys(g)[0].interiors]
        for k in ("lime_eye_l", "lime_eye_r"):
            e = next(q for q in holes if q.contains(G[k].representative_point())); on_face(s, near, k + "_black", "gloss", e, h, .24, 24); on_face(s, near, k, "white", G[k], h, COIN, 24, 4, e, .24)
        on_face(s, near, "lime_nose", "nose", G["lime_nose"], h, BUTTON, 24)
    if kind == "lime_chest": g = G["lime_chest_full"]; head("lime_chest", full(close(g, 5)), g, CHEST, h, "lime")
    if kind == "cyan":
        g = G["cyan"]; isl = G["cyan_full"].difference(unary_union([Polygon(r) for r in polys(g)[0].interiors])); D = full(close(unary_union([G["cyan_full"], G["back_bow"]]), 12)); low = lambda x, y: 1 - .72 * step_((y - 505) / 95)
        s, near = head("cyan_head", D, isl, HEAD, h, "cyan", low); holes = [Polygon(r) for r in polys(g)[0].interiors]
        for k in ("cyan_eye_l", "cyan_eye_r"):
            e = next(q for q in holes if q.contains(G[k].representative_point())); on_face(s, near, k + "_black", "gloss", e, h, .24, 24); on_face(s, near, k, "white", G[k], h, COIN, 24, 4, e, .24)
        on_face(s, near, "cyan_nose", "nose", G["cyan_nose"], h, BUTTON, 24); on_face(s, near, "tongue", "tongue", G["tongue"], h, .25, 20, DEEP + 1.5); on_face(s, near, "tongue_in", "lamp0", G["tongue_in"], h, .25, 20, DEEP + 1.5)
        # the bow leans with the face it is tied to, instead of standing on a pillar
        g = G["back_bow"]; x0, y0, x1, y1 = g.bounds; a, b = np.meshgrid(np.arange(x0, x1, 3.), np.arange(y0, y1, 3.)); a, b = a.ravel(), b.ravel(); i = shapely.contains_xy(g, a, b); a, b = a[i], b[i]; H = np.sqrt(np.maximum(s.at(a, b)["u"], 0)); m = np.array([a.mean(), b.mean()]); A = np.c_[np.ones(len(a)), a - m[0], b - m[1]]; f = np.linalg.lstsq(A, H, rcond=None)[0]; f[0] += np.percentile(H - A @ f, 98) + 5; print("the bow leans", np.degrees(np.arctan(f[1:])).round(1), "degrees, the face under it is", H.min().round(), "to", H.max().round(), "high, the bow", (A @ f).min().round(), "to", (A @ f).max().round())
        base = lambda x, y: EQ + f[0] + f[1] * (x - m[0]) + f[2] * (y - m[1]); hi = base(a, b).max()
        p = Part("back_bow", "black", g, h * .8); p.dist("d", g); p.solid(lambda F, z, x, y: both(np.maximum(z - base(x, y), EQ - 4 - z), F["d"], 7), rise(EQ - 6, hi + 2, h))
        for k, u in (("bow_l", .8), ("bow_r", .8), ("bow_knot", 1.6)):
            p = Part(k, "bow", G[k], h * .7); p.puff("u", G[k], 40); up = np.sqrt(p.F["u"].max() * u); lo = min(base(*c) for c in np.array(G[k].exterior.coords)[:, :2]); p.under = lambda F, z, x, y: z - base(x, y); p.solid(lambda F, z, x, y: np.maximum(((z - base(x, y)) * np.abs(z - base(x, y)) - F["u"] * u) / np.sqrt(4 * (z - base(x, y)) ** 2 + 60), base(x, y) - 5 - z), rise(lo - 6, hi + up + 4, h * .7))
    return f"   {kind}: {time.time() - t:.0f} s"


if __name__ == "__main__":
    h = float(sys.argv[1]) if len(sys.argv) > 1 else 1.; only = sys.argv[2].split(",") if len(sys.argv) > 2 else None
    jobs = ["lime", "cyan", "back_letters", "disc", "back_lime", "back_cyan", "lime_chest", "ufo", "back_ufo", "beam", "stars"] + ["letter:" + k for k in ("F", "E", "L", "I", "N", "E2", "i", "n", "v", "a", "d", "e", "r", "s")]
    with Pool(5) as P:
        for m in P.imap_unordered(job, [(k, h) for k in jobs if not only or k in only or k.split(":")[0] in only], chunksize=1): print(m, flush=True)
