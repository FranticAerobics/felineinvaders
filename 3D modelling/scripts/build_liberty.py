# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The Statue of Liberty of the New York header: one figure out of three shapes, the hard parts built clean.

  Blender -b --factory-startup --python scripts/build_liberty.py -- figure parts finish
  python scripts/city_file.py put <nyc.bin of the site> models/statue-of-liberty/liberty.npz <new nyc.bin>

The figure comes from the approved blueprint (../Art director/blueprints/statue-of-liberty.jpg), pulled into 3D by picture_to_shape.py:
  whole.obj   the whole picture (--seed 1)                              body, robe, left arm
  head.obj    --box 590,100,800,330 --seed 2                            head, chest, sleeve and raised arm
  hand.obj    --box 545,30,640,215  --seed 2                            the hand round the torch
They live in models/statue-of-liberty/raw (not in git, 60 MB). 'figure' joins them into one solid through distance fields, so there is
no seam; crown, torch, tablet and pedestal are built here from numbers, because a machine-made shape has no crisp edges.
Units: x right, y up, z to the front, as in the shapes themselves. One pixel of the blueprint is 1/365.17.
"""
import bpy, sys, json, math, os
import numpy as np, openvdb as vdb
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent / "models" / "statue-of-liberty"; RAW = HERE / "raw"
H = .0025; LO = np.round(np.array([-.36, -.60, -.33]) / H).astype(int); HI = np.round(np.array([.40, .80, .33]) / H).astype(int); SHAPE = tuple(HI - LO + 1)
HEAD = (.341, (.0015, .480, .0628)); HAND = (.478, (-.208, .745, .106))     # scale and move that lay the close-ups on the picture and on the body
EYE = np.array([-.0053, .5209])                                             # the middle of the crown, seen from the front
# the raised arm between sleeve and hand: height, middle x, middle z, half width, half depth
ARM = np.array([(.44, -.200, .058, .043, .043), (.48, -.211, .070, .0375, .037), (.51, -.217, .076, .0372, .0368), (.54, -.2225, .081, .036, .0355), (.57, -.228, .087, .0335, .0335), (.60, -.2335, .0925, .031, .032),
                (.63, -.2385, .0955, .0282, .031), (.66, -.243, .0965, .0265, .031), (.70, -.248, .097, .026, .031)])
# the tablet: middle of its front, the directions of its width and height, half sizes and thickness
TAB_N = np.array([-.461, .394, .795]); TAB_N /= np.linalg.norm(TAB_N); TAB_U = np.array([.723, -.352, .594]); TAB_U -= TAB_N * (TAB_U @ TAB_N); TAB_U /= np.linalg.norm(TAB_U); TAB_V = np.cross(TAB_N, TAB_U)
TAB_C = np.array([.2255, .0745, .1372]) + TAB_N * .003 - TAB_U * .0325; TAB_W, TAB_H, TAB_T = .0880, .1475, .060


def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def obj(path):
    v, f = [], []
    for l in open(path):
        if l[:2] == "v ": v.append(l.split()[1:4])
        elif l[:2] == "f ": f.append([x.split("/")[0] for x in l.split()[1:4]])
    return np.array(v, np.float32), np.array(f, np.int64).astype(np.uint32) - 1


def field(v, f, reach=30):
    """Distance to the surface on the grid, negative inside."""
    g = vdb.FloatGrid.createLevelSetFromPolygons(points=v.astype(np.float32), triangles=f.astype(np.uint32), transform=vdb.createLinearTransform(voxelSize=H), halfWidth=reach)
    a = np.empty(SHAPE, np.float32); g.copyToArray(a, ijk=tuple(int(i) for i in LO)); return a


def surface(a):
    g = vdb.FloatGrid(background=.05); g.transform = vdb.createLinearTransform(voxelSize=H); g.copyFromArray(np.clip(a, -.05, .05).astype(np.float32), ijk=tuple(int(i) for i in LO))
    p, t, q = g.convertToPolygons(isovalue=0., adaptivity=0.); t = np.concatenate([t, q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) if len(q) else t; return np.asarray(p, np.float32), np.asarray(t, np.int64)


def soft(a, n=1):
    for _ in range(n):
        for k in range(3):
            b = a.copy(); s = [slice(None)] * 3; l, m, r = list(s), list(s), list(s); l[k], m[k], r[k] = slice(0, -2), slice(1, -1), slice(2, None); a[tuple(m)] = .25 * b[tuple(l)] + .5 * b[tuple(m)] + .25 * b[tuple(r)]
    return a


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)


def capsule(P, a, b, ra, rb):
    a, b = np.array(a), np.array(b); d = b - a; t = np.clip(sum((P[i] - a[i]) * d[i] for i in range(3)) / (d @ d), 0, 1); return np.sqrt(sum((P[i] - a[i] - t * d[i]) ** 2 for i in range(3))) - (ra + (rb - ra) * t)


def largest(v, f):
    """Only the figure itself, no crumbs."""
    root = np.arange(len(v))
    while True:
        m = np.minimum.reduce([root[f[:, 0]], root[f[:, 1]], root[f[:, 2]]]); new = root.copy()
        for k in range(3): np.minimum.at(new, f[:, k], m)
        new = new[new]
        if (new == root).all(): break
        root = new
    lab, n = np.unique(root[f[:, 0]], return_counts=True); print("   pieces", sorted(n.tolist(), reverse=True)[:8]); f = f[root[f[:, 0]] == lab[n.argmax()]]; use = np.unique(f); at = np.zeros(len(v), int); at[use] = np.arange(len(use)); return v[use], at[f]


def normals(v, f, rounds=0):
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]).astype(float); s = np.sign((g * (v[f].mean(1) - v.mean(0))).sum()); g *= s; n = np.zeros((len(v), 3))
    for k in range(3): np.add.at(n, f[:, k], g)
    for _ in range(rounds):
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); q = n.copy()
        for a, b in ((0, 1), (1, 2), (2, 0)): np.add.at(q, f[:, a], n[f[:, b]]); np.add.at(q, f[:, b], n[f[:, a]])
        n = q
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def reduce(v, f, count):
    """Blender's own edge collapse down to about 'count' faces."""
    me = bpy.data.meshes.new("r"); me.from_pydata([tuple(p) for p in v.tolist()], [], f.tolist()); o = bpy.data.objects.new("r", me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o
    d = o.modifiers.new("d", "DECIMATE"); d.ratio = count / len(f); d.use_collapse_triangulate = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); m.calc_loop_triangles(); p = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", p); t = np.empty(len(m.loop_triangles) * 3, np.int32); m.loop_triangles.foreach_get("vertices", t); e.to_mesh_clear(); bpy.data.objects.remove(o); return p.reshape(-1, 3).astype(float), t.reshape(-1, 3).astype(int)


def lens(v, spots, back=False):
    """Blows up the space round a spot (middle, radius, how much), or takes that back: what is larger while the mesh is reduced keeps more points."""
    for c, r, k in (reversed(spots) if back else spots):
        q = v - np.array(c); d = np.maximum(np.linalg.norm(q, axis=1), 1e-9); x = np.linspace(0, 6, 6001); slope = k + (1 - k) * sm(.75 * r, 1.6 * r, x); y = np.concatenate([[0], np.cumsum((slope[1:] + slope[:-1]) / 2 * np.diff(x))]); v = np.array(c) + q * ((np.interp(d, y, x) if back else np.interp(d, x, y)) / d)[:, None]
    return v


def finer(v, f, inside):
    """Every edge with both ends inside gets a point in its middle; the triangles next to them are cut to match, so nothing comes apart."""
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1); e = np.unique(e[inside[e].all(1)], axis=0); mid = {tuple(q): len(v) + i for i, q in enumerate(e.tolist())}; hit = inside[f].sum(1) >= 2; out = []
    for a, b, c in f[hit].tolist():
        m = [mid.get((min(p, q), max(p, q))) for p, q in ((a, b), (b, c), (c, a))]; k = sum(x is not None for x in m)
        if k == 3: out += [[a, m[0], m[2]], [m[0], b, m[1]], [m[2], m[1], c], m]
        elif k == 1:
            i = [x is not None for x in m].index(True); p, q, r = [(a, b, c), (b, c, a), (c, a, b)][i]; out += [[p, m[i], r], [m[i], q, r]]
        elif k == 2:
            i = [x is None for x in m].index(True); p, q, r = [(a, b, c), (b, c, a), (c, a, b)][i]; x, y = m[(i + 1) % 3], m[(i + 2) % 3]; out += [[p, q, x], [p, x, y], [y, x, r]]
        else: out.append([a, b, c])
    return np.concatenate([v, v[e].mean(1)]), np.concatenate([f[~hit], np.array(out, int)])


MIDDLE, EYES, MOUTH = -.0180, ((-.0500, .4660), (.0150, .4655)), (-.0185, .4000)


def face(v, f):
    """What the drawing has and the shape from the picture had not: lids over the eyes, a lower lip. Pushed out or in along the way she looks."""
    for box in (.078, .062): v, f = finer(v, f, (abs(v[:, 0] - MIDDLE) < box * .85) & (v[:, 1] > .372) & (v[:, 1] < .492) & (v[:, 2] > .118))
    on = (v[:, 2] > .118) & (v[:, 1] > .36) & (v[:, 1] < .50) & (abs(v[:, 0] - MIDDLE) < .062); x, y = v[on, 0], v[on, 1]; d = np.zeros(on.sum()); g = lambda q, s: np.exp(-(q / s) ** 2)
    for i, (cx, cy) in enumerate(EYES):
        out = 1 if i else -1; u = (x - cx) / .0148 * out; w = np.clip(1 - u * u, 0, 1); tilt = -.0008 * u; up = cy + .0052 * w ** .75 + tilt; low = cy - .0040 * w ** .85 + tilt; side = sm(1.12, .80, abs(u)); wide = sm(1.45, .95, abs(u))      # u: from the nose to the temple
        inside = sm(-.0004, .0008, up - y) * sm(-.0004, .0008, y - low) * side
        d += -.0024 * inside + .0022 * inside * np.clip(1 - (u * .85) ** 2 - ((y - cy) / .0062) ** 2, 0, 1)                          # the ball lies behind the lids and is round
        d += wide * (.0021 * g(y - up - .0013, .0016) - .0019 * g(y - up - .0050, .0020) + .0005 * g(y - low + .0014, .0018) - .0008 * g(y - low + .0050, .0024))      # upper lid, the fold over it, lower lid, a hint of a hollow under it
    u = (x - MOUTH[0]) / .0215; w = np.clip(1 - u * u, 0, 1); line = MOUTH[1] + .0011 * u * u - .0010 * g(u, .22); full = w ** .6
    d += full * (.0016 * g(y - line - .0036, .0026) - .0020 * g(y - line, .0014) + .0030 * g(y - line + .0046, .0040)) - .0014 * g(u, .75) * g(y - line + .0118, .0032) - .0012 * (g(u - 1.02, .16) + g(u + 1.02, .16)) * g(y - line, .0030)      # upper lip, the line between, lower lip, the dip under it, the corners
    v = v.copy(); q = v[on]; q[:, 2] += d; q[:, 0] += d * -.12; v[on] = q; return v, f


def nearest(v, at):
    from mathutils.kdtree import KDTree
    T = KDTree(len(v)); [T.insert(p, i) for i, p in enumerate(v.tolist())]; T.balance(); return np.array([T.find(p)[1] for p in at.tolist()])


def hollow(v, f, n):
    """How far each point lies in a hollow (more than 0) or on a ridge (less), looked at in three sizes: a lip, a fold, a large fold."""
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1), axis=0); c = np.bincount(e.ravel(), minlength=len(v))[:, None].astype(float); q, out, done = v.copy(), np.zeros(len(v)), 0
    for rounds, weight in ((6, 60.), (24, 26.), (90, 9.)):
        for _ in range(rounds - done): s = np.zeros_like(q); np.add.at(s, e[:, 0], q[e[:, 1]]); np.add.at(s, e[:, 1], q[e[:, 0]]); q = q * .4 + s / c * .6
        done = rounds; out += np.clip(((q - v) * n).sum(1) * weight, -.10, .34)
    return np.clip(out, -.10, .46)


def lookup(v, f, n, at):
    """The direction of the fine surface at the points of the coarse one."""
    from mathutils.bvhtree import BVHTree
    T = BVHTree.FromPolygons(v.tolist(), f.tolist()); out = np.empty((len(at), 3))
    for i, p in enumerate(at.tolist()):
        q, _, k, _ = T.find_nearest(p); a, b, c = v[f[k]]; e0, e1, e2 = b - a, c - a, np.array(q) - a; d00, d01, d11, d20, d21 = e0 @ e0, e0 @ e1, e1 @ e1, e2 @ e0, e2 @ e1; w = d00 * d11 - d01 * d01; y = (d11 * d20 - d01 * d21) / w if w > 1e-20 else 0; z = (d00 * d21 - d01 * d20) / w if w > 1e-20 else 0; out[i] = n[f[k][0]] * (1 - y - z) + n[f[k][1]] * y + n[f[k][2]] * z
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


def figure():
    X, Y, Z = (np.arange(LO[k], HI[k] + 1, dtype=np.float32) * H for k in range(3)); X, Y, Z = X[:, None, None], Y[None, :, None], Z[None, None, :]; P = (X, Y, Z)
    v, f = obj(RAW / "whole.obj"); W = field(v, f)
    v, f = obj(RAW / "head.obj"); B = field(v * HEAD[0] + np.array(HEAD[1], np.float32), f)
    v, f = obj(RAW / "hand.obj"); T = field(v * HAND[0] + np.array(HAND[1], np.float32), f)
    arm = [np.interp(Y, ARM[:, 0], ARM[:, k]).astype(np.float32) for k in range(1, 5)]; tube = (np.sqrt(((X - arm[0]) / arm[2]) ** 2 + ((Z - arm[1]) / arm[3]) ** 2) - 1) * .5 * (arm[2] + arm[3])
    # chest: body below, bust above, along the line where both are nearly the same
    w = sm(.195, .265, Y - .03 * sm(.15, .21, X)); D = W * (1 - w) + B * w
    # the soft crown goes; what is left of the skull is closed with a round cap that the new crown hides
    rx, ry = X - EYE[0], Y - EYE[1]; r = np.sqrt(rx ** 2 + ry ** 2); a = np.degrees(np.abs(np.arctan2(rx, ry))); cut = np.interp(a, [0, 25, 50, 70, 90, 180], [.070, .076, .084, .092, .099, .099]).astype(np.float32)
    D = np.maximum(D, np.minimum(np.minimum(r - cut, ry), tube - .006)); D = np.maximum(D, np.minimum(np.minimum(np.minimum(np.abs(rx) - .103, ry + .038), .004 - ry), tube - .006))
    cap = (np.sqrt(((X + .012) / .092) ** 2 + ((Y - .505) / .090) ** 2 + ((Z - .035) / .092) ** 2) - 1) * .09; D = np.where(Y > .47, smin(D, cap, .012), D)
    # the arm: sleeve and elbow from the bust, a clean limb, then the hand
    left = X < -.155; up = sm(.485, .50, Y); D = np.where(left & (Y > .485), np.maximum(D, (tube - .005) * up + D * (1 - up)), D)
    T = np.maximum(np.maximum(T, X + .195), Y - .772); T = np.maximum(T, np.minimum(-(X + .2655), .660 - Y))
    A = D * (1 - sm(.56, .60, Y)) + tube * sm(.56, .60, Y); u = sm(.635, .665, Y); A = A * (1 - u) + T * u; D = np.where(left & (Y > .55), A, D)
    # four fingers round the front edge of the tablet
    e = TAB_C + TAB_U * (TAB_W + .004)
    for k, (t, l) in enumerate(((.030, .034), (.006, .040), (-.018, .038), (-.041, .030))):
        base = e + TAB_V * t - TAB_N * .030; knee = e + TAB_V * (t + .002) + TAB_N * .0035 + TAB_U * .004; tip = knee - TAB_U * l + TAB_V * .003 + TAB_N * .0005
        for p, q, ra, rb in ((base, knee, .0125, .0118), (knee, tip, .0118, .0092)): D = smin(D, capsule(P, p, q, ra, rb), .007)
    # the cloak bulged like a bag on the hip under the raised arm: laid flat, and the folds of the front carried round over it
    side = sm(-.10, -.17, X); D = D + side * np.exp(-((Y - .030) / .058) ** 2) * .046
    turn = np.arctan2(X + .01, Z + .02); fold = Y - .150 * (1 + np.sin(np.clip(turn, -2.2, 0))) + .30 * Z; wave = .5 + .5 * np.cos(2 * np.pi * fold / (.058 + .10 * np.clip(Y - .03, -.05, .08))); near = sm(-.110, -.175, X) * np.exp(-((Y - .030) / .090) ** 4)
    D = D - near * (.0085 * wave ** 1.4 - .0035)
    # what the clean tablet does not cover of the soft one, and the soft base plate
    q = [(P[0] - TAB_C[0]) * a[0] + (P[1] - TAB_C[1]) * a[1] + (P[2] - TAB_C[2]) * a[2] for a in (TAB_U, TAB_V, TAB_N)]; D = np.maximum(D, np.minimum(np.minimum(np.minimum(-(q[0] + TAB_W - .004), q[0] + TAB_W + .045), np.minimum(q[1] - .035, .19 - q[1])), np.minimum(q[2] + .13, .02 - q[2])))
    # her left arm: under the cloak down from the shoulder, the forearm forward under the tablet, the sleeve hanging from it, the wrist, the back of the hand
    C = lambda *k: np.array(k, float); chain = lambda k, *parts: __import__("functools").reduce(lambda x, y: smin(x, y, k), [capsule(P, *c) for c in parts])
    top, bend, elbow, cuff = C(.126, .272, .008), C(.176, .140, -.014), C(.188, .000, .010), C(.250, -.030, .100); palm = e - TAB_N * .038 - TAB_V * .004
    L = chain(.030, (top, bend, .046, .050), (bend, elbow, .050, .052), (elbow, cuff, .050, .038), (elbow + C(.012, -.020, .030), C(.176, -.215, .045), .040, .026), (elbow, C(.160, -.200, -.010), .046, .030))
    L = L - .0050 * np.cos(2 * np.pi * (Y * .55 + X * 1.05 + Z * .75) / .046) * sm(.30, .22, Y) * sm(-.26, -.17, Y)                # folds
    L = np.maximum(L, -(X - .070)); hand = chain(.010, (cuff - (palm - cuff) * .25, palm, .0215, .0205), (e - TAB_N * .034 + TAB_V * .032, e - TAB_N * .034 - TAB_V * .040, .0165, .0165))
    L = smin(L, hand, .006); L = np.maximum(L, np.minimum(np.minimum(q[2] + .012, TAB_W - .002 - np.abs(q[0])), TAB_H - .002 - np.abs(q[1]))); D = smin(D, L, .014)
    D = np.maximum(D, -.5345 - Y); D = soft(D, 2); v, f = surface(D); v, f = largest(v, f); print("figure", len(v), "points", len(f), "faces", v.min(0).round(3), v.max(0).round(3)); np.savez(HERE / "raw" / "figure.npz", v=v, f=f); return v, f


# ---------------------------------------------------------------- the parts with crisp edges

COPPER, PLATE, STONE, GOLD, DARK, STAMP = range(6); BLOCKS = 5          # material numbers, see mats(); step number i of the pedestal has BLOCKS + i


class Mesh:
    def __init__(self): self.v, self.n, self.f, self.m, self.k = [], [], [], [], 0
    def add(self, v, n, f, m):
        v, n, f = np.asarray(v, float), np.asarray(n, float), np.asarray(f, int); n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); flip = (g * n[f].mean(1)).sum(1) < 0; f = f.copy(); f[flip] = f[flip][:, ::-1]      # always turned outwards
        self.v.append(v); self.n.append(n); self.f.append(f + self.k); self.m.append(np.full(len(v), m)); self.k += len(v)
    def done(self): return np.concatenate(self.v), np.concatenate(self.n), np.concatenate(self.f), np.concatenate(self.m)
    def quad(self, p, n, m): self.add(p, [n] * 4, [[0, 1, 2], [0, 2, 3]], m)
    def box(self, c, half, m, axes=np.eye(3), b=.002, skip=()):
        """A block with a narrow bevel: the light finds its edges."""
        c, half = np.asarray(c, float), np.asarray(half, float); v, n, f, at = [], [], [], {}
        for ax in range(3):
            for s in (-1, 1):
                for u in (-1, 1):
                    for w in (-1, 1):
                        sg = np.zeros(3); sg[ax] = s; sg[(ax + 1) % 3] = u; sg[(ax + 2) % 3] = w; q = sg * half; q[(ax + 1) % 3] -= u * b; q[(ax + 2) % 3] -= w * b; at[(ax, *sg)] = len(v); v.append(c + q @ axes); n.append(axes[ax] * s)
        I = lambda ax, s: at[(ax, *s)]
        for ax in range(3):
            for s in (-1, 1):
                if (ax, s) in skip: continue
                q = []
                for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1)): sg = [0, 0, 0]; sg[ax] = s; sg[(ax + 1) % 3] = u; sg[(ax + 2) % 3] = w; q.append(I(ax, sg))
                f += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
            a1, a2 = (ax + 1) % 3, (ax + 2) % 3                # the four edges that run along this axis
            for u in (-1, 1):
                for w in (-1, 1):
                    q = []
                    for face, s in ((a1, -1), (a1, 1), (a2, 1), (a2, -1)): sg = [0, 0, 0]; sg[ax] = s; sg[a1] = u; sg[a2] = w; q.append(I(face, sg))
                    f += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
        for s in np.ndindex(2, 2, 2): sg = [2 * x - 1 for x in s]; f.append([I(0, sg), I(1, sg), I(2, sg)])
        self.add(v, n, f, m)
    def steps(self, slabs, cut=7):
        """Square blocks on top of each other as one skin, from the top down: (top, bottom, half, material, bevel). Every face gets points along it, so that the light in the corners is caught."""
        rows = []; row = lambda y, h, ny, nr, m: rows.append((y, h, ny, nr, m)); joins = []
        def strip(a, b): row(*a); row(*b); joins.append((len(rows) - 2, len(rows) - 1))
        for i, (top, low, h, m, b) in enumerate(slabs):
            before = slabs[i - 1][2] if i else 0.; after = slabs[i + 1][2] if i + 1 < len(slabs) else h + 1
            up, down = before < h, after < h; bt, bl = (b if up else 0.), (b if down else 0.)
            if up:
                inner = [before + (h - b - before) * x for x in ((0, 1) if i else (0, .3, .55, .8, 1))]
                for p, q in zip(inner, inner[1:]): strip((top, p, 1, 0, m), (top, q, 1, 0, m))
                strip((top, h - b, 1, 0, m), (top - b, h, 0, 1, m))
            strip((top - bt, h, 0, 1, m), (low + bl, h, 0, 1, m))
            if down: strip((low + bl, h, 0, 1, m), (low, h - b, -1, 0, m)); strip((low, h - b, -1, 0, m), (low, after, -1, 0, m))
        for i, j in joins:
            v, n, f = [], [], []
            for y, h, ny, nr, m in (rows[i], rows[j]):
                c = min(.0030, h * .5)
                for side in range(4):
                    d = np.array([(0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0)][side], float); s = np.array([(1, 0, 0), (0, 0, -1), (-1, 0, 0), (0, 0, 1)][side], float)
                    for u in np.linspace(-1, 1, cut + 1): v.append(d * h + s * u * (h - c) + [0, y, 0]); n.append(d * nr + np.array([0, ny, 0]))
            k = 4 * (cut + 1); f = [t for a in range(k) for t in ([a, (a + 1) % k, k + a], [(a + 1) % k, k + (a + 1) % k, k + a])]; self.add(v, n, f, rows[i][4])
    def lathe(self, prof, c, seg, m, wide=None, turn=0., sharp=38, axis=(0, 1, 0)):
        """prof: (height, radius) from bottom to top. Corners sharper than 'sharp' degrees keep their edge. wide(angle, height, radius) may change the radius."""
        prof = np.array(prof, float); d = np.diff(prof, axis=0); nn = np.c_[-d[:, 1], d[:, 0]] * -1; nn = np.c_[d[:, 1] * -1, d[:, 0]]; nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)     # (up, out)
        rows = []                                                # (height, radius, normal) and which rows join
        joins = []
        for i in range(len(d)):
            a = nn[i] if i == 0 or nn[i] @ nn[i - 1] < math.cos(math.radians(sharp)) else nn[i] + nn[i - 1]; b = nn[i] if i == len(d) - 1 or nn[i] @ nn[i + 1] < math.cos(math.radians(sharp)) else nn[i] + nn[i + 1]
            if i and np.allclose(rows[-1][2] / np.linalg.norm(rows[-1][2]), a / np.linalg.norm(a)): start = len(rows) - 1
            else: rows.append((*prof[i], a)); start = len(rows) - 1
            rows.append((*prof[i + 1], b)); joins.append((start, len(rows) - 1))
        ang = np.linspace(0, 2 * math.pi, seg, endpoint=False) + turn; v, n, f = [], [], []
        for h, r, q in rows:
            for a in ang: rr = r if wide is None else wide(a, h, r); v.append((math.sin(a) * rr, h, math.cos(a) * rr)); n.append((math.sin(a) * q[1], q[0], math.cos(a) * q[1]))
        for a, b in joins:
            for k in range(seg): j = (k + 1) % seg; f += [[a * seg + k, a * seg + j, b * seg + j], [a * seg + k, b * seg + j, b * seg + k]]
        v = np.array(v); f = np.array(f); area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1); f = f[area > 1e-12]
        self.add(v + np.array([c[0], 0, c[1]]), n, f, m)
    def sheet(self, P, m, out):
        """A grid of points as a smooth surface; out: a point it turns its back to."""
        P = np.asarray(P, float); a, b = P.shape[:2]; du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1); n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9); s = np.sign(((P - np.asarray(out)) * n).sum(2, keepdims=True)); n = n * np.where(np.median(s) < 0, -1, 1)
        f = [[i * b + j, (i + 1) * b + j, (i + 1) * b + j + 1] for i in range(a - 1) for j in range(b - 1)] + [[i * b + j, (i + 1) * b + j + 1, i * b + j + 1] for i in range(a - 1) for j in range(b - 1)]; self.add(P.reshape(-1, 3), n.reshape(-1, 3), f, m)


# the crown, measured on the head: angle from the top as seen from the front, then radius and depth of its lower and of its upper edge
LOW = np.array([(0, .0530, .1235), (20, .0575, .1220), (30, .0635, .1195), (40, .0680, .1175), (50, .0745, .1140), (60, .0790, .1100), (70, .0855, .1050), (80, .0910, .0940), (90, .0945, .0730), (104, .0965, .0400)])
TOP = np.array([(0, .1010, .1195), (30, .1060, .1155), (50, .1100, .1070), (60, .1125, .0990), (70, .1135, .0870), (80, .1140, .0700), (90, .1140, .0500), (104, .1125, .0220)])


def edge(tab, a, out=0.):
    g = abs(math.degrees(a)); r, z = np.interp(g, tab[:, 0], tab[:, 1]) + out, np.interp(g, tab[:, 0], tab[:, 2]); return np.array([EYE[0] + r * math.sin(a), EYE[1] + r * math.cos(a), z])


def crown(M):
    A = np.radians(np.linspace(-104, 104, 41)); mid = np.array([EYE[0], EYE[1] - .02, .02]); L, T = np.array([edge(LOW, a) for a in A]), np.array([edge(TOP, a) for a in A])
    out = (L + T) / 2 - mid; out[:, 1] *= .35; out /= np.linalg.norm(out, axis=1, keepdims=True)       # which way the band looks
    band = lambda t, o: L * (1 - t) + T * t + out * o
    M.sheet(np.stack([band(.02, .0005), band(.98, .0005)], 1), DARK, mid)                                      # the windows: one dark ribbon behind the frames
    M.sheet(np.stack([band(-.45, -.0220), band(-.06, .0000), band(-.02, .0050), band(.13, .0052), band(.17, .0008)], 1), COPPER, mid)     # sill
    M.sheet(np.stack([band(.80, .0008), band(.84, .0058), band(.93, .0085), band(1.03, .0088), band(1.10, .0050), band(1.11, -.0040), band(1.02, -.0140), band(.80, -.0300)], 1), COPPER, mid)     # the thick upper rim, over the edge and back to the hair
    n = 17
    for k in range(n):                                             # frames between the windows
        a = math.radians(-92 + 184 * k / (n - 1)); i = np.interp(a, A, np.arange(len(A))); at = lambda Q: np.array([np.interp(i, np.arange(len(A)), Q[:, c]) for c in range(3)]); l, t, o = at(L), at(T), at(out); o /= np.linalg.norm(o); u = t - l; w = np.cross(o, u); w /= np.linalg.norm(w); h = .0036
        p, q = l + u * .1, l + u * .86; f = .0046; M.quad([p - w * h + o * f, p + w * h + o * f, q + w * h * 1.25 + o * f, q - w * h * 1.25 + o * f], o, COPPER)
        for s in (-1, 1): M.quad([p + s * w * h + o * f, p + s * w * h * 1.1, q + s * w * h * 1.35, q + s * w * h * 1.25 + o * f], s * w, COPPER)
    lean = math.radians(27)                                        # the seven rays, a half sun that leans back a little
    for k in range(-3, 4):
        a = math.radians(30 * k); d = np.array([math.sin(a), math.cos(a) * math.cos(lean), -math.cos(a) * math.sin(lean)]); s = np.array([math.cos(a), -math.sin(a) * math.cos(lean), math.sin(a) * math.sin(lean)]); up = np.cross(s, d); up *= np.sign(up[2]) or 1
        o = edge(TOP, math.atan2(math.sin(a), math.cos(a) * math.cos(lean)), -.004) + np.array([0, 0, -.004]); ln, w0, t0, w1, t1 = .150, .0190, .0095, .0026, .0016; c = [(w0, 0), (0, t0), (-w0, 0), (0, -t0)]; e = [(w1, 0), (0, t1), (-w1, 0), (0, -t1)]; tip = o + d * (ln + .004)
        for i in range(4):
            j = (i + 1) % 4; p = [o + s * c[i][0] + up * c[i][1], o + s * c[j][0] + up * c[j][1], o + d * ln + s * e[j][0] + up * e[j][1], o + d * ln + s * e[i][0] + up * e[i][1]]; g = np.cross(p[1] - p[0], p[3] - p[0]); g *= np.sign(g @ (p[0] + p[1] - 2 * o)); M.add([*p, tip], [g] * 5, [[0, 1, 2], [0, 2, 3], [3, 2, 4]], COPPER)


def torch(M):
    c = (-.2950, .1060); seg = 22
    M.lathe([(.5945, .0005), (.5965, .0062), (.6040, .0115), (.6160, .0150), (.6240, .0166), (.6262, .0220), (.6330, .0236), (.6400, .0220), (.6425, .0186), (.6480, .0184), (.6500, .0205), (.6545, .0205), (.6565, .0186), (.7000, .0200), (.7350, .0212), (.7480, .0225), (.7510, .0262), (.7580, .0262), (.7610, .0232), (.7720, .0245), (.7820, .0300), (.7885, .0400), (.7930, .0560)], c, seg, COPPER)
    M.lathe([(.7930, .0560), (.7950, .0668), (.7985, .0692), (.8035, .0692), (.8065, .0672), (.8085, .0630), (.8250, .0612), (.8270, .0655), (.8325, .0660), (.8345, .0640), (.8347, .0575), (.8150, .0555), (.8130, .0300), (.8150, .0262), (.8330, .0232), (.8370, .0262), (.8425, .0268), (.8450, .0240), (.8470, .0205)], c, seg + 4, COPPER)
    for k in range(20):                                             # openings in the parapet, and knobs on its rail
        a = 2 * math.pi * k / 20; o = np.array([math.sin(a), 0, math.cos(a)]); w = np.array([math.cos(a), 0, -math.sin(a)]); m = np.array([c[0], 0, c[1]]); r = .0634; M.quad([m + o * r - w * .0052 + [0, .8105, 0], m + o * r + w * .0052 + [0, .8105, 0], m + o * (r - .0012) + w * .0052 + [0, .8225, 0], m + o * (r - .0012) - w * .0052 + [0, .8225, 0]], o, DARK)
        q = m + o * .0618 + [0, .8350, 0]; M.add([q + w * .0046, q - w * .0046, q + o * .0046, q - o * .0046, q + [0, .0072, 0]], [w, -w, o, -o, [0, 1, 0]], [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4]], COPPER)
    v, n, f = flame(c); M.add(v, n, f, GOLD)


def flame(c, count=1500):
    """One gilded flame: a body that swells over the cup and splits into tongues that twist round each other."""
    h = .0011; lo = np.array([-.070, .835, -.070]); size = (128, 142, 128); x, y, z = (np.arange(size[k]) * h + lo[k] for k in range(3)); P = [x[:, None, None], y[None, :, None], z[None, None, :]]; A = None; y0 = .8440
    def tongue(turn, out, high, thick, twist, bend):
        d = 9.; pts = []
        for i in range(15):
            s = i / 14; a = math.radians(turn + twist * s); r = out * math.sin(math.pi * min(1, .16 + .84 * s) ** .9) ** .8 if out else 0; r = r * (1 - .25 * s) + (.0115 * s ** 2.2 if out else 0); pts.append((r * math.sin(a) + bend * s * s, y0 + high * s, r * math.cos(a), thick * np.interp(s, [0, .10, .28, .45, .65, .85, 1], [.72, .92, 1, .88, .56, .24, .05])))
        for p, q in zip(pts[:-1], pts[1:]): d = np.minimum(d, capsule(P, p[:3], q[:3], p[3], q[3]))
        return d
    A = tongue(0, 0, .120, .0245, 0, .013)
    for turn, out, high, thick, twist, bend in ((12, .0250, .084, .0160, 60, .003), (84, .0250, .066, .0150, 60, .005), (157, .0250, .092, .0160, 65, .003), (229, .0250, .062, .0145, 60, -.001), (300, .0255, .076, .0155, 60, -.003)): A = smin(A, tongue(turn, out, high, thick, twist, bend), .0036)
    g = vdb.FloatGrid(background=.05); g.transform = vdb.createLinearTransform(voxelSize=h); g.copyFromArray(np.clip(soft(A.astype(np.float32), 1), -.05, .05), ijk=(0, 0, 0)); p, t, q = g.convertToPolygons(isovalue=0., adaptivity=0.); t = np.concatenate([t, q[:, [0, 1, 2]], q[:, [0, 2, 3]]]).astype(int); p = np.asarray(p, float) + lo
    p, t = largest(p, t); n = normals(p, t); v, f = reduce(p, t, count); n = lookup(p, t, n, v); return v + np.array([c[0], 0, c[1]]), n, f


def letters(M, text, x, y, h, wide=None):
    """Capitals of plain strokes, cut into the tablet. x, y: middle of the line on the tablet; h: height; wide: longest the line may get."""
    s = .17; arc = lambda cx, cy, rx, ry, a, b, k=6: [(cx + rx * math.cos(math.radians(a + (b - a) * i / k)), cy + ry * math.sin(math.radians(a + (b - a) * i / k))) for i in range(k + 1)]
    F = {"I": (.10, [[(.05, 0), (.05, 1)]]), "V": (.70, [[(0, 1), (.35, 0), (.70, 1)]]), "X": (.66, [[(0, 0), (.66, 1)], [(0, 1), (.66, 0)]]), "L": (.48, [[(.05, 1), (.05, .07), (.50, .07)]]), "M": (.82, [[(.05, 0), (.07, 1), (.41, .18), (.75, 1), (.77, 0)]]), "Y": (.68, [[(0, 1), (.34, .46), (.34, 0)], [(.68, 1), (.34, .46)]]),
         "J": (.44, [[(.39, 1), (.39, .30), *arc(.20, .27, .19, .20, 0, -175, 5)]]), "U": (.62, [[(.05, 1), (.05, .34), *arc(.31, .32, .26, .25, 180, 360, 6), (.57, 1)]]), "D": (.62, [[(.05, .07), (.05, .93), (.24, .93), *arc(.26, .5, .31, .43, 80, -80, 6), (.24, .07), (.05, .07)]]), "C": (.62, [arc(.35, .5, .30, .43, 48, 312, 8)])}
    total = sum(F[q][0] for q in text) + .26 * (len(text) - 1); k = h if not wide else min(h, wide / total); at = x - total * k / 2; o = TAB_C + TAB_N * .0011
    for q in text:
        w, strokes = F[q]
        for line in strokes:
            line = np.array(line); v = []
            for i, p in enumerate(line):
                d1 = line[i] - line[i - 1] if i else line[1] - line[0]; d2 = line[i + 1] - line[i] if i < len(line) - 1 else d1; d1, d2 = d1 / np.hypot(*d1), d2 / np.hypot(*d2); n1, n2 = np.array([-d1[1], d1[0]]), np.array([-d2[1], d2[0]]); g = n1 + n2; g = g / max(.55, np.hypot(*g)); g /= max(.45, np.hypot(*g) * (g @ n1) / max(1e-6, np.hypot(*g)))
                for sgn in (-1, 1): e = p + g * sgn * s / 2 * min(1.4, h / k); v.append(o + TAB_U * (at + e[0] * k) + TAB_V * (y + (e[1] - .5) * h))
            M.add(v, [TAB_N] * len(v), [f for i in range(len(line) - 1) for f in ([2 * i, 2 * i + 1, 2 * i + 3], [2 * i, 2 * i + 3, 2 * i + 2])], STAMP)
        at += (w + .26) * k


def tablet(M):
    M.box(TAB_C - TAB_N * TAB_T / 2, (TAB_W, TAB_H, TAB_T / 2), COPPER, np.array([TAB_U, TAB_V, TAB_N]), .0028)
    letters(M, "JULY", 0, .1150, .0240); letters(M, "IV", 0, .0830, .0240); letters(M, "MDCCLXXVI", 0, .0525, .0210, .138)


PX = 1 / 365.17; ROW = lambda q: (384 - q) * PX          # measured on the drawing, in its pixels
STEPS = [(578.0, 591.5, 80, .0035), (591.5, 601.0, 84, .0025), (601.0, 612.0, 88, .0025), (612.0, 617.0, 93, .0018), (617.0, 627.0, 98, .0030), (627.0, 632.0, 92, .0018), (632.0, 642.5, 88, .0022),
         (642.5, 680.5, 73, .0), (680.5, 690.0, 90, .0022), (690.0, 699.5, 96, .0025), (699.5, 713.5, 109, .0032), (713.5, 731.5, 127, .0038)]          # top, bottom, half the width, bevel


def pedestal(M):
    M.steps([(ROW(a), ROW(b), h * PX, PLATE if i == 0 else BLOCKS + i, bevel) for i, (a, b, h, bevel) in enumerate(STEPS)], cut=5)
    lo, hi = ROW(680.5), ROW(642.5)
    for sx in (-1, 1):
        for sz in (-1, 1): M.box((sx * 80.5 * PX, (lo + hi) / 2, sz * 80.5 * PX), (7.5 * PX, (hi - lo) / 2, 7.5 * PX), STONE, b=.0018)
    H_ = hi - lo; prof = [(lo, 6.6 * PX), (lo + .07 * H_, 6.6 * PX), (lo + .11 * H_, 5.0 * PX), (lo + .45 * H_, 4.9 * PX), (lo + .84 * H_, 4.3 * PX), (lo + .87 * H_, 5.2 * PX), (lo + .93 * H_, 6.6 * PX), (hi, 6.7 * PX)]
    for u in (-51, -17, 17, 51):
        for c in ((u, 81.5), (-81.5, u), (81.5, u)): M.lathe(prof, (c[0] * PX, c[1] * PX), 10, STONE)


def parts():
    M = Mesh(); crown(M); torch(M); tablet(M); pedestal(M); v, n, f, m = M.done(); print("parts", len(v), "points", len(f), "faces", v.min(0).round(3), v.max(0).round(3)); np.savez(RAW / "parts.npz", v=v, n=n, f=f, m=m); return v, n, f, m


# ---------------------------------------------------------------- web size, and the light baked in

SIZE, MOVE = 1.1103, .0167                       # to the size and the height of the other pieces
POSE = [.0873, .2793, 0.]                        # how she stands on the page; from there she turns about -10 to 42 degrees and nods -6 to 16
UNIT = lambda v: np.array(v, float) / np.linalg.norm(v)
KEY, KEY_U, LEFT, RIGHT = UNIT((-3.1, 4.9, 5.4)), UNIT((5.4, 0, 3.1)), UNIT((-7, 2.5, -6.2)), UNIT((7, -1.5, -6.2))      # the lamps of stage-city.js


def mats():
    """colour, rough | second colour, metal | third colour, how much | surface and its size, bump | tones, roughness of the third | middle, mix | ... | uneven | turn"""
    def m(c1, rough, c2, metal, c3, much, surface="noise", su=1., sv=1., bump=0., tone=0., rv=0., rmask=None, way=0, mid=(0, 0, 0), coat=0., emit=0., uneven=0.):
        return [*c1, rough, *c2, metal, *c3, much, surface, su, sv, bump, tone, rv, rough if rmask is None else rmask, way, *[float(x) for x in mid], 0, coat, 0, emit, 0, 0, 0, 0, uneven, 0, 0, 0, 1]
    green, deep, run = (.2450, .5150, .3950), (.0170, .0700, .0470), (.0230, .0640, .0420); stone, joint = (.6050, .4900, .3850), (.2300, .1850, .1380)
    out = [m(green, .62, deep, 0, run, .66, "patina", 2.65, 2.05, .42, .30, .14, .70, 7, uneven=.30), m((.1900, .4200, .3200), .66, deep, 0, run, .80, "patina", 2.65, 2.05, .50, .34, .14, .70, 7, uneven=.34),
           m(stone, .80, joint, 0, joint, .30, "grain", 3.1, 3.1, .30, .16, 0, .92, 0, uneven=.14),
           m((1., .4700, .0420), .20, (1., .7000, .2000), 1, (1., .4423, .0231), 0, "cast", 5.5, 5.5, .60, .08, .08, .20, 7, emit=.10), m((.0120, .0230, .0200), .34, (.0120, .0230, .0200), 0, (.0120, .0230, .0200), 0, way=0), m((.0330, .1050, .0760), .78, (.0330, .1050, .0760), 0, (.0330, .1050, .0760), 0)]
    for i, (a, b, h, _) in enumerate(STEPS):                      # every step is one course of cut stone, its joints somewhere else than those of the next
        if not i: continue
        tall, low = (ROW(a) - ROW(b)) * SIZE, ROW(b) * SIZE + MOVE; n = 2 if i == 7 else 1; one = tall / n; long = np.clip(one * 3.1, .085, .150); shift = [(i * .6180339) % 1., (i * .4142135 + .37) % 1.]
        warm = 1 + .05 * math.sin(i * 2.4); shade = .74 if i == 7 else 1.
        out.append(m(tuple(x * warm * shade for x in stone), .82, joint, 0, joint, .62, "ashlar", 1 / (4 * long), .25 / one, .30, .15, 0, .95, 0, mid=(shift[0] * 4 * long, low - (i % 4) * one, shift[1] * 4 * long), uneven=.16))
    return out


def turned(rx, ry, rz=0.):
    a, b, c, d, e, f = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz); return np.array([[c * e, -c * f, d], [a * f + b * e * d, a * e - b * f * d, -b * c], [b * f - a * e * d, b * e + a * f * d, a * c]])


def finish(faces=int(os.environ.get("LIBERTY_FACES", 7000))):
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
    from mathutils import Vector
    d = np.load(RAW / "figure.npz"); fv, ff = face(d["v"].astype(float), d["f"].astype(int)); fn = normals(fv, ff, 1); d = np.load(RAW / "parts.npz"); pv, pn, pf, pm = (d[k] for k in ("v", "n", "f", "m"))
    fine = BVHTree.FromPolygons(np.concatenate([fv, pv]).tolist(), np.concatenate([ff, pf + len(fv)]).tolist()); hit = lambda o, q, far=9.: fine.ray_cast(Vector(o), Vector(q), far)[0] is not None
    # what a visitor can never see goes first, so that the points are spent where somebody looks
    looks = [turned(math.radians(x), math.radians(y)).T @ np.array([0, 0, 1.]) for y in range(-16, 49, 8) for x in (-9, 2, 12, 20)]
    def seen(v, n, f, m_front=-.05):
        c = v[f].mean(1); g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12); ok = np.zeros(len(f), bool); pts = [c + g * .0025] + [v[f[:, k]] * .72 + c * .28 + g * .0025 for k in range(3)]
        for q in looks:
            todo = np.nonzero(~ok & (g @ q > m_front))[0]
            for p in pts:
                todo = todo[~ok[todo]]
                for i in todo.tolist(): ok[i] = not hit(p[i], q)
        touch = np.zeros(len(v), bool); touch[f[ok]] = True; return ok | touch[f].all(1)
    spots = [((-.008, .455, .125), .105, 2.0), ((-.285, .705, .110), .060, 1.35)] + [((x, y, .142), .021, 1.9) for x, y in EYES] + [((MOUTH[0], MOUTH[1] - .001, .156), .022, 1.7)]; v, f = reduce(lens(fv, spots), ff, faces); v = lens(v, spots, back=True)
    n = lookup(fv, ff, fn, v); g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); back = (g * n[f].mean(1)).sum(1) < 0; f[back] = f[back][:, ::-1]; print("reduced", len(v), "points")
    ok = seen(v, n, f); f = f[ok]; okp = seen(pv, pn, pf); print("seen: figure", ok.sum(), "of", len(ok), "faces, parts", okp.sum(), "of", len(okp))
    V, N, F, M = np.concatenate([v, pv]), np.concatenate([n, pn]), np.concatenate([f, pf[okp] + len(v)]), np.concatenate([np.full(len(v), COPPER), pm]).astype(int); use = np.unique(F); at = np.zeros(len(V), int); at[use] = np.arange(len(use)); V, N, F, M = V[use], N[use], at[F], M[use]
    # light: how much of the sky each point sees, and of the three lamps, a little averaged over how she turns
    k = 72; i = np.arange(k) + .5; r = np.sqrt(i / k); a = math.pi * (1 + 5 ** .5) * i; hemi = np.c_[r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)]
    def rect(c, u, h, nn):
        w = np.cross(c, u); s = (np.arange(nn) + .5) / nn * 2 - 1; return [UNIT(c + u * h[0] * x + w * h[1] * y) for x in s for y in s]
    poses = [turned(POSE[0] + math.radians(dx), POSE[1] + math.radians(dy)).T for dx, dy in ((0, 0), (0, -14), (0, 14), (5, 7), (-5, -7))]
    lamps = [[R @ q for j, R in enumerate(poses) for q in rect(L, U, h, 4 if j == 0 else 2)] for L, U, h in ((KEY, KEY_U, (.30, .23)), (LEFT, UNIT(np.cross(LEFT, (0, 0, 1.))), (1.1, .16)), (RIGHT, UNIT(np.cross(RIGHT, (0, 0, 1.))), (1.1, .16)))]
    light = np.zeros((len(V), 4)); O = V + N * .0045
    for i, (o, nn) in enumerate(zip(O, N)):
        t = UNIT(np.cross(nn, (0, 1, 0) if abs(nn[1]) < .9 else (1, 0, 0))); b = np.cross(nn, t); light[i, 0] = np.mean([not hit(o, h[0] * t + h[1] * b + h[2] * nn) for h in hemi])
        for j, L in enumerate(lamps): light[i, j + 1] = np.mean([not hit(o, q) for q in L])
    # weather: copper goes dark where the folds go in and stays light on the ridges
    dent = hollow(fv, ff, fn); own = np.zeros(len(V)); fig = use < len(v); at = nearest(fv, V[fig]); own[fig] = dent[at]; T = KDTree(len(fv)); [T.insert(p, i) for i, p in enumerate(fv.tolist())]; T.balance(); wash = np.zeros(len(at))
    for up, share in ((.012, .55), (.024, .42), (.038, .30), (.054, .20), (.072, .12)):          # and rain carries it down from there
        for j, p in enumerate((V[fig] + [0, up, 0]).tolist()): q, i, far = T.find(p); wash[j] += share * max(0, dent[i]) if far < .010 else 0
    own[fig] += np.clip(wash, 0, .30)
    near = light.copy(); w = np.ones(len(V))                      # one soft pass along the surface: no speckles
    for a, b in ((0, 1), (1, 2), (2, 0)):
        for p, q in ((a, b), (b, a)): np.add.at(near, F[:, p], light[F[:, q]] * .35); np.add.at(w, F[:, p], .35)
    light = near / w[:, None]; ao = light[:, 0]; print("weather", np.percentile(own[fig], [1, 10, 25, 50, 75, 90, 99]).round(3))
    rock = (M == STONE) | (M > BLOCKS); tint = np.where((M == COPPER) | (M == PLATE), np.clip(.06 + (.70 - ao) * .40 + own * 1.25, 0, .70), np.where(rock, np.clip((.55 - ao) * .45, 0, .22), np.where(M == GOLD, sm(.90, .955, V[:, 1]), 0)))
    ao = np.where(rock, np.maximum(ao, .07), ao)
    P = V * SIZE + [0, MOVE, 0]; np.savez_compressed(HERE / "liberty.npz", p=P.astype(np.float32), n=N.astype(np.float32), f=F.astype(np.int32), mi=M.astype(np.uint8), ti=tint.astype(np.float32), ao=ao.astype(np.float32), k=light[:, 1].astype(np.float32), a=light[:, 2].astype(np.float32), b=light[:, 3].astype(np.float32), meta=json.dumps(dict(name="liberty", pose=POSE, mats=mats())))
    print("finished", len(P), "points", len(F), "faces", P.min(0).round(3), P.max(0).round(3), "light on average", light.mean(0).round(2))


if __name__ == "__main__":
    do = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "figure" in do: figure()
    if "parts" in do: parts()
    if "finish" in do: finish()
