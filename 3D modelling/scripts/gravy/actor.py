# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Gravy put together: his clay skin and his eyes. Other scripts import build(); on its own it takes pictures.

    Blender -b --factory-startup --python actor.py -- <out folder> [views]
    Blender -b --factory-startup --python actor.py -- save      saves gravy.blend, or with GRAVY=sitting in front of it gravy-sitting.blend
"""
import math, os, sys
import bpy, numpy as np
from mathutils import Matrix, Vector
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from bodies import NAME, RAW, SIT, TILT, blend


def node(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if k.startswith("i_"): n.inputs[k[2:].replace("_", " ")].default_value = v
        else: setattr(n, k, v)
    return n


def clay_look():
    """One material: clay, and what hands did to it. He is about 20 cm long, so one of our lengths is 13 cm: the grain of the clay is a fifth of a millimetre, a crumb half a millimetre.
    The coat was cut with a tool and left to dry: open grain, small dents, places where a finger slid and closed it a little, a few pits, and crumbs that stuck. It throws light back broadly and dully, which is what makes a lit cord paler than a shaded one. The nose was rubbed with a thumb until it shone, the legs were stroked lengthwise, the lids and the ears were smoothed: there the grain is closed, light runs over it softly,
    and it shows fine pebbles, the way the thumb went and a few pale scuffs. paint.py says how much a spot was polished ("polish"), where the clay was closed at all ("hide") and what stands out of the skin round it or lies deeper ("relief", in thousandths)."""
    m = bpy.data.materials.new("Gravy clay"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; link = nt.links.new
    c, w, s, at, h, shine, relief, paw = (node(nt, "ShaderNodeAttribute", attribute_name=k) for k in ("tint", "wet", "smooth", "rest_position", "hide", "polish", "relief", "paw")); at = at.outputs["Vector"]; s, h, w, shine, relief = s.outputs["Fac"], h.outputs["Fac"], w.outputs["Fac"], shine.outputs["Fac"], relief.outputs["Fac"]
    def maths(op, *x):
        n = node(nt, "ShaderNodeMath", operation=op); [link(q, n.inputs[i]) if hasattr(q, "node") else setattr(n.inputs[i], "default_value", q) for i, q in enumerate(x)]; return n.outputs[0]
    add, mul = (lambda *x: x[0] if len(x) == 1 else maths("ADD", x[0], add(*x[1:]))), (lambda *x: x[0] if len(x) == 1 else maths("MULTIPLY", x[0], mul(*x[1:])))
    less = lambda x: maths("SUBTRACT", 1., x); mix = lambda k, x, y: add(mul(x, less(k)), mul(y, k))
    def step(x, lo, hi): n = node(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); n.inputs["From Min"].default_value = lo; n.inputs["From Max"].default_value = hi; link(x, n.inputs["Value"]); return n.outputs["Result"]
    def cloud(scale, detail=2., rough=.5, where=at): n = node(nt, "ShaderNodeTexNoise", i_Scale=scale, i_Detail=detail, i_Roughness=rough); link(where, n.inputs["Vector"]); return n.outputs["Fac"]
    def pulled(*k): n = node(nt, "ShaderNodeVectorMath", operation="MULTIPLY"); n.inputs[1].default_value = k; link(at, n.inputs[0]); return n.outputs[0]
    def shaken(scale, much): n = node(nt, "ShaderNodeTexNoise", i_Scale=scale); link(at, n.inputs["Vector"]); k = node(nt, "ShaderNodeVectorMath", operation="SCALE"); k.inputs["Scale"].default_value = much; link(n.outputs["Color"], k.inputs[0]); o = node(nt, "ShaderNodeVectorMath", operation="ADD"); link(at, o.inputs[0]); link(k.outputs[0], o.inputs[1]); return o.outputs[0]
    def cells(scale, where, one=False): n = node(nt, "ShaderNodeTexVoronoi", i_Scale=scale); link(where, n.inputs["Vector"]); return (n.outputs["Distance"], n.outputs["Color"]) if one else n.outputs["Distance"]
    def crumbs(scale, share, big, where):                               # a few cells of many hold one: 1 in its middle
        far, name = cells(scale, where, True); q = node(nt, "ShaderNodeSeparateColor"); link(name, q.inputs[0]); return mul(step(far, big, big * .45), step(q.outputs[0], 1 - share, 1 - share * .9))
    grain, sand, dent, lump, open_ = cloud(480., 5., .72), step(cloud(760., 2., .6), .28, .72), cloud(95., 3.), cloud(26., 1.), step(cloud(19., 2., .6), .36, .62); shine = mul(shine, mix(s, .35, 1.)); high = node(nt, "ShaderNodeSeparateXYZ"); link(at, high.inputs[0]); head = mul(step(high.outputs["Z"], .36, .52), less(paw.outputs["Fac"]))
    rims, cuts = step(relief, .25, 1.5), step(relief, -.3, -2.2)
    slid = mul(step(cloud(30., 2.), .46, .60), less(cuts)); bit, pit = crumbs(120., .10, .30, shaken(300., .004)), crumbs(150., .07, .26, shaken(260., .004))      # where a finger slid, only some places; crumbs and pits
    raw = add(mul(add(mul(grain, .42), mul(sand, .20)), mix(s, 1., .45), mix(open_, .30, 1.10), mix(slid, 1., .5)), mul(dent, 1.1), mul(lump, 3.), mul(bit, .55), mul(pit, -.55))      # as it was left by the tool: open and grainy, more in one place than in the next (open_). The grain is mostly a matter of colour (dry): as relief it would look like leather
    pebble = step(cells(500., shaken(240., .0028)), .05, .52); lips = mul(head, step(high.outputs["Z"], .815, .775)); thumb = mix(maths("MAXIMUM", maths("SUBTRACT", head, lips), 0.), step(cloud(170., 2., .5, pulled(1, 1, .12)), .30, .70), cloud(120., 2.5, .6, pulled(.20, 1, 1)))      # down the legs and the lips, along the nose
    def bridge(k):                                                       # the same clay seen along the bridge of his nose, which falls away to the front
        n = node(nt, "ShaderNodeVectorMath", operation="SUBTRACT"); link(at, n.inputs[0]); n.inputs[1].default_value = (.6, 0, .9); q = node(nt, "ShaderNodeVectorRotate", rotation_type="Y_AXIS"); q.inputs["Angle"].default_value = math.radians(-35); link(n.outputs[0], q.inputs["Vector"]); o = node(nt, "ShaderNodeVectorMath", operation="MULTIPLY"); o.inputs[1].default_value = (k, 1, 1); link(q.outputs[0], o.inputs[0]); return o.outputs[0]
    def creases(scale, where, wide): n = node(nt, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", i_Scale=scale); j = node(nt, "ShaderNodeTexNoise", i_Scale=scale * .6); link(where, j.inputs["Vector"]); g = node(nt, "ShaderNodeVectorMath", operation="SCALE"); g.inputs["Scale"].default_value = 1.1 / scale; link(j.outputs["Color"], g.inputs[0]); o = node(nt, "ShaderNodeVectorMath", operation="ADD"); link(where, o.inputs[0]); link(g.outputs[0], o.inputs[1]); link(o.outputs[0], n.inputs["Vector"]); return step(n.outputs["Distance"], .0, wide)
    nose = mul(head, less(lips)); leather = mix(step(cloud(30., 2.), .34, .62), add(mul(creases(300., bridge(.50), .16), .55), .45), mul(add(creases(215., bridge(.42), .13), creases(420., bridge(.6), .20)), .5)); combed = mix(mul(step(high.outputs["Z"], .845, .925), step(cloud(24., 2.), .30, .55)), .5, step(cloud(300., 2., .5, bridge(.045)), .34, .60))
    fine = mix(step(cloud(41., 2.), .18, .50), creases(560., bridge(.72), .22), step(cells(620., shaken(260., .0022)), .05, .50)); worked = add(mul(nose, add(mul(leather, .05), mul(fine, .03), mul(combed, .03))), mul(less(head), leather, .09)); closed = add(worked, mul(pebble, mix(head, -.10, mix(lips, -.14, -.15))), mul(thumb, mix(nose, mix(head, .13, .03), .03)), mul(cloud(38., 1., .5, pulled(1, 1, .30)), less(head), 2.4), mul(dent, mix(head, .60, .40)), mul(lump, mix(head, 1.8, 1.2)), mul(grain, mix(head, .22, .20)))      # on the legs also a hint of the long flat places where the thumb pressed; more of it, and they shine like facets
    fleck = lambda scale, seed: mul(step(cells(scale, shaken(90., .010)), .15, .07), step(cloud(seed, 2.), .56, .64)); scuff = mul(maths("MAXIMUM", fleck(105., 17.), fleck(190., 23.)), h); dust = mul(step(cells(330., shaken(90., .010)), .20, .10), step(cloud(15., 2.), .50, .64), h)      # a few pale flecks where it was knocked, and grains of the coat that stuck to the smooth clay
    finger = node(nt, "ShaderNodeAttribute", attribute_name="print"); o = node(nt, "ShaderNodeSeparateXYZ"); link(finger.outputs["Vector"], o.inputs[0]); far = maths("SQRT", add(maths("POWER", o.outputs["X"], 2.), mul(maths("POWER", o.outputs["Y"], 2.), .42))); skin = mul(o.outputs["Z"], add(.5, mul(.5, maths("SINE", mul(add(far, mul(cloud(26., 1.), .012), mul(cloud(150., 1.), .0011)), 2 * math.pi / .0040)))))      # the print of the thumb: loops, half a millimetre from line to line, where hands.py says it stayed
    closed = add(closed, mul(skin, -.13))
    bump = node(nt, "ShaderNodeBump", i_Strength=.62, i_Distance=.0018); link(add(mix(h, raw, closed), mul(scuff, -.10), mul(dust, .12)), bump.inputs["Height"]); link(bump.outputs["Normal"], b.inputs["Normal"])
    dry = add(.360, mul(grain, .86), mul(sand, .29), mul(slid, .11), mul(rims, .20), mul(cuts, less(s), -.26), mul(bit, .22), mul(pit, -.20))      # what stands out dried first and is paler; down in a cut the clay is fresh, and dark
    shade = mix(h, dry, add(mul(thumb, mix(nose, mix(head, .09, .04), .03)), mul(lips, .07), mul(nose, cloud(20., 1.), .16), mul(grain, mix(head, .32, .34)), mul(pebble, -.10), mul(nose, add(mul(leather, .10), mul(combed, .03), -.137)), mix(head, .660, .90))); tint = node(nt, "ShaderNodeVectorMath", operation="SCALE"); link(c.outputs["Color"], tint.inputs[0]); link(shade, tint.inputs["Scale"])
    pale = node(nt, "ShaderNodeMix", data_type="RGBA"); link(add(mul(scuff, .30), mul(dust, .40), mul(rims, less(h), .09)), pale.inputs["Factor"]); link(tint.outputs[0], pale.inputs["A"]); pale.inputs["B"].default_value = (.36, .25, .18, 1); link(pale.outputs["Result"], b.inputs["Base Color"])      # dust: on what was knocked, and a breath of it on every rim
    rough = add(mix(shine, .54, .29), mul(grain, mix(shine, .16, .12)), mul(cloud(34., 3., .6), shine, mix(nose, .16, .03)), mul(nose, shine, .13), mul(scuff, .20), mul(h, less(head), .17)); link(maths("SUBTRACT", rough, mul(w, .34)), b.inputs["Roughness"])
    rim = node(nt, "ShaderNodeLayerWeight"); rim.inputs["Blend"].default_value = .5; rim = step(rim.outputs["Facing"], .45, .95); link(mul(mix(shine, .67, .70), mix(rim, 1., mix(h, .8, .30)), less(mul(cuts, .7)), less(mul(s, less(h), .40))), b.inputs["Specular IOR Level"])      # along his outline a lamp behind him would burn the clay white
    link(mix(h, .08, .03), b.inputs["Subsurface Weight"]); b.inputs["Subsurface Radius"].default_value = (.0045, .0018, .0010); b.inputs["Subsurface Scale"].default_value = 1.; return m


SHINE = .040                                                           # how bright the light in his eyes is, at the most: not a third of the way from black to white, as one sees it


def eye_look(spot):
    """Inky black, rubbed with a finger, and no mirror at all: a ball that mirrors goes white at its edge under any lamp. The shine is one soft grey smudge that lies round "spot" (poses.spark() moves it to where the lens sees it), never brighter than SHINE, whatever stands round him."""
    m = bpy.data.materials.new("Gravy eye"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; link = nt.links.new
    for k, x in {"Base Color": (.005, .0047, .005, 1), "Roughness": 1., "Specular IOR Level": 0., "Coat Weight": 0., "Emission Strength": 1.}.items(): b.inputs[k].default_value = x
    at = node(nt, "ShaderNodeTexCoord"); at.object = spot; at = at.outputs["Object"]; q = node(nt, "ShaderNodeVectorMath", operation="DIVIDE"); link(at, q.inputs[0]); q.inputs[1].default_value = (.0230, .0062, .0098); far = node(nt, "ShaderNodeVectorMath", operation="LENGTH"); link(q.outputs[0], far.inputs[0])
    rubbed = node(nt, "ShaderNodeTexNoise", i_Scale=62., i_Detail=1.); link(at, rubbed.inputs["Vector"]); off = node(nt, "ShaderNodeMath", operation="MULTIPLY_ADD"); link(rubbed.outputs["Fac"], off.inputs[0]); off.inputs[1].default_value = 1.9; link(far.outputs["Value"], off.inputs[2])      # not round and not whole: much longer than high, half of it behind the lower lid, and rubbed away in places
    glow = node(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHERSTEP"); link(off.outputs[0], glow.inputs["Value"])
    for k, x in {"From Min": .55, "From Max": 2.60, "To Min": SHINE, "To Max": 0.}.items(): glow.inputs[k].default_value = x
    tint = node(nt, "ShaderNodeVectorMath", operation="SCALE"); tint.inputs[0].default_value = (1., .97, .96); link(glow.outputs["Result"], tint.inputs["Scale"]); link(tint.outputs[0], b.inputs["Emission Color"]); return m


def build():
    d = dict(np.load(RAW / "form.npz")); s = pt = np.load(RAW / "skin.npz"); sc = bpy.context.scene; v, t = s["v"], s["t"]
    me = bpy.data.meshes.new("Gravy"); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(t.size); me.loops.foreach_set("vertex_index", t.ravel()); me.polygons.add(len(t)); me.polygons.foreach_set("loop_start", np.arange(0, t.size, 3)); me.update(); me.shade_smooth()
    me.color_attributes.new("tint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[pt["col"], np.ones(len(v))].astype(np.float32).ravel()); [me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", pt[k]) for k in ("wet", "smooth", "hide", "polish", "relief", "paw")]; me.attributes.new("print", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", pt["print"].ravel())
    body = bpy.data.objects.new("Gravy", me); sc.collection.objects.link(body); me.materials.append(clay_look()); me.attributes.new("rest_position", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.ravel())
    out = dict(body=body, form=d, eyes=[], glints=[])
    for e, T, name in zip(d["eyes"], d["turn"], ("left", "right")):
        way = Vector(T.T @ np.array([.22 if T[0][0] > 0 else -.22, -.16, 1.])).normalized(); g = bpy.data.objects.new(f"Gravy glint {name}", None); sc.collection.objects.link(g); g.matrix_world = Matrix.LocRotScale(Vector(e) + way * float(d["ball"]), way.to_track_quat("Z", "Y"), None); g["eye"], g["out"], g["up"], g["ball"] = list(map(float, e)), list(map(float, T[2])), list(map(float, T[1])), float(d["ball"]); out["glints"].append(g)      # where the smudge of light lies on the ball: an empty, no lamp
        bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=192, radius=float(d["ball"]), location=tuple(e)); x = bpy.context.object; x.name = f"Gravy eye {name}"; x.data.shade_smooth(); x.data.materials.append(eye_look(g)); out["eyes"].append(x)
    return out


def ground(out):
    """Both bodies were built round a head that stays where it is, so his floor lay lower. Now all of him is set down on 0: skin, bones, eyes, teeth, lamps. Only "rest_position" stays, because the clay is mixed by it: where the lips begin, where the head does."""
    M = Matrix()
    if NAME in TILT: rows, off = TILT[NAME]; M = Matrix.Translation(-Vector(off)) @ Matrix(rows).to_quaternion().to_matrix().to_4x4()      # and the one that sleeps was built in a room that is tilted round his head: here it is put straight
    low = np.array(M)[2]; up = -float((out["form"]["v"] @ low[:3] + low[3]).min()); M = Matrix.Translation((0, 0, up)) @ M; R = M.to_3x3(); arm = out.get("arm"); out["body"].data.transform(M, shape_keys=True)
    if arm: arm.data.transform(M); arm["up"] = up; arm["set"] = [x for row in M for x in row]; bpy.context.view_layer.update()
    for x in (*out["eyes"], *out.get("mouth", ()), *out["glints"]):
        x.matrix_basis = M @ x.matrix_basis
        if x.parent_type == "BONE" and x.parent: b = arm.data.bones[x.parent_bone]; x.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    for l in out["glints"]: l["eye"], l["out"], l["up"] = list(M @ Vector(l["eye"])), list(R @ Vector(l["out"])), list(R @ Vector(l["up"]))
    return out


def metal(samples):
    s = bpy.context.scene; s.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "METAL", "CUDA"):                                    # the graphics card of whatever machine this runs on
        try: p.compute_device_type = kind; p.get_devices()
        except TypeError: continue
        if any(q.type == kind for q in p.devices): break
    [setattr(q, "use", True) for q in p.devices]; s.cycles.device = "GPU"; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.cycles.max_bounces = 8; s.cycles.pixel_filter_type = "BLACKMAN_HARRIS"; s.cycles.filter_width = 1.05


def light(at, to, power, size, colour):
    l = bpy.data.objects.new("light", bpy.data.lights.new("light", "AREA")); l.data.energy = power; l.data.size = size; l.data.color = colour; l.location = at; l.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(l); return l


VIEWS = {"face": ((2.65, -2.6, 1.27), (.48, 0, .875), .74, (1200, 1000)), "eye": ((1.2, -2.6, 1.1), (.4, -.12, .92), .26, (1200, 840)), "nose": ((3, -.9, 1.09), (.66, 0, .87), .38, (1200, 1080)), "near": ((3.4, 0, .915), (.45, 0, .860), .68, (1000, 1100)), "profile": ((.48, -3.6, .98), (.47, 0, .875), .84, (1200, 1000)),
         "whole": ((2.8, -2.2, 1.0), (.03, 0, .57), 1.76, (1500, 1200)), "side": ((.02, -4, .85), (.02, 0, .56), 1.84, (1500, 1150)), "rear": ((-2.9, 1.9, 1.1), (0, 0, .57), 1.72, (1400, 1200)), "feet": ((1.6, -2.2, .7), (.10, -.05, .15), .62, (1300, 900)), "hind": ((1.0, -2.4, .7), (-.46, -.05, .20), .62, (1300, 900)), "back": ((-.6, -2.2, 1.8), (-.15, -.1, .80), .55, (1300, 1000)), "crown": ((1.7, -1.9, 2.1), (.30, -.04, 1.0), .34, (1200, 900)), "ear": ((1.6, -2.2, 1.6), (.22, -.12, 1.0), .26, (1200, 900)),
         "mouth": ((2.56, -3.04, 0.84), (.575, 0, .670), .40, (1100, 1100)), "into": ((2.6, -.25, -.10), (.58, 0, .64), .34, (1100, 1100))}      # the last two hang on his head and go where it goes (poses.py)


def studio(cut=False):
    """A photographer's table: one big soft lamp high up in front of him and to his right, far enough away that his head gets no more of it than his back, so that every cord has a bright side and a dark one, and a weak one above, before his nose and behind him, hardly any colour in them; and a floor. cut: only his shadow is left of the floor, on a clear background; pack.py puts paper under it."""
    s = bpy.context.scene; bpy.ops.mesh.primitive_plane_add(size=30); f = bpy.context.object; g = bpy.data.materials.new("floor"); g.use_nodes = True; g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.38, .36, .33, 1); g.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .9; f.data.materials.append(g)
    if cut: f.is_shadow_catcher = True; s.render.film_transparent = True; s.render.image_settings.color_mode = "RGBA"
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, .98, .95, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .07
    light((1.25, -2.10, 6.30), (.05, 0, .55), 318, 1.80, (1, .985, .96)); light((.10, .3, 6.2), (.05, 0, .5), 44, 3.6, (1, 1, 1)); light((3.6, -.2, 1.9), (.3, 0, .7), 7, 1.4, (1, 1, 1)); light((-2.6, 1.4, 2.6), (.1, 0, .6), 14, 1.4, (1, 1, 1))
    only = bpy.data.collections.new("floor"); only.objects.link(f)      # light that wanders about in the room and falls on the paper alone: his shadow is never black. Half of it comes from above and knows nothing of him, half from low down all round him, and that half does not get under his toes and his belly: so the paper is darkest where he touches it
    for k in range(9): wide = light((0, 0, 5), (0, 0, 0), 74, 4.5, (1, .99, .96)) if k == 8 else light((3.4 * np.cos(k * .785), 3.4 * np.sin(k * .785), 1.5), (0, 0, 0), 26, 1.6, (1, .99, .96)); wide.data.use_shadow = k < 8; wide.light_linking.receiver_collection = only
    s.view_settings.view_transform = "Standard"; s.view_settings.look = "None"


EXPOSED = dict()      # for a view that needs another exposure than the rest; since the lamps hang high and far away none does


def shoot(folder, views, scale=1., before=""):
    s = bpy.context.scene; cam = bpy.data.objects.get("c") or bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.camera or s.collection.objects.link(cam); s.camera = cam
    for k in views:
        at, to, wide, size = VIEWS[k]; cam.location = at; cam.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); cam.data.sensor_width = 36; cam.data.sensor_fit = "HORIZONTAL"; cam.data.lens = 36 * (Vector(to) - Vector(at)).length / wide; s.render.resolution_x, s.render.resolution_y = (int(q * scale) for q in size); s.view_settings.exposure = EXPOSED.get(k, 0.); s.render.filepath = f"{folder}/{before}{k}.png"; before and __import__("poses").spark(); bpy.ops.render.render(write_still=True); print("shot", k, flush=True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True)
    if a[0] == "save":                                                  # the actor himself, ready to be put into a scene
        sys.path.insert(0, str(Path(__file__).parent)); import rig; out = ground(rig.rig(build())); c = bpy.data.collections.new("Gravy"); s = bpy.context.scene; s.collection.children.link(c)
        for o in list(s.collection.objects): c.objects.link(o); s.collection.objects.unlink(o)
        s.unit_settings.system = "METRIC"; bpy.ops.wm.save_as_mainfile(filepath=str(blend()), compress=False); print("saved", len(c.objects), "parts")
    else: ground(build()); studio(True); metal(96); os.makedirs(a[0], exist_ok=True); shoot(a[0], a[1:] or ["whole", "face"])
