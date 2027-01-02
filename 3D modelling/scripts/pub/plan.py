# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The pub in numbers. Everything that is built, drawn or photographed takes its measurements from here, and from nowhere else.

Metres. x runs along the front, from the neighbour on the left (0) to the side street on the right (11). y runs from the front (0) to the yard (14.6). z is height; the floor of the bar is 0.
"""
W, D = 11.0, 14.6                       # the plot, inside the walls
OUT, IN = .34, .15                      # an outer wall (a brick and a half), an inner wall
Z = dict(cellar=-3.25, bar=0., rooms=3.30, attic=6.30)
CEIL = dict(cellar=-.38, bar=3.00, rooms=6.05)
SALOON = 7.60                           # how deep the bar room is
HOUSE = 7.20                            # how deep the house is above it (two bedrooms and a corridor)
WING = 11.65                            # the narrow wing behind it, where the stairs are
BEAM = 1.96                             # the low beam. Two of the family are 2.01 tall

# rooms: name, level, x0, y0, x1, y1
ROOMS = [
    ("The bar", "bar", 0, 0, 11, 7.6), ("The back room", "bar", 0, 7.75, 3.3, 11.5), ("The kitchen", "bar", 5.7, 7.75, 11, 14.6), ("The hall", "bar", 3.45, 7.75, 5.55, 14.6),
    ("Women", "bar", 0, 11.65, 3.3, 13.05), ("Men", "bar", 0, 13.17, 3.3, 14.6),
    ("Miko's room", "rooms", 0, 0, 5.4, 5.6), ("Mark and Aleksandra's room", "rooms", 5.55, 0, 11, 5.6), ("The corridor", "rooms", 0, 5.75, 11, 7.05), ("The bathroom", "rooms", 0, 7.2, 3.3, 11.65),
    ("The attic", "attic", 0, 0, 11, 7.05),
    ("The workshop", "cellar", 0, 0, 11, 7.6), ("The beer cellar", "cellar", 0, 7.75, 4.5, 13.9),
]
STAIR = dict(x0=4.62, x1=5.55, bottom=12.6, top=8.5, steps=16)          # up: from the back of the hall towards the front. Down: under it, from the front towards the back
JIB = (7.83, 8.47)                      # the door in the panelling that nobody notices (y0, y1, in the wall x = 4.55)
TUN = (2.05, 1.02)                      # the big cask in the cellar that is a door (x of its middle, its radius)
HATCH = (4.95, 6.40, 6.15, 6.98)        # the trapdoor to the attic, along the back wall of the corridor, so that the ladder leaves room to pass (x0, y0, x1, y1)
PASS = (7.7, 9.7, 1.08, 1.92)           # the hatch between bar and kitchen (x0, x1, z0, z1)
GALLEY = (5.84, 6.66)                   # the swing door from behind the bar to the kitchen, in the back wall of the bar (x0, x1)
BATH = (1.15, 2.15, .90, 2.20)          # the window of the bathroom, in the back wall of the wing (x0, x1, and how high above its floor)
FIRE = (3.0, 5.4)                       # the inglenook in the left wall (y0, y1)
TV = (11.0, 4.25, 1.95)                 # the middle of the screen, on the right wall
BED = (.82, 6.42)                       # Gravy's bed, beside the fire
PIANO = (.36, 1.55)                     # against the left wall, near the front window
COUNTER = dict(x0=5.0, y0=5.45, y1=6.10, back=7.18, high=1.10)
TABLES = [(2.75, 1.08, 'round'), (2.9, 5.2, 'round'), (7.1, 2.75, 'round'), (9.92, 4.0, 'round'), (8.8, 1.22, 'long'), (1.65, 9.55, 'back room')]      # six. The way from the door to the bar stays free

# openings: (from, to, bottom, top)
FRONT = dict(windows=[(.7, 3.7, .80, 2.62), (7.3, 10.3, .80, 2.62)], door=(4.62, 6.38, 0, 2.62), sash=[(1.0, 2.1), (3.6, 4.7), (6.3, 7.4), (8.9, 10.0)])
SIDE = dict(bar=[(.95, 2.75, .80, 2.62)], kitchen=[(9.2, 10.9, 1.55, 2.55)], yard=(12.7, 13.7, 0, 2.15), sash=[(2.2, 3.3)], corridor=(6.0, 6.8))
CUTS = dict(x=(3.3, 3.45, 5.4, 5.55, 5.7), y=(5.6, 5.75, 7.05, HOUSE, SALOON, 7.75, 11.5, WING, 13.05, 13.17), z=(CEIL["bar"] + .03, CEIL["rooms"] + .03))      # where one room ends and the next begins: for the browser a wall is cut here, so that every piece gets the light of its own room; z: just above a ceiling, so that no square is half in the room and half in the dark above it
LANTERN = (7.3, 9.3, 9.7, 12.2)         # the glass roof over the kitchen (x0, y0, x1, y1)
