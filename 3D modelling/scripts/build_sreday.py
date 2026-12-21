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
PUFF = 0.105        # half the pillow's thickness at its fullest
PUFF_EDGE = 0.20    # how far in from the edge the pillow keeps rising

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---- the pillow shape: height from distance to the sticker's edge ----------
bbox = json.load(open(OUT / "shape.json"))
TUBE_R_PX = bbox["tube_r"]            # half the tube width in logo pixels, measured by trace_logo.py
DIST = np.load(OUT / "edge_distance.npy")
PXW = max(bbox["x1"] - bbox["x0"], bbox["y1"] - bbox["y0"])
K = SIZE / PXW                                    # Blender units per logo pixel
TUBE_H = TUBE_R_PX * K                            # as high as half their width: a half-round tube
CX, CY = (bbox["x0"] + bbox["x1"]) / 2, (bbox["y0"] + bbox["y1"]) / 2

def puff_height(x, y):
    px = np.clip(x / K + CX, 0, DIST.shape[1] - 1.001); py = np.clip(-y / K + CY, 0, DIST.shape[0] - 1.001)
    x0 = px.astype(int); y0 = py.astype(int); fx = px - x0; fy = py - y0
    d = (DIST[y0, x0] * (1 - fx) * (1 - fy) + DIST[y0, x0 + 1] * fx * (1 - fy)
         + DIST[y0 + 1, x0] * (1 - fx) * fy + DIST[y0 + 1, x0 + 1] * fx * fy) * K
    t = np.clip(d / PUFF_EDGE, 0, 1)
    return PUFF * np.sqrt(1 - (1 - t) ** 2.4) ** 0.9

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
move_z(base, lambda x, y, z: np.clip(z / (T0 / 2), -1, 1) * puff_height(x, y))
for p in base.data.polygons: p.use_smooth = True

# lines: round tubes grown straight from the logo's pixels, laid onto the pillow
LD = np.load(OUT / "line_distance.npy")
inside = LD > 0
near = inside.copy()                       # one pixel of margin, tucked under the surface
near[1:, :] |= inside[:-1, :]; near[:-1, :] |= inside[1:, :]
near[:, 1:] |= near[:, :-1].copy(); near[:, :-1] |= near[:, 1:].copy()
idx = -np.ones(LD.shape, dtype=np.int64); ys, xs = np.nonzero(near); idx[ys, xs] = np.arange(len(ys))
vx = (xs - CX) * K; vy = -(ys - CY) * K
t = np.clip(LD[ys, xs] / TUBE_R_PX, 0, 1)
vz = puff_height(vx, vy) - 0.0015 + TUBE_H * np.sqrt(1 - (1 - t) ** 2)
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

def base_mat(nt, bsdf):
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(OUT / "gradient.png")); tex.extension = "EXTEND"
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")      # world x,y -> 0..1 across the sticker
    mp.inputs["Location"].default_value = (0.5, 0.5, 0)
    mp.inputs["Scale"].default_value = (1 / SIZE, 1 / SIZE, 1)
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.6
    bsdf.inputs["Specular IOR Level"].default_value = 0.25   # less grey sheen, truer colour

def line_mat(nt, bsdf):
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
env = wn.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(str(HDRI))
bg = wn.nodes["Background"]; bg.inputs["Strength"].default_value = 0.3
wn.links.new(env.outputs["Color"], bg.inputs["Color"])

def aim(ob, target=Vector((0, 0, 0))):
    f = (target - ob.location).normalized()
    r = f.cross(Vector((0, 1, 0))).normalized(); u = r.cross(f)
    ob.rotation_euler = Matrix((r, u, -f)).transposed().to_euler()

bpy.ops.object.light_add(type="AREA", location=(-2.2, 2.4, 3.0))   # soft key from the top left
key = bpy.context.object; key.data.energy = 210; key.data.size = 2.2; aim(key)
bpy.ops.object.light_add(type="AREA", location=(2.5, -1.5, 3.5))   # gentle fill
fill = bpy.context.object; fill.data.energy = 18; fill.data.size = 4; aim(fill)

bpy.ops.object.camera_add(location=(1.0, -1.1, 8.5))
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
print("DONE", base.dimensions[:], lines.dimensions[:])
