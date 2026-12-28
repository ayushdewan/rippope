"""Red Hook basement B6: the chemical works.

White-glazed brick and acid-proof paving. Sulphur comes in by the lift and burns to vitriol in the lead chamber; the
great copper still and its worm, the retort furnace, the balance room, the bluestone tanks and the soap pan follow.
"""

from __future__ import annotations

import math

import coords
from victorian_kit import Kit
from district_cutaways import _arch_kit as ak
from redhook_basements.b05_archives import gaslight, plate

Z = coords.SLOT1_Z_FLOOR
COPPER, GLAZE, LEAD = "#CF8148", "#DFE5D0", "#A9B4B8"
ACID, AMBER, BLUE, RED, VIOLET = "#A6CB3C", "#E6B030", "#3F8FCB", "#C9483B", "#83559F"


def _room(k) -> None:
    for j in range(7):
        k.box("#D2C091" if j % 2 else "#C6B27F", 0, -1.70 + 0.6 * j, Z + 0.012, 10.8, 0.585, 0.024)
        for i in range(10):
            k.box("#8F8260", -5.1 + 1.1 * i + 0.5 * (j % 2), -1.70 + 0.6 * j, Z + 0.025, 0.02, 0.58, 0.004)
    k.box("slate", 0.1, 0.12, Z + 0.028, 10.2, 0.26, 0.03)
    k.box(ACID, 0.1, 0.12, Z + 0.046, 10.1, 0.15, 0.012)
    k.box(GLAZE, 0, 2.17, Z + 1.2, 10.8, 0.05, 2.4)
    k.box("#6F9C86", 0, 2.13, Z + 0.34, 10.8, 0.05, 0.68)
    k.box("#3E6A58", 0, 2.11, Z + 0.70, 10.8, 0.06, 0.07)
    for j in range(6):
        k.box("#B9C4A8", 0, 2.142, Z + 0.74 + 0.24 * j, 10.8, 0.008, 0.012)
        for i in range(18):
            k.box("#B9C4A8", -5.3 + 0.6 * i + 0.3 * (j % 2), 2.142, Z + 0.86 + 0.24 * j, 0.012, 0.008, 0.24)
    k.box(GLAZE, -5.37, 0.8, Z + 1.3, 0.06, 2.7, 2.6)
    # Lead gas main along the wall, with its drop to every furnace
    k.cyl(LEAD, 0, 2.02, Z + 1.86, 0.085, 0.085, 10.6, segs=12, axis="X")
    for x in (-4.9, -2.35, 0.1, 2.4, 4.7):
        k.cyl("iron", x, 2.02, Z + 1.86, 0.115, 0.115, 0.07, segs=12, axis="X")


def _sulphur(k, x, y) -> None:
    k.heap("sulphur", x, y + 0.08, Z + 0.02, r=0.66, h=0.56, n=34)
    k.worker(x - 0.86, y + 0.02, Z, face=0, pose="push", coat="umber", hat="cap", apron="tan")
    k.beam("timber", (x - 0.52, y + 0.02, Z + 0.86), (x - 0.10, y - 0.16, Z + 0.42), 0.04)
    k.box("iron", x - 0.02, y - 0.20, Z + 0.36, 0.24, 0.2, 0.03, rot=(0, math.radians(35), 0))
    for dx, dy, m in ((0.86, 0.10, ACID), (1.20, -0.22, AMBER), (0.80, -0.42, "glassgreen")):
        k.carboy(x + dx, y + dy, Z + 0.02, s=1.05, fill=m)


def _lead_chamber(k, x, y) -> None:
    """The acid chamber: a room of soldered lead sheets hung in a timber frame, with a glass to watch the fumes."""
    w, d, z0, z1 = 1.75, 0.80, 0.42, 1.74
    k.box(LEAD, x, y + 0.25, Z + (z0 + z1) / 2, w, d, z1 - z0)
    for dx in (-0.29, 0.29):
        k.box("lead", x + dx, y - 0.155, Z + (z0 + z1) / 2, 0.04, 0.03, z1 - z0)
    for dx in (-w / 2 - 0.04, w / 2 + 0.04):
        k.box("oak", x + dx, y - 0.16, Z + 0.93, 0.10, 0.10, 1.86)
        k.box("oak", x + dx, y + 0.62, Z + 0.93, 0.10, 0.10, 1.86)
    for h in (0.38, 1.79):
        k.box("oak", x, y - 0.16, Z + h, w + 0.32, 0.12, 0.10)
    k.cyl("brass", x, y - 0.17, Z + 1.18, 0.30, 0.30, 0.05, segs=22, axis="Y")
    k.cyl(ACID, x, y - 0.20, Z + 1.18, 0.245, 0.245, 0.03, segs=22, axis="Y")
    for dx, dz, r in ((-0.09, 0.05, 0.09), (0.07, -0.04, 0.10), (0.03, 0.12, 0.07)):
        k.ball("#D9E39A", x + dx, y - 0.21, Z + 1.18 + dz, r, sy=0.25, detail=1)
    k.sign("VITRIOL", x, y - 0.20, Z + 0.62, 1.05, 0.26, board="sulphur", ink="coal", size=0.21)
    # Sulphur burner underneath and the acid run-off into a stoneware jar
    k.box("redbrick", x - 0.30, y + 0.10, Z + 0.17, 0.80, 0.5, 0.32)
    k.box("ember", x - 0.30, y - 0.16, Z + 0.16, 0.42, 0.03, 0.18)
    k.tube(LEAD, [(x + 0.55, y - 0.18, Z + 0.52), (x + 0.55, y - 0.32, Z + 0.46), (x + 0.55, y - 0.32, Z + 0.34)], 0.035)
    k.lathe("tan", x + 0.55, y - 0.32, Z, [(0.12, 0), (0.17, 0.08), (0.16, 0.22), (0.08, 0.30)], segs=12)


def _still(k, x, y) -> None:
    """The great pot still in its brick furnace, its swan neck reaching over to the worm tub."""
    k.box("terracotta", x, y + 0.05, Z + 0.24, 1.50, 1.0, 0.48)
    k.box("cream", x, y + 0.05, Z + 0.50, 1.60, 1.08, 0.06)
    k.box("ember", x, y - 0.465, Z + 0.20, 0.44, 0.02, 0.26)
    ak.add_arch_ring(k.bm("cream"), x, y - 0.47, Z + 0.30, 0.24, 0.12, 0.07, 0.05, segs=10)
    for i in range(3):
        k.box("iron", x - 0.12 + 0.12 * i, y - 0.485, Z + 0.21, 0.03, 0.02, 0.28)
    prof = [(0.56, 0.52), (0.66, 0.66), (0.67, 0.80), (0.58, 0.98), (0.36, 1.12), (0.20, 1.20), (0.16, 1.26), (0.25, 1.36), (0.24, 1.46), (0.13, 1.56), (0.11, 1.72)]
    k.lathe(COPPER, x, y + 0.02, Z, prof, segs=26, smooth=True)
    for h, r in ((0.70, 0.685), (1.21, 0.21), (1.56, 0.15)):
        k.cyl("brass", x, y + 0.02, Z + h, r, r, 0.045, segs=26)
    k.cyl("brass", x - 0.22, y - 0.44, Z + 0.98, 0.13, 0.13, 0.05, segs=14, axis="Y", rot=(math.radians(-35), 0, 0))
    neck = [(x + 1.85 * t, y + 0.02, Z + 1.72 + 0.34 * math.sin(math.pi * min(1.0, 0.12 + t * 1.05)) - 0.75 * max(0.0, t - 0.35)) for t in (i / 11 for i in range(12))]
    k.tube(COPPER, [(x, y + 0.02, Z + 1.66), neck[0]], 0.12, segs=12)
    k.ball(COPPER, *neck[0], 0.12)
    for i, (a, b) in enumerate(zip(neck, neck[1:])):
        k.tube(COPPER, [a, b], 0.115 - 0.005 * i, segs=12)
        k.ball(COPPER, *b, 0.112 - 0.005 * i, detail=2)
    k.gauge(x + 0.36, y - 0.52, Z + 0.86, r=0.12)
    k.beam("brass", (x + 0.36, y - 0.40, Z + 0.86), (x + 0.36, y - 0.52, Z + 0.86), 0.05)


def _worm_tub(k, x, y) -> None:
    """Worm tub with the front staves left off, so that the coil shows in its cold water."""
    r, h = 0.60, 1.18
    for i in range(13):
        a = math.radians(8 + 164 * i / 12)
        k.box("oak" if i % 2 else "timber", x + r * math.cos(a), y + r * math.sin(a) * 0.8, Z + h / 2, 0.07, 0.17, h, rot=(0, 0, a))
    k.cyl("timber", x, y, Z + 0.07, r, r, 0.14, segs=24)
    k.cyl("water", x, y, Z + 0.15, r * 0.94, r * 0.94, 0.02, segs=24)
    k.box("#B5DCE2", x, y + 0.36, Z + 0.64, 1.10, 0.03, 0.98)
    pts = [(x + 0.40 * math.cos(t), y + 0.32 * math.sin(t), Z + 1.20 - 0.86 * i / 42) for i, t in ((i, 0.9 + i * 2 * math.pi / 12) for i in range(43))]
    k.tube("#E09A5E", pts, 0.062, segs=8, joints=False)
    for zz in (0.12, 1.12):
        for s in (-1, 1):
            k.box("iron", x + s * 0.62, y - 0.1, Z + zz, 0.05, 0.30, 0.06)
    # Spirit runs out into a glass receiver
    k.tube(COPPER, [pts[-1], (x + 0.50, y - 0.44, Z + 0.30), (x + 0.62, y - 0.60, Z + 0.52), (x + 0.80, y - 0.60, Z + 0.50), (x + 0.80, y - 0.60, Z + 0.40)], 0.035, segs=7)
    k.carboy(x + 0.80, y - 0.60, Z + 0.02, s=0.9, fill=AMBER, basket=True)
    k.worker(x - 1.02, y - 0.42, Z, face=30, pose="work", coat=BLUE, hat="cap", apron="tan")


def _retort(k, x, y, z, fill) -> None:
    k.ball(fill, x, y, z + 0.17, 0.185)
    k.ball("#F3F1DE", x - 0.07, y - 0.15, z + 0.24, 0.045, detail=1)
    pts = [(x + 0.02, y, z + 0.32), (x + 0.12, y, z + 0.42), (x + 0.24, y, z + 0.38), (x + 0.36, y - 0.02, z + 0.16)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        k.tube("glass", [a, b], 0.065 - 0.014 * i, segs=8)
    k.lathe(fill, x + 0.37, y - 0.02, z, [(0.09, 0), (0.09, 0.03), (0.03, 0.13), (0.03, 0.18)], segs=10)


def _retort_furnace(k, x, y) -> None:
    k.box("terracotta", x, y + 0.22, Z + 0.32, 2.05, 0.68, 0.64)
    k.box("cream", x, y + 0.20, Z + 0.67, 2.15, 0.76, 0.06)
    for i in range(3):
        fx = x - 0.66 + 0.66 * i
        k.box("ember", fx, y - 0.125, Z + 0.28, 0.36, 0.02, 0.30)
        ak.add_arch_ring(k.bm("cream"), fx, y - 0.13, Z + 0.42, 0.18, 0.12, 0.07, 0.05, segs=10)
        for s in (-0.07, 0.07):
            k.box("iron", fx + s, y - 0.145, Z + 0.30, 0.03, 0.02, 0.34)
    for i, m in enumerate((ACID, RED, BLUE, AMBER)):
        _retort(k, x - 0.82 + 0.50 * i, y + 0.10, Z + 0.70, m)
    # Hood above, carried up to the gas main, and the shelf of reagents under it
    plate(k, "verdigris", [(x - 1.05, Z + 1.60), (x + 1.05, Z + 1.60), (x + 0.45, Z + 2.02), (x - 0.45, Z + 2.02)], y + 0.62, 0.5)
    k.box("brass", x, y + 0.35, Z + 1.58, 2.14, 0.06, 0.06)
    k.worker(x - 1.12, y - 0.32, Z, face=30, pose="work", coat=RED, hat="none", apron="linen")


def _balance(k, x, y) -> None:
    k.bench(x, y, Z, w=1.55, d=0.60, h=0.48, mat="mahogany")
    top = Z + 0.52
    bx = x - 0.28
    k.box("mahogany", bx, y + 0.05, top + 0.05, 0.72, 0.34, 0.09)
    for dx in (-0.34, 0.34):
        k.box("mahogany", bx + dx, y - 0.10, top + 0.32, 0.04, 0.04, 0.50)
    k.box("mahogany", bx, y + 0.05, top + 0.58, 0.76, 0.36, 0.05)
    k.box("#E4EEE8", bx, y + 0.20, top + 0.32, 0.68, 0.02, 0.48)
    k.beam("brass", (bx, y, top + 0.08), (bx, y, top + 0.48), 0.05)
    k.beam("brass", (bx - 0.25, y - 0.02, top + 0.47), (bx + 0.25, y - 0.02, top + 0.43), 0.045)
    for dx, z1 in ((-0.24, 0.47), (0.24, 0.43)):
        k.lathe("brass", bx + dx, y - 0.02, top + z1 - 0.28, [(0.03, 0), (0.10, 0.045)], segs=10)
        for s in (-0.07, 0.07):
            k.beam("brass", (bx + dx + s, y - 0.02, top + z1 - 0.23), (bx + dx, y - 0.02, top + z1), 0.014)
    for dx, m, h in ((0.24, BLUE, 0.30), (0.45, RED, 0.24), (0.66, ACID, 0.32)):
        k.lathe(m, x + dx, y - 0.05, top, [(0.10, 0), (0.095, 0.05), (0.035, h * 0.65)], segs=12)
        k.lathe("glass", x + dx, y - 0.05, top, [(0.036, h * 0.65), (0.036, h * 0.95), (0.05, h)], segs=10)
    k.worker(x - 0.98, y + 0.16, Z, face=355, pose="work", coat="cream", legs="soot", hat="none")
    k.worker(x + 1.04, y + 0.22, Z, face=200, pose="stand", coat="plum", skirt=True, hat="none", apron="cream", holds="paper")


def _crystals(k, x, y, z, r, n) -> None:
    for i in range(n):
        a, q = k.rng.uniform(0, 6.28), r * k.rng.random() ** 0.5
        s = k.rng.uniform(0.09, 0.17)
        k.box(BLUE if i % 3 else "#7FC0E8", x + q * math.cos(a), y + q * math.sin(a) * 0.6, z + s * 0.5, s * 0.6, s * 0.6, s * 1.4, rot=(k.rng.uniform(-0.6, 0.6), k.rng.uniform(-0.6, 0.6), a))


def _bluestone(k, x, y) -> None:
    """Lead tanks in which blue vitriol grows on strips hung from laths."""
    for dx in (-0.42, 0.42):
        k.box(LEAD, x + dx, y, Z + 0.22, 0.78, 0.86, 0.44)
        k.box("oak", x + dx, y - 0.45, Z + 0.10, 0.80, 0.05, 0.08)
        k.box("#2F78B4", x + dx, y, Z + 0.445, 0.66, 0.74, 0.02)
    for i in range(3):
        k.box("oak", x - 0.66 + 0.24 * i, y, Z + 0.48, 0.05, 0.92, 0.04)
        _crystals(k, x - 0.66 + 0.24 * i, y - 0.2, Z + 0.43, 0.06, 3)
    # A lath lifted clear of the second tank, heavy with crystals
    k.box("oak", x + 0.42, y + 0.06, Z + 0.98, 0.86, 0.05, 0.05)
    for i in range(4):
        cx = x + 0.12 + 0.20 * i
        k.beam("rope", (cx, y + 0.06, Z + 0.97), (cx, y + 0.06, Z + 0.72), 0.02)
        for j in range(3):
            s = 0.13 - 0.02 * j
            k.box(BLUE if (i + j) % 2 else "#7FC0E8", cx + 0.02 * (-1) ** j, y + 0.05, Z + 0.86 - 0.10 * j, s, s, s * 1.1, rot=(0.5, 0.4 * (-1) ** i, 0.7 * j))
    k.worker(x + 1.08, y + 0.08, Z, face=180, pose="reach", coat="teal", hat="bowler", apron="linen", s=0.92)
    _crystals(k, x - 0.02, y - 0.62, Z + 0.02, 0.22, 9)


def _soap_pan(k, x, y) -> None:
    k.cyl("terracotta", x, y, Z + 0.20, 0.72, 0.72, 0.40, segs=26)
    k.lathe(COPPER, x, y, Z, [(0.66, 0.38), (0.72, 0.52), (0.75, 0.53)], segs=26)
    k.cyl("#EFD98E", x, y, Z + 0.545, 0.64, 0.64, 0.03, segs=26)
    for i in range(9):
        a = i * 2.4
        k.ball("#F6EBC2", x + 0.42 * math.cos(a) * (0.4 + 0.07 * i), y + 0.42 * math.sin(a) * (0.4 + 0.07 * i), Z + 0.56, 0.10, sz=0.5, detail=1)
    k.box("ember", x + 0.05, y - 0.715, Z + 0.17, 0.30, 0.04, 0.18)
    k.beam("timber", (x - 0.62, y + 0.10, Z + 1.02), (x + 0.10, y, Z + 0.55), 0.05)
    k.worker(x - 0.94, y + 0.14, Z, face=355, pose="work", coat="moss", hat="cap", apron="cream")
    for i, m in enumerate(("#F1E2A4", "#C9D98F", "#F1E2A4")):
        for j in range(3):
            k.box(m, x + 1.02, y + 0.20, Z + 0.08 + 0.13 * i, 0.36, 0.15, 0.115) if j == 0 else k.box(m, x + 1.02, y + 0.20 - 0.18 * j, Z + 0.08 + 0.13 * i, 0.36, 0.15, 0.115)


def _dressing(k) -> None:
    # Reagent shelves in the gaps of the wall, and the lettering
    for sx, w in ((-2.36, 0.62), (2.34, 0.56)):
        for r in range(3):
            h = 0.95 + 0.29 * r
            k.box("oak", sx, 2.02, Z + h, w, 0.20, 0.04)
            for i in range(3):
                jx = sx - w / 3 + w / 3 * i
                k.cyl((ACID, AMBER, BLUE, RED, "cream", VIOLET, COPPER)[(i * 2 + r * 3) % 7], jx, 1.98, Z + h + 0.10, 0.07, 0.07, 0.16, segs=10)
                k.cyl("umber", jx, 1.98, Z + h + 0.20, 0.045, 0.045, 0.04, segs=8)
    k.sign("ACID", -0.16, 2.09, Z + 1.20, 0.70, 0.30, board="cream", ink=RED, size=0.25)
    # Fumes, and a run of copper pipe overhead
    for x, y, z, s, m in ((-3.4, 1.0, 1.86, 0.42, "#DDE3A6"), (-1.05, -0.9, 0.72, 0.42, "steam")):
        k.smoke(x, y, Z + z, s=s, puffs=5, mat=m)
    for x in (-2.4, 0.1, 2.5):
        k.cyl("iron", x, -0.6, Z + 2.7, 0.014, 0.014, 0.5, segs=6)
        k.lathe("cream", x, -0.6, Z + 2.34, [(0.22, 0), (0.18, 0.06), (0.05, 0.12)], segs=16)
        k.ball("glow", x, -0.6, Z + 2.33, 0.07, detail=1)


def build_b06(coll):
    """Build B6 inside the Slot 1 bounds."""
    k = Kit(coll, "B06", seed=6)
    _room(k)
    _lead_chamber(k, -3.75, 1.15)
    _still(k, -1.2, 1.15)
    _worm_tub(k, 1.10, 1.15)
    _retort_furnace(k, 3.70, 1.15)
    _balance(k, 3.6, -0.95)
    _bluestone(k, 1.2, -0.95)
    _soap_pan(k, -1.2, -0.95)
    _sulphur(k, -3.7, -0.95)
    _dressing(k)
    k.finish()
    gaslight(coll, "B06_Gaslight", energy=105.0, color=(1.0, 0.95, 0.80))
