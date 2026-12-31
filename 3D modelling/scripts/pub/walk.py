# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The pub for the browser. The same house as in the pictures: this takes the file that build.py made with "light", keeps what a visitor can see, and bakes the light of the film version into pictures.

    Blender -b light.blend --python walk.py -- see|again <out folder> 0/8      what a visitor can see, one eighth of the work. With known.npz of the last house in the folder only what changed is looked at
    Blender -b light.blend --python walk.py -- ready <out folder>              which faces belong to which room, where one can walk: walk.blend, ways.json
    Blender -b walk.blend  --python walk.py -- bake <out folder> [room,room] [samples, 96] [4: a draft, a quarter of the size]   the light, one or two pictures for each room
    Blender -b --factory-startup --python walk.py -- develop <out folder> [room,room]   the pictures again with other exposures
    Blender -b --factory-startup --python walk.py -- pack <out folder>    the rooms as plain numbers for the page (web.py does the rest)
"""
import json, math, os, random, sys, time
import bpy, numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import light
from plan import *

a = sys.argv[sys.argv.index("--") + 1:]; DO, OUT_ = a[0], os.path.abspath(a[1]); os.makedirs(OUT_, exist_ok=True); C, F, A = Z["cellar"], Z["rooms"], Z["attic"]; scene = bpy.context.scene; light.pictures(); K_, N_ = (int(q) for q in a[2].split("/")) if DO in ("see", "again") else (0, 1)
# room: time of day, exposure, how many pictures for its walls and for its things, texels
ZONES = {"bar": ("evening", .25, 1, 1), "back": ("evening", .3, 1, 0), "hall": ("evening", 1.9, 1, 0), "toilets": ("evening", .5, 1, 0), "kitchen": ("evening", .15, 1, 1), "workshop": ("evening", .35, 1, 1), "beer": ("evening", .8, 1, 0), "miko": ("day", .15, 1, 0), "theirs": ("day", .15, 1, 0), "corridor": ("day", .8, 1, 0), "attic": ("day", 1.9, 1, 0), "street": ("evening", .65, 1, 0)}
NAMES = list(ZONES); DROP = ("earth", "cut edges", "street, city")            # nobody sees the earth; the towers are drawn by the page


def zone(p):
    """Which room a point is in (as an array of numbers)."""
    x, y, z = p.T; r = np.full(len(p), NAMES.index("street")); inside = (x > -.9) & (x < W + .06) & (y > -.06) & (y < D + .06); put = lambda m, n: r.__setitem__(m, NAMES.index(n))
    c = inside & (z < -.30); put(c & (y < SALOON + .3), "workshop"); put(c & (y >= SALOON + .3), "beer"); g = inside & (z >= -.30) & (z < F - .16); put(g & (y < SALOON + .075), "bar"); q = g & (y >= SALOON + .075); put(q & (x >= 5.62), "kitchen"); put(q & (x < 5.62), "hall"); put(q & (x < 3.375) & (y < 11.575), "back"); put(q & (x < 3.375) & (y >= 11.575), "toilets")
    u = inside & (z >= F - .16) & (z < A - .13) & (y < WING); put(u, "corridor"); put(u & (y < 5.675) & (x < 5.475), "miko"); put(u & (y < 5.675) & (x >= 5.475), "theirs"); put(inside & (z >= A - .13) & (y < HOUSE) & (z < A + 3.4), "attic"); return r


# ---- where one can walk ----

STEP = .07
ROAD = -7.4                                                                  # as far as one may step back from the front of the house


def ways(dg, solid_leaf):
    """From the front door outwards, a small step at a time: is there a floor, is there room for the head, is nothing in the way?"""
    cast = lambda p, d, far: scene.ray_cast(dg, p, d, distance=far); down = Vector((0, 0, -1)); round_ = [Vector((math.cos(i * math.pi / 4), math.sin(i * math.pi / 4), 0)) for i in range(8)]; seen = {}; todo = []
    def stand(x, y, z):
        h, p, n, _, o, _ = cast(Vector((x, y, z + .42)), down, .80)
        if not h or n.z < .5: return None
        f = p.z
        if cast(Vector((x, y, f + .40)), Vector((0, 0, 1)), 1.30)[0]: return None
        for up in (.34, .80, 1.35):
            if any(cast(Vector((x, y, f + up)), d, .19)[0] for d in round_): return None
        return f
    for x, y, z in ((5.0, 2.2, 0), (3.3, 6.4, F), (8.0, 2.0, F), (5.5, 1.5, C), (2.1, 11, C), (2.6, 3.0, F), (6.6, 5.4, A), (4.4, 3.4, A), (7.6, 3.4, A)):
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
    return [(i, j, g) for (i, j, _), g in seen.items() if not (4.3 < i * STEP < 4.8 and -1.08 < j * STEP < -.6 and abs(g) < .5)]      # not the gap behind the open front door: everybody would walk into it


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
        if host.startswith(DROP): continue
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


def words(ce, tn):
    """Every face as one number: where its middle is, to the millimetre, and which way it looks."""
    p = np.round(ce.astype(np.float64) * 1000).astype(np.int64) + 32768; far = ((p < 0) | (p > 65535)).any(1); q = np.round(tn * 4).astype(np.int64) + 4; w = np.zeros(len(p), np.int64)
    for v, bits in ((p[:, 0], 16), (p[:, 1], 16), (p[:, 2], 16), (q[:, 0], 4), (q[:, 1], 4), (q[:, 2], 4)): w = (w << bits) + np.clip(v, 0, 2 ** bits - 1)
    return w, far


def remember(ce, tn, seen, again):
    """What was seen this time, for the next house: known.npz."""
    w, _ = words(ce, tn); o = np.argsort(w, kind="stable"); w = w[o]; first = np.flatnonzero(np.r_[True, w[1:] != w[:-1]]); np.savez_compressed(os.path.join(OUT_, "known.npz"), step=np.diff(w[first], prepend=0).view(np.uint8).reshape(-1, 8).T, seen=np.maximum.reduceat(seen[o], first), again=np.maximum.reduceat(again[o], first))


def known(ce, tn):
    """What the last house already told us. A face that is where it was keeps its answer. New are the others, and those hidden near a place where something went away: they may have come to light."""
    f = os.path.join(OUT_, "known.npz"); n = len(ce)
    if not os.path.exists(f): return np.ones(n, bool), np.zeros(n, np.uint8), np.zeros(n, np.uint8)
    d = np.load(f); old = np.cumsum(np.ascontiguousarray(d["step"].T).view(np.int64).ravel()); w, far = words(ce, tn); i = np.minimum(np.searchsorted(old, w), len(old) - 1); hit = (old[i] == w) & ~far; seen, again = (np.where(hit, d[q][i], 0).astype(np.uint8) for q in ("seen", "again"))
    gone = old[~np.isin(old, w)]; cell = lambda p: (np.floor(p / .5).astype(np.int64) + 200) @ np.array((1000000, 1000, 1)); at = np.unique(np.stack([(gone >> b & 65535) - 32768 for b in (44, 28, 12)], 1) // 250, axis=0) * .25 + .125; near = np.unique(np.concatenate([cell(at + np.array((x, y, z)) * .5) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)])) if len(at) else np.zeros(0, np.int64)
    return ~hit | (seen + again == 0) & np.isin(cell(ce), near), seen, again


def ready():
    t0 = time.time(); say = lambda *q: print("WALK", f"{time.time() - t0:.0f} s", *q, flush=True); dg = bpy.context.evaluated_depsgraph_get(); D_, mats, leaves = gather(dg); V, L, S, U, NN, RN, MI, LEAF, KIND = D_; say("faces", len(S), "materials", len(mats), "doors", leaves)
    see = np.array([m.startswith(("pane ", "net ", "lens ", "bell jar ", "water glass ", "water ", "hologram", "thin glass")) for m in mats])[MI]; fire = np.array([m.startswith("flame") for m in mats])[MI]
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type in ("MESH", "FONT", "CURVE")]; solid = mesh_of("solid", D_, ~see & ~fire & (LEAF < 0), mats); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); say("one solid house")
    way = os.path.join(OUT_, "ways.json"); W_ = ways(dg, None) if DO == "ways" else [tuple(q) for q in json.load(open(way))["cells"]]; say("steps one can take", len(W_)); G = np.array(W_); P = np.stack([G[:, 0] * STEP, G[:, 1] * STEP, G[:, 2]], 1); DO == "ways" and json.dump(dict(step=STEP, cells=[[int(i), int(j), round(float(g), 3)] for i, j, g in W_], leaves=leaves), open(way, "w"), separators=(",", ":")); zz = zone(P + (0, 0, 1.)); say({n: int((zz == i).sum()) for i, n in enumerate(NAMES)})
    if DO == "ways": return
    # what can be seen from there
    start = np.r_[0, np.cumsum(S)[:-1]]; ce = np.add.reduceat(V[L], start) / S[:, None]; fn = np.add.reduceat(NN, start); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-9; a3, b3, c3, d3 = (V[L[start + np.minimum(i, S - 1)]] for i in range(4)); tn = np.where((S == 4)[:, None], np.cross(c3 - a3, d3 - b3), np.cross(b3 - a3, c3 - a3)); size = np.linalg.norm(tn, axis=1) * .5; tn /= np.linalg.norm(tn, axis=1, keepdims=True) + 1e-12
    Z_ = zone(ce + tn * .05); rr = np.random.default_rng(1); eyes = []
    for i, n in enumerate(NAMES):
        q = P[zz == i]; m = min(len(q), {"street": 900, "bar": 500, "workshop": 420, "kitchen": 420}.get(n, 240)); eyes.append(q[rr.choice(len(q), m, replace=False)] + np.stack([np.zeros(m), np.zeros(m), rr.uniform(.95, 1.75, m)], 1))
    eyes = np.concatenate(eyes); outside = np.flatnonzero(zone(eyes) == NAMES.index("street")); say("eyes", len(eyes), "of them outside", len(outside)); from mathutils.kdtree import KDTree; kd = KDTree(len(eyes)); [kd.insert(e, i) for i, e in enumerate(eyes)]; kd.balance(); level = np.digitize(eyes[:, 2], (-.3, F - .1, A - .1)); near = {}; lev = {l: np.flatnonzero(level == l) for l in range(4)}
    cand = {}; key = np.floor(ce / .5).astype(int); order = np.lexsort(key.T); ok = np.zeros(len(S), np.uint8); cast = scene.ray_cast; last = None; r2 = np.random.default_rng(2)
    big = size > .006; everywhere = np.arange(len(eyes))
    order_ = order; ask, had, had2 = known(ce, tn) if DO in ("see", "again") else (None,) * 3; order = order[ask[order]] if DO == "see" else order[:0]; order = order[(np.arange(len(order)) // 2000) % N_ == K_]
    if DO == "see": say("to look at", int(ask.sum()), "of", len(ask))
    free = lambda p, n, e: (lambda v: v @ n > .004 and not cast(dg, p + n * .003, v / float(np.sqrt(v @ v)), distance=float(np.sqrt(v @ v)) - .01)[0])(e - p)
    def spots(i):                                                            # a wall is seen past a cupboard as well: many places on a big face, one on a small one
        q = V[L[start[i]:start[i] + S[i]]]
        for _ in range(min(90, 4 + int(size[i] * 60))): j = int(r2.integers(1, len(q) - 1)); u, v = r2.random(2); u, v = (1 - u, 1 - v) if u + v > 1 else (u, v); yield q[0] + (q[j] - q[0]) * (.02 + .96 * u) + (q[j + 1] - q[0]) * (.02 + .96 * v) * .98
    for c, i in enumerate(order):
        kk = tuple(key[i])
        if kk != last:
            last = kk; m = (np.array(kk) + .5) * .5; ids = [q[1] for q in kd.find_n(m, 26)]; out_ = not (-.1 < m[0] < W + .1 and -.1 < m[1] < D + .1); far = outside if out_ else np.concatenate([lev[l] for l in sorted({int(np.digitize(m[2] + q, (-.3, F - .1, A - .1))) for q in (-.45, .45)})]); ids += list(r2.choice(far, min(len(far), 60), replace=False)) if len(far) else []; E = eyes[ids]
        p = ce[i]; d = E - p; h = d @ tn[i]
        for side in (1, -1):                                                 # 1: seen from the front. 2: only from behind, so it was made inside out and gets turned
            n = tn[i] * side
            for j in np.flatnonzero(h * side > .004):
                v = d[j]; L_ = float(np.sqrt(v @ v))
                if not cast(dg, p + n * .003, v / L_, distance=L_ - .01)[0]: ok[i] = 1 if side > 0 else 2; break
            if big[i] and not ok[i] and any(free(q, n, eyes[e]) for q in spots(i) for e in (*[q_[1] for q_ in kd.find_n(q, 5)], *r2.choice(everywhere, 9))): ok[i] = 1 if side > 0 else 2
            if ok[i]: break
        if c % 50000 == 0: say("looked at", c, "seen", int((ok > 0).sum()), "inside out", int((ok == 2).sum()))
    if DO == "see": ok = np.where(ask, ok, had); np.save(os.path.join(OUT_, f"seen-{K_}.npy"), ok); say("slice", K_, int((ok > 0).sum()), "of", len(order)); return
    import glob; ok = was = np.max([np.load(q) for q in glob.glob(os.path.join(OUT_, "seen-*.npy"))], axis=0); wrong = ok == 2; ok = ok > 0; say("seen", int(ok.sum()), "of", len(ok), "turned", int(wrong.sum()))
    lp = np.repeat(ok, S); touched = np.zeros(len(V), bool); touched[L[lp]] = True; way_ = np.zeros(len(V), np.int32); np.add.at(way_, L[lp], np.where(np.repeat(wrong, S)[lp], 1, -1)); hole = ~ok & np.logical_and.reduceat(touched[L], start); wrong |= hole & (np.add.reduceat(way_[L], start) > 0); ok |= hole; say("holes closed", int(hole.sum()))      # a face between faces that are seen was only missed
    # a face that looks the other way than all its neighbours was seen through a crack from behind: it goes with the neighbours
    vault = np.array([m.startswith("brick, cellar") for m in mats])[MI] & (ce[:, 2] > Z["cellar"] + 1.4) & (ce[:, 2] < -.2) & (ce[:, 0] > 0) & (ce[:, 0] < W) & (ce[:, 1] > 0) & (ce[:, 1] < 13.9) & (np.abs(tn[:, 2]) > .05); ok |= vault
    same = np.unique(np.round(V / 2e-4).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); every, whose = same[L], np.repeat(np.arange(len(S)), S); more, fold = np.zeros(len(S), bool), np.zeros(len(S), bool); back = wrong.copy()
    for _ in range(3):                                                       # the corner of a note, the hem of a shirt: small faces that go on from one that is seen are looked at again, from many more places
        have = ok | more; w_ = np.repeat(have, S); n_ = np.repeat(tn * np.where(back, -1., 1.)[:, None], S, axis=0); at_ = np.stack([np.bincount(every[w_], n_[w_, q], same.max() + 1) for q in range(3)], 1); at_ /= np.linalg.norm(at_, axis=1, keepdims=True) + 1e-9; hit = np.abs(at_).sum(1) > .1; h_ = np.stack([np.bincount(whose, at_[every, q], len(S)) for q in range(3)], 1); num = np.bincount(whose, hit[every], len(S)); d_ = (h_ * tn).sum(1) / np.maximum(num, 1)
        new = ~have & (size < .02) & (num > 0); back |= new & (d_ < 0); fold |= new & (np.abs(d_) < .5); more |= new
    if DO == "again":
        crowd = P[r2.choice(len(P), min(len(P), 16000), replace=False)]; crowd = crowd + np.stack([np.zeros(len(crowd)), np.zeros(len(crowd)), r2.uniform(.95, 1.75, len(crowd))], 1); kd = KDTree(len(crowd)); [kd.insert(e, i) for i, e in enumerate(crowd)]; kd.balance(); last = None; found = np.zeros(len(S), np.uint8); mine = order_[(more & ask)[order_]]
        for i in mine[(np.arange(len(mine)) // 500) % N_ == K_]:
            if tuple(key[i]) != last: last = tuple(key[i]); E = crowd[[q[1] for q in kd.find_n((key[i] + .5) * .5, 150)][::-1]]
            rim = V[L[start[i]:start[i] + S[i]]]
            for side in ((-1, 1) if back[i] else (1, -1))[:2 if fold[i] else 1]:      # in a crease the neighbours do not say which side is the front
                n = tn[i] * side
                for q, each in ((ce[i], 1), *((ce[i] + (c - ce[i]) * .85, 3) for c in rim)):
                    p = q + n * .003; d = E[::each] - p
                    for v in d[d @ n > .004]:
                        L_ = float(np.sqrt(v @ v))
                        if not cast(dg, p, v / L_, distance=L_ - .01)[0]: found[i] = 1 if side > 0 else 2; break
                    if found[i]: break
                if found[i]: break
        found = np.where(ask, found, had2); np.save(os.path.join(OUT_, f"again-{K_}.npy"), found); say("slice", K_, int((found > 0).sum()), "seen after all"); return
    found = np.max([np.load(q) for q in glob.glob(os.path.join(OUT_, "again-*.npy"))], axis=0); remember(ce, tn, was, found); ok |= found > 0; wrong |= found == 2; say("looked at again", int(more.sum()), "seen after all", int((found > 0).sum()))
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


if DO in ("ready", "ways", "see", "again"): ready()


# ---- the light, baked ----

SIZE = {**{n: 4096 for n in ("bar, walls", "bar, things", "bar, pictures", "kitchen, walls", "kitchen, things", "workshop, walls", "workshop, things", "miko, all", "theirs, all", "attic, all", "street, front", "street, rest")}, **{n + ", pictures": 1024 for n in ("hall", "toilets", "beer", "miko", "attic", "corridor", "street")}, **{n + ", all": 3072 for n in ("hall", "toilets", "back", "corridor", "beer")}}      # the others: 2048
THIN = ("pane ", "net ", "lens ", "bell jar ", "water glass ", "water ", "hologram", "thin glass")


def spread(o):
    """A flat place in the picture for every face: bigger for what is read (posters, screens, labels), smaller for what is far away."""
    me = o.data; bpy.context.view_layer.objects.active = o; [q.select_set(q == o) for q in scene.objects]; uv = me.uv_layers.get("bake") or me.uv_layers.new(name="bake"); me.uv_layers.active = uv
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0., area_weight=.2, correct_aspect=False, scale_to_bounds=False); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
    names = [m.name for m in me.materials]; mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); tot = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", tot); w = np.array([.45 if "rug" in n else .8 if "tv" in n else 1. for n in names])[mi]; ce = np.empty(len(mi) * 3, np.float32); me.polygons.foreach_get("center", ce); ce = ce.reshape(-1, 3)
    if o.name.startswith("street"): d = np.hypot(np.maximum(0, np.maximum(-3 - ce[:, 0], ce[:, 0] - 13.4)), np.maximum(0, np.maximum(-2.9 - ce[:, 1], ce[:, 1] - 8))); w *= np.clip(1.25 - d * .05 - np.maximum(0, ce[:, 2] - 3.2) * .10, .22, 1.25) * np.array([2.4 if "gild" in n or "gold" in n else 1. for n in names])[mi]
    if o.name.startswith("attic"): w *= np.where(ce[:, 2] > A + 2.2, .7, 1.)
    q = np.empty(len(me.loops) * 2, np.float32); uv = me.uv_layers["bake"]; uv.uv.foreach_get("vector", q); q = q.reshape(-1, 2) * np.repeat(w, tot)[:, None]; uv.uv.foreach_set("vector", q.ravel().astype(np.float32)); size = SIZE.get(o.name, 2048)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, rotate_method="AXIS_ALIGNED", scale=True, margin_method="FRACTION", margin=1.5 / size, shape_method="AABB"); bpy.ops.object.mode_set(mode="OBJECT")
    q = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["bake"].uv.foreach_get("vector", q); q = q.reshape(-1, 2); return float(q.min()), float(q.max())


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
    for q in list(s.objects):                                                # Gravy brings his own picture; here he only throws his shadow into the basket
        rest = q.light_linking.receiver_collection if q.type == "LIGHT" else None
        if rest and rest.name == "everything but Gravy": q.light_linking.receiver_collection = None
        elif rest: bpy.data.objects.remove(q)
    if "bar" in want and os.path.exists(os.path.join(OUT_, "Gravy.blend")):
        with bpy.data.libraries.load(os.path.join(OUT_, "Gravy.blend")) as (p, q): q.objects = p.objects
        g = q.objects[0]; s.collection.objects.link(g); g.name = "Gravy's shadow"; m = bpy.data.materials.new("Gravy's shadow"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.10, .05, .028, 1); g.data.materials.clear(); g.data.materials.append(m); say("Gravy lies in his basket")
    for o in [q for q in s.objects if q.type == "MESH" and (q.name.split(",")[0] in want or (q.name.startswith("leaf") and "leaf" in want)) and not q.name.endswith((", glass", ", flames"))]:
        room = o.name.split(",")[0]; when, up = ZONES.get(room, ("evening", .5))[:2]; size = SIZE.get(o.name, 1024 if room not in ZONES else 2048) // less; lo, hi = spread(o); say(o.name, len(o.data.polygons), "faces laid out", round(lo, 3), round(hi, 3)); [q.select_set(q == o) for q in s.objects]; bpy.context.view_layer.objects.active = o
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

GRAVY = (ZONES["bar"][1], (.90, 1., 1.4))                                         # his exposure, and what is taken off red, green and blue: laid next to the still "gravys-bed"


def gravy(faces=240000, size=4096):
    """Run on the film file (pub.blend). A light copy of the finished Gravy for the browser: fewer faces, and on them a picture taken off the real one, strand by strand, in the light he has in the pub. The model itself is not touched."""
    t0 = time.time(); say = lambda *q: print("GRAVY", f"{time.time() - t0:.0f} s", *q, flush=True); s = scene; gpu(); s.render.engine = "CYCLES"; host = bpy.data.objects["Gravy, asleep"]; dg = bpy.context.evaluated_depsgraph_get(); high = []
    for inst in dg.object_instances:
        if inst.is_instance and inst.parent.original == host and inst.object.type == "MESH": high.append((inst.object.original.name, bpy.data.meshes.new_from_object(inst.object), inst.matrix_world.copy()))
    host.hide_render = True; real = []
    for n, me, M in high: o = bpy.data.objects.new("real " + n, me); s.collection.objects.link(o); o.matrix_world = M; real.append(o)
    say("the real one", [len(o.data.polygons) for o in real]); body = max(real, key=lambda o: len(o.data.polygons)); low = body.copy(); low.data = body.data.copy(); low.name = "Gravy, light"; s.collection.objects.link(low); m = low.modifiers.new("fewer", "DECIMATE"); m.ratio = faces / (len(low.data.polygons) * 2); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(low.evaluated_get(bpy.context.evaluated_depsgraph_get())); low.modifiers.clear(); low.data = me; me.name = "Gravy, light"; say("the light one", len(me.polygons))
    [me.attributes.remove(q) for q in list(me.attributes) if not q.is_required and not q.is_internal]; [me.uv_layers.remove(q) for q in list(me.uv_layers)]; me.shade_smooth(); me.uv_layers.new(name="bake"); bpy.context.view_layer.objects.active = low; [q.select_set(q == low) for q in s.objects]; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=.002, area_weight=.5); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, rotate_method="AXIS_ALIGNED", scale=True, margin_method="FRACTION", margin=1.5 / size, shape_method="AABB"); bpy.ops.object.mode_set(mode="OBJECT"); say("laid out")
    for q in s.objects:
        if q.type == "LIGHT" and q.light_linking.receiver_collection and q.light_linking.receiver_collection.name != "everything but Gravy": q.light_linking.receiver_collection = None      # his own lamp; the lamps of the pub are out while he is painted
    mat = bpy.data.materials.new("Gravy, picture"); mat.use_nodes = True; me.materials.clear(); me.materials.append(mat); s.render.bake.use_selected_to_active = True; s.render.bake.cage_extrusion = .02; s.render.bake.max_ray_distance = .05; s.render.bake.margin = 24; s.render.bake.view_from = "ABOVE_SURFACE"; c = s.cycles; c.max_bounces = 8; c.use_denoising = False; c.caustics_reflective = c.caustics_refractive = False; [q.select_set(q in real or q == low) for q in s.objects]; bpy.context.view_layer.objects.active = low; pics = {}
    for k_, kind, n in (("paint", "DIFFUSE", 4), ("light", "COMBINED", 160)): pics[k_] = bpy.data.images.new(k_, size, size, float_buffer=True, alpha=False); N = mat.node_tree.nodes; q = N.get("BAKE") or N.new("ShaderNodeTexImage"); q.name = "BAKE"; q.image = pics[k_]; N.active = q; light.at("evening"); [setattr(q, "hide_render", True) for q in s.objects if q.type == "LIGHT" and q.light_linking.receiver_collection and q.light_linking.receiver_collection.name == "everything but Gravy"]; host.hide_render = True; low.hide_render = False; c.samples = n; s.render.bake.use_pass_direct = s.render.bake.use_pass_indirect = k_ == "light"; s.render.bake.use_pass_color = True; s.render.bake.use_pass_glossy = False; bpy.ops.object.bake(type=kind, uv_layer="bake", margin=24, margin_type="EXTEND", use_clear=True, use_selected_to_active=True, cage_extrusion=.02, max_ray_distance=.05); say(k_)
    e = os.path.join(OUT_, "Gravy.exr"); clean(pics["light"], pics["paint"], e); develop(e, "evening", *GRAVY); low.data.transform(low.matrix_world); low.matrix_world = Matrix(); bpy.data.libraries.write(os.path.join(OUT_, "Gravy.blend"), {low}, compress=True); say("saved")


if DO == "gravy": gravy()


if DO == "develop":                                                         # after a change of the exposures: the pictures again, without the hour of baking. develop <out folder> [name,name]
    for f in sorted(os.listdir(OUT_)):
        n = f[:-4]; room = n.split(",")[0]
        if f.endswith(".exr") and (len(a) < 3 or room in a[2].split(",")): when = n.split(" ")[-1] if room == "street" else ZONES.get(room, ("evening",))[0]; develop(os.path.join(OUT_, f), when, *(GRAVY if n == "Gravy" else (ZONES.get(room, ("evening", .5))[1] if when == ZONES.get(room, ("evening",))[0] else 0,))); print("DEVELOP", n, flush=True)


# ---- for the browser ----

def pack():
    """Every room as plain numbers: twelve bytes a corner (where it is, where its colour is), then the triangles. Glass and flames get a colour a corner instead of a picture."""
    import glob, re; rooms = []; out = os.path.join(OUT_, "web"); os.makedirs(out, exist_ok=True); total = 0
    def numbers(o):
        me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles); tri = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("loops", tri); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); M = np.array(o.matrix_world); return me, tri, vi, co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    def box_(P): lo = P.min(0); size = np.maximum(P.max(0) - lo, 1e-4); return lo, size, np.round((P - lo) / size * 65535).astype(np.uint16)
    def save(name, meta, *parts):
        nonlocal total; f = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") + ".bin"; raw = b"".join(p.tobytes() for p in parts); open(os.path.join(out, f), "wb").write(raw); total += len(raw); rooms.append({**meta, "file": f, "bytes": len(raw)}); print("PACK", name, meta["corners"], "corners", meta["triangles"], "triangles", f"{len(raw) / 1e6:.1f} MB", flush=True)
    for f in sorted(glob.glob(os.path.join(OUT_, "*.blend"))):
        n = os.path.basename(f)[:-6]
        if n in ("walk", "light"): continue
        with bpy.data.libraries.load(f, link=False) as (p, q): q.objects = p.objects
        o = q.objects[0]; me, tri, vi, P = numbers(o); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["bake"].uv.foreach_get("vector", uv); uv = np.clip(np.round(uv.reshape(-1, 2) * 65535), 0, 65535).astype(np.uint16); lo, size, Q = box_(P)
        if o.get("leaf"): h = np.array((*o["leaf"][:3],)); lo = lo - h
        a_ = np.zeros((len(vi), 6), np.uint16); a_[:, :3] = Q[vi]; a_[:, 4:] = uv; a_, inv = np.unique(a_, axis=0, return_inverse=True); room = n.split(",")[0]; i = inv.ravel()[tri].astype(np.uint32)
        save(n, dict(name=n, room=room, kind="room", corners=len(a_), triangles=len(i) // 3, low=[round(float(q), 5) for q in lo], size=[round(float(q), 5) for q in size], picture=re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-"), **({"leaf": [float(q) for q in o["leaf"]]} if o.get("leaf") else {})), a_, i)
    with bpy.data.libraries.load(os.path.join(OUT_, "walk.blend"), link=False) as (p, q): q.objects = [n for n in p.objects if n.endswith((", glass", ", flames"))]
    for o in q.objects:
        me, tri, vi, P = numbers(o); nn = np.empty(len(vi) * 3, np.float32); me.corner_normals.foreach_get("vector", nn); mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt); col = []
        for m in me.materials:
            c = [int(float(q)) for q in (re.search(r"\(([\d., ]+)\)", m.name) or re.search(r"\((.*)\)", "(236, 240, 238)")).group(1).split(",")[:3]]; w = m.name.split(" ")[0]; col.append((*c, {"pane": 26, "net": 90, "hologram": 120, "water": 110}.get(w, 20) if o.name.endswith("glass") else 255)); print("PACK glass", o.name, m.name, col[-1])
        c = np.array(col, np.uint8)[np.repeat(mi, lt)]; strong = c[:, :3].max(1).astype(int) - c[:, :3].min(1) > 60; c[strong, 3] = np.maximum(c[strong, 3], 150); lo, size, Q = box_(P); a_ = np.zeros(len(vi), np.dtype([("p", np.uint16, 4), ("n", np.int8, 4), ("c", np.uint8, 4)])); a_["p"][:, :3] = Q[vi]; a_["n"][:, :3] = np.round(nn.reshape(-1, 3) * 127); a_["c"] = c; u, inv = np.unique(a_, return_inverse=True); i = inv.ravel()[tri].astype(np.uint32)
        save(o.name, dict(name=o.name, room=o.name.split(",")[0], kind=o.name.split(", ")[1], corners=len(u), triangles=len(i) // 3, low=[round(float(q), 5) for q in lo], size=[round(float(q), 5) for q in size]), u, i)
    json.dump(rooms, open(os.path.join(out, "rooms.json"), "w"), separators=(",", ":")); w = json.load(open(os.path.join(OUT_, "ways.json"))); cells = np.array([(i, j, round(g * 1000)) for i, j, g in w["cells"]], np.int16); open(os.path.join(out, "ways.bin"), "wb").write(cells.tobytes()); print("PACK all", f"{total / 1e6:.1f} MB", sum(q["triangles"] for q in rooms), "triangles")


if DO == "pack": pack()
