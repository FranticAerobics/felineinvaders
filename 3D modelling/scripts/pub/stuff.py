# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""What the pub is made of. Nothing here is a photograph: every material is worked out from where a spot is, in metres, so a brick is as big as a brick on every wall.

The pub is a film set, and everything on it was made by hand at about a sixth of its size: soft things, pots, plaster and food are modelling clay with the prints of fingers in it, wood is wood with the lines cut by a knife, metal is metal, glass is glass, cloth is cloth with threads that are too thick. So the traces of hands and tools are six times as big as they would be in a real pub.

Metal comes from ../props/materials.py: the next thing made of brass is made of the same brass. Call a material by its name, it is made once: oak(), brick(), plaster((r, g, b)) ...
"""
import functools, os, sys
import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../props"))
import materials as old
from materials import lin

RELIEF = [False]                        # True in the film version: old timber is really cut (carve.py), so its surface draws no cuts
SHEET = [False]                         # True in the light version: the same cuts, pressed from one carved sheet of six metres
FINE = [True]                           # worn edges and dirt in corners cost light rays; False leaves them out
once = functools.lru_cache(maxsize=None)
PICTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../models/pub/pictures")


class Mix(old.Mix):
    def __init__(self, name):
        super().__init__(name); self.uv = self.node("ShaderNodeUVMap", uv_map="m").outputs[0]; self.rnd = self.add(self.node("ShaderNodeAttribute", attribute_name="rnd").outputs["Fac"], self.mul(self.each, .73)); self.pos = self.node("ShaderNodeNewGeometry").outputs["Position"]

    def carried(self):
        """For what is picked up, rolls about or was made on a bench: its stains, chips and prints stay on it wherever it goes. Everything else takes them from its place in the house."""
        self.pos = self.node("ShaderNodeVectorMath", {0: self.at, 1: self.node("ShaderNodeCombineXYZ", {0: self.mul(self.each, 7.3), 1: self.mul(self.each, 3.1), 2: self.mul(self.each, 5.7)}).outputs[0]}, operation="ADD").outputs[0]; return self

    def noise(self, scale, detail=3., stretch=(1, 1, 1), turn=0., own=True, where=None, rough=.5):
        v = self.node("ShaderNodeMapping", {"Vector": where or self.uv, "Scale": stretch}).outputs[0]; return self.node("ShaderNodeTexNoise", {"Vector": v, "W": self.mul(self.rnd, 53.) if own else 0., "Scale": scale, "Detail": detail, "Distortion": turn, "Roughness": rough}, noise_dimensions="4D").outputs[0]

    def ways(self, lines):
        """How far it is to the nearest of some lines drawn on the floor of the house, in metres."""
        V = lambda op, out=0, **q: self.node("ShaderNodeVectorMath", {int(i[1:]): v for i, v in q.items()}, operation=op).outputs[out]; p = V("MULTIPLY", _0=self.pos, _1=(1, 1, 0)); far = None
        for l in lines:
            for (ax, ay), (bx, by) in zip(l, l[1:]):
                d = (bx - ax, by - ay, 0); q = V("SUBTRACT", _0=p, _1=(ax, ay, 0)); t = self.maths("MINIMUM", 1., self.maths("MAXIMUM", 0., self.maths("DIVIDE", V("DOT_PRODUCT", 1, _0=q, _1=d), d[0] ** 2 + d[1] ** 2))); n = self.node("ShaderNodeVectorMath", {0: d}, operation="SCALE"); self.give(n.inputs["Scale"], t); e = V("LENGTH", 1, _0=V("SUBTRACT", _0=q, _1=n.outputs[0])); far = e if far is None else self.maths("MINIMUM", far, e)
        return far

    def prints(self, much=.5):
        """Fingerprints: here and there a patch of fine curved ridges, as wide as a thumb on a small model. A height from -1 to 1. skin_: measured along the surface and not in the air, or a dent cuts them into rings."""
        on = getattr(self, "skin_", None) or self.pos
        sway = self.node("ShaderNodeVectorMath", {0: on, 1: self.node("ShaderNodeVectorMath", {0: self.node("ShaderNodeTexNoise", {"Vector": on, "Scale": 17., "Detail": 1.}).outputs[1], 1: (.085, .085, .085)}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]; v = self.node("ShaderNodeTexVoronoi", {"Vector": sway, "Scale": 8.5}); far, own = v.outputs["Distance"], self.node("ShaderNodeSeparateColor", {0: v.outputs["Color"]}).outputs[0]
        return self.mul(self.maths("SINE", self.mul(far, 2 * 3.14159 / 8.5 / .0036 * .55)), self.ramp(own, 1 - much, 1.06 - much), self.ramp(far, .50, .34), self.ramp(far, .10, .20), self.ramp(self.noise(13, 2, own=False, where=on), .44, .58))

    def glasses(self, much=.5):
        """Where a wet glass stood: rings as wide as the foot of a pint, here and there, never quite closed."""
        v = self.node("ShaderNodeTexVoronoi", {"Vector": self.pos, "Scale": 5.6}, voronoi_dimensions="2D"); far, own = v.outputs["Distance"], self.node("ShaderNodeSeparateColor", {0: v.outputs["Color"]}).outputs[0]; off = self.maths("ABSOLUTE", self.add(self.mul(far, 1 / 5.6), -.0305))
        return self.mul(self.ramp(off, .0036, .0016), self.ramp(own, 1 - much, 1.04 - much), self.ramp(self.noise(19, 2, own=False, where=self.pos), .36, .56, .12, 1.))

    def cuts(self, fine=1.):
        """What carve.grain() told the thing: cut, standing out, the tone of its own knife cut. In the light version nothing is really cut; there every piece gets another spot of sheet(). fine: how much smaller the strokes are."""
        if SHEET[0]:
            u, v, _ = self.node("ShaderNodeSeparateXYZ", {0: self.uv}).outputs; at = self.node("ShaderNodeCombineXYZ", {0: self.add(self.mul(u, fine / 6.), self.mul(self.rnd, 3.71)), 1: self.add(self.mul(v, fine / 1.2), self.mul(self.rnd, 5.37))}).outputs[0]; t = self.node("ShaderNodeTexImage", {0: at}); t.image = sheet(); self.relief = self.mul(t.outputs["Alpha"], 1 / fine); c = self.node("ShaderNodeSeparateColor", {0: t.outputs["Color"]}).outputs; return c[0], c[1], self.add(c[2], -.5)
        return self.node("ShaderNodeSeparateXYZ", {0: self.node("ShaderNodeAttribute", attribute_name="cut").outputs["Vector"]}).outputs

    def done(self, colour, rough, high=None, far=0., thumb=1., lean=None, soft=0., prints=0., cut=False, **more):
        """Everything here was pressed or cut by hand once: soft dents under whatever else the surface does."""
        self.give(self.b.inputs["Base Color"], colour); self.give(self.b.inputs["Roughness"], rough); at = None
        if soft and FINE[0]: at = self.node("ShaderNodeBevel", {"Radius": soft}, samples=6).outputs[0]                      # no edge here was ever sharp
        if lean and FINE[0]: each, by = lean; at = self.node("ShaderNodeNormalMap", {"Color": self.node("ShaderNodeCombineColor", {0: self.add(.5, self.mul(self.add(self.maths("FRACT", self.mul(each, 7.31)), -.5), by)), 1: self.add(.5, self.mul(self.add(self.maths("FRACT", self.mul(each, 23.7)), -.5), by)), 2: 1.}).outputs[0]}, uv_map="m").outputs[0]      # every brick and tile looks its own way
        if thumb and FINE[0]: h = self.add(self.noise(15, 1), self.mul(self.noise(48, 2), .32)); at = self.node("ShaderNodeBump", {"Height": h, "Distance": .0056 * thumb, "Strength": 1., **({"Normal": at} if at else {})}).outputs[0]
        if getattr(self, "relief", None): at = self.node("ShaderNodeBump", {"Height": self.relief, "Distance": 1., "Strength": 1., **({"Normal": at} if at else {})}).outputs[0]
        if high is not None: at = self.node("ShaderNodeBump", {"Height": high, "Distance": far, "Strength": 1., **({"Normal": at} if at else {})}).outputs[0]
        if prints and FINE[0]: at = self.node("ShaderNodeBump", {"Height": self.prints(prints), "Distance": .0004, "Strength": 1., **({"Normal": at} if at else {})}).outputs[0]
        if at: self.give(self.b.inputs["Normal"], at)
        if cut: self.m["cut"] = 1                                              # kit.Bag cuts its boxes with a knife
        [self.give(self.b.inputs[n], v) for n, v in more.items()]; return self.m

    def edge(self, r): return super().edge(r) if FINE[0] else 0.
    def add_(self, at, n, by): return self.node("ShaderNodeVectorMath", {0: at, 1: self.node("ShaderNodeCombineXYZ", {0: self.mul(n, by), 1: self.mul(n, by)}).outputs[0]}, operation="ADD").outputs[0]
    def corner(self, r): return super().corner(r) if FINE[0] else 0.
    def give(self, hole, v):
        if isinstance(v, tuple) and len(v) == 4 and hole.type == "VECTOR": v = v[:3]
        super().give(hole, v)

    def shade(self, c, k):
        """A colour made lighter or darker by a number round 1."""
        n = self.node("ShaderNodeVectorMath", {0: c}, operation="SCALE"); self.give(n.inputs["Scale"], k); return n.outputs[0]


@once
def sheet():
    """Six metres by 1.2 of timber cut like the beams of the film version, as a picture: red the cuts, green what stands out, blue the tone of each cut, and how high it is, in metres, where a picture has its alpha. Its ends meet."""
    import carve, numpy as np
    D, C = carve.grain(6.8, 1.2, 2721, 1025, 7, lines=.60, bites=1., cracks=5, knots=5, bite=(.72, .055)); P = np.concatenate([C[:, :-1], D[:, :-1, None]], 2); t = np.linspace(0, 1, 321)[:, None, None]; P[:321] = P[:321] * t + P[2400:] * (1 - t); P = P[:2400].transpose(1, 0, 2).astype(np.float32); P[..., 2] += .5
    im = bpy.data.images.new("carved sheet", 2400, 1024, alpha=True, float_buffer=True, is_data=True); im.alpha_mode = "CHANNEL_PACKED"; im.pixels.foreach_set(P.ravel()); im.update(); im.pack(); return im


# ---- wood ----

@once
def wood(light=(112, 66, 36), dark=(48, 25, 14), shine=.35, wear=.5, name="wood", fine=1., scratched=0., dirty=.6, rings=0., boards=0., rubbed=None, deep=1., hewn=0., vary=.46, cracks=0., carved=False, whittled=0., mended=0.):
    """Each board one warm colour with the grain cut into it by hand, as on the crates of the deck: the light finds the lines, the paint does not draw them.
    boards: one surface laid of boards this wide. rubbed: where hands, trousers and boots have worn it pale and smooth, ("disc", r, r) or ("rim", r, r) in the thing itself, ("path", x0, x1, y0, y1) in the house, ("ways", line, line, ...) along the ways people take through a room, with the dirt of years beside them. mended: how many boards were put in new. vary: how far apart two boards are in tone. cracks: long and deep, as in old timber. hewn: squared with an adze, one flat bite beside the other."""
    x = Mix(name); seam = 0.; new = lambda n: tuple(min(255, int(q * n + 14)) for q in light)
    if boards: across = x.maths("DIVIDE", x.node("ShaderNodeSeparateXYZ", {0: x.uv}).outputs[1], boards); x.rnd = x.add(x.rnd, x.mul(x.maths("FLOOR", across), .1373)); seam = x.ramp(x.maths("ABSOLUTE", x.maths("SUBTRACT", x.maths("FRACT", across), .5)), .5 - .0016 / boards, .5 - .0004 / boards)
    blotch = x.noise(2.2, 3); pore = x.noise(1, 2, (9, 420, 1)); each, other, third = (x.maths("FRACT", x.mul(x.rnd, q)) for q in (7.3, 3.1, 11.9)); line = lambda n, q, w: x.ramp(x.maths("ABSOLUTE", x.maths("SUBTRACT", x.maths("FRACT", x.mul(n, q)), .5)), w, .0); lift = x.ramp(x.noise(1, 2, (1.1, 6, 1)), .44, .56)
    told, high, own = x.cuts(1. if hewn or boards else 2.6 if whittled else 1.7) if RELIEF[0] or SHEET[0] else (None, None, None); hewn_ = hewn and told is None
    c = x.shade(lin(*light), x.add(.98 - vary / 2, x.mul(each, vary), x.mul(blotch, .10))); c = x.mix(x.mul(other, .30 if told is None else .46), c, lin(*(int(q * f) for q, f in zip(light, (.98, .72, .58))))); c = x.mix(x.mul(x.ramp(third, .55, 1.), .34 if told is None else .55), c, lin(*(int(q * f + 10) for q, f in zip(light, (1.02, 1.04, 1.02)))))      # one piece, one colour: what makes it wood is the knife, never the paint
    if mended: new_ = x.ramp(x.maths("FRACT", x.mul(x.rnd, 17.7)), 1 - mended, 1.001 - mended); c = x.mix(new_, c, x.shade(lin(*(min(255, int(q * f + 26)) for q, f in zip(light, (1.35, 1.25, .98)))), x.add(.92, x.mul(blotch, .16))))
    if told is None: cut = x.mul(line(x.noise(1, 2, (.62 * fine, 7 * fine, 1), 1.), 4., .11), lift); c = x.mix(x.mul(cut, .30), c, lin(*dark)); r = x.add(.72 - .26 * shine, x.ramp(blotch, .3, .7, -.05, .08), x.mul(cut, .10)); h = x.add(x.mul(cut, -1.), x.mul(blotch, .25))
    else: fibre = x.noise(1, 3, (2.2, 210, 1), .25); c = x.shade(c, x.add(.95, x.mul(own, .22), x.mul(fibre, .10))); c = x.mix(x.mul(high, .34 if not hewn else .20), c, lin(*new(1.45))); c = x.mix(x.mul(told, .36), c, lin(*dark)); r = x.add(.86 - .20 * shine, x.mul(high, -.05), x.ramp(blotch, .3, .7, -.04, .05), x.mul(told, .08)); h = x.add(x.mul(blotch, .10), x.mul(fibre, .26))      # the cuts are there already (carve.py): a little wax stays in them, and a dry cloth went over what stands out
    if scratched: s = x.noise(1, 2, (3, 160, 1), 1.2, False, x.pos); s2 = x.noise(60, 2, (1, 6, 1), .4, False, x.pos); worn = x.mul(x.ramp(x.noise(.7, 2, own=False, where=x.pos), .42, .62), scratched); c = x.mix(x.mul(worn, .40), c, lin(*new(1.25))); r = x.add(r, x.mul(worn, .10), x.mul(x.ramp(s2, .62, .68), .08)); h = x.add(h, x.mul(x.ramp(s, .64, .70), -.25))
    if rubbed and rubbed[0] == "ways":
        far = x.ways(rubbed[1:]); soft = x.noise(1.9, 2, own=False, where=x.pos); m = x.mul(x.ramp(x.add(far, x.mul(x.add(soft, -.5), .7)), .86, .06), x.ramp(soft, .22, .78, .62, 1.)); old_ = x.ramp(x.add(far, x.mul(x.add(soft, -.5), .7)), .55, 1.5)
        c = x.shade(c, x.add(1., x.mul(old_, -.34))); c = x.mix(x.mul(m, .46), c, x.shade(lin(*(min(255, int(q * f + 8)) for q, f in zip(light, (1.72, 1.64, 1.56)))), x.add(1. - vary * .32, x.mul(each, vary * .64)))); r = x.add(r, x.mul(m, .07), x.mul(old_, -.05)); h = x.mul(h, x.add(1., x.mul(m, -.35)))
    elif rubbed:
        X, Y, Z = x.node("ShaderNodeSeparateXYZ", {0: x.pos if rubbed[0] == "path" else x.at}).outputs; soft = x.noise(3.1, 3, own=False, where=x.pos)
        if rubbed[0] == "path": x0, x1, y0, y1 = rubbed[1:]; m = x.mul(x.ramp(X, x0, x0 + 1.2), x.ramp(X, x1, x1 - 1.2), x.ramp(Y, y0, y0 + .8), x.ramp(Y, y1 + .3, y1), x.ramp(Z, 1., .5), x.ramp(Z, -.5, -.2))
        else: q = x.maths("SQRT", x.add(x.mul(X, X), x.mul(Y, Y))); m = x.ramp(q, *((rubbed[1], rubbed[2]) if rubbed[0] == "rim" else (rubbed[2], rubbed[1]))) if rubbed[0] != "edge" else x.mul(x.ramp(x.node("ShaderNodeSeparateXYZ", {0: x.pos}).outputs[1], rubbed[1] + .05, rubbed[1] - .01), x.ramp(x.node("ShaderNodeSeparateXYZ", {0: x.pos}).outputs[2], rubbed[2] - .05, rubbed[2] - .01))
        m = x.mul(m, x.ramp(soft, .24, .56, .35, 1.)); c = x.mix(x.mul(m, .62 if rubbed[0] in ("path", "edge") else .46), c, x.shade(lin(*new(1.42)), x.add(.98 - vary / 4, x.mul(each, vary / 2)))); r = x.add(r, x.mul(m, -.10)); h = x.mul(h, x.add(1., x.mul(m, -.55)))
    if dirty and FINE[0]: c = x.mix(x.mul(x.corner(.03), dirty), c, lin(16, 10, 7))
    rub = x.mul(x.edge(.007), x.ramp(blotch, .30, .52, .35, 1.), min(1., wear)) if wear else 0.; c = x.mix(x.mul(rub, .8), c, lin(*new(1.55))); r = x.add(r, x.mul(rub, .04))
    worn_ = x.noise(1.6, 4, own=False, where=x.pos, turn=.4); r = x.add(r, x.ramp(worn_, .35, .66, -.07, .12)); c = x.mix(x.mul(x.ramp(worn_, .52, .74), .10 if dirty else 0.), c, lin(*(int(q * .5 + 8) for q in dark))); dent = x.ramp(x.noise(21, 2, own=False, where=x.pos), .68, .74); h = x.add(h, x.mul(dent, -.7)); c = x.mix(x.mul(dent, .06), c, lin(*(int(q * .5) for q in dark)))
    if hewn_:
        bite = x.node("ShaderNodeTexVoronoi", {"Vector": x.node("ShaderNodeMapping", {"Vector": x.add_(x.uv, x.noise(3., 1), .05), "Scale": (4.2, 9.5, 1)}).outputs[0], "Scale": 1.}); tint = x.node("ShaderNodeSeparateColor", {0: bite.outputs["Color"]}).outputs; own = tint[0]; off = x.node("ShaderNodeSeparateXYZ", {0: x.node("ShaderNodeVectorMath", {0: bite.inputs["Vector"].links[0].from_socket, 1: bite.outputs["Position"]}, operation="SUBTRACT").outputs[0]}).outputs; flat = x.add(x.mul(off[0], x.add(tint[0], -.5)), x.mul(off[1], x.add(tint[1], -.5)))      # every bite a flat cut, each leaning its own way
        h = x.add(h, x.mul(flat, 13. * hewn), x.mul(own, 1.1 * hewn))
    if told is not None and not whittled and not hewn and not boards: whittled = .30
    if whittled and FINE[0]:                                 # thin round pieces, taken down with a knife: long narrow facets, each its own tone
        v_ = x.node("ShaderNodeTexVoronoi", {"Vector": x.node("ShaderNodeMapping", {"Vector": x.add_(x.uv, x.noise(4., 1), .02), "Scale": (8.5, 52, 1)}).outputs[0], "Scale": 1.}); each_ = x.node("ShaderNodeSeparateColor", {0: v_.outputs["Color"]}).outputs[0]; c = x.shade(c, x.add(1 - .10 * whittled, x.mul(each_, .20 * whittled))); h = x.add(h, x.mul(v_.outputs["Distance"], 1.5 * whittled)); r = x.add(r, x.mul(each_, .12))
    if cracks and told is None: crack = x.mul(line(x.noise(1, 2, (.42 * fine, 4.4 * fine, 1), .6), 3., .035), x.ramp(x.noise(1, 2, (.8, 3, 1)), .46, .54)); c = x.mix(x.mul(crack, .9), c, lin(*(int(q * .35) for q in dark))); h = x.add(h, x.mul(crack, -3.2 * cracks))
    if boards: c = x.mix(x.mul(seam, .75), c, lin(*(int(q * .35) for q in dark))); h = x.add(h, x.mul(seam, -1.2))
    if rings:
        for sc, off_ in ((5.2, 0.), (7.1, 3.7)): vo = x.node("ShaderNodeTexVoronoi", {"Vector": x.node("ShaderNodeVectorMath", {0: x.node("ShaderNodeVectorMath", {0: x.pos, 1: (1, 1, 0)}, operation="MULTIPLY").outputs[0], 1: (off_, off_, 0)}, operation="ADD").outputs[0], "Scale": sc}); ring_ = x.mul(x.ramp(x.maths("ABSOLUTE", x.add(vo.outputs["Distance"], -.036 * sc)), .0022 * sc, .0008 * sc), x.ramp(x.node("ShaderNodeSeparateColor", {0: vo.outputs["Color"]}).outputs[0], .55, .60), x.ramp(x.noise(16, 2, own=False, where=x.pos), .36, .58), rings); c = x.mix(ring_, c, lin(*(int(q * .35) for q in dark))); r = x.add(r, x.mul(ring_, .18))      # a glass stood here
    return x.done(c, r, h, .0054 * deep, soft=.009, **{"Specular IOR Level": .30 if told is not None else .36, "Coat Weight": (.04 if told is not None else .12) * shine, "Coat Roughness": .34}, cut=told is not None)

# five woods, and no two of them alike
oak = lambda: wood((92, 62, 42), (32, 21, 14), .26, .8, "oak, dark", 1.5, .25, .9, .8, carved=True, vary=.92 if RELIEF[0] or SHEET[0] else .46)                     # panels, bar, doors: dark and brown
beam = lambda: wood((88, 73, 60), (26, 21, 17), 0., .7, "beam", .8, 0., .8, deep=2., hewn=1., cracks=1., vary=.80 if RELIEF[0] or SHEET[0] else .46)              # adzed, dry, old: nearly grey
WAYS = (((5.5, .3), (5.35, 2.7), (4.9, 4.2), (4.6, 5.4)), ((5.35, 2.7), (3.6, 3.7), (1.5, 4.1)), ((5.2, 3.3), (7.4, 3.9), (9.9, 3.6)))      # from the front door to the bar and the back, to the fire, and along the counter
FLAGWAYS = (((5.5, -.3), (5.5, 1.5)), ((4.8, 4.9), (4.5, 6.2), (4.25, 7.7), (4.0, 9.), (4.0, 14.)), ((4.6, 5.7), (2.9, 6.5), (2.3, 7.7)), ((3.4, 5.0), (2.6, 5.5), (1.2, 5.5)))      # over the stone: in by the door, past the bar to the hall, to the back room, to the fire
elm = lambda: wood((84, 60, 42), (36, 25, 17), .14, .7, "elm boards", .9, .8, 1., rubbed=("ways", *WAYS), deep=1.3, vary=.95, carved=True, mended=.06)             # the floor people have walked on
seat = lambda: wood((134, 86, 50), (68, 38, 21), .30, 1., "chairs", 1.3, rubbed=("disc", .06, .20), whittled=1.)                  # polished by trousers
walnut = lambda: wood((82, 44, 27), (30, 15, 10), .85, .3, "walnut", 1.2)                  # the piano
pine = lambda: wood((206, 160, 104), (150, 98, 54), .15, .5, "pine", .9)
painted = lambda: wood((196, 188, 172), (168, 158, 140), .20, .7, "painted boards", .7, .5, carved=True)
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
def claybrick(kind="red", mortar=False, sheet=False):
    """One brick, one lump of clay (masonry.py): its own red or brown, prints of fingers, soot where the fire reaches. mortar: the grey clay between them. sheet: a whole wall of them in one piece, which says itself what is brick and what is mortar."""
    x = Mix(f"clay brick, {kind}{', mortar' if mortar else ', wall' if sheet else ''}"); is_, one, two = x.cuts() if sheet else (None, None, None); C = dict(london=((164, 128, 84), (122, 88, 58), (92, 68, 52), (150, 138, 120)), red=((142, 80, 62), (112, 62, 50), (88, 56, 48), (152, 138, 120)), cellar=((146, 92, 68), (114, 72, 54), (86, 62, 52), (164, 152, 132)), fire=((176, 122, 78), (138, 82, 54), (84, 56, 44), (104, 90, 78)))[kind]; f = lambda q: x.maths("FRACT", x.mul(x.add(one, x.mul(two, 1.7)) if sheet else x.rnd, q)); m, big, fine = x.noise(16, 3, where=x.pos, own=False), x.noise(.9, 4, where=x.pos, own=False), x.noise(70, 3, where=x.pos, own=False); up = x.node("ShaderNodeSeparateXYZ", {0: x.pos}).outputs[2]
    if mortar: c = lin(*C[3])
    else: c = x.mix(x.ramp(f(7.3), .05, .95), lin(*C[0]), lin(*C[1])); c = x.mix(x.ramp(f(3.7), .78, .92, 0, .85), c, lin(*C[2])); c = x.shade(c, x.add(.84, x.mul(f(11.3), .28)))
    if kind == "cellar": c = x.mix(x.mul(x.ramp(f(5.9), .90, .92), x.ramp(m, .30, .46), .62), c, lin(186, 172, 148))      # one brick in ten still has its old whitewash, and has it all over
    if kind == "cellar": c = x.mix(x.mul(x.ramp(big, .44, .66), .42), c, lin(52, 42, 38))                         # two hundred years of candles
    if sheet: c = x.mix(x.ramp(is_, .35, .75), c, x.mix(x.ramp(big, .42, .62), lin(*C[3]), lin(104, 94, 80)) if kind == "cellar" else lin(*C[3]))
    c = x.shade(c, x.add(.84, x.mul(m, .22), x.mul(fine, .10)))
    wet = 0.
    if kind == "cellar":                                                     # the river is not far: wet to the knee, a rim of salt above it, a little green at the floor
        high = x.add(up, x.mul(big, 1.1), x.mul(m, .16)); wet = x.ramp(high, -1.72, -2.16); c = x.mix(x.mul(wet, .68), c, lin(44, 36, 32)); c = x.mix(x.mul(x.ramp(x.maths("ABSOLUTE", x.add(high, 1.74)), .13, .0), x.ramp(fine, .42, .60), .50), c, lin(196, 188, 172)); c = x.mix(x.mul(x.ramp(high, -2.22, -2.62), x.ramp(m, .40, .62), .45), c, lin(62, 74, 44))
    if kind == "fire": c = x.mix(x.mul(x.ramp(x.add(up, x.mul(big, .9), x.mul(m, .2)), .75, 1.9), .90), c, lin(20, 16, 15)); c = x.mix(x.mul(x.ramp(big, .46, .66), .30), c, lin(40, 30, 26))
    elif kind in ("red", "london"): c = x.mix(x.mul(x.ramp(big, .50, .80), .14), c, lin(44, 32, 28))
    c = x.mix(x.mul(x.corner(.014), .55), c, lin(28, 20, 17)) if FINE[0] else c; return x.done(c, x.add(.86, x.mul(wet, -.40)), x.add(x.mul(m, .6), x.mul(fine, .5)), .0022 if kind != "cellar" else .0034, .5, prints=0. if mortar else .45, **{"Specular IOR Level": .22, "Subsurface Weight": .05, "Subsurface Scale": .005})


@once
def plaster(colour=(222, 206, 172), age=.5, name="plaster", rough=.86):
    """Limewash over old plaster, laid by hand and mended by others: hollows, trowel marks, patches of another year, hairline cracks, a stain where the rain once came in, scuffs where people pass, smoke under the ceiling."""
    age = max(age, .55); x = Mix(f"{name} {colour}"); big, mid, fine = x.noise(.6, 4, own=False, where=x.pos), x.noise(5, 5, own=False, where=x.pos, turn=.6), x.noise(70, 3, own=False, where=x.pos); hollow = x.noise(1.5, 2, own=False, where=x.pos); shake = x.node("ShaderNodeVectorMath", {0: x.pos, 1: x.node("ShaderNodeTexNoise", {"Vector": x.pos, "Scale": 3., "Detail": 4.}).outputs[1]}, operation="ADD").outputs[0]
    v = x.node("ShaderNodeTexVoronoi", {"Vector": shake, "Scale": 1.1}, feature="DISTANCE_TO_EDGE").outputs[0]; crack = x.mul(x.ramp(v, .007, .0), x.ramp(big, .52, .64), age * .7); cell = x.node("ShaderNodeTexVoronoi", {"Vector": shake, "Scale": .85}); mend = x.ramp(x.node("ShaderNodeSeparateColor", {0: cell.outputs["Color"]}).outputs[0], .70, .71)
    c = x.shade(lin(*colour), x.add(.78, x.mul(mid, .28), x.mul(big, .18))); c = x.mix(x.mul(mend, .30), c, lin(*(min(255, int(q * f)) for q, f in zip(colour, (1.06, 1.04, .98))))); c = x.mix(x.mul(x.ramp(big, .40, .75), .45 * age), c, lin(*(int(q * f) for q, f in zip(colour, (.72, .60, .44))))); c = x.mix(crack, c, lin(60, 46, 36)); drip = x.noise(1, 4, (6, 6, .5), .4, False, x.pos)
    c = x.mix(x.mul(x.ramp(drip, .56, .74), x.ramp(big, .46, .60), .50 * age), c, lin(*(int(q * f) for q, f in zip(colour, (.62, .50, .34))))); rim = x.maths("ABSOLUTE", x.add(x.noise(.42, 3, own=False, where=x.pos), -.655)); c = x.mix(x.mul(x.ramp(rim, .010, .0), .38 * age), c, lin(*(int(q * f) for q, f in zip(colour, (.58, .44, .28))))); scuff = x.mul(x.ramp(x.noise(1, 3, (3, 3, 26), .8, False, x.pos), .63, .70), x.ramp(hollow, .45, .6)); c = x.mix(x.mul(scuff, .22 * age), c, lin(70, 60, 50))
    if FINE[0]: c = x.mix(x.mul(x.corner(.22), .75 * age), c, lin(*(int(q * f) for q, f in zip(colour, (.36, .27, .18)))))
    return x.done(c, x.add(rough, x.ramp(mid, .3, .7, -.05, .05)), x.add(x.mul(mid, 1.2), x.mul(fine, .16), x.mul(crack, -.8), x.mul(big, 1.6), x.mul(hollow, 7.), x.mul(mend, .28)), .0050, 1.3, prints=.26, **{"Specular IOR Level": .3})


@once
def emulsion(colour=(238, 236, 230), name="emulsion wall", hand=1.):
    """A wall somebody has just painted, over old plaster: one even colour, the nap of the roller, and the hollows and thumbs of the wall under it."""
    x = Mix(f"{name} {colour}"); big, mid, nap, hollow = x.noise(.6, 4, own=False, where=x.pos), x.noise(5, 5, own=False, where=x.pos, turn=.6), x.noise(120, 2, own=False, where=x.pos), x.noise(1.5, 2, own=False, where=x.pos); roll = x.noise(1, 2, (5, 5, .35), .3, False, x.pos)
    c = x.shade(lin(*colour), x.add(.90, x.mul(mid, .09), x.mul(big, .07), x.ramp(roll, .35, .65, 0, .035)))
    if FINE[0]: c = x.mix(x.mul(x.corner(.20), .34), c, lin(*(int(q * .52) for q in colour)))
    return x.done(c, x.add(.68, x.ramp(mid, .3, .7, -.05, .05), x.ramp(roll, .35, .65, 0, .05)), x.add(x.mul(mid, 1.1 * hand), x.mul(nap, .22), x.mul(x.ramp(x.maths("SINE", x.add(x.mul(x.noise(1.1, 2, own=False, where=x.pos, turn=.8), 46.), x.mul(mid, 3.))), .2, .95), .30 * (hand > 1)), x.mul(big, 1.4 * hand), x.mul(hollow, 6. * hand)), .0050, 1.3, prints=.30, **{"Specular IOR Level": .35})


@once
def paint(colour=(28, 34, 32), gloss=.5, name="paint", chipped=.5):
    """Many coats of paint on wood, with brush marks, knocked off where people pass."""
    x = Mix(f"{name} {colour}"); brush, mid = x.noise(1, 3, (2, 70, 1), .3), x.noise(8, 4); big = x.noise(1.3, 3, own=False)
    z_ = x.node("ShaderNodeSeparateXYZ", {0: x.pos}).outputs[2]; at = x.add(x.mul(x.edge(.014), .15 * chipped), x.mul(x.noise(31, 4, own=False, where=x.pos, rough=.62), .8), x.mul(x.noise(4.6, 2, own=False, where=x.pos), .25), -.05 * (1 - chipped), *([x.mul(x.ramp(z_, .22, .02), .060), x.mul(x.ramp(z_, 1.13, 1.20), .035)] if name == "panelling" else [x.mul(x.ramp(z_, .62, .05), .075), .012] if name == "pub front" else [])) if FINE[0] and chipped else None; off, rim = (x.ramp(at, .636, .646), x.ramp(at, .606, .636)) if at else (0., 0.)      # where boots and hands go it comes off first, in chips, never as a line
    c = x.shade(lin(*colour), x.add(.72, x.mul(mid, .36), x.mul(big, .24))); c = x.mix(x.mul(x.ramp(x.noise(1, 4, (.8, 9, 1), .5, False), .54, .72), .14), c, lin(*(int(q * .5 + 14) for q in colour)))
    if FINE[0]: c = x.mix(x.mul(x.corner(.045), .7), c, lin(*(int(q * .35) for q in colour))); c = x.mix(x.mul(rim, .42), c, lin(*(int(q * .45) for q in colour))); c = x.mix(off, c, x.shade(lin(158, 116, 78), x.add(.72, x.mul(mid, .5))))
    if RELIEF[0] or SHEET[0] and any(q in name for q in ("panelling", "door", "woodwork", "front", "sill", "skirting")): told, out_, own = x.cuts(1.7); c = x.shade(c, x.add(1., x.mul(own, .26))); c = x.mix(x.mul(out_, .30), c, lin(*(min(255, int(q * 1.45 + 22)) for q in colour))); c = x.mix(x.mul(told, .36), c, lin(*(int(q * .38) for q in colour)))
    if name == "pub front":                                                  # it has stood in the street since 1887: what the rain splashed up, and what runs down from above
        mud, run = x.mul(x.ramp(x.add(z_, x.mul(mid, -.35)), .46, -.12), .62), x.mul(x.ramp(x.noise(1, 3, (26, 26, .9), .5, False, x.pos), .56, .72), .30); c = x.mix(mud, c, lin(112, 98, 78)); c = x.mix(run, c, lin(92, 90, 80)); gloss = .5 * gloss
    return x.done(c, x.add(.66 - .36 * gloss, x.ramp(mid, .3, .7, -.06, .10), x.ramp(big, .35, .65, -.05, .10), x.mul(off, .2)), x.add(x.mul(brush, .35), x.mul(mid, .5), x.mul(off, -.9)), .0020, soft=.006, prints=.25, **{"Coat Weight": .3 * gloss, "Coat Roughness": .18})


@once
def glazed(colour=(148, 44, 18), size=(.15, .075), name="glazed tile", offset=.5, grout=(70, 60, 52)):
    """Tiles with a thick, uneven glaze: the front of a London pub, or a kitchen wall."""
    x = Mix(f"{name} {colour} {size}"); b = x.node("ShaderNodeTexBrick", {"Vector": x.uv, "Color1": (0, 0, 0, 1), "Color2": (1, 1, 1, 1), "Mortar": (.5, .5, .5, 1), "Scale": 1., "Mortar Size": .0018, "Mortar Smooth": .5, "Brick Width": size[0], "Row Height": size[1]}, offset=offset)
    each, gap = x.node("ShaderNodeSeparateColor", {0: b.outputs[0]}).outputs[0], b.outputs[1]; mid, big = x.noise(11, 3, own=False), x.noise(1.2, 3, own=False); c = x.shade(lin(*colour), x.add(.70, x.mul(each, .36), x.mul(mid, .30))); c = x.mix(x.ramp(x.maths("FRACT", x.mul(each, 9.7)), .86, .88, 0, .5), c, lin(*(int(q * f) for q, f in zip(colour, (.90, .80, .62))))); craze = x.mul(x.ramp(x.node("ShaderNodeTexVoronoi", {"Vector": x.uv, "Scale": 95.}, feature="DISTANCE_TO_EDGE").outputs[0], .035, .0), x.ramp(x.maths("FRACT", x.mul(each, 4.3)), .66, .72), .45); c = x.mix(craze, c, lin(*(int(q * .45) for q in colour))); c = x.mix(x.mul(x.ramp(x.noise(1, 4, (5, .7, 1), .4, False), .54, .74), .30), c, lin(*(int(q * f) for q, f in zip(colour, (.62, .50, .34))))); c = x.mix(gap, c, x.shade(lin(*grout), x.add(.5, x.mul(mid, 1.)))); c = x.mix(x.mul(x.corner(.10), .6), c, lin(20, 14, 11)) if FINE[0] else c
    return x.done(c, x.add(.12, x.mul(gap, .7), x.ramp(big, .35, .7, 0, .22), x.ramp(mid, .5, .7, 0, .12)), x.add(x.mul(gap, -1.), x.mul(mid, .30), x.mul(each, .30)), .0019, .5, (each, .10), **{"Coat Weight": .6, "Coat Roughness": .04})


@once
def glaze(colour=(226, 220, 204), name="one tile"):
    """One tile, one colour: clay under a thick glaze that ran a little before it set, paler where it is thin over the edge."""
    x = Mix(f"glazed tile, {name} {colour}"); f = lambda q: x.maths("FRACT", x.mul(x.rnd, q)); mid, big = x.noise(13, 2, where=x.pos, own=True), x.noise(2.2, 2, where=x.pos, own=True); c = x.shade(lin(*colour), x.add(.80, x.mul(f(11.3), .24), x.mul(mid, .10))); c = x.mix(x.ramp(f(7.7), .84, .88, 0, .55), c, lin(*(int(q * g) for q, g in zip(colour, (.92, .82, .64))))); c = x.mix(x.ramp(f(5.1), .93, .95, 0, .5), c, lin(*(int(q * g) for q, g in zip(colour, (.74, .74, .72)))))
    return x.done(c, x.add(.17, x.ramp(mid, .45, .75, 0, .10)), x.add(x.mul(mid, .8), x.mul(big, 1.1)), .0030, .2, prints=.22, **{"Coat Weight": .5, "Coat Roughness": .07})


@once
def stone(colour=(126, 116, 102), wet=.25, name="stone", big_=1., slabs=False):
    """York stone, slate, granite: layered, pitted, polished where feet go. slabs: an old floor of it. Every slab from another bed of the quarry, dressed with a chisel, and a dark smooth way where everybody walks."""
    x = Mix(f"{name} {colour}"); big, mid, fine = x.noise(1.4 * big_, 4), x.noise(9, 6), x.noise(120, 3); walk = x.ramp(x.noise(.55, 2, own=False, where=x.pos), .40, .62); c = x.shade(lin(*colour), x.add(.66, x.mul(x.maths("FRACT", x.mul(x.rnd, 9.1)), .36), x.mul(mid, .28), x.mul(big, .24))); c = x.mix(x.ramp(x.maths("FRACT", x.mul(x.rnd, 3.7)), .3, 1., 0, .42), c, lin(*(int(q * f) for q, f in zip(colour, (1.08, .92, .72))))); spill = x.ramp(x.noise(1.9, 5, own=False, where=x.pos, turn=.8), .50, .74); c = x.mix(x.mul(spill, .15), c, lin(*(int(q * .42) for q in colour))); dust = x.ramp(x.noise(3.1, 5, own=False, where=x.pos, rough=.7), .50, .70); c = x.mix(x.mul(dust, .20), c, lin(158, 142, 118)); c = x.mix(x.mul(x.corner(.02), .8), c, lin(26, 21, 17)) if FINE[0] else c; r, h = x.add(.80, x.mul(walk, -.42 * wet), x.ramp(mid, .3, .7, -.10, .12), x.mul(dust, .10)), x.add(x.mul(mid, 1.2), x.mul(fine, .16), x.mul(big, 1.4))
    if slabs:
        f = lambda q: x.maths("FRACT", x.mul(x.rnd, q)); c = x.shade(c, x.add(.70, x.mul(f(5.3), .52))); c = x.mix(x.ramp(f(12.9), .52, .60, 0, .62), c, x.shade(lin(104, 108, 110), x.add(.62, x.mul(mid, .5), x.mul(f(7.9), .34)))); c = x.mix(x.ramp(f(21.1), .80, .84, 0, .60), c, x.shade(lin(138, 104, 74), x.add(.66, x.mul(mid, .5))))      # grey, brown, and now and then one that is nearly blue
        way = x.ramp(x.add(x.ways(FLAGWAYS), x.mul(x.add(x.noise(1.7, 3, own=False, where=x.pos), -.5), .7)), .66, .14); tool = 0. if RELIEF[0] else x.mul(x.ramp(x.noise(1, 2, (5., 64, 1), .15), .57, .66), x.ramp(f(3.3), .40, .52), x.ramp(x.noise(2.6, 2), .36, .56), x.add(1., x.mul(way, -.75))); pit = x.mul(x.ramp(x.noise(34, 2), .67, .74), x.add(1., x.mul(way, -.8)))      # chisel lines on every other slab, pits, and both worn away where people go
        c = x.mix(x.mul(way, .50), c, x.shade(c, .42)); c = x.mix(x.mul(x.add(tool, pit), .34), c, lin(34, 28, 23)); r = x.add(r, x.mul(way, -.20)); h = x.add(x.mul(h, x.add(1., x.mul(way, -.5))), x.mul(tool, -.75), x.mul(pit, -.9)); drag = x.mul(x.ramp(x.noise(1, 2, (2.6, 170, 1), .25), .635, .665), x.ramp(x.noise(2.2, 2), .46, .60)); c = x.mix(x.mul(drag, .34), c, lin(188, 180, 164)); h = x.add(h, x.mul(drag, -.35))      # where a barrel or a bench was dragged
        if FINE[0]: c = x.mix(x.mul(x.edge(.0045), x.ramp(mid, .36, .58, .25, .85), .55), c, lin(176, 166, 148))
    return x.done(c, r, h, .0050, .8, soft=.022 if name == "setts" else 0., prints=.34 if slabs else 0., **{"Specular IOR Level": .4})

quarry = lambda c=(118, 64, 50): stone(c, .9, "quarry tile", 2.)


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

@once
def bartop():
    """The pewter of the counter: wiped every night in the same half circles, never polished, a ring wherever a glass stood too long."""
    x = Mix("pewter, wiped"); m, soft = x.cloud(9., 4), x.noise(3.4, 3, own=False, where=x.pos); wipe = x.noise(1, 2, (26, 150, 1), 1.4, False, x.pos); wet = x.glasses(.75); nick = x.ramp(x.noise(58, 2, own=False, where=x.pos), .70, .76)
    c = x.shade(lin(168, 164, 156), x.add(.62, x.mul(m, .36), x.mul(soft, .22), x.mul(wipe, .14))); c = x.mix(x.mul(wet, .55), c, lin(74, 66, 58)); c = x.mix(x.mul(nick, .35), c, lin(216, 212, 204))
    return x.done(c, x.add(.30, x.ramp(soft, .3, .7, .14, -.04), x.mul(wipe, .12), x.mul(wet, .16)), x.add(m, x.mul(x.cloud(60., 1), .9), x.mul(nick, -.8)), .0017, Metallic=.95)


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
def blown(tint=(246, 248, 244)):
    """Glasses for the table, blown thin: the table is seen right through them, the rim and the sides carry a clean bright line, and nothing in them is mottled."""
    m = bpy.data.materials.new("blown glass"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links.new; N.remove(N["Principled BSDF"]); t, g, x, w = N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeBsdfGlossy"), N.new("ShaderNodeMixShader"), N.new("ShaderNodeLayerWeight"); w.inputs["Blend"].default_value = .50; t.inputs[0].default_value = lin(*tint); g.inputs["Roughness"].default_value = .05; u, e = N.new("ShaderNodeMath"), N.new("ShaderNodeMix"); u.operation = "POWER"; L(w.outputs["Facing"], u.inputs[0]); u.inputs[1].default_value = 4.; e.data_type = "RGBA"; L(u.outputs[0], e.inputs[0]); e.inputs[6].default_value = lin(*tint); e.inputs[7].default_value = lin(150, 160, 154); L(e.outputs[2], t.inputs[0]); p = N.new("ShaderNodeMath"); p.operation = "MULTIPLY_ADD"; L(u.outputs[0], p.inputs[0]); p.inputs[1].default_value = .80; p.inputs[2].default_value = .035; L(p.outputs[0], x.inputs[0]); L(t.outputs[0], x.inputs[1]); L(g.outputs[0], x.inputs[2]); L(x.outputs[0], N["Material Output"].inputs[0]); return m


@once
def solid_glass(tint=(250, 252, 250)):
    """A rod of clear glass, the stem under a wine glass: it bends what is behind it, and that is what makes it seen."""
    m = bpy.data.materials.new(f"blown glass, solid {tint}"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links.new; N.remove(N["Principled BSDF"]); g, t, x, w = N.new("ShaderNodeBsdfGlass"), N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeMixShader"), N.new("ShaderNodeLightPath"); g.inputs["Color"].default_value = lin(*tint); g.inputs["Roughness"].default_value = .01; g.inputs["IOR"].default_value = 1.5; t.inputs[0].default_value = lin(214, 220, 216); L(w.outputs["Is Shadow Ray"], x.inputs[0]); L(g.outputs[0], x.inputs[1]); L(t.outputs[0], x.inputs[2]); L(x.outputs[0], N["Material Output"].inputs[0]); return m


@once
def resin(colour=(206, 104, 24), name="resin"):
    """What stands in the glasses of a model: cast resin, clear enough to glow when the light is behind it."""
    x = Mix(f"{name} {colour}"); return x.done(lin(*colour), .12, **{"Subsurface Weight": .85, "Subsurface Radius": (1., .42, .10), "Subsurface Scale": .020, "Specular IOR Level": .4})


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
def tube(colour=(96, 186, 255), power=2.6, name="strip"):
    """A soft clear tube with light in it, the kind sold by the metre: never as bright at one end as at the other."""
    x = Mix(f"{name} {colour} {power}"); m = x.noise(1.7, 2, own=False, where=x.pos); n = x.noise(9, 2, own=False, where=x.pos); x.give(x.b.inputs["Emission Color"], lin(*colour)); x.give(x.b.inputs["Emission Strength"], x.mul(x.add(x.ramp(m, .32, .68, .42, 1.1), x.mul(n, .2)), power)); return x.done(lin(*(int(40 + q * .6) for q in colour)), .25)


@once
def cotton():
    """Cotton wool: soft, torn, lit from inside by whatever lamp stands near."""
    x = Mix("cotton wool"); a, b = x.noise(.55, 6, own=False, where=x.pos, turn=1.4, rough=.72), x.noise(2.6, 5, own=False, where=x.pos, rough=.75); return x.done(x.shade(lin(214, 210, 214), x.add(.62, x.mul(a, .5), x.mul(b, .22))), .95, x.add(x.mul(a, 3.), x.mul(b, 1.4)), .9, 0., prints=0., **{"Sheen Weight": .6, "Sheen Roughness": .6, "Specular IOR Level": .1, "Emission Color": lin(206, 178, 190), "Emission Strength": .020})


@once
def pearl():
    """Mother-of-pearl, and a little light of its own: it has to be the moon."""
    x = Mix("mother of pearl"); m = x.noise(.35, 4, own=False, where=x.pos, turn=1.2); c = x.mix(x.ramp(m, .36, .64), lin(244, 236, 220), lin(214, 222, 226)); return x.done(c, .28, m, .05, 0., prints=0., **{"Emission Color": c, "Emission Strength": .15})


@once
def mirror(age=.5, bar=False):
    """Old glass, gone brown. Behind the bottles it only hints at the room: black where the silver has come off, most of all along the edges."""
    x = Mix(f"old mirror {age} {bar}"); m = x.noise(4, 5, own=False); fine = x.noise(46, 3, own=False)
    if not bar: spot = x.mul(x.ramp(x.add(m, x.mul(fine, .4)), .78, .92), age); return x.done(x.mix(spot, lin(206, 208, 200), lin(50, 42, 34)), x.add(.03, x.mul(spot, .5)), thumb=0., Metallic=1.)
    m, fine = x.noise(5, 5, own=False, where=x.pos), x.noise(70, 3, own=False, where=x.pos); u, v, _ = x.node("ShaderNodeSeparateXYZ", {0: x.uv}).outputs; near = lambda q, a, b: x.maths("MAXIMUM", x.ramp(q, a + .16, a), x.ramp(q, b - .16, b)); rim = x.maths("MAXIMUM", near(u, *bar[0]), near(v, *bar[1])); spot = x.ramp(x.add(x.mul(m, .55), x.mul(fine, .35), x.mul(rim, .30)), .62, .96)
    c = x.mix(x.ramp(m, .3, .7, 0., .35), lin(74, 58, 44), lin(54, 41, 30)); return x.done(x.mix(spot, c, lin(30, 21, 15)), x.add(.24, x.mul(m, .12), x.mul(spot, .4)), thumb=0., Metallic=.95, **{"Specular IOR Level": .3})


@once
def clayfire(lit=1.):
    """The clay of a flame: yellow, and the strips of orange and red pressed onto it. The map says which one a spot is: across it 0 yellow, a half orange, 1 red; up it how high. None of them is one clean colour: the strips were kneaded from scraps."""
    x = Mix(f"clay fire {lit}"); sp = x.node("ShaderNodeSeparateXYZ", {0: x.uv}); hot, high = sp.outputs[0], sp.outputs[1]; vein = x.noise(15, 2, (1, 1, .45), .9, True, x.pos, .5); fine = x.noise(44, 2, own=False, where=x.pos); big = x.noise(8, 2, own=True, where=x.pos)
    yellow = x.mix(x.ramp(vein, .40, .70), lin(250, 176, 30), lin(247, 156, 22)); orange = x.mix(x.ramp(vein, .40, .70), lin(232, 92, 10), lin(220, 72, 8)); red = x.mix(x.ramp(vein, .40, .70), lin(176, 30, 6), lin(146, 18, 5)); c = x.mix(x.ramp(hot, .12, .46), yellow, orange); c = x.mix(x.ramp(hot, .58, .92), c, red); c = x.mix(x.mul(x.ramp(x.add(high, x.mul(big, .3)), .86, 1.15), .6), c, lin(254, 202, 60)); c = x.shade(c, x.add(.92, x.mul(fine, .16)))
    m = x.done(c, x.add(.52, x.mul(fine, .12)), x.add(x.mul(vein, .7), x.mul(fine, .5), x.mul(x.noise(38, 2, own=False, where=x.pos), .5)), .0030, 0., prints=.40, **{"Subsurface Weight": .30, "Subsurface Scale": .018, "Emission Color": c, "Emission Strength": x.mul(x.ramp(hot, 0, .9, .007, .012), lit)}); m["flat"] = (246, 128, 26); return m


@once
def clayember():
    """Hot lumps: red clay rolled in soot."""
    x = Mix("clay embers"); m = x.noise(21, 4, turn=1.2, where=x.pos, own=False); h = x.ramp(x.add(m, x.mul(x.maths("FRACT", x.mul(x.rnd, 5.3)), .16)), .47, .66); c = x.mix(h, lin(58, 24, 18), x.mix(x.ramp(m, .58, .72), lin(214, 48, 18), lin(250, 138, 30))); m_ = x.done(c, .72, x.add(m, x.mul(x.noise(70, 3, own=False, where=x.pos), .3)), .006, .5, prints=.5, **{"Emission Color": c, "Emission Strength": x.mul(h, .16)}); m_["flat"] = (206, 62, 24); return m_


@once
def bark(kind=0):
    """Brown clay for a log, the scratches darker than the ridges. kind: red-brown, tan or grey-brown, for a stack of more than one tree."""
    A, B, D = (((132, 54, 38), (92, 36, 28), (168, 84, 58)), ((150, 104, 66), (112, 72, 46), (186, 142, 96)), ((112, 92, 76), (78, 62, 52), (150, 130, 108)))[kind]; x = Mix("clay bark" + ("", ", tan", ", grey")[kind]); m, line = x.noise(9, 4, turn=.6), x.noise(38, 4, (1, .10, 1), .7); c = x.mix(x.ramp(m, .34, .66), lin(*A), lin(*B)); c = x.mix(x.mul(x.ramp(line, .56, .70), .55), c, lin(*D)); c = x.mix(x.mul(x.corner(.014), .75), c, lin(38, 16, 13)); char = x.ramp(x.add(x.noise(5.5, 3, own=True, where=x.pos, turn=.8), x.mul(line, .10)), .56, .66); c = x.mix(x.mul(char, .82 if not kind else .12), c, lin(30, 21, 19)); m_ = x.done(c, x.add(.56, x.mul(line, .14)), x.add(x.mul(line, .9), x.mul(m, .5)), .0032, .5, prints=.45, **{"Subsurface Weight": .06, "Subsurface Scale": .005}); m_["flat"] = tuple((p + q) // 2 for p, q in zip(A, B)); return m_


@once
def swirl():
    """The cut end of a clay log: cream and grey, rolled up together."""
    x = Mix("clay swirl"); w = x.node("ShaderNodeSeparateXYZ", {0: x.uv}).outputs; px = x.maths("SUBTRACT", w[0], x.maths("ROUND", w[0])); far = x.maths("SQRT", x.add(x.mul(px, px), x.mul(w[1], w[1]))); wob = x.noise(40, 3, where=x.pos, own=False); t = x.maths("FRACT", x.add(x.mul(x.maths("ARCTAN2", w[1], px), 1 / 6.28318), x.mul(far, 3.1 / .4), x.mul(x.add(wob, -.5), .30), 1.)); c = x.mix(x.ramp(x.maths("ABSOLUTE", x.add(t, -.5)), .20, .34), lin(218, 194, 156), lin(122, 102, 94)); c = x.mix(x.mul(x.ramp(x.maths("ABSOLUTE", x.add(t, -.5)), .42, .49), .8), c, lin(86, 40, 30)); c = x.mix(x.ramp(far, .335, .385), c, lin(122, 50, 36)); m_ = x.done(x.shade(c, x.add(.82, x.mul(wob, .36))), .62, x.add(wob, x.mul(x.noise(120, 2, where=x.pos, own=False), .4)), .0026, 0., prints=.5); m_["flat"] = (184, 160, 130); return m_


@once
def marbled(a=(134, 129, 126), b=(72, 68, 72), name="marbled clay"):
    """Two clays, not kneaded through."""
    x = Mix(f"{name} {a}"); m = x.noise(4.2, 2, (1, 1, 2.2), 2.6, True, x.pos); n = x.noise(30, 4, where=x.pos, own=False); c = x.mix(x.ramp(x.maths("SINE", x.mul(m, 15.)), .58, .86, 0, .9), lin(*a), lin(*b)); c = x.mix(x.mul(x.corner(.02), .5), c, lin(*(q * .34 for q in b))); m_ = x.done(x.shade(c, x.add(.86, x.mul(n, .28))), .66, x.add(x.mul(m, .7), x.mul(n, .5)), .0046, .8, prints=.6, **{"Subsurface Weight": .08, "Subsurface Scale": .006}); m_["flat"] = tuple(round((p + q) / 2) for p, q in zip(a, b)); return m_


# ---- soft things ----

@once
def leather(colour=(92, 26, 20), name="leather"):
    """Glove leather, stretched over the thing and glued: one colour, fine pores, pale where an arm has lain."""
    if RELIEF[0]:
        x = Mix(f"{name} {colour}"); mid, pore, fold = x.noise(6, 3), x.noise(210, 3, where=x.pos, own=False), x.noise(1, 3, (5, 16, 5), .9, True, x.pos); rub = x.ramp(x.add(x.mul(x.edge(.03), .8), x.mul(mid, .45)), .46, .86); c = x.shade(lin(*colour), x.add(.84, x.mul(mid, .30))); c = x.mix(x.mul(rub, .42), c, lin(*(min(255, int(q * 1.5 + 22)) for q in colour)))
        return x.done(c, x.add(.50, x.mul(rub, .10), x.mul(pore, .08)), x.add(x.mul(pore, .42), x.mul(fold, 1.1), x.mul(mid, .8)), .0026, soft=.008, prints=0., **{"Specular IOR Level": .40})
    return old.leather(1.2, colour, wear=.6, dirt=.6, name=f"{name} {colour}")

@once
def cloth(colour=(120, 40, 34), weave=900., sheen=.4, name="cloth", second=None, stripe=None):
    """Woven: threads across threads, darker in the folds. second and stripe: a tartan of two colours, so wide."""
    x = Mix(f"{name} {colour} {second}"); s = x.node("ShaderNodeSeparateXYZ", {0: x.uv}); a, b = (x.maths("SINE", x.mul(s.outputs[k], weave * 2)) for k in (0, 1)); th = x.add(x.mul(a, .25), x.mul(b, .25), .5); mid = x.noise(6, 4); c = x.shade(lin(*colour), x.add(.72, x.mul(th, .28), x.mul(mid, .28)))
    if second:
        f = [x.ramp(x.maths("ABSOLUTE", x.maths("SUBTRACT", x.maths("FRACT", x.mul(s.outputs[k], 1 / stripe)), .5)), .20, .205) for k in (0, 1)]; g = [x.ramp(x.maths("ABSOLUTE", x.maths("SUBTRACT", x.maths("FRACT", x.add(x.mul(s.outputs[k], 1 / stripe), .5)), .5)), .035, .030) for k in (0, 1)]; c = x.mix(x.mul(x.add(*f), .5), c, x.shade(lin(*second), x.add(.7, x.mul(th, .4)))); c = x.mix(x.mul(x.maths("MINIMUM", 1., x.add(*g)), .7), c, lin(226, 204, 160))
    return x.done(c, .9, x.add(x.mul(th, .5), x.mul(mid, 1.4)), .0016, **{"Sheen Weight": sheen, "Sheen Roughness": .4, "Specular IOR Level": .2})


@once
def brushed(colour=(233, 230, 222)):
    """White paint on thin wood and card, two coats with a stiff brush: the strokes stand, the wood looks through where the brush ran dry, and along the edges where hands go."""
    x = Mix(f"white furniture {colour}"); stroke, wide, mid = x.noise(1, 3, (1.7, 95, 1), .25), x.noise(1, 3, (1.0, 15, 1), .5), x.noise(6, 4); own = x.maths("FRACT", x.mul(x.rnd, 8.3)); dry = x.mul(x.ramp(x.add(x.mul(stroke, .62), x.mul(wide, .45), x.mul(mid, .22)), .67, .78), .34)
    c = x.shade(lin(*colour), x.add(.80, x.mul(own, .07), x.mul(stroke, .17), x.mul(wide, .12))); c = x.mix(dry, c, lin(196, 164, 122))
    if RELIEF[0] or SHEET[0]: told, out_, _ = x.cuts(2.2); c = x.mix(x.mul(told, .58), c, lin(146, 124, 94))
    if FINE[0]: rub = x.mul(x.edge(.0055), x.ramp(mid, .40, .56, .10, 1.)); c = x.mix(x.mul(x.corner(.03), .45), c, lin(120, 108, 92)); c = x.mix(x.mul(rub, .85), c, lin(186, 146, 100))
    return x.done(c, x.add(.50, x.mul(stroke, .18)), x.add(x.mul(stroke, .8), x.mul(wide, .7), x.mul(mid, .5)), .0031, .9, prints=.34, **{"Specular IOR Level": .36})


@once
def stick(colour):
    """A lollipop stick out of the stain: smooth birch, its fine straight fibres, darker where the stain went in deeper."""
    x = Mix(f"lollipop wood {colour}"); fibre, streak, blot = x.noise(1, 3, (3., 420, 1), .15), x.noise(1, 2, (1.4, 60, 1), .3), x.noise(5, 3, (1, 4, 1)); own = x.maths("FRACT", x.mul(x.rnd, 9.7))
    return x.done(x.shade(lin(*colour), x.add(.66, x.mul(own, .24), x.mul(streak, .24), x.mul(fibre, .22), x.mul(blot, .14))), x.add(.60, x.mul(fibre, .12)), x.add(x.mul(fibre, .8), x.mul(streak, .5)), .0009, **{"Specular IOR Level": .32})


@once
def branch(colour=(150, 108, 72)):
    """A slice of a branch, sanded and oiled: a dark line for every winter. The map says how old the wood is at a spot (1 is forty years)."""
    x = Mix(f"table top, branch {colour}"); old = x.node("ShaderNodeSeparateXYZ", {0: x.uv}).outputs[0]; told = x.cuts()[0] if RELIEF[0] else 0.; years = x.mul(old, 40.); f = x.maths("FRACT", years); late = x.mul(x.ramp(f, .42, .88), x.ramp(f, 1., .93)); big, fine = x.noise(7, 3, own=False, where=x.pos), x.noise(260, 3, own=False, where=x.pos); year = x.maths("FRACT", x.mul(x.maths("FLOOR", years), .377)); part = lambda q: lin(*(int(a * b) for a, b in zip(colour, q)))
    c = x.shade(lin(*colour), x.add(.72, x.mul(big, .26), x.mul(fine, .12), x.mul(year, .16))); c = x.mix(x.mul(x.ramp(old, .34, .0), .50), c, part((.62, .52, .46))); c = x.mix(x.mul(late, .62), c, part((.52, .44, .40))); c = x.mix(x.mul(told, .9), c, lin(38, 22, 14))
    wet, arm = x.glasses(.62), x.mul(x.ramp(old, .40, .545), x.ramp(x.noise(5, 2, own=False, where=x.pos), .34, .60)); c = x.mix(x.mul(arm, .42), c, part((1.42, 1.40, 1.34))); c = x.mix(x.mul(wet, .72), c, part((.34, .27, .24)))      # rings of wet glasses, and the edge where sleeves go
    return x.done(c, x.add(.50, x.mul(fine, .14), x.mul(big, .10), x.mul(arm, -.14), x.mul(wet, -.08)), x.add(x.mul(late, -.5), x.mul(fine, .35)), .0010, **{"Specular IOR Level": .4})


@once
def stitched(file):
    """Wool on canvas: the colour of a picture, stitch by stitch, no two balls of wool quite the same."""
    x = Mix(f"stitched {file}"); i = x.node("ShaderNodeTexImage", {"Vector": x.uv}); i.image = bpy.data.images.load(os.path.join(PICTURES, file), check_existing=True); i.interpolation = "Closest"; i.extension = "EXTEND"; hair = x.noise(900, 3, (1, .25, 1), own=False, where=x.pos)
    return x.done(x.shade(i.outputs[0], x.add(.52, x.mul(x.maths("FRACT", x.mul(x.rnd, 7.3)), .40), x.mul(hair, .28))), .95, hair, .0011, **{"Sheen Weight": .10, "Sheen Roughness": .5, "Specular IOR Level": .1})


@once
def hemp(colour=(158, 124, 80)):
    """Rope: thick soft yarn, a little dirty where hands hold it."""
    x = Mix(f"rope {colour}"); a = x.noise(1, 2, (150, 520, 1), .3); big = x.noise(5., 3, own=False, where=x.pos); c = x.shade(lin(*colour), x.add(.74, x.mul(a, .22), x.mul(big, .34), x.mul(x.maths("FRACT", x.mul(x.rnd, 5.3)), .12))); c = x.mix(x.mul(x.corner(.008), .75), c, lin(52, 34, 20)) if FINE[0] else c; return x.done(c, .92, a, .0011, .2, **{"Specular IOR Level": .15})


@once
def potclay(colour, name="painted clay", rough=.48, dirt=.6, hand=1., brushed_=1., worn=0., under=None, nicks=(), neck=None, spots=(), bare=.105):
    """Clay that was painted, rubbed with a thumb and handled for years: streaks from top to bottom, dirt where nobody wipes, a soft shine where everybody does. The robot is made of it. hand: how much of the hand is left in it. brushed_: how much one sees of the brush. worn: paint on metal, and how much of it has chipped off: along the edges first, here and there in the middle, each chip with a dark rim. under: what shows there, steel if nothing is said, or the colour of a wood. nicks: single chips, each (x, y, z, how wide) on the thing itself. neck: the dirt round a place where something goes in, (x, y, z, how far). spots: where it chips, on the thing itself, and hardly anywhere else: ("z", height, reach), ("p", x, y, z, reach), ("x" or "y", where, reach, from, to) for an edge that stands between two heights. bare: how much of it is gone there."""
    x = Mix(f"{name} {colour}").carried(); x.skin_ = x.uv; m, big = x.cloud(11., 4), x.noise(3.1, 3, own=False, where=x.pos); steel_ = worn and not under; rub = x.noise(1, 3, (64, 5, 1) if not steel_ else (3.2, 62, 1), .5); fine = x.noise(1, 3, (190, 7, 1) if not steel_ else (6, 210, 1), .3); coat = x.noise(1, 3, (1.8, 15, 1), .7) if steel_ else .5
    c = x.shade(lin(*colour), x.add(.80, x.mul(m, .14), x.mul(rub, .14 * brushed_), x.mul(fine, .08 * brushed_), .11 * (1 - brushed_), x.mul(big, .06)) if not steel_ else x.add(.62, x.mul(m, .10), x.mul(rub, .26), x.mul(fine, .12), x.mul(coat, .28))); c = x.mix(x.ramp(coat, .52, .70, 0., .30), c, lin(*(min(255, q * f) for q, f in zip(colour, (1.06, 1.22, 1.20))))) if steel_ else c; dark = lin(*(q * .34 for q in colour))
    c = x.mix(x.mul(x.ramp(x.add(big, x.mul(m, .35)), .74, .92), dirt * .30), c, dark); spot = x.ramp(x.noise(58, 2, where=x.pos, own=False), .70, .76)
    if FINE[0]: c = x.mix(x.mul(x.corner(.020), dirt), c, dark); c = x.mix(x.mul(x.edge(.004), .38), c, lin(*(min(255, q * 1.16 + 16) for q in colour)))
    c = x.mix(x.mul(spot, dirt * .5), c, dark); r, high, more = x.add(rough, x.ramp(rub, .3, .7, -.05, .08), x.mul(spot, .2)), x.add(x.mul(rub, .55 * brushed_), x.mul(m, .5), x.mul(spot, -.35)), {}
    if worn and FINE[0]:
        at = x.add(x.mul(x.edge(.016), .36 * worn), x.mul(x.noise(31, 4, own=False, where=x.pos, rough=.62), .60), x.mul(x.noise(13, 2, own=False, where=x.pos), .26), x.mul(x.noise(4.6, 2, own=False, where=x.pos), .19))
        if spots:
            X, Y, Z = x.node("ShaderNodeSeparateXYZ", {0: x.at}).outputs; hot = 0.; off_ = lambda v, a: x.maths("ABSOLUTE", x.add(v, -a))
            for q in spots:
                if q[0] == "z": n_ = x.ramp(off_(Z, q[1]), q[2], q[2] * .25)
                elif q[0] == "p": n_ = x.ramp(x.node("ShaderNodeVectorMath", {0: x.at, 1: q[1:4]}, operation="DISTANCE").outputs["Value"], q[4], q[4] * .35)
                else: n_ = x.mul(x.ramp(off_(X if q[0] == "x" else Y, q[1]), q[2], q[2] * .25), x.ramp(Z, q[3] - .004, q[3]), x.ramp(Z, q[4] + .004, q[4]))
                hot = n_ if hot == 0. else x.maths("MAXIMUM", hot, n_)
            at = x.add(at, x.mul(hot, bare), -.060)
        chip, rim = x.ramp(at, .632, .642), x.ramp(at, .604, .632); c = x.mix(x.mul(rim, .34 if not under else .30), c, lin(96, 44, 26) if not under else dark); c = x.mix(chip, c, x.shade(lin(*(under or (178, 166, 148))), x.add(.72, x.mul(m, .5)))); r = x.add(r, x.mul(chip, -.08)); high = x.add(high, x.mul(x.ramp(at, .616, .632), .55), x.mul(chip, -1.45)); more = {"Metallic": x.mul(chip, .8)} if not under else {}      # the coat curls up a little where it broke
    far = lambda p, by: x.node("ShaderNodeVectorMath", {0: by, 1: p}, operation="DISTANCE").outputs["Value"]
    if neck and FINE[0]: c = x.mix(x.mul(x.ramp(x.add(far(neck[:3], x.at), x.mul(x.add(x.noise(34, 4, own=False, where=x.at), -.5), .050)), neck[3], neck[3] * .45), .72), c, lin(*(q * .42 for q in colour)))
    if nicks and FINE[0]:
        ragged = x.node("ShaderNodeVectorMath", {0: x.at, 1: x.node("ShaderNodeVectorMath", {0: x.node("ShaderNodeVectorMath", {0: x.node("ShaderNodeTexNoise", {"Vector": x.at, "Scale": 130., "Detail": 3., "Roughness": .7}).outputs[1], 1: (.5, .5, .5)}, operation="SUBTRACT").outputs[0], 1: (.019, .019, .024)}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]; q = None
        for p in nicks: n_ = x.maths("DIVIDE", far(p[:3], ragged), p[3]); q = n_ if q is None else x.maths("MINIMUM", q, n_)
        chip, rim = x.ramp(q, 1., .90), x.ramp(q, 1.45, 1.); c = x.mix(x.mul(rim, .55), c, lin(*(q_ * .52 for q_ in colour))); c = x.mix(chip, c, x.shade(lin(150, 140, 126), x.add(.66, x.mul(m, .6)))); r = x.add(r, x.mul(chip, -.06)); high = x.add(high, x.mul(chip, -.9)); more = {"Metallic": x.mul(chip, .7)}
    m_ = x.done(c, r, high, .0017 * (.35 + .65 * hand), .7 * hand, prints=0. if worn >= .9 and not under else .55 if hand > .6 else .12, **more, **{"Subsurface Weight": .08, "Subsurface Scale": .005, "Coat Weight": .22, "Coat Roughness": .32}); m_["flat"] = colour; return m_


@once
def oldmetal(colour=(150, 134, 116)):
    """Cast a long time ago and never polished since: grey where hands go, brown where they do not, black in the corners, and bright along every edge that ever hit a table. Redder ones are the joints."""
    x = Mix(f"old pewter {colour}").carried(); x.skin_ = x.uv; m, n, w = x.cloud(16., 5), x.cloud(70., 3), x.noise(5.5, 3, own=False, where=x.pos); file_ = x.mul(x.noise(1, 2, (9, 330, 1), .2), x.ramp(x.noise(15, 2, own=False, where=x.pos), .44, .60)); cut = x.mul(x.ramp(x.noise(1, 2, (11, 150, 1), .5), .655, .680), x.ramp(x.noise(21, 2, own=False, where=x.pos), .44, .56)); pit = x.ramp(x.noise(150, 2, own=False, where=x.pos), .66, .74); red = (colour[0] - colour[2]) / 60.; c = x.mix(x.ramp(m, .36, .66), lin(*(q * k_ for q, k_ in zip(colour, (.80, .71, .64)))), lin(*(min(255, q * k_) for q, k_ in zip(colour, (1.16, 1.20, 1.24))))); c = x.mix(x.mul(x.ramp(w, .58, .74), .28), c, lin(150, 102, 80)); c = x.shade(c, x.add(.70, x.mul(n, .40), x.mul(file_, .22))); c = x.mix(x.mul(pit, .55), c, lin(44, 33, 26)); c = x.mix(x.mul(x.ramp(x.noise(9, 4, own=False, where=x.pos, rough=.65), .55, .68), .46), c, lin(*(q * .46 for q in colour)))      # tarnish in blotches, pits from the casting, marks of a file
    if FINE[0]: c = x.mix(x.mul(x.corner(.018), .95), c, lin(30, 22, 18)); c = x.mix(x.mul(x.edge(.0036), .95), c, lin(236, 226, 210))
    c = x.mix(x.mul(cut, .62), c, lin(232, 220, 200)); m_ = x.done(c, x.add(.35, x.ramp(m, .3, .7, .14, -.04), x.mul(n, .14), x.mul(pit, .2), x.mul(cut, -.08)), x.add(x.mul(m, .5), x.mul(n, .7), x.mul(file_, .55), x.mul(pit, -.8), x.mul(cut, -.5)), .0013, .55, prints=.42, Metallic=.78); m_["flat"] = colour; return m_


@once
def tapbrass(rubbed=.5):
    """Brass in a wet room: bright where a hand turns it or a cloth goes over it, brown where neither does, black and a little green in the joints. rubbed: how much hands are on it."""
    x = Mix(f"brass, handled {rubbed}"); m, n, w = x.cloud(34., 4), x.cloud(150., 2), x.cloud(9., 3); up = x.ramp(x.node("ShaderNodeSeparateXYZ", {0: x.node("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2], .25, .90)
    c = x.mix(x.ramp(x.add(x.mul(w, .7), x.mul(m, .3)), .40, .60), lin(112, 78, 42), lin(190, 142, 78)); shine = x.maths("MINIMUM", 1., x.mul(x.add(x.mul(up, .8), rubbed * .6), x.ramp(m, .30, .58, .30, 1.))); c = x.mix(shine, c, lin(250, 222, 158)); old_ = 0.
    if FINE[0]: old_ = x.maths("MAXIMUM", x.mul(x.corner(.014), 1.), x.mul(x.corner(.040), x.ramp(m, .42, .62), .8)); c = x.mix(x.mul(x.corner(.040), x.ramp(w, .46, .60), .65), c, lin(86, 104, 78)); c = x.mix(x.mul(old_, .94), c, lin(30, 24, 17)); c = x.mix(x.mul(x.edge(.003), .85), c, lin(255, 234, 180))
    m_ = x.done(c, x.add(.36, x.mul(shine, -.16), x.mul(old_, .30), x.mul(n, .08)), x.add(x.mul(m, .7), x.mul(n, .22)), .0016, .6, Metallic=.94); m_["flat"] = (190, 142, 78); return m_


@once
def darkscreen():
    x = Mix("dark screen glass (20, 26, 30)"); return x.done(lin(20, 26, 30), .14, None, 0., .12, **{"Coat Weight": 1., "Coat Roughness": .04})


LCD = (168, 126)                                                            # how many dots the robot's face has
@once
def lcd(mood="glad", power=7.):
    """A small colour panel, the cheap kind: LCD dots of red, green and blue with a black net between them, and a back light that never quite goes out. What it shows is one of the faces pictures.py draws. A pane lies over it, a finger's width away."""
    m = bpy.data.materials.new(f"lcd panel (20, 26, 30), {mood}"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links.new; b = N["Principled BSDF"]; u, i = N.new("ShaderNodeUVMap"), N.new("ShaderNodeTexImage"); u.uv_map = "m"; L(u.outputs[0], i.inputs[0]); i.image = bpy.data.images.load(os.path.join(PICTURES, f"face-{mood}.png"), check_existing=True); i.extension = "EXTEND"; i.interpolation = "Closest"; b.inputs["Base Color"].default_value = lin(26, 29, 31); b.inputs["Roughness"].default_value = .38; m["flat"] = (20, 26, 30)
    if FINE[0]:
        def ma(op, *v):
            n = N.new("ShaderNodeMath"); n.operation = op
            for j, q in enumerate(v): (L(q, n.inputs[j]) if hasattr(q, "links") else setattr(n.inputs[j], "default_value", q))
            return n.outputs[0]
        s_ = N.new("ShaderNodeSeparateXYZ"); L(u.outputs[0], s_.inputs[0]); fx, fy = ma("FRACT", ma("MULTIPLY", s_.outputs[0], LCD[0])), ma("FRACT", ma("MULTIPLY", s_.outputs[1], LCD[1])); row = ma("LESS_THAN", ma("ABSOLUTE", ma("SUBTRACT", fy, .5)), .44); cc = N.new("ShaderNodeCombineColor")
        for j, at in enumerate((1 / 6, .5, 5 / 6)): L(ma("MULTIPLY", row, ma("LESS_THAN", ma("ABSOLUTE", ma("SUBTRACT", fx, at)), .135)), cc.inputs[j])
        v = N.new("ShaderNodeMix"); v.data_type = "RGBA"; v.blend_type = "MULTIPLY"; v.inputs[0].default_value = 1.; L(i.outputs[0], v.inputs[6]); L(cc.outputs[0], v.inputs[7]); L(v.outputs[2], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = power
    else: L(i.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = power * .24
    return m


@once
def brioche():
    """A bun of clay: pale below, and the toast dabbed on with a sponge, so that it ends in spots and not in a mist."""
    x = Mix("bun, toasted (206, 128, 62)").carried(); v = x.node("ShaderNodeSeparateXYZ", {0: x.uv}).outputs[1]; m, n = x.noise(16., 4, own=False, where=x.pos), x.noise(75., 3, own=False, where=x.pos); dab = x.noise(120., 2, own=False, where=x.pos); h = x.add(v, x.mul(x.add(m, -.5), .030), x.mul(x.add(dab, -.5), .046)); c = x.mix(x.ramp(h, .006, .016), lin(240, 206, 150), lin(228, 160, 88)); c = x.mix(x.mul(x.ramp(h, .030, .042), .86), c, lin(200, 110, 50)); c = x.shade(c, x.add(.90, x.mul(n, .18))); return x.done(c, x.ramp(h, .006, .026, .80, .68), x.add(m, x.mul(n, .35), x.mul(dab, .18)), .0036, 1., prints=.78, **{"Subsurface Weight": .12, "Subsurface Scale": .005, "Specular IOR Level": .34})


@once
def wool(colour=(196, 178, 148), name="wool"):
    x = Mix(f"{name} {colour}"); a, b = x.cloud(60., 6), x.cloud(300., 3); return x.done(x.shade(lin(*colour), x.add(.6, x.mul(a, .75))), .95, x.add(a, x.mul(b, .4)), .012, **{"Sheen Weight": .7, "Sheen Roughness": .5, "Specular IOR Level": .1})


@once
def leaf(colour=(62, 98, 44)): x = Mix(f"leaf {colour}"); m = x.noise(30, 3); return x.done(x.shade(lin(*colour), x.add(.6, x.mul(x.maths("FRACT", x.mul(x.rnd, 5.1)), .7), x.mul(m, .3))), .5, m, .001, **{"Subsurface Weight": .15, "Subsurface Scale": .003})

@once
def card(colour):
    """A sheet of card the size of a house far away, painted with a wide brush: the strokes go across and up, one coat, and it shows."""
    x = Mix(f"painted card {colour}"); a, b, c_ = (x.noise(1, 3, v, .5, False, x.pos) for v in ((.06, .06, .95), (.55, .55, .035), (.05, .05, .05))); c = x.shade(lin(*colour), x.add(.34, x.mul(a, .62), x.mul(b, .38), x.mul(c_, .34))); c = x.mix(x.ramp(a, .60, .74, 0, .35), c, lin(*(min(255, q * 1.5 + 24) for q in colour))); return x.done(c, .9, None, 0., 0., prints=0., **{"Specular IOR Level": .15})


@once
def plain(colour, rough=.6, name="plain", metal_=0.):
    """Modelling clay, one colour kneaded through, never quite evenly."""
    x = Mix(f"{name} {colour} {rough}").carried(); m = x.cloud(14., 4); knead = x.noise(1, 3, (7, 7, 30), 1.1, False, x.pos); c = x.shade(lin(*colour), x.add(.80, x.mul(m, .26), x.mul(knead, .16))); hard = metal_ or name in ("paper", "slate", "eye", "mortar") or rough < .2
    return x.done(c, x.add(rough, x.ramp(m, .3, .7, -.04, .06)), m, .0008 if hard else .0016, .6 if hard else 1., prints=0. if hard or name in ("foam", "plastic") else .74, Metallic=metal_, **({"Specular IOR Level": .32} if name == "china" else {} if hard else {"Subsurface Weight": .10, "Subsurface Scale": .006, "Sheen Weight": .12, "Sheen Roughness": .5}))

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
