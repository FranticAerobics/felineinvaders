# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Gravy put together: his clay skin and his eyes. Other scripts import build(); on its own it takes pictures.

    Blender -b --factory-startup --python actor.py -- <out folder> [views]
"""
import math, os, sys
import bpy, numpy as np
from mathutils import Vector
from pathlib import Path

RAW = Path(__file__).resolve().parents[2] / "models" / "gravy" / "raw"


def node(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if k.startswith("i_"): n.inputs[k[2:].replace("_", " ")].default_value = v
        else: setattr(n, k, v)
    return n


def clay_look():
    """Modelling clay: soft, dull, a little see-through at the edges, with the grain of the clay and here and there the print of a finger on the smooth parts."""
    m = bpy.data.materials.new("Gravy clay"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; link = nt.links.new
    c, w, s, at = (node(nt, "ShaderNodeAttribute", attribute_name=k) for k in ("tint", "wet", "smooth", "rest_position")); link(c.outputs["Color"], b.inputs["Base Color"]); maths = lambda op, x, y: (lambda n: ([link(q, n.inputs[i]) if hasattr(q, "node") else setattr(n.inputs[i], "default_value", q) for i, q in enumerate((x, y))], n.outputs[0])[1])(node(nt, "ShaderNodeMath", operation=op))
    def cloud(scale, detail=2., rough=.5): n = node(nt, "ShaderNodeTexNoise", i_Scale=scale, i_Detail=detail, i_Roughness=rough); link(at.outputs["Vector"], n.inputs["Vector"]); return n.outputs["Fac"]
    way = node(nt, "ShaderNodeVectorMath", operation="MULTIPLY"); way.inputs[1].default_value = (.16, 1, 1); link(at.outputs["Vector"], way.inputs[0]); tool = node(nt, "ShaderNodeTexNoise", i_Scale=150., i_Detail=2., i_Roughness=.6); link(way.outputs[0], tool.inputs["Vector"])      # the marks a tool leaves when it is drawn along the clay
    grain, dent, lump = cloud(620., 3., .6), cloud(95., 3.), cloud(26., 1.)
    cell = node(nt, "ShaderNodeTexVoronoi", i_Scale=13.); bend = node(nt, "ShaderNodeVectorMath", operation="ADD"); wob = node(nt, "ShaderNodeTexNoise", i_Scale=30.); link(at.outputs["Vector"], wob.inputs["Vector"]); less = node(nt, "ShaderNodeVectorMath", operation="SCALE"); less.inputs["Scale"].default_value = .012; link(wob.outputs["Color"], less.inputs[0]); link(at.outputs["Vector"], bend.inputs[0]); link(less.outputs[0], bend.inputs[1]); link(bend.outputs[0], cell.inputs["Vector"])
    ridge = maths("ADD", maths("MULTIPLY", maths("SINE", maths("MULTIPLY", cell.outputs["Distance"], 2 * math.pi * 1 / (13 * .0042)), 0), .5), .5); near = node(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); near.inputs["From Min"].default_value = .34; near.inputs["From Max"].default_value = .16; link(cell.outputs["Distance"], near.inputs["Value"]); some = node(nt, "ShaderNodeSeparateColor"); link(cell.outputs["Color"], some.inputs[0])
    prints = maths("MULTIPLY", maths("MULTIPLY", ridge, maths("MULTIPLY", near.outputs["Result"], maths("GREATER_THAN", some.outputs[0], .60))), s.outputs["Fac"]); height = maths("ADD", maths("ADD", maths("MULTIPLY", grain, .16), maths("MULTIPLY", dent, maths("ADD", maths("MULTIPLY", s.outputs["Fac"], .75), .45))), maths("ADD", maths("MULTIPLY", lump, .9), maths("ADD", maths("MULTIPLY", prints, .30), maths("MULTIPLY", maths("MULTIPLY", tool.outputs["Fac"], s.outputs["Fac"]), .62))))
    bump = node(nt, "ShaderNodeBump", i_Strength=.55, i_Distance=.0016); link(height, bump.inputs["Height"]); link(bump.outputs["Normal"], b.inputs["Normal"])
    dull = maths("ADD", maths("MULTIPLY", grain, .16), maths("SUBTRACT", .55, maths("MULTIPLY", w.outputs["Fac"], .34))); link(dull, b.inputs["Roughness"])
    b.inputs["Subsurface Weight"].default_value = .10; b.inputs["Subsurface Radius"].default_value = (.010, .004, .0025); b.inputs["Subsurface Scale"].default_value = 1.; b.inputs["Specular IOR Level"].default_value = .30; return m


def eye_look():
    """A glass bead, nearly black, with a warm brown glow in it."""
    m = bpy.data.materials.new("Gravy eye"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; c = node(nt, "ShaderNodeAttribute", attribute_name="iris"); nt.links.new(c.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .30; b.inputs["Coat Weight"].default_value = 1.; b.inputs["Coat Roughness"].default_value = .03; b.inputs["Coat IOR"].default_value = 1.45; b.inputs["Specular IOR Level"].default_value = .2; return m


def iris(o, way):
    r = np.array([v.co.normalized()[:] for v in o.data.vertices]); w = np.array(way, float); w /= np.linalg.norm(w); a = np.degrees(np.arccos(np.clip(r @ w, -1, 1))); c = np.ones((len(a), 4), np.float32)
    ramp = [(0, (.002, .0015, .001)), (17, (.002, .0015, .001)), (21, (.020, .009, .0045)), (38, (.032, .0145, .0068)), (50, (.008, .005, .004)), (180, (.006, .004, .0035))]
    for k in range(3): c[:, k] = np.interp(a, [q for q, _ in ramp], [q[k] for _, q in ramp])
    o.data.color_attributes.new("iris", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())


def build():
    d = dict(np.load(RAW / "form.npz")); s = pt = np.load(RAW / "skin.npz"); sc = bpy.context.scene; v, t = s["v"], s["t"]
    me = bpy.data.meshes.new("Gravy"); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(t.size); me.loops.foreach_set("vertex_index", t.ravel()); me.polygons.add(len(t)); me.polygons.foreach_set("loop_start", np.arange(0, t.size, 3)); me.update(); me.shade_smooth()
    me.color_attributes.new("tint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[pt["col"], np.ones(len(v))].astype(np.float32).ravel()); [me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", pt[k]) for k in ("wet", "smooth")]
    body = bpy.data.objects.new("Gravy", me); sc.collection.objects.link(body); me.materials.append(clay_look()); me.attributes.new("rest_position", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.ravel())
    out = dict(body=body, form=d, eyes=[], glints=[]); mat = eye_look()
    for q, e, name in zip((1, -1), d["eyes"], ("left", "right")):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=192, radius=float(d["ball"]), location=tuple(e)); x = bpy.context.object; x.name = f"Gravy eye {name}"; x.data.shade_smooth(); x.data.materials.append(mat); iris(x, (.42, q, .03)); out["eyes"].append(x)
    only = bpy.data.collections.new("Gravy eyes"); [only.objects.link(x) for x in out["eyes"]]
    for k, name in enumerate(("left", "right")):                        # a small window that only his eyes see
        e, T = d["eyes"][k], d["turn"][k]; ahead = 1 if T[0][0] > 0 else -1; at = e + T.T @ np.array([ahead * .34, -.16, 1.10]); l = light(at, e, 1.1, .34, (1, .97, .92)); l.name = l.data.name = f"Gravy glint {name}"; l.data.shape = "ELLIPSE"; l.data.size_y = .42; l["eye"], l["out"], l["up"], l["ball"] = list(map(float, e)), list(map(float, T[2])), list(map(float, T[1])), float(d["ball"]); l.light_linking.receiver_collection = only; l.light_linking.blocker_collection = only; out["glints"].append(l)
    return out


def metal(samples):
    s = bpy.context.scene; s.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(q, "use", True) for q in p.devices]; s.cycles.device = "GPU"; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.cycles.max_bounces = 8


def light(at, to, power, size, colour):
    l = bpy.data.objects.new("light", bpy.data.lights.new("light", "AREA")); l.data.energy = power; l.data.size = size; l.data.color = colour; l.location = at; l.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(l); return l


VIEWS = {"face": ((2.6, -2.6, 1.25), (.47, 0, .84), .66, (1200, 1000)), "eye": ((1.2, -2.6, 1.1), (.4, -.12, .92), .26, (1200, 840)), "nose": ((3, -.9, 1.0), (.6, 0, .8), .36, (1200, 1080)), "near": ((3.4, 0, .90), (.4, 0, .86), .62, (1000, 1100)), "profile": ((.45, -3.6, .95), (.42, 0, .84), .80, (1200, 1000)),
         "whole": ((2.8, -2.2, 1.0), (0, 0, .52), 1.62, (1500, 1200)), "side": ((0, -4, .8), (0, 0, .52), 1.7, (1500, 1150)), "rear": ((-2.9, 1.9, 1.1), (0, 0, .52), 1.6, (1400, 1200)), "feet": ((1.6, -2.2, .7), (.10, -.05, .15), .62, (1300, 900)), "hind": ((1.0, -2.4, .7), (-.46, -.05, .20), .62, (1300, 900)), "back": ((-.6, -2.2, 1.8), (-.15, -.1, .80), .55, (1300, 1000)), "crown": ((1.7, -1.9, 2.1), (.30, -.04, 1.0), .34, (1200, 900)), "ear": ((1.6, -2.2, 1.6), (.22, -.12, 1.0), .26, (1200, 900))}


def studio(cut=False):
    """Warm lamps and a floor. cut: only his shadow is left of the floor, on a clear background; pack.py puts paper under it."""
    s = bpy.context.scene; bpy.ops.mesh.primitive_plane_add(size=30); f = bpy.context.object; g = bpy.data.materials.new("floor"); g.use_nodes = True; g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.62, .50, .38, 1); g.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .9; f.data.materials.append(g)
    if cut: f.is_shadow_catcher = True; s.render.film_transparent = True; s.render.image_settings.color_mode = "RGBA"
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, .90, .80, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .45
    light((1.4, -2.4, 2.9), (.1, 0, .6), 95, 1.1, (1, .93, .84)); light((-2.4, 2.0, 2.2), (0, 0, .7), 70, .8, (1, .88, .74)); light((3.2, 1.6, 1.2), (.3, 0, .7), 16, 1.2, (.90, .94, 1)); s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"


def shoot(folder, views, scale=1., before=""):
    s = bpy.context.scene; cam = bpy.data.objects.get("c") or bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.camera or s.collection.objects.link(cam); s.camera = cam
    for k in views:
        at, to, wide, size = VIEWS[k]; cam.location = at; cam.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); cam.data.sensor_width = 36; cam.data.sensor_fit = "HORIZONTAL"; cam.data.lens = 36 * (Vector(to) - Vector(at)).length / wide; s.render.resolution_x, s.render.resolution_y = (int(q * scale) for q in size); s.render.filepath = f"{folder}/{before}{k}.png"; before and __import__("poses").spark(); bpy.ops.render.render(write_still=True); print("shot", k, flush=True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True)
    if a[0] == "save":                                                  # the actor himself, ready to be put into a scene
        sys.path.insert(0, str(Path(__file__).parent)); import rig; out = rig.rig(build()); c = bpy.data.collections.new("Gravy"); s = bpy.context.scene; s.collection.children.link(c)
        for o in list(s.collection.objects): c.objects.link(o); s.collection.objects.unlink(o)
        s.unit_settings.system = "METRIC"; bpy.ops.wm.save_as_mainfile(filepath=str(RAW.parent / "gravy.blend"), compress=False); print("saved", len(c.objects), "parts")
    else: build(); studio(True); metal(96); os.makedirs(a[0], exist_ok=True); shoot(a[0], a[1:] or ["whole", "face"])
