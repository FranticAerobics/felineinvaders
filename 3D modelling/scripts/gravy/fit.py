"""Corrects Gravy's measurements until he lies on his pictures.

    ../../tools/venv/bin/python fit.py [rounds]

For every point on the outline of a picture a line is drawn from the camera; on a perfect form each of these lines just touches the clay. How far it misses is what gets smaller here, together with
the spots of the face, for five pictures at once: the three of the sheet and two close views of the head. The cameras are found in the same go. Writes shape.json and cameras.json.
"""
import json, os, sys
from multiprocessing import Pool
os.environ["OMP_NUM_THREADS"] = os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
import cv2, numpy as np
from scipy.ndimage import gaussian_filter1d, map_coordinates
from compare import HERE, figure
from form import LO, P0, SHAPE, Clay, ears, masses, measures, spots, union
STEP = .012
# spots on the pictures, his own left (L) and right (R); the sheet's are counted three times as large as the sheet
SPOTS = {"side": dict(eyeR=(1013, 187), nostrilR=(1243, 273), cornerR=(1178, 409), earR=(884, 116)),
         "front": dict(eyeR=(183, 187), eyeL=(435, 187), nostrilR=(245, 288), nostrilL=(357, 288), cornerR=(240, 436), cornerL=(386, 436), middle=(303, 430), earR=(188, 103), earL=(443, 100), sideR=(213, 330), sideL=(402, 330)),
         "back": dict(eyeR=(937, 138), earR=(850, 100)),
         "crates": dict(eyeR=(722, 198), nostrilR=(968, 338), nostrilL=(1097, 345), cornerR=(905, 543), middle=(1022, 530), earR=(606, 92)),
         "lettuce": dict(eyeL=(572, 222), nostrilL=(243, 372), nostrilR=(108, 356), cornerL=(395, 588), middle=(196, 575), earL=(722, 98))}
LINES = {"crates": [(700, 55), (760, 42), (830, 42), (900, 62), (960, 88), (1005, 130), (1024, 180), (1062, 224), (1092, 262), (1110, 305), (1113, 360), (1110, 430), (1103, 490), (1090, 535)],
         "lettuce": [(640, 60), (580, 42), (510, 36), (440, 40), (370, 62), (300, 100), (245, 150), (215, 192), (165, 240), (118, 296), (95, 350), (92, 410), (100, 480), (112, 530), (130, 568)]}
# where the head stands in front of the body: only the head has to touch these
HEAD = {"front": [(150, 235), (136, 265), (125, 300), (119, 340), (121, 375), (470, 235), (484, 265), (496, 300), (503, 340), (501, 375)]}
GUESS = {"side": [16, 11, 3.6, 1000, 224, 180], "front": [90, 8, 3.4, 1080, 104, 190], "back": [-46, 11, 3.4, 960, 211, 175], "crates": [52, 6, 4.5, 6300, 260, 900], "lettuce": [128, 4, 4.5, 6900, 1010, 1010]}
#        how far each measurement may wander before it has to have a good reason
LOOSE = dict(torso_x=.03, torso_top=.05, torso_low=.05, torso_wide=.04, head_x=[.03, .03], head_top=.03, head_low=.03, head_wide=.03, head_skew=.10, muzzle=[.02, .02, .08, .03, .03, .02, .02, .03, .015, .012, .010], jaw=.03, cheek=[.03, .03, .02, .12], neck=.05, throat=.05,
             shoulder=[.06, .06, .03, .15], thigh=[.06, .06, .03, .15], front_x=.08, front_leg=[.04, .03, .02, .012, .010], hind_x=.08, hind_leg=[.05, .03, .02, .012, .010], foot=[.02, .02, .2, .15, .10], ear=[.05, .03, .04, .010, .25], eye=.03, nostril=[.012, .03], mouth=[.04, .03, .03])
CAM = [12, 8, 1.0, 1., 12, 12]                                        # the fourth: per cent of the picture's scale, times ten
NAMES = [(k, i) for k in P0 for i in range(len(P0[k]))]; SIG = np.array([np.broadcast_to(LOOSE[k], P0[k].shape)[i] for k, i in NAMES], float); VS = list(GUESS)


def outline(view):
    if view in LINES:
        c = np.array(LINES[view], float); q = np.interp(np.linspace(0, len(c) - 1, 60), np.arange(len(c)), c[:, 0]), np.interp(np.linspace(0, len(c) - 1, 60), np.arange(len(c)), c[:, 1]); return np.stack(q, 1)
    _, m = figure(view); cs, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); out = []
    for c in cs:
        c = c[:, 0].astype(float)
        if len(c) < 40: continue
        c = np.stack([gaussian_filter1d(c[:, k], 2, mode="wrap") for k in (0, 1)], 1); out.append(c[::4])
    c = np.concatenate(out); h, w = m.shape; return c[(c[:, 0] > 2) & (c[:, 0] < w - 3) & (c[:, 1] > 2) & (c[:, 1] < h - 3)]


EDGE = {k: outline(k) for k in VS}


def unpack(x):
    p = {k: P0[k].copy() for k in P0}
    for (k, i), a, s in zip(NAMES, x, SIG): p[k][i] += a * s
    cams = {}
    for n, k in enumerate(VS):
        q = x[len(NAMES) + 6 * n:][:6]; g = GUESS[k]; px_ = g[3] / g[2]; far = g[2] + q[2] * CAM[2]; big = 4 if k in LINES else 1
        cams[k] = [g[0] + q[0] * CAM[0], g[1] + q[1] * CAM[1], far, px_ * (1 + .08 * q[3]) * far, g[4] + q[4] * CAM[4] * big, g[5] + q[5] * CAM[5] * big]
    return p, cams


def pack(p, cams):
    x = [np.clip((p[k][i] - P0[k][i]) / s, -3, 3) if len(p[k]) == len(P0[k]) else 0 for (k, i), s in zip(NAMES, SIG)]
    for k in VS:
        g, c, big = GUESS[k], cams[k], 4 if k in LINES else 1; x += [(c[0] - g[0]) / CAM[0], (c[1] - g[1]) / CAM[1], (c[2] - g[2]) / CAM[2], ((c[3] / c[2]) / (g[3] / g[2]) - 1) / .08, (c[4] - g[4]) / CAM[4] / big, (c[5] - g[5]) / CAM[5] / big]
    return np.array(x, float)


def axes(cam):
    a, e = np.radians(cam[0] - 90), np.radians(cam[1]); back = np.array([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)]); right = np.array([-np.sin(a), np.cos(a), 0]); return back, right, np.cross(back, right)


def clay(p):
    c = Clay(STEP); body, upper, jaw = masses(c, p); face = np.minimum(upper, jaw); f = np.maximum(union(union(body, face, .05), ears(c, p), .02), .0005 - c.z)
    return c, f, spots(c, face, p), face


def touch(c, f, cam, uv):
    """How far the lines through these spots of the picture pass by the clay; less than nothing: they cut into it."""
    back, right, top = axes(cam); eye = np.array([0, 0, .53]) + back * cam[2]; d = -back + ((uv[:, 0] - cam[4]) / cam[3])[:, None] * right - ((uv[:, 1] - cam[5]) / cam[3])[:, None] * top; s = np.linspace(cam[2] - .95, cam[2] + .95, 170)
    g = (eye + d[:, None] * s[None, :, None] - LO) / c.step; v = map_coordinates(f, g.reshape(-1, 3).T, order=1, mode="nearest").reshape(len(uv), -1); off = np.linalg.norm(np.maximum(np.maximum(-g, g - np.array(f.shape) + 1), 0), axis=-1) * c.step
    return (v + off).min(1)


def misses(made, cams, only=None):
    c, f, at, face = made; out = []
    for k in VS:
        if only and k != only: continue
        cam = cams[k]; back, right, top = axes(cam); e = EDGE[k]; r = touch(c, f, cam, e); r = r / np.sqrt(1 + (r / .05) ** 2); out.append(r / .004 * np.sqrt(150 / len(e)) * (.7 if k in LINES else 1))
        big = 1 if k in LINES else 1 / 3; m = []
        for name, uv in SPOTS[k].items():
            w = at[name.rstrip("LR")] * (1, -1 if name.endswith("R") else 1, 1); z = w - np.array([0, 0, .53]); depth = cam[2] - z @ back; weak = 1 if k not in LINES or not name.startswith("ear") else .3
            m += [(cam[4] + cam[3] * (z @ right) / depth - uv[0] * big) * depth / cam[3] * weak, (cam[5] - cam[3] * (z @ top) / depth - uv[1] * big) * depth / cam[3] * weak * (0 if name.startswith("side") else 1)]
        out.append(np.array(m) / .010 * 1.6)
        out.append(touch(c, face, cam, np.array(HEAD[k]) / 3.) / .008 if k in HEAD else np.zeros(0))
    return out


def tidy(x):
    """Neighbouring measurements move together, and nothing moves without a reason."""
    n = len(NAMES); out = [x[:n] * .22, x[n:] * .05]; i = 0
    for k in P0:
        m = len(P0[k])
        if k.startswith(("torso_", "head_")) and m > 2: out += [np.diff(x[i:i + m], 2) * .9]
        i += m
    return np.concatenate(out)


LAST = {}


def all_of(x):
    """The clay only has to be made again when a measurement changed, not when a camera did."""
    p, cams = unpack(x); key = x[:len(NAMES)].tobytes()
    if key not in LAST: LAST.clear(); LAST[key] = clay(p)
    return np.concatenate(misses(LAST[key], cams) + [tidy(x)])


def report(x):
    p, cams = unpack(x); made = clay(p)
    for k in VS:
        a, b, h = misses(made, cams, k); n = len(EDGE[k]); a = a * .004 / np.sqrt(150 / n) / (.7 if k in LINES else 1); b = b.reshape(-1, 2) * .010 / 1.6
        print(f"  {k:8} outline off by {100 * np.abs(a).mean():.2f}, worst {100 * np.percentile(np.abs(a), 97):.1f}   spots off by", " ".join(f"{s} {100 * np.hypot(*q):.1f}" for s, q in zip(SPOTS[k], b)), f"  head in front of the body {100 * np.abs(h * .008).mean():.1f}" if len(h) else "")


def main():
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 25; n = len(NAMES); x = np.zeros(n + 6 * len(VS))
    if "--fresh" not in sys.argv: x = pack(measures(), json.loads((HERE / "cameras.json").read_text()))
    damp = 1.
    with Pool(14) as pool:
        r = all_of(x); print("measurements", n, "cameras", len(VS), "start", round(r @ r, 1)); h = .12
        for it in range(rounds):
            E = np.eye(len(x)) * h; side = 1 if it % 2 else -1; plus = pool.map(all_of, [x + side * e for e in E[:n]], chunksize=2) + pool.map(all_of, [x + side * e for e in E[n:]], chunksize=len(E[n:])); J = np.stack([(q - r) / (side * h) for q in plus], 1); A = J.T @ J; g = J.T @ r; tries = [damp * k for k in (.03, .1, .3, 1, 3, 10, 40)]
            xs = [x - np.clip(np.linalg.solve(A + np.diag(np.diag(A) * .02 + 1) * d, g), -.8, .8) for d in tries]; rs = pool.map(all_of, xs); c = [q @ q for q in rs]; i = int(np.argmin(c))
            if c[i] >= r @ r * .9995:
                if h < .03: break
                h *= .5; continue
            x, r, damp = xs[i], rs[i], tries[i]; print(it, round(c[i], 1), flush=True) if it % 3 == 0 else None
    report(x); p, cams = unpack(x); SHAPE.write_text(json.dumps({k: [round(float(q), 4) for q in v] for k, v in p.items()}, indent=1)); (HERE / "cameras.json").write_text(json.dumps(cams, indent=1)); print("cameras", {k: [round(q, 1) for q in v[:3]] for k, v in cams.items()})


if __name__ == "__main__":
    main()
