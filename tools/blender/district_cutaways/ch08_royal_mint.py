"""District cutaway Ch 08: the Royal Mint on Tower Hill.

  - Z =  0.0  the coining hall: blanks tumbled bright, a lever press, the great fly press under the driving shaft,
    a beam press on its own steam cylinder, the inspection band, weighing automata, tellers, bagging and the guard.
  - Z = -3.4  the rolling and cutting mill: hot bar going through three stands and onto the coiler, blank cutter,
    annealing furnace, edge-marking machine, reducing pantograph, die sinker and scissel going back to be melted.
  - Z = -6.8  the melting and assay house: old plate and crucibles, pots lifted glowing out of the floor furnaces,
    gold poured into moulds under the great hood, ingot strong room, muffle, balance, parting acid and ash sifters.
  - Roof: pediment with the giant sovereign, Royal Standard and the melting-house stacks smoking behind it.

Walls are rusticated Portland blocks on granite and the slabs are riveted plate girders studded with coins.
"""

from __future__ import annotations

import math
import os
import sys
from typing import List

_BLENDER_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import coords
from district_cutaways import _arch_kit as ak
from district_cutaways.ch07_observatory import InstrumentKit

GOLD, SILVER, STEEL = "#E2B548", "#B4BBBD", "#8C949A"
PORTLAND, GRANITE, GIRDER = "#D9D2C0", "#8B877F", "#4C5D6B"
GREEN, CRIMSON, BLUE, TEAL = "#3E6A54", "#94403A", "#40607F", "#3F7373"
HOT, RED_HOT = "#F2A33C", "ember"

QUEEN = [(-0.06, -0.70), (-0.14, -0.38), (-0.32, -0.36), (-0.38, -0.24), (-0.34, -0.16), (-0.40, -0.10), (-0.35, -0.04), (-0.48, 0.02), (-0.38, 0.16), (-0.38, 0.32),
         (-0.26, 0.50), (-0.02, 0.60), (0.22, 0.56), (0.38, 0.42), (0.54, 0.44), (0.66, 0.30), (0.60, 0.14), (0.44, 0.10), (0.34, -0.04), (0.26, -0.22), (0.32, -0.46), (0.46, -0.68), (0.16, -0.78)]


def _sovereign(k: InstrumentKit, x, y, z, r, metal=GOLD, relief="#B98A2F") -> None:
    """Coin with the Queen's head, facing the viewer."""
    k.cyl(metal, x, y, z, r, r, r * 0.22 + 0.02, segs=32, axis="Y")
    front = y - r * 0.11 - 0.012
    k.ring(relief, (x, front, z), r * 0.88, r * 0.045, segs=32, tube=4)
    k.plate(relief, QUEEN, front, 0.03, at=(x, z), s=r * 0.92)


def _coins(k: InstrumentKit, x, y, z, n: int, r=0.055, mat=GOLD) -> None:
    """Column of `n` coins."""
    k.cyl(mat, x, y, z + n * 0.011, r, r, n * 0.022, segs=12)


def _coin_pyramid(k: InstrumentKit, x, y, z, side=4, r=0.055, mat=GOLD) -> None:
    for i in range(side):
        for j in range(side):
            rise = min(i, j, side - 1 - i, side - 1 - j)
            _coins(k, x + (i - (side - 1) / 2) * r * 2.1, y + (j - (side - 1) / 2) * r * 2.1, z, 4 + 5 * rise, r, mat)


def _ingots(k: InstrumentKit, x, y, z, across=4, rows=4, mat=GOLD, w=0.30, d=0.22, h=0.12) -> None:
    """Stack of ingots, one fewer in each row."""
    for j in range(rows):
        for i in range(max(1, across - j)):
            k.box(mat, x + (i - (across - j - 1) / 2) * w * 1.06, y, z + h * (j + 0.5), w, d, h * 0.94, bevel=0.018)


def _money_bag(k: InstrumentKit, x, y, z, s=1.0) -> None:
    k.lathe("linen", x, y, z, [(0.12 * s, 0), (0.17 * s, 0.07 * s), (0.15 * s, 0.20 * s), (0.055 * s, 0.29 * s), (0.10 * s, 0.38 * s)], segs=12)
    k.ring("madder", (x, y, z + 0.29 * s), 0.06 * s, 0.022 * s, normal=(0, 0, 1), segs=12, tube=4)


def _guard(k: InstrumentKit, x, y, z, face=270.0, s=1.0) -> None:
    """Sentry of the Foot Guards with shouldered rifle."""
    k.worker(x, y, z, face=face, coat="#B23C32", legs="#2E3440", hat="none", s=s)
    at = k._place(x, y, z, face, s)
    k.ball("coal", *at(0.0, 0, 1.36), 0.135 * s, sz=1.35)
    k.beam("cream", at(0.115, 0.10, 1.00), at(0.115, -0.10, 0.62), 0.05 * s, 0.02 * s)
    k.beam("umber", at(0.12, -0.20, 0.55), at(0.05, -0.20, 1.25), 0.05 * s)
    k.beam(STEEL, at(0.05, -0.20, 1.20), at(0.00, -0.20, 1.72), 0.032 * s)


def _floor_plates(k: InstrumentKit, z, tones, w, d) -> None:
    nx, ny = math.ceil(10.55 / w), math.ceil(4.34 / d)
    for i in range(nx):
        for j in range(ny):
            x0, y0 = -5.15 + w * i, -2.14 + d * j
            x1, y1 = min(5.4, x0 + w), min(2.2, y0 + d)
            k.box(tones[(i + j) % len(tones)], (x0 + x1) / 2, (y0 + y1) / 2, z + 0.002, x1 - x0, y1 - y0, 0.006)


def _label(k: InstrumentKit, text, x, y, z, w, h, size) -> None:
    """Cream enamel plate with black lettering."""
    k.box("umber", x, y, z, w + 0.10, 0.04, h + 0.10)
    k.box("paper", x, y - 0.025, z, w, 0.02, h)
    k.text(text, x, y - 0.04, z, size=size, mat="coal", depth=0.003)


# ---- building -----------------------------------------------------------------------------------------------------
def _shell(k: InstrumentKit) -> None:
    for zf, body in ((0.0, "crypt"), (-3.4, "redbrick"), (-6.8, "crypt")):
        k.box(body, 0.36, 0.13, zf - 0.18, 11.02, 4.66, 0.34)
        k.box(body, -5.51, 0.92, zf - 0.18, 0.72, 3.08, 0.34)
        k.box("#6A6A66", -5.51, 0.92, zf + 0.0, 0.72, 3.08, 0.02)
        # Plate girder with flanges and a medal over every rivet group
        k.box(GIRDER, 0.36, -2.23, zf - 0.18, 11.06, 0.10, 0.30)
        for dz in (-0.015, -0.345):
            k.box("#647786", 0.36, -2.26, zf + dz, 11.10, 0.18, 0.055)
        for i in range(12):
            cx = -4.90 + 0.96 * i
            k.cyl(GOLD if i % 2 == 0 else SILVER, cx, -2.30, zf - 0.18, 0.095, 0.095, 0.05, segs=16, axis="Y")
            if i < 11:
                for f in (0.34, 0.66):
                    k.cyl("#8296A5", cx + 0.96 * f, -2.29, zf - 0.18, 0.035, 0.030, 0.04, segs=8, axis="Y")
    k.box(GRANITE, -5.75, -1.25, -6.98, 1.2, 1.24, 0.36)
    k.box(GRANITE, 0.0, 0.10, -7.25, 12.2, 5.0, 0.18, bevel=0.02)

    k.box(GRANITE, 0, 2.34, -1.9, 11.7, 0.24, 9.8)
    # Rusticated end walls; the front left corner stays open for the lift
    for x, y0, y1 in ((5.63, -2.24, 2.46), (-5.63, -0.60, 2.46)):
        n = 18
        for i in range(n):
            h = (2.98 + 6.8) / n
            stone = GRANITE if i < 6 else PORTLAND
            joints = [y0] + [y0 + (y1 - y0) * f for f in ((0.30, 0.62) if i % 2 else (0.18, 0.46, 0.78))] + [y1]
            for a, b in zip(joints, joints[1:]):
                k.box(stone, x, (a + b) / 2, -6.8 + h * (i + 0.5), 0.46 if i % 2 else 0.50, b - a, h, bevel=0.035)


def _roof(k: InstrumentKit) -> None:
    z = 2.98
    k.box("lead", 0.36, 0.13, z + 0.08, 11.1, 4.7, 0.16)
    k.box("lead", -5.51, 0.92, z + 0.08, 0.76, 3.12, 0.16)
    # Entablature with the name cut in the frieze
    k.box(PORTLAND, 0.36, -2.18, z + 0.24, 11.1, 0.26, 0.48)
    k.box("#C7BEA8", 0.36, -2.26, z + 0.06, 11.14, 0.22, 0.10)
    k.box("#C7BEA8", 0.36, -2.30, z + 0.52, 11.30, 0.38, 0.10)
    for i in range(28):
        if not 7 < i < 20:
            k.box(PORTLAND, -4.95 + 0.39 * i, -2.34, z + 0.40, 0.17, 0.12, 0.11)
    k.text("ROYAL MINT", 0.36, -2.325, z + 0.27, size=0.40, mat="coal", depth=0.003)
    for x in (-4.45, 4.95):
        k.text("1851" if x > 0 else "V R", x, -2.325, z + 0.22, size=0.24, mat="coal", depth=0.003)

    zp = z + 0.57
    _pediment(k, 0.36, zp)
    # Parapets with roundels and urns that are piles of coin
    for x0, x1 in ((-5.10, -2.55), (3.27, 5.85)):
        xc, w = (x0 + x1) / 2, x1 - x0
        k.box(PORTLAND, xc, -2.16, zp + 0.20, w, 0.16, 0.40)
        k.box("#C7BEA8", xc, -2.16, zp + 0.43, w + 0.08, 0.24, 0.08)
        for i in range(3):
            k.cyl("#B9AF98", xc + (i - 1) * w * 0.30, -2.26, zp + 0.20, 0.13, 0.13, 0.05, segs=18, axis="Y")
        for x in (x0 + 0.16, x1 - 0.16):
            k.box(PORTLAND, x, -2.16, zp + 0.24, 0.32, 0.32, 0.48, bevel=0.02)
            for j, r in enumerate((0.15, 0.12, 0.09)):
                k.cyl(GOLD, x, -2.16, zp + 0.54 + 0.10 * j, r, r, 0.09, segs=16)
    # Low slate roofs with their lanterns, and the melting-house stacks behind
    for x0, x1 in ((-5.1, -2.2), (2.9, 5.85)):
        hw = (x1 - x0) / 2
        k.plate("slate", [(-hw, 0), (hw, 0), (hw - 0.35, 0.52), (0.35 - hw, 0.52)], 0.0, 3.4, at=((x0 + x1) / 2, zp - 0.02))
        k.box("glass", (x0 + x1) / 2, -0.2, zp + 0.58, hw * 0.9, 1.0, 0.20), k.box(GIRDER, (x0 + x1) / 2, -0.2, zp + 0.71, hw, 1.12, 0.07)
    for x, y, h, r, mat in ((-4.45, 1.90, 1.14, 0.27, "redbrick"), (-3.15, 1.95, 0.92, 0.24, "sandstone"), (3.75, 1.95, 0.92, 0.24, "sandstone"), (5.00, 1.90, 1.14, 0.27, "redbrick")):
        k.lathe(mat, x, y, zp - 0.1, [(r, 0), (r * 0.78, h * 0.86), (r * 1.05, h * 0.90), (r * 1.05, h * 0.97), (r * 0.80, h)], segs=16)
        for f in (0.35, 0.62):
            k.cyl("limestone", x, y, zp - 0.1 + h * f, r * (1.03 - 0.24 * f), r * (1.03 - 0.24 * f), 0.05, segs=16)
        k.smoke(x, y, zp - 0.1 + h, s=0.28 if h > 1.0 else 0.22, puffs=5, drift=(1.0, 0.1), mat="darksmoke")


def _pediment(k: InstrumentKit, x, z) -> None:
    hw, h = 2.75, 1.05
    k.plate(PORTLAND, [(-hw, 0), (hw, 0), (0, h)], 0.0, 4.0, at=(x, z))
    k.plate("slate", [(-hw - 0.02, 0.02), (0, h + 0.03), (hw + 0.02, 0.02), (0, h - 0.05)], 0.3, 4.1, at=(x, z + 0.02))
    for s in (-1, 1):
        k.beam("#C7BEA8", (x + s * (hw + 0.10), -2.12, z + 0.02), (x, -2.12, z + h + 0.06), 0.46, 0.13)
    _sovereign(k, x, -2.04, z + 0.42, 0.36)
    # Laurel either side of the coin
    for s in (-1, 1):
        for i in range(6):
            t = i / 5
            lx, lz = x + s * (0.52 + 0.92 * t), z + 0.13 + 0.10 * math.sin(t * math.pi) + 0.02
            k.ball("moss", lx, -2.06, lz + 0.055, 0.085, sx=1.25, sy=0.5, sz=0.55, detail=1, smooth=False)
            if i < 4:
                k.ball("moss", lx + s * 0.03, -2.06, lz + 0.15, 0.075, sx=0.8, sy=0.5, sz=0.8, detail=1, smooth=False)
    k.box("#C7BEA8", x, -1.9, z + h + 0.10, 0.34, 0.40, 0.20)
    # Royal Standard
    k.rod("cream", (x, -1.9, z + h + 0.15), (x, -1.9, z + h + 0.62), 0.028, 0.020)
    zf = z + h + 0.40
    for i, (dx, dz, m) in enumerate(((0, 1, CRIMSON), (1, 1, GOLD), (0, 0, BLUE), (1, 0, CRIMSON))):
        a, b = 0.03 + 0.31 * dx, 0.03 + 0.31 * (dx + 1)
        lo, hi = zf - 0.20 + 0.20 * dz, zf + 0.20 * dz
        k.sheet(m, (x + a, -1.9 + 0.05 * dx, lo), (x + b, -1.9 + 0.05 - 0.1 * dx, lo - 0.02), (x + b, -1.9 + 0.05 - 0.1 * dx, hi - 0.02), (x + a, -1.9 + 0.05 * dx, hi), nx=2, nz=1)


# ---- Z = 0: the coining hall ----------------------------------------------------------------------------------------
def _arched_light(k: InstrumentKit, x, z, w, h) -> None:
    """Round-headed iron factory window on the back wall."""
    k.box("glass", x, 2.18, z + h / 2, w, 0.05, h)
    k.cyl("glass", x, 2.18, z + h, w / 2, w / 2, 0.05, segs=24, axis="Y")
    ak.add_arch_ring(k.bm(PORTLAND), x, 2.14, z + h, w / 2, w / 2, 0.13, 0.12, segs=14)
    for s in (-1, 1):
        k.box(PORTLAND, x + s * (w / 2 + 0.065), 2.14, z + h / 2, 0.13, 0.12, h)
    k.box(PORTLAND, x, 2.10, z - 0.05, w + 0.36, 0.20, 0.10)
    for i in (-1, 1):
        k.box(GIRDER, x + i * w / 6, 2.14, z + h * 0.62, 0.045, 0.04, h * 1.24)
    for i in range(3):
        k.box(GIRDER, x, 2.14, z + h * (i + 0.5) / 2, w, 0.04, 0.045)


def _tumbling_drum(k: InstrumentKit, x, y, z) -> None:
    """Blanks rattled bright with sawdust in an eight-sided barrel."""
    for s in (-1, 1):
        k.plate("iron", [(-0.30, 0), (0.30, 0), (0.10, 0.95), (-0.10, 0.95)], y, 0.10, at=(x + s * 0.62, z))
        k.beam("iron", (x + s * 0.62, y - 0.34, z), (x + s * 0.62, y, z + 0.92), 0.10)
    k.cyl("oak", x, y, z + 0.95, 0.46, 0.46, 1.04, segs=8, axis="X", rot=(math.pi / 8, 0, 0))
    for dx in (-0.42, 0.0, 0.42):
        k.cyl("copper", x + dx, y, z + 0.95, 0.485, 0.485, 0.09, segs=8, axis="X", rot=(math.pi / 8, 0, 0))
    k.box("umber", x + 0.21, y - 0.44, z + 0.95, 0.26, 0.05, 0.26)
    k.cyl("iron", x, y, z + 0.95, 0.06, 0.06, 1.62, segs=10, axis="X")
    k.cyl("timber", x + 0.78, y, z + 0.95, 0.24, 0.24, 0.12, segs=20, axis="X")
    k.box("copper", x, y - 0.36, z + 0.14, 1.00, 0.42, 0.28, bevel=0.02)
    k.heap(GOLD, x, y - 0.36, z + 0.26, r=0.34, h=0.12, n=18)
    k.worker(x - 1.02, y - 0.35, z, face=20, pose="work", coat="slateblue", apron="linen", hat="cap")


def _lever_press(k: InstrumentKit, x, y, z) -> None:
    """Uhlhorn's knuckle-lever press: hollow cast frame, crank and heavy flywheel."""
    k.box("limestone", x, y, z + 0.08, 1.04, 0.86, 0.16, bevel=0.02)
    k.plate(CRIMSON, [(-0.40, 0), (0.40, 0), (0.40, 0.95), (0.28, 1.25), (0, 1.36), (-0.28, 1.25), (-0.40, 0.95)], y, 0.52, at=(x, z + 0.16))
    k.box("coal", x + 0.02, y - 0.27, z + 0.80, 0.44, 0.02, 0.50)
    k.box(STEEL, x + 0.02, y - 0.30, z + 0.64, 0.24, 0.10, 0.18), k.box(STEEL, x + 0.02, y - 0.30, z + 0.94, 0.20, 0.10, 0.22)
    k.cyl(GOLD, x + 0.02, y - 0.32, z + 0.765, 0.085, 0.085, 0.05, segs=14)
    k.cyl("brass", x + 0.02, y - 0.30, z + 1.30, 0.13, 0.13, 0.10, segs=18, axis="Y")
    k.wheel("iron", x - 0.52, y + 0.02, z + 1.02, 0.52, t=0.12, spokes=6, rim=0.20)
    k.rod(STEEL, (x - 0.52, y - 0.12, z + 1.02), (x, y - 0.30, z + 1.30), 0.045)
    k.rod("brass", (x + 0.34, y - 0.34, z + 0.86), (x + 0.34, y - 0.34, z + 1.40), 0.055)
    k.box("oak", x + 0.12, y - 0.56, z + 0.32, 0.56, 0.34, 0.30, bevel=0.01), k.heap(GOLD, x + 0.12, y - 0.56, z + 0.44, r=0.20, h=0.14, n=12)
    k.beam(GOLD, (x + 0.04, y - 0.34, z + 0.70), (x + 0.10, y - 0.52, z + 0.52), 0.10, 0.03)


def _great_fly_press(k: InstrumentKit, x, y, z) -> None:
    k.box("limestone", x, y, z + 0.10, 1.70, 1.00, 0.20, bevel=0.025)
    for s in (-1, 1):
        k.plate(GREEN, [(-0.24, 0), (0.24, 0), (0.17, 0.30), (0.17, 1.15), (-0.17, 1.15), (-0.17, 0.30)], y, 0.60, at=(x + s * 0.52, z + 0.20))
        k.box("brass", x + s * 0.52, y - 0.32, z + 0.86, 0.12, 0.03, 0.62)
    k.plate(GREEN, [(-0.80, 0), (0.80, 0), (0.80, 0.22), (0.46, 0.50), (-0.46, 0.50), (-0.80, 0.22)], y, 0.68, at=(x, z + 1.28))
    k.box("paper", x, y - 0.355, z + 1.46, 0.74, 0.03, 0.26), k.text("No. 1", x, y - 0.375, z + 1.46, size=0.24, mat="coal", depth=0.003)
    # Screw, ram and dies
    k.cyl("brass", x, y, z + 1.84, 0.20, 0.20, 0.12, segs=20)
    k.cyl(STEEL, x, y, z + 1.55, 0.11, 0.11, 1.00, segs=16)
    k.box(STEEL, x, y - 0.04, z + 1.12, 0.38, 0.40, 0.20, bevel=0.02), k.box("brass", x, y - 0.04, z + 0.97, 0.22, 0.24, 0.12)
    k.box("iron", x, y - 0.04, z + 0.42, 0.62, 0.60, 0.44, bevel=0.02), k.cyl(STEEL, x, y - 0.10, z + 0.70, 0.17, 0.17, 0.14, segs=18)
    k.cyl(GOLD, x, y - 0.10, z + 0.79, 0.11, 0.11, 0.05, segs=18)
    # Fly arm with its leaded ends
    ax, ay = 1.46, 0.50
    k.beam("iron", (x - ax, y + ay, z + 2.00), (x + ax, y - ay, z + 2.00), 0.16, 0.13)
    for s in (-1, 1):
        k.ball("vermilion", x + s * ax, y - s * ay, z + 1.98, 0.225, detail=2)
        k.cyl("brass", x + s * ax, y - s * ay, z + 1.98, 0.235, 0.235, 0.06, segs=20)
    k.worker(x + 0.98, y - 0.42, z, face=165, pose="work", coat="umber", apron="linen", hat="cap")


def _beam_press(k: InstrumentKit, x, y, z) -> None:
    """Direct-acting press: a steam cylinder rocks the beam that drives the die."""
    k.box("limestone", x, y, z + 0.08, 1.66, 0.80, 0.16, bevel=0.02)
    for s in (-1, 1):
        k.beam(BLUE, (x + s * 0.30, y, z + 0.16), (x, y, z + 1.52), 0.18, 0.16)
    k.box(BLUE, x, y, z + 0.80, 0.42, 0.14, 0.12)
    k.beam(BLUE, (x - 0.76, y - 0.06, z + 1.42), (x + 0.74, y - 0.06, z + 1.68), 0.14, 0.20)
    k.cyl("brass", x, y - 0.14, z + 1.55, 0.15, 0.15, 0.16, segs=18, axis="Y")
    # Ram on the left
    k.box("iron", x - 0.70, y, z + 0.42, 0.44, 0.50, 0.52, bevel=0.02)
    k.rod(STEEL, (x - 0.70, y - 0.06, z + 1.40), (x - 0.70, y - 0.06, z + 0.96), 0.075)
    k.box("brass", x - 0.70, y - 0.06, z + 0.88, 0.24, 0.24, 0.18), k.cyl(GOLD, x - 0.70, y - 0.10, z + 0.72, 0.10, 0.10, 0.06, segs=14)
    # Steam cylinder on the right
    k.cyl(BLUE, x + 0.66, y, z + 0.56, 0.21, 0.21, 0.80, segs=20)
    for dz in (0.20, 0.56, 0.94):
        k.cyl("brass", x + 0.66, y, z + dz, 0.245, 0.245, 0.08, segs=20)
    k.rod(STEEL, (x + 0.66, y - 0.02, z + 0.96), (x + 0.68, y - 0.06, z + 1.66), 0.045)
    k.tube("copper", [(x + 0.88, y + 0.10, z + 0.40), (x + 1.04, y + 0.30, z + 0.40), (x + 1.04, 2.10, z + 0.40), (x + 1.04, 2.10, z + 2.9)], 0.07, segs=10)
    k.gauge(x + 1.04, 1.98, z + 1.50, r=0.16)
    k.smoke(x + 0.90, y + 0.05, z + 1.02, s=0.24, puffs=4, mat="steam")


def _inspection_band(k: InstrumentKit, x, y, z) -> None:
    """Travelling band where overlookers turn every coin."""
    w = 1.72
    k.box("oak", x, y, z + 0.58, w, 0.62, 0.10)
    for s in (-1, 1):
        k.box("oak", x + s * (w / 2 - 0.10), y, z + 0.27, 0.12, 0.54, 0.54)
        k.cyl("brass", x + s * w / 2, y, z + 0.66, 0.10, 0.10, 0.66, segs=14, axis="Y")
    k.box("cream", x, y, z + 0.745, w, 0.50, 0.03)
    for i in range(9):
        for j in range(3):
            k.cyl(GOLD if (i * 3 + j) % 7 else SILVER, x - 0.76 + 0.19 * i, y - 0.15 + 0.15 * j, z + 0.77, 0.058, 0.058, 0.03, segs=12)
    for dx, coat in ((-0.52, "plum"), (0.04, "teal"), (0.60, "rose")):
        k.worker(x + dx, y + 0.52, z, face=270, pose="work", coat=coat, skirt=True, hat="bonnet", apron="cream")


def _weighing_automata(k: InstrumentKit, x, y, z) -> None:
    """Three of Cotton's balances sorting light, true and heavy pieces into drawers."""
    k.box("mahogany", x, y, z + 0.24, 1.66, 0.56, 0.48, bevel=0.015)
    for i, dx in enumerate((-0.54, 0.0, 0.54)):
        cx = x + dx
        for j in (-1, 1):
            k.box("oak", cx + j * 0.115, y - 0.30, z + 0.24, 0.19, 0.05, 0.30)
            k.cyl(GOLD if j < 0 else SILVER, cx + j * 0.115, y - 0.335, z + 0.24, 0.05, 0.05, 0.04, segs=10, axis="Y")
        k.box("brass", cx, y, z + 0.51, 0.42, 0.40, 0.06)
        for sx in (-1, 1):
            k.cyl("brass", cx + sx * 0.16, y, z + 0.72, 0.030, 0.030, 0.40, segs=8)
        k.box("brass", cx, y, z + 0.93, 0.42, 0.30, 0.06)
        k.beam(STEEL, (cx - 0.15, y - 0.08, z + 0.80 + 0.03 * (i - 1)), (cx + 0.15, y - 0.08, z + 0.80 - 0.03 * (i - 1)), 0.05)
        k.cyl(GOLD, cx, y, z + 1.06, 0.065, 0.065, 0.22, segs=12)
        k.cyl("brass", cx + 0.14, y - 0.08, z + 0.60, 0.075, 0.055, 0.05, segs=12)
    k.worker(x + 1.10, y + 0.04, z, face=185, pose="work", coat="charcoal", hat="topper")


def _tellers(k: InstrumentKit, x, y, z) -> None:
    k.box("mahogany", x, y, z + 0.50, 1.50, 0.80, 0.10, bevel=0.015)
    k.box("#4E7D63", x, y, z + 0.56, 1.38, 0.68, 0.02)
    for s in (-1, 1):
        k.box("mahogany", x + s * 0.62, y, z + 0.23, 0.12, 0.62, 0.46)
    _coin_pyramid(k, x - 0.36, y + 0.02, z + 0.57, side=5, r=0.056)
    _coin_pyramid(k, x + 0.22, y + 0.12, z + 0.57, side=3, r=0.056, mat=SILVER)
    for i in range(5):
        _coins(k, x + 0.12 + 0.13 * i, y - 0.22, z + 0.57, 3 + 2 * i)
    k.box("paper", x + 0.56, y + 0.12, z + 0.58, 0.24, 0.30, 0.03, rot=(0, 0, 0.2))
    k.box("oak", x - 0.98, y + 0.08, z + 0.21, 0.30, 0.30, 0.42)
    k.worker(x - 0.98, y + 0.08, z, face=0, pose="sit", coat="umber", hat="none")
    k.worker(x + 1.02, y + 0.10, z, face=180, pose="work", coat="indigo", hat="bowler", holds="paper")


def _bag_scale(k: InstrumentKit, x, y, z) -> None:
    """Beam scale hung from a tripod: a bag of a thousand against the standard weights."""
    top = z + 1.18
    for a in (90, 210, 330):
        k.beam("oak", (x + 0.34 * math.cos(math.radians(a)), y + 0.32 * math.sin(math.radians(a)), z), (x, y, top), 0.07)
    k.beam("brass", (x - 0.60, y - 0.06, top - 0.10), (x + 0.60, y - 0.06, top - 0.18), 0.06, 0.09)
    k.cyl("brass", x, y - 0.08, top - 0.14, 0.09, 0.09, 0.10, segs=14, axis="Y")
    for s, zz in ((-1, top - 0.10), (1, top - 0.18)):
        px = x + s * 0.58
        for d in (-0.18, 0.18):
            k.beam("umber", (px, y - 0.06, zz), (px + d, y - 0.06, zz - 0.62), 0.022)
        k.cyl("brass", px, y - 0.06, zz - 0.64, 0.25, 0.20, 0.06, segs=20)
        if s < 0:
            _money_bag(k, px, y - 0.06, zz - 0.61, s=1.1)
        else:
            for j, r in enumerate((0.13, 0.10, 0.07)):
                k.cyl("iron", px, y - 0.06, zz - 0.56 + 0.10 * j, r, r, 0.09, segs=14)
    for dx, dy in ((-0.24, -0.46), (0.06, -0.50), (0.34, -0.44)):
        _money_bag(k, x + dx, y + dy, z, s=1.0)
    k.worker(x - 1.02, y + 0.22, z, face=345, pose="work", coat="moss", hat="cap", apron="linen")


def _treasure_trolley(k: InstrumentKit, x, y, z) -> None:
    k.box("iron", x, y, z + 0.22, 1.30, 0.66, 0.08)
    for sx in (-0.46, 0.46):
        k.wheel("iron", x + sx, y - 0.36, z + 0.13, 0.13, t=0.06, spokes=4)
    # One chest shut and strapped, one open and full
    k.box("mahogany", x - 0.34, y, z + 0.46, 0.54, 0.50, 0.40), k.cyl("mahogany", x - 0.34, y, z + 0.66, 0.25, 0.25, 0.54, segs=16, axis="X")
    for dx in (-0.20, 0.20):
        k.box("iron", x - 0.34 + dx, y - 0.01, z + 0.46, 0.07, 0.53, 0.42), k.cyl("iron", x - 0.34 + dx, y, z + 0.66, 0.265, 0.265, 0.07, segs=16, axis="X")
    k.box("brass", x - 0.34, y - 0.27, z + 0.58, 0.13, 0.04, 0.15)
    k.box("mahogany", x + 0.34, y, z + 0.42, 0.56, 0.50, 0.32)
    for dx in (-0.21, 0.21):
        k.box("iron", x + 0.34 + dx, y - 0.01, z + 0.42, 0.07, 0.53, 0.34)
    k.heap(GOLD, x + 0.34, y, z + 0.56, r=0.25, h=0.18, n=22)
    k.box("mahogany", x + 0.34, y + 0.30, z + 0.74, 0.56, 0.08, 0.42, rot=(-0.25, 0, 0))
    _guard(k, x - 1.02, y - 0.05, z, face=285)
    k.worker(x + 1.02, y + 0.06, z, face=180, pose="push", coat="umber", hat="cap")


def _coining_hall(k: InstrumentKit, z=0.0) -> None:
    _floor_plates(k, z, ("#77797A", "#8A8C8A"), 1.32, 1.085)
    k.box("#D6DAD0", 0, 2.21, z + 1.5, 10.9, 0.04, 3.0)
    k.box("#8C4238", 0, 2.17, z + 0.42, 10.9, 0.06, 0.84), k.box("#2F4C55", 0, 2.14, z + 0.88, 10.9, 0.09, 0.09)
    for x in (-4.72, -2.36, 2.56, 5.02):
        _arched_light(k, x, z + 1.02, 0.66 if x < 5 else 0.56, 0.52)
    _tumbling_drum(k, -3.72, 1.15, z)
    _lever_press(k, -1.62, 1.15, z)
    _great_fly_press(k, 0.0, 1.20, z)
    _beam_press(k, 1.92, 1.15, z)
    _inspection_band(k, 3.98, 1.02, z)
    _weighing_automata(k, 3.62, -0.95, z)
    _tellers(k, 1.20, -0.95, z)
    _bag_scale(k, -1.20, -0.88, z)
    _treasure_trolley(k, -3.60, -0.95, z)
    # Pattern pieces framed over the overlookers' heads
    k.box("mahogany", 3.80, 2.14, z + 1.64, 1.62, 0.06, 0.58), k.box("#2F4C55", 3.80, 2.10, z + 1.64, 1.50, 0.03, 0.46)
    for i in range(4):
        k.cyl(GOLD if i % 2 == 0 else SILVER, 3.23 + 0.38 * i, 2.07, z + 1.64, 0.15, 0.15, 0.04, segs=22, axis="Y")
    # Driving shaft with pulleys and belts
    k.cyl(STEEL, 0.0, 1.95, z + 2.02, 0.07, 0.07, 10.6, segs=12, axis="X")
    for x, dy, dz, r in ((-2.94, 1.15, 0.95, 0.24), (-2.14, 1.20, 1.02, 0.26)):
        k.cyl("timber", x, 1.95, z + 2.02, 0.26, 0.26, 0.16, segs=20, axis="X")
        for s in (-1, 1):
            k.beam("umber", (x, 1.95 + s * 0.26, z + 2.02), (x, dy + s * r, z + dz), 0.13, 0.025)
    for x in (-4.8, -0.9, 0.9, 3.1, 5.0):
        k.box("iron", x, 1.98, z + 2.45, 0.12, 0.14, 0.86), k.box("iron", x, 1.95, z + 2.02, 0.20, 0.20, 0.20, bevel=0.02)
    for x in (-4.3, -1.9, 2.4, 4.5):
        k.lantern(x, -0.4, z + 3.0, 0.52)


# ---- Z = -3.4: the rolling and cutting mill ----------------------------------------------------------------------------
STRIP_Z = 0.80


def _roll_stand(k: InstrumentKit, x, y, z, w, h, mat, gap) -> None:
    """Two-high mill seen from the end of its rolls, so the metal can be watched getting thinner."""
    r, zc = w * 0.25, z + STRIP_Z
    for dy in (0.34, -0.30):
        lo, hi = zc - z - 2 * r - 0.02, zc - z + 2 * r + 0.02
        for s in (-1, 1):
            k.box(mat, x + s * w * 0.40, y + dy, z + h / 2, w * 0.22, 0.20, h)
        k.box(mat, x, y + dy, z + lo / 2, w, 0.22, lo)
        k.plate(mat, [(-w / 2, 0), (w / 2, 0), (w * 0.40, h - hi), (-w * 0.40, h - hi)], y + dy, 0.22, at=(x, z + hi))
    for s in (-1, 1):
        k.cyl(STEEL, x, y - 0.02, zc + s * (r + gap / 2), r, r, 1.00, segs=24, axis="Y")
        k.cyl("brass", x, y - 0.55, zc + s * (r + gap / 2), r * 0.42, r * 0.42, 0.10, segs=14, axis="Y")
    for dy in (0.34, -0.30):
        k.cyl("brass", x, y + dy, z + h + 0.10, 0.055, 0.055, 0.22, segs=10)
        k.cyl("brass", x, y + dy, z + h + 0.16, w * 0.22, w * 0.22, 0.06, segs=12)
    k.box("limestone", x, y, z + 0.05, w + 0.20, 1.06, 0.10)


def _rolling_train(k: InstrumentKit, y, z) -> None:
    zc = z + STRIP_Z
    k.gear("iron", -2.98, 1.98, z + 1.08, 0.92, t=0.12, teeth=30, spokes=8)
    k.gear("brass", -1.62, 1.98, z + 0.92, 0.36, t=0.12, teeth=12, spokes=5)
    stands = ((-3.92, 0.92, 1.56, CRIMSON, 0.17), (-2.42, 0.78, 1.42, GREEN, 0.10), (-1.12, 0.66, 1.30, BLUE, 0.05))
    for x, w, h, mat, gap in stands:
        _roll_stand(k, x, y, z, w, h, mat, gap)
    for x0, x1, t, mat in ((-5.10, -3.92, 0.24, RED_HOT), (-3.92, -2.42, 0.15, HOT), (-2.42, -1.12, 0.08, GOLD), (-1.12, -0.16, 0.05, GOLD)):
        k.box(mat, (x0 + x1) / 2, y - 0.04, zc, x1 - x0, 0.50, t)
    # Roller tables between the stands
    for x in (-4.95, -4.62, -3.16, -1.78):
        k.cyl(STEEL, x, y - 0.04, zc - 0.19, 0.07, 0.07, 0.62, segs=12, axis="Y")
        k.box("iron", x, y - 0.30, z + 0.28, 0.10, 0.10, 0.56)
    # Coiler
    k.cyl(GOLD, -0.16, y - 0.04, zc + 0.24, 0.29, 0.29, 0.50, segs=28, axis="Y")
    k.ring("#B98A2F", (-0.16, y - 0.30, zc + 0.24), 0.18, 0.018, segs=24, tube=4), k.cyl("coal", -0.16, y - 0.30, zc + 0.24, 0.09, 0.09, 0.04, segs=14, axis="Y")
    for s in (-1, 1):
        k.beam("iron", (-0.16 + s * 0.26, y - 0.32, z), (-0.16, y - 0.32, zc + 0.24), 0.08)
    k.worker(-4.92, y - 0.74, z, face=30, pose="push", coat="madder", hat="cap", apron="umber")
    k.rod("iron", (-4.52, y - 0.62, z + 0.92), (-3.98, y - 0.44, z + 0.86), 0.028)
    k.worker(-1.74, y - 0.66, z, face=80, pose="work", coat="slateblue", hat="bowler", apron="linen")


def _blank_cutter(k: InstrumentKit, x, y, z) -> None:
    k.box("limestone", x, y, z + 0.06, 1.10, 0.80, 0.12)
    for s in (-1, 1):
        k.box(TEAL, x + s * 0.34, y, z + 0.80, 0.20, 0.50, 1.40)
    k.plate(TEAL, [(-0.50, 0), (0.50, 0), (0.38, 0.34), (-0.38, 0.34)], y, 0.54, at=(x, z + 1.40))
    k.box("iron", x, y, z + 0.52, 0.86, 0.56, 0.22, bevel=0.015)
    for dx in (-0.12, 0.12):
        k.cyl(STEEL, x + dx, y - 0.06, z + 1.02, 0.065, 0.065, 0.66, segs=12)
    k.box("brass", x, y - 0.04, z + 1.18, 0.46, 0.34, 0.20)
    k.wheel("iron", x + 0.10, y - 0.36, z + 1.56, 0.42, t=0.10, spokes=6, rim=0.20), k.cyl("brass", x + 0.10, y - 0.42, z + 1.56, 0.10, 0.10, 0.10, segs=14, axis="Y")
    # Strip going in whole and coming out as lace
    k.box(GOLD, x, y - 0.16, z + 0.66, 2.10, 0.36, 0.04)
    for i in range(6):
        for dy in (-0.25, -0.08):
            k.cyl("coal", x + 0.26 + 0.14 * i, y + dy, z + 0.683, 0.052, 0.052, 0.012, segs=12)
    k.vat(x, y - 0.52, z, r=0.25, h=0.26, body="copper", fill=GOLD)
    k.heap(GOLD, x, y - 0.52, z + 0.24, r=0.20, h=0.12, n=14)
    k.worker(x + 0.98, y - 0.46, z, face=165, pose="work", coat="moss", hat="cap", apron="linen")


def _annealing_furnace(k: InstrumentKit, x, y, z) -> None:
    k.box("redbrick", x, y + 0.36, z + 0.92, 1.66, 1.20, 1.84, bevel=0.02)
    for dz in (0.06, 1.74):
        k.box("limestone", x, y + 0.34, z + dz, 1.78, 1.28, 0.12)
    for s in (-1, 1):
        k.box("iron", x + s * 0.72, y - 0.26, z + 0.92, 0.10, 0.06, 1.56)
    k.box("ember", x, y - 0.255, z + 0.62, 0.84, 0.03, 0.64), k.cyl("ember", x, y - 0.255, z + 0.94, 0.42, 0.42, 0.03, segs=24, axis="Y")
    k.cyl(HOT, x, y - 0.275, z + 0.84, 0.24, 0.24, 0.02, segs=20, axis="Y")
    ak.add_arch_ring(k.bm("limestone"), x, y - 0.28, z + 0.94, 0.42, 0.42, 0.15, 0.10, segs=12)
    # Tray of blanks drawn out on its rails
    for s in (-1, 1):
        k.box("iron", x + s * 0.26, y - 0.62, z + 0.05, 0.08, 1.00, 0.08)
    k.box("iron", x, y - 0.56, z + 0.26, 0.80, 0.54, 0.10)
    for sx in (-0.26, 0.26):
        k.cyl("iron", x + sx, y - 0.84, z + 0.14, 0.09, 0.09, 0.06, segs=12, axis="Y")
    for i in range(3):
        k.cyl("copper", x - 0.25 + 0.25 * i, y - 0.58, z + 0.42, 0.115, 0.115, 0.22, segs=14), k.cyl(HOT, x - 0.25 + 0.25 * i, y - 0.58, z + 0.535, 0.09, 0.09, 0.02, segs=14)
    k.worker(x - 1.16, y - 0.55, z, face=15, pose="push", coat="umber", hat="cap", apron="tan")
    k.rod("iron", (x - 0.68, y - 0.44, z + 0.90), (x - 0.10, y - 0.42, z + 0.52), 0.030)


def _edge_marker(k: InstrumentKit, x, y, z) -> None:
    """Rotating disc that rolls each blank against a rail and raises its edge."""
    k.lathe("iron", x, y, z, [(0.40, 0), (0.40, 0.08), (0.16, 0.16), (0.14, 0.44), (0.30, 0.52)], segs=16)
    k.cyl(GREEN, x, y, z + 0.57, 0.62, 0.62, 0.10, segs=32)
    k.cyl(STEEL, x, y, z + 0.635, 0.46, 0.46, 0.04, segs=32)
    k.cyl("brass", x, y, z + 0.68, 0.16, 0.12, 0.10, segs=18)
    for i in range(10):
        a = math.radians(200 + 32 * i)
        k.cyl(GOLD, x + 0.54 * math.cos(a), y + 0.54 * math.sin(a), z + 0.665, 0.055, 0.055, 0.04, segs=12)
    # Brass tubes that feed the blanks
    for s in (-1, 1):
        k.cyl("brass", x + s * 0.34, y + 0.26, z + 0.86, 0.075, 0.075, 0.42, segs=14), k.cyl(GOLD, x + s * 0.34, y + 0.26, z + 1.09, 0.060, 0.060, 0.06, segs=14)
    k.wheel("mahogany", x + 0.74, y - 0.06, z + 0.40, 0.26, t=0.07, spokes=5, axis="X", rim=0.2)
    k.box("oak", x - 0.98, y - 0.16, z + 0.15, 0.46, 0.44, 0.30)
    k.heap(GOLD, x - 0.98, y - 0.16, z + 0.28, r=0.20, h=0.14, n=14)
    k.worker(x + 1.10, y + 0.12, z, face=185, pose="work", coat="indigo", hat="cap", apron="linen")


def _reducing_machine(k: InstrumentKit, x, y, z) -> None:
    """Pantograph lathe: the needle follows the sculptor's plaster while the cutter repeats it small in steel."""
    k.box("mahogany", x, y, z + 0.44, 1.66, 0.36, 0.12, bevel=0.015)
    for s in (-1, 1):
        k.beam("mahogany", (x + s * 0.70, y - 0.18, z), (x + s * 0.62, y, z + 0.40), 0.09), k.beam("mahogany", (x + s * 0.70, y + 0.20, z), (x + s * 0.62, y, z + 0.40), 0.09)
    k.wheel("iron", x + 0.10, y + 0.06, z + 0.21, 0.20, t=0.07, spokes=5)
    k.box("iron", x - 0.46, y + 0.08, z + 0.62, 0.16, 0.16, 0.26), k.box("iron", x + 0.50, y + 0.08, z + 0.62, 0.16, 0.16, 0.26)
    k.cyl("paper", x - 0.46, y - 0.02, z + 0.84, 0.35, 0.35, 0.07, segs=30, axis="Y"), k.ring("#CDBE9E", (x - 0.46, y - 0.06, z + 0.84), 0.315, 0.018, segs=30, tube=4)
    k.plate("#CDBE9E", QUEEN, y - 0.07, 0.04, at=(x - 0.46, z + 0.84), s=0.33)
    k.cyl(STEEL, x + 0.50, y - 0.02, z + 0.80, 0.13, 0.13, 0.10, segs=20, axis="Y"), k.plate("#5F686F", QUEEN, y - 0.08, 0.02, at=(x + 0.50, z + 0.80), s=0.11)
    k.beam("brass", (x - 0.62, y - 0.20, z + 0.72), (x + 0.86, y - 0.20, z + 0.84), 0.06, 0.07)
    k.box("brass", x + 0.84, y - 0.10, z + 0.66, 0.10, 0.10, 0.44)
    k.worker(x + 1.10, y - 0.10, z, face=180, pose="work", coat="plum", hat="none", apron="cream")


def _die_sinker(k: InstrumentKit, x, y, z) -> None:
    k.box("oak", x, y, z + 0.50, 1.36, 0.60, 0.10, bevel=0.015)
    for s in (-1, 1):
        k.box("oak", x + s * 0.56, y, z + 0.23, 0.14, 0.50, 0.46)
    # The engraver's block, water-globe lamp and rack of finished dies
    k.ball("umber", x - 0.30, y - 0.02, z + 0.62, 0.13, sz=0.8), k.cyl(STEEL, x - 0.30, y - 0.02, z + 0.76, 0.10, 0.10, 0.10, segs=16), k.cyl(GOLD, x - 0.30, y - 0.02, z + 0.815, 0.065, 0.065, 0.02, segs=14)
    k.cyl("brass", x + 0.06, y + 0.06, z + 0.60, 0.10, 0.08, 0.10, segs=14), k.ball("glass", x + 0.06, y + 0.06, z + 0.80, 0.15)
    k.cyl("brass", x + 0.30, y + 0.10, z + 0.62, 0.06, 0.05, 0.14, segs=10), k.cyl("glow", x + 0.30, y + 0.10, z + 0.76, 0.045, 0.030, 0.14, segs=10)
    for i in range(3):
        for j in range(2):
            k.cyl(STEEL, x + 0.20 + 0.18 * i, y - 0.10 - 0.14 * j, z + 0.61, 0.065, 0.065, 0.12, segs=12)
    k.box("timber", x - 0.94, y + 0.02, z + 0.21, 0.32, 0.32, 0.42)
    k.worker(x - 0.92, y + 0.02, z, face=0, pose="sit", coat="moss", hat="none", apron="umber", holds="hammer")


def _scissel(k: InstrumentKit, x, y, z) -> None:
    """Perforated strip bundled up to go back to the melting house."""
    k.box("timber", x, y, z + 0.30, 1.24, 0.66, 0.10)
    for s in (-1, 1):
        k.wheel("umber", x + s * 0.40, y - 0.36, z + 0.20, 0.20, t=0.07, spokes=6)
    for j in range(4):
        zz, off = z + 0.42 + 0.13 * j, 0.05 * (-1) ** j
        k.box(GOLD if j % 2 else SILVER, x + off, y, zz, 1.12 - 0.06 * j, 0.56, 0.10, rot=(0, 0.03 * (-1) ** j, 0))
        for i in range(5):
            k.cyl("coal", x + off - 0.40 + 0.20 * i, y - 0.285, zz, 0.042, 0.042, 0.02, segs=10, axis="Y")
    for dx in (-0.30, 0.30):
        k.box("rope", x + dx, y, z + 0.62, 0.07, 0.62, 0.56)
    k.beam("timber", (x + 0.62, y - 0.20, z + 0.32), (x + 1.00, y - 0.20, z + 0.74), 0.07), k.beam("timber", (x + 0.62, y + 0.20, z + 0.32), (x + 1.00, y + 0.20, z + 0.74), 0.07)
    k.worker(x + 1.36, y, z, face=180, pose="push", coat="teal", hat="cap")


def _rolling_mill(k: InstrumentKit, z=-3.4) -> None:
    _floor_plates(k, z, ("#B8A98C", "#C4B799"), 1.76, 1.085)
    k.box("#E3DAC4", 0, 2.21, z + 1.6, 10.9, 0.04, 3.1)
    k.box("#5D6F6A", 0, 2.17, z + 0.30, 10.9, 0.06, 0.60)
    # Shallow brick arches of the fireproof bays, with low wide lights under them
    for x in (-3.65, -0.30, 1.95):
        k.box("glass", x, 2.17, z + 1.72, 1.10, 0.05, 0.44)
        k.box("redbrick", x, 2.14, z + 1.99, 1.34, 0.10, 0.12), k.box("limestone", x, 2.12, z + 1.46, 1.30, 0.14, 0.09)
        for dx in (-0.55, -0.18, 0.18, 0.55):
            k.box(GIRDER, x + dx, 2.13, z + 1.72, 0.06, 0.05, 0.46)
    _rolling_train(k, 1.10, z)
    _blank_cutter(k, 1.34, 1.15, z)
    _annealing_furnace(k, 3.92, 1.15, z)
    _edge_marker(k, 3.60, -0.95, z)
    _reducing_machine(k, 1.20, -0.95, z)
    _die_sinker(k, -0.98, -0.95, z)
    _scissel(k, -3.72, -0.95, z)
    _label(k, "ANNEALING", 3.92, 0.86, z + 1.58, 1.36, 0.26, 0.205)
    for x in (-2.40, 0.12, 2.52):
        k.lathe(GIRDER, x, 0.10, z, [(0.15, 0), (0.15, 0.12), (0.075, 0.20), (0.06, 2.60), (0.16, 2.78), (0.16, 3.0)], segs=10)
    for x in (-4.4, -1.1, 1.4, 4.2):
        k.lantern(x, -0.6, z + 3.05, 0.48)
    k.tube("copper", [(-5.3, 0.9, z + 2.60), (5.3, 0.9, z + 2.60)], 0.08, segs=10)


# ---- Z = -6.8: the melting and assay house ------------------------------------------------------------------------------
def _crucible(k: InstrumentKit, x, y, z, s=1.0, hot=False) -> None:
    k.lathe(RED_HOT if hot else "#6B615A", x, y, z, [(0.11 * s, 0), (0.17 * s, 0.14 * s), (0.175 * s, 0.30 * s), (0.145 * s, 0.38 * s)], segs=16)
    k.cyl(HOT if hot else "coal", x, y, z + 0.385 * s, 0.125 * s, 0.125 * s, 0.02 * s, segs=16)


def _melting_stock(k: InstrumentKit, x, y, z) -> None:
    """Old plate and foreign coin waiting for the pot, under shelves of new plumbago crucibles."""
    for j in range(3):
        k.box("timber", x - 0.10, 1.96, z + 0.62 + 0.48 * j, 1.90, 0.40, 0.07)
    for s in (-1, 1):
        k.box("timber", x - 0.10 + s * 0.95, 1.96, z + 0.95, 0.09, 0.40, 1.90)
    for j in range(2):
        for i in range(4):
            _crucible(k, x - 0.76 + 0.44 * i, 1.92, z + 0.66 + 0.48 * j, s=0.98)
    k.crate(x - 0.46, y - 0.12, z, w=0.78, d=0.56, h=0.44)
    k.heap(SILVER, x - 0.46, y - 0.12, z + 0.42, r=0.32, h=0.14, n=8)
    # Candlesticks, a loving cup and a salver
    for dx, h in ((-0.70, 0.46), (-0.58, 0.40)):
        k.lathe(SILVER, x + dx, y - 0.10, z + 0.44, [(0.09, 0), (0.035, 0.07), (0.035, h * 0.7), (0.07, h * 0.8), (0.05, h)], segs=10)
    k.lathe(GOLD, x - 0.34, y - 0.12, z + 0.46, [(0.09, 0), (0.035, 0.08), (0.05, 0.15), (0.15, 0.26), (0.16, 0.40)], segs=14)
    for s in (-1, 1):
        k.ring(GOLD, (x - 0.34 + s * 0.17, y - 0.12, z + 0.74), 0.07, 0.02, segs=12, tube=4)
    k.heap("coal", x + 0.46, y - 0.18, z, r=0.42, h=0.34, n=26)
    k.beam("timber", (x + 0.36, y - 0.34, z + 0.26), (x + 0.92, y - 0.44, z + 0.86), 0.045), k.box("iron", x + 0.34, y - 0.34, z + 0.22, 0.20, 0.18, 0.05, rot=(0, 0.6, 0))
    k.worker(x - 1.16, y - 0.40, z, face=25, pose="work", coat="indigo", hat="topper", holds="paper")


def _melting_hearth(k: InstrumentKit, z) -> None:
    """The hero: floor furnaces on the left and the pour on the right under one great brick hood."""
    x0, x1, y0 = -2.42, 2.42, 0.62
    k.box("terracotta", 0, (y0 + 2.2) / 2, z + 0.24, x1 - x0, 2.2 - y0, 0.48, bevel=0.02)
    k.box("iron", 0, y0 - 0.02, z + 0.45, x1 - x0 + 0.06, 0.10, 0.10)
    k.box("#5A3A30", 0, 2.16, z + 0.90, x1 - x0, 0.06, 1.4)
    # Hood
    k.plate("redbrick", [(-2.42, 0), (2.42, 0), (1.30, 1.10), (-1.30, 1.10)], 1.55, 1.30, at=(0, z + 1.80))
    k.box("iron", 0, 0.88, z + 1.76, 4.96, 0.14, 0.18)
    for s in (-1, 1):
        k.box("redbrick", s * 2.30, 1.55, z + 0.90, 0.30, 1.30, 1.64), k.box("limestone", s * 2.30, 0.92, z + 1.60, 0.38, 0.20, 0.12)
    k.box("umber", 0, 0.82, z + 2.04, 2.62, 0.04, 0.40), k.box("paper", 0, 0.79, z + 2.04, 2.50, 0.04, 0.29)
    k.text("MELTING HOUSE", 0, 0.765, z + 2.04, size=0.27, mat="coal", depth=0.003)
    zh = z + 0.22
    # Floor furnaces: one open, one lidded, one empty while its pot swings on the crane
    for i, x in enumerate((-1.92, -1.30, -0.68)):
        k.cyl("iron", x, 1.12, zh + 0.285, 0.27, 0.27, 0.06, segs=22), k.cyl(RED_HOT, x, 1.12, zh + 0.32, 0.205, 0.205, 0.02, segs=20)
        if i == 0:
            _crucible(k, x, 1.12, zh + 0.24, s=0.95, hot=True)
        if i == 2:
            k.cyl("#6E4A3C", x, 1.12, zh + 0.36, 0.25, 0.23, 0.09, segs=20), k.ring("iron", (x, 1.12, zh + 0.41), 0.08, 0.025, segs=12, tube=4, arc=(0, 180))
    px, pz = -1.30, zh + 0.80
    _crucible(k, px, 1.12, pz - 0.10, s=1.15, hot=True)
    for s in (-1, 1):
        k.beam("iron", (px + s * 0.20, 1.12, pz + 0.10), (px + s * 0.06, 1.12, pz + 0.44), 0.055), k.beam("iron", (px + s * 0.06, 1.12, pz + 0.44), (px, 1.12, pz + 0.62), 0.055)
    k.rod("iron", (px, 1.12, pz + 0.60), (px, 1.12, z + 1.80), 0.03)
    for i in range(7):
        a = 0.4 + i * 0.9
        k.ball(HOT, px + 0.30 * math.cos(a), 0.86, pz + 0.12 + 0.28 * math.sin(a), 0.028, detail=1, smooth=False)
    k.worker(-1.86, 0.34, z, face=55, pose="reach", coat="umber", hat="cap", apron="tan")
    # Pouring: the pot tips in its cradle and fills a carriage of upright moulds
    cx = 0.92
    for s in (-1, 1):
        k.box("iron", cx + 0.02 + s * 0.30, 1.30, zh + 0.74, 0.09, 0.12, 0.96)
    k.cyl("iron", cx + 0.02, 1.30, zh + 1.14, 0.045, 0.045, 0.70, segs=10, axis="X")
    k.rod(RED_HOT, (cx - 0.16, 1.24, zh + 1.20), (cx + 0.24, 1.18, zh + 1.02), 0.17, 0.20, segs=18), k.rod(HOT, (cx + 0.22, 1.18, zh + 1.03), (cx + 0.26, 1.18, zh + 1.01), 0.155, segs=18)
    k.tube(HOT, [(cx + 0.28, 1.16, zh + 0.94), (cx + 0.38, 1.12, zh + 0.84), (cx + 0.41, 1.10, zh + 0.58)], 0.045, segs=8)
    k.box("iron", 1.44, 1.06, zh + 0.32, 1.30, 0.44, 0.10)
    for i in range(6):
        mx = 0.94 + 0.20 * i
        k.box("#4B4540", mx, 1.06, zh + 0.48, 0.165, 0.36, 0.26), k.box(HOT if i < 3 else "coal", mx, 1.06, zh + 0.615, 0.10, 0.24, 0.02)
    k.worker(0.24, 0.42, z, face=20, pose="work", coat="madder", hat="cap", apron="tan")
    k.wheel("brass", 0.52, 1.10, zh + 1.14, 0.20, t=0.06, spokes=5, axis="Y")
    k.worker(2.02, 0.36, z, face=150, pose="work", coat="slateblue", hat="cap", apron="tan")


def _strong_room(k: InstrumentKit, x, y, z) -> None:
    k.box("#4E4A46", x, 2.15, z + 1.0, 1.95, 0.06, 2.0)
    for i in range(8):
        k.box(STEEL, x - 0.91 + 0.26 * i, 1.72, z + 1.02, 0.065, 0.065, 2.0)
    for dz in (0.70, 1.86):
        k.box(STEEL, x, 1.72, z + dz, 1.96, 0.05, 0.10)
    k.box("oak", x, y + 0.06, z + 0.50, 1.90, 0.60, 0.10)
    for dx in (-0.88, 0.0, 0.88):
        k.box("oak", x + dx, y + 0.06, z + 0.23, 0.12, 0.56, 0.46)
    _ingots(k, x - 0.40, y + 0.04, z + 0.55, across=4, rows=4, w=0.27, d=0.50, h=0.165)
    _ingots(k, x + 0.58, y + 0.04, z + 0.55, across=2, rows=2, mat=SILVER, w=0.30, d=0.50, h=0.165)
    k.worker(x - 1.12, y - 0.46, z, face=20, pose="carry", coat="umber", hat="cap")
    _guard(k, x + 1.18, y - 0.20, z, face=255)


def _assay_muffle(k: InstrumentKit, x, y, z) -> None:
    """Little arched oven for the cupels, which drink up the lead and leave a bead of gold."""
    k.box("iron", x, y + 0.06, z + 0.14, 0.94, 0.60, 0.28)
    k.box("terracotta", x, y + 0.08, z + 0.58, 0.84, 0.54, 0.60, bevel=0.02), k.box("iron", x, y + 0.08, z + 0.91, 0.92, 0.60, 0.07)
    k.box(RED_HOT, x, y - 0.20, z + 0.50, 0.44, 0.02, 0.24), k.cyl(RED_HOT, x, y - 0.20, z + 0.62, 0.22, 0.22, 0.02, segs=20, axis="Y")
    ak.add_arch_ring(k.bm("limestone"), x, y - 0.22, z + 0.62, 0.22, 0.22, 0.10, 0.08, segs=10)
    k.cyl("iron", x + 0.26, y + 0.14, z + 1.06, 0.09, 0.09, 0.26, segs=12)
    k.box("iron", x, y - 0.46, z + 0.36, 0.86, 0.36, 0.07)
    for i in range(4):
        for j in range(2):
            k.cyl("cream", x - 0.30 + 0.20 * i, y - 0.54 + 0.16 * j, z + 0.43, 0.050, 0.070, 0.08, segs=12), k.cyl(GOLD, x - 0.30 + 0.20 * i, y - 0.54 + 0.16 * j, z + 0.475, 0.035, 0.035, 0.02, segs=8)
    for s in (-1, 1):
        k.box("iron", x + s * 0.36, y - 0.46, z + 0.17, 0.07, 0.28, 0.34)
    k.worker(x + 0.98, y - 0.10, z, face=190, pose="work", coat="charcoal", hat="none", apron="tan")


def _assay_balance(k: InstrumentKit, x, y, z) -> None:
    z -= 0.14
    k.box("mahogany", x, y, z + 0.42, 1.40, 0.58, 0.10, bevel=0.015)
    for s in (-1, 1):
        k.box("mahogany", x + s * 0.56, y, z + 0.26, 0.12, 0.48, 0.24)
    # Glazed case against draughts
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box("mahogany", x + sx * 0.52, y + sy * 0.20, z + 0.82, 0.06, 0.06, 0.70)
    k.box("mahogany", x, y, z + 1.18, 1.16, 0.50, 0.07), k.box("glass", x, y + 0.20, z + 0.82, 1.00, 0.02, 0.64)
    k.cyl("brass", x, y, z + 0.78, 0.035, 0.050, 0.60, segs=10), k.ball("brass", x, y, z + 1.09, 0.055, detail=1)
    k.beam("brass", (x - 0.36, y - 0.02, z + 1.00), (x + 0.36, y - 0.02, z + 1.04), 0.04, 0.06)
    for s, zz in ((-1, 1.00), (1, 1.04)):
        for d in (-0.09, 0.09):
            k.beam("brass", (x + s * 0.35, y - 0.02, z + zz), (x + s * 0.35 + d, y - 0.02, z + zz - 0.34), 0.016)
        k.cyl("brass", x + s * 0.35, y - 0.02, z + zz - 0.36, 0.13, 0.09, 0.05, segs=16)
    k.cyl(GOLD, x - 0.35, y - 0.02, z + 0.69, 0.05, 0.05, 0.05, segs=10)
    k.box("oak", x - 0.98, y + 0.04, z + 0.35, 0.30, 0.30, 0.42)
    k.worker(x - 0.98, y + 0.04, z + 0.14, face=0, pose="sit", coat="plum", hat="none")


def _parting_acid(k: InstrumentKit, x, y, z) -> None:
    """Flasks on a sand bath, where nitric acid takes the silver and leaves the gold."""
    k.box("iron", x, y, z + 0.46, 1.36, 0.50, 0.14), k.box("sandstone", x, y, z + 0.54, 1.26, 0.42, 0.04)
    for s in (-1, 1):
        k.box("redbrick", x + s * 0.50, y, z + 0.20, 0.26, 0.46, 0.40)
    for i in range(3):
        k.lathe("ember", x - 0.20 + 0.20 * i, y - 0.06, z + 0.16, [(0.05, 0), (0.07, 0.07), (0.01, 0.22)], segs=8)
    for i, m in enumerate(("#7FA8A0", "acid", "#C98C3E", "#7FA8A0", "acid")):
        k.lathe(m, x - 0.50 + 0.25 * i, y, z + 0.55, [(0.05, 0), (0.115, 0.07), (0.105, 0.15), (0.038, 0.24), (0.038, 0.38), (0.055, 0.40)], segs=14, smooth=True)
        if i % 2 == 0:
            k.smoke(x - 0.50 + 0.25 * i, y, z + 0.99, s=0.13, puffs=4, mat="steam")
    for dx in (-0.40, 0.02):
        k.carboy(x + dx, y - 0.48, z, s=0.86)
    k.worker(x - 1.02, y + 0.06, z, face=0, pose="work", coat="teal", hat="none", apron="umber")


def _ash_sifters(k: InstrumentKit, x, y, z) -> None:
    """Sweepings washed and sieved: the gold in the ash pays for the women who find it."""
    k.vat(x + 0.22, y, z, r=0.42, h=0.40, fill="#8C8578")
    k.cyl("oak", x + 0.22, y, z + 0.54, 0.36, 0.36, 0.13, segs=24), k.cyl("#A59E90", x + 0.22, y, z + 0.61, 0.32, 0.32, 0.02, segs=24)
    for i in range(9):
        a = i * 2.4
        k.ball(GOLD, x + 0.22 + 0.24 * math.cos(a) * (0.3 + i / 13), y + 0.24 * math.sin(a) * (0.3 + i / 13), z + 0.63, 0.034, detail=1, smooth=False)
    k.heap("#A59E90", x - 0.62, y - 0.12, z, r=0.44, h=0.36, n=16)
    k.bucket(x - 0.10, y - 0.52, z, s=1.3, fill="water")
    k.worker(x + 0.94, y + 0.10, z, face=185, pose="work", coat="rose", skirt=True, hat="bonnet", apron="linen")
    k.worker(x - 0.62, y + 0.44, z, face=290, pose="work", coat="slateblue", skirt=True, hat="bonnet", apron="linen", holds="broom")


def _melting_house(k: InstrumentKit, z=-6.8) -> None:
    _floor_plates(k, z, ("#7B756D", "#8A8379"), 1.05, 0.87)
    k.box("#B58F78", 0, 2.21, z + 1.6, 10.9, 0.04, 3.1)
    k.box("#5B4A42", 0, 2.17, z + 0.25, 10.9, 0.06, 0.50)
    for x in (-5.0, -2.62, 2.62, 5.0):
        k.box(GRANITE, x, 2.02, z + 1.5, 0.34, 0.34, 3.0, bevel=0.03)
        k.box("limestone", x, 1.98, z + 1.92, 0.46, 0.44, 0.16)
    _melting_stock(k, -3.72, 1.15, z)
    _melting_hearth(k, z)
    _strong_room(k, 3.78, 1.15, z)
    _assay_muffle(k, 3.55, -0.95, z)
    _assay_balance(k, 1.32, -0.95, z)
    _parting_acid(k, -1.14, -0.95, z)
    _ash_sifters(k, -3.60, -0.95, z)
    for x in (-4.6, -2.4, 2.4, 4.7):
        k.lantern(x, -0.6, z + 3.05, 0.48)


# ---- Tower Hill ---------------------------------------------------------------------------------------------------------
def _tower_hill(k: InstrumentKit) -> None:
    k.street_and_earth(traffic=False)
    # Sentry box in the Guards' colours
    x, y = 6.50, 1.55
    k.box(BLUE, x, y, 0.86, 0.62, 0.62, 1.58)
    k.box("coal", x, y - 0.30, 0.78, 0.40, 0.04, 1.26), k.plate("slate", [(-0.42, 0), (0.42, 0), (0, 0.30)], y, 0.78, at=(x, 1.65))
    _guard(k, 6.50, 0.80, 0.07, face=275)
    # The bullion van and its escort
    vx, vy = 7.02, -0.60
    k.cart(vx, vy, 0.0, face=0, s=0.72, load="none", body="#33475E")
    k.box("#33475E", vx, vy, 0.86, 0.94, 0.58, 0.62, bevel=0.02), k.box("coal", vx, vy, 1.20, 1.04, 0.66, 0.06)
    k.box("paper", vx, vy - 0.30, 0.90, 0.74, 0.02, 0.26), k.text("MINT", vx, vy - 0.315, 0.90, size=0.25, mat="coal", depth=0.003)
    k.worker(vx + 0.28, vy, 1.16 - 0.40, face=0, pose="sit", coat="umber", hat="topper", s=0.9)
    _guard(k, 7.92, 0.35, 0.0, face=300)
    _guard(k, 8.62, 0.05, 0.0, face=300)
    k.lamp(6.34, -1.90, 0.07)


def build_district_cutaway(coll) -> List[object]:
    """Build the Royal Mint section into `coll`."""
    k = InstrumentKit(coll, "Ch08", seed=1816)
    _shell(k)
    _roof(k)
    _coining_hall(k, coords.Z0)
    _rolling_mill(k, coords.Z1)
    _melting_house(k, coords.Z2)
    _tower_hill(k)
    k.finish()
    ak.add_elevator_shaft(coll, "Ch08")
    return list(coll.objects)
