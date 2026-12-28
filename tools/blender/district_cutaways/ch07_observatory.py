"""District cutaway Ch 07: Greenwich Observatory.

  - Z =  0.0  the observing rooms: transit circle, the great equatorial refractor under its open dome with the
    astronomer on the ladder chair, photoheliograph, sidereal clock and chronograph, chart table, celestial globe,
    spectroscope and comet seeker.
  - Z = -3.4  Arkwell & Son, instrument makers: chronometers on trial, the great terrestrial globe being pasted,
    rating oven, sextant bench, treadle lathe, circular dividing engine, standard compass and packing for the Navy.
  - Z = -6.8  the computing office: chart library, tide-predicting machine, grand orrery, seismograph, human
    computers at their logarithms, difference engine and the Nautical Almanac being made up.
  - Roof: verdigris dome in section, slate transit wing with its meridian shutters open, time ball and wind gauge.

Walls are banded brick and Portland stone and every slab edge is engraved like a divided brass limb.
"""

from __future__ import annotations

import math
import os
import sys
from typing import List, Sequence, Tuple

_BLENDER_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bmesh
from mathutils import Matrix, Vector

import coords
from district_cutaways import _arch_kit as ak
from victorian_kit import Kit

NIGHT, STAR, GRANITE, ENAMEL, VERDE = "#34506A", "#E9D9A0", "#A9A398", "#33524C", "#6F9A87"
BRICK, STONE, SAGE = "#A9624A", "#E0D5BC", "#8FA08A"
P3 = Tuple[float, float, float]


class InstrumentKit(Kit):
    """`Kit` plus the tapered rods, hoops, cut-out plates and dials that fine machinery needs."""

    def rod(self, mat, p0: Sequence[float], p1: Sequence[float], r0: float, r1: float = 0.0, segs=10) -> None:
        """Tapered round bar from `p0` to `p1`."""
        a, b = Vector(p0), Vector(p1)
        tmp = bmesh.new()
        bmesh.ops.create_cone(tmp, cap_ends=True, segments=segs, radius1=r0, radius2=r1 or r0, depth=(b - a).length)
        m = Matrix.Translation((a + b) * 0.5) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.transform(tmp, matrix=m, verts=tmp.verts)
        ak._merge_bm(self.bm(mat), tmp)

    def ring(self, mat, c: P3, R: float, r: float, normal=(0, -1, 0), segs=28, tube=6, arc=(0.0, 360.0)) -> None:
        """Hoop of radius `R` and thickness `r`. For a vertical hoop angle 0 is right and 90 is up."""
        n = Vector(normal).normalized()
        v = Vector((0, 1, 0)) if abs(n.z) > 0.99 else (Vector((0, 0, 1)) - n * n.z).normalized()
        u = v.cross(n)
        bm, full = self.bm(mat), arc[1] - arc[0] >= 360.0
        rows = []
        for i in range(segs if full else segs + 1):
            a = math.radians(arc[0] + (arc[1] - arc[0]) * i / segs)
            out = u * math.cos(a) + v * math.sin(a)
            rows.append([bm.verts.new(Vector(c) + out * (R + r * math.cos(b)) + n * r * math.sin(b)) for b in (2 * math.pi * j / tube for j in range(tube))])
        for i in range(segs):
            p, q = rows[i], rows[(i + 1) % len(rows)]
            for j in range(tube):
                m = (j + 1) % tube
                bm.faces.new((p[j], q[j], q[m], p[m]))

    def plate(self, mat, pts: Sequence[Tuple[float, float]], y: float, t: float, at=(0.0, 0.0), s=1.0) -> None:
        """Flat outline in the X-Z plane, `t` thick around `y`."""
        bm = self.bm(mat)
        front = [bm.verts.new((at[0] + px * s, y - t / 2, at[1] + pz * s)) for px, pz in pts]
        back = [bm.verts.new((at[0] + px * s, y + t / 2, at[1] + pz * s)) for px, pz in pts]
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((front[i], back[i], back[j], front[j]))

    def dial(self, x, y, z, r, hour=10.15, rim="brass", face="paper", ticks=12) -> None:
        """Clock face towards the viewer with hour marks and two hands."""
        self.cyl(rim, x, y, z, r, r, 0.07, segs=24, axis="Y")
        self.cyl(face, x, y - 0.038, z, r * 0.86, r * 0.86, 0.012, segs=24, axis="Y")
        for i in range(ticks):
            a = 2 * math.pi * i / ticks
            self.box("charcoal", x + math.sin(a) * r * 0.70, y - 0.047, z + math.cos(a) * r * 0.70, r * 0.07, 0.008, r * 0.20, rot=(0, a, 0))
        for turn, reach, w in ((hour / 12.0, 0.42, 0.14), (hour % 1.0, 0.62, 0.10)):
            a = 2 * math.pi * turn
            self.beam("coal", (x, y - 0.052, z), (x + math.sin(a) * r * reach, y - 0.052, z + math.cos(a) * r * reach), 0.008, r * w)

    def _annulus(self, mat, c: P3, outer, r_in, t, axis) -> None:
        """Flat ring whose outer edge follows `(angle, radius)` pairs, so that only its true outlines are inked."""
        ex, ey = {"Y": ((1, 0, 0), (0, 0, 1)), "X": ((0, 1, 0), (0, 0, 1)), "Z": ((1, 0, 0), (0, 1, 0))}[axis]
        u, v = Vector(ex), Vector(ey)
        n, bm, c = u.cross(v) * (t / 2), self.bm(mat), Vector(c)
        rows = []
        for a, r in outer:
            d = u * math.cos(a) + v * math.sin(a)
            rows.append([bm.verts.new(c + d * q + n * s) for q, s in ((r, 1), (r, -1), (r_in, -1), (r_in, 1))])
        for p, q in zip(rows, rows[1:] + rows[:1]):
            for j in range(4):
                m = (j + 1) % 4
                bm.faces.new((p[j], q[j], q[m], p[m]))

    def _spokes(self, mat, c: P3, r, t, spokes, axis, w, phase=0.0) -> None:
        for i in range(spokes):
            a = phase + 0.013 + 2 * math.pi * i / spokes  # never dead vertical, where `beam` would roll the section
            ca, sa = math.cos(a) * r, math.sin(a) * r
            tip = {"Y": (c[0] + ca, c[1], c[2] + sa), "X": (c[0], c[1] + ca, c[2] + sa), "Z": (c[0] + ca, c[1] + sa, c[2])}[axis]
            self.beam(mat, c, tip, *((w, t * 0.7) if axis == "Z" else (t * 0.7, w)))
        self.cyl(mat, *c, max(0.03, r * 0.17), max(0.03, r * 0.17), t * 1.7, segs=14, axis=axis)

    def wheel(self, mat, x, y, z, r, t=0.05, spokes=10, axis="Y", rim=0.14) -> None:
        self._annulus(mat, (x, y, z), [(2 * math.pi * i / 40, r) for i in range(40)], r * (1 - rim), t, axis)
        self._spokes(mat, (x, y, z), r * (1 - rim * 0.5), t, spokes, axis, max(0.022, r * 0.075))

    def gear(self, mat, x, y, z, r, t=0.08, teeth=18, spokes=6, axis="Y", phase=0.0) -> None:
        h, step = max(0.03, r * 0.11), 2 * math.pi / teeth
        outer = [(phase + step * (i + f), r + h * up) for i in range(teeth) for f, up in ((0.0, 0), (0.12, 1), (0.45, 1), (0.57, 0))]
        self._annulus(mat, (x, y, z), outer, r * 0.80, t, axis)
        self._spokes(mat, (x, y, z), r * 0.85, t, spokes, axis, max(0.022, r * 0.10), phase)

    def lantern(self, x, y, z_ceil, drop) -> None:
        ak.add_hanging_lantern(self.bm("iron"), self.bm("glow"), x, y, z_ceil, drop)


def _boards(k: Kit, z: float, mats: Sequence[str], pitch: float, along="X", length=2.7) -> None:
    """Boarded floor in alternating tones, so that each joint inks as one line."""
    n_across, n_along = (int(4.3 / pitch) + 1, int(10.6 / length) + 1) if along == "X" else (int(10.6 / pitch) + 1, 2)
    for i in range(n_across):
        for j in range(n_along):
            m = mats[(i + j) % len(mats)]
            if along == "X":
                x0, x1 = max(-5.15, -5.15 + length * (j - 0.5 * (i % 2))), min(5.4, -5.15 + length * (j + 1 - 0.5 * (i % 2)))
                y0, y1 = -2.14 + pitch * i, min(2.2, -2.14 + pitch * (i + 1))
            else:
                x0, x1 = -5.15 + pitch * i, min(5.4, -5.15 + pitch * (i + 1))
                y0, y1 = ((-2.14, -0.3 + 0.9 * (i % 2)), (-0.3 + 0.9 * (i % 2), 2.2))[j]
            if x1 > x0 and y1 > y0:
                k.box(m, (x0 + x1) / 2, (y0 + y1) / 2, z + 0.002, x1 - x0, y1 - y0, 0.006)


def _window(k: Kit, x, z, w, h, frame=STONE, rows=3, cols=3, arched=True, y=2.2) -> None:
    """Glazed sash on the back wall; `z` is the sill."""
    k.box("glass", x, y - 0.02, z + h / 2, w, 0.05, h)
    if arched:
        k.cyl("glass", x, y - 0.02, z + h, w / 2, w / 2, 0.05, segs=24, axis="Y")
        ak.add_arch_ring(k.bm(frame), x, y - 0.05, z + h, w / 2, w / 2, 0.08, 0.10, segs=14)
        for a in (45, 90, 135):
            k.beam(frame, (x, y - 0.06, z + h), (x + math.cos(math.radians(a)) * w / 2, y - 0.06, z + h + math.sin(math.radians(a)) * w / 2), 0.025)
    else:
        k.box(frame, x, y - 0.05, z + h + 0.04, w + 0.18, 0.12, 0.09)
    for s in (-1, 1):
        k.box(frame, x + s * (w / 2 + 0.03), y - 0.05, z + h / 2, 0.08, 0.10, h)
    k.box(frame, x, y - 0.08, z - 0.03, w + 0.22, 0.18, 0.07)
    for i in range(1, cols):
        k.box(frame, x - w / 2 + w * i / cols, y - 0.06, z + h / 2, 0.025, 0.04, h)
    for i in range(1, rows + 1):
        k.box(frame, x, y - 0.06, z + h * i / rows, w, 0.04, 0.025)


# ---- building -----------------------------------------------------------------------------------------------------
def _shell(k: InstrumentKit) -> None:
    slabs = ((0.0, "oak"), (-3.4, "#B79A72"), (-6.8, "#D2C6AC"))
    for zf, top in slabs:
        k.box("terracotta", 0.36, 0.13, zf - 0.19, 11.02, 4.66, 0.32)
        k.box("terracotta", -5.51, 0.92, zf - 0.19, 0.72, 3.08, 0.32)
        k.box(top, 0.36, 0.13, zf - 0.015, 11.02, 4.66, 0.034)
        k.box(top, -5.51, 0.92, zf - 0.015, 0.72, 3.08, 0.034)
        _divided_edge(k, zf)
    k.box("crypt", -5.75, -1.25, -6.98, 1.2, 1.24, 0.36)
    k.box(BRICK, 0.0, 0.10, -7.25, 12.2, 5.0, 0.18)

    # Banded side walls; the front left corner stays open for the lift
    for x, y0, y1 in ((5.63, -2.24, 2.46), (-5.63, -0.60, 2.46)):
        z, i = -6.8, 0
        while z < 2.98:
            h = min(0.34 if i % 2 == 0 else 0.11, 2.98 - z)
            k.box(BRICK if i % 2 == 0 else STONE, x, (y0 + y1) / 2, z + h / 2, 0.46 if i % 2 == 0 else 0.49, y1 - y0 + (0.0 if i % 2 == 0 else 0.03), h)
            z, i = z + h, i + 1
    k.box(BRICK, 0, 2.34, -1.9, 11.7, 0.24, 9.8)


def _divided_edge(k: InstrumentKit, zf: float) -> None:
    """Slab edge engraved as the graduated limb of an instrument."""
    k.box(STONE, 0.36, -2.24, zf - 0.03, 11.10, 0.16, 0.07, bevel=0.012)
    k.box("#CBB88E", 0.36, -2.21, zf - 0.19, 11.04, 0.10, 0.25)
    k.box(ENAMEL, 0.36, -2.23, zf - 0.335, 11.08, 0.13, 0.05)
    for i in range(55):
        h = 0.17 if i % 5 == 0 else 0.07
        k.box("coal", -5.02 + 0.2 * i, -2.262, zf - 0.075 - h / 2, 0.016 if i % 5 else 0.028, 0.008, h)
    for i in range(10):
        k.text(str(i * 10), -4.52 + i, -2.266, zf - 0.215, size=0.18, mat="coal", depth=0.003)


def _arc_wall(k: Kit, mat, c, r0, r1, z0, z1, a0, a1, n) -> None:
    bm = k.bm(mat)
    rows = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        ca, sa = math.cos(a), math.sin(a)
        rows.append([bm.verts.new((c[0] + ca * r, c[1] + sa * r, z)) for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))])
    for p, q in zip(rows, rows[1:]):
        for j in range(4):
            m = (j + 1) % 4
            bm.faces.new((p[j], q[j], q[m], p[m]))
    bm.faces.new(rows[0])
    bm.faces.new(list(reversed(rows[-1])))


DOME_C, DOME_R, DOME_H, DOME_Z = (0.0, 0.10), 2.10, 1.72, 3.24
DOME_OPEN = (-108.0, 14.0)


def _dome_point(az: float, up: float, off=0.0) -> P3:
    a, p = math.radians(az), math.radians(up)
    r = (DOME_R * math.cos(p) * (1.0 + 0.06 * math.sin(2 * p)) + off * math.cos(p)) if up < 89.9 else 0.02
    return (DOME_C[0] + r * math.cos(a), DOME_C[1] + r * math.sin(a), DOME_Z + (DOME_H + off) * math.sin(p))


def _roof(k: InstrumentKit) -> None:
    # Wing decks, frieze and cornice either side of the rotunda
    for x0, x1 in ((-5.15, -2.12), (2.12, 5.90)):
        xc, w = (x0 + x1) / 2, x1 - x0
        k.box("timber", xc, 0.13, 3.03, w, 4.66, 0.10)
        k.box(STONE, xc, 0.12, 3.16, w + 0.02, 4.74, 0.18)
        k.box("cream", xc, -2.27, 3.17, w - 0.06, 0.03, 0.26)
        k.box(ENAMEL, xc, -2.27, 3.33, w + 0.14, 0.26, 0.07)
        k.box(ENAMEL, xc, -2.27, 3.01, w + 0.06, 0.12, 0.06)
    k.box(STONE, -5.51, 0.92, 3.15, 0.78, 3.12, 0.28)
    k.box(STONE, 0, 2.36, 3.15, 4.6, 0.26, 0.28)
    k.text("ROYAL OBSERVATORY", -3.62, -2.29, 3.165, size=0.25, mat="coal", depth=0.003)
    k.text("GREENWICH", 4.0, -2.29, 3.165, size=0.27, mat="coal", depth=0.003)

    a0, a1 = DOME_OPEN[1], DOME_OPEN[0] + 360.0
    _arc_wall(k, STONE, DOME_C, 1.98, 2.24, 2.98, 3.16, a0, a1, 40)
    _arc_wall(k, "brass", DOME_C, 2.00, 2.18, 3.16, 3.24, a0, a1, 40)
    for i in range(int((a1 - a0) / 5)):
        a = math.radians(a0 + 5 * i + 2.5)
        k.box("iron", DOME_C[0] + 1.95 * math.cos(a), DOME_C[1] + 1.95 * math.sin(a), 3.14, 0.06, 0.08, 0.12, rot=(0, 0, a))
    n_az, n_up = 40, 10
    for mat, off in ((VERDE, 0.0), ("#41566A", -0.09)):
        bm = k.bm(mat, smooth=True)
        rows = [[bm.verts.new(_dome_point(a0 + (a1 - a0) * i / n_az, 90.0 * j / n_up, off)) for j in range(n_up)] for i in range(n_az + 1)]
        top = bm.verts.new((DOME_C[0], DOME_C[1], DOME_Z + DOME_H + off))
        for p, q in zip(rows, rows[1:]):
            for j in range(n_up - 1):
                bm.faces.new((p[j], q[j], q[j + 1], p[j + 1]))
            bm.faces.new((p[-1], q[-1], top))
    for i in range(int((a1 - a0) // 15) + 1):
        az = a0 + (a1 - a0) * i / int((a1 - a0) // 15)
        cut = i == 0 or az > a1 - 1
        pts = [_dome_point(az, up, 0.015) for up in range(0, 91, 9)]
        for p, q in zip(pts, pts[1:]):
            k.beam("brass" if cut else "#54796B", p, q, 0.13 if cut else 0.045)
        if i % 2 == 0 and not cut:
            inner = [_dome_point(az, up, -0.12) for up in range(0, 91, 15)]
            for p, q in zip(inner, inner[1:]):
                k.beam("timber", p, q, 0.05)
    k.lathe("brass", DOME_C[0], DOME_C[1], DOME_Z + DOME_H - 0.03, [(0.20, 0), (0.20, 0.06), (0.07, 0.10), (0.09, 0.17), (0.02, 0.26)], segs=12)
    # The shutter rolled back over the crown
    k.rod("iron", (-0.68, -1.93, 0.0), (-0.68, -1.93, 2.99), 0.055, 0.045)
    k.cyl("iron", -0.68, -1.93, 0.06, 0.13, 0.09, 0.12, segs=10)
    k.cyl("iron", -0.68, -1.93, 2.92, 0.06, 0.15, 0.12, segs=10)

    _transit_wing_roof(k)
    _leads_with_time_ball(k)


def _transit_wing_roof(k: InstrumentKit) -> None:
    x0, x1, ye, yb, yr, ze, zr = -5.12, -2.28, -2.18, 2.42, 0.12, 3.34, 4.42
    bm = k.bm("slate")
    a = [bm.verts.new(p) for p in ((x0, ye, ze), (x0, yb, ze), (x0, yr, zr), (x1, ye, ze), (x1, yb, ze), (x1, yr, zr))]
    for f in ((0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)):
        bm.faces.new([a[i] for i in f])
    slope = math.atan2(zr - ze, yr - ye)
    at = lambda t, up=0.0: (ye + (yr - ye) * t - math.sin(slope) * up, ze + (zr - ze) * t + math.cos(slope) * up)
    for i in range(1, 9):
        y, z = at(i / 9)
        k.box("#525B64", (x0 + x1) / 2, y, z + 0.004, x1 - x0, 0.03, 0.02, rot=(slope, 0, 0))
    k.box("lead", (x0 + x1) / 2, yr, zr + 0.02, x1 - x0 + 0.08, 0.14, 0.08, bevel=0.02)
    for x in (x0, x1):
        k.beam(STONE, (x, ye - 0.04, ze - 0.02), (x, yr, zr + 0.03), 0.12, 0.10)
    # Meridian shutters standing open over the transit circle
    y0, z0 = at(0.12, 0.02)
    y1, z1 = at(0.94, 0.02)
    k.beam("coal", (-3.6, y0, z0), (-3.6, y1, z1), 0.40, 0.03)
    for s in (-1, 1):
        k.beam("brass", (-3.6 + s * 0.22, y0, z0 + 0.03), (-3.6 + s * 0.22, y1, z1 + 0.03), 0.05)
        k.beam(VERDE, (-3.6 + s * 0.42, y0, z0 + 0.13), (-3.6 + s * 0.42, y1, z1 + 0.13), 0.40, 0.035)
    # Chimney, and a weathervane in the shape of a comet
    k.box(BRICK, -4.72, 0.95, 4.12, 0.46, 0.40, 0.94, bevel=0.01)
    k.box(STONE, -4.72, 0.95, 4.58, 0.56, 0.50, 0.09)
    for dx in (-0.11, 0.11):
        k.cyl("terracotta", -4.72 + dx, 0.95, 4.72, 0.075, 0.06, 0.24, segs=10)
    k.smoke(-4.82, 0.95, 4.82, s=0.24, puffs=5, drift=(0.9, 0.1))
    k.rod("iron", (-2.62, yr, zr), (-2.62, yr, zr + 0.62), 0.022, 0.012)
    k.beam("iron", (-2.80, yr, zr + 0.24), (-2.44, yr, zr + 0.24), 0.02)
    k.ball("brass", -2.40, yr, zr + 0.50, 0.075, detail=1)
    k.plate("brass", [(0, 0.05), (0, -0.05), (-0.52, -0.13), (-0.38, 0.0), (-0.52, 0.13)], yr, 0.02, at=(-2.42, zr + 0.50))


def _leads_with_time_ball(k: InstrumentKit) -> None:
    z = 3.35
    k.box("lead", 4.0, 0.1, z - 0.02, 3.7, 4.5, 0.05)
    for i in range(5):
        k.box("#5F676E", 2.5 + 0.75 * i, 0.1, z + 0.01, 0.05, 4.4, 0.03)
    # Balustrade
    for i in range(18):
        k.lathe(STONE, 2.32 + 0.205 * i, -2.16, z, [(0.05, 0), (0.065, 0.07), (0.028, 0.15), (0.045, 0.22)], segs=7)
    k.box(STONE, 4.0, -2.16, z + 0.25, 3.72, 0.16, 0.07, bevel=0.01)
    for x in (2.22, 5.80):
        k.box(STONE, x, -2.16, z + 0.17, 0.20, 0.22, 0.38, bevel=0.015)
        k.ball(VERDE, x, -2.16, z + 0.46, 0.11)
    for i in range(12):
        k.box(STONE, 5.80, -1.9 + 0.36 * i, z + 0.12, 0.06, 0.06, 0.24)
    k.box(STONE, 5.80, 0.12, z + 0.25, 0.14, 4.5, 0.06)
    # Octagonal turret, mast and the red ball that drops at one o'clock
    tx, ty = 4.72, 0.72
    for i in range(4):
        k.cyl(BRICK if i % 2 == 0 else STONE, tx, ty, z + (0.12, 0.29, 0.43, 0.58)[i], 0.60, 0.60, (0.24, 0.10, 0.18, 0.12)[i], segs=8, rot=(0, 0, math.pi / 8))
    k.dial(tx, ty - 0.60, z + 0.34, 0.17, hour=12.92)
    k.cyl(STONE, tx, ty, z + 0.68, 0.70, 0.70, 0.08, segs=8, rot=(0, 0, math.pi / 8))
    k.lathe(VERDE, tx, ty, z + 0.72, [(0.62, 0), (0.50, 0.09), (0.26, 0.17), (0.12, 0.30), (0.05, 0.36)], segs=8)
    k.rod("cream", (tx, ty, z + 1.0), (tx, ty, z + 1.84), 0.030, 0.018)
    k.ball("vermilion", tx, ty, z + 1.38, 0.235)
    k.ring("iron", (tx, ty, z + 1.38), 0.238, 0.014, normal=(0, 0, 1), segs=20, tube=4)
    k.beam("iron", (tx - 0.26, ty, z + 1.72), (tx + 0.26, ty, z + 1.72), 0.022)
    k.text("N", tx - 0.30, ty - 0.02, z + 1.80, size=0.12), k.text("S", tx + 0.30, ty - 0.02, z + 1.80, size=0.12)
    # Robinson's cup anemometer
    ax, ay = 3.02, 1.0
    k.rod("iron", (ax, ay, z), (ax, ay, z + 1.05), 0.028, 0.018)
    for i in range(4):
        a = math.radians(20 + 90 * i)
        tip = (ax + 0.30 * math.cos(a), ay + 0.30 * math.sin(a), z + 1.05)
        k.beam("iron", (ax, ay, z + 1.05), tip, 0.018)
        k.ball("brass", *tip, 0.075, detail=1)
    k.plate(VERDE, [(-0.10, 0), (0.16, 0.09), (0.16, -0.09)], ay, 0.02, at=(ax + 0.10, z + 0.72))
    # Visitors with a spyglass
    k.worker(3.50, -1.40, z, face=205, pose="reach", coat="umber", hat="topper")
    k.rod("brass", (3.36, -1.52, z + 1.22), (2.86, -1.72, z + 1.42), 0.034, 0.055)
    k.worker(4.05, -1.25, z, face=230, coat="plum", skirt=True, hat="bonnet")


# ---- Z = 0: the observing rooms -------------------------------------------------------------------------------------
CONSTELLATIONS = (
    [(-1.9, 1.0), (-1.55, 1.25), (-1.25, 1.18), (-0.98, 1.28), (-0.92, 1.0), (-0.60, 0.98), (-0.64, 1.32), (-0.98, 1.28)],  # the Plough
    [(0.75, 2.45), (0.95, 2.70), (1.15, 2.48), (1.38, 2.74), (1.55, 2.52)],  # Cassiopeia
    [(-0.35, 2.80), (-0.10, 2.40), (0.10, 2.36), (0.42, 2.72), (0.10, 2.36), (0.02, 1.86), (0.42, 1.80)],  # Orion
    [(-1.80, 2.55), (-1.45, 2.40), (-1.15, 2.62), (-1.45, 2.80), (-1.45, 2.40), (-1.35, 2.02)],  # the Swan
    [(1.30, 1.35), (1.60, 1.52), (1.86, 1.40), (1.80, 1.12), (1.60, 1.52), (1.45, 1.86)],  # Lyra and Hercules
)


def _planisphere(k: InstrumentKit, x, y, z, r, seed=0) -> None:
    """Framed round star chart."""
    k.cyl("mahogany", x, y, z, r, r, 0.05, segs=28, axis="Y")
    k.cyl(NIGHT, x, y - 0.03, z, r * 0.88, r * 0.88, 0.012, segs=28, axis="Y")
    k.ring(STAR, (x, y - 0.038, z), r * 0.62, 0.012, tube=4)
    for i in range(9):
        a, q = i * 2.4 + seed, r * (0.18 + 0.60 * ((i * 37 + seed * 11) % 10) / 10)
        k.ball(STAR, x + math.cos(a) * q, y - 0.04, z + math.sin(a) * q, 0.030, sy=0.4, detail=1)


def _observing_walls(k: InstrumentKit, z: float) -> None:
    for x0, x1 in ((-5.4, -2.3), (2.3, 5.4)):
        xc, w = (x0 + x1) / 2, x1 - x0
        k.box("#E4D9BF", xc, 2.21, z + 1.5, w, 0.03, 3.0)
        k.box(SAGE, xc, 2.18, z + 0.36, w, 0.05, 0.72)
        k.box("cream", xc, 2.15, z + 0.75, w, 0.08, 0.06)
        for i in range(5):
            k.box("#7C8E78", x0 + w * (i + 0.5) / 5, 2.15, z + 0.38, w / 5 - 0.12, 0.03, 0.46, bevel=0.01)
    k.box(NIGHT, 0, 2.21, z + 1.5, 4.6, 0.04, 3.0)
    k.box("walnut", 0, 2.17, z + 0.30, 4.6, 0.06, 0.60)
    k.box("brass", 0, 2.14, z + 0.62, 4.6, 0.05, 0.05)
    for s in (-1, 1):
        k.box(STONE, s * 2.3, 2.10, z + 1.5, 0.26, 0.26, 3.0, bevel=0.015)
        k.box(VERDE, s * 2.3, 2.08, z + 2.62, 0.34, 0.34, 0.16, bevel=0.02)
    for line in CONSTELLATIONS:
        for p, q in zip(line, line[1:]):
            k.beam("#8FA5B4", (p[0], 2.18, z + p[1]), (q[0], 2.18, z + q[1]), 0.030)
        for px, pz in line:
            k.ball(STAR, px, 2.17, z + pz, 0.062, sy=0.4, detail=1)
    for _ in range(26):
        k.ball(STAR, k.rng.uniform(-2.1, 2.1), 2.185, z + k.rng.uniform(0.75, 2.95), k.rng.uniform(0.020, 0.034), detail=1, smooth=False)
    # The meridian opening behind the transit circle
    k.box("glass", -3.6, 2.18, z + 1.55, 0.62, 0.04, 2.9)
    for s in (-1, 1):
        k.box("mahogany", -3.6 + s * 0.35, 2.16, z + 1.55, 0.09, 0.08, 2.9)
    for i in range(6):
        k.box("mahogany", -3.6, 2.15, z + 0.4 + 0.42 * i, 0.62, 0.03, 0.03)
    _planisphere(k, -4.82, 2.14, z + 1.42, 0.36, 1)
    _window(k, 5.02, z + 0.95, 0.56, 0.72, rows=2, cols=2)


def _transit_circle(k: InstrumentKit, x, y, z) -> None:
    for s in (-1, 1):
        k.box("limestone", x + s * 0.80, y + 0.05, z + 0.06, 0.46, 0.66, 0.12, bevel=0.015)
        k.box(GRANITE, x + s * 0.80, y + 0.05, z + 0.66, 0.34, 0.54, 1.12, bevel=0.03)
        k.box("limestone", x + s * 0.80, y + 0.05, z + 1.26, 0.44, 0.62, 0.09, bevel=0.015)
        k.box("brass", x + s * 0.72, y - 0.06, z + 1.36, 0.24, 0.16, 0.12, bevel=0.01)
    zc = z + 1.16
    k.box("iron", x, y + 0.14, zc, 1.5, 0.10, 0.13)
    k.wheel("brass", x, y - 0.02, zc, 0.62, t=0.07, spokes=6, rim=0.24)
    for i in range(24):
        a = 2 * math.pi * i / 24
        k.box("coal", x + math.cos(a) * 0.56, y - 0.058, zc + math.sin(a) * 0.56, 0.07, 0.006, 0.014, rot=(0, -a, 0))
    a = math.radians(63)
    p = lambda t: (x + math.cos(a) * t, y - 0.17, zc + math.sin(a) * t)
    k.rod(ENAMEL, p(-0.60), p(0.0), 0.062, 0.085, segs=14)
    k.rod(ENAMEL, p(0.0), p(0.80), 0.085, 0.075, segs=14)
    k.rod("brass", p(0.78), p(0.94), 0.10, 0.10, segs=14)
    k.rod("brass", p(-0.70), p(-0.56), 0.035, 0.075, segs=12)
    k.cyl("brass", x, y - 0.17, zc, 0.15, 0.15, 0.24, segs=16, axis="Y")
    for d in (-25, 15, 150, 195, 230):
        c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
        k.rod("brass", (x + c * 0.60, y - 0.10, zc + s * 0.60), (x + c * 0.76, y - 0.10, zc + s * 0.76), 0.022, 0.030, segs=8)
    # The prime meridian, let into the floor
    k.box("brass", x, 0.05, z + 0.012, 0.11, 4.3, 0.022)
    k.worker(x - 0.42, y - 0.50, z, face=62, pose="work", coat="umber", hat="none")
    k.worker(x + 0.98, y - 0.55, z, face=150, coat="charcoal", hat="none", holds="paper", pose="work")


def _great_refractor(k: InstrumentKit, z) -> None:
    eye, lens = Vector((-1.30, 0.74, z + 1.66)), Vector((1.72, -0.48, z + 4.66))
    p = lambda t: eye + (lens - eye) * t
    px, py = 0.12, 0.44
    k.cyl("limestone", px, py, z + 0.07, 0.74, 0.70, 0.14, segs=8)
    k.cyl("limestone", px, py, z + 0.19, 0.62, 0.60, 0.10, segs=8)
    k.cyl(GRANITE, px, py, z + 0.98, 0.50, 0.33, 1.50, segs=8)
    k.cyl("limestone", px, py, z + 1.77, 0.42, 0.42, 0.10, segs=8)
    # Cast-iron head, polar axis, declination axis and counterpoise
    k.cyl(ENAMEL, px, py, z + 1.95, 0.32, 0.24, 0.28, segs=12)
    k.rod(ENAMEL, (px, py - 0.30, z + 2.12), (px, py + 0.18, z + 2.78), 0.17, 0.14, segs=14)
    k.wheel("brass", px, py - 0.33, z + 2.16, 0.30, t=0.05, spokes=6)
    mid = p(0.46)
    far = Vector((px, py + 0.10, z + 2.70)) + (Vector((px, py + 0.10, z + 2.70)) - mid) * 1.5
    k.rod("iron", mid, far, 0.075, 0.055, segs=12)
    k.rod("iron", far, far + (far - mid) * 0.18, 0.18, 0.18, segs=16)
    # The tube in drawn lengths, with its finder
    for t0, t1, r0, r1 in ((0.03, 0.20, 0.135, 0.155), (0.20, 0.52, 0.175, 0.205), (0.52, 0.88, 0.205, 0.225), (0.88, 1.0, 0.262, 0.262)):
        k.rod("brass", p(t0), p(t1), r0, r1, segs=22)
    for t, r in ((0.20, 0.20), (0.36, 0.215), (0.46, 0.25), (0.56, 0.25), (0.72, 0.24), (0.88, 0.28), (0.99, 0.285)):
        k.rod(ENAMEL, p(t - 0.011), p(t + 0.011), r, segs=22)
    k.rod("glass", p(0.999), p(1.004), 0.245, segs=22)
    k.rod("coal", p(-0.03), p(0.03), 0.05, 0.075, segs=12)
    off = Vector((-0.17, -0.10, 0.20))
    k.rod("coal", p(0.05) + off, p(0.40) + off, 0.035, 0.050, segs=10)
    for d in (0, 60, 120):
        c, s = math.cos(math.radians(d)) * 0.24, math.sin(math.radians(d)) * 0.24
        q = p(0.09)
        k.beam("walnut", (q.x - c, q.y - 0.16, q.z - s), (q.x + c, q.y - 0.16, q.z + s), 0.03)
    # Driving clock with its governor on the side of the pier
    k.box("mahogany", 0.70, 0.12, z + 0.62, 0.34, 0.34, 0.50, bevel=0.015)
    k.box("glass", 0.70, -0.06, z + 0.62, 0.24, 0.02, 0.36)
    k.gear("brass", 0.70, -0.08, z + 0.60, 0.10, t=0.03, teeth=14, spokes=4)
    for s in (-1, 1):
        k.beam("brass", (0.70, 0.12, z + 1.16), (0.70 + s * 0.15, 0.12, z + 0.98), 0.035)
        k.ball("brass", 0.70 + s * 0.16, 0.12, z + 0.97, 0.065, detail=1)


def _observing_chair(k: InstrumentKit, z) -> None:
    y = 1.10
    for dy in (-0.30, 0.30):
        k.beam("mahogany", (-2.42, y + dy, z + 0.10), (-1.98, y + dy, z + 2.02), 0.065)
        k.beam("mahogany", (-1.22, y + dy, z + 0.10), (-1.98, y + dy, z + 1.72), 0.055)
        k.beam("mahogany", (-2.42, y + dy, z + 0.12), (-1.22, y + dy, z + 0.12), 0.06)
        for x in (-2.40, -1.26):
            k.wheel("iron", x, y + dy * 1.12, z + 0.07, 0.07, t=0.03, spokes=4)
    for i in range(9):
        t = i / 8
        k.box("oak", -2.38 + 0.38 * t, y, z + 0.24 + 1.66 * t, 0.15, 0.58, 0.035)
    k.box("madder", -1.78, y, z + 1.02, 0.46, 0.62, 0.08, bevel=0.02)
    k.beam("madder", (-2.00, y, z + 1.06), (-2.06, y, z + 1.50), 0.56, 0.07)
    k.beam("iron", (-1.62, y - 0.36, z + 0.98), (-1.62, y + 0.36, z + 0.98), 0.04)
    k.worker(-1.80, y - 0.05, z + 0.62, face=-12, pose="sit", coat="charcoal", hat="none", legs="umber")


def _photoheliograph(k: InstrumentKit, x, y, z) -> None:
    k.lathe("iron", x, y, z, [(0.34, 0), (0.34, 0.06), (0.14, 0.16), (0.10, 0.62), (0.16, 0.80), (0.16, 0.88)], segs=14)
    k.cyl("brass", x, y, z + 0.98, 0.09, 0.09, 0.26, segs=12, axis="Y")
    low, high = Vector((x + 0.52, y - 0.10, z + 0.78)), Vector((x - 0.46, y - 0.10, z + 1.70))
    p = lambda t: low + (high - low) * t
    k.beam("mahogany", p(-0.08), p(0.26), 0.40, 0.34)
    k.beam("brass", p(-0.09), p(-0.065), 0.44, 0.38)
    k.rod("cream", p(0.26), p(0.58), 0.15, 0.13, segs=16)
    k.rod("cream", p(0.58), p(0.98), 0.105, 0.105, segs=16)
    for t, r in ((0.27, 0.17), (0.58, 0.145), (0.97, 0.12)):
        k.rod("brass", p(t), p(t + 0.03), r, segs=16)
    k.worker(x + 0.92, y - 0.14, z, face=180, pose="work", coat="slateblue", hat="bowler", apron="linen")
    # Yesterday's sun, with its spots
    k.box("walnut", x + 0.44, 2.16, z + 1.62, 0.70, 0.05, 0.70), k.box("coal", x + 0.44, 2.13, z + 1.62, 0.60, 0.03, 0.60)
    k.cyl("sulphur", x + 0.44, 2.11, z + 1.62, 0.25, 0.25, 0.02, segs=28, axis="Y")
    for dx, dz, r in ((-0.08, 0.06, 0.045), (0.10, -0.08, 0.035)):
        k.cyl("umber", x + 0.44 + dx, 2.095, z + 1.62 + dz, r, r, 0.01, segs=10, axis="Y")


def _sidereal_clock(k: InstrumentKit, x, y, z) -> None:
    cx = x - 0.62
    k.box("mahogany", cx, 1.94, z + 0.98, 0.56, 0.34, 1.86, bevel=0.015)
    k.box("mahogany", cx, 1.90, z + 0.10, 0.68, 0.44, 0.20, bevel=0.015)
    k.box("walnut", cx, 1.80, z + 0.86, 0.36, 0.08, 1.00)
    k.box("glass", cx, 1.755, z + 0.86, 0.28, 0.02, 0.90)
    k.rod("brass", (cx, 1.74, z + 1.28), (cx + 0.05, 1.74, z + 0.62), 0.012)
    k.cyl("brass", cx + 0.05, 1.735, z + 0.58, 0.095, 0.095, 0.03, segs=18, axis="Y")
    k.dial(cx, 1.76, z + 1.60, 0.27, hour=5.6, ticks=24)
    k.plate("mahogany", [(-0.36, 0), (0.36, 0), (0.0, 0.20)], 1.92, 0.36, at=(cx, z + 1.91))
    k.box("mahogany", x + 0.50, 2.17, z + 1.62, 1.24, 0.05, 0.56), k.box("paper", x + 0.50, 2.14, z + 1.62, 1.14, 0.02, 0.46)
    k.text("SIDEREAL", x + 0.50, 2.125, z + 1.73, size=0.215, mat="coal", depth=0.003)
    k.text("TIME", x + 0.50, 2.125, z + 1.52, size=0.215, mat="coal", depth=0.003)
    # Chronograph: a paper-covered barrel turned by clockwork, pricked at each transit
    k.bench(x + 0.44, y, z, w=1.24, d=0.52, h=0.66, mat="mahogany")
    k.cyl("paper", x + 0.44, y, z + 0.94, 0.185, 0.185, 0.66, segs=24, axis="X")
    for i in range(7):
        k.ring("indigo", (x + 0.18 + 0.087 * i, y, z + 0.94), 0.187, 0.006, normal=(1, 0, 0.12), segs=20, tube=4)
    for s in (-1, 1):
        k.box("brass", x + 0.44 + s * 0.37, y, z + 0.86, 0.04, 0.30, 0.32)
    k.gear("brass", x + 0.98, y - 0.16, z + 0.90, 0.15, t=0.03, teeth=18, spokes=5)
    k.rod("brass", (x + 0.12, y - 0.24, z + 0.76), (x + 0.76, y - 0.24, z + 0.76), 0.012)
    k.box("brass", x + 0.40, y - 0.22, z + 0.82, 0.08, 0.08, 0.14)
    for i in range(3):
        k.cyl("glassgreen", x + 0.10 + 0.22 * i, y - 0.05, z + 0.28, 0.075, 0.075, 0.20, segs=10)
    k.worker(x + 1.36, y - 0.25, z, face=170, pose="work", coat="moss", hat="none")


def _chart_table(k: InstrumentKit, x, y, z) -> None:
    k.box("walnut", x, y, z + 0.56, 1.56, 0.80, 0.07, bevel=0.015)
    for s in (-1, 1):
        k.box("walnut", x + s * 0.62, y, z + 0.27, 0.10, 0.60, 0.54)
    k.box("walnut", x, y, z + 0.12, 1.2, 0.08, 0.08)
    tilt = math.radians(17)
    at = lambda u, v, up=0.0: (x + u, y + v * math.cos(tilt) - up * math.sin(tilt), z + 0.70 + v * math.sin(tilt) + up * math.cos(tilt))
    k.box("paper", *at(0, 0), 1.42, 0.78, 0.03, rot=(tilt, 0, 0))
    k.box("oak", *at(0, 0, -0.025), 1.50, 0.86, 0.03, rot=(tilt, 0, 0))
    n = (0, -math.sin(tilt), math.cos(tilt))
    for cx in (-0.35, 0.35):
        k.cyl(NIGHT, *at(cx, 0, 0.018), 0.32, 0.32, 0.010, segs=28, rot=(tilt, 0, 0))
        k.ring(STAR, at(cx, 0, 0.024), 0.20, 0.010, normal=n, tube=4)
        for i in range(8):
            a, q = i * 2.4 + cx, 0.06 + 0.22 * ((i * 7) % 9) / 9
            k.ball(STAR, *at(cx + math.cos(a) * q, math.sin(a) * q, 0.026), 0.024, detail=1)
    k.beam("brass", at(0.10, -0.10, 0.03), at(0.24, 0.12, 0.22), 0.018)
    k.beam("brass", at(0.34, -0.05, 0.03), at(0.24, 0.12, 0.22), 0.018)
    k.worker(x - 1.06, y + 0.06, z, face=0, pose="work", coat="indigo", hat="none")
    k.worker(x + 1.08, y + 0.10, z, face=180, pose="work", coat="umber", hat="none", legs="soot")


def _celestial_globe(k: InstrumentKit, x, y, z) -> None:
    zc = z + 0.62
    for i in range(4):
        a = math.radians(45 + 90 * i)
        k.beam("mahogany", (x + 0.20 * math.cos(a), y + 0.20 * math.sin(a), z), (x + 0.46 * math.cos(a), y + 0.46 * math.sin(a), zc - 0.04), 0.05)
    k.ring("mahogany", (x, y, z + 0.14), 0.24, 0.022, normal=(0, 0, 1), segs=16, tube=4)
    k.ball(NIGHT, x, y, zc, 0.37, detail=3)
    k.ring("mahogany", (x, y, zc - 0.01), 0.45, 0.045, normal=(0, 0, 1), segs=32, tube=4)
    k.ring("brass", (x, y, zc), 0.405, 0.022, normal=(0.35, -1, 0), segs=32)
    tilt = (0.30, -0.25, 1.0)
    k.ring("brass", (x, y, zc), 0.374, 0.008, normal=tilt, segs=32, tube=4)
    for i in range(34):
        a, h = i * 2.39996, 1 - 2 * (i + 0.5) / 34
        q = math.sqrt(1 - h * h)
        k.ball(STAR, x + 0.372 * q * math.cos(a), y + 0.372 * q * math.sin(a), zc + 0.372 * h, 0.016 + 0.010 * (i % 3), detail=1)
    k.worker(x + 0.84, y + 0.14, z, face=190, pose="work", coat="madder", skirt=True, hat="bonnet")


def _spectroscope(k: InstrumentKit, x, y, z) -> None:
    k.bench(x, y, z, w=1.40, d=0.60, h=0.52, mat="mahogany")
    c = (x + 0.10, y, z + 0.66)
    k.cyl("iron", c[0], c[1], z + 0.60, 0.22, 0.22, 0.06, segs=20)
    k.plate("glass", [(-0.10, 0), (0.10, 0), (0, 0.17)], y, 0.14, at=(c[0], z + 0.63))
    for a, L in ((172, 0.62), (28, 0.50)):
        d = (math.cos(math.radians(a)), -0.25 if a > 90 else -0.15)
        k.rod("brass", (c[0] + d[0] * 0.13, y + d[1] * 0.13, z + 0.72), (c[0] + d[0] * L, y + d[1] * L, z + 0.72), 0.045, 0.062, segs=12)
    # The solar spectrum thrown on a screen, crossed by its dark lines
    k.box("coal", x - 0.02, y + 0.26, z + 0.94, 1.20, 0.03, 0.30)
    for i, m in enumerate(("#9C3B34", "#C06A35", "#D9B64A", "#6E9A5E", "#4D8C96", "#3F5F96", "#6A4A83")):
        k.box(m, x - 0.50 + 0.16 * i, y + 0.24, z + 0.94, 0.16, 0.012, 0.21)
    for dx in (-0.43, -0.27, -0.16, 0.05, 0.12, 0.30):
        k.box("coal", x + dx, y + 0.232, z + 0.94, 0.012, 0.008, 0.21)
    k.worker(x - 0.96, y + 0.02, z, face=0, pose="work", coat="plum", hat="none", apron=None)


def _comet_seeker(k: InstrumentKit, x, y, z) -> None:
    head = (x, y, z + 0.66)
    for a in (90, 210, 330):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.beam("mahogany", (x + 0.36 * c, y + 0.32 * s, z), head, 0.065)
    k.cyl("brass", *head, 0.07, 0.07, 0.12, segs=12)
    lo, hi = Vector((x - 0.46, y - 0.06, z + 0.62)), Vector((x + 0.52, y - 0.02, z + 1.04))
    p = lambda t: lo + (hi - lo) * t
    k.rod("brass", p(0.10), p(0.80), 0.085, 0.10, segs=16)
    k.rod("mahogany", p(0.32), p(0.66), 0.108, segs=16)
    k.rod("brass", p(0.80), p(1.0), 0.125, segs=16)
    k.rod("coal", p(0.0), p(0.12), 0.035, 0.05, segs=10)
    k.crate(x + 0.42, y - 0.52, z, w=0.42, d=0.30, h=0.20, mat="mahogany")
    for i in range(4):
        k.cyl("brass", x + 0.28 + 0.095 * i, y - 0.52, z + 0.25, 0.034, 0.034, 0.09, segs=10)
    k.worker(x - 0.92, y + 0.08, z, face=5, pose="push", coat="moss", hat="cap")


def _observing_floor(k: InstrumentKit, z=0.0) -> None:
    _boards(k, z, ("#B8935E", "#AE8853", "#BF9B68"), 0.54)
    k.cyl("#5C7387", 0.0, 0.10, z + 0.008, 2.02, 2.02, 0.018, segs=48)
    k.cyl("#E3D9C2", 0.0, 0.10, z + 0.012, 1.86, 1.86, 0.020, segs=48)
    k.ring("brass", (0.0, 0.10, z + 0.022), 1.60, 0.02, normal=(0, 0, 1), segs=48, tube=4)
    for i in range(24):
        a = 2 * math.pi * i / 24
        k.box("#5C7387", 1.72 * math.cos(a), 0.10 + 1.72 * math.sin(a), z + 0.022, 0.16, 0.04, 0.008, rot=(0, 0, a))
    _observing_walls(k, z)
    _transit_circle(k, -3.6, 1.15, z)
    _great_refractor(k, z)
    _observing_chair(k, z)
    _photoheliograph(k, 1.42, 1.15, z)
    _sidereal_clock(k, 3.6, 1.15, z)
    _chart_table(k, 3.6, -0.95, z)
    _celestial_globe(k, 1.2, -0.95, z)
    _spectroscope(k, -1.60, -0.95, z)
    _comet_seeker(k, -3.6, -0.95, z)
    k.lantern(-4.9, 0.4, z + 3.0, 0.62)
    k.lantern(2.75, 0.4, z + 3.0, 0.62)
    k.lantern(4.7, 0.4, z + 3.0, 0.62)


# ---- Z = -3.4: Arkwell & Son, instrument makers -----------------------------------------------------------------------
LANDS = (
    ("#D3B064", [(-17, 15), (-10, 30), (-5, 36), (10, 37), (20, 32), (32, 31), (36, 22), (43, 12), (51, 11), (41, -2), (40, -15), (33, -27), (26, -34), (18, -34), (12, -17), (9, -1), (8, 4), (-8, 5), (-13, 9)]),
    ("#D3B064", [(44, -16), (50, -15), (47, -25), (44, -23)]),
    ("rose", [(-10, 36), (-9, 43), (-2, 44), (-4, 48), (3, 51), (8, 54), (12, 56), (20, 55), (28, 60), (18, 56), (10, 59), (5, 60), (12, 66), (25, 71), (40, 67), (60, 68), (60, 50), (50, 46), (40, 46), (30, 45), (27, 40), (22, 37), (19, 41), (13, 45), (17, 40), (15, 38), (9, 44), (3, 42), (0, 38)]),
    ("madder", [(-6, 50), (2, 51), (1, 54), (-2, 56), (-3, 59), (-7, 57), (-5, 54)]),
    ("#A7AE76", [(60, 68), (80, 73), (105, 77), (140, 73), (178, 68), (162, 58), (142, 58), (140, 50), (128, 41), (121, 38), (121, 30), (110, 20), (106, 10), (103, 2), (98, 10), (88, 21), (80, 14), (77, 8), (73, 18), (67, 25), (57, 25), (50, 30), (59, 22), (52, 16), (44, 12), (39, 21), (34, 29), (36, 36), (27, 38), (40, 42), (50, 46), (60, 50)]),
    ("tan", [(-80, -5), (-78, 8), (-72, 12), (-60, 9), (-50, 0), (-35, -6), (-39, -17), (-48, -27), (-58, -38), (-66, -46), (-69, -54), (-75, -48), (-71, -30), (-71, -18)]),
    ("#C98F6A", [(-80, 25), (-81, 31), (-70, 42), (-60, 47), (-56, 52), (-64, 60), (-78, 62), (-95, 60), (-125, 70), (-160, 70), (-165, 60), (-125, 48), (-117, 32), (-105, 20), (-90, 15), (-97, 27)]),
    ("cream", [(-45, 60), (-22, 70), (-20, 81), (-60, 82), (-70, 76), (-52, 68)]),
)


def _inside(poly, x, y) -> bool:
    hit = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            hit = not hit
    return hit


def _map_colour(lon: float, lat: float) -> str:
    if 78 < lon < 140 and abs(lat) < 78:
        return "#E9E0CC"  # bare plaster still waiting for its gores
    if abs(lat) > 84:
        return "cream"
    return next((m for m, poly in LANDS if _inside(poly, lon, lat)), "#9CBCB6")


def _terrestrial_globe(k: InstrumentKit, x, y, z) -> None:
    R, zc = 0.86, z + 1.16
    tilt = Matrix.Rotation(math.radians(14), 4, "Y")
    at = lambda lon, lat, r: Vector((x, y, zc)) + tilt @ Vector((math.cos(math.radians(lat)) * math.sin(math.radians(lon - 22)), -math.cos(math.radians(lat)) * math.cos(math.radians(lon - 22)), math.sin(math.radians(lat)))) * r
    n, m, seen = 72, 36, {}

    def vert(colour, lon, lat):
        key = (colour, (lon + 180) % 360 if abs(lat) < 90 else 0, lat)
        if key not in seen:
            seen[key] = k.bm(colour, smooth=True).verts.new(at(lon, lat, R))
        return seen[key]

    for i in range(n):
        for j in range(m):
            lo, la = -180 + 5 * i, -90 + 5 * j
            if at(lo + 2.5, la + 2.5, R).y > y + 0.45:
                continue
            colour = _map_colour(lo + 2.5, la + 2.5)
            corners = [(lo, la), (lo + 5, la), (lo + 5, la + 5), (lo, la + 5)]
            if la <= -90 + 1e-6:
                corners.pop(1)
            elif la >= 85:
                corners.pop()
            k.bm(colour, smooth=True).faces.new([vert(colour, a, b) for a, b in corners])
    for lat in (-30, 0, 30):
        pts = [at(lo, lat, R + 0.004) for lo in range(-66, 111, 11)]
        for p, q in zip(pts, pts[1:]):
            k.beam("umber" if lat else "madder", p, q, 0.008 if lat else 0.024)
    # Brass meridian, horizon ring and turned legs
    pole = tilt @ Vector((0, 0, 1))
    k.ring("brass", (x, y, zc), R + 0.06, 0.035, normal=(math.cos(math.radians(14)) * 0.94, -0.34, -math.sin(math.radians(14)) * 0.94), segs=48)
    k.rod("brass", Vector((x, y, zc)) + pole * R, Vector((x, y, zc)) + pole * (R + 0.14), 0.035, 0.02)
    k.ring("mahogany", (x, y, z + 0.62), 0.92, 0.07, normal=(0, 0, 1), segs=40, tube=4)
    for a in (35, 145, 215, 325):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.lathe("mahogany", x + 0.90 * c, y + 0.62 * s, z, [(0.05, 0), (0.075, 0.08), (0.04, 0.16), (0.075, 0.32), (0.05, 0.46), (0.07, 0.60)], segs=10)
    # A gore half laid, and the paster on her steps
    rows = [(at(108 - 9 * math.cos(math.radians(la)), la, R + 0.02), at(108 + 9 * math.cos(math.radians(la)), la, R + 0.02)) for la in range(5, 81, 15)]
    for (a, b), (c, d) in zip(rows, rows[1:]):
        k.sheet("#A7AE76" if rows.index((a, b)) % 2 else "#9CBCB6", a, b, d, c, nx=2, nz=1)
    k.ladder((x + 1.22, y - 0.12, z), (x + 1.04, y + 0.10, z + 0.92), w=0.34, rungs=4)
    k.box("timber", x + 1.18, y + 0.08, z + 0.50, 0.44, 0.40, 0.06)
    for dx in (-0.18, 0.18):
        k.box("timber", x + 1.18 + dx, y + 0.24, z + 0.25, 0.05, 0.05, 0.50)
    k.worker(x + 1.16, y + 0.06, z + 0.53, face=185, pose="reach", coat="teal", skirt=True, hat="bonnet", apron="cream")
    k.beam("timber", (x + 0.93, y + 0.10, z + 1.90), (x + 0.80, y + 0.02, z + 1.86), 0.05)


def _chronometer(k: InstrumentKit, x, y, z, s=1.0, hour=3.2) -> None:
    """Boxed ship's chronometer with its lid back."""
    k.box("mahogany", x, y, z + 0.06 * s, 0.22 * s, 0.20 * s, 0.12 * s)
    k.box("mahogany", x, y + 0.12 * s, z + 0.20 * s, 0.22 * s, 0.025, 0.18 * s, rot=(-0.25, 0, 0))
    tilt = (math.radians(38), 0, 0)
    k.cyl("brass", x, y - 0.02 * s, z + 0.135 * s, 0.092 * s, 0.092 * s, 0.05 * s, segs=14, rot=tilt)
    k.cyl("paper", x, y - 0.035 * s, z + 0.158 * s, 0.076 * s, 0.076 * s, 0.012 * s, segs=14, rot=tilt)
    a = hour / 12 * 2 * math.pi
    c = Vector((x, y - 0.042 * s, z + 0.167 * s))
    k.beam("coal", c, c + Vector((math.sin(a) * 0.062 * s, math.cos(a) * 0.05 * s, math.cos(a) * 0.04 * s)), 0.014 * s)


def _chronometer_trial(k: InstrumentKit, x, y, z) -> None:
    for r in range(3):
        k.box("walnut", x, y - 0.18 + 0.32 * r, z + 0.26 + 0.17 * r, 1.66, 0.32, 0.52 + 0.34 * r, bevel=0.01)
        k.box("brass", x, y - 0.345 + 0.32 * r, z + 0.47 + 0.34 * r, 1.60, 0.012, 0.05)
        for i in range(6):
            _chronometer(k, x - 0.68 + 0.272 * i, y - 0.18 + 0.32 * r, z + 0.52 + 0.34 * r, hour=2.4 + 1.7 * i + r)
    k.dial(x - 0.02, 2.15, z + 1.82, 0.23, hour=10.1)
    k.worker(x - 1.22, y - 0.34, z, face=25, pose="work", coat="umber", hat="none", holds="paper")


def _rating_oven(k: InstrumentKit, x, y, z) -> None:
    w, h = 1.16, 1.62
    k.box("iron", x, y + 0.14, z + 0.16 + h / 2, w, 0.62, h, bevel=0.02)
    k.box("brass", x, y + 0.12, z + h + 0.20, w + 0.12, 0.74, 0.08, bevel=0.015)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box("iron", x + sx * 0.50, y + 0.14 + sy * 0.24, z + 0.08, 0.09, 0.09, 0.16)
    # Gas burners below, chronometers glowing behind the glass
    for i in range(6):
        k.lathe("ember", x - 0.44 + 0.176 * i, y - 0.10, z + 0.04, [(0.035, 0), (0.045, 0.05), (0.01, 0.15)], segs=7)
    k.tube("brass", [(x - 0.60, y - 0.10, z + 0.04), (x + 0.90, y - 0.10, z + 0.04)], 0.022, segs=6)
    k.box("ochre", x, y - 0.17, z + 0.98, 0.98, 0.02, 1.22)
    for i in range(4):
        zs = z + 0.42 + 0.30 * i
        k.box("brass", x, y - 0.22, zs, 0.98, 0.16, 0.025)
        for j in range(5):
            _chronometer(k, x - 0.38 + 0.19 * j, y - 0.20, zs, s=0.78, hour=2.0 * j + i)
    for dx in (-0.52, 0.0, 0.52):
        k.box("brass", x + dx, y - 0.30, z + 0.98, 0.045, 0.03, 1.30)
    for dz in (0.34, 1.62):
        k.box("brass", x, y - 0.30, z + dz, 1.08, 0.03, 0.045)
    k.box("paper", x + 0.74, y - 0.06, z + 1.20, 0.13, 0.03, 0.80)
    k.rod("vermilion", (x + 0.74, y - 0.09, z + 0.90), (x + 0.74, y - 0.09, z + 1.38), 0.015)
    k.ball("vermilion", x + 0.74, y - 0.09, z + 0.87, 0.035, detail=1)
    k.tube("iron", [(x + 0.30, y + 0.30, z + h + 0.2), (x + 0.30, y + 0.30, z + 2.12), (x + 0.30, 2.6, z + 2.12)], 0.08, segs=10)
    k.worker(x - 0.92, y - 0.32, z, face=20, pose="work", coat="charcoal", hat="none", apron="umber")


def _sextant(k: InstrumentKit, x, y, z, r, mat="brass", arm=8.0) -> None:
    """Sextant seen from its face: a sixth of a circle with index arm and telescope, pivoted at `z`."""
    at = lambda deg, q: (x + math.cos(math.radians(deg)) * q, z + math.sin(math.radians(deg)) * q)
    k.plate(mat, [at(d, r) for d in range(234, 307, 6)] + [at(d, r * 0.80) for d in range(306, 233, -6)], y, 0.05)
    for d in (238, 302):
        p = at(d, r * 0.9)
        k.beam(mat, (x, y, z), (p[0], y, p[1]), 0.05, r * 0.15)
    p = at(270 + arm, r * 1.08)
    k.beam("vermilion", (x, y - 0.05, z), (p[0], y - 0.05, p[1]), 0.03, r * 0.13)
    k.cyl(mat, x, y - 0.05, z, r * 0.15, r * 0.15, 0.07, segs=14, axis="Y")
    k.rod("coal", (x - r * 0.52, y - 0.09, z - r * 0.34), (x + r * 0.10, y - 0.09, z - r * 0.34), r * 0.09, r * 0.12, segs=10)


def _sextant_bench(k: InstrumentKit, x, y, z) -> None:
    k.box("walnut", x, 2.15, z + 1.24, 1.84, 0.05, 0.86), k.box("#EFE4C8", x, 2.12, z + 1.24, 1.72, 0.03, 0.74)
    for dx, m, arm in ((-0.56, "brass", -14), (0.02, "coal", 12), (0.60, "brass", 18)):
        _sextant(k, x + dx, 2.06, z + 1.56, 0.56, mat=m, arm=arm)
    k.box("#33524C", x, 2.13, z + 1.86, 1.84, 0.05, 0.30), k.box("paper", x, 2.10, z + 1.86, 1.76, 0.03, 0.23)
    k.text("ARKWELL & SON", x, 2.08, z + 1.86, size=0.205, mat="coal", depth=0.003)
    k.bench(x + 0.08, y, z, w=1.56, d=0.56, h=0.60, vise=True)
    _sextant(k, x - 0.22, y - 0.12, z + 1.16, 0.48, arm=-10)
    k.box("iron", x - 0.22, y - 0.06, z + 0.70, 0.18, 0.12, 0.14)
    k.box("oak", x + 0.34, y - 0.06, z + 0.70, 0.40, 0.26, 0.10), k.cyl("brass", x + 0.34, y - 0.06, z + 0.79, 0.09, 0.09, 0.08, segs=14)
    k.worker(x + 1.10, y - 0.12, z, face=175, pose="work", coat="indigo", hat="none", apron="umber")
    k.worker(x - 1.00, y - 0.22, z, face=10, pose="work", coat="madder", hat="cap", apron="linen", holds="hammer")


def _treadle_lathe(k: InstrumentKit, x, y, z) -> None:
    for s in (-1, 1):
        k.plate(ENAMEL, [(-0.17, 0), (0.17, 0), (0.08, 0.58), (-0.08, 0.58)], y, 0.34, at=(x + s * 0.54, z))
    k.box(ENAMEL, x, y, z + 0.60, 1.36, 0.24, 0.12, bevel=0.015)
    k.wheel("vermilion", x - 0.16, y - 0.04, z + 0.31, 0.27, t=0.08, spokes=5, rim=0.22)
    k.beam("umber", (x - 0.42, y - 0.04, z + 0.36), (x - 0.42, y - 0.02, z + 0.84), 0.08, 0.04)
    k.box("timber", x + 0.10, y - 0.24, z + 0.05, 0.86, 0.26, 0.06)
    k.box("iron", x - 0.38, y, z + 0.76, 0.24, 0.24, 0.24, bevel=0.02), k.box("iron", x + 0.54, y, z + 0.74, 0.18, 0.22, 0.20, bevel=0.02)
    k.cyl("brass", x - 0.20, y, z + 0.85, 0.15, 0.15, 0.08, segs=18, axis="X")
    k.rod("brass", (x - 0.16, y, z + 0.85), (x + 0.46, y, z + 0.85), 0.085, 0.110, segs=16)
    for i in range(3):
        k.rod("brass", (x + 0.84 + 0.10 * i, y + 0.30, z), (x + 0.88 + 0.09 * i, y + 0.42, z + 1.00 - 0.12 * i), 0.045, segs=10)
    k.worker(x - 0.98, y - 0.02, z, face=0, pose="work", coat="moss", hat="cap", apron="linen")


def _dividing_engine(k: InstrumentKit, x, y, z) -> None:
    zt = z + 0.62
    for a in (30, 150, 270):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.beam("mahogany", (x + 0.52 * c, y + 0.44 * s, z), (x + 0.12 * c, y + 0.10 * s, zt - 0.08), 0.11)
    # The great toothed plate, divided once and copied for ever after
    k.cyl("brass", x, y, zt, 0.66, 0.66, 0.09, segs=48)
    k.cyl("paper", x, y, zt + 0.050, 0.62, 0.62, 0.012, segs=48), k.cyl("brass", x, y, zt + 0.058, 0.44, 0.44, 0.016, segs=40)
    for i in range(16):
        a = 2 * math.pi * i / 16
        k.box("coal", x + 0.53 * math.cos(a), y + 0.53 * math.sin(a), zt + 0.058, 0.12, 0.026, 0.006, rot=(0, 0, a))
    k.cyl("mahogany", x, y, zt + 0.10, 0.13, 0.10, 0.10, segs=16)
    # Tangent screw and the cutting frame that rules each line
    k.rod(ENAMEL, (x - 0.48, y - 0.70, zt), (x + 0.44, y - 0.70, zt), 0.050)
    k.wheel("mahogany", x - 0.54, y - 0.70, zt, 0.16, t=0.07, spokes=5, axis="X")
    k.box(ENAMEL, x, y - 0.58, zt + 0.17, 0.36, 0.14, 0.20)
    k.worker(x + 1.02, y - 0.04, z, face=190, pose="work", coat="slateblue", hat="none", apron="cream")


def _standard_compass(k: InstrumentKit, x, y, z) -> None:
    k.lathe("mahogany", x, y, z, [(0.24, 0), (0.24, 0.07), (0.17, 0.12), (0.15, 0.52), (0.21, 0.58), (0.21, 0.62)], segs=8)
    k.box("brass", x, y - 0.17, z + 0.34, 0.14, 0.03, 0.20)
    for s, m in ((-1, "vermilion"), (1, "moss")):
        k.beam("brass", (x + s * 0.16, y, z + 0.60), (x + s * 0.32, y, z + 0.60), 0.05)
        k.ball(m, x + s * 0.40, y, z + 0.66, 0.115)
    tilt = math.radians(34)
    n = (0, -math.sin(tilt), math.cos(tilt))
    c = Vector((x, y - 0.03, z + 0.74))
    k.cyl("brass", *c, 0.23, 0.24, 0.12, segs=24, rot=(tilt, 0, 0))
    k.cyl("paper", *(c + Vector(n) * 0.065), 0.205, 0.205, 0.012, segs=24, rot=(tilt, 0, 0))
    u, v = Vector((1, 0, 0)), Vector((0, math.cos(tilt), math.sin(tilt)))
    bm = k.bm("indigo")
    for i in range(16):
        a, r = 2 * math.pi * i / 16, (0.185, 0.10, 0.14, 0.10)[i % 4]
        tip = [c + Vector(n) * 0.075 + (u * math.sin(q) + v * math.cos(q)) * rr for q, rr in ((a - 0.24, 0.05), (a, r), (a + 0.24, 0.05))]
        bm.faces.new([bm.verts.new(p) for p in tip])
    # Compass cards being painted at the side
    k.box("oak", x - 0.80, y + 0.02, z + 0.50, 0.50, 0.50, 0.05), k.box("oak", x - 0.80, y + 0.02, z + 0.25, 0.10, 0.10, 0.50)
    for dx, dy, m in ((-0.10, -0.06, "indigo"), (0.12, 0.10, "madder")):
        k.cyl("paper", x - 0.80 + dx, y + 0.02 + dy, z + 0.535, 0.12, 0.12, 0.012, segs=16)
        for a in (0, 45, 90, 135):
            k.box(m, x - 0.80 + dx, y + 0.02 + dy, z + 0.545, 0.20, 0.022, 0.006, rot=(0, 0, math.radians(a)))
    k.box("timber", x - 1.26, y + 0.04, z + 0.21, 0.30, 0.30, 0.42)
    k.worker(x - 1.26, y + 0.04, z, face=0, pose="sit", coat="rose", skirt=True, hat="none", apron="cream")


def _naval_packing(k: InstrumentKit, x, y, z) -> None:
    k.crate(x + 0.04, y - 0.02, z, w=0.92, d=0.62, h=0.42)
    k.box("rope", x + 0.04, y - 0.02, z + 0.44, 0.80, 0.50, 0.08, bevel=0.03)
    for i in range(3):
        _chronometer(k, x - 0.24 + 0.28 * i, y, z + 0.46, hour=4 + i)
    k.text("H.M.S. TERN", x + 0.04, y - 0.345, z + 0.21, size=0.17, mat="coal", depth=0.003)
    k.box("oak", x + 0.62, y + 0.10, z + 0.40, 0.03, 0.62, 0.80, rot=(0, 0.22, 0))
    k.crate(x - 0.94, y - 0.30, z, w=0.50, d=0.44, h=0.40), k.crate(x - 0.92, y - 0.30, z + 0.42, w=0.36, d=0.32, h=0.26, mat="mahogany", rot=12)
    # A lieutenant signs for them
    k.worker(x + 0.94, y + 0.02, z, face=185, pose="work", coat="#2F3F5E", legs="cream", hat="none", holds="paper")
    hx, hy, hz = x + 0.90, y + 0.02, z + 1.29
    k.plate("coal", [(-0.24, -0.02), (0.24, -0.02), (0.10, 0.12), (0.0, 0.17), (-0.10, 0.12)], hy, 0.12, at=(hx, hz))
    k.box("brass", hx, hy - 0.07, hz + 0.07, 0.03, 0.02, 0.09)


def _instrument_floor(k: InstrumentKit, z=-3.4) -> None:
    _boards(k, z, ("#C0A67E", "#B59A70"), 0.62, along="Y")
    k.box("#DDE0CF", 0, 2.21, z + 1.6, 10.9, 0.04, 3.1)
    k.box("#5E7F78", 0, 2.17, z + 0.40, 10.9, 0.06, 0.80)
    k.box("cream", 0, 2.13, z + 0.83, 10.9, 0.10, 0.06)
    for i in range(14):
        k.box("#4E6D67", -5.2 + 0.8 * i, 2.135, z + 0.40, 0.09, 0.02, 0.76)
    for x in (-2.42, 0.18, 2.42, 4.98):
        _window(k, x, z + 0.98, 0.62 if x > 4 else 0.72, 0.92, frame="cream", rows=3, cols=3, arched=False)
    _chronometer_trial(k, -3.72, 1.15, z)
    _terrestrial_globe(k, -1.32, 1.12, z)
    _rating_oven(k, 1.34, 1.15, z)
    _sextant_bench(k, 3.72, 1.15, z)
    _treadle_lathe(k, 3.6, -0.95, z)
    _dividing_engine(k, 1.2, -0.95, z)
    _standard_compass(k, -1.2, -0.95, z)
    _naval_packing(k, -3.6, -0.95, z)
    # Pocket globes varnished and set on a shelf to dry
    k.box("walnut", -4.86, 2.02, z + 1.18, 0.94, 0.34, 0.07)
    for i, m in enumerate((NIGHT, "#9CBCB6", "#D8C79C")):
        k.lathe("mahogany", -5.14 + 0.29 * i, 2.02, z + 1.21, [(0.08, 0), (0.03, 0.04), (0.03, 0.10)], segs=10)
        k.ball(m, -5.14 + 0.29 * i, 2.02, z + 1.43, 0.13), k.ring("brass", (-5.14 + 0.29 * i, 2.02, z + 1.43), 0.14, 0.012, normal=(0.5, -1, 0.3), segs=18, tube=4)
    k.lantern(-4.9, 0.0, z + 3.05, 0.52)
    k.lantern(-2.45, -0.3, z + 3.05, 0.44)
    k.lantern(0.55, -0.3, z + 3.05, 0.44)


# ---- Z = -6.8: the computing office -----------------------------------------------------------------------------------
def _desk_lamp(k: InstrumentKit, x, y, z) -> None:
    k.lathe("brass", x, y, z, [(0.075, 0), (0.06, 0.03), (0.018, 0.06), (0.018, 0.20)], segs=10)
    k.lathe("glow", x, y, z + 0.18, [(0.05, 0), (0.05, 0.06)], segs=8)
    k.lathe("#3E7560", x, y, z + 0.20, [(0.13, 0), (0.11, 0.06), (0.04, 0.12)], segs=12)


def _chart_library(k: InstrumentKit, x, y, z) -> None:
    w, x0 = 2.10, x - 1.22
    k.box("walnut", x0 + w / 2, 2.08, z + 1.06, w, 0.20, 2.12)
    cols, rows = 6, 4
    for i in range(cols + 1):
        k.box("oak", x0 + w * i / cols, 1.92, z + 1.36, 0.045, 0.26, 1.50)
    for j in range(rows + 1):
        k.box("oak", x0 + w / 2, 1.92, z + 0.62 + 0.375 * j, w, 0.26, 0.045)
    for i in range(cols):
        for j in range(rows):
            for q in range(3 if (i * 5 + j * 3) % 7 else 2):
                cx = x0 + w * (i + 0.5) / cols + (-0.082, 0.082, 0.0)[q]
                k.cyl(("paper", "cream", "linen", "#D8B98A", "#B9C6C0")[(i + 2 * j + 3 * q) % 5], cx, 1.84, z + 0.725 + 0.375 * j + (0.0, 0.0, 0.140)[q], 0.076, 0.076, 0.34, segs=12, axis="Y")
    # Plan chest with a chart of the Channel opened out on it
    k.box("mahogany", x, y + 0.24, z + 0.31, 1.62, 0.62, 0.62, bevel=0.015)
    for j in range(4):
        k.box("walnut", x, y - 0.08, z + 0.11 + 0.14 * j, 1.52, 0.02, 0.115)
        for s in (-1, 1):
            k.box("brass", x + s * 0.42, y - 0.10, z + 0.11 + 0.14 * j, 0.12, 0.02, 0.035)
    tilt = 0.30
    k.box("paper", x + 0.05, y + 0.16, z + 0.74, 1.10, 0.62, 0.015, rot=(tilt, 0, 0))
    lie = lambda u, v: (x + 0.05 + u, y + 0.16 + v * math.cos(tilt) - 0.01, z + 0.755 + v * math.sin(tilt))
    for pts, m in (([(-0.5, 0.2), (-0.3, 0.1), (-0.1, 0.16), (0.1, 0.08), (0.3, 0.14), (0.5, 0.1)], "moss"), ([(-0.5, -0.2), (-0.25, -0.12), (0, -0.2), (0.2, -0.1), (0.5, -0.16)], "madder")):
        for p, q in zip(pts, pts[1:]):
            k.beam(m, lie(*p), lie(*q), 0.035, 0.006)
    k.ladder((x + 0.92, 1.05, z), (x + 0.80, 1.72, z + 1.95), w=0.34, rungs=7, mat="oak")
    k.worker(x + 0.90, 1.02, z + 0.42, face=120, pose="reach", coat="weld", hat="none")


def _tide_predictor(k: InstrumentKit, x, y, z) -> None:
    w, y1 = 1.56, y + 0.12
    k.box("iron", x, y1, z + 0.09, w + 0.14, 0.56, 0.18, bevel=0.02)
    for s in (-1, 1):
        k.box(ENAMEL, x + s * w / 2, y1, z + 1.00, 0.12, 0.14, 1.66)
        k.ball("brass", x + s * w / 2, y1, z + 1.92, 0.10)
    for dz in (0.74, 1.78):
        k.box(ENAMEL, x, y1, z + dz, w, 0.12, 0.12)
    # One wire passes over and under every pulley and sums the tides
    n, path = 5, [(x - w / 2 + 0.10, y1 - 0.15, z + 0.80)]
    for i in range(n):
        px, up = x - 0.56 + 0.28 * i, i % 2 == 0
        zc = z + (1.56 if up else 1.02)
        k.cyl("brass", px, y1 - 0.12, zc, 0.145, 0.145, 0.06, segs=24, axis="Y")
        k.cyl("madder" if up else "indigo", px, y1 - 0.16, zc, 0.075, 0.075, 0.03, segs=16, axis="Y")
        path += [(px - 0.150, y1 - 0.15, zc), (px, y1 - 0.15, zc + (0.150 if up else -0.150)), (px + 0.150, y1 - 0.15, zc)]
    k.tube("cream", path + [(x + w / 2 - 0.10, y1 - 0.15, z + 0.80)], 0.018, segs=5, joints=False)
    k.dial(x + 0.28, y1 - 0.13, z + 1.58, 0.13, hour=2.2, ticks=0), k.dial(x - 0.28, y1 - 0.13, z + 1.58, 0.13, hour=8.4, ticks=0)
    # The curve of high and low water drawn on a drum
    k.cyl("paper", x, y - 0.24, z + 0.48, 0.23, 0.23, 1.06, segs=24, axis="X")
    for s in (-1, 1):
        k.cyl("brass", x + s * 0.56, y - 0.24, z + 0.48, 0.26, 0.26, 0.06, segs=24, axis="X")
        k.box("iron", x + s * 0.64, y - 0.24, z + 0.26, 0.09, 0.12, 0.52)
    pts = []
    for i in range(22):
        a = 0.55 + 0.42 * math.sin(i * 0.95)
        pts.append((x - 0.48 + 0.0457 * i, y - 0.24 - 0.235 * math.cos(a), z + 0.48 + 0.235 * math.sin(a)))
    k.tube("indigo", pts, 0.020, segs=4, joints=False)
    k.worker(x - 1.08, y - 0.40, z, face=15, pose="work", coat="slateblue", hat="none", holds="paper")


def _grand_orrery(k: InstrumentKit, x, y, z) -> None:
    R, zt = 1.06, z + 0.88
    for i in range(6):
        a = math.radians(30 + 60 * i)
        k.lathe("mahogany", x + 0.84 * math.cos(a), y + 0.84 * math.sin(a), z, [(0.06, 0), (0.09, 0.08), (0.05, 0.18), (0.09, 0.42), (0.07, 0.52)], segs=8)
    k.cyl(NIGHT, x, y, z + 0.68, R, R, 0.34, segs=12, rot=(0, 0, math.radians(15)))
    k.cyl("brass", x, y, z + 0.50, R + 0.04, R + 0.04, 0.07, segs=12, rot=(0, 0, math.radians(15)))
    k.cyl("brass", x, y, zt - 0.02, R + 0.05, R + 0.05, 0.08, segs=36)
    k.cyl("cream", x, y, zt + 0.024, R - 0.10, R - 0.10, 0.012, segs=36)
    for i in range(12):
        a = math.radians(30 * i)
        if math.sin(a) < 0.3:
            k.ball("brass", x + math.cos(a) * R * 0.975, y + math.sin(a) * R * 0.975, z + 0.68, 0.075, detail=1, smooth=False)
    # Armillary hoops
    for turn in (24, -40):
        k.ring("brass", (x, y, zt), R + 0.01, 0.040, normal=(math.sin(math.radians(turn)), -math.cos(math.radians(turn)), 0), segs=32, arc=(0, 180))
    # Sun and planets on their arms
    zs = z + 1.42
    k.rod("brass", (x, y, zt), (x, y, zs), 0.060, 0.045)
    k.gear("brass", x, y, zt + 0.10, 0.30, t=0.07, teeth=16, spokes=5, axis="Z")
    k.ball("glow", x, y, zs, 0.21)
    for i in range(10):
        a = 2 * math.pi * i / 10 + 0.1
        k.plate("brass", [(math.cos(a - 0.16) * 0.21, math.sin(a - 0.16) * 0.21), (math.cos(a) * 0.36, math.sin(a) * 0.36), (math.cos(a + 0.16) * 0.21, math.sin(a + 0.16) * 0.21)], y, 0.03, at=(x, zs))
    planets = ((0.52, 212, 1.24, 0.060, "tan"), (0.62, 322, 1.26, 0.075, "cream"), (0.78, 238, 1.16, 0.095, "#5E8FA0"), (0.80, 292, 1.12, 0.080, "vermilion"),
               (1.00, 190, 1.34, 0.165, "#C99B6B"), (1.14, 350, 1.36, 0.135, "sulphur"))
    for r, az, h, pr, m in planets:
        px, py = x + r * math.cos(math.radians(az)), y + r * math.sin(math.radians(az))
        k.beam("brass", (x, y, zt + 0.16), (px, py, zt + 0.16), 0.040)
        k.rod("brass", (px, py, zt + 0.15), (px, py, z + h), 0.022, segs=6)
        k.ball(m, px, py, z + h, pr)
        if m == "sulphur":
            k.ring("brass", (px, py, z + h), 0.235, 0.028, normal=(0.25, -0.45, 1), segs=24, tube=4)
        if m == "#5E8FA0":
            k.ball("cream", px + 0.17, py, z + h + 0.05, 0.040, detail=1)


def _seismograph(k: InstrumentKit, x, y, z) -> None:
    k.box(GRANITE, x + 0.52, y + 0.34, z + 0.98, 0.42, 0.42, 1.96, bevel=0.03)
    k.box("limestone", x, y + 0.10, z + 0.24, 1.56, 0.80, 0.48, bevel=0.03)
    # Horizontal pendulum hung from the pier
    k.rod("iron", (x + 0.42, y + 0.12, z + 1.72), (x - 0.44, y + 0.02, z + 1.26), 0.028)
    k.rod("brass", (x + 0.36, y + 0.10, z + 1.26), (x - 0.66, y + 0.02, z + 1.26), 0.035)
    k.cyl("vermilion", x - 0.36, y + 0.02, z + 1.26, 0.17, 0.17, 0.26, segs=20, axis="X")
    k.rod("brass", (x - 0.66, y + 0.02, z + 1.26), (x - 0.50, y - 0.14, z + 1.02), 0.025)
    # Smoked drum with the last shock scratched on it
    xc, zc = x - 0.12, z + 0.78
    k.cyl("coal", xc, y - 0.08, zc, 0.27, 0.27, 0.84, segs=26, axis="X")
    for s in (-1, 1):
        k.cyl("brass", xc + s * 0.45, y - 0.08, zc, 0.29, 0.29, 0.06, segs=26, axis="X")
    pts = []
    for i in range(21):
        a = 0.42 + (0.05 + 0.42 * math.exp(-((i - 8) / 3.5) ** 2)) * (1 if i % 2 else -1)
        pts.append((xc - 0.40 + 0.04 * i, y - 0.08 - 0.278 * math.cos(a), zc + 0.278 * math.sin(a)))
    k.tube("paper", pts, 0.016, segs=4, joints=False)
    # A long record pinned to the wall
    k.box("paper", x - 0.10, 2.17, z + 1.62, 1.24, 0.02, 0.50)
    pts = [(x - 0.66 + 0.056 * i, 2.155, z + 1.62 + (0.19 * math.exp(-((i - 7) / 4.0) ** 2) + 0.02) * (1 if i % 2 else -1)) for i in range(21)]
    k.tube("madder", pts, 0.016, segs=4, joints=False)
    k.worker(x + 1.14, y - 0.30, z, face=175, pose="work", coat="indigo", hat="none", legs="umber")


def _papers(k: Kit, x, y, z, n=2, spread=0.14) -> None:
    for i in range(n):
        k.box("paper", x + k.rng.uniform(-spread, spread), y + k.rng.uniform(-0.05, 0.05), z + 0.008 + 0.007 * i, 0.26, 0.19, 0.006, rot=(0, 0, k.rng.uniform(-0.25, 0.25)))


def _computers_table(k: InstrumentKit, x, y, z) -> None:
    k.box("mahogany", x, y, z + 0.54, 1.72, 0.66, 0.06, bevel=0.015)
    k.box("#4F7461", x, y, z + 0.575, 1.60, 0.56, 0.008)
    for s in (-1, 1):
        k.lathe("mahogany", x + s * 0.74, y, z, [(0.12, 0), (0.05, 0.06), (0.075, 0.26), (0.045, 0.50)], segs=10)
    for dx in (-0.46, 0.44):
        _papers(k, x + dx, y - 0.10, z + 0.58)
    _desk_lamp(k, x, y + 0.02, z + 0.58)
    for dx, h in ((0.17, 0.05), (0.17, 0.10), (-0.18, 0.05)):
        k.box(("madder", "moss", "indigo")[int(h * 20 + (dx > 0)) % 3], x + dx, y + 0.16, z + 0.55 + h, 0.20, 0.15, 0.045)
    for dx, coat, hat in ((-0.46, "plum", "none"), (0.46, "teal", "none")):
        k.box("oak", x + dx, y + 0.56, z + 0.21, 0.32, 0.30, 0.42)
        k.worker(x + dx, y + 0.54, z, face=270, pose="sit", coat=coat, skirt=True, hat=hat)
        k.ball("umber", x + dx, y + 0.63, z + 1.11, 0.06, detail=1)
        k.box("cream", x + dx, y + 0.43, z + 0.86, 0.12, 0.02, 0.05)


def _difference_engine(k: InstrumentKit, x, y, z) -> None:
    w = 1.16
    k.box("mahogany", x, y, z + 0.07, w + 0.12, 0.56, 0.14, bevel=0.02)
    for dz in (0.17, 0.74):
        k.box("brass", x, y, z + dz, w, 0.46, 0.06)
    k.box("umber", x, y + 0.16, z + 0.45, w - 0.10, 0.04, 0.50)
    for i in range(5):
        cx = x - 0.44 + 0.22 * i
        for j in range(4):
            k.cyl("brass" if (i + j) % 3 else "paper", cx, y - 0.10, z + 0.265 + 0.125 * j, 0.092, 0.092, 0.095, segs=14)
    k.gear("iron", x + w / 2 + 0.09, y - 0.02, z + 0.50, 0.21, t=0.07, teeth=14, spokes=5, axis="X")
    k.rod("mahogany", (x + w / 2 + 0.12, y - 0.18, z + 0.66), (x + w / 2 + 0.32, y - 0.18, z + 0.66), 0.035)
    k.worker(x + w / 2 + 0.58, y + 0.00, z, face=190, pose="work", coat="umber", hat="none")


def _log_desk(k: InstrumentKit, x, y, z) -> None:
    """Double sloping desk where two clerks work the same sum independently and compare."""
    for s in (-1, 1):
        k.box("oak", x + s * 0.19, y, z + 0.76, 0.42, 0.66, 0.035, rot=(0, s * 0.42, 0))
        _on = lambda u, v, s=s: (x + s * (0.19 + u), y + v, z + 0.785 - u * 0.44)
        k.box("paper", *_on(0.02, 0.0), 0.28, 0.40, 0.010, rot=(0, s * 0.42, 0))
        for dy in (-0.28, 0.28):
            k.box("oak", x + s * 0.34, y + dy, z + 0.33, 0.055, 0.055, 0.66)
        sx = x + s * 0.76
        k.cyl("oak", sx, y, z + 0.60, 0.15, 0.15, 0.05, segs=12)
        for a in (45, 135, 225, 315):
            c, t = math.cos(math.radians(a)), math.sin(math.radians(a))
            k.beam("oak", (sx + 0.08 * c, y + 0.08 * t, z + 0.60), (sx + 0.16 * c, y + 0.16 * t, z), 0.045)
        k.worker(sx, y, z + 0.20, face=180 if s > 0 else 0, pose="sit", coat=("charcoal", "madder")[s > 0], hat="none")
    k.box("oak", x, y, z + 0.60, 0.60, 0.60, 0.04)
    k.box("oak", x, y, z + 0.86, 0.12, 0.66, 0.035)
    k.cyl("coal", x, y - 0.16, z + 0.91, 0.035, 0.03, 0.07, segs=8)
    for s in (-1, 1):
        k.rod("cream", (x, y - 0.16, z + 0.93), (x + s * 0.07, y - 0.14, z + 1.12), 0.010, 0.020, segs=5)


def _almanac_office(k: InstrumentKit, x, y, z) -> None:
    k.box("oak", x, y, z + 0.44, 1.30, 0.56, 0.06, bevel=0.01)
    for s in (-1, 1):
        k.box("oak", x + s * 0.56, y, z + 0.21, 0.08, 0.48, 0.42)
    # Letter-copying press
    px = x - 0.30
    k.box("iron", px, y, z + 0.50, 0.46, 0.34, 0.05), k.box("paper", px, y, z + 0.55, 0.36, 0.26, 0.05), k.box("iron", px, y, z + 0.60, 0.40, 0.30, 0.04)
    k.ring("iron", (px, y, z + 0.52), 0.22, 0.028, segs=14, tube=5, arc=(0, 180))
    k.rod("brass", (px, y, z + 0.60), (px, y, z + 0.90), 0.024)
    k.beam("iron", (px - 0.26, y, z + 0.90), (px + 0.26, y, z + 0.90), 0.035)
    for s in (-1, 1):
        k.ball("brass", px + s * 0.27, y, z + 0.90, 0.055, detail=1)
    # Almanacs tied in parcels for every ship in the fleet
    for i, (dx, dz) in enumerate(((0.14, 0), (0.42, 0), (0.28, 1), (0.16, 1))):
        k.box("#5F7F9A" if i % 2 else "#C2876A", x + dx, y + 0.02 * (i % 2), z + 0.545 + 0.145 * dz, 0.25, 0.32, 0.13)
        k.box("cream", x + dx, y + 0.02 * (i % 2) - 0.165, z + 0.545 + 0.145 * dz, 0.23, 0.008, 0.10)
        k.box("rope", x + dx, y + 0.02 * (i % 2), z + 0.545 + 0.145 * dz, 0.02, 0.35, 0.14)
    k.box("paper", x, y - 0.30, z + 0.26, 1.16, 0.02, 0.28)
    k.text("ALMANACS", x, y - 0.315, z + 0.26, size=0.22, mat="coal", depth=0.003)
    k.worker(x - 1.00, y + 0.02, z, face=0, pose="work", coat="slateblue", hat="none", apron="umber")


def _computing_floor(k: InstrumentKit, z=-6.8) -> None:
    for i in range(13):
        for j in range(5):
            if (i + j) % 2:
                k.box("#9FA097", -4.74 + 0.84 * i, -1.72 + 0.86 * j, z + 0.004, 0.84, 0.86, 0.008)
    k.box("madder", 1.2, 0.80, z + 0.012, 3.10, 2.5, 0.012), k.box("#D8B870", 1.2, 0.80, z + 0.016, 2.80, 2.2, 0.012), k.box("#7E3B34", 1.2, 0.80, z + 0.020, 2.50, 1.9, 0.012)
    k.box("#B4C3C1", 0, 2.21, z + 1.6, 10.9, 0.04, 3.1)
    k.box("walnut", 0, 2.16, z + 0.34, 10.9, 0.08, 0.68), k.box("oak", 0, 2.12, z + 0.70, 10.9, 0.12, 0.06)
    for x in (-2.38, 0.0, 2.46, 5.2):
        k.box("walnut", x, 2.10, z + 1.5, 0.20, 0.18, 3.0, bevel=0.015)
        k.box("brass", x, 2.08, z + 1.90, 0.26, 0.24, 0.07)
    _chart_library(k, -3.72, 1.15, z)
    _tide_predictor(k, -1.20, 1.15, z)
    _grand_orrery(k, 1.22, 1.10, z)
    _seismograph(k, 3.72, 1.15, z)
    _computers_table(k, 3.6, -0.98, z)
    _difference_engine(k, 1.05, -1.15, z)
    _log_desk(k, -1.00, -0.95, z)
    _almanac_office(k, -3.6, -0.95, z)
    for x in (-2.45, 0.05, 2.45, 4.85):
        k.rod("brass", (x, -0.05, z + 3.05), (x, -0.05, z + 2.50), 0.014, segs=6)
        k.lathe("#3E7560", x, -0.05, z + 2.34, [(0.22, 0), (0.17, 0.08), (0.05, 0.18)], segs=14)
        k.cyl("glow", x, -0.05, z + 2.33, 0.07, 0.09, 0.08, segs=10)


# ---- Beyond the wall: Greenwich Park ----------------------------------------------------------------------------------
def _park(k: InstrumentKit) -> None:
    k.street_and_earth(traffic=False)
    k.box("grass", 7.95, 1.55, 0.03, 2.05, 1.8, 0.08, bevel=0.02)
    k.tree(8.35, 1.70, 0.05, s=1.45)
    for i in range(7):
        k.rod("iron", (7.0 + 0.32 * i, 0.60, 0), (7.0 + 0.32 * i, 0.60, 0.42), 0.014, segs=5)
    k.beam("iron", (6.95, 0.60, 0.36), (8.95, 0.60, 0.36), 0.025)
    # A penny a look through the showman's telescope
    tx, ty = 7.20, -1.05
    for a in (90, 210, 330):
        k.beam("oak", (tx + 0.34 * math.cos(math.radians(a)), ty + 0.30 * math.sin(math.radians(a)), 0), (tx, ty, 0.90), 0.045)
    k.rod("brass", (tx - 0.52, ty, 0.82), (tx + 0.36, ty, 1.26), 0.055, 0.080, segs=14)
    k.rod("madder", (tx + 0.34, ty, 1.25), (tx + 0.62, ty, 1.39), 0.105, segs=14)
    k.worker(tx - 0.92, ty + 0.02, 0.07, face=0, pose="work", coat="teal", skirt=True, hat="bonnet")
    k.box("cream", 8.30, -1.62, 0.52, 0.64, 0.04, 0.62, rot=(0.12, 0, 0))
    k.box("umber", 8.30, -1.58, 0.52, 0.70, 0.03, 0.68, rot=(0.12, 0, 0))
    k.text("THE", 8.30, -1.685, 0.72, size=0.13, mat="madder"), k.text("MOON", 8.30, -1.665, 0.55, size=0.19, mat="madder"), k.text("1d.", 8.30, -1.645, 0.36, size=0.16, mat="coal")
    k.worker(8.28, -0.92, 0.0, face=250, pose="reach", coat="madder", hat="topper")
    k.worker(6.32, 0.55, 0.07, face=300, pose="stride", coat="charcoal", hat="topper")
    k.worker(6.62, 0.95, 0.07, face=290, coat="plum", skirt=True, hat="bonnet")
    k.lamp(6.30, 1.80, 0.07)


def build_district_cutaway(coll) -> List[object]:
    """Build the Greenwich Observatory section into `coll`."""
    k = InstrumentKit(coll, "Ch07")
    _shell(k)
    _roof(k)
    _observing_floor(k, coords.Z0)
    _instrument_floor(k, coords.Z1)
    _computing_floor(k, coords.Z2)
    _park(k)
    k.finish()
    ak.add_elevator_shaft(coll, "Ch07")
    return list(coll.objects)
