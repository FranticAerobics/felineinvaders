"""Lays the form over the sheet: finds the camera each view was taken with, then draws where the outline is off. Red is his outline on the sheet, blue is ours.

    ../../tools/venv/bin/python compare.py <mesh.npz> <out folder> [--keep]        --keep uses the cameras found last time (cameras.json)
"""
import json, sys
from pathlib import Path
import cv2, numpy as np
from scipy.optimize import minimize
HERE = Path(__file__).resolve().parent; REPO = HERE.parents[2]; SHEET = REPO / "reliaburger/explainer/characters/gravy 4.png"
#        box on the sheet, first guess: turn round him (0 = from his right side, 90 = from the front), height angle, distance
VIEWS = {"side": ((285, 80, 740, 445), (12, 11, 4.)), "front": ((65, 70, 275, 445), (90, 11, 4.)), "back": ((710, 80, 1070, 455), (-42, 13, 4.))}


def figure(view):
    im = cv2.imread(str(SHEET)); x0, y0, x1, y1 = VIEWS[view][0]; im = im[y0:y1, x0:x1]; b, g, r = [im[..., i].astype(float) for i in range(3)]
    m = ((b / (r + 1) < .60) | (r < 105)).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m); k = 1 + st[1:, 4].argmax(); m = (lab == k).astype(np.uint8); c, _ = cv2.findContours(1 - m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    n, lab, st, _ = cv2.connectedComponentsWithStats(1 - m)
    for i in range(1, n):
        if st[i, 4] < 150: m[lab == i] = 1
    return im, m


def project(p, cam):
    """cam: turn, height angle, distance, focal length in pixels, middle of the picture x and y; it looks at (0, 0, .53)."""
    turn, up, far, focal, cx, cy = cam; a, e = np.radians(turn - 90), np.radians(up)
    back = np.array([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)]); right = np.array([-np.sin(a), np.cos(a), 0]); top = np.cross(back, right)
    q = p - np.array([0, 0, .53]); depth = far - q @ back
    return np.stack([cx + focal * (q @ right) / depth, cy - focal * (q @ top) / depth], 1), depth


def shade(v, cam, size):
    q, _ = project(v, cam); i = np.round(q).astype(int); ok = (i >= 0).all(1) & (i[:, 0] < size[1]) & (i[:, 1] < size[0]); m = np.zeros(size, np.uint8); m[i[ok, 1], i[ok, 0]] = 1
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))


def edge(m):
    return cv2.distanceTransform(1 - cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)), cv2.DIST_L2, 5)


def main():
    src, out = sys.argv[1:3]; keep = "--keep" in sys.argv; Path(out).mkdir(parents=True, exist_ok=True); d = np.load(src); v = d["v"].astype(float); few = v[:: max(1, len(v) // 90000)]
    file = HERE / "cameras.json"; cams = json.loads(file.read_text()) if file.exists() else {}
    for name, (box, (turn, up, far)) in VIEWS.items():
        im, m = figure(name); size = m.shape; f = lambda c: 1 - (lambda s: (s & m).sum() / (s | m).sum())(shade(few, c, size))
        if not keep:
            best = None
            for t0 in (turn - 8, turn, turn + 8) if name != "front" else (turn,):
                for u0, d0 in ((up - 4, far), (up + 3, far - .8)):
                    ys, xs = np.where(m); fo = np.ptp(xs) / {"side": 1.38, "front": .58, "back": 1.2}[name] * d0
                    c = np.array([t0, u0, d0, fo, xs.mean(), ys.mean()]); g = lambda q: f([*q[:3], q[3] * q[2] * 100, *q[4:]]); c[3] /= c[2] * 100
                    simplex = np.vstack([c] + [c + np.eye(6)[i] * [6, 4, .8, c[3] * .06, 8, 8][i] for i in range(6)])
                    r = minimize(g, c, method="Nelder-Mead", options=dict(initial_simplex=simplex, maxiter=500, xatol=1e-3, fatol=1e-5)); q = r.x
                    if best is None or r.fun < best[0]: best = (r.fun, [q[0], q[1], q[2], q[3] * q[2] * 100, q[4], q[5]])
            cams[name] = [float(x) for x in best[1]]
        c = cams[name]; s = shade(few, c, size); K = 3; big = cv2.resize(im, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC); ck = [c[0], c[1], c[2], c[3] * K, c[4] * K + 1, c[5] * K + 1]
        sb = cv2.morphologyEx(shade(v, ck, big.shape[:2]), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)); mb = cv2.resize(m, None, fx=K, fy=K, interpolation=cv2.INTER_LINEAR)
        for mask, col in ((mb, (30, 30, 235)), (sb, (235, 90, 20))):
            cs, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); cv2.drawContours(big, cs, -1, col, 2, cv2.LINE_AA)
        cv2.imwrite(f"{out}/over-{name}.png", big); height = np.ptp(np.where(m)[0]); a, b = edge(m)[cv2.morphologyEx(s, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0], None
        print(f"{name:6} overlap {100 * (1 - f(c)):.1f}%  outline off by {100 * a.mean() / height:.2f}% of his height, at worst {100 * np.percentile(a, 98) / height:.1f}%  camera", [round(x, 2) for x in c])
    file.write_text(json.dumps(cams, indent=1))


if __name__ == "__main__":
    main()
