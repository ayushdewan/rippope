"""Red Hook basement B10: furniture makers and church carvers in the crypt under the cathedral.

Pointed bays of grey stone round a rose window. Under it the organ builders have one tower gilded and the other still in
frame. Around them logs become boards, legs, bent backs and veneers, and leave as wardrobes, sofas and angels.
"""

from __future__ import annotations

import math

import coords
from victorian_kit import Kit
from district_cutaways import _arch_kit as ak
from redhook_basements.b05_archives import gaslight, plate

Z = coords.SLOT1_Z_FLOOR
STONE, SHADE, PALE = "#D3CCBC", "#B4AC9C", "#E6E0D0"
MAHOG, WALNUT, PINE, GILT, SHAVING = "#8F452C", "#6B4A35", "#D2A568", "#E0B04A", "#EBCB93"
RUBY, SAPPHIRE, EMERALD, AMBER = "#BE3B45", "#3F69A8", "#4B8A66", "#E2A83C"


def _pointed(k, mat, x, y, z, rx, rise, t, d, n=5) -> None:
    """Gothic arch rib of two arcs meeting at a point `rise` above the springing."""
    R = (rx * rx + rise * rise) / (2 * rx)
    top = math.asin(min(1.0, rise / R))
    for s in (-1, 1):
        cx = x + s * (R - rx)
        pts = [(cx - s * R * math.cos(top * i / n), z + R * math.sin(top * i / n)) for i in range(n + 1)]
        out = [(cx - s * (R + t) * math.cos(top * i / n), z + (R + t) * math.sin(top * i / n)) for i in range(n + 1)]
        for i in range(n):
            plate(k, mat, [pts[i], out[i], out[i + 1], pts[i + 1]], y, d)


def _room(k) -> None:
    # Worn flags set square, with two ledger stones and the day's shavings
    for j in range(6):
        for i in range(12):
            off = 0.45 * (j % 2)
            x0, x1 = max(-5.4, -5.4 + 0.94 * i - off), min(5.4, -5.4 + 0.94 * (i + 1) - off)
            if x1 - x0 > 0.05:
                k.box((STONE, SHADE, "#C6BCA8", PALE)[(i * 3 + j * 5) % 4], (x0 + x1) / 2, -1.65 + 0.7 * j, Z + 0.012, x1 - x0 - 0.025, 0.675, 0.024)
    k.box(PALE, 0, 2.17, Z + 1.2, 10.8, 0.05, 2.4)
    k.box(PALE, -5.37, 0.8, Z + 1.3, 0.06, 2.7, 2.6)
    for x, rx in ((-3.72, 1.02), (3.72, 1.02)):
        k.box("#A8B0AC", x, 2.13, Z + 0.64, rx * 1.6, 0.03, 1.28)
        _pointed(k, STONE, x, 2.05, Z + 0.78, 0.84, 1.02, 0.15, 0.16)
        plate(k, STONE, [(x, Z + 1.74), (x + 0.12, Z + 1.88), (x, Z + 2.04), (x - 0.12, Z + 1.88)], 2.03, 0.20)
    for x in (-4.86, -2.42, 2.42, 4.86):
        k.lathe(STONE, x, 1.92, Z, [(0.24, 0), (0.24, 0.16), (0.17, 0.24), (0.14, 0.30), (0.14, 1.02), (0.24, 1.20), (0.24, 1.28)], segs=8)
        for dx in (-0.13, 0.13):
            k.cyl(PALE, x + dx, 1.80, Z + 0.64, 0.05, 0.05, 0.76, segs=8)
        k.cyl(STONE, x, 1.92, Z + 1.9, 0.13, 0.13, 1.25, segs=8)
    for _ in range(30):
        x, y = k.rng.choice((-3.6, -3.4, 1.2, 3.4, -1.4)) + k.rng.uniform(-0.9, 0.9), k.rng.uniform(-1.9, 0.2)
        k.cyl(SHAVING, x, y, Z + 0.05, 0.05, 0.05, 0.05, segs=7, axis=k.rng.choice("XY"))


def _rose(k, x, z, r) -> None:
    y = 2.06
    k.cyl("#54514C", x, y + 0.05, Z + z, r + 0.02, r + 0.02, 0.05, segs=40, axis="Y")
    ak.add_arch_ring(k.bm(STONE), x, y, Z + z, r, r, 0.10, 0.14, segs=20)
    ak.add_arch_ring(k.bm(STONE), x, y, Z + z, r, -r, 0.10, 0.14, segs=20)
    k.cyl(AMBER, x, y - 0.02, Z + z, r * 0.20, r * 0.20, 0.06, segs=16, axis="Y")
    for i in range(12):
        a = 2 * math.pi * i / 12 + math.pi / 12
        c, s = math.cos(a), math.sin(a)
        glass = (RUBY, SAPPHIRE, EMERALD, SAPPHIRE)[i % 4]
        n = lambda q, w: (x + r * (q * c - w * s), Z + z + r * (q * s + w * c))
        plate(k, glass, [n(0.29, -0.045), n(0.60, -0.12), n(0.60, 0.12), n(0.29, 0.045)], y - 0.01, 0.04)
        k.cyl((AMBER, RUBY)[i % 2], x + r * 0.79 * c, y - 0.01, Z + z + r * 0.79 * s, r * 0.13, r * 0.13, 0.05, segs=12, axis="Y")


def _organ(k) -> None:
    """Twin-towered case under the rose: the left tower gilt and finished, the right one still in frame."""
    y = 1.40
    k.box(MAHOG, 0, y + 0.25, Z + 0.32, 3.10, 0.62, 0.64)
    k.box("walnut", 0, y + 0.22, Z + 0.67, 3.22, 0.72, 0.08)
    for x in (-1.20, -0.72, 0.72, 1.20):
        k.box(WALNUT, x, y - 0.07, Z + 0.34, 0.30, 0.03, 0.42)
        k.box(GILT, x, y - 0.09, Z + 0.34, 0.12, 0.02, 0.12, rot=(0, math.pi / 4, 0))

    def pipe(px, py, top, r, mat=GILT):
        k.cyl(mat, px, py, Z + 0.78, r * 0.35, r, 0.16, segs=12)
        k.cyl(mat, px, py, Z + (0.86 + top) / 2, r, r, top - 0.86, segs=12)
        k.box("coal", px, py - r, Z + 0.93, r * 1.0, 0.02, 0.06)

    # Finished tower
    tx = -1.20
    for i in range(5):
        d = i - 2
        pipe(tx + 0.165 * d, y + 0.02 * d * d - 0.02, 1.86 - 0.11 * abs(d), 0.082)
    for dx in (-0.47, 0.47):
        k.box(MAHOG, tx + dx, y + 0.16, Z + 1.28, 0.10, 0.34, 1.16)
    k.box(MAHOG, tx, y + 0.26, Z + 1.28, 0.9, 0.06, 1.16)
    k.box(GILT, tx, y - 0.02, Z + 1.92, 1.10, 0.40, 0.08)
    # Mimic flats sweeping down below the window
    for i in range(7):
        d = i - 3
        pipe(0.155 * d, y + 0.10, 1.02 + 0.045 * d * d, 0.066, mat="#C9CED0")
    k.box(MAHOG, 0, y + 0.22, Z + 0.98, 1.30, 0.05, 0.56)
    # Tower in frame: posts, rails, three pipes in, the builder reaching to place the fourth
    tx = 1.20
    for dx in (-0.46, 0.46):
        k.box(PINE, tx + dx, y + 0.06, Z + 1.28, 0.09, 0.09, 1.20)
        k.box(PINE, tx + dx, y + 0.38, Z + 1.28, 0.09, 0.09, 1.20)
    for h in (1.10, 1.88):
        k.box(PINE, tx, y + 0.06, Z + h, 1.02, 0.09, 0.08)
    k.beam(PINE, (tx - 0.46, y + 0.38, Z + 0.74), (tx + 0.46, y + 0.38, Z + 1.86), 0.07)
    for d, top in ((-2, 1.60), (-1, 1.74)):
        pipe(tx + 0.165 * d, y + 0.05, top, 0.082, mat="#C9CED0")
    # Console with two manuals and its bench
    k.box("walnut", 0, y - 0.24, Z + 0.62, 0.92, 0.34, 0.10)
    for i in range(2):
        k.box("paper", 0, y - 0.32 + 0.12 * i, Z + 0.695 + 0.05 * i, 0.74, 0.11, 0.03)
        for j in range(7):
            k.box("coal", -0.30 + 0.10 * j, y - 0.30 + 0.12 * i, Z + 0.715 + 0.05 * i, 0.035, 0.06, 0.02)
    k.worker(0.78, y - 0.62, Z + 0.02, face=50, pose="reach", coat=EMERALD, hat="none", apron="cream")
    # Pipes waiting on trestles, a voicer trying one
    for i in range(3):
        k.cyl(("#C9CED0", GILT, "#C9CED0")[i], 1.98, 0.62 + 0.17 * i, Z + 0.50, 0.078, 0.078, 1.15 - 0.15 * i, segs=12, axis="X")
    for dx in (-0.36, 0.36):
        k.box(PINE, 1.98 + dx, 0.79, Z + 0.39, 0.08, 0.62, 0.07)
        k.beam(PINE, (1.98 + dx, 0.55, Z), (1.98 + dx, 0.62, Z + 0.38), 0.06)
    k.worker(-0.62, y - 0.70, Z + 0.02, face=120, pose="work", coat=RUBY, hat="none", apron="linen", holds="hammer")


def _bandsaw(k, x, y) -> None:
    """Steam bandsaw ripping a mahogany log on its carriage."""
    body = "#4F7F8C"
    plate(k, body, [(x + 0.28, Z), (x + 0.72, Z), (x + 0.62, Z + 0.50), (x + 0.62, Z + 1.50), (x + 0.46, Z + 1.74), (x + 0.02, Z + 1.74), (x + 0.02, Z + 1.60), (x + 0.36, Z + 1.50), (x + 0.42, Z + 1.30), (x + 0.42, Z + 0.56)], y + 0.12, 0.26)
    for h in (0.36, 1.52):
        k.wheel(RUBY, x, y, Z + h, 0.33, t=0.09, spokes=6)
        k.cyl("brass", x, y - 0.08, Z + h, 0.08, 0.08, 0.08, segs=12, axis="Y")
    k.beam("#C9D2D6", (x - 0.31, y, Z + 0.36), (x - 0.31, y, Z + 1.52), 0.05, 0.08)
    k.beam("#C9D2D6", (x + 0.31, y, Z + 0.36), (x + 0.31, y, Z + 1.52), 0.03, 0.08)
    k.box("#7E8A90", x - 0.26, y - 0.06, Z + 0.74, 0.86, 0.62, 0.07)
    # Log going through, sawn face to the viewer
    k.cyl(MAHOG, x - 0.62, y - 0.08, Z + 0.95, 0.19, 0.19, 1.05, segs=14, axis="X")
    k.box("#C4744C", x - 0.62, y - 0.23, Z + 0.95, 1.04, 0.10, 0.26)
    k.heap(SHAVING, x - 0.32, y - 0.34, Z + 0.02, r=0.24, h=0.16, n=12)
    k.worker(x - 1.02, y - 0.50, Z, face=20, pose="push", coat="#7F8F5A", hat="cap", apron="linen")
    for i, m in enumerate((MAHOG, PINE, WALNUT, PINE)):
        k.beam(m, (-5.02 + 0.10 * i, 1.62, Z), (-4.98 + 0.10 * i, 1.98, Z + 1.55 - 0.08 * i), 0.085, 0.05)


def _wardrobe(k, x, y) -> None:
    w, h = 1.30, 1.66
    k.box(MAHOG, x, y + 0.36, Z + h / 2 + 0.08, w, 0.10, h)
    for dx in (-w / 2, 0, w / 2):
        k.box(MAHOG, x + dx, y + 0.12, Z + h / 2 + 0.08, 0.07, 0.52, h)
    k.box("walnut", x, y + 0.08, Z + 0.09, w + 0.16, 0.66, 0.18)
    k.box("walnut", x, y + 0.08, Z + h + 0.10, w + 0.20, 0.70, 0.09)
    plate(k, MAHOG, [(x - 0.46, Z + h + 0.14), (x + 0.46, Z + h + 0.14), (x + 0.20, Z + h + 0.28), (x, Z + h + 0.34), (x - 0.20, Z + h + 0.28)], y - 0.10, 0.08)
    k.box("#C9835A", x, y + 0.28, Z + 0.92, w - 0.12, 0.04, h - 0.26)
    for i in range(3):
        k.box(WALNUT, x + w / 4, y + 0.10, Z + 0.52 + 0.36 * i, w / 2 - 0.06, 0.44, 0.045)
        k.box("cream", x + w / 4, y + 0.04, Z + 0.60 + 0.36 * i, 0.40, 0.30, 0.11)
    # Left door hung, with its mirror; the right one leaning, still to be fitted
    k.box(MAHOG, x - w / 4, y - 0.16, Z + 0.90, w / 2 - 0.02, 0.06, h - 0.22)
    k.box(GILT, x - w / 4, y - 0.195, Z + 0.98, 0.42, 0.02, 1.02)
    k.box("#CFE0E4", x - w / 4, y - 0.21, Z + 0.98, 0.35, 0.02, 0.94)
    k.box(MAHOG, x + 0.92, y - 0.08, Z + 0.66, 0.50, 0.06, 1.30, rot=(-0.16, 0, 0))
    k.box("#B5623F", x + 0.92, y - 0.125, Z + 0.86, 0.32, 0.03, 0.58, rot=(-0.16, 0, 0))
    k.box("#B5623F", x + 0.92, y - 0.215, Z + 0.32, 0.32, 0.03, 0.30, rot=(-0.16, 0, 0))
    k.worker(x + 0.34, y - 0.52, Z, face=85, pose="work", coat=SAPPHIRE, hat="none", apron="cream", holds="hammer")


def _chair(k, x, y, z, mat=MAHOG) -> None:
    k.cyl("weld", x, y, z + 0.36, 0.19, 0.19, 0.06, segs=14)
    for dx in (-0.13, 0.13):
        for dy in (-0.10, 0.12):
            k.beam(mat, (x + dx, y + dy, z + 0.35), (x + dx * 1.2, y + dy * 1.2, z), 0.05)
    ak.add_arch_ring(k.bm(mat), x, y + 0.15, z + 0.38, 0.14, 0.46, 0.055, 0.05, segs=10)
    k.box(mat, x, y + 0.15, z + 0.60, 0.06, 0.03, 0.44)


def _pole_lathe(k, x, y) -> None:
    """The bodger's lathe: a springy ash pole overhead, a cord round the work and a treadle below."""
    for dx in (-0.52, 0.52):
        k.box("oak", x + dx, y, Z + 0.38, 0.13, 0.34, 0.76)
        k.box("oak", x + dx, y, Z + 0.80, 0.11, 0.16, 0.22)
    for dy in (-0.10, 0.10):
        k.box("oak", x, y + dy, Z + 0.56, 1.44, 0.09, 0.10)
    prof = [(0.045, -0.40), (0.08, -0.30), (0.05, -0.22), (0.095, -0.08), (0.095, 0.02), (0.05, 0.14), (0.08, 0.22), (0.045, 0.40)]
    for (r0, u0), (r1, u1) in zip(prof, prof[1:]):
        k.cyl(SHAVING, x + (u0 + u1) / 2, y, Z + 0.84, r0, r1, u1 - u0, segs=12, axis="X")
    k.tube(PINE, [(x - 1.10, y + 0.45, Z + 1.40), (x - 0.75, y + 0.22, Z + 1.78), (x - 0.26, y, Z + 1.92)], 0.04, segs=7)
    k.beam("oak", (x - 1.06, y + 0.46, Z), (x - 1.06, y + 0.46, Z + 1.44), 0.08)
    k.tube("cream", [(x - 0.26, y, Z + 1.92), (x - 0.26, y - 0.02, Z + 0.10)], 0.018, segs=5)
    k.beam(PINE, (x - 0.40, y + 0.10, Z + 0.04), (x + 0.26, y - 0.18, Z + 0.12), 0.09, 0.04)
    k.worker(x + 0.88, y + 0.10, Z, face=180, pose="work", coat="#C8893E", hat="none", apron="umber")
    for i in range(6):
        k.beam(PINE, (x - 0.10 + 0.09 * (i % 3), y - 0.32, Z + 0.06 + 0.09 * (i // 3)), (x - 0.10 + 0.09 * (i % 3), y + 0.22, Z + 0.06 + 0.09 * (i // 3)), 0.07)


def _veneer_and_polish(k, x, y) -> None:
    """Loo table on its pillar, half in the raw and half in French polish, and the veneer press behind."""
    k.lathe("walnut", x - 0.10, y - 0.10, Z, [(0.30, 0), (0.28, 0.06), (0.09, 0.14), (0.13, 0.30), (0.07, 0.44), (0.12, 0.50)], segs=14)
    cx, cz = x - 0.10, Z + 0.72
    lean = lambda q, r: (cx + 1.12 * r * math.cos(q), y - 0.13 + 0.25 * r * math.sin(q), cz + 0.97 * r * math.sin(q))
    ring = lambda r, d=0.0: [(p[0], p[1] - d, p[2]) for p in (lean(2 * math.pi * i / 36, r) for i in range(36))]
    for mat, r, d in ((WALNUT, 0.60, 0.0), ("#8A452E", 0.55, 0.012), (GILT, 0.44, 0.02), ("#8A452E", 0.41, 0.03)):
        bm = k.bm(mat)
        bm.faces.new([bm.verts.new(p) for p in ring(r, d)])
    # Marquetry star in the middle, laid leaf by leaf
    for i in range(6):
        t, h = 2 * math.pi * i / 6 + math.pi / 6, math.pi / 7
        bm = k.bm((PINE, GILT)[i % 2])
        bm.faces.new([bm.verts.new((p[0], p[1] - 0.045, p[2])) for p in (lean(t, 0.08), lean(t + h, 0.20), lean(t, 0.38), lean(t - h, 0.20))])
    k.cyl(WALNUT, cx, y - 0.02, cz - 0.02, 0.12, 0.12, 0.10, segs=12, axis="Y")
    k.worker(x - 1.00, y + 0.02, Z, face=0, pose="work", coat="#6E7FA0", hat="none", apron="cream")
    for i, m in enumerate(("#E0B04A", MAHOG, "umber")):
        k.lathe(m, x + 0.72 + 0.17 * i, y - 0.24, Z, [(0.075, 0), (0.075, 0.18), (0.03, 0.25), (0.03, 0.31)], segs=10)
    k.ball("cream", x + 0.62, y - 0.44, Z + 0.07, 0.10, sz=0.7, detail=1)


def _angel(k, x, y) -> None:
    """A lime-wood angel for the pulpit on the carver's banker, wings half gilded."""
    k.box("oak", x, y, Z + 0.17, 0.95, 0.62, 0.34)
    k.box("timber", x, y, Z + 0.36, 1.05, 0.70, 0.06)
    wood = "#E5C48F"
    k.lathe(wood, x, y, Z, [(0.27, 0.39), (0.25, 0.46), (0.14, 0.76), (0.15, 0.88), (0.05, 0.96)], segs=16)
    k.ball(wood, x, y, Z + 1.06, 0.105)
    ak.add_arch_ring(k.bm(GILT), x, y + 0.06, Z + 1.10, 0.15, 0.15, 0.04, 0.03, segs=12)
    for s in (-1, 1):
        mat = GILT if s < 0 else wood
        plate(k, mat, [(x + s * 0.07, Z + 0.84), (x + s * 0.26, Z + 1.14), (x + s * 0.46, Z + 1.20), (x + s * 0.54, Z + 1.04), (x + s * 0.48, Z + 0.78), (x + s * 0.34, Z + 0.56), (x + s * 0.20, Z + 0.62)], y + 0.13, 0.06)
        for q in (0.25, 0.38):
            k.beam("umber" if s < 0 else "#B98C55", (x + s * q, y + 0.09, Z + 1.08), (x + s * (q + 0.02), y + 0.09, Z + 0.70), 0.022)
        k.beam(wood, (x + s * 0.13, y - 0.04, Z + 0.86), (x + s * 0.02, y - 0.17, Z + 0.78), 0.075)
    k.worker(x + 0.92, y + 0.06, Z, face=180, pose="work", coat="madder", hat="bowler", apron="linen", holds="hammer")
    k.beam("#C9D2D6", (x + 0.52, y, Z + 0.84), (x + 0.32, y - 0.02, Z + 0.84), 0.045)
    k.heap(SHAVING, x - 0.66, y - 0.30, Z + 0.02, r=0.22, h=0.13, n=12)


def _sofa(k, x, y) -> None:
    """Buttoned sofa on the upholsterer's trestles, one arm still in its webbing with the horsehair out."""
    hide = "#A23440"
    k.box(hide, x, y - 0.04, Z + 0.40, 1.42, 0.56, 0.20)
    k.box(MAHOG, x, y - 0.32, Z + 0.28, 1.50, 0.06, 0.07)
    for dx in (-0.66, 0.66):
        k.lathe(MAHOG, x + dx, y - 0.26, Z, [(0.03, 0), (0.06, 0.12), (0.04, 0.26)], segs=8)
    back = [(x - 0.74, Z + 0.48), (x - 0.74, Z + 0.80), (x - 0.42, Z + 0.98), (x, Z + 0.90), (x + 0.42, Z + 0.98), (x + 0.74, Z + 0.80), (x + 0.74, Z + 0.48)]
    plate(k, hide, back, y + 0.24, 0.18)
    for (ax, az), (bx, bz) in zip(back[1:], back[2:-1]):
        k.beam(MAHOG, (ax, y + 0.20, az), (bx, y + 0.20, bz), 0.06, 0.12)
    for j, n in ((0, 6), (1, 5)):
        for i in range(n):
            k.ball(GILT, x - 0.11 * (n - 1) + 0.22 * i, y + 0.14, Z + 0.62 + 0.15 * j, 0.032, detail=1, smooth=False)
    k.cyl(hide, x - 0.76, y - 0.02, Z + 0.62, 0.13, 0.13, 0.58, segs=16, axis="Y")
    k.cyl(MAHOG, x - 0.76, y - 0.33, Z + 0.62, 0.085, 0.085, 0.04, segs=14, axis="Y")
    # Unfinished arm: bare frame, webbing, stuffing
    for dy in (-0.28, 0.22):
        k.box(PINE, x + 0.78, y + dy, Z + 0.52, 0.09, 0.07, 0.36)
    k.box(PINE, x + 0.78, y - 0.03, Z + 0.72, 0.10, 0.58, 0.07)
    k.heap("#5B4434", x + 0.98, y - 0.34, Z + 0.02, r=0.26, h=0.24, n=22)
    k.cyl(hide, x - 0.20, y - 0.62, Z + 0.10, 0.085, 0.085, 0.62, segs=12, axis="X")
    k.worker(x + 1.16, y + 0.18, Z, face=182, pose="work", coat="#7A5C86", skirt=True, hat="none", apron="cream", holds="hammer")


def _dressing(k) -> None:
    # A finished chair hung on the pier and bent backs drying on the wall
    _chair(k, 2.44, 1.60, Z + 0.92, mat="#B5623F")
    for i in range(3):
        ak.add_arch_ring(k.bm(PINE), -2.42 + 0.02 * i, 1.70 - 0.05 * i, Z + 0.92 + 0.17 * i, 0.24, 0.40, 0.045, 0.05, segs=12)
    k.box(PINE, -2.40, 1.64, Z + 0.90, 0.74, 0.12, 0.07)
    # Iron coronas of candles
    for x in (-2.35, 2.35):
        k.cyl("iron", x, -0.55, Z + 2.72, 0.014, 0.014, 0.5, segs=6)
        k.wheel("iron", x, -0.55, Z + 2.40, 0.30, t=0.05, spokes=4, axis="Z")
        for i in range(6):
            a = i * math.pi / 3
            k.cyl("cream", x + 0.28 * math.cos(a), -0.55 + 0.28 * math.sin(a), Z + 2.47, 0.028, 0.028, 0.10, segs=6)
            k.ball("glow", x + 0.28 * math.cos(a), -0.55 + 0.28 * math.sin(a), Z + 2.55, 0.035, sz=1.4, detail=1)


def build_b10(coll):
    """Build B10 inside the Slot 1 bounds."""
    k = Kit(coll, "B10", seed=10)
    _room(k)
    _rose(k, 0.0, 1.47, 0.48)
    _organ(k)
    _bandsaw(k, -3.45, 1.25)
    _wardrobe(k, 3.60, 1.35)
    _sofa(k, 3.55, -0.95)
    _angel(k, 1.2, -0.95)
    _veneer_and_polish(k, -1.2, -0.95)
    _pole_lathe(k, -3.6, -0.95)
    _dressing(k)
    k.finish()
    gaslight(coll, "B10_Candlelight", energy=95.0, color=(1.0, 0.90, 0.74))
