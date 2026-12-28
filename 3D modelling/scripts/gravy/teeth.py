# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Where his teeth stand, in one place: rig.py makes them out of these numbers, and the clay round their roots is swollen and dirty in the same spots (form.py, yawning.py, paint.py). Only numpy, so Blender's Python can read it too.

Everything is measured on him with his mouth shut: x from the front of the lips (mouth[2]), z from the line between them (mouth[1]), y to his left. OPEN is how much further out they are when he opens wide; upper ones then go with the skull, lower ones with the jaw.
"""
import numpy as np

#       y      up or down  half as wide  long  leans out  worn corner  line down its face
UP = ((.0144, 0, .0148, .0645, .02, .045, 0.), (-.0158, .0010, .0162, .0668, .03, -.050, 0.))      # two big ones that read as one block with a line in it, a little crooked
#       y      half as wide  leans out  long  how far it comes up
LOW = ((.0182, .0182, .08, .0250, .034), (.0004, .0168, .02, .0225, .030), (-.0176, .0190, -.12, .0250, .036))      # three blunt pegs below, none like the other, standing shoulder to shoulder, with only a notch between their tips
BACK_UP, HIGH_UP, OPEN_UP = -.0740, .0900, (.023, -.0555)              # the root of an upper one: how far behind the lips, how high, and how far forward and down it goes when he opens wide
BACK_LOW, HIGH_LOW, OPEN_LOW = -.1060, -.0365, (.049, .019)             # and of a lower one; at the sides they stand a little further back, by 5 y y
SET_UP, SET_LOW = (.0205, .0310), .46                                   # the mouth that was modelled open (yawning.py): his lip rises in the middle, so the upper ones sit higher and so far forward that they come out from under it; the lower ones lean forward, out of the lip


def feet(up):
    """Where the teeth come out of the gum when his mouth is modelled open: x, y, z and how wide and deep they are there."""
    if up: return [(BACK_UP + OPEN_UP[0] + SET_UP[0] - .002, y, .022 + dz, wide, .0132) for y, dz, wide, *_ in UP]
    return [(BACK_LOW + OPEN_LOW[0] - 5 * y * y, 1.2 * y, -.004, wide, .0145) for y, wide, *_ in LOW]


def swollen(x, y, z, front, mid, up):
    """The clay round their roots, pushed up against them with a finger: about how far a spot lies outside of it. No two lumps are alike."""
    f = None
    for k, (a, b, c, wide, deep) in enumerate(feet(up)):
        s = 1 if up else -1; r = (deep + .0095 + .0010 * np.sin(5 * k + s), wide + .0062 + .0009 * np.cos(3 * k), .0135); g = (np.sqrt(((x - front - a) / r[0]) ** 2 + ((y - b) / r[1]) ** 2 + ((z - mid - c - s * .0100) / r[2]) ** 2) - 1) * min(r); f = g if f is None else np.minimum(f, g)
    return f + .0007 * np.sin(x * 410 + 2 * np.sin(y * 330)) * np.sin(z * 380 + y * 290 + 1)


def gum_up(x, y, z, front, mid): return swollen(x, y, z, front, mid, True)
def gum_low(x, y, z, front, mid): return swollen(x, y, z, front, mid, False)


def folds(x, y, z):
    """The soft creases of his cheeks when his mouth is modelled open, seen from the skull like yawning.hollow(): how far the wall comes into the room. Pushed together with a thumb from the corner of the mouth: long ones that run down along the lips, a short one that laps over near the jaw, and none like the one on the other side."""
    out = 0.
    for side, at, slant, bow, wide, high, lo, hi in ((1, .556, -.10, 1.6, .0052, .0030, .575, .720), (1, .536, .02, 1.1, .0060, .0036, .560, .705), (1, .508, .12, .7, .0075, .0034, .570, .735), (1, .470, .20, .3, .0095, .0030, .590, .730), (1, .553, .95, 0., .0048, .0050, .578, .618),
                                                     (-1, .551, -.04, 1.4, .0058, .0034, .565, .715), (-1, .522, .08, .9, .0066, .0032, .580, .730), (-1, .486, .10, .5, .0085, .0034, .565, .720), (-1, .546, -.85, 0., .0050, .0042, .585, .625)):
        u = (x - at - slant * (z - .640) - bow * (z - .640) ** 2 - .0022 * np.sin(z * 118 + 31 * at)) / wide; t = np.clip((z - lo) / (hi - lo), 0, 1); out = out + 1.35 * high * np.sin(np.pi * t) ** .7 * (np.exp(-u * u) - .55 * np.exp(-((u + 1.5) / .7) ** 2)) * np.clip((side * y - .026) / .020, 0, 1)
    return out


def dirt(p, front, mid):
    """How close a spot is to the line where a tooth goes into the clay, 1 to 0. That is where the dark crumbs stay."""
    out = np.zeros(len(p)); x, y, z = p.T
    for up in (True, False):
        for a, b, c, wide, deep in feet(up): q = np.sqrt(((x - front - a) / deep) ** 2 + ((y - b) / wide) ** 2); out = np.maximum(out, np.clip(1 - np.abs((q - 1) * wide - .0010) / .0045, 0, 1) * np.clip(1.6 - np.abs(z - mid - c) / .010, 0, 1))
    return out
