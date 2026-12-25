# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Finished frames with Gravy in the lead: a set, a lens, light, and something to do.

    python3 fetch_sets.py            once: free sets and props
    Blender -b ../../models/gravy/gravy.blend --python stage.py -- <out folder> [bar street market] [share of the full size, 1] [samples, 256]
"""
import math, os, sys
import bpy, bmesh, numpy as np
from mathutils import Matrix, Vector
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import actor, poses
from rig import plain

SETS = Path(__file__).resolve().parents[2] / "models" / "gravy" / "raw" / "sets"


def sky(name, power, turn, tint=(1, 1, 1), grey=0., unseen=None):
    """A place all round him. `power` is how much light it gives; `unseen` is how bright it looks behind him, when that should differ."""
    w = bpy.data.worlds.new(name); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; N, L = nt.nodes, nt.links.new; bg = N["Background"]; e = N.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(str(SETS / f"{name}.hdr")); m = N.new("ShaderNodeMapping"); m.inputs["Rotation"].default_value[2] = math.radians(turn); L(N.new("ShaderNodeTexCoord").outputs["Generated"], m.inputs[0]); L(m.outputs[0], e.inputs[0])
    h = N.new("ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = 1 - grey; L(e.outputs[0], h.inputs["Color"]); t = N.new("ShaderNodeMix"); t.data_type = "RGBA"; t.blend_type = "MULTIPLY"; t.inputs["Factor"].default_value = 1; t.inputs[7].default_value = (*tint, 1); L(h.outputs[0], t.inputs[6]); L(t.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = power
    if unseen is not None: p = N.new("ShaderNodeLightPath"); q = N.new("ShaderNodeMix"); q.inputs[2].default_value = power; q.inputs[3].default_value = unseen; L(p.outputs["Is Camera Ray"], q.inputs[0]); L(q.outputs[0], bg.inputs[1])


def cloth(name, scale, wet=0., dark=1., tint=(1, 1, 1), bump=1.):
    """A material from photographs of a real ground or table; wet leaves puddles in it."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links.new; b = N["Principled BSDF"]; c = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,) * 3; L(c.outputs["Object"], mp.inputs[0])
    def pic(k, raw=True):
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(SETS / name / f"{k}.jpg")); t.image.colorspace_settings.name = "Non-Color" if raw else "sRGB"; L(mp.outputs[0], t.inputs[0]); return t.outputs[0]
    col = N.new("ShaderNodeMix"); col.data_type = "RGBA"; col.blend_type = "MULTIPLY"; col.inputs["Factor"].default_value = 1; col.inputs[7].default_value = (*(dark * q for q in tint), 1); L(pic("col", False), col.inputs[6]); nor = N.new("ShaderNodeNormalMap"); nor.inputs["Strength"].default_value = bump; L(pic("nor"), nor.inputs["Color"]); rough = pic("rough")
    if wet:
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.1; n.inputs["Detail"].default_value = 4; L(c.outputs["Object"], n.inputs["Vector"]); add = N.new("ShaderNodeMath"); add.operation = "SUBTRACT"; L(n.outputs[0], add.inputs[0]); hi = N.new("ShaderNodeMath"); hi.operation = "MULTIPLY"; hi.inputs[1].default_value = .34; L(pic("disp"), hi.inputs[0]); L(hi.outputs[0], add.inputs[1]); r = N.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"; r.inputs["From Min"].default_value = .50 - .22 * wet; r.inputs["From Max"].default_value = .58 - .22 * wet; L(add.outputs[0], r.inputs[0]); pool = r.outputs[0]
        q = N.new("ShaderNodeMix"); q.inputs[3].default_value = .035; L(pool, q.inputs[0]); d = N.new("ShaderNodeMath"); d.operation = "MULTIPLY"; d.inputs[1].default_value = .55; L(rough, d.inputs[0]); L(d.outputs[0], q.inputs[2]); L(q.outputs[0], b.inputs["Roughness"]); k = N.new("ShaderNodeMix"); k.data_type = "RGBA"; k.blend_type = "MULTIPLY"; k.inputs[7].default_value = (.42, .42, .45, 1); L(pool, k.inputs[0]); L(col.outputs[2], k.inputs[6]); L(k.outputs[2], b.inputs["Base Color"])
        z = N.new("ShaderNodeMix"); z.data_type = "VECTOR"; L(pool, z.inputs[0]); L(nor.outputs[0], z.inputs[4]); L(N.new("ShaderNodeNewGeometry").outputs["Normal"], z.inputs[5]); L(z.outputs[1], b.inputs["Normal"])
    else: L(col.outputs[2], b.inputs["Base Color"]); L(rough, b.inputs["Roughness"]); L(nor.outputs[0], b.inputs["Normal"])
    return m


def ground(name, scale, deep=.02, **kw):
    """Real stones near him, a flat picture of them further off. The highest stone is the floor."""
    mat = cloth(name, scale, **kw); s = bpy.context.scene
    for size, cuts, z in ((7, 900, 0), (80, 1, -.6 * deep)):
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=cuts, y_subdivisions=cuts, size=size); o = bpy.context.object; o.location.z = z; o.data.materials.append(mat); o.data.shade_smooth()
        if cuts > 1:
            t = bpy.data.textures.new("stones", "IMAGE"); t.image = bpy.data.images.load(str(SETS / name / "disp.jpg")); t.image.colorspace_settings.name = "Non-Color"; m = o.modifiers.new("stones", "DISPLACE"); m.texture = t; m.strength = deep; m.mid_level = .92; m.texture_coords = "LOCAL"
            co = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3); uv = o.data.uv_layers.new(name="stones"); f = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get("vertex_index", f); uv.data.foreach_set("uv", (co[f][:, :2] * scale).astype(np.float32).ravel()); m.texture_coords = "UV"; m.uv_layer = "stones"
        else:
            b = bmesh.new(); b.from_mesh(o.data); b.free()


def thing(name, at, turn=0, size=1., tip=(0, 0), only=None):
    """A prop from raw/sets, or a copy of one that is there already."""
    with bpy.data.libraries.load(str(SETS / name / f"{name}.blend")) as (a, b): b.objects = [k for k in a.objects if only is None or k in only]
    out = []
    for o in b.objects:
        bpy.context.scene.collection.objects.link(o); keep = Vector((0, 0, o.location.z)) if only is None else Vector(); o.location = Vector(at) + keep * size; o.rotation_euler = (math.radians(tip[0]), math.radians(tip[1]), math.radians(turn)); o.scale = (size,) * 3; out.append(o)
    return out


def sheet(name, f, mat, rings=26, round_=140, thick=.002):
    """A round slice: f(angle, 0 to 1 outwards) gives x, y, z."""
    vs = [f(0., 0.)]; vs += [f(2 * math.pi * i / round_, (j + 1) / rings) for j in range(rings) for i in range(round_)]; fs = [(0, 1 + i, 1 + (i + 1) % round_) for i in range(round_)]; fs += [(1 + j * round_ + i, 1 + (j + 1) * round_ + i, 1 + (j + 1) * round_ + (i + 1) % round_, 1 + j * round_ + (i + 1) % round_) for j in range(rings - 1) for i in range(round_)]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.shade_smooth(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); m = o.modifiers.new("thick", "SOLIDIFY"); m.thickness = thick; m.offset = 0; m = o.modifiers.new("soft", "SUBSURF"); m.levels = m.render_levels = 1; return o


def burger(at, size=1.3, turn=0):
    """A bun from a photograph, cut open, with everything that belongs in it."""
    made = []; R = .050; r = np.random.default_rng(6); sc = bpy.context.scene
    def bun(keep, z):
        o, = thing("hamburger_buns", (0, 0, 0), 0, 1., only=["hamburger_buns_02"]); o.data = o.data.copy(); b = bmesh.new(); b.from_mesh(o.data); cut = .024; bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, cut), plane_no=(0, 0, 1), clear_outer=keep == "low", clear_inner=keep == "top"); e = [q for q in b.edges if q.is_boundary]; bmesh.ops.holes_fill(b, edges=e, sides=0); b.to_mesh(o.data); b.free(); o.data.shade_smooth(); o.location.z = z - (cut if keep == "top" else 0); made.append(o)
    bun("low", 0); bun("top", .0530)
    for crust in {o.material_slots[0].material for o in made}:
        nt = crust.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); old = b.inputs["Base Color"].links[0].from_socket; co = nt.nodes.new("ShaderNodeTexCoord"); xyz = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(co.outputs["Object"], xyz.inputs[0]); hi = nt.nodes.new("ShaderNodeValToRGB"); hi.color_ramp.elements[0].position = .20; hi.color_ramp.elements[0].color = (1, .80, .52, 1); hi.color_ramp.elements[1].position = .92; hi.color_ramp.elements[1].color = (.60, .27, .085, 1)
        sc_ = nt.nodes.new("ShaderNodeMath"); sc_.operation = "MULTIPLY"; sc_.inputs[1].default_value = 1 / .058; nt.links.new(xyz.outputs[2], sc_.inputs[0]); nt.links.new(sc_.outputs[0], hi.inputs[0]); mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1; nt.links.new(old, mul.inputs[6]); nt.links.new(hi.outputs[0], mul.inputs[7]); nt.links.new(mul.outputs[2], b.inputs["Base Color"]); b.inputs["Coat Weight"].default_value = .35; b.inputs["Coat Roughness"].default_value = .32      # baked: golden at the rim, brown on top, a little butter
    meat = plain("patty", (.150, .062, .030), .50, .08, .30); nt = meat.node_tree; n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 260; n.inputs["Detail"].default_value = 6; bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1.; bp.inputs["Distance"].default_value = .0020; nt.links.new(n.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    waves = [(k, r.uniform(0, 6.3), r.uniform(.4, 1)) for k in (2, 3, 5, 8, 13, 19)]; edge = lambda a, g=1.: sum(w * math.sin(k * a + p) for k, p, w in waves) / 6 * g
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=160, v_segments=60, radius=1)
    for q in bm.verts: a = math.atan2(q.co.y, q.co.x); h = math.hypot(q.co.x, q.co.y); q.co = Vector((q.co.x, q.co.y, 0)).normalized() * (min(1, h * 1.02) ** .55 * (R * 1.10) * (1 + .035 * edge(a))) + Vector((0, 0, math.copysign(abs(q.co.z) ** .6, q.co.z) * .0088 + .0005 * math.sin(q.co.x * 40) * math.sin(q.co.y * 33)))
    me = bpy.data.meshes.new("patty"); bm.to_mesh(me); bm.free(); me.shade_smooth(); o = bpy.data.objects.new("patty", me); sc.collection.objects.link(o); me.materials.append(meat); o.location.z = .0355; made.append(o); t = bpy.data.textures.new("crumbs", "CLOUDS"); t.noise_scale = .0065; t.noise_depth = 3; m = o.modifiers.new("fine", "SUBSURF"); m.levels = m.render_levels = 2; m = o.modifiers.new("crumbs", "DISPLACE"); m.texture = t; m.strength = .0055; m.mid_level = .5; m.texture_coords = "LOCAL"
    def slab(a, t):
        q = R * 1.17 / max(abs(math.cos(a)), abs(math.sin(a))) ** .92; h = q * t; drop = max(0, h - R * 1.13); return (math.cos(a) * (h - .72 * drop), math.sin(a) * (h - .72 * drop), .0437 - 1.15 * drop + .0004 * math.sin(a * 6))
    made.append(sheet("cheese", slab, plain("cheese", (.74, .33, .045), .46, .45, .05), thick=.0021)); made[-1].rotation_euler.z = .5
    leaf = plain("lettuce", (.15, .30, .040), .48, .0, .1); leaf.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = .12
    for turn_, base in ((0, .0245), (2.1, .0262)): made.append(sheet("lettuce", lambda a, t: ((R * (1.30 + .16 * edge(a + turn_, 1.4)) * t) * math.cos(a), (R * (1.30 + .16 * edge(a + turn_, 1.4)) * t) * math.sin(a), base + (t ** 6) * (.0062 * math.sin(9 * a + turn_ + 2 * edge(a)) + .0040 * math.sin(23 * a + 3 * turn_)) - .0010 * t ** 3), leaf, thick=.0007))
    red = plain("tomato", (.52, .045, .022), .20, .30, .6)
    for x, y in ((.017, .012), (-.018, .010), (.002, -.021)): made.append(sheet("tomato", lambda a, t: (x + .029 * t * math.cos(a) * (1 + .02 * edge(a)), y + .029 * t * math.sin(a), .0505), red, rings=8, thick=.0052))
    home = bpy.data.objects.new("burger", None); sc.collection.objects.link(home)
    for o in made: o.parent = home
    home.location = at; home.scale = (size,) * 3; home.rotation_euler.z = math.radians(turn); return home


def lens(at, to, mm, stop, sharp=None, size=(1920, 1080), roll=0.):
    s = bpy.context.scene; c = bpy.data.objects.new("lens", bpy.data.cameras.new("lens")); s.collection.objects.link(c); s.camera = c; at, to = Vector(at), Vector(to); c.location = at; c.rotation_euler = ((to - at).to_track_quat("-Z", "Y") @ Matrix.Rotation(math.radians(roll), 3, "Z").to_quaternion()).to_euler(); c.data.lens = mm; c.data.sensor_width = 36; c.data.sensor_fit = "AUTO"; c.data.dof.use_dof = True; c.data.dof.aperture_fstop = stop; c.data.dof.aperture_blades = 9
    c.data.dof.focus_distance = ((sharp or to) - at).dot((to - at).normalized()); s.render.resolution_x, s.render.resolution_y = size; return c


def eye(side=".R"):
    """Where his eye is now: what every portrait is sharp on."""
    a = poses.bones(); return a.matrix_world @ a.pose.bones["eye" + side].tail


def lamp(at, to, power, size, colour, spot=None):
    l = actor.light(at, to, power, size, colour)
    if spot: l.data.type = "SPOT"; l.data.energy = power; l.data.spot_size = math.radians(spot); l.data.spot_blend = .6; l.data.shadow_soft_size = size
    return l


def glint(k):
    """The small window in his eyes, k times brighter: for dark places."""
    for o in bpy.data.objects:
        if o.name.startswith("Gravy glint"): o.data.energy *= k


def look(exposure=0., contrast="AgX - Medium High Contrast"):
    v = bpy.context.scene.view_settings; v.view_transform = "AgX"; v.look = contrast; v.exposure = exposure


def bar():
    """Closing time. The lights are still on, and one burger is left."""
    poses.rest(); poses.stand(); poses.turn("neck", y=3, z=-4); poses.turn("head", y=4, z=-9, x=5); poses.eyes(-9, 8); poses.face(blink_left=.0, blink_right=.06, smile_right=.6, smile_left=.2, brow_right=.5, sniff=.2)
    top = cloth("wood_table_001", 1.15, dark=.50, tint=(1, .86, .74)); bpy.ops.mesh.primitive_cube_add(size=1); t = bpy.context.object; t.scale = (.94, 3.6, .055); t.location = (.94, 0, .5225); bpy.ops.object.transform_apply(location=False, scale=True); t.data.materials.append(top); m = t.modifiers.new("edge", "BEVEL"); m.width = .009; m.segments = 4
    thing("wooden_cutting_board", (1.02, .085, .5505), 24, .95); burger((1.0, .09, .5890), 1.62, 40)
    sky("warm_bar", .30, 180, (1, .88, .76), .30, .62); lamp((2.5, -1.5, 1.9), (.55, 0, .82), 44, .9, (1, .94, .86)); lamp((2.4, .9, 1.1), (.65, .02, .8), 11, 1.0, (1, .90, .80)); lamp((-1.1, 1.5, 1.9), (.3, 0, .85), 50, .5, (.60, .77, 1)); lamp((-.9, -1.6, 1.7), (.2, 0, .8), 30, .4, (1, .70, .42)); look(.1)
    lens((2.85, -1.52, 1.00), (.62, .035, .755), 80, 2.0, eye())


def street():
    """The night walk. It has just stopped raining."""
    poses.rest(); poses.walk(.13); poses.turn("neck", z=-9, y=2); poses.turn("head", z=-15, x=3, y=3); poses.eyes(2, -5); poses.face(blink_left=-.12, blink_right=-.06, smile_right=.3); poses.turn("ear.R", z=-16)
    ground("cobblestone_floor_08", .42, .030, wet=1., dark=.70); sky("cobblestone_street_night", .30, 240, (.86, .92, 1), .20, .85)
    lamp((-2.6, 1.6, 3.0), (0, 0, .55), 420, .10, (1, .74, .46), 50); lamp((-1.0, -2.8, 1.9), (0, 0, .6), 22, .5, (1, .80, .58)); lamp((3.6, -1.0, 2.2), (.3, 0, .7), 24, 1.2, (.66, .80, 1)); lamp((3.7, .5, 1.5), (.55, -.05, .82), 58, .8, (1, .80, .58)); lamp((3.4, -2.9, 1.3), (.5, -.05, .82), 40, .6, (1, .88, .74)); glint(5); look(.1)
    lens((3.55, -2.25, .50), (.08, -.02, .52), 68, 2.0, eye())


def market():
    """Market day. He is not for sale."""
    poses.rest(); poses.sit(); poses.turn("head", z=-20, y=2); poses.eyes(3, -8); poses.face(blink_left=-.10, blink_right=.04, smile_left=.6, smile_right=.35)
    ground("cobblestone_floor_04", .45, .018, wet=.25, dark=.85); r = np.random.default_rng(3); spin = lambda: (r.uniform(-50, 50), r.uniform(-50, 50))
    thing("wooden_crate_01", (-.42, .62, 0), 8, 1., only=["wooden_crate_01"]); thing("wooden_crate_01", (-.36, .60, .325), -6, 1., only=["wooden_crate_01"]); thing("wicker_basket_01", (.30, .60, 0), 24, 1.15)
    for i in range(24): a = i * 2.4; d = .125 * math.sqrt((i % 12 + .5) / 12); thing("food_apple_01", (.30 + 1.25 * d * math.cos(a), .60 + .85 * d * math.sin(a), .022 + .055 * (i // 12) + r.uniform(0, .008)), r.uniform(0, 360), 1.0 + r.uniform(-.08, .12), spin())
    thing("food_apple_01", (.60, .40, .0), 70, 1.05, (0, 0))
    thing("wooden_crate_01", (-.36, .60, .325), -6, 1., only=["wooden_crate_01_lid"]); thing("sweet_potato", (-.20, .52, .690), 30, 1.3, (88, 0)); thing("sweet_potato", (-.27, .50, .690), 75, 1.15, (92, 0)); thing("yellow_onion", (-.12, .50, .665), 10, 1.15)
    sky("leadenhall_market", .62, 60, (1, .92, .82), .0, 1.75); lamp((2.0, -2.6, 2.6), (.1, 0, .6), 36, 1.3, (1, .88, .74)); lamp((-2.2, 1.0, 2.6), (0, 0, .7), 38, .7, (1, .84, .64)); glint(2); look(.62)
    lens((3.25, -2.05, .66), (.06, .13, .535), 66, 2.2, eye())


FRAMES = dict(bar=bar, street=street, market=market)

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; share = float(a[2]) if len(a) > 2 else 1.; FRAMES[a[1]](); actor.metal(int(a[3]) if len(a) > 3 else 256); s = bpy.context.scene; s.render.resolution_percentage = int(100 * share); s.render.filepath = f"{a[0]}/{a[1]}.png"; os.makedirs(a[0], exist_ok=True)
    if os.environ.get("KEEP"): bpy.ops.wm.save_as_mainfile(filepath=f"{a[0]}/{a[1]}.blend", copy=True)
    bpy.ops.render.render(write_still=True); print("frame", a[1])
