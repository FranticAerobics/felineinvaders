"""Takes the shimmer out of the fur in a clip. A strand is thinner than a pixel, so every picture draws it a little differently; here each picture is averaged with its neighbours, every spot followed along its own movement.
What really changes between two pictures (a lid coming down, the eye moving) is left alone.

    ../../tools/venv/bin/python steady.py <folder with 0000.png, 0001.png ...> <new folder> [neighbours on each side, 4]        the clip has to be a loop
"""
import sys
from multiprocessing import Pool
from pathlib import Path
import cv2, numpy as np

soft = lambda im, s: cv2.GaussianBlur(im, (0, 0), s)


def one(job):
    files, i, reach, out = job; cv2.setNumThreads(1); load = lambda k: cv2.imread(str(files[k % len(files)])).astype(np.float32); here = load(i); g0 = soft(cv2.cvtColor(here, cv2.COLOR_BGR2GRAY), 2.2); h, w = g0.shape; y, x = np.mgrid[0:h, 0:w].astype(np.float32); total, weight = here.copy(), np.ones((h, w, 1), np.float32); quiet = soft(here, 3.); dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); last = {}
    for k in [s * q for q in range(1, reach + 1) for s in (1, -1)]:
        there = load(i + k); g = soft(cv2.cvtColor(there, cv2.COLOR_BGR2GRAY), 2.2); to8 = lambda q: np.clip(q, 0, 255).astype(np.uint8); side = np.sign(k); f = dis.calc(to8(g0), to8(g), last.get(side).copy() if side in last else None); last[side] = f; f = np.dstack([soft(f[..., 0], 9), soft(f[..., 1], 9)])      # he moves in one piece: only the slow part of the movement counts
        moved = cv2.remap(there, x + f[..., 0], y + f[..., 1], cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE); off = np.abs(soft(moved, 3.) - quiet).max(2); u = (np.exp(-(off / 3.2) ** 2) * (1 - .12 * abs(k)))[..., None]; total += u * moved; weight += u
    cv2.imwrite(str(out / files[i].name), np.clip(total / weight + .5, 0, 255).astype(np.uint8)); return i


if __name__ == "__main__":
    files = sorted(Path(sys.argv[1]).glob("[0-9]*.png")); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); reach = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    with Pool(6) as p: print("steady", len(list(p.imap_unordered(one, [(files, i, reach, out) for i in range(len(files))]))), "pictures")
