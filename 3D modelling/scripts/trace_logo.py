"""Step 1: turn a logo picture into outlines and shape maps for the 3D build.
Run:  tools/venv/bin/python scripts/trace_logo.py [sreday | sreday-puffy]
      tools/venv/bin/python scripts/trace_logo.py my-logo.png [--ink]     a logo of your own: one shape with white lettering on a clear
                                                                          background; --ink: a dark shape with coloured lettering
Out:  models/<name>/silhouette.svg, lines.svg, gradient.png, shape.json, *.npy
"""
import json, shutil, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
VARIANTS = {
    # the pixel-perfect flat logo, lines fattened a little into tubes
    "sreday": dict(src="sreday-logo-flat.webp", white_min=190, grey_max=40, inner=12, grow=3.5, side=(0, 0), colour_clear=0),
    # the same flat logo, so the front view matches the real sticker line for line; the puffy look comes from the build
    # "margin_grow": widen the sticker's own outline by this many logo pixels, so the lettering sits on the pillow's flat top;
    # "round": fillet the notches between the outline's lobes with this radius, so the pillow has no creases;
    # "iron": press the waves of the outline flat (how far it evens out, in logo pixels), so the side wall is one clean surface
    "sreday-puffy": dict(src="sreday-logo-flat.webp", white_min=190, grey_max=40, inner=12, grow=1.0, side=(0, 0), colour_clear=0,
                         pad=190, margin_grow=70, round=110, iron=34, fine=True),
    # LLMday, by the same rules as sreday-puffy. Its lettering is solid colour on a black sticker, so the letters are
    # found by their colour ("ink": how far a pixel's strongest channel must stand above its weakest)
    "llmday-puffy": dict(src="llmday-logo-flat.png", ink=60, inner=12, grow=1.0, side=(0, 0), colour_clear=6,
                         pad=190, margin_grow=70, round=110, iron=34, fine=True),
    "platformday-puffy": dict(src="platformday-logo-flat.png", ink=60, inner=12, grow=1.0, side=(0, 0), colour_clear=6,
                              pad=190, margin_grow=70, round=110, iron=34, fine=True),
    # traced from the 3D picture itself: its own lettering, a rebuilt scalloped outline, its colours (kept for reference)
    "sreday-from-picture": dict(src="sreday-logo-3d-target-2.png", white_min=168, grey_max=45, inner=40, grow=2, side=(-26, -34), colour_clear=8, dark=58, margin=138, colour_gain=1.05),
}
NAME = sys.argv[1] if len(sys.argv) > 1 else "sreday"
OWN = NAME not in VARIANTS                 # a picture file of your own goes by the recipe of our stickers
if OWN:
    src = Path(NAME).expanduser().resolve(); NAME = src.stem
    if not src.is_file(): sys.exit(f"No such picture: {src}")
    if NAME in VARIANTS: sys.exit(f"Give the picture another name: {NAME} is one of ours.")
    VARIANTS[NAME] = dict(VARIANTS["llmday-puffy" if "--ink" in sys.argv else "sreday-puffy"], src=src)
V = VARIANTS[NAME]
OUT = ROOT / "models" / NAME
OUT.mkdir(parents=True, exist_ok=True)
UP = 3  # trace at 3x for smooth curves
# potrace: the one on the PATH (Mac, Homebrew), or the copy under tools/ (Windows)
POTRACE = shutil.which("potrace") or str(next((ROOT / "tools" / "potrace").rglob("potrace.exe")))

rgba = np.array(Image.open(ROOT / "reference" / V["src"]).convert("RGBA"))
if OWN:             # to the size of our own logos, because the recipe counts in pixels
    seen = np.argwhere(rgba[..., 3] > 127)
    if len(seen) > .985 * rgba[..., 3].size: sys.exit("The picture needs a clear background: a PNG or WebP where only the logo itself is solid.")
    (y0, x0), (y1, x1) = seen.min(0), seen.max(0) + 1; k = 1950 / max(y1 - y0, x1 - x0); m = max(2, round(4 / k))
    rgba = np.pad(rgba, ((m, m), (m, m), (0, 0)))[y0:y1 + 2 * m, x0:x1 + 2 * m]
    rgba[..., :3][rgba[..., 3] < 8] = 0; rgba = cv2.resize(rgba, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
if V.get("pad"):   # room around the picture for a wider margin
    rgba = np.pad(rgba, ((V["pad"],) * 2, (V["pad"],) * 2, (0, 0)))
H, W = rgba.shape[:2]
big = cv2.resize(rgba, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
sil = ((big[..., 3] > 127) & (big[..., :3].max(axis=2) > V.get("dark", -1))).astype(np.uint8)   # "dark": skip a drop shadow
ell = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r) + 1,) * 2)
sil = cv2.morphologyEx(sil, cv2.MORPH_OPEN, ell(6 * UP))          # drop stray fringe pixels
cs, _ = cv2.findContours(sil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)                 # one solid shape, no holes
sil = cv2.drawContours(np.zeros_like(sil), [max(cs, key=cv2.contourArea)], -1, 1, cv2.FILLED)
if V["side"] != (0, 0):
    # a picture of a 3D object also shows its side walls (bottom and right): cut them off
    M = np.float32([[1, 0, V["side"][0] * UP], [0, 1, V["side"][1] * UP]])
    sil = sil & cv2.warpAffine(sil, M, (sil.shape[1], sil.shape[0]))

# white lines = bright and colourless, well inside the sticker (drops the edge fringe)
rgb = big[..., :3].astype(np.int16)
if V.get("ink"):   # coloured lettering
    white = (rgb.max(axis=2) - rgb.min(axis=2) > V["ink"]).astype(np.uint8)
else:
    white = ((rgb.min(axis=2) > V["white_min"]) & (rgb.max(axis=2) - rgb.min(axis=2) < V["grey_max"])).astype(np.uint8)
lines = white & cv2.erode(sil, ell(V["inner"] * UP))
n, lab, st, _ = cv2.connectedComponentsWithStats(lines)             # drop stray specks
lines = np.isin(lab, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 3000]).astype(np.uint8)
if not lines.any(): sys.exit("No lettering found. " + ("With --ink it has to be coloured, on a dark shape." if V.get("ink") else "It has to be white, on a coloured or black shape. For coloured lettering on a dark shape add --ink."))
if V["grow"]:
    lines = cv2.dilate(lines, ell(round(V["grow"] * UP)))
if V.get("margin"):
    # the picture's own edge is muddied by its shadow and side walls, so rebuild the outline
    # the way the sticker was designed: the lettering plus an even margin (this makes the scallops)
    k = ell(V["margin"] * UP // 4)
    small = cv2.resize(lines, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    sil = cv2.resize(cv2.dilate(small, k), (lines.shape[1], lines.shape[0]), interpolation=cv2.INTER_LINEAR)
    sil = (cv2.GaussianBlur(sil.astype(np.float32), (0, 0), 3 * UP) > 0.5).astype(np.uint8)
    cs, _ = cv2.findContours(sil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)             # no hole in the middle
    sil = cv2.drawContours(np.zeros_like(sil), cs, -1, 1, cv2.FILLED)
if V.get("margin_grow") or V.get("round"):
    small = cv2.resize(sil, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    if V.get("margin_grow"): small = cv2.dilate(small, ell(V["margin_grow"] * UP // 4))
    small = cv2.morphologyEx(cv2.copyMakeBorder(small, 200, 200, 200, 200, cv2.BORDER_CONSTANT), cv2.MORPH_CLOSE, ell(V["round"] * UP // 4))[200:-200, 200:-200]
    sil = cv2.resize(small, (lines.shape[1], lines.shape[0]), interpolation=cv2.INTER_LINEAR)
    sil = (cv2.GaussianBlur(sil.astype(np.float32), (0, 0), 3 * UP) > 0.5).astype(np.uint8)
# soften the pixel steps so the traced edges come out smooth
lines = (cv2.GaussianBlur(lines.astype(np.float32), (0, 0), 1.2 * UP) > 0.5).astype(np.uint8)
sil = (cv2.GaussianBlur(sil.astype(np.float32), (0, 0), V.get("iron", 1.5) * UP) > 0.5).astype(np.uint8)

def trace(mask, name, turd):
    pbm = OUT / f"{name}.pbm"
    Image.fromarray(((1 - mask) * 255).astype(np.uint8)).convert("1").save(pbm)
    subprocess.run([POTRACE, "-s", "-t", str(turd), "-a", "1.2", "-O", "0.4",
                    "-o", str(OUT / f"{name}.svg"), str(pbm)], check=True)
    pbm.unlink()

trace(sil, "silhouette", 400)
trace(lines, "lines", 60)

# how far each point is from the sticker's edge: drives the pillow shape
sil1 = cv2.resize(sil, (W, H), interpolation=cv2.INTER_AREA)
raw = cv2.distanceTransform(sil1, cv2.DIST_L2, 5)
np.save(OUT / "edge_distance.npy", np.sqrt(raw * cv2.GaussianBlur(raw, (0, 0), 14)).astype(np.float32))
# how deep inside a white line each pixel is: drives the round tube shape
ld = cv2.distanceTransform(lines, cv2.DIST_L2, 5) / UP
ld1 = cv2.resize(ld, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
np.save(OUT / "line_distance.npy", ld1)
if V.get("fine"):   # the same map at double resolution and exact distances: clean walls on tall lettering
    ldp = cv2.GaussianBlur(cv2.distanceTransform(lines, cv2.DIST_L2, cv2.DIST_MASK_PRECISE) / UP, (0, 0), 0.5 * UP)
    ldp[lines == 0] = 0
    np.save(OUT / "line_distance_fine.npy", cv2.resize(ldp, (W * 2, H * 2), interpolation=cv2.INTER_AREA).astype(np.float32))
# how far outside the lines each pixel is: lets the tubes press a soft groove into the pillow
lo = cv2.distanceTransform(1 - lines, cv2.DIST_L2, 5) / UP
np.save(OUT / "line_outside.npy", cv2.resize(lo, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32))
# a blurred copy of the lettering: one soft hollow per letter instead of a groove per line
np.save(OUT / "line_soft.npy", cv2.GaussianBlur((ld1 > 0).astype(np.float32), (0, 0), 26))
ys, xs = np.nonzero(sil1)
shape = {"x0": int(xs.min()), "x1": int(xs.max()) + 1, "y0": int(ys.min()), "y1": int(ys.max()) + 1,
         "tube_r": round(float(np.percentile(ld[ld > 0], 97)) * 0.92, 2)}
if V.get("ink"):   # the lettering's own colour, read well inside the letters
    shape["ink"] = [int(round(c)) for c in rgba[ld1 > 3][:, :3].mean(axis=0)]
json.dump(shape, open(OUT / "shape.json", "w"))

# the sticker's own colours: fit a smooth gradient to its plain (non-line) surface
clear = rgba[..., 3] > 250; plain = clear & (rgba[..., :3].max(axis=2) < 215) & (ld1 == 0)
if V["colour_clear"]:   # stay clear of tube shadows and of the shaded rim
    plain &= cv2.distanceTransform((ld1 == 0).astype(np.uint8), cv2.DIST_L2, 5) > V["colour_clear"]
    plain &= raw > 60
if plain.sum() < clear.sum() / 20:   # a bright sticker: its plain surface is whatever is a few pixels away from the lettering
    plain = clear & (cv2.distanceTransform((ld1 == 0).astype(np.uint8), cv2.DIST_L2, 5) > 6)
ys, xs = np.nonzero(plain[::4, ::4]); small = rgba[::4, ::4]
A = np.c_[xs / small.shape[1], ys / small.shape[0], np.ones(len(xs))]
coef, *_ = np.linalg.lstsq(A, small[ys, xs, :3].astype(float), rcond=None)
g = np.linspace(0, 1, 256); gx, gy = np.meshgrid(g, g)
# "colour_gain": a photo-like source is already shaded, so its flat colour is a bit lighter than measured
grad = np.clip((gx[..., None] * coef[0] + gy[..., None] * coef[1] + coef[2]) * V.get("colour_gain", 1), 0, 255).astype(np.uint8)
Image.fromarray(grad).save(OUT / "gradient.png")
print(NAME, shape, "corners (tl, tr, bl, br):", grad[0, 0], grad[0, -1], grad[-1, 0], grad[-1, -1])
# a quick picture to check the trace by eye
chk = np.zeros((H, W, 3), np.uint8); chk[sil1 > 0] = (90, 90, 140); chk[ld1 > 0] = 255
Image.fromarray(chk).resize((1000, 1000)).save(OUT / "trace-check.png")
