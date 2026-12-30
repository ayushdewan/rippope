"""The Invisible Hand: wherever the picture shows a person's place and no machine. A top hat, a stiff collar, spectacles and a pair of white
gloves behind an auctioneer's rostrum, and nobody in them. What can be seen into is empty: the collar, the cuffs and the hat have a dark inside.

Two things can be exchanged, and each is a function: `hand(PLACE, TOOL, **pose)`. `rostrum` is the furniture, `gavel` what the far glove holds.
`person` draws all that floats, so a crowd is several of them.
"""

from __future__ import annotations

import math

import numpy as np

from bestiary import turned
from clock import disc
from steam import facing
from kit import LETTERS, TAU, Foe, about, aim, curve, move, scale, stuff, turn, unit, v
from still import play

VIEW = dict(yaw=38, raised=10)
NONE = 1e-4
SHEET = facing(**VIEW)

# ---------------------------------------------------------------------------------------------------------------------
# What a glove can do. Thumb first: degrees out from the palm, down under it, and bent. Then four fingers from the forefinger on: degrees at
# the knuckle and at the middle joint, and spread toward the thumb.
# ---------------------------------------------------------------------------------------------------------------------
FLAT = ((38, 12, 14), (4, 8, 7), (3, 8, 1), (4, 8, -4), (6, 9, -10))
OPEN = ((56, 6, 10), (-6, 12, 13), (-8, 12, 3), (-6, 14, -7), (-2, 18, -17))
ARCH = ((50, 40, 20), (26, 34, 9), (24, 38, 3), (25, 38, -4), (27, 36, -12))  # as on the keys of a piano
GRIP = ((44, 62, 62), (62, 96, 0), (64, 98, 0), (66, 98, 0), (68, 98, 0))
FIST = ((36, 66, 70), (78, 104, 0), (80, 104, 0), (82, 104, 0), (84, 104, 0))
ONE = ((36, 66, 70), (2, 6, 2), (80, 104, 0), (82, 104, 0), (84, 104, 0))
TWO = ((36, 66, 70), (0, 6, 15), (2, 6, -13), (82, 104, 0), (84, 104, 0))
PINCH = ((34, 58, 30), (52, 46, 0), (56, 50, 0), (40, 40, -3), (28, 34, -9))
CLASP = ((30, 40, 40), (44, 52, 0), (46, 54, 0), (48, 54, 0), (50, 54, 0))

REST = dict(
    lean=(0.0, 0.0),  # of the rostrum on its foot, toward the hero and toward the viewer
    sink=(0.0, 0.0, 0.0),  # how far the tub has come down over its broken post, and degrees that it lies over: to the hero, to the viewer
    card=0.0,  # degrees the lot card has turned on its hook
    swing=0.0,  # and swung on it, as the tags do
    hat=(0.06, 0.0, 4.25), hat_tilt=(5.0, 0.0, 14.0),  # where, then degrees: brim down over the eyes, to the viewer's side, turned
    specs=(-0.04, 0.0, 3.63), specs_tilt=(0.0, 0.0, 14.0),
    collar=(0.08, 0.0, 2.75), collar_tilt=(4.0, 0.0, 16.0),
    tie=-9.0,  # it never hangs straight
    # Each glove: the wrist, where the fingers point, where its back faces
    near=((0.78, -1.14, 2.97), (-0.96, 0.05, -0.1), (-0.12, -0.12, 1.0)), near_shape=ARCH,
    far=((-0.95, 1.38, 2.92), (-0.88, -0.12, 0.4), (-0.05, 1.0, 0.05)), far_shape=GRIP,
    loose=None,  # what the far glove held, let go: where it is, where its upper end points and which way it is turned
    bang=0.0,  # 0..1: strokes that fly from a blow
    chips=0.0,  # 0..1: splinters of the broken post
)


def grasp(spec):
    """The frame of a glove: z along the fingers, x out of its back."""
    where, way, back = spec
    return aim(where, way, up=back)


# ---------------------------------------------------------------------------------------------------------------------
# Gloves
# ---------------------------------------------------------------------------------------------------------------------
# From the forefinger on: how far to the side of the thumb, how far from the wrist, how long, how thick
FINGERS = ((0.275, 0.62, 0.66, 0.108), (0.09, 0.67, 0.74, 0.112), (-0.095, 0.64, 0.68, 0.107), (-0.27, 0.55, 0.55, 0.096))


def digit(f, base, way, down, long, r, bends, joints, part, n=26):
    """A finger: from `base` along `way`, bent toward `down` at the knuckle and at two joints that lie at `joints` of its length."""
    way = unit(way)
    down = unit(down - way * way.dot(down))
    u = np.linspace(0, 1, n)
    m = (u[1:] + u[:-1]) / 2
    soft = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    a = np.full(n - 1, float(bends[0]))
    for b, j in zip(bends[1:], joints):
        a = a + b * soft((m - j) / 0.2 + 0.5)
    a = np.radians(a)
    d = np.cos(a)[:, None] * way + np.sin(a)[:, None] * down
    p = np.vstack([[base], base + np.cumsum(d * long / (n - 1), axis=0)])
    # A little stouter at the joints, and round at the tip
    tip = np.clip((u - (1 - 0.95 * r / long)) / (0.95 * r / long), 0, 1)
    fat = r * (1 + 0.05 * sum(np.exp(-(((u - j) / 0.08) ** 2)) for j in joints)) * np.sqrt(np.clip(1 - tip**2 * 0.985, 0, 1))
    return f.tube("glove", p, fat, 16, up=np.cross(way, down), part=part)


def glove(f, m, s, shape):
    """`s` is the side of the thumb: -1 for the right hand, +1 for the left one."""
    with f.passing(m, scale(1.12)):  # it turns over in the light, so its shade is that of the moment
        part = f.ball("glove", (0.0, 0, 0.37), (0.2, 0.385, 0.42), 26)
        f.ball("glove", (-0.06, s * 0.22, 0.27), (0.17, 0.19, 0.27), 18, part=part)
        thumb, *four = shape
        out, under, bend = thumb
        o, w = math.radians(out), math.radians(under)
        way = v(-math.sin(w) * 0.8, s * math.sin(o), math.cos(o))
        digit(f, v(-0.05, s * 0.24, 0.24), way, v(-0.75, -s * 0.8, 0.25), 0.62, 0.12, (0, bend * 0.5, bend), (0.42, 0.72), part)
        for (y, z, long, r), (a, b, side) in zip(FINGERS, four):
            c = math.radians(side)
            digit(f, v(-0.01, s * y, z - 0.08), v(0, s * math.sin(c), math.cos(c)), v(-1, 0, 0), long, r, (a, b, b * 0.62), (0.47, 0.76), part)
        # Three darts on the back, as every dress glove has them
        for y in (-0.15, 0.0, 0.15):
            z = np.linspace(0.2, 0.56, 7)
            x = 0.2 * np.sqrt(np.clip(1 - ((z - 0.37) / 0.42) ** 2 - (y / 0.385) ** 2, 0, 1))
            f.tube("seam", np.stack([x + 0.004, np.full(7, y * 1.0) * (0.8 + 0.5 * z), z], 1), [0.006, 0.02, 0.02, 0.006], 8, up=(0, 1, 0))
        with f.frame(scale(0.8, 1, 1)):
            f.lathe("glove", [(0.25, -0.1), (0.29, -0.09), (0.28, 0.0), (0.24, 0.05), (0.22, 0.16)], 26)
            # The cuff stands open behind: nobody's wrist
            f.lathe("linen", [(0.3, -0.07), (0.335, -0.09), (0.36, -0.44), (0.34, -0.47), (0.315, -0.44), (0.3, -0.3)][::-1], 28)
            f.lathe("void", [(0.3, -0.3), (0.0, -0.28)], 28)
            with f.frame(aim((0, -s * 0.35, -0.26), (0, -s, -0.05))):
                f.lathe("gilt", [(0.07, -0.02), (0.075, 0.03), (0.04, 0.055), (0, 0.06)], 14)


# ---------------------------------------------------------------------------------------------------------------------
# Hat, spectacles, collar
# ---------------------------------------------------------------------------------------------------------------------
def tilted(where, angles):
    a, b, c = angles
    return move(*where) @ turn("z", c) @ turn("x", b) @ turn("y", -a)


def topper(f):
    """A silk hat; the brim lies at z = 0 and rolls up at both sides."""
    with f.shaped(lambda q: q + np.stack([q[:, 2] * 0, q[:, 2] * 0, 0.2 * q[:, 1] ** 2 - 0.1 * q[:, 0] ** 2], 1)):
        f.lathe("silk", [(0.5, 0.0), (0.84, 0.0), (0.875, 0.035), (0.84, 0.07), (0.54, 0.075)], 44, crease=50)
        f.lathe("lining", [(0.0, 0.32), (0.42, 0.3), (0.49, 0.0)][::-1], 32)
    f.lathe("silk", [(0.545, 0.05), (0.52, 0.3), (0.525, 0.6), (0.565, 0.86), (0.6, 0.98), (0.585, 1.015), (0.5, 1.02)], 44, crease=50)
    f.plate("silk", disc(0.57, 36), 0.02, 1.02)
    for a, w in ((205, 9), (218, 3)):  # silk shines along the nap
        f.lathe("sheen", [(0.532, 0.3), (0.533, 0.6), (0.572, 0.86), (0.6, 0.94)], 4, arc=(a - w / 2, a + w / 2))
    f.lathe("band", [(0.55, 0.07), (0.565, 0.08), (0.548, 0.27), (0.53, 0.28)], 44)
    with f.frame(move(0.0, -0.56, 0.18), turn("x", 90)):  # the bow of the band
        for s in (-1, 1):
            f.plate("band", [(0, -0.05), (s * 0.18, -0.1), (s * 0.18, 0.1), (0, 0.05)], 0.05)
        f.block("band", (0.07, 0.12, 0.08), bevel=0.015)


def spectacles(f):
    """Round ones. The light in the glasses is all there is of eyes."""
    for s in (-1, 1):
        with f.frame(aim((-0.5, s * 0.335, 0), (-1, s * 0.16, 0), up=(0, 0, 1))):  # x is up here
            f.ring("gilt", 0.29, 0.044, segs=36)
            f.lathe("lens", [(0.28, 0.0), (0.2, 0.03), (0.1, 0.05), (0.03, 0.054)], 30)
            f.plate("lens", disc(0.05, 10), 0.01, 0.05)
            f.plate("lens", disc(0.28, 26), 0.02, -0.01)
            for x, w in ((0.03, 0.07), (-0.09, 0.03)):  # the glint
                with f.frame(turn("z", 38), move(0, x, 0.055)):
                    f.plate("glint", [(-0.15, -w / 2), (0.15, -w / 2), (0.15, w / 2), (-0.15, w / 2)], 0.012)
        f.tube("gilt", curve([(-0.45, s * 0.62, 0.05), (-0.1, s * 0.63, 0.08), (0.3, s * 0.56, 0.06), (0.42, s * 0.54, -0.08),
                              (0.4, s * 0.53, -0.24)], 22), 0.032, 10)
    f.tube("gilt", curve([(-0.52, -0.07, 0.03), (-0.58, 0, 0.1), (-0.52, 0.07, 0.03)], 12), 0.04, 10)


def collar(f, tie):
    """A stiff collar with folded wings, and the bow under it."""
    gap = 15
    f.lathe("linen", [(0.4, 0.44), (0.42, 0.46), (0.445, 0.44), (0.475, 0.0), (0.45, -0.02), (0.43, 0.0)][::-1], 40, arc=(180 + gap, 540 - gap))
    f.lathe("void", [(0.432, 0.04), (0.402, 0.34), (0.0, 0.3)], 34)
    for s in (-1, 1):
        a = math.radians(180 + s * (gap + 1))
        with f.frame(aim((0.455 * math.cos(a), 0.455 * math.sin(a), 0.43), (-0.92, s * 0.36, 0.12), up=(0, 0, 1))):  # x up, y to the side
            f.plate("linen", [(0.02, 0.0), (0.0, -s * 0.26), (-0.27, -s * 0.02)] if s > 0 else [(0.02, 0.0), (0.0, 0.26), (-0.27, 0.02)], 0.035, 0.03)
    with f.frame(move(-0.5, 0, 0.03), turn("x", tie)):
        for s in (-1, 1):
            with f.frame(turn("z", -s * 14)):
                f.tube("tie", [(0.0, s * 0.03, 0), (-0.02, s * 0.12, 0.0), (-0.03, s * 0.24, 0.005), (0.0, s * 0.36, 0.01), (0.03, s * 0.44, 0.01)],
                       [0.07, 0.12, 0.17, 0.2, 0.19], 18, flat=0.42, up=(1, 0, 0))
                f.tube("tie2", [(-0.06, s * 0.09, 0.0), (-0.1, s * 0.2, 0.01), (-0.09, s * 0.32, 0.03)], [0.03, 0.02, 0.006], 8)
        f.ball("tie", (-0.05, 0, 0), (0.09, 0.085, 0.1), 16)


# ---------------------------------------------------------------------------------------------------------------------
# What can be exchanged
# ---------------------------------------------------------------------------------------------------------------------
def gavel(f):
    """Held at the origin; its handle runs along z and the head sits at the upper end."""
    turned(f, "oak", (0, 0, -0.42), (0, 0, 0.95), [(0.03, 0), (0.1, 0.02), (0.11, 0.07), (0.07, 0.13), (0.075, 0.45), (0.1, 0.62), (0.065, 0.8),
                                                   (0.085, 1.0)], 18)
    with f.frame(move(0, 0, 1.06), turn("y", 90)):
        f.lathe("mallet", [(0.0, -0.5), (0.25, -0.5), (0.29, -0.46), (0.3, -0.3), (0.25, -0.24), (0.27, 0.0), (0.25, 0.24), (0.3, 0.3), (0.29, 0.46),
                           (0.25, 0.5), (0.0, 0.5)], 30)
        for z in (-0.2, 0.2):
            f.lathe("gilt", [(0.255, z - 0.045), (0.285, z - 0.04), (0.285, z + 0.04), (0.255, z + 0.045)], 30)


EXTRA = {"L": ([[(0, 1), (0, 0), (0.48, 0)]], 0.48), "S": ([[(0.5, 0.84), (0.4, 0.97), (0.24, 1.0), (0.08, 0.92), (0.03, 0.76), (0.1, 0.6),
                                                             (0.27, 0.51), (0.44, 0.42), (0.52, 0.26), (0.45, 0.09), (0.27, 0.0), (0.1, 0.03), (0.0,
                                                                     0.16)]], 0.52)}


def word(f, mat, text, high, weight=0.2, gap=0.24):
    """Letters in the x-y plane of the frame, set around x = 0."""
    signs = [(EXTRA.get(c) or LETTERS[c]) for c in text]
    x = -(sum(w + gap for _, w in signs) - gap) * high / 2
    with f.named("print"):
        for lines, wide in signs:
            for line in lines:
                for a, b in zip(line, line[1:]):
                    a, b = v(x + a[0] * high, a[1] * high), v(x + b[0] * high, b[1] * high)
                    d = unit(np.append(b - a, 0))[:2] * weight * high / 2
                    q = v(-d[1], d[0])
                    f.plate(mat, [a - d - q, b + d - q, b + d + q, a - d + q], 0.012)
            x += (wide + gap) * high


EIGHT = dict(segs=8, smooth=False, arc=(22.5, 382.5))


def facet(k, r, z):
    """The middle of a side of an octagon: k = 0 looks at the hero, 1 toward the viewer from there. A sheet: x to the right as seen, y up."""
    a = math.radians(180 + 45 * k)
    c = math.cos(math.radians(22.5)) * r
    n = v(math.cos(a), math.sin(a), 0)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross((0, 0, 1), n), (0, 0, 1), n, (c * n[0], c * n[1], z)
    return m


def lot(f, p, m):
    """The card on its hook: what is on offer, and on the other side what became of it."""
    with f.frame(m, turn("z", p["swing"])):
        f.ring("gilt", 0.06, 0.018, segs=18, thin=8)
        with f.passing(turn("y", p["card"])):
            for s in (-1, 1):
                f.rod("gilt", (0, -0.05, 0), (s * 0.25, -0.24, 0), 0.016, segs=8)
            f.block("card", (0.86, 0.72, 0.05), (0, -0.6, 0), 0.015)
            f.block("edge", (0.92, 0.06, 0.07), (0, -0.25, 0), 0.015)
            f.block("edge", (0.92, 0.06, 0.07), (0, -0.95, 0), 0.015)
            with f.frame(move(0, 0, 0.032)):
                with f.frame(move(0, -0.52, 0)):
                    word(f, "ink", "LOT", 0.2)
                with f.frame(move(0, -0.88, 0)):
                    word(f, "tie", "1", 0.28, 0.24)
            with f.frame(turn("y", 180), move(0, -0.72, 0.032)):
                word(f, "tie", "SOLD", 0.25, 0.22)


# The price tags along the rim: side of the octagon, how far along it, how long the string, color, and how readily it swings
TAGS = ((0, 0.05, 0.2, "tag", 1.0), (0, 0.33, 0.36, "tag2", -0.8), (2, -0.2, 0.24, "tag2", 0.9), (2, 0.12, 0.42, "tag", -1.1),
        (1, -0.52, 0.2, "tag3", 1.2))


def ticket(f, m, long, mat, deg):
    with f.frame(m, turn("z", deg)):
        f.rod("string", (0, 0.02, 0), (0, -long, 0), 0.014, segs=6)
        f.plate(mat, [(-0.05, -long + 0.05), (0.05, -long + 0.05), (0.12, -long - 0.05), (0.12, -long - 0.36), (-0.12, -long - 0.36),
                      (-0.12, -long - 0.05)], 0.03)
        for k in range(2):
            f.plate("seam", [(-0.07, -long - 0.17 - 0.09 * k), (0.07 - 0.04 * k, -long - 0.17 - 0.09 * k), (0.07 - 0.04 * k, -long - 0.2 - 0.09 * k),
                             (-0.07, -long - 0.2 - 0.09 * k)], 0.012, 0.018)


def desk(f):
    """What lies on the baize: the block that the gavel falls on, and the catalogue."""
    with f.frame(move(-0.78, 0.62, 0)):
        f.lathe("mallet", [(0.0, 0.0), (0.26, 0.0), (0.28, 0.04), (0.22, 0.09), (0.24, 0.13), (0.0, 0.14)], 26)
    with f.frame(move(-0.98, -0.12, 0.02), turn("z", 8)):
        for k, (x, deg) in enumerate(((0.0, 0), (0.02, 6), (-0.015, -4))):
            with f.frame(move(x, 0, 0.03 + 0.05 * k), turn("z", deg)):
                f.block("card" if k < 2 else "baize2", (0.42, 0.56, 0.05), bevel=0.01)


def footing(lean):
    """It rocks on the edge of its foot, never through the floor."""
    a, b = lean
    return about((-0.8 if a > 0 else 0.8, 0, 0), "y", -a) @ about((0, -0.8 if b > 0 else 0.8, 0), "x", b)


def tub(p):
    """What is on the tub, measured as it stands at rest, is where in the hall?"""
    down, fore, side = p["sink"]
    return footing(p["lean"]) @ move(0, 0, 0.9 - down) @ turn("y", -fore) @ turn("x", side) @ move(0, 0, -0.9)


def rostrum(f, p):
    """A tub on one foot, as the auctioneers have them: panelled, with a cushion of baize around its rim."""
    base = footing(p["lean"])
    with f.frame(base):
        f.lathe("mahogany", [(0.0, 0.0), (0.86, 0.0), (0.86, 0.13), (0.8, 0.17), (0.0, 0.17)], **EIGHT)
        f.lathe("mahogany", [(0.0, 0.15), (0.6, 0.15), (0.6, 0.27), (0.52, 0.32), (0.0, 0.32)], **EIGHT)
        turned(f, "mahogany", (0, 0, 0.3), (0, 0, 0.98), [(0.32, 0), (0.33, 0.08), (0.2, 0.18), (0.3, 0.45), (0.27, 0.62), (0.16, 0.8), (0.24, 0.92),
                                                          (0.24, 1.0)], 26)
        for z, r in ((0.45, 0.24), (0.87, 0.21)):
            f.lathe("gilt", [(r, z - 0.04), (r + 0.05, z), (r, z + 0.04)], 26)
    with f.frame(tub(p), move(0, 0, 0.9)):
        z0 = -0.9
        f.lathe("mahogany", [(0.0, 0.93 + z0), (0.3, 0.95 + z0), (0.36, 1.02 + z0), (0.62, 1.1 + z0), (0.88, 1.27 + z0), (0.96, 1.33 + z0)], **EIGHT)
        f.lathe("gilt", [(0.95, 1.32 + z0), (1.04, 1.34 + z0), (1.04, 1.41 + z0), (0.95, 1.43 + z0)], **EIGHT)
        r0, r1, za, zb = 0.98, 1.1, 1.42 + z0, 2.14 + z0
        f.lathe("mahogany", [(r0, za), (r1, zb)], **EIGHT)
        steep = math.degrees(math.atan2((r1 - r0) * math.cos(math.pi / 8), zb - za))
        for k in range(8):
            with f.frame(facet(k, (r0 + r1) / 2, (za + zb) / 2), turn("x", -steep)):
                w, h = 0.29, 0.27
                f.plate("panel", [(-w, -h), (w, -h), (w, h), (-w, h)], 0.03, 0.01)
                for a, b in (((-w, -h), (w, -h)), ((w, -h), (w, h)), ((w, h), (-w, h)), ((-w, h), (-w, -h))):
                    f.rod("gilt", (*a, 0.03), (*b, 0.03), 0.024, segs=8)
        # The board around the rim, with baize on it and a rail of brass nails
        f.lathe("mahogany", [(1.08, 2.12 + z0), (1.22, 2.16 + z0), (1.34, 2.18 + z0), (1.36, 2.22 + z0), (1.36, 2.28 + z0), (1.32, 2.31 + z0)],
                **EIGHT)
        f.lathe("baize", [(1.33, 2.3 + z0), (1.28, 2.33 + z0), (0.62, 2.33 + z0), (0.6, 2.28 + z0)], **EIGHT)
        f.lathe("void", [(0.0, 2.1 + z0), (0.62, 2.1 + z0), (0.62, 2.29 + z0)], **EIGHT)
        for k in range(8):
            with f.frame(facet(k, 1.36, 2.25 + z0)):
                f.rivets("gilt", [(x, 0, 0) for x in (-0.36, -0.12, 0.12, 0.36)], 0.04)
        with f.frame(move(0, 0, 2.33 + z0)):
            desk(f)
        for k, x, long, mat, give in TAGS:
            ticket(f, facet(k, 1.42, 2.2 + z0) @ move(x, 0, 0), long, mat, give * p["swing"])
        lot(f, p, facet(1, 1.4, 2.2 + z0))
    splinters(f, p["chips"])


# Across the palm, under the fingers, and out beside the thumb
HELD = scale(1.12) @ aim((-0.215, 0.06, 0.55), (0, -1, 0.34), up=(0.2, 0.3, 1))


def bang(f, t, where):
    """Strokes around a blow, as they are drawn around a loud noise: they fly outward and get thinner."""
    on = 0 < t < 1
    for i, deg in enumerate((106, 80, 52, -52, -80, -106)):
        a = math.radians(deg)
        r0, r1 = 0.5 + 0.45 * t, 0.62 + (0.78 + 0.16 * (i % 2)) * math.sqrt(t)
        w = 0.13 * (1 - t) ** 0.7
        with f.passing(move(*where), SHEET, scale(1.0 if on else NONE)):
            c, s_ = math.cos(a), math.sin(a)
            q = [(r0, -w * 0.3), (r1 * 0.9, -w), (r1, 0), (r1 * 0.9, w), (r0, w * 0.3)]
            f.plate("spark", [(x * c - y * s_, x * s_ + y * c) for x, y in q], 0.03, 0.4)


def splinters(f, t):
    """The foot breaks: chips fly low and lie about."""
    for i, (x, y, z, spin) in enumerate(((-1.5, -0.7, 1.9, 300), (0.9, -1.3, 1.5, -260), (-0.7, -1.5, 2.4, 420), (-1.7, 0.6, 1.4, -200))):
        q = min(t * 2.2, 1.0)
        to = v(x * q * 0.95, y * q * 0.95, 0.75 + z * q - 2.45 * q * q)
        to[2] = max(to[2], 0.06)
        with f.passing(move(*to), turn("z", 40 * i), turn("y", spin * q), scale(1.0 if t > 0 else NONE)):
            f.block("panel", (0.34, 0.09, 0.08), bevel=0.02, taper=(0.5, 0.6))


def person(f, p, tool):
    """All that floats."""
    with f.frame(tilted(p["hat"], p["hat_tilt"]), scale(1, 1, 0.93)):
        topper(f)
    with f.frame(tilted(p["specs"], p["specs_tilt"])):
        spectacles(f)
    with f.frame(tilted(p["collar"], p["collar_tilt"]), scale(1, 1, 0.88)):
        collar(f, p["tie"])
    glove(f, grasp(p["near"]), 1, p["near_shape"])
    m = grasp(p["far"])
    glove(f, m, -1, p["far_shape"])
    held = m @ HELD if p["loose"] is None else aim(*p["loose"][:2], up=p["loose"][2]) @ scale(1.12)
    with f.passing(held):
        tool(f)
    bang(f, p["bang"], (held @ v(0, 0, 1.06, 1))[:3])


def hand(place, tool, **change):
    p = {**REST, **change}
    f = Foe()
    place(f, p)
    person(f, p, tool)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def bump(i, a, b):
    """Up and down again between frames `a` and `b`."""
    return math.sin(math.pi * min(max((i - a) / (b - a), 0.0), 1.0)) ** 2


def added(q, *by):
    return tuple(a + b for a, b in zip(q, by))


def idle(i):
    """Two rolls of the fingers on the baize, from the little one to the forefinger, and a pause in which the hat tips back to think."""
    w = i / 24 * TAU
    s, late, later = math.sin(w), math.sin(w - 0.7), math.sin(w - 1.4)
    lifted = [sum(bump(i, a + 1.5 * k, a + 1.5 * k + 4.2) for a in (0.5, 9.0)) for k in (3, 2, 1, 0)]
    think = bump(i, 11.0, 23.5)
    thumb, *four = REST["near_shape"]
    (n0, n1, n2), (f0, f1, f2) = REST["near"], REST["far"]
    return dict(
        near=(added(n0, 0, 0, 0.01 * s), n1, n2), near_shape=(thumb, *((a - 27 * q, b - 6 * q, c) for (a, b, c), q in zip(four, lifted))),
        far=(added(f0, 0, 0, 0.03 * later), added(f1, 0, 0, 0.02 * s), f2),
        hat=added(REST["hat"], 0.05 * think, 0, 0.02 * s + 0.05 * think), hat_tilt=added(REST["hat_tilt"], -13 * think, 0, 0),
        specs=added(REST["specs"], 0, 0, 0.02 * late), specs_tilt=added(REST["specs_tilt"], -4 * think, 0, 0),
        collar=added(REST["collar"], 0, 0, 0.018 * later), swing=1.6 * later,
    )


START = {**REST, **idle(0)}


def moved(name, *by):
    return added(START[name], *by)


def act(i, poses, **fixed):
    return {**START, **play(i, START, poses, **fixed)}


def hit(i):
    """Everything is thrown back, the hat goes up, and a glove catches it and puts it back as if nothing had been."""
    thrown = dict(
        lean=(-7.0, -2.0), swing=-24.0, tie=22.0,
        hat=moved("hat", 0.3, -0.16, 0.13), hat_tilt=(-20.0, 10.0, 0.0), specs=moved("specs", 0.3, -0.18, -0.12), specs_tilt=(-10.0, 17.0, 4.0),
        collar=moved("collar", 0.28, -0.16, -0.12), collar_tilt=(-16.0, 6.0, 4.0),
        near=((0.6, -1.5, 3.05), (-0.7, -0.1, 0.55), (0.3, -0.4, 0.8)), near_shape=OPEN, far=((-0.55, 1.2, 2.95), (-0.5, -0.1, 0.85),
                                                                                              (-0.05, 1.0, 0.05)),
    )
    up = dict(
        lean=(-4.0, -1.0), swing=18.0, tie=-20.0,
        hat=moved("hat", 0.34, -0.2, 0.2), hat_tilt=(-34.0, 14.0, -6.0), specs=moved("specs", 0.22, -0.14, -0.2), specs_tilt=(8.0, -12.0, 10.0),
        collar=moved("collar", 0.2, -0.12, -0.18), collar_tilt=(-8.0, 4.0, 10.0),
        near=((0.94, -1.46, 3.3), (-0.32, 0.42, 0.85), (0.75, -0.6, 0.35)), near_shape=OPEN, far=((-0.6, 1.24, 2.86), (-0.6, -0.1, 0.8),
                                                                                                  (-0.05, 1.0, 0.05)),
    )
    caught = dict(
        lean=(2.5, 0.0), swing=-10.0, tie=2.0,
        hat=moved("hat", 0.16, -0.1, 0.12), hat_tilt=(-12.0, 6.0, 6.0), specs=moved("specs", 0.02, 0, -0.04), specs_tilt=(3.0, 4.0, 14.0),
        collar=moved("collar", 0.02, 0, -0.04), collar_tilt=(6.0, 0.0, 16.0),
        near=((0.84, -1.45, 3.38), (-0.4, 0.5, 0.76), (0.7, -0.6, 0.4)), near_shape=PINCH, far=((-0.88, 1.34, 2.88), (-0.86, -0.12, 0.45),
                                                                                                (-0.05, 1.0, 0.05)),
    )
    set_down = {**caught, "lean": (0.0, 0.0), "hat": moved("hat", 0, 0, -0.05), "hat_tilt": (12.0, 0.0, 14.0), "tie": -9.0, "swing": 5.0,
                "near": ((0.7, -1.42, 3.2), (-0.5, 0.5, 0.6), (0.6, -0.5, 0.6))}
    return act(i, [(0, {}), (1, thrown), (2, up), (4, caught), (5, set_down), (7, {})])


def strike(i):
    """Going, one finger; going, two; gone. The card turns to say so."""
    first = dict(lean=(-1.5, 0.0), swing=6.0, near=((0.62, -1.3, 3.0), (-0.12, -0.05, 1.0), (0.88, 0.3, 0.1)), near_shape=ONE,
                 far=((-0.8, 1.34, 3.12), (-0.62, -0.12, 0.8), (-0.05, 1.0, 0.05)), hat=moved("hat", 0.04, 0, 0.02), hat_tilt=(0.0, 0.0, 14.0))
    second = dict(lean=(-5.0, 0.0), swing=10.0, near=((0.72, -1.36, 3.12), (-0.08, -0.05, 1.0), (0.84, 0.42, 0.1)), near_shape=TWO,
                  far=((-1.1, 1.5, 3.44), (-0.34, -0.1, 0.94), (0.0, 1.0, 0.05)), hat=moved("hat", 0.16, -0.04, 0.02), hat_tilt=(-12.0, 0.0, 14.0),
                  specs=moved("specs", 0.12, -0.03, 0.04), specs_tilt=(-9.0, 0.0, 14.0), collar=moved("collar", 0.14, 0, 0.0), collar_tilt=(-6.0, 0.0,
                          16.0))
    top = {**second, "far": ((-1.02, 1.5, 3.58), (-0.1, -0.1, 0.99), (0.0, 1.0, 0.05))}
    gone = dict(lean=(8.0, 0.0), swing=-26.0, near=((0.42, -1.3, 2.72), (-0.95, 0.12, 0.12), (-0.05, -0.5, 0.86)), near_shape=ONE,
                far=((-1.36, 1.27, 3.02), (-0.42, 0.18, -0.9), (0.4, 0.9, 0.0)), hat=moved("hat", -0.42, 0.14, -0.3), hat_tilt=(24.0, 0.0, 12.0),
                specs=moved("specs", -0.56, 0.16, -0.36), specs_tilt=(14.0, 0.0, 12.0), collar=moved("collar", -0.4, 0.1, -0.2), collar_tilt=(16.0,
                        0.0, 14.0), tie=8.0)
    rings = {**gone, "lean": (6.0, 0.0), "swing": 14.0, "far": ((-1.28, 1.25, 2.84), (-0.36, 0.18, -0.93), (0.4, 0.9, 0.0)),
             "hat": moved("hat", -0.36, 0.12, -0.08), "hat_tilt": (10.0, 0.0, 12.0),
             "specs": moved("specs", -0.5, 0.14, -0.3), "tie": -16.0}
    done = dict(lean=(2.0, 0.0), swing=-6.0, near=((0.6, -1.1, 3.02), (-0.95, 0.06, 0.02), (-0.1, -0.2, 1.0)), near_shape=FLAT,
                far=((-1.2, 1.44, 3.0), (-0.86, 0.0, 0.05), (0.1, 1.0, 0.05)), hat=moved("hat", -0.1, 0.02, -0.03), hat_tilt=(12.0, 0.0, 14.0),
                specs=moved("specs", -0.14, 0.04, -0.06), collar=moved("collar", -0.1, 0, -0.04))
    card = float(np.interp(i, [0, 7, 9, 11, 13], [0, 0, 180, 180, 360]))
    return act(i, [(0, {}), (2, first), (4, second), (5, top), (7, gone), (9, rings), (11, done), (13, {})], card=card,
               bang={7: 0.2, 8: 0.5, 9: 0.8}.get(i, 0.0))


def fall(i):
    """Knocked down to the highest bidder. The gloves let go of the gavel, set the tie straight for the first time, and fold on the desk; the foot
    breaks under it all, and the hat comes down last."""
    end = dict(sink=(0.56, 7.0, 6.0), lean=(0.0, 0.0))
    deck = tub({**REST, **end})
    lies = lambda *q: tuple((deck @ v(*q, 1))[:3].tolist())
    blow = dict(lean=(-6.0, 0.0), swing=-20.0, tie=16.0, hat=moved("hat", 0.26, -0.12, 0.16), hat_tilt=(-18.0, 8.0, 6.0),
                specs=moved("specs", 0.24, -0.12, -0.08), specs_tilt=(-6.0, 12.0, 8.0),
                collar=moved("collar", 0.22, -0.1, -0.1), collar_tilt=(-12.0, 4.0, 10.0), near=((0.66, -1.5, 2.86), (-0.85, -0.2, 0.08),
                                                                                                (0.0, -0.4, 0.9)), near_shape=OPEN,
                far=((-0.66, 1.36, 3.0), (-0.6, -0.1, 0.8), (-0.05, 1.0, 0.05)), far_shape=OPEN)
    at_tie = dict(lean=(0.0, 0.0), swing=8.0, tie=16.0, hat=moved("hat", 0.1, -0.04, 0.06), hat_tilt=(-10.0, 0.0, 14.0),
                  specs=moved("specs", 0.04, 0, 0), specs_tilt=(10.0, 0.0, 14.0),
                  near=((0.16, -1.62, 2.86), (-0.38, 0.92, -0.04), (-0.4, -0.1, 0.9)), near_shape=PINCH, far=((-0.72, 1.36, 2.8), (0.16, -0.98, 0.04),
                                                                                                              (-0.4, 0.1, 0.9)), far_shape=PINCH)
    tug = {**at_tie, "tie": -16.0, "near": ((0.16, -1.64, 2.74), (-0.38, 0.92, 0.02), (-0.4, -0.1, 0.9)),
           "far": ((-0.72, 1.38, 2.92), (0.16, -0.98, -0.04), (-0.4, 0.1, 0.9))}
    neat = {**at_tie, "tie": 0.0, "swing": -4.0, "hat_tilt": (4.0, 0.0, 14.0), "specs_tilt": (2.0, 0.0, 14.0)}
    crash = dict(**end, swing=26.0, tie=0.0, collar=lies(0.12, 0.0, 2.36), collar_tilt=(6.0, 4.0, 16.0), hat=lies(0.0, 0.0, 3.9),
                 hat_tilt=(-6.0, -4.0, 14.0),
                 specs=lies(-0.18, 0.0, 3.1), specs_tilt=(6.0, -10.0, 14.0), near=(lies(0.05, -1.02, 2.62), (-0.6, 0.76, -0.12),
                                                                                   (-0.2, -0.1, 1.0)), near_shape=FLAT,
                 far=(lies(-0.34, 1.0, 2.72), (-0.42, -0.88, -0.08), (-0.2, 0.1, 1.0)), far_shape=FLAT)
    folded = {**crash, "swing": -12.0, "hat": lies(0.02, 0.0, 3.3), "hat_tilt": (6.0, 6.0, 14.0), "specs": lies(-0.3, 0.0, 2.92),
              "specs_tilt": (8.0, 14.0, 14.0),
              "near": (lies(0.0, -1.0, 2.5), (-0.62, 0.78, -0.02), (-0.2, -0.1, 1.0)), "near_shape": CLASP, "far": (lies(-0.38, 0.92, 2.68),
                      (-0.4, -0.9, -0.06), (-0.2, 0.1, 1.0)), "far_shape": CLASP}
    down = {**folded, "swing": 5.0, "hat": lies(0.06, 0.0, 2.82), "hat_tilt": (15.0, -7.0, 14.0), "specs": lies(-0.36, -0.02, 2.82),
            "specs_tilt": (16.0, 20.0, 14.0)}
    hop = {**down, "swing": -2.0, "hat": lies(0.06, 0.0, 2.93), "hat_tilt": (9.0, 2.0, 14.0)}
    rest = {**down, "swing": 0.0, "hat": lies(0.06, 0.0, 2.8), "hat_tilt": (16.0, -4.0, 14.0)}
    return act(i, [(0, {}), (2, blow), (4, at_tie), (5, tug), (7, neat), (9, crash), (11, folded), (12, down), (13, hop), (15, rest)],
               loose=dropped(i), chips=min(max((i - 7) / 6, 0.0), 1.0))


def dropped(i):
    """The gavel, let go in frame 2: it falls, knocks once more on the floor, and lies."""
    if i < 2:
        return None
    m = grasp(play(2, START, [(0, {}), (2, dict(far=((-0.66, 1.36, 3.0), (-0.6, -0.1, 0.8), (-0.05, 1.0, 0.05))))])["far"]) @ HELD
    start = tuple(tuple(m[:3, k].tolist()) for k in (3, 2, 0))
    start = (start[0], tuple(unit(np.array(start[1])).tolist()), tuple(unit(np.array(start[2])).tolist()))
    side = (0.5, -0.86, 0.0)
    poses = [(2, dict(g=start)), (5, dict(g=((-1.0, 1.5, 0.98), (-0.85, 0.1, -0.5), side))),
             (6, dict(g=((-0.95, 1.4, 0.66), (-0.95, 0.1, 0.06), side))), (8, dict(g=((-0.8, 1.35, 0.36), (-0.97, 0.2, 0.0), side)))]
    return play(i, dict(g=start), poses)["g"]


STUFFS = dict(
    glove=stuff((255, 250, 238), (58, 48, 66), 0.55, 0.26, 1.0),
    linen=stuff((255, 252, 250), (52, 48, 70), 0.5, 0.08, 0.9),
    seam=stuff((96, 84, 110), (40, 32, 50), 1.0, 0.0, 0.5),
    void=stuff((44, 32, 52), (18, 12, 22), 1.0, 0.3, 0.6),
    silk=stuff((82, 78, 126), (16, 12, 28), 1.0, 0.3, 1.0),
    sheen=stuff((196, 196, 232), (40, 34, 60), 0.9, 0.0, 0.0),
    lining=stuff((196, 44, 56), (70, 8, 18), 1.0, 0.4),
    band=stuff((214, 50, 58), (76, 8, 18), 1.0, 0.25),
    tie=stuff((222, 46, 56), (80, 8, 18), 1.0, 0.25),
    tie2=stuff((120, 16, 30), (60, 4, 12), 1.0, 0.0, 0.5),
    lens=stuff((196, 244, 226), (24, 66, 66), 0.95, 0.0, 0.9, True),
    glint=stuff((255, 255, 246), (90, 120, 110), 0.3, 0.0, 0.0, True),
    mallet=stuff((226, 160, 92), (84, 42, 16), 1.0, 0.45),
    edge=stuff((150, 84, 60), (56, 22, 14), 1.0, 0.3),
    panel=stuff((214, 134, 88), (78, 34, 18), 1.0, 0.45),
    tag=stuff((255, 222, 150), (96, 58, 20), 1.0, 0.15, 0.8),
    tag2=stuff((238, 134, 120), (92, 26, 24), 1.0, 0.15, 0.8),
    tag3=stuff((166, 214, 196), (26, 66, 62), 1.0, 0.15, 0.8),
    string=stuff((236, 214, 170), (84, 58, 34), 0.8, 0.0, 0.5),
    baize2=stuff((52, 92, 150), (12, 24, 52), 1.0, 0.4),
    spark=stuff((255, 226, 120), (130, 74, 10), 1.0, 0.0, 0.8, True),
    baize=stuff((60, 148, 104), (10, 48, 34), 1.0, 0.45),
)

CLIPS = dict(idle=idle, hit=hit, strike=strike, fall=fall)
FOES = {"hand": dict(make=lambda **pose: hand(rostrum, gavel, **pose), clips=CLIPS, **VIEW, room=(108, 32, 6), stuffs=STUFFS)}
