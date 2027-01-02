# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The shots from the camera mode of the browser version, taken again in the film version: the same place, the same lens, the same focus, with every bevel and every thread.

    Blender -b pub.blend --python shot.py -- <picture.png, film.mp4 or shot.json> <out folder> [width, 1920] [samples, 200] [every n-th frame, 1]

Every picture and film from the browser carries its shot inside; a .json with the same words works too: {"name", "room", "mm", "stop", "squeeze", "sharp", "frames": [[x, y, z, yaw, pitch, roll, mm, focus], ...]}. One frame is a still (.png), more are a film: numbered pictures at 24 a second.
Metres and degrees; yaw 0 looks along the front to the right, 90 away from the street. mm: on a picture 36 mm wide. stop: the iris. sharp: the spot of the picture to focus on, [across, down] from 0 to 1, instead of the focus in metres. him: for every frame the second of Scrappy's round (act.py), clock: the second of the house, for Gravy's breath. The pub counts as a model at a sixth of its size, so the focus is as shallow as on a real miniature set.
"""
import json, math, os, sys
import bpy
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alive, light, lens

stage = None


def told(f):
    """The shot inside a picture (a text field of the PNG), inside a film (an empty box at the end of the MP4), or as it is in a .json."""
    b = open(f, "rb").read()
    if f.lower().endswith(".json"): return json.loads(b)
    i = b.find(b"tEXtshot\0") if f.lower().endswith(".png") else b.rfind(b"free{")
    if i < 0: sys.exit(f"There is no shot inside {f}")
    return json.loads(b[i + 9:i + 4 + int.from_bytes(b[i - 4:i], "big")] if b[i:i + 4] == b"tEXt" else b[i + 4:i - 4 + int.from_bytes(b[i - 4:i], "big")])


a = sys.argv[sys.argv.index("--") + 1:]; todo = told(a[0]); out = os.path.abspath(a[1]); width = int(a[2]) if len(a) > 2 else 1920; samples = int(a[3]) if len(a) > 3 else 200; each = int(a[4]) if len(a) > 4 else 1; os.makedirs(out, exist_ok=True); light.pictures(); s = bpy.context.scene
UP = dict(bar=.15, back=.1, hall=.9, toilets=.5, kitchen=.15, workshop=.35, beer=.5, miko=.30, theirs=.30, corridor=.95, bath=.20, attic=1.5, street=0.); DAY = ("miko", "theirs", "corridor", "attic", "bath")
c = s.cycles; lens.careful(samples); lens.finish(); p = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "METAL", "CUDA"):
    try: p.compute_device_type = kind; p.get_devices()
    except TypeError: continue
    if any(d.type == kind for d in p.devices): [setattr(d, "use", d.type == kind) for d in p.devices]; c.device = "GPU"; break
s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = width, round(width * 9 / 16), 100; s.render.image_settings.file_format = "PNG"; q = bpy.data.cameras.new("shot"); cam = bpy.data.objects.new("shot", q); s.collection.objects.link(cam); s.camera = cam; q.sensor_width = 36; q.clip_start = .02; q.clip_end = 300; q.dof.use_dof = True

def touched(cam, u, v):
    """How far away the thing is that shows at (u, v) of the picture, 0 0 at the top left."""
    bpy.context.view_layer.update(); x, y = (u - .5) * 36 / cam.data.lens, (.5 - v) * 36 * 9 / 16 / cam.data.lens; M = cam.matrix_world; d = (M.to_3x3() @ Vector((x, y, -1))).normalized(); hit, p, *_ = s.ray_cast(bpy.context.evaluated_depsgraph_get(), M.translation, d); return -(M.inverted() @ p).z if hit else None


for shot in todo if isinstance(todo, list) else [todo]:
    room = shot.get("room", "bar"); light.at(shot.get("when") or ("day" if room in DAY else "evening")); s.view_settings.exposure += UP.get(room, 0) + shot.get("exposure", 0); frames = shot["frames"][::each]; him, clock = (shot.get(q, [])[::each] for q in ("him", "clock")); name = "".join(ch if ch.isalnum() else "-" for ch in shot["name"]).strip("-"); q.dof.aperture_ratio = shot.get("squeeze", 2.); q.dof.aperture_blades = 0
    for i, (x, y, z, yaw, pitch, roll, mm, focus) in enumerate(frames):
        if i < len(him): stage = stage or alive.Stage(sum(len(m.polygons) for m in bpy.data.meshes) < 3e6); stage.show(int(him[i] * 12 + .01))      # Scrappy stands where he stood, twelve pictures a second
        if i < len(clock) and room == "bar": alive.breathe(int(clock[i] * 12) / 12)
        w, h = math.radians(yaw), math.radians(pitch); d = Vector((math.cos(w) * math.cos(h), math.sin(w) * math.cos(h), math.sin(h))); cam.matrix_world = Matrix.Translation((x, y, z)) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, "Z"); q.lens = mm; q.dof.focus_distance = touched(cam, *shot["sharp"]) or focus if "sharp" in shot else focus; q.dof.aperture_fstop = shot.get("stop", 5.6) / lens.MODEL
        s.render.filepath = os.path.join(out, name + (f"/{i:04d}" if len(frames) > 1 else "") + ".png"); bpy.ops.render.render(write_still=True); print("photo", name, i + 1, "of", len(frames), flush=True)
