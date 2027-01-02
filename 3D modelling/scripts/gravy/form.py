"""Gravy the capybara, the form under the fur: every part is a rule for "how far is this point from the clay", measured off his character sheet, blended the way clay is.

    ../../tools/venv/bin/python form.py .003            the whole of him
    ../../tools/venv/bin/python form.py .0015 --head    his head once more, finer

x runs to the nose, y to his left, z up; he is 1.4 long. px() turns a spot on the side view of the sheet (cut out 1500 wide) into x and z.
Writes models/gravy/raw/form.npz: the skin, and for every point how much fur grows there.
"""
import json
import os
import sys
from copy import copy
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
from skimage import measure
from head import load

import bodies
from teeth import gum_low, gum_up                                     # the clay round the roots of his teeth when his mouth is modelled open (yawning.py)
from bodies import ASLEEP, FLOOR, RAW as OUT, SIT, STEP, height                             # one head, six figures (bodies.py): a standing body bent into a seat gets pinched. SIT: he has a body of its own, and his floor is in another place
LO, HI = np.array(bodies.LO), np.array(bodies.HI); OWN = None
HEAD = "--head" in sys.argv                                            # only the head, for a quick look at the face
if HEAD: LO, HI = np.array([.10, -.27, .56]), np.array([.76, .27, 1.12])
FOOT = "--foot" in sys.argv                                            # or only his right front foot
if FOOT: k = bodies.back([(x, 0, z) for x in (-.02, .34) for z in (-.02, .36)]); LO, HI = np.array([k[:, 0].min(), -.30, k[:, 2].min()]), np.array([k[:, 0].max(), .04, k[:, 2].max()])


def px(x, y):
    """The hind end stands further from the camera and looks higher up on the sheet than it is."""
    x = (x - 750) / 1000
    return x, (1130 - y) / 1000 - .035 * np.clip(-x / .6, 0, 1)


def union(a, b, k):
    h = np.clip(k - np.abs(a - b), 0, None) / k
    return np.minimum(a, b) - h * h * h * k / 6


def cut(a, b, k):
    return -union(-a, b, k)


def smooth(q):
    q = np.clip(q, 0, 1); return q * q * (3 - 2 * q)


def wider(a, shape):
    """From every second point back to all of them."""
    for k, n in enumerate(shape):
        a = np.moveaxis(a, k, 0); b = np.empty((n, *a.shape[1:]), a.dtype); b[::2] = a[:len(b[::2])]; m = len(b[1::2]); b[1::2] = (a[:m] + a[np.minimum(np.arange(m) + 1, len(a) - 1)]) / 2; a = np.moveaxis(b, 0, k)
    return a


class Clay:
    def __init__(self, step):
        self.step = step
        n = np.ceil((HI - LO) / step).astype(int) + 1
        self.x, self.y, self.z = np.meshgrid(*[LO[i] + step * np.arange(n[i], dtype=np.float32) for i in range(3)], indexing="ij", sparse=True)
        self.shape = tuple(n)

    def room(self):
        """The same grid, seen from the room he is in: x along him, z up from the floor."""
        c = copy(self); c.x, c.y, c.z = bodies.upright(self.x, self.y, self.z); return c

    def trunk(self):
        """And from the room he stands in, as his trunk sees it: the same, but when he walks."""
        c = self.room(); c.x, c.y, c.z = bodies.trunk(c.x, c.y, c.z); return c

    def slim(self, f, by):
        """The same thing narrower from side to side, by as much as "by" says at every x."""
        y = self.y.ravel(); out = np.empty_like(f)
        for i, q in enumerate(by.ravel()): u = np.clip((y * q - y[0]) / self.step, 0, len(y) - 1.001); k = u.astype(int); w = (u - k).astype(np.float32)[:, None]; out[i] = (f[i, k] * (1 - w) + f[i, k + 1] * w) / q
        return out

    def blunt(self, f, at, r, by):
        """Round about one spot every edge is rubbed down."""
        i = tuple(slice(*np.clip(np.round((at[k] + np.array([-1, 1]) * r - LO[k]) / self.step).astype(int), 0, self.shape[k])) for k in range(3)); far = np.sqrt((self.x[i[0]] - at[0]) ** 2 + (self.y[:, i[1]] - at[1]) ** 2 + (self.z[:, :, i[2]] - at[2]) ** 2) / r
        f = f.copy(); f[i] += (gaussian_filter(f[i], by / self.step, mode="nearest") - f[i]) * smooth(1.6 - 1.6 * far); return f

    def true(self, f):
        """Any rule that is zero on the surface becomes a distance near it."""
        g = np.gradient(f, self.step); near = f / np.maximum(np.sqrt(sum(q * q for q in g)), 1e-3); solid = f < 0
        few = solid[::2, ::2, ::2]; far = np.where(few, .5 - distance_transform_edt(few), distance_transform_edt(~few) - .5).astype(np.float32) * 2
        far = wider(gaussian_filter(far, max(1.2, .006 / self.step)), self.shape) * self.step; t = np.clip(np.abs(far) / self.step / 3 - 1, 0, 1)
        return np.where((np.sign(near) == np.sign(far)) | (t == 0), near * (1 - t) + far * t, far).astype(np.float32)

    def loft(self, stations, power=2.2, skew=0.):
        """Stations along x: where, top, bottom, half the width. Between them it runs smoothly, the ends are round."""
        s = np.array(stations, float); s = s[np.argsort(s[:, 0])]
        ax = self.x.ravel(); inside = np.clip(ax, s[0, 0], s[-1, 0])
        mid = PchipInterpolator(s[:, 0], (s[:, 1] + s[:, 2]) / 2)(inside)
        h = np.sqrt(np.maximum(PchipInterpolator(s[:, 0], ((s[:, 1] - s[:, 2]) / 2) ** 2)(inside), 1e-6))
        w = np.sqrt(np.maximum(PchipInterpolator(s[:, 0], s[:, 3] ** 2)(inside), 1e-6))
        mid, h, w = [q.astype(np.float32)[:, None, None] for q in (mid, h, w)]
        v = (self.z - mid) / h; p = power if np.isscalar(power) else np.interp(ax, [q for q, _ in power], [e for _, e in power]).astype(np.float32)[:, None, None]
        u = np.abs(self.y) / (w * (1 - skew * np.clip(v, -1, 1)))
        r = (u ** p + np.abs(v) ** p + 1e-9) ** (1 / p)
        f = (r - 1) * np.minimum(h, w)
        f = np.maximum(f, np.maximum(s[0, 0] - self.x, self.x - s[-1, 0]))
        return self.true(np.broadcast_to(f, self.shape).copy())

    def sweep(self, rows):
        """One mass along a bent line. Every row is a cut through him: a point on the back, the point below it on the belly, the chest or the throat, half the width there, how square the cut is (2 is an egg, 3 nearly a box), and how much wider it is towards the back; the cuts stand upright in the body and lean back more and more up the neck. The first one is the tip of the rump."""
        from scipy.interpolate import LinearNDInterpolator
        q = np.array(rows, float); q = np.r_[(q[1:4] * (1, 1, 1, 1, -1, 1, -1))[::-1][:, [2, 3, 0, 1, 4, 5, 6]], q]; run = CubicSpline(np.arange(len(q)) - 3., q)      # before the tip the same rows once more, upside down: so the rump closes round
        t, v = np.meshgrid(np.linspace(0, len(rows) - 1, 60 * len(rows)), np.linspace(-1.7, 1.7, 86), indexing="ij"); p = run(t); at = (p[..., :2] + p[..., 2:4]) / 2 + v[..., None] * (p[..., :2] - p[..., 2:4]) / 2; a, b = np.gradient(at, axis=0), np.gradient(at, axis=1); good = (a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]) > 1e-9; m = v.shape[1] // 2
        good = np.concatenate([np.cumprod(good[:, m::-1], 1)[:, ::-1], np.cumprod(good[:, m + 1:], 1)], 1) > 0      # far out, where two cuts would cross, there is nothing
        x, z = np.broadcast_arrays(self.x[:, 0], self.z[:, 0]); g = LinearNDInterpolator(at[good], np.stack([t, v], -1)[good])(np.stack([x, z], -1)); out = np.isnan(g[..., 0]); t, v = np.where(out, 0, g[..., 0]), np.where(out, 9, g[..., 1]); p = run(t); w = np.maximum(p[..., 4], 1e-3); h = np.maximum(np.hypot(p[..., 0] - p[..., 2], p[..., 1] - p[..., 3]) / 2, 1e-3)
        w, h, v, power, more = (k.astype(np.float32)[:, None] for k in (w, h, v, p[..., 5], p[..., 6])); u = np.abs(self.y) / (w * (1 + more * np.clip(v, -1, 1))); return self.true(((u ** power + np.abs(v) ** power + 1e-9) ** (1 / power) - 1) * np.minimum(h, w))

    def post(self, rows, x=0., s=1, power=2.2):
        """A leg that stands. Every row is a level cut through it: how high, its back and its front edge, its inner and its outer edge. x: how far this one stands ahead, s: on which side."""
        q = np.array(sorted(rows), float); z = np.clip(self.z, q[0, 0], q[-1, 0]); b, f, i, o = (PchipInterpolator(q[:, 0], q[:, k])(z).astype(np.float32) for k in (1, 2, 3, 4)); rx, ry = (f - b) / 2, (o - i) / 2
        u, v = np.abs(self.x - x - (b + f) / 2) / rx, np.abs(s * self.y - (i + o) / 2) / ry; k = (u ** power + v ** power + 1e-9) ** (1 / power); steep = k ** (1 - power) * np.sqrt((u ** (power - 1) / rx) ** 2 + (v ** (power - 1) / ry) ** 2)
        return cut((k - 1) / np.maximum(steep, 1.), np.minimum(self.z - q[0, 0], q[-1, 0] - self.z), .02)

    def cone(self, a, b, ra, rb, flat=(1, 1, 1)):
        """A limb from a to b, thick ra there and rb here."""
        a, b = np.array(a, np.float32), np.array(b, np.float32); d = b - a
        q = [(c - a[i]) for i, c in enumerate((self.x, self.y, self.z))]
        t = np.clip(sum(q[i] * d[i] for i in range(3)) / (d @ d), 0, 1)
        return np.sqrt(sum(((q[i] - t * d[i]) / flat[i]) ** 2 for i in range(3))) - (ra + (rb - ra) * t)

    def blob(self, c, r, turn=None):
        q = np.stack(np.broadcast_arrays(self.x - c[0], self.y - c[1], self.z - c[2]))
        if turn is not None:
            q = np.einsum("ij,jabc->iabc", np.asarray(turn, np.float32), q)
        r = np.array(r, np.float32); k = np.sqrt(sum((q[i] / r[i]) ** 2 for i in range(3)))
        g = np.sqrt(sum((q[i] / r[i] ** 2) ** 2 for i in range(3)))
        return k * (k - 1) / np.maximum(g, 1e-6)

    def block(self, c, r, lean=0., power=3.4):
        """A block with soft edges; lean: how much it moves forward for every step up. The higher the power, the squarer."""
        z = self.z - c[2]; r = np.array(r, np.float32); q = [np.abs(self.x - c[0] - lean * z) / r[0], np.abs(self.y - c[1]) / r[1], np.abs(z) / r[2]]
        return (sum(a ** power for a in q) + 1e-9) ** (1 / power) * r.min() - r.min()


def press(c, f, spot, way, r, deep, rim=.0005):
    """One push of a thumb: from inside straight out to the skin, and there a shallow, nearly flat dent, the thumb as round as r, longer one way than the other and never a neat oval. Its rim stays to be seen."""
    way = np.array(way, float) / np.linalg.norm(way); q = onto(c, f, spot, way, .20); reach = 1.45 * np.sqrt(2 * r * deep) + .020; val = lambda p: map_coordinates(f, ((p - LO) / c.step)[:, None], order=1, mode="nearest")[0]; slope = np.clip((val(q + .006 * way) - val(q - .006 * way)) / .012, .3, 1.2)
    box = tuple(slice(max(int((q[i] - reach - LO[i]) / c.step), 0), max(int((q[i] + reach - LO[i]) / c.step) + 2, 0)) for i in range(3)); d = (c.x[box[0]] - q[0], c.y[:, box[1]] - q[1], c.z[:, :, box[2]] - q[2])
    along = sum(d[i] * way[i] for i in range(3)); a = np.cross(way, np.sin(97 * np.array(spot))); a /= np.linalg.norm(a); one = sum(d[i] * a[i] for i in range(3)); far = sum(k * k for k in d) - along ** 2 - .55 * one ** 2 + .25 * reach * one * np.sin(one * 2.2 / reach + 40 * spot[0]); dent = rim * np.logaddexp(0, (deep - far / (2 * r)) / rim) * np.clip(1 - (along / reach) ** 2, 0, 1) ** 2; f[box] += (slope * dent).astype(np.float32); return f


def frame(out, up=(0, 0, 1)):
    """Rows: along, up, out."""
    out = np.array(out, float); out /= np.linalg.norm(out); a = np.cross(up, out); a /= np.linalg.norm(a)
    return np.stack([a, np.cross(out, a), out])


# ---- his measurements, off the character sheet. shape.json holds what a fit against the drawings corrected ----
P0 = dict(
    foot=np.array([.092, .098, 1., .68, .87]),                                  # length of the front toes, the hind toes, how wide the feet are; how far the outer toes turn out and how long they are
    ear=np.array([.225, .142, 1.044, .060, .50]),                     # x, y, z, size, how far it opens to the front
    eye=np.array([.459, .099, .937]), nostril=np.array([.056, .853]), mouth=np.array([.062, 0, .714]))   # the middle of the eyeball; y and z; half the width of the mouth, and its height
# His body from the tip of the rump up to the back of his head, in one line and with no parts, in the room he stands in. Fitted to six outlines at once: side, front and back on two of his sheets, each through its own camera, less the thickness of the coat. A point on the back (x, z), the point below it, half the width, how square the cut is, how much wider towards the back.
# The back: nearly level, a gentle fall to the withers, and there one turn up to the ears. The belly hangs down to the elbows. The breast is broad and stands in front of the legs. The throat: level under the jaw, one soft corner, and from there every point lies behind the one above it.
LINE = [(-.796, .612, -.796, .612, .000, 2.1, 0), (-.799, .699, -.799, .516, .101, 2.4, 0), (-.764, .758, -.764, .482, .146, 2.3, 0), (-.725, .823, -.725, .428, .189, 2.3, 0), (-.655, .884, -.655, .377, .231, 2.1, 0), (-.570, .939, -.570, .337, .265, 1.9, 0), (-.460, .966, -.460, .313, .289, 1.9, 0),
        (-.340, .973, -.340, .296, .298, 2.0, 0), (-.220, .963, -.220, .285, .300, 2.1, 0), (-.099, .948, -.090, .288, .299, 2.2, 0), (-.003, .946, .035, .293, .297, 2.3, 0), (.065, .955, .155, .303, .292, 2.4, 0), (.122, .989, .262, .361, .262, 2.3, .15),
        (.169, 1.031, .342, .445, .222, 2.1, .25), (.213, 1.081, .385, .547, .205, 2.0, .28), (.262, 1.116, .427, .648, .198, 2.0, .24), (.311, 1.108, .485, .732, .186, 2.0, .16), (.358, 1.089, .556, .768, .164, 2.0, .08), (.401, 1.058, .619, .788, .118, 2.0, 0)]
# His legs, measured the same way: twelve figures on the four sheets, each through a camera of its own, and the edges of every leg thrown back onto the plane it stands in. How high; back and front edge (x); inner and outer edge (y).
# In front two thick straight posts, plumb under the shoulder, as thick at the wrist as anywhere, the elbow a soft corner against the ribs. Behind a heavy thigh that narrows all the way down to the hock, the hock a corner of its own at the back, and under it a short shin that leans a little forward onto the foot.
FORE = [(.560, .060, .170, .090, .180), (.480, .022, .206, .070, .212), (.420, .006, .219, .058, .230), (.350, .022, .215, .055, .228), (.300, .037, .206, .064, .215), (.260, .050, .199, .073, .206), (.220, .062, .193, .078, .199), (.180, .072, .188, .080, .191), (.140, .081, .185, .082, .186), (.100, .090, .188, .083, .186), (.060, .098, .196, .083, .189), (.030, .104, .204, .083, .192)]
HIND = [(.560, -.640, -.480, .080, .180), (.480, -.676, -.420, .050, .225), (.420, -.682, -.392, .045, .250), (.360, -.668, -.395, .055, .252), (.320, -.663, -.428, .068, .242), (.280, -.664, -.472, .078, .231), (.250, -.668, -.512, .085, .224), (.220, -.671, -.545, .091, .219), (.190, -.668, -.557, .097, .216), (.150, -.659, -.551, .101, .214), (.110, -.646, -.541, .103, .213), (.070, -.632, -.520, .104, .214), (.035, -.620, -.490, .104, .215)]
OUTWARDS = dict(fore=.22, hind=.26)                                    # his feet point outwards
SHAPE, FIT = [Path(__file__).resolve().parent / q for q in ("shape.json", "outline.npz")]
# Set by eye after the fit. The pictures do not quite agree with each other, and what counts in the end is the right look of the face.
BY_HAND = dict(ear={0: .309, 1: .136, 2: .999, 3: .0560, 4: .60}, eye={0: .463, 1: .0865, 2: .9375}, nostril={0: .0590, 1: .870}, mouth={0: .0680, 1: 0, 2: .7125},
               foot={0: .101, 1: .112, 2: 1.08, 3: .95, 4: .92})


def measures():
    p = {k: v.copy() for k, v in P0.items()}
    if SHAPE.exists():
        p.update({k: np.array(v) for k, v in json.loads(SHAPE.read_text()).items() if k in p and len(v) == len(p[k])})
    for k, v in BY_HAND.items():
        for i, x in v.items(): p[k][i] = x
    return p


def limb(c, pts, rs, k, flat=(1, 1, 1)):
    f = None
    for a, b, ra, rb in zip(pts, pts[1:], rs, rs[1:]):
        g = c.cone(a, b, ra, rb, flat); f = g if f is None else union(f, g, k)
    return f


def paws(c):
    """Where his feet stand, his right and his left, first the front ones: the clay as each of them sees it, and what it is made of (feet.py). c: any grid, in the frame of his head."""
    if SIT: return OWN.paws(c)
    out = []; c = feet.Spots(None, *bodies.upright(c.x, c.y, c.z))
    for name, rows, x, y, more in (("fore", FORE, .150, .137, dict(long=.130, out=1., back=(-.064, .046, .095), swell=.050, split=.40, blunt=.25, seed=10)), ("hind", HIND, -.560, .160, dict(long=.136, out=.95, up=(-.35, 0, 1), back=(-.068, .034, .068, .34), swell=.035, split=.42, blunt=.35, seed=20))):
        for i, s in enumerate((-1, 1)):
            far = bodies.WALKS * bodies.STRIDE[name][i]; off = bodies.WALKS and name == "hind" and s == bodies.OFF["side"]; at = dict(x=x + STEP[name][i] + far, y=y, turn=OUTWARDS[name], rolls=off); more_ = dict(more, back=(*more["back"], 1.2)) if name == "fore" and far > 0 else more      # behind the leg that reaches out the clay goes up from the pad at a slant, as the leg does
            out.append((feet.Stood(c, at, s, 0.), dict(more_, heel=feet.leg(leg_of(rows, name, i) if not off else (np.array(rows) + np.array([0, 1, 1, 0, 0]) * (STEP[name][i] + far)).tolist(), 0., at), root=.018, fat=1.07, seed=more["seed"] + i)))
    return out


def leg_of(rows, name, i):
    """The rows of one of his legs, first his right one, where this figure has it: ahead by its step. And when he walks leaning, a little longer from front to back there, or it would be a thinner leg; the elbow of an arm that reaches out stays behind, and the thigh of a leg that pushes off is drawn back out of the groin."""
    q = np.array(rows, float); q[:, 1:3] += STEP[name][i]
    if not bodies.WALKS: return q.tolist()
    s, far = (-1, 1)[i], bodies.STRIDE[name][i]; mid = bodies.strides(np.c_[q[:, 1:3].mean(1), np.full(len(q), .15 * s), q[:, 0]]); half = (q[:, 2] - q[:, 1]) / 2 * np.sqrt(1 + np.minimum(np.gradient(mid[:, 0], mid[:, 2]), .6) ** 2)
    bend = lambda at, wide: np.exp(-((q[:, 0] - at) / wide) ** 2); return np.c_[mid[:, 2], mid[:, 0] - half - .36 * max(far, 0) * bend(.29, .11), mid[:, 0] + half + .35 * min(far, 0) * bend(.32, .11) * (name == "fore"), q[:, 3:]].tolist()


def masses(c, p):
    """The big forms: what decides the outline. Gives the body and, apart, the head."""
    if SIT: return OWN.masses(c, p)
    slim = 1 + .015 * smooth((.67 - c.x) / .22); head = cut(c.slim(load(c.x, c.y, c.z), slim), .62 * (c.x - .30) + .78 * (c.z - .765), .10)                    # out of the pictures (head.py), without its neck
    steps = paws(c); r, c = c.room(), c.trunk(); body = c.sweep(LINE if not bodies.WALKS else [(*q[:3], q[3] + np.interp(q[2], (-.35, -.10, .16, .36), (0, .030, .030, 0)), *q[4:]) for q in LINE])      # walking he draws his belly up a little, and his legs get longer under it; from here on it is his body in the room, z up from the floor (bodies.TILT); r: the room of his legs, the same but when he walks
    for s in (-1, 1):
        fore, hind = (.25 * bodies.WALKS * bodies.STRIDE[k][(s + 1) // 2] for k in ("fore", "hind"))      # both go a little with their leg
        body = union(body, c.blob((.090 + fore, s * .154, .500), (.118, .108, .180)), .07)      # the shoulder
        body = union(body, c.blob((-.548 + hind, s * .166, .470), (.166, .126, .205)), .045)      # the haunch, the heaviest thing on him after his belly
    if not bodies.WALKS: body = union(body, c.blob((.110, 0, .370), (.105, .085, .083)), .05)      # his breast hangs a little lower between the front legs than one sees from the side
    body = gaussian_filter(body, .018 / c.step)
    for line, deep, wide_ in (([(-.352, .640), (-.342, .550), (-.352, .460), (-.384, .370), (-.425, .300)], .0190, .034), ([(-.030, .580), (-.040, .490), (-.026, .400), (.010, .325)], .0080, .028)): body = furrow(c, body, line, deep, wide_)      # a soft valley in front of the haunch and one behind the upper arm: those two move, the belly does not
    for i, (k, kw) in enumerate(steps):                    # the front ones, then the hind ones, each time his right one first
        s, name = (-1, 1)[i % 2], "fore" if i < 2 else "hind"; leg = r.post(leg_of(FORE if i < 2 else HIND, name, i % 2), 0., s)
        if i > 1: leg = union(leg, r.blob(bodies.strides((STEP[name][i % 2] - .641, s * .157, .208)), (.031, .029, .050)), .045)
        if i > 1 and bodies.WALKS and s == bodies.OFF["side"]: at = lambda x, z: bodies.strides((STEP[name][0] + x, s * .160, z)); leg = union(leg, r.cone(at(-.545, .420), at(-.622, .190), .128, .058), .060)      # the calf of the leg that pushes off: from the haunch down to the hock in one line
        body = union(body, feet.under(leg, k, kw), .045 if i < 2 else .075)
    return body, head


# No face is the same on both sides, and that is where he comes from: his left (1) and his right (-1).
ODD = {1: dict(ear=1.03, turn=.02, lean=.14, high=-.009, lid=1.10, bag=1.0, tilt=0., hole=1.00, corner=-.0044), -1: dict(ear=.97, turn=-.09, lean=.02, high=-.002, lid=.80, bag=1.25, tilt=-.02, hole=.94, corner=-.0030)}
SLIT = (-.0390, .0382)                                                 # how far the eye is open to the back and to the front, from the middle of the ball


EDGE = PchipInterpolator([-1, -.76, -.50, -.25, 0, .25, .50, .75, 1], [-.0045, .0062, .0122, .0152, .0165, .0167, .0158, .0118, -.0030])      # the edge of the upper lid, from the outer corner to the inner one: a soft arch, as on his very first pictures: one sees a round dark eye and not a slit. It stays high nearly as far as the inner corner: from the front one sees only that half of the eye, and where the lid falls there, he is a bully with a slanting brow


def opening(a, s):
    """Between which heights the eye is open, a along it towards the nose. An almond, twice as long as high, with soft points: the upper lid lies over the top of the ball in a calm arch, the lower one hangs in a round bow. That is a big, gentle animal that has time. A flat slit under a heavy lid is a beast of prey, and an edge that falls towards the nose all the way is angry."""
    t = np.clip(np.where(a > 0, a / SLIT[1], -a / SLIT[0]), -1, 1); odd = ODD[s]; ends = EDGE(-1) + (EDGE(1) - EDGE(-1)) * (t + 1) / 2 + odd["tilt"] * a
    return EDGE(t) + odd["tilt"] * a + .0044 * (odd["lid"] - 1.1) * np.clip(1 - np.abs(t) ** 2.6, 0, 1) ** .8, ends - .0176 * np.where(t > 0, np.clip(1 - np.abs(t) ** 3, 0, 1) ** .66, np.clip(1 - t * t, 0, 1) ** .72) * (1 + .04 * t)


def beside(a, b, s):
    """How far a spot of that sheet lies outside of the open eye: above it, under it, or past one of the corners."""
    up, low = opening(a, s); return np.hypot(np.maximum(np.maximum(b - up, low - b), 0), np.maximum(np.maximum(a - SLIT[1], SLIT[0] - a), 0))


def shut_line(a, s):
    """Where the lids meet when the eye is shut: the upper one is heavy and hangs down to the lower one, so that the line sags."""
    up, low = opening(np.clip(a, *SLIT), s); return low + (up - low) * .36


def pinna(x, y, z, p, s):
    """The ear on one side, for every spot given: how far it is from the edge of the leaf, seen flat on (below zero inside), how high it lies above the clay in the bowl, how deep the bowl is there, and what lies behind it. The bowl falls from a thick round rim to one deep spot, low and in front: slowly from behind and from above, steeply at the front, and its bottom is round as a fingertip."""
    r, turn = p["ear"][3] * ODD[s]["ear"], p["ear"][4] + ODD[s]["turn"]; m = np.array((p["ear"][0], s * p["ear"][1], p["ear"][2] + ODD[s]["high"])); T = frame((turn, s * np.sqrt(max(.1, 1 - turn * turn)), -.10)); ahead = 1 if T[0][0] > 0 else -1
    a, b, o = (T[k][0] * (x - m[0]) + T[k][1] * (y - m[1]) + T[k][2] * (z - m[2]) for k in range(3)); a = a * ahead; u, v = (a + ODD[s]["lean"] * b) / r, b / r                                                  # its top leans back a little
    wide = PchipInterpolator([-1.3, -1.0, -.70, -.35, .15, 1.2], [.50, .64, .78, .90, .98, .98])(np.clip(v, -1.3, 1.2)) * (1 + .08 * smooth(.5 - 2 * u)); leaf = (np.sqrt((u / wide) ** 2 + (np.maximum(v, 0) / 1.02) ** 2 + (np.minimum(v, 0) / 1.24) ** 2) - 1) * r * .97
    base = -.022 + .024 * np.minimum(np.hypot(a, b) / r, 1.3) ** 2 + .010 * smooth((u + .1) / .8) * smooth((v + .2) / .6)      # the rim in front stands up and runs down into the fur like an arm
    away = np.hypot(a - .62 * r, .75 * (b + .26 * r)); k = np.minimum(away / (away + np.maximum(-leaf, 0) + 1e-6) / .92, 1); deep = .044 * (1 - k ** 3 * (k * (6 * k - 15) + 10)); floor = base + .0085 - deep; return leaf, o - floor, deep, np.minimum(base - .0085, floor - .013 - .018 * smooth(deep / .012)) - o, o, lambda u, v, w: m + T.T @ np.array([ahead * u, v, w])


def ears(c, p):
    """A small ear the way a thumb makes it: a leaf of clay, round above and narrow below, pressed into a deep bowl with a thick rim. Gives the leaf, the hollow in it, and how far a spot is from all of the ear, filled in: no fur grows there."""
    out = [None] * 3
    for s in (1, -1):
        leaf, over, deep, back, o, put = (np.asarray(k, np.float32) if isinstance(k, np.ndarray) else k for k in pinna(c.x, c.y, c.z, p, s))
        shell = cut(np.maximum(back, over - deep), -leaf, .012); shell = union(shell, c.cone(put(.008, -.012, -.050), put(-.004, -.052, -.026), .028, .024), .026)      # the leaf, and the root it stands on
        hollow = np.maximum(np.maximum(-over, leaf + .0035), o - .070); full = np.maximum(np.maximum(leaf - .002, back), o - .070)
        for k, f in enumerate((shell, hollow, full)): out[k] = f if out[k] is None else np.minimum(out[k], f)
    return out


def eared(p):
    """What the coat and the colours have to know of an ear, for every spot of the skin: whether it lies in the bowl or on its rim (1) or not (0), how far it is from the edge of the leaf, how deep in the bowl, up to 1, how high above the clay there, and where it is on the leaf, forwards and upwards. In front, below the arm of the rim, the coat comes right up to the hollow; behind and below the rim stays bare."""
    m = measures(); on, off, low, high, flat = np.zeros(len(p)), np.full(len(p), .2), np.zeros(len(p)), np.zeros(len(p)), np.full((len(p), 2), 9.)
    for s in (1, -1):
        i = np.flatnonzero((p[:, 1] * s > 0) & (np.linalg.norm(p - np.array(m["ear"][:3]) * (1, s, 1), axis=1) < .13)); leaf, over, deep, _, _, put = pinna(*p[i].T, m, s); q = (p[i] - put(0, 0, 0)) @ np.stack([put(1, 0, 0) - put(0, 0, 0), put(0, 1, 0) - put(0, 0, 0)], 1) / m["ear"][3]
        front = smooth((q[:, 0] - .10) / .40) * smooth((.52 - q[:, 1]) / .30); on[i] = smooth((.0050 - .0085 * front - leaf) / .0030) * smooth((.016 - np.abs(over)) / .006); off[i] = leaf; low[i] = np.clip(deep / .044, 0, 1) * (leaf < 0); high[i] = over; flat[i] = q
    return on, off, low, high, flat


def onto(c, f, spot, way, reach=.07):
    """From a spot inside straight outwards to the skin."""
    s = np.linspace(0, reach, 60); q = np.array(spot)[None] + s[:, None] * np.array(way)[None]; d = map_coordinates(f, ((q - LO) / c.step).T, order=1); k = np.argmax(d > 0)
    return np.array(spot) + np.array(way) * (reach if d[k] <= 0 else s[k])


def bend(pts, n=14):
    """A smooth line through a few points."""
    p = np.array(pts, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; q = np.linspace(0, t[-1], n)
    return np.stack([CubicSpline(t, p[:, k])(q) for k in range(p.shape[1])], 1)


def groove(c, f, line, thick, soft):
    """A soft crease along a line on the skin, fading out at both ends."""
    s = np.linspace(0, 1, len(line)); return cut(f, limb(c, line, list(thick * np.sin(np.pi * np.clip(s, .06, .94)) ** .7), .003), soft)


def furrow(c, f, pts, deep, wide):
    """A wide shallow valley down both his sides, along a line seen from the side, running out at both ends."""
    q = bend(pts, 40); x, z = np.broadcast_arrays(c.x[:, 0], c.z[0]); d = np.hypot(x[..., None] - q[:, 0], z[..., None] - q[:, 1]); k = d.argmin(-1); much = deep * np.exp(-(d.min(-1) / wide) ** 2) * np.sin(np.pi * np.clip(k / 39, .04, .96)) ** .7
    return f + (much[:, None] * smooth((np.abs(c.y) - .08) / .08)).astype(np.float32)


def skin(c, f, at, way, start, end):
    """Where a straight line from start to end (along one axis) meets the clay."""
    s = np.linspace(start, end, 160); q = np.repeat(np.array(at, float)[None], 160, 0); q[:, way] = s
    d = map_coordinates(f, ((q - LO) / c.step).T, order=1, mode="nearest"); k = np.argmax(d < 0)
    return s[k] if k == 0 else s[k - 1] + (s[k] - s[k - 1]) * d[k - 1] / (d[k - 1] - d[k])


def spots(c, face, p):
    """Where his face is: the middle of the eyeball on his left, the nostril, the end and the middle of the mouth, the ear. The right side is the mirror of it."""
    ny, nz = p["nostril"]; half, _, mid = p["mouth"]
    return dict(eye=np.array(p["eye"]), nostril=np.array([skin(c, face, (0, ny, nz), 0, .77, .4), ny, nz]), corner=np.array([skin(c, face, (0, half, mid), 0, .77, .4), half, mid]), middle=np.array([skin(c, face, (0, .020, mid + .026), 0, .77, .4), 0, mid]), ear=p["ear"][:3])


def mouth_line(y, p):
    """The line of the mouth: nearly level, a shallow arch in the middle where the two halves of the lip meet, and out at the corners a little higher, on his left more than on his right: he is pleased, and too lazy to show it."""
    half, _, mid = p["mouth"]; u = np.abs(y) / half; low = np.where(y > 0, ODD[1]["corner"], ODD[-1]["corner"])
    return mid + .0062 + .0064 * np.exp(-((y - .002) / .0190) ** 2) - low * smooth((u - .45) / .65) + .0007 * np.sin(y * 60 + 1)


TEMPLES = [(.740, 0), (.770, 0), (.800, .004), (.840, .012), (.870, .018), (.890, .021), (.915, .018), (.945, .009), (.975, .004), (1.010, .001), (1.040, 0), (1.070, 0)]      # how much is taken off beside his eyes, from height to height
AHEAD = [(.660, 0), (.690, 0), (.722, .006), (.750, .008), (.800, .008), (.840, .010), (.870, .011), (.895, .012), (.920, .009), (.945, .003), (.960, 0), (.990, 0)]      # and how far the middle of his nose and lip stands in front of the corners of the box
BRIDGE = [(.40, 0), (.44, .005), (.50, .009), (.56, .009), (.62, .010), (.67, .008), (.71, .003), (.74, 0)]      # how much fuller the bridge of his nose is than the seven pictures together say, from his forehead to the front: one smooth loaf without a hump, square at the front, as on his very first pictures. Bumps over the nostrils and a dent between them make a gorilla of him, a bridge that falls away to the front a bird
JAW = [(.44, 0), (.50, .014), (.55, .024), (.60, .020), (.64, .010), (.70, .004)]      # and how much lighter his jaw is underneath
# Where thumbs pushed the head into shape: from where, which way, how flat, how deep. No two are a pair.
THUMBS = (((.660, .045, .775), (.85, .50, -.05), .11, .0020), ((.660, -.050, .760), (.90, -.40, -.15), .12, .0024),      # the two halves of the lip
          ((.545, .050, .80), (.25, .96, -.08), .15, .0032), ((.530, -.050, .79), (.22, -.97, -.10), .16, .0036), ((.400, .050, .74), (-.05, .90, -.42), .16, .0036), ((.430, -.050, .73), (.02, -.92, -.38), .14, .0040),       # in front of the big muscle of the cheek, and under it
          ((.388, .050, .95), (-.10, .86, .50), .11, .0034), ((.380, -.050, .955), (-.06, -.82, .56), .13, .0030), ((.470, .015, .95), (.20, .10, .97), .16, .0028), ((.420, -.040, .95), (.05, -.35, .93), .14, .0030))      # the temples, the forehead


def pressed(c, f, p):
    """Clay is pushed, not blended: the big flats a thumb leaves, and between them the small ones that nobody put there on purpose."""
    for spot, way, r, deep in THUMBS: f = press(c, f, spot, way, r, deep)
    g = np.random.default_rng(23); eye, (ny, nz) = p["eye"], p["nostril"]
    for _ in range(26):
        x, t = g.uniform(.36, .70), g.uniform(-1.9, 1.9); way = np.array((max(0, (x - .60) * 6), np.sin(t), np.cos(t))); s = 1 if t > 0 else -1; q = onto(c, f, (x, .02 * s, .85), way / np.linalg.norm(way), .22)
        if np.linalg.norm(q - eye * (1, s, 1)) > .075 and np.linalg.norm(q[1:] - (s * ny, nz)) > .030 and abs(q[2] - p["mouth"][2]) > .030: f = press(c, f, (x, .02 * s, .85), way, g.uniform(.06, .11), g.uniform(.0010, .0020))
    return f


def bulk(c, p):
    """The head without a face, joined to the body: skull, bridge, muzzle, the two lobes of the lip and the chin."""
    body, head = masses(c, p); at = spots(c, head, p); lx = at["middle"][0]; mid = p["mouth"][2]; ay = np.abs(c.y); head = head + .005 * smooth((.68 - c.x) / .24); LIES = bodies.NAME == "lying"; head = head if LIES else union(body, head, .10 if SIT else .15)      # lying, his shoulder is beside his cheek and his neck comes from the side: there the body is joined on last, or what makes his face narrow would cut into it
    soft = lambda q, r: r * np.logaddexp(0, q / r); slab = .0975 + .50 * soft(.640 - c.x, .030) - .30 * soft(c.z - .925, .030) - .10 * soft(.800 - c.z, .025) - ay; head = cut(head, slab, .065)      # a long box in front, its sides nearly level with each other; the cheeks only begin behind the mouth and are widest far back, at the jaw
    head = cut(head, c.blob((lx + .034, 0, mid - .030), (.052, .105, .034)), .026)                                                     # under the nose it goes back, to make room for the lip
    for s in (1, -1): head = union(head, c.block((lx - .0450, s * .0400, mid + .085), (.0640, .0480 + .001 * s, .1040), .26, 3.0), .026)      # the front of the box in two halves, one plane from the nose down to the mouth: flat, square at the corners, leaning back a little; his left half a little larger
    for s in (1, -1): head = union(head, c.blob((.395, s * .082, .768), (.140, .096, .088)), .085)      # the jowls: he is widest low down and far back, and runs into a neck just as wide
    head = head + (PchipInterpolator(*zip(*TEMPLES))(np.clip(c.z, TEMPLES[0][0], TEMPLES[-1][0])) * smooth((c.x - .16) / .12) * smooth((.54 - c.x) / .16) * smooth((ay - .055) / .065)).astype(np.float32)      # and from the ear over the outer corner of the eye to the cheek he is one straight slope: his eyes stand on his outline, seen from the front
    head = pressed(c, head, p); up = lambda rows: PchipInterpolator(*zip(*rows))(np.clip(c.x, rows[0][0], rows[-1][0])).astype(np.float32); head = head - up(BRIDGE) * smooth((c.z - .875) / .050) * smooth((.100 - ay) / .075) + up(JAW) * smooth((.745 - c.z) / .090) * smooth((c.z - .56) / .05)
    head = head - (PchipInterpolator(*zip(*AHEAD), extrapolate=False)(np.clip(c.z, AHEAD[0][0], AHEAD[-1][0])) * smooth((.092 - ay) / .080) * smooth((c.x - .63) / .06)).astype(np.float32)
    # the lip is a flat box: it turns under in a short round edge, down to the line of the mouth, and one fine straight cleft goes down the middle of it from right under the nostrils
    ay = np.abs(c.y - .0012 - .0008 * np.sin(70 * c.z)); down = np.maximum(smooth((.862 - c.z) / .060), 1e-6); head = head + smooth((c.x - .60) / .05) * down * (.0072 * np.exp(-(ay / .0125) ** 2) + .0034 * np.clip(1 - ay / .0050, 0, 1))
    u = np.abs(c.y) / p["mouth"][0]; roll = cut(head, .75 * (np.maximum(c.z - mouth_line(c.y, p), -.010) - head - .0072), .013); rest = np.maximum(smooth((u - .68) / .46), smooth((.625 - c.x) / .07)); head = roll * (1 - rest) + head * rest
    head = union(head, c.blob((lx - .1600, 0, mid - .0100), (.0900, .0560, .0380)), .030)      # under the jaw it goes on as low as the chin, so that nothing hangs there on its own
    c.chin = lx - .0770; head = union(head, c.block((c.chin, 0, mid - .0120), (.0680, .0640, .0350), .22, 2.10), .014 + .018 * smooth((u - .90) / .50)); return union(head, body, .10) if LIES else head      # the lower lip and the chin: one soft cushion, set back under the box; it slants, so that it is lowest where it runs into the jaw


def lift(x, y, z, fit):
    """How far the clay goes out or in at a spot, so that the head has his outline in all seven pictures (likeness/outline.py)."""
    out = 0.
    for kind in ("", "fine_"):                                          # the large steps, and then the fine ones (likeness/refine.py)
        if kind + "at" not in fit: continue
        q = 2 * float(fit[kind + "wide"]) ** 2
        for (a, b, h), w in zip(fit[kind + "at"], fit[kind + "by"]): out = out + w * np.exp(-((x - a) ** 2 + (z - h) ** 2) / q) * (np.exp(-(y - b) ** 2 / q) + np.exp(-(y + b) ** 2 / q))
    return out if SIT else out * smooth((.886 * x + .464 * z - .61) / .10)      # not on his neck: that has a line of its own


def hall(x, y, z, front, mid):
    """The room behind his lips, about how far a spot lies outside of it: wide in the cheeks, high under the palate, and it runs back into a throat. Shut, teeth and tongue have to fit in here."""
    u, v = x - front, np.abs(y); top = mid + .0560 - .030 * smooth((u + .125) / .060) - 7.0 * v * v; low = mid - .0370 + 2.4 * v * v + .012 * smooth((-.190 - u) / .050)
    m, h = (top + low) / 2, np.maximum((top - low) / 2, .006); a = np.where(u > -.140, (u + .140) / .087, (u + .140) / .115)
    big = ((np.abs(a) ** 3.4 + (v / (.0665 - .010 * smooth((-.150 - u) / .080))) ** 3.4 + np.abs((z - m) / h) ** 2.8) ** (1 / 3.0) - 1) * .038
    k = np.clip((u + .200) / -.110, 0, 1); pipe = np.sqrt((y / 1.25) ** 2 + (z - mid - .012 + .020 * k) ** 2 + np.maximum(np.maximum(u + .200, -.310 - u), 0) ** 2) - (.030 - .008 * k); return union(big, pipe, .030)


TEETH = dict(up=((.0160, .0000), (-.0157, .0012)), low=((.0262, -.0030), (-.0006, .0000), (-.0268, -.0018)))      # where each one stands, y and a little up or down: two above and three below, none like the other


def gums(c, front, mid):
    """Swollen clay round the roots of the teeth, above and below; and where the palate begins, the soft folds that close behind them."""
    f = None
    for y, dz in TEETH["up"]: g = c.blob((front - .073, y, mid + .0350 + dz), (.0200, .0175, .0170)); f = g if f is None else union(f, g, .010)
    for k, (y, dz) in enumerate(TEETH["low"]): g = c.blob((front - .104 - 4. * y * y, y, mid - .0330 + dz), (.0170, .0150, .0125)); f = union(f, g, .008)
    return f


# Round his left eye, seen straight on, from the middle of the ball: towards the nose, and up. The right one is the mirror of it, only flatter and a little lower.
RING = [(-.0630, .0090), (-.0560, .0290), (-.0360, .0450), (-.0070, .0505), (.0210, .0460), (.0420, .0330), (.0540, .0130), (.0560, -.0060), (.0490, -.0270), (.0290, -.0440), (.0000, -.0510), (-.0270, -.0480), (-.0490, -.0350), (-.0610, -.0140)]      # where lid and bag end: over the lid the crisp fold, from behind the outer corner to in front of the inner one, and under the eye the end of the bag
CRISP = [(0, .30), (.04, .60), (.10, .85), (.20, .95), (.29, .90), (.35, .55), (.39, .15), (.42, 0), (.95, 0), (1, .30)]      # and how crisp its edge is from spot to spot, 0 to 1 once round. One fine line in an arch over the lid, strongest over the middle, that runs out at both ends; under the eye there is none, the clay goes over into the cheek. A line all round is a pair of goggles
CREASES = [([(-.0240, -.0390), (-.0080, -.0432), (.0100, -.0432), (.0260, -.0385)], .0002, .0036)]      # one shallow fold where the lower lid goes over into the cheek: along where, how deep, how wide


def around(a, b, s):
    """How far a spot on that sheet lies outside the ring (inside it is less than zero), and where on the ring, 0 to 1, from behind the outer corner on over the lid."""
    q = np.array(RING + RING[:1]) * (1, 1 if s > 0 else .95) - (0, 0 if s > 0 else .0010); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; u = np.linspace(0, t[-1], 481)[:-1]; q = CubicSpline(t, q, bc_type="periodic")(u)
    far, i = cKDTree(q).query(np.stack([a.ravel(), b.ravel()], 1)); return np.where(measure.points_in_poly(np.stack([a.ravel(), b.ravel()], 1), q), -far, far).reshape(a.shape), i.reshape(a.shape) / 480., q


def nicks(s):
    """Short fine strokes round his eye that run from the coat over the edge of the lid onto its upper half, and die out there: without them the lid is a clean ball in a rough coat. Behind the eye they lie level, over it they tip forward, in front they run down beside the fold. Spots on the flat sheet, how deep, how wide."""
    r = np.random.default_rng(31 + s); q = around(np.zeros((1, 1)), np.zeros((1, 1)), s)[2]; k = 30; t = r.uniform(-.06, .47, k); t = t[(t < .31) | (r.random(k) < .35)]; k = len(t); far = np.where(t < .30, .012 - .014 * r.random(k) ** 1.5, .001 + .012 * r.random(k)); i = np.round(t * 480).astype(int) % 480; out = q[i] / np.linalg.norm(q[i], axis=1)[:, None]
    turn = np.radians(np.interp(t, [-.06, .05, .20, .34, .47], [14, 6, -8, -44, -66]) + r.normal(0, 11, k)); long = r.uniform(.005, .016, k); deep = r.uniform(.0003, .0011, k) * np.interp(far, [-.020, -.004], [.45, 1]); wide = r.uniform(.0007, .0012, k); u = np.linspace(-.5, .5, 14); bow = r.normal(0, .10, k)
    line = (q[i] + out * far[:, None])[:, None] + (long[:, None] * u)[..., None] * np.stack([np.cos(turn), np.sin(turn)], 1)[:, None] + ((bow * long)[:, None] * (u * u - .1))[..., None] * np.stack([-np.sin(turn), np.cos(turn)], 1)[:, None]
    return line.reshape(-1, 2), (deep[:, None] * np.clip(1 - (2 * np.abs(u - .06)) ** 2.5, 0, 1)).ravel(), np.repeat(wide, 14)


def nicked(a, b, s):
    """How deep such a stroke goes in at a spot of the sheet, with the little clay it pushes up beside itself."""
    line, deep, wide = nicks(s); far, i = cKDTree(line).query(np.stack([a, b], 1)); far = far / wide[i]; return deep[i] * (np.clip(1 - far * far / 1.4, 0, 1) - .22 * np.exp(-((far - 1.9) / .6) ** 2))


def tooled_eye(p, d, now=None):
    """When his coat is on, a tool goes round his eyes once more, over whatever strokes ran into them: the front of the fold over the lid, the two folds in the bag, a line that runs out of both corners, and the short strokes on the lid. How deep, for every spot of the skin (above zero: into the clay). now: where these spots are after the coat; the clay over the ball is thin, and no stroke may go through it."""
    from helpers import noise
    deep = np.zeros(len(p)); awake = .35 if ASLEEP else 1.
    for s in (1, -1):
        T = d["turn"][0 if s > 0 else 1]; u = (p - np.array(d["spots"][0]) * (1, s, 1)) @ T.T; u[:, 0] *= 1 if T[0][0] > 0 else -1; i = np.flatnonzero((np.hypot(u[:, 0], u[:, 1]) < .075) & (u[:, 2] > 0) & (u[:, 2] < .09)); a, b = u[i, 0], u[i, 1]
        out, t, _ = around(a, b, s); wob = noise(p[i], .030, 181 + s, 2); out = out + .0012 * wob; much = awake * np.interp(t, *zip(*CRISP)) * (1 + .18 * noise(p[i], .030, 183 + s, 2)); deep[i] += much * .0046 * np.clip(1 - np.abs(out) / .0025, 0, 1) - .0005 * much * np.exp(-((out - .0050) / .0024) ** 2)      # a valley, and beside it the clay it pushed up
        for x0, x1, x2, fall in ((SLIT[0] - .0005, SLIT[0] - .006, SLIT[0] - .016, .0045), (SLIT[1] + .0005, SLIT[1] + .006, SLIT[1] + .012, .0045)): x = np.linspace(0, 1, 60); g = x0 + (x2 - x0) * x; far, j = cKDTree(np.stack([g, opening(np.array([np.clip(x1, *SLIT)]), s)[0] - fall * np.maximum(x - .2, 0) ** 1.3], 1)).query(np.stack([a, b], 1)); deep[i] += .0017 * (1 - (j / 59.) ** 2) * np.clip(1 - far / .0020, 0, 1)      # at both corners the line between the lids runs on a little
        for pts, h, wide in CREASES: far, j = cKDTree(bend(np.array(pts) * (1, 1 if s > 0 else .97), 160)).query(np.stack([a, b], 1)); deep[i] += .8 * h * ODD[s]["bag"] * (1 + .4 * wob) * np.clip(1 - far / (1.15 * wide), 0, 1) * np.sin(np.pi * np.clip(j / 159., .03, .97)) ** .8
        if "home" in d: continue                                         # the one that yawns has eyes of his own
        deep[i] += nicked(a, b, s)
        if now is not None: far = np.linalg.norm(now[i] - np.array(d["spots"][0]) * (1, s, 1), axis=1) - d["ball"]; deep[i] = np.minimum(deep[i], far - .0030) * smooth((beside(a, b, s) - .001) / .003) + deep[i] * (1 - smooth((beside(a, b, s) - .001) / .003))
    return deep


def lidded(c, face, s, EYE):
    """One eye, the way a hand builds it: the ball, a thick lid of clay laid over it with a heavy edge, the clay of the brow pushed down over that lid, so that a crisp fold stays between them, and under the eye a thin round roll, and below that nothing but cheek. What lies where is drawn on a flat sheet, as one sees him straight from the side, and laid over the ball."""
    e = np.array(EYE["at"]) * (1, s, 1); T = EYE["turn"][s]; r = EYE["ball"]; ahead = 1 if T[0][0] > 0 else -1; odd = ODD[s]; put = lambda u, v, w: e + T.T @ np.array([ahead * u, v, w]); ease = lambda lo, hi, q: smooth((q - lo) / (hi - lo)); bump = lambda q, w: np.exp(-(q / w) ** 2)
    i = [np.clip(np.round((e[k] + np.array((-.120, .120)) - LO[k]) / c.step).astype(int), 0, c.shape[k]) for k in range(3)]; box = tuple(slice(*q) for q in i); near = copy(c); near.x, near.y, near.z = c.x[box[0]], c.y[:, box[1]], c.z[:, :, box[2]]; skin_ = face[box]
    a, b, o = np.einsum("ij,jabc->iabc", T.astype(np.float32), np.stack(np.broadcast_arrays(near.x - e[0], near.y - e[1], near.z - e[2]))); a = a * ahead; far = np.sqrt(a * a + b * b + o * o); over, under = opening(a, s); half = (over + under) / 2; ends = ease(.068, .044, np.abs(a))
    # two lids: the upper one is thicker towards its edge and hangs over the lower one, which is a thin roll; under that the bag, as full as the cheek
    sheet = np.arange(-.110, .1101, .0006); A, B = np.meshgrid(sheet, sheet, indexing="ij"); on = lambda g: map_coordinates(g.astype(np.float32), np.stack([(a + .110) / .0006, (b + .110) / .0006]), order=1, mode="nearest"); g = np.random.default_rng(17 + s); cloud = lambda size: (lambda q: q / q.std())(gaussian_filter(g.standard_normal(A.shape), size / .0006))
    thumb = on(.0006 * cloud(.011) + .00028 * cloud(.0045))             # nobody presses a lid as even as an egg
    upper = union(far - (r + .0036 + .0026 * ends * bump(np.maximum(b - over, 0), .010) + .0040 * np.exp(-((a + .002) / .034) ** 2 - ((b - .032) / .016) ** 2)), near.blob(put(-.001, .004, -.003), (.0700, .0640, .0520), T), .014) + thumb
    q_ = np.linspace(-.92, .92, 9); q_ = np.where(q_ > 0, q_ * SLIT[1], -q_ * SLIT[0]); low_ = opening(q_, s)[1] - .0046; roll = bend(list(zip(q_, low_, np.sqrt(np.maximum((r + .0008) ** 2 - q_ ** 2 - low_ ** 2, 1e-6)), np.interp(np.abs(q_), [0, .020, .037], [.0024, .0022, .0014]))), 26); sausage = limb(near, [put(*q[:3]) for q in roll], list(roll[:, 3] * (.90 + .10 * odd["bag"])), .003)
    lower = union(union(far - (r + .0022), near.blob(put(-.001, -.004, -.004), (.0760, .0720, .0515), T), .012), sausage, .006) + thumb
    lower = union(lower, near.blob(put(-.001, -.0350, .0000), (.0680, .0420, .0400), T), .020); lower = union(lower, near.blob(put(.0440, -.0080, .0110), (.0240, .0230, .0225), T), .014)      # and a little clay in the inner corner, or the ring would close there like a pair of goggles
    lids = np.maximum(union(cut(upper, b - half, .003), cut(lower, half - b, .003), .0015), -.012 - o)
    # the ring: how crisp the fold is and how high the brow stands over it, from spot to spot
    out, t, q = around(A, B, s); out = out + .0008 * cloud(.014)
    along = np.arange(480) / 480.; w = lambda *k: np.interp(along, *zip(*k)); soft = lambda g, k=9: gaussian_filter(g, k, mode="wrap")
    crisp = soft(w(*CRISP)); ledge = soft(w((0, 0), (.10, .0002), (.22, .0006), (.32, .0008), (.40, .0004), (.52, 0), (.60, -.0004), (.75, -.0012), (.90, -.0004), (1, 0)))
    line = np.linspace(-.02, .10, 240); p = put(0, 0, 0) + (q[:, :1] * ahead)[..., None] * T[0] + q[:, 1:][..., None] * T[1] + line[None, :, None] * T[2]; val = lambda g, lo: map_coordinates(g, ((p - lo) / c.step).transpose(2, 0, 1), order=1, mode="nearest"); last = lambda d: np.where((d < 0).any(1), line[len(line) - 1 - np.argmax(d[:, ::-1] < 0, 1)], np.nan)
    was, lid_ = last(val(face, LO)), last(val(lids, LO + np.array([k[0] for k in i]) * c.step)); lid_ = np.where(np.isfinite(lid_), lid_, was); lift_ = soft(np.clip(lid_ + ledge - was, soft(w((0, -.007), (.08, -.012), (.40, -.012), (.50, -.005), (.58, -.0035), (.90, -.0035), (1, -.007))), soft(w((0, .018), (.10, .024), (.38, .024), (.48, .014), (.60, .006), (.86, .006), (.96, .013), (1, .018)))), 12)
    k_ = np.minimum((t * 480).astype(int), 479); d = on(out); brow = skin_ - .85 * on(lift_[k_]) * (1 - ease(.002, .052, d)) + .030 * ease(.0005, -.012, d + .0150 * on(soft(w((0, 0), (.46, 0), (.56, 1), (.88, 1), (.97, 0), (1, 0)), 14)[k_]))      # the head's own clay: brought to the height of the lid round the ring, and inside of it nothing is left of it
    f = union(brow, lids, on(.0040 + .026 * (1 - crisp[k_])))
    shut_ = np.maximum(b - over, under - b); rub = on((1 - crisp[k_]) * soft(w((0, 1), (.52, 1), (.60, .25), (.86, .25), (.93, 1), (1, 1)))[k_] * np.clip(1.5 * bump(out + .002, .017), 0, 1)) * ease(.002, .012, shut_); f = f + (gaussian_filter(f, .0085 / c.step) - f) * rub.astype(np.float32)      # two round pieces side by side leave a valley between them: a thumb rubbed it shut, everywhere but in front
    f = f + (.0020 * on(crisp[k_] * bump(out + .0004, .0030))).astype(np.float32)      # a round tool went along the front of the fold
    for pts, deep, wide in CREASES: g = bend(np.array(pts) * (1, 1), 200); far_, j = cKDTree(g).query(np.stack([A.ravel(), B.ravel()], 1)); f = f + on((deep * odd["bag"] * bump(far_, wide) * np.sin(np.pi * np.clip(j / 199., .02, .98)) ** .7).reshape(A.shape))
    calm_ = np.exp(-((a - .0510) ** 2 + (b - .0040) ** 2) / .0110 ** 2) * ease(.001, .008, np.maximum(np.maximum(b - over, under - b), a - SLIT[1])); f = f + (gaussian_filter(f, .0070 / c.step) - f) * calm_.astype(np.float32)      # in front of the inner corner no pit and no fork
    almond = np.maximum(b - over, under - b) + .0060 * ease(.0, .016, np.maximum(a - SLIT[1], SLIT[0] - a)); f = cut(f, np.maximum(np.maximum(almond, r * .20 - o), far - .080), .0040 + .0040 * smooth((b - half) / .002))      # and the slit, which runs out into a line at both corners
    face = face.copy(); face[box] = f; return face


def build(step, p=None):
    c = Clay(step); p = p or measures(); half, _, mid = p["mouth"]; ay = np.abs(c.y); u = ay / half; line = mouth_line(c.y, p).astype(np.float32); head = bulk(c, p)
    if FIT.exists(): head = head - lift(c.x, c.y, c.z, np.load(FIT)).astype(np.float32)
    at = spots(c, head, p); EYE = eyes(at); lx = at["middle"][0]
    shut = np.clip((u - .88) / .42, 0, 1); shut = shut * shut * (3 - 2 * shut)
    gap = .0058 * np.clip(1 - (u / 1.08) ** 3, 0, 1)                                    # the dark line between the lips: as wide as a thumbnail in the middle, and it runs out to the corners
    lip = cut(head, np.maximum(c.z - line, .50 - c.x), .0060); chin = cut(np.maximum(head, c.block((c.chin, 0, mid - .0120), (.0695, .0740, .0375), .22, 2.10) - .03 * smooth((.62 - c.x) / .04)), np.maximum(line - .0003 - gap - c.z, .50 - c.x), .0090)
    back = np.clip((.625 - c.x) / .07, 0, 1); one = np.maximum(shut, back * back * (3 - 2 * back)).astype(np.float32); face = union(lip, chin, .0010 + .020 * np.clip((u - .92) / .40, 0, 1)) * (1 - one) + head * one                    # the lower lip closes against the upper one; past the corners the cheek runs through
    # behind them a real mouth, so that he can yawn and chew: a room with a palate, cheeks and a floor, and the gums the teeth grow out of
    room = cut(np.maximum(hall(c.x, c.y, c.z, lx, mid), head + .013 + .011 * smooth((c.z - mid + .036) / .022) * smooth((c.x - lx + .115) / .040)), gums(c, lx, mid), .006)
    slit = np.maximum(np.abs(c.z - line + gap / 2) - .0046 * np.clip(1 - (u / 1.10) ** 4, 0, 1) ** .6 * (1 - .08 * np.exp(-(c.y / .020) ** 2)) + .0026 + .012 * np.clip(u - 1.02, 0, 1), lx - .102 - c.x); face = cut(face, slit, .0060); face = np.maximum(face, -room)
    hit = lambda y, z: (skin(c, face, (0, y, z), 0, .78, .4), y, z)
    for s in (1, -1):
        odd = ODD[s]
        # the nostril sits in the soft corner between the front and the side: a wide soft funnel, slanted, its back end higher, and in it a small slanted hole. No ring round it, no fold and no edge: the clay slopes into it over .012 from all sides, longest from behind and above, and only the lip under it catches the light
        n = at["nostril"]; y, z = n[1], n[2]; at_ = lambda v, w: hit(s * v, w); big = odd["hole"]; T = frame((.62, s * .78, .06)); m = np.array(at_(y, z)); ahead = 1 if T[0][0] > 0 else -1; put = lambda u, v, w: m + T.T @ np.array([ahead * u, v, w])
        q = -.46 * ahead; tilt = np.array([np.cos(q) * T[0] + np.sin(q) * T[1], np.cos(q) * T[1] - np.sin(q) * T[0], T[2]])
        face = cut(face, c.blob(put(-.0040, .0030, .0105), (.0290, .0195, .0140), tilt), .026)
        face = cut(face, c.blob(put(-.0005, .0005, -.007), (.0150 * big, .0095 * big, .0270), tilt), .0150)
    for s in (1, -1): face = lidded(c, face, s, EYE)
    for at_, way, r, deep in () if SIT else (((.165, .5, .15), (0, 1, 0), .034, .0050), ((.140, -.5, .19), (0, -1, 0), .032, .0045), ((-.600, .5, .15), (0, 1, 0), .034, .0050)):
        q = bodies.sets(at_); w = -np.array(way) / np.linalg.norm(way); steps_ = q + w * np.linspace(0, .5, 500)[:, None]; hit_ = map_coordinates(face, ((steps_ - LO) / c.step).T, order=1, cval=1) < 0
        if hit_.any(): q = steps_[np.argmax(hit_)]; face = cut(face, c.blob(tuple(q - w * (.8 * r - deep)), (r, r, r * .8), frame(w, (1, 0, .2))), .012)      # where a thumb rested
    leaf, hollow, full = ears(c, p); body = cut(union(face, leaf, .022), hollow, .0060)
    for s in (1, -1): body = c.blunt(body, np.array(p["ear"][:3]) * (1, s, 1) + (.006, 0, -.024), .062, .0040)      # a thumb went round in it
    alone = cut(face, full, .002)
    if hasattr(OWN, "after"): body = OWN.after(c, body)                  # what reaches out in front of his face: the lines that make his muzzle narrow would cut it off
    if hasattr(c, "rest"): alone = union(alone, c.rest, .008)             # a shoulder beside his ear is not a part of the ear
    rump, tip = LINE[0][:2]; body = body if SIT else cut(body, c.trunk().cone((rump - .004, 0, tip + .020), (rump + .010, 0, tip - .040), .005, .008), .030)      # the small notch where other animals have a tail
    body = np.maximum(body, .0005 - height(c.x, c.y, c.z))                              # flat soles
    return c, gaussian_filter(body, .7), at, alone


def eyes(at):
    """The eyeball, and which way each eye looks out of the head."""
    return dict(at=tuple(at["eye"]), ball=.0495, turn={s: frame((.46, s * 1., .08)) for s in (1, -1)})


def soften(v, t, spot, reach=.055, times=400):
    """The notch ends in a pinched point; here the clay round it is stroked smooth, and nothing else moves."""
    from scipy.sparse import coo_matrix
    near = np.linalg.norm(v - spot, axis=1) < reach * 1.3; own = np.flatnonzero(near); at = np.full(len(v), -1); at[own] = np.arange(len(own)); q = at[t[near[t].all(1)]]
    a, b = np.r_[q[:, 0], q[:, 1], q[:, 2]], np.r_[q[:, 1], q[:, 2], q[:, 0]]; m = coo_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), (len(own),) * 2).tocsr(); m.data[:] = 1; count = np.maximum(np.asarray(m.sum(1)), 1)
    p = v[own].astype(np.float64); w = np.clip((reach - np.linalg.norm(p - spot, axis=1)) / (.6 * reach), 0, 1)[:, None]; w = w * w * (3 - 2 * w)
    for _ in range(times): p = p + .5 * w * (m @ p / count - p)
    v = v.copy(); v[own] = p; return v


def lived_in(v):
    """Nobody is built with a ruler: a slow, small bend in everything, different on each side. The soles stay on the ground."""
    from scipy.ndimage import gaussian_filter as soft
    r = np.random.default_rng(11); out = v.copy(); low = np.clip((height(*v.T) - .03) / .15, 0, 1); low = low * OWN.loose(v) if hasattr(OWN, "loose") else low; head = np.clip((v[:, 0] - .15) / .15, 0, 1)
    for size, amp in ((.42, .0085), (.17, .0034)):
        for k in range(3): g = soft(r.standard_normal((24, 24, 24)), 1.1, mode="wrap"); g /= g.std(); out[:, k] += amp * (1 - .60 * head) * low * map_coordinates(g, (v / size + 5).T, order=3, mode="grid-wrap")
    out[:, 1] += .010 * low * (v[:, 2] - .3) * head; return out      # and he holds his head a hair to one side


import feet
if SIT: OWN = bodies.own()                                              # last, because it takes its tools from here


def main():
    step = float(sys.argv[1]) if len(sys.argv) > 1 else .004
    c, f, at, alone = build(step); e = eyes(at); p = measures()
    v, t, n, _ = measure.marching_cubes(f, 0, spacing=(step,) * 3)
    v += LO; v = (v if SIT else soften(v, t, bodies.sets((LINE[0][0], 0, LINE[0][1] - .03)))).astype(np.float32); proud = np.where((np.abs(v[:, 0] - p["ear"][0]) < .13) & (v[:, 2] > p["ear"][2] - .12), map_coordinates(alone, ((v - LO) / step).T, order=1), -.05)      # how far an ear stands out of the head
    balls = lived_in(np.array([np.array(e["at"]) * (1, q, 1) for q in (1, -1)])); even = v.copy(); v = lived_in(v.astype(np.float64)).astype(np.float32)
    OUT.mkdir(parents=True, exist_ok=True); np.savez(OUT / ("field-head.npz" if HEAD else "field.npz"), f=f.astype(np.float32), lo=LO, step=step)      # fur.py lays the strokes on these
    np.savez(OUT / ("form-head.npz" if HEAD else "form.npz"), v=v.astype(np.float32), t=t.astype(np.int32), even=even, lo=LO, n=n.astype(np.float32), step=step, eye=np.array(e["at"]), eyes=balls, turn=np.array([e["turn"][1], e["turn"][-1]]), mouth=np.array([p["mouth"][0], p["mouth"][2], at["middle"][0]]), ball=e["ball"], ear=p["ear"], proud=proud.astype(np.float32), spots=np.array([at[k] for k in ("eye", "nostril", "corner", "middle")]))
    print("points", len(v), "faces", len(t), "from", v.min(0).round(3), "to", v.max(0).round(3))


if __name__ == "__main__":
    main()
