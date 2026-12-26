# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Six and a half million triangles become two: fewer where the clay is plain, all of them kept round the eyes and the mouth, where the skin has to move.

    Blender -b --factory-startup --python thin.py      reads raw/clay.npz, writes raw/thin.npz
"""
import bpy, numpy as np
from pathlib import Path

RAW = Path(__file__).resolve().parents[2] / "models" / "gravy" / "raw"; c = np.load(RAW / "clay.npz"); v, t = c["v"], c["t"]; WANT = 2_000_000
bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new("clay"); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(t.size); me.loops.foreach_set("vertex_index", t.ravel()); me.polygons.add(len(t)); me.polygons.foreach_set("loop_start", np.arange(0, t.size, 3)); me.update(); o = bpy.data.objects.new("clay", me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o
d = np.load(RAW / "form.npz"); near = lambda p, r: np.clip(1.6 - np.linalg.norm(v - np.array(p), axis=1) / r, 0, 1); half, mid, front = d["mouth"]; keep = np.maximum.reduce([near(e, .055) for e in d["eyes"]] + [near((front - .02, 0, mid), .085)]); g = o.vertex_groups.new(name="plain")
for k in range(11): i = np.flatnonzero(np.round((1 - keep) * 10) == k); g.add(i.tolist(), k / 10, "REPLACE") if len(i) and k else None
m = o.modifiers.new("fewer", "DECIMATE"); m.ratio = WANT / len(t); m.vertex_group = "plain"; m.vertex_group_factor = 1.; m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier="fewer"); me = o.data
q = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", q); s = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", s); np.savez(RAW / "thin.npz", v=q.reshape(-1, 3), t=s.reshape(-1, 3)); print("thin", len(me.vertices), len(me.polygons), flush=True)
