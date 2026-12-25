# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Gravy put together: the skin, a million strands that hold on to it, and his eyes. Other scripts import build(); on its own it takes pictures.

    Blender -b --factory-startup --python actor.py -- <out folder> [share of the strands] [views]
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


def skin_look():
    """Leather where it is bare: fine grain, damp at the nose, lips and lids."""
    m = bpy.data.materials.new("Gravy skin"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; link = nt.links.new
    c = node(nt, "ShaderNodeAttribute", attribute_name="tint"); w = node(nt, "ShaderNodeAttribute", attribute_name="wet"); at = node(nt, "ShaderNodeAttribute", attribute_name="rest_position")
    link(c.outputs["Color"], b.inputs["Base Color"]); r = node(nt, "ShaderNodeMapRange"); r.inputs["To Min"].default_value = .66; r.inputs["To Max"].default_value = .16; link(w.outputs["Fac"], r.inputs["Value"])
    grain = node(nt, "ShaderNodeTexNoise", i_Scale=420., i_Detail=3.); link(at.outputs["Vector"], grain.inputs["Vector"]); mix = node(nt, "ShaderNodeMath", operation="MULTIPLY_ADD"); mix.inputs[1].default_value = .16; link(grain.outputs["Fac"], mix.inputs[0]); add = node(nt, "ShaderNodeMath", operation="SUBTRACT"); add.inputs[1].default_value = .08; link(r.outputs["Result"], add.inputs[0]); link(add.outputs[0], mix.inputs[2]); link(mix.outputs[0], b.inputs["Roughness"])
    cell = node(nt, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", i_Scale=260.); link(at.outputs["Vector"], cell.inputs["Vector"]); sm = node(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); sm.inputs["From Max"].default_value = .18; link(cell.outputs["Distance"], sm.inputs["Value"]); h = node(nt, "ShaderNodeMath", operation="MULTIPLY_ADD"); h.inputs[1].default_value = .5; link(grain.outputs["Fac"], h.inputs[0]); 
    lea = node(nt, "ShaderNodeAttribute", attribute_name="leather"); amt = node(nt, "ShaderNodeMath", operation="MULTIPLY"); link(sm.outputs["Result"], amt.inputs[0]); link(lea.outputs["Fac"], amt.inputs[1]); link(amt.outputs[0], h.inputs[2])
    bump = node(nt, "ShaderNodeBump", i_Strength=.20, i_Distance=.0005); link(h.outputs[0], bump.inputs["Height"]); link(bump.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Subsurface Weight"].default_value = .12; b.inputs["Subsurface Radius"].default_value = (.010, .004, .002); b.inputs["Subsurface Scale"].default_value = 1.; b.inputs["Specular IOR Level"].default_value = .42
    return m


def hair_look():
    m = bpy.data.materials.new("Gravy fur"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); link = nt.links.new
    a, z = (node(nt, "ShaderNodeAttribute", attribute_name=k, attribute_type="GEOMETRY") for k in ("root_tint", "tip_tint")); i = node(nt, "ShaderNodeHairInfo"); mix = node(nt, "ShaderNodeMix", data_type="RGBA"); link(i.outputs["Intercept"], mix.inputs["Factor"]); link(a.outputs["Color"], mix.inputs[6]); link(z.outputs["Color"], mix.inputs[7])
    h = node(nt, "ShaderNodeBsdfHairPrincipled", parametrization="COLOR"); h.inputs["Roughness"].default_value = .42; h.inputs["Radial Roughness"].default_value = .55; h.inputs["Coat"].default_value = 0.; h.inputs["Random Roughness"].default_value = .25; link(mix.outputs[2], h.inputs["Color"]); link(i.outputs["Random"], h.inputs["Random"]); o = node(nt, "ShaderNodeOutputMaterial"); link(h.outputs[0], o.inputs["Surface"]); return m


def eye_look():
    """One ball: a wet clear coat over a brown iris with fibres in it."""
    m = bpy.data.materials.new("Gravy eye"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; link = nt.links.new
    c = node(nt, "ShaderNodeAttribute", attribute_name="iris"); link(c.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .35; b.inputs["Coat Weight"].default_value = 1.; b.inputs["Coat Roughness"].default_value = .02; b.inputs["Coat IOR"].default_value = 1.38; b.inputs["Specular IOR Level"].default_value = 0.; return m


def iris(o, way, seed):
    r = np.array([v.co.normalized()[:] for v in o.data.vertices]); w = np.array(way, float); w /= np.linalg.norm(w); u = np.cross(w, (0, 0, 1)); u /= np.linalg.norm(u); q = np.cross(w, u); a = np.degrees(np.arccos(np.clip(r @ w, -1, 1))); th = np.arctan2(r @ q, r @ u); rng = np.random.default_rng(seed)
    fib = sum(rng.normal(0, 1 / math.sqrt(k)) * np.sin(k * th + rng.uniform(0, 6.3) + a * .05) for k in range(5, 60, 3)); pupil = 15.5 + .5 * np.sin(2 * th + seed); at = np.where(a < pupil, 0, np.where(a < 52, 10 + (a - pupil) / (52 - pupil) * 42, a)); c = np.zeros((len(a), 4), np.float32); c[:, 3] = 1
    ramp = [(0, (.0015, .001, .001)), (10, (.0015, .001, .001)), (13, (.016, .0065, .0028)), (18, (.040, .0165, .0068)), (31, (.062, .026, .0105)), (43, (.028, .012, .0055)), (50, (.006, .004, .003)), (62, (.012, .008, .007)), (78, (.05, .032, .027)), (180, (.06, .04, .035))]
    for k in range(3): c[:, k] = np.interp(at, [q for q, _ in ramp], [q[k] for _, q in ramp])
    k = (at > 11) & (at < 49); c[k, :3] *= np.exp(.16 * fib[k])[:, None]; o.data.color_attributes.new("iris", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())


def build(share=1., fur=True):
    d = dict(np.load(RAW / "form.npz")); s = np.load(RAW / "skin.npz"); pt = np.load(RAW / "paint.npz"); sc = bpy.context.scene; v, t, uv = s["v"], s["t"], s["uv"]
    me = bpy.data.meshes.new("Gravy"); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(t.size); me.loops.foreach_set("vertex_index", t.ravel()); me.polygons.add(len(t)); me.polygons.foreach_set("loop_start", np.arange(0, t.size, 3)); me.update(); me.shade_smooth()
    me.uv_layers.new(name="flat").data.foreach_set("uv", uv.ravel()); me.color_attributes.new("tint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[pt["col"], np.ones(len(v))].astype(np.float32).ravel()); [me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", pt[k]) for k in ("wet", "leather")]
    body = bpy.data.objects.new("Gravy", me); sc.collection.objects.link(body); me.materials.append(skin_look()); body.add_rest_position_attribute = True; me.attributes.new("rest_position", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.ravel())
    out = dict(body=body, form=d)
    if fur:
        g = np.load(RAW / "groom.npz"); keep = np.arange(len(g["p"])) if share >= 1 else np.sort(np.random.default_rng(1).choice(len(g["p"]), int(share * len(g["p"])), replace=False)); look = hair_look()
        ng = bpy.data.node_groups.new("Hold on to the skin", "GeometryNodeTree"); [ng.interface.new_socket("Geometry", in_out=q, socket_type="NodeSocketGeometry") for q in ("INPUT", "OUTPUT")]; i, o, w = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput"), ng.nodes.new("GeometryNodeDeformCurvesOnSurface"); ng.links.new(i.outputs[0], w.inputs[0]); ng.links.new(w.outputs[0], o.inputs[0])
        def strands(name, p, fat, at, a, z, thin):
            k, n = p.shape[:2]; cu = bpy.data.hair_curves.new(name); cu.add_curves([n] * k); cu.position_data.foreach_set("vector", p.ravel()); T = np.linspace(0, 1, n); cu.attributes.new("radius", "FLOAT", "POINT").data.foreach_set("value", (fat[:, None] * (1 - thin * T ** 1.6)).astype(np.float32).ravel())
            for q, c in (("root_tint", a), ("tip_tint", z)): cu.attributes.new(q, "FLOAT_COLOR", "CURVE").data.foreach_set("color", np.c_[c, np.ones(k)].astype(np.float32).ravel())
            cu.attributes.new("surface_uv_coordinate", "FLOAT2", "CURVE").data.foreach_set("vector", at.ravel()); cu.materials.append(look); cu.surface = body; cu.surface_uv_map = "flat"; h = bpy.data.objects.new(name, cu); sc.collection.objects.link(h); h.parent = body; h.modifiers.new("Hold on to the skin", "NODES").node_group = ng; return h
        out["fur"] = strands("Gravy fur", g["p"][keep], g["thick"][keep] / (min(share, 1.) ** .5), g["uv"][keep], g["root"][keep], g["tip"][keep], .82); out["whiskers"] = strands("Gravy whiskers", g["w_p"], g["w_thick"], g["w_uv"], g["w_tint"], g["w_tint"] * 1.3, .85)
    mat = eye_look(); out["eyes"] = []
    for q, e, name in zip((1, -1), d["eyes"], ("left", "right")):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=192, radius=float(d["ball"]), location=tuple(e)); x = bpy.context.object; x.name = f"Gravy eye {name}"; x.data.shade_smooth(); x.data.materials.append(mat); iris(x, (.42, q, .03), 3 + q); out["eyes"].append(x)
    wet = bpy.data.materials.new("Gravy tears"); wet.use_nodes = True; b = wet.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (1, .97, .95, 1); b.inputs["Roughness"].default_value = .03; b.inputs["Transmission Weight"].default_value = .92; b.inputs["IOR"].default_value = 1.336; b.inputs["Specular IOR Level"].default_value = .9
    out["tears"], out["glints"] = [], []; only = bpy.data.collections.new("Gravy eyes"); [only.objects.link(x) for x in out["eyes"]]
    for k, name in enumerate(("left", "right")):                        # the wet line on the lower lid, and a small window that only his eyes see
        line, e, T = pt["tears"][k], d["eyes"][k], d["turn"][k]; cu = bpy.data.curves.new(f"Gravy tear {name}", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("NURBS"); sp.points.add(len(line) - 1); sp.points.foreach_set("co", np.c_[line, np.ones(len(line))].astype(np.float32).ravel()); sp.points.foreach_set("radius", (np.sin(np.pi * np.linspace(.04, .96, len(line))) ** .5).astype(np.float32)); sp.use_endpoint_u = True; cu.bevel_depth = .00105; cu.bevel_resolution = 6; o = bpy.data.objects.new(cu.name, cu); sc.collection.objects.link(o); cu.materials.append(wet); out["tears"].append(o)
        ahead = 1 if T[0][0] > 0 else -1; at = e + T.T @ np.array([ahead * .30, .62, 1.05]); l = light(at, e, 1.6, .75, (1, .97, .92)); l.name = l.data.name = f"Gravy glint {name}"; l.data.shape = "RECTANGLE"; l.data.size_y = .95; l.light_linking.receiver_collection = only; l.light_linking.blocker_collection = only; out["glints"].append(l)
    return out


def metal(samples):
    s = bpy.context.scene; s.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(q, "use", True) for q in p.devices]; s.cycles.device = "GPU"; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.render.hair_type = "STRAND"; s.cycles_curves.shape = "RIBBONS"; s.cycles_curves.subdivisions = 3; s.cycles.max_bounces = 16; s.cycles.transmission_bounces = 12; s.cycles.transparent_max_bounces = 16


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
        at, to, wide, size = VIEWS[k]; cam.location = at; cam.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); cam.data.sensor_width = 36; cam.data.sensor_fit = "HORIZONTAL"; cam.data.lens = 36 * (Vector(to) - Vector(at)).length / wide; s.render.resolution_x, s.render.resolution_y = (int(q * scale) for q in size); s.render.filepath = f"{folder}/{before}{k}.png"; bpy.ops.render.render(write_still=True); print("shot", k, flush=True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True)
    if a[0] == "save":                                                  # the actor himself, ready to be put into a scene
        sys.path.insert(0, str(Path(__file__).parent)); import rig; out = rig.rig(build()); c = bpy.data.collections.new("Gravy"); s = bpy.context.scene; s.collection.children.link(c)
        for o in list(s.collection.objects): c.objects.link(o); s.collection.objects.unlink(o)
        s.unit_settings.system = "METRIC"; bpy.ops.wm.save_as_mainfile(filepath=str(RAW.parent / "gravy.blend"), compress=False); print("saved", len(c.objects), "parts")
    else: build(float(a[1]) if len(a) > 1 else 1.); studio(True); metal(96); os.makedirs(a[0], exist_ok=True); shoot(a[0], a[2:] or ["whole", "face"])
