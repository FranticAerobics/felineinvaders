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
    """Two things in one skin, and where they meet one turns into the other. The coat is modelling clay: dull, a little powdery, soft at the edges, with the grain of the clay and here and there the print of a finger.
    The muzzle and the lower legs are hard dark skin: fine pebbles with cracks between them, a few long wrinkles, a faint shine that is worn unevenly, and a little dust. paint.py says how much of which."""
    m = bpy.data.materials.new("Gravy skin"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; link = nt.links.new
    c, w, s, at, h = (node(nt, "ShaderNodeAttribute", attribute_name=k) for k in ("tint", "wet", "smooth", "rest_position", "hide")); at = at.outputs["Vector"]; s, h, w = s.outputs["Fac"], h.outputs["Fac"], w.outputs["Fac"]
    def maths(op, *x):
        n = node(nt, "ShaderNodeMath", operation=op); [link(q, n.inputs[i]) if hasattr(q, "node") else setattr(n.inputs[i], "default_value", q) for i, q in enumerate(x)]; return n.outputs[0]
    add, mul = (lambda *x: x[0] if len(x) == 1 else maths("ADD", x[0], add(*x[1:]))), (lambda *x: x[0] if len(x) == 1 else maths("MULTIPLY", x[0], mul(*x[1:])))
    mix = lambda k, x, y: add(mul(x, maths("SUBTRACT", 1., k)), mul(y, k))
    def step(x, lo, hi): n = node(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); n.inputs["From Min"].default_value = lo; n.inputs["From Max"].default_value = hi; link(x, n.inputs["Value"]); return n.outputs["Result"]
    def cloud(scale, detail=2., rough=.5, where=at): n = node(nt, "ShaderNodeTexNoise", i_Scale=scale, i_Detail=detail, i_Roughness=rough); link(where, n.inputs["Vector"]); return n.outputs["Fac"]
    def pulled(*k): n = node(nt, "ShaderNodeVectorMath", operation="MULTIPLY"); n.inputs[1].default_value = k; link(at, n.inputs[0]); return n.outputs[0]
    def shaken(scale, much): n = node(nt, "ShaderNodeTexNoise", i_Scale=scale); link(at, n.inputs["Vector"]); k = node(nt, "ShaderNodeVectorMath", operation="SCALE"); k.inputs["Scale"].default_value = much; link(n.outputs["Color"], k.inputs[0]); o = node(nt, "ShaderNodeVectorMath", operation="ADD"); link(at, o.inputs[0]); link(k.outputs[0], o.inputs[1]); return o.outputs[0]
    def cells(scale, where, what="F1"): n = node(nt, "ShaderNodeTexVoronoi", i_Scale=scale); n.feature = what; link(where, n.inputs["Vector"]); return n
    grain, dent, lump, tool = cloud(620., 3., .6), cloud(95., 3.), cloud(26., 1.), cloud(150., 2., .6, pulled(.16, 1, 1))      # tool: the marks it leaves when it is drawn along the clay
    cell = cells(13., shaken(30., .012)); some = node(nt, "ShaderNodeSeparateColor"); link(cell.outputs["Color"], some.inputs[0]); ridge = add(mul(maths("SINE", mul(cell.outputs["Distance"], 2 * math.pi / (13 * .0042))), .5), .5); prints = mul(ridge, step(cell.outputs["Distance"], .34, .16), maths("GREATER_THAN", some.outputs[0], .60), s)
    clay = add(mul(grain, .30), mul(dent, add(mul(s, .55), .55)), mul(lump, .9), mul(prints, .30), mul(tool, s, .62))
    edge = cells(410., shaken(260., .0026), "DISTANCE_TO_EDGE").outputs["Distance"]; big = cells(120., shaken(70., .010), "DISTANCE_TO_EDGE").outputs["Distance"]; pebble = step(edge, 0., .30); plate = step(big, 0., .16); worn = step(cloud(34., 3., .6), .36, .66)
    fold = lambda scale, where, thin: step(maths("ABSOLUTE", maths("SUBTRACT", cloud(scale, 2.5, .55, where), .5)), 0., thin)      # a long wrinkle runs where a slow noise crosses its middle
    long, across = fold(38., pulled(1, 1, .30), .034), fold(46., pulled(.55, .55, 1.7), .030); fine = cloud(900., 2., .6)
    hard = add(mul(pebble, add(mul(worn, .17), .09)), mul(plate, .09), mul(long, .20), mul(across, .15), mul(dent, .55), mul(lump, .9), mul(fine, .10))
    bump = node(nt, "ShaderNodeBump", i_Strength=.62, i_Distance=.0018); link(mix(h, clay, hard), bump.inputs["Height"]); link(bump.outputs["Normal"], b.inputs["Normal"])
    crack = mul(add(mul(pebble, .13), .87), add(mul(plate, .06), .94), add(mul(long, .15), .85), add(mul(across, .10), .90)); dust = mul(step(cells(150., shaken(60., .02)).outputs["Distance"], .13, .06), step(cloud(21., 2.), .54, .66)); shade = mix(h, add(mul(grain, .16), .92), add(mul(crack, add(mul(worn, .20), .90)), mul(dust, .9)))
    tint = node(nt, "ShaderNodeVectorMath", operation="SCALE"); link(c.outputs["Color"], tint.inputs[0]); link(shade, tint.inputs["Scale"]); link(tint.outputs[0], b.inputs["Base Color"])
    rough = mix(h, add(mul(grain, .16), .62), add(mul(worn, -.13), mul(fine, .14), mul(crack, -.10), .62)); link(maths("SUBTRACT", rough, mul(w, .34)), b.inputs["Roughness"])
    rim = node(nt, "ShaderNodeLayerWeight"); rim.inputs["Blend"].default_value = .5; rim = step(rim.outputs["Facing"], .45, .95); link(mix(h, .22, mix(rim, .46, .05)), b.inputs["Specular IOR Level"])      # along his outline a lamp behind him would burn the skin white
    link(mix(h, .11, .02), b.inputs["Subsurface Weight"]); b.inputs["Subsurface Radius"].default_value = (.010, .004, .0025); b.inputs["Subsurface Scale"].default_value = 1.; link(mix(h, .06, 0.), b.inputs["Sheen Weight"]); b.inputs["Sheen Roughness"].default_value = .6; b.inputs["Sheen Tint"].default_value = (1, .72, .55, 1); return m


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
    me.color_attributes.new("tint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[pt["col"], np.ones(len(v))].astype(np.float32).ravel()); [me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", pt[k]) for k in ("wet", "smooth", "hide")]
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
