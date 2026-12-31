# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The four plans with the names of the rooms on them, one sheet with every level, and small copies of the pictures, all into models/pub/angles.

    tools/venv/bin/python scripts/pub/maps.py <folder with the stills> [<out folder>]
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from plan import *
src = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "../../models/pub/angles"); os.makedirs(out, exist_ok=True); FONTS = os.path.join(here, "../../tools/fonts/")
DARK, PAPER, GOLD = (24, 27, 25), (250, 251, 249), (224, 178, 90)
MX, MY, HIGH, SHAPE = 5.5, 7.13, 15.9, .80                                    # PLAN_AT in cameras.py: where the camera of the plans stands
LEVELS = {"cellar": ("plan-cellar", "Cellar", "map-cellar"), "bar": ("plan-bar", "Ground floor", "map-ground-floor"), "rooms": ("plan-rooms", "First floor", "map-first-floor"), "attic": ("plan-attic", "Attic", "map-attic")}
MORE = {"bar": [("Counter", 8.0, 5.78), ("Fire", FIRE[0] - 2.45, sum(FIRE) / 2), ("Gravy", *BED), ("Piano", .75, 1.55), ("TV", TV[0] - .4, TV[1]), ("Hatch", sum(PASS[:2]) / 2, 7.66), ("Furnace", 8.4, 14.0), ("Door", 5.5, .25)],
        "cellar": [("Miko's desk", 9.3, 6.9), ("Way in", TUN[0], 7.65)], "rooms": [("Trapdoor", 5.5, 6.45)], "attic": [("Trapdoor", 5.5, 6.45)]}
AT = {"The bar": (5.4, 3.3), "Women": (1.65, 12.3), "Men": (1.65, 13.9), "The hall": (4.1, 10.2), "The workshop": (5.2, 3.9), "The beer cellar": (2.3, 11.0), "The corridor": (8.6, 6.4), "The attic": (5.5, 3.4)}


def tag(d, x, y, text, font, big):
    b = d.textbbox((0, 0), text, font=font); w, h = b[2] - b[0], b[3] - b[1]; px, py = (22, 13) if big else (13, 8)
    d.rounded_rectangle((x - w / 2 - px, y - h / 2 - py, x + w / 2 + px, y + h / 2 + py), radius=(h + 2 * py) / 2, fill=(*(DARK if big else PAPER), 235), outline=GOLD if big else None, width=3); d.text((x - w / 2 - b[0], y - h / 2 - b[1]), text, font=font, fill="white" if big else DARK)


sheets = []
for level, (f, title, name) in LEVELS.items():
    im = Image.open(os.path.join(src, f + ".png")).convert("RGB"); w, h = im.size; k = w / 2400; d = ImageDraw.Draw(im, "RGBA"); at = lambda x, y: ((x - (MX - HIGH * SHAPE / 2)) / (HIGH * SHAPE) * w, (1 - (y - (MY - HIGH / 2)) / HIGH) * h)
    big, small, head = (ImageFont.truetype(os.path.join(FONTS, n), int(q * k)) for n, q in (("PlayfairDisplaySC-Black.ttf", 46), ("OldStandard-Bold.ttf", 34), ("PlayfairDisplaySC-Black.ttf", 84)))
    [tag(d, *at(x, y), t, small, False) for t, x, y in MORE.get(level, [])]
    for n, l, x0, y0, x1, y1 in ROOMS:
        if l == level: tag(d, *at(*AT.get(n, ((x0 + x1) / 2, (y0 + y1) / 2))), n.replace("Aleksandra's room", "Aleksandra"), big, True)
    t = Image.new("RGB", (w, h + int(130 * k)), PAPER); t.paste(im, (0, int(130 * k))); ImageDraw.Draw(t).text((int(40 * k), int(16 * k)), title, font=head, fill=DARK); sheets.append(t); t = t.copy(); t.thumbnail((1400, 1900), Image.LANCZOS); t.save(os.path.join(out, name + ".jpg"), quality=88)
w, h = sheets[0].size; g = 40; s = Image.new("RGB", (4 * w + 5 * g, h + 2 * g), PAPER); [s.paste(t, (g + i * (w + g), g)) for i, t in enumerate(sheets)]; s = s.resize((s.width // 2, s.height // 2), Image.LANCZOS); s.save(os.path.join(out, "map-all-levels.jpg"), quality=88)
n = 0
for f in sorted(os.listdir(src)):
    if f.endswith(".png") and not f.startswith("plan-"): im = Image.open(os.path.join(src, f)).convert("RGB"); im.thumbnail((1600, 1600), Image.LANCZOS); im.save(os.path.join(out, f[:-4] + ".jpg"), quality=86); n += 1
print("MAPS four plans, one sheet,", n, "pictures")
