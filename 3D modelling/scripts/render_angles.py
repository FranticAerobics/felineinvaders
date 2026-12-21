"""Render the built sticker from several angles.
Run:  /Applications/Blender.app/Contents/MacOS/Blender -b models/<name>/<name>.blend --python scripts/render_angles.py
Then: tools/venv/bin/python scripts/angles_pdf.py <name>
"""
import bpy, math
from pathlib import Path
from mathutils import Vector, Matrix

OUT = Path(bpy.data.filepath).parent / "angles"
OUT.mkdir(exist_ok=True)
sc = bpy.context.scene; cam = sc.camera
# plain white studio: big floor, and the camera sees white behind it
floor = bpy.data.objects["floor"]; floor.scale = (25, 25, 1); floor.hide_render = False
sc.render.film_transparent = False
fb = floor.data.materials[0].node_tree.nodes["Principled BSDF"]      # keep the floor white, shadows soft
fb.inputs["Emission Color"].default_value = (1, 1, 1, 1); fb.inputs["Emission Strength"].default_value = 0.62
nt = sc.world.node_tree; out = nt.nodes["World Output"]; bg = nt.nodes["Background"]
white = nt.nodes.new("ShaderNodeBackground"); white.inputs["Color"].default_value = (1, 1, 1, 1)
lp = nt.nodes.new("ShaderNodeLightPath"); mix = nt.nodes.new("ShaderNodeMixShader")
nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
nt.links.new(bg.outputs[0], mix.inputs[1]); nt.links.new(white.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], out.inputs["Surface"])
sc.cycles.samples = 128
sc.render.resolution_x = sc.render.resolution_y = 1400
TARGET = Vector((0, 0, 0))

# name, tilt away from straight-on (deg), direction the camera leans to (deg, 0 = right, 90 = top), distance, lens
VIEWS = [
    ("1-front", 0, 0, 8.5, 100),
    ("2-from-the-left", 40, 180, 8.5, 100),
    ("3-from-the-right", 40, 0, 8.5, 100),
    ("4-from-below", 50, 270, 8.5, 100),
    ("5-corner", 55, 225, 8.5, 100),
    ("6-edge-on", 74, 250, 8.5, 100),
    ("7-close-up", 55, 240, 3.2, 100),
]
for name, tilt, lean, dist, lens in VIEWS:
    t, a = math.radians(tilt), math.radians(lean)
    cam.location = TARGET + dist * Vector((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
    f = (TARGET - cam.location).normalized()
    up = Vector((0, 1, 0)) if abs(f.y) < 0.95 else Vector((0, 0, 1))
    if tilt > 60: up = Vector((0, 0, 1))
    r = f.cross(up).normalized(); u = r.cross(f)
    cam.rotation_euler = Matrix((r, u, -f)).transposed().to_euler()
    cam.data.lens = lens
    sc.render.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("VIEW", name)
