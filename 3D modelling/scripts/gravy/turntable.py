# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Gravy once all the way round, on nothing but his own shadow, for a page he can be turned on.

    Blender -b ../../models/gravy/gravy.blend --python turntable.py -- <out folder> [pictures, 72] [samples, 64] [single pictures, for a look]
    The same on gravy-walking.blend, gravy-sitting.blend, gravy-lying.blend or gravy-reaching.blend turns that one.
"""
import math, os, sys
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import actor, poses

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; many = int(a[1]) if len(a) > 1 else 72; os.makedirs(a[0], exist_ok=True); s = bpy.context.scene; poses.pose("still"); there = set(bpy.data.objects); actor.studio(True); actor.metal(int(a[2]) if len(a) > 2 else 64)
    up = poses.body() == "reaching"      # he stands on his hind legs: taller, and with two crates before him
    if up: import stage; stage.leaning()
    lamps = [o for o in bpy.data.objects if o not in there and o.type == "LIGHT"]; s.render.use_persistent_data = True
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(cam); s.camera = cam; to = Vector((0, 0, .70 if up else .535)); cam.location = (4.6, 0, 1.12); cam.rotation_euler = (to - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 36 * (to - cam.location).length / (2.62 if up else 1.98); s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1440, 1080, 100
    him = bpy.data.objects["Gravy"]; xs = [(him.matrix_world @ Vector(c)).x for c in him.bound_box]; mid = Matrix.Translation(((min(xs) + max(xs)) / 2 * (poses.body() != "standing") + .16 * up, 0, 0))      # he turns round his own middle, and keeps his size and his floor from pose to pose
    bpy.context.view_layer.update(); start = {o: Matrix.Rotation(math.radians(38 if o in lamps else 0), 4, "Z") @ o.matrix_world for o in (*lamps, cam)}      # the big lamp stays to the left of the lens, all the way round
    for i in ([int(q) for q in a[3:]] or range(many)):
        path = f"{a[0]}/{i:02d}.png"
        if not a[3:] and os.path.exists(path): continue
        for o, m in start.items(): o.matrix_world = mid @ Matrix.Rotation(-2 * math.pi * i / many, 4, "Z") @ m
        poses.spark(); s.render.filepath = path; bpy.ops.render.render(write_still=True); print("side", i, flush=True)
