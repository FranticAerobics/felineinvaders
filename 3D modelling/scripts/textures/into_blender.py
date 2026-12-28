# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Brings a material that Patina made into Blender: the folder with its pictures becomes one material, laid flat over the world, so it fits any floor or wall without unwrapping it.

    sys.path.insert(0, "<this folder>"); import into_blender
    floor.data.materials.append(into_blender.material("clay_cobbles"))      # a folder in out/ here, or a whole path
    into_blender.ground("clay_cobbles", size=8)                              # or a whole floor of it
"""
import json, os
import bpy

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def material(name, across=None, turn=0., deep=1., soft=.06):
    """across: how many metres one picture covers (else what the recipe says). turn: degrees. deep: 1 as in the recipe. soft: how much light goes a little way into it, as it does in clay."""
    d = name if os.path.isdir(name) else os.path.join(OUT, name); info = json.load(open(os.path.join(d, "export.json")))["material"]; across = across or info.get("tile_size") or 1.
    m = bpy.data.materials.new(os.path.basename(d)); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links.new; b, out = N["Principled BSDF"], N["Material Output"]; stem = next(f for f in os.listdir(d) if f.endswith("_albedo.png"))[:-11]
    co = N.new("ShaderNodeNewGeometry").outputs["Position"]; where = N.new("ShaderNodeMapping"); where.inputs["Scale"].default_value = (1 / across,) * 3; where.inputs["Rotation"].default_value[2] = turn / 57.2958; L(co, where.inputs["Vector"])

    def picture(channel, colour=False):
        n = N.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(os.path.join(d, f"{stem}_{channel}.png"), check_existing=True); n.image.colorspace_settings.name = "sRGB" if colour else "Non-Color"; n.interpolation = "Cubic"; L(where.outputs[0], n.inputs[0]); return n.outputs[0]

    L(picture("albedo", True), b.inputs["Base Color"]); L(picture("roughness"), b.inputs["Roughness"]); L(picture("metallic"), b.inputs["Metallic"])
    b.inputs["Specular IOR Level"].default_value = .35; b.inputs["Subsurface Weight"].default_value = soft; b.inputs["Subsurface Radius"].default_value = (.012, .006, .004); b.inputs["Subsurface Scale"].default_value = 1.
    h = N.new("ShaderNodeDisplacement"); h.inputs["Midlevel"].default_value = 1.; h.inputs["Scale"].default_value = info["depth"] * across * deep; L(picture("height"), h.inputs["Height"]); L(h.outputs[0], out.inputs["Displacement"]); m.displacement_method = "BOTH"; return m


def ground(name, size=8., points=2200, **more):
    """A floor of it. Its highest spots are the floor itself, everything else lies lower."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=points, y_subdivisions=points, size=size); o = bpy.context.object; o.name = os.path.basename(name); o.data.shade_smooth(); o.data.materials.append(material(name, **more)); return o
