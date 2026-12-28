"""The Royal Duelling Amphitheatre in the city: a round playhouse on the south bank beside London Bridge (`LDN_Arena`).

The venue for matches between two players, cut open in `district_cutaways/duel_arena.py`. From afar it is known by the same
signs: a striped dome, blue on the left and red on the right, a brick drum with cream courses, four turrets flying the
colours of either side, and a lit doorway with a crowd and cabs before it. It is not one of the thirteen chapters.
"""

from __future__ import annotations

import math
import os
import sys

_BLENDER_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from district_cutaways import _arch_kit as ak  # noqa: E402
from district_cutaways.ch04_railworks import half_disc, prism  # noqa: E402
from london_coords import ARENA, get_or_create_collection  # noqa: E402
from railworks_glass import Mini, _crowd, _flag, _lamp  # noqa: E402
from victorian_kit import LONDON_S  # noqa: E402

BLUE, RED, CREAM, GILT, BRICK = "#4A6D9C", "#B5473B", "#EFE4CA", "#DDB04A", "#B9694C"
R, WALL, RISE = 0.74, 0.52, 0.40  # radius of the drum, its height and the rise of the dome


def _side(x: float) -> str:
    return BLUE if x < 0 else RED


def _on(r, a, z=0.0):
    return r * math.cos(a), r * math.sin(a), z


def _drum(k: Mini) -> None:
    n = 32
    rings = ((0.0, 0.07, R + 0.05, "limestone"), (0.07, 0.24, R, BRICK), (0.24, 0.28, R + 0.02, CREAM), (0.28, 0.44, R, BRICK), (0.44, WALL, R + 0.04, CREAM))
    for z0, z1, r, mat in rings:
        ak.add_cylinder(k.bm(mat), 0, 0, (z0 + z1) / 2, r, r, z1 - z0, segs=n)
    # Two tiers of round-headed windows, lit from within, between slim pilasters
    for i in range(18):
        a = math.radians(-90 + 20 * i + 10)
        if math.sin(a) > 0.55:
            continue  # the back is never seen
        turn = (0, 0, a + math.pi / 2)
        for z, h in ((0.155, 0.10), (0.355, 0.085)):
            k.box("coal" if (i + int(z * 10)) % 3 else "glow", *_on(R + 0.004, a, z), 0.075, 0.02, h, rot=turn)
        b = a + math.radians(10)
        k.box(CREAM, *_on(R + 0.012, b, 0.255), 0.032, 0.032, 0.37, rot=turn)
    # Gas globes round the cornice
    for i in range(28):
        k.fine.ball("glow", *_on(R + 0.055, 2 * math.pi * i / 28, WALL - 0.03), 0.017)


def _dome(k: Mini) -> None:
    gores, rows = 20, 6
    r0 = R - 0.02
    point = lambda a, e: (r0 * math.cos(a) * math.cos(e), r0 * math.sin(a) * math.cos(e), WALL + RISE * math.sin(e))
    for i in range(gores):
        a0, a1 = (2 * math.pi * (i + d) / gores - math.pi / 2 for d in (0, 1))
        bm = k.bm(CREAM if i % 2 else _side(math.cos((a0 + a1) / 2)))
        for j in range(rows):
            q = [point(a, math.pi / 2 * e / rows) for a, e in ((a0, j), (a1, j), (a1, j + 1), (a0, j + 1))]
            bm.faces.new([bm.verts.new(p) for p in (q if j < rows - 1 else q[:3])])
    z = WALL + RISE
    k.cyl(CREAM, 0, 0, z + 0.03, 0.12, 0.11, 0.08)
    k.cyl("glow", 0, 0, z + 0.09, 0.075, 0.075, 0.06)
    k.lathe("copperroof", 0, 0, z + 0.12, [(0.125, 0), (0.10, 0.04), (0.03, 0.09), (0.008, 0.14)], segs=12)
    _flag(k, 0.0, 0.0, z + 0.24, RED, h=0.22, w=0.20)
    _flag(k, 0.0, 0.0, z + 0.24, BLUE, h=0.22, w=-0.20)


def _turrets(k: Mini) -> None:
    for deg in (-152, -28, 152, 28):
        a = math.radians(deg)
        x, y, _ = _on(R + 0.03, a)
        k.cyl(BRICK, x, y, 0.32, 0.105, 0.105, 0.64)
        for z in (0.26, 0.60):
            k.cyl(CREAM, x, y, z, 0.125, 0.125, 0.045)
        k.lathe("copperroof", x, y, 0.62, [(0.125, 0), (0.12, 0.04), (0.06, 0.12), (0.01, 0.19)], segs=12)
        _flag(k, x, y, 0.80, _side(x), h=0.20, w=0.17 if x > 0 else -0.17)


def _porch(k: Mini) -> None:
    """Entrance: one door for each side under a painted sign."""
    y0, y1 = -R - 0.14, -R + 0.10
    k.box("limestone", 0, (y0 + y1) / 2 - 0.02, 0.018, 0.86, 0.34, 0.036)
    k.box(CREAM, 0, (y0 + y1) / 2, 0.22, 0.74, y1 - y0, 0.37)
    for s in (-1, 1):
        prism(k.bm(_side(s)), [(s * 0.18 - 0.105, 0.036), (s * 0.18 + 0.105, 0.036)] + half_disc(s * 0.18, 0.19, 0.105, 8), y0 - 0.014, y0 + 0.01)
        prism(k.bm("glow"), [(s * 0.18 - 0.060, 0.036), (s * 0.18 + 0.060, 0.036)] + half_disc(s * 0.18, 0.17, 0.060, 8), y0 - 0.024, y0)
        k.cyl(CREAM, s * 0.36, y0 - 0.04, 0.20, 0.026, 0.022, 0.34)
        k.sheet(_side(s), (s * 0.46, y0 + 0.10, 0.14), (s * 0.57, y0 + 0.12, 0.14), (s * 0.57, y0 + 0.12, 0.42), (s * 0.46, y0 + 0.10, 0.42), nx=2, nz=1)
    k.cyl(CREAM, 0, y0 - 0.04, 0.20, 0.026, 0.022, 0.34)
    k.box("#34403F", 0, y0 - 0.045, 0.435, 0.84, 0.05, 0.135)
    for dz in (-0.075, 0.075):
        k.box(GILT, 0, y0 - 0.055, 0.435 + dz, 0.88, 0.06, 0.018)
    k.fine.text("DUELLING RING", 0, y0 - 0.075, 0.435, size=0.108, mat="paper")
    prism(k.bm(CREAM), [(-0.44, 0.52), (0.44, 0.52), (0, 0.67)], y0 - 0.05, y0 + 0.06)
    for s in (-1, 1):
        prism(k.fine.bm(_side(s)), [(0, 0.535), (s * 0.34, 0.535), (0, 0.65)], y0 - 0.058, y0 - 0.05)


def build_amphitheatre():
    """Build the Royal Duelling Amphitheatre; returns its collection."""
    coll = get_or_create_collection("LDN_Arena", clear=True)
    k = Mini(coll, "Arena", ARENA[:2], seed=1768, fine_coll=get_or_create_collection("NoInk", clear=False))
    k.cyl("limestone", 0, 0, 0.012, R + 0.16, R + 0.16, 0.024)
    _drum(k)
    _dome(k)
    _turrets(k)
    _porch(k)
    # The house is filling: a queue at each door, cabs setting down, lamps lit
    for s in (-1, 1):
        for i in range(5):
            _crowd(k, 1, s * (0.10 + 0.05 * i), s * (0.16 + 0.05 * i), -R - 0.26 - 0.03 * i, -R - 0.20 - 0.03 * i)
        _lamp(k, s * 0.50, -R - 0.22)
        _lamp(k, s * 0.92, -R - 0.02)
    _crowd(k, 12, -0.95, 0.95, -R - 0.36, -R - 0.12, keep=lambda x, y: abs(x) > 0.42)
    k.fine.hansom(-0.72, -R - 0.40, 0.03, face=0, s=LONDON_S, body="indigo")
    k.fine.hansom(0.62, -R - 0.42, 0.03, face=0, s=LONDON_S, body="madder")
    k.finish()
    return coll


if __name__ == "__main__":
    build_amphitheatre()
