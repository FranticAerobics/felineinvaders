# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The light Gravy for a page: 60,000 faces instead of 8.8 million, with the strokes of the heavy one drawn on as pictures. The body itself stays smooth: too few points that follow every groove look like beads.  Blender -b ../../models/gravy/gravy.blend --python web.py

Writes models/gravy/gravy-web.glb.
"""
import bpy, numpy as np
from pathlib import Path
OUT = Path(__file__).resolve().parents[2] / "models" / "gravy"; RAW = OUT / "raw"; SIZE = 4096
s = bpy.context.scene; high = bpy.data.objects["Gravy"]; d = np.load(RAW / "form.npz"); t = d["t"]
for o in list(bpy.data.objects):
    if o.name not in ("Gravy", "Eye left", "Eye right"): bpy.data.objects.remove(o)
me = bpy.data.meshes.new("light"); me.vertices.add(len(d["v"])); me.vertices.foreach_set("co", d["v"].ravel()); me.loops.add(t.size); me.loops.foreach_set("vertex_index", t.ravel()); me.polygons.add(len(t)); me.polygons.foreach_set("loop_start", np.arange(0, t.size, 3)); me.update(); me.validate()
low = bpy.data.objects.new("Gravy light", me); s.collection.objects.link(low)


def only(*os):
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in os]; bpy.context.view_layer.objects.active = os[-1]


def apply(kind, **kw):
    only(low); m = low.modifiers.new("m", kind); [setattr(m, k, v) for k, v in kw.items()]; bpy.ops.object.modifier_apply(modifier="m")


apply("DECIMATE", ratio=60000 / len(t)); print("cut down to", len(low.data.polygons), flush=True)
only(low); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.2, island_margin=.0015, area_weight=.3); bpy.ops.object.mode_set(mode="OBJECT")
low.data.shade_smooth()
for o in (bpy.data.objects["Eye left"], bpy.data.objects["Eye right"]): only(o); q = o.modifiers.new("m", "DECIMATE"); q.ratio = .25; bpy.ops.object.modifier_apply(modifier="m")
m = bpy.data.materials.new("clay, light"); m.use_nodes = True; low.data.materials.clear(); low.data.materials.append(m); N, L = m.node_tree.nodes, m.node_tree.links
s.render.engine = "CYCLES"; b = s.render.bake; b.use_selected_to_active = True; b.cage_extrusion = .0175; b.max_ray_distance = .045; b.margin = 12; s.world.light_settings.distance = .06
hm = high.data.materials[0]; hn, hl = hm.node_tree.nodes, hm.node_tree.links; e = hn.new("ShaderNodeEmission"); hl.new(next(n for n in hn if n.type == "VERTEX_COLOR").outputs[0], e.inputs[0]); out = next(n for n in hn if n.type == "OUTPUT_MATERIAL"); lit = out.inputs["Surface"].links[0].from_socket


def bake(kind, name, samples, colour):
    im = bpy.data.images.new(name, SIZE, SIZE, float_buffer=False); im.colorspace_settings.name = "sRGB" if colour else "Non-Color"; n = N.new("ShaderNodeTexImage"); n.image = im; N.active = n; s.cycles.samples = samples; only(high, low); bpy.ops.object.bake(type=kind); print("baked", name, flush=True)
    a = np.empty(SIZE * SIZE * 4, np.float32); im.pixels.foreach_get(a); return im, n, a.reshape(-1, 4)


hl.new(e.outputs[0], out.inputs["Surface"]); ci, cn, c = bake("EMIT", "colour", 4, True); hl.new(lit, out.inputs["Surface"])
ni, nn, q = bake("NORMAL", "strokes", 16, False); si, sn, a = bake("AO", "shade", 96, False)
hole = np.clip((a[:, :1] - .04) / .22, 0, 1); c[:, :3] *= (.30 + .70 * a[:, :1]) ** .9 * (.06 + .94 * hole); ci.pixels.foreach_set(c.ravel()); ci.update()      # the shade in the grooves goes into the colour, and a hole is dark
q[:, :3] = (.5, .5, 1) + (q[:, :3] - (.5, .5, 1)) * hole; ni.pixels.foreach_set(q.ravel()); ni.update()
p = N["Principled BSDF"]; p.inputs["Roughness"].default_value = .66; p.inputs["Specular IOR Level"].default_value = .32; k = N.new("ShaderNodeNormalMap"); L.new(cn.outputs[0], p.inputs["Base Color"]); L.new(nn.outputs[0], k.inputs["Color"]); L.new(k.outputs[0], p.inputs["Normal"]); N.remove(sn)
for i in (ci, ni): i.filepath_raw = str(RAW / (i.name + ".png")); i.file_format = "PNG"; i.save(); i.pack()
bpy.data.objects.remove(high); only(*[o for o in bpy.data.objects if o.type == "MESH"])
bpy.ops.export_scene.gltf(filepath=str(OUT / "gravy-web.glb"), export_format="GLB", use_selection=True, export_image_format="JPEG", export_jpeg_quality=90, export_vertex_color="MATERIAL", export_apply=True)
print("wrote", (OUT / "gravy-web.glb").stat().st_size // 1024, "KB")
