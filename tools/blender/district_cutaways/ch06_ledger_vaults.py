"""District cutaway ch06: Royal Ledger Vaults, the Bank (data structures).

A fortress of dressed stone. The front half of the rotunda is cut away, so the coffered dome stands open over the hall.

  Z =  0.0  Banking hall: long mahogany counter with brass grilles, clerks paying out and weighing gold, chief
            cashier's rostrum, governor's fireside, merchants' globe, writing table, round settee, bullion porters.
  Z = -3.4  Counting house: pneumatic tubes, wall of labelled drawers, difference engine, ledgers on rolling racks,
            copying press, high sloping desks, ticker.
  Z = -6.8  Bullion vault: the great round door standing open, gold racks, coin cage, safe maker, gold trolley on
            rails, coin tellers, strongboxes and the watchman's dog.

Exposes `build_district_cutaway(coll)`.
"""

from __future__ import annotations

import math
import os
import sys

_BLENDER_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bmesh
from mathutils import Matrix

import coords
import engraving_style as es
from victorian_kit import Kit
from district_cutaways import _arch_kit as ak

PI = math.pi

GOLD = "#E0B044"
GRANITE, GRANITE_D, GRANITE_L = "#8D8980", "#77736B", "#A29D92"
MARBLE = "#EDE6D8"
SCAGLIOLA = "#A8604C"      # red marbled columns
GREEN = "#3F5B4B"          # counting-house walls
BAIZE = "#4F7A5C"
COFFER = "#8FA6B4"
CLEAR = "#D4E0DE"


class _Bank(Kit):
    """`Kit` with the furniture of a bank."""

    def quad(self, mat, pts) -> None:
        bm = self.bm(mat)
        bm.faces.new([bm.verts.new(p) for p in pts])

    def _wheels(self, at, face, s, spots, r, mat="umber"):
        """As in `Kit`, but turned at full size and then scaled: the kit's gear has a smallest hub, which at the scale
        of the atlas would fill the whole wheel."""
        for f, l in spots:
            tmp = bmesh.new()
            ak.add_gear(tmp, 0, 0, 0, r, 0.055, teeth=0, spokes=10, axis="Y")
            bmesh.ops.transform(tmp, matrix=Matrix.Translation(at(f, l, r)) @ Matrix.Rotation(math.radians(face), 4, "Z") @ Matrix.Scale(s, 4), verts=tmp.verts)
            ak._merge_bm(self.bm(mat), tmp)

    def turned(self, matrix: Matrix) -> None:
        """Move everything built so far: lets a door leaf be modelled flat and then swung open."""
        for bm in self._bms.values():
            bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)

    def bar(self, x, y, z, l=0.30, w=0.14, h=0.10, along="X") -> None:
        """Gold bar with sloping sides."""
        bm = self.bm(GOLD)
        t = 0.72
        lo = [(-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2)]
        hi = [(-l / 2 * 0.88, -w / 2 * t), (l / 2 * 0.88, -w / 2 * t), (l / 2 * 0.88, w / 2 * t), (-l / 2 * 0.88, w / 2 * t)]
        if along == "Y":
            lo, hi = [(b, a) for a, b in lo], [(b, a) for a, b in hi]
        a = [bm.verts.new((x + p, y + q, z)) for p, q in lo]
        b = [bm.verts.new((x + p, y + q, z + h)) for p, q in hi]
        bm.faces.new(list(reversed(a)))
        bm.faces.new(b)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((a[i], a[j], b[j], b[i]))

    def bars(self, x, y, z, nx=3, ny=2, nz=3, l=0.30, w=0.15, h=0.10) -> None:
        """Pyramid of gold bars, layers narrowing upwards."""
        for k in range(nz):
            m = nx - k
            for i in range(max(1, m)):
                for j in range(ny):
                    self.bar(x + (i - (m - 1) / 2) * l * 1.06, y + (j - (ny - 1) / 2) * w * 1.08, z + k * h * 1.02, l, w, h)

    def coin_bag(self, x, y, z, s=1.0, mark=True) -> None:
        self.lathe("linen", x, y, z, [(0.12 * s, 0), (0.17 * s, 0.08 * s), (0.16 * s, 0.20 * s), (0.06 * s, 0.29 * s), (0.10 * s, 0.37 * s)], segs=10)
        self.cyl("madder", x, y, z + 0.29 * s, 0.075 * s, 0.075 * s, 0.035 * s, segs=10)

    def coins(self, x, y, z, n=4, r=0.055) -> None:
        self.cyl(GOLD, x, y, z + n * 0.025, r, r, n * 0.05, segs=12)

    def ledger(self, x, y, z, w=0.42, d=0.30, mat="crimson") -> None:
        """Open account book lying flat."""
        self.box(mat, x, y, z + 0.012, w * 1.08, d * 1.08, 0.024)
        for s in (-1, 1):
            self.box("paper", x + s * w * 0.25, y, z + 0.045, w * 0.48, d, 0.045, rot=(0, -s * 0.10, 0))

    def spines(self, x0, x1, y, z, h, d=0.24) -> None:
        """Row of fat ledgers on a shelf."""
        mats = ("madder", GREEN, "tan", "indigo", "mahogany", "oak")
        x, i = x0, self.rng.randrange(6)
        while x < x1 - 0.10:
            w = min(self.rng.choice((0.13, 0.16, 0.19)), x1 - x)
            hh = h * self.rng.choice((0.80, 0.88, 0.94))
            self.box(mats[i % 6], x + w / 2, y, z + hh / 2, w * 0.94, d, hh)
            self.box("paper", x + w / 2, y - d / 2 - 0.004, z + hh * 0.62, w * 0.60, 0.012, hh * 0.24)
            x, i = x + w, i + 1 + self.rng.randrange(3)

    def stool(self, x, y, z, h=0.42) -> None:
        self.cyl("mahogany", x, y, z + h - 0.02, 0.15, 0.15, 0.05, segs=12)
        for a in (0.8, 2.4, 3.9, 5.5):
            self.beam("oak", (x + math.cos(a) * 0.08, y + math.sin(a) * 0.08, z + h - 0.03), (x + math.cos(a) * 0.16, y + math.sin(a) * 0.16, z), 0.035)

    def green_lamp(self, x, y, z) -> None:
        """Brass desk lamp under a green shade."""
        self.lathe("brass", x, y, z, [(0.07, 0), (0.06, 0.03), (0.018, 0.06), (0.018, 0.24)], segs=10)
        self.lathe(BAIZE, x, y, z + 0.21, [(0.13, 0), (0.05, 0.10)], segs=12)

    def pendant(self, x, y, z_top, drop, shade=BAIZE) -> None:
        self.beam("brass", (x, y, z_top), (x, y, z_top - drop), 0.025)
        self.lathe(shade, x, y, z_top - drop - 0.12, [(0.25, 0), (0.09, 0.13), (0.03, 0.17)], segs=14)
        self.ball("glow", x, y, z_top - drop - 0.13, 0.08, detail=1)

    def statue(self, x, y, z, h=1.0, mat=MARBLE, attr="trident") -> None:
        """Draped classical figure on `z`, facing the viewer."""
        s = h / 1.35
        self.lathe(mat, x, y, z, [(0.24 * s, 0), (0.19 * s, 0.20 * s), (0.15 * s, 0.62 * s), (0.18 * s, 0.86 * s), (0.17 * s, 1.02 * s), (0.06 * s, 1.08 * s)], segs=10)
        self.beam(mat, (x - 0.17 * s, y - 0.02, z + 0.86 * s), (x + 0.12 * s, y - 0.12 * s, z + 0.30 * s), 0.09 * s)
        self.ball(mat, x, y, z + 1.20 * s, 0.11 * s, sz=1.15)
        self.lathe(mat, x, y, z + 1.26 * s, [(0.12 * s, 0), (0.10 * s, 0.08 * s), (0.02 * s, 0.14 * s)], segs=10)
        for sx, hz in ((1, 0.80), (-1, 0.62)):
            self.beam(mat, (x + sx * 0.16 * s, y, z + 0.99 * s), (x + sx * 0.34 * s, y - 0.06 * s, z + hz * s), 0.08 * s)
        if attr == "trident":
            self.beam("brass", (x + 0.36 * s, y - 0.08 * s, z), (x + 0.36 * s, y - 0.08 * s, z + 1.40 * s), 0.045 * s)
            for d in (-0.09, 0.0, 0.09):
                self.beam("brass", (x + (0.36 + d) * s, y - 0.08 * s, z + 1.32 * s), (x + (0.36 + d) * s, y - 0.08 * s, z + 1.55 * s), 0.035 * s)
            self.cyl("brass", x - 0.36 * s, y - 0.10 * s, z + 0.38 * s, 0.25 * s, 0.25 * s, 0.05 * s, segs=16, axis="Y")
            self.cyl("crimson", x - 0.36 * s, y - 0.13 * s, z + 0.38 * s, 0.16 * s, 0.16 * s, 0.03 * s, segs=12, axis="Y")
        else:
            self.beam("brass", (x - 0.20 * s, y - 0.10 * s, z + 0.66 * s), (x - 0.62 * s, y - 0.10 * s, z + 0.66 * s), 0.03 * s)
            for d in (-0.20, -0.62):
                self.lathe("brass", x + d * s, y - 0.10 * s, z + 0.42 * s, [(0.03 * s, 0), (0.10 * s, 0.05 * s)], segs=10)
                self.beam("brass", (x + d * s, y - 0.10 * s, z + 0.47 * s), (x + d * s, y - 0.10 * s, z + 0.66 * s), 0.018 * s)

    def urn(self, x, y, z, s=1.0, mat="sandstone") -> None:
        self.lathe(mat, x, y, z, [(0.14 * s, 0), (0.14 * s, 0.06 * s), (0.05 * s, 0.12 * s), (0.19 * s, 0.34 * s), (0.17 * s, 0.42 * s), (0.21 * s, 0.46 * s), (0.10 * s, 0.54 * s), (0.02 * s, 0.66 * s)], segs=12)

    def column(self, x, y, z0, z1, r=0.17, shaft=SCAGLIOLA) -> None:
        """Corinthian column with a coloured shaft."""
        self.box("limestone", x, y, z0 + 0.10, r * 2.9, r * 2.9, 0.20, bevel=0.02)
        self.lathe("limestone", x, y, z0 + 0.20, [(r * 1.35, 0), (r * 1.35, 0.06), (r * 1.05, 0.12)], segs=16)
        self.cyl(shaft, x, y, (z0 + z1) / 2, r, r * 0.86, z1 - z0 - 0.62, segs=18)
        self.lathe(GOLD, x, y, z1 - 0.34, [(r * 0.90, 0), (r * 1.0, 0.10), (r * 1.4, 0.22)], segs=8)
        self.box("limestone", x, y, z1 - 0.06, r * 3.0, r * 3.0, 0.12, bevel=0.015)

    def beadle(self, x, y, z, face=270.0, staff=True) -> None:
        """Bank porter in crimson tail coat and silk hat."""
        self.worker(x, y, z, face=face, coat="vermilion", legs="charcoal", hat="topper")
        if staff:
            a = math.radians(face)
            px, py = x + math.cos(a) * 0.10 - math.sin(a) * 0.30, y + math.sin(a) * 0.10 + math.cos(a) * 0.30
            self.beam("mahogany", (px, py, z), (px, py, z + 1.35), 0.035)
            self.ball(GOLD, px, py, z + 1.40, 0.06, detail=1)

    def wagon(self, x, y, z, face=0.0, s=1.0) -> None:
        """Iron-bound bullion van with a pair of horses, coachman and a guard on the roof."""
        at = self._place(x, y, z, face, s)
        self._wheels(at, face, s, ((-0.52, 0.46), (-0.52, -0.46)), 0.46)
        self._wheels(at, face, s, ((0.56, 0.46), (0.56, -0.46)), 0.36)
        self._obox(GREEN, at, face, s, 0, 0, 1.06, 1.60, 0.84, 0.98, bevel=0.04)
        self._obox("iron", at, face, s, 0, 0, 1.58, 1.74, 0.94, 0.08, bevel=0.01)
        for f in (-0.68, 0.68):
            self._obox("iron", at, face, s, f, 0, 1.06, 0.09, 0.88, 1.00)
        if s > 0.3:
            self._obox("cream", at, face, s, 0, -0.43, 1.16, 1.24, 0.03, 0.38)
            tx, ty, tz = at(0, -0.455, 1.16)
            self.text("BULLION", tx, ty, tz, size=0.31 * s, mat="mahogany", face=face + 270.0)
        self._obox("umber", at, face, s, 0.97, 0, 1.20, 0.40, 0.76, 0.10)
        self.worker(*at(0.95, -0.16, 0.82), face=face, pose="sit", coat="umber", hat="topper", s=s * 1.1)
        self.worker(*at(-0.55, 0, 1.34), face=face + 190, pose="sit", coat="vermilion", hat="cap", s=s * 1.1)
        for l in (-0.27, 0.27):
            self.beam("umber", at(0.95, l, 0.70), at(2.16, l, 0.84), 0.055 * s)
            self.horse(*at(2.0, l * 1.15, 0), face=face, s=s * 0.92, mat=("bay", "dapple")[l > 0])

    def dog(self, x, y, z, face=1, mat="tan") -> None:
        """Mastiff sitting up."""
        f = face
        self.beam(mat, (x, y, z + 0.14), (x + 0.18 * f, y, z + 0.40), 0.20, 0.17)
        self.ball(mat, x - 0.02 * f, y, z + 0.15, 0.15, detail=2)
        for l in (-0.06, 0.06):
            self.beam(mat, (x + 0.20 * f, y + l, z + 0.36), (x + 0.22 * f, y + l, z + 0.02), 0.06)
            self.beam("umber", (x + 0.20 * f, y + l * 1.2, z + 0.62), (x + 0.17 * f, y + l * 1.6, z + 0.52), 0.05)
        self.ball(mat, x + 0.24 * f, y, z + 0.55, 0.12, detail=2)
        self.box("umber", x + 0.36 * f, y, z + 0.52, 0.13, 0.11, 0.10, bevel=0.02)
        self.cyl("brass", x + 0.20 * f, y, z + 0.44, 0.115, 0.115, 0.04, segs=12)
        self.beam(mat, (x - 0.12 * f, y, z + 0.08), (x - 0.34 * f, y + 0.04, z + 0.05), 0.05)


# ---------------------------------------------------------------------------------------------------------------------
# The building
# ---------------------------------------------------------------------------------------------------------------------
YC = -0.10          # plane in which the dome is cut
DOME_Z, DOME_R, DOME_H = 2.66, 2.52, 1.98


# The app draws its moving lift cage over the shaft, so nothing may stand left of SHAFT_X in front of SHAFT_Y.
SHAFT_X, SHAFT_Y = -5.17, -0.62


def _tile(k, mat, x, y, z, w, d, h) -> None:
    """Floor board or tile, cut back where it would run into the lift shaft."""
    x0, x1 = x - w / 2, x + w / 2
    if y - d / 2 < SHAFT_Y:
        x0 = max(x0, SHAFT_X)
    k.box(mat, (x0 + x1) / 2, y, z, x1 - x0, d, h)


def _dome(k: _Bank) -> None:
    """Back half of the rotunda: coffered inside, lead outside, with the cut edge in white stone."""
    def p(az, el, dr=0.0):
        a, e = PI * az, PI / 2 * el
        r = DOME_R + dr
        return (math.cos(a) * math.cos(e) * r, YC + math.sin(a) * math.cos(e) * r, DOME_Z + math.sin(e) * (DOME_H + dr))
    naz, rows = 11, (0.03, 0.27, 0.49, 0.68, 0.83)
    for j, (e0, e1) in enumerate(zip(rows, rows[1:])):
        for i in range(naz):
            a0, a1 = i / naz, (i + 1) / naz
            ma, me = (a1 - a0) * 0.15, (e1 - e0) * 0.15
            out = [p(a0, e0), p(a1, e0), p(a1, e1), p(a0, e1)]
            lip = [p(a0 + ma, e0 + me), p(a1 - ma, e0 + me), p(a1 - ma, e1 - me), p(a0 + ma, e1 - me)]
            deep = [p(a0 + ma, e0 + me, 0.13), p(a1 - ma, e0 + me, 0.13), p(a1 - ma, e1 - me, 0.13), p(a0 + ma, e1 - me, 0.13)]
            for q in range(4):
                r = (q + 1) % 4
                k.quad(MARBLE, (out[q], out[r], lip[r], lip[q]))
                k.quad("sandstone", (lip[q], lip[r], deep[r], deep[q]))
            k.quad(COFFER, deep)
            c = p((a0 + a1) / 2, (e0 + e1) / 2, 0.08)
            k.ball(GOLD, *c, 0.075 - 0.010 * j, detail=1)
    # Plain crown with a gilt ring round the eye
    for i in range(naz):
        k.quad(MARBLE, (p(i / naz, rows[-1]), p((i + 1) / naz, rows[-1]), p((i + 1) / naz, 0.93), p(i / naz, 0.93)))
        k.quad("glow", (p(i / naz, 0.93), p((i + 1) / naz, 0.93), p(0.5, 1.0), p(0.5, 0.999)))
        k.beam(GOLD, p(i / naz, 0.92), p((i + 1) / naz, 0.92), 0.05)
        k.beam("limestone", p(i / naz, 0.01, -0.05), p((i + 1) / naz, 0.01, -0.05), 0.15, 0.13)
        k.beam(GOLD, p(i / naz, 0.03, -0.10), p((i + 1) / naz, 0.03, -0.10), 0.045)
    # Lead shell and its ribs
    n = 16
    for i in range(n):
        for j in range(8):
            k.quad("lead", (p(i / n, j / 8, 0.26), p((i + 1) / n, j / 8, 0.26), p((i + 1) / n, (j + 1) / 8, 0.26), p(i / n, min(0.999, (j + 1) / 8), 0.26)))
    # Cut edge
    bm = k.bm("limestone")
    m = 26
    for i in range(m):
        e0, e1 = PI * i / m, PI * (i + 1) / m
        def q(e, dr, y):
            return bm.verts.new((math.cos(e) * (DOME_R + dr), y, DOME_Z + math.sin(e) * (DOME_H + dr)))
        a = [q(e0, 0, YC - 0.08), q(e1, 0, YC - 0.08), q(e1, 0.27, YC - 0.08), q(e0, 0.27, YC - 0.08)]
        b = [q(e0, 0, YC + 0.03), q(e1, 0, YC + 0.03), q(e1, 0.27, YC + 0.03), q(e0, 0.27, YC + 0.03)]
        for f in ((a[0], a[1], a[2], a[3]), (a[0], b[0], b[1], a[1]), (a[3], a[2], b[2], b[3])):
            bm.faces.new(f)
    k.lathe(GOLD, 0, YC, DOME_Z + DOME_H + 0.24, [(0.16, 0), (0.12, 0.05), (0.04, 0.08), (0.09, 0.14), (0.02, 0.22)], segs=12)


def _roof(k: _Bank) -> None:
    _dome(k)
    for s in (-1, 1):
        # The front of the left wing stops at the lift, so that wheel and wheelhouse stand clear
        x0, x1 = 2.72, 5.92 if s > 0 else -SHAFT_X
        xc, w = s * (x0 + x1) / 2, x1 - x0
        # Attic, cornice with dentils, lead flat
        k.box("limestone", xc, 0.08, 2.80, w, 4.55, 0.30, bevel=0.02)
        cw = w + (0.10 if s > 0 else 0.05)
        k.box("limestone", s * (x0 - 0.05 + cw / 2), -2.28, 2.90, cw, 0.30, 0.12, bevel=0.02)
        k.box("sandstone", xc, -2.24, 2.68, w, 0.14, 0.07)
        for i in range(9 if s > 0 else 7):
            k.box("limestone", s * (x0 + 0.20 + i * 0.35), -2.34, 2.79, 0.17, 0.12, 0.11)
        k.box("lead", xc, 0.2, 2.975, w - 0.3, 4.0, 0.05)
        if s < 0:
            k.box("limestone", -5.545, 0.8775, 2.80, 0.75, 2.955, 0.30)
            k.box("lead", -5.395, 0.85, 2.975, 0.75, 2.7, 0.05)
        # Balustrade between pedestals
        k.box("limestone", xc, -2.12, 3.02, w, 0.24, 0.12)
        k.box("limestone", xc, -2.12, 3.40, w, 0.26, 0.09, bevel=0.01)
        for i in range(8 if s > 0 else 5):
            k.lathe("limestone", s * (x0 + 0.72 + i * 0.27), -2.12, 3.08, [(0.055, 0), (0.09, 0.09), (0.04, 0.20), (0.06, 0.28)], segs=8)
        for x in (x0 + 0.24, x1 - 0.24):
            k.box("limestone", s * x, -2.12, 3.24, 0.42, 0.34, 0.50, bevel=0.02)
        k.urn(s * (x1 - 0.24), -2.12, 3.49, s=1.0)
        # The windowless attic storey behind, with blind arches and a stack
        x1 = 5.92
        xc, w = s * (x0 + x1) / 2, x1 - x0
        k.box("sandstone", xc, 1.35, 3.40, w - 0.35, 1.75, 0.86, bevel=0.02)
        k.box("limestone", xc, 1.35, 3.86, w - 0.20, 1.90, 0.12, bevel=0.015)
        for i in range(3):
            x = s * (x0 + 0.72 + i * 0.88)
            k.box(GRANITE_L, x, 0.465, 3.34, 0.46, 0.03, 0.50)
            ak.add_arch_ring(k.bm("limestone"), x, 0.46, 3.56, 0.23, 0.17, 0.08, 0.07, segs=10)
        k.box("limestone", s * 5.10, 1.85, 4.20, 0.80, 0.42, 0.60, bevel=0.02)
        k.box("sandstone", s * 5.10, 1.85, 4.52, 0.92, 0.52, 0.09)
        for d in (-0.24, 0.0, 0.24):
            k.lathe("terracotta", s * 5.10 + d, 1.85, 4.56, [(0.09, 0), (0.07, 0.24), (0.09, 0.26)], segs=8)
    # Sculpture on the inner pedestals: the Bank's lady with her shield, and Justice weighing
    k.box("limestone", -4.32, -1.55, 3.20, 0.90, 0.60, 0.50, bevel=0.02)
    k.statue(-4.32, -1.55, 3.45, h=1.15)
    k.box("limestone", 4.32, -1.55, 3.20, 0.90, 0.60, 0.50, bevel=0.02)
    k.statue(4.32, -1.55, 3.45, h=1.15, attr="scales")
    # Flag over the dome is too much; a lightning rod on each stack is enough
    for s in (-1, 1):
        k.beam("iron", (s * 5.44, 1.85, 4.55), (s * 5.44, 1.85, 5.0), 0.03)


def _shell(k: _Bank) -> None:
    # Foundation of great battered blocks
    k.box(GRANITE_D, 0, 0.10, -7.10, 12.2, 4.85, 0.24, bevel=0.03)
    for i in range(11):
        k.box((GRANITE, GRANITE_L)[i % 2], -4.665 + i * 1.0115, -2.24, -6.98, 0.975, 0.22, 0.32, bevel=0.05)
    for i, z in enumerate(coords.FLOOR_ZS):
        stone = "limestone" if i < 2 else GRANITE_D
        k.box(stone, 0.34, 0.10, z - 0.175, 11.02, 4.50, 0.35)
        k.box(stone, -5.51, 0.875, z - 0.175, 0.68, 2.95, 0.35)
        if i == 2:
            continue
        # Moulded stone edge: fillet, frieze of blocks, dentils
        k.box("limestone", 0.415, -2.24, z - 0.05, 11.17, 0.26, 0.10, bevel=0.015)
        k.box("sandstone", 0.365, -2.17, z - 0.19, 11.07, 0.10, 0.20)
        k.box("limestone", 0.39, -2.20, z - 0.33, 11.12, 0.18, 0.08, bevel=0.01)
        for j in range(30):
            x = -5.80 + j * 0.40
            if x - 0.10 < SHAFT_X or (i == 0 and abs(x) < 2.35):
                continue
            k.box("limestone", x, -2.24, z - 0.19, 0.20, 0.10, 0.15)
    k.box("mahogany", 0, -2.22, -0.19, 4.55, 0.07, 0.30, bevel=0.01)
    k.box("cream", 0, -2.245, -0.19, 4.42, 0.06, 0.24)
    k.text("ROYAL LEDGER VAULTS", 0, -2.285, -0.19, size=0.225, mat="mahogany")

    k.box(GRANITE_D, -5.75, -1.25, -6.98, 1.2, 1.24, 0.36)  # the lift stands on this

    # Side walls; the left one begins behind the lift shaft
    spans = {-1: ((0.88, 2.92),), 1: ((0.09, 4.52),)}
    for s in (-1, 1):
        for y, d in spans[s]:
            k.box("limestone", s * 5.62, y, 1.32, 0.50, d, 2.66)
            k.box("sandstone", s * 5.62, y, -1.87, 0.50, d, 3.05)
            k.box(GRANITE, s * 5.62, y, -5.27, 0.54, d, 3.05)
        if s < 0:
            continue
        for j in range(5):
            k.box("limestone", s * 5.62, -2.16, 0.30 + j * 0.50, 0.62, 0.20, 0.42, bevel=0.05)
        for j in range(6):
            k.box("limestone", s * 5.62, -2.16, -3.16 + j * 0.50, 0.68 if j % 2 else 0.58, 0.20, 0.42, bevel=0.05)
            k.box((GRANITE_L, GRANITE)[j % 2], s * 5.62, -2.17, -6.55 + j * 0.51, 0.80 if j % 2 else 0.66, 0.24, 0.46, bevel=0.08)
        # Windowless street front, blind niche and string course
        k.box("sandstone", 5.90, 0.1, 0.35, 0.08, 4.5, 0.10)
        k.box("sandstone", 5.90, 0.1, 2.05, 0.08, 4.5, 0.10)
    k.box("limestone", 0, 2.32, 1.32, 11.2, 0.24, 2.66)
    k.box(GREEN, 0, 2.32, -1.87, 11.2, 0.24, 3.05)
    k.box(GRANITE, 0, 2.32, -5.27, 11.2, 0.24, 3.05)
    ak.add_elevator_shaft(k.coll, "Ch06_Vaults", z_top=2.62)


# ---------------------------------------------------------------------------------------------------------------------
# Z = 0: the banking hall
# ---------------------------------------------------------------------------------------------------------------------
def _hall(k: _Bank) -> None:
    W = 2.19
    # Marble pavement
    for ix in range(15):
        for iy in range(6):
            _tile(k, (MARBLE, "#8C8F8E")[(ix + iy) % 2], -5.04 + ix * 0.72, -1.80 + iy * 0.72, 0.004, 0.72, 0.72, 0.010)
    # Wall: crimson panels between pilasters, frieze
    for x0, x1 in ((-5.35, -2.95), (-2.25, 2.25), (2.95, 5.35)):
        k.box("crimson", (x0 + x1) / 2, W - 0.02, 1.20, x1 - x0, 0.04, 1.75)
        k.box("mahogany", (x0 + x1) / 2, W - 0.05, 0.32, x1 - x0, 0.08, 0.64)
        for z in (0.38, 2.06):
            k.box(GOLD, (x0 + x1) / 2, W - 0.05, z + 0.02, x1 - x0, 0.03, 0.05)
    k.box("limestone", 0, W - 0.08, 2.34, 5.3, 0.16, 0.18, bevel=0.02)
    k.text("IN GOLD WE RECKON", 0, W - 0.17, 2.34, size=0.19, mat="mahogany")
    for x in (-2.60, 2.60):
        k.column(x, 1.92, 0.0, 2.62, r=0.17)
        k.column(x, -1.98, 0.0, 2.62, r=0.15)
    # Clock between two swags
    k.cyl(GOLD, 0, W - 0.08, 1.72, 0.32, 0.32, 0.10, segs=24, axis="Y")
    k.cyl("paper", 0, W - 0.135, 1.72, 0.26, 0.26, 0.02, segs=24, axis="Y")
    k.beam("coal", (0, W - 0.15, 1.72), (0.02, W - 0.15, 1.92), 0.03)
    k.beam("coal", (0, W - 0.15, 1.72), (0.13, W - 0.15, 1.66), 0.035)
    for s in (-1, 1):
        for i in range(4):
            a0, a1 = PI * i / 4, PI * (i + 1) / 4
            k.beam(GOLD, (s * (0.82 - 0.38 * math.cos(a0)), W - 0.08, 1.92 - 0.22 * math.sin(a0)), (s * (0.82 - 0.38 * math.cos(a1)), W - 0.08, 1.92 - 0.22 * math.sin(a1)), 0.07)

    # 1 and 2  Hero: the long counter. Left the cashiers pay out, right the gold is weighed.
    k.box("mahogany", 0, 1.10, 0.31, 4.50, 0.50, 0.62, bevel=0.015)
    k.box("walnut", 0, 1.08, 0.65, 4.66, 0.62, 0.07, bevel=0.015)
    for i in range(7):
        x = -1.92 + i * 0.64
        k.box("#94543A", x, 0.835, 0.32, 0.48, 0.03, 0.38, bevel=0.01)
        if i < 6:
            k.box("walnut", x + 0.32, 0.83, 0.32, 0.07, 0.05, 0.60)
    k.box("brass", 0, 0.80, 0.07, 4.5, 0.05, 0.05)
    for i in range(5):
        x = -2.20 + i * 1.10
        k.box("brass", x, 1.00, 1.12, 0.06, 0.06, 0.90)
        k.ball(GOLD, x, 1.00, 1.64, 0.06, detail=1)
        if i < 4:
            c = x + 0.55
            ak.add_arch_ring(k.bm("brass"), c, 1.00, 1.18, 0.34, 0.26, 0.05, 0.04, segs=10)
            for d in (-0.42, 0.42):
                k.box("brass", c + d, 1.00, 1.04, 0.03, 0.03, 0.72)
    k.box("brass", 0, 1.00, 1.56, 4.46, 0.06, 0.06)
    for x, t in ((-1.10, "CASHIERS"), (1.10, "BULLION")):
        k.sign(t, x, 0.96, 1.74, 1.25, h=0.27, board="cream", ink="mahogany", size=0.21)
    k.worker(-1.68, 1.58, 0, face=270, pose="work", coat="charcoal", hat="none")
    k.worker(-0.55, 1.58, 0, face=270, pose="work", coat="indigo", hat="none")
    k.worker(0.42, 1.58, 0, face=290, pose="work", coat="charcoal", hat="none")
    k.worker(1.72, 1.58, 0, face=262, pose="work", coat="umber", hat="none")
    for x, n in ((-1.92, 3), (-1.78, 5), (-1.40, 2)):
        k.coins(x, 1.00, 0.685, n=n)
    for x in (-0.86, -0.66):
        for j in range(3):
            k.box(("paper", "#C6D3B8")[j % 2], x, 0.98, 0.70 + j * 0.03, 0.17, 0.12, 0.028)
    k.coin_bag(-0.24, 1.02, 0.685, s=0.7)
    # Bullion balance
    k.lathe("brass", 1.10, 0.92, 0.685, [(0.16, 0), (0.14, 0.05), (0.035, 0.09), (0.030, 0.62), (0.06, 0.66), (0.01, 0.74)], segs=12)
    k.beam("brass", (0.72, 0.92, 1.30), (1.48, 0.92, 1.36), 0.045)
    for x, z in ((0.72, 1.30), (1.48, 1.36)):
        for d in (-0.10, 0.10):
            k.beam("brass", (x, 0.92, z), (x + d, 0.92, z - 0.34), 0.014)
        k.lathe("brass", x, 0.92, z - 0.38, [(0.07, 0), (0.16, 0.04)], segs=14)
    k.bar(0.72, 0.92, 0.965, l=0.24, w=0.12, h=0.08)
    k.cyl("brass", 1.48, 0.92, 1.06, 0.05, 0.05, 0.12, segs=10)
    k.bars(1.94, 1.02, 0.685, nx=2, ny=2, nz=2, l=0.24, w=0.12, h=0.085)
    k.worker(-1.15, 0.38, 0, face=82, pose="work", coat="moss", hat="topper")
    k.worker(0.70, 0.36, 0, face=70, coat="plum", hat="topper")

    # 0  The governor's fireside
    fx = -4.02
    k.box(MARBLE, fx, 2.00, 0.55, 1.30, 0.30, 1.10, bevel=0.015)
    k.box("coal", fx, 1.84, 0.38, 0.66, 0.03, 0.66)
    k.box("ember", fx, 1.82, 0.22, 0.44, 0.04, 0.24)
    for i in range(4):
        k.box("iron", fx - 0.18 + i * 0.12, 1.79, 0.20, 0.03, 0.03, 0.28)
    k.box(MARBLE, fx, 1.94, 1.13, 1.50, 0.42, 0.08, bevel=0.015)
    k.box(GOLD, fx, 2.12, 1.62, 0.86, 0.06, 0.82)
    k.box("walnut", fx, 2.08, 1.62, 0.70, 0.03, 0.66)
    k.box("vermilion", fx, 2.05, 1.46, 0.36, 0.03, 0.34)
    k.ball("skin", fx, 2.05, 1.73, 0.10, sy=0.4, detail=2)
    k.ball("cream", fx, 2.055, 1.80, 0.12, sy=0.35, sz=0.7, detail=1)
    for d in (-0.55, 0.55):
        k.lathe("slateblue", fx + d, 1.90, 1.17, [(0.05, 0), (0.09, 0.12), (0.04, 0.22), (0.06, 0.26)], segs=10)
    for x, m, f in ((-4.55, "crimson", 1), (-3.15, "crimson", -1)):
        k.box(m, x, 1.12, 0.26, 0.52, 0.52, 0.30, bevel=0.05)
        k.box(m, x - f * 0.24, 1.12, 0.58, 0.14, 0.52, 0.66, bevel=0.05)
        for d in (-0.24, 0.24):
            k.box("mahogany", x + 0.04 * f, 1.12 + d, 0.50, 0.44, 0.08, 0.12, bevel=0.02)
    k.worker(-4.52, 1.10, 0, face=10, pose="sit", coat="charcoal", hat="none", holds="paper")
    k.worker(-3.18, 1.10, 0, face=175, pose="sit", coat="slateblue", hat="topper")
    k.cyl("mahogany", -3.86, 0.98, 0.46, 0.20, 0.20, 0.04, segs=14)
    k.cyl("mahogany", -3.86, 0.98, 0.23, 0.04, 0.04, 0.44, segs=8)
    k.lathe("copper", -3.86, 0.98, 0.48, [(0.05, 0), (0.05, 0.12), (0.02, 0.16), (0.025, 0.22)], segs=8)

    # 3  The chief cashier on his rostrum
    rx, ry = 3.72, 1.35
    k.box("mahogany", rx, ry, 0.24, 1.40, 0.95, 0.48, bevel=0.02)
    for i in range(3):
        k.box("walnut", rx - 0.88 - 0.17 * (2 - i) + 0.17, ry - 0.15, 0.08 + 0.13 * i, 0.20, 0.55, 0.16 + 0.0 * i)
    k.box("mahogany", rx, ry - 0.30, 0.84, 1.20, 0.30, 0.72, bevel=0.015)
    for d in (-0.36, 0.0, 0.36):
        k.box("#94543A", rx + d, ry - 0.46, 0.82, 0.28, 0.03, 0.46, bevel=0.01)
    k.box("walnut", rx, ry - 0.32, 1.22, 1.32, 0.44, 0.06, rot=(0.14, 0, 0))
    k.ledger(rx - 0.05, ry - 0.36, 1.25, w=0.56, d=0.30)
    k.green_lamp(rx + 0.46, ry - 0.30, 1.26)
    k.worker(rx - 0.02, ry + 0.16, 0.48, face=270, pose="work", coat="charcoal", hat="none")
    for d in (-0.62, 0.62):
        k.box("mahogany", rx + d, 2.02, 1.10, 0.10, 0.12, 1.24)
    k.box("mahogany", rx, 1.98, 1.96, 1.46, 0.26, 0.10, bevel=0.015)

    # Marble figures in the outer bays
    for x, a in ((-5.02, "trident"), (4.98, "scales")):
        k.cyl(GRANITE_L, x, 1.78, 0.28, 0.24, 0.22, 0.56, segs=12)
        k.statue(x, 1.78, 0.56, h=1.15, attr=a)

    # 4  Bullion porters with an iron-bound chest, and the beadle
    bx, by = 3.62, -0.98
    for dx in (-0.36, 0.36):
        for dy in (-0.24, 0.24):
            k.wheel("iron", bx + dx, by + dy, 0.13, 0.13, t=0.05, spokes=5)
    k.box("timber", bx, by, 0.27, 1.10, 0.56, 0.07)
    k.box("oak", bx, by, 0.50, 0.92, 0.46, 0.38, bevel=0.015)
    k.cyl("oak", bx, by, 0.69, 0.23, 0.23, 0.92, segs=16, axis="X")
    for d in (-0.32, 0.0, 0.32):
        k.box("iron", bx + d, by, 0.50, 0.07, 0.49, 0.40)
        k.cyl("iron", bx + d, by, 0.69, 0.245, 0.245, 0.07, segs=16, axis="X")
    k.box("brass", bx, by - 0.25, 0.62, 0.16, 0.03, 0.18)
    k.worker(bx + 0.98, by + 0.02, 0, face=180, pose="push", coat="linen", legs="umber", apron="indigo")
    k.beadle(bx - 0.98, by + 0.22, 0, face=310)

    # 5  Writing table with two slopes, inkstands and a lamp
    tx, ty = 1.20, -0.98
    k.box("mahogany", tx, ty, 0.70, 1.50, 0.60, 0.06, bevel=0.015)
    for dx in (-0.64, 0.64):
        for dy in (-0.22, 0.22):
            k.lathe("mahogany", tx + dx, ty + dy, 0, [(0.04, 0), (0.07, 0.12), (0.045, 0.40), (0.07, 0.68)], segs=8)
    k.box("walnut", tx, ty, 0.18, 1.24, 0.10, 0.07)
    for dx in (-0.45, 0.45):
        k.box(BAIZE, tx + dx, ty - 0.04, 0.745, 0.44, 0.38, 0.02)
        k.box("paper", tx + dx, ty - 0.05, 0.765, 0.24, 0.20, 0.015, rot=(0, 0, 0.12))
    k.green_lamp(tx, ty + 0.06, 0.73)
    for dx in (-0.16, 0.17):
        k.cyl("indigo", tx + dx, ty - 0.12, 0.77, 0.045, 0.035, 0.08, segs=8)
    k.worker(tx - 1.00, ty + 0.12, 0, face=350, pose="work", coat="indigo", hat="bowler")
    k.worker(tx + 0.52, ty + 0.52, 0, face=262, pose="work", coat="umber", hat="topper")

    # 6  Round settee with a fern in the middle
    sx, sy = -1.22, -0.98
    k.cyl("mahogany", sx, sy, 0.06, 0.70, 0.70, 0.12, segs=20)
    k.lathe("crimson", sx, sy, 0.12, [(0.74, 0), (0.78, 0.12), (0.74, 0.24), (0.34, 0.26)], segs=20)
    k.lathe("crimson", sx, sy, 0.36, [(0.36, 0), (0.30, 0.42), (0.27, 0.46)], segs=20)
    k.cyl(GOLD, sx, sy, 0.84, 0.29, 0.29, 0.05, segs=20)
    for i in range(8):
        a = i * PI / 4 + 0.2
        for e0, e1, r0, r1 in ((0.0, 0.20, 0.05, 0.22), (0.20, 0.16, 0.22, 0.40)):
            k.beam(BAIZE, (sx + math.cos(a) * r0, sy + math.sin(a) * r0, 0.86 + e0), (sx + math.cos(a) * r1, sy + math.sin(a) * r1, 0.86 + e1), 0.10, 0.025)
    k.worker(sx - 0.56, sy - 0.30, -0.04, face=215, pose="sit", coat="teal", legs="teal", hat="bonnet")
    k.lathe("teal", sx - 0.74, sy - 0.42, 0, [(0.26, 0), (0.22, 0.20), (0.14, 0.40)], segs=12)
    k.worker(sx + 0.58, sy - 0.26, -0.04, face=320, pose="sit", coat="tan", legs="charcoal", hat="bowler", holds="paper")

    # 7  The merchants' globe
    gx, gy = -3.62, -0.98
    k.lathe("mahogany", gx, gy, 0, [(0.34, 0), (0.30, 0.06), (0.07, 0.14), (0.06, 0.30)], segs=14)
    k.ball("slateblue", gx, gy, 0.72, 0.36, detail=3)
    for a, e, s in ((250, 0.35, 0.17), (285, 0.05, 0.13), (225, -0.15, 0.12), (300, 0.55, 0.11), (262, -0.35, 0.10)):
        b = math.radians(a)
        k.ball("sandstone", gx + math.cos(b) * math.cos(e) * 0.31, gy + math.sin(b) * math.cos(e) * 0.31, 0.72 + math.sin(e) * 0.31, s * 0.75, detail=2)
    k.cyl("mahogany", gx, gy, 0.70, 0.46, 0.46, 0.05, segs=24)
    k.cyl("brass", gx, gy, 0.735, 0.44, 0.44, 0.02, segs=24)
    for d in (-0.40, 0.40):
        k.beam("mahogany", (gx + d, gy, 0.68), (gx + d * 0.55, gy, 0.08), 0.055)
    k.worker(gx - 0.88, gy + 0.12, 0, face=350, pose="work", coat="plum", hat="topper")
    k.worker(gx + 0.86, gy + 0.22, 0, face=200, coat="moss", hat="bowler", holds="paper")

    # Gas chandelier in the rotunda
    k.beam("brass", (0, 0.10, 4.5), (0, 0.10, 3.22), 0.03)
    k.cyl("brass", 0, 0.10, 3.16, 0.48, 0.48, 0.05, segs=20)
    k.ball(GOLD, 0, 0.10, 3.12, 0.12, detail=2)
    for i in range(8):
        a = i * PI / 4
        k.lathe("glow", math.cos(a) * 0.48, 0.10 + math.sin(a) * 0.48, 3.20, [(0.05, 0), (0.085, 0.14)], segs=8)


# ---------------------------------------------------------------------------------------------------------------------
# Z = -3.4: the counting house
# ---------------------------------------------------------------------------------------------------------------------
def _counting_house(k: _Bank) -> None:
    Z, W = coords.Z1, 2.19
    for i in range(7):
        _tile(k, ("oak", "#A5804F")[i % 2], 0, -1.80 + i * 0.62, Z + 0.004, 10.8, 0.62, 0.008)
    k.box("#7C6A4B", 0, -0.02, Z + 0.012, 9.6, 0.50, 0.010)
    # Oak panelling below, green distemper above
    k.box("walnut", 0, W - 0.03, Z + 0.45, 11.0, 0.06, 0.90)
    k.box("oak", 0, W - 0.06, Z + 0.93, 11.0, 0.10, 0.07)

    # 0  Pneumatic tubes
    px = -3.72
    k.box("oak", px, 1.88, Z + 1.10, 1.72, 0.30, 1.00, bevel=0.015)
    k.box("mahogany", px, 1.50, Z + 0.56, 1.80, 0.72, 0.08, bevel=0.015)
    for d in (-0.82, 0.82):
        k.box("oak", px + d, 1.45, Z + 0.26, 0.10, 0.60, 0.52)
    for i in range(5):
        x = px - 0.66 + i * 0.33
        k.cyl("brass", x, 1.64, Z + 2.02, 0.075, 0.075, 2.05, segs=12)
        k.lathe("brass", x, 1.64, Z + 0.88, [(0.13, 0), (0.12, 0.06), (0.075, 0.18)], segs=14)
        k.cyl("coal", x, 1.64, Z + 0.875, 0.10, 0.10, 0.012, segs=14)
        k.cyl(("madder", "indigo", "weld", BAIZE, "plum")[i], x, 1.54, Z + 1.40, 0.095, 0.095, 0.10, segs=12)
    k.sign("PNEUMATIC POST", px, 1.50, Z + 1.80, 1.75, h=0.26, board="cream", ink="mahogany")
    for i, (dx, m) in enumerate(((-0.62, "madder"), (-0.30, "weld"), (0.48, "indigo"))):
        k.cyl(m, px + dx, 1.28, Z + 0.68, 0.065, 0.065, 0.24, segs=12, axis="X")
        for d in (-0.12, 0.12):
            k.cyl("brass", px + dx + d, 1.28, Z + 0.68, 0.075, 0.075, 0.03, segs=12, axis="X")
    k.worker(-3.70, 0.82, Z, face=85, pose="reach", coat="indigo", hat="none")

    # 1  Labelled drawers to the ceiling, with a rolling ladder
    dx0 = -1.28
    k.box("mahogany", dx0, 1.98, Z + 1.02, 2.20, 0.34, 2.04)
    for r in range(6):
        for c in range(6):
            x, z = dx0 - 0.90 + c * 0.36, Z + 0.20 + r * 0.32
            out = 0.14 if (r, c) in ((3, 4), (1, 1)) else 0.0
            k.box(("#9C5C3E", "#8A4C33")[(r + c) % 2], x, 1.79 - out, z, 0.325, 0.05 + 2 * out, 0.28, bevel=0.008)
            k.box("paper", x, 1.76 - 2 * out, z + 0.03, 0.18, 0.012, 0.10)
            k.box("brass", x, 1.75 - 2 * out, z - 0.075, 0.10, 0.03, 0.035)
            if out:
                k.box("paper", x, 1.70, z + 0.13, 0.25, 0.24, 0.05)
    k.cyl("brass", dx0, 1.66, Z + 1.98, 0.03, 0.03, 2.2, segs=8, axis="X")
    k.ladder((-1.95, 1.05, Z), (-1.95, 1.64, Z + 1.98), w=0.34, rungs=7, mat="oak")
    k.worker(-1.95, 1.18, Z + 0.55, face=70, pose="reach", coat="charcoal", hat="none")
    k.worker(-0.62, 1.10, Z, face=115, pose="work", coat="umber", hat="none", holds="paper")

    # 2  Hero: the difference engine
    ex, ey = 1.34, 1.62
    k.box("iron", ex, ey, Z + 0.10, 2.10, 0.74, 0.20, bevel=0.02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box("iron", ex + sx * 0.98, ey + sy * 0.30, Z + 0.98, 0.09, 0.09, 1.60)
    k.box("iron", ex, ey, Z + 1.80, 2.14, 0.72, 0.10, bevel=0.015)
    k.box("iron", ex, ey - 0.30, Z + 0.32, 1.92, 0.06, 0.07)
    for c in range(7):
        x = ex - 0.78 + c * 0.26
        k.cyl("iron", x, ey - 0.05, Z + 1.0, 0.03, 0.03, 1.6, segs=8)
        for r in range(9):
            k.cyl(("brass", MARBLE)[(r + c) % 2], x, ey - 0.05, Z + 0.42 + r * 0.150, 0.105, 0.105, 0.125, segs=14)
    k.wheel("iron", ex + 1.12, ey - 0.05, Z + 1.12, 0.36, t=0.07, spokes=6, axis="X")
    k.beam("brass", (ex + 1.12, ey - 0.05, Z + 1.40), (ex + 1.32, ey - 0.05, Z + 1.40), 0.05)
    k.gear("brass", ex - 0.55, ey - 0.40, Z + 0.62, 0.22, t=0.06, teeth=14, spokes=5)
    k.gear("brass", ex - 0.18, ey - 0.40, Z + 0.54, 0.14, t=0.06, teeth=10, spokes=4)
    k.sign("ENGINE No. 2", ex, ey - 0.40, Z + 1.94, 1.75, h=0.28, board="cream", ink="mahogany")
    k.worker(2.62, 1.18, Z, face=165, pose="work", coat="linen", legs="charcoal", hat="none", apron="umber")
    k.worker(0.42, 0.72, Z, face=55, coat="plum", hat="none", holds="paper")

    # 3  Ledgers on rolling racks
    for i, x in enumerate((3.52, 4.62)):
        y = 1.72 - 0.10 * i
        for d in (-0.48, 0.48):
            k.box("iron", x + d, y, Z + 1.02, 0.07, 0.46, 1.86)
        for z in (0.14, 0.60, 1.06, 1.52, 1.94):
            k.box("oak", x, y, Z + z, 1.00, 0.44, 0.05)
        for r in range(4):
            k.spines(x - 0.43, x + 0.43, y - 0.06, Z + 0.17 + r * 0.46, 0.38)
        for d in (-0.40, 0.40):
            k.wheel("iron", x + d, y - 0.20, Z + 0.08, 0.08, t=0.05, spokes=4)
        k.wheel("vermilion", x + 0.0, y - 0.27, Z + 1.06, 0.15, t=0.04, spokes=5)
    for y in (1.46, 1.90):
        k.box("iron", 4.05, y, Z + 0.015, 2.4, 0.05, 0.03)
    k.worker(3.62, 0.72, Z, face=80, pose="carry", coat="tan", legs="umber", apron="indigo")

    # 4  Letter-copying press on its cabinet
    cx, cy = 3.62, -0.98
    k.box("mahogany", cx, cy, Z + 0.24, 1.10, 0.52, 0.46, bevel=0.015)
    for d in (-0.26, 0.26):
        k.box("#94543A", cx + d, cy - 0.27, Z + 0.24, 0.42, 0.03, 0.30, bevel=0.01)
        k.ball("brass", cx + d * 0.35, cy - 0.30, Z + 0.24, 0.028, detail=1)
    k.box("iron", cx, cy, Z + 0.52, 0.86, 0.50, 0.09, bevel=0.015)
    k.box("paper", cx, cy, Z + 0.59, 0.56, 0.38, 0.05)
    k.box("madder", cx, cy, Z + 0.63, 0.60, 0.40, 0.04)
    k.box("iron", cx, cy, Z + 0.69, 0.72, 0.42, 0.07, bevel=0.01)
    ak.add_arch_ring(k.bm("iron"), cx, cy, Z + 0.66, 0.40, 0.34, 0.08, 0.12, segs=12)
    for d in (-0.44, 0.44):
        k.box("iron", cx + d, cy, Z + 0.60, 0.09, 0.14, 0.20)
    k.cyl("brass", cx, cy, Z + 0.94, 0.045, 0.045, 0.52, segs=10)
    k.beam("iron", (cx - 0.52, cy - 0.10, Z + 1.18), (cx + 0.52, cy + 0.10, Z + 1.18), 0.05)
    for s in (-1, 1):
        k.ball("brass", cx + s * 0.52, cy + s * 0.10, Z + 1.18, 0.085, detail=2)
    k.worker(cx - 0.92, cy + 0.22, Z, face=350, pose="work", coat="teal", skirt=True, hat="none", apron="cream")
    k.box("oak", 4.88, -0.80, Z + 0.24, 0.46, 0.42, 0.46, bevel=0.01)
    for i in range(3):
        k.box(("paper", "rose", "paper")[i], 4.88, -0.80, Z + 0.51 + 0.06 * i, 0.36, 0.28, 0.055)

    # 5  Double desk: two clerks face to face over a brass rail
    dx1, dy1 = 1.20, -0.98
    for s in (-1, 1):
        k.box("oak", dx1 + s * 0.28, dy1, Z + 0.88, 0.60, 0.66, 0.05, rot=(0, s * 0.30, 0))
        k.box("paper", dx1 + s * 0.30, dy1 - 0.02, Z + 0.93, 0.34, 0.48, 0.03, rot=(0, s * 0.30, 0))
        for y in (-0.28, 0.28):
            k.box("oak", dx1 + s * 0.50, dy1 + y, Z + 0.38, 0.07, 0.07, 0.78)
        k.stool(dx1 + s * 0.82, dy1, Z, h=0.50)
        k.worker(dx1 + s * 0.84, dy1, Z + 0.08, face=0 if s < 0 else 180, pose="sit", coat=("charcoal", "moss")[s > 0], hat="none")
        k.beam("cream", (dx1 + s * 0.50, dy1 - 0.12, Z + 0.96), (dx1 + s * 0.58, dy1 - 0.12, Z + 1.18), 0.035, 0.012)
    k.box("mahogany", dx1, dy1 - 0.31, Z + 0.62, 0.90, 0.04, 0.28)
    k.box("brass", dx1, dy1, Z + 1.10, 0.05, 0.62, 0.04)
    for y in (-0.28, 0.28):
        k.box("brass", dx1, dy1 + y, Z + 1.03, 0.04, 0.04, 0.16)
    k.box("oak", dx1, dy1, Z + 0.16, 1.00, 0.08, 0.07)

    # 6  Long sloping desk, a clerk behind the great ledger
    lx, ly = -1.20, -1.02
    k.box("mahogany", lx, ly, Z + 0.40, 1.60, 0.44, 0.76, bevel=0.015)
    for d in (-0.52, 0.0, 0.52):
        k.box("#94543A", lx + d, ly - 0.235, Z + 0.42, 0.40, 0.03, 0.48, bevel=0.01)
    k.box("oak", lx, ly + 0.02, Z + 0.82, 1.70, 0.58, 0.05, rot=(-0.16, 0, 0))
    k.box("brass", lx, ly - 0.24, Z + 0.99, 1.62, 0.03, 0.035)
    for d in (-0.78, 0.0, 0.78):
        k.box("brass", lx + d, ly - 0.24, Z + 0.93, 0.035, 0.03, 0.12)
    k.ledger(lx - 0.30, ly + 0.06, Z + 0.84, w=0.62, d=0.34, mat=GREEN)
    k.green_lamp(lx + 0.22, ly - 0.06, Z + 0.84)
    for j, m in enumerate(("madder", "indigo", "tan")):
        k.box(m, lx + 0.58, ly, Z + 0.89 + 0.075 * j, 0.36 - 0.03 * j, 0.28, 0.07)
    k.worker(lx - 0.30, ly + 0.50, Z + 0.06, face=270, pose="work", coat="slateblue", hat="none")

    # 7  Stock ticker under its glass dome
    tx, ty = -3.62, -0.98
    k.lathe("mahogany", tx, ty, Z, [(0.28, 0), (0.26, 0.06), (0.09, 0.14), (0.08, 0.60), (0.24, 0.68), (0.26, 0.74)], segs=14)
    k.gear("brass", tx, ty - 0.02, Z + 0.90, 0.11, t=0.06, teeth=10, spokes=5)
    k.box("brass", tx, ty, Z + 0.77, 0.26, 0.20, 0.06)
    k.lathe(CLEAR, tx, ty, Z + 0.74, [(0.21, 0), (0.21, 0.22), (0.15, 0.34), (0.03, 0.40)], segs=16, smooth=True)
    k.ball("brass", tx, ty, Z + 1.17, 0.04, detail=1)
    tape = [(0.10, 0.84), (0.28, 0.82), (0.40, 0.66), (0.36, 0.46), (0.52, 0.30), (0.62, 0.34)]
    for (a, b), (c, d) in zip(tape, tape[1:]):
        k.quad("paper", ((tx + a, ty - 0.20, Z + b), (tx + c, ty - 0.20, Z + d), (tx + c, ty - 0.08, Z + d + 0.02), (tx + a, ty - 0.08, Z + b + 0.02)))
    k.lathe("rope", tx + 0.62, ty - 0.10, Z, [(0.17, 0), (0.22, 0.30)], segs=12)
    k.lathe("paper", tx + 0.62, ty - 0.10, Z + 0.28, [(0.19, 0), (0.12, 0.08), (0.02, 0.12)], segs=8)
    k.worker(tx - 0.86, ty + 0.10, Z, face=355, pose="work", coat="madder", hat="none", holds="paper")
    k.worker(-2.38, -0.42, Z, face=0, pose="stride", coat="indigo", hat="cap", holds="paper")

    for x in (-2.42, 0.0, 2.42):
        k.pendant(x, -0.20, Z + 3.05, 0.58)


# ---------------------------------------------------------------------------------------------------------------------
# Z = -6.8: the bullion vault
# ---------------------------------------------------------------------------------------------------------------------
def _vault_door(coll) -> None:
    """Hero: the round door leaf, modelled facing the viewer and then swung on its hinge."""
    d = _Bank(coll, "Ch06_Door", seed=7)
    d.cyl("iron", 0, 0.10, 0, 0.92, 0.92, 0.18, segs=40, axis="Y")
    d.cyl("lead", 0, -0.03, 0, 0.84, 0.84, 0.12, segs=40, axis="Y")
    d.cyl("iron", 0, -0.12, 0, 0.74, 0.74, 0.08, segs=40, axis="Y")
    d.cyl(GRANITE_L, 0, -0.17, 0, 0.66, 0.66, 0.05, segs=40, axis="Y")
    for i in range(12):
        a = 2 * PI * i / 12 + PI / 12
        ca, sa = math.cos(a), math.sin(a)
        d.beam("brass", (ca * 0.80, -0.03, sa * 0.80), (ca * 1.03, -0.03, sa * 1.03), 0.105)
        d.beam("brass", (ca * 0.30, -0.22, sa * 0.30), (ca * 0.64, -0.22, sa * 0.64), 0.075, 0.06)
    d.gear("brass", 0, -0.24, 0, 0.27, t=0.07, teeth=16, spokes=6)
    d.wheel("iron", 0, -0.36, 0, 0.36, t=0.06, spokes=4)
    d.ball("brass", 0, -0.38, 0, 0.09, detail=2)
    d.box("brass", 0.0, -0.22, -0.46, 0.26, 0.06, 0.16, bevel=0.01)
    # Hinge arm, on the left of the leaf
    d.box("iron", -0.62, 0.24, 0.0, 1.10, 0.12, 0.30, bevel=0.02)
    d.box("iron", -1.08, 0.16, 0.0, 0.18, 0.26, 1.10, bevel=0.02)
    d.turned(Matrix.Translation((1.32, 1.22, coords.Z2 + 0.98)) @ Matrix.Rotation(math.radians(-20), 4, "Z"))
    d.finish()


def _vault(k: _Bank) -> None:
    Z = coords.Z2
    # Iron floor plates
    for ix in range(9):
        for iy in range(4):
            _tile(k, ("#8B8881", "#7D7A74")[(ix + iy) % 2], -4.80 + ix * 1.20, -1.55 + iy * 1.05, Z + 0.004, 1.20, 1.05, 0.010)
    # Great courses of granite
    for r in range(4):
        n = 7
        for i in range(n + 1):
            x0 = max(-5.38, -5.38 + (i - 0.5 * (r % 2)) * 10.76 / n)
            x1 = min(5.38, -5.38 + (i + 1 - 0.5 * (r % 2)) * 10.76 / n)
            if x1 - x0 > 0.2:
                k.box((GRANITE, GRANITE_L, GRANITE_D)[(i + r * 2) % 3], (x0 + x1) / 2, 2.17, Z + 0.28 + r * 0.55, x1 - x0 - 0.04, 0.10, 0.51, bevel=0.03)

    # 1 and 2  The strong room: a steel bulkhead with a round opening, gold inside, the door swung right
    ox, oz, R, yf = -1.05, Z + 0.98, 0.84, 1.62
    bm = k.bm("#5E6468")
    seg = 40
    circ, sq = [], []
    for i in range(seg):
        a = 2 * PI * i / seg + PI / 4
        ca, sa = math.cos(a), math.sin(a)
        m = max(abs(ca) / 1.28, abs(sa) / 1.12)
        circ.append((ox + ca * R, oz + sa * R))
        sq.append((ox + ca / m, max(Z, oz + sa / m)))
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new([bm.verts.new((p[0], yf, p[1])) for p in (circ[i], circ[j], sq[j], sq[i])])
        bm.faces.new([bm.verts.new(v) for v in ((circ[i][0], yf, circ[i][1]), (circ[j][0], yf, circ[j][1]), (circ[j][0], 2.12, circ[j][1]), (circ[i][0], 2.12, circ[i][1]))])
    k.quad("#5E6468", ((ox - 1.28, yf, Z), (ox - 1.28, 2.16, Z), (ox - 1.28, 2.16, oz + 1.12), (ox - 1.28, yf, oz + 1.12)))
    for r0, th, m, dy in ((R - 0.02, 0.12, "brass", 0.07), (R + 0.13, 0.13, "iron", 0.11)):
        for half in (0, 1):
            tmp = bmesh.new()
            ak.add_arch_ring(tmp, 0, 0, 0, r0, r0, th, dy, segs=20)
            bmesh.ops.transform(tmp, matrix=Matrix.Translation((ox, yf - dy / 2, oz)) @ Matrix.Rotation(PI * half, 4, "Y"), verts=tmp.verts)
            ak._merge_bm(k.bm(m), tmp)
    for i in range(16):
        a = 2 * PI * i / 16
        k.ball("brass", ox + math.cos(a) * (R + 0.195), yf - 0.12, oz + math.sin(a) * (R + 0.195), 0.035, detail=1)
    k.quad("coal", ((ox - R, 2.115, oz - R), (ox + R, 2.115, oz - R), (ox + R, 2.115, oz + R), (ox - R, 2.115, oz + R)))
    k.box("glow", ox, 2.09, oz + 0.62, 0.34, 0.03, 0.10)
    for r, (w, n) in enumerate(((0.55, 3), (0.72, 4), (0.62, 3))):
        z = oz - 0.60 + r * 0.42
        k.box("iron", ox, 1.92, z, w * 2, 0.32, 0.05)
        for i in range(n):
            for j in range(2):
                k.bar(ox + (i - (n - 1) / 2) * 0.33, 1.84, z + 0.03 + j * 0.115, l=0.30, w=0.16, h=0.11)
    k.box("iron", ox, 1.40, Z + 0.05, 0.90, 0.46, 0.10, bevel=0.02)
    for z in (-0.55, 0.55):
        k.box("iron", ox + 1.30, yf - 0.10, oz + z, 0.24, 0.26, 0.22, bevel=0.02)
    k.beadle(-0.10, 0.78, Z, face=265, staff=False)
    k.beam("umber", (0.06, 0.70, Z), (0.06, 0.70, Z + 1.18), 0.045)
    k.beam("iron", (0.06, 0.70, Z + 1.1), (0.06, 0.70, Z + 1.50), 0.03)
    k.worker(-2.10, 0.92, Z, face=35, coat="charcoal", hat="none", holds="paper")

    # 0  Racks of bar gold
    gx = -3.86
    for d in (-0.86, 0.0, 0.86):
        k.box("iron", gx + d, 1.78, Z + 0.98, 0.09, 0.50, 1.94)
    for r in range(4):
        z = Z + 0.12 + r * 0.47
        k.box("iron", gx, 1.78, z, 1.80, 0.50, 0.06)
        for h in (-1, 1):
            for i in range(2):
                for j in range(2 if (r + i + h) % 3 else 1):
                    k.bar(gx + h * 0.43 + (i - 0.5) * 0.36, 1.66, z + 0.03 + j * 0.125, l=0.33, w=0.20, h=0.12)
    k.sign("GOLD", gx, 1.50, Z + 1.98, 0.95, h=0.27, board="cream", ink="charcoal")
    k.worker(-3.40, 0.72, Z, face=95, pose="reach", coat="umber", legs="charcoal", apron="tan")
    k.worker(-4.52, 0.80, Z, face=60, pose="work", coat="indigo", hat="none", holds="paper")

    # 3  The coin cage
    cx = 4.05
    for r in range(3):
        z = Z + 0.10 + r * 0.60
        k.box("oak", cx, 1.90, z, 2.10, 0.44, 0.07)
        for i in range(5):
            if (i + r) % 5 != 3:
                k.coin_bag(cx - 0.80 + i * 0.40, 1.82, z + 0.035, s=1.12)
    for i in range(7):
        k.box("iron", cx - 1.05 + i * 0.35, 1.36, Z + 1.02, 0.045, 0.045, 2.04)
    for z in (0.10, 0.98, 1.92):
        k.box("iron", cx, 1.36, Z + z, 2.14, 0.05, 0.07)
    k.box("brass", cx + 0.17, 1.31, Z + 0.98, 0.20, 0.06, 0.26, bevel=0.01)
    k.sign("COIN", cx, 1.31, Z + 1.95, 0.85, h=0.27, board="cream", ink="charcoal")

    # 4  The safe maker filing a lock
    sx, sy = 3.55, -0.98
    k.bench(sx, sy, Z, w=1.30, d=0.52, h=0.56, mat="oak")
    k.box("iron", sx - 0.10, sy - 0.10, Z + 0.68, 0.20, 0.18, 0.18, bevel=0.015)
    k.box("brass", sx - 0.10, sy - 0.10, Z + 0.84, 0.26, 0.05, 0.22, bevel=0.01)
    k.beam("iron", (sx - 0.42, sy + 0.02, Z + 0.98), (sx + 0.10, sy - 0.12, Z + 0.93), 0.045, 0.025)
    k.beam("oak", (sx - 0.42, sy + 0.02, Z + 0.98), (sx - 0.56, sy + 0.06, Z + 0.99), 0.055)
    for i, m in enumerate(("brass", "iron", "brass")):
        k.cyl(m, sx + 0.24 + i * 0.16, sy - 0.12, Z + 0.62, 0.055, 0.055, 0.05, segs=10)
    k.worker(sx - 0.80, sy + 0.18, Z, face=350, pose="work", coat="linen", legs="umber", hat="cap", apron="umber")
    # His safe, door ajar
    ax, ay = 4.76, -0.92
    k.box(GREEN, ax, ay, Z + 0.44, 0.66, 0.56, 0.88, bevel=0.02)
    k.box("coal", ax, ay - 0.285, Z + 0.46, 0.50, 0.01, 0.68)
    k.box("oak", ax, ay - 0.29, Z + 0.46, 0.50, 0.03, 0.04)
    k.box(GREEN, ax - 0.44, ay - 0.50, Z + 0.46, 0.10, 0.50, 0.76, bevel=0.015, rot=(0, 0, -0.35))
    k.wheel("brass", ax - 0.53, ay - 0.54, Z + 0.48, 0.12, t=0.03, spokes=5, axis="X")
    k.bar(ax, ay - 0.24, Z + 0.49, l=0.28, w=0.12, h=0.09)

    # 5  Gold on the rails
    tx, ty = 1.20, -0.98
    for y in (-0.24, 0.24):
        k.box("soot", 0.9, ty + y, Z + 0.035, 4.6, 0.06, 0.05)
    for i in range(10):
        k.box("timber", -1.20 + i * 0.46, ty, Z + 0.018, 0.14, 0.74, 0.025)
    k.box("vermilion", tx, ty, Z + 0.30, 1.40, 0.66, 0.12, bevel=0.015)
    for dx in (-0.42, 0.42):
        for dy in (-0.27, 0.27):
            k.wheel("iron", tx + dx, ty + dy, Z + 0.17, 0.14, t=0.06, spokes=5)
    k.bars(tx, ty, Z + 0.35, nx=4, ny=3, nz=3, l=0.30, w=0.18, h=0.115)
    for d in (-0.22, 0.22):
        k.beam("vermilion", (tx - 0.62, ty + d, Z + 0.32), (tx - 0.80, ty + d, Z + 0.86), 0.055)
    k.beam("vermilion", (tx - 0.80, ty - 0.24, Z + 0.86), (tx - 0.80, ty + 0.24, Z + 0.86), 0.055)
    k.worker(tx - 1.32, ty, Z, face=0, pose="push", coat="moss", legs="umber", hat="cap")

    # 6  Counting coin into bags
    qx, qy = -1.38, -0.98
    k.bench(qx, qy, Z, w=1.35, d=0.56, h=0.58, mat="mahogany")
    k.box(BAIZE, qx, qy, Z + 0.622, 1.24, 0.48, 0.02)
    k.lathe(GOLD, qx - 0.32, qy - 0.04, Z + 0.63, [(0.25, 0), (0.15, 0.10), (0.03, 0.15)], segs=12)
    for i in range(6):
        k.coins(qx + 0.04 + 0.13 * (i % 3), qy - 0.14 + 0.15 * (i // 3), Z + 0.63, n=(2, 3, 4)[i % 3])
    k.coin_bag(qx + 0.54, qy + 0.02, Z + 0.63, s=0.85)
    k.coin_bag(qx + 0.52, qy - 0.42, Z, s=1.1)
    k.coin_bag(qx + 0.18, qy - 0.46, Z, s=1.0)
    k.worker(qx - 0.30, qy + 0.48, Z, face=272, pose="work", coat="charcoal", hat="none")
    k.worker(qx + 0.42, qy + 0.50, Z, face=262, pose="work", coat="plum", hat="bowler")

    # 7  Strongboxes, and the watchman with his dog
    bx, by = -3.86, -0.92
    for x, y, z, w, m in ((bx - 0.38, by, 0, 0.78, "oak"), (bx + 0.42, by + 0.06, 0, 0.72, "mahogany"), (bx - 0.02, by + 0.02, 0.44, 0.74, GREEN)):
        k.box(m, x, y, Z + z + 0.21, w, 0.50, 0.42, bevel=0.015)
        for d in (-0.30, 0.30):
            k.box("iron", x + d * w, y, Z + z + 0.21, 0.07, 0.53, 0.44)
        k.box("brass", x, y - 0.265, Z + z + 0.24, 0.13, 0.03, 0.15)
        k.box("iron", x, y, Z + z + 0.41, w * 1.03, 0.53, 0.035)
    k.dog(-2.88, -1.28, Z, face=1)
    k.worker(-4.92, -0.98, Z, face=350, coat="vermilion", legs="charcoal", hat="cap")
    k.lathe("iron", -4.70, -1.32, Z + 0.34, [(0.08, 0), (0.10, 0.03), (0.10, 0.20), (0.03, 0.28)], segs=8)
    k.cyl("glow", -4.70, -1.32, Z + 0.47, 0.105, 0.105, 0.13, segs=8)

    # Overhead: joists, a travelling chain hoist with a chest, caged lamps
    k.box("iron", 0, 0.30, Z + 2.86, 10.8, 0.16, 0.12)
    k.box("iron", 0, 0.30, Z + 2.72, 10.8, 0.05, 0.18)
    k.box("vermilion", 2.62, 0.30, Z + 2.58, 0.42, 0.22, 0.20, bevel=0.02)
    for d in (-0.13, 0.13):
        k.wheel("iron", 2.62 + d, 0.30, Z + 2.76, 0.09, t=0.05, spokes=4)
    k.beam("rope", (2.62, 0.30, Z + 2.5), (2.62, 0.30, Z + 1.92), 0.07)
    k.box("oak", 2.62, 0.30, Z + 1.58, 0.56, 0.40, 0.34, bevel=0.015)
    for d in (-0.18, 0.18):
        k.box("iron", 2.62 + d, 0.30, Z + 1.58, 0.07, 0.43, 0.36)
        k.beam("rope", (2.62 + d * 1.3, 0.30, Z + 1.74), (2.62, 0.30, Z + 1.94), 0.06)
    for x in (-2.55, 0.55):
        k.beam("iron", (x, -0.2, Z + 3.05), (x, -0.2, Z + 2.45), 0.03)
        k.cyl("glow", x, -0.2, Z + 2.30, 0.09, 0.09, 0.20, segs=10)
        for z in (2.21, 2.42):
            k.cyl("iron", x, -0.2, Z + z, 0.13, 0.13, 0.04, segs=10)


# ---------------------------------------------------------------------------------------------------------------------
# The street outside: bullion wagon under escort
# ---------------------------------------------------------------------------------------------------------------------
def _street(k: _Bank) -> None:
    k.street_and_earth(traffic=False)
    k.wagon(6.98, -1.10, 0.02, s=0.74)
    k.lamp(6.42, -1.95, 0.07, h=1.95)
    k.beadle(6.42, 0.35, 0.07, face=300)
    k.worker(6.60, 1.55, 0.07, face=275, pose="stride", coat="charcoal", hat="topper")
    k.worker(8.35, 0.55, 0.02, face=185, pose="stride", coat="vermilion", hat="cap")
    k.worker(7.55, 1.00, 0.02, face=185, pose="stride", coat="vermilion", hat="cap")
    for px, py in ((8.24, 0.42), (7.44, 0.87)):
        k.beam("umber", (px, py, 0.55), (px - 0.08, py, 1.45), 0.04)
    # Sentry box against the wall, bollards along the kerb
    k.box("indigo", 6.36, 1.95, 0.72, 0.46, 0.44, 1.30, bevel=0.015)
    k.box("coal", 6.36, 1.72, 0.66, 0.30, 0.02, 1.02)
    k.lathe("indigo", 6.36, 1.95, 1.37, [(0.34, 0), (0.05, 0.26)], segs=4)
    for y in (-0.55, 0.95, 2.05):
        k.lathe("iron", 6.86, y, 0.07, [(0.07, 0), (0.05, 0.28), (0.08, 0.32), (0.02, 0.40)], segs=8)


def build_district_cutaway(coll):
    """Build the Royal Ledger Vaults cutaway into `coll`."""
    es.make_engraved_material(f"Kit_{CLEAR}", es.hex_to_linear_rgb(CLEAR), hatch_scale=18.0, roughness=0.40, specular_ior_level=0.45, alpha=0.26, hatch_strength=0.16, bump_strength=0.0)
    for name, fn, seed in (("Shell", _shell, 6), ("Roof", _roof, 6), ("Hall", _hall, 1694), ("Count", _counting_house, 1822), ("Vault", _vault, 1844), ("Street", _street, 1866)):
        k = _Bank(coll, f"Ch06_{name}", seed=seed)
        fn(k)
        k.finish()
    _vault_door(coll)
    return list(coll.objects)
