# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""A quick clay look from the sheet's own angles.  Blender -b --factory-startup --python look.py -- <mesh.npz> <out folder> [views]"""
import sys, math, bpy, numpy as np
from mathutils import Vector
src, out, *views = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
d = np.load(src); me = bpy.data.meshes.new("g"); t = d["t"]
me.vertices.add(len(d["v"])); me.vertices.foreach_set("co", d["v"].ravel()); me.loops.add(t.size); me.loops.foreach_set("vertex_index", t.ravel())
me.polygons.add(len(t)); me.polygons.foreach_set("loop_start", np.arange(0, t.size, 3)); me.update(); me.validate(); me.shade_smooth()
o = bpy.data.objects.new("g", me); s = bpy.context.scene; s.collection.objects.link(o)
m = bpy.data.materials.new("c"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.45, .20, .10, 1); b.inputs["Roughness"].default_value = .7; me.materials.append(m)
if "col" in d:
    at = me.color_attributes.new("col", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.c_[d["col"], np.ones(len(d["v"]))].astype(np.float32).ravel()); k = m.node_tree.nodes.new("ShaderNodeVertexColor"); k.layer_name = "col"; m.node_tree.links.new(k.outputs[0], b.inputs["Base Color"])
bl = bpy.data.materials.new("e"); bl.use_nodes = True; nt = bl.node_tree; eb = nt.nodes["Principled BSDF"]; eb.inputs["Roughness"].default_value = .12; eb.inputs["Specular IOR Level"].default_value = .22
at_ = nt.nodes.new("ShaderNodeAttribute"); at_.attribute_name = "iris"; nt.links.new(at_.outputs["Color"], eb.inputs["Base Color"])
def iris(o, way):
    """A dark brown iris round a black pupil, dark at its edge."""
    r = np.array([v.co.normalized()[:] for v in o.data.vertices]); a = np.degrees(np.arccos(np.clip(r @ (np.array(way) / np.linalg.norm(way)), -1, 1))); c = np.zeros((len(a), 4), np.float32); c[:, 3] = 1
    ramp = [(0, (.003, .002, .002)), (15, (.003, .002, .002)), (20, (.022, .010, .005)), (36, (.040, .018, .009)), (46, (.016, .008, .005)), (52, (.010, .007, .005)), (180, (.012, .008, .006))]
    for k in range(3): c[:, k] = np.interp(a, [q for q, _ in ramp], [q[k] for _, q in ramp])
    o.data.color_attributes.new("iris", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())
for q, e in zip((1, -1), d["eyes"] if "eyes" in d else (d["eye"], d["eye"] * (1, -1, 1))):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=96, radius=float(d["ball"]), location=tuple(e)); x = bpy.context.object; x.data.shade_smooth(); x.data.materials.append(bl); iris(x, (.42, q, .03))
bpy.ops.mesh.primitive_plane_add(size=20); g = bpy.data.materials.new("f"); g.use_nodes = True; g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.85, .8, .7, 1); bpy.context.object.data.materials.append(g)
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.9, .9, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .35
l = bpy.data.objects.new("k", bpy.data.lights.new("k", "AREA")); l.data.energy = 130; l.data.size = 1.6; l.location = (1.8, -2.2, 2.8); l.rotation_euler = (Vector((0, 0, .5)) - l.location).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(l)
if "col" in d:                                                      # with the colours on: the warm paper and the soft light of the sheet
    k = bpy.data.objects.new("k2", bpy.data.lights.new("k2", "AREA")); k.data.energy = 9; k.data.size = .5; k.data.color = (1, .95, .88); k.location = (2.6, -2.2, 1.9); k.rotation_euler = (Vector((.4, 0, .9)) - k.location).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(k)      # a small light in the eyes
    w.node_tree.nodes["Background"].inputs[0].default_value = (1, .90, .78, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .42; l.data.energy = 120; l.data.size = 1.0; g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.95, .88, .78, 1); l.data.color = (1, .93, .84); l.location = (.3, -1.7, 3.5); l.rotation_euler = (Vector((0, 0, .5)) - l.location).to_track_quat("-Z", "Y").to_euler(); b.inputs["Roughness"].default_value = .62
s.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(q, "use", True) for q in p.devices]; s.cycles.device = "GPU"; s.cycles.samples = 48; s.cycles.use_denoising = True
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(cam); s.camera = cam; s.view_settings.view_transform = "Standard"
import json, os
# the pictures' own cameras, found by fit.py: turn, height angle, distance, focal length in pixels, middle x and y; then the size of the picture and how much larger we draw
SIZE = {"side": (455, 365, 3), "front": (210, 375, 3), "back": (360, 375, 3), "crates": (1200, 1488, 1), "lettuce": (1000, 800, 1)}
FREE = {"face": ((2.6, -2.6, 1.25), (.47, 0, .84), .66, (1200, 1000)), "eye": ((1.2, -2.6, 1.1), (.4, -.12, .92), .26, (1000, 700)), "nose": ((3, -.5, 1.0), (.6, 0, .8), .42, (1000, 900)), "three": ((2.7, -2.1, 1.1), (.40, 0, .86), .74, (1200, 1000)), "near": ((3.4, 0, .86), (.4, 0, .86), .56, (900, 1000)), "profile": ((.45, -3.6, .95), (.42, 0, .86), .74, (1200, 1000)), "left": ((-.3, 3.6, .9), (0, 0, .53), 1.6, (1400, 1100)), "top": ((0.01, 0, 4), (0, 0, .5), 1.6, (1400, 900)), "rear": ((-3.6, 0, .9), (0, 0, .53), 1.3, (1000, 1100)), "feet": ((1.6, -2.2, .9), (.06, -.05, .09), .50, (1200, 700)), "toes": ((1.5, -.9, 1.1), (.15, -.12, .03), .26, (1200, 900)), "hind": ((1.0, -2.4, .7), (-.52, -.05, .09), .50, (1200, 700)), "whole": ((2.8, -2.2, 1.2), (0, 0, .50), 1.62, (1500, 1200))}
CAMS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cameras.json")))
from mathutils import Matrix
for k in views or list(SIZE):
    if k in SIZE:
        turn, up, far, focal, cx, cy = CAMS[k]; w, h, z = SIZE[k]; a, e = math.radians(turn - 90), math.radians(up); back = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); right = Vector((-math.sin(a), math.cos(a), 0)); top = back.cross(right)
        cam.matrix_world = Matrix.Translation(Vector((0, 0, .53)) + back * far) @ Matrix((right, top, back)).transposed().to_4x4(); cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36; cam.data.lens = focal / w * 36; cam.data.shift_x = (w / 2 - cx) / w; cam.data.shift_y = -(h / 2 - cy) / w; size = (w * z, h * z)
    else:
        at, to, wide, size = FREE[k]; cam.data.shift_x = cam.data.shift_y = 0; cam.location = at; cam.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); cam.data.sensor_width = 36; cam.data.sensor_fit = "HORIZONTAL"; cam.data.lens = 36 * (Vector(to) - Vector(at)).length / wide
    s.render.resolution_x, s.render.resolution_y = size; s.render.filepath = f"{out}/{k}.png"; bpy.ops.render.render(write_still=True)
