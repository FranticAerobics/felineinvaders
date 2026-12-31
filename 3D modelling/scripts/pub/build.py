# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Builds the whole pub into one file.

    Blender -b --factory-startup --python build.py -- <out.blend> [light] [plain] [only: shell,bar,street,kitchen,cellar,rooms,attic]
"""
import os, sys, time, importlib
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True)
import kit, stuff
kit.LIGHT = "light" in a; stuff.FINE[0] = "plain" not in a                 # light: fewer faces, for the browser. plain: quick surfaces, for a first look
only = next((q.split(",") for q in a[1:] if q not in ("light", "plain")), ["shell", "bar", "street", "kitchen", "cellar", "rooms", "attic", "lived"])
for part in only:
    t = time.time(); importlib.import_module(part).build(); print(f"PUB {part}: {time.time() - t:.1f} s, {len(bpy.data.objects)} objects", flush=True)
import cameras, settle
import canon; canon.his_light(); settle.backs(); settle.hold(); settle.apply(); cameras.build(); s = bpy.context.scene; s.unit_settings.system = "METRIC"; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[0]), compress=False, relative_remap=True)
print("PUB saved", a[0], sum(len(m.polygons) for m in bpy.data.meshes), "faces")
