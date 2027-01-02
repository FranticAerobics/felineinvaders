# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""What moves in the finished house, for clip.py and shot.py: Scrappy on his round (act.py), the swing door he goes through, and Gravy, who breathes in his sleep. The browser does the same things live (models/pub/walk/scrappy.js, full.js, pub.js); the numbers here are the same as there."""
import math
import bpy, numpy as np
from mathutils import Matrix, Vector
import kit as k, stuff as s, act, scrappy
from plan import BED


class Stage:
    """Scrappy as a puppet: a copy of every part, moved from picture to picture. He takes the place of the one who stands at the grill."""
    def __init__(me, light=False):
        k.LIGHT, k.SIMPLE = light, False; s.FINE[0] = True; s.RELIEF[0] = not light; me.leaf = [o for o in bpy.context.scene.objects if o.get("leaf") and abs(o["leaf"][0] - act.DOOR[0]) < .6 and abs(o["leaf"][1] - act.DOOR[1]) < .2]; me.rest = {o.name: o.matrix_world.copy() for o in me.leaf}
        [bpy.data.objects.remove(o) for o in list(bpy.data.collections["Scrappy"].objects)]; k.room("Scrappy"); scrappy.parts(); [scrappy.face_part(q) for q in ("glad", "looks", "asks", "loves", "thinks", "blinks")]; me.round = act.made(); me.pool, me.lines = {}, []

    def door(me, a):
        for o in me.leaf: h = Vector(o["leaf"][:3]); o.matrix_world = k.T(*h) @ k.rot(a) @ k.T(*-h) @ me.rest[o.name]

    def show(me, i):
        """Picture i of his round, twelve a second."""
        f = act.frame(i % me.round["n"]); used = {}; me.door(f["door"]); k.room("Scrappy")
        for n, Q in f["parts"] + f["plates"]:
            j = used[n] = used.get(n, -1) + 1
            if (n, j) not in me.pool: me.pool[n, j] = k.place(n); me.pool[n, j].name = f"{n} #{j}"
            me.pool[n, j].matrix_world = Q @ (Matrix.Scale(act.BIG, 4) if "plate" in n else Matrix())
        for (n, j), o in me.pool.items(): o.hide_render = o.hide_viewport = j > used.get(n, -1)
        for c, (U, F) in enumerate(f["cables"]):
            P = [tuple(q) for q in scrappy.cable_line(c, U, F, f["body"])]; o = k.pipe("arm cable", P, .0062, scrappy.brown(), None, steps=12, sides=10 if k.LIGHT else 16)
            if len(me.lines) <= c: me.lines.append(o)
            else: old = me.lines[c].data; me.lines[c].data = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(old)
        return f


def breath(t):
    """How full he is at the second t: in, a moment's rest, out, a longer one. Every now and then a deep one."""
    n = math.floor(t / 4.1); u = t / 4.1 - n; e = lambda x: x * x * (3 - 2 * x); return (1.55 if n % 9 == 7 else .92 + .08 * math.sin(n * 2.1)) * (e(u / .36) if u < .36 else 1 if u < .42 else 1 - e((u - .42) / .42) ** .8 if u < .84 else 0)


_rest = {}


def breathe(t):
    """Gravy at the second t. His model is not touched: every corner goes out a little from where it was, his ribs first, his belly a moment later, his head hardly at all, and what touches the basket stays."""
    host = bpy.data.objects.get("Gravy, asleep")
    if not host or not host.instance_collection: return
    full = breath(t), breath(t - .30), breath(t - .55); smooth = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
    for o in host.instance_collection.all_objects:
        if o.type != "MESH": continue
        M = np.array(host.matrix_world @ o.matrix_world)
        if o.name not in _rest:
            v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); p = (v @ M[:3, :3].T + M[:3, 3]).astype(np.float32); e, a = np.array((.975, -.222), np.float32), np.array((.222, .975), np.float32); q = p[:, :2] - np.array(BED, np.float32) + np.array((.02, -.04), np.float32); l, w = q @ e, q @ a; up = smooth(.15, .36, p[:, 2])
            out = np.stack([a[0] * w, a[1] * w, p[:, 2] - .22 + 1e-4], 1); out /= np.linalg.norm(out, axis=1, keepdims=True); I = np.linalg.inv(M[:3, :3]).T; ribs, belly, head = np.exp(-((l - .05) / .24) ** 2) * up, np.exp(-((l + .21) / .17) ** 2) * up, smooth(.24, .52, l)
            _rest[o.name] = v, (out * (ribs * .019)[:, None]) @ I, (out * (belly * .012)[:, None]) @ I, (head[:, None] * np.array((e[0] * .003, e[1] * .003, .0035))) @ I
        v, *D = _rest[o.name]; o.data.vertices.foreach_set("co", (v + sum(d * f for d, f in zip(D, full))).astype(np.float32).ravel()); o.data.update()
