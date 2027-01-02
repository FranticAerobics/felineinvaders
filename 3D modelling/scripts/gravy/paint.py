"""The colours: rust clay on the coat, darker down in the cuts and paler on the ridges, and slate to dark brown on the muzzle and the lower legs.

    ../../tools/venv/bin/python paint.py      reads raw/clay.npz, raw/thin.npz and raw/form.npz, writes raw/skin.npz: the skin as it is used, with its colours
"""
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from bodies import ASLEEP
from form import CRISP, ODD, OUT, SIT, SLIT, around, beside, eared, height, frame, hall, mouth_line, measures, nicked, opening
import hands, yawning
from helpers import COAT, apart, noise, normals, places, ramp, spread, still, stood
if SIT: import bodies; figure = bodies.own()

lin = lambda *c: (np.array(c) / 255.) ** 2.2
RUST, DEEP, TIP, PALE = lin(180, 99, 50), lin(104, 44, 13), lin(191, 109, 57), lin(181, 102, 54)      # the clay without its shine: dry clay throws a dull light back that makes it paler than it is, so what lies under it is deeper than what one sees
GREY, NOSE, LIP, SHIN, FOOT, EAR, LID = lin(121, 91, 66), lin(97, 73, 54), lin(120, 80, 56), lin(127, 91, 65), lin(138, 102, 77), lin(143, 102, 76), lin(140, 89, 60)
RUBBED, THUMBED = np.array([.25, .125, -.46]), np.array([.12, .19, .14])                                       # what was read out of the pictures is clay with its dull shine on it; this takes the shine off; the upper lids have a little of it
SLATE = lin(101, 78, 62)                                                  # the lips themselves: a dark roll all round, narrow while the mouth is shut and broad when it is stretched open

if SIT: SHIN, FOOT = (lin(*k) for k in figure.SHIN)


def mask(p, d, proud):
    """How grey-brown the clay is: the muzzle, in patches up the bridge of the nose and never along a line, and the legs."""
    x, y, z = p.T; ay = np.abs(y); muzzle, _, leg, _, _ = places(p, d, proud); m = muzzle - .026 * ramp(.88, .76, z) * ramp(.05, .11, ay) + .012 * np.sign(y) * ramp(.02, .08, ay)
    m = m + .016 * noise(p, .075, 103) + .008 * noise(p, .022, 104) + .005 * noise(p * (.22, 1, 1), .017, 114, 2); half, mid = d["mouth"][:2]; m = m + .012 * np.exp(-((ay - half) / .020) ** 2 - ((z - mid) / .016) ** 2) * ramp(.48, .54, x)      # the corners of the mouth belong to the skin
    return m, leg + .006 * noise(p, .06, 107) + .004 * noise(p, .018, 108) + .012 * np.sign((x - .17 * SIT) * y) + .006 * np.sign(y)


def his(p):
    """The colour of the clay on his head, read out of seven of his pictures once the lamps are taken away (likeness/clay.py), the same on both sides; and how much it counts: on the neck it hands over to the coat. On top between the ears the pictures show only the dark rim of him, so there he is never darker than the clay in front of it."""
    if "clay" not in COAT: return np.ones((len(p), 3)), np.zeros(len(p))
    q = p.copy(); q[:, 1] = np.abs(p[:, 1]); d, i = cKDTree(COAT["spot"]).query(q, k=8, workers=-1); g = np.exp(-(d / .008) ** 2) + 1e-9; own = (g[..., None] * COAT["clay"][i]).sum(1) / g.sum(1)[:, None]; crown = ramp(.46, .38, p[:, 0]) * ramp(.95, 1., p[:, 2]); return own * np.maximum(1, .15 / np.maximum(own[:, 1], 1e-3))[:, None] ** crown[:, None], ramp(.040, .018, d[:, 0]) * ramp(.18, .32, p[:, 0]) * (1 if SIT else np.maximum(ramp(.76, .90, .761 * p[:, 0] + .649 * p[:, 2]), ramp(.90, .96, p[:, 2])))      # behind the cheek and under the jaw the pictures are dark because he stands in his own shade there, and he does that here as well


def dome(y, z):
    """On his forehead the grey ends in a broad round dome: how much further up it goes in the middle than the smooth clay does."""
    return .034 * np.exp(-(y / .042) ** 2) * ramp(.88, .92, z)


def torn(own, p, d_, stroke, seam, h, lap=0., drag=0., streak=0., who=None):
    """Two clays rubbed into each other with a thumb. Seven pictures laid over each other give the colours softly, as if out of focus, and every one of them alone turns from rust to slate over a good four centimetres, always at the same distance from the nose. In that band they were dragged into each other along the strokes, in streaks and tongues (drag), or it looks sprayed; every cord of the coat is a little more of the one clay or of the other, the dark lies down in the cuts and the rust stays on the ridges. The two lobes of the lip are brown, with a soft edge of their own. who: which strand a spot is on and how much: a strand is one roll of clay, rust or slate from its root to its tip, so where the two clays meet single rust strands lie over the grey."""
    L = np.log(np.maximum(own, 1e-4)); x, y, z = still(p, d_).T; hue = L - L[:, [1]]; a, b = (np.median(hue[q], 0) if q.any() else np.zeros(3) for q in ((x > .34) & (x < .54) & (z > .72) & (z < .88), (x > .665) & (z > .84))); d = b - a
    if d @ d < 1e-6: return own
    g = (hue - a) @ d / (d @ d); t = seam + np.interp(z, [.70, .76, .82, .86, .90, .94], [-.020, .000, -.004, -.007, -.002, -.010]) + dome(y, z) + (1 - .45 * ramp(.89, .94, z)) * (.0030 * np.clip(stroke, -1.4, 1.4) + .0070 * drag) + .007 * noise(p * (.6, 1, 1), .036, 132) + .009 * ramp(-.0004, -.0032, h) - .006 * ramp(.0002, .0016, h); soft = (.031 + .006 * ramp(.80, .84, z) - .012 * ramp(.91, .94, z)) * (1 + .25 * noise(p, .055, 133)).clip(.35, 2) * 1.05; t, soft = strand(t, soft, who, .006) if who else (t, soft); slate = ramp(-soft, soft, t); lobe = ramp(.850, .820, z + .013 * streak + .052 * np.exp(-(y / .017) ** 2) + .010 * noise(p, .022, 134) + .006 * noise(p, .006, 135, 2)) * ramp(.715, .735, z) * (.92 + .20 * streak).clip(.3, 1)
    L = L - ((.11 + .15 * ramp(.70, .74, z)) * lobe)[:, None]; light = L[:, 1]; inner, outer = (light[q] if q.any() else light for q in ((seam > .06) & (z > .84), (seam > -.13) & (seam < -.07) & (z > .78))); dark, bright = np.percentile(inner, 55), np.median(outer); close = ramp(.095, .050, np.abs(seam)) * ramp(.790, .815, z) * ramp(.935, .905, z); L = L + ((slate * (np.minimum(light, dark) - light) + (1 - slate) * (np.maximum(light, bright - .24) - light)) * close)[:, None] + np.exp(-((seam - .018) / .034) ** 2)[:, None] * (ramp(.84, .80, z)[:, None] * np.array([.10, .15, .25]) + ramp(.89, .86, z)[:, None] * np.array([.21, .00, -.17])) - (.08 * np.exp(-((seam + .030) / .034) ** 2) * ramp(.83, .87, z))[:, None]      # light and dark turn with it, and beside the last strokes some of the rust is rubbed into the slate; the last rust beside the bridge is a little deeper, the lamp makes it light enough
    L = L + (.55 * lap * (bright - .12 + .16 * noise(p, .012, 164) - L[:, 1]).clip(0, None))[:, None]      # a tongue that lies over the grey has the light of the coat it comes from
    skin = np.clip(g, .98, 1.12) * (1 - lobe) + np.clip(g + .15 * noise(p * (1, 1, .40), .015, 141, 2) + .10 * noise(p, .030, 142), .80, 1.02) * lobe; rust = np.minimum(g, .06 + .32 * ramp(-.085, -.005, seam)); L = L + ((rust * (1 - slate) + skin * slate - g))[:, None] * d
    middle = np.exp(-(y / .032) ** 2)[:, None]; tint = lambda *k: np.stack([np.interp(z, TINT[0], q) for q in k], 1); band = [map_coordinates(np.array(q) / 100., [np.interp(z, (.70, .76, .82, .88, .94), range(5)), np.interp(seam + .005, (-.04, -.01, .02, .05, .08), range(5))], order=1, mode="nearest") * ramp(-.055, -.020, seam) * ramp(.125, .085, seam) for q in BAND]; L = L + np.stack([band[0] + band[1], band[0], band[0] + band[2]], 1); return np.exp(L + (slate ** 2.5)[:, None] * (tint(*TINT[1:4]) * (1 - middle) + tint(*TINT[4:]) * middle))


def nosed(col, coat, p, d, edge, drag, streak, who):
    """His nose, as it is on his very first pictures, where one sees it best: a warm dark taupe, as dull as chocolate that was kept too long, from the bridge down both sides of the box to the lip, in one piece. Round the nostrils and between them it is darkest, and that dark runs down the split in a funnel; only the two soft cushions of the lip beside it are a little warmer and lighter. Towards the coat it ends within a finger's breadth, torn along the strokes, and there is nothing between the two clays: no ring, no olive, no pink. So the coat next to it is the plain rust of the cheek behind it.
    edge: how far inside the nose a spot lies. Gives the colours, and how much of the nose a spot is."""
    x, y, z = still(p, d).T; ay = np.abs(y); r = np.random.default_rng(71); top = ramp(.90, .95, z); ring = np.flatnonzero((edge > -.16) & (edge < -.10) & (x > .44) & (z > .70)); ring = r.choice(ring, min(4000, len(ring)), replace=False); far = np.flatnonzero((edge > -.13) & (x > .38)); w, i = cKDTree(p[ring]).query(p[far], k=40, workers=-1); w = np.exp(-(w / .050) ** 2) + 1e-9; k = np.log(np.maximum(col[ring], 1e-4) / coat[ring]); k = np.median(k, 0) + .6 * (k - np.median(k, 0)); pure = coat[far] * np.exp((k[i] * w[..., None]).sum(1) / w.sum(1)[:, None]); col = col.copy(); col[far] += (pure - col[far]) * ramp(-.120, -.065, edge[far])[:, None]
    t = edge + .0075 * np.clip(drag, -1.5, 1.5) + .0050 * noise(p, .024, 311) + .0030 * noise(p, .009, 312, 2); soft = .0150 + .0120 * top; t, soft = strand(t, soft, who, .0035); on = ramp(-soft, soft, t); rust = np.median(pure[(edge[far] < -.05) & (z[far] > .90)], 0) if ((edge[far] < -.05) & (z[far] > .90)).any() else np.median(pure, 0); B = rust * NOSED * np.interp(z, [.700, .760, .815, .865, .900, .940], [.84, .82, .78, .82, .95, 1.])[:, None]
    funnel = np.interp(z, [.700, .760, .800, .830, .850, .870, .892, .912], [.010, .013, .020, .040, .078, .100, .098, .060]); dark = ramp(1.28, .72, ay / funnel + .10 * noise(p, .020, 313) + .05 * streak) * ramp(.925, .895, z) * ramp(.615, .675, x); lobe = ramp(1.25, .55, np.sqrt(((ay - .055) / .042) ** 2 + ((z - .782) / .052) ** 2) + .12 * noise(p, .022, 314)) * ramp(.620, .675, x) * (1 - dark)
    nose = B * np.exp(.030 * noise(p * (.5, 1, 1), .050, 315) + .025 * noise(p, .008, 316, 2) + .03 * streak)[:, None] * (1 - .26 * dark)[:, None] * (1 + lobe[:, None] * np.array([.16, -.04, -.17])); return col + (nose - col) * on[:, None], on


NOSED = np.array([.490, .680, 1.010])                                     # the clay of his nose against the clay of his forehead, in red, green and blue


def strand(t, soft, who, wild):
    """How far over the border a spot is: the same for all of one strand, and every strand a little to one side or the other."""
    s, on = who; k = int(s.max()) + 1; much = np.bincount(s, on, k); mean = np.bincount(s, on * t, k) / np.maximum(much, 1e-9); mean = mean + wild * np.random.default_rng(611).normal(0, 1, k).clip(-1.8, 1.8); return t + (mean[s] - t) * .55 * on, soft * (1 - .25 * on)


# What was left between his nose and ours once both were seen through the seven cameras: by height, how much more red, green and blue, first at the sides, then down the middle, where he is greyest
TINT = np.array([[.70, .73, .77, .80, .82, .85, .89, .92, .95],
                 [.30, .32, .45, .27, .11, .00, .25, .10, -.10], [.40, .41, .39, .17, -.05, -.13, .11, .08, -.19], [.38, .37, .30, -.08, -.26, -.37, -.20, -.05, -.34],
                 [.12, .16, .25, .16, -.04, -.11, .10, .07, -.12], [.35, .30, .28, .14, -.02, -.10, .17, .24, -.09], [.36, .27, .28, .00, -.06, -.19, .08, .27, -.08]])


# And in the band where the two clays are rubbed into each other, by height (.70 to .94) and by distance from the line between them (-.04 to .08): how much lighter, redder and bluer, in hundredths, the middle of his laptop, crates and cart pictures. Half-mixed clay stays a warm brown; without this a pale violet ring lay round his nose
BAND = [[[0, 9, 0, 0, 0], [-2, 9, -4, -8, 0], [-3, 11, -2, -1, 4], [-2, 7, 0, 2, 0], [2, 11, 14, 14, 2]],
        [[1, 5, 1, 0, -2], [5, 5, 1, 0, -2], [6, 4, 1, 1, 0], [0, 0, 0, 2, 3], [-6, -10, -4, 0, 0]],
        [[0, -4, -6, -3, 2], [0, -8, -14, -7, 2], [0, -8, -20, -15, -4], [0, -4, -13, -13, -4], [4, -4, -12, -10, -4]]]


def mixed(col, slate, rust, much):
    """Two clays kneaded together only ever give what lies between the two. The colours read out of his pictures lose their red there before they lose their yellow, and that is olive: a greenish rim round his nose which no clay of his has. slate, rust: where each is pure; much: where they meet. Light and dark stay."""
    if not (slate.any() and rust.any()): return col
    L = np.log(np.maximum(col, 1e-4)); a, b = L[:, 0] - L[:, 1], L[:, 1] - L[:, 2]; a0, b0, a1, b1 = np.median(a[slate]), np.median(b[slate]), np.median(a[rust]), np.median(b[rust]); lift = (a0 + (a1 - a0) * np.clip((b - b0) / (b1 - b0), 0, 1) - a).clip(0, None) * much; return np.exp(L + lift[:, None] * np.array([.55, -.45, -.10]))


def rusty(own, p, d, much, near, plain):
    """In the coat the pictures disagree a little from one stroke to the next, about the hue and about light and dark, because their strokes do not lie where his do: that looks like olive and orange paint. The coat is one clay. Here it takes the colour of the rust all round, and what is light and dark on it comes from its own cords and cuts, in the light and in relief(). near: how much is added round the eyes and in the last strokes before the nose, where the colours stay as they were read, only without the shine; with it a pink ring lay round his nose."""
    if "clay" not in COAT: return own
    spot = COAT["spot"].astype(np.float64); rust = places(spot, d, np.zeros(len(spot)))[0] < -.055; C = np.log(np.maximum(COAT["clay"][rust], 1e-4)); C = C + ((np.log(.15) - C[:, 1]).clip(0, None) * ramp(.46, .38, spot[rust, 0]) * ramp(.95, 1., spot[rust, 2]))[:, None]; q = p.copy(); q[:, 1] = np.abs(p[:, 1]); far, i = cKDTree(spot[rust]).query(q, k=min(90, int(rust.sum())), workers=-1); g = np.exp(-(far / .028) ** 2) + 1e-12; g /= g.sum(1)[:, None]
    C = np.median(C, 0) + .4 * (C - np.median(C, 0)); calm = np.einsum("ij,ijk->ik", g, C[i]);      # under his chin and on his neck it is darker in the pictures, mostly because less light gets there
    L = np.log(np.maximum(own, 1e-4)); L = L + (calm + RUBBED - L) * much[:, None] + near; return np.exp(L - ((L - calm - RUBBED)[:, :2].max(1) - .02).clip(0, None)[:, None] * plain[:, None])      # and nowhere round his nose is the rust lighter than the coat, or it glows there


def relief(v, t):
    """What stands out of the skin round it, and what lies deeper, in thousandths: rims are above zero, cuts below. The clay asks it (actor.py): a rim dried first and is paler, down in a cut it is fresh and dark."""
    n = normals(v, t).astype(np.float64); a = spread(t, len(v)); q, out = v, 0
    for k in range(60):
        q = a @ q
        if k in (5, 59): out = out + (.6 if k == 5 else .4) * ((v - q) * n).sum(1)
    return 1000 * np.clip(out, -.006, .006)


def denser(v, t, d):
    """At the corners of the mouth, where the skin is drawn out most when he yawns, every triangle becomes four, or the rim would show corners."""
    half, mid, front = d["mouth"]; ay = np.abs(v[:, 1]); near = (np.abs(ay - 1.0 * half) < .036) & (np.abs(v[:, 2] - mid) < .026) & (v[:, 0] > front - .105); a, b, c = t.T; edge = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1); cut = near[edge].all(1)
    key, back = np.unique(edge[cut, 0].astype(np.int64) * len(v) + edge[cut, 1], return_inverse=True); at = np.full(len(edge), -1, np.int64); at[cut] = back.ravel() + len(v); m = at.reshape(3, -1).T; more = (v[key // len(v)] + v[key % len(v)]) / 2; many = (m >= 0).sum(1); out = [t[many == 0]]
    four = many == 3; q, k = t[four], m[four]; out += [np.stack(i, 1) for i in ((q[:, 0], k[:, 0], k[:, 2]), (k[:, 0], q[:, 1], k[:, 1]), (k[:, 2], k[:, 1], q[:, 2]), (k[:, 0], k[:, 1], k[:, 2]))]
    for i in range(3):                                                  # the triangles along the border of that patch are split in two, so that nothing gapes
        one = (many == 1) & (m[:, i] >= 0); q, k = np.roll(t[one], -i, 1), m[one, i]; out += [np.stack((q[:, 0], k, q[:, 2]), 1), np.stack((k, q[:, 1], q[:, 2]), 1)]
    return np.concatenate([v, more]), np.concatenate(out).astype(np.int32)


def within(p, n, d):
    """The inside of his mouth: how much a spot belongs to it, its colour and how wet it is. Only what looks into the room counts, or it would come through to the outside of the lips, which are thin. Behind them the slate turns a dark brown red; the folds of the cheeks are darker, round the teeth it is grimy, and far back it is black."""
    from face import pleats
    x, y, z = p.T; half, mid, front = d["mouth"]; ay = np.abs(y); room = hall(x, y, z, front, mid); u, v, w = (p + .004 * n).T; faces = ramp(.05, -.45, (hall(u, v, w, front, mid) - room) / .004); much = faces * ramp(.0125, .0045, room + .0025 * noise(p, .014, 151, 2)) * ramp(front - .050, front - .070, x + .004 * noise(p, .012, 155)); back = ramp(front - .095, front - .230, x + .020 * noise(p, .03, 152))
    roof = ramp(mid + .004, mid + .034, z); wall = ramp(.024, .044, ay); fore = ramp(front - .125, front - .080, x)[:, None]; colour = lin(108, 64, 48) + (lin(138, 104, 86) - lin(108, 64, 48)) * fore; colour = colour + (lin(126, 54, 40) - colour) * roof[:, None]; colour = colour * (1 - .55 * wall * (1 - pleats(p, mid)).clip(0, 1) + .22 * noise(p * (1, 1, .35), .014, 153))[:, None]
    grime = np.exp(-((x - front + .064) / .018) ** 2) * ramp(.050, .034, ay) * np.clip(.65 + .6 * noise(p, .010, 154), 0, 1) * ramp(-.1, .4, n[:, 2]); colour = colour + (lin(58, 38, 28) - colour) * (.75 * grime)[:, None]; much = np.maximum(much, .85 * grime * ramp(front - .038, front - .050, x) * ramp(mid + .002, mid - .008, z)); return much, colour + (lin(15, 6, 5) - colour) * (back ** .8)[:, None], much * (.10 + .25 * roof) * (1 - .7 * back)


def behind(p, n, d):
    """The same for the one that yawns, whose mouth was modelled open (yawning.py): he knows how far every spot is from the wall of the hollow and how far behind the lips. Nothing of the coat comes in here. From the slate of the lips it goes brown, then a dark red, and black where the throat begins; clay rubbed with a thumb, so the dark stays in the folds, and crumbs of it stuck where the teeth go in."""
    import teeth, yawning
    half, mid, front = d["mouth"]; room, deep = yawning.room(p, d), yawning.deep(p, d) + .010 * noise(p, .030, 152) + .004 * noise(p, .010, 155); much = ramp(.0065, .0030, room) * ramp(.002, .016, deep); roof = ramp(mid + .004, mid + .034, p[:, 2]) * ramp(.030, .060, deep); wall = ramp(.024, .044, np.abs(p[:, 1]))
    at = np.array((0, .038, .074, .120, .185)); colour = np.stack([np.interp(deep, at, q) for q in np.array([lin(112, 83, 65), lin(112, 78, 61), lin(104, 66, 52), lin(78, 45, 36), lin(24, 12, 9)]).T], 1); colour = colour * (1 + .30 * roof[:, None] * np.array((1., -.1, -.2))); colour = colour * (1 + .20 * noise(p * (1, 1, .35), .014, 153) * wall + .12 * noise(p, .006, 156))[:, None]
    palate = ramp(mid + .004, mid + .022, p[:, 2]) * ramp(.004, .022, deep) * ramp(.130, .060, deep) * ramp(.082, .066, np.abs(p[:, 1])); colour = colour + (lin(86, 47, 38) * (1 + .15 * noise(p, .012, 157))[:, None] - colour) * (.85 * palate)[:, None]      # behind the roll of the upper lip the slate stops at once, or lip and palate would be one board
    grime = teeth.dirt(p, front, mid) * np.clip(.62 + .9 * noise(p, .0042, 154), 0, 1) * ramp(.0110, .0060, room); much = np.maximum(much, .9 * grime); return much, colour + (lin(38, 25, 19) - colour) * (.85 * grime)[:, None], much * (.10 + .16 * roof) * ramp(.18, .06, deep)


def even(v, t, full):
    """Where the clay is smooth its points slide along the skin until they lie evenly: slivers would show as nicks as soon as he opens his mouth. The shape stays."""
    tree = cKDTree(full["v"]); i = tree.query(v, workers=-1)[1]; free = ramp(.45, .85, full["calm"][i].astype(np.float64))[:, None]; a = spread(t, len(v))
    for _ in range(30): n = normals(v, t).astype(np.float64); d = a @ v - v; v = v + .5 * free * (d - (d * n).sum(1, keepdims=True) * n)
    return v


def lidded(p, d):
    """The clay of his lids is the rust of the coat, only rubbed: no lighter than the strokes round it, and over the lid the rust of the coat was rubbed down onto it. Under the slit it is in the shade of the heavy lid, and there fingers with old clay on them pressed the bag into shape; the cheek under the bag is lighter again, and that is what shows the bag, not a line. How much light is left, measured on seven of his pictures against the coat beside the eye."""
    k = np.ones((len(p), 3)); own = "home" in d                          # the one that yawns has shut eyes of his own, without a bag and without strokes on the lid
    for s in (1, -1):
        T = d["turn"][0 if s > 0 else 1]; u = (p - np.array(d["spots"][0]) * (1, s, 1)) @ T.T; u[:, 0] *= 1 if T[0][0] > 0 else -1; i = np.flatnonzero((np.hypot(u[:, 0], u[:, 1]) < .11) & (u[:, 2] > 0)); a, b = u[i, 0], u[i, 1]; out, t, _ = around(a, b, s); h = b - sum(opening(a, s)) / 2; cloud = noise(p[i], .024, 187); fine = noise(p[i] * (.35, 1, 1), .0055, 189, 2); over = ramp(-.002, .003, h); line = 1 if own else 1 - .24 * np.clip(nicked(a, b, s) / .0010, 0, 1)      # what the fine strokes on the lid leave dark
        if ASLEEP: k[i] = asleep(a, b, s, cloud, fine, over, line); continue
        upper = .72 + .04 * cloud + .05 * fine * ramp(-.030, -.004, out) - .08 * ramp(.014, .004, h) - .13 * ramp(.0095, .0050, h) - .06 * ramp(-.016, .0, out); lower = .84 + .04 * cloud + .16 * ramp(.012, .045, a) + .08 * np.exp(-((h + .0120) / .0030) ** 2) - (0 if own else .05) * np.exp(-((out + .0050) / .0065) ** 2) * ramp(-.018, -.034, b)
        beside_ = 1 - (.05 + (.16 * ramp(-.015, -.040, b) if own else 0)) * ramp(.026, .002, out); ends = np.interp(t, (0, .28, .34, .42, .48, .56, .66, .86, .95, 1), (1, 1, .5, .5, 1, 1, .45, .45, 1, 1)); within = ramp(.003, -.002 - .015 * ends, out); f = (beside_ + ((lower + (upper - lower) * over) - beside_) * within) * (1 - .42 * np.interp(t, *zip(*CRISP)) * np.exp(-(out / .0024) ** 2)) * line
        tint = 1 - (within * over)[:, None] * np.array([0, .03, .13]) - (within * (1 - over))[:, None] * np.array([0, .05, .14]); cheek = ramp(-.026, -.046, b) * ramp(.050, .016, out) * (1 - within) * (not own); k[i] = f[:, None] ** np.array([1, 1.15, 1.5]) * tint * (1 + cheek[:, None] * np.array([.06, .17, .58]))      # shade between two pieces of clay is warm, and rubbed clay looks a little blue in the light of a window, which his does not: so it is mixed redder
    return k


def asleep(a, b, s, cloud, fine, over, line):
    """The same for the one that sleeps: no lid and no bag to be seen, all of it is the clay of the coat; only close to the line old dark clay was rubbed in, more of it under the line and towards the nose, and there is a little shade under the brow. The edges of both lids are dark: shut, they are one soft dark line."""
    far = beside(a, b, s); f = (.80 + .05 * cloud + .05 * fine) * (1 - .07 * np.exp(-((b - .040) / .012) ** 2)) * line; near_ = np.exp(-(far / np.where(over > .5, .0065, .0100)) ** 2) * (.62 + .38 * ramp(-.040, .020, a)); f = f * (1 - .46 * near_); edge = .85 * ramp(.0016, .0004, far) * ramp(-.001, .012, a - SLIT[0]) * ramp(-.001, .012, SLIT[1] - a)
    return (f[:, None] ** np.array([1, 1.12, 1.4]) * (1 + near_[:, None] * np.array([-.08, .04, .16]))) * (1 - .90 * edge)[:, None]


def underlip(col, p, line, d, calm, tone=.020):
    """The lower lip and the chin are one lump, rubbed with a thumb. In his pictures the light on it changes from one picture to the next, and where one of them ends a straight upright edge stood on it, which opens and shuts with his mouth. Light and dark go over the lump slowly here; a little of what was there stays."""
    front = d["mouth"][2]; x, y, z = p.T; much = ramp(line + .001, line - .004, z) * ramp(front - .105, front - .070, x) * ramp(.105, .085, np.abs(y)) * ramp(.655, .668, z) * ramp(.3, .8, calm); i = np.flatnonzero(much > 0); L = np.log(col[i]); r = np.random.default_rng(3); k = r.choice(len(i), min(1600, len(i)), replace=False, p=much[i] / much[i].sum()); out = np.empty_like(L)
    for part in np.array_split(np.arange(len(i)), len(i) // 8000 + 1): g = np.exp(-((p[i[part]][:, None] - p[i[k]][None]) ** 2).sum(2) / tone ** 2) + 1e-12; out[part] = g @ L[k] / g.sum(1, keepdims=True)
    col = col.copy(); col[i] = np.exp(L + (out - L) * (.85 * much[i])[:, None]); return col


def handled(p, t, d, proud, calm, m):
    """Where the clay was closed, and what hands left there (hands.py); and how the two clays were dragged into each other along the last strokes. Not in the slit of the mouth or behind it, not in the nostrils, not on the ears, not under the soles."""
    n = normals(p, t).astype(np.float64); y, z = p[:, 1], p[:, 2]; muzzle, out, leg, eye, _ = places(p, d, proud); hole = np.linalg.norm(p * np.c_[np.ones(len(p)), np.sign(y), np.ones(len(p))] - d["spots"][1], axis=1); off = ramp(.032, .062, yawning.rim(p, d)) * (1 - ramp(.016, .008, yawning.room(p, d)) * ramp(-.012, .002, yawning.deep(p, d))) if "home" in d else 1 - ramp(.014, .005, np.abs(z - mouth_line(y, m))) * ramp(.56, .60, p[:, 0])
    flat = ramp(.45, .90, calm); nose = ramp(.004, .036, muzzle) * flat * off * ramp(.015, .026, hole) * ramp(-.2, -.6, eye) * ramp(.004, -.004, out); low = ramp(.002, .020, leg) * flat * ramp(.004, .016, height(*p.T)); lobe = (ramp(.852, .818, z) * ramp(.58, .64, p[:, 0])) if "home" not in d else .5 * ramp(.10, .05, yawning.rim(p, d)); hem = nose * ramp(.000, .016, muzzle) * (.30 + .70 * ramp(.105, .035, muzzle)) * ramp(.030, .055, hole) * (1 - .5 * lobe); go, prints, streak, line = hands.marks(p, n, nose, low, d, lobe, hem)
    drag = np.zeros(len(p)); i = np.flatnonzero(((np.abs(muzzle) < .14) & (leg < -.06)) | (np.abs(leg) < .09)); drag[i] = hands.streaks(p[i], hands.rubbed(p[i], n[i], ramp(-.12, -.07, leg[i]), 0.), .0030, .028, 211) * .8 + .55 * hands.streaks(p[i], hands.rubbed(p[i], n[i], ramp(-.12, -.07, leg[i]), 0.), .0075, .030, 212); return go, prints, streak, drag, line


def main():
    d = dict(np.load(OUT / "form.npz")); full = np.load(OUT / "clay.npz"); q = dict(np.load(OUT / "thin.npz")); q["v"] = even(q["v"].astype(np.float64), q["t"], full).astype(np.float32); q["v"], q["t"] = denser(q["v"], q["t"], d) if "home" not in d else (q["v"], q["t"]); far, i = cKDTree(full["v"]).query(q["v"], k=3, workers=-1); w = 1 / (far + 1e-6); w /= w.sum(1, keepdims=True); mean = lambda a: (a[i] * (w if a.ndim == 1 else w[..., None])).sum(1)      # what the full skin knows is handed to the thinner one
    c = {k: mean(full[k]) for k in ("height", "along", "calm", "proud", "comb", "lap")}; c["stroke"] = full["stroke"][i[:, 0]]; ridge = full["height"].astype(np.float64); near_ = spread(full["t"], len(ridge))
    for _ in range(36): ridge = near_ @ ridge
    ridge = mean(full["height"] - ridge); p = q["v"].astype(np.float64) + mean(full["even"].astype(np.float64) - full["v"]); x, y, z = p.T; ay = np.abs(y); proud = c["proud"]; h = c["height"]; calm = c["calm"]; m = measures(); go, prints, streak, drag, comb = handled(p, q["t"], d, proud, calm, m); p = p + go; q["v"] = (q["v"] + go).astype(np.float32); x, y, z = p.T; ay = np.abs(y); k = int(c["stroke"].max()) + 1; r = np.random.default_rng(9)
    L = np.load(OUT / "strokes.npz"); L = np.r_[L["line"], L["cords"]]; spot = L[:, 3] if "home" not in d else p[cKDTree(q["v"]).query(L[:, 3], workers=-1)[1]]; mix = r.normal(0, 1, (k, 2)); M, G = mask(p, d, proud); m0, g0 = mask(spot[:k].astype(np.float64), d, np.zeros(k)); on = .32 * ramp(.0004, .0020, h) * ramp(.85, .40, calm)      # near the border every stroke is of one clay or of the other
    M = M + (m0[c["stroke"]] + .007 * mix[c["stroke"], 0] - M) * on; G = G + (g0[c["stroke"]] + .046 * mix[c["stroke"], 1] - G).clip(-.010, .010) * np.minimum(2.5 * on, 1); G = strand(G, 0., (c["stroke"], ramp(.0004, .0018, h) * ramp(.97, .80, calm)), .013)[0]; top_ = places(p, d, proud)[4]; row = c["comb"]; high_up = ramp(.86, .96, z); grey, leg = ramp(0, 1, (M + .005 * drag + .010 + .010 * high_up + .006 * high_up * noise(p * (.18, 1, 1), .016, 119, 2)) / (.046 + .034 * high_up)), .78 * ramp(-.007, .007, G + .009 * drag + .006 * noise(stood(p) * (1, 1, .20), .0030, 133)) + .22 * ramp(-.045, .035, G + .012 * noise(stood(p) * (1, 1, .45), .034, 138)); lap = c["lap"] * np.maximum(ramp(-.032, -.002, places(p, d, proud)[0]), ramp(-.030, -.004, places(p, d, proud)[2])) * (1 - .50 * ramp(-.004, .030, places(p, d, proud)[0] + .012 * noise(p, .010, 165))); grey, leg = grey * (1 - lap), leg * (1 - .97 * lap * (.10 + .90 * ramp(.034, .000, G)))      # up the bridge of the nose the dark fades slowly; what runs down over a leg is rubbed into the brown before it ends
    one, warm = r.normal(0, 1, k)[c["stroke"]] * (1 - calm), r.normal(0, 1, k)[c["stroke"]] * (1 - calm); cloud = noise(p, .16, 110); near_ = spread(q["t"], len(p)); a, b = one, warm
    for _ in range(8): a, b = near_ @ a, near_ @ b
    one, warm = one + (1.4 * a - one) * row, warm + (1.4 * b - warm) * row
    for _ in range(50): a, b = near_ @ a, near_ @ b
    far_ = ramp(.20, .65, calm); one, warm = one + (a - one) * far_, warm + (b - warm) * far_      # and one cord passes into the next without a line between them
    pale = ramp(.44, .30, height(x, y, z)) * .7 + .5 * ramp(.86, .74, z) * ramp(.36, .46, x); back = ramp(.70, 1.0, height(x, y, z)) * ramp(.16, .02, np.abs(y) + .05 * cloud) * (1 - ramp(.2, .4, x)); pale, back = figure.pale(p) if SIT else (pale, back); coat = RUST + (PALE - RUST) * (.7 * pale)[:, None] + (lin(186, 105, 53) - RUST) * (.8 * back)[:, None]
    low = (ramp(.0006, -.0036, h) * (1 - row) + ramp(.0001, -.0021, ridge) * row) * (1 - calm) + (.22 + .10 * leg) * calm * ramp(-.0003, -.0019, h) * ramp(.012, .004, proud); high = ramp(.0020, .0052, h) * (.35 + .65 * c["along"]) * (1 - row) + .8 * ramp(.0009, .0027, ridge) * row; coat = coat + (DEEP - coat) * ((.72 - .06 * row * ramp(.90, .25, top_) + .27 * ramp(.20, .32, x)) * low)[:, None] + (TIP - coat) * (.55 * high)[:, None]; coat = coat * np.exp(.016 * one + .045 * cloud)[:, None] * (1 + .005 * warm[:, None] * np.array([1, -.6, -1]))      # one clay: the strokes hardly differ. Down between the strands the body is darker, as on his pictures, where a tenth of the coat is half as light as the rest
    top = ramp(.80, .90, z); snout = GREY + (NOSE - GREY) * (ramp(.66, .72, x) * .55 + .35 * top)[:, None] + (LIP - GREY) * (.85 * np.exp(-((z + .012 * noise(p, .05, 113) - .748) / .044) ** 2) * ramp(.58, .66, x) * (1 + .5 * noise(p, .028, 118)).clip(0, 1.2))[:, None]; shin = SHIN + (FOOT - SHIN) * ramp(.14, .04, height(x, y, z))[:, None]; shin = shin + (RUST - shin) * (.50 * ramp(.085, .000, G) * ramp(-.2, .9, noise(stood(p) * (1, 1, .12), .0055, 139)))[:, None]; coat = coat + (SHIN - coat) * (.30 * ramp(-.070, .000, G) * ramp(-.1, .8, noise(stood(p) * (1, 1, .12), .0060, 140)))[:, None]; shin = shin + (RUST - shin) * (.26 * ramp(.20, .55, noise(p * (1, 1, .55), .030, 163)) * ramp(.055, .110, height(x, y, z)) * ramp(.17, .10, G))[:, None]; shin = shin * (1 - (figure.shaded(p) if SIT and hasattr(figure, "shaded") else 0 * x))[:, None]      # below the last strokes some rust is rubbed into the brown, above them some brown into the rust, and in patches there is rust further down
    pad = ramp(1.12, .78, np.sqrt((y / .092) ** 2 + ((z - d["spots"][1][2] - .003) / .047) ** 2) + .10 * noise(p, .03, 115)) * ramp(.62, .66, x); snout = snout + (lin(67, 58, 52) - snout) * (.42 * pad)[:, None]; snout = snout * (1 + .13 * noise(p * (.35, 1, 1), .022, 116))[:, None]      # the pad of the nose is darker, and the rest was rubbed with a thumb, not sprayed
    col = coat + (shin - coat) * leg[:, None]; col = col + (snout - col) * grey[:, None]; base = proud[cKDTree(p).query(spot[:k], workers=-1)[1]][c["stroke"]]; stands = proud + (np.minimum(base, proud) - proud) * ramp(.0002, .0014, h) * ramp(.95, .70, calm); bowl, off, low_ear, lifted, _ = eared(p); hang = c["lap"] * ramp(.034, .024, off) * np.maximum(ramp(.0016, .0032, lifted), ramp(-.002, .004, off)); e = (np.maximum(ramp(.005, .014, stands) * ramp(1.65, 1.35, np.sqrt(((x - m["ear"][0]) ** 2 + (z - m["ear"][2] - .004) ** 2 + (ay - m["ear"][1]) ** 2)) / m["ear"][3]), bowl) * (1 - hang))[:, None]; col = col + (EAR * (1 + .10 * noise(p, .03, 100))[:, None] - col) * e
    o = p - d["eye"] * np.c_[np.ones(len(p)), np.sign(y), np.ones(len(p))]; near = ramp(.108, .050, np.sqrt((o * o).sum(1)) + .008 * noise(p, .02, 111)) * ramp(.3, .8, calm); col = col + (LID * (1 + .06 * noise(p, .02, 112))[:, None] - col) * (.60 * near)[:, None]      # the lids are thumbed smooth and a little greyer
    own, much = his(p); paw = apart(p); much = much * (1 - paw) * (yawning.opened(p, d) if "home" in d else 1); mine = r.normal(0, 1, k)[c["stroke"]]
    for _ in range(5): mine = near_ @ mine
    far_ = mine
    for _ in range(60): far_ = near_ @ far_
    mine = mine + (far_ - mine) * ramp(.20, .65, calm)      # where the clay is smooth no stroke is near, and its patch would end in a straight line
    edge = places(p, d, proud)[0]; up_edge = edge + dome(y, z); tongue = lap * ramp(.014, -.012, up_edge); own = torn(own, p, d, 1.3 * mine, edge - .005 - .085 * tongue, h + (ridge * 1.5 - h) * row, tongue, drag, streak, (c["stroke"], ramp(.0003, .0015, h) * ramp(.97, .80, calm))); coated = ramp(-.030, -.080, up_edge - .010); own = rusty(own, p, d, coated * (1 - near), near[:, None] * (.5 * RUBBED + (THUMBED - .5 * RUBBED) * ramp(.915, .935, z)[:, None]) + (ramp(.012, -.030, up_edge) * (1 - coated) * (1 - near))[:, None] * RUBBED, (1 - near) * ramp(.004, -.020, up_edge) * ramp(.74, .79, z)); own = own * (1 - near[:, None] * (np.array([.00, .02, .09]) + np.array([.17, .21, .25]) * ramp(.935, .915, z)[:, None])); much = much * (1 - e[:, 0]) * ramp(.004, .030, off); bare = np.maximum(calm, grey)[:, None]; hand = np.exp((np.log(coat / RUST) - np.log(coat / RUST)[(much > .5) if much.any() else slice(None)].mean(0)) * (1 - ramp(.2, .9, bare))) * (1 + bare * (.09 * noise(p * (.35, 1, 1), .022, 116) + .06 * noise(p, .035, 96))[:, None]); face = (much > .8) & (z > .86) & (x > .36) & (x < .52); col = col * (1 + ((np.median((own * hand)[face] / col[face], 0) if face.any() else 1) - 1) * (top_ * (1 - e[:, 0]) * (1 - grey))[:, None]); col = col + (own * hand - col) * much[:, None]      # the clay of his own pictures, and what the tool and the thumb left in it
    col = col * lidded(p, d) * (1 + (grey * ramp(.83, .90, z) * (1 - near))[:, None] * np.array([-.055, .060, .015]))      # up the bridge his nose is a warm grey, ours came out a little pink
    S = 0 * x
    if "home" not in d: col, S = nosed(col, coat, p, d, edge, drag, streak, (c["stroke"], ramp(.0003, .0015, h) * ramp(.97, .80, calm)))
    if "home" in d: col = yawning.slated(col, p, edge, 1.3 * mine, lin(123, 92, 72))
    up_ = np.where(y > 0, o @ d["turn"][0][1], o @ d["turn"][1][1]); fwd_ = np.where(y > 0, (o @ d["turn"][0][0]) * np.sign(d["turn"][0][0][0]), (o @ d["turn"][1][0]) * np.sign(d["turn"][1][0][0])); rim = ramp(1.115, 1.075, np.sqrt((o * o).sum(1)) / float(d["ball"])) * (1 if "seam" in d else ramp(-.0010, .0008, up_ - np.where(y > 0, opening(fwd_, 1)[1], opening(fwd_, -1)[1])) * ramp(.009, .005, np.where(y > 0, beside(fwd_, up_, 1), beside(fwd_, up_, -1)))); col = col + (lin(9, 8, 9) - col) * rim[:, None]      # inside the lids, where they lie on the ball, it is dark
    if "seam" in d: gap = ramp(.0013, .0000, yawning.told("seam", p, d)); col = col + (lin(44, 25, 16) - col) * (.85 * gap)[:, None]      # his eyes are pressed shut: the line between the lids is dark, but only down in the groove, or it smears over the lower lid
    hole = d["spots"][1] * np.array([1, 1, 1.]); w3 = np.array([.62, .78, .06]); w3 /= np.linalg.norm(w3); u = p * np.c_[np.ones(len(p)), np.sign(y), np.ones(len(p))] - hole; deep = -(u @ w3); col = col + (lin(34, 26, 21) - col) * (ramp(.0045, .0180, deep) * ramp(.0190, .0110, np.sqrt(np.maximum((u * u).sum(1) - deep ** 2, 0))) * ramp(.05, .04, deep))[:, None]      # and in the nostrils
    shade = e[:, 0] * low_ear ** 1.25 * (1 + .10 * noise(p, .012, 101)); col = col * (1 - shade[:, None] * np.array([.84, .89, .92])) * (1 + (e[:, 0] * ramp(.026, .056, m["ear"][2] - z))[:, None] * np.array([.10, -.08, -.28])); low_end = e[:, 0] * ramp(.024, .050, m["ear"][2] - z + .008 * noise(p, .012, 102)); col = col + (.80 * coat - col) * (.95 * low_end)[:, None]      # the bowl of the ear is darker the deeper it goes, and nearly black at the bottom; its lower end is rust, rubbed into it from the coat: grey down there looked like torn paper
    along = u[:, 0] * w3[1] - u[:, 1] * w3[0]; ahead_, over_ = along * .936 - u[:, 2] * .352, along * .352 + u[:, 2] * .936; col = col * (1 - ramp(.0215, .0070, np.sqrt(along ** 2 + (1.15 * (u[:, 2] - .0045)) ** 2 + (.5 * deep) ** 2))[:, None] * np.array([.30, .35, .39]))      # the clay sinks into the nostril, softly from above
    beside_ = ramp(.066, .022, np.sqrt((u * u).sum(1)) * (1 + .12 * noise(p, .03, 190))); dark = ramp(1.22, .70, np.sqrt((y / .104) ** 2 + ((z - d["spots"][1][2] - .004) / .044) ** 2) + .14 * noise(p, .030, 191) + .10 * streak) * ramp(.60, .66, x); dark = dark * (1 - S); beside_ = beside_ * (1 - .75 * S); col = col * (1 - (.50 * beside_ * (1 + .5 * streak))[:, None] * np.array([.28, .35, .44])) * (1 - dark[:, None] * np.array([.13, .15, .17])) * (1 - .10 * ramp(.040, .017, np.sqrt((u * u).sum(1))))[:, None]      # and the clay round both holes and between them is the darkest of his whole nose: one pad with an edge of streaks, not a cloud round each hole, which looked sprayed
    muzzle_ = places(p, d, proud)[0]; lobes = ramp(1.10, .70, np.sqrt(((ay - .060) / .050) ** 2 + ((z - .782) / .054) ** 2) + .10 * noise(p, .024, 194)) * ramp(.58, .64, x) * (1 - S) if "home" not in d else 0 * x; slate = grey * (1 - lobes) * (1 - S); col = col * (1 - slate[:, None] * (np.array([.05, .09, .03]) + np.array([.00, .01, -.11]) * dark[:, None])) * (1 - (slate * ramp(.905, .925, z) * ramp(.50, .56, x))[:, None] * np.array([.08, .10, .12])) * (1 + (lobes * grey)[:, None] * np.array([-.09, -.13, -.15])); col = mixed(col, (slate > .97) & (z > .86) & (dark < .1) & (x > .56), (muzzle_ < -.09) & (muzzle_ > -.20) & (z > .78) & (x > .40), ramp(-.075, -.030, muzzle_ + dome(y, z)) * (1 - lobes) * ramp(.46, .52, x) * (1 - S) * (edge < -.02 if "home" not in d else calm > -1)); col = col * (1 + np.where(comb > 0, .17, .26) * comb)[:, None]      # slate is a plain dark taupe, never olive, the two lobes are redder than it, and the last strokes go on in it as fine lines, paler on the ridge and dark in the cut
    fold = ramp(1.35, .45, np.sqrt((ahead_ / .0190) ** 2 + ((over_ + .0118) / .0058) ** 2)) * ramp(.0060, .0010, deep) * (x > .6); col = col * (1 + fold[:, None] * np.array([.16, .16, .15]))      # and right under it the thumb wore it a little paler
    line_ = np.abs(y - .0012 - .0008 * np.sin(70 * z)); col = col * (1 - (ramp(.866, .842, z) * ramp(.60, .65, x) * (z > mouth_line(y, m) - .002) * (.30 * ramp(.0062, .0014, line_) + .20 * ramp(.0210, .0040, line_)) if "home" not in d else 0 * x))[:, None]      # the cleft is a dark line, up to right under the nostrils
    under = ramp(.004, -.012, z - mouth_line(y, m)) * ramp(.58, .64, x) * calm if "home" not in d else 0 * x; col = col * (1 + under[:, None] * np.array([.26, .10, .00]))      # the lower lip lies in its own shade, so its clay is a little lighter and warmer
    smooth = np.maximum(calm, e[:, 0]); col = col * (1 + smooth * (.07 * noise(p, .035, 96) + .05 * noise(p, .008, 97, 2)) + (.21 - .10 * leg) * streak)[:, None]
    edge_ = up_edge + .010 * noise(p, .020, 189) + .012 * drag; ring = ramp(.046, .034, yawning.rim(p, d)) if "home" in d else 0; hide = np.maximum.reduce([grey * np.maximum(ramp(.006, .070, edge_), ring), leg, .55 * e[:, 0]]) * ramp(.10, .75, smooth) * (1 - low_end)      # where the clay was closed with a thumb: actor.py gives it another surface
    line = mouth_line(y, m); half = m["mouth"][0]; front = d["mouth"][2]; mid = m["mouth"][2]; inside, flesh, wet = (within if "home" not in d else behind)(p, normals(p, q["t"]), d); reach = (np.hypot(np.maximum(ay - .95 * half, 0), z - line) if "home" not in d else yawning.rim(p, d)) + .010 * noise(p, .024, 156, 2); lips = ramp(front - .20, front - .14, x) * (.25 + .75 * ramp(.25, .95, calm)) * np.maximum(ramp(.036, .009, reach), .85 * ramp(.066, .026, reach) * ramp(line + .004, line - .006, z)); col = col if "home" in d else underlip(col, p, line, d, calm); col = col + (SLATE - col) * ((.80 if "home" in d else .40) * lips)[:, None]; col = col + (flesh - col) * inside[:, None]; hide = hide * (1 - .5 * inside); closed = "home" not in d; crack = closed * np.exp(-((z - line) / .0034) ** 2) * ramp(.60, .64, x) * ramp(half * 1.25, half, np.abs(y)); col = col * (1 - .56 * crack)[:, None] * (1 - .10 * closed * np.exp(-((z - line + .0055) / .0070) ** 2) * ramp(.60, .64, x) * ramp(half * 1.15, half * .90, np.abs(y)) * (z < line))[:, None]
    nick = ramp(-.0002, -.0011, ridge) * smooth * grey
    nick = np.maximum(nick, 1.1 * (near_ @ nick)).clip(0, 1)      # its walls belong to it: where they caught the lamp the nicks on his nose looked like dabs of white paint
    col = col * (1 - (nick * (.6 + .4 * ramp(.03, .07, edge_)))[:, None] * np.array([.50, .57, .62])); dull = np.maximum(ramp(.022, .110, edge_) * (1 - .92 * ramp(.080, .038, np.sqrt((u * u).sum(1)))), ring)      # between the last strokes and the nostril no thumb got to rub: it stays matt, or it looks wet
    worn = 1 + .22 * noise(p, .055, 121) + .10 * noise(p, .016, 122); polish = np.maximum.reduce([grey * (.17 + .05 * top) * dull, .34 * leg * (.80 + .35 * ramp(-.30, .45, noise(p, .060, 162))), (.32 if "home" not in d else .08) * near, .40 * e[:, 0] * (1 - shade).clip(0, 1) * (1 - low_end), .13 * high * (1 - smooth)]) * (1 - inside) * (1 - low) * (1 - nick); polish = np.clip(polish * worn, 0, 1) * (1 - ramp(.0005, .0050, deep) * ramp(.0190, .0140, np.sqrt(np.maximum((u * u).sum(1) - deep ** 2, 0))) * ramp(.05, .04, deep))      # where a thumb went over the clay until it shone: the nose most, then the lids, the legs and the ears; a cut is raw
    assert np.isfinite(col).all() and .02 < col[:, 1].mean() < .4, "something ate the colours"
    np.savez(OUT / "skin.npz", v=q["v"], t=q["t"], even=p.astype(np.float32), col=np.clip(col, .001, 1).astype(np.float32), wet=np.clip(wet + .35 * crack, 0, 1).astype(np.float32), ear=ramp(.002, .014, proud).astype(np.float32), smooth=smooth.astype(np.float32), hide=hide.astype(np.float32), polish=polish.astype(np.float32), paw=paw.astype(np.float32), print=prints.astype(np.float32), relief=relief(q["v"].astype(np.float64), q["t"]).astype(np.float32)); print("painted", len(p))


if __name__ == "__main__":
    main()
