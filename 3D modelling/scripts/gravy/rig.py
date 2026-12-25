# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Bones for Gravy: a skeleton under the skin, feet that stay on the ground, a head that looks, a jaw that opens on real teeth, and the face as sliders on the skin."""
import math
import bpy, numpy as np
from mathutils import Matrix, Vector
from pathlib import Path

RAW = Path(__file__).resolve().parents[2] / "models" / "gravy" / "raw"


def layout(d):
    """name: (from, to, parent, does it carry skin)."""
    mid, front = float(d["mouth"][1]), float(d["mouth"][2]); ear = d["ear"]
    b = {"root": ((-.15, 0, 0), (.15, 0, 0), None, False), "hips": ((-.28, 0, .60), (-.50, 0, .60), "root", True), "belly": ((-.28, 0, .60), (-.08, 0, .605), "hips", True), "chest": ((-.08, 0, .605), (.13, 0, .62), "belly", True),
         "neck": ((.13, 0, .62), (.28, 0, .74), "chest", True), "head": ((.28, 0, .74), (.60, 0, .88), "neck", True), "jaw": ((.405, 0, .755), (front - .005, 0, mid - .022), "head", False), "tongue": ((front - .135, 0, mid - .020), (front - .035, 0, mid - .018), "jaw", False)}
    for s, k in ((1, ".L"), (-1, ".R")):
        e = d["eyes"][0 if s > 0 else 1]; out = np.array(d["turn"][0 if s > 0 else 1][2])
        b.update({"ear" + k: ((ear[0], s * (ear[1] - .012), ear[2] - .062), (ear[0] - .01, s * (ear[1] + .012), ear[2] + .048), "head", False), "eye" + k: (tuple(e), tuple(e + out * .06), "head", False),
                  "arm" + k: ((.075, s * .150, .47), (.022, s * .136, .275), "chest", True), "forearm" + k: ((.022, s * .136, .275), (.055, s * .122, .080), "arm" + k, True), "hand" + k: ((.055, s * .122, .080), (.165, s * .122, .020), None, True), "hand goal" + k: ((.055, s * .122, .080), (.055, s * .122, .180), "root", False),
                  "thigh" + k: ((-.455, s * .115, .46), (-.458, s * .134, .285), "hips", True), "shin" + k: ((-.458, s * .134, .285), (-.518, s * .138, .080), "thigh" + k, True), "foot" + k: ((-.518, s * .138, .080), (-.385, s * .138, .020), None, True), "foot goal" + k: ((-.518, s * .138, .080), (-.518, s * .138, .180), "root", False)})
    b["look"] = ((1.5, 0, .93), (1.5, 0, 1.03), "root", False); return b


def carry(body, arm, bones, jaw, d):
    """How much of each bone every point of the skin follows: heat that spreads from the bones through a plain copy of the body, then handed over."""
    sc = bpy.context.scene; me = body.data; q = body.copy(); q.data = me.copy(); q.name = "plain"; q.modifiers.clear(); sc.collection.objects.link(q)
    for o in bpy.context.selected_objects: o.select_set(False)
    bpy.context.view_layer.objects.active = q; q.select_set(True); m = q.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .011; bpy.ops.object.modifier_apply(modifier="r"); arm.select_set(True); bpy.context.view_layer.objects.active = arm; bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    names = [g.name for g in q.vertex_groups]; W = np.zeros((len(q.data.vertices), len(names)), np.float32)
    for i, v in enumerate(q.data.vertices):
        for g in v.groups: W[i, g.group] = g.weight
    e = np.empty(len(q.data.edges) * 2, np.int32); q.data.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); n = np.bincount(e.ravel(), minlength=len(W))[:, None].clip(1); print("bones with skin", len(names), "bare points", int((W.sum(1) < .01).sum()))
    for _ in range(14):                                                 # he is soft: every joint gives over a wide stretch
        s = np.zeros_like(W); np.add.at(s, e[:, 0], W[e[:, 1]]); np.add.at(s, e[:, 1], W[e[:, 0]]); W = .5 * W + .5 * s / n
    co = np.empty(len(q.data.vertices) * 3, np.float32); q.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    # nearest few points of the plain copy, found through a grid of boxes
    from mathutils.kdtree import KDTree
    t = KDTree(len(co)); [t.insert(c, i) for i, c in enumerate(co)]; t.balance(); full = np.zeros((len(v), len(names)), np.float32)
    for i, c in enumerate(v): near = t.find_n(c, 5); w = np.array([1 / (x[2] ** 2 + 1e-6) for x in near]); full[i] = (W[[x[1] for x in near]] * (w / w.sum())[:, None]).sum(0)
    bpy.data.objects.remove(q); full = np.maximum(full - .004, 0); full /= full.sum(1, keepdims=True).clip(1e-6); at = {k: i for i, k in enumerate(names)}; own = {k: full[:, i].copy() for k, i in at.items()}
    skull = np.clip((v[:, 0] - .30) / .12, 0, 1) * np.clip((v[:, 2] - .62) / .06, 0, 1); skull = skull * skull * (3 - 2 * skull)                                                                                  # the head is bone: it does not bend
    for k in own: own[k] = own[k] * (1 - skull) + (skull if k == "head" else 0)
    leaf = np.load(RAW / "paint.npz")["ear"]; J = jaw * np.clip(own["head"] + own["neck"], 0, 1); ears = {}
    for s, k in ((1, ".L"), (-1, ".R")):
        r = np.array(bones["ear" + k][0]); top = np.array(bones["ear" + k][1]); h = ((v - r) @ (top - r)) / ((top - r) @ (top - r)); w = np.clip((h + .05) / .45, 0, 1); ears["ear" + k] = w * w * (3 - 2 * w) * leaf * (v[:, 1] * s > 0)
    rest = 1 - J - ears["ear.L"] - ears["ear.R"]
    for k in own: own[k] = own[k] * rest.clip(0, 1)
    own.update(jaw=J, **ears)
    for k, w in own.items():
        g = body.vertex_groups.new(name=k); keep = np.flatnonzero(w > .002); val = np.round(w[keep], 3); order = np.argsort(val); keep, val = keep[order], val[order]; cuts = np.flatnonzero(np.diff(val)) + 1
        for ids, x in zip(np.split(keep, cuts), val[np.r_[0, cuts]] if len(val) else []): g.add(ids.tolist(), float(x), "REPLACE")


def tooth(name, at, long, wide, deep, bow, mat, up):
    """A long front tooth like a chisel, bent backwards a little, worn at the edge."""
    U, V = 20, 14; r = np.random.default_rng(abs(hash(name)) % 999); vs, fs = [], []
    for j in range(V + 1):
        h = j / V; w = wide * (1 - .10 * h) * (1 if h < .96 else .93); t = deep * (1 - .72 * h ** 3)
        for i in range(U): a = 2 * math.pi * i / U; c, s = math.cos(a), math.sin(a); vs.append((t * math.copysign(abs(c) ** .7, c) - bow * h * h - (.25 * deep * h ** 4), w * math.copysign(abs(s) ** .55, s), (1 if up else -1) * long * h))
    for j in range(V):
        for i in range(U): k = (i + 1) % U; fs.append((j * U + i, j * U + k, (j + 1) * U + k, (j + 1) * U + i))
    fs += [tuple(range(U)), tuple(V * U + i for i in range(U))]; me = bpy.data.meshes.new(name); me.from_pydata([(x + at[0], y + at[1], z + at[2]) for x, y, z in vs], [], fs); me.shade_smooth(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
    import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); return o


def plain(name, colour, rough, sss=0., coat=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*colour, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (.008, .003, .002); b.inputs["Subsurface Scale"].default_value = 1.; b.inputs["Coat Weight"].default_value = coat; return m


def mouth(d):
    mid, front = float(d["mouth"][1]), float(d["mouth"][2]); enamel = plain("Gravy teeth", (.62, .43, .20), .28, .25, .4); gum = plain("Gravy tongue", (.30, .125, .11), .36, .35, .5); out = []
    for y, dz, tilt in ((.0068, 0, .02), (-.0066, .0012, -.03)):      # one hangs a little lower than the other
        out.append((tooth(f"Gravy tooth up {y > 0}", (front - .040, y, mid + .031 + dz), .0300, .0061, .0052, .005, enamel, False), "head")); out.append((tooth(f"Gravy tooth low {y > 0}", (front - .0775, y * .86, mid - .036 + dz), .0310, .0050, .0046, -.003, enamel, True), "jaw"))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=1); t = bpy.context.object; t.name = "Gravy tongue"; t.data.shade_smooth(); t.data.materials.append(gum); c = np.array([v.co[:] for v in t.data.vertices]); c = c * (.046, .024, .0095); c[:, 2] -= .0045 * np.exp(-(c[:, 1] / .005) ** 2) * (c[:, 2] > 0); c[:, 2] += .010 * np.clip((c[:, 0] + .01) / .06, 0, 1) ** 2; t.data.vertices.foreach_set("co", (c + (front - .112, 0, mid - .0265)).astype(np.float32).ravel()); out.append((t, "tongue")); return out


def rig(out):
    d = out["form"]; body = out["body"]; f = np.load(RAW / "face.npz"); sc = bpy.context.scene; bones = layout(d)
    a = bpy.data.armatures.new("Gravy bones"); arm = bpy.data.objects.new("Gravy bones", a); sc.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm; arm.select_set(True); bpy.ops.object.mode_set(mode="EDIT")
    for k, (p, q, up, skin) in bones.items(): b = a.edit_bones.new(k); b.head, b.tail = p, q; b.use_deform = skin; b.align_roll((0, 0, 1) if abs((Vector(q) - Vector(p)).normalized().z) < .8 else (1, 0, 0))
    for k, (_, _, up, _) in bones.items():
        if up: a.edit_bones[k].parent = a.edit_bones[up]
    for k in (".L", ".R"): a.edit_bones["hand" + k].parent = a.edit_bones["hand goal" + k]; a.edit_bones["foot" + k].parent = a.edit_bones["foot goal" + k]
    bpy.ops.object.mode_set(mode="OBJECT"); carry(body, arm, bones, f["jaw"], d)
    for k in ("jaw", "ear.L", "ear.R"): a.bones[k].use_deform = True
    body.shape_key_add(name="Basis"); rest = np.empty(len(body.data.vertices) * 3, np.float32); body.data.vertices.foreach_get("co", rest)
    for k, m in zip(f["names"], f["move"]): s = body.shape_key_add(name=str(k)); s.data.foreach_set("co", rest + m.ravel()); s.slider_min, s.slider_max, s.value = -.5, 1.2, 0.
    body.parent = arm; m = body.modifiers.new("Bones", "ARMATURE"); m.object = arm; m.use_deform_preserve_volume = True
    hold = [(x, "eye" + k) for x, k in zip(out["eyes"], (".L", ".R"))] + mouth(d); out["mouth"] = [x for x, _ in hold[2:]]; hold += [(x, "head") for x in out["tears"] + out["glints"]]
    for x, bone in hold: w = x.matrix_world.copy() if x.matrix_world != Matrix() else x.matrix_basis.copy(); x.parent = arm; x.parent_type = "BONE"; x.parent_bone = bone; b = a.bones[bone]; x.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted(); x.matrix_basis = w
    P = arm.pose.bones
    for k in (".L", ".R"):
        for low, goal in (("forearm", "hand goal"), ("shin", "foot goal")): c = P[low + k].constraints.new("IK"); c.target = arm; c.subtarget = goal + k; c.chain_count = 2
    for b in P: b.rotation_mode = "XYZ" if b.name.split(".")[0] not in ("thigh", "arm", "shin", "forearm") else "QUATERNION"
    arm.show_in_front = True; out["arm"] = arm; return out
