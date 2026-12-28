# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The bones of the one that stands at a table (reaching.py is his shape). Blender reads this, so there is nothing here that needs more than numpy."""
import numpy as np

EDGE = .655, .310                                                       # the same edge as in reaching.py
WRIST = {1: (.675, .158), -1: (.693, .150)}                              # where his front feet lie on it, his left and his right
HEEL = {1: (-.188, .150), -1: (-.243, .146)}


def seat(b, F):
    """The same head and the same names, on a back that leans forward. His hind feet belong to the ground: whatever he does up there, they stay, and between them and his hips the haunch gives. The front feet hang on goals of their own: they stay on the table or leave it, one by one."""
    b = {k: v for k, v in b.items() if k.split(".")[0] not in ("thigh", "shin", "foot", "foot goal")}
    b.update({"root": ((-.15, 0, F), (.15, 0, F), None, False), "hips": ((-.20, 0, -.14), (-.12, 0, .10), "root", True), "belly": ((-.12, 0, .10), (.05, 0, .34), "hips", True), "chest": ((.05, 0, .34), (.17, 0, .59), "belly", True), "neck": ((.17, 0, .59), (.235, 0, .775), "chest", True), "head": ((.235, 0, .775), (.555, 0, .915), "neck", True)})
    for s, k in ((1, ".L"), (-1, ".R")):
        (x, y), (h, g) = WRIST[s], HEEL[s]; b.update({"arm" + k: ((.270, s * .165, .460), (.418, s * .194, .286), "chest", True), "forearm" + k: ((.418, s * .194, .286), (x, s * y, EDGE[1] + .037), "arm" + k, True), "hand" + k: ((x, s * y, EDGE[1] + .037), (x + .125, s * y, EDGE[1] + .016), None, True), "hand goal" + k: ((x, s * y, EDGE[1] + .037), (x, s * y, EDGE[1] + .137), "root", False),
                  "foot" + k: ((h, s * g, F + .142), (h + .120, s * g, F + .040), "root", True)})
    return b


def weights(v, bones):
    """How much of each bone every point of the skin follows."""
    from rig import past, soft, up_the_back
    x, y, z = v.T; own = up_the_back(v, bones, (("head", .26 + .06 * soft((.34 - x) / .20), (.31, 0, .755), (.62, 0, .78)), ("neck", .34), ("chest", .40), ("belly", .36)))
    for s, k in ((1, ".L"), (-1, ".R")):
        foot = soft((-.045 - z) / .24) * soft((y * s - .015) / .09)      # the leg gives all the way from the haunch to the heel
        line = np.array([bones["arm" + k][0], bones["forearm" + k][0], bones["hand" + k][0], bones["hand" + k][1]]); run, off, along = 0, [], []
        for p, q in zip(line, line[1:]): t = np.clip((v - p) @ (q - p) / ((q - p) @ (q - p)), 0, 1); off.append(np.linalg.norm(v - p - t[:, None] * (q - p), axis=1)); along.append(run + t * np.linalg.norm(q - p)); run += np.linalg.norm(q - p)
        off, along = np.array(off), np.array(along); near = np.exp(-(off - off.min(0)) / .022); near /= near.sum(0); far, at = (off * near).sum(0), (along * near).sum(0)      # in the crook of the arm a spot belongs to both halves of it, or the skin would tear there
        arm = soft((np.interp(at, (0, .20, .32), (.165, .165, .155)) - far) / .085) * soft((at - .01) / .22) * soft((y * s - .045) / .08); arm = np.maximum(arm, soft((x - .525) / .06) * soft((.56 - z) / .04) * (y * s > 0))
        for j in own: own[j] = own[j] * (1 - foot) * (1 - arm)
        low, hand = past(v, bones, "forearm" + k, .15, None, (.86, 0, -.10)), soft((x - line[2, 0] + .045) / .055); own.update({"foot" + k: foot, "arm" + k: arm * (1 - low), "forearm" + k: arm * low * (1 - hand), "hand" + k: arm * low * hand})
    whole = sum(own.values()); return {k: w / whole for k, w in own.items()}
