# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Photographs Scrappy's round (act.py), picture by picture, in the finished house.

    Blender -b <pub or light.blend> --python clip.py -- check                                      does he run into anything? a minute, on the light house
    Blender -b <pub or light.blend> --python clip.py -- <out folder> <shots|view> [first] [last] [width, 1280] [samples, 64] [quick]
A shot is a place for the camera and the seconds it lasts (SHOTS); "shots" takes them all, one after another. quick: no light, only to see how he moves.
"""
import os, sys, time
import bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as k, stuff as s
a = sys.argv[sys.argv.index("--") + 1:]; scene = bpy.context.scene; film = "film" in os.path.basename(bpy.data.filepath) or sum(len(m.polygons) for m in bpy.data.meshes) > 3e6
k.LIGHT, k.SIMPLE = not film, False; s.FINE[0] = True; s.RELIEF[0] = film
import act, alive, light, cameras, lens
from plan import BED

stage = alive.Stage(not film); LEAF, REST, N = stage.leaf, stage.rest, stage.round["n"]


def house():
    """Everything that stands still, as one surface."""
    dg = bpy.context.evaluated_depsgraph_get(); V, F, names, own, n, shape = [], [], [], [], 0, {}
    for i in dg.object_instances:
        o = i.object
        if o.type != "MESH" or not len(o.data.polygons) or o.name in REST: continue
        if o.data.name not in shape: me = o.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); shape[o.data.name] = v.reshape(-1, 3).copy(), t.reshape(-1, 3).copy()
        v, t = shape[o.data.name]; A = np.array(i.matrix_world); w = v @ A[:3, :3].T + A[:3, 3]
        if w[:, 2].max() < -.2 or w[:, 2].min() > 2.1 or w[:, 1].min() > 14: continue
        V.append(w); F.append(t + n); own.append(np.full(len(t), len(names))); names.append(i.parent.name if i.is_instance else o.name); n += len(w)
    return np.concatenate(V), np.concatenate(F), np.concatenate(own), names


def solid(name):
    V, F, n = [], [], 0
    for o in k._props[name].objects if name else LEAF:
        if o.type != "MESH": continue
        me = o.data; me.calc_loop_triangles(); v = np.array([q.co for q in me.vertices], float).reshape(-1, 3); A = np.array(o.matrix_basis); t = np.array([q.vertices for q in me.loop_triangles], int).reshape(-1, 3); V.append(v @ A[:3, :3].T + A[:3, 3]); F.append(t + n); n += len(v)
    return np.concatenate(V), np.concatenate(F)


if a[0] == "check":
    V, F, own, names = house(); tree = BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True); seen = {}; parts = {}; print("CLIP house", len(F), flush=True)
    lv, lt = solid(None); hinge = Vector(LEAF[0]["leaf"][:3])
    for i in range(0, N, 2):
        f = act.frame(i); B = np.array(k.T(*hinge) @ k.rot(f["door"]) @ k.T(*-hinge)); leaf = BVHTree.FromPolygons((lv @ B[:3, :3].T + B[:3, 3]).tolist(), lt.tolist(), all_triangles=True)
        for n, Q in f["parts"] + [(n, Q) for n, Q in f["plates"] if n.startswith("double on a plate")]:
            if n not in parts: parts[n] = solid(n)
            v, t = parts[n]; A = np.array(Q); w = v @ A[:3, :3].T + A[:3, 3]; me_ = BVHTree.FromPolygons(w.tolist(), t.tolist(), all_triangles=True); hit = tree.overlap(me_); len(leaf.overlap(me_)) and seen.setdefault((n.split(",")[0], "the swing door"), []).append(i)
            for j in {own[h[0]] for h in hit}:
                m = names[j]
                if "floor" in m or "flag" in m: continue
                seen.setdefault((n.split(",")[0], m), []).append(i)
    gap = []
    for i in range(0, N, 2):
        w = next(Q for n, Q in act.frame(i)["parts"] if n == "scrappy wheel").translation; p = tree.ray_cast(w, Vector((0, 0, -1)), 1.)[0]; p and gap.append((w.z - p.z - .188, i))
    gap.sort(); print(f"CLIP the tyre over the floor: from {gap[0][0] * 1000:.0f} mm ({gap[0][1] / 12:.1f} s) to {gap[-1][0] * 1000:.0f} mm ({gap[-1][1] / 12:.1f} s), mostly {gap[len(gap) // 2][0] * 1000:.0f}")
    for (n, m), f in sorted(seen.items(), key=lambda q: -len(q[1])): print("HIT", n, "|", m, "|", len(f), "pictures,", f"{f[0] / 12:.1f}-{f[-1] / 12:.1f} s", flush=True)
    sys.exit()


# ---- the camera ----

SHOTS = {                                                                   # from second, to second, the camera, what it looks at (None: him, and the camera turns with him), millimetres, stop
    "takes": (0., 3.1, (8.30, 7.98, 1.50), (9.26, 8.70, 1.12), 22, 11.), "door": (7.6, 9.9, (8.05, 6.60, 1.28), (6.15, 7.05, 1.08), 26, 11.), "crosses": (11.6, 15.2, (6.35, 2.35, .62), None, 28, 8.),
    "serves": (16.6, 25.6, (8.12, 1.98, 1.42), (6.88, 3.04, 1.08), 23, 11.), "by the fire": (55.4, 64.0, (1.15, 4.35, 1.02), (3.41, 5.17, 1.10), 24, 11.),      # from beside the fire: his face, and the whole bar behind him
    "asleep": (70.5, 75.5, (2.75, 6.75, 1.00), (.70, 5.90, .40), 27, 11.),      # Scrappy is back in the kitchen: Gravy alone, a breath and a bit
}


def camera(at, to, mm, name="camera of the clip"):
    c = bpy.data.objects.get(name) or bpy.data.objects.new(name, bpy.data.cameras.new(name)); c.name not in scene.collection.objects and scene.collection.objects.link(c); c.data.lens = mm; c.data.sensor_width = 36; c.data.clip_start = .03; c.matrix_world = k.aim(at, to); scene.camera = c; return c


out, which = a[0], a[1]; w = int(a[4]) if len(a) > 4 else 1280; samples = int(a[5]) if len(a) > 5 else 64; fast = "quick" in a; os.makedirs(out, exist_ok=True)
if fast:
    scene.render.engine = "BLENDER_WORKBENCH"; sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_cavity = True; sh.show_shadows = False; scene.render.film_transparent = False
    for m in bpy.data.materials:
        f = m.get("flat"); m.diffuse_color = (*[(c / 255) ** 2.2 for c in f], 1) if f is not None else m.diffuse_color
else:
    light.pictures(); lens.careful(samples); lens.finish(); p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL" if sys.platform == "darwin" else "OPTIX"; p.get_devices(); [setattr(d, "use", d.type != "CPU") for d in p.devices]; scene.cycles.device = "GPU"; scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "AgX"; scene.view_settings.look = "AgX - Medium High Contrast"; light.at("evening")
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, round(w * 9 / 16), 100; scene.render.image_settings.file_format = "JPEG" if fast else "PNG"; base = scene.view_settings.exposure
first, last = (float(a[2]) if len(a) > 2 else 0), (float(a[3]) if len(a) > 3 else 1e9)
for i in range(N):
    q = i / act.FPS
    if not first <= q < min(last, N / act.FPS): continue
    path = os.path.abspath(f"{out}/{i:04d}.{'jpg' if fast else 'png'}")
    if os.path.exists(path): continue
    f = stage.show(i); him = f["body"].translation; fast or (which == "shots" and q < 50) or alive.breathe(q)
    if which == "follow": r = f["stand"]; camera(r @ Vector((-1.25, -2.0, 1.55)), him + Vector((0, 0, .95)), 24)
    elif which == "top": camera((him.x, him.y, 2.9), him + Vector((0, .001, 0)), 16)
    elif which in SHOTS or which == "shots":
        n = which if which in SHOTS else next((n for n, v in SHOTS.items() if v[0] <= q < v[1]), None)
        if not n: continue
        _, _, at, to, mm, stop = SHOTS[n]; to = Vector(to) if to else him + Vector((0, 0, .95)); cam = camera(at, to, mm); sharp = Vector((*BED, .45)) if n == "asleep" else him + Vector((0, 0, 1.15)); fast or lens.focus(cam.data, (sharp - Vector(at)).length - .15, stop)
    else: scene.camera = bpy.data.objects["view, " + which]
    if not fast: scene.view_settings.exposure = base + .2
    scene.render.filepath = path; t0 = time.time(); bpy.ops.render.render(write_still=True); print("CLIP", i, f"{time.time() - t0:.1f} s", flush=True)
