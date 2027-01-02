# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Three hundred years on wet ground. The whole house has sunk here and leaned there, and everything in it went along: walls, beams, tables, pictures. Two or three centimetres, never the same twice, so nothing in the pub is quite straight, and nothing floats or sticks through.

apply() is the last step of build.py. field(p) says where a point went; ask it when something is put into the finished house.
"""
import math
import bpy, numpy as np
from mathutils import Matrix, Vector
from plan import W

MORE = 1.7


def field(p):
    p = np.asarray(p, float); x, y, z = p[..., 0], p[..., 1], p[..., 2]; s = lambda q: q * q * (3 - 2 * q); calm = s(np.clip((y + 3.2) / 2.6, 0, 1)) * s(np.clip((14.4 - x) / 2.2, 0, 1)) * .85 + .15; up = np.clip((z + 1.) / 5, 0, 1); far = MORE * calm
    sink = (.013 * np.sin(.92 * x + .45 * z + .5) + .011 * np.sin(.80 * y + .33 * x + 1.1) + .006 * np.sin(1.9 * x - 1.35 * y + .8 * z) + .0025 * np.sin(4.1 * x + 3.3 * y)) * (.75 + .55 * up) - .016 * up * np.sin(np.pi * np.clip(x / 11, 0, 1)) * np.sin(np.pi * np.clip(y / 7.2, 0, 1))      # and the floors upstairs hang in the middle
    lean_x = .012 * np.sin(1.25 * z + .55 * y + .4) + .006 * np.sin(1.7 * y + 2.1 * z) + .010 * up * np.sin(.5 * y + 1.); lean_y = .012 * np.sin(1.15 * z + .60 * x + 2.) + .006 * np.sin(1.6 * x - 1.9 * z) - .010 * up
    return np.stack([lean_x, lean_y, sink], -1) * np.asarray(far)[..., None]


def floor_turn(p, e=.05):
    """How a thing that stands here leans with the floor."""
    h = lambda dx, dy: field(np.array(p) + (dx, dy, 0))[2]; n = Vector((-(h(e, 0) - h(-e, 0)) / 2 / e, -(h(0, e) - h(0, -e)) / 2 / e, 1.)).normalized(); return Vector((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4()


LONG = {"long table": (.80, 1.05, .40), "bench": (.80, .95, .16), "table": (.25, .35, .35)}      # how far out its feet stand, and half its length and depth


def stiff(M, feet):
    """A long table does not bend with the floor: it finds its level on all its feet."""
    at = np.array(M.translation); d = np.mean([field(np.array(M @ Vector((q * feet, 0, 0)))) for q in (-1, 1)], 0); return Matrix.Translation(at + d) @ floor_turn(at, feet * .7) @ Matrix.Translation(-at)


def apply():
    bpy.context.view_layer.update(); long = [(o, o.matrix_world.inverted(), stiff(o.matrix_world, LONG[n][0]), LONG[n]) for o in bpy.context.scene.objects if o.type == "EMPTY" and o.instance_collection and (n := o.instance_collection.name.removeprefix("prop ").split(", ")[0]) in LONG]
    def under(o, at):                                                       # what stands on a long table goes where the table goes
        for b, I, D, (_, x, y) in long:
            q = I @ Vector(at)
            if o == b or (abs(q.x) < x and abs(q.y) < y and .3 < q.z < 1.1): return D
    mine = {o for c in bpy.data.collections if c.name.startswith("prop ") for o in c.objects}; dg = bpy.context.evaluated_depsgraph_get(); n = 0
    for o in list(bpy.context.scene.objects):
        if o in mine or o.type == "CAMERA" or any(c.name.startswith("street, ") for c in o.users_collection): continue
        M = o.matrix_world.copy(); at = np.array(M.translation)
        if o.type in ("FONT", "CURVE"):
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); q = bpy.data.objects.new(o.name, me); [c.objects.link(q) for c in o.users_collection]; q.matrix_world = M; bpy.data.objects.remove(o); o = q
        if o.type == "MESH" and o.data.users == 1:
            me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3).astype(float); A = np.array(M); w = v @ A[:3, :3].T + A[:3, 3]; w += field(w); B = np.linalg.inv(A); me.vertices.foreach_set("co", (w @ B[:3, :3].T + B[:3, 3]).astype(np.float32).ravel()); me.update(); n += 1
        elif o.type == "EMPTY" and (D := under(o, at)): o.matrix_world = D @ M
        elif o.type == "EMPTY": d = field(at); o.matrix_world = Matrix.Translation(at + d) @ floor_turn(at) @ Matrix.Translation(-at) @ M
        elif o.type == "LIGHT": o.matrix_world = Matrix.Translation(field(at)) @ M @ Matrix.Translation((0, 0, -.08 if o.data.type == "AREA" and max(o.data.size, o.data.size_y) > 2.5 else 0))      # a wide lamp stays clear of the ceiling that came down
    print("PUB settled:", n, "pieces", flush=True)


HANGS, STANDS = Vector((0, 0, 1)), Vector((0, 0, -1))
HOLD = [                                                                    # what is held by something: names, which way that is, how far at most, stretch or move (a figure: this much further in), where (x0, y0, z0, x1, y1, z1)
    (("flex", "basket cord", "rope"), HANGS, .5, True, (0, 0, 2.2, 11, 14.6, 2.99)), (("flex",), HANGS, .8, True, (0, 0, 7, 11, 7.2, 10)), (("smoke alarm",), HANGS, .3, False, None), (("heat lamp", "kitchen pendant"), HANGS, .3, .022, None), (("block and tackle",), HANGS, .6, False, None), (("hoist",), HANGS, .2, True, None),
    (("wheel", "rope coil", "shut crate", "ship lantern"), STANDS, .3, False, (0, 0, 5.2, 11, 7.2, 8)), (("hand lotion", "radio", "open book"), STANDS, .06, False, None),
    (("ship bell", "last orders", "his name"), Vector((0, 1, 0)), .3, False, None), (("order basket",), Vector((0, -1, 0)), .1, False, None), (("note",), Vector((.559, .829, 0)), .3, False, (8.6, 1.1, -2.8, 9.2, 1.6, -2.5))]


def hold():
    """Nothing hangs from the air or stands on it: a cord goes on up to the ceiling, a bell sits on its shelf, a wheel on the floor. Goes before apply(), while everything is still straight."""
    sc = bpy.context.scene; done = 0
    for names, d, far, stretch, box in HOLD:
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); P = {}
        for i in dg.object_instances:
            o = i.parent if i.is_instance else i.object; n = o.name.split(".")[0]
            if n not in names or i.object.type not in ("MESH", "FONT", "CURVE") or (i.is_instance and o.type != "EMPTY"): continue
            me = i.object.to_mesh(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); v = np.concatenate([v] + [np.array([f.center for f in me.polygons], np.float32)] * (len(me.polygons) < 50)); M = np.array(i.matrix_world); P.setdefault(o.name, []).append(v @ M[:3, :3].T + M[:3, 3]); i.object.to_mesh_clear()
        for n, v in P.items():
            v = np.concatenate(v); m = v.mean(0); o = bpy.data.objects[n]
            if not len(v) or (box and not all(box[q] <= m[q] <= box[q + 3] for q in range(3))): continue
            h = v @ np.array(d); tip = v[h > h.max() - .012]; tip = tip + np.outer(h.max() - tip @ np.array(d), np.array(d)); tip = tip[:: max(1, len(tip) // 60)]; gap = far
            for p in tip:
                hit, at, *_ = sc.ray_cast(dg, Vector(p) + d * .0006, d, distance=far)
                if hit: gap = min(gap, (at - Vector(p)).dot(d))
            if not .003 < gap < far: continue
            if stretch is not True: o.matrix_world = Matrix.Translation(d * (gap - .001 + stretch)) @ o.matrix_world
            else:
                I = o.matrix_world.inverted(); top = h.max()
                for q in o.data.vertices:
                    w = o.matrix_world @ q.co
                    if w.dot(d) > top - .03: q.co = I @ (w + d * (gap + .004))
            done += 1
    print("PUB held:", done, "things", flush=True)


def backs(names=("window seat", "settle", "settle back", "settle top", "cupboard", "fridge", "plinth"), gap=.03, settled=False):
    """What stands against the front and the side: its back a little clear of the wall. Otherwise it comes through the panels and the tiles where the house is cut open.
    Goes before apply(). settled=True: for a house that has already sunk."""
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.split(".")[0] not in names or o.data.users > 1: continue
        M = o.matrix_world.copy(); I = M.inverted()
        for v in o.data.vertices:
            w = M @ v.co; at = np.array(w) - (field(w) if settled else 0); y = gap - at[1] if -.05 < at[1] < gap else 0; x = W - gap - at[0] if W - gap < at[0] < W + .05 else 0
            if x or y: v.co = I @ (w + Vector((x, y, 0)))
