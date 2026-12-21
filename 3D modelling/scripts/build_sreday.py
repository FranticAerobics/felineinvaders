"""Step 2: build the puffy 3D sticker from the traced outlines and render it.
Run:  /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/build_sreday.py
Out:  models/sreday/sreday.blend, sreday.glb, render.png
"""
import bpy, bmesh, math
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "models" / "sreday"
HDRI = ROOT / "tools" / "hdri" / "studio_small_09_2k.hdr"
SIZE = 2.0          # sticker width in Blender units
BASE_T = 0.16       # base thickness
LINE_H = 0.011      # how far the white lines stand out

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def import_svg(name):
    before = set(bpy.data.objects)
    bpy.ops.import_curve.svg(filepath=str(OUT / f"{name}.svg"))
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    bpy.ops.object.select_all(action="DESELECT")
    return ob

base = import_svg("silhouette")
lines = import_svg("lines")

# both came from the same 6000pt canvas: scale and centre them together
k = SIZE / max(base.dimensions.x, base.dimensions.y)
bb = [base.matrix_world @ Vector(c) for c in base.bound_box]
centre = sum(bb, Vector()) / 8
centre.z = 0
for ob in (base, lines):
    ob.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-centre) @ ob.matrix_world)
    ob.matrix_world = Matrix.Identity(4)

def solid(ob, thickness, z_bottom, voxel, smooth):
    """flat outline -> solid slab -> soft rounded edges"""
    c = ob.data
    c.dimensions = "2D"; c.fill_mode = "NONE"; c.resolution_u = 24   # outlines only
    c.extrude = 0; c.bevel_depth = 0
    while c.materials: c.materials.pop()
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
    # fill here, not in the curve: Blender's curve fill misses some holes (the letter E)
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=bm.edges[:])
    bm.normal_update()                                             # every face must look up
    for f in bm.faces:
        if f.normal.z < 0: f.normal_flip()
        f.material_index = 0
    bm.to_mesh(ob.data); bm.free()
    ob.location.z = z_bottom
    m = ob.modifiers.new("thick", "SOLIDIFY"); m.thickness = thickness; m.offset = 1
    if voxel:      # big soft shape: rebuild as one skin and relax it
        m = ob.modifiers.new("remesh", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel
        m.use_smooth_shade = True
        m = ob.modifiers.new("soft", "SMOOTH"); m.factor = 0.8; m.iterations = smooth
    else:          # thin lines: keep the exact outline, just round the top edges
        m = ob.modifiers.new("round", "BEVEL"); m.width = smooth; m.segments = 4
        m.limit_method = "ANGLE"; m.angle_limit = math.radians(40)
        for p in ob.data.polygons: p.use_smooth = True
        m = ob.modifiers.new("normals", "WEIGHTED_NORMAL"); m.keep_sharp = False
    ob.select_set(False)

solid(base, BASE_T, 0.0, 0.006, 180)
solid(lines, LINE_H + 0.003, BASE_T - 0.003, None, LINE_H * 0.45)

def material(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    build(nt, bsdf); return m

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
    bsdf.inputs["Roughness"].default_value = 0.55

def line_mat(nt, bsdf):
    bsdf.inputs["Base Color"].default_value = (0.9, 0.9, 0.9, 1)
    bsdf.inputs["Roughness"].default_value = 0.45

base.data.materials.append(material("sticker", base_mat))
lines.data.materials.append(material("lines", line_mat))

# white floor, studio light, camera slightly off-axis like the target picture
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
floor = bpy.context.object; floor.name = "floor"
fm = bpy.data.materials.new("floor"); fm.use_nodes = True
fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1, 1, 1, 1)
fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
floor.data.materials.append(fm)

world = bpy.data.worlds.new("studio"); scene.world = world; world.use_nodes = True
wn = world.node_tree
env = wn.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(str(HDRI))
bg = wn.nodes["Background"]; bg.inputs["Strength"].default_value = 0.9
wn.links.new(env.outputs["Color"], bg.inputs["Color"])

bpy.ops.object.light_add(type="AREA", location=(-1.8, 2.0, 3.2))
key = bpy.context.object; key.data.energy = 140; key.data.size = 3.0
f = (Vector((0, 0, 0.05)) - key.location).normalized()
r = f.cross(Vector((0, 1, 0))).normalized(); u = r.cross(f)
key.rotation_euler = Matrix((r, u, -f)).transposed().to_euler()

bpy.ops.object.camera_add(location=(0.9, -1.0, 8.5))
cam = bpy.context.object; scene.camera = cam
cam.data.lens = 100
f = (Vector((0, 0, 0.05)) - cam.location).normalized()
r = f.cross(Vector((0, 1, 0))).normalized(); u = r.cross(f)
cam.rotation_euler = Matrix((r, u, -f)).transposed().to_euler()

scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "METAL"; prefs.get_devices()
    for d in prefs.devices: d.use = True
    scene.cycles.device = "GPU"
except Exception as e:
    print("GPU not used:", e)
scene.cycles.samples = 160; scene.cycles.use_denoising = True
scene.render.resolution_x = scene.render.resolution_y = 1600
scene.view_settings.view_transform = "Standard"
scene.render.filepath = str(OUT / "render.png")

bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "sreday.blend"))
bpy.ops.render.render(write_still=True)

floor.select_set(False)
for ob in (base, lines): ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT / "sreday.glb"), use_selection=True, export_apply=True)
print("DONE", base.dimensions[:], lines.dimensions[:])
