"""What hands left on him where the clay was closed, on the nose and on the legs: the flats a thumb pressed, the print of that thumb in some of them, streaks along the way it rubbed, a few scratches of the tool, and a fold or two where the foot is bent forward.

Without this the nose and the legs were as even as if they had been sprayed. paint.py calls it, after the coat is on and before the colours: marks() moves the skin by less than half a millimetre, and says where a print is and how the clay was streaked.
"""
import numpy as np
from scipy.spatial import cKDTree
from bodies import height
from helpers import flow, noise, normals, ramp, stood, unit


def streaks(p, way, wide, long, seed):
    """Soft streaks along the way a thumb went, about -1 to 1: clouds, drawn out in that direction."""
    out = 0      # wide: about a third of what one sees as the width of a streak
    for s in np.linspace(-1, 1, 2 * int(np.ceil(long / wide)) + 1): out = out + noise(p + (s * long) * way, wide, seed, 1)
    return np.clip(out / max(np.std(out), 1e-6) / 2, -1.5, 1.5)


def rubbed(p, n, leg, lips=1.):
    """Which way he was rubbed: the lips from top to bottom, the bridge and the sides of the nose along the coat that ends there, the legs lengthwise."""
    f = flow(p, n); x, y, z = p.T; down = np.array([0, 0, -1.]) - n * (n @ np.array([0, 0, -1.]))[:, None]; lips = lips * ramp(.845, .800, z) * ramp(.60, .66, x)
    e = 1e-3; q = stood(p); length = np.stack([(stood(p + e * np.eye(3)[k])[:, 2] - q[:, 2]) / e for k in range(3)], 1); length = length - n * (length * n).sum(1, keepdims=True)
    f = unit(f * (1 - lips)[:, None] + unit(down) * lips[:, None]); return unit(f * (1 - leg)[:, None] + unit(length) * leg[:, None])


# Where a thumb pressed on his nose, seen from the front half of his head: the spot (x, out to the side, up), how round and how long the flat is, which way it is turned, how deep, and how much of the print stayed
NOSE = [((.700, .055, .945), .030, 1.35, .5, .0016, .8), ((.640, -.070, .955), .027, 1.20, -.7, .0013, .0), ((.735, -.018, .905), .026, 1.30, .2, .0014, .7), ((.690, .105, .880), .024, 1.25, 1.2, .0012, .0),
        ((.690, -.108, .905), .029, 1.30, -1.1, .0017, .9), ((.715, .090, .800), .032, 1.40, 1.4, .0018, .9), ((.725, -.070, .770), .030, 1.35, -1.3, .0016, .5), ((.660, -.115, .790), .028, 1.20, .4, .0014, .0),
        ((.655, .112, .755), .024, 1.30, -.5, .0012, .6), ((.700, -.050, .690), .024, 1.50, .1, .0012, .0), ((.690, .045, .684), .022, 1.40, -.2, .0011, .6)]
# And where the tool slipped: from where, which way (seen on the skin: along x, to the side, up), how long, how wide, how deep
SLIPS = [((.742, .012, .893), (0, .5, 1), .017, .0021, .0013), ((.741, .024, .888), (0, .3, 1), .012, .0019, .0011), ((.700, -.040, .944), (1, .1, -.6), .046, .0024, .0009), ((.672, .030, .965), (1, -.1, -.6), .038, .0020, .0008),
         ((.690, -.112, .845), (1, 0, .35), .030, .0022, .0009), ((.725, .085, .770), (.1, .3, -1), .034, .0021, .0008), ((.722, -.092, .815), (0, -.2, -1), .026, .0024, .0009), ((.700, .108, .850), (1, 0, -.3), .022, .0020, .0008)]


def flat(o, n, r, long, turn, deep, seed, bowl=.06):
    """One push of a thumb, for the points round it (o: from its middle): the clay gives way to a nearly level spot with a soft step round it, never a neat oval. Gives how far each point goes along the way it was pushed, where on the thumb it was, and how much it was touched."""
    k = np.median(n[np.linalg.norm(o, axis=1) < .5 * r], 0); k /= np.linalg.norm(k); a = np.cross([0, .3, 1.], k); a /= np.linalg.norm(a); b = np.cross(k, a); a, b = a * np.cos(turn) + b * np.sin(turn), b * np.cos(turn) - a * np.sin(turn)
    u, v, w = o @ a, o @ b, o @ k; far = np.sqrt((u / r) ** 2 + (v / (r * long)) ** 2) + .16 * noise(o, .9 * r, seed, 2); touch = ramp(1.05, .62, far) * ramp(.35, .7, n @ k) * ramp(.60 * r, .40 * r, np.abs(w)); over = w + deep - bowl * (u * u + v * v) / r; soft = .0011      # level, only a breath of a hollow, and it runs out where the skin falls away
    return -k * (np.logaddexp(0, over / soft) * soft * touch)[:, None] + k * (.10 * deep * np.exp(-((far - 1.16) / .16) ** 2) * ramp(.2, .6, n @ k))[:, None], np.stack([u, v], 1), touch


def slip(o, n, way, long, wide, deep, seed):
    """A short scratch or fold: a groove that begins and ends in nothing, with the clay it pushed up along one side."""
    k = np.median(n[np.linalg.norm(o, axis=1) < max(.3 * long, .004)], 0); k /= np.linalg.norm(k); a = np.array(way, float); a -= k * (a @ k); a /= np.linalg.norm(a); b = np.cross(k, a); u, v = o @ a, o @ b; r = np.random.default_rng(seed); v = v + .10 * long * r.uniform(-1, 1) * ((2 * u / long) ** 2 - .4) + .0016 * noise(o, .012, seed, 1)
    ends = np.clip(1 - (2 * u / long) ** 2, 0, 1) * ramp(.2, .6, n @ k); return k * (-deep * np.exp(-(v / wide) ** 2) * ends + .30 * deep * np.exp(-((v - 2.0 * wide) / (1.1 * wide)) ** 2) * ends)[:, None]


def marks(p, n, nose, leg, d, lobe, hem):
    """p: the skin as it was modelled. nose and leg: how much a spot belongs to the clay that was closed there (0 to 1). lobe: how much of it is one of the two lobes of the lip, which are smoother than the rest; hem: how near it is to the last strokes of the coat, which go on in the slate as fine short lines. Gives how far every point moves, the print on it (where on the thumb, and how much), the streaks and those lines (above zero a ridge, below a cut)."""
    move = np.zeros((len(p), 3)); prints = np.zeros((len(p), 3)); streak = np.zeros(len(p)); line = np.zeros(len(p)); closed = np.maximum(nose, leg); own = np.flatnonzero(closed > .01); tree = cKDTree(p)
    way = rubbed(p[own], n[own], leg[own]); fine, broad = streaks(p[own], way, .0021, .034, 201), streaks(p[own], way, .0052, .050, 202); patch = (.62 + .75 * noise(p[own], .034, 203)).clip(.12, 1.4) * (1 - .45 * nose[own]) * (1 - .70 * lobe[own]); s = (.75 * fine + .45 * broad) * patch; streak[own] = s * closed[own]
    move[own] += n[own] * ((.00055 * nose[own] + .00040 * leg[own]) * fine + (.00080 * nose[own] + .00090 * leg[own]) * broad)[:, None] * patch[:, None]
    i = np.flatnonzero(hem > .01); k = np.searchsorted(own, i); k = np.where(own[np.minimum(k, len(own) - 1)] == i, k, -1); i, k = i[k >= 0], k[k >= 0]; t = streaks(p[i], way[k], .0017, .012, 221) + .5 * noise(p[i], .016, 222); line[i] = (ramp(.25, .95, -t) - ramp(.25, .95, t)) * hem[i]; move[i] += n[i] * (np.where(line[i] > 0, .00045, .00100) * line[i])[:, None]
    def near(at, r): i = np.array(tree.query_ball_point(at, r)); return i[np.linalg.norm(p[i] - at, axis=1) < r] if len(i) else i
    def push(at, r, long, turn, deep, ink, seed, on, bowl=.06):
        i = near(at, 1.5 * r * long)
        if len(i) < 50: return
        go, where, touch = flat(p[i] - at, n[i], r, long, turn, deep, seed, bowl); go = go * on[i][:, None]; move[i] += go; much = ink * touch * on[i] * (.50 + 1.1 * noise(p[i], .030, seed + 1)).clip(0, 1); new = much > prints[i, 2]; prints[i[new]] = np.c_[where[new] + (.15 * r, -.35 * r), much[new]]
    def scratch(at, way, long, wide, deep, seed, on):
        i = near(at, .7 * long)
        if len(i) > 30: move[i] += slip(p[i] - at, n[i], way, long, wide, deep, seed) * on[i][:, None]
    home = "home" in d; r = np.random.default_rng(77 if home else 7)
    spots = own[(nose[own] > .9)]; skin_ = cKDTree(p[spots])
    for k, (at, size, long, turn, deep, ink) in enumerate(NOSE):          # the one that yawns has a nose of another shape: there the flats lie anywhere on it
        at = p[r.choice(spots)] if home else p[spots[skin_.query(at)[1]]]; push(at, size, long, turn, .8 * deep, .6 * ink, 300 + 3 * k, nose, .13)
    for k, (at, way_, long, wide, deep) in enumerate(SLIPS): at = p[r.choice(spots)] if home else p[spots[skin_.query(at)[1]]]; scratch(at, way_, long, wide, .45 * deep, 400 + k, nose)
    # the legs: flats all round, none where the last one is, long scratches, and folds low down in front
    legs = own[leg[own] > .9]
    if len(legs):
        up = height(*p[legs].T); pick = r.permutation(len(legs))[:4000]; taken = []
        for i in pick:
            at = p[legs[i]]; big = up[i] > .085; size = r.uniform(.021, .031) if big else r.uniform(.010, .015)      # on the shins the whole thumb, between the toes only its tip
            if len(taken) >= 44: break
            if up[i] < .022 or any(np.linalg.norm(at - t) < (.058 if big else .036) for t in taken): continue
            taken.append(at); push(at, size, r.uniform(1.15, 1.6), r.uniform(-.5, .5), r.uniform(.0024, .0040) if big else r.uniform(.0010, .0016), max(0, r.uniform(-.5, 1)) * big, 500 + 3 * len(taken), leg * (ramp(.045, .070, height(*p.T)) if big else 1))
        for k, i in enumerate(r.permutation(len(legs))[:26]): scratch(p[legs[i]], way[np.searchsorted(own, legs[i])] + r.normal(0, .12, 3), r.uniform(.025, .055), r.uniform(.0018, .0028), r.uniform(.0008, .0016), 700 + k, leg)
        ankle = np.flatnonzero((up > .062) & (up < .105)); taken = []
        for i in r.permutation(ankle)[:3000]:
            at = p[legs[i]]; lay = np.cross(n[legs[i]], way[np.searchsorted(own, legs[i])])
            if len(taken) >= 11: break
            if any(np.linalg.norm(at - t) < .045 for t in taken): continue
            taken.append(at); scratch(at, lay + r.normal(0, .25, 3), r.uniform(.028, .050), r.uniform(.0026, .0040), r.uniform(.0018, .0034), 800 + len(taken), leg)
    return move, prints, streak, line
