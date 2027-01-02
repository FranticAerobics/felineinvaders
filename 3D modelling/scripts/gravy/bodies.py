"""Gravy's bodies, and which of them is being built. One head, six figures on four bodies: clay animators swap the figure when a pose asks for another shape, because clay that is bent too far shows it.

GRAVY=sitting, lying or reaching in the environment picks one, without it he stands on all fours. A fifth figure, GRAVY=yawning, is the one that sits with his mouth modelled wide open; it is made out of the sitting one, see yawning.py. And a sixth, GRAVY=walking, is the standing one in the middle of a step: the same trunk, only his legs are set another way (STRIDE), and whoever asks about his coat gets the answer of the one that stands (stands). A body of its own is a file here with that name, and every one of them knows the same words:
masses (the form), way (which way the strokes run), strokes, leg, under, grazed, head, pale, SHIN (what the coat and the colours ask); and if it needs them after (what is laid on when his face is done), loose (where the clay may be a little crooked), apart (what lies next to his face and is not a part of it), mass (on which piece of clay a spot is: no stroke runs over the fold between two) and breath (where his flanks move). Bones of its own, seat and weights, go into <name>_bones.py: Blender's Python reads that one, and it has numpy but no scipy.
His head never moves: whatever is measured on it fits all four. So it is the floor that is in another place.
"""
import importlib, os
from pathlib import Path

import numpy as np

NAME = os.environ.get("GRAVY") or "standing"; SIT = NAME not in ("standing", "walking")       # does he have a body of its own
#             the floor, and the corners of the block of clay he is cut out of
ROOM = dict(standing=(None, (-.85, -.36, -.345), (.76, .36, 1.14)),
            sitting=(-.07, (-.62, -.42, -.10), (.76, .42, 1.14)),
            lying=(.4165, (-.83, -.70, .07), (.80, .34, 1.14)),
            reaching=(-.555, (-.57, -.36, -.585), (.89, .36, 1.14)))
ROOM["yawning"], ROOM["walking"] = ROOM["sitting"], ROOM["standing"]; LIKE = "sitting" if NAME == "yawning" else NAME      # whose words count: the one that yawns sits
FLOOR, LO, HI = ROOM[NAME]
# When he lies, his head is tipped, turned and leaned to one side, and his head is what never moves: so it is the room that is tilted round him. Three rows: forward along his back, to his left, up; and what is taken off after that. How far his nose hangs down and where it points is read off the picture where he sleeps; to the side he leans only a little (six degrees), or his chin would stand on one corner: it lies flat, and so deep that it is pressed (lying.after).
TILT = dict(lying=(((.8543, .3113, .4162), (-.3263, .9445, -.0366), (-.4045, -.1045, .9085)), (.1468, -.1023, .3518)),
            standing=(((.98481, 0, .17365), (0, 1, 0), (-.17365, 0, .98481)), (.1099, 0, -.2163)))      # standing, he carries his nose ten degrees down on all his sheets. He is built like that: a neck that a pose has to bend pulls his nape apart
STEP = dict(fore=(0., .022), hind=(-.004, -.016))      # standing he is no table: how far ahead his right and his left foot are. The form is built like that and the bones have to know
# Walking: how much further ahead each foot is than when he stands, his right and his left. One moment of a slow walk, read off the picture where he pulls his cart: the left front foot has just come down far in front, the right hind foot is about to leave the ground behind him, the other two carry him. And with his legs apart he stands lower, in front more than behind: by so many degrees the ground comes up to meet him, and that high it is under his shoulder.
STRIDE = dict(fore=(-.070, .125), hind=(-.185, .060)); MEETS = (2.2, .10, .060); WALKS = NAME == "walking"
# The foot that pushes off: its heel is up, by this many degrees, and only the toes are still on the ground. So the shin leans over them and the hock is a corner behind, or the leg would be a post that was set too far back.
OFF = dict(side=-1, up=34., toes=.052, foot=(-.564, .160, .26)); BALL = .012


def rolls(x, z, back=False):
    """That foot, seen from itself: from where a spot lies when it stands flat to where it is with the heel up, or the other way round (back)."""
    p, a = OFF["toes"], np.radians(OFF["up"]); much = lambda x: a * (lambda t: t * t * (3 - 2 * t))(np.clip((p + .022 - x) / .060, 0, 1)); u, w = x - p, z - BALL
    if not back: t = much(x); return p + np.cos(t) * u + np.sin(t) * w, BALL - np.sin(t) * u + np.cos(t) * w
    q = p + np.cos(a) * u - np.sin(a) * w      # high up over the toes it is the shin, not the air in front of a flat foot
    for _ in range(9): t = much(q); q = p + np.cos(t) * u - np.sin(t) * w
    return q, BALL + np.sin(t) * u + np.cos(t) * w


a = np.radians(MEETS[0]); D = np.array(((np.cos(a), 0, np.sin(a)), (0, 1, 0), (-np.sin(a), 0, np.cos(a)))); q, o = (np.array(k) for k in TILT["standing"]); TILT["walking"] = (tuple(map(tuple, D @ q)), tuple(D @ (o + (MEETS[1], 0, MEETS[2])) - (MEETS[1], 0, 0)))
GRAVY = Path(__file__).resolve().parents[2] / "models" / "gravy"; RAW = Path(os.environ["GRAVY_RAW"]) if os.environ.get("GRAVY_RAW") else GRAVY / "raw" / (NAME if NAME != "standing" else "")      # GRAVY_RAW: another folder, for a try that leaves the real one alone
ASLEEP = NAME == "lying"                                               # this one was modelled to sleep: his eyes are shut, and only to peek does he open one
SUNK = .013                                                            # how far the ball of an eye goes in while the lids shut: they cannot lie flat in his face over a ball that stands out of it


def upright(x, y, z):
    """From the frame of his head, in which all of him is built, to the room he is in: along, across, and up from the floor."""
    if NAME not in TILT: return x, y, z - FLOOR
    return tuple(sum(k * q for k, q in zip(row, (x, y, z)) if k) - o for row, o in zip(*TILT[NAME]))


def room(p):
    """The same for a list of spots."""
    return np.stack(upright(*np.asarray(p, float).T), 1)


def back(p, ways=False):
    """And the other way round: spots of the room he is in, or directions there (ways), in the frame of his head."""
    if NAME not in TILT: return np.asarray(p, float) + (0 if ways else np.array([0, 0, FLOOR]))
    rows, off = (np.array(k) for k in TILT[NAME]); return np.einsum("...i,ij->...j", np.asarray(p, float) + (0 if ways else off), rows)


def trunk(x, y, z):
    """From the room he is in to the one he stands in, as his trunk sees it: nothing of it bends when he walks. The same room for everybody else."""
    if not WALKS: return x, y, z
    (c, _, s), (u, v) = D[0], (x - MEETS[1], z); return MEETS[1] + c * u - s * v, y, MEETS[2] + s * u + c * v


def strides(p):
    """Where a spot of the one that stands is when he walks, both in their rooms. His trunk goes along as it is, a foot stays flat and goes ahead by its stride, and between the wrist and the shoulder the leg leans from the one to the other. A leg is what is near its middle line, and further down everything."""
    p = np.asarray(p, float)
    if not WALKS: return p
    x, y, z = np.moveaxis(p, -1, 0); soft = lambda q: np.clip(q, 0, 1) ** 2 * (3 - 2 * np.clip(q, 0, 1)); fore = x > -.22; mid = np.where(fore, .134, np.interp(z, (.2, .4), (-.60, -.54))); far = sum(np.where(fore == (k == "fore"), np.where(y > 0, STRIDE[k][1], STRIDE[k][0]), 0.) for k in STRIDE)
    on = np.maximum(soft((.27 - np.abs(x - mid)) / .16) * soft(np.abs(y) / .05), soft((.26 - z) / .05)); up = np.clip((z - .07) / .43, 0, 1); up = 1 - on * (1 - up); body = (p - (MEETS[1], 0, MEETS[2])) @ D.T + (MEETS[1], 0, 0); 
    here = (y * OFF["side"] > 0) & ~fore; low = np.stack([x + far, y, z], -1)
    if here.any():      # along the foot, which is turned outwards
        X, Y, t = OFF["foot"]; e, g = x - X, np.abs(y) - Y; on_ = np.cos(t) * e + np.sin(t) * g; off = np.cos(t) * g - np.sin(t) * e; a, b = rolls(on_, z); lifted = np.stack([X + np.cos(t) * a - np.sin(t) * off + far, OFF["side"] * (Y + np.sin(t) * a + np.cos(t) * off), b], -1); u2 = soft((z - .17) / .34); u2 = 1 - on * (1 - u2); up = np.where(here, u2, up); low = np.where(here[..., None], lifted, low)
    return up[..., None] * body + (1 - up)[..., None] * low


def stands(p):
    """For a spot of his skin: where it is in the room of the one that stands, on his trunk and on his legs. All the tables about his coat and his bones are written there."""
    q = room(p)
    if not WALKS: return q
    s = np.stack(trunk(*q.T), 1)
    for _ in range(30): s = s + (q - strides(s))
    return s


def sets(p, ways=None):
    """And back: a spot in the room of the one that stands, as it lies on this one, in the frame of his head. ways: directions there, for spots of the skin that stands() has told."""
    if ways is None: return back(strides(p))
    return back(ways if not WALKS else (strides(p + .002 * ways) - strides(p)) / .002, ways=True)


def height(x, y, z):
    """How high above the floor a spot is."""
    return upright(x, y, z)[2]


def blend(name=NAME): return GRAVY / ("gravy.blend" if name == "standing" else f"gravy-{name}.blend")


def own():
    """The body in hand. The one that yawns sits, on a trunk of his own that leans back."""
    m = importlib.import_module(LIKE)
    if NAME == "yawning": importlib.import_module("yawning").seat(m)
    return m


def own_bones(word, usual):
    """seat or weights out of <name>_bones.py, or the usual one of rig.py where the body has none of its own."""
    return getattr(importlib.import_module(LIKE + "_bones"), word, usual) if (Path(__file__).parent / f"{LIKE}_bones.py").exists() else usual
