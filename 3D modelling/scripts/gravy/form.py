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
BY_HAND = dict(muzzle={0: .33, 1: .708, 2: .18, 3: 1.042, 4: .910, 5: .700, 6: .711, 7: .124, 8: .098, 9: .060, 10: .046}, jaw={0: .644, 1: .650, 2: .088}, mouth={0: .606, 1: .7060, 2: .7075},
               ear={3: .053, 2: 1.004, 1: .127, 4: .86}, nostril={0: .060, 1: .846}, cheek={0: .300, 1: .775, 2: .112, 3: .95}, throat={3: .39, 4: .70, 5: .105}, head_top={3: 1.036, 4: 1.036, 5: 1.013, 6: .972},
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


def toes(c, x, y, s, long, wide, out=.68, short=.87):
    """Three toes spread from the ball of the foot, the outer ones a little back."""
    f = None
    for turn, l, r in ((-out, short, .0245), (0., 1., .0260), (out, short, .0245)):
        dx, dy = np.cos(turn) * long * l, np.sin(turn) * long * l * wide
        t = np.minimum(c.cone((x, y + s * .02 * np.sign(turn), .046), (x + dx * .62, y + s * dy * .75, .031), .031, r + .002),
                       c.cone((x + dx * .62, y + s * dy * .75, .031), (x + dx, y + s * dy, .019), r + .002, r * .76))
        f = t if f is None else union(f, t, .012)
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
        wide = p["foot"][2]; foot = union(c.blob((fx + .043, s * fy, .043), (.062, .060 * wide, .046)), toes(c, fx + .055, s * fy, s, p["foot"][0], 1.05 * wide, *p["foot"][3:]), .022)
        body = union(body, union(leg, foot, .04), .055)
        hx, (fy, hy, r0, r1, r2) = p["hind_x"][i], p["hind_leg"]
        shin = limb(c, [(hx + .034, s * (fy + hy) / 2, .315), (hx + .004, s * fy, .232), (hx + .012, s * fy, .165), (hx + .044, s * fy, .060)], [r1 + .36 * (r0 - r1), r1, r1 + .72 * (r2 - r1), r2], .05)
        foot = union(c.cone((hx + .040, s * fy, .043), (hx + .082, s * fy, .040), .043, .042, (1, 1.12 * wide, 1)), toes(c, hx + .084, s * fy, s, p["foot"][1], .95 * wide, *p["foot"][3:]), .022)
        body = union(body, union(shin, foot, .035), .09)
    return body, upper, jaw


def ears(c, p):
    """Small round cups: a petal of clay pressed hollow with a thumb, thin at the rim, thicker where it grows out of the head, open to the side and the front."""
    x, y, z, r, turn = p["ear"]; f = None; deep, tall = .036, 1.02; R = (r * r + deep * deep) / 2 / deep
    for s in (1, -1):
        m = np.array((x, s * y, z)); T = frame((turn, s * np.sqrt(max(.1, 1 - turn * turn)), .10)); ahead = 1 if T[0][0] > 0 else -1; put = lambda u, v, w: m + T.T @ np.array([ahead * u, v, w])
        q = np.stack(np.broadcast_arrays(c.x - m[0], c.y - m[1], c.z - m[2])); a, b, o = np.einsum("ij,jabc->iabc", T.astype(np.float32), q); a = a * ahead
        ball = np.sqrt(a * a + (b / tall) ** 2 + (o - (R - deep)) ** 2) - R; thick = .0205 + .006 * np.clip(-b / r, 0, 1)
        cup = cut(np.maximum(ball, -(ball + thick)), -(o - .003 + .10 * a), .019)                                           # the shell, and its rim a little further out at the back
        cup = union(cup, c.cone(put(.008, -.030, -.024), put(.014, -.074, -.030), .019, .024), .024)                       # the root
        cup = cut(cup, c.cone(put(.016, -.006, .010), put(.030, -.030, .020), .020, .012), .016)                           # the hollow runs out at the front, low down
        f = cup if f is None else np.minimum(f, cup)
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
                corner=np.array([mx, skin(c, face, (mx, 0, mz), 1, .35, 0), mz]), middle=np.array([skin(c, face, (0, .012, mid + .012), 0, .75, .4), 0, mid]), ear=p["ear"][:3],
                side=np.array([p["muzzle"][1] - .04, p["muzzle"][8], .80]))


def build(step, p=None):
    c = Clay(step); p = p or measures(); body, upper, jaw = masses(c, p); at = spots(c, np.minimum(upper, jaw), p); EYE = eyes(at)
    mx, mz, mid = p["mouth"]                                          # the mouth: a cut that runs back round the muzzle under the lip
    front = at["middle"][0]; bow = np.clip((front - c.x) / (front - mx), 0, 1); line = mid + (mz - mid) * bow ** 1.5 + .008 * np.exp(-(np.abs(c.y) / .018) ** 2)
    # two full lips, soft and low, that meet in a cleft; the chin sits back under them
    lx = at["middle"][0] - .053
    for s in (1, -1):
        upper = union(upper, c.blob((lx - .004, s * .046, mid + .046), (.058, .056, .046)), .050)
    upper = cut(upper, np.maximum(c.z - line, mx + .004 - c.x), .013)      # nothing of the upper lip hangs below the line of the mouth
    face = union(upper, jaw, (.014 + .068 * np.clip((mx - c.x) / .10, 0, 1)).astype(np.float32))      # the lower lip starts inside the upper one, so the mouth is shut
    slit = np.maximum(np.maximum(np.abs(c.z - line) - .0018, mx - c.x), -(face + .012)); face = cut(face, slit, .007)      # and only a line is drawn between them
    for s in (1, -1):
        face = cut(face, c.blob((mx + .004, s * (at["corner"][1] + .004), mz + .001), (.012, .010, .007)), .014)      # the small dent where the mouth ends
        # the nostril: a soft wing round a slanted, deep hole, its outer end higher, with a crease over it
        n = at["nostril"]; y, z = n[1], n[2]; hit = lambda v, w: (skin(c, face, (0, s * v, w), 0, .78, .4), s * v, w); f = hit(y, z)[0]
        face = union(face, c.blob((f - .026, s * (y + .003), z), (.030, .034, .028)), .035); f = hit(y, z)[0]; tip = np.radians(30) * s
        face = groove(c, face, [hit(*q) for q in bend([(y - .022, z + .020), (y, z + .026), (y + .013, z + .025), (y + .021, z + .019)])], .0022, .021)
        face = cut(face, c.blob((f - .006, s * y, z), (.034, .0175, .0100), [[1, 0, 0], [0, np.cos(tip), np.sin(tip)], [0, -np.sin(tip), np.cos(tip)]]), .008)
        face = cut(face, limb(c, [hit(y + .012, z + .007), hit(y + .019, z + .009)], [.0045, .0012], .004), .006)
    top = at["nostril"][2] - .040; hit = lambda y, z: (skin(c, face, (0, y, z), 0, .78, .4), y, z)
    for s in (1, -1):
        face = groove(c, face, [hit(*q) for q in bend([(s * .042, top + .024), (s * .026, top + .010), (s * .010, top - .003), (0, top - .022)])], .0021, .021)      # the nose runs down in a V
    face = cut(face, limb(c, [hit(0, top), hit(0, (top + mid) / 2), hit(0, mid + .014), (hit(0, mid + .014)[0], 0, mid - .002)], [.0025, .0050, .0085, .0105], .008), .013)      # from there to the cleft of the lip
    for s in (1, -1):
        # the eye: a soft mound, a ball in it, two thick lids round an almond, and a fold over the upper one
        e = np.array(EYE["at"]) * (1, s, 1); T = EYE["turn"][s]; r = EYE["ball"]; ahead = 1 if T[0][0] > 0 else -1
        q = np.stack(np.broadcast_arrays(c.x - e[0], c.y - e[1], c.z - e[2])); a, b, o = np.einsum("ij,jabc->iabc", T.astype(np.float32), q); fwd = a * ahead; far = np.sqrt(a * a + b * b + o * o)
        put = lambda u, v, w: e + T.T @ np.array([ahead * u, v, w])
        face = union(face, c.blob(put(-.002, .000, -.004), (.070, .056, .034), T), .040)                                                  # the socket stands out a little
        face = union(face, c.blob(put(-.004, .022, -.004), (.064, .040, .040), T), .026)                                                  # the upper lid: a soft, heavy pad
        face = union(face, np.maximum(far - (r + .0070), -o), .016)                                                                       # the lids lie on the ball
        for line, thick, soft in (([(.060, -.004), (.050, .028), (.018, .051), (-.024, .052), (-.062, .024)], .0044, .014), ([(.036, -.036), (.004, -.043), (-.034, -.031)], .0018, .014)):
            face = groove(c, face, [onto(c, face, put(u, v, .0), T[2]) for u, v in bend(line)], thick, soft)      # the fold over the pad, the bag under the lower lid
        t = np.clip(fwd / .040, -1, 1); arc = np.clip(1 - t * t, 0, 1); tilt = -.002 - .14 * fwd
        almond = np.maximum(np.maximum(b - (tilt + .0130 * arc ** .7), (tilt - .0165 * arc ** .6) - b), np.abs(fwd) - .040); face = cut(face, np.maximum(np.maximum(almond, r * .25 - o), far - .080), .0060)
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


def main():
    step = float(sys.argv[1]) if len(sys.argv) > 1 else .004
    c, f, at, alone = build(step); e = eyes(at); p = measures()
    v, t, n, _ = measure.marching_cubes(f, 0, spacing=(step,) * 3)
    v += LO; v = soften(v, t, np.array([p["torso_x"][0], 0, .55])).astype(np.float32); proud = np.where((np.abs(v[:, 0] - p["ear"][0]) < .13) & (v[:, 2] > p["ear"][2] - .12), map_coordinates(alone, ((v - LO) / step).T, order=1), -.05)      # how far an ear stands out of the head
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez(OUT / "form.npz", v=v.astype(np.float32), t=t.astype(np.int32), n=n.astype(np.float32), step=step, eye=np.array(e["at"]), ball=e["ball"], ear=p["ear"], proud=proud.astype(np.float32), spots=np.array([at[k] for k in ("eye", "nostril", "corner", "middle")]))
    print("points", len(v), "faces", len(t), "from", v.min(0).round(3), "to", v.max(0).round(3))


if __name__ == "__main__":
    main()
