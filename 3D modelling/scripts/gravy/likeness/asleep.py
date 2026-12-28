"""Which way the strokes run on him when he sleeps, read out of the picture of him asleep and laid on the lying body; into ../lying.npz.

    ../../../tools/venv/bin/python asleep.py <his picture, 1500 wide> [where to draw what was read]       GRAVY=lying, after form.py. The camera is the one his head gave away.
"""
from paths import *
import os; os.environ["GRAVY"] = "lying"
import cv2, numpy as np
from scipy.spatial import cKDTree
picture, draw = sys.argv[1], sys.argv[2:]; sys.argv = ["x"]
import form, lying
from helpers import noise, ramp, unit
TURN, AT, F, CX, CY = np.array([[.97815, .20791, 0.], [-.20636, .97086, -.12187], [-.02534, .11921, .99255]]), np.array([1.35692, -3.63427, .69601]), 3584.36, 1248.48, 372.94      # his camera, seen from the room


def grain(g, mask, size=11):
    """Which way the light and dark lines run at every spot of a picture, how clearly, and how much there is to see."""
    a = cv2.GaussianBlur(g, (0, 0), 1.4); a = a - cv2.GaussianBlur(g, (0, 0), 12); gx, gy = cv2.Sobel(a, cv2.CV_64F, 1, 0, ksize=3), cv2.Sobel(a, cv2.CV_64F, 0, 1, ksize=3); m = cv2.erode(mask, np.ones((17, 17))).astype(float); soft = lambda q: cv2.GaussianBlur(q * m, (0, 0), size) / (cv2.GaussianBlur(m, (0, 0), size) + 1e-3)
    xx, yy, xy, light = soft(gx * gx), soft(gy * gy), soft(gx * gy), soft(g); return .5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2, np.sqrt((xx - yy) ** 2 + 4 * xy ** 2) / (xx + yy + 1e-9), (xx + yy) / (light * light + 1e-6) * (m > 0)


def plan(q):
    """What a hand would do: level along the back and the side and a little down, over the haunch and down to the heel, over the shoulder and down to the elbow, and forward along the arm. It says which end of a stroke is its tip, and it fills in what the picture does not show."""
    x, y, z = q.T; a = np.abs(y); s = np.where(y < 0, -1, 1); f = np.c_[-np.ones(len(q)), 0 * x, -.12 - .55 * ramp(.42, .10, z) * ramp(-.25, .05, x)]
    heel = np.array([-.545, .30, .07]); m = np.c_[x, a, z]; w = np.exp(-(((x + .47) / .19) ** 2 + ((z - .20) / .26) ** 2)) * ramp(.05, .20, a); mine = lying.mass(q); w = np.maximum(w * np.clip(2 * mine[:, 0], 0, 1), ramp(-.42, -.60, x)); down = heel - m; down[:, 2] -= .10; down = unit(down); back = unit(np.c_[np.full(len(q), -.35), np.zeros(len(q)), -np.ones(len(q))]); r = ramp(.40, .20, z)[:, None]; f = f * (1 - w)[:, None] + w[:, None] * (back * (1 - r) + down * r)
    rump = ramp(-.60, -.72, x) * ramp(.22, .10, a); f = f * (1 - rump)[:, None] + rump[:, None] * np.array([-.15, 0, -1.])      # the tail hangs
    w = np.exp(-(((x - .17) / .13) ** 2 + ((z - .20) / .15) ** 2)) * ramp(.10, .18, a) * np.clip(2 * mine[:, 1], 0, 1); elbow = np.array([.07, .23, .03]); f = f * (1 - w)[:, None] + w[:, None] * unit(elbow - m)
    w = ramp(.14, .22, x) * mine[:, 2]; f = f * (1 - w)[:, None] + w[:, None] * np.array([1., 0, -.12]); f[:, 1] *= s; return unit(f)


def main():
    d = np.load(form.OUT / "form.npz"); p = d["even"].astype(float); n = d["n"].astype(float); n = -n if np.einsum("ij,ij->i", n, p - p.mean(0)).mean() < 0 else n; q = lying.there(p); n = n @ lying.BACK.T; cell = np.unique((q / .009).round().astype(int), axis=0, return_index=True)[1]
    im = cv2.imread(picture).astype(float) / 255; g = im @ np.array([.07, .72, .21]); mask = (np.abs(im - np.array([224, 232, 235]) / 255).max(2) > .10).astype(np.uint8); mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9))); H, W = g.shape; a, sure, much = grain(g, mask)
    Y = (q - AT) @ TURN.T; dep = Y[:, 1]; u, w = CX + F * Y[:, 0] / dep, CY - F * Y[:, 2] / dep; ok = (u > 8) & (u < W - 8) & (w > 8) & (w < H - 8); o = np.flatnonzero(ok); o = o[np.argsort(-dep[o])]; near = np.full((H, W), 9.); near[w[o].astype(int), u[o].astype(int)] = dep[o]; near = cv2.erode(near, np.ones((9, 9)))
    look = unit(AT - q); face = (n * look).sum(1); i = cell[ok[cell]]; i = i[(dep[i] < near[w[i].astype(int), u[i].astype(int)] + .015) & (face[i] > .25)]; U, V = u[i].astype(int), w[i].astype(int); an, c, e = a[V, U], sure[V, U], much[V, U]
    s = unit(np.cross(n[i], [0, 0, 1.])); r = np.cross(n[i], s); J = lambda k: (lambda K: np.c_[F * (K[:, 0] / dep[i] - Y[i, 0] * K[:, 1] / dep[i] ** 2), -F * (K[:, 2] / dep[i] - Y[i, 2] * K[:, 1] / dep[i] ** 2)])(k @ TURN.T); A, B = J(s), J(r); det = A[:, 0] * B[:, 1] - A[:, 1] * B[:, 0]; run = np.c_[np.cos(an), np.sin(an)]
    T = unit(((run[:, 0] * B[:, 1] - run[:, 1] * B[:, 0]) / det)[:, None] * s + ((A[:, 0] * run[:, 1] - A[:, 1] * run[:, 0]) / det)[:, None] * r); trust = np.nan_to_num(face[i] * np.clip((c - .15) / .45, 0, 1) * np.minimum(e / .02, 1)); mind = np.einsum("ij,ij->i", T, plan(q[i])); T = T * np.where(mind < 0, -1, 1)[:, None]; print("spots", len(i), "against the plan: middle %.0f°, one in ten over %.0f°" % tuple(np.degrees(np.arccos(np.percentile(np.abs(mind[trust > .3]), (50, 10))))))
    want = q[cell]; want = want[np.unique((want / .016).round().astype(int), axis=0, return_index=True)[1]]; side = np.where(want[:, 1] < 0, 1, -1)[:, None] * [0, 1, 0] + [1, 0, 1]; D, j = cKDTree(q[i]).query(want * side, k=60); g = np.exp(-(D / .017) ** 2) * trust[j] * lying.same(lying.mass(q[i])[j], lying.mass(want)[:, None]); f = (g[..., None] * T[j]).sum(1) * side; much = np.linalg.norm(f, axis=1); w = np.clip(much / 3, 0, 1) * ramp(.05, .02, D[:, 0]); f = unit(unit(f) * w[:, None] + plan(want) * (.25 * (1 - w) + .02)[:, None])
    np.savez_compressed(GRAVY / "lying.npz", at=want.astype(np.float32), way=f.astype(np.float32), sure=np.maximum(w, .15).astype(np.float32), mass=lying.mass(want).astype(np.float32)); print("nodes", len(want), "read", (w > .5).sum())
    if draw:
        out = cv2.imread(picture)
        for k in np.random.default_rng(1).permutation(len(i))[:2600]:
            b = q[i[k]] + .03 * T[k]; Z = TURN @ (b - AT); cv2.line(out, (U[k], V[k]), (int(CX + F * Z[0] / Z[1]), int(CY - F * Z[2] / Z[1])), (0, 255, 255) if trust[k] > .3 else (255, 120, 0), 1, cv2.LINE_AA)
        cv2.imwrite(draw[0], out)


if __name__ == "__main__": main()
