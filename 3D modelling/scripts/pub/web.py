# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The last step of the pub for the browser: the baked pictures become small ones, in two sizes (computer, phone), and everything lands next to the page in models/pub/walk. It also makes touch.webp: the fine surface of clay, cloth and plaster that one sees only close up.

    tools/venv/bin/python scripts/pub/web.py <folder of walk.py> <folder with the stills> [another folder than models/pub/walk, for a try]
"""
import base64, gzip, json, os, re, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from scipy import ndimage

src, stills = sys.argv[1:3]; to = sys.argv[3] if len(sys.argv) > 3 else os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../models/pub/walk")); slug = lambda n: re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-"); sizes = {}
[os.remove(os.path.join(to, f)) for f in os.listdir(to) if f.endswith((".webp", ".shape.json"))]


rooms = json.load(open(os.path.join(src, "web", "rooms.json")))


def read(m):
    b = open(os.path.join(src, "web", m["file"]), "rb").read(); n, k = m["corners"], m["triangles"] * 3; wide = (len(b) - k * 4) // n // 2
    return np.frombuffer(b, np.uint16, n * wide).reshape(n, wide), np.frombuffer(b, np.uint32, k, n * wide * 2)


def cover(T, n):
    """The dots whose middle lies on one of the triangles T (corners counted in dots)."""
    out = np.zeros(n * n, bool); lo = np.floor(T.min(1) - .5).astype(int); wide = (np.ceil(T.max(1) - .5).astype(int) - lo + 1).max(1); d = np.roll(T, -1, 1) - T; turn = np.sign(d[:, 0, 0] * d[:, 1, 1] - d[:, 0, 1] * d[:, 1, 0]); s = 4
    while True:
        part = np.flatnonzero((wide <= s) & (wide > (0 if s == 4 else s // 2)) & (turn != 0)); g = np.arange(s); gx, gy = (q.ravel() for q in np.meshgrid(g, g)); step = max(1, 8_000_000 // (s * s))
        for k in range(0, len(part), step):
            q = part[k:k + step]; x, y = lo[q, 0:1] + gx, lo[q, 1:2] + gy; on = np.ones(x.shape, bool)
            for c in range(3): on &= (d[q, c, 0:1] * (y + .5 - T[q, c, 1:2]) - d[q, c, 1:2] * (x + .5 - T[q, c, 0:1])) * turn[q, None] >= -1e-6
            on &= (x >= 0) & (y >= 0) & (x < n) & (y < n); out[(y * n + x)[on]] = True
        if s >= n: return out.reshape(n, n)
        s *= 2


def mend(im, m):
    """Along the rim of every patch the baked light is too dark: the lamp was measured half a dot beside the face, inside the next thing. On white cloth that shows as thin grey lines. So the rim is painted again with the colour one dot further in, and the empty ground between the patches is filled. What is too thin to have an inside (a glazing bar, a chair leg) takes the lightest of its neighbours, softened."""
    v, i = read(m); n = im.width; uv = v[:, 4:6].astype(np.float64) / 65535 * n; uv[:, 1] = n - uv[:, 1]; on = cover(uv[i].reshape(-1, 3, 2), n); a = np.asarray(im); core = ndimage.distance_transform_edt(on) >= 1.9
    far = ndimage.distance_transform_edt(~core); thin = on & (far > 2.3); w = ndimage.uniform_filter(on.astype(np.float32), 3); b = a.copy()
    for c in range(3): q = np.where(on, a[..., c], 0).astype(np.float32); q = ndimage.maximum_filter(q, 3) * on; b[..., c] = np.where(thin, np.clip(ndimage.uniform_filter(q, 3) / np.maximum(w, 1e-3), 0, 255), a[..., c])
    y, x = ndimage.distance_transform_edt(~(core | thin), return_distances=False, return_indices=True); return Image.fromarray(b[y, x])


def small(name):
    """One picture, mended, in two sizes."""
    im = Image.open(os.path.join(src, name + ".png")).convert("RGB"); w = im.width; im = mend(im, next(m for m in rooms if m.get("picture") in (slug(name), re.sub("-(day|evening)$", "", slug(name)))))
    for tag, side in (("l", w), ("s", max(1024, w // 2) if w > 1024 else 512)): f = f"{slug(name)}-{tag}"; p = os.path.join(to, f + ".webp"); (im.resize((side, side), Image.LANCZOS) if w > side else im).save(p, "WEBP", quality=80, method=6); sizes[f] = os.path.getsize(p)


with ThreadPoolExecutor(6) as p: list(p.map(small, sorted(f[:-4] for f in os.listdir(src) if f.endswith(".png"))))


def put(name, raw):
    """Bytes as text: some places that host pages hand out nothing but pictures, text and code."""
    f = name.replace(".bin", ".shape.json"); t = json.dumps(base64.b64encode(raw).decode()); open(os.path.join(to, f), "w").write(t); return f, len(t)


def squeeze(m):
    """A quarter of the size: corners in the order they are used, only the difference to the one before, low bytes and high bytes apart, then gzip. pub.js (unpack) does it backwards."""
    v, i = read(m); n, wide = v.shape; u, first = np.unique(i, return_index=True); u = u[np.argsort(first)]; new = np.zeros(n, np.int64); new[u] = np.arange(len(u)); v, i = v[u], new[i]
    planes = lambda a: np.ascontiguousarray(a).view(np.uint8).reshape(len(a), -1).T.tobytes(); raw = gzip.compress(planes(np.diff(v, axis=0, prepend=np.zeros((1, wide), np.uint16))) + planes(np.diff(i, prepend=0).astype(np.int32)[:, None]), 9, mtime=0); m["corners"] = len(u); m["file"], m["bytes"] = put(m["file"], raw)


def touch(n=1024, metres=.6):
    """Three heights in one picture that goes on without a seam, 60 cm of the house wide. Red: clay, soft dents and here and there the print of a finger. Green: cloth, threads over and under. Blue: plaster, stone and wood, pits and strokes."""
    r = np.random.default_rng(3); fx, fy = np.meshgrid(np.fft.fftfreq(n, 1 / n), np.fft.fftfreq(n, 1 / n)); f = np.hypot(fx, fy); x, y = np.meshgrid(np.arange(n), np.arange(n)); unit = lambda a: (a - a.mean()) / (a.std() + 1e-9)
    cloud = lambda lo, hi, sx=1., sy=1.: unit(np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * np.exp(-(np.hypot(fx * sx, fy * sy) / hi) ** 2) * (1 - np.exp(-(f / lo) ** 2))).real)
    clay = cloud(3, 16) * .55 + cloud(18, 60) * .16; prints = np.zeros((n, n))
    for _ in range(26): a, b, t_, w = *r.uniform(0, n, 2), r.uniform(0, 6.3), r.uniform(30, 46); dx, dy = (x - a + n / 2) % n - n / 2, (y - b * n / 6.3 + n / 2) % n - n / 2; u, v = dx * np.cos(t_) + dy * np.sin(t_), -dx * np.sin(t_) + dy * np.cos(t_); m = np.exp(-((u / w) ** 2 + (v / (w * 1.4)) ** 2) ** 2); prints = prints * (1 - m) + m * np.sin(np.hypot(u, v * .62 + 22 * np.sin(v / 60)) * 2 * np.pi / 6.4)
    clay += prints * .30; k = 2 * np.pi * 96 / n; weave = np.where((x * 96 // n + y * 96 // n) % 2, np.abs(np.sin(x * k / 2)), np.abs(np.sin(y * k / 2))) * 1.5 + cloud(20, 200) * .22 + cloud(3, 12) * .2; pits = cloud(4, 40) * .4 + cloud(30, 190) * .32 - np.clip(cloud(20, 70) - 1.5, 0, 2) * 1.1
    Image.fromarray(np.stack([np.clip(128 + 44 * unit(q), 0, 255) for q in (clay, weave, pits)], -1).astype(np.uint8)).save(os.path.join(to, "touch.webp"), "WEBP", quality=84, method=6)


touch(); more = os.path.join(src, "web", "simple.json")
if os.path.exists(more): rooms.append(json.load(open(more)))
him = os.path.join(src, "web", "scrappy-simple.json")
if os.path.exists(him): rooms.append(json.load(open(him)))
[squeeze(m) for m in rooms]; json.dump(rooms, open(os.path.join(to, "rooms.json"), "w"), separators=(",", ":")); put("ways.bin", gzip.compress(open(os.path.join(src, "web", "ways.bin"), "rb").read(), 9, mtime=0))
if os.path.exists(him):                                                      # what Scrappy does, and the light on his way
    told = json.load(open(os.path.join(src, "web", "round.json"))); lit = os.path.join(src, "web", "lamps.json"); lit = json.load(open(lit)) if os.path.exists(lit) else {}; told.update(lamps=lit.get("places", []), film=lit.get("film")); json.dump(told, open(os.path.join(to, "round.json"), "w"), separators=(",", ":")); put("round.bin", gzip.compress(open(os.path.join(src, "web", "round.bin"), "rb").read(), 9, mtime=0))
json.dump(sizes, open(os.path.join(to, "sizes.json"), "w"), separators=(",", ":"))
for f, side in (("plan-cellar", 1500), ("plan-bar", 1500), ("plan-rooms", 1500), ("plan-attic", 1500), ("front-evening", 1900)):
    if not os.path.exists(os.path.join(stills, f + ".png")): print("WEB missing", f); continue
    im = Image.open(os.path.join(stills, f + ".png")).convert("RGB"); im.thumbnail((side, side), Image.LANCZOS); im.save(os.path.join(to, ("front" if f == "front-evening" else f) + ".webp"), "WEBP", quality=82, method=6)
big = sum(os.path.getsize(os.path.join(to, f)) for f in os.listdir(to) if not f.endswith("-s.webp")); less = sum(os.path.getsize(os.path.join(to, f)) for f in os.listdir(to) if not f.endswith("-l.webp")); print(f"WEB {len(os.listdir(to))} files, {big / 1e6:.0f} MB on a computer, {less / 1e6:.0f} MB on a phone")
