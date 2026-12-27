# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Materials that know what happened to them. One call for each: brass(), steel(), copper(), iron(), wood(), leather(), rubber(), paint(), glass(), clay().

Nothing is painted on a model. A material is worked out from where a spot is: worn bright on the edges, dark where dirt stays in the corners, the grain along the part. So it fits any part of any shape without seams,
and the next thing made of brass is made of the same brass. size: how big the whole thing is, everything is measured against it. wear, dirt: 0 as new, 1 a hard life. hand: how much of the hand that made it still shows.
"""
import bpy


class Mix:
    def __init__(self, name):
        self.m = m = bpy.data.materials.new(name); m.use_nodes = True; self.nt = m.node_tree; self.b = self.nt.nodes["Principled BSDF"]; self.at = self.node("ShaderNodeTexCoord").outputs["Object"]; self.each = self.node("ShaderNodeObjectInfo").outputs["Random"]

    def node(self, kind, _in=None, **kw):
        n = self.nt.nodes.new(kind); [setattr(n, k, v) for k, v in kw.items()]
        for k, v in (_in or {}).items(): self.give(n.inputs[k], v)
        return n

    def give(self, hole, v): self.nt.links.new(v, hole) if isinstance(v, bpy.types.NodeSocket) else setattr(hole, "default_value", v)
    def maths(self, op, *x):
        n = self.node("ShaderNodeMath", operation=op); [self.give(n.inputs[i], v) for i, v in enumerate(x)]; return n.outputs[0]
    def add(self, *x): return x[0] if len(x) == 1 else self.maths("ADD", x[0], self.add(*x[1:]))
    def mul(self, *x): return x[0] if len(x) == 1 else self.maths("MULTIPLY", x[0], self.mul(*x[1:]))
    def ramp(self, v, a, b, lo=0., hi=1.): return self.node("ShaderNodeMapRange", {"Value": v, "From Min": a, "From Max": b, "To Min": lo, "To Max": hi}, interpolation_type="SMOOTHSTEP").outputs[0]
    def mix(self, f, a, b): n = self.node("ShaderNodeMix", data_type="RGBA"); [self.give(n.inputs[i], v) for i, v in ((0, f), (6, a), (7, b))]; return n.outputs[2]

    def cloud(self, scale, detail=3., stretch=(1, 1, 1), turn=0.):
        where = self.node("ShaderNodeMapping", {"Vector": self.at, "Scale": stretch}).outputs[0]; n = self.node("ShaderNodeTexNoise", {"Vector": where, "W": self.mul(self.each, 40.), "Scale": scale, "Detail": detail, "Distortion": turn}, noise_dimensions="4D"); return n.outputs[0]

    def edge(self, r):
        """1 on an edge, 0 on a flat: how far the surface turns away when its corners are rounded."""
        n = self.node("ShaderNodeBevel", {"Radius": r}, samples=8).outputs[0]; g = self.node("ShaderNodeNewGeometry").outputs["Normal"]; d = self.node("ShaderNodeVectorMath", {0: n, 1: g}, operation="DOT_PRODUCT").outputs["Value"]; return self.ramp(d, .995, .90)

    def corner(self, r):
        """1 deep in a corner, 0 in the open; also where another part stands on this one."""
        return self.ramp(self.node("ShaderNodeAmbientOcclusion", {"Distance": r}, samples=8).outputs["AO"], .92, .35)

    def done(self, colour, rough, high=None, far=0., **more):
        self.give(self.b.inputs["Base Color"], colour); self.give(self.b.inputs["Roughness"], rough)
        if high is not None: self.give(self.b.inputs["Normal"], self.node("ShaderNodeBump", {"Height": high, "Distance": far, "Strength": 1.}).outputs[0])
        [self.give(self.b.inputs[k], v) for k, v in more.items()]; return self.m


lin = lambda *c: (*((q / 255) ** 2.2 for q in c), 1)


def metal(name, bright, body, dark, size=1., wear=.5, dirt=.5, hand=.5, rough=.34):
    """bright: where it was rubbed. body: everywhere else. dark: what stayed in the corners. All three shine as metal except the dirt."""
    x = Mix(name); k = 1 / size; big, mid, fine, scratch = x.cloud(4 * k), x.cloud(17 * k, 4), x.cloud(130 * k, 3), x.cloud(150 * k, 2, (1, 1, .05), .6)
    rubbed = x.maths("MINIMUM", 1., x.mul(x.edge(.006 * size), x.ramp(mid, .25, .50, .35, 1.), 2.6 * wear)); old = x.maths("MINIMUM", 1., x.add(x.mul(x.corner(.012 * size), 1.3 * dirt), x.mul(x.corner(.045 * size), x.ramp(mid, .2, .7, .5, 1.1), 1.5 * dirt), x.mul(x.ramp(big, .46, .68), x.ramp(mid, .34, .66), 1.0 * dirt)))
    colour = x.mix(x.mul(old, x.maths("SUBTRACT", 1., rubbed)), x.mix(x.maths("MAXIMUM", rubbed, x.ramp(big, .52, .30, 0, .45)), body, bright), dark)
    high = x.add(x.mul(big, .9 * hand), x.mul(mid, .55 * hand), x.mul(fine, .05), x.mul(x.ramp(scratch, .60, .72), -.012 * wear))
    return x.done(colour, x.add(rough, x.mul(old, .26), x.mul(rubbed, -.10), x.ramp(fine, .3, .7, -.05, .07)), high, .010 * size, **{"Metallic": x.ramp(old, 0, 1, 1., .72)})


def brass(size=1., **kw): return metal("brass", lin(250, 220, 158), lin(178, 132, 76), lin(52, 32, 21), size, **kw)
def copper(size=1., **kw): return metal("copper", lin(240, 164, 126), lin(188, 104, 70), lin(66, 36, 28), size, **kw)
def steel(size=1., **kw): return metal("steel", lin(226, 228, 230), lin(160, 164, 170), lin(52, 50, 50), size, **{"rough": .28, **kw})
def iron(size=1., **kw): return metal("iron", lin(150, 150, 154), lin(66, 66, 72), lin(48, 34, 28), size, **{"rough": .48, **kw})


def wood(size=1., light=(158, 88, 56), dark=(82, 38, 26), wear=.5, dirt=.5, hand=.5, name="wood"):
    """The grain runs along the z axis of the part, so a leg built along z has it the right way by itself."""
    x = Mix(name); k = 1 / size; grain = x.cloud(34 * k, 5, (1, 1, .07), .6); pore = x.cloud(170 * k, 2, (1, 1, .03)); big, mid = x.cloud(6 * k), x.cloud(22 * k); rubbed = x.maths("MINIMUM", 1., x.mul(x.edge(.006 * size), x.ramp(mid, .32, .6), 1.4 * wear)); deep = x.ramp(grain, .56, .40)
    end = x.ramp(x.maths("ABSOLUTE", x.node("ShaderNodeSeparateXYZ", {0: x.node("ShaderNodeTexCoord").outputs["Normal"]}).outputs[2]), .75, .95); rubbed = x.mul(rubbed, x.maths("SUBTRACT", 1., end)); deep = x.maths("MAXIMUM", deep, x.mul(end, .55))      # sawn across: darker and dull
    colour = x.mix(x.mul(rubbed, .75), x.mix(x.mul(x.corner(.04 * size), .9 * dirt), x.mix(x.add(x.mul(deep, .75), x.ramp(big, .4, .7, -.05, .2)), lin(*light), lin(*dark)), lin(38, 20, 15)), lin(*(min(255, 1.22 * q + 14) for q in light)))
    return x.done(colour, x.add(.50, x.mul(deep, .14), x.mul(rubbed, -.10), x.mul(end, .34)), x.add(x.mul(grain, .55 + .5 * hand), x.mul(x.ramp(pore, .62, .72), -.12), x.mul(big, .9 * hand)), .009 * size, **{"Specular IOR Level": x.ramp(end, 0, 1, .4, .1), "Coat Weight": x.ramp(end, 0, 1, .10, 0.), "Coat Roughness": .35})


def leather(size=1., colour=(112, 62, 38), wear=.5, dirt=.5, hand=.5, name="leather"):
    x = Mix(name); k = 1 / size; cell = x.node("ShaderNodeTexVoronoi", {"Vector": x.at, "Scale": 150 * k}, feature="DISTANCE_TO_EDGE").outputs[0]; big, mid = x.cloud(7 * k), x.cloud(26 * k, 4); rubbed = x.maths("MINIMUM", 1., x.mul(x.edge(.006 * size), x.ramp(mid, .30, .6), 1.6 * wear)); c = lin(*colour)
    base = x.mix(x.ramp(big, .35, .68), c, lin(*(.68 * q for q in colour))); base = x.mix(x.mul(x.corner(.035 * size), dirt), base, lin(30, 18, 13)); return x.done(x.mix(x.mul(rubbed, .8), base, lin(*(min(255, 1.35 * q + 24) for q in colour))), x.add(.52, x.ramp(mid, .3, .7, -.08, .10), x.mul(rubbed, .08)), x.add(x.mul(x.ramp(cell, 0, .12), .10), x.mul(mid, .45 * hand), x.mul(big, .5)), .008 * size)


def rubber(size=1., colour=(34, 34, 37), wear=.5, name="rubber"):
    x = Mix(name); k = 1 / size; mid, fine = x.cloud(24 * k, 4), x.cloud(210 * k, 2); return x.done(x.mix(x.mul(x.edge(.006 * size), x.ramp(mid, .35, .65), wear), lin(*colour), lin(*(min(255, q + 56) for q in colour))), x.ramp(mid, .3, .7, .62, .80), x.add(x.mul(fine, .10), x.mul(mid, .3)), .005 * size)


def paint(size=1., colour=(188, 52, 40), under=(150, 146, 140), wear=.5, dirt=.4, hand=.5, name="paint"):
    """Paint that came off on the edges; under it is metal."""
    x = Mix(name); k = 1 / size; big, mid = x.cloud(6 * k), x.cloud(38 * k, 5); off = x.ramp(x.add(x.mul(x.edge(.008 * size), 1.1 * wear), x.mul(mid, .5)), .62, .68); base = x.mix(x.mul(x.corner(.04 * size), dirt), x.mix(x.ramp(big, .35, .7, 0, .25), lin(*colour), lin(*(.7 * q for q in colour))), lin(36, 28, 24))
    return x.done(x.mix(off, base, lin(*under)), x.add(.42, x.mul(off, .06), x.ramp(mid, .3, .7, -.05, .08)), x.add(x.mul(off, -.28), x.mul(big, .8 * hand)), .008 * size, Metallic=x.mul(off, .9))


def glass(size=1., tint=(214, 226, 232), rough=.04, name="glass"):
    """No dents in it: a mirror shows every one."""
    x = Mix(name); return x.done(lin(*tint), rough, **{"Transmission Weight": 1., "IOR": 1.47})


def clay(size=1., colour=(190, 90, 60), shine=0., hand=1., name="clay"):
    """Modelling clay, with the dents of fingers. shine: how long a thumb rubbed it."""
    x = Mix(name); k = 1 / size; lump, dent, grain = x.cloud(7 * k), x.cloud(30 * k), x.cloud(230 * k); c = x.mix(x.ramp(x.add(x.mul(lump, .6), x.mul(dent, .4)), .35, .65), lin(*(.80 * q for q in colour)), lin(*(min(255, 1.08 * q) for q in colour)))
    return x.done(x.mix(x.mul(x.corner(.04 * size), .5), c, lin(*(.4 * q for q in colour))), x.add(.62 - .26 * shine, x.ramp(grain, .3, .7, -.04, .06)), x.add(x.mul(lump, 1.3 * hand), x.mul(dent, .55 * hand), x.mul(grain, .10)), .008 * size, **{"Subsurface Weight": .08, "Subsurface Scale": .012 * size, "Coat Weight": .35 * shine, "Coat Roughness": .25})
