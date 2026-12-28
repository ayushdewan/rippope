"""Ch12 district cutaway: The Thames Citadel, the grandmaster hall, after St Paul's Cathedral.

Portland stone, carved and gilded, cut open like the great sections engraved of Wren's church:
  - Roofline: pedimented portico, two west towers with clocks, and the lead dome with lantern, ball and cross.
    The front right quarter of drum and dome is cut away to show the Whispering Gallery and the three shells.
  - Z =  0.0  Under the dome: mosaicists, the great organ, pulpit, eagle lectern, choir stalls, marble layers.
  - Z = -3.4  The exhibition of every craft in an iron and glass hall: one masterpiece machine per trade.
  - Z = -6.8  The crypt: masons, Nelson's and Wellington's tombs, treasury, effigy, brass rubbing.
  - Right: Ludgate Hill with an omnibus, a cab and the crowd.
"""

from __future__ import annotations

import math
import pathlib
import sys

_BLENDER_DIR = str(pathlib.Path(__file__).resolve().parent.parent)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import coords
from district_cutaways import _arch_kit as ak
from district_cutaways.ch11_iron_foundry import PlateKit

COLL_NAME = "LDN_Cutaway_Ch12"

FRONT, BACK = -2.10, 2.20
SHAFT_X = -5.18  # floors stop here in front of the lift shaft
STONE, TRIM, CUT = "#E6DCC6", "limestone", "#C99583"  # CUT: the pink wash draughtsmen gave to masonry in section
DAY = (1.0, 0.95, 0.86)


# ---- classical parts ---------------------------------------------------------------------------------------------
def _column(k, x, y, z, h, r, mat=TRIM, segs=14) -> None:
    """Corinthian column: attic base, tapered shaft, leafy bell and abacus."""
    k.box(mat, x, y, z + r * 0.25, r * 2.9, r * 2.9, r * 0.5)
    k.lathe(mat, x, y, z + r * 0.5, [(r * 1.35, 0), (r * 1.35, r * 0.3), (r * 1.05, r * 0.6), (r, r * 1.0), (r * 0.84, h - r * 3.6), (r * 1.0, h - r * 3.4), (r * 0.90, h - r * 3.2), (r * 1.10, h - r * 2.2), (r * 1.45, h - r * 1.1)], segs=segs)
    k.box(mat, x, y, z + h - r * 0.3, r * 3.0, r * 3.0, r * 0.6)


def _statue(k, x, y, z, h, mat=TRIM, arm=1) -> None:
    """Robed stone figure with one arm raised (`arm` picks the side, 0 for none)."""
    k.lathe(mat, x, y, z, [(h * 0.17, 0), (h * 0.13, h * 0.30), (h * 0.11, h * 0.52), (h * 0.15, h * 0.72), (h * 0.05, h * 0.82)], segs=9)
    k.ball(mat, x, y, z + h * 0.90, h * 0.085, detail=1, smooth=False)
    if arm:
        k.beam(mat, (x + arm * h * 0.10, y, z + h * 0.72), (x + arm * h * 0.30, y, z + h * 0.92), h * 0.07)


def _urn(k, x, y, z, s=1.0) -> None:
    k.box(TRIM, x, y, z + 0.06 * s, 0.24 * s, 0.24 * s, 0.12 * s)
    k.lathe(TRIM, x, y, z + 0.12 * s, [(0.05 * s, 0), (0.12 * s, 0.10 * s), (0.13 * s, 0.18 * s), (0.06 * s, 0.24 * s), (0.02 * s, 0.33 * s)], segs=10)


def _balusters(k, x0, x1, y, z, h=0.24) -> None:
    n = max(2, round((x1 - x0) / 0.19))
    for i in range(n + 1):
        k.cyl(TRIM, x0 + (x1 - x0) * i / n, y, z + h * 0.5, 0.045, 0.035, h, segs=8)
    k.box(TRIM, (x0 + x1) / 2, y, z + h + 0.03, x1 - x0 + 0.12, 0.14, 0.07)


def _entablature(k, z, words="") -> None:
    """Cut edge of a floor: projecting cornice, dentils and a frieze that may carry an inscription."""
    mid, wide = (SHAFT_X + 5.8) / 2, 5.8 - SHAFT_X
    k.box(TRIM, mid, FRONT - 0.06, z - 0.035, wide + 0.10, 0.24, 0.07, bevel=0.01)
    k.box(STONE, mid, FRONT + 0.02, z - 0.21, wide, 0.12, 0.28)
    k.box(TRIM, mid, FRONT - 0.03, z - 0.355, wide, 0.14, 0.05)
    if words:
        k.text(words, mid, FRONT - 0.05, z - 0.205, size=0.25, mat="umber", depth=0.010)
    else:
        n = 26
        for i in range(n):
            k.box(TRIM, SHAFT_X + 0.2 + (wide - 0.4) * i / (n - 1), FRONT - 0.07, z - 0.13, 0.16, 0.10, 0.12)


# ---- the building ------------------------------------------------------------------------------------------------
def _shell(k) -> None:
    walls = {0: STONE, 1: "#C9D3D2", 2: "#8E8980"}
    floors = {0: "#EFE6D2", 1: "#B08D60", 2: "#A39C8E"}
    for i, z in enumerate(coords.FLOOR_ZS):
        top = 2.66 if i == 0 else z + 3.34
        mid, h = (z + top) / 2 - 0.02, top - z + 0.06
        k.box(walls[i], 0.0, BACK + 0.13, mid, 11.6, 0.26, h)
        k.box(walls[i] if i != 1 else STONE, -5.60, 0.80, mid, 0.40, 2.86, h)
        k.box(STONE if i < 2 else "crypt", 5.60, 0.10, mid, 0.40, 4.36, h)
        st = coords.SLAB_THICKNESS
        k.box(floors[i], (SHAFT_X + 5.6) / 2, 0.12, z - st / 2, 5.6 - SHAFT_X, 4.4, st)
        k.box(floors[i], -5.40, 0.85, z - st / 2, 0.50, 2.9, st)
        # Channelled rustication on the cut end of the right wall
        n = 7
        for j in range(n):
            q = (top - z) / n
            k.box(TRIM if i < 2 else "#A39C8E", 5.60, FRONT - 0.03, z + q * (j + 0.5), 0.50, 0.20, q * 0.84, bevel=0.025)
    _entablature(k, coords.Z0, "SI MONUMENTUM REQUIRIS CIRCUMSPICE")
    _entablature(k, coords.Z1)
    # The crypt floor rests on rough blocks
    for j in range(11):
        w = 10.9 / 11
        k.box("#A39C8E" if j % 2 else "#8E8980", SHAFT_X + w * (j + 0.5), FRONT, coords.Z2 - 0.17, w * 0.96, 0.16, 0.32, bevel=0.03)
    k.box(STONE, 5.94, 0.10, -3.60, 0.26, 4.5, 7.1)
    k.box("crypt", -0.1, 0.08, -7.24, 12.2, 4.7, 0.16, bevel=0.02)


def _dome(k, x, y, z) -> None:
    """Drum and triple dome of St Paul's with the front right quarter removed."""
    a0, a1 = 0.0, 272.0
    inside = lambda a: a0 - 1 <= a % 360 <= a1 + 1
    pol = lambda r, a: (x + math.cos(math.radians(a)) * r, y + math.sin(math.radians(a)) * r)
    k.cyl(TRIM, x, y, z + 0.03, 1.68, 1.64, 0.06, segs=48)
    k.cyl("#B9AB90", x, y, z + 0.065, 1.08, 1.08, 0.012, segs=40)
    # Drum wall, colonnade, its entablature and the Stone Gallery
    wall = [(1.08, 0.06), (1.21, 0.06), (1.21, 0.58), (1.08, 0.58)]
    k.sweep(STONE, x, y, z, wall, a0, a1, segs=36)
    for i in range(28):
        a = i * 12.857 + 6.4
        if inside(a):
            cx, cy = pol(1.45, a)
            k.lathe(TRIM, cx, cy, z + 0.06, [(0.072, 0), (0.050, 0.05), (0.044, 0.43), (0.076, 0.52)], segs=9)
            if i % 4 == 0:  # every fourth bay is a solid niche, as Wren built it
                bx, by = pol(1.38, a + 6.4)
                k.box(STONE, bx, by, z + 0.32, 0.20, 0.24, 0.52, rot=(0, 0, math.radians(a + 6.4)))
            else:
                bx, by = pol(1.215, a + 6.4)
                k.box("slate", bx, by, z + 0.32, 0.03, 0.15, 0.36, rot=(0, 0, math.radians(a + 6.4)))
    gallery = [(1.06, 0.58), (1.55, 0.58), (1.61, 0.65), (1.61, 0.70), (1.06, 0.70)]
    k.sweep(TRIM, x, y, z, gallery, a0, a1, segs=40)
    k.sweep(TRIM, x, y, z, [(1.50, 0.77), (1.56, 0.77), (1.56, 0.81), (1.50, 0.81)], a0, a1, segs=40)
    for i in range(48):
        if inside(i * 7.5):
            k.cyl(TRIM, *pol(1.53, i * 7.5), z + 0.735, 0.022, 0.022, 0.08, segs=6)
    attic = [(1.05, 0.70), (1.20, 0.70), (1.20, 0.85), (1.24, 0.87), (1.24, 0.90), (1.05, 0.90)]
    k.sweep(STONE, x, y, z, attic, a0, a1, segs=40)
    for i in range(24):
        if inside(i * 15):
            k.box("slate", *pol(1.20, i * 15), z + 0.785, 0.03, 0.12, 0.09, rot=(0, 0, math.radians(i * 15)))
    # Three shells: lead over timber, the brick cone, the painted inner dome
    arc = lambda r, h, z0, n, end=80: [(r * math.cos(math.radians(end * i / n)) ** 0.88, z0 + h * math.sin(math.radians(end * i / n)) ** 0.96) for i in range(n + 1)]
    shell = arc(1.17, 0.92, 0.90, 12)
    outer = shell + [(r - 0.07, h - 0.03) for r, h in reversed(shell)]
    k.sweep("lead", x, y, z, outer, a0, a1, segs=48)
    for i in range(24):
        a = i * 15
        if inside(a):
            pts = [(*pol(r + 0.008, a), z + h) for r, h in shell[:-1]]
            k.tube("#5C6C7A", pts, 0.017, segs=5, joints=False)
    cone = [(0.96, 0.68), (1.07, 0.68), (0.34, 1.74), (0.26, 1.74)]
    k.sweep("terracotta", x, y, z, cone, a0, a1, segs=30)
    inner_line = arc(0.93, 0.60, 0.72, 8, end=68)
    inner = inner_line + [(r - 0.05, h - 0.04) for r, h in reversed(inner_line)]
    k.sweep("#D9B878", x, y, z, inner, a0, a1, segs=36)
    for a in range(8, 180, 26):
        k.tube("#5E7794", [(*pol(r - 0.06, a), z + h - 0.05) for r, h in inner_line[:-1]], 0.022, segs=5, joints=False)
    # Pink wash on the cut faces, square to the viewer
    for loop in (wall, gallery, attic, cone, [(1.66, 0.0), (1.08, 0.0), (1.08, 0.06), (1.66, 0.06)]):
        k.prism(CUT, [(x + r, z + h) for r, h in loop], y - 0.012, y - 0.002)
    # Whispering Gallery with its rail, listeners and the windows behind
    k.sweep(TRIM, x, y, z, [(0.80, 0.11), (1.08, 0.06), (1.08, 0.16), (0.80, 0.16)], a0, 180, segs=26)
    k.sweep("brass", x, y, z, [(0.81, 0.27), (0.84, 0.27), (0.84, 0.30), (0.81, 0.30)], a0, 180, segs=26)
    for i in range(13):
        k.cyl("iron", *pol(0.825, i * 15), z + 0.22, 0.012, 0.012, 0.12, segs=5)
    for a in range(12, 100, 22):
        k.box("glow", *pol(1.07, a), z + 0.40, 0.03, 0.18, 0.26, rot=(0, 0, math.radians(a)))
        k.box("brass", *pol(1.06, a + 11), z + 0.37, 0.04, 0.07, 0.40, rot=(0, 0, math.radians(a + 11)))
    for a, coat, hat, skirt in ((22, "plum", "bonnet", True), (30, "indigo", "topper", False), (72, "madder", "bowler", False), (90, "moss", "bonnet", True)):
        k.worker(*pol(0.94, a), z + 0.16, face=a + 180, pose="work", coat=coat, hat=hat, skirt=skirt, s=0.24)
    k.light(x + 0.50, y - 0.5, z + 0.60, 9, color=(1.0, 0.86, 0.62), r=0.3)
    # Golden Gallery, stone lantern, ball and cross
    zl = z + 1.70
    k.cyl("brass", x, y, zl + 0.08, 0.32, 0.32, 0.05, segs=24)
    k.cyl(STONE, x, y, zl + 0.19, 0.12, 0.12, 0.20, segs=12)
    for i in range(8):
        a = i * 45 + 22.5
        k.cyl(TRIM, *pol(0.18, a), zl + 0.19, 0.032, 0.028, 0.18, segs=7)
    k.cyl(TRIM, x, y, zl + 0.295, 0.23, 0.22, 0.04, segs=16)
    k.lathe("lead", x, y, zl + 0.31, [(0.16, 0), (0.10, 0.07), (0.03, 0.10)], segs=14)
    k.ball("brass", x, y, zl + 0.44, 0.052)
    k.beam("brass", (x, y, zl + 0.47), (x, y, zl + 0.64), 0.030)
    k.beam("brass", (x - 0.07, y, zl + 0.57), (x + 0.07, y, zl + 0.57), 0.030)


def _west_tower(k, x, y, z, hour) -> None:
    """One of the pair of west towers: clock stage, open columned belfry, ogee cap and gilded pineapple."""
    k.box(STONE, x, y, z + 0.30, 1.12, 1.12, 0.60, bevel=0.02)
    for sx in (-1, 1):
        for d in (0.0, 0.13):
            k.box(TRIM, x + sx * (0.52 - d), y - 0.58, z + 0.30, 0.09, 0.08, 0.58)
    k.box(TRIM, x, y, z + 0.63, 1.30, 1.30, 0.08, bevel=0.015)
    k.cyl("brass", x, y - 0.57, z + 0.31, 0.27, 0.27, 0.06, segs=28, axis="Y")
    k.cyl("paper", x, y - 0.61, z + 0.31, 0.225, 0.225, 0.02, segs=28, axis="Y")
    for a, l, w in ((90 - hour * 30, 0.12, 0.035), (90, 0.18, 0.026)):
        k.beam("coal", (x, y - 0.63, z + 0.31), (x + math.cos(math.radians(a)) * l, y - 0.63, z + 0.31 + math.sin(math.radians(a)) * l), w)
    zb = z + 0.67
    k.cyl(STONE, x, y, zb + 0.24, 0.27, 0.27, 0.48, segs=16)
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        k.lathe(TRIM, x + math.cos(a) * 0.43, y + math.sin(a) * 0.43, zb, [(0.07, 0), (0.05, 0.04), (0.042, 0.38), (0.07, 0.46)], segs=8)
    for i in range(4):
        a = math.radians(i * 90 + 45)
        _urn(k, x + math.cos(a) * 0.68, y + math.sin(a) * 0.68, z + 0.66, 0.65)
    k.cyl(TRIM, x, y, zb + 0.50, 0.53, 0.55, 0.08, segs=20)
    k.lathe("lead", x, y, zb + 0.54, [(0.40, 0), (0.37, 0.09), (0.22, 0.18), (0.14, 0.30), (0.05, 0.38)], segs=16)
    k.lathe("brass", x, y, zb + 0.91, [(0.05, 0), (0.09, 0.05), (0.07, 0.13), (0.01, 0.20)], segs=9)


def _roofline(k) -> None:
    ze = 2.66  # soffit of the crowning entablature
    mid, wide = (SHAFT_X + 5.8) / 2, 5.8 - SHAFT_X
    k.box(STONE, mid, FRONT + 0.03, ze + 0.07, wide, 0.24, 0.14)
    n = 34
    for i in range(n):
        k.box(TRIM, SHAFT_X + 0.12 + (wide - 0.24) * i / (n - 1), FRONT - 0.12, ze + 0.11, 0.10, 0.10, 0.07)
    k.box(TRIM, mid, FRONT - 0.05, ze + 0.18, wide + 0.14, 0.40, 0.07, bevel=0.012)
    k.box("lead", 0.05, 0.25, ze + 0.17, 11.7, 4.5, 0.10)
    zr = ze + 0.215
    # Paired giant columns of the portico, standing in front of the cut
    for x in (-4.95, -4.67, -2.54, -2.26, 2.26, 2.54, 4.82, 5.10):
        _column(k, x, FRONT + 0.14, 0.0, ze, 0.095)
    # Pediment with the Conversion of St Paul in relief
    hw, hp, y = 2.95, 0.66, FRONT - 0.02
    k.prism("#CDB98F", [(-hw + 0.2, zr), (hw - 0.2, zr), (0, zr + hp - 0.03)], y + 0.02, y + 0.30)
    for s in (-1, 1):
        k.prism(TRIM, [(s * hw, zr), (0, zr + hp), (0, zr + hp + 0.10), (s * (hw + 0.12), zr + 0.06)], y - 0.14, y + 0.34)
    k.box(TRIM, 0, y, zr + 0.02, 2 * hw + 0.2, 0.32, 0.05)
    k.ball(TRIM, 0.02, y, zr + 0.22, 0.12, sx=1.8, sy=0.5, detail=1, smooth=False)  # the rearing horse
    k.beam(TRIM, (0.18, y, zr + 0.26), (0.30, y, zr + 0.45), 0.08)
    k.beam(TRIM, (0.28, y, zr + 0.45), (0.40, y, zr + 0.38), 0.06)
    for x in (-0.14, 0.0, 0.16):
        k.beam(TRIM, (x, y, zr + 0.18), (x + 0.05, y, zr + 0.05), 0.04)
    for x, h, arm in ((-0.52, 0.40, 1), (-0.86, 0.32, -1), (-1.20, 0.25, 1), (0.66, 0.38, -1), (0.98, 0.30, 1), (1.30, 0.23, -1)):
        _statue(k, x, y, zr + 0.04, h, arm=arm)
    for s in (-1, 1):
        k.beam("brass", (0, y - 0.02, zr + hp * 0.80), (s * 0.35, y - 0.02, zr + hp * 0.62), 0.022)
    _statue(k, 0, y + 0.1, zr + hp + 0.06, 0.46, arm=1)
    for s in (-1, 1):
        _statue(k, s * 2.86, y + 0.1, zr + 0.08, 0.46, arm=-s)
        x0, x1 = sorted((s * 3.15, s * 5.0 if s < 0 else s * 5.62))
        _balusters(k, x0, x1, FRONT + 0.05, zr)
    _urn(k, 5.66, FRONT + 0.05, zr, 1.2)
    _west_tower(k, -4.30, -0.75, zr, 10)
    _west_tower(k, 4.45, -0.75, zr, 3)
    _dome(k, 0.0, 0.80, zr)


# ---- Z = 0: under the dome ---------------------------------------------------------------------------------------
def _nave(k) -> None:
    z = coords.Z0
    for i in range(12):
        for j in range(5):
            if (i + j) % 2:
                k.box("#4B4E55", -4.70 + i * 0.90, -1.66 + j * 0.86, z + 0.003, 0.88, 0.84, 0.010)
    # Arcade on the back wall: pilasters, arches, a gilded frieze
    y = BACK
    for x in (-4.95, -2.45, 2.45, 4.95):
        k.box(TRIM, x, y - 0.06, z + 1.25, 0.34, 0.14, 2.5)
        k.box("brass", x, y - 0.10, z + 1.52, 0.42, 0.14, 0.14)
    ak.add_arch_ring(k.bm(TRIM), 3.70, y - 0.04, z + 1.0, 0.80, 0.62, 0.15, 0.12, segs=16)
    k.prism("glass", [(2.90, z + 0.55), (4.50, z + 0.55)] + [(3.70 + 0.80 * math.cos(math.pi * i / 14), z + 1.0 + 0.62 * math.sin(math.pi * i / 14)) for i in range(15)], y - 0.03, y - 0.01)
    for dx in (-0.4, 0.0, 0.4):
        k.box("iron", 3.70 + dx, y - 0.05, z + 1.06, 0.035, 0.04, 1.02)

    # 0. Mosaicists on a scaffold, setting a gold roundel of the lion
    mx = -3.70
    k.box("#C79A3E", mx, y - 0.04, z + 1.06, 1.90, 0.08, 1.75)
    k.box("#3F5F86", mx, y - 0.09, z + 1.10, 1.62, 0.05, 1.45)
    k.cyl("#D9B04E", mx, y - 0.13, z + 1.20, 0.56, 0.56, 0.05, segs=28, axis="Y")
    k.cyl("madder", mx, y - 0.16, z + 1.20, 0.40, 0.40, 0.04, segs=28, axis="Y")
    k.cyl("#F0CF76", mx, y - 0.19, z + 1.20, 0.27, 0.27, 0.05, segs=12, axis="Y")
    for i in range(12):
        a = math.radians(i * 30)
        k.beam("#F0CF76", (mx + math.cos(a) * 0.24, y - 0.19, z + 1.20 + math.sin(a) * 0.24), (mx + math.cos(a) * 0.38, y - 0.19, z + 1.20 + math.sin(a) * 0.38), 0.07)
    for x in (mx - 1.0, mx + 1.0):
        for py in (1.05, 1.75):
            k.cyl("timber", x, py, z + 1.15, 0.035, 0.035, 2.3, segs=8)
    for h in (0.62, 1.86):
        k.box("oak", mx, 1.40, z + h, 2.25, 0.78, 0.05)
    k.beam("timber", (mx - 1.0, 1.03, z + 0.05), (mx + 1.0, 1.03, z + 0.62), 0.045)
    k.worker(mx - 0.72, 1.40, z + 0.65, face=62, pose="work", coat="linen", hat="cap", apron="tan", s=0.88)
    k.worker(mx + 0.78, 1.40, z + 0.65, face=118, pose="reach", coat="slateblue", hat="cap", apron="linen", s=0.88)
    k.ladder((mx + 1.12, 0.72, z), (mx + 1.12, 1.02, z + 0.66), w=0.26, rungs=4)

    # 1 and 2. The great organ, its organist, and the man at the bellows
    oy = 1.86
    wood = "mahogany"
    k.box(wood, 0, oy, z + 0.40, 3.70, 0.60, 0.80, bevel=0.02)
    k.box("brass", 0, oy - 0.30, z + 0.80, 3.80, 0.08, 0.08)
    for x, w, h in ((-1.55, 0.62, 1.52), (0.0, 0.80, 1.80), (1.55, 0.62, 1.52)):
        k.box(wood, x, oy + 0.05, z + 0.8 + (h - 0.8) / 2, w, 0.40, h - 0.8)
        k.box("brass", x, oy - 0.02, z + h + 0.04, w + 0.14, 0.52, 0.09, bevel=0.01)
        n = 5
        for i in range(n):
            u = (i - (n - 1) / 2) / (n - 1)
            r = w / n * 0.46
            top = h - 0.10 - 0.30 * abs(u)
            k.lathe("#E2B64F", x + u * w * 0.84, oy - 0.20 - 0.08 * (1 - 4 * u * u), z + 0.84, [(r * 0.3, 0), (r, 0.14), (r, top - 0.84)], segs=10)
    for s in (-1, 1):
        for i in range(6):
            k.cyl("#E2B64F", s * (0.52 + i * 0.135), oy - 0.20, z + 0.84 + (0.28 + 0.05 * abs(i - 2.5)), 0.055, 0.055, 0.56 + 0.10 * abs(i - 2.5), segs=10)
        _statue(k, s * 1.55, oy - 0.05, z + 1.60, 0.30, mat="brass", arm=s)
    k.box(wood, -1.10, oy - 0.42, z + 0.56, 0.90, 0.34, 0.10)
    for h, dy in ((0.63, 0.50), (0.70, 0.40)):
        k.box("cream", -1.10, oy - dy, z + h, 0.80, 0.10, 0.04)
    k.box("paper", -1.10, oy - 0.32, z + 0.92, 0.46, 0.03, 0.26)
    k.box(wood, -1.10, 0.92, z + 0.42, 0.66, 0.26, 0.06)
    for dx in (-0.26, 0.26):
        k.box(wood, -1.10 + dx, 0.92, z + 0.20, 0.06, 0.22, 0.40)
    k.worker(-1.10, 0.92, z + 0.02, face=90, pose="sit", coat="charcoal", hat="none")
    for dx in (-0.40, 0.40):  # reservoir on trestles, high enough to show over the choir
        k.box("timber", 1.12 + dx, 1.16, z + 0.27, 0.07, 0.40, 0.54)
    for i, m in enumerate(("tan", "cream", "tan")):
        k.box(m, 1.12, 1.16, z + 0.62 + i * 0.14, 0.94 - 0.08 * (i % 2), 0.46, 0.13, rot=(0, 0.04 * i, 0))
    k.box("oak", 1.12, 1.16, z + 1.05, 1.0, 0.50, 0.06, rot=(0, 0.12, 0))
    k.beam("timber", (1.50, 1.10, z + 1.00), (2.02, 0.92, z + 0.92), 0.055)
    k.worker(2.08, 1.02, z, face=184, pose="push", coat="linen", hat="cap", apron="moss")

    # 3. Pulpit with its stair and sounding board, the Dean preaching
    px, py = 3.60, 1.25
    k.lathe(wood, px, py, z, [(0.30, 0), (0.12, 0.08), (0.10, 0.26), (0.30, 0.42)], segs=8)
    k.lathe(wood, px, py, z + 0.42, [(0.42, 0), (0.44, 0.08), (0.42, 0.10), (0.42, 0.50), (0.48, 0.54), (0.48, 0.60)], segs=8)
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        k.box("brass", px + math.cos(a) * 0.40, py + math.sin(a) * 0.40, z + 0.70, 0.02, 0.17, 0.28, rot=(0, 0, a))
    k.worker(px, py + 0.02, z + 0.46, face=262, pose="reach", coat="paper", hat="none")
    k.box("crimson", px, py - 0.44, z + 1.04, 0.42, 0.10, 0.05)
    for i in range(4):
        k.box(wood, px + 0.54 + i * 0.18, py + 0.15, z + 0.42 - i * 0.12, 0.19, 0.44, 0.06)
        k.beam("iron", (px + 0.55 + i * 0.20, py - 0.08, z + 0.40 - i * 0.12), (px + 0.55 + i * 0.20, py - 0.08, z + 0.92 - i * 0.12), 0.03)
    k.beam("brass", (px + 0.45, py - 0.08, z + 0.98), (px + 1.24, py - 0.08, z + 0.52), 0.045)

    # 4. The brass eagle, and two listeners
    ex, ey = 3.55, -0.98
    k.lathe("brass", ex, ey, z, [(0.26, 0), (0.24, 0.06), (0.08, 0.14), (0.06, 0.32), (0.12, 0.38), (0.05, 0.46), (0.06, 0.62), (0.13, 0.66)], segs=14)
    k.ball("brass", ex, ey, z + 0.75, 0.10, sz=1.2)
    for s in (-1, 1):
        k.prism("brass", [(ex + s * 0.04, z + 0.70), (ex + s * 0.42, z + 0.92), (ex + s * 0.38, z + 1.02), (ex + s * 0.05, z + 0.84)], ey - 0.05, ey + 0.03)
    k.box("paper", ex, ey + 0.05, z + 1.0, 0.56, 0.34, 0.05, rot=(math.radians(32), 0, 0))
    k.worker(ex + 0.02, ey + 0.52, z, face=270, pose="work", coat="indigo", hat="none")
    k.worker(4.45, -1.05, z, face=172, pose="stand", coat="plum", skirt=True, hat="bonnet")
    k.worker(2.88, -1.32, z, face=20, pose="stand", coat="umber", hat="none")

    # 5. Choir stalls: three singers in surplices behind carved desks
    cx = 1.05
    k.box("walnut", cx, -1.28, z + 0.26, 1.72, 0.12, 0.52, bevel=0.01)
    k.box("walnut", cx, -1.22, z + 0.54, 1.80, 0.26, 0.05, rot=(math.radians(20), 0, 0))
    for i in range(5):
        k.box("brass", cx - 0.68 + i * 0.34, -1.35, z + 0.26, 0.20, 0.02, 0.32)
    for i, legs in enumerate(("cream", "paper", "cream")):
        x = cx - 0.54 + i * 0.54
        k.worker(x, -0.86, z - 0.02, face=270, pose="sit", coat=legs, legs="crimson", hat="none")
        k.box("walnut", x, -0.60, z + 0.42, 0.50, 0.42, 0.06)
        k.box("walnut", x, -0.40, z + 0.42, 0.48, 0.06, 0.84)
        k.box("madder", x, -1.18, z + 0.60, 0.26, 0.17, 0.03, rot=(math.radians(20), 0, 0))

    # 6. Marble layers setting a star in the pavement
    sx, sy = -1.25, -1.10
    k.cyl("#EFE6D2", sx, sy, z + 0.012, 0.86, 0.86, 0.02, segs=30)
    for i in range(8):
        a, b = math.radians(i * 45), math.radians(i * 45 + 22.5)
        c = math.radians(i * 45 - 22.5)
        tip = (sx + math.cos(a) * 0.80, sy + math.sin(a) * 0.80)
        k.prism("madder" if i % 2 else "#3F5F86", [(sx, sy), (sx + math.cos(c) * 0.36, sy + math.sin(c) * 0.36), tip, (sx + math.cos(b) * 0.36, sy + math.sin(b) * 0.36)], z + 0.02, z + 0.035, plane="XY")
    k.kneeler(-2.02, -0.98, z, -8, coat="tan", hat="cap", apron="linen")
    k.beam("timber", (-1.72, -0.92, z + 0.34), (-1.60, -0.96, z + 0.10), 0.08)
    k.kneeler(-0.55, -0.62, z, 200, coat="rose", hat="cap", apron="linen")
    for i in range(4):
        k.box(("#4B4E55", "madder", "#EFE6D2", "moss")[i], -0.22, -1.62, z + 0.04 + i * 0.07, 0.48 - 0.03 * i, 0.38, 0.06, rot=(0, 0, 0.12 * i))

    # 7. Tesserae sorted by colour for the mosaicists above
    k.bench(-3.65, -1.05, z, w=1.70, d=0.60, h=0.52)
    for i, m in enumerate(("#3F5F86", "weld", "madder", "teal", "cream", "#D9B04E")):
        tx, ty = -4.22 + (i % 3) * 0.56, -1.20 + 0.28 * (i // 3)
        k.box("umber", tx, ty, z + 0.59, 0.50, 0.25, 0.05)
        for j in range(4):
            k.box(m, tx - 0.17 + 0.115 * j, ty, z + 0.63, 0.09, 0.17, 0.05)
    k.worker(-4.05, -0.46, z, face=275, pose="work", coat="teal", skirt=True, hat="bonnet", apron="cream")
    k.worker(-3.10, -0.44, z, face=262, pose="work", coat="madder", skirt=True, hat="bonnet", apron="cream")

    k.light(-2.6, -0.7, z + 2.35, 48, color=DAY, r=0.7)
    k.light(2.6, -0.7, z + 2.35, 48, color=DAY, r=0.7)


# ---- Z = -3.4: the exhibition of every craft ----------------------------------------------------------------------
def _stand(k, x, y, z, r, label) -> None:
    """Low plinth covered in red baize; `label` only for the front row, where nobody stands before it."""
    k.box("crimson", x, y, z + 0.07, r * 2, r * 1.25, 0.14, bevel=0.015)
    k.box("brass", x, y - r * 0.625, z + 0.13, r * 2.02, 0.03, 0.03)
    if label:
        k.box("cream", x, y - r * 0.64, z + 0.08, 0.158 * len(label) + 0.12, 0.03, 0.20)
        k.text(label, x, y - r * 0.66, z + 0.08, size=0.20, mat="coal")


def _exhibition(k) -> None:
    z = coords.Z1
    blue, red, gold = "#5E86A8", "madder", "#E0B84E"  # Owen Jones's three colours for the iron
    k.box(red, 0.15, 0.05, z + 0.004, 10.4, 0.62, 0.012)
    # Glass wall with the arched transept in the middle and an elm growing under it
    y = BACK
    k.box("glass", 0, y - 0.02, z + 1.1, 10.7, 0.05, 2.2)
    for i in range(13):
        x = -5.1 + i * 0.85
        if abs(x) > 0.9:
            k.box(blue, x, y - 0.07, z + 1.1, 0.06, 0.06, 2.2)
    for h in (0.55, 1.10, 1.65):
        k.box(blue, 0, y - 0.07, z + h, 10.7, 0.05, 0.05)
    k.box(STONE, 0, y - 0.09, z + 0.12, 10.7, 0.10, 0.24)
    for x in (-5.0, -2.42, 2.42, 5.0):
        k.lathe(blue, x, y - 0.30, z, [(0.13, 0), (0.13, 0.12), (0.07, 0.18), (0.06, 1.5), (0.12, 1.62), (0.12, 1.70), (0.06, 1.78), (0.06, 3.0)], segs=12)
        k.cyl(gold, x, y - 0.30, z + 1.66, 0.13, 0.13, 0.05, segs=12)
    for rr in (0.92, 1.20):
        ak.add_arch_ring(k.bm(red if rr < 1 else blue), 0, y - 0.12, z + 0.95, rr, rr, 0.09, 0.08, segs=22)
    k.tree(0.0, 1.86, z, s=1.15)
    # Lattice girder and trade banners
    for h in (2.24, 2.44):
        k.box(blue, 0.12, 0.72, z + h, 10.3, 0.06, 0.05)
    for i in range(26):
        x = -5.0 + i * 0.4
        k.beam(gold, (x, 0.72, z + (2.24 if i % 2 else 2.44)), (x + 0.4, 0.72, z + (2.44 if i % 2 else 2.24)), 0.03)
    for i, (x, m) in enumerate(((-4.75, "indigo"), (-2.42, "crimson"), (2.42, "moss"), (4.90, "plum"))):
        k.prism(m, [(x - 0.17, z + 2.18), (x + 0.17, z + 2.18), (x + 0.17, z + 1.58), (x, z + 1.44), (x - 0.17, z + 1.58)], 0.66, 0.68)
        k.gear(gold, x, 0.64, z + 1.88, 0.10, 0.02, teeth=0, spokes=4 + i)

    # 0. Power loom
    x, by = -3.60, 1.20
    _stand(k, x, by, z, 0.86, "")
    zf = z + 0.14
    for s in (-1, 1):
        k.prism("moss", [(by - 0.40, zf), (by + 0.40, zf), (by + 0.40, zf + 0.95), (by + 0.10, zf + 1.30), (by - 0.10, zf + 1.30), (by - 0.40, zf + 0.62)], x + s * 0.68 - 0.05, x + s * 0.68 + 0.05, plane="YZ")
    k.cyl("oak", x, by + 0.34, zf + 0.86, 0.13, 0.13, 1.28, segs=14, axis="X")
    k.box("umber", x, by, zf + 1.30, 1.46, 0.16, 0.10)
    for i in range(3):
        k.box("cream", x, by - 0.06 + i * 0.09, zf + 0.92, 1.22, 0.02, 0.44)
        k.box("umber", x, by - 0.06 + i * 0.09, zf + 1.15, 1.24, 0.03, 0.04)
    k.sheet("madder", (x - 0.60, by - 0.40, zf + 0.52), (x + 0.60, by - 0.40, zf + 0.52), (x + 0.60, by - 0.05, zf + 0.72), (x - 0.60, by - 0.05, zf + 0.72), nx=6, nz=2)
    for i in range(4):
        k.box("weld", x - 0.45 + i * 0.30, by - 0.24, zf + 0.625, 0.09, 0.36, 0.02, rot=(math.radians(30), 0, 0))
    k.cyl("madder", x, by - 0.42, zf + 0.42, 0.11, 0.11, 1.24, segs=14, axis="X")
    k.wheel("brass", x + 0.78, by + 0.05, zf + 0.62, 0.30, t=0.06, spokes=6, axis="X")

    # 1. The great beam engine, hero of the hall
    x, by = -1.28, 1.32
    _stand(k, x, by, z, 1.02, "")
    for dx in (-0.16, 0.16):
        for dy in (-0.24, 0.24):
            k.lathe("moss", x + dx, by + dy, zf, [(0.09, 0), (0.09, 0.08), (0.05, 0.14), (0.045, 1.24), (0.09, 1.32)], segs=10)
    k.box("moss", x, by, zf + 1.38, 0.56, 0.68, 0.10, bevel=0.01)
    t = math.radians(9)
    beam = lambda d, h=0.0: (x + d * math.cos(t), by, zf + 1.56 + d * math.sin(t) + h)
    k.prism("moss", [(beam(-0.88)[0], beam(-0.88, -0.05)[2]), (x, zf + 1.42), (beam(0.88)[0], beam(0.88, -0.05)[2]), (beam(0.88)[0], beam(0.88, 0.05)[2]), (x, zf + 1.70), (beam(-0.88)[0], beam(-0.88, 0.05)[2])], by - 0.07, by + 0.07)
    k.cyl("brass", x, by, zf + 1.56, 0.09, 0.09, 0.40, segs=14, axis="Y")
    a, b = beam(-0.86), beam(0.86)
    k.cyl("copper", a[0], by, zf + 0.44, 0.24, 0.24, 0.80, segs=18)
    for h in (0.06, 0.84):
        k.cyl("brass", a[0], by, zf + h, 0.28, 0.28, 0.06, segs=18)
    k.beam("limestone", (a[0], by, zf + 0.84), a, 0.05)
    k.wheel("crimson", b[0] - 0.02, by - 0.26, zf + 0.76, 0.72, t=0.10, spokes=8)
    k.cyl("brass", b[0] - 0.02, by - 0.26, zf + 0.76, 0.10, 0.10, 0.20, segs=12, axis="Y")
    k.beam("limestone", b, (b[0] + 0.16, by - 0.12, zf + 0.92), 0.05)
    for s in (-1, 1):  # governor balls
        k.beam("brass", (x - 0.42, by - 0.30, zf + 1.10), (x - 0.42 + s * 0.14, by - 0.30, zf + 0.90), 0.025)
        k.ball("brass", x - 0.42 + s * 0.14, by - 0.30, zf + 0.88, 0.06, detail=1)
    k.cyl("brass", x - 0.42, by - 0.30, zf + 0.58, 0.02, 0.02, 1.10, segs=8)

    # 2. Refracting telescope on its pier
    x, by = 1.30, 1.25
    _stand(k, x, by, z, 0.86, "")
    k.lathe("iron", x, by, zf, [(0.30, 0), (0.28, 0.08), (0.13, 0.20), (0.10, 0.80), (0.16, 0.88)], segs=14)
    k.box("brass", x, by, zf + 0.98, 0.22, 0.24, 0.22, bevel=0.02)
    d = (0.80, -0.05, 0.60)
    at = lambda u: (x + d[0] * u, by - 0.12 + d[1] * u, zf + 1.04 + d[2] * u)
    k.tube("mahogany", [at(-0.55), at(0.72)], 0.115, segs=16)
    for u in (-0.52, -0.18, 0.18, 0.68):
        k.tube("brass", [at(u - 0.035), at(u + 0.035)], 0.135, segs=16)
    k.tube("brass", [at(0.72), at(0.96)], 0.155, segs=16)
    k.tube("glass", [at(0.955), at(0.975)], 0.13, segs=16)
    k.tube("brass", [at(-0.80), at(-0.55)], 0.05, segs=10)
    k.wheel("brass", x - 0.02, by - 0.32, zf + 0.92, 0.24, t=0.04, spokes=6)

    # 3. The great clock
    x, by = 3.70, 1.30
    _stand(k, x, by, z, 0.80, "")
    k.box("walnut", x, by, zf + 0.20, 1.02, 0.52, 0.40, bevel=0.02)
    for s in (-1, 1):
        k.lathe("#D9B04E", x + s * 0.40, by - 0.14, zf + 0.40, [(0.07, 0), (0.05, 0.05), (0.045, 0.52), (0.08, 0.60)], segs=10)
    k.box("walnut", x, by + 0.10, zf + 0.70, 0.62, 0.26, 0.62)
    k.beam("brass", (x, by - 0.06, zf + 0.98), (x + 0.07, by - 0.06, zf + 0.60), 0.025)
    k.cyl("brass", x + 0.075, by - 0.07, zf + 0.56, 0.10, 0.10, 0.04, segs=16, axis="Y")
    k.cyl("walnut", x, by, zf + 1.38, 0.50, 0.50, 0.40, segs=28, axis="Y")
    k.cyl("brass", x, by - 0.21, zf + 1.38, 0.47, 0.47, 0.05, segs=28, axis="Y")
    k.cyl("paper", x, by - 0.24, zf + 1.38, 0.39, 0.39, 0.03, segs=28, axis="Y")
    for i in range(12):
        a = math.radians(i * 30)
        k.beam("coal", (x + math.cos(a) * 0.29, by - 0.26, zf + 1.38 + math.sin(a) * 0.29), (x + math.cos(a) * 0.36, by - 0.26, zf + 1.38 + math.sin(a) * 0.36), 0.035)
    for a, l in ((60, 0.19), (150, 0.27)):
        k.beam("indigo", (x, by - 0.27, zf + 1.38), (x + math.cos(math.radians(a)) * l, by - 0.27, zf + 1.38 + math.sin(math.radians(a)) * l), 0.04)

    # 4. Copper still with its worm tub
    x, by = 3.55, -1.02
    _stand(k, x, by, z, 0.78, "STILL")
    k.box("redbrick", x - 0.34, by, zf + 0.09, 0.62, 0.56, 0.18)
    k.lathe("copper", x - 0.34, by, zf + 0.18, [(0.22, 0), (0.30, 0.10), (0.28, 0.26), (0.11, 0.38), (0.09, 0.46), (0.15, 0.56), (0.10, 0.66), (0.03, 0.70)], segs=18, smooth=True)
    k.tube("copper", [(x - 0.30, by, zf + 0.82), (x + 0.10, by, zf + 0.78), (x + 0.42, by, zf + 0.52)], 0.045, segs=10)
    k.vat(x + 0.42, by, zf, r=0.26, h=0.44, fill="water")
    k.carboy(x + 0.02, by - 0.30, zf, s=0.55)

    # 5. Porcelain vase from the potteries
    x = 1.20
    _stand(k, x, by, z, 0.74, "PORCELAIN")
    k.lathe("#F4EDE0", x, by, zf, [(0.17, 0), (0.17, 0.05), (0.07, 0.12), (0.22, 0.36), (0.25, 0.50), (0.18, 0.64), (0.08, 0.74), (0.16, 0.86)], segs=20)
    for h, r in ((0.30, 0.205), (0.50, 0.258), (0.64, 0.19)):
        k.cyl("#3F5F9A", x, by, zf + h, r, r, 0.045, segs=20)
    for s in (-1, 1):
        k.ring("#D9B04E", x + s * 0.20, by, zf + 0.70, 0.09, 0.022, segs=10)
        k.lathe("teal" if s < 0 else "rose", x + s * 0.50, by, zf, [(0.09, 0), (0.05, 0.05), (0.13, 0.20), (0.05, 0.36), (0.08, 0.42)], segs=12)

    # 6. Iron hand press with its eagle
    x = -1.20
    _stand(k, x, by, z, 0.78, "PRESS")
    for s in (-1, 1):
        k.box("coal", x - 0.10 + s * 0.27, by, zf + 0.40, 0.10, 0.16, 0.80)
        k.box("coal", x - 0.10 + s * 0.27, by, zf + 0.04, 0.16, 0.44, 0.08)
    k.box("coal", x - 0.10, by, zf + 0.78, 0.72, 0.18, 0.13, bevel=0.02)
    k.box("brass", x - 0.10, by, zf + 0.60, 0.34, 0.26, 0.05)
    k.cyl("brass", x - 0.10, by, zf + 0.68, 0.05, 0.05, 0.16, segs=10)
    k.box("iron", x + 0.10, by, zf + 0.40, 1.10, 0.36, 0.05)
    k.box("paper", x + 0.40, by, zf + 0.44, 0.40, 0.30, 0.02)
    k.beam("brass", (x + 0.17, by - 0.10, zf + 0.58), (x + 0.48, by - 0.22, zf + 0.66), 0.035)
    k.ball("#D9B04E", x - 0.10, by, zf + 0.92, 0.07, sz=1.2, detail=1)
    for s in (-1, 1):
        k.prism("#D9B04E", [(x - 0.10 + s * 0.03, zf + 0.88), (x - 0.10 + s * 0.27, zf + 1.00), (x - 0.10 + s * 0.04, zf + 0.98)], by - 0.03, by + 0.03)

    # 7. Model locomotive
    x = -3.60
    _stand(k, x, by, z, 0.92, "LOCOMOTIVE")
    for dy in (-0.16, 0.16):
        k.box("iron", x, by + dy, zf + 0.02, 1.70, 0.04, 0.04)
    k.cyl("#4E7A58", x + 0.05, by, zf + 0.48, 0.17, 0.17, 0.90, segs=18, axis="X")
    for dx in (-0.25, 0.05, 0.35, 0.50):
        k.cyl("brass", x + dx, by, zf + 0.48, 0.18, 0.18, 0.03, segs=18, axis="X")
    k.box("#4E7A58", x - 0.52, by, zf + 0.52, 0.30, 0.38, 0.50, bevel=0.02)
    k.lathe("coal", x + 0.42, by, zf + 0.62, [(0.06, 0), (0.05, 0.24), (0.10, 0.34), (0.10, 0.37)], segs=12)
    k.lathe("brass", x - 0.05, by, zf + 0.62, [(0.09, 0), (0.09, 0.08), (0.03, 0.17)], segs=12)
    k.box("crimson", x + 0.02, by, zf + 0.27, 1.30, 0.26, 0.07)
    for dx, r in ((-0.10, 0.25), (0.42, 0.14), (-0.58, 0.14)):
        for dy in (-0.18, 0.18):
            k.wheel("crimson", x + dx, by + dy, zf + 0.04 + r, r, t=0.04, spokes=8)

    # The public
    for wx, wy, face, coat, hat, skirt, pose in (
        (-4.66, 0.42, 48, "charcoal", "topper", False, "stand"), (-4.98, -0.62, 330, "plum", "bonnet", True, "stand"), (-2.42, -0.10, 60, "umber", "bowler", False, "reach"),
        (-2.24, -1.02, 172, "madder", "bonnet", True, "stand"), (-0.05, 0.22, 118, "teal", "bonnet", True, "stand"), (0.22, 0.24, 100, "charcoal", "topper", False, "stand"),
        (0.12, -1.10, 186, "slateblue", "topper", False, "work"), (2.38, 0.36, 128, "moss", "cap", False, "reach"), (2.36, -1.00, 10, "rose", "bonnet", True, "stand"),
        (4.72, 0.35, 140, "indigo", "bonnet", True, "stand"), (4.70, -0.98, 176, "tan", "bowler", False, "stride")):
        k.worker(wx, wy, z, face=face, pose=pose, coat=coat, hat=hat, skirt=skirt)
    k.light(-2.7, -0.7, z + 2.45, 42, color=(0.95, 0.97, 1.0), r=0.7)
    k.light(2.7, -0.7, z + 2.45, 42, color=(0.95, 0.97, 1.0), r=0.7)


# ---- Z = -6.8: the crypt -----------------------------------------------------------------------------------------
def _candle(k, x, y, z, h=0.9) -> None:
    k.lathe("brass", x, y, z, [(0.11, 0), (0.04, 0.05), (0.03, h * 0.5), (0.05, h * 0.55), (0.025, h * 0.6), (0.025, h - 0.03), (0.07, h)], segs=9)
    k.cyl("cream", x, y, z + h + 0.07, 0.028, 0.028, 0.14, segs=7)
    k.lathe("hot", x, y, z + h + 0.14, [(0.012, 0), (0.028, 0.035), (0.002, 0.10)], segs=6)


def _crypt(k) -> None:
    z = coords.Z2
    pale, dark = "#A9A295", "#8E8980"
    for i in range(7):
        for j in range(3):
            if (i + j) % 2:
                k.box("#7F7A70", -4.4 + i * 1.46, -1.35 + j * 1.4, z + 0.003, 1.42, 1.36, 0.010)
    # Fat piers and the ribs of the groin vault
    y = BACK
    piers = (-5.0, -2.45, 0.0, 2.45, 5.0)
    for x in piers:
        k.cyl(pale, x, y - 0.18, z + 0.10, 0.36, 0.34, 0.20, segs=14)
        k.cyl(pale, x, y - 0.18, z + 0.80, 0.27, 0.26, 1.30, segs=14)
        k.lathe(pale, x, y - 0.18, z + 1.38, [(0.27, 0), (0.38, 0.14), (0.38, 0.24)], segs=14)
    for a, b in zip(piers, piers[1:]):
        c, r = (a + b) / 2, (b - a) / 2
        ak.add_arch_ring(k.bm(pale), c, y - 0.10, z + 1.10, r - 0.36, 0.72, 0.16, 0.20, segs=16)
        for sx in (-1, 1):
            pts = [(c + sx * r * math.cos(math.pi * i / 12), y - 0.25 - 1.55 * math.sin(math.pi * i / 12) * 0.9, z + 1.62 + 1.25 * math.sin(math.pi * i / 12)) for i in range(7)]
            for p, q in zip(pts, pts[1:]):
                k.beam(pale, p, q, 0.13, 0.15)

    # 0. Masons raising a new block with sheer legs
    x, by = -3.70, 1.10
    apex = (x, by, z + 1.98)
    for fx, fy in ((x - 0.75, by - 0.35), (x + 0.72, by - 0.35), (x, by + 0.62)):
        k.beam("timber", (fx, fy, z), apex, 0.075)
    k.cyl("brass", x, by - 0.04, z + 1.76, 0.10, 0.10, 0.08, segs=14, axis="Y")
    for s in (-1, 1):
        k.beam("rope", (x + s * 0.09, by, z + 1.76), (x + s * 0.09, by, z + 1.05), 0.022)
        k.beam("iron", (x, by, z + 1.08), (x + s * 0.28, by, z + 0.86), 0.035)
    k.box(STONE, x, by, z + 0.72, 0.62, 0.46, 0.36, bevel=0.03)
    k.box(STONE, x + 0.02, by + 0.05, z + 0.16, 0.86, 0.56, 0.32, bevel=0.03)
    k.beam("rope", (x + 0.09, by, z + 1.80), (x + 0.98, by - 0.42, z + 0.98), 0.022)
    k.worker(x + 1.05, by - 0.72, z, face=150, pose="reach", coat="tan", hat="cap", apron="linen")
    k.worker(x - 0.98, by - 0.45, z, face=30, pose="work", coat="slateblue", hat="cap", apron="linen")

    # 1. Nelson: black marble sarcophagus and coronet on a high plinth
    x, by = -1.20, 1.18
    k.box(pale, x, by, z + 0.08, 1.70, 0.98, 0.16, bevel=0.02)
    k.box("#E6DCC6", x, by, z + 0.46, 1.28, 0.72, 0.62, bevel=0.02)
    k.box(pale, x, by, z + 0.76, 1.42, 0.84, 0.08, bevel=0.015)
    k.text("NELSON", x, by - 0.375, z + 0.56, size=0.30, mat="coal", depth=0.02)
    k.lathe("#25262B", x, by, z + 0.76, [(0.30, 0), (0.24, 0.08)], segs=4)
    k.prism("#25262B", [(x - 0.42, z + 0.80), (x + 0.42, z + 0.80), (x + 0.58, z + 1.16), (x + 0.62, z + 1.22), (x - 0.62, z + 1.22), (x - 0.58, z + 1.16)], by - 0.30, by + 0.30)
    k.prism("#25262B", [(x - 0.62, z + 1.22), (x + 0.62, z + 1.22), (x + 0.40, z + 1.36), (x - 0.40, z + 1.36)], by - 0.32, by + 0.32)
    k.cyl("crimson", x, by, z + 1.40, 0.20, 0.17, 0.09, segs=14)
    k.cyl("#E2B64F", x, by, z + 1.47, 0.19, 0.21, 0.08, segs=14)
    for i in range(7):
        a = math.radians(180 + i * 30)
        k.ball("paper", x + math.cos(a) * 0.20, by + math.sin(a) * 0.20, z + 1.55, 0.038, detail=1)
    k.worker(-2.16, 0.58, z, face=40, pose="stand", coat="indigo", hat="topper")

    # 2. Wellington: porphyry casket on lions, candelabra at the corners
    x = 1.28
    k.box("#7F8389", x, by, z + 0.13, 1.90, 0.92, 0.26, bevel=0.02)
    for s in (-1, 1):
        k.ball("#7F8389", x + s * 0.74, by - 0.44, z + 0.36, 0.13, sx=1.1, sy=1.2, detail=1)
        k.box("#7F8389", x + s * 0.74, by - 0.56, z + 0.31, 0.22, 0.22, 0.09, bevel=0.02)
        _candle(k, x + s * 0.92, by + 0.30, z + 0.26, h=0.86)
        _candle(k, x + s * 0.92, by - 0.42, z + 0.26, h=0.70)
    porphyry = "#8C3F3B"
    k.prism(porphyry, [(x - 0.60, z + 0.46), (x + 0.60, z + 0.46), (x + 0.74, z + 0.88), (x - 0.74, z + 0.88)], by - 0.33, by + 0.33)
    k.prism(porphyry, [(x - 0.78, z + 0.88), (x + 0.78, z + 0.88), (x + 0.78, z + 0.96), (x + 0.52, z + 1.16), (x - 0.52, z + 1.16), (x - 0.78, z + 0.96)], by - 0.36, by + 0.36)
    k.box("#7F8389", x, by, z + 0.36, 1.0, 0.50, 0.22)
    k.box("cream", x, by - 0.385, z + 0.90, 1.44, 0.03, 0.27)
    k.text("WELLINGTON", x, by - 0.405, z + 0.90, size=0.21, mat="coal", depth=0.02)
    k.worker(0.05, 0.42, z, face=48, pose="stand", coat="charcoal", skirt=True, hat="bonnet")
    k.worker(2.42, 0.50, z, face=140, pose="stand", coat="crimson", hat="topper")

    # 3. The treasury behind its iron gates
    x = 3.72
    k.box("#4A443F", x, y - 0.02, z + 0.85, 1.62, 0.05, 1.70)
    for h in (0.42, 0.88):
        k.box("oak", x, y - 0.22, z + h, 1.50, 0.34, 0.05)
    for i in range(5):
        px = x - 0.58 + i * 0.29
        k.lathe("#E2B64F", px, y - 0.24, z + 0.90, [(0.07, 0), (0.025, 0.05), (0.025, 0.12), (0.09, 0.20), (0.08, 0.30)] if i % 2 else [(0.05, 0), (0.09, 0.06), (0.05, 0.22), (0.07, 0.26), (0.01, 0.36)], segs=10)
        k.cyl("#E2B64F", px, y - 0.30, z + 0.58, 0.12, 0.12, 0.03, segs=14, axis="Y")
    k.box("umber", x - 0.36, y - 0.25, z + 0.18, 0.60, 0.36, 0.32, bevel=0.01)
    k.box("umber", x + 0.36, y - 0.25, z + 0.18, 0.60, 0.36, 0.32, bevel=0.01)
    gy = 1.58
    for i in range(6):  # left leaf shut
        k.cyl("iron", x - 0.80 + i * 0.13, gy, z + 0.80, 0.022, 0.022, 1.60, segs=6)
    for i in range(5):  # right leaf swung open towards the viewer
        k.cyl("iron", x + 0.82, gy - i * 0.15, z + 0.80, 0.022, 0.022, 1.60, segs=6)
    for h in (0.12, 0.85, 1.55):
        k.box("iron", x - 0.48, gy, z + h, 0.74, 0.05, 0.06)
        k.box("iron", x + 0.82, gy - 0.30, z + h, 0.05, 0.68, 0.06)
    k.box("brass", x - 0.14, gy - 0.03, z + 0.86, 0.10, 0.05, 0.16)
    k.worker(x + 0.10, 0.78, z, face=95, pose="reach", coat="soot", hat="none")

    # 4. The verger polishing the plate at an open strongbox
    x, by = 3.62, -1.0
    k.box("#5A4234", x - 0.42, by, z + 0.22, 0.86, 0.52, 0.44, bevel=0.015)
    for dx in (-0.36, 0.0, 0.36):
        k.box("iron", x - 0.42 + dx, by, z + 0.22, 0.06, 0.55, 0.46)
    k.box("#5A4234", x - 0.42, by + 0.33, z + 0.62, 0.86, 0.07, 0.46, rot=(math.radians(-14), 0, 0))
    for i in range(9):
        k.ball("#E2B64F", x - 0.72 + (i % 5) * 0.15, by - 0.10 + 0.18 * (i // 5), z + 0.46, 0.08, detail=1, smooth=False)
    k.box("oak", x + 0.60, by, z + 0.40, 0.62, 0.44, 0.06)
    for dx in (-0.25, 0.25):
        k.box("oak", x + 0.60 + dx, by, z + 0.19, 0.05, 0.38, 0.38)
    k.lathe("#E2B64F", x + 0.52, by - 0.02, z + 0.43, [(0.10, 0), (0.03, 0.05), (0.03, 0.14), (0.11, 0.24), (0.10, 0.36)], segs=12)
    k.worker(x + 1.10, by + 0.12, z, face=184, pose="work", coat="plum", hat="none", apron="cream")

    # 5. Recumbent effigy of a knight
    x = 1.15
    k.box(STONE, x, by, z + 0.21, 1.66, 0.66, 0.42, bevel=0.02)
    for i in range(5):
        ak.add_arch_ring(k.bm(pale), x - 0.62 + i * 0.31, by - 0.34, z + 0.20, 0.09, 0.10, 0.03, 0.04, segs=8)
    k.box(pale, x, by, z + 0.44, 1.78, 0.76, 0.07, bevel=0.015)
    ef = "#D8D0BE"
    k.box("cream", x - 0.62, by, z + 0.53, 0.28, 0.36, 0.11, bevel=0.03)
    k.ball(ef, x - 0.58, by, z + 0.66, 0.11)
    k.beam(ef, (x - 0.46, by, z + 0.58), (x + 0.02, by, z + 0.58), 0.30, 0.20)
    for s in (-1, 1):
        k.beam(ef, (x, by + s * 0.08, z + 0.56), (x + 0.62, by + s * 0.07, z + 0.55), 0.13)
        k.beam(ef, (x - 0.36, by + s * 0.16, z + 0.64), (x - 0.18, by + s * 0.02, z + 0.78), 0.07)
    k.ball(ef, x + 0.74, by, z + 0.57, 0.12, sx=1.2, detail=1)
    k.prism("crimson", [(x - 0.10, z + 0.48), (x + 0.22, z + 0.48), (x + 0.20, z + 0.72), (x - 0.12, z + 0.72)], by - 0.24, by - 0.21)
    k.worker(2.30, -1.12, z, face=168, pose="work", coat="teal", skirt=True, hat="bonnet", holds="paper")

    # 6. A mason carving the new capital
    x = -1.20
    k.box("timber", x, by, z + 0.17, 0.62, 0.56, 0.34)
    k.lathe(STONE, x, by, z + 0.34, [(0.20, 0), (0.18, 0.06), (0.21, 0.24), (0.33, 0.42)], segs=12)
    for i in range(7):
        a = math.radians(180 + i * 30)
        k.beam(STONE, (x + math.cos(a) * 0.21, by + math.sin(a) * 0.21, z + 0.42), (x + math.cos(a) * 0.31, by + math.sin(a) * 0.31, z + 0.64), 0.09, 0.05)
    k.box(STONE, x, by, z + 0.80, 0.66, 0.62, 0.09, bevel=0.01)
    k.worker(x - 0.78, by - 0.10, z, face=6, pose="work", coat="moss", hat="cap", apron="linen", holds="hammer")
    k.heap(STONE, x + 0.55, by - 0.35, z, r=0.26, h=0.12, n=16)
    k.beam("iron", (x + 0.52, by + 0.2, z), (x + 0.60, by + 0.45, z + 0.80), 0.04)

    # 7. An antiquary rubbing a memorial brass
    x = -3.55
    k.box("#4A4C50", x, by, z + 0.03, 1.90, 0.96, 0.06)
    k.prism("#D9A93F", [(x - 0.70, by - 0.16), (x + 0.30, by - 0.22), (x + 0.42, by - 0.10), (x + 0.42, by + 0.10), (x + 0.30, by + 0.22), (x - 0.70, by + 0.16)], z + 0.06, z + 0.08, plane="XY")
    k.cyl("#D9A93F", x + 0.60, by, z + 0.07, 0.17, 0.17, 0.02, segs=14)
    k.box("paper", x - 0.42, by, z + 0.095, 0.86, 0.84, 0.012)
    k.cyl("paper", x + 0.05, by, z + 0.13, 0.055, 0.055, 0.88, segs=10, axis="Y")
    k.box("charcoal", x - 0.55, by - 0.05, z + 0.105, 0.46, 0.34, 0.010)
    k.kneeler(x - 0.92, by + 0.05, z + 0.04, 0, coat="umber", hat="none")
    k.worker(x + 0.98, by + 0.35, z, face=205, pose="stand", coat="rose", skirt=True, hat="bonnet")
    k.lathe("iron", x + 0.75, by - 0.58, z, [(0.10, 0), (0.10, 0.03)], segs=8)
    k.lathe("glow", x + 0.75, by - 0.58, z + 0.03, [(0.08, 0), (0.09, 0.18)], segs=6)
    k.lathe("iron", x + 0.75, by - 0.58, z + 0.21, [(0.11, 0), (0.03, 0.09)], segs=6)

    # Tablets on the walls and lanterns on chains
    for x, m in ((-3.72, "#E6DCC6"), (-1.22, "#4A4C50"), (1.24, "#4A4C50")):
        k.box(m, x, y - 0.03, z + 1.18, 0.78, 0.06, 0.52, bevel=0.01)
        k.box("brass" if m != "#E6DCC6" else "umber", x, y - 0.07, z + 1.25, 0.50, 0.02, 0.05)
        k.box("brass" if m != "#E6DCC6" else "umber", x, y - 0.07, z + 1.12, 0.42, 0.02, 0.05)
    for x in (-2.45, 0.0, 2.45):
        k.beam("iron", (x, 0.45, z + 3.0), (x, 0.45, z + 2.18), 0.025)
        k.lathe("iron", x, 0.45, z + 2.10, [(0.17, 0), (0.05, 0.12)], segs=6)
        k.lathe("glow", x, 0.45, z + 1.86, [(0.09, 0), (0.13, 0.24)], segs=6)
        k.cyl("iron", x, 0.45, z + 1.85, 0.10, 0.10, 0.03, segs=6)
        k.light(x, 0.15, z + 1.90, 17, color=(1.0, 0.76, 0.44), r=0.2)


# ---- Ludgate Hill ------------------------------------------------------------------------------------------------
def _ludgate_hill(k) -> None:
    k.street_and_earth(traffic=False)
    k.omnibus(7.10, -1.05, 0.02, face=0, s=0.72, body="crimson", ad="LUDGATE")
    k.hansom(8.05, 1.00, 0.02, face=180, s=0.78)
    k.lamp(6.45, 0.05, 0.07, h=2.0)
    for x, y, face, coat, hat, skirt, pose in (
        (6.32, -0.42, 250, "plum", "bonnet", True, "stand"), (6.70, 0.18, 300, "charcoal", "topper", False, "stride"), (6.35, 1.05, 262, "teal", "bonnet", True, "stand"),
        (6.62, 1.55, 240, "umber", "bowler", False, "stand"), (6.30, 2.00, 280, "slateblue", "topper", False, "stand"), (7.45, 0.10, 200, "moss", "cap", False, "carry"), (8.45, -0.05, 170, "rose", "bonnet", True, "stand")):
        k.worker(x, y, 0.06, face=face, pose=pose, coat=coat, hat=hat, skirt=skirt)


def build_district_cutaway(coll=None):
    """Build the Thames Citadel section into `coll`."""
    if coll is None:
        coll = coords.get_or_create_collection(COLL_NAME, clear=True)
    k = PlateKit(coll, "Ch12", seed=1710)
    _shell(k)
    _roofline(k)
    _nave(k)
    _exhibition(k)
    _crypt(k)
    _ludgate_hill(k)
    k.finish()
    ak.add_elevator_shaft(coll, "Ch12", z_top=2.95)
    return coll


if __name__ == "__main__":
    build_district_cutaway()
