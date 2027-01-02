# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Where the camera may stand. Every picture of the pub is taken by one of these, so the place is the same in all of them.

name: (from, to, lens in mm, time of day, what is left out, width : height)
"""
import bpy
from mathutils import Vector
import kit as k
from plan import *

ROOFLESS = ["roof", "roof timbers", "ceiling", "chimney"]
C = Z["cellar"]; F = Z["rooms"]; A = Z["attic"]
VIEWS = {
    "whole-house": ((25.5, -24.5, 14.5), (6.4, 5.4, 1.75), 52, "house", ["outside, front", "outside, side", "street", "light shafts", "roof, back", "cellar, front", "cellar, right", "chimney"], 1.25),
    # outside
    "front-evening": ((1.4, -14.5, 1.7), (5.9, 0, 5.4), 26, "evening", ["street, opposite"], .8),
    "front-day": ((14.6, -10.2, 1.65), (6.2, 0, 4.5), 25, "day", ["street, opposite", "street, railway"], 1.2),
    # the bar
    "bar-from-the-door": ((5.35, .35, 1.62), (6.2, 6.4, 1.42), 20, "evening", [], 1.6),
    "bar-to-the-fire": ((4.10, 2.42, 1.26), (.95, 4.78, .84), 24, "evening", [], 1.6),
    "bar-counter": ((3.35, .95, 1.62), (6.96, 5.10, 1.72), 46, "evening", [], 1.6),
    "bar-to-the-street": ((3.2, 7.2, 1.7), (6.6, .4, 1.2), 22, "evening", [], 1.6),
    "gravys-bed": ((2.75, 6.75, 1.0), (.62, 5.75, .38), 30, "evening", [], 1.4),
    "piano": ((3.3, 2.75, 1.4), (.3, 1.6, 1.12), 28, "evening", [], 1.4),
    "television": ((6.6, 1.7, 1.45), (11, 4.35, 1.4), 26, "evening", [], 1.6),
    "back-room": ((3.0, 7.95, 1.62), (.9, 11.2, 1.25), 20, "evening", [], 1.4),
    "hall": ((4.30, 14.35, 1.25), (4.22, 8.2, 1.02), 24, "evening", [], .8),
    "women": ((2.66, 12.84, 1.72), (.3, 12.05, 1.0), 18, "evening", [], 1.2),
    # the kitchen
    "kitchen": ((10.65, 8.25, 1.75), (7.2, 13.2, 1.15), 20, "evening", [], 1.6),
    "kitchen-furnace": ((6.75, 10.70, 1.52), (8.45, 14.6, 1.36), 25, "evening", [], 1.3),
    "kitchen-to-the-hatch": ((6.3, 13.4, 1.8), (9.2, 7.75, 1.2), 20, "evening", [], 1.6),
    "spare-hands": ((7.3, 12.75, 1.55), (5.7, 12.42, 1.35), 28, "evening", [], .8),
    # under the floor
    "beer-cellar": ((3.0, 13.4, C + 1.65), (1.7, 7.75, C + 1.05), 22, "evening", [], 1.4),
    "workshop": ((1.55, 7.30, C + 1.50), (6.1, 3.0, C + 1.12), 24, "evening", [], 1.6),
    "workshop-desk": ((6.7, 4.95, C + 1.6), (9.5, 7.6, C + 1.25), 22, "evening", [], 1.5),
    "workshop-bench": ((4.1, 2.75, C + 1.6), (1.2, .2, C + 1.12), 22, "day", [], 1.5),
    "workshop-burger": ((7.4, 3.2, C + 1.55), (10.0, 1.6, C + 1.25), 26, "evening", [], 1.5),
    "workshop-prototypes": ((3.1, 4.1, C + 1.5), (0, 5.2, C + 1.35), 24, "evening", [], 1.5),
    # upstairs
    "miko": ((3.72, 4.70, F + 1.52), (1.60, .3, F + .96), 21, "day", [], 1.5),
    "miko-bed": ((.75, .95, F + 1.55), (5.0, 3.6, F + .75), 21, "day", [], 1.5),
    "mark-and-aleksandra": ((6.98, .44, F + 1.38), (9.30, 5.2, F + .62), 22, "day", [], 1.5),
    "mark-and-aleksandra-windows": ((7.35, 4.7, F + 1.6), (9.2, 0, F + .95), 20, "day", [], 1.5),
    "corridor": ((10.7, 6.42, F + 1.6), (3.0, 6.38, F + 1.35), 22, "day", [], 1.0),
    "trapdoor": ((9.6, 6.1, F + 1.4), (6.6, 6.8, F + 2.0), 22, "day", [], 1.0),
    "bathroom": ((3.02, 7.44, F + 1.50), (1.30, 10.9, F + .72), 22, "day", [], 1.5),
    "bathroom-basins": ((2.75, 9.95, F + 1.5), (.2, 8.85, F + 1.0), 24, "day", [], 1.3),
    "kitchen-door": ((3.9, 5.6, 1.62), (6.6, 7.5, 1.15), 22, "evening", [], 1.5),
    "attic": ((10.35, 4.95, A + 1.42), (2.6, 2.1, A + .80), 24, "day", [], 1.6),
    "attic-small-pub": ((3.9, 2.9, A + 1.45), (2.5, 1.5, A + .95), 32, "evening", [], 1.3),
}
EXPOSE = {"whole-house": .75, "workshop-prototypes": 1.1, "front-day": -.25, "women": .5, "hall": 1.0, "bar-from-the-door": .15, "bar-to-the-fire": .15, "bar-counter": .15, "bar-to-the-street": .5, "piano": .2, "television": .2, "gravys-bed": .1, "back-room": .1, "front-evening": .80, "beer-cellar": .3, "kitchen-furnace": .35, "kitchen": .15, "workshop-bench": 1.2, "corridor": 1.05, "trapdoor": 1.05, "attic": 1.5, "attic-small-pub": 1.6, "bathroom": .2, "miko": .30, "miko-bed": .30, "mark-and-aleksandra": .30, "mark-and-aleksandra-windows": .30}      # where the eye would get used to the dark

SHARP = {"gravys-bed": (None, 11), "piano": (None, 11), "television": (.72, 11), "bar-counter": (5.0, 6), "bar-to-the-fire": (.94, 5), "workshop": (.80, 6), "attic": (.55, 5), "bathroom": (.80, 7), "miko": (.80, 4.5), "mark-and-aleksandra": (.66, 4.5), "kitchen-furnace": (.88, 6), "hall": (.50, 7), "trapdoor": (.72, 7)}      # metres to what is sharp (or a share of the way to what the camera looks at, or all the way), and the iris


def sharp(n):
    """Outside and in the cutaway everything is sharp; inside, the room in front of a model maker's lens."""
    q, to = VIEWS[n][:2]; way = (Vector(to) - Vector(q)).length
    if n == "whole-house" or n.startswith("front"): return None, 11
    far, stop = SHARP.get(n, (.66, 13)); return way * (far or 1) if far is None or far < 1 else far, stop


# the same house from straight above, with everything over head height taken off: name, eye height, time, light, what is left out
PLANS = {"plan-cellar": (C + 2.05, "evening", 1.4, []), "plan-bar": (2.30, "evening", 1.3, ["street"]), "plan-rooms": (F + 2.35, "day", .9, ["street"]), "plan-attic": (A + 1.95, "day", 1.9, ["street"])}
PLAN_AT = (5.5, 7.13, 15.9, .80)                                             # middle x, middle y, metres from top to bottom, width by height


def build():
    k.room("cameras")
    for n, (p, q, mm, *_rest) in VIEWS.items(): c = bpy.data.cameras.new("view, " + n); c.lens = abs(mm); c.sensor_width = 36; c.clip_start = .03; c.clip_end = 200; o = bpy.data.objects.new("view, " + n, c); k.link(o); o.matrix_world = k.aim(p, q)
