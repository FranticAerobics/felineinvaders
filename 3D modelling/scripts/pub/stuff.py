# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""What the pub is made of. Nothing here is a photograph: every material is worked out from where a spot is, in metres, so a brick is as big as a brick on every wall.

Metal comes from ../props/materials.py: the next thing made of brass is made of the same brass. Call a material by its name, it is made once: oak(), brick(), plaster((r, g, b)) ...
"""
import functools, os, sys
import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../props"))
import materials as old
from materials import lin

FINE = [True]                           # worn edges and dirt in corners cost light rays; False leaves them out
once = functools.lru_cache(maxsize=None)
PICTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../models/pub/pictures")


class Mix(old.Mix):
    def __init__(self, name):
        super().__init__(name); self.uv = self.node("ShaderNodeUVMap", uv_map="m").outputs[0]; self.rnd = self.add(self.node("ShaderNodeAttribute", attribute_name="rnd").outputs["Fac"], self.mul(self.each, .73)); self.pos = self.node("ShaderNodeNewGeometry").outputs["Position"]

    def noise(self, scale, detail=3., stretch=(1, 1, 1), turn=0., own=True, where=None, rough=.5):
        v = self.node("ShaderNodeMapping", {"Vector": where or self.uv, "Scale": stretch}).outputs[0]; return self.node("ShaderNodeTexNoise", {"Vector": v, "W": self.mul(self.rnd, 53.) if own else 0., "Scale": scale, "Detail": detail, "Distortion": turn, "Roughness": rough}, noise_dimensions="4D").outputs[0]

    def done(self, colour, rough, high=None, far=0., thumb=1., lean=None, soft=0., **more):
        """Everything here was pressed or cut by hand once: soft dents under whatever else the surface does."""
        self.give(self.b.inputs["Base Color"], colour); self.give(self.b.inputs["Roughness"], rough); at = None
        if soft and FINE[0]: at = self.node("ShaderNodeBevel", {"Radius": soft}, samples=6).outputs[0]                      # no edge here was ever sharp
        if lean and FINE[0]: each, by = lean; at = self.node("ShaderNodeNormalMap", {"Color": self.node("ShaderNodeCombineColor", {0: self.add(.5, self.mul(self.add(self.maths("FRACT", self.mul(each, 7.31)), -.5), by)), 1: self.add(.5, self.mul(self.add(self.maths("FRACT", self.mul(each, 23.7)), -.5), by)), 2: 1.}).outputs[0]}, uv_map="m").outputs[0]      # every brick and tile looks its own way
        if thumb and FINE[0]: h = self.add(self.noise(15, 1), self.mul(self.noise(48, 2), .32)); at = self.node("ShaderNodeBump", {"Height": h, "Distance": .0042 * thumb, "Strength": 1., **({"Normal": at} if at else {})}).outputs[0]
        if high is not None: at = self.node("ShaderNodeBump", {"Height": high, "Distance": far, "Strength": 1., **({"Normal": at} if at else {})}).outputs[0]
        if at: self.give(self.b.inputs["Normal"], at)
        [self.give(self.b.inputs[n], v) for n, v in more.items()]; return self.m

    def edge(self, r): return super().edge(r) if FINE[0] else 0.
    def corner(self, r): return super().corner(r) if FINE[0] else 0.
    def give(self, hole, v):
        if isinstance(v, tuple) and len(v) == 4 and hole.type == "VECTOR": v = v[:3]
        super().give(hole, v)

    def shade(self, c, k):
        """A colour made lighter or darker by a number round 1."""
        n = self.node("ShaderNodeVectorMath", {0: c}, operation="SCALE"); self.give(n.inputs["Scale"], k); return n.outputs[0]


# ---- wood ----

@once
def wood(light=(112, 66, 36), dark=(48, 25, 14), shine=.35, wear=.5, name="wood", fine=1., scratched=0., dirty=.6, rings=0., boards=0., rubbed=None, deep=1.):
    """Each board one warm colour with the grain cut into it by hand, as on the crates of the deck: the light finds the lines, the paint does not draw them.
    boards: one surface laid of boards this wide. rubbed: where hands, trousers and boots have worn it pale and smooth, ("disc", r, r) or ("rim", r, r) in the thing itself, ("path", x0, x1, y0, y1) in the house."""
    x = Mix(name); seam = 0.; new = lambda n: tuple(min(255, int(q * n + 14)) for q in light)
    if boards: across = x.maths("DIVIDE", x.node("ShaderNodeSeparateXYZ", {0: x.uv}).outputs[1], boards); x.rnd = x.add(x.rnd, x.mul(x.maths("FLOOR", across), .1373)); seam = x.ramp(x.maths("ABSOLUTE", x.maths("SUBTRACT", x.maths("FRACT", across), .5)), .5 - .0016 / boards, .5 - .0004 / boards)
    streak = x.noise(1, 4, (.9 * fine, 20 * fine, 1), .7); pore = x.noise(1, 2, (9, 420, 1)); blotch = x.noise(2.2, 3); line = lambda n, q, w: x.ramp(x.maths("ABSOLUTE", x.maths("SUBTRACT", x.maths("FRACT", x.mul(n, q)), .5)), w, .0); lift = x.ramp(x.noise(1, 2, (1.1, 6, 1)), .36, .52)
    big, small = x.mul(line(x.noise(1, 2, (.62 * fine, 10 * fine, 1), 1.), 6., .15), x.add(.25, x.mul(lift, .75))), x.mul(line(x.noise(1, 2, (1.3 * fine, 26 * fine, 1), .5), 5., .15), lift); cut = x.maths("MINIMUM", 1., x.add(x.mul(big, .9), x.mul(small, .5)))
    tone = x.add(x.ramp(streak, .40, .68, 0, .26), x.ramp(pore, .58, .70, 0, .12)); each = x.maths("FRACT", x.mul(x.rnd, 7.3)); other = x.maths("FRACT", x.mul(x.rnd, 3.1))
    c = x.shade(x.mix(tone, lin(*light), lin(*dark)), x.add(.74, x.mul(each, .46), x.mul(blotch, .12))); c = x.mix(x.mul(other, .22), c, lin(*(int(q * f) for q, f in zip(light, (.98, .72, .58)))))
    c = x.mix(x.mul(cut, .54), c, lin(*(int(q * .72) for q in dark))); r = x.add(.66 - .28 * shine, x.ramp(streak, .3, .7, -.03, .06), x.ramp(blotch, .3, .7, -.06, .10), x.mul(cut, .10))
    h = x.add(x.mul(cut, -1.), x.ramp(pore, .60, .70, 0, -.12), x.mul(blotch, .25), x.mul(tone, -.2))
    if scratched: s = x.noise(1, 2, (3, 160, 1), 1.2, False, x.pos); s2 = x.noise(60, 2, (1, 6, 1), .4, False, x.pos); worn = x.mul(x.ramp(x.noise(.7, 2, own=False, where=x.pos), .42, .62), scratched); c = x.mix(x.mul(worn, .40), c, lin(*new(1.25))); r = x.add(r, x.mul(worn, .10), x.mul(x.ramp(s2, .62, .68), .08)); h = x.add(h, x.mul(x.ramp(s, .64, .70), -.25))
    if rubbed:
        X, Y, Z = x.node("ShaderNodeSeparateXYZ", {0: x.pos if rubbed[0] == "path" else x.at}).outputs; soft = x.noise(3.1, 3, own=False, where=x.pos)
        if rubbed[0] == "path": x0, x1, y0, y1 = rubbed[1:]; m = x.mul(x.ramp(X, x0, x0 + 1.2), x.ramp(X, x1, x1 - 1.2), x.ramp(Y, y0, y0 + .8), x.ramp(Y, y1 + .3, y1), x.ramp(Z, 1., .5), x.ramp(Z, -.5, -.2))
        else: q = x.maths("SQRT", x.add(x.mul(X, X), x.mul(Y, Y))); m = x.ramp(q, *((rubbed[1], rubbed[2]) if rubbed[0] == "rim" else (rubbed[2], rubbed[1])))
        m = x.mul(m, x.ramp(soft, .24, .56, .35, 1.)); c = x.mix(x.mul(m, .40), c, x.shade(lin(*new(1.42)), x.add(.86, x.mul(each, .24)))); r = x.add(r, x.mul(m, -.10)); h = x.mul(h, x.add(1., x.mul(m, -.55)))
    if dirty and FINE[0]: c = x.mix(x.mul(x.corner(.03), dirty), c, lin(16, 10, 7))
    rub = x.mul(x.edge(.007), x.ramp(blotch, .30, .52, .35, 1.), min(1., wear)) if wear else 0.; c = x.mix(x.mul(rub, .8), c, lin(*new(1.55))); r = x.add(r, x.mul(rub, .04))
    worn_ = x.noise(1.6, 4, own=False, where=x.pos, turn=.4); r = x.add(r, x.ramp(worn_, .35, .66, -.07, .14)); c = x.mix(x.mul(x.ramp(worn_, .52, .74), .20 if dirty else 0.), c, lin(*(int(q * .5 + 8) for q in dark))); dent = x.ramp(x.noise(21, 2, own=False, where=x.pos), .68, .74); h = x.add(h, x.mul(dent, -.7)); c = x.mix(x.mul(dent, .20), c, lin(*(int(q * .5) for q in dark)))
    if boards: c = x.mix(x.mul(seam, .75), c, lin(*(int(q * .35) for q in dark))); h = x.add(h, x.mul(seam, -1.2))
    if rings:
        for sc, off_ in ((5.2, 0.), (7.1, 3.7)): vo = x.node("ShaderNodeTexVoronoi", {"Vector": x.node("ShaderNodeVectorMath", {0: x.node("ShaderNodeVectorMath", {0: x.pos, 1: (1, 1, 0)}, operation="MULTIPLY").outputs[0], 1: (off_, off_, 0)}, operation="ADD").outputs[0], "Scale": sc}); ring_ = x.mul(x.ramp(x.maths("ABSOLUTE", x.add(vo.outputs["Distance"], -.036 * sc)), .0022 * sc, .0008 * sc), x.ramp(x.node("ShaderNodeSeparateColor", {0: vo.outputs["Color"]}).outputs[0], .55, .60), x.ramp(x.noise(16, 2, own=False, where=x.pos), .36, .58), rings); c = x.mix(ring_, c, lin(*(int(q * .35) for q in dark))); r = x.add(r, x.mul(ring_, .18))      # a glass stood here
    return x.done(c, r, h, .0040 * deep, soft=.007, **{"Specular IOR Level": .45, "Coat Weight": .26 * shine, "Coat Roughness": .34})

oak = lambda: wood((98, 60, 38), (42, 24, 15), .34, .8, "oak, dark", 1., .25, .9, .8)                     # panels, bar, beams inside
beam = lambda: wood((80, 54, 38), (28, 18, 12), .05, .8, "beam", .7, 0., .8)              # adzed, dry, old
elm = lambda: wood((102, 74, 53), (46, 30, 21), .10, .7, "elm boards", 1.1, .8, 1., rubbed=("path", 3.6, 11.4, 1.6, 5.4))             # the floor people have walked on
seat = lambda: wood((124, 72, 38), (58, 30, 16), .50, .8, "chairs", 1.4, rubbed=("disc", .06, .20))                  # polished by trousers
walnut = lambda: wood((82, 44, 27), (30, 15, 10), .85, .3, "walnut", 1.2)                  # the piano
pine = lambda: wood((206, 160, 104), (150, 98, 54), .15, .5, "pine", .9)
painted = lambda: wood((196, 188, 172), (168, 158, 140), .20, .7, "painted boards", .7, .5)
crate = lambda: wood((170, 128, 84), (98, 66, 40), 0., .6, "crate", .7)
butcher = lambda: wood((184, 134, 86), (118, 76, 44), .06, .8, "butcher block", 1.3, 1.1, 1., .5)


# ---- walls ----

@once
def brick(kind="london", size=(.225, .075), worn=.5):
    """Brick by brick, each with a colour and a lean of its own. The mortar is smeared, washed out and patched; soot sits on top, damp and salt come up from below, and in the cellar some of the old whitewash is still there."""
    x = Mix(f"brick, {kind}"); C = dict(london=((158, 124, 82), (116, 86, 58), (84, 64, 50), (140, 132, 120)), red=((150, 78, 54), (118, 56, 42), (80, 44, 36), (142, 130, 116)), cellar=((132, 86, 64), (104, 70, 54), (80, 60, 50), (124, 114, 100)), white=((206, 200, 186), (186, 178, 162), (150, 140, 124), (176, 170, 156)), fire=((186, 140, 96), (132, 80, 54), (44, 32, 28), (92, 80, 70)))[kind]; swing = lambda sc, by, at: x.node("ShaderNodeVectorMath", {0: at, 1: x.node("ShaderNodeVectorMath", {0: x.node("ShaderNodeVectorMath", {0: x.node("ShaderNodeTexNoise", {"Vector": x.uv, "Scale": sc, "Detail": 3.}).outputs[1], 1: (.5, .5, .5)}, operation="SUBTRACT").outputs[0], 1: by}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]
    bend = swing(34., (.007, .008, 0), swing(4.5, (.050, .034, 0), x.uv)); b = x.node("ShaderNodeTexBrick", {"Vector": bend, "Color1": (0, 0, 0, 1), "Color2": (1, 1, 1, 1), "Mortar": (.5, .5, .5, 1), "Scale": 1., "Mortar Size": .0085, "Mortar Smooth": .55, "Brick Width": size[0], "Row Height": size[1]}); each, gap = x.node("ShaderNodeSeparateColor", {0: b.outputs[0]}).outputs[0], b.outputs[1]
    big, mid, fine, patch = x.noise(.8, 4, own=False), x.noise(14, 5, own=False), x.noise(95, 4, own=False), x.noise(1.7, 5, own=False, turn=.5, rough=.62); smear = x.mul(x.ramp(patch, .55, .66), x.ramp(mid, .38, .60)); gap = x.maths("MAXIMUM", gap, x.mul(smear, .55 if kind != "fire" else 0.))
    c = x.mix(x.ramp(each, .0, .95), lin(*C[0]), lin(*C[1])); c = x.mix(x.ramp(each, .84, .96, 0, .75), c, lin(*C[2])); c = x.shade(c, x.add(.62, x.mul(mid, .55), x.mul(fine, .22))); c = x.mix(gap, c, x.shade(lin(*C[3]), x.add(.52, x.mul(fine, .6), x.mul(mid, .2)))); c = x.mix(x.mul(x.ramp(big, .42, .72), .55), c, lin(34, 26, 22)); up = x.node("ShaderNodeSeparateXYZ", {0: x.pos}).outputs[2]
    if kind == "cellar": low = x.ramp(x.add(up, x.mul(patch, 1.3), x.mul(mid, .2)), -1.7, -2.6); c = x.mix(x.mul(low, .55), c, lin(46, 44, 38)); c = x.mix(x.mul(x.ramp(x.maths("ABSOLUTE", x.add(up, x.mul(patch, 1.3), x.mul(mid, .5), 1.55)), .34, .0), x.ramp(fine, .40, .62), .55), c, lin(196, 190, 176)); wash = x.mul(x.ramp(x.add(x.noise(.55, 5, own=False, rough=.66), x.mul(mid, .28)), .66, .74), x.ramp(fine, .30, .52)); c = x.mix(x.mul(wash, .72), c, lin(184, 174, 154)); gap = x.maths("MAXIMUM", gap, x.mul(wash, .25))
    if kind in ("london", "red"): c = x.mix(x.mul(x.ramp(x.noise(1, 4, (7, .55, 1), .3, False), .52, .72), .55), c, lin(30, 25, 22))                      # a century of coal smoke, washed down in streaks
    c = x.mix(x.mul(x.corner(.20), .7), c, lin(18, 13, 11)) if FINE[0] else c
    if kind == "fire": c = x.mix(x.mul(x.ramp(x.add(up, x.mul(big, .9), x.mul(mid, .25)), .55, 1.7), .93), c, lin(17, 14, 13)); c = x.mix(x.mul(x.ramp(mid, .45, .7), .5), c, lin(40, 32, 28))
    gone = x.mul(x.ramp(x.maths("FRACT", x.mul(each, 5.7)), .80, .84), x.ramp(mid, .34, .56)); c = x.mix(x.mul(gone, .35), c, lin(*(int(q * .55) for q in C[0])))                    # faces that frost has blown off
    return x.done(c, x.add(.84, x.ramp(mid, .3, .7, -.08, .08)), x.add(x.mul(gap, -.9), x.mul(mid, .75), x.mul(fine, .30), x.mul(each, .45), x.mul(gone, -.9)), .0095, 1.2, (each, .16), **{"Specular IOR Level": .22})


@once
def plaster(colour=(222, 206, 172), age=.5, name="plaster", rough=.86):
    """Limewash over old plaster, laid by hand and mended by others: hollows, trowel marks, patches of another year, hairline cracks, a stain where the rain once came in, scuffs where people pass, smoke under the ceiling."""
    age = max(age, .55); x = Mix(f"{name} {colour}"); big, mid, fine = x.noise(.6, 4, own=False, where=x.pos), x.noise(5, 5, own=False, where=x.pos, turn=.6), x.noise(70, 3, own=False, where=x.pos); hollow = x.noise(1.5, 2, own=False, where=x.pos); shake = x.node("ShaderNodeVectorMath", {0: x.pos, 1: x.node("ShaderNodeTexNoise", {"Vector": x.pos, "Scale": 3., "Detail": 4.}).outputs[1]}, operation="ADD").outputs[0]
    v = x.node("ShaderNodeTexVoronoi", {"Vector": shake, "Scale": 1.1}, feature="DISTANCE_TO_EDGE").outputs[0]; crack = x.mul(x.ramp(v, .007, .0), x.ramp(big, .52, .64), age * .7); cell = x.node("ShaderNodeTexVoronoi", {"Vector": shake, "Scale": .85}); mend = x.ramp(x.node("ShaderNodeSeparateColor", {0: cell.outputs["Color"]}).outputs[0], .70, .71)
    c = x.shade(lin(*colour), x.add(.78, x.mul(mid, .28), x.mul(big, .18))); c = x.mix(x.mul(mend, .30), c, lin(*(min(255, int(q * f)) for q, f in zip(colour, (1.06, 1.04, .98))))); c = x.mix(x.mul(x.ramp(big, .40, .75), .45 * age), c, lin(*(int(q * f) for q, f in zip(colour, (.72, .60, .44))))); c = x.mix(crack, c, lin(60, 46, 36)); drip = x.noise(1, 4, (6, 6, .5), .4, False, x.pos)
    c = x.mix(x.mul(x.ramp(drip, .56, .74), x.ramp(big, .46, .60), .50 * age), c, lin(*(int(q * f) for q, f in zip(colour, (.62, .50, .34))))); rim = x.maths("ABSOLUTE", x.add(x.noise(.42, 3, own=False, where=x.pos), -.655)); c = x.mix(x.mul(x.ramp(rim, .010, .0), .38 * age), c, lin(*(int(q * f) for q, f in zip(colour, (.58, .44, .28))))); scuff = x.mul(x.ramp(x.noise(1, 3, (3, 3, 26), .8, False, x.pos), .63, .70), x.ramp(hollow, .45, .6)); c = x.mix(x.mul(scuff, .22 * age), c, lin(70, 60, 50))
    if FINE[0]: c = x.mix(x.mul(x.corner(.22), .75 * age), c, lin(*(int(q * f) for q, f in zip(colour, (.36, .27, .18)))))
    return x.done(c, x.add(rough, x.ramp(mid, .3, .7, -.05, .05)), x.add(x.mul(mid, 1.2), x.mul(fine, .16), x.mul(crack, -.8), x.mul(big, 1.6), x.mul(hollow, 7.), x.mul(mend, .28)), .0042, .6, **{"Specular IOR Level": .3})


@once
def paint(colour=(28, 34, 32), gloss=.5, name="paint", chipped=.5):
    """Many coats of paint on wood, with brush marks, knocked off where people pass."""
    x = Mix(f"{name} {colour}"); brush, mid = x.noise(1, 3, (2, 70, 1), .3), x.noise(8, 4); big = x.noise(1.3, 3, own=False); off = x.mul(x.ramp(x.add(x.mul(x.edge(.005), .9), x.mul(mid, .5), x.mul(x.noise(42, 2), .18), x.mul(big, .12)), .74, .79), chipped) if FINE[0] and chipped else 0.; c = x.shade(lin(*colour), x.add(.72, x.mul(mid, .36), x.mul(big, .24))); c = x.mix(x.mul(x.ramp(x.noise(1, 4, (.8, 9, 1), .5, False), .54, .72), .35), c, lin(*(int(q * .5 + 14) for q in colour)))
    if FINE[0]: c = x.mix(x.mul(x.corner(.045), .7), c, lin(*(int(q * .35) for q in colour))); c = x.mix(off, c, lin(150, 112, 76))
    return x.done(c, x.add(.66 - .36 * gloss, x.ramp(mid, .3, .7, -.06, .10), x.ramp(big, .35, .65, -.05, .10), x.mul(off, .2)), x.add(x.mul(brush, .35), x.mul(mid, .5), x.mul(off, -.6)), .0012, **{"Coat Weight": .3 * gloss, "Coat Roughness": .15})


@once
def glazed(colour=(148, 44, 18), size=(.15, .075), name="glazed tile", offset=.5, grout=(70, 60, 52)):
    """Tiles with a thick, uneven glaze: the front of a London pub, or a kitchen wall."""
    x = Mix(f"{name} {colour} {size}"); b = x.node("ShaderNodeTexBrick", {"Vector": x.uv, "Color1": (0, 0, 0, 1), "Color2": (1, 1, 1, 1), "Mortar": (.5, .5, .5, 1), "Scale": 1., "Mortar Size": .0018, "Mortar Smooth": .5, "Brick Width": size[0], "Row Height": size[1]}, offset=offset)
    each, gap = x.node("ShaderNodeSeparateColor", {0: b.outputs[0]}).outputs[0], b.outputs[1]; mid, big = x.noise(11, 3, own=False), x.noise(1.2, 3, own=False); c = x.shade(lin(*colour), x.add(.70, x.mul(each, .36), x.mul(mid, .30))); c = x.mix(x.ramp(x.maths("FRACT", x.mul(each, 9.7)), .86, .88, 0, .5), c, lin(*(int(q * f) for q, f in zip(colour, (.90, .80, .62))))); craze = x.mul(x.ramp(x.node("ShaderNodeTexVoronoi", {"Vector": x.uv, "Scale": 95.}, feature="DISTANCE_TO_EDGE").outputs[0], .035, .0), x.ramp(x.maths("FRACT", x.mul(each, 4.3)), .66, .72), .45); c = x.mix(craze, c, lin(*(int(q * .45) for q in colour))); c = x.mix(x.mul(x.ramp(x.noise(1, 4, (5, .7, 1), .4, False), .54, .74), .30), c, lin(*(int(q * f) for q, f in zip(colour, (.62, .50, .34))))); c = x.mix(gap, c, x.shade(lin(*grout), x.add(.5, x.mul(mid, 1.)))); c = x.mix(x.mul(x.corner(.10), .6), c, lin(20, 14, 11)) if FINE[0] else c
    return x.done(c, x.add(.12, x.mul(gap, .7), x.ramp(big, .35, .7, 0, .22), x.ramp(mid, .5, .7, 0, .12)), x.add(x.mul(gap, -1.), x.mul(mid, .30), x.mul(each, .30)), .0019, .5, (each, .10), **{"Coat Weight": .6, "Coat Roughness": .04})


@once
def stone(colour=(126, 116, 102), wet=.25, name="stone", big_=1.):
    """York stone, slate, granite: layered, pitted, polished where feet go."""
    x = Mix(f"{name} {colour}"); big, mid, fine = x.noise(1.4 * big_, 4), x.noise(9, 6), x.noise(120, 3); walk = x.ramp(x.noise(.55, 2, own=False, where=x.pos), .40, .62); c = x.shade(lin(*colour), x.add(.58, x.mul(x.maths("FRACT", x.mul(x.rnd, 9.1)), .34), x.mul(mid, .50), x.mul(big, .24))); c = x.mix(x.ramp(x.maths("FRACT", x.mul(x.rnd, 3.7)), .3, 1., 0, .42), c, lin(*(int(q * f) for q, f in zip(colour, (1.08, .92, .72))))); spill = x.ramp(x.noise(1.9, 5, own=False, where=x.pos, turn=.8), .57, .66); c = x.mix(x.mul(spill, .42), c, lin(*(int(q * .42) for q in colour))); c = x.mix(x.mul(x.ramp(x.noise(24, 2, own=False, where=x.pos), .68, .73), .6), c, lin(38, 32, 28)); dust = x.ramp(x.noise(3.1, 5, own=False, where=x.pos, rough=.7), .50, .70); c = x.mix(x.mul(dust, .20), c, lin(158, 142, 118)); c = x.mix(x.mul(x.corner(.02), .8), c, lin(26, 21, 17)) if FINE[0] else c
    return x.done(c, x.add(.80, x.mul(walk, -.42 * wet), x.ramp(mid, .3, .7, -.10, .12), x.mul(dust, .10)), x.add(x.mul(mid, 1.2), x.mul(fine, .16), x.mul(big, 1.4)), .0050, .8, soft=.022 if name == "setts" else 0., **{"Specular IOR Level": .4})

quarry = lambda c=(134, 58, 38): stone(c, .9, "quarry tile", 2.)


@once
def earth():
    x = Mix("earth"); big, mid = x.noise(.9, 5, (1, 1, 3.2), .8, False, x.pos), x.noise(9, 6, own=False, where=x.pos); c = x.mix(x.ramp(big, .35, .65), lin(92, 66, 44), lin(54, 38, 28)); return x.done(x.shade(c, x.add(.6, x.mul(mid, .8))), .95, x.add(big, x.mul(mid, .7)), .04)


# ---- metal, glass, light ----

brass = once(lambda size=.5, wear=.55, dirt=.45: old.brass(size, wear=wear, dirt=dirt, hand=.35))
copper = once(lambda size=.5, wear=.5, dirt=.45: old.copper(size, wear=wear, dirt=dirt, hand=.5))
steel = once(lambda size=.5, wear=.4, dirt=.25: old.steel(size, wear=wear, dirt=dirt, hand=.25))
iron = once(lambda size=.5, wear=.35, dirt=.6: old.iron(size, wear=wear, dirt=dirt, hand=.6))

@once
def metal(colour, rough=.3, name="metal", hammered=0.):
    x = Mix(f"{name} {colour}"); m = x.cloud(9., 4); return x.done(x.shade(lin(*colour), x.add(.75, x.mul(m, .5))), x.add(rough, x.ramp(m, .3, .7, -.06, .12)), x.add(m, x.mul(x.cloud(60., 1), hammered)), .0015, Metallic=1.)

pewter = lambda: metal((168, 166, 160), .30, "pewter", .8)
gilt = lambda: metal((236, 176, 74), .24, "gilding", .4)
chrome = lambda: metal((214, 216, 220), .10, "chrome")
black = lambda: metal((44, 42, 42), .46, "blackened iron", .5)


@once
def enamel(colour, shine=.8, name="enamel", chipped=.35):
    m = old.paint(.8, colour, (70, 60, 54), wear=chipped, dirt=.35, hand=.3, name=f"{name} {colour}"); b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Coat Weight"].default_value = shine; b.inputs["Coat Roughness"].default_value = .08; return m


@once
def glass(tint=(236, 240, 238), rough=.02, name="glass"):
    """Thick glass: bottles, lamps, tumblers."""
    x = Mix(f"{name} {tint} {rough}"); return x.done(lin(*tint), rough, **{"Transmission Weight": 1., "IOR": 1.5})


@once
def thin_glass():
    """Blown so thin that it bends nothing: one sees straight through, and a soft bright line runs along the rim."""
    m = pane((250, 243, 232), 0., "thin glass").copy(); m.name = "thin glass"; b = next(q for q in m.node_tree.nodes if q.type == "BUMP"); b.inputs["Strength"].default_value = .10; g = next(q for q in m.node_tree.nodes if q.type == "BSDF_GLOSSY"); g.inputs["Roughness"].default_value = .06; return m


@once
def pane(tint=(228, 236, 232), dull=0., name="pane"):
    """A window pane: light goes straight through, and it still mirrors the room."""
    m = bpy.data.materials.new(f"{name} {tint} {dull}"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links.new; N.remove(N["Principled BSDF"]); t, g, x = N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeBsdfGlossy"), N.new("ShaderNodeMixShader"); f = N.new("ShaderNodeFresnel"); ge, mr = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeMapRange"); mr.inputs[3].default_value = 1.5; mr.inputs[4].default_value = 1 / 1.5; L(ge.outputs["Backfacing"], mr.inputs[0]); L(mr.outputs[0], f.inputs[0])      # a pane has no inside
    t.inputs[0].default_value = lin(*tint); g.inputs["Roughness"].default_value = .03; n, b = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeBump"); n.inputs["Scale"].default_value = 5.; b.inputs["Distance"].default_value = .004; b.inputs["Strength"].default_value = .5; c = N.new("ShaderNodeTexCoord"); L(c.outputs["Object"], n.inputs[0]); L(n.outputs[0], b.inputs["Height"]); L(b.outputs[0], g.inputs["Normal"]); src = t
    if dull: d = N.new("ShaderNodeBsdfTranslucent"); d.inputs[0].default_value = lin(*tint); y = N.new("ShaderNodeMixShader"); y.inputs[0].default_value = dull; L(t.outputs[0], y.inputs[1]); L(d.outputs[0], y.inputs[2]); src = y
    L(f.outputs[0], x.inputs[0]); L(src.outputs[0], x.inputs[1]); L(g.outputs[0], x.inputs[2]); L(x.outputs[0], N["Material Output"].inputs[0]); return m


@once
def glow(colour=(255, 178, 104), power=8., name="glow"):
    m = bpy.data.materials.new(f"{name} {colour} {power}"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0, 0, 0, 1); b.inputs["Emission Color"].default_value = lin(*colour); b.inputs["Emission Strength"].default_value = power; return m


@once
def mirror(age=.5, bar=False):
    """Old glass, gone brown. Behind the bottles it only hints at the room: black where the silver has come off, most of all along the edges."""
    x = Mix(f"old mirror {age} {bar}"); m = x.noise(4, 5, own=False); fine = x.noise(46, 3, own=False)
    if not bar: spot = x.mul(x.ramp(x.add(m, x.mul(fine, .4)), .78, .92), age); return x.done(x.mix(spot, lin(206, 208, 200), lin(50, 42, 34)), x.add(.03, x.mul(spot, .5)), thumb=0., Metallic=1.)
    m, fine = x.noise(5, 5, own=False, where=x.pos), x.noise(70, 3, own=False, where=x.pos); u, v, _ = x.node("ShaderNodeSeparateXYZ", {0: x.uv}).outputs; near = lambda q, a, b: x.maths("MAXIMUM", x.ramp(q, a + .16, a), x.ramp(q, b - .16, b)); rim = x.maths("MAXIMUM", near(u, *bar[0]), near(v, *bar[1])); spot = x.ramp(x.add(x.mul(m, .55), x.mul(fine, .35), x.mul(rim, .34)), .70, .80)
    c = x.mix(x.ramp(m, .3, .7, 0., .35), lin(104, 86, 70), lin(72, 56, 42)); return x.done(x.mix(spot, c, lin(24, 17, 13)), x.add(.17, x.mul(m, .12), x.mul(spot, .4)), thumb=0., Metallic=.95, **{"Specular IOR Level": .3})


@once
def ember():
    x = Mix("embers"); m = x.noise(16, 5, own=False, where=x.pos); h = x.ramp(m, .46, .66); x.give(x.b.inputs["Emission Color"], x.mix(h, lin(200, 30, 4), lin(255, 150, 40))); x.give(x.b.inputs["Emission Strength"], x.mul(h, 14.)); return x.done(lin(20, 16, 15), .95, m, .01)


@once
def flame():
    """A tongue of fire: bright at the root, nothing at the tip."""
    m = bpy.data.materials.new("flame"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links.new; N.remove(N["Principled BSDF"]); e, t, a = N.new("ShaderNodeEmission"), N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeMixShader"); u, s = N.new("ShaderNodeUVMap"), N.new("ShaderNodeSeparateXYZ"); u.uv_map = "m"; r = N.new("ShaderNodeValToRGB"); L(u.outputs[0], s.inputs[0]); L(s.outputs[1], r.inputs[0]); k = r.color_ramp.elements; k[0].color = (1, .62, .18, 1); k[1].color = (.9, .10, .01, 1); k.new(.45).color = (1, .30, .04, 1)
    L(r.outputs[0], e.inputs[0]); e.inputs[1].default_value = 5.; w = N.new("ShaderNodeLayerWeight"); w.inputs[0].default_value = .35; q = N.new("ShaderNodeMath"); q.operation = "MULTIPLY_ADD"; L(s.outputs[1], q.inputs[0]); q.inputs[1].default_value = .75; L(w.outputs[1], q.inputs[2]); q.use_clamp = True; L(q.outputs[0], a.inputs[0]); L(e.outputs[0], a.inputs[1]); L(t.outputs[0], a.inputs[2]); L(a.outputs[0], N["Material Output"].inputs[0]); return m


# ---- soft things ----

@once
def leather(colour=(92, 26, 20), name="leather"): return old.leather(1.2, colour, wear=.6, dirt=.6, name=f"{name} {colour}")

@once
def cloth(colour=(120, 40, 34), weave=900., sheen=.4, name="cloth", second=None, stripe=None):
    """Woven: threads across threads, darker in the folds. second and stripe: a tartan of two colours, so wide."""
    x = Mix(f"{name} {colour} {second}"); s = x.node("ShaderNodeSeparateXYZ", {0: x.uv}); a, b = (x.maths("SINE", x.mul(s.outputs[k], weave * 2)) for k in (0, 1)); th = x.add(x.mul(a, .25), x.mul(b, .25), .5); mid = x.noise(6, 4); c = x.shade(lin(*colour), x.add(.72, x.mul(th, .28), x.mul(mid, .28)))
    if second:
        f = [x.ramp(x.maths("ABSOLUTE", x.maths("SUBTRACT", x.maths("FRACT", x.mul(s.outputs[k], 1 / stripe)), .5)), .20, .205) for k in (0, 1)]; g = [x.ramp(x.maths("ABSOLUTE", x.maths("SUBTRACT", x.maths("FRACT", x.add(x.mul(s.outputs[k], 1 / stripe), .5)), .5)), .035, .030) for k in (0, 1)]; c = x.mix(x.mul(x.add(*f), .5), c, x.shade(lin(*second), x.add(.7, x.mul(th, .4)))); c = x.mix(x.mul(x.maths("MINIMUM", 1., x.add(*g)), .7), c, lin(226, 204, 160))
    return x.done(c, .9, x.add(x.mul(th, .5), x.mul(mid, 1.4)), .0016, **{"Sheen Weight": sheen, "Sheen Roughness": .4, "Specular IOR Level": .2})


@once
def wool(colour=(196, 178, 148), name="wool"):
    x = Mix(f"{name} {colour}"); a, b = x.cloud(60., 6), x.cloud(300., 3); return x.done(x.shade(lin(*colour), x.add(.6, x.mul(a, .75))), .95, x.add(a, x.mul(b, .4)), .012, **{"Sheen Weight": .7, "Sheen Roughness": .5, "Specular IOR Level": .1})


@once
def leaf(colour=(62, 98, 44)): x = Mix(f"leaf {colour}"); m = x.noise(30, 3); return x.done(x.shade(lin(*colour), x.add(.6, x.mul(x.maths("FRACT", x.mul(x.rnd, 5.1)), .7), x.mul(m, .3))), .5, m, .001, **{"Subsurface Weight": .15, "Subsurface Scale": .003})

@once
def plain(colour, rough=.6, name="plain", metal_=0.):
    x = Mix(f"{name} {colour} {rough}"); m = x.cloud(14., 4); return x.done(x.shade(lin(*colour), x.add(.85, x.mul(m, .3))), x.add(rough, x.ramp(m, .3, .7, -.04, .06)), m, .0008, Metallic=metal_)

rubber = once(lambda: old.rubber(.3)); china = lambda c=(236, 230, 216): plain(c, .16, "china"); plastic = lambda c=(30, 30, 32): plain(c, .42, "plastic"); paper = lambda c=(228, 214, 180): plain(c, .9, "paper"); slate = lambda: plain((38, 42, 42), .72, "slate")


@once
def shown(file, glowing=0., rough=.7, dirty=0.):
    """A picture from models/pub/pictures. glowing: a screen."""
    m = bpy.data.materials.new(f"picture {file} {glowing}"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links.new; b = N["Principled BSDF"]; i, u = N.new("ShaderNodeTexImage"), N.new("ShaderNodeUVMap"); u.uv_map = "m"; L(u.outputs[0], i.inputs[0]); i.image = bpy.data.images.load(os.path.join(PICTURES, file), check_existing=True); i.extension = "EXTEND"; b.inputs["Roughness"].default_value = rough
    if glowing: b.inputs["Base Color"].default_value = (.004, .004, .005, 1); b.inputs["Roughness"].default_value = .12; L(i.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = glowing
    else: L(i.outputs[0], b.inputs["Base Color"])
    return m


@once
def hologram(colour=(255, 132, 60), power=3.):
    """Light that hangs in the air: brightest where the shape turns away, in fine lines."""
    m = bpy.data.materials.new(f"hologram {colour}"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links.new; N.remove(N["Principled BSDF"]); e, t, a = N.new("ShaderNodeEmission"), N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeAddShader"); w = N.new("ShaderNodeLayerWeight"); w.inputs[0].default_value = .22; g = N.new("ShaderNodeNewGeometry"); s = N.new("ShaderNodeSeparateXYZ"); L(g.outputs["Position"], s.inputs[0]); q = [N.new("ShaderNodeMath") for _ in range(4)]
    q[0].operation = "MULTIPLY"; q[0].inputs[1].default_value = 900.; L(s.outputs[2], q[0].inputs[0]); q[1].operation = "SINE"; L(q[0].outputs[0], q[1].inputs[0]); q[2].operation = "MULTIPLY_ADD"; q[2].inputs[1].default_value = .35; q[2].inputs[2].default_value = .65; L(q[1].outputs[0], q[2].inputs[0]); q[3].operation = "MULTIPLY"; L(q[2].outputs[0], q[3].inputs[0]); r = N.new("ShaderNodeMapRange"); L(w.outputs[1], r.inputs[0]); r.inputs[1].default_value = .1; r.inputs[3].default_value = .03 * power; r.inputs[4].default_value = power; L(r.outputs[0], q[3].inputs[1]); L(q[3].outputs[0], e.inputs[1]); e.inputs[0].default_value = lin(*colour); L(e.outputs[0], a.inputs[0]); L(t.outputs[0], a.inputs[1]); L(a.outputs[0], N["Material Output"].inputs[0]); return m
