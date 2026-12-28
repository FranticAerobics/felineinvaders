"""Which way the strokes run on him when he yawns, and how far the dark rubbed clay reaches, read out of the one picture of it and laid on that figure; into ../yawning.npz.

    ../../../tools/venv/bin/python yawned.py <his picture, 1200 wide> [where to draw what was read]       GRAVY=yawning, after yawning.py form, and that once more after it. The camera is the one that head, feet and toes gave away.
"""
from paths import *
import os; os.environ["GRAVY"] = "yawning"
import cv2, numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
picture, draw = sys.argv[1], sys.argv[2:]; sys.argv = ["x"]
import form, yawning
from fur import way
from helpers import noise, ramp, unit
CAM = np.array([[.8803, -.46922, .06999], [.47367, .87756, -.07435], [-.02654, .09861, .99477]]); AT, FAR, K, CX, CY = np.array((.55, .06, .90)), 3.6, 1255.287, 1107.485, 230.648      # right, towards the lens, up; what it looks at, from how far
TURN, NECK = Rotation.from_euler("zx", [11.7, -2.3], degrees=True).as_matrix(), np.array((.192, -.006, .678))      # and on the picture he looks a little to the lens


def grain(g, mask, size=8):
    """Which way the light and dark lines run at every spot of a picture, how clearly, and how much there is to see."""
    a = cv2.GaussianBlur(g, (0, 0), 1.2); a = a - cv2.GaussianBlur(g, (0, 0), 10); gx, gy = cv2.Sobel(a, cv2.CV_64F, 1, 0, ksize=3), cv2.Sobel(a, cv2.CV_64F, 0, 1, ksize=3); m = cv2.erode(mask, np.ones((13, 13))).astype(float); soft = lambda q: cv2.GaussianBlur(q * m, (0, 0), size) / (cv2.GaussianBlur(m, (0, 0), size) + 1e-3)
    xx, yy, xy, light = soft(gx * gx), soft(gy * gy), soft(gx * gy), soft(g); return .5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2, np.sqrt((xx - yy) ** 2 + 4 * xy ** 2) / (xx + yy + 1e-9), (xx + yy) / (light * light + 1e-6) * (m > 0)


def slate(im, mask):
    """How far a spot of the picture lies inside the dark clay of nose, lips and chin, in metres, below zero outside of it: slate has hardly more red than blue in it, rust three times as much, in the light and in the shade. The open mouth counts as inside."""
    b = cv2.GaussianBlur(im, (0, 0), 2.2); dark = ((np.log((b[..., 2] + .02) / (b[..., 0] + .02)) < .66) & (mask > 0)).astype(np.uint8); dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((7, 7))); _, part = cv2.connectedComponents(dark); dark = (part == part[200, 1120]).astype(np.uint8)
    full = np.zeros_like(dark); cv2.drawContours(full, cv2.findContours(dark, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, 1, -1); paper = 1 - mask; far = lambda q: cv2.distanceTransform(q, cv2.DIST_L2, 5); return cv2.GaussianBlur(far(((full > 0) | (paper > 0)).astype(np.uint8)) - far(((full == 0) | (paper > 0)).astype(np.uint8)), (0, 0), 2.) / K


def much(p): return yawning.soft(.43, .75, .592 * p[:, 0] + .806 * p[:, 2])[:, None]
def seen(p): a = much(p); q = p * (1 - a) + ((p - NECK) @ TURN.T + NECK) * a; return (q - AT) @ CAM.T      # right, near, up
def shot(p): y = seen(p); s = K / (1 - y[:, 1] / FAR); return np.c_[CX + s * y[:, 0], CY - s * y[:, 2]], y[:, 1]


def spread(at, f, w, all_, up, plan):
    """From the side that the picture shows, on over nape and throat: there the clay was pressed together or drawn out when his head went back, and a coat that was only turned along would run into itself in a ring round his neck."""
    band = lambda q: ramp(.28, .40, q) * ramp(.90, .80, q); q = all_ @ (.592, 0, .806); i = np.flatnonzero((band(q) > 0) & (cKDTree(at[w > .3]).query(all_)[0] > .010)); pts = np.r_[at, all_[i]]; n = np.r_[up[cKDTree(all_).query(at)[1]], up[i]]; own = np.r_[w, 0 * q[i]][:, None]; base = np.r_[0 * at, plan[i]]; hold = np.r_[0 * w, .30 * (1 - band(q[i])) + .004][:, None]
    m = len(pts); two = np.r_[pts, pts * (1, -1, 1)]; D, j = cKDTree(two).query(pts, k=11); k = np.exp(-(D / .014) ** 2) * (np.einsum("aj,abj->ab", n, np.r_[n, n * (1, -1, 1)][j]) > .3); k[:, 0] = 0; k /= k.sum(1, keepdims=True) + 1e-9; read = np.r_[f, 0 * all_[i]]; x = np.where(own > .05, read, base)
    for _ in range(1500): x = ((k[..., None] * np.r_[x, x * (1, -1, 1)][j]).sum(1) + 6 * own * read + hold * base) / (1 + 6 * own + hold); x -= (x * n).sum(1, keepdims=True) * n
    return np.r_[at, all_[i]], np.r_[f, unit(x[len(at):])], np.r_[w, .85 * band(q[i])]


def main():
    d = dict(np.load(form.OUT / "form.npz")); v, n = d["even"].astype(float), d["n"].astype(float); n = -n if np.einsum("ij,ij->i", n, v - v.mean(0)).mean() < 0 else n; cell = np.unique((v / .007).round().astype(int), axis=0, return_index=True)[1]; p, n = v[cell], n[cell]
    plan = way(d["home"][cell].astype(float), d["upright"][cell].astype(float), np.zeros(len(p))); plan = np.einsum("aij,aj->ai", d["turned"][cell], plan); plan = unit(plan + np.array((-.35, 0, -.75))); plan = unit(plan - (plan * n).sum(1, keepdims=True) * n)      # says only which end of a stroke is its tip: back and down
    im = cv2.imread(picture).astype(float) / 255; g = im @ np.array([.07, .72, .21]); mask = (np.abs(im - np.array([226, 233, 236]) / 255).sum(2) > .16).astype(np.uint8); mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9))); H, W = g.shape; a, sure, see = grain(g, mask)
    all_, dep = shot(v); ok = (all_ > 4).all(1) & (all_ < (W - 4, H - 4)).all(1); near = np.full((H, W), -9.); o = np.flatnonzero(ok); o = o[np.argsort(dep[o])]; near[all_[o, 1].astype(int), all_[o, 0].astype(int)] = dep[o]; near = cv2.dilate(near, np.ones((11, 11)))
    u, y = shot(p); lens = AT + CAM[1] * FAR; b = much(p); q = p * (1 - b) + ((p - NECK) @ TURN.T + NECK) * b; m = n * (1 - b) + (n @ TURN.T) * b; face = (unit(lens - q) * m).sum(1); i = np.flatnonzero((u > 8).all(1) & (u < (W - 8, H - 8)).all(1) & (face > .22)); i = i[y[i] > near[u[i, 1].astype(int), u[i, 0].astype(int)] - .02]; U, V = u[i].astype(int).T
    s = unit(np.cross(n[i], [0, 0, 1.])); r = np.cross(n[i], s); h = .002; A, B = ((shot(p[i] + h * k)[0] - shot(p[i] - h * k)[0]) / (2 * h) for k in (s, r)); det = A[:, 0] * B[:, 1] - A[:, 1] * B[:, 0]; run = np.c_[np.cos(a[V, U]), np.sin(a[V, U])]
    T = unit(((run[:, 0] * B[:, 1] - run[:, 1] * B[:, 0]) / det)[:, None] * s + ((A[:, 0] * run[:, 1] - A[:, 1] * run[:, 0]) / det)[:, None] * r); mind = (T * plan[i]).sum(1); T = T * np.where(mind < 0, -1, 1)[:, None]; trust = np.nan_to_num(face[i] * np.clip((sure[V, U] - .15) / .45, 0, 1) * np.minimum(see[V, U] / .02, 1)); print("spots", len(i), "against the plan: middle %.0f, one in ten over %.0f" % tuple(np.degrees(np.arccos(np.percentile(np.abs(mind[trust > .3]), (50, 10))))))
    at = p[i] * [1, 1, 1]; tree = cKDTree(at); want = p[p[:, 1] >= -.01]; want = want[np.unique((want / .012).round().astype(int), axis=0, return_index=True)[1]]; D, j = tree.query(want, k=60); g = np.exp(-(D / .013) ** 2) * trust[j]; f = (g[..., None] * T[j]).sum(1); w = np.clip(np.linalg.norm(f, axis=1) / 3, 0, 1) * ramp(.04, .016, D[:, 0]); keep = w > .05      # he shows one side; what holds for the one holds for the other
    near_ = cKDTree(p).query(want)[1]; at, f, w = spread(want[keep], unit(f[keep]), w[keep], want, n[near_], plan[near_]); keep = slice(None)
    dark = slate(im, mask)[V, U]; D, j = tree.query(p, k=12); g = np.exp(-(D / .006) ** 2) * np.minimum(face[i], .6)[j]; w_ = ramp(.020, .008, D[:, 0]) * ramp(.30, .9, g.sum(1)); told = np.flatnonzero((w_ > .05) & (p[:, 0] > .15) & (p[:, 2] > .45))
    np.savez_compressed(GRAVY / "yawning.npz", spot=p[told].astype(np.float32), dark=((g * dark[j]).sum(1) / np.maximum(g.sum(1), 1e-9))[told].astype(np.float32), knows=w_[told].astype(np.float32), at=at.astype(np.float32), way=f.astype(np.float32), sure=w.astype(np.float32)); print("nodes", len(w), "well read", (w > .5).sum())
    if draw:
        out = cv2.imread(picture); cv2.drawContours(out, cv2.findContours((slate(im, mask) > 0).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (255, 0, 255), 2)
        for k in np.random.default_rng(1).permutation(len(i))[:3200]:
            e = shot(p[i[k]][None] + .02 * T[k])[0][0]; cv2.line(out, (U[k], V[k]), (int(e[0]), int(e[1])), (0, 255, 255) if trust[k] > .3 else (255, 120, 0), 1, cv2.LINE_AA); cv2.circle(out, (int(e[0]), int(e[1])), 2, (0, 255, 0), -1)
        cv2.imwrite(draw[0], out)


if __name__ == "__main__": main()
