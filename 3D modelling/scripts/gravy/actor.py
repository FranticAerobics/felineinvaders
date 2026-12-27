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
    """One material: clay, and what hands did to it. The coat was cut with a tool and left alone: raw, dull, a little dusty. The nose was rubbed with a thumb until it shone, the legs were stroked lengthwise, the lids and the ears were smoothed: there the grain is closed, light runs over it softly,
    and it shows fine pebbles, the way the thumb went and a few pale scuffs. paint.py says how much a spot was polished ("polish") and where the clay was closed at all ("hide")."""
    m = bpy.data.materials.new("Gravy clay"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; link = nt.links.new
    c, w, s, at, h, shine = (node(nt, "ShaderNodeAttribute", attribute_name=k) for k in ("tint", "wet", "smooth", "rest_position", "hide", "polish")); at = at.outputs["Vector"]; s, h, w, shine = s.outputs["Fac"], h.outputs["Fac"], w.outputs["Fac"], shine.outputs["Fac"]
    def maths(op, *x):
        n = node(nt, "ShaderNodeMath", operation=op); [link(q, n.inputs[i]) if hasattr(q, "node") else setattr(n.inputs[i], "default_value", q) for i, q in enumerate(x)]; return n.outputs[0]
    add, mul = (lambda *x: x[0] if len(x) == 1 else maths("ADD", x[0], add(*x[1:]))), (lambda *x: x[0] if len(x) == 1 else maths("MULTIPLY", x[0], mul(*x[1:])))
    less = lambda x: maths("SUBTRACT", 1., x); mix = lambda k, x, y: add(mul(x, less(k)), mul(y, k))
    def step(x, lo, hi): n = node(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); n.inputs["From Min"].default_value = lo; n.inputs["From Max"].default_value = hi; link(x, n.inputs["Value"]); return n.outputs["Result"]
    def cloud(scale, detail=2., rough=.5, where=at): n = node(nt, "ShaderNodeTexNoise", i_Scale=scale, i_Detail=detail, i_Roughness=rough); link(where, n.inputs["Vector"]); return n.outputs["Fac"]
    def pulled(*k): n = node(nt, "ShaderNodeVectorMath", operation="MULTIPLY"); n.inputs[1].default_value = k; link(at, n.inputs[0]); return n.outputs[0]
    def shaken(scale, much): n = node(nt, "ShaderNodeTexNoise", i_Scale=scale); link(at, n.inputs["Vector"]); k = node(nt, "ShaderNodeVectorMath", operation="SCALE"); k.inputs["Scale"].default_value = much; link(n.outputs["Color"], k.inputs[0]); o = node(nt, "ShaderNodeVectorMath", operation="ADD"); link(at, o.inputs[0]); link(k.outputs[0], o.inputs[1]); return o.outputs[0]
    def cells(scale, where): n = node(nt, "ShaderNodeTexVoronoi", i_Scale=scale); link(where, n.inputs["Vector"]); return n.outputs["Distance"]
    grain, dent, lump = cloud(620., 3., .62), cloud(95., 3.), cloud(26., 1.); high = node(nt, "ShaderNodeSeparateXYZ"); link(at, high.inputs[0]); head = step(high.outputs["Z"], .36, .52)
    raw = add(mul(grain, .42), mul(dent, .55), mul(lump, .9), mul(s, less(h), add(mul(cloud(170., 2.5, .6, pulled(.30, 1, 1)), .55), mul(step(cells(330., shaken(200., .0035)), .05, .5), -.10))))                                                      # as it was left by the tool: open and grainy
    pebble = step(cells(430., shaken(240., .0030)), .05, .52); lips = mul(head, step(high.outputs["Z"], .815, .775)); thumb = mix(maths("SUBTRACT", head, lips), mix(lips, cloud(120., 2.5, .6, pulled(1, 1, .16)), step(cloud(290., 2., .5, pulled(1, 1, .07)), .30, .70)), cloud(120., 2.5, .6, pulled(.20, 1, 1)))      # down the legs and the lips, along the nose
    def bridge(k):                                                       # the same clay seen along the bridge of his nose, which falls away to the front
        n = node(nt, "ShaderNodeVectorMath", operation="SUBTRACT"); link(at, n.inputs[0]); n.inputs[1].default_value = (.6, 0, .9); q = node(nt, "ShaderNodeVectorRotate", rotation_type="Y_AXIS"); q.inputs["Angle"].default_value = math.radians(-35); link(n.outputs[0], q.inputs["Vector"]); o = node(nt, "ShaderNodeVectorMath", operation="MULTIPLY"); o.inputs[1].default_value = (k, 1, 1); link(q.outputs[0], o.inputs[0]); return o.outputs[0]
    def creases(scale, where, wide): n = node(nt, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", i_Scale=scale); j = node(nt, "ShaderNodeTexNoise", i_Scale=scale * .6); link(where, j.inputs["Vector"]); g = node(nt, "ShaderNodeVectorMath", operation="SCALE"); g.inputs["Scale"].default_value = 1.1 / scale; link(j.outputs["Color"], g.inputs[0]); o = node(nt, "ShaderNodeVectorMath", operation="ADD"); link(where, o.inputs[0]); link(g.outputs[0], o.inputs[1]); link(o.outputs[0], n.inputs["Vector"]); return step(n.outputs["Distance"], .0, wide)
    nose = mul(head, less(lips)); leather = mix(step(cloud(30., 2.), .34, .62), add(mul(creases(300., bridge(.50), .16), .55), .45), mul(add(creases(215., bridge(.42), .13), creases(420., bridge(.6), .20)), .5)); combed = mix(mul(step(high.outputs["Z"], .845, .925), step(cloud(24., 2.), .30, .55)), .5, step(cloud(300., 2., .5, bridge(.045)), .34, .60))
    worked = mul(nose, add(mul(leather, .19), mul(combed, .22))); closed = add(worked, mul(pebble, mix(head, -.05, mul(lips, -.12))), mul(thumb, mix(head, .34, .15)), mul(dent, .34), mul(lump, .8), mul(grain, .05))
    fleck = lambda scale, seed: mul(step(cells(scale, shaken(90., .010)), .15, .07), step(cloud(seed, 2.), .56, .64)); scuff = mul(maths("MAXIMUM", fleck(105., 17.), fleck(190., 23.)), h)      # a few pale flecks where it was knocked
    bump = node(nt, "ShaderNodeBump", i_Strength=.62, i_Distance=.0018); link(add(mix(h, raw, closed), mul(scuff, -.10)), bump.inputs["Height"]); link(bump.outputs["Normal"], b.inputs["Normal"])
    shade = mix(h, add(mul(grain, .20), .90), add(mul(thumb, .16), mul(pebble, -.07), mul(nose, add(mul(leather, .10), mul(combed, .09), -.14)), .95)); tint = node(nt, "ShaderNodeVectorMath", operation="SCALE"); link(c.outputs["Color"], tint.inputs[0]); link(shade, tint.inputs["Scale"])
    pale = node(nt, "ShaderNodeMix", data_type="RGBA"); link(mul(scuff, .30), pale.inputs["Factor"]); link(tint.outputs[0], pale.inputs["A"]); pale.inputs["B"].default_value = (.36, .25, .18, 1); link(pale.outputs["Result"], b.inputs["Base Color"])
    rough = add(mix(shine, .80, .32), mul(grain, .12), mul(cloud(34., 3., .6), shine, .16), mul(scuff, .20)); link(maths("SUBTRACT", rough, mul(w, .34)), b.inputs["Roughness"])
    rim = node(nt, "ShaderNodeLayerWeight"); rim.inputs["Blend"].default_value = .5; rim = step(rim.outputs["Facing"], .45, .95); link(mul(mix(shine, .16, .62), mix(rim, 1., mix(h, .8, .30))), b.inputs["Specular IOR Level"])      # along his outline a lamp behind him would burn the clay white
    link(mix(h, .10, .03), b.inputs["Subsurface Weight"]); b.inputs["Subsurface Radius"].default_value = (.010, .004, .0025); b.inputs["Subsurface Scale"].default_value = 1.; link(mix(shine, .03, 0.), b.inputs["Sheen Weight"]); b.inputs["Sheen Roughness"].default_value = .6; b.inputs["Sheen Tint"].default_value = (1, .72, .55, 1); return m


def eye_look():
    """A bead of dark slate, polished but not wet."""
    m = bpy.data.materials.new("Gravy eye"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; c = node(nt, "ShaderNodeAttribute", attribute_name="iris"); nt.links.new(c.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .42; b.inputs["Coat Weight"].default_value = .28; b.inputs["Coat Roughness"].default_value = .10; b.inputs["Coat IOR"].default_value = 1.45; b.inputs["Specular IOR Level"].default_value = .10; return m


def iris(o, way):
    r = np.array([v.co.normalized()[:] for v in o.data.vertices]); w = np.array(way, float); w /= np.linalg.norm(w); a = np.degrees(np.arccos(np.clip(r @ w, -1, 1))); c = np.ones((len(a), 4), np.float32)
    ramp = [(0, (.004, .004, .0042)), (17, (.004, .004, .0042)), (21, (.012, .0095, .0082)), (38, (.018, .0140, .0118)), (50, (.0130, .0150, .0180)), (180, (.0130, .0150, .0180))]
    for k in range(3): c[:, k] = np.interp(a, [q for q, _ in ramp], [q[k] for _, q in ramp])
    h = np.clip((r[:, 2] + .17) / .11, 0, 1)[:, None]; h = h * h * (3 - 2 * h); c[:, :3] = (np.array((.022, .026, .032)) * (1 - h) + c[:, :3] * h) if len(c) else c[:, :3]      # below, where the light gets in between the lids, it is slate
    o.data.color_attributes.new("iris", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())


def build():
    d = dict(np.load(RAW / "form.npz")); s = pt = np.load(RAW / "skin.npz"); sc = bpy.context.scene; v, t = s["v"], s["t"]
    me = bpy.data.meshes.new("Gravy"); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(t.size); me.loops.foreach_set("vertex_index", t.ravel()); me.polygons.add(len(t)); me.polygons.foreach_set("loop_start", np.arange(0, t.size, 3)); me.update(); me.shade_smooth()
    me.color_attributes.new("tint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[pt["col"], np.ones(len(v))].astype(np.float32).ravel()); [me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", pt[k]) for k in ("wet", "smooth", "hide", "polish")]
    body = bpy.data.objects.new("Gravy", me); sc.collection.objects.link(body); me.materials.append(clay_look()); me.attributes.new("rest_position", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.ravel())
    out = dict(body=body, form=d, eyes=[], glints=[]); mat = eye_look()
    for q, e, name in zip((1, -1), d["eyes"], ("left", "right")):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=192, radius=float(d["ball"]), location=tuple(e)); x = bpy.context.object; x.name = f"Gravy eye {name}"; x.data.shade_smooth(); x.data.materials.append(mat); iris(x, (.42, q, .03)); out["eyes"].append(x)
    only = bpy.data.collections.new("Gravy eyes"); [only.objects.link(x) for x in out["eyes"]]
    for k, name in enumerate(("left", "right")):                        # a small window that only his eyes see
        e, T = d["eyes"][k], d["turn"][k]; ahead = 1 if T[0][0] > 0 else -1; at = e + T.T @ np.array([ahead * .34, -.16, 1.10]); l = light(at, e, .22, .62, (.93, .96, 1)); l.name = l.data.name = f"Gravy glint {name}"; l.data.shape = "ELLIPSE"; l.data.size_y = .74; l["eye"], l["out"], l["up"], l["ball"] = list(map(float, e)), list(map(float, T[2])), list(map(float, T[1])), float(d["ball"]); l.light_linking.receiver_collection = only; l.light_linking.blocker_collection = only; out["glints"].append(l)
    return out


def metal(samples):
    s = bpy.context.scene; s.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(q, "use", True) for q in p.devices]; s.cycles.device = "GPU"; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.cycles.max_bounces = 8


def light(at, to, power, size, colour):
    l = bpy.data.objects.new("light", bpy.data.lights.new("light", "AREA")); l.data.energy = power; l.data.size = size; l.data.color = colour; l.location = at; l.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(l); return l


VIEWS = {"face": ((2.65, -2.6, 1.32), (.50, 0, .925), .74, (1200, 1000)), "eye": ((1.2, -2.6, 1.1), (.4, -.12, .92), .26, (1200, 840)), "nose": ((3, -.9, 1.09), (.66, 0, .87), .38, (1200, 1080)), "near": ((3.4, 0, .98), (.45, 0, .925), .68, (1000, 1100)), "profile": ((.48, -3.6, 1.03), (.47, 0, .92), .84, (1200, 1000)),
         "whole": ((2.8, -2.2, 1.0), (.03, 0, .57), 1.76, (1500, 1200)), "side": ((.02, -4, .85), (.02, 0, .56), 1.84, (1500, 1150)), "rear": ((-2.9, 1.9, 1.1), (0, 0, .57), 1.72, (1400, 1200)), "feet": ((1.6, -2.2, .7), (.10, -.05, .15), .62, (1300, 900)), "hind": ((1.0, -2.4, .7), (-.46, -.05, .20), .62, (1300, 900)), "back": ((-.6, -2.2, 1.8), (-.15, -.1, .80), .55, (1300, 1000)), "crown": ((1.7, -1.9, 2.1), (.30, -.04, 1.0), .34, (1200, 900)), "ear": ((1.6, -2.2, 1.6), (.22, -.12, 1.0), .26, (1200, 900))}


def studio(cut=False):
    """The light of his own pictures, solved out of seven of them: a big soft lamp above, one before his nose, one behind, and no colour in any of them; and a floor. cut: only his shadow is left of the floor, on a clear background; pack.py puts paper under it."""
    s = bpy.context.scene; bpy.ops.mesh.primitive_plane_add(size=30); f = bpy.context.object; g = bpy.data.materials.new("floor"); g.use_nodes = True; g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.75, .72, .67, 1); g.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .9; f.data.materials.append(g)
    if cut: f.is_shadow_catcher = True; s.render.film_transparent = True; s.render.image_settings.color_mode = "RGBA"
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, .98, .95, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .30
    light((.25, -.10, 3.2), (.25, 0, .6), 60, 1.5, (1, 1, 1)); light((3.0, -.4, 1.7), (.3, 0, .7), 15, 1.2, (1, 1, 1)); light((.9, -2.6, 1.8), (.2, 0, .6), 22, 1.3, (1, 1, 1)); light((-1.9, -.8, 2.6), (.1, 0, .6), 16, 1.4, (1, 1, 1)); s.view_settings.view_transform = "Standard"; s.view_settings.look = "None"


EXPOSED = dict(face=-.24, near=-.24, nose=-.24, eye=-.50, back=-.55, crown=-.50, ear=-.40)      # close to the lamps the picture is exposed for the clay in it, as a photographer would, so that the rust stays the rust of his pictures


def shoot(folder, views, scale=1., before=""):
    s = bpy.context.scene; cam = bpy.data.objects.get("c") or bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.camera or s.collection.objects.link(cam); s.camera = cam
    for k in views:
        at, to, wide, size = VIEWS[k]; cam.location = at; cam.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); cam.data.sensor_width = 36; cam.data.sensor_fit = "HORIZONTAL"; cam.data.lens = 36 * (Vector(to) - Vector(at)).length / wide; s.render.resolution_x, s.render.resolution_y = (int(q * scale) for q in size); s.view_settings.exposure = EXPOSED.get(k, 0.); s.render.filepath = f"{folder}/{before}{k}.png"; before and __import__("poses").spark(); bpy.ops.render.render(write_still=True); print("shot", k, flush=True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True)
    if a[0] == "save":                                                  # the actor himself, ready to be put into a scene
        sys.path.insert(0, str(Path(__file__).parent)); import rig; out = rig.rig(build()); c = bpy.data.collections.new("Gravy"); s = bpy.context.scene; s.collection.children.link(c)
        for o in list(s.collection.objects): c.objects.link(o); s.collection.objects.unlink(o)
        s.unit_settings.system = "METRIC"; bpy.ops.wm.save_as_mainfile(filepath=str(RAW.parent / "gravy.blend"), compress=False); print("saved", len(c.objects), "parts")
    else: build(); studio(True); metal(96); os.makedirs(a[0], exist_ok=True); shoot(a[0], a[1:] or ["whole", "face"])
