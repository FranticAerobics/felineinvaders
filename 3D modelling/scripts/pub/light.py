# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The time of day. at("evening") switches on what burns then and puts the right sky over London.

A lamp says when it burns: o["when"] = "evening day night house"; one that says nothing always does.
"""
import math, os
import bpy

SKY = dict(day=((.60, .74, .95), (.95, .95, .92), 2.2), evening=((.022, .045, .12), (.20, .12, .13), .45), night=((.010, .018, .045), (.05, .045, .05), .35), house=((.50, .50, .50), (.62, .60, .57), .55))
EXPOSURE = dict(day=.0, evening=1.45, night=1.3, house=.0)


def at(when):
    s = bpy.context.scene; w = bpy.data.worlds.get("sky") or bpy.data.worlds.new("sky"); s.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new; up, down, power = SKY[when]
    c, x, r, b, o = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValToRGB"), N.new("ShaderNodeBackground"), N.new("ShaderNodeOutputWorld"); L(c.outputs["Generated"], x.inputs[0]); v, t, q = N.new("ShaderNodeVectorMath"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeMath"); v.operation = "MULTIPLY"; v.inputs[1].default_value = (2.2, 2.2, 17.); L(c.outputs["Generated"], v.inputs[0]); L(v.outputs[0], t.inputs["Vector"]); t.inputs["Scale"].default_value = 2.1; t.inputs["Detail"].default_value = 7.; t.inputs["Roughness"].default_value = .68; t.inputs["Distortion"].default_value = .5; q.operation = "MULTIPLY_ADD"; q.inputs[1].default_value = .34; L(t.outputs[0], q.inputs[0]); q2 = N.new("ShaderNodeMath"); q2.operation = "ADD"; q2.inputs[1].default_value = -.17; L(x.outputs[2], q2.inputs[0]); L(q2.outputs[0], q.inputs[2]); L(q.outputs[0], r.inputs[0])      # the sky is a painted cloth: a wide brush, drawn across
    e = r.color_ramp.elements; e[0].color = (*down, 1); e[1].color = (*up, 1); e[1].position = .6; L(r.outputs[0], b.inputs[0]); b.inputs[1].default_value = power; L(b.outputs[0], o.inputs[0]); s.view_settings.exposure = EXPOSURE[when]
    for ob in bpy.data.objects:
        if "when" in ob: ob.hide_render = when not in ob["when"].split()
    if "sun over the model" not in bpy.data.objects:
        import kit as k
        k.room("lights"); k.lamp("sun over the model", "SUN", k.aim((14, -12, 16), (4, 6, 0)), 2.6, (1, .93, .82), .12, tag="house")
        k.lamp("sun over London", "SUN", k.aim((9, -14, 13), (4, 4, 3)), 4.2, (1, .90, .76), .02, tag="day")
    for ob in bpy.data.objects:
        if "when" in ob: ob.hide_render = when not in ob["when"].split()
    if when == "house":                                                     # the background of the cutaway is plain paper
        p = N.new("ShaderNodeLightPath"); b2, m = N.new("ShaderNodeBackground"), N.new("ShaderNodeMixShader"); b2.inputs[0].default_value = (.86, .84, .78, 1); b2.inputs[1].default_value = 1.; L(p.outputs["Is Camera Ray"], m.inputs[0]); L(b.outputs[0], m.inputs[1]); L(b2.outputs[0], m.inputs[2]); L(m.outputs[0], o.inputs[0])


def sun_inside(power=25.5):
    """Morning sun on the bedroom floors. The houses across the street stand in its way, so it has a lamp of its own that does not see them, and that lights nothing but the rooms upstairs."""
    import numpy as np, kit as k
    from mathutils import Vector
    from plan import Z, W, HOUSE
    k.room("lights"); one = k.lamp("sun in the bedrooms", "SUN", k.aim((4.5, -10, 7.5), (0, 0, 0)), power, (1, .90, .74), .012, tag="day"); street, rooms = bpy.data.collections.new("the street, for the sun"), bpy.data.collections.new("upstairs, for the sun"); bpy.context.view_layer.update()
    def add(c, o):
        for q in (o, *(o.instance_collection.all_objects if o.type == "EMPTY" and o.instance_collection else ())):
            if q.type != "LIGHT" and q.name not in c.objects: c.objects.link(q)
    for c in bpy.context.scene.collection.children_recursive:
        for o in c.objects:
            if o.type not in ("MESH", "EMPTY"): continue
            if c.name.startswith("street"): add(street, o); continue
            m = sum((o.matrix_world @ Vector(q) for q in o.bound_box), Vector()) / 8 if o.type == "MESH" else o.matrix_world.translation
            if m.z > Z["rooms"] - .25 and -.06 < m.y < HOUSE and 0 < m.x < W and not c.name.startswith(("outside", "roof")): add(rooms, o)
    for q in street.collection_objects: q.light_linking.link_state = "EXCLUDE"
    one.light_linking.receiver_collection, one.light_linking.blocker_collection = rooms, street


def pictures():
    """The posters and screens live next to this repo's pub, wherever the Blender file was copied to."""
    home = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../models/pub/pictures")); lost = []
    for im in bpy.data.images:
        if im.source != "FILE" or im.packed_file or os.path.exists(bpy.path.abspath(im.filepath)): continue
        p = os.path.join(home, os.path.basename(im.filepath.replace("\\", "/")))
        if os.path.exists(p): im.filepath = p; im.reload()
        else: lost.append(im.filepath)
    if lost: raise SystemExit("PUB pictures missing: " + ", ".join(lost))
