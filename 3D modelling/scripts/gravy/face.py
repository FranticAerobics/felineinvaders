"""What his face can do: lids that slide over the eyeball, a jaw, a smile, brows, a sniff, and a chest that breathes.

    ../../tools/venv/bin/python face.py      reads raw/skin.npz and raw/form.npz, writes raw/face.npz: for every control how far each point of the skin moves, and what the jaw takes along
"""
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import LinearOperator, cg
from bodies import ASLEEP, SUNK, height, own
from form import OUT, SIT, SLIT, around, hall, measures, mouth_line, opening, shut_line
from helpers import apart, noise, normals, ramp, stood

M = measures(); step = lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1))


def in_eye(p, d, s):
    """Along (to the nose), up, out, seen from the middle of the eyeball; s is the side."""
    T = d["turn"][0 if s > 0 else 1]; q = (p - np.array(d["eye"]) * (1, s, 1)) @ T.T; q[:, 0] *= 1 if T[0][0] > 0 else -1; return q.T


def lids(p, d, s):
    """The lids turn round the ball. Two moves: shut, where the heavy upper one sinks a little and the lower one with its bag comes up to meet it, as on his pictures where he chews, until they nearly lie on each other: what is left is one soft dark line that sags a little, and no ball in it; and wide, where they go apart until the eye is an almond."""
    a, b, o = in_eye(p, d, s); r = float(d["ball"]) + .006; at_ = np.clip(a, *SLIT); up, low = opening(at_, s); deep = lambda h: np.arctan2(h, np.sqrt(np.maximum(r * r - at_ * at_ - h * h, 1e-6))); t = np.where(at_ > 0, at_ / SLIT[1], at_ / SLIT[0]); bow = np.sqrt(np.clip(1 - t ** 2, 0, 1)); near = ramp(SLIT[1] + .015, SLIT[1] - .002, a) * ramp(SLIT[0] - .015, SLIT[0] + .002, a); arc = np.clip(1 - np.abs(t) ** 2.4, 0, 1) ** .7 * near
    def go_(q):                                                         # how far each edge has to go. Near the slit that is told by the slit, and ends with it; further up and down it takes the clay beside it along, or the bag would get an upright edge at both ends
        q_ = np.clip(q, *SLIT); up, low = opening(q_, s); meet = shut_line(q_, s); bow = np.sqrt(np.clip(1 - np.where(q_ > 0, q_ / SLIT[1], q_ / SLIT[0]) ** 2, 0, 1)); deep = lambda h: np.arctan2(h, np.sqrt(np.maximum(r * r - q_ * q_ - h * h, 1e-6))); on = (q > SLIT[0]) & (q < SLIT[1]); return (deep(meet + .0009 * bow ** 2) - deep(up)) * on, (deep(meet - .0009 * bow ** 2) - deep(low)) * on
    x = np.arange(-.110, .1101, .0005); wide_ = [np.interp(a, x, gaussian_filter(k, .011 / .0005)) for k in go_(x)]; off = [ramp(.002, .017, k) for k in (b - up, low - b)]; above, below = (k + (w - k) * o_ for k, w, o_ in zip(go_(a), wide_, off)); up, low = deep(up + .0012 * bow), deep(low - .0012 * bow)
    at = np.arctan2(b, o); dist = np.sqrt(a * a + b * b + o * o); hold = ramp(2.12 * r, 1.56 * r, dist) * ramp(.73 * r, .81 * r, dist) * ramp(-.012, .004, o); upper, lower = 1 - step((at - up) / .92), 1 - step((low - at) / .62); part = step((at - low - .18 * (up - low)) / np.maximum(.64 * (up - low), 1e-4)); q = np.hypot(b, o); T = d["turn"][0 if s > 0 else 1]
    def go(above, below): turn = (above * upper * part + below * lower * (1 - part)) * hold; return np.stack([np.zeros(len(p)), q * np.sin(at + turn) - b, q * np.cos(at + turn) - o], 1) @ T
    shut = go(above, below); return shut + laid(p + shut, d, s) @ T, go(.34 * arc, -.10 * arc)


def laid(p, d, s):
    """Asleep, his lids lie in the face: brow and cheek go over into each other above the ball, and nothing stands out like an egg in its cup; the ball goes in with them (poses.face). How far every spot goes in or out for that, once the lids are shut. The line between them and the strokes beside them keep their depth."""
    a, b, o = in_eye(p, d, s); ball, far = float(d["ball"]), np.hypot(a, b); i = np.flatnonzero((far < .100) & (o > 0)); a, b, o, far = a[i], b[i], o[i], far[i]; cell, m = .0010, 100; ia, ib = (np.clip(np.round(q / cell).astype(int) + m, 0, 2 * m) for q in (a, b))
    high = np.full((2 * m + 1,) * 2, -1.); np.maximum.at(high, (ia, ib), o); high = maximum_filter(high, 3); there = high > 0; high = np.where(there, high, 0); soft = lambda k: gaussian_filter(high, k) / np.maximum(gaussian_filter(there.astype(float), k), 1e-3); g = np.arange(-m, m + 1) * cell; A, B = np.meshgrid(g, g, indexing="ij"); R = np.hypot(A, B)      # his skin round the eye as a sheet of heights
    line = shut_line(A, s); keep = ramp(.010, .004, np.abs(B - line)); out_, t_, _ = around(A, B, s); ring = ramp(.012, .005, out_); wide_, fine = soft(3.), soft(1.5); fine = fine + (soft(.7) - fine) * np.exp(-(out_ / .0065) ** 2) * ramp(.20, .30, t_) * ramp(.52, .46, t_); now = wide_ + (fine - wide_) * ring * (1 - keep)      # the fold is filled, the line between the lids and the fine strokes are not
    rim = there & (R > .062) & (R < .088); X = lambda x, y: np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], -1); fit = np.linalg.lstsq(X(A[rim], B[rim]) / .01, wide_[rim] / .01, rcond=None)[0]; plain = X(A, B) @ fit; cap = np.sqrt(np.maximum((ball + (.0056 if ASLEEP else .0036)) ** 2 - R * R, 0)) - SUNK; k = .020; q = np.clip(k - np.abs(plain - cap), 0, None) / k; goal = np.maximum(plain, cap) + q ** 3 * k / 6 - .0016 * np.exp(-((B - line) / .0022) ** 2) * ramp(0, .012, A - SLIT[0] + .003) * ramp(0, .012, SLIT[1] + .003 - A)      # the line between them is pressed in, brow and cheek without an eye, and the ball under a thin sheet of clay
    move = gaussian_filter((goal - now) * ramp(.080, .056, R), .8); share = ramp(-.030, -.012, o - np.sqrt(np.maximum(ball ** 2 - far ** 2, 0))); out = np.zeros((len(p), 3)); out[i, 2] = map_coordinates(move, np.stack([a, b]) / cell + m, order=1, mode="nearest") * share; return out      # the room behind the lids stays as it is


HINGE, WIDE, BITE = (.405, .755), 57., 12.                             # where the jaw turns (the jaw bone in rig.py begins here), how far he opens it when he yawns, and up to where only the middle of his mouth opens: chewing, nibbling, a word


def jaw(p, d, raw=False, wide=1.09):
    """1 on the chin and the lower lip, 0 on the upper lip and the skull. In front the lips part at once; towards the corners less and less, so that an open mouth is round and not a beak, and in the cheeks and on the walls inside it runs over softly."""
    x, y, z = p.T; half, mid, front = d["mouth"]; ay = np.abs(y); gap = z - mouth_line(np.clip(y, -1.2 * half, 1.2 * half), M); inner = wide * half - ay; far = np.hypot(inner, gap)      # inner: how far in front of the corner, seen from above
    part = (1 - (1 - np.clip(far / .046, 0, 1)) ** 2.4) * np.sin(np.arctan2(gap, -inner) / 2); high = np.clip(gap / .125, -1, 1); high = 1.5 * high - .5 * high ** 3; w = .5 - .5 * (part + high * (1 - np.abs(part)))
    return w if raw else w * step((x + .55 * (.72 - z) - .375) / .17) * ramp(.52, .60, z + .15 * (x - .4))


def pleats(p, mid):
    """The folds inside his cheeks, 0 to 1: no two alike, they run from the palate down and into each other."""
    x, y, z = p.T; u = (x + .16 * (z - mid) + .013 * noise(p, .055, 61, 2)) * 92 + 1.7 * np.sign(y); return np.clip(np.abs(np.sin(u)) ** .7 * (.62 + .55 * noise(p * (1, 1, .45), .030, 62, 2)) + .16 * noise(p * (1, 1, .3), .009, 63, 2), 0, 1.2)


def swung(w, far=WIDE):
    """How far a point turns that hangs on the jaw by the share w (the way bones blend a turn), in radians."""
    a = np.radians(far) / 2; return 2 * np.arctan2(w * np.sin(a), 1 - w + w * np.cos(a))


def spin(p, a):
    """Round the hinge by the angle a, nose down."""
    x, z = p[:, 0] - HINGE[0], p[:, 2] - HINGE[1]; c, s = np.cos(a), np.sin(a); return np.stack([HINGE[0] + x * c + z * s, p[:, 1], HINGE[1] - x * s + z * c], 1)


def heat(v, t):
    """Spreads a number along the skin like warmth, by real distance: never across the gap between the lips, and blind to how the triangles lie."""
    k = len(v); rows, cols, vals = [], [], []; own = np.zeros(k)
    for i in range(3):
        a, b, c = (t[:, (i + j) % 3] for j in range(3)); e, f = v[a] - v[c], v[b] - v[c]; twice = np.linalg.norm(np.cross(e, f), axis=1).clip(1e-13); w = (.5 * (e * f).sum(1) / twice).clip(0, 20); rows += [a, b]; cols += [b, a]; vals += [-w, -w]; own += np.bincount(a, twice / 6, k)
    L = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), (k, k)).tocsr(); L = L - diags(np.asarray(L.sum(1)).ravel()); own = own.clip(1e-12)
    def warm(q, far):
        A = (diags(own) + far * far / 2 * L).tocsr(); less = 1 / A.diagonal(); return cg(A, own * q, x0=q, rtol=1e-7, maxiter=1500, M=LinearOperator((k, k), matvec=lambda x: less * x.ravel()))[0]
    return warm


def out_there(p, n):
    """Which way is out for somebody who stands back and does not see the strokes. Pushed along the slopes of every single stroke, the strokes would swell like sausages and the cuts between them would close."""
    some = np.random.default_rng(9).choice(len(p), min(len(p), 60000), replace=False); q = p[some]; tree = cKDTree(q); far, i = tree.query(q, k=96, workers=-1); m = (np.exp(-(far / .022) ** 2)[..., None] * n[some][i]).sum(1); far, i = tree.query(p, k=8, workers=-1); m = (np.exp(-(far / .010) ** 2)[..., None] * m[i]).sum(1); return m / np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]


def gape(p, n, t, d, J):
    """What the bone alone cannot do when he yawns. The corners of the mouth slide far back into the cheeks and apart, so that the opening is as deep as it is high; the chin and the lower lip swell to a thick roll, the gums rise round the teeth, the walls inside lie in folds, and every edge is stroked round. Told as a move of the shut mouth, because the bone turns it afterwards."""
    x, y, z = p.T; ay = np.abs(y); half, mid, front = d["mouth"]; w = jaw(p, d, True); room = hall(x, y, z, front, mid); outside = ramp(.004, .016, room); g = np.zeros_like(p)
    low = step((w - .48) / .50) * ramp(front - .285, front - .150, x); to = np.stack([1.35 * (x - front + .115), .45 * y, z - mid + .008], 1); to /= np.maximum(np.linalg.norm(to, axis=1), .02)[:, None]; g += to * (.062 * low * outside * (1 - .45 * step((ay - .040) / .08)))[:, None]                                    # the chin
    floor = (1 - .5 * outside) * step((w - .5) / .4) * ramp(front - .104, front - .088, x) * ramp(front - .024, front - .054, x) * ramp(.076, .040, ay); g[:, 2] += .90 * floor * np.clip(mid + .008 + .003 * noise(p, .020, 64) - z, 0, .05)      # the gum fills the hollow behind the lower lip: a shelf for the teeth to stand on
    wall = (1 - outside) * ramp(.024, .044, ay) * np.exp(-((z - mid - .005) / .034) ** 2) * ramp(front - .23, front - .17, x) * ramp(front - .040, front - .066, x); g += n * (wall * (.0052 * pleats(p, mid) - .002))[:, None]      # folds down the cheeks
    roof = (1 - outside) * step((.5 - w) / .4) * ramp(.050, .025, ay) * ramp(front - .235, front - .20, x) * ramp(front - .078, front - .098, x); g += n * (roof * .0022 * np.sin((x - .5 * ay) * 330))[:, None]                                    # and ridges across the palate
    line = mouth_line(np.clip(y, -1.2 * half, 1.2 * half), M); roll = np.exp(-(np.hypot(np.maximum(ay - .92 * half, 0), z - line) / .017) ** 2) * outside * ramp(front - .20, front - .15, x) * (1 - .85 * np.exp(-(y / .035) ** 2)); g += n * (.0085 * roll * (1 + .15 * noise(p, .05, 65)))[:, None]      # the lips roll outwards: a thick soft rim all round, only at the teeth it stays thin
    q = spin(p + g, swung(J)); X, Z = q[:, 0] - HINGE[0], q[:, 2] - HINGE[1]; r = np.hypot(X, Z); much = np.clip(4 * w * (1 - w), 0, 1) ** (.42 + .18 * step(w)) * np.clip((r - .05) / .225, 0, 1.1) * ramp(.30, .42, x); k = 1 - .095 * much / np.maximum(r, .02)
    q = np.stack([HINGE[0] + X * k, q[:, 1] + (.034 * much * (1.20 - .5 * w) + .021 * step((.42 - w) / .30) * ramp(front - .15, front - .07, x) * np.exp(-((z - mid - .012) / .034) ** 2)) * np.tanh(y / .04) * np.exp(-(np.maximum(ay - .08, 0) / .05) ** 2), HINGE[1] + Z * k + .016 * much * np.clip(1 - np.abs(w - .22) / .22, 0, 1) ** .7 * np.exp(-((z - mid) / .050) ** 2)], 1)
    lips = ramp(.045, .022, np.abs(z - mouth_line(np.clip(y, -1.2 * half, 1.2 * half), M))) * ramp(front - .15, front - .10, x) * ramp(1.75 * half, 1.35 * half, ay); warm = heat(q, t); soft = np.stack([warm(k, .0085) for k in q.T], 1); q = q + (soft - q) * np.maximum(lips * (1 - .75 * np.exp(-(y / .016) ** 2) * (z > mid)), np.maximum(.35 * (1 - outside), .8 * low * ramp(front - .20, front - .15, x)))[:, None]; g = spin(q, -swung(J)) - p; warm = heat(p, t); return np.stack([warm(k, .004) for k in g.T], 1)


def bite(p, d, J, warm):
    """A rodent's mouth is small: when he chews only the middle half of it opens, as wide as his two big teeth, and towards the corners the lips stay on each other. The bone opens the whole line, so this gives back what is too much: where every spot would be if the jaw had taken it along through a small round mouth. The corners of that one stay up by the skull, or he would pull a long face."""
    x, y, z = p.T; half, mid, front = d["mouth"]; gap = z - mouth_line(np.clip(y, -1.2 * half, 1.2 * half), M); w = jaw(p, d, wide=.52); w = w - .13 * np.exp(-(np.hypot(.52 * half - np.abs(y), gap) / .030) ** 2) * (w > 0) * w / .5
    g = spin(spin(p, swung(warm(w, .006), BITE)), -swung(J, BITE)) - p; q = np.zeros_like(p); q[:, 2] = -np.sign(gap) * .0027 * np.exp(-(gap / .022) ** 2) * ramp(.44 * half, .66 * half, np.abs(y)) * ramp(1.3 * half, 1.05 * half, np.abs(y)) * ramp(front - .12, front - .08, x); return g, q      # and there he presses them together, as soon as the jaw moves, so that the long line of the shut mouth gets shorter while he chews


def main():
    d = dict(np.load(OUT / "form.npz")); s_ = np.load(OUT / "skin.npz"); v, t, p = s_["v"].astype(np.float64), s_["t"], s_["even"].astype(np.float64); n = normals(v, t); half, mid, front = d["mouth"]; out = {}; x, y, z = p.T; wide = out_there(p, n)
    bell = lambda at, r: np.exp(-(((p - np.array(at)) / np.array(r)) ** 2).sum(1))[:, None]
    for s, side in ((1, "left"), (-1, "right")):
        out["blink " + side], out["wide " + side] = lids(p, d, s); T = d["turn"][0 if s > 0 else 1]; e = np.array(d["eye"]) * (1, s, 1); w = bell(e + T.T @ np.array([0, .056, .030]), (.050, .035, .030)); out["brow " + side] = w * np.array([-.001, 0, .012])
        c = np.array([front - .022, s * half * 1.08, mid + .004]); w = bell(c, (.045, .030, .022)); w2 = bell((.50, s * .11, mid + .050), (.06, .05, .04)); out["smile " + side] = w * np.array([-.010, s * .004, .013]) + w2 * wide * .008
    nose = ramp(.56, .66, x + .2 * (z - .84))[:, None] * bell((.66, 0, .845), (.12, .12, .055)); out["sniff"] = nose * np.array([-.002, 0, .007]) + sum(bell((front - .01, s * .064, .853), (.05, .022, .020)) * np.array([0, s * .004, .002]) for s in (1, -1))
    lip = bell((front, 0, mid + .02), (.07, .075, .026)) * (z > mouth_line(y, M))[:, None]; out["lip up"] = lip * np.array([-.003, 0, .013])
    out["breath"] = wide * (.011 * (np.exp(-(((x - .06) / .24) ** 2 + ((z - .36) / .20) ** 2)) * ramp(.08, .24, z) if SIT and not hasattr(own(), "breath") else own().breath(p) if SIT else np.exp(-(((x + .16) / .30) ** 2)) * ramp(.33, .60, height(*p.T)) * ramp(.36, .20, x)))[:, None]      # the flanks; sitting, they are further forward and he is upright
    warm = heat(v, t); J = warm(jaw(p, d), .010); out["gape"] = gape(p, n.astype(np.float64), t, d, J); out["bite"], out["press"] = bite(p, d, J, warm)
    paws = 1 - apart(p); out["gape"] *= paws[:, None]; out["bite"] *= paws[:, None]; out["press"] *= paws[:, None]; J *= paws          # front legs that reach out under his chin do not yawn with him
    for k in ("sniff", "lip up", "smile left", "smile right"): out[k] = np.stack([warm(q, .006) for q in out[k].T], 1)
    # grain: where the material thinks a spot lies. Half way to the open mouth, or the pebbles on the lips would be pulled into streaks when he yawns
    np.savez(OUT / "face.npz", names=np.array(list(out)), move=np.stack([q.astype(np.float32) for q in out.values()]), jaw=J.astype(np.float32), grain=(stood(v) + spin(p + .6 * out["gape"], .55 * swung(J)) - p).astype(np.float32)); print({k: float(np.linalg.norm(q, axis=1).max().round(4)) for k, q in out.items()}, "jaw", float(J.sum().round(1)))


if __name__ == "__main__":
    main()
