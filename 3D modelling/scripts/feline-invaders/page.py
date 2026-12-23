"""Step 5: the same bodies as in volumes.py, with as few points as a page needs: rows of points along every outline, and between them only where the surface bends.
  python page.py [only these,parts]   -> page/<name>.npz"""
import io, json, os, socket, struct, subprocess, sys, tempfile, time
import numpy as np, cv2, shapely
from multiprocessing import Pool
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from shapely.geometry import Polygon
from shapely.ops import unary_union
from skimage.measure import find_contours
import place, volumes as V
SOCK = os.environ.get("NET_SOCK", ""); BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
rad = np.radians


def net(p, e):
    b = io.BytesIO(); np.savez(b, p=p, e=e); b = b.getvalue(); c = socket.socket(socket.AF_UNIX); c.connect(SOCK); c.sendall(struct.pack("<Q", len(b)) + b); f = c.makefile("rb"); n = struct.unpack("<Q", f.read(8))[0]; d = np.load(io.BytesIO(f.read(n))); r = d["p"], d["f"], d["o"]; c.close(); return r


# rows: how far from the edge a row of points runs; line: how far a row may stray from the true outline; bend: how far the surface may stray (pixels) and lean (degrees) between points; wall: how the edge goes down
arc = lambda r, *a: [r * (1 - np.cos(rad(t))) for t in a]
def spec(n):
    if n[:4] in ("top_", "low_"): return dict(rows=arc(9, 0, 28, 58, 90), line=.12, bend=None, wall=[(90., 0)])            # long sides: a letter that jumps stays in its socket
    if n in ("disc", "back_lime", "back_cyan", "back_ufo", "back_letters"):
        r, lo = dict(disc=(15, V.DISC[0]), back_lime=(11, V.FIG[0]), back_cyan=(11, V.FIG[0]), back_ufo=(12, V.UFO[0]), back_letters=(13, V.WORDS[0]))[n]; return dict(rows=arc(r, 0, 20, 42, 66, 90), line=.08 if n == "disc" else .12, bend=None, wall=[(lo + r, 0), (lo + r * (1 - np.sin(rad(40))), 40), (lo, 80)], r=r)
    if n == "back_bow": return dict(rows=arc(7, 0, 30, 60, 90), line=.2, bend=None, wall=[(-60., 0)])
    if n.endswith("_core"): return dict(rows=[0], line=.6, bend=(.6, 14), wall=[], cuts=3., grid=30)
    if n in ("lime_head", "cyan_head", "lime_chest"): return dict(rows=arc(V.LIP, 0, 42, 90), line=.2, bend=(.3, 5.), wall=[(-5.5, 0)], grid=24, skip=61)
    if n.endswith("_black"): return dict(rows=[0, 1., 2.6], line=.14, bend=(.22, 6), wall=[(-5., 0)], grid=14, soft=.12, rim=1.)
    if n.endswith(("eye_l", "eye_r")): return dict(rows=[0, .5, 1.3, 2.6, 4.4], line=.1, bend=(.22, 7), wall=[(-8., 0)], grid=12, soft=.1, lift=.8, rim=1.)
    if "nose" in n or "tongue" in n: return dict(rows=[0, .6, 1.6, 3.2], line=.1, bend=(.2, 7), wall=[(-5., 0)], grid=8, soft=.1, rim=.9)
    if n.startswith("star"): return dict(rows=[0], line=.2, bend=(.4, 12), wall=[], grid=20, soft=.1)
    if n == "beam": return dict(rows=arc(3, 0, 45, 90), line=.2, bend=(.5, 8), wall=[(-12., 0)], grid=40)
    if n == "ufo_belly": return dict(rows=[0, 1., 3.4], line=.12, bend=(.25, 6), wall=[(-6., 0)], grid=20, soft=.12, lift=1.6, rim=.3)
    if n.startswith("lamp"): return dict(rows=[0, .8, 2.4, 5.], line=.1, bend=(.25, 7), wall=[(-9., 0)], grid=14, soft=.12, lift=1.6)
    return dict(rows=[0, 1., 2.6], line=.12, bend=(.25, 7), wall=[(-3., 0)], grid=16)                    # ring, dome, bow


def star(s, height=20.):
    """a four-pointed star cut like a stone: from the middle down to every point of its outline, a sharp ridge along each arm"""
    q = V.polys(V.G[s.name])[0]; c = np.array(q.simplify(.12).exterior.coords)[:-1, :2]; m = np.array(q.centroid.coords)[0]; r = np.hypot(*(c - m).T); a = np.arctan2(*(c - m).T[::-1]); tips = [int(np.where(np.abs(np.angle(np.exp(1j * (a - t)))) < .6, r, 0).argmax()) for t in (-np.pi / 2, 0, np.pi / 2, np.pi)]; tips = sorted(tips); P, N, F = [], [], []; z = V.DISC[1] - 1.
    for k in range(4):
        i, j = tips[k], tips[(k + 1) % 4]; w = c[np.arange(i, j + 1 if j > i else j + 1 + len(c)) % len(c)]; g = np.gradient(w, axis=0); ray = np.c_[w - m, np.full(len(w), -height)]; n = np.cross(np.c_[g, np.zeros(len(w))], ray); n *= np.sign(n[:, 2:]); n /= np.linalg.norm(n, axis=1, keepdims=True); b = sum(len(x) for x in P)
        P.append(np.r_[[[*m, z + height]], np.c_[w, np.full(len(w), z)]]); mid = n.mean(0); N.append(np.r_[[mid / np.linalg.norm(mid)], n]); F.append(np.c_[np.full(len(w) - 1, b), np.arange(1, len(w)) + b, np.arange(2, len(w) + 1) + b])
    p, n, t = np.concatenate(P), np.concatenate(N), np.concatenate(F); fn = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); flip = fn[:, 2] < 0; t[flip] = t[flip][:, ::-1]
    os.makedirs("page", exist_ok=True); np.savez("page/" + s.name, p=p.astype(np.float32), n=n.astype(np.float32), f=t.astype(np.int32), mat=s.mat); print(f"{s.name:18}{s.mat:8}{len(p):6} points {len(t):6} triangles", flush=True)


def page(s, rule, planes):
    if s.name.startswith("star"): return star(s)
    t0 = time.time(); sp = spec(s.name); planes = np.asarray(planes, float); h = s.h
    f = rule({k: v[..., None].astype(np.float32) for k, v in s.F.items()}, planes.astype(np.float32)[None, None], s.x[..., None], s.y[..., None]); m = np.broadcast_to(f, (*s.x.shape, len(planes))).min(-1).astype(float); del f
    if "cuts" in sp: m = np.maximum(m, s.F["c"] - sp["cuts"])
    m = np.pad(m, 1, constant_values=3.); rings = [Polygon(np.c_[s.x0 + (c[:, 1] - 1) * h, s.y0 + (c[:, 0] - 1) * h]).buffer(0) for c in find_contours(m, 0.) if len(c) > 12]; rings = sorted([q for r in rings for q in V.polys(r) if q.area > 6], key=lambda q: -q.area)
    P = Polygon()
    for q in rings: P = P.difference(q) if P.contains(q.representative_point()) else P.union(q)      # biggest first: a ring inside is a hole, a ring inside a hole is an island again
    def solve(x, y, rule=rule):
        """the highest point of the body over (x, y), and which way the surface looks there"""
        F = s.at(x, y); up = planes[::-1]; g = np.empty((len(x), len(up)))
        for k in range(0, len(x), 4000): g[k:k + 4000] = rule({a: v[k:k + 4000, None] for a, v in F.items()}, up[None], x[k:k + 4000, None], y[k:k + 4000, None])
        ins = g < 0; j = ins.argmax(1); none = ~ins.any(1); j[none] = np.abs(g[none]).argmin(1); hi = up[np.maximum(j - 1, 0)].astype(float); lo = up[j].astype(float)
        for _ in range(22): mid = (hi + lo) / 2; i = rule(F, mid, x, y) < 0; lo = np.where(i, mid, lo); hi = np.where(i, hi, mid)
        return lo, none
    def lean(x, y, z, e=.12, rule=rule):
        q = np.c_[x, y, z]; g = lambda q: rule(s.at(q[:, 0], q[:, 1]), q[:, 2], q[:, 0], q[:, 1]); n = np.stack([g(q + e * np.eye(3)[k]) - g(q - e * np.eye(3)[k]) for k in range(3)], 1); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    def split(c, tol, true):
        """more points on a straight bit of a row where the surface under it bends"""
        for _ in range(7):
            d = np.roll(c, -1, 0) - c; L = np.maximum(np.hypot(*d.T), 1e-9); m = np.c_[-d[:, 1], d[:, 0]] / L[:, None]; t = c + d / 2; ins = shapely.contains_xy(P, *(t + m * .6).T); m[~ins] *= -1; k = np.nonzero(L > 5)[0]
            if not len(k): break
            q = np.concatenate([c[k] + d[k] * f + m[k] * (tol + .05) for f in (0, .25, .5, .75, 1)]); z, bad = solve(q[:, 0], q[:, 1]); n = lean(q[:, 0], q[:, 1], z).reshape(5, len(k), 3); z = z.reshape(5, len(k)); bad = bad.reshape(5, len(k)).any(0); f = np.array([.25, .5, .75])[:, None]
            dz = np.abs(z[1:4] - z[0] * (1 - f) - z[4] * f).max(0) / sp["bend"][0]; i = n[0] * (1 - f[..., None]) + n[4] * f[..., None]; i /= np.linalg.norm(i, axis=2, keepdims=True); da = np.degrees(np.arccos(np.clip((i * n[1:4]).sum(2), -1, 1))).max(0) / sp["bend"][1]; go = k[(np.maximum(dz, da * .7) > 1) & ~bad]
            if not len(go): break
            w = shapely.points(c[go] + d[go] / 2); w = shapely.get_coordinates(shapely.line_interpolate_point(true, shapely.line_locate_point(true, w))); far = np.hypot(*(w - c[go] - d[go] / 2).T) > 1; w[far] = (c[go] + d[go] / 2)[far]; c = np.insert(c, go + 1, w, axis=0)     # back onto the true row
        return c
    def supple(c, true, every=7.):
        """along an antenna: a point at least every few pixels, so that it can bend"""
        for _ in range(6):
            d = np.roll(c, -1, 0) - c; w = V.feeler(s.name, c[:, 0], c[:, 1]), V.feeler(s.name, *(c + d / 2).T), V.feeler(s.name, *(c + d).T); go = np.nonzero((np.hypot(*d.T) > every) & (np.max(w, 0) > 0) & (np.min(w, 0) < 1))[0]
            if not len(go): break
            m = c[go] + d[go] / 2; t = shapely.get_coordinates(shapely.line_interpolate_point(true, shapely.line_locate_point(true, shapely.points(m)))); far = np.hypot(*(t - m).T) > 1; t[far] = m[far]; c = np.insert(c, go + 1, t, axis=0)
        return c
    shapely.prepare(P)
    # ---- the rows
    pts, edges, ring0, last, own = [], [], [], 0., []; n0 = 0
    for k, d in enumerate(sp["rows"]):
        q = P.buffer(-(d if k else sp.get("soft", .03)), quad_segs=12); gap = d - last if k else 9.; last = d; tol = min(sp["line"], gap / 3.2)
        if k + 1 < len(sp["rows"]): tol = min(tol, (sp["rows"][k + 1] - d) / 3.2)
        for g in V.polys(q.simplify(tol)):
            if g.area < 3: continue
            if not k: own.append([])
            for r in (g.exterior, *g.interiors):
                c = np.array(r.coords)[:-1, :2]
                if len(c) < 3: continue
                if sp["bend"]: c = split(c, tol, q.boundary)
                c = supple(c, q.boundary)
                i = np.arange(len(c)) + n0; pts.append(c); edges.append(np.c_[i, np.roll(i, -1)]); n0 += len(c)
                if not k: ring0.append(i); own[-1].append(c.astype(np.float32).astype(float))
    own = unary_union([Polygon(o[0], o[1:]) for o in own if o]); shapely.prepare(own)               # the outline as it is now: what lies outside it, by however little, is not part of the piece
    rows = np.concatenate(pts); edges = np.concatenate(edges); inner = P.buffer(-(sp["rows"][-1] + 3)); extra = np.zeros((0, 2)); G = sp.get("grid")
    if G and not inner.is_empty:
        x0, y0, x1, y1 = inner.bounds; a, b = np.meshgrid(np.arange(x0 + G * .3, x1, G), np.arange(y0 + G * .3, y1, G * .866)); a[1::2] += G / 2; a, b = a.ravel(), b.ravel(); ok = shapely.contains_xy(inner, a, b); extra = np.c_[a[ok], b[ok]]
    if V.feeler(s.name, rows[:, 0], rows[:, 1]).any():
        g = next(k for k in V.FEEL if k in s.name); (x0, y0), (x1, y1), _, st = V.FEEL[g]; deep = P.buffer(-(sp["rows"][-1] + 2.5)); a, b = np.meshgrid(np.arange(st[0], st[1], 7.), np.arange(y1 - 8, y0 + 4, 7.)); a, b = a.ravel(), b.ravel(); ok = shapely.contains_xy(deep, a, b); extra = np.r_[extra, np.c_[a[ok], b[ok]]]
    shapely.prepare(P); samples = None
    if sp["bend"]:
        st = 2.4 if P.area > 4000 else 1.3; a, b = np.meshgrid(np.arange(s.x0, s.x.max(), st), np.arange(s.y0, s.y.max(), st)); a, b = a.ravel(), b.ravel(); deep = P.buffer(-max(sp["rows"][-1] * .6, .6)); ok = shapely.contains_xy(deep, a, b); a, b = a[ok], b[ok]; z, bad = solve(a, b); a, b, z = a[~bad], b[~bad], z[~bad]; samples = (a, b, z, lean(a, b, z))
    for turn in range(14):
        p2, tri, orig = net(np.r_[rows, extra], edges); c = p2[tri].mean(1); ar = np.cross(p2[tri[:, 1]] - p2[tri[:, 0]], p2[tri[:, 2]] - p2[tri[:, 0]]); ok = shapely.contains_xy(own, c[:, 0], c[:, 1]) & (np.abs(ar) > 1e-4); tri = tri[ok]
        x, y = p2[:, 0], p2[:, 1]; z, _ = solve(x, y); nn = lean(x, y, z)
        if samples is None: break
        a, b, sz, sn = samples; Q = 4.; W, H = int((s.x.max() - s.x0) * Q) + 4, int((s.y.max() - s.y0) * Q) + 4; idm = np.full((H, W), -1, np.int32); q = np.round((p2 - [s.x0, s.y0]) * Q * 8).astype(np.int32)
        for k, t in enumerate(tri): cv2.fillConvexPoly(idm, q[t], k, cv2.LINE_8, 3)
        k = idm[((b - s.y0) * Q).round().astype(int), ((a - s.x0) * Q).round().astype(int)]; ok = k >= 0; k = k[ok]; T = tri[k]; A, B, C = p2[T[:, 0]], p2[T[:, 1]], p2[T[:, 2]]; w = np.c_[a[ok], b[ok]]; den = np.cross(B - A, C - A); den = np.where(np.abs(den) < 1e-9, 1e-9, den); v = np.cross(w - A, C - A) / den; u = np.cross(B - A, w - A) / den; v, u = np.clip(v, 0, 1), np.clip(u, 0, 1); bc = np.c_[1 - v - u, v, u]
        iz = (z[T] * bc).sum(1); inn = (nn[T] * bc[..., None]).sum(1); inn /= np.maximum(np.linalg.norm(inn, axis=1, keepdims=True), 1e-9); dz = np.abs(iz - sz[ok]) * sn[ok][:, 2] / sp["bend"][0]; da = np.degrees(np.arccos(np.clip((inn * sn[ok]).sum(1), -1, 1))) / sp["bend"][1]; er = np.maximum(dz, da)
        near, _ = cKDTree(p2).query(w, k=1); er = np.where(near < 2.2, 0, er); o = np.lexsort((-er, k)); first = np.r_[True, k[o][1:] != k[o][:-1]]; pick = o[first]; pick = pick[er[pick] > 1]
        if not len(pick): break
        pick = pick[np.argsort(-er[pick])]; new = []; 
        for i in pick:                                                             # the worst first, and not two right next to each other
            if all((w[i][0] - j[0]) ** 2 + (w[i][1] - j[1]) ** 2 > 9 for j in new[-60:]): new.append(w[i])
        extra = np.r_[extra, np.array(new)]
    back = {int(o): i for i, o in enumerate(orig) if o >= 0}
    if s.under is not None:                                                         # right on the outline a round thing stands upright, and its height there is a matter of a hair: the rim is laid a fixed step above what it sits on
        i = np.array([back[int(k)] for r in ring0 for k in r if int(k) in back]); a, b = x[i], y[i]; c = solve(a, b, s.under)[0]; m = lean(a, b, c, rule=s.under); F = [s.at(a + u, b + v)["e" if "e" in s.F else "u" if "u" in s.F else "b"] for u, v in ((.4, 0), (-.4, 0), (0, .4), (0, -.4))]; o = -np.c_[F[0] - F[1], F[2] - F[3], 0 * a]; o /= np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-9)
        z[i] = c + sp.get("rim", .8); nn[i] = m * np.cos(rad(68)) + o * np.sin(rad(68))
    p = np.c_[p2, z + sp.get("lift", 0)]; faces = [tri]
    # ---- the edge going down
    for r in ring0:
        i = np.array([back[int(k)] for k in r if int(k) in back]); prev = i; out = lean(p2[i, 0], p2[i, 1], p[i, 2] - (.8 if sp.get("r") or s.name[:4] in ("top_", "low_") else 0)); out[:, 2] = 0; out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9); skip = p[i, 2] < sp.get("skip", -1e9)
        for zz, ph in sp["wall"]:
            zz = zz if zz > -30 else zz; new = np.arange(len(i)) + len(p); inset = sp.get("r", 0) * (1 - np.cos(rad(ph))); zrow = np.full(len(i), zz) if zz > 0 or sp.get("r") else p[i, 2] + zz; p = np.r_[p, np.c_[p2[i] - out[:, :2] * inset, zrow]]; nn = np.r_[nn, np.c_[out[:, :2] * np.cos(rad(ph)), np.full(len(i), -np.sin(rad(ph)))]]
            a, b, c, d = prev, np.roll(prev, -1), np.roll(new, -1), new; keep = ~(skip & np.roll(skip, -1)); faces += [np.c_[a, b, c][keep], np.c_[a, c, d][keep]]; prev = new
    t = np.concatenate(faces); a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]; fn = np.cross(b - a, c - a); big = np.linalg.norm(fn, axis=1) > 1e-6; t, fn = t[big], fn[big]; flip = (fn * nn[t].sum(1)).sum(1) < 0; t[flip] = t[flip][:, ::-1]
    u, inv = np.unique(t, return_inverse=True); os.makedirs("page", exist_ok=True); np.savez("page/" + s.name, p=p[u].astype(np.float32), n=nn[u].astype(np.float32), f=inv.reshape(-1, 3).astype(np.int32), mat=s.mat); print(f"{s.name:18}{s.mat:8}{len(u):6} points {len(t):6} triangles, {turn} rounds, {time.time() - t0:.1f} s", flush=True)


V.Part.solid = page
if __name__ == "__main__":
    only = sys.argv[1].split(",") if len(sys.argv) > 1 else None
    if not only: [os.remove("page/" + f) for f in (os.listdir("page") if os.path.isdir("page") else []) if f.endswith(".npz")]                                   # nothing of an earlier run stays in
    SOCK = os.environ["NET_SOCK"] = os.path.join(tempfile.mkdtemp(prefix="net"), "s"); B = subprocess.Popen(["nice", BLENDER, "-b", "--factory-startup", "--python", os.path.join(place.HERE, "net_server.py"), "--", SOCK], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    while not os.path.exists(SOCK): time.sleep(.1)
    jobs = ["lime", "cyan", "back_letters", "disc", "back_lime", "back_cyan", "lime_chest", "ufo", "back_ufo", "beam", "stars"] + ["letter:" + k for k in ("F", "E", "L", "I", "N", "E2", "i", "n", "v", "a", "d", "e", "r", "s")]
    try:
        with Pool(5) as P:
            for m in P.imap_unordered(V.job, [(k, .7) for k in jobs if not only or k in only or k.split(":")[0] in only], chunksize=1): print(m, flush=True)
    finally:
        c = socket.socket(socket.AF_UNIX); c.connect(SOCK); c.sendall(struct.pack("<Q", 0)); c.close(); B.wait(20)
    import glob; print("total", sum(len(np.load(f)["p"]) for f in glob.glob("page/*.npz")))
