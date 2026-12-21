"""Step 2: build the puffy 3D sticker from the traced outlines and render it.
Run:  /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/build_sreday.py -- [sreday | sreday-puffy]
Out:  models/<name>/<name>.blend, <name>.glb, render.png
"""
import bpy, bmesh, json, math, sys
import numpy as np
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parent.parent
NAME = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "sreday"
OUT = ROOT / "models" / NAME
HDRI = ROOT / "tools" / "hdri" / "studio_small_09_2k.hdr"
SIZE = 2.0          # sticker width in Blender units
LOOKS = {
    # puff: half the pillow's thickness; edge: how far in from the rim it keeps rising;
    # dent: how deep the tubes press into the pillow; look: which materials and lights
    "sreday": dict(puff=0.105, edge=0.20, dent=0.0, look="matte"),
    # tube: how far the lettering stands out, in tube half-widths (1 = half-round)
    "sreday-from-picture": dict(puff=0.17, edge=0.40, dent=0.014, look="rubber-metal"),
    # flat: the lettering stands on the pillow's level top and never bends over its shoulder (the trace keeps the margin wide enough)
    "sreday-puffy": dict(puff=0.221, edge=0.27, dent=0.0, tube=4.0, flat=True, look="rubber-metal"),
}

LOOK = LOOKS[NAME]; PUFF, PUFF_EDGE, DENT = LOOK["puff"], LOOK["edge"], LOOK["dent"]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---- the pillow shape: height from distance to the sticker's edge ----------
bbox = json.load(open(OUT / "shape.json"))
TUBE_R_PX = bbox["tube_r"]            # half the tube width in logo pixels, measured by trace_logo.py
DIST = np.load(OUT / "edge_distance.npy")
PXW = max(bbox["x1"] - bbox["x0"], bbox["y1"] - bbox["y0"])
K = SIZE / PXW                                    # Blender units per logo pixel
TUBE_H = TUBE_R_PX * K * LOOK.get("tube", 1.0)     # 1 = as high as half their width: a half-round tube
CX, CY = (bbox["x0"] + bbox["x1"]) / 2, (bbox["y0"] + bbox["y1"]) / 2

LSOFT = np.load(OUT / "line_soft.npy") if DENT else None
if LOOK.get("flat"):   # no bending on letters: the shoulder ends before the lettering starts, whatever the margin
    PUFF_EDGE = min(PUFF_EDGE, float(DIST[np.load(OUT / "line_distance.npy") > 0].min()) * K / 0.82)
    print("shoulder", round(PUFF_EDGE, 3))

def sample(img, x, y):
    px = np.clip(x / K + CX, 0, img.shape[1] - 1.001); py = np.clip(-y / K + CY, 0, img.shape[0] - 1.001)
    x0 = px.astype(int); y0 = py.astype(int); fx = px - x0; fy = py - y0
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy)
            + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)

def puff_height(x, y, front=True):
    t = np.clip(sample(DIST, x, y) * K / PUFF_EDGE, 0, 1)
    h = PUFF * np.sqrt(1 - (1 - t) ** 2.4) ** 0.9
    if DENT and front:   # one soft hollow under each letter (front only; the back stays a plain smooth pillow)
        h = h - DENT * sample(LSOFT, x, y) * t
    return h

def import_svg(name):
    before = set(bpy.data.objects)
    bpy.ops.import_curve.svg(filepath=str(OUT / f"{name}.svg"))
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = name
    bpy.ops.object.select_all(action="DESELECT")
    return ob

base = import_svg("silhouette")

# both came from the same canvas: scale and centre them together
k = SIZE / max(base.dimensions.x, base.dimensions.y)
bb = [base.matrix_world @ Vector(c) for c in base.bound_box]
centre = sum(bb, Vector()) / 8; centre.z = 0
for ob in (base,):
    ob.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-centre) @ ob.matrix_world)
    ob.matrix_world = Matrix.Identity(4)

def slab(ob, thickness, offset):
    """flat outline -> filled, thickened mesh"""
    c = ob.data
    c.dimensions = "2D"; c.fill_mode = "BOTH"; c.resolution_u = 24; c.extrude = 0; c.bevel_depth = 0
    while c.materials: c.materials.pop()
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0: f.normal_flip()
        f.material_index = 0
    bm.to_mesh(ob.data); bm.free()
    m = ob.modifiers.new("thick", "SOLIDIFY"); m.thickness = thickness; m.offset = offset
    return ob

def apply_all(ob):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.convert(target="MESH")     # bakes the modifiers in
    ob.select_set(False)

def move_z(ob, fn):
    n = len(ob.data.vertices); co = np.empty(n * 3, dtype=np.float32)
    ob.data.vertices.foreach_get("co", co); co = co.reshape(n, 3)
    co[:, 2] = fn(co[:, 0], co[:, 1], co[:, 2])
    ob.data.vertices.foreach_set("co", co.ravel()); ob.data.update()

# base: an even slab with a clean skin, then inflated into a pillow
T0 = 0.1
slab(base, T0, 0)
m = base.modifiers.new("remesh", "REMESH"); m.mode = "VOXEL"; m.voxel_size = 0.004; m.use_smooth_shade = True
m = base.modifiers.new("soft", "SMOOTH"); m.factor = 0.8; m.iterations = 12
apply_all(base)
move_z(base, lambda x, y, z: np.clip(z / (T0 / 2), -1, 1) * np.where(z > 0, puff_height(x, y), puff_height(x, y, front=False)))
if LOOK.get("flat"):   # a second skin over the finished pillow: even faces round the rim, no seam, no pits
    m = base.modifiers.new("skin", "REMESH"); m.mode = "VOXEL"; m.voxel_size = 0.005; m.use_smooth_shade = True
    m = base.modifiers.new("soft", "SMOOTH"); m.factor = 0.6; m.iterations = 30
    apply_all(base)
for p in base.data.polygons: p.use_smooth = True
n = len(base.data.vertices); co = np.empty(n * 3, dtype=np.float32); base.data.vertices.foreach_get("co", co)
co = co.reshape(n, 3); li = np.empty(len(base.data.loops), dtype=np.int32); base.data.loops.foreach_get("vertex_index", li)
uv = base.data.uv_layers.new(name="gradient")          # gradient.png laid across the sticker, top-left origin
uv.data.foreach_set("uv", np.stack([(co[li, 0] / K + CX) / DIST.shape[1], 1 - (CY - co[li, 1] / K) / DIST.shape[0]], axis=1).ravel())

# lines: round tubes grown straight from the logo's pixels, laid onto the pillow
FINE = (OUT / "line_distance_fine.npy").exists() and LOOK.get("flat")
F = 2 if FINE else 1                       # lettering pixels per logo pixel
LD = np.load(OUT / ("line_distance_fine.npy" if FINE else "line_distance.npy"))
inside = LD > 0
near = inside.copy()                       # one pixel of margin, tucked under the surface
near[1:, :] |= inside[:-1, :]; near[:-1, :] |= inside[1:, :]
near[:, 1:] |= near[:, :-1].copy(); near[:, :-1] |= near[:, 1:].copy()
idx = -np.ones(LD.shape, dtype=np.int64); ys, xs = np.nonzero(near); idx[ys, xs] = np.arange(len(ys))
vx = ((xs + 0.5) / F - 0.5 - CX) * K; vy = -((ys + 0.5) / F - 0.5 - CY) * K
t = np.clip(LD[ys, xs] / TUBE_R_PX, 0, 1)
vz = (PUFF - 0.004 if LOOK.get("flat") else puff_height(vx, vy) - 0.0015) + TUBE_H * (1 - (1 - t) ** 4.5) ** (1 / 4.5)   # steep sides, broad softly rounded top
q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], axis=-1).reshape(-1, 4)
q = q[(q >= 0).all(axis=1)]
me = bpy.data.meshes.new("lines")
me.vertices.add(len(vx)); me.vertices.foreach_set("co", np.stack([vx, vy, vz], axis=1).astype(np.float32).ravel())
me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel().astype(np.int32))
me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype=np.int32))
me.polygons.foreach_set("loop_total", np.full(len(q), 4, dtype=np.int32))
me.polygons.foreach_set("use_smooth", np.ones(len(q), dtype=bool))
me.update(calc_edges=True); me.validate()
lines = bpy.data.objects.new("lines", me); scene.collection.objects.link(lines)

def material(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; build(nt, nt.nodes["Principled BSDF"]); return m

RUBBER = LOOK["look"] == "rubber-metal"

def base_mat(nt, bsdf):
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(OUT / "gradient.png")); tex.extension = "EXTEND"
    tex.image.pack()
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if RUBBER:   # soft-touch rubber: broad soft highlight, a thin satin coat, a fine grain
        bsdf.inputs["Roughness"].default_value = 0.5
        bsdf.inputs["Specular IOR Level"].default_value = 0.5
        bsdf.inputs["Coat Weight"].default_value = 0.08; bsdf.inputs["Coat Roughness"].default_value = 0.4
        noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 900
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.04
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.6
        bsdf.inputs["Specular IOR Level"].default_value = 0.25   # less grey sheen, truer colour

def line_mat(nt, bsdf):
    if RUBBER:   # white metal: pearl-white lacquer over metal, crisp reflections
        bsdf.inputs["Base Color"].default_value = (0.95, 0.95, 0.97, 1)
        bsdf.inputs["Metallic"].default_value = 0.75; bsdf.inputs["Roughness"].default_value = 0.26
        bsdf.inputs["Coat Weight"].default_value = 0.6; bsdf.inputs["Coat Roughness"].default_value = 0.08
    else:
        bsdf.inputs["Base Color"].default_value = (0.92, 0.92, 0.92, 1)
        bsdf.inputs["Roughness"].default_value = 0.5

base.data.materials.append(material("sticker", base_mat))
lines.data.materials.append(material("lines", line_mat))

# white floor for the angle shots; the main render is on a clear background
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -PUFF))
floor = bpy.context.object; floor.name = "floor"
fm = bpy.data.materials.new("floor"); fm.use_nodes = True
fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1, 1, 1, 1)
fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
floor.data.materials.append(fm); floor.hide_render = True

world = bpy.data.worlds.new("studio"); scene.world = world; world.use_nodes = True
wn = world.node_tree
env = wn.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(str(HDRI.with_name("studio_small_08_2k.hdr") if RUBBER else HDRI))
bg = wn.nodes["Background"]; bg.inputs["Strength"].default_value = 0.3
wn.links.new(env.outputs["Color"], bg.inputs["Color"])

def aim(ob, target=Vector((0, 0, 0))):
    f = (target - ob.location).normalized()
    r = f.cross(Vector((0, 1, 0))).normalized(); u = r.cross(f)
    ob.rotation_euler = Matrix((r, u, -f)).transposed().to_euler()

def lamp(name, loc, energy, size, colour=(1, 1, 1)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.name = name; l.data.energy = energy; l.data.size = size; l.data.color = colour; aim(l)
    l.visible_camera = False

if RUBBER:
    g = np.asarray(bpy.data.images.load(str(OUT / "gradient.png")).pixels[:]).reshape(256, 256, 4)
    blue, plum = g[-1, 0, :3], g[0, -1, :3]            # the sticker's own two colours (image rows run bottom-up)
    vivid = lambda c: tuple(np.clip((c - c.min() * 0.75) / (c.max() - c.min() * 0.75), 0, 1))
    lamp("key", (-2.4, 2.6, 3.2), 150, 2.6, (1.0, 0.97, 0.93))      # big warm softbox, top left
    lamp("rim-plum", (3.2, -1.2, 1.0), 110, 1.6, vivid(plum))       # low coloured rims in the brand's own hues
    lamp("rim-blue", (-3.0, -2.2, 0.9), 80, 1.6, vivid(blue))
    lamp("top", (0.3, 0.2, 5.0), 110, 5.0)                           # a wide soft ceiling: what the metal mirrors, so it reads white
    lamp("strip", (0.4, 3.4, 1.4), 55, 0.9)                        # a strip light for long highlights on the metal
    bpy.context.object.data.shape = "RECTANGLE"; bpy.context.object.data.size = 3.5; bpy.context.object.data.size_y = 0.35
else:
    lamp("key", (-2.2, 2.4, 3.0), 210, 2.2)      # soft key from the top left
    lamp("fill", (2.5, -1.5, 3.5), 18, 4)        # gentle fill

bpy.ops.object.camera_add(location=(0, 0, 8.5) if RUBBER else (1.0, -1.1, 8.5))   # rubber look: straight on, to compare with the flat logo
cam = bpy.context.object; scene.camera = cam; cam.data.lens = 138; aim(cam)

scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "METAL"; prefs.get_devices()
    for d in prefs.devices: d.use = True
    scene.cycles.device = "GPU"
except Exception as e:
    print("GPU not used:", e)
scene.cycles.samples = 200; scene.cycles.use_denoising = True
scene.render.film_transparent = True
scene.render.resolution_x = scene.render.resolution_y = 2000
scene.view_settings.view_transform = "Standard"
scene.render.filepath = str(OUT / "render.png")

bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"{NAME}.blend"))
bpy.ops.render.render(write_still=True)

bpy.ops.object.select_all(action="DESELECT")
for ob in (base, lines): ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT / f"{NAME}.glb"), use_selection=True, export_apply=True)
for ob, ratio in ((base, 0.10), (lines, 0.14 / F ** 2 * 1.5)):          # a light copy for the turnable web viewer
    m = ob.modifiers.new("web", "DECIMATE"); m.ratio = ratio
bpy.ops.export_scene.gltf(filepath=str(OUT / f"{NAME}-web.glb"), use_selection=True, export_apply=True)
for ob in (base, lines): ob.modifiers.remove(ob.modifiers["web"])
print("DONE", base.dimensions[:], lines.dimensions[:])
