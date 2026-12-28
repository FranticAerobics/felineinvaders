"""His feet, the same way for all of his bodies: three toes, each a long round cone of its own, set side by side on the end of a leg that gets thinner down to the wrist and ends behind in a small round pad. The clay between them was pushed in softly, up to the instep. Then a thumb rubbed all of it smooth: what is left are a few long shallow streaks along the toes and up the dark clay.

A foot is a rule for "how far is this point from the clay", like everything in form.py, and it holds at any step. form.py lays it on coarsely; fur.py asks for it once more on its own fine grid, or the creases would come out blurred.
In here a foot stands on 0 and points along x, y is away from his middle, z up.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from form import Clay, cut, smooth, union

MADE, AT = {}, np.linspace(-.4, 1, 141)                                # what the hand did to every foot, worked out once
#          along a toe: how high its back is, how wide it is to each side
BACK = PchipInterpolator([-.4, 0, .30, .55, .80, 1.], [.088, .084, .0725, .0570, .0350, .0190])(AT); SIDE = PchipInterpolator([-.4, 0, .30, .55, .80, 1.], [.0210, .0225, .0252, .0262, .0222, .0160])(AT)
SHELF = PchipInterpolator([-.4, 0, .30, .55, .80, 1.], [.070, .066, .0600, .0540, .0450, .0310])(AT)      # the back of a toe that lies there flat and ends blunt, like a thumb
SPLAY = (-.52, -.08, .52)                                              # the middle one straight ahead, and with the foot turned out the outer one swings far to the side: a foot is no fan
THICK = (.95, 1.13, .98)                                               # and the middle one is the big one


class Spots:
    """The same clay at a list of points."""
    def __init__(self, p, *q): self.x, self.y, self.z = q or p.T; self.cone, self.blob = (lambda *q: Clay.cone(self, *q)), (lambda *q: Clay.blob(self, *q))


class Stood(Spots):
    """The same clay seen from a foot: it stands at (0, 0) and points straight ahead."""
    def __init__(self, c, at, s, floor):
        a, b, t = c.x - at["x"], s * c.y - at["y"], at["turn"]; x, y, z = np.cos(t) * a + np.sin(t) * b, np.cos(t) * b - np.sin(t) * a, c.z - floor
        if at.get("rolls"): from bodies import rolls; x, z = (q.astype(np.float32) for q in rolls(*np.broadcast_arrays(x, z), back=True))      # its heel is off the ground
        Spots.__init__(self, None, x, y, z)


def there(k, at, s, floor):
    """The other way round: where the spots of a foot are on him."""
    t = at["turn"]; return Spots(None, at["x"] + np.cos(t) * k.x - np.sin(t) * k.y, s * (at["y"] + np.sin(t) * k.x + np.cos(t) * k.y), k.z + floor)


def leg(rows, ahead, at):
    """A leg that stands, out of level cuts like Clay.post, but as a rule for spots of its foot. rows: how high, back and front edge, inner and outer edge; ahead: how far this one stands ahead."""
    q = np.array(sorted(rows), float); q = np.r_[[q[0] - (q[1] - q[0]) * q[0, 0] / (q[1, 0] - q[0, 0])], q]; h = np.linspace(q[0, 0], q[-1, 0], 200); edge = [PchipInterpolator(q[:, 0], q[:, j])(h) for j in (1, 2, 3, 4)]
    def rule(k):
        k = there(k, at, 1, 0.); b, f, i, o = (np.interp(k.z, h, e).astype(np.float32) for e in edge); rx, ry = (f - b) / 2, (o - i) / 2; u, v = np.abs(k.x - ahead - (b + f) / 2) / rx, np.abs(k.y - (i + o) / 2) / ry
        n = (u ** 2.2 + v ** 2.2 + 1e-9) ** (1 / 2.2); return ((n - 1) / np.maximum(n ** -1.2 * np.sqrt((u ** 1.2 / rx) ** 2 + (v ** 1.2 / ry) ** 2), 1.)).astype(np.float32)
    return rule


def toe(k, root, turn, long, fat, bent=0., nail=(.68, 0.), blunt=0., low=1.):
    """One toe: flat underneath, round above, and a round end. nail: from where on, and how deep, a thumb flattened the tip on top. He has no nails, but there they would be. blunt: how much of a shelf its back is, and no wedge. low: how high that back is, 1 as high as on the feet he stands on."""
    a, v = np.cos(turn) * (k.x - root[0]) + np.sin(turn) * (k.y - root[1]), np.cos(turn) * (k.y - root[1]) - np.sin(turn) * (k.x - root[0]); t = a / long; v = v - bent * np.clip(t, 0, 1.2) ** 2; t = np.clip(t, -.4, 1); h, w = (fat * np.interp(t, AT, q).astype(np.float32) for q in (low * (BACK + blunt * (SHELF - BACK)), SIDE))
    mid = .34 * h; up = k.z - mid; tall = np.where(up > 0, h - mid, mid + .024).astype(np.float32); e = np.where(a > 0, np.clip((a - .79 * long) / (.21 * long), 0, None), -a / (.30 * long)); p = 2.1; q = [np.abs(v / w), np.abs(up / tall), e]
    n = (q[0] ** p + q[1] ** p + q[2] ** p + 1e-9) ** (1 / p); g = np.sqrt((q[0] ** (p - 1) / w) ** 2 + (q[1] ** (p - 1) / tall) ** 2 + (q[2] ** (p - 1) / (.21 * long)) ** 2) * np.maximum(n, .2) ** (1 - p)
    return ((n - 1) / np.maximum(g, 1.) + nail[1] * smooth((t - nail[0] - .13 * (v / w) ** 2) / .06) * smooth((up / tall - .05) / .30)).astype(np.float32)


def rolled(f, floor, r):
    """Pressed flat on the floor, and the rim rolls under before it gets there: r is how far in the clay begins to touch. That leaves the thin dark gap under every toe."""
    return np.minimum(np.maximum(f, -floor), -r) + np.sqrt(np.maximum(f + r, 0) ** 2 + np.maximum(r - floor, 0) ** 2)


def rough(k, heel, root, long, out, fat, seed, back, edge=None, nail=.0004, split=.48, stout=0., swell=.060, blunt=0., low=1.):
    """Leg and toes before the hand goes over them."""
    r = np.random.default_rng(seed); each = []; floor = k.z if edge is None else np.maximum(k.z, edge - k.x)
    for g, turn, thick in zip((-1, 0, 1), SPLAY, THICK):
        turn = turn * out + r.normal(0, .035); l = long * (1. if g == 0 else r.uniform(.90, .98)); each.append((turn, toe(k, (root, g * .0205), turn, l, fat * thick * r.uniform(.96, 1.04), r.normal(0, .004), (r.uniform(.65, .74), nail * r.uniform(.7, 1.2)), blunt, low)))
    a, b, c = (q for _, q in each); toes = union(union(a, b, .014), c, .014); f = heel(k) - stout
    if back: x, deep, tall, lean = (*back, .22)[:4]; f = cut(f, .85 * (k.x - x - deep * (1 - np.sqrt(1 - np.clip(1 - k.z / tall, 0, .999) ** 2)) + lean * np.maximum(k.z - tall, 0)), .012)      # behind it does not go down to a corner: a small round pad
    f = union(cut(f, floor + .030, .016), toes, swell * (1 - .80 * smooth((k.x - root - .22 * long) / (.33 * long))))      # further forward every toe is by itself
    for i, j in ((0, 1), (1, 2)):                                       # between two toes the clay was pushed in: a soft deep valley that comes down from the instep to the floor and opens to the front
        (s, p), (t, q) = each[i], each[j]; way = (s + t) / 2; far = (k.x - root) * np.cos(way) + k.y * np.sin(way); start = r.uniform(split - .035, split + .035) * long; bed = np.interp(far, start + long * np.array([-.16, -.12, .00, .12, .28, .42]), [1., .100, .064, .034, .002, -.012]).astype(np.float32)
        open_ = .0024 + .24 * np.clip(k.z - bed, 0, .020); f = cut(f, -union(open_ - .55 * (np.sqrt((p - q + .002 * np.sin(k.z * 60 + seed + i)) ** 2 + .003 ** 2) - .003), .8 * (k.z - bed), .010), .0120)      # round at the bottom, as a finger leaves it
    return rolled(f, floor, .012)


def slope(f, p, e=.0010):
    d = np.concatenate([np.eye(3), -np.eye(3)]) * e; g = f(Spots((p[None] + d[:, None]).reshape(-1, 3))).reshape(6, -1); g = (g[:3] - g[3:]).T; return g / np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]


def onto(f, p, times=6):
    """Spots near him, set down on the clay."""
    for _ in range(times): p = p - slope(f, p) * np.clip(f(Spots(p)), -.02, .02)[:, None]
    return p


def worked(f, toes, up, high, seed):
    """What the thumb left, as a list of lines, all of them along the leg and the toes: long shallow streaks as wide as a finger's edge, and a few fine ones."""
    r = np.random.default_rng(900 + seed); root, long, out = toes; up = np.array(up, float); foot_ = np.array((0, 0, 0 if up[2] > .9 else .050)); over = np.cross(up, (0, 1, 0)) / np.linalg.norm(up)
    def put(leg, toe):
        """Some on the leg, some on the toes, none of them in a crease: there no finger gets in."""
        n = 12 * (leg + toe); on = np.arange(n) % (leg + toe) < leg; h, a = r.uniform(.25 * high, high, n), r.uniform(-np.pi, np.pi, n); g = np.array(SPLAY)[r.integers(3, size=n)] * out; d = np.c_[np.cos(g), np.sin(g), 0 * g]; far = r.uniform(.25, .78, n) * long
        p = np.where(on[:, None], foot_ + up * h[:, None] + .075 * (np.sin(a)[:, None] * (0, 1, 0) - np.cos(a)[:, None] * over), np.array([root, 0, .055]) + d * far[:, None] + np.c_[-d[:, 1], d[:, 0], 0 * g] * r.uniform(-.022, .022, n)[:, None]); d = np.where(on[:, None], up, d + (0, 0, -.45)); p = onto(f, p, 9); o = slope(f, p); d = d - (d * o).sum(1, keepdims=True) * o; d /= np.linalg.norm(d, axis=1)[:, None]; side = np.cross(o, d)
        good = np.min([(slope(f, onto(f, p + q, 3)) * o).sum(1) for q in (.010 * d, -.010 * d, .011 * side, -.011 * side)], 0) > .84; return [np.concatenate([q[good & on][:leg], q[good & ~on][:toe]]) for q in (p, o, d)] + [np.r_[np.ones(min(leg, (good & on).sum()), bool), np.zeros(min(toe, (good & ~on).sum()), bool)]]
    def drawn(leg, toe, far, near):
        p, o, d, l = put(leg, toe); m = len(p); L = np.where(l, r.uniform(*far, m), r.uniform(*near, m)); side = np.cross(o, d); u = np.linspace(-1, 1, 9)[None, :, None]; q = p[:, None] + .5 * u * (L[:, None] * d)[:, None] + u ** 2 * ((r.normal(0, .06, m) * L)[:, None] * side)[:, None]; q = onto(f, q.reshape(-1, 3), 4); o = slope(f, q).reshape(m, 9, 3); return q.reshape(m, 9, 3), o, l
    q, o, l = drawn(7, 6, (.060, .110), (.040, .064)); wide = [(q[i], o[i], r.uniform(.0011, .0021), r.uniform(.0070, .0120) if l[i] else r.uniform(.0060, .0090), 0) for i in range(len(q))]
    q, o, l = drawn(12, 8, (.025, .080), (.018, .042)); return wide + [(q[i], o[i], r.uniform(.0005, .0011), r.uniform(.0022, .0045), r.choice((-1, 1))) for i in range(len(q))]


def carve(k, f, made, pitch, seed):
    """The same on the clay itself, only close to the skin. What is finer than the grid is left out."""
    from helpers import noise
    near = np.flatnonzero(np.abs(f.ravel()) < .010); P = np.stack([q.ravel()[near] for q in (k.x, k.y, k.z)], 1).astype(np.float64); v = f.ravel()[near].astype(np.float64); v += .0010 * noise(P + seed, .055, 301, 1); sunk = np.zeros(len(v))
    for q, o, deep, wide, s in made:
        if s and pitch >= .0024: continue
        i = np.flatnonzero(((P - q[4]) ** 2).sum(1) < (.55 * np.linalg.norm(q[-1] - q[0]) + 2.5 * wide) ** 2); best = np.full(len(i), 1.); side = np.zeros(len(i)); where = np.zeros(len(i))
        for j in range(len(q) - 1):
            d = q[j + 1] - q[j]; e = P[i] - q[j]; t = np.clip(e @ d / (d @ d), 0, 1); e = e - t[:, None] * d; n = o[j]; e = e - (e @ n)[:, None] * n; far = np.linalg.norm(e, axis=1); m = far < best; best[m] = far[m]; side[m] = (e @ np.cross(n, d / np.linalg.norm(d)))[m]; where[m] = (j + t[m]) / (len(q) - 1)
        fade = np.sin(np.pi * where) ** 1.2; u = best / wide; d = deep * fade * (np.exp(-1.6 * u * u) - .30 * np.exp(-((u - 1.6) / .45) ** 2) * (side * s >= 0))      # hollow in the middle and soft on both sides, never an edge that shines
        if s: v[i] += d
        else: sunk[i] = np.where(np.abs(d) > np.abs(sunk[i]), d, sunk[i])      # where two broad ones cross it does not get deeper
    out = f.copy().ravel(); out[near] = v + sunk; return out.reshape(f.shape).astype(np.float32)


def along(k, up):
    """How far up the leg a spot is, from the floor, or from the ankle where the leg lies down."""
    return k.z if up[2] > .9 else (k.x * up[0] + k.z * up[2]) / (up[0] ** 2 + up[2] ** 2)


def piece(k, heel, root, long, out, fat, seed, up=(0, 0, 1), high=.20, back=None, edge=None, nail=.0004, split=.48, stout=0., swell=.060, blunt=0., low=1., pitch=0.):
    """The whole of it: a block of the grid, and the clay in there. heel: the leg above as a rule of its own, a function of the clay it is asked for. root: where the toes begin; long, out, fat: how far they reach from there, how far they are spread, how thick they are. up: which way the leg goes on, high: how far up it was worked, back: the round pad of the heel, if the leg stands on it: where its back is, how far it draws in down to the floor, from which height on, and how much it leans back above that, edge: where the floor begins, if it is a table, nail: how deep the tips of the toes are flattened, split: from where on the toes are parted, as a share of their length, stout: how much thicker the wrist is than the leg says, swell: how much clay fills the bend between leg and toes, blunt and low: see toe(). For a list of spots only the bare form."""
    whole = [np.asarray(q) for q in np.broadcast_arrays(k.x, k.y, k.z)]; shape = whole[0].shape; in_ = lambda q, a, b: (q > a) & (q < b); close = in_(whole[0], min(root - .20, -high - .03 if up[2] < .9 else 0), root + long + .05) & in_(whole[1], -.14, .15) & in_(whole[2], -.07, high + .06)
    if not close.any(): return None
    box = tuple(slice(*(np.flatnonzero(close.any(tuple(j for j in range(len(shape)) if j != i)))[[0, -1]] + (0, 1))) for i in range(len(shape))); part = Spots(None, *(q[box].astype(np.float32) for q in whole))
    base = lambda c: rough(c, heel, root, long, out, fat, seed, back, edge, nail, split, stout, swell, blunt, low); key = (seed, root, long, out, fat, high, split, swell, blunt, low)
    if len(shape) == 1: return box, base(part)
    if key not in MADE: MADE[key] = worked(base, (root, long, out), up, high, seed)
    return box, carve(part, base(part), MADE[key], pitch, seed)


def foot(k, **kw):
    """The same on the whole grid, .3 where there is none of it near."""
    out = np.full(np.broadcast_shapes(k.x.shape, k.y.shape, k.z.shape), .3, np.float32); q = piece(k, **kw)
    if q: out[q[0]] = q[1]
    return out


def ends(k, kw):
    """0 on the foot, 1 where the leg takes over."""
    high = kw.get("high", .20); return smooth((along(k, kw.get("up", (0, 0, 1))) - high + .05) / .05)


def under(leg, k, kw):
    """The foot in the place of the lower end of its leg: further up both are the same clay, so nothing swells where they meet."""
    f = foot(k, pitch=.004, **kw); w = ends(k, kw); return np.where(f < .29, leg * w + f * (1 - w), leg)


def grown(k, kw):
    """The foot alone, its stump of a leg drawn in at the end: to be laid into a leg that stops where the foot begins."""
    return foot(k, pitch=.004, **kw) + .03 * ends(k, kw)


def before(c, paws, step):
    """What the coarse grid made of every foot, to be taken away again (sharp)."""
    from scipy.ndimage import gaussian_filter
    out = []
    for k, kw in paws(c):
        q = piece(k, pitch=step, **kw); out.append(q and (gaussian_filter(q[1], .7, mode="nearest"), [float(a.ravel()[b.start]) for a, b in zip((c.x, c.y, c.z), q[0])], step))
    return out


def sharp(body, ax, paws, was, finer):
    """The coarse grid blurs creases and the marks of the tool. Here every foot is built again on the fine one, and what is new in it goes on top, where the foot is the skin."""
    for n, q in enumerate(was):
        if not q: continue
        f, lo, step = q; r = tuple(slice(*np.searchsorted(ax[i], (lo[i] + 3 * step, lo[i] + step * (f.shape[i] - 4)))) for i in range(3))
        if min(b.stop - b.start for b in r) < 1: continue
        axes = [a[b] for a, b in zip(ax, r)]; k, kw = paws(Spots(None, *(a.reshape([-1 if i == j else 1 for j in range(3)]).astype(np.float32) for i, a in enumerate(axes))))[n]; q = piece(k, pitch=ax[0][1] - ax[0][0], **kw)
        if not q: continue
        i = [(max(int((a[0] - l) / step) - 3, 0), int((a[-1] - l) / step) + 5) for a, l in zip(axes, lo)]; old = finer(f[tuple(slice(*j) for j in i)], [l + step * j[0] for l, j in zip(lo, i)], step, axes)[q[0]]; at = tuple(slice(b.start + a.start, b.start + a.stop) for a, b in zip(q[0], r))
        w = (1 - smooth((old - body[at]) / .010)) * (1 - np.broadcast_to(ends(k, kw), [len(a) for a in axes])[q[0]]); body[at] += (np.clip(q[1], -.03, .03) - np.clip(old, -.03, .03)) * w
    return body
