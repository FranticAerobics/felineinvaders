"""The colours: rust clay on the coat, darker down in the cuts and paler on the ridges, and slate to dark brown on the muzzle and the lower legs.

    ../../tools/venv/bin/python paint.py      reads raw/clay.npz, raw/thin.npz and raw/form.npz, writes raw/skin.npz: the skin as it is used, with its colours
"""
import numpy as np
from scipy.spatial import cKDTree
from form import ODD, OUT, frame, mouth_line, measures
from helpers import COAT, noise, normals, places, ramp, spread

lin = lambda *c: (np.array(c) / 255.) ** 2.2
RUST, DEEP, TIP, PALE = lin(163, 95, 62), lin(110, 50, 27), lin(182, 110, 75), lin(165, 98, 67)
GREY, NOSE, LIP, SHIN, FOOT, EAR, LID = lin(121, 91, 66), lin(97, 73, 54), lin(120, 80, 56), lin(104, 80, 62), lin(109, 86, 69), lin(143, 105, 81), lin(140, 89, 60)


def mask(p, d, proud):
    """How grey-brown the clay is: the muzzle, in patches up the bridge of the nose and never along a line, and the legs."""
    x, y, z = p.T; ay = np.abs(y); muzzle, _, leg, _, _ = places(p, d, proud); m = muzzle - .026 * ramp(.88, .76, z) * ramp(.05, .11, ay) + .012 * np.sign(y) * ramp(.02, .08, ay)
    m = m + .050 * noise(p, .075, 103) + .030 * noise(p, .022, 104) + .030 * noise(p * (.22, 1, 1), .017, 114, 2); half, mid = d["mouth"][:2]; m = m + .012 * np.exp(-((ay - half) / .020) ** 2 - ((z - mid) / .016) ** 2) * ramp(.48, .54, x)      # the corners of the mouth belong to the skin
    return m, leg + .044 * noise(p, .06, 107) + .012 * noise(p, .018, 108) + .012 * np.sign(x * y) + .006 * np.sign(y)


def his(p):
    """The colour of the clay on his head, read out of seven of his pictures once the lamps are taken away (likeness/clay.py), the same on both sides; and how much it counts: on the neck it hands over to the coat."""
    if "clay" not in COAT: return np.ones((len(p), 3)), np.zeros(len(p))
    q = p.copy(); q[:, 1] = np.abs(p[:, 1]); d, i = cKDTree(COAT["spot"]).query(q, k=8, workers=-1); g = np.exp(-(d / .008) ** 2) + 1e-9; return (g[..., None] * COAT["clay"][i]).sum(1) / g.sum(1)[:, None], ramp(.040, .018, d[:, 0]) * ramp(.18, .32, p[:, 0])


def torn(own, p, stroke, seam):
    """Two clays, not a spray of colour. Seven pictures laid over each other give the colours softly, as if out of focus; on every single one the slate meets the rust along a torn seam, and a stroke is of the one or of the other. The two lobes of the lip lie in between, brown, with a soft edge of their own."""
    L = np.log(np.maximum(own, 1e-4)); x, y, z = p.T; hue = L - L[:, [1]]; a, b = (np.median(hue[q], 0) if q.any() else np.zeros(3) for q in ((x > .34) & (x < .54) & (z > .72) & (z < .88), (x > .665) & (z > .84))); d = b - a
    if d @ d < 1e-6: return own
    g = (hue - a) @ d / (d @ d); seam = seam + .030 * np.exp(-((z - .708) / .034) ** 2); slate = ramp(-.009, .009, seam + .019 * np.clip(stroke, -1.2, 1.2) + .017 * noise(p * (.25, 1, 1), .010, 131, 2) + .020 * noise(p, .034, 132) + .008 * noise(p, .008, 136, 2)); lobe = ramp(.846, .828, z + .052 * np.exp(-(y / .017) ** 2) + .010 * noise(p, .022, 134) + .006 * noise(p, .006, 135, 2)) * ramp(.715, .735, z)
    light = L[:, 1]; inner, outer = (light[q] if q.any() else light for q in ((seam > .06) & (z > .84), (seam > -.13) & (seam < -.07) & (z > .78))); dark, bright = np.percentile(inner, 55), np.median(outer); close = ramp(.085, .045, np.abs(seam)) * ramp(.790, .815, z); L = L + ((slate * (np.minimum(light, dark) - light) + (1 - slate) * (np.maximum(light, bright - .06) - light)) * close - .14 * slate * (1 - lobe) * ramp(.715, .745, z))[:, None]      # what is torn is torn in light and dark too; and the slate is darker than it looks, because it shines
    skin = np.maximum(g, 1.35) * (1 - lobe) + np.clip(g + .15 * noise(p * (1, 1, .40), .015, 141, 2) + .10 * noise(p, .030, 142), .42, .92) * lobe; return np.exp(L + (((g + (np.minimum(g, .38) - g) * ramp(-.090, -.045, seam)) * (1 - slate) + skin * slate - g))[:, None] * d + slate[:, None] * (1 - lobe)[:, None] * (np.array([.105, 0, -.085]) + ramp(.095, .010, seam)[:, None] * np.array([-.050, -.130, -.165])))


def rusty(own, p, d, much):
    """In the coat the pictures disagree a little about the hue from one stroke to the next, and that looks olive. The coat is one clay: light and dark stay, the hue becomes that of the rust all round."""
    if "clay" not in COAT: return own
    spot = COAT["spot"].astype(np.float64); rust = places(spot, d, np.zeros(len(spot)))[0] < -.055; C = np.log(np.maximum(COAT["clay"][rust], 1e-4)); q = p.copy(); q[:, 1] = np.abs(p[:, 1]); far, i = cKDTree(spot[rust]).query(q, k=min(90, int(rust.sum())), workers=-1); g = np.exp(-(far / .028) ** 2) + 1e-12; g /= g.sum(1)[:, None]
    hue = np.einsum("ij,ijk->ik", g, (C - C[:, [1]])[i]); L = np.log(np.maximum(own, 1e-4)); return np.exp(L + (hue + np.array([.02, 0, -.02]) - (L - L[:, [1]])) * (.85 * much)[:, None])


def even(v, t, full):
    """Where the clay is smooth its points slide along the skin until they lie evenly: slivers would show as nicks as soon as he opens his mouth. The shape stays."""
    tree = cKDTree(full["v"]); i = tree.query(v, workers=-1)[1]; free = ramp(.45, .85, full["calm"][i].astype(np.float64))[:, None]; a = spread(t, len(v))
    for _ in range(30): n = normals(v, t).astype(np.float64); d = a @ v - v; v = v + .5 * free * (d - (d * n).sum(1, keepdims=True) * n)
    return v


def main():
    d = dict(np.load(OUT / "form.npz")); full = np.load(OUT / "clay.npz"); q = dict(np.load(OUT / "thin.npz")); q["v"] = even(q["v"].astype(np.float64), q["t"], full).astype(np.float32); far, i = cKDTree(full["v"]).query(q["v"], k=3, workers=-1); w = 1 / (far + 1e-6); w /= w.sum(1, keepdims=True); mean = lambda a: (a[i] * (w if a.ndim == 1 else w[..., None])).sum(1)      # what the full skin knows is handed to the thinner one
    c = {k: mean(full[k]) for k in ("height", "along", "calm", "proud")}; c["stroke"] = full["stroke"][i[:, 0]]; p = q["v"].astype(np.float64) + mean(full["even"].astype(np.float64) - full["v"]); x, y, z = p.T; ay = np.abs(y); proud = c["proud"]; h = c["height"]; calm = c["calm"]; m = measures(); k = int(c["stroke"].max()) + 1; r = np.random.default_rng(9)
    L = np.load(OUT / "strokes.npz")["line"]; spot = L[:, 3]; mix = r.normal(0, 1, (k, 2)); M, G = mask(p, d, proud); m0, g0 = mask(spot[:k].astype(np.float64), d, np.zeros(k)); on = .32 * ramp(.0004, .0020, h) * ramp(.85, .40, calm)      # near the border every stroke is of one clay or of the other
    M = M + (m0[c["stroke"]] + .022 * mix[c["stroke"], 0] - M) * on; G = G + (g0[c["stroke"]] + .046 * mix[c["stroke"], 1] - G) * np.minimum(2.5 * on, 1); high_up = ramp(.86, .96, z); grey, leg = ramp(0, 1, (M + .010 + .010 * high_up + .035 * high_up * noise(p * (.18, 1, 1), .016, 119, 2)) / (.046 + .034 * high_up)), ramp(-.026, .014, G + .026 * noise(p * (1, 1, .20), .013, 133) + .016 * noise(p * (1, 1, .45), .034, 138))      # up the bridge of the nose the dark fades slowly
    one, warm = r.normal(0, 1, k)[c["stroke"]] * (1 - calm), r.normal(0, 1, k)[c["stroke"]] * (1 - calm); cloud = noise(p, .16, 110)
    pale = ramp(.44, .30, z) * .7 + .5 * ramp(.86, .74, z) * ramp(.36, .46, x); back = ramp(.62, .90, z) * ramp(.16, .02, np.abs(y) + .05 * cloud) * (1 - ramp(.2, .4, x)); coat = RUST + (PALE - RUST) * (.7 * pale)[:, None] + (lin(172, 104, 67) - RUST) * (.8 * back)[:, None]
    low = ramp(.0008, -.0024, h) * (1 - calm) + .22 * calm * ramp(-.0003, -.0019, h) * ramp(.012, .004, proud); high = ramp(.0020, .0052, h) * (.35 + .65 * c["along"]); coat = coat + (DEEP - coat) * (.45 * low)[:, None] + (TIP - coat) * (.55 * high)[:, None]; coat = coat * np.exp(.055 * one + .075 * cloud)[:, None] * (1 + .03 * warm[:, None] * np.array([1, -.6, -1]))
    top = ramp(.80, .90, z); snout = GREY + (NOSE - GREY) * (ramp(.66, .72, x) * .55 + .35 * top)[:, None] + (LIP - GREY) * (.85 * np.exp(-((z + .012 * noise(p, .05, 113) - .748) / .044) ** 2) * ramp(.58, .66, x) * (1 + .5 * noise(p, .028, 118)).clip(0, 1.2))[:, None]; shin = SHIN + (FOOT - SHIN) * ramp(.14, .04, z)[:, None]; shin = shin + (RUST - shin) * (.55 * ramp(.060, .000, G) * ramp(-.2, 1.1, noise(p * (1, 1, .16), .011, 139)))[:, None]      # below the last strokes some rust is rubbed into the brown
    pad = ramp(1.12, .78, np.sqrt((y / .092) ** 2 + ((z - d["spots"][1][2] - .003) / .047) ** 2) + .10 * noise(p, .03, 115)) * ramp(.62, .66, x); snout = snout + (lin(67, 58, 52) - snout) * (.42 * pad)[:, None]; snout = snout * (1 + .13 * noise(p * (.35, 1, 1), .022, 116))[:, None]      # the pad of the nose is darker, and the rest was rubbed with a thumb, not sprayed
    col = coat + (shin - coat) * leg[:, None]; col = col + (snout - col) * grey[:, None]; base = proud[cKDTree(p).query(spot[:k], workers=-1)[1]][c["stroke"]]; stands = proud + (np.minimum(base, proud) - proud) * ramp(.0002, .0014, h) * ramp(.95, .70, calm); e = (ramp(.005, .014, stands) * ramp(1.65, 1.35, np.sqrt(((x - m["ear"][0]) ** 2 + (z - m["ear"][2] - .004) ** 2 + (ay - m["ear"][1]) ** 2)) / m["ear"][3]))[:, None]; col = col + (EAR * (1 + .10 * noise(p, .03, 100))[:, None] - col) * e
    o = p - d["eye"] * np.c_[np.ones(len(p)), np.sign(y), np.ones(len(p))]; near = ramp(.108, .050, np.sqrt((o * o).sum(1)) + .008 * noise(p, .02, 111)) * ramp(.3, .8, calm); col = col + (LID * (1 + .06 * noise(p, .02, 112))[:, None] - col) * (.60 * near)[:, None]      # the lids are thumbed smooth and a little greyer
    own, much = his(p); own = torn(own, p, r.normal(0, 1, k)[c["stroke"]] * ramp(.0002, .0016, h), places(p, d, proud)[0] - .010); own = rusty(own, p, d, ramp(-.030, -.080, places(p, d, proud)[0] - .010) * (1 - near)); round_ear = np.sqrt((x - m["ear"][0]) ** 2 + (z - m["ear"][2] + .012) ** 2 + (ay - m["ear"][1]) ** 2) / m["ear"][3]; own = own * (1 - near[:, None] * (np.array([.00, .02, .09]) + np.array([.17, .21, .25]) * ramp(.935, .915, z)[:, None])); much = much * (1 - e[:, 0]) * ramp(1.10, 1.75, round_ear); bare = np.maximum(calm, grey)[:, None]; hand = np.exp((np.log(coat / RUST) - np.log(coat / RUST)[(much > .5) if much.any() else slice(None)].mean(0)) * (1 - ramp(.2, .9, bare))) * (1 + bare * (.09 * noise(p * (.35, 1, 1), .022, 116) + .06 * noise(p, .035, 96))[:, None]); col = col + (own * hand - col) * much[:, None]      # the clay of his own pictures, and what the tool and the thumb left in it
    up_ = np.where(y > 0, o @ d["turn"][0][1], o @ d["turn"][1][1]); rim = ramp(1.115, 1.075, np.sqrt((o * o).sum(1)) / float(d["ball"])) * ramp(-.0190, -.0160, up_); col = col + (lin(30, 26, 25) - col) * rim[:, None]      # inside the lids, where they lie on the ball, it is dark
    hole = d["spots"][1] * np.array([1, 1, 1.]); w3 = np.array([.62, .78, .06]); w3 /= np.linalg.norm(w3); u = p * np.c_[np.ones(len(p)), np.sign(y), np.ones(len(p))] - hole; deep = -(u @ w3); col = col + (lin(26, 21, 19) - col) * (ramp(.0070, .0125, deep) * ramp(.0175, .0125, np.sqrt(np.maximum((u * u).sum(1) - deep ** 2, 0))) * ramp(.05, .04, deep))[:, None]      # and in the nostrils
    for s in (1, -1):      # the hollow of the ear lies in its own shade
        turn = m["ear"][4] + ODD[s]["turn"]; T = frame((turn, s * np.sqrt(max(.1, 1 - turn * turn)), -.10)); q_ = (p - np.array((m["ear"][0], s * m["ear"][1], m["ear"][2] + ODD[s]["high"]))) @ T.T; col = col * (1 - .40 * e[:, 0] * ramp(1.05, .45, np.sqrt((q_[:, 0] / .030) ** 2 + ((q_[:, 1] + .004) / .042) ** 2)) * ramp(-.022, -.010, q_[:, 2]) * (y * s > 0))[:, None]
    along = u[:, 0] * w3[1] - u[:, 1] * w3[0]; ahead_, over_ = along * .936 - u[:, 2] * .352, along * .352 + u[:, 2] * .936; col = col * (1 - .52 * ramp(.0270, .0070, np.sqrt(along ** 2 + (1.15 * (u[:, 2] - .0060)) ** 2 + (.5 * deep) ** 2)))[:, None]      # the clay sinks into the nostril, softly from above
    fold = ramp(1.35, .45, np.sqrt((ahead_ / .0190) ** 2 + ((over_ + .0118) / .0058) ** 2)) * ramp(.0060, .0010, deep) * (x > .6); col = col * (1 + fold[:, None] * np.array([.62, .60, .56]))      # and the fold under it is worn paler by the thumb
    smooth = np.maximum(calm, e[:, 0]); col = col * (1 + smooth * (.07 * noise(p, .035, 96) + .05 * noise(p, .008, 97, 2)))[:, None]
    hide = np.maximum.reduce([grey, leg, .55 * e[:, 0]]) * ramp(.10, .75, smooth)      # where the clay was closed with a thumb: actor.py gives it another surface
    line = mouth_line(y, m); half = m["mouth"][0]; front = d["mouth"][2]; mid = m["mouth"][2]; c0 = np.array([front - .080, 0, mid - .002]); to = c0 - p; to /= np.linalg.norm(to, axis=1, keepdims=True); inside = ramp(1.30, 1.10, np.sqrt((((p - c0) / (.095, .056, .034)) ** 2).sum(1))) * ramp(.05, .35, (normals(p, q["t"]) * to).sum(1)); col = col + (lin(150, 76, 66) * ((.22 + .78 * ramp(front - .150, front - .070, x)) * (1 - .96 * ramp(front - .085, front - .058, x)))[:, None] - col) * inside[:, None]; hide = hide * (1 - inside); crack = np.exp(-((z - line) / .0046) ** 2) * ramp(.60, .64, x) * ramp(half * 1.25, half, np.abs(y)); col = col * (1 - .62 * crack)[:, None] * (1 - .34 * np.exp(-((z - line + .0065) / .0085) ** 2) * ramp(.60, .64, x) * ramp(half * 1.15, half * .90, np.abs(y)) * (z < line))[:, None]
    worn = 1 + .22 * noise(p, .055, 121) + .10 * noise(p, .016, 122); polish = np.maximum.reduce([grey * (.62 + .22 * pad + .10 * top), .50 * leg, .32 * near, .40 * e[:, 0], .13 * high * (1 - smooth)]) * (1 - inside) * (1 - low); polish = np.clip(polish * worn, 0, 1) * (1 - ramp(.0005, .0050, deep) * ramp(.0190, .0140, np.sqrt(np.maximum((u * u).sum(1) - deep ** 2, 0))) * ramp(.05, .04, deep))      # where a thumb went over the clay until it shone: the nose most, then the lids, the legs and the ears; a cut is raw
    assert np.isfinite(col).all() and .02 < col[:, 1].mean() < .4, "something ate the colours"
    np.savez(OUT / "skin.npz", v=q["v"], t=q["t"], even=p.astype(np.float32), col=np.clip(col, .001, 1).astype(np.float32), wet=np.clip((.15 + .75 * ramp(front - .110, front - .050, x)) * inside + .35 * crack, 0, 1).astype(np.float32), ear=ramp(.002, .014, proud).astype(np.float32), smooth=smooth.astype(np.float32), hide=hide.astype(np.float32), polish=polish.astype(np.float32)); print("painted", len(p))


if __name__ == "__main__":
    main()
