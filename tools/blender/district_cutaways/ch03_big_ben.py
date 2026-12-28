"""Chapter 3: Big Ben Clockworks, the Westminster clock tower and the works that keep it.

  - Top floor (Z=0), belfry and great movement: keeper's desk, winding winch, going train, striking train with its
    fly, hour bell, quarter bells, the back of the glowing opal dial with its motion work and gas battery.
  - Middle floor (Z=-3.4), the clockmakers' hall: wheel blanks, turns and small clocks, gilding the giant hands,
    crating, a bell on the tuning mill, the wheel-cutting engine, a dial being painted, test regulators.
  - Bottom floor (Z=-6.8), bell foundry and pendulum pit: ingots, loam mould, a raw bell, the forge, the reverberatory
    furnace, the pour, the great pendulum and the weights in their shaft.
  - The clock train is one machine on the line x=2.4: dial on the tower, movement below it, pendulum rod and weight
    lines through the hall, pendulum and weights in the pit.

Honey-coloured gothic stone with tracery, gilding and blue; the clock stage and spire rise off the axis over a slated,
crested roof. Outside is Parliament Square with its gas-lit traffic semaphore of 1868.
"""

from __future__ import annotations

import math

import bpy
import bmesh
from mathutils import Matrix

import coords
import engraving_style as es
from victorian_kit import Kit
from district_cutaways import _arch_kit as ak

ANSTON = "#DEC593"      # honey limestone
ANSTON_DK = "#C2A56F"
PALE = "#EADDBE"
GILT = "#D6A63A"
ROYAL = "#3E5C86"
OXIDE = "#A8503A"
BRONZE = "#B4833F"
BRONZE_NEW = "#D29A4C"
LOAM = "#B98E63"
SAND = "#CDA96C"
SAND_DK = "#B28F55"
SOOTBRICK = "#8A5644"
OPAL, SKY, MOLTEN = "opal", "sky", "molten"   # glowing washes made in `_ClockKit.finish`
AXIS_X = 2.4
RIDGE = 4.02
LIFT_X, LIFT_Y = -5.17, -0.60   # keep x < LIFT_X, y < LIFT_Y clear: the app draws the moving cage there

TAU = 2.0 * math.pi


class _ClockKit(Kit):
    """The shared kit plus three glowing washes: lit opal glass, window daylight and molten bronze."""

    def finish(self):
        for name, hex_, power in ((OPAL, "#FBE9B4", 0.75), (SKY, "#DDE7E8", 0.45), (MOLTEN, "#FFB040", 2.2)):
            rgb = es.hex_to_linear_rgb(hex_)
            for key in [q for q in self._bms if q[0] == name]:
                mat = es.make_engraved_material(f"CH03_{name}", rgb, hatch_scale=22.0, emission_rgb=rgb, emission_strength=power, hatch_strength=0.08)
                ak.new_mesh_obj(f"{self.prefix}_{name}", self._bms.pop(key), self.coll, mat)
        super().finish()


# ---------------------------------------------------------------------------------------------------------------------
# Small geometry helpers
# ---------------------------------------------------------------------------------------------------------------------
def _face(x, y, z, axis="Y"):
    """Frame whose local XY plane is a dial facing the viewer (axis Y), the right (X) or the sky (Z)."""
    r = {"Z": Matrix.Identity(4), "Y": Matrix.Rotation(math.pi / 2, 4, "X"),
         "X": Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")}[axis]
    return Matrix.Translation((x, y, z)) @ r


def _merge(k, mat, tmp, m):
    tmp.transform(m)
    ak._merge_bm(k.bm(mat), tmp)


def _ring(k, mat, m, r0, r1, t, segs=36, a0=0.0, a1=TAU, z=0.0):
    tmp = bmesh.new()
    full = abs(a1 - a0 - TAU) < 1e-6
    n = segs if full else segs + 1
    rows = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / segs
        c, s = math.cos(a), math.sin(a)
        rows.append([tmp.verts.new((c * r, s * r, z + h)) for r, h in ((r0, -t / 2), (r1, -t / 2), (r1, t / 2), (r0, t / 2))])
    for i in range(segs):
        p, q = rows[i], rows[(i + 1) % n]
        for j in range(4):
            tmp.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))
    if not full:
        tmp.faces.new(rows[0])
        tmp.faces.new(rows[-1][::-1])
    _merge(k, mat, tmp, m)


def _disc(k, mat, m, r, t, z=0.0, segs=40):
    tmp = bmesh.new()
    lo, hi = ([tmp.verts.new((math.cos(TAU * i / segs) * r, math.sin(TAU * i / segs) * r, z + h)) for i in range(segs)] for h in (-t / 2, t / 2))
    tmp.faces.new(lo[::-1])
    tmp.faces.new(hi)
    for i in range(segs):
        j = (i + 1) % segs
        tmp.faces.new((lo[i], lo[j], hi[j], hi[i]))
    _merge(k, mat, tmp, m)


def _lbox(k, mat, m, x, y, z, sx, sy, sz, rz=0.0):
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    tmp.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((sx, sy, sz, 1.0)))
    _merge(k, mat, tmp, m)


def _prism(k, mat, m, pts, z0, z1):
    """Outline in the local XY plane of `m`, extruded from `z0` to `z1`."""
    tmp = bmesh.new()
    a = [tmp.verts.new((x, y, z0)) for x, y in pts]
    b = [tmp.verts.new((x, y, z1)) for x, y in pts]
    tmp.faces.new(a[::-1])
    tmp.faces.new(b)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        tmp.faces.new((a[i], a[j], b[j], b[i]))
    _merge(k, mat, tmp, m)


def _poly(k, mat, pts, y0, y1):
    """Prism from an X-Z outline, extruded along Y."""
    _prism(k, mat, _face(0, 0, 0), pts, -y1, -y0)


def _turned(k, mat, m, profile, segs=22):
    """Turned solid about the local Z axis of `m`."""
    tmp = bmesh.new()
    rows = [[tmp.verts.new((math.cos(TAU * i / segs) * max(r, 1e-3), math.sin(TAU * i / segs) * max(r, 1e-3), h)) for i in range(segs)] for r, h in profile]
    for lo, hi in zip(rows, rows[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            tmp.faces.new((lo[i], lo[j], hi[j], hi[i]))
    tmp.faces.new(rows[0][::-1])
    tmp.faces.new(rows[-1])
    _merge(k, mat, tmp, m)


def _words(k, mat, m, s, x, y, size, rz=0.0, z=0.0, depth=0.004):
    """Lettering in the local XY plane of `m`, merged into the kit's mesh."""
    c = bpy.data.curves.new("ch03_txt", "FONT")
    c.body, c.size, c.extrude, c.align_x, c.align_y, c.resolution_u = s, size, depth, "CENTER", "CENTER", 2
    o = bpy.data.objects.new("ch03_txt", c)
    bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.transform(m @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z"))
    k.bm(mat).from_mesh(me)
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.curves.remove(c)
    bpy.data.meshes.remove(me)


def _gear(k, m, r, t, mat="brass", teeth=24, spokes=6, rim=0.0, hub=0.0, tooth=0.0, spoke_w=0.0, only=None, z=0.0):
    """Clock wheel: a true round rim, slim crossings and fine teeth. `only` limits the teeth cut so far."""
    teeth = min(teeth, max(12, int(r * 46)))   # finer teeth would be all ink
    rim, hub, tooth, spoke_w = rim or r * 0.24, hub or r * 0.17, tooth or max(0.035, r * 0.11), spoke_w or r * 0.10
    _ring(k, mat, m, r - rim, r, t, segs=max(20, teeth), z=z)
    _disc(k, mat, m, hub, t * 1.6, z=z, segs=14)
    for i in range(spokes):
        a = TAU * i / spokes + 0.3
        rm = (hub * 0.8 + r - rim * 0.6) / 2
        _lbox(k, mat, m, math.cos(a) * rm, math.sin(a) * rm, z, r - rim * 0.6 - hub * 0.8, spoke_w, t * 0.7, a)
    for i in range(teeth):
        if only is None or i < only:
            a = TAU * (i + 0.5) / teeth
            _lbox(k, mat, m, math.cos(a) * (r + tooth / 2 - 0.006), math.sin(a) * (r + tooth / 2 - 0.006), z, tooth, TAU * r / teeth * 0.5, t * 0.9, a)


def _bell(k, m, r, h, mat=BRONZE, clapper=True):
    """Bell standing on its lip at the origin of `m`."""
    _turned(k, mat, m, [(r, 0), (r * 0.985, h * 0.05), (r * 0.86, h * 0.17), (r * 0.73, h * 0.36), (r * 0.65, h * 0.60), (r * 0.60, h * 0.80), (r * 0.52, h * 0.90), (r * 0.30, h * 0.97), (r * 0.10, h)], segs=28)
    for f, q in ((0.10, 0.945), (0.80, 0.615), (0.70, 0.645)):
        _ring(k, mat, m, r * q * 0.9, r * q * 1.035, h * 0.035, segs=28, z=h * f)
    _disc(k, "coal", m, r * 0.90, 0.02, z=-0.004, segs=28)
    for s in (-1, 1):
        _lbox(k, mat, m, s * r * 0.12, 0, h * 1.04, r * 0.10, r * 0.16, h * 0.14)
    if clapper:
        _turned(k, "iron", m, [(0.03, -h * 0.10), (r * 0.16, -h * 0.06), (r * 0.16, 0.02), (0.03, h * 0.1)], segs=10)


NUMERALS = ("XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI")


def _dial(k, m, r, glass=OPAL, ink="charcoal", hands=True, done=12, rim=GILT):
    """The Westminster dial: opal disc, chapter ring, minute squares, Roman hours, rosette and long minute hand."""
    _disc(k, rim, m, r * 1.08, 0.06, z=-0.01, segs=48)
    _disc(k, glass, m, r, 0.04, z=0.022, segs=48)
    for q, w in ((0.985, 0.022), (0.84, 0.016), (0.56, 0.016), (0.24, 0.02)):
        _ring(k, ink, m, r * (q - w), r * q, 0.012, segs=48, z=0.045)
    for i in range(24):
        a = TAU * i / 24
        _lbox(k, ink, m, math.cos(a) * r * 0.90, math.sin(a) * r * 0.90, 0.045, r * 0.11, r * 0.022, 0.012, a)
        if i % 2 == 0:
            _lbox(k, ink, m, math.cos(a) * r * 0.40, math.sin(a) * r * 0.40, 0.045, r * 0.30, r * 0.014, 0.010, a)
    for h in range(done):
        a = math.pi / 2 - TAU * h / 12
        _words(k, ink, m, NUMERALS[h], math.cos(a) * r * 0.70, math.sin(a) * r * 0.70, r * 0.25, rz=a - math.pi / 2, z=0.048)
    if hands:
        for a_deg, length, w, mat in ((57, 0.52, 0.11, ROYAL), (-58, 0.86, 0.075, "copper")):
            mm = m @ Matrix.Rotation(math.radians(a_deg), 4, "Z")
            _prism(k, mat, mm, [(-r * w * 0.5, -r * 0.18), (r * w * 0.5, -r * 0.18), (r * w, r * length * 0.55), (0, r * length), (-r * w, r * length * 0.55)], 0.07, 0.10)
        _disc(k, GILT, m, r * 0.09, 0.04, z=0.11, segs=16)


def _lancet(x, z0, w, h, n=6):
    """Pointed-arch outline from the left foot over the apex to the right foot."""
    rise = w * 0.90
    zs = z0 + h - rise
    left = [(x - w / 2, z0), (x - w / 2, zs)]
    for i in range(1, n + 1):
        t = i / n * math.radians(60)
        left.append((x + w / 2 - w * math.cos(t), zs + rise * math.sin(t) / math.sin(math.radians(60))))
    return left + [(2 * x - px, pz) for px, pz in left[-2::-1]]


def _lancet_band(k, mat, x, z0, w, h, t, y0, y1):
    """Moulded jambs and pointed head around an opening."""
    inner, outer = _lancet(x, z0, w, h), _lancet(x, z0, w + 2 * t, h + 1.6 * t)
    _poly(k, mat, inner + outer[::-1], y0, y1)


def _tracery(k, x, z0, w, h, y=2.18, glass=SKY, stain=(ROYAL, "crimson"), stone=PALE):
    """Two-light gothic window with a roundel in its head and a little stained glass."""
    _poly(k, glass, _lancet(x, z0, w, h), y - 0.02, y + 0.02)
    _lancet_band(k, stone, x, z0, w, h, 0.075, y - 0.12, y + 0.02)
    zs = z0 + h - w * 0.90
    for s in (-1, 1):
        _lancet_band(k, stone, x + s * w * 0.245, z0, w * 0.44, zs - z0 + w * 0.16, 0.028, y - 0.08, y - 0.02)
        _poly(k, stain[0 if s < 0 else 1], [(x + s * w * 0.245 - w * 0.10, z0 + 0.12), (x + s * w * 0.245 + w * 0.10, z0 + 0.12), (x + s * w * 0.245 + w * 0.10, z0 + 0.36), (x + s * w * 0.245, z0 + 0.46), (x + s * w * 0.245 - w * 0.10, z0 + 0.36)], y - 0.04, y - 0.02)
    _ring(k, stone, _face(x, y - 0.05, zs + w * 0.38), w * 0.13, w * 0.19, 0.06, segs=12)
    _disc(k, stain[1], _face(x, y - 0.03, zs + w * 0.38), w * 0.12, 0.02, segs=12)
    k.box(stone, x, y - 0.10, z0 - 0.04, w + 0.24, 0.20, 0.08, bevel=0.01)


def _pinnacle(k, x, y, z, h, w=0.26, stone=PALE):
    """Panelled shaft with gablets, a crocketed spirelet and a gilt finial."""
    k.box(stone, x, y, z + h * 0.24, w, w, h * 0.48, bevel=0.012)
    k.box(ANSTON_DK, x, y - w * 0.5, z + h * 0.24, w * 0.42, 0.02, h * 0.36)
    k.box(stone, x, y, z + h * 0.49, w * 1.3, w * 1.3, h * 0.05, bevel=0.01)
    for a in (0, math.pi / 2):
        _turned(k, stone, Matrix.Translation((x, y, z + h * 0.51)) @ Matrix.Rotation(a + math.pi / 4, 4, "Z"), [(w * 0.62, 0), (0.012, h * 0.40)], segs=4)
    for i in range(3):
        f = 0.16 + 0.24 * i
        for s in (-1, 1):
            k.ball(stone, x + s * w * 0.48 * (1 - f), y - w * 0.2 * (1 - f), z + h * (0.51 + 0.40 * f), 0.028, detail=1, smooth=False)
    k.ball(GILT, x, y, z + h * 0.94, 0.035, detail=1)
    k.cyl(GILT, x, y, z + h * 0.99, 0.012, 0.004, h * 0.12, segs=6)


# ---------------------------------------------------------------------------------------------------------------------
# Stone envelope, roofs, tower, square
# ---------------------------------------------------------------------------------------------------------------------
def _span(k, mat, x0, x1, y0, y1, z, h, bevel=0.0):
    """Slab between `x0` and `x1`, notched at its front left corner so that nothing stands before the lift."""
    if y0 < LIFT_Y and x0 < LIFT_X:
        k.box(mat, (LIFT_X + x1) / 2, (y0 + LIFT_Y) / 2, z, x1 - LIFT_X, LIFT_Y - y0, h, bevel=bevel)
        y0 = LIFT_Y
    k.box(mat, (x0 + x1) / 2, (y0 + y1) / 2, z, x1 - x0, y1 - y0, h, bevel=bevel)


def _frieze_slab(k, z, floor):
    """Stone slab whose cut edge is a carved frieze of quatrefoils and painted shields."""
    _span(k, ANSTON_DK, -5.70, 5.70, -2.06, 2.24, z - 0.20, 0.30)
    k.box(PALE, 0.39, -2.14, z - 0.035, 11.12, 0.20, 0.07, bevel=0.012)
    k.box(ANSTON, 0.315, -2.10, z - 0.19, 10.97, 0.12, 0.24)
    k.box(PALE, 0.365, -2.14, z - 0.335, 11.07, 0.18, 0.06, bevel=0.012)
    for i in range(1, 33):
        x = -5.44 + 0.34 * i
        if i % 4 == 2:
            c = (ROYAL, OXIDE, GILT)[(i // 4) % 3]
            _poly(k, c, [(x - 0.10, z - 0.09), (x + 0.10, z - 0.09), (x + 0.10, z - 0.20), (x, z - 0.29), (x - 0.10, z - 0.20)], -2.20, -2.15)
        else:
            _ring(k, PALE, _face(x, -2.17, z - 0.19), 0.055, 0.095, 0.05, segs=8)
    floor(k, z)


def _boards(k, z):
    for i in range(27):
        y0 = -2.06 if i > 1 else LIFT_Y
        k.box(("#A98A5E", "#9A7C52", "#B0926A")[i % 3], -5.42 + 0.417 * i, (y0 + 2.24) / 2, z - 0.025, 0.405, 2.24 - y0, 0.05)
    k.box("#9A7C52", -4.99, -1.34, z - 0.025, 0.36, 1.46, 0.05)


def _tiles(k, z):
    for i in range(22):
        for j in range(3 if i == 0 else 0, 8):
            c = ("#C27A54", "#E7D7B0")[(i + j) % 2] if (i % 6, j % 4) != (3, 2) else ROYAL
            k.box(c, -5.45 + 0.519 * i, -1.80 + 0.535 * j, z - 0.025, 0.505, 0.52, 0.05)


def _shell(k):
    # The left wall starts behind the lift; its buttress moves to the right of the shaft and is slimmer.
    k.box(ANSTON, -5.60, 0.85, -2.17, 0.40, 2.90, 10.06)
    k.box(ANSTON, 5.60, 0.09, -2.17, 0.40, 4.42, 10.06)
    for i in range(24):
        k.box(PALE if i % 2 else ANSTON_DK, -5.60, LIFT_Y - 0.01, -6.60 + 0.41 * i, 0.44, 0.06, 0.39)
    for s, slim in ((-1, 0.52), (1, 1.0)):
        # Stepped buttress at the cut, panelled per storey.
        for z0, z1, w in ((-7.0, -3.75, 0.50 * slim), (-3.75, -0.35, 0.44 * slim), (-0.35, 2.85, 0.38 * slim)):
            cap = w + 0.14 * slim
            x = 5.62 if s > 0 else LIFT_X + cap / 2
            k.box(PALE, x, -2.20, (z0 + z1) / 2, w, 0.24, z1 - z0, bevel=0.02)
            _lancet_band(k, ANSTON, x, z0 + 0.55, w * 0.40, z1 - z0 - 1.05, 0.045 * slim, -2.36, -2.31)
            _poly(k, ANSTON_DK, _lancet(x, z0 + 0.55, w * 0.40, z1 - z0 - 1.05), -2.335, -2.31)
            k.box(PALE, x, -2.22, z1 - 0.04, cap, 0.32, 0.12, bevel=0.02)
            _poly(k, PALE, [(x - w * 0.55, z1 - 0.34), (x + w * 0.55, z1 - 0.34), (x, z1 - 0.10)], -2.37, -2.32)
    # Outer face to the square: buttresses and strings.
    for y in (-1.2, 0.3, 1.8):
        k.box(PALE, 5.86, y, -2.17, 0.14, 0.28, 10.0, bevel=0.015)
    for z in (-3.55, -0.20, 2.60):
        k.box(PALE, 5.84, 0.09, z, 0.14, 4.44, 0.14, bevel=0.015)
    # Back walls: belfry ashlar, hall stone, sooty foundry brick.
    k.box(ANSTON, 0, 2.34, 1.35, 11.2, 0.24, 3.1)
    k.box(ANSTON, 0, 2.34, -1.95, 11.2, 0.24, 3.6)
    k.box(SOOTBRICK, 0, 2.36, -5.45, 11.2, 0.20, 3.5)
    _frieze_slab(k, coords.Z0, _boards)
    _frieze_slab(k, coords.Z1, _tiles)
    # Foundry floor: moulding sand on the left, flags round the pit; brick footings.
    k.box("crypt", -0.30, 0.09, -6.99, 12.1, 4.36, 0.30)
    _span(k, SAND, -5.45, 0.55, -2.08, 2.26, -6.82, 0.05)
    for i in range(10):
        for j in range(5):
            k.box(("#A39A88", "#948B79")[(i + j) % 2], 0.84 + 0.505 * i, -1.65 + 0.87 * j, -6.82, 0.49, 0.855, 0.05)
    for j in range(3):
        for i in range(25):
            k.box((SOOTBRICK, "#9A6650", "#7A4B3C")[(i * 5 + j * 2) % 3], -6.00 + 0.48 * i + 0.24 * (j % 2), -2.16, -6.90 - 0.115 * j, 0.465, 0.16, 0.105)
    k.box("limestone", -0.21, 0.04, -7.16, 12.52, 4.72, 0.10, bevel=0.012)
    ak.add_elevator_shaft(k.coll, k.prefix, z_top=2.95)


def _slate(k, x0, x1, y0, z0, y1, z1, rows=7):
    L, ang = math.hypot(y1 - y0, z1 - z0), math.atan2(z1 - z0, y1 - y0)
    for i in range(rows):
        f = (i + 0.5) / rows
        c = ("slate", "#6F8296", "#7C8D9C")[i % 3]
        k.box(c, (x0 + x1) / 2, y0 + (y1 - y0) * f, z0 + (z1 - z0) * f, x1 - x0, L / rows * 1.06, 0.06, rot=(ang - 0.03, 0, 0))
        n = int((x1 - x0) / 0.42)
        for j in range(n):
            x = x0 + (x1 - x0) * (j + (0.5 if i % 2 else 0.0)) / n
            if x > x0 + 0.05:
                k.box("#51616F", x, y0 + (y1 - y0) * f - 0.03 * math.sin(ang), z0 + (z1 - z0) * f + 0.036 * math.cos(ang), 0.018, L / rows * 0.96, 0.02, rot=(ang - 0.03, 0, 0))


def _roof(k):
    # Entablature with the name of the works.
    _span(k, ANSTON, -5.85, 5.85, -2.19, 2.37, 2.93, 0.16)
    k.box(PALE, 0.34, -2.24, 2.83, 11.02, 0.16, 0.07, bevel=0.012)
    k.box(PALE, 0.40, -2.28, 3.24, 11.14, 0.26, 0.09, bevel=0.015)
    k.box(ANSTON, 0.34, -2.22, 3.03, 11.02, 0.12, 0.34)
    k.box("cream", -2.10, -2.30, 3.03, 5.7, 0.05, 0.31, bevel=0.01)
    _words(k, "charcoal", _face(-2.10, -2.33, 3.03), "BIG  BEN  CLOCKWORKS", 0, -0.005, 0.32)
    for i in range(6):
        x = 3.72 + 0.30 * i
        _ring(k, PALE, _face(x, -2.30, 3.03), 0.06, 0.105, 0.05, segs=8)
    # Pierced battlements.
    for i in range(1, 30):
        x = -5.36 + 0.37 * i
        if abs(x - AXIS_X) < 0.95:
            continue
        k.box(PALE, x, -2.26, 3.42, 0.23, 0.14, 0.28, bevel=0.012)
        _poly(k, ANSTON_DK, _lancet(x, 3.33, 0.09, 0.17, n=3), -2.345, -2.325)
        k.box(PALE, x + 0.185, -2.26, 3.33, 0.15, 0.12, 0.10)
    # Steep slated roofs with gilt cresting.
    for x0, x1 in ((-5.55, 1.60), (3.20, 5.55)):
        _slate(k, max(x0, LIFT_X), x1, -1.95, 3.16, -0.35, RIDGE, rows=6)
        _slate(k, x0, x1, -0.35, RIDGE, 1.9, 3.1, rows=2)
        k.box("lead", (x0 + x1) / 2, -0.35, RIDGE + 0.03, x1 - x0, 0.14, 0.07)
        n = int((x1 - x0) / 0.24)
        for i in range(n + 1):
            x = x0 + 0.06 + (x1 - x0 - 0.12) * i / n
            _poly(k, GILT, [(x + dx, RIDGE + dz) for dx, dz in ((-0.05, 0.06), (0.05, 0.06), (0.015, 0.14), (0.045, 0.18), (0, 0.26), (-0.045, 0.18), (-0.015, 0.14))], -0.365, -0.335)
        k.box(GILT, (x0 + x1) / 2, -0.35, RIDGE + 0.08, x1 - x0, 0.03, 0.025)
    # Coped gables; the left one is stepped back behind the lift.
    top, foot, back = (-0.35, RIDGE + 0.08), (-2.1, 3.1), (2.1, 3.1)
    for x, outline, copings in ((5.62, (foot, back, top), ((foot, top), (top, back))), (-5.62, ((LIFT_Y, 3.1), back, top, (LIFT_Y, RIDGE - 0.05)), ((top, back),)), (-5.05, (foot, (LIFT_Y, 3.1), (LIFT_Y, RIDGE - 0.05)), ((foot, top),))):
        bm = k.bm(ANSTON)
        for px in (x - 0.09, x + 0.09):
            bm.faces.new([bm.verts.new((px, y, z)) for y, z in outline])
        for (ya, za), (yb, zb) in copings:
            k.beam(PALE, (x, ya, za), (x, yb, zb), 0.22, 0.10)
    k.box(ANSTON, -5.44, LIFT_Y + 0.06, (3.0 + RIDGE) / 2, 0.54, 0.10, RIDGE - 3.0)
    k.box(PALE, -5.44, LIFT_Y + 0.04, RIDGE + 0.01, 0.60, 0.18, 0.07, bevel=0.01)
    # Gabled dormers.
    for x in (-4.55, -1.85, -0.50):
        k.box(PALE, x, -1.70, 3.52, 0.50, 0.62, 0.52)
        _poly(k, PALE, [(x - 0.31, 3.74), (x + 0.31, 3.74), (x, 4.12)], -2.03, -1.10)
        _poly(k, SKY, _lancet(x, 3.36, 0.27, 0.46), -2.05, -2.02)
        _lancet_band(k, ANSTON, x, 3.36, 0.27, 0.46, 0.045, -2.08, -2.02)
        k.box(ANSTON, x, -2.06, 3.54, 0.03, 0.03, 0.36)
        k.ball(GILT, x, -1.95, 4.15, 0.04, detail=1)
    for x, h in ((-5.02, 1.24), (-3.75, 0.98), (-2.65, 0.98), (1.38, 1.10), (3.42, 1.10), (5.62, 1.42)):
        _pinnacle(k, x, -2.22, 3.24, h, w=0.30 if h > 1.3 else 0.22)
    # Central ventilating fleche, as on the palace roof.
    x, y = -3.20, -0.35
    m = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.pi / 8, 4, "Z")
    _turned(k, PALE, m, [(0.42, 3.70), (0.42, 4.14), (0.48, 4.17), (0.48, 4.24), (0.34, 4.26), (0.34, 4.62), (0.41, 4.64), (0.41, 4.69)], segs=8)
    for i in range(-1, 2):
        a = -math.pi / 2 + i * math.pi / 4
        px, py = x + math.cos(a) * 0.318, y + math.sin(a) * 0.318
        k.box("coal", px, py, 4.43, 0.13, 0.04, 0.27, rot=(0, 0, a + math.pi / 2))
    _turned(k, "slate", m, [(0.39, 4.69), (0.17, 4.98), (0.02, 5.56)], segs=8)
    k.ball(GILT, x, y, 5.57, 0.04, detail=1)
    # Chimney stacks of the works, moulded like the palace's.
    for x in (0.55, 4.60):
        k.box(PALE, x, 0.55, 3.95, 0.46, 0.36, 0.90, bevel=0.015)
        k.box(PALE, x, 0.55, 4.43, 0.56, 0.46, 0.09, bevel=0.012)
        for dx in (-0.12, 0.12):
            k.cyl(OXIDE, x + dx, 0.55, 4.55, 0.075, 0.065, 0.20, segs=8)


def _tower(k):
    """The clock stage: panelled base, four-square dial stage, belfry arcade, two-tier roof and Ayrton light."""
    x, y, w = AXIS_X, -1.42, 1.46
    f = y - w / 2
    k.box(ANSTON, x, y, 3.34, w - 0.08, w - 0.08, 0.80)
    for i in range(7):
        u = x - 0.54 + 0.18 * i
        _lancet_band(k, PALE, u, 3.02, 0.10, 0.40, 0.03, f - 0.02, f + 0.05)
        _poly(k, ANSTON_DK, _lancet(u, 3.02, 0.10, 0.40, n=3), f + 0.01, f + 0.05)
    k.box(PALE, x, y, 3.53, w + 0.14, w + 0.14, 0.09, bevel=0.015)
    k.box(GILT, x, y, 3.60, w + 0.06, w + 0.06, 0.06)
    # Dial stage.
    k.box(ANSTON, x, y, 4.24, w, w, 1.24)
    m = _face(x, f - 0.03, 4.24)
    _lbox(k, GILT, m, 0, 0, 0, 1.17, 1.20, 0.05)
    _lbox(k, ROYAL, m, 0, 0, 0.02, 1.08, 1.11, 0.04)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _lbox(k, GILT, m, sx * 0.45, sy * 0.46, 0.045, 0.13, 0.13, 0.03, math.pi / 4)
    _dial(k, m @ Matrix.Translation((0, 0, 0.06)), 0.485)
    # The dial on the right-hand face, seen edge-on.
    ms = _face(x + w / 2 + 0.03, y, 4.24, "X")
    _lbox(k, GILT, ms, 0, 0, 0, 1.17, 1.20, 0.05)
    _dial(k, ms @ Matrix.Translation((0, 0, 0.04)), 0.485)
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = x + sx * w * 0.49, y + sy * w * 0.49
            k.cyl(PALE, px, py, 4.10, 0.125, 0.125, 1.72, segs=8)
            for h in (3.60, 4.20, 4.84):
                k.cyl(PALE, px, py, h, 0.155, 0.155, 0.06, segs=8)
            _turned(k, GILT, Matrix.Translation((px, py, 4.95)), [(0.13, 0), (0.05, 0.22), (0.01, 0.46)], segs=8)
    # Corbelled gilt cornice, belfry arcade.
    k.box(PALE, x, y, 4.90, w + 0.20, w + 0.20, 0.10, bevel=0.015)
    for i in range(11):
        k.box(GILT, x - 0.70 + 0.14 * i, f - 0.10, 4.83, 0.08, 0.08, 0.07)
    k.box("coal", x, y, 5.08, w - 0.34, w - 0.34, 0.28)
    for i in range(8):
        u = x - 0.595 + 0.17 * i
        k.cyl(PALE, u, f + 0.12, 5.08, 0.035, 0.035, 0.28, segs=6)
        k.cyl(PALE, x + w / 2 - 0.12, y - 0.595 + 0.17 * i, 5.08, 0.035, 0.035, 0.28, segs=6)
    k.box(GILT, x, y, 5.25, w - 0.02, w - 0.02, 0.06, bevel=0.01)
    # Lower roof, lantern with the Ayrton light, upper spire.
    q = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.pi / 4, 4, "Z")
    s2 = math.sqrt(2)
    _turned(k, "slate", q, [(0.69 * s2, 5.28), (0.46 * s2, 5.46), (0.31 * s2, 5.66)], segs=4)
    for sx in (-0.26, 0.0, 0.26):
        k.box(GILT, x + sx, y - 0.57, 5.40, 0.12, 0.10, 0.12)
        _turned(k, GILT, Matrix.Translation((x + sx, y - 0.57, 5.46)) @ Matrix.Rotation(math.pi / 4, 4, "Z"), [(0.10, 0), (0.01, 0.11)], segs=4)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.beam(GILT, (x + sx * 0.69, y + sy * 0.69, 5.29), (x + sx * 0.31, y + sy * 0.31, 5.67), 0.05)
    k.box("glow", x, y, 5.72, 0.42, 0.42, 0.12)
    for i in range(4):
        k.box(GILT, x - 0.225 + 0.15 * i, y - 0.22, 5.72, 0.035, 0.035, 0.13)
    _turned(k, "slate", q, [(0.29 * s2, 5.78), (0.13 * s2, 5.92), (0.02 * s2, 6.07)], segs=4)


def _square(k):
    """Parliament Square: hansom, constable at the gas semaphore, flower seller, a member hurrying in."""
    k.street_and_earth(traffic=False)
    k.hansom(6.95, 0.55, 0.0, face=0, s=0.80)
    k.lamp(6.40, -0.35, 0.07, h=1.95)
    # The semaphore signal put up here in 1868.
    x, y = 8.62, -0.95
    k.lathe("iron", x, y, 0.0, [(0.16, 0), (0.16, 0.16), (0.08, 0.30), (0.055, 2.0), (0.09, 2.05), (0.05, 2.12)], segs=8)
    for s in (-1, 1):
        k.box("vermilion", x + s * 0.36, y - 0.06, 2.02, 0.56, 0.05, 0.15, rot=(0, s * 0.35, 0))
        k.box("cream", x + s * 0.50, y - 0.09, 2.02 - s * s * 0.05, 0.10, 0.03, 0.15, rot=(0, s * 0.35, 0))
    k.cyl("vermilion", x, y, 2.28, 0.13, 0.13, 0.20, segs=8)
    k.cyl("teal", x, y, 2.47, 0.13, 0.13, 0.16, segs=8)
    k.lathe("iron", x, y, 2.55, [(0.16, 0), (0.06, 0.12), (0.01, 0.24)], segs=8)
    _constable(k, 8.02, -1.10, 0.0, face=300)
    # Flower seller on her crate by the wall, baskets in front.
    k.crate(6.55, -1.45, 0.07, w=0.36, d=0.36, h=0.34)
    k.worker(6.55, -1.50, 0.05, face=285, pose="sit", coat="plum", skirt=True, hat="bonnet", apron="linen")
    for bx, by, mats in ((6.40, -1.98, ("rose", "cream")), (6.82, -2.00, ("weld", "madder")), (7.05, -1.62, ("plum", "cream"))):
        k.cyl("rope", bx, by, 0.17, 0.13, 0.18, 0.20, segs=12)
        for i in range(9):
            a = i * 2.4
            k.ball(mats[i % 2], bx + math.cos(a) * 0.11, by + math.sin(a) * 0.11, 0.32 + 0.03 * (i % 3), 0.055, detail=1, smooth=False)
        for i in range(5):
            k.ball("sage", bx + math.cos(i * 1.3) * 0.15, by + math.sin(i * 1.3) * 0.15, 0.28, 0.05, detail=1, smooth=False)
    k.worker(7.62, -0.42, 0.0, face=190, pose="stride", coat="charcoal", legs="soot", hat="topper", holds="paper")
    # Railings and a plane tree of the garden across the road.
    for i in range(9):
        k.cyl("iron", 7.55 + 0.17 * i, 2.30, 0.34, 0.018, 0.018, 0.68, segs=6)
        k.lathe("iron", 7.55 + 0.17 * i, 2.30, 0.66, [(0.03, 0), (0.005, 0.10)], segs=5)
    for h in (0.14, 0.58):
        k.box("iron", 8.23, 2.30, h, 1.42, 0.03, 0.03)
    k.tree(7.55, 2.25, 0.0, s=1.25)


def _constable(k, x, y, z, face=270):
    k.worker(x, y, z, face=face, pose="reach", coat="#33456A", legs="#2E3B57", hat="none")
    a = math.radians(face)
    k.lathe("coal", x + 0.02 * math.cos(a), y + 0.02 * math.sin(a), z + 1.215, [(0.135, 0), (0.115, 0.04), (0.105, 0.12), (0.05, 0.20), (0.015, 0.24)], segs=14)
    k.box("brass", x + 0.12 * math.cos(a), y + 0.12 * math.sin(a), z + 1.31, 0.05, 0.05, 0.06)
    k.cyl("coal", x, y, z + 0.66, 0.155, 0.155, 0.05, segs=12)


# ---------------------------------------------------------------------------------------------------------------------
# Top floor: belfry and great movement
# ---------------------------------------------------------------------------------------------------------------------
def _belfry(k, z):
    # Back wall: louvred belfry lights between shafts, gilt string.
    k.box(PALE, 0, 2.17, z + 0.10, 10.8, 0.10, 0.20, bevel=0.012)
    k.box(GILT, -2.2, 2.19, z + 2.10, 6.4, 0.06, 0.05)
    for x in (-5.0, -2.42, 0.10, 4.80):
        _poly(k, SKY, _lancet(x, z + 0.55, 0.62, 1.62), 2.17, 2.21)
        _lancet_band(k, PALE, x, z + 0.55, 0.62, 1.62, 0.09, 2.05, 2.21)
        for i in range(6):
            k.box("slateblue", x, 2.12, z + 0.68 + 0.19 * i, 0.60, 0.12, 0.035, rot=(0.6, 0, 0))
        k.box(PALE, x, 2.10, z + 0.52, 0.86, 0.22, 0.08, bevel=0.01)
    for i in range(3):
        for j in range(16):
            x = -5.2 + 0.68 * j + 0.34 * (i % 2)
            if not 1.2 < x < 3.6:
                k.box(ANSTON_DK, x, 2.205, z + 0.42 + 0.68 * i, 0.50, 0.02, 0.018)

    # Hero: the back of the south dial, lit by gas, with the clearance ring round it.
    x, c, r = AXIS_X, z + 1.10, 1.10
    m = _face(x, 2.12, c)
    _ring(k, PALE, _face(x, 2.13, c), r, r + 0.17, 0.18, segs=48)
    _disc(k, OPAL, m, r, 0.03, segs=48)
    for q, w in ((1.0, 0.055), (0.83, 0.03), (0.55, 0.03), (0.22, 0.05)):
        _ring(k, "iron", m, r * q - w, r * q, 0.06, segs=48, z=0.03)
    for i in range(48):
        a = TAU * i / 48
        if i % 4:
            _lbox(k, "iron", m, math.cos(a) * r * 0.91, math.sin(a) * r * 0.91, 0.03, r * 0.13, 0.016, 0.03, a)
    for i in range(12):
        a = TAU * i / 12
        _lbox(k, "iron", m, math.cos(a) * r * 0.69, math.sin(a) * r * 0.69, 0.03, r * 0.27, 0.10 if i % 3 == 0 else 0.065, 0.04, a)
        _lbox(k, "iron", m, math.cos(a + 0.26) * r * 0.38, math.sin(a + 0.26) * r * 0.38, 0.03, r * 0.33, 0.022, 0.04, a + 0.26)
    # Shadows of the hands on the far side of the glass.
    for deg, length, w in ((52, 0.55, 0.11), (-60, 0.88, 0.075)):
        mm = m @ Matrix.Rotation(math.radians(deg), 4, "Z")
        _prism(k, "#B99A5A", mm, [(-w * 0.5, -0.2), (w * 0.5, -0.2), (w, r * length * 0.6), (0, r * length), (-w, r * length * 0.6)], 0.016, 0.022)

    # 0. The hour bell in its frame, with the great hammer.
    x, y = -3.70, 1.15
    for s in (-1, 1):
        for dy in (-0.42, 0.42):
            k.beam("#5F7F78", (x + s * 1.06, y + dy * 1.25, z), (x + s * 0.92, y + dy * 0.6, z + 2.12), 0.15)
        k.beam("#5F7F78", (x + s * 1.04, y - 0.50, z + 0.55), (x + s * 1.04, y + 0.50, z + 0.55), 0.10)
    k.box("#5F7F78", x, y, z + 2.14, 2.24, 0.42, 0.20, bevel=0.015)
    for dx in (-0.22, 0.22):
        k.cyl("iron", x + dx, y, z + 1.90, 0.045, 0.045, 0.40, segs=8)
    _bell(k, Matrix.Translation((x, y, z + 0.42)), 0.80, 1.28)
    k.beam("iron", (x + 1.0, y - 0.35, z + 1.30), (x + 0.86, y - 0.45, z + 0.62), 0.07)
    k.cyl("iron", x + 0.88, y - 0.45, z + 0.60, 0.13, 0.13, 0.30, segs=12, axis="X")

    # 1. Quarter bells, four sizes in a row, each with its hammer and wire; the bell-hanger oiling them.
    x, y = -1.20, 1.25
    for dx in (-0.95, 0.95):
        k.box("timber", x + dx, y, z + 0.92, 0.14, 0.18, 1.84, bevel=0.012)
        k.beam("timber", (x + dx, y, z + 1.25), (x + dx * 0.55, y, z + 1.70), 0.08)
    k.box("timber", x, y, z + 1.80, 2.16, 0.22, 0.17, bevel=0.012)
    bx = x - 0.66
    for i, r in enumerate((0.28, 0.235, 0.195, 0.16)):
        h = r * 1.55
        _bell(k, Matrix.Translation((bx, y, z + 1.64 - h)), r, h, mat=(BRONZE, "#A87A3A", "#C08E48", BRONZE)[i])
        k.beam("iron", (bx + r * 0.75, y - 0.18, z + 1.70), (bx + r * 0.95, y - 0.24, z + 1.70 - h), 0.03)
        k.ball("iron", bx + r * 0.95, y - 0.24, z + 1.68 - h, 0.05, detail=1)
        k.tube("iron", [(bx + r * 0.75, y - 0.18, z + 1.70), (0.45 + 0.09 * i, -0.55, z + 0.62)], 0.009, segs=4)
        bx += r * 2 + 0.05 - 0.035 * i
    k.ladder((x - 0.98, 0.80, z), (x - 0.92, 1.06, z + 1.45), w=0.30, rungs=7)
    k.worker(x - 0.96, 0.74, z + 0.42, face=35, pose="reach", coat="tan", legs="umber", hat="cap")

    # 2. Motion work: leading-off rod, bevels and the arbor to the hands; a cleaner on his ladder at the glass.
    x, y = 1.05, 1.10
    k.lathe("iron", x, y, z, [(0.20, 0), (0.18, 0.08), (0.07, 0.16), (0.06, 0.84), (0.13, 0.90), (0.13, 0.95)], segs=10)
    k.cyl("brass", x, y, z + 1.22, 0.03, 0.03, 0.60, segs=8)
    _gear(k, Matrix.Translation((x, y, z + 1.02)), 0.21, 0.06, teeth=16, spokes=4)
    d = Matrix.Translation((x + 0.16, y + 0.10, z + 1.22)) @ Matrix.Rotation(math.radians(36), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
    _gear(k, d, 0.21, 0.06, teeth=16, spokes=4)
    k.tube("brass", [(x + 0.05, y + 0.04, z + 1.22), (AXIS_X, 2.06, z + 1.12)], 0.035)
    k.ladder((1.50, 1.38, z), (1.66, 1.98, z + 1.95), w=0.34, rungs=9)
    k.worker(1.55, 1.42, z + 0.44, face=62, pose="reach", coat="indigo", legs="umber", hat="cap", s=0.92)
    k.bucket(1.10, 0.62, z, fill="water")

    # 3. The gas battery behind the dial and the lamplighter.
    x, y = 3.80, 1.55
    for dx in (-0.36, 0.36):
        k.cyl("iron", x + dx, y, z + 0.98, 0.035, 0.035, 1.90, segs=8)
    for i in range(4):
        h = z + 0.52 + 0.44 * i
        k.cyl("brass", x, y, h, 0.028, 0.028, 1.02, segs=8, axis="X")
        for j in range(4):
            jx = x - 0.45 + 0.30 * j
            k.cyl("brass", jx, y - 0.02, h + 0.05, 0.02, 0.03, 0.08, segs=8)
            k.lathe(MOLTEN, jx, y - 0.02, h + 0.09, [(0.025, 0), (0.055, 0.07), (0.006, 0.20)], segs=8)
    k.valve(x + 0.36, y - 0.05, z + 0.34, r=0.12)
    k.worker(4.62, 1.02, z, face=150, pose="reach", coat="moss", legs="umber", hat="bowler")
    k.beam("timber", (4.40, 1.08, z + 1.30), (4.22, 1.30, z + 1.95), 0.03)

    # 4 and 5. The flatbed movement on its stone piers, going train on the left, striking train on the right.
    y = -0.98
    for x in (0.50, 2.40, 4.30):
        k.box(PALE, x, y, z + 0.17, 0.30, 0.86, 0.34, bevel=0.02)
    for dy in (-0.38, 0.38):
        k.box("#4E6B66", 2.40, y + dy, z + 0.41, 4.36, 0.09, 0.16, bevel=0.012)
        k.box(GILT, 2.40, y + dy - 0.05, z + 0.41, 4.20, 0.012, 0.03)
    for x in (0.24, 2.40, 4.56):
        k.box("#4E6B66", x, y, z + 0.41, 0.09, 0.80, 0.16)

    def arbor(x, h, r, length=0.72):
        k.cyl("iron", x, y, z + h, r, r, length, segs=10, axis="Y")
        for dy in (-0.38, 0.38):
            _poly(k, "#4E6B66", [(x - 0.10, z + 0.48), (x + 0.10, z + 0.48), (x + 0.05, z + h + 0.05), (x - 0.05, z + h + 0.05)], y + dy - 0.03, y + dy + 0.03)
            k.cyl("brass", x, y + dy, z + h, 0.05, 0.05, 0.09, segs=10, axis="Y")

    # Going train with the gravity escapement and pendulum cock.
    arbor(0.72, 0.62, 0.03)
    k.cyl("#A08C6A", 0.72, y + 0.05, z + 0.62, 0.17, 0.17, 0.46, segs=16, axis="Y")
    _gear(k, _face(0.72, y - 0.24, z + 0.62), 0.33, 0.07, teeth=30, spokes=5)
    arbor(1.18, 0.78, 0.03)
    _gear(k, _face(1.18, y - 0.14, z + 0.78), 0.21, 0.05, teeth=22, spokes=5, mat=GILT)
    arbor(1.52, 0.90, 0.025)
    me = _face(1.52, y - 0.34, z + 0.90)
    for i in range(6):
        a = TAU * i / 6 + 0.2
        _prism(k, "vermilion" if i % 2 else "lead", me @ Matrix.Rotation(a, 4, "Z"), [(0.02, -0.02), (0.26, -0.008), (0.27, 0.012), (0.02, 0.025)], -0.02, 0.02)
    for s in (-1, 1):
        k.beam("brass", (1.52 + s * 0.06, y - 0.36, z + 1.22), (1.52 + s * 0.20, y - 0.36, z + 0.72), 0.035)
    k.cyl("iron", 1.52, y + 0.30, z + 0.55, 0.035, 0.035, 1.10, segs=8)
    # Striking train: cable barrel, great wheel with cams, and the big fly spinning in the air.
    arbor(3.10, 0.66, 0.035)
    k.cyl("#A08C6A", 3.10, y + 0.06, z + 0.66, 0.25, 0.25, 0.50, segs=20, axis="Y")
    for i in range(5):
        _ring(k, "rope", _face(3.10, y - 0.12 + 0.09 * i, z + 0.66), 0.24, 0.27, 0.035, segs=18)
    _gear(k, _face(3.10, y - 0.27, z + 0.66), 0.42, 0.08, teeth=36, spokes=6)
    for i in range(8):
        a = TAU * i / 8
        _lbox(k, "iron", _face(3.10, y - 0.32, z + 0.66), math.cos(a) * 0.33, math.sin(a) * 0.33, 0, 0.09, 0.06, 0.06, a)
    arbor(3.70, 0.84, 0.03)
    _gear(k, _face(3.70, y - 0.20, z + 0.84), 0.24, 0.06, teeth=22, spokes=5, mat=GILT)
    k.box("#4E6B66", 4.28, y, z + 0.62, 0.26, 0.30, 0.30, bevel=0.012)
    k.cyl("brass", 4.28, y, z + 1.38, 0.028, 0.028, 1.40, segs=8)
    for s in (-1, 1):
        k.beam("iron", (4.28, y, z + 1.78), (4.28 + s * 0.40, y - s * 0.12, z + 1.78), 0.035)
        k.box(OXIDE, 4.28 + s * 0.42, y - s * 0.13, z + 1.74, 0.36, 0.03, 0.44, rot=(0, 0, s * -0.3), bevel=0.01)
    k.beam("iron", (2.55, y - 0.30, z + 0.62), (2.98, y - 0.34, z + 1.06), 0.04)
    k.tube("iron", [(2.55, y - 0.30, z + 0.62), (2.55, y + 0.2, z + 2.6)], 0.010, segs=4)
    k.worker(2.18, -0.34, z, face=290, pose="work", coat="cream", legs="soot", hat="none", apron="umber")

    # 6. Two men winding: gear winch, cable drum and long cranks.
    x, y = -1.20, -0.98
    for dx in (-0.36, 0.36):
        _poly(k, OXIDE, [(x + dx - 0.30, z), (x + dx + 0.30, z), (x + dx + 0.07, z + 0.86), (x + dx - 0.07, z + 0.86)], y - 0.32 if dx < 0 else y + 0.26, y - 0.26 if dx < 0 else y + 0.32)
    k.cyl("timber", x, y + 0.02, z + 0.52, 0.22, 0.22, 0.62, segs=18, axis="X")
    for i in range(6):
        k.cyl("rope", x - 0.25 + 0.10 * i, y + 0.02, z + 0.52, 0.245, 0.245, 0.05, segs=18, axis="X")
    for dx in (-0.36, 0.36):
        k.box(OXIDE, x + dx, y, z + 0.46, 0.07, 0.60, 0.92, bevel=0.01)
    _gear(k, _face(x + 0.44, y, z + 0.56, "X"), 0.40, 0.07, teeth=28, spokes=6)
    _gear(k, _face(x, y - 0.36, z + 0.52), 0.34, 0.06, teeth=26, spokes=5)
    k.cyl("iron", x, y, z + 0.80, 0.03, 0.03, 1.30, segs=8, axis="X")
    for s in (-1, 1):
        k.beam("iron", (x + s * 0.64, y, z + 0.80), (x + s * 0.64, y - s * 0.20, z + 0.92), 0.045)
        k.cyl("timber", x + s * 0.72, y - s * 0.20, z + 0.92, 0.03, 0.03, 0.18, segs=8, axis="X")
        k.worker(x + s * 1.12, y - s * 0.12, z, face=180 if s > 0 else 0, pose="push", coat=("madder", "slateblue")[s > 0], legs="umber", hat="cap")

    # 7. The keeper at his desk: ledger, needle telegraph from Greenwich, pennies for the pendulum.
    x, y = -3.60, -1.0
    k.box("mahogany", x, y, z + 0.62, 1.30, 0.56, 0.06, bevel=0.01)
    for dx in (-0.50, 0.50):
        k.box("mahogany", x + dx, y, z + 0.30, 0.28, 0.50, 0.60, bevel=0.01)
        for i in range(3):
            k.box("brass", x + dx, y - 0.26, z + 0.12 + 0.19 * i, 0.07, 0.02, 0.025)
    k.box("paper", x + 0.05, y - 0.06, z + 0.68, 0.50, 0.34, 0.04, rot=(0.16, 0, 0))
    _poly(k, "walnut", [(x - 0.60, z + 0.65), (x - 0.24, z + 0.65), (x - 0.24, z + 0.98), (x - 0.42, z + 1.12), (x - 0.60, z + 0.98)], y - 0.02, y + 0.20)
    k.cyl("paper", x - 0.42, y - 0.035, z + 0.88, 0.12, 0.12, 0.03, segs=16, axis="Y")
    k.beam("charcoal", (x - 0.45, y - 0.055, z + 0.80), (x - 0.39, y - 0.055, z + 0.96), 0.025)
    for i, n in enumerate((3, 5, 2)):
        for j in range(n):
            k.cyl("copper", x + 0.42 + 0.10 * i, y - 0.12 + 0.06 * (i % 2), z + 0.665 + 0.028 * j, 0.045, 0.045, 0.024, segs=10)
    k.worker(x + 0.08, y + 0.58, z, face=275, pose="work", coat="charcoal", legs="soot", hat="topper")
    k.box("umber", x - 0.90, y + 0.16, z + 0.40, 0.30, 0.30, 0.05)
    for dx in (-0.1, 0.1):
        for dy in (-0.1, 0.1):
            k.beam("umber", (x - 0.90 + dx * 1.2, y + 0.16 + dy * 1.2, z), (x - 0.90 + dx, y + 0.16 + dy, z + 0.40), 0.03)


# ---------------------------------------------------------------------------------------------------------------------
# Middle floor: the clockmakers' hall
# ---------------------------------------------------------------------------------------------------------------------
def _regulator(k, x, y, z, wood, h=1.86, swing=0.05):
    """Longcase regulator with a glazed trunk, a plain dial and a gridiron pendulum."""
    k.box(wood, x, y, z + h * 0.10, 0.50, 0.32, h * 0.20, bevel=0.012)
    k.box(wood, x, y + 0.06, z + h * 0.45, 0.40, 0.20, h * 0.56, bevel=0.01)
    k.box("cream", x, y - 0.045, z + h * 0.45, 0.27, 0.012, h * 0.48)
    k.box(wood, x, y, z + h * 0.86, 0.50, 0.30, h * 0.25, bevel=0.012)
    _poly(k, wood, [(x - 0.28, z + h * 0.98), (x + 0.28, z + h * 0.98), (x, z + h * 1.07)], y - 0.16, y + 0.14)
    k.cyl("brass", x, y - 0.155, z + h * 0.85, 0.185, 0.185, 0.03, segs=22, axis="Y")
    k.cyl("paper", x, y - 0.175, z + h * 0.85, 0.16, 0.16, 0.02, segs=22, axis="Y")
    k.beam("charcoal", (x, y - 0.19, z + h * 0.85), (x + 0.07, y - 0.19, z + h * 0.85 + 0.09), 0.022)
    k.beam("charcoal", (x, y - 0.19, z + h * 0.85), (x - 0.07, y - 0.19, z + h * 0.85 + 0.04), 0.026)
    k.beam("iron", (x, y - 0.07, z + h * 0.70), (x + swing, y - 0.07, z + h * 0.32), 0.045, 0.02)
    k.cyl("brass", x + swing * 1.15, y - 0.08, z + h * 0.29, 0.10, 0.10, 0.03, segs=16, axis="Y")


def _hall(k, z):
    # Linenfold panelling, traceried windows, carved cornice.
    k.box("oak", 0, 2.20, z + 0.44, 10.8, 0.05, 0.88)
    k.box("walnut", 0, 2.16, z + 0.90, 10.8, 0.09, 0.07, bevel=0.01)
    k.box("walnut", 0, 2.16, z + 0.06, 10.8, 0.08, 0.12, bevel=0.01)
    for i in range(36):
        k.box("walnut", -5.25 + 0.30 * i, 2.165, z + 0.48, 0.035, 0.03, 0.74)
    for x in (-4.82, -2.40, 0.0, 4.95):
        _tracery(k, x, z + 1.00, 0.80, 1.22)
    for x in (-3.62, -1.20, 1.20):
        k.cyl(PALE, x, 2.12, z + 1.55, 0.07, 0.07, 1.3, segs=8)
        k.cyl(PALE, x, 2.12, z + 0.95, 0.12, 0.10, 0.12, segs=8)
    # Hammerbeam brackets under the belfry floor.
    for x in (-5.15, -2.40, 0.0, 2.40, 5.15):
        k.box("walnut", x, 0.09, z + 2.92, 0.20, 4.2, 0.22, bevel=0.012)
    # The clock case: pendulum rod and weight lines on their way to the pit, one stone weight half way down.
    x = AXIS_X
    k.box("walnut", x, 2.10, z + 1.40, 0.92, 0.20, 2.8, bevel=0.012)
    k.box("cream", x, 1.99, z + 1.32, 0.72, 0.02, 2.30)
    for dx in (-0.38, 0.38):
        k.box("walnut", x + dx, 1.95, z + 1.40, 0.10, 0.14, 2.8, bevel=0.01)
    k.beam("iron", (x + 0.02, 1.94, z + 3.0), (x - 0.10, 1.94, z), 0.05)
    for dx in (0.13, 0.24):
        k.cyl("rope", x + dx, 1.94, z + 1.5, 0.012, 0.012, 3.0, segs=5)
    for i in range(4):
        k.cyl("limestone", x + 0.185, 1.92, z + 1.20 + 0.15 * i, 0.12, 0.12, 0.135, segs=12)

    # 0. The tuning mill: bell mouth-up on a turntable under a boring bar.
    x, y = -3.62, 1.20
    k.cyl("#4E6B66", x, y, z + 0.09, 0.78, 0.74, 0.18, segs=26)
    _gear(k, Matrix.Translation((x, y, z + 0.24)), 0.62, 0.08, teeth=40, spokes=6, mat="iron")
    k.cyl("iron", x, y, z + 0.33, 0.40, 0.36, 0.10, segs=20)
    _turned(k, BRONZE_NEW, Matrix.Translation((x, y, z + 0.38)), [(0.20, 0), (0.28, 0.04), (0.32, 0.16), (0.36, 0.38), (0.43, 0.62), (0.52, 0.78), (0.54, 0.84)], segs=28)
    _ring(k, "#E9C078", Matrix.Translation((x, y, z + 1.225)), 0.44, 0.54, 0.02, segs=28)
    _disc(k, "umber", Matrix.Translation((x, y, z + 1.222)), 0.44, 0.01, segs=28)
    for dx in (-0.86, 0.86):
        k.box("#4E6B66", x + dx, y + 0.12, z + 0.98, 0.17, 0.26, 1.96, bevel=0.015)
    k.box("#4E6B66", x, y + 0.12, z + 1.84, 1.92, 0.24, 0.20, bevel=0.015)
    k.box("brass", x + 0.20, y - 0.04, z + 1.80, 0.24, 0.14, 0.34, bevel=0.01)
    k.cyl("iron", x + 0.20, y - 0.04, z + 1.46, 0.045, 0.045, 0.80, segs=10)
    k.wheel("iron", x + 0.20, y - 0.14, z + 1.86, 0.13, t=0.03, spokes=4)
    k.worker(x - 1.05, y - 0.66, z, face=40, pose="work", coat="umber", legs="charcoal", hat="cap", apron="linen", holds="hammer")
    for i in range(5):
        k.ball(BRONZE_NEW, x - 0.45 + 0.17 * i, y - 0.86, z + 0.03, 0.05, sz=0.4, detail=1, smooth=False)

    # 1. The wheel-cutting engine: half the teeth of a great wheel cut.
    x, y = -1.22, 1.30
    k.box("#4E6B66", x, y + 0.10, z + 0.12, 1.45, 0.62, 0.24, bevel=0.015)
    for s in (-1, 1):
        k.beam("#4E6B66", (x + s * 0.45, y + 0.24, z + 0.20), (x, y + 0.24, z + 1.10), 0.14)
    k.cyl("iron", x, y + 0.08, z + 1.10, 0.06, 0.06, 0.60, segs=10, axis="Y")
    _gear(k, _face(x, y - 0.12, z + 1.10), 0.62, 0.09, teeth=28, spokes=6, only=18)
    m = _face(x, y - 0.24, z + 1.10)
    _disc(k, "#E8CB84", m, 0.25, 0.03, segs=24)
    for i in range(16):
        _disc(k, "umber", m @ Matrix.Rotation(TAU * i / 16, 4, "Z") @ Matrix.Translation((0.20, 0, 0)), 0.014, 0.05, segs=6)
    k.box("iron", x - 0.80, y - 0.08, z + 0.62, 0.22, 0.30, 0.80, bevel=0.012)
    k.box("brass", x - 0.74, y - 0.12, z + 1.10, 0.16, 0.20, 0.18, bevel=0.01)
    k.wheel("iron", x - 0.88, y - 0.28, z + 1.10, 0.20, t=0.04, spokes=5)
    k.worker(x - 1.16, y - 0.62, z, face=42, pose="work", coat="slateblue", legs="charcoal", hat="none", apron="linen")

    # 2. Hero: a new dial on its raking trestle, two hours still to paint.
    x, y = 1.18, 1.35
    m = Matrix.Translation((x, y, z + 0.98)) @ Matrix.Rotation(math.radians(66), 4, "X")
    _dial(k, m, 0.92, glass="paper", ink=ROYAL, hands=False, done=10)
    for s in (-1, 1):
        k.beam("timber", (x + s * 0.55, y - 0.52, z), (x + s * 0.55, y + 0.52, z + 1.75), 0.09)
        k.beam("timber", (x + s * 0.55, y + 0.72, z), (x + s * 0.55, y + 0.42, z + 1.55), 0.07)
        k.box("timber", x + s * 0.45, y - 0.50, z + 0.10, 0.16, 0.16, 0.10)
    k.worker(x - 1.06, y - 0.28, z + 0.20, face=12, pose="reach", coat="cream", legs="soot", hat="none", apron="slateblue")
    k.crate(x - 1.06, y - 0.28, z, w=0.42, d=0.42, h=0.19)
    k.worker(x + 1.10, y - 0.50, z, face=172, pose="work", coat="plum", skirt=True, hat="none", apron="cream")
    for i, c in enumerate((ROYAL, GILT, "madder")):
        k.cyl("lead", x + 0.42 + 0.16 * i, y - 0.86, z + 0.06, 0.055, 0.065, 0.12, segs=10)
        k.cyl(c, x + 0.42 + 0.16 * i, y - 0.86, z + 0.122, 0.055, 0.055, 0.01, segs=10)

    # 3. Regulators under test and the examiner with his watch.
    for x, wood, sw, h in ((3.36, "mahogany", 0.06, 1.86), (3.96, "walnut", -0.05, 1.96), (4.56, "oak", 0.03, 1.80)):
        _regulator(k, x, 1.88, z, wood, h=h, swing=sw)
    k.worker(4.30, 0.92, z, face=110, pose="work", coat="charcoal", legs="soot", hat="topper")
    k.cyl(GILT, 4.18, 1.22, z + 0.90, 0.05, 0.05, 0.03, segs=12, axis="Y")

    # 4. A finished turret clock going into its case for the provinces.
    x, y = 3.62, -1.0
    k.box("oak", x, y + 0.36, z + 0.42, 1.40, 0.05, 0.84)
    k.box("oak", x, y - 0.36, z + 0.17, 1.40, 0.05, 0.34)
    k.box("cream", x, y - 0.39, z + 0.17, 1.10, 0.02, 0.26)
    for dx in (-0.70, 0.70):
        k.box("oak", x + dx, y, z + 0.28, 0.05, 0.76, 0.56)
    for i in range(16):
        k.ball("weld", x - 0.60 + 0.08 * i, y - 0.18 + 0.12 * (i % 4), z + 0.20, 0.09, sx=1.3, sz=0.6, detail=1, smooth=False)
    k.box("#4E6B66", x, y, z + 0.40, 1.02, 0.44, 0.08, bevel=0.01)
    _gear(k, _face(x - 0.26, y - 0.14, z + 0.62), 0.24, 0.05, teeth=22, spokes=5)
    _gear(k, _face(x + 0.16, y - 0.10, z + 0.58), 0.17, 0.05, teeth=18, spokes=5, mat=GILT)
    k.cyl("paper", x + 0.42, y - 0.20, z + 0.64, 0.15, 0.15, 0.04, segs=18, axis="Y")
    _ring(k, "brass", _face(x + 0.42, y - 0.21, z + 0.64), 0.14, 0.18, 0.05, segs=18)
    _words(k, "charcoal", _face(x, y - 0.405, z + 0.17), "TO  LEEDS", 0, 0, 0.21)
    k.worker(x + 1.05, y + 0.20, z, face=185, pose="work", coat="moss", legs="umber", hat="cap", holds="hammer")

    # 5. Gilding the great hands on low trestles.
    x, y = 1.18, -1.0
    for dx in (-0.72, 0.62):
        for dy in (-0.22, 0.26):
            k.beam("timber", (x + dx - 0.10, y + dy * 1.3, z), (x + dx, y + dy, z + 0.50), 0.05)
            k.beam("timber", (x + dx + 0.10, y + dy * 1.3, z), (x + dx, y + dy, z + 0.50), 0.05)
        k.beam("timber", (x + dx, y - 0.32, z + 0.48), (x + dx, y + 0.34, z + 0.72), 0.08)
    m = Matrix.Translation((x, y - 0.16, z + 0.62)) @ Matrix.Rotation(math.radians(56), 4, "X")
    _prism(k, GILT, m, [(-1.16, -0.05), (-1.08, -0.11), (-0.78, -0.09), (-0.70, -0.045), (0.55, -0.085), (1.18, 0.0), (0.55, 0.085), (-0.70, 0.045), (-0.78, 0.09), (-1.08, 0.11), (-1.16, 0.05)], -0.03, 0.03)
    for i in range(5):
        _lbox(k, OXIDE, m, -0.42 + 0.25 * i, 0, 0.035, 0.17, 0.05, 0.015)
    m = Matrix.Translation((x + 0.05, y + 0.18, z + 0.84)) @ Matrix.Rotation(math.radians(56), 4, "X")
    _prism(k, ROYAL, m, [(-0.72, -0.05), (-0.60, -0.10), (-0.42, -0.05), (0.18, -0.06), (0.36, -0.17), (0.74, 0.0), (0.36, 0.17), (0.18, 0.06), (-0.42, 0.05), (-0.60, 0.10), (-0.72, 0.05)], -0.03, 0.03)
    _prism(k, GILT, m, [(0.30, -0.08), (0.56, 0.0), (0.30, 0.08)], 0.03, 0.045)
    k.worker(x - 0.42, y + 0.72, z, face=272, pose="work", coat="teal", skirt=True, hat="none", apron="cream")
    k.worker(x + 0.80, y + 0.66, z, face=235, pose="work", coat="rose", skirt=True, hat="bonnet", apron="linen")

    # 6. The bench: turns, small movements and two men with eyeglasses.
    x, y = -1.20, -1.02
    k.bench(x, y, z, w=1.72, d=0.46, h=0.60, mat="mahogany")
    k.cyl("iron", x - 0.42, y - 0.12, z + 0.30, 0.02, 0.02, 0.30, segs=6, axis="Y")
    k.wheel("iron", x - 0.42, y - 0.26, z + 0.31, 0.22, t=0.04, spokes=6)
    k.box("brass", x - 0.42, y - 0.02, z + 0.68, 0.46, 0.10, 0.05)
    for dx in (-0.18, 0.18):
        k.box("brass", x - 0.42 + dx, y - 0.02, z + 0.76, 0.08, 0.10, 0.18, bevel=0.008)
    k.cyl("lead", x - 0.42, y - 0.02, z + 0.80, 0.055, 0.03, 0.26, segs=10, axis="X")
    _gear(k, _face(x + 0.12, y - 0.10, z + 0.82), 0.14, 0.03, teeth=14, spokes=4)
    _poly(k, "walnut", [(x + 0.36, z + 0.64), (x + 0.68, z + 0.64), (x + 0.68, z + 0.92), (x + 0.52, z + 1.06), (x + 0.36, z + 0.92)], y - 0.10, y + 0.10)
    k.cyl("paper", x + 0.52, y - 0.11, z + 0.82, 0.11, 0.11, 0.03, segs=16, axis="Y")
    k.beam("charcoal", (x + 0.52, y - 0.13, z + 0.82), (x + 0.52, y - 0.13, z + 0.91), 0.02)
    k.worker(x - 0.42, y + 0.60, z, face=270, pose="work", coat="linen", legs="soot", hat="none", apron="umber")
    k.worker(x + 0.42, y + 0.62, z, face=270, pose="work", coat="indigo", legs="soot", hat="none", apron="linen")

    # 7. Blanks in: brass wheels on the rack and a man filing the crossings of one in the vice.
    x, y = -3.60, -1.0
    k.box("timber", x - 0.48, y, z + 0.06, 0.92, 0.60, 0.12, bevel=0.01)
    for i, (r, c) in enumerate(((0.40, BRONZE_NEW), (0.33, "brass"), (0.26, "#C99A4A"))):
        m = Matrix.Translation((x - 0.72 + 0.30 * i, y - 0.14 * i + 0.12, z + 0.14 + r)) @ Matrix.Rotation(math.radians(82), 4, "X")
        _gear(k, m, r, 0.05, mat=c, teeth=(30, 0, 22)[i], spokes=(6, 5, 4)[i])
    k.bench(x + 0.62, y, z, w=0.80, d=0.46, h=0.58, vise=False)
    k.box("iron", x + 0.55, y - 0.16, z + 0.70, 0.13, 0.13, 0.18, bevel=0.01)
    _gear(k, _face(x + 0.55, y - 0.16, z + 0.98), 0.27, 0.05, teeth=26, spokes=5, mat=GILT)
    k.worker(x + 0.60, y + 0.56, z, face=265, pose="work", coat="madder", legs="umber", hat="cap", apron="umber")
    k.crate(x + 0.78, y - 0.36, z, w=0.30, d=0.22, h=0.18)
    # Brass gasoliers over the benches.
    for x in (-3.6, -1.2, 1.2, 3.6):
        k.cyl("brass", x, -0.35, z + 2.74, 0.016, 0.016, 0.50, segs=6)
        _ring(k, "brass", Matrix.Translation((x, -0.35, z + 2.50)), 0.20, 0.235, 0.03, segs=16)
        for a in (0.3, 2.4, 4.5):
            px, py = x + math.cos(a) * 0.22, -0.35 + math.sin(a) * 0.22
            k.lathe("glow", px, py, z + 2.51, [(0.045, 0), (0.07, 0.07), (0.05, 0.13)], segs=8)


# ---------------------------------------------------------------------------------------------------------------------
# Bottom floor: bell foundry and pendulum pit
# ---------------------------------------------------------------------------------------------------------------------
def _foundry(k, z):
    # Brick relieving arches, tool rails and the stone recess of the pendulum.
    for x, w in ((-1.22, 1.9),):
        _ring(k, "#B0705A", _face(x, 2.18, z + 1.15), w / 2, w / 2 + 0.16, 0.14, segs=20, a0=0, a1=math.pi)
        _poly(k, "#5D4A40", [(x + math.cos(math.pi * i / 16) * w / 2, z + 1.15 + math.sin(math.pi * i / 16) * w / 2) for i in range(17)] + [(x - w / 2, z), (x + w / 2, z)], 2.20, 2.24)
    for x in (-2.50, 0.32):
        k.box("#9A6650", x, 2.12, z + 1.4, 0.36, 0.22, 2.8, bevel=0.012)
        k.box("limestone", x, 2.10, z + 1.42, 0.46, 0.30, 0.12, bevel=0.012)
    for i in range(3):
        k.box("iron", -5.05 + 0.14 * i, 2.18, z + 1.25, 0.03, 0.04, 1.2)
        k.box("iron", -5.05 + 0.14 * i, 2.16, z + 0.62, 0.10, 0.04, 0.14)
    # Iron joists of the hall floor and the travelling crane rail.
    for x in (-4.0, -2.0, 0.0, 2.0, 4.0):
        k.box("#5B6A72", x, 0.09, z + 2.94, 0.13, 4.2, 0.20)
    k.box("#5B6A72", -2.0, 0.55, z + 2.70, 6.6, 0.14, 0.22, bevel=0.01)

    # 0. Reverberatory furnace: brick arch bound in iron, stoke-hole roaring, spout running.
    x, y = -3.75, 1.40
    k.box("#A8604A", x, y, z + 0.52, 1.95, 1.05, 1.04, bevel=0.015)
    prof = [(x - 0.97, z + 1.04), (x + 0.97, z + 1.04)] + [(x + 0.97 * math.cos(math.pi * i / 14), z + 1.04 + 0.40 * math.sin(math.pi * i / 14)) for i in range(1, 14)]
    _poly(k, "#96533F", prof, y - 0.50, y + 0.50)
    for dx in (-0.90, -0.30, 0.30, 0.90):
        k.box("iron", x + dx, y - 0.55, z + 0.62, 0.07, 0.06, 1.24)
    for h in (0.28, 0.98):
        k.box("iron", x, y - 0.56, z + h, 1.98, 0.04, 0.05)
    k.furnace_mouth(x - 0.60, y - 0.46, z + 0.02, w=0.36, h=0.50, brick="#96533F")
    _ring(k, "limestone", _face(x + 0.30, y - 0.56, z + 0.62), 0.17, 0.27, 0.06, segs=14, a0=0, a1=math.pi)
    k.box(MOLTEN, x + 0.30, y - 0.55, z + 0.66, 0.33, 0.04, 0.24)
    k.box("#96533F", x + 1.02, y - 0.20, z + 0.34, 0.30, 0.40, 0.68, bevel=0.01)
    k.beam("iron", (x + 1.0, y - 0.24, z + 0.76), (x + 1.42, y - 0.30, z + 0.66), 0.16, 0.05)
    k.beam(MOLTEN, (x + 0.98, y - 0.24, z + 0.80), (x + 1.42, y - 0.30, z + 0.70), 0.09, 0.03)
    k.box("#96533F", x - 0.62, y + 0.38, z + 2.1, 0.62, 0.40, 1.9, bevel=0.012)
    k.worker(x + 0.22, 0.32, z, face=80, pose="push", coat="cream", legs="umber", hat="cap", apron="umber")
    k.beam("iron", (x + 0.32, 0.72, z + 0.95), (x + 0.30, 0.92, z + 0.68), 0.03)

    # 1. The pour: ladle slung from the crane, two men on the bars, the mould buried to its neck.
    x, y = -1.20, 1.10
    k.cyl(SAND_DK, x + 0.10, y, z + 0.10, 0.94, 0.72, 0.20, segs=20)
    k.cyl("iron", x + 0.10, y, z + 0.34, 0.50, 0.46, 0.44, segs=20)
    for h in (0.24, 0.46):
        k.cyl("#5B6A72", x + 0.10, y, z + h, 0.515, 0.50, 0.05, segs=20)
    k.cyl(LOAM, x + 0.10, y, z + 0.60, 0.24, 0.20, 0.12, segs=14)
    k.cyl(MOLTEN, x + 0.10, y, z + 0.665, 0.13, 0.13, 0.02, segs=14)
    m = Matrix.Translation((x - 0.30, y, z + 1.28)) @ Matrix.Rotation(math.radians(38), 4, "Y")
    _turned(k, "#5F5A55", m, [(0.21, -0.26), (0.30, 0.26)], segs=18)
    _ring(k, "iron", m, 0.25, 0.325, 0.06, segs=18, z=0.22)
    _disc(k, MOLTEN, m, 0.262, 0.02, z=0.27, segs=18)
    pts = [(x - 0.02, y, z + 1.32), (x + 0.07, y, z + 1.18), (x + 0.10, y, z + 0.95), (x + 0.10, y, z + 0.66)]
    k.tube(MOLTEN, pts, 0.042, segs=8)
    for dy in (-0.34, 0.34):
        k.beam("iron", (x - 0.30, y + dy, z + 1.28), (x - 0.30, y + dy * 0.5, z + 1.80), 0.04)
    k.beam("iron", (x - 0.30, y - 0.18, z + 1.80), (x - 0.30, y + 0.18, z + 1.80), 0.06)
    k.tube("iron", [(x - 0.30, y, z + 1.80), (x - 0.30, 0.60, z + 2.62)], 0.022, segs=6)
    k.beam("iron", (x - 0.30, y - 0.34, z + 1.28), (x - 0.72, y - 0.44, z + 0.98), 0.035)
    k.worker(x - 1.02, y - 0.42, z, face=10, pose="push", coat="linen", legs="umber", hat="cap", apron="umber")
    k.worker(x + 0.98, y - 0.10, z, face=175, pose="work", coat="madder", legs="charcoal", hat="cap", apron="umber")
    for i in range(14):
        a = i * 2.39
        q = 0.16 + 0.32 * ((i * 7) % 10) / 10
        k.ball(MOLTEN, x + 0.10 + math.cos(a) * q, y - 0.25 + math.sin(a) * 0.2, z + 0.78 + 0.42 * ((i * 3) % 10) / 10, 0.018, detail=1, smooth=False)
    k.smoke(x + 0.42, y + 0.40, z + 0.72, s=0.42, puffs=9, drift=(0.45, 0.2), mat="steam")

    # 7. The charge: copper and tin ingots weighed by the founder.
    x, y = -3.60, -1.0
    for col, (cx, c) in enumerate(((x - 0.70, "copper"), (x + 0.04, "lead"))):
        for row in range(4):
            for i in range(3 if row % 2 == 0 else 2):
                if row % 2 == 0:
                    k.box(c, cx - 0.17 + 0.17 * i, y, z + 0.055 + 0.105 * row, 0.13, 0.46, 0.095, bevel=0.015)
                else:
                    k.box(c, cx, y - 0.12 + 0.24 * i, z + 0.055 + 0.105 * row, 0.50, 0.15, 0.095, bevel=0.015)
        k.box("cream", cx, y - 0.32, z + 0.16, (0.76, 0.56)[col], 0.03, 0.24, bevel=0.006)
        _words(k, "charcoal", _face(cx, y - 0.34, z + 0.16), ("COPPER", "TIN")[col], 0, 0, 0.155 if col == 0 else 0.20)
    k.lathe("iron", x + 0.66, y, z, [(0.20, 0), (0.17, 0.07), (0.05, 0.14), (0.04, 0.86)], segs=10)
    k.beam("brass", (x + 0.28, y, z + 0.92), (x + 1.04, y, z + 0.86), 0.04, 0.06)
    for dx, h in ((-0.36, 0.55), (0.36, 0.49)):
        k.cyl("brass", x + 0.66 + dx, y, z + h, 0.17, 0.12, 0.04, segs=14)
        for a in (0.5, 2.6, 4.7):
            k.beam("iron", (x + 0.66 + dx + math.cos(a) * 0.15, y + math.sin(a) * 0.15, z + h), (x + 0.66 + dx, y, z + 0.90), 0.012)
    k.box("copper", x + 0.30, y, z + 0.61, 0.20, 0.12, 0.08, bevel=0.01)
    k.worker(x + 0.72, y + 0.56, z, face=265, pose="work", coat="charcoal", legs="soot", hat="bowler", apron="tan")

    # 6. The loam mould: strickle board sweeping the bell shape on a brick core.
    x, y = -1.20, -1.0
    k.cyl("iron", x, y, z + 0.05, 0.66, 0.66, 0.09, segs=24)
    for j in range(3):
        for i in range(14):
            a = TAU * (i + 0.5 * (j % 2)) / 14
            k.box((SOOTBRICK, "#A8604A")[(i + j) % 2], x + math.cos(a) * 0.50, y + math.sin(a) * 0.50, z + 0.15 + 0.11 * j, 0.14, 0.205, 0.10, rot=(0, 0, a))
    _turned(k, LOAM, Matrix.Translation((x, y, z + 0.42)), [(0.55, 0), (0.50, 0.05), (0.42, 0.18), (0.36, 0.34), (0.33, 0.46), (0.24, 0.53), (0.05, 0.56)], segs=26)
    k.cyl("iron", x, y, z + 0.62, 0.03, 0.03, 1.20, segs=8)
    mb = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(-24), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    _prism(k, "oak", mb, [(0.04, z + 1.02), (0.70, z + 1.02), (0.74, z + 0.40), (0.57, z + 0.42), (0.52, z + 0.48), (0.44, z + 0.60), (0.38, z + 0.76), (0.35, z + 0.88), (0.26, z + 0.96), (0.04, z + 0.99)], -0.02, 0.02)
    k.box("iron", x, y, z + 1.06, 0.14, 0.14, 0.10)
    k.worker(x + 0.98, y + 0.10, z, face=185, pose="work", coat="slateblue", legs="umber", hat="cap", apron=LOAM)
    k.bucket(x - 0.82, y - 0.30, z, fill=LOAM)

    # 5. A raw bell tipped on baulks, its runners knocked off with hammer and chisel.
    x, y = 1.15, -0.98
    k.box("timber", x - 0.10, y - 0.05, z + 0.08, 1.05, 0.18, 0.16, bevel=0.01)
    k.box("timber", x + 0.15, y + 0.30, z + 0.14, 0.60, 0.18, 0.28, bevel=0.01)
    m = Matrix.Translation((x - 0.28, y - 0.10, z + 0.52)) @ Matrix.Rotation(math.radians(28), 4, "Z") @ Matrix.Rotation(math.radians(76), 4, "Y")
    _turned(k, BRONZE_NEW, m, [(0.48, 0), (0.47, 0.05), (0.41, 0.15), (0.35, 0.30), (0.31, 0.52), (0.28, 0.66), (0.22, 0.75), (0.05, 0.78)], segs=26)
    _ring(k, "#E9C078", m, 0.40, 0.485, 0.04, segs=26)
    _disc(k, "coal", m, 0.40, 0.02, z=-0.012, segs=26)
    for a in (0.4, 2.2, 4.2):
        _lbox(k, BRONZE_NEW, m, math.cos(a) * 0.10, math.sin(a) * 0.10, 0.84, 0.08, 0.08, 0.16)
    for i in range(9):
        k.ball(LOAM, x - 0.80 + 0.21 * i, y - 0.42 + 0.10 * (i % 3), z + 0.05, 0.06 + 0.03 * (i % 3), sz=0.7, detail=1, smooth=False)
    k.worker(x + 0.72, y + 0.28, z, face=200, pose="work", coat="indigo", legs="umber", hat="cap", apron="umber", holds="hammer")

    # Hero: stations 2 and 3, the pendulum swinging in its recess and the weights in their shaft.
    x = AXIS_X - 0.28
    _poly(k, "#3F4A55", _lancet(x, z, 2.10, 2.75, n=10), 2.18, 2.24)
    _lancet_band(k, PALE, x, z, 2.10, 2.75, 0.17, 1.98, 2.24)
    _ring(k, "brass", _face(x, 2.10, z + 3.2), 2.86, 2.95, 0.05, segs=24, a0=math.radians(250), a1=math.radians(290))
    for i in range(13):
        a = math.radians(252 + 3 * i)
        _lbox(k, "charcoal", _face(x, 2.06, z + 3.2), math.cos(a) * 2.905, math.sin(a) * 2.905, 0, 0.09 if i % 3 else 0.17, 0.018, 0.02, a)
    a = math.radians(9)
    top = (x, 1.86, z + 3.3)
    end = (x - math.sin(a) * 2.30, 1.86, z + 3.3 - math.cos(a) * 2.30)
    k.beam("iron", top, end, 0.07)
    for s in (-0.07, 0.07):
        k.beam("brass", (top[0] + s, 1.84, top[2]), (end[0] + s, 1.84, end[2] + 0.25), 0.03)
    m = _face(end[0], 1.80, end[2])
    for r, t in ((0.50, 0.12), (0.44, 0.20), (0.32, 0.28)):
        _disc(k, GILT if t < 0.25 else BRONZE_NEW, m, r, t, segs=36)
    _ring(k, "umber", m, 0.36, 0.38, 0.215, segs=30)
    k.beam("iron", end, (end[0] - math.sin(a) * 0.66, 1.80, end[2] - math.cos(a) * 0.66), 0.05)
    for s in (0.5, 0.72):
        aa = a - math.radians(11 * s)
        c = (x - math.sin(aa) * 2.30, 2.12, z + 3.3 - math.cos(aa) * 2.30)
        _ring(k, "slateblue", _face(*c), 0.47, 0.50, 0.01, segs=30, a0=-1.3, a1=1.3)
    # 2. The adjuster laying pennies on the bob's tray, his table and lamp.
    k.box("mahogany", 1.02, 0.80, z + 0.52, 0.50, 0.34, 0.05)
    for dx in (-0.2, 0.2):
        k.box("mahogany", 1.02 + dx, 0.80, z + 0.26, 0.05, 0.28, 0.52)
    k.box("paper", 1.02, 0.78, z + 0.555, 0.30, 0.22, 0.02)
    for i in range(4):
        k.cyl("copper", 1.20, 0.72, z + 0.56 + 0.026 * i, 0.045, 0.045, 0.022, segs=10)
    k.worker(1.10, 1.22, z, face=20, pose="work", coat="charcoal", legs="soot", hat="topper")
    # 3. Weights: stacked stone rounds and iron cheeses in guides, with a sand box to catch them.
    for i, (wx, h, c, n) in enumerate(((3.78, 0.62, "limestone", 6), (4.46, 1.16, "#5F6B72", 5))):
        for dx in (-0.31, 0.31):
            k.box("timber", wx + dx, 1.92, z + 1.4, 0.07, 0.12, 2.8)
        k.cyl("iron", wx, 1.72, z + 2.0, 0.018, 0.018, 2.2, segs=6)
        for j in range(n):
            k.cyl(c, wx, 1.72, z + h + 0.155 * j, 0.25, 0.25, 0.14, segs=18)
        k.cyl("iron", wx, 1.72, z + h - 0.09, 0.28, 0.28, 0.05, segs=18)
        k.wheel("brass", wx, 1.72, z + h + 0.155 * n + 0.07, 0.13, t=0.05, spokes=5)
        k.box("oak", wx, 1.66, z + 0.14, 0.60, 0.56, 0.28, bevel=0.01)
        k.box(SAND, wx, 1.66, z + 0.285, 0.52, 0.48, 0.02)
    k.worker(3.34, 1.05, z, face=40, pose="reach", coat="tan", legs="umber", hat="cap")
    k.bucket(3.98, 1.05, z, fill="weld")

    # 4. The forge: a clapper drawn out white hot on the anvil.
    x, y = 3.62, -1.0
    k.cyl("timber", x, y, z + 0.17, 0.24, 0.22, 0.34, segs=12)
    k.box("iron", x, y, z + 0.40, 0.30, 0.20, 0.14, bevel=0.01)
    k.box("iron", x, y, z + 0.52, 0.56, 0.24, 0.12, bevel=0.012)
    k.cyl("iron", x - 0.38, y, z + 0.52, 0.02, 0.09, 0.24, segs=10, axis="X")
    k.beam("iron", (x + 0.86, y - 0.02, z + 0.66), (x + 0.22, y - 0.02, z + 0.63), 0.07)
    k.beam(MOLTEN, (x + 0.24, y - 0.02, z + 0.63), (x - 0.10, y - 0.02, z + 0.63), 0.08)
    k.ball(MOLTEN, x - 0.18, y - 0.02, z + 0.65, 0.13, sx=1.2, detail=2)
    k.worker(x + 1.12, y + 0.05, z, face=180, pose="work", coat="umber", legs="soot", hat="cap", apron="tan")
    k.worker(x - 0.72, y + 0.30, z, face=335, pose="reach", coat="linen", legs="umber", hat="none", apron="umber", holds="hammer")
    k.bucket(x + 0.55, y - 0.48, z, fill="water")
    for x in (-3.6, 1.2, 3.6):
        k.cyl("iron", x, -0.45, z + 2.74, 0.012, 0.012, 0.62, segs=6)
        k.cyl("iron", x, -0.45, z + 2.50, 0.12, 0.03, 0.09, segs=8)
        k.cyl("glow", x, -0.45, z + 2.38, 0.075, 0.085, 0.16, segs=8)


def build_district_cutaway(coll) -> None:
    """Build the whole chapter 3 cutaway inside `coll`."""
    k = _ClockKit(coll, "CH03_BigBen", seed=1859)
    _shell(k)
    _roof(k)
    _tower(k)
    _square(k)
    _belfry(k, coords.Z0)
    _hall(k, coords.Z1)
    _foundry(k, coords.Z2)
    k.finish()
