"""What his face can do: lids that slide over the eyeball, a jaw, a smile, brows, a sniff, and a chest that breathes.

    ../../tools/venv/bin/python face.py      reads raw/skin.npz and raw/form.npz, writes raw/face.npz: for every control how far each point of the skin moves, and what the jaw takes along
"""
import numpy as np
from form import OUT, opening
from helpers import normals, ramp, spread, unit
from skin import in_eye, line_of_mouth, straight

step = lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1))


def blink(p, d, s):
    """The upper lid turns down round the ball until it meets the lower one, which comes up a little."""
    a, b, o = in_eye(p, d, s); r = .0498; at_ = np.clip(a, -.037, .042); up, low = opening(at_, s); deep = lambda h: np.arctan2(h, np.sqrt(np.maximum(r * r - at_ * at_ - h * h, 1e-6))); up, low = deep(up + .0012), deep(low - .0012); gap = np.maximum(up - low, 0) * ramp(.062, .036, a) * ramp(-.056, -.030, a)
    at = np.arctan2(b, o); dist = np.sqrt(a * a + b * b + o * o); hold = ramp(.098, .070, dist) * ramp(.038, .042, dist) * (o > -.004); above, below = -.86 * gap * (1 - step((at - up) / .92)), .17 * gap * (1 - step((low - at) / .55)); part = step((at - low - .18 * (up - low)) / np.maximum(.64 * (up - low), 1e-4)); turn = (above * part + below * (1 - part)) * hold      # the flesh in the corner is pressed together between the lids
    q = np.hypot(b, o); T = d["turn"][0 if s > 0 else 1]; ahead = 1 if T[0][0] > 0 else -1; move = np.stack([np.zeros(len(p)), q * np.sin(at + turn) - b, q * np.cos(at + turn) - o], 1); return move @ T


def jaw(p, d):
    """1 on the chin and the lower lip, 0 on the upper lip and the skull; at the corners and in the cheeks it runs over softly."""
    x, y, z = p.T; half, mid, front = d["mouth"]; u = np.abs(y) / half; wide = .0012 + .075 * step((u - .86) / .9) + .060 * step((front - .085 - x) / .10); gap = z - line_of_mouth(np.clip(y, -1.25 * half, 1.25 * half), d) + .22 * wide
    raw = step(.5 - gap / (2 * wide)); round_ = .88 * step((u - .18) / .92) * np.exp(-(gap / .050) ** 2) * ramp(front - .20, front - .09, x); raw = raw + (.5 - raw) * round_      # towards the corners the lips part less: an open mouth is round
    return raw * step((x + .55 * (.72 - z) - .375) / .17) * ramp(.52, .60, z + .15 * (x - .4))


def main():
    d = dict(np.load(OUT / "form.npz")); s_ = np.load(OUT / "skin.npz"); v, t = s_["v"].astype(np.float64), s_["t"]; p = straight(v); n = normals(v, t); a = spread(t, len(v)); half, mid, front = d["mouth"]; out = {}; x, y, z = p.T
    bell = lambda at, r: np.exp(-(((p - np.array(at)) / np.array(r)) ** 2).sum(1))[:, None]
    for s, side in ((1, "left"), (-1, "right")):
        out["blink " + side] = blink(p, d, s); T = d["turn"][0 if s > 0 else 1]; e = np.array(d["eye"]) * (1, s, 1); w = bell(e + T.T @ np.array([0, .056, .030]), (.050, .035, .030)); out["brow " + side] = w * np.array([-.001, 0, .012])
        c = np.array([front - .022, s * half * 1.08, mid + .004]); w = bell(c, (.045, .030, .022)); w2 = bell((.50, s * .11, mid + .050), (.06, .05, .04)); out["smile " + side] = w * np.array([-.010, s * .004, .013]) + w2 * n * .008
    nose = ramp(.56, .66, x + .2 * (z - .84))[:, None] * bell((.66, 0, .845), (.12, .12, .055)); out["sniff"] = nose * np.array([-.002, 0, .007]) + sum(bell((front - .01, s * .050, .846), (.05, .020, .018)) * np.array([0, s * .004, .002]) for s in (1, -1))
    lip = bell((front, 0, mid + .02), (.07, .075, .026)) * (z > line_of_mouth(y, d))[:, None]; out["lip up"] = lip * np.array([-.003, 0, .013])
    out["breath"] = n * (.011 * np.exp(-(((x + .16) / .30) ** 2)) * ramp(.25, .50, z) * ramp(.36, .20, x))[:, None]
    J = jaw(p, d)
    for _ in range(3): J = J + .5 * (a @ J - J)
    np.savez(OUT / "face.npz", names=np.array(list(out)), move=np.stack([q.astype(np.float32) for q in out.values()]), jaw=J.astype(np.float32)); print({k: float(np.linalg.norm(q, axis=1).max().round(4)) for k, q in out.items()}, "jaw", float(J.sum().round(1)))


if __name__ == "__main__":
    main()
