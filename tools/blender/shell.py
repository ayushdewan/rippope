"""Red Hook Textile Mills: the sliced-open shell, its rooftop, its yard and the lift cage.

Builds two collections defined in `coords.py`:
  - `RH_Shell`: the mill with three identical empty bays (Z0=0.0, Z1=-3.4, Z2=-6.8, slab 0.35), so that any floor
    can ride through any bay:
      * polychrome brick weaving shed with four arched windows, limestone quoins and belt courses
      * sawtooth north-light roof, cut back so that the looms show, on an iron girder at the cut edge
      * on the roof: painted sign, clock and bell turret, cast-iron water tank and a tapering stack with smoke
      * open iron lift shaft on the left (ELEVATOR_XY) with its wheelhouse
      * on the right the mill yard over a section of London clay, with a hoist beam, a bale cart and porters
  - `RH_LiftCage`: brass birdcage lift with its attendant and lantern, centred at ELEVATOR_XY on Z0.

The girder at the cut edge hides the line where the app clips the riding floors, so leave it at that height.
"""

from __future__ import annotations

import math
import os
import sys
from typing import Dict, List, Optional, Sequence, Tuple

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

try:
    import coords as C
    import engraving_style as es
except ImportError:
    from . import coords as C  # type: ignore
    from . import engraving_style as es  # type: ignore

# ---------------------------------------------------------------------------
# Architectural Constants (strictly aligned with coords.py orthographic grid)
# ---------------------------------------------------------------------------
_SLAB_CLEAR = 0.015  # 1.5 cm below Z0/Z1/Z2 so floor planks/flagstones never z-fight
_WALL_Y_BACK_IN = C.SLOT1_Y_MAX + 0.02  # 2.22 m (2 cm behind SLOT1_Y_MAX=2.20)
_WALL_Y_BACK_OUT = C.Y_MAX              # 2.60 m
_LEFT_WALL_X_IN = C.SLOT1_X_MIN - 0.02  # -5.42 m (clear of SLOT1_X_MIN=-5.40)
_RIGHT_WALL_X_IN = C.SLOT1_X_MAX + 0.02 # +5.42 m (clear of SLOT1_X_MAX=+5.40)

# Elevator shaft interior & slab notch
_SHAFT_HX = C.ELEVATOR_SIZE[0] * 0.5    # 0.525 m
_SHAFT_HY = C.ELEVATOR_SIZE[1] * 0.5    # 0.525 m
_SHAFT_X0 = C.ELEVATOR_XY[0] - _SHAFT_HX
_SHAFT_X1 = C.ELEVATOR_XY[0] + _SHAFT_HX
_SHAFT_Y0 = C.ELEVATOR_XY[1] - _SHAFT_HY
_SHAFT_Y1 = C.ELEVATOR_XY[1] + _SHAFT_HY

# 4 Sawtooth roof bays along X (gentle Welsh slate slope left->right, steep
# glazed north-light skylight dropping on +X facing the front-right sun/camera)
_SAWTOOTH_BAYS: List[Tuple[float, float, float]] = [
    (-6.0, -3.78, -3.0),
    (-3.0, -0.78,  0.0),
    ( 0.0,  2.22,  3.0),
    ( 3.0,  5.22,  6.0),
]

# 4 arched factory windows on Z0 back wall aligned to ROOM_XY columns
_WIN_XS = C.STATION_XS
_WIN_W = 1.48
_WIN_SILL_Z = C.Z0 + 0.66
_WIN_SPRING_Z = C.Z0 + 1.66
_WIN_CROWN_Z = C.Z0 + 2.26  # safely 0.39 m below EAVES_Z=2.65


# ---------------------------------------------------------------------------
# Materials (100% engraving_style hand-colored copperplate palette)
# ---------------------------------------------------------------------------
def _get_materials() -> Dict[str, object]:
    return {
        "brick": es.mat_terracotta_brick(),
        "brick_deep": es.mat_red_brick(),
        "limestone": es.mat_limestone(),
        "sandstone": es.mat_sandstone(),
        "crypt_stone": es.mat_deep_crypt_stone(),
        "cobble": es.mat_cobblestone(),
        "slate": es.mat_slate_roof(),
        "timber": es.mat_aged_timber(),
        "iron": es.mat_wrought_iron(),
        "brass": es.mat_burnished_brass(),
        "glass": es.mat_engraved_glass(),
        "lantern": es.mat_lantern_glow(),
        "cream_brick": es.make_engraved_material("Eng_CreamBrick", es.hex_to_linear_rgb("#D9C08F"), hatch_scale=16.0, roughness=0.92, hatch_strength=0.40),
        "blue_brick": es.make_engraved_material("Eng_BlueBrick", es.hex_to_linear_rgb("#5C6470"), hatch_scale=16.0, roughness=0.92, hatch_strength=0.42),
        "cut_cap": es.make_engraved_material(
            "Eng_CutawaySectionCap",
            es.hex_to_linear_rgb("#8C7D6B"),
            hatch_scale=52.0,
            roughness=0.92,
            hatch_strength=0.48,
        ),
    }


# ---------------------------------------------------------------------------
# BMesh Utilities (clean per-face smoothing, crisp Freestyle creases)
# ---------------------------------------------------------------------------
def _finalize_bm(
    bm,
    name: str,
    coll,
    materials: Sequence[object],
    bevel_width: float = 0.0,
    bevel_segments: int = 1,
    smooth_default: bool = False,
):
    import bpy
    import bmesh

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_width > 0.0 and len(bm.edges) > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel_width,
            segments=bevel_segments,
            affect="EDGES",
            clamp_overlap=True,
        )

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    if len(mesh.polygons) > 0 and smooth_default:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    for m in materials:
        obj.data.materials.append(m)
    C.link_only(obj, coll)
    return obj


def _add_box(
    bm,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    mat_idx: int = 0,
    front_mat_idx: Optional[int] = None,
    smooth: bool = False,
):
    v000 = bm.verts.new((x0, y0, z0))
    v100 = bm.verts.new((x1, y0, z0))
    v110 = bm.verts.new((x1, y1, z0))
    v010 = bm.verts.new((x0, y1, z0))
    v001 = bm.verts.new((x0, y0, z1))
    v101 = bm.verts.new((x1, y0, z1))
    v111 = bm.verts.new((x1, y1, z1))
    v011 = bm.verts.new((x0, y1, z1))

    fm = front_mat_idx if front_mat_idx is not None else mat_idx
    quads = [
        ((v000, v010, v110, v100), mat_idx),
        ((v001, v101, v111, v011), mat_idx),
        ((v000, v100, v101, v001), fm),
        ((v110, v010, v011, v111), mat_idx),
        ((v010, v000, v001, v011), mat_idx),
        ((v100, v110, v111, v101), mat_idx),
    ]
    out = []
    for verts, mi in quads:
        f = bm.faces.new(verts)
        f.material_index = mi
        f.smooth = smooth
        out.append(f)
    return out


def _add_prism_xz(
    bm,
    pts_xz: Sequence[Tuple[float, float]],
    y0: float,
    y1: float,
    mat_idx: int = 0,
    front_mat_idx: Optional[int] = None,
):
    n = len(pts_xz)
    front_v = [bm.verts.new((x, y0, z)) for (x, z) in pts_xz]
    back_v = [bm.verts.new((x, y1, z)) for (x, z) in pts_xz]
    f0 = bm.faces.new(front_v)
    f0.material_index = front_mat_idx if front_mat_idx is not None else mat_idx
    f1 = bm.faces.new(list(reversed(back_v)))
    f1.material_index = mat_idx
    for i in range(n):
        j = (i + 1) % n
        fs = bm.faces.new((front_v[i], back_v[i], back_v[j], front_v[j]))
        fs.material_index = mat_idx


def _add_beam_between(
    bm,
    p0: Tuple[float, float, float],
    p1: Tuple[float, float, float],
    wx: float,
    wy: float,
    mat_idx: int = 0,
):
    from mathutils import Vector

    a, b = Vector(p0), Vector(p1)
    d = b - a
    if d.length < 1e-6:
        return
    z_ax = d.normalized()
    ref = Vector((0.0, 1.0, 0.0)) if abs(z_ax.y) < 0.92 else Vector((1.0, 0.0, 0.0))
    x_ax = ref.cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    hx, hy = wx * 0.5, wy * 0.5
    offs = [
        -x_ax * hx - y_ax * hy,
         x_ax * hx - y_ax * hy,
         x_ax * hx + y_ax * hy,
        -x_ax * hx + y_ax * hy,
    ]
    r0 = [bm.verts.new(a + o) for o in offs]
    r1 = [bm.verts.new(b + o) for o in offs]
    f0 = bm.faces.new(list(reversed(r0)))
    f0.material_index = mat_idx
    f1 = bm.faces.new(r1)
    f1.material_index = mat_idx
    for i in range(4):
        j = (i + 1) % 4
        fs = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
        fs.material_index = mat_idx


def _add_cylinder_between(
    bm,
    p0: Tuple[float, float, float],
    p1: Tuple[float, float, float],
    r0: float,
    r1: Optional[float] = None,
    segments: int = 12,
    mat_idx: int = 0,
    cap: bool = True,
    smooth_sides: bool = False,
):
    from mathutils import Vector

    if r1 is None:
        r1 = r0
    a, b = Vector(p0), Vector(p1)
    d = b - a
    if d.length < 1e-6:
        return
    z_ax = d.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(z_ax.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    x_ax = ref.cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    ring0, ring1 = [], []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        u = x_ax * math.cos(ang) + y_ax * math.sin(ang)
        ring0.append(bm.verts.new(a + u * r0))
        ring1.append(bm.verts.new(b + u * r1))
    for i in range(segments):
        j = (i + 1) % segments
        f = bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
        f.material_index = mat_idx
        f.smooth = smooth_sides
    if cap:
        f0 = bm.faces.new(list(reversed(ring0)))
        f0.material_index = mat_idx
        f1 = bm.faces.new(ring1)
        f1.material_index = mat_idx


def _add_torus(
    bm,
    center: Tuple[float, float, float],
    axis: str,
    major_r: float,
    minor_r: float,
    major_seg: int = 24,
    minor_seg: int = 8,
    mat_idx: int = 0,
):
    from mathutils import Vector

    c = Vector(center)
    if axis == "X":
        u_ax, v_ax, w_ax = Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))
    elif axis == "Y":
        u_ax, v_ax, w_ax = Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0))
    else:
        u_ax, v_ax, w_ax = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

    rings = []
    for i in range(major_seg):
        th = 2.0 * math.pi * i / major_seg
        radial = u_ax * math.cos(th) + v_ax * math.sin(th)
        rc = c + radial * major_r
        ring = []
        for j in range(minor_seg):
            ph = 2.0 * math.pi * j / minor_seg
            ring.append(bm.verts.new(rc + radial * (minor_r * math.cos(ph)) + w_ax * (minor_r * math.sin(ph))))
        rings.append(ring)

    for i in range(major_seg):
        ni = (i + 1) % major_seg
        for j in range(minor_seg):
            nj = (j + 1) % minor_seg
            f = bm.faces.new((rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]))
            f.material_index = mat_idx


def _kit(coll, prefix: str, seed: int = 1851):
    from victorian_kit import Kit

    return Kit(coll, prefix, seed=seed)


def inlay(k, mat: str, pts, up=(0.0, -1.0, 0.0), proud: float = 0.006, sunk: float = 0.014, slope: float = 1.3) -> None:
    """Flat colour let into a surface without an ink outline: stripes, tiles, punched holes, wallpaper.

    Freestyle inks every edge about 0.04 wide, which drowns fine pattern. The rim of an inlay is sunk below the
    surface it decorates, so only its face shows. `pts` is a convex outline lying in the surface; `up` is any
    direction pointing out of it. On a level surface the far edge still catches a thin line, which suits tiles; pass
    `slope=5, proud=0.002, sunk=0.005` to lose it. `k` is a `victorian_kit.Kit`.
    """
    from mathutils import Vector

    vs = [Vector(q) for q in pts]
    n = (vs[1] - vs[0]).cross(vs[2] - vs[0]).normalized()
    if n.dot(Vector(up)) < 0:
        vs.reverse()
        n = -n
    m = len(vs)
    outs = []
    for i in range(m):
        e0, e1 = (vs[i] - vs[i - 1]).normalized(), (vs[(i + 1) % m] - vs[i]).normalized()
        a, b = e0.cross(n), e1.cross(n)
        outs.append((a + b) / max(0.25, 1.0 + a.dot(b)))
    bm = k.bm(mat)
    rim = [bm.verts.new(v + o * slope * sunk - n * sunk) for v, o in zip(vs, outs)]
    top = [bm.verts.new(v - o * slope * proud + n * proud) for v, o in zip(vs, outs)]
    bm.faces.new(top)
    for i in range(m):
        j = (i + 1) % m
        bm.faces.new((rim[i], rim[j], top[j], top[i]))


def inlay_front(k, mat: str, x: float, y: float, z: float, w: float, h: float, lozenge: bool = False) -> None:
    """`inlay` centred on `(x, y, z)` in a wall that faces the viewer."""
    if lozenge:
        inlay(k, mat, [(x - w / 2, y, z), (x, y, z - h / 2), (x + w / 2, y, z), (x, y, z + h / 2)])
    else:
        inlay(k, mat, [(x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2), (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2)])


def inlay_top(k, mat: str, x: float, y: float, z: float, w: float, d: float, lozenge: bool = False, soft: bool = False) -> None:
    """`inlay` centred on `(x, y, z)` in a floor or table top; `soft` drops the line along its far edge."""
    kw = {"slope": 5.0, "proud": 0.002, "sunk": 0.005} if soft else {}
    if lozenge:
        inlay(k, mat, [(x - w / 2, y, z), (x, y - d / 2, z), (x + w / 2, y, z), (x, y + d / 2, z)], up=(0, 0, 1), **kw)
    else:
        inlay(k, mat, [(x - w / 2, y - d / 2, z), (x + w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z), (x - w / 2, y + d / 2, z)], up=(0, 0, 1), **kw)


def cog(k, mat: str, x, y, z, r, t=0.08, teeth=16, spokes=5, axis="Y", phase=0.0, gap="#4B3B2C", hub="brass") -> None:
    """Toothed wheel (or a plain one with `teeth=0`) cut from one plate, its openings let in as `gap`.

    Lighter on ink than `Kit.gear`, so that small wheels keep their colour. Faces the viewer, or up for axis Z.
    """
    if axis == "Y":
        at = lambda a, q, d: (x + math.cos(a) * q, y + d, z + math.sin(a) * q)
        up, near = (0, -1, 0), -t / 2
    elif axis == "Z":
        at = lambda a, q, d: (x + math.cos(a) * q, y + math.sin(a) * q, z + d)
        up, near = (0, 0, 1), t / 2
    else:
        at = lambda a, q, d: (x + d, y + math.cos(a) * q, z + math.sin(a) * q)
        up, near = (1, 0, 0), t / 2
    h = min(0.06, r * 0.18)
    loop = []
    n = teeth or 28
    for i in range(n):
        a = phase + 2 * math.pi * i / n
        p = 2 * math.pi / n
        loop += [(a, r), (a + p * 0.42, r), (a + p * 0.54, r + h), (a + p * 0.88, r + h)] if teeth else [(a, r)]
    bm = k.bm(mat)
    front = [bm.verts.new(at(a, q, -t / 2)) for a, q in loop]
    back = [bm.verts.new(at(a, q, t / 2)) for a, q in loop]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(len(loop)):
        j = (i + 1) % len(loop)
        bm.faces.new((front[i], back[i], back[j], front[j]))
    for i in range(spokes):
        a = phase + 2 * math.pi * (i + 0.5) / spokes
        w0, w1 = math.pi / spokes * 0.50, math.pi / spokes * 0.72
        inlay(k, gap, [at(a - w0, r * 0.36, near), at(a - w1, r * 0.74, near), at(a, r * 0.78, near), at(a + w1, r * 0.74, near), at(a + w0, r * 0.36, near)], up=up)
    k.cyl(hub, *at(0.0, 0.0, near), r * 0.18, r * 0.18, t * 0.7, segs=12, axis=axis)


def arcade(k, mat: str, x0, x1, y0, y1, z0, z1, openings) -> None:
    """Wall between `y0` (near) and `y1` with arched openings down to `z0`, made as one face so that no joints show.

    `openings` lists `(centre x, half width, springing height, rise)` from left to right.
    """
    loop = [(x0, z1), (x0, z0)]
    for cx, hw, spring, rise in openings:
        loop.append((cx - hw, z0))
        loop += [(cx - hw * math.cos(math.pi * i / 14), spring + rise * math.sin(math.pi * i / 14)) for i in range(15)]
        loop.append((cx + hw, z0))
    loop += [(x1, z0), (x1, z1)]
    bm = k.bm(mat)
    front = [bm.verts.new((x, y0, z)) for x, z in loop]
    back = [bm.verts.new((x, y1, z)) for x, z in loop]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(len(loop)):
        j = (i + 1) % len(loop)
        bm.faces.new((front[i], back[i], back[j], front[j]))


# ---------------------------------------------------------------------------
# 1. Foundation Plinth (Z = -7.35 .. -7.15)
# ---------------------------------------------------------------------------
def _build_foundation(coll, mats) -> None:
    import bmesh

    bm = bmesh.new()
    # 0=crypt_stone, 1=limestone, 2=cut_cap
    z_top = C.Z2 - C.SLAB_THICKNESS  # -7.15
    z_bot = C.FOUNDATION_Z           # -7.35

    # Stepped ashlar plinth footing
    _add_box(bm, C.X_MIN - 0.16, C.X_MAX + 0.16, -2.36, _WALL_Y_BACK_OUT + 0.14, z_bot, z_bot + 0.12, 0, 0)
    _add_box(bm, C.X_MIN - 0.08, C.X_MAX + 0.08, -2.30, _WALL_Y_BACK_OUT + 0.06, z_bot + 0.12, z_top, 1, 1)

    # Dressed limestone plinth blocks along front edge for crisp engraved joints
    n_blocks = 12
    step = (C.X_MAX - C.X_MIN) / n_blocks
    for i in range(n_blocks):
        bx0 = C.X_MIN + i * step + 0.02
        bx1 = C.X_MIN + (i + 1) * step - 0.02
        _add_box(bm, bx0, bx1, -2.34, -2.26, z_bot + 0.13, z_top - 0.01, 1, 1)

    _finalize_bm(bm, "RH_FoundationPlinth", coll, [mats["crypt_stone"], mats["limestone"], mats["cut_cap"]], bevel_width=0.012)


# ---------------------------------------------------------------------------
# 2. Back Masonry Wall (Pierced Z0 Arched Windows + Symmetrical Z1/Z2 Backing)
# ---------------------------------------------------------------------------
def _add_arch_spandrel(bm, x0: float, x1: float, y0: float, y1: float, z_sp: float, z_top: float, cx: float, rx: float, rz: float, mat_idx: int):
    segs = 10
    pts_arc = []
    for i in range(segs + 1):
        ang = math.pi * (1.0 - i / segs)
        ax = cx + rx * math.cos(ang)
        az = z_sp + rz * math.sin(ang)
        pts_arc.append((ax, az))
    # Left spandrel triangle-fan + right spandrel
    for i in range(segs):
        ax0, az0 = pts_arc[i]
        ax1, az1 = pts_arc[i + 1]
        _add_prism_xz(bm, [(ax0, az0), (ax1, az1), (ax1, z_top), (ax0, z_top)], y0, y1, mat_idx)
    if x0 < cx - rx - 1e-4:
        _add_box(bm, x0, cx - rx, y0, y1, z_sp, z_top, mat_idx)
    if cx + rx + 1e-4 < x1:
        _add_box(bm, cx + rx, x1, y0, y1, z_sp, z_top, mat_idx)


def _build_back_wall_and_windows(coll, mats) -> None:
    import bmesh

    # A. Back masonry wall (0=brick, 1=sandstone, 2=limestone)
    bm = bmesh.new()
    y0, y1 = _WALL_Y_BACK_IN, _WALL_Y_BACK_OUT

    # Subterranean backing wall across Z1 & Z2 (cleanly behind SLOT1_Y_MAX=2.20)
    _add_box(bm, C.X_MIN, C.X_MAX, y0, y1, C.Z2 - C.SLAB_THICKNESS, C.Z0 - C.SLAB_THICKNESS, 1)

    # Z0 terracotta brick back wall pierced by 4 semicircular arched windows
    # Lower wainscot wall below sill
    _add_box(bm, C.X_MIN, C.X_MAX, y0, y1, C.Z0 - _SLAB_CLEAR, _WIN_SILL_Z, 0)
    # Upper frieze band above arch crowns up to EAVES_Z
    _add_box(bm, C.X_MIN, C.X_MAX, y0, y1, _WIN_CROWN_Z, C.EAVES_Z, 0)
    # Carved limestone interior dado rail & cornice band on Z0
    _add_box(bm, _LEFT_WALL_X_IN, _RIGHT_WALL_X_IN, y0 - 0.04, y0 + 0.02, _WIN_SILL_Z - 0.08, _WIN_SILL_Z, 2)
    _add_box(bm, _LEFT_WALL_X_IN, _RIGHT_WALL_X_IN, y0 - 0.05, y0 + 0.02, C.EAVES_Z - 0.14, C.EAVES_Z, 2)

    # Brick piers between windows + arched spandrels above each window
    half_w = _WIN_W * 0.5
    arch_rz = _WIN_CROWN_Z - _WIN_SPRING_Z
    cur_x = C.X_MIN
    for wx in _WIN_XS:
        lx, rx = wx - half_w, wx + half_w
        _add_box(bm, cur_x, lx, y0, y1, _WIN_SILL_Z, _WIN_CROWN_Z, 0)
        _add_arch_spandrel(bm, lx, rx, y0, y1, _WIN_SPRING_Z, _WIN_CROWN_Z, wx, half_w, arch_rz, 0)
        # Engaged brick pilaster between windows for crisp architectural relief
        if cur_x > C.X_MIN + 0.01:
            px = 0.5 * (cur_x + lx)
            _add_box(bm, px - 0.14, px + 0.14, y0 - 0.08, y0 + 0.01, C.Z0, C.EAVES_Z - 0.14, 0)
            _add_box(bm, px - 0.18, px + 0.18, y0 - 0.11, y0 + 0.01, C.EAVES_Z - 0.24, C.EAVES_Z - 0.14, 2)
        cur_x = rx
    _add_box(bm, cur_x, C.X_MAX, y0, y1, _WIN_SILL_Z, _WIN_CROWN_Z, 0)

    # Polychrome courses: cream and blue brick bands, stopping at the window jambs, with blue lozenges on the piers
    edges = [C.X_MIN + 0.6] + [e for wx in _WIN_XS for e in (wx - half_w - 0.14, wx + half_w + 0.14)] + [C.X_MAX - 0.6]
    for x0, x1 in zip(edges[::2], edges[1::2]):
        for z, mi in ((0.90, 3), (0.99, 4), (1.42, 3), (1.51, 4), (2.02, 3), (2.11, 4)):
            _add_box(bm, x0, x1, y0 - 0.095, y0 - 0.02, z, z + 0.075, mi)
        cx = 0.5 * (x0 + x1)
        for z in (1.245, 1.80):
            _add_prism_xz(bm, [(cx - 0.12, z), (cx, z - 0.12), (cx + 0.12, z), (cx, z + 0.12)], y0 - 0.105, y0 - 0.02, 3)
    for z, mi in ((0.20, 4), (0.29, 3)):
        _add_box(bm, _LEFT_WALL_X_IN, _RIGHT_WALL_X_IN, y0 - 0.02, y0 + 0.02, z, z + 0.075, mi)

    _finalize_bm(bm, "RH_BackWall", coll, [mats["brick"], mats["sandstone"], mats["limestone"], mats["cream_brick"], mats["blue_brick"]], bevel_width=0.008)

    # B. Pierced Window Trim, Voussoirs, Wrought-Iron Mullions & Engraved Glass
    bm_w = bmesh.new()
    # 0=limestone, 1=iron, 2=glass, 3=brass
    wy_mid = 0.5 * (y0 + y1)
    for wx in _WIN_XS:
        lx, rx = wx - half_w, wx + half_w
        # Limestone sill with drip overhang
        _add_box(bm_w, lx - 0.10, rx + 0.10, y0 - 0.07, y1 + 0.08, _WIN_SILL_Z - 0.08, _WIN_SILL_Z + 0.02, 0)
        # Limestone impost blocks at arch spring
        for sx in (lx - 0.06, rx + 0.06):
            _add_box(bm_w, sx - 0.07, sx + 0.07, y0 - 0.05, y1 + 0.05, _WIN_SPRING_Z - 0.05, _WIN_SPRING_Z + 0.05, 0)
        # Voussoir arch surround + proud keystone
        v_segs = 9
        for i in range(v_segs):
            a0 = math.pi * (1.0 - i / v_segs)
            a1 = math.pi * (1.0 - (i + 1) / v_segs)
            is_key = (i == v_segs // 2)
            r_out = (half_w + (0.16 if is_key else 0.11))
            rz_out = (arch_rz + (0.16 if is_key else 0.11))
            pts = [
                (wx + half_w * math.cos(a0), _WIN_SPRING_Z + arch_rz * math.sin(a0)),
                (wx + half_w * math.cos(a1), _WIN_SPRING_Z + arch_rz * math.sin(a1)),
                (wx + r_out * math.cos(a1), _WIN_SPRING_Z + rz_out * math.sin(a1)),
                (wx + r_out * math.cos(a0), _WIN_SPRING_Z + rz_out * math.sin(a0)),
            ]
            _add_prism_xz(bm_w, pts, y0 - (0.05 if is_key else 0.03), y1 + 0.04, 0 if is_key or i % 2 else 4)

        # Wrought-iron outer jambs & mullions (3 columns x 3 rows + radial fanlight)
        _add_box(bm_w, lx, lx + 0.04, wy_mid - 0.04, wy_mid + 0.04, _WIN_SILL_Z, _WIN_SPRING_Z, 1)
        _add_box(bm_w, rx - 0.04, rx, wy_mid - 0.04, wy_mid + 0.04, _WIN_SILL_Z, _WIN_SPRING_Z, 1)
        _add_box(bm_w, lx, rx, wy_mid - 0.04, wy_mid + 0.04, _WIN_SPRING_Z - 0.03, _WIN_SPRING_Z + 0.03, 1)
        for frac in (1.0 / 3.0, 2.0 / 3.0):
            mx = lx + _WIN_W * frac
            _add_box(bm_w, mx - 0.018, mx + 0.018, wy_mid - 0.025, wy_mid + 0.025, _WIN_SILL_Z, _WIN_SPRING_Z, 1)
            mz = _WIN_SILL_Z + (_WIN_SPRING_Z - _WIN_SILL_Z) * frac
            _add_box(bm_w, lx, rx, wy_mid - 0.025, wy_mid + 0.025, mz - 0.018, mz + 0.018, 1)
        # Fanlight hub + radial iron spokes
        for ang_deg in (30, 60, 90, 120, 150):
            rad = math.radians(ang_deg)
            p_end = (wx + half_w * math.cos(rad), wy_mid, _WIN_SPRING_Z + arch_rz * math.sin(rad))
            _add_beam_between(bm_w, (wx, wy_mid, _WIN_SPRING_Z), p_end, 0.028, 0.032, 1)

        # Engraved translucent glass pane (rectangular lower + arched upper)
        _add_box(bm_w, lx + 0.03, rx - 0.03, wy_mid - 0.008, wy_mid + 0.008, _WIN_SILL_Z + 0.02, _WIN_SPRING_Z, 2)
        g_pts = [(wx + (half_w - 0.03) * math.cos(math.pi * (1.0 - i / 12)), _WIN_SPRING_Z + (arch_rz - 0.03) * math.sin(math.pi * (1.0 - i / 12))) for i in range(13)]
        _add_prism_xz(bm_w, g_pts, wy_mid - 0.008, wy_mid + 0.008, 2)

    _finalize_bm(bm_w, "RH_BackWindows", coll, [mats["limestone"], mats["iron"], mats["glass"], mats["brass"], mats["blue_brick"]])


# ---------------------------------------------------------------------------
# 3. Symmetrical Left & Right Cutaway Side Walls + Alternating Limestone Quoins
# ---------------------------------------------------------------------------
def _add_quoins_column(bm, x_outer: float, x_sign: float, y_front: float, z0: float, z1: float, mat_idx: int):
    """Alternating long-and-short Portland limestone quoins on an exterior cutaway corner."""
    step_z = 0.28
    z = z0
    idx = 0
    while z + 0.14 < z1:
        zt = min(z + step_z - 0.025, z1)
        w_x = 0.44 if (idx % 2 == 0) else 0.28
        w_y = 0.34 if (idx % 2 == 0) else 0.24
        if x_sign < 0:
            _add_box(bm, x_outer - 0.04, x_outer + w_x, y_front - 0.03, y_front + w_y, z, zt, mat_idx)
        else:
            _add_box(bm, x_outer - w_x, x_outer + 0.04, y_front - 0.03, y_front + w_y, z, zt, mat_idx)
        z += step_z
        idx += 1


def _build_side_walls_and_quoins(coll, mats) -> None:
    import bmesh

    bm = bmesh.new()
    # 0=brick, 1=sandstone, 2=limestone, 3=cut_cap

    # Left masonry wall sits behind the open elevator shaft (Y = -0.58 .. 2.60)
    # leaving the front-left elevator shaft at ELEVATOR_XY=(-5.75,-1.25) wide open!
    left_y_front = -0.58
    _add_box(bm, C.X_MIN, _LEFT_WALL_X_IN, left_y_front, _WALL_Y_BACK_OUT, C.Z0 - _SLAB_CLEAR, C.EAVES_Z, 0, front_mat_idx=3)
    _add_box(bm, C.X_MIN, _LEFT_WALL_X_IN, left_y_front, _WALL_Y_BACK_OUT, C.Z2 - C.SLAB_THICKNESS, C.Z0 - C.SLAB_THICKNESS, 1, front_mat_idx=3)

    # Right cutaway masonry wall (Y = -2.15 .. 2.60, X = 5.42 .. 6.00)
    # Verified > 1.5m clear of all sightlines from the +6 deg azimuth ortho camera!
    right_y_front = -2.15
    _add_box(bm, _RIGHT_WALL_X_IN, C.X_MAX, right_y_front, _WALL_Y_BACK_OUT, C.Z0 - _SLAB_CLEAR, C.EAVES_Z, 0, front_mat_idx=3)
    _add_box(bm, _RIGHT_WALL_X_IN, C.X_MAX, right_y_front, _WALL_Y_BACK_OUT, C.Z2 - C.SLAB_THICKNESS, C.Z0 - C.SLAB_THICKNESS, 1, front_mat_idx=3)

    # Limestone quoins on both outer edges + belt courses at every floor level
    _add_quoins_column(bm, C.X_MIN, -1.0, left_y_front, C.Z2, C.EAVES_Z - 0.14, 2)
    _add_quoins_column(bm, C.X_MAX,  1.0, right_y_front, C.Z2, C.EAVES_Z - 0.14, 2)

    # Decorative carved limestone eaves cornice wrapping left, back, right
    _add_box(bm, C.X_MIN - 0.12, C.X_MAX + 0.12, _WALL_Y_BACK_OUT - 0.05, _WALL_Y_BACK_OUT + 0.14, C.EAVES_Z - 0.14, C.EAVES_Z + 0.04, 2)
    _add_box(bm, _RIGHT_WALL_X_IN - 0.04, C.X_MAX + 0.14, right_y_front - 0.08, _WALL_Y_BACK_OUT + 0.14, C.EAVES_Z - 0.14, C.EAVES_Z + 0.04, 2)
    _add_box(bm, C.X_MIN - 0.14, _LEFT_WALL_X_IN + 0.04, left_y_front - 0.08, _WALL_Y_BACK_OUT + 0.14, C.EAVES_Z - 0.14, C.EAVES_Z + 0.04, 2)

    # Identical limestone pier-pilasters on the right cutaway face at Z0, Z1, Z2
    for z_lvl in C.FLOOR_ZS:
        _add_box(bm, _RIGHT_WALL_X_IN - 0.03, C.X_MAX + 0.08, right_y_front - 0.06, right_y_front + 0.24, z_lvl - C.SLAB_THICKNESS, z_lvl, 2)

    # Courses of cream and blue brick showing in the cut of the right wall and round its outer face
    for z_lvl in C.FLOOR_ZS:
        for i, dz in enumerate((0.62, 1.22, 1.82, 2.42)):
            _add_box(bm, _RIGHT_WALL_X_IN, C.X_MAX + 0.012, right_y_front - 0.012, _WALL_Y_BACK_OUT, z_lvl + dz, z_lvl + dz + 0.09, 4 + i % 2)

    _finalize_bm(bm, "RH_SideWalls", coll, [mats["brick"], mats["sandstone"], mats["limestone"], mats["brick_deep"], mats["cream_brick"], mats["blue_brick"]], bevel_width=0.010)


# ---------------------------------------------------------------------------
# 4. Three Identical Orthographic Cutaway Floor Slabs (Z0, Z1, Z2)
# ---------------------------------------------------------------------------
def _build_floor_slabs(coll, mats) -> None:
    import bmesh

    bm = bmesh.new()
    # 0=limestone, 1=cut_cap, 2=iron, 3=brass, 4=sandstone
    y_front = -2.22

    for slot_idx, z_lvl in enumerate(C.FLOOR_ZS):
        z_top = z_lvl - _SLAB_CLEAR
        z_bot = z_lvl - C.SLAB_THICKNESS
        z_mid = 0.5 * (z_top + z_bot)

        # Leave clean elevator notch on Z0 and Z1 so shaft runs unobstructed
        if slot_idx < 2:
            # Main slab to the right of the elevator opening
            _add_box(bm, _SHAFT_X1 + 0.04, C.X_MAX, y_front, _WALL_Y_BACK_OUT, z_bot, z_top, 4, front_mat_idx=1)
            # Rear slab strip behind the elevator shaft
            _add_box(bm, C.X_MIN, _SHAFT_X1 + 0.04, _SHAFT_Y1 + 0.04, _WALL_Y_BACK_OUT, z_bot, z_top, 4, front_mat_idx=1)
            # Narrow front safety lintel trim on elevator landing side
            _add_box(bm, _SHAFT_X1 + 0.04, _SHAFT_X1 + 0.16, _SHAFT_Y0 - 0.04, _SHAFT_Y1 + 0.04, z_top - 0.06, z_top + 0.01, 2)
        else:
            # Bottom Z2 slab is solid underneath the elevator pit
            _add_box(bm, C.X_MIN, C.X_MAX, y_front, _WALL_Y_BACK_OUT, z_bot, z_top, 4, front_mat_idx=1)

        # Identical carved Portland limestone cutaway front fascia on ALL 3 slots
        x_fascia_start = (_SHAFT_X1 + 0.04) if slot_idx < 2 else C.X_MIN
        _add_box(bm, x_fascia_start, C.X_MAX + 0.05, y_front - 0.06, y_front + 0.02, z_top - 0.09, z_top + 0.01, 0)
        _add_box(bm, x_fascia_start, C.X_MAX + 0.04, y_front - 0.05, y_front + 0.02, z_bot, z_bot + 0.08, 0)

        # Exposed cast-iron riveted structural I-beam girder along cutaway face
        _add_box(bm, x_fascia_start, C.X_MAX, y_front - 0.03, y_front + 0.02, z_bot + 0.08, z_top - 0.09, 2)

        # Periodic cast-iron joist end-plates with burnished brass tie-bolts
        for jx in (-4.8, -3.6, -2.4, -1.2, 0.0, 1.2, 2.4, 3.6, 4.8):
            if jx < x_fascia_start + 0.15:
                continue
            _add_box(bm, jx - 0.07, jx + 0.07, y_front - 0.08, y_front - 0.01, z_mid - 0.09, z_mid + 0.09, 2)
            _add_box(bm, jx - 0.025, jx + 0.025, y_front - 0.10, y_front - 0.07, z_mid - 0.025, z_mid + 0.025, 3)

    _finalize_bm(
        bm,
        "RH_FloorSlabs",
        coll,
        [mats["limestone"], mats["cut_cap"], mats["iron"], mats["brass"], mats["sandstone"]],
        bevel_width=0.008,
    )


# ---------------------------------------------------------------------------
# 5. Sawtooth North-Light Roof on Iron Trusses, cut back to show the looms
# ---------------------------------------------------------------------------
_ROOF_CUT_Y = 0.42  # the roof is broken off here; in front of it only the girder remains
MILL_GREEN = "#4E6A5E"


def _build_roof_and_trusses(coll, mats) -> None:
    import bmesh

    bm = bmesh.new()
    # 0=slate, 1=glass, 2=iron, 3=timber, 4=brick, 5=limestone, 6=lead, 7=cream brick
    z_eaves, z_peak = C.EAVES_Z, C.ROOF_PEAK_Z
    y0, y1 = _ROOF_CUT_Y, _WALL_Y_BACK_OUT + 0.08

    for tx in (-4.8, -2.4, 0.0, 2.4, 4.8):
        _add_box(bm, tx - 0.05, tx + 0.05, y0, _WALL_Y_BACK_IN + 0.04, z_eaves - 0.13, z_eaves, 3)

    for bx0, bpeak, bx1 in _SAWTOOTH_BAYS:
        _add_prism_xz(bm, [(bx0, z_eaves), (bx1, z_eaves), (bpeak, z_peak)], _WALL_Y_BACK_IN, _WALL_Y_BACK_OUT, 4)

        # Long slated slope in three overlapping lifts, so that the courses throw a line
        dx, dz = bpeak - bx0, z_peak - z_eaves
        length = math.hypot(dx, dz)
        nx, nz = -dz / length, dx / length
        lifts = 4
        for i in range(lifts):
            t0, t1 = i / lifts, (i + 1.08) / lifts if i < lifts - 1 else 1.0
            lo, hi = 0.09, 0.055
            pts = [
                (bx0 + dx * t0, z_eaves + dz * t0),
                (bx0 + dx * t1, z_eaves + dz * t1),
                (bx0 + dx * t1 + nx * hi, z_eaves + dz * t1 + nz * hi),
                (bx0 + dx * t0 + nx * lo, z_eaves + dz * t0 + nz * lo),
            ]
            _add_prism_xz(bm, pts, y0, y1, 0)
        # Lead ridge roll and gutter
        _add_cylinder_between(bm, (bpeak, y0 - 0.03, z_peak + 0.05), (bpeak, y1 + 0.03, z_peak + 0.05), 0.075, segments=8, mat_idx=6)
        _add_box(bm, bx0 - 0.10, bx0 + 0.07, y0 - 0.02, y1, z_eaves - 0.03, z_eaves + 0.10, 6)

        # Steep glazed north light with bars
        _add_prism_xz(bm, [(bpeak, z_peak), (bx1, z_eaves), (bx1 + 0.02, z_eaves + 0.02), (bpeak + 0.02, z_peak + 0.02)], y0 + 0.05, y1 - 0.05, 1)
        n = 7
        for i in range(n + 1):
            my = y0 + 0.03 + i * (y1 - y0 - 0.06) / n
            _add_beam_between(bm, (bpeak + 0.02, my, z_peak + 0.03), (bx1 + 0.02, my, z_eaves + 0.03), 0.05, 0.05, 2)
        mx, mz = 0.5 * (bpeak + bx1) + 0.03, 0.5 * (z_peak + z_eaves) + 0.03
        _add_box(bm, mx - 0.025, mx + 0.025, y0 + 0.03, y1 - 0.03, mz - 0.02, mz + 0.03, 2)

        # Iron rafters in the cut
        ry = y0 - 0.03
        _add_beam_between(bm, (bx0, ry, z_eaves), (bpeak, ry, z_peak), 0.09, 0.09, 2)
        _add_beam_between(bm, (bpeak, ry, z_peak), (bx1, ry, z_eaves), 0.09, 0.09, 2)

    _finalize_bm(
        bm,
        "RH_SawtoothRoof",
        coll,
        [mats["slate"], mats["glass"], mats["iron"], mats["timber"], mats["brick"], mats["limestone"], es.mat_lead_dome(), mats["cream_brick"]],
        bevel_width=0.006,
    )

    # Riveted girder at the cut edge, tied back to the valley beams
    k = _kit(coll, "RH_Girder")
    k.box(MILL_GREEN, 0.0, -2.21, 2.58, C.X_MAX - C.X_MIN + 0.10, 0.13, 0.12, bevel=0.01)
    k.box("brass", 0.0, -2.285, 2.632, C.X_MAX - C.X_MIN + 0.12, 0.03, 0.025)
    for i in range(24):
        k.cyl("brass", -5.75 + i * 0.5, -2.285, 2.565, 0.022, 0.022, 0.03, segs=8, axis="Y")
    for vx in (-5.95, -3.0, 0.0, 3.0, 5.95):
        k.box(MILL_GREEN, vx, -0.88, 2.60, 0.10, 2.60, 0.09)
    k.finish()


# ---------------------------------------------------------------------------
# 6. Rooftop: stack, sign, clock turret, water tank
# ---------------------------------------------------------------------------
def _build_rooftop(coll, mats) -> None:
    k = _kit(coll, "RH_Rooftop")

    # Tapering stack in banded brick with a corbelled crown, its smoke blown over the yard
    sx, sy = C.SMOKESTACK_XY
    base, top = C.EAVES_Z - 0.10, 4.62
    k.box("redbrick", sx, sy, base + 0.36, 0.90, 0.80, 0.72, bevel=0.015)
    k.box("limestone", sx, sy, base + 0.74, 1.00, 0.90, 0.09, bevel=0.02)
    r_at = lambda z: 0.35 - 0.12 * (z - base - 0.9) / (top - base - 0.9)
    zs = [base + 0.78 + i * (top - base - 1.00) / 7 for i in range(8)]
    for i, (za, zb) in enumerate(zip(zs, zs[1:])):
        k.lathe("redbrick", sx, sy, 0.0, [(r_at(za), za), (r_at(zb), zb)], segs=16)
        if i:
            k.cyl("#D9C08F" if i % 2 else "#5C6470", sx, sy, za, r_at(za) + 0.018, r_at(za) + 0.014, 0.075, segs=16)
    zc = zs[-1]
    k.lathe("#D9C08F", sx, sy, 0.0, [(r_at(zc), zc), (r_at(zc) + 0.12, zc + 0.10), (r_at(zc) + 0.12, zc + 0.16)], segs=16)
    k.lathe("redbrick", sx, sy, 0.0, [(r_at(zc) + 0.09, zc + 0.16), (r_at(zc) + 0.02, top)], segs=16)
    k.cyl("coal", sx, sy, top + 0.004, 0.17, 0.17, 0.012, segs=16)
    for i, (dx, dz, r) in enumerate(((0.02, 0.08, 0.15), (0.14, 0.22, 0.19), (0.36, 0.33, 0.23), (0.66, 0.38, 0.26), (1.02, 0.44, 0.29), (1.42, 0.42, 0.32), (1.86, 0.47, 0.31), (2.30, 0.44, 0.27), (2.70, 0.50, 0.21), (3.02, 0.47, 0.14))):
        for _ in range(3):
            j = k.rng.uniform
            k.ball("darksmoke" if i < 4 else "smoke", sx + dx + j(-0.4, 0.4) * r, sy + j(-0.3, 0.3) * r, top + dz + j(-0.30, 0.30) * r, r * j(0.72, 1.0))

    # The sign, on an iron stage above the ridges
    x0, x1, yb, zb = -3.05, 2.35, 0.36, 3.62
    cx, w = (x0 + x1) / 2, x1 - x0
    k.box("umber", cx, yb, zb, w + 0.10, 0.06, 0.66, bevel=0.01)
    k.box("#2F4A44", cx, yb - 0.035, zb, w, 0.03, 0.56)
    for dz in (-0.27, 0.27):
        k.box("brass", cx, yb - 0.055, zb + dz, w, 0.02, 0.03)
    k.text("RED HOOK TEXTILE MILLS", cx, yb - 0.06, zb - 0.01, size=0.43, mat="#F3DFA6", depth=0.02)
    for i in range(6):
        px = x0 + 0.1 + i * (w - 0.2) / 5
        k.beam("iron", (px, yb + 0.05, 2.75), (px, yb + 0.05, zb + 0.34), 0.05)
        k.beam("iron", (px, yb + 0.85, 2.95), (px, yb + 0.06, zb + 0.10), 0.04)

    # Clock and bell turret
    tx, ty = -4.15, 1.15
    k.box("redbrick", tx, ty, 3.05, 1.00, 1.00, 0.90, bevel=0.015)
    for dz, m in ((-0.18, "#D9C08F"), (0.18, "#5C6470")):
        k.box(m, tx, ty, 3.05 + dz, 1.02, 1.02, 0.07)
    k.box("limestone", tx, ty, 3.53, 1.14, 1.14, 0.09, bevel=0.02)
    k.box("#D9C08F", tx, ty, 3.86, 0.86, 0.86, 0.60, bevel=0.012)
    for ax, fx, fy in (("Y", tx, ty - 0.44), ("X", tx + 0.44, ty)):
        k.cyl("brass", fx, fy, 3.86, 0.275, 0.275, 0.05, segs=24, axis=ax)
        k.cyl("paper", fx + (0.03 if ax == "X" else 0), fy - (0.03 if ax == "Y" else 0), 3.86, 0.232, 0.232, 0.03, segs=24, axis=ax)
    fy = ty - 0.49
    for h in range(12):
        a = math.radians(h * 30)
        k.box("coal", tx + math.sin(a) * 0.185, fy, 3.86 + math.cos(a) * 0.185, 0.022, 0.012, 0.045 if h % 3 else 0.07, rot=(0, a, 0))
    k.beam("coal", (tx, fy - 0.01, 3.86), (tx - 0.09, fy - 0.01, 3.94), 0.030, 0.014)
    k.beam("coal", (tx, fy - 0.01, 3.86), (tx + 0.02, fy - 0.01, 4.04), 0.022, 0.014)
    k.box("limestone", tx, ty, 4.19, 0.98, 0.98, 0.07, bevel=0.015)
    for ox in (-0.33, 0.33):
        for oy in (-0.33, 0.33):
            k.box(MILL_GREEN, tx + ox, ty + oy, 4.42, 0.09, 0.09, 0.42)
    k.box(MILL_GREEN, tx, ty, 4.62, 0.82, 0.82, 0.07, bevel=0.01)
    k.lathe("brass", tx, ty, 4.26, [(0.20, 0.0), (0.17, 0.06), (0.12, 0.18), (0.06, 0.26), (0.02, 0.28)], segs=16)
    k.lathe("copperroof", tx, ty, 4.655, [(0.62, 0.0), (0.40, 0.14), (0.16, 0.36), (0.03, 0.62)], segs=4)
    k.beam("iron", (tx, ty, 5.22), (tx, ty, 5.30), 0.025)
    k.beam("brass", (tx - 0.20, ty, 5.29), (tx + 0.22, ty, 5.29), 0.030)
    
    # Panelled cast-iron water tank on a trestle, for the sprinklers and the lift
    wx, wy, wz = 3.15, 1.25, 3.42
    for ox in (-0.50, 0.50):
        for oy in (-0.36, 0.36):
            k.beam("iron", (wx + ox, wy + oy, 2.70), (wx + ox * 0.9, wy + oy, wz), 0.07)
    k.beam("iron", (wx - 0.5, wy - 0.38, 2.85), (wx + 0.46, wy - 0.38, wz), 0.035)
    k.beam("iron", (wx + 0.5, wy - 0.38, 2.85), (wx - 0.46, wy - 0.38, wz), 0.035)
    k.box("slateblue", wx, wy, wz + 0.32, 1.30, 0.94, 0.58, bevel=0.012)
    for i in range(5):
        k.box("iron", wx - 0.62 + i * 0.31, wy - 0.48, wz + 0.32, 0.045, 0.03, 0.58)
    for dz in (0.03, 0.32, 0.61):
        k.box("iron", wx, wy, wz + dz, 1.36, 1.00, 0.045)
    k.box("water", wx, wy, wz + 0.62, 1.20, 0.84, 0.03)
    k.tube("iron", [(wx + 0.40, wy - 0.42, wz), (wx + 0.40, wy - 0.42, 2.75)], 0.045)
    k.ladder((wx - 0.80, wy - 0.30, 2.80), (wx - 0.70, wy - 0.30, wz + 0.85), w=0.22, rungs=7, mat="iron")
    k.finish()


# ---------------------------------------------------------------------------
# 6b. The mill yard on the right, over a section of the ground
# ---------------------------------------------------------------------------
def _build_mill_yard(coll, mats) -> None:
    k = _kit(coll, "RH_Yard", seed=1866)
    k.street_and_earth(side=1, x0=6.06, width=3.05, traffic=False)
    z = 0.075

    # Hoist beam under a little slated hood, with a bale swinging from it
    hx, hy = 6.86, -1.30
    k.beam("timber", (5.9, hy, 2.42), (hx + 0.16, hy, 2.42), 0.13)
    k.beam("timber", (6.02, hy, 1.90), (hx - 0.30, hy, 2.38), 0.08)
    for s in (-1, 1):
        k.box("slate", 6.40, hy + s * 0.20, 2.66, 0.90, 0.46, 0.05, rot=(s * -0.55, 0, 0))
    k.wheel("brass", hx, hy, 2.28, 0.13, t=0.06, spokes=5)
    k.tube("rope", [(hx, hy, 2.20), (hx, hy, 1.98)], 0.022)
    for ox in (-0.26, 0.26):
        k.tube("rope", [(hx, hy, 1.98), (hx + ox, hy, 1.74)], 0.018)
    k.bale(hx, hy, 1.32, w=0.70, d=0.52, h=0.44)
    # Loading door behind it
    k.box("timber", 6.02, hy + 0.05, 0.75, 0.05, 0.95, 1.50)
    for dz in (0.25, 0.75, 1.25):
        k.box("iron", 6.05, hy + 0.05, dz, 0.03, 0.95, 0.06)
    # Gate at the back of the yard
    for px in (7.15, 9.00):
        k.box("redbrick", px, 2.30, 1.0, 0.24, 0.22, 2.0, bevel=0.01)
        k.box("limestone", px, 2.30, 2.05, 0.34, 0.30, 0.12, bevel=0.02)
    k.sign("COTTON IN", 8.08, 2.24, 1.78, 1.62, h=0.36, board="#2F4A44", ink="#F3DFA6")

    # The bale cart, just in from the docks
    k.cart(7.35, 1.05, 0.0, face=0.0, s=0.76, load="bales", body="#7A3E31")
    k.worker(6.62, 0.55, z, face=60, pose="reach", coat="moss", hat="cap")
    # Under the hoist: stacked bales, the overlooker with his tally, a porter with his barrow
    k.bale(6.45, -1.72, z, w=0.62, d=0.46, h=0.40)
    k.bale(7.12, -1.74, z - 0.075, w=0.62, d=0.46, h=0.40)
    k.bale(6.78, -1.70, z + 0.36, w=0.62, d=0.46, h=0.38, mat="linen")
    k.worker(7.58, -0.60, 0.0, face=205, pose="work", coat="charcoal", hat="topper", holds="paper")
    k.handcart(8.78, -1.55, 0.0, face=0, s=0.86, load="bales")
    k.finish()


# ---------------------------------------------------------------------------
# 7. Open Wrought-Iron Freight Elevator Shaft & Pulley Wheelhouse
# ---------------------------------------------------------------------------
def _build_elevator_shaft(coll, mats) -> None:
    import bmesh

    bm = bmesh.new()
    # 0=iron, 1=brass, 2=slate, 3=timber
    ex, ey = C.ELEVATOR_XY
    x0, x1 = _SHAFT_X0, _SHAFT_X1
    y0, y1 = _SHAFT_Y0, _SHAFT_Y1
    z_bot = C.ELEVATOR_Z_MIN
    z_top = C.ELEVATOR_Z_MAX

    # 4 corner cast-iron lattice columns running Z2 .. ELEVATOR_Z_MAX
    post_r = 0.048
    for px, py in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        _add_box(bm, px - post_r, px + post_r, py - post_r, py + post_r, z_bot, z_top, 0)

    # Floor landing collars & crisp X-bracing on left (-X) and back (+Y) faces
    # (front -Y and right +X remain wide open so the lift cage reads clearly!)
    for z_lvl in C.FLOOR_ZS:
        # Horizontal iron tie-frame around shaft at each floor landing
        _add_box(bm, x0 - 0.05, x1 + 0.05, y0 - 0.04, y0 + 0.04, z_lvl - 0.05, z_lvl + 0.02, 0)
        _add_box(bm, x0 - 0.05, x1 + 0.05, y1 - 0.04, y1 + 0.04, z_lvl - 0.05, z_lvl + 0.02, 0)
        _add_box(bm, x0 - 0.04, x0 + 0.04, y0, y1, z_lvl - 0.05, z_lvl + 0.02, 0)
        _add_box(bm, x1 - 0.04, x1 + 0.04, y0, y1, z_lvl - 0.05, z_lvl + 0.02, 0)
        # Brass landing threshold plate on factory-side (+X)
        _add_box(bm, x1 - 0.03, x1 + 0.14, y0 + 0.06, y1 - 0.06, z_lvl - 0.015, z_lvl + 0.02, 1)

    # Diagonal iron X-braces on outer left (-X) & back (+Y) shaft bays
    bay_zs = [C.Z2, C.Z2 + 1.7, C.Z1, C.Z1 + 1.7, C.Z0, C.Z0 + 1.5, z_top]
    for i in range(len(bay_zs) - 1):
        za, zb = bay_zs[i], bay_zs[i + 1]
        # Left face X-brace
        _add_beam_between(bm, (x0, y0, za), (x0, y1, zb), 0.026, 0.026, 0)
        _add_beam_between(bm, (x0, y1, za), (x0, y0, zb), 0.026, 0.026, 0)
        # Back face X-brace
        _add_beam_between(bm, (x0, y1, za), (x1, y1, zb), 0.026, 0.026, 0)
        _add_beam_between(bm, (x1, y1, za), (x0, y1, zb), 0.026, 0.026, 0)
        # Mid-height rail on left & back
        _add_box(bm, x0 - 0.03, x0 + 0.03, y0, y1, zb - 0.025, zb + 0.025, 0)
        _add_box(bm, x0, x1, y1 - 0.03, y1 + 0.03, zb - 0.025, zb + 0.025, 0)

    # Twin steel guide rails & hoist cable running full shaft height
    _add_cylinder_between(bm, (ex, y1 - 0.06, z_bot), (ex, y1 - 0.06, z_top), 0.018, 0.018, segments=8, mat_idx=0)
    _add_cylinder_between(bm, (ex, ey, C.Z0 + C.ELEVATOR_CAGE_HEIGHT + 0.12), (ex, ey, z_top + 0.25), 0.014, 0.014, segments=8, mat_idx=0)

    # Rooftop Wheelhouse Frame & Burnished Brass Spoked Hoist Pulley (Z = 2.95..3.58)
    _add_box(bm, x0 - 0.08, x1 + 0.08, y0 - 0.08, y1 + 0.08, z_top - 0.04, z_top + 0.06, 0)
    # A-frame iron trestle supporting the pulley axle
    axle_z = z_top + 0.34
    for ay in (y0 + 0.12, y1 - 0.12):
        _add_beam_between(bm, (x0 + 0.04, ay, z_top + 0.04), (ex, ay, axle_z + 0.04), 0.055, 0.055, 0)
        _add_beam_between(bm, (x1 - 0.04, ay, z_top + 0.04), (ex, ay, axle_z + 0.04), 0.055, 0.055, 0)
    # Axle shaft
    _add_cylinder_between(bm, (ex, y0 + 0.06, axle_z), (ex, y1 - 0.06, axle_z), 0.038, 0.038, segments=10, mat_idx=0)
    # Burnished brass spoked pulley sheave
    _add_torus(bm, (ex, ey, axle_z), "Y", 0.34, 0.045, major_seg=24, minor_seg=8, mat_idx=1)
    _add_cylinder_between(bm, (ex, ey - 0.055, axle_z), (ex, ey + 0.055, axle_z), 0.09, 0.09, segments=12, mat_idx=1)
    for sp in range(6):
        ang = math.pi * sp / 3.0
        _add_beam_between(
            bm,
            (ex, ey, axle_z),
            (ex + 0.32 * math.cos(ang), ey, axle_z + 0.32 * math.sin(ang)),
            0.032,
            0.032,
            1,
        )
    # Small pitched slate weather hood above pulley
    hood_z = z_top + 0.56
    _add_prism_xz(bm, [(x0 - 0.14, hood_z), (ex, hood_z + 0.26), (x1 + 0.14, hood_z), (x1 + 0.06, hood_z - 0.06), (ex, hood_z + 0.18), (x0 - 0.06, hood_z - 0.06)], y0 - 0.12, y1 + 0.12, 2)

    _finalize_bm(bm, "RH_ElevatorShaft", coll, [mats["iron"], mats["brass"], mats["slate"], mats["timber"]])


# ---------------------------------------------------------------------------
# 8. Brass Birdcage Lift (`RH_LiftCage`, resting on Z0)
# ---------------------------------------------------------------------------
def _build_lift_cage(coll_lift, mats) -> None:
    k = _kit(coll_lift, "RH_LiftCage")
    ex, ey = C.ELEVATOR_XY
    hx, hy = _SHAFT_HX - 0.09, _SHAFT_HY - 0.09  # 0.435 m
    z0, z_top = C.Z0 + 0.01, C.Z0 + 0.01 + C.ELEVATOR_CAGE_HEIGHT
    z_eave = z_top - 0.36

    # Deck, with a chequered oak floor
    k.box("iron", ex, ey, z0 + 0.03, 2 * hx + 0.04, 2 * hy + 0.04, 0.07)
    k.box("brass", ex, ey, z0 + 0.085, 2 * hx + 0.05, 2 * hy + 0.05, 0.045, bevel=0.008)
    k.box("oak", ex, ey, z0 + 0.11, 2 * hx - 0.04, 2 * hy - 0.04, 0.02)

    # Turned corner posts and cornice
    for px in (-1, 1):
        for py in (-1, 1):
            x, y = ex + px * (hx - 0.03), ey + py * (hy - 0.03)
            k.lathe("brass", x, y, z0 + 0.10, [(0.050, 0), (0.030, 0.08), (0.030, 0.86), (0.046, 0.90), (0.030, 0.94), (0.030, z_eave - z0 - 0.20), (0.055, z_eave - z0 - 0.10)], segs=8)
            k.ball("brass", x, y, z_eave + 0.10, 0.045, detail=1)
    for dz, h in ((0.0, 0.07), (0.05, 0.035)):
        k.box("brass", ex, ey, z_eave + dz, 2 * hx + 0.06 - dz, 2 * hy + 0.06 - dz, h, bevel=0.008)

    # Quilted crimson dado and rail on the back and left; bars with rings above them
    z_rail = z0 + 0.84
    k.box("crimson", ex, ey + hy - 0.02, (z0 + 0.12 + z_rail) / 2, 2 * hx - 0.06, 0.03, z_rail - z0 - 0.12)
    k.box("crimson", ex - hx + 0.02, ey, (z0 + 0.12 + z_rail) / 2, 0.03, 2 * hy - 0.06, z_rail - z0 - 0.12)
    k.box("brass", ex, ey + hy - 0.03, z_rail, 2 * hx, 0.05, 0.045)
    k.box("brass", ex - hx + 0.03, ey, z_rail, 0.05, 2 * hy, 0.045)
    for i in range(1, 5):
        f = i / 5.0
        k.beam("brass", (ex - hx + 2 * hx * f, ey + hy - 0.02, z_rail), (ex - hx + 2 * hx * f, ey + hy - 0.02, z_eave), 0.020)
        k.beam("brass", (ex - hx + 0.02, ey - hy + 2 * hy * f, z_rail), (ex - hx + 0.02, ey - hy + 2 * hy * f, z_eave), 0.020)
    k.box("brass", ex, ey + hy - 0.02, z_eave - 0.26, 2 * hx, 0.03, 0.03)

    # Folding lattice gate, drawn back to the left
    for i in range(4):
        gx = ex - hx + 0.07 + i * 0.075
        k.beam("brass", (gx, ey - hy + 0.01, z0 + 0.13), (gx, ey - hy + 0.01, z_eave - 0.04), 0.016)
    for j in range(5):
        za = z0 + 0.20 + j * 0.34
        k.beam("brass", (ex - hx + 0.07, ey - hy, za), (ex - hx + 0.295, ey - hy, za + 0.30), 0.014)
        k.beam("brass", (ex - hx + 0.295, ey - hy, za), (ex - hx + 0.07, ey - hy, za + 0.30), 0.014)

    # Birdcage dome with a finial and the shackle for the rope
    n = 5
    for px, py in ((-1, -1), (1, -1), (1, 1), (-1, 1), (0, -1), (0, 1), (-1, 0), (1, 0)):
        pts = []
        for i in range(n + 1):
            a = 0.5 * math.pi * i / n
            q = math.cos(a)
            pts.append((ex + px * (hx - 0.03) * q, ey + py * (hy - 0.03) * q, z_eave + 0.07 + 0.30 * math.sin(a)))
        k.tube("brass", pts, 0.018, segs=6, joints=False)
    k.lathe("brass", ex, ey, z_top - 0.02, [(0.10, 0.0), (0.05, 0.05), (0.06, 0.08), (0.02, 0.14)], segs=10)
    bm = k.bm("iron")
    _add_torus(bm, (ex, ey, z_top + 0.15), "Y", 0.065, 0.018, major_seg=14, minor_seg=6, mat_idx=0)

    # Lantern, and the attendant in his livery with a hand on the brake
    lz = C.Z0 + 1.80
    k.tube("brass", [(ex + 0.12, ey - 0.10, lz + 0.18), (ex + 0.12, ey - 0.10, z_eave + 0.24)], 0.012)
    k.lathe("brass", ex + 0.12, ey - 0.10, lz + 0.10, [(0.125, 0.0), (0.05, 0.08), (0.02, 0.12)], segs=8)
    k.lathe("glow", ex + 0.12, ey - 0.10, lz - 0.08, [(0.075, 0.0), (0.105, 0.17)], segs=8)
    k.cyl("brass", ex + 0.12, ey - 0.10, lz - 0.10, 0.045, 0.085, 0.05, segs=8)
    k.worker(ex + 0.02, ey + 0.08, z0 + 0.12, face=285, pose="stand", coat="madder", legs="charcoal", hat="cap", s=0.98)
    k.beam("brass", (ex + 0.26, ey + 0.05, z0 + 0.12), (ex + 0.26, ey + 0.05, z0 + 0.86), 0.035)
    k.beam("iron", (ex + 0.26, ey + 0.05, z0 + 0.84), (ex + 0.16, ey - 0.08, z0 + 0.98), 0.030)
    k.finish()


# ---------------------------------------------------------------------------
# Public Entrypoint
# ---------------------------------------------------------------------------
def build_shell() -> Dict[str, object]:
    """Build engraved `RH_Shell` and `RH_LiftCage` collections in Blender."""
    coll_shell = C.get_or_create_collection(C.COLL_SHELL, clear=True)
    coll_lift = C.get_or_create_collection(C.COLL_LIFT, clear=True)
    mats = _get_materials()

    _build_foundation(coll_shell, mats)
    _build_back_wall_and_windows(coll_shell, mats)
    _build_side_walls_and_quoins(coll_shell, mats)
    _build_floor_slabs(coll_shell, mats)
    _build_roof_and_trusses(coll_shell, mats)
    _build_rooftop(coll_shell, mats)
    _build_mill_yard(coll_shell, mats)
    _build_elevator_shaft(coll_shell, mats)
    _build_lift_cage(coll_lift, mats)

    return {"shell": coll_shell, "lift": coll_lift}


if __name__ == "__main__":
    build_shell()
