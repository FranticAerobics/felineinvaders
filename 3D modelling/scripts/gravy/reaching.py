"""Gravy up on his hind legs, the front feet on the edge of a table: the same head on a body of its own, modelled the way he stands there. GRAVY=reaching before any script builds this one: raw/reaching, gravy-reaching.blend.

His head stays where form.py puts it; the floor is at FLOOR. The numbers come out of the picture where he leans on the captain: points on his face say where that lens stood, and through it his outline was read off, row by row. There he holds his head 19 degrees higher.
EDGE is the near edge of the table top, along x and in height, in the same room as his head (FLOOR is the ground). In gravy-reaching.blend he stands on 0, there the top is TABLE high. His front feet are flat underneath and lie on it.
"""
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
import feet
from form import FLOOR, bend, cut, limb, load, smooth, union
from sitting import egg

EDGE = (.655, .310)                                                     # where a set puts the edge of its table, bar or crate: from here on, away from him, the top may be as deep as it likes
TABLE = EDGE[1] - FLOOR                                                 # and so high it is above the ground he stands on
# the trunk, one long pear that leans forward, in slices from the ground up: height, where the back is, where the belly is, how far forward it is widest, half its width there
PEAR = np.array([(-.315, -.290, -.130, -.22, .050), (-.27, -.325, -.055, -.22, .130), (-.22, -.366, .004, -.22, .188), (-.17, -.424, .066, -.21, .232), (-.10, -.476, .155, -.19, .266), (-.03, -.490, .238, -.15, .283), (.05, -.493, .313, -.11, .290), (.12, -.479, .371, -.07, .284),
                 (.18, -.462, .421, -.03, .278), (.25, -.428, .464, .02, .277), (.32, -.386, .495, .06, .279), (.39, -.318, .514, .11, .276), (.45, -.250, .521, .15, .266), (.52, -.143, .521, .19, .252), (.58, -.050, .519, .22, .241), (.612, -.012, .534, .23, .236), (.635, .012, .562, .24, .231), (.655, .029, .600, .245, .227), (.68, .052, .640, .25, .223), (.72, .083, .640, .265, .217), (.76, .114, .480, .275, .213),
                 (.83, .160, .456, .29, .206), (.90, .206, .430, .305, .195), (.96, .252, .42, .325, .158), (1.00, .290, .40, .345, .090)])      # from the chest one line goes up to the jaw: his throat is as deep as his head is long
FRONT = {1: dict(x=EDGE[0] + .020, y=.158, turn=.12), -1: dict(x=EDGE[0] + .038, y=.150, turn=.03)}      # where the wrists come over the edge, his left and his right
HIND = {1: dict(x=-.070, y=.150, turn=.12), -1: dict(x=-.125, y=.146, turn=.20)}                         # where he stands on the balls of his hind feet, one a little ahead


def pear(c):
    """The trunk: every slice an egg. Nearly a distance."""
    h = np.arange(PEAR[0, 0] - .1, PEAR[-1, 0] + .1, .002); rows = [gaussian_filter(PchipInterpolator(PEAR[:, 0], PEAR[:, k])(np.clip(h, PEAR[0, 0], PEAR[-1, 0])), 9, mode="nearest") for k in (1, 2, 3, 4)]      # stroked once more from end to end, or the slices would show as rings
    back, front, mid, wide = (np.interp(c.z, h, q).astype(np.float32) for q in rows); o = c.x - mid; u = np.where(o > 0, o / (front - mid), o / (back - mid)); v = np.abs(c.y) / wide; k = 2.08 + .50 * (o > 0) * smooth((.62 - c.z) / .12) * smooth((c.z + .20) / .15); r = (u ** k + v ** k + 1e-9) ** (1 / k)      # chest and belly are one heavy bulge, blunter than his back
    return np.maximum((r - 1) * np.minimum(wide, np.where(o > 0, front - mid, mid - back)), np.maximum(PEAR[0, 0] - c.z, c.z - PEAR[-1, 0]))


def thigh(c, s):
    """The haunch: it carries all of him, so it is the biggest muscle he has, from the hip forward and down to the knee under the belly."""
    return egg(c, (-.114, s * .178, -.022), (.194, .155, .207), -.44, 2.35)


def shank(c, s):
    """From the knee back and down to the heel, a thick drumstick, and then forward again to the ball of the foot: the heel is off the ground."""
    q = HIND[s]; t = q["turn"]; x, y = q["x"] - .121 * np.cos(t), q["y"] - .121 * np.sin(t); line = bend([(-.140, s * .160, -.180, .142), (.5 * (x - .125), s * .5 * (y + .160), -.265, .108), (x + .002, s * (y + .004), -.345, .072), (x, s * y, FLOOR + .142, .060)], 22); return limb(c, line[:, :3], line[:, 3], .01)


def paw(c, s):
    """The hind foot: a broad wedge from the heel, high up, down to the ball, and three toes flat on the ground. How it sees the clay, and what it is made of (feet.py)."""
    return feet.Stood(c, HIND[s], s, FLOOR), dict(heel=lambda k: limb(k, [(-.122, 0, .140), (-.055, 0, .080), (-.002, 0, .048)], [.058, .050, .044], .02, (1, .98, 1)), root=.000, long=.126, out=.80, split=.54, fat=1.16, up=(-.82, 0, .57), high=.24, seed=51 + s)


def arm(c, s):
    """The front leg: down from the shoulder to the elbow, and from there forward and up over the edge."""
    q = FRONT[s]; x, y = q["x"], q["y"]; line = bend([(.290, s * .168, .350, .120), (.378, s * .194, .290, .094), (.476, s * .192, .294, .070), (x - .078, s * (y + .010), .324, .050), (x - .004, s * y, EDGE[1] + .037, .038), (x + .042, s * y, EDGE[1] + .020, .029)], 34); return limb(c, line[:, :3], line[:, 3], .01)


def hand(c, s):
    """And the front foot, flat on the table, the toes over the edge and spread a little."""
    q = FRONT[s]; return feet.Stood(c, q, s, EDGE[1]), dict(heel=lambda k: arm(feet.there(k, q, s, EDGE[1]), s), root=-.002, long=.150, out=.94 if s > 0 else .84, fat=1.17, low=.60, blunt=.80, split=.44, swell=.036, up=(-1, 0, 0), high=.10, edge=EDGE[0] - q["x"], seed=61 + s)


def paws(c):
    """All four of them, as in form.py."""
    return [hand(c, -1), hand(c, 1), paw(c, -1), paw(c, 1)]


def ahead(x, z):
    """0 behind, where the haunch runs into the rump, and 1 in front and on top, where it lies on the flank and the belly with a fold round it."""
    return smooth((x + .22 - .10 * (z + .05)) / .15)


def masses(c, p):
    """The big forms: what decides the outline. Gives the body and, apart, the head."""
    slim = 1 + .015 * smooth((.67 - c.x) / .22); head = cut(c.slim(load(c.x, c.y, c.z), slim), .62 * (c.x - .30) + .78 * (c.z - .765), .10); head = cut(head, .800 * (c.x - .256) - .600 * (c.z - .964), .035)      # from behind his ears one line runs down the neck, the skull does not stand out
    body = c.true(np.broadcast_to(pear(c), c.shape).copy())
    for s in (1, -1): body = union(body, thigh(c, s), (.120 - .095 * ahead(c.x, c.z)) * (.45 + .55 * smooth((c.z + .26) / .16)))      # behind the haunch is one with the rump; its upper edge stands out like a shoulder and catches the light, and in front there is a fold where the belly lies on it
    for s in (1, -1): body = union(body, shank(c, s), .08)
    for s in (1, -1): body = cut(body, c.cone((.150, s * .420, -.040), (.190, s * .430, .180), .112, .120), .110)      # the hollow of the flank, between the last rib and the haunch
    body = gaussian_filter(body, .008 / c.step)
    for s in (1, -1): k, q = paw(c, s); body = union(body, feet.foot(k, pitch=c.step, **q), .050)
    return body, head


def after(c, body):
    """The front legs, laid on when his face is done: they reach out in front of it. What lies on the table is flat underneath."""
    fold = .036 + .070 * smooth((c.z - .300 - .9 * np.maximum(.36 - c.x, 0)) / .10)      # from above the shoulder flows into the arm; under the elbow and behind it there is a fold
    for s in (1, -1): body = union(body, feet.under(arm(c, s), *hand(c, s)), fold)
    return np.maximum(body, np.minimum(EDGE[1] + .0005 - c.z, c.x - EDGE[0]))


def loose(v):
    """Where the clay may be a little crooked, and where not: on the table he lies flat."""
    return 1 - smooth((v[:, 0] - EDGE[0] + .07) / .05) * smooth((EDGE[1] + .14 - v[:, 2]) / .06)


COAT = np.load(Path(__file__).resolve().parent / "reaching.npz")          # which way the strokes run on him when he leans on something, read out of that same picture and laid on this form, both sides as one; where that lens saw nothing, by hand


def side(p):
    """On which side of the fold round the haunch a spot is, 1 on the haunch. It changes at once in front, and slowly behind, where there is no fold. The leg below belongs to the haunch."""
    x, y, z = p.T; c = SimpleNamespace(x=x, y=y, z=z); return np.maximum(smooth(.5 + (pear(c) - thigh(c, np.where(y < 0, -1, 1))) / (.014 + .30 * (1 - ahead(x, z)))), smooth((-.21 - z) / .07))


def there(p):
    """fur.py asks where a spot was before he was set down: he was modelled where he stands."""
    return p


def mass(p):
    """The same for the coat (fur.py): no stroke is dragged across that fold."""
    return side(p)[:, None]


def way(p):
    """Down the neck and the back, slanting over the flank, straight down the haunch to the heel; down the upper arm, round the elbow and along to the foot. On the two sides of the fold before the haunch they do not mind each other."""
    left = np.where(p[:, 1] < 0, -1, 1); q = p.copy(); q[:, 1] = np.abs(p[:, 1]); d, i = cKDTree(np.c_[COAT["at"], .07 * side(COAT["at"])]).query(np.c_[q, .07 * side(q)], k=14, workers=-1); g = np.exp(-((d - d[:, :1]) / .024) ** 2) * COAT["sure"][i]; f = (g[..., None] * COAT["way"][i]).sum(1); f = f / np.maximum(np.linalg.norm(f, axis=1), 1e-9)[:, None]; f[:, 1] *= left
    return sway(p, f)


def crease(p):
    """How near a spot is to the fold in front of the haunch, 1 in the fold itself."""
    x, y, z = p.T; c = SimpleNamespace(x=x, y=y, z=z); s = np.where(y < 0, -1, 1); return np.exp(-((thigh(c, s) - pear(c)) / .030) ** 2) * smooth((x + .06) / .08) * (np.abs(y) > .13) * (z < .16) * (z > -.30)


def sway(p, f):
    """Nobody combed him. The strokes swing to and fro as they run down, they part here and close up there, and in the fold in front of the haunch they gather in tufts. Never far enough to turn round."""
    from helpers import noise
    x, y, z = p.T; mid = np.interp(z, PEAR[:, 0], PEAR[:, 3]); out = np.c_[(x - mid) * .7, y, np.zeros(len(p))]; out /= np.maximum(np.linalg.norm(out, axis=1), 1e-9)[:, None]
    a = .14 * noise(p * (1, 1, .6), .26, 171, 2) + .12 * np.tanh(3.5 * noise(p * (1, 1, .35), .15, 172, 2)); a = a * np.interp(z, [.62, .76], [1, 0]) * (1 - .55 * smooth((x - .30) / .15)) + .40 * crease(p) * np.sin((z + .4 * x) * 105 + 2.2 * noise(p, .09, 173)); f = f * np.cos(a)[:, None] + np.cross(out, f) * np.sin(a)[:, None]
    return f / np.maximum(np.linalg.norm(f, axis=1), 1e-9)[:, None]


def leg(p):
    """Above zero where the clay is dark and rubbed smooth: the hind legs from above the heel down, and the front legs from a good third of the forearm on, never the same on both sides. The breast between them stays rust."""
    x, y, z = p.T; left = y > 0; hind = np.where(left, -.358, -.340) - z; fore = .97 * (x - np.where(left, .565, .580)) + .25 * (z - .33).clip(-.1, .06) - .4 * smooth((z - .43) / .07); c = feet.Spots(None, x, y, z); fore = fore - 4 * np.maximum(np.minimum(arm(c, 1), arm(c, -1)) - .020, 0) * smooth((.60 - x) / .05); return np.where((x > .42) & (z > .10) & (z < .60), np.maximum(fore, -.3), np.where(z < 0, np.maximum(hind, -1.), -1.))


def stroked(p):
    """Where a spot of his front legs would be if he stood on them: they were stroked lengthwise, and here that is along to the table."""
    x, y, z = p.T; return np.where(((leg(p) > -.12) & (x > .42))[:, None], np.c_[z, y, .9 - x], p)


def under(p):
    """1 where he touches something, the ground or the table: nothing grows there. And along the upper edge of each haunch, where it stands out most, a thumb rubbed half of the strokes away, as on his picture."""
    from helpers import noise, ramp
    x, y, z = p.T; left = np.where(y < 0, -1, 1); c = SimpleNamespace(x=x, y=y, z=z); out = pear(c) - thigh(c, left); rubbed = np.where(y > 0, .74, .56) * np.exp(-((out - .017) / .015) ** 2) * ramp(-.25, -.15, x) * ramp(.055, .015, x) * ramp(.03, .09, z) * (np.abs(y) > .15)
    return np.maximum.reduce([ramp(.014, .004, z - FLOOR), ramp(.012, .003, np.abs(z - EDGE[1])) * ramp(-.012, -.002, x - EDGE[0]), (rubbed * (1 + .5 * noise(p, .05, 174))).clip(0, .8)])


def strokes(p, long, wide, head):
    """On the body they are a little longer than when he stands on all fours, shorter over the haunch and along the front legs, and longest where they gather in the fold."""
    from helpers import ramp
    x, y, z = p.T; low = ramp(.22, .02, z) * ramp(.10, -.05, x); fore = ramp(.36, .48, x) * ramp(.46, .36, z); return long + (1 - head) * (.012 - .010 * low - .002 * fore + .014 * crease(p)), wide, head


def head(p):
    """How much of a head a spot is: finer strokes there."""
    from helpers import ramp
    return ramp(.16, .32, p[:, 0] + .35 * (p[:, 2] - .8)) * ramp(.60, .72, p[:, 2])


def grazed(p):
    """The legs are rubbed smooth, a scratch there is rare."""
    from helpers import ramp
    return ramp(.004, .03, leg(p)) * .05


SHIN = (138, 100, 72), (151, 113, 86)             # the dark clay of his legs and of his feet: one clay, the same as when he stands


def pale(p):
    """Where the clay is a little paler, and where the light of years has bleached it: under the chin, down the breast and the belly; along the back."""
    from helpers import noise, ramp
    x, y, z = p.T; mid = np.interp(z, PEAR[:, 0], PEAR[:, 3]); front = np.interp(z, PEAR[:, 0], PEAR[:, 2]); return .35 * ramp(.86, .74, z) * ramp(.36, .46, x) + .35 * ramp(-.16, -.05, x - front) * ramp(.16, .06, np.abs(y)) * ramp(.66, .56, z), ramp(.05, .40, z) * ramp(.16, .02, np.abs(y) + .05 * noise(p, .16, 110)) * (1 - ramp(.2, .4, x)) * (x < mid)


def breath(p):
    """Where he breathes: the flanks and the belly, behind the elbows."""
    x, y, z = p.T; return np.exp(-((x + .02) / .23) ** 2 - ((z - .17) / .20) ** 2) * smooth((z + .16) / .16)
