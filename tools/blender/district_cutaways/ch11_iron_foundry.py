"""Ch11 district cutaway: Westminster Iron Foundry.

An iron-framed works of sooty brick on jack-arched floors, read from the top down as the making of a casting:
  - Roof: a wide trussed roof with a louvred monitor, seen in section, and two cupola stacks alight.
  - Z =  0.0  Pattern shop and drawing office: boards, chalk lofting, bandsaw, the great wooden wheel, lathe.
  - Z = -3.4  Moulding and casting floor: sand mill, cupola, the crane ladle pouring, shake-out, fettling.
  - Z = -6.8  The forge: puddling furnace, Nasmyth steam hammer, rolling mill, chain, anchor, smiths.
  - Right: the yard, with a gantry crane loading a dray.
"""

from __future__ import annotations

import math
import pathlib
import sys

_BLENDER_DIR = str(pathlib.Path(__file__).resolve().parent.parent)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy

import coords
import engraving_style as es
from district_cutaways import _arch_kit as ak
from victorian_kit import Kit

COLL_NAME = "LDN_Cutaway_Ch11"

# Glowing metal: (colour, emission strength)
HOT = {"whitehot": ("#FFF0BE", 5.0), "hot": ("#F59A3C", 2.6), "cherry": ("#D9532B", 1.3)}


class PlateKit(Kit):
    """`Kit` plus the few solids and people that the foundry and the citadel need."""

    def finish(self) -> None:
        for (mat, smooth), bm in list(self._bms.items()):
            if mat in HOT and len(bm.verts):
                hex_str, power = HOT[mat]
                rgb = es.hex_to_linear_rgb(hex_str)
                m = es.make_engraved_material(f"Kit_{mat}", rgb, hatch_scale=28.0, emission_rgb=rgb, emission_strength=power, hatch_strength=0.05)
                ak.new_mesh_obj(f"{self.prefix}_{mat}", bm, self.coll, m, smooth=smooth)
                del self._bms[(mat, smooth)]
        super().finish()

    def prism(self, mat, pts, d0, d1, plane="XZ") -> None:
        """Polygon `pts` extruded from `d0` to `d1`: along Y for XZ outlines, along X for YZ, along Z for XY."""
        bm = self.bm(mat)
        at = {"XZ": lambda a, b, d: (a, d, b), "YZ": lambda a, b, d: (d, a, b), "XY": lambda a, b, d: (a, b, d)}[plane]
        lo = [bm.verts.new(at(a, b, d0)) for a, b in pts]
        hi = [bm.verts.new(at(a, b, d1)) for a, b in pts]
        bm.faces.new(lo)
        bm.faces.new(list(reversed(hi)))
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((lo[i], hi[i], hi[j], lo[j]))

    def sweep(self, mat, x, y, z, loop, a0=0.0, a1=360.0, segs=24, smooth=False) -> None:
        """Closed `(radius, height)` outline swept round a vertical axis from angle `a0` to `a1`, ends capped."""
        bm = self.bm(mat, smooth)
        full = abs(a1 - a0) >= 359.9
        n = segs if full else segs + 1
        rings = []
        for i in range(n):
            a = math.radians(a0 + (a1 - a0) * i / segs)
            rings.append([bm.verts.new((x + math.cos(a) * max(r, 1e-3), y + math.sin(a) * max(r, 1e-3), z + h)) for r, h in loop])
        m = len(loop)
        for i in range(segs):
            p, q = rings[i], rings[(i + 1) % n]
            for j in range(m):
                k = (j + 1) % m
                bm.faces.new((p[j], q[j], q[k], p[k]))
        if not full:
            bm.faces.new(rings[0])
            bm.faces.new(list(reversed(rings[-1])))

    def ring(self, mat, x, y, z, r, t, axis="Y", segs=16, sx=1.0, sz=1.0, tilt=0.0) -> None:
        """Round bar bent into a ring: chain links, hoops, anchor rings. `tilt` turns it about Z, in degrees."""
        ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        pts = []
        for i in range(segs + 1):
            a = 2 * math.pi * i / segs
            u, v = math.cos(a) * r * sx, math.sin(a) * r * sz
            p = {"Y": (u, 0.0, v), "X": (0.0, u, v), "Z": (u, v, 0.0)}[axis]
            pts.append((x + p[0] * ct - p[1] * st, y + p[0] * st + p[1] * ct, z + p[2]))
        self.tube(mat, pts, t, segs=6, joints=False)

    def kneeler(self, x, y, z, face, **kw) -> None:
        """Someone kneeling on a floor slab: the shins of the sitting figure disappear into it."""
        self.worker(x, y, z - 0.29, face=face, pose="sit", **kw)

    def rivets(self, mat, pts, r=0.022) -> None:
        for p in pts:
            self.ball(mat, *p, r, detail=1, smooth=False)

    def light(self, x, y, z, watts, color=(1.0, 0.52, 0.20), r=0.25) -> None:
        data = bpy.data.lights.new(f"{self.prefix}_Glow", type="POINT")
        data.energy, data.color, data.shadow_soft_size = watts, color, r
        obj = bpy.data.objects.new(f"{self.prefix}_Glow", data)
        obj.location = (x, y, z)
        self.coll.objects.link(obj)


# ---- the building -----------------------------------------------------------------------------------------------
FRONT, BACK = -2.10, 2.20
SHAFT_X = -5.18  # floors stop here in front of the lift shaft
WALLS = {0: "#EADFC6", 1: "#8A5544", 2: "#AD8B76"}
FLOORS = {0: "oak", 1: "#5D4D40", 2: "#8A8175"}
CAST = "#5F5650"
GREY = "#6B5F55"


def _jack_arch_floor(k: PlateKit, z: float, top: str) -> None:
    """Fireproof floor: brick jack arches between wrought-iron joists, cut through at the front."""
    st = coords.SLAB_THICKNESS
    mid, wide = (SHAFT_X + 5.6) / 2, 5.6 - SHAFT_X
    k.box(top, mid, (FRONT + 2.3) / 2, z - 0.04, wide, 2.3 - FRONT, 0.08)
    k.box(top, -5.40, 0.85, z - 0.04, 0.50, 2.9, 0.08)
    n = 9
    w = (5.5 - SHAFT_X) / n
    for i in range(n):
        a, b = SHAFT_X + i * w + 0.05, SHAFT_X + (i + 1) * w - 0.05
        curve = [(a + (b - a) * j / 8, z - st + 0.05 + 0.15 * math.sin(math.pi * j / 8)) for j in range(9)]
        outer = [(px, pz + 0.075) for px, pz in curve]
        k.prism("terracotta", curve + outer[::-1], FRONT + 0.02, 2.25)
        k.prism("cream", outer + [(b, z - 0.08), (a, z - 0.08)], FRONT + 0.05, 2.25)
    for i in range(n + 1):
        x = SHAFT_X + i * w
        k.box("iron", x, 0.05, z - st / 2 - 0.04, 0.045, 4.4, st - 0.08)
        for dz in (-0.10, -st + 0.02):
            k.box("iron", x, FRONT + 0.06, z + dz, 0.20, 0.22, 0.045)
    k.box("iron", mid, FRONT - 0.03, z - 0.045, wide, 0.07, 0.10)
    k.rivets("brass", [(SHAFT_X + 0.3 + 0.59 * i, FRONT - 0.075, z - 0.045) for i in range(18)], 0.02)


def _shell(k: PlateKit) -> None:
    for i, z in enumerate(coords.FLOOR_ZS):
        top = 2.72 if i == 0 else z + 3.32
        wall, mid, h = WALLS[i], (z + (2.72 if i == 0 else z + 3.32)) / 2 - 0.04, top - z + 0.08
        k.box(wall, 0.0, BACK + 0.13, mid, 11.6, 0.26, h)
        k.box(wall, -5.60, 0.80, mid, 0.40, 2.86, h)
        k.box("redbrick" if i < 2 else "crypt", 5.60, 0.10, mid, 0.40, 4.36, h)
        _jack_arch_floor(k, z, FLOORS[i])
        # Cast-iron columns with brackets down the back wall
        ch = top - z
        for x in (-4.85, -2.4, 0.0, 2.4, 4.85):
            k.lathe("iron", x, 2.06, z, [(0.15, 0), (0.15, 0.10), (0.085, 0.18), (0.07, ch - 0.55), (0.12, ch - 0.46), (0.12, ch - 0.36), (0.07, ch - 0.3), (0.07, ch)], segs=12)
    # Built-up stanchion on the cut edge of the right wall, laced and riveted
    for dx in (-0.16, 0.16):
        k.box("iron", 5.60 + dx, FRONT - 0.06, -2.2, 0.07, 0.12, 9.9)
    z, s = coords.Z2 - coords.SLAB_THICKNESS + 0.1, 1
    while z < 2.5:
        k.beam("iron", (5.60 - 0.15 * s, FRONT - 0.08, z), (5.60 + 0.15 * s, FRONT - 0.08, z + 0.34), 0.045, 0.03)
        z, s = z + 0.34, -s
    k.box("redbrick", 5.94, 0.10, -3.60, 0.26, 4.5, 7.1)
    # Foundation of battered brick on a stone footing
    k.box("crypt", 0.0, 0.10, -7.18, 11.9, 4.6, 0.12)
    k.box("limestone", -0.1, 0.05, -7.27, 12.3, 4.75, 0.10, bevel=0.02)
    for z in (0.9, 2.35):
        k.wheel("iron", 5.82, -0.9, z, 0.16, t=0.04, spokes=4, axis="X")


def _roof(k: PlateKit) -> None:
    """Wide trussed roof, its gable cut open towards the viewer, with a louvred monitor and two cupola stacks."""
    ze, zr, xr = 2.72, 3.66, 1.65
    pitch = [(-5.95, ze), (-xr, zr), (xr, zr), (5.95, ze)]
    slopes = (pitch[0:2], pitch[2:4])
    # Gable wall behind the truss, with a great fan light
    k.prism(WALLS[0], [(-5.8, ze - 0.02), pitch[1], pitch[2], (5.8, ze - 0.02)], BACK + 0.02, BACK + 0.26)
    cz, rx, rz = 1.98, 3.05, 1.42
    k.prism("glass", [(math.cos(math.pi * i / 24) * rx, cz + math.sin(math.pi * i / 24) * rz) for i in range(25)], BACK - 0.02, BACK + 0.03)
    ak.add_arch_ring(k.bm("redbrick"), 0, BACK - 0.03, cz, rx, rz, 0.16, 0.10, segs=24)
    k.box("limestone", 0, BACK - 0.05, cz - 0.05, 6.4, 0.16, 0.10)
    for i in range(1, 12):
        a = math.pi * i / 12
        k.beam("iron", (math.cos(a) * 0.7, BACK - 0.05, cz + math.sin(a) * 0.33), (math.cos(a) * rx, BACK - 0.05, cz + math.sin(a) * rz), 0.045)
    for f in (0.23, 0.62):
        ak.add_arch_ring(k.bm("iron"), 0, BACK - 0.05, cz, rx * f, rz * f, 0.045, 0.05, segs=20)
    # Slates with lead rolls
    for (xa, za), (xb, zb) in slopes:
        k.prism("slate", [(xa, za), (xb, zb), (xb, zb + 0.13), (xa, za + 0.13)], FRONT - 0.18, BACK + 0.4)
        for j in range(1, 6):
            t = j / 6
            k.box("lead", xa + (xb - xa) * t, 0.15, za + (zb - za) * t + 0.135, 0.05, 4.95, 0.03)
    # Section trusses at the front: tie, rafters, king rods and struts
    height = lambda x: zr if abs(x) <= xr else ze + (5.95 - abs(x)) * (zr - ze) / (5.95 - xr)
    nodes = [-4.5, -3.1, 3.1, 4.5]
    y = FRONT - 0.05
    k.box("iron", 0, y, ze - 0.01, 11.7, 0.08, 0.07)
    for (xa, za), (xb, zb) in (*slopes, pitch[1:3]):
        k.beam("iron", (xa, y, za), (xb, y, zb), 0.09, 0.10)
    for x in nodes:
        k.beam("iron", (x, y, ze), (x, y, height(x)), 0.05)
    for s in (-1, 1):
        k.beam("iron", (s * 4.5, y, ze), (s * 3.1, y, height(3.1)), 0.045)
    # Monitor with louvres, open for the fumes
    for x in (-xr, xr):
        k.box("iron", x, 0.1, zr + 0.33, 0.10, 4.5, 0.58)
    for i in range(5):
        k.box("timber", 0, FRONT + 0.06, zr + 0.17 + i * 0.095, 2 * xr - 0.1, 0.12, 0.03, rot=(math.radians(28), 0, 0))
    for x in (-0.8, 0.0, 0.8):
        k.box("iron", x, FRONT - 0.02, zr + 0.34, 0.06, 0.06, 0.52)
    for s in (-1, 1):
        k.prism("slate", [(s * (xr + 0.22), zr + 0.60), (0, zr + 0.94), (0, zr + 1.05), (s * (xr + 0.22), zr + 0.71)], FRONT - 0.16, BACK + 0.4)
        k.beam("iron", (s * (xr + 0.2), FRONT - 0.18, zr + 0.62), (0, FRONT - 0.18, zr + 0.97), 0.07)
    k.gear("brass", 0, FRONT - 0.20, zr + 0.76, 0.12, 0.05, teeth=10, spokes=5)
    k.sign("WESTMINSTER IRON FOUNDRY", 0, FRONT - 0.14, 3.36, 6.0, h=0.46, board="#7A2E24", ink="#FBF0D2", size=0.40)
    # Cupola stacks alight
    for x, zt, r in ((-3.75, 4.20, 0.38), (3.75, 4.36, 0.42)):
        y = 1.2
        k.lathe("redbrick", x, y, 2.7, [(r * 1.25, 0), (r * 1.18, 0.55), (r, 0.60), (r * 0.86, zt - 2.95), (r * 1.08, zt - 2.86), (r * 1.08, zt - 2.72), (r * 0.9, zt - 2.70)], segs=16)
        for h in (0.75, 1.0):
            k.cyl("iron", x, y, 2.7 + h, r * 1.02, r * 1.01, 0.05, segs=16)
        k.lathe("hot", x, y, zt - 0.04, [(r * 0.72, 0), (r * 0.62, 0.10), (r * 0.30, 0.26), (0.02, 0.42)], segs=9)
        k.lathe("whitehot", x - 0.06, y - 0.12, zt - 0.02, [(r * 0.42, 0), (r * 0.30, 0.12), (0.01, 0.26)], segs=7)
        k.smoke(x + 0.12, y + 0.1, zt + 0.12, s=0.36, puffs=10, drift=(2.1, 0.1), mat="darksmoke")
        k.light(x, y - 0.6, zt + 0.35, 14)


# ---- Z = 0: pattern shop and drawing office -----------------------------------------------------------------------
def _wheel_drawing(k: PlateKit, at, w, h) -> None:
    """Ink a spur wheel in plan and section; `at(u, v)` maps sheet metres from the centre to space."""
    line = lambda a, b, m="indigo", t=0.014: k.beam(m, at(*a), at(*b), t)
    corners = [(-w, -h), (w, -h), (w, h), (-w, h)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        line(a, b, "charcoal", 0.010)
    on = lambda r, a: (math.cos(a) * r - 0.2, math.sin(a) * r)
    for r in (0.07, 0.20, 0.25):
        for i in range(18):
            line(on(r, math.pi * i / 9), on(r, math.pi * (i + 1) / 9))
    for i in range(6):
        line(on(0.07, math.pi * i / 3), on(0.20, math.pi * i / 3))
    for x in (0.22, 0.32, 0.42):
        line((x, -0.25), (x, 0.25), "madder")
    for v in (-0.25, 0.25):
        line((0.22, v), (0.42, v), "madder")


def _pattern_floor(k: PlateKit) -> None:
    z = coords.Z0
    for i in range(5):
        k.box("oak" if i % 2 else "#B08D60", 0.2, FRONT + 0.43 + i * 0.86, z + 0.003, 10.75, 0.86, 0.008)
    k.light(-3.0, -0.6, z + 2.45, 60, color=(1.0, 0.94, 0.82), r=0.7)
    k.light(2.6, -0.6, z + 2.45, 60, color=(1.0, 0.94, 0.82), r=0.7)

    # 0. Chief draughtsman's great board and pigeonholes of rolled drawings
    bx, by, bz, tilt = -3.55, 1.45, 1.13, math.radians(62)
    cu, su = math.cos(tilt), math.sin(tilt)
    on = lambda u, v, off=0.0: (bx + u, by + v * cu - off * su, bz + v * su + off * cu)
    k.box("mahogany", bx, by, bz, 1.62, 1.05, 0.05, rot=(tilt, 0, 0))
    k.box("paper", *on(0, 0.02, 0.035), 1.44, 0.86, 0.012, rot=(tilt, 0, 0))
    _wheel_drawing(k, lambda u, v: on(u, v + 0.02, 0.05), 0.68, 0.39)
    k.box("oak", *on(0.12, -0.36, 0.06), 1.5, 0.05, 0.03, rot=(tilt, 0, 0))
    for s in (-1, 1):
        k.beam("timber", (bx + s * 0.62, by + 0.35, z), (bx + s * 0.62, by, bz), 0.08)
        k.beam("timber", (bx + s * 0.62, by - 0.30, z), (bx + s * 0.62, by + 0.05, bz - 0.1), 0.08)
    k.worker(-4.52, 0.98, z, face=12, pose="work", coat="charcoal", hat="none")
    k.worker(-2.52, 0.92, z, face=150, pose="stand", coat="plum", hat="topper", holds="paper")
    k.box("umber", -4.75, 2.05, z + 1.30, 0.90, 0.24, 0.62)
    for r in range(3):
        for c in range(4):
            k.cyl("paper" if (r + c) % 3 else "linen", -5.06 + c * 0.205, 1.96, z + 1.10 + r * 0.20, 0.075, 0.075, 0.20, segs=10, axis="Y")

    # 7. Two tracers at a double desk
    for s in (-1, 1):
        a = math.radians(24 * s)
        k.box("oak", -3.6 + s * 0.27, -0.95, z + 0.70, 0.56, 0.86, 0.04, rot=(0, a, 0))
        k.box("paper", -3.6 + s * 0.27, -0.97, z + 0.728, 0.42, 0.64, 0.012, rot=(0, a, 0))
        k.box("timber", -3.6 + s * 0.50, -0.95, z + 0.28, 0.06, 0.80, 0.56)
        k.box("mahogany", -3.6 + s * 0.98, -0.95, z + 0.40, 0.32, 0.36, 0.05)
        for dx in (-0.12, 0.12):
            k.box("mahogany", -3.6 + s * 0.98 + dx, -1.08, z + 0.20, 0.04, 0.04, 0.40)
    k.box("umber", -3.6, -0.95, z + 0.40, 0.14, 0.84, 0.78)
    k.lathe("brass", -3.6, -0.95, z + 0.79, [(0.07, 0), (0.03, 0.03), (0.02, 0.14)], segs=10)
    k.lathe("glow", -3.6, -0.95, z + 0.92, [(0.05, 0), (0.07, 0.06), (0.03, 0.15)], segs=10)
    k.worker(-4.60, -0.95, z, face=0, pose="sit", coat="indigo", hat="none")
    k.worker(-2.60, -0.95, z, face=180, pose="sit", coat="madder", hat="bonnet")

    # 6. Full-size lofting in chalk on the black boards, propped up so that the draughtsmen can reach it
    tilt = math.radians(27)
    ct, st = math.cos(tilt), math.sin(tilt)
    on = lambda u, v, off=0.0: (-1.12 + u, -1.05 + v * ct - off * st, z + 0.42 + v * st + off * ct)
    k.box("coal", *on(0, 0), 2.10, 1.60, 0.06, rot=(tilt, 0, 0))
    for u in (-0.98, 0.98):
        k.beam("timber", on(u, 0.70, -0.04), (on(u, 0.70)[0], on(u, 0.70)[1], z), 0.07)
    chalk = lambda a, b, m="paper": k.beam(m, on(*a, 0.04), on(*b, 0.04), 0.050, 0.02)
    pol = lambda r, a: (math.cos(a) * r - 0.15, math.sin(a) * r)
    for r, n in ((0.18, 10), (0.52, 20)):
        for i in range(n):
            chalk(pol(r, 2 * math.pi * i / n), pol(r, 2 * math.pi * (i + 1) / n))
    for i in range(12):
        a = math.pi * i / 6
        chalk(pol(0.52, a - 0.13), pol(0.68, a - 0.07))
        chalk(pol(0.68, a - 0.07), pol(0.68, a + 0.07))
        chalk(pol(0.68, a + 0.07), pol(0.52, a + 0.13))
    for i in range(4):
        chalk(pol(0.18, math.pi * (0.25 + i / 2)), pol(0.52, math.pi * (0.25 + i / 2)))
    chalk((0.64, -0.66), (0.64, 0.66), "rose")
    chalk((0.90, -0.40), (0.90, 0.40), "rose")
    chalk((0.64, 0.66), (0.90, 0.40), "rose")
    chalk((0.64, -0.66), (0.90, -0.40), "rose")
    k.worker(-2.40, -1.10, z, face=8, pose="work", coat="moss", hat="cap")
    k.beam("oak", (-2.05, -1.18, z + 0.84), on(-0.15, 0.0, 0.10), 0.05)
    k.worker(0.22, -0.72, z, face=192, pose="work", coat="umber", hat="bowler", apron="linen")

    # 1. Bandsaw: two great wheels in a green cast frame, blade through the table
    sx, sy = -1.45, 1.35
    k.prism("moss", [(sx - 0.62, z), (sx + 0.02, z), (sx - 0.10, z + 0.12), (sx - 0.34, z + 0.45), (sx - 0.40, z + 1.10), (sx - 0.28, z + 1.55), (sx + 0.05, z + 1.72), (sx + 0.05, z + 1.92), (sx - 0.42, z + 1.80), (sx - 0.66, z + 1.35), (sx - 0.66, z + 0.40)], sy - 0.10, sy + 0.12)
    for h in (0.40, 1.60):
        k.wheel("iron", sx + 0.05, sy - 0.16, z + h, 0.36, t=0.07, spokes=6)
        k.cyl("brass", sx + 0.05, sy - 0.22, z + h, 0.06, 0.06, 0.10, segs=10, axis="Y")
    for s in (-1, 1):
        k.box("limestone", sx + 0.05 + s * 0.365, sy - 0.16, z + 1.0, 0.012, 0.05, 1.2)
    k.box("iron", sx + 0.38, sy - 0.16, z + 0.86, 0.74, 0.62, 0.05)
    k.box("iron", sx + 0.25, sy - 0.10, z + 0.43, 0.10, 0.12, 0.84)
    k.prism("oak", [(sx + 0.20, sy - 0.42), (sx + 1.35, sy - 0.40), (sx + 1.35, sy - 0.02), (sx + 0.75, sy + 0.05), (sx + 0.42, sy - 0.08)], z + 0.89, z + 0.96, plane="XY")
    k.worker(-0.05, 1.05, z, face=176, pose="push", coat="weld", hat="cap", apron="umber")

    # 2. The great wheel: a wooden spur gear pattern being cleaned up by two carvers
    gx, gy, gz = 1.35, 1.50, z + 1.17
    k.gear("#A8672E", gx, gy, gz, 1.02, 0.24, teeth=20, spokes=6)
    k.cyl("madder", gx, gy - 0.20, gz, 0.20, 0.20, 0.20, segs=18, axis="Y")
    k.cyl("coal", gx, gy - 0.31, gz, 0.09, 0.09, 0.02, segs=14, axis="Y")
    for s in (-1, 1):
        k.prism("timber", [(gx + s * 0.95, z), (gx + s * 0.72, z), (gx + s * 0.40, z + 0.30), (gx + s * 0.95, z + 0.42)], gy - 0.30, gy + 0.18)
    k.worker(0.42, 0.72, z, face=52, pose="reach", coat="indigo", hat="cap", apron="linen", holds="hammer")
    k.worker(2.28, 0.72, z, face=128, pose="work", coat="madder", hat="cap", apron="linen", holds="hammer")

    # 3. Pattern lathe turning a baluster, driven from the shaft
    lx, ly, lh = 3.75, 1.35, z + 0.88
    k.box("timber", lx, ly, z + 0.55, 2.05, 0.30, 0.12)
    for x in (lx - 0.85, lx + 0.85):
        k.box("timber", x, ly, z + 0.26, 0.14, 0.42, 0.52)
    k.box("teal", lx - 0.80, ly, z + 0.80, 0.30, 0.28, 0.42, bevel=0.03)
    k.box("teal", lx + 0.84, ly, z + 0.77, 0.18, 0.22, 0.34, bevel=0.02)
    k.wheel("brass", lx + 1.02, ly, lh, 0.13, t=0.04, spokes=5, axis="X")
    prof = [(-0.62, 0.09), (-0.52, 0.17), (-0.44, 0.09), (-0.30, 0.10), (-0.10, 0.20), (0.10, 0.22), (0.28, 0.12), (0.40, 0.08), (0.46, 0.15), (0.54, 0.15), (0.60, 0.08), (0.70, 0.08)]
    for (xa, ra), (xb, rb) in zip(prof, prof[1:]):
        k.cyl("oak", lx + (xa + xb) / 2, ly, lh, ra, rb, xb - xa, segs=14, axis="X")
    k.box("iron", lx + 0.1, ly - 0.26, lh - 0.12, 0.80, 0.06, 0.05)
    k.worker(lx + 0.30, ly - 0.72, z, face=100, pose="work", coat="slateblue", hat="cap")
    k.lineshaft(-2.3, 5.2, 1.55, z + 2.36, drops=[(-1.40, 1.45, z + 1.60), (lx - 0.80, ly, lh)], hangers=4, pulley=0.22)

    # 4. Varnishing: red for cores, black for bodies, yellow for faces
    k.bench(3.75, -1.0, z, w=1.75, d=0.62, h=0.50)
    for i, m in enumerate(("madder", "coal", "weld")):
        k.cyl("iron", 3.10 + i * 0.17, -1.17, z + 0.60, 0.06, 0.07, 0.13, segs=10)
        k.cyl(m, 3.10 + i * 0.17, -1.17, z + 0.667, 0.055, 0.055, 0.01, segs=10)
    k.gear("madder", 3.82, -0.92, z + 0.80, 0.22, 0.09, teeth=12, spokes=4)
    k.lathe("coal", 4.26, -1.0, z + 0.54, [(0.13, 0), (0.05, 0.06), (0.09, 0.22), (0.05, 0.36), (0.11, 0.42)], segs=12)
    k.text("VR", 4.46, -1.22, z + 0.72, size=0.30, mat="weld", depth=0.05)
    k.worker(4.90, -0.88, z, face=196, pose="work", coat="teal", skirt=True, hat="bonnet", apron="cream")
    k.worker(2.72, -0.86, z, face=350, pose="work", coat="umber", hat="cap", apron="linen")

    # 5. Carving the flutes of a bandstand column on trestles
    for x in (0.55, 1.75):
        for s in (-1, 1):
            k.beam("timber", (x, -0.95 + s * 0.30, z), (x, -0.95, z + 0.46), 0.06)
        k.box("timber", x, -0.95, z + 0.45, 0.09, 0.56, 0.07)
    k.cyl("oak", 1.15, -0.95, z + 0.61, 0.15, 0.15, 1.75, segs=16, axis="X")
    for i in range(7):
        a = math.radians(15 + i * 25)
        k.cyl("rope", 1.15, -0.95 - math.cos(a) * 0.15, z + 0.61 + math.sin(a) * 0.15, 0.022, 0.022, 1.45, segs=6, axis="X")
    for x in (0.36, 0.46, 1.86, 1.96):
        k.cyl("oak", x, -0.95, z + 0.61, 0.21, 0.21, 0.06, segs=16, axis="X")
    k.worker(1.02, -0.38, z, face=275, pose="work", coat="rose", hat="cap", apron="linen", holds="hammer")
    k.heap("rope", 1.35, -1.45, z, r=0.30, h=0.10, n=10)

    # Patterns hung on every wall
    y = BACK - 0.06
    gears = [(-2.05, 1.62, 0.24, "madder"), (2.95, 1.66, 0.25, "#A8672E"), (4.10, 1.66, 0.24, "madder")]
    wheels = [(-0.28, 1.66, 0.24, "weld"), (3.55, 1.70, 0.20, "coal"), (4.62, 1.68, 0.18, "weld")]
    for x, h, r, m in gears:
        k.gear(m, x, y - 0.06, z + h, r, teeth=10, spokes=5)
    for x, h, r, m in wheels:
        k.wheel(m, x, y - 0.06, z + h, r, spokes=5)
    for i, x in enumerate((2.62, 2.80, 2.98)):
        k.box("oak" if i % 2 else "tan", x, y - 0.08 - 0.06 * i, z + 0.70, 0.13, 0.05, 1.40, rot=(math.radians(-4), 0, 0))
    k.box("umber", 4.0, y, z + 1.18, 2.3, 0.04, 0.05)
    for i in range(6):
        x, low = 2.98 + i * 0.37, z + 0.92
        k.prism("oak" if i % 2 else "madder", [(x, z + 1.15), (x + 0.22, z + 1.15), (x + 0.16, low), (x + 0.06, low)], y - 0.08, y - 0.02)


# ---- Z = -3.4: moulding and casting floor ------------------------------------------------------------------------
SAND = "#7A6350"


def _flask(k: PlateKit, x, y, z, w, d, h, gate="") -> None:
    """Iron moulding box with ribs, lugs and rammed sand; `gate` is what stands in its pouring hole."""
    k.box("iron", x, y, z + h / 2, w, d, h)
    n = max(2, int(w / 0.22))
    for i in range(n + 1):
        k.box(GREY, x - w / 2 + w * i / n, y, z + h / 2, 0.03, d + 0.05, h)
    k.box(SAND, x, y, z + h, w - 0.09, d - 0.09, 0.02)
    for s in (-1, 1):
        k.box("iron", x + s * (w / 2 + 0.05), y, z + h * 0.6, 0.12, 0.10, 0.06)
    if gate:
        k.cyl("clay", x, y, z + h + 0.025, 0.075, 0.055, 0.05, segs=10)
        k.cyl(gate, x, y, z + h + 0.053, 0.045, 0.045, 0.01, segs=10)


def _rammer(k: PlateKit, x, y, z, face, coat) -> None:
    k.worker(x, y, z, face=face, pose="work", coat=coat, hat="cap", apron="umber")
    a = math.radians(face)
    hx, hy = x + math.cos(a) * 0.36, y + math.sin(a) * 0.36
    k.beam("timber", (hx, hy, z + 0.42), (hx, hy, z + 1.22), 0.035)
    k.cyl("iron", hx, hy, z + 0.44, 0.075, 0.06, 0.12, segs=10)


def _casting_floor(k: PlateKit) -> None:
    z = coords.Z1
    for x, y, r in ((-2.4, 0.2, 0.42), (2.3, 0.05, 0.36), (0.1, -0.45, 0.30), (4.9, 0.3, 0.32), (-4.8, 1.6, 0.4)):
        k.lathe(SAND, x, y, z - 0.01, [(r, 0), (r * 0.7, 0.09), (r * 0.2, 0.17)], segs=12)

    # 0. Sand mill: edge runners in an iron pan
    mx, my = -3.6, 1.25
    k.cyl("iron", mx, my, z + 0.17, 0.52, 0.62, 0.34, segs=20)
    k.cyl("iron", mx, my, z + 0.43, 0.80, 0.80, 0.20, segs=22)
    k.cyl(SAND, mx, my, z + 0.535, 0.74, 0.74, 0.02, segs=22)
    k.cyl("iron", mx, my, z + 1.15, 0.055, 0.055, 1.5, segs=10)
    for s in (-1, 1):
        k.cyl("slateblue", mx + s * 0.44, my, z + 0.90, 0.37, 0.37, 0.24, segs=22, axis="X")
        k.cyl("iron", mx + s * 0.58, my, z + 0.90, 0.12, 0.12, 0.06, segs=12, axis="X")
    k.beam("iron", (mx - 0.62, my, z + 0.90), (mx + 0.62, my, z + 0.90), 0.07)
    k.gear("brass", mx, my, z + 1.72, 0.34, 0.09, teeth=18, spokes=5, axis="Z")
    k.gear("brass", mx + 0.42, my, z + 1.86, 0.18, 0.08, teeth=11, spokes=4, axis="X")
    k.cyl("iron", mx + 0.95, my, z + 1.86, 0.045, 0.045, 1.0, segs=8, axis="X")
    k.box("iron", mx + 1.2, 1.7, z + 1.86, 0.10, 1.0, 0.12)
    k.lathe(SAND, -4.75, 0.75, z, [(0.42, 0), (0.30, 0.22), (0.08, 0.44)], segs=12)
    k.worker(-4.62, 0.32, z, face=42, pose="work", coat="indigo", hat="cap")
    k.beam("timber", (-4.45, 0.48, z + 0.62), (-4.05, 0.82, z + 0.72), 0.035)
    k.box("iron", -3.98, 0.88, z + 0.74, 0.20, 0.16, 0.03, rot=(0, 0.2, 0.7))

    # 1. The cupola, tapped: iron runs down the launder into the bogie ladle
    cx, cy = -1.25, 1.42
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl("iron", cx + sx * 0.44, cy + sy * 0.40, z + 0.19, 0.06, 0.08, 0.38, segs=8)
    k.cyl("iron", cx, cy, z + 0.41, 0.72, 0.72, 0.08, segs=24)
    k.lathe(CAST, cx, cy, z + 0.45, [(0.64, 0), (0.64, 1.75), (0.56, 1.95), (0.56, 2.60)], segs=24)
    around = lambda a, r: (cx + math.cos(math.radians(a)) * r, cy + math.sin(math.radians(a)) * r)
    for h in (0.50, 1.28, 1.66, 2.12):
        k.cyl("iron", cx, cy, z + h, 0.67, 0.67, 0.06, segs=24)
        k.rivets("brass", [(*around(a, 0.68), z + h) for a in range(-170, 0, 17)], 0.018)
    k.cyl("copper", cx, cy, z + 1.03, 0.80, 0.80, 0.20, segs=24)
    for a in (-150, -120, -60, -30):
        k.cyl("brass", *around(a, 0.82), z + 1.03, 0.05, 0.05, 0.12, segs=8, axis="Y")
    k.tube("copper", [(cx - 0.70, cy + 0.25, z + 1.03), (cx - 0.98, cy + 0.45, z + 1.03), (cx - 0.98, cy + 0.45, z + 2.4)], 0.12, segs=12)
    k.box("terracotta", cx, cy - 0.60, z + 0.66, 0.46, 0.20, 0.36, bevel=0.02)
    k.cyl("whitehot", cx, cy - 0.71, z + 0.64, 0.10, 0.10, 0.02, segs=14, axis="Y")
    k.beam("terracotta", (cx, cy - 0.66, z + 0.55), (cx + 0.34, cy - 1.20, z + 0.45), 0.24, 0.07)
    k.beam("whitehot", (cx, cy - 0.70, z + 0.60), (cx + 0.35, cy - 1.22, z + 0.50), 0.10, 0.04)
    lx, ly = cx + 0.40, cy - 1.30
    k.beam("whitehot", (lx - 0.03, ly + 0.05, z + 0.51), (lx, ly, z + 0.32), 0.07)
    k.lathe("iron", lx, ly, z + 0.10, [(0.18, 0), (0.24, 0.05), (0.27, 0.34), (0.24, 0.34), (0.23, 0.29)], segs=16)
    k.cyl("whitehot", lx, ly, z + 0.415, 0.225, 0.225, 0.02, segs=16)
    for s in (-1, 1):
        k.wheel("iron", lx + s * 0.18, ly - 0.24, z + 0.09, 0.09, t=0.04, spokes=5)
    k.worker(-2.10, 0.55, z, face=25, pose="work", coat="madder", hat="cap", apron="tan")
    k.beam("iron", (-1.78, 0.68, z + 0.86), (cx - 0.02, cy - 0.76, z + 0.66), 0.035)

    # 2. The crane ladle pouring a column: the hero of the floor
    girder_y, px = 0.62, 0.78
    for dy in (-0.16, 0.16):
        k.box("slateblue", 0.12, girder_y + dy, z + 2.30, 10.3, 0.06, 0.26)
        for h in (2.42, 2.18):
            k.box("iron", 0.12, girder_y + dy, z + h, 10.3, 0.14, 0.04)
    k.rivets("brass", [(-4.6 + i * 0.6, girder_y - 0.20, z + 2.30) for i in range(17)], 0.025)
    k.box("iron", px, girder_y, z + 2.10, 0.62, 0.50, 0.18, bevel=0.01)
    k.gear("brass", px + 0.12, girder_y - 0.28, z + 2.12, 0.20, 0.05, teeth=16, spokes=5)
    k.gear("brass", px - 0.20, girder_y - 0.28, z + 2.06, 0.11, 0.05, teeth=10, spokes=4)
    for s in (-1, 1):
        k.beam("iron", (px, girder_y + s * 0.10, z + 2.0), (px, girder_y + s * 0.36, z + 1.70), 0.035)
        k.beam("iron", (px, girder_y + s * 0.40, z + 1.72), (px, girder_y + s * 0.40, z + 1.20), 0.06, 0.03)
    k.box("iron", px, girder_y, z + 1.72, 0.09, 0.90, 0.08)
    # Ladle tipped to the right about its trunnions
    t = math.radians(48)
    ct, st = math.cos(t), math.sin(t)
    tip = lambda a, b: (px + a * ct + b * st, girder_y, z + 1.22 - a * st + b * ct)
    k.cyl(CAST, *tip(0, -0.05), 0.27, 0.37, 0.56, segs=20, rot=(0, t, 0))
    for b in (-0.18, 0.08):
        r = 0.31 + 0.10 * (b + 0.33)
        k.cyl("iron", *tip(0, b), r, r + 0.02, 0.05, segs=20, rot=(0, t, 0))
    k.cyl("whitehot", *tip(0.0, 0.235), 0.335, 0.335, 0.02, segs=20, rot=(0, t, 0))
    k.cyl("iron", px, girder_y, z + 1.20, 0.05, 0.05, 0.94, segs=10, axis="Y")
    lip = tip(0.36, 0.24)
    gate = (lip[0] + 0.17, 0.80, z + 0.80)
    k.tube("whitehot", [lip, (lip[0] + 0.10, 0.68, lip[2] - 0.04), (lip[0] + 0.15, 0.76, lip[2] - 0.20), gate], 0.045, segs=10)
    # The mould: three flasks clamped upright in the pit, venting burning gas
    for i in range(3):
        _flask(k, gate[0] + 0.32, 1.05, z + i * 0.25, 1.15, 0.86, 0.235)
    k.box("clay", gate[0], 0.80, z + 0.79, 0.30, 0.26, 0.10, bevel=0.02)
    k.box("whitehot", gate[0], 0.80, z + 0.842, 0.20, 0.17, 0.01)
    for dx, dy in ((0.35, 0.15), (0.62, 0.25), (0.20, 0.36)):
        k.cyl("clay", gate[0] + dx, 0.85 + dy, z + 0.78, 0.07, 0.06, 0.08, segs=10)
        k.lathe("hot", gate[0] + dx, 0.85 + dy, z + 0.82, [(0.03, 0), (0.045, 0.07), (0.005, 0.24)], segs=7)
    for _ in range(26):
        a, d = k.rng.uniform(-0.4, 3.4), k.rng.uniform(0.12, 0.62)
        k.ball("whitehot", gate[0] + math.cos(a) * d, 0.70 - k.rng.uniform(0, 0.3), z + 0.84 + abs(math.sin(a)) * d * 0.9, k.rng.uniform(0.012, 0.026), detail=1, smooth=False)
    k.worker(0.02, 0.42, z, face=18, pose="reach", coat="umber", hat="cap", apron="tan")
    k.wheel("crimson", 0.36, girder_y - 0.40, z + 1.34, 0.20, t=0.03, spokes=5)
    k.worker(2.42, 0.62, z, face=165, pose="work", coat="slateblue", hat="bowler")
    k.beam("iron", (2.08, 0.72, z + 0.84), (gate[0] + 0.12, 0.80, z + 0.90), 0.03)

    # 3. Finished work: lamp post, bandstand column and urn, passed by the Board of Works
    k.box("timber", 3.95, 1.45, z + 0.04, 2.3, 0.95, 0.08)
    fx, bx = 3.35, 4.15
    k.lathe("moss", fx, 1.55, z + 0.08, [(0.24, 0), (0.24, 0.10), (0.17, 0.14), (0.20, 0.30), (0.09, 0.48), (0.07, 0.62), (0.10, 0.66), (0.055, 0.72), (0.045, 1.35), (0.08, 1.40), (0.04, 1.46)], segs=12)
    k.beam("moss", (fx - 0.22, 1.55, z + 1.38), (fx + 0.22, 1.55, z + 1.38), 0.035)
    k.lathe("glass", fx, 1.55, z + 1.54, [(0.09, 0), (0.17, 0.30)], segs=6)
    k.lathe("moss", fx, 1.55, z + 1.84, [(0.19, 0), (0.07, 0.10), (0.02, 0.20)], segs=6)
    k.lathe("verdigris", bx, 1.55, z + 0.08, [(0.22, 0), (0.22, 0.12), (0.12, 0.20), (0.15, 0.42), (0.085, 0.55), (0.075, 1.35), (0.11, 1.38), (0.09, 1.46), (0.17, 1.62), (0.19, 1.68), (0.19, 1.74)], segs=14)
    for s in (-1, 1):
        ak.add_arch_ring(k.bm("verdigris"), bx + s * 0.30, 1.55, z + 1.56, 0.20, 0.20, 0.04, 0.05, segs=8)
        k.ring("verdigris", bx + s * 0.22, 1.55, z + 1.63, 0.07, 0.018, segs=9)
    k.lathe("iron", 4.85, 1.45, z + 0.08, [(0.17, 0), (0.17, 0.08), (0.06, 0.16), (0.08, 0.26), (0.24, 0.44), (0.26, 0.62), (0.20, 0.66), (0.29, 0.72)], segs=14)
    k.worker(2.98, 0.70, z, face=62, pose="stand", coat="plum", hat="topper", holds="paper")
    k.worker(4.72, 0.72, z, face=128, pose="reach", coat="tan", hat="bowler")

    # 4. Fettling: hammer and chisel on a bollard, and the grindstone throwing sparks
    k.box("timber", 3.22, -0.98, z + 0.13, 0.70, 0.50, 0.26)
    k.cyl(GREY, 3.22, -0.98, z + 0.43, 0.17, 0.17, 0.72, segs=14, axis="X")
    for x in (2.84, 3.10, 3.60):
        k.cyl("iron", x, -0.98, z + 0.43, 0.21, 0.21, 0.07, segs=14, axis="X")
    k.worker(2.78, -0.42, z, face=305, pose="work", coat="moss", hat="cap", apron="tan", holds="hammer")
    k.box("timber", 4.35, -1.0, z + 0.17, 0.80, 0.34, 0.34)
    k.cyl("sandstone", 4.35, -1.0, z + 0.46, 0.34, 0.34, 0.16, segs=22, axis="Y")
    k.cyl("iron", 4.35, -1.0, z + 0.46, 0.05, 0.05, 0.46, segs=8, axis="Y")
    k.worker(5.05, -0.98, z, face=180, pose="work", coat="rose", hat="cap", apron="umber")
    k.box("iron", 4.70, -1.0, z + 0.74, 0.34, 0.10, 0.08, rot=(0, 0.35, 0))
    for _ in range(22):
        d = k.rng.uniform(0.05, 0.62)
        k.ball("hot", 4.42 - d, -1.05 + k.rng.uniform(-0.1, 0.1), z + 0.80 - d * d * 0.7 + k.rng.uniform(-0.05, 0.06), 0.014, detail=1, smooth=False)

    # 5. Shake-out: a fly wheel still cherry red in the broken mould
    k.box(SAND, 1.20, -0.98, z + 0.06, 1.45, 1.05, 0.12, bevel=0.04)
    k.wheel("cherry", 1.20, -1.0, z + 0.22, 0.52, t=0.12, spokes=6, axis="Z")
    k.cyl("hot", 1.20, -1.0, z + 0.24, 0.12, 0.12, 0.20, segs=14)
    k.box("iron", 2.05, -0.72, z + 0.27, 0.06, 0.92, 0.52, rot=(0, 0.32, 0))
    k.heap(SAND, 0.42, -1.45, z, r=0.26, h=0.16, n=14)
    k.worker(0.30, -0.72, z, face=340, pose="work", coat="indigo", hat="cap", apron="tan")
    k.beam("timber", (0.62, -0.82, z + 0.86), (0.88, -0.98, z + 0.28), 0.035)
    k.smoke(1.45, -0.75, z + 0.36, s=0.22, puffs=6, drift=(0.9, 0.2), mat="steam")

    # 6. Ramming up: half pattern bedded in an open flask
    _flask(k, -1.20, -0.98, z, 1.35, 0.92, 0.32)
    k.cyl("oak", -1.25, -0.98, z + 0.33, 0.13, 0.13, 0.88, segs=14, axis="X")
    for x in (-1.66, -0.84):
        k.cyl("madder", x, -0.98, z + 0.33, 0.19, 0.19, 0.07, segs=14, axis="X")
    _rammer(k, -2.12, -0.98, z, 0, "weld")
    _rammer(k, -0.28, -0.90, z, 184, "teal")

    # 7. Core makers' bench and small boxes ready for the hand ladle
    k.bench(-4.25, -1.02, z, w=1.05, d=0.55, h=0.48)
    for i in range(5):
        k.cyl("cream", -4.62 + i * 0.17, -1.10, z + 0.62, 0.05, 0.05, 0.22, segs=10)
    k.box("oak", -4.0, -0.90, z + 0.57, 0.26, 0.18, 0.10)
    k.worker(-4.30, -0.42, z, face=275, pose="work", coat="plum", skirt=True, hat="bonnet", apron="cream")
    for i, (x, y) in enumerate(((-3.38, -1.42), (-2.92, -1.42), (-3.30, -0.92), (-2.84, -0.92))):
        _flask(k, x, y, z, 0.36, 0.32, 0.20, gate="hot" if i % 2 else "coal")

    # Walls: runway brackets, tool racks and notices
    y = BACK - 0.05
    for x in (-4.85, -2.4, 0.0, 2.4, 4.85):
        k.prism("iron", [(1.95, z + 2.12), (0.45, z + 2.12), (0.45, z + 2.04), (1.95, z + 1.50)], x - 0.04, x + 0.04, plane="YZ")
    ak.add_arch_ring(k.bm("terracotta"), -3.6, y, z + 1.10, 0.88, 0.62, 0.16, 0.10, segs=16)
    k.box("umber", 0.05, y - 0.03, z + 1.52, 1.10, 0.06, 0.06)
    for i in range(6):
        x = -0.42 + i * 0.19
        k.beam("timber", (x, y - 0.07, z + 1.55), (x, y - 0.07, z + 0.85), 0.03)
        k.box("iron", x, y - 0.07, z + 0.80, 0.13, 0.03, 0.17)
    for i in range(7):
        k.box(GREY, 2.62 + (i % 4) * 0.02, 1.75 - 0.18 * (i // 4), z + 0.06 + 0.10 * (i % 4), 0.42, 0.14, 0.09)
    k.light(-0.95, -0.35, z + 0.95, 26)
    k.light(1.55, 0.05, z + 1.15, 45)
    k.light(1.2, -1.2, z + 0.75, 9, color=(1.0, 0.35, 0.12))


# ---- Z = -6.8: the forge -----------------------------------------------------------------------------------------
def _anvil(k: PlateKit, x, y, z, s=1.0) -> None:
    k.cyl("timber", x, y, z + 0.15 * s, 0.22 * s, 0.20 * s, 0.30 * s, segs=12)
    k.box("iron", x, y, z + 0.34 * s, 0.30 * s, 0.18 * s, 0.08 * s)
    k.box("iron", x, y, z + 0.42 * s, 0.16 * s, 0.12 * s, 0.10 * s)
    k.box("iron", x - 0.03 * s, y, z + 0.52 * s, 0.40 * s, 0.17 * s, 0.11 * s)
    k.cyl("iron", x + 0.28 * s, y, z + 0.53 * s, 0.075 * s, 0.01, 0.26 * s, segs=10, axis="X")


def _striker(k: PlateKit, x, y, z, face, coat) -> None:
    """Sledge man with the hammer swung up over his head."""
    k.worker(x, y, z, face=face, pose="reach", coat=coat, hat="cap", apron="umber")
    a = math.radians(face)
    ca, sa = math.cos(a), math.sin(a)
    k.beam("timber", (x + ca * 0.24, y + sa * 0.24, z + 1.38), (x + ca * 0.02, y + sa * 0.02, z + 1.92), 0.035)
    k.beam("iron", (x - ca * 0.12, y - sa * 0.12, z + 1.90), (x + ca * 0.16, y + sa * 0.16, z + 1.96), 0.11)


def _forge(k: PlateKit) -> None:
    z = coords.Z2
    for i in range(6):
        for j in range(3):
            if (i + j) % 2 == 0:
                k.box("#6A635B", -4.2 + i * 1.72, -1.45 + j * 1.4, z + 0.004, 1.66, 1.34, 0.012)

    # 0. Puddling furnace, the puddler stirring the bath with his rabble
    fx, fy = -3.70, 1.45
    k.box("redbrick", fx, fy, z + 0.55, 1.95, 1.05, 1.10, bevel=0.02)
    k.prism("redbrick", [(fx - 0.97, z + 1.10), (fx + 0.97, z + 1.10), (fx + 0.97, z + 1.30), (fx + 0.30, z + 1.34), (fx - 0.45, z + 1.72), (fx - 0.97, z + 1.72)], fy - 0.45, fy + 0.52)
    k.box("redbrick", fx - 0.68, fy + 0.10, z + 2.2, 0.58, 0.62, 1.4)
    for x in (-0.95, -0.42, 0.36, 0.95):
        k.box("iron", fx + x, fy - 0.55, z + 0.62, 0.08, 0.07, 1.24)
    for h in (0.10, 1.08):
        k.box("iron", fx, fy - 0.55, z + h, 1.98, 0.06, 0.08)
    k.box("iron", fx - 0.03, fy - 0.545, z + 0.56, 0.66, 0.06, 0.62, bevel=0.01)
    crown = [(fx - 0.03 + 0.19 * math.cos(math.pi * i / 8), z + 0.66 + 0.10 * math.sin(math.pi * i / 8)) for i in range(9)]
    k.prism("whitehot", [(fx - 0.22, z + 0.42), (fx + 0.16, z + 0.42)] + crown, fy - 0.60, fy - 0.57)
    k.box("hot", fx + 0.66, fy - 0.545, z + 0.36, 0.40, 0.05, 0.26)
    for i in range(5):
        k.box("iron", fx + 0.50 + i * 0.08, fy - 0.58, z + 0.36, 0.022, 0.03, 0.28)
    k.worker(-2.92, 0.42, z, face=152, pose="push", coat="linen", hat="cap", apron="umber")
    k.beam("iron", (-3.05, 0.42, z + 0.92), (fx + 0.02, fy - 0.56, z + 0.56), 0.04)
    k.worker(-4.72, 0.55, z, face=28, pose="work", coat="soot", hat="cap")
    k.heap("coal", -4.75, 1.05, z, r=0.32, h=0.26, n=18)

    # 1 and 2. Nasmyth's steam hammer and the gang on the porter bar
    hx, hy = 1.30, 1.38
    green = "#4F6256"
    outline = [(0.42, 0.0), (0.40, 0.55), (0.34, 1.05), (0.20, 1.42), (0.36, 1.62), (0.56, 1.15), (0.70, 0.62), (0.92, 0.12), (0.92, 0.0)]
    for s in (-1, 1):
        k.prism(green, [(hx + s * a, z + b) for a, b in outline], hy - 0.20, hy + 0.22)
        k.box("iron", hx + s * 0.68, hy, z + 0.05, 0.66, 0.66, 0.10, bevel=0.01)
        k.rivets("brass", [(hx + s * (0.55 + 0.11 * i), hy - 0.30, z + 0.11) for i in range(3)], 0.03)
    k.box(green, hx, hy, z + 1.62, 0.98, 0.52, 0.16, bevel=0.02)
    k.cyl("slateblue", hx, hy, z + 2.02, 0.27, 0.27, 0.66, segs=20)
    for h in (1.74, 2.05, 2.32):
        k.cyl("brass", hx, hy, z + h, 0.30, 0.30, 0.06, segs=20)
    k.cyl("limestone", hx, hy, z + 1.32, 0.06, 0.06, 0.62, segs=12)
    k.box("iron", hx, hy, z + 1.06, 0.44, 0.40, 0.42, bevel=0.03)
    k.box("iron", hx, hy, z + 0.82, 0.32, 0.34, 0.10)
    k.box("iron", hx, hy, z + 0.22, 0.60, 0.62, 0.44, bevel=0.03)
    k.tube("copper", [(hx + 0.27, hy + 0.1, z + 2.15), (hx + 0.62, hy + 0.1, z + 2.15), (hx + 0.62, 2.05, z + 2.15), (hx + 0.62, 2.05, z + 3.0)], 0.07, segs=10)
    k.beam("iron", (hx + 0.30, hy - 0.25, z + 1.85), (hx + 0.86, hy - 0.45, z + 0.95), 0.035)
    # The shaft: white under the tup, cooling towards the porter bar
    by, bz = hy - 0.02, z + 0.60
    k.cyl("whitehot", hx + 0.02, by, bz, 0.155, 0.155, 0.62, segs=16, axis="X")
    k.cyl("hot", hx + 0.52, by, bz, 0.15, 0.13, 0.40, segs=16, axis="X")
    k.cyl("hot", hx - 0.52, by, bz, 0.155, 0.155, 0.50, segs=16, axis="X")
    k.cyl("cherry", hx - 0.94, by, bz, 0.13, 0.13, 0.36, segs=14, axis="X")
    k.cyl("iron", -0.60, by, bz, 0.085, 0.085, 2.1, segs=12, axis="X")
    for x in (-1.45, -0.75):
        k.cyl("iron", x, by, bz, 0.035, 0.035, 0.95, segs=8, axis="Y")
    k.ring("iron", 0.12, by, bz, 0.20, 0.022, axis="X", segs=12)
    for i in range(12):
        k.ring("iron", 0.12, by, bz + 0.26 + i * 0.11, 0.045, 0.014, axis="X" if i % 2 else "Y", segs=7, sz=1.4)
    k.beam("iron", (-0.55, 2.0, z + 1.15), (0.35, by, z + 1.98), 0.08)
    k.box("iron", -0.02, 1.70, z + 1.98, 1.1, 0.08, 0.10)
    k.worker(-1.72, 1.30, z, face=0, pose="push", coat="madder", hat="cap", apron="tan")
    k.worker(-1.16, 1.74, z, face=272, pose="work", coat="linen", hat="cap", apron="umber")
    k.worker(-0.52, 1.74, z, face=262, pose="work", coat="indigo", hat="cap", apron="umber")
    k.worker(2.36, 0.88, z, face=160, pose="reach", coat="tan", hat="bowler")
    for _ in range(30):
        a, d = k.rng.uniform(0, 2 * math.pi), k.rng.uniform(0.25, 0.85)
        k.ball("whitehot", hx + math.cos(a) * d, by - 0.25 - k.rng.uniform(0, 0.4), bz + math.sin(a) * d * 0.35 + 0.05, k.rng.uniform(0.012, 0.024), detail=1, smooth=False)

    # 3. Rolling mill with its fly wheel, a rail bar coming through
    rx, ry = 3.75, 1.25
    k.wheel(CAST, rx + 0.35, 2.02, z + 1.02, 0.98, t=0.12, spokes=8)
    for x in (rx - 0.52, rx + 0.52):
        k.prism("slateblue", [(ry - 0.34, z), (ry + 0.34, z), (ry + 0.34, z + 1.20), (ry + 0.20, z + 1.40), (ry - 0.20, z + 1.40), (ry - 0.34, z + 1.20)], x - 0.13, x + 0.13, plane="YZ")
        k.cyl("brass", x, ry, z + 1.50, 0.07, 0.07, 0.22, segs=10)
        k.wheel("iron", x, ry, z + 1.60, 0.17, t=0.04, spokes=5, axis="Z")
    for h in (0.50, 0.86):
        k.cyl("limestone", rx, ry, z + h, 0.165, 0.165, 0.80, segs=18, axis="X")
        for dx in (-0.18, 0.02, 0.22):
            k.cyl("iron", rx + dx, ry, z + h, 0.172, 0.172, 0.05, segs=18, axis="X")
        k.cyl("iron", rx + 0.86, ry, z + h, 0.08, 0.08, 0.45, segs=10, axis="X")
    k.gear("iron", rx + 1.02, ry, z + 0.50, 0.24, 0.10, teeth=14, spokes=4, axis="X")
    k.gear("iron", rx + 1.02, ry, z + 0.92, 0.18, 0.10, teeth=11, spokes=4, axis="X")
    k.beam("hot", (rx - 0.08, ry - 0.12, z + 0.68), (rx - 0.30, -0.10, z + 0.60), 0.10, 0.08)
    k.box("iron", rx - 0.15, 0.55, z + 0.28, 0.62, 0.70, 0.56)
    k.worker(rx - 0.52, -0.30, z, face=70, pose="work", coat="moss", hat="cap", apron="umber")
    k.worker(4.88, 0.45, z, face=140, pose="work", coat="soot", hat="cap")

    # 4. Chain makers: cable links welded one by one
    k.box("terracotta", 4.62, -1.0, z + 0.22, 0.72, 0.62, 0.44, bevel=0.02)
    k.heap("coal", 4.62, -1.0, z + 0.44, r=0.27, h=0.10, n=12)
    k.cyl("hot", 4.58, -1.05, z + 0.53, 0.13, 0.09, 0.08, segs=9)
    _anvil(k, 3.72, -0.92, z, 0.80)
    k.ring("hot", 3.70, -0.92, z + 0.60, 0.10, 0.032, segs=10, sx=1.4)
    for i in range(5):  # a finished length of chain
        k.ring("#C2BAAC", 2.36 + 0.27 * i, -1.62 + 0.04 * math.sin(i * 1.3), z + 0.13, 0.135, 0.042, axis="Z" if i % 2 else "Y", segs=14, sx=1.3)
    k.worker(4.12, -0.48, z, face=228, pose="work", coat="rose", hat="cap", apron="tan", holds="hammer")

    # 5. A bower anchor on the blocks
    dark = "#5A5450"
    for x in (0.80, 1.45):
        k.box("timber", x, -1.0, z + 0.10, 0.20, 0.78, 0.20)
    k.beam(dark, (0.50, -1.0, z + 0.28), (1.72, -1.0, z + 0.34), 0.13, 0.13)
    arc = [(1.40 + 0.38 * math.cos(math.radians(a)), z + 0.38 + 0.36 * math.sin(math.radians(a))) for a in range(-70, 71, 14)]
    for p, q in zip(arc, arc[1:]):
        k.beam(dark, (p[0], -1.02, p[1]), (q[0], -1.02, q[1]), 0.11, 0.13)
    ax, az = arc[-1]
    k.prism(dark, [(ax - 0.20, az - 0.10), (ax + 0.10, az - 0.06), (ax - 0.02, az + 0.13)], -1.18, -0.86)
    k.ring(dark, 0.38, -1.0, z + 0.27, 0.13, 0.03, segs=12)
    k.cyl("oak", 0.52, -1.0, z + 0.30, 0.07, 0.07, 1.30, segs=8, axis="Y")
    _striker(k, 0.02, -0.98, z, 352, "weld")

    # 6. Smith and striker at the anvil
    _anvil(k, -1.20, -1.02, z)
    k.beam("hot", (-1.18, -1.02, z + 0.61), (-0.92, -1.02, z + 0.62), 0.06)
    k.beam("iron", (-1.62, -1.00, z + 0.78), (-1.18, -1.02, z + 0.61), 0.03)
    k.worker(-1.98, -0.98, z, face=0, pose="work", coat="linen", hat="none", apron="umber", holds="hammer")
    _striker(k, -0.42, -0.85, z, 188, "slateblue")
    k.vat(-0.62, -1.60, z, r=0.20, h=0.30, fill="water")

    # 7. Nailers' hearth and the great bellows
    k.box("redbrick", -3.55, -0.98, z + 0.26, 0.95, 0.72, 0.52, bevel=0.02)
    k.heap("coal", -3.55, -0.98, z + 0.52, r=0.32, h=0.10, n=16)
    k.cyl("hot", -3.50, -1.02, z + 0.62, 0.17, 0.10, 0.10, segs=10)
    k.cyl("whitehot", -3.50, -1.02, z + 0.68, 0.08, 0.04, 0.03, segs=9)
    k.prism("tan", [(-4.90, z + 0.38), (-4.05, z + 0.52), (-4.05, z + 0.58), (-4.90, z + 0.84)], -1.24, -0.70)
    for m in (0.50, 0.61, 0.72):
        k.beam("umber", (-4.92, -1.25, z + m), (-4.10, -1.25, z + 0.55), 0.03)
    k.prism("mahogany", [(-4.95, z + 0.84), (-4.02, z + 0.56), (-4.02, z + 0.62), (-4.95, z + 0.91)], -1.28, -0.66)
    k.prism("mahogany", [(-4.95, z + 0.32), (-4.02, z + 0.47), (-4.02, z + 0.53), (-4.95, z + 0.39)], -1.28, -0.66)
    k.box("timber", -4.70, -0.97, z + 0.17, 0.10, 0.66, 0.34)
    k.worker(-2.80, -0.86, z, face=192, pose="work", coat="plum", skirt=True, hat="bonnet", apron="linen", holds="hammer")
    k.worker(-4.72, -0.42, z, face=300, pose="reach", coat="moss", hat="cap")

    # Walls: arches, gauges, horseshoes and the name of the shop
    y = BACK - 0.05
    for x in (-1.2, 1.2):
        ak.add_arch_ring(k.bm("terracotta"), x, y, z + 1.05, 0.90, 0.72, 0.17, 0.10, segs=16)
        k.gauge(-2.52, y - 0.10, z + 1.55, 0.15)
    k.gauge(0.00, y - 0.10, z + 1.55, 0.13)
    for i in range(3):  # horseshoes for luck
        ak.add_arch_ring(k.bm("#E3D8C2"), 2.74, y - 0.04, z + 0.98 + i * 0.34, 0.085, 0.12, 0.045, 0.05, segs=8)
    k.sign("THE FORGE", -1.25, y - 0.06, z + 1.60, 2.05, h=0.46, board="cream", ink="#5A2018", size=0.38)
    k.light(-3.70, 0.35, z + 0.85, 32)
    k.light(1.0, 0.55, z + 0.95, 45)
    k.light(3.5, 0.0, z + 0.95, 14)
    k.light(-3.45, -1.25, z + 1.05, 12)


# ---- the yard ----------------------------------------------------------------------------------------------------
def _yard(k: PlateKit) -> None:
    k.street_and_earth(traffic=False)
    # Gantry crane swinging a girder over the dray
    for x in (6.35, 8.55):
        for s in (-1, 1):
            k.beam("iron", (x, 0.75 + s * 0.62, 0.05), (x, 0.75 + s * 0.16, 2.55), 0.10)
        for h in (0.75, 1.55):
            w = 0.62 - 0.46 * h / 2.5
            k.beam("iron", (x, 0.75 - w, h), (x, 0.75 + w, h), 0.05)
            k.beam("iron", (x, 0.75 - w, h), (x, 0.75 + w - 0.12, h + 0.75), 0.035)
        k.wheel("brass", x, 0.05, 0.12, 0.10, t=0.06, spokes=5)
    for h in (2.55, 2.95):
        k.box("iron", 7.45, 0.75, h, 2.75, 0.26, 0.06)
    for i in range(6):
        x = 6.15 + i * 0.44
        k.beam("iron", (x, 0.64, 2.56 if i % 2 else 2.94), (x + 0.44, 0.64, 2.94 if i % 2 else 2.56), 0.045)
    k.box("crimson", 7.35, 0.75, 3.12, 0.50, 0.42, 0.26, bevel=0.02)
    k.gear("brass", 7.35, 0.50, 3.14, 0.17, 0.05, teeth=14, spokes=5)
    k.beam("iron", (7.35, 0.62, 2.5), (7.35, 0.62, 1.95), 0.03)
    for s in (-1, 1):
        k.beam("rope", (7.35, 0.62, 1.95), (7.35 + s * 0.55, 0.62, 1.66), 0.025)
    k.box(GREY, 7.35, 0.62, 1.60, 1.7, 0.05, 0.16)
    for h in (1.69, 1.51):
        k.box(GREY, 7.35, 0.62, h, 1.7, 0.20, 0.04)
    # Dray, pig iron, coke and hands
    k.cart(6.85, -0.95, 0.02, face=0, s=0.82, load="none")
    for dy, dz in ((-0.14, 0), (0.14, 0), (0, 0.17)):
        k.cyl(CAST, 6.82, -0.95 + dy, 0.68 + dz, 0.10, 0.10, 1.35, segs=12, axis="X")
    for r in range(3):
        for i in range(4 - r):
            k.box(GREY, 8.15 + (i + r * 0.5) * 0.17, 1.95, 0.08 + r * 0.12, 0.14, 0.62, 0.11, bevel=0.02)
    k.heap("coal", 6.65, 1.90, 0.08, r=0.42, h=0.34, n=30)
    k.worker(6.40, -0.10, 0.07, face=300, pose="reach", coat="indigo", hat="cap")
    k.worker(8.05, -0.02, 0.02, face=215, pose="work", coat="umber", hat="bowler", holds="paper")
    k.worker(7.2, 1.55, 0.02, face=190, pose="work", coat="madder", hat="cap")


def build_district_cutaway(coll=None):
    """Build the Westminster Iron Foundry section into `coll`."""
    if coll is None:
        coll = coords.get_or_create_collection(COLL_NAME, clear=True)
    k = PlateKit(coll, "Ch11", seed=1839)
    _shell(k)
    _roof(k)
    _pattern_floor(k)
    _casting_floor(k)
    _forge(k)
    _yard(k)
    k.finish()
    ak.add_elevator_shaft(coll, "Ch11", z_top=2.95)
    return coll


if __name__ == "__main__":
    build_district_cutaway()
