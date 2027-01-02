"""Small things the skin and the coat share: soft clouds, neighbours on a net of triangles, which way the fur runs, and what is where on him."""
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree
from pathlib import Path
from bodies import LIKE, sets, stands as room      # where a spot is when he stands: when he walks his legs are somewhere else, and their coat goes with them
from bodies import ASLEEP
from form import OUT, SIT, around, beside, eyes, px

unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def noise(p, size, seed, octaves=3):
    """Soft clouds, about -1 to 1."""
    r = np.random.default_rng(seed); out = 0; amp = 1; tot = 0
    for o in range(octaves):
        g = gaussian_filter(r.standard_normal((64, 64, 64)), .8, mode="wrap"); g /= g.std() * 2
        out = out + amp * map_coordinates(g, (p / size * 2 ** o + 13.7 * o).T, order=1, mode="grid-wrap"); tot += amp; amp *= .5
    return out / tot


def finer(v, t, more):
    """Every triangle becomes four. More: a number for every point, which goes along."""
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1); key = e[:, 0].astype(np.int64) * len(v) + e[:, 1]
    k, back = np.unique(key, return_inverse=True); mid = (v[k // len(v)] + v[k % len(v)]) / 2; more = np.concatenate([more, (more[k // len(v)] + more[k % len(v)]) / 2]); m = back.reshape(3, -1) + len(v)
    a, b, c = t.T; return np.concatenate([v, mid]), np.concatenate([np.stack(q, 1) for q in ((a, m[0], m[2]), (m[0], b, m[1]), (m[2], m[1], c), (m[0], m[1], m[2]))]).astype(np.int32), more


def spread(t, n):
    i = np.concatenate([t[:, 0], t[:, 1], t[:, 2]]); j = np.concatenate([t[:, 1], t[:, 2], t[:, 0]])
    a = coo_matrix((np.ones(len(i) * 2, np.float32), (np.concatenate([i, j]), np.concatenate([j, i]))), (n, n)).tocsr(); a.data[:] = 1
    return diags(1 / np.asarray(a.sum(1)).ravel()).astype(np.float32) @ a


def normals(v, t):
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); n = np.stack([np.bincount(t.ravel(), np.repeat(f[:, k], 3), len(v)) for k in range(3)], 1)
    return unit(n).astype(np.float32)


# which way the coat runs when he stands: a spot seen from the side (x, z) and the direction there (x, out to the side, z). First round his head, in its own frame
CROWN = [((.57, .98), (-1, .05, .25)), ((.48, 1.04), (-1, .1, .12)), ((.37, 1.07), (-1, .1, -.02)), ((.27, 1.04), (-1, .1, -.45)), ((.55, .83), (-1, .3, -.80)), ((.54, .71), (-1, .2, -.95)), ((.45, .80), (-1, .1, -1.0)), ((.46, .64), (-.6, .1, -1.0))]
# and on his body, in the room he stands in, read out of his four side views: how steeply it runs down (0: straight back, 90: straight down) at a height, from the first x on in steps of .10. From the jaw down and back round the neck, steeper and steeper down the chest, flat over the back, and down the thighs
STEEP = {1.05: (.15, 45, 45), .95: (-.55, 15, 10, 5, 0, 0, 10, 20, 50, 45, 35), .85: (-.65, 38, 35, 26, 22, 14, 10, 17, 30, 45, 55, 45), .75: (-.75, 55, 48, 42, 30, 25, 28, 28, 36, 40, 50, 60, 50), .65: (-.75, 75, 58, 47, 36, 32, 36, 35, 43, 45, 55, 65, 70),
         .55: (-.75, 80, 65, 53, 46, 42, 44, 42, 48, 50, 55, 65, 70), .45: (-.75, 80, 72, 60, 50, 42, 36, 36, 50, 55, 55, 60), .35: (-.75, 80, 75, 60, 55, 30, 25, 32, 45, 65, 60), .25: (-.65, 70, 70, 70), .26: (.05, 70, 75), .10: (-.60, 90), .11: (.12, 90)}
WAY = [((x + .10 * k, z), (-np.cos(np.radians(a)), .25 if z > .80 and x + .10 * k < .1 else .1, -np.sin(np.radians(a)))) for z, (x, *steep) in STEEP.items() for k, a in enumerate(steep)]


if SIT: import bodies; figure = bodies.own()
COAT = dict(np.load(Path(__file__).resolve().parent / "coat.npz"))            # on his head: read out of seven of his pictures and laid on the skin (likeness/)


def seen(p):
    """Which way the clay runs on his head in his own pictures, the same on both sides, and how sure that is."""
    side = np.where(p[:, 1] < 0, -1, 1); q = p.copy(); q[:, 1] = np.abs(p[:, 1]); d, i = cKDTree(COAT["at"]).query(q, k=16, workers=-1); g = np.exp(-(d / .013) ** 2) * COAT["sure"][i]; f = (g[..., None] * COAT["way"][i]).sum(1); much = np.linalg.norm(f, axis=1); f = f / np.maximum(much, 1e-9)[:, None]; f[:, 1] *= side; return f, ramp(.10, .90, much)


def sway(p):
    """Round his throat nothing is combed. From the middle under the jaw the strokes part to both sides, on the chest they come together again, and all the way down they swing in long curves, a little out of step with their neighbours. Gives how far they lean outwards and how far they are turned (likeness: his laptop and crates pictures, where they stray 7 to 11 degrees from their mean)."""
    if SIT: return np.zeros(len(p)), np.zeros(len(p))
    x, y, z = room(p).T; y = np.abs(y); front = ramp(.20, .34, x); part = .70 * ramp(.64, .75, z) * ramp(0, .05, y) - .34 * ramp(.66, .54, z) * ramp(.30, .44, z) * ramp(.01, .14, y)
    neck = ramp(.02, .17, x) * ramp(.24, .36, z); step = (.45 * x + .90 * z) / .26 + .45 * noise(p, .11, 141) + .10 * noise(p, .036, 142); return front * part, neck * (.17 + .10 * noise(p, .07, 143)) * np.sin(2 * np.pi * step)      # neighbours stay neighbours: where the next stroke but one lies across, the neck looks trodden on


def flow(p, n):
    if SIT: f = figure.way(p)
    else:
        q = room(p).astype(np.float32); c, d = (np.array([np.insert(k[i], 1, 0) if i == 0 else k[i] for k in CROWN], float) for i in (0, 1)); at = np.r_[room(c)[:, [0, 2]], [a for a, _ in WAY]].astype(np.float32); d = unit(np.r_[room(c + d) - room(c), [b for _, b in WAY]]).astype(np.float32)
        far = ((q[:, None, [0, 2]] - at[None]) ** 2).sum(-1); w = np.exp(-far / .085 ** 2) + 1e-9 / (far + 1e-4); f = (w[..., None] * d[None]).sum(1) / w.sum(1)[:, None]; f[:, 1] *= np.sign(p[:, 1]) * ramp(0, .06, np.abs(p[:, 1]))
        chest = (ramp(.20, .32, q[:, 0]) * ramp(.675, .555, q[:, 2]))[:, None]; f = sets(q, f * (1 - chest) + chest * np.array([-.1, 0, -1]))
    lean, swing = sway(p); f[:, 1] += np.sign(p[:, 1]) * lean
    own, sure = seen(p); f = unit(f - (f * n).sum(1, keepdims=True) * n); own = own - (own * n).sum(1, keepdims=True) * n; f = unit(f * (1 - sure)[:, None] + unit(own) * sure[:, None])
    calm = figure.head(p) if SIT else ramp(px(900, 0)[0], px(1060, 0)[0], p[:, 0] + .35 * (p[:, 2] - .8)); turn = (1 - .75 * sure) * swing + (1 - .62 * sure) * (.34 - .14 * calm) * noise(p, .11, 3) + (1 - .45 * sure) * (.30 + .16 * ramp(.23, .37, p[:, 0])) * (1 - .66 * calm) * noise(p, .045, 4); f = unit(f - (f * n).sum(1, keepdims=True) * n); return f * np.cos(turn)[:, None] + np.cross(n, f) * np.sin(turn)[:, None]


FACE = np.array([[.7178, .7125], [.7225, .8700], [.4630, .9420]])      # where mouth, nostril and eye were (x, z) when the border of the nose was measured


def still(p, d):
    """Where a spot of his face was when the border was measured. The border moves along with mouth, nostril and eye, so nobody has to measure again when his head changes a little."""
    s = d["spots"]; now = np.array([s[3][[0, 2]], s[1][[0, 2]], s[0][[0, 2]]]); q = p.copy(); much = ramp(.34, .46, p[:, 0]); q[:, 0] += much * np.interp(p[:, 2], now[:, 1], (FACE - now)[:, 0]); q[:, 2] += much * np.interp(p[:, 2], now[:, 1], (FACE - now)[:, 1]); return q


def apart(p):
    """1 on what lies in front of his face or under his chin and is no part of it: his front legs. The body says it itself (apart), or it is what is lower than his chin."""
    return np.zeros(len(p)) if not SIT else figure.apart(p) if hasattr(figure, "apart") else ramp(*((.38, .34) if LIKE == "sitting" else (.60, .56)), p[:, 2]) * ramp(.52, .55, p[:, 0])


def stood(p):
    """Where a spot would be if he stood on his legs. They were stroked lengthwise, and that is along z for everyone, also for one that lies (stroked)."""
    return figure.stroked(p) if SIT and hasattr(figure, "stroked") else p if SIT else room(p)


def fine(p, d, muzzle, eye):
    """Where his coat is fine, 0 to 1: short thin strands close together, as on his first pictures. Beside the nose and round the eyes they are as small as a grain of rice, over the forehead not much longer, and from there they grow back over the cheeks until they are the long ones of his neck. Thick ropes that begin right at the nose make a wild beast of him."""
    x, y, z = p.T; nose = ramp(-.150, -.012, muzzle) * (1 - apart(p)); brow = ramp(.915, .975, z) * ramp(.30, .40, x) * .78; lid = ramp(-1.30, -.10, eye); return np.maximum.reduce([nose, brow, .92 * lid])


def places(p, d, proud):
    """What is where, each as a distance that is above zero inside: smooth muzzle, ears, lower legs, the lids round the eye; and how much of a head it is (finer strokes)."""
    x, y, z = still(p, d).T; q = noise(p, .05, 11) * .010 + noise(p, .012, 12, 2) * .006
    top = ramp(.84, .93, z); edge = np.interp(z, [.62, .698, .722, .80, .85, .92], [.640, .648, .655, .658, .657, .648]) * (1 - top) + top * (.574 + .058 * np.minimum(np.abs(y) / .07, 1.5) ** 2)      # it runs up the bridge of the nose to between the eyes, and is narrow on the sides
    muzzle = x - edge + q * .55
    if "home" in d: import yawning; muzzle = yawning.snout(p, d, muzzle)
    muzzle = np.where(apart(p) > .5, -.3, muzzle)                        # what is under his chin is a front leg, not a nose
    x, y, z = p.T
    outer = proud - .0085 + q * .35                                    # an ear is what stands out of the head
    leg = (figure.leg(p) if SIT else np.interp(room(p)[:, 0], [-.66, -.60, -.54, -.36], [.250, .238, .207, .228]) - room(p)[:, 2]); s = stood(p); torn = q * 1.8 + .030 * noise(s * (1, 1, .24), .0060, 91, 1) * (.80 + .9 * noise(s * (1, 1, .40), .022, 93, 1)).clip(.15, 1.25) + .012 * noise(s * (1, 1, .40), .040, 92, 1); leg = leg + .010 * np.tanh(torn / .010)      # a thumb rubbed the rust and the dark clay into each other in short soft tongues, and no tongue is longer than a finger is wide (.010 up or down is not quite a centimetre): here once for the strokes and for the colour, so both end on the same line
    e = eyes(dict(eye=d.get("lids", d["spots"][0]))); m = p * np.array([1, 1, 1.]); m[:, 1] = np.abs(y); u = (m - e["at"]) @ e["turn"][1].T
    ahead, up = u[:, 0] * np.sign(e["turn"][1][0][0]), u[:, 1]; eye = np.full(len(p), -9.); i = np.flatnonzero((np.hypot(ahead, up) < .16) & (u[:, 2] > -.02))
    for s in (1, -1): j = i[(y[i] >= 0) == (s > 0)]; out, t, _ = around(ahead[j], up[j], s); far = 0. if "lids" not in d else np.interp(t, [0, .1, .2, .36, .45, .5], [0, .003, .005, .005, .003, 0]); eye[j] = far / .050 + (np.interp(t, [0, .05, .12, .34, .43, .50, .58, .70, .86, .95, 1], [.008, .003, .002, .000, .008, .013, .010, .007, .007, .010, .008] if "lids" in d else [.004, .003, .003, .005, .012, .012, .002, -.008, -.008, -.002, .004]) - out) / .050; high = ramp(.03, .12, t) * ramp(.46, .38, t) * (1 if "lids" in d else .4); eye[j] = np.where(eye[j] < 0, eye[j] * (1 + 1.3 * high), eye[j]) + q[j] * 4      # the strokes come down to the fold of the lid and end there; under the bag, behind the eye and in front of it the thumb went further
    if ASLEEP:                                                          # and when he sleeps they run up to a finger's breadth of the line between his lids, from above and from below
        for s in (1, -1): j = i[(y[i] >= 0) == (s > 0)]; eye[j] = (.018 - beside(ahead[j], up[j], s)) / .050 + q[j] * 4
    return muzzle, outer, leg, eye, figure.head(p) if SIT else ramp(px(900, 0)[0], px(1060, 0)[0], x + .35 * (z - .8))
