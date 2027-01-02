# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Does anything on Scrappy go through anything else? No object clipping: that is a rule of the house, and check.py, which looks at whole things, cannot see it inside a puppet.

    Blender -b --factory-startup --python fit.py [-- every first]      every: one picture of his round in so many, 6 if it is left out; first: where to begin, so that four of them can share the work

Takes every pose of his round (act.py) and the one on the slide. His cables may touch what they lie on, never dip into it; no arm may stand in the drum, the head, the fork or another arm. Prints the worst place of every pair, and where nothing is wrong, one line that says so.
What belongs inside something else is listed in SEATS: a rod in its socket, an eye between its cheeks."""
import os, sys
import bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); bpy.ops.wm.read_factory_settings(use_empty=True)
import kit as k, stuff as s
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; EVERY, FIRST = (int(a[0]) if a else 6), (int(a[1]) if len(a) > 1 else 0); s.FINE[0] = s.RELIEF[0] = False
import act, scrappy
THICK, TOUCH = .0062, .0016                                                 # a cable, and how deep one thing may press into another before it is a fault: cloth on metal gives a little
SEATS = ("cable ear", "plug of the cable", "gland", "cable tie")            # what a cable goes through on purpose
JOINTS = {("arm", "fork of the arm"), ("fork of the arm", "tongue"), ("body", "tongue"), ("arm", "forearm"), ("forearm", "hand"), ("fork", "wheel"), ("body", "fork"), ("body", "head")}      # these hang together; each pair was made to turn in the other


class Part:
    """One thing of his, closed: how far a point is from it, below zero inside."""
    def __init__(me, obs):
        V, F, n = [], [], 0; me.names = []
        for o in obs: q = o.data; v = np.empty(len(q.vertices) * 3, np.float32); q.vertices.foreach_get("co", v); q.calc_loop_triangles(); t = np.empty(len(q.loop_triangles) * 3, np.int32); q.loop_triangles.foreach_get("vertices", t); V.append(v.reshape(-1, 3) @ np.array(o.matrix_basis)[:3, :3].T + np.array(o.matrix_basis)[:3, 3]); F.append(t.reshape(-1, 3) + n); n += len(V[-1])
        me.v, me.t = np.concatenate(V), np.concatenate(F); me.tree = BVHTree.FromPolygons(me.v.tolist(), me.t.tolist()); me.lo, me.hi = me.v.min(0), me.v.max(0)
    def deep(me, p):
        """Inside when a line in most directions leaves it an odd number of times."""
        h = me.tree.find_nearest(p)
        if h[0] is None: return 9.
        odd = 0
        for d in (Vector((.31, .52, .795)), Vector((-.63, .21, .748)), Vector((.11, -.83, .547))):
            q, n = p.copy(), 0
            for _ in range(40):
                r = me.tree.ray_cast(q, d)
                if r[0] is None: break
                n += 1; q = r[0] + d * 1e-5
            odd += n % 2
        return -h[3] if odd >= 2 else h[3]


scrappy.parts(); [scrappy.face_part(q) for q in ("glad",)]; KIT = {}
for name, col in k._props.items():
    if not name.startswith(("scrappy", "double", "empty")): continue
    obs = [o for o in (col.objects if hasattr(col, "objects") else bpy.data.collections[name].objects) if o.type == "MESH"]; kinds = {}
    for o in obs: kinds.setdefault(o.name.split(".")[0], []).append(o)
    KIT[name] = {n: Part(q) for n, q in kinds.items()}
short = lambda n: n[8:].split(",")[0] if n.startswith("scrappy") else "plate"; worst = {}
def note(pair, deep, where, at, own=None):
    if deep > worst.get(pair, (TOUCH,))[0]: worst[pair] = (deep, where, " ".join(str(round(1000 * q)) for q in at) + ("" if own is None else ", in its own measure " + " ".join(str(round(1000 * q)) for q in own)))
def line(P):                                                                # the cable as it is drawn, a point every 3 mm
    P = np.array(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; u = np.arange(0, d[-1], .003); return np.stack([np.interp(u, d, P[:, j]) for j in range(3)], 1)
def check(parts, cables, where, plates=()):
    parts = [(n if not n.startswith("scrappy head") else "scrappy head, glad", M) for n, M in parts] + list(plates); inv = [(n, M.inverted(), KIT[n]) for n, M in parts]; L = [line(scrappy.cable_line(i, U, F)) for i, (U, F) in enumerate(cables)]
    for i, C in enumerate(L):
        for n, I, bits in inv:
            Q = C @ np.array(I)[:3, :3].T + np.array(I)[:3, 3]
            for bit, p in bits.items():
                if bit.startswith(SEATS): continue
                for j in np.flatnonzero(((Q > p.lo - THICK) & (Q < p.hi + THICK)).all(1)): d = p.deep(Vector(Q[j])); d < THICK and note((f"cable {i}", f"{short(n)}: {bit}"), THICK - d, where, C[j])
        for m in range(i): D = np.linalg.norm(C[:, None] - L[m][None], axis=2); j = np.unravel_index(D.argmin(), D.shape); note((f"cable {i}", f"cable {m}"), 2 * THICK - D[j], where, C[j[0]])
    for x, (n, M) in enumerate(parts):
        for y, (m, N) in enumerate(parts):
            same = (4 <= x < 24 and 4 <= y < 24 and (x - 4) // 5 == (y - 4) // 5); pair = (short(n), short(m))
            if x == y or (x > 23 and y > 23) or ((pair in JOINTS or pair[::-1] in JOINTS) and (same or x < 4 or y < 4)): continue
            G = np.array(N.inverted() @ M)
            for bit, p in KIT[n].items():
                lo, hi = (f(q.lo if f is np.min else q.hi for q in KIT[m].values()) if 0 else f(np.array([q.lo if f is np.min else q.hi for q in KIT[m].values()]), axis=0) for f in (np.min, np.max)); V = p.v[:: max(1, len(p.v) // 160)] @ G[:3, :3].T + G[:3, 3]
                for v in V[((V > lo) & (V < hi)).all(1)]:
                    for cit, q in KIT[m].items():
                        if ((v > q.lo) & (v < q.hi)).all(): d = q.deep(Vector(v)); d < 0 and note((f"{short(n)} {(x - 4) // 5 if 3 < x < 24 else ''}: {bit}", f"{short(m)} {(y - 4) // 5 if 3 < y < 24 else ''}: {cit}"), -d, where, np.array(N)[:3, :3] @ v + np.array(N)[:3, 3], v)
for big, name in ((1., "the slide"), (1.25, "the slide, big")): spec, _ = scrappy.serving(big); check(*scrappy.solve(**spec), name, [("double on a plate", Matrix.Translation(_) @ Matrix.Scale(big, 4))])
n = act.made()["n"]
for i in range(FIRST, n, EVERY): f = act.frame(i); I = f["body"].inverted(); check([(m, I @ M) for m, M in f["parts"]], [(I @ U, I @ F) for U, F in f["cables"]], f"picture {i}", [(m, I @ M @ Matrix.Scale(act.BIG, 4)) for m, M in f["plates"]])
for (p, q), (d, where, at) in sorted(worst.items(), key=lambda q: -q[1][0]): print(f"FIT {1000 * d:5.1f} mm  {p}  in  {q}   {where}  at {at}")
print("FIT", f"{len(worst)} pairs to look at" if worst else f"nothing goes through anything, in {len(range(FIRST, n, EVERY)) + 2} poses")
