"""The file of six 3D pieces a city has in the event headers (home/assets/stage/city/<city>/<city>.bin on the three day sites): look into it, or swap one piece.

  python city_file.py list <city>.bin
  python city_file.py put  <city>.bin <piece>.npz <new city>.bin       the piece with the same name is replaced, the others stay as they are, byte for byte

A piece (.npz): p, n points and their directions, f triangles, mi material of each point, ti how far it goes to the second colour, ao k a b how much it sees of the
sky, of the main lamp and of the left and right coloured lamps (all 0..1 but mi), and meta: json with name, pose and mats. In mats the surface is given by its name.
The file: gzip; length of a json head, the head, then for each piece one run after the other: x, y, z, direction, the six numbers per point, triangles. The page reads it in stage-city.js.
"""
import gzip, json, struct, sys
import numpy as np


def parts(path):
    raw = open(path, "rb").read(); raw = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw; n = struct.unpack("<I", raw[:4])[0]; head = json.loads(raw[4:4 + n]); at = 4 + n; body = []
    for h in head["items"]:
        size = h["v"] * 14 + h["t"] * 6; body.append(raw[at:at + size]); at += size
    assert at == len(raw), "not the file this script knows"
    return head, body


def unpack(h, raw):
    b = np.frombuffer(raw, np.uint8); at = 0; v, t = h["v"], h["t"]
    def u16(k):
        nonlocal at
        o = b[at:at + k].astype(np.int64) | b[at + k:at + 2 * k].astype(np.int64) << 8; at += 2 * k; return o
    def run(k): a = u16(k); return np.cumsum((a >> 1) ^ -(a & 1))
    def r8(k):
        nonlocal at
        o = np.cumsum(b[at:at + k].astype(np.int64)) & 255; at += k; return o
    p = np.stack([run(v) for _ in range(3)], 1) * h["q"] + np.array(h["o"]); o = [r8(v).astype(np.uint8).astype(np.int8) / 127. for _ in range(2)]; z = 1 - abs(o[0]) - abs(o[1]); s = lambda x: np.where(x >= 0, 1, -1)
    n = np.stack([np.where(z < 0, (1 - abs(o[1])) * s(o[0]), o[0]), np.where(z < 0, (1 - abs(o[0])) * s(o[1]), o[1]), z], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); rest = [r8(v) for _ in range(6)]; w = u16(t * 3); first = np.cumsum(w == 0) - (w == 0); return dict(p=p, n=n, f=(first - w).reshape(-1, 3), **dict(zip(("mi", "ti", "ao", "k", "a", "b"), rest)))


def order(f, count):
    """Triangles in fans, each next to the last one, and points numbered as they turn up: neighbours pack small and draw fast."""
    near = [[] for _ in range(count)]
    for i, t in enumerate(f.tolist()):
        for a in t: near[a].append(i)
    live = np.array([len(x) for x in near]); done = np.zeros(len(f), bool); when = np.zeros(count, int); clock, stack, out, at, F = 33, [], [], 0, f.tolist(); v = 0
    while v >= 0:
        ring = []
        for t in near[v]:
            if done[t]: continue
            done[t] = True; out.append(t)
            for a in F[t]:
                stack.append(a); ring.append(a); live[a] -= 1
                if clock - when[a] > 32: when[a] = clock; clock += 1
        best, v = -1, -1
        for a in ring:
            if live[a] > 0:
                q = clock - when[a] if clock - when[a] + 2 * live[a] <= 32 else 0
                if q > best: best, v = q, a
        while v < 0 and stack:
            a = stack.pop(); v = a if live[a] > 0 else -1
        while v < 0 and at < count:
            v = at if live[at] > 0 else -1; at += 1
    f = f[out]; new = np.full(count, -1); use = []
    for a in f.ravel().tolist():
        if new[a] < 0: new[a] = len(use); use.append(a)
    return new[f], np.array(use)


def pack(piece, surfaces):
    meta = json.loads(str(piece["meta"])); f, use = order(piece["f"].astype(int), len(piece["p"])); g = {k: piece[k][use] for k in ("p", "n", "mi", "ti", "ao", "k", "a", "b")}; v, t = len(use), len(f)
    lo, hi = g["p"].min(0), g["p"].max(0); q = float((hi - lo).max() / 4096); x = np.round((g["p"] - lo) / q).astype(np.int64); out = []
    u16 = lambda a: out.append((a & 255).astype(np.uint8).tobytes() + (a >> 8).astype(np.uint8).tobytes()); r8 = lambda a: out.append((np.diff(a.astype(np.int64), prepend=0) & 255).astype(np.uint8).tobytes())
    for k in range(3): d = np.diff(x[:, k], prepend=0); u16((d << 1) ^ (d >> 63))
    n = g["n"] / np.abs(g["n"]).sum(1, keepdims=True); s = lambda a: np.where(a >= 0, 1, -1); low = n[:, 2] < 0; o = np.where(low[:, None], np.stack([(1 - abs(n[:, 1])) * s(n[:, 0]), (1 - abs(n[:, 0])) * s(n[:, 1])], 1), n[:, :2]); o = np.round(o * 127).astype(int); r8(o[:, 0]); r8(o[:, 1])
    r8(g["mi"]); [r8(np.round(np.clip(g[k], 0, 1) * 248).astype(int)) for k in ("ti", "ao", "k", "a", "b")]
    w = f.ravel(); first = np.maximum.accumulate(np.r_[-1, w[:-1]]) + 1; u16(first - w)
    mats = []
    for m in meta["mats"]: m = list(m); m[12] = surfaces.index(m[12]) if isinstance(m[12], str) else m[12]; mats.append([round(float(y), 4) + 0. for y in m])
    return {"n": meta["name"], "v": v, "t": t, "g": t, "q": round(q, 8), "o": [round(float(y), 5) for y in lo], "p": meta["pose"], "m": mats}, b"".join(out)


def put(city, piece, new):
    head, body = parts(city); h, b = pack(np.load(piece), head["s"]); k = [i["n"] for i in head["items"]].index(h["n"]); was = head["items"][k]; head["items"][k] = h; body[k] = b
    j = json.dumps(head, separators=(",", ":")).encode(); raw = struct.pack("<I", len(j)) + j + b"".join(body); z = gzip.compress(raw, 9, mtime=0); open(new, "wb").write(z); print(f"{h['n']}: {was['v']} points before, {h['v']} now ({h['t']} triangles); the file has {len(z) // 1024} KB, it had {len(open(city, 'rb').read()) // 1024}")


if __name__ == "__main__":
    if sys.argv[1] == "put": put(*sys.argv[2:5])
    else:
        for h, b in zip(*(lambda r: (r[0]["items"], r[1]))(parts(sys.argv[2]))): print(f"{h['n']:12} {h['v']:6} points {h['t']:6} triangles {len(h['m']):3} materials {len(gzip.compress(b, 9)) // 1024:4} KB")
