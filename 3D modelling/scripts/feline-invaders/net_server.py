# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Lays triangles over points and lines (Blender's own constrained Delaunay), for page.py. Blender -b --factory-startup --python net_server.py -- <socket>"""
import io, os, socket, struct, sys
import numpy as np
from mathutils import Vector, geometry
path = sys.argv[-1]; s = socket.socket(socket.AF_UNIX); s.bind(path); s.listen(32)
def take(c, n):
    b = b""
    while len(b) < n:
        d = c.recv(min(1 << 20, n - len(b)))
        if not d: return b
        b += d
    return b
while True:
    c, _ = s.accept(); h = take(c, 8); n = struct.unpack("<Q", h)[0] if len(h) == 8 else 0
    if not n: c.close(); break
    d = np.load(io.BytesIO(take(c, n))); V, E, F, ov, _, _ = geometry.delaunay_2d_cdt([Vector(p) for p in d["p"].tolist()], [tuple(e) for e in d["e"].tolist()], [], 0, 1e-6)
    o = io.BytesIO(); np.savez(o, p=np.array([tuple(v) for v in V], float), f=np.array(F, np.int32).reshape(-1, 3), o=np.array([x[0] if x else -1 for x in ov], np.int32)); o = o.getvalue(); c.sendall(struct.pack("<Q", len(o)) + o); c.close()
os.remove(path)
