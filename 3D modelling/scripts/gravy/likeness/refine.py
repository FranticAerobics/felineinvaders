"""A second, finer look at his outline, this time with the head as form.py really makes it, nose, lids and all: it is laid over his seven pictures, and what is missing or too much along the edge is added in small steps to ../outline.npz. Build the head and run this in turn, until it has nothing left to say; three rounds are enough.

    (cd ..; form.py .0015 --head); refine.py [look]      look: only say how far off he is
"""
from paths import *
import json, sys, cv2, numpy as np
from scipy.spatial import cKDTree
import form
from helpers import normals

WIDE, APART, LEAST = .030, .024, .10                                      # how wide one step reaches, how far apart they lie, how much a step is held back
# which stretches of the edge count: the bridge, the nose, the lip, and with less weight the brow, where strokes stand up
BOX = dict(cart=[(720, 1185, 60, 740)], laptop=[(575, 1190, 20, 620)], crumbs=[(660, 1190, 60, 740)], lettuce=[(735, 1100, 60, 700)], crates=[(830, 1110, 110, 560)], bath=[(660, 1185, 60, 740)], burger=[(710, 1190, 60, 700)])
HAND = dict(crates=[(1110, 575), (1110, 600), (1106, 700), (1098, 750), (1088, 810), (1075, 850), (1055, 865)])      # in one picture a crate stands behind his mouth: there the edge was read off by hand
CLEAN = dict(cart=900, laptop=1000, crumbs=870, lettuce=900, crates=930, bath=900, burger=870)      # right of this the edge is smooth clay


def edge(mask):
    """The edge of a picture as a line of points, a little smoothed, and which way is out."""
    mask = cv2.GaussianBlur(mask.astype(np.uint8) * 255, (0, 0), 3) > 127; line = max(cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)[:, 0].astype(float)
    k = np.exp(-.5 * (np.arange(-25, 26) / 8.) ** 2); k /= k.sum(); line = np.stack([np.convolve(np.r_[line[-25:, i], line[:, i], line[:25, i]], k, "valid") for i in (0, 1)], 1); d = np.roll(line, -6, 0) - np.roll(line, 6, 0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
    out = np.stack([d[:, 1], -d[:, 0]], 1); a = (line + 12 * out)[::9].round().astype(int); inside = mask[a[:, 1].clip(0, mask.shape[0] - 1), a[:, 0].clip(0, mask.shape[1] - 1)].mean(); return line, -out if inside > .5 else out


FUR = 7                                                                   # so many pixels the strokes stand up over the bare head


def main(only):
    views = json.load(open(WORK + "views.json")); d = np.load(form.OUT / "form-head.npz"); v, t = d["v"].astype(float), d["t"]; n = normals(v, t).astype(float); n = n if np.einsum("ij,ij->i", n, v - v.mean(0)).mean() > 0 else -n; spot, miss, weigh = [], [], []
    for k, boxes in BOX.items():
        q = views[k]; R = np.array(q["R"]); Y = (v - q["at"]) @ R.T; far = -Y[:, 1]; s = q["k"] * q["d"] / far; at = np.c_[q["cx"] + s * Y[:, 0], q["cy"] - s * Y[:, 2]]; look = Y / np.linalg.norm(Y, axis=1)[:, None]; m = n @ R.T; rim = np.flatnonzero((np.abs((m * look).sum(1)) < .10) & (v[:, 0] > .33)); flat = np.c_[m[rim, 0], -m[rim, 2]]; flat /= np.linalg.norm(flat, axis=1)[:, None] + 1e-9
        his, out = edge(cv2.imread(WORK + f"{k}-a.png", 0) > 127); me = np.zeros((q["size"][1] + 200, q["size"][0] + 200), np.uint8); a = (at + 100).round().astype(int); in_ = (a >= 0).all(1) & (a < me.shape[::-1]).all(1); me[a[in_, 1], a[in_, 0]] = 1; mine, _ = edge(cv2.morphologyEx(me, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))); mine = mine - 100
        ok = np.zeros(len(his), bool)
        for x0, x1, y0, y1 in boxes: ok |= (his[:, 0] > x0) & (his[:, 0] < x1) & (his[:, 1] > y0) & (his[:, 1] < y1)
        p, o = his[ok][::6], out[ok][::6]
        if k in HAND: h = np.array(HAND[k], float); far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(h, axis=0), axis=1))]; q_ = np.arange(0, far[-1], 6.); h = np.stack([np.interp(q_, far, h[:, j]) for j in (0, 1)], 1); d_ = np.gradient(h, axis=0); d_ /= np.linalg.norm(d_, axis=1)[:, None]; p, o = np.r_[p, h], np.r_[o, np.stack([d_[:, 1], -d_[:, 0]], 1)]
        i = cKDTree(mine).query(p)[1]; e = ((p - mine[i]) * o).sum(1) - FUR * np.clip((CLEAN[k] - p[:, 0]) / 80, 0, 1); far_, j = cKDTree(np.c_[at[rim], flat * 90]).query(np.c_[mine[i], o * 90]); good = (np.abs(e) < 40) & (far_ < 45); spot.append(v[rim[j[good]]]); miss.append(e[good] / s[rim[j[good]]]); weigh.append(np.where(p[good, 0] > CLEAN[k], 1., .35)); print(f"{k:8} off by {np.abs(e[good]).mean():4.1f} px, {e[good].mean():+5.1f} outwards", flush=True)
    if only: return
    spot, miss, weigh = np.concatenate(spot), np.concatenate(miss), np.concatenate(weigh); half = np.unique((np.c_[spot[:, 0], np.abs(spot[:, 1]), spot[:, 2]] / APART).round(), axis=0) * APART
    old = dict(np.load(OUTLINE)); by = np.zeros(len(half))
    if "fine_at" in old: d_, i = cKDTree(half).query(old["fine_at"]); new = d_ > APART * .5; half = np.r_[half, old["fine_at"][new]]; by = np.zeros(len(half)); np.add.at(by, i[~new], old["fine_by"][~new]); by[len(by) - new.sum():] = old["fine_by"][new]
    g = lambda p: np.stack([np.exp(-((p[:, 0] - a) ** 2 + (p[:, 2] - h) ** 2) / (2 * WIDE ** 2)) * (np.exp(-(p[:, 1] - b) ** 2 / (2 * WIDE ** 2)) + np.exp(-(p[:, 1] + b) ** 2 / (2 * WIDE ** 2))) for a, b, h in half], 1)
    B = g(spot); H = B.T @ (B * weigh[:, None]); step = np.linalg.solve(H + LEAST * np.diag(H).mean() * np.eye(len(half)), B.T @ (weigh * miss.clip(-.02, .02))); by = by + step
    print("steps", len(half), "lift now %.4f to %.4f" % ((g(v[::50]) @ by).min(), (g(v[::50]) @ by).max()), "left over %.4f of %.4f" % (np.abs(miss - B @ step).mean(), np.abs(miss).mean())); np.savez(OUTLINE, **{**old, "fine_at": half, "fine_by": by, "fine_wide": WIDE})


if __name__ == "__main__":
    main("look" in sys.argv)
