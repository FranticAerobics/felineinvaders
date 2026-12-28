"""Gravy asleep, flat out on the ground: the same head on a body of its own, like sitting.py. GRAVY=lying before any script builds this one: raw/lying, gravy-lying.blend.

His head stays where form.py puts it, so everything that is measured on it fits. Asleep it is tipped down, turned to his right and leaned over on his left cheek; so here the room is tilted round him instead (bodies.py, TILT), and actor.py sets him down level when he is finished. Nothing of him is bent.
All numbers in this file are in that room: x forward along his back, y to his left, z up from the floor. They come out of the picture where he sleeps: the camera that is solved for his head sees his back, his haunch and his paws too.
"""
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
import feet
from bodies import TILT, back, upright
from form import Clay, bend, cut, limb, load, smooth, union
from sitting import egg

# the trunk, a long loaf, in slices from the tail to the nape: where, how high the back is, how deep it goes (below 0: that much is pressed flat), half its width, and how high it is widest
LOAF = np.array([(-.710, .203, .201, .001, .202), (-.700, .327, .125, .107, .202), (-.680, .409, .075, .177, .202), (-.650, .474, .038, .232, .202), (-.620, .500, .022, .259, .202), (-.590, .520, .015, .268, .202), (-.500, .575, -.010, .296, .200), (-.380, .604, -.022, .306, .195), (-.240, .614, -.026, .312, .190), (-.100, .598, -.026, .310, .190),
                 (.030, .566, -.025, .295, .200), (.160, .540, -.022, .270, .205), (.250, .496, -.018, .243, .215), (.340, .438, -.010, .222, .220), (.420, .404, .006, .206, .225), (.500, .384, .036, .182, .225), (.580, .335, .095, .140, .225), (.640, .230, .225, .001, .228)])
FRONT = {-1: dict(elbow=(.095, .226), wrist=(.372, .254), turn=.10), 1: dict(elbow=(.120, .236), wrist=(.440, .128), turn=-.42)}      # his right front leg lies straight beside his chin, the left one inwards: his cheek rests on that paw
HIND = {-1: dict(x=-.375, y=.292, turn=.03), 1: dict(x=-.400, y=.300, turn=.15)}


class Room:
    """The same clay, seen from the room he lies in."""
    def __init__(self, at, step=.002): self.x, self.y, self.z = (np.asarray(q, np.float32) for q in at); self.step = step; self.cone, self.blob = (lambda *q: Clay.cone(self, *q)), (lambda *q: Clay.blob(self, *q))


def loaf(k):
    """The trunk: heavy, so it is widest low down and the belly lies flat; between thigh and elbow, and behind the forearm, it is tucked in underneath, where his shadows lie; round above. Towards the head it leans over with the neck. Nearly a distance."""
    x = np.clip(k.x, LOAF[0, 0], LOAF[-1, 0]); g = lambda q: np.asarray(PchipInterpolator(LOAF[:, 0], q)(x), np.float32); wide, up, low, mid = (np.sqrt(np.maximum(g(q ** 2), 1e-7)) for q in (LOAF[:, 3], LOAF[:, 1] - LOAF[:, 4], LOAF[:, 4] - LOAF[:, 2], LOAF[:, 4])); mid = mid.astype(np.float32)
    over = k.z - mid; y = k.y + .28 * smooth((k.x - .12) / .40) * (.42 - k.z); low_ = smooth(.5 - over / .10); v = np.where(over > 0, over / up, over / low); u = np.abs(y) / wide; tuck = smooth((k.x + .43) / .13) * smooth((.44 - k.x) / .16); p = 2.15 + (.35 - (.65 + .25 * smooth((k.x - .10) / .12)) * tuck) * low_; r = (u ** p + np.abs(v) ** p + 1e-9) ** (1 / p)
    return np.maximum((r - 1) * np.minimum(wide, up + (low - up) * low_), np.maximum(LOAF[0, 0] - k.x, k.x - LOAF[-1, 0]))


def haunch(k, s):
    """The thigh, one big soft ball low at his side, the knee tucked in."""
    return egg(k, (-.436, s * .230, .230), (.200, .160, .208), .24, 2.35)


def ahead(x, z):
    """1 on the front edge of the thigh, where a fold parts it from his side; behind, the two run into each other."""
    return smooth((.95 * (x + .442) - .10 * (z - .238) + .06) / .17)


def rump(k, s):
    """What he sits on otherwise. Lying it is a round end, and nothing between it and the thigh."""
    return egg(k, (-.512, s * .120, .216), (.196, .200, .192), .34, 2.)


def arm(k, s):
    """Shoulder and upper arm: down and back from the neck to the elbow."""
    q = FRONT[s]; x, y = q["elbow"]; line = bend([(.250, s * .118, .318, .150), (.190, s * .168, .226, .134), (x + .045, s * (y - .008), .112, .108)], 12); return limb(k, line[:, :3], line[:, 3], .01, (1, .92, 1))


def behind_arm(x, z):
    """1 on the edge of the upper arm that lies against his side."""
    return smooth((.20 - x + .35 * (.2 - z)) / .14)


def forearm(k, s):
    """It lies on the floor from the elbow to the wrist, and thins out."""
    q = FRONT[s]; (x, y), (u, w) = q["elbow"], q["wrist"]; line = bend([(x + .012, s * y, .066, .070), ((x + u) / 2, s * (y + w) / 2, .068, .063), (u, s * w, .050, .0480)], 12); return limb(k, line[:, :3], line[:, 3], .01)


def fore(k, s):
    """A front foot at the end of the forearm: how it sees the clay, and what it is made of (feet.py)."""
    q = FRONT[s]; at = dict(x=q["wrist"][0], y=q["wrist"][1], turn=q["turn"]); return feet.Stood(k, at, s, 0.), dict(heel=lambda q: forearm(feet.there(q, at, s, 0.), s), root=.012, long=.140, out=.44, split=.58, fat=1.04, blunt=.45, up=(-1, 0, 0), high=.13, seed=61 + s)


def hind(k, s):
    """A hind foot, flat on the floor from the heel to the toes, the thigh on top of it."""
    return feet.Stood(k, HIND[s], s, 0.), dict(heel=lambda q: q.cone((-.154, 0, .039), (-.010, 0, .049), .041, .052, (1, 1.08, 1)), root=.010, long=.160, out=.45, split=.60, fat=1.04, blunt=.50, up=(-1, 0, 0), high=.24, nail=.0012, seed=71 + s)


def paws(c):
    """All four of them, as in form.py."""
    k = Room(upright(c.x, c.y, c.z)); return [fore(k, -1), fore(k, 1), hind(k, -1), hind(k, 1)]


def hand(k, s): k, q = fore(k, s); return feet.foot(k, **q)


def paw(k, s): k, q = hind(k, s); return feet.foot(k, **q)


def masses(c, p):
    """The big forms: what decides the outline. Gives trunk and neck and, apart, the head. Haunches, arms and paws come at the end (after)."""
    slim = 1 + .015 * smooth((.67 - c.x) / .22); head = cut(c.slim(load(c.x, c.y, c.z), slim), .62 * (c.x - .30) + .78 * (c.z - .765), .10); head = cut(head, .783 * (c.x - .256) - .622 * (c.z - .964), .035)
    k = Room(upright(c.x, c.y, c.z), c.step); c.trunk = c.true(loaf(k)); c.skull = head; return c.trunk, head


def weight(c, k):
    """A sleeping head is heavy, and clay gives: his chin is flat on the floor, and what was pressed away there stands out round it as a low roll, wider up the cheeks. In front, where his lips meet, nothing swells, or they would grow together. Behind the chin there is no notch: it goes over into the throat in one soft line."""
    lips = smooth((.655 - c.x) / .110); over = np.maximum(k.z - .006, 0); notch = ((k.x - .575) / .050) ** 2 + ((k.y + .090) / .085) ** 2 + ((k.z - .025) / .045) ** 2
    return smooth((k.x - .40) / .10) * lips * (.0060 * np.exp(-(over / .016) ** 2) + .0060 * np.exp(-(over / .055) ** 2)) + .014 * np.exp(-notch)


def after(c, body):
    """Haunches, arms and paws grow out of the trunk softly, and only touch his face."""
    k = Room(upright(c.x, c.y, c.z), c.step); all_ = c.trunk; body = body - weight(c, k); body = c.blunt(body, back((.640, -.026, .018)), .055, .0080)      # and at the corner of the jaw a thumb rubbed the edge off
    all_ = union(all_, egg(k, (-.545, 0, .232), (.212, .250, .202), .34, 2.), .10)
    for s in (1, -1): all_ = union(all_, rump(k, s), .10)
    fold = lambda a, b, much: .011 * much * np.exp(-((a - b) / .011) ** 2)      # a finger went once down the fold, so that the thigh and the elbow stand out over his side
    for s in (1, -1): q = ahead(k.x, k.z); a = haunch(k, s); all_ = union(all_, a, .16 - .138 * q) + fold(a, all_, smooth(2 * q - 1))
    for s in (1, -1): q = behind_arm(k.x, k.z); a = arm(k, s); all_ = union(all_, a, .13 - .100 * q) + fold(a, all_, .8 * smooth(2 * q - 1) * smooth((.30 - k.z) / .10))
    behind = smooth((-.50 - k.x) / .10); all_ = gaussian_filter(all_, .006 / c.step); all_ = all_ + (gaussian_filter(all_, .024 / c.step) - all_) * behind      # a thumb went over his rump: no rim where one mass begins
    limbs = np.full_like(all_, 9.)
    for s in (1, -1):
        low = cut(feet.under(forearm(k, s), *fore(k, s)), np.minimum(body, c.skull) - .012 + .2 * smooth((.27 - k.x) / .08), .006); limbs = np.minimum(limbs, low)      # his cheek lies on the paw and presses a dent into it, but they are two pieces of clay: a hair of air between them, so that he can lift his head
        all_ = union(all_, low, .022); all_ = union(all_, paw(k, s), .014)
    all_ = union(all_, k.cone((-.690, 0, .190), (-.722, 0, .158), .085, .058), .090)      # the stub where other animals have a tail
    c.rest = all_; free = smooth((.050 - limbs) / .040) * smooth((k.x - .25) / .05); return cut(union(body, all_, .008 - .0075 * free), .0005 + k.z, .012)                   # where he lies on it the clay is pressed, not cut


def there(p):
    """Spots on him, in his room."""
    return np.stack(upright(*np.asarray(p, float).T), 1)


def apart(p):
    """1 on his front legs: they lie beside his chin and under his cheek, and are no part of his face."""
    from helpers import ramp
    k = Room(there(p).T); return ramp(.014, .005, np.minimum.reduce([w(k, s) for s in (1, -1) for w in (arm, forearm, hand)]))


def out_of(q):
    """Straight away from the middle of the trunk, seen in the room."""
    o = np.c_[np.zeros(len(q)), q[:, 1], q[:, 2] - .20]; return o / np.maximum(np.linalg.norm(o, axis=1), 1e-3)[:, None]


SPOTS = Path(__file__).resolve().parent / "lying.npz"                      # which way the strokes run on him when he sleeps, read out of that picture through its camera (likeness/asleep.py), in the room; what he shows of his right side holds for the left one too
COAT = dict(np.load(SPOTS)) if SPOTS.exists() else None
BACK = np.array(TILT["lying"][0])                                         # from his head to the room; the other way round it is turned over


def mass(q):
    """Which piece of clay a spot is on: his thigh, his upper arm, his forearm. It changes at once where a fold parts them, and slowly where they run into each other, and so do the strokes."""
    k = Room(q.T); s = np.where(q[:, 1] < 0, -1, 1); a, h = loaf(k), haunch(k, s); u, f = (np.where(s < 0, g(-1), g(1)) for g in (lambda s: arm(k, s), lambda s: np.minimum(forearm(k, s), hand(k, s)))); on = lambda d, w: smooth(.5 + d / w)
    return np.c_[on(a - h, .007 + .30 * (1 - ahead(k.x, k.z))), on(a - u, .007 + .22 * (1 - behind_arm(k.x, k.z))), on(np.minimum(a, u + .02) - f, .030)]


def same(a, b):
    """How much two spots have to do with each other: next to nothing across a fold."""
    return np.exp(-(((a - b) / .30) ** 2).sum(-1))


def lower(q, of):
    """Low down on his legs, where a picture shows little: there the strokes run side by side and never all to one spot, or it looks like a star. Over the haunch down to the foot, each a little less steep than the one behind it, and straight down at the back. The upper arm slants back; at the elbow they turn, a row of them straight down, and lie forward along the forearm. And how much this counts at every spot."""
    x, y, z = q.T; s = np.where(y < 0, -1, 1); t = np.radians(6 + 44 * np.clip((x + .64) / .40, -.5, 1)); f = np.c_[-np.sin(t), 0 * x, -np.cos(t)]; much = smooth((.30 - z) / .13) * smooth((-.20 - x) / .06) * np.maximum(smooth(2 * of[:, 0]), smooth((-.50 - x) / .08)) * smooth((np.abs(y) - .06) / .08)
    for k in (1, -1):
        e, w = (np.array((a, k * b)) for a, b in (FRONT[k]["elbow"], FRONT[k]["wrist"])); on = (w - e) / np.linalg.norm(w - e); u = (q[:, :2] - e) @ on; past = smooth(.5 + (.635 * (u + .020) - .773 * (z - .020)) / .06)      # past the elbow or not: the line falls from the armpit to where it rests
        t = np.radians(-30 + past * (80 + 34 * smooth((u - .02) / .14))); g = np.c_[np.sin(t) * on[0], np.sin(t) * on[1], -np.cos(t)]; w_ = np.maximum(smooth(2 * of[:, 1]) * smooth((.23 - z) / .09) * smooth((.24 - x) / .06), smooth(2 * of[:, 2])) * (s == k); f, much = np.where((w_ > much)[:, None], g, f), np.maximum(w_, much)
    return f, much[:, None]


def way(p):
    """Level along the back and the side, in an arc over the haunch and down to the foot, down the shoulder, and forward on the arm."""
    q = there(p); of = mass(q); d, i = cKDTree(COAT["at"]).query(q, k=24, workers=-1); g = np.exp(-((d - d[:, :1]) / .020) ** 2) * (COAT["sure"][i] + .02) * (same(COAT["mass"][i], of[:, None]) + 1e-4); f = (g[..., None] * COAT["way"][i]).sum(1)
    unit = lambda f: f / np.maximum(np.linalg.norm(f, axis=1), 1e-9)[:, None]; g, much = lower(q, of); f = unit(unit(f) * (1 - much) + g * much); return sway(q, f) @ BACK


def crease(q):
    """How near a spot is to the fold in front of the haunch, and to the one behind the shoulder. 1 is in the fold itself."""
    k = Room(q.T); x, y, _ = q.T; a = loaf(k); s = np.where(y < 0, -1, 1); arms = np.where(y < 0, arm(k, -1), arm(k, 1)); return np.maximum(np.exp(-((haunch(k, s) - a) / .030) ** 2) * smooth((x + .36) / .08), .7 * np.exp(-((arms - a) / .024) ** 2) * smooth((.16 - x) / .10)) * (np.abs(y) > .14)


def sway(q, f):
    """Nobody combed him. The strokes swing to and fro as they run, they part here and close up there, and in the folds they gather in tufts. Never far enough to turn round."""
    from helpers import noise
    x, y, z = q.T; o = out_of(q); a = .20 * noise(q * (.7, 1, 1), .24, 171, 2) + .20 * np.tanh(3.5 * noise(q * (.45, 1, 1), .13, 172, 2)); a = a * (1 - smooth((x - .30) / .12)) + .16 * crease(q) * np.sin((x - .5 * z) * 100 + 2.2 * noise(q, .09, 173)); f = f * np.cos(a)[:, None] + np.cross(o, f) * np.sin(a)[:, None]; return f / np.maximum(np.linalg.norm(f, axis=1), 1e-9)[:, None]


def leg(p):
    """Above zero where the clay is dark and rubbed smooth: the front legs from the middle of the forearm on, one earlier than the other, and the hind feet right up to the thigh that lies on them. The rust ends at the fold there: no tongue of it runs out over the toes."""
    k = Room(there(p).T); out = np.full(len(k.x), -1.); trunk = loaf(k)
    for s, at in ((1, .245), (-1, .268)):
        q = FRONT[s]; mine = np.minimum(forearm(k, s), hand(k, s)); rest = np.minimum(trunk, arm(k, s)); far = smooth((rest - mine + .016) / .024) * (mine < .020) * (k.y * s > .02); along = k.x + .35 * (k.z - .06) - at; out = np.where(far > 0, np.maximum(out, along - .6 * (1 - far)), out)      # it fades towards the fold: where it ended at once there was a line like a crack in the clay
    for s in (1, -1): mine = paw(k, s); near = mine < .03; out = np.where(near & (k.y * s > 0), np.maximum(out, (lambda q, toes: 2.5 * q + (.030 + .035 * toes) * smooth(q / .008) - .070 * toes * smooth(-q / .002))(np.minimum.reduce([trunk, rump(k, s), haunch(k, s)]) - mine, smooth((k.x + .43) / .05)).clip(-.3, .3) - .4 * smooth((mine - .008) / .020)), out)
    return out


def stroked(p):
    """Where a spot of his legs would be if he stood: they were stroked lengthwise, and here that is along the ground."""
    x, y, z = there(p).T; return np.where((leg(p) > -.15)[:, None], np.c_[z, y, -.3 - x], p)


def under(p):
    """1 where he touches the ground, and on his cheek where it lies on a paw: nothing grows there. The coat of the belly and of the elbows goes all the way down."""
    from helpers import ramp
    q = there(p); k = Room(q.T); low = np.minimum.reduce([w(k, s) for s in (1, -1) for w in (forearm, hand)]); return np.maximum(ramp(.012, .003, q[:, 2]), ramp(.024, .017, low) * ramp(.006, .009, low) * ramp(.29, .33, q[:, 0]))


def strokes(p, long, wide, head):
    """Long ones on the back and the side, shorter ones on the shoulder and close together in the folds."""
    from helpers import ramp
    q = there(p); x, y, z = q.T; body = 1 - head; thigh = mass(q)[:, 0] * smooth((x + .72) / .12); arms = np.exp(-(((x - .16) / .14) ** 2 + ((z - .20) / .16) ** 2)) * (np.abs(y) > .12); return long + body * (-.006 - .020 * crease(q) - .012 * arms - .010 * thigh), wide - .0008 * body * arms, np.maximum(head, .16 + .24 * arms)


def head(p):
    """How much of a head a spot is: finer strokes there."""
    from helpers import ramp
    return ramp(.16, .32, p[:, 0] + .35 * (p[:, 2] - .8)) * ramp(.56, .66, p[:, 2]) * (1 - apart(p))


def grazed(p):
    """The legs are rubbed smooth, a scratch there is rare."""
    from helpers import ramp
    return ramp(.004, .03, leg(p)) * .05


SHIN = (138, 100, 72), (151, 113, 86)            # the dark clay of his legs and of his feet, as when he sits


def pale(p):
    """Where the clay is a little paler, and where the light of years has bleached it: under the chin; along the back."""
    from helpers import noise, ramp
    x, y, z = there(p).T; return .30 * ramp(.86, .74, p[:, 2]) * ramp(.36, .46, p[:, 0]) * (1 - apart(p)), ramp(.36, .56, z) * ramp(.22, .04, np.abs(y) + .05 * noise(p, .16, 110)) * (1 - ramp(.2, .4, x))


def breath(p):
    """How much a spot moves when he breathes: his side, between the haunch and the shoulder, and none of it on the ground."""
    from helpers import ramp
    x, y, z = there(p).T; return np.exp(-(((x + .10) / .24) ** 2 + ((z - .36) / .24) ** 2)) * ramp(.05, .20, z)
