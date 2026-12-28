# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Finished frames with Gravy in the lead: a set, a lens, light, and something to do. Everything on the sets is clay too, made here, nothing is downloaded.

    Blender -b ../../models/gravy/gravy.blend --python stage.py -- <out folder> [bar] [share of the full size, 1] [samples, 256]
    Blender -b ../../models/gravy/gravy-sitting.blend --python stage.py -- <out folder> [market evening] ...
    The same with gravy-walking.blend for the street, gravy-reaching.blend for the kitchen and gravy-lying.blend for the rug.
"""
import math, os, sys
import bpy, bmesh, numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import actor, poses

lin = lambda c: tuple((q / 255) ** 2.2 for q in c)
at_ = lambda x=0, y=0, z=0, turn=0, tip=0, roll=0: Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(tip), 4, "Y") @ Matrix.Rotation(math.radians(roll), 4, "X")


# ---- clay, and things pressed out of it ----

def clay(name, colour, rough=.60, glaze=0., rough_hand=1., own=False):
    """Modelling clay in any colour (0 to 255), with the grain of it and the dents of fingers. glaze: how shiny. own: the colour comes with the mesh."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links.new; b = N["Principled BSDF"]; co = N.new("ShaderNodeNewGeometry").outputs["Position"] if own else N.new("ShaderNodeTexCoord").outputs["Object"]
    def cloud(scale, detail=2.): n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail; L(co, n.inputs["Vector"]); return n.outputs[0]
    def maths(op, x, y): n = N.new("ShaderNodeMath"); n.operation = op; [L(q, n.inputs[i]) if hasattr(q, "node") else setattr(n.inputs[i], "default_value", q) for i, q in enumerate((x, y))]; return n.outputs[0]
    lump, dent, grain = cloud(16), cloud(70, 3), cloud(520, 3); high = maths("ADD", maths("MULTIPLY", grain, .14), maths("ADD", maths("MULTIPLY", dent, .75), maths("MULTIPLY", lump, 1.6))); bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = .75 * rough_hand; bump.inputs["Distance"].default_value = .0024; L(high, bump.inputs["Height"]); L(bump.outputs[0], b.inputs["Normal"])
    hue = N.new("ShaderNodeMix"); hue.data_type = "RGBA"; hue.blend_type = "MULTIPLY"; hue.inputs["Factor"].default_value = 1; shade = N.new("ShaderNodeMapRange"); shade.inputs["From Min"].default_value = .3; shade.inputs["From Max"].default_value = .7; shade.inputs["To Min"].default_value = .84; shade.inputs["To Max"].default_value = 1.12; L(maths("ADD", maths("MULTIPLY", lump, .6), maths("MULTIPLY", dent, .4)), shade.inputs[0]); L(shade.outputs[0], hue.inputs[7])
    if own: a = N.new("ShaderNodeAttribute"); a.attribute_name = "tint"; L(a.outputs["Color"], hue.inputs[6])
    else: hue.inputs[6].default_value = (*lin(colour), 1)
    L(hue.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = .35; b.inputs["Subsurface Weight"].default_value = .08; b.inputs["Subsurface Radius"].default_value = (.012, .006, .004); b.inputs["Subsurface Scale"].default_value = 1.; b.inputs["Coat Weight"].default_value = glaze; b.inputs["Coat Roughness"].default_value = .12; return m


def shine(name, colour, power):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*lin(colour), 1); b.inputs["Emission Color"].default_value = (*lin(colour), 1); b.inputs["Emission Strength"].default_value = power; return m


def raw(name, v, f, mat, M=Matrix(), smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.matrix_world = M
    if smooth: me.shade_smooth()
    return o


def handmade(o, fine, wobble, size=.12, round_=1):
    """Whatever it was, now somebody made it by hand: no sharp edge, no straight line."""
    m = o.modifiers.new("one lump", "REMESH"); m.mode = "VOXEL"; m.voxel_size = fine; m.use_smooth_shade = True; m = o.modifiers.new("thumbed", "SMOOTH"); m.factor = .5; m.iterations = 5 * round_
    for k, (s, w) in enumerate(((size, wobble), (size * .28, wobble * .35))): t = bpy.data.textures.new("hand", "CLOUDS"); t.noise_scale = s; t.noise_depth = 1; m = o.modifiers.new("hand", "DISPLACE"); m.texture = t; m.texture_coords = "GLOBAL"; m.strength = w * 2; m.mid_level = .5
    return o


def slab(size, mat, M=Matrix(), fine=None, wobble=.004, round_=2):
    """A board, a wall, a plank."""
    x, y, z = (q / 2 for q in size); v = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]; o = raw("slab", v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, M); return handmade(o, fine or max(min(size) / 7, max(size) / 260), wobble, round_=round_)


def pushed(p, dents):
    """Where a thumb went in: (x, y, z), how wide, how deep. The clay goes inwards there and swells a little round it."""
    p = np.array(p, float); mid = np.array([0, 0, p[..., 2].mean() if p.ndim > 1 else .070]); move = np.zeros_like(p)
    for at, wide, deep in dents: d = np.linalg.norm(p - np.array(at), axis=-1, keepdims=True) / wide; move += (np.array(at) - mid) / np.linalg.norm(np.array(at) - mid) * deep * (.38 * np.exp(-((d - 1.35) / .45) ** 2) - np.exp(-d ** 4 * .8))
    return p + move


def turned(profile, mat, M=Matrix(), wobble=.002, seams=72, squash=1., dents=()):
    """Made on a wheel: (radius, height) from the bottom to the top."""
    p = np.array(profile, float); t = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; q = np.linspace(0, t[-1], max(24, int(len(p) * 8))); p = np.stack([np.interp(q, t, p[:, k]) for k in (0, 1)], 1)
    for _ in range(4): p[1:-1] = .5 * p[1:-1] + .25 * (p[2:] + p[:-2])
    a = np.arange(seams) * 2 * math.pi / seams; v = [(max(r, 1e-4) * math.cos(u), squash * max(r, 1e-4) * math.sin(u), z) for r, z in p for u in a]; n = len(p); f = [(j * seams + i, j * seams + (i + 1) % seams, (j + 1) * seams + (i + 1) % seams, (j + 1) * seams + i) for j in range(n - 1) for i in range(seams)] + [tuple(range(seams))[::-1], tuple((n - 1) * seams + i for i in range(seams))]
    v = pushed(v, dents).tolist() if len(dents) else v; o = raw("turned", v, f, mat, M); t = bpy.data.textures.new("hand", "CLOUDS"); t.noise_scale = .05; m = o.modifiers.new("hand", "DISPLACE"); m.texture = t; m.texture_coords = "GLOBAL"; m.strength = 2 * wobble; m.mid_level = .5; return o


def roll(pts, r, mat, M=Matrix(), wobble=.10, seed=0, sides=20):
    """A sausage of clay along a line, never quite even."""
    p = np.array(pts, float); g = np.random.default_rng(seed); n = len(p); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); s = np.zeros_like(p); q = np.cross(d[0], (1., 0, 0) if abs(d[0, 2]) > .9 else (0, 0, 1.))
    for i in range(n): q = q - (q @ d[i]) * d[i]; q = q / np.linalg.norm(q); s[i] = q                    # carried along, so that it never twists
    u = np.cross(s, d); w = np.interp(np.arange(n), np.linspace(0, n - 1, max(3, n // 5)), g.normal(1, wobble, max(3, n // 5))) * r * np.sqrt(np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / 1.5, .05, 1))
    a = np.arange(sides) * 2 * math.pi / sides; v = (p[:, None] + w[:, None, None] * (s[:, None] * np.cos(a)[None, :, None] + u[:, None] * np.sin(a)[None, :, None])).reshape(-1, 3); f = [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i) for j in range(n - 1) for i in range(sides)] + [tuple(range(sides))[::-1], tuple((n - 1) * sides + i for i in range(sides))]; return raw("roll", v.tolist(), f, mat, M)


def sheet(name, f, mat, M=Matrix(), rings=26, round_=140, thick=.002):
    """A round slice: f(angle, 0 to 1 outwards) gives x, y, z."""
    vs = [f(0., 0.)]; vs += [f(2 * math.pi * i / round_, (j + 1) / rings) for j in range(rings) for i in range(round_)]; fs = [(0, 1 + i, 1 + (i + 1) % round_) for i in range(round_)]; fs += [(1 + j * round_ + i, 1 + (j + 1) * round_ + i, 1 + (j + 1) * round_ + (i + 1) % round_, 1 + j * round_ + (i + 1) % round_) for j in range(rings - 1) for i in range(round_)]
    o = raw(name, vs, fs, mat, M); m = o.modifiers.new("thick", "SOLIDIFY"); m.thickness = thick; m.offset = 0; m = o.modifiers.new("edge", "BEVEL"); m.width = thick * .42; m.segments = 3; m.limit_method = "ANGLE"; m = o.modifiers.new("soft", "SUBSURF"); m.levels = m.render_levels = 1; return o


def plate(M):
    """Rolled out and pressed up at the edge, with a rim that wanders."""
    rim = [((.120 * math.cos(a), .120 * math.sin(a), .010), w, d) for a, w, d in ((-1.1, .026, .0040), (.4, .030, .0034), (2.2, .028, .0044), (-2.6, .024, .0034))]; return turned([(0, 0), (.120, 0), (.128, .006), (.126, .016), (.112, .018), (.106, .012), (0, .012)], clay("plate", (232, 226, 208), .46, .22, 1.7), M @ Matrix.Diagonal((1.02, .975, 1, 1)), .0036, 120, dents=rim)


def burger(at, size=1.3, turn=0):
    """All of it clay, pressed together by hand, and it still has to make him hungry: the lid sits askew and is not round, the seeds went in at different depths, the cheese was cut without a ruler."""
    M = at_(*at, turn) @ Matrix.Scale(size, 4); R = .050; r = np.random.default_rng(6); crust = clay("bun", (197, 116, 52), .66, .02, 2.2); lid = M @ Matrix.Translation((.0018, -.0012, -.0008)) @ Matrix.Rotation(math.radians(4.5), 4, "X") @ Matrix.Rotation(math.radians(-3.5), 4, "Y") @ Matrix.Diagonal((1.045, .965, .97, 1)); inside = clay("crumb", (240, 205, 142))
    turned([(0, 0), (.040, 0), (.049, .003), (.0535, .010), (.053, .018), (.049, .0225), (.046, .0235)], crust, M, .0008); turned([(0, .0205), (.040, .0208), (.0475, .0225), (.046, .0245), (0, .0248)], inside, M, .0005)
    dome = [(0, .0565), (.045, .0565), (.0535, .0585), (.0570, .0650), (.0555, .0755), (.0480, .0880), (.0350, .0985), (.0180, .1040), (0, .1055)]; thumbs = [((.057 * math.cos(a) * math.cos(h), .057 * math.sin(a) * math.cos(h), .062 + .046 * math.sin(h)), w, d) for a, h, w, d in ((-2.2, .55, .0130, .0050), (-.9, .30, .0115, .0044), (1.9, .60, .0135, .0048), (.5, .85, .0120, .0034), (-1.5, .95, .0110, .0030), (2.9, .22, .0120, .0042))]; turned(dome, crust, lid, .0032, 144, dents=thumbs); top = np.array(dome[3:]); seed = clay("sesame", (247, 226, 176), .5, .1)
    for i in range(44):                                                 # each seed is a small drop of clay, pushed on by hand
        a, h = i * 2.39996 + r.normal(0, .22), .10 + .88 * math.sqrt((i + .5) / 44); s = (1 - h) * (len(top) - 1); k = min(int(s), len(top) - 2); w = s - k; q = top[k] * (1 - w) + top[k + 1] * w; e = top[k + 1] - top[k]; n = np.array([e[1], -e[0]]); n /= np.linalg.norm(n); out = Vector((n[0] * math.cos(a), n[0] * math.sin(a), n[1])); spin = out.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(r.uniform(0, 6.3), 4, "Z")
        if min(np.linalg.norm(np.array((q[0] * math.cos(a), q[0] * math.sin(a), q[1])) - at) / w for at, w, _ in thumbs) < .85: continue      # where a thumb went in no seed is left
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1); o = bpy.context.object; o.data.shade_smooth(); o.data.materials.append(seed); o.matrix_world = lid @ Matrix.Translation(pushed((q[0] * math.cos(a), q[0] * math.sin(a), q[1]), thumbs)) @ Matrix.Translation(out * r.uniform(-.0007, .0010)) @ spin @ Matrix.Diagonal((.0036 * r.uniform(.75, 1.2), .0022 * r.uniform(.8, 1.2), .0014, 1))
    waves = [(k, r.uniform(0, 6.3), r.uniform(.4, 1)) for k in (2, 3, 5, 8, 13, 19)]; edge = lambda a, g=1.: sum(w * math.sin(k * a + p) for k, p, w in waves) / 6 * g
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=160, v_segments=60, radius=1)
    for q in bm.verts: a = math.atan2(q.co.y, q.co.x); h = math.hypot(q.co.x, q.co.y); q.co = Vector((q.co.x, q.co.y, 0)).normalized() * (min(1, h * 1.02) ** .55 * (R * 1.12) * (1 + .035 * edge(a))) + Vector((0, 0, .0355 + math.copysign(abs(q.co.z) ** .6, q.co.z) * .0092))
    me = bpy.data.meshes.new("patty"); bm.to_mesh(me); bm.free(); me.shade_smooth(); o = bpy.data.objects.new("patty", me); bpy.context.scene.collection.objects.link(o); me.materials.append(clay("patty", (104, 58, 38), .62, .10)); o.matrix_world = M; m = o.modifiers.new("fine", "SUBSURF"); m.levels = m.render_levels = 2
    for s, w in ((.0075, .0060), (.0030, .0016)): t = bpy.data.textures.new("crumbs", "VORONOI" if s > .005 else "CLOUDS"); t.noise_scale = s; m = o.modifiers.new("crumbs", "DISPLACE"); m.texture = t; m.strength = w; m.mid_level = .5; m.texture_coords = "LOCAL"
    def slab_(a, t): q = R * (1.19 + .050 * edge(1.7 * math.sin(a) + a) + .035 * math.sin(a + 1)) / max(abs(math.cos(a)), abs(math.sin(a))) ** (.86 + .08 * math.sin(2 * a + .6)); h = q * t; drop = max(0, h - R * 1.13); return (math.cos(a) * (h - .72 * drop), math.sin(a) * (h - .72 * drop), .0452 - 1.15 * drop + .0011 * t * math.sin(a * 5 + 1) + .0007 * math.sin(a * 11) * t)
    sheet("cheese", slab_, clay("cheese", (246, 180, 44), .54, .08, 1.9), M @ Matrix.Rotation(.5, 4, "Z"), thick=.0030); leaf = clay("lettuce", (112, 166, 54), .56, .06, 1.6)
    for turn_, base in ((0, .0245), (2.1, .0266)): sheet("lettuce", lambda a, t: ((R * (1.32 + .16 * edge(a + turn_, 1.4)) * t) * math.cos(a), (R * (1.32 + .16 * edge(a + turn_, 1.4)) * t) * math.sin(a), base + (t ** 6) * (.0066 * math.sin(9 * a + turn_ + 2 * edge(a)) + .0030 * math.sin(17 * a + 3 * turn_)) - .0010 * t ** 3), leaf, M, thick=.0019)
    red = clay("tomato", (200, 52, 36), .50, .14, 1.7)
    for x, y in ((.019, .013), (-.020, .011), (.002, -.023)): sheet("tomato", lambda a, t: (x + .031 * t * math.cos(a) * (1 + .09 * edge(a + x * 90)), y + .031 * t * math.sin(a) * (1 + .07 * edge(2 - a)), .0522 + .0009 * t * math.sin(2 * a + 200 * y)), red, M, rings=8, thick=.0060)


# ---- pieces of a street ----

def cobbles(size, cell, deep, colours, seed=1, points=1500, puddles=0.):
    """Round stones pressed into a bed one by one. Their tops are the floor. puddles: how much rain has stayed."""
    ax = np.linspace(-size / 2, size / 2, points); X, Y = np.meshgrid(ax, ax, indexing="ij"); r = np.random.default_rng(seed); k = int(size / cell) + 6; jit = r.uniform(-.24, .24, (k, k, 2)); hue = r.integers(0, len(colours), (k, k)); tone = r.normal(1, .09, (k, k)); low = r.uniform(0, .30, (k, k)) * deep
    u, v = X / cell + k / 2, Y / cell + k / 2; i0, j0 = np.floor(u).astype(int), np.floor(v).astype(int); near = np.full(X.shape, 9.); second = near.copy(); who = np.zeros((*X.shape, 2), int)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1): i, j = np.clip(i0 + di, 0, k - 1), np.clip(j0 + dj, 0, k - 1); off = .5 * (j % 2) - .25; d = np.hypot(u - (i + .5 + off * .8 + jit[i, j, 0]), v - (j + .5 + jit[i, j, 1])); new = d < near; second = np.where(new, near, np.minimum(second, d)); near = np.where(new, d, near); who = np.where(new[..., None], np.stack([i, j], -1), who)
    i, j = who[..., 0], who[..., 1]; e = second - near; rise = np.clip(e / .34, 0, 1); rise = np.sqrt(np.clip(1 - (1 - rise) ** 2, 0, 1)); Z = -deep + (deep - low[i, j]) * rise; C = np.array([lin(c) for c in colours])[hue[i, j]] * tone[i, j][..., None]; bed = np.array(lin((74, 60, 50))); C = bed + (C - bed) * np.clip(rise * 1.6 - .25, 0, 1)[..., None]
    if puddles: g = r.standard_normal((24, 24)); q = np.linspace(0, 1, 24); s = np.linspace(0, 1, points); big = np.stack([np.interp(s, q, row) for row in g]); big = np.stack([np.interp(s, q, big[:, c]) for c in range(points)], 1); far = np.clip(np.hypot(X, Y * 1.2) - .85, 0, 1); Z = Z - deep * 1.0 * np.clip(big * .9 - .2, 0, 1) * far
    n = points; w = np.arange(n * n, dtype=np.int32).reshape(n, n); f = np.stack([w[:-1, :-1], w[1:, :-1], w[1:, 1:], w[:-1, 1:]], -1).reshape(-1, 4); me = bpy.data.meshes.new("cobbles"); me.vertices.add(n * n); me.vertices.foreach_set("co", np.stack([X, Y, Z], -1).astype(np.float32).ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4)); me.update(); me.shade_smooth(); me.color_attributes.new("tint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[C.reshape(-1, 3), np.ones(n * n)].astype(np.float32).ravel()); me.materials.append(clay("stones", None, .62 - .30 * bool(puddles), .35 * bool(puddles), 1., own=True)); o = bpy.data.objects.new("cobbles", me); bpy.context.scene.collection.objects.link(o)
    if puddles:
        m = bpy.data.materials.new("rain"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.020, .022, .030, 1); b.inputs["Roughness"].default_value = .045; b.inputs["Specular IOR Level"].default_value = .8; raw("rain", [(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [(0, 1, 2, 3)], m, at_(z=-deep * (1.02 - .55 * puddles)), False)


def house(M, wide, high, wall, roof, lit=(), seed=0, trim=(236, 218, 186)):
    """A crooked little house, front to x. lit: which windows have somebody at home."""
    r = np.random.default_rng(seed); W = clay(f"wall {wall}", wall); T = clay(f"trim {trim}", trim); slab((.6, wide, high), W, M @ at_(-.3, 0, high / 2, 0, 0, r.uniform(-1.2, 1.2)), .022, .010); e = .10; h = wide * .62; v = [(-.68, -wide / 2 - e, 0), (-.68, wide / 2 + e, 0), (-.68, 0, h), (.08, -wide / 2 - e, 0), (.08, wide / 2 + e, 0), (.08, 0, h)]; handmade(raw("roof", v, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], clay(f"roof {roof}", roof), M @ at_(0, 0, high - .02)), .024, .012, round_=2)
    slab((.05, .23 * wide, .46), clay("door", (96, 58, 44)), M @ at_(.012, -.26 * wide, .23), None, .003); slab((.07, .29 * wide, .05), T, M @ at_(.015, -.26 * wide, .485), None, .003); k = 0
    for z in np.arange(.40, high - .15, .52):
        for y in (-.26, .24):
            if z < .5 and y < 0: k += 1; continue
            on = k in lit; k += 1; w, t = .25 * wide, .30; slab((.05, w + .07, t + .07), T, M @ at_(.004, y * wide, z + .06, 0, 0, r.uniform(-2.5, 2.5)), None, .003); slab((.05, w, t), shine("home", (255, 148, 44), 1.3) if on else clay("dark window", (58, 62, 74), .35, .5), M @ at_(.016, y * wide, z + .06), None, .002); roll([(.044, y * wide, z + .06 - t / 2 + q * t / 9) for q in range(10)], .010, T, M); roll([(.044, y * wide - w / 2 + q * w / 9, z + .06) for q in range(10)], .010, T, M)


def window(M, wide, high, trim, colour=(255, 170, 84), power=.75):
    """One window with somebody at home, front to x."""
    slab((.07, wide + .13, high + .13), trim, M, .016, .005); slab((.05, wide, high), shine("evening light", colour, power), M @ at_(.022), None, .002); slab((.14, wide + .24, .05), trim, M @ at_(.05, 0, -high / 2 - .075), None, .004)
    for a in (-1, 0, 1): roll([(.055, a * wide / 2, -high / 2 + q * high / 14) for q in range(15)], .021, trim, M, .05, a + 2); roll([(.055, -wide / 2 + q * wide / 14, a * high / 2) for q in range(15)], .021, trim, M, .05, a + 5)


def crate(M, long=.52, deep=.36, high=.30, colour=(186, 132, 82), seed=0):
    """Six boards on every side, four posts, and a nail in every end."""
    r = np.random.default_rng(seed); board = lambda: clay(f"board {(q := int(r.integers(0, 4)))}", tuple(int(c * (.90 + .07 * q)) for c in colour)); nail = clay("nail", (92, 88, 88), .4, .3); h = high / 3 - .010
    for i in range(3):
        z = (i + .5) * high / 3
        for s in (1, -1): slab((long, .022, h), board(), M @ at_(0, s * deep / 2, z, r.uniform(-.8, .8), r.uniform(-.8, .8)), .006, .0022); slab((.022, deep - .02, h), board(), M @ at_(s * (long / 2 - .012), 0, z, r.uniform(-.8, .8), 0, r.uniform(-.8, .8)), .006, .0022)
        for a in (1, -1):
            for b in (1, -1): turned([(0, 0), (.0075, 0), (.0070, .003), (0, .0045)], nail, M @ at_(a * (long / 2 - .035), b * (deep / 2 + .012), z) @ Matrix.Rotation(-b * math.pi / 2, 4, "X"), .0003, 24)
    for a in (1, -1):
        for b in (1, -1): slab((.040, .040, high + .012), board(), M @ at_(a * (long / 2 - .038), b * (deep / 2 - .028), high / 2 + .006), .007, .002)
    slab((long - .03, deep - .03, .020), board(), M @ at_(0, 0, .012), .008, .002)


def leaning(edge=.655, high=.865):
    """What he leans on when nothing else is in the picture: two crates, and a board on top for his front feet."""
    crate(at_(edge + .215, .02, 0, 88), .66, .36, high / 2 - .020, (132, 92, 62), seed=4); crate(at_(edge + .235, -.01, high / 2 - .004, 93), .62, .36, high / 2 - .032, (146, 102, 68), seed=9); slab((.27, .54, high - .06), clay("in the crates", (58, 44, 34)), at_(edge + .22, .01, high / 2 - .01, .5), .012, .003); slab((.42, .72, .030), clay("lid", (158, 114, 78)), at_(edge + .21, .01, high - .015, .8), .008, .003)


def basket(M, r0=.150, high=.20):
    """Rolled up from long sausages of clay, the oldest way there is."""
    for i in range(9): a = np.linspace(0, 2 * math.pi, 90); r = r0 * (.80 + .24 * (i / 8) ** .8); z = .012 + high * i / 9; raw_ = np.stack([r * np.cos(a + i), r * np.sin(a + i), z + .0022 * np.sin(5 * a + i)], 1); roll(raw_, .0138, clay(f"wicker {i % 3}", ((190, 134, 76), (176, 118, 64), (204, 150, 92))[i % 3]), M, .05, i)
    turned([(0, .004), (r0 * .8, .004), (r0 * .8, .020), (0, .020)], clay("wicker 0", (190, 134, 76)), M); a = np.linspace(0, math.pi, 40)
    for k in (-1, 1): roll(np.stack([.03 * np.sin(a) * k * .3 + k * .006 * np.sin(8 * a), r0 * 1.02 * np.cos(a), high * .9 + .17 * np.sin(a)], 1), .0100, clay("wicker 1", (176, 118, 64)), M, .05, 20 + k)


def apple(M, seed=0, colour=(196, 48, 36)):
    r = np.random.default_rng(seed); s = r.uniform(.92, 1.10); turned([(0, .008), (.010, .003), (.022, .001), (.034, .012), (.0405, .032), (.039, .050), (.029, .062), (.014, .0645), (.005, .058), (0, .053)], clay(f"apple {colour}", colour, .46, .35), M @ Matrix.Scale(s, 4), .0024, 48, r.uniform(.94, 1.04)); roll([(0, 0, .052), (.001, .001, .062), (.004, .001, .070), (.008, .002, .077)], .0030, clay("stalk", (92, 62, 40)), M @ Matrix.Scale(s, 4))


def snail(M):
    """Somebody who is slower than he is."""
    skin_ = clay("snail", (206, 172, 128), .42, .35); shell = clay("snail shell", (188, 92, 52), .45, .35); roll([(-.052 + .0085 * i, .0015 * math.sin(i), .0085 + (.0 if i < 9 else .0042 * (i - 8) ** 1.35)) for i in range(14)], .0105, skin_, M, .06, 3)
    for s in (1, -1): roll([(.056 + .0022 * i, s * (.003 + .0016 * i), .042 + .0052 * i) for i in range(6)], .0023, skin_, M); turned([(0, 0), (.0034, .002), (.0036, .005), (0, .0076)], clay("snail eye", (40, 32, 30), .3, .6), M @ at_(.068, s * .0112, .067), 0, 20)
    a = np.linspace(0, 5.6 * math.pi, 120); r = .0285 * (1 - a / a[-1]) ** .8 + .001; [roll(np.stack([-.012 - r * np.cos(a), s * (.004 + .011 * (a / a[-1])), .041 + r * np.sin(a)], 1), .0112, shell, M, .05, 5) for s in (1, -1)]


def carrot(M, seed=0): r = np.random.default_rng(seed); turned([(0, 0), (.004, .001), (.010, .030), (.017, .075), (.022, .115), (.020, .130), (.008, .134), (0, .133)], clay("carrot", (232, 124, 40), .52, .15), M, .0022, 40); [roll([(0, 0, .130), (.006 * math.cos(q), .006 * math.sin(q), .150), (.018 * math.cos(q), .018 * math.sin(q), .172), (.034 * math.cos(q + .4), .034 * math.sin(q + .4), .188)], .0052, clay("lettuce", (116, 172, 52), .52, .12), M) for q in r.uniform(0, 6.3, 5)]


BOTTLES = ([(0, 0), (.040, 0), (.043, .010), (.043, .130), (.036, .160), (.016, .185), (.014, .240), (.018, .244), (.018, .254), (0, .256)], [(0, 0), (.052, 0), (.056, .012), (.056, .095), (.046, .125), (.018, .142), (.016, .175), (.021, .180), (.021, .192), (0, .194)], [(0, 0), (.034, 0), (.037, .012), (.034, .200), (.018, .235), (.013, .300), (.017, .305), (.017, .314), (0, .316)], [(0, 0), (.040, 0), (.044, .010), (.040, .060), (.044, .112), (.046, .116), (.040, .116), (.036, .060), (0, .030)])


def shelves(M, wide=4.4):
    """The wall behind the bar: boards, and on them everything a pub needs."""
    r = np.random.default_rng(4); slab((.08, wide, 3.2), clay("pub wall", (52, 78, 70)), M @ at_(-.24, 0, 1.4), .03, .012); wood = clay("pub wood", (122, 76, 48)); hues = ((58, 116, 78), (190, 104, 40), (48, 118, 126), (228, 196, 140), (150, 52, 40), (206, 156, 52), (84, 62, 92))
    for z in (.42, .88, 1.34, 1.80):
        slab((.28, wide, .040), wood, M @ at_(0, 0, z), .014, .005); y = -wide / 2 + .1
        while y < wide / 2 - .1: s = r.uniform(.95, 1.25); hue = hues[r.integers(0, len(hues))]; hue = hues[0 if -.25 < y < -.12 else 6] if z == .88 and -.40 < y < 0 else hue; turned(BOTTLES[r.choice(4, p=(.34, .26, .24, .16))], clay(f"glaze {hue}", hue, .32, .7), M @ at_(r.uniform(-.05, .05), y, z + .020, 0, r.uniform(-2, 2), r.uniform(-2, 2)) @ Matrix.Scale(s, 4), .002, 40); y += r.uniform(.105, .19)      # behind his head only dark ones: pale bottles stood up from it like horns


def lantern(M, size=1., power=26., light=0., string=.8, colour=(255, 176, 84)):
    """A lampshade pinched out of clay, with a warm bulb under it."""
    S = M @ Matrix.Scale(size, 4); turned([(.020, .118), (.030, .112), (.052, .080), (.092, .030), (.110, .0), (.104, -.004), (.084, .026), (.046, .074), (.018, .104)], clay("lampshade", (164, 58, 42), .5, .2), S, .003, 56); turned([(0, -.030), (.022, -.024), (.034, .000), (.026, .028), (.012, .046), (0, .050)], shine("bulb", colour, power), S, 0, 32); roll([(0, 0, .11 + string * q / 11) for q in range(12)], .006, clay("cord", (50, 40, 36)), S)
    if light: l = actor.light(S @ Vector((0, 0, -.06)), S @ Vector((0, 0, -1)), light, .12 * size, (1, .74, .44)); l.data.shape = "DISK"


def storm(M, power=5., light=26.):
    """A storm lantern: a foot, a belly of glass with a flame in it, a hat, and a hoop to carry it by."""
    tin = clay("lantern tin", (112, 62, 44), .5, .25); turned([(0, 0), (.088, 0), (.092, .012), (.084, .030), (.070, .040), (.074, .062), (.060, .078), (0, .080)], tin, M, .0022); turned([(0, .080), (.046, .080), (.066, .115), (.070, .150), (.058, .196), (.044, .214), (0, .214)], shine("lantern glass", (255, 186, 96), power), M, .001)
    turned([(0, .212), (.060, .212), (.066, .222), (.050, .236), (.034, .244), (.038, .262), (.026, .280), (0, .284)], tin, M, .0022); a = np.linspace(0, math.pi, 40)
    for s in (1, -1): roll([(0, s * (.080 + .018 * math.sin(q)), .030 + .205 * q / math.pi) for q in a], .0075, tin, M, .05, 3 + s)
    roll(np.stack([.02 * np.sin(a), .082 * np.cos(a), .236 + .098 * np.sin(a)], 1), .0055, tin, M, .05, 9); l = bpy.data.objects.new("flame", bpy.data.lights.new("flame", "POINT")); l.data.energy = light; l.data.shadow_soft_size = .055; l.data.color = (1, .66, .34); l.location = M @ Vector((0, 0, .15)); bpy.context.scene.collection.objects.link(l)
    bpy.data.objects[[o.name for o in bpy.data.objects if o.data and getattr(o.data, "materials", None) and "lantern glass" in o.data.materials][-1]].visible_shadow = False


def book(M, wide=.25, deep=.34, seed=0):
    """An open book, two soft hills of pages on a cover. The spine runs along x."""
    r = np.random.default_rng(seed); slab((deep + .03, 2 * wide + .04, .014), clay("cover", (126, 58, 42), .5, .15), M @ at_(0, 0, .007), .005, .002); page = clay("page", (236, 222, 190), .75)
    for s in (1, -1):
        hill = lambda q: .014 + .052 * math.sin(math.pi * min(1, .10 + .92 * q)) ** .55 * (1 - .45 * q); n = 26; v = [(x, s * (.004 + wide * q), z) for x in np.linspace(-deep / 2, deep / 2, n) for q in np.linspace(0, 1, n) for z in (.012, hill(q))]; ix = lambda i, j, k: (i * n + j) * 2 + k; f = []
        for i in range(n - 1):
            for j in range(n - 1): f += [(ix(i, j, 1), ix(i + 1, j, 1), ix(i + 1, j + 1, 1), ix(i, j + 1, 1)), (ix(i, j, 0), ix(i, j + 1, 0), ix(i + 1, j + 1, 0), ix(i + 1, j, 0))]
        for i in range(n - 1): f += [(ix(i, 0, 0), ix(i + 1, 0, 0), ix(i + 1, 0, 1), ix(i, 0, 1)), (ix(i, n - 1, 0), ix(i, n - 1, 1), ix(i + 1, n - 1, 1), ix(i + 1, n - 1, 0)), (ix(0, i, 0), ix(0, i, 1), ix(0, i + 1, 1), ix(0, i + 1, 0)), (ix(n - 1, i, 0), ix(n - 1, i + 1, 0), ix(n - 1, i + 1, 1), ix(n - 1, i, 1))]
        handmade(raw("pages", v, f, page, M), .0045, .0012)
        for k in range(9):                                              # lines of a story, scratched in with a needle
            x = -deep / 2 + .045 + .030 * k; e = .86 if k < 8 else .5; roll([(x, s * (.004 + wide * q), hill(q) + .0006) for q in np.linspace(.16 if s > 0 else .14, e * r.uniform(.92, 1.), 24)], .0019, clay("ink", (120, 100, 84)), M, .3, k)


def braided(M, long=1.0, wide=.68, thick=.020):
    """A rug: one long braid of clay in every colour that was left over, sewn into an oval."""
    hues = ((168, 72, 52), (222, 196, 150), (64, 108, 112), (206, 150, 70), (112, 76, 58)); n = int(wide / (1.72 * thick)); core = long - wide
    for i in range(1, n + 1):
        r = i * 1.72 * thick; a = np.linspace(0, 2 * math.pi, 900); c = core * np.clip(1.35 * np.cos(a), -1, 1); d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(c + r * np.cos(a)), np.diff(r * np.sin(a))))]); a = np.interp(np.linspace(0, d[-1], max(40, int(d[-1] / .006))), d, a); c = core * np.clip(1.35 * np.cos(a), -1, 1); turns = np.linspace(0, round(d[-1] / .058) * 2 * math.pi, len(a)); hue = hues[(i // 2) % 5]
        for k in (0, 1): t = turns + k * math.pi; q = r + .42 * thick * np.cos(t); roll(np.stack([c + q * np.cos(a), q * np.sin(a), .30 * thick * np.sin(t)], 1), .56 * thick, clay(f"rag {hue}" + "ab"[k], tuple(int(h * (1 - .10 * k)) for h in hue), .72), M, .06, 3 * i + k, 10)


# ---- the lens and the light ----

def sky(colour, power): w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*lin(colour), 1); w.node_tree.nodes["Background"].inputs[1].default_value = power


def lens(at, to, mm, stop, sharp=None, nearer=0., size=(1920, 1080), roll_=0.):
    """sharp: what the lens is set to; nearer: how much closer than that, so that his nose is in focus as well as his eye. A nose out of focus loses the marks of the thumb and looks sprayed."""
    s = bpy.context.scene; c = bpy.data.objects.new("lens", bpy.data.cameras.new("lens")); s.collection.objects.link(c); s.camera = c; at, to = Vector(at), Vector(to); c.location = at; c.rotation_euler = ((to - at).to_track_quat("-Z", "Y") @ Matrix.Rotation(math.radians(roll_), 3, "Z").to_quaternion()).to_euler(); c.data.lens = mm; c.data.sensor_width = 36; c.data.sensor_fit = "AUTO"; c.data.dof.use_dof = True; c.data.dof.aperture_fstop = stop; c.data.dof.aperture_blades = 9
    c.data.dof.focus_distance = ((sharp or to) - at).dot((to - at).normalized()) - nearer; s.render.resolution_x, s.render.resolution_y = size; poses.spark(); return c


def behind(at, to, far, side=0., z=0.):
    """A place `far` behind him as the lens sees it, `side` to the right in the picture, with its front to the lens."""
    d = Vector(to) - Vector(at); d.z = 0; d.normalize(); p = Vector(to) + d * far + Vector((d.y, -d.x, 0)) * side; return at_(p.x, p.y, z, math.degrees(math.atan2(-d.y, -d.x)))


def eye(side=".R"):
    """Where his eye is now: what every portrait is sharp on."""
    a = poses.bones(); return a.matrix_world @ a.pose.bones["eye" + side].tail


GAIN = .62                                                             # every lamp of the set at once


def lamp(at, to, power, size, colour):
    """A lamp of the set. Its colour is half as strong as it is written: his clay has to stay the clay of his pictures."""
    return actor.light(at, to, power * GAIN, size, tuple(q ** .5 for q in colour))


def look(exposure=0.):
    """No film look: it would bleach the rust out of him."""
    v = bpy.context.scene.view_settings; v.view_transform = "Standard"; v.look = "None"; v.exposure = exposure


# ---- the frames ----

def cast(which):
    """Which of his bodies is in the picture. The other file is opened if it has to be."""
    if poses.body() != which: bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "models", "gravy", "gravy.blend" if which == "standing" else f"gravy-{which}.blend"))


def bar():
    """Closing time. The lights are still on, and one burger is left."""
    cast("standing"); poses.rest(); poses.stand(); poses.nod(0, -12, 5); poses.eyes(-7, 8); poses.face(blink_left=0, blink_right=0, wide_left=.35, wide_right=.30, smile_right=.6, smile_left=.2, brow_right=.5, sniff=.2)
    wood = [clay(f"counter {k}", c) for k, c in enumerate(((142, 88, 54), (128, 77, 46), (152, 98, 62)))]
    for i, y in enumerate((.60, .80, 1.00, 1.20)): slab((.196, 3.6, .055), wood[i % 3], at_(.94 + y - .90, 0, .5225, .25 * (-1) ** i), .010, .0035)
    plate(at_(1.0, .09, .5520)); burger((1.0, .09, .5645), 1.62, 40)
    A, B = (2.85, -1.52, 1.06), (.60, .035, .82); shelves(behind(A, B, 2.5))
    for far, side, z, s in ((1.7, -.10, 1.00, .95), (1.55, .42, 1.06, 1.0), (1.8, .95, .99, .95)): lantern(behind(A, B, far, side, z), s, 15, 8)
    sky((92, 70, 58), .35); lamp((2.7, -1.0, 1.75), (.55, 0, .82), 78, 1.0, (1, .92, .86)); lamp((2.9, .7, 1.25), (.65, .02, .8), 42, 1.1, (1, .89, .82)); lamp((-1.1, 1.5, 1.9), (.3, 0, .85), 46, .5, (.62, .78, 1)); lamp((-.9, -1.6, 1.7), (.2, 0, .8), 30, .4, (1, .70, .42)); look(.1)
    lens(A, B, 70, 5.6, eye(), .10)


def street():
    """The night walk. It has just stopped raining, and somebody else is out too. He lets him go first."""
    cast("walking"); poses.rest(); poses.walk(); poses.nod(-3, -10, 4); poses.eyes(-12, 0); poses.face(wide_left=.40, wide_right=.35, smile_right=.45, brow_left=.6); poses.turn("ear.R", z=-16); snail(at_(.86, -.30, .004, 44) @ Matrix.Scale(1.6, 4))
    cobbles(12, .150, .030, ((112, 116, 132), (96, 100, 118), (128, 124, 130), (104, 96, 104)), 3, 2000, puddles=.55); A, B = (3.55, -2.25, .68), (.12, -.02, .50)
    for far, side, w, h, wall, roof, lit in ((3.1, -2.35, 1.15, 1.75, (150, 92, 74), (70, 62, 78), (2, 5)), (3.5, -1.10, 1.10, 1.30, (178, 148, 104), (112, 56, 50), (1, 2)), (3.3, .12, 1.20, 1.95, (92, 116, 122), (62, 54, 66), (1, 3, 4)), (3.7, 1.36, 1.10, 1.45, (168, 116, 92), (74, 66, 84), (3,)), (3.2, 2.60, 1.20, 1.85, (120, 112, 130), (108, 54, 48), (1, 2, 5))): house(behind(A, B, far, side) @ at_(turn=side * 6), w, h, wall, roof, lit, int(h * 100))
    P = behind(A, B, 1.55, -.98); iron = clay("iron", (46, 48, 58), .45, .3); roll([P @ Vector((0, 0, 1.16 * q / 15)) for q in range(16)], .024, iron); turned([(0, 0), (.075, 0), (.070, .03), (.045, .05), (.034, .10), (.026, .13), (0, .13)], iron, P, .002, 40); roll([P @ Vector((.0 + .20 * math.sin(q / 9 * math.pi / 2), 0, 1.145 + .07 * math.sin(q / 9 * math.pi))) for q in range(10)], .018, iron); lantern(P @ at_(.20, 0, .985), 1.10, 30, 5, .04)
    sky((38, 54, 104), .42); lamp(P @ Vector((.45, 0, 1.55)), (-.2, 0, .3), 13, .60, (1, .72, .42)); lamp((-.6, -3.2, 1.7), (0, 0, .6), 16, 1.2, (1, .78, .54)); lamp((3.6, -.2, 1.45), (.45, -.05, .75), 120, 1.4, (1, .82, .62)); lamp((2.5, -2.2, 1.35), (.55, -.15, .70), 62, .9, (1, .74, .46)); lamp((3.2, -3.0, 2.2), (.3, 0, .6), 30, 1.4, (.66, .80, 1)); lamp((-2.4, 2.4, 2.6), (0, 0, .6), 110, .5, (.50, .66, 1)); look(.1)
    lens(A, B, 55, 4.0, eye(), .08)


def market():
    """Market day. He has not touched anything yet, he is only smelling."""
    cast("sitting"); poses.rest(); poses.sit(); poses.nod(-11, 5, 6); poses.eyes(-6, 14); poses.face(wide_left=.30, wide_right=.32, smile_left=.5, smile_right=.45, sniff=.9, brow_right=.4); r = np.random.default_rng(3)
    cobbles(12, .170, .022, ((214, 186, 148), (200, 170, 132), (224, 200, 166), (190, 164, 138)), 5, 1800); A, B = (3.25, -2.05, .68), (.06, .13, .54)
    crate(at_(-.26, .82, 0, 8), seed=1); crate(at_(-.21, .80, .315, -6), seed=2); basket(at_(.34, .66, 0, 60), .160, .20)
    for i in range(17): a, lift = i * 2.4, i // 9; d = .115 * math.sqrt((i % 9 + .5) / 9) * (1 - .25 * lift); apple(at_(.34 + d * math.cos(a), .66 + d * math.sin(a), .145 + .050 * lift, r.uniform(0, 360), r.uniform(-35, 35), r.uniform(-35, 35)), i, ((196, 48, 36), (196, 48, 36), (150, 170, 52))[i % 3])
    apple(at_(.62, .40, 0, 70), 40); [carrot(at_(-.36 + .055 * i, .73 + .045 * (i % 3), .512 + .015 * (i % 2), 30 + r.uniform(-60, 60), 16 + r.uniform(-9, 9), 0), i) for i in range(6)]
    for far, side, w, h, wall, roof in ((4.3, -3.1, 1.2, 1.85, (226, 160, 116), (150, 72, 54)), (4.6, -1.80, 1.2, 1.45, (238, 210, 150), (120, 84, 66)), (4.4, -.45, 1.25, 1.95, (150, 186, 178), (158, 76, 58)), (4.7, .90, 1.2, 1.55, (236, 184, 150), (110, 86, 80)), (4.4, 2.25, 1.25, 1.9, (206, 200, 168), (150, 72, 54)), (4.6, 3.6, 1.2, 1.6, (222, 150, 120), (120, 84, 66))): house(behind(A, B, far, side) @ at_(turn=side * 4), w, h, wall, roof, (), int(h * 100) + 1, (250, 238, 214))
    for far, side, c in ((2.7, 1.30, (198, 62, 46)), (2.9, -1.75, (52, 122, 128))):                                                         # two stalls with striped roofs
        P = behind(A, B, far, side); [slab((.40, .118, .024), clay(f"stripe {k}", k), P @ at_(0, -.52 + .118 * i, 1.12, 0, 20), .008, .004) for i, k in enumerate((c, (246, 232, 204)) * 5)]; [roll([P @ Vector((.16 * a, y, 1.10 * q / 9)) for q in range(10)], .016, clay("pole", (150, 104, 70))) for a in (1, -1) for y in (-.52, .54)]; slab((.42, 1.10, .05), clay("board 1", (180, 128, 80)), P @ at_(0, 0, .46), .012, .004); [turned([(0, 0), (.03, 0), (.052, .03), (.045, .07), (.02, .088), (0, .088)], clay(f"fruit {(i // 3 + i) // 2 % 3}", ((232, 150, 44), (150, 170, 52), (196, 48, 36))[(i // 3 + i) // 2 % 3], .5, .2), P @ at_(.12 - .11 * (i % 3), -.46 + .115 * (i // 3), .485), .003, 32) for i in range(27)]
    sky((168, 204, 226), .55); lamp((2.0, -2.6, 2.6), (.1, 0, .6), 56, .8, (1, .92, .82)); lamp((-2.2, 1.0, 2.6), (0, 0, .7), 44, .7, (1, .84, .64)); sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 2.3; sun.data.angle = .09; sun.data.color = (1, .90, .74); sun.rotation_euler = Vector((-.55, .75, -.80)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(sun); look(-.15)
    lens(A, B, 55, 4.0, eye(), .08)


def evening():
    """The last sun on the back step. The day was long, the crate is empty, and he yawns so wide that his shadow on the wall yawns along. A snail looks up at the two of them."""
    cast("yawning"); poses.rest(); poses.yawn(); r = np.random.default_rng(8); A, B = (3.05, -2.70, .84), (.44, .32, .60); W = behind(A, B, .90)
    wood = [clay(f"step {k}", c) for k, c in enumerate(((150, 98, 64), (136, 86, 54), (162, 108, 72)))]; plaster = clay("evening wall", (120, 146, 146), .70, 0, 1.6)
    S = at_(.02, .06, 0, -38)                                          # the step he sits on: broad boards, not quite straight
    for i in range(7): slab((.232, 6.4, .060), wood[i % 3], S @ at_(-.90 + .240 * i, r.uniform(-.02, .02), -.030, r.uniform(-.4, .4)), .012, .0035)
    slab((.05, 6.3, .30), wood[1], S @ at_(.625, 0, -.205), .012, .004); slab((.16, 6.6, 3.4), plaster, W @ at_(-.10, 0, 1.4), .030, .012)
    crate(behind(A, B, .40, .93) @ at_(0, 0, .30, 24, 0, 180), .46, .34, .30, seed=4); snail(behind(A, B, .36, .93, .306) @ at_(turn=-104) @ Matrix.Scale(1.7, 4))      # the crate stands on its head, and on it somebody watches
    d = (Vector(B) - Vector(A)); d.z = 0; d.normalize(); way = d * math.cos(math.radians(36)) + Vector((d.y, -d.x, 0)) * math.sin(math.radians(36)); way.z = -math.tan(math.radians(9))
    sky((120, 124, 156), .46); lamp((3.2, -1.2, .95), (.45, 0, .95), 40, .9, (1, .88, .74)); lamp((-.9, .5, 2.3), (.2, 0, .9), 20, .5, (1, .74, .46))
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 3.0; sun.data.angle = .03; sun.data.color = (1, .85, .67); sun.rotation_euler = way.to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(sun); look(-.1)
    lens(A, B, 54, 4.5, eye(), .06)


def kitchen():
    """He was called for carrots. The burger is for somebody else, and it is one arm too far away."""
    cast("reaching"); poses.rest(); poses.reach(); r = np.random.default_rng(5); A, B = (1.95, -3.35, 1.20), (.50, .02, .86); edge, high = .655, .865
    wood = [clay(f"table {k}", c) for k, c in enumerate(((176, 122, 76), (160, 106, 64), (188, 134, 86)))]
    for i in range(4): slab((.226, 1.70, .050), wood[i % 3], at_(edge + .113 + .232 * i, .22, high - .025, r.uniform(-.3, .3)), .010, .003)
    for x in (edge + .09, edge + .84):
        for y in (-.50, .94): slab((.085, .085, high - .05), wood[1], at_(x, y, (high - .05) / 2), .012, .004)
    slab((.040, 1.44, .105), wood[1], at_(edge + .07, .22, high - .10), .010, .003)
    P = at_(edge + .60, .12, high); plate(P); burger(tuple(P @ Vector((0, 0, .0125))), 1.55, 30)
    for k, (x, y, turn) in enumerate(((.30, -.25, 64), (.36, -.33, 38), (.22, -.36, 95))): carrot(at_(edge + x, y, high + .021, turn, 88) @ Matrix.Scale(1.15, 4), k)
    apple(at_(edge + .30, .60, high), 3); W = behind(A, B, 1.55); slab((.16, 6.2, 3.6), clay("kitchen wall", (222, 200, 156), .72, 0, 1.4), W @ at_(-.10, 0, 1.6), .030, .011); slab((.05, 6.2, .10), clay("kitchen trim", (94, 122, 116)), W @ at_(.01, 0, .05), .012, .004); shelf = clay("kitchen shelf", (150, 100, 62))
    slab((.26, 1.60, .040), shelf, W @ at_(.13, .98, 1.30), .012, .004); hues = ((74, 120, 122), (196, 92, 58), (226, 190, 118), (92, 112, 70))
    for k, y in enumerate((.36, .66, .98, 1.26, 1.56)): turned(BOTTLES[(3, 1, 3, 0, 1)[k]], clay(f"jar {k % 4}", hues[k % 4], .4, .45), W @ at_(.13, y, 1.32) @ Matrix.Scale(1.45, 4), .002, 48)
    window(W @ at_(0, -1.15, 1.32), .62, .74, clay("window frame", (240, 226, 196)), (70, 92, 150), .55); lantern(at_(edge + .52, .30, 1.72), 1.15, 14, 9, 1.4)
    tile = [clay(f"tile {k}", c, .5, .2) for k, c in enumerate(((214, 196, 160), (158, 92, 66)))]; F = at_(0, 0, 0, 20)
    for i in range(-5, 9):
        for j in range(-6, 9): slab((.287, .287, .040), tile[(i + j) % 2], F @ at_(.30 * i, .30 * j, -.020 - r.uniform(0, .002), r.uniform(-.5, .5)), .011, .0026)
    slab((9, 9, .05), clay("grout", (96, 80, 68), .9), at_(0, 0, -.058)); sky((214, 196, 170), .42); lamp((3.0, -1.6, 2.2), (.35, 0, .85), 84, 1.1, (1, .92, .82)); lamp((-1.6, -2.4, 2.1), (0, 0, .7), 34, 1.0, (.90, .94, 1)); lamp((-1.4, 1.1, 2.3), (0, 0, .9), 44, .6, (.74, .84, 1)); look(-.05)
    lens(A, B, 41, 4.0, eye(), .04)


def rug():
    """Page four. The lantern is still on, and only the snail knows how the story ends."""
    cast("lying"); poses.rest(); poses.lie(); r = np.random.default_rng(9); him = bpy.data.objects["Gravy"]; box = [him.matrix_world @ Vector(c) for c in him.bound_box]; front, mid = max(c.x for c in box), sum(c.x for c in box) / 8; A, B = (mid + 2.25, -2.75, .98), (mid + .20, 0, .24); W = behind(A, B, 1.45)
    wood = [clay(f"floor {k}", c) for k, c in enumerate(((128, 84, 58), (116, 74, 50), (140, 94, 66)))]; S = at_(mid, 0, 0, -24)
    for i in range(-9, 13): slab((6.8, .222, .050), wood[i % 3], S @ at_(0, .230 * i, -.068, r.uniform(-.2, .2)), .013, .0035)
    slab((9, 9, .05), clay("under the floor", (26, 18, 16), .9), at_(mid, 0, -.16)); braided(at_(mid + .06, -.03, -.022), 1.06, .74); slab((.16, 7.2, 3.2), clay("night wall", (74, 88, 108), .72, 0, 1.5), W @ at_(-.10, 0, 1.4), .030, .011); window(W @ at_(0, -.95, 1.02), .52, .62, clay("window frame", (150, 142, 132)), (120, 150, 214), .8)
    storm(at_(front + .16, .42, -.043, 40) @ Matrix.Scale(1.30, 4)); T = at_(front + .13, -.36, -.043, 62); book(T); snail(T @ at_(.02, -.13, .052, 150) @ Matrix.Scale(1.15, 4))
    sky((58, 72, 118), .50); lamp((2.6, -1.9, 1.7), (.4, 0, .3), 46, 1.1, (1, .84, .66)); lamp((-1.8, 1.6, 2.4), (0, 0, .4), 62, .6, (.60, .74, 1)); lamp((-1.9, -2.2, 1.6), (0, 0, .3), 16, 1.0, (.78, .86, 1)); look(.05)
    lens(A, B, 50, 4.5, eye(), .06)


FRAMES = dict(bar=bar, street=street, market=market, evening=evening, kitchen=kitchen, rug=rug)

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; share = float(a[2]) if len(a) > 2 else 1.; FRAMES[a[1]](); actor.metal(int(a[3]) if len(a) > 3 else 256); s = bpy.context.scene; s.render.resolution_percentage = int(100 * share); s.render.filepath = f"{a[0]}/{a[1]}.png"; os.makedirs(a[0], exist_ok=True)
    if os.environ.get("KEEP"): bpy.ops.wm.save_as_mainfile(filepath=f"{a[0]}/{a[1]}.blend", copy=True)
    bpy.ops.render.render(write_still=True); print("frame", a[1])
