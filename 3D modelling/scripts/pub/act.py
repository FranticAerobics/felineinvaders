# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Scrappy at work: one round through the ground floor, as an animator would move a puppet, twelve pictures a second. He takes a burger from the grill, drives to a table, lifts the empty plate away with a third hand, sets the burger down, brings the plate back to the sink and fetches the next one. The end fits the beginning.

round_() tells it once; frame(i) gives every part of him and every plate a place. clip.py photographs it, walk.py hands it to the browser.

He stands on one wheel, so nothing starts or stops at once: he leans before he goes, leans back to brake, and sways a little when he stands. His head turns first, then the wheel, then the rest. Places are in the house as it has settled.
"""
import math
import numpy as np
from mathutils import Matrix, Vector
import scrappy, settle
from kit import T, rot
from plan import TABLES

FPS, FINE = 12, 96                                                          # twelve pictures a second; in between it is reckoned finer
BIG = .85                                                                   # his plate, against the one on the slide
soft = lambda u: u * u * u * (u * (6 * u - 15) + 10)
quick = lambda u: 1 - (1 - u) ** 3
V = Vector
front = lambda h: V((math.sin(math.radians(h)), -math.cos(math.radians(h)), 0))
towards = lambda dx, dy: math.degrees(math.atan2(dx, -dy))
near = lambda a, b: a + (b - a + 180) % 360 - 180                           # the same direction as b, the short way round from a


def settled(M): at = np.array(M.translation); return Matrix.Translation(at + settle.field(at)) @ settle.floor_turn(at) @ Matrix.Translation(-at) @ M
def ground(x, y): return float(settle.field(np.array((x, y, 0.)))[2]) + scrappy.LOW - .007 * soft(min(1, max(0, (x - 4.9) / 1.3))) * soft(min(1, max(0, (4.7 - y) / 1.2)))      # his tyre stands on the floor, and the boards by the window have sunk a little


# ---- places ----

def raw(q): return RAW[tuple(q[2].translation)]                               # the same before the house settled: build.py settles everything at once


RAW = {}


def spot(M): S = settled(M); RAW[tuple(S.translation)] = M; return S
def at_table(t, angle, far=.625, plate=.155): a = math.radians(angle); d = V((math.cos(a), math.sin(a), 0)); c = V((*t[:2], 0)); return c + d * far, towards(-d.x, -d.y), spot(T(*(c + d * plate)[:2], .7506) @ rot(angle + 90))


GRILL = (V((9.34, 8.86, 0)), 0., spot(T(9.34, 8.325, .9335)))             # where he stands, which way he looks, where the plate is
SINK = (V((9.965, 9.30, 0)), 90., spot(T(10.56, 9.30, .9025) @ rot(90)))
ONE, TWO = at_table(TABLES[2], 128), at_table(TABLES[1], 41)
OUT = [(8.4, 9.28), (7.38, 9.16), (6.31, 8.06), (6.31, 6.43), (5.55, 6.53), (4.40, 6.56)]      # from the grill through the swing door, along behind the bar, round its end
TO_ONE, TO_TWO = [*OUT, (4.52, 5.1), (5.60, 4.00)], [*OUT]


# ---- the arms: a place for the wrist, which way the elbow points, fingers, palm, shape of the hand ----

SIDE = [q for q, _ in scrappy.ARMS]                                         # left below, right below, right above, left above


DOOR = (6.31, 7.75)                                                         # he slows down for the doorway: it is hardly wider than he is


def unit(*q): return V(q).normalized()
def hang(i): s = SIDE[i]; return V((s * .270, .035, .603)), unit(s * .12, 1, -.1), unit(-s * .06, -.12, -1), unit(-s, .1, 0), "hang"
def behind(i): s = SIDE[i]; return V((s * .100, .262, .985 if i == 3 else .875)), unit(s * .25, .7, -.7), unit(-s, .05, -.08), unit(0, 1, .1), "hold"      # as a waiter does: what has nothing to do waits behind his back
def proud(i): s = SIDE[i]; return V((s * .470, -.200, 1.355)), unit(s * .6, .2, -1), unit(s * .38, -.18, .90), unit(-s * .25, -1, .10), "open"      # there you are!
def ready(i): s = SIDE[i]; return V((s * .205, -.235, .950)), unit(s * .30, .35, -1), unit(-s * .18, -1, .06), unit(-s * .9, .1, .25), "hang"
def grip(i, P, how="under", R=.2 * BIG):
    """Holds a plate by its rim. under: the fingers below it, the thumb on top, as he carries it. press: between two flat hands, which is how one sets it down. scoop: one hand from the side, the fingers under the rim. tray: one hand below the middle. rim: a hand that stays on the edge of what stands on the table."""
    s = SIDE[i]; wide = min(1, max(0, (-P.y - .40) / .07)); to = unit(s * (.12 + .93 * wide), .32 + .13 * wide, -1 + 1.25 * wide)      # over a worktop his elbows stick out, in a doorway they do not
    if how == "press": return P + V((s * (R + .0165), .082, .053)), to, unit(-s * .05, -1, -.02), unit(-s, 0, .05), "flat"
    if how == "scoop": u = unit(s, .30, 0); f = (-u + V((0, 0, -.02))).normalized(); return P + u * (R * .97 + .140) + V((0, 0, .025)), unit(s * .6, .6, .5), f, V((0, 0, 1)), "flat"
    if how == "tray": u = unit(s, .30, 0); return P + u * .100 + V((0, 0, -.026)), unit(s * .7, .55, -.75), (-u + V((0, 0, .02))).normalized(), V((0, 0, 1)), "flat"      # as a waiter carries it: the palm under it
    if how == "rim": u = unit(s, .42, 0); return P + u * (R + .112) + V((0, 0, .088)), unit(s * .9, .9, .15), (-u * .86 + V((0, 0, -.50))).normalized(), unit(-u.x * .5, -u.y * .5, -.86), "hold"      # two fingers on the edge: this is for you
    u = unit(s, .55, 0); t = V((-u.y, u.x, 0)) * s; f = (-u + V((0, 0, .05))).normalized(); p = (t * .70 + V((0, 0, .66)) - u * .10).normalized(); return P + u * R * .973 + V((0, 0, .0144 * BIG)) - f * .096 - p * .014, to, f, p, "hold"
def away(g, *d): return (g[0] + V(d), *g[1:4], "open")


def mix(a, b, u):
    if a is b or u >= 1: return b
    w = lambda p, q: ((p * (1 - u) + q * u).normalized() if (p * (1 - u) + q * u).length > .05 else q); return a[0].lerp(b[0], u), w(a[1], b[1]), w(a[2], b[2]), w(a[3], b[3]), a[4] if u < .5 else b[4]


class Keys:
    """What something does over the time: from here to there, and then it stays. A value may itself be something that moves."""
    def __init__(s, v, mix=lambda a, b, u: a + (b - a) * u): s.k, s.mix = [(-1e9, 0., v, soft)], mix
    def to(s, t, dur, v, ease=soft): s.k.append((t, max(dur, 1e-6), v, ease)); return t + dur
    def at(s, t, n=None):
        n = len(s.k) if n is None else n; i = next(j for j in range(n - 1, -1, -1) if s.k[j][0] <= t); t0, d, v, ease = s.k[i]; v = v(t) if callable(v) else v
        return v if t >= t0 + d or not i else s.mix(s.at(t, i), v, ease((t - t0) / d))


class Round:
    def __init__(s, place, h):
        s.t, s.p, s.h = 0., V(place), h; s.track = [(0., s.p.x, s.p.y, h, 0.)]; s.arm = [Keys(hang(i) if i > 1 else ready(i), mix) for i in range(4)]; s.carry = Keys(V((0, -.43, .90)), lambda a, b, u: a.lerp(b, u)); s.third = Keys(V((-.45, -.25, 1.05)), lambda a, b, u: a.lerp(b, u)); s.mood = [(0., "glad")]; s.eyes = [(0., None)]; s.bow = Keys(0.); s.bob = Keys(0.); s.reach = Keys(0.); s.plates = []

    # -- where he is
    def _add(s, t, x, y, h, far): s.track.append((t, x, y, h, far))
    def still(s, dur): s.t += dur; _, x, y, h, far = s.track[-1]; s._add(s.t, x, y, h, far); return s
    def turn(s, h, v=150.):
        h = near(s.h, h); d = abs(h - s.h); _, x, y, h0, far = s.track[-1]
        if d < .5: return s
        T_ = max(.45, d / v * 1.5); back = math.copysign(min(6., d * .06), h0 - h) if d > 30 else 0.; w = .2 if back else 0.                          # before a big turn he winds up a little the other way
        for i in range(1, int(w * FINE) + 1): s._add(s.t + i / FINE, x, y, h0 + back * quick(i / (w * FINE)), far)
        s.t += w; n = max(2, int(T_ * FINE)); [s._add(s.t + T_ * i / n, x, y, h0 + back + (h - h0 - back) * soft(i / n), far) for i in range(1, n + 1)]; s.t += T_; s.h = h; return s
    def drive(s, way, end, h, v=1.15, a=.85):
        """Along the way, round its corners, and to a stop: as fast as the bends allow."""
        P = [np.array(s.p[:2]), *[np.array(q, float) for q in way], np.array(end[:2], float)]; L = np.concatenate([np.linspace(p, q, max(2, int(np.linalg.norm(q - p) / .01)), endpoint=False) for p, q in zip(P, P[1:])] + [P[-1:]]); w = 26
        for _ in range(2): pad = np.concatenate([2 * L[:1] - L[w:0:-1], L, 2 * L[-1:] - L[-2:-w - 2:-1]]); c = np.cumsum(np.concatenate([np.zeros((1, 2)), pad]), 0); L = (c[2 * w + 1:] - c[:-2 * w - 1]) / (2 * w + 1)
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]; g = np.linspace(0, d[-1], int(d[-1] / .01)); L = np.stack([np.interp(g, d, L[:, i]) for i in (0, 1)], 1); D = np.gradient(L, axis=0); H = np.unwrap(np.arctan2(D[:, 0], -D[:, 1])); curve = np.abs(np.gradient(H, g)); curve = np.convolve(np.pad(curve, 12, "edge"), np.ones(25) / 25, "valid"); top = np.minimum(v, np.sqrt(.95 / np.maximum(curve, .05))); top = np.minimum(top, 1.9 / np.maximum(curve, .01)); top = np.minimum(top, .50 + 1.1 * np.maximum(0, np.hypot(L[:, 0] - DOOR[0], L[:, 1] - DOOR[1]) - .55)); q = top.copy(); q[0] = q[-1] = .06; ds = g[1]
        for i in range(1, len(q)): q[i] = min(q[i], math.sqrt(q[i - 1] ** 2 + 2 * a * ds))
        for i in range(len(q) - 2, -1, -1): q[i] = min(q[i], math.sqrt(q[i + 1] ** 2 + 2 * a * .85 * ds))
        q = np.convolve(np.pad(q, 15, "edge"), np.ones(31) / 31, "valid"); q = np.maximum(q, .05); H = np.degrees(H); H = H + near(s.h, H[0]) - H[0]; s.turn(H[0]); t = np.r_[0, np.cumsum(ds / ((q[1:] + q[:-1]) / 2))]; n = int(t[-1] * FINE); far = s.track[-1][4]
        for i in range(1, n + 1): u = t[-1] * i / n; r = np.interp(u, t, g); s._add(s.t + u, *(np.interp(r, g, L[:, j]) for j in (0, 1)), float(np.interp(r, g, H)), far + r)
        s.t += t[-1]; s.p, s.h = V((*L[-1], 0)), float(H[-1]); return s.turn(h)

    def past(s, y, out, since):
        """When he comes through the swing door, and is y metres from the street: out into the pub, or back."""
        return next(t for t, _, y_, *_ in s.track if t > since and (y_ < y if out else y_ > y))

    # -- what he has on his mind
    def feel(s, mood, t=None): s.mood.append((s.t if t is None else t, mood)); return s
    def look(s, at, t=None): s.eyes.append((s.t if t is None else t, at)); return s
    def here(s, M): return (T(s.p.x, s.p.y, ground(s.p.x, s.p.y)) @ rot(s.h)).inverted() @ (M.translation if isinstance(M, Matrix) else M)      # a place in the house, as seen from where he stands

    # -- what he does with his hands
    def take(s, spot, plate):
        """Both lower hands go round the plate that stands there, and lift it to where he carries it."""
        P = s.here(spot); t = s.t; s.look(spot.translation, t); s.bow.to(t, .4, 9.); s.reach.to(t, .5, 5.); s.carry.to(t, 0, P)
        for i in (0, 1): s.arm[i].to(t, .55, away(grip(i, P, "press"), SIDE[i] * .07, .03, .05)); s.arm[i].to(t + .58 + .05 * i, .26, lambda q, i=i: grip(i, s.carry.at(q), "press")); s.arm[i].to(t + 1.25, .5, lambda q, i=i: grip(i, s.carry.at(q)))
        t += 1.0; s.carry.to(t, .32, P + V((0, .03, .085))); s.carry.to(t + .32, .55, HIGH); s.reach.to(t + .1, .6, 0.); s.bow.to(t + .2, .5, 0.); s.plates.append((t, plate, "carry")); s.t = t + .6; return s
    def put(s, spot, plate):
        """Down it goes, the hands open, and come back."""
        P = s.here(spot); t = s.t; s.look(spot.translation, t); s.bow.to(t, .5, 10.); s.reach.to(t, .7, 5.); s.carry.to(t, .66, P + V((0, .02, .095))); s.carry.to(t + .62, .34, P); [s.arm[i].to(t + .22, .42, lambda q, i=i: grip(i, s.carry.at(q), "press")) for i in (0, 1)]; t += 1.04; s.plates.append((t, plate, spot))
        for i in (0, 1): s.arm[i].to(t, .26, away(grip(i, P, "press"), SIDE[i] * .07, .05, .06)); s.arm[i].to(t + .28 + .05 * i, .55, ready(i))
        s.reach.to(t + .1, .5, 0.); s.bow.to(t + .3, .4, 0.); s.t = t + .5; return s
    def swap(s, spot, full, empty):
        """At a table: the third hand takes the empty plate away, the burger goes down in its place, and the plate goes from hand to hand."""
        P = s.here(spot); t = s.t; i = 2; s.look(spot.translation, t); s.bow.to(t, .4, 9.); hold = lambda q: grip(i, s.third.at(q), "scoop"); s.third.to(t, 0, P); s.carry.to(t, .7, V((.125, -.385, 1.01)))
        s.arm[i].to(t - .40, .50, hang(i)); s.arm[i].to(t + .12, .62, away(grip(i, P, "scoop"), -.08, .02, .02)); s.arm[i].to(t + .76, .24, hold); t += 1.1
        s.plates.append((t, empty, "third")); s.third.to(t, .38, P + V((-.10, .01, .055))); s.third.to(t + .38, .55, V((-.54, -.215, 1.155))); s.arm[i].to(t + .34, .46, lambda q: grip(i, s.third.at(q), "tray")); s.t = t + .50; s.arm[3].to(s.t + .70, .40, hang(3)); s.put(spot, full); t = s.t; s.arm[3].to(t - .42, .45, proud(3)); s.arm[3].to(t + 1.60, .45, hang(3)); s.arm[3].to(t + 2.00, .50, behind(3)); s.arm[0].to(t - .46, .42, grip(0, P, "rim")); s.arm[1].to(t - .40, .55, behind(1))
        s.look(None, t); s.feel("loves", t); s.bob.to(t, .18, .022, quick); s.bob.to(t + .18, .22, 0.); t += 1.20; s.carry.to(t, 0, OVER); s.third.to(t, .7, OVER); s.arm[i].to(t, .45, hold); [s.arm[j].to(t + .30, .5, lambda q, j=j: grip(j, s.carry.at(q))) for j in (0, 1)]; t += .88; s.plates.append((t, empty, "carry")); s.arm[i].to(t, .22, away(grip(i, OVER, "scoop"), -.09, .02, .01)); s.arm[i].to(t + .22, .5, hang(i)); s.arm[i].to(t + .68, .5, behind(i)); s.feel("glad", t); s.t = t + .25; return s


CARRY, HIGH, OVER = V((0, -.400, .890)), V((0, -.385, .990)), V((0, -.350, 1.125))      # on the way, over a worktop, over the flag of a burger


def round_():
    """One round: two burgers, two empty plates. a and b are the plates; what is on them is told by eaten()."""
    s = Round(GRILL[0], GRILL[1]); back = lambda way: way[::-1]; s.still(.35)
    for n, (to, way) in enumerate(((ONE, TO_ONE), (TWO, TO_TWO))):
        full, empty = f"burger {n}", f"empty {n}"; s.feel("glad").take(GRILL[2], full); s.look(None); s.feel("looks", s.t + .3); s.carry.to(s.t + 1.1, .7, CARRY); t0 = s.t; s.drive(way, to[0], to[1]); [s.arm[i].to(s.past(6.95, True, t0), .7, behind(i)) for i in (2, 3)]; s.still(.12); s.feel("glad"); s.swap(to[2], full, empty); s.look(None); s.feel("looks", s.t + .5); s.carry.to(s.t + 1.2, .8, CARRY); t0 = s.t; s.drive([*back(way)][:-1] + [(9.3, 9.32)], SINK[0], SINK[1]); [s.arm[i].to(max(s.past(6.55, False, t0) - .75, s.arm[i].k[-1][0] + .5), .6, hang(i)) for i in (2, 3)]; s.carry.to(s.t - 1.5, .7, HIGH); s.still(.1); s.put(SINK[2], empty); s.look(None); s.feel("glad"); s.drive([], GRILL[0] + V((.06, .02, 0)) * (1 - n), GRILL[1]); s.look(GRILL[2].translation); s.still(.15)
        s.p = V(s.track[-1][1:3] + (0,))
    s.feel("thinks", s.t - .1); s.still(1.1); return s


# ---- from the story to the pictures ----

def spring(x, w, z, x0=None):
    """Follows x like something that hangs on it."""
    y = np.empty(len(x)); p, v, dt = float(x[0] if x0 is None else x0), 0., 1 / FINE
    for i, q in enumerate(x): v += (w * w * (q - p) - 2 * z * w * v) * dt; p += v * dt; y[i] = p
    return y


def smooth(x, n): return np.convolve(np.pad(x, n, "edge"), np.hanning(2 * n + 3)[1:-1] / np.hanning(2 * n + 3).sum(), "valid")


_made = {}


def made():
    """The whole round, reckoned once: for every picture a dict of plain numbers."""
    if _made: return _made
    s = round_(); tr = np.array(s.track); N = int(round(s.t * FPS)); t = np.arange(0, N / FPS + 1e-9, 1 / FINE); x, y, h, far = (np.interp(t, tr[:, 0], tr[:, i]) for i in range(1, 5)); gap = np.hypot(x[-1] - x[0], y[-1] - y[0]); print(f"ACT {s.t:.1f} s, {N} pictures, {far[-1]:.1f} m; the end is {1000 * gap:.0f} mm from the beginning", flush=True)
    if gap > 0: u = np.clip((t - (t[-1] - 2.)) / 1.9, 0, 1); u = u * u * (3 - 2 * u); x, y = x + (x[0] - x[-1]) * u, y + (y[0] - y[-1]) * u
    speed = smooth(np.gradient(far, t), 8); push = smooth(np.gradient(speed, t), 10); spin = smooth(np.gradient(np.radians(h), t), 8); stand = np.clip(1 - np.abs(speed) / .25, 0, 1); ahead = lambda q, sec: np.concatenate([q[int(sec * FINE):], np.full(int(sec * FINE), q[-1])])
    lean = spring(np.degrees(np.arctan(1.5 * ahead(push, .06) / 9.81)), 9.5, .42) + stand * .55 * np.sin(2 * np.pi * np.arange(len(t)) / len(t) * max(1, round(t[-1] / 3.1))); side = spring(np.degrees(np.arctan(1.25 * speed * spin / 9.81)), 9., .5) + stand * .40 * np.sin(2 * np.pi * np.arange(len(t)) / len(t) * max(1, round(t[-1] / 2.3)) + 1.)
    lean += np.array([s.reach.at(q) for q in t]); bow = np.array([s.bow.at(q) for q in t]); bob = np.array([s.bob.at(q) for q in t]); swing = spring(push, 7.5, .22) * .045; sway = spring(-speed * spin, 7.5, .25) * .04
    steer = spring(np.clip(np.degrees(np.arctan2(.42 * ahead(spin, .16), np.maximum(speed, .32))), -38, 38), 11, .8)
    leaf = np.zeros(len(t)); b = y - DOOR[1]; close_ = (np.hypot(x - DOOR[0], b) < 1.32) & ((b > -1.25) | (np.cos(np.radians(h)) < .2)); near_ = np.flatnonzero(close_)      # the swing door goes the way he goes
    for run in np.split(near_, np.flatnonzero(np.diff(near_) > 1) + 1): leaf[run] = -90. * np.sign(b[run[0]])
    leaf = spring(leaf, 6.5, .55); way = np.stack([x, y], 1); yaw = np.zeros(len(t)); nod = np.zeros(len(t)); free = np.zeros(len(t)); k = 0      # his eyes go first, then his head, never far, and his body right behind it: a head that is turned round on a body that is not looks as if he rolled backwards
    for i, q in enumerate(t):
        while k + 1 < len(s.eyes) and s.eyes[k + 1][0] <= q: k += 1
        to = s.eyes[k][1]; free[i] = to is None
        if to is None: j = min(len(t) - 1, i + int(.55 * FINE)); yaw[i] = h[j] - h[i]; nod[i] = 2.                     # where he is about to turn
        else: d = V((to.x - x[i], to.y - y[i], 0)); yaw[i] = near(0, towards(d.x, d.y) - h[i]); nod[i] = math.degrees(math.atan2(1.42 - to.z, max(.25, d.length))) * .55
    eye = np.clip(yaw, -75, 75); yaw = spring(np.clip(eye * .45, -24, 24) * free + np.clip(eye, -52, 52) * (1 - free), 9., .8); nod = spring(np.clip(nod, -10, 27), 9., .7) + bow * .35
    _made.update(s=s, n=N, t=t, x=x, y=y, h=h, far=far, lean=lean, side=side, steer=steer, yaw=yaw, eye=eye, nod=nod, swing=swing, sway=sway, bob=bob, speed=speed, door=leaf); return _made


BLINK = [.9 + 3.4 * i + 1.1 * math.sin(i * 2.4) for i in range(60)]


def frame(i):
    """Picture i: (where he stands, parts, cables, mood, where his eyes look, plates)."""
    m = made(); s = m["s"]; i %= m["n"]; q = i / FPS; j = int(round(q * FINE)); g = lambda n: float(m[n][j]); x, y, h = g("x"), g("y"), g("h"); M = T(x, y, ground(x, y)) @ rot(h); L = T(0, 0, g("bob")) @ rot(g("lean"), "X") @ rot(g("side"), "Y"); I = L.inverted(); R = I.to_3x3(); r = np.random.default_rng(i); boil = lambda a: V(r.normal(0, a, 3))      # somebody's fingers were here between two pictures
    arms = []
    for n, a in enumerate(s.arm):
        w, to, f, p, shape = a.at(q); loose = shape == "hang"
        if loose: w = w + V((g("sway"), g("swing") * (1 if n > 1 else .35), 0))
        arms.append((I @ (w + boil(.0005)), R @ to, R @ f, R @ p, shape))
    mood = next(v for t, v in reversed(s.mood) if t <= q); eye = (max(-1, min(1, (g("eye") - g("yaw")) / 28 + g("yaw") / 110)), max(-1, min(1, -g("nod") / 26)))
    if mood in ("looks", "glad") and any(0 <= q - b < 2 / FPS for b in BLINK): mood = "blinks"
    spec, cables = scrappy.solve(arms, (g("yaw") - g("side") * .3 + r.normal(0, .12), g("nod") - g("lean") * .55, -g("side") * .5), mood, math.degrees(g("far") / .188), g("steer")); A = M @ L
    return dict(door=g("door"), stand=M, body=A, parts=[(n, A @ Q) for n, Q in spec], cables=[(A @ U, A @ F) for U, F in cables], mood=mood, eye=eye, plates=plates(q, M))


WHOLE, LEFT, MEAL = "double on a plate", ("double on a plate", "double on a plate, bitten", "double on a plate, half", "double on a plate, last bite", "empty plate"), 38.
eaten = lambda age: LEFT[int(max(0, min(4, age / MEAL * 4.)))]                # nobody is seen eating; it just gets less


def plates(q, M):
    """Every plate of the round: what is left on it, and where it is. What he serves in this round is the empty plate of the next one."""
    s, total = _made["s"], _made["n"] / FPS; out = []; held = lambda P: M @ T(*P); when = {}; [when.setdefault(name, []).append(t) for t, name, _ in s.plates]; (t0, t1), (u0, u1) = when["burger 0"], when["burger 1"]
    for n, (spot, took, put, other) in enumerate(((ONE[2], t0, t1, u1), (TWO[2], u0, u1, t1))):
        a, b, c = when[f"empty {n}"]; fresh = other + 1.5                     # the next one is ready while he is away at the other table
        if q < took if n == 0 else fresh <= q < took: out.append((WHOLE, GRILL[2]))
        if n == 0 and q >= fresh: out.append((WHOLE, GRILL[2]))
        if took <= q < put: out.append((WHOLE, held(s.carry.at(q))))
        if q >= put: out.append((eaten(q - put), spot))
        if q < a: out.append((eaten(q + total - put), spot))
        elif q < b: out.append(("empty plate", held(s.third.at(q))))
        elif q < c: out.append(("empty plate", held(s.carry.at(q))))
        if (c <= q < other if n == 0 else q >= c or q < other): out.append(("empty plate", SINK[2]))      # and somebody washes up
    return out


# ---- for the browser ----

KINDS = list(LEFT)                                                          # what can be on a plate
HANDS = ("hang", "open", "hold", "flat", "fist")
MOODS = ("glad", "looks", "asks", "loves", "thinks", "blinks")


def track():
    """The round as whole numbers, a row for every picture: where he stands and looks, which way each joint turns against the one before it, his hands, his mood, and up to six plates. pub/walk/scrappy.js reads it back."""
    made(); rows = []; quat = lambda M: [round(v * 32000) for v in (lambda q: (q.x, q.y, q.z, q.w) if q.w >= 0 else (-q.x, -q.y, -q.z, -q.w))(M.to_quaternion())]; mm = lambda v: round(v * 2000)
    for i in range(_made["n"]):
        f = frame(i); B = f["body"]; P = dict.fromkeys(()); parts = f["parts"]; row = [*map(mm, B.translation), *quat(B)]; row += quat(B.inverted() @ parts[1][1]); I = (B @ rot(0)).inverted(); row.append(round((_made["far"][i * FINE // FPS] / .188 % (2 * math.pi)) * 5000)); row += quat(I @ parts[3][1]); shapes = []
        for n in range(4): U, F, H = (parts[4 + 3 * n + j][1] for j in range(3)); row += quat(I @ U) + quat(U.inverted() @ F) + quat(F.inverted() @ H); shapes.append(HANDS.index(parts[6 + 3 * n][0].split(", ")[1].split(" ")[0]))
        row += shapes + [MOODS.index(f["mood"]), round(f["eye"][0] * 1000), round(f["eye"][1] * 1000), round(f["door"] * 100)]; here = f["plates"][:6]
        for n in range(6): row += [KINDS.index(here[n][0]), *map(mm, here[n][1].translation), *quat(here[n][1])] if n < len(here) else [-1] + [0] * 7
        rows.append(row)
    return np.array(rows, np.int16), dict(fps=FPS, big=BIG, pictures=len(rows), wide=len(rows[0]), kinds=KINDS, hands=HANDS, moods=MOODS, shoulder=scrappy.SHOULDER, side=.243, length=scrappy.LEN, neck=list(scrappy.NECK), low=scrappy.LOW, arms=[list(q) for q in scrappy.ARMS])
