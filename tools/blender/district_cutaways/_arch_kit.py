"""Reusable bmesh architectural section primitives for Victorian copperplate cutaways.

Strictly Blender 5.3.1 compatible:
  - Uses `engraving_style` copperplate materials only
  - Crisp beveled moldings, quoins, arches, gears, trusses, and station pedestals
    so Blender Freestyle catches clean sepia copperplate ink linework
  - Never uses `use_auto_smooth`, `Musgrave`, or `read_factory_settings()`
"""

from __future__ import annotations

import math
from typing import Optional, Sequence, Tuple

import bpy
import bmesh
from mathutils import Matrix, Vector

import coords
import engraving_style as es


def new_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    coll,
    mat,
    smooth: bool = False,
):
    """Finalize a BMesh into a Blender mesh object linked exclusively to `coll`."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = smooth
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        obj.data.materials.append(mat)
    coords.link_only(obj, coll)
    return obj


def add_box(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    cz: float,
    sx: float,
    sy: float,
    sz: float,
    bevel: float = 0.0,
    rot_euler: Optional[Tuple[float, float, float]] = None,
) -> None:
    """Append an axis-aligned (or rotated) prism, optionally beveled for crisp ink."""
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    for v in tmp.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    if bevel > 0.0:
        lim = min(sx, sy, sz) * 0.25
        b = min(bevel, lim)
        if b > 1e-4:
            bmesh.ops.bevel(
                tmp,
                geom=list(tmp.edges),
                offset=b,
                offset_type="OFFSET",
                segments=1,
                profile=0.5,
                affect="EDGES",
            )
    if rot_euler is not None:
        rmat = (
            Matrix.Rotation(rot_euler[2], 4, "Z")
            @ Matrix.Rotation(rot_euler[1], 4, "Y")
            @ Matrix.Rotation(rot_euler[0], 4, "X")
        )
        bmesh.ops.transform(tmp, matrix=rmat, verts=tmp.verts)
    tmat = Matrix.Translation((cx, cy, cz))
    bmesh.ops.transform(tmp, matrix=tmat, verts=tmp.verts)
    _merge_bm(bm, tmp)


def add_cylinder(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    cz: float,
    r_bot: float,
    r_top: float,
    height: float,
    segs: int = 20,
    axis: str = "Z",
    rot_euler: Optional[Tuple[float, float, float]] = None,
) -> None:
    """Append a capped cylinder/frustum centered at (cx, cy, cz) along axis X, Y, or Z."""
    tmp = bmesh.new()
    bmesh.ops.create_cone(
        tmp,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=r_bot,
        radius2=r_top,
        depth=height,
    )
    if axis == "X":
        bmesh.ops.transform(tmp, matrix=Matrix.Rotation(math.pi / 2.0, 4, "Y"), verts=tmp.verts)
    elif axis == "Y":
        bmesh.ops.transform(tmp, matrix=Matrix.Rotation(math.pi / 2.0, 4, "X"), verts=tmp.verts)
    if rot_euler is not None:
        rmat = (
            Matrix.Rotation(rot_euler[2], 4, "Z")
            @ Matrix.Rotation(rot_euler[1], 4, "Y")
            @ Matrix.Rotation(rot_euler[0], 4, "X")
        )
        bmesh.ops.transform(tmp, matrix=rmat, verts=tmp.verts)
    bmesh.ops.transform(tmp, matrix=Matrix.Translation((cx, cy, cz)), verts=tmp.verts)
    _merge_bm(bm, tmp)


def add_beam(
    bm: bmesh.types.BMesh,
    p0: Tuple[float, float, float],
    p1: Tuple[float, float, float],
    width: float,
    depth: Optional[float] = None,
) -> None:
    """Append a rectangular strut connecting 3D points p0 -> p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-4:
        return
    d = depth if depth is not None else width
    mid = (v0 + v1) * 0.5
    quat = dv.normalized().to_track_quat("Z", "Y")
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    for v in tmp.verts:
        v.co.x *= width
        v.co.y *= d
        v.co.z *= length
    bmesh.ops.transform(tmp, matrix=Matrix.Translation(mid) @ quat.to_matrix().to_4x4(), verts=tmp.verts)
    _merge_bm(bm, tmp)


def add_arch_ring(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    cz: float,
    radius_x: float,
    radius_z: float,
    thickness: float,
    depth_y: float,
    segs: int = 16,
    pointed: bool = False,
) -> None:
    """Append a semicircular, elliptical, or Gothic pointed arch ring in the X-Z plane."""
    pts_in: list[Tuple[float, float]] = []
    pts_out: list[Tuple[float, float]] = []
    for i in range(segs + 1):
        t = i / segs
        if not pointed:
            ang = math.pi * (1.0 - t)
            x0 = math.cos(ang) * radius_x
            z0 = math.sin(ang) * radius_z
            nx = math.cos(ang)
            nz = math.sin(ang)
            pts_in.append((cx + x0, cz + z0))
            pts_out.append((cx + x0 + nx * thickness, cz + z0 + nz * thickness))
        else:
            # Two-center Gothic lancet arch
            if t <= 0.5:
                u = t * 2.0
                ang = math.pi * (1.0 - 0.34 * u)
                ox = radius_x * 0.45
                rx = radius_x * 1.45
                x0 = ox + math.cos(ang) * rx
                z0 = math.sin(ang) * (radius_z * 1.18)
                nx, nz = math.cos(ang), math.sin(ang)
            else:
                u = (t - 0.5) * 2.0
                ang = math.pi * (0.34 * (1.0 - u))
                ox = -radius_x * 0.45
                rx = radius_x * 1.45
                x0 = ox + math.cos(ang) * rx
                z0 = math.sin(ang) * (radius_z * 1.18)
                nx, nz = math.cos(ang), math.sin(ang)
            pts_in.append((cx + x0, cz + z0))
            pts_out.append((cx + x0 + nx * thickness, cz + z0 + nz * thickness))

    hy = depth_y * 0.5
    for i in range(segs):
        x0i, z0i = pts_in[i]
        x1i, z1i = pts_in[i + 1]
        x0o, z0o = pts_out[i]
        x1o, z1o = pts_out[i + 1]
        verts = [
            bm.verts.new((x0i, cy - hy, z0i)),
            bm.verts.new((x1i, cy - hy, z1i)),
            bm.verts.new((x1o, cy - hy, z1o)),
            bm.verts.new((x0o, cy - hy, z0o)),
            bm.verts.new((x0i, cy + hy, z0i)),
            bm.verts.new((x1i, cy + hy, z1i)),
            bm.verts.new((x1o, cy + hy, z1o)),
            bm.verts.new((x0o, cy + hy, z0o)),
        ]
        faces = [
            (0, 1, 2, 3),
            (7, 6, 5, 4),
            (0, 4, 5, 1),
            (3, 2, 6, 7),
        ]
        if i == 0:
            faces.append((0, 3, 7, 4))
        if i == segs - 1:
            faces.append((1, 5, 6, 2))
        for fidx in faces:
            try:
                bm.faces.new([verts[k] for k in fidx])
            except ValueError:
                pass


def add_pilaster(
    bm: bmesh.types.BMesh,
    x: float,
    y: float,
    z_bot: float,
    z_top: float,
    w: float = 0.30,
    d: float = 0.22,
) -> None:
    """Classical/Victorian pilaster with molded plinth base, shaft, and stepped capital."""
    h = z_top - z_bot
    if h < 0.4:
        return
    base_h = min(0.24, h * 0.12)
    cap_h = min(0.22, h * 0.11)
    add_box(bm, x, y, z_bot + base_h * 0.5, w * 1.24, d * 1.22, base_h, bevel=0.015)
    add_box(bm, x, y, z_bot + base_h + (h - base_h - cap_h) * 0.5, w, d, h - base_h - cap_h, bevel=0.012)
    add_box(bm, x, y, z_top - cap_h * 0.72, w * 1.16, d * 1.14, cap_h * 0.55, bevel=0.012)
    add_box(bm, x, y, z_top - cap_h * 0.22, w * 1.32, d * 1.28, cap_h * 0.45, bevel=0.014)


def add_quoin_column(
    bm: bmesh.types.BMesh,
    x: float,
    y: float,
    z_bot: float,
    z_top: float,
    w: float = 0.46,
    d: float = 0.36,
    step: float = 0.42,
) -> None:
    """Alternating dressed limestone corner quoins for crisp Victorian masonry edges."""
    z = z_bot
    idx = 0
    while z + 0.18 < z_top:
        qh = min(step * 0.86, z_top - z)
        qw = w * (1.14 if idx % 2 == 0 else 0.88)
        add_box(bm, x, y, z + qh * 0.5, qw, d, qh, bevel=0.02)
        z += step
        idx += 1


def add_gear(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    cz: float,
    radius: float,
    thickness: float,
    teeth: int = 18,
    spokes: int = 6,
    axis: str = "Y",
    phase: float = 0.0,
) -> None:
    """Build an authentic Victorian spoked clockwork gear with rim, hub, and square teeth."""
    rim_w = max(0.06, radius * 0.16)
    hub_r = max(0.09, radius * 0.22)
    tooth_h = max(0.05, radius * 0.13)
    tooth_w = max(0.04, (2.0 * math.pi * radius / max(6, teeth)) * 0.46)

    # Outer rim built from segmented arc blocks (leaves crisp open interior between spokes)
    r_mid = radius - rim_w * 0.5
    segs = max(18, teeth)
    seg_len = 2.0 * math.pi * r_mid / segs * 1.06
    for i in range(segs):
        ang = phase + (2.0 * math.pi * i) / segs
        ca, sa = math.cos(ang), math.sin(ang)
        if axis == "Y":
            add_box(
                bm,
                cx + ca * r_mid,
                cy,
                cz + sa * r_mid,
                rim_w,
                thickness,
                seg_len,
                rot_euler=(0.0, -ang, 0.0),
            )
        elif axis == "X":
            add_box(
                bm,
                cx,
                cy + ca * r_mid,
                cz + sa * r_mid,
                thickness,
                rim_w,
                seg_len,
                rot_euler=(ang, 0.0, 0.0),
            )
        else:
            add_box(
                bm,
                cx + ca * r_mid,
                cy + sa * r_mid,
                cz,
                rim_w,
                seg_len,
                thickness,
                rot_euler=(0.0, 0.0, ang),
            )

    # Gear teeth around circumference
    r_tooth = radius + tooth_h * 0.42
    for i in range(teeth):
        ang = phase + (2.0 * math.pi * i) / teeth
        ca, sa = math.cos(ang), math.sin(ang)
        if axis == "Y":
            add_box(
                bm,
                cx + ca * r_tooth,
                cy,
                cz + sa * r_tooth,
                tooth_h,
                thickness * 0.90,
                tooth_w,
                rot_euler=(0.0, -ang, 0.0),
            )
        elif axis == "X":
            add_box(
                bm,
                cx,
                cy + ca * r_tooth,
                cz + sa * r_tooth,
                thickness * 0.90,
                tooth_h,
                tooth_w,
                rot_euler=(ang, 0.0, 0.0),
            )
        else:
            add_box(
                bm,
                cx + ca * r_tooth,
                cy + sa * r_tooth,
                cz,
                tooth_h,
                tooth_w,
                thickness * 0.90,
                rot_euler=(0.0, 0.0, ang),
            )

    # Central hub + axle boss
    add_cylinder(bm, cx, cy, cz, hub_r, hub_r, thickness * 1.45, segs=16, axis=axis)

    # Radial spokes
    spoke_len = max(0.05, radius - rim_w * 0.7 - hub_r * 0.6)
    spoke_w = max(0.045, radius * 0.09)
    for i in range(spokes):
        ang = phase + (2.0 * math.pi * i) / spokes
        ca, sa = math.cos(ang), math.sin(ang)
        rm = hub_r * 0.6 + spoke_len * 0.5
        if axis == "Y":
            add_box(
                bm,
                cx + ca * rm,
                cy,
                cz + sa * rm,
                spoke_len,
                thickness * 0.68,
                spoke_w,
                rot_euler=(0.0, -ang, 0.0),
            )
        elif axis == "X":
            add_box(
                bm,
                cx,
                cy + ca * rm,
                cz + sa * rm,
                thickness * 0.68,
                spoke_len,
                spoke_w,
                rot_euler=(ang, 0.0, 0.0),
            )
        else:
            add_box(
                bm,
                cx + ca * rm,
                cy + sa * rm,
                cz,
                spoke_len,
                spoke_w,
                thickness * 0.68,
                rot_euler=(0.0, 0.0, ang),
            )


def add_station_pedestal(
    bm_base: bmesh.types.BMesh,
    bm_trim: bmesh.types.BMesh,
    x: float,
    y: float,
    z: float,
    radius: float = 0.44,
    height: float = 0.18,
    octagonal: bool = True,
) -> None:
    """Crisp stepped architectural dais at one of the 8 room coordinates."""
    segs = 8 if octagonal else 4
    add_cylinder(bm_base, x, y, z + height * 0.32, radius * 1.12, radius * 1.04, height * 0.64, segs=segs)
    add_cylinder(bm_trim, x, y, z + height * 0.80, radius * 0.96, radius * 0.90, height * 0.40, segs=segs)


def add_hanging_lantern(
    bm_iron: bmesh.types.BMesh,
    bm_glow: bmesh.types.BMesh,
    x: float,
    y: float,
    z_ceil: float,
    drop: float = 0.42,
) -> None:
    """Suspended Victorian wrought-iron & subtle warm glass pendant lantern."""
    z_body = z_ceil - drop
    add_cylinder(bm_iron, x, y, z_ceil - drop * 0.5, 0.018, 0.018, drop, segs=8)
    add_cylinder(bm_iron, x, y, z_body + 0.11, 0.13, 0.05, 0.09, segs=8)
    add_cylinder(bm_iron, x, y, z_body - 0.12, 0.05, 0.11, 0.06, segs=8)
    add_cylinder(bm_glow, x, y, z_body, 0.085, 0.095, 0.17, segs=8)


def add_elevator_shaft(coll, prefix: str, z_top: float = 2.95) -> None:
    """Open wrought-iron Victorian freight elevator shaft on the left (ELEVATOR_XY)."""
    ex, ey = coords.ELEVATOR_XY
    ew, ed = coords.ELEVATOR_SIZE
    hw, hd = ew * 0.5, ed * 0.5
    z_bot = coords.Z2

    bm_iron = bmesh.new()
    bm_brass = bmesh.new()

    # 4 corner wrought-iron lattice posts
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            add_box(
                bm_iron,
                ex + sx * hw,
                ey + sy * hd,
                (z_bot + z_top) * 0.5,
                0.08,
                0.08,
                z_top - z_bot,
                bevel=0.01,
            )

    # Horizontal tie collars & diagonal X-braces on left & back shaft faces
    z = z_bot
    while z < z_top - 0.35:
        zn = min(z + 1.13, z_top)
        for sy in (-1.0, 1.0):
            add_box(bm_iron, ex, ey + sy * hd, zn, ew + 0.06, 0.06, 0.06)
        for sx in (-1.0, 1.0):
            add_box(bm_iron, ex + sx * hw, ey, zn, 0.06, ed + 0.06, 0.06)
        # Left outer X-brace
        add_beam(bm_iron, (ex - hw, ey - hd, z), (ex - hw, ey + hd, zn), 0.032)
        add_beam(bm_iron, (ex - hw, ey + hd, z), (ex - hw, ey - hd, zn), 0.032)
        # Back X-brace
        add_beam(bm_iron, (ex - hw, ey + hd, z), (ex + hw, ey + hd, zn), 0.032)
        add_beam(bm_iron, (ex + hw, ey + hd, z), (ex - hw, ey + hd, zn), 0.032)
        z = zn

    # Wheelhouse crown & brass hoist sheave at top of shaft
    add_box(bm_iron, ex, ey, z_top + 0.08, ew + 0.24, ed + 0.24, 0.14, bevel=0.015)
    add_beam(bm_iron, (ex - hw, ey, z_top + 0.10), (ex, ey, z_top + 0.72), 0.065)
    add_beam(bm_iron, (ex + hw, ey, z_top + 0.10), (ex, ey, z_top + 0.72), 0.065)
    add_gear(bm_brass, ex, ey, z_top + 0.48, radius=0.34, thickness=0.08, teeth=14, spokes=5, axis="Y")
    # Twin vertical hoist cables
    add_cylinder(bm_brass, ex - 0.12, ey, (z_bot + z_top + 0.45) * 0.5, 0.016, 0.016, z_top - z_bot + 0.45, segs=8)
    add_cylinder(bm_brass, ex + 0.12, ey, (z_bot + z_top + 0.45) * 0.5, 0.016, 0.016, z_top - z_bot + 0.45, segs=8)

    # No cage here: the app draws the moving `cutaway_lift` plate over the shaft.
    new_mesh_obj(f"{prefix}_ElevatorShaft", bm_iron, coll, es.mat_wrought_iron())
    new_mesh_obj(f"{prefix}_ElevatorCage", bm_brass, coll, es.mat_burnished_brass())


def add_section_shell(
    coll,
    prefix: str,
    wall_mat,
    trim_mat,
    slab_mat,
    crypt_mat,
    back_mat=None,
    z_top: float = 2.80,
    foundation_z: float = -7.20,
    with_quoins: bool = True,
) -> None:
    """Build the canonical 3-bay architectural cutaway masonry shell + slabs + elevator shaft.

    Bounds strictly follow `coords.py`:
      - Exterior width: X in [-5.8, +5.8], interior clear bay: [-5.4, +5.4]
      - Cutaway depth:  Y in [-2.2, +2.4], interior clear bay: [-2.0, +2.2]
      - Floor slabs:    Z = 0.0, -3.4, -6.8 (each SLAB_THICKNESS = 0.35)
    """
    bm_wall = bmesh.new()
    bm_trim = bmesh.new()
    bm_slab = bmesh.new()
    bm_crypt = bmesh.new()
    bm_back = bmesh.new()

    back_y = 2.30
    front_y = -2.12
    wall_depth = back_y - front_y  # 4.42 m
    wall_cy = (back_y + front_y) * 0.5
    wall_h = z_top - foundation_z
    wall_cz = (z_top + foundation_z) * 0.5

    # Left and right cutaway side walls (clear interior X in [-5.4, +5.4])
    add_box(bm_wall, -5.60, wall_cy, wall_cz, 0.40, wall_depth, wall_h, bevel=0.015)
    add_box(bm_wall,  5.60, wall_cy, wall_cz, 0.40, wall_depth, wall_h, bevel=0.015)

    # Solid back wall (upper two bays in back_mat/wall_mat, lowest bay in crypt_mat)
    upper_bot = coords.Z1 - coords.SLAB_THICKNESS
    add_box(
        bm_back if back_mat is not None else bm_wall,
        0.0,
        2.32,
        (z_top + upper_bot) * 0.5,
        11.20,
        0.26,
        z_top - upper_bot,
    )
    add_box(
        bm_crypt,
        0.0,
        2.32,
        (upper_bot + foundation_z) * 0.5,
        11.20,
        0.26,
        upper_bot - foundation_z,
    )

    # Dressed limestone corner quoins on the cut front edges of left/right walls
    if with_quoins:
        add_quoin_column(bm_trim, -5.62, front_y - 0.02, coords.Z2, z_top, w=0.46, d=0.22, step=0.44)
        add_quoin_column(bm_trim,  5.62, front_y - 0.02, coords.Z2, z_top, w=0.46, d=0.22, step=0.44)

    # 3 structural floor slabs at Z0=0.0, Z1=-3.4, Z2=-6.8 with molded cutaway front fascias
    st = coords.SLAB_THICKNESS
    for idx, zf in enumerate(coords.FLOOR_ZS):
        target_bm = bm_crypt if idx == 2 else bm_slab
        add_box(target_bm, 0.0, wall_cy, zf - st * 0.5, 11.45, wall_depth - 0.08, st, bevel=0.015)
        # Crisp molded stone fascia beam along the cut front plane (catches Freestyle line)
        add_box(bm_trim, 0.0, front_y - 0.04, zf - st * 0.45, 11.78, 0.16, st * 1.08, bevel=0.018)
        add_box(bm_trim, 0.0, front_y - 0.08, zf - 0.04, 11.86, 0.10, 0.09, bevel=0.01)
        # Structural underside cross-joists at bay divisions (x = -4.8, -2.4, 0, 2.4, 4.8)
        if idx < 2:
            for bx in (-4.8, -2.4, 0.0, 2.4, 4.8):
                add_box(bm_trim, bx, wall_cy, zf - st - 0.07, 0.22, wall_depth - 0.25, 0.14, bevel=0.01)

    # Stepped foundation masonry plinth at bottom (Z = foundation_z .. Z2 - st)
    foot_h = max(0.20, (coords.Z2 - st) - foundation_z)
    add_box(bm_crypt, 0.0, wall_cy, foundation_z + foot_h * 0.5, 12.10, wall_depth + 0.26, foot_h, bevel=0.025)
    add_box(bm_trim, 0.0, front_y - 0.10, foundation_z + 0.10, 12.24, 0.20, 0.18, bevel=0.02)

    # Top cornice / eaves entablature molding at z_top
    add_box(bm_trim, 0.0, wall_cy, z_top + 0.08, 12.02, wall_depth + 0.22, 0.18, bevel=0.02)
    add_box(bm_trim, 0.0, front_y - 0.10, z_top + 0.18, 12.18, 0.24, 0.11, bevel=0.015)

    # Subtle vertical bay-divider pilasters along back wall across all 3 levels
    for zf in coords.FLOOR_ZS:
        z_ceil = z_top if zf == coords.Z0 else (zf + coords.CLEAR_HEADROOM)
        for px in (-4.8, -2.4, 0.0, 2.4, 4.8):
            add_pilaster(bm_trim, px, 2.14, zf, z_ceil - 0.04, w=0.26, d=0.20)

    new_mesh_obj(f"{prefix}_Walls", bm_wall, coll, wall_mat)
    if back_mat is not None and len(bm_back.verts) > 0:
        new_mesh_obj(f"{prefix}_BackWall", bm_back, coll, back_mat)
    else:
        bm_back.free()
    new_mesh_obj(f"{prefix}_Trim", bm_trim, coll, trim_mat)
    new_mesh_obj(f"{prefix}_Slabs", bm_slab, coll, slab_mat)
    new_mesh_obj(f"{prefix}_Crypt", bm_crypt, coll, crypt_mat)

    add_elevator_shaft(coll, prefix, z_top=min(z_top + 0.15, 2.95))


def _merge_bm(dst: bmesh.types.BMesh, src: bmesh.types.BMesh) -> None:
    """Copy geometry from `src` into `dst` and free `src`."""
    vert_map = {}
    for v in src.verts:
        vert_map[v] = dst.verts.new(v.co)
    for f in src.faces:
        try:
            dst.faces.new([vert_map[v] for v in f.verts])
        except ValueError:
            pass
    src.free()
