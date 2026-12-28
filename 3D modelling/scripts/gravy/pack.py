"""Makes the pictures ready for a page: smaller, lighter, and the round of him cut free with a warm shadow that fades out before the picture ends.

    ../../tools/venv/bin/python pack.py <folder with the renders> <page folder>      renders: turn/*.png from turntable.py, clip/*.png from clip.py, frames/*.png from stage.py, pics/*.png from poses.py
    ../../tools/venv/bin/python pack.py paper <pictures>      puts pictures with a clear background on warm paper
"""
import subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

SHADOW = np.array([64, 40, 26.])
soft = lambda q: (lambda t: t * t * (3 - 2 * t))(np.clip(q, 0, 1))


def side(src):
    """Black shadow turns brown, and it is gone before the edge of the picture. He himself is left as he is."""
    a = np.asarray(Image.open(src).convert("RGBA")).astype(float); h, w = a.shape[:2]; c, al = a[..., :3], a[..., 3:] / 255; shade = soft((26 - c.max(-1, keepdims=True)) / 20) * (al < .985); a[..., :3] = c + (SHADOW - c) * shade
    x = np.arange(w) / w; y = np.arange(h) / h; edge = soft(np.minimum(x, 1 - x) / .26)[None, :] * soft((1 - y) / .12)[:, None]; low = al[..., 0] < .985; a[..., 3] *= np.where(low, .80 * edge * shade[..., 0] + (1 - shade[..., 0]) * (np.where(edge > .5, 1, edge * 2)), 1); return Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8))


def round_(files, out, name="turn"):
    """Four sides, a quarter of a turn apart, go into one file: file 0 of 18 holds the sides 0, 18, 36 and 54. A quarter of the files to fetch, and the first one already shows him from all round."""
    n = len(files) // 4; assert len(files) == 4 * n, f"{name}: {len(files)} sides, that does not go into fours"
    for k in range(n):
        four = [side(f) for f in files[k::n]]; w, h = four[0].size
        for size, q, sub in ((1440, 80, name), (800, 78, name + "-small")):
            high = round(size * h / w); sheet = Image.new("RGBA", (size * 2, high * 2)); (out / sub).mkdir(parents=True, exist_ok=True)
            for j, im in enumerate(four): sheet.paste(im.resize((size, high), Image.LANCZOS), (j % 2 * size, j // 2 * high))
            sheet.save(out / sub / f"{k:02d}.webp", quality=q, method=6, alpha_quality=90)


def paper(im):
    """Puts a picture with a clear background on warm paper, a little lighter behind him than in the corners."""
    if im.mode != "RGBA": return im.convert("RGB")
    a = np.asarray(im).astype(float); h, w = a.shape[:2]; c, al = a[..., :3], a[..., 3:] / 255; dark = soft((26 - c.max(-1, keepdims=True)) / 20) * (al < .985); c = c + (SHADOW - c) * dark; al = al * (1 - .22 * dark); y, x = np.mgrid[0:h, 0:w]; far = np.hypot((x / w - .5) * 1.1, (y / h - .42) * 1.1)[..., None]; back = np.array([230, 214, 194.]) + (np.array([203, 183, 159.]) - np.array([230, 214, 194.])) * soft(far / .85)
    return Image.fromarray(np.clip(c * al + back * (1 - al) + np.random.default_rng(1).uniform(0, 1, (h, w, 1)), 0, 255).astype(np.uint8))


def photo(src, out, wide, q=86):
    im = paper(Image.open(src)); im.thumbnail((wide, wide), Image.LANCZOS); im.save(out, quality=q, optimize=True, progressive=True)


if __name__ == "__main__":
    if sys.argv[1] == "paper": [paper(Image.open(f)).save(f) for f in sys.argv[2:]]; sys.exit()      # only this, in place
    a, out = map(Path, sys.argv[1:3]); out.mkdir(parents=True, exist_ok=True)
    for name in ("turn", "turn-sitting", "turn-lying", "turn-reaching"):
        if (a / name).is_dir(): round_(sorted((a / name).glob("[0-9][0-9].png")), out, name)
    for f in (a / "frames").glob("*.png"): photo(f, out / f"{f.stem}.jpg", 2400)
    for f in (a / "pics").glob("*.png"): photo(f, out / f"{f.stem}.jpg", 1500)
    clip = a / "clip"
    if clip.is_dir():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "12", "-i", str(clip / "%04d.png"), "-r", "24", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out / "bar.mp4")], check=True); photo(clip / "0000.png", out / "bar-first.jpg", 1280)
    print("page folder", round(sum(f.stat().st_size for f in out.rglob("*") if f.is_file()) / 1e6, 1), "MB")
