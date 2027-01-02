# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The camera on the little set. The pub counts as a model at a sixth of its size, so a camera stands a hand away from it and only a part of the room is sharp, as in every photograph of a real miniature. Lamps glow a little into the picture, and a trace of grain stays."""
import bpy

MODEL = 6.                                                                   # one metre of pub is a sixth of a metre of wood


def careful(samples):
    """Enough light paths that the small cuts in the wood stay; what noise is left is smoothed by a third less than it could be."""
    s = bpy.context.scene; c = s.cycles; s.render.engine = "CYCLES"; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .006 if samples > 250 else .015; c.use_denoising = True; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "ACCURATE"; c.max_bounces = 10; c.diffuse_bounces = c.glossy_bounces = 5; c.transmission_bounces = 10; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 6; c.caustics_reflective = c.caustics_refractive = False; s.render.use_persistent_data = True


def finish(grain=.22, glow=.10):
    s = bpy.context.scene; s.view_layers[0].cycles.denoising_store_passes = True; g = bpy.data.node_groups.new("lens", "CompositorNodeTree"); g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); N, L = g.nodes, g.links.new; r = N.new("CompositorNodeRLayers"); r.scene = s; at = r.outputs["Image"]; raw = r.outputs.get("Noisy Image")
    if raw: m = N.new("ShaderNodeMix"); m.data_type = "RGBA"; m.inputs[0].default_value = grain; L(at, m.inputs[6]); L(raw, m.inputs[7]); at = m.outputs[2]
    b = N.new("CompositorNodeGlare"); b.inputs["Type"].default_value = "Bloom"; b.inputs["Quality"].default_value = "High"; b.inputs["Threshold"].default_value = 1.2; b.inputs["Smoothness"].default_value = .6; b.inputs["Clamp"].default_value = True; b.inputs["Maximum"].default_value = 14.; b.inputs["Strength"].default_value = glow; b.inputs["Size"].default_value = .55; L(at, b.inputs["Image"]); L(b.outputs["Image"], N.new("NodeGroupOutput").inputs[0]); s.compositing_node_group = g; s.render.use_compositing = True


def focus(camera, far, stop=11.):
    """far: metres to what has to be sharp. None: everything is sharp."""
    d = camera.dof; d.use_dof = far is not None
    if far: d.focus_distance = far; d.aperture_fstop = stop / MODEL; d.aperture_blades = 0; d.aperture_ratio = 1.
