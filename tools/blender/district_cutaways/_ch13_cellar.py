"""Hope Brewery, Z = -6.8: cellars and cooperage.

Back row, left to right: Porter Tun, Lager Vault, Brewery Engine, Cooper's Block.
Front row, left to right: Racking Cocks, Bottling Wheel, Corking Machine, Cask Washer.

Six of the eight have to do with casks or bottles, so each shows them another way: the tun stands and is huge, the
lager casks turn their heads to the viewer between blocks of ice, the cooper's is open like a tulip with a fire in it,
those under the cocks lie in a row, and the one in the washer rolls and steams.

The slab above hides whatever is higher than 3.05 - 0.231 * (y + 2.1) over the floor. The main line shaft of the
building runs along the back wall at y = 1.98, 2.0 over the floor, so nothing here reaches further back at that height.
"""

from __future__ import annotations

import math
from contextlib import contextmanager

from mathutils import Matrix

from district_cutaways import _arch_kit as ak
from district_cutaways.ch11_iron_foundry import CAST, PlateKit

GREEN = "#3E6A54"     # engine paint
BOTTLE = "moss"
PALE = "#B08D60"      # new oak and the heads of casks
STONE = "#8B857A"
STONE_D = "#7B756D"
ICE = "#A9C6CF"
ICE_D = "#8FB2BC"
CORK = "#A8754A"
PI = math.pi


# ---- small helpers -------------------------------------------------------------------------------------------------
@contextmanager
def _moved(k: PlateKit, matrix: Matrix):
    """A kit to build in with its own origin and axes. What it collects goes into `k`, moved by `matrix`."""
    t = PlateKit(k.coll, k.prefix)
    t.rng = k.rng
    yield t
    for (mat, smooth), bm in t._bms.items():
        for v in bm.verts:
            v.co = matrix @ v.co
        ak._merge_bm(k.bm(mat, smooth), bm)


def _at(x, y, z, yaw=0.0, pitch=0.0, roll=0.0) -> Matrix:
    """Place at `(x, y, z)`, turned by `roll` about X, then `pitch` about Y, then `yaw` about Z, in degrees."""
    r = Matrix.Rotation
    return Matrix.Translation((x, y, z)) @ r(math.radians(yaw), 4, "Z") @ r(math.radians(pitch), 4, "Y") @ r(math.radians(roll), 4, "X")


LYING = 90.0  # the pitch that lays a cask along X


def _stave(k: PlateKit, mat, a, prof, wide, t=0.03) -> None:
    """One stave at angle `a` round the Z axis: `prof` is its outer line as `(radius, height)`, `wide` half its width."""
    bm = k.bm(mat)
    ca, sa = math.cos(a), math.sin(a)
    rows = []
    for (r, h), w in zip(prof, wide):
        rows.append([bm.verts.new((ca * q - sa * s, sa * q + ca * s, h)) for q, s in ((r, -w), (r, w), (r - t, w), (r - t, -w))])
    for lo, hi in zip(rows, rows[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])


def _cask(k: PlateKit, m: Matrix, r, length, wood="timber", hoop="iron", head=PALE, segs=16, bilge=0.17, hoops=(0.90, 0.44), chime=0.03) -> None:
    """Closed cask about its own centre with its axis along Z, then moved by `m`. `r` is the radius at the bung."""
    rad = lambda f: r * (1 - bilge * f * f)
    half = length / 2
    with _moved(k, m) as t:
        e = rad(1)
        line = [(e - chime - 0.004, -half + 0.03), (e - chime, -half)]
        line += [(rad(f), f * half) for f in (-1, -0.66, -0.3, 0, 0.3, 0.66, 1)]
        line += [(e - chime, half), (e - chime - 0.004, half - 0.03)]
        t.lathe(wood, 0, 0, 0, line, segs=segs)
        for s in (-1, 1):
            t.cyl(head, 0, 0, s * (half - 0.026), e - chime, e - chime, 0.012, segs=segs)
            for f in hoops:
                w = 0.036 if r < 0.4 else 0.06
                lo, hi = s * f - w / length, s * f + w / length
                # Open rings, for a disc would show in the sunk head
                t.sweep(hoop, 0, 0, s * f * half, [(rad(lo) - 0.015, -w / 2), (rad(lo) + 0.010, -w / 2), (rad(hi) + 0.010, w / 2), (rad(hi) - 0.015, w / 2)], segs=segs)


def _bottle(k: PlateKit, x, y, z, s=1.0, mat=BOTTLE, corked=False) -> None:
    """Beer bottle 0.34 tall."""
    k.lathe(mat, x, y, z, [(0.058 * s, 0), (0.060 * s, 0.19 * s), (0.024 * s, 0.26 * s), (0.021 * s, 0.33 * s), (0.028 * s, 0.335 * s), (0.028 * s, 0.35 * s)], segs=10)
    if corked:
        k.cyl(CORK, x, y, z + 0.372 * s, 0.018 * s, 0.022 * s, 0.05 * s, segs=8)


def _bottle_crate(k: PlateKit, x, y, z, nx=3, ny=2, rot=0.0, corked=True) -> None:
    """Open crate of slats with the bottles standing in it."""
    w, d = nx * 0.15 + 0.05, ny * 0.15 + 0.05
    with _moved(k, _at(x, y, z, yaw=rot)) as t:
        t.box("umber", 0, 0, 0.02, w, d, 0.04)
        for h in (0.07, 0.19):
            for s in (-1, 1):
                t.box("oak", 0, s * d / 2, h, w + 0.04, 0.025, 0.08)
                t.box("oak", s * w / 2, 0, h, 0.025, d, 0.08)
        for sx in (-1, 1):
            for sy in (-1, 1):
                t.box("timber", sx * (w / 2 - 0.02), sy * (d / 2 - 0.02), 0.13, 0.05, 0.05, 0.26)
        for i in range(nx):
            for j in range(ny):
                _bottle(t, (i - (nx - 1) / 2) * 0.15, (j - (ny - 1) / 2) * 0.15, 0.04, corked=corked)


def _rat(k: PlateKit, x, y, z, face, s=1.0) -> None:
    with _moved(k, _at(x, y, z, yaw=face) @ Matrix.Scale(s, 4)) as t:
        t.ball("umber", -0.02, 0, 0.062, 0.060, sx=1.65, sy=0.95, sz=1.0)
        t.ball("umber", 0.105, 0, 0.066, 0.040, sx=1.45, sy=0.9, sz=0.95)
        t.ball("rose", 0.165, 0, 0.062, 0.012, detail=1)
        for side in (-1, 1):
            t.ball("rose", 0.085, side * 0.030, 0.105, 0.020, sx=0.5, detail=1)
            t.ball("rose", 0.06, side * 0.045, 0.012, 0.016, sx=1.5, sz=0.7, detail=1)
        t.tube("rose", [(-0.10, 0, 0.05), (-0.17, 0.02, 0.018), (-0.24, 0.05, 0.014), (-0.30, 0.03, 0.014), (-0.35, -0.01, 0.02)], 0.010, segs=6)


def _flame(k: PlateKit, x, y, z, r, h) -> None:
    k.lathe("hot", x, y, z, [(r * 0.55, 0), (r, h * 0.22), (r * 0.72, h * 0.52), (r * 0.22, h * 0.84), (0.004, h)], segs=8)


# ---- back row ------------------------------------------------------------------------------------------------------
def _porter_tun(k: PlateKit, z) -> None:
    """Upright cask 2.15 tall, as much as the slab above leaves in sight, that a cellarman climbs to dip."""
    x, y, base = -3.62, 1.06, 0.17
    top, r = 1.98, 0.88
    for a in range(-170, 180, 40):  # stone blocks under the chime
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.box("limestone" if a % 80 else STONE, x + c * 0.66, y + s * 0.66, z + base / 2, 0.30, 0.34, base, bevel=0.02, rot=(0, 0, math.radians(a)))
    rad = lambda f: r * (1 - 0.13 * (2 * f - 1) ** 2 + 0.03 * (0.5 - f))
    fs = (0, 0.12, 0.28, 0.5, 0.72, 0.88, 1.0)
    n = 24
    with _moved(k, _at(x, y, z + base)) as t:
        prof = [(rad(f), f * top) for f in fs]
        wide = [q * math.tan(PI / n) - 0.004 for q, _ in prof]
        for i in range(n):
            _stave(t, "umber" if i % 3 else "#7B5236", 2 * PI * (i + 0.5) / n, prof, wide, t=0.05)
        t.cyl("coal", 0, 0, top * 0.5 - 0.02, rad(0) - 0.06, rad(1) - 0.05, top - 0.12, segs=n)
        t.cyl("oak", 0, 0, top - 0.05, rad(1) - 0.05, rad(1) - 0.05, 0.02, segs=n)
        for f in (0.045, 0.15, 0.29, 0.70, 0.83, 0.95):
            w = 0.075
            t.cyl("iron", 0, 0, f * top, rad(f - w / top / 2) + 0.024, rad(f + w / top / 2) + 0.024, w, segs=n)
    # Its name goes round the belly
    for ch, a in zip("PORTER", (230, 246, 262, 275, 287, 299.5)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.text(ch, x + c * (r + 0.006), y + s * (r + 0.006), z + base + top * 0.545, size=0.35, mat="cream", face=a)
    # Tap low at the front, with a wooden key
    a = math.radians(249)
    tx, ty = x + math.cos(a) * 0.84, y + math.sin(a) * 0.84
    k.cyl("brass", tx, ty - 0.02, z + 0.62, 0.075, 0.075, 0.06, segs=12, axis="Y")
    k.cyl("brass", tx, ty - 0.14, z + 0.62, 0.042, 0.042, 0.24, segs=10, axis="Y")
    k.lathe("brass", tx, ty - 0.22, z + 0.52, [(0.03, 0), (0.05, 0.06), (0.055, 0.15), (0.03, 0.18)], segs=10)
    k.beam("crimson", (tx - 0.10, ty - 0.22, z + 0.75), (tx + 0.10, ty - 0.22, z + 0.75), 0.04)
    k.cyl("brass", tx, ty - 0.22, z + 0.72, 0.016, 0.016, 0.08, segs=8)
    # The wort main of the building comes down behind it, at x = -4.62, to 1.45 over the floor
    k.tube("copper", [(-4.62, 2.02, z + 1.47), (-4.62, 2.02, z + 1.30), (x - 0.61, y + 0.60, z + 1.30)], 0.065, segs=10)
    k.tube("brass", [(x - 0.66, y + 0.65, z + 1.30), (x - 0.62, y + 0.61, z + 1.30)], 0.10, segs=12, joints=False)
    # Ladder up to the rim, and the cellarman on it
    lx = x + 0.80
    foot, head = (lx, 0.04, z), (lx, 0.56, z + 2.34)
    k.ladder(foot, head, w=0.32, rungs=9, mat=PALE)
    k.worker(lx, 0.04 + 0.52 * 3 / 9 - 0.10, z + 2.34 * 3 / 9 + 0.03, face=90, pose="reach", coat="madder", hat="cap")


def _lager_vault(k: PlateKit, z) -> None:
    """Arched stone niche with casks bedded on ice, icicles at its crown."""
    x, y0, y1, w, r = -1.2, 1.22, 1.86, 0.86, 0.63
    spring, sill, top = 1.12, 0.30, 2.06
    arch = [(x + math.cos(PI * (1 - i / 18)) * r, z + spring + math.sin(PI * (1 - i / 18)) * r) for i in range(19)]
    front = [(x - w, z), (x - r, z)] + arch + [(x + r, z), (x + w, z), (x + w, z + top), (x - w, z + top)]
    k.prism(STONE, front, y0, y1)
    k.box("#3B4147", x, y1 - 0.02, z + 0.95, 2 * r + 0.02, 0.04, 1.75)
    k.box(STONE_D, x, (y0 + y1) / 2, z + sill / 2, 2 * r, y1 - y0 - 0.02, sill)
    # Ashlar on the piers, voussoirs round the arch, a cornice on top
    for s in (-1, 1):
        for i in range(4):
            wide = 0.30 if i % 2 else 0.24
            k.box("limestone", x + s * (w - wide / 2 + 0.02), y0 - 0.02, z + 0.14 + i * 0.28, wide, 0.10, 0.262, bevel=0.018)
    n = 11
    for i in range(n):
        a0, a1 = PI * i / n + 0.012, PI * (i + 1) / n - 0.012
        key = i == n // 2
        r0, r1, dy = r - 0.015, r + (0.25 if key else 0.17), 0.10 if key else 0.06
        pts = [(x + math.cos(a) * q, z + spring + math.sin(a) * q) for q, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))]
        k.prism("limestone" if i % 2 else "#D3CAB5", pts, y0 - dy, y0 + 0.02)
    k.box("limestone", x, (y0 + y1) / 2 - 0.05, z + top + 0.04, 2 * w + 0.12, y1 - y0 + 0.06, 0.09, bevel=0.015)
    # Ice below, casks with their heads to the front, ice between and above
    cy = 1.50
    for i in range(3):
        k.box(ICE if i % 2 else ICE_D, x - 0.41 + i * 0.41, cy - 0.04, z + sill + 0.12, 0.385, 0.42, 0.24, bevel=0.03)
    for i in range(3):
        _cask(k, _at(x - 0.40 + i * 0.40, cy, z + sill + 0.24 + 0.195) @ _at(0, 0, 0, roll=90), 0.195, 0.46, segs=14, wood="timber", hoop="iron")
    for i in range(2):
        _cask(k, _at(x - 0.20 + i * 0.40, cy, z + sill + 0.24 + 0.54) @ _at(0, 0, 0, roll=90), 0.195, 0.46, segs=14, wood="timber", hoop="iron")
    for dx, h in ((-0.40, 0.195), (0.0, 0.195), (0.40, 0.195), (-0.20, 0.54), (0.20, 0.54)):
        k.text("XX", x + dx, cy - 0.215, z + sill + 0.24 + h, size=0.17, mat="charcoal")
    k.box(ICE, x, cy, z + sill + 0.24 + 0.86, 0.36, 0.34, 0.26, bevel=0.03, rot=(0, 0, 0.10))
    for s in (-1, 1):
        k.box(ICE_D, x + s * 0.49, cy + 0.04, z + sill + 0.24 + 0.47, 0.17, 0.30, 0.19, bevel=0.025, rot=(0, 0.12 * s, 0))
    for i, dx in enumerate((-0.44, -0.33, -0.24, -0.13, 0.12, 0.22, 0.34, 0.45)):
        zt = z + spring + math.sqrt(r * r - dx * dx) + 0.01
        long = (0.16, 0.26, 0.14, 0.20, 0.17, 0.27, 0.15, 0.20)[i]
        k.cyl(ICE, x + dx, y0 + 0.02, zt - long / 2, 0.004, 0.030, long, segs=7)
    # Iceman: a block hangs in his tongs
    ix, iy = -2.50, 0.60
    k.worker(ix, iy, z, face=8, pose="work", coat="slateblue", hat="bowler", apron="umber")
    bx, by = ix + 0.40, iy + 0.05
    k.box(ICE, bx, by, z + 0.56, 0.28, 0.26, 0.28, bevel=0.03)
    for s in (-1, 1):
        k.beam("iron", (bx + s * 0.03, by, z + 0.86), (bx + s * 0.18, by, z + 0.74), 0.028)
        k.beam("iron", (bx + s * 0.18, by, z + 0.75), (bx + s * 0.13, by, z + 0.58), 0.028)


def _engine(k: PlateKit, z) -> None:
    """Beam engine: cylinder left, fly wheel right, an upright shaft with bevel wheels up to the line shaft."""
    y, base = 1.12, 0.22
    cx, ex, wx, rock = 1.05, 0.33, 1.74, 1.98
    k.box("sandstone", 1.20, 1.28, z + base / 2, 2.20, 1.05, base, bevel=0.02)
    k.box("iron", 1.05, y, z + base + 0.03, 1.80, 0.46, 0.06, bevel=0.01)
    # Column with its entablature
    k.lathe(GREEN, cx, y, z + base, [(0.19, 0), (0.19, 0.10), (0.12, 0.16), (0.10, 0.24), (0.085, 1.42), (0.13, 1.48), (0.15, 1.56)], segs=14)
    k.box(GREEN, cx, y, z + base + 1.60, 0.36, 0.44, 0.09, bevel=0.01)
    for s in (-1, 1):
        k.box("brass", cx, y + s * 0.15, z + rock - 0.05, 0.17, 0.09, 0.19, bevel=0.015)
    k.cyl("iron", cx, y, z + rock, 0.045, 0.045, 0.46, segs=12, axis="Y")
    # The beam, its right end up
    t = math.radians(9)
    ct, st = math.cos(t), math.sin(t)
    on = lambda u, v: (cx + u * ct - v * st, z + rock + u * st + v * ct)
    half = [(-0.80, 0.045), (-0.55, 0.085), (0, 0.145), (0.55, 0.085), (0.80, 0.045)]
    k.prism(GREEN, [on(u, v) for u, v in half] + [on(u, -v) for u, v in half[::-1]], y - 0.045, y + 0.045)
    for (ua, va), (ub, vb) in zip(half, half[1:]):
        for s in (-1, 1):
            a, b = on(ua, s * va), on(ub, s * vb)
            k.beam(GREEN, (a[0], y, a[1]), (b[0], y, b[1]), 0.035, 0.15)
    k.cyl("brass", cx, y - 0.10, z + rock, 0.085, 0.085, 0.10, segs=14, axis="Y")
    left, right = on(-0.73, 0), on(0.73, 0)
    for p in (left, right):
        k.cyl("brass", p[0], y, p[1], 0.045, 0.045, 0.24, segs=10, axis="Y")
    # Cylinder, lagged and banded
    k.cyl(GREEN, ex, y, z + base + 0.50, 0.20, 0.20, 0.88, segs=18)
    for h in (0.09, 0.36, 0.64, 0.92):
        k.cyl("brass", ex, y, z + base + h, 0.215, 0.215, 0.05, segs=18)
    k.cyl("iron", ex, y, z + base + 0.98, 0.235, 0.235, 0.05, segs=18)
    k.lathe("brass", ex, y, z + base + 1.00, [(0.08, 0), (0.05, 0.05), (0.04, 0.10)], segs=10)
    k.cyl("limestone", ex, y, (z + base + 1.05 + left[1]) / 2, 0.026, 0.026, left[1] - z - base - 1.05, segs=8)
    k.beam("iron", (ex, y - 0.06, left[1]), (ex + 0.30, y - 0.06, left[1] - 0.18), 0.03)
    k.beam("iron", (ex + 0.30, y - 0.06, left[1] - 0.18), (on(-0.42, 0)[0], y - 0.06, on(-0.42, 0)[1]), 0.03)
    # Steam pipe down into the floor and the governor
    k.tube("copper", [(ex - 0.20, y + 0.05, z + base + 0.80), (ex - 0.36, y + 0.05, z + base + 0.80), (ex - 0.36, y + 0.05, z)], 0.05, segs=10)
    gx, gy = 0.70, 0.90
    k.lathe("iron", gx, gy, z + base, [(0.09, 0), (0.05, 0.08), (0.03, 0.16), (0.022, 1.20)], segs=10)
    for s in (-1, 1):
        k.beam("brass", (gx, gy, z + base + 1.20), (gx + s * 0.15, gy, z + base + 0.98), 0.024)
        k.beam("brass", (gx + s * 0.13, gy, z + base + 1.00), (gx, gy, z + base + 0.84), 0.020)
        k.ball("brass", gx + s * 0.16, gy, z + base + 0.96, 0.062)
    k.ball("brass", gx, gy, z + base + 1.23, 0.035)
    # Fly wheel, crank and connecting rod
    wy, wz, wr = 1.52, z + 0.96, 0.64
    k.wheel(CAST, wx, wy, wz, wr, t=0.12, spokes=6)
    k.cyl("iron", wx, 1.46, wz, 0.055, 0.055, 0.98, segs=12, axis="Y")
    k.prism(GREEN, [(wx - 0.24, z + base), (wx + 0.24, z + base), (wx + 0.10, wz + 0.04), (wx - 0.10, wz + 0.04)], 1.24, 1.36)
    k.cyl("brass", wx, 1.22, wz, 0.10, 0.10, 0.06, segs=12, axis="Y")
    a = math.radians(62)
    px, pz = wx + math.cos(a) * 0.21, wz + math.sin(a) * 0.21
    k.beam("iron", (wx - math.cos(a) * 0.07, y + 0.05, wz - math.sin(a) * 0.07), (px + math.cos(a) * 0.04, y + 0.05, pz + math.sin(a) * 0.04), 0.13, 0.07)
    k.cyl("brass", px, y - 0.02, pz, 0.055, 0.055, 0.14, segs=10, axis="Y")
    mid = ((px + right[0]) / 2, (pz + right[1]) / 2)
    for p in ((px, pz), right):
        dx, dz = mid[0] - p[0], mid[1] - p[1]
        q = math.hypot(dx, dz)
        nx, nz = -dz / q, dx / q
        k.prism("limestone", [(p[0] + nx * 0.024, p[1] + nz * 0.024), (mid[0] + nx * 0.048, mid[1] + nz * 0.048), (mid[0] - nx * 0.048, mid[1] - nz * 0.048), (p[0] - nx * 0.024, p[1] - nz * 0.024)], y - 0.06, y - 0.01)
    # Bevel wheels and the upright shaft behind the fly wheel
    uy = 1.98
    k.cyl("brass", wx, uy - 0.10, wz, 0.16, 0.10, 0.07, segs=16, axis="Y")
    k.cyl("iron", wx, uy, z + 1.35, 0.035, 0.035, 0.95, segs=10)
    k.gear("brass", wx, uy, z + 1.81, 0.14, 0.05, teeth=12, spokes=4, axis="Z")
    k.gear("brass", wx + 0.17, uy, z + 2.0, 0.15, 0.05, teeth=12, spokes=4, axis="X")
    # Engineman with his oil can
    ox, oy = 2.32, 0.78
    k.worker(ox, oy, z, face=172, pose="work", coat="indigo", hat="cap")
    hx, hy = ox - 0.40, oy + 0.05
    k.lathe("copper", hx, hy, z + 0.83, [(0.065, 0), (0.065, 0.07), (0.02, 0.13)], segs=10)
    k.tube("copper", [(hx, hy, z + 0.95), (hx - 0.09, hy + 0.05, z + 1.01), (hx - 0.18, hy + 0.11, z + 0.98)], 0.012, segs=6)


def _coopers_block(k: PlateKit, z) -> None:
    """Cask raised in its hoops, the staves still open like a tulip round the cresset fire; block, adze and hoops."""
    x, y, up = 3.60, 1.05, 0.24
    k.cyl("redbrick", x, y, z + up / 2, 0.58, 0.56, up, segs=16)
    n = 17
    prof = [(0.36, 0), (0.42, 0.22), (0.45, 0.46), (0.47, 0.66), (0.52, 0.86), (0.60, 1.05), (0.71, 1.24)]
    wide = [0.062, 0.071, 0.078, 0.080, 0.078, 0.073, 0.066]
    with _moved(k, _at(x, y, z + up)) as t:
        for i in range(n):
            _stave(t, PALE if i % 2 else "#D3BD93", 2 * PI * (i + 0.5) / n, prof, wide, t=0.03)
        for h, r in ((0.10, 0.392), (0.36, 0.440), (0.64, 0.472)):
            t.cyl("iron", 0, 0, h, r + 0.004, r + 0.014, 0.06, segs=n)
        t.cyl("coal", 0, 0, 0.70, 0.40, 0.42, 0.04, segs=n)
        t.cyl("ember", 0, 0, 0.80, 0.30, 0.36, 0.14, segs=12)
        for dx, dy, r, h in ((0, 0.05, 0.22, 0.86), (-0.20, -0.06, 0.15, 0.58), (0.19, -0.04, 0.16, 0.66), (0.03, -0.20, 0.13, 0.50)):
            _flame(t, dx, dy, 0.80, r, h)
        t.lathe("whitehot", 0.02, -0.12, 0.82, [(0.10, 0), (0.13, 0.12), (0.05, 0.34), (0.004, 0.48)], segs=7)
        for s in range(9):  # sparks
            a, q = t.rng.uniform(0, 2 * PI), t.rng.uniform(0.10, 0.45)
            t.ball("whitehot", math.cos(a) * q, math.sin(a) * q * 0.5, 1.45 + t.rng.uniform(0, 0.35), 0.014, detail=1, smooth=False)
    k.light(x, y - 0.75, z + 1.15, 22)
    # Cooper driving a hoop down with hammer and drift
    k.worker(4.42, 0.46, z, face=142, pose="work", coat="weld", hat="cap", apron="tan", holds="hammer")
    # The block with adze and axe
    bx, by = 2.76, 0.42
    k.cyl("umber", bx, by, z + 0.25, 0.22, 0.19, 0.50, segs=11)
    k.cyl(PALE, bx, by, z + 0.505, 0.175, 0.175, 0.012, segs=11)
    k.beam("timber", (bx + 0.02, by, z + 0.60), (bx - 0.20, by - 0.04, z + 1.00), 0.036)
    k.prism("iron", [(bx + 0.14, z + 0.50), (bx + 0.08, z + 0.50), (bx - 0.03, z + 0.62), (bx + 0.03, z + 0.68)], by - 0.07, by + 0.07)
    # Rack of finished hoops and new staves behind it
    ry = 1.80
    for px in (2.72, 4.58):
        k.box("umber", px, ry, z + 0.90, 0.07, 0.07, 1.80)
        k.box("umber", px, ry, z + 0.03, 0.10, 0.34, 0.06)
    k.box("umber", 3.65, ry, z + 1.80, 2.02, 0.07, 0.07)
    for i, (hx, r) in enumerate(((2.99, 0.20), (3.11, 0.15), (4.13, 0.17), (4.31, 0.23), (4.37, 0.14))):
        k.ring("slateblue" if i % 2 else "iron", hx, ry - 0.07 - 0.03 * (i % 2), z + 1.76 - r, r, 0.017, segs=18)
    for i in range(5):
        k.box(PALE if i % 2 else "timber", 4.72 + i * 0.105, 1.77 + 0.012 * (i % 3), z + 0.60 + 0.02 * (i % 3), 0.09, 0.035, 1.20 + 0.04 * (i % 3), rot=(math.radians(-13), 0, 0))


# ---- front row -----------------------------------------------------------------------------------------------------
def _racking_cocks(k: PlateKit, z) -> None:
    """Three casks in a row on the stillage, a brass cock over each bung hole, one running."""
    x, y = -3.60, -0.95
    for dy in (-0.15, 0.15):
        k.box("oak", x, y + dy, z + 0.21, 1.92, 0.09, 0.10)
    for dx in (-0.80, 0.0, 0.80):
        k.box("timber", x + dx, y, z + 0.08, 0.12, 0.52, 0.16)
    zc = z + 0.26 + 0.18
    for i in range(3):
        cx = x - 0.63 + i * 0.63
        _cask(k, _at(cx, y, zc, pitch=LYING), 0.225, 0.58, segs=16, wood="timber")
        k.lathe("brass", cx, y, zc + 0.215, [(0.03, 0), (0.035, 0.02), (0.075, 0.075), (0.080, 0.08)], segs=10)
    # Main on two stands
    zm = z + 1.24
    k.tube("copper", [(x - 1.0, y, zm), (x + 0.99, y, zm), (x + 0.99, y, z)], 0.055, segs=12)
    k.lathe("iron", x - 0.99, y, z, [(0.11, 0), (0.11, 0.04), (0.035, 0.10), (0.03, 1.16), (0.07, 1.18), (0.07, 1.30), (0.03, 1.32), (0.045, 1.36), (0.01, 1.40)], segs=10)
    for h in (0.03, 0.62):
        k.cyl("brass", x + 0.99, y, z + h, 0.095, 0.095, 0.05, segs=12)
    for i in range(3):
        cx = x - 0.63 + i * 0.63
        k.cyl("brass", cx, y, zm, 0.080, 0.080, 0.15, segs=12, axis="X")
        k.lathe("brass", cx, y, z + 0.93, [(0.026, 0), (0.030, 0.05), (0.062, 0.09), (0.066, 0.19), (0.036, 0.23), (0.036, 0.27)], segs=12)
        lean = 0.12 if i == 1 else 0.0
        k.cyl("brass", cx, y - 0.10, z + 1.07, 0.020, 0.020, 0.14, segs=8, axis="Y")
        if lean:  # open: the key lies level and the beer runs
            k.beam("crimson", (cx - 0.02, y - 0.17, z + 1.07), (cx + 0.22, y - 0.17, z + 1.07), 0.050, 0.04)
        else:
            k.beam("crimson", (cx, y - 0.17, z + 0.93), (cx, y - 0.17, z + 1.17), 0.050, 0.04)
        if lean:
            k.cyl("ember", cx, y, z + 0.83, 0.028, 0.024, 0.22, segs=8)
    # Taster in his good coat, holding a glass up to the lantern: a porter's stance without his load
    tx, ty, face = -4.95, -0.56, 300
    with _moved(k, Matrix.Identity(4)) as t:
        t.worker(tx, ty, z, face=face, pose="carry", coat="plum", hat="topper")
        t._bms.pop(("rope", True)).free()
    a = math.radians(face)
    gx, gy = tx + math.cos(a) * 0.12 - math.sin(a) * 0.20, ty + math.sin(a) * 0.12 + math.cos(a) * 0.20
    k.lathe("ember", gx, gy, z + 1.20, [(0.040, 0), (0.058, 0.16)], segs=10)
    k.cyl("cream", gx, gy, z + 1.38, 0.060, 0.063, 0.045, segs=10)


def _bottling_wheel(k: PlateKit, z) -> None:
    """Round table of bottles turning under a brass tank with a ring of spouts."""
    x, y, r, n = -1.20, -0.98, 0.60, 14
    k.lathe("iron", x, y, z, [(0.42, 0), (0.42, 0.05), (0.20, 0.12), (0.14, 0.22), (0.24, 0.30)], segs=16)
    k.gear("brass", x, y, z + 0.32, r + 0.04, 0.06, teeth=30, spokes=6, axis="Z")
    k.cyl("oak", x, y, z + 0.385, r + 0.09, r + 0.09, 0.05, segs=28)
    k.cyl("brass", x, y, z + 0.72, 0.07, 0.07, 0.62, segs=12)
    # Tank with a domed lid
    k.lathe("copper", x, y, z + 0.92, [(0.20, 0), (0.29, 0.05), (0.29, 0.22), (0.24, 0.29), (0.12, 0.345), (0.05, 0.36)], segs=20)
    for h in (0.07, 0.20):
        k.cyl("brass", x, y, z + 0.92 + h, 0.300, 0.300, 0.035, segs=20)
    k.ball("brass", x, y, z + 1.305, 0.04)
    for i in range(n):
        a = 2 * PI * (i + 0.5) / n
        c, s = math.cos(a), math.sin(a)
        _bottle(k, x + c * r, y + s * r, z + 0.41)
        k.tube("brass", [(x + c * 0.27, y + s * 0.27, z + 0.99), (x + c * 0.46, y + s * 0.46, z + 1.01), (x + c * 0.58, y + s * 0.58, z + 0.94), (x + c * 0.60, y + s * 0.60, z + 0.77)], 0.017, segs=6)
    # Woman feeding it, crates of empties and of full ones
    k.worker(-0.32, -0.62, z, face=196, pose="work", coat="teal", skirt=True, hat="bonnet", apron="cream")
    _bottle(k, -0.70, -0.72, z + 0.80)
    _bottle_crate(k, -0.18, -1.42, z, nx=3, ny=2, rot=-6, corked=False)


def _corking_machine(k: PlateKit, z) -> None:
    """Iron frame like a gallows: the long lever drives a cork into the bottle below."""
    x, y = 1.22, -0.95
    k.box("iron", x + 0.02, y, z + 0.03, 0.80, 0.52, 0.06, bevel=0.01)
    frame = [(0.20, 0.06), (0.40, 0.06), (0.33, 0.20), (0.31, 1.00), (0.24, 1.17), (0.08, 1.24), (-0.20, 1.24), (-0.20, 1.10), (0.04, 1.09), (0.16, 0.98), (0.19, 0.20)]
    k.prism("crimson", [(x + a, z + b) for a, b in frame], y - 0.06, y + 0.06)
    # Lever with its ball, lifted, on a pivot at the back of the frame
    k.cyl("brass", x + 0.20, y, z + 1.27, 0.05, 0.05, 0.22, segs=12, axis="Y")
    k.beam("iron", (x + 0.36, y, z + 1.22), (x - 0.60, y, z + 1.42), 0.055, 0.045)
    k.ball("iron", x + 0.40, y, z + 1.21, 0.085)
    k.ball("crimson", x - 0.63, y, z + 1.425, 0.045)
    # Plunger, cone and the bottle on its spring stand
    px = x - 0.14
    k.cyl("brass", px, y, z + 1.22, 0.030, 0.030, 0.26, segs=10)
    k.lathe("brass", px, y, z + 0.86, [(0.045, 0), (0.05, 0.06), (0.09, 0.14)], segs=12)
    k.beam("iron", (px, y, z + 0.93), (x + 0.24, y, z + 0.93), 0.05, 0.04)
    k.cyl(CORK, px, y, z + 1.035, 0.036, 0.042, 0.10, segs=10)
    _bottle(k, px, y, z + 0.44, s=1.18)
    k.cyl("brass", px, y, z + 0.42, 0.11, 0.11, 0.04, segs=14)
    k.cyl("iron", px, y, z + 0.23, 0.030, 0.030, 0.36, segs=8)
    for i in range(6):
        k.ring("iron", px, y, z + 0.12 + i * 0.045, 0.06, 0.011, axis="Z", segs=10)
    k.worker(0.42, -0.86, z, face=356, pose="reach", coat="rose", hat="cap", apron="umber")
    # Basket heaped with corks
    bx, by = 1.92, -1.02
    k.lathe("rope", bx, by, z, [(0.18, 0), (0.25, 0.30), (0.27, 0.32), (0.25, 0.34)], segs=16)
    for h, q in ((0.10, 0.208), (0.20, 0.232)):
        k.cyl("tan", bx, by, z + h, q, q + 0.006, 0.03, segs=16)
    for i in range(34):
        a, q = k.rng.uniform(0, 2 * PI), 0.20 * k.rng.random() ** 0.5
        with _moved(k, _at(bx + math.cos(a) * q, by + math.sin(a) * q, z + 0.35 + (0.2 - q) * 0.55, yaw=k.rng.uniform(0, 360), pitch=k.rng.uniform(20, 160))) as t:
            t.cyl(CORK, 0, 0, 0, 0.030, 0.034, 0.085, segs=8)
    _bottle_crate(k, 0.66, -1.50, z, nx=2, ny=2, rot=5)
    for cx, cy, a in ((1.60, -1.45, 20), (1.74, -1.62, 100), (2.10, -1.50, 60), (0.98, -1.55, 150)):
        with _moved(k, _at(cx, cy, z + 0.034, yaw=a, pitch=90)) as t:
            t.cyl(CORK, 0, 0, 0, 0.030, 0.034, 0.085, segs=8)


def _cask_washer(k: PlateKit, z) -> None:
    """A cask rolls on iron wheels over a trough, chains and hot water inside it, turned by a hand wheel."""
    x, y = 3.60, -0.95
    k.box("slateblue", x, y, z + 0.09, 1.44, 0.84, 0.18, bevel=0.015)
    k.box("water", x, y, z + 0.182, 1.32, 0.72, 0.012)
    for dx in (-0.55, 0.55):
        for s in (-1, 1):
            k.beam("iron", (x + dx, y + s * 0.36, z + 0.16), (x + dx, y + s * 0.20, z + 0.33), 0.06)
        k.beam("iron", (x + dx, y - 0.22, z + 0.31), (x + dx, y + 0.22, z + 0.31), 0.05)
    r, zc = 0.30, z + 0.31 + 0.325
    for s in (-1, 1):
        k.cyl("iron", x + 0.06, y + s * 0.20, z + 0.31, 0.028, 0.028, 1.56, segs=8, axis="X")
        for dx in (-0.36, 0.36):
            k.cyl("brass", x + dx, y + s * 0.20, z + 0.31, 0.10, 0.10, 0.07, segs=14, axis="X")
    _cask(k, _at(x, y, zc, pitch=LYING), r, 0.98, segs=18, wood="chestnut", hoops=(0.92, 0.70, 0.26))
    # Open bung, water spurting out of it, the end of the chain
    a = math.radians(38)
    bx, by, bz = x + 0.0, y - math.cos(a) * r, zc + math.sin(a) * r
    with _moved(k, _at(bx, by, bz, roll=90 - 38)) as t:
        t.cyl("coal", 0, 0, 0.004, 0.060, 0.060, 0.03, segs=12)
    k.tube("water", [(bx, by, bz), (bx - 0.02, by - 0.07, bz + 0.05), (bx - 0.05, by - 0.12, bz + 0.03), (bx - 0.08, by - 0.16, bz - 0.06), (bx - 0.10, by - 0.18, bz - 0.20), (bx - 0.11, by - 0.19, z + 0.18)], 0.036, segs=8)
    for i in range(9):
        k.ball("water", bx - 0.11 + k.rng.uniform(-0.17, 0.17), by - 0.14 + k.rng.uniform(-0.03, 0.06), z + 0.20 + k.rng.uniform(0, 0.12), k.rng.uniform(0.014, 0.028), detail=1)
    for i in range(7):
        k.ring("iron", bx + 0.10, by - 0.035 - 0.004 * i, bz + 0.01 - i * 0.058, 0.032, 0.010, axis="X" if i % 2 else "Y", segs=8, sz=1.25)
    k.smoke(x - 0.50, y + 0.05, zc + 0.20, s=0.21, puffs=8, drift=(-0.45, 0.1), mat="steam")
    # Hot water pipe with its valve
    wx = x - 0.80
    k.tube("copper", [(wx, y + 0.30, z), (wx, y + 0.30, zc + 0.02), (wx, y, zc + 0.02), (x - 0.49, y, zc + 0.02)], 0.040, segs=10)
    k.ring("crimson", wx, y + 0.20, z + 0.44, 0.12, 0.020, segs=14)
    for i in range(3):
        c, q = math.cos(PI * i / 3) * 0.12, math.sin(PI * i / 3) * 0.12
        k.beam("crimson", (wx - c, y + 0.20, z + 0.44 - q), (wx + c, y + 0.20, z + 0.44 + q), 0.024)
    k.cyl("brass", wx, y + 0.22, z + 0.44, 0.032, 0.032, 0.12, segs=8, axis="Y")
    # Hand wheel geared to the front roller, and the man who turns it
    hx, hz = x + 0.97, z + 0.52
    k.cyl("brass", x + 0.80, y - 0.20, z + 0.31, 0.12, 0.07, 0.06, segs=12, axis="X")
    k.box("iron", hx, y - 0.14, z + 0.25, 0.10, 0.10, 0.50)
    k.box("iron", hx, y - 0.14, z + 0.02, 0.26, 0.26, 0.04)
    k.wheel("crimson", hx, y - 0.24, hz, 0.29, t=0.05, spokes=5)
    k.cyl("brass", hx, y - 0.24, hz, 0.055, 0.055, 0.14, segs=10, axis="Y")
    k.cyl("oak", hx + 0.07, y - 0.16, hz + 0.26, 0.026, 0.026, 0.22, segs=8, axis="Y")
    k.worker(5.00, -0.90, z, face=188, pose="work", coat="linen", hat="cap", apron="umber")


# ---- what lies about -----------------------------------------------------------------------------------------------
def _odds(k: PlateKit, z) -> None:
    # A keg on end with a lantern on it, by the lift
    k.barrel(-4.86, -1.50, z, s=0.9)
    lz = z + 0.50
    k.cyl("iron", -4.86, -1.50, lz + 0.02, 0.075, 0.075, 0.04, segs=8)
    k.cyl("glow", -4.86, -1.50, lz + 0.12, 0.055, 0.055, 0.16, segs=8)
    k.cyl("iron", -4.86, -1.50, lz + 0.22, 0.085, 0.03, 0.06, segs=8)
    k.ring("iron", -4.86, -1.50, lz + 0.29, 0.045, 0.009, segs=10)
    # Spare hoops and staves in front of the washer
    for i, r in enumerate((0.20, 0.165, 0.13)):
        k.ring("iron", 2.62, -1.60, z + 0.018 + i * 0.03, r, 0.016, axis="Z", segs=18)
    for i in range(4):
        k.box(PALE if i % 2 else "timber", 4.35 + 0.02 * i, -1.68, z + 0.016 + i * 0.03, 0.72, 0.09, 0.026, rot=(0, 0, 0.10 - 0.09 * i))
    # Rats: one at spilt grain, one after the corks, one under the casks
    k.lathe("weld", -2.62, -1.62, z, [(0.15, 0), (0.08, 0.035), (0.01, 0.06)], segs=11)
    _rat(k, -2.36, -1.62, z, 184, s=1.15)
    _rat(k, 2.05, -1.64, z, 172, s=1.1)
    _rat(k, -3.62, -1.66, z, 20, s=1.0)


def build(k: PlateKit, z: float) -> None:
    """Put the eight machines and their people on level `z`."""
    _porter_tun(k, z)
    _lager_vault(k, z)
    _engine(k, z)
    _coopers_block(k, z)
    _racking_cocks(k, z)
    _bottling_wheel(k, z)
    _corking_machine(k, z)
    _cask_washer(k, z)
    _odds(k, z)
