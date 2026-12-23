"""Step 7: everything into one small file for the page.  python pack.py  -> docs/logo.bin
What is in it (after un-gzipping): 4 bytes length of the list, the list (JSON), then the streams one after the other. See unpack() in logo.js, which is the same thing backwards."""
import gzip, json, os, sys, glob, struct
import numpy as np, meshoptimizer as M
import place
CX, CY, CAM, Q = 466, 488, 2800., 16                                            # Q steps to a pixel of the drawn logo
ORDER = ["disc", "star_l", "star_r", "beam", "back_lime", "lime_chest", "lime_chest_core", "lime_head", "lime_head_core", "lime_eye_l_black", "lime_eye_l", "lime_eye_r_black", "lime_eye_r", "lime_nose",
         "back_cyan", "cyan_head", "cyan_head_core", "cyan_eye_l_black", "cyan_eye_l", "cyan_eye_r_black", "cyan_eye_r", "cyan_nose", "tongue", "tongue_in", "back_bow", "bow_l", "bow_r", "bow_knot",
         "back_ufo", "ufo_belly", "ufo_ring", "ufo_dome", "lamp_l", "lamp_c", "lamp_r", "back_letters", "top_F", "top_E", "top_L", "top_I", "top_N", "top_E2", "low_i", "low_n", "low_v", "low_a", "low_d", "low_e", "low_r", "low_s"]
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
# the feelers bend like springs: from the root upwards more and more; only what belongs to the feeler (a line from root to ball, so wide)
FEEL = dict(lime=((326, 305), (282, 133), 74), cyan=((712, 300), (746, 188), 74))


def bend(n, p):
    g = "lime" if n in ("back_lime", "lime_head", "lime_head_core") else "cyan" if n in ("back_cyan", "cyan_head", "cyan_head_core") else None
    if not g: return np.zeros(len(p), int)
    (x0, y0), (x1, y1), wide = FEEL[g]; t = np.clip((y0 - p[:, 1]) / (y0 - y1), 0, 1.4); x = x0 + (x1 - x0) * np.minimum(t, 1) ** .7; near = np.abs(p[:, 0] - x) < np.where(t > .55, wide, 26 + 10 * (1 - t)); return np.round(255 * np.clip(t ** 1.6, 0, 1) * near * (t > 0)).astype(int)


def oct_(n):
    n = n / np.abs(n).sum(1, keepdims=True); f = n[:, 2] < 0; x, y = n[:, 0].copy(), n[:, 1].copy(); sx, sy = np.where(x >= 0, 1, -1), np.where(y >= 0, 1, -1); x[f], y[f] = ((1 - np.abs(n[:, 1])) * sx)[f], ((1 - np.abs(n[:, 0])) * sy)[f]; return np.round(np.c_[x, y] * 127).astype(int)


def main(out):
    AO = np.load("ao.npz"); parts, S = [], {k: [] for k in ("edge", "tri", "x", "y", "z", "u", "v", "ao", "bend")}; tot = 0
    for n in ORDER:
        d = np.load(f"page/{n}.npz"); p, nn, f = d["p"].astype(float), d["n"].astype(float), d["f"]; ao = np.clip(AO[n], 0, 1); b = bend(n, p); w = (CAM - p[:, 2]) / CAM; q = np.round(np.c_[(p[:, 0] - CX) * w, -(p[:, 1] - CY) * w, p[:, 2]] * Q).astype(int); o = oct_(nn * [1, -1, 1]); a = np.round(ao * 63).astype(int)
        f = f[:, ::-1]; key = np.c_[q, o, a, b]; key, inv = np.unique(key, axis=0, return_inverse=True); f = inv.ravel()[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; i = np.ascontiguousarray(f.ravel(), np.uint32); o2 = np.zeros_like(i); M.optimize_vertex_cache(o2, i, len(i), len(key)); f = o2.reshape(-1, 3).astype(int)
        # the triangles, one after the other: which edge of the last ones it hangs on, and which point it adds
        new = -np.ones(len(key), int); cnt = 0; fifo = []; order = []; ref = []
        for t in f:
            hit = None
            for k in range(min(len(fifo), 40)):
                e = fifo[-1 - k]
                for r in range(3):
                    if t[r] == e[1] and t[(r + 1) % 3] == e[0]: hit = (k, r, e); break
                if hit: break
            if hit:
                k, r, e = hit; t = np.roll(t, -r); S["edge"].append(k + 1); c = t[2]
                if new[c] < 0: S["tri"].append(0); new[c] = cnt; cnt += 1; order.append(c); ref.append((new[t[0]], new[t[1]], new[e[2]]))
                else: S["tri"].append(cnt - new[c])
            else:
                S["edge"].append(0)
                for c in t:
                    if new[c] < 0: S["tri"].append(0); new[c] = cnt; cnt += 1; order.append(c); ref.append((cnt - 2, -1, -1))
                    else: S["tri"].append(cnt - new[c])
            for r in ((1, 2), (2, 0)) if hit else ((0, 1), (1, 2), (2, 0)): fifo.append((t[r[0]], t[r[1]], t[3 - r[0] - r[1]]))
            fifo = fifo[-40:]
        K = key[order]
        for j, (a_, b_, c_) in enumerate(ref):
            if b_ >= 0: g = K[a_, :3] + K[b_, :3] - K[c_, :3]; h = (K[a_, 3:] + K[b_, 3:]) >> 1; g = np.where(np.abs(g - K[a_, :3]) > 1200, K[a_, :3], g)
            elif a_ >= 0: g, h = K[a_, :3], K[a_, 3:]
            else: g, h = np.zeros(3, int), np.zeros(4, int)
            r = np.r_[K[j, :3] - g, K[j, 3:] - h]
            for s, v in zip(("x", "y", "z", "u", "v", "ao", "bend"), r): S[s].append(int(v))
        parts.append([n, str(d["mat"]), len(K), len(f)]); tot += len(K)
    zz = lambda v: np.where(np.array(v) < 0, -2 * np.array(v) - 1, 2 * np.array(v)); blobs, lens = [], []
    for k in ("edge", "tri", "x", "y", "z", "u", "v", "ao", "bend"):
        v = np.array(S[k]) if k in ("edge", "tri") else zz(S[k]); lo = np.minimum(v, 255).astype(np.uint8); big = v[v >= 255].astype(np.uint16)          # one byte each; 255 means: look in the list of big ones
        blobs += [lo.tobytes(), big.astype("<u2").tobytes()]; lens.append([len(lo), len(big)])
    head = json.dumps(dict(q=Q, cam=CAM, parts=parts, streams=lens), separators=(",", ":")).encode(); raw = struct.pack("<I", len(head)) + head + b"".join(blobs); z = gzip.compress(raw, 9, mtime=0); open(out, "wb").write(z)
    print(tot, "points", sum(p[3] for p in parts), "triangles", len(raw) // 1000, "KB raw", len(z) // 1000, "KB packed"); at = 4 + len(head)
    for k, l in zip(("edge", "tri", "x", "y", "z", "u", "v", "ao", "bend"), lens): m = l[0] + 2 * l[1]; print(f"   {k:5} {m:7} -> {len(gzip.compress(raw[at:at + m], 9)):6}   big ones {l[1]}"); at += m


main(os.path.join(place.SITE, "logo.bin"))
