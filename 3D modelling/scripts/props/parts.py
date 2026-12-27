# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Clean parts to put a thing together from: closed, one piece, one material, a name. Edges are always a little round, because no edge in the world is sharp."""
import math
import bpy, bmesh, numpy as np
from mathutils import Matrix, Vector, noise


def put(name, bm, mat, M=None, hand=0., seed=0, ok=""):
    """The part into the scene. hand: how far a hand was off, in the units of the thing; the surface wanders by that much."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    if hand:
        size = max((max(v.co[k] for v in bm.verts) - min(v.co[k] for v in bm.verts)) for k in range(3)); off = Vector((seed * 7.3, seed * 3.1, seed * 5.7)); bm.normal_update()
        for v, d in [(v, noise.noise(v.co * (5 / size) + off) + .4 * noise.noise(v.co * (17 / size) + off)) for v in bm.verts]: v.co += v.normal * d * hand
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); me.shade_smooth(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.matrix_world = M or Matrix()
    if ok: o["ok"] = ok
    return o


def rounded(profile, r, closed=False):
    """The corners of a line of (radius, height) made round: r at most, less where a side is short."""
    if not r: return [np.array(p, float) for p in profile]
    P = [np.array(p, float) for p in profile]; out = []; n = len(P)
    for i, p in enumerate(P):
        if not closed and i in (0, n - 1): out.append(p); continue
        a, b = P[i - 1] - p, P[(i + 1) % n] - p; la, lb = np.linalg.norm(a), np.linalg.norm(b); k = min(r, .42 * la, .42 * lb); a, b = p + a / la * k, p + b / lb * k
        out += [(1 - t) ** 2 * a + 2 * t * (1 - t) * p + t * t * b for t in np.linspace(0, 1, 5)]
    return out


def turned(name, profile, mat, M=None, r=.004, seams=96, **kw):
    """Turned on a lathe round the z axis: a line of (radius, height). Starts and ends at radius 0: a solid thing. Otherwise the line closes itself: a ring."""
    solid = profile[0][0] == 0 and profile[-1][0] == 0; line = rounded(profile, r, not solid); step = max(max(abs(q[1] - p[1]) for p, q in zip(profile, profile[1:])) / 14, 1e-4); fine = []
    for p, q in zip(line, line[1:] + ([] if solid else line[:1])): k = max(1, int(np.linalg.norm(q - p) / step)); fine += [p + (q - p) * i / k for i in range(k)]
    if solid: fine.append(line[-1])
    bm = bmesh.new(); turn = [(math.cos(2 * math.pi * k / seams), math.sin(2 * math.pi * k / seams)) for k in range(seams)]
    rows = [[bm.verts.new((0, 0, z))] * seams if x < 1e-9 else [bm.verts.new((x * c, x * s, z)) for c, s in turn] for x, z in fine]
    for a, b in zip(rows, rows[1:] + ([] if solid else rows[:1])):
        for k in range(seams):
            f = list(dict.fromkeys((a[k], a[(k + 1) % seams], b[(k + 1) % seams], b[k])))
            if len(f) > 2: bm.faces.new(f)
    return put(name, bm, mat, M, **kw)


def path(pts, steps=10):
    """A soft line through the points."""
    P = [Vector(p) for p in pts]
    if len(P) == 2: return [P[0].lerp(P[1], i / steps) for i in range(steps + 1)]
    Q = [2 * P[0] - P[1], *P, 2 * P[-1] - P[-2]]; out = []
    for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]): out += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (i / steps for i in range(steps))]
    return out + [P[-1]]


def rod(name, pts, wide, mat, M=None, thick=None, sides=20, square=0., up=(0, 0, 1), end=None, **kw):
    """A rod, a strap, a hose, a slat along a line. wide, thick: half its width, half its thickness; two numbers for one that gets thinner towards its end. square: 0 round, 1 a board with soft edges.
    It remembers where its ends are, so check.py can see whether they lead somewhere."""
    line = path(pts); n = len(line); w = np.linspace(*(wide if isinstance(wide, (tuple, list)) else (wide, wide)), n); t = w if thick is None else np.linspace(*(thick if isinstance(thick, (tuple, list)) else (thick, thick)), n); bm = bmesh.new(); rows = []; e = 1 - .8 * square
    sides = 4 * (sides // 4 if not square else max(9, sides // 4)); ring = [(math.copysign(abs(math.cos(a)) ** e, math.cos(a)), math.copysign(abs(math.sin(a)) ** e, math.sin(a))) for a in (2 * math.pi * (k + .5) / sides for k in range(sides))]; stops = [(0, 0, .80), (0, .08, .92), (0, .28, 1), *[(i, 0, 1) for i in range(1, n - 1) if min((line[i] - line[0]).length, (line[i] - line[-1]).length) > .5 * min(w[i], t[i])], (n - 1, -.28, 1), (n - 1, -.08, .92), (n - 1, 0, .80)]
    for i, back, k in stops:
        d = (line[min(i + 1, n - 1)] - line[max(i - 1, 0)]).normalized(); side = d.cross(Vector(up)); side = side.normalized() if side.length > 1e-4 else d.orthogonal().normalized(); high = side.cross(d); c = line[i] + d * back * min(w[i], t[i])
        rows.append([bm.verts.new(c + side * x * w[i] * k + high * y * t[i] * k) for x, y in ring])
    for a, b in zip(rows, rows[1:]): [bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k])) for k in range(sides)]
    bm.faces.new(rows[0]); bm.faces.new(rows[-1]); o = put(name, bm, mat, M, **kw); o["ends"] = [q for p in (line[0], line[-1]) for q in p]; o.data.set_sharp_from_angle(angle=.8); return o


def block(name, size, mat, M=None, r=.006, **kw):
    """A block with soft edges."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, verts=bm.verts, vec=size); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(r, .45 * min(size)), segments=4, profile=.5, affect="EDGES"); return put(name, bm, mat, M, **kw)


def facing(at, way):
    """A place whose z axis looks along `way`."""
    return Matrix.Translation(at) @ Vector(way).to_track_quat("Z", "Y").to_matrix().to_4x4()


def screw(name, at, way, r, mat, **kw):
    """A round head with a slot pressed into it, standing on `at`."""
    o = turned(name, [(0, -r * .6), (r * .92, -r * .6), (r, r * .25), (r * .72, r * .55), (0, r * .62)], mat, facing(at, way), r=r * .2, seams=48, **kw)
    knife = block("knife", (r * .30, r * 1.55, r * .5), mat, r=r * .02); m = o.modifiers.new("slot", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = knife; knife.matrix_world = o.matrix_world @ Matrix.Translation((0, 0, r * .62)); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; bpy.data.objects.remove(knife); me.shade_smooth(); me.set_sharp_from_angle(angle=.7); return o
