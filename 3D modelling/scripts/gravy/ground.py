# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The soft shade under Gravy for the page: how much light his feet and his belly keep off the paper.  Blender -b ../../models/gravy/gravy.blend --python ground.py

Writes models/gravy/raw/ground.jpg: white is open paper; 2.6 wide, he stands in the middle.
"""
import bpy, numpy as np
from pathlib import Path
s = bpy.context.scene; OUT = Path(__file__).resolve().parents[2] / "models" / "gravy" / "raw" / "ground.jpg"; SIZE = 1024
for o in list(bpy.data.objects):
    if o.name not in ("Gravy", "Eye left", "Eye right"): bpy.data.objects.remove(o)
bpy.ops.mesh.primitive_plane_add(size=2.6, location=(0, 0, .0004)); o = bpy.context.object; m = bpy.data.materials.new("ground"); m.use_nodes = True; o.data.materials.append(m); im = bpy.data.images.new("ground", SIZE, SIZE); im.colorspace_settings.name = "Non-Color"
n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = im; m.node_tree.nodes.active = n; s.render.engine = "CYCLES"; s.cycles.samples = 512; s.render.bake.use_selected_to_active = False; s.world.light_settings.distance = 1.2; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type="AO")
a = np.empty(SIZE * SIZE * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(SIZE, SIZE, 4); g = (np.arange(SIZE) + .5) / SIZE * 2 - 1; far = np.clip((np.hypot(g[:, None], g[None]) - .72) / .26, 0, 1)[..., None]; a[..., :3] = a[..., :3] * (1 - far) + far      # nothing left at the rim
im.pixels.foreach_set(a.ravel()); im.filepath_raw = str(OUT); im.file_format = "JPEG"; im.save(); print("wrote", OUT)
