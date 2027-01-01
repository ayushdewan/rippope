"""The things that stand in for panels on the map: a building's lift board, the city's finger post and the playbill.

Renders, each with transparent RGBA at two pixels a point:
  - `lift_crown`   the floor dial on its cornice, with clockwork on one side and the lift's cat on the other
  - `lift_shaft`   the shaft between two iron columns: brick with rails and rope on the left, boards on the right.
                   The app cuts it off at the bottom where the floors end
  - `lift_base`    the plinth under it
  - `lift_car`     the little cage with its attendant, which rides beside the floors
  - `sign_lamp`    a gas lamp on its post, which the app cuts off where the ground is
  - `sign_right`, `sign_left`   painted boards that point one way or the other; `sign_here` the one for where one is
  - `bill_sheet`, `bill_top`   the playbill in the corner: its paper down to the bottom edge, which the app cuts off at
                   the top, and its top edge with the clip that holds it
  - `ticket`       what one clicks on it to go in
  - `badge_00` to `badge_14`   the emblem of each district

Everything is laid out in points of the app from the top left corner of its picture (`Piece`), so the numbers here are
the ones that `app/rippope/map/signs.blood` places floors, needle and writing by. 100 points are one unit, which
keeps hatching and washes as coarse as in the cutaways.

    /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
        --python tools/blender/render_lift_board.py

    LB_ONLY=lift_crown,sign_right   just these
    LB_OUT=/some/folder             somewhere else than `resources/props`
    LB_SAMPLES=40                   samples a pixel
"""

from __future__ import annotations

import math
import os
import pathlib
import subprocess
import sys
import tempfile
import time

import bpy
import bmesh
from mathutils import Matrix, Vector

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import coords  # noqa: E402
import engraving_style as es  # noqa: E402
from shell import cog, inlay_front  # noqa: E402
from victorian_kit import Kit, wash  # noqa: E402

UV = str(pathlib.Path.home() / ".local/bin/uv")
FONT = HERE.parent.parent / "resources" / "fonts" / "Grenze-SemiBold.ttf"
OUT = pathlib.Path(os.environ.get("LB_OUT") or HERE.parent.parent / "resources" / "props")
SAMPLES = int(os.environ.get("LB_SAMPLES", "40"))
PT = 0.01
# Rendered this many times larger than two pixels a point, then scaled down.
OVER = 2
TILT = math.radians(11.0)
INK_PT = 1.15
# The light bleaches it to about the color of the cards on the machines. The app makes what is nearly white or fully red
# glow, which would wash out the writing, so both of these stay below that.
PAPER = "#CCC7BB"
GILT = "#BE9549"


class Piece:
    """One picture, `w` by `h` points. `d` is always the depth towards the viewer, in points."""

    def __init__(self, name: str, w: float, h: float, ink: float = INK_PT):
        self.name, self.w, self.h, self.ink = name, w, h, ink
        self.k = Kit(coords.get_or_create_collection("Piece"), name)
        # What is printed on something has no outline of its own.
        self.printed = Kit(coords.get_or_create_collection("NoInk"), name + "_printed")

    def x(self, x):
        return (x - self.w / 2) * PT

    def z(self, y, d=0.0):
        """Height of what shows `y` points from the top while standing `d` in front of the picture."""
        return ((self.h / 2 - y) * PT + d * PT * math.sin(TILT)) / math.cos(TILT)

    def at(self, x, y, d=0.0):
        return (self.x(x), -d * PT, self.z(y, d))

    def box(self, mat, x0, y0, x1, y1, d0, d1, bevel=0.0):
        """From `(x0, y0)` to `(x1, y1)` on its front, which stands `d1` out; its back is at `d0`."""
        top, low = self.z(y0, d1), self.z(y1, d1)
        self.k.box(mat, (self.x(x0) + self.x(x1)) / 2, -(d0 + d1) / 2 * PT, (top + low) / 2, (x1 - x0) * PT, (d1 - d0) * PT, top - low, bevel=bevel * PT)

    def flat(self, mat, pts, d0, d1, printed=False):
        """Board cut along `pts`, points of the picture in either order."""
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
        pts = pts if area < 0 else pts[::-1]
        bm = (self.printed if printed else self.k).bm(mat)
        front = [bm.verts.new(self.at(x, y, d1)) for x, y in pts]
        back = [bm.verts.new((v.co.x, -d0 * PT, v.co.z)) for v in front]
        bm.faces.new(front)
        bm.faces.new(back[::-1])
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((front[j], front[i], back[i], back[j]))

    def fan(self, mat, x, y, r, d0, d1, segs=44):
        """Upper half of a disc around `(x, y)`."""
        self.flat(mat, [(x - r * math.cos(math.pi * i / segs), y - r * math.sin(math.pi * i / segs)) for i in range(segs + 1)], d0, d1)

    def ball(self, mat, x, y, d, r, sx=1.0, sy=1.0, sz=1.0, smooth=True):
        self.k.ball(mat, *self.at(x, y, d), r * PT, sx=sx, sy=sy, sz=sz, smooth=smooth)

    def rod(self, mat, pts, r, joints=True, segs=10):
        self.k.tube(mat, [self.at(*p) for p in pts], r * PT, segs=segs, joints=joints)

    def turned(self, mat, x, y, d, profile, segs=20, smooth=False):
        """Turned solid standing at `(x, y)`, from `(radius, height)` pairs."""
        bx, by, bz = self.at(x, y, d)
        self.k.lathe(mat, bx, by, bz, [(r * PT, h * PT) for r, h in profile], segs=segs, smooth=smooth)

    def cog(self, mat, x, y, d, r, **kw):
        cog(self.k, mat, *self.at(x, y, d), r * PT, t=0.04, **kw)

    def inlay(self, mat, x, y, d, w, h, lozenge=False):
        inlay_front(self.k, mat, *self.at(x, y, d), w * PT, h * PT, lozenge=lozenge)

    def disc(self, mat, x, y, r, d0, d1, segs=48, printed=False):
        self.flat(mat, [(x + r * math.cos(2 * math.pi * i / segs), y + r * math.sin(2 * math.pi * i / segs)) for i in range(segs)], d0, d1, printed)

    def bar(self, mat, a, b, w, d0, d1, printed=False):
        """Flat strip `w` wide from `a` to `b`."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy)
        ox, oy = -dy / n * w / 2, dx / n * w / 2
        self.flat(mat, [(a[0] + ox, a[1] + oy), (b[0] + ox, b[1] + oy), (b[0] - ox, b[1] - oy), (a[0] - ox, a[1] - oy)], d0, d1, printed)

    def text(self, string, x, y, d, size, mat):
        """Lettering in the face that the app uses for headings, middled on `(x, y)`."""
        curve = bpy.data.curves.new("letters", "FONT")
        curve.font = bpy.data.fonts.load(str(FONT), check_existing=True)
        curve.body, curve.size, curve.extrude = string, size * PT, 0.002
        curve.align_x, curve.align_y = "CENTER", "CENTER"
        tmp = bpy.data.objects.new("letters", curve)
        bpy.context.scene.collection.objects.link(tmp)
        mesh = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(tmp, do_unlink=True)
        mesh.transform(Matrix.Translation(self.at(x, y, d)) @ Matrix.Rotation(math.radians(90), 4, "X"))
        mesh.materials.clear()
        mesh.materials.append(wash(mat))
        coords.get_or_create_collection("NoInk", clear=False).objects.link(bpy.data.objects.new("letters", mesh))

    def finish(self):
        self.k.finish()
        self.printed.finish()


# ---- the lift board ---------------------------------------------------------------------------------------------------
W = 220.0


def curl(cx, cy, r0, r1, a0, turns, d, n=22, flip=1):
    """Points of a wrought scroll that winds in from radius `r0` to `r1`."""
    out = []
    for i in range(n + 1):
        f = i / n
        a = a0 + flip * turns * 2 * math.pi * f
        r = r0 + (r1 - r0) * f
        out.append((cx + r * math.cos(a), cy - r * math.sin(a), d))
    return out


def cat(p: Piece, x, y, d):
    """The lift's cat, sitting with its tail over the edge."""
    p.turned("coal", x, y, d, [(8.5, 0), (10.0, 4), (9.0, 11), (6.0, 18), (4.5, 21)], segs=16, smooth=True)
    p.ball("coal", x - 1.5, y - 25.0, d + 1.0, 7.4, sx=1.08, sz=0.95)
    for s in (-1, 1):
        p.flat("coal", [(x - 1.5 + s * 7.0, y - 27.0), (x - 1.5 + s * 6.0, y - 37.0), (x - 1.5 + s * 1.0, y - 31.0)], d - 1.0, d + 2.0)
        p.ball("weld", x - 1.5 + s * 3.0, y - 25.6, d + 7.6, 1.5, smooth=False)
        p.ball("coal", x + s * 4.0, y - 1.5, d + 9.0, 3.4, sx=1.0, sy=1.3, sz=0.8)
    p.ball("rose", x - 1.5, y - 22.6, d + 8.4, 0.9, smooth=False)
    p.rod("crimson", [(x - 6.5, y - 18.6, d + 3.0), (x - 1.0, y - 17.4, d + 6.6), (x + 4.5, y - 18.6, d + 3.0)], 1.3)
    p.ball("brass", x - 1.0, y - 15.8, d + 7.4, 1.8, smooth=False)
    p.rod("coal", [(x + 8, y - 2, d + 4), (x + 13, y - 1, d + 7), (x + 15.5, y + 6, d + 8), (x + 14, y + 14, d + 8), (x + 16.5, y + 20, d + 8), (x + 20, y + 19, d + 8)], 2.1)


def lift_crown():
    p = Piece("lift_crown", W, 128.0)
    cx, cy = 110.0, 100.0
    # Clockwork behind the dial that turns its needle
    p.cog("copper", 31, 82, -7, 17, teeth=14, spokes=5)
    p.cog("brass", 50, 57, -11, 13, teeth=12, spokes=4, phase=0.2)
    p.cog("iron", 25, 55, -14, 9, teeth=10, spokes=0)
    # Dial: rim, face and the crimson boss that the needle turns on
    p.fan("mahogany", cx, cy, 73, -4, 0)
    p.fan("brass", cx, cy, 68.5, 0, 5)
    p.fan(PAPER, cx, cy, 62.5, 5, 6)
    p.fan("brass", cx, cy, 20, 6, 8)
    p.fan("crimson", cx, cy, 16.5, 8, 9.5)
    for i in range(1, 12):
        a = math.pi * i / 12
        p.ball("brass", cx - 70.8 * math.cos(a), cy - 70.8 * math.sin(a), 0.6, 1.5, smooth=False)
    # Bell on the top
    p.turned("brass", cx, 29.5, 0, [(9, 0), (9, 2.5), (4, 3.5)], segs=14)
    p.turned("brass", cx, 26.5, 0, [(9.5, 0), (8.6, 2), (7.4, 8), (4.6, 12), (1.6, 13.2)], segs=18, smooth=True)
    p.ball("crimson", cx, 11.4, 0, 2.6)
    # Scrolls that hold the dial up, and the lift's cat
    p.rod("iron", [(168, 98, -4), (176, 84, -4)] + curl(181, 76, 9.5, 2.5, math.pi * 1.1, 1.05, -4, flip=-1), 1.7, joints=False)
    cat(p, 191, 100, 6)
    # Cornice, with the name on its frieze
    p.box("brass", 6, 99, 214, 104, -14, 15, bevel=0.8)
    p.box("mahogany", 10, 104, 210, 124, -14, 9)
    p.box("walnut", 34, 106.5, 186, 121.5, 0, 10)
    p.box("brass", 8, 124, 212, 128.6, -14, 13, bevel=0.6)
    p.text("L I F T", cx, 113.6, 10.4, 15.5, "weld")
    for x in (66, 154):
        p.inlay("brass", x, 114, 10, 11, 9, lozenge=True)
    for x in (22, 198):
        p.turned("brass", x, 118.5, 9, [(6.5, 0), (7.5, 3), (6.5, 7), (3.5, 9)], segs=12)
    return p


def column(p: Piece, x, y0, y1, r, mat, collars):
    p.k.cyl(mat, *p.at(x, (y0 + y1) / 2, 0), r * PT, r * PT, (y1 - y0) * PT / math.cos(TILT), segs=14)
    for y in collars:
        p.turned("brass", x, y, 0, [(r + 0.6, 0), (r + 2.2, 1.2), (r + 2.2, 4.4), (r + 0.6, 5.6)], segs=14)


def lift_shaft():
    h = 640.0
    p = Piece("lift_shaft", W, h)
    # Brick behind the car, boards behind the floors
    p.box("walnut", 14, -20, 206, h + 20, -16, -12)
    y, row = -4.0, 0
    while y < h + 10:
        x = 18.0 - (row % 2) * 7.0
        while x < 60.0:
            a, b = max(x, 16.0), min(x + 12.6, 60.0)
            if b - a > 2.5:
                p.inlay("redbrick" if (row * 7 + int(x)) % 5 else "terracotta", (a + b) / 2, y + 3.4, -12, b - a, 5.6)
            x += 14.0
        y += 7.2
        row += 1
    for i, x in enumerate((62, 91, 120, 149, 178)):
        p.box("umber" if i % 2 else "mahogany", x, -20, x + 28, h + 20, -12, -9 - (i % 2))
    # Rails and rope
    for x in (24, 55):
        p.rod("iron", [(x, -20, -8), (x, h + 20, -8)], 1.3)
    p.rod("rope", [(39.5, -20, -6), (39.5, h + 20, -6)], 1.1)
    every = 91.0
    collars = [14 + every * i for i in range(8)]
    column(p, 13.5, -20, h + 20, 5.2, "teal", collars)
    column(p, 206.5, -20, h + 20, 5.2, "teal", collars)
    p.box("iron", 59.5, -20, 63.0, h + 20, -12, -5)
    return p


def lift_base():
    p = Piece("lift_base", W, 48.0)
    p.box("brass", 5, 4, 215, 9, -14, 15, bevel=0.8)
    p.box("mahogany", 9, 9, 211, 34, -14, 10)
    p.box("brass", 5, 34, 215, 39, -14, 14, bevel=0.8)
    p.box("brass", 46, 13, 174, 30.5, 9, 11.5, bevel=0.6)
    p.text("Mind your hat", 110, 21.4, 11.8, 14.0, "coal")
    for x in (51.5, 168.5):
        p.ball("iron", x, 22, 11.6, 1.5, smooth=False)
    for x in (25, 195):
        p.cog("brass", x, 21.5, 12, 8, teeth=10, spokes=4)
        p.turned("iron", x, 47, 2, [(5, 0), (8.5, 2.5), (8.5, 5.5), (5, 8)], segs=14, smooth=True)
    return p


def lift_car():
    p = Piece("lift_car", 40.0, 54.0)
    cx, foot = 20.0, 50.0
    p.box("cream", 7, 19, 33, 34, -9, -7)
    p.box("teal", 7, 34, 33, foot - 2, -9, -6.6)
    p.turned("brass", cx, foot + 1.5, 0, [(15.0, 0), (15.0, 3.2)], segs=4)
    p.box("brass", 4.5, foot - 3.5, 35.5, foot, -9, 9)
    for x in (6.0, 34.0):
        for d in (-7.5, 7.5):
            p.rod("brass", [(x, foot - 3, d), (x, 18, d)], 1.15)
    p.box("brass", 4.0, 15.5, 36.0, 19.0, -9, 9)
    n = 7
    for sx in (-1.0, 0.0, 1.0):
        p.rod("brass", [(cx + sx * 14 * math.cos(math.pi / 2 * i / n), 15.5 - 10.0 * math.sin(math.pi / 2 * i / n), 7.0 * math.cos(math.pi / 2 * i / n)) for i in range(n + 1)], 1.0, joints=False)
    p.ball("brass", cx, 4.4, 0, 2.4, smooth=False)
    x, y, z = p.at(cx, foot - 3.2, 0)
    p.k.worker(x, y, z, face=278, pose="stand", coat="vermilion", legs="indigo", hat="cap", s=0.215)
    p.ball("glow", cx + 9.5, 22.0, 4, 2.6, smooth=False)
    return p


# ---- the finger post of the city --------------------------------------------------------------------------------------
def sign_lamp():
    h = 420.0
    p = Piece("sign_lamp", 72.0, h)
    cx = 36.0
    p.k.cyl("moss", *p.at(cx, (60 + h + 20) / 2, 0), 0.046, 0.046, (h - 40) * PT / math.cos(TILT), segs=12)
    p.turned("brass", cx, 72, 0, [(5, 0), (7.5, 1.5), (7.5, 5), (5, 7)], segs=14)
    p.rod("moss", [(cx - 21, 64, 0), (cx + 21, 64, 0)], 1.7)
    for s in (-1, 1):
        p.ball("brass", cx + s * 22, 64, 0, 2.7, smooth=False)
    p.turned("moss", cx, 60, 0, [(4.5, 0), (9, 4), (8, 7)], segs=6)
    # Lantern: glass that widens upwards between four ribs, under a hat
    p.turned("glow", cx, 53, 0, [(7.2, 0), (12.6, 24)], segs=6)
    for i in range(6):
        a = 2 * math.pi * i / 6
        c, s = math.cos(a), math.sin(a)
        p.rod("iron", [(cx + 7.6 * c, 53.5, 7.6 * s), (cx + 13.2 * c, 29, 13.2 * s)], 0.8)
    p.turned("moss", cx, 30, 0, [(16, 0), (15, 3), (8, 10), (6.5, 11), (6.5, 14), (3, 17)], segs=6)
    p.ball("brass", cx, 10.4, 0, 3.0, smooth=False)
    p.turned("brass", cx, 8, 0, [(1.4, 0), (0.6, 5.5)], segs=8)
    return p


def sign_board(name, mat, edge, tip):
    """A board of 200 by 38 points with its point to the right (`tip` 1), to the left (-1) or nowhere (0)."""
    p = Piece(name, 200.0, 40.0)
    if tip == 0:
        p.flat(edge, [(3, 3), (197, 3.5), (193, 20), (197, 36), (3, 36.5), (7, 20)], -4, 1)
        p.flat(mat, [(6.6, 5.8), (193.2, 6.2), (189.6, 20), (193.2, 33.2), (6.6, 33.8), (10.4, 20)], 1, 2.4)
        return p

    def m(pts):
        return pts if tip > 0 else [(200.0 - x, y) for x, y in pts]

    p.flat(edge, m([(3, 3), (181, 3.5), (197, 19.5), (181, 36), (3, 36.5), (6, 20)]), -4, 1)
    p.flat(mat, m([(6.6, 5.8), (179.8, 6.2), (192.8, 19.5), (179.8, 33.2), (6.6, 33.8), (9.2, 20)]), 1, 2.4)
    for x, y in m([(13, 10.5), (13, 29.0)]):
        p.ball("iron", x, y, 2.6, 1.5, smooth=False)
    return p


# ---- the playbill -----------------------------------------------------------------------------------------------------
BILL_W = 396.0


def bill_edge(y, side, inset, r):
    """The edge of the sheet from left to right at height `y`: its corners are bitten off, on top (`side` 1) or below."""
    out = []
    x0, x1 = 3.0 + inset, BILL_W - 3.0 - inset
    y += side * inset
    for i in range(9):
        a = math.pi / 2 * i / 8
        out.append((x0 + r * math.sin(a), y + side * r * math.cos(a)))
    return out + [(x0 + x1 - x, yy) for x, yy in reversed(out)]


def bill(p, top, low):
    """The sheet between the edges that `top` and `low` give for an inset: the paper, and the two rules printed on it."""
    p.flat(PAPER, top(0.0) + low(0.0)[::-1], -3, 0)
    for mat, inset, d in (("umber", 6.0, 0.10), (PAPER, 7.5, 0.16), ("weld", 9.0, 0.22), (PAPER, 9.8, 0.28)):
        p.flat(mat, top(inset) + low(inset)[::-1], d - 0.05, d, printed=True)


def straight(y):
    return lambda inset: [(3.0 + inset, y), (BILL_W - 3.0 - inset, y)]


def bill_sheet():
    p = Piece("bill_sheet", BILL_W, 330.0)
    bill(p, straight(-20.0), lambda inset: bill_edge(327.0, -1, inset, 11.0))
    return p


def bill_top():
    p = Piece("bill_top", BILL_W, 56.0)
    bill(p, lambda inset: bill_edge(13.0, 1, inset, 11.0), straight(76.0))
    # The clip that it hangs from
    x = 318.0
    p.box("brass", x - 24, 9, x + 24, 21, -5, 6, bevel=1.0)
    p.box("mahogany", x - 20, 12, x + 20, 17.5, 5, 7)
    p.rod("iron", [(x - 11, 10, 2), (x - 8, 3.4, 3), (x + 8, 3.4, 3), (x + 11, 10, 2)], 1.3)
    for s in (-1, 1):
        p.ball("brass", x + s * 16, 14.8, 7.4, 1.7, smooth=False)
    return p


def ticket():
    w, h = 156.0, 42.0
    p = Piece("ticket", w, h)

    def shape(m):
        r, out = 6.5 + m * 0.35, []
        for x0, y0, sx, sy in ((2 + m, 2 + m, 1, 1), (w - 2 - m, 2 + m, -1, 1), (w - 2 - m, h - 2 - m, -1, -1), (2 + m, h - 2 - m, 1, -1)):
            arc = [(x0 + sx * r * math.sin(a), y0 + sy * r * math.cos(a)) for a in (math.pi / 2 * i / 6 for i in range(7))]
            out += arc if sx * sy > 0 else arc[::-1]
        return out

    p.flat(GILT, shape(0.0), -3, 0)
    p.flat("mahogany", shape(3.4), 0.05, 0.10, printed=True)
    p.flat(GILT, shape(4.5), 0.11, 0.16, printed=True)
    return p


# ---- the emblems of the districts -------------------------------------------------------------------------------------
FIELDS = ("indigo", "moss", "plum", "indigo", "teal", "cream", "mahogany", "indigo", "moss", "teal", "plum", "slateblue", "madder", "#849E43", "terracotta")


def star(p, mat, x, y, r, d0, d1):
    p.flat(mat, [(x + (r if i % 2 == 0 else r * 0.45) * math.sin(math.pi * i / 5), y - (r if i % 2 == 0 else r * 0.45) * math.cos(math.pi * i / 5)) for i in range(10)], d0, d1)


def cask(p, x, y0, y1, end, belly, d):
    """An upright cask on its axis `x`, `belly` to each side in the middle and `end` at its heads, with two hoops printed on it."""

    def staves(a, b, n=10):
        side = []
        for i in range(n + 1):
            y = a + (b - a) * i / n
            f = (2 * y - y0 - y1) / (y1 - y0)
            side.append((belly - (belly - end) * f * f, y))
        return [(x + r, y) for r, y in side] + [(x - r, y) for r, y in reversed(side)]

    h = y1 - y0
    p.flat("chestnut", staves(y0, y1), d, d + 3)
    for a, b in ((0.13, 0.24), (0.76, 0.87)):
        p.flat("weld", staves(y0 + a * h, y0 + b * h, n=4), d + 3.2, d + 3.3, printed=True)


# One scale of a hop, as wide and as high as 1, and where they sit on the cone from its tip upwards, with their greens.
HOP_SCALE = [(-0.26, 0.0), (0.26, 0.0), (0.46, 0.16), (0.50, 0.36), (0.36, 0.66), (0.0, 1.0), (-0.36, 0.66), (-0.50, 0.36), (-0.46, 0.16)]
HOP_ROWS = ((0.60, (0.0,), "#A9C25C"), (0.39, (-0.21, 0.21), "#C3D36E"), (0.18, (-0.28, 0.28, 0.0), "#D6E08C"), (0.0, (-0.19, 0.19), "#C3D36E"))


def hop(p, x, y, w, h, d):
    """A hop cone that hangs from `(x, y)`. Only its outline is inked: the scales are printed on it with dark gaps between."""
    sw, sh, gap = w * 0.46, h * 0.40, 0.55
    scales = [(x + a * w, y + top * h, mat) for top, row, mat in HOP_ROWS for a in row]

    def rim(cx, cy):
        return [(cx + a * (sw + 2 * gap), cy - gap + b * (sh + 2 * gap)) for a, b in HOP_SCALE]

    def reach(v):
        """How far the scales stick out to a side at height `v`."""
        out = 0.0
        for cx, cy, _ in scales:
            pts = rim(cx, cy)
            for a, b in zip(pts, pts[1:] + pts[:1]):
                if min(a[1], b[1]) <= v <= max(a[1], b[1]) and a[1] != b[1]:
                    out = max(out, a[0] + (b[0] - a[0]) * (v - a[1]) / (b[1] - a[1]) - x)
        return out

    top, low = y - gap + 0.02, y + HOP_ROWS[0][0] * h + sh + gap - 0.02
    side = [(reach(v), v) for v in (top + (low - top) * i / 48 for i in range(49))]
    p.flat("moss", [(x + r, v) for r, v in side] + [(x - r, v) for r, v in reversed(side)], d, d + 1)
    for i, (cx, cy, mat) in enumerate(scales):
        e = d + 1.05 + 0.12 * i
        p.flat("moss", rim(cx, cy), e, e + 0.04, printed=True)
        p.flat(mat, [(cx + a * sw, cy + b * sh) for a, b in HOP_SCALE], e + 0.05, e + 0.08, printed=True)


def badge(i):
    p = Piece(f"badge_{i:02d}", 48.0, 48.0, ink=1.3)
    c = 24.0
    p.disc("brass", c, c, 22.6, -4, 0)
    p.disc(FIELDS[i], c, c, 18.8, 0, 0.8)
    if i == 0:  # A reel of thread for the textile mill
        for y0, y1 in ((10.5, 14.5), (33.5, 37.5)):
            p.box("weld", 13.5, y0, 34.5, y1, 1, 8, bevel=0.6)
        p.box("vermilion", 16.5, 14.5, 31.5, 33.5, 1, 6)
        for y in (18.5, 22.5, 26.5, 30.5):
            p.bar("cream", (16.5, y + 0.8), (31.5, y - 0.8), 0.9, 6.0, 6.3, printed=True)
        p.rod("vermilion", [(31, 31, 6), (36.5, 29, 6), (37.5, 23, 6)], 0.9)
    elif i == 1:  # Weights in order of size
        for x, r, h in ((12.6, 3.6, 8.0), (21.6, 4.8, 13.0), (33.0, 6.0, 18.5)):
            p.box("weld", x - r, 34.5 - h, x + r, 34.5, 1, 7, bevel=0.6)
            p.box("weld", x - 1.3, 34.5 - h - 2.2, x + 1.3, 34.5 - h, 2, 5)
            p.ball("weld", x, 34.5 - h - 3.6, 3.5, 2.3)
        p.box("walnut", 8.6, 34.5, 39.4, 37.2, 1, 8)
    elif i == 2:  # A glass to search with
        p.bar("weld", (26.6, 27.0), (36.0, 36.4), 4.6, 1, 4)
        p.disc("brass", 20.6, 20.8, 10.2, 1, 5)
        p.disc("steam", 20.6, 20.8, 7.4, 5, 5.5)
        p.bar("teal", (16.8, 22.4), (22.0, 16.4), 1.3, 5.5, 5.7, printed=True)
    elif i == 3:  # Big Ben's face
        p.disc("weld", c, c, 15.2, 1, 3)
        p.disc("paper", c, c, 12.8, 3, 4)
        for k in range(12):
            a = math.pi * k / 6
            p.bar("coal", (c + 9.6 * math.sin(a), c - 9.6 * math.cos(a)), (c + 11.6 * math.sin(a), c - 11.6 * math.cos(a)), 1.3, 4, 4.2, printed=True)
        p.bar("coal", (c - 1.0, c + 1.4), (c + 5.0, c - 6.6), 2.0, 4.2, 4.6, printed=True)
        p.bar("coal", (c + 1.6, c + 0.4), (c - 6.8, c - 2.4), 2.3, 4.2, 4.6, printed=True)
        p.disc("vermilion", c, c, 1.9, 4.6, 5.0, printed=True)
    elif i == 4:  # A locomotive coming at you
        p.box("coal", 20.6, 8.4, 27.4, 15.6, 1, 5)
        p.box("brass", 19.0, 7.0, 29.0, 9.6, 1, 6)
        p.disc("vermilion", c, 23.6, 10.0, 1, 5)
        p.disc("coal", c, 23.6, 7.2, 5, 6)
        p.disc("glow", c, 23.6, 3.4, 6, 7)
        p.box("vermilion", 10.0, 32.0, 38.0, 36.4, 1, 7)
        for x in (14.6, 33.4):
            p.disc("weld", x, 34.2, 2.7, 7, 8.5)
    elif i == 5:  # A tree in a pot
        p.box("timber", 22.2, 24.0, 25.8, 33.0, 1, 4)
        for x, y, r in ((17.6, 21.4, 6.6), (30.4, 21.4, 6.6), (c, 15.6, 7.8)):
            p.ball("moss", x, y, 2.5, r, sy=0.6, smooth=True)
        for x, y in ((18.0, 21.0), (29.4, 23.0), (25.0, 14.4), (31.4, 17.8)):
            p.ball("vermilion", x, y, 8.0, 1.5, smooth=False)
        p.flat("terracotta", [(16.6, 31.4), (31.4, 31.4), (29.2, 39.2), (18.8, 39.2)], 1, 7)
    elif i == 6:  # The key to the vaults
        p.disc("weld", 24.0, 15.0, 6.8, 1, 4)
        p.disc("mahogany", 24.0, 15.0, 3.2, 4, 4.4)
        p.box("weld", 22.3, 21.0, 25.7, 38.6, 1, 4)
        for y in (29.6, 34.6):
            p.box("weld", 25.7, y, 31.6, y + 3.2, 1, 4)
    elif i == 7:  # Moon and star
        arc = [(22.4 + 11.4 * math.cos(a), 24.4 - 11.4 * math.sin(a)) for a in (math.radians(62 + 236 * k / 20) for k in range(21))]
        back = [(27.8 + 8.9 * math.cos(a), 24.4 - 8.9 * math.sin(a)) for a in (math.radians(88 + 184 * k / 16) for k in range(17))]
        p.flat("weld", arc + back[::-1], 1, 4)
        star(p, "cream", 31.4, 20.2, 5.4, 1, 4)
        for x, y in ((29.0, 32.4), (35.8, 28.8)):
            p.disc("cream", x, y, 1.1, 1, 2, segs=10, printed=True)
    elif i == 8:  # A die for counting and chance
        p.flat("cream", [(c, 10.0), (36.0, 16.4), (c, 23.0), (12.0, 16.4)], 1, 5)
        p.flat("linen", [(12.0, 16.4), (c, 23.0), (c, 38.0), (12.0, 31.0)], 1, 5)
        p.flat("rope", [(36.0, 16.4), (c, 23.0), (c, 38.0), (36.0, 31.0)], 1, 5)
        p.disc("vermilion", c, 16.5, 2.4, 5.0, 5.3, printed=True)
        for x, y in ((15.6, 22.6), (18.2, 27.2), (20.8, 31.8), (28.2, 25.8), (31.8, 29.2)):
            p.disc("coal", x, y, 1.6, 5.0, 5.3, segs=16, printed=True)
    elif i == 9:  # A piece of type
        p.box("cream", 12.4, 12.4, 35.6, 35.6, 1, 5, bevel=0.8)
        p.text("A", c, 23.2, 5.2, 29.0, "coal")
    elif i == 10:  # A bolt of lightning
        p.flat("weld", [(27.6, 7.6), (14.6, 25.6), (22.6, 25.6), (19.4, 40.4), (33.6, 20.8), (25.4, 20.8)], 1, 5)
    elif i == 11:  # The foundry's anvil
        p.flat("coal", [(8.6, 17.4), (37.4, 17.4), (37.4, 21.6), (29.4, 24.6), (28.0, 30.0), (33.0, 33.6), (33.0, 36.8), (15.6, 36.8), (15.6, 33.6), (20.6, 30.0), (19.4, 25.0), (14.6, 23.6)], 1, 6)
        star(p, "ember", 28.0, 11.8, 4.6, 1, 5)
        star(p, "weld", 19.0, 12.6, 3.0, 1, 5)
    elif i == 12:  # The citadel
        p.flat("linen", [(14.0, 37.0), (14.0, 17.0), (17.6, 17.0), (17.6, 20.0), (22.0, 20.0), (22.0, 17.0), (26.0, 17.0), (26.0, 20.0), (30.4, 20.0), (30.4, 17.0), (34.0, 17.0), (34.0, 37.0)], 1, 5)
        p.flat("coal", [(20.6, 37.0), (20.6, 29.6), (22.0, 27.0), (c, 26.0), (26.0, 27.0), (27.4, 29.6), (27.4, 37.0)], 5, 5.4)
        p.rod("coal", [(c, 20.0, 3), (c, 8.6, 3)], 0.8)
        p.flat("weld", [(24.6, 8.4), (33.0, 11.0), (24.6, 13.8)], 2, 4)
    elif i == 13:  # A cask of the brewery with a hop on it
        cask(p, c, 9.6, 38.6, 8.9, 12.9, 1)
        hop(p, c, 14.8, 12.8, 19.4, 6)
    else:  # The pottery's loving cup, one ear for each of two hands
        for s in (-1, 1):
            p.disc("weld", c + s * 10.6, 20.4, 6.0, 1, 3)
            p.disc(FIELDS[i], c + s * 11.0, 20.4, 3.3, 3, 3.3)
        p.flat("cream", [(13.6, 12.6), (34.4, 12.6), (32.6, 23.6), (28.6, 29.2), (25.9, 31.0), (25.9, 34.0), (31.4, 36.6), (31.4, 39.4), (16.6, 39.4), (16.6, 36.6), (22.1, 34.0), (22.1, 31.0), (19.4, 29.2), (15.4, 23.6)], 3.5, 7)
        p.flat("indigo", [(14.3, 17.4), (33.7, 17.4), (32.9, 22.4), (15.1, 22.4)], 7, 7.3, printed=True)
        p.box("weld", 12.4, 10.4, 35.6, 14.0, 3.5, 8)
    return p


PIECES = {
    "lift_crown": lift_crown, "lift_shaft": lift_shaft, "lift_base": lift_base, "lift_car": lift_car, "sign_lamp": sign_lamp,
    "sign_right": lambda: sign_board("sign_right", PAPER, "umber", 1),
    "sign_left": lambda: sign_board("sign_left", PAPER, "umber", -1),
    "sign_here": lambda: sign_board("sign_here", GILT, "mahogany", 0),
    "bill_sheet": bill_sheet, "bill_top": bill_top, "ticket": ticket,
    **{f"badge_{i:02d}": (lambda i=i: badge(i)) for i in range(len(FIELDS))},
}


def clear():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)


def light(rig):
    """The cutaways' daylight from the upper left, but even over any height."""
    for name, energy, color, angle, away in (
        ("Key", 2.9, (1.0, 0.945, 0.855), 4.0, (-0.62, -1.0, 0.95)),
        ("Fill", 0.95, (0.96, 0.94, 0.90), 30.0, (0.9, -1.0, 0.25)),
    ):
        data = bpy.data.lights.new(name, type="SUN")
        data.energy, data.color, data.angle = energy, color, math.radians(angle)
        obj = bpy.data.objects.new(name, data)
        obj.rotation_euler = (-Vector(away)).to_track_quat("-Z", "Y").to_euler()
        rig.objects.link(obj)


def camera(rig, p: Piece):
    data = bpy.data.cameras.new("Front")
    data.type = "ORTHO"
    data.sensor_fit = "HORIZONTAL"
    data.ortho_scale = p.w * PT
    data.clip_end = 100.0
    obj = bpy.data.objects.new("Front", data)
    obj.location = (0.0, -20.0 * math.cos(TILT), 20.0 * math.sin(TILT))
    obj.rotation_euler = (math.radians(90.0) - TILT, 0.0, 0.0)
    rig.objects.link(obj)
    bpy.context.scene.camera = obj


SHRINK = """import sys
from PIL import Image
a = Image.open(sys.argv[1]).convert("RGBa")
a.resize((int(sys.argv[3]), int(sys.argv[4])), Image.LANCZOS).convert("RGBA").save(sys.argv[2], format="WEBP", quality=94, method=6)
"""


def main():
    only = [n for n in os.environ.get("LB_ONLY", "").split(",") if n]
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lift_board_"))
    for name, build in PIECES.items():
        if only and name not in only:
            continue
        t = time.time()
        clear()
        p = build()
        p.finish()
        rig = coords.get_or_create_collection("Rig")
        light(rig)
        camera(rig, p)
        es.setup_engraving_world(transparent=True)
        px = 2 * OVER
        # Freestyle multiplies the width of the line style by that of the scene, and both are set to the same.
        es.configure_engraving_cycles(samples=SAMPLES, res_x=int(p.w * px), res_y=int(p.h * px), transparent=True, freestyle_thickness=math.sqrt(p.ink * px))
        raw, inked = tmp / f"{name}.png", tmp / f"{name}_ink.png"
        bpy.context.scene.render.filepath = str(raw)
        bpy.ops.render.render(write_still=True)
        subprocess.run([UV, "run", "-q", "--with", "pillow", "--with", "numpy", "python3", str(HERE / "engraving_postpass.py"), str(raw), str(inked), "cutaway_alpha", str(OVER)], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([UV, "run", "-q", "--with", "pillow", "python3", "-c", SHRINK, str(inked), str(OUT / f"{name}.webp"), str(int(p.w * 2)), str(int(p.h * 2))], check=True)
        print(f"LB {name} {time.time() - t:.0f}s", flush=True)


main()
