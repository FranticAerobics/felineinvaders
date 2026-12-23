# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Step 6: how open every point is to the room around it (0 closed in, 1 free). Blender -b --factory-startup --python bake.py"""
import glob, os, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import place
# Things that move are looked at one by one: what a cat hides from its neighbour would stay behind as a smudge as soon as it hops. The shade of the words on what stands behind them is made on the page (logo.js).
GROUP = lambda n: "disc" if n[:4] in ("disc", "star") else "beam" if n == "beam" else "ufo" if n[:4] in ("ufo_", "lamp") or n == "back_ufo" else n if n[:4] in ("top_", "low_") else "words" if n == "back_letters" else "lime" if "lime" in n else "cyan"
WHITE = lambda n: n.endswith(("eye_l", "eye_r"))
files = sorted(glob.glob("page/*.npz")); D_ = {os.path.basename(f)[:-4]: np.load(f) for f in files}; D_ = {n: (d["p"].astype(float), d["f"].astype(int)) for n, d in D_.items()}
def tree(who):
    """who: (name, how far it is lifted) of every body that can stand in the way"""
    V, F, b = [], [], 0
    for n, up in who: p, f = D_[n]; V += (p + [0, 0, up]).tolist(); F += (f + b).tolist(); b += len(p)
    return BVHTree.FromPolygons(V, F, all_triangles=True)
T_, LIFT = {}, 14.
def around(n):
    g = GROUP(n); 
    if g not in T_:
        letters = [k for k in D_ if k[:4] in ("top_", "low_")]
        who = [(n, 0), ("back_letters", -LIFT)] if g == n and n[:4] in ("top_", "low_") else [("back_letters", 0)] + [(k, LIFT) for k in letters] if g == "words" else [(k, 0) for k in D_ if GROUP(k) == g and not WHITE(k)]; T_[g] = tree(who)      # a letter as if it were on the move already; an eye without its white, which goes when the cat blinks
    return T_[g]
R = 96; k = np.arange(R) + .5; r = np.sqrt(k / R); a = np.pi * (1 + 5 ** .5) * k; disk = np.c_[r * np.cos(a), r * np.sin(a), np.sqrt(np.maximum(0, 1 - k / R))]; out = {}
for f in files:
    d = np.load(f); n = os.path.basename(f)[:-4]; p, nn = d["p"].astype(float), d["n"].astype(float); ao = np.ones(len(p)); T = around(n)
    if n == "beam": out[n] = ao.astype(np.float32); continue
    # a point on an edge that goes down looks along the edge as well as up: move it a little off the surface
    up = np.where(np.abs(nn[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]]); t = np.cross(up, nn); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); s = np.cross(nn, t); o = p + nn * .9
    for i in range(len(p)):
        D = disk @ np.array([t[i], s[i], nn[i]]); q = Vector(o[i]); hit = 0
        for _ in range(4):                                                         # a point that sits inside another piece: look from where the surface comes out of it
            h = T.ray_cast(q, Vector((0, 0, 1)), 200.)
            if h[0] is None or h[1].z < .2: break
            q = h[0] + Vector((0, 0, .8))
        for w in D.tolist():
            h = T.ray_cast(q, w, 420.)
            if h[0] is not None: hit += 1. - .35 * min(h[3] / 420., 1.)
        ao[i] = 1 - hit / R
    out[n] = ao.astype(np.float32); print("AO", n, len(p), ao.min().round(2), ao.mean().round(2), flush=True)
np.savez("ao.npz", **out)
