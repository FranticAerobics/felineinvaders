"""Gravy the capybara, the form under the fur: every part is a rule for "how far is this point from the clay", measured off his character sheet, blended the way clay is.

    ../../tools/venv/bin/python form.py [grid step, 0.004 for a quick look, 0.0025 for the real one]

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

OUT = Path(__file__).resolve().parents[2] / "models" / "gravy" / "raw"
LO, HI = np.array([-.78, -.36, -.03]), np.array([.76, .36, 1.14])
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

    def box(self, q):
        """The muzzle: a block with rounded edges that gets narrower to the front, its front face leaning back from the nose to the lip."""
        x0, x1, lean, top0, top1, low0, low1, w0, w1, edge, rim = q; t = np.clip((self.x - x0) / (x1 - x0), -.3, 1.1)
        top, low, w = top0 + (top1 - top0) * t, low0 + (low1 - low0) * t, w0 + (w1 - w0) * t; mid, h = (top + low) / 2, (top - low) / 2
        a, b = np.abs(self.y) - (w - edge), np.abs(self.z - mid) - (h - edge); side = np.minimum(np.maximum(a, b), 0) + np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2) - edge
        nose = (self.x - x1 - lean * (self.z - top1) + .9 * self.y ** 2) / np.sqrt(1 + lean * lean); u, v = side + rim, nose + rim
        f = np.minimum(np.maximum(u, v), 0) + np.sqrt(np.maximum(u, 0) ** 2 + np.maximum(v, 0) ** 2) - rim
        u, v = f + .09, x0 - self.x + .09; return np.minimum(np.maximum(u, v), 0) + np.sqrt(np.maximum(u, 0) ** 2 + np.maximum(v, 0) ** 2) - .09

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


# ---- his measurements. fit.py corrects them against the pictures and keeps the result in shape.json ----
_t = np.array([(72, 440, 605, .115), (100, 382, 672, .172), (165, 302, 745, .225), (270, 226, 800, .264), (410, 196, 826, .283), (560, 203, 840, .288), (700, 226, 843, .280), (820, 240, 838, .266), (920, 262, 822, .243), (1000, 330, 800, .216), (1050, 400, 768, .184), (1088, 480, 715, .140)], float)
_h = np.array([(905, 190, 350, .098), (950, 124, 420, .150), (1010, 82, 456, .176), (1080, 68, 470, .184), (1150, 74, 470, .180), (1215, 98, 462, .160), (1275, 135, 446, .130)], float)
P0 = dict(
    torso_x=np.array([px(62, 0)[0], px(1112, 0)[0]]), torso_top=px(_t[:, 0], _t[:, 1])[1], torso_low=px(_t[:, 0], _t[:, 2])[1], torso_wide=_t[:, 3].copy(),
    head_x=np.array([px(882, 0)[0], px(1330, 0)[0]]), head_top=px(_h[:, 0], _h[:, 1])[1], head_low=px(_h[:, 0], _h[:, 2])[1], head_wide=_h[:, 3].copy(), head_skew=np.array([.15]),
    muzzle=np.array([.30, .692, .10, 1.03, .915, .690, .692, .165, .104, .055, .040]),      # from x to x, the lean of the front; top, bottom and half the width, each at the back and in front; round edges, round rim
    jaw=np.array([.655, .650, .092]),                                 # how far forward, how low, half its width
    cheek=np.array([.330, .800, .100, 1.]),                           # x, z, y, size
    neck=np.array([.05, .675, .225, .18, .758, .200, .325, .838, .185]), throat=np.array([.235, .61, .150, .34, .745, .120]),
    shoulder=np.array([.085, .510, .165, 1.]), thigh=np.array([-.488, .49, .172, 1.]),
    front_x=np.array([.035, .035]), front_leg=np.array([.122, .150, .092, .058, .050]),       # his right and left; how far out the foot, the elbow; thick at the top, the knee, the ankle
    hind_x=np.array([-.562, -.562]), hind_leg=np.array([.170, .172, .112, .058, .048]),
    foot=np.array([.092, .098, 1., .68, .87]),                                  # length of the front toes, the hind toes, how wide the feet are; how far the outer toes turn out and how long they are
    ear=np.array([.225, .142, 1.044, .060, .50]),                     # x, y, z, size, how far it opens to the front
    eye=np.array([.375, .938]), nostril=np.array([.066, .838]), mouth=np.array([.568, .681, .690]))   # x and z; y and z; the corner's x and z, and the middle's z
SHAPE = Path(__file__).resolve().parent / "shape.json"
# Set by eye after the fit. The pictures do not quite agree with each other, and what counts in the end is the right look of the face.
BY_HAND = dict(muzzle={0: .33, 1: .708, 2: .20, 3: 1.042, 4: .912, 5: .700, 6: .711, 7: .124, 8: .097, 9: .054, 10: .040}, jaw={0: .632, 1: .652, 2: .076}, mouth={0: .066, 1: 0, 2: .7060},
               ear={3: .050, 2: 1.004, 1: .127, 4: .86}, nostril={0: .053, 1: .846}, head_skew={0: .17}, cheek={0: .300, 1: .785, 2: .102, 3: .90}, throat={3: .39, 4: .70, 5: .105}, head_top={3: 1.036, 4: 1.036, 5: 1.013, 6: .972},
               # the body: the pictures only show outlines, so its roundness is set by hand. The rump closes like an egg, the belly and the back run in one line
               torso_top=dict(enumerate((.700, .765, .838, .885, .900, .886, .862, .832, .798, .740, .672, .590))), torso_low=dict(enumerate((.470, .392, .312, .272, .260, .257, .262, .268, .270, .285, .320, .375))),
               torso_wide=dict(enumerate((.092, .162, .232, .277, .289, .284, .275, .264, .243, .212, .188, .158))),
               thigh={0: -.485, 1: .470, 2: .150, 3: .90}, shoulder={1: .46, 2: .150, 3: .85}, hind_leg={0: .138, 1: .122, 2: .150, 3: .0600, 4: .0430}, front_leg={2: .112, 3: .0560, 4: .0425}, torso_x={0: -.735}, foot={0: .092, 1: .106, 3: .84, 4: .90})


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


NAILS = []                                                             # where they sit, which way they point, how big: the colours need to know


def toes(c, x, y, s, long, wide, out=.68, short=.87, seed=0):
    """Three long toes spread from the ball of the foot, each with a knuckle, a pad and a blunt nail like a little hoof; no two alike."""
    f = None; r_ = np.random.default_rng(seed)
    for turn, l, r in ((-out, short, .0225), (0., 1.04, .0240), (out, short, .0225)):
        turn = turn * 1.10 + r_.normal(0, .05); l = l * r_.uniform(.95, 1.08); r = r * r_.uniform(.95, 1.05)
        dx, dy = np.cos(turn) * long * l * 1.16, s * np.sin(turn) * long * l * wide * 1.16; way = np.array([dx, dy, 0]); way /= np.linalg.norm(way)
        a = np.array((x - .004, y + s * .022 * np.sign(turn), .047)); k = np.array((x + dx * .52, y + dy * .62, .0385 + r_.uniform(0, .003))); e = np.array((x + dx * .90, y + dy * .96, .0205))
        t = union(limb(c, [a, k, e], [.029, r + .0005, r * .80], .012), c.blob(k + (0, 0, .004), (r * 1.02, r * 1.02, r * .86)), .012); t = union(t, c.blob(e + way * -.004 + (0, 0, -.006), (.021, .017, .0145)), .010)      # knuckle, and the pad under the tip
        # the nail: a small blunt hoof that lies on the end of the toe, round on top, flat below, worn off at the tip, its root under a fold of skin
        side = np.array([-way[1], way[0], 0]); down = np.array([way[0] * .93, way[1] * .93, -.36]); down /= np.linalg.norm(down); up = np.cross(down, side); up *= np.sign(up[2]); tip = e + way * .0100 + (0, 0, .0022); T = np.stack([down, side, up])
        q = np.stack(np.broadcast_arrays(c.x - tip[0], c.y - tip[1], c.z - tip[2])); u, _, w = np.einsum("ij,jabc->iabc", T.astype(np.float32), q); worn = .0150 * r_.uniform(.90, 1.10)
        nail = cut(cut(c.blob(tip, (.0300, .0146, .0122), T), worn - u - .45 * (w - .003), .006), w + .0062, .004)
        t = union(t, c.blob(tip - down * .0135 + up * .0004, (.0110, .0182, .0148), T), .008); t = cut(t, c.blob(tip, (.0304, .0150, .0126), T), .0045); t = union(t, np.maximum(nail, .0012 - c.z), .0012); NAILS.append((*tip, *down, *side, *up))
        f = t if f is None else union(f, t, .010)
    return f


def masses(c, p):
    """The big forms: what decides the outline. Gives the body and, apart, the face."""
    def tube(name, spots, mid, *more, **kw):
        a, b = p[name + "_x"]; x0, x1 = P0[name + "_x"]; x = a + (spots - x0) / (x1 - x0) * (b - a); top, low, w = p[name + "_top"], p[name + "_low"], np.maximum(p[name + "_wide"], .01)
        low = np.minimum(low, top - .02); m = (top + low) / 2
        rows = [(a, m[0] + mid[0], m[0] + mid[0] - .002, .004), *zip(x, top, low, w), (b, m[-1] + mid[1], m[-1] + mid[1] - .002, .004)]
        return c.loft(rows, *more, **kw)
    torso = tube("torso", px(_t[:, 0], 0)[0], (0, 0), 2.15, .06)
    n = p["neck"]; neck = limb(c, [(n[0], 0, n[1]), (n[3], 0, n[4]), (n[6], 0, n[7])], [n[2], n[5], n[8]], .08)
    r = p["throat"]; neck = union(neck, c.cone((r[0], 0, r[1]), (r[3], 0, r[4]), r[2], r[5]), .20)
    head = union(tube("head", px(_h[:, 0], 0)[0], (0, 0), 2.2, p["head_skew"][0]), c.box(p["muzzle"]), .10)
    k = p["cheek"]; cheeks = np.minimum(*[c.blob((k[0], s * k[2], k[1]), (.215 * k[3], .088 * k[3], .125 * k[3])) for s in (1, -1)]); upper = union(head, cheeks, .13)
    j = p["jaw"]; jaw = c.box((.34, j[0], .22, j[1] + .092, j[1] + .086, j[1] - .002, j[1] + .004, j[2] * 1.12, j[2] * .90, .040, .044))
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
        wide = p["foot"][2]; foot = union(c.blob((fx + .043, s * fy, .043), (.062, .060 * wide, .046)), toes(c, fx + .050, s * fy, s, p["foot"][0], 1.05 * wide, *p["foot"][3:], seed=10 + i), .022)
        body = union(body, union(leg, foot, .04), .055)
        hx, (fy, hy, r0, r1, r2) = p["hind_x"][i], p["hind_leg"]
        shin = limb(c, [(hx + .034, s * (fy + hy) / 2, .315), (hx + .004, s * fy, .232), (hx + .012, s * fy, .165), (hx + .044, s * fy, .060)], [r1 + .36 * (r0 - r1), r1, r1 + .72 * (r2 - r1), r2], .05)
        foot = union(c.cone((hx + .040, s * fy, .043), (hx + .082, s * fy, .040), .043, .042, (1, 1.12 * wide, 1)), toes(c, hx + .078, s * fy, s, p["foot"][1], .95 * wide, *p["foot"][3:], seed=20 + i), .022)
        body = union(body, union(shin, foot, .035), .09)
    return body, upper, jaw


# No face is the same on both sides, and that is where he comes from: his left (1) and his right (-1).
ODD = {1: dict(ear=1.03, turn=.02, lean=.16, high=.000, lid=1.95, bag=1.0, tilt=-.19, hole=1.00, corner=.0060, nick=False), -1: dict(ear=.97, turn=-.09, lean=.02, high=-.005, lid=1.60, bag=1.5, tilt=-.23, hole=.90, corner=.0025, nick=True)}


def opening(a, s):
    """Between which heights the eye is open, a along it towards the nose: blunt at both ends, a little lower to the front."""
    t = np.clip(np.where(a > 0, a / .043, a / .038), -1, 1); arc = np.clip(1 - t * t, 0, 1); tilt = -.0035 + ODD[s]["tilt"] * a
    return tilt + .0074 * ODD[s]["lid"] * arc ** .46, tilt - .0160 * arc ** .56


def ears(c, p):
    """A small upright ear: a leaf with a round top, thick at the rim, which rolls in at the front; a deep shell at the bottom where the hearing goes in, and a little flap before it."""
    x, y, z, r0, turn0 = p["ear"]; f = None
    for s in (1, -1):
        odd = ODD[s]; r, turn = r0 * odd["ear"], turn0 + odd["turn"]
        m = np.array((x, s * y, z + odd["high"])); T = frame((turn, s * np.sqrt(max(.1, 1 - turn * turn)), .06)); ahead = 1 if T[0][0] > 0 else -1; put = lambda u, v, w: m + T.T @ np.array([ahead * u, v, w])
        q = np.stack(np.broadcast_arrays(c.x - m[0], c.y - m[1], c.z - m[2])); a, b, o = np.einsum("ij,jabc->iabc", T.astype(np.float32), q); a = a * ahead
        lean = odd["lean"]; u, v = (a + lean * b) / r, b / r                                                                              # its top leans back a little
        wide = PchipInterpolator([-1.6, -.9, -.2, .30, 1.2], [.58, .74, .93, .97, .97])(np.clip(v, -1.6, 1.2)).astype(np.float32); leaf = (np.sqrt((u / wide) ** 2 + (np.maximum(v, 0) / 1.06) ** 2 + (np.minimum(v, 0) / 1.7) ** 2) - 1) * r * .92
        dish = .016 - .30 * (a * a) / r - .16 * np.maximum(b, 0) ** 2 / r; back = o + dish - .010; front = -(o + dish + .0125)      # the leaf is hollow to the front
        shell = np.maximum(np.maximum(leaf, back), front); rim = bend([(-.66, -.95, -.004), (-.90, -.25, .000), (-.84, .42, .001), (-.48, .88, .001), (.02, 1.02, .001), (.50, .86, .003), (.84, .36, .006), (.88, -.22, .008), (.64, -.78, .008)], 40)
        shell = union(shell, limb(c, [put(r * (w - lean * h), r * h, -.005 + d) for w, h, d in rim], list(.0068 + .0012 * np.sin(np.linspace(0, 9, 40) + s)), .004), .013)      # the rim, rolled in at the front
        shell = union(shell, c.cone(put(.002, -.038, -.026), put(.004, -.078, -.034), .024, .030), .032)                    # the root
        shell = cut(shell, limb(c, [put(*q) for q in bend([(.012, -.012, .012), (.012, -.034, .002), (.006, -.050, -.018)], 8)], list(np.linspace(.013, .008, 8)), .01), .016)      # the shell runs down into the head
        shell = union(shell, c.blob(put(.034, -.040, .004), (.012, .017, .010), T * np.array([[ahead], [1], [1]])), .014)      # the flap before it
        shell = union(shell, limb(c, [put(*q) for q in bend([(-.022, .032, -.017), (-.018, .002, -.014), (-.004, -.020, -.012)], 10)], list(.0028 + .0022 * np.sin(np.linspace(.3, 3, 10))), .006), .018)      # a fold inside
        if odd["nick"]: shell = cut(shell, c.cone(put(-.30 * r, 1.12 * r, -.03), put(-.30 * r, 1.12 * r, .03), .0065, .0065), .006)      # somebody bit him once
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
    """The points of the face that can be pointed at on a picture. His left side; the right one is its mirror."""
    ex, ez = p["eye"]; ny, nz = p["nostril"]; mx, mz, mid = p["mouth"]
    return dict(eye=np.array([ex, skin(c, face, (ex, 0, ez), 1, .35, 0), ez]), nostril=np.array([skin(c, face, (0, ny, nz), 0, .75, .4), ny, nz]),
                corner=np.array([skin(c, face, (0, mx, mid), 0, .75, .4), mx, mid]), middle=np.array([skin(c, face, (0, .012, mid + .012), 0, .75, .4), 0, mid]), ear=p["ear"][:3],
                side=np.array([p["muzzle"][1] - .04, p["muzzle"][8], .80]))


def build(step, p=None):
    c = Clay(step); p = p or measures(); body, upper, jaw = masses(c, p); at = spots(c, np.minimum(upper, jaw), p); EYE = eyes(at)
    half, _, mid = p["mouth"]; ay = np.abs(c.y); u = ay / half; up = np.where(c.y > 0, ODD[1]["corner"], ODD[-1]["corner"])
    line = mid + .0070 * np.exp(-((c.y - .003) / .013) ** 2) - .0040 * np.exp(-((ay - .036) / .022) ** 2) + up * np.clip(u, 0, 1.3) ** 3 + .0012 * np.sin(c.y * 60 + 1)      # the line of the mouth: a small bow, not quite in the middle, the lips a little lower beside it, and the corners go up, one more than the other: he is content
    # two lips that hang low and flat, the chin tucked in under them
    lx = at["middle"][0] - .058; shut = np.clip((u - .86) / .75, 0, 1); shut = shut * shut * (3 - 2 * shut)
    for s in (1, -1): upper = union(upper, c.blob((lx - .018, s * .044, mid + .043), (.055, .050, .046)), .085)
    skirt = np.maximum(c.z - line, .50 - c.x); lip = cut(upper, skirt, .0085); chin = cut(jaw, np.maximum(line - .0005 - c.z, .50 - c.x), .012)
    back = np.clip((.615 - c.x) / .07, 0, 1); one = np.maximum(shut, back * back * (3 - 2 * back)).astype(np.float32); face = union(lip, chin, .004) * (1 - one) + union(upper, jaw, .090) * one                    # the lower lip closes against the upper one; past the corners the cheek runs through
    # behind them a real mouth, so that he can yawn and chew
    room = np.maximum(c.blob((at["middle"][0] - .080, 0, mid - .002), (.095, .056, .034)), face + .016)
    slit = np.maximum(np.maximum(np.abs(c.z - line) - .0019, (u - 1) * half), at["middle"][0] - .075 - c.x); face = cut(face, slit, .0055); face = np.maximum(face, -room)
    hit = lambda y, z: (skin(c, face, (0, y, z), 0, .78, .4), y, z)
    for s in (1, -1):
        odd = ODD[s]; spot = np.array(hit(s * half, mid + odd["corner"])); face = cut(face, c.blob(spot + (.002, s * .003, .001), (.010, .010, .0075)), .020)      # the small dent where the mouth ends
        # the nostril: a comma, round and deep on the inside, its tail runs out and up over the edge; a soft wing lies over it
        n = at["nostril"]; y, z = n[1], n[2]; at_ = lambda v, w: hit(s * v, w); side = lambda x, w: onto(c, face, (x, 0, w), (0, s, 0), .2); f = at_(y, z)[0]; big = odd["hole"]
        face = union(face, c.blob((f - .036, s * (y + .004), z + .008), (.034, .042, .034)), .050); f = at_(y, z)[0]
        tip = np.radians(24) * s; lie = np.array([[1, 0, 0], [0, np.cos(tip), np.sin(tip)], [0, -np.sin(tip), np.cos(tip)]])
        face = groove(c, face, bend([at_(y - .022, z + .016), at_(y - .004, z + .024), at_(y + .014, z + .026), side(f - .020, z + .024), side(f - .034, z + .012)], 14), .0002, .021)      # over the hole the wing swells
        face = cut(face, c.blob((f - .010, s * y, z), (.044, .0168 * big, .0122 * big), lie), .0062)
        face = cut(face, limb(c, bend([np.array(at_(y + .010, z + .006)) - (.004, 0, 0), np.array(at_(y + .020, z + .012)) - (.002, 0, 0), side(f - .014, z + .017)], 8), list(np.linspace(.0088, .0034, 8) * big), .006), .0115)      # its tail runs out over the edge
    top = at["nostril"][2] - .030
    for s in (1, -1): face = groove(c, face, [hit(*q) for q in bend([(s * .044, top - .002), (s * .028, top - .008), (s * .012, top - .022), (.001, top - .044)])], .0004, .016)      # the nose runs down in a soft V
    face = cut(face, limb(c, [hit(.001 + .0015 * np.sin(k * 3), z) for k, z in zip(np.linspace(0, 1, 9), np.linspace(top - .030, mid + .012, 9))] + [(hit(0, mid + .014)[0], .002, mid + .002)], list(np.linspace(.0006, .0026, 9)) + [.0046], .004), .0095)      # from there a fine groove, not quite straight, to the bow of the lip
    for s in (1, -1):
        # the eye: a mound under the brow, the ball in it, a heavy upper lid that lies half over it, and folds round them
        e = np.array(EYE["at"]) * (1, s, 1); T = EYE["turn"][s]; r = EYE["ball"]; ahead = 1 if T[0][0] > 0 else -1
        q = np.stack(np.broadcast_arrays(c.x - e[0], c.y - e[1], c.z - e[2])); a, b, o = np.einsum("ij,jabc->iabc", T.astype(np.float32), q); fwd = a * ahead; far = np.sqrt(a * a + b * b + o * o)
        put = lambda u, v, w: e + T.T @ np.array([ahead * u, v, w]); on = lambda pts, n=14: [onto(c, face, put(u, v, .0), T[2]) for u, v in bend(pts, n)]
        face = union(face, c.blob(put(-.002, .002, -.006), (.068, .056, .034), T), .040)                                                  # the socket stands out a little
        odd = ODD[s]; face = union(face, limb(c, [put(*q) for q in bend([(.062, .034, .004), (.026, .054, .006), (-.026, .054, .002), (-.066, .032, -.010)], 12)], list(.008 + .007 * np.sin(np.linspace(.2, 2.9, 12))), .01), .050)      # the brow over it
        face = union(face, c.blob(put(-.002, .021, -.003), (.055, .031, .041), T), .018)                                                  # the upper lid: a soft, heavy pad
        face = union(face, np.maximum(far - (r + .0072), -o), .014)                                                                       # the lids lie on the ball
        face = groove(c, face, on([(.056, .000), (.047, .026), (.020, .044), (-.020, .044), (-.054, .022)]), .0030, .0095)              # the deep fold over the pad
        face = groove(c, face, on([(.044, -.026), (.014, -.037), (-.022, -.034), (-.048, -.018)]), .0010 * odd["bag"], .011)                        # the bag under the lower lid
        face = groove(c, face, on([(.058, -.030), (.024, -.052), (-.020, -.052)]), .0004 * odd["bag"], .014)
        over, under = opening(fwd, s); almond = np.maximum(np.maximum(b - over, under - b), np.maximum(fwd - .043, -.038 - fwd)); face = cut(face, np.maximum(np.maximum(almond, r * .25 - o), far - .080), .0042)
        face = cut(face, limb(c, [np.array(on([(.040, -.012), (.041, -.0125)], 2)[0]), np.array(on([(.054, -.019), (.055, -.0195)], 2)[0])], [.0030, .0008], .003), .006)      # the corner of the eye runs on towards the nose
        face = union(face, c.blob(put(.0405, -.0125, .0185), (.0100, .0088, .0080), T), .004)                                            # and a bit of flesh sits in it
        face = union(face, limb(c, on([(.040, -.020), (.020, -.0225), (-.008, -.0215), (-.034, -.011)], 10), [.0022] * 10, .003), .007)      # the rim of the lower lid
    alone = union(body, face, .05); body = union(alone, ears(c, p), .030)
    rump = p["torso_x"][0]; body = cut(body, c.cone((rump - .004, 0, .60), (rump + .010, 0, .54), .005, .008), .030)      # the small notch where other animals have a tail
    body = np.maximum(body, .0005 - c.z)                              # flat soles
    return c, gaussian_filter(body, .7), at, alone


def eyes(at):
    """The ball sits back in the head, so that the lids and not the eye stand out."""
    turn = {s: frame((.40, s * 1., .14)) for s in (1, -1)}; ball = .046; e = at["eye"] - turn[1][2] * .0335
    return dict(at=tuple(e), ball=ball, turn=turn)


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
    balls = lived_in(np.array([np.array(e["at"]) * (1, q, 1) for q in (1, -1)])); v = lived_in(v.astype(np.float64)).astype(np.float32)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez(OUT / "form.npz", v=v.astype(np.float32), t=t.astype(np.int32), n=n.astype(np.float32), step=step, eye=np.array(e["at"]), eyes=balls, turn=np.array([e["turn"][1], e["turn"][-1]]), nails=np.array(NAILS), mouth=np.array([p["mouth"][0], p["mouth"][2], at["middle"][0]]), ball=e["ball"], ear=p["ear"], proud=proud.astype(np.float32), spots=np.array([at[k] for k in ("eye", "nostril", "corner", "middle")]))
    print("points", len(v), "faces", len(t), "from", v.min(0).round(3), "to", v.max(0).round(3))


if __name__ == "__main__":
    main()
