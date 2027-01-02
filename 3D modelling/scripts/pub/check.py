"""What in the house touches nothing, and what stands inside something else. The eye misses both.
    Blender -b <light.blend> --python check.py          a minute; the film version has too many faces for this, and the same things in the same places
Prints one line for every pair that is not in known.txt, the list of those that were looked at and are right: a bulb in its globe, coal in the fire, a beam in the wall. "--keep" writes the present list there."""
import bpy, os, re, sys
import numpy as np
from collections import defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree
KNOWN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "known.txt"); NEAR, DEEP = .014, .018
HOUSE = re.compile(r"wall|floor|ceiling|ground|vault|plaster|earth|street|pavement|roof|house|lintel|arch|under the|neighbour|viaduct|kerb|crane|stay")   # one stands in these, or they are far away
dg = bpy.context.evaluated_depsgraph_get(); shape = {}; G = []; plain = lambda n: re.sub(r"\.\d+$", "", n)
for i in dg.object_instances:
    o = i.object
    if o.type not in ("MESH", "FONT", "CURVE") or not i.show_self: continue
    if o.data.name not in shape:
        me = o.to_mesh(); shape[o.data.name] = None
        if me is None or not len(me.polygons): continue
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); shape[o.data.name] = (v.reshape(-1, 3).copy(), t.reshape(-1, 3).copy()); o.to_mesh_clear()
    if shape[o.data.name] is None: continue
    v, t = shape[o.data.name]; M = np.array(i.matrix_world); G.append((i.parent.name if i.is_instance and i.parent else o.name, v @ M[:3, :3].T + M[:3, 3], t))
found = {}


def loose():
    """Things that hang together are one lump. The biggest lump is the house; what is in another one floats."""
    names = list(dict.fromkeys(g[0] for g in G)); at = {n: k for k, n in enumerate(names)}; pts = [[] for _ in names]; V, F, own, base = [], [], [], 0
    for n, v, t in G:
        k = at[n]; V.append(v); F.append(t + base); own.append(np.full(len(t), k)); base += len(v); q = np.concatenate([v] + ([v[t].mean(1)] if len(t) < 3000 else [])); pts[k].append(q[np.random.default_rng(k).choice(len(q), min(len(q), 900), replace=False)])
    own = np.concatenate(own); B = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist()); up = list(range(len(names)))
    def root(i):
        while up[i] != i: up[i] = up[up[i]]; i = up[i]
        return i
    for k, q in enumerate(pts):
        done = {k}
        for p in np.concatenate(q):
            for *_, f, _ in B.find_nearest_range(Vector(p), NEAR):
                if int(own[f]) not in done: done.add(int(own[f])); up[root(int(own[f]))] = root(k)
    lumps = defaultdict(list); [lumps[root(i)].append(i) for i in range(len(names))]; house = max(lumps.values(), key=len); print(f"CHECK {len(house)} of {len(names)} things hold on to the house")
    for c in lumps.values():
        m = np.concatenate([np.concatenate(pts[i]) for i in c]).mean(0)
        if c is not house and -.6 < m[1] < 14.6 and -.5 < m[0] < 11.6: found.setdefault(plain(names[c[0]]) + " touches nothing", (0, m))


def inside():
    """A corner of one thing is inside another when a line drawn from it in any direction leaves the other an odd number of times."""
    lo, hi = np.array([g[1].min(0) for g in G]), np.array([g[1].max(0) for g in G]); D = [Vector(d).normalized() for d in ((.31, .52, .79), (-.63, .21, .74), (.11, -.83, .54))]; trees = {}
    some = {}
    def skin(a):
        """The corners of a thing and points all over it: a flat picture has corners only at its edges, and a beam can cross it in the middle."""
        if a not in some:
            _, v, t = G[a]; p = v[t]; w = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1); r = np.random.default_rng(a); n = 700
            if w.sum() > 0: f = r.choice(len(t), n, p=w / w.sum()); u = np.sqrt(r.random((n, 1))); z = r.random((n, 1)); some[a] = np.concatenate([v[:: max(1, len(v) // 1500)], p[f, 0] * (1 - u) + p[f, 1] * u * (1 - z) + p[f, 2] * u * z])
            else: some[a] = v
        return some[a]
    def within(B, p):
        for d in D:
            n, q = 0, Vector(p)
            for _ in range(60):
                h = B.ray_cast(q, d)
                if h[0] is None: break
                n += 1; q = h[0] + d * 1e-5
            if n % 2 == 0: return False
        return True
    for a, (na, v, _) in enumerate(G):
        for b in np.nonzero(np.all(lo < hi[a] - DEEP, 1) & np.all(hi > lo[a] + DEEP, 1))[0]:
            nb, w, t = G[b]
            if na == nb or len(t) < 8 or HOUSE.search(nb) or HOUSE.search(na): continue
            q = skin(a); q = q[np.all(q > lo[b] + .004, 1) & np.all(q < hi[b] - .004, 1)]
            if not len(q): continue
            if b not in trees: trees[b] = BVHTree.FromPolygons(w.tolist(), t.tolist())
            q = q[:: max(1, len(q) // 90)]; deep = [(trees[b].find_nearest(Vector(p))[3], p) for p in q if within(trees[b], p)]; top = max(deep, key=lambda x: x[0], default=(0, 0)); k = f"{plain(na)} in {plain(nb)}"
            if top[0] > DEEP and top[0] > found.get(k, (0, 0))[0]: found[k] = top


loose(); inside(); known = set(open(KNOWN).read().splitlines()) if os.path.exists(KNOWN) else set(); known |= {" in ".join(k.split(" in ")[::-1]) for k in known if " in " in k}      # which of the two is told to be in the other is chance
if "--keep" in sys.argv: open(KNOWN, "w").write("\n".join(sorted(found)) + "\n"); print(f"CHECK kept {len(found)}")
else:
    new = {k: v for k, v in found.items() if k not in known}; [print(f"CHECK {k}" + (f", {d * 1000:.0f} mm" if d else ""), "at", np.round(p, 2)) for k, (d, p) in sorted(new.items(), key=lambda x: -x[1][0])]; print(f"CHECK {len(new)} to look at, {len(found) - len(new)} known")
