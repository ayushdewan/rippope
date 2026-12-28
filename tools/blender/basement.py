"""Victorian Red Hook Textile Factory — Subterranean Cutaway Floors (Z1 & Z2).

Builds two high-craft Blender collections with stark tonal contrast against the
warm sunlit Jacquard Loom Floor (Z0) above:

  1. ``RH_Basement_Z1`` (Z = Z1, Demon Basement 1 — Competitive Programming):
     - Soot-stained cobblestone floor with recessed iron drainage grates glowing
       warm crimson-orange from ember beds beneath.
     - Vaulted gothic brick arcade, pointed arches, ceiling vault ribs, and
       riveted cast-iron columns along the back wall.
     - Monumental Victorian iron blast furnace dead-center on the back wall
       (firebox aligned to ``KEY_LIGHTS_3D["furnace_z1"]``) with glowing
       crimson-amber coal bars and riveted exhaust pipes snaking across the
       ceiling into ``SMOKESTACK_XY``.
     - 8 bespoke obsidian-and-iron combat dais stations at ``ROOM_COORDS_Z1``,
       each ringed in glowing crimson-brass trim, flanked by twin miniature iron
       braziers with emissive flame cores, and crowned with a distinct demonic
       monolith, sigil portal, crystal cluster, or iron cage.
     - Stepped iron-and-brass catwalks linking all 8 stations and hanging
       sculpted iron link chains.

  2. ``RH_Vault_Z2`` (Z = Z2, Abyssal Boiler Vault — Deep Bosses):
     - Darker fractured volcanic slate floor split by a subterranean rift trench
       (aligned to ``KEY_LIGHTS_3D["rift_z2"]``) glowing eerie violet-crimson
       under heavy cast-iron diamond grates.
     - Deep riveted brass boiler drums (central horizontal drum + twin vertical
       flank pressure vessels + upper condensers) connected by massive bolted
       iron pressure pipes, brass handwheels, and pressure gauges rising toward
       the flue shaft.
     - 8 grander iron-and-basalt boss pedestals at ``ROOM_COORDS_Z2`` with dual
       glowing amethyst and ember runic rings, culminating in a commanding
       Abyssal Boss Crucible on final room 7.

Blender 5.3.1 compatible (uses Blender 4/5 Principled BSDF sockets, bmesh
``radius1``/``radius2``/``radius`` arguments, and per-face ``BMFace.smooth``).
"""

from __future__ import annotations

import math
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

try:
    import coords
except ImportError:  # pragma: no cover
    from . import coords  # type: ignore

# ---------------------------------------------------------------------------
# Coordinate & clearance constants
# ---------------------------------------------------------------------------
ELEV_CLEAR_X = -4.58   # Keep elevator shaft corner (X < -4.58, Y < -1.78) clear
ELEV_CLEAR_Y = -1.78
FLOOR_X_MIN = coords.X_MIN + 0.04
FLOOR_X_MAX = coords.X_MAX - 0.04
FLOOR_Y_MIN = coords.Y_MIN + 0.04
FLOOR_Y_MAX = coords.Y_MAX - 0.02
CEIL_H = coords.CLEAR_HEADROOM - 0.04  # 3.74 m clear under slab above


# ===========================================================================
# Procedural PBR Material Library (Blender 4/5 Principled BSDF)
# ===========================================================================
def _set_input(node, name: str, value) -> None:
    if name in node.inputs:
        node.inputs[name].default_value = value


def _new_material(name: str):
    import bpy

    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-820, 0)
    return mat, nt, bsdf, tex_coord


def _add_color_ramp(nt, stops: Sequence[Tuple[float, Tuple[float, float, float, float]]], loc=(-120, 120)):
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = loc
    elems = ramp.color_ramp.elements
    while len(elems) > 2:
        elems.remove(elems[-1])
    elems[0].position = stops[0][0]
    elems[0].color = stops[0][1]
    elems[1].position = stops[-1][0]
    elems[1].color = stops[-1][1]
    for pos, col in stops[1:-1]:
        e = elems.new(pos)
        e.color = col
    return ramp


def _add_bump(nt, height_socket, strength: float, distance: float = 0.02, loc=(40, -240)):
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = loc
    _set_input(bump, "Strength", strength)
    _set_input(bump, "Distance", distance)
    nt.links.new(height_socket, bump.inputs["Height"])
    return bump


def _build_materials() -> Dict[str, object]:
    mats: Dict[str, object] = {}

    # 1. Z1 Soot-Stained Cobblestone
    mat, nt, bsdf, tc = _new_material("RH_BM_SootCobble")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.location = (-560, 140)
    _set_input(vor, "Scale", 4.6)
    _set_input(vor, "Randomness", 0.78)
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-560, -140)
    _set_input(noise, "Scale", 1.8)
    _set_input(noise, "Detail", 8.0)
    _set_input(noise, "Roughness", 0.65)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"
    mult.location = (-340, 40)
    nt.links.new(vor.outputs["Distance"], mult.inputs[0])
    nt.links.new(noise.outputs["Fac"], mult.inputs[1])

    col_ramp = _add_color_ramp(
        nt,
        [
            (0.00, (0.018, 0.015, 0.014, 1.0)),
            (0.10, (0.042, 0.034, 0.030, 1.0)),
            (0.35, (0.075, 0.062, 0.055, 1.0)),
            (0.75, (0.048, 0.040, 0.036, 1.0)),
            (1.00, (0.095, 0.078, 0.068, 1.0)),
        ],
        loc=(-120, 160),
    )
    nt.links.new(mult.outputs["Value"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Base Color"])

    rough_ramp = _add_color_ramp(
        nt,
        [
            (0.0, (0.94, 0.94, 0.94, 1.0)),
            (0.5, (0.78, 0.78, 0.78, 1.0)),
            (1.0, (0.58, 0.58, 0.58, 1.0)),
        ],
        loc=(-120, -60),
    )
    nt.links.new(noise.outputs["Fac"], rough_ramp.inputs["Fac"])
    nt.links.new(rough_ramp.outputs["Color"], bsdf.inputs["Roughness"])

    bump = _add_bump(nt, vor.outputs["Distance"], strength=0.65, distance=0.03)
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    _set_input(bsdf, "Specular IOR Level", 0.35)
    mats["soot_cobble"] = mat

    # 2. Z1 Soot-Blackened Victorian Gothic Brick
    mat, nt, bsdf, tc = _new_material("RH_BM_GothicBrick")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.location = (-560, 140)
    _set_input(brick, "Color1", (0.115, 0.042, 0.030, 1.0))
    _set_input(brick, "Color2", (0.058, 0.024, 0.020, 1.0))
    _set_input(brick, "Mortar", (0.016, 0.013, 0.012, 1.0))
    _set_input(brick, "Scale", 3.4)
    _set_input(brick, "Mortar Size", 0.026)
    _set_input(brick, "Mortar Smooth", 0.15)
    _set_input(brick, "Brick Width", 0.55)
    _set_input(brick, "Row Height", 0.24)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

    soot = nt.nodes.new("ShaderNodeTexNoise")
    soot.location = (-560, -160)
    _set_input(soot, "Scale", 2.2)
    _set_input(soot, "Detail", 7.0)
    _set_input(soot, "Roughness", 0.7)
    nt.links.new(tc.outputs["Object"], soot.inputs["Vector"])

    soot_rough = _add_color_ramp(
        nt,
        [
            (0.0, (0.96, 0.96, 0.96, 1.0)),
            (0.6, (0.86, 0.86, 0.86, 1.0)),
            (1.0, (0.72, 0.72, 0.72, 1.0)),
        ],
        loc=(-120, -120),
    )
    nt.links.new(soot.outputs["Fac"], soot_rough.inputs["Fac"])
    nt.links.new(soot_rough.outputs["Color"], bsdf.inputs["Roughness"])

    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Specular IOR Level", 0.28)
    soot_bump = _add_bump(nt, soot.outputs["Fac"], strength=0.25, distance=0.015, loc=(-120, -280))
    bump = _add_bump(nt, brick.outputs["Fac"], strength=0.72, distance=0.025, loc=(80, -240))
    nt.links.new(soot_bump.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["gothic_brick"] = mat

    # 3. Weathered Dark Forged Cast Iron
    mat, nt, bsdf, tc = _new_material("RH_BM_WeatheredIron")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-540, 60)
    _set_input(noise, "Scale", 9.0)
    _set_input(noise, "Detail", 8.0)
    _set_input(noise, "Roughness", 0.62)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    col_ramp = _add_color_ramp(
        nt,
        [
            (0.00, (0.032, 0.035, 0.042, 1.0)),
            (0.45, (0.068, 0.072, 0.082, 1.0)),
            (0.75, (0.095, 0.076, 0.068, 1.0)),  # subtle forge rust warmth
            (1.00, (0.125, 0.130, 0.145, 1.0)),
        ],
    )
    nt.links.new(noise.outputs["Fac"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Base Color"])

    rough_ramp = _add_color_ramp(
        nt,
        [
            (0.0, (0.34, 0.34, 0.34, 1.0)),
            (0.6, (0.50, 0.50, 0.50, 1.0)),
            (1.0, (0.68, 0.68, 0.68, 1.0)),
        ],
        loc=(-120, -80),
    )
    nt.links.new(noise.outputs["Fac"], rough_ramp.inputs["Fac"])
    nt.links.new(rough_ramp.outputs["Color"], bsdf.inputs["Roughness"])

    _set_input(bsdf, "Metallic", 0.88)
    _set_input(bsdf, "Specular IOR Level", 0.55)
    bump = _add_bump(nt, noise.outputs["Fac"], strength=0.22, distance=0.008)
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["iron"] = mat

    # 4. Burnished Antique Victorian Brass
    mat, nt, bsdf, tc = _new_material("RH_BM_BurnishedBrass")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-540, 60)
    _set_input(noise, "Scale", 11.0)
    _set_input(noise, "Detail", 6.0)
    _set_input(noise, "Roughness", 0.55)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    col_ramp = _add_color_ramp(
        nt,
        [
            (0.00, (0.28, 0.17, 0.055, 1.0)),
            (0.45, (0.52, 0.34, 0.12, 1.0)),
            (0.85, (0.72, 0.50, 0.20, 1.0)),
            (1.00, (0.82, 0.60, 0.28, 1.0)),
        ],
    )
    nt.links.new(noise.outputs["Fac"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Base Color"])

    rough_ramp = _add_color_ramp(
        nt,
        [
            (0.0, (0.24, 0.24, 0.24, 1.0)),
            (0.6, (0.36, 0.36, 0.36, 1.0)),
            (1.0, (0.52, 0.52, 0.52, 1.0)),
        ],
        loc=(-120, -80),
    )
    nt.links.new(noise.outputs["Fac"], rough_ramp.inputs["Fac"])
    nt.links.new(rough_ramp.outputs["Color"], bsdf.inputs["Roughness"])

    _set_input(bsdf, "Metallic", 0.94)
    bump = _add_bump(nt, noise.outputs["Fac"], strength=0.14, distance=0.006)
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["brass"] = mat

    # 5. Carved Dark Obsidian (Z1 Combat Daises & Monoliths)
    mat, nt, bsdf, tc = _new_material("RH_BM_Obsidian")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-540, 60)
    _set_input(noise, "Scale", 6.5)
    _set_input(noise, "Detail", 7.0)
    _set_input(noise, "Roughness", 0.52)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    col_ramp = _add_color_ramp(
        nt,
        [
            (0.00, (0.014, 0.014, 0.020, 1.0)),
            (0.55, (0.032, 0.030, 0.042, 1.0)),
            (1.00, (0.065, 0.055, 0.072, 1.0)),
        ],
    )
    nt.links.new(noise.outputs["Fac"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Metallic", 0.12)
    _set_input(bsdf, "Roughness", 0.24)
    _set_input(bsdf, "Specular IOR Level", 0.72)
    _set_input(bsdf, "Coat Weight", 0.45)
    _set_input(bsdf, "Coat Roughness", 0.14)
    bump = _add_bump(nt, noise.outputs["Fac"], strength=0.20, distance=0.01)
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["obsidian"] = mat

    # 6. Glowing Furnace Embers (Blast Furnace Coals & Sub-Grate Glow)
    mat, nt, bsdf, tc = _new_material("RH_BM_FurnaceEmber")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-540, 60)
    _set_input(noise, "Scale", 6.0)
    _set_input(noise, "Detail", 8.0)
    _set_input(noise, "Roughness", 0.65)
    _set_input(noise, "Distortion", 0.6)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ember_ramp = _add_color_ramp(
        nt,
        [
            (0.00, (0.14, 0.015, 0.004, 1.0)),
            (0.32, (0.72, 0.075, 0.012, 1.0)),
            (0.62, (1.00, 0.26, 0.025, 1.0)),
            (0.86, (1.00, 0.62, 0.10, 1.0)),
            (1.00, (1.00, 0.88, 0.42, 1.0)),
        ],
    )
    nt.links.new(noise.outputs["Fac"], ember_ramp.inputs["Fac"])
    nt.links.new(ember_ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ember_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    _set_input(bsdf, "Emission Strength", 14.0)
    _set_input(bsdf, "Roughness", 0.75)
    mats["ember"] = mat

    # 7. Glowing Crimson-Brass Runic Trim (Z1 Dais Rings & Sigils)
    mat, nt, bsdf, tc = _new_material("RH_BM_CrimsonTrim")
    _set_input(bsdf, "Base Color", (0.95, 0.16, 0.06, 1.0))
    _set_input(bsdf, "Metallic", 0.35)
    _set_input(bsdf, "Roughness", 0.26)
    _set_input(bsdf, "Emission Color", (1.0, 0.22, 0.06, 1.0))
    _set_input(bsdf, "Emission Strength", 8.5)
    mats["crimson_trim"] = mat

    # 8. Brazier Emissive Flame Core
    mat, nt, bsdf, tc = _new_material("RH_BM_BrazierFlame")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-540, 60)
    _set_input(noise, "Scale", 12.0)
    _set_input(noise, "Detail", 5.0)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    flame_ramp = _add_color_ramp(
        nt,
        [
            (0.00, (0.95, 0.22, 0.02, 1.0)),
            (0.45, (1.00, 0.52, 0.06, 1.0)),
            (0.85, (1.00, 0.82, 0.25, 1.0)),
            (1.00, (1.00, 0.95, 0.65, 1.0)),
        ],
    )
    nt.links.new(noise.outputs["Fac"], flame_ramp.inputs["Fac"])
    nt.links.new(flame_ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(flame_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    _set_input(bsdf, "Emission Strength", 18.0)
    _set_input(bsdf, "Roughness", 0.20)
    mats["flame"] = mat

    # 9. Demonic Ruby / Hellfire Crystal (Z1 Monolith Accents)
    mat, nt, bsdf, tc = _new_material("RH_BM_DemonCrystal")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-540, 60)
    _set_input(noise, "Scale", 7.0)
    _set_input(noise, "Detail", 6.0)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    crys_ramp = _add_color_ramp(
        nt,
        [
            (0.00, (0.35, 0.02, 0.04, 1.0)),
            (0.50, (0.85, 0.07, 0.09, 1.0)),
            (1.00, (1.00, 0.36, 0.14, 1.0)),
        ],
    )
    nt.links.new(noise.outputs["Fac"], crys_ramp.inputs["Fac"])
    nt.links.new(crys_ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(crys_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    _set_input(bsdf, "Emission Strength", 6.5)
    _set_input(bsdf, "Roughness", 0.12)
    _set_input(bsdf, "Coat Weight", 0.85)
    _set_input(bsdf, "Coat Roughness", 0.06)
    mats["demon_crystal"] = mat

    # 10. Z2 Darker Volcanic Slate Floor
    mat, nt, bsdf, tc = _new_material("RH_BM_VolcanicSlate")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.location = (-560, 140)
    _set_input(vor, "Scale", 3.2)
    _set_input(vor, "Randomness", 0.90)
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-560, -140)
    _set_input(noise, "Scale", 2.8)
    _set_input(noise, "Detail", 9.0)
    _set_input(noise, "Roughness", 0.68)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    col_ramp = _add_color_ramp(
        nt,
        [
            (0.00, (0.010, 0.010, 0.016, 1.0)),
            (0.35, (0.024, 0.022, 0.036, 1.0)),
            (0.75, (0.040, 0.036, 0.056, 1.0)),
            (1.00, (0.060, 0.052, 0.075, 1.0)),
        ],
    )
    nt.links.new(noise.outputs["Fac"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Base Color"])

    rough_ramp = _add_color_ramp(
        nt,
        [
            (0.0, (0.86, 0.86, 0.86, 1.0)),
            (0.6, (0.64, 0.64, 0.64, 1.0)),
            (1.0, (0.44, 0.44, 0.44, 1.0)),
        ],
        loc=(-120, -80),
    )
    nt.links.new(noise.outputs["Fac"], rough_ramp.inputs["Fac"])
    nt.links.new(rough_ramp.outputs["Color"], bsdf.inputs["Roughness"])

    bump = _add_bump(nt, vor.outputs["Distance"], strength=0.75, distance=0.035)
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    _set_input(bsdf, "Specular IOR Level", 0.45)
    mats["volcanic_slate"] = mat

    # 11. Z2 Carved Dark Basalt (Boss Pedestals)
    mat, nt, bsdf, tc = _new_material("RH_BM_BasaltPedestal")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-540, 60)
    _set_input(noise, "Scale", 5.5)
    _set_input(noise, "Detail", 8.0)
    _set_input(noise, "Roughness", 0.60)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    col_ramp = _add_color_ramp(
        nt,
        [
            (0.00, (0.018, 0.017, 0.026, 1.0)),
            (0.50, (0.044, 0.040, 0.058, 1.0)),
            (1.00, (0.078, 0.070, 0.095, 1.0)),
        ],
    )
    nt.links.new(noise.outputs["Fac"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Roughness", 0.52)
    _set_input(bsdf, "Specular IOR Level", 0.52)
    bump = _add_bump(nt, noise.outputs["Fac"], strength=0.38, distance=0.015)
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["basalt"] = mat

    # 12. Z2 Deep Riveted Boiler Brass-Copper
    mat, nt, bsdf, tc = _new_material("RH_BM_BoilerBrass")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-540, 60)
    _set_input(noise, "Scale", 6.5)
    _set_input(noise, "Detail", 7.0)
    _set_input(noise, "Roughness", 0.58)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    col_ramp = _add_color_ramp(
        nt,
        [
            (0.00, (0.20, 0.11, 0.055, 1.0)),
            (0.40, (0.44, 0.25, 0.11, 1.0)),
            (0.80, (0.64, 0.39, 0.17, 1.0)),
            (1.00, (0.76, 0.52, 0.24, 1.0)),
        ],
    )
    nt.links.new(noise.outputs["Fac"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Base Color"])

    rough_ramp = _add_color_ramp(
        nt,
        [
            (0.0, (0.28, 0.28, 0.28, 1.0)),
            (0.6, (0.42, 0.42, 0.42, 1.0)),
            (1.0, (0.58, 0.58, 0.58, 1.0)),
        ],
        loc=(-120, -80),
    )
    nt.links.new(noise.outputs["Fac"], rough_ramp.inputs["Fac"])
    nt.links.new(rough_ramp.outputs["Color"], bsdf.inputs["Roughness"])

    _set_input(bsdf, "Metallic", 0.92)
    bump = _add_bump(nt, noise.outputs["Fac"], strength=0.18, distance=0.008)
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["boiler_brass"] = mat

    # 13. Z2 Eerie Violet-Crimson Subterranean Rift Glow
    mat, nt, bsdf, tc = _new_material("RH_BM_RiftViolet")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-540, 60)
    _set_input(noise, "Scale", 3.6)
    _set_input(noise, "Detail", 7.0)
    _set_input(noise, "Distortion", 0.85)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    rift_ramp = _add_color_ramp(
        nt,
        [
            (0.00, (0.14, 0.01, 0.28, 1.0)),
            (0.35, (0.48, 0.06, 0.88, 1.0)),
            (0.68, (0.86, 0.10, 0.58, 1.0)),
            (0.90, (1.00, 0.18, 0.34, 1.0)),
            (1.00, (1.00, 0.62, 0.85, 1.0)),
        ],
    )
    nt.links.new(noise.outputs["Fac"], rift_ramp.inputs["Fac"])
    nt.links.new(rift_ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(rift_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    _set_input(bsdf, "Emission Strength", 16.0)
    _set_input(bsdf, "Roughness", 0.25)
    mats["rift_violet"] = mat

    # 14. Z2 Glowing Amethyst Runic Rings & Crystals
    mat, nt, bsdf, tc = _new_material("RH_BM_RunicAmethyst")
    _set_input(bsdf, "Base Color", (0.58, 0.14, 0.98, 1.0))
    _set_input(bsdf, "Metallic", 0.20)
    _set_input(bsdf, "Roughness", 0.16)
    _set_input(bsdf, "Coat Weight", 0.75)
    _set_input(bsdf, "Emission Color", (0.68, 0.18, 1.0, 1.0))
    _set_input(bsdf, "Emission Strength", 10.5)
    mats["amethyst"] = mat

    # 15. Z2 Final Boss Crucible Nexus Core (Intense Crimson-Magenta-Violet)
    mat, nt, bsdf, tc = _new_material("RH_BM_BossCrucibleCore")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-540, 60)
    _set_input(noise, "Scale", 8.0)
    _set_input(noise, "Detail", 6.0)
    _set_input(noise, "Distortion", 0.7)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    core_ramp = _add_color_ramp(
        nt,
        [
            (0.00, (0.55, 0.05, 0.95, 1.0)),
            (0.45, (1.00, 0.12, 0.45, 1.0)),
            (0.82, (1.00, 0.48, 0.22, 1.0)),
            (1.00, (1.00, 0.90, 0.75, 1.0)),
        ],
    )
    nt.links.new(noise.outputs["Fac"], core_ramp.inputs["Fac"])
    nt.links.new(core_ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(core_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    _set_input(bsdf, "Emission Strength", 22.0)
    _set_input(bsdf, "Roughness", 0.10)
    mats["boss_core"] = mat

    return mats


# ===========================================================================
# High-Craft BMesh Geometry Builder
# ===========================================================================
class MeshBuilder:
    """Accumulates multi-material bmesh primitives into one clean Blender object."""

    def __init__(self, name: str, coll, mats: Dict[str, object]) -> None:
        import bmesh

        self.name = name
        self.coll = coll
        self.mats = mats
        self.bm = bmesh.new()
        self._slot_list: List[object] = []
        self._slot_map: Dict[str, int] = {}

    def _mat_idx(self, mat_key: str) -> int:
        idx = self._slot_map.get(mat_key)
        if idx is None:
            idx = len(self._slot_list)
            self._slot_map[mat_key] = idx
            self._slot_list.append(self.mats[mat_key])
        return idx

    def _merge_sub(self, sub_bm, mat_key: str, smooth: bool = False) -> None:
        mi = self._mat_idx(mat_key)
        v_map = {v: self.bm.verts.new(v.co) for v in sub_bm.verts}
        for f in sub_bm.faces:
            try:
                nf = self.bm.faces.new([v_map[v] for v in f.verts])
                nf.material_index = mi
                nf.smooth = smooth
            except ValueError:
                pass
        sub_bm.free()

    @staticmethod
    def _segment_matrix(p0: Tuple[float, float, float], p1: Tuple[float, float, float]):
        from mathutils import Matrix, Vector

        v0 = Vector(p0)
        v1 = Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-6:
            return None, 0.0
        mid = (v0 + v1) * 0.5
        dn = d.normalized()
        if abs(dn.z) > 0.9999:
            rot = Matrix.Identity(4) if dn.z > 0 else Matrix.Rotation(math.pi, 4, "X")
        else:
            rot = dn.to_track_quat("Z", "Y").to_matrix().to_4x4()
        return Matrix.Translation(mid) @ rot, length

    def add_box(
        self,
        center: Tuple[float, float, float],
        size: Tuple[float, float, float],
        mat: str,
        rot_xyz: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        bevel: float = 0.0,
        bevel_segs: int = 1,
        smooth: bool = False,
    ) -> None:
        import bmesh
        from mathutils import Euler, Matrix

        sx, sy, sz = size
        if sx <= 1e-5 or sy <= 1e-5 or sz <= 1e-5:
            return
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
        if bevel > 0.0:
            max_b = min(sx, sy, sz) * 0.38
            b = min(bevel, max_b)
            if b > 1e-4:
                bmesh.ops.bevel(
                    sub,
                    geom=list(sub.edges),
                    offset=b,
                    offset_type="OFFSET",
                    segments=bevel_segs,
                    profile=0.5,
                    affect="EDGES",
                    clamp_overlap=True,
                )
        rot_m = Euler(rot_xyz, "XYZ").to_matrix().to_4x4()
        xf = Matrix.Translation(center) @ rot_m
        bmesh.ops.transform(sub, matrix=xf, verts=sub.verts)
        self._merge_sub(sub, mat, smooth=smooth)

    def add_box_bounds(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
        mat: str,
        bevel: float = 0.0,
        smooth: bool = False,
    ) -> None:
        cx = 0.5 * (x0 + x1)
        cy = 0.5 * (y0 + y1)
        cz = 0.5 * (z0 + z1)
        self.add_box(
            (cx, cy, cz),
            (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)),
            mat=mat,
            bevel=bevel,
            smooth=smooth,
        )

    def add_cylinder(
        self,
        center: Tuple[float, float, float],
        radius1: float,
        radius2: float,
        depth: float,
        mat: str,
        segments: int = 16,
        rot_xyz: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        bevel: float = 0.0,
        smooth: bool = True,
        cap_ends: bool = True,
    ) -> None:
        import bmesh
        from mathutils import Euler, Matrix

        if depth <= 1e-5:
            return
        sub = bmesh.new()
        bmesh.ops.create_cone(
            sub,
            cap_ends=cap_ends,
            cap_tris=False,
            segments=segments,
            radius1=radius1,
            radius2=radius2,
            depth=depth,
        )
        if bevel > 0.0 and cap_ends:
            cap_edges = [e for e in sub.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
            radii = [r for r in (radius1, radius2) if r > 1e-4]
            b = min(bevel, depth * 0.35, (min(radii) * 0.35) if radii else 0.0)
            if cap_edges and b > 1e-4:
                bmesh.ops.bevel(
                    sub,
                    geom=cap_edges,
                    offset=b,
                    offset_type="OFFSET",
                    segments=1,
                    profile=0.5,
                    affect="EDGES",
                    clamp_overlap=True,
                )
        rot_m = Euler(rot_xyz, "XYZ").to_matrix().to_4x4()
        xf = Matrix.Translation(center) @ rot_m
        bmesh.ops.transform(sub, matrix=xf, verts=sub.verts)
        self._merge_sub(sub, mat, smooth=smooth)

    def add_strut(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        r0: float,
        r1: Optional[float],
        mat: str,
        segments: int = 12,
        smooth: bool = True,
    ) -> None:
        import bmesh

        xf, length = self._segment_matrix(p0, p1)
        if xf is None:
            return
        sub = bmesh.new()
        bmesh.ops.create_cone(
            sub,
            cap_ends=True,
            cap_tris=False,
            segments=segments,
            radius1=r0,
            radius2=r0 if r1 is None else r1,
            depth=length,
        )
        bmesh.ops.transform(sub, matrix=xf, verts=sub.verts)
        self._merge_sub(sub, mat, smooth=smooth)

    def add_sphere(
        self,
        center: Tuple[float, float, float],
        radius: float,
        mat: str,
        subdivisions: int = 2,
        scale_xyz: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        rot_xyz: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        smooth: bool = True,
    ) -> None:
        import bmesh
        from mathutils import Euler, Matrix

        sub = bmesh.new()
        bmesh.ops.create_icosphere(sub, subdivisions=subdivisions, radius=radius)
        sx, sy, sz = scale_xyz
        rot_m = Euler(rot_xyz, "XYZ").to_matrix().to_4x4()
        xf = Matrix.Translation(center) @ rot_m @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.transform(sub, matrix=xf, verts=sub.verts)
        self._merge_sub(sub, mat, smooth=smooth)

    def add_torus(
        self,
        center: Tuple[float, float, float],
        major_r: float,
        minor_r: float,
        mat: str,
        major_segs: int = 24,
        minor_segs: int = 10,
        rot_xyz: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        arc_angle: float = 2.0 * math.pi,
        smooth: bool = True,
    ) -> None:
        import bmesh
        from mathutils import Euler, Matrix, Vector

        sub = bmesh.new()
        closed = abs(arc_angle - 2.0 * math.pi) < 1e-3
        n_rings = major_segs if closed else major_segs + 1
        rings = []
        for i in range(n_rings):
            theta = (i / major_segs) * arc_angle
            ct, st = math.cos(theta), math.sin(theta)
            ring = []
            for j in range(minor_segs):
                phi = (j / minor_segs) * 2.0 * math.pi
                cp, sp = math.cos(phi), math.sin(phi)
                rr = major_r + minor_r * cp
                ring.append(sub.verts.new(Vector((rr * ct, rr * st, minor_r * sp))))
            rings.append(ring)

        ring_count = major_segs if closed else major_segs
        for i in range(ring_count):
            r0 = rings[i]
            r1 = rings[(i + 1) % n_rings]
            for j in range(minor_segs):
                jn = (j + 1) % minor_segs
                sub.faces.new([r0[j], r1[j], r1[jn], r0[jn]])

        if not closed:
            sub.faces.new(list(reversed(rings[0])))
            sub.faces.new(rings[-1])

        rot_m = Euler(rot_xyz, "XYZ").to_matrix().to_4x4()
        xf = Matrix.Translation(center) @ rot_m
        bmesh.ops.transform(sub, matrix=xf, verts=sub.verts)
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
        self._merge_sub(sub, mat, smooth=smooth)

    def add_crystal(
        self,
        base_pos: Tuple[float, float, float],
        radius: float,
        height: float,
        mat: str,
        sides: int = 6,
        tilt_xyz: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        double_ended: bool = False,
    ) -> None:
        import bmesh
        from mathutils import Euler, Matrix, Vector

        sub = bmesh.new()
        body_h = height * (0.62 if not double_ended else 0.48)
        z_bot = -height * 0.26 if double_ended else 0.0
        z_mid0 = 0.0 if not double_ended else -body_h * 0.5
        z_mid1 = body_h if not double_ended else body_h * 0.5
        z_top = height if not double_ended else height * 0.52

        ring0 = []
        ring1 = []
        for i in range(sides):
            a = (i / sides) * 2.0 * math.pi
            r_mod = radius * (1.0 + 0.12 * math.sin(i * 2.3))
            ring0.append(sub.verts.new(Vector((r_mod * math.cos(a), r_mod * math.sin(a), z_mid0))))
            ring1.append(sub.verts.new(Vector((r_mod * 0.82 * math.cos(a), r_mod * 0.82 * math.sin(a), z_mid1))))
        v_top = sub.verts.new(Vector((0.0, 0.0, z_top)))

        for i in range(sides):
            inext = (i + 1) % sides
            sub.faces.new([ring0[i], ring0[inext], ring1[inext], ring1[i]])
            sub.faces.new([ring1[i], ring1[inext], v_top])

        if double_ended:
            v_bot = sub.verts.new(Vector((0.0, 0.0, z_bot)))
            for i in range(sides):
                inext = (i + 1) % sides
                sub.faces.new([ring0[inext], ring0[i], v_bot])
        else:
            sub.faces.new(list(reversed(ring0)))

        rot_m = Euler(tilt_xyz, "XYZ").to_matrix().to_4x4()
        xf = Matrix.Translation(base_pos) @ rot_m
        bmesh.ops.transform(sub, matrix=xf, verts=sub.verts)
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
        self._merge_sub(sub, mat, smooth=False)

    def add_pipe_run(
        self,
        points: Sequence[Tuple[float, float, float]],
        radius: float,
        mat: str,
        flange_mat: Optional[str] = "brass",
        flange_spacing: float = 1.05,
        segments: int = 14,
    ) -> None:
        from mathutils import Vector

        if len(points) < 2:
            return
        for idx in range(len(points) - 1):
            p0 = Vector(points[idx])
            p1 = Vector(points[idx + 1])
            seg_vec = p1 - p0
            seg_len = seg_vec.length
            if seg_len < 1e-4:
                continue
            self.add_strut(tuple(p0), tuple(p1), radius, radius, mat, segments=segments, smooth=True)

            # Riveted flange collars along long segments
            if flange_mat is not None and seg_len > flange_spacing * 0.65:
                n_flanges = max(1, int(seg_len / flange_spacing))
                for k in range(1, n_flanges + 1):
                    t = k / (n_flanges + 1)
                    fp = p0 + seg_vec * t
                    dn = seg_vec.normalized()
                    f0 = fp - dn * 0.032
                    f1 = fp + dn * 0.032
                    self.add_strut(
                        tuple(f0),
                        tuple(f1),
                        radius * 1.24,
                        radius * 1.24,
                        flange_mat,
                        segments=segments,
                        smooth=False,
                    )

            # Smooth elbow joint sphere at interior vertices
            if idx > 0:
                self.add_sphere(tuple(p0), radius * 1.06, mat, subdivisions=2, smooth=True)
                if flange_mat is not None:
                    # Bolted collar ring on either side of the elbow
                    dn_prev = (p0 - Vector(points[idx - 1])).normalized()
                    dn_next = seg_vec.normalized()
                    for dn in (-dn_prev, dn_next):
                        c0 = p0 + dn * (radius * 0.85)
                        c1 = p0 + dn * (radius * 1.15)
                        self.add_strut(
                            tuple(c0),
                            tuple(c1),
                            radius * 1.26,
                            radius * 1.26,
                            flange_mat,
                            segments=segments,
                            smooth=False,
                        )

    def add_valve_wheel(
        self,
        center: Tuple[float, float, float],
        radius: float,
        mat: str,
        rot_xyz: Tuple[float, float, float] = (math.pi * 0.5, 0.0, 0.0),
    ) -> None:
        from mathutils import Euler, Vector

        self.add_torus(center, radius, radius * 0.14, mat, major_segs=18, minor_segs=8, rot_xyz=rot_xyz)
        self.add_cylinder(center, radius * 0.24, radius * 0.24, radius * 0.30, "iron", segments=10, rot_xyz=rot_xyz)
        rot_m = Euler(rot_xyz, "XYZ").to_matrix()
        c = Vector(center)
        for i in range(4):
            a = i * math.pi * 0.5
            p0 = c + rot_m @ Vector((-radius * math.cos(a), -radius * math.sin(a), 0.0))
            p1 = c + rot_m @ Vector((radius * math.cos(a), radius * math.sin(a), 0.0))
            self.add_strut(tuple(p0), tuple(p1), radius * 0.09, radius * 0.09, mat, segments=8)

    def add_hanging_chain(
        self,
        top: Tuple[float, float, float],
        length: float,
        mat: str = "iron",
        link_r: float = 0.048,
        wire_r: float = 0.015,
        add_hook: bool = True,
    ) -> None:
        x, y, z_top = top
        # Ceiling anchor shackle plate
        self.add_cylinder((x, y, z_top - 0.025), 0.075, 0.06, 0.05, "iron", segments=10, smooth=False)
        pitch = link_r * 1.52
        n_links = max(3, int(length / pitch))
        for i in range(n_links):
            lz = z_top - 0.08 - i * pitch
            rot_z = 0.0 if (i % 2 == 0) else math.pi * 0.5
            # Elongated link by squashing along local Y via torus oriented vertically
            self.add_torus(
                (x, y, lz),
                major_r=link_r,
                minor_r=wire_r,
                mat=mat,
                major_segs=12,
                minor_segs=6,
                rot_xyz=(math.pi * 0.5, 0.0, rot_z),
                smooth=True,
            )
        if add_hook:
            hz = z_top - 0.08 - n_links * pitch - 0.03
            self.add_torus(
                (x, y, hz),
                major_r=link_r * 1.45,
                minor_r=wire_r * 1.25,
                mat="iron",
                major_segs=14,
                minor_segs=6,
                rot_xyz=(math.pi * 0.5, 0.0, 0.4),
                arc_angle=math.pi * 1.35,
                smooth=True,
            )

    def add_brazier(
        self,
        pos: Tuple[float, float, float],
        scale: float = 1.0,
        flame_mat: str = "flame",
        ember_mat: str = "ember",
    ) -> None:
        x, y, z = pos
        s = scale
        # Tripod splayed forged-iron legs
        for i in range(3):
            a = (i / 3.0) * 2.0 * math.pi + 0.3
            foot = (x + 0.14 * s * math.cos(a), y + 0.14 * s * math.sin(a), z)
            knee = (x + 0.08 * s * math.cos(a), y + 0.08 * s * math.sin(a), z + 0.28 * s)
            self.add_strut(foot, knee, 0.018 * s, 0.015 * s, "iron", segments=8)
        # Central iron ring brace
        self.add_torus((x, y, z + 0.14 * s), 0.105 * s, 0.014 * s, "brass", major_segs=14, minor_segs=6)
        # Scalloped iron fire bowl
        self.add_cylinder((x, y, z + 0.30 * s), 0.085 * s, 0.155 * s, 0.11 * s, "iron", segments=12, smooth=False)
        self.add_torus((x, y, z + 0.355 * s), 0.155 * s, 0.018 * s, "brass", major_segs=16, minor_segs=6)
        # Glowing ember coal mound
        self.add_sphere(
            (x, y, z + 0.355 * s),
            0.115 * s,
            ember_mat,
            subdivisions=1,
            scale_xyz=(1.0, 1.0, 0.45),
            smooth=False,
        )
        # Multi-tongue flickering emissive flame core
        self.add_crystal((x, y, z + 0.35 * s), 0.072 * s, 0.23 * s, flame_mat, sides=5, tilt_xyz=(0.06, -0.05, 0.2))
        self.add_crystal(
            (x + 0.035 * s, y - 0.02 * s, z + 0.35 * s),
            0.046 * s,
            0.16 * s,
            flame_mat,
            sides=5,
            tilt_xyz=(-0.18, 0.14, 1.1),
        )
        self.add_crystal(
            (x - 0.032 * s, y + 0.025 * s, z + 0.35 * s),
            0.044 * s,
            0.15 * s,
            flame_mat,
            sides=5,
            tilt_xyz=(0.15, 0.16, 2.3),
        )

    def add_pointed_arch(
        self,
        cx: float,
        y_center: float,
        z_spring: float,
        span: float,
        rise: float,
        depth: float,
        thickness: float,
        mat: str,
        trim_mat: str = "iron",
        steps: int = 9,
    ) -> None:
        """Build a true two-center Victorian gothic pointed arch along X at y_center."""
        half_s = span * 0.5
        for side in (-1.0, 1.0):
            pts = []
            for k in range(steps + 1):
                t = k / steps
                # Smooth ogival pointed-arch curve meeting cleanly at apex (cx, z_spring + rise)
                angle = t * (math.pi * 0.5)
                x = cx + side * half_s * math.cos(angle)
                z = z_spring + rise * (math.sin(angle) ** 0.82)
                pts.append((x, z))
            for k in range(steps):
                x0, z0 = pts[k]
                x1, z1 = pts[k + 1]
                mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
                dx, dz = x1 - x0, z1 - z0
                seg_l = math.hypot(dx, dz) + 0.035
                ang_y = -math.atan2(dz, dx)
                self.add_box(
                    (mx, y_center, mz),
                    (seg_l, depth, thickness),
                    mat=mat,
                    rot_xyz=(0.0, ang_y, 0.0),
                    bevel=0.015,
                )
                # Recessed iron extrados rim accent on the front face
                self.add_box(
                    (mx, y_center - depth * 0.52, mz),
                    (seg_l, 0.045, thickness * 0.42),
                    mat=trim_mat,
                    rot_xyz=(0.0, ang_y, 0.0),
                    bevel=0.008,
                )
        # Carved keystone wedge at pointed apex
        self.add_box(
            (cx, y_center - 0.03, z_spring + rise + 0.02),
            (0.20, depth + 0.08, thickness * 1.35),
            mat=trim_mat,
            bevel=0.02,
        )

    def finish(self):
        import bpy

        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()

        for m in self._slot_list:
            mesh.materials.append(m)
        mesh.update()

        obj = bpy.data.objects.new(self.name, mesh)
        coords.link_only(obj, self.coll)
        return obj


# ===========================================================================
# Shared Floor Deck Helper (Notched Cleanly Around the Freight Elevator)
# ===========================================================================
def _add_notched_floor_deck(
    b: MeshBuilder,
    z_base: float,
    z_top: float,
    floor_mat: str,
    trench_rects: Sequence[Tuple[float, float, float, float]],
) -> None:
    """Build floor tiles outside the elevator shaft and recessed grate trenches."""
    # Coarse grid clipped against elevator corner and recessed grate rectangles
    # Main strips along Y: back strip (y > 0.42), mid strips, front strip (y < -0.22)
    # Use clean non-overlapping rectangular slabs around the trenches for crisp bevels.
    # For simplicity and zero overlap, subdivide X and Y at all trench/elevator boundaries.
    xs = sorted(
        {
            FLOOR_X_MIN,
            ELEV_CLEAR_X,
            FLOOR_X_MAX,
            *[v for r in trench_rects for v in (r[0], r[1])],
        }
    )
    ys = sorted(
        {
            FLOOR_Y_MIN,
            ELEV_CLEAR_Y,
            FLOOR_Y_MAX,
            *[v for r in trench_rects for v in (r[2], r[3])],
        }
    )

    for ix in range(len(xs) - 1):
        x0, x1 = xs[ix], xs[ix + 1]
        if x1 - x0 < 1e-3:
            continue
        cx = 0.5 * (x0 + x1)
        for iy in range(len(ys) - 1):
            y0, y1 = ys[iy], ys[iy + 1]
            if y1 - y0 < 1e-3:
                continue
            cy = 0.5 * (y0 + y1)
            # Skip elevator shaft opening
            if cx < ELEV_CLEAR_X and cy < ELEV_CLEAR_Y:
                continue
            # Skip trench interiors (handled separately with glowing beds + iron grates)
            in_trench = False
            for tx0, tx1, ty0, ty1 in trench_rects:
                if tx0 < cx < tx1 and ty0 < cy < ty1:
                    in_trench = True
                    break
            if in_trench:
                continue
            b.add_box_bounds(x0, x1, y0, y1, z_base, z_top, mat=floor_mat, bevel=0.012)

    # Riveted iron curb framing the elevator shaft cutout
    b.add_box_bounds(ELEV_CLEAR_X - 0.02, ELEV_CLEAR_X + 0.08, FLOOR_Y_MIN, ELEV_CLEAR_Y + 0.08, z_base, z_top + 0.03, "iron", bevel=0.01)
    b.add_box_bounds(FLOOR_X_MIN, ELEV_CLEAR_X + 0.08, ELEV_CLEAR_Y - 0.02, ELEV_CLEAR_Y + 0.08, z_base, z_top + 0.03, "iron", bevel=0.01)

    # Finished architectural cutaway curb lip along front edge (-Y)
    b.add_box_bounds(ELEV_CLEAR_X + 0.06, FLOOR_X_MAX, FLOOR_Y_MIN, FLOOR_Y_MIN + 0.10, z_base, z_top + 0.018, "iron", bevel=0.012)


def _add_glowing_grate_trench(
    b: MeshBuilder,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z_base: float,
    z_top: float,
    glow_mat: str,
    bar_pitch: float = 0.14,
    diamond: bool = False,
) -> None:
    """Recessed emissive ember/rift trench topped with heavy cast-iron grate bars."""
    # Emissive bed slightly above slab top (zero Z-fighting with shell slab)
    b.add_box_bounds(x0 + 0.02, x1 - 0.02, y0 + 0.02, y1 - 0.02, z_base + 0.006, z_base + 0.024, mat=glow_mat)

    # Outer iron curb border
    frame_w = 0.045
    gz0 = z_top - 0.018
    gz1 = z_top + 0.014
    b.add_box_bounds(x0, x1, y0, y0 + frame_w, gz0, gz1, "iron", bevel=0.006)
    b.add_box_bounds(x0, x1, y1 - frame_w, y1, gz0, gz1, "iron", bevel=0.006)
    b.add_box_bounds(x0, x0 + frame_w, y0, y1, gz0, gz1, "iron", bevel=0.006)
    b.add_box_bounds(x1 - frame_w, x1, y0, y1, gz0, gz1, "iron", bevel=0.006)

    w = x1 - x0
    h = y1 - y0
    if w >= h:
        # Horizontal main channel: cross bars along X + 2 longitudinal iron stringers
        n_bars = max(4, int(w / bar_pitch))
        for i in range(1, n_bars):
            bx = x0 + (i / n_bars) * w
            b.add_box((bx, 0.5 * (y0 + y1), 0.5 * (gz0 + gz1)), (0.026, h - frame_w, 0.024), "iron", bevel=0.004)
        for frac in (0.32, 0.68):
            by = y0 + frac * h
            b.add_box((0.5 * (x0 + x1), by, 0.5 * (gz0 + gz1) - 0.003), (w - frame_w, 0.024, 0.020), "iron")
        if diamond:
            # Diagonal brass-riveted cross-ribs for the Abyssal Vault grates
            step = max(0.45, h * 0.85)
            n_d = max(2, int(w / step))
            for i in range(n_d):
                dx0 = x0 + i * (w / n_d) + 0.04
                dx1 = x0 + (i + 1) * (w / n_d) - 0.04
                zc = 0.5 * (gz0 + gz1)
                b.add_strut((dx0, y0 + 0.05, zc), (dx1, y1 - 0.05, zc), 0.014, 0.014, "iron", segments=6, smooth=False)
                b.add_strut((dx0, y1 - 0.05, zc), (dx1, y0 + 0.05, zc), 0.014, 0.014, "iron", segments=6, smooth=False)
    else:
        # Vertical cross-channel: bars along Y + 1 longitudinal iron spine
        n_bars = max(4, int(h / bar_pitch))
        for i in range(1, n_bars):
            by = y0 + (i / n_bars) * h
            b.add_box((0.5 * (x0 + x1), by, 0.5 * (gz0 + gz1)), (w - frame_w, 0.026, 0.024), "iron", bevel=0.004)
        b.add_box((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (gz0 + gz1) - 0.003), (0.026, h - frame_w, 0.020), "iron")


# ===========================================================================
# COLLECTION 1: RH_Basement_Z1 (Demon Basement 1 — Competitive Programming)
# ===========================================================================
def _build_z1_floor_and_grates(coll, mats) -> None:
    z = coords.Z1
    z_top = z + 0.055
    b = MeshBuilder("Z1_Floor_And_Grates", coll, mats)

    # Central east-west drainage grate + twin north-south cross trenches
    trench_main = (-4.35, 4.65, -0.18, 0.38)
    trench_left = (-2.58, -2.22, -2.55, 2.35)
    trench_right = (2.22, 2.58, -2.55, 2.35)
    trenches = [trench_main, trench_left, trench_right]

    _add_notched_floor_deck(b, z + 0.004, z_top, "soot_cobble", trenches)

    # Recessed orange-glowing iron drainage grates (split cross trenches cleanly around main)
    _add_glowing_grate_trench(b, *trench_main, z + 0.004, z_top, "ember", bar_pitch=0.15)
    for tx0, tx1 in ((-2.58, -2.22), (2.22, 2.58)):
        _add_glowing_grate_trench(b, tx0, tx1, -2.55, -0.18, z + 0.004, z_top, "ember", bar_pitch=0.16)
        _add_glowing_grate_trench(b, tx0, tx1, 0.38, 2.35, z + 0.004, z_top, "ember", bar_pitch=0.16)

    # Brass corner bolts at trench intersections
    for ix in (-2.40, 2.40):
        for iy in (-0.21, 0.41):
            b.add_cylinder((ix, iy, z_top + 0.015), 0.04, 0.035, 0.025, "brass", segments=8, smooth=False)

    b.finish()


def _build_z1_gothic_arcade_and_vault(coll, mats) -> None:
    z = coords.Z1
    b = MeshBuilder("Z1_Gothic_Arcade_And_Vault", coll, mats)
    wall_y = coords.Y_MAX - 0.14  # sits cleanly in front of RH_Shell's back wall (Y_MAX = 3.2)

    # Back-wall masonry dado skirt
    b.add_box_bounds(FLOOR_X_MIN + 0.05, FLOOR_X_MAX - 0.05, wall_y - 0.12, coords.Y_MAX - 0.01, z + 0.04, z + 0.58, "gothic_brick", bevel=0.02)

    # Riveted iron support columns & brick piers along the back wall
    pier_xs = (-4.88, -2.40, -1.08, 1.08, 2.40, 4.88)
    for px in pier_xs:
        # Brick pilaster backing
        b.add_box((px, wall_y + 0.02, z + CEIL_H * 0.5), (0.44, 0.28, CEIL_H), "gothic_brick", bevel=0.02)
        # Riveted cast-iron H-column standing slightly forward
        col_y = wall_y - 0.16
        b.add_box((px, col_y, z + 0.22), (0.36, 0.34, 0.40), "iron", bevel=0.025)  # Plinth base
        b.add_box((px, col_y, z + CEIL_H * 0.5), (0.20, 0.22, CEIL_H - 0.12), "iron", bevel=0.012)  # Web
        b.add_box((px, col_y - 0.11, z + CEIL_H * 0.5), (0.28, 0.055, CEIL_H - 0.18), "iron", bevel=0.008)  # Front flange
        b.add_box((px, col_y, z + CEIL_H - 0.16), (0.40, 0.36, 0.24), "iron", bevel=0.025)  # Capital
        # Brass rivet studs & structural bands up the column face
        for rz in (0.75, 1.45, 2.15, 2.85):
            b.add_box((px, col_y - 0.13, z + rz), (0.30, 0.045, 0.075), "brass", bevel=0.008)
            for rx_off in (-0.09, 0.09):
                b.add_sphere((px + rx_off, col_y - 0.155, z + rz), 0.020, "brass", subdivisions=1)

    # Pointed Gothic Brick Arches spanning every back-wall bay
    arch_bays = [
        (-4.88, -2.40, 2.30, 1.15),  # Behind Room 0
        (-2.40, -1.08, 2.38, 0.88),  # Behind Room 1
        (-1.08, 1.08, 2.42, 1.05),   # Relieving arch over Center Blast Furnace
        (1.08, 2.40, 2.38, 0.88),    # Behind Room 2
        (2.40, 4.88, 2.30, 1.15),    # Behind Room 3
    ]
    for x0, x1, spring_h, rise in arch_bays:
        cx = 0.5 * (x0 + x1)
        span = (x1 - x0) - 0.28
        b.add_pointed_arch(
            cx=cx,
            y_center=wall_y - 0.04,
            z_spring=z + spring_h,
            span=span,
            rise=rise,
            depth=0.34,
            thickness=0.22,
            mat="gothic_brick",
            trim_mat="iron",
            steps=8,
        )

    # Vaulted ceiling iron ribs running front-to-back under Z0 slab
    rib_xs = (-4.88, -2.40, 0.0, 2.40, 4.88)
    for rx in rib_xs:
        b.add_box((rx, 0.08, z + CEIL_H - 0.10), (0.18, coords.DEPTH_Y - 0.35, 0.18), "iron", bevel=0.015)
        # Curved iron knee-brace corbel against the back wall
        b.add_strut((rx, wall_y - 0.18, z + CEIL_H - 0.95), (rx, wall_y - 1.05, z + CEIL_H - 0.14), 0.07, 0.06, "iron", segments=8)
        b.add_cylinder((rx, wall_y - 0.62, z + CEIL_H - 0.54), 0.09, 0.09, 0.08, "brass", segments=10, rot_xyz=(0.0, math.pi * 0.5, 0.0))

    # Longitudinal iron ceiling stringer tie-beams
    for ty in (1.95, 0.10, -1.85):
        b.add_box((0.0, ty, z + CEIL_H - 0.07), (coords.WIDTH_X - 0.35, 0.12, 0.12), "iron", bevel=0.01)

    # Left gable wall riveted iron pilasters (keep elevator corner open!)
    for ly in (1.35, -0.65):
        b.add_box((FLOOR_X_MIN + 0.12, ly, z + CEIL_H * 0.5), (0.20, 0.24, CEIL_H - 0.12), "iron", bevel=0.015)
        b.add_box((FLOOR_X_MIN + 0.14, ly, z + 1.80), (0.24, 0.28, 0.09), "brass", bevel=0.01)

    # Back-right cutaway pilaster accent (respecting RIGHT_PILASTER_Y_MIN = 1.65)
    b.add_box((FLOOR_X_MAX - 0.12, 2.42, z + CEIL_H * 0.5), (0.20, 0.24, CEIL_H - 0.12), "iron", bevel=0.015)

    b.finish()


def _build_z1_blast_furnace(coll, mats) -> None:
    """Monumental Victorian iron blast furnace centered at (0.0, 2.65, Z1+1.35)."""
    z = coords.Z1
    fx, fy = 0.0, coords.Y_MAX - 0.55  # (0.0, 2.65) matches KEY_LIGHTS_3D["furnace_z1"]
    b = MeshBuilder("Z1_Blast_Furnace", coll, mats)

    # 1. Heavy stepped cast-iron hearth plinth
    b.add_box((fx, fy + 0.06, z + 0.20), (2.06, 1.06, 0.36), "iron", bevel=0.03)
    b.add_box((fx, fy + 0.02, z + 0.42), (1.88, 0.96, 0.12), "brass", bevel=0.02)
    # Glowing lower ash-pit slit
    b.add_box((fx, fy - 0.44, z + 0.20), (0.86, 0.08, 0.14), "ember")
    for ax in (-0.30, -0.10, 0.10, 0.30):
        b.add_box((fx + ax, fy - 0.47, z + 0.20), (0.035, 0.05, 0.16), "iron")

    # 2. Main riveted cast-iron furnace belly & arched cheeks
    b.add_box((fx, fy + 0.24, z + 1.64), (1.78, 0.54, 2.34), "iron", bevel=0.03)
    # Left & right thick forged furnace cheeks framing the recessed firebox mouth
    for sx in (-0.66, 0.66):
        b.add_box((fx + sx, fy - 0.14, z + 1.56), (0.48, 0.56, 2.18), "iron", bevel=0.025)
        # Riveted vertical iron stiffening rib + brass studs
        b.add_box((fx + sx * 1.18, fy - 0.40, z + 1.56), (0.12, 0.12, 2.15), "brass", bevel=0.015)
        for rz in (0.75, 1.15, 1.55, 1.95, 2.35):
            b.add_sphere((fx + sx * 1.18, fy - 0.47, z + rz), 0.025, "brass", subdivisions=1)

    # Upper furnace breastplate & arched lintel above the firebox
    b.add_box((fx, fy - 0.14, z + 2.34), (1.76, 0.58, 0.66), "iron", bevel=0.03)
    b.add_box((fx, fy - 0.44, z + 2.02), (1.74, 0.08, 0.09), "brass", bevel=0.012)
    b.add_box((fx, fy - 0.44, z + 2.66), (1.84, 0.12, 0.10), "brass", bevel=0.015)

    # Circular Victorian brass pyrometer / pressure dial on upper chest
    b.add_cylinder((fx, fy - 0.46, z + 2.34), 0.20, 0.20, 0.08, "brass", segments=18, rot_xyz=(math.pi * 0.5, 0.0, 0.0))
    b.add_cylinder((fx, fy - 0.49, z + 2.34), 0.14, 0.14, 0.05, "ember", segments=16, rot_xyz=(math.pi * 0.5, 0.0, 0.0))
    b.add_box((fx + 0.03, fy - 0.52, z + 2.36), (0.11, 0.02, 0.022), "iron", rot_xyz=(0.0, 0.55, 0.0))

    # Tapered iron flue hood crown leading into main exhaust pipe
    b.add_cylinder((fx, fy + 0.08, z + 2.94), 0.72, 0.34, 0.52, "iron", segments=8, bevel=0.02, smooth=False)
    b.add_torus((fx, fy + 0.08, z + 3.16), 0.35, 0.045, "brass", major_segs=16, minor_segs=6)

    # 3. Blazing Crimson-Amber Firebox (centered at Z1 + 1.35)
    # Recessed glowing firebox backplane & glowing coal bed
    b.add_box((fx, fy + 0.04, z + 1.28), (0.94, 0.14, 1.36), "ember")
    # Faceted mound of blazing ember coals spilling forward behind the grate bars
    coal_coords = [
        (0.0, -0.08, 0.78, 0.26),
        (-0.26, -0.06, 0.72, 0.22),
        (0.26, -0.06, 0.72, 0.22),
        (-0.14, -0.10, 0.98, 0.22),
        (0.16, -0.10, 0.96, 0.21),
        (0.0, -0.12, 1.18, 0.23),
        (-0.22, -0.05, 1.24, 0.18),
        (0.22, -0.05, 1.26, 0.18),
        (0.0, -0.06, 1.44, 0.20),
    ]
    for cx_off, cy_off, cz_off, cr in coal_coords:
        b.add_sphere(
            (fx + cx_off, fy + cy_off, z + cz_off),
            cr,
            "ember",
            subdivisions=1,
            scale_xyz=(1.1, 0.85, 0.9),
            smooth=False,
        )
    # Bright flame tongues roaring inside the upper firebox
    for tx, th, ang in ((-0.20, 0.52, 0.12), (0.0, 0.65, -0.05), (0.20, 0.50, -0.14)):
        b.add_crystal((fx + tx, fy - 0.10, z + 1.15), 0.11, th, "flame", sides=5, tilt_xyz=(0.08, ang, 0.3))

    # Heavy vertical forged-iron coal grate bars across the furnace mouth
    for i in range(7):
        gx = fx - 0.39 + i * 0.13
        b.add_box((gx, fy - 0.36, z + 1.26), (0.036, 0.048, 1.42), "iron", bevel=0.006)
    # Horizontal cross-ties across the coal grate
    for gz in (0.78, 1.24, 1.72):
        b.add_box((fx, fy - 0.37, z + gz), (0.94, 0.058, 0.048), "iron", bevel=0.006)
    # Brass arch frame around the firebox mouth
    b.add_pointed_arch(
        cx=fx,
        y_center=fy - 0.38,
        z_spring=z + 1.62,
        span=0.98,
        rise=0.40,
        depth=0.10,
        thickness=0.09,
        mat="brass",
        trim_mat="iron",
        steps=6,
    )

    # Swung-open iron stoking doors on hinges flanking the grate
    for side in (-1.0, 1.0):
        b.add_box(
            (fx + side * 0.60, fy - 0.56, z + 1.22),
            (0.36, 0.045, 1.12),
            "iron",
            rot_xyz=(0.0, 0.0, side * -0.95),
            bevel=0.01,
        )
        b.add_box(
            (fx + side * 0.60, fy - 0.56, z + 1.22),
            (0.30, 0.065, 0.08),
            "brass",
            rot_xyz=(0.0, 0.0, side * -0.95),
            bevel=0.008,
        )

    b.finish()


def _build_z1_exhaust_pipes(coll, mats) -> None:
    """Riveted iron exhaust pipes snaking from the furnace up to SMOKESTACK_XY."""
    z = coords.Z1
    sx, sy = coords.SMOKESTACK_XY  # (4.85, 2.35)
    b = MeshBuilder("Z1_Exhaust_Pipes", coll, mats)

    # Primary heavy riveted flue pipe from furnace hood -> sweeping right -> up into smokestack
    main_flue = [
        (0.0, coords.Y_MAX - 0.47, z + 3.08),
        (0.0, coords.Y_MAX - 0.47, z + 3.36),
        (1.65, coords.Y_MAX - 0.48, z + 3.36),
        (3.45, coords.Y_MAX - 0.52, z + 3.18),
        (sx, sy + 0.08, z + 3.18),
        (sx, sy, z + CEIL_H + 0.04),
    ]
    b.add_pipe_run(main_flue, radius=0.22, mat="iron", flange_mat="brass", flange_spacing=0.95, segments=16)

    # Secondary steam-bleed pipe from right furnace shoulder -> parallel sweep to smokestack
    right_branch = [
        (0.86, coords.Y_MAX - 0.50, z + 2.48),
        (1.45, coords.Y_MAX - 0.50, z + 2.48),
        (1.45, coords.Y_MAX - 0.50, z + 2.84),
        (3.95, coords.Y_MAX - 0.54, z + 2.84),
        (sx - 0.34, sy + 0.18, z + 2.84),
        (sx - 0.34, sy + 0.18, z + CEIL_H + 0.04),
    ]
    b.add_pipe_run(right_branch, radius=0.105, mat="iron", flange_mat="brass", flange_spacing=0.90, segments=12)
    b.add_valve_wheel((2.15, coords.Y_MAX - 0.66, z + 2.84), radius=0.16, mat="brass")

    # Left exhaust manifold snaking from left furnace shoulder across the back wall & down into a floor vent
    left_branch = [
        (-0.86, coords.Y_MAX - 0.50, z + 2.52),
        (-1.65, coords.Y_MAX - 0.50, z + 2.52),
        (-1.65, coords.Y_MAX - 0.50, z + 3.14),
        (-4.55, coords.Y_MAX - 0.50, z + 3.14),
        (-5.55, coords.Y_MAX - 0.50, z + 3.14),
        (-5.55, coords.Y_MAX - 0.50, z + 0.30),
    ]
    b.add_pipe_run(left_branch, radius=0.115, mat="iron", flange_mat="brass", flange_spacing=0.95, segments=12)
    b.add_valve_wheel((-2.90, coords.Y_MAX - 0.66, z + 3.14), radius=0.16, mat="brass")

    # Vertical pressure riser ascending through Z1 slab from Z2 boilers right up to smokestack base
    b.add_pipe_run(
        [(sx + 0.36, sy + 0.25, z + 0.02), (sx + 0.36, sy + 0.25, z + CEIL_H + 0.04)],
        radius=0.13,
        mat="iron",
        flange_mat="brass",
        flange_spacing=0.88,
        segments=12,
    )

    b.finish()


def _build_z1_combat_dais_base(b: MeshBuilder, rx: float, ry: float, z: float) -> float:
    """Shared carved obsidian/iron combat dais with crimson-brass trim & twin braziers.

    Returns the Z elevation of the dais top deck.
    """
    z0 = z + 0.05
    # Lower octagonal carved obsidian tier
    b.add_cylinder((rx, ry, z0 + 0.075), 0.80, 0.76, 0.15, "obsidian", segments=8, bevel=0.018, smooth=False)
    # Glowing crimson-brass trim band around tier 1
    b.add_torus((rx, ry, z0 + 0.155), 0.73, 0.026, "crimson_trim", major_segs=16, minor_segs=6)

    # Upper octagonal obsidian combat stage
    b.add_cylinder((rx, ry, z0 + 0.21), 0.66, 0.63, 0.12, "obsidian", segments=8, bevel=0.016, smooth=False)
    # Bolted iron & brass rim brackets around the 8 corners
    for i in range(8):
        a = (i / 8.0) * 2.0 * math.pi + math.pi / 8.0
        bx = rx + 0.64 * math.cos(a)
        by = ry + 0.64 * math.sin(a)
        b.add_box((bx, by, z0 + 0.21), (0.10, 0.06, 0.14), "iron", rot_xyz=(0.0, 0.0, a), bevel=0.008)
        b.add_sphere((rx + 0.69 * math.cos(a), ry + 0.69 * math.sin(a), z0 + 0.22), 0.022, "brass", subdivisions=1)

    top_z = z0 + 0.27
    # Engraved inlaid crimson-brass floor sigil ring on top of the dais
    b.add_torus((rx, ry, top_z + 0.008), 0.48, 0.020, "brass", major_segs=20, minor_segs=6)
    b.add_torus((rx, ry, top_z + 0.006), 0.36, 0.018, "crimson_trim", major_segs=16, minor_segs=6)

    # Twin miniature iron braziers flanking front-left & front-right of the dais
    for side in (-1.0, 1.0):
        b.add_brazier((rx + side * 0.60, ry - 0.36, z0), scale=0.88, flame_mat="flame", ember_mat="ember")

    return top_z


def _build_z1_stations(coll, mats) -> None:
    """Build 8 bespoke competitive-programming combat daises at ROOM_COORDS_Z1."""
    for idx, (rx, ry, rz) in enumerate(coords.ROOM_COORDS_Z1):
        b = MeshBuilder(f"Z1_Station_{idx}", coll, mats)
        top_z = _build_z1_combat_dais_base(b, rx, ry, rz)

        if idx == 0:
            # Room 0 (Back-Left): Spiked Hexagonal Iron Demon Cage with trapped crimson crystal
            b.add_cylinder((rx, ry, top_z + 0.05), 0.34, 0.30, 0.10, "iron", segments=6, smooth=False)
            b.add_cylinder((rx, ry, top_z + 1.08), 0.30, 0.18, 0.14, "iron", segments=6, smooth=False)
            b.add_cylinder((rx, ry, top_z + 1.24), 0.18, 0.02, 0.22, "iron", segments=6, smooth=False)
            for i in range(6):
                a = (i / 6.0) * 2.0 * math.pi
                px, py = rx + 0.27 * math.cos(a), ry + 0.27 * math.sin(a)
                b.add_strut((px, py, top_z + 0.08), (px, py, top_z + 1.04), 0.024, 0.020, "iron", segments=8)
                # Outward defensive iron spikes at top crown
                b.add_strut(
                    (px, py, top_z + 1.04),
                    (rx + 0.42 * math.cos(a), ry + 0.42 * math.sin(a), top_z + 1.22),
                    0.022,
                    0.005,
                    "iron",
                    segments=6,
                )
            b.add_torus((rx, ry, top_z + 0.56), 0.29, 0.022, "brass", major_segs=18, minor_segs=6)
            # Levitating trapped crimson demon crystal inside the iron cage
            b.add_crystal((rx, ry, top_z + 0.56), 0.14, 0.56, "demon_crystal", sides=6, double_ended=True)

        elif idx == 1:
            # Room 1 (Back-Mid-Left): Twin Horned Split Obsidian Monolith with crimson rift core
            for side in (-1.0, 1.0):
                b.add_box(
                    (rx + side * 0.17, ry, top_z + 0.56),
                    (0.18, 0.22, 1.12),
                    "obsidian",
                    rot_xyz=(0.0, side * 0.11, 0.0),
                    bevel=0.02,
                )
                # Horned iron spire finial
                b.add_strut(
                    (rx + side * 0.22, ry, top_z + 1.08),
                    (rx + side * 0.34, ry, top_z + 1.38),
                    0.055,
                    0.012,
                    "iron",
                    segments=6,
                )
            # Glowing vertical crimson rift bar suspended between the split halves
            b.add_crystal((rx, ry, top_z + 0.62), 0.085, 0.72, "crimson_trim", sides=4, double_ended=True)
            b.add_torus((rx, ry, top_z + 0.66), 0.34, 0.022, "brass", major_segs=20, minor_segs=6, rot_xyz=(0.55, 0.35, 0.0))

        elif idx == 2:
            # Room 2 (Back-Mid-Right): Gothic Iron Runic Sigil Portal Archway
            for side in (-1.0, 1.0):
                b.add_box((rx + side * 0.34, ry, top_z + 0.48), (0.12, 0.14, 0.96), "iron", bevel=0.015)
                b.add_box((rx + side * 0.34, ry, top_z + 0.22), (0.16, 0.18, 0.07), "brass", bevel=0.01)
            b.add_pointed_arch(
                cx=rx,
                y_center=ry,
                z_spring=top_z + 0.88,
                span=0.72,
                rise=0.46,
                depth=0.14,
                thickness=0.11,
                mat="iron",
                trim_mat="brass",
                steps=6,
            )
            # Suspended glowing crimson-brass hexagram sigil medallion in center of arch
            b.add_torus((rx, ry, top_z + 0.66), 0.23, 0.024, "crimson_trim", major_segs=18, minor_segs=6, rot_xyz=(math.pi * 0.5, 0.0, 0.0))
            b.add_torus((rx, ry, top_z + 0.66), 0.15, 0.018, "brass", major_segs=6, minor_segs=6, rot_xyz=(math.pi * 0.5, 0.0, 0.0))
            b.add_sphere((rx, ry, top_z + 0.66), 0.085, "flame", subdivisions=1, smooth=False)

        elif idx == 3:
            # Room 3 (Back-Right): Dramatic Ruby-Obsidian Crystal Cluster Spire in Iron Collar
            b.add_cylinder((rx, ry, top_z + 0.10), 0.38, 0.34, 0.20, "iron", segments=8, bevel=0.015, smooth=False)
            b.add_torus((rx, ry, top_z + 0.18), 0.36, 0.028, "brass", major_segs=16, minor_segs=6)
            spires = [
                (0.0, 0.0, 0.17, 1.28, (0.04, -0.05, 0.2), "demon_crystal"),
                (-0.18, 0.08, 0.12, 0.92, (0.20, -0.26, 0.8), "obsidian"),
                (0.19, 0.06, 0.12, 0.96, (0.16, 0.28, 1.5), "demon_crystal"),
                (-0.12, -0.15, 0.11, 0.78, (-0.28, -0.16, 2.1), "demon_crystal"),
                (0.14, -0.14, 0.10, 0.74, (-0.25, 0.22, 0.4), "obsidian"),
            ]
            for ox, oy, cr, ch, tilt, cmat in spires:
                b.add_crystal((rx + ox, ry + oy, top_z + 0.14), cr, ch, cmat, sides=6, tilt_xyz=tilt)

        elif idx == 4:
            # Room 4 (Front-Right, compact silhouette): Chained Hellfire Anvil Altar + Floating Ember Core
            b.add_box((rx, ry, top_z + 0.24), (0.46, 0.32, 0.44), "obsidian", bevel=0.025)
            b.add_box((rx, ry, top_z + 0.48), (0.60, 0.38, 0.12), "iron", bevel=0.02)
            # Forged anvil horns
            b.add_cylinder((rx - 0.34, ry, top_z + 0.48), 0.11, 0.02, 0.24, "iron", segments=8, rot_xyz=(0.0, -math.pi * 0.5, 0.0), smooth=False)
            b.add_cylinder((rx + 0.34, ry, top_z + 0.48), 0.11, 0.02, 0.24, "iron", segments=8, rot_xyz=(0.0, math.pi * 0.5, 0.0), smooth=False)
            # Floating glowing hellfire polyhedron above the anvil
            b.add_sphere((rx, ry, top_z + 0.82), 0.16, "ember", subdivisions=1, smooth=False)
            b.add_torus((rx, ry, top_z + 0.82), 0.25, 0.020, "brass", major_segs=18, minor_segs=6, rot_xyz=(0.45, -0.30, 0.0))

        elif idx == 5:
            # Room 5 (Front-Mid-Right, compact silhouette): Iron Taloned Reliquary Cage with Blazing Orb
            b.add_cylinder((rx, ry, top_z + 0.16), 0.30, 0.22, 0.32, "iron", segments=8, bevel=0.015, smooth=False)
            for i in range(4):
                a = (i / 4.0) * 2.0 * math.pi + math.pi * 0.25
                p0 = (rx + 0.24 * math.cos(a), ry + 0.24 * math.sin(a), top_z + 0.28)
                p1 = (rx + 0.32 * math.cos(a), ry + 0.32 * math.sin(a), top_z + 0.66)
                p2 = (rx + 0.14 * math.cos(a), ry + 0.14 * math.sin(a), top_z + 0.98)
                b.add_strut(p0, p1, 0.042, 0.032, "iron", segments=8)
                b.add_strut(p1, p2, 0.032, 0.012, "brass", segments=8)
            b.add_sphere((rx, ry, top_z + 0.66), 0.19, "flame", subdivisions=2, smooth=True)
            b.add_torus((rx, ry, top_z + 0.66), 0.29, 0.022, "crimson_trim", major_segs=18, minor_segs=6, rot_xyz=(0.3, 0.4, 0.0))

        elif idx == 6:
            # Room 6 (Front-Mid-Left, compact silhouette): Shattered Hovering Runic Obsidian Pillar
            b.add_cylinder((rx, ry, top_z + 0.19), 0.24, 0.19, 0.38, "obsidian", segments=6, bevel=0.015, smooth=False)
            # Glowing crimson levitation gap + hovering upper fractured obelisk
            b.add_sphere((rx, ry, top_z + 0.48), 0.11, "crimson_trim", subdivisions=1, smooth=False)
            b.add_crystal((rx, ry, top_z + 0.78), 0.16, 0.56, "obsidian", sides=6, tilt_xyz=(0.06, -0.05, 0.2), double_ended=True)
            b.add_torus((rx, ry, top_z + 0.52), 0.30, 0.020, "crimson_trim", major_segs=18, minor_segs=6, rot_xyz=(0.22, -0.18, 0.0))
            b.add_torus((rx, ry, top_z + 0.76), 0.26, 0.018, "brass", major_segs=18, minor_segs=6, rot_xyz=(-0.28, 0.24, 0.0))

        else:
            # Room 7 (Front-Left, compact silhouette): Spiked Iron Demonic Seal Chalice
            b.add_cylinder((rx, ry, top_z + 0.14), 0.32, 0.16, 0.28, "iron", segments=8, smooth=False)
            b.add_cylinder((rx, ry, top_z + 0.34), 0.16, 0.30, 0.18, "iron", segments=8, smooth=False)
            b.add_torus((rx, ry, top_z + 0.43), 0.30, 0.025, "brass", major_segs=16, minor_segs=6)
            for i in range(6):
                a = (i / 6.0) * 2.0 * math.pi
                p0 = (rx + 0.28 * math.cos(a), ry + 0.28 * math.sin(a), top_z + 0.42)
                p1 = (rx + 0.40 * math.cos(a), ry + 0.40 * math.sin(a), top_z + 0.76)
                b.add_strut(p0, p1, 0.028, 0.008, "iron", segments=6)
            b.add_crystal((rx, ry, top_z + 0.66), 0.15, 0.54, "demon_crystal", sides=6, double_ended=True)
            b.add_torus((rx, ry, top_z + 0.72), 0.26, 0.018, "crimson_trim", major_segs=18, minor_segs=6, rot_xyz=(math.pi * 0.5, 0.0, 0.3))

        b.finish()


def _add_stepped_catwalk(
    b: MeshBuilder,
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    z_deck: float,
    z_floor: float,
    width: float = 0.44,
    curb_mat: str = "brass",
) -> None:
    """Elevated iron-grate catwalk span with low riveted curbs & stanchions."""
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    if length < 0.12:
        return
    ang = math.atan2(dy, dx)
    mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)

    # Main perforated-feel iron walkway deck
    b.add_box((mx, my, z_deck), (length, width, 0.048), "iron", rot_xyz=(0.0, 0.0, ang), bevel=0.008)
    # Side riveted curb rails (kept low so station silhouettes stay unobstructed)
    nx, ny = -math.sin(ang), math.cos(ang)
    for side in (-1.0, 1.0):
        ox = side * (width * 0.5 - 0.025) * nx
        oy = side * (width * 0.5 - 0.025) * ny
        b.add_box((mx + ox, my + oy, z_deck + 0.042), (length, 0.042, 0.052), curb_mat, rot_xyz=(0.0, 0.0, ang), bevel=0.006)
    # Cross tread ribs along the catwalk
    n_treads = max(3, int(length / 0.22))
    ux, uy = dx / length, dy / length
    for i in range(1, n_treads):
        t = (i / n_treads) - 0.5
        tx = mx + t * length * ux
        ty = my + t * length * uy
        b.add_box((tx, ty, z_deck + 0.028), (0.032, width - 0.08, 0.016), "iron", rot_xyz=(0.0, 0.0, ang))
    # Support stanchion legs down to the floor
    h_leg = max(0.05, z_deck - z_floor)
    for frac in (-0.34, 0.34):
        lx = mx + frac * length * ux
        ly = my + frac * length * uy
        for side in (-1.0, 1.0):
            b.add_box(
                (lx + side * (width * 0.42) * nx, ly + side * (width * 0.42) * ny, z_floor + h_leg * 0.5),
                (0.055, 0.055, h_leg),
                "iron",
            )


def _build_z1_catwalks_and_chains(coll, mats) -> None:
    z = coords.Z1
    z_floor = z + 0.05
    z_deck = z + 0.165
    b = MeshBuilder("Z1_Catwalks_And_Chains", coll, mats)

    # Catwalks linking the 8 combat stations cleanly between dais edges (radius 0.80)
    # Back row: 0 -> 1 -> 2 -> 3
    for x0, x1 in ((-2.82, -1.98), (-0.42, 0.42), (1.98, 2.82)):
        _add_stepped_catwalk(b, (x0, coords.ROW_BACK_Y), (x1, coords.ROW_BACK_Y), z_deck, z_floor)
    # Front row: 7 <- 6 <- 5 <- 4
    for x0, x1 in ((-2.82, -1.98), (-0.42, 0.42), (1.98, 2.82)):
        _add_stepped_catwalk(b, (x0, coords.ROW_FRONT_Y), (x1, coords.ROW_FRONT_Y), z_deck, z_floor)
    # Cross-bridges spanning the glowing central drainage grate: 3 <-> 4 and 0 <-> 7
    _add_stepped_catwalk(b, (3.6, coords.ROW_FRONT_Y + 0.78), (3.6, coords.ROW_BACK_Y - 0.78), z_deck + 0.04, z_floor, width=0.46)
    _add_stepped_catwalk(b, (-3.6, coords.ROW_FRONT_Y + 0.78), (-3.6, coords.ROW_BACK_Y - 0.78), z_deck + 0.04, z_floor, width=0.46)
    # Elevator landing L-bridge into Room 7 (stays cleanly right of ELEV_CLEAR_X)
    _add_stepped_catwalk(b, (-4.38, -2.35), (-4.38, coords.ROW_FRONT_Y), z_deck - 0.02, z_floor, width=0.38)
    _add_stepped_catwalk(b, (-4.52, coords.ROW_FRONT_Y), (-4.24, coords.ROW_FRONT_Y), z_deck - 0.02, z_floor, width=0.38)
    # Center furnace approach bridge over the central grate
    _add_stepped_catwalk(b, (0.0, -0.35), (0.0, 1.98), z_deck + 0.03, z_floor, width=0.52)

    # Hanging sculpted iron chains suspended from ceiling vault ribs in clear negative spaces
    chain_specs = [
        (-4.75, 2.15, 1.45),
        (-2.40, 2.25, 1.75),
        (-1.12, 1.95, 1.25),
        (1.12, 1.95, 1.35),
        (2.40, 2.25, 1.80),
        (4.75, 2.15, 1.50),
        (-4.80, 0.15, 1.35),
        (-2.40, 0.10, 1.10),
        (2.40, 0.10, 1.15),
        (4.85, 0.25, 1.40),
    ]
    for cx, cy, clen in chain_specs:
        b.add_hanging_chain((cx, cy, z + CEIL_H - 0.08), clen, mat="iron", link_r=0.046, wire_r=0.015, add_hook=True)

    b.finish()


# ===========================================================================
# COLLECTION 2: RH_Vault_Z2 (Abyssal Boiler Vault — Deep Bosses)
# ===========================================================================
def _build_z2_floor_and_rift(coll, mats) -> None:
    z = coords.Z2
    z_top = z + 0.06
    b = MeshBuilder("Z2_VolcanicFloor_And_Rift", coll, mats)

    # Wide central abyssal violet-crimson rift channel centered at (0.0, 0.10)
    # matching KEY_LIGHTS_3D["rift_z2"] = (0.0, 0.1, Z2 + 0.35)
    trench_main = (-4.38, 4.65, -0.30, 0.50)
    trench_left = (-2.60, -2.20, -2.50, 2.35)
    trench_right = (2.20, 2.60, -2.50, 2.35)
    trenches = [trench_main, trench_left, trench_right]

    _add_notched_floor_deck(b, z + 0.004, z_top, "volcanic_slate", trenches)

    # Violet-crimson subterranean rift glow under heavy diamond-braced cast-iron grates
    _add_glowing_grate_trench(b, *trench_main, z + 0.004, z_top, "rift_violet", bar_pitch=0.17, diamond=True)
    for tx0, tx1 in ((-2.60, -2.20), (2.20, 2.60)):
        _add_glowing_grate_trench(b, tx0, tx1, -2.50, -0.30, z + 0.004, z_top, "rift_violet", bar_pitch=0.18)
        _add_glowing_grate_trench(b, tx0, tx1, 0.50, 2.35, z + 0.004, z_top, "rift_violet", bar_pitch=0.18)

    # Central octagonal abyssal rift collar right at (0.0, 0.10) with glowing amethyst crystals
    rx, ry = 0.0, 0.10
    b.add_torus((rx, ry, z_top + 0.022), 0.58, 0.042, "iron", major_segs=8, minor_segs=6, smooth=False)
    b.add_torus((rx, ry, z_top + 0.036), 0.50, 0.022, "amethyst", major_segs=16, minor_segs=6)
    for i in range(6):
        a = (i / 6.0) * 2.0 * math.pi + 0.25
        b.add_crystal(
            (rx + 0.24 * math.cos(a), ry + 0.24 * math.sin(a), z + 0.02),
            0.055,
            0.22 + 0.06 * (i % 2),
            "amethyst",
            sides=5,
            tilt_xyz=(0.25 * math.sin(a), -0.25 * math.cos(a), a),
        )

    b.finish()


def _build_z2_boiler_drums_and_vault(coll, mats) -> None:
    """Deep riveted brass boiler drums & heavy structural vault ribs on Z2."""
    z = coords.Z2
    wall_y = coords.Y_MAX - 0.16
    b = MeshBuilder("Z2_Boiler_Drums_And_Vault", coll, mats)

    # Heavy cast-iron vault columns & ceiling ribs
    for rx in (-4.88, -2.40, 0.0, 2.40, 4.88):
        b.add_box((rx, 0.08, z + CEIL_H - 0.11), (0.20, coords.DEPTH_Y - 0.35, 0.20), "iron", bevel=0.015)
        b.add_strut((rx, wall_y - 0.18, z + CEIL_H - 0.90), (rx, wall_y - 1.05, z + CEIL_H - 0.14), 0.075, 0.065, "iron", segments=8)
    for ty in (2.05, 0.10, -1.85):
        b.add_box((0.0, ty, z + CEIL_H - 0.07), (coords.WIDTH_X - 0.35, 0.13, 0.13), "iron", bevel=0.01)

    for px in (-2.40, 2.40):
        b.add_box((px, wall_y - 0.06, z + CEIL_H * 0.5), (0.34, 0.34, CEIL_H - 0.10), "iron", bevel=0.02)
        for rz in (0.85, 1.85, 2.85):
            b.add_box((px, wall_y - 0.22, z + rz), (0.38, 0.07, 0.09), "brass", bevel=0.01)

    # 1. Monumental Central Horizontal Riveted Brass Boiler Drum (centered at x=0, y=2.56)
    bx, by, bz = 0.0, coords.Y_MAX - 0.62, z + 1.66
    drum_len = 2.18
    drum_r = 0.56
    # Main cylindrical boiler shell (along X)
    b.add_cylinder((bx, by, bz), drum_r, drum_r, drum_len, "boiler_brass", segments=24, rot_xyz=(0.0, math.pi * 0.5, 0.0))
    # Domed riveted end-caps
    for side in (-1.0, 1.0):
        b.add_sphere(
            (bx + side * (drum_len * 0.5), by, bz),
            drum_r,
            "boiler_brass",
            subdivisions=2,
            scale_xyz=(0.38, 1.0, 1.0),
            smooth=True,
        )
    # 5 heavy riveted dark-iron & brass boiler belly straps
    for sx_off in (-0.96, -0.48, 0.0, 0.48, 0.96):
        b.add_torus(
            (bx + sx_off, by, bz),
            drum_r + 0.018,
            0.032,
            "iron",
            major_segs=24,
            minor_segs=6,
            rot_xyz=(0.0, math.pi * 0.5, 0.0),
        )
        # Brass rivet studs around front arc of each strap
        for k in range(-3, 4):
            ang = k * 0.34
            ry_p = by - (drum_r + 0.048) * math.cos(ang)
            rz_p = bz + (drum_r + 0.048) * math.sin(ang)
            b.add_sphere((bx + sx_off, ry_p, rz_p), 0.020, "brass", subdivisions=1)

    # Heavy forged-iron cradle saddles supporting the central boiler
    for sx_off in (-0.68, 0.68):
        b.add_box((bx + sx_off, by, z + 0.62), (0.28, 0.92, 1.12), "iron", bevel=0.025)
        b.add_box((bx + sx_off, by, z + 0.14), (0.40, 1.08, 0.18), "basalt", bevel=0.02)

    # Glowing violet-crimson subterranean firebox hearth right beneath the central boiler!
    b.add_box((bx, by - 0.10, z + 0.60), (0.98, 0.52, 0.72), "iron", bevel=0.02)
    b.add_box((bx, by - 0.34, z + 0.60), (0.76, 0.08, 0.48), "rift_violet")
    for gx in (-0.27, -0.09, 0.09, 0.27):
        b.add_box((bx + gx, by - 0.38, z + 0.60), (0.032, 0.045, 0.50), "iron")

    # Twin top steam domes & brass pressure dial on central boiler
    for sx_off in (-0.52, 0.52):
        b.add_cylinder((bx + sx_off, by, bz + drum_r + 0.16), 0.22, 0.20, 0.36, "boiler_brass", segments=16)
        b.add_sphere((bx + sx_off, by, bz + drum_r + 0.34), 0.20, "boiler_brass", subdivisions=2, scale_xyz=(1.0, 1.0, 0.55))
        b.add_torus((bx + sx_off, by, bz + drum_r + 0.04), 0.23, 0.028, "iron", major_segs=16, minor_segs=6)
    # Front circular brass boiler pressure gauge
    b.add_cylinder((bx, by - drum_r - 0.05, bz + 0.08), 0.22, 0.22, 0.09, "brass", segments=18, rot_xyz=(math.pi * 0.5, 0.0, 0.0))
    b.add_cylinder((bx, by - drum_r - 0.09, bz + 0.08), 0.15, 0.15, 0.04, "amethyst", segments=16, rot_xyz=(math.pi * 0.5, 0.0, 0.0))

    # 2. Twin Towering Vertical Riveted Brass Pressure Boilers (Back-Left & Back-Right)
    for vx in (-4.92, 4.92):
        vy = coords.Y_MAX - 0.64
        vr = 0.48
        vh = 2.42
        # Heavy basalt + iron pedestal ring
        b.add_cylinder((vx, vy, z + 0.16), vr + 0.12, vr + 0.06, 0.24, "basalt", segments=12, bevel=0.02, smooth=False)
        # Main vertical riveted brass drum
        b.add_cylinder((vx, vy, z + 0.28 + vh * 0.5), vr, vr, vh, "boiler_brass", segments=22)
        b.add_sphere((vx, vy, z + 0.28 + vh), vr, "boiler_brass", subdivisions=2, scale_xyz=(1.0, 1.0, 0.52))
        # Iron reinforcement bands & rivets
        for rz in (0.65, 1.35, 2.05, 2.65):
            b.add_torus((vx, vy, z + rz), vr + 0.02, 0.028, "iron", major_segs=22, minor_segs=6)
            for k in range(8):
                a = (k / 8.0) * 2.0 * math.pi
                b.add_sphere((vx + (vr + 0.045) * math.cos(a), vy + (vr + 0.045) * math.sin(a), z + rz), 0.018, "brass", subdivisions=1)
        # Glowing vertical amethyst pressure sight-glass tube facing forward (-Y)
        b.add_cylinder((vx, vy - vr - 0.07, z + 1.50), 0.055, 0.055, 1.18, "amethyst", segments=12)
        for sz in (0.90, 1.50, 2.10):
            b.add_box((vx, vy - vr - 0.05, z + sz), (0.16, 0.14, 0.07), "iron", bevel=0.01)

    # 3. Upper Secondary Horizontal Condenser Drums tucked neatly behind Rooms 1 & 2
    for cx in (-2.40, 2.40):
        cy = coords.Y_MAX - 0.46
        cz = z + 2.74
        b.add_cylinder((cx, cy, cz), 0.27, 0.27, 1.18, "boiler_brass", segments=18, rot_xyz=(0.0, math.pi * 0.5, 0.0))
        for side in (-1.0, 1.0):
            b.add_sphere((cx + side * 0.59, cy, cz), 0.27, "boiler_brass", subdivisions=2, scale_xyz=(0.4, 1.0, 1.0))
            b.add_torus((cx + side * 0.32, cy, cz), 0.285, 0.024, "iron", major_segs=18, minor_segs=6, rot_xyz=(0.0, math.pi * 0.5, 0.0))

    # Left gable wall heavy structural iron pilasters
    for ly in (1.35, -0.65):
        b.add_box((FLOOR_X_MIN + 0.12, ly, z + CEIL_H * 0.5), (0.22, 0.26, CEIL_H - 0.12), "iron", bevel=0.015)

    b.finish()


def _build_z2_pressure_pipes(coll, mats) -> None:
    """Massive bolted iron pressure pipes linking all Z2 boiler drums & risers."""
    z = coords.Z2
    sx, sy = coords.SMOKESTACK_XY  # (4.85, 2.35)
    b = MeshBuilder("Z2_Pressure_Pipes", coll, mats)

    # Overhead main high-pressure header pipe connecting all 3 boiler drums -> rising to Z1
    header = [
        (-4.92, coords.Y_MAX - 0.64, z + 2.95),
        (-4.92, coords.Y_MAX - 0.64, z + 3.28),
        (-0.52, coords.Y_MAX - 0.62, z + 3.28),
        (0.52, coords.Y_MAX - 0.62, z + 3.28),
        (4.92, coords.Y_MAX - 0.64, z + 3.28),
        (sx + 0.36, sy + 0.25, z + 3.28),
        (sx + 0.36, sy + 0.25, z + CEIL_H + 0.04),
    ]
    b.add_pipe_run(header, radius=0.165, mat="iron", flange_mat="brass", flange_spacing=0.92, segments=14)

    # Twin vertical steam risers from central boiler domes into overhead header
    for dx in (-0.52, 0.52):
        b.add_pipe_run(
            [(dx, coords.Y_MAX - 0.62, z + 2.52), (dx, coords.Y_MAX - 0.62, z + 3.28)],
            radius=0.12,
            mat="iron",
            flange_mat="brass",
            flange_spacing=0.40,
            segments=12,
        )

    # Mid-level horizontal feedwater manifold linking left/center/right boilers
    mid_pipe = [
        (-4.44, coords.Y_MAX - 0.64, z + 1.66),
        (-1.12, coords.Y_MAX - 0.62, z + 1.66),
    ]
    b.add_pipe_run(mid_pipe, radius=0.135, mat="iron", flange_mat="brass", flange_spacing=0.85, segments=14)
    b.add_pipe_run(
        [(1.12, coords.Y_MAX - 0.62, z + 1.66), (4.44, coords.Y_MAX - 0.64, z + 1.66)],
        radius=0.135,
        mat="iron",
        flange_mat="brass",
        flange_spacing=0.85,
        segments=14,
    )

    # Prominent brass spoked pressure valve wheels along the mid-level pipes
    for vx in (-3.30, -1.65, 1.65, 3.30):
        b.add_valve_wheel((vx, coords.Y_MAX - 0.80, z + 1.66), radius=0.18, mat="brass")

    # Twin abyssal rift siphon pipes plunging from central boiler down into the violet rift trench
    for side in (-1.0, 1.0):
        siphon = [
            (side * 0.92, coords.Y_MAX - 0.62, z + 1.24),
            (side * 0.92, coords.Y_MAX - 1.15, z + 1.24),
            (side * 0.92, coords.Y_MAX - 1.15, z + 0.16),
            (side * 0.72, 0.35, z + 0.16),
        ]
        b.add_pipe_run(siphon, radius=0.105, mat="iron", flange_mat="brass", flange_spacing=0.75, segments=12)

    # Heavy left-wall vertical pressure loop (well behind the elevator shaft)
    left_loop = [
        (-5.68, 2.35, z + 0.14),
        (-5.68, 2.35, z + 3.05),
        (-5.68, -0.55, z + 3.05),
        (-5.68, -0.55, z + 0.14),
    ]
    b.add_pipe_run(left_loop, radius=0.125, mat="iron", flange_mat="brass", flange_spacing=0.90, segments=12)
    b.add_valve_wheel((-5.50, 0.90, z + 3.05), radius=0.17, mat="brass", rot_xyz=(0.0, math.pi * 0.5, 0.0))

    b.finish()


def _build_z2_boss_pedestal_base(b: MeshBuilder, rx: float, ry: float, z: float, grand: bool = False) -> float:
    """Grander heavy iron-and-basalt boss pedestal with dual amethyst/ember runic rings."""
    z0 = z + 0.055
    s = 1.08 if grand else 1.0
    # Tier 1: Massive beveled basalt foundation octagon
    b.add_cylinder((rx, ry, z0 + 0.085), 0.85 * s, 0.80 * s, 0.17, "basalt", segments=8, bevel=0.02, smooth=False)
    # Lower glowing ember-crimson runic ring
    b.add_torus((rx, ry, z0 + 0.175), 0.77 * s, 0.025, "crimson_trim", major_segs=20, minor_segs=6)

    # Tier 2: Heavy riveted dark-iron collar & basalt plinth
    b.add_cylinder((rx, ry, z0 + 0.245), 0.73 * s, 0.68 * s, 0.14, "iron", segments=8, bevel=0.018, smooth=False)
    # Tier 3: Carved basalt boss stage crown
    b.add_cylinder((rx, ry, z0 + 0.345), 0.64 * s, 0.61 * s, 0.10, "basalt", segments=8, bevel=0.015, smooth=False)

    top_z = z0 + 0.395
    # Upper luminous amethyst runic ring + burnished brass inner halo
    b.add_torus((rx, ry, top_z + 0.012), 0.56 * s, 0.028, "amethyst", major_segs=24, minor_segs=6)
    b.add_torus((rx, ry, top_z + 0.008), 0.40 * s, 0.020, "brass", major_segs=20, minor_segs=6)

    # Heavy forged iron claw-buttresses gripping the pedestal sides
    n_claws = 8 if grand else 4
    for i in range(n_claws):
        a = (i / n_claws) * 2.0 * math.pi + math.pi * 0.25
        p_foot = (rx + 0.87 * s * math.cos(a), ry + 0.87 * s * math.sin(a), z0 + 0.06)
        p_top = (rx + 0.62 * s * math.cos(a), ry + 0.62 * s * math.sin(a), top_z + 0.05)
        b.add_strut(p_foot, p_top, 0.062, 0.044, "iron", segments=6, smooth=False)
        # Corner iron pylon tip with glowing amethyst cap
        if i % (2 if grand else 1) == 0:
            px = rx + 0.64 * s * math.cos(a)
            py = ry + 0.64 * s * math.sin(a)
            b.add_cylinder((px, py, top_z + 0.14), 0.048, 0.036, 0.24, "iron", segments=6, smooth=False)
            b.add_crystal((px, py, top_z + 0.25), 0.038, 0.14, "amethyst", sides=5)

    return top_z


def _build_z2_boss_stations(coll, mats) -> None:
    """Build 7 grand abyssal boss pedestals + final commanding Boss Crucible on Room 7."""
    for idx, (rx, ry, rz) in enumerate(coords.ROOM_COORDS_Z2):
        is_final = idx == 7
        name = "Z2_BossCrucible_7" if is_final else f"Z2_BossStation_{idx}"
        b = MeshBuilder(name, coll, mats)
        top_z = _build_z2_boss_pedestal_base(b, rx, ry, rz, grand=is_final)

        if idx == 0:
            # Room 0 (Back-Left): Twin Basalt Obelisk Gate + Suspended Amethyst Gear Ring
            for side in (-1.0, 1.0):
                b.add_box((rx + side * 0.34, ry, top_z + 0.58), (0.18, 0.22, 1.16), "basalt", bevel=0.02)
                b.add_box((rx + side * 0.34, ry, top_z + 1.18), (0.24, 0.26, 0.09), "brass", bevel=0.015)
            b.add_box((rx, ry, top_z + 1.26), (0.94, 0.24, 0.14), "iron", bevel=0.02)
            b.add_torus((rx, ry, top_z + 0.66), 0.24, 0.032, "amethyst", major_segs=20, minor_segs=6, rot_xyz=(math.pi * 0.5, 0.0, 0.0))
            b.add_torus((rx, ry, top_z + 0.66), 0.16, 0.024, "brass", major_segs=12, minor_segs=6, rot_xyz=(math.pi * 0.5, 0.0, 0.0))

        elif idx == 1:
            # Room 1 (Back-Mid-Left): Riveted Spherical Iron Boss Containment Cage + Amethyst Heart
            b.add_cylinder((rx, ry, top_z + 0.16), 0.30, 0.24, 0.32, "iron", segments=8, smooth=False)
            cz = top_z + 0.78
            for i in range(4):
                a = (i / 4.0) * math.pi
                b.add_torus((rx, ry, cz), 0.36, 0.026, "iron", major_segs=20, minor_segs=6, rot_xyz=(math.pi * 0.5, 0.0, a))
            b.add_torus((rx, ry, cz), 0.37, 0.024, "brass", major_segs=20, minor_segs=6)
            b.add_crystal((rx, ry, cz), 0.16, 0.52, "amethyst", sides=6, double_ended=True)

        elif idx == 2:
            # Room 2 (Back-Mid-Right): Abyssal Throne Altar + Twin Boiler Horns + Ember-Amethyst Prism
            b.add_box((rx, ry + 0.12, top_z + 0.42), (0.58, 0.26, 0.84), "basalt", bevel=0.025)
            b.add_box((rx, ry, top_z + 0.18), (0.52, 0.42, 0.36), "iron", bevel=0.02)
            for side in (-1.0, 1.0):
                p0 = (rx + side * 0.26, ry + 0.08, top_z + 0.78)
                p1 = (rx + side * 0.44, ry + 0.02, top_z + 1.12)
                p2 = (rx + side * 0.30, ry - 0.04, top_z + 1.38)
                b.add_strut(p0, p1, 0.065, 0.045, "boiler_brass", segments=10)
                b.add_strut(p1, p2, 0.045, 0.015, "iron", segments=8)
            b.add_crystal((rx, ry - 0.04, top_z + 0.72), 0.14, 0.54, "rift_violet", sides=6, double_ended=True)

        elif idx == 3:
            # Room 3 (Back-Right): Riveted Brass-and-Basalt Pressure Spire + 3 Tilted Amethyst Rings
            b.add_cylinder((rx, ry, top_z + 0.62), 0.22, 0.10, 1.24, "basalt", segments=8, bevel=0.015, smooth=False)
            b.add_cylinder((rx, ry, top_z + 0.20), 0.28, 0.24, 0.22, "boiler_brass", segments=12, smooth=False)
            for rz_off, tilt in ((0.44, (0.35, 0.20, 0.0)), (0.74, (-0.30, 0.35, 0.5)), (1.02, (0.28, -0.32, 1.0))):
                b.add_torus((rx, ry, top_z + rz_off), 0.30, 0.022, "amethyst", major_segs=20, minor_segs=6, rot_xyz=tilt)
            b.add_sphere((rx, ry, top_z + 1.30), 0.11, "boss_core", subdivisions=1, smooth=False)

        elif idx == 4:
            # Room 4 (Front-Right, compact): Forged Iron Boss Cauldron + Violet-Ember Core
            b.add_cylinder((rx, ry, top_z + 0.26), 0.22, 0.34, 0.48, "iron", segments=12, smooth=False)
            b.add_torus((rx, ry, top_z + 0.48), 0.34, 0.032, "boiler_brass", major_segs=18, minor_segs=6)
            b.add_sphere((rx, ry, top_z + 0.54), 0.24, "rift_violet", subdivisions=2, scale_xyz=(1.0, 1.0, 0.55))
            b.add_crystal((rx, ry, top_z + 0.78), 0.11, 0.42, "amethyst", sides=5, double_ended=True)

        elif idx == 5:
            # Room 5 (Front-Mid-Right, compact): Basalt Rune Prism + Floating Brass Armillary Sphere
            b.add_cylinder((rx, ry, top_z + 0.22), 0.26, 0.20, 0.44, "basalt", segments=8, bevel=0.015, smooth=False)
            cz = top_z + 0.72
            b.add_torus((rx, ry, cz), 0.28, 0.020, "brass", major_segs=20, minor_segs=6, rot_xyz=(0.6, 0.2, 0.0))
            b.add_torus((rx, ry, cz), 0.24, 0.020, "brass", major_segs=20, minor_segs=6, rot_xyz=(-0.5, 0.7, 0.4))
            b.add_torus((rx, ry, cz), 0.20, 0.018, "amethyst", major_segs=18, minor_segs=6, rot_xyz=(0.2, -0.6, 1.1))
            b.add_sphere((rx, ry, cz), 0.12, "boss_core", subdivisions=2)

        elif idx == 6:
            # Room 6 (Front-Mid-Left, compact): Twin-Piston Iron Relic Forge Clamping Fractured Crystal
            for side in (-1.0, 1.0):
                b.add_cylinder((rx + side * 0.28, ry, top_z + 0.36), 0.11, 0.10, 0.72, "iron", segments=10, smooth=False)
                b.add_cylinder((rx + side * 0.28, ry, top_z + 0.52), 0.13, 0.13, 0.08, "boiler_brass", segments=10, smooth=False)
                b.add_strut((rx + side * 0.22, ry, top_z + 0.56), (rx + side * 0.08, ry, top_z + 0.56), 0.032, 0.032, "brass", segments=8)
            b.add_crystal((rx, ry, top_z + 0.58), 0.15, 0.64, "amethyst", sides=6, tilt_xyz=(0.08, -0.06, 0.4), double_ended=True)

        else:
            # ===============================================================
            # ROOM 7 (Front-Left): COMMANDING FINAL BOSS CRUCIBLE!
            # Monumental stepped crucible cauldron + blazing nexus crystal +
            # soaring 4-ribbed open gothic iron-and-brass crown arch!
            # ===============================================================
            # Four miniature violet-flame abyssal corner braziers
            for i in range(4):
                a = (i / 4.0) * 2.0 * math.pi + math.pi * 0.25
                b.add_brazier(
                    (rx + 0.76 * math.cos(a), ry + 0.76 * math.sin(a), rz + 0.055),
                    scale=0.82,
                    flame_mat="amethyst",
                    ember_mat="rift_violet",
                )

            # Massive riveted brass-and-iron Crucible Cauldron on 4 forged iron feet
            for i in range(4):
                a = (i / 4.0) * 2.0 * math.pi
                b.add_strut(
                    (rx + 0.38 * math.cos(a), ry + 0.38 * math.sin(a), top_z),
                    (rx + 0.26 * math.cos(a), ry + 0.26 * math.sin(a), top_z + 0.26),
                    0.068,
                    0.052,
                    "iron",
                    segments=8,
                )
            b.add_cylinder((rx, ry, top_z + 0.34), 0.30, 0.44, 0.34, "iron", segments=16, smooth=False)
            b.add_torus((rx, ry, top_z + 0.28), 0.37, 0.030, "boiler_brass", major_segs=20, minor_segs=6)
            b.add_torus((rx, ry, top_z + 0.50), 0.44, 0.036, "brass", major_segs=22, minor_segs=6)
            b.add_torus((rx, ry, top_z + 0.40), 0.40, 0.022, "amethyst", major_segs=20, minor_segs=6)

            # Churning crimson-magenta-violet boss energy pool brimming in the crucible
            b.add_sphere((rx, ry, top_z + 0.52), 0.35, "boss_core", subdivisions=2, scale_xyz=(1.0, 1.0, 0.35))

            # Levitating faceted Boss Nexus Crystal orbited by twin tilted runic halos
            cz = top_z + 0.96
            b.add_crystal((rx, ry, cz), 0.19, 0.62, "boss_core", sides=6, double_ended=True)
            b.add_torus((rx, ry, cz), 0.36, 0.025, "amethyst", major_segs=24, minor_segs=6, rot_xyz=(0.48, -0.32, 0.0))
            b.add_torus((rx, ry, cz), 0.42, 0.022, "brass", major_segs=24, minor_segs=6, rot_xyz=(-0.42, 0.38, 0.5))

            # Soaring 4-ribbed open gothic iron-and-brass crucible crown arching overhead
            # (open lattice design so it looks monumental without blocking Room 0 behind!)
            for i in range(4):
                a = (i / 4.0) * 2.0 * math.pi + math.pi * 0.25
                ca, sa = math.cos(a), math.sin(a)
                p0 = (rx + 0.58 * ca, ry + 0.58 * sa, top_z + 0.02)
                p1 = (rx + 0.64 * ca, ry + 0.64 * sa, top_z + 0.72)
                p2 = (rx + 0.46 * ca, ry + 0.46 * sa, top_z + 1.24)
                p3 = (rx + 0.12 * ca, ry + 0.12 * sa, top_z + 1.46)
                b.add_strut(p0, p1, 0.056, 0.048, "iron", segments=8)
                b.add_strut(p1, p2, 0.048, 0.038, "boiler_brass", segments=8)
                b.add_strut(p2, p3, 0.038, 0.024, "iron", segments=8)
                # Riveted brass elbow collar
                b.add_sphere(p1, 0.068, "brass", subdivisions=1)

            # Crown finial ring & boss spire apex
            b.add_torus((rx, ry, top_z + 1.44), 0.15, 0.028, "brass", major_segs=16, minor_segs=6)
            b.add_crystal((rx, ry, top_z + 1.44), 0.07, 0.28, "amethyst", sides=6)

        b.finish()


def _build_z2_catwalks_and_chains(coll, mats) -> None:
    z = coords.Z2
    z_floor = z + 0.055
    z_deck = z + 0.19
    b = MeshBuilder("Z2_Catwalks_And_Chains", coll, mats)

    # Heavy riveted dark-iron & boiler-brass catwalks linking all 8 boss pedestals
    for x0, x1 in ((-2.76, -2.04), (-0.36, 0.36), (2.04, 2.76)):
        _add_stepped_catwalk(b, (x0, coords.ROW_BACK_Y), (x1, coords.ROW_BACK_Y), z_deck, z_floor, width=0.46, curb_mat="boiler_brass")
    for x0, x1 in ((-2.68, -2.04), (-0.36, 0.36), (2.04, 2.76)):
        _add_stepped_catwalk(b, (x0, coords.ROW_FRONT_Y), (x1, coords.ROW_FRONT_Y), z_deck, z_floor, width=0.46, curb_mat="boiler_brass")

    # Cross-rift iron bridges over the glowing violet chasm
    _add_stepped_catwalk(b, (3.6, coords.ROW_FRONT_Y + 0.84), (3.6, coords.ROW_BACK_Y - 0.84), z_deck + 0.04, z_floor, width=0.48, curb_mat="boiler_brass")
    _add_stepped_catwalk(b, (-3.6, coords.ROW_FRONT_Y + 0.90), (-3.6, coords.ROW_BACK_Y - 0.84), z_deck + 0.04, z_floor, width=0.48, curb_mat="boiler_brass")

    # Ornate elevator landing L-bridge straight into the Final Boss Crucible (Room 7)
    _add_stepped_catwalk(b, (-4.38, -2.35), (-4.38, coords.ROW_FRONT_Y), z_deck - 0.02, z_floor, width=0.38, curb_mat="brass")
    _add_stepped_catwalk(b, (-4.52, coords.ROW_FRONT_Y), (-4.28, coords.ROW_FRONT_Y), z_deck - 0.02, z_floor, width=0.38, curb_mat="brass")

    # Hanging heavy abyssal chains in negative spaces flanking boilers & rift
    chain_specs = [
        (-4.15, 2.15, 1.35),
        (-2.40, 2.05, 1.50),
        (2.40, 2.05, 1.50),
        (4.15, 2.15, 1.35),
        (-2.40, 0.10, 1.15),
        (2.40, 0.10, 1.15),
        (4.90, 0.20, 1.45),
    ]
    for cx, cy, clen in chain_specs:
        b.add_hanging_chain((cx, cy, z + CEIL_H - 0.08), clen, mat="iron", link_r=0.052, wire_r=0.017, add_hook=True)

    b.finish()


# ===========================================================================
# Public Entry Point
# ===========================================================================
def build_basement() -> Tuple[object, object]:
    """Create ``RH_Basement_Z1`` and ``RH_Vault_Z2`` inside live Blender."""
    coll_z1 = coords.get_or_create_collection(coords.COLL_Z1, clear=True)
    coll_z2 = coords.get_or_create_collection(coords.COLL_Z2, clear=True)
    mats = _build_materials()

    # Demon Basement 1 (Z = Z1)
    _build_z1_floor_and_grates(coll_z1, mats)
    _build_z1_gothic_arcade_and_vault(coll_z1, mats)
    _build_z1_blast_furnace(coll_z1, mats)
    _build_z1_exhaust_pipes(coll_z1, mats)
    _build_z1_stations(coll_z1, mats)
    _build_z1_catwalks_and_chains(coll_z1, mats)

    # Abyssal Boiler Vault (Z = Z2)
    _build_z2_floor_and_rift(coll_z2, mats)
    _build_z2_boiler_drums_and_vault(coll_z2, mats)
    _build_z2_pressure_pipes(coll_z2, mats)
    _build_z2_boss_stations(coll_z2, mats)
    _build_z2_catwalks_and_chains(coll_z2, mats)

    return coll_z1, coll_z2


if __name__ == "__main__":
    build_basement()
