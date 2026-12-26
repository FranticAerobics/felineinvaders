"""The colours of the clay: rust on the coat, darker down between the strokes and paler on their tips, brown-grey on the muzzle and the legs, one running into the other the way two clays are rubbed together.

    ../../tools/venv/bin/python paint.py      reads raw/clay.npz, raw/thin.npz and raw/form.npz, writes raw/skin.npz: the skin as it is used, with its colours
"""
import numpy as np
from scipy.spatial import cKDTree
from form import OUT, mouth_line, measures
from helpers import noise, normals, places, ramp, spread

lin = lambda *c: (np.array(c) / 255.) ** 2.2
RUST, DEEP, TIP, PALE = lin(133, 87, 66), lin(58, 37, 30), lin(151, 104, 83), lin(139, 96, 77)
GREY, NOSE, LIP, SHIN, FOOT, EAR, LID = lin(110, 96, 87), lin(80, 71, 66), lin(136, 98, 78), lin(101, 82, 70), lin(82, 68, 60), lin(112, 85, 71), lin(142, 104, 84)


def mask(p, d, proud):
    """How grey-brown the clay is: the muzzle, in patches up the bridge of the nose and never along a line, and the legs."""
    x, y, z = p.T; ay = np.abs(y); muzzle, _, leg, _, _ = places(p, d, proud); m = muzzle - .026 * ramp(.88, .76, z) * ramp(.05, .11, ay) + .012 * np.sign(y) * ramp(.02, .08, ay)
    m = m + .050 * noise(p, .075, 103) + .030 * noise(p, .022, 104) + .030 * noise(p * (.22, 1, 1), .017, 114, 2); return m, leg + .044 * noise(p, .06, 107) + .012 * noise(p, .018, 108) + .020 * np.sign(x * y)


def even(v, t, full):
    """Where the clay is smooth its points slide along the skin until they lie evenly: slivers would show as nicks as soon as he opens his mouth. The shape stays."""
    tree = cKDTree(full["v"]); i = tree.query(v, workers=-1)[1]; free = ramp(.45, .85, full["calm"][i].astype(np.float64))[:, None]; a = spread(t, len(v))
    for _ in range(30): n = normals(v, t).astype(np.float64); d = a @ v - v; v = v + .5 * free * (d - (d * n).sum(1, keepdims=True) * n)
    return v


def main():
    d = dict(np.load(OUT / "form.npz")); full = np.load(OUT / "clay.npz"); q = dict(np.load(OUT / "thin.npz")); q["v"] = even(q["v"].astype(np.float64), q["t"], full).astype(np.float32); far, i = cKDTree(full["v"]).query(q["v"], k=3, workers=-1); w = 1 / (far + 1e-6); w /= w.sum(1, keepdims=True); mean = lambda a: (a[i] * (w if a.ndim == 1 else w[..., None])).sum(1)      # what the full skin knows is handed to the thinner one
    c = {k: mean(full[k]) for k in ("height", "along", "calm", "proud")}; c["stroke"] = full["stroke"][i[:, 0]]; p = q["v"].astype(np.float64) + mean(full["even"].astype(np.float64) - full["v"]); x, y, z = p.T; ay = np.abs(y); proud = c["proud"]; h = c["height"]; calm = c["calm"]; m = measures(); k = int(c["stroke"].max()) + 1; r = np.random.default_rng(9)
    L = np.load(OUT / "strokes.npz")["line"]; spot = L[:, 3]; mix = r.normal(0, 1, (k, 2)); M, G = mask(p, d, proud); m0, g0 = mask(spot[:k].astype(np.float64), d, np.zeros(k)); on = .75 * ramp(.0004, .0020, h) * ramp(.85, .40, calm)      # near the border every stroke is of one clay or of the other
    M = M + (m0[c["stroke"]] + .022 * mix[c["stroke"], 0] - M) * on; G = G + (g0[c["stroke"]] + .026 * mix[c["stroke"], 1] - G) * on; grey, leg = ramp(-.060, .024, M), ramp(-.095, .045, G)
    one, warm = r.normal(0, 1, k)[c["stroke"]] * (1 - calm), r.normal(0, 1, k)[c["stroke"]] * (1 - calm); cloud = noise(p, .16, 110)
    pale = ramp(.44, .30, z) * .7 + .5 * ramp(.86, .74, z) * ramp(.36, .46, x); back = ramp(.62, .90, z) * ramp(.16, .02, np.abs(y) + .05 * cloud) * (1 - ramp(.2, .4, x)); coat = RUST + (PALE - RUST) * (.7 * pale)[:, None] + (lin(104, 67, 53) - RUST) * (.6 * back)[:, None]
    low = ramp(.0020, -.0012, h) * (1 - calm); high = ramp(.0020, .0052, h) * (.35 + .65 * c["along"]); coat = coat + (DEEP - coat) * (.72 * low)[:, None] + (TIP - coat) * (.55 * high)[:, None]; coat = coat * np.exp(.055 * one + .075 * cloud)[:, None] * (1 + .03 * warm[:, None] * np.array([1, -.6, -1]))
    top = ramp(.80, .90, z); snout = GREY + (NOSE - GREY) * (ramp(.66, .72, x) * .55 + .35 * top)[:, None] + (LIP - GREY) * (.85 * np.exp(-((z + .012 * noise(p, .05, 113) - .748) / .044) ** 2) * ramp(.58, .66, x))[:, None]; shin = SHIN + (FOOT - SHIN) * ramp(.14, .04, z)[:, None]
    pad = ramp(1.12, .78, np.sqrt((y / .092) ** 2 + ((z - d["spots"][1][2] - .003) / .047) ** 2) + .10 * noise(p, .03, 115)) * ramp(.62, .66, x); snout = snout + (lin(78, 68, 63) - snout) * (.42 * pad)[:, None]; snout = snout * (1 + .13 * noise(p * (.35, 1, 1), .022, 116))[:, None]      # the pad of the nose is darker, and the rest was rubbed with a thumb, not sprayed
    col = coat + (shin - coat) * leg[:, None]; col = col + (snout - col) * grey[:, None]; e = (ramp(-.004, .010, proud) * ramp(1.65, 1.35, np.sqrt(((x - m["ear"][0]) ** 2 + (z - m["ear"][2] - .004) ** 2 + (ay - m["ear"][1]) ** 2)) / m["ear"][3]))[:, None]; col = col + (EAR * (1 + .10 * noise(p, .03, 100))[:, None] - col) * e
    o = p - d["eye"] * np.c_[np.ones(len(p)), np.sign(y), np.ones(len(p))]; near = ramp(.076, .044, np.sqrt((o * o).sum(1)) + .008 * noise(p, .02, 111)) * ramp(.3, .8, calm); col = col + (LID * (1 + .06 * noise(p, .02, 112))[:, None] - col) * (.75 * near)[:, None]      # the lids are thumbed smooth and a little greyer
    smooth = np.maximum(calm, e[:, 0]); col = col * (1 + smooth * (.07 * noise(p, .035, 96) + .05 * noise(p, .008, 97, 2)))[:, None]
    line = mouth_line(y, m); half = m["mouth"][0]; front = d["mouth"][2]; mid = m["mouth"][2]; c0 = np.array([front - .080, 0, mid - .002]); to = c0 - p; to /= np.linalg.norm(to, axis=1, keepdims=True); inside = ramp(1.30, 1.10, np.sqrt((((p - c0) / (.095, .056, .034)) ** 2).sum(1))) * ramp(.05, .35, (normals(p, q["t"]) * to).sum(1)); col = col + (lin(150, 76, 66) * (.22 + .78 * ramp(front - .150, front - .050, x))[:, None] - col) * inside[:, None]; crack = np.exp(-((z - line) / .0035) ** 2) * ramp(.60, .64, x) * ramp(half * 1.25, half, np.abs(y)); col = col * (1 - .35 * crack)[:, None]
    np.savez(OUT / "skin.npz", v=q["v"], t=q["t"], even=p.astype(np.float32), col=np.clip(col, .001, 1).astype(np.float32), wet=np.clip((.15 + .75 * ramp(front - .110, front - .050, x)) * inside + .35 * crack, 0, 1).astype(np.float32), ear=ramp(.002, .014, proud).astype(np.float32), smooth=smooth.astype(np.float32)); print("painted", len(p))


if __name__ == "__main__":
    main()
