"""Fleet Street Press (ch 9) and Thames Telegraph Switchboard (ch 10) in the engraved London atlas (`LDN_PressTel`).

Both match their cutaways: the press is banded red brick with a clock tower, a GAZETTE sign on the roof and a yard of
newspaper vans; the telegraph is a pale stone office under a red lattice tower whose wires run to poles in its yard and
along the streets around it.

At this size a line of ink is as wide as a brick. Buildings, poles and boards are therefore large and plain, and whatever
is finer (people, horses, wheels, wires, insulators, lettering) goes into the `NoInk` collection, which is drawn in
colour without outlines.
"""

from __future__ import annotations

import math
import os
import sys

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
for _p in (_THIS_DIR, _BLENDER_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import london_coords as C
from district_cutaways.ch09_fleet_press import GOLD, PlateKit, newspaper_van
from victorian_kit import LONDON_S as S

_G = 0.045  # top of both yards
_TEAL = "#3F6B69"
_RED = "#A4513B"  # red lead on ironwork
_BRONZE = "#5A3A26"


class _LocalKit(PlateKit):
    """Built around the origin, moved to its district on `finish()`."""

    def __init__(self, coll, prefix, spec, seed):
        super().__init__(coll, prefix, seed)
        self.spec = spec

    def finish(self) -> None:
        for bm in self._bms.values():
            for v in bm.verts:
                v.co.x += self.spec.x
                v.co.y += self.spec.y
        super().finish()


class _Landmark(_LocalKit):
    """The inked shapes, with everything too fine for an outline collected in `fine`."""

    def __init__(self, coll, prefix, spec, seed):
        super().__init__(coll, prefix, spec, seed)
        self.fine = _LocalKit(C.get_or_create_collection("NoInk", clear=False), prefix + "_fine", spec, seed)

    def finish(self) -> None:
        super().finish()
        self.fine.finish()

    def window(self, x, y, z0, w, h, frame="limestone", glass="glass", arched=False) -> None:
        """Window in a wall that faces the viewer, `z0` its sill."""
        self.box(frame, x, y, z0 + h / 2, w + 0.06, 0.03, h + 0.04)
        self.box(glass, x, y - 0.012, z0 + h / 2, w, 0.03, h)
        if arched:
            self.cyl(frame, x, y + 0.004, z0 + h, w / 2 + 0.03, w / 2 + 0.03, 0.03, segs=16, axis="Y")
            self.cyl(glass, x, y - 0.009, z0 + h, w / 2, w / 2, 0.03, segs=16, axis="Y")
        self.fine.box(frame, x, y - 0.03, z0 + h / 2, 0.014, 0.01, h)
        for i in range(1, 3):
            self.fine.box(frame, x, y - 0.03, z0 + h * i / 3, w, 0.01, 0.012)

    def person(self, x, y, face, pose="stand", coat="indigo", hat="topper", **kw) -> None:
        self.fine.worker(x, y, _G, face=face, pose=pose, coat=coat, hat=hat, s=S * 1.1, **kw)

    def wire(self, a, b, sag=0.10, steps=8) -> None:
        pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - sag * 4 * t * (1 - t)) for t in (i / steps for i in range(steps + 1))]
        self.fine.tube("coal", pts, 0.007, segs=4, joints=False)


# ---------------------------------------------------------------------------------------------------------------------
# Fleet Street Press
# ---------------------------------------------------------------------------------------------------------------------
def _fleet_street_press(k: _Landmark) -> None:
    f = k.fine
    # Setted yard with a flagged walk along the front and a wall with a carriage gate towards the street
    k.box("cobble", 0.02, -0.04, 0.0, 2.46, 2.16, 2 * _G)
    k.box("limestone", -0.22, -0.40, _G, 1.94, 0.24, 0.02)
    for x0, x1 in ((-1.21, 0.42), (0.86, 1.25)):
        k.box("limestone", (x0 + x1) / 2, -1.10, _G + 0.03, x1 - x0, 0.07, 0.10)
    for x in (-1.18, 0.42, 0.86, 1.22):
        k.box("redbrick", x, -1.10, _G + 0.10, 0.10, 0.10, 0.22)
        k.box("limestone", x, -1.10, _G + 0.22, 0.14, 0.14, 0.04)

    # Machine house and offices: banded brick, lit press-room arches, the name of the paper across the front
    cx, w, y0, y1 = -0.12, 1.84, -0.28, 0.64
    k.box("redbrick", cx, (y0 + y1) / 2, 0.72, w, y1 - y0, 1.36)
    for z, h in ((0.08, 0.08), (0.80, 0.05), (1.40, 0.09)):
        k.box("limestone", cx, (y0 + y1) / 2, z, w + 0.06, y1 - y0 + 0.06, h)
    for z in (0.92, 1.04, 1.16, 1.28):
        f.box("limestone", cx, (y0 + y1) / 2, z, w + 0.012, y1 - y0 + 0.012, 0.035)
    k.box("cream", 0.10, y0 - 0.02, 0.66, 1.36, 0.03, 0.17)
    f.lettering("THE FLEET", 0.10, y0 - 0.045, 0.66, size=0.165, mat="coal", weight=0.0)
    for i in range(4):
        x = -0.40 + 0.33 * i
        k.window(x, y0, 0.15, 0.22, 0.24, glass="glow", arched=True)
        k.window(x, y0, 0.93, 0.19, 0.33, frame="cream")
    for i in range(2):  # the end wall that can just be seen
        k.box("cream", cx + w / 2 + 0.005, 0.02 + 0.36 * i, 1.10, 0.03, 0.20, 0.32)
        k.box("glass", cx + w / 2 + 0.015, 0.02 + 0.36 * i, 1.10, 0.03, 0.14, 0.27)

    # Slate roof with the composing-room skylights, and the sign standing on the parapet
    yr, half, rise = (y0 + y1) / 2, (y1 - y0) / 2 + 0.05, 0.44
    a = math.atan2(rise, half)
    for side in (-1, 1):
        k.box("slate", cx, yr + side * half / 2, 1.44 + rise / 2, w + 0.02, math.hypot(half, rise), 0.05, rot=(-side * a, 0, 0))
    for end in (-1, 1):
        ex = cx + end * (w / 2 - 0.02)
        k.prism("redbrick", [(ex, y0, 1.43), (ex, y1, 1.43), (ex, yr, 1.43 + rise)], (-end * 0.06, 0, 0))
    k.box("limestone", cx, yr, 1.90, w + 0.04, 0.06, 0.05)
    k.box(GOLD, 0.13, y0 - 0.035, 1.64, 1.42, 0.05, 0.44)
    k.box("#26352F", 0.13, y0 - 0.05, 1.64, 1.36, 0.05, 0.38)
    f.lettering("GAZETTE", 0.13, y0 - 0.09, 1.635, size=0.345, mat=GOLD, weight=0.006, depth=0.015)

    # Clock tower on the corner
    tx, ty, tw = -0.86, -0.16, 0.44
    k.box("redbrick", tx, ty, 1.12, tw, tw, 2.15)
    for z, h in ((0.08, 0.10), (0.80, 0.05), (1.40, 0.07), (1.66, 0.05), (2.16, 0.09)):
        k.box("limestone", tx, ty, z, tw + 0.07, tw + 0.07, h)
    k.cyl("limestone", tx, ty - tw / 2 - 0.01, 1.91, 0.185, 0.185, 0.06, segs=26, axis="Y")
    f.clock(tx, ty - tw / 2 - 0.02, 1.91, 0.165, hour=4, minute=40)
    k.cyl("paper", tx + tw / 2 + 0.01, ty, 1.91, 0.16, 0.16, 0.05, segs=20, axis="X")
    k.window(tx, ty - tw / 2, 0.93, 0.19, 0.33, frame="cream")
    k.window(tx, ty - tw / 2, 0.12, 0.20, 0.32, glass="mahogany", arched=True)
    k.box("limestone", tx, ty - tw / 2 - 0.08, _G + 0.02, 0.36, 0.14, 0.05)
    k.cyl("verdigris", tx, ty, 2.42, 0.33, 0.06, 0.44, segs=4, rot=(0, 0, math.pi / 4))
    k.lathe("brass", tx, ty, 2.62, [(0.05, 0), (0.05, 0.05), (0.015, 0.09), (0.01, 0.26)], segs=8)
    # Engine-house stack behind
    k.chimney(0.56, 0.52, 1.36, h=1.05, r=0.13, s_smoke=0.34)

    # Despatch annexe: loading door, hoist, and newsprint waiting on the dock
    ax = 1.00
    k.box("redbrick", ax, 0.22, 0.44, 0.44, 0.78, 0.80)
    k.box("limestone", ax, 0.22, 0.86, 0.50, 0.84, 0.06)
    k.box("lead", ax, 0.22, 0.90, 0.40, 0.74, 0.04)
    k.box("umber", ax, -0.18, 0.26, 0.28, 0.03, 0.36)
    k.box("weld", ax, -0.185, 0.62, 0.36, 0.03, 0.20)
    f.lettering("1d.", ax, -0.205, 0.62, size=0.19, mat="madder", weight=0.0)
    k.beam("iron", (ax, -0.14, 0.96), (ax, -0.52, 0.96), 0.04)
    f.tube("rope", [(ax, -0.48, 0.96), (ax, -0.48, 0.42)], 0.010, segs=4)
    k.box("timber", ax, -0.36, _G + 0.05, 0.42, 0.30, 0.10)
    for x, z in ((ax - 0.10, 0.23), (ax + 0.10, 0.23), (ax, 0.39)):
        k.cyl("paper", x, -0.40, z, 0.095, 0.095, 0.22, segs=16, axis="Y")
        f.cyl("timber", x, -0.40, z, 0.026, 0.026, 0.25, segs=8, axis="Y")

    # Hoarding along the yard wall, plastered with bills
    k.box("umber", -0.70, -1.04, _G + 0.20, 1.02, 0.04, 0.40)
    for i, (paper, word, ink) in enumerate((("cream", "STORM", "madder"), ("weld", "TEA", "coal"), ("#AFC0B4", "SOAP", "indigo"))):
        k.box(paper, -0.97 + 0.31 * i, -1.065, _G + 0.21, 0.28, 0.02, 0.32)
        f.lettering(word, -0.97 + 0.31 * i, -1.08, _G + 0.21, size=min(0.14, 0.40 / len(word)), mat=ink, weight=0.0, depth=0.004)

    # Vans loading for the early trains, newsvendors, a cab for the editor
    vs = S * 1.25
    newspaper_van(f, 0.62, -0.68, _G, vs, face=180)
    newspaper_van(f, -0.10, -0.86, _G, vs, face=0)
    newspaper_van(f, 0.64, -1.34, 0.02, vs, face=270)
    f.hansom(-0.86, -0.74, _G, face=0, s=S * 1.2)
    k.person(0.92, -0.62, 200, pose="carry", coat="moss", hat="cap")
    k.person(-0.38, -0.44, 280, pose="reach", coat="madder", hat="cap", holds="paper")
    k.person(-0.22, -0.48, 170, coat="charcoal")
    k.person(-0.02, -0.44, 190, coat="plum", hat="bonnet", skirt=True)
    k.person(0.30, -0.46, 0, pose="stride", coat="slateblue", hat="bowler")
    k.person(-1.12, -0.52, 60, pose="stride", coat="umber", hat="bowler")
    for x in (-0.60, 0.40):
        f.lamp(x, -0.55, _G, s=S * 1.7)


# ---------------------------------------------------------------------------------------------------------------------
# Thames Telegraph Switchboard
# ---------------------------------------------------------------------------------------------------------------------
def _bell(k: _Landmark, x, y, z) -> tuple:
    """Porcelain insulator; returns where its wire is tied."""
    k.fine.cyl("paper", x, y, z + 0.035, 0.034, 0.022, 0.07, segs=8)
    return (x, y, z + 0.06)


def _pole(k: _Landmark, x, y, z, h, turn=0.0, w=0.32) -> list:
    """Street pole with two cross-arms set at `turn` degrees. Returns its four outer wire seats."""
    k.cyl("umber", x, y, z + h / 2, 0.026, 0.018, h, segs=7)
    c, s, seats = math.cos(math.radians(turn)), math.sin(math.radians(turn)), []
    for dz in (0.05, 0.18):
        az = z + h - dz
        k.beam("timber", (x - c * w / 2, y - s * w / 2, az), (x + c * w / 2, y + s * w / 2, az), 0.03)
        for q in (-0.44, 0.44):
            seats.append(_bell(k, x + c * w * q, y + s * w * q, az + 0.01))
    return seats


def _telegraph_switchboard(k: _Landmark) -> None:
    f = k.fine
    # Flagged court in two stones inside a low kerb
    k.box("limestone", 0.0, -0.02, 0.0, 2.34, 2.12, 2 * _G - 0.012)
    for i in range(5):
        for j in range(4):
            f.box("sandstone" if (i + j) % 2 else "limestone", -0.92 + 0.46 * i, -0.81 + 0.53 * j, _G - 0.004, 0.46, 0.53, 0.01)
    for sx in (-1, 1):
        k.box("lead", sx * 1.16, -0.02, _G + 0.02, 0.05, 2.12, 0.07)
        k.box("lead", sx * 0.72, -1.07, _G + 0.02, 0.92, 0.05, 0.07)

    # The office: rusticated ground floor, pale stone above, bronze name across the front
    y0, y1, w = -0.28, 0.66, 1.56
    cy, d = (y0 + y1) / 2, y1 - y0
    k.box("sandstone", 0, cy, 0.28, w + 0.08, d + 0.08, 0.48)
    for z in (0.16, 0.28, 0.40):
        f.box("umber", 0, cy, z, w + 0.086, d + 0.086, 0.010)
    k.box("limestone", 0, cy, 0.54, w + 0.14, d + 0.14, 0.05)
    k.box("limestone", 0, cy, 0.86, w, d, 0.62)
    k.box("cream", 0, y0 - 0.02, 1.13, w - 0.04, 0.04, 0.20)
    f.lettering("TELEGRAPH", 0, y0 - 0.05, 1.13, size=0.20, mat=_BRONZE, weight=0.0)
    k.box("limestone", 0, cy, 1.27, w + 0.16, d + 0.16, 0.08)
    k.box("lead", 0, cy, 1.32, w + 0.06, d + 0.06, 0.04)
    for i in range(5):
        x = -0.60 + 0.30 * i
        k.window(x, y0, 0.63, 0.15, 0.32, frame="sandstone")
        if i != 2:
            k.window(x, y0 - 0.04, 0.14, 0.17, 0.20, frame="limestone", glass="glow", arched=True)
    k.box("limestone", 0, y0 - 0.10, 0.28, 0.32, 0.18, 0.48)
    k.box("limestone", 0, y0 - 0.12, 0.545, 0.40, 0.26, 0.06)
    k.window(0, y0 - 0.19, 0.07, 0.17, 0.27, frame="cream", glass=_TEAL, arched=True)
    k.box("limestone", 0, y0 - 0.27, _G + 0.02, 0.42, 0.18, 0.04)

    # Relay tower: red-leaded lattice on a stone base, three pairs of long arms, a signal lamp on top
    ty, z0, z1, r0, r1, tiers = 0.20, 1.40, 4.06, 0.36, 0.07, 7
    k.box("limestone", 0, ty, 1.38, 0.88, 0.80, 0.10)
    r_at = lambda t: r1 + (r0 - r1) * (1 - t) ** 1.35
    corners = lambda t: [(sx * r_at(t), ty + sy * r_at(t), z0 + (z1 - z0) * t) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(tiers):
        a, b = corners(i / tiers), corners((i + 1) / tiers)
        for j in range(4):
            n = (j + 1) % 4
            f.beam(_RED, a[j], b[j], 0.060)
            f.beam(_RED, b[j], b[n], 0.032)
            f.beam(_RED, a[j], b[n], 0.024)
            f.beam(_RED, a[n], b[j], 0.024)
    k.box("timber", 0, ty, 2.18, 0.74, 0.74, 0.05)
    f.worker(0.24, ty - 0.30, 2.205, face=250, pose="reach", coat="indigo", hat="cap", s=S * 1.1)
    k.lathe("glow", 0, ty, z1, [(0.07, 0), (0.09, 0.10), (0.07, 0.14)], segs=8)
    k.lathe("iron", 0, ty, z1 + 0.14, [(0.10, 0), (0.03, 0.08), (0.008, 0.26)], segs=8)
    arms = []
    for z, half in ((2.58, 0.86), (3.02, 0.70), (3.46, 0.52)):
        k.beam("timber", (-half, ty - 0.10, z), (half, ty - 0.10, z), 0.05)
        for s in (-1, 1):
            f.beam(_RED, (s * half * 0.72, ty - 0.10, z), (s * 0.08, ty - 0.10, z - 0.22), 0.026)
        arms.append([_bell(k, half * q, ty - 0.10, z + 0.02) for q in (-0.96, -0.66, 0.66, 0.96)])
    # Standards and instrument huts on the roof
    roof = []
    for sx in (-1, 1):
        k.cyl("umber", sx * 0.66, 0.30, 1.66, 0.024, 0.018, 0.68, segs=7)
        for z in (1.94, 1.80):
            k.box("timber", sx * 0.66, 0.29, z, 0.26, 0.03, 0.03)
            roof.append([_bell(k, sx * 0.66 + q, 0.28, z + 0.01) for q in (-0.10, 0.10)])
        k.box("mahogany", sx * 0.60, -0.06, 1.44, 0.18, 0.18, 0.20)
        k.box("slate", sx * 0.60, -0.06, 1.56, 0.24, 0.24, 0.04)

    # Poles in the court, and more along the kerbs of the streets around
    near = [_pole(k, x, y, 0.0, h, turn) for x, y, h, turn in ((-1.06, -0.92, 1.30, 20), (1.06, -0.92, 1.30, -20), (1.06, 0.90, 1.45, 30), (-1.06, 0.90, 1.45, -30))]
    far = [_pole(k, x - k.spec.x, y - k.spec.y, 0.0, 1.35, turn) for x, y, turn in ((-4.12, 7.70, 0), (-7.40, 8.16, 90), (-8.95, 7.20, 0), (-8.95, 5.42, 0))]
    for pole, side in ((near[0], 0), (near[1], 3), (near[2], 3), (near[3], 0)):
        k.wire(arms[0][1 if side == 0 else 2], pole[0], sag=0.14)
        k.wire(arms[0][side], pole[1], sag=0.14)
        k.wire(arms[1][side], pole[3 if side else 2], sag=0.16)
    for pole, side, by in ((far[0], 3, near[2]), (far[1], 0, near[3]), (far[2], 0, near[3]), (far[3], 0, near[0])):
        k.wire(arms[2][side], pole[0], sag=0.22, steps=12)
        k.wire(arms[2][1 if side == 0 else 2], pole[1], sag=0.22, steps=12)
        k.wire(by[2], pole[2], sag=0.10)
    k.wire(far[2][3], far[3][3], sag=0.12)
    for pair, arm in zip(roof, (arms[0][0], arms[1][0], arms[0][3], arms[1][3])):
        for seat in pair:
            k.wire(seat, arm, sag=0.05)

    # Court: drums of cable, spare poles, the linesmen's wagon, messengers
    for x, y in ((-0.88, -0.56), (-0.58, -0.62)):
        k.cyl("coal", x, y, _G + 0.13, 0.09, 0.09, 0.15, segs=16, axis="Y")
        for dy in (-0.08, 0.08):
            k.cyl("oak", x, y + dy, _G + 0.13, 0.13, 0.13, 0.025, segs=18, axis="Y")
    for dy, z in ((0.0, 0.03), (0.065, 0.03), (0.13, 0.03), (0.032, 0.085), (0.097, 0.085)):
        k.cyl("timber", 0.80, -0.72 + dy, _G + z, 0.03, 0.026, 0.58, segs=8, axis="X")
    f.cart(0.40, -0.90, _G, face=180, s=S * 1.25, load="crates", body="#466A8E")
    f.hansom(-0.60, -1.26, 0.02, face=0, s=S * 1.2)
    k.person(-0.30, -0.66, 200, pose="stride", coat="indigo", hat="cap", holds="paper")
    k.person(0.14, -0.62, 270, coat="plum", hat="bonnet", skirt=True)
    k.person(0.30, -0.60, 200, coat="charcoal")
    k.person(0.62, -0.50, 0, pose="work", coat="moss", hat="cap")
    k.person(-0.74, -0.86, 80, pose="push", coat="umber", hat="cap")
    for x in (-0.36, 0.36):
        f.lamp(x, -0.50, _G, s=S * 1.7)


def build_press_telegraph():
    """Build both landmarks into `LDN_PressTel`, their fine detail into `NoInk`."""
    coll = C.get_or_create_collection(C.COLL_PRESS_TEL, clear=True)
    for chapter, prefix, build in ((9, "LDN_Press", _fleet_street_press), (10, "LDN_Telegraph", _telegraph_switchboard)):
        k = _Landmark(coll, prefix, C.DISTRICTS[chapter], seed=1850 + chapter)
        build(k)
        k.finish()
    return coll


if __name__ == "__main__":
    build_press_telegraph()
