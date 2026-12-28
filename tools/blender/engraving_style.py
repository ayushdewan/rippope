"""Shared Blender 5.3.1 Cycles + Freestyle Hand-Colored Copperplate Engraving Engine.

Implements the 18th/19th-century hand-colored copperplate engraving aesthetic:
  - Warm aged ivory-parchment daylight sky (`#EDE4D2` -> `#E3D7BF`)
  - Crisp sepia-charcoal Freestyle ink linework (`(0.10, 0.075, 0.055)`) with
    calligraphic nib modulation & distance tapering
  - Hand-tinted watercolor washes with matte laid-paper roughness (`0.84-0.94`)
    and Ambient-Occlusion-driven diagonal copperplate cross-hatching
  - Warm directional daylight sun + soft parchment fill + optional cutaway bay
    interior fills so every basement alcove & prop reads clearly

CRITICAL BLENDER 5.3.1 COMPATIBILITY RULES:
  - NEVER call `bpy.ops.wm.read_factory_settings()`
  - NEVER set `mesh.use_auto_smooth` (removed in Blender 4.1+)
  - NEVER create `ShaderNodeTexMusgrave` (removed in Blender 4.1+)
  - Principled BSDF sockets: "Base Color", "Metallic", "Roughness",
    "Specular IOR Level", "Coat Weight", "Transmission Weight",
    "Emission Color", "Emission Strength", "Alpha", "Normal"
  - `ShaderNodeMix` (`data_type='RGBA'`) uses indexed sockets:
    Factor = `inputs[0]`, Color A = `inputs[6]`, Color B = `inputs[7]`,
    Result = `outputs[2]` (never ambiguous string keys `"A"`/`"B"`!).

Safe to import from plain Python 3 for syntax/import inspection as well as
inside Blender (`bpy`).
"""

from __future__ import annotations

import math
from typing import Dict, Optional, Tuple

# ---------------------------------------------------------------------------
# Color helpers (sRGB <-> Linear)
# ---------------------------------------------------------------------------
INK_SEPIA_RGB: Tuple[float, float, float] = (0.10, 0.075, 0.055)
INK_SEPIA_LINEAR: Tuple[float, float, float] = (0.010, 0.0067, 0.0044)
PARCHMENT_SKY_TOP_HEX = "#EDE4D2"
PARCHMENT_SKY_HORIZON_HEX = "#E3D7BF"


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear_rgb(hex_str: str) -> Tuple[float, float, float]:
    h = hex_str.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b))


def srgb_tuple_to_linear(rgb: Tuple[float, float, float]) -> Tuple[float, float, float]:
    return (srgb_to_linear(rgb[0]), srgb_to_linear(rgb[1]), srgb_to_linear(rgb[2]))


# ---------------------------------------------------------------------------
# Shader node graph utilities (Blender 5.3.1 safe)
# ---------------------------------------------------------------------------
def _mix_rgba(nt, blend_type: str = "MIX", clamp_result: bool = True, clamp_factor: bool = True):
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type = "RGBA"
    node.blend_type = blend_type
    node.clamp_result = clamp_result
    node.clamp_factor = clamp_factor
    return node


def _math(nt, operation: str, clamp: bool = False):
    node = nt.nodes.new("ShaderNodeMath")
    node.operation = operation
    node.use_clamp = clamp
    return node


def _link_only(obj, coll) -> None:
    for existing in list(obj.users_collection):
        existing.objects.unlink(obj)
    coll.objects.link(obj)


# ---------------------------------------------------------------------------
# 1. Cycles + Freestyle Copperplate Configuration
# ---------------------------------------------------------------------------
def set_ink_thickness(px: float) -> None:
    """Change the width of the ink lines that `configure_engraving_cycles` set up."""
    import bpy

    bpy.context.scene.render.line_thickness = px
    style = bpy.context.view_layer.freestyle_settings.linesets["CopperplateInk"].linestyle
    style.thickness = px
    mods = style.thickness_modifiers
    mods["BurinCalligraphy"].thickness_min = max(0.45, px * 0.62)
    mods["BurinCalligraphy"].thickness_max = px * 1.28
    mods["SkylineDistanceFade"].value_min = px * 1.05
    mods["SkylineDistanceFade"].value_max = max(0.45, px * 0.56)
    mods["HandInkNoise"].amplitude = px * 0.14


def configure_engraving_cycles(
    samples: int = 48,
    res_x: int = 1600,
    res_y: int = 1000,
    transparent: bool = False,
    freestyle_thickness: float = 1.15,
) -> None:
    """Configure Cycles (Metal GPU + OIDN) + Blender Freestyle copperplate ink."""
    import bpy

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"

    # Prefer Apple Silicon Metal GPU when available; gracefully fall back to CPU.
    gpu_enabled = False
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for dev in prefs.devices:
            if dev.type == "METAL":
                dev.use = True
                gpu_enabled = True
            else:
                dev.use = False
    except Exception:
        gpu_enabled = False

    scene.cycles.device = "GPU" if gpu_enabled else "CPU"
    scene.cycles.samples = int(samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass

    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.sample_clamp_indirect = 8.0

    scene.render.resolution_x = int(res_x)
    scene.render.resolution_y = int(res_y)
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = bool(transparent)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    scene.render.image_settings.color_depth = "8"

    # Clean bright color management so warm parchment stays #EAE1CE (never dark/muddy)
    scene.display_settings.display_device = "sRGB"
    scene.view_settings.view_transform = "Standard"
    try:
        scene.view_settings.look = "None"
    except Exception:
        pass
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    # --- Blender Freestyle Copperplate Sepia-Charcoal Ink ---
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = float(freestyle_thickness)

    view_layer = bpy.context.view_layer
    view_layer.use_freestyle = True
    fs = view_layer.freestyle_settings
    fs.mode = "EDITOR"
    fs.crease_angle = math.radians(132.0)
    fs.use_culling = True

    while len(fs.linesets) > 0:
        fs.linesets.remove(fs.linesets[0])

    ls = fs.linesets.new("CopperplateInk")
    ls.show_render = True
    ls.visibility = "VISIBLE"
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_contour = True
    ls.select_external_contour = True
    ls.select_edge_mark = True
    ls.select_material_boundary = True
    ls.select_suggestive_contour = False
    ls.select_ridge_valley = False

    # Crowds, rigging and other hair-fine detail keep their wash but take no outline, which would blot them out.
    # Builders put it into a top-level collection of this name before the render is configured.
    fine = bpy.data.collections.get("NoInk")
    if fine is not None:
        ls.select_by_collection = True
        ls.collection = fine
        ls.collection_negation = "EXCLUSIVE"

    style = ls.linestyle
    style.color = INK_SEPIA_RGB
    style.alpha = 0.94
    style.thickness = float(freestyle_thickness)
    style.thickness_position = "CENTER"
    style.caps = "ROUND"
    style.chaining = "PLAIN"
    style.use_same_object = False

    # Clear pre-existing modifiers if any
    for m in list(style.thickness_modifiers):
        style.thickness_modifiers.remove(m)

    # Calligraphic burin nib modulation (thicker on downstrokes, finer on hairlines)
    m_cal = style.thickness_modifiers.new(name="BurinCalligraphy", type="CALLIGRAPHY")
    m_cal.orientation = math.radians(58.0)
    m_cal.thickness_min = max(0.45, freestyle_thickness * 0.62)
    m_cal.thickness_max = freestyle_thickness * 1.28
    m_cal.blend = "MIX"
    m_cal.influence = 0.65

    # Gentle distance tapering so far skyline spires stay crisp and fine
    m_dist = style.thickness_modifiers.new(name="SkylineDistanceFade", type="DISTANCE_FROM_CAMERA")
    m_dist.mapping = "LINEAR"
    m_dist.range_min = 12.0
    m_dist.range_max = 65.0
    m_dist.value_min = freestyle_thickness * 1.05
    m_dist.value_max = max(0.45, freestyle_thickness * 0.56)
    m_dist.blend = "MIX"
    m_dist.influence = 0.50

    # Subtle hand-engraved micro-variation along strokes
    m_noise = style.thickness_modifiers.new(name="HandInkNoise", type="NOISE")
    m_noise.amplitude = freestyle_thickness * 0.14
    m_noise.period = 14.0
    m_noise.seed = 1842
    m_noise.blend = "ADD"
    m_noise.influence = 0.45


# ---------------------------------------------------------------------------
# 2. Warm Aged Ivory-Parchment World Sky
# ---------------------------------------------------------------------------
def setup_engraving_world(transparent: bool = False) -> None:
    """Configure warm ivory-parchment daylight world (#EDE4D2 -> #E3D7BF, strength 0.85)."""
    import bpy

    scene = bpy.context.scene
    scene.render.film_transparent = bool(transparent)

    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("EngravingParchmentSky")
        scene.world = world
    world.use_nodes = True

    nt = world.node_tree
    nt.nodes.clear()

    n_out = nt.nodes.new("ShaderNodeOutputWorld")
    n_lp = nt.nodes.new("ShaderNodeLightPath")
    n_mix = nt.nodes.new("ShaderNodeMixShader")

    n_tex = nt.nodes.new("ShaderNodeTexCoord")
    n_sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    n_ramp = nt.nodes.new("ShaderNodeValToRGB")

    horizon_lin = hex_to_linear_rgb(PARCHMENT_SKY_HORIZON_HEX)
    zenith_lin = hex_to_linear_rgb(PARCHMENT_SKY_TOP_HEX)

    n_ramp.color_ramp.elements[0].position = 0.02
    n_ramp.color_ramp.elements[0].color = (*horizon_lin, 1.0)
    n_ramp.color_ramp.elements[1].position = 0.45
    n_ramp.color_ramp.elements[1].color = (*zenith_lin, 1.0)

    # Camera background sees crisp parchment sky (#EDE4D2 -> #E3D7BF)
    n_bg_cam = nt.nodes.new("ShaderNodeBackground")
    n_bg_cam.inputs["Strength"].default_value = 0.96

    # Lighting rays get warm soft parchment skylight at strength 0.85
    n_bg_lit = nt.nodes.new("ShaderNodeBackground")
    n_bg_lit.inputs["Color"].default_value = (*zenith_lin, 1.0)
    n_bg_lit.inputs["Strength"].default_value = 0.85

    nt.links.new(n_tex.outputs["Generated"], n_sep.inputs["Vector"])
    nt.links.new(n_sep.outputs["Z"], n_ramp.inputs["Fac"])
    nt.links.new(n_ramp.outputs["Color"], n_bg_cam.inputs["Color"])

    nt.links.new(n_lp.outputs["Is Camera Ray"], n_mix.inputs["Fac"])
    nt.links.new(n_bg_lit.outputs["Background"], n_mix.inputs[1])
    nt.links.new(n_bg_cam.outputs["Background"], n_mix.inputs[2])
    nt.links.new(n_mix.outputs["Shader"], n_out.inputs["Surface"])


# ---------------------------------------------------------------------------
# 3. Daylight Sun + Parchment Fill + Cutaway Interior Bay Fills
# ---------------------------------------------------------------------------
def _aim_at(obj, target: Tuple[float, float, float]) -> None:
    from mathutils import Vector

    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def setup_engraving_daylight(rig_coll, is_cutaway: bool = False) -> Dict[str, object]:
    """Create crisp copperplate engraving daylight sun + parchment fill rig."""
    import bpy
    from mathutils import Vector

    lights: Dict[str, object] = {}

    # 1. Warm upper-left directional daylight sun (casts crisp architectural shadows)
    sun_data = bpy.data.lights.new("Engraving_KeySun", type="SUN")
    sun_data.energy = 2.65 if is_cutaway else 3.15
    sun_data.color = (1.0, 0.945, 0.855)
    sun_data.angle = math.radians(3.2 if not is_cutaway else 4.5)
    sun_obj = bpy.data.objects.new("Engraving_KeySun", sun_data)
    sun_obj.location = Vector((-18.0, -14.0, 22.0) if not is_cutaway else (-12.0, -16.0, 14.0))
    _aim_at(sun_obj, (0.0, 0.0, -2.0 if is_cutaway else 0.5))
    _link_only(sun_obj, rig_coll)
    lights["sun_key"] = sun_obj

    # 2. Soft parchment sky fill from upper-right-front so shadows never crush black
    fill_data = bpy.data.lights.new("Engraving_ParchmentFill", type="AREA")
    fill_data.shape = "RECTANGLE"
    fill_data.size = 18.0 if is_cutaway else 36.0
    fill_data.size_y = 12.0 if is_cutaway else 22.0
    fill_data.energy = 260.0 if is_cutaway else 950.0
    fill_data.color = (0.96, 0.94, 0.90)
    fill_obj = bpy.data.objects.new("Engraving_ParchmentFill", fill_data)
    fill_obj.location = Vector((12.0, -18.0, 10.0) if is_cutaway else (22.0, -24.0, 18.0))
    _aim_at(fill_obj, (0.0, 0.0, -2.2 if is_cutaway else 0.0))
    _link_only(fill_obj, rig_coll)
    lights["parchment_fill"] = fill_obj

    # 3. Gentle warm horizon rim sun to trace domes, spires, and chimneys
    if not is_cutaway:
        rim_data = bpy.data.lights.new("Engraving_SkylineRim", type="SUN")
        rim_data.energy = 0.65
        rim_data.color = (0.98, 0.92, 0.82)
        rim_data.angle = math.radians(8.0)
        rim_obj = bpy.data.objects.new("Engraving_SkylineRim", rim_data)
        rim_obj.location = Vector((16.0, 22.0, 14.0))
        _aim_at(rim_obj, (0.0, 0.0, 0.0))
        _link_only(rim_obj, rig_coll)
        lights["skyline_rim"] = rim_obj
    else:
        # Cutaway interior bay fills: gentle warm sepia-amber fills aimed cleanly into
        # Slot 0 (Z=0.0), Slot 1 (Z=-3.4), and Slot 2 (Z=-6.8) so every alcove & prop reads clearly.
        bay_specs = [
            ("Engraving_BayFill_Z0", (0.0, -5.8,  1.35), (0.0, 0.6,  1.05), 115.0, (1.00, 0.94, 0.84)),
            ("Engraving_BayFill_Z1", (0.0, -5.8, -1.90), (0.0, 0.6, -2.05), 145.0, (1.00, 0.90, 0.76)),
            ("Engraving_BayFill_Z2", (0.0, -5.8, -5.30), (0.0, 0.6, -5.45), 145.0, (0.99, 0.87, 0.72)),
        ]
        for bname, loc, tgt, energy, col in bay_specs:
            ldata = bpy.data.lights.new(bname, type="AREA")
            ldata.shape = "RECTANGLE"
            ldata.size = 11.0
            ldata.size_y = 2.4
            ldata.energy = energy
            ldata.color = col
            try:
                ldata.spread = math.radians(105.0)
            except Exception:
                pass
            lobj = bpy.data.objects.new(bname, ldata)
            lobj.location = Vector(loc)
            _aim_at(lobj, tgt)
            _link_only(lobj, rig_coll)
            lights[bname] = lobj

    return lights


# ---------------------------------------------------------------------------
# 4. Shared Hand-Colored Copperplate Material Library
# ---------------------------------------------------------------------------
def make_engraved_material(
    name: str,
    base_rgb: Tuple[float, float, float],
    hatch_scale: float = 16.0,
    roughness: float = 0.88,
    metallic: float = 0.0,
    emission_rgb: Optional[Tuple[float, float, float]] = None,
    emission_strength: float = 0.0,
    *,
    hatch_strength: float = 0.42,
    watercolor_var: float = 0.16,
    bump_strength: float = 0.07,
    specular_ior_level: float = 0.16,
    transmission: float = 0.0,
    alpha: float = 1.0,
    horizontal_hatch: bool = False,
    ink_rgb: Tuple[float, float, float] = INK_SEPIA_LINEAR,
    reuse: bool = True,
):
    """Build a hand-colored copperplate engraving Principled BSDF material.

    Args:
        name: Unique Blender material datablock name.
        base_rgb: Linear RGB tuple `(r, g, b)` for the hand-tinted watercolor wash.
        hatch_scale: Object-space spatial frequency for copperplate hatching lines.
        roughness: Matte paper surface roughness (typically 0.84-0.94).
        metallic: Metallic weight (0.0 for matte washes, 0.25-0.65 for aged brass/iron).
        emission_rgb: Optional linear RGB for subtle gaslamp/window glow.
        emission_strength: Emission intensity (0.0 for matte surfaces).
        hatch_strength: Max sepia cross-hatching darkening in AO shadows/recesses.
        watercolor_var: Subtle pigment wash unevenness amplitude.
        bump_strength: Subtle laid-paper + burin line micro-relief.
        specular_ior_level: Blender 5.3.1 `Specular IOR Level` socket value.
        transmission: Blender 5.3.1 `Transmission Weight` socket value (for glass).
        alpha: Surface opacity.
        horizontal_hatch: Use horizontal wave lines (ideal for Thames water & sky-facing domes).
        ink_rgb: Linear RGB of copperplate sepia ink.
        reuse: If True and a material with `name` already exists, return it directly.
    """
    import bpy

    if reuse and name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    # Object-space coordinates so hatching stays uniform across scales without UVs
    n_tc = nt.nodes.new("ShaderNodeTexCoord")

    # --- A. Subtle Hand-Brushed Watercolor Wash Variation ---
    n_wash_noise = nt.nodes.new("ShaderNodeTexNoise")
    n_wash_noise.inputs["Scale"].default_value = 2.6
    n_wash_noise.inputs["Detail"].default_value = 5.0
    n_wash_noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(n_tc.outputs["Object"], n_wash_noise.inputs["Vector"])

    r, g, b = base_rgb
    hi_tint = (
        min(1.0, r * (1.0 + watercolor_var * 0.85) + 0.012),
        min(1.0, g * (1.0 + watercolor_var * 0.80) + 0.010),
        min(1.0, b * (1.0 + watercolor_var * 0.70) + 0.006),
        1.0,
    )
    lo_tint = (
        max(0.0, r * (1.0 - watercolor_var)),
        max(0.0, g * (1.0 - watercolor_var * 1.05)),
        max(0.0, b * (1.0 - watercolor_var * 1.10)),
        1.0,
    )
    n_wash_mix = _mix_rgba(nt, "MIX")
    n_wash_mix.inputs[6].default_value = lo_tint
    n_wash_mix.inputs[7].default_value = hi_tint
    nt.links.new(n_wash_noise.outputs["Fac"], n_wash_mix.inputs[0])

    # --- B. Ambient Occlusion-Driven Copperplate Cross-Hatching ---
    n_ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    n_ao.samples = 8
    n_ao.inputs["Distance"].default_value = 2.2

    # Invert AO -> shadow_depth (0 in open light, 1 in deep corners)
    n_inv_ao = _math(nt, "SUBTRACT", clamp=True)
    n_inv_ao.inputs[0].default_value = 1.0
    nt.links.new(n_ao.outputs["AO"], n_inv_ao.inputs[1])

    # Primary parallel burin hatch lines
    n_w1 = nt.nodes.new("ShaderNodeTexWave")
    n_w1.wave_type = "BANDS"
    n_w1.bands_direction = "Y" if horizontal_hatch else "DIAGONAL"
    n_w1.wave_profile = "SAW"
    n_w1.inputs["Scale"].default_value = float(hatch_scale)
    n_w1.inputs["Distortion"].default_value = 0.45 if not horizontal_hatch else 1.8
    n_w1.inputs["Detail"].default_value = 2.0
    n_w1.inputs["Detail Scale"].default_value = 1.5
    nt.links.new(n_tc.outputs["Object"], n_w1.inputs["Vector"])

    n_r1 = nt.nodes.new("ShaderNodeValToRGB")
    n_r1.color_ramp.elements[0].position = 0.0
    n_r1.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)   # crisp ink stroke
    n_r1.color_ramp.elements[1].position = 0.28
    n_r1.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)   # paper gap
    nt.links.new(n_w1.outputs["Fac"], n_r1.inputs["Fac"])

    # Secondary counter-diagonal cross-hatch lines (for deeper recesses)
    n_map2 = nt.nodes.new("ShaderNodeMapping")
    n_map2.inputs["Rotation"].default_value = (
        math.radians(12.0),
        math.radians(-18.0),
        math.radians(68.0),
    )
    nt.links.new(n_tc.outputs["Object"], n_map2.inputs["Vector"])

    n_w2 = nt.nodes.new("ShaderNodeTexWave")
    n_w2.wave_type = "BANDS"
    n_w2.bands_direction = "Y" if horizontal_hatch else "DIAGONAL"
    n_w2.wave_profile = "SAW"
    n_w2.inputs["Scale"].default_value = float(hatch_scale) * 1.14
    n_w2.inputs["Distortion"].default_value = 0.45
    n_w2.inputs["Detail"].default_value = 1.5
    nt.links.new(n_map2.outputs["Vector"], n_w2.inputs["Vector"])

    n_r2 = nt.nodes.new("ShaderNodeValToRGB")
    n_r2.color_ramp.elements[0].position = 0.0
    n_r2.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    n_r2.color_ramp.elements[1].position = 0.20
    n_r2.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(n_w2.outputs["Fac"], n_r2.inputs["Fac"])

    # Primary hatch weight: subtle 0.26 even on open surfaces + stronger in AO recesses
    n_ao_p = _math(nt, "MULTIPLY_ADD", clamp=True)
    n_ao_p.inputs[1].default_value = 0.85
    n_ao_p.inputs[2].default_value = 0.26
    nt.links.new(n_inv_ao.outputs["Value"], n_ao_p.inputs[0])

    n_h1 = _math(nt, "MULTIPLY", clamp=True)
    nt.links.new(n_r1.outputs["Color"], n_h1.inputs[0])
    nt.links.new(n_ao_p.outputs["Value"], n_h1.inputs[1])

    # Cross-hatch weight: ramps up strongly in deeper AO crevices (> 0.28)
    n_ao_x = _math(nt, "SUBTRACT", clamp=True)
    n_ao_x.inputs[1].default_value = 0.22
    nt.links.new(n_inv_ao.outputs["Value"], n_ao_x.inputs[0])

    n_ao_x2 = _math(nt, "MULTIPLY", clamp=True)
    n_ao_x2.inputs[1].default_value = 1.25
    nt.links.new(n_ao_x.outputs["Value"], n_ao_x2.inputs[0])

    n_h2 = _math(nt, "MULTIPLY", clamp=True)
    nt.links.new(n_r2.outputs["Color"], n_h2.inputs[0])
    nt.links.new(n_ao_x2.outputs["Value"], n_h2.inputs[1])

    # Combine primary + cross hatch, then scale by hatch_strength
    n_h_max = _math(nt, "MAXIMUM", clamp=True)
    nt.links.new(n_h1.outputs["Value"], n_h_max.inputs[0])
    nt.links.new(n_h2.outputs["Value"], n_h_max.inputs[1])

    n_h_scaled = _math(nt, "MULTIPLY", clamp=True)
    n_h_scaled.inputs[1].default_value = float(hatch_strength)
    nt.links.new(n_h_max.outputs["Value"], n_h_scaled.inputs[0])

    # Blend subtle sepia AO shading into base watercolor first, then ink hatch strokes
    n_ao_wash = _mix_rgba(nt, "MIX")
    n_ao_shade_fac = _math(nt, "MULTIPLY", clamp=True)
    n_ao_shade_fac.inputs[1].default_value = 0.32
    nt.links.new(n_inv_ao.outputs["Value"], n_ao_shade_fac.inputs[0])
    nt.links.new(n_ao_shade_fac.outputs["Value"], n_ao_wash.inputs[0])
    nt.links.new(n_wash_mix.outputs[2], n_ao_wash.inputs[6])
    n_ao_wash.inputs[7].default_value = (
        r * 0.42 + ink_rgb[0] * 0.58,
        g * 0.42 + ink_rgb[1] * 0.58,
        b * 0.42 + ink_rgb[2] * 0.58,
        1.0,
    )

    n_final_col = _mix_rgba(nt, "MIX")
    nt.links.new(n_h_scaled.outputs["Value"], n_final_col.inputs[0])
    nt.links.new(n_ao_wash.outputs[2], n_final_col.inputs[6])
    n_final_col.inputs[7].default_value = (*ink_rgb, 1.0)

    # --- C. Laid-Paper Tooth + Engraved Groove Micro-Bump ---
    if bump_strength > 0.0:
        n_grain = nt.nodes.new("ShaderNodeTexNoise")
        n_grain.inputs["Scale"].default_value = 85.0
        n_grain.inputs["Detail"].default_value = 4.0
        nt.links.new(n_tc.outputs["Object"], n_grain.inputs["Vector"])

        n_b_mix = _math(nt, "MULTIPLY_ADD", clamp=True)
        n_b_mix.inputs[1].default_value = 0.55
        nt.links.new(n_grain.outputs["Fac"], n_b_mix.inputs[0])
        nt.links.new(n_h_max.outputs["Value"], n_b_mix.inputs[2])

        n_bump = nt.nodes.new("ShaderNodeBump")
        n_bump.inputs["Strength"].default_value = float(bump_strength)
        n_bump.inputs["Distance"].default_value = 0.012
        nt.links.new(n_b_mix.outputs["Value"], n_bump.inputs["Height"])
        nt.links.new(n_bump.outputs["Normal"], n_bsdf.inputs["Normal"])

    # --- D. Wire Principled BSDF (Blender 5.3.1 exact sockets) ---
    nt.links.new(n_final_col.outputs[2], n_bsdf.inputs["Base Color"])
    n_bsdf.inputs["Metallic"].default_value = float(metallic)
    n_bsdf.inputs["Roughness"].default_value = float(roughness)
    if "Specular IOR Level" in n_bsdf.inputs:
        n_bsdf.inputs["Specular IOR Level"].default_value = float(specular_ior_level)
    if "Transmission Weight" in n_bsdf.inputs and transmission > 0.0:
        n_bsdf.inputs["Transmission Weight"].default_value = float(transmission)
    if "Alpha" in n_bsdf.inputs:
        n_bsdf.inputs["Alpha"].default_value = float(alpha)

    if emission_rgb is not None and emission_strength > 0.0:
        if "Emission Color" in n_bsdf.inputs:
            n_bsdf.inputs["Emission Color"].default_value = (*emission_rgb, 1.0)
        if "Emission Strength" in n_bsdf.inputs:
            n_bsdf.inputs["Emission Strength"].default_value = float(emission_strength)

    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# 5. Named Hand-Colored Copperplate Material Helpers (19 canonical presets)
#    All base colors calibrated to match the St. Paul's London engraving reference.
# ---------------------------------------------------------------------------
def mat_limestone(name: str = "Eng_Limestone"):
    return make_engraved_material(
        name, hex_to_linear_rgb("#DCD2BC"), hatch_scale=14.0, roughness=0.91, hatch_strength=0.40
    )


def mat_sandstone(name: str = "Eng_Sandstone"):
    return make_engraved_material(
        name, hex_to_linear_rgb("#CBB084"), hatch_scale=14.0, roughness=0.91, hatch_strength=0.40
    )


def mat_terracotta_brick(name: str = "Eng_TerracottaBrick"):
    return make_engraved_material(
        name, hex_to_linear_rgb("#AD775C"), hatch_scale=16.0, roughness=0.92, hatch_strength=0.42
    )


def mat_red_brick(name: str = "Eng_RedBrick"):
    return make_engraved_material(
        name, hex_to_linear_rgb("#945E4A"), hatch_scale=16.0, roughness=0.92, hatch_strength=0.44
    )


def mat_slate_roof(name: str = "Eng_SlateRoof"):
    return make_engraved_material(
        name, hex_to_linear_rgb("#646D76"), hatch_scale=18.0, roughness=0.89, hatch_strength=0.44
    )


def mat_lead_dome(name: str = "Eng_LeadDome"):
    return make_engraved_material(
        name,
        hex_to_linear_rgb("#737B82"),
        hatch_scale=18.0,
        roughness=0.86,
        metallic=0.14,
        hatch_strength=0.46,
    )


def mat_verdigris_copper(name: str = "Eng_VerdigrisCopper"):
    return make_engraved_material(
        name,
        hex_to_linear_rgb("#728E80"),
        hatch_scale=16.0,
        roughness=0.88,
        metallic=0.12,
        hatch_strength=0.40,
    )


def mat_aged_timber(name: str = "Eng_AgedTimber"):
    return make_engraved_material(
        name, hex_to_linear_rgb("#866B4F"), hatch_scale=18.0, roughness=0.92, hatch_strength=0.44
    )


def mat_burnished_brass(name: str = "Eng_BurnishedBrass"):
    return make_engraved_material(
        name,
        hex_to_linear_rgb("#C4A058"),
        hatch_scale=16.0,
        roughness=0.64,
        metallic=0.52,
        specular_ior_level=0.38,
        hatch_strength=0.32,
    )


def mat_wrought_iron(name: str = "Eng_WroughtIron"):
    return make_engraved_material(
        name,
        hex_to_linear_rgb("#423D3A"),
        hatch_scale=20.0,
        roughness=0.80,
        metallic=0.38,
        specular_ior_level=0.28,
        hatch_strength=0.40,
    )


def mat_engraved_glass(name: str = "Eng_EngravedGlass"):
    return make_engraved_material(
        name,
        hex_to_linear_rgb("#C4D2D6"),
        hatch_scale=18.0,
        roughness=0.38,
        metallic=0.0,
        specular_ior_level=0.45,
        transmission=0.22,
        alpha=0.86,
        hatch_strength=0.28,
        bump_strength=0.02,
    )


def mat_botanical_sage(name: str = "Eng_BotanicalSage"):
    return make_engraved_material(
        name,
        hex_to_linear_rgb("#62755D"),
        hatch_scale=22.0,
        roughness=0.94,
        hatch_strength=0.48,
        watercolor_var=0.22,
    )


def mat_thames_water(name: str = "Eng_ThamesWater"):
    return make_engraved_material(
        name,
        hex_to_linear_rgb("#6F8088"),
        hatch_scale=8.5,
        roughness=0.78,
        metallic=0.0,
        specular_ior_level=0.14,
        hatch_strength=0.46,
        watercolor_var=0.22,
        bump_strength=0.06,
        horizontal_hatch=True,
    )


def mat_cobblestone(name: str = "Eng_Cobblestone"):
    return make_engraved_material(
        name,
        hex_to_linear_rgb("#B3A58E"),
        hatch_scale=15.0,
        roughness=0.93,
        hatch_strength=0.42,
        watercolor_var=0.18,
    )


def mat_furnace_ochre(name: str = "Eng_FurnaceOchre"):
    return make_engraved_material(
        name,
        hex_to_linear_rgb("#C89254"),
        hatch_scale=16.0,
        roughness=0.90,
        hatch_strength=0.40,
    )


def mat_crimson_sienna(name: str = "Eng_CrimsonSienna"):
    return make_engraved_material(
        name,
        hex_to_linear_rgb("#9E4B3E"),
        hatch_scale=16.0,
        roughness=0.91,
        hatch_strength=0.44,
    )


def mat_parchment_cloth(name: str = "Eng_ParchmentCloth"):
    return make_engraved_material(
        name,
        hex_to_linear_rgb("#E7DCC6"),
        hatch_scale=18.0,
        roughness=0.94,
        hatch_strength=0.32,
        watercolor_var=0.10,
    )


def mat_deep_crypt_stone(name: str = "Eng_DeepCryptStone"):
    return make_engraved_material(
        name,
        hex_to_linear_rgb("#78746E"),
        hatch_scale=16.0,
        roughness=0.93,
        hatch_strength=0.48,
        watercolor_var=0.20,
    )


def mat_lantern_glow(name: str = "Eng_LanternGlow"):
    warm_lin = hex_to_linear_rgb("#F2C978")
    return make_engraved_material(
        name,
        warm_lin,
        hatch_scale=30.0,
        roughness=0.72,
        emission_rgb=warm_lin,
        emission_strength=1.45,
        hatch_strength=0.08,
        bump_strength=0.01,
    )


__all__ = [
    "INK_SEPIA_RGB",
    "INK_SEPIA_LINEAR",
    "PARCHMENT_SKY_TOP_HEX",
    "PARCHMENT_SKY_HORIZON_HEX",
    "srgb_to_linear",
    "hex_to_linear_rgb",
    "srgb_tuple_to_linear",
    "configure_engraving_cycles",
    "setup_engraving_world",
    "setup_engraving_daylight",
    "make_engraved_material",
    "mat_limestone",
    "mat_sandstone",
    "mat_terracotta_brick",
    "mat_red_brick",
    "mat_slate_roof",
    "mat_lead_dome",
    "mat_verdigris_copper",
    "mat_aged_timber",
    "mat_burnished_brass",
    "mat_wrought_iron",
    "mat_engraved_glass",
    "mat_botanical_sage",
    "mat_thames_water",
    "mat_cobblestone",
    "mat_furnace_ochre",
    "mat_crimson_sienna",
    "mat_parchment_cloth",
    "mat_deep_crypt_stone",
    "mat_lantern_glow",
]
