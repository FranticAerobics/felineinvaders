# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The time of day. at("evening") switches on what burns then and puts the right sky over London.

A lamp says when it burns: o["when"] = "evening day night house"; one that says nothing always does.
"""
import math, os
import bpy

SKY = dict(day=((.60, .74, .95), (.95, .95, .92), 2.2), evening=((.022, .045, .12), (.20, .12, .13), .45), night=((.010, .018, .045), (.05, .045, .05), .35), house=((.50, .50, .50), (.62, .60, .57), .55))
EXPOSURE = dict(day=.0, evening=1.45, night=1.3, house=.0)


def strokes():
    """The backdrop as the painter left it: a few thousand strokes of a wide, rather dry brush, mostly across. Red: how far a stroke missed the colour that belongs there. Green: the furrows of the bristles. It hangs flat behind the house, so the strokes run straight."""
    im = bpy.data.images.get("painted sky")
    if im: return im
    import numpy as np
    W, H = 4096, 2048; rnd = np.random.default_rng(11); R = np.full((H, W), .5, np.float32); G = np.full((H, W), .5, np.float32)
    for n in range(5200):
        big = 1. if n < 1900 else .62; L_, w = rnd.uniform(300, 860) * big, rnd.uniform(44, 92) * big; cx, cy = rnd.uniform(-200, W + 200), rnd.uniform(-60, H + 60); a = rnd.normal(0, .13); bow = rnd.normal(0, .05) * L_; x0, x1 = int(max(0, cx - L_ * .55)), int(min(W, cx + L_ * .55)); span = int(w * .6 + abs(bow) + abs(math.sin(a)) * L_ * .55 + 4); y0, y1 = int(max(0, cy - span)), int(min(H, cy + span))
        if x1 - x0 < 4 or y1 - y0 < 4: continue
        X, Y = np.meshgrid(np.arange(x0, x1, dtype=np.float32) - cx, np.arange(y0, y1, dtype=np.float32) - cy); u = (X * math.cos(a) + Y * math.sin(a)) / L_; v = (Y * math.cos(a) - X * math.sin(a) - bow * (1 - (2 * u) ** 2)) / w; hair = rnd.normal(0, 1, 42); hair = np.convolve(hair, (.25, .5, .25), "same"); f = np.interp((v + .5) * 41, np.arange(42), hair); ends = np.abs(u) * 2 + .10 * f * np.sign(u) * .9; on = np.clip((.50 - np.abs(v)) * w / 2.5, 0, 1) * np.clip((.97 - ends) * L_ / 26, 0, 1); dry = np.clip((f + 1.35 - 1.5 * np.clip(u + .15, 0, 1)) * 2.2, 0, 1); on = on * (.35 + .65 * dry) * .90
        R[y0:y1, x0:x1] += on * (np.float32(.5 + rnd.normal(0, .115)) - R[y0:y1, x0:x1]); G[y0:y1, x0:x1] += on * (np.clip(.5 + .17 * f + rnd.normal(0, .05), 0, 1).astype(np.float32) - G[y0:y1, x0:x1])
    P = np.stack([R, G, np.zeros_like(R), np.ones_like(R)], -1); im = bpy.data.images.new("painted sky", W, H, is_data=True); im.pixels.foreach_set(np.clip(P, 0, 1).ravel()); im.update(); im.pack(); im.use_fake_user = True; return im


def at(when):
    s = bpy.context.scene; w = bpy.data.worlds.get("sky") or bpy.data.worlds.new("sky"); s.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new; up, down, power = SKY[when]
    c, x, r, b, o = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValToRGB"), N.new("ShaderNodeBackground"), N.new("ShaderNodeOutputWorld"); L(c.outputs["Generated"], x.inputs[0])
    def ma(op, *v):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, q in enumerate(v): (L(q, n.inputs[i]) if hasattr(q, "links") else setattr(n.inputs[i], "default_value", q))
        return n.outputs[0]
    i, uv, rg = N.new("ShaderNodeTexImage"), N.new("ShaderNodeCombineXYZ"), N.new("ShaderNodeSeparateColor"); i.image = strokes(); off_ = ma("ADD", ma("ABSOLUTE", x.outputs[1]), .35); L(ma("ADD", ma("DIVIDE", ma("DIVIDE", x.outputs[0], off_), 3.2), .5), uv.inputs[0]); L(ma("DIVIDE", ma("DIVIDE", x.outputs[2], off_), 1.6), uv.inputs[1]); L(uv.outputs[0], i.inputs[0]); L(i.outputs[0], rg.inputs[0]); L(ma("ADD", x.outputs[2], ma("MULTIPLY", ma("SUBTRACT", rg.outputs[0], .5), .62)), r.inputs[0])      # the sky is a painted cloth: a wide brush, drawn across
    e = r.color_ramp.elements; e[0].color = (*down, 1); e[1].color = (*up, 1); e[1].position = .6; L(r.outputs[0], b.inputs[0]); L(ma("MULTIPLY", ma("ADD", ma("MULTIPLY", rg.outputs[1], .70), .65), power), b.inputs[1]); L(b.outputs[0], o.inputs[0]); s.view_settings.exposure = EXPOSURE[when]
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
