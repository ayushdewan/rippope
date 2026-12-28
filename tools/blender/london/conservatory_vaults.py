"""London atlas, chapters 5 and 6: the Kew Palm House in its gardens and the Royal Ledger Vaults in their precinct.

`build_conservatory_vaults()` fills the collection `LDN_ConsVaults`:
  - Kew (`DISTRICTS[5]`): curvilinear glasshouse with palms inside, on a terrace; lawns, gravel walks, a lily pond with a
    jet, box parterres, clipped yews, a gardener with his barrow and visitors under parasols.
  - The Bank (`DISTRICTS[6]`): fortress with portico, sculptured pediment and ribbed rotunda; paved forecourt, rusticated
    screen walls, statues on the parapet, sentries in their boxes, and a bullion wagon with mounted escort.

Blender 5.3.1: no `use_auto_smooth`, no Musgrave.
"""

from __future__ import annotations

import math
import os
import sys
from typing import Dict, List, Optional, Sequence, Tuple

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

try:
    import london_coords as LC
    import engraving_style as ES
except ImportError:
    from .. import london_coords as LC  # type: ignore
    from .. import engraving_style as ES  # type: ignore

from victorian_kit import LONDON_S  # noqa: E402
from district_cutaways.ch05_kew_conservatory import _Garden  # noqa: E402
from district_cutaways.ch06_ledger_vaults import _Bank  # noqa: E402

Vec3 = Tuple[float, float, float]


def _no_ink():
    """Shared collection whose objects are coloured but not outlined; other modules fill it too, so never clear it."""
    return LC.get_or_create_collection("NoInk", clear=False)


# ---------------------------------------------------------------------------
# Blender 5.3.1 Material & Geometry Helpers
# ---------------------------------------------------------------------------
def _set_bsdf(bsdf, name: str, value) -> None:
    """Safely assign a Principled BSDF input socket (Blender 5.3.1 names)."""
    sock = bsdf.inputs.get(name)
    if sock is not None:
        sock.default_value = value


def _make_material(name: str):
    import bpy

    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_stone_mat(
    name: str,
    col_a: Tuple[float, float, float, float],
    col_b: Tuple[float, float, float, float],
    roughness: float = 0.78,
    scale: float = 8.0,
    bump_strength: float = 0.16,
    brick_courses: bool = False,
    mortar_col: Tuple[float, float, float, float] = (0.10, 0.10, 0.11, 1.0),
):
    import bpy

    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = _make_material(name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-560, 120)
    noise.noise_type = "FBM"
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-300, 140)
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = col_a
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = col_b
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    bump_source = noise.outputs["Fac"]
    if brick_courses:
        brick = nt.nodes.new("ShaderNodeTexBrick")
        brick.location = (-560, -180)
        brick.offset = 0.5
        brick.inputs["Scale"].default_value = scale * 0.9
        brick.inputs["Mortar Size"].default_value = 0.028
        brick.inputs["Mortar Smooth"].default_value = 0.2
        brick.inputs["Bias"].default_value = -0.1
        brick.inputs["Brick Width"].default_value = 0.55
        brick.inputs["Row Height"].default_value = 0.26
        brick.inputs["Color1"].default_value = col_a
        brick.inputs["Color2"].default_value = col_b
        brick.inputs["Mortar"].default_value = mortar_col
        nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.location = (-60, 80)
        mix.inputs["Factor"].default_value = 0.55
        nt.links.new(ramp.outputs["Color"], mix.inputs["A"])
        nt.links.new(brick.outputs["Color"], mix.inputs["B"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bump_source = brick.outputs["Fac"]
    else:
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-40, -180)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(bump_source, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, "Roughness", roughness)
    _set_bsdf(bsdf, "Specular IOR Level", 0.35)
    return mat


def _build_metal_mat(
    name: str,
    col_a: Tuple[float, float, float, float],
    col_b: Tuple[float, float, float, float],
    metallic: float = 0.90,
    roughness: float = 0.32,
    coat_weight: float = 0.15,
    bump_strength: float = 0.08,
):
    import bpy

    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = _make_material(name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-740, 0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-500, 60)
    noise.noise_type = "MULTIFRACTAL"
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-260, 120)
    ramp.color_ramp.elements[0].position = 0.3
    ramp.color_ramp.elements[0].color = col_a
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = col_b
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-40, -140)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, "Metallic", metallic)
    _set_bsdf(bsdf, "Roughness", roughness)
    _set_bsdf(bsdf, "Specular IOR Level", 0.65)
    _set_bsdf(bsdf, "Coat Weight", coat_weight)
    _set_bsdf(bsdf, "Coat Roughness", 0.25)
    return mat


def _build_emissive_mat(
    name: str,
    base_col: Tuple[float, float, float, float],
    emit_col: Tuple[float, float, float, float],
    emit_strength: float = 4.0,
    roughness: float = 0.22,
    alpha: float = 1.0,
    transmission: float = 0.0,
    coat_weight: float = 0.35,
):
    import bpy

    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = _make_material(name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    _set_bsdf(bsdf, "Base Color", base_col)
    _set_bsdf(bsdf, "Roughness", roughness)
    _set_bsdf(bsdf, "IOR", 1.50)
    _set_bsdf(bsdf, "Specular IOR Level", 0.72)
    _set_bsdf(bsdf, "Transmission Weight", transmission)
    _set_bsdf(bsdf, "Alpha", alpha)
    _set_bsdf(bsdf, "Coat Weight", coat_weight)
    _set_bsdf(bsdf, "Coat Roughness", 0.12)
    _set_bsdf(bsdf, "Emission Color", emit_col)
    _set_bsdf(bsdf, "Emission Strength", emit_strength)
    return mat


def _build_foliage_mat(
    name: str,
    col_a: Tuple[float, float, float, float],
    col_b: Tuple[float, float, float, float],
    emit_col: Optional[Tuple[float, float, float, float]] = None,
    emit_strength: float = 0.0,
    roughness: float = 0.56,
):
    import bpy

    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = _make_material(name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-740, 0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-500, 60)
    noise.noise_type = "FBM"
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-260, 100)
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = col_a
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = col_b
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-40, -140)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, "Roughness", roughness)
    _set_bsdf(bsdf, "Specular IOR Level", 0.45)
    _set_bsdf(bsdf, "Coat Weight", 0.22)
    _set_bsdf(bsdf, "Coat Roughness", 0.35)
    if emit_col is not None and emit_strength > 0.0:
        _set_bsdf(bsdf, "Emission Color", emit_col)
        _set_bsdf(bsdf, "Emission Strength", emit_strength)
    return mat


def _build_materials() -> Dict[str, object]:
    """Hand-colored copperplate engraving materials for Kew Conservatory & Royal Ledger Vaults."""
    etched_window = ES.make_engraved_material(
        "CV_Eng_WindowPane",
        ES.hex_to_linear_rgb("#485158"),
        hatch_scale=22.0,
        roughness=0.46,
        specular_ior_level=0.38,
        hatch_strength=0.52,
    )
    kew_glass = ES.make_engraved_material(
        "CV_Eng_PalmHouseGlass",
        ES.hex_to_linear_rgb("#CFE0D6"),
        hatch_scale=18.0,
        roughness=0.34,
        specular_ior_level=0.50,
        transmission=0.10,
        alpha=0.20,
        hatch_strength=0.22,
        bump_strength=0.02,
    )
    kew_clerestory = ES.make_engraved_material(
        "CV_Eng_PalmClerestory",
        ES.hex_to_linear_rgb("#D6E2DC"),
        hatch_scale=20.0,
        roughness=0.38,
        specular_ior_level=0.46,
        transmission=0.10,
        alpha=0.38,
        hatch_strength=0.24,
        bump_strength=0.02,
    )
    cream_iron = ES.make_engraved_material(
        "CV_Eng_CreamWroughtIron",
        ES.hex_to_linear_rgb("#F0EADB"),
        hatch_scale=18.0,
        roughness=0.80,
        metallic=0.22,
        hatch_strength=0.34,
    )
    return {
        "limestone": ES.mat_limestone(),
        "limestone_trim": ES.mat_sandstone(),
        "granite": ES.mat_sandstone(),
        "granite_dark": ES.mat_deep_crypt_stone(),
        "slate": ES.mat_slate_roof(),
        "wrought_iron": ES.mat_wrought_iron(),
        "iron_ivory": cream_iron,
        "brass": ES.mat_burnished_brass(),
        "bronze_dark": ES.mat_aged_timber(),
        "timber_dark": ES.mat_aged_timber(),
        "soil": ES.mat_cobblestone(),
        "emerald_glass": kew_glass,
        "emerald_glass_bright": kew_clerestory,
        "emerald_glow_core": ES.mat_engraved_glass(),
        "hedge_dark": ES.mat_botanical_sage(),
        "crimson_glass": ES.mat_lead_dome(),
        "crimson_window": etched_window,
        "amber_lamp": ES.mat_parchment_cloth(),
        "emerald_lamp": ES.mat_parchment_cloth(),
        "tympanum_crimson": ES.mat_crimson_sienna(),
    }


# ---------------------------------------------------------------------------
# BMesh Construction Utilities
# ---------------------------------------------------------------------------
def _finish_bm(bm, name: str, mat, coll, smooth: bool = False):
    import bpy
    import bmesh

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if smooth:
        for f in bm.faces:
            f.smooth = True
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        obj.data.materials.append(mat)
    LC.link_only(obj, coll)
    return obj


def _add_box(bm, center: Vec3, size: Vec3, bevel: float = 0.0, rot_z: float = 0.0, smooth: bool = False):
    import bmesh
    from mathutils import Matrix

    mat = (
        Matrix.Translation(center)
        @ Matrix.Rotation(rot_z, 4, "Z")
        @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    )
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = ret["verts"]
    faces = list({f for v in verts for f in v.link_faces})
    if bevel > 0.0:
        edges = list({e for f in faces for e in f.edges})
        bv = bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=bevel,
            segments=1,
            affect="EDGES",
            clamp_overlap=True,
        )
        faces = [f for f in set(faces) | set(bv.get("faces", [])) if f.is_valid]
    for f in faces:
        f.smooth = smooth
    return faces


def _add_cylinder(
    bm,
    center: Vec3,
    r_bottom: float,
    r_top: float,
    height: float,
    segments: int = 16,
    rot_xyz: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    cap: bool = True,
    smooth: bool = True,
):
    import bmesh
    from mathutils import Euler, Matrix

    mat = Matrix.Translation(center) @ Euler(rot_xyz, "XYZ").to_matrix().to_4x4()
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=cap,
        cap_tris=False,
        segments=segments,
        radius1=r_bottom,
        radius2=r_top,
        depth=height,
        matrix=mat,
    )
    verts = ret["verts"]
    for f in {f for v in verts for f in v.link_faces}:
        f.smooth = smooth
    return verts


def _add_uv_sphere(bm, center: Vec3, scale: Vec3, u_segs: int = 14, v_segs: int = 8, smooth: bool = True):
    import bmesh
    from mathutils import Matrix

    mat = Matrix.Translation(center) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    ret = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0, matrix=mat)
    for f in {f for v in ret["verts"] for f in v.link_faces}:
        f.smooth = smooth
    return ret["verts"]


def _add_rounded_rect_prism(
    bm,
    cx: float,
    cy: float,
    z0: float,
    z1: float,
    hx: float,
    hy: float,
    corner_r: float,
    corner_segs: int = 6,
    inset_top: float = 0.0,
    smooth_sides: bool = True,
):
    """Create a beveled-corner rectangular prism (ideal for Kew terrace/plinths)."""
    ring_pts: List[Tuple[float, float]] = []
    r = min(corner_r, hx * 0.92, hy * 0.92)
    corners = [
        (hx - r, hy - r, 0.0),
        (-hx + r, hy - r, math.pi * 0.5),
        (-hx + r, -hy + r, math.pi),
        (hx - r, -hy + r, math.pi * 1.5),
    ]
    for ox, oy, a0 in corners:
        for i in range(corner_segs + 1):
            a = a0 + (math.pi * 0.5) * (i / corner_segs)
            ring_pts.append((ox + r * math.cos(a), oy + r * math.sin(a)))

    scale_top_x = max(0.05, (hx - inset_top) / max(hx, 1e-4))
    scale_top_y = max(0.05, (hy - inset_top) / max(hy, 1e-4))

    bot_v = [bm.verts.new((cx + px, cy + py, z0)) for px, py in ring_pts]
    top_v = [bm.verts.new((cx + px * scale_top_x, cy + py * scale_top_y, z1)) for px, py in ring_pts]

    n = len(ring_pts)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((bot_v[i], bot_v[j], top_v[j], top_v[i]))
        f.smooth = smooth_sides
    f_bot = bm.faces.new(list(reversed(bot_v)))
    f_bot.smooth = False
    f_top = bm.faces.new(top_v)
    f_top.smooth = False


def _add_tube_along_points(bm, pts: Sequence[Vec3], radius: float, sides: int = 6, closed: bool = False):
    """Sweep a circular cross-section along a 3D polyline inside `bm`."""
    from mathutils import Vector

    n = len(pts)
    if n < 2:
        return
    vecs = [Vector(p) for p in pts]
    rings = []

    for i, p in enumerate(vecs):
        if closed:
            t = (vecs[(i + 1) % n] - vecs[(i - 1) % n]).normalized()
        elif i == 0:
            t = (vecs[1] - vecs[0]).normalized()
        elif i == n - 1:
            t = (vecs[-1] - vecs[-2]).normalized()
        else:
            t = (vecs[i + 1] - vecs[i - 1]).normalized()
        if t.length < 1e-6:
            t = Vector((0.0, 0.0, 1.0))

        ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        b1 = t.cross(ref).normalized()
        b2 = t.cross(b1).normalized()

        ring = []
        for s in range(sides):
            ang = 2.0 * math.pi * s / sides
            offset = (b1 * math.cos(ang) + b2 * math.sin(ang)) * radius
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    seg_count = n if closed else n - 1
    for i in range(seg_count):
        r0 = rings[i]
        r1 = rings[(i + 1) % n]
        for s in range(sides):
            sn = (s + 1) % sides
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.smooth = True

    if not closed:
        f0 = bm.faces.new(list(reversed(rings[0])))
        f0.smooth = False
        f1 = bm.faces.new(rings[-1])
        f1.smooth = False


def _add_arched_window(
    bm_frame,
    bm_glass,
    center: Vec3,
    normal_angle_z: float,
    width: float,
    rect_h: float,
    frame_depth: float = 0.06,
    frame_thick: float = 0.025,
    arch_segs: int = 8,
):
    """Build a crisp Victorian arched window facing outward along angle `normal_angle_z`.

    `normal_angle_z = 0` faces `+X`, `-pi/2` faces `-Y`, `pi/2` faces `+Y`, `pi` faces `-X`.
    `center` sits at the bottom-center sill on the wall face.
    """
    from mathutils import Vector

    ca, sa = math.cos(normal_angle_z), math.sin(normal_angle_z)
    fwd = Vector((ca, sa, 0.0))
    right = Vector((-sa, ca, 0.0))
    up = Vector((0.0, 0.0, 1.0))
    base = Vector(center)

    hw = width * 0.5
    arch_r = hw

    # Glass outline in local (u_right, v_up)
    outline_2d: List[Tuple[float, float]] = [(-hw, 0.0), (hw, 0.0), (hw, rect_h)]
    for i in range(1, arch_segs):
        ang = math.pi * (i / arch_segs)
        outline_2d.append((math.cos(ang) * arch_r, rect_h + math.sin(ang) * arch_r))
    outline_2d.append((-hw, rect_h))

    g_verts = [bm_glass.verts.new(base + fwd * 0.012 + right * u + up * v) for u, v in outline_2d]
    fg = bm_glass.faces.new(g_verts)
    fg.smooth = False

    # Outer frame loop (arch + jambs)
    frame_pts: List[Vec3] = []
    for u, v in outline_2d:
        p = base + fwd * (frame_depth * 0.35) + right * u + up * v
        frame_pts.append((p.x, p.y, p.z))
    _add_tube_along_points(bm_frame, frame_pts, frame_thick, sides=5, closed=True)

    # Central vertical mullion & transom bar
    p_bot = base + fwd * (frame_depth * 0.42)
    p_top = base + fwd * (frame_depth * 0.42) + up * (rect_h + arch_r * 0.96)
    _add_tube_along_points(bm_frame, [(p_bot.x, p_bot.y, p_bot.z), (p_top.x, p_top.y, p_top.z)], frame_thick * 0.55, sides=4)

    p_l = base + fwd * (frame_depth * 0.42) - right * hw + up * rect_h
    p_r = base + fwd * (frame_depth * 0.42) + right * hw + up * rect_h
    _add_tube_along_points(bm_frame, [(p_l.x, p_l.y, p_l.z), (p_r.x, p_r.y, p_r.z)], frame_thick * 0.55, sides=4)

    # Sill block
    sill_c = base + fwd * (frame_depth * 0.55) - up * 0.015
    _add_box(bm_frame, (sill_c.x, sill_c.y, sill_c.z), (frame_depth * 1.4, width + frame_thick * 3.0, 0.036), bevel=0.005, rot_z=normal_angle_z)


def _add_gaslamp(bm_iron, bm_brass, bm_glow, pos: Vec3, height: float = 0.34, globe_r: float = 0.036):
    x, y, z = pos
    _add_cylinder(bm_iron, (x, y, z + 0.04), 0.034, 0.022, 0.08, segments=8)
    _add_cylinder(bm_iron, (x, y, z + height * 0.5), 0.015, 0.011, height - 0.08, segments=8)
    _add_cylinder(bm_brass, (x, y, z + height - 0.03), 0.026, 0.034, 0.024, segments=8)
    _add_uv_sphere(bm_glow, (x, y, z + height + globe_r * 0.65), (globe_r, globe_r, globe_r * 1.15), u_segs=10, v_segs=6)
    _add_cylinder(bm_brass, (x, y, z + height + globe_r * 1.75), globe_r * 1.08, 0.006, 0.038, segments=8)


def _add_fluted_column(bm_stone, bm_trim, x: float, y: float, z0: float, height: float, radius: float = 0.046):
    """Add a compact classical column with square plinth, tapered shaft, and capital."""
    _add_box(bm_trim, (x, y, z0 + 0.024), (radius * 2.55, radius * 2.55, 0.048), bevel=0.006)
    _add_cylinder(bm_trim, (x, y, z0 + 0.062), radius * 1.16, radius * 1.02, 0.030, segments=12)
    shaft_h = max(0.08, height - 0.145)
    _add_cylinder(bm_stone, (x, y, z0 + 0.077 + shaft_h * 0.5), radius, radius * 0.88, shaft_h, segments=12, smooth=True)
    cap_z = z0 + height - 0.068
    _add_cylinder(bm_trim, (x, y, cap_z + 0.022), radius * 0.90, radius * 1.24, 0.044, segments=12)
    _add_box(bm_trim, (x, y, z0 + height - 0.015), (radius * 2.55, radius * 2.55, 0.030), bevel=0.005)


def _add_quoins(bm, x: float, y: float, z0: float, z1: float, sx: float, sy: float, step_h: float = 0.105):
    """Add alternating stone quoin blocks climbing an exterior masonry corner.

    `sx`, `sy` are outward corner signs (+1 or -1).
    """
    z = z0 + step_h * 0.45
    idx = 0
    while z + step_h * 0.35 < z1:
        if idx % 2 == 0:
            wx, wy = 0.13, 0.085
        else:
            wx, wy = 0.085, 0.13
        cx = x - sx * (wx * 0.42)
        cy = y - sy * (wy * 0.42)
        _add_box(bm, (cx, cy, z), (wx, wy, step_h * 0.72), bevel=0.007)
        z += step_h
        idx += 1


# ---------------------------------------------------------------------------
# Chapter 5: Kew Botanical Conservatory (Palm House)
# ---------------------------------------------------------------------------
def _palm_house_wing_point(u: float, theta: float, half_len: float = 1.04, half_w: float = 0.54, z_base: float = 0.28, h: float = 0.62) -> Vec3:
    """Parametric apsidal Victorian glasshouse wing surface (Kew Palm House silhouette).

    `u in [-1, 1]` along X; `theta in [0, pi]` arches from south (-Y) to north (+Y).
    Ends taper smoothly into rounded semicircular apses for |u| > 0.58.
    """
    au = abs(u)
    if au <= 0.58:
        x = u * half_len
        w_scale = 1.0
        h_scale = 1.0
    else:
        t = (au - 0.58) / 0.42  # 0..1 into rounded apse
        ang_end = t * (math.pi * 0.5)
        x = math.copysign(0.58 * half_len + (half_len * 0.42) * math.sin(ang_end), u)
        w_scale = math.cos(ang_end)
        h_scale = 0.42 + 0.58 * math.cos(ang_end * 0.88)

    # Classic double-curved ogee-barrel Palm House rib cross-section
    y_norm = -math.cos(theta)
    z_norm = math.sin(theta) ** 0.78
    bulge = 1.0 + 0.10 * math.sin(theta * 2.0) if theta < math.pi * 0.5 else 1.0 + 0.10 * math.sin((math.pi - theta) * 2.0)
    y = y_norm * half_w * w_scale * min(bulge, 1.06)
    z = z_base + z_norm * h * h_scale
    return (x, y, z)


def _palm_house_transept_point(v: float, theta: float, half_x: float = 0.46, half_y: float = 0.60, z_base: float = 0.68, h: float = 1.06) -> Vec3:
    """Soaring central curved glass transept running North-South with gentle vaulted dome crown."""
    av = abs(v)
    y = v * half_y
    # Slight domed crown swell near center
    crown_boost = 1.0 + 0.10 * (1.0 - av * av)
    x_norm = math.cos(theta)
    z_norm = math.sin(theta) ** 0.74
    # Subtle inward pinch at upper shoulder mimics Kew's graceful wrought-iron ribs
    bulge = 1.0 + 0.06 * math.sin(theta * 2.0) if theta <= math.pi * 0.5 else 1.0 + 0.06 * math.sin((math.pi - theta) * 2.0)
    x = x_norm * half_x * bulge
    z = z_base + z_norm * h * crown_boost
    return (x, y, z)


def _build_kew_conservatory(coll, mats: Dict[str, object]) -> None:
    import bmesh

    spec = LC.DISTRICTS[5]
    cx, cy = spec.x, spec.y
    z0 = LC.PLINTH_Z_TOP

    bm_stone = bmesh.new()
    bm_trim = bmesh.new()
    bm_iron = bmesh.new()
    bm_cream = bmesh.new()
    bm_bars = bmesh.new()  # fine glazing bars, drawn without an outline
    bm_brass = bmesh.new()
    bm_glass = bmesh.new()
    bm_bright = bmesh.new()
    bm_core = bmesh.new()
    bm_hedge = bmesh.new()
    bm_soil = bmesh.new()
    bm_lamp = bmesh.new()

    def P(lx: float, ly: float, lz: float) -> Vec3:
        return (cx + lx, cy + ly, z0 + lz)

    # 1. Stepped rounded-rectangle botanical terrace plinth (strictly within r=1.35)
    _add_rounded_rect_prism(bm_stone, cx, cy, z0 - 0.02, z0 + 0.07, 1.19, 0.90, corner_r=0.38, corner_segs=7, inset_top=0.02)
    _add_rounded_rect_prism(bm_trim, cx, cy, z0 + 0.07, z0 + 0.13, 1.13, 0.84, corner_r=0.35, corner_segs=7, inset_top=0.015)

    # Inner recessed limestone conservatory base wall (rounded apsidal footprint)
    _add_rounded_rect_prism(bm_stone, cx, cy, z0 + 0.13, z0 + 0.28, 1.07, 0.56, corner_r=0.43, corner_segs=8, inset_top=0.01)
    _add_rounded_rect_prism(bm_trim, cx, cy, z0 + 0.26, z0 + 0.30, 1.09, 0.58, corner_r=0.44, corner_segs=8, inset_top=0.01)

    # Central transept slightly wider stone sill footing
    _add_box(bm_stone, P(0.0, 0.0, 0.205), (0.98, 1.24, 0.15), bevel=0.018)
    _add_box(bm_trim, P(0.0, 0.0, 0.285), (1.02, 1.28, 0.036), bevel=0.008)

    # Ventilation iron grilles along south & north masonry plinth bays
    for gx in (-0.82, -0.58, 0.58, 0.82):
        for gy in (-0.565, 0.565):
            _add_box(bm_iron, P(gx, gy, 0.20), (0.14, 0.025, 0.075), bevel=0.004)

    # Planted floor inside
    _add_rounded_rect_prism(bm_hedge, cx, cy, z0 + 0.27, z0 + 0.34, 0.96, 0.46, corner_r=0.36, corner_segs=6)

    # 2. Apsidal Wing Glass Shell (continuous smooth curved glass dome)
    u_segs = 26
    t_segs = 14
    wing_grid = []
    for iu in range(u_segs + 1):
        u = -1.0 + 2.0 * (iu / u_segs)
        row = []
        for it in range(t_segs + 1):
            theta = math.pi * (it / t_segs)
            lx, ly, lz = _palm_house_wing_point(u, theta)
            row.append(bm_glass.verts.new(P(lx, ly, lz)))
        wing_grid.append(row)
    for iu in range(u_segs):
        for it in range(t_segs):
            f = bm_glass.faces.new((
                wing_grid[iu][it],
                wing_grid[iu + 1][it],
                wing_grid[iu + 1][it + 1],
                wing_grid[iu][it + 1],
            ))
            f.smooth = True

    # Curved wrought-iron primary arch ribs along the apsidal wings
    rib_us = (-0.96, -0.84, -0.71, -0.58, -0.45, -0.30, 0.30, 0.45, 0.58, 0.71, 0.84, 0.96)
    for u in rib_us:
        pts = [P(*_palm_house_wing_point(u, math.pi * (k / 16))) for k in range(17)]
        _add_tube_along_points(bm_cream, pts, radius=0.014, sides=5)

    # Horizontal purlin rings along the wing shell
    for theta_frac in (0.18, 0.36, 0.50, 0.64, 0.82):
        theta = math.pi * theta_frac
        pts = [P(*_palm_house_wing_point(-1.0 + 2.0 * (k / 28), theta)) for k in range(29)]
        ridge = abs(theta_frac - 0.50) < 0.02
        _add_tube_along_points(bm_cream if ridge else bm_bars, pts, radius=0.016 if ridge else 0.010, sides=5)

    # Ornamental wing ridge cresting (subtle scalloped finials along West/East wing ridges)
    for rx in (-0.82, -0.68, -0.54, 0.54, 0.68, 0.82):
        _, _, rz = _palm_house_wing_point(rx / 1.04, math.pi * 0.5)
        _add_cylinder(bm_brass, P(rx, 0.0, rz + 0.045), 0.012, 0.003, 0.09, segments=6)

    # 3. Elevated Central Transept Gallery Collar & Soaring Curved Dome
    # Clerestory collar band beneath main dome (glowing bright emerald!)
    _add_box(bm_cream, P(0.0, 0.0, 0.68), (0.96, 1.24, 0.045), bevel=0.008)
    _add_box(bm_bright, P(0.0, 0.0, 0.77), (0.90, 1.18, 0.14), bevel=0.010)
    _add_box(bm_cream, P(0.0, 0.0, 0.86), (0.98, 1.26, 0.045), bevel=0.008)

    # Clerestory gallery pilasters & wrought-iron balustrade corners
    for sx in (-0.47, -0.23, 0.0, 0.23, 0.47):
        for sy in (-0.61, 0.61):
            _add_box(bm_iron, P(sx, sy, 0.77), (0.028, 0.032, 0.17))
    for sy in (-0.40, -0.20, 0.0, 0.20, 0.40):
        for sx in (-0.47, 0.47):
            _add_box(bm_iron, P(sx, sy, 0.77), (0.032, 0.028, 0.17))

    # Central transept soaring vaulted glass shell
    v_segs = 14
    tt_segs = 18
    tr_grid = []
    for iv in range(v_segs + 1):
        v = -1.0 + 2.0 * (iv / v_segs)
        row = []
        for it in range(tt_segs + 1):
            theta = math.pi * (it / tt_segs)
            lx, ly, lz = _palm_house_transept_point(v, theta, z_base=0.84, h=0.90)
            row.append(bm_glass.verts.new(P(lx, ly, lz)))
        tr_grid.append(row)
    for iv in range(v_segs):
        for it in range(tt_segs):
            f = bm_glass.faces.new((
                tr_grid[iv][it],
                tr_grid[iv + 1][it],
                tr_grid[iv + 1][it + 1],
                tr_grid[iv][it + 1],
            ))
            f.smooth = True

    # South (-Y) & North (+Y) semicircular gable glazing + radial rose tracery!
    for end_v in (-1.0, 1.0):
        end_y = end_v * 0.60
        center_pt = P(0.0, end_y, 0.86)
        cv = bm_bright.verts.new(center_pt)
        arc_pts = [P(*_palm_house_transept_point(end_v, math.pi * (k / tt_segs), z_base=0.84, h=0.90)) for k in range(tt_segs + 1)]
        arc_vs = [bm_bright.verts.new(ap) for ap in arc_pts]
        for k in range(tt_segs):
            tri = (cv, arc_vs[k], arc_vs[k + 1]) if end_v < 0 else (cv, arc_vs[k + 1], arc_vs[k])
            f = bm_bright.faces.new(tri)
            f.smooth = False
        # Heavy arched gable frame
        _add_tube_along_points(bm_cream, arc_pts, radius=0.022, sides=6)
        # Radial iron rose spokes
        for k in range(1, 8):
            ang = math.pi * (k / 8.0)
            ep = P(*_palm_house_transept_point(end_v, ang, z_base=0.84, h=0.90))
            _add_tube_along_points(bm_bars, [center_pt, ep], radius=0.013, sides=4)
        # Concentric half-ring tracery inside gable
        ring_pts = [
            P(math.cos(math.pi * k / 12) * 0.25, end_y, 0.86 + (math.sin(math.pi * k / 12) ** 0.78) * 0.44)
            for k in range(13)
        ]
        _add_tube_along_points(bm_brass, ring_pts, radius=0.010, sides=5)

    # Central transept bold curved iron ribs
    for iv in range(9):
        v = -1.0 + 2.0 * (iv / 8.0)
        pts = [P(*_palm_house_transept_point(v, math.pi * (k / 18), z_base=0.84, h=0.90)) for k in range(19)]
        _add_tube_along_points(bm_cream if iv % 2 == 0 else bm_bars, pts, radius=0.020 if iv % 2 == 0 else 0.012, sides=5)

    # Longitudinal purlins on central dome
    for theta_frac in (0.16, 0.34, 0.50, 0.66, 0.84):
        theta = math.pi * theta_frac
        pts = [P(*_palm_house_transept_point(-1.0 + 2.0 * (k / 14), theta, z_base=0.84, h=0.90)) for k in range(15)]
        ridge = abs(theta_frac - 0.50) < 0.02
        _add_tube_along_points(bm_cream if ridge else bm_bars, pts, radius=0.018 if ridge else 0.011, sides=5)

    # 4. Rooftop Lantern Monitor, Cresting & Crowning Brass Botanical Finial
    _add_box(bm_cream, P(0.0, 0.0, 1.85), (0.28, 0.94, 0.055), bevel=0.008)
    _add_box(bm_bright, P(0.0, 0.0, 1.92), (0.22, 0.86, 0.11), bevel=0.008)
    _add_box(bm_cream, P(0.0, 0.0, 1.99), (0.30, 0.96, 0.036), bevel=0.008)
    # Lantern vertical iron mullions
    for ly in (-0.42, -0.28, -0.14, 0.0, 0.14, 0.28, 0.42):
        for lx in (-0.115, 0.115):
            _add_box(bm_iron, P(lx, ly, 1.92), (0.020, 0.020, 0.12))
    # Brass filigree ridge cresting along central apex
    for ly in (-0.40, -0.24, -0.08, 0.08, 0.24, 0.40):
        _add_cylinder(bm_brass, P(0.0, ly, 2.04), 0.014, 0.004, 0.09, segments=6)
    # Hero central brass orb & spire finial (reaches beacon height cleanly)
    _add_cylinder(bm_brass, P(0.0, 0.0, 2.07), 0.052, 0.026, 0.10, segments=12)
    _add_uv_sphere(bm_brass, P(0.0, 0.0, 2.13), (0.044, 0.044, 0.044), u_segs=10, v_segs=7)
    _add_cylinder(bm_brass, P(0.0, 0.0, 2.21), 0.015, 0.003, 0.14, segments=8)

    # Ventilators propped open along both slopes of the nave, and a gallery rail round the collar
    for ly in (-0.36, -0.12, 0.12, 0.36):
        for sx in (-1.0, 1.0):
            _add_box(bm_cream, P(sx * 0.235, ly, 1.70), (0.16, 0.15, 0.018), rot_z=0.0)
            _add_cylinder(bm_iron, P(sx * 0.27, ly, 1.66), 0.007, 0.007, 0.09, segments=5)
    for sy in (-0.655, 0.655):
        _add_box(bm_bars, P(0.0, sy, 0.955), (1.02, 0.018, 0.020))
        for i in range(17):
            _add_cylinder(bm_bars, P(-0.50 + i * 0.0625, sy, 0.915), 0.007, 0.007, 0.08, segments=5)

    # 5. South (-Y) Hero Arched Glass Entrance Vestibule & Steps
    _add_box(bm_stone, P(0.0, -0.76, 0.055), (0.52, 0.34, 0.11), bevel=0.012)
    _add_box(bm_trim, P(0.0, -0.88, 0.028), (0.58, 0.16, 0.056), bevel=0.008)
    _add_box(bm_trim, P(0.0, -0.64, 0.175), (0.46, 0.22, 0.15), bevel=0.010)
    # Arched glass porch canopy
    porch_pts = [P(math.cos(math.pi * k / 10) * 0.22, -0.75, 0.38 + math.sin(math.pi * k / 10) * 0.21) for k in range(11)]
    _add_tube_along_points(bm_cream, porch_pts, radius=0.018, sides=5)
    for px_s in (-0.21, 0.21):
        _add_cylinder(bm_brass, P(px_s, -0.75, 0.26), 0.020, 0.016, 0.25, segments=10)
    _add_arched_window(bm_iron, bm_core, P(0.0, -0.755, 0.15), -math.pi * 0.5, 0.32, 0.22, frame_depth=0.04, frame_thick=0.016, arch_segs=8)
    # Small brass porch roof crest
    _add_box(bm_bright, P(0.0, -0.68, 0.43), (0.36, 0.18, 0.12), bevel=0.015)
    _add_cylinder(bm_brass, P(0.0, -0.75, 0.62), 0.014, 0.003, 0.09, segments=6)

    # 6. The palms inside are planted by `_kew_gardens`

    # 7. Exterior Parterre Boxwood Hedges, Urn Planters, Gaslamps & Flue Column
    for sx in (-1.0, 1.0):
        # Small sculpted urn shrubs flanking the south steps
        _add_cylinder(bm_trim, P(sx * 0.34, -0.82, 0.17), 0.045, 0.058, 0.09, segments=8)
        _add_uv_sphere(bm_hedge, P(sx * 0.34, -0.82, 0.245), (0.062, 0.062, 0.055), u_segs=8, v_segs=6)

    # Perimeter low wrought-iron terrace rail posts
    for angle_i in range(20):
        ang = 2.0 * math.pi * (angle_i / 20.0)
        rx = 1.15 * math.cos(ang)
        ry = 0.85 * math.sin(ang)
        if ry < -0.66 and abs(rx) < 0.36:
            continue  # leave south entrance clear
        _add_cylinder(bm_iron, P(rx, ry, 0.19), 0.011, 0.010, 0.12, segments=6)

    # 4 ornate Kew terrace gaslamps (glowing mint-emerald!)
    for lx, ly in ((-0.46, -0.84), (0.46, -0.84), (-1.12, -0.26), (1.12, -0.26)):
        _add_gaslamp(bm_iron, bm_brass, bm_lamp, P(lx, ly, 0.12), height=0.30, globe_r=0.032)

    # Ornamental classical boiler flue stack tucked gracefully at NW corner
    _add_cylinder(bm_stone, P(-0.88, 0.56, 0.22), 0.09, 0.075, 0.18, segments=10)
    _add_cylinder(bm_cream, P(-0.88, 0.56, 0.78), 0.062, 0.050, 0.96, segments=12, smooth=True)
    _add_cylinder(bm_brass, P(-0.88, 0.56, 1.24), 0.078, 0.058, 0.08, segments=12)
    _add_cylinder(bm_iron, P(-0.88, 0.56, 1.31), 0.044, 0.036, 0.09, segments=10)

    # Commit meshes into collection
    _finish_bm(bm_stone, "Cons_TerraceStone", mats["limestone"], coll)
    _finish_bm(bm_trim, "Cons_TerraceTrim", mats["limestone_trim"], coll)
    _finish_bm(bm_iron, "Cons_WroughtIron", mats["wrought_iron"], coll)
    _finish_bm(bm_cream, "Cons_ArchRibs", mats["iron_ivory"], coll)
    _finish_bm(bm_bars, "Cons_GlazingBars", mats["iron_ivory"], _no_ink())
    _finish_bm(bm_brass, "Cons_BrassFinials", mats["brass"], coll)
    _finish_bm(bm_soil, "Cons_GardenSoil", mats["soil"], coll)
    _finish_bm(bm_hedge, "Cons_ParterreHedges", mats["hedge_dark"], coll, smooth=True)
    _finish_bm(bm_core, "Cons_EmeraldGlowCore", mats["emerald_glow_core"], coll, smooth=True)
    _finish_bm(bm_bright, "Cons_EmeraldClerestory", mats["emerald_glass_bright"], coll, smooth=True)
    _finish_bm(bm_lamp, "Cons_EmeraldGaslamps", mats["emerald_lamp"], coll, smooth=True)
    # Create outer glass shell last with subtle shadow-cast off for crisp inner canopy visibility
    glass_obj = _finish_bm(bm_glass, "Cons_PalmHouseGlass", mats["emerald_glass"], coll, smooth=True)
    glass_obj.visible_shadow = False


# ---------------------------------------------------------------------------
# Chapter 6: Royal Ledger Vaults (Bank of England Fortress Counting House)
# ---------------------------------------------------------------------------
def _build_royal_ledger_vaults(coll, mats: Dict[str, object]) -> None:
    import bmesh

    spec = LC.DISTRICTS[6]
    # Nudge building slightly SSE so NW bastion clears the angled Thames embankment wall cleanly
    cx = spec.x + 0.08
    cy = spec.y - 0.20
    z0 = LC.PLINTH_Z_TOP

    bm_granite = bmesh.new()
    bm_dark = bmesh.new()
    bm_stone = bmesh.new()
    bm_trim = bmesh.new()
    bm_slate = bmesh.new()
    bm_iron = bmesh.new()
    bm_brass = bmesh.new()
    bm_bronze = bmesh.new()
    bm_crimson_win = bmesh.new()
    bm_crimson_dome = bmesh.new()
    bm_tymp = bmesh.new()
    bm_lamp = bmesh.new()

    def P(lx: float, ly: float, lz: float) -> Vec3:
        return (cx + lx, cy + ly, z0 + lz)

    # 1. Stepped Fortress Granite Foundation Plinth (compact Y for clean Thames embankment clearance)
    _add_rounded_rect_prism(bm_dark, cx, cy, z0 - 0.02, z0 + 0.11, 1.04, 0.86, corner_r=0.06, corner_segs=2, inset_top=0.02, smooth_sides=False)
    _add_rounded_rect_prism(bm_granite, cx, cy, z0 + 0.11, z0 + 0.24, 0.97, 0.80, corner_r=0.05, corner_segs=2, inset_top=0.015, smooth_sides=False)
    _add_box(bm_trim, P(0.0, 0.0, 0.25), (1.92, 1.58, 0.040), bevel=0.008)

    # Grand South (-Y) Counting-House Entrance Staircase & Cheek Walls
    for i in range(4):
        step_z = 0.03 + i * 0.055
        step_y = -0.96 + i * 0.068
        step_w = 0.72 - i * 0.03
        _add_box(bm_trim, P(0.0, step_y, step_z), (step_w, 0.11, 0.058), bevel=0.006)
    for sx in (-1.0, 1.0):
        _add_box(bm_granite, P(sx * 0.40, -0.87, 0.16), (0.11, 0.30, 0.24), bevel=0.010)
        _add_box(bm_trim, P(sx * 0.40, -0.87, 0.29), (0.135, 0.32, 0.036), bevel=0.006)

    # Sub-grade glowing crimson vault vent grates along plinth faces
    for vx in (-0.54, 0.54):
        _add_box(bm_crimson_win, P(vx, -0.802, 0.165), (0.16, 0.020, 0.055))
        _add_box(bm_iron, P(vx, -0.810, 0.165), (0.18, 0.016, 0.014))
    for vy in (-0.38, 0.38):
        _add_box(bm_crimson_win, P(0.972, vy, 0.165), (0.020, 0.16, 0.055))
        _add_box(bm_iron, P(0.980, vy, 0.165), (0.016, 0.18, 0.014))

    # 2. Monumental Fortress Curtain Wall Block
    _add_box(bm_granite, P(0.0, 0.0, 0.56), (1.72, 1.40, 0.62), bevel=0.016)
    # Horizontal stone belt course & bold projecting classical cornice
    _add_box(bm_trim, P(0.0, 0.0, 0.42), (1.76, 1.44, 0.036), bevel=0.006)
    _add_box(bm_stone, P(0.0, 0.0, 0.875), (1.80, 1.48, 0.060), bevel=0.008)
    _add_box(bm_trim, P(0.0, 0.0, 0.920), (1.86, 1.54, 0.042), bevel=0.008)
    # Subtle brass frieze band below main cornice
    _add_box(bm_brass, P(0.0, 0.0, 0.835), (1.75, 1.43, 0.022), bevel=0.003)

    # Roof terrace slate deck & low fortress parapet
    _add_box(bm_slate, P(0.0, 0.0, 0.948), (1.68, 1.36, 0.032))
    for py in (-0.70, 0.70):
        _add_box(bm_granite, P(0.0, py, 0.99), (1.66, 0.08, 0.10), bevel=0.008)
        _add_box(bm_trim, P(0.0, py, 1.05), (1.70, 0.10, 0.028), bevel=0.005)
    for px in (-0.85, 0.85):
        _add_box(bm_granite, P(px, 0.0, 0.99), (0.08, 1.34, 0.10), bevel=0.008)
        _add_box(bm_trim, P(px, 0.0, 1.05), (0.10, 1.38, 0.028), bevel=0.005)

    # 3. Four Heavy Battered Fortress Corner Bastions with Quoins & Turret Caps
    bastion_coords = [(-0.82, -0.66, -1, -1), (0.82, -0.66, 1, -1), (-0.82, 0.66, -1, 1), (0.82, 0.66, 1, 1)]
    for bx, by, sx, sy in bastion_coords:
        # Heavy battered stone bastion shaft
        _add_box(bm_dark, P(bx, by, 0.16), (0.42, 0.42, 0.32), bevel=0.014)
        _add_box(bm_granite, P(bx, by, 0.65), (0.37, 0.37, 0.68), bevel=0.014)
        # Pale-limestone stacked corner quoins on the exposed outward corner
        _add_quoins(bm_stone, cx + bx + sx * 0.185, cy + by + sy * 0.185, z0 + 0.30, z0 + 0.96, sx, sy, step_h=0.10)
        # Bastion cornice collar & crenellated parapet battlements
        _add_box(bm_trim, P(bx, by, 1.005), (0.42, 0.42, 0.048), bevel=0.008)
        _add_box(bm_brass, P(bx, by, 0.965), (0.39, 0.39, 0.020), bevel=0.003)
        _add_box(bm_granite, P(bx, by, 1.09), (0.38, 0.38, 0.12), bevel=0.009)
        for mx in (-0.145, 0.145):
            for my in (-0.145, 0.145):
                _add_box(bm_trim, P(bx + mx, by + my, 1.175), (0.09, 0.09, 0.055), bevel=0.007)
        # Recessed dark slate pyramidal-domed bastion cap + brass finial
        _add_cylinder(bm_slate, P(bx, by, 1.20), 0.18, 0.07, 0.10, segments=4, rot_xyz=(0.0, 0.0, math.pi * 0.25), smooth=False)
        _add_cylinder(bm_brass, P(bx, by, 1.28), 0.024, 0.004, 0.11, segments=8)
        # Glowing narrow crimson-amber fortress lancet slits on outer bastion faces
        _add_arched_window(
            bm_brass, bm_crimson_win,
            P(bx, by + sy * 0.186, 0.50),
            math.pi * 0.5 if sy > 0 else -math.pi * 0.5,
            0.095, 0.20, frame_depth=0.032, frame_thick=0.014, arch_segs=6,
        )
        _add_arched_window(
            bm_brass, bm_crimson_win,
            P(bx + sx * 0.186, by, 0.50),
            0.0 if sx > 0 else math.pi,
            0.095, 0.20, frame_depth=0.032, frame_thick=0.014, arch_segs=6,
        )

    # 4. Grand South (-Y) Classical Colonnade Portico & Triangular Pediment
    _add_box(bm_stone, P(0.0, -0.78, 0.55), (1.06, 0.22, 0.62), bevel=0.010)
    # Recessed bronze vault doors with crimson fanlight glow
    _add_box(bm_bronze, P(0.0, -0.88, 0.42), (0.30, 0.04, 0.34), bevel=0.006)
    _add_box(bm_brass, P(0.0, -0.902, 0.42), (0.022, 0.016, 0.33))
    _add_arched_window(bm_brass, bm_crimson_win, P(0.0, -0.885, 0.59), -math.pi * 0.5, 0.26, 0.02, frame_depth=0.03, frame_thick=0.015, arch_segs=8)
    # 6 classical fluted limestone columns across the front portico
    for cx_col in (-0.46, -0.28, -0.10, 0.10, 0.28, 0.46):
        _add_fluted_column(bm_stone, bm_trim, cx + cx_col, cy - 0.90, z0 + 0.26, 0.56, radius=0.038)
    # Flanking arched crimson counting-room windows visible in the portico bays
    for wx in (-0.37, 0.37):
        _add_arched_window(bm_brass, bm_crimson_win, P(wx, -0.705, 0.44), -math.pi * 0.5, 0.15, 0.21, frame_depth=0.035, frame_thick=0.014, arch_segs=6)
    # Deep portico entablature & triangular pediment
    _add_box(bm_trim, P(0.0, -0.86, 0.855), (1.10, 0.26, 0.068), bevel=0.008)
    _add_box(bm_brass, P(0.0, -0.98, 0.855), (1.02, 0.030, 0.026))
    # Pediment triangular prism (manual clean wedge for crisp classical lines)
    p_y0, p_y1 = cy - 0.995, cy - 0.72
    p_hw = 0.57
    p_z0, p_z1 = z0 + 0.89, z0 + 1.15
    v_fl = bm_trim.verts.new((cx - p_hw, p_y0, p_z0))
    v_fr = bm_trim.verts.new((cx + p_hw, p_y0, p_z0))
    v_ft = bm_trim.verts.new((cx, p_y0, p_z1))
    v_bl = bm_trim.verts.new((cx - p_hw, p_y1, p_z0))
    v_br = bm_trim.verts.new((cx + p_hw, p_y1, p_z0))
    v_bt = bm_trim.verts.new((cx, p_y1, p_z1))
    for face_vs in ((v_fl, v_fr, v_ft), (v_br, v_bl, v_bt), (v_fl, v_ft, v_bt, v_bl), (v_fr, v_br, v_bt, v_ft), (v_bl, v_br, v_fr, v_fl)):
        bm_trim.faces.new(face_vs).smooth = False
    # Recessed crimson tympanum; the figures on it are added by `_bank_precinct`
    vt_l = bm_tymp.verts.new((cx - 0.42, p_y0 - 0.008, p_z0 + 0.028))
    vt_r = bm_tymp.verts.new((cx + 0.42, p_y0 - 0.008, p_z0 + 0.028))
    vt_t = bm_tymp.verts.new((cx, p_y0 - 0.008, p_z1 - 0.05))
    bm_tymp.faces.new((vt_l, vt_r, vt_t)).smooth = False

    # 5. East (+X), West (-X) & North (+Y) Colonnade Screens + Arched Vault Windows
    for sx in (-1.0, 1.0):
        ang = 0.0 if sx > 0 else math.pi
        for wy in (-0.34, 0.0, 0.34):
            _add_arched_window(bm_brass, bm_crimson_win, P(sx * 0.86, wy, 0.43), ang, 0.16, 0.24, frame_depth=0.04, frame_thick=0.015, arch_segs=7)
        for cy_col in (-0.44, -0.16, 0.16, 0.44):
            _add_fluted_column(bm_stone, bm_trim, cx + sx * 0.895, cy + cy_col, z0 + 0.26, 0.56, radius=0.034)
        _add_box(bm_trim, P(sx * 0.90, 0.0, 0.855), (0.14, 1.04, 0.062), bevel=0.007)

    # North rear facade windows + engaged columns
    for wx in (-0.44, 0.0, 0.44):
        _add_arched_window(bm_brass, bm_crimson_win, P(wx, 0.70, 0.43), math.pi * 0.5, 0.17, 0.24, frame_depth=0.04, frame_thick=0.015, arch_segs=7)
    for cx_col in (-0.54, -0.22, 0.22, 0.54):
        _add_fluted_column(bm_stone, bm_trim, cx + cx_col, cy + 0.73, z0 + 0.26, 0.56, radius=0.034)

    # 6. Stepped Upper Clerestory Atrium Storey (z=0.95..1.24)
    _add_box(bm_granite, P(0.0, 0.0, 1.09), (1.36, 1.16, 0.28), bevel=0.014)
    _add_box(bm_crimson_win, P(0.0, 0.0, 1.11), (1.375, 1.00, 0.085))
    _add_box(bm_crimson_win, P(0.0, 0.0, 1.11), (1.18, 1.175, 0.085))
    # Brass vertical clerestory mullions
    for mx in (-0.45, -0.22, 0.0, 0.22, 0.45):
        for my in (-0.59, 0.59):
            _add_box(bm_brass, P(mx, my, 1.11), (0.022, 0.026, 0.10))
    for my in (-0.36, -0.18, 0.0, 0.18, 0.36):
        for mx in (-0.69, 0.69):
            _add_box(bm_brass, P(mx, my, 1.11), (0.026, 0.022, 0.10))
    _add_box(bm_trim, P(0.0, 0.0, 1.245), (1.42, 1.22, 0.052), bevel=0.008)
    _add_box(bm_slate, P(0.0, 0.0, 1.275), (1.34, 1.14, 0.024))

    # 4 corner slate chimney stacks on the upper atrium deck
    for sx in (-0.58, 0.58):
        for sy in (-0.48, 0.48):
            _add_box(bm_granite, P(sx, sy, 1.34), (0.11, 0.11, 0.15), bevel=0.006)
            _add_cylinder(bm_brass, P(sx, sy, 1.44), 0.024, 0.020, 0.06, segments=8)

    # 7. Hero Glowing Crimson-Brass Skylight Rotunda (z=1.24..2.30)
    rot_r = 0.52
    # Stepped circular granite drum base
    _add_cylinder(bm_stone, P(0.0, 0.0, 1.30), rot_r + 0.07, rot_r + 0.04, 0.09, segments=24)
    _add_cylinder(bm_granite, P(0.0, 0.0, 1.46), rot_r, rot_r, 0.25, segments=24)
    _add_cylinder(bm_trim, P(0.0, 0.0, 1.60), rot_r + 0.055, rot_r + 0.03, 0.055, segments=24)
    _add_cylinder(bm_brass, P(0.0, 0.0, 1.565), rot_r + 0.025, rot_r + 0.025, 0.026, segments=24)

    # 12 engaged limestone drum pilasters & 12 glowing crimson arched drum windows
    for i in range(12):
        ang = 2.0 * math.pi * (i / 12.0)
        px = (rot_r + 0.01) * math.cos(ang)
        py = (rot_r + 0.01) * math.sin(ang)
        _add_cylinder(bm_stone, P(px, py, 1.46), 0.028, 0.025, 0.24, segments=8)

        w_ang = ang + math.pi / 12.0
        wx = rot_r * math.cos(w_ang)
        wy = rot_r * math.sin(w_ang)
        _add_arched_window(
            bm_brass, bm_crimson_win,
            P(wx, wy, 1.365), w_ang,
            0.125, 0.115, frame_depth=0.028, frame_thick=0.012, arch_segs=6,
        )

    # Curved glowing crimson glass dome shell
    dome_z0 = 1.615
    dome_h = 0.42
    dome_r = 0.48
    ring_segs = 24
    lat_segs = 10
    dome_rings = []
    for il in range(lat_segs):
        phi = (math.pi * 0.48) * (il / lat_segs)
        rr = dome_r * math.cos(phi)
        zz = dome_z0 + dome_h * (math.sin(phi) ** 0.88)
        ring = []
        for ir in range(ring_segs):
            th = 2.0 * math.pi * (ir / ring_segs)
            ring.append(bm_crimson_dome.verts.new(P(rr * math.cos(th), rr * math.sin(th), zz)))
        dome_rings.append(ring)
    apex_v = bm_crimson_dome.verts.new(P(0.0, 0.0, dome_z0 + dome_h + 0.01))
    for il in range(lat_segs - 1):
        r0 = dome_rings[il]
        r1 = dome_rings[il + 1]
        for ir in range(ring_segs):
            inext = (ir + 1) % ring_segs
            bm_crimson_dome.faces.new((r0[ir], r0[inext], r1[inext], r1[ir])).smooth = True
    last_r = dome_rings[-1]
    for ir in range(ring_segs):
        inext = (ir + 1) % ring_segs
        bm_crimson_dome.faces.new((last_r[ir], last_r[inext], apex_v)).smooth = True

    # 12 bold projecting burnished-brass meridional skylight ribs
    for i in range(12):
        th = 2.0 * math.pi * (i / 12.0)
        rib_pts = []
        for k in range(11):
            phi = (math.pi * 0.47) * (k / 10.0)
            rr = (dome_r + 0.014) * math.cos(phi)
            zz = dome_z0 + dome_h * (math.sin(phi) ** 0.88)
            rib_pts.append(P(rr * math.cos(th), rr * math.sin(th), zz))
        _add_tube_along_points(bm_brass, rib_pts, radius=0.016, sides=5)

    # 3 concentric brass tension rings framing the crimson glass panes
    for phi_deg in (18.0, 42.0, 66.0):
        phi = math.radians(phi_deg)
        rr = (dome_r + 0.013) * math.cos(phi)
        zz = dome_z0 + dome_h * (math.sin(phi) ** 0.88)
        r_pts = [P(rr * math.cos(2.0 * math.pi * k / 24), rr * math.sin(2.0 * math.pi * k / 24), zz) for k in range(24)]
        _add_tube_along_points(bm_brass, r_pts, radius=0.012, sides=5, closed=True)

    # Crowning circular brass skylight lantern cupola & beacon finial
    lan_z = dome_z0 + dome_h - 0.01
    _add_cylinder(bm_brass, P(0.0, 0.0, lan_z + 0.02), 0.165, 0.145, 0.045, segments=16)
    _add_cylinder(bm_lamp, P(0.0, 0.0, lan_z + 0.095), 0.105, 0.105, 0.115, segments=12)
    for i in range(6):
        th = 2.0 * math.pi * (i / 6.0)
        _add_cylinder(bm_brass, P(0.118 * math.cos(th), 0.118 * math.sin(th), lan_z + 0.095), 0.012, 0.010, 0.125, segments=6)
    _add_cylinder(bm_brass, P(0.0, 0.0, lan_z + 0.175), 0.142, 0.036, 0.075, segments=16)
    _add_uv_sphere(bm_brass, P(0.0, 0.0, lan_z + 0.225), (0.038, 0.038, 0.038), u_segs=10, v_segs=7)
    _add_cylinder(bm_brass, P(0.0, 0.0, lan_z + 0.30), 0.014, 0.003, 0.13, segments=8)

    # 8. Flanking Courtyard Brass Gaslamps / Security Braziers
    for lx, ly in ((-0.56, -0.89), (0.56, -0.89), (-0.98, -0.54), (0.98, -0.54)):
        _add_gaslamp(bm_iron, bm_brass, bm_lamp, P(lx, ly, 0.10), height=0.30, globe_r=0.034)

    # Commit meshes into collection
    _finish_bm(bm_dark, "Vaults_GraniteBase", mats["granite_dark"], coll)
    _finish_bm(bm_granite, "Vaults_FortressGranite", mats["granite"], coll)
    _finish_bm(bm_stone, "Vaults_Limestone", mats["limestone"], coll)
    _finish_bm(bm_trim, "Vaults_LimestoneTrim", mats["limestone_trim"], coll)
    _finish_bm(bm_slate, "Vaults_SlateRoofs", mats["slate"], coll)
    _finish_bm(bm_iron, "Vaults_WroughtIron", mats["wrought_iron"], coll)
    _finish_bm(bm_brass, "Vaults_BurnishedBrass", mats["brass"], coll)
    _finish_bm(bm_bronze, "Vaults_VaultDoors", mats["bronze_dark"], coll)
    _finish_bm(bm_tymp, "Vaults_Tympanum", mats["tympanum_crimson"], coll)
    _finish_bm(bm_crimson_win, "Vaults_CrimsonWindows", mats["crimson_window"], coll)
    _finish_bm(bm_crimson_dome, "Vaults_CrimsonRotundaGlass", mats["crimson_glass"], coll, smooth=True)
    _finish_bm(bm_lamp, "Vaults_BeaconLamps", mats["amber_lamp"], coll, smooth=True)


# ---------------------------------------------------------------------------
# Grounds, people and traffic
# ---------------------------------------------------------------------------
def _kew_gardens(coll) -> None:
    """Formal gardens round the Palm House, over the plain ring that the base plate draws there."""
    spec = LC.DISTRICTS[5]
    cx, cy, S = spec.x, spec.y, LONDON_S
    k = _Garden(coll, "Cons_Garden", seed=1848)
    f = _Garden(_no_ink(), "Cons_Fine", seed=1849)  # hair-fine things: no outline
    hedge, hedge2, lawn, lawn2 = "#4C6B3F", "#5F8049", "#8F9C68", "#9DA875"

    # Lawn, gravel circuit, inner lawn
    _add_rounded_rect_prism(k.bm(lawn), cx, cy - 0.04, 0.0, 0.030, 1.46, 1.42, corner_r=0.95, corner_segs=10, smooth_sides=False)
    _add_rounded_rect_prism(k.bm("sandstone"), cx, cy - 0.04, 0.0, 0.036, 1.36, 1.32, corner_r=0.90, corner_segs=10, smooth_sides=False)
    _add_rounded_rect_prism(k.bm(lawn2), cx, cy - 0.04, 0.0, 0.041, 1.25, 1.21, corner_r=0.84, corner_segs=10, smooth_sides=False)
    k.box("sandstone", cx, cy - 0.96, 0.042, 2.05, 0.11, 0.008)
    k.box("sandstone", cx, cy - 1.20, 0.043, 0.17, 0.50, 0.010)
    k.cyl("sandstone", cx, cy - 1.17, 0.044, 0.31, 0.31, 0.012, segs=28)

    # The jungle under the glass
    for x, y, h, L, m in (
        (0.02, 0.05, 1.12, 0.40, "#6F9A4C"), (-0.22, -0.26, 0.62, 0.32, "#86AD58"), (0.24, -0.22, 0.72, 0.32, "#5F8A48"), (-0.18, 0.28, 0.86, 0.32, "#5F8A48"), (0.22, 0.30, 0.80, 0.30, "#86AD58"),
        (-0.50, -0.10, 0.30, 0.27, "#6F9A4C"), (-0.80, 0.02, 0.20, 0.24, "#86AD58"), (-0.64, 0.24, 0.30, 0.24, "#5F8A48"), (0.52, -0.08, 0.28, 0.27, "#86AD58"), (0.80, 0.02, 0.22, 0.24, "#6F9A4C"), (0.66, 0.24, 0.30, 0.24, "#5F8A48"),
    ):
        f.palm(cx + x, cy + y, 0.32, h, fronds=10, length=L, width=0.075, r=0.022, mat=m, mat2=hedge2, n=6)
    for i in range(16):
        x = -0.84 + 1.68 * i / 15
        f.rosette((hedge2, "#86AD58", "#A8BE62")[i % 3], cx + x, cy - 0.30 + 0.08 * (i % 3), 0.33, 6, 0.17, 0.040, elev=1.0, bend=1.3, n=3)

    # Lily pond with a jet
    px, py = cx, cy - 1.17
    k.lathe("limestone", px, py, 0.045, [(0.225, 0), (0.225, 0.040), (0.185, 0.040), (0.185, 0.020)], segs=24)
    k.cyl("#7FA3AB", px, py, 0.070, 0.187, 0.187, 0.008, segs=24)
    for a, q, r in ((200, 0.12, 0.045), (250, 0.13, 0.038), (330, 0.12, 0.048), (20, 0.13, 0.036), (120, 0.13, 0.040)):
        x, y = px + math.cos(math.radians(a)) * q, py + math.sin(math.radians(a)) * q
        f.cyl(hedge2, x, y, 0.078, r, r, 0.008, segs=10)
        if a in (200, 330, 120):
            f.ball("rose", x, y, 0.092, 0.020, detail=1)
    k.lathe("limestone", px, py, 0.07, [(0.035, 0), (0.018, 0.02), (0.05, 0.05), (0.05, 0.06)], segs=10)
    f.lathe("steam", px, py, 0.13, [(0.010, 0), (0.014, 0.08), (0.034, 0.12), (0.004, 0.15)], segs=8)

    # Box parterres filled with bedding plants
    for sx in (-1, 1):
        bx, by, w, d = cx + sx * 0.66, cy - 1.13, 0.56, 0.21
        for dy in (-d / 2, d / 2):
            f.box(hedge, bx, by + dy, 0.066, w, 0.035, 0.050)
        for i in range(4):
            f.box(hedge, bx - w / 2 + w * i / 3, by, 0.066, 0.035, d, 0.050)
        for i, m in enumerate(("vermilion", "weld", "plum") if sx < 0 else ("plum", "weld", "vermilion")):
            c = bx - w / 3 + w * i / 3
            f.box(hedge2, c, by, 0.052, w / 3 - 0.04, d - 0.04, 0.022)
            for u in range(5):
                for v in range(5):
                    f.ball(m if (u + v) % 4 else "cream", c + (u - 2) * 0.027, by + (v - 2) * 0.034, 0.068, 0.013, detail=1)
        # Round beds at the corners with a clipped yew
        rx, ry = cx + sx * 1.13, cy - 0.86
        k.cyl(hedge, rx, ry, 0.058, 0.125, 0.125, 0.040, segs=16)
        for u in range(22):
            a = 2 * math.pi * u / 22
            f.ball(("rose", "cream")[u % 2] if sx < 0 else ("vermilion", "weld")[u % 2], rx + math.cos(a) * 0.092, ry + math.sin(a) * 0.092, 0.084, 0.014, detail=1)
        k.lathe(hedge2, rx, ry, 0.08, [(0.055, 0), (0.048, 0.05), (0.030, 0.11), (0.004, 0.19)], segs=9)

    def yew(x, y, s=1.0, tiers=True):
        k.cyl("umber", x, y, 0.05, 0.010, 0.010, 0.04, segs=6)
        if tiers:
            for z, r in ((0.065, 0.062), (0.135, 0.046), (0.195, 0.030)):
                k.lathe(hedge, x, y, z * s, [(r * s, 0), (r * 0.92 * s, 0.022 * s), (r * 0.3 * s, 0.062 * s)], segs=9)
        else:
            k.lathe(hedge2, x, y, 0.06, [(0.050 * s, 0), (0.044 * s, 0.10 * s), (0.004, 0.26 * s)], segs=8)

    for x, y, t in ((-0.27, -1.36, True), (0.27, -1.36, True), (-0.97, -1.22, False), (0.97, -1.22, False), (-1.30, -0.50, True), (1.30, -0.50, True), (-1.32, -0.12, False), (1.32, -0.12, False), (-1.32, 0.28, True), (1.32, 0.28, True)):
        yew(cx + x, cy + y, tiers=t)
    for x, y, s in ((-1.18, 0.78, 0.30), (-0.78, 1.14, 0.34), (-0.25, 1.22, 0.28), (0.36, 1.20, 0.34), (0.86, 1.10, 0.30), (1.20, 0.74, 0.32)):
        k.tree(cx + x, cy + y, 0.03, s=s, mat=(hedge, hedge2)[s > 0.31])

    # Railings and gate piers on the south front
    for sx in (-1, 1):
        k.box("limestone", cx + sx * 0.13, cy - 1.43, 0.10, 0.065, 0.065, 0.16, bevel=0.005)
        k.ball("limestone", cx + sx * 0.13, cy - 1.43, 0.20, 0.030, detail=1)
        for z in (0.07, 0.13):
            f.beam("iron", (cx + sx * 0.16, cy - 1.43, z), (cx + sx * 0.70, cy - 1.40, z), 0.008)
        for i in range(19):
            x = 0.17 + i * 0.029
            f.beam("iron", (cx + sx * x, cy - 1.43 + 0.055 * (x - 0.16), 0.03), (cx + sx * x, cy - 1.43 + 0.055 * (x - 0.16), 0.155), 0.007)

    # Urns with agaves along the terrace, benches on the walk
    for x in (-1.0, -0.62, 0.62, 1.0):
        k.lathe("limestone", cx + x, cy - 0.78, 0.13, [(0.030, 0), (0.014, 0.03), (0.042, 0.075)], segs=9)
        f.rosette(hedge2, cx + x, cy - 0.78, 0.20, 9, 0.085, 0.014, elev=0.9, bend=0.6, n=3)
    for sx in (-1, 1):
        f.box("umber", cx + sx * 0.52, cy - 0.94, 0.085, 0.13, 0.035, 0.012)
        f.box("umber", cx + sx * 0.52, cy - 0.925, 0.110, 0.13, 0.010, 0.040)

    # Visitors: (x, y, z, facing, coat, lady, parasol)
    for x, y, z, face, coat, lady, sun in (
        (-0.36, -1.00, 0.046, 300, "teal", True, "cream"), (-0.44, -1.01, 0.046, 300, "charcoal", False, None),
        (0.34, -1.22, 0.046, 150, "plum", True, "rose"), (0.05, -0.93, 0.13, 90, "rose", True, None), (-0.03, -0.92, 0.13, 90, "umber", False, None),
        (0.80, -0.98, 0.046, 200, "slateblue", True, "weld"), (0.88, -0.97, 0.046, 200, "moss", False, None),
        (-0.86, -0.97, 0.046, 20, "madder", True, "cream"), (0.02, -1.42, 0.046, 95, "indigo", True, "vermilion"), (-0.05, -1.41, 0.046, 95, "charcoal", False, None),
        (-1.29, -0.75, 0.040, 70, "plum", False, None), (1.28, -0.72, 0.040, 250, "teal", True, "rose"),
    ):
        f.worker(cx + x, cy + y, z, face=face, coat=coat, skirt=lady, hat="bonnet" if lady else "topper", s=S * 1.1)
        if sun:
            f.lathe(sun, cx + x, cy + y - 0.01, z + 0.165, [(0.055, 0), (0.030, 0.022), (0.003, 0.036)], segs=8)
    f.handcart(cx - 0.98, cy - 1.05, 0.042, face=0, s=S * 1.1, load="none")
    for d in (-0.03, 0.03):
        f.rosette(hedge2, cx - 0.96 + d, cy - 1.05, 0.10, 7, 0.085, 0.014, elev=1.0, bend=1.0, n=3)
    k.finish()
    f.finish()


def _bank_precinct(coll) -> None:
    """Paved forecourt, screen walls, sculpture and guarded traffic of the Bank."""
    spec = LC.DISTRICTS[6]
    bx, by, S = spec.x + 0.08, spec.y - 0.20, LONDON_S
    k = _Bank(coll, "Vaults_Precinct", seed=1694)
    f = _Bank(_no_ink(), "Vaults_Fine", seed=1695)  # hair-fine things: no outline
    pave_c, hx, hy, r = (spec.x + 0.02, spec.y - 0.175), 1.42, 1.185, 0.90
    _add_rounded_rect_prism(k.bm("limestone"), pave_c[0], pave_c[1], 0.0, 0.030, hx, hy, corner_r=r, corner_segs=10, smooth_sides=False)
    _add_rounded_rect_prism(k.bm("#CDBE9E"), pave_c[0], pave_c[1], 0.0, 0.034, hx - 0.07, hy - 0.07, corner_r=r - 0.06, corner_segs=10, smooth_sides=False)

    def inside(x, y):
        qx, qy = abs(x - pave_c[0]) - (hx - r), abs(y - pave_c[1]) - (hy - r)
        return math.hypot(max(qx, 0.0), max(qy, 0.0)) < r - 0.10

    t = 0.235
    for ix in range(-7, 8):
        for iy in range(-6, 7):
            x, y = bx + ix * t, by + iy * t
            if (ix + iy) % 2 and all(inside(x + a * t / 2, y + b * t / 2) for a in (-1, 1) for b in (-1, 1)) and not (abs(ix * t) < 0.85 and abs(iy * t) < 0.65):
                f.box("#B9AA8B", x, y, 0.034, t, t, 0.006)

    # Rusticated screen walls: three courses, coping, blind niches, piers with balls
    def screen(x0, y0, x1, y1):
        n = max(1, round(math.hypot(x1 - x0, y1 - y0) / 0.16))
        along_x = abs(x1 - x0) > abs(y1 - y0)
        L = abs(x1 - x0) + abs(y1 - y0)
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        k.box("crypt", mx, my, 0.06, L if along_x else 0.10, 0.10 if along_x else L, 0.06)
        for c in range(3):
            for i in range(n):
                f = (i + 0.5) / n
                x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
                k.box(("sandstone", "limestone")[(i + c) % 2], x, y, 0.125 + c * 0.075, L / n if along_x else 0.075, 0.075 if along_x else L / n, 0.072, bevel=0.010)
        k.box("limestone", mx, my, 0.335, L if along_x else 0.115, 0.115 if along_x else L, 0.035, bevel=0.005)

    wx, wy0, wy1 = 1.27, -0.62, 0.62
    for s in (-1, 1):
        screen(bx + s * 1.03, by + wy0, bx + s * wx, by + wy0)
        screen(bx + s * wx, by + wy0, bx + s * wx, by + wy1)
        for y in (wy0, 0.0, wy1):
            k.box("limestone", bx + s * wx, by + y, 0.21, 0.13, 0.13, 0.36, bevel=0.010)
            k.ball("limestone", bx + s * wx, by + y, 0.425, 0.042, detail=2)
        for y in (-0.30, 0.32):
            k.tree(bx + s * 1.14, by + y, 0.03, s=0.23)

    # Sculpture: the pediment group, and figures along the skyline
    y = by - 1.018
    f.lathe("limestone", bx, y, 0.925, [(0.045, 0), (0.035, 0.05), (0.030, 0.10), (0.010, 0.115)], segs=8)
    f.ball("limestone", bx, y, 0.925 + 0.135, 0.020, detail=1)
    f.cyl("brass", bx - 0.055, y, 0.965, 0.030, 0.030, 0.014, segs=12, axis="Y")
    f.beam("brass", (bx + 0.050, y, 0.925), (bx + 0.050, y, 1.075), 0.011)
    for s in (-1, 1):
        f.lathe("limestone", bx + s * 0.13, y, 0.925, [(0.034, 0), (0.024, 0.06), (0.008, 0.075)], segs=8)
        f.ball("limestone", bx + s * 0.13, y, 1.016, 0.016, detail=1)
        f.beam("limestone", (bx + s * 0.20, y, 0.965), (bx + s * 0.32, y, 0.938), 0.034)
        f.ball("limestone", bx + s * 0.20, y, 0.995, 0.015, detail=1)
        f.coin_bag(bx + s * 0.365, y, 0.922, s=0.12)
    f.statue(bx, by - 0.90, 1.145, h=0.20)
    for s in (-1, 1):
        f.box("limestone", bx + s * 0.54, by - 0.92, 0.935, 0.07, 0.08, 0.06)
        f.statue(bx + s * 0.54, by - 0.92, 0.965, h=0.15, attr="scales")
        f.urn(bx + s * 0.70, by - 0.70, 1.065, s=0.17)
        for y1 in (-0.36, 0.0, 0.36):
            f.urn(bx + s * 0.85, by + y1, 1.065, s=0.17)
    f.beam("iron", (bx, by + 0.02, 2.24), (bx, by + 0.02, 2.44), 0.010)
    f.sheet("vermilion", (bx + 0.004, by + 0.02, 2.35), (bx + 0.16, by + 0.02, 2.34), (bx + 0.16, by + 0.02, 2.43), (bx + 0.004, by + 0.02, 2.44), nx=4, nz=1, ripple=0.012, waves=1.0)

    # Sentries in their boxes either side of the steps
    G = 0.036
    for s in (-1, 1):
        f.box("indigo", bx + s * 0.62, by - 1.00, G + 0.105, 0.085, 0.075, 0.21, bevel=0.004)
        f.box("coal", bx + s * 0.62, by - 1.040, G + 0.095, 0.052, 0.004, 0.165)
        f.lathe("indigo", bx + s * 0.62, by - 1.00, G + 0.21, [(0.066, 0), (0.006, 0.05)], segs=4)
        f.worker(bx + s * 0.54, by - 1.06, G, face=270, coat="vermilion", legs="indigo", hat="topper", s=S * 1.1)
        f.beam("umber", (bx + s * 0.54 + 0.026, by - 1.075, G), (bx + s * 0.54 + 0.026, by - 1.075, G + 0.18), 0.008)

    # Bullion wagon between two mounted guards, a cab, and business on the steps
    f.wagon(bx + 0.02, by - 1.11, G, face=180, s=S * 1.05)
    for x in (-0.52, 0.34):
        f.horse(bx + x, by - 1.12, G, face=180, s=S, mat="chestnut")
        f.worker(bx + x, by - 1.12, G + 0.075, face=180, pose="sit", coat="vermilion", legs="indigo", hat="topper", s=S * 1.05)
    f.hansom(bx + 0.98, by - 0.86, G, face=200, s=S * 1.05)
    for x, y, z, face, coat, lady in (
        (-0.12, -0.92, 0.12, 90, "charcoal", False), (0.10, -0.96, 0.08, 270, "umber", False), (0.18, -0.95, 0.08, 250, "plum", True),
        (-0.84, -1.00, G, 20, "moss", False), (-0.92, -0.93, G, 300, "slateblue", True), (0.80, -1.00, G, 160, "charcoal", False),
        (-1.16, -0.78, G, 330, "tan", False), (-1.36, -0.30, G, 280, "teal", True), (1.38, -0.20, G, 250, "indigo", False), (1.18, -0.76, G, 200, "rose", True),
    ):
        f.worker(bx + x, by + y, z, face=face, coat=coat, skirt=lady, hat="bonnet" if lady else "topper", s=S * 1.1)
    k.finish()
    f.finish()


# ---------------------------------------------------------------------------
# Public Entry Point
# ---------------------------------------------------------------------------
def build_conservatory_vaults():
    """Build Kew Botanical Conservatory (Ch 5) and Royal Ledger Vaults (Ch 6).

    Returns the populated `LDN_ConsVaults` Blender collection.
    """
    coll = LC.get_or_create_collection(LC.COLL_CONS_VAULTS, clear=True)
    mats = _build_materials()
    _build_kew_conservatory(coll, mats)
    _build_royal_ledger_vaults(coll, mats)
    _kew_gardens(coll)
    _bank_precinct(coll)
    return coll


if __name__ == "__main__":
    build_conservatory_vaults()
