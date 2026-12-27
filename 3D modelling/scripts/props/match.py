# SPDX-License-Identifier: Apache-2.0
"""Two questions a computer answers better than an eye. Needs the kit's Python, no Blender.

    python match.py concept picture.png                         is this a picture one can build from? one thing, whole, on a plain ground, large enough
    python match.py outline picture.png front.png [sheet.jpg]   how well does the built thing cover the picture, and where not
    python match.py shape rough.obj model.obj                   the same for a rough shape made from the picture by an AI: seen from the front, the side and above

The rough shape is something to measure with. It is never cleaned up into the model: up close it is one melted lump.
"""
import sys
import cv2, numpy as np


def cut(path):
    """What is the thing and what is the ground? By the clear background, or by the colour of the border. (mask, picture, how plain the ground is)"""
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None: sys.exit(f"Cannot open {path}.")
    if im.ndim == 2: im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    if im.shape[2] == 4 and im[..., 3].min() < 128: return im[..., 3] > 127, im[..., :3], 0.
    lab = cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2LAB).astype(float); edge = np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]); ground = np.median(edge, 0); far = np.linalg.norm(lab - ground, axis=2); plain = float(np.percentile(np.linalg.norm(edge - ground, axis=1), 90)); line = cv2.threshold(np.clip(far, 0, 255).astype(np.uint8), 0, 255, cv2.THRESH_OTSU)[0]; m = (far > max(18, 2.5 * plain, .9 * line)).astype(np.uint8)
    return cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0, im[..., :3], plain


def concept(path):
    m, im, plain = cut(path); h, w = m.shape; n, _, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8)); big = sorted(st[1:, 4], reverse=True); bad = []
    if not big: return ["nothing is on it, or it has the colour of the ground"]
    if plain > 14: bad.append("the ground is not plain: ask for one even colour, no floor, no shadow, no scene")
    more = sum(b > .04 * big[0] for b in big) - 1
    if more: bad.append(f"{more + 1} things are on it: one thing a picture")
    side = [s for s, x in (("top", m[:2]), ("bottom", m[-2:]), ("left", m[:, :2]), ("right", m[:, -2:])) if x.mean() > .004]
    if side: bad.append("cut off at the " + " and ".join(side) + ": the whole thing with some air round it")
    k = st[1 + int(np.argmax(st[1:, 4]))]
    if max(k[2], k[3]) < 500: bad.append(f"small: the thing is {max(k[2], k[3])} pixels long, 500 at least, 1000 is good")
    return bad


def frame(m, size=900):
    """The thing alone, its longer side as long as the sheet."""
    y, x = np.where(m); return x.min(), y.min(), size / max(np.ptp(x) + 1, np.ptp(y) + 1)


def cover(a, b, size=900):
    """Lays outline on outline, moves and scales b a little until it fits best. (share they have in common, how far apart the outlines are in % of the size, both masks)"""
    def on(m): x, y, k = frame(m, size); return cv2.warpAffine(m.astype(np.uint8) * 255, np.float32([[k, 0, 60 - x * k], [0, k, 60 - y * k]]), (size + 120, size + 120), flags=cv2.INTER_AREA) > 127
    A, B = on(a), on(b); share = lambda q: (A & q).sum() / (A | q).sum(); move = lambda p: cv2.warpAffine(B.astype(np.uint8) * 255, np.float32([[p[2], 0, p[0] + 510 * (1 - p[2])], [0, p[2], p[1] + 510 * (1 - p[2])]]), B.shape[::-1]) > 127; best, p = share(B), [0., 0., 1.]
    for step in (16, 8, 4, 2, 1):
        again = True
        while again:
            again = False
            for k, s in ((0, step), (0, -step), (1, step), (1, -step), (2, step / 900), (2, -step / 900)):
                q = list(p); q[k] += s; v = share(move(q))
                if v > best + 1e-6: best, p, again = v, q, True
    B = move(p); line = lambda m: cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0; away = lambda m, n: cv2.distanceTransform((~line(n)).astype(np.uint8), cv2.DIST_L2, 5)[line(m)]; d = np.concatenate([away(A, B), away(B, A)]); return best, float(d.mean()) / size * 100, float(np.percentile(d, 95)) / size * 100, A, B


def where(A, B):
    """The biggest differences in words."""
    out = []; h, w = A.shape
    for m, t in ((A & ~B, "missing"), (B & ~A, "too much")):
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)); n, _, st, c = cv2.connectedComponentsWithStats(m)
        for i in sorted(range(1, n), key=lambda i: -st[i, 4])[:3]:
            if st[i, 4] > 250: out.append((st[i, 4], f"{t}: {st[i, 2] / 9:.0f} x {st[i, 3] / 9:.0f}% of the size, at {100 * c[i][0] / w:.0f}% from the left, {100 * c[i][1] / h:.0f}% from the top"))
    return [t for _, t in sorted(out, reverse=True)[:4]]


def outline(pic, built, sheet=None):
    a, ia, _ = cut(pic); b, ib, _ = cut(built); s, mean, far, A, B = cover(a, b); print(f"outline: {s * 100:.0f}% in common, {mean:.1f}% of the size apart on average, {far:.1f}% at the worst places"); print("\n".join("  " + t for t in where(A, B)))
    if sheet:
        def on(m, im): x, y, k = frame(m); im = np.where(m[..., None], im, 235).astype(np.uint8); return cv2.warpAffine(im, np.float32([[k, 0, 60 - x * k], [0, k, 60 - y * k]]), (1020, 1020), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC, borderValue=(235, 235, 235))
        both = np.full((1020, 1020, 3), 235, np.uint8); both[A & B] = (150, 150, 150); both[A & ~B] = (60, 60, 220); both[B & ~A] = (220, 140, 40); cv2.imwrite(sheet, np.hstack([on(a, ia), on(b, ib), both]))
    return s


def shape(rough, model):
    import trimesh
    def views(p):
        t = trimesh.load(p, force="mesh"); v = t.vertices - t.bounds.mean(0); v = v / np.ptp(v, axis=0).max(); out = []
        for i, j in ((0, 2), (1, 2), (0, 1)):
            m = np.zeros((1000, 1000), np.uint8); q = np.round((v[:, (i, j)] * (1, -1) * .9 + .5) * 1000).astype(np.int32)
            for f in t.faces: cv2.fillConvexPoly(m, q[f], 255)
            out.append(m > 0)
        return out, np.ptp(v, axis=0)
    (a, sa), (b, sb) = views(rough), views(model); print("size, wide deep high: rough", *np.round(sa, 2), " model", *np.round(sb, 2))
    for n, x, y in zip(("front", "side", "above"), a, b): s, mean, _, A, B = cover(x, y); print(f"{n}: {s * 100:.0f}% in common, {mean:.1f}% apart"); print("\n".join("  " + t for t in where(A, B)))


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "concept": bad = concept(a[1]); print("\n".join("  " + b for b in bad) if bad else "a picture one can build from"); sys.exit(bool(bad))
    elif len(a) in (3, 4) and a[0] == "outline": outline(*a[1:])
    elif len(a) == 3 and a[0] == "shape": shape(*a[1:])
    else: sys.exit(__doc__)
