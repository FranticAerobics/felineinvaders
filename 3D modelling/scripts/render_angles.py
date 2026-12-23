# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Render the built sticker from several angles.
Run:  /Applications/Blender.app/Contents/MacOS/Blender -b models/<name>/<name>.blend --python scripts/render_angles.py
Then: tools/venv/bin/python scripts/angles_pdf.py <name>
"""
import bpy, math
import numpy as np
from pathlib import Path
from mathutils import Vector, Matrix

OUT = Path(bpy.data.filepath).parent / "angles"
OUT.mkdir(exist_ok=True)
sc = bpy.context.scene; cam = sc.camera
# clear background, and a floor that only catches the shadow: on a white page every view is the same
# clean white, with no horizon line in the low ones (angles_pdf.py lays them on white)
floor = bpy.data.objects["floor"]; floor.scale = (25, 25, 1); floor.hide_render = False
floor.is_shadow_catcher = True
sc.render.film_transparent = True
SAMPLES = 320; sc.cycles.samples = SAMPLES
SHADOW, SHADOW_FLOOR = 0.5, 0.15     # how much of the caught shadow stays, and the faint wash that is dropped altogether
prefs = bpy.context.preferences.addons["cycles"].preferences      # the graphics card is a setting of the machine, not of the file
for kind in ("OPTIX", "METAL", "CUDA"):
    try:
        prefs.compute_device_type = kind; prefs.get_devices()
        if not any(d.type == kind for d in prefs.devices): continue
        for d in prefs.devices: d.use = d.type == kind
        sc.cycles.device = "GPU"; print("GPU:", kind); break
    except Exception as e:
        print("GPU", kind, "not used:", e)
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
    # the caught shadow comes out heavy and wide: keep the sticker as rendered, thin the shadow to a soft hint.
    # A quick second render without the floor says which pixels are the sticker.
    floor.hide_render = True; sc.cycles.samples = 16; sc.render.filepath = str(OUT / "_mask.png")
    bpy.ops.render.render(write_still=True)
    floor.hide_render = False; sc.cycles.samples = SAMPLES
    img = bpy.data.images.load(str(OUT / f"{name}.png")); mask = bpy.data.images.load(str(OUT / "_mask.png"))
    px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4); m = np.array(mask.pixels[:], dtype=np.float32).reshape(-1, 4)[:, 3]
    px[:, 3] = m + (1 - m) * np.clip(px[:, 3] - SHADOW_FLOOR, 0, 1) * SHADOW
    img.pixels.foreach_set(px.ravel()); img.save()
    bpy.data.images.remove(img); bpy.data.images.remove(mask); (OUT / "_mask.png").unlink()
    print("VIEW", name)
