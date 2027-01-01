"""What the Loving Cup Pottery makes and is made of: its kit with the materials of clay, and cups, plates, pots and saggars.

Ware is drawn larger than life, or the pen would close it up: a cup is as high as a hand is long.
"""

from __future__ import annotations

import math

from mathutils import Vector

import engraving_style as es
from district_cutaways import _arch_kit as ak
from district_cutaways.ch13_hope_brewery import BreweryKit

CLAY = "wetclay"        # as it comes from the pit and off the wheel
SLIP = "slip"           # clay stirred into water
BISCUIT = "biscuit"     # fired once
GLAZE = "glaze"         # fired twice, white and shining
COBALT = "cobalt"       # the blue of the firm, on its ware and its woodwork
SAGGAR = "saggar"       # the rough boxes in which ware is fired
KILN = "kilnbrick"
TILE = "rooftile"
PLANK, PALE_OAK = "oak", "#B08D60"

# Materials with a name of their own: (name, color). The pen lays bricks on whatever is called Brick.
OWN = {
    CLAY: ("CH14_WetClay", "#A08F84"), SLIP: ("CH14_Slip", "#CDBFAE"), BISCUIT: ("CH14_Biscuit", "#E9CFB0"), GLAZE: ("CH14_Glaze", "#F2F4F2"),
    COBALT: ("CH14_Cobalt", "#2F55A4"), SAGGAR: ("CH14_Saggar", "#C58F5C"), KILN: ("CH14_KilnBrick", "#B4664A"), TILE: ("CH14_RoofTile", "#C4714C"),
}


class PotteryKit(BreweryKit):
    """`BreweryKit` plus clay in all its states, and tiled roofs."""

    def finish(self) -> None:
        for key in [q for q in self._bms if q[0] in OWN]:
            bm = self._bms.pop(key)
            name, color = OWN[key[0]]
            mat = es.make_engraved_material(name, es.hex_to_linear_rgb(color), hatch_scale=18.0, hatch_strength=0.3)
            ak.new_mesh_obj(f"{self.prefix}_{key[0]}", bm, self.coll, mat, smooth=key[1])
        super().finish()

    def text(self, string, x, y, z, size=0.3, mat="charcoal", **more) -> None:
        """Lettering is made outside `_bms`, so a material of `OWN` goes there by its color."""
        super().text(string, x, y, z, size=size, mat=OWN[mat][1] if mat in OWN else mat, **more)

    def tiles(self, a, b, c, d, n) -> None:
        """Roof slope of `n` courses of clay tiles. `a` to `b` is its lower edge as seen from outside, `d` to `c` the upper."""
        a, b, c, d = (Vector(p) for p in (a, b, c, d))
        out = (b - a).cross(d - a).normalized()
        self.plate(TILE, (a, b, c, d), 0.02)
        for i in range(n):
            la, lb, ua, ub = a.lerp(d, i / n), b.lerp(c, i / n), a.lerp(d, (i + 1) / n), b.lerp(c, (i + 1) / n)
            self._course(TILE, la, lb, ub, ua, out, 0.060)
            wide = (lb - la).length
            for _ in range(round(wide / 0.7)):  # here and there one that was replaced, or sits a little proud
                u, w = self.rng.uniform(0.02, 0.94), 0.18 / wide
                p, q = la.lerp(lb, u), la.lerp(lb, min(0.99, u + w))
                self._course(self.rng.choice((TILE, TILE, "terracotta", SAGGAR)), p, q, ua.lerp(ub, min(0.99, u + w)), ua.lerp(ub, u), out, 0.075)


def on(x, y, r, degrees) -> tuple:
    """The point at `degrees` on a circle around `(x, y)`; 270 is toward the viewer."""
    a = math.radians(degrees)
    return x + r * math.cos(a), y + r * math.sin(a)


# ---- ware -------------------------------------------------------------------------------------------------------
def loop(k, mat, x, y, z, rx, rz, side, t) -> None:
    """An ear: half a ring that stands out to `side` of `(x, y, z)`."""
    pts = [(x + side * rx * math.sin(math.pi * i / 7), y, z + rz * math.cos(math.pi * i / 7)) for i in range(8)]
    k.tube(mat, pts, t, segs=6, joints=False)


def cup(k, x, y, z, s=1.0, mat=CLAY, ears=(1,), band=None) -> None:
    """A cup 0.17 high with its foot on `z`. `ears` are the sides that have a handle."""
    k.lathe(mat, x, y, z, [(0.040 * s, 0), (0.044 * s, 0.012 * s), (0.036 * s, 0.026 * s), (0.070 * s, 0.065 * s), (0.082 * s, 0.17 * s), (0.070 * s, 0.17 * s), (0.055 * s, 0.10 * s)], segs=12)
    if band:
        k.cyl(band, x, y, z + 0.145 * s, 0.083 * s, 0.085 * s, 0.022 * s, segs=12)
    for side in ears:
        loop(k, mat, x + side * 0.074 * s, y, z + 0.100 * s, 0.050 * s, 0.045 * s, side, 0.012 * s)


def plates(k, x, y, z, n, r=0.17, mat=BISCUIT, rim=None) -> None:
    """A pile of `n` plates."""
    for i in range(n):
        k.lathe(mat, x, y, z + i * 0.030, [(r * 0.50, 0), (r * 0.62, 0.012), (r, 0.034), (r * 0.99, 0.042), (r * 0.5, 0.020)], segs=18)
    if rim:
        k.cyl(rim, x, y, z + n * 0.030 + 0.012, r * 1.01, r * 1.01, 0.008, segs=18)


VASE = [(0.34, 0), (0.38, 0.04), (0.30, 0.09), (0.62, 0.26), (0.78, 0.46), (0.68, 0.64), (0.34, 0.80), (0.28, 0.88), (0.46, 1.0)]


def vase(k, x, y, z, h=0.5, mat=CLAY, wide=0.40, bands=()) -> None:
    """A vase `h` high; `bands` are `(height, thickness, material)` in parts of it."""
    k.lathe(mat, x, y, z, [(r * h * wide, v * h) for r, v in VASE], segs=18)
    for at, thick, band in bands:
        for (ra, va), (rb, vb) in zip(VASE, VASE[1:]):
            if va <= at <= vb:
                k.cyl(band, x, y, z + at * h, (ra + (rb - ra) * (at - va) / (vb - va)) * h * wide + 0.006, (ra + (rb - ra) * (at - va) / (vb - va)) * h * wide + 0.006, thick * h, segs=18)
                break


def jug(k, x, y, z, s=1.0, mat=BISCUIT, side=1, band=None) -> None:
    k.lathe(mat, x, y, z, [(0.075 * s, 0), (0.11 * s, 0.05 * s), (0.12 * s, 0.13 * s), (0.075 * s, 0.24 * s), (0.085 * s, 0.30 * s), (0.065 * s, 0.30 * s)], segs=14)
    k.prism(mat, [(x - side * 0.06 * s, z + 0.30 * s), (x - side * 0.13 * s, z + 0.305 * s), (x - side * 0.07 * s, z + 0.23 * s)], y - 0.03 * s, y + 0.03 * s)
    loop(k, mat, x + side * 0.085 * s, y, z + 0.185 * s, 0.075 * s, 0.085 * s, side, 0.016 * s)
    if band:
        k.cyl(band, x, y, z + 0.13 * s, 0.123 * s, 0.123 * s, 0.03 * s, segs=14)


def teapot(k, x, y, z, s=1.0, mat=CLAY, side=1, band=None) -> None:
    """Its spout points away from `side`, where the handle is."""
    k.lathe(mat, x, y, z, [(0.08 * s, 0), (0.14 * s, 0.06 * s), (0.155 * s, 0.13 * s), (0.12 * s, 0.21 * s), (0.07 * s, 0.24 * s), (0.05 * s, 0.27 * s), (0.01, 0.28 * s)], segs=16)
    k.ball(mat, x, y, z + 0.30 * s, 0.028 * s, detail=1)
    k.tube(mat, [(x - side * 0.12 * s, y, z + 0.09 * s), (x - side * 0.21 * s, y, z + 0.14 * s), (x - side * 0.26 * s, y, z + 0.24 * s)], 0.026 * s, segs=8)
    loop(k, mat, x + side * 0.13 * s, y, z + 0.14 * s, 0.10 * s, 0.075 * s, side, 0.018 * s)
    if band:
        k.cyl(band, x, y, z + 0.13 * s, 0.158 * s, 0.158 * s, 0.035 * s, segs=16)


def board(k, x, y, z, wide, deep=0.20, mat=PLANK) -> float:
    """A potter's board, and the height of its upper side."""
    k.box(mat, x, y, z + 0.018, wide, deep, 0.036)
    return z + 0.036


def board_of_cups(k, x, y, z, n, mat=CLAY, s=1.0, ears=(1,), band=None, deep=0.20) -> None:
    step = 0.235 * s
    top = board(k, x, y, z, n * step + 0.04, deep)
    for i in range(n):
        cup(k, x + (i - (n - 1) / 2) * step - 0.02 * sum(ears), y, top, s, mat, ears, band)


def willow(k, x, y, z, r=0.22, lean=0.0) -> None:
    """A plate in blue and white that faces the viewer, with a pagoda, a tree and two birds on it. `(x, y, z)` is its middle."""
    k.cyl(GLAZE, x, y, z, r, r * 0.86, 0.035, segs=22, axis="Y", rot=(lean, 0, 0) if lean else None)
    k.ring(COBALT, x, y - 0.022, z, r * 0.90, r * 0.065, segs=20)
    k.ring(COBALT, x, y - 0.022, z, r * 0.62, r * 0.03, segs=16)
    f, q = y - 0.024, r
    k.prism(COBALT, [(x - 0.40 * q, z - 0.28 * q), (x + 0.36 * q, z - 0.28 * q), (x + 0.28 * q, z - 0.38 * q), (x - 0.30 * q, z - 0.38 * q)], f - 0.004, f)
    k.prism(COBALT, [(x - 0.34 * q, z - 0.02 * q), (x - 0.15 * q, z + 0.14 * q), (x + 0.04 * q, z - 0.02 * q)], f - 0.004, f)
    for dx in (-0.25, -0.06):
        k.box(COBALT, x + dx * q, f - 0.002, z - 0.15 * q, 0.06 * q, 0.004, 0.26 * q)
    k.beam(COBALT, (x + 0.20 * q, f, z - 0.28 * q), (x + 0.24 * q, f, z + 0.16 * q), 0.05 * q, 0.004)
    k.ball(COBALT, x + 0.26 * q, f, z + 0.20 * q, 0.15 * q, sy=0.06, detail=1, smooth=False)
    for dx in (-0.22, -0.02):
        k.prism(COBALT, [(x + (dx - 0.09) * q, z + 0.42 * q), (x + dx * q, z + 0.33 * q), (x + (dx + 0.09) * q, z + 0.42 * q), (x + dx * q, z + 0.38 * q)], f - 0.004, f)


def saggar(k, x, y, z, r=0.20, h=0.20, lid=False) -> None:
    """Round box of fireclay with its rim; its foot on `z`."""
    k.cyl(SAGGAR, x, y, z + h / 2, r * 0.97, r, h - 0.012, segs=16)
    k.cyl(SAGGAR, x, y, z + h - 0.030, r * 1.07, r * 1.07, 0.034, segs=16)
    if lid:
        k.cyl(CLAY, x, y, z + h - 0.006, r * 0.9, r * 0.9, 0.02, segs=16)


def bung(k, x, y, z, n, r=0.20, h=0.20) -> float:
    """A stack of `n` saggars, none quite over the other. Returns the height of its top."""
    for i in range(n):
        saggar(k, x + k.rng.uniform(-0.014, 0.014), y + k.rng.uniform(-0.012, 0.012), z + i * h, r, h, lid=i == n - 1)
    return z + n * h


def open_saggar(k, x, y, z, r=0.24, h=0.22, mat=BISCUIT) -> None:
    """A saggar with its front broken away, and the cup in it."""
    k.sweep(SAGGAR, x, y, z, [(r - 0.035, 0), (r, 0), (r, h), (r - 0.035, h)], a0=-20, a1=200, segs=14)
    k.cyl(SAGGAR, x, y, z + 0.015, r, r, 0.03, segs=16)
    cup(k, x - 0.02, y - 0.04, z + 0.03, 0.95, mat)


def lump(k, x, y, z, w=0.24, d=0.20, h=0.18, turn=0.0, mat=CLAY) -> None:
    """A block of clay cut with a wire; its foot on `z`."""
    k.box(mat, x, y, z + h / 2, w, d, h, bevel=0.02, rot=(0, 0, turn))


def heap(k, mat, x, y, z, r, h, n=22, grain=0.09) -> None:
    """Clods on a cone."""
    k.lathe(mat, x, y, z, [(r, 0), (r * 0.72, h * 0.45), (r * 0.30, h * 0.85), (0.02, h * 0.95)], segs=12)
    for _ in range(n):
        a, q = k.rng.uniform(0, math.tau), k.rng.random() ** 0.6
        k.ball(mat, x + math.cos(a) * r * q, y + math.sin(a) * r * q, z + h * (1 - q) + grain * 0.25, grain * k.rng.uniform(0.6, 1.1), detail=1, smooth=False)


def shards(k, x, y, z, spread=0.20, n=6, mats=(GLAZE, COBALT, GLAZE)) -> None:
    """What is left of a plate."""
    for i in range(n):
        a = math.tau * i / n + k.rng.uniform(-0.3, 0.3)
        px, py, w = x + math.cos(a) * spread * k.rng.uniform(0.3, 1.0), y + math.sin(a) * spread * 0.6, k.rng.uniform(0.05, 0.10)
        k.prism(mats[i % len(mats)], [(px, py), (px + w, py + 0.02), (px + w * 0.4, py + w * 0.8)], z + 0.002, z + 0.016, plane="XY")


# ---- carpentry ----------------------------------------------------------------------------------------------------
def table(k, x, y, z, w, d=0.60, h=0.52, top=PLANK, legs="timber") -> float:
    """Stout table with a rail near the floor, and the height of its top."""
    k.box(top, x, y, z + h - 0.035, w, d, 0.07, bevel=0.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box(legs, x + sx * (w / 2 - 0.08), y + sy * (d / 2 - 0.07), z + (h - 0.07) / 2, 0.09, 0.09, h - 0.07)
    k.box(legs, x, y + d / 2 - 0.07, z + 0.14, w - 0.16, 0.05, 0.07)
    k.box(legs, x, y - d / 2 + 0.07, z + h - 0.115, w - 0.16, 0.05, 0.09)
    return z + h


def shelf(k, x, y, z, w, d=0.26, mat=PLANK) -> float:
    """Board on two iron brackets against the wall, and the height of its upper side."""
    k.box(mat, x, y, z, w, d, 0.045)
    for s in (-1, 1):
        k.beam("iron", (x + s * (w / 2 - 0.16), y + d / 2, z - 0.20), (x + s * (w / 2 - 0.16), y - d / 2 + 0.05, z - 0.03), 0.030)
    return z + 0.023


def stool(k, x, y, z, h=0.42, r=0.14) -> None:
    k.cyl(PALE_OAK, x, y, z + h - 0.02, r, r, 0.04, segs=14)
    for i in range(3):
        a = math.tau * i / 3 + 0.5
        k.beam("timber", (x + math.cos(a) * r * 1.1, y + math.sin(a) * r * 1.1, z), (x + math.cos(a) * r * 0.5, y + math.sin(a) * r * 0.5, z + h - 0.03), 0.035)


def flame(k, mat, x, y, z, w, h, lean=0.0) -> None:
    """One tongue of fire, flat to the viewer."""
    side = [(-0.34, 0), (-0.50, 0.20), (-0.42, 0.42), (-0.20, 0.66), (-0.10, 0.82), (0.02, 1.0), (0.10, 0.76), (0.28, 0.58), (0.46, 0.36), (0.48, 0.16), (0.34, 0)]
    k.prism(mat, [(x + a * w + lean * b * b, z + b * h) for a, b in side], y - 0.02, y + 0.02)


def fire_mouth(k, x, y, z, w=0.40, h=0.44, watts=14) -> None:
    """Arched grate that faces the viewer, its front at `y`, with coal and flames in it."""
    r = w / 2
    arc = [(x + math.cos(math.pi * i / 10) * r, z + h - r + math.sin(math.pi * i / 10) * r) for i in range(11)]
    k.prism("cherry", [(x - r, z), (x + r, z)] + arc, y - 0.03, y + 0.02)
    ak.add_arch_ring(k.bm("limestone"), x, y - 0.05, z + h - r, r, r, 0.07, 0.10, segs=7)
    for s in (-1, 1):
        k.box("limestone", x + s * (r + 0.035), y - 0.05, z + (h - r) / 2, 0.07, 0.10, h - r)
    for dx, fw, fh, lean in ((-0.24, 0.40, 0.62, 0.03), (0.22, 0.42, 0.70, -0.03), (0.0, 0.46, 0.84, 0.02)):
        flame(k, "hot", x + dx * w, y - 0.06, z + 0.06, fw * w, fh * h, lean)
    for dx, fh in ((-0.12, 0.42), (0.12, 0.50)):
        flame(k, "whitehot", x + dx * w, y - 0.10, z + 0.06, 0.24 * w, fh * h)
    for i in range(6):
        k.ball("coal" if i % 2 == 0 else "hot", x - r * 0.8 + 0.32 * r * i, y - 0.12, z + 0.05, 0.045, detail=1, smooth=False)
    k.box("iron", x, y - 0.15, z + 0.015, w + 0.06, 0.05, 0.05)
    k.light(x, y - 0.5, z + h * 0.6, watts, r=0.18)
