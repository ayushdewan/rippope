"""Red Hook basement B7: the printing works.

Whitewashed vaults hung with posters over slate flags. Copy is set by hand and on the linotype, locked up on the
imposing stone, run off on the web press and the Columbian, then cut; the drawing table turns out plans and blocks.
"""

from __future__ import annotations

import math

import coords
from victorian_kit import Kit
from district_cutaways import _arch_kit as ak
from redhook_basements.b05_archives import gaslight, plate, slope

Z = coords.SLOT1_Z_FLOOR
WALL, PRESS, INK = "#EADBB9", "#4F7A63", "#37332F"
RED, BLUE, OCHRE = "#C4452F", "#3E6E9C", "#E0A93A"
FRAME = "#5B6B78"


def _room(k) -> None:
    for j in range(5):
        for i in range(10):
            w = 1.08
            x = -5.4 + w * (i + 0.5)
            k.box(("#A3A9AB", "#8F979B", "#B4B6B2")[(i * 2 + j * 5) % 3], x, -1.58 + 0.84 * j, Z + 0.012, w - 0.03, 0.81, 0.024)
    k.box("cream", 0, 2.17, Z + 1.2, 10.8, 0.05, 2.4)
    k.box("#B4573F", 0, 2.13, Z + 0.24, 10.8, 0.05, 0.48)
    k.box(INK, 0, 2.11, Z + 0.50, 10.8, 0.05, 0.05)
    k.box(WALL, -5.37, 0.8, Z + 1.3, 0.06, 2.7, 2.6)
    for x, rx in ((-3.9, 1.26), (0.0, 2.26), (3.72, 1.26)):
        ak.add_arch_ring(k.bm("#C98B62"), x, 2.10, Z + 1.42, rx, 0.44, 0.13, 0.10, segs=16)
    for x in (-2.45, 2.40):
        k.box("oak", x, 1.98, Z + 1.0, 0.18, 0.20, 2.0)
        k.box("timber", x, 1.95, Z + 0.10, 0.28, 0.28, 0.20)
        k.beam("oak", (x, 1.95, Z + 1.25), (x - 0.38, 1.95, Z + 1.95), 0.10)
        k.beam("oak", (x, 1.95, Z + 1.25), (x + 0.38, 1.95, Z + 1.95), 0.10)
    for i in range(22):
        k.box("paper", k.rng.uniform(-4.8, 4.8), k.rng.uniform(-1.9, 0.35), Z + 0.028, 0.17, 0.11, 0.006, rot=(0, 0, k.rng.uniform(0, 3)))


def _poster(k, x, z, w, h, lines, board="paper", y=2.09, tilt=0.0) -> None:
    """Wood-letter bill: `lines` of `(text, size, colour)`, or `(None, height, colour)` for a printed block."""
    k.box(board, x, y, Z + z, w, 0.02, h, rot=(tilt, 0, 0))
    top = z + h / 2 - 0.05
    for text, size, mat in lines:
        if text is None:
            k.box(mat, x, y - 0.014, Z + top - size / 2, w * 0.80, 0.012, size)
            top -= size + 0.04
        else:
            k.text(text, x, y - 0.014, Z + top - size * 0.42, size=size, mat=mat)
            top -= size * 0.92


def _type_case(k, x, y) -> None:
    """A compositor's double frame: the upper case steep behind the lower, every box a sort."""
    for dx in (-0.66, 0.66):
        k.box("oak", x + dx, y + 0.02, Z + 0.32, 0.07, 0.56, 0.64)
    k.box("oak", x, y - 0.24, Z + 0.30, 1.32, 0.05, 0.05)
    for i in range(3):
        k.box("#B98C55", x, y - 0.22, Z + 0.14 + 0.13 * i, 1.24, 0.06, 0.105)
        for dx in (-0.4, 0.4):
            k.box("brass", x + dx, y - 0.26, Z + 0.14 + 0.13 * i, 0.12, 0.02, 0.04)
    for (yy, zz, deg, rows, tones) in ((y - 0.28, Z + 0.60, 24, 3, ("tan", "#8E8B86", "linen")), (y + 0.10, Z + 0.80, 52, 2, ("#8E8B86", "linen", "tan"))):
        put = slope(k, x, yy, zz, deg)
        h = 0.135 * rows
        put("mahogany", 0, h / 2, 0, 1.42, h + 0.05, 0.06)
        for i in range(9):
            for j in range(rows):
                put(tones[(i * 2 + j) % 3], -0.616 + 0.154 * i, 0.068 + 0.135 * j, 0.034, 0.118, 0.10, 0.012)
    k.worker(x - 0.98, y + 0.02, Z, face=5, pose="work", coat="moss", hat="none", apron="cream")


def _linotype(k, x, y) -> None:
    """Hot-metal line caster: the slanting magazine, keyboard, cams, pot and the distributor arm above."""
    k.box(INK, x, y + 0.15, Z + 0.10, 1.25, 0.72, 0.20)
    k.box("#6B7E88", x + 0.05, y + 0.25, Z + 0.62, 0.95, 0.42, 0.95)
    put = slope(k, x + 0.06, y - 0.20, Z + 1.02, 58)
    put("brass", 0, 0.36, 0, 0.88, 0.72, 0.09)
    for i in range(6):
        put("#8C6B2E", -0.35 + 0.14 * i, 0.36, 0.05, 0.03, 0.66, 0.012)
    k.box("mahogany", x + 0.06, y - 0.16, Z + 0.98, 0.98, 0.16, 0.10)
    # Keyboard, copy, casting wheel and pot
    put = slope(k, x + 0.08, y - 0.46, Z + 0.66, 28)
    put("iron", 0, 0.11, 0, 0.60, 0.26, 0.06)
    for i in range(6):
        for j in range(2):
            put("cream" if i < 3 else BLUE, -0.23 + 0.092 * i, 0.055 + 0.11 * j, 0.04, 0.062, 0.07, 0.03)
    k.box("paper", x + 0.52, y - 0.22, Z + 1.14, 0.26, 0.03, 0.32, rot=(-0.25, 0, 0.0))
    k.wheel(RED, x - 0.60, y - 0.05, Z + 0.76, 0.32, t=0.07, spokes=5)
    k.box("iron", x - 0.52, y - 0.12, Z + 0.32, 0.34, 0.26, 0.24)
    k.box("ember", x - 0.52, y - 0.26, Z + 0.32, 0.20, 0.02, 0.12)
    k.beam(INK, (x - 0.52, y + 0.30, Z + 1.0), (x - 0.42, y + 0.20, Z + 1.62), 0.09)
    k.beam(INK, (x - 0.42, y + 0.20, Z + 1.62), (x + 0.34, y + 0.12, Z + 1.70), 0.08)
    k.worker(x + 0.24, y - 0.86, Z, face=100, pose="sit", coat=RED, hat="none", legs="charcoal")
    k.box("timber", x + 0.24, y - 0.90, Z + 0.20, 0.34, 0.32, 0.38)


def _web_press(k) -> None:
    """The great rotary: paper runs from the reel through two pairs of cylinders and down over the former, printed."""
    y, d = 1.30, 0.70
    k.box("limestone", -0.15, y, Z + 0.06, 4.35, 1.05, 0.12)
    # Reel of blank paper on its stand
    rx, rz = -1.92, 0.68
    k.cyl("paper", rx, y, Z + rz, 0.46, 0.46, d, segs=30, axis="Y")
    for r in (0.36, 0.25):
        k.cyl("cloth", rx, y - d / 2 - 0.004, Z + rz, r, r, 0.012, segs=26, axis="Y")
        k.cyl("paper", rx, y - d / 2 - 0.008, Z + rz, r - 0.03, r - 0.03, 0.014, segs=26, axis="Y")
    k.cyl(RED, rx, y, Z + rz, 0.10, 0.10, d + 0.16, segs=14, axis="Y")
    k.box(PRESS, rx, y - d / 2 - 0.05, Z + 0.20, 0.62, 0.08, 0.18)
    k.box(PRESS, rx, y - d / 2 - 0.05, Z + 0.42, 0.13, 0.08, 0.42)
    # Side frame with its openings, cylinders and ink rollers
    fy = y - d / 2 - 0.02
    x0, x1 = -1.32, 0.50
    plate(k, PRESS, [(x0, Z + 0.12), (x1, Z + 0.12), (x1, Z + 1.40), (x1 - 0.22, Z + 1.66), (x0 + 0.22, Z + 1.66), (x0, Z + 1.40)], y + d / 2, 0.08)
    for a, b in (((x0, 0.12), (x0, 1.42)), ((x1, 0.12), (x1, 1.42)), ((x0, 1.40), (x0 + 0.26, 1.66)), ((x1, 1.40), (x1 - 0.26, 1.66)), ((x0 + 0.24, 1.66), (x1 - 0.24, 1.66)), ((x0, 0.20), (x1, 0.20))):
        k.beam(PRESS, (a[0], fy, Z + a[1]), (b[0], fy, Z + b[1]), 0.12, 0.08)
    for cx in (-0.86, 0.04):
        for cz, mat, r in ((0.54, "#B9C2C6", 0.25), (1.06, RED, 0.25)):
            k.cyl(mat, cx, y - 0.05, Z + cz, r, r, d, segs=26, axis="Y")
            k.cyl("brass", cx, y - 0.42, Z + cz, r * 0.42, r * 0.42, 0.06, segs=14, axis="Y")
            for i in range(5):
                a = i * 2 * math.pi / 5 + cx
                k.beam("brass" if mat == RED else INK, (cx, y - 0.415, Z + cz), (cx + r * 0.86 * math.cos(a), y - 0.415, Z + cz + r * 0.86 * math.sin(a)), 0.045)
        k.cyl(INK, cx - 0.13, y - 0.05, Z + 1.40, 0.095, 0.095, d, segs=14, axis="Y")
        k.cyl(INK, cx + 0.13, y - 0.05, Z + 1.40, 0.095, 0.095, d, segs=14, axis="Y")
        k.box("brass", cx, y - 0.05, Z + 1.56, 0.34, d, 0.09)
    # The web: reel, both nips, up to the head roller
    web = [(-1.92, 1.14), (-1.46, 1.28), (-1.20, 0.80), (-0.86, 0.80), (-0.60, 0.80), (-0.40, 1.02), (-0.20, 0.80), (0.04, 0.80), (0.34, 0.80), (0.62, 1.10), (0.70, 1.80), (0.82, 1.86)]
    for (ax, az), (bx, bz) in zip(web, web[1:]):
        k.beam("paper", (ax, y - 0.05, Z + az), (bx, y - 0.05, Z + bz), 0.045, d * 0.9) if abs(bx - ax) < 1e-6 else plate(k, "paper", [(ax, Z + az - 0.022), (bx, Z + bz - 0.022), (bx, Z + bz + 0.022), (ax, Z + az + 0.022)], y - 0.05, d * 0.9)
    for cx, cz in ((-1.46, 1.23), (-0.40, 0.96), (0.64, 1.02)):
        k.cyl("brass", cx, y - 0.05, Z + cz, 0.06, 0.06, d + 0.05, segs=12, axis="Y")
    # Former: the printed sheet comes down to the viewer
    sx, sy = 1.26, y - 0.22
    k.cyl("brass", sx, sy + 0.02, Z + 1.80, 0.075, 0.075, 1.16, segs=14, axis="X")
    for dx in (-0.56, 0.56):
        k.box(PRESS, sx + dx, sy + 0.14, Z + 0.98, 0.10, 0.12, 1.72)
    k.box("paper", sx, sy - 0.05, Z + 1.21, 0.96, 0.02, 1.16)
    k.text("THE LOOM", sx, sy - 0.064, Z + 1.63, size=0.175, mat=INK)
    k.box(INK, sx, sy - 0.064, Z + 1.515, 0.88, 0.01, 0.022)
    for i in range(3):
        for j in range(6):
            if not (i == 1 and j < 3):
                k.box("#8E867A", sx - 0.30 + 0.30 * i, sy - 0.064, Z + 1.42 - 0.115 * j, 0.23, 0.01, 0.045)
    k.box(BLUE, sx, sy - 0.064, Z + 1.305, 0.25, 0.012, 0.28)
    for cz in (0.60, 0.44):
        k.cyl("#B9C2C6", sx, sy - 0.06, Z + cz, 0.085, 0.085, 1.10, segs=14, axis="X")
    k.box("oak", sx, sy - 0.32, Z + 0.24, 1.10, 0.52, 0.06)
    for i in range(4):
        for s in (-0.27, 0.27):
            k.box("paper" if i % 2 else "cloth", sx + s + 0.01 * (-1) ** i, sy - 0.32, Z + 0.295 + 0.05 * i, 0.44, 0.36, 0.045)
    # Driving pulley and belt from the shaft overhead
    k.cyl("umber", 0.40, y - 0.52, Z + 0.62, 0.25, 0.25, 0.10, segs=20, axis="Y")
    k.wheel("brass", 0.40, y - 0.58, Z + 0.62, 0.21, t=0.04, spokes=5)
    k.worker(2.06, y - 0.40, Z, face=190, pose="work", coat="umber", hat="cap", apron="cream")


def _columbian(k, x, y) -> None:
    """Columbian hand press, all scrolls and gilding, with the eagle for its counterweight."""
    for dx in (-0.42, 0.42):
        k.lathe(FRAME, x + dx, y + 0.1, Z, [(0.16, 0.10), (0.13, 0.22), (0.08, 0.34), (0.095, 0.8), (0.075, 1.18), (0.13, 1.30)], segs=14)
        for h, r in ((0.32, 0.10), (0.80, 0.108), (1.22, 0.11)):
            k.cyl("brass", x + dx, y + 0.1, Z + h, r, r, 0.045, segs=14)
        k.box(FRAME, x + dx, y + 0.1, Z + 0.06, 0.40, 0.56, 0.12)
    plate(k, FRAME, [(x - 0.60, Z + 1.28), (x + 0.60, Z + 1.28), (x + 0.60, Z + 1.38), (x + 0.25, Z + 1.46), (x - 0.25, Z + 1.46), (x - 0.60, Z + 1.38)], y + 0.1, 0.22)
    k.box("brass", x, y - 0.02, Z + 1.34, 0.70, 0.02, 0.06)
    k.cyl("brass", x, y + 0.05, Z + 1.10, 0.075, 0.10, 0.34, segs=12)
    k.box(FRAME, x, y + 0.05, Z + 0.90, 0.66, 0.48, 0.10)
    # Bed on its rails, with the forme and the tympan thrown up to show the pull
    k.box("iron", x + 0.10, y - 0.02, Z + 0.62, 1.42, 0.10, 0.07)
    k.box("brass", x, y, Z + 0.70, 0.80, 0.56, 0.07)
    k.box("#8E8B86", x, y, Z + 0.75, 0.64, 0.44, 0.05)
    put = slope(k, x + 0.74, y - 0.18, Z + 0.72, 66)
    put("oak", 0, 0.28, 0, 0.50, 0.60, 0.04)
    put("paper", 0, 0.28, 0.03, 0.42, 0.52, 0.02)
    put(RED, 0, 0.42, 0.045, 0.34, 0.12, 0.012)
    for j in range(3):
        put(INK, 0, 0.29 - 0.085 * j, 0.045, 0.30 - 0.06 * (j % 2), 0.035, 0.012)
    k.beam("iron", (x - 0.30, y - 0.14, Z + 1.02), (x - 0.72, y - 0.42, Z + 1.00), 0.045)
    # The eagle
    ez = Z + 1.60
    k.ball("brass", x, y + 0.08, ez, 0.10, sz=1.35)
    k.ball("brass", x + 0.05, y + 0.02, ez + 0.17, 0.06)
    k.beam(OCHRE, (x + 0.08, y + 0.0, ez + 0.17), (x + 0.15, y - 0.01, ez + 0.14), 0.035)
    for s in (-1, 1):
        plate(k, "brass", [(x + s * 0.06, ez + 0.08), (x + s * 0.22, ez + 0.24), (x + s * 0.50, ez + 0.26), (x + s * 0.42, ez + 0.10), (x + s * 0.30, ez - 0.02), (x + s * 0.08, ez - 0.08)], y + 0.10, 0.04)
    k.worker(x - 0.94, y - 0.36, Z, face=20, pose="work", coat="#B98C55", hat="none", apron="cream")


def _guillotine(k, x, y) -> None:
    k.box(PRESS, x, y, Z + 0.24, 1.05, 0.58, 0.48)
    k.box("oak", x, y, Z + 0.51, 1.22, 0.80, 0.06)
    for dx in (-0.50, 0.50):
        k.box(PRESS, x + dx, y, Z + 0.78, 0.13, 0.22, 0.50)
    k.box(PRESS, x, y, Z + 1.05, 1.16, 0.24, 0.12)
    k.box("brass", x, y - 0.13, Z + 1.05, 0.62, 0.02, 0.05)
    k.box("#C9D2D6", x, y - 0.06, Z + 0.88, 0.84, 0.05, 0.18)
    for i in range(4):
        k.box("paper" if i % 2 == 0 else "cloth", x, y - 0.05, Z + 0.565 + 0.055 * i, 0.70, 0.56, 0.05)
    k.wheel(RED, x + 0.72, y - 0.18, Z + 0.74, 0.30, t=0.06, spokes=6)
    k.worker(x - 0.98, y + 0.06, Z, face=0, pose="work", coat="slateblue", hat="bowler", apron="linen")
    for i in range(5):
        k.box("paper", x + 1.18, y + 0.55, Z + 0.09 + 0.12 * i, 0.50, 0.4, 0.105)
    k.box("rope", x + 1.18, y + 0.34, Z + 0.32, 0.05, 0.02, 0.60)


def _drawing_table(k, x, y) -> None:
    for dx in (-0.55, 0.55):
        k.beam("oak", (x + dx, y - 0.28, Z), (x + dx, y + 0.22, Z + 0.80), 0.07)
        k.beam("oak", (x + dx, y + 0.28, Z), (x + dx, y - 0.22, Z + 0.56), 0.07)
    k.box("oak", x, y, Z + 0.28, 1.1, 0.05, 0.06)
    put = slope(k, x, y - 0.32, Z + 0.56, 38)
    put("#C79A62", 0, 0.36, 0, 1.36, 0.80, 0.05)
    put("#3E78B0", -0.02, 0.36, 0.034, 1.12, 0.66, 0.012)
    # White-line plan of a beam engine
    for u, v, w, h in ((-0.02, 0.14, 0.88, 0.028), (-0.36, 0.30, 0.03, 0.32), (0.0, 0.31, 0.03, 0.34), (-0.18, 0.49, 0.58, 0.035), (-0.40, 0.25, 0.20, 0.03)):
        put("paper", u, v, 0.044, w, h, 0.008)
    for i in range(12):
        a = i * math.pi / 6
        put("paper", 0.32 + 0.17 * math.cos(a), 0.37 + 0.17 * math.sin(a), 0.044, 0.07, 0.07, 0.008)
    put("mahogany", 0.10, 0.05, 0.06, 1.24, 0.045, 0.02)
    put("mahogany", -0.62, 0.06, 0.06, 0.07, 0.24, 0.02)
    k.worker(x + 0.98, y + 0.02, Z + 0.10, face=175, pose="sit", coat="#8A6FA0", hat="none", legs="umber")
    k.cyl("mahogany", x + 1.0, y + 0.02, Z + 0.48, 0.17, 0.17, 0.06, segs=12)
    k.cyl("mahogany", x + 1.0, y + 0.02, Z + 0.24, 0.05, 0.05, 0.48, segs=8)
    k.cyl("mahogany", x + 1.0, y + 0.02, Z + 0.03, 0.18, 0.15, 0.06, segs=12)
    for i, m in enumerate(("paper", "#3E78B0", "paper")):
        k.cyl(m, x - 0.90 + 0.09 * i, y + 0.16, Z + 0.34, 0.045, 0.045, 0.62, segs=8, rot=(0, 0.06 * (i - 1), 0))
    k.cyl("umber", x - 0.81, y + 0.16, Z + 0.15, 0.17, 0.17, 0.30, segs=12)


def _imposing_stone(k, x, y) -> None:
    """Pages of type locked in an iron chase on the stone, with the inker beside them."""
    k.box("oak", x, y, Z + 0.22, 1.30, 0.62, 0.44)
    for i in range(3):
        k.box("#B98C55", x - 0.42 + 0.42 * i, y - 0.32, Z + 0.24, 0.36, 0.03, 0.28)
        k.ball("brass", x - 0.42 + 0.42 * i, y - 0.35, Z + 0.24, 0.035, detail=1)
    k.box("limestone", x, y, Z + 0.50, 1.50, 0.80, 0.13)
    put = slope(k, x - 0.24, y - 0.16, Z + 0.60, 40)
    put("iron", 0, 0.24, 0, 0.86, 0.54, 0.06)
    put("oak", 0, 0.24, 0.02, 0.76, 0.44, 0.05)
    for i in range(3):
        for j in range(3):
            put(RED if (i, j) == (1, 2) else "#A9A49B", -0.24 + 0.24 * i, 0.11 + 0.135 * j, 0.05, 0.20, 0.10, 0.03)
    k.beam("oak", (x - 0.24, y + 0.32, Z + 0.56), (x - 0.24, y + 0.24, Z + 0.92), 0.06)
    # Ink slab and roller
    k.box(INK, x + 0.50, y - 0.06, Z + 0.58, 0.40, 0.50, 0.03)
    k.cyl(INK, x + 0.50, y - 0.10, Z + 0.67, 0.075, 0.075, 0.34, segs=12, axis="X")
    k.beam("oak", (x + 0.50, y - 0.12, Z + 0.68), (x + 0.50, y - 0.32, Z + 0.82), 0.05)
    k.worker(x - 1.00, y + 0.10, Z, face=0, pose="work", coat="madder", hat="cap", apron="cream", holds="hammer")
    for i, m in enumerate((INK, RED, BLUE)):
        k.bucket(x + 0.92, y - 0.34 + 0.27 * i, Z + 0.02, s=1.0, mat="lead", fill=m)


def _walls(k) -> None:
    _poster(k, -4.86, 1.02, 0.56, 0.90, (("FAIR", 0.225, RED), (None, 0.34, OCHRE), ("6d.", 0.22, INK)))
    _poster(k, -3.0, 1.18, 0.60, 1.00, (("SALE", 0.225, INK), (None, 0.42, BLUE), ("TEA", 0.25, RED)))
    _poster(k, 2.96, 1.24, 0.60, 1.00, (("SOAP", 0.215, INK), (None, 0.40, OCHRE), ("BEST", 0.225, RED)))
    _poster(k, 4.60, 1.14, 0.52, 1.00, (("NEWS", 0.19, INK), (None, 0.42, RED), ("1d.", 0.23, INK)))
    # Damp sheets on the drying line over the composing room
    k.tube("rope", [(-5.1, -1.0, Z + 2.68), (-3.0, -1.0, Z + 2.68)], 0.016, segs=5)
    for i in range(4):
        x = -4.85 + 0.50 * i
        k.sheet("paper", (x - 0.2, -1.0, Z + 2.30), (x + 0.2, -1.0, Z + 2.30), (x + 0.2, -1.0, Z + 2.68), (x - 0.2, -1.0, Z + 2.68), nx=4, nz=1, ripple=0.02, waves=1)
        k.box((RED, BLUE, INK)[i % 3], x, -1.03, Z + 2.57, 0.28, 0.01, 0.09)
        k.box("#8E867A", x, -1.03, Z + 2.44, 0.28, 0.01, 0.05)
    k.lineshaft(-0.6, 5.2, 0.35, Z + 2.52, hangers=3, pulley=0.2)
    k.cyl("umber", 0.40, 0.35, Z + 2.52, 0.22, 0.22, 0.12, segs=18, axis="X")
    for s in (-1, 1):
        k.beam("#B98C55", (0.40, 0.35 + s * 0.1, Z + 2.5), (0.40 + s * 0.22, 0.76, Z + 0.62), 0.10, 0.03)
    for x in (2.55, 4.4):
        k.cyl("iron", x, -0.7, Z + 2.72, 0.014, 0.014, 0.5, segs=6)
        k.lathe(PRESS, x, -0.7, Z + 2.38, [(0.22, 0), (0.18, 0.06), (0.05, 0.13)], segs=16)
        k.ball("glow", x, -0.7, Z + 2.37, 0.07, detail=1)


def build_b07(coll):
    """Build B7 inside the Slot 1 bounds."""
    k = Kit(coll, "B07", seed=7)
    _room(k)
    _linotype(k, -3.75, 1.20)
    _web_press(k)
    _columbian(k, 3.72, 1.20)
    _guillotine(k, 3.6, -0.95)
    _drawing_table(k, 1.2, -0.95)
    _imposing_stone(k, -1.2, -0.95)
    _type_case(k, -3.6, -0.95)
    _walls(k)
    k.finish()
    gaslight(coll, "B07_Gaslight", energy=105.0)
