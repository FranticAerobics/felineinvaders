# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Six seconds at the bar: he looks at the burger, blinks, checks whether we saw that, sniffs, and chews on the thought. It loops.

    Blender -b ../../models/gravy/gravy.blend --python clip.py -- <out folder> [share of 1920, .6667] [samples, 64] [single frames, for a look]
    ffmpeg -framerate 12 -i <out folder>/%04d.png -r 24 -c:v libx264 -crf 17 -pix_fmt yuv420p gravy-bar.mp4

Twelve pictures a second, each one shown twice: that is how clay is filmed.
"""
import math, os, sys, time
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import actor, poses, stage

RATE, LONG = 12, 6.0


def soft(q): q = min(1., max(0., q)); return q * q * (3 - 2 * q)
def hold(t, a, b, c, d): return soft((t - a) / (b - a)) * (1 - soft((t - c) / (d - c)))      # up between a and b, down between c and d
def lids(t, at, shut=.11, stay=.05, open_=.30): return hold(t, at, at + shut, at + shut + stay, at + shut + stay + open_)


def moment(t):
    """Where everything is at t seconds."""
    w = 2 * math.pi * t / LONG; us = hold(t, 1.75, 2.10, 3.00, 3.35); late = hold(t, 1.85, 2.45, 3.05, 3.75); smell = hold(t, 3.55, 3.80, 4.25, 4.50); puff = smell * (.5 + .5 * math.sin(2 * math.pi * 3.1 * t)); eat = hold(t, 4.45, 4.75, 5.55, 5.90); flick = lids(t, 3.62, .06, .02, .22) + .6 * lids(t, 3.95, .06, .02, .20)
    shut = max(lids(t, .80), lids(t, 1.68, .09, .02, .20), lids(t, 5.36, .12, .08, .36)); r = lambda a, b: a + (b - a) * shut; poses.rest(); poses.stand(); air = .5 + .5 * math.sin(2 * w)
    poses.turn("chest", y=.5 * air); poses.turn("neck", y=3 + .5 * air + 1.6 * smell, z=-4 - 3 * late + .5 * math.sin(w)); poses.turn("head", y=1.8 * smell - 1.5 * late + .35 * puff, z=-9 - 6 * late + .6 * math.sin(w + 1), x=5 - 2.5 * late + .5 * math.sin(2 * w + .6)); poses.eyes(-7 + 8 * us + .8 * math.sin(3 * w), 8 - 24 * us); poses.turn("ear.L", z=16 * flick); poses.turn("ear.R", z=-9 * flick)
    if eat > 0: poses.chew((t - 4.45) * 2.05, .55 * eat)
    poses.face(blink_left=r(0, 1), blink_right=r(0, 1), wide_left=(.35 + .15 * us) * (1 - shut), wide_right=(.30 + .55 * us) * (1 - shut), smile_right=.6 - .25 * eat + .15 * us, smile_left=.2 + .15 * eat, brow_right=.5 + .4 * us, brow_left=.35, sniff=.2 + .75 * puff, breath=.2 + .6 * air)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; os.makedirs(a[0], exist_ok=True); stage.bar(); actor.metal(int(a[2]) if len(a) > 2 else 64); s = bpy.context.scene; s.render.resolution_percentage = round(100 * float(a[1])) if len(a) > 1 else 67; s.render.use_persistent_data = True
    if len(a) <= 1 or float(a[1]) == .6667: s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1280, 720, 100
    for i in ([int(q) for q in a[3:]] or range(int(RATE * LONG))):
        path = f"{a[0]}/{i:04d}.png"
        if not a[3:] and os.path.exists(path): continue      # carries on where it was stopped
        t0 = time.time(); moment(i / RATE); poses.spark(); s.render.filepath = path; bpy.ops.render.render(write_still=True); print(f"moment {i} {time.time() - t0:.0f} s", flush=True)
