"""The Invisible Hand: wherever the picture shows a person's place and no machine. A top hat, a stiff collar, spectacles and a pair of white
gloves behind an auctioneer's rostrum, and nobody in them. What can be seen into is empty: the collar, the cuffs and the hat have a dark inside.

Three things can be exchanged, and each is a function: `hand(PLACE, TOOL, HAT, **pose)`. `rostrum` is the furniture, `gavel` what the far glove holds,
`topper` the hat. `person` draws all that floats, so a crowd is several of them. The variants stand at the end, each with its furniture, tool and hat.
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
    knock=1.06,  # where along the tool the blow is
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


def glove(f, m, s, shape, lit=None):
    """`s` is the side of the thumb: -1 for the right hand, +1 for the left one. `lit` takes it to where the light is asked for."""
    # It turns over in the light, so its shade is that of the moment
    with f.passing(m, scale(1.12), lit=None if lit is None else lit @ m @ scale(1.12)):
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


def collar(f, tie, bow=("tie", "tie2")):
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
                f.tube(bow[0], [(0.0, s * 0.03, 0), (-0.02, s * 0.12, 0.0), (-0.03, s * 0.24, 0.005), (0.0, s * 0.36, 0.01), (0.03, s * 0.44, 0.01)],
                       [0.07, 0.12, 0.17, 0.2, 0.19], 18, flat=0.42, up=(1, 0, 0))
                f.tube(bow[1], [(-0.06, s * 0.09, 0.0), (-0.1, s * 0.2, 0.01), (-0.09, s * 0.32, 0.03)], [0.03, 0.02, 0.006], 8)
        f.ball(bow[0], (-0.05, 0, 0), (0.09, 0.085, 0.1), 16)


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


def person(f, p, tool, wear=topper, lit=None, bow=("tie", "tie2")):
    """All that floats."""
    with f.frame(tilted(p["hat"], p["hat_tilt"]), scale(1, 1, 0.93)):
        wear(f)
    with f.frame(tilted(p["specs"], p["specs_tilt"])):
        spectacles(f)
    with f.frame(tilted(p["collar"], p["collar_tilt"]), scale(1, 1, 0.88)):
        collar(f, p["tie"], bow)
    glove(f, grasp(p["near"]), 1, p["near_shape"], lit)
    m = grasp(p["far"])
    glove(f, m, -1, p["far_shape"], lit)
    held = m @ HELD if p["loose"] is None else aim(*p["loose"][:2], up=p["loose"][2]) @ scale(1.12)
    with f.passing(held):
        tool(f)
    bang(f, p["bang"], (held @ v(0, 0, p["knock"], 1))[:3])


def hand(place, tool, wear=topper, **change):
    p = {**REST, **change}
    f = Foe()
    place(f, p)
    person(f, p, tool, wear)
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


def fall(i, end=None, deck=None):
    """Knocked down to the highest bidder. The gloves let go of the gavel, set the tie straight for the first time, and fold on the desk; the foot
    breaks under it all, and the hat comes down last. Other furniture says how it stands in the end, and how far down `deck` its top is then."""
    end = end or dict(sink=(0.56, 7.0, 6.0), lean=(0.0, 0.0))
    deck = (deck or tub)({**REST, **end})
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


# ---------------------------------------------------------------------------------------------------------------------
# The counter: whoever sits at one, in a bowler hat, with a rubber stamp. It stands for ticket offices, banks and the telegraph alike, so nothing on
# it says which.
# ---------------------------------------------------------------------------------------------------------------------
EXTRA |= {"P": ([[(0, 0), (0, 1), (0.26, 1.0), (0.44, 0.94), (0.52, 0.75), (0.44, 0.56), (0.26, 0.5), (0, 0.5)]], 0.52),
          "H": ([[(0, 0), (0, 1)], [(0.58, 0), (0.58, 1)], [(0, 0.5), (0.58, 0.5)]], 0.58),
          "U": ([[(0, 1), (0, 0.3), (0.08, 0.08), (0.29, 0.0), (0.5, 0.08), (0.58, 0.3), (0.58, 1)]], 0.58),
          "V": ([[(0, 1), (0.32, 0), (0.64, 1)]], 0.64), "I": ([[(0, 0), (0, 1)]], 0.04)}


def bowler(f):
    """A hard round hat with a curled brim."""
    with f.shaped(lambda q: q + np.stack([q[:, 2] * 0, q[:, 2] * 0, 0.26 * q[:, 1] ** 2 - 0.12 * q[:, 0] ** 2], 1)):
        f.lathe("felt", [(0.5, 0.0), (0.8, 0.0), (0.845, 0.04), (0.85, 0.09), (0.8, 0.085), (0.54, 0.075)], 44, crease=60)
        f.lathe("lining", [(0.0, 0.32), (0.42, 0.3), (0.49, 0.0)][::-1], 32)
    u = np.linspace(0, 1, 14)
    dome = lambda out: [((0.565 + out) * (1 - q**2.7) ** (1 / 2.3), 0.05 + 0.78 * q) for q in u[:-1]] + [(0.0, 0.832 + out)]
    f.lathe("felt", dome(0.0), 44, crease=170)
    for a, w in ((205, 10), (219, 3)):
        f.lathe("feltshine", dome(0.012)[4:10], 4, arc=(a - w / 2, a + w / 2))
    f.lathe("felt2", [(0.565, 0.07), (0.585, 0.08), (0.583, 0.25), (0.562, 0.26)], 44)
    with f.frame(move(0.0, -0.58, 0.165), turn("x", 90)):
        for s in (-1, 1):
            f.plate("felt2", [(0, -0.05), (s * 0.17, -0.09), (s * 0.17, 0.09), (0, 0.05)], 0.05)
        f.block("felt2", (0.07, 0.12, 0.08), bevel=0.015)


def rubber_stamp(f):
    """Held by its handle; the rubber looks down along -z, out of the lower side of the fist."""
    turned(f, "knob", (0, 0, -0.62), (0, 0, 0.9), [(0.13, 0), (0.1, 0.06), (0.085, 0.2), (0.1, 0.45), (0.085, 0.62), (0.13, 0.68), (0.24, 0.77),
                                                   (0.265, 0.86), (0.2, 0.95), (0.08, 0.995), (0.02, 1.0)], 24, crease=80)
    f.lathe("gilt", [(0.0, -0.74), (0.24, -0.74), (0.24, -0.68), (0.16, -0.62), (0.14, -0.54), (0.0, -0.54)], 24)
    f.block("knob", (0.66, 0.98, 0.24), (0, 0, -0.85), 0.05)
    f.block("gilt", (0.7, 1.02, 0.06), (0, 0, -0.95), 0.01)
    f.block("rubber", (0.62, 0.94, 0.1), (0, 0, -1.02), 0.01)


def wider(poly, by):
    """An outline that turns one way, moved outward."""
    p = np.array(poly, float)
    d = [unit(np.append(b - a, 0))[:2] for a, b in zip(p, np.roll(p, -1, 0))]
    out = []
    for i, q in enumerate(p):
        n0, n1 = v(d[i - 1][1], -d[i - 1][0]), v(d[i][1], -d[i][0])
        out.append(q + (n0 + n1) * by / (1 + n0.dot(n1)))
    return [tuple(q) for q in out]


# From above, counterclockwise: the front looks at the hero, a corner is cut off toward the viewer, then comes the near end
COUNTER = ((-1.08, 1.4), (-1.08, -0.74), (-0.46, -1.36), (0.36, -1.36), (0.36, 1.4))
KNEE = 0.6  # how high the box stands on its feet


def side(k, z=0.0, out=0.0, poly=COUNTER):
    """The middle of a side: x to the right as seen from outside, y up, z outward. And how long the side is."""
    a, b = np.array(poly[k], float), np.array(poly[(k + 1) % len(poly)], float)
    d = unit(np.append(b - a, 0))
    n = np.cross(d, (0, 0, 1))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = d, (0, 0, 1), n, np.append((a + b) / 2, z) + n * out
    return m, float(np.linalg.norm(b - a))


def rocked(p):
    """It rocks on its feet, never through the floor."""
    a, b = p["lean"]
    return about((-0.95 if a > 0 else 0.22, 0, 0), "y", -a) @ about((0, -1.2 if b > 0 else 1.2, 0), "x", b)


def boxed(p):
    """What is on the counter, measured as it stands at rest, is where in the hall?"""
    down, fore, over = p["sink"]
    return rocked(p) @ move(0, 0, KNEE - down) @ turn("y", -fore) @ turn("x", over) @ move(0, 0, -KNEE)


def splayed(f, p, deck, hips, high, foot):
    """Feet that stand under the box, and slide out from under it when it comes down. `foot` draws one of them, z up, `high` long."""
    for x, y in hips:
        hip = (deck @ v(x, y, high, 1))[:3]
        if p["sink"][0] <= 0:
            to = (rocked(p) @ v(x, y, 0, 1))[:3]
        else:
            h = min(max(float(hip[2]), 0.05), high)
            n = unit(v(1 if x > -0.36 else -1, 0.15 * y, 0))  # rather to the sides than out of the picture
            to = hip + n * math.sqrt(high**2 - h * h)
            to[2] = 0.29 * (1 - h / high)  # it lies on its side then, and is as thick as this
        with f.frame(aim(to, hip - to, up=(1, 0, 0))):
            foot(f)


def bun(f):
    f.lathe("moss2", [(0.0, 0.0), (0.12, 0.0), (0.13, 0.04), (0.09, 0.09), (0.19, 0.2), (0.21, 0.3), (0.16, 0.42), (0.11, 0.46), (0.17, 0.5),
                      (0.17, KNEE)], 20)


def sheets(p, deck):
    """The forms: a pile that flies up when the counter is struck. `slips` 0 is the pile, 1 where each of them has come to lie."""
    t = p["slips"]
    for i, (x, y, z, spin, high) in enumerate(((-2.05, 0.04, 0.03, 260, 1.5), (-1.52, -0.34, 0.03, -200, 1.9), (0.95, -0.9, 0.03, 220, 1.6),
                                               (-1.75, 1.0, 0.03, -300, 2.1))):
        a, b = (deck @ v(-0.72, -0.5, 2.45 + 0.035 * i, 1))[:3], v(x, y, z)
        up = 4 * high * t * (1 - t)
        side_ = math.sin(t * TAU * 1.5 + i)
        at = a + (b - a) * t + v(0.12 * side_ * math.sin(math.pi * t), 0, up)
        yield move(*at) @ turn("z", 42 + spin * t + 9 * (i - 1.5)) @ turn("x",
                                                                          50 * math.sin(math.pi * t) * side_) @ turn("y", 40 * math.sin(math.pi * t))


def shingle(f, p, m, words):
    """A sign on a hook: open, and on the other side shut."""
    with f.frame(m, turn("z", p["swing"])):
        f.ring("gilt", 0.06, 0.018, segs=18, thin=8)
        with f.passing(turn("y", p["card"])):
            for s in (-1, 1):
                f.rod("gilt", (0, -0.05, 0), (s * 0.36, -0.24, 0), 0.018, segs=8)
            f.block("card", (1.12, 0.52, 0.05), (0, -0.48, 0), 0.015)
            for y in (-0.21, -0.75):
                f.block("edge", (1.18, 0.06, 0.07), (0, y, 0), 0.015)
            for back, text in enumerate(words):
                with f.frame(turn("y", 180 * back), move(0, -0.635, 0.032)):
                    word(f, "shut" if back else "ink", text, 0.32, 0.2, 0.22)


def counter(f, p):
    deck = boxed(p)
    splayed(f, p, deck, ((-0.88, 1.18), (-0.88, -0.66), (-0.4, -1.14), (0.18, -1.14), (0.18, 1.18)), KNEE, bun)
    with f.frame(deck):
        f.plate("moss2", wider(COUNTER, 0.07), 0.14, KNEE + 0.07)
        f.plate("moss", COUNTER, 1.44, 1.42)
        for z in (KNEE + 0.17, 2.1):
            f.plate("gilt", wider(COUNTER, 0.04), 0.05, z)
        for k, spots in ((0, ((-0.54, 0.86), (0.54, 0.86))), (2, ((0.0, 0.54),))):
            for x, wide in spots:
                m, _ = side(k, 1.4)
                with f.frame(m, move(x, 0, 0)):
                    w, h = wide / 2, 0.44
                    f.plate("panel2", [(-w, -h), (w, -h), (w, h), (-w, h)], 0.03, 0.01)
                    for a, b in (((-w, -h), (w, -h)), ((w, -h), (w, h)), ((w, h), (-w, h)), ((-w, h), (-w, -h))):
                        f.rod("gilt", (*a, 0.03), (*b, 0.03), 0.026, segs=8)
        f.plate("oak", wider(COUNTER, 0.1), 0.08, 2.16)
        f.plate("oak", wider(COUNTER, 0.2), 0.12, 2.26)
        f.plate("blotter", wider(COUNTER, -0.12), 0.02, 2.325)
        with f.frame(move(-0.98, 1.12, 2.33)):  # the pad under the stamp
            f.block("steel", (0.82, 1.16, 0.1), (0, 0, 0.05), 0.03)
            f.block("rubber", (0.7, 1.04, 0.05), (0, 0, 0.1), 0.01)
        with f.frame(move(-0.98, -0.02, 2.33)):  # the bell that calls him
            f.lathe("knob", [(0.0, 0.0), (0.3, 0.0), (0.31, 0.05), (0.27, 0.08), (0.0, 0.08)], 28)
            f.lathe("brass", [(0.27, 0.09), (0.27, 0.13), (0.24, 0.23), (0.15, 0.31), (0.05, 0.34), (0.05, 0.4), (0.08, 0.41), (0.07, 0.46),
                              (0.02, 0.47)], 28,
                    crease=60)
        with f.frame(move(-0.72, -0.5, 2.33), turn("z", 42)):
            f.block("card", (0.62, 0.42, 0.1), (0, 0, 0.05), 0.01)
        shingle(f, p, side(1, 2.06, 0.13)[0], ("OPEN", "SHUT"))
    for k, m in enumerate(sheets(p, deck)):
        with f.passing(m):
            f.block(("slip", "card", "slip2", "card")[k], (0.62, 0.42, 0.025))
            for y in (-0.1, 0.02):
                f.plate("seam", [(-0.22, y), (0.18, y), (0.18, y + 0.035), (-0.22, y + 0.035)], 0.004, 0.015)
    postmark(f, p)


MARK = (-2.3, 1.1, 2.1)


def postmark(f, p):
    """What the stamp leaves behind in the air."""
    t = p["mark"]
    with f.passing(move(*MARK), SHEET, turn("z", 14), scale(NONE if t <= 0 else 0.8 + 0.2 * t)):
        for r, w in ((0.6, 0.075), (0.46, 0.03)):
            f.annulus("mark", disc(r + w / 2, 36), r - w / 2, 0.02)
        with f.frame(move(0, -0.13, 0)):
            word(f, "mark", "VOID", 0.27, 0.22, 0.2)


def clerk(f, p, tool, deck):
    # The counter that they lie on has sunk, but the shade is asked for where it stands at rest: so high the gloves are lifted for it
    person(f, p, tool, bowler, np.linalg.inv(deck) if p["sink"][0] > 0 else None)
    with f.frame(tilted(p["specs"], p["specs_tilt"]), move(-0.02, -0.68, 0.14), turn("y", 9)):  # his pencil, behind no ear
        f.rod("pencil", (-0.42, 0, 0), (0.62, 0.02, 0), 0.055, segs=6, smooth=False)
        f.rod("boxwood", (-0.58, 0, 0), (-0.42, 0, 0), 0.012, 0.055, segs=6, smooth=False)
        f.rod("rubber", (0.62, 0.02, 0), (0.72, 0.022, 0), 0.055, segs=10)


POISED = ((-0.5, 1.5, 3.5), (-0.9, -0.3, 0.35), (0.0, 1.0, 0.0))
AT_COUNTER = dict(far=POISED, slips=0.0, mark=0.0)


def counter_man(**change):
    p = {**REST, **AT_COUNTER, **change, "knock": -1.1}
    f = Foe()
    counter(f, p)
    clerk(f, p, rubber_stamp, boxed(p))
    return f


def stamping(clip):
    """The body's clips, with the hand that holds the stamp going its own ways."""
    (f0, f1, f2), start = POISED, {**START, **AT_COUNTER}
    far = lambda x, y, z, way=f1: dict(far=((f0[0] + x, f0[1] + y, f0[2] + z), way, f2))

    def idles(i):
        s = math.sin(i / 24 * TAU - 1.4)
        return {**idle(i), **far(0, 0, 0.04 * (s + math.sin(1.4)))}

    def hits(i):
        p = hit(i)
        p["near"] = added_all(p["near"], (-0.14 * bump(i, 0, 5), 0, 0))  # the counter is wide, and the sheet ends there
        return {**p, **play(i, start, [(0, {}), (1, dict(**far(0.34, 0.06, 0.12, (-0.72, -0.2, 0.75)), slips=0.1)),
                                            (2, dict(**far(0.3, 0.04, 0.2, (-0.6, -0.2, 0.85)), slips=0.17)),
                                            (4, dict(**far(0.06, 0, 0.06, (-0.86, -0.3, 0.5)), slips=0.08)), (6, {}), (7, {})])}

    def strikes(i):
        """One moment, please. The stamp takes ink, goes up, and comes down on the hero; what he wanted is void, and the counter shuts."""
        p = strike(i)
        one = strike(2)
        if i <= 5:
            p = {**p, "near": play(i, START, [(0, {}), (2, dict(near=one["near"])),
                                              (5, dict(near=added_all(one["near"], (0.05, -0.04, 0.12))))])["near"],
                 "near_shape": one["near_shape"] if i >= 2 else p["near_shape"]}
        gone = ((-1.75, 1.42, 2.93), (-0.6, -0.1, 0.72), (0.0, 1.0, 0.0))
        track = [(0, {}), (2, far(0, 0, -0.13)), (3, far(0, 0, -0.1)), (5, dict(far=((-0.42, 1.6, 3.9), (-0.3, -0.2, 0.93), f2))),
                 (7, dict(far=gone)),
                 (9, dict(far=added_all(gone, (0.42, 0.04, 0.42)))), (11, far(-0.05, 0, 0.1)), (13, {})]
        return {**p, **play(i, start, track), "mark": {8: 0.5, 9: 1.0, 10: 1.0, 11: 0.6}.get(i, 0.0)}

    def falls(i):
        """The feet slide out from under the counter, the forms fly up, and the sign turns: shut, for good."""
        p = fall(i, dict(sink=(0.4, 3.5, 2.5), lean=(0.0, 0.0)), boxed)
        if i <= 4:
            p = {**p, **play(i, start, [(0, {}), (2, far(0.3, 0.02, 0.1, (-0.6, -0.1, 0.8))), (4, dict(far=p["far"] if i == 4 else fall(4)["far"]))])}
        stand = ((-1.04, 1.18, 3.62), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0))
        slide = [(2, dict(loose=stand)), (4, dict(loose=((-1.04, 1.18, 3.55), (0, 0, 1.0), (1.0, 0, 0)))),
                 (8, dict(loose=((-1.04, 1.18, 3.55), (0, 0, 1.0), (1.0, 0, 0)))),
                 (10, dict(loose=((-1.7, 1.0, 2.6), (0.5, 0.1, 0.85), (0.85, 0, -0.5)))),
                 (12, dict(loose=((-1.75, 0.5, 0.5), (0.4, -0.88, -0.12), (-0.1, 0, 1.0)))),
                 (13, dict(loose=((-1.75, 0.48, 0.56), (0.42, -0.87, -0.04), (-0.05, 0, 1.0)))),
                 (15, dict(loose=((-1.75, 0.45, 0.42), (0.43, -0.87, -0.16), (-0.1, 0, 1.0))))]
        card = float(np.interp(i, [0, 10, 13, 14, 15], [0, 0, 196, 172, 180]))
        loose = play(i, dict(loose=stand), slide)["loose"] if i >= 2 else None
        return {**p, "loose": loose, "card": card, "slips": min(max((i - 7.5) / 7.5, 0.0), 1.0), "chips": 0.0}

    return dict(idle=idles, hit=hits, strike=strikes, fall=falls)[clip]


def added_all(spec, by):
    """A glove's place moved, its directions kept."""
    return (added(spec[0], *by), *spec[1:])


COUNTER_STUFFS = {
    **STUFFS,
    "felt": stuff((186, 120, 72), (64, 30, 14), 1.0, 0.4),
    "felt2": stuff((58, 46, 58), (16, 10, 18), 1.0, 0.2),
    "feltshine": stuff((244, 200, 146), (90, 50, 24), 0.9, 0.0, 0.0),
    "tie": stuff((64, 142, 196), (12, 38, 66), 1.0, 0.25),
    "tie2": stuff((26, 74, 116), (8, 24, 44), 1.0, 0.0, 0.5),
    "shut": stuff((196, 34, 44), (70, 6, 14), 1.0, 0.0, 0.5),
    "moss": stuff((92, 156, 104), (16, 50, 34), 1.0, 0.45),
    "moss2": stuff((62, 116, 84), (10, 38, 26), 1.0, 0.4),
    "panel2": stuff((128, 188, 128), (20, 62, 40), 1.0, 0.4),
    "blotter": stuff((226, 150, 120), (92, 38, 26), 1.0, 0.3),
    "knob": stuff((214, 96, 52), (80, 24, 10), 1.0, 0.35),
    "rubber": stuff((226, 48, 66), (84, 6, 18), 1.0, 0.1),
    "pencil": stuff((255, 206, 64), (110, 66, 6), 1.0, 0.0),
    "slip": stuff((255, 246, 226), (78, 60, 52), 0.6, 0.1),
    "slip2": stuff((250, 176, 158), (110, 44, 36), 1.0, 0.1),
    "mark": stuff((236, 48, 66), (206, 30, 48), 1.0, 0.0, 0.5, True),
}

# ---------------------------------------------------------------------------------------------------------------------
# The crowd: three of them around one table, all bidding, or all drawing at one sheet. The sheet over the edge has a line on it that climbs; it
# may be a price or a drawing.
# ---------------------------------------------------------------------------------------------------------------------
SIZE = 0.72  # of each of them, against the one who stands alone
TOP = 1.9  # how high the table is
SEEN = turn("z", -VIEW["yaw"])


def seen(right, away, up=0.0):
    """A place or a way given as the viewer sees it."""
    return (SEEN[:3, :3] @ v(right, away, up)).tolist()


def stood(right, away, lift):
    """The frame of one of them, in which 2.33 is as high as the table and `lift` above."""
    x, y, _ = seen(right, away)
    return move(x, y, TOP + lift - 2.33 * SIZE) @ scale(SIZE)


WHO = dict(a=stood(-0.98, -0.1, 0.04), b=stood(0.0, 0.75, 0.5), c=stood(1.02, -0.15, 0.0))


def spec(who, at, way, back):
    """A glove as the viewer sees it, in the lengths of the hall, for the frame of its owner."""
    at = np.linalg.inv(WHO[who]) @ np.append(seen(*at), 1)
    return tuple(at[:3].tolist()), tuple(seen(*way)), tuple(seen(*back))


def straw(f):
    """A lady's hat, with everything on it."""
    a = math.radians(1)
    wave = lambda q: q + np.stack([q[:, 2] * 0, q[:, 2] * 0, 0.12 * (q[:, 0] ** 2 + q[:, 1] ** 2) * np.cos(2 * np.arctan2(q[:, 1], q[:, 0]) + a)], 1)
    with f.shaped(wave):
        f.lathe("straw", [(0.44, 0.0), (0.98, -0.02), (1.02, 0.02), (0.98, 0.06), (0.5, 0.07)], 48, crease=60)
        f.lathe("lining", [(0.0, 0.28), (0.38, 0.26), (0.44, 0.0)][::-1], 32)
    f.lathe("straw", [(0.47, 0.05), (0.46, 0.2), (0.41, 0.36), (0.3, 0.43), (0.0, 0.45)], 40, crease=60)
    f.lathe("plum", [(0.49, 0.06), (0.505, 0.08), (0.495, 0.2), (0.465, 0.21)], 40)
    # An ostrich feather from the front over the crown and down behind, and flowers where it is pinned on
    spine = curve([(-0.42, -0.34, 0.26), (-0.36, -0.3, 0.72), (0.1, -0.22, 0.98), (0.62, -0.14, 0.86), (0.98, -0.1, 0.44), (0.92, -0.12, 0.2)], 26)
    f.tube("plume", spine, [0.05 + 0.2 * math.sin(math.pi * min(u * 1.15 + 0.06, 1.0)) ** 0.7 for u in np.linspace(0, 0.94, 26)], 16, flat=0.42,
           up=(0, 1, 0))
    f.tube("plume2", spine + v(0, -0.09, 0.02), np.linspace(0.028, 0.012, 26), 8)
    for x, y, z, r in ((-0.44, -0.3, 0.24, 0.13), (-0.28, -0.44, 0.22, 0.11), (-0.52, -0.1, 0.22, 0.11)):
        f.ball("rose", (x, y, z), (r, r, r * 0.9), 14)


def great_pencil(f):
    """Held at the origin, its point at the upper end."""
    hexed = dict(segs=6, smooth=False)
    f.rod("pencil", (0, 0, -0.75), (0, 0, 0.92), 0.17, **hexed)
    f.rod("band", (0, 0, -0.86), (0, 0, -0.74), 0.176, **hexed)
    f.rod("steel", (0, 0, -1.0), (0, 0, -0.86), 0.18, segs=18)
    f.rod("rubber", (0, 0, -1.2), (0, 0, -1.0), 0.16, 0.17, segs=18)
    f.rod("boxwood", (0, 0, 0.92), (0, 0, 1.24), 0.17, 0.06, **hexed)
    f.rod("ink", (0, 0, 1.24), (0, 0, 1.4), 0.06, 0.012, **hexed)


def small_pencil(f):
    """Between finger and thumb, as one writes."""
    with f.frame(np.linalg.inv(HELD) @ scale(1.12) @ aim((-0.62, -0.12, 0.94), (0.86, -0.1, -0.36), up=(0, 1, 0))):
        f.rod("ink", (0, 0, 0), (0, 0, 0.08), 0.01, 0.03, segs=8)
        f.rod("boxwood", (0, 0, 0.08), (0, 0, 0.22), 0.03, 0.07, segs=8)
        f.rod("rose", (0, 0, 0.22), (0, 0, 1.15), 0.07, segs=8)


def nothing(f):
    pass


def handle(f):
    """What makes spectacles a lorgnette."""
    f.rod("gilt", (-0.46, -0.6, -0.08), (-0.34, -1.12, -0.62), 0.035, 0.05, segs=10)
    f.ball("gilt", (-0.46, -0.6, -0.08), 0.07, 12)


STAVES, SKIRT = 12, 1.52


def tabled(p):
    """What is on the table, measured as it stands at rest, is where in the hall?"""
    down, fore, over = p["sink"]
    a, b = p["lean"]
    return about((-1.3 if a > 0 else 1.3, 0, 0), "y", -a) @ about((0, -1.3 if b > 0 else 1.3, 0), "x", b) @ (
        move(0, 0, TOP - down) @ turn("y", -fore) @ turn("x", over) @ move(0, 0, -TOP))


def even(path, n=30):
    """`n` places on a path, equally far from each other."""
    path = np.array(path, float)
    s = np.append(0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1)))
    return np.stack([np.interp(np.linspace(0, s[-1], n), s, path[:, k]) for k in range(path.shape[1])], 1)


# The sheet as seen from the side: how far out toward the viewer, and how high above the table. Then the same when the table has come down.
HANGS = even(curve([(-0.7, 0.03), (0.6, 0.03), (1.5, 0.045), (1.65, -0.01), (1.69, -0.14), (1.69, -0.6), (1.7, -1.1), (1.79, -1.28), (1.93, -1.26)],
                   60))
LIES = even(curve([(-0.7, 0.03), (0.6, 0.03), (1.5, 0.045), (1.67, -0.02), (2.0, -0.28), (2.2, -0.54), (2.16, -0.74), (2.2, -0.86)], 60))
WIDE = 0.86


def chart(f, p):
    """The line on it: `line` is how high its seven points are, 0..1 of the part that hangs down."""
    q = p["fallen"]
    path = HANGS * (1 - q) + LIES * q
    path = path + np.stack([p["sway"] * np.linspace(0, 1, 30) ** 6, np.zeros(30)], 1)
    ways = np.gradient(path, axis=0)
    ways /= np.linalg.norm(ways, axis=1)[:, None]
    s = np.linspace(0, 1, 30)

    def lay(q):  # x to the right, y from the lower end up, z out of the sheet
        t = 1 - q[:, 1]
        at = np.stack([np.interp(t, s, path[:, k]) for k in (0, 1)], 1)
        way = np.stack([np.interp(t, s, ways[:, k]) for k in (0, 1)], 1)
        out, up = at[:, 0] - way[:, 1] * q[:, 2], at[:, 1] + way[:, 0] * q[:, 2]
        return np.stack([q[:, 0], -out, up], 1)

    with f.frame(move(0, 0, TOP), SEEN):
        pts = np.stack([path[:, 0] * 0, -path[:, 0], path[:, 1]], 1)
        f.ribbon("paper", pts, 2 * WIDE, 0.03, side=(1, 0, 0))
        with f.shaped(lay), f.passing():  # what is on it throws no shadow, or the line would leave one where it was
            low, high = 0.05, 0.37
            for k in range(6):
                x = -0.7 + 0.28 * k
                for j in range(6):  # in pieces, so that it bends with the sheet
                    a, b = low + (high - low) * j / 6, low + (high - low) * (j + 1) / 6
                    f.plate("grid", [(x - 0.012, a), (x + 0.012, a), (x + 0.012, b), (x - 0.012, b)], 0.004, 0.02)
            for k in range(5):
                y = low + (high - low) * k / 4
                f.plate("grid", [(-0.7, y - 0.003), (0.7, y - 0.003), (0.7, y + 0.003), (-0.7, y + 0.003)], 0.004, 0.02)
            tall = 3.6  # a length along the sheet is so many times the 0..1 of its height
            fine = np.linspace(0, 6, 19)
            line = [v(-0.72 + 1.36 * k / 6, low + (high - low) * y) for k, y in zip(fine, np.interp(fine, range(7), p["line"]))]
            for a, b in zip(line, line[1:]):
                d = unit(np.append((b - a) * v(1, tall), 0))[:2] * 0.045
                side_ = v(-d[1], d[0])
                fit = lambda q: q * v(1, 1 / tall)
                f.plate("mark", [a - fit(d) - fit(side_), b + fit(d) - fit(side_), b + fit(d) + fit(side_), a - fit(d) + fit(side_)], 0.006, 0.035)


def table(f, p):
    deck = tabled(p)
    rock = tabled({**p, "sink": (0.0, 0.0, 0.0)})
    down = p["sink"][0]
    with f.frame(rock):
        f.lathe("mahogany", [(0.0, 0.0), (1.5, 0.0), (1.5, 0.1), (1.42, 0.17), (0.0, 0.17)], 48)
        half, h = SKIRT / 2, (SKIRT - down) / 2
        out = math.sqrt(max(half**2 - h * h, 0.0))
        with f.frame(move(0, 0, 0.17), scale(1, 1, 2 * h / SKIRT)):
            f.lathe("void", [(1.2, 0.0), (1.2, SKIRT)], 36)
        lean = math.degrees(math.atan2(out, h))
        for k in range(STAVES):  # each folds in the middle when the table comes down
            with f.frame(turn("z", 360 * (k + 0.5) / STAVES), move(1.32, 0, 0.17)):
                w = 1.32 * math.tan(math.pi / STAVES) * 1.01
                for lower in (True, False):
                    m = turn("y", lean) if lower else move(out, 0, h) @ turn("y", -lean)
                    with f.frame(m, turn("z", 90), turn("x", 90)):  # x along the rim, y up, z outward
                        f.plate("drum" if k % 2 else "drum2", [(-w, 0), (w, 0), (w, half), (-w, half)], 0.05)
                        for s in (-1, 1):
                            f.plate("gilt", [(s * w - 0.02, 0.0), (s * w + 0.02, 0.0), (s * w + 0.02, half), (s * w - 0.02, half)], 0.03, 0.03)
    with f.frame(deck):
        f.lathe("gilt", [(1.34, TOP - 0.24), (1.42, TOP - 0.23), (1.42, TOP - 0.17), (1.34, TOP - 0.16)], 48)
        f.lathe("mahogany", [(1.2, TOP - 0.2), (1.44, TOP - 0.17), (1.56, TOP - 0.13), (1.6, TOP - 0.08), (1.58, TOP - 0.01), (1.54, TOP),
                             (0.0, TOP)], 48)
        f.lathe("baize", [(0.0, TOP + 0.005), (1.42, TOP + 0.005), (1.43, TOP - 0.02)][::-1], 48)
        chart(f, p)


LINE = (0.1, 0.34, 0.24, 0.55, 0.45, 0.78, 0.96)
CRASH = (0.1, 0.34, 0.24, 0.55, 0.42, 0.3, 0.02)
BELOW = (0.7, 0.8, 0.6, 0.66, 0.4, 0.2, 0.02)

# The hands that are not where the body has them
BID = spec("b", (-0.98, 0.35, 4.22), (0.02, 0.05, 1.0), (0.35, 0.93, 0.0))
BEHIND = spec("b", (0.5, 1.15, 2.12), (-0.95, -0.1, -0.05), (0.0, -0.3, 0.95))
WRITES = spec("c", (0.95, -1.0, 2.28), (-0.92, -0.2, -0.22), (-0.3, -0.25, 0.9))
HOLDS = spec("c", (2.0, -0.5, 2.2), (-0.62, 0.1, 0.78), (0.55, -0.55, 0.62))
ON_PAPER = spec("a", (-0.12, -0.62, 2.34), (-0.92, -0.3, -0.1), (-0.12, -0.12, 1.0))
CROWD = dict(
    a={**REST, "near": ON_PAPER, "knock": 1.1},
    b={**REST, "far": BID, "far_shape": ONE, "near": BEHIND, "near_shape": FLAT, "tie": 7.0},
    c={**REST, "far": WRITES, "far_shape": PINCH, "near": HOLDS, "near_shape": PINCH, "hat_tilt": (9.0, 4.0, 10.0), "tie": 4.0},
)
CROWD_REST = dict(sink=(0.0, 0.0, 0.0), lean=(0.0, 0.0), sway=0.0, line=LINE, fallen=0.0)


def crowd(**change):
    p = {**CROWD_REST, **change}
    f = Foe()
    table(f, p)
    for k, tool, wear, bow in (("b", nothing, topper, ("tie", "tie2")), ("a", great_pencil, bowler, ("sky", "sky2")),
                               ("c", small_pencil, straw, ("plum", "plum2"))):
        q = {**CROWD[k], **p.get(k, {})}
        lit = None
        if p["sink"][0] > 0:  # among the ruins the shade is asked for above them all, for the three at rest would throw theirs on it
            lit = move(0, 0, 6)
        with f.frame(WHO[k]):
            person(f, q, tool, wear, lit, bow)
            if k == "c":
                with f.frame(tilted(q["specs"], q["specs_tilt"])):
                    handle(f)
    return f


def at_rest(k, i):
    """One of the three, waiting: the hats tip back in turn, as if one thought went around the table."""
    w = i / 24 * TAU
    way, first = dict(a=(1, 0.5), b=(-1, 8.0), c=(0.7, 15.0))[k]
    s, late, later = way * math.sin(w), way * math.sin(w - 0.7), way * math.sin(w - 1.4)
    think = bump(i, first, first + 8.5)
    p = CROWD[k]
    up = lambda name, z: (added(p[name][0], 0, 0, z), *p[name][1:])
    q = dict(hat=added(p["hat"], 0.05 * think, 0, 0.025 * s + 0.07 * think), hat_tilt=added(p["hat_tilt"], -14 * think, 0, 0),
             specs=added(p["specs"], 0, 0, 0.02 * late),
             specs_tilt=added(p["specs_tilt"], -4 * think, 0, 0), collar=added(p["collar"], 0, 0, 0.018 * later), near=up("near", 0.015 * s),
             far=up("far", 0.03 * later))
    if k == "b":  # his bid: one, and for a while two
        more = bump(i, 3.0, 21.0) ** 0.5
        q["far_shape"] = tuple(tuple(a + (b - a) * more for a, b in zip(x, y)) for x, y in zip(ONE, TWO))
    if k == "c":  # she writes it down
        r = 0.05 * math.sin(4 * w) * bump(i, 1.0, 13.0)
        q["far"] = (added(p["far"][0], -0.5 * r, r, 0.02 * abs(math.sin(2 * w))), *p["far"][1:])
    return q


def onto(k, p):
    """A pose of the body for hat, spectacles and collar, taken over by one of the three."""
    mine = {**CROWD[k], **at_rest(k, 0)}
    return {n: tuple(a + b - c for a, b, c in zip(p[n], mine[n], START[n])) for n in ("hat", "hat_tilt", "specs", "specs_tilt", "collar",
                                                                                      "collar_tilt")}


def crowd_idle(i):
    return dict(sway=0.05 * math.sin(i / 24 * TAU), **{k: at_rest(k, i) for k in "abc"})


def crowd_plays(i, tracks, **fixed):
    """The hands of the three, each on its own track."""
    return {k: play(i, {**CROWD[k], **at_rest(k, 0)}, poses, **fixed.get(k, {})) for k, poses in tracks.items()}


def crowd_hit(i):
    """One blow for three: the hats go up one after the other, and everybody grasps for his own."""
    body = {k: onto(k, hit(min(i * q, 7) if i < 7 else 7)) for k, q in (("a", 1.0), ("b", 0.92), ("c", 0.84))}
    a = [(0, {}), (1, dict(far=((-0.6, 1.2, 2.95), (-0.5, -0.1, 0.85), (-0.05, 1.0, 0.05)),
                           near=spec("a", (0.12, -0.7, 2.6), (-0.6, -0.2, 0.7), (0.3, -0.5, 0.7)))), (4, {}), (7, {})]
    b = [(0, {}), (2, dict(far=spec("b", (-0.72, 0.4, 4.15), (0.5, 0.0, 0.86), (0.35, 0.93, 0.0)), far_shape=OPEN,
                           near=spec("b", (0.92, 0.2, 2.75), (-0.5, 0.0, 0.85), (0.8, -0.3, 0.3)), near_shape=OPEN)),
         (4, dict(far=spec("b", (-0.62, 0.4, 4.1), (0.45, 0.0, 0.9), (0.35, 0.93, 0.0)), far_shape=PINCH)), (7, {})]
    c = [(0, {}), (2, dict(near=spec("c", (2.0, -0.5, 2.5), (-0.45, 0.0, 0.88), (0.8, -0.5, 0.2)), near_shape=OPEN,
                           far=spec("c", (1.08, -0.85, 2.6), (-0.8, -0.2, 0.5), (0.4, -0.4, 0.8)))),
         (4, dict(near=spec("c", (1.98, -0.45, 2.75), (-0.5, 0.05, 0.85), (0.8, -0.5, 0.2)), near_shape=PINCH)), (7, {})]
    hands = crowd_plays(i, dict(a=a, b=b, c=c))
    rest = play(i, CROWD_REST, [(0, {}), (1, dict(lean=(-5.0, -1.0), sway=0.22)), (3, dict(lean=(1.5, 0.0), sway=-0.12)), (5, dict(sway=0.06)),
                                (7, {})])
    return {**rest, **{k: {**hands[k], **body[k]} for k in "abc"}}


def crowd_strike(i):
    """Going once, going twice: the bid goes up, all lean back, and the pencil comes down on the hero while every free finger points at him. The
    line on the sheet falls to the bottom."""
    lone = strike(i)
    body = {k: onto(k, lone) for k in "abc"}
    back = [0.13 * bump(i, 4, 11) * q for q in seen(1, 0)]  # the pencil is longer than a gavel
    a = [(0, {}), (3, dict(near=spec("a", (0.02, -0.6, 2.34), (-0.92, -0.3, 0.0), (-0.12, -0.12, 1.0)))),
         (7, dict(near=spec("a", (-0.18, -0.75, 2.42), (-0.98, -0.1, 0.12), (-0.05, -0.5, 0.86)), near_shape=ONE)),
         (9, dict(near=spec("a", (-0.18, -0.75, 2.42), (-0.98, -0.1, 0.12), (-0.05, -0.5, 0.86)), near_shape=ONE)), (12, {}), (13, {})]
    up = spec("b", (-0.9, 0.4, 4.3), (0.12, 0.05, 1.0), (0.35, 0.93, 0.0))
    points = spec("b", (-0.62, 0.1, 4.02), (-0.97, -0.1, -0.12), (-0.1, 0.35, 0.93))
    b = [(0, {}), (2, dict(far=up, far_shape=ONE)), (4, dict(far=up, far_shape=TWO)), (5, dict(far=up, far_shape=TWO)),
         (7, dict(far=points, far_shape=ONE)), (9, dict(far=points, far_shape=ONE)),
         (11, dict(far=added_all(BID, (0, 0, -0.1)))), (13, {})]
    jab = spec("c", (0.75, -0.9, 2.55), (-0.95, -0.2, 0.1), (-0.1, -0.5, 0.86))
    c = [(0, {}), (4, dict(far=spec("c", (1.1, -0.85, 2.7), (-0.8, -0.2, 0.5), (0.3, -0.4, 0.85)))), (7, dict(far=jab)), (9, dict(far=jab)), (12, {}),
         (13, {})]
    hands = crowd_plays(i, dict(a=a, b=b, c=c), a=dict(bang=lone["bang"], far=added_all(lone["far"], back)))
    rest = play(i, CROWD_REST, [(0, {}), (5, dict(lean=(-3.0, 0.0), sway=-0.06)), (6, dict(line=LINE)), (7, dict(lean=(4.0, 0.0), sway=0.2)),
                                (8, dict(line=CRASH, lean=(3.0, 0.0))), (10, dict(line=CRASH)), (13, {})])
    return {**rest, **{k: {**hands[k], **body[k]} for k in "abc"}}


def crowd_fall(i):
    """Sold out. All hands go up, the table folds like a paper lantern, the pencil sticks in the floor, and the hats come down one on top of the
    other, with one finger still bidding."""
    end = dict(sink=(0.86, 2.0, 1.0))
    deck = tabled({**CROWD_REST, **end})

    def put(k, right, away, z):  # on the fallen table, z above it, in the lengths of `k`
        at = deck @ np.append(seen(right, away, TOP + z), 1)
        return tuple((np.linalg.inv(WHO[k]) @ at)[:3].tolist())

    lies = lambda k, at, way, back: (put(k, *at), tuple(seen(*way)), tuple(seen(*back)))
    blow = {k: onto(k, fall(2)) for k in "abc"}
    back, over = (0.35, 0.93, 0.0), (-0.3, -0.93, 0.0)
    a = [(0, {}), (2, dict(**blow["a"], far=((-0.7, 1.36, 3.0), (-0.6, -0.1, 0.8), (-0.05, 1.0, 0.05)), far_shape=OPEN,
                           near=spec("a", (0.1, -0.7, 2.7), (-0.2, 0.0, 1.0), over), near_shape=OPEN)),
         (4, dict(hat=moved("hat", 0.1, 0, 0.42), hat_tilt=(-8.0, 6.0, 14.0), far=spec("a", (-1.95, 0.2, 3.0), (-0.25, 0.0, 1.0), back),
                  far_shape=OPEN, near=spec("a", (-0.1, -0.7, 2.5), (-0.1, 0.0, 1.0), over), near_shape=OPEN)),
         (6, dict(hat=moved("hat", 0.1, 0, 0.3), hat_tilt=(4.0, -4.0, 14.0), far=spec("a", (-1.95, 0.2, 2.7), (0.15, 0.0, 1.0), back), far_shape=OPEN,
                  near=spec("a", (-0.1, -0.7, 2.8), (0.2, 0.0, 1.0), over), near_shape=OPEN)),
         (8, dict(hat=moved("hat", 0.1, 0, 0.2))),
         (10, dict(hat=put("a", 0.1, -0.1, 0.1), hat_tilt=(3.0, -4.0, 14.0), specs=put("a", -0.72, -0.75, 0.3), specs_tilt=(4.0, 14.0, 20.0),
                   collar=put("a", -0.62, 0.2, 0.05), collar_tilt=(8.0, 10.0, 16.0),
                   far=lies("a", (-0.95, -0.6, 0.18), (-0.95, -0.2, -0.24), (-0.25, 0.0, 0.95)), far_shape=FLAT,
                   near=lies("a", (0.55, -1.0, 0.2), (-0.96, -0.2, -0.05), (-0.1, 0.1, 1.0)), near_shape=FLAT)),
         (15, dict(hat=put("a", 0.1, -0.1, 0.04), hat_tilt=(1.0, 2.0, 14.0), specs=put("a", -0.72, -0.75, 0.24), specs_tilt=(10.0, 18.0, 20.0),
                   collar=put("a", -0.62, 0.2, 0.02), collar_tilt=(8.0, 14.0, 16.0),
                   far=lies("a", (-0.95, -0.6, 0.14), (-0.92, -0.2, -0.36), (-0.35, 0.0, 0.95)), far_shape=FLAT,
                   near=lies("a", (0.55, -1.0, 0.14), (-0.98, -0.2, 0.0), (-0.1, 0.1, 1.0)), near_shape=CLASP))]
    b = [(0, {}), (2, dict(**blow["b"], far=spec("b", (-0.72, 0.4, 4.15), (0.4, 0.0, 0.9), back), far_shape=OPEN,
                           near=spec("b", (0.85, 0.2, 2.9), (0.1, 0.0, 1.0), over), near_shape=OPEN)),
         (4, dict(hat=moved("hat", 0.05, 0, 0.3), hat_tilt=(-4.0, -8.0, 14.0), far=spec("b", (-0.85, 0.4, 3.9), (-0.2, 0.0, 1.0), back),
                  far_shape=OPEN, near=spec("b", (0.8, 0.2, 3.1), (0.3, 0.0, 1.0), over), near_shape=OPEN)),
         (6, dict(hat=moved("hat", 0.05, 0, 0.34), hat_tilt=(4.0, 6.0, 14.0), far=spec("b", (-0.8, 0.4, 3.6), (0.2, 0.0, 1.0), back), far_shape=OPEN,
                  near=spec("b", (0.8, 0.2, 2.8), (-0.1, 0.0, 1.0), over), near_shape=OPEN)),
         (9, dict(hat=moved("hat", 0.05, 0, 0.3), hat_tilt=(-3.0, -4.0, 14.0))),
         (10, dict(specs=put("b", 0.02, -0.95, 0.36), specs_tilt=(2.0, -8.0, 14.0), collar=put("b", 0.1, 0.55, 0.05), collar_tilt=(4.0, 0.0, 14.0),
                   far=lies("b", (-1.0, 0.3, 0.5), (0.0, 0.0, 1.0), back), far_shape=ONE,
                   near=lies("b", (0.95, 0.3, 0.3), (0.7, -0.3, 0.3), (0.0, 0.0, 1.0)), near_shape=FLAT)),
         (11.5, dict(hat=put("b", 0.08, -0.1, 0.46), hat_tilt=(-2.0, 4.0, 14.0))),
         (13, dict(far=lies("b", (-1.0, 0.3, 0.5), (0.05, 0.0, 1.0), back), far_shape=ONE)),
         (15, dict(hat=put("b", 0.08, -0.1, 0.4), hat_tilt=(3.0, -5.0, 14.0), specs=put("b", 0.02, -0.95, 0.26), specs_tilt=(8.0, -12.0, 14.0),
                   collar=put("b", 0.1, 0.55, 0.02), collar_tilt=(4.0, 0.0, 14.0),
                   far=lies("b", (-1.0, 0.3, 0.42), (-0.35, 0.0, 0.94), back),
                   far_shape=((36, 66, 70), (24, 50, 2), (80, 104, 0), (82, 104, 0), (84, 104, 0)),
                   near=lies("b", (0.95, 0.3, 0.2), (0.85, -0.3, -0.12), (0.12, 0.0, 1.0)), near_shape=FLAT))]
    c = [(0, {}), (2, dict(**blow["c"], far=spec("c", (1.0, -0.8, 2.9), (-0.1, 0.0, 1.0), back), far_shape=OPEN,
                           near=spec("c", (1.8, -0.4, 2.7), (0.0, 0.0, 1.0), over), near_shape=OPEN)),
         (4, dict(hat=moved("hat", 0.1, 0, 0.5), hat_tilt=(6.0, 8.0, 10.0), far=spec("c", (0.95, -0.8, 2.7), (0.25, 0.0, 1.0), back), far_shape=OPEN,
                  near=spec("c", (1.92, -0.4, 2.95), (-0.25, 0.0, 1.0), over), near_shape=OPEN)),
         (6, dict(hat=moved("hat", 0.1, 0, 0.66), hat_tilt=(-4.0, -8.0, 10.0), far=spec("c", (0.95, -0.8, 2.9), (-0.2, 0.0, 1.0), back),
                  far_shape=OPEN, near=spec("c", (1.86, -0.4, 2.65), (0.0, 0.0, 1.0), over), near_shape=OPEN)),
         (10, dict(hat=moved("hat", -0.35, 0.6, 0.72), hat_tilt=(-6.0, 6.0, 10.0), specs=put("c", 0.86, -0.75, 0.36), specs_tilt=(4.0, -10.0, 10.0),
                   collar=put("c", 0.78, 0.2, 0.05), collar_tilt=(6.0, -8.0, 16.0),
                   far=lies("c", (1.5, -0.7, 0.2), (0.75, -0.5, -0.3), (0.3, -0.1, 0.95)), far_shape=FLAT,
                   near=lies("c", (1.35, 0.1, 0.25), (0.9, -0.1, -0.1), (0.1, 0.1, 1.0)), near_shape=FLAT)),
         (13.5, dict(hat=put("c", 0.06, -0.1, 1.2), hat_tilt=(-4.0, -5.0, 10.0))),
         (14.2, dict(hat=put("c", 0.06, -0.1, 1.27), hat_tilt=(3.0, 4.0, 10.0))),
         (15, dict(hat=put("c", 0.06, -0.1, 1.18), hat_tilt=(-7.0, 7.0, 10.0), specs=put("c", 0.86, -0.75, 0.25), specs_tilt=(10.0, -16.0, 10.0),
                   collar=put("c", 0.78, 0.2, 0.02), collar_tilt=(6.0, -8.0, 16.0),
                   far=lies("c", (1.35, -0.7, 0.14), (0.7, -0.5, -0.5), (0.45, -0.2, 0.85)), far_shape=FLAT,
                   near=lies("c", (1.25, 0.1, 0.16), (0.93, -0.1, -0.2), (0.2, 0.1, 1.0)), near_shape=FLAT))]
    # What is not said again stays as it was said last
    full = lambda k, poses: [(n, {name: next((q[name] for m, q in reversed(poses[: j + 1]) if name in q),
                                             ({**CROWD[k], **at_rest(k, 0)})[name]) for name in {x for _, q in poses for x in q}})
                             for j, (n, _) in enumerate(poses)]
    hands = crowd_plays(i, dict(a=full("a", a), b=full("b", b), c=full("c", c)), a=dict(loose=pencilled(i)), c=dict(loose=None))
    rest = play(i, CROWD_REST, [(0, {}), (2, dict(lean=(-5.0, 0.0), sway=0.25)), (4, dict(line=LINE, sway=-0.1)), (7, dict(line=CRASH, sway=0.05)),
                                (9, dict(**end, fallen=1.0, line=BELOW)), (10, dict(sink=(0.8, 1.0, 1.0), fallen=1.0, line=BELOW)),
                                (11, dict(**end, fallen=1.0, line=BELOW)), (15, dict(**end, fallen=1.0, line=BELOW))])
    return {**rest, **hands}


def pencilled(i):
    """The great pencil, let go: it turns over once and sticks in the floor."""
    if i < 2:
        return None
    where = lambda right, away, z, way: (tuple((np.linalg.inv(WHO["a"]) @ np.append(seen(right, away, z), 1))[:3].tolist()), tuple(seen(*way)),
                                         tuple(seen(0.0, 1.0, 0.0)))
    k = 1.12 * SIZE
    stuck = lambda lean: where(-2.05 - 1.3 * k * math.sin(math.radians(lean)) * -1, 0.1, 1.3 * k * math.cos(math.radians(lean)),
                               (-math.sin(math.radians(lean)), 0.0, -math.cos(math.radians(lean))))
    poses = [(2, dict(g=where(-2.0, 0.4, 3.5, (0.3, 0.0, 0.95)))), (3.5, dict(g=where(-2.05, 0.3, 3.7, (0.95, 0.0, 0.3)))),
             (5, dict(g=where(-2.0, 0.2, 2.8, (0.7, 0.0, -0.7)))), (7, dict(g=stuck(14.0))),
             (8, dict(g=stuck(24.0))), (9, dict(g=stuck(15.0))), (10, dict(g=stuck(21.0))), (12, dict(g=stuck(18.0))), (15, dict(g=stuck(18.0)))]
    return play(i, dict(g=where(-2.0, 0.4, 3.5, (0.3, 0.0, 0.95))), poses)["g"]


CROWD_STUFFS = {
    **{k: COUNTER_STUFFS[k] for k in ("felt", "felt2", "feltshine", "rubber", "pencil", "mark")}, **STUFFS,
    "silk": stuff((96, 108, 128), (18, 20, 34), 1.0, 0.3, 1.0),
    "straw": stuff((255, 220, 140), (110, 68, 16), 1.0, 0.3),
    "plum": stuff((172, 92, 188), (56, 18, 66), 1.0, 0.25),
    "plum2": stuff((104, 40, 120), (40, 10, 50), 1.0, 0.0, 0.5),
    "sky": stuff((64, 142, 196), (12, 38, 66), 1.0, 0.25),
    "sky2": stuff((26, 74, 116), (8, 24, 44), 1.0, 0.0, 0.5),
    "plume": stuff((240, 132, 168), (100, 24, 56), 1.0, 0.35),
    "plume2": stuff((255, 226, 226), (120, 60, 80), 0.8, 0.0, 0.4),
    "rose": stuff((226, 52, 72), (84, 8, 22), 1.0, 0.2),
    "drum": stuff((86, 116, 184), (18, 26, 62), 1.0, 0.45),
    "drum2": stuff((112, 146, 208), (22, 34, 76), 1.0, 0.4),
    "grid": stuff((150, 190, 214), (120, 160, 190), 1.0, 0.0, 0.0),
}


# ---------------------------------------------------------------------------------------------------------------------
# The grille: who sits behind brass bars and pays out. The counter is a safe, the hat an eyeshade, and money goes over it by the shovel.
# ---------------------------------------------------------------------------------------------------------------------
EXTRA |= {"Y": ([[(0, 1), (0.3, 0.5), (0.6, 1)], [(0.3, 0.5), (0.3, 0)]], 0.6)}
CAGE = ((-1.2, 1.12), (-1.2, -0.05), (-0.45, -1.2), (0.55, -1.2), (0.55, 1.12))
RAIL = 4.42  # how high the bars go
IN_CAGE = move(0.1, -0.2, 0)  # he sits where the window is


def eyeshade(f):
    """A band around no head, and green celluloid against the light."""
    with f.frame(move(0, 0, 0.12)):
        f.lathe("felt2", [(0.5, -0.32), (0.53, -0.32), (0.54, -0.12), (0.5, -0.12)], 40, crease=60)
        f.lathe("celluloid", [(0.52, -0.2), (0.8, -0.22), (1.0, -0.29), (1.01, -0.26), (0.8, -0.18), (0.52, -0.15)], 36, crease=60, arc=(96, 264))
        f.lathe("moss2", [(0.98, -0.3), (1.03, -0.3), (1.03, -0.24), (0.98, -0.24)], 36, crease=60, arc=(96, 264))


def coin(f, r=0.17):
    f.lathe("gilt", [(0.0, -0.03), (r, -0.03), (r, 0.03), (0.0, 0.03)], 18)
    f.lathe("weld", [(0.0, 0.034), (r * 0.7, 0.034), (r * 0.7, 0.04), (0.0, 0.042)], 14)


def scoop(f, full):
    """A money shovel as the banks have them. It lies along z, open at the far end, and x is up."""
    turned(f, "knob", (0, 0, -0.5), (0, 0, 0.5), [(0.04, 0), (0.12, 0.05), (0.13, 0.14), (0.08, 0.24), (0.1, 0.55), (0.085, 0.8), (0.12, 0.92),
                                                  (0.1, 1.0)], 18)
    f.lathe("gilt", [(0.0, 0.48), (0.12, 0.48), (0.12, 0.6), (0.0, 0.6)], 18)
    with f.frame(move(-0.12, 0, 0.58)):
        f.block("copper", (0.06, 0.8, 0.82), (0, 0, 0.42), 0.01)
        for s in (-1, 1):
            with f.frame(move(0, s * 0.4, 0), turn("x", 90), turn("z", 90)):
                f.plate("copper2", [(0.0, -0.03), (0.82, -0.03), (0.55, -0.26), (0.0, -0.34)], 0.05)
        f.block("copper2", (0.34, 0.8, 0.05), (0.15, 0, 0.02), 0.01)
        with f.frame(move(0.03, 0, 0.36), scale(max(full, NONE))):  # what is on it
            for i, (y, z, up, lean, over) in enumerate(((-0.2, -0.22, 0.05, 8, 0), (0.2, -0.2, 0.05, -6, 10), (-0.2, 0.14, 0.05, 0, -8),
                                                        (0.18, 0.18, 0.05, 6, 6), (0.0, -0.02, 0.09, -10, 4),
                                                        (-0.1, -0.16, 0.15, 14, -10), (0.12, 0.04, 0.16, -12, 12), (0.0, -0.06, 0.24, 6, -14),
                                                        (-0.02, 0.34, 0.06, 0, 14))):
                with f.frame(move(up, y, z), turn("y", 90 + lean), turn("x", over)):
                    coin(f)


def paid(f, p):
    """Coins in the air: `toss` off the shovel in the strike, which are gone at the end of it, `spill` out of the safe, which lie about."""
    a, b = p["toss"], p["spill"]
    rng = np.random.default_rng(3)
    for i in range(16):
        u = rng.uniform(-1, 1, 6)
        if b > 0:
            start = (boxed(p) @ v(-1.0 + 0.2 * u[0], -0.72 + 0.2 * u[1], 1.3 + 0.5 * u[2], 1))[:3]
            right, away = -2.5 + 0.3 * i + 0.12 * u[3], -1.02 + 0.16 * u[4]
            end = v(*seen(right, away, 0.035))
            q = min(max(b * 1.7 - 0.045 * ((i * 5) % 16), 0.0), 1.0)
            hop = 0.35 * max(math.sin(math.pi * min(max((q - 0.75) * 4, 0), 1)), 0)  # once more, when it has met the floor
            at = start + (end - start) * q + v(0, 0, 4 * (0.45 + 0.2 * u[5]) * q * (1 - q) + hop)
            size, tip = 1.0 if q > 0 else 0.0, 360 * q * (1 if i % 2 else -1)
        else:
            start = v(*seen(-3.0 + 0.25 * u[0], -0.1 + 0.2 * u[1], 3.4 + 0.12 * u[2]))
            fly = v(*seen(0.08 + 0.1 * u[3], -0.05 + 0.03 * u[4], 0.4 + 0.12 * u[5]))
            at = start + fly * a - v(0, 0, 0.056 * a * a)
            at[2] = max(at[2], 0.05)
            size, tip = 0.0 if a <= 0 else min(1.0, (7.0 - a) / 2.0), 130 * a * (1 if i % 2 else -1)
        if size <= 0.02:  # inside the safe
            at, size = v(-0.4, 0, 1.4), NONE
        with f.passing(move(*at), turn("z", 60 * u[1]), turn("y", tip), scale(size)):
            coin(f, 0.15)


def money(f, r, n):
    """A pile of coins, not quite straight."""
    for k in range(n):
        with f.frame(move(0.02 * math.sin(2.4 * k), 0.02 * math.cos(3.1 * k), 0.035 + 0.07 * k)):
            f.lathe("gilt", [(0.0, -0.033), (r, -0.033), (r, 0.025), (0.0, 0.025)], 18)


def bars(f, p):
    """The grille stands on the counter: posts at the corners, a window with a round arch toward who wants to be paid, bars for the rest."""
    post = lambda x, y, to=RAIL, r=0.06: turned(f, "brass", (x, y, 2.33), (x, y, to),
                                                [(r * 1.7, 0), (r * 1.7, 0.03), (r, 0.05), (r, 0.94), (r * 1.6, 0.96), (r * 1.6, 1.0)], 14)
    top = lambda a, b, z, r: f.rod("brass", (*a, z), (*b, z), r, segs=12)
    inner = wider(CAGE, -0.06)
    with f.frame(about((0.3, 0, 2.33), "y", p["rack"]), about((0, 0, 2.33), "x", 0.4 * p["rack"])):
        for q in inner[:4]:
            post(*q)
            f.ball("gilt", (*q, RAIL + 0.13), 0.1, 14)
        for a, b in zip(inner[:3], inner[1:4]):
            top(a, b, RAIL, 0.055)
        for (a, b), n, low in (((inner[0], inner[1]), 4, 2.33), ((inner[2], inner[3]), 4, 3.42)):
            top(a, b, max(low, 2.36), 0.04)
            for k in range(n):
                t = (k + 1) / (n + 1)
                x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                f.rod("brass", (x, y, low), (x, y, RAIL), 0.032, segs=10)
        m, long = side(1, 0.0, 0.0, inner)
        with f.frame(m):  # the window
            r = long / 2 - 0.1
            spring = 3.72
            f.tube("gilt", [(-r, 2.33, 0), *[(-r, 2.33 + (spring - 2.33) * k / 5, 0) for k in range(1, 6)],
                            *[(r * math.cos(a), spring + r * math.sin(a), 0) for a in np.linspace(math.pi, 0, 17)[1:-1]],
                            *[(r, spring - (spring - 2.33) * k / 5, 0) for k in range(6)]], 0.05, 12, up=(0, 0, 1))
            for a in (150, 125, 55, 30):  # bars between the arch and the rail
                x = r * math.cos(math.radians(a))
                f.rod("brass", (x, spring + r * math.sin(math.radians(a)), 0), (x, RAIL, 0), 0.028, segs=10)
            with f.frame(move(0, RAIL + 0.06, 0.05)):
                f.plate("lake", [(-0.5, -0.2), (0.5, -0.2), (0.5, 0.14), (0.28, 0.27), (-0.28, 0.27), (-0.5, 0.14)], 0.07)
                f.plate("gilt", [(-0.55, -0.25), (0.55, -0.25), (0.55, 0.17), (0.3, 0.32), (-0.3, 0.32), (-0.55, 0.17)], 0.05, -0.02)
                with f.frame(move(0, -0.13, 0.04)):
                    word(f, "linen2", "PAY", 0.29, 0.24, 0.3)


def ball_foot(f):
    f.lathe("iron", [(0.0, 0.0), (0.12, 0.02), (0.2, 0.12), (0.21, 0.2), (0.17, 0.3), (0.1, 0.35), (0.16, 0.38), (0.16, KNEE), (0.0, KNEE)], 20)


def safe(f, p):
    deck = boxed(p)
    splayed(f, p, deck, ((-0.98, 0.9), (-0.98, 0.05), (-0.34, -0.9), (0.32, -0.9), (0.32, 0.9)), KNEE, ball_foot)
    with f.frame(deck):
        f.plate("claret2", wider(CAGE, 0.05), 0.16, KNEE + 0.06)
        f.plate("claret", CAGE, 1.5, 1.4)
        for z in (KNEE + 0.17, 2.08):
            f.plate("gilt", wider(CAGE, 0.035), 0.05, z)
        for k in (0, 2):  # gold lines and rivets
            m, long = side(k, 1.4, poly=CAGE)
            with f.frame(m):
                w, h = long / 2 - 0.14, 0.5
                f.plate("claret3", [(-w, -h), (w, -h), (w, h), (-w, h)], 0.02, 0.005)
                for a, b in (((-w, -h), (w, -h)), ((w, -h), (w, h)), ((w, h), (-w, h)), ((-w, h), (-w, -h))):
                    f.rod("gilt", (*a, 0.015), (*b, 0.015), 0.022, segs=8)
                f.rivets("gilt", [(s * (w - 0.12), t * (h - 0.12), 0.01) for s in (-1, 1) for t in (-1, 1)], 0.05)
        m, long = side(1, 1.4, poly=CAGE)
        with f.frame(m):  # its door, and what is behind it
            w, h = long / 2 - 0.1, 0.56
            f.plate("void", [(-w, -h), (w, -h), (w, h), (-w, h)], 0.02, 0.01)
            with f.frame(turn("x", -90)):
                for x, n in ((-0.4, 5), (-0.05, 9), (0.3, 7)):
                    pile = move(x, 0, -0.53) @ scale(1, 0.22, 1)
                    with f.passing(pile, lit=move(0, 0, 5) @ m @ turn("x", -90) @ pile):  # gold shines, also behind a closed door
                        money(f, 0.16, n)
            with f.frame(move(-w, 0, 0.03), turn("y", -p["door"]), move(w, 0, 0.0)):
                f.plate("claret3", [(-w, -h), (w, -h), (w, h), (-w, h)], 0.1, 0.05)
                for a, b in (((-w, -h), (w, -h)), ((w, -h), (w, h)), ((w, h), (-w, h)), ((-w, h), (-w, -h))):
                    f.rod("gilt", (0.93 * a[0], 0.93 * a[1], 0.1), (0.93 * b[0], 0.93 * b[1], 0.1), 0.024, segs=8)
                with f.frame(move(-0.12, 0.05, 0.1)):
                    f.lathe("steel", [(0.0, 0.0), (0.27, 0.0), (0.27, 0.05), (0.2, 0.09), (0.0, 0.09)], 30)
                    f.lathe("gilt", [(0.0, 0.09), (0.11, 0.09), (0.09, 0.17), (0.0, 0.18)], 20)
                    for k in range(12):
                        a = math.radians(30 * k)
                        f.rod("ink", (0.2 * math.cos(a), 0.2 * math.sin(a), 0.075), (0.25 * math.cos(a), 0.25 * math.sin(a), 0.055), 0.014, segs=6)
                with f.frame(move(0.36, 0.05, 0.1), turn("z", 25 + p["crank"])):  # the handle with three arms
                    f.lathe("gilt", [(0.0, 0.0), (0.08, 0.0), (0.08, 0.12), (0.0, 0.13)], 16)
                    for k in range(3):
                        a = math.radians(120 * k)
                        f.rod("gilt", (0, 0, 0.09), (0.2 * math.cos(a), 0.2 * math.sin(a), 0.09), 0.028, segs=8)
                        f.ball("gilt", (0.2 * math.cos(a), 0.2 * math.sin(a), 0.09), 0.048, 10)
        f.plate("mahogany", wider(CAGE, 0.1), 0.08, 2.16)
        f.plate("mahogany", wider(CAGE, 0.2), 0.12, 2.26)
        f.plate("blotter", wider(CAGE, 0.02), 0.02, 2.325)
        with f.frame(move(-1.22, -0.74, 2.33)):
            money(f, 0.16, 4)
        with f.frame(move(-0.98, 0.42, 2.33)):
            money(f, 0.17, 8)
        with f.frame(move(-0.98, 0.8, 2.33)):
            money(f, 0.17, 5)
        bars(f, p)
    paid(f, p)


OFFERED = ((-1.2, 1.5, 2.8), (0.32, -0.36, 0.88), (0.0, -0.92, -0.39))
AT_GRILLE = dict(far=OFFERED, toss=0.0, spill=0.0, full=1.0, door=0.0, crank=0.0, rack=0.0)


def cashier(**change):
    p = {**REST, **AT_GRILLE, **change, "knock": 1.35}
    f = Foe()
    safe(f, p)
    with f.frame(IN_CAGE):
        person(f, p, lambda f: scoop(f, p["full"]), eyeshade, move(0, 0, 6) if p["sink"][0] > 0 else None)
    return f


def paying(clip):
    """The body's clips, with the hand that holds the shovel going its own ways."""
    (f0, f1, f2), start = OFFERED, {**START, **AT_GRILLE}
    far = lambda x, y, z, way=f1: dict(far=((f0[0] + x, f0[1] + y, f0[2] + z), way, f2))

    def idles(i):
        s = math.sin(i / 24 * TAU - 1.4)
        return {**idle(i), **far(0, 0, 0.045 * (s + math.sin(1.4))), "crank": 12 * bump(i, 2, 12)}

    def hits(i):
        p = hit(i)
        p["near"] = added_all(p["near"], (-0.22 * bump(i, 0, 5), 0, 0))
        return {**p, **play(i, start, [(0, {}), (1, dict(**far(0.2, 0.04, 0.1, (0.6, -0.3, 0.72)), rack=7.0, crank=60.0)),
                                       (2, dict(**far(0.16, 0.02, 0.18, (0.55, -0.32, 0.76)), rack=5.0, crank=80.0)),
                                            (4, dict(**far(-0.04, 0, -0.05, (0.26, -0.36, 0.9)), rack=-3.0, crank=20.0)), (6, dict(rack=1.0)),
                                       (7, {})])}

    def strikes(i):
        """He draws the shovel back, with one finger up for a moment, please; then he pays out, all at once."""
        p, one = strike(i), strike(2)
        if i <= 5:
            up = added_all(one["near"], (0.1, -0.08, 0.05))
            p = {**p, "near": play(i, START, [(0, {}), (2, dict(near=up)), (5, dict(near=added_all(up, (0.05, -0.04, 0.1))))])["near"],
                 "near_shape": one["near_shape"] if i >= 2 else p["near_shape"]}
        out = ((-1.55, 1.66, 2.78), (0.02, -0.38, 0.92), f2)
        track = [(0, {}), (3, far(0.24, 0.06, 0.14, (0.32, -0.36, 0.88))), (5, dict(**far(0.4, 0.1, 0.24, (-0.1, -0.38, 0.92)), rack=-2.0)),
                 (7, dict(far=out, rack=5.0, crank=40.0, full=0.35)),
                 (8, dict(far=added_all(out, (0.04, 0, 0.12)), rack=-2.0, full=NONE)),
                 (9, dict(far=added_all(out, (0.1, 0, 0.06)), rack=1.0, full=NONE)),
                 (11, dict(**far(-0.1, 0, -0.34), full=NONE)), (12, dict(**far(-0.04, 0, -0.16), full=0.8)), (13, {})]
        return {**p, **play(i, start, track), "toss": max(i - 6.0, 0.0) if i < 13 else 0.0}

    def falls(i):
        """The shovel drops, he grips the bars and shakes them like a prisoner; then a foot of the safe gives way, its door
    flies open, and the money is gone."""
        p = fall(i, dict(sink=(0.4, 5.0, 3.5), lean=(0.0, 0.0)), boxed)
        right, left = (0.02, -1.5, 2.86), (-1.42, 0.42, 2.92)
        holds = lambda z, sway: dict(near=((right[0] + sway, right[1], right[2] + z), (-0.88, 0.1, 0.42), (0.1, -0.95, 0.3)), near_shape=GRIP,
                                     far=((left[0] + sway, left[1], left[2] + z), (-0.2, -0.95, 0.3), (-0.95, 0.15, 0.2)), far_shape=GRIP)
        hands = [(0, {}), (2, dict(near=p["near"] if i == 2 else fall(2)["near"], near_shape=OPEN, far=((-0.9, 1.4, 3.1), (-0.3, 0.0, 1.0), f2),
                                   far_shape=OPEN)), (4, holds(0.0, 0.0)), (5, holds(0.03, 0.1)), (6, holds(0.0, -0.08)),
                 (7, holds(0.02, 0.1)), (8, holds(-0.05, -0.04)), (10, holds(-0.4, -0.1)),
                 (12, dict(near=((-0.12, -1.45, 2.3), (-0.8, -0.35, -0.28), (-0.3, -0.35, 0.88)), near_shape=CLASP,
                           far=((-1.16, 0.5, 2.3), (-0.75, -0.5, -0.36), (-0.4, 0.05, 0.9)), far_shape=CLASP)),
                 (15, dict(near=((-0.14, -1.45, 2.2), (-0.75, -0.35, -0.5), (-0.5, -0.35, 0.8)), near_shape=CLASP,
                           far=((-1.18, 0.5, 2.2), (-0.7, -0.5, -0.5), (-0.55, 0.05, 0.83)), far_shape=CLASP))]
        p = {**p, **{k: q for k, q in play(i, start, hands).items()}, "hat_tilt": p["hat_tilt"], "tie": START["tie"] if i < 9 else p["tie"],
             "chips": 0.0}
        shake = float(np.interp(i, [0, 1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15], [0, 6, 0, 0, 5, -4, 5, -2, 12, 7, 11, 9, 9.5]))
        door = float(np.interp(i, [0, 8, 9.5, 11, 12.5, 15], [0, 0, 118, 96, 108, 106]))
        m = grasp(OFFERED) @ HELD
        held = tuple(tuple(m[:3, k].tolist()) for k in (3, 2, 0))
        held = (held[0], tuple(unit(np.array(held[1])).tolist()), tuple(unit(np.array(held[2])).tolist()))
        lies = (-1.3, 1.6, 0.2)
        slide = [(1, dict(g=held)), (3, dict(g=((-1.36, 1.5, 1.7), (-0.75, 0.0, -0.66), (-0.5, 0.0, 0.85)))),
                 (4, dict(g=((-1.34, 1.6, 0.75), (-0.96, 0.0, -0.26), (-0.36, 0.0, 0.93)))),
                 (5, dict(g=(added(lies, 0, 0, 0.22), (-0.98, 0.0, 0.2), (0.2, 0.0, 0.98)))),
                 (6, dict(g=(lies, (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0)))), (15, dict(g=(lies, (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0))))]
        return {**p, "loose": play(i, dict(g=held), slide)["g"] if i >= 2 else None, "far": p["far"], "rack": shake, "door": door,
                "crank": float(np.interp(i, [0, 7, 9], [0, 0, 240])),
                "spill": min(max((i - 8.0) / 7.0, 0.0), 1.0)}

    return dict(idle=idles, hit=hits, strike=strikes, fall=falls)[clip]


GRILLE_STUFFS = {
    **COUNTER_STUFFS,
    "tie": stuff((60, 150, 108), (10, 50, 34), 1.0, 0.25),
    "tie2": stuff((24, 84, 60), (8, 30, 22), 1.0, 0.0, 0.5),
    "claret": stuff((184, 62, 72), (60, 10, 22), 1.0, 0.45),
    "claret2": stuff((132, 44, 60), (44, 8, 20), 1.0, 0.4),
    "claret3": stuff((212, 88, 88), (74, 16, 26), 1.0, 0.4),
    "celluloid": stuff((104, 214, 120), (16, 82, 40), 0.95, 0.1, 0.9, True),
    "linen2": stuff((255, 246, 226), (252, 242, 220), 0.6, 0.0, 0.3, True),
    "knob": stuff((92, 60, 72), (28, 12, 22), 1.0, 0.3),
}


# ---------------------------------------------------------------------------------------------------------------------
# The bench: who waits, in a straw boater, legs crossed, behind a newspaper. There are no legs, so the crossing is left to the boots.
# ---------------------------------------------------------------------------------------------------------------------
EXTRA |= {"W": ([[(0, 1), (0.22, 0), (0.44, 0.8), (0.66, 0), (0.88, 1)]], 0.88)}
SEAT = 1.22
WHO["s"] = move(0.12, 0.1, -0.22)  # he sits lower than the others stand


def boater(f):
    f.lathe("straw", [(0.48, 0.0), (0.86, 0.0), (0.88, 0.035), (0.86, 0.07), (0.52, 0.075)], 44, crease=50)
    f.lathe("lining", [(0.0, 0.3), (0.42, 0.28), (0.48, 0.0)][::-1], 32)
    f.lathe("straw", [(0.54, 0.05), (0.535, 0.44), (0.52, 0.47), (0.44, 0.475)], 44, crease=50)
    f.plate("straw", disc(0.5, 36), 0.02, 0.47)
    for z0, z1, mat in ((0.075, 0.16, "sky"), (0.16, 0.235, "linen"), (0.235, 0.32, "sky")):
        f.lathe(mat, [(0.545, z0), (0.56, z0 + 0.005), (0.558, z1 - 0.005), (0.543, z1)], 44)
    with f.frame(move(0.0, -0.57, 0.2), turn("x", 90)):
        for s in (-1, 1):
            f.plate("sky", [(0, -0.06), (s * 0.2, -0.11), (s * 0.16, 0.0), (s * 0.2, 0.11), (0, 0.06)], 0.05)
        f.block("sky", (0.08, 0.14, 0.08), bevel=0.015)


def boot(f, m, s, lit):
    """An empty boot with a spat over it. Its sole lies at z = 0, the toe points along -x; `s` is the side its buttons are on."""
    with f.passing(m, lit=lit):
        f.tube("boot", [(0.2, 0, 0.17), (0.02, 0, 0.17), (-0.2, 0, 0.16), (-0.42, 0, 0.145), (-0.6, 0, 0.135), (-0.7, 0, 0.13)],
               [0.13, 0.17, 0.175, 0.175, 0.15, 0.05], 20, flat=1.0, up=(0, 1, 0))
        f.plate("sole", [(0.3, -0.13), (0.3, 0.13), (0.06, 0.13), (-0.2, 0.18), (-0.5, 0.18), (-0.68, 0.1), (-0.74, 0.0), (-0.68, -0.1),
                         (-0.5, -0.18), (-0.2, -0.18), (0.06, -0.13)], 0.06, 0.03)
        f.block("sole", (0.24, 0.26, 0.08), (0.18, 0, 0.0), 0.01)
        f.lathe("spat", [(0.24, 0.14), (0.225, 0.3), (0.19, 0.42), (0.2, 0.62), (0.235, 0.78), (0.215, 0.79), (0.19, 0.7)], 28)
        f.tube("spat", [(0.0, 0, 0.32), (-0.18, 0, 0.27), (-0.36, 0, 0.2)], [0.2, 0.18, 0.12], 18, up=(0, 1, 0))
        f.lathe("void", [(0.2, 0.7), (0.0, 0.66)], 24)
        for z in (0.24, 0.38, 0.52, 0.66):
            f.ball("ink", (-0.02, s * (0.235 - 0.1 * max(z - 0.24, 0) * (z < 0.5)), z), 0.03, 8)


def cast_end(f):
    """The iron end of a bench: two feet in one bow, a back that leans, an arm that ends in a scroll."""
    t = dict(flat=0.5, up=(0, 1, 0))
    f.tube("verdigris", curve([(-0.62, 0, 0.04), (-0.5, 0, 0.32), (-0.44, 0, 0.7), (-0.5, 0, SEAT - 0.08)], 18), [0.085] * 18, 12, up=(0, 1, 0))
    f.tube("verdigris", curve([(0.72, 0, 0.04), (0.5, 0, 0.36), (0.42, 0, 0.8), (0.52, 0, SEAT), (0.66, 0, 1.9), (0.86, 0, 2.62)], 26), [0.085] * 26,
           12, up=(0, 1, 0))
    f.tube("verdigris", curve([(-0.52, 0, SEAT - 0.08), (0.0, 0, SEAT - 0.12), (0.5, 0, SEAT - 0.08)], 14), [0.08] * 14, 12, up=(0, 1, 0))
    f.tube("verdigris", curve([(-0.46, 0, 0.62), (0.0, 0, 0.86), (0.44, 0, 0.66)], 14), [0.05] * 14, 10, up=(0, 1, 0))
    a = np.linspace(0, 1.5 * TAU, 30)
    r = np.linspace(0.05, 0.2, 30)
    scroll = np.stack([-0.52 + r * np.cos(-a + math.pi / 2), a * 0, 1.62 + r * np.sin(-a + math.pi / 2)], 1)
    arm = curve([(-0.5, 0, 1.82), (-0.1, 0, 1.86), (0.3, 0, 1.82), (0.68, 0, 1.94)], 16)
    f.tube("verdigris", np.vstack([scroll, arm[1:]]), 0.062, 12, up=(0, 1, 0))
    f.tube("verdigris", [(-0.48, 0, SEAT - 0.05), (-0.42, 0, 1.4), (-0.36, 0, 1.6), (-0.3, 0, 1.84)], 0.05, 10, up=(0, 1, 0))
    for x in (-0.64, 0.74):
        f.ball("verdigris", (x, 0, 0.07), (0.13, 0.12, 0.07), 14)
    f.ball("gilt", (0.88, 0, 2.7), 0.1, 14)


HALF_BENCH = 1.32


def bench(f, p):
    """It stands in two halves that are one until it breaks in the middle: then both ends lean toward each other."""
    a, b = p["lean"]
    rock = about((-0.62 if a > 0 else 0.72, 0, 0), "y", -a) @ about((0, -HALF_BENCH if b > 0 else HALF_BENCH, 0), "x", b)
    deg = p["broken"]
    w = math.radians(deg)
    slid = HALF_BENCH * math.cos(w) + SEAT * math.sin(w) - HALF_BENCH  # so far the ends slide apart
    for s in (-1, 1):
        with f.frame(rock, move(0, s * 0.8 * slid, 0), about((0, s * HALF_BENCH, 0), "x", s * deg)):
            with f.frame(move(0, s * HALF_BENCH, 0)):
                cast_end(f)
            for k in range(4):  # the seat
                x = -0.44 + 0.27 * k
                f.block("slat" if k % 2 else "slat2", (0.23, HALF_BENCH + 0.12, 0.09),
                        (x, s * (HALF_BENCH + 0.12) / 2, SEAT + 0.02 - 0.03 * math.sin(k)), 0.02)
            for k in range(4):  # the back
                z = 1.5 + 0.31 * k
                with f.frame(move(0.56 + 0.29 * (z - 1.4) * 0.8, s * (HALF_BENCH + 0.12) / 2, z), turn("y", 15)):
                    f.block("slat" if k % 2 else "slat2", (0.08, HALF_BENCH + 0.12, 0.24), bevel=0.02)
            # Broken ends of the slats, there when it is broken
            for k in range(4):
                with f.frame(move(-0.44 + 0.27 * k, 0.02 * s, SEAT + 0.02), scale(1.0 if deg > 1 else NONE)):
                    f.plate("splint", [(-0.1, 0), (0.1, 0), (0.05, -s * (0.12 + 0.05 * (k % 3))), (0.0, -s * 0.05),
                                       (-0.06, -s * (0.2 - 0.04 * (k % 2)))], 0.07)


WIDE_PAGE, TALL_PAGE = 1.06, 1.42


def pinned(spec_):
    at, up, face = spec_
    up, z = unit(np.array(up, float)), np.array(face, float)
    z = unit(z - up * up.dot(z))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross(up, z), up, z, at
    return m


def even4(a, b):
    return [(a + (b - a) * j / 4, a + (b - a) * (j + 1) / 4) for j in range(4)]


def page(f, spec_, s, lit):
    """Half of the newspaper, from the fold (x = 0) to the side `s`: where the middle of the fold is, where its upper end points,
    and where it faces."""
    m = pinned(spec_)
    w, h = WIDE_PAGE, TALL_PAGE / 2
    bow = lambda q: q + np.stack([q[:, 0] * 0, q[:, 0] * 0, 0.1 * np.sin(np.clip(np.abs(q[:, 0]) / w, 0, 1) * math.pi) - 0.05 * (q[:, 1] / h) ** 2],
                                 1)
    with f.passing(m, lit=lit), f.shaped(bow):  # paper is light on both sides, so its shade is always that of rest
        n = 10
        rows, tri = [], []
        for k in range(n + 1):
            x = s * w * k / n
            rows += [(x, y, z_) for y in (-h, 0.0, h) for z_ in (-0.012, 0.012)]
        for k in range(n):
            for j in range(2):
                for q in (0, 1):
                    a, b, c, d = (6 * k + 2 * j + q, 6 * (k + 1) + 2 * j + q, 6 * (k + 1) + 2 * j + 2 + q, 6 * k + 2 * j + 2 + q)
                    tri += [(a, b, c), (a, c, d)] if (q == 1) == (s > 0) else [(a, c, b), (a, d, c)]
        f.add("news", rows, tri, True)

        def line(x0, x1, y, t, mat="print"):  # in four pieces, so that it bends with the paper
            for a, b in even4(x0, x1):
                f.plate(mat, [(s * a, y - t / 2), (s * b, y - t / 2), (s * b, y + t / 2), (s * a, y + t / 2)], 0.004, 0.018)

        if s > 0:  # the front page
            with f.frame(move(0.53, h - 0.33, 0.02)):
                word(f, "ink", "NEWS", 0.24, 0.22, 0.26)
            line(0.07, 0.99, h - 0.42, 0.022)
            f.block("grey", (0.4, 0.34, 0.006), (0.3, 0.02, 0.02))
            f.ball("ink", (0.3, 0.04, 0.02), (0.1, 0.12, 0.01), 12)
            for k in range(5):
                line(0.58, 0.98, 0.17 - 0.09 * k, 0.026, "grey")
            for k in range(5):
                line(0.08, 0.98 - 0.2 * (k == 4), -0.26 - 0.085 * k, 0.026, "grey")
        else:  # the last one, with its advertisements
            for x, y, u, t in ((0.3, 0.42, 0.44, 0.36), (0.78, 0.3, 0.38, 0.6), (0.3, -0.36, 0.44, 0.5), (0.78, -0.4, 0.38, 0.42)):
                f.plate("grey", [(s * (x + a * u / 2), y + b * t / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))][:: s], 0.006, 0.016)
                f.plate("news", [(s * (x + a * u * 0.42), y + b * t * 0.42) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))][:: s], 0.006, 0.02)
                f.plate("ink", [(s * (x + a * u * 0.3), y + 0.06 + b * 0.035) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))][:: s], 0.006, 0.024)
            line(0.1, 0.98, 0.04, 0.026, "grey")


def rolled(f, there):
    """The newspaper rolled up, in the hand that will use it."""
    with f.frame(scale(1.0 if there > 0.5 else NONE)):
        f.lathe("news", [(0.0, -0.36), (0.13, -0.36), (0.14, -0.3), (0.165, 0.6), (0.2, 1.3), (0.21, 1.42), (0.17, 1.42), (0.0, 1.36)], 26)
        for z, w in ((0.92, 0.1), (1.1, 0.05), (0.72, 0.03), (0.6, 0.03)):
            f.lathe("ink" if w > 0.04 else "grey", [(0.19 - 0.05 * (1.2 - z), z), (0.193 - 0.05 * (1.2 - z - w), z + w)], 26)
        a = np.linspace(0, 2.2 * TAU, 36)
        f.tube("ink", np.stack([np.cos(a) * 0.18 * a / a[-1], np.sin(a) * 0.18 * a / a[-1], np.full(36, 1.42)], 1), 0.012, 6, up=(0, 0, 1))


def leaf(right, away, z, face, up=(0.0, 0.0, 1.0)):
    """A page as the viewer sees it."""
    return tuple(seen(right, away, z)), tuple(seen(*up)), tuple(seen(*face))


FOLD = (-0.62, -0.72, 2.28)
PAPERS = dict(left=leaf(*FOLD, (-0.02, -1.0, 0.1), (0.05, 0.1, 1.0)), right=leaf(*FOLD, (-0.62, -0.78, 0.1), (0.05, 0.1, 1.0)))
LEFT_HAND = spec("s", (0.72, -0.62, 2.12), (-0.92, -0.36, 0.2), (-0.36, -0.93, 0.0))
RIGHT_HAND = spec("s", (-2.12, -0.62, 2.08), (0.93, -0.1, 0.3), (-0.15, -0.98, 0.1))
BENCHED = dict(near=LEFT_HAND, near_shape=CLASP, far=RIGHT_HAND, far_shape=CLASP, broken=0.0, roll=0.0, open=1.0, **PAPERS,
               down=(tuple(seen(-0.62, -0.3, 0.05)), (0.0, 0.0, 0.0)), up=(tuple(seen(-1.02, -0.52, 0.72)), (0.0, -20.0, 0.0)))


def sitter(**change):
    p = {**REST, **BENCHED, **change, "knock": 1.12}
    f = Foe()
    bench(f, p)
    fallen = move(0, 0, 6) if p["broken"] > 0 else None
    for name, s in (("down", 1), ("up", -1)):
        at, (z, y, x) = p[name]
        m = move(*at) @ turn("z", z) @ turn("y", y) @ turn("x", x)
        boot(f, m, -1, None if fallen is None else fallen @ m)
    for name, s in (("left", -1), ("right", 1)):
        if p["open"] > 0.5:
            # Folded over, the page shows its back, and that is as light as the front
            turned_over = np.dot(p[name][2], seen(0, -1, 0)) < 0
            page(f, p[name], s, pinned(BENCHED[name]) @ turn("y", 180 if turned_over else 0))
        else:  # rolled up: out of sight
            with f.frame(move(0.1, 0, 1.0), scale(NONE)):
                page(f, ((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0)), s, None)
    with f.frame(WHO["s"]):
        person(f, p, lambda f: rolled(f, p["roll"]), boater, fallen)
    return f


def carried(right, away, up, lean=0.0, shut=0.0, hands=True):
    """The open newspaper and the two hands on it, moved together as the viewer sees it, and how far it is shut: 1 lays the left page
    on the right one."""
    m = move(*seen(right, away, up)) @ move(*seen(*FOLD)) @ SEEN @ turn("y", lean) @ np.linalg.inv(SEEN) @ move(*(-np.array(seen(*FOLD))))
    way = lambda q: tuple((m[:3, :3] @ np.array(q)).tolist())
    at = lambda q: tuple((m @ np.append(q, 1))[:3].tolist())
    out = {}
    for k in ("left", "right"):
        a, b, c = PAPERS[k]
        if k == "left" and shut > 0:
            away_ = -np.array(PAPERS["right"][2])
            mid = np.array(seen(1.0, -0.2, 0.0))  # the way the page swings
            q = shut * math.pi / 2
            c = np.array(c) * max(math.cos(2 * q), 0) + mid * math.sin(2 * q) + away_ * max(-math.cos(2 * q), 0)
        out[k] = (at(a), way(b), way(c))
    if hands:
        p, back = WHO["s"], np.linalg.inv(WHO["s"])
        for k, (a, b, c) in (("near", LEFT_HAND), ("far", RIGHT_HAND)):
            out[k] = (tuple((back @ m @ p @ np.append(a, 1))[:3].tolist()), way(b), way(c))
    return out


def here(right, away, z):
    """A place in the hall for hat, spectacles and collar."""
    return tuple((np.linalg.inv(WHO["s"]) @ np.append(seen(right, away, z), 1))[:3].tolist())


def foot(right, away, z, *turns):
    return tuple(seen(right, away, z)), tuple(float(q) for q in turns)


def bench_idle(i):
    """He reads: the eyes go along the lines, the raised foot bobs, and once the hat tips back at what is written there."""
    p, w = idle(i), i / 24 * TAU
    s = math.sin(w)
    lift = 0.03 * s + 0.05 * bump(i, 12.0, 23.0)
    at, (z, y, x) = BENCHED["up"]
    bob = bump(i, 0.0, 6.0) + bump(i, 6.0, 12.0) + 0.6 * bump(i, 12.0, 18.0)
    p.update(BENCHED)
    p.update(carried(0, 0, lift, 0.8 * s))
    read = math.sin(2 * w) * bump(i, 0.0, 13.0)
    p["specs_tilt"] = added(p["specs_tilt"], 0, 0, 7 * read)
    p["up"] = (added(at, 0, 0, 0.05 * bob), (z, y + 17 * bob, x))
    return p


SAT = {**REST, **BENCHED, **bench_idle(0)}


def sat(i, poses, **fixed):
    return {**SAT, **play(i, SAT, poses, **fixed)}


def worn(p):
    """What the body does with hat, spectacles and collar, for one who sits."""
    keys = "hat", "hat_tilt", "specs", "specs_tilt", "collar", "collar_tilt"
    return {k: tuple(a + b - c for a, b, c in zip(SAT[k], p[k], START[k])) for k in keys}


def bench_hit(i):
    """The news hits him: the paper flies up into his face, the boots kick, the hat goes up and comes down again."""
    p = hit(i)
    up = dict(**carried(-0.04, 0.1, 0.62, 8.0), lean=(-4.0, 0.0), up=foot(-1.3, -0.52, 1.05, 0, 42, 0), down=foot(-0.95, -0.32, 0.32, 0, 24, 0))
    over = dict(**carried(0.06, 0.05, 0.47, -5.0), lean=(-3.0, 0.0), up=foot(-1.2, -0.52, 0.95, 0, 18, 0), down=foot(-0.8, -0.3, 0.12, 0, 8, 0))
    back = dict(**carried(-0.05, 0, -0.1, -2.0), lean=(1.0, 0.0), up=foot(-1.0, -0.52, 0.66, 0, -30, 0), down=BENCHED["down"])
    q = sat(i, [(0, {}), (1, up), (2, over), (4, back), (6, {}), (7, {})])
    if 0 < i < 7:
        q.update(worn(p), tie=p["tie"])
    return q


def bench_strike(i):
    """He lowers the paper, looks over it, folds it, rolls it up, and swats. Then he finds his page again."""
    p = strike(i)
    low = carried(0.05, 0.0, -0.32, -3.0)
    shut = {**carried(-0.1, 0.0, -0.1, 0.0, 0.8), "far": spec("s", (-0.9, -0.75, 2.2), (0.8, -0.1, 0.6), (-0.15, -0.98, 0.1))}
    high = dict(far=added_all(p["far"], seen(0.1, 0, 0)), far_shape=GRIP, near=spec("s", (0.95, -0.7, 2.0), (-0.85, -0.3, 0.3), (-0.3, -0.9, 0.3)),
                near_shape=FIST)
    q = sat(i, [(0, {}), (2, dict(**low, up=foot(-1.02, -0.52, 0.72, 0, -8, 0))), (3, dict(**shut, up=foot(-1.0, -0.5, 0.6, 0, 0, 0))),
                (5, dict(lean=(-3.0, 0.0), up=foot(-0.85, -0.55, 0.5, 0, 6, 0))),
                (7, dict(lean=(4.0, 0.0), up=foot(-1.45, -0.5, 0.86, 0, 34, 0), down=foot(-0.62, -0.3, 0.05, 0, 0, 0))),
                (9, dict(lean=(2.5, 0.0), up=foot(-1.4, -0.5, 0.78, 0, 20, 0))), (11, dict(**shut, up=foot(-1.05, -0.5, 0.74, 0, -10, 0))),
                (12, dict(**carried(0.0, 0.0, 0.08, 3.0, 0.35))), (13, {})])
    if 3 < i < 11:
        q.update(open=0.0, roll=1.0, bang=p["bang"], far=added_all(p["far"], seen(0.0 if i == 7 else 0.06, 0, 0)), far_shape=GRIP,
                 near=added_all(p["near"], seen(-0.3, 0, 0)), near_shape=p["near_shape"])
        if i < 7:
            q.update(near=high["near"], near_shape=FIST)
    if 0 < i < 13:
        q.update(worn(p), tie=p["tie"])
    return q


def bench_fall(i):
    """Bad news: the paper tears in two, the boots go up, the bench breaks in the middle; and there he lies, asleep under his
    newspaper, the hat over his eyes."""
    torn = dict(near=spec("s", (1.12, -0.6, 2.8), (-0.45, -0.2, 0.88), (-0.7, -0.7, 0.2)), near_shape=OPEN,
                far=spec("s", (-2.0, -0.5, 2.7), (0.35, -0.1, 0.93), (0.3, -0.95, 0.0)), far_shape=OPEN)
    first = dict(**worn(fall(2)), tie=16.0, lean=(-3.5, 0.0), **torn,
                 left=leaf(-1.0, -0.8, 2.75, (0.1, -0.95, 0.2), (-0.35, 0.1, 1.0)), right=leaf(-0.1, -0.85, 2.7, (-0.3, -0.92, 0.2), (0.4, 0.1, 0.9)),
                 up=foot(-1.45, -0.5, 1.15, 0, 50, 0), down=foot(-1.05, -0.35, 0.5, 0, 38, 0))
    grab = dict(near=spec("s", (0.96, -0.6, 2.5), (-0.1, -0.1, 1.0), (-0.5, -0.8, 0.0)), near_shape=OPEN,
                far=spec("s", (-1.75, -0.5, 2.4), (-0.15, -0.1, 1.0), (0.4, -0.9, 0.0)), far_shape=OPEN, lean=(0.0, 0.0), tie=-6.0,
                hat=moved("hat", 0.05, 0, 0.42), hat_tilt=(-10.0, 6.0, 14.0), specs=SAT["specs"], specs_tilt=(0.0, 0.0, 14.0), collar=SAT["collar"],
                collar_tilt=SAT["collar_tilt"],
                left=leaf(-1.25, -0.6, 3.1, (0.3, -0.6, 0.75), (-0.2, 0.7, 0.6)), right=leaf(0.05, -0.75, 3.0, (-0.1, -0.8, 0.6), (0.35, 0.5, 0.75)),
                up=foot(-1.4, -0.5, 1.2, 0, 62, 0), down=foot(-1.05, -0.4, 0.75, 0, 50, 0))
    drop = dict(broken=25.0, near=spec("s", (1.0, -0.8, 2.1), (-0.2, -0.1, 1.0), (-0.5, -0.8, 0.0)), near_shape=OPEN,
                far=spec("s", (-1.45, -0.6, 2.05), (0.1, -0.1, 1.0), (0.4, -0.9, 0.0)), far_shape=OPEN, tie=20.0,
                hat=here(0.05, 0.1, 3.3), hat_tilt=(-6.0, -4.0, 14.0), specs=here(-0.12, 0.05, 1.85), specs_tilt=(-14.0, 4.0, 14.0),
                collar=here(0.02, 0.1, 1.05), collar_tilt=(-16.0, 0.0, 16.0),
                left=leaf(-1.3, -0.35, 2.2, (0.4, -0.5, 0.8), (0.1, 0.8, 0.5)), right=leaf(-0.45, -0.85, 2.5, (-0.1, -0.6, 0.8), (0.1, 0.75, 0.6)),
                up=foot(-1.25, -0.62, 0.5, 0, 70, 0), down=foot(-0.92, -0.72, 0.36, 0, 62, 0))
    lies = dict(broken=22.0, near=spec("s", (0.74, -1.62, 0.98), (-0.95, 0.1, -0.12), (-0.1, -0.5, 0.86)), near_shape=CLASP,
                far=spec("s", (-1.42, -0.95, 0.92), (0.95, -0.15, -0.1), (0.05, -0.5, 0.86)), far_shape=CLASP, tie=6.0,
                hat=here(0.0, 0.1, 2.75), hat_tilt=(0.0, 4.0, 14.0), specs=here(-0.14, 0.0, 1.86), specs_tilt=(-4.0, -14.0, 14.0),
                collar=here(0.02, 0.1, 0.96), collar_tilt=(-14.0, 0.0, 16.0),
                left=leaf(-1.42, 0.1, 0.9, (0.25, -0.35, 0.9), (0.2, 0.95, 0.3)),
                right=leaf(-0.72, -0.82, 1.06, (-0.05, -0.66, 0.74), (0.03, 0.74, 0.66)), up=foot(-1.22, -0.72, 0.2, 0, 76, 0),
                down=foot(-0.86, -0.86, 0.2, 0, 72, 0))
    asleep = {**lies, "broken": 24.0, "hat": here(-0.16, -0.05, 2.4), "hat_tilt": (13.0, 9.0, 14.0),
              "left": leaf(-1.45, 0.2, 0.06, (0.0, 0.0, 1.0), (0.25, 1.0, 0.0)), "tie": 0.0}
    puff = {**asleep, "hat": here(-0.14, -0.05, 2.5), "hat_tilt": (7.0, -3.0, 14.0)}
    return sat(i, [(0, {}), (2, first), (4, grab), (6, {**grab, "hat": moved("hat", 0.05, 0, 0.3), "near_shape": OPEN}), (8, drop),
                   (9, {**drop, "broken": 20.0}), (11, lies), (12.5, asleep), (13.5, puff), (15, asleep)])


BENCH_STUFFS = {
    **CROWD_STUFFS,
    "tie": stuff((236, 150, 52), (96, 44, 8), 1.0, 0.25),
    "tie2": stuff((176, 92, 20), (70, 30, 6), 1.0, 0.0, 0.5),
    "slat": stuff((222, 160, 92), (80, 44, 18), 1.0, 0.45),
    "slat2": stuff((238, 182, 112), (88, 50, 22), 1.0, 0.4),
    "splint": stuff((255, 222, 160), (100, 62, 28), 1.0, 0.0, 0.8),
    "verdigris": stuff((92, 170, 164), (14, 54, 58), 1.0, 0.35),
    "news": stuff((255, 248, 230), (72, 62, 62), 0.6, 0.0, 0.9),
    "print": stuff((92, 86, 96), (60, 54, 64), 1.0, 0.0, 0.0),
    "grey": stuff((186, 180, 178), (150, 142, 144), 0.9, 0.0, 0.0),
    "boot": stuff((146, 86, 72), (44, 16, 16), 1.0, 0.3),
    "sole": stuff((190, 136, 100), (64, 34, 24), 1.0, 0.2),
    "spat": stuff((246, 236, 220), (76, 62, 66), 0.7, 0.25),
}


FOES = {
    "hand": dict(make=lambda **pose: hand(rostrum, gavel, **pose), clips=CLIPS, **VIEW, room=(108, 32, 6), stuffs=STUFFS),
    "hand_counter": dict(make=counter_man, clips={c: stamping(c) for c in CLIPS}, **VIEW, room=(104, 36, 12), stuffs=COUNTER_STUFFS),
    "hand_crowd": dict(make=crowd, clips=dict(idle=crowd_idle, hit=crowd_hit, strike=crowd_strike, fall=crowd_fall), **VIEW, room=(92, 20, 8),
                       stuffs=CROWD_STUFFS),
    "hand_grille": dict(make=cashier, clips={c: paying(c) for c in CLIPS}, **VIEW, room=(84, 24, 12), stuffs=GRILLE_STUFFS),
    "hand_bench": dict(make=sitter, clips=dict(idle=bench_idle, hit=bench_hit, strike=bench_strike, fall=bench_fall), **VIEW, room=(100, 24, 18),
                       stuffs=BENCH_STUFFS),
}
