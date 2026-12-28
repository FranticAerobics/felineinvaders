"""Gravy sitting on his haunches: the same head on a body of its own. Clay animators do the same, they swap the body. Bending the standing one drags the coat round the hip into a swirl.

His head stays where form.py puts it, so everything that is measured on it fits; the floor is at FLOOR. GRAVY=sitting before any script builds this one: raw/sitting, gravy-sitting.blend.
The numbers come out of his pictures: the cameras that are solved for his head see his body too, and where his toes, his heels and his outline lie in four of them says where they are in the room.
"""
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.spatial import cKDTree
import feet
from form import FLOOR, Clay, bend, cut, limb, load, smooth, union

# the trunk, a pear, in slices from the ground up: height, where the back is, where the chest is, how far forward it is widest, half its width there
PEAR = np.array([(-.14, -.23, -.15, -.19, .060), (-.09, -.290, -.120, -.19, .130), (-.04, -.352, -.020, -.17, .190), (.02, -.398, .075, -.15, .230), (.09, -.431, .166, -.12, .240), (.18, -.440, .275, -.09, .251), (.27, -.433, .368, -.05, .259), (.36, -.409, .434, -.05, .272),
                 (.44, -.380, .474, -.02, .283), (.51, -.327, .492, .04, .272), (.575, -.247, .502, .110, .253), (.62, -.168, .505, .160, .236), (.660, -.085, .500, .196, .222), (.70, -.005, .490, .222, .215), (.75, .066, .480, .245, .211), (.82, .130, .460, .27, .210), (.90, .192, .430, .29, .197), (.96, .250, .42, .315, .160), (1.00, .290, .40, .335, .090)])
RISE = np.linspace(PEAR[0, 0], PEAR[-1, 0], 1200); LINE = [gaussian_filter1d(PchipInterpolator(PEAR[:, 0], PEAR[:, k])(RISE), .026 / (RISE[1] - RISE[0]), mode="nearest") for k in (1, 2, 3, 4)]      # one line through the slices, smoothed: every slice would show as a ring round his neck
FRONT = {1: dict(x=.288, y=.144, turn=.27), -1: dict(x=.302, y=.146, turn=.20)}      # where the front legs stand, his left and his right, and how far the feet turn out: he never sits down the same way on both sides
HIND = {1: dict(x=-.040, y=.250, turn=.17), -1: dict(x=-.026, y=.254, turn=.31)}


def pear(c):
    """The trunk: every slice an egg, blunter in front than behind. Nearly a distance."""
    back, front, mid, wide = (np.interp(c.z, RISE, k).astype(np.float32) for k in LINE); o = c.x - mid; u = np.where(o > 0, o / (front - mid), o / (back - mid)); v = np.abs(c.y) / wide; r = (u ** 2.08 + v ** 2.08 + 1e-9) ** (1 / 2.08)
    return np.maximum((r - 1) * np.minimum(wide, np.where(o > 0, front - mid, mid - back)), np.maximum(PEAR[0, 0] - c.z, c.z - PEAR[-1, 0]))


def egg(c, at, r, lean, p=2.5):
    """A big soft egg that leans forward, flatter on its sides than a ball: a thigh is pressed against the belly, it is not a balloon."""
    a, b = c.x - at[0], c.z - at[2]; q = [np.abs(z / w) for z, w in zip((np.cos(lean) * a - np.sin(lean) * b, c.y - at[1], np.sin(lean) * a + np.cos(lean) * b), r)]; k = sum(z ** p for z in q) ** (1 / p); g = np.sqrt(sum((z ** (p - 1) / w) ** 2 for z, w in zip(q, r))) * np.maximum(k, .2) ** (1 - p)
    return ((k - 1) / np.maximum(g, 1e-3)).astype(np.float32)


def arm(c, s, low=0):
    """A front leg, flowing out of the shoulder in one line and straight down into the floor, as thick at the wrist as above it. low: only so much of its lower end."""
    q = FRONT[s]; x, y = q["x"], q["y"]; line = bend([(.262, s * .176, .44, .112), (x - .030, s * (y + .012), .27, .082), (x - .027, s * (y + .003), .15, .0600), (x - .010, s * y, .05, .0505), (x + .002, s * y, FLOOR - .02, .0490)], 24)[-low:]; return limb(c, line[:, :3], line[:, 3], .008)


def paws(c):
    """His feet as in form.py: how each of them sees the clay, and what it is made of. The front ones stand under their legs. The hind ones lie flat from the heel to the toes, and the thighs rest on them."""
    f = lambda s: (feet.Stood(c, FRONT[s], s, FLOOR), dict(heel=lambda k: arm(feet.there(k, FRONT[s], s, FLOOR), s, 10), root=.016, long=.126, out=.95, fat=1.08, high=.16, split=.43, blunt=.20, back=(-.057, .046, .095), seed=31 + s)); h = lambda s: (feet.Stood(c, HIND[s], s, FLOOR), dict(heel=lambda k: k.cone((-.150, 0, .033), (-.010, 0, .046), .035, .049, (1, 1.12, 1)), root=.006, long=.134, out=.85, fat=1.08, split=.50, up=(-1, 0, 0), high=.24, seed=41 + s)); return [f(-1), f(1), h(-1), h(1)]


def paw(c, s):
    """A hind foot."""
    k, q = paws(c)[2 + (s > 0)]; return feet.foot(k, **q)


def thigh(c, s):
    """The haunch, the knee low and in front."""
    return egg(c, (-.150, s * .240, .184), (.180, .137, .210), .28)


def rump(c, s):
    """He sits on two of these. His weight is on them: where they meet the ground they are pressed flat and spread a little, like a bag of sand, not like a ball that touches it with its tip."""
    low = smooth((.115 - c.z) / .13); k = SimpleNamespace(x=c.x, y=s * .10 + (c.y - s * .10) / (1 + .05 * low), z=c.z + .030 * low ** 1.5 * smooth((c.x + .34) / .16)); return egg(k, (-.216, s * .160, .165), (.170, .160, .205), .10, 2.)


def free(x, z):
    """Where the haunch is a piece of its own (1, in front) and where it runs into the rump (0)."""
    return smooth((.86 * (x + .150) - .22 * (z - .184) + .10) / .17)


def masses(c, p):
    """The big forms: what decides the outline. Gives the body and, apart, the head."""
    slim = 1 + .015 * smooth((.67 - c.x) / .22); head = cut(c.slim(load(c.x, c.y, c.z), slim), .62 * (c.x - .30) + .78 * (c.z - .765), .10); head = cut(head, .783 * (c.x - .256) - .622 * (c.z - .964), .035)      # from behind his ears one line runs down the neck, the skull does not stand out
    body = c.true(np.broadcast_to(pear(c), c.shape).copy())
    for s in (1, -1): body = union(body, cut(arm(c, s), c.z - FLOOR - .085, .02), .045 + .065 * smooth((c.x - .16) / .12))      # the front legs, down to where the feet begin
    for s in (1, -1): body = union(body, rump(c, s), .09)
    for s in (1, -1): ahead = free(c.x, c.z); leg_ = thigh(c, s); fold = .019 * np.exp(-((leg_ - body) / .026) ** 2) * ahead * (s * c.y > .10) * smooth(c.z / .05); body = union(body, leg_, .185 - .171 * ahead) + fold      # behind and on top the haunch is one with the rump, in front there is a fold, pressed in with a tool: the coat covers half of it
    body = gaussian_filter(body, .007 / c.step)
    for i, (k, q) in enumerate(paws(c)): body = union(body, feet.grown(k, q) if i < 2 else feet.foot(k, pitch=c.step, **q), .008 if i < 2 else .014)
    return body, head


COAT = np.load(Path(__file__).resolve().parent / "sitting.npz")            # which way the strokes run on him when he sits, read out of seven of his pictures through their cameras and laid on this form, both sides as one


def way(p):
    """Down the neck and the back, in a wide arc over the thigh and down to the heel, straight down the chest and the arms."""
    from helpers import ramp
    side = np.where(p[:, 1] < 0, -1, 1); q = p.copy(); q[:, 1] = np.abs(p[:, 1]); d, i = cKDTree(COAT["at"]).query(q, k=14, workers=-1); g = np.exp(-((d - d[:, :1]) / .026) ** 2) * (COAT["sure"][i] + .02); f = (g[..., None] * COAT["way"][i]).sum(1); f = f / np.maximum(np.linalg.norm(f, axis=1), 1e-9)[:, None]; f[:, 1] *= side
    x, y, z = p.T; a = np.abs(y); w = np.maximum(ramp(-.18, -.32, x) * ramp(.46, .28, z), ramp(.28, .40, x) * ramp(.64, .56, z) * ramp(.23, .12, a))[:, None]; f = f * (1 - w) + w * np.c_[np.zeros(len(p)), np.where(x < 0, np.interp(z, [.02, .16, .42], [-.5, 0, 1.2]), 1.5) * y, -np.ones(len(p))]      # no camera saw his tail, and few his breast: there they hang straight down, a little apart, close in again where the rump rolls under, and never run together in a point
    f = f / np.maximum(np.linalg.norm(f, axis=1), 1e-9)[:, None]; return sway(p, f)


def crease(p):
    """How near a spot is to the fold in front of the thigh, 1 in the fold itself."""
    x, y, z = p.T; c = SimpleNamespace(x=x, y=y, z=z); s = np.where(y < 0, -1, 1); return np.exp(-((thigh(c, s) - pear(c)) / .030) ** 2) * smooth((.86 * (x + .150) - .50 * (z - .184)) / .10) * (np.abs(y) > .16) * (z > -.03)


def there(p):
    """Where the coat asks and where it was built are the same place, on him nothing is turned."""
    return p


def mass(p):
    """Which piece of clay a spot is on, his thigh or his trunk. It changes at once in the fold between them, and slowly behind, where one runs into the other: so no stroke is dragged across the fold."""
    x, y, z = p.T; c = SimpleNamespace(x=x, y=y, z=z); return smooth(.5 + (pear(c) - thigh(c, np.where(y < 0, -1, 1))) / (.014 + .30 * (1 - free(x, z))))[:, None]


def sway(p, f):
    """Nobody combed him. The strokes swing to and fro as they run down, they part here and close up there, and in the fold of the thigh and behind the elbow they gather in tufts. Never far enough to turn round: helpers.flow() and fur.way() let every coat drift as well (3 and 104), and on him most of that is taken back, or the three add up and his chest and his flank run askew."""
    from helpers import noise
    x, y, z = p.T; s = np.where(y < 0, -1, 1); mid = np.interp(z, PEAR[:, 0], PEAR[:, 3]); out = np.c_[(x - mid) * .7, y, np.zeros(len(p))]; out /= np.maximum(np.linalg.norm(out, axis=1), 1e-9)[:, None]
    a = .06 * noise(p * (1, 1, .6), .26, 161, 2) + .15 * np.tanh(3.5 * noise(p * (1, 1, .35), .15, 162, 2)); a = (a * (1 - .45 * smooth((x - .28) / .12)) - .30 * noise(p, .11, 3) - .22 * noise(p, .13, 104)) * np.interp(z, [.62, .76], [1, 0]) + .28 * crease(p) * smooth((.33 - z) / .06) * np.sin((z + .4 * x) * 105 + 2.2 * noise(p, .09, 163)); f = f * np.cos(a)[:, None] + np.cross(out, f) * np.sin(a)[:, None]
    for q in (1, -1):                                                  # the lock behind the elbow: it hangs down over the dark clay
        tip = np.array((FRONT[q]["x"] - .090, q * .205, .118 if q > 0 else .102)); o = tip - p; far = np.linalg.norm(o, axis=1); w = .75 * np.exp(-((far - .035) / .035) ** 2) * (z > tip[2]) * (y * q > 0); f = f + w[:, None] * (o / np.maximum(far, .012)[:, None] - f)
    return f / np.maximum(np.linalg.norm(f, axis=1), 1e-9)[:, None]


def leg(p):
    """Above zero where the clay is dark and rubbed smooth: his front legs from halfway down, one higher than the other, and the hind feet, right up to the fold where the thigh lies on them: the skin belongs to the nearer of the two."""
    x, y, z = p.T; out = np.full(len(p), -1.); low = np.flatnonzero((z < .13) & (np.abs(y) > .10) & (x > -.32) & (x < .22)); c = SimpleNamespace(x=x[low], y=y[low], z=z[low])
    for s, high in ((1, .122), (-1, .106)):
        q = FRONT[s]; near = np.hypot(x - q["x"] - .03, y - s * q["y"]); out = np.where((near < np.where(z < FLOOR + .08, .19, .13)) & (y * s > 0) & (x > .17), np.maximum(out, high - z), out); mine = y[low] * s > 0
        out[low] = np.where(mine, np.maximum(out[low], (2.5 * (np.minimum.reduce([pear(c), rump(c, s), thigh(c, s)]) - paw(c, s))).clip(-.3, .3)), out[low])
    return out


def under(p):
    """1 where he touches the ground: nothing grows there. The coat of the rump goes all the way down. And on top of each thigh a thumb rubbed half of the strokes away, as on his pictures."""
    from helpers import noise, ramp
    x, y, z = p.T; rubbed = np.zeros(len(p))
    for s, a, h, much in ((1, -.130, .345, .66), (-1, -.105, .325, .50)): rubbed = rubbed + much * np.exp(-((x - a) / .062) ** 2 - ((z - h + .30 * (x - a)) / .036) ** 2) * (y * s > .15)
    return np.maximum.reduce([ramp(.014, .004, z - FLOOR), ramp(.05, .02, z - FLOOR) * ramp(-.02, .02, leg(p)), (rubbed * (1 + .5 * noise(p, .05, 151))).clip(0, .8)])


def strokes(p, long, wide, head):
    """On the body they are a little longer than when he stands, and longest where they gather in the fold of the thigh."""
    from helpers import ramp
    return long + (1 - head) * (.010 - .006 * ramp(.30, .10, p[:, 2]) + .016 * crease(p)), wide, head


def head(p):
    """How much of a head a spot is: finer strokes there."""
    from helpers import ramp
    return ramp(.16, .32, p[:, 0] + .35 * (p[:, 2] - .8)) * ramp(.60, .72, p[:, 2])


def grazed(p):
    """The legs are rubbed smooth, a scratch there is rare."""
    from helpers import ramp
    return ramp(.004, .03, leg(p)) * .05


SHIN = (138, 100, 72), (151, 113, 86)            # the dark clay of his legs and of his feet: one clay, the same as when he stands


def shaded(p):
    """How much darker the clay is rubbed on his hind feet, most of all on the toes. They lie in the shade of his belly: in most of the pictures in which he sits they are the darkest clay on him."""
    x = p[:, 0]; return (x < .16) * (.16 + .16 * smooth((x + .10) / .12))


def pale(p):
    """Where the clay is a little paler, and where the light of years has bleached it: under the chin and between the arms; along the back."""
    from helpers import noise, ramp
    x, y, z = p.T; return .35 * ramp(.86, .74, z) * ramp(.36, .46, x) + .35 * ramp(.22, .30, x) * ramp(.10, .05, np.abs(y)) * ramp(.40, .20, z), ramp(.34, .62, z) * ramp(.16, .02, np.abs(y) + .05 * noise(p, .16, 110)) * (1 - ramp(.2, .4, x))
