"""Gravy the capybara, the form under the fur: every part is a rule for "how far is this point from the clay", measured off his character sheet, blended the way clay is.

    ../../tools/venv/bin/python form.py .003            the whole of him
    ../../tools/venv/bin/python form.py .0015 --head    his head once more, finer

x runs to the nose, y to his left, z up; he is 1.4 long. px() turns a spot on the side view of the sheet (cut out 1500 wide) into x and z.
Writes models/gravy/raw/form.npz: the skin, and for every point how much fur grows there.
"""
import json
import sys
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from skimage import measure
from head import load

OUT = Path(__file__).resolve().parents[2] / "models" / "gravy" / "raw"
LO, HI = np.array([-.81, -.36, -.03]), np.array([.76, .36, 1.14])
HEAD = "--head" in sys.argv                                            # only the head, for a quick look at the face
if HEAD: LO, HI = np.array([.10, -.27, .56]), np.array([.76, .27, 1.12])
FOOT = "--foot" in sys.argv                                            # or only his right front foot
if FOOT: LO, HI = np.array([-.10, -.30, -.02]), np.array([.32, .04, .36])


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


def frame(out, up=(0, 0, 1)):
    """Rows: along, up, out."""
    out = np.array(out, float); out /= np.linalg.norm(out); a = np.cross(up, out); a /= np.linalg.norm(a)
    return np.stack([a, np.cross(out, a), out])


# ---- his measurements, off the character sheet. shape.json holds what a fit against the drawings corrected ----
_t = np.array([(72, 440, 605, .115), (100, 382, 672, .172), (165, 302, 745, .225), (270, 226, 800, .264), (410, 196, 826, .283), (560, 203, 840, .288), (700, 226, 843, .280), (820, 240, 838, .266), (920, 262, 822, .243), (1000, 330, 800, .216), (1050, 400, 768, .184), (1088, 480, 715, .140)], float)
P0 = dict(
    torso_x=np.array([px(62, 0)[0], px(1112, 0)[0]]), torso_top=px(_t[:, 0], _t[:, 1])[1], torso_low=px(_t[:, 0], _t[:, 2])[1], torso_wide=_t[:, 3].copy(),
    neck=np.array([.05, .675, .225, .18, .758, .200, .325, .838, .185]), throat=np.array([.235, .61, .150, .34, .745, .120]),
    shoulder=np.array([.085, .510, .165, 1.]), thigh=np.array([-.488, .49, .172, 1.]),
    front_x=np.array([.035, .035]), front_leg=np.array([.122, .150, .092, .058, .050]),       # his right and left; how far out the foot, the elbow; thick at the top, the knee, the ankle
    hind_x=np.array([-.562, -.562]), hind_leg=np.array([.170, .172, .112, .058, .048]),
    foot=np.array([.092, .098, 1., .68, .87]),                                  # length of the front toes, the hind toes, how wide the feet are; how far the outer toes turn out and how long they are
    ear=np.array([.225, .142, 1.044, .060, .50]),                     # x, y, z, size, how far it opens to the front
    eye=np.array([.459, .099, .937]), nostril=np.array([.056, .853]), mouth=np.array([.062, 0, .714]))   # the middle of the eyeball; y and z; half the width of the mouth, and its height
SHAPE, FIT = [Path(__file__).resolve().parent / q for q in ("shape.json", "outline.npz")]
# Set by eye after the fit. The pictures do not quite agree with each other, and what counts in the end is the right look of the face.
BY_HAND = dict(ear={0: .299, 1: .147, 2: .9945, 3: .0480, 4: .62}, eye={0: .463, 1: .0875, 2: .9420}, nostril={0: .0565, 1: .870}, mouth={0: .0710, 1: 0, 2: .7125}, throat={0: .276, 1: .570, 2: .190, 3: .372, 4: .690, 5: .112},
               # the body: the pictures only show outlines, so its roundness is set by hand. The rump closes like an egg, the belly and the back run in one line
               torso_top=dict(enumerate((.672, .738, .812, .864, .886, .880, .864, .842, .812, .752, .684, .602))), torso_low=dict(enumerate((.455, .380, .308, .270, .260, .257, .260, .264, .264, .274, .300, .350))),
               torso_wide=dict(enumerate((.092, .162, .232, .277, .289, .284, .275, .264, .243, .212, .188, .158))),
               thigh={0: -.515, 1: .470, 2: .155, 3: .95}, shoulder={1: .46, 2: .150, 3: .85}, hind_leg={0: .138, 1: .122, 2: .150, 3: .0600, 4: .0430}, front_leg={2: .112, 3: .0560, 4: .0425}, torso_x={0: -.765}, hind_x={0: -.595, 1: -.595}, foot={0: .101, 1: .112, 3: .92, 4: .90})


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


def toes(c, x, y, s, long, wide, out=.68, short=.87, seed=0):
    """Three blunt toes, pressed out of one lump of clay, no two alike."""
    f = None; r_ = np.random.default_rng(seed)
    for turn, l, r in ((-out, short, .0265), (0., 1.0, .0285), (out, short, .0265)):
        turn = turn * .92 + r_.normal(0, .05); l = l * r_.uniform(.95, 1.08); r = r * r_.uniform(.95, 1.05); dx, dy = np.cos(turn) * long * l, s * np.sin(turn) * long * l * wide
        a = np.array((x - .010, y + s * .020 * np.sign(turn), .046)); k = np.array((x + dx * .52, y + dy * .66, .034)); e = np.array((x + dx * .98, y + dy, .0170)); t = limb(c, [a, k, e], [.031, r, r * .56], .016)
        f = t if f is None else union(f, t, .007)
    return f


def parted(c, foot, x, y, s, long, wide, out):
    """A tool drawn from the top of the foot down between the toes."""
    for g in (-1, 1): dx, dy = np.cos(.52 * g * out), s * np.sin(.52 * g * out) * wide; foot = cut(foot, c.cone((x + .020 * dx, y + (.012 * g + .3 * .020 * g) * s, .0865), (x + long * dx, y + long * dy, .0260), .0035, .0125), .012)
    return foot


def masses(c, p):
    """The big forms: what decides the outline. Gives the body and, apart, the head."""
    def tube(name, spots, mid, *more, **kw):
        a, b = p[name + "_x"]; x0, x1 = P0[name + "_x"]; x = a + (spots - x0) / (x1 - x0) * (b - a); top, low, w = p[name + "_top"], p[name + "_low"], np.maximum(p[name + "_wide"], .01)
        low = np.minimum(low, top - .02); m = (top + low) / 2
        rows = [(a, m[0] + mid[0], m[0] + mid[0] - .002, .004), *zip(x, top, low, w), (b, m[-1] + mid[1], m[-1] + mid[1] - .002, .004)]
        return c.loft(rows, *more, **kw)
    torso = tube("torso", px(_t[:, 0], 0)[0], (0, 0), 2.15, .06)
    n = p["neck"]; neck = limb(c, [(n[0], 0, n[1]), (n[3], 0, n[4]), (n[6], 0, n[7])], [n[2], n[5], n[8]], .08)
    r = p["throat"]; neck = union(neck, c.cone((r[0], 0, r[1]), (r[3], 0, r[4]), r[2], r[5]), .20)
    slim = 1 + .015 * smooth((.67 - c.x) / .22); head = cut(c.slim(load(c.x, c.y, c.z), slim), .62 * (c.x - .30) + .78 * (c.z - .765), .10)                    # out of the pictures (head.py), without its neck
    body = union(torso, neck, .16)
    for i, s in enumerate((-1, 1)):
        q = p["shoulder"]; body = union(body, c.blob((q[0], s * q[2], q[1]), (.125 * q[3], .098 * q[3], .185 * q[3])), .10)
        q = p["thigh"]; body = union(body, c.blob((q[0], s * q[2], q[1]), (.165 * q[3], .110 * q[3], .205 * q[3])), .09)
    for i, s in enumerate((-1, 1)):                                    # the upper legs melt into the body
        fx, (fy, hy, r0, r1, r2) = p["front_x"][i], p["front_leg"]; body = union(body, c.cone((fx + .030, s * hy, .46), (fx + .006, s * (fy + hy) / 2, .30), r0, r1 + .40 * (r0 - r1)), .13)
        hx, (fy, hy, r0, r1, r2) = p["hind_x"][i], p["hind_leg"]; body = union(body, c.cone((hx + .095, s * hy, .430), (hx + .034, s * (fy + hy) / 2, .315), r0, r1 + .36 * (r0 - r1)), .13)
    body = gaussian_filter(body, .018 / c.step)
    for i, s in enumerate((-1, 1)):
        fx, (fy, hy, r0, r1, r2) = p["front_x"][i], p["front_leg"]
        leg = limb(c, [(fx + .006, s * (fy + hy) / 2, .30), (fx + .002, s * fy, .205), (fx + .020, s * fy, .075)], [r1 + .40 * (r0 - r1), r1, r2], .05)
        wide = p["foot"][2]; foot = union(c.blob((fx + .043, s * fy, .043), (.062, .060 * wide, .046)), toes(c, fx + .050, s * fy, s, p["foot"][0], 1.05 * wide, *p["foot"][3:], seed=10 + i), .022); foot = parted(c, foot, fx + .050, s * fy, s, p["foot"][0], 1.05 * wide, p["foot"][3])
        body = union(body, union(leg, foot, .04), .055)
        hx, (fy, hy, r0, r1, r2) = p["hind_x"][i], p["hind_leg"]
        shin = limb(c, [(hx + .034, s * (fy + hy) / 2, .315), (hx - .014, s * fy, .232), (hx - .006, s * fy, .160), (hx + .042, s * fy, .060)], [r1 + .36 * (r0 - r1), r1, r1 + .72 * (r2 - r1), r2], .05)
        foot = union(c.cone((hx + .040, s * fy, .043), (hx + .082, s * fy, .040), .043, .042, (1, 1.12 * wide, 1)), toes(c, hx + .078, s * fy, s, p["foot"][1], .95 * wide, *p["foot"][3:], seed=20 + i), .022); foot = parted(c, foot, hx + .078, s * fy, s, p["foot"][1], .95 * wide, p["foot"][3])
        body = union(body, union(shin, foot, .035), .09)
    return body, head


# No face is the same on both sides, and that is where he comes from: his left (1) and his right (-1).
ODD = {1: dict(ear=1.03, turn=.02, lean=.14, high=.000, lid=1.12, bag=1.0, tilt=-.09, hole=1.00, corner=-.0035), -1: dict(ear=.97, turn=-.09, lean=.02, high=-.004, lid=.90, bag=1.5, tilt=-.12, hole=.94, corner=-.0060)}
SLIT = (-.0435, .0440)                                                 # how far the eye is open to the back and to the front, from the middle of the ball


def opening(a, s):
    """Between which heights the eye is open, a along it towards the nose: a long sleepy slit, nearly level, below the middle of a big round lid."""
    t = np.clip(np.where(a > 0, a / SLIT[1], -a / SLIT[0]), -1, 1); arc = np.clip(1 - t * t, 0, 1) * (1 - .22 * t); tilt = -.0052 + ODD[s]["tilt"] * a + .0004 * t * t
    return tilt + .0006 * ODD[s]["lid"] * arc ** .8, tilt - .0066 * arc ** .8


def ears(c, p):
    """A small upright ear the way a thumb makes it: a thick leaf of clay, pressed hollow, with a round soft rim."""
    x, y, z, r0, turn0 = p["ear"]; f = None
    for s in (1, -1):
        odd = ODD[s]; r, turn = r0 * odd["ear"], turn0 + odd["turn"]
        m = np.array((x, s * y, z + odd["high"])); T = frame((turn, s * np.sqrt(max(.1, 1 - turn * turn)), -.10)); ahead = 1 if T[0][0] > 0 else -1; put = lambda u, v, w: m + T.T @ np.array([ahead * u, v, w])
        q = np.stack(np.broadcast_arrays(c.x - m[0], c.y - m[1], c.z - m[2])); a, b, o = np.einsum("ij,jabc->iabc", T.astype(np.float32), q); a = a * ahead
        lean = odd["lean"]; u, v = (a + lean * b) / r, b / r                                                                              # its top leans back a little
        wide = PchipInterpolator([-1.8, -1.0, -.2, .40, 1.2], [.66, .74, .84, .82, .78])(np.clip(v, -1.8, 1.2)).astype(np.float32); leaf = (np.sqrt((u / wide) ** 2 + (np.maximum(v, 0) / 1.10) ** 2 + (np.minimum(v, 0) / 1.9) ** 2) - 1) * r * .84
        bowl = .013 - .38 * (a * a) / r - .13 * np.maximum(b, 0) ** 2 / r; thick = .0125 + .0060 * np.clip(-v, 0, 1); back = o + bowl - thick; front = -(o + bowl + thick); shell = cut(np.maximum(back, front), -leaf, .012)
        rim = bend([(-.52, -.95, .000), (-.78, -.25, .004), (-.74, .42, .006), (-.42, .92, .004), (.02, 1.06, .003), (.42, .90, .006), (.72, .38, .010), (.77, -.22, .012), (.56, -.80, .010)], 40)
        shell = union(shell, limb(c, [put(r * (w - lean * h), r * h, d - .004) for w, h, d in rim], list(.0118 + .0014 * np.sin(np.linspace(0, 9, 40) + s)), .004), .012)      # the rim, thick and round
        shell = union(shell, c.cone(put(.006, -.030, -.020), put(.012, -.070, -.026), .032, .042), .045)                    # the root, broad where it sits on the head
        shell = cut(shell, c.blob(put(.002, -.004, .019), (.0250 * odd["ear"], .0360, .0300), T), .016)      # pressed in with a thumb, deepest at the bottom
        f = shell if f is None else np.minimum(f, shell)
    return f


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
    """The line of the mouth: two lobes of the lip hang over it, a notch between them, and the corners go up, one more than the other: he is content."""
    half, _, mid = p["mouth"]; ay = np.abs(y); u = ay / half; up = np.where(y > 0, ODD[1]["corner"], ODD[-1]["corner"])
    return mid + .0070 * np.exp(-((y - .002) / .0165) ** 2) - .0036 * np.exp(-((ay - .036) / .026) ** 2) + up * np.clip(u, 0, 1.2) ** 2 + .0010 * np.sin(y * 60 + 1)


def bulk(c, p):
    """The head without a face, joined to the body: skull, bridge, muzzle, the two lobes of the lip and the chin."""
    body, head = masses(c, p); at = spots(c, head, p); lx = at["middle"][0]; mid = p["mouth"][2]; ay = np.abs(c.y); head = union(body, head + .005 * smooth((.68 - c.x) / .24), .10)
    soft = lambda q, r: r * np.logaddexp(0, q / r); slab = .1130 + .42 * soft(.628 - c.x, .040) - .30 * soft(c.z - .925, .030) - ay; head = cut(head, slab, .070)      # from the cheeks to the nose he narrows in one line, and in front the muzzle has sides of its own, like the toe of a boot
    head = cut(head, c.blob((lx + .034, 0, mid - .030), (.052, .105, .034)), .026)                                                     # under the nose it goes back, to make room for the lip
    head = c.blunt(head, (lx + .020, 0, .862), .100, .024)                                                                               # the end of the nose is a thumb-worn corner, not a point
    for s in (1, -1): head = union(head, c.blob((lx - .0375, s * .0410, mid + .069), (.0655, .0650 + .001 * s, .0870)), .022)      # the two lobes of the upper lip, heavy and soft, his left one a little larger; the lower lip is tucked in under them
    c.chin = lx; return union(head, c.blob((lx - .0860, 0, mid - .0170), (.0650, .0760, .0375)), .014)      # the lower lip and the chin: one soft cushion, set back under the lobes


def lift(x, y, z, fit):
    """How far the clay goes out or in at a spot, so that the head has his outline in all seven pictures (likeness/outline.py)."""
    out = 0.
    for kind in ("", "fine_"):                                          # the large steps, and then the fine ones (likeness/refine.py)
        if kind + "at" not in fit: continue
        q = 2 * float(fit[kind + "wide"]) ** 2
        for (a, b, h), w in zip(fit[kind + "at"], fit[kind + "by"]): out = out + w * np.exp(-((x - a) ** 2 + (z - h) ** 2) / q) * (np.exp(-(y - b) ** 2 / q) + np.exp(-(y + b) ** 2 / q))
    return out


def build(step, p=None):
    c = Clay(step); p = p or measures(); half, _, mid = p["mouth"]; ay = np.abs(c.y); u = ay / half; line = mouth_line(c.y, p).astype(np.float32); head = bulk(c, p)
    if FIT.exists(): head = head - lift(c.x, c.y, c.z, np.load(FIT)).astype(np.float32)
    at = spots(c, head, p); EYE = eyes(at); lx = at["middle"][0]
    shut = np.clip((u - .84) / .55, 0, 1); shut = shut * shut * (3 - 2 * shut)
    lip = cut(head, np.maximum(c.z - line, .50 - c.x), .0070); chin = cut(np.maximum(head, c.blob((c.chin - .0860, 0, mid - .0170), (.0665, .0780, .0400)) - .03 * smooth((.62 - c.x) / .04)), np.maximum(line - .0066 * np.exp(-((c.y - .002) / .0165) ** 2) - .0005 - c.z, .50 - c.x), .0240)
    back = np.clip((.625 - c.x) / .07, 0, 1); one = np.maximum(shut, back * back * (3 - 2 * back)).astype(np.float32); face = union(lip, chin, .0010 + .015 * np.clip((u - .84) / .35, 0, 1)) * (1 - one) + head * one                    # the lower lip closes against the upper one; past the corners the cheek runs through
    # behind them a real mouth, so that he can yawn and chew
    room = np.maximum(c.blob((lx - .080, 0, mid - .002), (.106, .068, .034)), head + .016)
    slit = np.maximum(np.abs(c.z - line) - .0058 * np.clip(1 - (u / 1.08) ** 4, 0, 1) ** .6 * (1 - .30 * np.exp(-(c.y / .020) ** 2)) + .0026 + .012 * np.clip(u - .98, 0, 1), lx - .102 - c.x); face = cut(face, slit, .0060); face = np.maximum(face, -room)
    hit = lambda y, z: (skin(c, face, (0, y, z), 0, .78, .4), y, z)
    for s in (1, -1):
        odd = ODD[s]
        # the nostril sits on the corner between the front and the side: a round hole, deep, with a short tail up and back; the clay swells softly round it and lies a little hollow behind
        n = at["nostril"]; y, z = n[1], n[2]; at_ = lambda v, w: hit(s * v, w); f = at_(y, z)[0]; big = odd["hole"]; T = frame((.62, s * .78, .06)); m = np.array(at_(y, z)); put = lambda u, v, w: m + T.T @ np.array([(1 if T[0][0] > 0 else -1) * u, v, w])
        face = union(face, c.blob(put(-.006, .013, -.0185), (.030, .016, .0150), T), .034)
        ahead = 1 if T[0][0] > 0 else -1; q = -.36 * ahead; tilt = np.array([np.cos(q) * T[0] + np.sin(q) * T[1], np.cos(q) * T[1] - np.sin(q) * T[0], T[2]])      # the hole lies aslant: its back end is higher
        face = cut(face, c.blob(put(-.0010, .0065, .0040), (.0185, .0115, .0125), tilt), .022); face = union(face, c.blob(put(-.0010, -.0152, -.0082), (.0210, .0080, .0135), tilt), .0110)      # over the hole the clay sinks in and lies in its own shade, and under it stands a fold that catches the light
        hole = union(c.blob(put(-.0018, -.0010, -.022), (.0104 * big, .0054 * big, .0460), tilt), c.blob(put(.0046, -.0026, -.016), (.0074 * big, .0040 * big, .0320), tilt), .006); face = cut(face, hole, .0090)      # the hole between them: a bean, lower towards the front, dark all the way in
    top = .806
    face = cut(face, limb(c, [hit(.0008 + .0014 * np.sin(k * 3), z) for k, z in zip(np.linspace(0, 1, 40), np.linspace(top, mid + .020, 40))] + [(hit(0, mid + .020)[0], .002, mid + .012)], list(np.linspace(.0040, .0165, 40)) + [.0165], .004, (1, .30, 1)), .0085)      # one crease, narrow and deep, cut with the edge of a tool from the nose down to the notch: the two halves of the lip are full and touch
    for s in (1, -1):
        # the eye: a ball in the side of the head and a round, heavy lid of clay over it, smooth as an egg, with a short slit
        e = np.array(EYE["at"]) * (1, s, 1); T = EYE["turn"][s]; r = EYE["ball"]; ahead = 1 if T[0][0] > 0 else -1
        q = np.stack(np.broadcast_arrays(c.x - e[0], c.y - e[1], c.z - e[2])); a, b, o = np.einsum("ij,jabc->iabc", T.astype(np.float32), q); fwd = a * ahead; far = np.sqrt(a * a + b * b + o * o)
        put = lambda u, v, w: e + T.T @ np.array([ahead * u, v, w]); on = lambda pts, n=14: [onto(c, face, put(u, v, .0), T[2], .09) for u, v in bend(pts, n)]; odd = ODD[s]
        g = r / .046; face = cut(face, c.blob(put(.000, .018, .0715), (.084, .070, .030), T), .044)                                        # it sits in a shallow hollow
        heavy = .0046 * smooth((b - opening(fwd, s)[0] + .003) / .004) * smooth((.058 - np.abs(fwd)) / .020)      # the upper lid is thick and hangs over the lower one
        dome = cut(union(far - (r + (.0044 if s > 0 else .0056)) + .0040 * smooth((opening(fwd, s)[1] - b) / .020) - heavy, c.blob(put(-.002, .010, -.002), (.0640, .0500, .0540), T), .020), o + .012, .016); face = union(face, dome, .036 + .040 * smooth((-b - .012) / .024))                                                    # the lid: it lies on the ball like half an orange, and below the slit it runs out softly into the cheek
        brow = on([(-.047, .0360), (-.023, .0525), (.006, .0560), (.030, .0480), (.046, .0340)], 30); face = union(face, limb(c, [q_ - T[2] * .0062 for q_ in brow], list(.0090 * np.sin(np.pi * np.linspace(.05, .95, 30)) ** .55), .003), .0130)      # the clay of the brow hangs over the lid
        for line_, thick, wide_ in (([(-.041, .0290), (-.019, .0425), (.010, .0448), (.034, .0345), (.0475, .0170)], .0034, .0066), ([(-.054, -.012), (-.038, -.0350), (-.008, -.0455), (.024, -.0390), (.046, -.0230)], .0018, .0200)): face = groove(c, face, on(line_, 30), thick, wide_)      # a soft fold above it and a bag under it
        roll = on([(-.047, -.0045), (-.028, -.0155), (.000, -.0205), (.026, -.0200), (.047, -.0110)], 30); face = union(face, limb(c, [q_ - T[2] * .0028 for q_ in roll], list(.0062 * np.sin(np.pi * np.linspace(.05, .95, 30)) ** .55), .003), .0065); face = groove(c, face, on([(-.047, -.0150), (-.025, -.0280), (.002, -.0325), (.028, -.0300), (.047, -.0205)], 30), .0026, .0080)      # the lower lid is a thin roll of its own, and under it the clay sinks in
        over, under = opening(fwd, s); almond = np.maximum(np.maximum(b - over, under - b), np.maximum(fwd - SLIT[1], SLIT[0] - fwd)); face = cut(face, np.maximum(np.maximum(almond, r * .20 - o), far - .080), .0050)
    for at_, way, r, deep in (((.06, .5, .13), (0, 1, 0), .034, .0050), ((.045, -.5, .175), (0, -1, 0), .032, .0045), ((-.53, .5, .15), (0, 1, 0), .034, .0050)):
        q = np.array(at_); w = -np.array(way) / np.linalg.norm(way); steps_ = q + w * np.linspace(0, .5, 500)[:, None]; hit_ = map_coordinates(face, ((steps_ - LO) / c.step).T, order=1, cval=1) < 0
        if hit_.any(): q = steps_[np.argmax(hit_)]; face = cut(face, c.blob(tuple(q - w * (.8 * r - deep)), (r, r, r * .8), frame(w, (1, 0, .2))), .012)      # where a thumb rested
    alone = face; body = union(alone, ears(c, p), .030)
    rump = p["torso_x"][0]; body = cut(body, c.cone((rump - .004, 0, .60), (rump + .010, 0, .54), .005, .008), .030)      # the small notch where other animals have a tail
    body = np.maximum(body, .0005 - c.z)                              # flat soles
    return c, gaussian_filter(body, .7), at, alone


def eyes(at):
    """The eyeball, and which way each eye looks out of the head."""
    return dict(at=tuple(at["eye"]), ball=.052, turn={s: frame((.22, s * 1., .11)) for s in (1, -1)})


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
    r = np.random.default_rng(11); out = v.copy(); low = np.clip((v[:, 2] - .03) / .15, 0, 1); head = np.clip((v[:, 0] - .15) / .15, 0, 1)
    for size, amp in ((.42, .0085), (.17, .0034)):
        for k in range(3): g = soft(r.standard_normal((24, 24, 24)), 1.1, mode="wrap"); g /= g.std(); out[:, k] += amp * (1 - .60 * head) * low * map_coordinates(g, (v / size + 5).T, order=3, mode="grid-wrap")
    out[:, 1] += .010 * low * (v[:, 2] - .3) * head; return out      # and he holds his head a hair to one side


def main():
    step = float(sys.argv[1]) if len(sys.argv) > 1 else .004
    c, f, at, alone = build(step); e = eyes(at); p = measures()
    v, t, n, _ = measure.marching_cubes(f, 0, spacing=(step,) * 3)
    v += LO; v = soften(v, t, np.array([p["torso_x"][0], 0, .55])).astype(np.float32); proud = np.where((np.abs(v[:, 0] - p["ear"][0]) < .13) & (v[:, 2] > p["ear"][2] - .12), map_coordinates(alone, ((v - LO) / step).T, order=1), -.05)      # how far an ear stands out of the head
    balls = lived_in(np.array([np.array(e["at"]) * (1, q, 1) for q in (1, -1)])); even = v.copy(); v = lived_in(v.astype(np.float64)).astype(np.float32)
    OUT.mkdir(parents=True, exist_ok=True); np.savez(OUT / ("field-head.npz" if HEAD else "field.npz"), f=f.astype(np.float32), lo=LO, step=step)      # fur.py lays the strokes on these
    np.savez(OUT / ("form-head.npz" if HEAD else "form.npz"), v=v.astype(np.float32), t=t.astype(np.int32), even=even, lo=LO, n=n.astype(np.float32), step=step, eye=np.array(e["at"]), eyes=balls, turn=np.array([e["turn"][1], e["turn"][-1]]), mouth=np.array([p["mouth"][0], p["mouth"][2], at["middle"][0]]), ball=e["ball"], ear=p["ear"], proud=proud.astype(np.float32), spots=np.array([at[k] for k in ("eye", "nostril", "corner", "middle")]))
    print("points", len(v), "faces", len(t), "from", v.min(0).round(3), "to", v.max(0).round(3))


if __name__ == "__main__":
    main()
