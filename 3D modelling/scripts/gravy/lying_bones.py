# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The bones of the one that sleeps (lying.py is his shape). Blender reads this, so there is nothing here that needs more than numpy.

He was modelled lying down, so the bones only have to let him breathe, stir, and lift his head a little. Everything that lies on the ground belongs to the ground.
"""
import numpy as np
from bodies import RAW, TILT, upright

ELBOW, WRIST, TIP = ({1: (.120, .236, .066), -1: (.095, .226, .066)}, {1: (.452, .160, .050), -1: (.372, .240, .050)}, {1: (.578, .098, .020), -1: (.517, .255, .020)})      # his left front leg and his right one, as in lying.py


def back(*q):
    """From the room he lies in to the frame of his head, in which the bones are put."""
    B, o = (np.array(k) for k in TILT["lying"]); return tuple((np.array(q, float) + o) @ B)


def seat(b, F):
    """The same head and the same names, on a back that lies flat."""
    b = {k: v for k, v in b.items() if k.split(".")[0] not in ("thigh", "shin", "foot", "foot goal", "hand goal")}
    line = [back(-.62, 0, .28), back(-.40, 0, .34), back(-.10, 0, .36), back(.19, 0, .33), (.235, 0, .775), (.555, 0, .915)]
    b.update({"root": (back(-.15, 0, 0), back(.15, 0, 0), None, False), **{k: (p, q, up, True) for k, p, q, up in zip(("hips", "belly", "chest", "neck", "head"), line, line[1:], ("root", "hips", "belly", "chest", "neck"))}})
    for s, k in ((1, ".L"), (-1, ".R")):
        e, w, t = (back(q[s][0], s * q[s][1], q[s][2]) for q in (ELBOW, WRIST, TIP)); b.update({"arm" + k: (back(.21, s * .16, .24), e, "chest", True), "forearm" + k: (e, w, "root", True), "hand" + k: (w, t, "forearm" + k, True)})
    return b


def weights(v, bones):
    """How much of each bone every point of the skin follows. The back hands over from bone to bone across wide bands; the front legs stay on the ground whatever the head does."""
    from rig import past, soft, up_the_back
    own = up_the_back(v, bones, (("head", .22, (.265, 0, .730), (.80, 0, .60)), ("neck", .30), ("chest", .34), ("belly", .36))); x, y, z = upright(*v.T); paw = np.load(RAW / "skin.npz")["paw"]
    for s, k in ((1, ".L"), (-1, ".R")):
        e, w, t = (np.array((q[s][0], s * q[s][1])) for q in (ELBOW, WRIST, TIP)); u = (w - e) / np.linalg.norm(w - e); far = (np.c_[x, y] - e) @ u; low = paw * soft((far + .02) / .16) * soft((.16 - z) / .06) * (y * s > 0); hand = soft((far - np.linalg.norm(w - e) + .03) / .06)
        for j in own: own[j] = own[j] * (1 - low)
        own.update({"arm" + k: 0 * low, "forearm" + k: low * (1 - hand), "hand" + k: low * hand})
    down = soft((.10 - z) / .08) * (1 - soft((own["head"] + own["neck"]) / .5))      # what he lies on does not move with him
    if "root" in bones: own["hips"] = own["hips"] + 0 * down
    whole = sum(own.values()); return {k: w / whole for k, w in own.items()}


def folds(body, arm):
    """He never yawns here, so nothing has to be stretched over."""
