"""The colours of the clay: rust on the coat, darker down between the strokes and paler on their tips, brown-grey on the muzzle and the legs, one running into the other the way two clays are rubbed together.

    ../../tools/venv/bin/python paint.py      reads raw/clay.npz, raw/thin.npz and raw/form.npz, writes raw/skin.npz: the skin as it is used, with its colours
"""
import numpy as np
from scipy.spatial import cKDTree
from form import OUT, mouth_line, measures
from helpers import noise, places, ramp

lin = lambda *c: (np.array(c) / 255.) ** 2.2
RUST, DEEP, TIP, PALE = lin(126, 82, 65), lin(58, 37, 30), lin(151, 104, 83), lin(139, 96, 77)
GREY, NOSE, LIP, SHIN, FOOT, EAR = lin(110, 96, 87), lin(80, 71, 66), lin(128, 104, 91), lin(101, 82, 70), lin(82, 68, 60), lin(106, 80, 67)


def mask(p, d, proud):
    """How grey-brown the clay is: the muzzle, in patches up the bridge of the nose and never along a line, and the legs."""
    x, y, z = p.T; ay = np.abs(y); muzzle, _, leg, _, _ = places(p, d, proud); m = muzzle - .026 * ramp(.88, .76, z) * ramp(.05, .11, ay) + .012 * np.sign(y) * ramp(.02, .08, ay)
    m = m + .050 * noise(p, .075, 103) + .022 * noise(p, .025, 104); return m, leg + .044 * noise(p, .06, 107) + .012 * noise(p, .018, 108) + .020 * np.sign(x * y)


def main():
    d = dict(np.load(OUT / "form.npz")); full = np.load(OUT / "clay.npz"); q = np.load(OUT / "thin.npz"); far, i = cKDTree(full["v"]).query(q["v"], k=3, workers=-1); w = 1 / (far + 1e-6); w /= w.sum(1, keepdims=True); mean = lambda a: (a[i] * (w if a.ndim == 1 else w[..., None])).sum(1)      # what the full skin knows is handed to the thinner one
    c = {k: mean(full[k]) for k in ("height", "along", "calm", "proud")}; c["stroke"] = full["stroke"][i[:, 0]]; p = q["v"].astype(np.float64) + mean(full["even"].astype(np.float64) - full["v"]); x, y, z = p.T; proud = c["proud"]; h = c["height"]; calm = c["calm"]; m = measures(); k = int(c["stroke"].max()) + 1; r = np.random.default_rng(9)
    L = np.load(OUT / "strokes.npz")["line"]; spot = L[:, 3]; mix = r.normal(0, 1, (k, 2)); M, G = mask(p, d, proud); m0, g0 = mask(spot[:k].astype(np.float64), d, np.zeros(k)); on = .75 * ramp(.0004, .0020, h) * ramp(.85, .40, calm)      # near the border every stroke is of one clay or of the other
    M = M + (m0[c["stroke"]] + .022 * mix[c["stroke"], 0] - M) * on; G = G + (g0[c["stroke"]] + .026 * mix[c["stroke"], 1] - G) * on; grey, leg = ramp(-.075, .035, M), ramp(-.095, .045, G)
    one, warm = r.normal(0, 1, k)[c["stroke"]] * (1 - calm), r.normal(0, 1, k)[c["stroke"]] * (1 - calm); cloud = noise(p, .16, 110)
    pale = ramp(.44, .30, z) * .7 + .5 * ramp(.86, .74, z) * ramp(.36, .46, x); back = ramp(.62, .90, z) * ramp(.16, .02, np.abs(y) + .05 * cloud) * (1 - ramp(.2, .4, x)); coat = RUST + (PALE - RUST) * (.7 * pale)[:, None] + (lin(104, 67, 53) - RUST) * (.6 * back)[:, None]
    low = ramp(.0020, -.0012, h) * (1 - .8 * calm); high = ramp(.0020, .0052, h) * (.35 + .65 * c["along"]); coat = coat + (DEEP - coat) * (.72 * low)[:, None] + (TIP - coat) * (.55 * high)[:, None]; coat = coat * np.exp(.055 * one + .075 * cloud)[:, None] * (1 + .03 * warm[:, None] * np.array([1, -.6, -1]))
    top = ramp(.80, .90, z); snout = GREY + (NOSE - GREY) * (ramp(.66, .72, x) * .55 + .35 * top)[:, None] + (LIP - GREY) * (.75 * np.exp(-((z - .750) / .034) ** 2) * ramp(.58, .66, x))[:, None]; shin = SHIN + (FOOT - SHIN) * ramp(.14, .04, z)[:, None]
    col = coat + (shin - coat) * leg[:, None]; col = col + (snout - col) * grey[:, None]; e = ramp(-.004, .010, proud)[:, None]; col = col + (EAR * (1 + .10 * noise(p, .03, 100))[:, None] - col) * e
    smooth = np.maximum(calm, e[:, 0]); col = col * (1 + smooth * (.07 * noise(p, .035, 96) + .05 * noise(p, .008, 97, 2)))[:, None]
    line = mouth_line(y, m); half = m["mouth"][0]; inside = ramp(-.0035, -.0075, h) * ramp(.56, .60, x) * (z < .86); col = col + (lin(96, 56, 50) - col) * inside[:, None]; crack = np.exp(-((z - line) / .0035) ** 2) * ramp(.60, .64, x) * ramp(half * 1.25, half, np.abs(y)); col = col * (1 - .35 * crack)[:, None]
    np.savez(OUT / "skin.npz", v=q["v"], t=q["t"], even=p.astype(np.float32), col=np.clip(col, .001, 1).astype(np.float32), wet=np.clip(.9 * inside + .35 * crack, 0, 1).astype(np.float32), ear=e[:, 0].astype(np.float32), smooth=smooth.astype(np.float32)); print("painted", len(p))


if __name__ == "__main__":
    main()
