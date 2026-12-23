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
        s.name, s.mat, s.h = name, mat, h; x0, y0, x1, y1 = area.bounds; s.x0, s.y0 = x0 - pad, y0 - pad; nx, ny = int((x1 - x0 + 2 * pad) / h) + 2, int((y1 - y0 + 2 * pad) / h) + 2
        s.x, s.y = np.meshgrid(s.x0 + np.arange(nx) * h, s.y0 + np.arange(ny) * h); s.F = {}; s.S = {}
    def dist(s, key, g): s.F[key] = edge_distance(g, s.x, s.y); return s.F[key]
    def puff(s, key, g, top=None, weight=None):
        U = puffed(g, edge_distance(g, s.x, s.y), s.x0, s.y0, s.h)
        if weight is not None: U = U * weight(s.x, s.y)
        if top: H = np.sqrt(np.maximum(U, 0)); U = np.where(U > 0, (top * np.tanh(H / top)) ** 2, U)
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
DISC, FIG, UFO, WORDS = (-24, 34), (-4, 62), (86, 128), (6, 150)
EQ = 57                          # where the balloons have their widest line: just inside the black under them
LIP, DEEP = 3.2, 5.5             # the rounded lip along every black line in a face, and how deep the line lies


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
    lens = (lambda F: np.sqrt(np.maximum(F["o"] * k_over, 0))) if over is not None else (lambda F: 0)
    def rule(F, z, x, y): a = near(F, z) - lens(F); e = np.where(F["e"] > 0, F["e"] * k, F["e"] * 3.); return np.maximum((a * np.abs(a) - e) / np.sqrt(4 * a * a + 30 * k), -a - sink)     # outside its outline it drops away at once
    p.solid(rule, rise(max(lo, EQ - 6), hi, min(h, .6))); return p


def job(a):
    kind, h = a; t = time.time()
    if kind == "disc": block("disc", G["disc"], *DISC, 15, h)
    if kind == "back_lime": block("back_lime", G["back_lime"], *FIG, 11, h)
    if kind == "back_cyan": block("back_cyan", G["back_cyan"], *FIG, 11, h)
    if kind == "back_ufo": block("back_ufo", G["back_ufo"], *UFO, 12, h)
    if kind == "back_letters": block("back_letters", G["back_letters"], *WORDS, 13, h)
    if kind.startswith("letter:"): k = kind[7:]; block(("low_" if k.islower() else "top_") + k, G[k], WORDS[1] - 4, WORDS[1] + 34, 9, h * .8, "pink" if k in ("F", "E", "L", "I", "N", "E2") else "silver")
    if kind == "beam":
        g = G["beam_full"]; s = Part("beam", "beam", g, h); s.dist("d", g); at = lambda y: DISC[1] + 6 + 72 * (1 - step_((y - 206) / 120))
        s.solid(lambda F, z, x, y: both(np.abs(z - at(y)) - 5, F["d"], 2.5), rise(DISC[1] - 4, DISC[1] + 90, h))
    if kind == "stars":
        for k in ("star_l", "star_r"):
            s = Part(k, "pink", G[k], h * .7); s.dist("d", G[k]); s.F["d"] = gaussian_filter(s.F["d"], .5 / h); s.solid(lambda F, z, x, y: np.maximum((z - DISC[1] + 1 + 1.25 * F["d"]) / 1.6, DISC[1] - 5 - z), rise(DISC[1] - 6, DISC[1] + 26, h * .7))
    if kind == "ufo":
        top = UFO[1]
        for k, u, mat, cap in (("ufo_ring", 1.5, "silver", 30), ("ufo_dome", 1.9, "silver", 46), ("lamp_l", .6, "lamp", 30), ("lamp_c", .6, "lamp", 30), ("lamp_r", .6, "lamp", 30)):
            s = Part(k, mat, G[k], h * .8); s.puff("u", G[k], cap); hi = np.sqrt(s.F["u"].max() * u); s.solid(lambda F, z, x, y: np.maximum(((z - top) * np.abs(z - top) - F["u"] * u) / np.sqrt(4 * (z - top) ** 2 + 60), top - 5 - z), rise(top - 6, top + hi + 4, h * .8))
        s = Part("ufo_belly", "gloss", G["ufo_belly"].difference(G["beam_full"].buffer(9)), h); g = clean(G["ufo_belly"].difference(G["ufo_ring"].buffer(2.)).difference(G["beam_full"].buffer(8)), 2); s.puff("u", g, 14); s.solid(lambda F, z, x, y: np.maximum(((z - top) * np.abs(z - top) - F["u"] * .35) / np.sqrt(4 * (z - top) ** 2 + 60), top - 4 - z), rise(top - 5, top + 14, h))
    if kind == "lime":
        g = G["lime_head"]; D = full(close(full(g), 7)); s, near = head("lime_head", D, g, 118, h, "lime"); holes = [Polygon(r) for r in polys(g)[0].interiors]
        for k in ("lime_eye_l", "lime_eye_r"):
            e = next(q for q in holes if q.contains(G[k].representative_point())); on_face(s, near, k + "_black", "gloss", e, h, .24, 24); on_face(s, near, k, "white", G[k], h, .07, 24, 4, e, .24)
        on_face(s, near, "lime_nose", "nose", G["lime_nose"], h, .9, 24)
    if kind == "lime_chest": g = G["lime_chest_full"]; head("lime_chest", full(close(g, 5)), g, 62, h, "lime")
    if kind == "cyan":
        g = G["cyan"]; isl = G["cyan_full"].difference(unary_union([Polygon(r) for r in polys(g)[0].interiors])); D = full(close(unary_union([G["cyan_full"], G["back_bow"]]), 7)); low = lambda x, y: 1 - .72 * step_((y - 505) / 95)
        s, near = head("cyan_head", D, isl, 118, h, "cyan", low); holes = [Polygon(r) for r in polys(g)[0].interiors]
        for k in ("cyan_eye_l", "cyan_eye_r"):
            e = next(q for q in holes if q.contains(G[k].representative_point())); on_face(s, near, k + "_black", "gloss", e, h, .24, 24); on_face(s, near, k, "white", G[k], h, .07, 24, 4, e, .24)
        on_face(s, near, "cyan_nose", "nose", G["cyan_nose"], h, .9, 24); on_face(s, near, "tongue", "tongue", G["tongue"], h, .25, 20, DEEP + 1.5); on_face(s, near, "tongue_in", "lamp0", G["tongue_in"], h, .25, 20, DEEP + 1.5)
        q = s.at(*np.array([p for p in np.concatenate([np.array(r.exterior.coords) for r in polys(G["back_bow"])])]).T)["u"]; print("the face under the bow is", np.sqrt(np.maximum(q, 0)).round()[::60], "high"); top = EQ + 100
        block("back_bow", G["back_bow"], EQ, top, 7, h * .8)
        for k, u in (("bow_l", .8), ("bow_r", .8), ("bow_knot", 1.6)):
            p = Part(k, "bow", G[k], h * .7); p.puff("u", G[k], 40); hi = np.sqrt(p.F["u"].max() * u); p.solid(lambda F, z, x, y: np.maximum(((z - top) * np.abs(z - top) - F["u"] * u) / np.sqrt(4 * (z - top) ** 2 + 60), top - 5 - z), rise(top - 6, top + hi + 4, h * .7))
    return f"   {kind}: {time.time() - t:.0f} s"


if __name__ == "__main__":
    h = float(sys.argv[1]) if len(sys.argv) > 1 else 1.; only = sys.argv[2].split(",") if len(sys.argv) > 2 else None
    jobs = ["lime", "cyan", "back_letters", "disc", "back_lime", "back_cyan", "lime_chest", "ufo", "back_ufo", "beam", "stars"] + ["letter:" + k for k in ("F", "E", "L", "I", "N", "E2", "i", "n", "v", "a", "d", "e", "r", "s")]
    with Pool(5) as P:
        for m in P.imap_unordered(job, [(k, h) for k in jobs if not only or k in only or k.split(":")[0] in only], chunksize=1): print(m, flush=True)
