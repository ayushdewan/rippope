"""Red Hook basement B5: the bindery and the pattern-book archive.

An iron library: two tiers of books behind a gallery with a spiral stair. The work runs from the lift round the room:
folding, sewing, pressing, trimming the boards, the card index, the swatch books, gold tooling and marbling.
"""

from __future__ import annotations

import math

import bpy
from mathutils import Vector

import coords
from victorian_kit import Kit
from district_cutaways import _arch_kit as ak

Z = coords.SLOT1_Z_FLOOR
DECK = 0.98
GREEN, GOLD, WOOD = "#5F8A6C", "brass", "mahogany"


def gaslight(coll, name, energy=90.0, color=(1.0, 0.88, 0.68), x=0.0, width=10.0, y=-0.2, z=2.8, aim=(2.0, 0.9)) -> None:
    """Light from the room's own lamps, thrown on the back row and wall, which the slab above keeps in shadow."""
    data = bpy.data.lights.new(name, type="AREA")
    data.shape, data.size, data.size_y, data.energy, data.color = "RECTANGLE", width, 0.5, energy, color
    obj = bpy.data.objects.new(name, data)
    obj.location = (x, y, Z + z)
    obj.rotation_euler = (Vector((x, aim[0], Z + aim[1])) - obj.location).to_track_quat("-Z", "Y").to_euler()
    obj.visible_camera = False
    coords.link_only(obj, coll)


def slope(k, x, y, z, deg):
    """Boxes laid on a desk that rises away from the viewer: `put(mat, u, v, n, su, sv, sn)` in the desk's own plane."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return lambda mat, u, v, n, su, sv, sn: k.box(mat, x + u, y + v * c - n * s, z + v * s + n * c, su, sv, sn, rot=(a, 0, 0))


def plate(k, mat, pts, y, t) -> None:
    """Flat casting or board: the outline `pts` of `(x, z)` pairs, centred on `y` and `t` thick."""
    bm = k.bm(mat)
    front, back = ([bm.verts.new((px, y + d, pz)) for px, pz in pts] for d in (-t / 2, t / 2))
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((front[i], back[i], back[j], front[j]))


def _books(k, x0, x1, y, z, h, w0=0.13) -> None:
    """A shelf of folios in runs of one binding. Volumes are wide: narrower spines drown in the engraver's ink."""
    x = x0
    while x < x1 - w0:
        mat, w = k.rng.choice(("madder", "#7F9A6E", "#5B7FA6", "#C08A4E", "tan", "#97698A", "cream", "vermilion")), k.rng.uniform(1.0, 1.25) * w0
        bh = h * k.rng.uniform(0.76, 0.95)
        for _ in range(k.rng.randint(2, 5)):
            if x + w > x1:
                break
            k.box(mat, x + w / 2, y, z + bh / 2, w * 0.97, 0.2, bh)
            k.box("weld" if mat != "tan" else "madder", x + w / 2, y - 0.105, z + bh * 0.68, w * 0.9, 0.012, 0.055)
            x += w
        x += k.rng.choice((0.0, 0.04, 0.10))


def _room(k) -> None:
    for i in range(9):
        k.box("oak" if i % 2 else "#A8855A", 0, -1.76 + 0.467 * i, Z + 0.01, 10.8, 0.455, 0.02)
    for x in (-3.9, -1.7, 0.9, 3.1):
        for i in range(0, 9, 2):
            k.box("umber", x + (i % 4) * 0.35, -1.76 + 0.467 * i, Z + 0.021, 0.025, 0.45, 0.004)
    k.box(GOLD, 0.1, 0.1, Z + 0.026, 9.7, 0.80, 0.012)
    k.box("crimson", 0.1, 0.1, Z + 0.032, 9.5, 0.68, 0.014)
    for i in range(16):
        k.box("weld", -4.4 + 0.6 * i, 0.1, Z + 0.041, 0.2, 0.2, 0.008, rot=(0, 0, math.pi / 4))
    k.box("#E9DCBD", 0, 2.17, Z + 1.2, 10.8, 0.05, 2.4)
    k.box("#8FA585", 0, 2.13, Z + 0.17, 10.8, 0.04, 0.34)
    k.box("cream", 0, 2.12, Z + 0.35, 10.8, 0.05, 0.05)
    k.box(GREEN, -5.37, 0.8, Z + 1.3, 0.06, 2.7, 2.6)
    for y in (0.0, 1.0):
        k.box("cream", -5.33, y, Z + 1.3, 0.03, 0.75, 1.5)


def _gallery(k) -> None:
    gap, z0 = 0.47, DECK + 0.03
    for r in range(3):
        k.box("oak", 0, 2.03, Z + z0 + r * gap, 10.8, 0.28, 0.05)
    for i in range(9):
        a = -5.4 + 1.2 * i
        k.box("oak", a, 2.02, Z + z0 + 0.55, 0.08, 0.30, 1.1)
        for r in range(2):
            _books(k, a + 0.07, a + 1.10, 2.02, Z + z0 + r * gap + 0.03, gap - 0.05)
    # Deck, fascia, rail and columns with their spandrels
    k.box("timber", 0, 1.86, Z + DECK, 10.8, 0.62, 0.05)
    k.box(GREEN, 0, 1.54, Z + DECK, 10.8, 0.04, 0.15)
    k.box(GOLD, 0, 1.54, Z + DECK + 0.36, 10.7, 0.05, 0.05)
    for i in range(14):
        k.box(GREEN, -5.2 + 0.8 * i, 1.54, Z + DECK + 0.2, 0.045, 0.045, 0.32)
    for x in (-4.95, -2.4, 2.4, 4.95):
        k.lathe(GREEN, x, 1.50, Z, [(0.13, 0), (0.13, 0.14), (0.075, 0.2), (0.065, DECK - 0.3), (0.13, DECK - 0.1)], segs=12)
        k.lathe(GREEN, x, 1.50, Z, [(0.08, DECK + 0.08), (0.06, DECK + 0.2), (0.055, 1.85), (0.13, 2.1), (0.13, 2.5)], segs=12)
        ak.add_arch_ring(k.bm(GREEN), x, 1.52, Z + DECK - 0.42, -0.42, -0.34, 0.05, 0.05, segs=8)
    k.sign("PATTERNS", -2.86, 1.44, Z + DECK + 0.23, 1.16, 0.30, board="cream", ink="madder", size=0.21)
    k.sign("BINDERY", 1.72, 1.44, Z + DECK + 0.23, 0.98, 0.30, board="cream", ink="madder", size=0.21)
    # Spiral stair
    cx, cy, r, n = -0.02, 1.05, 0.46, 10
    k.cyl(GREEN, cx, cy, Z + 1.0, 0.055, 0.055, 2.0, segs=10)
    k.ball(GOLD, cx, cy, Z + 2.03, 0.085, detail=1)
    rail = []
    for i in range(n + 1):
        a = math.radians(-150 + 28 * i)
        h = DECK * (i + 0.5) / (n + 0.5)
        px, py = cx + math.cos(a) * r, cy + math.sin(a) * r
        k.box("#86B38F", (cx + px) / 2, (cy + py) / 2, Z + h, r, 0.23, 0.05, rot=(0, 0, a))
        if i % 3 == 0:
            k.cyl(GREEN, px, py, Z + h + 0.24, 0.02, 0.02, 0.48, segs=5)
        rail.append((px, py, Z + h + 0.48))
    k.tube(GOLD, rail, 0.032, segs=6)


def _folding(k, x, y) -> None:
    """Printed sheets come off the lift and are folded into sections by hand."""
    k.bench(x, y, Z, w=1.25, d=0.62, h=0.50, mat="oak")
    for dx, h, m in ((-0.42, 0.24, "paper"), (-0.12, 0.10, "cloth"), (0.40, 0.32, "paper")):
        for i in range(max(2, int(h / 0.06))):
            k.box(m, x + dx + 0.012 * (i % 2), y, Z + 0.565 + 0.06 * i, 0.27, 0.4, 0.052)
    k.worker(x - 0.92, y + 0.08, Z, face=0, pose="sit", coat="rose", skirt=True, hat="bonnet", apron="cream")
    k.worker(x + 0.94, y + 0.10, Z, face=180, pose="sit", coat="teal", skirt=True, hat="none", apron="cream")
    for dx in (-0.94, 0.96):
        k.cyl("timber", x + dx, y + 0.08, Z + 0.10, 0.17, 0.15, 0.20, segs=10)
    # Reams on a sack truck, straight from the press room below
    k.box("timber", -4.70, 0.15, Z + 0.14, 0.72, 0.5, 0.06)
    for dx in (-0.25, 0.25):
        k.cyl("iron", -4.70 + dx, -0.12, Z + 0.07, 0.075, 0.075, 0.05, segs=10, axis="Y")
    for i in range(4):
        k.box("paper", -4.70, 0.15, Z + 0.245 + 0.145 * i, 0.62 - 0.03 * (i % 2), 0.42, 0.135)
        k.box("rope", -4.70, 0.15, Z + 0.245 + 0.145 * i, 0.045, 0.43, 0.14)


def _sewing_frame(k, x, y) -> None:
    k.bench(x, y, Z, w=1.35, d=0.50, h=0.52, mat="oak")
    k.box("timber", x, y, Z + 0.585, 1.2, 0.42, 0.05)
    for dx in (-0.52, 0.52):
        k.cyl(WOOD, x + dx, y - 0.1, Z + 0.86, 0.045, 0.045, 0.56, segs=8)
        k.ball(GOLD, x + dx, y - 0.1, Z + 1.16, 0.05, detail=1)
    k.box(WOOD, x, y - 0.1, Z + 0.98, 1.24, 0.07, 0.075)
    for i in range(5):
        k.cyl("madder", x - 0.32 + 0.16 * i, y - 0.1, Z + 0.87, 0.012, 0.012, 0.2, segs=5)
    for i in range(2):
        k.box("paper", x, y - 0.06, Z + 0.655 + 0.08 * i, 0.78, 0.24, 0.075)
    k.worker(x + 0.02, y + 0.33, Z, face=270, pose="work", coat="weld", skirt=True, hat="none", apron="cream")
    k.worker(x - 0.98, y + 0.10, Z, face=10, pose="stand", coat="madder", skirt=True, hat="bonnet", holds="paper")


def _press(k, x, y) -> None:
    """Standing press: two columns, a crosshead and a great screw turned by a handwheel."""
    k.box("iron", x, y, Z + 0.09, 1.0, 0.62, 0.18)
    k.box(GREEN, x, y, Z + 0.25, 0.88, 0.52, 0.16)
    for dx in (-0.36, 0.36):
        k.cyl(GREEN, x + dx, y, Z + 0.82, 0.055, 0.055, 1.0, segs=10)
        k.cyl(GOLD, x + dx, y, Z + 0.36, 0.08, 0.08, 0.05, segs=10)
    k.box(GREEN, x, y, Z + 1.33, 0.98, 0.34, 0.16)
    k.box(GOLD, x, y - 0.175, Z + 1.33, 0.7, 0.02, 0.05)
    k.cyl("slate", x, y, Z + 1.22, 0.07, 0.07, 0.78, segs=12)
    k.wheel("crimson", x, y, Z + 1.60, 0.36, t=0.055, spokes=6, axis="Z")
    k.box("iron", x, y, Z + 0.86, 0.66, 0.46, 0.08)
    for i, m in enumerate(("madder", "paper", "indigo", "paper", "moss", "paper", "madder")):
        k.box(m, x + 0.01 * (-1) ** i, y - 0.02, Z + 0.365 + 0.066 * i, 0.56, 0.42, 0.058)
    k.worker(x - 0.72, y - 0.12, Z, face=20, pose="reach", coat="#C08A4E", hat="none", apron="linen")


def _shears(k, x, y) -> None:
    """Board shears: an iron table and a long curved knife with a counterweight."""
    k.box("timber", x, y, Z + 0.62, 1.15, 0.60, 0.07)
    k.box("iron", x, y - 0.30, Z + 0.62, 1.2, 0.05, 0.11)
    for dx in (-0.5, 0.5):
        k.beam("iron", (x + dx * 0.8, y - 0.2, Z + 0.6), (x + dx * 1.15, y - 0.25, Z), 0.075)
        k.beam("iron", (x + dx * 0.8, y + 0.2, Z + 0.6), (x + dx * 1.15, y + 0.25, Z), 0.075)
    k.box("iron", x, y - 0.24, Z + 0.20, 1.1, 0.05, 0.05)
    k.box("tan", x + 0.05, y + 0.02, Z + 0.72, 0.62, 0.42, 0.13)
    px, pz = x + 0.48, Z + 0.74
    pts = [(px - 0.98 * math.cos(a) * t, pz + 0.98 * math.sin(a) * t) for t, a in ((i / 8, math.radians(12 + 24 * i / 8)) for i in range(9))]
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        k.beam("lead", (ax, y - 0.33, az), (bx, y - 0.33, bz), 0.03, 0.15)
    k.beam("timber", (pts[-1][0] + 0.04, y - 0.33, pts[-1][1]), (pts[-1][0] - 0.24, y - 0.33, pts[-1][1] + 0.12), 0.06)
    k.beam("iron", (px, y - 0.33, pz), (px + 0.28, y - 0.33, pz - 0.10), 0.07)
    k.ball("iron", px + 0.32, y - 0.33, pz - 0.10, 0.125)
    k.cyl(GOLD, px, y - 0.38, pz, 0.075, 0.075, 0.06, segs=12, axis="Y")
    for i, m in enumerate(("tan", "linen", "slateblue", "tan")):
        k.box(m, x - 0.1, y, Z + 0.26 + 0.045 * i, 0.72, 0.4, 0.04)
    k.worker(x - 0.52, y + 0.28, Z, face=320, pose="work", coat="indigo", hat="bowler", apron="cream")


def _card_index(k, x, y) -> None:
    w, h, nx, nz = 1.50, 1.26, 5, 4
    k.box(WOOD, x, y + 0.2, Z + h / 2 + 0.06, w + 0.08, 0.42, h + 0.04)
    k.box("walnut", x, y + 0.2, Z + h + 0.13, w + 0.2, 0.52, 0.08)
    k.box("walnut", x, y + 0.2, Z + 0.05, w + 0.16, 0.48, 0.10)
    for i in range(nx):
        for j in range(nz):
            cx, cz = x - w / 2 + w * (i + 0.5) / nx, Z + 0.12 + h * (j + 0.5) / nz - 0.02
            out = 0.26 if (i, j) in ((1, 2), (3, 3)) else 0.0
            k.box("oak", cx, y - 0.02 - out / 2, cz, w / nx * 0.86, 0.06 + out, h / nz * 0.82)
            k.box("paper", cx, y - 0.055 - out, cz + 0.045, 0.17, 0.012, 0.09)
            k.cyl(GOLD, cx, y - 0.065 - out, cz - 0.075, 0.035, 0.035, 0.03, segs=6, axis="Y")
            if out:
                k.box("cream", cx, y - 0.04 - out / 2, cz + h / nz * 0.40, w / nx * 0.6, out, 0.05)
    # A clerk on a tall stool at a sloping desk
    dx, dy = x - 0.55, y - 0.52
    k.beam("timber", (dx - 0.40, dy - 0.1, Z), (dx - 0.40, dy - 0.1, Z + 0.80), 0.055)
    k.beam("timber", (dx + 0.0, dy - 0.1, Z), (dx + 0.0, dy - 0.1, Z + 0.80), 0.055)
    k.box("walnut", dx - 0.20, dy, Z + 0.84, 0.5, 0.46, 0.05, rot=(math.radians(18), 0, 0))
    k.box("paper", dx - 0.20, dy - 0.01, Z + 0.875, 0.36, 0.30, 0.03, rot=(math.radians(18), 0, 0))
    k.worker(dx + 0.36, dy, Z + 0.30, face=180, pose="sit", coat="slateblue", hat="none", legs="umber")
    k.cyl("walnut", dx + 0.36, dy, Z + 0.70, 0.15, 0.15, 0.05, segs=12)
    for a in range(4):
        q = a * math.pi / 2 + 0.6
        k.beam("walnut", (dx + 0.36 + 0.09 * math.cos(q), dy + 0.09 * math.sin(q), Z + 0.68), (dx + 0.36 + 0.18 * math.cos(q), dy + 0.18 * math.sin(q), Z), 0.035)


def _swatches(k, x, y) -> None:
    """The great pattern book, open at a page of cuttings, on a low reading table."""
    k.box("walnut", x, y, Z + 0.42, 1.5, 0.72, 0.07)
    for dx in (-0.62, 0.62):
        k.lathe("walnut", x + dx, y, Z, [(0.17, 0), (0.17, 0.05), (0.06, 0.12), (0.09, 0.26), (0.06, 0.38)], segs=10)
    put = slope(k, x, y - 0.24, Z + 0.50, 32)
    put("madder", 0, 0.30, -0.02, 1.42, 0.70, 0.04)
    cols = ("indigo", "madder", "weld", "moss", "rose", "teal", "plum", "vermilion", "slateblue", "sulphur", "acid", "chestnut")
    for s in (-1, 1):
        put("paper", s * 0.35, 0.30, 0.02, 0.66, 0.64, 0.05)
        for i in range(4):
            for j in range(3):
                c = cols[(i + 4 * j + (5 if s > 0 else 0)) % 12]
                put(c, s * 0.35 - 0.225 + 0.15 * i, 0.11 + 0.19 * j, 0.052, 0.115, 0.145, 0.014)
    k.worker(x + 1.02, y + 0.30, Z, face=200, pose="work", coat="plum", skirt=True, hat="bonnet")
    k.bolts(x + 1.12, y - 0.52, Z, length=0.55, r=0.075)


def _gold_tooling(k, x, y) -> None:
    k.bench(x, y, Z, w=1.45, d=0.62, h=0.48, mat="oak")
    top = Z + 0.52
    # Finishing press holding a volume spine up
    for dy in (-0.13, 0.13):
        k.box(WOOD, x - 0.30, y + dy, top + 0.10, 0.62, 0.09, 0.15)
    for dx in (-0.25, 0.25):
        k.cyl("timber", x - 0.30 + dx, y, top + 0.10, 0.03, 0.03, 0.42, segs=8, axis="Y")
    k.box("crimson", x - 0.30, y, top + 0.24, 0.40, 0.14, 0.24)
    for i in range(4):
        k.box(GOLD, x - 0.445 + 0.097 * i, y, top + 0.24, 0.025, 0.15, 0.25)
    # Gas ring with brass tools heating around it
    gx = x + 0.26
    k.cyl("iron", gx, y, top + 0.04, 0.15, 0.13, 0.08, segs=14)
    for i in range(6):
        a = i * math.pi / 3
        k.lathe("ember", gx + 0.08 * math.cos(a), y + 0.08 * math.sin(a), top + 0.08, [(0.032, 0), (0.038, 0.04), (0.004, 0.13)], segs=6)
        a += 0.4
        k.beam(GOLD, (gx + 0.12 * math.cos(a), y + 0.12 * math.sin(a), top + 0.13), (gx + 0.32 * math.cos(a), y + 0.24 * math.sin(a), top + 0.17), 0.035)
    k.tube("umber", [(gx, y + 0.1, top + 0.05), (gx + 0.05, y + 0.36, top + 0.02), (gx + 0.05, y + 0.36, Z + 0.05)], 0.02, segs=6)
    # A finished volume and leaves of gold
    k.box("#2F4A6A", x + 0.57, y + 0.05, top + 0.20, 0.24, 0.09, 0.36, rot=(math.radians(-10), 0, 0))
    for dz in (-0.12, 0.12):
        k.box(GOLD, x + 0.57, y - 0.01, top + 0.20 + dz, 0.19, 0.02, 0.025, rot=(math.radians(-10), 0, 0))
    k.box(GOLD, x + 0.57, y - 0.01, top + 0.20, 0.09, 0.02, 0.09, rot=(math.radians(-10), math.pi / 4, 0))
    k.worker(x + 1.0, y + 0.14, Z, face=185, pose="work", coat="moss", hat="none", apron="cream")


def _marbled(k, x, y, z, w, h, palette) -> None:
    """A combed marbled sheet hanging down from `z`: wavy bands of colour."""
    bands, n = 7, 10
    wave = lambda u, j: 0.03 * math.sin(u * 4 * math.pi + j * 0.5) if 0 < j < bands else 0.0
    for j in range(bands):
        bm = k.bm(palette[j % len(palette)])
        row = [[bm.verts.new((x - w / 2 + w * i / n, y, z - h * jj / bands + wave(i / n, jj))) for i in range(n + 1)] for jj in (j, j + 1)]
        for i in range(n):
            bm.faces.new((row[1][i], row[1][i + 1], row[0][i + 1], row[0][i]))


def _marbling(k, x, y) -> None:
    k.box("lead", x, y - 0.12, Z + 0.46, 1.35, 0.62, 0.16)
    k.box("teal", x, y - 0.12, Z + 0.545, 1.25, 0.52, 0.012)
    for i, m in enumerate(("vermilion", "cream", "indigo", "weld", "cream", "madder", "slateblue")):
        k.sheet(m, (x - 0.55 + 0.17 * i, y - 0.35, Z + 0.555), (x - 0.47 + 0.17 * i, y - 0.35, Z + 0.555), (x - 0.47 + 0.17 * i, y + 0.1, Z + 0.555), (x - 0.55 + 0.17 * i, y + 0.1, Z + 0.555), nx=1, nz=1)
    for dx in (-0.55, 0.55):
        k.box("timber", x + dx, y - 0.12, Z + 0.19, 0.09, 0.5, 0.38)
    k.box("timber", x, y - 0.12, Z + 0.10, 1.1, 0.46, 0.05)
    for i, m in enumerate(("vermilion", "indigo", "weld", "moss", "cream")):
        k.cyl("cream", x - 0.4 + 0.2 * i, y - 0.25, Z + 0.21, 0.07, 0.07, 0.17, segs=10)
        k.cyl(m, x - 0.4 + 0.2 * i, y - 0.25, Z + 0.30, 0.055, 0.055, 0.02, segs=10)
    # Finished sheets drying behind the trough
    for dx in (-0.78, 0.78):
        k.beam("timber", (x + dx, y + 0.40, Z), (x + dx, y + 0.40, Z + 1.06), 0.05)
    k.box("timber", x, y + 0.40, Z + 1.05, 1.62, 0.05, 0.05)
    for i, p in enumerate((("madder", "cream", "indigo", "weld"), ("moss", "cream", "weld", "umber"), ("indigo", "cream", "vermilion", "slateblue"))):
        _marbled(k, x - 0.49 + 0.49 * i, y + 0.37, Z + 1.05, 0.40, 0.42, p)
    k.worker(x + 0.98, y - 0.10, Z, face=180, pose="work", coat="slateblue", hat="cap", apron="tan")


def _dressing(k) -> None:
    # A librarian on the rolling ladder
    k.ladder((2.56, 0.92, Z), (2.56, 1.44, Z + DECK + 0.62), w=0.40, rungs=8, mat=WOOD)
    k.worker(2.56, 1.02, Z + 0.52, face=90, pose="reach", coat="vermilion", hat="none", s=0.95)
    for x in (-2.4, 0.0, 2.4):
        k.cyl("iron", x, -0.35, Z + 2.65, 0.014, 0.014, 0.6, segs=6)
        k.lathe("#3F7358", x, -0.35, Z + 2.22, [(0.24, 0), (0.20, 0.07), (0.06, 0.15), (0.03, 0.2)], segs=16)
        k.ball("glow", x, -0.35, Z + 2.20, 0.07, detail=1)
    # A terrestrial globe, a book truck and offcuts
    k.ball("#6F9AA0", 4.95, 0.55, Z + 0.72, 0.24)
    k.cyl(GOLD, 4.95, 0.55, Z + 0.72, 0.29, 0.29, 0.03, segs=20)
    k.lathe(WOOD, 4.95, 0.55, Z, [(0.2, 0), (0.18, 0.05), (0.05, 0.12), (0.05, 0.42), (0.1, 0.48)], segs=10)
    for h in (0.12, 0.42):
        k.box(WOOD, -2.42, 0.62, Z + h, 0.74, 0.32, 0.04)
        _books(k, -2.76, -2.08, 0.60, Z + h + 0.02, 0.24, w0=0.10)
    for dx in (-0.36, 0.36):
        k.box(WOOD, -2.42 + dx, 0.62, Z + 0.36, 0.04, 0.32, 0.62)
    for i in range(9):
        k.box("paper", k.rng.uniform(-4.4, 4.4), k.rng.uniform(-1.9, -1.55), Z + 0.026, 0.16, 0.09, 0.006, rot=(0, 0, k.rng.uniform(0, 3)))


def build_b05(coll):
    """Build B5 inside the Slot 1 bounds."""
    k = Kit(coll, "B05", seed=5)
    _room(k)
    _gallery(k)
    _sewing_frame(k, -3.6, 1.0)
    _press(k, -1.25, 1.0)
    _shears(k, 1.2, 1.0)
    _card_index(k, 3.75, 1.10)
    _swatches(k, 3.6, -0.95)
    _gold_tooling(k, 1.2, -0.95)
    _marbling(k, -1.2, -0.95)
    _folding(k, -3.6, -0.95)
    _dressing(k)
    k.finish()
    gaslight(coll, "B05_Gaslight", energy=125.0)
    gaslight(coll, "B05_GasUnderGallery", energy=60.0, y=1.38, z=0.86, aim=(2.1, 0.45))
