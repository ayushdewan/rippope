"""Chapter 1: Sifting Sorting Mills, a tide mill and wool warehouse on a Thames wharf, sliced open.

  - Top floor (Z=0), flour: wheat heap, winnowing fan, sack hoist, millstones round the great spur wheel, a runner
    stone lifted for dressing, bolting reel, jigging sieves, sack scales.
  - Middle floor (Z=-3.4), wool and rags: cutters, dusting devil, fleece table under north light, bins with chalked
    grades, sorted rag heaps, the hydraulic baling press, marked bales, weighbridge and clerk.
  - Bottom floor (Z=-6.8), wheel pit and wharf store: casks, penstock, the great pit wheel and wallower, a barge at
    the water gate, a treadwheel crane, sacks, tally clerk, millwright, barrows for the lift.
  - One upright shaft at x=0 runs through all three floors. Outside: a pantiled mansard with an open loft, the lucam
    hanging over the wharf, and the waterwheel turning in its race under the piled deck.

Stock brick, red brick arches, weatherboard and pantiles; timber floors with visible joist ends.
"""

from __future__ import annotations

import math
import random

import bpy
import bmesh
from mathutils import Matrix, Vector

import coords
import engraving_style as es
from victorian_kit import Kit
from district_cutaways import _arch_kit as ak

STOCK = "#C6A871"       # London stock brick
STOCK_DK = "#A98A58"
LIME = "#E4DAC0"        # limewashed boards
BOARD = "#EDE4CE"       # outside weatherboard
PANTILE = "#A8654A"
PANTILE_DK = "#83472F"
PLANK_A, PLANK_B = "#B48E5C", "#A5804F"
DUSTY_A, DUSTY_B = "#D3BD93", "#C6AE82"
FLAG_A, FLAG_B = "#9C9484", "#8B8474"
DAY = "daylight"        # panes that glow with north light
PRESS = "#5C8069"       # engine green
GEAR = "#B4573D"        # red-oxide mill gearing
WHEAT = "#D2A24A"
FLOUR = "#F3ECDB"
SHAFT_Y = 1.30
LIFT_X, LIFT_Y = -5.17, -0.60   # keep x < LIFT_X, y < LIFT_Y clear: the app draws the moving cage there

TAU = 2.0 * math.pi


class _MillKit(Kit):
    """The shared kit plus a daylight wash for window panes."""

    def finish(self):
        rgb = es.hex_to_linear_rgb("#E6ECE2")
        for key in [q for q in self._bms if q[0] == DAY]:
            mat = es.make_engraved_material("CH01_daylight", rgb, hatch_scale=22.0, emission_rgb=rgb, emission_strength=0.45, hatch_strength=0.10)
            ak.new_mesh_obj(f"{self.prefix}_daylight", self._bms.pop(key), self.coll, mat)
        super().finish()


# ---------------------------------------------------------------------------------------------------------------------
# Small geometry helpers
# ---------------------------------------------------------------------------------------------------------------------
def _axis_m(x, y, z, axis="Y"):
    """Matrix that lays a disc built around local Z so that it turns about `axis`."""
    r = {"Z": Matrix.Identity(4), "Y": Matrix.Rotation(math.pi / 2, 4, "X"), "X": Matrix.Rotation(math.pi / 2, 4, "Y")}[axis]
    return Matrix.Translation((x, y, z)) @ r


def _merge(k, mat, tmp, m):
    tmp.transform(m)
    ak._merge_bm(k.bm(mat), tmp)


def _ring(k, mat, m, r0, r1, t, segs=36, a0=0.0, a1=TAU):
    """Flat annulus (or a sector of one) of thickness `t` in the local XY plane of `m`."""
    tmp = bmesh.new()
    full = abs(a1 - a0 - TAU) < 1e-6
    n = segs if full else segs + 1
    rows = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / segs
        c, s = math.cos(a), math.sin(a)
        rows.append([tmp.verts.new((c * r, s * r, h)) for r, h in ((r0, -t / 2), (r1, -t / 2), (r1, t / 2), (r0, t / 2))])
    for i in range(segs):
        p, q = rows[i], rows[(i + 1) % n]
        for j in range(4):
            tmp.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))
    if not full:
        tmp.faces.new(rows[0])
        tmp.faces.new(list(reversed(rows[-1])))
    _merge(k, mat, tmp, m)


def _lbox(k, mat, m, x, y, z, sx, sy, sz, rz=0.0):
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    tmp.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((sx, sy, sz, 1.0)))
    _merge(k, mat, tmp, m)


def _wheel(k, m, r, t, rim, body, spokes=8, spoke_w=0.08, teeth=0, cog="oak", cog_h=0.10, hub=0.16, face_cogs=False, phase=0.0):
    """Mill gearing: a true round rim, tapered arms and separate wooden cogs."""
    _ring(k, body, m, r - rim, r, t)
    _ring(k, body, m, 0.001, hub, t * 1.5, segs=14)
    for i in range(spokes):
        a = phase + TAU * i / spokes
        rm = (hub * 0.8 + r - rim * 0.6) / 2
        _lbox(k, body, m, math.cos(a) * rm, math.sin(a) * rm, 0, r - rim * 0.6 - hub * 0.8, spoke_w, t * 0.7, a)
    for i in range(teeth):
        a = TAU * (i + 0.5) / teeth
        w = TAU * r / teeth * 0.5
        if face_cogs:
            _lbox(k, cog, m, math.cos(a) * (r - rim * 0.45), math.sin(a) * (r - rim * 0.45), t * 0.5 + cog_h / 2, rim * 0.6, w, cog_h, a)
        else:
            _lbox(k, cog, m, math.cos(a) * (r + cog_h / 2 - 0.01), math.sin(a) * (r + cog_h / 2 - 0.01), 0, cog_h, w, t * 0.85, a)


def _poly(k, mat, pts, y0, y1):
    """Prism from an X-Z outline, extruded along Y."""
    bm = k.bm(mat)
    a = [bm.verts.new((x, y0, z)) for x, z in pts]
    b = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((a[i], b[i], b[j], a[j]))


def _polyx(k, mat, pts, x0, x1):
    """Prism from a Y-Z outline, extruded along X."""
    bm = k.bm(mat)
    a = [bm.verts.new((x0, y, z)) for y, z in pts]
    b = [bm.verts.new((x1, y, z)) for y, z in pts]
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((a[i], b[i], b[j], a[j]))


def _letters(k, mat, s, x, y, z, size, rot=None, depth=0.006):
    """Lettering merged into the kit's mesh. Upright and facing the viewer unless `rot` is given."""
    c = bpy.data.curves.new("ch01_txt", "FONT")
    c.body, c.size, c.extrude, c.align_x, c.align_y, c.resolution_u = s, size, depth, "CENTER", "CENTER", 2
    o = bpy.data.objects.new("ch01_txt", c)
    bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.transform(Matrix.Translation((x, y, z)) @ (rot or Matrix.Rotation(math.pi / 2, 4, "X")))
    k.bm(mat).from_mesh(me)
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.curves.remove(c)
    bpy.data.meshes.remove(me)


def _seg_arch(x, z0, w, h, rise, n=8):
    """Outline of a window or gate with a segmental head."""
    pts = [(x - w / 2, z0), (x + w / 2, z0)]
    for i in range(n + 1):
        u = 1.0 - 2.0 * i / n
        pts.append((x + u * w / 2, z0 + h - rise + rise * (1 - u * u)))
    return pts


def _spandrel(k, mat, x, r, z0, x0, x1, z1, y0, y1, n=18):
    """Wall over an arch of radius `r` springing at `z0`, filling the bay `x0..x1` up to `z1`."""
    arc = [(x + math.cos(math.pi * i / n) * r, z0 + math.sin(math.pi * i / n) * r) for i in range(n + 1)]
    _poly(k, mat, [(x1, z0), (x1, z1)] + [(px, z1) for px, _ in arc] + [(x0, z1), (x0, z0)] + arc[::-1], y0, y1)


def _ribbon(k, mat, pts, y0, y1, t=0.05):
    """Sheet of water following an X-Z path."""
    bm = k.bm(mat)
    rows = [[bm.verts.new((x, y, z + h)) for y, h in ((y0, 0), (y1, 0), (y1, t), (y0, t))] for x, z in pts]
    for p, q in zip(rows, rows[1:]):
        for j in range(4):
            bm.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1][::-1])


def _window(k, x, z0, w, h, cols=3, rows=4, rise=0.12, y=2.18, arch="redbrick", frame="cream"):
    """Many-paned mill window, bright with daylight, under a red brick arch."""
    _poly(k, DAY, _seg_arch(x, z0, w, h, rise), y - 0.03, y + 0.02)
    for i in range(cols + 1):
        u = -1 + 2 * i / cols
        top = z0 + h - rise + rise * (1 - u * u)
        k.box(frame, x + u * w / 2, y - 0.045, (z0 + top) / 2, 0.055 if i in (0, cols) else 0.026, 0.05, top - z0)
    for j in range(rows):
        k.box(frame, x, y - 0.045, z0 + j * (h - rise) / rows + 0.013, w, 0.05, 0.028)
    k.box("limestone", x, y - 0.08, z0 - 0.04, w + 0.18, 0.18, 0.08, bevel=0.01)
    if arch:
        n = max(7, int(w / 0.12))
        for i in range(n):
            u = -1 + 2 * (i + 0.5) / n
            k.box(arch, x + u * (w / 2 + 0.05), y - 0.02, z0 + h - rise + rise * (1 - u * u) + 0.09, w / n * 1.02, 0.09, 0.19, rot=(0, u * 0.30, 0))


def _fluff(k, mat, x, y, z, w, d, h, n=12):
    """Loose wool, rags or chaff."""
    for _ in range(n):
        u, v, t = k.rng.uniform(-1, 1), k.rng.uniform(-1, 1), k.rng.random()
        r = (0.10 + 0.07 * k.rng.random()) * min(1.0, w / 0.5)
        k.ball(mat, x + u * w / 2, y + v * d / 2, z + r * 0.4 + t * h * (1 - 0.6 * max(abs(u), abs(v))), r, sz=0.72, detail=1, smooth=False)


def _cask(k, x, y, z, r=0.27, l=0.62, mat="timber", mark=""):
    """Cask on its side with its head to the viewer."""
    m = _axis_m(x, y, z + r, "Y")
    tmp = bmesh.new()
    prof = [(r * 0.80, -l / 2), (r * 0.97, -l * 0.2), (r, 0), (r * 0.97, l * 0.2), (r * 0.80, l / 2)]
    rows = [[tmp.verts.new((math.cos(TAU * i / 16) * q, math.sin(TAU * i / 16) * q, h)) for i in range(16)] for q, h in prof]
    for a, b in zip(rows, rows[1:]):
        for i in range(16):
            tmp.faces.new((a[i], a[(i + 1) % 16], b[(i + 1) % 16], b[i]))
    tmp.faces.new(list(reversed(rows[0])))
    tmp.faces.new(rows[-1])
    _merge(k, mat, tmp, m)
    for h in (-0.40, -0.18, 0.18):
        _ring(k, "iron", _axis_m(x, y + h * l, z + r, "Y"), r * 0.7, r * (0.90 if abs(h) > 0.3 else 1.0), 0.04, segs=16)
    k.cyl("oak", x, y - l / 2 + 0.005, z + r, r * 0.68, r * 0.68, 0.03, segs=16, axis="Y")
    if mark:
        _letters(k, "cream", mark, x, y - l / 2 - 0.016, z + r, r * 0.55)


def _sacks(k, spots, mat="linen", s=1.0):
    for x, y, z in spots:
        k.sack(x, y, z, s=s, mat=mat)


def _lying_sack(k, x, y, z, mat="linen", rot=0.0, s=1.0):
    k.ball(mat, x, y, z + 0.13 * s, 0.17 * s, sx=1.7, sy=1.05, sz=0.78, detail=2, smooth=False)


def _lantern(k, x, y, z_ceil, drop=0.55):
    k.cyl("iron", x, y, z_ceil - drop / 2, 0.012, 0.012, drop, segs=6)
    z = z_ceil - drop
    k.cyl("iron", x, y, z + 0.10, 0.12, 0.03, 0.09, segs=8)
    k.cyl("glow", x, y, z - 0.02, 0.075, 0.085, 0.16, segs=8)
    k.cyl("iron", x, y, z - 0.12, 0.09, 0.09, 0.03, segs=8)


# ---------------------------------------------------------------------------------------------------------------------
# Walls, floors, roof, wharf
# ---------------------------------------------------------------------------------------------------------------------
def _span(k, mat, x0, x1, y0, y1, z, h, bevel=0.0):
    """Slab between `x0` and `x1`, notched at its front left corner so that nothing stands before the lift."""
    if y0 < LIFT_Y and x0 < LIFT_X:
        k.box(mat, (LIFT_X + x1) / 2, (y0 + LIFT_Y) / 2, z, x1 - LIFT_X, LIFT_Y - y0, h, bevel=bevel)
        y0 = LIFT_Y
    k.box(mat, (x0 + x1) / 2, (y0 + y1) / 2, z, x1 - x0, y1 - y0, h, bevel=bevel)


def _timber_floor(k, z, a, b, spec):
    """Planked floor on joists whose sawn ends show at the cut, on a long front girder."""
    n = 9
    for i in range(n):
        y = -2.08 + 4.36 * (i + 0.5) / n
        x0 = LIFT_X if y < LIFT_Y else -5.65
        k.box(a if i % 2 else b, (x0 + 5.65) / 2, y, z - 0.03, 5.65 - x0, 4.36 / n - 0.008, 0.06)
    _span(k, "umber", -5.65, 5.65, -1.93, 2.17, z - 0.17, 0.22)
    for i in range(23):
        x = -5.02 + i * 0.468
        k.box("oak", x, -2.06, z - 0.155, 0.16, 0.18, 0.17)
    k.box("timber", 0.255, -2.05, z - 0.30, 10.85, 0.22, 0.12, bevel=0.01)
    k.box("oak", 0.265, -2.13, z - 0.03, 10.87, 0.06, 0.075)
    for x in (-4.8, -2.4, 0.0, 2.4, 4.8):
        k.box("iron", x, -2.17, z - 0.30, 0.20, 0.03, 0.16, bevel=0.01)


def _shell(k):
    # Side walls: brick below, boarded frame above.
    # The left one starts behind the lift; a slim pier and post carry the front corner just right of it.
    for s, cy, d in ((-1, 0.85, 2.90), (1, 0.09, 4.42)):
        k.box(STOCK, s * 5.60, cy, -3.70, 0.40, d, 7.00)
        front = cy - d / 2 - 0.01
        for i in range(31):
            z = -6.75 + 0.222 * i
            k.box("redbrick" if i % 2 else STOCK_DK, s * 5.60, front, z, 0.44 if i % 2 else 0.36, 0.08, 0.20)
            if s < 0:
                k.box("redbrick" if i % 2 else STOCK_DK, -5.05, -2.05, z, 0.24 if i % 2 else 0.19, 0.24, 0.20)
        k.box(LIME, s * 5.55, cy, 1.32, 0.18, d - 0.1, 3.00)
        for i in range(13):
            k.box(BOARD, s * 5.70, cy, -0.06 + 0.235 * i, 0.07, d + 0.02, 0.235, rot=(0, s * -0.12, 0))
    k.box("timber", 5.56, -2.12, 1.32, 0.26, 0.20, 3.00, bevel=0.012)
    k.box("timber", -5.07, -2.08, 1.40, 0.19, 0.19, 2.80, bevel=0.012)
    for z in (-0.17, -3.57):
        k.cyl("iron", 5.60, -2.20, z, 0.16, 0.16, 0.05, segs=12, axis="Y")
        k.cyl("brass", 5.60, -2.23, z, 0.05, 0.05, 0.05, segs=8, axis="Y")
    # Back walls.
    k.box(LIME, 0, 2.34, 1.32, 11.2, 0.22, 3.0)
    k.box(STOCK, 0, 2.34, -1.95, 11.2, 0.24, 3.6)
    k.box("#8F7F66", 0, 2.36, -5.45, 11.2, 0.20, 3.5)
    _timber_floor(k, coords.Z0, DUSTY_A, DUSTY_B, 0)
    _timber_floor(k, coords.Z1, PLANK_A, PLANK_B, 1)
    # Flagged quay floor on rubble footings.
    k.box("crypt", -0.30, 0.10, -6.99, 12.1, 4.36, 0.34)
    rng = random.Random(7)
    for row in range(5):
        x, i = -5.55 - 0.3 * (row % 2), 0
        while x < 5.5:
            w = rng.uniform(0.75, 1.15)
            x1 = min(5.5, x + w)
            x0 = max(LIFT_X if row < 2 else -5.5, x)
            if x1 - x0 > 0.05:
                k.box((FLAG_A, FLAG_B, "#A59C88")[rng.randrange(3)], (x0 + x1) / 2, -2.08 + 4.3 * (row + 0.5) / 5, -6.83, x1 - x0 - 0.02, 4.3 / 5 - 0.02, 0.06)
            x += w
    for i in range(20):
        k.box(("limestone", "#B5A88E", "#A2957C")[i % 3], -6.04 + i * 0.607, -2.14, -6.96, 0.585, 0.16, 0.26, bevel=0.02)
    k.box("crypt", -0.22, 0.05, -7.13, 12.44, 4.7, 0.14)
    ak.add_elevator_shaft(k.coll, k.prefix, z_top=2.95)


def _roof(k):
    """Pantiled mansard with its middle bay left open on the loft, and the lucam over the wharf."""
    eave, knee, ridge = (-2.38, 3.02), (-1.42, 4.10), (0.10, 4.62)
    # Eaves beam with the firm's name.
    _span(k, "timber", -5.85, 5.85, -2.30, 2.40, 2.88, 0.16, bevel=0.01)
    k.box("umber", 0.365, -2.32, 2.93, 11.07, 0.10, 0.34, bevel=0.012)
    k.box("cream", 0, -2.46, 2.93, 7.4, 0.06, 0.42, bevel=0.012)
    for dz in (-0.21, 0.21):
        k.box(GEAR, 0, -2.49, 2.93 + dz, 7.5, 0.05, 0.045)
    _letters(k, "charcoal", "SIFTING  &  SORTING  MILLS", 0, -2.50, 2.92, 0.40, depth=0.012)
    for x, name, w in ((-4.49, "FLOUR", 1.30), (4.72, "WOOL & RAGS", 1.85)):
        k.box("cream", x, -2.42, 2.93, w, 0.06, 0.30, bevel=0.01)
        _letters(k, GEAR, name, x, -2.46, 2.92, 0.25, depth=0.012)

    def slope(x0, x1, p, q, side=1):
        (ya, za), (yb, zb) = p, q
        L, ang = math.hypot(yb - ya, zb - za), math.atan2(zb - za, yb - ya)
        cx = (x0 + x1) / 2
        k.box(PANTILE if side > 0 else "oak", cx, (ya + yb) / 2, (za + zb) / 2, x1 - x0, L, 0.07, rot=(ang, 0, 0))
        if side < 0:
            for i in range(9):
                k.beam("timber", (-1.2 + 0.3 * i, ya, za - 0.08), (-1.2 + 0.3 * i, yb, zb - 0.08), 0.08, 0.08)
            return
        n = int((x1 - x0) / 0.24)
        for i in range(n):
            x = x0 + (x1 - x0) * (i + 0.5) / n
            k.beam(PANTILE, (x, ya, za + 0.05), (x, yb, zb + 0.05), 0.075, 0.06)
        courses = max(2, int(L / 0.36))
        for j in range(1, courses):
            f = j / courses
            k.box(PANTILE_DK, cx, ya + (yb - ya) * f - 0.03, za + (zb - za) * f + 0.055, x1 - x0, 0.03, 0.05, rot=(ang, 0, 0))

    for x0, x1 in ((LIFT_X, -1.45), (1.45, 5.85)):
        slope(x0, x1, eave, knee)
        slope(x0, x1, knee, ridge)
        k.box("lead", (x0 + x1) / 2, knee[0], knee[1] + 0.03, x1 - x0, 0.12, 0.08)
        for x in (x0 + 0.03, x1 - 0.03):
            for p, q in ((eave, knee), (knee, ridge)):
                k.beam("timber", (x, p[0], p[1] + 0.06), (x, q[0], q[1] + 0.06), 0.10, 0.14)
    slope(-5.85, 5.85, ridge, (2.42, 3.05), side=-1)
    # Behind the lift the roof is notched: a short slope and a boarded return under it.
    notch = (LIFT_Y, knee[1] + (ridge[1] - knee[1]) * (LIFT_Y - knee[0]) / (ridge[0] - knee[0]))
    slope(-5.85, LIFT_X, notch, ridge)
    k.box(BOARD, -5.50, LIFT_Y + 0.08, (3.0 + notch[1]) / 2, 0.68, 0.10, notch[1] - 3.0)
    for i in range(6):
        k.box("cream", -5.50, LIFT_Y + 0.02, 3.10 + i * 0.22, 0.68, 0.03, 0.21, rot=(0.12, 0, 0))
    for i in range(29):
        k.cyl(PANTILE_DK, -5.7 + i * 0.407, ridge[0], ridge[1] + 0.05, 0.085, 0.085, 0.40, segs=8, axis="X")
    # Gable ends.
    pts = [eave, (2.42, 3.02), ridge, knee]
    _polyx(k, BOARD, pts, 5.62, 5.80)
    _polyx(k, BOARD, [(LIFT_Y + 0.05, 3.02), (2.42, 3.02), ridge, (LIFT_Y + 0.05, notch[1])], -5.80, -5.62)
    _polyx(k, BOARD, [eave, (LIFT_Y, 3.02), notch, knee], LIFT_X + 0.04, LIFT_X + 0.16)
    # Loft: garner bins full of wheat, trusses, the shaft's top bearing and the hoist barrel.
    k.box(DUSTY_A, 0, -0.1, 3.00, 2.9, 4.4, 0.06)
    for x in (-1.40, 1.40):
        k.beam("timber", (x, -2.2, 3.05), (x, -1.42, 4.08), 0.13)
        k.beam("timber", (x, -1.42, 4.08), (x, 0.1, 4.58), 0.13)
        k.beam("timber", (x, -1.30, 3.05), (x, -1.30, 4.05), 0.13)
    for x, h in ((-0.95, 0.34), (-0.32, 0.26), (0.32, 0.30), (0.95, 0.22)):
        k.box("oak", x, -0.2, 3.28, 0.60, 0.9, 0.52, bevel=0.01)
        k.box("timber", x, -0.66, 3.28, 0.05, 0.05, 0.56)
        k.lathe(WHEAT if x != 0.32 else "#E0C58A", x, -0.2, 3.50, [(0.33, 0), (0.22, h * 0.6), (0.03, h)], segs=9)
    k.worker(0.62, -1.35, 3.03, face=100, pose="work", coat="cream", hat="cap", legs="tan", holds="broom", s=0.72)
    _sacks(k, [(-1.0, -1.45, 3.03), (-0.70, -1.55, 3.03), (-0.86, -1.25, 3.03)], s=0.8)
    # Dormers with sash windows.
    for x in (-4.45, -2.75, 2.75, 4.45):
        k.box(BOARD, x, -1.75, 3.62, 0.84, 0.9, 0.80)
        for i in range(4):
            k.box("cream", x, -2.21, 3.33 + i * 0.19, 0.84, 0.03, 0.17, rot=(0.12, 0, 0))
        k.box(DAY, x, -2.235, 3.66, 0.46, 0.03, 0.52)
        for u in (-0.23, 0, 0.23):
            k.box("umber", x + u, -2.255, 3.66, 0.03, 0.03, 0.54)
        for v in (-0.26, 0, 0.26):
            k.box("umber", x, -2.255, 3.66 + v, 0.50, 0.03, 0.03)
        for s in (-1, 1):
            k.box(PANTILE, x + s * 0.25, -1.65, 4.13, 0.64, 1.25, 0.06, rot=(0, s * 0.62, 0))
        _poly(k, BOARD, [(x - 0.42, 4.0), (x + 0.42, 4.0), (x, 4.29)], -2.20, -2.10)
    # Ventilating cupola with weathervane.
    cx = -3.6
    k.box(BOARD, cx, 0.1, 4.78, 0.76, 0.66, 0.44, bevel=0.01)
    for i in range(3):
        k.box("umber", cx, -0.24, 4.67 + i * 0.11, 0.58, 0.03, 0.06, rot=(0.5, 0, 0))
    k.cyl("lead", cx, 0.1, 5.13, 0.60, 0.05, 0.32, segs=4, rot=(0, 0, math.pi / 4))
    k.cyl("iron", cx, 0.1, 5.42, 0.014, 0.014, 0.32, segs=6)
    k.beam("brass", (cx - 0.24, 0.1, 5.45), (cx + 0.22, 0.1, 5.45), 0.03, 0.03)
    _poly(k, "brass", [(cx + 0.12, 5.38), (cx + 0.32, 5.45), (cx + 0.12, 5.53)], 0.085, 0.115)
    # Drying-kiln stack.
    k.box(STOCK, 3.55, 1.3, 4.35, 0.62, 0.50, 1.10, bevel=0.01)
    k.box("redbrick", 3.55, 1.3, 4.87, 0.74, 0.62, 0.10)
    for dx in (-0.16, 0.16):
        k.lathe("terracotta", 3.55 + dx, 1.3, 4.92, [(0.11, 0), (0.09, 0.18), (0.115, 0.22), (0.10, 0.28)], segs=10)
    k.smoke(3.42, 1.3, 5.24, s=0.20, puffs=6, drift=(2.6, 0.0), mat="darksmoke")
    # The lucam: a boarded cabin on brackets over the wharf, with its chain and a sack coming up.
    x0, x1, ly, z0, z1 = 5.72, 7.28, -0.35, 3.30, 4.22
    k.box(BOARD, (x0 + x1) / 2, ly, (z0 + z1) / 2, x1 - x0, 1.10, z1 - z0)
    for i in range(5):
        k.box("cream", (x0 + x1) / 2, ly - 0.565, z0 + 0.09 + i * 0.185, x1 - x0, 0.03, 0.18, rot=(0.12, 0, 0))
        k.box("cream", x1 + 0.01, ly, z0 + 0.09 + i * 0.185, 0.03, 1.12, 0.18, rot=(0, -0.12, 0))
    k.box("timber", (x0 + x1) / 2, ly, z0 - 0.05, x1 - x0 + 0.08, 1.20, 0.10)
    for x in (x0 + 0.05, x1 - 0.02):
        k.box("timber", x, ly - 0.58, (z0 + z1) / 2, 0.08, 0.06, z1 - z0)
    k.box(DAY, 6.50, ly - 0.60, 3.84, 0.42, 0.03, 0.40)
    for u in (-0.21, 0, 0.21):
        k.box("umber", 6.50 + u, ly - 0.62, 3.84, 0.03, 0.03, 0.42)
    k.box("umber", 6.50, ly - 0.62, 3.84, 0.45, 0.03, 0.03)
    _polyx(k, BOARD, [(ly - 0.55, z1), (ly + 0.55, z1), (ly, z1 + 0.46)], x0, x1 - 0.03)
    for s in (-1, 1):
        L, a = math.hypot(0.68, 0.56), math.atan2(0.56, 0.68)
        k.box(PANTILE, (x0 + x1) / 2 + 0.03, ly + s * 0.34, z1 + 0.22, x1 - x0 + 0.26, L, 0.07, rot=(-s * a, 0, 0))
    for i in range(7):
        x = x0 + 0.02 + i * 0.27
        k.beam(PANTILE, (x, ly - 0.66, z1 - 0.02), (x, ly, z1 + 0.52), 0.07, 0.06)
    k.box(PANTILE_DK, (x0 + x1) / 2 + 0.03, ly, z1 + 0.54, x1 - x0 + 0.28, 0.12, 0.09)
    for y in (ly - 0.48, ly + 0.48):
        k.beam("timber", (5.80, y, 2.20), (7.10, y, z0 - 0.06), 0.12)
    k.beam("timber", (7.20, ly, z1 + 0.18), (7.66, ly, z1 + 0.18), 0.12)
    k.wheel("iron", 7.55, ly, z1 + 0.02, 0.13, t=0.05, spokes=5)
    k.tube("iron", [(7.55 + 0.12, ly, z1 + 0.02), (7.55 + 0.12, ly, 2.14)], 0.016, segs=6)
    k.sack(7.67, ly, 1.70, s=1.05)


def _wharf(k):
    """Piled deck at Z=0 over the mill race, where the waterwheel turns."""
    x0, x1, y0, y1 = 6.05, 9.15, -2.25, 2.40
    n = 11
    for i in range(n):
        k.box("oak" if i % 2 else "#8C6B45", x0 + (x1 - x0) * (i + 0.5) / n, (y0 + y1) / 2, -0.05, (x1 - x0) / n - 0.012, y1 - y0, 0.10)
    for y in (-2.16, 0.0, 2.25):
        k.box("timber", (x0 + x1) / 2, y, -0.22, x1 - x0 + 0.06, 0.22, 0.24, bevel=0.012)
    k.box("umber", x1 - 0.06, (y0 + y1) / 2, 0.07, 0.14, y1 - y0, 0.14, bevel=0.01)
    for y in (-2.10, 2.20):
        for x in (6.24, 9.06):
            k.cyl("timber", x, y, -3.55, 0.12, 0.10, 6.70, segs=10)
            k.cyl("iron", x, y, -0.45, 0.125, 0.125, 0.06, segs=10)
    for y in (2.20,):
        k.beam("timber", (6.28, y, -0.45), (8.98, y, -3.0), 0.10)
        k.beam("timber", (8.98, y, -0.45), (6.28, y, -3.0), 0.10)
    k.beam("timber", (6.28, -2.10, -0.95), (7.05, -2.10, -0.34), 0.10)
    k.beam("timber", (8.98, -2.10, -0.95), (8.21, -2.10, -0.34), 0.10)
    # River wall behind the wheel, broken off to the right.
    rng = random.Random(3)
    for i in range(16):
        z = -6.05 + i * 0.355
        w = 1.75 - 0.05 * i + rng.uniform(-0.16, 0.16)
        k.box((STOCK, STOCK_DK, "#8F7F66")[i % 3 if i > 3 else 2], x0 + w / 2, 1.9, z, w, 0.4, 0.35)
    # Water, foam and the bed.
    _poly(k, "water", [(6.02, -6.30), (9.15, -6.30), (8.95, -6.62), (6.02, -6.62)], y0, y1)
    _poly(k, "crypt", [(6.02, -6.62), (8.95, -6.62), (8.75, -6.86), (8.35, -7.00), (8.1, -7.2), (6.02, -7.2)], y0, y1)
    for i in range(9):
        k.box("steam", 6.35 + (i * 0.63) % 2.4, y0 + 0.25 + 0.21 * i, -6.292, 0.55 - 0.03 * i, 0.035, 0.012)
    # The wheel, face to the viewer.
    cx, cz, r, w, yc = 7.58, -4.70, 1.38, 0.86, -1.00
    for y in (yc - w / 2, yc + w / 2):
        m = _axis_m(cx, y, cz, "Y")
        _ring(k, "timber", m, r - 0.26, r, 0.07, segs=40)
        _ring(k, "iron", m, r - 0.03, r + 0.012, 0.09, segs=40)
        _ring(k, "iron", m, 0.0, 0.24, 0.12, segs=16)
        for i in range(10):
            a = TAU * i / 10
            _lbox(k, "oak", m, math.cos(a) * 0.66, math.sin(a) * 0.66, 0, 1.00, 0.10, 0.07, a)
    for i in range(26):
        a = TAU * i / 26
        c, s = math.cos(a), math.sin(a)
        k.box("oak", cx + c * (r - 0.12), yc, cz + s * (r - 0.12), 0.27, w, 0.035, rot=(0, -a - 0.55, 0))
    k.cyl("iron", cx, yc, cz, 0.11, 0.11, 2.1, segs=12, axis="Y")
    k.cyl("brass", cx, yc - w / 2 - 0.10, cz, 0.14, 0.14, 0.08, segs=12, axis="Y")
    k.box("timber", cx, yc + 1.05, cz - 0.95, 0.34, 0.34, 1.6)
    # Launder with its sluice, and water going over the wheel.
    k.box("oak", 6.72, yc, -3.02, 1.40, 0.66, 0.06)
    for y in (yc - 0.33, yc + 0.33):
        k.box("oak", 6.72, y, -2.90, 1.40, 0.05, 0.28)
    for x in (6.10, 6.75, 7.35):
        k.box("timber", x, yc - 0.37, -2.92, 0.07, 0.05, 0.36)
    k.box("water", 6.75, yc, -2.86, 1.44, 0.60, 0.06)
    fall = [(7.42, -2.86)]
    for i in range(13):
        a = math.radians(96 - 13 * i)
        fall.append((cx + math.cos(a) * (r + 0.07 + 0.004 * i), cz + math.sin(a) * (r + 0.07) + max(0.0, 0.34 - 0.17 * i)))
    fall.append((8.62, -6.26))
    _ribbon(k, "#C4D6D6", fall, yc - 0.32, yc + 0.32)
    _ribbon(k, "steam", [(x + 0.012, z + 0.02) for x, z in fall[1:]], yc - 0.20, yc - 0.06)
    _ribbon(k, "steam", [(x + 0.012, z + 0.02) for x, z in fall[1:]], yc + 0.08, yc + 0.18)
    for i in range(16):
        a = i * 2.4
        k.ball("steam", 8.15 + math.cos(a) * 0.52, yc - 0.1 + math.sin(a) * 0.45, -6.24 + 0.05 * (i % 3), 0.09 + 0.05 * (i % 4) / 3, detail=1, smooth=False)
    # Sluice keeper on his catwalk.
    k.box("oak", 6.75, yc + 0.72, -2.66, 1.45, 0.60, 0.07)
    k.beam("timber", (7.42, yc + 0.45, -2.66), (7.42, yc + 0.45, -1.95), 0.05)
    k.beam("timber", (6.10, yc + 0.45, -1.97), (7.42, yc + 0.45, -1.97), 0.05)
    k.worker(6.42, yc + 0.70, -2.62, face=0, pose="work", coat="teal", hat="cap", s=0.92)
    k.beam("iron", (6.98, yc, -2.95), (6.98, yc, -1.78), 0.06)
    k.valve(6.98, yc - 0.06, -1.90, r=0.17)
    # Dray, loaders and wharf clutter.
    k.cart(6.95, -0.75, 0.0, face=0, s=0.78, load="sacks", body="#7A3F2E")
    k.worker(7.62, 0.35, 0.0, face=300, pose="reach", coat="linen", legs="umber", hat="cap", s=0.92)
    k.worker(6.45, 1.05, 0.0, face=300, pose="stand", coat="charcoal", hat="topper", holds="paper", s=0.95)
    k.lamp(8.72, 1.50, 0.0, h=1.75)
    for x, y in ((8.20, 1.85), (8.55, 1.95), (7.85, 2.0)):
        k.barrel(x, y, 0.0, s=0.85)
    for x in (6.35, 8.80):
        k.lathe("iron", x, -2.02, 0.0, [(0.10, 0), (0.075, 0.16), (0.13, 0.24), (0.10, 0.30)], segs=10)
    k.tube("rope", [(6.35, -2.13, 0.12), (6.75, -2.20, 0.02), (7.3, -2.18, 0.02), (7.55, -2.26, -0.35), (7.55, -2.27, -0.9)], 0.028, segs=6)


# ---------------------------------------------------------------------------------------------------------------------
# Top floor: from wheat to weighed flour
# ---------------------------------------------------------------------------------------------------------------------
def _hopper(k, x, y, z, top=0.42, bot=0.09, h=0.42, mat="oak", fill=None):
    q = math.pi / 4
    k.cyl(mat, x, y, z + h / 2, bot * 1.414, top * 1.414, h, segs=4, rot=(0, 0, q))
    k.box("timber", x, y, z + h, top * 2.08, top * 2.08, 0.05)
    if fill:
        k.lathe(fill, x, y, z + h + 0.02, [(top * 0.92, 0), (top * 0.5, 0.10), (0.02, 0.17)], segs=9)


def _hurst(k, x, y, z, h=0.55, w=1.24):
    for dx in (-w / 2 + 0.07, w / 2 - 0.07):
        for dy in (-w / 2 + 0.10, w / 2 - 0.10):
            k.box("timber", x + dx, y + dy, z + h / 2, 0.14, 0.14, h, bevel=0.01)
    k.box("timber", x, y - w / 2 + 0.10, z + h - 0.05, w + 0.08, 0.16, 0.14, bevel=0.01)
    k.box("oak", x, y, z + h + 0.02, w + 0.04, w, 0.06, bevel=0.01)


def _milling(k, z):
    # Back wall: limewashed boards, posts and braces, small casements.
    for i in range(10):
        k.box(LIME if i % 2 else "#DDD1B4", 0, 2.215, z + 0.12 + 0.235 * i, 10.8, 0.035, 0.23, rot=(0.06, 0, 0))
    for x in (-5.25, -3.62, -1.2, 1.2, 3.62, 5.25):
        k.box("timber", x, 2.13, z + 1.25, 0.15, 0.14, 2.5, bevel=0.01)
    for x, s in ((-3.62, 1), (-1.2, -1), (1.2, 1), (3.62, -1), (-3.62, -1), (3.62, 1)):
        k.beam("timber", (x, 2.12, z + 1.35), (x + s * 0.75, 2.12, z + 2.12), 0.10)
    for x in (-4.45, -2.42, 2.42, 4.45):
        _window(k, x, z + 0.72, 0.72, 0.98, cols=3, rows=4, rise=0.02, arch=None, y=2.16)
    k.box("cream", 0.02, 2.12, z + 1.08, 0.80, 0.03, 0.42, bevel=0.01)
    _letters(k, GEAR, "NO NAKED\nLIGHTS", 0.02, 2.095, z + 1.13, 0.155)
    # Oak posts through the middle of the room.
    for x in (-2.4, 2.4):
        k.box("timber", x, 0.15, z + 1.42, 0.13, 0.13, 2.84, bevel=0.012)
        for s in (-1, 1):
            k.beam("timber", (x, 0.15, z + 1.95), (x + s * 0.55, 0.15, z + 2.62), 0.08)
        k.box("limestone", x, 0.15, z + 0.05, 0.26, 0.26, 0.10, bevel=0.01)

    # Hero: the upright shaft, the great spur wheel and its two stone nuts.
    y = SHAFT_Y
    k.cyl("timber", 0, y, z + 1.30, 0.11, 0.11, 2.6, segs=8)
    for h in (0.62, 1.25, 1.75):
        k.cyl("iron", 0, y, z + h, 0.125, 0.125, 0.06, segs=8)
    _wheel(k, _axis_m(0, y, z + 0.32, "Z"), 0.76, 0.15, 0.15, GEAR, spokes=6, spoke_w=0.13, teeth=36, cog_h=0.09)
    for s in (-1, 1):
        _wheel(k, _axis_m(s * 1.16, y - 0.10, z + 0.32, "Z"), 0.26, 0.16, 0.08, "iron", spokes=4, teeth=13, cog="iron", cog_h=0.07, hub=0.09)
    _wheel(k, _axis_m(0, y, z + 1.62, "Z"), 0.40, 0.10, 0.10, GEAR, spokes=6, spoke_w=0.07, teeth=22, cog_h=0.07, hub=0.13)
    _wheel(k, _axis_m(0.30, y, z + 1.93, "X"), 0.24, 0.10, 0.08, "iron", spokes=5, teeth=14, cog="iron", cog_h=0.06, hub=0.07)
    k.lineshaft(0.30, 4.75, y, z + 1.93, drops=[(2.52, 1.35, z + 0.98)], hangers=3, pulley=0.19)
    k.lineshaft(-4.6, -0.30, y, z + 1.93, hangers=3)
    for m in ((-0.30, "X"),):
        _wheel(k, _axis_m(m[0], y, z + 1.93, m[1]), 0.24, 0.10, 0.08, "iron", spokes=5, teeth=14, cog="iron", cog_h=0.06, hub=0.07)

    # 0. Sack hoist: a sack coming up through the trap doors.
    x = -3.6
    k.box("coal", x, 0.95, z + 0.006, 0.92, 0.86, 0.012)
    for s in (-1, 1):
        k.box("oak", x + s * 0.56, 0.95, z + 0.20, 0.05, 0.84, 0.44, rot=(0, s * 0.35, 0))
        k.box("iron", x + s * 0.57, 0.62, z + 0.20, 0.06, 0.05, 0.40, rot=(0, s * 0.35, 0))
    k.sack(x, 0.95, z + 0.30, s=1.25)
    k.tube("iron", [(x, 0.95, z + 0.80), (x, 1.25, z + 1.86)], 0.018, segs=6)
    k.cyl("oak", x, y, z + 1.93, 0.15, 0.15, 0.62, segs=14, axis="X")
    for dx in (-0.33, 0.33):
        k.cyl("iron", x + dx, y, z + 1.93, 0.21, 0.21, 0.05, segs=16, axis="X")
    k.worker(x - 0.78, 0.90, z, face=0, pose="reach", coat="cream", legs="tan", hat="cap", apron="linen")
    _sacks(k, [(-4.95, 1.75, z), (-4.65, 1.90, z), (-4.98, 1.45, z), (-4.80, 1.68, z + 0.34)])

    # 1. Stones at work: tun, horse, hopper and meal spout.
    x, yy = -1.2, 1.20
    _hurst(k, x, yy, z)
    k.cyl("oak", x, yy, z + 0.78, 0.60, 0.58, 0.40, segs=12)
    for h in (0.64, 0.92):
        k.cyl("iron", x, yy, z + h, 0.612, 0.606, 0.035, segs=12)
    for dx in (-0.34, 0.34):
        for dy in (-0.30, 0.30):
            k.box("timber", x + dx, yy + dy, z + 1.18, 0.05, 0.05, 0.44)
    for dy in (-0.30, 0.30):
        k.box("timber", x, yy + dy, z + 1.38, 0.80, 0.05, 0.06)
    k.box("oak", x + 0.03, yy, z + 1.14, 0.42, 0.24, 0.05, rot=(0, 0.16, 0))
    _hopper(k, x, yy, z + 1.22, top=0.40, bot=0.08, h=0.46, fill=WHEAT)
    k.box("oak", x - 0.12, yy - 0.72, z + 0.52, 0.18, 0.30, 0.05, rot=(0.75, 0, 0))
    k.box("oak", x - 0.12, yy - 0.86, z + 0.20, 0.52, 0.34, 0.36, bevel=0.01)
    k.lathe(FLOUR, x - 0.12, yy - 0.86, z + 0.37, [(0.17, 0), (0.08, 0.10), (0.01, 0.15)], segs=9)
    k.worker(x - 0.72, yy - 0.86, z, face=0, pose="work", coat="cream", legs="tan", hat="bowler", apron="linen")

    # 2. Stone dressing: the runner swung up on its crane to show its furrows.
    x = 1.28
    _hurst(k, x, yy, z, w=1.16)
    k.cyl("#C9BFAA", x, yy, z + 0.66, 0.55, 0.55, 0.20, segs=26)
    k.box("timber", x + 0.72, 1.62, z + 1.05, 0.13, 0.13, 2.1, bevel=0.01)
    k.beam("timber", (x + 0.72, 1.62, z + 1.96), (x - 0.10, 1.05, z + 1.96), 0.11)
    k.beam("timber", (x + 0.72, 1.62, z + 1.35), (x + 0.15, 1.22, z + 1.93), 0.08)
    k.cyl("iron", x, 1.12, z + 1.86, 0.035, 0.035, 0.30, segs=8)
    k.wheel("iron", x, 1.12, z + 2.02, 0.13, t=0.03, spokes=4, axis="Z")
    m = _axis_m(x, 1.02, z + 1.28, "Y")
    _ring(k, "#D6CCB6", m, 0.09, 0.50, 0.17, segs=30)
    _ring(k, "iron", m, 0.495, 0.51, 0.05, segs=30)
    for i in range(10):
        a = TAU * i / 10
        for j, (r0, r1) in enumerate(((0.14, 0.47), (0.24, 0.47), (0.35, 0.48))):
            off = j * 0.075
            rm = (r0 + r1) / 2
            _lbox(k, "#8A7F6C", m, math.cos(a) * rm - math.sin(a) * off, math.sin(a) * rm + math.cos(a) * off, 0.085, r1 - r0, 0.020, 0.012, a)
    _ring(k, "iron", _axis_m(x, 1.02, z + 1.28, "Y"), 0.54, 0.60, 0.05, segs=16, a0=0, a1=math.pi)
    k.worker(x - 0.52, 0.42, z, face=52, pose="work", coat="tan", legs="umber", hat="cap", apron="umber", holds="hammer")
    k.box("umber", x + 0.42, 0.42, z + 0.10, 0.34, 0.22, 0.20, bevel=0.01)

    # 3. Bolting reel: a silk-clad hexagon turning in its long chest above four sacks.
    x, yy = 3.65, 1.40
    for dx in (-0.98, 0.98):
        k.box("oak", x + dx, yy, z + 0.95, 0.06, 0.74, 1.72, bevel=0.01)
    k.box("oak", x, yy + 0.36, z + 1.20, 1.96, 0.03, 1.20)
    k.box("oak", x, yy + 0.20, z + 1.82, 2.08, 0.36, 0.06, bevel=0.01)
    k.box("oak", x, yy - 0.36, z + 1.80, 2.02, 0.05, 0.07)
    k.box("oak", x, yy - 0.18, z + 0.68, 1.92, 0.05, 0.34, rot=(-0.55, 0, 0))
    k.cyl(FLOUR, x, yy - 0.02, z + 1.27, 0.33, 0.33, 1.72, segs=6, axis="X", rot=(0.26, 0, 0))
    for i in range(6):
        a = 0.26 + TAU * (i + 0.5) / 6
        k.beam("umber", (x - 0.88, yy - 0.02 + math.cos(a) * 0.335, z + 1.27 + math.sin(a) * 0.335), (x + 0.88, yy - 0.02 + math.cos(a) * 0.335, z + 1.27 + math.sin(a) * 0.335), 0.035)
    for dx in (-0.6, -0.2, 0.2, 0.6):
        k.cyl("umber", x + dx, yy - 0.02, z + 1.27, 0.345, 0.345, 0.025, segs=6, axis="X", rot=(0.26, 0, 0))
    k.cyl("iron", x, yy - 0.02, z + 1.27, 0.04, 0.04, 2.20, segs=8, axis="X")
    for i, mat in enumerate((FLOUR, FLOUR, "#DFCFA8", "#B98F56")):
        dx = -0.72 + 0.48 * i
        k.cyl("oak", x + dx, yy - 0.42, z + 0.52, 0.06, 0.08, 0.16, segs=8)
        k.sack(x + dx, yy - 0.44, z, s=1.08, mat="linen")
        k.cyl(mat, x + dx, yy - 0.44, z + 0.465, 0.092, 0.092, 0.02, segs=10)
    k.worker(2.86, 0.62, z, face=60, pose="work", coat="slateblue", skirt=True, hat="bonnet", apron="cream")

    # 4. Sack scales: filled sack against iron weights.
    x, yy = 3.6, -1.0
    k.box("oak", x, yy, z + 0.05, 1.45, 0.62, 0.08, bevel=0.01)
    k.lathe("iron", x, yy, z + 0.08, [(0.12, 0), (0.05, 0.10), (0.04, 0.95), (0.06, 1.02)], segs=10)
    k.beam("brass", (x - 0.56, yy, z + 1.03), (x + 0.56, yy, z + 1.09), 0.05, 0.08)
    k.ball("brass", x, yy, z + 1.14, 0.06, detail=1)
    for s, h in ((-1, 0.16), (1, 0.28)):
        k.cyl("iron", x + s * 0.55, yy, z + h, 0.25, 0.25, 0.035, segs=16)
        for a in (0.6, 2.7, 4.8):
            k.beam("iron", (x + s * 0.55 + math.cos(a) * 0.22, yy + math.sin(a) * 0.22, z + h), (x + s * 0.55, yy, z + 1.05), 0.014)
    k.sack(x - 0.55, yy, z + 0.18, s=1.15, mat=FLOUR)
    for i in range(3):
        k.cyl("iron", x + 0.50 + 0.12 * (i % 2), yy + 0.06 * (i - 1), z + 0.36, 0.06, 0.07, 0.13, segs=10)
    k.worker(x + 1.08, yy + 0.18, z, face=185, pose="work", coat="umber", legs="charcoal", hat="bowler", apron="linen")
    _sacks(k, [(5.02, -1.62, z), (4.72, -1.72, z), (4.88, -1.62, z + 0.36)], mat=FLOUR)

    # 5. Jigging sieves over three bins: bran, middlings, flour.
    x, yy = 1.2, -1.0
    for i, (mat, h) in enumerate((("#B98F56", 0.10), ("#DCC596", 0.12), (FLOUR, 0.14))):
        bx = x - 0.50 + 0.50 * i
        k.box("oak", bx, yy, z + 0.17, 0.46, 0.60, 0.30, bevel=0.01)
        k.lathe(mat, bx, yy, z + 0.30, [(0.20, 0), (0.10, h), (0.01, h * 1.5)], segs=9)
    for dx in (-0.80, 0.80):
        for dy in (-0.32, 0.32):
            k.beam("timber", (x + dx, yy + dy, z), (x + dx, yy + dy, z + 0.76), 0.05)
    for dy in (-0.31, 0.31):
        k.beam("oak", (x - 0.84, yy + dy, z + 0.88), (x + 0.84, yy + dy, z + 0.70), 0.05, 0.13)
    for dx, h in ((-0.82, 0.87), (0.82, 0.70)):
        k.box("oak", x + dx, yy, z + h, 0.05, 0.62, 0.12)
    k.box("brass", x, yy, z + 0.76, 1.62, 0.58, 0.015, rot=(0, 0.108, 0))
    for i in range(7):
        k.box("umber", x - 0.70 + 0.233 * i, yy, z + 0.85 - 0.025 * i, 0.02, 0.58, 0.02)
    k.lathe("#E2CC9B", x - 0.52, yy, z + 0.83, [(0.17, 0), (0.08, 0.05), (0.01, 0.08)], segs=9)
    k.worker(x + 1.05, yy + 0.05, z, face=180, pose="work", coat="rose", skirt=True, hat="bonnet", apron="cream")
    k.worker(x - 0.35, yy + 0.68, z, face=270, pose="work", coat="moss", skirt=True, hat="bonnet", apron="linen")

    # 6. Winnowing fan: hand-cranked, chaff blowing out of the tail.
    x, yy = -1.2, -1.0
    k.box("#7B4B33", x + 0.22, yy, z + 0.62, 0.92, 0.50, 0.50, bevel=0.01)
    k.cyl("#7B4B33", x - 0.36, yy, z + 0.56, 0.38, 0.38, 0.50, segs=22, axis="Y")
    k.cyl("coal", x - 0.36, yy - 0.255, z + 0.56, 0.22, 0.22, 0.02, segs=18, axis="Y")
    for i in range(6):
        a = TAU * i / 6
        k.box("weld", x - 0.36 + math.cos(a) * 0.12, yy - 0.27, z + 0.56 + math.sin(a) * 0.12, 0.18, 0.02, 0.05, rot=(0, -a, 0))
    k.beam("iron", (x - 0.36, yy - 0.30, z + 0.56), (x - 0.20, yy - 0.30, z + 0.72), 0.04)
    k.cyl("timber", x - 0.20, yy - 0.35, z + 0.72, 0.025, 0.025, 0.12, segs=8, axis="Y")
    _hopper(k, x + 0.12, yy, z + 0.86, top=0.27, bot=0.10, h=0.24, fill=WHEAT)
    for dx in (-0.55, 0.62):
        for dy in (-0.2, 0.2):
            k.box("timber", x + dx, yy + dy, z + 0.18, 0.06, 0.06, 0.38)
    k.box("oak", x + 0.45, yy - 0.02, z + 0.25, 0.50, 0.40, 0.04, rot=(0, 0.45, 0))
    k.lathe(WHEAT, x + 0.52, yy - 0.42, z, [(0.26, 0), (0.12, 0.12), (0.01, 0.18)], segs=10)
    _fluff(k, "#E6D49C", x + 0.98, yy + 0.05, z, 0.42, 0.5, 0.12, n=9)
    k.worker(x - 0.94, yy - 0.12, z, face=5, pose="work", coat="indigo", legs="umber", hat="cap")

    # 7. Wheat in: the heap, the shovel, and the corn factor judging a handful.
    x, yy = -3.6, -0.95
    k.lathe(WHEAT, x, yy, z, [(0.70, 0), (0.50, 0.17), (0.24, 0.36), (0.03, 0.46)], segs=18)
    for i in range(5):
        k.ball(WHEAT, x + 0.55 * math.cos(i * 1.3), yy + 0.45 * math.sin(i * 1.3), z + 0.07, 0.12, sz=0.6, detail=1, smooth=False)
    k.worker(x - 0.98, yy + 0.10, z, face=0, pose="work", coat="linen", legs="umber", hat="cap")
    k.beam("timber", (x - 0.66, yy, z + 0.92), (x - 0.15, yy - 0.06, z + 0.42), 0.035)
    k.box("oak", x - 0.05, yy - 0.08, z + 0.36, 0.26, 0.22, 0.03, rot=(0, 0.75, 0))
    k.worker(x + 0.92, yy + 0.20, z, face=195, pose="work", coat="charcoal", legs="soot", hat="topper")
    k.ball(WHEAT, x + 0.55, yy + 0.10, z + 0.88, 0.06, sz=0.6, detail=1)
    _sacks(k, [(x + 0.40, yy + 0.62, z), (x + 0.12, yy + 0.70, z)])
    for x in (-3.0, 0.0, 3.0):
        _lantern(k, x, -0.55, z + 2.80, drop=0.42)


# ---------------------------------------------------------------------------------------------------------------------
# Middle floor: wool and rags
# ---------------------------------------------------------------------------------------------------------------------
def _bale(k, x, y, z, w=0.80, d=0.56, h=0.50, mark="", mat="cloth"):
    """Pressed bale with iron hoops and a stencilled mark."""
    k.box(mat, x, y, z + h / 2, w, d, h, bevel=0.045)
    for f in (-0.36, 0.36):
        k.box("iron", x + f * w, y, z + h / 2, 0.028, d * 1.02, h * 1.02)
    if mark:
        _letters(k, "charcoal", mark, x, y - d / 2 - 0.012, z + h / 2, 0.17)


def _wool_floor(k, z):
    # Back wall: brick above a limewashed dado, tall north-light windows.
    k.box(LIME, 0, 2.205, z + 0.38, 10.8, 0.03, 0.76)
    k.box("umber", 0, 2.17, z + 0.78, 10.8, 0.05, 0.05)
    for x, w in ((-2.42, 0.86), (2.55, 0.80), (4.72, 0.80), (-4.80, 0.76), (0.0, 0.80)):
        _window(k, x, z + 0.88, w, 1.08, cols=4, rows=5, rise=0.10)
    for x in (-3.6, -1.2, 1.25, 3.65):
        k.box("redbrick", x, 2.17, z + 1.3, 0.34, 0.07, 2.6)
    for x in (-4.85, -2.4, 2.4, 4.85):
        k.lathe("#5E7A86", x, 0.10, z, [(0.15, 0), (0.15, 0.08), (0.065, 0.18), (0.055, 2.55), (0.14, 2.78), (0.16, 3.05)], segs=12)
        k.box("#5E7A86", x, 0.10, z + 2.98, 0.52, 0.26, 0.12, bevel=0.01)
    # Upright shaft with the bevels that drive the devil and the press pump.
    y = SHAFT_Y
    k.cyl("timber", 0, y, z + 1.52, 0.11, 0.11, 3.05, segs=8)
    for h in (0.10, 0.80, 1.45):
        k.cyl("iron", 0, y, z + h, 0.125, 0.125, 0.06, segs=8)
    _wheel(k, _axis_m(0, y, z + 1.72, "Z"), 0.38, 0.10, 0.10, GEAR, spokes=6, spoke_w=0.06, teeth=20, cog_h=0.07, hub=0.13)
    _wheel(k, _axis_m(-0.28, y, z + 2.02, "X"), 0.23, 0.10, 0.08, "iron", spokes=5, teeth=14, cog="iron", cog_h=0.06, hub=0.07)
    k.lineshaft(-4.75, -0.28, y, z + 2.02, drops=[(-4.42, 1.25, z + 0.78)], hangers=4, pulley=0.21)

    # 0. The dusting devil: spiked drum in a boarded case, dust trunk to the roof.
    x, yy = -3.6, 1.20
    k.box("#7B4B33", x, yy, z + 0.36, 1.40, 0.86, 0.72, bevel=0.012)
    _ring(k, "#7B4B33", _axis_m(x, yy + 0.36, z + 0.72, "Y"), 0.0, 0.66, 0.10, segs=20, a0=0, a1=math.pi)
    _ring(k, "oak", _axis_m(x, yy + 0.05, z + 0.72, "Y"), 0.60, 0.67, 0.74, segs=14, a0=1.0, a1=math.pi)
    _ring(k, "iron", _axis_m(x, yy - 0.40, z + 0.72, "Y"), 0.58, 0.67, 0.05, segs=20, a0=0, a1=math.pi)
    k.cyl("umber", x, yy, z + 0.72, 0.36, 0.36, 0.66, segs=18, axis="Y")
    for i in range(12):
        a = TAU * i / 12
        for dy in (-0.25, 0.0, 0.25):
            k.beam("iron", (x + math.cos(a) * 0.34, yy + dy, z + 0.72 + math.sin(a) * 0.34), (x + math.cos(a) * 0.52, yy + dy, z + 0.72 + math.sin(a) * 0.52), 0.035)
    k.box("oak", x + 0.98, yy - 0.05, z + 0.62, 0.70, 0.64, 0.05, rot=(0, -0.12, 0))
    for i, mat in enumerate(("madder", "cream", "indigo", "rose", "tan")):
        k.ball(mat, x + 0.76 + 0.12 * i, yy - 0.16 + 0.09 * (i % 3), z + 0.72, 0.11, sz=0.6, detail=1, smooth=False)
    k.box("oak", x - 0.35, yy + 0.30, z + 1.75, 0.34, 0.34, 1.0)
    k.cyl("iron", x - 0.76, yy + 0.05, z + 0.78, 0.04, 0.04, 0.30, segs=8, axis="X")
    k.worker(x + 1.12, yy - 0.62, z, face=130, pose="work", coat="soot", legs="umber", hat="cap", apron="tan")

    # 1. Wool bins with chalked grades.
    x, yy = -1.45, 1.70
    grades = (("PRIME", "#F2EAD5"), ("CHOICE", "#E6D8B4"), ("SUPER", "#CDB88C"), ("ABB", "#A08A68"))
    for r in range(2):
        for c in range(2):
            bx, bz = x - 0.44 + 0.88 * c, z + 0.06 + 0.86 * (1 - r)
            name, wool = grades[r * 2 + c]
            k.box("coal", bx, yy + 0.34, bz + 0.42, 0.84, 0.04, 0.80)
            _fluff(k, wool, bx, yy - 0.04, bz + 0.20, 0.64, 0.50, 0.44, n=20)
            k.box("paper", bx, yy - 0.37, bz + 0.12, 0.80, 0.04, 0.24, bevel=0.006)
            _letters(k, "charcoal", name, bx, yy - 0.395, bz + 0.12, 0.19)
    for dx in (-0.88, 0.0, 0.88):
        k.box("oak", x + dx, yy, z + 0.90, 0.05, 0.74, 1.78)
    for h in (0.04, 0.90, 1.78):
        k.box("oak", x, yy, z + h, 1.84, 0.74, 0.05)
    k.worker(x + 1.22, 1.15, z, face=165, pose="reach", coat="linen", legs="tan", hat="cap")
    k.ball("#E6D8B4", x + 0.98, 1.20, z + 1.42, 0.16, sx=1.3, detail=1, smooth=False)

    # 2. Hero: the hydraulic baling press with a bale in its jaws.
    x, yy = 1.25, 1.25
    k.box(PRESS, x, yy, z + 0.12, 1.36, 0.92, 0.24, bevel=0.02)
    k.cyl("iron", x, yy, z + 0.34, 0.26, 0.26, 0.24, segs=18)
    k.cyl("brass", x, yy, z + 0.50, 0.17, 0.17, 0.12, segs=18)
    k.box(PRESS, x, yy, z + 0.60, 1.14, 0.78, 0.10, bevel=0.012)
    k.box("cloth", x, yy, z + 1.02, 0.94, 0.64, 0.74, bevel=0.05)
    for i in range(4):
        k.box("iron", x - 0.33 + 0.22 * i, yy, z + 1.02, 0.028, 0.66, 0.75)
    _letters(k, "madder", "SM 88", x, yy - 0.345, z + 1.02, 0.26)
    k.box(PRESS, x, yy, z + 1.46, 1.14, 0.78, 0.13, bevel=0.012)
    k.box(PRESS, x, yy, z + 1.83, 1.48, 0.90, 0.32, bevel=0.03)
    k.box("cream", x, yy - 0.46, z + 1.83, 1.10, 0.02, 0.22, bevel=0.006)
    _letters(k, "charcoal", "120 TONS", x, yy - 0.475, z + 1.83, 0.185)
    for dx in (-0.62, 0.62):
        for dy in (-0.36, 0.36):
            k.cyl("lead", x + dx, yy + dy, z + 1.10, 0.065, 0.065, 1.95, segs=12)
            for h in (0.28, 1.64, 2.03):
                k.cyl("iron", x + dx, yy + dy, z + h, 0.105, 0.105, 0.07, segs=6)
    for dx in (-0.38, 0.38):
        k.cyl("iron", x + dx, yy, z + 1.60, 0.09, 0.09, 0.18, segs=12)
    # Pump, gauge and pipe.
    px, py = 2.42, 1.00
    k.box("iron", px, py, z + 0.22, 0.42, 0.40, 0.42, bevel=0.015)
    k.cyl("brass", px - 0.06, py, z + 0.56, 0.08, 0.08, 0.30, segs=12)
    k.tube("copper", [(px - 0.14, py, z + 0.30), (px - 0.36, py - 0.05, z + 0.30), (px - 0.36, py - 0.05, z + 0.16), (1.90, py, z + 0.16)], 0.035)
    k.gauge(px + 0.10, py - 0.10, z + 0.62, r=0.12)
    k.beam("timber", (px - 0.06, py, z + 0.74), (px + 0.44, py - 0.20, z + 0.96), 0.045)
    k.worker(px + 0.70, py - 0.35, z, face=152, pose="push", coat="indigo", legs="charcoal", hat="cap")

    # 3. Finished bales marked for the ships, under a wall crane.
    for row, xs in enumerate(((3.35, 4.17, 4.98), (3.76, 4.58), (4.17,))):
        for i, bx in enumerate(xs):
            _bale(k, bx, 1.62, z + 0.50 * row, w=0.78, d=0.62, mark=("LEEDS", "SM", "HULL", "SM 87", "B&R", "SM")[row * 3 - (row == 2) + i])
    k.beam("iron", (5.30, 1.95, z + 0.9), (5.30, 1.95, z + 2.2), 0.08)
    k.worker(3.18, 0.86, z, face=60, pose="work", coat="umber", legs="charcoal", hat="cap", apron="tan")
    k.bucket(3.52, 0.95, z, fill="coal")

    # 4. Weighbridge: bale on the platform, clerk at the high desk.
    x, yy = 3.25, -1.0
    k.box("iron", x, yy, z + 0.07, 0.98, 0.70, 0.12, bevel=0.015)
    k.box("oak", x, yy, z + 0.14, 0.88, 0.60, 0.03)
    _bale(k, x - 0.02, yy, z + 0.16, w=0.74, d=0.50, h=0.46, mark="342 lb")
    k.box(PRESS, x + 0.58, yy + 0.12, z + 0.55, 0.12, 0.18, 1.0, bevel=0.012)
    k.beam("brass", (x + 0.18, yy + 0.12, z + 1.08), (x + 0.80, yy + 0.12, z + 1.08), 0.045, 0.09)
    k.cyl("iron", x + 0.26, yy + 0.12, z + 0.96, 0.05, 0.06, 0.12, segs=10)
    k.box("mahogany", 4.38, yy + 0.10, z + 0.40, 0.42, 0.44, 0.80, bevel=0.012)
    k.box("mahogany", 4.36, yy + 0.10, z + 0.86, 0.52, 0.54, 0.05, rot=(0, -0.28, 0))
    k.box("paper", 4.32, yy + 0.10, z + 0.90, 0.36, 0.40, 0.03, rot=(0, -0.28, 0))
    k.box("umber", 4.86, yy + 0.10, z + 0.40, 0.30, 0.30, 0.05)
    for dx in (-0.1, 0.1):
        for dy in (-0.1, 0.1):
            k.beam("umber", (4.86 + dx, yy + 0.10 + dy, z), (4.86 + dx * 0.7, yy + 0.10 + dy * 0.7, z + 0.40), 0.035)
    k.worker(4.86, yy + 0.10, z, face=180, pose="sit", coat="charcoal", legs="soot", hat="none")

    # 5. Rags sorted by colour into boarded pens.
    x, yy = 1.2, -1.05
    cols = ("madder", "indigo", "cream", "weld", "moss")
    for i, mat in enumerate(cols):
        px = x - 0.84 + 0.42 * i
        k.lathe(mat, px, yy - 0.02, z, [(0.19, 0), (0.19, 0.24), (0.12, 0.42), (0.02, 0.52)], segs=8)
        _fluff(k, mat, px, yy - 0.08, z + 0.20, 0.28, 0.52, 0.34, n=12)
        k.box("oak", px, yy - 0.42, z + 0.08, 0.40, 0.03, 0.16)
    for i in range(6):
        k.box("oak", x - 1.05 + 0.42 * i, yy, z + 0.14, 0.03, 0.84, 0.28)
    k.worker(x - 0.25, yy + 0.72, z, face=270, pose="work", coat="plum", skirt=True, hat="bonnet", apron="linen")
    k.ball("indigo", x - 0.25, yy + 0.32, z + 0.86, 0.10, sx=1.4, sz=0.6, detail=1, smooth=False)
    k.worker(x + 0.85, yy + 0.74, z, face=255, pose="work", coat="teal", skirt=True, hat="bonnet", apron="cream")

    # 6. The grading table: a whole fleece spread under north light.
    x, yy = -1.2, -0.95
    for dx in (-0.80, 0.80):
        for dy in (-0.32, 0.32):
            k.box("timber", x + dx, yy + dy, z + 0.31, 0.07, 0.07, 0.62)
    for i in range(8):
        k.box("oak", x - 0.84 + 0.24 * i, yy, z + 0.64, 0.10, 0.80, 0.04)
    k.box("timber", x, yy - 0.38, z + 0.62, 1.84, 0.05, 0.08)
    k.box("timber", x, yy + 0.38, z + 0.62, 1.84, 0.05, 0.08)
    _fluff(k, "#EFE4C8", x, yy, z + 0.66, 1.15, 0.46, 0.10, n=30)
    for dx, mat in ((-0.45, "#F2EAD5"), (0.45, "#C9B48A")):
        k.cyl("rope", x + dx, yy - 0.12, z + 0.15, 0.20, 0.25, 0.30, segs=12)
        _fluff(k, mat, x + dx, yy - 0.12, z + 0.26, 0.26, 0.26, 0.06, n=5)
    k.worker(x - 0.55, yy + 0.74, z, face=280, pose="work", coat="cream", legs="tan", hat="bowler", apron="linen")
    k.worker(x + 1.18, yy + 0.05, z, face=180, pose="work", coat="#B9C2B8", legs="umber", hat="cap", apron="linen")

    # 7. Rag cutters drawing cloth down fixed scythe blades.
    x, yy = -3.7, -0.98
    k.bench(x, yy, z, w=1.55, d=0.46, h=0.56)
    for dx, mat in ((-0.42, "madder"), (0.42, "slateblue")):
        k.beam("lead", (x + dx, yy, z + 0.60), (x + dx + 0.05, yy, z + 1.02), 0.07, 0.02)
        k.box("iron", x + dx, yy, z + 0.62, 0.14, 0.12, 0.05)
        k.sheet(mat, (x + dx - 0.20, yy + 0.18, z + 0.84), (x + dx + 0.20, yy + 0.18, z + 0.84), (x + dx + 0.16, yy - 0.18, z + 0.62), (x + dx - 0.16, yy - 0.18, z + 0.62), sag=0.03, nx=4, nz=3)
    for i, mat in enumerate(("cream", "rose", "indigo", "tan", "moss", "madder")):
        k.ball(mat, x - 0.62 + 0.25 * i, yy - 0.05, z + 0.24, 0.13, sz=0.7, detail=1, smooth=False)
    k.worker(x - 0.42, yy + 0.58, z, face=270, pose="work", coat="slateblue", skirt=True, hat="bonnet", apron="cream")
    k.worker(x + 0.42, yy + 0.58, z, face=270, pose="work", coat="madder", skirt=True, hat="bonnet", apron="linen")
    k.sack(-2.55, -1.55, z, s=1.35, mat="tan")
    _fluff(k, "rose", -2.55, -1.55, z + 0.48, 0.16, 0.16, 0.08, n=4)
    # Pendant gas lamps over the tables.
    for x in (-3.6, -1.2, 1.2, 3.6):
        k.cyl("iron", x, -0.35, z + 2.72, 0.012, 0.012, 0.66, segs=6)
        k.lathe(PRESS, x, -0.35, z + 2.30, [(0.24, 0), (0.12, 0.10), (0.03, 0.16)], segs=14)
        k.ball("glow", x, -0.35, z + 2.29, 0.06, detail=1)


# ---------------------------------------------------------------------------------------------------------------------
# Bottom floor: wheel pit and wharf store
# ---------------------------------------------------------------------------------------------------------------------
def _barge(k, x, z):
    """Spritsail barge nosing in through the gate: bluff bows, painted rail, furled sail."""
    secs = [(2.60, 0.62, 0.56), (1.80, 0.62, 0.56), (1.25, 0.52, 0.62), (0.95, 0.34, 0.70), (0.78, 0.05, 0.78)]
    bm, rail = k.bm("coal"), k.bm("vermilion")
    for target, lo, hi, grow in ((bm, -0.02, 0.0, 0.0), (rail, None, 0.0, 0.025)):
        rows = []
        for y, hw, top in secs:
            b = z + (0.0 if lo is not None else top - 0.09)
            t = z + top + (0.0 if lo is not None else 0.02)
            in_ = 0.78 if lo is not None else 1.0
            rows.append([target.verts.new((x + s * (hw * f + grow), y - grow, h)) for s, f, h in ((-1, in_, b), (-1, 1.0, t), (1, 1.0, t), (1, in_, b))])
        for p, q in zip(rows, rows[1:]):
            for j in range(4):
                target.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))
        target.faces.new(rows[0])
        target.faces.new(list(reversed(rows[-1])))
    k.beam("timber", (x, 0.74, z), (x, 0.70, z + 0.96), 0.09)
    k.box("oak", x, 1.75, z + 0.58, 0.96, 0.95, 0.03)
    k.cyl("timber", x, 2.05, z + 1.35, 0.07, 0.06, 1.6, segs=10)
    for i in range(4):
        k.cyl("#8E4630", x + 0.10, 1.98, z + 0.95 + 0.27 * i, 0.12, 0.10, 0.27, segs=9)
        k.cyl("rope", x + 0.10, 1.98, z + 0.84 + 0.27 * i, 0.125, 0.125, 0.03, segs=9)
    for s in (-1, 1):
        rot = Matrix.Rotation(s * 0.92, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
        _letters(k, "cream", "ALMA", x + s * 0.30, 0.86, z + 0.38, 0.15, rot=rot)


def _pit_floor(k, z):
    # Vault piers and brick arches on the back wall, dark recesses between.
    for x in (-4.95, -2.52, 2.62, 4.95):
        k.box("#A88F68", x, 2.10, z + 1.05, 0.40, 0.30, 2.1, bevel=0.015)
        k.box("limestone", x, 2.08, z + 1.30, 0.50, 0.36, 0.12, bevel=0.012)
        k.box("limestone", x, 2.08, z + 0.10, 0.50, 0.36, 0.20, bevel=0.012)
    for x, w in ((-3.73, 1.98), (3.78, 1.90), (-1.75, 1.10)):
        _ring(k, "redbrick", _axis_m(x, 2.08, z + 1.36, "Y"), w / 2, w / 2 + 0.17, 0.26, segs=22, a0=0, a1=math.pi)
        _spandrel(k, "#A08A66", x, w / 2 + 0.10, z + 1.36, x - w / 2 - 0.25, x + w / 2 + 0.25, z + 2.75, 2.08, 2.24)
    k.box("#5F574A", -3.73, 2.20, z + 1.0, 1.95, 0.05, 2.0)
    rng = random.Random(11)
    for _ in range(34):
        x = rng.uniform(-5.2, 5.2)
        if not 0.7 < x < 2.5:
            k.box(rng.choice((STOCK_DK, "#7D6E57", "#A2906F")), x, 2.225, z + rng.uniform(0.2, 2.1), 0.30, 0.05, 0.11)
    # Iron stanchions carry the wool floor.
    for x in (-2.42, 2.42):
        k.lathe("iron", x, 0.05, z, [(0.16, 0), (0.14, 0.10), (0.075, 0.16), (0.07, 2.6), (0.18, 2.85), (0.20, 3.05)], segs=12)

    # Hero: the great pit wheel standing in its slot, the wallower on top and the upright shaft.
    y, cy = SHAFT_Y, 1.78
    k.box("coal", 0, 1.75, z + 0.006, 2.10, 0.50, 0.012)
    k.box("limestone", 0, 1.44, z + 0.07, 2.36, 0.14, 0.14, bevel=0.012)
    for s in (-1, 1):
        k.box("limestone", s * 1.13, 1.72, z + 0.07, 0.14, 0.62, 0.14, bevel=0.012)
    _wheel(k, _axis_m(0, cy, z + 0.76, "Y"), 0.98, 0.17, 0.17, GEAR, spokes=8, spoke_w=0.13, teeth=44, cog="weld", cog_h=0.11, hub=0.22, phase=0.2)
    k.cyl("iron", 0, 1.75, z + 0.76, 0.10, 0.10, 0.90, segs=14, axis="Y")
    k.box("limestone", 0, 1.38, z + 0.32, 0.46, 0.22, 0.52, bevel=0.015)
    k.cyl("brass", 0, 1.38, z + 0.72, 0.17, 0.17, 0.24, segs=14, axis="Y")
    _wheel(k, _axis_m(0, y, z + 1.93, "Z"), 0.42, 0.15, 0.12, "iron", spokes=6, spoke_w=0.09, teeth=20, cog="iron", cog_h=0.08, hub=0.15)
    k.cyl("timber", 0, y, z + 2.40, 0.11, 0.11, 1.30, segs=8)
    k.box("timber", 0, y, z + 1.72, 0.90, 0.16, 0.13, bevel=0.01)
    for s in (-1, 1):
        k.box("timber", s * 1.06, y + 0.10, z + 0.98, 0.13, 0.13, 1.95, bevel=0.01)
        k.beam("timber", (s * 1.06, y + 0.08, z + 1.30), (s * 0.50, y + 0.02, z + 1.70), 0.10)
    k.worker(0.55, 0.92, z, face=130, pose="work", coat="umber", legs="charcoal", hat="cap", apron="tan")
    k.bucket(0.20, 0.98, z, fill="weld")

    # 0. Cask gantry and the cooper.
    x = -3.75
    for yy in (1.30, 1.75):
        k.box("timber", x, yy, z + 0.06, 2.05, 0.12, 0.12)
    marks = ("OIL", "ALE", "OIL", "PORT", "ALE", "OIL")
    i = 0
    for row, xs in enumerate(((-0.62, 0.0, 0.62), (-0.31, 0.31), (0.0,))):
        for dx in xs:
            _cask(k, x + dx, 1.52, z + 0.12 + 0.50 * row, r=0.295, l=0.66, mat=("timber", "#8A6238", "oak")[(i * 2) % 3], mark=marks[i])
            i += 1
    k.worker(x + 1.10, 0.92, z, face=150, pose="work", coat="cream", legs="umber", hat="cap", apron="umber", holds="hammer")

    # 1. Penstock: iron gate, rack and hand wheel holding back the race.
    x = -1.75
    k.box("coal", x, 2.17, z + 0.72, 1.06, 0.06, 1.44)
    k.box("water", x, 2.13, z + 0.40, 1.00, 0.05, 0.80)
    for dx in (-0.42, 0.42):
        k.box("iron", x + dx, 1.98, z + 0.85, 0.11, 0.16, 1.70, bevel=0.01)
    k.box("#6E5B49", x, 1.98, z + 0.86, 0.76, 0.08, 0.78, bevel=0.01)
    for h in (0.62, 0.86, 1.10):
        k.box("iron", x, 1.93, z + h, 0.76, 0.04, 0.06)
    k.box("iron", x, 1.96, z + 1.72, 1.02, 0.18, 0.12, bevel=0.01)
    k.box("brass", x, 1.88, z + 1.50, 0.08, 0.06, 0.75)
    k.valve(x + 0.24, 1.80, z + 1.36, r=0.24, mat="vermilion")
    for i in range(9):
        k.beam("steam", (x - 0.32 + 0.08 * i, 1.92, z + 0.46), (x - 0.36 + 0.09 * i, 1.55 - 0.05 * (i % 3), z + 0.06), 0.05, 0.03)
    k.box("water", x, 1.55, z + 0.02, 0.98, 0.66, 0.04)
    k.worker(x + 0.10, 1.02, z, face=80, pose="work", coat="teal", legs="soot", hat="cap")

    # 2. The water gate and the barge.
    x = 1.72
    _poly(k, DAY, _seg_arch(x, z, 1.66, 2.10, 0.70, n=12), 2.20, 2.24)
    k.box("water", x, 2.19, z + 0.22, 1.66, 0.02, 0.44)
    for bx, w, h in ((1.05, 0.22, 0.30), (1.27, 0.20, 0.42), (2.25, 0.24, 0.36), (2.47, 0.16, 0.26)):
        k.box("#B7AD97", bx, 2.185, z + 0.44 + h / 2, w, 0.02, h)
    k.cyl("#B7AD97", 2.12, 2.185, z + 0.80, 0.05, 0.03, 0.72, segs=6)
    _ring(k, "limestone", _axis_m(x, 2.10, z + 1.22, "Y"), 0.85, 1.05, 0.30, segs=20, a0=0, a1=math.pi)
    _spandrel(k, "#A08A66", x, 0.98, z + 1.22, x - 1.10, x + 1.10, z + 2.75, 2.02, 2.24)
    for s in (-1, 1):
        k.box("#A08A66", x + s * 0.98, 2.16, z + 0.62, 0.30, 0.16, 1.24)
        for i in range(4):
            k.box("limestone", x + s * 0.95, 2.10, z + 0.16 + 0.30 * i, 0.24 if i % 2 else 0.30, 0.30, 0.29, bevel=0.012)
    k.box("water", x, 1.35, z + 0.012, 1.60, 1.64, 0.02)
    k.box("limestone", x, 0.47, z + 0.04, 1.90, 0.16, 0.10, bevel=0.012)
    for s in (-1, 1):
        k.box("limestone", x + s * 0.87, 1.30, z + 0.04, 0.16, 1.70, 0.10, bevel=0.012)
    _barge(k, x, z + 0.02)
    _sacks(k, [(x - 0.24, 1.45, z + 0.60), (x + 0.30, 1.52, z + 0.60)], s=0.85)
    k.worker(x - 0.30, 1.82, z + 0.58, face=290, pose="reach", coat="indigo", legs="umber", hat="cap", s=0.92)

    # 3. Treadwheel crane, one man walking it round.
    x, cyy, r, w = 3.95, 1.25, 0.94, 0.62
    for yy, arms in ((cyy - w / 2, True), (cyy + w / 2, True)):
        m = _axis_m(x, yy, z + 1.02, "Y")
        _ring(k, "oak", m, r - 0.11, r, 0.06, segs=32)
        for t in (-0.26, 0.26):
            _lbox(k, "timber", m, t, 0, 0, 0.07, 1.74, 0.05)
            if yy > cyy:
                _lbox(k, "timber", m, 0, t, 0, 1.74, 0.07, 0.05)
    for i in range(26):
        a = TAU * i / 26
        k.box("#8C6B45", x + math.cos(a) * (r - 0.04), cyy, z + 1.02 + math.sin(a) * (r - 0.04), 0.035, w, 0.20, rot=(0, -a, 0))
    k.worker(x - 0.06, cyy, z + 0.17, face=0, pose="stride", coat="madder", legs="umber", hat="cap", s=0.98)
    k.cyl("timber", x, cyy - 0.06, z + 1.02, 0.09, 0.09, 1.10, segs=12, axis="Y")
    for s in (-1, 1):
        k.beam("timber", (x + s * 0.62, cyy - 0.48, z), (x, cyy - 0.48, z + 1.10), 0.11)
    k.beam("timber", (2.86, cyy + 0.10, z), (2.86, cyy + 0.10, z + 2.62), 0.14)
    k.beam("timber", (2.86, cyy + 0.10, z + 1.60), (2.02, cyy - 0.25, z + 2.22), 0.11)
    k.wheel("iron", 2.04, cyy - 0.26, z + 2.14, 0.10, t=0.05, spokes=5)
    k.tube("rope", [(x, cyy - 0.50, z + 1.12), (2.86, cyy - 0.02, z + 2.28), (2.10, cyy - 0.25, z + 2.25)], 0.02, segs=6)
    k.tube("rope", [(1.96, cyy - 0.26, z + 2.14), (1.96, cyy - 0.26, z + 1.40)], 0.02, segs=6)
    k.crate(1.96, cyy - 0.26, z + 0.98, w=0.42, d=0.36, h=0.32)
    for s in (-1, 1):
        k.beam("rope", (1.96 + s * 0.2, cyy - 0.26, z + 1.30), (1.96, cyy - 0.26, z + 1.44), 0.018)

    # 4. Sacks landed: the stack, a porter under his load, a sack truck.
    x, yy = 3.6, -0.95
    for row, xs in enumerate(((-0.42, 0.10, 0.62), (-0.16, 0.36), (0.10,))):
        for dx in xs:
            _lying_sack(k, x + dx, yy + 0.02 * row, z + 0.23 * row, mat="linen" if row != 1 else "tan")
    k.worker(x + 1.32, yy + 0.05, z, face=180, pose="carry", coat="slateblue", legs="umber", hat="none")
    for dy in (-0.14, 0.14):
        k.beam("timber", (x - 0.98, yy - 0.25 + dy, z + 0.12), (x - 1.18, yy - 0.25 + dy, z + 1.02), 0.045)
        k.wheel("iron", x - 0.98, yy - 0.25 + dy * 1.3, z + 0.12, 0.12, t=0.04, spokes=6)
    for i in range(4):
        k.beam("timber", (x - 1.0 - 0.045 * i, yy - 0.39, z + 0.24 + 0.20 * i), (x - 1.0 - 0.045 * i, yy - 0.11, z + 0.24 + 0.20 * i), 0.035)

    # 5. Tally: crates and chests checked off as they land.
    x, yy = 1.2, -0.98
    k.crate(x + 0.10, yy, z, w=0.60, d=0.50, h=0.46)
    k.crate(x + 0.66, yy + 0.05, z, w=0.42, d=0.42, h=0.40, mat="tan")
    k.crate(x + 0.24, yy, z + 0.48, w=0.44, d=0.38, h=0.34, mat="#A9774A", rot=8)
    _letters(k, "charcoal", "TEA", x + 0.10, yy - 0.29, z + 0.22, 0.20)
    _letters(k, "madder", "7", x + 0.66, yy - 0.18, z + 0.20, 0.20)
    k.barrel(x - 0.36, yy + 0.05, z, s=0.95)
    k.worker(x - 0.80, yy + 0.18, z, face=355, pose="work", coat="charcoal", legs="soot", hat="topper", holds="paper")
    k.cyl("glow", x + 0.24, yy, z + 0.93, 0.05, 0.05, 0.12, segs=8)
    k.cyl("iron", x + 0.24, yy, z + 1.01, 0.065, 0.02, 0.06, segs=8)

    # 6. The millwright recogging a spare wheel.
    x, yy = -1.2, -0.98
    m = Matrix.Translation((x + 0.18, yy, z + 0.60)) @ Matrix.Rotation(0.62, 4, "X")
    _wheel(k, m, 0.52, 0.10, 0.12, "iron", spokes=6, spoke_w=0.08, teeth=0, hub=0.12)
    for i in range(22):
        if i % 11 > 3:
            a = TAU * (i + 0.5) / 22
            _lbox(k, "weld", m, math.cos(a) * 0.555, math.sin(a) * 0.555, 0, 0.09, 0.075, 0.085, a)
    for dx in (-0.22, 0.58):
        k.beam("timber", (x + dx - 0.12, yy - 0.28, z), (x + dx, yy, z + 0.52), 0.06)
        k.beam("timber", (x + dx + 0.12, yy + 0.34, z), (x + dx, yy, z + 0.52), 0.06)
    k.cyl("rope", x + 0.90, yy - 0.42, z + 0.10, 0.15, 0.19, 0.20, segs=12)
    for i in range(6):
        k.box("weld", x + 0.90 + 0.09 * math.cos(i), yy - 0.42 + 0.09 * math.sin(i), z + 0.22, 0.07, 0.07, 0.10, rot=(0.3 * i, 0.4, i))
    k.worker(x - 0.72, yy + 0.05, z, face=5, pose="work", coat="linen", legs="umber", hat="cap", apron="umber", holds="hammer")

    # 7. Goods for the lift: loaded barrow, tallow tubs.
    x, yy = -3.55, -0.92
    k.handcart(x - 0.10, yy, z, face=180, load="bales")
    k.cyl("oak", -2.55, -1.62, z + 0.15, 0.17, 0.19, 0.30, segs=12)
    k.cyl("cream", -2.55, -1.62, z + 0.305, 0.16, 0.16, 0.02, segs=12)
    k.barrel(-4.72, 0.15, z, lying=True)
    # Lanterns and a wharfinger's board.
    for x in (-3.6, -1.2, 1.2, 3.6):
        _lantern(k, x, -0.45, z + 3.05, drop=0.62)


def build_district_cutaway(coll) -> None:
    """Build the whole chapter 1 cutaway inside `coll`."""
    k = _MillKit(coll, "CH01_Mills", seed=1801)
    _shell(k)
    _roof(k)
    _wharf(k)
    _milling(k, coords.Z0)
    _wool_floor(k, coords.Z1)
    _pit_floor(k, coords.Z2)
    k.finish()
