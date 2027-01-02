# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Builds the whole pub into one file.

    Blender -b --factory-startup --python build.py -- <out.blend> [light|simple] [plain] [only: shell,bar,street,kitchen,scrappy,cellar,rooms,attic,lived,bath]
"""
import os, sys, time, importlib
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True)
import kit, stuff
kit.SIMPLE = "simple" in a; kit.LIGHT = "light" in a or kit.SIMPLE; stuff.FINE[0] = "plain" not in a and not kit.SIMPLE; stuff.RELIEF[0] = not kit.LIGHT; stuff.SHEET[0] = kit.LIGHT and not kit.SIMPLE      # light: fewer faces, for the browser. simple: only shapes and colours, for any machine. plain: quick surfaces, for a first look
only = next((q.split(",") for q in a[1:] if q not in ("light", "plain", "simple")), ["shell", "bar", "street", "kitchen", "scrappy", "cellar", "rooms", "attic", "lived", "bath"])
for part in only:                                                         # "lived.upstairs": one function of a part, to try a room
    t = time.time(); m, _, f = part.partition("."); getattr(importlib.import_module(m), f or "build")(); print(f"PUB {part}: {time.time() - t:.1f} s, {len(bpy.data.objects)} objects", flush=True)
import cameras, settle
import canon, light; canon.his_light(); light.sun_inside() if "rooms" in only or "attic" in only else None; settle.backs(); settle.hold(); settle.apply(); cameras.build(); s = bpy.context.scene; s.unit_settings.system = "METRIC"; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[0]), compress=False, relative_remap=True)
print("PUB saved", a[0], sum(len(m.polygons) for m in bpy.data.meshes), "faces")
