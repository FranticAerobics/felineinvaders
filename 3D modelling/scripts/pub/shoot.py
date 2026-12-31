# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Takes pictures of the pub.

    Blender -b pub.blend --python shoot.py -- <out folder> <view,view or all> [width, 1600] [samples, 256] [plain]
"""
import math, os, sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cameras, light
a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]; names = [*cameras.VIEWS, *cameras.PLANS] if a[1] == "all" else a[1].split(","); width = int(a[2]) if len(a) > 2 else 1600; samples = int(a[3]) if len(a) > 3 else 256; s = bpy.context.scene; os.makedirs(out, exist_ok=True); light.pictures()
s.render.engine = "CYCLES"; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.max_bounces = 10; s.cycles.diffuse_bounces = 5; s.cycles.glossy_bounces = 5; s.cycles.transmission_bounces = 10; s.cycles.transparent_max_bounces = 24; s.cycles.sample_clamp_indirect = 6; s.cycles.caustics_reflective = False; s.cycles.caustics_refractive = False; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .015
s.render.use_persistent_data = True
p = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "METAL", "CUDA"):
    try: p.compute_device_type = kind; p.get_devices()
    except TypeError: continue
    if any(d.type == kind for d in p.devices): [setattr(d, "use", d.type == kind) for d in p.devices]; s.cycles.device = "GPU"; break
s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"
for n in names:
    if n in cameras.PLANS:
        z, when, more, gone = cameras.PLANS[n]; mx, my, high, shape = cameras.PLAN_AT; c = bpy.data.objects.get("plan") or bpy.data.objects.new("plan", bpy.data.cameras.new("plan")); s.collection.objects.link(c) if not c.users_collection else None; c.data.type = "ORTHO"; c.data.ortho_scale = high; c.data.sensor_fit = "VERTICAL"; c.data.clip_start = .001; c.location = (mx, my, z); c.rotation_euler = (0, 0, 0); s.camera = c; bpy.context.view_layer.update()
    else: q, to, mm, when, gone, shape = cameras.VIEWS[n]; more = cameras.EXPOSE.get(n, 0); s.camera = bpy.data.objects["view, " + n]
    if n in cameras.VIEWS: s.camera.data.lens = mm; s.camera.matrix_world = cameras.k.aim(q, to)
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = width, round(width / shape), 100; light.at(when); s.view_settings.exposure += more
    for col in bpy.data.collections: col.hide_render = any(col.name == g or col.name.startswith(g + ",") for g in gone)
    s.render.image_settings.file_format = "PNG"; s.render.filepath = os.path.abspath(f"{out}/{n}.png"); bpy.ops.render.render(write_still=True); print("photo", n, flush=True)
