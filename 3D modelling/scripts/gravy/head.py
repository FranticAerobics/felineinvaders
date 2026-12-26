"""The form of Gravy's head, taken from his own pictures. TripoSG turned three of them into rough solid heads (picture_to_shape.py, on this machine); here five of those are stood up
the same way, laid over each other and over their own mirror image, and averaged. The strokes of the clay fur, the ears and the nostrils go: form.py makes them properly.

    R=../../../reliaburger/slides/originals; go() { ../../tools/triposg/venv/bin/python ../picture_to_shape.py $R/gravy-$1.webp ../../models/gravy/raw/heads/$1.obj --seed 1 --shapes 2 --fine 8 --box $2; }
    go cart 0,0,640,620; go laptop 790,0,1390,580; go crumbs 640,0,1300,640          # a quarter of an hour; the second cart comes out full of holes and is left out
    ../../tools/venv/bin/python head.py                                              # writes head.npz: how far each spot is from his skin, one half of the head
"""
import sys
from pathlib import Path
import numpy as np
from scipy.ndimage import binary_closing, distance_transform_edt, gaussian_filter, label, map_coordinates
from scipy.spatial import cKDTree
HERE = Path(__file__).resolve().parent; FILE = HERE / "head.npz"; HEADS = HERE.parents[1] / "models/gravy/raw/heads"
WHICH = {"cart-1": 4, "crumbs-1": 1, "crumbs-2": 3, "laptop-1": 1, "laptop-2": 1}                     # and how much each one counts
LO, HI, H = np.array([.04, -.30, .44]), np.array([.80, .30, 1.14]), .004; N = np.ceil((HI - LO) / H).astype(int) + 1; UP = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float)


def onto(a, b):
    """The turn, the size and the shift that bring the points a closest to b."""
    ma, mb = a.mean(0), b.mean(0); U, D, V = np.linalg.svd((b - mb).T @ (a - ma)); F = np.diag([1, 1, np.sign(np.linalg.det(U @ V))]); R = U @ F @ V; s = np.trace(np.diag(D) @ F) / ((a - ma) ** 2).sum(); return s, R, mb - s * R @ ma


def settle(p, all_, ref, rounds, keep, r):
    """Moves p (some of the points) and all_ until they lie on ref; the worst ones do not count."""
    T = cKDTree(ref)
    for _ in range(rounds):
        k = r.choice(len(p), min(len(p), 12000), replace=False); d, i = T.query(p[k]); ok = d <= np.quantile(d, keep); s, R, t = onto(p[k][ok], ref[i[ok]]); p = s * p @ R.T + t; all_ = s * all_ @ R.T + t
    d = np.sort(T.query(p)[0]); return p, all_, d[:int(keep * len(d))].mean()


def solid(v, t):
    """Distance to the skin on the grid, below zero inside; the cut neck is closed."""
    i = np.round((np.concatenate([v, v[t].mean(1)]) - LO) / H).astype(int); i = i[((i >= 0) & (i < N)).all(1)]; m = np.zeros(N + 4, bool); m[tuple((i + 2).T)] = 1; m = binary_closing(m, np.ones((3, 3, 3))); m[:, :, :3] = True
    lab, _ = label(~m); out = lab == lab[1, 1, -2]; return ((distance_transform_edt(out) - distance_transform_edt(~out)) * H)[2:-2, 2:-2, 2:-2]


def ball(f, r):
    """What a ball of this size cannot get into goes away: r above zero takes off what sticks out (ears), below zero fills what goes in (nostrils)."""
    s = np.sign(r); g = s * f; core = g < -abs(r); return s * (distance_transform_edt(~core) - distance_transform_edt(core) * (r != 0)) * H - r


def mean():
    from skimage import measure
    import trimesh
    r = np.random.default_rng(1); skin = lambda f: (lambda q: (q[0] + LO, q[1]))(measure.marching_cubes(f, 0, spacing=(H,) * 3)); head = lambda p: (p[:, 0] > .16 + .9 * np.clip(.80 - p[:, 2], 0, 1)) & (p[:, 2] > .60); old = np.load(sys.argv[1])["v"].astype(float) if len(sys.argv) > 1 else skin(load(*[LO[k] + H * np.arange(N[k]) for k in range(3)]))[0]; old = old[head(old)]; M = []
    for name in WHICH:
        m = trimesh.load(HEADS / f"{name}.obj", process=False); v = m.vertices @ UP.T; v = v - v.mean(0); up = v[v[:, 2] > np.quantile(v[:, 2], .30)]; best = None      # not the neck
        for yaw in np.radians(np.arange(0, 360, 20)):
            R = np.array([[np.cos(yaw), -np.sin(yaw), 0], [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]]); s = np.ptp(old[:, 2]) / np.ptp(up[:, 2]) * .95; a = up[r.choice(len(up), 4000)] @ R.T * s; b = v @ R.T * s; move = old.mean(0) - a.mean(0); q = settle(a + move, b + move, old, 25, .75, r)
            if best is None or q[2] < best[1]: best = (q[1], q[2])
        k = best[0][:, 2] > np.quantile(best[0][:, 2], .30); q = settle(best[0][k], best[0], old, 60, .75, r); M.append([q[1], m.faces]); print(f"{name}: off by {100 * q[2]:.2f} from the head before")
    w = np.array(list(WHICH.values()), float); w /= w.sum(); ref = None
    for it in range(5):
        for m in M:
            if ref is not None: k = head(m[0]); m[0] = settle(m[0][k], m[0], ref, 25, .85, r)[1]
        f = np.tensordot(w, np.array([solid(*m) for m in M]), 1); f = (f + f[:, ::-1]) / 2; v = skin(gaussian_filter(f, 1.))[0]; v = v[head(v)]; ref = np.concatenate([v, v * (1, -1, 1)])
    v = skin(gaussian_filter(f, 1.6))[0]; top = v[(np.abs(v[:, 1]) < .04) & (np.abs(v[:, 0] - .38) < .05), 2].max(); chin = v[(np.abs(v[:, 1]) < .04) & (np.abs(v[:, 0] - .58) < .02), 2].min(); s = .389 / (top - chin); move = np.array([.738 - s * v[:, 0].max(), 0, 1.053 - s * top])      # always the same size in the same place: his crown, his chin and the tip of his nose
    for m in M: m[0] = m[0] * s + move
    f = np.tensordot(w, np.array([solid(*m) for m in M]), 1); f = (f + f[:, ::-1]) / 2; print("size", s.round(4), "moved", move.round(4)); return gaussian_filter(f, 1.6)


def main():
    f = mean(); x, y, z = np.meshgrid(*[LO[k] + H * np.arange(N[k]) for k in range(3)], indexing="ij", sparse=True); ay = np.abs(y); soft = lambda a, b, q: (lambda t: t * t * (3 - 2 * t))(np.clip((q - a) / (b - a), 0, 1))
    ears = np.maximum(soft(.125, .085, np.sqrt((x - .295) ** 2 + (ay - .135) ** 2 + (z - 1.035) ** 2)), 0); f = f * (1 - ears) + ball(f, .036) * ears
    nose = soft(.055, .035, np.sqrt((x - .70) ** 2 + (ay - .060) ** 2 + (z - .855) ** 2)); f = f * (1 - nose) + ball(f, -.030) * nose; bridge = soft(.085, .045, np.hypot(x - .545, z - .995)); f = f * (1 - bridge) + gaussian_filter(f, 6) * bridge; f = gaussian_filter(f, 1.4)      # on the bridge of the nose the strokes had left a step
    m = N[1] // 2
    np.savez_compressed(FILE, lo=np.array([LO[0], 0, LO[2]]), step=2 * H, f=np.round(np.clip(f, -.09, .09)[::2, m::2, ::2] / .09 * 32000).astype(np.int16)); print("head.npz", FILE.stat().st_size // 1024, "KB")


def load(x, y, z):
    """How far every spot of a grid is from his head, smoothly; x, y and z are the lines of the grid."""
    d = np.load(FILE); f = d["f"].astype(np.float32) / 32000 * .09; f = np.concatenate([f[:, 1:][:, ::-1], f], 1); lo = d["lo"] - (0, d["step"] * (d["f"].shape[1] - 1), 0); far = 0.
    for k, q in enumerate((x, y, z)):                                   # one direction after the other, with a soft curve through four neighbours
        n = f.shape[k]; u = (np.asarray(q, float).ravel() - lo[k]) / float(d["step"]); c = np.clip(u, 1, n - 2.001); i = np.floor(c).astype(int); t = (c - i).astype(np.float32); shape = [1, 1, 1]; shape[k] = -1; w = [(1 - t) ** 3 / 6, (3 * t ** 3 - 6 * t ** 2 + 4) / 6, (-3 * t ** 3 + 3 * t ** 2 + 3 * t + 1) / 6, t ** 3 / 6]
        f = sum(np.take(f, np.clip(i + j - 1, 0, n - 1), axis=k) * w[j].reshape(shape) for j in range(4)); far = far + ((u - c) * float(d["step"])).astype(np.float32).reshape(shape) ** 2
    return np.where(far > 1e-9, np.sqrt(np.maximum(f, 0) ** 2 + far), f).astype(np.float32)


if __name__ == "__main__":
    main()
