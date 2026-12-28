"""Red Hook basement B8: the engine house.

Cream brick banded with terracotta over a red quarry floor. Coal is tipped by the lift and fired into a Lancashire
boiler; its steam drives the beam engine. On the right the works builds its own locomotives.
"""

from __future__ import annotations

import math

import coords
from victorian_kit import Kit
from redhook_basements.b05_archives import gaslight, plate

Z = coords.SLOT1_Z_FLOOR
GREEN, STEEL, PRIMER, FIRE = "#3F7257", "#B7C0C4", "#D0573A", "ember"


def _room(k) -> None:
    for j in range(8):
        k.box("#B5614A" if j % 2 else "#A65440", 0, -1.76 + 0.525 * j, Z + 0.012, 10.8, 0.51, 0.024)
        for i in range(12):
            k.box("#7E3E30", -5.1 + 0.92 * i + 0.46 * (j % 2), -1.76 + 0.525 * j, Z + 0.025, 0.02, 0.5, 0.004)
    k.box("#9AA0A0", 0.1, 0.18, Z + 0.03, 10.0, 0.5, 0.03)
    for i in range(12):
        k.box("#7C8284", -4.6 + 0.86 * i, 0.18, Z + 0.047, 0.03, 0.5, 0.006)
    k.box("#EBD9AE", 0, 2.17, Z + 1.2, 10.8, 0.05, 2.4)
    for h, t in ((0.14, 0.28), (0.66, 0.10), (1.18, 0.10), (1.66, 0.10)):
        k.box("#B5614A", 0, 2.135, Z + h, 10.8, 0.04, t)
    k.box("#EBD9AE", -5.37, 0.8, Z + 1.3, 0.06, 2.7, 2.6)
    # Cast columns and the steam main, lagged and strapped with brass
    for x in (-2.42, 2.46):
        k.lathe(GREEN, x, 1.86, Z, [(0.17, 0), (0.17, 0.10), (0.095, 0.20), (0.08, 1.62), (0.15, 1.78), (0.15, 2.5)], segs=14)
        for h, r in ((0.24, 0.115), (1.58, 0.105)):
            k.cyl("brass", x, 1.86, Z + h, r, r, 0.05, segs=14)
    k.cyl("cream", -1.6, 1.98, Z + 1.88, 0.095, 0.095, 7.4, segs=12, axis="X")
    for i in range(10):
        k.cyl("brass", -5.1 + 0.78 * i, 1.98, Z + 1.88, 0.108, 0.108, 0.05, segs=12, axis="X")


def _coal(k, x, y) -> None:
    for dy in (-0.62, -0.02):
        k.box(STEEL, x + 0.03, y + dy, Z + 0.05, 2.76, 0.06, 0.06)
    for i in range(6):
        k.box("umber", x - 1.22 + 0.5 * i, y - 0.32, Z + 0.03, 0.12, 0.86, 0.03)
    # Tipping tub on the tramway
    plate(k, "#6F7F88", [(x - 0.40, Z + 0.26), (x + 0.40, Z + 0.26), (x + 0.58, Z + 0.74), (x - 0.58, Z + 0.74)], y - 0.32, 0.66)
    k.box("iron", x, y - 0.32, Z + 0.75, 1.22, 0.72, 0.05)
    k.heap("coal", x, y - 0.32, Z + 0.74, r=0.44, h=0.22, n=18)
    for dx in (-0.28, 0.28):
        k.wheel(PRIMER, x + dx, y - 0.68, Z + 0.20, 0.15, t=0.06, spokes=5)
    k.heap("coal", x + 1.12, y + 0.02, Z + 0.02, r=0.44, h=0.36, n=26)
    k.worker(x - 0.92, y - 0.28, Z, face=0, pose="push", coat="indigo", hat="cap")


def _lancashire(k, x, y) -> None:
    """Boiler front in its brick setting: two flues, two fires, a steam dome of gauges."""
    k.box("#A65440", x, y + 0.45, Z + 0.88, 2.05, 0.80, 1.76)
    k.box("limestone", x, y + 0.40, Z + 1.78, 2.15, 0.90, 0.08)
    fy = y + 0.04
    k.cyl("limestone", x, fy, Z + 0.92, 0.88, 0.88, 0.06, segs=36, axis="Y")
    k.cyl("#6F8794", x, fy - 0.04, Z + 0.92, 0.79, 0.79, 0.08, segs=36, axis="Y")
    for i in range(20):
        a = 2 * math.pi * (i + 0.5) / 20
        k.ball("brass", x + 0.71 * math.cos(a), fy - 0.09, Z + 0.92 + 0.71 * math.sin(a), 0.035, detail=1, smooth=False)
    for i, s in enumerate((1, -1)):
        cx, cz = x + s * 0.34, Z + 0.80
        k.cyl("iron", cx, fy - 0.10, cz, 0.285, 0.285, 0.08, segs=24, axis="Y")
        k.cyl(FIRE, cx, fy - 0.145, cz, 0.225, 0.225, 0.02, segs=24, axis="Y")
        if i:
            k.box("#55636B", cx, fy - 0.17, cz + 0.05, 0.40, 0.04, 0.24)
            k.box("brass", cx - 0.1, fy - 0.20, cz + 0.05, 0.14, 0.03, 0.05)
        else:
            k.box("#55636B", cx - 0.30, fy - 0.24, cz, 0.05, 0.24, 0.34)
            for j in range(3):
                k.ball("#F6C05A", cx - 0.08 + 0.08 * j, fy - 0.16, cz - 0.08 + 0.03 * (j % 2), 0.07, detail=1, smooth=False)
    for dx in (-0.21, 0.21):
        k.gauge(x + dx, fy - 0.10, Z + 1.36, r=0.15)
    k.beam("#D9EEF0", (x, fy - 0.12, Z + 1.02), (x, fy - 0.12, Z + 1.36), 0.06)
    k.tube("brass", [(x, fy - 0.08, Z + 0.46), (x, fy - 0.20, Z + 0.42), (x, fy - 0.20, Z + 0.14)], 0.05)
    k.box("#7C8284", x, y - 0.32, Z + 0.05, 1.7, 0.55, 0.05)
    # Fireman at the open door
    k.worker(x + 1.00, y - 0.62, Z, face=150, pose="push", coat="#8FA3AD", legs="umber", hat="none", apron="umber")
    k.beam("timber", (x + 0.62, y - 0.46, Z + 0.90), (x + 0.16, y - 0.24, Z + 0.62), 0.045)
    k.box("iron", x + 0.10, y - 0.22, Z + 0.60, 0.26, 0.20, 0.04)
    k.ball("coal", x + 0.10, y - 0.22, Z + 0.65, 0.09, sz=0.6, detail=1, smooth=False)


def _beam_engine(k) -> None:
    y = 1.22
    k.box("limestone", 0.05, y, Z + 0.09, 4.05, 1.0, 0.18)
    # Steam cylinder, lagged in mahogany and strapped with brass
    cx, wx = -1.20, 1.28
    k.cyl("mahogany", cx, y, Z + 0.58, 0.34, 0.34, 0.72, segs=18)
    for h in (0.22, 0.44, 0.72, 0.94):
        k.cyl("brass", cx, y, Z + h, 0.365, 0.365, 0.055, segs=24)
    k.cyl(GREEN, cx, y, Z + 1.00, 0.38, 0.38, 0.08, segs=24)
    k.cyl("brass", cx, y, Z + 1.08, 0.11, 0.08, 0.10, segs=14)
    k.box(GREEN, cx + 0.44, y - 0.05, Z + 0.62, 0.20, 0.30, 0.74)
    k.tube("cream", [(cx + 0.44, y, Z + 0.98), (cx + 0.44, y + 0.5, Z + 1.3), (cx + 0.44, y + 0.72, Z + 1.86)], 0.075)
    # Beam on its fluted column
    tilt = math.radians(-7)
    pz, half = 1.72, 1.26
    rot = lambda u, v: (0.03 + u * math.cos(tilt) - v * math.sin(tilt), Z + pz + u * math.sin(tilt) + v * math.cos(tilt))
    outline = [(-half, -0.07), (-half * 0.5, -0.15), (0, -0.20), (half * 0.5, -0.15), (half, -0.07), (half, 0.07), (half * 0.5, 0.15), (0, 0.20), (-half * 0.5, 0.15), (-half, 0.07)]
    plate(k, GREEN, [rot(u, v) for u, v in outline], y - 0.10, 0.12)
    plate(k, "#E3B84E", [rot(u * 0.86, v * 0.28) for u, v in outline], y - 0.17, 0.03)
    k.cyl("brass", rot(0, 0)[0], y - 0.10, rot(0, 0)[1], 0.12, 0.12, 0.30, segs=18, axis="Y")
    for s in (-1, 1):
        ex, ez = rot(s * half, 0)
        k.cyl("brass", ex, y - 0.10, ez, 0.095, 0.095, 0.24, segs=16, axis="Y")
    k.lathe("#D9CDB0", 0.03, y + 0.05, Z, [(0.24, 0.18), (0.24, 0.30), (0.15, 0.36), (0.12, 1.28), (0.24, 1.40), (0.26, 1.50)], segs=14)
    for h, r in ((0.38, 0.17), (1.28, 0.145)):
        k.cyl("brass", 0.03, y + 0.05, Z + h, r, r, 0.05, segs=14)
    k.box(GREEN, 0.03, y + 0.02, Z + 1.56, 0.46, 0.34, 0.12)
    # Piston rod, connecting rod, crank and flywheel
    ax, az = rot(-half, 0)
    k.beam(STEEL, (ax, y - 0.10, az), (cx, y - 0.05, Z + 1.10), 0.075)
    fz = Z + 0.90
    k.wheel(PRIMER, wx, y + 0.30, fz, 0.86, t=0.16, spokes=8)
    k.cyl("brass", wx, y + 0.14, fz, 0.14, 0.14, 0.30, segs=18, axis="Y")
    ca = math.radians(215)
    px, pzz = wx + 0.36 * math.cos(ca), fz + 0.36 * math.sin(ca)
    k.beam(STEEL, (wx, y - 0.02, fz), (px, y - 0.02, pzz), 0.13, 0.07)
    bx, bz = rot(half, 0)
    k.beam(STEEL, (bx, y - 0.10, bz), (px, y - 0.10, pzz), 0.085, 0.06)
    k.cyl("brass", px, y - 0.10, pzz, 0.085, 0.085, 0.16, segs=14, axis="Y")
    # Watt governor between the column and the wheel
    gx = 0.46
    k.cyl("brass", gx, y - 0.34, Z + 0.62, 0.03, 0.03, 0.90, segs=8)
    k.cyl(GREEN, gx, y - 0.34, Z + 0.24, 0.12, 0.10, 0.14, segs=12)
    k.ball("brass", gx, y - 0.34, Z + 1.09, 0.05, detail=1)
    for s in (-1, 1):
        k.beam("brass", (gx, y - 0.34, Z + 1.04), (gx + s * 0.20, y - 0.34, Z + 0.80), 0.03)
        k.ball("brass", gx + s * 0.21, y - 0.34, Z + 0.78, 0.085)
        k.beam("brass", (gx + s * 0.17, y - 0.34, Z + 0.80), (gx, y - 0.34, Z + 0.60), 0.025)
    k.sign("GOLIATH", 0.05, y - 0.52, Z + 0.10, 0.95, 0.18, board="cream", ink=GREEN, size=0.16)
    k.worker(-0.42, 0.62, Z, face=110, pose="reach", coat="slateblue", hat="bowler", apron="linen")


def _loco_boiler(k, x, y) -> None:
    """A locomotive boiler in red lead on its cradles, with the riveting gang round it."""
    r, zc = 0.40, Z + 0.92
    k.cyl(PRIMER, x - 0.10, y, zc, r, r, 1.45, segs=26, axis="X")
    for dx in (-0.80, -0.32, 0.16):
        k.cyl("#A9402B", x + dx, y, zc, r + 0.025, r + 0.025, 0.09, segs=26, axis="X")
        for i in range(5):
            a = math.radians(196 + 28 * i)
            k.ball("cream", x + dx, y + (r + 0.03) * math.cos(a - math.pi / 2 - 0.35), zc + (r + 0.03) * math.sin(a - math.pi / 2 - 0.35) * -1, 0.03, detail=1, smooth=False)
    k.cyl("#6F7F88", x - 0.92, y, zc, r + 0.03, r + 0.03, 0.18, segs=26, axis="X")
    k.box(PRIMER, x + 0.86, y, Z + 0.88, 0.52, 0.86, 1.06)
    for i in range(3):
        for j in range(4):
            k.ball("cream", x + 0.70 + 0.16 * i, y - 0.44, Z + 0.52 + 0.24 * j, 0.03, detail=1, smooth=False)
    k.lathe("brass", x + 0.34, y, Z, [(0.19, 1.30), (0.18, 1.44), (0.11, 1.55), (0.03, 1.60)], segs=16, smooth=True)
    k.cyl("#A9402B", x - 0.48, y, Z + 1.36, 0.14, 0.12, 0.16, segs=14)
    for dx in (-0.62, 0.30):
        k.box("oak", x + dx, y, Z + 0.25, 0.18, 0.92, 0.50)
        k.box("timber", x + dx, y - 0.02, Z + 0.06, 0.46, 1.0, 0.12)
    k.worker(x + 0.10, y - 0.66, Z, face=80, pose="work", coat="#8FA3AD", hat="cap", apron="umber", holds="hammer")
    k.worker(x - 0.42, y - 0.62, Z, face=110, pose="reach", coat="moss", hat="none", apron="umber")
    # Travelling crane over the job
    k.box(GREEN, x + 0.1, 0.72, Z + 2.28, 3.0, 0.12, 0.13)
    k.box("brass", x + 0.34, 0.70, Z + 2.24, 0.34, 0.22, 0.22)
    k.tube("iron", [(x + 0.34, 0.72, Z + 2.14), (x + 0.34, y - 0.02, Z + 1.60)], 0.025, segs=6)


def _wheel_lathe(k, x, y) -> None:
    k.box("#5F7078", x, y - 0.04, Z + 0.13, 1.70, 0.56, 0.26)
    k.box(GREEN, x + 0.56, y + 0.10, Z + 0.50, 0.44, 0.46, 0.56)
    for i, r in enumerate((0.24, 0.18, 0.12)):
        k.cyl("brass", x + 0.56, y - 0.16 - 0.05 * i, Z + 0.58, r, r, 0.06, segs=20, axis="Y")
    # Six-foot driving wheel on the faceplate: iron spokes, a bright steel tyre, a crescent balance weight
    wx, wz = x - 0.22, Z + 0.70
    k.cyl("iron", wx, y + 0.12, wz, 0.10, 0.10, 0.40, segs=14, axis="Y")
    k.wheel(PRIMER, wx, y - 0.02, wz, 0.44, t=0.12, spokes=10)
    ring = 26
    for i in range(ring):
        a = 2 * math.pi * i / ring
        k.box(STEEL, wx + 0.465 * math.cos(a), y - 0.02, wz + 0.465 * math.sin(a), 0.065, 0.16, 0.125, rot=(0, -a, 0))
    k.cyl("brass", wx, y - 0.12, wz, 0.075, 0.075, 0.08, segs=12, axis="Y")
    k.box("#5F7078", wx - 0.62, y - 0.10, Z + 0.46, 0.20, 0.30, 0.42)
    k.beam(STEEL, (wx - 0.62, y - 0.12, wz), (wx - 0.48, y - 0.12, wz), 0.07)
    k.wheel("brass", wx - 0.62, y - 0.28, Z + 0.46, 0.13, t=0.04, spokes=4)
    for i in range(7):
        k.ball(STEEL, wx - 0.52 + 0.09 * (i % 3), y - 0.40 - 0.05 * (i % 2), Z + 0.05, 0.05, detail=1, smooth=False)
    k.worker(x - 1.22, y + 0.06, Z, face=355, pose="work", coat="umber", hat="cap", apron="linen")


def _feed_pump(k, x, y) -> None:
    k.box("#5F7078", x, y, Z + 0.10, 1.55, 0.58, 0.20)
    k.cyl(GREEN, x - 0.48, y, Z + 0.42, 0.19, 0.19, 0.46, segs=20, axis="X")
    for dx in (-0.72, -0.24):
        k.cyl("brass", x + dx, y, Z + 0.42, 0.215, 0.215, 0.05, segs=20, axis="X")
    k.beam(STEEL, (x - 0.24, y, Z + 0.42), (x + 0.26, y, Z + 0.42), 0.06)
    k.wheel(PRIMER, x + 0.0, y + 0.22, Z + 0.50, 0.38, t=0.07, spokes=6)
    k.cyl("brass", x + 0.0, y + 0.06, Z + 0.50, 0.07, 0.07, 0.24, segs=12, axis="Y")
    k.beam(STEEL, (x + 0.0, y - 0.05, Z + 0.66), (x - 0.18, y - 0.05, Z + 0.42), 0.055)
    k.box("copper", x + 0.44, y, Z + 0.38, 0.36, 0.38, 0.34)
    k.lathe("copper", x + 0.44, y, Z, [(0.13, 0.55), (0.18, 0.62), (0.18, 0.84), (0.11, 0.96), (0.02, 1.0)], segs=18, smooth=True)
    k.tube("copper", [(x + 0.62, y, Z + 0.34), (x + 0.86, y, Z + 0.34), (x + 0.86, y + 0.62, Z + 0.34), (x + 0.86, y + 0.62, Z + 0.06)], 0.06)
    k.valve(x + 0.86, y - 0.09, Z + 0.46, r=0.11)
    k.lathe("brass", x - 0.48, y, Z, [(0.035, 0.60), (0.035, 0.68), (0.07, 0.70), (0.07, 0.78), (0.02, 0.80)], segs=10)


def _steam_manifold(k, x, y) -> None:
    """The valve board: every engine and lift in the works is turned on and off from here."""
    k.cyl("copper", x, y, Z + 0.46, 0.105, 0.105, 1.56, segs=16, axis="X")
    for i, m in enumerate(("#C4452F", "#3E6E9C", "#E0A93A", GREEN)):
        vx = x - 0.57 + 0.38 * i
        k.cyl("brass", vx, y, Z + 0.46, 0.14, 0.14, 0.10, segs=16, axis="X")
        k.cyl("brass", vx, y - 0.14, Z + 0.46, 0.05, 0.05, 0.16, segs=10, axis="Y")
        k.wheel(m, vx, y - 0.24, Z + 0.46, 0.165, t=0.05, spokes=4)
        k.beam("copper", (vx, y, Z + 0.52), (vx, y, Z + 0.80), 0.06)
    k.box("mahogany", x, y + 0.02, Z + 0.88, 1.56, 0.07, 0.36)
    for i in range(4):
        k.gauge(x - 0.57 + 0.38 * i, y - 0.05, Z + 0.88, r=0.135)
    for dx in (-0.70, 0.70):
        k.box("iron", x + dx, y, Z + 0.20, 0.12, 0.30, 0.40)
    k.worker(x + 1.02, y + 0.08, Z, face=185, pose="work", coat=GREEN, hat="topper", holds="paper")


def _dressing(k) -> None:
    for x in (-3.4, 0.0):
        k.cyl("iron", x, -0.5, Z + 2.72, 0.014, 0.014, 0.5, segs=6)
        k.lathe("cream", x, -0.5, Z + 2.36, [(0.22, 0), (0.18, 0.06), (0.05, 0.12)], segs=16)
        k.ball("glow", x, -0.5, Z + 2.35, 0.07, detail=1)
    # Spanners on the wall, an oil drum, steam from the drain cocks
    k.box("oak", 4.62, 2.09, Z + 1.36, 0.62, 0.04, 0.44)
    for i in range(3):
        k.beam(STEEL, (4.42 + 0.18 * i, 2.05, Z + 1.24), (4.42 + 0.18 * i, 2.05, Z + 1.48), 0.05, 0.03)
        k.cyl(STEEL, 4.42 + 0.18 * i, 2.05, Z + 1.50, 0.055, 0.055, 0.03, segs=6, axis="Y")
    k.smoke(-1.62, 1.0, Z + 0.35, s=0.26, puffs=4, drift=(-0.5, 0.0), mat="steam")
    k.smoke(1.64, -0.95, Z + 0.95, s=0.22, puffs=4, drift=(0.4, 0.0), mat="steam")
    k.barrel(-2.35, 0.72, Z + 0.04, s=0.9)
    k.barrel(2.36, 0.52, Z + 0.04, s=0.9, lying=True)


def build_b08(coll):
    """Build B8 inside the Slot 1 bounds."""
    k = Kit(coll, "B08", seed=8)
    _room(k)
    _lancashire(k, -3.72, 1.20)
    _beam_engine(k)
    _loco_boiler(k, 3.68, 1.25)
    _wheel_lathe(k, 3.75, -0.95)
    _feed_pump(k, 1.2, -0.95)
    _steam_manifold(k, -1.2, -0.95)
    _coal(k, -3.75, -0.85)
    _dressing(k)
    k.finish()
    gaslight(coll, "B08_Gaslight", energy=95.0)
    gaslight(coll, "B08_Firelight", energy=16.0, color=(1.0, 0.45, 0.16), x=-3.7, width=1.2, y=0.4, z=0.9, aim=(-0.6, 0.0))
