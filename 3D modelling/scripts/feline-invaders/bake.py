"""Step 6: how open every point is to the room around it (0 closed in, 1 free). Blender -b --factory-startup --python bake.py"""
import glob, os, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import place
files = sorted(glob.glob("page/*.npz")); V, F, own, b = [], [], [], 0
for f in files:
    d = np.load(f); n = os.path.basename(f)[:-4]
    if n != "beam": F += (d["f"] + b).tolist(); own += [n] * len(d["f"])
    V += d["p"].tolist(); b += len(d["p"])
T = BVHTree.FromPolygons(V, F, all_triangles=True); R = 96; k = np.arange(R) + .5; r = np.sqrt(k / R); a = np.pi * (1 + 5 ** .5) * k; disk = np.c_[r * np.cos(a), r * np.sin(a), np.sqrt(np.maximum(0, 1 - k / R))]; out = {}
for f in files:
    d = np.load(f); n = os.path.basename(f)[:-4]; p, nn = d["p"].astype(float), d["n"].astype(float); ao = np.empty(len(p))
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
