# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The pub for the browser. The same house as in the pictures: this takes the file that build.py made with "light", keeps what a visitor can see, and bakes the light of the film version into pictures.

    Blender -b light.blend --python walk.py -- ways <out folder>               where one can walk, and the eyes for eyes.py, which finds out what can be seen: ways.json, eyes.npz
    Blender -b light.blend --python walk.py -- ready <out folder>              which faces belong to which room: walk.blend
    Blender -b walk.blend  --python walk.py -- bake <out folder> [room,room] [samples, 96] [4: a draft, a quarter of the size]   the light, one or two pictures for each room
    Blender -b --factory-startup --python walk.py -- develop <out folder> [room,room]   the pictures again with other exposures
    Blender -b simple.blend --python walk.py -- simple <out folder>            the house in shapes and colours, for any machine
    Blender -b --factory-startup --python walk.py -- puppet <out folder> [simple]   Scrappy and his burgers in pieces, and what he does (act.py)
    Blender -b walk.blend  --python walk.py -- lamps <out folder>              how much light there is along his way
    Blender -b --factory-startup --python walk.py -- pack <out folder>    the rooms as plain numbers for the page (web.py does the rest)
"""
import json, math, os, random, sys, time
import bpy, numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import light, surfaces
from plan import *

a = sys.argv[sys.argv.index("--") + 1:]; DO, OUT_ = a[0], os.path.abspath(a[1]); os.makedirs(OUT_, exist_ok=True); C, F, A = Z["cellar"], Z["rooms"], Z["attic"]; scene = bpy.context.scene; light.pictures()
# room: time of day, exposure, how many pictures for its walls and for its things, texels
ZONES = {"bar": ("evening", .15, 1, 1), "back": ("evening", .1, 1, 0), "hall": ("evening", 1.45, 1, 0), "toilets": ("evening", .5, 1, 0), "kitchen": ("evening", .15, 1, 1), "workshop": ("evening", .35, 1, 1), "beer": ("evening", .8, 1, 0), "miko": ("day", .30, 1, 0), "theirs": ("day", .30, 1, 0), "corridor": ("day", 1.2, 1, 0), "bath": ("day", .7, 1, 0), "attic": ("day", 1.9, 1, 0), "street": ("evening", .65, 1, 0)}
NAMES = list(ZONES); DROP = ("earth", "cut edges", "street, city")            # nobody sees the earth; the towers are drawn by the page


def zone(p):
    """Which room a point is in (as an array of numbers)."""
    x, y, z = p.T; r = np.full(len(p), NAMES.index("street")); inside = (x > -.9) & (x < W + .06) & (y > -.06) & (y < D + .06); put = lambda m, n: r.__setitem__(m, NAMES.index(n))
    c = inside & (z < -.30); put(c & (y < SALOON + .3), "workshop"); put(c & (y >= SALOON + .3), "beer"); g = inside & (z >= -.30) & (z < F - .16); put(g & (y < SALOON + .075), "bar"); q = g & (y >= SALOON + .075); put(q & (x >= 5.62), "kitchen"); put(q & (x < 5.62), "hall"); put(q & (x < 3.375) & (y < 11.575), "back"); put(q & (x < 3.375) & (y >= 11.575), "toilets")
    inside &= x > -.30; u = inside & (z >= F - .16) & (z < A - .13) & (y < WING); put(u, "corridor"); put(u & (y < 5.675) & (x < 5.475), "miko"); put(u & (y < 5.675) & (x >= 5.475), "theirs"); put(u & (y >= HOUSE - .075) & (x < 3.375), "bath"); put(inside & (z >= A - .13) & (y < HOUSE) & (z < A + 3.4), "attic"); return r


# ---- where one can walk ----

STEP = .07
ROAD = -7.4                                                                  # as far as one may step back from the front of the house


def ways(dg, solid_leaf):
    """From the front door outwards, a small step at a time: is there a floor, is there room for the head, is nothing in the way?"""
    from mathutils.bvhtree import BVHTree; me = bpy.data.objects["solid"].data; me.calc_loop_triangles(); tri = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", tri); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); tree = BVHTree.FromPolygons(co.reshape(-1, 3).tolist(), tri.reshape(-1, 3).tolist(), all_triangles=True); cast = tree.ray_cast; down = Vector((0, 0, -1)); round_ = [Vector((math.cos(i * math.pi / 4), math.sin(i * math.pi / 4), 0)) for i in range(8)]; seen = {}; todo = []; known = {}
    def stand(x, y, z):
        key = (round(x / STEP), round(y / STEP), round(z / .08))
        if key not in known: known[key] = stand_(x, y, z)
        return known[key]
    def stand_(x, y, z):
        p, n, _, _ = cast(Vector((x, y, z + .42)), down, .80)
        if p is None or n.z < .5: return None
        f = p.z
        if cast(Vector((x, y, f + .40)), Vector((0, 0, 1)), 1.30)[0] is not None: return None
        for up in (.34, .80, 1.35):
            if any(cast(Vector((x, y, f + up)), d, .19)[0] is not None for d in round_): return None
        return f
    for x, y, z in ((5.0, 2.2, 0), (3.3, 6.4, F), (1.65, 9.6, F), (8.0, 2.0, F), (5.5, 1.5, C), (2.1, 11, C), (2.6, 3.0, F), (6.6, 5.4, A), (4.4, 3.4, A), (7.6, 3.4, A)):
        x, y = round(x / STEP) * STEP, round(y / STEP) * STEP; f = stand(x, y, z)
        if f is not None: i = (round(x / STEP), round(y / STEP), round(f / .25)); seen[i] = f; todo.append((i[0], i[1], f))
        print("WAYS start", x, y, z, f, flush=True)
    while todo:
        i, j, f = todo.pop()
        for q, w in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for far in (1, 2, 3, 4):                                          # a door post, a loose sock: a step over it, never through a wall
                x, y = (i + q * far) * STEP, (j + w * far) * STEP
                if not (-3.6 < x < 13.4 and ROAD < y < D + .3) or (x < -.1 and y > 0 and f > -1 and not (x > -1 and 3 < y < 5.4)) or (y > D - .05 and x < W + .3) or (f > 1.7 and (y < -.02 or x > W)): break
                if any((i + q * far, j + w * far, round(f / .25) + e) in seen for e in (-2, -1, 0, 1, 2)): break
                g = stand(x, y, f)
                if g is None or abs(g - f) > (.27 if far == 1 else .22): continue
                for m in range(1, far + 1): h = f + (g - f) * m / far; seen.setdefault((i + q * m, j + w * m, round(h / .25)), h)
                todo.append((i + q * far, j + w * far, g)); break
    for _ in range(3):                                                       # a hole one or two steps wide in the middle of a floor is a board or a door sill, not an obstacle
        have = {}; [have.setdefault((i, j), []).append(g) for (i, j, _), g in seen.items()]; at = lambda i, j, g: next((h for h in have.get((i, j), ()) if abs(h - g) < .2), None); more = {}
        for (i, j), hs in have.items():
            for g in hs:
                for q, w in ((1, 0), (0, 1)):
                    if at(i + q, j + w, g) is None:
                        h = next((h for far in (2, 3) if (h := at(i + q * far, j + w * far, g)) is not None), None)
                        if h is not None: more[i + q, j + w, round((g + h) / 2 / .25)] = (g + h) / 2
        [seen.setdefault(*q) for q in more.items()]
    flat = {}; [flat.setdefault((i, j), []).append(g) for (i, j, _), g in seen.items()]; top = lambda i, j, g: max([q for a_ in (-1, 0, 1) for b_ in (-1, 0, 1) for q in flat.get((i + a_, j + b_), ()) if g < q < g + .06] or [g])      # a foot does not sink into the gap between two boards
    return [(i, j, top(i, j, g)) for (i, j, _), g in seen.items() if not (4.3 < i * STEP < 4.8 and -1.08 < j * STEP < -.6 and abs(g) < .5)]      # not the gap behind the open front door: everybody would walk into it


def reached(cells):
    """Can a visitor with a hand's breadth to spare on every side get into every room? A radiator beside a door once shut one. Two starts: the bar, and the attic at the top of its ladder."""
    have = {}; [have.setdefault((i, j), []).append(g) for i, j, g in cells]; near = lambda i, j, g: next((h for h in have.get((i, j), ()) if abs(h - g) < .34), None); wide = lambda i, j, g: all(near(i + p, j + q, g) is not None for p in (-1, 0, 1) for q in (-1, 0, 1)); seen, todo, found = set(), [], set()
    for x, y, z in ((5.0, 2.2, 0), (6.6, 5.4, A)): i, j = min(((p * p + q * q, round(x / STEP) + p, round(y / STEP) + q) for p in range(-9, 10) for q in range(-9, 10) if (h := near(round(x / STEP) + p, round(y / STEP) + q, z)) is not None and wide(round(x / STEP) + p, round(y / STEP) + q, h)))[1:]; todo.append((i, j, near(i, j, z)))
    while todo:
        i, j, g = todo.pop(); found.add((i, j, g))
        for p, q in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            h = near(i + p, j + q, g)
            if h is not None and not any((i + p, j + q, round(h / .25) + e) in seen for e in (-1, 0, 1)) and wide(i + p, j + q, h): seen.add((i + p, j + q, round(h / .25))); todo.append((i + p, j + q, h))
    P = np.array(sorted(found)) * (STEP, STEP, 1) + (0, 0, .5); n = np.bincount(zone(P), minlength=len(NAMES)); shut = [NAMES[i] for i in range(len(NAMES)) if n[i] < 60]; print("WAYS", "every room can be reached" if not shut else f"SHUT: nobody gets into {', '.join(shut)}", dict(zip(NAMES, n.tolist())), flush=True)
    if shut: sys.exit(1)


# ---- the faces ----

def gather(dg):
    """Everything in the scene as one heap of faces, in world space."""
    V, L, S, U, NN, RN, MI, LEAF, ROOM = [], [], [], [], [], [], [], [], []; mats, mat_no, cache = [], {}, {}; n = 0; home = {}; leaves = []
    for c in scene.collection.children:
        for o in c.all_objects: home[o.name] = c.name
    for inst in dg.object_instances:
        o = inst.object
        if o.type != "MESH": continue
        host = home.get(inst.parent.original.name if inst.is_instance else o.original.name, "")
        if host.startswith(DROP) or host == "Scrappy": continue                # he moves: the page gets him in pieces, from puppet()
        me = o.data; key = o.original.name
        if not len(me.polygons): continue
        if key not in cache:
            v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); l = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", l); t = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", t); nn = np.empty(len(l) * 3, np.float32); me.corner_normals.foreach_get("vector", nn); uv = np.zeros(len(l) * 2, np.float32); q = me.uv_layers.get("m") or (me.uv_layers[0] if me.uv_layers else None)
            if q: q.uv.foreach_get("vector", uv)
            rn = np.full(len(t), .5, np.float32); at = me.attributes.get("rnd")
            if at and at.domain == "FACE": at.data.foreach_get("value", rn)
            mi = np.empty(len(t), np.int32); me.polygons.foreach_get("material_index", mi); names = [m.name if m else "" for m in me.materials] or [""]; cache[key] = (v.reshape(-1, 3), l, t, uv.reshape(-1, 2), nn.reshape(-1, 3), rn, mi, names)
        v, l, t, uv, nn, rn, mi, names = cache[key]; M = np.array(inst.matrix_world); I = np.linalg.inv(M[:3, :3]).T; w = nn @ I.T; w /= np.linalg.norm(w, axis=1, keepdims=True) + 1e-12; idx = []
        for m in names:
            if m not in mat_no: mat_no[m] = len(mats); mats.append(m)
            idx.append(mat_no[m])
        flip = np.linalg.det(M[:3, :3]) < 0; vv = v @ M[:3, :3].T + M[:3, 3]; lf = o.original.get("leaf"); e = -1
        if lf: lf = tuple(round(float(q), 3) for q in lf); e = leaves.index(lf) if lf in leaves else (leaves.append(lf) or len(leaves) - 1)
        V.append(vv); L.append(l + n); S.append(t); U.append(uv); NN.append(w); RN.append(rn); MI.append(np.array(idx)[np.minimum(mi, len(idx) - 1)]); LEAF.append(np.full(len(t), e)); thing = inst.is_instance or host.startswith(("counter", "tables", "left behind", "the ", "earlier", "Miko's desk", "things", "island", "range", "grill", "sink", "Scrappy", "furnace", "back bar", "piano", "on the walls", "Gravy")); ROOM.append(np.full(len(t), int(thing) + (2 if host in ("the small pub", "earlier burgers") else 0))); n += len(v)
    return [np.concatenate(q) for q in (V, L, S, U, NN, RN, MI, LEAF, ROOM)], mats, leaves


def mesh_of(name, D_, keep, mats):
    """One object of the faces in keep."""
    V, L, S, U, NN, RN, MI = D_[:7]; start = np.r_[0, np.cumsum(S)[:-1]]; f = np.flatnonzero(keep); s = S[f]; tot = int(s.sum()); lo = np.repeat(start[f] - np.r_[0, np.cumsum(s)[:-1]], s) + np.arange(tot); l = L[lo]; used, inv = np.unique(l, return_inverse=True); me = bpy.data.meshes.new(name); me.vertices.add(len(used)); me.vertices.foreach_set("co", V[used].astype(np.float32).ravel()); me.loops.add(tot); me.loops.foreach_set("vertex_index", inv.astype(np.int32)); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(s)[:-1]].astype(np.int32)); mm, mi = np.unique(MI[f], return_inverse=True); [me.materials.append(bpy.data.materials.get(mats[m])) for m in mm]; me.polygons.foreach_set("material_index", mi.astype(np.int32)); me.uv_layers.new(name="m").uv.foreach_set("vector", U[lo].astype(np.float32).ravel()); me.attributes.new("rnd", "FLOAT", "FACE").data.foreach_set("value", RN[f].astype(np.float32)); me.update(calc_edges=True); me.shade_smooth(); me.normals_split_custom_set(NN[lo].astype(np.float32).tolist()); o = bpy.data.objects.new(name, me); scene.collection.objects.link(o); return o


def one_side(at, start, S, side, seen, size):
    """A blanket is one skin, and through a gap one sees a piece of it from below. That piece must not get the light from below: all faces that hang together along their edges have their front on the same side, the one most of them were seen from. A draw (a plate so thin that both sides count as seen) stays as it was. Also: the unseen pieces of a one-skin thing that is seen for the most part. Without them a shirt on its hanger is torn."""
    n = len(S); weight = np.where(seen, size, 0); face = np.repeat(np.arange(n), S); nxt = np.arange(len(at)) + 1; nxt[start + S - 1] = start; a, b = at.astype(np.int64), at[nxt].astype(np.int64); q = np.flatnonzero(a != b); lo, hi = np.minimum(a, b)[q], np.maximum(a, b)[q]; key = lo * (int(at.max()) + 1) + hi; o = np.argsort(key, kind="stable"); key, q = key[o], q[o]; new = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); two = new[np.diff(np.r_[new, len(key)]) == 2]; f, g = face[q[two]], face[q[two + 1]]; same_way = a[q[two]] == a[q[two + 1]]; m = f != g
    up, odd = list(range(n)), [0] * n                                       # odd: made the other way round than the first of its group
    def root(i):
        way = []; p = 0
        while up[i] != i: way.append(i); i = up[i]
        for j in reversed(way): p ^= odd[j]; up[j], odd[j] = i, p
        return i
    for i, j, w in zip(f[m].tolist(), g[m].tolist(), same_way[m].tolist()):
        r, s_ = root(i), root(j)
        if r != s_: up[s_] = r; odd[s_] = (odd[i] if i != r else 0) ^ (odd[j] if j != s_ else 0) ^ int(w)
    group = np.array([root(i) for i in range(n)]); turn = np.where(np.array(odd) * (group != np.arange(n)) > 0, -1., 1.); vote = np.bincount(group, side * turn * weight, n); best = np.where(vote[group] < 0, -1., 1.) * turn; best = np.where(np.abs(vote) <= .15 * np.bincount(group, weight, n), 0, 1)[group] * best; best = np.where(best == 0, side, best)
    edge = face[q[new[np.diff(np.r_[new, len(key)]) == 1]]]; open_ = np.bincount(group[edge], minlength=n) > 7; whole = np.bincount(group, size, n); torn = (open_ & (whole < 4) & (np.bincount(group, weight, n) > .3 * whole))[group] & (weight == 0) & (size > 0)
    return best, int(((best != side) & (weight > 0)).sum()), torn


def crowd(dg, solid, P, zz, which, count, say):
    """The eyes for eyes.py: people on their feet, and the free camera: anywhere in the air of a room, more of them near the floor, as long as somebody standing there could see it."""
    rr = np.random.default_rng(1); eyes, free = [], []; cast = lambda p, q: scene.ray_cast(dg, Vector(p), (Vector(q) - Vector(p)).normalized(), distance=(Vector(q) - Vector(p)).length)[0]
    AIR = {"bar": (0, W, 0, SALOON, 0, 2.95, 1900), "back": (0, 3.3, 7.75, 11.5, 0, 2.95, 420), "hall": (3.45, 5.6, 7.75, D, 0, 2.95, 420), "toilets": (0, 3.3, WING, D, 0, 2.95, 380), "kitchen": (5.7, W, 7.75, D, 0, 3.6, 1150), "workshop": (0, W, 0, SALOON, C, CEIL["cellar"], 1150), "beer": (0, 4.5, 7.75, 13.9, C, CEIL["cellar"], 420), "miko": (0, 5.4, 0, 5.6, F, CEIL["rooms"], 620), "theirs": (5.55, W, 0, 5.6, F, CEIL["rooms"], 620), "corridor": (0, W, 5.75, 7.05, F, CEIL["rooms"], 380), "bath": (0, 3.3, 7.2, WING, F, CEIL["rooms"], 480), "attic": (0, W, 0, HOUSE, A, A + 3.2, 560), "street": (-2.5, 13.2, -7.4, -.5, 0, 6.5, 420)}
    for i, n in enumerate(NAMES):
        q = P[zz == i]; m = min(len(q), {"street": 420, "bar": 420, "workshop": 260, "kitchen": 260}.get(n, 150)); stand = q[rr.choice(len(q), m, replace=False)] + np.stack([np.zeros(m), np.zeros(m), rr.uniform(.95, 1.75, m)], 1); eyes.append(stand); free += [0] * m
        x0, x1, y0, y1, z0, z1, want = AIR[n]; got = []; tries = 0
        while len(got) < want and tries < want * 12:
            tries += 1; u = rr.random(); p = (rr.uniform(x0 + .03, x1 - .03), rr.uniform(y0 + .03, y1 - .03), z0 + rr.uniform(.03, .35) if u < .30 else z1 - rr.uniform(.05, .5) if u < .42 else rr.uniform(z0 + .05, z1 - .05)); near = stand[np.argsort(((stand - p) ** 2).sum(1))[:: max(1, m // 40)][:18]]
            if any(not cast(p, e) for e in near): got.append(p)
        say(n, "standing", m, "floating", len(got)); got and eyes.append(np.array(got)); free += [1] * len(got)
    me = solid.data; me.calc_loop_triangles(); k = len(me.loop_triangles); tri, poly = np.empty(k * 3, np.int32), np.empty(k, np.int32); me.loop_triangles.foreach_get("vertices", tri); me.loop_triangles.foreach_get("polygon_index", poly); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
    np.savez(os.path.join(OUT_, "eyes.npz"), P=co.reshape(-1, 3)[tri].reshape(-1, 3, 3), face=which[poly], eyes=np.concatenate(eyes), free=np.array(free, bool), count=count); say("triangles", k, "eyes", len(free))


def ready():
    t0 = time.time(); say = lambda *q: print("WALK", f"{time.time() - t0:.0f} s", *q, flush=True); dg = bpy.context.evaluated_depsgraph_get(); D_, mats, leaves = gather(dg); V, L, S, U, NN, RN, MI, LEAF, KIND = D_; say("faces", len(S), "materials", len(mats), "doors", leaves)
    see = np.array([m.startswith(("pane ", "net ", "lens ", "bell jar ", "water glass ", "water ", "hologram", "thin glass", "blown glass")) for m in mats])[MI]; fire = np.array([m.startswith("flame") for m in mats])[MI]
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type in ("MESH", "FONT", "CURVE")]; solid = mesh_of("solid", D_, ~see & ~fire & (LEAF < 0), mats); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); say("one solid house")
    way = os.path.join(OUT_, "ways.json"); W_ = ways(dg, None) if DO == "ways" else [tuple(q) for q in json.load(open(way))["cells"]]; say("steps one can take", len(W_)); G = np.array(W_); P = np.stack([G[:, 0] * STEP, G[:, 1] * STEP, G[:, 2]], 1); DO == "ways" and json.dump(dict(step=STEP, cells=[[int(i), int(j), round(float(g), 3)] for i, j, g in W_], leaves=leaves), open(way, "w"), separators=(",", ":")); zz = zone(P + (0, 0, 1.)); say({n: int((zz == i).sum()) for i, n in enumerate(NAMES)})
    if DO == "ways": reached(W_); return crowd(dg, solid, P, zz, np.flatnonzero(~see & ~fire & (LEAF < 0)), len(S), say)
    start = np.r_[0, np.cumsum(S)[:-1]]; ce = np.add.reduceat(V[L], start) / S[:, None]; a3, b3, c3, d3 = (V[L[start + np.minimum(i, S - 1)]] for i in range(4)); tn = np.where((S == 4)[:, None], np.cross(c3 - a3, d3 - b3), np.cross(b3 - a3, c3 - a3)); size = np.linalg.norm(tn, axis=1) * .5; tn /= np.linalg.norm(tn, axis=1, keepdims=True) + 1e-12; big = size > .006
    ok = np.load(os.path.join(OUT_, "seen.npy")); wrong = ok == 2; ok = ok > 0; say("seen", int(ok.sum()), "of", len(ok), "turned", int(wrong.sum()))
    lp = np.repeat(ok, S); touched = np.zeros(len(V), bool); touched[L[lp]] = True; way_ = np.zeros(len(V), np.int32); np.add.at(way_, L[lp], np.where(np.repeat(wrong, S)[lp], 1, -1)); hole = ~ok & np.logical_and.reduceat(touched[L], start); wrong |= hole & (np.add.reduceat(way_[L], start) > 0); ok |= hole; say("holes closed", int(hole.sum()))      # a face between faces that are seen was only missed
    # a face that looks the other way than all its neighbours was seen through a crack from behind: it goes with the neighbours
    vault = np.array([m.startswith("brick, cellar") for m in mats])[MI] & (ce[:, 2] > Z["cellar"] + 1.4) & (ce[:, 2] < -.2) & (ce[:, 0] > 0) & (ce[:, 0] < W) & (ce[:, 1] > 0) & (ce[:, 1] < 13.9) & (np.abs(tn[:, 2]) > .05); ok |= vault
    same = np.unique(np.round(V / 2e-4).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
    way_ = (same[L].astype(np.int64) << 12) + (np.repeat(np.round(tn * 7).astype(np.int64) + 7, S, axis=0) @ np.array((256, 16, 1))); have = np.unique(way_[np.repeat(ok & ~wrong, S)]); ring = ~ok & big & (KIND % 2 == 0) & (np.add.reduceat(np.isin(way_, have), start) > 1); ok |= ring; say("walls that go on round a corner", int(ring.sum()))      # a strip a hand wide between a door and a corner is easily missed
    on = np.flatnonzero(ok); li = np.flatnonzero(np.repeat(ok, S)); fi = np.repeat(np.arange(len(S)), S)[li]; vi = same[L[li]]; side_ = np.where(wrong, -1., 1.); flips = 0
    for _ in range(4):
        f_ = tn * side_[:, None]
        for _ in range(3): p_ = np.stack([np.bincount(vi, f_[fi, q], same.max() + 1) for q in range(3)], 1); f_ = np.stack([np.bincount(fi, p_[vi, q], len(S)) for q in range(3)], 1); f_ /= np.linalg.norm(f_, axis=1, keepdims=True) + 1e-9
        bad = ok & ((f_ * tn).sum(1) * side_ < -.6); side_[bad] *= -1; flips += int(bad.sum())
    side_, votes, torn = one_side(same[L], start, S, side_, ok, size); ok |= torn; wrong = np.where(vault & (np.abs(tn[:, 2]) > .2), tn[:, 2] > 0, side_ < 0); say("turned back to their neighbours", flips, "outvoted", votes, "torn things made whole", int(torn.sum()))      # a vault is seen from below, always
    pic = np.array([".png" in m for m in mats])[MI]; say("pictures", int((pic & ok).sum())); ok |= see | fire | (LEAF >= 0)
    ok |= (tn[:, 1] < -.9) & (abs(ce[:, 1] + OUT) < .04) & (ce[:, 2] > 2.9) & (ce[:, 2] < 3.8)      # the bricks behind the cornice: nobody sees them, but one would see that they are gone
    home = (KIND % 2 == 0) & (LEAF < 0) & (ce[:, 0] > -.1) & (ce[:, 0] < W + .1) & (ce[:, 1] > -.1) & (ce[:, 1] < D + .1); near = lambda levels: np.min(np.abs(ce[:, 2:3] - np.array([levels])), 1) < .08
    ok |= home & (tn[:, 2] > .7) & near([Z[q] for q in ("cellar", "bar", "rooms", "attic")]); ok |= home & (np.abs(tn[:, 2]) > .7) & near([CEIL["bar"], CEIL["rooms"]])      # whole floors, under the rugs too, and whole ceilings
    lo_, hi_ = (q.reduceat(V[L, 2], start) for q in (np.minimum, np.maximum)); strip = home & (np.abs(tn[:, 2]) < .3) & (lo_ < CEIL["rooms"] + .03) & (hi_ > CEIL["rooms"]) & (ce[:, 1] < WING); ok |= strip      # a wall goes on behind the ceiling: its last piece still belongs to the room below
    turn = np.repeat(wrong, S); at = np.arange(len(L)); first = np.repeat(start, S); perm = np.where(turn, 2 * first + np.repeat(S, S) - 1 - at, at); D_[1], D_[3], D_[4] = L[perm], U[perm], NN[perm] * np.where(turn, -1, 1)[:, None]; tn[wrong] *= -1; at_ = ce + tn * .05; at_[strip, 2] = CEIL["rooms"] - .1
    q = (tn[:, 1] > .5) & (ce[:, 1] > -OUT) & (ce[:, 1] < 0); at_[q, 1] = .05; q = (tn[:, 0] < -.5) & (ce[:, 0] > W) & (ce[:, 0] < W + OUT); at_[q, 0] = W - .05; Z_ = zone(at_)      # the inner side of a window belongs to the room
    bpy.data.objects.remove(solid); out = {}
    for i, n in enumerate(NAMES):
        me = (Z_ == i) & ok & ~see & ~fire & ~pic & (LEAF < 0)
        front = (ce[:, 0] > -.6) & (ce[:, 0] < W + .9) & (ce[:, 1] > -1.3) & (ce[:, 1] < .5)      # the pub from the street, the first thing one sees, has a picture to itself
        for nm, m in ((n + ", front", me & front), (n + ", rest", me & ~front)) if n == "street" else ((n + ", walls", me & (KIND % 2 == 0)), (n + ", things", me & (KIND % 2 == 1))) if ZONES[n][3] else ((n + ", all", me),):
            if m.any(): out[nm] = int(m.sum()); mesh_of(nm, D_, m, mats)
        for nm, m in ((n + ", pictures", (Z_ == i) & ok & pic & (LEAF < 0)), (n + ", glass", (Z_ == i) & see), (n + ", flames", (Z_ == i) & fire)):
            if m.any(): out[nm] = int(m.sum()); mesh_of(nm, D_, m, mats)
    for j, q in enumerate(leaves): o = mesh_of(f"leaf {j}", D_, (LEAF == j) & ~see, mats); o["leaf"] = list(q); out[o.name] = len(o.data.polygons)
    say(out); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_, "walk.blend"), compress=False); say("saved")


if DO in ("ready", "ways"): ready()


# ---- the light, baked ----

SIZE = {**{n: 4096 for n in ("bar, walls", "bar, things", "bar, pictures", "kitchen, walls", "kitchen, things", "workshop, walls", "workshop, things", "miko, all", "theirs, all", "bath, all", "attic, all", "street, front", "street, rest")}, **{n + ", pictures": 1024 for n in ("hall", "toilets", "beer", "miko", "bath", "attic", "corridor", "street")}, **{n + ", all": 3072 for n in ("hall", "toilets", "back", "corridor", "beer")}}      # the others: 2048
THIN = ("pane ", "net ", "lens ", "bell jar ", "water glass ", "water ", "hologram", "thin glass", "blown glass")


def joined_up(me):
    """The same faces in the same order, but what touches is one piece. A turned leg or a lamp is made of loose rings; laid flat as they are, every ring would be a strip thinner than a dot and take the colour of its neighbour."""
    n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); _, one, back = np.unique(np.round(co * 2e4).astype(np.int64), axis=0, return_index=True, return_inverse=True); back = one[back.ravel()]
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); start, tot, mi = (np.empty(len(me.polygons), np.int32) for _ in range(3)); me.polygons.foreach_get("loop_start", start); me.polygons.foreach_get("loop_total", tot); me.polygons.foreach_get("material_index", mi); which = np.repeat(np.arange(len(tot)), tot); new = back[vi]
    o = np.lexsort((new, which)); bad = np.zeros(len(tot), bool); same_ = (new[o][1:] == new[o][:-1]) & (which[o][1:] == which[o][:-1]); bad[which[o][1:][same_]] = True; new = np.where(bad[which], vi, new); m = bpy.data.meshes.new("flat")      # a face that would fold up stays as it was
    m.vertices.add(n); m.vertices.foreach_set("co", co.ravel()); m.loops.add(len(vi)); m.loops.foreach_set("vertex_index", new.astype(np.int32)); m.polygons.add(len(tot)); m.polygons.foreach_set("loop_start", start); m.update(calc_edges=True); m.uv_layers.new(name="bake"); return m


def apart(me, n=2048):
    """Laid flat, a pleated coat or a strand of clay comes to lie on itself, and the dark inside of a pleat is painted across the front. So whatever lies on something else is cut off and gets a place of its own. True if there was any."""
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["bake"].uv.foreach_get("vector", uv); uv = uv.reshape(-1, 2); me.calc_loop_triangles(); m = len(me.loop_triangles); tri = np.empty(m * 3, np.int32); me.loop_triangles.foreach_get("loops", tri); of = np.empty(m, np.int32); me.loop_triangles.foreach_get("polygon_index", of)
    T = uv[tri.reshape(-1, 3)].astype(np.float64) * n; d = np.roll(T, -1, 1) - T; turn = np.sign(d[:, 0, 0] * d[:, 1, 1] - d[:, 0, 1] * d[:, 1, 0]); lo = np.floor(T.min(1) - .5).astype(int); wide = (np.ceil(T.max(1) - .5).astype(int) - lo + 1).max(1); s = 4; who, dot = [], []
    while True:                                                              # which face owns which dots
        part = np.flatnonzero((wide <= s) & (wide > (0 if s == 4 else s // 2)) & (turn != 0)); g = np.arange(s); gx, gy = (q.ravel() for q in np.meshgrid(g, g)); step = max(1, 4_000_000 // (s * s))
        for k_ in range(0, len(part), step):
            q = part[k_:k_ + step]; x, y = lo[q, 0:1] + gx, lo[q, 1:2] + gy; on = np.ones(x.shape, bool)
            for c in range(3): on &= (d[q, c, 0:1] * (y + .5 - T[q, c, 1:2]) - d[q, c, 1:2] * (x + .5 - T[q, c, 0:1])) * turn[q, None] > 1e-3
            on &= (x >= 0) & (y >= 0) & (x < n) & (y < n); r, _ = np.nonzero(on); who.append(of[q[r]]); dot.append((y * n + x)[on])
        if s >= n: break
        s *= 2
    who, dot = np.concatenate(who), np.concatenate(dot); o = np.lexsort((who, dot)); who, dot = who[o], dot[o]; second = np.zeros(len(dot), bool); second[1:] = (dot[1:] == dot[:-1]) & (who[1:] != who[:-1]); off = np.flatnonzero(np.bincount(who[second], minlength=len(me.polygons)) > 0)
    if not len(off): return False
    shift = np.zeros((len(me.polygons), 2), np.float32); shift[off] = np.stack([2 + np.arange(len(off)) % 40, 2 + np.arange(len(off)) // 40], 1); tot = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", tot); me.uv_layers["bake"].uv.foreach_set("vector", (uv + np.repeat(shift, tot, 0)).ravel()); return True


def wide_enough(me, size, least=2.4):
    """A patch thinner than a dot gets no colour of its own and shows that of its neighbour: pale slits along every panel and chair leg. So each patch is stretched until it is a little over two dots wide, both ways. True if there was anything to stretch."""
    n = len(me.loops); q = np.empty(n * 2, np.float32); me.uv_layers["bake"].uv.foreach_get("vector", q); q = q.reshape(-1, 2); vi = np.empty(n, np.int32); me.loops.foreach_get("vertex_index", vi); start = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", start); tot = np.empty(len(start), np.int32); me.polygons.foreach_get("loop_total", tot)
    r = np.round(q * 262144).astype(np.int64); _, node = np.unique(np.stack([vi.astype(np.int64), r[:, 0] * 1048576 + r[:, 1]], 1), axis=0, return_inverse=True); node = node.ravel(); lab = np.arange(node.max() + 1)
    while True:                                                              # everybody takes the lowest number among those they touch, until nothing changes
        was = lab.copy(); np.minimum.at(lab, node, np.repeat(np.minimum.reduceat(lab[node], start), tot)); lab = lab[lab]
        if (lab == was).all(): break
    of = lab[node]; lo, hi = np.full((len(lab), 2), 9., np.float32), np.full((len(lab), 2), -9., np.float32)
    for d in (0, 1): np.minimum.at(lo[:, d], of, q[:, d]); np.maximum.at(hi[:, d], of, q[:, d])
    wide = (hi - lo) * size; s = np.where((wide < least) & (wide > 1e-3), least / np.maximum(wide, 1e-3), 1.); thin = s[of]; me.uv_layers["bake"].uv.foreach_set("vector", (lo[of] + (q - lo[of]) * thin).ravel().astype(np.float32)); return bool((s > 1).any())


def spread(o, black=None):
    """A flat place in the picture for every face: bigger for what is read (posters, screens, labels), smaller for what is far away, next to nothing for what never gets any light (black, from unlit())."""
    me = o.data; bpy.context.view_layer.objects.active = o; [q.select_set(q == o) for q in scene.objects]; uv = me.uv_layers.get("bake") or me.uv_layers.new(name="bake"); me.uv_layers.active = uv
    flat = joined_up(me); t = bpy.data.objects.new("flat", flat); scene.collection.objects.link(t); t.matrix_world = o.matrix_world; bpy.context.view_layer.objects.active = t; [q.select_set(q == t) for q in scene.objects]
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0., area_weight=.2, correct_aspect=False, scale_to_bounds=False); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
    names = [m.name for m in me.materials]; mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); tot = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", tot); w = np.array([.45 if "rug" in n else .8 if "tv" in n else 1. for n in names])[mi]; ce = np.empty(len(mi) * 3, np.float32); me.polygons.foreach_get("center", ce); ce = ce.reshape(-1, 3)
    if o.name.startswith("street"): d = np.hypot(np.maximum(0, np.maximum(-3 - ce[:, 0], ce[:, 0] - 13.4)), np.maximum(0, np.maximum(-2.9 - ce[:, 1], ce[:, 1] - 8))); w *= np.clip(1.25 - d * .05 - np.maximum(0, ce[:, 2] - 3.2) * .10, .22, 1.25) * np.array([2.4 if "gild" in n or "gold" in n else 1. for n in names])[mi]
    if o.name.startswith("attic"): w *= np.where(ce[:, 2] > A + 2.2, .7, 1.)
    if black is not None: w = w * black
    q = np.empty(len(me.loops) * 2, np.float32); uv = flat.uv_layers["bake"]; uv.uv.foreach_get("vector", q); q = q.reshape(-1, 2) * np.repeat(w, tot)[:, None]; uv.uv.foreach_set("vector", q.ravel().astype(np.float32)); size = 1024 if black is None else SIZE.get(o.name, 1024 if o.name.split(",")[0] not in ZONES else 2048)
    for more in (False, True):                                               # laid out, what lies on itself cut off, the thin ones made wider, laid out again
        if more and not apart(flat) | wide_enough(flat, size): break
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, rotate_method="AXIS_ALIGNED", scale=True, margin_method="FRACTION", margin=1.5 / size, shape_method="AABB"); bpy.ops.object.mode_set(mode="OBJECT")
    q = np.empty(len(me.loops) * 2, np.float32); flat.uv_layers["bake"].uv.foreach_get("vector", q); me.uv_layers["bake"].uv.foreach_set("vector", q); bpy.data.objects.remove(t); bpy.data.meshes.remove(flat); bpy.context.view_layer.objects.active = o; q = q.reshape(-1, 2); return float(q.min()), float(q.max())


def unlit(o, tag, gain):
    """How much room a face needs: a tenth of its size if it stays black (undersides, backs, the mortar below the tiles), half if it is only dim, such as a coat in a dark corner. A quick, small picture tells; the black ones used to take up to half of the big one."""
    me = o.data; im = bpy.data.images.new("quick", 1024, 1024, float_buffer=True, alpha=False); n = len(me.polygons)
    for m in {m for m in me.materials if m}: N = m.node_tree.nodes; q = N.get("BAKE") or N.new("ShaderNodeTexImage"); q.name = "BAKE"; q.image = im; N.active = q
    light.at(tag); scene.cycles.samples = 48; b = scene.render.bake; b.use_pass_direct = b.use_pass_indirect = b.use_pass_color = True; bpy.ops.object.bake(type="COMBINED", uv_layer="bake", margin=2, margin_type="EXTEND", use_clear=True); px = np.empty(1024 * 1024 * im.channels, np.float32); im.pixels.foreach_get(px); px = px.reshape(1024, 1024, -1)[..., :3].max(2) * 2. ** (light.EXPOSURE[tag] + gain); bpy.data.images.remove(im)
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["bake"].uv.foreach_get("vector", uv); me.calc_loop_triangles(); tri = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("loops", tri); of_ = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get("polygon_index", of_)
    P = np.einsum("sk,tkc->tsc", np.random.default_rng(0).dirichlet((1, 1, 1), 24), uv.reshape(-1, 2)[tri.reshape(-1, 3)]); i = np.clip((P * 1024).astype(int), 0, 1023); v = px[i[..., 1], i[..., 0]]; v = np.maximum(np.quantile(v, .9, axis=1), v.mean(1)); best = np.zeros(n); np.maximum.at(best, of_, v); return np.where(best < .0008, .10, np.where(best < .0035, .5, 1.))


def gpu():
    p = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "METAL", "CUDA"):
        try: p.compute_device_type = kind; p.get_devices()
        except TypeError: continue
        if any(d.type == kind for d in p.devices): [setattr(d, "use", d.type == kind) for d in p.devices]; scene.cycles.device = "GPU"; return


def clean(img, colour, out):
    """The noise goes, the brushwork stays: the denoiser is told what is paint and what is light."""
    t = bpy.data.node_groups.new("clean", "CompositorNodeTree"); t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); a_, b_, d, g = t.nodes.new("CompositorNodeImage"), t.nodes.new("CompositorNodeImage"), t.nodes.new("CompositorNodeDenoise"), t.nodes.new("NodeGroupOutput"); a_.image, b_.image = img, colour
    t.links.new(a_.outputs[0], d.inputs["Image"]); t.links.new(b_.outputs[0], d.inputs["Albedo"]); t.links.new(d.outputs[0], g.inputs[0]); s = bpy.data.scenes.new("clean"); s.compositing_node_group = t; s.camera = None; c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(c); s.camera = c; s.render.engine = "BLENDER_WORKBENCH"; s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = *img.size, 100; s.render.image_settings.file_format = "OPEN_EXR"; s.render.image_settings.color_depth = "16"; s.render.filepath = out; s.view_settings.view_transform = "Raw"
    bpy.ops.render.render(write_still=True, scene=s.name); bpy.data.scenes.remove(s); bpy.data.node_groups.remove(t)


def develop(e, when, up, gain=(1, 1, 1)):
    """The baked light (.exr) as a picture (.png), as if the same camera film had been used for the stills."""
    s = scene; done = bpy.data.images.load(e, check_existing=False); done.colorspace_settings.name = "Linear Rec.709"
    if tuple(gain) != (1, 1, 1): q = np.empty(len(done.pixels), np.float32); done.pixels.foreach_get(q); q = q.reshape(-1, done.channels); q[:, :3] *= gain; done.pixels.foreach_set(q.ravel()); done.update()
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = light.EXPOSURE[when] + up; s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGB"; s.render.image_settings.color_depth = "8"; done.save_render(e[:-4] + ".png", scene=s); bpy.data.images.remove(done)


def bake():
    want = a[2].split(",") if len(a) > 2 else NAMES; samples = int(a[3]) if len(a) > 3 else 96; less = int(a[4]) if len(a) > 4 else 1; t0 = time.time(); say = lambda *q: print("BAKE", f"{time.time() - t0:.0f} s", *q, flush=True); s = scene; s.render.engine = "CYCLES"; gpu(); c = s.cycles; c.max_bounces = 8; c.diffuse_bounces = 5; c.glossy_bounces = 4; c.transmission_bounces = 8; c.transparent_max_bounces = 16; c.sample_clamp_indirect = 5; c.caustics_reflective = c.caustics_refractive = False; c.use_denoising = False; s.render.bake.use_clear = True; s.render.bake.margin = 24; s.render.bake.margin_type = "EXTEND"; s.render.bake.view_from = "ABOVE_SURFACE"
    for o in s.objects:
        if o.type == "MESH" and o.name.endswith((", glass", ", flames")): o.hide_render = o.name.endswith("glass")
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"
    for m in bpy.data.materials:                                             # what shines does so in the page, for whoever looks. Baked in, the lamps stood as gold blots on every chair and rope
        b = m.node_tree and m.node_tree.nodes.get("Principled BSDF")
        if b and surfaces.of(m.name)["metal"] < .3:
            for q in ("Specular IOR Level", "Coat Weight"): [m.node_tree.links.remove(l) for l in list(b.inputs[q].links)]; b.inputs[q].default_value = 0.
    for q in list(s.objects):                                                # Gravy brings his own picture; here he only throws his shadow into the basket
        rest = q.light_linking.receiver_collection if q.type == "LIGHT" else None
        if rest and rest.name == "everything but Gravy": q.light_linking.receiver_collection = None
        elif rest: bpy.data.objects.remove(q)
    if "bar" in want and os.path.exists(os.path.join(OUT_, "Gravy.blend")):
        with bpy.data.libraries.load(os.path.join(OUT_, "Gravy.blend")) as (p, q): q.objects = p.objects
        g = q.objects[0]; s.collection.objects.link(g); g.name = "Gravy's shadow"; m = bpy.data.materials.new("Gravy's shadow"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.10, .05, .028, 1); g.data.materials.clear(); g.data.materials.append(m); say("Gravy lies in his basket")
    for o in [q for q in s.objects if q.type == "MESH" and (q.name.split(",")[0] in want or (q.name.startswith("leaf") and "leaf" in want)) and not q.name.endswith((", glass", ", flames"))]:
        room = o.name.split(",")[0]; when, up = ZONES.get(room, ("evening", .5))[:2]; size = SIZE.get(o.name, 1024 if room not in ZONES else 2048) // less; spread(o); [q.select_set(q == o) for q in s.objects]; bpy.context.view_layer.objects.active = o; black = unlit(o, "day" if room == "street" else when, 0 if room == "street" else up); lo, hi = spread(o, black); say(o.name, len(o.data.polygons), f"faces laid out, {(black < .2).mean():.0%} of them black", round(lo, 3), round(hi, 3)); [q.select_set(q == o) for q in s.objects]; bpy.context.view_layer.objects.active = o
        for tag in ((when, "day") if room == "street" else (when,)):
            pics = {k_: bpy.data.images.new(f"{o.name} {k_}", size, size, float_buffer=True, alpha=False) for k_ in ("light", "paint")}
            for k_, kind, n in (("paint", "DIFFUSE", 2), ("light", "COMBINED", samples)):
                for m in {m for m in o.data.materials if m}:
                    N = m.node_tree.nodes; q = N.get("BAKE") or N.new("ShaderNodeTexImage"); q.name = "BAKE"; q.image = pics[k_]; N.active = q
                light.at(tag); c.samples = n; s.render.bake.use_pass_direct = s.render.bake.use_pass_indirect = k_ == "light"; s.render.bake.use_pass_color = True; bpy.ops.object.bake(type=kind, uv_layer="bake", margin=24, margin_type="EXTEND", use_clear=True)
            say(o.name, tag, "baked"); e = os.path.join(OUT_, f"{o.name}{' ' + tag if room == 'street' else ''}.exr"); clean(pics["light"], pics["paint"], e); develop(e, tag, up if tag == when else 0); [bpy.data.images.remove(q) for q in pics.values()]; say(o.name, tag, "saved")
        bpy.data.libraries.write(os.path.join(OUT_, o.name + ".blend"), {o}, compress=True)


if DO == "bake": bake()


# ---- Gravy ----

GRAVY = (ZONES["bar"][1], (.80, 1., 1.75))                                         # his exposure, and what is taken off red, green and blue: laid next to the still "gravys-bed"


def gravy(faces=240000, size=4096):
    """Run on the film file (pub.blend). A light copy of the finished Gravy for the browser: fewer faces, and on them a picture taken off the real one, strand by strand, in the light he has in the pub. The model itself is not touched."""
    t0 = time.time(); say = lambda *q: print("GRAVY", f"{time.time() - t0:.0f} s", *q, flush=True); s = scene; gpu(); s.render.engine = "CYCLES"; host = bpy.data.objects["Gravy, asleep"]; dg = bpy.context.evaluated_depsgraph_get(); high = []
    for inst in dg.object_instances:
        if inst.is_instance and inst.parent.original == host and inst.object.type == "MESH": high.append((inst.object.original.name, bpy.data.meshes.new_from_object(inst.object), inst.matrix_world.copy()))
    host.hide_render = True; real = []
    for n, me, M in high: o = bpy.data.objects.new("real " + n, me); s.collection.objects.link(o); o.matrix_world = M; real.append(o)
    say("the real one", [len(o.data.polygons) for o in real]); body = max(real, key=lambda o: len(o.data.polygons)); low = body.copy(); low.data = body.data.copy(); low.name = "Gravy, light"; s.collection.objects.link(low); m = low.modifiers.new("fewer", "DECIMATE"); m.ratio = faces / (len(low.data.polygons) * 2); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(low.evaluated_get(bpy.context.evaluated_depsgraph_get())); low.modifiers.clear(); low.data = me; me.name = "Gravy, light"; say("the light one", len(me.polygons))
    [me.attributes.remove(q) for q in list(me.attributes) if not q.is_required and not q.is_internal]; [me.uv_layers.remove(q) for q in list(me.uv_layers)]; me.shade_smooth(); me.uv_layers.new(name="bake"); bpy.context.view_layer.objects.active = low; [q.select_set(q == low) for q in s.objects]; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=.002, area_weight=.5); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, rotate_method="AXIS_ALIGNED", scale=True, margin_method="FRACTION", margin=1.5 / size, shape_method="AABB"); bpy.ops.object.mode_set(mode="OBJECT"); say("laid out")
    if apart(me, size): bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, rotate_method="AXIS_ALIGNED", scale=True, margin_method="FRACTION", margin=1.5 / size, shape_method="AABB"); bpy.ops.object.mode_set(mode="OBJECT"); say("nothing lies on itself")
    for q in s.objects:
        if q.type == "LIGHT" and q.light_linking.receiver_collection and q.light_linking.receiver_collection.name != "everything but Gravy": q.light_linking.receiver_collection = None      # his own lamp; the lamps of the pub are out while he is painted
    mat = bpy.data.materials.new("Gravy, picture"); mat.use_nodes = True; me.materials.clear(); me.materials.append(mat); s.render.bake.use_selected_to_active = True; s.render.bake.cage_extrusion = .02; s.render.bake.max_ray_distance = .05; s.render.bake.margin = 24; s.render.bake.view_from = "ABOVE_SURFACE"; c = s.cycles; c.max_bounces = 8; c.use_denoising = False; c.caustics_reflective = c.caustics_refractive = False; [q.select_set(q in real or q == low) for q in s.objects]; bpy.context.view_layer.objects.active = low; pics = {}
    for k_, kind, n in (("paint", "DIFFUSE", 4), ("light", "COMBINED", 160)): pics[k_] = bpy.data.images.new(k_, size, size, float_buffer=True, alpha=False); N = mat.node_tree.nodes; q = N.get("BAKE") or N.new("ShaderNodeTexImage"); q.name = "BAKE"; q.image = pics[k_]; N.active = q; light.at("evening"); [setattr(q, "hide_render", True) for q in s.objects if q.type == "LIGHT" and q.light_linking.receiver_collection and q.light_linking.receiver_collection.name == "everything but Gravy"]; host.hide_render = True; low.hide_render = False; c.samples = n; s.render.bake.use_pass_direct = s.render.bake.use_pass_indirect = k_ == "light"; s.render.bake.use_pass_color = True; s.render.bake.use_pass_glossy = False; bpy.ops.object.bake(type=kind, uv_layer="bake", margin=24, margin_type="EXTEND", use_clear=True, use_selected_to_active=True, cage_extrusion=.02, max_ray_distance=.05); say(k_)
    e = os.path.join(OUT_, "Gravy.exr"); clean(pics["light"], pics["paint"], e); develop(e, "evening", *GRAVY); low.data.transform(low.matrix_world); low.matrix_world = Matrix(); bpy.data.libraries.write(os.path.join(OUT_, "Gravy.blend"), {low}, compress=True); say("saved")


if DO == "gravy": gravy()


if DO == "develop":                                                         # after a change of the exposures: the pictures again, without the hour of baking. develop <out folder> [name,name]
    for f in sorted(os.listdir(OUT_)):
        n = f[:-4]; room = n.split(",")[0]
        if f.endswith(".exr") and n != "Scrappy" and (len(a) < 3 or room in a[2].split(",")): when = n.split(" ")[-1] if room == "street" else ZONES.get(room, ("evening",))[0]; develop(os.path.join(OUT_, f), when, *(GRAVY if n == "Gravy" else (ZONES.get(room, ("evening", .5))[1] if when == ZONES.get(room, ("evening",))[0] else 0,))); print("DEVELOP", n, flush=True)


# ---- for the browser ----

def same(a):
    """np.unique for rows of sixteen bytes, as two whole numbers each: the same answer, many times faster."""
    w = np.zeros((len(a), 8), np.uint16); w[:, :a.shape[1]] = a; q = w.view(np.uint64); o = np.lexsort((q[:, 1], q[:, 0])); s_ = q[o]; new = np.r_[True, (s_[1:] != s_[:-1]).any(1)]; inv = np.empty(len(a), np.int64); inv[o] = np.cumsum(new) - 1; return a[o[new]], inv


def pack():
    """Every room as plain numbers: sixteen bytes a corner (where it is, how it shines, where its colour is, which way it looks), then the triangles. Glass and flames get a colour a corner instead of a picture."""
    import glob, re; rooms = []; out = os.path.join(OUT_, "web"); os.makedirs(out, exist_ok=True); total = 0
    def numbers(o):
        me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles); tri = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("loops", tri); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); M = np.array(o.matrix_world); return me, tri, vi, co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    def shine(me):
        """In one number for every corner: rough (0-255), metal (0-3), the fine surface (0-3), fire."""
        mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt); Q = [surfaces.of(m.name) if m else dict(rough=.8, metal=0, touch=0, fire=0) for m in me.materials] or [dict(rough=.34, metal=0, touch=0, fire=0)]
        return np.repeat(np.array([round(q["rough"] * 255) << 8 | round(q["metal"] * 3) << 6 | q["touch"] << 4 | q["fire"] for q in Q], np.uint16)[np.minimum(mi, len(Q) - 1)], lt)
    def looks(me, M):
        """Which way it looks, folded flat (an eight-sided ball opened onto a square), in steps of half a degree so that it packs well."""
        n = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", n); n = n.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]); n /= np.abs(n).sum(1, keepdims=True) + 1e-9; q = n[:, :2].copy(); u = n[:, 2] < 0; q[u] = ((1 - np.abs(n[:, 1::-1])) * np.where(n[:, :2] >= 0, 1, -1))[u]; return (np.round((q * .5 + .5) * 255) * 257).astype(np.uint16)
    def box_(P): lo = P.min(0); size = np.maximum(P.max(0) - lo, 1e-4); return lo, size, np.round((P - lo) / size * 65535).astype(np.uint16)
    def save(name, meta, *parts):
        nonlocal total; f = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") + ".bin"; raw = b"".join(p.tobytes() for p in parts); open(os.path.join(out, f), "wb").write(raw); total += len(raw); rooms.append({**meta, "file": f, "bytes": len(raw)}); print("PACK", name, meta["corners"], "corners", meta["triangles"], "triangles", f"{len(raw) / 1e6:.1f} MB", flush=True)
    for f in sorted(glob.glob(os.path.join(OUT_, "*.blend"))):
        n = os.path.basename(f)[:-6]
        if "," not in n and not n.startswith(("leaf ", "Gravy")): continue
        with bpy.data.libraries.load(f, link=False) as (p, q): q.objects = p.objects
        o = q.objects[0]; me, tri, vi, P = numbers(o); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["bake"].uv.foreach_get("vector", uv); uv = np.clip(np.round(uv.reshape(-1, 2) * 65535), 0, 65535).astype(np.uint16); lo, size, Q = box_(P)
        if o.get("leaf"): h = np.array((*o["leaf"][:3],)); lo = lo - h
        a_ = np.zeros((len(vi), 8), np.uint16); a_[:, :3] = Q[vi]; a_[:, 3] = shine(me); a_[:, 4:6] = uv; a_[:, 6:] = looks(me, np.array(o.matrix_world)); a_, inv = same(a_); room = n.split(",")[0]; i = inv.ravel()[tri].astype(np.uint32)
        save(n, dict(name=n, room=room, kind="room", corners=len(a_), triangles=len(i) // 3, low=[round(float(q), 5) for q in lo], size=[round(float(q), 5) for q in size], picture=re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-"), **({"leaf": [float(q) for q in o["leaf"]]} if o.get("leaf") else {})), a_, i)
    if os.path.exists(os.path.join(OUT_, "Scrappy.blend")):                    # every piece in a box of its own
        with bpy.data.libraries.load(os.path.join(OUT_, "Scrappy.blend"), link=False) as (p, q): q.objects = p.objects
        o = q.objects[0]; names, gap = json.loads(o["pieces"]), o["gap"]; me, tri, vi, P = numbers(o); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["bake"].uv.foreach_get("vector", uv); tri = tri.reshape(-1, 3); g = np.round(P[vi[tri]].mean(1)[:, 1] / gap).astype(int); tri, g = tri[np.argsort(g, kind="stable")], np.sort(g, kind="stable"); a_ = np.zeros((len(vi), 8), np.uint16); a_[:, 3] = shine(me); a_[:, 4:6] = np.clip(np.round(uv.reshape(-1, 2) * 65535), 0, 65535); a_[:, 6:] = looks(me, np.array(o.matrix_world)); part = {}; chunks, idx, base = [], [], 0
        for w in np.unique(g): f = np.flatnonzero(g == w); l = tri[f].ravel(); lo, size, Q = box_(P[vi[l]] - (0, gap * w, 0)); b = a_[l].copy(); b[:, :3] = Q; b, inv = same(b); part[names[w]] = dict(start=int(f[0]) * 3, count=len(l), low=[round(float(q), 5) for q in lo], size=[round(float(q), 5) for q in size]); chunks.append(b); idx.append(inv.ravel() + base); base += len(b)
        i = np.concatenate(idx).astype(np.uint32); save("Scrappy", dict(name="Scrappy", kind="puppet", who="Scrappy", corners=base, triangles=len(i) // 3, picture="scrappy", parts=part), np.concatenate(chunks), i)
    with bpy.data.libraries.load(os.path.join(OUT_, "walk.blend"), link=False) as (p, q): q.objects = [n for n in p.objects if n.endswith((", glass", ", flames"))]
    for o in q.objects:
        me, tri, vi, P = numbers(o); nn = np.empty(len(vi) * 3, np.float32); me.corner_normals.foreach_get("vector", nn); mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt); col = []
        for m in me.materials:
            c = [int(float(q)) for q in (re.search(r"\(([\d., ]+)\)", m.name) or re.search(r"\((.*)\)", "(236, 240, 238)")).group(1).split(",")[:3]]; w = m.name.split(" ")[0]; col.append((*c, (250 if "(255, 236, 200)" in m.name else {"pane": 26, "net": 90, "hologram": 170, "water": 110}.get(w, 20)) if o.name.endswith("glass") else 255)); print("PACK glass", o.name, m.name, col[-1])
        c = np.array(col, np.uint8)[np.repeat(mi, lt)]; strong = c[:, :3].max(1).astype(int) - c[:, :3].min(1) > 60; c[strong, 3] = np.maximum(c[strong, 3], 150); lo, size, Q = box_(P); a_ = np.zeros(len(vi), np.dtype([("p", np.uint16, 4), ("n", np.int8, 4), ("c", np.uint8, 4)])); a_["p"][:, :3] = Q[vi]; a_["n"][:, :3] = np.round(nn.reshape(-1, 3) * 127); a_["c"] = c; u, inv = np.unique(a_, return_inverse=True); i = inv.ravel()[tri].astype(np.uint32)
        save(o.name, dict(name=o.name, room=o.name.split(",")[0], kind=o.name.split(", ")[1], corners=len(u), triangles=len(i) // 3, low=[round(float(q), 5) for q in lo], size=[round(float(q), 5) for q in size]), u, i)
    json.dump(rooms, open(os.path.join(out, "rooms.json"), "w"), separators=(",", ":")); w = json.load(open(os.path.join(OUT_, "ways.json"))); cells = np.array([(i, j, round(g * 1000)) for i, j, g in w["cells"]], np.int16); open(os.path.join(out, "ways.bin"), "wb").write(cells.tobytes()); print("PACK all", f"{total / 1e6:.1f} MB", sum(q["triangles"] for q in rooms), "triangles")


def few_gravy(faces=5000):
    """Gravy for the simple house: the light copy of him with far fewer faces, each in one colour taken off his picture, with the mark (3) that tells the page to let him breathe. Triangles, colours."""
    with bpy.data.libraries.load(os.path.join(OUT_, "Gravy.blend")) as (p, q): q.objects = p.objects
    o = q.objects[0]; scene.collection.objects.link(o); m = o.modifiers.new("fewer", "DECIMATE"); m.ratio = faces / (len(o.data.polygons) * 2); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.calc_loop_triangles(); M = np.array(o.matrix_world); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; n = len(me.loop_triangles); v, l = np.empty(n * 3, np.int32), np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("vertices", v); me.loop_triangles.foreach_get("loops", l); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["bake"].uv.foreach_get("vector", uv)
    im = bpy.data.images.load(os.path.join(OUT_, "Gravy.png")); w, h = im.size; px = np.empty(w * h * im.channels, np.float32); im.pixels.foreach_get(px); px = px.reshape(h, w, -1)[..., :3]; t = uv.reshape(-1, 2)[l].reshape(-1, 3, 2); k = np.random.default_rng(1).dirichlet((1, 1, 1), 24); at = np.einsum("sc,fcd->fsd", k, t); c = px[np.clip((at[..., 1] * h).astype(int), 0, h - 1), np.clip((at[..., 0] * w).astype(int), 0, w - 1)].mean(1); c = np.clip(c * 1.25, 0, 1)      # a little lighter: the page shades him once more
    bpy.data.objects.remove(o); return co[v].reshape(-1, 3, 3), np.c_[np.round(c * 255 / 6) * 6, np.full(n, 3)].clip(0, 255).astype(np.uint8)


def simple():
    """The simple house (build.py with "simple") as one small file: where, which colour, and that is all. Sorted by room, so the page draws only the rooms one can see into."""
    import re; D_, mats, leaves = gather(bpy.context.evaluated_depsgraph_get()); V, L, S, U, NN, RN, MI, LEAF, KIND = D_; start = np.r_[0, np.cumsum(S)[:-1]]; Q = [surfaces.of(m) for m in mats]; lost = [m for m, q in zip(mats, Q) if not q["known"]]; lost and print("SIMPLE no colour for", lost)
    see = np.array([m.startswith(THIN) for m in mats])[MI]; ce = np.add.reduceat(V[L], start) / S[:, None]; n = np.add.reduceat(NN, start); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; at_ = ce + n * .05; q = (n[:, 1] > .5) & (ce[:, 1] > -OUT) & (ce[:, 1] < 0); at_[q, 1] = .05; q = (n[:, 0] < -.5) & (ce[:, 0] > W) & (ce[:, 0] < W + OUT); at_[q, 0] = W - .05
    group = np.where(LEAF >= 0, len(NAMES) + LEAF, zone(at_)); f = np.flatnonzero(~see); f = f[np.argsort(group[f], kind="stable")]; tris, whose = [], []
    for s in np.unique(S[f]): g = f[S[f] == s]; k = np.array([(0, i, i + 1) for i in range(1, s - 1)]); tris.append((start[g][:, None, None] + k[None]).reshape(-1, 3)); whose.append(np.repeat(g, s - 2))
    tris, whose = np.concatenate(tris), np.concatenate(whose); o = np.argsort(group[whose], kind="stable"); tris, whose = tris[o], whose[o]; P = V[L[tris]]; flat = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > 1e-8; tris, whose, P = tris[flat], whose[flat], P[flat]
    rgb = np.array([(*q["colour"], 255 if q["lit"] else 254 if q["fire"] else 0) for q in Q], np.uint8)[MI[whose]]; G = group[whose]
    if os.path.exists(os.path.join(OUT_, "Gravy.blend")): T_, c_ = few_gravy(); P = np.concatenate([P, T_]); rgb = np.concatenate([rgb, c_]); G = np.r_[G, np.full(len(T_), NAMES.index("bar"))]; o = np.argsort(G, kind="stable"); P, rgb, G = P[o], rgb[o], G[o]
    a_ = np.zeros((len(P) * 3, 6), np.uint16); part = {}
    for g in np.unique(G):                                                   # every part is measured in a box of its own, otherwise a teaspoon would get the accuracy of the whole street
        k = np.flatnonzero(G == g); q = P[k].reshape(-1, 3); lo = q.min(0); size = np.maximum(q.max(0) - lo, 1e-4); r = np.repeat(k * 3, 3) + np.tile([0, 1, 2], len(k)); a_[r, :3] = np.round((q - lo) / size * 65535); a_[r, 3] = g; leaf = g - len(NAMES); hinge = np.array(leaves[leaf][:3]) if leaf >= 0 else 0; part[NAMES[g] if leaf < 0 else f"leaf {leaf}"] = dict(start=int(k[0]) * 3, count=len(k) * 3, low=[round(float(w), 5) for w in lo - hinge], size=[round(float(w), 5) for w in size], **({"leaf": list(leaves[leaf])} if leaf >= 0 else {}))
    a_[:, 4:6] = np.ascontiguousarray(np.repeat(rgb, 3, 0)).view(np.uint16); a_, inv = same(a_); i = inv.ravel().astype(np.uint32); out = os.path.join(OUT_, "web"); os.makedirs(out, exist_ok=True); open(os.path.join(out, "simple.bin"), "wb").write(a_.tobytes() + i.tobytes())
    json.dump(dict(name="simple", kind="simple", file="simple.bin", corners=len(a_), triangles=len(i) // 3, parts=part), open(os.path.join(out, "simple.json"), "w")); print("SIMPLE", len(a_), "corners", len(i) // 3, "triangles", {n: q["count"] // 3 for n, q in part.items()}, flush=True)


# ---- Scrappy, who moves ----

def puppet():
    """Every piece of Scrappy, and every state of a burger, laid out far from the others and painted in the light of an overcast sky: its colours, and a shade in every corner. The page adds the light of the place where he is. With "simple": the same pieces in one colour a face."""
    import kit as k, stuff as s, scrappy, act; plain = len(a) > 2 and a[2] == "simple"; k.LIGHT, k.SIMPLE = True, plain; s.FINE[0] = not plain; s.RELIEF[0] = False; say = lambda *q: print("PUPPET", *q, flush=True); [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; k.room("shop window")
    scrappy.parts(); scrappy.face_part("looks"); used = {n for i in range(0, act.made()["n"], 3) for n, _ in act.frame(i)["parts"] if not n.startswith("scrappy head")}; names = [*sorted(used), "scrappy head, looks", *act.KINDS]; GAP = 2.4; [k.place(n, Matrix.Translation((0, GAP * i, 0))) for i, n in enumerate(names)]; bpy.context.view_layer.update()
    D_, mats, _ = gather(bpy.context.evaluated_depsgraph_get()); V, L, S, U, NN, RN, MI = D_[:7]; start = np.r_[0, np.cumsum(S)[:-1]]; which = np.round(V[L[start], 1] / GAP).astype(int); face = np.array([m.startswith("lcd panel") or m.startswith("dark screen") for m in mats])[MI]; pane = np.array([m.startswith("pane of the screen") for m in mats])[MI]; smile = np.array([m.startswith("smile light") for m in mats])[MI]; keep = ~face & ~pane & ~smile; say(len(names), "pieces", int(S[keep].sum() - 2 * keep.sum()), "triangles")
    web_ = os.path.join(OUT_, "web"); os.makedirs(web_, exist_ok=True); part_of = lambda o: np.round(np.array([q.center.y for q in o.data.polygons]) / GAP).astype(int)
    if plain:
        Q = [surfaces.of(m) for m in mats]; lost = [m for m, q in zip(mats, Q) if not q["known"]]; lost and say("no colour for", lost); o = mesh_of("Scrappy, simple", D_, keep, mats); me = o.data; me.calc_loop_triangles(); tri = np.array([q.vertices for q in me.loop_triangles], int); poly = np.array([q.polygon_index for q in me.loop_triangles], int); w = part_of(o)[poly]; mi = np.array([q.material_index for q in me.polygons], int)[poly]; co = np.array([q.co for q in me.vertices], float); rgb = np.array([(*surfaces.of(m.name)["colour"], 255 if surfaces.of(m.name)["lit"] else 0) for m in me.materials], np.uint8)[mi]; od = np.argsort(w, kind="stable"); tri, w, rgb = tri[od], w[od], rgb[od]; a_ = np.zeros((len(tri) * 3, 6), np.uint16); part = {}
        for g in np.unique(w): i = np.flatnonzero(w == g); P = co[tri[i]].reshape(-1, 3) - (0, GAP * g, 0); lo = P.min(0); size = np.maximum(P.max(0) - lo, 1e-4); r_ = np.repeat(i * 3, 3) + np.tile([0, 1, 2], len(i)); a_[r_, :3] = np.round((P - lo) / size * 65535); a_[r_, 3] = g; part[names[g]] = dict(start=int(i[0]) * 3, count=len(i) * 3, low=[round(float(q), 5) for q in lo], size=[round(float(q), 5) for q in size])
        a_[:, 4:6] = np.ascontiguousarray(np.repeat(rgb, 3, 0)).view(np.uint16); a_, inv = same(a_); i = inv.ravel().astype(np.uint32); open(os.path.join(web_, "scrappy-simple.bin"), "wb").write(a_.tobytes() + i.tobytes()); json.dump(dict(name="Scrappy, simple", kind="simple", who="Scrappy", file="scrappy-simple.bin", corners=len(a_), triangles=len(i) // 3, parts=part), open(os.path.join(web_, "scrappy-simple.json"), "w")); return say("simple", len(i) // 3, "triangles")
    o = mesh_of("Scrappy, all", D_, keep, mats); SIZE[o.name] = 2048; gpu(); c = scene.cycles; scene.render.engine = "CYCLES"; c.use_denoising = False; c.max_bounces = 4; c.samples = 128; w = bpy.data.worlds.new("overcast"); scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.; say("laid out", spread(o)); [q.select_set(q == o) for q in scene.objects]; bpy.context.view_layer.objects.active = o; pics = {}
    for q in list(scene.objects):
        if q != o: bpy.data.objects.remove(q)
    for k_, kind, n in (("paint", "DIFFUSE", 4), ("light", "COMBINED", 192)):
        pics[k_] = bpy.data.images.new(k_, 2048, 2048, float_buffer=True, alpha=False)
        for m in {m for m in o.data.materials if m}: N = m.node_tree.nodes; q = N.get("BAKE") or N.new("ShaderNodeTexImage"); q.name = "BAKE"; q.image = pics[k_]; N.active = q
        c.samples = n; b = scene.render.bake; b.use_pass_direct = b.use_pass_indirect = k_ == "light"; b.use_pass_color = True; b.view_from = "ABOVE_SURFACE"; bpy.ops.object.bake(type=kind, uv_layer="bake", margin=16, margin_type="EXTEND", use_clear=True); say(k_)
    e = os.path.join(OUT_, "Scrappy.exr"); clean(pics["light"], pics["paint"], e); done = bpy.data.images.load(e); done.colorspace_settings.name = "Linear Rec.709"; scene.view_settings.view_transform = "Standard"; scene.view_settings.look = "None"; scene.view_settings.exposure = 0; scene.render.image_settings.file_format = "PNG"; scene.render.image_settings.color_mode = "RGB"; scene.render.image_settings.color_depth = "8"; done.save_render(e[:-4] + ".png", scene=scene)
    o["pieces"] = json.dumps(names); o["gap"] = GAP; bpy.data.libraries.write(os.path.join(OUT_, "Scrappy.blend"), {o}, compress=True)
    out = []                                                                   # the screen and the pane over it, a few triangles each
    for m in (face, pane): f = mesh_of("screen", D_, m, mats); me = f.data; me.calc_loop_triangles(); uv = me.uv_layers["m"].uv if "m" in me.uv_layers else me.uv_layers[0].uv; g = names.index("scrappy head, looks"); l = [i for q in me.loop_triangles for i in q.loops]; nn = [me.corner_normals[i].vector for i in l]; co = [me.vertices[me.loops[i].vertex_index].co - Vector((0, GAP * g, 0)) for i in l]; out.append(dict(at=[round(float(v), 5) for q in co for v in q], uv=[round(float(v), 4) for i in l for v in uv[i].vector], up=[round(float(v), 3) for q in nn for v in q]))
    rows, what = act.track(); open(os.path.join(web_, "round.bin"), "wb").write(np.diff(rows, axis=0, prepend=np.zeros((1, rows.shape[1]), np.int16)).astype(np.int16).T.tobytes()); json.dump(dict(what, face=out[0], pane=out[1]), open(os.path.join(web_, "round.json"), "w"), separators=(",", ":")); say("saved", rows.shape)


def lamps():
    """The light along his way: small grey cubes at the height of his drum and of his head, baked like the rooms and gone again. Every cube tells how bright it is from six sides."""
    import act; gpu(); m = act.made(); spots = []
    for i in range(m["n"]):
        x, y = float(m["x"][i * 8]), float(m["y"][i * 8])
        if all(math.hypot(x - p, y - q) > .26 for p, q in spots): spots.append((x, y))
    n = len(spots) * 2; side = math.ceil(math.sqrt(n * 6)); px = 8; V, F, uv = [], [], []; h = .05; FACES = [((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, -1, 0), (0, 0, 1)), ((0, 1, 0), (-1, 0, 0), (0, 0, 1)), ((0, -1, 0), (1, 0, 0), (0, 0, 1)), ((0, 0, 1), (1, 0, 0), (0, 1, 0)), ((0, 0, -1), (-1, 0, 0), (0, 1, 0))]
    for c, (x, y, z) in enumerate((x, y, z) for x, y in spots for z in (.55, 1.38)):
        for f, (d, u, v) in enumerate(FACES):
            j = c * 6 + f; d, u, v = (Vector(q) * h for q in (d, u, v)); o = Vector((x, y, z)) + d; b = len(V); V += [o - u - v, o + u - v, o + u + v, o - u + v]; F.append((b, b + 1, b + 2, b + 3)); s_, t_ = j % side, j // side; uv += [((s_ + p) / side, (t_ + q) / side) for p, q in ((0, 0), (1, 0), (1, 1), (0, 1))]
    me = bpy.data.meshes.new("cubes"); me.from_pydata(V, [], F); q = me.uv_layers.new(name="bake"); q.data.foreach_set("uv", np.array(uv, np.float32).ravel()); g = bpy.data.materials.new("grey"); g.use_nodes = True; g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.5, .5, .5, 1); g.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.; g.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.; me.materials.append(g); o = bpy.data.objects.new("cubes", me); scene.collection.objects.link(o)
    for q in scene.objects:
        if q.type == "MESH" and q.name.endswith((", glass", ", flames")): q.hide_render = q.name.endswith("glass")
        q.select_set(q == o)
    bpy.context.view_layer.objects.active = o; im = bpy.data.images.new("cubes", side * px, side * px, float_buffer=True, alpha=False); N = g.node_tree.nodes; q = N.new("ShaderNodeTexImage"); q.image = im; N.active = q; scene.render.engine = "CYCLES"; c = scene.cycles; c.samples = 512; c.max_bounces = 8; c.diffuse_bounces = 5; c.use_denoising = False; c.sample_clamp_indirect = 5; light.at("evening"); b = scene.render.bake; b.use_pass_direct = b.use_pass_indirect = b.use_pass_color = True; bpy.ops.object.bake(type="COMBINED", uv_layer="bake", margin=0, use_clear=True); e = os.path.join(OUT_, "web", "lamps.exr"); im.filepath_raw = e; im.file_format = "OPEN_EXR"; im.save(); got = {}
    q = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(q); E = q.reshape(side, px, side, px, -1)[:, 1:-1, :, 1:-1, :3].mean((1, 3)).reshape(-1, 3) * 2      # how much light falls there; the cubes give back half of it
    rows = [[round(x, 3), round(y, 3), *[round(float(v) * 2 ** (light.EXPOSURE["evening"] + ZONES["bar" if y < SALOON + .075 else "kitchen"][1]), 4) for v in E[i * 12:i * 12 + 12].ravel()]] for i, (x, y) in enumerate(spots)]
    json.dump(dict(places=rows, film=film_stock()), open(os.path.join(OUT_, "web", "lamps.json"), "w"), separators=(",", ":")); print("LAMPS", len(rows), "places, brightest", max(max(q[2:]) for q in rows), flush=True)


def film_stock(n=24, lo=-10., hi=6.):
    """What the camera film makes of every colour of light, as a small cube of colours, so that what moves in the browser is exposed like the baked rooms. Steps in stops, from lo to hi."""
    import base64
    v = 2. ** np.linspace(lo, hi, n); B, G, R = np.meshgrid(v, v, v, indexing="ij"); q = np.stack([R, G, B, np.ones_like(R)], -1).reshape(n, n * n, 4).astype(np.float32); im = bpy.data.images.new("film", n * n, n, float_buffer=True, alpha=False); im.colorspace_settings.name = "Linear Rec.709"; im.pixels.foreach_set(q.ravel()); im.update(); s = scene; e = os.path.join(OUT_, "web", "film.png")
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = 0; s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGB"; s.render.image_settings.color_depth = "8"; im.save_render(e, scene=s); d = bpy.data.images.load(e); p = np.empty(len(d.pixels), np.float32); d.pixels.foreach_get(p); p = np.round(p.reshape(-1, d.channels)[:, :3] * 255).astype(np.uint8); os.remove(e)
    return dict(cells=n, lo=lo, hi=hi, data=base64.b64encode(p.tobytes()).decode())


if DO == "puppet": puppet()
if DO == "lamps": lamps()
if DO == "pack": pack()
if DO == "simple": simple()
