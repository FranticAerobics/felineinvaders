# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Gravy yawning, a figure of its own. Nobody opens a mouth that wide by bending the clay: clay animators put another head on him, one that was modelled wide open.

So he is modelled like that, off the one picture where he yawns. Its camera is solved from eye, ear, nostril and feet (likeness/, the same way as the other seven), and through it the picture says: his head is tipped back by a good 26 degrees and not more, his neck is as wide as the head and runs into the back in one slope, and it is the lower jaw that drops. The upper half of his head is the one all his bodies have (form.py), only its lips parted; jaw, cheeks, lips and the hollow behind them are masses of their own, and so is the trunk that leans back.

    GRAVY=yawning python yawning.py face [.002]    his head as form.py makes it, without a neck: raw/yawning/face.npz. Again only when form.py changed
    GRAVY=yawning python yawning.py form [.002]    the bare form: field.npz, field-head.npz, form.npz. Then fur, thin and paint as always
    GRAVY=yawning Blender -b --factory-startup --python yawning.py -- save      gravy-yawning.blend
    GRAVY=yawning python likeness/yawned.py <his picture>    how his strokes run and where the clay is dark: yawning.npz. Again only when the form moved by more than a centimetre, and after it the form once more

Every spot of him still knows where it was while he sat with his mouth shut ("home"): that is how fur.py and paint.py find his nose, his lids and his lips. home() says it.

What the inside of his mouth counts on: everything in rig.py mouth() and form.py gum_up(), gum_low() is written for the shut mouth, the front of the lips at x = mouth[2], their line at z = mouth[1]. The upper teeth and gums go through skull(), the lower ones and the tongue through jaw(), all with "gape" at 1. hollow() is the room for them. form.npz knows for every spot "room", how far it is to the wall of that hollow, and "deep", how far behind the lips it lies.
"""
import os, sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np

RAW = Path(__file__).resolve().parents[2] / "models" / "gravy" / "raw"; OUT = RAW / "yawning"
KNOWN = {}

# ---------- what his picture says. All spots are (x, z) or (x, |y|, z)
TIP, NAPE, SUNK = 26.2, (.220, .720), (-.028, -.042)                    # how far his head goes back, about which spot, and what it sinks while it does
DROP, HINGE, SLIP, LOW = 33., (.360, .785), (-.0115, .0090), -.006                  # how far the jaw comes down, about the joint under his ear, which slides a hair back; and his lower teeth stand that much further back, behind a lip that is thick here
# the edge of the open mouth on his left, seen from the skull: from the middle of the upper lip round the corner to the middle of the lower one. Both edges of the picture, the near and the far one, lie on it
RIM = np.array([(.6883, .0300, .7131), (.6311, .0644, .7234), (.5714, .0753, .6884), (.5512, .0715, .6586), (.5421, .0657, .6270), (.5475, .0591, .5938), (.5585, .0408, .5712), (.5630, .0222, .5530), (.5735, .0, .5495)])
LIPS = RIM - .011 * np.clip(RIM[:, 1:2] / .05, 0, 1) * (.83, 1, 0)       # on the far side the picture shows the outside of the lip, on the near one its inner edge: so the opening is a lip narrower than both
# his shut eye, (x, z) on the skin: the line from back to front, the middle of the upper lid, of the lower one, the furrow under the brow and the crease under the front corner. off: he has them a little further forward here than on his other pictures; a part of that is taken back
EYE = dict(off=np.array((-.010, .0)), line=[(.4566, .9290), (.4705, .9325), (.4844, .9343), (.4992, .9352), (.5127, .9327), (.5273, .9267), (.5390, .9235)], lid=[(.4640, .9440), (.4790, .9520), (.4950, .9570), (.5110, .9550), (.5250, .9470), (.5380, .9340)], bag=[(.4630, .9180), (.4800, .9160), (.4980, .9180), (.5150, .9170), (.5320, .9130)],
           fold=[(.5650, .9200), (.5556, .9370), (.5415, .9570), (.5277, .9690), (.5091, .9775), (.4939, .9760)], under=[(.5400, .9150), (.5210, .9079), (.5064, .9028), (.4910, .8957), (.4782, .8897)])
# the trunk, in slices from the ground up like the PEAR of the one that sits: he leans back, the chest is flat, the neck stands on it as wide as his head and goes over into the back
PEAR = np.array([(-.14, -.23, -.15, -.19, .060), (-.09, -.290, -.120, -.18, .130), (-.04, -.346, -.030, -.16, .186), (.02, -.386, .056, -.14, .220), (.09, -.414, .138, -.12, .242), (.18, -.430, .232, -.09, .260), (.27, -.436, .318, -.05, .273), (.36, -.438, .374, -.05, .287),
                 (.44, -.416, .402, -.02, .288), (.51, -.364, .409, .02, .276), (.575, -.274, .408, .07, .254), (.64, -.148, .404, .135, .236), (.70, -.014, .424, .18, .222), (.76, .056, .440, .22, .212), (.82, .100, .450, .25, .204), (.88, .145, .440, .275, .184), (.94, .215, .400, .300, .120)])
# cheeks and jaw as one sheet, seen from the skull: where along his head, how deep the jaw hangs there, how high it is widest and half how wide, and half how wide at the height of his lips
SHEET = np.array([(.20, .640, .73, .154, .160), (.26, .600, .71, .172, .178), (.34, .565, .70, .177, .184), (.40, .546, .70, .166, .182), (.45, .543, .70, .150, .168), (.50, .537, .70, .122, .147), (.54, .527, .70, .094, .124), (.57, .524, .70, .082, .106), (.60, .524, .70, .076, .092)])
# the trunk that goes with it: the shoulders come back with the chest, and his weight rolls onto his haunches, which come forward on the ground (first number) more than above (second)
FRONT = .7134                                                           # where the front of his lips counts for teeth, gums and tongue: they stand as his picture has them, also when the shut lips of the others move a little
SHOULDER, SEAT, PAT = (.225, .172, .44, .106), (.074, .024), (-.200, .190, .310, .120, .120, .150)


def soft(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# ---------- from the shut mouth to the open one, and back

def spun(x, z, deg, at): a = np.radians(deg); c, s = np.cos(a), np.sin(a); x, z = x - at[0], z - at[1]; return at[0] + x * c - z * s, at[1] + x * s + z * c      # nose up


def skull(p):
    """Where a spot of the upper half of his head is when he yawns."""
    p = np.asarray(p, float); x, z = spun(p[..., 0], p[..., 2], TIP, NAPE); return np.stack([x + SUNK[0], p[..., 1], z + SUNK[1]], -1)


def back(x, z): return spun(x - SUNK[0], z - SUNK[1], -TIP, NAPE)


def fallen(p): p = np.asarray(p, float); x, z = spun(p[..., 0], p[..., 2], -DROP, HINGE); return np.stack([x + SLIP[0], p[..., 1], z + SLIP[1]], -1)      # the jaw alone, seen from the skull


def jaw(p):
    """The same for his lower jaw, and all that stands and lies in it."""
    return skull(fallen(p))


def lifted(x, z): return spun(x - SLIP[0], z - SLIP[1], DROP, HINGE)


def home(p):
    """Where a spot of the one that yawns was while he sat with his mouth shut. The trunk never moved; up the neck he turns more and more; behind the corner of the mouth the cheek is stretched like a sheet, from what stays with the skull to what hangs on the jaw, and in front both lips lie on one line again."""
    x, y, z = p.T; a = np.radians(TIP); c, s = np.cos(a), np.sin(a); M = np.array(((1 - c, s), (-s, 1 - c))); still = np.linalg.solve(M, np.array((NAPE[0] + SUNK[0] - c * NAPE[0] + s * NAPE[1], NAPE[1] + SUNK[1] - s * NAPE[0] - c * NAPE[1])))      # the one spot that stays where it is
    much = soft(.43, .75, .592 * x + .806 * z); t = -a * much; u, v = x - still[0], z - still[1]; x, z = still[0] + u * np.cos(t) - v * np.sin(t), still[1] + u * np.sin(t) + v * np.cos(t)
    u, v = x - HINGE[0] - SLIP[0], z - HINGE[1] - SLIP[1]; r, at = np.hypot(u, v), np.degrees(np.arctan2(v, u)); high, low = np.interp(r, (.05, .235), (20, -10)), np.interp(r, (.05, .235), (-85, -50)); at = np.where(at > 120, at - 360, at); w = soft(0, 1, (high - at) / (high - low)) * soft(.02, .10, r) * soft(.52, .74, much)
    x, z = x - w * SLIP[0], z - w * SLIP[1]; t = np.radians(DROP) * w; u, v = x - HINGE[0], z - HINGE[1]; return np.stack([HINGE[0] + u * np.cos(t) - v * np.sin(t), y, HINGE[1] + u * np.sin(t) + v * np.cos(t)], 1)


def turns(p, h=.003):
    """How every spot was turned on that way, without the stretching: from the shut one to the one that yawns."""
    J = np.stack([(home(p + h * e) - home(p - h * e)) / (2 * h) for e in np.eye(3)], 2); U, _, V = np.linalg.svd(J); s = np.sign(np.linalg.det(np.einsum("aij,ajk->aik", U, V))); U[:, :, 2] *= s[:, None]; return np.einsum("aji,akj->aik", V, U)


# ---------- while the coat is cut and painted

def tree(d, k):
    """A map of his spots, by where they were ("home") or by where they are now ("even"). Made once."""
    from scipy.spatial import cKDTree
    q = (id(d[k]), k); KNOWN[q] = KNOWN.get(q) or cKDTree(d[k]); return KNOWN[q]


def homes(q, d):
    """Where these spots were while he sat with his mouth shut."""
    far, i = tree(d, "even").query(q, k=3, workers=-1); w = 1 / (far + 1e-5); w /= w.sum(1, keepdims=True); return ((d["home"][i] + np.einsum("abji,abj->abi", d["turned"][i], q[:, None] - d["even"][i])) * w[..., None]).sum(1)


def told(k, p, d):
    """What form.npz knows about spots that are told by where they were."""
    far, i = tree(d, "home").query(p, k=3, workers=-1); w = 1 / (far + 1e-4); return (d[k][i] * w).sum(1) / w.sum(1)


def rim(p, d): return told("rim", p, d)                                 # how far it is to the edge of the open mouth
def room(p, d): return told("room", p, d)                               # how far to the wall of the hollow behind it: 0 on the wall, above zero outside
def deep(p, d): return told("deep", p, d)                               # how far behind the lips


def way(p, n, f):
    """Which way the strokes run on him: straight down the cheek and the wide neck, in one stream over the shoulder, read out of the picture (likeness/yawned.py). f is what the coat of the one that sits would do, turned along with his head: it stays where the picture shows nothing."""
    from helpers import noise, ramp, unit
    if "coat" not in KNOWN:
        from scipy.spatial import cKDTree
        c = np.load(Path(__file__).with_name("yawning.npz")); KNOWN["coat"] = cKDTree(c["at"]), c["way"].astype(float), c["sure"].astype(float)
    tree_, ways, sure = KNOWN["coat"]; side = np.where(p[:, 1] < 0, -1, 1); far, i = tree_.query(p * np.c_[np.ones(len(p)), side, np.ones(len(p))], k=14, workers=-1); g = np.exp(-((far - far[:, :1]) / .018) ** 2) * sure[i]; own = (g[..., None] * ways[i]).sum(1); own[:, 1] *= side; s = (.88 * (g * sure[i]).sum(1) / np.maximum(g.sum(1), 1e-9) * ramp(.040, .015, far[:, 0]))[:, None]
    f = f * (1 - s) + unit(own) * s; f = unit(f - (f * n).sum(1, keepdims=True) * n); a = (s[:, 0] * (.20 * noise(p, .045, 171) + .14 * noise(p, .13, 172)))[:, None]; return f * np.cos(a) + np.cross(n, f) * np.sin(a)      # nobody combed him


def snout(p, d, muzzle):
    """The dark rubbed clay of nose, lips and chin, as it is on the picture where he yawns; where that shows nothing, the nose is the one of all his bodies. Along the jaw it ends sharply, up the cheek softly."""
    k, sure = told("chin", p, d), told("sure", p, d); near, up = soft(-.20, -.10, k), soft(.700, .740, p[:, 2]); usual = up * (np.maximum(muzzle, k) * near + muzzle * (1 - near)) + (1 - up) * k; sure = sure * soft(.93, .89, p[:, 2]); k = usual * (1 - sure) + k * sure; near, high = 1 - opened(p, d), soft(.708, .728, p[:, 2]); return np.maximum(k * (1 + 1.6 * near) + (.036 + .034 * high) * near, 4.5 * (.032 + .007 * high - rim(p, d)))      # round the mouth the edge of the dark lies where he has it (paint.mask() starts a little later and frays it), and the last centimetres before the lip are never rust; below the mouth only what was measured on the open one counts: his throat, drawn long, came from where his chin was


def opened(p, d):
    """0 round the open mouth, 1 further off: what the other pictures say of his lips was seen on shut ones."""
    u = soft(.735, .765, p[:, 2]); return soft(0, 1, (rim(p, d) - .045 + .008 * u) / (.050 - .012 * u))


def rubbed(w, v, p, head):
    """What fur.where() found, put right for him. Where the dark clay was only rubbed with the thumb, from the nostril back to where his dark patch ends and along the lips, there is not one stroke, nor a graze that runs out onto the nose: beside the open mouth they stood there as wet streaks. The first strokes behind it are short, flat and soft. And the neck: how much of a head a spot is (head, by where it was) goes from one to nothing within a finger's breadth where his throat was folded, and the two coats met there on a line, a collar; so here it is spread over the neck he has now."""
    from helpers import noise
    from scipy.spatial import cKDTree
    at = w["plain"] - np.interp(p[:, 2], [.70, .73, .835, .862, .905, .94], [-.008, .019, .019, -.012, -.012, .003]) + .012 * noise(p, .045, 231) + .007 * noise(p, .016, 232); bare = soft(-.008, .010, at); first = soft(-.060, -.004, at) * (1 - w["lips"])
    few = np.random.default_rng(83).choice(len(v), 7000, replace=False); far, i = cKDTree(v[few]).query(v, k=260, workers=-1); g = np.exp(-.5 * (far / .056) ** 2); neck = (g * head[few][i]).sum(1) / g.sum(1); neck = (neck + 4 * neck * (1 - neck) * (.75 * noise(v * (1, 1, .35), .034, 233) + .30 * noise(v * (1, 1, .5), .018, 234))).clip(0, 1)      # and torn into long tongues, or the strands of the body would all begin at one height
    return {**w, "rubbed": bare, "neck": neck, "calm": np.maximum(w["calm"], bare), "c_long": w["c_long"] * (1 - .34 * first), "c_deep": w["c_deep"] * (1 - .38 * first), **{k: w[k] * (1 - bare) for k in ("many", "c_many", "edge", "high", "head", "wild")}}


def off(S, w, tree):
    """Strokes without those that lie on the rubbed clay; one that only begins there may stay, if it is deep, so that the border is no line. S is what fur.carved() gives, or what fur.comb() does."""
    line, deep = (S["line"], S["deep"]) if isinstance(S, dict) else (S[0], S[3].max(1)); on = w["rubbed"][tree.query(line, workers=-1)[1]]; m = on.shape[1] // 2; on = np.where(deep > .0012, on[:, m], on.max(1)) < .4; cut = lambda a: a[np.r_[on, on]] if len(a) == 2 * len(on) else a[on]; return {k: cut(a) for k, a in S.items()} if isinstance(S, dict) else tuple(cut(a) for a in S)


def creased(p):
    """How deep the fine creases in the pads of his lip are: skin of clay that was bent while it dried a little. They come out of the split and run up and back, each only a finger's breadth long, and none is as deep as a fingernail."""
    from helpers import noise, ramp
    x, y, z = p.T; ay = np.abs(y); on = ramp(.735, .755, z) * ramp(.860, .825, z) * ramp(.600, .660, x) * ramp(.006, .016, ay); i = np.flatnonzero(on > 0); out = np.zeros(len(p)); u = ay[i] + .6 * (.72 - x[i]); q = np.stack([(.80 * u + .60 * z[i]) * .30, (-.60 * u + .80 * z[i]), np.sign(y[i]) * .5], 1); q = q + .0035 * np.stack([noise(p[i], .020, 241), noise(p[i], .020, 242), 0 * u], 1)
    for size, seed, deep in ((.0060, 243, .00046), (.0036, 244, .00028)): out[i] += deep * np.exp(-(noise(q, size, seed, 1) / .17) ** 2) * ramp(-.35, .35, noise(p[i], .014, seed + 4))
    return out * on


RUBBED = np.array((.392, .150, .078))                                  # the rust that comes through on the pads of his lip


def slated(col, p, edge, stroke, slate):
    """His muzzle is one dark clay from the bridge over the nostrils and both lobes to the upper lip, and it runs into the ring round the mouth without a gap. The brown lobes of the shut one, and the rust that came through beside the corner of his mouth, go under it. edge: how far inside the dark clay a spot lies; stroke: which way every stroke leans, to the one clay or the other, so that the border is torn. In the groove between the lobes a trace of brown stays. Beside the pads it reaches back to the last strokes: rust that was left there ended on the ring round the mouth as if cut with a ruler."""
    from helpers import noise, ramp
    y, z = p[:, 1], p[:, 2]; t = edge - .027 * ramp(.772, .750, z) + .014 * ramp(.750, .772, z) * ramp(.90, .86, z) + .008 * np.clip(stroke, -1.4, 1.4) + .013 * noise(p * (.25, 1, 1), .011, 131, 2) + .015 * noise(p * (.6, 1, 1), .036, 132); on = ramp(-.014, .028, t) * (1 - .75 * ramp(.895, .945, z)) * (1 - .35 * np.exp(-(y / .008) ** 2) * ramp(.865, .835, z)); full = on > .9
    own = (col[:, 1] / np.median(col[full, 1])).clip(.5, 1.8) ** .30 if full.any() else np.ones(len(p)); ay = np.abs(y); lobe = ramp(.732, .764, z) * ramp(.850, .815, z)
    warm = lobe * ramp(.625, .690, p[:, 0]) * (.42 + .58 * np.exp(-((ay - .020) / .024) ** 2)) * ramp(.002, .010, ay) * (1 + .55 * noise(p, .021, 236, 2) + .30 * noise(p, .006, 237)).clip(0, 1.5); slate = slate * (own * (1 + .05 * noise(p, .030, 235)))[:, None] * (1 + (.10 * ramp(.740, .770, z) + .14 * lobe)[:, None] * np.array((1.25, 1., .80))) * (1 + ramp(.742, .722, z)[:, None] * np.array((.42, .20, .02)))
    split = np.exp(-((y - .0010 - .0008 * np.sin(z * 60)) / (.0016 + .0022 * ramp(.800, .745, z))) ** 2) * ramp(.806, .768, z) * ramp(.655, .685, p[:, 0]); slate = slate + (RUBBED * own[:, None] - slate) * (.62 * warm).clip(0, .75)[:, None]; return (col + (slate - col) * (.94 * on)[:, None]) * (1 - .74 * split)[:, None]      # and on the two pads the rust under it comes through as a bloom, most beside the split and thin along their lower edge, where a thumb rubbed the dark away. In the split itself the old dark clay stays


# ---------- the form

def part(c, lo, hi):
    """A piece of the block of clay: work on it does not have to go through all of him."""
    import form
    at = tuple(slice(*np.clip(np.round((np.array([lo[k], hi[k]]) - q[0]) / c.step).astype(int), 0, len(q))) for k, q in enumerate((c.x.ravel(), c.y.ravel(), c.z.ravel()))); k = SimpleNamespace(x=c.x[at[0]], y=c.y[:, at[1]], z=c.z[:, :, at[2]], step=c.step); k.shape = tuple(q.stop - q.start for q in at)
    for word in ("cone", "blob", "block", "true"): setattr(k, word, getattr(form.Clay, word).__get__(k))
    return k, at


def face(step=.002):
    """His head the way form.py makes it for all his bodies, but on no neck and with nothing behind the lips."""
    import form
    form.LO, form.HI = np.array([.10, -.27, .47]), np.array([.76, .27, 1.12]); p = form.measures(); whole = form.OWN.masses
    def alone(c, p):
        from form import cut, load, smooth
        head = cut(c.slim(load(c.x, c.y, c.z), 1 + .015 * smooth((.67 - c.x) / .22)), .62 * (c.x - .30) + .78 * (c.z - .765), .10); return np.full(c.shape, .3, np.float32), cut(head, .783 * (c.x - .256) - .622 * (c.z - .964), .035)
    form.OWN.masses = alone; form.hall = lambda *_: np.float32(1.); c, f, at, own = form.build(step, p); form.OWN.masses = whole; e = form.eyes(at)
    OUT.mkdir(parents=True, exist_ok=True); np.savez(OUT / "face.npz", f=f.astype(np.float32), own=own.astype(np.float32), lo=form.LO, hi=form.HI, step=step, eye=np.array(e["at"]), ball=e["ball"], turn=np.array([e["turn"][1], e["turn"][-1]]), mouth=np.array([p["mouth"][0], p["mouth"][2], FRONT]), ear=p["ear"], spots=np.array([at[k] for k in ("eye", "nostril", "corner", "middle")])); print("face", c.shape, flush=True)


def hollow(x, y, z):
    """The room behind his lips, seen from the skull: a palate, flat where the big teeth come out of it, two cheeks, a trough that the tongue lies in, and a throat that ends in the dark. Below zero inside, nearly a distance."""
    from scipy.interpolate import PchipInterpolator
    line = lambda *q: PchipInterpolator(*np.array(q).T)(np.clip(x, .30, .80)).astype(np.float32); top = line((.30, .690), (.36, .715), (.42, .738), (.48, .746), (.55, .742), (.60, .7345), (.633, .7345), (.686, .7345), (.704, .7120), (.80, .690)); low = line((.30, .655), (.358, .644), (.384, .628), (.425, .600), (.467, .573), (.509, .5470), (.535, .5490), (.556, .5530), (.572, .5610), (.590, .5700), (.62, .572), (.80, .560))
    wide = line((.30, .032), (.38, .048), (.45, .062), (.50, .066), (.542, .0665), (.571, .0750), (.62, .0755), (.80, .0780)); m, h = (top + low) / 2, (top - low) / 2; v = (z - m) / h; p = np.where(v > 0, 2.7, np.interp(x, (.50, .55), (3.4, 2.2))).astype(np.float32); r = ((np.abs(y) / wide) ** p + np.abs(v) ** p + 1e-9) ** (1 / p)
    f = (r - 1) * np.minimum(h, wide); end = .336 - x; k = .050; q = np.clip(k - np.abs(f - end), 0, None) / k; f = np.maximum(f, end) + q * q * q * k / 6; import teeth; return f + (teeth.folds(x, y, z) if hasattr(teeth, "folds") else 0)      # and the creases of his cheeks


def bite(c):
    """From the side: what is open in front of the edge of his mouth, below zero there. The upper lip hangs over it in two lobes, round in front, with a notch between them."""
    from scipy.interpolate import CubicSpline
    from skimage.measure import points_in_poly
    from scipy.spatial import cKDTree
    q = np.r_[[(.95, .8900), (.780, .7900), (.728, .7430), (.702, .7205), (.668, .7155)], LIPS[1:, ::2][:-1], [(.5760, .5530), (.5900, .5490), (.6300, .5200), (.95, .30)]]; t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1) ** .5)]; q = CubicSpline(t, q)(np.linspace(0, t[-1], 1500)); x, z = c.x.ravel(), c.z.ravel(); notch = np.linspace(0, .012, 7)
    g = np.stack(np.meshgrid(x, np.arange(z[0] - .014, z[-1] + c.step, c.step), indexing="ij"), -1); f = cKDTree(q).query(g.reshape(-1, 2), workers=-1)[0].reshape(g.shape[:2]); f = np.where(points_in_poly(g.reshape(-1, 2), q).reshape(g.shape[:2]), -f, f)
    drop = (.0110 * np.exp(-((c.y.ravel() - .001) / .0110) ** 2) + .0160 * np.exp(-((c.y.ravel() - .001) / .0300) ** 2) + .0030 * soft(.040, .085, np.abs(c.y.ravel())))[None, :, None] * soft(.60, .67, c.x); at = (c.z - drop - (z[0] - .014)) / c.step; i = np.clip(at.astype(int), 0, g.shape[1] - 2); w = (at - i).astype(np.float32); k = np.arange(len(x))[:, None, None]; return (f[k, i] * (1 - w) + f[k, i + 1] * w).astype(np.float32)


def shut(c, f, d, sides=(1, -1)):
    """His eyes, pressed shut: the open ones are filled and smoothed over, then a big soft lid lies on them, down to one long dark line that starts level in front and hangs at its back end; under it a flat cushion. All spots are (x, z), read off the picture through its camera, and they lie on whatever skin is there."""
    from form import bend, cut, limb, union
    from scipy.ndimage import gaussian_filter, map_coordinates
    f = f.copy(); r = float(d["ball"]); seams = []
    for s in sides:
        e = d["eye"] * (1, s, 1); k, at = part(c, e + (-.13, -.12, -.14), e + (.16, .12, .14)); g = f[at]; x, y, z = (q.ravel() for q in (k.x, k.y, k.z)); off = EYE["off"] if s > 0 else EYE["off"] + (-.002, -.0015)
        far = np.sqrt((k.x - e[0]) ** 2 + (k.y - e[1]) ** 2 + (k.z - e[2]) ** 2); full = gaussian_filter(np.minimum(g, far - r - .006), .0085 / c.step); w = soft(.098, .078, np.sqrt((k.x - e[0]) ** 2 + (k.z - e[2]) ** 2)) * soft(.0, .02, s * k.y - .06); g = g * (1 - w) + full * w
        def on(pts, h, n=40):                                           # these spots on the skin of now, h above it
            q = bend([(a + off[0], 0, b + off[1]) for a, b in pts], n); deep = np.linspace(.19, .06, 260); at_ = [(np.repeat(q[:, i, None], 260, 1) - o[0]) / c.step for i, o in ((0, x), (2, z))]; v = map_coordinates(g, [at_[0], np.broadcast_to((s * deep - y[0]) / c.step, (n, 260)), at_[1]], order=1, mode="nearest"); i = np.argmax(v < 0, 1); q[:, 1] = s * deep[i]; n_ = np.array((.21, s * .97, .10)); return q + n_ * np.asarray(h, float).reshape(-1, 1)
        fade = lambda *k_: np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, len(k_)), k_)
        lid = np.array([.006, .0165, .0230, .0235, .0205, .0140, .006]); lid = fade(*lid); g = union(g, limb(k, on(EYE["lid"], .0040 - lid), list(lid), .003), .024)      # the upper lid, thick and soft
        low = fade(.004, .010, .014, .015, .012, .006); g = union(g, limb(k, on(EYE["bag"], .0012 - low), list(low), .003), .026)      # the lower one is pushed up under it
        g = cut(g, limb(k, on(EYE["fold"], .0048), list(.0004 + .0034 * fade(0, .6, 1, .9, .5, .15)), .003), .020)      # the furrow between the lid and the brow, deepest in front
        g = cut(g, limb(k, on(EYE["under"], .0056), list(.0004 + .0052 * fade(.7, .8, .6, .3, 0)), .003), .012)      # and the crease that runs down from the front corner
        thin = .0004 + .0034 * fade(.02, .45, .90, 1, .80, .60, .50); skin = on(EYE["line"], 0.)
        for q in (.0024, -.0010, -.0045, -.0080, -.0110): g = cut(g, limb(k, skin + (0, 0, -.20 * q) + np.array((.21, s * .97, .10)) * q, list(thin * (1 if q > -.005 else .7)), .002), .0035)      # the line goes in deep and a little up, so the lid hangs over it
        f[at] = g; seams.append(np.c_[skin - (0, 0, .0006), thin])
    return f, np.concatenate(seams)


def sheet(c):
    """The cheeks and the jaw in one: from the side of the muzzle the skin is stretched down over the corner of the mouth to the jaw, which hangs below as a narrow trough with a round keel."""
    from scipy.interpolate import PchipInterpolator
    low, at, wide, top = (np.asarray(PchipInterpolator(SHEET[:, 0], SHEET[:, k])(np.clip(c.x, SHEET[0, 0], SHEET[-1, 0])), np.float32) for k in (1, 2, 3, 4)); end = (1 - np.clip((c.x - .50) / .084, 0, .999) ** 2.6) ** (1 / 2.6); up = np.clip((c.z - at) / (.785 - at), 0, 1); half = (wide + (top - wide) * up * up * (3 - 2 * up)) * end; down = np.clip((at - c.z) / ((at - low) * end ** .22), 0, 6); k = 1.65 + .70 * soft(.42, .50, c.x) + .75 * soft(.50, .57, c.x); r = ((np.abs(c.y) / half) ** k + down ** k + 1e-9) ** (1 / k)
    return c.true(np.maximum((r - 1) * np.minimum(half, at - low), np.maximum(np.maximum(SHEET[0, 0] - c.x, c.x - .584), c.z - .80)))


PAD = (.6560, .0435, .7710), (.0750, .0450, .0600)                      # one half of his upper lip: where its middle is and how big it is, seen from the skull


ROLL = np.array([(.6990, .0200, .7510, .0110), (.6960, .0290, .7400, .0180), (.6925, .0410, .7370, .0210), (.6830, .0530, .7400, .0190), (.6640, .0610, .7420, .0160), (.6420, .0650, .7410, .0130), (.6200, .0690, .7380, .0100)])      # and its lower edge, from the split round to the side: x, |y|, z, and how thick


def pads(c, f, open_):
    """The upper lip while he yawns: no board with an edge, but two plump pads that hang from under the nostrils. So the front of the muzzle is first taken back below them, and round at the sides; then a cushion is laid on either side of the split, and its lower edge is a roll that curls back under to the teeth."""
    from form import bend, cut, limb, union
    k, at = part(c, (.58, -.15, .67), (.76, .15, .87)); y = np.abs(k.y); low = soft(.845, .765, k.z); g = cut(f[at], .737 + .030 * soft(.780, .860, k.z) - (.004 + .026 * np.exp(-(y / .014) ** 2) + .060 * soft(.050, .115, y)) * low - k.x, .020); g = cut(g, .108 + .16 * (.66 - k.x) + .06 * soft(.630, .580, k.x) + .030 * soft(.790, .860, k.z) - .038 * soft(.800, .725, k.z) - y, .030); g = cut(g, open_[at], .014 + .026 * soft(.585, .64, k.x)); (x, w, z), r = PAD
    line = bend(ROLL, 22)
    for s in (1, -1): g = union(union(g, k.blob((x, s * w, z), r), .020), limb(k, line[:, :3] * (1, s, 1), list(line[:, 3]), .004), .038)
    side = soft(.58, .60, k.x) * soft(.67, .68, k.z); f = cut(f, open_, .014); f[at] = f[at] * (1 - side) + g * side; return f


def head(step):
    """The upper half of his head with its lips parted, the cheeks, the jaw and the lips, all seen from the skull; and the hollow and the gums apart from it."""
    import form
    from form import Clay, bend, cut, limb, union
    d = dict(np.load(OUT / "face.npz")); form.LO, form.HI = d["lo"], d["hi"]; c = Clay(float(d["step"])); f = d["f"]; half, mid, front = d["mouth"]; open_ = bite(c); f, seam = shut(c, f, d)
    f = union(f, sheet(c), .040); f = pads(c, f, open_)
    k, at = part(c, (.60, -.05, .69), (.76, .05, .86)); z = np.linspace(.812, .712, 26); x = k.x.ravel(); j = np.argmin(np.abs(k.y.ravel() - .014)); front_ = np.array([x[np.flatnonzero(f[at][:, j, i] < 0)[-1]] if (f[at][:, j, i] < 0).any() else .70 for i in np.argmin(np.abs(k.z.ravel()[:, None] - z), 0)]); front_ = np.maximum(front_, np.interp(z, (.715, .765), (.700, .7225))); deep = np.linspace(0, 1, 26) ** 1.3
    f[at] = cut(f[at], limb(k, np.c_[front_ + .0215 - .0052 * deep, .0010 + 0 * z, z], list(.0220 + 0 * z), .003), .012)      # his two lobes are cushions, they go round into the split
    for q in (0, .35, .68, 1): f[at] = cut(f[at], limb(k, np.c_[front_ + .0040 - .0330 * q * deep, .0010 + .0008 * np.sin(z * 60), z], list(.0010 + (.0052 - .0018 * q) * deep), .003), .008)      # the split of the upper lip is a thin cut that goes deeper the further down it runs, and his two lobes part at its end: they are pulled apart while he yawns
    seam = np.r_[seam, np.c_[front_ + .0030 - .0364 * deep, .0010 + .0008 * np.sin(z * 60), z, .0006 * deep]]      # and it is dark down there
    k, at = part(c, (.49, -.13, .49), (.74, .13, .77)); axis = np.array((.83, 0, -.56)); r = np.interp(np.linspace(0, 1, 40), [0, .10, .22, .45, .62, .80, 1], [.004, .009, .0125, .0130, .0145, .0190, .0212]); far = np.linspace(0, 1, 40)[:, None]; aside, behind = .90 - .40 * soft(.55, .95, far), .43 - .13 * soft(.55, .95, far)
    for s in (1, -1):                                                  # the edge of the lips: no ring laid round a hole, only the skin turned in, as thick as a finger on the sides and thicker below; above, his two lobes hang over it
        line = bend(LIPS * (1, s, 1), 40); out = line - (.602, 0, .640); out -= (out @ axis)[:, None] * axis; out /= np.linalg.norm(out, axis=1)[:, None]; f[at] = union(f[at], limb(k, line + r[:, None] * (aside * out - behind * axis), list(r), .004), .026)
    room = c.true(np.broadcast_to(hollow(c.x, c.y, c.z), c.shape).copy()); gum = np.full(c.shape, .05, np.float32); up, low = (getattr(form, "gum_" + q, None) for q in ("up", "low"))
    if up: gum = np.minimum(up(c.x, c.y, c.z, front, mid), gum)
    if low: x, z = lifted(c.x - LOW, c.z); gum = np.minimum(gum, low(x, c.y, z, front, mid))
    return c, f, room, gum.astype(np.float32), {**d, "seam": seam}


def lean(p):
    """Nobody is built with a ruler: the slow, small bend that lived_in() gives all his bodies."""
    from form import lived_in
    from scipy.ndimage import map_coordinates
    lo, step = p.reshape(-1, 3).min(0) - .03, .025; n = np.ceil((p.reshape(-1, 3).max(0) + .03 - lo) / step).astype(int) + 2; g = np.stack(np.meshgrid(*[lo[k] + step * np.arange(n[k]) for k in range(3)], indexing="ij"), -1).reshape(-1, 3); by = (lived_in(g) - g).reshape(*n, 3); at = ((p.reshape(-1, 3) - lo) / step).T
    return np.stack([map_coordinates(by[..., k], at, order=1) for k in range(3)], 1).reshape(p.shape).astype(np.float32)


def seat(m):
    """What he asks of the body that sits (sitting.py, handed over by bodies.py): everything as it is there, only with his own PEAR, the shoulders further back, and a little rounder on the ground."""
    from form import FLOOR, bend, limb, union
    if hasattr(m, "plain"): return
    m.plain, m.PEAR = (m.rump, m.thigh, m.free, m.crease), PEAR
    m.free = lambda x, z: m.plain[2](x, z) * (.28 + .40 * soft(.17, .05, z)); m.crease = lambda p: m.plain[3](p) * (.30 + .50 * soft(.17, .05, p[:, 2]))      # his haunch is only a soft swelling, its upper edge is lost in the flank; the fold of the one that sits is left where the knee lies on the foot
    if hasattr(m, "LINE"): from scipy.interpolate import PchipInterpolator; from scipy.ndimage import gaussian_filter1d; m.LINE = [gaussian_filter1d(PchipInterpolator(PEAR[:, 0], PEAR[:, k])(np.clip(m.RISE, PEAR[0, 0], PEAR[-1, 0])), .026 / (m.RISE[1] - m.RISE[0]), mode="nearest") for k in (1, 2, 3, 4)]
    by = lambda c: (SEAT[0] + (SEAT[1] - SEAT[0]) * soft(.16, .44, c.z)).astype(np.float32); m.rump = lambda c, s: union(m.plain[0](SimpleNamespace(x=(c.x - by(c) + .216) / .92 - .216, y=c.y, z=c.z), s), m.egg(c, (PAT[0], s * PAT[1], PAT[2]), PAT[3:], 0, 2.), .10); m.thigh = lambda c, s: m.plain[1](SimpleNamespace(x=c.x - .050, y=c.y + s * .010, z=c.z), s)      # and a pat of clay fills the hollow behind, between his back and the haunch: from there his picture shows one round line
    def arm(c, s, low=0): q = m.FRONT[s]; x, y = q["x"], q["y"]; a, b, h, r = SHOULDER; line = bend([(a, s * b, h, r), (x - .038, s * (y + .010), .27, .077), (x - .029, s * (y + .003), .15, .0595), (x - .011, s * y, .05, .0500), (x + .002, s * y, FLOOR - .02, .0490)], 24)[-low:]; return limb(c, line[:, :3], line[:, 3], .008)
    m.arm = arm


def bent(p, d):
    """The same, read out of form.npz: Blender does not know form.py, and teeth and eyes have to sit as crooked as the clay round them."""
    lo, step, g = d["bent_at"][:3], float(d["bent_at"][3]), d["bent"]; at = np.clip((np.asarray(p, float) - lo) / step, 0, np.array(g.shape[:3]) - 1.001); i = at.astype(int); w = at - i; out = 0
    for k in np.ndindex(2, 2, 2): out = out + (np.where(k, w, 1 - w).prod(-1))[..., None] * g[tuple(np.moveaxis(i + k, -1, 0))]
    return p + out


def form(fine=.002, coarse=None):
    """All of him: the trunk, and the head laid on it with its tip and its lean."""
    import form as F, sitting
    from form import Clay, cut, union
    from helpers import normals
    from scipy.ndimage import gaussian_filter, map_coordinates
    from scipy.spatial import cKDTree
    from skimage import measure
    import bodies
    c0, solid, room_, gum, d = head(fine); lo0, s0 = c0.x.ravel()[0], c0.step; low = np.array((c0.x.ravel()[0], c0.y.ravel()[0], c0.z.ravel()[0])); p = F.measures()
    for name, a, b, step in (("field", bodies.LO, bodies.HI, coarse or 2 * fine), ("field-head", (-.02, -.27, .47), (.70, .27, 1.12), fine)):
        F.LO, F.HI = np.array(a, float), np.array(b, float); c = Clay(step); body, _ = sitting.masses(c, p); f = np.empty(c.shape, np.float32); y, z = np.meshgrid(c.y.ravel(), c.z.ravel(), indexing="ij")
        for i, part_ in enumerate(np.array_split(np.arange(c.shape[0]), 24)):      # slice by slice: where was this spot before the head went back
            q = np.stack(np.broadcast_arrays(c.x.ravel()[part_][:, None, None], y[None], z[None]), -1).astype(np.float32); q = q - lean(q); x_, z_ = back(q[..., 0], q[..., 2]); at = (np.stack([x_, q[..., 1], z_]) - low[:, None, None, None]) / s0; take = lambda g, far: map_coordinates(g, at, order=1, cval=far, mode="constant")
            g = union(body[part_], take(solid, .3), .075); hole = take(room_, .3); g = cut(g, hole, .0075); f[part_] = union(g, take(gum, .05), .006)
        f = gaussian_filter(np.maximum(f, .0005 - F.height(c.x, c.y, c.z)), .6); np.savez(OUT / f"{name}.npz", f=f.astype(np.float32), lo=F.LO, step=step); print(name, c.shape, flush=True)
        if name == "field": v, t, _, _ = measure.marching_cubes(f, 0, spacing=(step,) * 3); v, t = biggest(v + F.LO, t); keep = dict(lo=F.LO, step=step)
    was = v - lean(v); h = home(was); R = turns(was); n = normals(v, t).astype(np.float64); up = np.einsum("aji,aj->ai", R, n); x_, z_ = back(was[:, 0], was[:, 2]); q = np.stack([x_, was[:, 1], z_], 1); take = lambda g, far: map_coordinates(g, (q - low).T / s0, order=1, cval=far, mode="constant")
    ear = d["ear"]; proud = np.where((np.abs(q[:, 0] - ear[0]) < .13) & (q[:, 2] > ear[2] - .12), take(d["own"], .3), -.05); from form import bend; line = np.concatenate([bend(LIPS * (1, s, 1), 200) for s in (1, -1)]); far = cKDTree(line).query(q)[0]
    at_ = np.array(bodies.LO, float); g = np.stack(np.meshgrid(*[np.arange(at_[k], bodies.HI[k] + .05, .05) for k in range(3)], indexing="ij"), -1); crooked = lean(g)
    J = d["turn"]; lids = d["eye"] + ((.009, -.002, -.010), (.026, -.006, .004)); E = np.array([lids[0] * (1, s, 1) for s in (1, -1)]); now = skull(E); now = now + lean(now); a = np.radians(TIP); T = np.array(((np.cos(a), 0, -np.sin(a)), (0, 1, 0), (np.sin(a), 0, np.cos(a)))); look = np.array([np.r_[now[k][None], J[k] @ T.T] for k in range(2)]); hole = take(room_, .3); outside = soft(-.001, .004, hole)
    own, sure = slate(v, chin(q, far, outside)); own = np.where(outside > .5, own, .05); dark = dict(chin=own.astype(np.float32), sure=sure.astype(np.float32))
    np.savez(OUT / "form.npz", **{k: d[k] for k in ("ball", "turn", "mouth", "ear")}, eye=lids[0], lids=lids[1], spots=d["spots"], **keep, v=v.astype(np.float32), even=v.astype(np.float32), t=t, n=n.astype(np.float32), home=h.astype(np.float32), upright=up.astype(np.float32), turned=R.astype(np.float32), proud=proud.astype(np.float32), rim=far.astype(np.float32), room=hole.astype(np.float32), seam=np.maximum(cKDTree(d["seam"][:, :3]).query(q)[0] - d["seam"][cKDTree(d["seam"][:, :3]).query(q)[1], 3], 0).astype(np.float32), deep=((.602 - q[:, 0]) * .83 + (q[:, 2] - .640) * .56).astype(np.float32), **dark,  look=look, eyes=now, bent=crooked, bent_at=np.r_[at_, .05]); print("points", len(v), "from", v.min(0).round(3), "to", v.max(0).round(3), flush=True)


def slate(p, k):
    """How far a spot lies inside the dark rubbed clay, as his picture shows it (likeness/yawned.py), on both sides the same; k is what counts where the picture shows nothing."""
    from scipy.spatial import cKDTree
    c = np.load(Path(__file__).with_name("yawning.npz")); far, i = cKDTree(c["spot"]).query(p * (1, 0, 1) + np.abs(p) * (0, 1, 0), k=6, workers=-1); g = np.exp(-(far / .006) ** 2) * c["knows"][i] + 1e-9; w = soft(.020, .008, far[:, 0]) * soft(.2, .8, c["knows"][i].max(1)); return k * (1 - w) + (g * c["dark"][i]).sum(1) / g.sum(1) * w, w


def chin(q, far, outside):
    """How far a spot lies inside the dark rubbed clay round the opening, above zero in it, seen from the skull. Read off the picture: hardly a finger's breadth at the corner, twice that along the jaw, the whole chin."""
    x, z = q[:, 0], q[:, 2]; at = np.degrees(np.arctan2(z - .640, x - .640)); at = np.where(at > 90, at - 360, at); wide = np.interp(at, (-270, -215, -190, -165, -150, -140, -120, -90), (.034, .046, .050, .054, .062, .070, .076, .082)); k = wide - far; under = np.minimum((x - .492) * .9, (.585 - z) * 1.); k = np.maximum(k, np.minimum(under, .05)); return np.where(outside > .5, k, .05) * soft(.30, .15, far) - .3 * soft(.15, .30, far)


def biggest(v, t):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    part = connected_components(coo_matrix((np.ones(2 * len(t)), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (len(v),) * 2))[1]; big = part == np.bincount(part).argmax(); at = np.cumsum(big) - 1; return v[big], at[t[big[t[:, 0]]]].astype(np.int32)


# ---------- in Blender

def save():
    """Bones in the one that yawns, where they are when his head is back. Head, neck and back still move a little, the mouth stays open: teeth and tongue were set into it."""
    import bpy, actor, rig
    from mathutils import Matrix, Vector
    bpy.ops.wm.read_factory_settings(use_empty=True); actor.RAW = rig.RAW = OUT; out = actor.build(); body, d = out["body"], out["form"]; [bpy.data.objects.remove(x) for x in out["glints"]]; E = np.array([d["eye"] * (1, s, 1) for s in (1, -1)]); bones = rig.layout({**d, "eyes": E}); home_ = np.load(OUT / "skin.npz")["even"].astype(np.float64); own = rig.seated(home_, bones)
    if hasattr(rig, "own_bones"): own = rig.own_bones("weights", rig.seated)(home_, bones)
    much = lambda p: float(soft(.43, .75, .592 * p[0] + .806 * p[2])); moved = lambda k, p: jaw(p) if k in ("jaw", "tongue") else skull(p) if k == "head" or k.split(".")[0] in ("ear", "eye") else np.array(p, float) + much(skull(p)) * (skull(p) - p)
    v = np.load(OUT / "skin.npz")["v"].astype(np.float64); here = {k: (moved(k, p), moved(k, q), *rest) for k, (p, q, *rest) in bones.items()}; n = np.array((.78, 0, .63)); n[0], n[2] = spun(n[0], n[2], .5 * TIP, (0, 0)); trunk = rig.up_the_back(v, here, (("head", .30 + .06 * soft(0, 1, (.34 - home_[:, 0]) / .20), tuple(moved("neck", (.285, 0, .69))), tuple(n)), ("neck", .34), ("chest", .38), ("belly", .28))); legs = sum(w for k, w in own.items() if k not in trunk); own.update({k: w * (1 - legs) for k, w in trunk.items()})      # from his hips to his skull the bones hand over where the clay is now, not where it was: there his neck was pressed together
    a = bpy.data.armatures.new("Gravy bones"); arm = bpy.data.objects.new("Gravy bones", a); s = bpy.context.scene; s.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm; arm.select_set(True); bpy.ops.object.mode_set(mode="EDIT")
    for k, (p, q, up, skin) in bones.items(): b = a.edit_bones.new(k); b.head, b.tail = (tuple(moved(k, w)) for w in (p, q)); b.use_deform = skin; b.align_roll((0, 0, 1) if abs((Vector(q) - Vector(p)).normalized().z) < .8 else (1, 0, 0))
    for k, (_, _, up, _) in bones.items():
        if up: a.edit_bones[k].parent = a.edit_bones[up]
    for end in ("hand.L", "hand.R"): a.edit_bones[end].parent = a.edit_bones[end.replace(".", " goal.")]
    bpy.ops.object.mode_set(mode="OBJECT"); rig.hand_over(body, own, home_, bones, np.zeros(len(home_), np.float32)); [setattr(a.bones[k], "use_deform", True) for k in ("ear.L", "ear.R")]; a.bones["jaw"].use_deform = False
    v = np.empty(len(home_) * 3, np.float32); body.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3).astype(np.float64); x, z = back(v[:, 0], v[:, 2]); w = soft(.43, .75, .592 * v[:, 0] + .806 * v[:, 2])[:, None]; body.data.attributes["rest_position"].data.foreach_set("vector", (v * (1 - w) + np.stack([x, v[:, 1], z], 1) * w).astype(np.float32).ravel())      # the clay is mixed as if his head were still level, but evenly, also where his mouth is open, and over the whole length of his neck: where it was folded the grain was dragged into fine lines
    body.shape_key_add(name="Basis"); body.parent = arm; m = body.modifiers.new("Bones", "ARMATURE"); m.object = arm; m.use_deform_preserve_volume = True; arm["body"] = "yawning"; hold = [(x, "eye" + k) for x, k in zip(out["eyes"], (".L", ".R"))]; [setattr(x, "scale", (.80,) * 3) for x in out["eyes"]]      # nobody sees his eyes, they are only smaller so that none looks out of the line between the lids
    for x, bone in rig.mouth(d):                                        # as they stand when he opens wide, out of the gums, and then along with the half of the mouth they belong to
        key = x.data.shape_keys.key_blocks.get("gape") if x.data.shape_keys else None; q = np.empty(len(x.data.vertices) * 3, np.float32); (key.data if key else x.data.vertices).foreach_get("co", q); x.shape_key_clear() if key else None; q = q.reshape(-1, 3); q = bent(skull(q) if bone == "head" else skull(fallen(q) + (LOW * (bone == "jaw"), 0, 0)), d); x.data.vertices.foreach_set("co", q.astype(np.float32).ravel()); x.data.update(); hold.append((x, bone))
    for x, bone in hold: w = x.matrix_world.copy() if x.matrix_world != Matrix() else x.matrix_basis.copy(); x.parent = arm; x.parent_type = "BONE"; x.parent_bone = bone; b = a.bones[bone]; x.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted(); x.matrix_basis = w
    P = arm.pose.bones
    for k in (".L", ".R"): c = P["forearm" + k].constraints.new("IK"); c.target = arm; c.subtarget = "hand goal" + k; c.chain_count = 2; P["arm" + k].ik_stretch = P["forearm" + k].ik_stretch = .05
    for b in P: b.rotation_mode = "XYZ" if b.name.split(".")[0] not in ("thigh", "arm", "shin", "forearm") else "QUATERNION"
    arm.show_in_front = True; out.update(glints=[], arm=arm, mouth=[x for x, _ in hold[2:]]); actor.ground(out); c = bpy.data.collections.new("Gravy"); s.collection.children.link(c)
    for o in list(s.collection.objects): c.objects.link(o); s.collection.objects.unlink(o)
    s.unit_settings.system = "METRIC"; bpy.ops.wm.save_as_mainfile(filepath=str(RAW.parent / "gravy-yawning.blend")); print("saved", len(c.objects), "parts", flush=True)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]; sys.argv = sys.argv[:1]; dict(face=face, form=form, save=save)[a[0]](*map(float, a[1:]))
