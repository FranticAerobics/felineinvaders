# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Makes the fine skin light and lays it out flat.  Blender -b --factory-startup --python light_skin.py -- [faces]"""
import bpy, sys, numpy as np
from pathlib import Path
RAW = Path(__file__).resolve().parents[2] / "models" / "gravy" / "raw"; many = int(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else 800_000
d = np.load(RAW / "fine.npz"); v, t = d["v"], d["t"]; bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
me = bpy.data.meshes.new("skin"); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(t.size); me.loops.foreach_set("vertex_index", t.ravel()); me.polygons.add(len(t)); me.polygons.foreach_set("loop_start", np.arange(0, t.size, 3)); me.update(); me.validate()
o = bpy.data.objects.new("skin", me); s.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
m = o.modifiers.new("m", "DECIMATE"); m.ratio = many / len(t); m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier="m"); me = o.data; print("faces", len(me.polygons), flush=True)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.001, area_weight=.3); bpy.ops.object.mode_set(mode="OBJECT")
n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); f = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", f); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uv)
print("skin", n, "points", len(f) // 3, "faces")

# How open to the air every point is: nothing grows inside the mouth, behind the lids or up the nose, and folds are darker
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
form = np.load(RAW / "form.npz"); V = co.reshape(-1, 3); F = f.reshape(-1, 3); no = np.empty(n * 3, np.float32); me.vertices.foreach_get("normal", no); no = no.reshape(-1, 3); allv, allf = [V], [F]; at = len(V)
for e in form["eyes"]:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=48, radius=float(form["ball"]) * .985, location=tuple(e)); q = bpy.context.object.data; q.calc_loop_triangles(); allv.append(np.array([x.co[:] for x in q.vertices]) + e); allf.append(np.array([x.vertices[:] for x in q.loop_triangles]) + at); at += len(q.vertices)
tree = BVHTree.FromPolygons(np.concatenate(allv).tolist(), np.concatenate(allf).tolist(), all_triangles=True); r = np.random.default_rng(4); K = 24; far = .12; u = (np.arange(K) + .5) / K; ph = np.arange(K) * 2.39996; disc = np.stack([np.sqrt(u) * np.cos(ph), np.sqrt(u) * np.sin(ph), np.sqrt(1 - u)], 1)
want = np.flatnonzero(((V[:, 0] > .10) & (V[:, 2] > .55)) | (V[:, 2] < .34)); air = np.ones(n, np.float32); N = no[want]; h = np.where(np.abs(N[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]]); a = np.cross(N, h); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(N, a); cast = tree.ray_cast; start = (V[want] + N * .0012).tolist(); ways = (a[:, None] * disc[None, :, :1] + b[:, None] * disc[None, :, 1:2] + N[:, None] * disc[None, :, 2:]).tolist()
for i, (p, w) in enumerate(zip(start, ways)):
    s_ = 0.; p = Vector(p)
    for d_ in w:
        hit = cast(p, Vector(d_), far)[3]; s_ += 1. if hit is None else hit / far
    air[want[i]] = s_ / K
np.savez(RAW / "skin.npz", v=V, t=F, uv=uv.reshape(-1, 3, 2), air=air); print("air", air.min().round(2), (air < .5).sum())
