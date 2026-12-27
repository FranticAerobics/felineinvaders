# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The pictures the art director needs of a thing: from the front, from two other sides, and close-ups of the spots where parts meet, because that is where a model gives itself away.

    Blender -b thing.blend --python photos.py -- <out folder> [size, 1000] [samples, 128]

A spot that has to be seen every time, a face, a lens, a lock: scene["close"] = [x, y, z, x, y, z] in the file. Those come first, the busy places fill up to six.

front.png has a clear background and is taken by the camera saved in the file, so it can be laid on the concept picture (match.py). close-1.png and so on have the same light.
"""
import math, os, sys
import bpy, numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check


def studio(size, samples=128, middle=(0, 0, 0)):
    """A big soft window on the left, a warm strip on the right, a rim from behind, and something for metal to mirror."""
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = samples; s.cycles.use_denoising = True; s.render.film_transparent = True; s.view_settings.view_transform = "Standard"; s.cycles.max_bounces = 10
    try:
        p = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "METAL", "CUDA"):
            try: p.compute_device_type = kind; p.get_devices()
            except TypeError: continue
            if any(d.type == kind for d in p.devices): [setattr(d, "use", d.type == kind) for d in p.devices]; s.cycles.device = "GPU"; break
    except KeyError: pass
    w = bpy.data.worlds.new("room"); s.world = w; N, L = w.node_tree.nodes, w.node_tree.links.new; co = N.new("ShaderNodeTexCoord"); xyz = N.new("ShaderNodeSeparateXYZ"); ramp = N.new("ShaderNodeValToRGB"); m = N.new("ShaderNodeMapRange"); m.inputs[1].default_value = -1
    L(co.outputs["Generated"], xyz.inputs[0]); L(xyz.outputs[2], m.inputs[0]); L(m.outputs[0], ramp.inputs[0]); e = ramp.color_ramp.elements; e[0].color = (.10, .075, .06, 1); e[1].color = (.62, .66, .72, 1); e.new(.5).color = (.20, .18, .17, 1); L(ramp.outputs[0], N["Background"].inputs[0]); N["Background"].inputs[1].default_value = .8
    for name, at, power, big, colour in (("window", (-1.5, -2.0, 1.9), 62, 1.3, (1, .97, .93)), ("strip", (2.1, -1.2, .7), 20, .7, (1, .86, .70)), ("rim", (.9, 2.1, 1.7), 46, .8, (.86, .92, 1))):
        l = bpy.data.lights.new(name, "AREA"); l.energy = power * size * size; l.size = big * size; l.color = colour; o = bpy.data.objects.new(name, l); s.collection.objects.link(o); o.location = Vector(middle) + Vector(at) * size; o.rotation_euler = (Vector(middle) - o.location).to_track_quat("-Z", "Y").to_euler()


def shoot(out, size, shape=1.):
    r = bpy.context.scene.render; r.resolution_x, r.resolution_y, r.resolution_percentage = round(size * min(1, shape)), round(size / max(1, shape)), 100; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"; r.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True); print("photo", os.path.basename(out))


def lens(name, at, to, mm=85, near=None):
    c = bpy.data.cameras.new(name); c.lens = mm; c.sensor_fit = "AUTO"; c.clip_start = .001; o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); return o


def spots(objects, n=4, wide=.20):
    """The places worth a close look: where many parts meet, and far enough from each other."""
    P, met, _ = check.meetings(objects); at = [w for *_, w in met]; pick = []
    if not at: return []
    big = float(np.linalg.norm(np.max([p.high for p in P], 0) - np.min([p.low for p in P], 0))); busy = [math.sqrt(sum((a - b).length < big * wide * .45 for b in at)) for a in at]
    while len(pick) < min(n, len(at)): k = max(range(len(at)), key=lambda k: busy[k] * min([1., *((at[k] - p).length / (big * wide * 1.4) for p in pick)]) ** 2); near = [b for b in at if (b - at[k]).length < big * wide * .45]; pick.append(sum(near, Vector()) / len(near))
    return pick


def photos(objects, out, size=1000, samples=128, close=4, wide=.20):
    os.makedirs(out, exist_ok=True); bpy.context.view_layer.update(); s = bpy.context.scene; box = np.array([o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]); mid = Vector((box.min(0) + box.max(0)) / 2); big = float(np.linalg.norm(np.ptp(box, axis=0))); own = s.camera; way = (own.matrix_world.to_translation() - mid).normalized() if own else Vector((.35, -1, .3)).normalized()
    must = [Vector(p) for p in np.array(s.get("close", []), float).reshape(-1, 3)]; spot = must + [p for p in spots(objects, close + len(must), wide) if all((p - q).length > big * wide * .5 for q in must)][:max(0, min(close, 6 - len(must)))]; studio(big / 1.6, samples, mid)
    if not own: own = s.camera = lens("front", mid + way * big * 3.2, mid)
    shape = s.render.resolution_x / s.render.resolution_y; shoot(f"{out}/front.png", size, shape)
    for k, turn in enumerate((70, 200), 1): s.camera = lens(f"side {k}", mid + Matrix.Rotation(math.radians(turn), 3, "Z") @ way * big * 2.3, mid); shoot(f"{out}/side-{k}.png", round(size * .7))
    deps = bpy.context.evaluated_depsgraph_get()
    for k, p in enumerate(spot, 1):                                       # from the side it is seen best from
        def free(d):
            hit = s.ray_cast(deps, p + d * big, -d, distance=big); return big if not hit[0] else (hit[1] - p).length
        ways = [(Matrix.Rotation(math.radians(z), 3, "Z") @ way + Vector((0, 0, up))).normalized() for z in (0, 25, -25, 50, -50, 90, -90, 180) for up in (0, .35, -.2)]; d = min(ways, key=lambda d: round(free(d) / big, 2)); s.camera = lens(f"close {k}", p + d * big * wide * 3.4, p, 120); shoot(f"{out}/close-{k}.png", size)
    s.camera = own


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; photos([o for o in bpy.context.scene.objects if o.type == "MESH" and not o.hide_render], a[0], int(a[1]) if len(a) > 1 else 1000, int(a[2]) if len(a) > 2 else 128)
