# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""How Gravy stands, walks, sits, yawns, chews. Everything is in plain directions: x to his nose, y to his left, z up.

He has six figures, the way clay animators swap them: gravy.blend stands, gravy-walking.blend is that one in the middle of a step, gravy-sitting.blend sits and dozes off, gravy-yawning.blend yawns, gravy-lying.blend sleeps with his head on his feet, gravy-reaching.blend is up at a table. The words are the same on all of them. A pose that belongs to another one says so and leaves him as he is.
What a pose asks of the bones here is no more than clay would give without somebody sculpting it again: a figure is modelled in its pose, and then he turns his head a little, breathes, chews.

    Blender -b ../../models/gravy/gravy.blend --python poses.py -- <out folder> [stand:face walk:whole ...]
    Blender -b ../../models/gravy/gravy-sitting.blend --python poses.py -- <out folder> [sit:whole sit:face ...]
"""
import math, os, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

AXIS = {"x": Vector((1, 0, 0)), "y": Vector((0, 1, 0)), "z": Vector((0, 0, 1))}


def bones(): return bpy.data.objects["Gravy bones"]


def body(): return bones().get("body", "standing")      # which of his figures is open


def sits(): return body() in ("sitting", "yawning")
def yawns(): return body() == "yawning"           # modelled with his mouth wide open (yawning.py)


def mine(name, which):
    """Is this pose one for the body that is open?"""
    if body() == which: return True
    print(f"{name}: this one belongs to his {which} body, open {'gravy.blend' if which == 'standing' else f'gravy-{which}.blend'}", flush=True); return False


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
        for q in ([n] if n in s else [n + " left", n + " right"]):
            if q in s: s[q].value = v
            if q in s and q.startswith("blink"): from bodies import SUNK; b = bones().pose.bones.get("eye.L" if "left" in q else "eye.R"); b.location = (0, -SUNK * v, 0)      # a ball goes in as far as its lids do


def eyes(up=0, side=0):
    """Both eyes together: up, and to his left."""
    for k in (".L", ".R"): turn("eye" + k, y=-up, z=side)


def spark():
    """Puts the smudge of light on each eye where the lens sees it, low between the lids."""
    a = bones(); h = a.pose.bones["head"]; M = a.matrix_world @ h.matrix @ h.bone.matrix_local.inverted(); cam = bpy.context.scene.camera
    if not cam: return
    bpy.context.view_layer.update(); at = cam.matrix_world.translation; keys = bpy.data.objects["Gravy"].data.shape_keys.key_blocks; how = lambda k: keys[k].value if k in keys else 0.      # a sleepy eye shows only a slit of itself, and the shine has to stand in that
    for l in bpy.data.objects:
        if not l.name.startswith("Gravy glint") or "out" not in l: continue
        R = M.to_3x3(); e = M @ Vector(l["eye"]); out, up = (R @ Vector(l["out"])).normalized(), (R @ Vector(l["up"])).normalized(); see = (at - e).normalized(); side = out.cross(up); u = max(-.60, min(.60, see.dot(side))); name = l.name.split()[2]; wide, shut = how("wide " + name), how("blink " + name); low = -.33 - .10 * wide + .16 * shut; front = max(0., min(1., (.66 - see.dot(out)) / .42)); nose = 1 if Vector(l["out"]).cross(Vector(l["up"])).x > 0 else -1
        u += .13 * side.dot(cam.matrix_world.to_3x3() @ Vector((-1, 0, 0))); n = (out + (low - .06 * u * nose) * up + side * u).normalized(); l.matrix_world = Matrix.LocRotScale(e + n * (l["ball"] + .024 * max(.30 * front, shut ** 3)), n.to_track_quat("Z", "Y"), Vector((1, 1, 1)))      # low, against the lower lid, which cuts it off. The more one sees him from the front, and the more the eye is shut, the further it is lifted off the ball: so it fades and never gets small; but a little of it stays, or the eye is a hole from the front
    for m in bpy.data.materials: m.name.startswith("Gravy eye") and m.node_tree.update_tag()
    bpy.context.view_layer.update()


def stand():
    """Square on his four posts, as on his sheets. He was modelled like this, one front foot a little ahead: all that is left is the head, held a hair to one side."""
    if not mine("stand", "standing"): return
    nod(0, 4, -2)
    turn("ear.R", z=-14); turn("ear.L", x=-4); face(blink_left=0, blink_right=.06, wide=.22, breath=.3, brow_left=.22, smile_left=.25)


# where he turns: bone, its share of a nod, its share of a turn, and the point it turns about, seen from the root of the bone
NECK = dict(sitting=(("belly", .04, .10, 0, 0), ("chest", .10, .22, 0, 0), ("neck", .36, .34, .20, .02), ("head", .50, .34, .20, -.06)),
            standing=(("belly", .06, .16, .57, -.19), ("chest", .14, .24, .37, -.19), ("neck", .36, .30, -.10, .11), ("head", .44, .30, -.13, .06)),
            reaching=(("chest", .04, .06, .10, -.13), ("neck", .44, .46, .20, .02), ("head", .52, .48, .20, -.06)))      # his front feet hold on to the table: his chest stays where it is, or the skin in his armpits gives

NECK["walking"] = NECK["standing"]


def nod(up=0, side=0, lean=0):
    """Tips his head back (up) or turns it (side), in degrees. Everything from his bottom to his skull takes a share, so that throat and nape stay one long soft line and no strokes are pulled apart in one place. He turns about the middle of his neck, or his throat would fold and his nape be drawn out; on all fours his trunk tips about his shoulders, so that no front leg is pressed together. Up to about fifteen degrees the coat stays as it was cut; whoever needs more needs another figure."""
    for bone, tip, turned, x, z in NECK.get(body(), NECK["sitting"]):
        high = bone in ("neck", "head"); turn(bone, y=-tip * up, z=turned * side, x=turned / .6 * lean if high else 0); a, b = math.radians(-tip * up), math.radians(turned * side); k = 1 if up < 0 or not high else .6; x, z = k * x, k * z; r = .5 * x if high else 0
        shift(bone, x=x * (1 - math.cos(a)) - z * math.sin(a) + r * (1 - math.cos(b)), y=-r * math.sin(b), z=x * math.sin(a) + z * (1 - math.cos(a)))


def sit():
    """On his haunches, front legs straight, the way they sit for hours. He was modelled like this; what is left is a head held a little to one side."""
    if not mine("sit", "sitting"): return
    nod(-2, -7, -2.5); turn("ear.R", z=-10); face(blink_left=0, blink_right=.10, wide=.20, breath=.3, smile_left=.45, smile_right=.2)


def doze():
    """Asleep on the spot, head sunk, as far as his neck lets it."""
    if not mine("doze", "sitting"): return
    nod(-13, 4, -4); turn("ear.L", z=8, x=-5); turn("ear.R", z=-14, x=5); face(blink=1., breath=.7, smile_left=.4, smile_right=.3)


def walk(t=0.):
    """In the middle of a stride, as in the picture where he pulls his cart: the left front foot far in front, the right hind foot about to leave the ground. He was modelled like this, because bones alone carry him a third of that before his skin shows it. t: how much of a round he has gone on since that moment, or was before it, from -.06 to .04; the feet stay flat, his weight goes over them. A round needs a second figure with the other two legs in front, and the standing one in between."""
    if not mine("walk", "walking"): return
    t = max(-.06, min(.04, t)); swing = max(0, t) / .3
    for name in ("hand goal.R", "hand goal.L", "foot goal.L"): shift(name, x=-.39 * t)
    shift("foot goal.R", x=-.39 * min(t, 0) + .27 * swing, z=.018 * math.sin(math.pi * swing)); turn("foot goal.R", y=9 * math.sin(math.pi * swing))      # this one is through with its step
    shift("hips", y=-.006, z=-.004); turn("hips", x=1.2, z=-1.5); turn("chest", x=-2., z=.5); nod(3, 3, -2); turn("ear.R", z=-10); face(blink_left=0, blink_right=.08, wide=.20, breath=.25, brow_left=.2, smile_left=.25)      # his weight lies on the right front leg and the left hind one, and he looks where he goes


def chew(t=.25, wide=1.):
    """Round and round like a cow, with a small mouth: the lower lip goes down in the middle, to one side and up again. Only the middle half opens (face.bite), and nothing pulls at the corners: the lips lie on each other there."""
    w = 2 * math.pi * t; turn("jaw", y=wide * (6.5 - 6.5 * math.cos(w)), z=wide * 4 * math.sin(w)); face(smile_left=0, smile_right=0, lip_up=.12 * (1 - math.cos(w)))


def yawn(side=-9, lean=3):
    """Sitting, nose up, as on his picture: the whole head goes back and the throat is one clean line."""
    if yawns(): return nod(0, side, lean)                               # he was modelled like that; bones alone (below) are for the moments in between, while the mouth opens and closes
    if not mine("yawn", "sitting"): return
    turn("belly", y=-1.5); shift("neck", x=.012, z=.020); shift("head", x=.022, z=.016); nod(22, side, lean); turn("jaw", y=52); face(blink=1., lip_up=.25, sniff=.5, brow=.6, breath=1.); turn("ear.L", z=20); turn("ear.R", z=-20)


def lie():
    """Flat out, his head on his front legs. He was modelled like this; what is left is the breath and an ear."""
    if not mine("lie", "lying"): return
    turn("ear.R", z=-8); turn("ear.L", z=-42); face(blink=1., breath=.6, smile_left=.4, smile_right=.3)


def snore():
    """Fast asleep. His chin lies flat on the ground and his mouth stays shut, only the lips give a little with every breath."""
    if not mine("snore", "lying"): return
    lie(); lift(.4); turn("jaw", y=.8); face(breath=1., lip_up=.10, smile_left=.3, smile_right=.2)


def peek():
    """Something moved. One eye opens, an ear turns, his head comes up by a hair; the rest of him stays where it is. His cheek and his paw are one piece of clay: more than that and it pulls threads."""
    if not mine("peek", "lying"): return
    lie(); lift(1.2); turn("ear.R", z=16); face(blink_right=.12, blink_left=.72, brow_right=.5, breath=.3, sniff=.4); eyes(2, -6)


def lift(up):
    """He raises his head off the ground by so many degrees. The neck and the chest take a share, so that the nape stays one long soft line."""
    turn("chest", y=-.08 * up); turn("neck", y=-.42 * up); turn("head", y=-.50 * up)


def reach(t=0.):
    """Up on his hind legs, front feet on the edge of a table, to see and to smell what is on it. He was modelled like this; what is left is a head held a little to one side, the nose at work, and the breath. t runs from 0 to 1 for one slow sway: the hind feet never move, and neither do the front ones."""
    if not mine("reach", "reaching"): return
    w = 2 * math.pi * t; shift("hips", x=.002 * math.cos(w), y=.003 * math.sin(w)); turn("belly", x=.4 * math.sin(w)); turn("chest", y=.4 * math.cos(w)); nod(-6 + 1.5 * math.cos(w), -9, -3.5); turn("ear.L", z=8, x=-4); turn("ear.R", z=-12); eyes(-7, 3); face(blink_left=0, blink_right=0, wide=.35, sniff=.45 + .25 * math.sin(3 * w), brow_left=.35, breath=.25 - .25 * math.cos(w))


def still():
    """How he is when nothing else is going on."""
    dict(standing=stand, walking=walk, sitting=sit, lying=lie, reaching=reach, yawning=yawn)[body()]()


def look():
    """Over his left shoulder, one eye on you."""
    still()
    if body() == "lying": return peek()                                 # asleep on his feet he only opens an eye: his head stays where it lies
    nod(1, dict(standing=11, walking=11, reaching=15).get(body(), 22), 4)
    eyes(4, 10); face(wide=.45, blink=0)


ALL = dict(rest=lambda: None, stand=stand, sit=sit, walk=walk, chew=lambda: (still(), chew(.4, .6)), yawn=yawn, doze=doze, lie=lie, snore=snore, peek=peek, reach=reach, still=still, blink=lambda: (still(), face(blink=1.)), wide=lambda: (still(), face(blink=0, wide=1.)), look=look)


def pose(name): rest(); ALL[name]()


WHOLE = dict(standing=((.02, 0, .57), 1.76), walking=((-.02, 0, .53), 1.76), sitting=((.02, 0, .57), 1.76), yawn=((.03, 0, .575), 1.92), yawning=((.03, 0, .575), 1.92), lying=((-.10, 0, .30), 1.90), reaching=((.17, 0, .705), 2.52))      # where the lens looks and how wide it sees, when all of him is in the picture

LYING = dict(asleep=((1.36, -3.63, .70), (.02, 0, .28), 1.75, (1500, 700)), face=((2.7, -1.9, .72), (.52, -.03, .21), .84, (1200, 960)), near=((3.4, -.9, .60), (.62, -.04, .17), .66, (1200, 960)), rear=((-3.2, -1.5, 1.1), (-.05, 0, .26), 1.50, (1400, 1000)), otherside=((2.4, 2.8, 1.0), (0, 0, .25), 1.80, (1500, 1050)),
             feet=((1.2, -3, .75), (.30, -.18, .10), .74, (1300, 840)), hind=((-.2, -3.2, .75), (-.42, -.2, .16), .80, (1300, 900)), back=((-.4, -2.4, 1.9), (-.12, -.05, .50), .62, (1300, 1000)))      # the one that sleeps lies low, and his face looks another way

YAWNING = dict(face=((2.75, -2.45, .98), (.36, 0, .845), .88, (1200, 1000)), near=((3.4, 0, .80), (.42, 0, .84), .74, (1000, 1100)), profile=((.38, -3.6, .95), (.35, 0, .845), .90, (1200, 1000)))      # his head is further back, and there is more of it to see


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import actor
    a = sys.argv[sys.argv.index("--") + 1:]; actor.studio(True); actor.metal(int(os.environ.get("SAMPLES", 48))); os.makedirs(a[0], exist_ok=True)
    q = bones().get("set"); set_ = Matrix([q[k:k + 4] for k in (0, 4, 8, 12)]) if q else Matrix(); up = set_ @ Vector((.5, 0, .9)) - Vector((.5, 0, .9)); eye = lambda: bones().matrix_world @ bones().pose.bones["eye.R"].tail; rest(); home = eye() - up; V = dict(actor.VIEWS)
    if body() == "lying": V.update(LYING); actor.VIEWS.update(LYING)
    if body() == "reaching": import stage; stage.leaning(); V["side"] = actor.VIEWS["side"] = ((.22, -4, .85), (.22, 0, .71), 2.44, (1500, 1200))              # his front feet have to stand on something
    if yawns(): import yawning; V.update(YAWNING, **{k: (*(Vector(yawning.skull(np.array(p))) for p in V[k][:2]), *V[k][2:]) for k in ("mouth", "into")})      # his head was modelled tipped back
    for q in a[1:]:                                                     # the lens goes where his head was set; close up it goes where his eye went; the two that look into his mouth hang on the head
        name, view = q.split(":"); pose(name); by = eye() - home; actor.VIEWS.update({k: (Vector(V[k][0]) + up, Vector(V[k][1]) + up, *V[k][2:]) for k in ("face", "near", "nose", "profile") if body() != "lying"}); h = bones().pose.bones["head"]; M = h.matrix @ h.bone.matrix_local.inverted() @ set_
        actor.VIEWS.update({k: (M @ Vector(V[k][0]), M @ Vector(V[k][1]), *V[k][2:]) for k in ("mouth", "into")}, eye=(Vector(V["eye"][0]) + by, Vector(V["eye"][1]) + by, *V["eye"][2:]), whole=((2.05, -3.0, 1.05) if body() == "reaching" else (2.8, -2.2, 1.0), *WHOLE.get(name, WHOLE[body()]), (1500, 1200))); actor.shoot(a[0], [view], float(os.environ.get("SCALE", .7)), f"{name}-")
