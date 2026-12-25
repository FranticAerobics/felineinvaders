# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Gravy in the studio: warm paper, one big soft lamp from above, a small one in the eyes.  Blender -b --factory-startup --python render.py -- <out folder> [views] [--size 2000] [--samples 192] [--blend file]"""
import sys, math, bpy, numpy as np
from pathlib import Path
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
taken = {i + d for i, a in enumerate(argv) if a.startswith("--") for d in (0, 1)}; out, *views = [a for i, a in enumerate(argv) if i not in taken]
RAW = Path(__file__).resolve().parents[2] / "models" / "gravy" / "raw"; bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene


def node(m, kind, **kw):
    n = m.node_tree.nodes.new(kind)
    for k, v in kw.items(): setattr(n, k, v)
    return n


def mesh(name, v, t, col=None):
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(t.size); me.loops.foreach_set("vertex_index", t.ravel())
    me.polygons.add(len(t)); me.polygons.foreach_set("loop_start", np.arange(0, t.size, 3)); me.update(); me.validate(); me.shade_smooth(); o = bpy.data.objects.new(name, me); s.collection.objects.link(o)
    if col is not None: me.color_attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[col, np.ones(len(v))].astype(np.float32).ravel())
    return o


def clay():
    """Matte clay: a little light goes in, and under the glass it is grainy."""
    m = bpy.data.materials.new("clay"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; L = m.node_tree.links; c = node(m, "ShaderNodeVertexColor", layer_name="col"); L.new(c.outputs[0], b.inputs["Base Color"])
    b.inputs["Specular IOR Level"].default_value = .32; b.inputs["Subsurface Weight"].default_value = .06; b.inputs["Subsurface Radius"].default_value = (.010, .004, .002); b.inputs["Subsurface Scale"].default_value = 1
    at = node(m, "ShaderNodeTexCoord"); fine = node(m, "ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 420; fine.inputs["Detail"].default_value = 4; big = node(m, "ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 60; big.inputs["Detail"].default_value = 5
    for q in (fine, big): L.new(at.outputs["Object"], q.inputs["Vector"])
    r = node(m, "ShaderNodeMapRange"); r.inputs["From Min"].default_value, r.inputs["From Max"].default_value, r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = .3, .7, .50, .74; L.new(big.outputs[0], r.inputs["Value"]); L.new(r.outputs[0], b.inputs["Roughness"])
    k = node(m, "ShaderNodeBump"); k.inputs["Strength"].default_value = .22; k.inputs["Distance"].default_value = .0012; L.new(fine.outputs[0], k.inputs["Height"]); L.new(k.outputs[0], b.inputs["Normal"]); return m


def eye(o, way):
    """Glass over a dark brown iris and a black pupil."""
    r = np.array([v.co.normalized()[:] for v in o.data.vertices]); a = np.degrees(np.arccos(np.clip(r @ (np.array(way) / np.linalg.norm(way)), -1, 1))); c = np.ones((len(a), 4), np.float32)
    ramp = [(0, (.003, .002, .002)), (15, (.003, .002, .002)), (20, (.026, .012, .006)), (36, (.050, .023, .011)), (46, (.016, .008, .005)), (52, (.010, .007, .005)), (180, (.010, .007, .005))]
    for k in range(3): c[:, k] = np.interp(a, [q for q, _ in ramp], [q[k] for _, q in ramp])
    o.data.color_attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())


d = np.load(RAW / "gravy.npz"); body = mesh("Gravy", d["v"], d["t"], d["col"]); body.data.materials.append(clay())
g = bpy.data.materials.new("eye"); g.use_nodes = True; b = g.node_tree.nodes["Principled BSDF"]; g.node_tree.links.new(node(g, "ShaderNodeVertexColor", layer_name="col").outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .10; b.inputs["Specular IOR Level"].default_value = .35
for q in (1, -1):
    e = d["eye"]; bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=120, radius=float(d["ball"]), location=(e[0], q * e[1], e[2])); o = bpy.context.object; o.name = "Eye " + ("left" if q > 0 else "right"); o.data.shade_smooth(); eye(o, (.42, q, .03)); o.data.materials.append(g)
# paper that curves up behind him, wherever the camera stands
r = [(0, 0)] + [(4.2 + 2.2 * math.sin(a), 2.2 - 2.2 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 24)] + [(6.4, 9)]; N = 96
v = np.array([(x * math.cos(2 * math.pi * k / N), x * math.sin(2 * math.pi * k / N), z) for x, z in r for k in range(N)], np.float32); t = np.array([q for i in range(len(r) - 1) for k in range(N) for q in ((i * N + k, (i + 1) * N + k, (i + 1) * N + (k + 1) % N), (i * N + k, (i + 1) * N + (k + 1) % N, i * N + (k + 1) % N))], np.int32)
p = mesh("Paper", v, t); m = bpy.data.materials.new("paper"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.90, .82, .70, 1); m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .9; p.data.materials.append(m)
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, .93, .84, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .35


def lamp(name, at, to, size, power, colour, rig):
    l = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA")); l.data.energy = power; l.data.size = size; l.data.color = colour; l.location = at; l.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(l); l.parent = rig


rig = bpy.data.objects.new("Lights, they turn with the camera", None); s.collection.objects.link(rig)      # set up for a camera that looks along +y
lamp("Big soft one", (-1.5, -1.9, 3.3), (0, 0, .45), 1.5, 92, (1, .95, .88), rig); lamp("Paper behind", (0, 3.0, 3.6), (0, 5.4, 1.2), 3.0, 95, (1, .95, .88), rig)
lamp("From the side", (2.8, -1.0, 1.5), (0, 0, .6), 1.2, 16, (1, .90, .78), rig); lamp("In the eyes", (-.7, -3.4, 2.0), (0, 0, .9), .35, 6, (1, .97, .92), rig)
s.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "METAL", "CUDA"):
    try: p.compute_device_type = kind; break
    except TypeError: pass
p.get_devices(); [setattr(q, "use", True) for q in p.devices]; s.cycles.device = "GPU"; s.cycles.samples = int(opt("--samples", 192)); s.cycles.use_denoising = True; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = float(opt("--exposure", .35))
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("c")); s.collection.objects.link(cam); s.camera = cam; cam.data.sensor_width = 36
# turn (0 looks at his right side, 90 at his face), height angle, what it looks at, how wide a piece of him, width and height
VIEW = {"hero": (52, 9, (.02, 0, .53), 1.56, (5, 4)), "side": (0, 4, (0, 0, .53), 1.66, (5, 4)), "front": (90, 4, (0, 0, .54), 1.32, (4, 5)), "left": (180, 4, (0, 0, .53), 1.66, (5, 4)), "rear": (270, 6, (0, 0, .54), 1.32, (4, 5)), "behind": (-48, 10, (0, 0, .50), 1.84, (5, 4)), "face": (52, 4, (.40, 0, .84), .72, (5, 4)), "face-left": (142, 3, (.42, 0, .84), .70, (5, 4)), "above": (30, 42, (0, 0, .5), 1.62, (5, 4))}
for k in views or list(VIEW):
    turn, up, to, wide, (a, b) = VIEW[k] if k in VIEW else (float(k), 6, (0, 0, .53), 1.75, (5, 4)); big = int(opt("--size", 2000)); far = 4.6; size = (big, big * b // a) if a > b else (big * a // b, big)
    q, e = math.radians(turn - 90), math.radians(up); cam.location = Vector(to) + far * Vector((math.cos(q) * math.cos(e), math.sin(q) * math.cos(e), math.sin(e))); cam.rotation_euler = (Vector(to) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.sensor_fit = "HORIZONTAL"; cam.data.lens = 36 * far / wide; rig.rotation_euler[2] = q + math.pi / 2
    s.render.resolution_x, s.render.resolution_y = size; s.render.filepath = str(Path(out).resolve() / (k + ".png")); bpy.ops.render.render(write_still=True)
if opt("--blend", None): bpy.ops.wm.save_as_mainfile(filepath=str(Path(opt("--blend", None)).resolve()), compress=True)
