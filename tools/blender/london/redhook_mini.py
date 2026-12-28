"""Red Hook Textile Mills in the London atlas: the mill of `shell.py` seen whole, over a busy quay.

`build_redhook_mini()` fills `LDN_RedHook`, centred on `DISTRICTS[0]` on the north bank of the Thames:

  - quay with a timber jetty, a derrick, bale carts, porters and stacked cotton
  - cellar arches in the brick plinth of the mill, glowing from within
  - polychrome weaving shed with four arched windows, a sawtooth north-light roof and the iron lift tower
  - on the roof the painted sign, the clock turret and the water tank; behind them the stack and its smoke
"""

from __future__ import annotations

import math
import os
import sys

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
for _p in (_BLENDER_DIR, _THIS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import london_coords as LC

_SPEC = LC.DISTRICTS[0]
CX, CY = _SPEC.x, _SPEC.y

QUAY_Z = 0.07
DECK_Z = 0.50            # top of the plinth, the mill's ground floor
PLINTH = (1.38, -0.96, 0.94)   # half width, front, back
HALL = (1.12, -0.62, 0.68)
EAVES_Z, RIDGE_Z = 1.50, 1.96
STACK = (0.92, 0.50)
STACK_TOP = 3.24
LIFT = (-1.22, -0.36)
GREEN, SIGN_GREEN, GOLD = "#4E6A5E", "#2F4A44", "#F3DFA6"
CREAM_BRICK, BLUE_BRICK = "#D9C08F", "#5C6470"


def _prism(k, mat, pts, y0, y1) -> None:
    """Solid between `y0` and `y1` from an outline in X and Z, in local coordinates."""
    bm = k.bm(mat)
    front = [bm.verts.new((CX + x, CY + y0, z)) for x, z in pts]
    back = [bm.verts.new((CX + x, CY + y1, z)) for x, z in pts]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((front[i], back[i], back[j], front[j]))


def _box(k, mat, x, y, z, sx, sy, sz, bevel=0.0) -> None:
    k.box(mat, CX + x, CY + y, z, sx, sy, sz, bevel=bevel)


def _arched_panel(k, mat, x, y, z0, w, h, t=0.02) -> None:
    """Round-headed panel of height `h` facing the river."""
    r = w / 2
    zs = z0 + h - r
    pts = [(x - r, z0), (x + r, z0)] + [(x + r * math.cos(math.pi * i / 10), zs + r * math.sin(math.pi * i / 10)) for i in range(11)]
    _prism(k, mat, pts, y - t, y)


def _quay(k, fine) -> None:
    from district_cutaways import _arch_kit as ak

    _box(k, "cobble", 0.02, -1.27, QUAY_Z / 2 - 0.02, 3.20, 0.62, QUAY_Z + 0.04)
    _box(k, "limestone", 0.02, -1.55, QUAY_Z / 2, 3.24, 0.09, QUAY_Z + 0.05, bevel=0.01)
    _box(k, "cobble", 0.06, -0.02, 0.0, 3.00, 2.04, 0.08)
    # Plinth with cellar arches
    hx, y0, y1 = PLINTH
    _box(k, "redbrick", 0, (y0 + y1) / 2, DECK_Z / 2, 2 * hx, y1 - y0, DECK_Z)
    _box(k, "limestone", 0, (y0 + y1) / 2, DECK_Z - 0.015, 2 * hx + 0.09, y1 - y0 + 0.09, 0.06, bevel=0.01)
    _box(k, CREAM_BRICK, 0, y0 - 0.004, 0.15, 2 * hx, 0.02, 0.045)
    for i in range(5):
        x = -1.08 + i * 0.54
        _arched_panel(k, "coal" if i in (1, 3) else "ember", x, y0 - 0.005, 0.06, 0.32, 0.33)
        ak.add_arch_ring(k.bm(CREAM_BRICK), CX + x, CY + y0 - 0.02, 0.23, 0.16, 0.16, 0.05, 0.05, segs=7)
        if i in (0, 2, 4):
            for dx in (-0.08, 0.0, 0.08):
                _box(fine, "iron", x + dx, y0 - 0.035, 0.19, 0.018, 0.02, 0.26)
    # Steps down to the yard on the right
    for s in range(4):
        z = DECK_Z * (1 - (s + 1) / 5)
        _box(k, "limestone", hx + 0.07 + s * 0.10, -0.10, z / 2, 0.11, 0.50, z)


def _hall(k, fine) -> None:
    from district_cutaways import _arch_kit as ak
    from shell import inlay_front

    hx, y0, y1 = HALL
    d, cy = y1 - y0, (y0 + y1) / 2
    _box(k, "terracotta", 0, cy, (DECK_Z + EAVES_Z) / 2, 2 * hx, d, EAVES_Z - DECK_Z)
    for z, m in ((DECK_Z + 0.09, BLUE_BRICK), (DECK_Z + 0.18, CREAM_BRICK), (DECK_Z + 0.86, CREAM_BRICK)):
        _box(k, m, 0, cy, z, 2 * hx + 0.015, d + 0.015, 0.05)
    _box(k, "limestone", 0, cy, EAVES_Z - 0.01, 2 * hx + 0.12, d + 0.12, 0.07, bevel=0.01)
    bay = 2 * hx / 4
    for i in range(4):
        x = -hx + bay * (i + 0.5)
        _arched_panel(k, "glass", x, y0 - 0.005, DECK_Z + 0.24, 0.37, 0.56)
        ak.add_arch_ring(k.bm("limestone"), CX + x, CY + y0 - 0.02, DECK_Z + 0.615, 0.185, 0.185, 0.055, 0.05, segs=7)
        _box(k, "limestone", x, y0 - 0.03, DECK_Z + 0.225, 0.46, 0.06, 0.04)
        for dx in (-0.065, 0.065):
            _box(fine, "iron", x + dx, y0 - 0.03, DECK_Z + 0.45, 0.022, 0.02, 0.42)
        for dz in (0.42, 0.61):
            _box(fine, "iron", x, y0 - 0.03, DECK_Z + dz, 0.36, 0.02, 0.022)
    for i in range(5):
        x = -hx + bay * i
        _box(k, "redbrick", x, y0 - 0.02, (DECK_Z + EAVES_Z) / 2 - 0.02, 0.12, 0.07, EAVES_Z - DECK_Z - 0.04)
        inlay_front(k, CREAM_BRICK, CX + x, CY + y0 - 0.055, DECK_Z + 0.50, 0.08, 0.12, lozenge=True)
    # Loading door, hoist beam and a swinging bale on the east gable
    _box(k, "timber", hx + 0.01, 0.02, DECK_Z + 0.26, 0.04, 0.30, 0.52)
    _box(k, "timber", hx + 0.14, 0.02, EAVES_Z - 0.12, 0.36, 0.06, 0.06)
    fine.tube("rope", [(CX + hx + 0.27, CY + 0.02, EAVES_Z - 0.14), (CX + hx + 0.27, CY + 0.02, DECK_Z + 0.52)], 0.010, segs=6)
    _box(k, "cloth", hx + 0.27, 0.02, DECK_Z + 0.44, 0.17, 0.14, 0.14, bevel=0.02)

    # Sawtooth roof
    ry0, ry1 = y0 - 0.05, y1 + 0.05
    dz = RIDGE_Z - EAVES_Z
    for i in range(4):
        a, b = -hx + bay * i, -hx + bay * (i + 1)
        r = a + bay * 0.68
        _prism(k, "terracotta", [(a, EAVES_Z), (b, EAVES_Z), (r, RIDGE_Z)], y0, y1)
        _prism(k, "slate", [(a, EAVES_Z + 0.01), (r, RIDGE_Z), (r - 0.02, RIDGE_Z + 0.05), (a - 0.02, EAVES_Z + 0.06)], ry0, ry1)
        _prism(k, "glass", [(r, RIDGE_Z), (b, EAVES_Z + 0.02), (b + 0.02, EAVES_Z + 0.04), (r + 0.02, RIDGE_Z + 0.02)], ry0 + 0.04, ry1 - 0.04)
        for j in range(6):
            y = ry0 + 0.03 + j * (ry1 - ry0 - 0.06) / 5
            fine.beam("iron", (CX + r + 0.02, CY + y, RIDGE_Z + 0.02), (CX + b + 0.02, CY + y, EAVES_Z + 0.04), 0.030)
        _box(k, "lead", r, (ry0 + ry1) / 2, RIDGE_Z + 0.03, 0.06, ry1 - ry0 + 0.03, 0.06, bevel=0.01)
        _box(k, "lead", a, (ry0 + ry1) / 2, EAVES_Z + 0.05, 0.07, ry1 - ry0, 0.05)


def _rooftop(k, fine) -> None:
    from district_cutaways import _arch_kit as ak

    # The sign on its stage over the river front
    y, z, w = -0.50, 2.18, 1.84
    x = 0.20
    for i in range(5):
        px = x - w / 2 + 0.08 + i * (w - 0.16) / 4
        fine.beam("iron", (CX + px, CY + y + 0.03, EAVES_Z + 0.05), (CX + px, CY + y + 0.03, z), 0.030)
    _box(k, "umber", x, y, z, w + 0.05, 0.04, 0.32, bevel=0.008)
    _box(k, SIGN_GREEN, x, y - 0.022, z, w, 0.02, 0.27)
    fine.text("RED HOOK MILLS", CX + x, CY + y - 0.04, z - 0.005, size=0.225, mat=GOLD, depth=0.010)

    # Clock and bell turret
    tx, ty = -0.80, 0.14
    _box(k, "redbrick", tx, ty, 1.86, 0.36, 0.36, 0.62)
    _box(k, "limestone", tx, ty, 2.18, 0.43, 0.43, 0.05, bevel=0.008)
    _box(k, CREAM_BRICK, tx, ty, 2.35, 0.33, 0.33, 0.30)
    k.cyl("brass", CX + tx, CY + ty - 0.17, 2.35, 0.125, 0.125, 0.03, segs=20, axis="Y")
    k.cyl("paper", CX + tx, CY + ty - 0.185, 2.35, 0.100, 0.100, 0.02, segs=20, axis="Y")
    fine.beam("coal", (CX + tx, CY + ty - 0.20, 2.35), (CX + tx - 0.045, CY + ty - 0.20, 2.39), 0.018)
    fine.beam("coal", (CX + tx, CY + ty - 0.20, 2.35), (CX + tx + 0.01, CY + ty - 0.20, 2.43), 0.016)
    _box(k, "limestone", tx, ty, 2.52, 0.41, 0.41, 0.05, bevel=0.008)
    for ox in (-0.13, 0.13):
        for oy in (-0.13, 0.13):
            _box(k, GREEN, tx + ox, ty + oy, 2.64, 0.045, 0.045, 0.20)
    k.lathe("brass", CX + tx, CY + ty, 2.56, [(0.085, 0.0), (0.06, 0.06), (0.02, 0.12)], segs=10)
    k.lathe("copperroof", CX + tx, CY + ty, 2.74, [(0.26, 0.0), (0.16, 0.07), (0.06, 0.20), (0.01, 0.36)], segs=4)
    fine.beam("brass", (CX + tx, CY + ty, 3.08), (CX + tx, CY + ty, 3.22), 0.016)

    # Water tank
    wx, wy = 0.42, 0.30
    for ox in (-0.15, 0.15):
        for oy in (-0.10, 0.10):
            fine.beam("iron", (CX + wx + ox, CY + wy + oy, 1.75), (CX + wx + ox, CY + wy + oy, 2.12), 0.030)
    _box(k, "slateblue", wx, wy, 2.22, 0.42, 0.30, 0.20, bevel=0.008)
    for dz in (2.13, 2.31):
        _box(k, "iron", wx, wy, dz, 0.45, 0.33, 0.025)

    # The stack
    sx, sy = STACK
    _box(k, "limestone", sx, sy, DECK_Z + 0.06, 0.60, 0.60, 0.12, bevel=0.01)
    _box(k, "redbrick", sx, sy, 1.24, 0.48, 0.48, 1.30)
    _box(k, "limestone", sx, sy, 1.92, 0.54, 0.54, 0.07, bevel=0.01)
    r_at = lambda q: 0.215 - 0.075 * q
    n = 8
    for i in range(n):
        za, zb = 1.95 + (STACK_TOP - 2.13) * i / n, 1.95 + (STACK_TOP - 2.13) * (i + 1) / n
        k.lathe("redbrick", CX + sx, CY + sy, 0.0, [(r_at(i / n), za), (r_at((i + 1) / n), zb)], segs=14)
        if i:
            k.cyl(CREAM_BRICK if i % 2 else BLUE_BRICK, CX + sx, CY + sy, za, r_at(i / n) + 0.010, r_at(i / n) + 0.008, 0.045, segs=14)
    zc = STACK_TOP - 0.18
    k.lathe(CREAM_BRICK, CX + sx, CY + sy, 0.0, [(0.14, zc), (0.20, zc + 0.06), (0.20, zc + 0.10)], segs=14)
    k.lathe("redbrick", CX + sx, CY + sy, 0.0, [(0.18, zc + 0.10), (0.14, STACK_TOP)], segs=14)
    k.cyl("coal", CX + sx, CY + sy, STACK_TOP + 0.003, 0.11, 0.11, 0.01, segs=14)
    k.smoke(CX + sx + 0.02, CY + sy, STACK_TOP + 0.06, s=0.46, puffs=8, drift=(1.35, 0.25), mat="darksmoke")


def _lift_tower(k, fine) -> None:
    x, y = LIFT
    h = 0.17
    for ox in (-h, h):
        for oy in (-h, h):
            _box(k, GREEN, x + ox, y + oy, 0.98, 0.045, 0.045, 1.90)
    for z in (0.52, 1.00, 1.48, 1.90):
        for oy in (-h, h):
            _box(k, GREEN, x, y + oy, z, 2 * h + 0.04, 0.035, 0.035)
    for za, zb in ((1.00, 1.48), (1.48, 1.90)):
        fine.beam(GREEN, (CX + x - h, CY + y - h, za), (CX + x + h, CY + y - h, zb), 0.022)
        fine.beam(GREEN, (CX + x + h, CY + y - h, za), (CX + x - h, CY + y - h, zb), 0.022)
    _box(k, "brass", x, y, 0.76, 0.26, 0.26, 0.42, bevel=0.02)
    _box(k, "glow", x, y - 0.135, 0.80, 0.17, 0.02, 0.26)
    _prism(k, "slate", [(x - 0.30, 1.95), (x + 0.30, 1.95), (x, 2.16)], y - 0.27, y + 0.27)


def _bales(k, x, y, z, rows=((3, 0.0), (2, 0.13))) -> None:
    """Pyramid of cotton bales."""
    for n, dz in rows:
        for i in range(n):
            _box(k, "cloth" if (i + n) % 2 else "linen", x + (i - (n - 1) / 2) * 0.185, y, z + dz + 0.063, 0.17, 0.14, 0.125, bevel=0.015)


def _quay_life(k, fine) -> None:
    from victorian_kit import LONDON_S as S

    q = QUAY_Z
    # Jetty over the river wall, on piles
    for i in range(7):
        _box(k, "timber", -0.98, -1.42 - i * 0.075, q + 0.02, 0.74, 0.068, 0.035)
    for px in (-1.30, -0.66):
        for py in (-1.62, -1.90):
            k.cyl("umber", CX + px, CY + py, -0.12, 0.040, 0.036, 0.62, segs=8)
    # Derrick swinging a bale ashore
    dx, dy = -0.86, -1.58
    k.cyl("iron", CX + dx, CY + dy, q + 0.07, 0.09, 0.075, 0.09, segs=12)
    fine.beam("oak", (CX + dx, CY + dy, q + 0.05), (CX + dx, CY + dy, q + 0.74), 0.065)
    fine.beam("oak", (CX + dx, CY + dy, q + 0.22), (CX + dx - 0.46, CY + dy - 0.14, q + 0.86), 0.050)
    fine.beam("iron", (CX + dx, CY + dy, q + 0.73), (CX + dx - 0.46, CY + dy - 0.14, q + 0.86), 0.020)
    fine.beam("rope", (CX + dx - 0.46, CY + dy - 0.14, q + 0.86), (CX + dx - 0.46, CY + dy - 0.14, q + 0.44), 0.018)
    _box(k, "cloth", dx - 0.46, dy - 0.14, q + 0.38, 0.19, 0.15, 0.14, bevel=0.02)
    fine.worker(CX - 0.70, CY - 1.60, q + 0.03, face=190, pose="work", coat="indigo", s=S * 1.15)
    # Cotton in stacks, carts and barrows
    _bales(k, -0.28, -1.16, q)
    _bales(k, 1.30, -1.18, q, rows=((2, 0.0), (1, 0.13)))
    fine.cart(CX + 0.20, CY - 1.36, q, face=0, s=S * 1.30, load="bales", body="#7A3E31")
    fine.cart(CX + 1.20, CY - 1.42, q, face=0, s=S * 1.30, load="barrels", body="#3F5A66")
    fine.handcart(CX - 0.42, CY - 1.42, q, face=180, s=S * 1.25, load="bales")
    fine.handcart(CX + 0.62, CY - 1.12, q, face=180, s=S * 1.25, load="bolts")
    for x, y, face, pose, coat, hat in (
        (-0.02, -1.30, 90, "reach", "moss", "cap"),
        (0.84, -1.24, 200, "stand", "coal", "topper"),
        (0.94, -1.22, 160, "stand", "plum", "bowler"),
        (-1.40, -1.20, 330, "carry", "umber", "cap"),
    ):
        fine.worker(CX + x, CY + y, q, face=face, pose=pose, coat=coat, hat=hat, s=S * 1.15)
    fine.worker(CX - 1.20, CY - 1.20, q, face=300, coat="madder", skirt=True, hat="bonnet", s=S * 1.15)
    # On the deck before the windows: hands going in, bales waiting for the lift
    d = DECK_Z + 0.01
    _bales(k, -0.60, -0.80, d, rows=((2, 0.0),))
    for x, y, face, pose, coat, skirt, hat in (
        (-0.10, -0.80, 180, "stride", "slateblue", False, "cap"),
        (0.22, -0.78, 180, "stand", "rose", True, "bonnet"),
        (0.72, -0.82, 270, "stand", "charcoal", False, "topper"),
        (1.02, -0.80, 200, "carry", "umber", False, "cap"),
    ):
        fine.worker(CX + x, CY + y, d, face=face, pose=pose, coat=coat, skirt=skirt, hat=hat, s=S * 1.15)
    for x in (-1.25, 1.27):
        fine.lamp(CX + x, CY - 0.88, d, h=1.9, s=0.20)
    for x in (-1.50, 0.50, 1.55):
        fine.cyl("iron", CX + x, CY - 1.52, q + 0.05, 0.035, 0.028, 0.10, segs=8)


def build_redhook_mini():
    """Build the Red Hook mill and its quay into `LDN_RedHook`, and the people and tackle into `NoInk`."""
    from victorian_kit import Kit

    coll = LC.get_or_create_collection(LC.COLL_REDHOOK, clear=True)
    # Shared by every module of the atlas, so never cleared here: what is in it is coloured but not outlined.
    plain = LC.get_or_create_collection("NoInk", clear=False)
    k, fine = Kit(coll, "RH_Mini"), Kit(plain, "RH_MiniFine", seed=1866)
    _quay(k, fine)
    _hall(k, fine)
    _rooftop(k, fine)
    _lift_tower(k, fine)
    _quay_life(k, fine)
    k.finish()
    fine.finish()
    return coll


if __name__ == "__main__":
    build_redhook_mini()
