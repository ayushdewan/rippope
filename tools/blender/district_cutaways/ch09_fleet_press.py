"""Ch09 District Cutaway: Fleet Street Press (Strings & Parsing), the offices of a daily newspaper.

  - Roof and facade: THE FLEET GAZETTE masthead board, a clock in a Dutch gable, a frieze of bill posters, slate
    roof with composing-room skylights, chimneys and the pigeon loft of the racing-news birds.
  - Floor 0, newsroom and composing room. Copy travels left to right along the back (editor at a roll-top desk, two
    linotypes, compositors at their type cases, galley proofs) and comes back along the front (the imposing stone, the
    wood engraver, the reporters' table, the file stand).
  - Floor 1, press hall. The Lightning rotary fills the back wall: reels, two printing towers with the web threaded
    between their cylinders, the folder, then the chute to despatch. In front: bundles, the contents-bill flatbed,
    the folding table and the truck of stereotype plates.
  - Floor 2, foundry and paper store. The mill engine that drives it all, stereotype casting, the stack of reels, the
    papermaker's vat; in front a Hollander beater, a reel on its bogie, plate finishing and the ink vats.
  - Street: a Gazette van backed up for bundles, a hansom, newsvendors with placards, a hoarding covered in bills.

The walls are "streaky bacon" brickwork (red courses banded with stone) and the floors are cut to show brick jack
arches between riveted iron joists. `PlateKit` holds the helpers that `ch10_telegraph.py` uses too.
"""

from __future__ import annotations

import math
import pathlib
import sys
from typing import List, Optional, Sequence, Tuple

_BLENDER_DIR = str(pathlib.Path(__file__).resolve().parent.parent)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import coords
from district_cutaways import _arch_kit as ak
from victorian_kit import Kit

COLL_NAME = "LDN_Cutaway_Ch09"

_REPO = pathlib.Path(__file__).resolve().parents[3]
# The first file that exists wins; without any of them Blender's own font is used.
_FONTS = {
    "blackletter": [_REPO / "resources/fonts/Grenze-SemiBold.ttf"],
    "slab": [pathlib.Path("/System/Library/Fonts/Supplemental/SuperClarendon.ttc"), pathlib.Path("/System/Library/Fonts/Supplemental/Rockwell.ttc")],
}
GOLD = "#E3BE62"
_LIGHT_INKS = ("cream", "paper", "linen", "weld", GOLD)


# ---------------------------------------------------------------------------------------------------------------------
# Helpers shared by the press and the telegraph
# ---------------------------------------------------------------------------------------------------------------------
def web_path(circles: Sequence[Tuple[float, float, float, int]], step: float = 0.35) -> List[Tuple[float, float]]:
    """Points `(x, z)` of a paper web or belt pulled tight around `circles`.

    Each circle is `(x, z, radius, turn)`, `turn` being 1 if the web runs counter-clockwise around it as seen by the
    viewer and -1 if clockwise. The path starts on the first circle and ends on the last.
    """
    legs = []
    for (ax, az, ar, ad), (bx, bz, br, bd) in zip(circles, circles[1:]):
        dx, dz = bx - ax, bz - az
        sa, sb = ar * ad, br * bd
        th = math.atan2(dz, dx) + math.asin(max(-1.0, min(1.0, (sa - sb) / math.hypot(dx, dz))))
        nx, nz = math.sin(th), -math.cos(th)
        legs.append(((ax + sa * nx, az + sa * nz), (bx + sb * nx, bz + sb * nz)))
    pts = [legs[0][0]]
    for (x, z, r, d), (_, arrive), (leave, _) in zip(circles[1:-1], legs, legs[1:]):
        a0, a1 = math.atan2(arrive[1] - z, arrive[0] - x), math.atan2(leave[1] - z, leave[0] - x)
        turn = (a1 - a0) * d % (2 * math.pi)
        n = max(1, int(turn / step))
        pts += [(x + r * math.cos(a0 + d * turn * i / n), z + r * math.sin(a0 + d * turn * i / n)) for i in range(n + 1)]
    pts.append(legs[-1][1])
    return pts


class PlateKit(Kit):
    """`Kit` plus lettering in period faces, webs, coils, windows, clocks and a few more hats."""

    def lettering(self, string: str, x, y, z, size=0.3, mat="charcoal", font="slab", weight: Optional[float] = None, depth=0.01, face=270.0, tilt=0.0, mirror=False, align="CENTER") -> None:
        """Lettering that reads from the front. `tilt` leans it back (degrees); `mirror` reverses it, as type is set.

        The ink line drawn around every letter eats into light strokes and fattens dark ones, so by default light
        letters are cut a little bolder and dark ones a little finer.
        """
        import bpy
        from mathutils import Matrix

        curve = bpy.data.curves.new("tmp_lettering", "FONT")
        path = next((p for p in _FONTS[font] if p.exists()), None)
        if path:
            curve.font = bpy.data.fonts.load(str(path), check_existing=True)
        if weight is None:
            weight = min(0.007, size * 0.03) * (1 if mat in _LIGHT_INKS else -1)
        curve.body, curve.size, curve.extrude, curve.offset, curve.space_character = string, size, depth, weight, 1.08
        curve.align_x, curve.align_y, curve.resolution_u = align, "CENTER", 2
        obj = bpy.data.objects.new("tmp_lettering", curve)
        bpy.context.scene.collection.objects.link(obj)
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.curves.remove(curve)
        mesh.transform(
            Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(face - 270.0), 4, "Z") @ Matrix.Rotation(math.radians(90.0 - tilt), 4, "X")
            @ Matrix.Diagonal((-1.0 if mirror else 1.0, 1.0, 1.0, 1.0))
        )
        self.bm(mat).from_mesh(mesh)
        bpy.data.meshes.remove(mesh)

    def board(self, string, x, y, z, w, h=0.26, board="umber", ink="cream", size=None, font="slab", t=0.04) -> None:
        """Painted notice with a thin moulding, facing the viewer."""
        self.box("brass", x, y, z, w + 0.05, t, h + 0.05)
        self.box(board, x, y - 0.012, z, w, t, h)
        self.lettering(string, x, y - t / 2 - 0.018, z, size=size or min(h * 0.85, w / max(1, len(string)) * 1.55), mat=ink, font=font)

    def ring(self, mat, x, y, z, R, r, axis="Z", segs=24, sides=5, smooth=False) -> None:
        """Hoop or one turn of a coil, `R` to the middle of the cord."""
        bm = self.bm(mat, smooth)
        rows = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            row = []
            for j in range(sides):
                b = 2 * math.pi * j / sides
                q, h = R + r * math.cos(b), r * math.sin(b)
                u, v = q * math.cos(a), q * math.sin(a)
                row.append(bm.verts.new({"Z": (x + u, y + v, z + h), "Y": (x + u, y + h, z + v), "X": (x + h, y + u, z + v)}[axis]))
            rows.append(row)
        for i in range(segs):
            for j in range(sides):
                m, n = (i + 1) % segs, (j + 1) % sides
                bm.faces.new((rows[i][j], rows[m][j], rows[m][n], rows[i][n]))

    def cord(self, mat, pts: Sequence[Tuple[float, float, float]], r, segs=10) -> None:
        """Rope or cable swept through `pts` in one piece: without inner joints it takes ink only along its sides."""
        from mathutils import Vector

        bm = self.bm(mat)
        ps = [Vector(p) for p in pts]
        side, rows = None, []
        for i, p in enumerate(ps):
            d = (ps[min(i + 1, len(ps) - 1)] - ps[max(i - 1, 0)]).normalized()
            ref = side if side is not None else (Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 1, 0)))
            side = (ref - d * ref.dot(d)).normalized()
            up = d.cross(side)
            rows.append([bm.verts.new(p + r * (math.cos(a) * side + math.sin(a) * up)) for a in (2 * math.pi * j / segs for j in range(segs))])
        for a, b in zip(rows, rows[1:]):
            for j in range(segs):
                bm.faces.new((a[j], a[(j + 1) % segs], b[(j + 1) % segs], b[j]))
        bm.faces.new(rows[0])
        bm.faces.new(list(reversed(rows[-1])))

    def ribbon(self, mat, pts: Sequence[Tuple[float, float]], y0, y1, t=0.022) -> None:
        """Web of paper, belt or tape along `(x, z)` points, spanning `y0 .. y1`."""
        bm = self.bm(mat)
        rows = []
        for i, (x, z) in enumerate(pts):
            (ax, az), (bx, bz) = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
            q = math.hypot(bx - ax, bz - az) or 1.0
            nx, nz = -(bz - az) / q * t / 2, (bx - ax) / q * t / 2
            rows.append([bm.verts.new(p) for p in ((x + nx, y0, z + nz), (x + nx, y1, z + nz), (x - nx, y1, z - nz), (x - nx, y0, z - nz))])
        for a, b in zip(rows, rows[1:]):
            for j in range(4):
                bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]))
        bm.faces.new(rows[0])
        bm.faces.new(list(reversed(rows[-1])))

    def prism(self, mat, outline: Sequence[Tuple[float, float, float]], push: Tuple[float, float, float]) -> None:
        """Flat polygon given thickness by the vector `push`."""
        bm = self.bm(mat)
        front = [bm.verts.new(p) for p in outline]
        back = [bm.verts.new([a + b for a, b in zip(p, push)]) for p in outline]
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        for i in range(len(front)):
            j = (i + 1) % len(front)
            bm.faces.new((front[i], back[i], back[j], front[j]))

    def man(self, x, y, z, face=270.0, pose="stand", hat="cap", s=1.0, **kw) -> None:
        """`worker` with three more hats: `paper` (a pressman's folded square), `visor` (a green eyeshade), `bun` (no hat)."""
        extra = hat in ("paper", "visor", "bun")
        self.worker(x, y, z, face=face, pose=pose, hat="none" if extra else hat, s=s, **kw)
        if not extra:
            return
        at = self._place(x, y, z, face, s)
        f = {"push": 0.20, "work": 0.07, "stride": 0.05}.get(pose, 0.0) * 1.25
        u = (0.46 if pose == "sit" else 0.60) + 0.42 + 0.17
        if hat == "paper":
            self.box("paper", *at(f, 0, u + 0.115), 0.185 * s, 0.185 * s, 0.10 * s, rot=(0, 0, math.radians(face)))
        elif hat == "visor":
            self.beam("moss", at(f + 0.05, 0, u + 0.05), at(f + 0.18, 0, u + 0.02), 0.17 * s, 0.02 * s)
        else:
            self.ball("umber", *at(f - 0.09, 0, u + 0.09), 0.058 * s, detail=1)

    def clock(self, x, y, z, r, hour=4, minute=10, rim="brass") -> None:
        """Dial facing the viewer."""
        self.cyl(rim, x, y, z, r, r, 0.08, segs=28, axis="Y")
        self.cyl("paper", x, y - 0.042, z, r * 0.86, r * 0.86, 0.012, segs=28, axis="Y")
        for i in range(12):
            a = i * math.pi / 6
            c, s = math.sin(a), math.cos(a)
            self.beam("charcoal", (x + c * r * 0.66, y - 0.052, z + s * r * 0.66), (x + c * r * 0.79, y - 0.052, z + s * r * 0.79), r * 0.06, 0.008)
        for a, q, w in ((math.radians(30 * hour + minute / 2), 0.44, 0.09), (math.radians(6 * minute), 0.66, 0.06)):
            self.beam("coal", (x, y - 0.058, z), (x + math.sin(a) * r * q, y - 0.058, z + math.cos(a) * r * q), r * w, 0.01)

    def sash(self, x, y, z0, w, h, frame="cream", cols=3, rows=4, arched=True, view=None) -> None:
        """Window in the back wall. `view(kit, x, y, z0, w, h)` may put a skyline behind the glazing bars."""
        self.box("glass", x, y, z0 + h / 2, w, 0.03, h)
        if view:
            view(self, x, y - 0.02, z0, w, h)
        if arched:
            self.cyl("glass", x, y + 0.006, z0 + h, w / 2, w / 2, 0.03, segs=20, axis="Y")
            ak.add_arch_ring(self.bm(frame), x, y - 0.02, z0 + h, w / 2, w / 2, 0.07, 0.08, segs=12)
        else:
            self.box(frame, x, y - 0.02, z0 + h + 0.035, w + 0.14, 0.08, 0.07)
        for sx in (-1, 1):
            self.box(frame, x + sx * (w / 2 + 0.035), y - 0.02, z0 + h / 2, 0.07, 0.08, h)
        self.box(frame, x, y - 0.05, z0 - 0.03, w + 0.22, 0.14, 0.06)
        for i in range(1, cols):
            self.box(frame, x - w / 2 + w * i / cols, y - 0.03, z0 + h / 2, 0.022, 0.02, h)
        for i in range(1, rows):
            self.box(frame, x, y - 0.03, z0 + h * i / rows, w, 0.02, 0.022)

    def pendant(self, x, y, z_top, z, shade="moss", r=0.17) -> None:
        """Shaded lamp on a rod, its light at `z`."""
        self.cyl("brass", x, y, (z + 0.1 + z_top) / 2, 0.012, 0.012, z_top - z - 0.1, segs=6)
        self.lathe(shade, x, y, z, [(r, 0), (r * 0.82, 0.05), (r * 0.28, 0.11), (r * 0.2, 0.15)], segs=16)
        self.ball("glow", x, y, z - 0.005, r * 0.42, detail=1)

    def table(self, mat, x, y, z, w, d, h, top: Optional[str] = None) -> None:
        self.box(top or mat, x, y, z + h - 0.03, w, d, 0.06, bevel=0.008)
        for sx in (-1, 1):
            for sy in (-1, 1):
                self.box(mat, x + sx * (w / 2 - 0.07), y + sy * (d / 2 - 0.06), z + (h - 0.06) / 2, 0.07, 0.07, h - 0.06)


# ---------------------------------------------------------------------------------------------------------------------
# Newspaper props
# ---------------------------------------------------------------------------------------------------------------------
class PressKit(PlateKit):
    def page(self, x, y, z, w, h, title: Optional[str] = None, headline: Optional[str] = None, cols=4, lines=6) -> None:
        """A front page pinned up facing the viewer, centered on `(x, y, z)`."""
        self.box("paper", x, y, z, w, 0.014, h)
        yy, top = y - 0.011, z + h / 2
        if title:
            self.lettering(title, x, yy, top - h * 0.085, size=w * 0.155, mat="coal", font="blackletter", depth=0.004)
        else:
            self.box("coal", x, yy, top - h * 0.085, w * 0.8, 0.006, h * 0.06)
        if headline:
            self.lettering(headline, x, yy, top - h * 0.21, size=w * 0.17, mat="coal", depth=0.004)
        body_top, cw = top - h * (0.30 if headline else 0.18), w * 0.9 / cols
        self.box("soot", x - w * 0.45 + cw * 1.5, yy, body_top - h * 0.12, cw * 1.8, 0.006, h * 0.20)
        for c in range(cols):
            for i in range(lines):
                lz = body_top - (body_top - z + h * 0.44) * (i + 0.5) / lines
                if c in (1, 0) and c < 2 and lz > body_top - h * 0.24 and c >= 1 - (cols < 4):
                    continue
                self.box("soot", x - w * 0.45 + cw * (c + 0.5), yy, lz, cw * 0.72, 0.004, 0.011)

    def reel(self, x, y, z, r, w=0.9, mat="paper", core="timber") -> None:
        """Newsprint reel lying with its round end to the viewer; `z` is the axle height."""
        self.cyl(mat, x, y, z, r, r, w, segs=32, axis="Y")
        for f in (0.80, 0.58, 0.38):
            self.cyl(mat, x, y, z, r * f, r * f, w + 0.03 * (1.2 - f), segs=26, axis="Y")
        self.cyl(core, x, y, z, 0.075, 0.075, w + 0.10, segs=12, axis="Y")

    def bundle(self, x, y, z, w=0.40, d=0.30, h=0.17, rot=0.0) -> None:
        """Quire of papers tied both ways with string."""
        a = math.radians(rot)
        self.box("paper", x, y, z + h / 2, w, d, h, bevel=0.012, rot=(0, 0, a))
        self.box("rope", x, y, z + h / 2, 0.022, d + 0.012, h + 0.012, rot=(0, 0, a))
        self.box("rope", x, y, z + h / 2, w + 0.012, 0.022, h + 0.012, rot=(0, 0, a))

    def plate(self, x, y, z, r=0.2, w=0.4, axis_x=False) -> None:
        """Curved stereotype plate standing on its two long edges."""
        ak.add_arch_ring(self.bm("lead"), x, y, z, r - 0.04, r - 0.04, 0.045, w, segs=12)
        for i in range(1, 6):
            a = math.pi * i / 6
            self.box("soot", x + math.cos(a) * (r + 0.006), y, z + math.sin(a) * (r + 0.006), 0.012, w * 0.84, 0.03, rot=(0, -a, 0))


_MACHINE = "#41604F"   # the green that makers painted presses and engines
_MACHINE_DK = "#33483D"
_WOOD = "#A5693F"
_STOCK = "#B99C66"     # London stock brick
_STOCK_DK = "#A88C59"


def _st_pauls(k, x, y, z0, w, h):
    """Skyline for the newsroom windows."""
    c = "#8D97A0"
    k.box(c, x, y, z0 + h * 0.14, w * 0.96, 0.012, h * 0.28)
    k.box(c, x, y, z0 + h * 0.38, w * 0.42, 0.012, h * 0.22)
    k.cyl(c, x, y, z0 + h * 0.50, w * 0.23, w * 0.23, 0.012, segs=18, axis="Y")
    k.box(c, x, y, z0 + h * 0.72, w * 0.05, 0.012, h * 0.16)


# ---------------------------------------------------------------------------------------------------------------------
# Building
# ---------------------------------------------------------------------------------------------------------------------
def _shell(k: PressKit) -> None:
    z_top, z_bot, st = 3.00, -7.20, coords.SLAB_THICKNESS
    # Streaky bacon: red courses with a stone band every half metre. The left wall starts behind the open lift shaft.
    for x, y0 in ((5.60, -2.12), (-5.60, -0.60)):
        k.box("redbrick", x, (y0 + 2.46) / 2, (z_top + z_bot) / 2, 0.40, 2.46 - y0, z_top - z_bot)
        for i in range(20):
            k.box("limestone", x, (y0 + 2.46) / 2, z_bot + 0.42 + i * 0.52, 0.43, 2.49 - y0, 0.13)
    # Back walls: distempered plaster, limewashed brick, bare stock brick
    k.box("cream", 0, 2.33, 1.50, 10.8, 0.26, 3.00)
    k.box("#E2D6B8", 0, 2.33, coords.Z1 + 1.525, 10.8, 0.26, 3.05)
    k.box(_STOCK, 0, 2.33, coords.Z2 + 1.525, 10.8, 0.26, 3.05)
    # Floors: body, surface, and a cut edge of brick jack arches between iron joists
    for i, zf in enumerate(coords.FLOOR_ZS):
        core = "#C9BC9F" if i < 2 else "crypt"
        k.box(core, 0.31, 0.03, zf - st / 2 - 0.02, 10.98, 4.34, st - 0.04)
        k.box(core, -5.49, 0.80, zf - st / 2 - 0.02, 0.62, 2.80, st - 0.04)
        if i == 2:
            for j in range(13):
                k.box("crypt" if j % 2 else "#938C7F", -4.78 + j * 0.85, -2.17, zf - 0.20, 0.83, 0.10, 0.38, bevel=0.02)
            continue
        k.box("timber", 0.31, -2.17, zf - 0.035, 10.98, 0.12, 0.07)
        for j in range(12):
            jx = -5.12 + j * 0.99
            k.box("iron", jx, -2.17, zf - 0.21, 0.05, 0.10, 0.25)
            for dz in (-0.09, -0.335):
                k.box("iron", jx, -2.17, zf + dz, 0.20, 0.12, 0.035)
            if j < 11:
                ak.add_arch_ring(k.bm("redbrick"), jx + 0.495, -2.17, zf - 0.335, 0.375, 0.11, 0.085, 0.09, segs=9)
    k.box("crypt", 0, 0.05, -7.16, 11.9, 4.6, 0.16, bevel=0.02)
    # Retaining wall between the cellars and the earth under the street
    k.box("redbrick", 5.92, 0.15, -3.62, 0.24, 4.5, 7.10)


def _facade(k: PressKit) -> None:
    fy = -2.16
    # Cornice, stopped short of the lift's head-gear on the left
    for x0, x1, y0, y1 in ((-5.14, 5.98, fy - 0.10, 2.46), (-5.90, -5.14, -0.60, 2.46)):
        k.box("terracotta", (x0 + x1) / 2, (y0 + y1) / 2, 3.05, x1 - x0, y1 - y0, 0.10, bevel=0.01)
        k.box("limestone", (x0 + x1) / 2, (y0 + y1) / 2 - 0.03, 3.13, x1 - x0 + 0.06, y1 - y0 + 0.10, 0.07, bevel=0.01)
    # Attic frieze plastered with contents bills
    k.box("redbrick", 0.42, fy + 0.12, 3.36, 11.0, 0.22, 0.42)
    bills = [("STORM", "cream", "madder"), ("BY CABLE", "weld", "coal"), ("RACING", "#C9A7A0", "coal"), ("SHIPPING", "cream", "indigo"), ("TRADE", "#AFC0B4", "coal"),
             ("STRIKE", "weld", "madder"), ("PENNY", "cream", "coal"), ("CRICKET", "#AFC0B4", "madder"), ("FOG", "cream", "coal")]
    for i, (msg, paper, ink) in enumerate(bills):
        bx = -4.42 + i * 1.21
        k.box(paper, bx, fy - 0.005, 3.365 + 0.012 * (-1) ** i, 1.06, 0.02, 0.35, rot=(0, math.radians((-1) ** i * 1.2), 0))
        k.lettering(msg, bx, fy - 0.02, 3.365, size=min(0.25, 1.62 / len(msg)), mat=ink, depth=0.004)
    # Masthead board on its iron frame
    for x in (-4.6, -2.3, 2.3, 4.9):
        k.beam("iron", (x, fy + 0.10, 3.60), (x, fy + 0.95, 4.24), 0.05)
    k.box("brass", 0.42, fy - 0.02, 3.97, 11.02, 0.09, 0.78)
    k.box("#26352F", 0.42, fy - 0.04, 3.97, 10.90, 0.09, 0.69)
    k.lettering("The Fleet Gazette", 0.42, fy - 0.10, 4.00, size=1.16, mat=GOLD, font="blackletter", weight=0.012, depth=0.02)
    for x, words in ((-3.95, ("ESTD", "1821")), (4.80, ("PRICE", "1d."))):
        for i, word in enumerate(words):
            k.lettering(word, x, fy - 0.10, 4.12 - 0.30 * i, size=0.29, mat="cream", weight=0.012)
    # Slate roof behind it, skylit for the composing room
    slope, yr, zr = math.atan2(1.40, 2.5), 0.55, 4.66
    # (the front slope is notched on the left, where the lift's head-gear stands)
    for x0, x1, side, run in ((-5.75, 5.75, 1, 2.48), (-5.10, 5.75, -1, 2.48), (-5.75, -5.10, -1, 1.15)):
        k.box("slate", (x0 + x1) / 2, yr + side * run / 2, zr - math.tan(slope) * run / 2, x1 - x0, run / math.cos(slope) + 0.06, 0.10, rot=(-side * slope, 0, 0))
    k.box("limestone", 0, yr, zr + 0.02, 11.5, 0.16, 0.10, bevel=0.01)
    for x in (-3.05, -1.95, 3.30):
        yy, zz = yr - 0.92, zr - 0.52
        k.box("cream", x, yy, zz, 0.86, 0.96, 0.10, rot=(slope, 0, 0))
        k.box("glass", x, yy - 0.03, zz + 0.05, 0.74, 0.84, 0.04, rot=(slope, 0, 0))
        for dx in (-0.13, 0.13):
            k.box("cream", x + dx, yy - 0.04, zz + 0.07, 0.03, 0.86, 0.03, rot=(slope, 0, 0))
    # Dutch gable with the clock
    gx, gy = 0.42, -1.55
    for z0, z1, w in ((3.20, 4.36, 2.5), (4.36, 4.70, 1.9), (4.70, 4.90, 1.15)):
        k.box("redbrick", gx, gy, (z0 + z1) / 2, w, 0.32, z1 - z0)
        k.box("limestone", gx, gy - 0.02, z1, w + 0.14, 0.40, 0.07, bevel=0.01)
        for sx in (-1, 1):
            k.ball("limestone", gx + sx * w / 2, gy - 0.05, z1 + 0.10, 0.075, detail=1)
    k.cyl("terracotta", gx, gy, 4.90, 0.38, 0.38, 0.30, segs=20, axis="Y")
    k.lathe("brass", gx, gy, 5.12, [(0.05, 0), (0.05, 0.14), (0.012, 0.20)], segs=8)
    k.clock(gx, gy - 0.20, 4.63, 0.34, hour=4, minute=40, rim="limestone")
    # Chimneys and the pigeon loft
    for x, h in ((-4.75, 5.12), (4.95, 5.05)):
        k.box("redbrick", x, 0.75, (h + 3.4) / 2 - 0.1, 0.80, 0.50, h - 3.6)
        k.box("limestone", x, 0.75, h - 0.24, 0.92, 0.62, 0.09, bevel=0.01)
        for dx in (-0.24, 0.0, 0.24):
            k.lathe("terracotta", x + dx, 0.75, h - 0.20, [(0.095, 0), (0.075, 0.16), (0.095, 0.20)], segs=10)
    lx = 2.05
    k.box("oak", lx, 0.45, 4.74, 0.95, 0.70, 0.50)
    k.box("umber", lx, 0.08, 4.74, 0.97, 0.03, 0.06)
    for i in range(4):
        for j in range(2):
            k.box("coal", lx - 0.33 + 0.22 * i, 0.09, 4.64 + 0.22 * j, 0.10, 0.03, 0.12)
    for side in (-1, 1):
        k.box("slate", lx, 0.45 + side * 0.20, 5.07, 1.10, 0.50, 0.05, rot=(-side * 0.5, 0, 0))
    for bx, by, bz in ((lx - 0.30, 0.0, 4.52), (lx + 0.20, 0.0, 4.52), (lx + 0.72, 0.55, 4.77), (lx + 0.95, 0.55, 4.77), (-3.3, 0.55, 4.77)):
        k.ball("smoke", bx, by, bz, 0.055, sx=1.5, detail=1)
        k.ball("slateblue", bx + 0.07, by, bz + 0.05, 0.03, detail=1)


# ---------------------------------------------------------------------------------------------------------------------
# Floor 0: newsroom and composing room
# ---------------------------------------------------------------------------------------------------------------------
def _linotype(k: PressKit, x, y, z) -> None:
    """Operator's side to the viewer: keyboard, tapering magazine of brass matrices, distributor on top, metal pot."""
    k.box("iron", x, y + 0.20, z + 0.05, 1.50, 0.80, 0.10)
    k.box(_MACHINE, x + 0.28, y + 0.40, z + 0.55, 0.74, 0.34, 0.90, bevel=0.015)
    k.box(_MACHINE, x - 0.44, y + 0.40, z + 0.50, 0.40, 0.34, 0.80, bevel=0.015)
    k.box(_MACHINE_DK, x, y + 0.36, z + 1.00, 1.42, 0.34, 0.10, bevel=0.015)
    # Keyboard and copy holder
    k.box("iron", x + 0.36, y - 0.02, z + 0.66, 0.72, 0.30, 0.05, rot=(0.4, 0, 0))
    for i in range(6):
        k.box("cream" if i % 2 else "slateblue", x + 0.085 + 0.11 * i, y - 0.04, z + 0.70, 0.085, 0.22, 0.02, rot=(0.4, 0, 0))
    k.box("paper", x + 0.72, y + 0.10, z + 0.94, 0.20, 0.02, 0.28, rot=(-0.2, 0, 0.1))
    # Magazine: a flat case, wide at the top, leaning away from the operator
    lean, up = (0.0, 0.54), (1.10, 1.88)
    for mat, w0, w1, off in (("iron", 0.33, 0.52, 0.0), ("brass", 0.28, 0.46, -0.05)):
        k.prism(mat, [(x + 0.20 - w0, y + lean[0] + off, z + up[0]), (x + 0.20 + w0, y + lean[0] + off, z + up[0]), (x + 0.20 + w1, y + lean[1] + off, z + up[1]), (x + 0.20 - w1, y + lean[1] + off, z + up[1])], (0, 0.05, 0.0))
    for i in range(5):
        t = (i - 2) / 2
        k.beam("umber", (x + 0.20 + 0.20 * t, y - 0.07, z + 1.14), (x + 0.20 + 0.34 * t, y + 0.44, z + 1.84), 0.016, 0.016)
    # Distributor bar with matrices hanging on it, its pulley, and the long arm that lifts them back
    k.cyl("iron", x + 0.15, y + 0.52, z + 1.95, 0.045, 0.045, 1.30, segs=10, axis="X")
    for i in range(7):
        k.box("brass", x - 0.36 + 0.09 * i, y + 0.47, z + 1.90, 0.05, 0.03, 0.10)
    k.wheel(_MACHINE, x + 0.88, y + 0.42, z + 1.70, 0.19, t=0.05, spokes=5)
    k.tube("iron", [(x - 0.50, y + 0.20, z + 1.00), (x - 0.70, y + 0.26, z + 1.34), (x - 0.68, y + 0.34, z + 1.68), (x - 0.44, y + 0.44, z + 1.94)], 0.042, segs=6)
    # Mould disc and metal pot
    k.cyl("brass", x - 0.42, y + 0.18, z + 0.74, 0.21, 0.21, 0.06, segs=22, axis="Y")
    k.cyl("iron", x - 0.42, y + 0.14, z + 0.74, 0.10, 0.10, 0.06, segs=14, axis="Y")
    k.lathe("iron", x - 0.72, y - 0.02, z + 0.40, [(0.08, 0), (0.17, 0.12), (0.18, 0.24)], segs=14)
    k.cyl("ember", x - 0.72, y - 0.02, z + 0.645, 0.15, 0.15, 0.02, segs=14)


def _type_frame(k: PressKit, x, y, z, w=0.82) -> None:
    """Compositor's frame: upper and lower case on a sloping rack of spare cases."""
    for sx in (-1, 1):
        k.box("walnut", x + sx * (w / 2 - 0.03), y + 0.10, z + 0.42, 0.06, 0.52, 0.84)
    for i in range(4):
        k.box("tan", x, y - 0.13, z + 0.14 + 0.17 * i, w - 0.12, 0.05, 0.14)
        k.box("brass", x, y - 0.165, z + 0.14 + 0.17 * i, 0.12, 0.02, 0.03)
    for yy, zz, tilt, rows in ((y - 0.02, z + 0.95, 0.60, 2), (y + 0.27, z + 1.36, 1.10, 3)):
        c, s, d = math.cos(tilt), math.sin(tilt), 0.50
        k.box("tan", x, yy, zz, w, d, 0.05, rot=(tilt, 0, 0))
        for i in range(5):
            for j in range(rows):
                v = (j + 0.5) / rows - 0.5
                k.box("charcoal" if (i + j) % 2 else "slateblue", x - w / 2 + w * (i + 0.5) / 5, yy + v * d * 0.92 * c - 0.028 * s, zz + v * d * 0.92 * s + 0.028 * c, w / 5 * 0.70, d / rows * 0.70, 0.012, rot=(tilt, 0, 0))


def _newsroom(k: PressKit) -> None:
    z = coords.Z0
    # Boards underfoot, green dado, picture rail
    for i in range(6):
        k.box("#C59C68" if i % 2 else "#B88E5A", 0.1, -1.76 + i * 0.72, z + 0.006, 10.5, 0.72, 0.012)
    k.box("#7F9777", 0, 2.18, z + 0.40, 10.8, 0.05, 0.80)
    k.box("mahogany", 0, 2.16, z + 0.82, 10.8, 0.08, 0.06)
    for x in (-5.15, -2.45, 0.12, 2.42, 5.15):
        k.box("mahogany", x, 2.165, z + 0.41, 0.05, 0.05, 0.80)
    for x in (-4.0, -2.0, 0.0, 2.0, 4.0):
        k.box("timber", x, 0.0, z + 2.92, 0.20, 4.3, 0.16)

    # Room 0: the editor at his roll-top desk, with the speaking tube to the press hall
    k.box("crimson", -3.62, 1.10, z + 0.018, 2.05, 1.55, 0.02)
    k.box("weld", -3.62, 1.10, z + 0.024, 1.85, 1.35, 0.02)
    k.box("crimson", -3.62, 1.10, z + 0.030, 1.72, 1.22, 0.02)
    dx, dy = -3.45, 1.72
    for sx in (-1, 1):
        k.box(_WOOD, dx + sx * 0.44, dy, z + 0.32, 0.36, 0.62, 0.62, bevel=0.01)
        for i in range(3):
            k.box("tan", dx + sx * 0.44, dy - 0.32, z + 0.15 + 0.18 * i, 0.29, 0.02, 0.14)
            k.ball("brass", dx + sx * 0.44, dy - 0.34, z + 0.15 + 0.18 * i, 0.02, detail=1)
    k.box(_WOOD, dx, dy, z + 0.66, 1.30, 0.70, 0.06, bevel=0.01)
    k.box(_WOOD, dx, dy + 0.18, z + 0.92, 1.20, 0.26, 0.46)
    for i in range(5):
        for j in range(2):
            k.box("charcoal", dx - 0.46 + 0.23 * i, dy + 0.045, z + 0.82 + 0.19 * j, 0.19, 0.02, 0.15)
            if (i + j) % 3:
                k.box("paper", dx - 0.46 + 0.23 * i, dy + 0.03, z + 0.79 + 0.19 * j, 0.14, 0.02, 0.08)
    for sx in (-1, 1):  # curved cheeks of the tambour
        k.cyl(_WOOD, dx + sx * 0.62, dy + 0.10, z + 0.92, 0.27, 0.27, 0.05, segs=18, axis="X")
    for i in range(4):
        a = math.radians(62 + 20 * i)
        k.box("tan", dx, dy + 0.10 - math.cos(a) * 0.27, z + 0.94 + math.sin(a) * 0.27, 1.20, 0.10, 0.035, rot=(math.pi / 2 - a, 0, 0))
    k.box("paper", dx - 0.12, dy - 0.20, z + 0.70, 0.34, 0.24, 0.02, rot=(0, 0, 0.2))
    k.box("paper", dx + 0.34, dy - 0.18, z + 0.73, 0.22, 0.26, 0.08)
    k.pendant(-3.62, 0.95, z + 2.9, z + 2.20, shade="moss")
    k.cyl("timber", -4.18, 1.22, z + 0.20, 0.20, 0.05, 0.40, segs=10)
    k.box("mahogany", -4.18, 1.22, z + 0.42, 0.42, 0.40, 0.06, bevel=0.01)
    k.box("mahogany", -4.36, 1.30, z + 0.72, 0.06, 0.38, 0.52, bevel=0.01, rot=(0, 0, -0.35))
    k.man(-4.16, 1.20, z, face=320, pose="sit", coat="plum", hat="bun", holds="paper")
    k.tube("brass", [(-4.92, 2.10, z + 2.05), (-4.92, 2.10, z + 1.42), (-4.92, 1.90, z + 1.34)], 0.032)
    k.cyl("brass", -4.92, 1.84, z + 1.34, 0.10, 0.04, 0.14, segs=14, axis="Y")
    k.board("EDITOR", -3.42, 2.14, z + 1.60, 0.84, 0.22, board="cream", ink="coal")
    k.box("brass", -4.36, 2.17, z + 1.45, 0.50, 0.04, 0.62)
    k.box("#6B5E4C", -4.36, 2.15, z + 1.45, 0.42, 0.04, 0.54)
    k.ball("skin", -4.36, 2.13, z + 1.53, 0.09, sy=0.3, detail=1)
    k.ball("coal", -4.36, 2.13, z + 1.30, 0.15, sy=0.2, detail=1)

    # Room 1: the linotype
    lx = -1.24
    _linotype(k, lx, 1.40, z)
    k.cyl("timber", lx + 0.22, 0.90, z + 0.21, 0.16, 0.14, 0.42, segs=10)
    k.man(lx + 0.22, 0.88, z, face=84, pose="sit", coat="slateblue", hat="visor", apron="linen")

    # Between the machines: this morning's front page and the newsroom clock
    k.page(-2.42, 2.17, z + 1.42, 0.78, 1.06, title="Fleet Gazette", headline="STORM", cols=3, lines=8)
    k.clock(0.13, 2.13, z + 1.66, 0.27, hour=4, minute=40)
    k.board("5 A.M.", 0.08, 2.14, z + 1.22, 0.56, 0.22, board="cream", ink="madder")

    # Room 2: compositors at case
    for x in (0.86, 1.74):
        _type_frame(k, x, 1.62, z)
    k.man(1.28, 1.02, z, face=68, pose="work", coat="madder", legs="charcoal", hat="bun", apron="linen")
    k.box("brass", 1.44, 1.42, z + 0.92, 0.26, 0.09, 0.05, rot=(0.3, 0, -0.3))

    # Room 3: the galley press, with proofs pegged up behind it
    k.table("timber", 3.55, 1.30, z, 1.55, 0.52, 0.70)
    k.box("iron", 3.55, 1.30, z + 0.74, 1.62, 0.42, 0.08, bevel=0.01)
    k.box("lead", 3.30, 1.30, z + 0.80, 0.95, 0.24, 0.05)
    k.box("paper", 3.22, 1.29, z + 0.835, 0.80, 0.26, 0.015)
    k.cyl("iron", 3.88, 1.30, z + 0.94, 0.15, 0.15, 0.40, segs=18, axis="Y")
    k.cyl("brass", 3.88, 1.08, z + 0.94, 0.06, 0.06, 0.08, segs=12, axis="Y")
    k.beam("timber", (3.88, 1.02, z + 0.94), (4.28, 1.02, z + 1.02), 0.05)
    k.man(4.58, 1.05, z, face=176, pose="push", coat="teal", hat="paper", apron="linen")
    k.tube("rope", [(2.86, 1.98, z + 1.93), (3.7, 1.98, z + 1.90), (4.75, 1.98, z + 1.94)], 0.012, segs=5, joints=False)
    for i in range(6):
        px, ph = 3.02 + 0.30 * i, 0.72 + 0.08 * ((i * 5) % 3)
        k.box("paper", px, 1.96, z + 1.90 - ph / 2, 0.21, 0.012, ph)
        k.box("oak", px, 1.94, z + 1.91, 0.03, 0.03, 0.07)
        for j in range(5):
            k.box("soot", px, 1.95, z + 1.80 - ph * 0.17 * j, 0.15, 0.006, 0.011)
        if i in (1, 4):
            k.tube("madder", [(px - 0.09, 1.945, z + 1.62), (px + 0.09, 1.945, z + 1.55), (px - 0.06, 1.945, z + 1.50)], 0.009, segs=4, joints=False)
    k.sash(2.45, 2.18, z + 0.94, 0.52, 0.86, frame="mahogany", cols=2, rows=3, arched=True, view=_st_pauls)
    k.sash(5.06, 2.18, z + 0.94, 0.42, 0.86, frame="mahogany", cols=2, rows=3, arched=True)

    # Room 4: the imposing stone, front page locked in its iron chase and propped so that it can be read, in reverse
    sx, sy = 3.60, -0.95
    k.table("timber", sx, sy, z, 1.55, 0.80, 0.56)
    k.box("limestone", sx, sy, z + 0.59, 1.62, 0.86, 0.09, bevel=0.012)
    tilt = 0.62
    c, s = math.cos(tilt), math.sin(tilt)
    at = lambda u, v, w=0.0: (sx + u, sy - 0.12 + v * c - w * s, z + 0.67 + v * s + w * c)
    k.box("iron", *at(0, 0.28), 1.12, 0.60, 0.05, rot=(tilt, 0, 0))
    k.box("#B4B8B8", *at(0, 0.28, 0.02), 1.00, 0.50, 0.04, rot=(tilt, 0, 0))
    k.lettering("The Fleet Gazette", *at(0, 0.465, 0.05), size=0.185, mat="coal", font="blackletter", tilt=90 - math.degrees(tilt), mirror=True, depth=0.004)
    for i in range(5):
        for j in range(5):
            if i in (1, 2) and j > 2:
                continue
            k.box("coal", *at(-0.40 + 0.20 * i, 0.07 + 0.068 * j, 0.045), 0.15, 0.012, 0.012, rot=(tilt, 0, 0))
    k.box("oak", *at(-0.10, 0.310, 0.045), 0.34, 0.13, 0.02, rot=(tilt, 0, 0))
    k.man(2.58, -0.90, z, face=0, pose="work", coat="cream", hat="paper", apron="umber", holds="hammer")
    k.man(4.62, -0.98, z, face=180, pose="work", coat="indigo", hat="paper", apron="linen")

    # Room 5: the wood engraver, his lamp and the water globe that gathers its light
    ex, ey = 1.20, -1.10
    k.table("oak", ex, ey, z, 1.20, 0.58, 0.56)
    k.ball("umber", ex + 0.02, ey + 0.02, z + 0.60, 0.17, sz=0.42)
    k.box("oak", ex + 0.02, ey, z + 0.69, 0.26, 0.17, 0.05, rot=(0.35, 0, 0))
    k.box("paper", ex + 0.02, ey - 0.012, z + 0.715, 0.22, 0.13, 0.015, rot=(0.35, 0, 0))
    k.lathe("brass", ex - 0.42, ey, z + 0.56, [(0.09, 0), (0.03, 0.04), (0.025, 0.16)], segs=10)
    k.ball("#A9C6CE", ex - 0.42, ey, z + 0.83, 0.13)
    k.lathe("brass", ex + 0.44, ey + 0.02, z + 0.56, [(0.08, 0), (0.07, 0.07), (0.03, 0.10)], segs=10)
    k.lathe("glow", ex + 0.44, ey + 0.02, z + 0.66, [(0.035, 0), (0.05, 0.07), (0.025, 0.20)], segs=10)
    for i in range(5):
        k.beam("walnut", (ex + 0.20 + 0.05 * i, ey - 0.22, z + 0.575), (ex + 0.24 + 0.05 * i, ey - 0.08, z + 0.575), 0.022)
    k.cyl("timber", ex, ey + 0.46, z + 0.21, 0.16, 0.14, 0.42, segs=10)
    k.man(ex, ey + 0.46, z, face=270, pose="sit", coat="moss", hat="visor", apron="linen")
    # a finished block leaning against the bench: a ship in a gale
    k.box("oak", ex + 0.30, ey - 0.33, z + 0.24, 0.50, 0.05, 0.36, rot=(-0.14, 0, 0))
    k.box("paper", ex + 0.30, ey - 0.365, z + 0.24, 0.43, 0.02, 0.30, rot=(-0.14, 0, 0))
    def pic(mat, *uv):  # flat shapes on the face of the leaning block, u across and v up from its centre
        k.prism(mat, [(ex + 0.30 + u, ey - 0.383 + 0.14 * v, z + 0.24 + v) for u, v in uv], (0, 0.012, 0))
    pic("slateblue", (-0.21, -0.145), (0.21, -0.145), (0.21, -0.075), (-0.21, -0.075))
    pic("coal", (-0.10, -0.075), (0.10, -0.075), (0.15, -0.015), (-0.14, -0.015))
    pic("umber", (-0.115, 0.005), (-0.012, 0.005), (-0.012, 0.13))
    pic("umber", (0.012, 0.005), (0.115, 0.005), (0.012, 0.13))

    # Room 6: reporters, two typewriters and a mountain of copy
    rx, ry = -1.20, -0.95
    k.table("mahogany", rx, ry, z, 1.55, 0.74, 0.56, top="#4F6B57")
    for tx, face in ((rx - 0.42, 1), (rx + 0.44, -1)):
        k.box("coal", tx, ry - 0.02, z + 0.62, 0.30, 0.30, 0.10, bevel=0.015)
        k.cyl("iron", tx + face * 0.06, ry - 0.02, z + 0.72, 0.045, 0.045, 0.38, segs=10, axis="Y")
        k.box("paper", tx + face * 0.09, ry - 0.02, z + 0.83, 0.012, 0.24, 0.22, rot=(0, face * 0.25, 0))
        k.box("cream", tx - face * 0.10, ry - 0.02, z + 0.68, 0.10, 0.24, 0.025, rot=(0, -face * 0.3, 0))
    for i, (px, py) in enumerate(((rx + 0.02, ry - 0.24), (rx - 0.02, ry + 0.02), (rx + 0.03, ry + 0.25))):
        k.box("paper", px, py, z + 0.59 + 0.02 * i, 0.20, 0.15, 0.05 + 0.03 * i, rot=(0, 0, 0.3 * i))
    for tx, face, coat, kw in ((rx - 1.02, 0, "slateblue", {"hat": "bowler"}), (rx + 1.04, 180, "madder", {"hat": "bun", "skirt": True})):
        k.box("oak", tx, ry, z + 0.40, 0.36, 0.38, 0.05)
        k.box("oak", tx - math.cos(math.radians(face)) * 0.17, ry, z + 0.62, 0.04, 0.36, 0.42)
        for ox in (-0.14, 0.14):
            for oy in (-0.15, 0.15):
                k.box("oak", tx + ox, ry + oy, z + 0.19, 0.04, 0.04, 0.38)
        k.man(tx, ry, z, face=face, pose="sit", coat=coat, **kw)
    k.cyl("rope", rx + 0.10, ry - 0.62, z + 0.14, 0.12, 0.16, 0.28, segs=12)
    for px, py, r in ((0.10, -0.62, 0.30), (0.02, -0.60, 0.34), (0.42, -0.72, 0.05), (-0.22, -0.78, 0.05), (0.62, -0.60, 0.05)):
        k.ball("paper", rx + px, ry + py, z + r, 0.075 if r > 0.1 else 0.055, detail=1, smooth=False)

    # Room 7: the file stand, back numbers on sticks, and a correspondent just in from the lift
    fx, fy = -3.45, -0.95
    for sx_ in (-1, 1):
        k.box("walnut", fx + sx_ * 0.66, fy, z + 0.42, 0.06, 0.44, 0.84)
    k.box("walnut", fx, fy, z + 0.20, 1.30, 0.34, 0.05)
    k.box("walnut", fx, fy - 0.02, z + 0.84, 1.42, 0.52, 0.05, rot=(0.55, 0, 0))
    for i, m in enumerate(("paper", "#E6D9BC", "paper")):
        px = fx - 0.45 + 0.45 * i
        k.box(m, px, fy - 0.05, z + 0.875, 0.40, 0.44, 0.02, rot=(0.55, 0, 0))
        k.box("coal", px, fy + 0.085, z + 0.975, 0.32, 0.05, 0.012, rot=(0.55, 0, 0))
        for j in range(3):
            k.box("soot", px, fy - 0.01 - 0.09 * j, z + 0.915 - 0.055 * j, 0.32, 0.018, 0.012, rot=(0.55, 0, 0))
    for i, m in enumerate(("madder", "indigo", "umber", "moss", "madder", "umber")):
        k.box(m, fx - 0.50 + 0.20 * i, fy - 0.02, z + 0.36, 0.13, 0.30, 0.27 + 0.02 * (i % 3), bevel=0.01)
    k.man(-4.55, -1.05, z, face=8, pose="stride", coat="tan", hat="topper", holds="paper")

    for x in (-1.2, 1.25, 3.5):
        k.pendant(x, 0.15, z + 2.9, z + 2.16, shade="moss", r=0.20)
    # Copy line overhead: slips clipped to an endless wire
    k.tube("iron", [(-5.0, 0.40, z + 2.36), (5.2, 0.40, z + 2.36)], 0.012, segs=5)
    for x in (-2.6, -0.2, 2.35, 4.6):
        k.box("brass", x, 0.40, z + 2.33, 0.10, 0.03, 0.05)
        k.box("paper", x, 0.40, z + 2.22, 0.16, 0.012, 0.18)


# ---------------------------------------------------------------------------------------------------------------------
# Floor 1: press hall
# ---------------------------------------------------------------------------------------------------------------------
def _rotary(k: PressKit, z) -> None:
    """The Lightning: reel stand, two printing towers and a folder, seen from the side like a patent drawing."""
    y0, y1 = 0.92, 1.86           # width of the web
    yf = 0.74                     # front frame
    ym, yw = (y0 + y1) / 2, y1 - y0
    # Bed and frames
    k.box("iron", -0.30, ym - 0.05, z + 0.03, 4.6, 1.36, 0.06)
    for y in (yf, 1.98):
        for x in (-2.44, -0.80, 0.80, 1.84):
            k.box(_MACHINE, x, y, z + 1.00, 0.16, 0.12, 1.90, bevel=0.015)
            k.box(_MACHINE_DK, x, y, z + 0.10, 0.26, 0.18, 0.16, bevel=0.015)
        k.box(_MACHINE, -0.30, y, z + 1.98, 4.44, 0.14, 0.13, bevel=0.015)
        for x0, x1 in ((-2.44, -0.80), (-0.80, 0.80)):
            k.box(_MACHINE, (x0 + x1) / 2, y, z + 1.09, x1 - x0, 0.09, 0.07)
    k.box("brass", 0.0, yf - 0.08, z + 1.98, 1.10, 0.03, 0.11)
    k.board("LIGHTNING", -1.62, yf - 0.09, z + 1.97, 1.46, 0.20, board="cream", ink="madder")
    # Printing couples: plate cylinder (curved lead plates) against impression cylinder (geared, blanketed)
    for tower in (-1.62, 0.0):
        for zz, plate_side in ((0.72, 1), (1.47, -1)):
            px, ix = tower + plate_side * 0.345, tower - plate_side * 0.345
            k.cyl("lead", px, ym, z + zz, 0.325, 0.325, yw, segs=24, axis="Y")
            k.cyl("copper", px, y0 - 0.03, z + zz, 0.27, 0.27, 0.05, segs=20, axis="Y")
            for i in range(4):
                a = math.radians(45 + 90 * i)
                k.beam("coal", (px + math.cos(a) * 0.10, y0 - 0.06, z + zz + math.sin(a) * 0.10), (px + math.cos(a) * 0.32, y0 - 0.06, z + zz + math.sin(a) * 0.32), 0.022, 0.02)
            k.cyl("cream", ix, ym, z + zz, 0.32, 0.32, yw, segs=24, axis="Y")
            k.gear("brass", ix, y0 - 0.05, z + zz, 0.29, t=0.05, teeth=18, spokes=6)
            # inking train beside the plate cylinder
            for ox, oz, r in ((0.40, 0.17, 0.075), (0.42, -0.02, 0.095), (0.38, -0.21, 0.065)):
                if abs(px + plate_side * ox) < 3 and tower + plate_side * 0.8 != px:
                    k.cyl("coal", px + plate_side * ox * 0.98, ym, z + zz + oz, r, r, yw + 0.06, segs=12, axis="Y")
        k.cyl("iron", tower - 0.345, yf - 0.05, z + 0.72, 0.05, 0.05, 0.20, segs=10, axis="Y")
    # Reels on their stand
    for x, zz, r in ((-3.98, 0.66, 0.52), (-3.32, 1.52, 0.44)):
        k.reel(x, ym - 0.03, z + zz, r, w=yw + 0.04)
    for y in (yf + 0.04, 1.96):
        k.beam(_MACHINE, (-4.62, y, z + 0.06), (-3.98, y, z + 0.66), 0.09)
        k.beam(_MACHINE, (-3.40, y, z + 0.06), (-3.98, y, z + 0.66), 0.09)
        k.beam(_MACHINE, (-3.02, y, z + 0.06), (-3.32, y, z + 1.52), 0.09)
        k.beam(_MACHINE, (-2.44, y, z + 1.15), (-3.32, y, z + 1.52), 0.07)
        for x, zz in ((-3.98, 0.66), (-3.32, 1.52)):
            k.cyl("brass", x, y, z + zz, 0.10, 0.10, 0.10, segs=12, axis="Y")
    # The two webs
    rollers = [(-2.62, 0.44, 0.07), (-1.69, 0.31, 0.07), (-1.54, 1.97, 0.075), (-0.08, 0.16, 0.07), (0.07, 1.86, 0.07), (1.02, 1.97, 0.075), (0.92, 1.80, 0.07)]
    for x, zz, r in rollers:
        k.cyl("brass", x, ym, z + zz, r, r, yw + 0.12, segs=12, axis="Y")
    g1, g2, t1, g3, t3, f1, f2 = rollers
    webs = (
        [(-3.32, 1.52, 0.445, -1), (*g1, 1), (*g2, 1), (*t1, -1), (*f1, -1), (1.02, 1.2, 0.075, -1)],
        [(-3.98, 0.66, 0.525, 1), (*g3, 1), (*t3, -1), (*f2, -1), (0.92, 1.2, 0.07, -1)],
    )
    for w in webs:
        k.ribbon("paper", [(x, z + zz) for x, zz in web_path(w)], y0 - 0.09, y1 - 0.04, t=0.06)
    # Folder: the web comes over a turning bar, down the former and out as folded copies
    fx = 1.33
    k.cyl("iron", fx, 1.02, z + 1.90, 0.06, 0.06, 0.92, segs=12, axis="X")
    k.box("paper", fx, 1.30, z + 1.955, 0.80, 0.56, 0.02)
    k.prism("paper", [(fx - 0.40, 0.95, z + 1.90), (fx + 0.40, 0.95, z + 1.90), (fx + 0.40, 0.90, z + 1.68), (fx + 0.05, 0.86, z + 1.12), (fx - 0.05, 0.86, z + 1.12), (fx - 0.40, 0.90, z + 1.68)], (0, 0.03, 0))
    k.lettering("Fleet Gazette", fx, 0.915, z + 1.80, size=0.135, mat="coal", font="blackletter", depth=0.003)
    for j, w in enumerate((0.72, 0.60, 0.46, 0.30, 0.16)):
        k.box("soot", fx, 0.885 - 0.01 * j, z + 1.66 - 0.095 * j, w, 0.008, 0.013)
    for sx in (-1, 1):
        k.beam("brass", (fx + sx * 0.44, 0.93, z + 1.72), (fx + sx * 0.07, 0.84, z + 1.08), 0.045)
        k.cyl("iron", fx + sx * 0.10, 0.90, z + 0.98, 0.09, 0.09, 0.20, segs=14)
    k.box("paper", fx, 0.88, z + 0.98, 0.06, 0.03, 0.40)
    k.cyl("copper", fx, 1.02, z + 0.66, 0.22, 0.22, 0.86, segs=20, axis="X")
    for i in range(5):
        k.cyl("iron", fx - 0.34 + 0.17 * i, 1.02, z + 0.66, 0.235, 0.235, 0.03, segs=20, axis="X")


def _press_hall(k: PressKit) -> None:
    z = coords.Z1
    # Oil-dark wood blocks, an oxblood dado and iron columns
    k.box("#8A7A66", 0.1, 0.05, z + 0.006, 10.6, 4.2, 0.012)
    for i in range(12):
        k.box("#7A6A57", -4.95 + i * 0.93, 0.05, z + 0.012, 0.03, 4.2, 0.008)
    k.box("weld", 0.2, 0.18, z + 0.016, 9.0, 0.05, 0.012)
    k.box("#7C3B33", 0, 2.18, z + 0.55, 10.8, 0.05, 1.10)
    k.box("coal", 0, 2.17, z + 1.11, 10.8, 0.06, 0.05)
    for i in range(46):
        k.box("#CFC19F", k.rng.uniform(-5.2, 5.2), 2.195, z + 1.22 + 0.10 * k.rng.randrange(8), 0.22, 0.02, 0.07)
    for x in (-5.0, 2.36, 5.0):
        k.lathe("#4E7371", x, 2.02, z, [(0.17, 0), (0.17, 0.12), (0.10, 0.20), (0.085, 1.75), (0.13, 1.82), (0.20, 2.02), (0.22, 3.0)], segs=14)
        k.cyl("brass", x, 2.02, z + 1.78, 0.115, 0.115, 0.05, segs=14)

    k.box("limestone", -0.90, 1.32, z + 0.10, 7.40, 1.46, 0.20, bevel=0.015)
    _rotary(k, z + 0.20)
    # Rooms 0 to 2 tend it: reel hand, pressmen, folder minder
    k.man(-4.72, 0.70, z, face=30, pose="work", coat="indigo", hat="paper", apron="linen")
    k.box("timber", -0.80, 0.38, z + 0.10, 0.50, 0.36, 0.20, bevel=0.01)
    k.man(-0.84, 0.40, z + 0.20, face=95, pose="reach", coat="#7E8FA0", hat="paper", apron="umber")
    k.man(-2.52, 0.42, z, face=60, pose="work", coat="cream", hat="paper", apron="umber", holds="hammer")
    k.man(2.12, 0.62, z, face=165, pose="work", coat="teal", hat="paper", apron="linen", holds="paper")

    # Room 3: copies ride up the belt, are tied, and go down the chute to despatch
    ribbon = [(1.62, z + 0.62), (1.95, z + 0.66), (2.62, z + 1.32), (2.95, z + 1.36)]
    k.ribbon("umber", ribbon, 0.86, 1.36, t=0.05)
    for i in range(6):
        t = i / 5
        k.box("paper", 1.98 + 0.60 * t, 1.11, z + 0.74 + 0.58 * t, 0.20, 0.36, 0.025, rot=(0, -0.62, 0))
    for x, h in ((1.98, 0.60), (2.62, 1.26), (2.95, 1.30)):
        for y in (0.88, 1.34):
            k.box("timber", x, y, z + h / 2, 0.07, 0.06, h)
    a, b = (2.95, 1.36), (4.42, 0.62)
    k.beam("oak", (a[0], 1.11, z + a[1]), (b[0], 1.11, z + b[1]), 0.56, 0.05)
    for y in (0.83, 1.39):
        k.beam("timber", (a[0], y, z + a[1] + 0.07), (b[0], y, z + b[1] + 0.07), 0.04, 0.17)
    for y in (0.88, 1.34):
        k.box("timber", 4.10, y, z + 0.38, 0.07, 0.06, 0.76)
    for t in (0.20, 0.52, 0.84):
        bx, bz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        ang = math.atan2(a[1] - b[1], b[0] - a[0])
        k.box("paper", bx + 0.05, 1.11, z + bz + 0.14, 0.34, 0.40, 0.18, bevel=0.012, rot=(0, ang, 0))
        k.box("rope", bx + 0.05, 1.11, z + bz + 0.14, 0.022, 0.412, 0.192, rot=(0, ang, 0))
        k.box("rope", bx + 0.05, 1.11, z + bz + 0.14, 0.352, 0.022, 0.192, rot=(0, ang, 0))
    k.man(3.42, 1.76, z + 0.30, face=262, pose="work", coat="madder", hat="cap")
    k.box("timber", 3.42, 1.76, z + 0.15, 0.7, 0.45, 0.30)
    k.man(4.82, 0.92, z, face=165, pose="work", coat="umber", hat="cap", apron="linen")
    k.board("DESPATCH", 4.10, 2.14, z + 1.72, 1.24, 0.28, board="cream", ink="coal")
    k.board("MAIL 5 A.M.", 4.10, 2.14, z + 1.37, 1.24, 0.21, board="weld", ink="coal")
    k.clock(2.98, 2.10, z + 1.72, 0.22, hour=4, minute=40)

    # Room 4: the porters' trolley, bundles labelled for the mail trains
    tx, ty = 3.55, -0.95
    k.box("timber", tx, ty, z + 0.27, 1.45, 0.64, 0.07, bevel=0.01)
    for ox in (-0.48, 0.48):
        for oy in (-0.27, 0.27):
            k.wheel("iron", tx + ox, ty + oy, z + 0.13, 0.13, t=0.04, spokes=6)
    for sx in (-1, 1):
        k.box("iron", tx + sx * 0.70, ty, z + 0.52, 0.04, 0.60, 0.05)
        for oy in (-0.28, 0.28):
            k.box("iron", tx + sx * 0.70, ty + oy, z + 0.40, 0.04, 0.04, 0.26)
    for i in range(3):
        for j in range(2):
            k.bundle(tx - 0.45 + 0.45 * i, ty - 0.15 + 0.32 * j, z + 0.31, rot=(-4, 3, 0)[i])
            if i < 2 or j:
                k.bundle(tx - 0.43 + 0.43 * i, ty - 0.13 + 0.30 * j, z + 0.485, rot=(3, -5, 4)[i])
    k.bundle(tx - 0.18, ty + 0.10, z + 0.66, rot=12)
    for i, town in enumerate(("BATH", "YORK", "HULL")):
        k.box("weld", tx - 0.45 + 0.45 * i, ty - 0.315, z + 0.40, 0.30, 0.012, 0.12)
        k.lettering(town, tx - 0.45 + 0.45 * i, ty - 0.325, z + 0.40, size=0.10, mat="coal", depth=0.003)
    k.man(tx + 1.12, ty, z, face=180, pose="push", coat="moss", hat="cap")

    # Room 5: flatbed for the contents bills. The bed slides under a stop cylinder, a rack of tapes lays the sheets down
    fx, fy = 1.20, -0.95
    k.box(_MACHINE_DK, fx, fy, z + 0.22, 1.55, 0.50, 0.10, bevel=0.01)
    for ox in (-0.68, 0.0, 0.68):
        k.box(_MACHINE_DK, fx + ox, fy, z + 0.10, 0.12, 0.56, 0.20, bevel=0.01)
    k.box("iron", fx - 0.12, fy, z + 0.34, 1.20, 0.46, 0.09)
    k.box("lead", fx - 0.45, fy, z + 0.40, 0.48, 0.40, 0.04)
    k.cyl("cream", fx + 0.05, fy, z + 0.62, 0.23, 0.23, 0.46, segs=24, axis="Y")
    k.gear("brass", fx + 0.05, fy - 0.27, z + 0.62, 0.22, t=0.05, teeth=18, spokes=6)
    k.beam("oak", (fx - 0.02, fy, z + 0.90), (fx - 0.62, fy, z + 1.00), 0.48, 0.03)
    k.box("paper", fx - 0.36, fy, z + 0.985, 0.42, 0.40, 0.05, rot=(0, 0.16, 0))
    k.beam("iron", (fx - 0.62, fy + 0.2, z + 0.26), (fx - 0.58, fy + 0.2, z + 0.98), 0.04)
    k.ribbon("rope", [(fx + 0.26, z + 0.62), (fx + 0.52, z + 0.72), (fx + 0.74, z + 0.62)], fy - 0.20, fy + 0.20, t=0.02)
    k.box("weld", fx + 0.66, fy, z + 0.44, 0.34, 0.42, 0.30)
    k.box("oak", fx + 0.66, fy, z + 0.28, 0.42, 0.48, 0.04)
    k.wheel("crimson", fx + 0.40, fy - 0.32, z + 0.36, 0.25, t=0.04, spokes=6)
    # the bill itself, propped against the frame
    k.box("weld", fx - 0.42, fy - 0.37, z + 0.30, 0.52, 0.02, 0.56, rot=(-0.12, 0, 0))
    for i, (msg, s) in enumerate((("GREAT", 0.15), ("STORM", 0.15), ("40 SHIPS", 0.095))):
        k.lettering(msg, fx - 0.42, fy - 0.412 + 0.02 * i, z + 0.47 - 0.155 * i, size=s, mat="madder" if i < 2 else "coal", tilt=-7, depth=0.003)
    k.man(fx - 0.98, fy + 0.05, z, face=0, pose="work", coat="plum", hat="bun", skirt=True, apron="linen")

    # Room 6: folding and counting the supplements by hand
    cx, cy = -1.25, -1.05
    k.table("oak", cx, cy, z, 1.70, 0.58, 0.54)
    for i in range(5):
        k.box("paper", cx - 0.68 + 0.34 * i, cy + (0.10 if i % 2 else -0.08), z + 0.54 + 0.05 + 0.02 * ((i * 3) % 4), 0.25, 0.28, 0.10 + 0.04 * ((i * 3) % 4))
        k.box("coal", cx - 0.68 + 0.34 * i, cy + (0.20 if i % 2 else 0.02), z + 0.595 + 0.04 * ((i * 3) % 4) + 0.052, 0.18, 0.04, 0.008)
    for ox, coat in ((-0.42, "rose"), (0.42, "slateblue")):
        k.box("timber", cx + ox, cy + 0.52, z + 0.21, 0.34, 0.26, 0.42)
        k.man(cx + ox, cy + 0.52, z, face=270, pose="sit", coat=coat, hat="bun", apron="cream")
    k.bundle(cx - 1.12, cy - 0.05, z)
    k.bundle(cx - 1.10, cy - 0.03, z + 0.17, rot=8)
    k.bundle(cx - 0.35, cy - 0.10, z, rot=-6)

    # Room 7: curved stereotype plates come up from the foundry on a low truck
    px, py = -3.55, -0.98
    k.box("iron", px, py, z + 0.20, 1.35, 0.56, 0.06)
    for ox in (-0.45, 0.45):
        for oy in (-0.24, 0.24):
            k.wheel("umber", px + ox, py + oy, z + 0.12, 0.12, t=0.05, spokes=5)
    for i in range(3):
        k.plate(px - 0.43 + 0.43 * i, py, z + 0.23, r=0.20, w=0.46)
    for i in range(2):
        k.plate(px - 0.215 + 0.43 * i, py, z + 0.42, r=0.20, w=0.46)
    k.man(px - 1.12, py, z, face=0, pose="push", coat="#7E8FA0", hat="paper", apron="umber")
    k.beam("iron", (px - 0.68, py, z + 0.24), (px - 0.74, py, z + 0.90), 0.05)
    # ink drums and an oil can by the door
    for x, y in ((-5.02, 0.35), (-4.98, 1.35)):
        k.barrel(x, y, z, s=0.95, mat="coal")
    k.lathe("copper", 0.02, 0.36, z, [(0.09, 0), (0.09, 0.12), (0.02, 0.20), (0.012, 0.32)], segs=10)
    # Drive: line shaft from the engine below, belts to the rotary and the flatbed
    k.lineshaft(-5.1, 5.2, 0.16, z + 2.46, drops=[(-2.44, 0.60, z + 1.62), (2.42, 0.60, z + 1.20)], pulley=0.19, hangers=5)
    for x in (-3.4, 0.80, 2.45):
        k.pendant(x, -0.25, z + 2.9, z + 2.20, shade="cream", r=0.19)


# ---------------------------------------------------------------------------------------------------------------------
# Floor 2: engine, foundry and paper store
# ---------------------------------------------------------------------------------------------------------------------
def _foundry(k: PressKit) -> None:
    z = coords.Z2
    # Flags, brick vaults on the back wall
    for i in range(9):
        for j in range(4):
            k.box(("#8E877A", "#9A9384", "#847D71")[(i * 2 + j) % 3], -4.72 + 1.20 * i + (0.3 if j % 2 else 0), -1.48 + 1.03 * j, z + 0.006, 1.17, 1.00, 0.012)
    for x in (-3.70, -1.20, 1.20, 3.70):
        k.box(_STOCK_DK, x, 2.195, z + 0.78, 1.96, 0.02, 1.56)
        ak.add_arch_ring(k.bm("redbrick"), x, 2.14, z + 1.40, 0.98, 0.42, 0.14, 0.14, segs=14)
    for x in (-5.1, -2.45, 0.0, 2.45, 5.1):
        k.box(_STOCK, x, 2.08, z + 0.80, 0.34, 0.26, 1.60)
        k.box("limestone", x, 2.06, z + 1.45, 0.42, 0.32, 0.10, bevel=0.01)
        k.box("limestone", x, 2.06, z + 0.08, 0.42, 0.32, 0.16, bevel=0.01)

    # Room 0: the mill engine. Lagged cylinder, crosshead, crank, flywheel, and the belt that climbs to the press hall
    ey = 1.05
    k.box("redbrick", -3.60, 1.20, z + 0.14, 2.30, 0.95, 0.28)
    k.box("limestone", -3.60, 1.20, z + 0.30, 2.36, 1.00, 0.06, bevel=0.01)
    k.box(_MACHINE, -3.72, ey, z + 0.38, 1.90, 0.24, 0.12, bevel=0.01)
    k.cyl("mahogany", -4.30, ey, z + 0.72, 0.24, 0.24, 0.60, segs=18, axis="X")
    for ox in (-0.32, -0.10, 0.12, 0.32):
        k.cyl("brass", -4.30 + ox, ey, z + 0.72, 0.255, 0.255, 0.04, segs=18, axis="X")
    k.box(_MACHINE, -4.30, ey, z + 1.00, 0.46, 0.20, 0.14, bevel=0.01)
    k.cyl("iron", -3.80, ey, z + 0.72, 0.035, 0.035, 0.50, segs=8, axis="X")
    k.box("brass", -3.55, ey, z + 0.72, 0.14, 0.18, 0.18, bevel=0.01)
    fx, fz, fr = -2.98, 0.98, 0.94
    k.beam("iron", (-3.55, ey - 0.02, z + 0.72), (fx + 0.16, ey - 0.02, z + fz + 0.14), 0.06)
    k.cyl("crimson", fx, ey + 0.08, z + fz, 0.24, 0.24, 0.07, segs=18, axis="Y")
    k.cyl("brass", fx + 0.16, ey - 0.02, z + fz + 0.14, 0.05, 0.05, 0.14, segs=10, axis="Y")
    k.wheel(_MACHINE, fx, 1.62, z + fz, fr, t=0.20, spokes=6)
    k.cyl("iron", fx, 1.35, z + fz, 0.07, 0.07, 0.80, segs=10, axis="Y")
    k.box(_MACHINE_DK, fx, 1.28, z + 0.62, 0.22, 0.14, 0.62, bevel=0.01)
    for dx in (-fr + 0.02, fr - 0.02):
        k.beam("umber", (fx + dx, 1.62, z + fz), (fx + dx * 0.55, 1.62, z + 3.05), 0.03, 0.16)
    # governor
    k.cyl("brass", -3.88, ey + 0.28, z + 1.08, 0.022, 0.022, 0.62, segs=8)
    for sx in (-1, 1):
        k.beam("brass", (-3.88, ey + 0.28, z + 1.38), (-3.88 + sx * 0.17, ey + 0.28, z + 1.20), 0.022)
        k.ball("brass", -3.88 + sx * 0.18, ey + 0.28, z + 1.17, 0.062, detail=1)
    k.tube("copper", [(-4.30, ey, z + 1.06), (-4.30, ey, z + 1.62), (-4.86, 1.75, z + 1.62), (-4.86, 1.75, z + 3.0)], 0.055)
    k.valve(-4.30, ey - 0.10, z + 1.36, r=0.10)
    k.gauge(-4.62, 1.98, z + 1.25, r=0.13)
    k.man(-4.98, 0.62, z, face=38, pose="work", coat="indigo", hat="cap")
    k.lathe("copper", -4.64, 0.86, z + 0.82, [(0.06, 0), (0.05, 0.08), (0.012, 0.18)], segs=8)

    # Room 1: stereotype casting. Pot over its fire, hood and flue, metal poured into the curved box
    mx, my = -1.58, 1.55
    k.furnace_mouth(mx, my - 0.18, z, w=0.42, h=0.44)
    k.box("redbrick", mx, my + 0.10, z + 0.36, 0.84, 0.62, 0.72, bevel=0.01)
    k.lathe("iron", mx, my + 0.02, z + 0.70, [(0.30, 0), (0.40, 0.12), (0.42, 0.18), (0.36, 0.18)], segs=22)
    k.cyl("ember", mx, my + 0.02, z + 0.875, 0.36, 0.36, 0.03, segs=22)
    k.lathe("slateblue", mx, my + 0.10, z + 1.42, [(0.52, 0), (0.50, 0.05), (0.15, 0.36), (0.13, 1.5)], segs=18)
    for sx in (-1, 1):
        k.box("iron", mx + sx * 0.46, my + 0.10, z + 1.08, 0.04, 0.04, 0.72)
    bx, by = -0.55, 1.20
    k.box("timber", bx, by, z + 0.15, 0.80, 0.52, 0.30, bevel=0.01)
    ak.add_arch_ring(k.bm("iron"), bx, by, z + 0.32, 0.20, 0.20, 0.03, 0.50, segs=14)
    ak.add_arch_ring(k.bm("ember"), bx, by - 0.02, z + 0.32, 0.235, 0.235, 0.05, 0.50, segs=14)
    ak.add_arch_ring(k.bm("iron"), bx, by, z + 0.32, 0.29, 0.29, 0.07, 0.48, segs=14)
    k.man(-0.98, 1.02, z, face=20, pose="work", coat="cream", hat="cap", apron="umber")
    k.beam("iron", (-0.80, 1.02, z + 0.92), (-0.46, 1.14, z + 0.88), 0.035)
    k.lathe("iron", -0.46, 1.14, z + 0.80, [(0.06, 0), (0.10, 0.06), (0.10, 0.12)], segs=12)
    k.tube("ember", [(-0.40, 1.12, z + 0.88), (-0.36, 1.12, z + 0.80), (-0.36, 1.13, z + 0.64)], 0.028, segs=6)
    for i in range(4):
        k.box("lead", -2.12, 0.86 + 0.02 * i, z + 0.05 + 0.08 * i, 0.36, 0.13, 0.07, bevel=0.01, rot=(0, 0, 0.12 * (-1) ** i))

    # Room 2: the reel stack under its chain hoist
    for x, zz, wrap in ((0.68, 0.50, "tan"), (1.72, 0.50, "paper"), (1.20, 1.37, "paper")):
        k.reel(x, 1.42, z + zz, 0.50, w=0.95, mat=wrap)
    for x in (0.12, 2.28):
        k.box("crimson", x, 1.40, z + 0.08, 0.16, 0.90, 0.16, rot=(0, 0.6 if x > 1 else -0.6, 0))
    k.box("iron", 1.4, 1.30, z + 2.26, 3.0, 0.10, 0.14)
    k.cyl("weld", 1.20, 1.30, z + 2.08, 0.10, 0.10, 0.12, segs=14, axis="Y")
    k.tube("iron", [(1.20, 1.30, z + 2.0), (1.20, 1.30, z + 1.88)], 0.02, segs=6)
    k.man(2.42, 0.74, z, face=168, pose="push", coat="moss", hat="cap")
    k.beam("iron", (1.92, 0.62, z + 0.95), (1.30, 0.80, z + 0.08), 0.035)

    # Room 3: the papermaker. Vat, mould and deckle, a post of felts, and the drying loft
    vx, vy = 3.72, 1.36
    k.box("oak", vx, vy, z + 0.32, 1.42, 0.72, 0.60, bevel=0.01)
    for ox in (-0.55, 0.0, 0.55):
        k.box("iron", vx + ox, vy, z + 0.32, 0.05, 0.75, 0.62)
    k.box("cream", vx, vy, z + 0.625, 1.30, 0.60, 0.03)
    k.box("mahogany", vx - 0.05, vy - 0.10, z + 0.82, 0.60, 0.42, 0.05, rot=(0.45, 0, 0))
    k.box("paper", vx - 0.05, vy - 0.12, z + 0.85, 0.50, 0.33, 0.03, rot=(0.45, 0, 0))
    k.man(vx - 0.04, vy + 0.52, z, face=270, pose="work", coat="slateblue", hat="paper", apron="cream")
    for i in range(6):
        k.box("paper" if i % 2 else "#B7A184", 4.86, 1.05, z + 0.12 + 0.07 * i, 0.44, 0.40, 0.065)
    k.box("oak", 4.86, 1.05, z + 0.045, 0.52, 0.46, 0.09)
    for y in (1.98, 1.70):
        k.tube("rope", [(2.62, y, z + 1.96), (5.0, y, z + 1.96)], 0.012, segs=5)
    for i in range(7):
        px = 2.80 + 0.33 * i
        if 3 <= i <= 3:
            continue
        k.box("paper", px, 1.98 if i % 2 else 1.70, z + 1.72, 0.27, 0.014, 0.46)

    # Room 4: rags into the Hollander beater
    hx, hy = 3.55, -0.98
    for sx in (-1, 1):
        k.cyl("oak", hx + sx * 0.42, hy, z + 0.24, 0.40, 0.42, 0.44, segs=22)
    k.box("oak", hx, hy, z + 0.24, 0.84, 0.82, 0.44)
    for f in (0.10, 0.38):
        for sy in (-1, 1):
            k.box("iron", hx, hy + sy * 0.415, z + f, 0.84, 0.02, 0.05)
        for sx in (-1, 1):
            k.cyl("iron", hx + sx * 0.42, hy, z + f, 0.425, 0.425, 0.05, segs=22)
    for sx in (-1, 1):
        k.cyl("#C9CBB8", hx + sx * 0.42, hy, z + 0.465, 0.36, 0.36, 0.02, segs=22)
    k.box("#C9CBB8", hx, hy, z + 0.465, 0.84, 0.72, 0.02)
    k.box("oak", hx, hy, z + 0.50, 0.80, 0.05, 0.10)
    k.cyl("iron", hx + 0.10, hy - 0.20, z + 0.56, 0.24, 0.24, 0.34, segs=16, axis="Y")
    for i in range(8):
        a = i * math.pi / 4 + 0.2
        k.box("brass", hx + 0.10 + math.cos(a) * 0.245, hy - 0.20, z + 0.56 + math.sin(a) * 0.245, 0.05, 0.34, 0.03, rot=(0, -a, 0))
    k.cyl("timber", hx + 0.10, hy + 0.30, z + 0.60, 0.17, 0.17, 0.10, segs=16, axis="Y")
    k.sack(4.72, -1.30, z, s=1.1)
    k.heap("rose", 4.86, -0.72, z, r=0.30, h=0.26, n=10)
    for m, ox, oy in (("indigo", -0.05, 0.05), ("cream", 0.10, -0.04), ("madder", 0.0, -0.10), ("weld", -0.12, -0.02)):
        k.ball(m, 4.86 + ox, -0.72 + oy, z + 0.22, 0.09, sz=0.6, detail=1, smooth=False)
    k.man(hx - 0.92, hy + 0.10, z, face=0, pose="work", coat="madder", skirt=True, hat="bonnet", apron="linen")

    # Room 5: a reel on its bogie, on the track that leads to the hoist
    rx, ry = 1.20, -0.98
    for dy in (-0.24, 0.24):
        k.box("iron", 1.05, ry + dy, z + 0.03, 3.0, 0.05, 0.05)
    for i in range(9):
        k.box("timber", -0.35 + 0.35 * i, ry, z + 0.018, 0.10, 0.70, 0.02)
    for dx in (-0.24, 0.24):
        k.box("iron", rx + dx, 0.10, z + 0.03, 0.05, 1.6, 0.05)
    k.cyl("lead", rx, ry, z + 0.045, 0.44, 0.44, 0.04, segs=26)
    k.box("umber", rx, ry, z + 0.20, 0.86, 0.50, 0.08, bevel=0.01)
    for ox in (-0.28, 0.28):
        for oy in (-0.24, 0.24):
            k.cyl("iron", rx + ox, ry + oy, z + 0.13, 0.085, 0.085, 0.05, segs=12, axis="Y")
    k.reel(rx, ry, z + 0.60, 0.36, w=0.70)
    for sx in (-1, 1):
        k.box("umber", rx + sx * 0.30, ry, z + 0.29, 0.14, 0.50, 0.12, rot=(0, sx * 0.7, 0))
    k.man(rx - 0.88, ry, z, face=0, pose="push", coat="umber", hat="cap")

    # Room 6: finishing. A plate on the saddle is shaved and bevelled, the good ones stand racked
    px, py = -1.25, -1.02
    k.bench(px + 0.12, py, z, w=1.25, d=0.52, h=0.50, mat="timber", vise=True)
    k.box("oak", px + 0.12, py, z + 0.56, 0.42, 0.44, 0.06)
    k.plate(px + 0.12, py, z + 0.58, r=0.22, w=0.42)
    k.beam("iron", (px - 0.22, py - 0.06, z + 0.92), (px + 0.20, py - 0.06, z + 0.80), 0.04)
    k.man(px - 0.72, py + 0.02, z, face=0, pose="work", coat="teal", hat="paper", apron="umber")
    for i in range(3):
        k.plate(px + 0.52 + 0.02 * i, py - 0.24 + 0.19 * i, z + 0.55, r=0.13, w=0.05)
    k.heap("lead", px + 0.45, py - 0.42, z, r=0.17, h=0.10, n=8)

    # Room 7: ink. Lamp-black vat, a small one of vermilion for the stop press, and the composition rollers
    k.vat(-3.95, -0.85, z, r=0.40, h=0.50, body="timber", fill="coal")
    k.vat(-3.20, -1.22, z, r=0.24, h=0.34, body="timber", fill="vermilion")
    k.man(-4.62, -0.75, z, face=-8, pose="work", coat="charcoal", hat="cap", apron="umber")
    k.beam("timber", (-4.22, -0.86, z + 1.02), (-3.90, -0.90, z + 0.45), 0.04)
    for ox in (-0.42, 0.42):
        k.box("timber", -2.88 + ox * 0.9, -0.62, z + 0.38, 0.06, 0.30, 0.76)
    for i, m in enumerate(("coal", "#7A3A30", "coal", "coal")):
        zz = z + 0.18 + 0.18 * i
        k.cyl(m, -2.88, -0.68, zz, 0.07, 0.07, 0.66, segs=12, axis="X")
        k.cyl("iron", -2.88, -0.68, zz, 0.025, 0.025, 0.86, segs=8, axis="X")
    k.cyl("coal", -3.62, -1.50, z + 0.016, 0.24, 0.30, 0.012, segs=9)
    k.box("cream", -3.95, -1.27, z + 0.27, 0.44, 0.03, 0.26)
    k.lettering("INK", -3.95, -1.295, z + 0.27, size=0.24, mat="coal", depth=0.004)

    for x in (-2.35, 0.05, 2.55, 4.95):
        k.pendant(x, 0.35, z + 2.9, z + 2.08, shade="iron", r=0.15)
    k.tube("copper", [(-4.86, 1.75, z + 2.28), (2.6, 1.75, z + 2.28)], 0.05)


# ---------------------------------------------------------------------------------------------------------------------
# Street
# ---------------------------------------------------------------------------------------------------------------------
def newspaper_van(k: PlateKit, x, y, z, s, face=0.0) -> None:
    """Covered delivery van, its tail open for bundles, one horse in front. Lettered when it is large enough to read."""
    at = k._place(x, y, z, face, s)
    k._wheels(at, face, s, ((-0.55, 0.52), (-0.55, -0.52)), 0.44, mat="crimson")
    k._wheels(at, face, s, ((0.62, 0.52), (0.62, -0.52)), 0.34, mat="crimson")
    k._obox("#2F4A41", at, face, s, 0.0, 0, 1.16, 1.80, 0.94, 0.98, bevel=0.03)
    k._obox("cream", at, face, s, 0.02, 0, 1.70, 2.02, 1.04, 0.08, bevel=0.01)
    k._obox("coal", at, face, s, -0.905, 0, 1.18, 0.02, 0.78, 0.80)
    for side in (-1, 1):
        k._obox(GOLD, at, face, s, 0.0, side * 0.475, 1.18, 1.62, 0.02, 0.62)
        if s > 0.3:
            k._obox("#2F4A41", at, face, s, 0.0, side * 0.485, 1.18, 1.54, 0.02, 0.54)
    if s > 0.3:
        lx, ly, lz = at(0.0, -0.50, 1.20)
        k.lettering("Gazette", lx, ly, lz, size=0.66 * s, mat=GOLD, font="blackletter", face=face + 270.0, weight=0.008, depth=0.006)
    k._obox("umber", at, face, s, 1.05, 0, 0.98, 0.34, 0.70, 0.07)
    k.worker(*at(1.02, 0, 0.60), face=face, pose="sit", coat="umber", hat="bowler", s=s * 0.95)
    for l in (-0.28, 0.28):
        k.beam("crimson", at(0.9, l, 0.62), at(2.35, l, 0.86), 0.05 * s)
    k.horse(*at(2.08, 0, 0), face=face, s=s, mat="chestnut")


def _street(k: PressKit) -> None:
    k.street_and_earth(traffic=False)
    p = 0.075  # top of the pavement
    # Hoarding at the back, thick with bills
    k.box("timber", 7.55, 2.38, 1.05, 2.95, 0.06, 2.10)
    for x in (6.10, 9.02):
        k.box("umber", x, 2.35, 1.12, 0.10, 0.10, 2.24)
    k.box("umber", 7.55, 2.33, 2.10, 3.04, 0.10, 0.10)
    posters = [(6.62, 1.52, 0.86, 0.90, "weld", (), "coal"), (7.55, 1.56, 0.86, 0.84, "cream", ("SOAP", "2d."), "indigo"),
               (8.48, 1.50, 0.86, 0.92, "#C9A7A0", ("CIRCUS", "TONIGHT"), "coal"), (6.60, 0.62, 0.80, 0.72, "#AFC0B4", ("PILLS",), "madder"),
               (7.50, 0.66, 0.92, 0.76, "paper", ("TEA",), "madder"), (8.48, 0.58, 0.86, 0.74, "weld", ("COAL",), "coal")]
    for x, z, w, h, paper, words, ink in posters:
        k.box(paper, x, 2.335, z, w, 0.02, h)
        for i, word in enumerate(words):
            k.lettering(word, x, 2.32, z + h * (0.20 - 0.42 * i if len(words) > 1 else 0.0), size=min(h * 0.36, w * 1.30 / len(word)), mat=ink, depth=0.004)
    # Hanging sign over the shop door
    k.beam("iron", (5.80, -1.55, 2.50), (6.92, -1.55, 2.50), 0.04)
    k.beam("iron", (5.80, -1.55, 2.10), (6.24, -1.55, 2.50), 0.025)
    k.board("FLEET", 6.46, -1.55, 2.29, 0.86, 0.28, board="cream", ink="coal")
    k.board("STREET", 6.46, -1.55, 1.98, 0.86, 0.28, board="cream", ink="coal")

    # The van at the kerb, a porter with the next bundles, and a hansom going by behind
    newspaper_van(k, 7.22, -0.95, 0.0, 0.72)
    k.man(6.22, -0.60, p, face=20, pose="carry", coat="moss", hat="cap")
    for i in range(4):
        k.bundle(6.22 + 0.01 * i, 0.10, p + 0.17 * i, rot=6 * (-1) ** i)
    k.hansom(8.30, 1.10, 0.0, face=180, s=0.80)
    k.man(6.42, 1.50, p, face=300, pose="stride", coat="plum", skirt=True, hat="bonnet")
    k.lamp(7.27, 0.62, p, h=1.95)
    # Newsvendor and customer
    k.man(6.30, -1.80, p, face=310, pose="reach", coat="madder", hat="cap", holds="paper", apron="cream")
    k.box("umber", 6.90, -1.985, p + 0.31, 0.60, 0.025, 0.66, rot=(-0.10, 0, 0))
    k.box("paper", 6.90, -2.00, p + 0.31, 0.54, 0.03, 0.60, rot=(-0.10, 0, 0))
    for i, (msg, size) in enumerate((("STORM", 0.165), ("1d.", 0.21))):
        k.lettering(msg, 6.90, -2.055 + 0.022 * i, p + 0.44 - 0.23 * i, size=size, mat="madder" if i < 1 else "coal", tilt=-6, depth=0.003)
    k.man(8.75, -1.75, 0.0, face=185, pose="work", coat="charcoal", hat="topper", holds="paper")


def build_district_cutaway(coll=None):
    """Build the Fleet Street Press section into `coll`."""
    if coll is None:
        coll = coords.get_or_create_collection(COLL_NAME, clear=True)
    k = PressKit(coll, "Ch09", seed=1855)
    _shell(k)
    _facade(k)
    _newsroom(k)
    _press_hall(k)
    _foundry(k)
    _street(k)
    k.finish()
    ak.add_elevator_shaft(coll, "Ch09")
    return coll


if __name__ == "__main__":
    build_district_cutaway()
