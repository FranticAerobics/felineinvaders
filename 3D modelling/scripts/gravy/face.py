"""What his face can do: lids that slide over the eyeball, a jaw, a smile, brows, a sniff, and a chest that breathes.

    ../../tools/venv/bin/python face.py      reads raw/skin.npz and raw/form.npz, writes raw/face.npz: for every control how far each point of the skin moves, and what the jaw takes along
"""
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import LinearOperator, cg
from form import OUT, SLIT, measures, mouth_line, opening
from helpers import normals, ramp

M = measures(); step = lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1))


def in_eye(p, d, s):
    """Along (to the nose), up, out, seen from the middle of the eyeball; s is the side."""
    T = d["turn"][0 if s > 0 else 1]; q = (p - np.array(d["eye"]) * (1, s, 1)) @ T.T; q[:, 0] *= 1 if T[0][0] > 0 else -1; return q.T


def lids(p, d, s):
    """The lids turn round the ball. Two moves: shut, where the upper one comes down on the lower one, which rises a little; and wide, where they go apart until the eye is round."""
    a, b, o = in_eye(p, d, s); r = float(d["ball"]) + .006; at_ = np.clip(a, *SLIT); up, low = opening(at_, s); deep = lambda h: np.arctan2(h, np.sqrt(np.maximum(r * r - at_ * at_ - h * h, 1e-6))); rim = .0012 * np.sqrt(np.clip(1 - np.where(at_ > 0, at_ / SLIT[1], at_ / SLIT[0]) ** 2, 0, 1)); up, low = deep(up + rim), deep(low - rim); near = ramp(SLIT[1] + .015, SLIT[1] - .002, a) * ramp(SLIT[0] - .015, SLIT[0] + .002, a); gap = np.maximum(up - low, 0) * near; arc = np.sqrt(np.clip(1 - np.where(a > 0, a / (SLIT[1] + .007), a / (SLIT[0] - .007)) ** 2, 0, 1)) * near
    at = np.arctan2(b, o); dist = np.sqrt(a * a + b * b + o * o); hold = ramp(2.12 * r, 1.56 * r, dist) * ramp(.73 * r, .81 * r, dist) * ramp(-.012, .004, o); upper, lower = 1 - step((at - up) / .92), 1 - step((low - at) / .55); part = step((at - low - .18 * (up - low)) / np.maximum(.64 * (up - low), 1e-4)); q = np.hypot(b, o); T = d["turn"][0 if s > 0 else 1]
    def go(above, below): turn = (above * upper * part + below * lower * (1 - part)) * hold; return np.stack([np.zeros(len(p)), q * np.sin(at + turn) - b, q * np.cos(at + turn) - o], 1) @ T
    return go(-.74 * gap, .10 * gap), go(.34 * arc, -.10 * arc)      # shut, the line between them stays: dark, long, a little curved


def jaw(p, d):
    """1 on the chin and the lower lip, 0 on the upper lip and the skull; at the corners and in the cheeks it runs over softly."""
    x, y, z = p.T; half, mid, front = d["mouth"]; u = np.abs(y) / half; wide = .0012 + .075 * step((u - .86) / .9) + .060 * step((front - .085 - x) / .10); gap = z - mouth_line(np.clip(y, -1.2 * half, 1.2 * half), M) + .22 * wide
    raw = step(.5 - gap / (2 * wide)); round_ = .90 * step((u - .42) / .70) * np.exp(-(gap / .050) ** 2) * ramp(front - .20, front - .09, x); raw = raw + (.5 - raw) * round_      # towards the corners the lips part less: an open mouth is round
    return raw * step((x + .55 * (.72 - z) - .375) / .17) * ramp(.52, .60, z + .15 * (x - .4))


def heat(v, t):
    """Spreads a number along the skin like warmth, by real distance: never across the gap between the lips, and blind to how the triangles lie."""
    k = len(v); rows, cols, vals = [], [], []; own = np.zeros(k)
    for i in range(3):
        a, b, c = (t[:, (i + j) % 3] for j in range(3)); e, f = v[a] - v[c], v[b] - v[c]; twice = np.linalg.norm(np.cross(e, f), axis=1).clip(1e-13); w = (.5 * (e * f).sum(1) / twice).clip(0, 20); rows += [a, b]; cols += [b, a]; vals += [-w, -w]; own += np.bincount(a, twice / 6, k)
    L = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), (k, k)).tocsr(); L = L - diags(np.asarray(L.sum(1)).ravel()); own = own.clip(1e-12)
    def warm(q, far):
        A = (diags(own) + far * far / 2 * L).tocsr(); less = 1 / A.diagonal(); return cg(A, own * q, x0=q, rtol=1e-7, maxiter=1500, M=LinearOperator((k, k), matvec=lambda x: less * x.ravel()))[0]
    return warm


def main():
    d = dict(np.load(OUT / "form.npz")); s_ = np.load(OUT / "skin.npz"); v, t, p = s_["v"].astype(np.float64), s_["t"], s_["even"].astype(np.float64); n = normals(v, t); half, mid, front = d["mouth"]; out = {}; x, y, z = p.T
    bell = lambda at, r: np.exp(-(((p - np.array(at)) / np.array(r)) ** 2).sum(1))[:, None]
    for s, side in ((1, "left"), (-1, "right")):
        out["blink " + side], out["wide " + side] = lids(p, d, s); T = d["turn"][0 if s > 0 else 1]; e = np.array(d["eye"]) * (1, s, 1); w = bell(e + T.T @ np.array([0, .056, .030]), (.050, .035, .030)); out["brow " + side] = w * np.array([-.001, 0, .012])
        c = np.array([front - .022, s * half * 1.08, mid + .004]); w = bell(c, (.045, .030, .022)); w2 = bell((.50, s * .11, mid + .050), (.06, .05, .04)); out["smile " + side] = w * np.array([-.010, s * .004, .013]) + w2 * n * .008
    nose = ramp(.56, .66, x + .2 * (z - .84))[:, None] * bell((.66, 0, .845), (.12, .12, .055)); out["sniff"] = nose * np.array([-.002, 0, .007]) + sum(bell((front - .01, s * .064, .853), (.05, .022, .020)) * np.array([0, s * .004, .002]) for s in (1, -1))
    lip = bell((front, 0, mid + .02), (.07, .075, .026)) * (z > mouth_line(y, M))[:, None]; out["lip up"] = lip * np.array([-.003, 0, .013])
    out["breath"] = n * (.011 * np.exp(-(((x + .16) / .30) ** 2)) * ramp(.25, .50, z) * ramp(.36, .20, x))[:, None]
    warm = heat(v, t); J = warm(jaw(p, d), .013)
    for k in ("sniff", "lip up", "smile left", "smile right"): out[k] = np.stack([warm(q, .006) for q in out[k].T], 1)
    np.savez(OUT / "face.npz", names=np.array(list(out)), move=np.stack([q.astype(np.float32) for q in out.values()]), jaw=J.astype(np.float32)); print({k: float(np.linalg.norm(q, axis=1).max().round(4)) for k, q in out.items()}, "jaw", float(J.sum().round(1)))


if __name__ == "__main__":
    main()
