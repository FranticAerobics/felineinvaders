# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""How Gravy stands, sits, walks, chews. pose("sit") on the opened gravy.blend; everything is in plain directions: x to his nose, y to his left, z up.

    Blender -b ../../models/gravy/gravy.blend --python poses.py -- <out folder> [pose:view ...]
"""
import math, os, sys
import bpy
from mathutils import Matrix, Vector

AXIS = {"x": Vector((1, 0, 0)), "y": Vector((0, 1, 0)), "z": Vector((0, 0, 1))}


def bones(): return bpy.data.objects["Gravy bones"]


def rest():
    a = bones()
    for b in a.pose.bones: b.matrix_basis = Matrix()
    for k in bpy.data.objects["Gravy"].data.shape_keys.key_blocks[1:]: k.value = 0
    bpy.context.view_layer.update()


def turn(bone, **deg):
    """turn("head", y=10): nose down by ten degrees; z turns to his left, x rolls."""
    a = bones(); p = a.pose.bones[bone]
    for k, v in deg.items(): m = p.matrix.copy(); h = Matrix.Translation(m.translation); p.matrix = h @ Matrix.Rotation(math.radians(v), 4, AXIS[k]) @ h.inverted() @ m; bpy.context.view_layer.update()


def shift(bone, x=0, y=0, z=0):
    p = bones().pose.bones[bone]; m = p.matrix.copy(); m.translation += Vector((x, y, z)); p.matrix = m; bpy.context.view_layer.update()


def face(**k):
    s = bpy.data.objects["Gravy"].data.shape_keys.key_blocks
    for n, v in k.items():
        n = n.replace("_", " ")
        for q in ([n] if n in s else [n + " left", n + " right"]): s[q].value = v


def eyes(up=0, side=0):
    """Both eyes together: up, and to his left."""
    for k in (".L", ".R"): turn("eye" + k, y=-up, z=side)


def spark():
    """Puts the small window in each eye where the lens sees it, in the open part between the lids."""
    a = bones(); h = a.pose.bones["head"]; M = a.matrix_world @ h.matrix @ h.bone.matrix_local.inverted(); cam = bpy.context.scene.camera
    if not cam: return
    bpy.context.view_layer.update(); at = cam.matrix_world.translation
    for l in bpy.data.objects:
        if not l.name.startswith("Gravy glint") or "out" not in l: continue
        R = M.to_3x3(); e = M @ Vector(l["eye"]); out, up = (R @ Vector(l["out"])).normalized(), (R @ Vector(l["up"])).normalized(); see = (at - e).normalized(); side = out.cross(up); u = max(-.34, min(.34, see.dot(side))); n = (out + .075 * up + side * u).normalized(); p = e + n * l["ball"]; v = (at - p).normalized(); to = (2 * n.dot(v) * n - v).normalized(); l.data.size = .13; l.data.size_y = .16; l.matrix_world = Matrix.LocRotScale(p + to * .55, (-to).to_track_quat("-Z", "Y"), None)
    bpy.context.view_layer.update()


def carry(k=1.):
    """How he carries his head in all his pictures: high on a long soft neck, a little ahead of him, the nose tipped down."""
    turn("chest", y=-3 * k); shift("neck", x=.030 * k, z=.045 * k); turn("neck", y=-6 * k); shift("head", x=.050 * k, z=.045 * k); turn("head", y=18 * k)


def stand():
    """As in front of his cart: one front foot and the hind foot across from it ahead."""
    carry(); shift("hips", x=-.02, y=.008, z=-.012); turn("chest", z=2); turn("neck", z=2); turn("head", z=4, x=-2.5)
    for goal, x, y in (("hand goal.L", -.02, .010), ("hand goal.R", .15, -.018), ("foot goal.L", -.10, .022), ("foot goal.R", .08, -.010)): shift(goal, x=x, y=y)
    turn("ear.R", z=-14); turn("ear.L", x=-4); face(blink_left=.14, blink_right=.22, breath=.3, brow_left=.22, smile_left=.25)


def sit():
    """On his haunches, front legs straight, the way they sit for hours."""
    turn("hips", y=-30); shift("hips", x=.02, z=-.188); turn("belly", y=2); turn("chest", y=8)
    for k, s in ((".L", 1), (".R", -1)): shift("foot goal" + k, x=.20, y=s * .085); turn("foot goal" + k, z=s * 16); shift("hand goal" + k, x=-.055 - .02 * s, y=-s * .012)
    shift("neck", x=.020, z=.030); turn("neck", y=5); shift("head", x=.035, z=.030); turn("head", y=19, z=6, x=-3); turn("ear.R", z=-12); face(blink_left=.05, blink_right=.22, breath=.4, smile_left=.45, smile_right=.2)


def walk(t=.0):
    """One moment of a slow walk; t runs from 0 to 1 for a full round."""
    for name, off, far in (("hand goal.L", 0., .15), ("foot goal.R", .25, .15), ("hand goal.R", .5, .15), ("foot goal.L", .75, .15)):
        q = (t + off) % 1; g = q / .68; up = 0.
        if q < .68: x = far * (.5 - g)
        else: g = (q - .68) / .32; x = far * (-.5 + (1 - math.cos(math.pi * g)) / 2); up = math.sin(math.pi * g)
        shift(name, x=x, z=.048 * up); turn(name, y=22 * up * (1 if q < .84 else .2))
    w = 2 * math.pi * t; carry(); shift("hips", y=.013 * math.sin(w), z=.006 * math.sin(2 * w)); turn("hips", x=2.2 * math.sin(w), z=2.5 * math.cos(w)); turn("chest", z=-3 * math.cos(w), x=-1.5 * math.sin(w)); turn("neck", y=1.5 * math.sin(2 * w)); turn("head", y=-1.5 * math.sin(2 * w), z=1.5 * math.cos(w)); face(breath=.2)


def chew(t=.25, wide=1.):
    w = 2 * math.pi * t; turn("jaw", y=wide * (6 - 6 * math.cos(w)), z=wide * 4.5 * math.sin(w)); face(smile_left=.25 + .25 * math.sin(w), smile_right=.25 - .25 * math.sin(w), lip_up=.25 * (1 - math.cos(w)) / 2)


def yawn():
    """Sitting down, nose up, as on his picture."""
    sit(); turn("neck", y=-12); turn("head", y=-26); turn("jaw", y=27); shift("tongue", z=.010); turn("tongue", y=-24); face(blink=.96, lip_up=1., sniff=.7, brow=.6); turn("ear.L", z=20); turn("ear.R", z=-20)


ALL = dict(rest=lambda: None, stand=stand, sit=sit, walk=lambda: walk(.1), chew=lambda: (stand(), chew(.4)), yawn=yawn, blink=lambda: face(blink=1.), wide=lambda: (stand(), face(blink=0, wide=1.)), look=lambda: (stand(), turn("neck", z=18), turn("head", z=26, x=5), eyes(4, 10), face(wide=.45, blink=0)))


def pose(name): rest(); ALL[name]()


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import actor
    a = sys.argv[sys.argv.index("--") + 1:]; actor.studio(True); actor.metal(int(os.environ.get("SAMPLES", 48))); os.makedirs(a[0], exist_ok=True)
    eye = lambda: bones().matrix_world @ bones().pose.bones["eye.R"].tail; rest(); home = eye(); at, to, *more = actor.VIEWS["eye"]
    for q in a[1:]: name, view = q.split(":"); pose(name); by = eye() - home; actor.VIEWS["eye"] = (Vector(at) + by, Vector(to) + by, *more); actor.VIEWS["whole"] = ((2.8, -2.2, 1.0), (.02, 0, .62 if name == "yawn" else .57), 1.84 if name == "yawn" else 1.76, (1500, 1200)); actor.shoot(a[0], [view], float(os.environ.get("SCALE", .7)), f"{name}-")
