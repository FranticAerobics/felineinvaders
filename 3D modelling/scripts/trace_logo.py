"""Step 1: turn the flat pixel-perfect logo into vector outlines.
Run:  tools/venv/bin/python scripts/trace_logo.py
Out:  models/sreday/silhouette.svg, lines.svg, gradient.png
"""
import subprocess, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "reference" / "sreday-logo-flat.webp"
OUT = ROOT / "models" / "sreday"
OUT.mkdir(parents=True, exist_ok=True)
UP = 3  # trace at 3x for smooth curves
LINE_GROW = 3.5  # px added on each side of the white lines (0 = exactly as the flat logo)

rgba = np.array(Image.open(SRC).convert("RGBA"))
big = cv2.resize(rgba, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
alpha = big[..., 3]
sil = (alpha > 127).astype(np.uint8)

# white lines = bright and colourless, well inside the sticker (drops the edge fringe)
rgb = big[..., :3].astype(np.int16)
white = ((rgb.min(axis=2) > 190) & (rgb.max(axis=2) - rgb.min(axis=2) < 40)).astype(np.uint8)
inner = cv2.erode(sil, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * 12 * UP + 1,) * 2))
lines = white & inner
if LINE_GROW:
    r = int(round(LINE_GROW * UP))
    lines = cv2.dilate(lines, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2))
# soften the pixel steps so the traced edges come out smooth
lines = (cv2.GaussianBlur(lines.astype(np.float32), (0, 0), 1.2 * UP) > 0.5).astype(np.uint8)
sil = (cv2.GaussianBlur(sil.astype(np.float32), (0, 0), 1.5 * UP) > 0.5).astype(np.uint8)

def trace(mask, name, turd):
    pbm = OUT / f"{name}.pbm"
    Image.fromarray(((1 - mask) * 255).astype(np.uint8)).convert("1").save(pbm)
    subprocess.run(["potrace", "-s", "-t", str(turd), "-a", "1.2", "-O", "0.4",
                    "-o", str(OUT / f"{name}.svg"), str(pbm)], check=True)
    pbm.unlink()

trace(sil, "silhouette", 400)
trace(lines, "lines", 60)

# the sticker's own colours: fit a smooth gradient to every non-line pixel
small = rgba[::4, ::4]
ys, xs = np.nonzero((small[..., 3] > 250) & (small[..., :3].max(axis=2) < 150))
A = np.c_[xs / small.shape[1], ys / small.shape[0], np.ones(len(xs))]
coef, *_ = np.linalg.lstsq(A, small[ys, xs, :3].astype(float), rcond=None)
g = np.linspace(0, 1, 256)
gx, gy = np.meshgrid(g, g)
grad = np.clip(gx[..., None] * coef[0] + gy[..., None] * coef[1] + coef[2], 0, 255).astype(np.uint8)
Image.fromarray(grad).save(OUT / "gradient.png")
# how far each point is from the sticker's edge: drives the pillow shape
import json
sil1 = cv2.resize(sil, (rgba.shape[1], rgba.shape[0]), interpolation=cv2.INTER_AREA)
raw = cv2.distanceTransform(sil1, cv2.DIST_L2, 5)
soft = cv2.GaussianBlur(raw, (0, 0), 14)
np.save(OUT / "edge_distance.npy", np.sqrt(raw * soft).astype(np.float32))
# how deep inside a white line each pixel is: drives the round tube shape
ld = cv2.distanceTransform(lines, cv2.DIST_L2, 5) / UP
np.save(OUT / "line_distance.npy", cv2.resize(ld, (rgba.shape[1], rgba.shape[0]), interpolation=cv2.INTER_AREA).astype(np.float32))
print("line half-width px (typical):", round(float(np.percentile(ld[ld > 0], 97)), 2))
ys1, xs1 = np.nonzero(sil1)
json.dump({"x0": int(xs1.min()), "x1": int(xs1.max()) + 1, "y0": int(ys1.min()), "y1": int(ys1.max()) + 1},
          open(OUT / "bbox.json", "w"))
print("corners (tl, tr, bl, br):", grad[0, 0], grad[0, -1], grad[-1, 0], grad[-1, -1])
print("line pixels:", int(lines.sum()), "of", lines.size)
