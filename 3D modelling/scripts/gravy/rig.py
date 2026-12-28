# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Bones for Gravy: a skeleton under the skin, feet that stay on the ground, a head that looks, a jaw that opens on real teeth, and the face as sliders on the skin."""
import math, os
import bpy, numpy as np
from mathutils import Matrix, Vector
from pathlib import Path

import teeth; from bodies import LIKE, RAW, SIT, STEP, own_bones, sets, stands


WIDE, BITE = 57., 12.                                                   # how far the jaw opens when he yawns, and up to where only the middle of his mouth opens, the same as in face.py


def layout(d):
    """name: (from, to, parent, does it carry skin)."""
    mid, front = float(d["mouth"][1]), float(d["mouth"][2]); ear = d["ear"]
    b = {"root": ((-.20, 0, 0), (.10, 0, 0), None, False), "hips": ((-.32, 0, .685), (-.57, 0, .675), "root", True), "belly": ((-.32, 0, .685), (-.12, 0, .685), "hips", True), "chest": ((-.12, 0, .685), (.20, 0, .745), "belly", True), "neck": ((.20, 0, .745), (.363, 0, .854), "chest", True)}
    for s, k in ((1, ".L"), (-1, ".R")):
        x = STEP["fore"][s > 0]; w = (x + .150, s * .137, .085); g = (x + .092, s * .146, .300)      # the bones run down the middle of the posts of form.py: shoulder, elbow, wrist
        b.update({"arm" + k: ((x + .105, s * .150, .490), g, "chest", True), "forearm" + k: (g, w, "arm" + k, True), "hand" + k: (w, (x + .255, s * .160, .020), None, True), "hand goal" + k: (w, (w[0], w[1], .185), "root", False)})
        x = STEP["hind"][s > 0]; w = (x - .566, s * .160, .085); g = (x - .622, s * .156, .230)      # behind the joint one sees is the hock, not the knee: that one is inside the haunch
        b.update({"thigh" + k: ((x - .520, s * .140, .500), g, "hips", True), "shin" + k: (g, w, "thigh" + k, True), "foot" + k: (w, (x - .420, s * .190, .020), None, True), "foot goal" + k: (w, (w[0], w[1], .185), "root", False)})
    if not SIT: b = {k: (tuple(sets(p)), tuple(sets(q)), *more) for k, (p, q, *more) in b.items()}      # so far in the room he stands in, from here on in the frame of his head
    b.update({"head": (tuple(sets((.363, 0, .854))), (.60, 0, .90), "neck", True), "jaw": ((.405, 0, .755), (front - .005, 0, mid - .022), "head", False), "tongue": ((front - .135, 0, mid - .020), (front - .035, 0, mid - .018), "jaw", False)})
    for s, k in ((1, ".L"), (-1, ".R")):
        e = d["eyes"][0 if s > 0 else 1]; out = np.array(d["turn"][0 if s > 0 else 1][2])
        b.update({"ear" + k: ((ear[0], s * (ear[1] - .012), ear[2] - .062), (ear[0] - .01, s * (ear[1] + .012), ear[2] + .048), "head", False), "eye" + k: (tuple(e), tuple(e + out * .06), "head", False)})
    b["look"] = ((1.5, 0, .93), (1.5, 0, 1.03), "root", False); return own_bones("seat", seat)(b, floor(d)) if SIT else b


def floor(d):
    """The height he stands on, before actor.py sets him down on 0."""
    return float(d["v"][:, 2].min())


def seat(b, F):
    """The one that sits has the same head and the same names, on a back that stands up. His hind legs are a part of the seat: a thigh and a foot, nothing under them that could drag the haunch along."""
    b = {k: v for k, v in b.items() if k.split(".")[0] not in ("shin", "foot goal")}
    b.update({"root": ((-.15, 0, F), (.15, 0, F), None, False), "hips": ((-.12, 0, F + .06), (-.05, 0, .24), "root", True), "belly": ((-.05, 0, .24), (.07, 0, .46), "hips", True), "chest": ((.07, 0, .46), (.17, 0, .62), "belly", True), "neck": ((.17, 0, .62), (.235, 0, .775), "chest", True), "head": ((.235, 0, .775), (.555, 0, .915), "neck", True)})      # his neck bends near the nape, where the spine is: tipped back, the throat gets longer and the nape hardly folds
    for s, k in ((1, ".L"), (-1, ".R")):                              # the elbow points back a little, so that it knows which way to give
        x = .288 if s > 0 else .302; b.update({"arm" + k: ((.262, s * .168, .44), (x - .030, s * .157, .24), "chest", True), "forearm" + k: ((x - .030, s * .157, .24), (x, s * .145, F + .070), "arm" + k, True), "hand" + k: ((x, s * .145, F + .070), (x + .11, s * .145, F + .020), None, True), "hand goal" + k: ((x, s * .145, F + .070), (x, s * .145, F + .170), "root", False),
                  "thigh" + k: ((-.24, s * .235, .17), (-.05, s * .240, .20), "hips", True), "foot" + k: ((-.17, s * .250, F + .040), (.04, s * .265, F + .030), "thigh" + k, True)})
    return b


def carry(body, arm, bones, jaw, d):
    """How much of each bone every point of the skin follows."""
    v = np.empty(len(body.data.vertices) * 3, np.float32); body.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    hand_over(body, own_bones("weights", seated if SIT else standing)(v, bones), v, bones, jaw)


def soft(q): t = np.clip(q, 0, 1); return t * t * (3 - 2 * t)


def past(v, bones, k, wide, at=None, way=None):
    """How far a point lies beyond the plane across the root of bone k: 0 before it, 1 behind it, softly over that width. at, way: another place or direction for that plane."""
    p, q = np.array(bones[k][0]), np.array(bones[k][1]); n = np.array(way) if way else q - p; return soft((v - (at or p)) @ (n / np.linalg.norm(n)) / wide + .5)


def up_the_back(v, bones, bands):
    """The trunk of a body that was modelled in its pose. Nothing has to grow through it: from the hips to the skull every bone hands over to the next one across a wide slanted band. bands: (bone, how wide, and a plane of its own if it needs one), the head first."""
    own, rest = {}, np.ones(len(v), np.float32)
    for k, *band in bands: w = past(v, bones, k, *band); own[k] = rest * w; rest = rest * (1 - w)
    own["hips"] = rest; return own


def seated(v, bones):
    """The same for the one that sits: whatever touches the ground stays where it is, however he leans. A body with bones of its own can bring its own weights(v, bones), out of the same pieces."""
    x, y, z = v.T; F = bones["root"][0][2]; own = up_the_back(v, bones, (("head", .30 + .06 * soft((.34 - x) / .20), (.285, 0, .69), (.78, 0, .63)), ("neck", .34), ("chest", .38), ("belly", .28)))
    for s, k in ((1, ".L"), (-1, ".R")):
        side = soft(y * s / .10); p, q = (np.array(e) for e in bones["thigh" + k][:2]); t = np.clip((v - p) @ (q - p) / ((q - p) @ (q - p)), 0, 1); far = np.linalg.norm((v - p - t[:, None] * (q - p)) / (1, .85, 1.35), axis=1); thigh = soft((.235 - far) / .11) * side; foot = soft((F + .115 - z) / .07) * soft((y * s - .13) / .05) * soft((.20 - x) / .04)
        line = np.array([bones[j + k][i] for j, i in (("arm", 0), ("forearm", 0), ("hand", 0), ("hand", 1))]); up = np.argsort(line[:3, 2]); far = np.hypot(x - np.interp(z, line[up, 2], line[up, 0]), y - np.interp(z, line[up, 2], line[up, 1])); arm = soft((.33 - z) / .22) * soft((np.interp(z, (F + .10, .30), (.115, .150)) - far) / .045); arm = np.maximum(arm, soft((F + .13 - z) / .03) * soft((x - .19) / .04)) * (y * s > 0)
        for j in own: own[j] = own[j] * (1 - np.maximum(thigh, foot)) * (1 - arm)
        own.update({"thigh" + k: thigh * (1 - foot) * (1 - arm), "foot" + k: foot * (1 - arm)}); low, hand = soft((line[1, 2] - z) / .10 + .5), np.maximum(soft((line[2, 2] - z) / .06 + .5), soft((x - line[2, 0] - .035) / .03) * soft((F + .12 - z) / .03)); own.update({"arm" + k: arm * (1 - low), "forearm" + k: arm * low * (1 - hand), "hand" + k: arm * low * hand})
    whole = sum(own.values()); return {k: w / whole for k, w in own.items()}


def standing(v, bones):
    """The one on his four feet. Each leg is a post: from the wrist or the hock down it goes where its foot goes, and further up it hands over to the trunk slowly, all the way to the withers and the rump. He is soft, and a leg that steps must not push the chest up in front of it."""
    r = stands(v); head = soft((.761 * v[:, 0] + .649 * v[:, 2] - .465) / .325); neck = soft((.894 * r[:, 0] + .447 * r[:, 2] - .291) / .301) * (1 - head)      # up his neck one bone hands over to the next across a wide slanted band, as wide as there is room between the withers and the ears. The bones turn in the middle of the neck, near the throat. Both were tried on every pose that turns him: this is where his skin is squeezed the least. The face and the ears do not bend
    x, y, z = r.T; chest, hips = soft((x + .22) / .42), soft((-.22 - x) / .36); own = dict(belly=1 - chest - hips, chest=chest, hips=hips)
    for s, k in ((1, ".L"), (-1, ".R")):
        for (upper, lower, end), mid, top, wide, joint, sole in ((("arm", "forearm", "hand"), (STEP["fore"][s > 0] + np.interp(z, (.085, .300, .490), (.150, .092, .105)), .145), (.52, .32), (.085, .130), (.27, .28), (.16, .13)),
                                                                 (("thigh", "shin", "foot"), (STEP["hind"][s > 0] + np.interp(z, (.085, .230, .500), (-.566, -.622, -.520)), .155), (.56, .36), (.110, .180), (.23, .28), (.16, .13))):
            low = soft((.28 - z) / .07); far = np.hypot(x - mid[0], y * s - mid[1]); near = soft((wide[0] + wide[1] - far) / wide[1]) * soft((y * s - .01) / .10)      # under his belly there is nothing but legs
            leg = soft((top[0] - z) / top[1]) * np.maximum(near, low * (y * s > 0) * ((x > -.2) == (upper == "arm"))); foot = soft((sole[0] - z) / sole[1]); shin = soft((joint[0] - z) / joint[1] + .5) * (1 - foot)
            for j in ("belly", "chest", "hips"): own[j] = own[j] * (1 - leg)
            own.update({upper + k: leg * (1 - shin - foot), lower + k: leg * shin, end + k: leg * foot})
    own = {j: w * (1 - head - neck) for j, w in own.items()}; own.update(neck=neck, head=head); whole = sum(own.values()); return {j: w / whole for j, w in own.items()}


def hand_over(body, own, v, bones, jaw):
    """What the bones have, minus what the jaw and the ears take, written onto the skin."""
    leaf = np.load(RAW / "skin.npz")["ear"]; J = jaw * own["head"]; ears = {}      # the jaw takes from the head and from nothing else: with a shut mouth nobody can tell that it is there, also when he looks round
    for s, k in ((1, ".L"), (-1, ".R")):
        r = np.array(bones["ear" + k][0]); top = np.array(bones["ear" + k][1]); h = ((v - r) @ (top - r)) / ((top - r) @ (top - r)); w = np.clip((h + .05) / .45, 0, 1); ears["ear" + k] = w * w * (3 - 2 * w) * leaf * (v[:, 1] * s > 0)
    rest = 1 - ears["ear.L"] - ears["ear.R"]; own["head"] = own["head"] * (1 - jaw)
    for k in own: own[k] = own[k] * rest.clip(0, 1)
    own.update(jaw=J, **ears)
    for k, w in own.items():
        g = body.vertex_groups.new(name=k); keep = np.flatnonzero(w > 1e-4)      # point by point: a rounded weight leaves steps in the skin where it stretches
        for i, x in zip(keep.tolist(), w[keep].tolist()): g.add((i,), x, "REPLACE")


def lumps(p, size, seed):
    """Slow unevenness, about -1 to 1: nothing here is made by a machine."""
    r = np.random.default_rng(seed); k = r.normal(0, 1, (7, 3)); k = k / np.linalg.norm(k, axis=1)[:, None] * r.uniform(.6, 1.7, (7, 1)) * 2 * math.pi / size; return (np.sin(p @ k.T + r.uniform(0, 6.3, 7)) * r.uniform(.5, 1, 7)).sum(1) / 2.6


def skin(name, p, open_, colour, rings, mat, f=None):
    """A closed piece out of rings of points, shut mouth first and then wide open, with a colour at every point."""
    n = len(p) // rings; f = f or [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(rings - 1) for i in range(n)] + [tuple(range(n)), tuple((rings - 1) * n + i for i in range(n))]
    me = bpy.data.meshes.new(name); me.from_pydata(p.tolist(), [], f); me.shade_smooth(); me.materials.append(mat); me.color_attributes.new("tint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[colour, np.ones(len(p))].astype(np.float32).ravel()); me.attributes.new("rest_position", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", open_.astype(np.float32).ravel())      # the grain is even on the open mouth, that is when it is seen
    import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.shape_key_add(name="Basis"); k = o.shape_key_add(name="gape"); k.data.foreach_set("co", open_.astype(np.float32).ravel()); k.value = 0.; return o


def tooth(name, at, long, wide, deep, seed, mat, up, lean=0., out=0., blunt=.13, slide=((0, 0, 0), (0, 0, 0)), bow=.0, square=.44, low=1., worn=.0, groove=.0, clean_from=.60, apart=0.):
    """A front tooth, pressed into shape between two fingers. Above a chisel: longer than wide, a flat face, thinner at the edge. Below a peg: fat in the middle, going together towards a blunt tip. Chalky and brown where it comes out of the gum. at: the middle of its root; slide: how far root and edge come forward and out of the gum when he opens wide; low: how much of its height is left while the mouth is shut; worn: which corner of the edge is worn away (to his left above zero); clean_from: from where on nothing brown sticks to it; groove: how deep the line down its face; apart: how clearly a dark line parts it from the next one, down to the edge, and how little grime there is."""
    U, V = 120, 80; h = np.r_[np.linspace(0, 1 - blunt, V - 18, endpoint=False), 1 - blunt * (1 - np.sin(np.linspace(0, 1, 18) * math.pi / 2) * .999)]; a = np.arange(U) * 2 * math.pi / U; H, A = [q.ravel() for q in np.meshgrid(h, a, indexing="ij")]; c, s = np.cos(A), np.sin(A); end = np.clip((H - 1 + blunt) / blunt, 0, 1)
    if up: egg = np.clip(1 - end ** 2.2, 0, 1) ** .5; foot = 1 - .10 * np.clip(1 - H / (1 - blunt), 0, 1) ** 2; w, t = wide * foot * egg, deep * foot * egg ** .85 * (1 - .22 * H)
    else: cap = np.sqrt(np.clip(1 - end ** 2.6, 0, 1)); w, t = wide * (.94 + .07 * H) * (.24 * cap ** .8 + .76 * cap ** .40), deep * (.35 * cap + .65 * cap ** .6) * (1 - .22 * H)
    y = w * np.sign(s) * np.abs(s) ** square; x = t * np.sign(c) * np.abs(c) ** (.52 if not up else .85); front = np.clip(c, 0, 1) ** .5; x = np.where(x < 0, x * (1 - (.50 if not up else .15) * H ** 2), x); x = x - front * deep * groove * np.exp(-((y / wide - .10 - .06 * np.sin(5 * H + seed)) / .16) ** 2) * (1 - end ** 3)
    z = long * H * (1 - worn * y / wide * (.5 + .5 * np.abs(y) / wide) * np.clip(H * 1.6 - .6, 0, 1)); p = np.stack([x, y, z], 1); p = p + (lumps(p, .024, seed)[:, None] * np.array([.0006, .0006, .0005]) * (1.5 if up else .75) + lumps(p, .0085, seed + 9)[:, None] * np.array([.00014, .00014, .00012]))
    for k in range(5):                                                  # flats, where a finger or the blade went over it
        g = np.random.default_rng(100 * seed + k); n = np.array((g.uniform(.4, 1), g.normal(0, .8), g.uniform(-.1, .6))); n /= np.linalg.norm(n); q = p @ n; top = np.quantile(q, .985) - g.uniform(.0003, .0011); p = p - np.outer(.0004 * np.logaddexp(0, (q - top) / .0004), n) * .85
    x, y, z = p.T; z = z + lumps(p * (0, 1, 0), .014, seed + 3) * .0004 * end; x = x - bow * H * H + math.tan(lean) * z; y = y + math.tan(out) * z; p = np.stack([x, y, z * (1 + (slide[1][2] - slide[0][2]) / long * (1 if up else -1))], 1); root = np.clip((clean_from if not up else .52) + .12 * lumps(p, .013, seed + 5) - H, 0, .28) / .28; crumb = np.clip(.5 + 1.1 * lumps(p, .0042, seed + 10) * lumps(p, .0026, seed + 11) + .5 * lumps(p, .0030, seed + 12), 0, 1); dirt = root ** 1.2 * np.clip(.24 + .22 * lumps(p, .011, seed + 6) + .55 * crumb, .04, 1); dirt = np.maximum(.85 * dirt, 2.4 * groove * np.exp(-((p[:, 1] / wide - .10) / .10) ** 2) * (c > 0)); side = np.abs(s) ** (3 if up else 7 + 7 * apart) * np.clip(1.15 - H + apart, 0, 1) * np.clip(.75 + .20 * apart + (.6 - .45 * apart) * lumps(p, .012, seed + 15), 0, 1)      # brown stays where two of them touch
    dirt = dirt if up else .55 * dirt; speck = 0. if up else .5 * np.clip(1.4 * (lumps(p, .0075, seed + 13) * .35 + lumps(p, .016, seed + 14) * .45 + .30 - 1.9 * np.clip(H - .20, 0, 1)), 0, 1); clean = (np.array((.92, .70, .52)) + np.clip((H - .55) / .4, 0, 1)[:, None] * np.array((.02, .09, .12)) if up else np.array((.94, .80, .645))) * (1 + .05 * lumps(p, .012, seed + 7) - .05 * (1 - H))[:, None] * (np.array((1.70, 1.65, 1.70)) if up else np.array((1.95, 1.88, 1.94)))      # lighter than any clay is: they stand in the shade of his nose, and in his picture they are the lightest thing of all
    colour = clean * (np.array((.19, .100, .052)) / clean) ** np.maximum(dirt, .55 * side * up)[:, None] * ((np.array((.050, .046, .042)) / clean) ** ((.62 + .28 * apart) * side)[:, None] if not up else 1); colour = colour * ((np.array((.13, .080, .050)) / clean) ** (speck * (.95 - .75 * apart))[:, None] if not up else 1); colour = colour + (np.array((.62, .405, .235)) - colour) * ((.55 + .30 * up) * np.clip(.35 + .7 * lumps(p, .017, seed + 8), 0, 1) * (.45 + .55 * crumb) * (1 - (.8 - .25 * up) * H))[:, None]; q = np.stack([at[0] + x, at[1] + y, at[2] + (z if up else -z)], 1); (x0, y0, z0), (x1, y1, z1) = slide
    return skin(name, q - np.outer((1 - low) * (z if up else -z), (0, 0, 1)), q + np.stack([x0 + (x1 - x0) * H, y0 + (y1 - y0) * H, z0 + (z1 - z0) * H], 1), colour, V, mat)


def crumbs(pegs, mid, mat):
    """Where the lower teeth were pushed into the lip a rim of crumbs was left: bits of the dark clay, and now and then one of the white. Every one of them sticks to a tooth."""
    r = np.random.default_rng(57); P, C, F = [], [], []; U, V = 9, 6
    for x in pegs:
        q = np.empty(len(x.data.vertices) * 3, np.float32); x.data.shape_keys.key_blocks["gape"].data.foreach_get("co", q); q = q.reshape(-1, 3).astype(np.float64); up = q[:, 2] - mid; spots = np.flatnonzero((up > -.004) & (up < .0045) & (q[:, 0] > q[:, 0].mean() - .004))
        rough = np.exp(1.7 * lumps(q[spots], .012, 58)); rough /= rough.sum()      # in clusters, not like pepper
        for i in r.choice(spots, 34, replace=False, p=rough):
            size = .00075 * math.exp(r.normal(0, .42)) * (1 - .5 * np.clip(up[i] / .0045, 0, 1)); a, b = np.meshgrid(np.arange(U) * 2 * math.pi / U, np.linspace(.12, math.pi - .12, V)); s = np.stack([np.cos(a) * np.sin(b), np.sin(a) * np.sin(b), np.cos(b)], -1).reshape(-1, 3); s = s * r.uniform(.6, 1.25, 3) * (1 + .09 * r.normal(0, 1, (len(s), 1))); n = sum(len(k) for k in P)
            F += [(n + j * U + k, n + j * U + (k + 1) % U, n + (j + 1) * U + (k + 1) % U, n + (j + 1) * U + k) for j in range(V - 1) for k in range(U)] + [tuple(n + k for k in range(U)), tuple(n + (V - 1) * U + k for k in reversed(range(U)))]; P.append(q[i] - .50 * size * np.array((1, 0, 0)) + s * size); C.append(np.tile(np.array((.55, .42, .29) if r.random() < .35 else (.23, .15, .105)) * r.uniform(.5, 1.4), (len(s), 1)))
    return skin("Gravy tooth crumbs", np.concatenate(P), np.concatenate(P), np.concatenate(C), 1, mat, F)


def tongue(front, mid, mat, open_=False):
    """Thick and fleshy, a deep groove down the middle that runs out before the round tip. Shut it lies flat on the floor of the mouth; when he yawns it swells and humps up behind the lower teeth."""
    U, V = 96, 70; s = 1 - np.cos(np.linspace(0, 1, V) * math.pi / 2)[::-1] * 1.; s = np.linspace(0, 1, V) ** .72; s = s / s[-1]; a = np.arange(U) * 2 * math.pi / U; S, A = [q.ravel() for q in np.meshgrid(s, a, indexing="ij")]; c, n = np.cos(A), np.sin(A)
    def lay(line, wide, thick, cut, ends=(.88, .40)):
        q = np.linspace(0, 1, len(line)); L = np.array(line, float); d = np.linspace(0, 1, 200); L = np.stack([np.interp(d, q, L[:, k]) for k in (0, 1)], 1)
        for _ in range(420 if open_ else 60): L[1:-1] = (L[:-2] + 2 * L[1:-1] + L[2:]) / 4
        X, Z = (np.interp(S, d, L[:, k]) for k in (0, 1)); g = np.gradient(L, axis=0); g /= np.linalg.norm(g, axis=1)[:, None]; gx, gz = (np.interp(S, d, g[:, k]) for k in (0, 1)); tip = np.clip((S - .66) / .34, 0, 1); cap = np.sqrt(np.clip(1 - tip ** 2.4, 0, 1)); W, T = wide * (.86 + .14 * np.sin(S * 2.6)) * cap ** .85, thick * cap
        y = W * np.sign(c) * np.abs(c) ** .86; up = T * np.sign(n) * np.abs(n) ** .80; top = np.clip(n, 0, 1) ** .6; up = up - cut * np.clip(S / .38, 0, 1) * top * np.exp(-((y - .0015 * np.sin(9 * S)) / (.0078 + .002 * S - .0012 * open_)) ** 2) * np.clip((ends[0] - S) / ends[1], 0, 1) + .12 * T * top * np.exp(-((np.abs(y) / wide - .48) / .28) ** 2)
        p = np.stack([X - gz * up, y, Z + gx * up], 1); return p + lumps(p, .030, 77)[:, None] * np.array([.0006, .0010, .0010]), top, y
    shut, _, _ = lay([(front - .262, mid - .014), (front - .215, mid - .016), (front - .165, mid - .018), (front - .120, mid - .020)], .0420, .0165, .0070); wide_, top, y = lay([(front - .275, mid - .015), (front - .215, mid + .004), (front - .165, mid + .020), (front - .112, mid + .010), (front - .068, mid - .012)] if not open_ else [(front - .290, mid - .020), (front - .245, mid + .034), (front - .200, mid + .054), (front - .150, mid + .043), (front - .110, mid + .018), (front - .078, mid - .016)], .0560, .0310, .0190 + .011 * open_, (.96, .30) if open_ else (.88, .40))
    flesh = np.array((.98, .365, .205) if open_ else (.62, .222, .128)) * (1 + .07 * lumps(shut, .025, 5) + .05 * lumps(shut, .008, 6))[:, None]; deep = np.clip(top * np.exp(-(y / .0075) ** 2) * np.clip(((.96 - S) / .34 if open_ else (.88 - S) / .40), 0, 1) * .80 + .72 * np.clip(-n - .05, 0, 1) ** .7 + .95 * np.clip(((.40 if open_ else .58) - S) / .42, 0, 1), 0, 1)
    return skin("Gravy tongue", shut, wide_, (flesh + (np.array((.075, .022, .015)) - flesh) * deep[:, None]) * np.clip((S - .10) / .35, .02, 1)[:, None], V, mat)


def baked(name, rough, sss, coat, grain):
    """Clay in the colours of its points, with a grain; the shine breaks up in small flecks."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; new, link = nt.nodes.new, nt.links.new; c = new("ShaderNodeAttribute"); c.attribute_name = "tint"; link(c.outputs["Color"], b.inputs["Base Color"]); at = new("ShaderNodeAttribute"); at.attribute_name = "rest_position"
    f, g = new("ShaderNodeTexNoise"), new("ShaderNodeTexNoise"); f.inputs["Scale"].default_value, f.inputs["Detail"].default_value, g.inputs["Scale"].default_value, g.inputs["Detail"].default_value = 520., 3., 130., 2.; [link(at.outputs["Vector"], q.inputs["Vector"]) for q in (f, g)]
    add = new("ShaderNodeMath"); add.operation = "MULTIPLY_ADD"; link(g.outputs["Fac"], add.inputs[0]); add.inputs[1].default_value = 1.3; link(f.outputs["Fac"], add.inputs[2]); p = new("ShaderNodeBump"); p.inputs["Strength"].default_value = grain; p.inputs["Distance"].default_value = .0014; link(add.outputs[0], p.inputs["Height"]); link(p.outputs["Normal"], b.inputs["Normal"])
    r = new("ShaderNodeMapRange"); link(f.outputs["Fac"], r.inputs["Value"]); r.inputs["From Min"].default_value, r.inputs["From Max"].default_value, r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = .35, .65, rough - .10, rough + .14; link(r.outputs["Result"], b.inputs["Roughness"])
    b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (.008, .003, .002); b.inputs["Subsurface Scale"].default_value = 1.; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .32; return m


def mouth(d):
    """His teeth and his tongue. Big ones, he is a rodent: two broad chisels above, three stout blunt ones below, none like the other. Shut, all of it lies behind the lips; when he opens wide the teeth come out of the gums a little ("gape", which the jaw drives)."""
    mid, front = float(d["mouth"][1]), float(d["mouth"][2]); enamel, flesh = baked("Gravy teeth", .50, .10, .05, .27), baked("Gravy tongue", *((.30, .20, 1., .40) if "home" in d else (.42, .10, .16, .42))); out = []      # when he yawns the light reaches it: warm pink, and a little damp
    open_ = "home" in d; (x0, z0), (u0, w0) = teeth.OPEN_UP, teeth.OPEN_LOW; x0, z0 = (x0 + teeth.SET_UP[0], z0 + teeth.SET_UP[1]) if open_ else (x0, z0)
    for k, (y, dz, wide, long, out_, edge, line) in enumerate(teeth.UP): out.append((tooth(f"Gravy tooth up {k}", (front + teeth.BACK_UP, y, mid + teeth.HIGH_UP + dz), long, wide, .0132, 3 + k, enamel, False, lean=-.07, bow=.004, out=out_, worn=edge, groove=line, clean_from=.76 if open_ else .44, apart=0. if open_ else 1., slide=((x0, 0, z0), (x0 - .004, 0, z0 - .012 + .002 * k))), "head"))      # shut they are drawn up into the gum, or they would show between the lips
    for k, (y, wide, out_, long, tall) in enumerate(teeth.LOW): out.append((tooth(f"Gravy tooth low {k}", (front + teeth.BACK_LOW - 5. * y * y, y, mid + teeth.HIGH_LOW), long, wide, .0145, 21 + k, enamel, True, out=out_ * .4, lean=.06, blunt=.60, square=.86, low=.32, slide=((u0, .20 * y, w0), (u0 - .002 + open_ * teeth.SET_LOW * tall, .20 * y + .030 * out_, tall + .010))), "jaw"))
    if open_: out.append((crumbs([x for x, b in out if b == "jaw"], mid, enamel), "jaw"))
    out.append((tongue(front, mid, flesh, open_), "tongue")); return out


def driven(x, arm, rule, key="gape", bone="jaw", way=-1):
    """A move of a skin, a tooth or the tongue follows a bone by itself, in every pose: a is how far the jaw is open (or how far the head goes back, way=1), in degrees."""
    d = x.data.shape_keys.driver_add(f'key_blocks["{key}"].value').driver; d.type = "SCRIPTED"; v = d.variables.new(); v.name = "q"; v.type = "TRANSFORMS"; g = v.targets[0]; g.id = arm; g.bone_target = bone; g.transform_type = "ROT_X"; g.transform_space = "LOCAL_SPACE"; g.rotation_mode = "XYZ"; d.expression = rule.format(a=f"max({way} * degrees(q), 0)")


def taut(body, arm, key, where, act, size=.018, bend=.0014):
    """Where a joint closes, the skin over it would fold inwards. This is what a hand would do about it: the skin is stretched again over the fold like a drum, from one side of it to the other, and the strokes on it turn along. Worked out once in the pose that folds it most (act) and kept as a move of the skin, which a bone drives. where: from x, |y| and z, how free the skin is there and which points count at all."""
    import poses
    me, up, n = body.data, arm.get("up", 0), len(body.data.vertices); get = lambda x: (lambda a: (x.foreach_get("co", a), a.reshape(-1, 3).astype(np.float64))[1])(np.empty(n * 3, np.float32)); ramp = lambda a, b, q: (lambda t: t * t * (3 - 2 * t))(np.clip((q - a) / (b - a), 0, 1)); flat = lambda q: q.astype(np.float32).ravel()
    all_ = get(me.shape_keys.key_blocks[0].data); free, near = where(all_[:, 0], np.abs(all_[:, 1]), all_[:, 2] - up, ramp); near = np.flatnonzero(near); poses.rest(); act(); probe = body.shape_key_add(name="probe", from_mix=False); probe.value = 1.
    def now(): g = bpy.context.evaluated_depsgraph_get(); g.update(); return get(body.evaluated_get(g).data.vertices)[near]
    p = now(); A = np.empty((len(near), 3, 3))                           # how every point is turned in that pose, felt out by pushing all of them a little along each axis
    for k in range(3): probe.data.foreach_set("co", flat(all_ + .01 * np.eye(3)[k])); me.update(); A[:, :, k] = (now() - p) / .01
    body.shape_key_remove(probe); poses.rest(); v, free = all_[near], free[near]
    # a coarse net of that skin: one knot for every little box, joined to the next where the skin is
    _, at = np.unique(np.floor(v / size).astype(np.int64) @ np.array((1, 4096, 4096 ** 2)), return_inverse=True); at = at.ravel(); m = at.max() + 1; mean = lambda q: np.stack([np.bincount(at, c, m) for c in q.T], 1) / np.bincount(at, minlength=m)[:, None]; r, t, f = mean(v), mean(p), mean(free[:, None])[:, 0]
    back = np.full(n, -1); back[near] = at; e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); e = back[e.reshape(-1, 2)]; e = e[(e >= 0).all(1) & (e[:, 0] != e[:, 1])]; W = np.zeros((m, m)); W[e[:, 0], e[:, 1]] = W[e[:, 1], e[:, 0]] = 1; W *= size / np.maximum(np.linalg.norm(r[:, None] - r[None], axis=2), size / 2); L = np.diag(W.sum(1)) - W
    hold = np.diag(30 * (1 - ramp(0, 1, f)) ** 2); T = np.linalg.solve(L + bend / size ** 2 * L @ L + hold, hold @ t); turn = np.empty((m, 3, 3))      # tight like a skin, a little stiff like clay, held where it is not free
    for i in range(m): j = np.flatnonzero(W[i]); j = np.union1d(np.flatnonzero(W[j].any(0)), [i]); U, _, Vt = np.linalg.svd((r[j] - r[i]).T @ (T[j] - T[i])); turn[i] = Vt.T @ np.diag((1, 1, np.sign(np.linalg.det(U @ Vt)) or 1)) @ U.T
    move = np.zeros((n, 3)); some = np.flatnonzero(free > 1e-3)
    for part in np.array_split(some, len(some) // 20000 + 1):
        d = np.linalg.norm(v[part][:, None] - r[None], axis=2); c = np.argpartition(d, 9, 1)[:, :9]; d = np.take_along_axis(d, c, 1); w = np.clip(1 - d / d.max(1, keepdims=True), 0, 1) ** 2; w /= w.sum(1, keepdims=True); q = (w[:, :, None] * (T[c] + np.einsum("abij,abj->abi", turn[c], v[part][:, None] - r[c]))).sum(1)
        move[near[part]] = np.linalg.solve(A[part], ((q - p[part]) * ramp(0, .35, free[part])[:, None])[:, :, None])[:, :, 0]
    s = body.shape_key_add(name=key, from_mix=False); s.data.foreach_set("co", flat(all_ + move)); s.slider_min, s.slider_max, s.value = -.5, 1.4, 0.; print("taut", key, m, "knots", len(some), "points, moved at most", float(np.linalg.norm(move, axis=1).max().round(3)), flush=True)


def smooth_over(body, arm):
    """The two folds of the one that sits: under the chin when the jaw swings down into the throat, and in the nape when the head goes back."""
    import poses
    taut(body, arm, "nape", lambda x, y, z, ramp: (ramp(.42, .32, x) * ramp(.945, .885, z) * ramp(.50, .60, z) * ramp(-.10, .0, x) * ramp(.60, .72, z + .55 * (.36 - x)), (x < .48) & (x > -.16) & (z > .44)), lambda: (poses.yawn(), arm.pose.bones["jaw"].matrix_basis.identity()), .022); driven(body, arm, "min({a} / 14.4, 1.3)", "nape", "head", 1)
    taut(body, arm, "throat", lambda x, y, z, ramp: (ramp(.605, .545, x) * ramp(.735, .665, z) * ramp(.26, .42, z) * ramp(.20, .30, x), (x > .16) & (z > .24) & (z < .77) & ~((y < .075) & (x < .60) & (z > .672))), poses.yawn); driven(body, arm, f"pow({{a}} / {WIDE}, 1.3)", "throat")


def rig(out):
    d = out["form"]; body = out["body"]; f = np.load(RAW / "face.npz"); sc = bpy.context.scene; bones = layout(d)
    a = bpy.data.armatures.new("Gravy bones"); arm = bpy.data.objects.new("Gravy bones", a); sc.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm; arm.select_set(True); bpy.ops.object.mode_set(mode="EDIT")
    for k, (p, q, up, skin) in bones.items(): b = a.edit_bones.new(k); b.head, b.tail = p, q; b.use_deform = skin; b.align_roll((0, 0, 1) if abs((Vector(q) - Vector(p)).normalized().z) < .8 else (1, 0, 0))
    for k, (_, _, up, _) in bones.items():
        if up: a.edit_bones[k].parent = a.edit_bones[up]
    for end in ("hand.L", "hand.R", "foot.L", "foot.R"):                # a hand or a foot with a goal stays where its goal is
        goal = end.replace(".", " goal.")
        if goal in bones and end in bones: a.edit_bones[end].parent = a.edit_bones[goal]
    bpy.ops.object.mode_set(mode="OBJECT"); carry(body, arm, bones, f["jaw"], d)
    for k in ("jaw", "ear.L", "ear.R"): a.bones[k].use_deform = True
    body.shape_key_add(name="Basis"); body.data.attributes["rest_position"].data.foreach_set("vector", f["grain"].ravel()); rest = np.empty(len(body.data.vertices) * 3, np.float32); body.data.vertices.foreach_get("co", rest)
    for k, m in zip(f["names"], f["move"]): s = body.shape_key_add(name=str(k)); s.data.foreach_set("co", rest + m.ravel()); s.slider_min, s.slider_max, s.value = -.5, 1.2, 0.
    body.parent = arm; m = body.modifiers.new("Bones", "ARMATURE"); m.object = arm; m.use_deform_preserve_volume = True
    hold = [(x, "eye" + k) for x, k in zip(out["eyes"], (".L", ".R"))] + mouth(d); out["mouth"] = [x for x, _ in hold[2:]]; hold += [(x, "head") for x in out["glints"]]
    for x, bone in hold: w = x.matrix_world.copy() if x.matrix_world != Matrix() else x.matrix_basis.copy(); x.parent = arm; x.parent_type = "BONE"; x.parent_bone = bone; b = a.bones[bone]; x.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted(); x.matrix_basis = w
    driven(body, arm, f"pow({{a}} / {WIDE}, 1.3)"); driven(body, arm, f"min({{a}} / {BITE}, 1) * clamp((50 - {{a}}) / 30)", "bite"); driven(body, arm, "clamp({a} / 2.5) * clamp((50 - {a}) / 30)", "press")
    for x in out["mouth"]: driven(x, arm, "clamp(({a} - 2.8) / .8) * min(.78 + .03 * max({a} - 7, 0), 1)" if " up " in x.name else "clamp(({a} - 8) / 20)" if " low " in x.name else f"pow({{a}} / {WIDE}, 1.3)")      # the two big ones are not seen until there is room for them, then at once as big as they are, down to the lower lip; the lower ones later
    P = arm.pose.bones
    for low, goal in ((low + k, goal + k) for k in (".L", ".R") for low, goal in (("forearm", "hand goal"), ("shin", "foot goal"))):
        if low in bones and goal in bones: c = P[low].constraints.new("IK"); c.target = arm; c.subtarget = goal; c.chain_count = 2
    for b in P: b.rotation_mode = "XYZ" if b.name.split(".")[0] not in ("thigh", "arm", "shin", "forearm") else "QUATERNION"
    if SIT:
        for k in {"arm.L", "arm.R", "forearm.L", "forearm.R"} & set(bones): P[k].ik_stretch = .05      # his arms are nearly straight: when he sits up they give a hair instead of letting go of the hand
    else:
        for k in ("arm", "forearm", "thigh", "shin"): P[k + ".L"].ik_stretch = P[k + ".R"].ik_stretch = .5      # a thick leg of clay that is picked up gets a little shorter; one that only folds pushes its elbow far back and creases the ribs
    arm.show_in_front = True; arm["body"] = LIKE; out["arm"] = arm
    if SIT: own_bones("folds", smooth_over if LIKE == "sitting" else lambda *_: None)(body, arm)      # another body can say itself where its skin has to be stretched over: folds(body, arm), with taut() and driven()
    return out
