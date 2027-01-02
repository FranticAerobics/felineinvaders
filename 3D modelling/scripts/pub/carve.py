# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Wood that was really cut: hollows of an adze, lines drawn with a gouge along the grain, cracks where it dried, the grain parting round a knot. All of it is shape, in metres, so that light falls into it; nothing is a drawing of wood.

Only the film version is really cut. The light house gets the same strokes as light and shade, each piece from another spot of one carved sheet of six metres (stuff.sheet()); the simple house gets the tone alone.
"""
import numpy as np


def grain(L, G, rows, cols, seed=0, lines=1., bites=1., cracks=3, knots=2, bite=(.70, .060), flow_=1., thin=1., hewn=0., long=(.5, 1.8)):
    """A piece L long and G round (it closes on itself). Returns how far out every spot is (rows x cols, metres, minus is in), and three things the paint asks for: how much of it is a cut (0 to 1, where the dark stain stays), how much it stands out (0 to 1, where a dry brush leaves colour) and the tone of its own knife cut (-.5 to .5)."""
    r = np.random.default_rng(abs(int(seed)) + 11); s, u = np.linspace(0, L, rows), np.linspace(0, G, cols); S, U = np.meshgrid(s, u, indexing="ij"); ds, du = s[1], u[1]; round_ = lambda d: (d + G / 2) % G - G / 2; turn = 2 * np.pi / G
    flow = flow_ * .009 * np.sin(1.7 * S + r.uniform(0, 6)) + flow_ * .004 * np.sin(4.3 * S + r.uniform(0, 6) + 1.4 * np.sin(turn * U + r.uniform(0, 6))); D = np.zeros((rows, cols)); C = np.zeros((rows, cols)); own = np.zeros((rows, cols))
    for _ in range(knots):                                                   # the lines part round a knot, and the knot itself is a few rings
        a, b, q = r.uniform(.06, .94) * L, r.uniform(0, G), r.uniform(.016, .034) * min(1, G / .5); i = slice(max(0, int((a - 7 * q) / ds)), int((a + 7 * q) / ds) + 2); d = round_(U[i] - b); e = S[i] - a; near = np.exp(-(e / (3.2 * q)) ** 2 - (d / (2.2 * q)) ** 2); flow[i] -= .80 * d * near
        far = np.hypot(e / 1.35, d) / q; ring = np.exp(-far ** 4 * .5) * np.cos(far * 11.); D[i] += .0011 * ring + .0022 * np.exp(-far ** 2 * 1.2); C[i] = np.maximum(C[i], np.exp(-far ** 4 * .5) * np.clip(-ring, 0, 1) * .8 + .5 * np.exp(-(far * 3) ** 2))
    W = U + flow
    if bites:                                                                # long flat cuts along the grain, one beside the other, with a sharp ridge where two of them meet
        bs, bu = bite; nu = max(3, round(G / bu)); bu = G / nu; F = np.full((rows, cols), 9.)
        for a in range(-1, int(L / bs) + 2):
            for b in range(nu): s0, u0 = (a + .5 + .5 * (b % 2) + r.uniform(-.30, .30)) * bs, (b + .5 + r.uniform(-.24, .24)) * bu; i = slice(max(0, int((s0 - 1.9 * bs) / ds)), max(0, int((s0 + 1.9 * bs) / ds) + 1)); tilt = r.uniform(-.25, .25); d = round_(U[i] - u0); q = ((S[i] - s0 + tilt * d) / (.66 * bs)) ** 2 + (d / (.66 * bu)) ** 2 + r.uniform(-.34, .42); near = q < F[i]; F[i] = np.where(near, q, F[i]); own[i] = np.where(near, r.uniform(-.5, .5), own[i])
        D += .0046 * bites * (np.minimum(F, 1.15) - .8)
    if hewn:                                                                # an old beam under the axe: long flat cuts, three to seven times as long as wide, no two alike, in groups, with plain wood left between them. hewn: how much of it was cut
        F = np.zeros((rows, cols)); here = r.uniform(0, L, max(2, int(L / .40))), r.uniform(0, G, max(2, int(L / .40)))
        for _ in range(int(hewn * L * G / .0115)):
            w = r.uniform(.030, .082) * min(1., (G / .9) ** .5); l = w * r.uniform(3.2, 7.); deep = r.uniform(.0040, .0135) * (w / .055) ** .5; k = r.integers(len(here[0])); s0, u0 = (here[0][k] + r.normal(0, .15), here[1][k] + r.normal(0, .07)) if r.random() < .55 else (r.uniform(-.06, 1.06) * L, r.uniform(0, G)); way, lean, tilt = r.choice((1, -1)), r.uniform(-.13, .13), r.uniform(-.055, .055)
            i = slice(max(0, int((s0 - l / 2) / ds)), max(0, int((s0 + l / 2) / ds) + 2)); t = way * (S[i] - s0) / l + .5; d = round_(U[i] - u0) + lean * (S[i] - s0); q = np.abs(d) / (w / 2); in_ = (q < 1) & (t > 0) & (t < 1); z = np.where(in_, (-deep * (1 - q ** 2.6) + tilt * d * (1 - q)) * np.clip(t / .07, 0, 1) * np.clip((1 - t) / .60, 0, 1) ** .7, 0); near = z < F[i]; F[i] = np.where(near, z, F[i]); own[i] = np.where(near, r.uniform(-.5, .5), own[i]); C[i] = np.maximum(C[i] * ~near, np.where(near, .55 * np.clip(1 - t / .09, 0, 1), 0))      # the axe goes in steep and comes out flat; the dark stays where it went in
        D += F

    def line(s0, l, u0, w, deep, jag=.0016, lip=.34):
        i0, i1 = max(0, int((s0 - l / 2) / ds)), min(rows, int((s0 + l / 2) / ds) + 1)
        if i1 - i0 < 3: return
        m = int((.034 + 3 * w) / du) + 1; j = (int(u0 / du) + np.arange(-m, m + 1)) % (cols - 1); i = np.arange(i0, i1); t = (s[i] - s0) / l + .5; way = (np.sin(np.pi * np.clip(t, 0, 1)) ** .6)[:, None]; off = round_(W[i0:i1][:, j] - u0) + (jag * np.cumsum(r.normal(0, 1, len(i))) * np.sqrt(ds) if jag else np.zeros(len(i)))[:, None]; a = np.abs(off) / (w * (.45 + .55 * way)); v = np.clip(1 - a, 0, 1)
        ix = np.ix_(i, j); D[ix] += way * deep * (-v ** .8 + lip * np.exp(-((a - 1.5) / .55) ** 2)); C[ix] = np.maximum(C[ix], way * np.clip(v * 1.5, 0, 1) * min(1, deep / .0030))

    own_way = r.uniform(.45, 1.35); near_ = r.uniform(0, G, max(1, int(G / .11)))            # no two boards were cut by the same mood: one has a few strokes, the next has many, and strokes come in groups
    for _ in range(int(L * G * 105 * lines * own_way) + (L * G > .01)): u0 = r.choice(near_) + r.normal(0, .020) if r.random() < .62 else r.uniform(0, G); big = r.random() ** 2.2; line(r.uniform(-.02, 1.02) * L, r.uniform(.06, .22) + .55 * big, u0 % G, thin * (.0034 + .0062 * big), thin * (.0011 + .0036 * big), .0016 * thin)
    for _ in range(int(L * G * 9 * own_way)):                                # where the knife slipped: a short nick across the grain
        a, b, l, w, turn_, deep = r.uniform(.02, .98) * L, r.uniform(0, G), r.uniform(.010, .030), r.uniform(.0022, .0036), r.uniform(.5, 2.6), r.uniform(.0016, .0038); i = slice(max(0, int((a - l) / ds)), int((a + l) / ds) + 2); d = round_(U[i] - b); e = S[i] - a; p, q = e * np.cos(turn_) + d * np.sin(turn_), -e * np.sin(turn_) + d * np.cos(turn_); cut_ = np.clip(1 - np.abs(q) / max(w, .8 * ds * abs(np.sin(turn_))), 0, 1) * np.clip(1 - (p / l * 2) ** 2, 0, 1); D[i] -= deep * cut_; C[i] = np.maximum(C[i], .5 * cut_)
    for _ in range(cracks): line(r.uniform(.05, .95) * L, r.uniform(*long) * min(1, L / 2), r.uniform(0, G), r.uniform(.006, .0095), r.uniform(.010, .020), .010, .05)
    D[:, -1], C[:, -1], own[:, -1] = D[:, 0], C[:, 0], own[:, 0]; return D, np.stack([C, ridge(D, ds, du), own], -1)


def ridge(D, ds, du):
    """What stands out from what is round it, 0 to 1."""
    def soft(Q, n, ax): n = max(1, n); Q = np.moveaxis(Q, ax, 0); P = np.concatenate([np.repeat(Q[:1], n + 1, 0), Q, np.repeat(Q[-1:], n, 0)]); S = np.cumsum(P, 0); return np.moveaxis((S[2 * n + 1:] - S[:-2 * n - 1]) / (2 * n + 1), 0, ax)
    return np.clip((D - soft(soft(D, int(.030 / ds), 0), int(.016 / du), 1)) / .0011 - .15, 0, 1)


def onto(P, D):
    """Moves a closed surface P (rows, cols, 3) out by D, straight away from itself."""
    a, b = np.gradient(P, axis=1), np.gradient(P, axis=0); a[:, 0] = a[:, -1] = P[:, 1] - P[:, -2]; N = np.cross(a, b); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12; Q = P + N * D[..., None]; Q[:, -1] = Q[:, 0]; return Q


def told(o, C):
    """The thing remembers where it was cut; stuff.wood() and stuff.paint() ask for it."""
    v = np.zeros((len(o.data.vertices), 3), np.float32); c = np.concatenate([np.reshape(q, (-1, 3)) for q in C]); v[:len(c)] = c; o.data.attributes.new("cut", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.ravel()); return o


def block(size, along, r, seed):
    """A squared piece of wood that went under the knife on all four sides: hollows, grain, and edges with bits knocked off. Points (rows, cols, 3) about its middle, the three things of grain(), and where the grain runs."""
    R = np.random.default_rng(abs(int(seed)) + 5); a, b = (along + 1) % 3, (along + 2) % 3; L, p, q = size[along], size[a], size[b]; c = min(max(r, .0045), .32 * min(p, q)); w = np.linspace(0, np.pi / 2, 6); x, y = [], []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))): x += list(sx * (p / 2 - c) + c * np.cos(w + k * np.pi / 2)); y += list(sy * (q / 2 - c) + c * np.sin(w + k * np.pi / 2))
    x, y = np.array(x + x[:1]), np.array(y + y[:1]); u = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; G = u[-1]; rows, cols = max(7, int(L / .013) + 1), max(25, int(G / .0052) + 1); at, s = np.linspace(0, G, cols), np.linspace(0, L, rows); X, Y = np.interp(at, u, x), np.interp(at, u, y); thin = min(1., min(p, q) / .045)
    D, C = grain(L, G, rows, cols, seed, lines=.55 * min(1., L / .30), bites=.62 * thin * min(1., L / .40), cracks=int(R.random() < L * G * .35), knots=int(R.random() < L * G * .8), bite=(min(.75, max(.07, L / 1.6)), min(.050, max(.012, max(p, q) / 3.2))))
    for k in range(4):                                                       # the four edges: never straight, here and there a bit is gone
        m = (u[6 * k] + u[6 * k + 5]) / 2; far = np.abs((at - m + G / 2) % G - G / 2); n = max(3, int(L / .07)); chip = np.interp(s, np.linspace(0, L, n), R.random(n) ** 3); gone = np.exp(-(far / (.55 * c + .0035)) ** 2)[None] * chip[:, None]; D -= .0042 * thin * gone; C[..., 1] = np.maximum(C[..., 1], np.clip(gone * 1.3 + .45 * np.exp(-(far / (.5 * c + .002)) ** 2)[None], 0, 1)); C[..., 0] *= 1 - .7 * np.clip(gone, 0, 1)
    P = np.zeros((rows, cols, 3)); P[..., along] = (s - L / 2)[:, None]; P[..., a] = X; P[..., b] = Y + (.0011 * np.sin(s * 2.3 + R.uniform(0, 6)))[:, None] * thin; C[:, -1] = C[:, 0]; return onto(P, D), C, np.stack(np.broadcast_arrays(s[:, None], at[None]), -1)


def round_top(name, R0, z0, z1, mat, seed, n=7):
    """A round table top as a joiner glues it: boards side by side with a thin straight gap, sawn round, the rim taken down with a knife."""
    import kit
    r = np.random.default_rng(seed); g = kit.Bag(); cuts = []; w = r.uniform(.78, 1.22, n); e = np.r_[0, np.cumsum(w / w.sum())] * 2 * R0 - R0
    for y0, y1 in zip(e, e[1:]):
        wd = y1 - y0; cols, rows = int(wd / .0021) + 2, int(2 * R0 / .006) + 1; D, C = grain(2 * R0, wd * 1.25, rows, int(cols * 1.25) + 1, int(r.integers(1e6)), lines=.8, bites=.14, cracks=int(r.random() < .25), knots=int(r.random() < .3), bite=(.60, .050), flow_=.06, thin=.46); edge = np.array([.0006, .0011, .0017, .0026, .0040]); y = np.r_[y0 + edge, np.linspace(y0 + .006, y1 - .006, cols - 4), (y1 - edge)[::-1]]; half = np.sqrt(np.maximum(1e-6, R0 ** 2 - y ** 2)); X = np.linspace(-1, 1, rows)[:, None] * half[None]; i = np.clip(((X + R0) / (2 * R0) * (rows - 1)).round().astype(int), 0, rows - 1); j = np.broadcast_to(np.clip(((y - y0) / wd * (cols - 1)).round().astype(int), 0, cols - 1), i.shape); d, c = D[i, j], C[i, j].copy()
        seam, rim = np.minimum(y - y0, y1 - y)[None], np.maximum(R0 - np.hypot(X, y[None]), 0); Z = z1 + d - .0030 * np.exp(-seam / .0011) - .0075 * np.exp(-rim / .0040) + r.uniform(-.0012, .0010) + (y - (y0 + y1) / 2)[None] * r.uniform(-.014, .014); c[..., 1] = np.maximum(c[..., 1], .9 * np.exp(-((rim - .004) / .007) ** 2)); c[..., 1] = np.maximum(c[..., 1], .5 * np.exp(-((seam - .0022) / .0016) ** 2)); c[..., 0] = np.maximum(c[..., 0], np.exp(-seam / .0009)); P = np.stack([X, np.broadcast_to(y, X.shape), Z], -1); P = np.concatenate([P[:, :1] - (0, 0, .02), P, P[:, -1:] - (0, 0, .02)], 1); dark = np.zeros_like(c[:, :1]); dark[..., 0] = 1; off = r.random() * 7; v = np.r_[y[0] - .01, y, y[-1] + .01]
        g.grid(P, np.stack([P[..., 0] + off, np.broadcast_to(v, P.shape[:2]) + off], -1), float(r.random())); cuts.append(np.concatenate([dark, c, dark], 1))
    m, N = 721, 61; a = np.linspace(0, 2 * np.pi, m); cutn = np.sort((np.arange(N) + r.uniform(-.35, .35, N)) * 2 * np.pi / N % (2 * np.pi)); k = np.searchsorted(cutn, a) % N; lo, hi = cutn[k - 1], cutn[k]; t = ((a - lo) % (2 * np.pi)) / np.maximum((hi - lo) % (2 * np.pi), 1e-3); own = r.uniform(-.5, .5, N)[k]; flat = ((hi - lo) % (2 * np.pi)) ** 2 * R0 / 8; dent = flat * (4 * (t - .5) ** 2 - 1) - .0016 * (own + .5); own[-1], dent[-1] = own[0], dent[0]; h = np.linspace(0, 1, 8); q = R0 - .0022 * (2 * h - 1) ** 4 - .001; P = np.stack([(q[:, None] + dent) * np.cos(a), (q[:, None] + dent) * np.sin(a), np.repeat((z0 + h * (z1 - z0 - .005))[:, None], m, 1)], -1)
    g.grid(P, np.stack(np.broadcast_arrays(a[None] * R0, h[:, None] * .03), -1), .3, close=True); cuts.append(np.stack(np.broadcast_arrays(0. * h[:, None] * a[None], np.clip(np.abs(2 * t - 1) ** 10 * .8 + h[:, None] ** 6 * .7, 0, 1), own[None] * 1.), -1)); kit.lathe("", [(0, z0), (R0 - .004, z0)], None, None, 0, bag=g); return told(g.done(name, mat), cuts)


def turned(name, line, mat, M, seed=0, **how):
    """A post: (radius, height) from the bottom to the top, cut all round."""
    import kit
    z = np.array([q[1] for q in line], float); R = np.array([q[0] for q in line], float); L, G = z[-1] - z[0], 2 * np.pi * R.max(); rows, cols = int(L / .009) + 1, int(G / .0040) + 1; D, C = grain(L, G, rows, cols, seed, **how); h = np.linspace(z[0], z[-1], rows); a = np.linspace(0, 2 * np.pi, cols); rr = np.interp(h, z, R)[:, None]
    P = np.stack([rr * np.cos(a), rr * np.sin(a), np.repeat(h[:, None], cols, 1)], -1); g = kit.Bag(); g.grid(onto(P, D), np.stack(np.broadcast_arrays(h[:, None], a[None] * R.max()), -1), .5, close=True); return told(g.done(name, mat, M), [C])
