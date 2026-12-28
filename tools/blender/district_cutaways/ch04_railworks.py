"""Chapter 4, Thames Underground Railworks (Graphs & Shortest Paths): a terminus cut open from roof to riverbed.

  - Above, open to an iron and glass train shed: the express at the platform (engine, tender, carriage, mail van),
    bookstall, porters, ticket barrier, signal frame, departure board and a semaphore gantry.
  - Middle, the erecting shop: boiler tubing, an engine hung from the travelling crane over its wheels, a steam hammer,
    a wheel lathe, and in front fittings, a tender being lined out, the fitters' bench and wheelsets.
  - Below, the underground: a condensing tank engine and carriage at a tiled platform, then the iron-lined tunnel and
    the shield driving through the clay under the Thames.

`express`, `tender`, `tank_engine` and `coach` build rolling stock at the origin, running towards +X with the rail top
at z = 0; `placed` drops them into a scene at any scale and heading. The London atlas uses them too.
"""

from __future__ import annotations

import math

import bmesh
from mathutils import Matrix

import coords
from district_cutaways import _arch_kit as ak
from victorian_kit import Kit

GREEN = "#3F5A4C"      # bridge girders and columns
STEEL = "#A3A6A4"      # rods, rails and rams
APPLE = "#5B7F55"      # express passenger livery
LAKE = "#8A3B38"       # the engine in the shop
MET = "#8E7B3A"        # Metropolitan olive
FRAME = "#7A3730"      # frames and wheels
TILE = "#E4DCC6"


# ---- small solids ---------------------------------------------------------------------------------------------------
def prism(bm, pts, y0, y1) -> None:
    """Outline of `(x, z)` points extruded along Y."""
    front = [bm.verts.new((x, y0, z)) for x, z in pts]
    back = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((front[i], back[i], back[j], front[j]))


def prism_x(bm, pts, x0, x1) -> None:
    """Outline of `(y, z)` points extruded along X."""
    front = [bm.verts.new((x0, y, z)) for y, z in pts]
    back = [bm.verts.new((x1, y, z)) for y, z in pts]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((front[i], back[i], back[j], front[j]))


def half_disc(cx, cz, r, segs=14):
    return [(cx + r * math.cos(math.pi * i / segs), cz + r * math.sin(math.pi * i / segs)) for i in range(segs + 1)]


def placed(k: Kit, build, x, y, z, face=0.0, s=1.0, **kw) -> None:
    """Run `build(kit, **kw)` at the origin, then drop the result into `k` scaled, turned and moved."""
    t = type(k)(None, "tmp")
    build(t, **kw)
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(face), 4, "Z") @ Matrix.Scale(s, 4)
    for key, bm in t._bms.items():
        bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
        ak._merge_bm(k.bm(*key), bm)


def window(k: Kit, x, y, z, w, h, arched=True, frame="iron", glass="glass", bars=3) -> None:
    """Mullioned window on a wall that faces the viewer; `z` is the sill and `h` the height to the springing."""
    pts = [(x - w / 2, z), (x + w / 2, z)] + (half_disc(x, z + h, w / 2, 10) if arched else [(x + w / 2, z + h), (x - w / 2, z + h)])
    prism(k.bm(glass), pts, y - 0.02, y + 0.03)
    for i in range(1, bars):
        k.box(frame, x - w / 2 + w * i / bars, y - 0.03, z + h * 0.5 + (w * 0.18 if arched else 0), 0.03, 0.03, h + (w * 0.36 if arched else 0))
    for f in (0.0, 0.5, 1.0):
        k.box(frame, x, y - 0.03, z + h * f, w, 0.03, 0.03)
    if arched:
        ak.add_arch_ring(k.bm("limestone"), x, y - 0.02, z + h, w / 2, w / 2, 0.09, 0.09, segs=10)
    k.box("limestone", x, y - 0.05, z - 0.04, w + 0.2, 0.14, 0.08)


def disc_wheel(t: Kit, x, y, z, r, mat=FRAME, w=0.07) -> None:
    """Small running wheel: bright tyre, painted centre, boss. Spokes this small would print as a black blot."""
    t.cyl(STEEL, x, y, z, r, r, w, segs=18, axis="Y")
    t.cyl(mat, x, y, z, r * 0.76, r * 0.76, w * 1.25, segs=16, axis="Y")
    t.cyl("brass", x, y, z, r * 0.26, r * 0.26, w * 1.6, segs=8, axis="Y")


def globe_lamp(k: Kit, x, y, z_ceil, drop) -> None:
    k.cyl("iron", x, y, z_ceil - drop / 2, 0.015, 0.015, drop, segs=6)
    k.cyl("iron", x, y, z_ceil - drop + 0.05, 0.15, 0.05, 0.08, segs=10)
    k.ball("glow", x, y, z_ceil - drop - 0.06, 0.10, detail=1)


# ---- rolling stock --------------------------------------------------------------------------------------------------
def _lined_panel(t, y, x0, x1, z0, z1, mat="cream", w=0.022) -> None:
    for z in (z0, z1):
        t.box(mat, (x0 + x1) / 2, y, z, x1 - x0, 0.012, w)
    for x in (x0, x1):
        t.box(mat, x, y, (z0 + z1) / 2, w, 0.012, z1 - z0)


def _buffers(t, x, z, d=1) -> None:
    t.box("crimson", x, 0, z, 0.07, 0.98, 0.20)
    for y in (-0.34, 0.34):
        t.cyl("iron", x + d * 0.10, y, z, 0.045, 0.045, 0.16, segs=10, axis="X")
        t.cyl("iron", x + d * 0.19, y, z, 0.10, 0.10, 0.03, segs=14, axis="X")


def express(t: Kit, body=APPLE, wheels=True, stack=True, dome=True) -> None:
    """4-2-2 express engine with one pair of tall driving wheels: x from -1.62 to 2.2, 2.15 to the chimney cap."""
    t.box(FRAME, 0.15, 0, 0.48, 3.5, 0.54, 0.22)
    t.box(body, 0.17, 0, 0.64, 3.58, 0.94, 0.05)
    # Boiler, bands, smokebox with its door, firebox
    t.cyl(body, 0.33, 0, 1.10, 0.36, 0.36, 2.10, segs=24, axis="X")
    for f in (-0.68, -0.17, 0.34, 0.85, 1.36):
        t.cyl("brass", f, 0, 1.10, 0.374, 0.374, 0.04, segs=24, axis="X")
    t.cyl("coal", 1.61, 0, 1.10, 0.39, 0.39, 0.46, segs=24, axis="X")
    t.cyl("iron", 1.86, 0, 1.10, 0.30, 0.24, 0.06, segs=20, axis="X")
    t.box("brass", 1.90, 0, 1.10, 0.03, 0.30, 0.03)
    t.box("coal", 1.61, 0, 0.78, 0.42, 0.52, 0.28)
    t.cyl(body, -0.88, 0, 1.10, 0.40, 0.40, 0.40, segs=24, axis="X")
    t.box(body, -0.88, 0, 0.86, 0.40, 0.78, 0.44)
    if dome:
        t.lathe("brass", 0.42, 0, 1.40, [(0.24, 0), (0.20, 0.08), (0.19, 0.22), (0.13, 0.34), (0.03, 0.40)], segs=18, smooth=True)
        t.lathe("brass", -0.86, 0, 1.46, [(0.14, 0), (0.08, 0.07), (0.07, 0.20), (0.11, 0.27)], segs=14)
    if stack:
        t.lathe("coal", 1.61, 0, 1.44, [(0.21, 0), (0.13, 0.08), (0.115, 0.50)], segs=16)
        t.lathe("copper", 1.61, 0, 1.92, [(0.13, 0), (0.20, 0.07), (0.20, 0.15), (0.15, 0.19)], segs=16)
    for y in (-0.41, 0.41):
        t.tube("brass", [(-0.70, y, 1.30), (1.80, y, 1.30)], 0.018, segs=6)
    # Cab: spectacle plate, cut-away side sheets, roof
    t.box(body, -1.08, 0, 1.20, 0.05, 0.90, 1.08)
    side = [(-1.62, 0.66), (-1.05, 0.66), (-1.05, 1.74), (-1.18, 1.74), (-1.22, 1.42), (-1.32, 1.24), (-1.48, 1.15), (-1.62, 1.13)]
    for y in (-0.46, 0.46):
        prism(t.bm(body), side, y - 0.015, y + 0.015)
        t.box("brass", -1.34, y * 1.045, 0.90, 0.34, 0.012, 0.15)
        t.tube("brass", [(-1.60, y, 1.12), (-1.60, y, 1.74)], 0.018, segs=6)
    t.box("coal", -1.32, 0, 1.77, 0.74, 1.0, 0.05, bevel=0.01)
    _buffers(t, 1.96, 0.54)
    for y in (-0.34, 0.34):
        t.box("cream", 1.92, y, 0.76, 0.13, 0.13, 0.18, bevel=0.01)
        t.cyl("glow", 2.00, y, 0.76, 0.05, 0.05, 0.03, segs=10, axis="X")
    for y in (-0.47, 0.47):
        o = math.copysign(1, y)
        t.cyl(body, 1.42, y, 0.40, 0.13, 0.13, 0.46, segs=14, axis="X")
        for f in (1.18, 1.66):
            t.cyl("brass", f, y, 0.40, 0.14, 0.14, 0.03, segs=14, axis="X")
        if wheels:
            t.beam(STEEL, (1.18, y, 0.40), (0.80, y, 0.40), 0.035)
            t.box(STEEL, 0.78, y, 0.40, 0.12, 0.05, 0.14)
            t.beam(STEEL, (0.78, y + o * 0.02, 0.40), (0.20, y + o * 0.02, 0.34), 0.05, 0.03)
        # Splasher over the driving wheel with a brass beading and slots
        prism(t.bm(body), half_disc(0.05, 0.66, 0.52), y - 0.05, y + 0.02)
        ak.add_arch_ring(t.bm("brass"), 0.05, y + o * 0.03, 0.66, 0.48, 0.48, 0.045, 0.02, segs=14)
        for a in (30, 60, 90, 120, 150):
            c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
            t.beam("coal", (0.05 + 0.20 * c, y + o * 0.025, 0.68 + 0.20 * n), (0.05 + 0.38 * c, y + o * 0.025, 0.68 + 0.38 * n), 0.05, 0.02)
    if wheels:
        for y in (-0.38, 0.38):
            t.wheel(FRAME, 0.05, y, 0.55, 0.55, t=0.07, spokes=12)
            for f, r in ((1.22, 0.24), (1.76, 0.24), (-1.22, 0.32)):
                disc_wheel(t, f, y, r, r)


def tender(t: Kit, body=APPLE, coal=True, wheels=True) -> None:
    """Six-wheeled tender 1.9 long about the origin."""
    t.box(FRAME, 0, 0, 0.50, 1.84, 0.56, 0.22)
    t.box(body, 0, 0, 0.64, 1.90, 0.94, 0.05)
    t.box(body, 0, 0, 0.88, 1.80, 0.86, 0.44, bevel=0.02)
    t.box(body, 0, 0, 1.13, 1.90, 0.96, 0.09, bevel=0.02)
    for y in (-0.437, 0.437):
        _lined_panel(t, y, -0.78, 0.78, 0.74, 1.01)
    for f in (-0.60, 0.0, 0.60):
        for y in (-0.36, 0.36):
            if wheels:
                disc_wheel(t, f, y, 0.27, 0.27)
            t.beam("iron", (f - 0.2, y * 1.28, 0.54), (f + 0.2, y * 1.28, 0.54), 0.045)
    _buffers(t, -0.95, 0.54, d=-1)
    if coal:
        t.heap("coal", -0.30, 0, 1.12, r=0.44, h=0.34, n=16)
        t.heap("coal", 0.34, 0, 1.12, r=0.42, h=0.26, n=14)


def tank_engine(t: Kit, body=MET) -> None:
    """Metropolitan condensing 4-4-0 tank engine: side tanks, exhaust pipes led back into them, no cab. x -1.45 to 1.65."""
    t.box(FRAME, 0.05, 0, 0.42, 2.8, 0.54, 0.24)
    t.box(body, 0.05, 0, 0.57, 2.92, 0.98, 0.05)
    t.cyl(body, 0.20, 0, 0.99, 0.33, 0.33, 1.70, segs=22, axis="X")
    for f in (0.62, 0.98):
        t.cyl("brass", f, 0, 0.99, 0.343, 0.343, 0.04, segs=22, axis="X")
    t.cyl("coal", 1.21, 0, 0.99, 0.36, 0.36, 0.40, segs=22, axis="X")
    t.cyl("iron", 1.43, 0, 0.99, 0.28, 0.22, 0.06, segs=18, axis="X")
    t.box("coal", 1.21, 0, 0.70, 0.36, 0.5, 0.22)
    for y in (-0.42, 0.42):
        t.box(body, -0.12, y, 0.86, 1.14, 0.20, 0.54, bevel=0.02)
        _lined_panel(t, y * 1.25, -0.62, 0.38, 0.68, 1.04, mat="weld")
        t.tube("copper", [(1.18, y * 0.92, 0.98), (1.08, y, 1.24), (0.44, y, 1.24), (0.32, y, 1.10)], 0.07, segs=10)
        # Inclined outside cylinder and rods
        t.cyl(body, 0.98, y * 1.12, 0.46, 0.13, 0.13, 0.44, segs=14, axis="X", rot=(0, math.radians(8), 0))
        t.beam(STEEL, (0.76, y * 1.14, 0.42), (-0.12, y * 1.14, 0.30), 0.045, 0.03)
        t.beam(STEEL, (-0.98, y * 1.18, 0.30), (-0.08, y * 1.18, 0.30), 0.06, 0.03)
        for f in (-0.98, -0.10):
            t.wheel(FRAME, f, y * 0.88, 0.38, 0.38, t=0.07, spokes=8)
        for f in (0.74, 1.24):
            disc_wheel(t, f, y * 0.88, 0.20, 0.20)
    t.lathe("brass", 0.12, 0, 1.28, [(0.22, 0), (0.19, 0.08), (0.18, 0.24), (0.12, 0.35), (0.03, 0.40)], segs=18, smooth=True)
    t.lathe("coal", 1.21, 0, 1.32, [(0.19, 0), (0.12, 0.07), (0.105, 0.52)], segs=14)
    t.lathe("copper", 1.21, 0, 1.82, [(0.12, 0), (0.18, 0.06), (0.18, 0.13), (0.13, 0.17)], segs=14)
    # Bent weatherboard with two spectacles, bunker
    t.box(body, -0.72, 0, 1.18, 0.05, 0.92, 1.18)
    t.box(body, -0.84, 0, 1.78, 0.30, 0.94, 0.05, rot=(0, math.radians(12), 0))
    t.box(body, -1.36, 0, 0.82, 0.10, 0.96, 0.48)
    t.box(body, -1.05, 0.46, 0.78, 0.66, 0.05, 0.40)
    t.box(body, -1.05, -0.46, 0.78, 0.66, 0.05, 0.40)
    _buffers(t, 1.52, 0.46)
    _buffers(t, -1.44, 0.46, d=-1)
    for y in (-0.34, 0.34):
        t.box("cream", 1.48, y, 0.69, 0.13, 0.13, 0.18, bevel=0.01)


def coach(t: Kit, length=2.5, bays=3, body="#6E3440", upper="cream", roof="soot", opening=None, faces=True) -> None:
    """Compartment carriage about the origin. `opening` is the index of a bay whose door stands wide open."""
    t.box("coal", 0, 0, 0.42, length - 0.1, 0.62, 0.14)
    for f in (-length / 2 + 0.42, length / 2 - 0.42):
        for y in (-0.36, 0.36):
            disc_wheel(t, f, y, 0.22, 0.22, mat="umber")
            t.beam("iron", (f - 0.22, y * 1.2, 0.40), (f + 0.22, y * 1.2, 0.40), 0.05)
    t.box(body, 0, 0, 0.72, length, 0.88, 0.46, bevel=0.015)
    t.box(upper, 0, 0, 1.18, length, 0.88, 0.46, bevel=0.015)
    for y in (-0.52, 0.52):
        t.box("timber", 0, y, 0.40, length - 0.1, 0.14, 0.035)
    arc = [(0.48 * math.cos(math.pi * i / 10), 1.40 + 0.17 * math.sin(math.pi * i / 10)) for i in range(11)]
    prism_x(t.bm(roof), arc, -length / 2 - 0.03, length / 2 + 0.03)
    w = length / bays
    hats = ("topper", "bonnet", "bowler", None)
    for i in range(bays):
        cx = -length / 2 + w * (i + 0.5)
        t.cyl("iron", cx, 0, 1.60, 0.07, 0.05, 0.10, segs=8)
        for y in (-0.44, 0.44):
            o = math.copysign(1, y)
            for j, ww in ((-1, 0.15), (0, 0.22), (1, 0.15)):
                t.box("#3D4A50", cx + j * w * 0.31, y + o * 0.004, 1.19, ww * w / 0.83, 0.02, 0.29)
            for j in (-1, 1):
                t.box("coal", cx + j * w * 0.17, y + o * 0.006, 0.95, 0.016, 0.012, 0.86)
            t.box("brass", cx + w * 0.12, y + o * 0.02, 0.90, 0.07, 0.03, 0.03)
            if faces and opening != i:
                hat = hats[(i * 3 + (1 if y > 0 else 0)) % 4]
                px = cx + (0.31 * w if i % 2 else 0.0)
                t.cyl("skin", px, y + o * 0.012, 1.15, 0.055, 0.055, 0.02, segs=10, axis="Y")
                t.box("umber", px, y + o * 0.012, 1.07, 0.14, 0.02, 0.07)
                if hat == "topper":
                    t.box("coal", px, y + o * 0.016, 1.25, 0.08, 0.02, 0.10)
                elif hat:
                    t.cyl("cream" if hat == "bonnet" else "coal", px, y + o * 0.008, 1.19, 0.065, 0.065, 0.02, segs=10, axis="Y")
        if opening == i:
            t.box("coal", cx, -0.445, 0.95, 0.30 * w / 0.83, 0.02, 0.86)
            t.box(body, cx - 0.17 * w, -0.60, 0.72, 0.03, 0.30, 0.46)
            t.box(upper, cx - 0.17 * w, -0.60, 1.18, 0.03, 0.30, 0.46)
    for f, d in ((-length / 2, -1), (length / 2, 1)):
        for y in (-0.3, 0.3):
            t.cyl("iron", f + d * 0.05, y, 0.46, 0.05, 0.05, 0.12, segs=8, axis="X")


def track(k: Kit, x0, x1, y, z, gauge=0.76, ballast="gravel", pitch=0.42) -> None:
    if ballast:
        k.box(ballast, (x0 + x1) / 2, y, z + 0.012, x1 - x0, gauge + 0.42, 0.025)
    n = max(2, int((x1 - x0) / pitch))
    for i in range(n):
        k.box("timber", x0 + (i + 0.5) * (x1 - x0) / n, y, z + 0.03, 0.14, gauge + 0.26, 0.035)
    for d in (-gauge / 2, gauge / 2):
        k.box(STEEL, (x0 + x1) / 2, y + d, z + 0.065, x1 - x0, 0.05, 0.05)


# ---- the building ---------------------------------------------------------------------------------------------------
ROOF_X = 5.45


def _roof_z(x) -> float:
    """Slightly pointed single span, after St Pancras."""
    f = min(1.0, abs(x) / ROOF_X)
    return 2.35 + 2.15 * (1 - f * f) ** 0.55 + 0.20 * (1 - f)


def _arch_points(n=22, inset=0.0):
    pts = []
    for i in range(n + 1):
        x = -ROOF_X * math.cos(math.pi * i / n)
        z = _roof_z(x)
        k = 1 - inset / 3.2
        pts.append((x * k, 2.35 + (z - 2.35) * (1 - inset / 2.2)))
    return pts


def _shell(k: Kit, coll) -> None:
    """Polychrome brick walls, riveted plate-girder floors and an iron train-shed roof."""
    for x, y0, y1 in ((5.60, -2.12, 2.45), (-5.60, -0.55, 2.45)):
        cy, sy = (y0 + y1) / 2, y1 - y0
        k.box("redbrick", x, cy, -2.35, 0.40, sy, 9.75)
        for zf in coords.FLOOR_ZS:
            for h, t in ((0.12, 0.24), (0.86, 0.10), (1.40, 0.10), (1.94, 0.10), (2.46, 0.10)):
                k.box("limestone", x, cy, zf + h, 0.47, sy + 0.05, t, bevel=0.01)
    for zf in coords.FLOOR_ZS:
        k.box("crypt", 0.30, 0.20, zf - 0.18, 11.0, 4.5, 0.34)
        k.box("limestone", -5.5, 0.95, zf - 0.18, 0.6, 3.02, 0.34)
        # Riveted plate girder along the cut
        k.box(GREEN, 0.32, -2.10, zf - 0.21, 11.06, 0.08, 0.28)
        k.box("limestone", 0.32, -2.10, zf - 0.035, 11.12, 0.22, 0.07, bevel=0.01)
        k.box(GREEN, 0.32, -2.13, zf - 0.37, 11.10, 0.18, 0.05)
        for i in range(12):
            gx = -5.1 + i * 0.985
            k.box(GREEN, gx, -2.16, zf - 0.21, 0.07, 0.05, 0.27)
            for h in (0.12, 0.30):
                k.cyl(STEEL, gx + 0.14, -2.15, zf - h, 0.022, 0.022, 0.03, segs=6, axis="Y")
    k.box("crypt", -0.2, 0.18, -7.29, 12.3, 4.75, 0.20, bevel=0.02)
    ak.add_elevator_shaft(coll, k.prefix, z_top=2.95)

    # Train shed: two lattice trusses at the cut, plain ribs behind, slate haunches and a glazed crown
    outer, inner = _arch_points(), _arch_points(inset=0.42)
    for y in (-2.0, -0.95):
        for pts, w in ((outer, 0.13), (inner, 0.08)):
            for a, b in zip(pts, pts[1:]):
                k.beam(GREEN, (a[0], y, a[1]), (b[0], y, b[1]), w, 0.12)
        for i in range(1, len(outer) - 1):
            j = i + (1 if i % 2 else -1)
            k.beam(GREEN, (outer[i][0], y, outer[i][1]), (inner[j][0], y, inner[j][1]), 0.05)
    skin = _arch_points()
    for i, (a, b) in enumerate(zip(skin, skin[1:])):
        glazed = 5 <= i < len(skin) - 6
        up = 0.10
        prism(k.bm("glass" if glazed else "slate"), [(a[0], a[1] + up), (b[0], b[1] + up), (b[0], b[1] + up + 0.06), (a[0], a[1] + up + 0.06)], -0.9, 2.42)
    for i in range(0, len(skin), 2):
        x, z = skin[i]
        k.box(GREEN, x, 0.25, z + 0.13, 0.08, 4.5, 0.10)
    for y in (0.2, 1.3, 2.40):
        for a, b in zip(skin, skin[1:]):
            k.beam(GREEN, (a[0], y, a[1] + 0.17), (b[0], y, b[1] + 0.17), 0.10, 0.08)
    k.box("cream", 0, 0.8, 4.88, 0.72, 3.2, 0.14)
    for i in range(8):
        k.box(GREEN, 0, -0.70 + i * 0.42, 4.89, 0.76, 0.05, 0.16)
    prism(k.bm("slate"), [(-0.50, 4.95), (0.50, 4.95), (0, 5.16)], -0.88, 2.44)
    # Glazed screen that closes the far end
    screen = [(-5.35, 2.35), (5.35, 2.35)] + [(x * 0.985, z) for x, z in reversed(_arch_points()) if z > 2.36]
    prism(k.bm("glass"), screen, 2.30, 2.36)
    for i in range(-5, 6):
        x = i * 0.95
        k.beam(GREEN, (x, 2.27, 2.35), (x, 2.27, _roof_z(x)), 0.07 if i % 2 else 0.05)
    for z in (2.95, 3.55, 4.15):
        half = max(x for x in (j * 0.05 for j in range(110)) if _roof_z(x) >= z)
        k.box(GREEN, 0, 2.26, z, half * 2, 0.05, 0.05)
    k.box("limestone", 0, 2.22, 2.33, 10.8, 0.22, 0.12, bevel=0.01)

    # Clock tower on the street side; a stair turret behind the lift
    tx, ty = 5.48, 1.55
    k.box("redbrick", tx, ty, 3.25, 0.98, 1.10, 1.90)
    for z in (2.60, 3.22, 4.16):
        k.box("limestone", tx, ty, z, 1.10, 1.22, 0.11, bevel=0.012)
    for dx in (-0.45, 0.45):
        k.box("limestone", tx + dx, ty - 0.50, 3.25, 0.14, 0.14, 1.75)
    k.cyl("limestone", tx, ty - 0.57, 3.70, 0.39, 0.39, 0.06, segs=24, axis="Y")
    k.cyl("paper", tx, ty - 0.61, 3.70, 0.32, 0.32, 0.04, segs=24, axis="Y")
    for i in range(12):
        a = math.pi * i / 6
        k.box("coal", tx + 0.26 * math.cos(a), ty - 0.635, 3.70 + 0.26 * math.sin(a), 0.03, 0.01, 0.03)
    k.beam("coal", (tx, ty - 0.645, 3.70), (tx + 0.10, ty - 0.645, 3.86), 0.04, 0.012)
    k.beam("coal", (tx, ty - 0.645, 3.70), (tx - 0.21, ty - 0.645, 3.78), 0.03, 0.012)
    window(k, tx, ty - 0.56, 2.76, 0.30, 0.24, bars=2)
    k.cyl("slate", tx, ty, 4.60, 0.80, 0.05, 0.78, segs=4, rot=(0, 0, math.pi / 4))
    k.cyl("brass", tx, ty, 5.05, 0.03, 0.01, 0.22, segs=6)
    k.cyl("redbrick", -5.62, 1.55, 3.05, 0.42, 0.42, 1.30, segs=8)
    k.cyl("limestone", -5.62, 1.55, 3.72, 0.50, 0.50, 0.10, segs=8)
    k.cyl("slate", -5.62, 1.55, 4.15, 0.48, 0.03, 0.78, segs=8)


# ---- Z0: the terminus -----------------------------------------------------------------------------------------------
def _terminus(k: Kit) -> None:
    z = coords.Z0
    # Far wall: brick arcade with bills posted in it
    k.box("redbrick", 0, 2.34, 1.17, 10.8, 0.24, 2.35)
    k.box("limestone", 0, 2.20, 1.42, 10.8, 0.06, 0.08)
    bills = [("SEASIDE", "indigo"), ("COCOA", "madder"), ("PILLS", "weld"), ("CIRCUS", "vermilion"), ("SOAP", "teal"), ("TEA", "moss")]
    for i, (word, col) in enumerate(bills):
        x = -4.5 + i * 1.8
        ak.add_arch_ring(k.bm("limestone"), x, 2.20, 1.62, 0.62, 0.50, 0.10, 0.10, segs=12)
        k.box(col, x, 2.19, 1.80, 0.86, 0.04, 0.50)
        k.box("paper", x, 2.165, 1.88, 0.76, 0.02, 0.22)
        k.text(word, x, 2.15, 1.88, size=0.15)
    # Platform flags and the track
    for i in range(9):
        for j in range(3):
            k.box("limestone" if (i + j) % 2 else "#CFC4AC", -4.70 + i * 1.19, -1.62 + j * 0.80, 0.008, 1.17, 0.78, 0.02)
    k.box("cream", 0.1, 0.50, 0.03, 10.5, 0.16, 0.06)
    track(k, -5.35, 5.35, 1.15, z)

    # The express: engine, tender, carriage, mail van
    placed(k, express, -3.06, 1.15, 0.08, face=180)
    placed(k, tender, -0.42, 1.15, 0.08, face=180)
    placed(k, coach, 1.82, 1.15, 0.08, length=2.45, opening=1)
    placed(k, coach, 4.14, 1.15, 0.08, length=2.0, bays=1, faces=False, upper="#6E3440")
    k.box("coal", 4.42, 0.70, 0.98, 0.90, 0.02, 0.84)
    k.box("cream", 3.56, 0.69, 1.12, 0.62, 0.02, 0.30)
    k.text("MAIL", 3.56, 0.67, 1.12, size=0.24)
    k.box("cream", -0.42, 0.71, 0.955, 0.80, 0.02, 0.24)
    k.text("T.U.R.", -0.42, 0.695, 0.955, size=0.22)
    # Steam blown back along the train, below the trusses
    for i in range(9):
        t = i / 8
        for _ in range(2):
            j = k.rng.uniform
            k.ball("steam", -4.62 + 1.55 * t + j(-0.08, 0.08), 1.25 + j(-0.1, 0.1), 2.38 + 0.52 * t ** 0.7 + j(-0.05, 0.05), 0.11 + 0.17 * t + j(-0.02, 0.03), detail=2)
    k.ball("steam", -4.75, 0.62, 0.30, 0.17, detail=1)
    k.ball("steam", -4.98, 0.52, 0.24, 0.14, detail=1)
    k.worker(-1.62, 1.15, 0.72, face=180, pose="work", coat="indigo", s=0.86)
    k.worker(-1.12, 1.02, 0.72, face=200, pose="stand", coat="umber", s=0.86)
    k.worker(-4.30, 0.36, 0.06, face=80, pose="work", coat="slateblue", hat="cap")
    k.lathe("copper", -4.20, 0.62, 0.94, [(0.06, 0), (0.06, 0.08), (0.02, 0.14)], segs=8)

    # Boarding and the mail
    k.worker(1.60, 0.42, 0.06, face=80, pose="stride", coat="plum", skirt=True, hat="bonnet")
    k.worker(2.18, 0.30, 0.06, face=200, pose="stand", coat="moss", hat="topper")
    k.worker(0.72, 0.28, 0.06, face=330, pose="reach", coat="indigo", hat="bowler")
    k.box("moss", 0.92, 0.18, 1.45, 0.26, 0.02, 0.16)
    k.worker(3.92, 0.32, 0.06, face=70, pose="work", coat="umber")
    for dx, dy, dz, m in ((4.20, 0.62, 0.62, "tan"), (4.60, 0.60, 0.62, "madder"), (4.36, 0.62, 0.86, "oak")):
        k.box(m, dx, dy, dz + 0.12, 0.34, 0.22, 0.22, bevel=0.02)
    for i, dx in enumerate((4.52, 4.80, 5.06)):
        k.lathe("#B9BBB6", dx, 0.22 + 0.1 * (i % 2), 0.03, [(0.13, 0), (0.13, 0.28), (0.07, 0.38), (0.07, 0.44), (0.10, 0.47)], segs=12)
        k.sack(dx - 0.05, -0.12, 0.02, s=0.75)

    # 7: bookstall
    k.box("mahogany", -3.70, -1.05, 0.36, 1.50, 0.46, 0.70, bevel=0.01)
    k.box("oak", -3.70, -1.10, 0.74, 1.62, 0.60, 0.05)
    k.box("cream", -3.70, -1.295, 0.44, 1.36, 0.02, 0.26)
    k.text("NEWS & BOOKS", -3.70, -1.31, 0.44, size=0.17, mat="madder")
    for i in range(7):
        m = ("paper", "madder", "paper", "indigo", "paper", "moss", "weld")[i]
        k.box(m, -4.32 + i * 0.205, -1.12, 0.80, 0.17, 0.34, 0.04 + 0.03 * (i % 3), rot=(math.radians(14), 0, 0))
    k.shelf(-3.70, -0.76, 0.0, w=1.2, h=1.02, d=0.12, rows=4, goods="books", mat="mahogany")
    k.worker(-4.62, -0.86, 0.02, face=330, pose="work", coat="moss", apron="linen", hat="bowler")
    k.worker(-2.62, -1.30, 0.02, face=190, pose="stand", coat="charcoal", hat="topper", holds="paper")

    # 6: porters with a luggage barrow
    bx, by = -1.25, -1.05
    k.box("timber", bx, by, 0.32, 1.30, 0.62, 0.06)
    for dx in (-0.42, 0.42):
        for dy in (-0.32, 0.32):
            k.wheel("iron", bx + dx, by + dy, 0.17, 0.17, t=0.05, spokes=8)
    for x, y, zz, w, d, h, m in ((-1.58, -1.05, 0.35, 0.58, 0.50, 0.36, "chestnut"), (-0.96, -1.05, 0.35, 0.56, 0.48, 0.30, "indigo"),
                                 (-1.50, -1.05, 0.71, 0.48, 0.42, 0.24, "moss"), (-0.95, -1.05, 0.65, 0.44, 0.40, 0.22, "madder")):
        k.box(m, x, y, zz + h / 2, w, d, h, bevel=0.02)
        for f in (-0.28, 0.28):
            k.box("tan", x + f * w, y, zz + h / 2, 0.045, d * 1.03, h * 1.03)
    k.cyl("rose", -0.98, -1.05, 0.96, 0.17, 0.17, 0.18, segs=16)
    k.beam("iron", (-0.60, by, 0.34), (-0.30, by, 0.78), 0.035)
    k.worker(-0.12, by, 0.02, face=180, pose="push", coat="#4C5E46", hat="cap")
    k.worker(-2.22, -0.10, 0.02, face=330, pose="carry", coat="#4C5E46", hat="cap")
    k.worker(-1.95, -1.62, 0.02, face=20, pose="stand", coat="teal", skirt=True, hat="bonnet")

    # 5: ticket barrier, the collector in his box
    k.box("mahogany", 1.20, -0.92, 0.46, 0.74, 0.50, 0.90, bevel=0.015)
    k.box("oak", 1.20, -0.94, 0.93, 0.84, 0.60, 0.05)
    k.box("cream", 1.20, -1.185, 0.56, 0.68, 0.02, 0.28)
    k.text("TICKETS", 1.20, -1.20, 0.56, size=0.165)
    k.worker(1.20, -0.46, 0.12, face=265, pose="work", coat="indigo", hat="cap")
    for x0, x1 in ((0.26, 0.76), (1.98, 2.52)):
        for x in (x0, x1):
            k.box("cream", x, -0.92, 0.50, 0.11, 0.11, 1.0, bevel=0.01)
            k.ball("brass", x, -0.92, 1.06, 0.07, detail=1)
        for zz in (0.20, 0.50, 0.80):
            k.box(GREEN, (x0 + x1) / 2, -0.92, zz, x1 - x0, 0.05, 0.06)
    k.worker(1.90, -1.62, 0.02, face=130, pose="stand", coat="umber", hat="topper", holds="paper")
    k.worker(0.50, -1.60, 0.02, face=60, pose="stride", coat="rose", skirt=True, hat="bonnet")
    k.worker(2.42, -1.50, 0.02, face=150, pose="stand", coat="slateblue", hat="bowler")

    # 4: signalman's lever frame
    k.box("timber", 3.70, -0.95, 0.07, 1.50, 0.86, 0.12, bevel=0.01)
    k.box("iron", 3.70, -1.02, 0.26, 1.24, 0.36, 0.28, bevel=0.015)
    for i in range(6):
        m = ("vermilion", "weld", "vermilion", "indigo", "cream", "vermilion")[i]
        tip = 0.14 if i in (1, 4) else 0.0
        px = 3.20 + i * 0.20
        k.beam(m, (px, -1.10, 0.36), (px + tip, -1.14, 0.86), 0.085, 0.06)
        k.beam(STEEL, (px + tip, -1.14, 0.86), (px + tip * 1.25, -1.14, 1.02), 0.05)
    k.box("mahogany", 3.70, -0.62, 1.04, 1.24, 0.14, 0.05)
    for x in (3.12, 4.28):
        k.box("mahogany", x, -0.62, 0.56, 0.05, 0.12, 0.92)
    for x in (3.35, 3.70, 4.05):
        k.box("oak", x, -0.62, 1.15, 0.20, 0.13, 0.18, bevel=0.01)
        k.cyl("paper", x, -0.69, 1.16, 0.06, 0.06, 0.02, segs=12, axis="Y")
    k.worker(4.72, -1.10, 0.02, face=170, pose="work", coat="umber", hat="cap")

    # Overhead: departures, clock, signal gantry, lamps
    k.box("mahogany", -1.50, 2.12, 2.54, 2.74, 0.10, 1.00, bevel=0.015)
    k.box("weld", -1.50, 2.06, 2.89, 2.58, 0.04, 0.23)
    k.text("DEPARTURES", -1.50, 2.03, 2.89, size=0.22)
    for i, line in enumerate(("10.15  GREENWICH", "10.40  RED HOOK", "11.05  KEW")):
        k.box("paper", -1.50, 2.06, 2.645 - i * 0.225, 2.58, 0.04, 0.205)
        k.text(line, -2.70, 2.03, 2.645 - i * 0.225, size=0.20, align="LEFT")
    cx = 0.46
    k.cyl("brass", cx, -1.95, 3.86, 0.36, 0.36, 0.12, segs=24, axis="Y")
    k.cyl("paper", cx, -2.02, 3.86, 0.30, 0.30, 0.03, segs=24, axis="Y")
    for i in range(12):
        a = math.pi * i / 6
        k.box("coal", cx + 0.25 * math.cos(a), -2.04, 3.86 + 0.25 * math.sin(a), 0.028, 0.01, 0.028)
    k.beam("coal", (cx, -2.045, 3.86), (cx + 0.09, -2.045, 4.00), 0.035, 0.01)
    k.beam("coal", (cx, -2.045, 3.86), (cx - 0.20, -2.045, 3.92), 0.025, 0.01)
    k.cyl("iron", cx, -1.95, 4.28, 0.02, 0.02, 0.20, segs=6)

    gy = 0.42
    for x in (0.52, 5.02):
        k.box(GREEN, x, gy, 1.24, 0.10, 0.10, 2.48)
        k.box("limestone", x, gy, 0.10, 0.24, 0.24, 0.18)
    for zz in (2.36, 2.62):
        k.box(GREEN, 2.77, gy, zz, 4.60, 0.10, 0.06)
    for i in range(12):
        a, b = 0.52 + i * 0.375, 0.52 + (i + 1) * 0.375
        k.beam(GREEN, (a, gy, 2.36 if i % 2 else 2.62), (b, gy, 2.62 if i % 2 else 2.36), 0.035)
    for x, down, m in ((1.30, 0, "vermilion"), (2.45, 1, "vermilion"), (3.55, 0, "weld")):
        k.box("cream", x, gy, 3.02, 0.07, 0.07, 0.80)
        k.lathe("coal", x, gy, 3.40, [(0.07, 0), (0.02, 0.14)], segs=6)
        tilt = math.radians(38 if down else 0)
        k.box(m, x - 0.28 * math.cos(tilt), gy - 0.06, 3.24 - 0.28 * math.sin(tilt), 0.56, 0.03, 0.15, rot=(0, -tilt, 0))
        k.box("cream", x - 0.40 * math.cos(tilt), gy - 0.08, 3.24 - 0.40 * math.sin(tilt), 0.06, 0.02, 0.15, rot=(0, -tilt, 0))
        k.ball("glow", x + 0.10, gy - 0.05, 3.18, 0.05, detail=1)
    for x in (-3.75, 3.0):
        k.beam("iron", (x, -0.95, _roof_z(x) - 0.4), (x, -0.95, 2.55), 0.025)
        globe_lamp(k, x, -0.95, 2.62, 0.10)


# ---- Z1: the erecting shop ------------------------------------------------------------------------------------------
def _erecting_shop(k: Kit) -> None:
    z = coords.Z1
    k.box("#D6CAB0", 0, 2.32, z + 1.52, 10.8, 0.24, 3.05)
    k.box("#7A3B32", 0, 2.19, z + 0.42, 10.8, 0.04, 0.84)
    k.box("umber", 0, 2.18, z + 0.86, 10.8, 0.06, 0.06)
    for x in (-4.72, -2.45, 0.55, 2.62, 4.85):
        window(k, x, 2.19, z + 1.08, 0.86, 0.46, frame=GREEN)
    k.box("#7C6B58", 0.1, 0.12, z + 0.008, 10.6, 4.2, 0.02)
    for i in range(6):
        k.box("#6A5B4B", 0.1, -1.7 + i * 0.7, z + 0.02, 10.6, 0.03, 0.012)
    track(k, -3.1, 0.9, 1.15, z, ballast=None)
    track(k, 2.5, 5.3, -0.95, z, ballast=None)

    # Travelling crane, its crab and two hook blocks
    gz = z + 2.13
    k.box("#C49A45", 0, 1.15, gz, 10.7, 0.16, 0.26, bevel=0.01)
    k.box("#C49A45", 0, 1.12, gz - 0.13, 10.7, 0.26, 0.04)
    for i in range(18):
        k.box("#A97F33", -5.05 + i * 0.595, 1.05, gz, 0.05, 0.04, 0.24)
    k.box("cream", 2.86, 1.03, gz, 1.20, 0.03, 0.22)
    k.text("30 TONS", 2.86, 1.01, gz, size=0.21)
    ex, ez, es_ = -1.02, z + 0.42, 0.92
    placed(k, express, ex, 1.15, ez, face=180, s=es_, body=LAKE, wheels=False, stack=False, dome=False)
    by = ez + 1.10 * es_
    for x in (ex - 1.18, ex + 0.62):
        k.box("iron", x, 1.05, gz - 0.20, 0.22, 0.14, 0.18, bevel=0.02)
        k.cyl("brass", x, 0.96, gz - 0.20, 0.07, 0.07, 0.04, segs=12, axis="Y")
        for dy in (-0.36, 0.36):
            k.beam("coal", (x, 1.10, gz - 0.28), (x, 1.15 + dy, by + 0.06), 0.035)
        k.cyl("rope", x, 1.15, by, 0.375, 0.375, 0.07, segs=20, axis="X")
    for y in (0.77, 1.53):
        k.wheel("vermilion", ex - 0.05 * es_, y, z + 0.09 + 0.55 * es_, 0.55 * es_, t=0.07, spokes=12)
        for f, r in ((1.22, 0.24), (1.76, 0.24), (-1.22, 0.32)):
            disc_wheel(k, ex - f * es_, y, z + 0.09 + r * es_, r * es_, mat="vermilion")
    k.worker(-2.72, 0.42, z, face=60, pose="reach", coat="indigo", hat="cap")
    k.worker(0.28, 0.42, z, face=150, pose="work", coat="slateblue", hat="cap", holds="hammer")
    
    # 0: boiler on its cradle, tubes going in
    bx, bz = -4.02, z + 0.86
    k.cyl("#4A5358", bx, 1.45, bz, 0.60, 0.60, 1.2, segs=26, axis="Y")
    k.cyl("iron", bx, 0.84, bz, 0.63, 0.63, 0.06, segs=26, axis="Y")
    k.cyl("#8C8A84", bx, 0.80, bz, 0.52, 0.52, 0.04, segs=26, axis="Y")
    for r, n in ((0.0, 1), (0.16, 6), (0.31, 11), (0.44, 16)):
        for i in range(n):
            a = 2 * math.pi * i / n + r
            tx, tz = bx + r * math.cos(a), bz + r * math.sin(a)
            k.cyl("copper" if (i + n) % 4 else "coal", tx, 0.78, tz, 0.052, 0.052, 0.05, segs=8, axis="Y")
    k.tube("copper", [(bx + 0.16, 0.80, bz + 0.05), (bx + 0.40, 0.10, bz - 0.02)], 0.045, segs=8)
    for dx in (-0.42, 0.42):
        k.box("timber", bx + dx, 1.35, z + 0.18, 0.26, 1.2, 0.36)
    k.worker(bx + 0.72, 0.02, z, face=130, pose="work", coat="moss", apron="tan", hat="cap")
    k.box("iron", -4.98, 0.62, z + 0.34, 0.42, 0.40, 0.08)
    for dx in (-0.16, 0.16):
        k.box("iron", -4.98 + dx, 0.62, z + 0.16, 0.05, 0.05, 0.32)
    k.heap("ember", -4.98, 0.62, z + 0.38, r=0.17, h=0.12, n=8)

    # 2: steam hammer
    hx, hy = 1.62, 1.30
    k.box("iron", hx, hy, z + 0.06, 1.30, 0.80, 0.12, bevel=0.01)
    for d in (-1, 1):
        leg = [(hx + d * 0.60, z + 0.10), (hx + d * 0.36, z + 0.10), (hx + d * 0.30, z + 0.75), (hx + d * 0.14, z + 1.22), (hx + d * 0.14, z + 1.40), (hx + d * 0.34, z + 1.40), (hx + d * 0.48, z + 0.80)]
        prism(k.bm(GREEN), leg if d > 0 else list(reversed(leg)), hy - 0.20, hy + 0.20)
    k.box(GREEN, hx, hy, z + 1.42, 0.78, 0.46, 0.10, bevel=0.01)
    k.cyl(GREEN, hx, hy, z + 1.68, 0.20, 0.20, 0.44, segs=18)
    for h in (1.48, 1.88):
        k.cyl("brass", hx, hy, z + h, 0.23, 0.23, 0.05, segs=18)
    k.cyl(STEEL, hx, hy, z + 1.10, 0.06, 0.06, 0.60, segs=10)
    k.box(STEEL, hx, hy, z + 0.86, 0.24, 0.30, 0.26, bevel=0.01)
    k.box("iron", hx, hy, z + 0.30, 0.44, 0.44, 0.40, bevel=0.02)
    k.box("ember", hx + 0.10, hy - 0.05, z + 0.60, 0.56, 0.18, 0.17)
    for i in range(9):
        a = i * 0.7
        k.ball("ember", hx + 0.42 * math.cos(a), hy - 0.35, z + 0.66 + 0.30 * abs(math.sin(a * 1.7)), 0.018, detail=1)
    k.tube("copper", [(hx - 0.20, hy, z + 1.70), (hx - 0.46, hy, z + 1.70), (hx - 0.46, hy + 0.5, z + 1.95)], 0.045)
    k.beam(STEEL, (hx + 0.36, hy - 0.06, z + 0.60), (hx + 0.86, hy - 0.26, z + 0.74), 0.035)
    k.worker(hx + 1.02, hy - 0.42, z, face=165, pose="work", coat="linen", apron="chestnut", hat="none")
    k.worker(hx - 0.84, hy - 0.42, z, face=30, pose="reach", coat="umber", hat="cap")

    # 3: wheel lathe under the line shaft
    lx, ly = 3.95, 1.45
    k.box("#56656C", lx, ly, z + 0.22, 1.50, 0.80, 0.44, bevel=0.015)
    k.box("#56656C", lx, ly + 0.25, z + 0.85, 0.52, 0.40, 1.00, bevel=0.02)
    k.wheel(LAKE, lx, ly - 0.22, z + 1.02, 0.66, t=0.12, spokes=16)
    k.cyl(STEEL, lx, ly - 0.22, z + 1.02, 0.69, 0.69, 0.07, segs=32, axis="Y")
    k.cyl("brass", lx, ly - 0.36, z + 1.02, 0.09, 0.09, 0.16, segs=12, axis="Y")
    k.box("#56656C", lx + 0.72, ly - 0.42, z + 0.72, 0.24, 0.30, 0.60, bevel=0.01)
    k.box(STEEL, lx + 0.62, ly - 0.36, z + 1.05, 0.20, 0.08, 0.08)
    k.wheel("brass", lx + 0.72, ly - 0.60, z + 0.80, 0.14, t=0.04, spokes=5)
    k.lineshaft(2.7, 5.35, 1.85, z + 1.90, drops=((lx - 0.42, ly + 0.30, z + 0.62),), hangers=3, pulley=0.17)
    k.worker(lx + 1.08, ly - 0.75, z, face=140, pose="work", coat="indigo", apron="linen", hat="cap")
    k.heap(STEEL, lx - 0.15, ly - 0.62, z, r=0.26, h=0.12, n=10)

    # 7: chimney, dome and fittings being polished
    k.box("timber", -3.62, -0.98, z + 0.30, 1.60, 0.62, 0.07)
    for dx in (-0.66, 0.66):
        for dy in (-0.22, 0.22):
            k.beam("timber", (-3.62 + dx, -0.98 + dy, z + 0.28), (-3.62 + dx * 1.12, -0.98 + dy * 1.15, z), 0.07)
    k.lathe("brass", -4.02, -0.98, z + 0.34, [(0.30, 0), (0.25, 0.08), (0.24, 0.30), (0.17, 0.44), (0.04, 0.51)], segs=20, smooth=True)
    k.lathe("coal", -3.36, -0.98, z + 0.34, [(0.22, 0), (0.14, 0.08), (0.125, 0.46)], segs=16)
    k.lathe("copper", -3.36, -0.98, z + 0.78, [(0.14, 0), (0.21, 0.07), (0.21, 0.15), (0.16, 0.19)], segs=16)
    k.lathe("brass", -3.02, -1.05, z + 0.34, [(0.11, 0), (0.06, 0.06), (0.05, 0.20), (0.09, 0.27)], segs=12)
    k.worker(-4.78, -0.95, z, face=0, pose="work", coat="slateblue", apron="linen", hat="cap")
    k.bucket(-4.45, -1.65, z, fill="weld")
    k.worker(-2.62, -0.62, z, face=200, pose="work", coat="teal", skirt=True, apron="cream", hat="bonnet")

    # 6: painters lining out a tender on trestles
    placed(k, tender, -1.10, -0.95, z + 0.02, s=0.86, coal=False, body=APPLE)
    k.box("cream", -1.10, -1.335, z + 0.775, 0.72, 0.02, 0.21)
    k.text("T.U.R.", -1.10, -1.35, z + 0.775, size=0.20)
    k.worker(-0.30, -1.72, z, face=110, pose="work", coat="cream", legs="linen", hat="cap")
    k.worker(-1.95, -1.70, z, face=60, pose="work", coat="linen", legs="tan", hat="bowler")
    for dx, m in ((-1.36, "weld"), (-1.16, "vermilion"), (-0.96, "cream")):
        k.bucket(dx, -1.78, z, s=0.62, mat="iron", fill=m)

    # 5: fitters' bench with rods and a drawing
    k.bench(1.42, -1.05, z, w=1.70, d=0.56, h=0.64, mat="oak", vise=True)
    k.beam(STEEL, (0.78, -0.95, z + 0.73), (1.70, -1.00, z + 0.73), 0.07, 0.06)
    for x in (0.78, 1.70):
        k.cyl(STEEL, x, -0.97, z + 0.73, 0.11, 0.11, 0.07, segs=14)
        k.cyl("coal", x, -0.97, z + 0.74, 0.05, 0.05, 0.07, segs=10)
    k.box("#7F9CB0", 2.00, -1.10, z + 0.70, 0.42, 0.36, 0.015)
    k.box("paper", 2.00, -1.10, z + 0.712, 0.26, 0.02, 0.01)
    k.gear("brass", 1.10, -1.20, z + 0.78, 0.12, t=0.05, teeth=10, spokes=4)
    k.worker(0.30, -1.02, z, face=0, pose="work", coat="umber", apron="linen", hat="cap", holds="hammer")
    k.worker(2.55, -1.30, z, face=170, pose="work", coat="charcoal", hat="topper")

    # 4: wheelsets waiting on the road
    for x, r in ((3.20, 0.28), (3.92, 0.38), (4.62, 0.28)):
        k.cyl(STEEL, x, -0.95, z + 0.09 + r, 0.05, 0.05, 0.9, segs=10, axis="Y")
        for y in (-1.33, -0.57):
            if r > 0.35:
                k.wheel("vermilion", x, y, z + 0.09 + r, r, t=0.07, spokes=8)
            else:
                disc_wheel(k, x, y, z + 0.09 + r, r, mat=GREEN)
    k.worker(5.34, -0.98, z, face=180, pose="push", coat="moss", hat="cap")

    # Wall and air: spanners, templates, notice, lamps, columns
    k.box("timber", -3.05, 2.14, z + 1.42, 0.40, 0.05, 0.86)
    for i in range(3):
        k.beam(STEEL, (-3.17 + i * 0.12, 2.09, z + 1.72), (-3.17 + i * 0.12, 2.09, z + 1.22 + 0.08 * i), 0.04)
    for x in (-4.6, 0.62, 4.9):
        globe_lamp(k, x, -0.45, z + 3.02, 0.60)
    for x in (-5.28, 2.38, 5.28):
        k.cyl(GREEN, x, 1.98, z + 1.5, 0.08, 0.07, 3.0, segs=10)


# ---- Z2: the underground --------------------------------------------------------------------------------------------
def _underground(k: Kit) -> None:
    z = coords.Z2
    # Tiled station on the left
    k.box(TILE, -2.55, 2.32, z + 1.52, 5.7, 0.24, 3.05)
    k.box("#4E7468", -2.55, 2.19, z + 0.98, 5.7, 0.03, 0.18)
    k.box("#4E7468", -2.55, 2.19, z + 1.98, 5.7, 0.03, 0.10)
    for i in range(13):
        k.box("#C9BFA4", -5.25 + i * 0.44, 2.195, z + 1.48, 0.018, 0.02, 0.92)
    for h in (1.28, 1.68):
        k.box("#C9BFA4", -2.55, 2.195, z + h, 5.7, 0.02, 0.018)
    k.box("#2F4A66", -1.35, 2.15, z + 1.76, 2.30, 0.05, 0.42, bevel=0.01)
    k.box("cream", -1.35, 2.12, z + 1.76, 2.18, 0.03, 0.30)
    k.text("THAMES STREET", -1.35, 2.10, z + 1.76, size=0.25)
    k.box("cobble", -2.5, -0.72, z + 0.02, 5.8, 2.5, 0.05)
    for i in range(6):
        k.box("limestone", -4.95 + i * 0.98, -0.72, z + 0.047, 0.03, 2.5, 0.012)
    k.box("cream", -2.5, 0.50, z + 0.05, 5.8, 0.18, 0.09)
    track(k, -5.35, 0.35, 1.15, z)
    placed(k, tank_engine, -3.72, 1.15, z + 0.08, face=180)
    placed(k, coach, -0.98, 1.15, z + 0.08, length=2.35, body="mahogany", upper="#A9743F", opening=1)
    k.smoke(-4.93, 1.15, z + 2.04, s=0.55, puffs=4, drift=(1.3, 0.1), mat="steam")
    k.worker(-2.78, 1.05, z + 0.66, face=180, pose="work", coat="indigo", hat="cap", s=0.92)
    k.worker(-1.05, 0.28, z + 0.05, face=100, pose="stride", coat="charcoal", hat="topper")
    k.worker(-0.20, 0.22, z + 0.05, face=190, pose="reach", coat="indigo", hat="cap")
    k.box("moss", -0.42, 0.18, z + 1.44, 0.26, 0.02, 0.17)

    # 7: waiting passengers under a platform lamp
    k.box("oak", -3.62, -0.98, z + 0.42, 1.62, 0.40, 0.06, bevel=0.01)
    k.box("oak", -3.62, -0.76, z + 0.72, 1.62, 0.05, 0.26)
    for dx in (-0.70, 0.0, 0.70):
        k.box("iron", -3.62 + dx, -0.96, z + 0.22, 0.06, 0.40, 0.40)
    for x, c, h, sk, p in ((-4.12, "plum", "bonnet", False, None), (-3.62, "charcoal", "topper", False, "paper"), (-3.12, "moss", "bowler", False, None)):
        k.worker(x, -0.94, z + 0.03, face=270, pose="sit", coat=c, legs="plum" if c == "plum" else "charcoal", hat=h, holds=p)
    k.box("chestnut", -2.62, -1.02, z + 0.17, 0.36, 0.22, 0.26, bevel=0.02)
    k.lamp(-4.78, -1.10, z + 0.04, h=1.95)

    # 6: ticket gate and way out
    gx = -1.20
    k.box("mahogany", gx + 0.42, -0.95, z + 0.50, 0.52, 0.52, 0.98, bevel=0.015)
    k.box("oak", gx + 0.42, -0.98, z + 1.01, 0.62, 0.62, 0.06)
    k.box("cream", gx + 0.42, -1.22, z + 0.62, 0.48, 0.02, 0.40)
    k.text("WAY", gx + 0.42, -1.235, z + 0.71, size=0.17)
    k.text("OUT", gx + 0.42, -1.235, z + 0.54, size=0.17)
    k.box("iron", gx - 0.90, -0.95, z + 0.46, 0.09, 0.09, 0.90)
    for h in (0.24, 0.80):
        k.box("iron", gx - 0.40, -0.95, z + h, 0.95, 0.035, 0.04)
    for i in range(7):
        k.box("iron", gx - 0.82 + i * 0.14, -0.95, z + 0.50, 0.026, 0.026, 0.62)
    k.worker(gx + 0.46, -0.46, z + 0.03, face=250, pose="work", coat="indigo", hat="cap")
    k.worker(gx - 0.18, -1.55, z + 0.03, face=50, pose="stride", coat="tan", hat="bowler", holds="paper")
    k.worker(gx - 1.02, -1.62, z + 0.03, face=30, pose="stand", coat="vermilion", skirt=True, hat="bonnet")

    # Brick headwall between the station and the works
    k.box("redbrick", 0.44, 1.30, z + 1.45, 0.34, 1.80, 2.90)
    for h in (0.5, 1.0, 1.5):
        k.box("limestone", 0.44, 0.39, z + h, 0.40, 0.08, 0.10)
    k.lathe("glow", 0.44, 0.26, z + 1.66, [(0.06, 0), (0.10, 0.18)], segs=6)
    k.lathe("iron", 0.44, 0.26, z + 1.84, [(0.12, 0), (0.02, 0.12)], segs=6)

    # The ground: blue London clay with flints, and the bed of the works
    k.box("clay", 3.05, 2.34, z + 1.52, 4.7, 0.24, 3.05)
    k.box("#8D7A5E", 3.05, 0.12, z + 0.012, 4.75, 4.2, 0.03)
    face = [(5.40, 0.0), (4.52, 0.0), (4.40, 0.35), (4.58, 0.62), (4.42, 0.95), (4.55, 1.30), (4.45, 1.70), (4.62, 2.05), (4.55, 3.0), (5.40, 3.0)]
    prism(k.bm("#A5947A"), [(x, z + h) for x, h in face], 0.15, 2.22)
    low = [(5.40, 0.0), (4.62, 0.0), (4.70, 0.35), (4.92, 0.55), (4.95, 0.90), (5.16, 1.15), (5.40, 1.20)]
    prism(k.bm("clay"), [(x, z + h) for x, h in low], -1.98, 0.15)
    for i in range(26):
        yy = 0.14 if i % 2 else -1.99
        hh = k.rng.uniform(0.15, 1.9) if i % 2 else k.rng.uniform(0.1, 0.5)
        k.ball("limestone" if i % 3 else "soot", k.rng.uniform(4.72, 5.30), yy, z + hh, k.rng.uniform(0.03, 0.07), sz=0.65, detail=1, smooth=False)

    # Iron-lined tunnel, cut open towards the viewer
    cy, cz, r = 1.15, z + 1.06, 1.05
    lo, hi, n = math.radians(-118), math.radians(100), 14
    ang = [lo + (hi - lo) * i / n for i in range(n + 1)]

    def ring(mat, x0, x1, ri, ro, angles=ang):
        bm = k.bm(mat)
        for a, b in zip(angles, angles[1:]):
            pts = [(cy + q * math.cos(t), cz + q * math.sin(t)) for q, t in ((ri, a), (ri, b), (ro, b), (ro, a))]
            prism_x(bm, pts, x0, x1)

    ring("#B3AB9A", 0.62, 2.95, r, r + 0.05)
    for i in range(4):
        ring("#8B857A", 0.62 + i * 0.62, 0.74 + i * 0.62, r - 0.13, r)
    for i in (4, 8):
        a = ang[i]
        k.beam("#8B857A", (0.62, cy + (r - 0.04) * math.cos(a), cz + (r - 0.04) * math.sin(a)), (2.9, cy + (r - 0.04) * math.cos(a), cz + (r - 0.04) * math.sin(a)), 0.07)
    k.box("gravel", 2.4, cy, z + 0.05, 3.6, 1.0, 0.08)
    # Shield: red-leaded skin, diaphragm with openings, hydraulic rams, cutting edge
    ring("vermilion", 3.05, 4.36, r + 0.02, r + 0.12)
    ring(STEEL, 4.30, 4.42, r - 0.02, r + 0.14)
    ring("#7C3A2E", 3.58, 3.72, r - 0.24, r + 0.02)
    for yy in (0.78, 1.52):
        k.box("#7C3A2E", 3.65, yy, z + 1.02, 0.12, 0.12, 1.96)
    k.box("#7C3A2E", 3.65, 1.15, z + 1.22, 0.14, 1.9, 0.10)
    for deg in (-38, -4, 30, 64):
        a = math.radians(deg)
        py, pz = cy + (r - 0.13) * math.cos(a), cz + (r - 0.13) * math.sin(a)
        k.cyl("brass", 3.36, py, pz, 0.085, 0.085, 0.46, segs=12, axis="X")
        k.cyl(STEEL, 3.02, py, pz, 0.045, 0.045, 0.34, segs=10, axis="X")
        k.cyl("iron", 2.86, py, pz, 0.09, 0.09, 0.05, segs=12, axis="X")
    k.worker(4.02, 0.86, z + 0.08, face=10, pose="reach", coat="linen", hat="cap")
    k.lathe("glow", 3.88, 0.55, z + 1.52, [(0.05, 0), (0.08, 0.15)], segs=6)
    k.beam("timber", (4.10, 0.85, z + 1.40), (4.42, 0.80, z + 1.66), 0.04)
    k.beam("iron", (4.34, 0.80, z + 1.84), (4.50, 0.80, z + 1.48), 0.05)
    k.worker(3.95, 1.55, z + 0.08, face=350, pose="work", coat="umber", hat="none", holds="hammer")
    k.heap("#8E8272", 4.30, 0.62, z + 0.03, r=0.32, h=0.28, n=12)

    # 2: men bolting up the next ring, a segment on its chain
    seg = [math.radians(d) for d in (10, 24, 38, 52)]
    for a, b in zip(seg, seg[1:]):
        prism_x(k.bm("#8B4A3A"), [(0.92 + q * math.cos(t), z + 0.72 + q * math.sin(t)) for q, t in ((0.78, a), (0.78, b), (0.90, b), (0.90, a))], 1.62, 2.20)
    k.beam("coal", (1.90, 1.50, z + 1.36), (1.90, 1.40, z + 2.0), 0.03)
    k.worker(1.08, 0.88, z + 0.08, face=20, pose="reach", coat="slateblue", hat="cap")
    k.worker(2.56, 0.95, z + 0.08, face=165, pose="reach", coat="weld", hat="bowler")
    for i in range(3):
        k.cyl("iron", 1.12 + 0.13 * i, 0.55, z + 0.12, 0.05, 0.05, 0.08, segs=6)

    # 5: pony drawing a skip of spoil
    for d in (-1.22, -0.72):
        k.box(STEEL, 2.45, d, z + 0.06, 3.6, 0.04, 0.05)
    for i in range(9):
        k.box("timber", 0.85 + i * 0.40, -0.97, z + 0.035, 0.10, 0.72, 0.03)
    k.horse(1.05, -0.97, z + 0.03, face=180, s=0.74, mat="chestnut")
    sx = 2.18
    tub = [(sx - 0.36, z + 0.24), (sx + 0.36, z + 0.24), (sx + 0.52, z + 0.66), (sx - 0.52, z + 0.66)]
    prism(k.bm("iron"), tub, -1.28, -0.66)
    k.box("rope", sx, -0.97, z + 0.66, 1.10, 0.68, 0.04)
    k.heap("#8E8272", sx, -0.97, z + 0.66, r=0.42, h=0.26, n=14)
    for dx in (-0.24, 0.24):
        for y in (-1.27, -0.67):
            k.wheel("iron", sx + dx, y, z + 0.20, 0.13, t=0.05, spokes=6)
    k.beam("umber", (1.45, -1.12, z + 0.62), (1.82, -1.12, z + 0.44), 0.03)
    k.worker(0.02, -1.30, z + 0.05, face=170, pose="stride", coat="umber", hat="bowler")

    # 4: pumping engine keeping the river out, and a navvy with a barrow
    px, py = 3.62, -1.05
    k.box("timber", px, py, z + 0.07, 1.30, 0.70, 0.10)
    k.cyl("#4E7468", px - 0.40, py, z + 0.50, 0.23, 0.23, 0.78, segs=18)
    for h in (0.18, 0.84):
        k.cyl("brass", px - 0.40, py, z + h, 0.245, 0.245, 0.04, segs=18)
    k.box("ember", px - 0.40, py - 0.225, z + 0.30, 0.18, 0.03, 0.14)
    k.cyl("coal", px - 0.40, py, z + 1.10, 0.07, 0.06, 0.46, segs=10)
    k.wheel("vermilion", px + 0.18, py - 0.22, z + 0.52, 0.36, t=0.06, spokes=6)
    k.box("iron", px + 0.18, py + 0.05, z + 0.32, 0.36, 0.34, 0.40, bevel=0.01)
    k.cyl("brass", px + 0.18, py + 0.05, z + 0.66, 0.11, 0.11, 0.28, segs=12)
    k.tube("copper", [(px + 0.36, py - 0.30, z + 0.24), (px + 0.72, py - 0.34, z + 0.24), (px + 0.84, py - 0.42, z + 0.04)], 0.06)
    k.tube("copper", [(px + 0.18, py + 0.28, z + 0.34), (2.86, py + 0.28, z + 0.34), (2.86, py + 0.28, z + 0.12), (0.62, py + 0.42, z + 0.12), (0.62, 0.30, z + 0.12), (0.62, 0.30, z + 2.9)], 0.05)
    k.cyl("water", px + 0.75, py - 0.42, z + 0.035, 0.52, 0.52, 0.02, segs=18)
    k.worker(4.55, -1.40, z + 0.02, face=15, pose="work", coat="madder", hat="cap", holds="hammer")
    for x in (-4.1, -1.9):
        globe_lamp(k, x, -0.35, z + 3.02, 0.52)
    globe_lamp(k, 1.6, 0.0, z + 3.02, 0.62)


# ---- the street -----------------------------------------------------------------------------------------------------
def _street(k: Kit) -> None:
    k.street_and_earth(x0=5.84, width=3.3, traffic=False)
    k.lamp(6.10, -1.80, 0.07)
    k.hansom(6.85, 0.55, 0.0, face=0, s=0.84)
    k.handcart(7.92, -1.05, 0.0, face=180, load="crates")
    k.worker(6.42, -0.75, 0.07, face=300, coat="plum", skirt=True, hat="bonnet")
    k.worker(6.30, 1.75, 0.07, face=280, pose="stride", coat="charcoal", hat="topper")
    # A finished tube in the clay, with the next train in it
    tx, tz, y0 = 6.86, -5.62, -2.27
    k.cyl("coal", tx, y0, tz, 0.62, 0.62, 0.06, segs=28, axis="Y")
    k.wheel("#77736C", tx, y0 - 0.05, tz, 0.72, t=0.14, spokes=0)
    k.cyl(MET, tx, y0 - 0.06, tz - 0.02, 0.33, 0.33, 0.06, segs=20, axis="Y")
    k.cyl("coal", tx, y0 - 0.10, tz - 0.02, 0.27, 0.27, 0.05, segs=20, axis="Y")
    k.box("crimson", tx, y0 - 0.10, tz - 0.34, 0.74, 0.05, 0.12)
    for dx in (-0.24, 0.24):
        k.cyl("glow", tx + dx, y0 - 0.13, tz - 0.22, 0.05, 0.05, 0.03, segs=10, axis="Y")
        k.cyl(STEEL, tx + dx, y0 - 0.14, tz - 0.34, 0.06, 0.06, 0.05, segs=10, axis="Y")
    k.cyl("coal", tx, y0 - 0.09, tz + 0.36, 0.06, 0.07, 0.14, segs=10)


def build_district_cutaway(coll) -> None:
    """Build the Thames Underground Railworks section inside `coll`."""
    k = Kit(coll, "CH04_Rail", seed=1863)
    _shell(k, coll)
    _terminus(k)
    _erecting_shop(k)
    _underground(k)
    _street(k)
    k.box("cream", 0.35, -2.18, -0.205, 4.9, 0.03, 0.27)
    k.text("THAMES UNDERGROUND RAILWAY", 0.35, -2.20, -0.205, size=0.25)
    k.finish()
