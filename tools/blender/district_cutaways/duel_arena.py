"""The Royal Duelling Amphitheatre: the venue for matches between two players.

Not one of the twelve chapters. A round gaslit theatre in the manner of Astley's by Westminster Bridge, cut in half.
Everything left of the middle is blue and everything right of it is red, so that the two sides of a match read at once.

  - Z =  0.0  the duel ring under the striped dome: two duellists at rival calculating engines, their seconds, the umpire
    with bell and sand-glass, two horseshoe galleries, and the great board with clock, scores, five prize shields and a
    mechanical horse race that shows how far each side has come.
  - Z = -3.4  the matching office: register of duellists, rivals weighed against each other on the great balance, the
    ladder of ranks, waiting bench, letters of challenge, reckoners and the pneumatic dispatch to the ring.
  - Z = -6.8  training rooms and the champions' vault: practice engine, sparring table, the cup in its strong room, the
    seven badges of rank, dumb-bells, mending bench, a phonograph that plays old matches, and the cup engraver.

`ANCHORS` names the places a live match may want to draw over. `render_districts.py` writes them, in picture coordinates,
to `resources/3d/arena_anchors.json`; `docs/duel_arena.md` says what each one is for.
"""

from __future__ import annotations

import math
import os
import sys
from typing import List

_BLENDER_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy
from mathutils import Matrix

import coords
from district_cutaways import _arch_kit as ak
from district_cutaways.ch07_observatory import InstrumentKit

BLUE, RED = "#3F628F", "#AD4238"
PALE_BLUE, PALE_RED = "#6D8DB0", "#C4685A"
GILT, CREAM, PLUM = "#DDB04A", "#EFE4CA", "#5C3441"
SAWDUST, SLATE, STEEL, SILVER = "#DCC292", "#34403F", "#8C949A", "#BCC3C5"
BAIZE, WALLPAPER = "#4E7D63", "#7E9A86"

CX = 0.12  # middle of the ring, the dome and the scales
SPRING = 2.98  # where the dome starts
DOME_IN, DOME_OUT = (4.93, 1.50, 4.25), (5.25, 1.86, 4.50)  # half width, rise, depth
FRONT = -2.2
RANKS = (("APPRENTICE", "iron"), ("JOURNEYMAN", "copper"), ("ARTIFICER", "brass"), ("FOREMAN", STEEL), ("ENGINEER", SILVER), ("MASTER", GILT), ("CHAMPION", "vermilion"))
COATS = ("indigo", "madder", "umber", "moss", "plum", "teal", "charcoal", "rose", "tan", "slateblue")
SHIELDS = ((100, -1), (200, 1), (300, 1), (400, 0), (500, -1))  # prize, and who holds it: -1 blue, 1 red, 0 nobody yet

HORSE = [(-0.42, 0.12), (-0.62, -0.02), (-0.54, 0.20), (-0.30, 0.27), (0.12, 0.25), (0.30, 0.46), (0.36, 0.57), (0.41, 0.48), (0.60, 0.35), (0.55, 0.27), (0.40, 0.30),
         (0.31, 0.11), (0.52, -0.05), (0.62, -0.24), (0.53, -0.21), (0.42, -0.03), (0.16, 0.02), (-0.14, 0.02), (-0.30, -0.06), (-0.50, -0.27), (-0.58, -0.22), (-0.40, -0.02)]
SHIELD = [(-0.5, 0.42), (-0.25, 0.50), (0.0, 0.42), (0.25, 0.50), (0.5, 0.42), (0.48, 0.0), (0.30, -0.36), (0.0, -0.58), (-0.30, -0.36), (-0.48, 0.0)]

BOARD_Y = 1.22
ANCHORS = {
    # The ring
    "blue_duellist": (CX - 1.95, -0.65, 0.95), "red_duellist": (CX + 1.95, -0.65, 0.95), "umpire": (CX, 0.66, 0.80),
    "blue_engine": (CX - 2.92, -0.40, 0.85), "red_engine": (CX + 2.92, -0.40, 0.85),
    "clock": (CX, BOARD_Y - 0.12, 2.99), "blue_score": (CX - 0.97, BOARD_Y - 0.12, 2.61), "red_score": (CX + 0.97, BOARD_Y - 0.12, 2.61),
    **{f"shield_{p}": (CX + (i - 2) * 0.57, BOARD_Y - 0.12, 2.13) for i, (p, _) in enumerate(SHIELDS)},
    "blue_race_start": (CX - 1.12, BOARD_Y - 0.12, 1.77), "blue_race_finish": (CX + 1.12, BOARD_Y - 0.12, 1.77),
    "red_race_start": (CX - 1.12, BOARD_Y - 0.12, 1.52), "red_race_finish": (CX + 1.12, BOARD_Y - 0.12, 1.52),
    # The matching office
    "register": (-3.60, 1.15, -2.55), "scales": (CX, 1.15, -2.05), "ladder": (3.30, 2.05, -2.45),
    "dispatch": (3.60, -0.95, -2.55), "reckoners": (1.20, -0.95, -2.55), "challenges": (-1.20, -0.95, -2.55), "waiting_bench": (-3.60, -0.95, -2.55),
    # Training rooms and vault
    "practice": (-3.60, 1.15, -5.95), "sparring": (-1.20, 1.15, -5.95), "vault": (1.20, 1.15, -5.95), "badges": (3.60, 1.90, -5.80),
    "engraver": (3.60, -0.95, -5.95), "replays": (1.20, -0.95, -5.95), "mending": (-1.20, -0.95, -5.95), "gymnasium": (-3.60, -0.95, -5.95),
}


class ArenaKit(InstrumentKit):
    """`InstrumentKit` with a twin, `fine`, whose parts are drawn in colour only: ink would blot small lettering out."""

    def __init__(self, coll, prefix: str, seed: int):
        super().__init__(coll, prefix, seed)
        self.fine = InstrumentKit(coords.get_or_create_collection("NoInk"), prefix + "Fine", seed)

    def text(self, string, x, y, z, size=0.3, **kw) -> None:
        if size <= 0.24:
            self.fine.text(string, x, y, z, size=size, **kw)
        else:
            super().text(string, x, y, z, size=size, **kw)

    def finish(self) -> None:
        self.fine.finish()
        super().finish()


def _side(s: float) -> str:
    return BLUE if s < 0 else RED


def _half(k: ArenaKit, x0, x1, y, z, d, h) -> None:
    """Beam along X that is blue left of the middle and red right of it."""
    k.box(BLUE, (x0 + CX) / 2, y, z, CX - x0, d, h)
    k.box(RED, (CX + x1) / 2, y, z, x1 - CX, d, h)


def _floor(k: ArenaKit, z, tones, w, d) -> None:
    nx, ny = math.ceil(10.55 / w), math.ceil(4.34 / d)
    for i in range(nx):
        for j in range(ny):
            x0, y0 = -5.15 + w * i, -2.14 + d * j
            x1, y1 = min(5.4, x0 + w), min(2.2, y0 + d)
            k.box(tones[(i + j) % len(tones)], (x0 + x1) / 2, (y0 + y1) / 2, z + 0.002, x1 - x0, y1 - y0, 0.006)


def _label(k: ArenaKit, text, x, y, z, w, h, size, board=CREAM, ink="coal") -> None:
    k.box(GILT, x, y, z, w + 0.08, 0.04, h + 0.08)
    k.box(board, x, y - 0.025, z, w, 0.02, h)
    k.text(text, x, y - 0.04, z, size=size, mat=ink, depth=0.003)


def _curtain(k: ArenaKit, mat, x0, x1, y, z0, z1, waves=3.0) -> None:
    k.sheet(mat, (x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), nx=18, nz=1, ripple=0.045, waves=waves)


def _fan(k: ArenaKit, x, y, z, face, coat, s=0.8, hat="cap", flag=None, cheer=False, seated=True) -> None:
    """Spectator seen from afar; `flag` is the colour of the pennon in a raised hand."""
    drop = 0.36 if seated else 0.0
    at = k._place(x, y, z - drop * s, face, s)
    k.beam(coat, at(0, 0, drop), at(0, 0, 1.02), 0.22 * s, 0.30 * s)
    k.ball("skin", *at(0.02, 0, 1.17), 0.108 * s, detail=1)
    if hat == "topper":
        k.cyl("coal", *at(0, 0, 1.25), 0.155 * s, 0.155 * s, 0.025 * s, segs=10)
        k.cyl("coal", *at(0, 0, 1.36), 0.095 * s, 0.105 * s, 0.21 * s, segs=10)
    elif hat == "bonnet":
        k.ball("cream", *at(-0.03, 0, 1.20), 0.128 * s, detail=1)
    else:
        k.cyl("soot", *at(0, 0, 1.26), 0.125 * s, 0.105 * s, 0.075 * s, segs=10)
    for side in ((-1, 1) if cheer else (1,) if flag else ()):
        k.beam(coat, at(0.02, side * 0.16, 0.92), at(0.12, side * 0.24, 1.36), 0.075 * s)
        k.ball("skin", *at(0.12, side * 0.24, 1.40), 0.05 * s, detail=1)
    if flag:
        x1, y1, z1 = at(0.12, 0.24, 1.40)
        k.beam("umber", (x1, y1, z1 - 0.08), (x1, y1, z1 + 0.34), 0.018)
        k.plate(flag, [(0, 0), (0, 0.17), (0.28, 0.085)], y1, 0.012, at=(x1, z1 + 0.16))


# ---- building -----------------------------------------------------------------------------------------------------------
def _shell(k: ArenaKit) -> None:
    for zf in (0.0, -3.4, -6.8):
        body = "crypt" if zf < -6 else "oak"
        k.box(body, 0.36, 0.13, zf - 0.18, 11.02, 4.66, 0.34)
        k.box(body, -5.51, 0.92, zf - 0.18, 0.72, 3.08, 0.34)
        k.box("#6A5A50", -5.51, 0.92, zf, 0.72, 3.08, 0.02)
        # Painted fascia, lit along its length by gas globes
        _half(k, -5.17, 5.89, -2.23, zf - 0.18, 0.10, 0.30)
        for dz in (-0.015, -0.345):
            k.box(GILT, 0.36, -2.26, zf + dz, 11.10, 0.18, 0.055)
        for i in range(19):
            k.ball("glow", -4.90 + 0.58 * i, -2.30, zf - 0.18, 0.062, detail=1)
        # Bunting under the two upper floors
        if zf > -6:
            for i in range(36):
                x = -4.98 + 0.30 * i
                k.plate((_side(x - CX) if i % 2 else CREAM), [(-0.13, 0), (0.13, 0), (0, -0.155)], -2.30, 0.014, at=(x, zf - 0.37))
    k.box("crypt", -5.75, -1.25, -6.98, 1.2, 1.24, 0.36)
    k.box("crypt", 0.0, 0.10, -7.25, 12.2, 5.0, 0.18, bevel=0.02)
    k.box("terracotta", 0, 2.34, -1.9, 11.7, 0.24, 9.8)
    k.box(CREAM, 0, 2.36, 3.12, 11.8, 0.30, 0.30)
    # End walls of brick with cream courses; the front left corner stays open for the lift
    for x, y0, y1 in ((5.63, -2.24, 2.46), (-5.63, -0.60, 2.46)):
        n = 21
        h = (2.98 + 6.8) / n
        for i in range(n):
            pale = i % 3 == 2
            k.box(CREAM if pale else "crypt" if i < 6 else "terracotta", x, (y0 + y1) / 2, -6.8 + h * (i + 0.5), 0.50 if pale else 0.45, y1 - y0, h, bevel=0.012)
    # Slender gilt columns carry the cut edge on the open side
    for z0, z1 in ((0.0, 2.98), (-3.4, -0.36), (-6.8, -3.76)):
        for x in (-5.04, 5.27):
            k.cyl(GILT, x, -2.10, (z0 + z1) / 2, 0.055, 0.055, z1 - z0, segs=12)
            for z, r in ((z0 + 0.08, 0.10), (z1 - 0.07, 0.11), (z0 + 0.95, 0.08)):
                k.cyl(CREAM, x, -2.10, z, r, r, 0.12, segs=12)


def _dome_point(shape, a, e):
    w, rise, depth = shape
    return (CX + w * math.cos(a) * math.cos(e), FRONT + depth * math.sin(a) * math.cos(e), SPRING + rise * math.sin(e))


def _dome(k: InstrumentKit) -> None:
    gores, rows = 18, 8
    for shape, painted in ((DOME_IN, True), (DOME_OUT, False)):
        for i in range(gores):
            red = i < gores / 2
            mat = (CREAM if i % 2 else (PALE_RED if red else PALE_BLUE)) if painted else "copperroof"
            bm = k.bm(mat)
            for j in range(rows):
                q = [_dome_point(shape, math.pi * (i + di) / gores, math.pi / 2 * (j + dj) / rows) for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1))]
                bm.faces.new([bm.verts.new(p) for p in (q if j < rows - 1 else q[:3])])
        for i in range(1, gores):
            a = math.pi * i / gores
            k.tube(GILT if painted else "lead", [_dome_point(shape, a, math.pi / 2 * j / rows) for j in range(rows)], 0.022, segs=6, joints=False)
    # Flat leads between the round dome and the square walls
    bm = k.bm("lead")
    for i in range(gores):
        p, q = (_dome_point(DOME_OUT, math.pi * (i + d) / gores, 0.0) for d in (0, 1))
        bm.faces.new([bm.verts.new(v) for v in ((p[0], p[1], SPRING + 0.03), (q[0], q[1], SPRING + 0.03), (q[0], 2.45, SPRING + 0.03), (p[0], 2.45, SPRING + 0.03))])
    # The cut edge of the dome carries the name
    n = 48
    bm = k.bm(CREAM)
    arc = lambda w, rise, y: [bm.verts.new((CX + w * math.cos(math.pi * i / n), y, SPRING + rise * math.sin(math.pi * i / n))) for i in range(n + 1)]
    lo, hi = (DOME_IN[0], DOME_IN[1]), (DOME_OUT[0], DOME_OUT[1])
    loops = [arc(*lo, FRONT - 0.12), arc(*hi, FRONT - 0.12), arc(*hi, FRONT + 0.12), arc(*lo, FRONT + 0.12)]
    for a, b in zip(loops, loops[1:] + loops[:1]):
        for i in range(n):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    for i in (0, n):
        bm.faces.new([loop[i] for loop in loops])
    for w, rise in (lo, hi):
        k.tube(GILT, [(CX + w * math.cos(math.pi * i / n), FRONT - 0.13, SPRING + rise * math.sin(math.pi * i / n)) for i in range(n + 1)], 0.038, segs=6, joints=False)
    _arc_text(k, "THE ROYAL DUELLING AMPHITHEATRE", 5.09, 1.68, FRONT - 0.135, 0.31)
    # Cupola with the colours of both sides
    z = SPRING + DOME_OUT[1] - 0.03
    k.cyl(CREAM, CX, -1.95, z + 0.05, 0.34, 0.30, 0.14, segs=16)
    for i in range(8):
        a = math.pi / 4 * (i + 0.5)
        k.cyl(GILT, CX + 0.21 * math.cos(a), -1.95 + 0.21 * math.sin(a), z + 0.19, 0.025, 0.025, 0.16, segs=6)
    k.cyl("glow", CX, -1.95, z + 0.19, 0.13, 0.13, 0.14, segs=12)
    k.lathe("copperroof", CX, -1.95, z + 0.26, [(0.31, 0), (0.27, 0.06), (0.10, 0.15), (0.03, 0.20)], segs=16)
    _pennant(k, CX, -1.95, z + 0.42, 0.24, (BLUE, RED))


def _pennant(k: InstrumentKit, x, y, z, h, mats, w=0.52) -> None:
    k.rod("umber", (x, y, z), (x, y, z + h), 0.022, 0.014)
    k.ball(GILT, x, y, z + h + 0.02, 0.035, detail=1)
    top = z + h - 0.02
    if len(mats) == 2:
        k.plate(mats[0], [(-w, -0.11), (0, -0.20), (0, 0)], y, 0.02, at=(x, top))
        k.plate(mats[1], [(w, -0.11), (0, 0), (0, -0.20)], y, 0.02, at=(x, top))
    else:
        k.plate(mats[0], [(0, 0), (0, -0.24), (w, -0.12)], y, 0.02, at=(x, top))


def _arc_text(k: InstrumentKit, string, w, rise, y, size) -> None:
    """Upright letters set along the upper half of an ellipse around the dome's middle."""
    letters = []
    for ch in string:
        if ch == " ":
            letters.append((None, 0.30 * size))
            continue
        k.text(ch, 0, 0, 0, size=size, mat="coal", depth=0.004)
        mesh = bpy.data.objects[f"{k.prefix}_txt{k._text_i - 1}"].data
        xs = [v.co.x for v in mesh.vertices]
        mesh.transform(Matrix.Translation((-(min(xs) + max(xs)) / 2, 0, 0)))
        letters.append((mesh, max(xs) - min(xs)))
    gap = 0.17 * size
    total = sum(adv + gap for _, adv in letters) - gap
    steps = 2000
    path, run = [], 0.0
    for i in range(steps + 1):
        t = math.pi * (1 - i / steps)
        p = (CX + w * math.cos(t), SPRING + rise * math.sin(t))
        run += math.dist(p, path[-1][1]) if path else 0.0
        path.append((run, p, math.atan2(rise * math.cos(t), w * math.sin(t))))  # slope of the path going right
    at = (run - total) / 2
    for mesh, adv in letters:
        mid = at + adv / 2
        _, (x, z), slope = min(path, key=lambda q: abs(q[0] - mid))
        if mesh:
            mesh.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(-slope, 4, "Y"))
        at += adv + gap


def _turrets(k: ArenaKit) -> None:
    for x, y, s in ((5.60, -1.62, 1), (5.60, 1.70, 1), (-5.58, -0.18, -1), (-5.58, 1.70, -1)):
        k.cyl(CREAM, x, y, SPRING + 0.07, 0.42, 0.42, 0.14, segs=8)
        k.cyl("terracotta", x, y, SPRING + 0.42, 0.33, 0.33, 0.60, segs=8)
        k.cyl(CREAM, x, y, SPRING + 0.74, 0.40, 0.40, 0.09, segs=8)
        k.box("coal", x, y - 0.32, SPRING + 0.42, 0.13, 0.04, 0.32)
        k.lathe("copperroof", x, y, SPRING + 0.78, [(0.34, 0), (0.37, 0.10), (0.28, 0.27), (0.10, 0.40), (0.03, 0.50)], segs=12)
        _pennant(k, x, y, SPRING + 1.26, 0.40, (_side(s),), w=0.46)


# ---- Z = 0: the duel ring --------------------------------------------------------------------------------------------------
def _ellipse(ax, ay, t, cy):
    return CX + ax * math.cos(t), cy + ay * math.sin(t)


def _strip(k: ArenaKit, mat, inner, outer, z0, z1) -> None:
    """Closed band between two rows of points, from `z0` up to `z1`."""
    bm = k.bm(mat)
    rows = [[bm.verts.new((*p, z)) for p in pts] for pts, z in ((inner, z0), (inner, z1), (outer, z1), (outer, z0))]
    for a, b in zip(rows, rows[1:] + rows[:1]):
        for i in range(len(a) - 1):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    for i in (0, len(inner) - 1):
        bm.faces.new([r[i] for r in rows])


def _ring(k: ArenaKit) -> None:
    ax, ay, cy = 3.72, 1.36, -0.46
    n = 48
    rim = [_ellipse(ax, ay, 2 * math.pi * i / n, cy) for i in range(n)]
    bm = k.bm(SAWDUST)
    bm.faces.new([bm.verts.new((x, y, 0.016)) for x, y in rim])
    # Kerb in padded panels of each side's colour
    for i in range(0, n, 2):
        idx = [2 * math.pi * (i + d) / n for d in range(3)]
        red = math.cos(idx[1]) > 0
        mat = CREAM if (i // 2) % 2 else (RED if red else BLUE)
        _strip(k, mat, [_ellipse(ax, ay, t, cy) for t in idx], [_ellipse(ax + 0.16, ay + 0.13, t, cy) for t in idx], 0.0, 0.25)
    k.tube(GILT, [(*_ellipse(ax + 0.08, ay + 0.065, 2 * math.pi * i / n, cy), 0.27) for i in range(n + 1)], 0.040, segs=6, joints=False)
    # Scratch line and the two marks
    k.box(CREAM, CX, cy, 0.022, 0.07, 2.1 * ay * 0.94, 0.012)
    for s in (-1, 1):
        k.cyl(CREAM, CX + s * 0.62, -0.95, 0.024, 0.30, 0.30, 0.012, segs=28)
        k.cyl(_side(s), CX + s * 0.62, -0.95, 0.030, 0.23, 0.23, 0.012, segs=28)


def _engine(k: ArenaKit, s) -> None:
    """Calculating engine behind a duellist: columns of figure wheels in a painted case, crank wheel and plume of steam."""
    x, y = CX + s * 2.92, -0.40
    k.box("mahogany", x, y, 0.10, 1.06, 0.80, 0.20, bevel=0.02)
    k.box(_side(s), x, y + 0.12, 0.86, 0.96, 0.50, 1.34, bevel=0.02)
    k.box("coal", x, y - 0.135, 0.88, 0.80, 0.03, 0.94)
    for i in range(5):
        cx = x - 0.30 + 0.15 * i
        k.cyl("iron", cx, y - 0.21, 0.88, 0.018, 0.018, 0.94, segs=6)
        for j in range(6):
            k.cyl(GILT if (i * 5 + j * 3) % 7 else CREAM, cx, y - 0.21, 0.50 + 0.15 * j, 0.062, 0.062, 0.10, segs=12)
    k.box(GILT, x, y + 0.05, 1.56, 1.08, 0.70, 0.08, bevel=0.015)
    k.plate(_side(s), [(-0.44, 0), (0.44, 0), (0.30, 0.16), (0, 0.27), (-0.30, 0.16)], y + 0.02, 0.40, at=(x, 1.60))
    k.cyl(CREAM, x, y - 0.20, 1.70, 0.095, 0.095, 0.03, segs=18, axis="Y")
    k.text("I" if s < 0 else "II", x, y - 0.225, 1.70, size=0.15, mat="coal", depth=0.003)
    k.wheel("iron", x + s * 0.60, y + 0.02, 0.70, 0.36, t=0.07, spokes=6, axis="X", rim=0.18)
    k.cyl("copper", x + s * 0.30, y + 0.20, 1.86, 0.055, 0.045, 0.42, segs=10)
    k.smoke(x + s * 0.30, y + 0.20, 2.06, s=0.20, puffs=4, drift=(-0.3 * s, 0.1), mat="steam")


def _duellist(k: ArenaKit, s) -> None:
    x, y = CX + s * 1.95, -0.65
    face = 0 if s < 0 else 180
    k.worker(x, y, 0.02, face=face, pose="work", coat=_side(s), legs="cream", hat="topper", s=1.04)
    k.beam(GILT, (x - 0.10, y - 0.155, 0.98), (x + 0.10, y - 0.155, 0.62), 0.05, 0.02)
    # Console with its bank of keys and punched tape running away over the sawdust
    dx = CX + s * 1.40
    k.box("mahogany", dx, y, 0.32, 0.42, 0.66, 0.60, bevel=0.02)
    k.box(GILT, dx, y, 0.05, 0.48, 0.72, 0.08)
    k.box(_side(s), dx, y - 0.335, 0.36, 0.28, 0.02, 0.32)
    k.plate(CREAM, [(px * 0.20, pz * 0.20) for px, pz in SHIELD], y - 0.35, 0.012, at=(dx, 0.37))
    k.box(GILT, dx + s * 0.04, y, 0.68, 0.42, 0.64, 0.06, rot=(0, 0.35 * s, 0))
    for i in range(2):
        for j in range(4):
            k.cyl("coal" if (i + j) % 2 else CREAM, dx + s * (0.13 - 0.17 * i), y - 0.22 + 0.145 * j, 0.755 - 0.06 * i, 0.052, 0.052, 0.05, segs=10)
    k.sheet("paper", (dx - s * 0.20, y - 0.10, 0.60), (dx - s * 0.20, y + 0.10, 0.60), (dx - s * 0.42, y + 0.10, 0.03), (dx - s * 0.42, y - 0.10, 0.03), nx=2, nz=4)
    k.sheet("paper", (dx - s * 0.42, y - 0.10, 0.034), (dx - s * 0.42, y + 0.10, 0.034), (dx - s * 0.78, y + 0.22, 0.034), (dx - s * 0.78, y + 0.02, 0.034), nx=2, nz=3)
    # Brass arm from the engine over the duellist to a reading lamp
    k.tube(GILT, [(CX + s * 2.48, y + 0.25, 1.62), (CX + s * 2.20, y + 0.22, 1.80), (CX + s * 1.62, y + 0.10, 1.80), (dx, y, 1.60)], 0.030, segs=8)
    k.lathe(_side(s), dx, y, 1.38, [(0.17, 0), (0.14, 0.08), (0.05, 0.18), (0.03, 0.24)], segs=14)
    k.ball("glow", dx, y, 1.38, 0.075, detail=1)
    # The second, with watch and coat
    k.worker(CX + s * 1.22, 0.52, 0.02, face=270 + 25 * -s, pose="stand", coat="tan", hat="bowler", s=0.92)
    k.beam(_side(s), (CX + s * 1.22 - 0.10, 0.36, 0.95), (CX + s * 1.22 + 0.10, 0.36, 0.78), 0.05, 0.03)


def _umpire(k: ArenaKit) -> None:
    y = 0.66
    k.box("mahogany", CX, y, 0.06, 0.78, 0.60, 0.12, bevel=0.015)
    k.box(GILT, CX, y, 0.125, 0.84, 0.66, 0.03)
    k.worker(CX, y, 0.14, face=270, pose="stand", coat="charcoal", legs="coal", hat="topper", s=0.86)
    k.box("paper", CX, y - 0.115, 0.84, 0.10, 0.03, 0.26)
    for s in (-1, 1):  # both flags held level: nobody has won yet
        k.beam("umber", (CX + s * 0.17, y - 0.08, 0.72), (CX + s * 0.40, y - 0.12, 1.02), 0.024)
        k.plate(_side(s), [(0, 0), (s * 0.27, 0.02), (s * 0.27, -0.18), (0, -0.20)], y - 0.12, 0.014, at=(CX + s * 0.38, 1.03))
    # Ring bell and sand-glass
    bx, gx = CX - 0.72, CX + 0.72
    for d in (-0.20, 0.20):
        k.beam("oak", (bx + d, 0.98, 0.0), (bx + d, 0.98, 0.98), 0.055)
    k.beam("oak", (bx - 0.25, 0.98, 0.98), (bx + 0.25, 0.98, 0.98), 0.065)
    k.lathe("brass", bx, 0.98, 0.52, [(0.19, 0), (0.17, 0.05), (0.12, 0.20), (0.10, 0.32), (0.03, 0.40)], segs=18)
    k.ball("iron", bx, 0.98, 0.50, 0.045, detail=1)
    for z in (0.34, 1.00):
        k.cyl("mahogany", gx, 0.98, z, 0.18, 0.18, 0.05, segs=16)
    k.box("oak", gx, 0.98, 0.16, 0.34, 0.30, 0.32, bevel=0.015)
    k.lathe("glass", gx, 0.98, 0.365, [(0.13, 0), (0.14, 0.12), (0.025, 0.305), (0.14, 0.49), (0.13, 0.61)], segs=16)
    k.lathe("weld", gx, 0.98, 0.37, [(0.142, 0), (0.148, 0.10), (0.06, 0.17), (0.01, 0.20)], segs=16)


def _board(k: ArenaKit) -> None:
    """The great board: clock, two scores on figure drums, five prize shields and the horse race."""
    y = BOARD_Y
    f = y - 0.075  # its face
    for s in (-1, 1):
        k.cyl(GILT, CX + s * 1.50, y + 0.02, 0.70, 0.065, 0.065, 1.40, segs=12)
        k.cyl(CREAM, CX + s * 1.50, y + 0.02, 0.06, 0.13, 0.13, 0.12, segs=12)
        _curtain(k, _side(s), CX + s * 0.42, CX + s * 1.42, y + 0.16, 0.02, 1.40, waves=3.5)
    k.box("#D8B878", CX, y + 0.30, 0.74, 1.0, 0.04, 1.44)
    k.box("mahogany", CX, y, 2.14, 3.20, 0.12, 1.58, bevel=0.02)
    k.box(SLATE, CX, y - 0.06, 2.14, 3.04, 0.03, 1.44)
    for z in (1.36, 2.92):
        k.box(GILT, CX, y - 0.05, z, 3.24, 0.10, 0.06)
    for s in (-1, 1):
        k.box(GILT, CX + s * 1.60, y - 0.05, 2.14, 0.06, 0.10, 1.58)
        k.box(_side(s), CX + s * 0.97, f - 0.01, 2.61, 0.98, 0.03, 0.50)
        for i, digit in enumerate("600" if s < 0 else "500"):
            dx = CX + s * 0.97 + 0.28 * (i - 1)
            k.box("paper", dx, f - 0.04, 2.61, 0.25, 0.03, 0.40)
            k.text(digit, dx, f - 0.06, 2.61, size=0.40, mat="coal", depth=0.003)
        k.plate(_side(s), [(0, 0), (s * 0.92, 0), (s * 0.82, 0.17), (s * 0.30, 0.30), (0, 0.32)], y, 0.10, at=(CX + s * 0.38, 2.92))
        k.ball(GILT, CX + s * 1.46, y, 3.02, 0.09, detail=2)
    # Clock: three minutes left of fifteen
    k.cyl(GILT, CX, y - 0.05, 2.99, 0.50, 0.50, 0.10, segs=36, axis="Y")
    k.cyl("paper", CX, y - 0.105, 2.99, 0.42, 0.42, 0.02, segs=36, axis="Y")
    k.plate("vermilion", [(0, 0)] + [(0.33 * math.sin(-a), 0.33 * math.cos(a)) for a in (math.radians(9 * i) for i in range(9))], y - 0.12, 0.01, at=(CX, 2.99))
    for i in range(12):
        a = math.pi / 6 * i
        k.box("coal", CX + 0.36 * math.sin(a), y - 0.122, 2.99 + 0.36 * math.cos(a), 0.025, 0.01, 0.07, rot=(0, a, 0))
    k.beam("coal", (CX, y - 0.13, 2.99), (CX - 0.33 * math.sin(math.radians(72)), y - 0.13, 2.99 + 0.33 * math.cos(math.radians(72))), 0.01, 0.045)
    k.cyl(GILT, CX, y - 0.135, 2.99, 0.05, 0.05, 0.03, segs=12, axis="Y")
    # Prize shields in the colour of whoever took them
    for i, (prize, owner) in enumerate(SHIELDS):
        sx = CX + (i - 2) * 0.57
        k.plate(GILT, SHIELD, f - 0.015, 0.03, at=(sx, 2.13), s=0.46)
        k.plate(_side(owner) if owner else "paper", SHIELD, f - 0.035, 0.03, at=(sx, 2.13), s=0.40)
        k.text(str(prize), sx, f - 0.060, 2.15, size=0.185, mat="paper" if owner else "coal", depth=0.003)
    # Race of tests passed
    for s, z, done in ((-1, 1.77, 0.75), (1, 1.52, 0.42)):
        k.box("paper", CX, f - 0.01, z, 2.86, 0.03, 0.22)
        k.box(_side(s), CX - 1.38, f - 0.03, z, 0.10, 0.02, 0.22)
        k.fine.box(_side(s), CX, f - 0.03, z - 0.090, 2.66, 0.02, 0.022)
        k.fine.plate(_side(s), HORSE, f - 0.045, 0.02, at=(CX - 1.12 + 2.24 * done, z - 0.02), s=0.31)
        for i in range(12):
            k.fine.box("coal", CX - 1.12 + 0.204 * i, f - 0.03, z + 0.095, 0.014, 0.02, 0.03)
        for i in range(3):
            for j in range(4):
                k.fine.box("coal" if (i + j) % 2 else "paper", CX + 1.28 + 0.05 * i, f - 0.032, z - 0.082 + 0.055 * j, 0.05, 0.02, 0.055)


def _galleries(k: ArenaKit) -> None:
    cy = -0.90
    for z, ax, ay in ((1.06, 4.32, 2.12), (2.16, 4.52, 2.42)):
        for s in (-1, 1):
            t_end = math.acos(1.72 / ax)
            n = 10
            front, back = [], []
            for i in range(n + 1):
                t = t_end * i / n
                dx, dy = s * ax * math.cos(t), ay * math.sin(t)
                reach = min(((5.42 - CX) if s > 0 else (5.16 + CX)) / abs(dx), 3.09 / dy if dy > 1e-6 else 9.0)
                front.append((CX + dx, cy + dy))
                back.append((CX + dx * reach, cy + dy * reach))
            _strip(k, "oak", front, back, z - 0.09, z)
            lean = [(CX + (x - CX) * 0.985, cy + (y - cy) * 0.985) for x, y in front]
            for i in range(n):
                _strip(k, CREAM if i % 2 else _side(s), lean[i:i + 2], front[i:i + 2], z - 0.12, z + 0.32)
                mx, my = (lean[i][0] + lean[i + 1][0]) / 2, (lean[i][1] + lean[i + 1][1]) / 2
                k.ball(GILT, mx, my - 0.02, z + 0.10, 0.055, detail=1)
            for dz, r in ((0.34, 0.034), (-0.12, 0.028)):
                k.tube(GILT, [(x, y, z + dz) for x, y in lean], r, segs=6, joints=False)
            for x, y in lean[1::2]:
                k.ball("glow", x, y - 0.03, z - 0.19, 0.050, detail=1)
            for i in (0, 4, 8):
                foot = 0.0 if z < 2 else 1.06
                k.cyl(GILT, lean[i][0], lean[i][1], (z - 0.12 + foot) / 2, 0.032, 0.032, z - 0.12 - foot, segs=8)
            # Spectators, most of them in their side's favours
            for row, m in enumerate((10, 9)):
                for i in range(m):
                    t = t_end * (i + 0.45 + 0.4 * row) / m
                    u = min(n - 1, int(t / t_end * n))
                    w = t / t_end * n - u
                    p = [front[u][c] + (front[u + 1][c] - front[u][c]) * w for c in (0, 1)]
                    q = [back[u][c] + (back[u + 1][c] - back[u][c]) * w for c in (0, 1)]
                    a = (0.26, 0.72)[row]
                    x, y = p[0] + (q[0] - p[0]) * a, p[1] + (q[1] - p[1]) * a
                    _spectator(k, s, x, y, z + 0.14 * row)
    # Standing room behind the kerb
    for s in (-1, 1):
        for i in range(10):
            t = 0.06 + 0.108 * i
            x, y = CX + s * 4.10 * math.cos(t), -0.62 + 1.74 * math.sin(t)
            _spectator(k, s, x, y, 0.0, low=True)


def _dome_height(x, y) -> float:
    """Height of the painted ceiling above `(x, y)`, or of the leads outside it."""
    w, rise, depth = DOME_IN
    return SPRING + rise * math.sqrt(max(0.0, 1 - ((x - CX) / w) ** 2 - ((y - FRONT) / depth) ** 2))


def _spectator(k: ArenaKit, s, x, y, z, low=False) -> None:
    r = k.rng
    room = 0.0 if low else _dome_height(x, y) - z  # hats, arms and pennons must stay below the ceiling
    hat = r.choice(("cap", "topper", "bonnet", "topper", "bonnet") if room > 0.95 else ("cap", "bonnet", "cap"))
    flag = _side(s) if room > 1.25 and r.random() < 0.40 else None
    face = math.degrees(math.atan2(-0.6 - y, CX - x)) + r.uniform(-12, 12)
    _fan(k, x, y, z, face, _side(s) if r.random() < 0.28 else r.choice(COATS), s=r.uniform(0.72, 0.80), hat=hat, flag=flag, cheer=room > 0.90 and r.random() < 0.35, seated=not low)


def _duel_ring(k: ArenaKit) -> None:
    _floor(k, 0.0, ("#8A6547", "#7C583D"), 2.64, 0.31)
    k.box("#A9686A", 0, 2.20, 1.49, 10.9, 0.04, 2.98)
    _ring(k)
    _galleries(k)
    _board(k)
    _umpire(k)
    for s in (-1, 1):
        _engine(k, s)
        _duellist(k, s)
        # Gas ring over each side, and a limelight in the upper gallery
        cx, cz = CX + s * 3.05, 3.36
        k.ring(GILT, (cx, -0.45, cz), 0.46, 0.028, normal=(0, 0, 1), segs=24)
        for i in range(8):
            a = math.pi / 4 * i
            k.ball("glow", cx + 0.46 * math.cos(a), -0.45 + 0.46 * math.sin(a), cz + 0.10, 0.085, detail=1)
        for a in (0.4, 2.5, 4.6):
            k.beam("iron", (cx + 0.46 * math.cos(a), -0.45 + 0.46 * math.sin(a), cz), (cx, -0.45, cz + 0.50), 0.016)
        k.beam("iron", (cx, -0.45, cz + 0.48), (cx, -0.45, cz + 0.86), 0.022)
        lx = CX + s * 4.72
        k.beam("iron", (lx, -0.86, 2.22), (lx, -0.86, 2.74), 0.05)
        k.cyl("iron", lx - s * 0.05, -0.90, 2.84, 0.12, 0.16, 0.30, segs=14, axis="X", rot=(0, 0.45 * s, 0))
        k.cyl("glow", lx - s * 0.21, -0.90, 2.76, 0.12, 0.12, 0.05, segs=14, axis="X", rot=(0, 0.45 * s, 0))
    # Turnstile by the lift, and the telegraph that sends out the result
    k.box(BLUE, -4.60, -1.56, 0.42, 0.34, 0.36, 0.84, bevel=0.02), k.box(GILT, -4.60, -1.56, 0.86, 0.42, 0.44, 0.05)
    k.cyl(CREAM, -4.60, -1.76, 0.56, 0.13, 0.13, 0.05, segs=16, axis="Y")
    for i in range(3):
        a = math.pi * 2 / 3 * i + math.pi / 2
        k.beam(GILT, (-4.60, -1.80, 0.56), (-4.60 + 0.30 * math.cos(a), -1.80, 0.56 + 0.30 * math.sin(a)), 0.045)
    k.worker(-4.16, -1.40, 0.0, face=200, pose="work", coat="moss", hat="cap", s=0.95, holds="paper")
    tx, ty = 4.55, -1.55
    k.box("oak", tx, ty, 0.52, 0.86, 0.44, 0.07), k.box("oak", tx - 0.34, ty, 0.25, 0.07, 0.36, 0.50), k.box("oak", tx + 0.34, ty, 0.25, 0.07, 0.36, 0.50)
    k.box("mahogany", tx + 0.20, ty, 0.62, 0.26, 0.24, 0.14), k.cyl("brass", tx + 0.20, ty, 0.78, 0.12, 0.12, 0.05, segs=16, axis="Y")
    k.sheet("paper", (tx + 0.06, ty - 0.10, 0.70), (tx + 0.12, ty - 0.10, 0.70), (tx - 0.12, ty - 0.25, 0.10), (tx - 0.18, ty - 0.25, 0.10), nx=1, nz=4)
    k.worker(tx - 0.02, ty + 0.42, 0.0, face=270, pose="work", coat="teal", skirt=True, hat="bonnet", s=0.95)


# ---- Z = -3.4: the matching office -------------------------------------------------------------------------------------------
def _register(k: ArenaKit, x, y, z) -> None:
    """Card drawers with every duellist on file."""
    k.box("mahogany", x, y + 0.62, z + 0.72, 2.10, 0.44, 1.44, bevel=0.02)
    k.box(GILT, x, y + 0.60, z + 1.47, 2.20, 0.52, 0.07)
    for i in range(9):
        for j in range(6):
            dx, dz = x - 0.90 + 0.225 * i, z + 0.18 + 0.215 * j
            open_ = (i, j) in ((3, 3), (7, 1))
            k.box(CREAM if (i + j) % 5 else "tan", dx, y + 0.385 - (0.10 if open_ else 0), dz, 0.20, 0.05 + (0.20 if open_ else 0), 0.185)
            k.ball("brass", dx, y + 0.35 - (0.20 if open_ else 0), dz - 0.03, 0.020, detail=1)
    _label(k, "REGISTER", x, y + 0.50, z + 1.64, 1.30, 0.24, 0.24)
    k.worker(x - 0.62, y - 0.02, z, face=80, pose="reach", coat="plum", skirt=True, hat="none", apron=None)
    k.worker(x + 0.62, y - 0.10, z, face=250, pose="work", coat="umber", hat="none", holds="paper")


def _scales(k: ArenaKit, x, y, z) -> None:
    """Rivals weighed against each other: the closer the ratings, the leveller the beam."""
    k.box("limestone", x, y, z + 0.09, 1.16, 0.86, 0.18, bevel=0.03)
    k.box("mahogany", x, y, z + 0.27, 0.80, 0.62, 0.20, bevel=0.02)
    k.lathe(GILT, x, y, z + 0.36, [(0.20, 0), (0.12, 0.10), (0.085, 0.40), (0.12, 0.46), (0.08, 0.54), (0.075, 1.48), (0.13, 1.56), (0.05, 1.70)], segs=18)
    tilt, arm = 0.045, 1.50
    zb = z + 1.98
    k.plate(GILT, [(-arm, -0.03 - tilt), (-0.5, -0.11 - tilt / 3), (0, -0.13), (0.5, -0.11 + tilt / 3), (arm, -0.03 + tilt), (arm, 0.05 + tilt), (0.4, 0.09), (0, 0.17), (-0.4, 0.09), (-arm, 0.05 - tilt)], y - 0.10, 0.09, at=(x, zb))
    k.cyl("brass", x, y - 0.17, zb, 0.13, 0.13, 0.07, segs=20, axis="Y")
    # Reading arc and needle
    arc = [(0.56 * math.cos(math.radians(a)), 0.56 * math.sin(math.radians(a))) for a in range(200, 341, 10)]
    k.plate("paper", arc + [(px * 0.62, pz * 0.62) for px, pz in reversed(arc)], y - 0.20, 0.03, at=(x, zb))
    for a in range(210, 331, 15):
        c, sn = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.beam("coal", (x + 0.43 * c, y - 0.222, zb + 0.43 * sn), (x + 0.53 * c, y - 0.222, zb + 0.53 * sn), 0.01, 0.022 if a != 270 else 0.05)
    k.beam("vermilion", (x, y - 0.235, zb), (x - 0.045, y - 0.235, zb - 0.52), 0.012, 0.035)
    for s, rating in ((-1, "1512"), (1, "1498")):
        px, ztop, zp = x + s * arm, zb + s * tilt, z + 0.70 + s * tilt
        for a in (0.5, 2.6, 4.7):
            k.beam("iron", (px, y - 0.10, ztop), (px + 0.50 * math.cos(a), y - 0.10 + 0.40 * math.sin(a), zp), 0.016)
        k.lathe(GILT, px, y - 0.10, zp - 0.07, [(0.34, 0), (0.53, 0.05), (0.56, 0.09), (0.53, 0.095)], segs=28)
        k.box("oak", px + s * 0.06, y - 0.02, zp + 0.20, 0.28, 0.28, 0.36)
        k.worker(px + s * 0.06, y - 0.02, zp + 0.02, face=0 if s < 0 else 180, pose="sit", coat=_side(s), hat="bowler" if s < 0 else "cap", s=0.86)
        _label(k, rating, x + s * 0.94, 2.10, z + 1.36, 0.50, 0.24, 0.22, board=_side(s), ink="paper")
    k.worker(x + 0.60, y - 0.42, z, face=130, pose="work", coat="coal", hat="topper")


def _ladder(k: ArenaKit, x, z) -> None:
    """Seven ranks as the rungs of a ladder, with every member's tag hung on one."""
    y = 2.10
    k.box("mahogany", x, y, z + 0.92, 2.30, 0.08, 1.80, bevel=0.015)
    k.box("#3C5A4B", x, y - 0.045, z + 0.92, 2.16, 0.02, 1.68)
    for dx in (-0.98, 0.42):
        k.box("oak", x + dx, y - 0.08, z + 0.92, 0.06, 0.06, 1.72)
    for i, (name, metal) in enumerate(RANKS):
        zr = z + 0.22 + 0.235 * i
        k.box("paper", x - 0.28, y - 0.10, zr, 1.36, 0.03, 0.195)
        k.text(name, x - 0.18, y - 0.12, zr, size=0.158, mat="coal", depth=0.003)
        k.cyl(metal, x - 0.86, y - 0.125, zr, 0.075, 0.075, 0.03, segs=16, axis="Y")
        # Fewer tags the higher you go
        for j in range(max(1, 5 - i)):
            k.box((BLUE, RED, CREAM)[(i + j * 2) % 3], x + 0.55 + 0.105 * j, y - 0.08, zr - 0.01, 0.080, 0.03, 0.15)
    # A clerk moves a winner's tag one rung up
    k.box("oak", x + 1.16, 1.66, z + 0.15, 0.42, 0.42, 0.30, bevel=0.015)
    k.worker(x + 1.16, 1.66, z + 0.30, face=125, pose="reach", coat="weld", hat="none", s=0.95)


def _waiting_bench(k: ArenaKit, x, y, z) -> None:
    k.box("oak", x, y, z + 0.39, 1.90, 0.38, 0.07, bevel=0.01)
    for d in (-0.82, 0.0, 0.82):
        k.box("oak", x + d, y, z + 0.18, 0.08, 0.32, 0.36)
    for d, coat, hat, skirt in ((-0.64, "moss", "cap", False), (0.0, "rose", "bonnet", False), (0.64, "indigo", "topper", False)):
        k.worker(x + d, y + 0.02, z, face=270, pose="sit", coat=coat, hat=hat, skirt=skirt, s=0.96)
        k.box("paper", x + d, y - 0.36, z + 0.60, 0.24, 0.02, 0.17)
    for d, no in ((-0.64, "7"), (0.0, "8"), (0.64, "9")):
        k.text(no, x + d, y - 0.375, z + 0.60, size=0.17, mat="coal", depth=0.003)


def _challenges(k: ArenaKit, x, y, z) -> None:
    """Letters of challenge: a private match for whoever holds the code."""
    k.box("mahogany", x, y, z + 0.54, 1.36, 0.56, 0.08, bevel=0.012)
    for d in (-0.54, 0.54):
        k.box("mahogany", x + d, y, z + 0.25, 0.24, 0.50, 0.50)
        for j in range(2):
            k.ball("brass", x + d, y - 0.26, z + 0.16 + 0.20 * j, 0.024, detail=1)
    # A letter as large as a tray, with its code and seal
    k.box("paper", x - 0.12, y - 0.10, z + 0.76, 0.78, 0.03, 0.40, rot=(-0.25, 0, 0))
    k.text("DUEL42", x - 0.12, y - 0.15, z + 0.83, size=0.19, mat="coal", depth=0.003)
    k.cyl("vermilion", x - 0.12, y - 0.175, z + 0.66, 0.065, 0.065, 0.03, segs=14, axis="Y")
    k.cyl("cream", x + 0.44, y, z + 0.66, 0.035, 0.035, 0.16, segs=8), k.ball("glow", x + 0.44, y, z + 0.77, 0.028, sz=1.6, detail=1)
    for i in range(3):
        k.box("paper", x + 0.44, y - 0.18, z + 0.59 + 0.02 * i, 0.26, 0.16, 0.012, rot=(0, 0, 0.2 * i))
    k.worker(x + 0.02, y + 0.46, z, face=270, pose="work", coat="madder", hat="none")


def _reckoners(k: ArenaKit, x, y, z) -> None:
    """New ratings worked out after each match on an arithmometer."""
    k.box("oak", x, y, z + 0.55, 1.50, 0.62, 0.07, bevel=0.012)
    for d in (-0.64, 0.64):
        k.beam("oak", (x + d, y - 0.24, z), (x + d, y + 0.24, z + 0.52), 0.06), k.beam("oak", (x + d, y + 0.24, z), (x + d, y - 0.24, z + 0.52), 0.06)
    k.box("mahogany", x - 0.18, y - 0.06, z + 0.68, 0.76, 0.34, 0.18, bevel=0.015)
    k.box("brass", x - 0.18, y - 0.06, z + 0.775, 0.70, 0.30, 0.02)
    for i in range(6):
        k.cyl("paper", x - 0.46 + 0.112 * i, y - 0.10, z + 0.79, 0.042, 0.042, 0.02, segs=12)
        k.box("coal", x - 0.46 + 0.112 * i, y - 0.235, z + 0.69, 0.075, 0.02, 0.10)
    k.tube("brass", [(x + 0.14, y - 0.02, z + 0.78), (x + 0.14, y - 0.02, z + 0.90), (x + 0.26, y - 0.02, z + 0.90)], 0.018, segs=6)
    k.box("paper", x + 0.50, y - 0.06, z + 0.60, 0.36, 0.40, 0.03, rot=(0, 0, 0.12))
    for d, coat, skirt in ((-0.42, "teal", True), (0.46, "charcoal", False)):
        k.worker(x + d, y + 0.50, z, face=270, pose="work", coat=coat, skirt=skirt, hat="none", s=0.94)


def _dispatch(k: ArenaKit, x, y, z) -> None:
    """Pairings blown up to the ring by pneumatic tube."""
    for d, m in ((1.02, "copper"), (1.24, "brass")):
        k.cyl(m, x + d, y + 0.10, z + 1.52, 0.065, 0.065, 3.04, segs=12)
        for h in (0.52, 1.20, 2.20):
            k.cyl("iron", x + d, y + 0.10, z + h, 0.085, 0.085, 0.06, segs=12)
    k.box("moss", x + 1.10, y + 0.08, z + 0.26, 0.62, 0.46, 0.50, bevel=0.02)
    k.gauge(x + 1.10, y - 0.18, z + 0.30, r=0.12)
    k.box("oak", x - 0.30, y - 0.04, z + 0.42, 0.62, 0.42, 0.06), k.box("oak", x - 0.54, y - 0.04, z + 0.20, 0.06, 0.36, 0.40), k.box("oak", x - 0.06, y - 0.04, z + 0.20, 0.06, 0.36, 0.40)
    for i, m in enumerate((BLUE, RED, BLUE, RED)):
        k.cyl(m, x - 0.50 + 0.135 * i, y - 0.08, z + 0.55, 0.045, 0.045, 0.20, segs=10)
        k.cyl(GILT, x - 0.50 + 0.135 * i, y - 0.08, z + 0.66, 0.050, 0.050, 0.03, segs=10)
    k.worker(x + 0.50, y + 0.26, z, face=5, pose="work", coat="umber", apron="linen", hat="cap", s=0.95)


def _matching_office(k: ArenaKit, z=-3.4) -> None:
    _floor(k, z, ("#A97B50", "#99693F", "#B4875A"), 1.32, 0.72)
    k.box(WALLPAPER, 0, 2.21, z + 1.52, 10.9, 0.04, 3.04)
    for i in range(27):
        k.box("#8BA692", -5.2 + 0.41 * i, 2.185, z + 1.52, 0.10, 0.012, 3.04)
    k.box("mahogany", 0, 2.17, z + 0.34, 10.9, 0.05, 0.68)
    k.box(GILT, 0, 2.15, z + 0.70, 10.9, 0.05, 0.05)
    _register(k, -3.72, 1.15, z)
    _scales(k, CX, 1.12, z)
    _ladder(k, 3.30, z)
    _waiting_bench(k, -3.60, -1.05, z)
    _challenges(k, -1.20, -1.15, z)
    _reckoners(k, 1.24, -1.15, z)
    _dispatch(k, 3.96, -1.05, z)
    for x in (-4.6, -1.6, 1.8, 4.5):
        k.lantern(x, -0.5, z + 3.04, 0.42)


# ---- Z = -6.8: training rooms and the champions' vault --------------------------------------------------------------------------
def _practice(k: ArenaKit, x, y, z) -> None:
    k.box("oak", x - 0.10, 2.06, z + 1.22, 1.96, 0.07, 1.20)
    k.box(SLATE, x - 0.10, 2.02, z + 1.22, 1.82, 0.03, 1.06)
    # A search tree in chalk, with the way down marked
    nodes = [(0, 0.38), (-0.44, 0.08), (0.44, 0.08), (-0.66, -0.26), (-0.22, -0.26), (0.22, -0.26), (0.66, -0.26)]
    for i, (nx, nz) in enumerate(nodes):
        hot = i in (0, 2, 5)
        if i:
            p = nodes[(i - 1) // 2]
            k.beam("weld" if hot else "paper", (x - 0.10 + p[0], 1.995, z + 1.22 + p[1]), (x - 0.10 + nx, 1.995, z + 1.22 + nz), 0.012, 0.030)
        k.cyl("weld" if hot else "paper", x - 0.10 + nx, 1.985, z + 1.22 + nz, 0.085, 0.085, 0.02, segs=14, axis="Y")
    k.box("oak", x - 1.02, y + 0.32, z + 0.12, 0.50, 0.50, 0.24, bevel=0.015)
    k.worker(x - 1.02, y + 0.32, z + 0.24, face=30, pose="work", coat="weld", hat="topper", s=0.92)
    k.beam("cream", (x - 0.70, y + 0.42, z + 1.02), (x - 0.42, 1.94, z + 1.18), 0.028)
    # Beginner's engine, smaller than those in the ring
    k.box("oak", x + 0.42, y + 0.05, z + 0.30, 0.86, 0.50, 0.60, bevel=0.015)
    k.box("mahogany", x + 0.42, y + 0.12, z + 0.76, 0.70, 0.30, 0.32, bevel=0.015)
    for i in range(5):
        k.cyl("brass", x + 0.16 + 0.13 * i, y - 0.06, z + 0.77, 0.052, 0.052, 0.20, segs=12)
    k.worker(x - 0.28, y - 0.08, z, face=10, pose="work", coat="tan", hat="cap", s=0.95)


def _sparring(k: ArenaKit, x, y, z) -> None:
    # On a dais, so that the pair shows over the bench in front
    k.box(CREAM, x, y, z + 0.13, 2.50, 1.30, 0.26, bevel=0.02), k.box("madder", x, y, z + 0.30, 2.36, 1.16, 0.08, bevel=0.015)
    z += 0.34
    k.cyl("mahogany", x, y, z + 0.60, 0.54, 0.54, 0.06, segs=28), k.cyl("mahogany", x, y, z + 0.30, 0.07, 0.11, 0.60, segs=12), k.cyl("mahogany", x, y, z + 0.03, 0.30, 0.26, 0.06, segs=16)
    # Clock with a face for each side
    k.box("walnut", x, y - 0.06, z + 0.78, 0.62, 0.16, 0.28, bevel=0.02)
    for s, h in ((-1, 10.2), (1, 7.6)):
        k.dial(x + s * 0.15, y - 0.16, z + 0.78, 0.11, hour=h)
        k.cyl(_side(s), x + s * 0.15, y - 0.06, z + 0.94, 0.03, 0.03, 0.05, segs=8)
        k.box("oak", x + s * 0.82, y, z + 0.21, 0.32, 0.32, 0.42)
        k.worker(x + s * 0.82, y, z, face=0 if s < 0 else 180, pose="sit", coat=_side(s), hat="none")
        k.box("paper", x + s * 0.38, y - 0.10, z + 0.64, 0.20, 0.26, 0.012, rot=(0, 0, 0.15 * s))
    _label(k, "PRACTICE", x, 2.10, z + 1.30, 1.40, 0.26, 0.26)


def _vault(k: ArenaKit, x, y, z) -> None:
    """The champion's cup in a round strong room, its door swung wide."""
    zc, r = z + 1.02, 0.94
    k.box("limestone", x, 2.12, z + 1.05, 2.30, 0.10, 2.10)
    k.cyl("glow", x, 2.06, zc, r * 0.86, r * 0.86, 0.04, segs=44, axis="Y")
    k.ring("iron", (x, 1.98, zc), r, 0.105, segs=44, tube=8)
    for i in range(16):
        a = math.pi / 8 * i
        k.cyl("brass", x + r * math.cos(a), 1.86, zc + r * math.sin(a), 0.036, 0.036, 0.05, segs=8, axis="Y")
    # Door leaf seen nearly edge on
    hx = x + r + 0.24
    k.cyl(STEEL, hx, 1.36, zc, r * 0.92, r * 0.92, 0.20, segs=40, axis="X", rot=(0, 0, 0.30))
    k.wheel("brass", hx - 0.17, 1.33, zc, 0.38, t=0.05, spokes=6, axis="X")
    for i in range(6):
        a = math.pi / 3 * i
        k.cyl("brass", hx - 0.15, 1.33 + 0.68 * math.cos(a), zc + 0.68 * math.sin(a), 0.055, 0.055, 0.12, segs=10, axis="X")
    # The cup
    k.cyl("limestone", x, y + 0.20, z + 0.10, 0.52, 0.52, 0.20, segs=24), k.cyl(PLUM, x, y + 0.20, z + 0.32, 0.36, 0.40, 0.26, segs=24)
    k.lathe(GILT, x, y + 0.20, z + 0.45, [(0.24, 0), (0.20, 0.06), (0.07, 0.14), (0.06, 0.28), (0.13, 0.34), (0.30, 0.52), (0.36, 0.82), (0.33, 0.86), (0.39, 0.92), (0.36, 0.96)], segs=28, smooth=True)
    for s in (-1, 1):
        k.ring(GILT, (x + s * 0.40, y + 0.20, z + 1.12), 0.17, 0.032, segs=20)
        k.sheet(_side(s), (x + s * 0.02, y - 0.14, z + 0.86), (x + s * 0.12, y - 0.16, z + 0.86), (x + s * 0.30, y - 0.20, z + 0.48), (x + s * 0.18, y - 0.20, z + 0.44), nx=2, nz=3)
    k.lathe(GILT, x, y + 0.20, z + 1.41, [(0.33, 0), (0.22, 0.10), (0.06, 0.16), (0.05, 0.22), (0.08, 0.27), (0.02, 0.33)], segs=24, smooth=True)
    k.worker(x - 0.92, y - 0.02, z, face=310, coat="#B23C32", hat="topper", pose="stand")
    k.beam("umber", (x - 0.76, y - 0.24, z), (x - 0.76, y - 0.24, z + 1.25), 0.04)


def _badges(k: ArenaKit, x, z) -> None:
    """The seven badges of rank, from iron to the jewelled crown."""
    y = 2.12
    k.box("mahogany", x, y, z + 1.13, 2.16, 0.10, 1.32, bevel=0.02), k.box(PLUM, x, y - 0.05, z + 1.13, 2.02, 0.03, 1.20)
    spots = [(-0.74, 0.74), (-0.25, 0.74), (0.25, 0.74), (0.74, 0.74), (-0.56, 1.30), (0.0, 1.30), (0.58, 1.30)]
    for i, ((dx, dz), (_, metal)) in enumerate(zip(spots, RANKS)):
        cx, cz, r = x + dx, z + dz, 0.150 + 0.012 * i
        for s in (-1, 1):
            k.plate(_side(s), [(0, 0.10), (s * 0.13, 0.10), (s * 0.13, 0.32), (0, 0.32)], y - 0.08, 0.02, at=(cx, cz))
        k.box(GILT, cx, y - 0.10, cz + 0.32, 0.30, 0.03, 0.045)
        points = 6 + 2 * i  # the higher the rank, the finer the star
        star = [((r if j % 2 else r * 1.32) * math.sin(math.pi * j / points), (r if j % 2 else r * 1.32) * math.cos(math.pi * j / points)) for j in range(2 * points)]
        k.plate(metal if i < 6 else GILT, star, y - 0.12, 0.05, at=(cx, cz))
        k.cyl("paper" if i < 6 else "vermilion", cx, y - 0.155, cz, r * 0.62, r * 0.62, 0.03, segs=20, axis="Y")
        if i < 6:
            k.text("I II III IV V VI".split()[i], cx, y - 0.175, cz, size=0.13, mat="coal", depth=0.003)
        else:
            k.plate(GILT, [(-0.10, -0.06), (0.10, -0.06), (0.12, 0.07), (0.05, 0.0), (0, 0.10), (-0.05, 0.0), (-0.12, 0.07)], y - 0.18, 0.02, at=(cx, cz))


def _gymnasium(k: ArenaKit, x, y, z) -> None:
    """Dumb-bells and Indian clubs: a sound mind in a sound body."""
    gx = x - 0.66
    k.box("#6E4B3A", x - 0.10, y, z + 0.02, 2.30, 0.80, 0.03)
    k.worker(gx, y, z + 0.03, face=270, pose="reach", coat="cream", legs="charcoal", hat="none")
    k.cyl("iron", gx, y - 0.24, z + 1.40, 0.028, 0.028, 0.86, segs=8, axis="X")
    for s in (-1, 1):
        k.ball("coal", gx + s * 0.44, y - 0.24, z + 1.40, 0.135, detail=2)
    k.box("oak", x + 0.52, y + 0.14, z + 0.40, 1.00, 0.10, 0.08), k.box("oak", x + 0.08, y + 0.14, z + 0.20, 0.08, 0.30, 0.40), k.box("oak", x + 0.96, y + 0.14, z + 0.20, 0.08, 0.30, 0.40)
    for i in range(5):
        k.lathe((BLUE, "cream", RED, "cream", BLUE)[i], x + 0.16 + 0.18 * i, y + 0.02, z + 0.16, [(0.05, 0), (0.075, 0.16), (0.03, 0.40), (0.022, 0.52), (0.036, 0.56)], segs=10)
    for i, r in enumerate((0.10, 0.085, 0.07)):
        for s in (-1, 1):
            k.ball("iron", x + 0.26 + 0.32 * i + s * 0.085, y - 0.42, z + r, r, detail=1, smooth=False)
        k.cyl("iron", x + 0.26 + 0.32 * i, y - 0.42, z + r, 0.025, 0.025, 0.16, segs=6, axis="X")


def _mending(k: ArenaKit, x, y, z) -> None:
    k.bench(x, y, z, w=1.50, d=0.54, h=0.60, vise=True)
    k.gear("brass", x - 0.36, y - 0.02, z + 0.86, 0.23, t=0.07, teeth=16)
    k.gear(STEEL, x + 0.02, y + 0.02, z + 0.78, 0.15, t=0.07, teeth=12, phase=0.2)
    for i in range(3):
        k.cyl(GILT if i % 2 else CREAM, x + 0.30, y - 0.06, z + 0.66 + 0.10 * i, 0.085, 0.085, 0.075, segs=14)
    k.box("iron", x + 0.54, y - 0.12, z + 0.64, 0.26, 0.07, 0.05, rot=(0, 0, 0.5))
    k.box("oak", x + 0.02, y + 0.46, z + 0.19, 0.34, 0.30, 0.38)
    k.worker(x + 0.02, y + 0.46, z, face=270, pose="sit", coat="slateblue", apron="umber", hat="cap", s=0.92)


def _replays(k: ArenaKit, x, y, z) -> None:
    """Old matches kept on wax cylinders and heard again through a brass horn."""
    k.box("mahogany", x, y, z + 0.24, 0.96, 0.52, 0.48, bevel=0.02)
    for i in range(6):
        for j in range(2):
            k.cyl((CREAM, "tan", BLUE, CREAM, RED, "tan")[(i + j) % 6], x - 0.36 + 0.145 * i, y - 0.27, z + 0.14 + 0.19 * j, 0.058, 0.058, 0.05, segs=12, axis="Y")
    k.box("oak", x + 0.12, y, z + 0.54, 0.50, 0.34, 0.12, bevel=0.012)
    k.cyl("umber", x + 0.12, y - 0.04, z + 0.67, 0.075, 0.075, 0.34, segs=16, axis="X")
    k.wheel("brass", x + 0.42, y - 0.04, z + 0.67, 0.11, t=0.03, spokes=5, axis="X")
    k.rod("brass", (x + 0.06, y - 0.05, z + 0.75), (x - 0.10, y - 0.12, z + 0.88), 0.022, 0.05)
    k.rod(GILT, (x - 0.10, y - 0.12, z + 0.88), (x - 0.28, y - 0.40, z + 0.98), 0.05, 0.25, segs=20)
    k.rod("umber", (x - 0.278, y - 0.396, z + 0.978), (x - 0.290, y - 0.415, z + 0.986), 0.20, 0.20, segs=20)
    for d, coat, f in ((-0.98, "plum", 10), (0.94, "moss", 180)):
        k.worker(x + d, y + 0.10, z, face=f, pose="work", coat=coat, hat="bowler" if d > 0 else "none", skirt=d < 0, holds="paper")


def _engraver(k: ArenaKit, x, y, z) -> None:
    k.bench(x, y, z, w=1.30, d=0.50, h=0.60)
    k.lathe(SILVER, x - 0.40, y - 0.04, z + 0.63, [(0.13, 0), (0.05, 0.06), (0.05, 0.12), (0.17, 0.22), (0.20, 0.40), (0.18, 0.42)], segs=18, smooth=True)
    for i in range(3):
        k.box("coal", x - 0.40, y - 0.235, z + 0.90 + 0.05 * i, 0.20, 0.01, 0.014)
    k.plate(GILT, SHIELD, y - 0.10, 0.04, at=(x + 0.42, z + 0.84), s=0.38)
    k.plate("mahogany", SHIELD, y - 0.13, 0.02, at=(x + 0.42, z + 0.84), s=0.30)
    k.box("oak", x, y + 0.42, z + 0.24, 0.34, 0.30, 0.48)
    k.worker(x, y + 0.42, z + 0.10, face=270, pose="sit", coat="teal", apron="tan", hat="none", s=0.90)
    k.cyl("brass", x + 0.72, y + 0.10, z + 0.72, 0.03, 0.05, 0.24, segs=8), k.ball("glow", x + 0.72, y + 0.10, z + 0.90, 0.075, detail=1)


def _training_vault(k: ArenaKit, z=-6.8) -> None:
    _floor(k, z, ("#8B8276", "#7D756A"), 1.05, 0.72)
    k.box("#A8705A", 0, 2.21, z + 1.52, 10.9, 0.04, 3.04)
    for i in range(12):
        k.box("#965F4C", 0, 2.185, z + 0.12 + 0.25 * i, 10.9, 0.012, 0.035)
    for x in (-4.98, -2.30, -0.12, 2.62, 4.98):
        k.box("limestone", x, 2.05, z + 1.02, 0.24, 0.26, 2.04, bevel=0.025)
        k.box(CREAM, x, 2.02, z + 2.08, 0.36, 0.34, 0.14)
    _practice(k, -3.62, 1.15, z)
    _sparring(k, -1.20, 1.05, z)
    _vault(k, 1.18, 1.15, z)
    _badges(k, 3.82, z)
    _gymnasium(k, -3.62, -1.05, z)
    _mending(k, -1.20, -1.10, z)
    _replays(k, 1.22, -1.10, z)
    _engraver(k, 3.72, -1.10, z)
    for x in (-4.4, -1.4, 1.6, 4.4):
        k.lantern(x, -0.5, z + 3.04, 0.42)


# ---- the street door ---------------------------------------------------------------------------------------------------------------
def _street(k: ArenaKit) -> None:
    k.street_and_earth(traffic=False)
    k.hansom(7.35, 1.35, 0.0, face=0, s=0.80, body="coal")
    # Bill pillar with tonight's match
    px, py = 6.62, 0.30
    k.cyl(CREAM, px, py, 0.80, 0.34, 0.34, 1.42, segs=20), k.cyl("moss", px, py, 0.10, 0.40, 0.40, 0.18, segs=20)
    k.cyl("moss", px, py, 1.56, 0.42, 0.42, 0.12, segs=20), k.lathe("copperroof", px, py, 1.62, [(0.38, 0), (0.30, 0.16), (0.08, 0.28), (0.03, 0.40)], segs=16)
    k.box(BLUE, px - 0.11, py - 0.345, 1.18, 0.22, 0.03, 0.34), k.box(RED, px + 0.11, py - 0.345, 1.18, 0.22, 0.03, 0.34)
    k.text("I", px - 0.11, py - 0.365, 1.18, size=0.24, mat="paper", depth=0.003), k.text("II", px + 0.11, py - 0.365, 1.18, size=0.24, mat="paper", depth=0.003)
    k.box("weld", px, py - 0.345, 0.70, 0.44, 0.03, 0.40), k.text("DUEL", px, py - 0.365, 0.78, size=0.15, mat="coal", depth=0.003), k.text("8 pm", px, py - 0.365, 0.61, size=0.13, mat="coal", depth=0.003)
    # Sandwich-board man and the queue for seats
    sx, sy = 7.46, -1.35
    k.worker(sx, sy, 0.0, face=285, pose="stand", coat="umber", hat="topper")
    k.box("paper", sx + 0.02, sy - 0.20, 0.62, 0.52, 0.04, 0.76)
    for text, dz, size, ink in (("BLUE", 0.24, 0.19, BLUE), ("v", 0.03, 0.15, "coal"), ("RED", -0.19, 0.20, RED)):
        k.text(text, sx + 0.02, sy - 0.225, 0.62 + dz, size=size, mat=ink, depth=0.004)
    k.worker(8.22, -0.95, 0.0, face=185, pose="stride", coat="rose", skirt=True, hat="bonnet")
    k.worker(8.62, -0.72, 0.0, face=185, pose="stride", coat="charcoal", hat="topper")
    k.worker(7.55, -0.10, 0.0, face=190, pose="stand", coat="teal", skirt=True, hat="bonnet")
    k.worker(8.06, 0.02, 0.0, face=190, pose="stand", coat="moss", hat="bowler")
    k.lamp(6.34, -1.90, 0.07)


def build_district_cutaway(coll) -> List[object]:
    """Build the Royal Duelling Amphitheatre section into `coll`."""
    k = ArenaKit(coll, "Arena", seed=1768)
    _shell(k)
    dome = InstrumentKit(coll, "ArenaDome", seed=1768)
    _dome(dome)
    dome.finish()
    for obj in coll.objects:
        if obj.name.startswith("ArenaDome"):
            obj.visible_shadow = False  # daylight must reach the galleries
    _turrets(k)
    _duel_ring(k)
    _matching_office(k)
    _training_vault(k)
    _street(k)
    k.finish()
    ak.add_elevator_shaft(coll, "Arena")
    return list(coll.objects)
