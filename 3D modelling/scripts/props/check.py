# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Is a model put together properly? Every object is one part, and every part is looked at on its own and next to its neighbours.

    Blender -b thing.blend --python check.py -- [collection] [--most 500000]     one line for each fault; ends with 0 when there is none
    Blender -b --factory-startup --python check.py -- test                       breaks a good stool in every way it knows, and has to notice

What it looks for: holes, faces that lie on nothing, parts turned inside out, a part made of several loose pieces, more or less than one material on a part,
names nobody gave, parts nobody can see because they are buried in another one, parts that float, and straps, rods and hoses whose end leads nowhere.

On purpose? Say so on the object: o["ok"] = "open" (a sheet of paper), "pieces" (a handful of nails), "floats" (a flame), "end" (a handle, an aerial). Several with a space between.
A bent strap or hose tells where its ends are: o["ends"] = [x, y, z, x, y, z], in its own coordinates. parts.rod() does it by itself.
"""
import re, sys
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

NOBODY = re.compile(r"^(Cube|Cylinder|Sphere|Icosphere|Cone|Torus|Plane|Circle|Grid|Suzanne|Mesh|Object|BezierCurve|NurbsPath|part)(\.\d+)?$", re.I)
AROUND = [Vector(d).normalized() for d in ((1, .13, .07), (-.11, 1, .17), (.09, -.15, 1))]


class Part:
    def __init__(self, o, deps):
        self.o, self.name = o, o.name; self.ok = set(str(o.get("ok", "")).split()); e = o.evaluated_get(deps); me = e.to_mesh(); self.bm = bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
        self.used = {p.material_index for p in me.polygons}; self.stuff = [m for m in o.data.materials if m]; e.to_mesh_clear()
        if o.matrix_world.determinant() < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)          # a mirrored object: Blender turns its faces round as well
        bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); self.v = np.array([v.co for v in bm.verts]).reshape(-1, 3); self.tris = sum(len(f.verts) - 2 for f in bm.faces)
        self.tree = BVHTree.FromBMesh(bm); self.low, self.high = (self.v.min(0), self.v.max(0)) if len(self.v) else (np.zeros(3), np.zeros(3)); self.size = float(np.linalg.norm(self.high - self.low))

    def pieces(self):
        seen, out = set(), []
        for v in self.bm.verts:
            if v.index in seen: continue
            todo, one = [v], []; seen.add(v.index)
            while todo:
                a = todo.pop(); one.append(a)
                for e in a.link_edges:
                    b = e.other_vert(a)
                    if b.index not in seen: seen.add(b.index); todo.append(b)
            out.append(one)
        return out

    def inside(self, p):
        """Is the point inside? Three rays have a vote, so one that slips along an edge does not decide."""
        votes = 0
        for d in AROUND:
            n, at = 0, Vector(p)
            for _ in range(200):
                hit = self.tree.ray_cast(at, d)
                if hit[0] is None: break
                n += 1; at = hit[0] + d * max(1e-6, self.size * 1e-6)
            votes += n % 2
        return votes >= 2

    def near(self, p, gap):
        return self.tree.find_nearest(Vector(p), gap)[0] is not None or self.inside(p)

    def tips(self):
        """The ends of it: the ones it was given, or the two far ends of a long straight thing. [] when it is not long."""
        if "ends" in self.o: e = np.array(self.o["ends"], float).reshape(-1, 3); return [self.o.matrix_world @ Vector(p) for p in e]
        c = self.v.mean(0); w, d = np.linalg.eigh(np.cov((self.v - c).T)); t = (self.v - c) @ d; wide = np.ptp(t, axis=0)
        if wide[2] < 5 * max(wide[1], 1e-9): return []
        return [Vector(self.v[np.abs(t[:, 2] - x) < .03 * wide[2]].mean(0)) for x in (t[:, 2].min(), t[:, 2].max())]


def clear(m):
    """Can one look through it?"""
    b = m.node_tree and next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None); return bool(b and (b.inputs["Transmission Weight"].default_value > .1 or b.inputs["Alpha"].default_value < .95 or b.inputs["Alpha"].is_linked))


def boxes(a, b, gap): return bool(np.all(a.low - gap <= b.high) and np.all(b.low - gap <= a.high))


def touch(a, b, gap):
    """Where two parts meet, or None: they cut into each other, one sits inside the other, or there is no more than a hair between them."""
    if not boxes(a, b, gap): return None
    hit = a.tree.overlap(b.tree)
    if hit: return Vector(np.mean([a.bm.faces[i].calc_center_median() for i, _ in hit[:4000]], axis=0))
    small, big = (a, b) if a.size < b.size else (b, a)
    if big.inside(small.v[0]): return Vector(small.v.mean(0))
    for p in small.v[::max(1, len(small.v) // 4000)]:
        q = big.tree.find_nearest(Vector(p), gap)
        if q[0] is not None: return q[0]
    return None


def meetings(objects):
    """[(part, part, where they meet)] and the parts themselves."""
    deps = bpy.context.evaluated_depsgraph_get(); P = [Part(o, deps) for o in objects if o.type in ("MESH", "CURVE", "SURFACE", "FONT") and not o.hide_render]; P = [p for p in P if len(p.v)]
    if not P: return [], [], 0
    whole = float(np.linalg.norm(np.max([p.high for p in P], 0) - np.min([p.low for p in P], 0))); gap = whole * .0015
    return P, [(i, j, w) for i in range(len(P)) for j in range(i) if (w := touch(P[i], P[j], gap)) is not None], gap


def check(objects, most=0):
    """[(part, fault)]"""
    P, met, gap = meetings(objects); bad = []; say = lambda p, t: bad.append((p.name, t))
    if not P: return [("the model", "nothing to look at")]
    for p in P:
        edge = sum(e.is_boundary for e in p.bm.edges); odd = sum(not e.is_manifold and not e.is_boundary for e in p.bm.edges); bits = p.pieces(); flat = sum(f.calc_area() < (p.size * 1e-7) ** 2 for f in p.bm.faces)
        if edge and "open" not in p.ok: say(p, f"a hole: {edge} open edges")
        if odd: say(p, f"{odd} edges where three faces meet, or none")
        if flat: say(p, f"{flat} faces without any area")
        if not edge and not odd and p.bm.calc_volume(signed=True) < 0: say(p, "inside out")
        if len(bits) > 1 and "pieces" not in p.ok: say(p, f"{len(bits)} loose pieces in one part, the smallest of {min(map(len, bits))} points")
        if len(p.used) != 1 or not p.stuff: say(p, f"{len(p.used) if p.stuff else 0} materials, one is right")
        if NOBODY.match(p.name): say(p, "a name nobody gave it")
        for q in P:
            if q is not p and np.all(q.low <= p.low) and np.all(p.high <= q.high) and not p.tree.overlap(q.tree) and all(q.inside(v) for v in p.v[::max(1, len(p.v) // 24)]) and not any(map(clear, q.stuff)): say(p, f"nobody can see it, it is buried in {q.name}"); break
    floor = min(p.low[2] for p in P); near = {i: set() for i in range(len(P))}
    for i, j, _ in met: near[i].add(j); near[j].add(i)
    held = {i for i, p in enumerate(P) if p.low[2] <= floor + 3 * gap or "floats" in p.ok}; todo = list(held)
    while todo:
        for j in near[todo.pop()] - held: held.add(j); todo.append(j)
    for i, p in enumerate(P):
        if i not in held: say(p, "floats: nothing that stands on the ground holds it")
        elif "end" not in p.ok:
            for k, t in enumerate(p.tips(), 1):
                last = [v for v in p.v if (Vector(v) - t).length < .20 * p.size]; last = last[::max(1, len(last) // 400)] + [t]        # the last bit of it, not only the very tip: a slat goes on a little behind its screw
                if min(v[2] for v in last) > floor + 3 * gap and not any(P[j].near(v, gap) for j in near[i] for v in last): say(p, f"end {k} leads nowhere, at {t.x:.3f} {t.y:.3f} {t.z:.3f}")
    n = sum(p.tris for p in P)
    if most and n > most: bad.append(("the model", f"{n:,} triangles, {most:,} at most"))
    return bad


def tell(objects, most=0):
    bad = check(objects, most); deps = bpy.context.evaluated_depsgraph_get(); solid = [o for o in objects if o.type == "MESH" and not o.hide_render]; n = sum(sum(len(f.vertices) - 2 for f in o.evaluated_get(deps).data.polygons) for o in solid)
    for name, what in bad: print(f"  {name}: {what}")
    print(f"check: {len(solid)} parts, {n:,} triangles, " + (f"{len(bad)} faults" if bad else "put together properly")); return not bad


def test():
    """A stool of four legs, a seat, a hose; then the same with one thing wrong at a time."""
    import parts
    def stool():
        bpy.ops.wm.read_factory_settings(use_empty=True); m = bpy.data.materials.new("wood"); parts.turned("seat", [(0, .50), (.30, .50), (.30, .56), (0, .56)], m)
        for k, (x, y) in enumerate(((.2, .2), (.2, -.2), (-.2, .2), (-.2, -.2))): parts.rod(f"leg {k}", [(x, y, 0), (x, y, .52)], .03, m)
        parts.rod("hose", [(.2, .2, .2), (.0, .3, .12), (-.2, .2, .2)], .012, m); return {o.name: o for o in bpy.data.objects}, m
    def holed(s, m): b = bmesh.new(); b.from_mesh(s["seat"].data); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[9]], context="FACES"); b.to_mesh(s["seat"].data)
    def turned_out(s, m): s["seat"].data.flip_normals()
    def loose(s, m): b = bmesh.new(); b.from_mesh(s["seat"].data); bmesh.ops.create_cube(b, size=.05); b.to_mesh(s["seat"].data)
    def lifted(s, m): s["seat"].location.z += .2
    def short(s, m): s["hose"].location.x += .06
    def bare(s, m): s["leg 1"].data.materials.clear()
    def two(s, m): s["seat"].data.materials.append(bpy.data.materials.new("paint")); s["seat"].data.polygons[3].material_index = 1
    def nameless(s, m): s["leg 2"].name = "Cylinder.003"
    def buried(s, m): parts.turned("nut", [(0, .52), (.01, .52), (.01, .54), (0, .54)], m)
    def heavy(s, m): pass
    good = 0; todo = [(None, ""), (holed, "a hole"), (turned_out, "inside out"), (loose, "loose pieces"), (lifted, "floats"), (short, "leads nowhere"), (bare, "materials"), (two, "materials"), (nameless, "name"), (buried, "buried"), (heavy, "at most")]
    for how, word in todo:
        s, m = stool(); how and how(s, m); bpy.context.view_layer.update(); bad = check(list(bpy.data.objects), 100 if how is heavy else 0); ok = any(word in t for _, t in bad) if how else not bad; good += ok
        print(f"{'ok ' if ok else 'NO '} {how.__name__ if how else 'nothing wrong':14} {'; '.join(f'{a}: {b}' for a, b in bad) or 'no fault'}")
    print(f"{good} of {len(todo)} as they should be."); return good == len(todo)


if __name__ == "__main__":
    import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; most = 0
    if "--most" in a: k = a.index("--most"); most = int(a[k + 1]); del a[k:k + 2]
    if a == ["test"]: ok = test()
    elif a and a[0] not in bpy.data.collections: print("There is no collection", a[0]); ok = False
    else: ok = tell(list(bpy.data.collections[a[0]].all_objects if a else bpy.context.scene.objects), most)
    sys.stdout.flush(); os._exit(0 if ok else 1)                       # Blender itself always ends with 0
