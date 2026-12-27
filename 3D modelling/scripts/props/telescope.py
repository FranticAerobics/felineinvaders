# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""A brass telescope on a wooden tripod, the first thing built with this folder. Every ring, screw and slat is a part of its own.

    Blender -b --factory-startup --python telescope.py -- <out.blend>

The measures were read off the concept picture (models/telescope/concept.png): PX turns a spot in that picture into a spot in space.
"""
import math, os, sys
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check, materials, parts

bpy.ops.wm.read_factory_settings(use_empty=True)
TILT = math.radians(13)                                                  # the picture looks down on it a little: the back foot stands higher in it
RIGHT, UP, NEAR = Vector((1, 0, 0)), Vector((0, math.sin(TILT), math.cos(TILT))), Vector((0, -math.cos(TILT), math.sin(TILT)))
PX = lambda x, y, near=0.: RIGHT * (x - 557) / 1000 + UP * (1270 - y) / 1000 + NEAR * near
brass, dull, dark = materials.brass(1.3, wear=.6, dirt=.75, hand=.6), materials.brass(1.3, wear=.8, dirt=.9, hand=.5, rough=.42), materials.iron(1.3, wear=.2, dirt=.8, rough=.6); wood = materials.wood(1.3, hand=.6); lens = materials.glass(1.3, (206, 218, 226), .015)
brass.name, dull.name, dark.name, wood.name, lens.name = "brass", "old brass", "black iron", "mahogany", "lens"

# ---- the tube: along the line from the eyepiece to the front glass, turned 24 degrees towards us
slope, yaw = math.atan2(308, 882), math.radians(24); ALONG = (RIGHT * math.cos(slope) + UP * math.sin(slope)) * math.cos(yaw) + NEAR * math.sin(yaw); long = math.hypot(308, 882) / 1000 / math.cos(yaw)
centre = Vector((0, 0, (1270 - 321) / 1000 / math.cos(TILT))); back = centre - ALONG * (long * (557 - 103) / 882 + .010) - NEAR.cross(ALONG).normalized() * .009; T = parts.facing(back, ALONG)
THIN = .94
def tube(name, a, b, r0, r1, mat=brass, **kw): r0, r1 = r0 * THIN, r1 * THIN; return parts.turned(name, [(0, a * long), (r0, a * long), (r1, b * long), (0, b * long)], mat, T, r=.004, hand=.0016, **kw)
def ring(name, a, wide, r, deep, mat=dull, seed=0): r = r * THIN; return parts.turned(name, [(r - deep, (a - wide / 2) * long), (r, (a - wide / 2) * long), (r, (a + wide / 2) * long), (r - deep, (a + wide / 2) * long)], mat, T, r=.005, hand=.0012, seed=seed)
tube("tube 1", .02, .20, .049, .054, seed=1); tube("tube 2", .14, .37, .067, .073, seed=2); tube("tube 3", .33, .68, .086, .092, seed=3); parts.turned("tube 4", [(0, .62 * long), (.0996, .62 * long), (.111, .95 * long), (.099, .95 * long), (.096, .80 * long), (0, .80 * long)], brass, T, r=.004, hand=.0016, seed=4)
parts.turned("eyepiece", [(0, .010), (.028, .010), (.036, -.012), (.060, -.012), (.066, .000), (.066, .014), (.056, .030), (.052, .052), (0, .052)], dull, T, r=.005, hand=.001); parts.turned("eye glass", [(0, .004), (.029, .004), (.029, .013), (0, .013)], lens, T, r=.002)
for k, (a, w, r) in enumerate(((.165, .030, .080), (.355, .034, .101), (.645, .036, .122)), 1):
    ring(f"ring {k}", a, w, r, .034, seed=k)
    for j, turn in enumerate((-14, 166)): side = Matrix.Rotation(math.radians(turn), 3, ALONG) @ NEAR.cross(ALONG).cross(ALONG).normalized() * -1; parts.screw(f"ring {k} screw {j + 1}", back + ALONG * a * long + side * (r * THIN - .001), side, .0085, dark)
parts.turned("front cap", [(.092, .90 * long), (.121, .90 * long), (.126, .915 * long), (.126, .990 * long), (.121, .998 * long), (.101, .998 * long), (.094, .970 * long)], dull, T, r=.006, hand=.0016, seed=9)
parts.turned("dark inside", [(0, .795 * long), (.098, .795 * long), (.098, .806 * long), (0, .806 * long)], dark, T, r=.001); parts.turned("front glass", [(0, .958 * long), (.099, .958 * long), *((.099 * math.sin(q), .958 * long + .004 + .026 * math.cos(q)) for q in (math.pi / 2 * (1 - k / 24) for k in range(1, 24))), (0, .958 * long + .030)], lens, T, r=0)

# ---- the joint it nods on: a saddle under the tube, a tongue between two cheeks, one bolt through all three
across = Vector((0, 0, 1)).cross(ALONG).normalized() * -1; below = ALONG.cross(across).normalized(); below = below if below.z < 0 else -below; flat = Vector((ALONG.x, ALONG.y, 0)).normalized(); knee = Vector((0, 0, .812)); S = Matrix.Translation(centre) @ Matrix((ALONG, across, -below)).transposed().to_4x4()
parts.block("saddle", (.160, .104, .022), dull, S @ Matrix.Translation((-.005, 0, -.089)), hand=.001); parts.rod("tongue", [centre + below * .096, knee - Vector((0, 0, .004))], .030, dull, thick=.013, square=1, up=across, hand=.0008)
for k, s in enumerate((1, -1), 1): parts.turned(f"cheek {k}", [(0, -.009), (.040, -.009), (.040, .009), (0, .009)], dull, parts.facing(knee + across * .024 * s, across), r=.004, hand=.0008, seed=k); parts.rod(f"fork {k}", [knee + across * .024 * s, Vector((0, 0, .752)) + across * .020 * s], .026, brass, thick=.0085, square=1, up=across)
parts.turned("bolt", [(0, -.046), (.012, -.046), (.012, .046), (0, .046)], brass, parts.facing(knee, across), r=.002)
for k, s in enumerate((1, -1), 1): parts.turned(f"washer {k}", [(0, .030), (.024, .030), (.022, .038), (0, .038)], brass, parts.facing(knee, across * s), r=.003); parts.screw(f"bolt head {k}", knee + across * .041 * s, across * s, .014, brass)

# ---- the post and the hub the legs hang on
parts.turned("post", [(0, .690), (.050, .690), (.047, .720), (.040, .745), (.043, .752), (.043, .766), (0, .766)], brass, r=.004, hand=.001); parts.turned("flange", [(0, .672), (.074, .672), (.080, .680), (.080, .694), (.070, .706), (0, .706)], dull, r=.004, hand=.001, seed=2); parts.turned("hub", [(0, .606), (.054, .606), (.066, .618), (.066, .676), (0, .676)], brass, r=.005, hand=.0012, seed=3)

# ---- three legs: two slats that become one, a shoe, a collar, and braces from collar to collar
collars = []
for k, a in enumerate((-30, 90, 210), 1):
    a = math.radians(a); out, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)); top, foot = out * .098 + Vector((0, 0, .680)), out * .328 + Vector((0, 0, .004)); D = foot - top; at = lambda t: top + D * t; face = D.cross(side).normalized(); L = parts.facing(top, D); turn = L.to_3x3().inverted(); s_, f_ = turn @ side, turn @ face; z = Vector((0, 0, D.length)); n = f"leg {k}"
    for j, s in enumerate((1, -1), 1): parts.rod(f"{n} slat {j}", [z * -.035 + s_ * .034 * s, z * .515 + s_ * .024 * s], .0125, wood, L, thick=.024, square=1, up=f_, hand=.0016, seed=k * 2 + j)
    parts.rod(f"{n} filler", [z * .345, z * .500], .0165, wood, L, thick=.0215, square=1, up=f_, hand=.0008, seed=k + 3); parts.rod(f"{n} lower", [z * .500, z * .965], (.037, .024), wood, L, thick=(.0245, .021), square=1, up=f_, hand=.0018, seed=k + 7); parts.rod(f"{n} shoe", [at(.915), at(1.0)], (.030, .028), dull, thick=(.0265, .025), square=1, up=face, hand=.001, seed=k)
    parts.rod(f"{n} hinge", [out * .040 + Vector((0, 0, .640)), at(.075)], .0340, brass, thick=.017, square=1, up=face, hand=.001, seed=k); c = at(.52); parts.rod(f"{n} collar", [at(.485), at(.555)], .0455, dull, thick=.034, square=1, up=face, hand=.0012, seed=k); collars.append((c, side, face, out))
    for j, s in enumerate((1, -1), 1): parts.screw(f"{n} pivot {j}", at(.045) + side * (.0455 * s), side * s, .015, brass)
    q = face if face.dot(out) > 0 else -face; parts.screw(f"{n} collar screw", c + q * .0335 + side * .020, q, .0085, dark); parts.screw(f"{n} hub screw", out * .0655 + Vector((0, 0, .626)), out, .0085, dark)
for j, (a, b) in enumerate(((0, 1), (1, 2)), 1):
    (p, *_), (q, *_) = collars[a], collars[b]; d = (q - p).normalized(); parts.rod(f"brace {j}", [p + d * .030 + Vector((0, 0, .022 * (a == 1))), q - d * .030 + Vector((0, 0, .022 * (b == 1)))], .0125, brass, thick=.0135, square=1, up=(0, 0, 1), hand=.001, seed=j)

# ---- the camera of the picture
c = bpy.data.cameras.new("concept"); o = bpy.data.objects.new("concept", c); s = bpy.context.scene; s.collection.objects.link(o); s.camera = o; c.lens = 200; mid = PX(557, 690); o.location = mid + NEAR * 9.2; o.rotation_euler = Matrix((RIGHT, UP, NEAR)).transposed().to_euler(); s.render.resolution_x, s.render.resolution_y = 1140, 1380; c.sensor_width = 36; s["close"] = [*(back + ALONG * long * .97), *(back + ALONG * long * .10)]      # the front glass and the eyepiece, always
bpy.context.view_layer.update(); good = check.tell([o for o in bpy.data.objects if o.type == "MESH"], 600000)
out = os.path.abspath(sys.argv[sys.argv.index("--") + 1]); os.makedirs(os.path.dirname(out), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=out); print("saved", out); sys.stdout.flush(); os._exit(0 if good else 1)
