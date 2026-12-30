"""The grandfather clock, awake: an old duellist with perfect manners. The dial is his face, the winding holes are his eyes with the shutters of the
maintaining power for lids, and the hands are his moustache. The pendulum is his heart, the crown wheel his ruff, the fly his epaulette, the
weights his coat-tails, and he fences with the minute hand of the great dial outside.

He stands as fencers do, his side to the hero and his chest to the viewer. That chest is a part to be exchanged, and so are dial and hat:
`clock(CHEST, DIAL, ROOF, **pose)`. `flatbed` is the open iron movement of the Turret Clock; a wooden case or bare bones take its place by being
another function of the same kind. What he fences with is a fourth, `weapon`. The Unpainted Face has `enamel`, `paint_pot` and `brush`,
the Great Dial `tower_dial`, `little_turret` and `great_hand`.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import UPRIGHT, joint
from kit import TAU, Foe, aim, curve, move, scale, stuff, turn, unit, v
from still import play

FACE = np.array([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet that faces forward: x to the right as seen, y up, z out
VIEW = dict(yaw=24, raised=7)

# Where the limbs hang on the trunk, whatever the chest is: x ahead (-) and behind (+), z above the bed.
SHOULDER, HIP, NECK = (0.84, 1.68), (0.34, -0.12), 2.2
UPPER, FORE, THIGH, SHIN = 0.98, 0.98, 1.2, 1.2
FOIL, BLADE = 2.55, "weld"

REST = dict(
    hips=(0.0, 0.0, 2.52),  # the middle of the bed
    lean=-3.0,  # of the trunk, toward the hero
    twist=0.0,
    # Feet: where the ankle is over the floor, which way the toes point (0 ahead, 90 to the viewer) and how far they are up
    front=(-0.86, -0.02, 0.0, 6.0, 0.0),
    rear=(0.72, 0.06, 0.0, 74.0, 0.0),
    hand=(-14.0, 1.42, 0.12),  # the sword hand as the shoulder sees it: degrees above level, how far, how far toward the viewer
    foil=(30.0, 0.0),  # the point above level, and toward the viewer
    bow=0.0,  # degrees that the blade is bent
    off=(64.0, 1.6, 0.0),  # the other hand, seen from its shoulder, backward
    wrist=-158.0,  # where the fingers of that hand point, 0 is backward, 90 is up
    look=40.0,  # the head turned to the viewer
    nod=0.0,
    tilt=0.0,
    hat=(0.0, 0.0),  # how high it hops, and how far it slips over the eyes in degrees
    vane=0.0,
    hours=240.0,  # the two halves of the moustache, clockwise from twelve
    minutes=120.0,
    lids=0.36,  # 0 open, 1 shut
    brow=12.0,
    pendulum=11.0,
    train=0.0,  # teeth that the wheels have gone on
    escape=0.0,  # teeth of the escape wheel
    anchor=6.0,
    fly=0.0,  # quarter turns
    ropes=(0.3, 0.62),  # how far the weights have run down
    sway=0.0,  # coat-tails: degrees that they fly back
)


def shown(yes):
    """Solids are never left out, or the drawing of one pose would not fit the next. Hidden ones shrink to a dot."""
    return scale(1.0 if yes else 1e-4)


def bent(a, b, l0, l1, way):
    """The joint between two bars of lengths `l0` and `l1` from `a` toward `b` that gives toward `way`, and where the second bar ends."""
    d = b - a
    n = min(max(np.linalg.norm(d), abs(l0 - l1) + 1e-3), (l0 + l1) * 0.9995)
    w = unit(d)
    k = (l0 * l0 - l1 * l1 + n * n) / (2 * n)
    way = np.array(way, float)
    return a + w * k + unit(way - w * w.dot(way)) * math.sqrt(max(l0 * l0 - k * k, 0.0)), a + w * n


def at(m, *q):
    return (m @ v(*q, 1))[:3]


def turned(f, mat, a, b, profile, segs=20, crease=38.0):
    """A limb turned on the lathe from `a` to `b`, as in bestiary.py; but limbs move in the plane the viewer sees and may stand upright, so they
    are held by their side, or light and shade would jump around them."""
    n = np.linalg.norm(b - a)
    with f.frame(aim(a, b - a, up=(0, 1, 0))):
        f.lathe(mat, [(r, t * n) for r, t in profile], segs, crease=crease)


def disc(r, n=28, a=0.0, b=360.0):
    t = np.radians(np.linspace(a, b, n, endpoint=b - a < 359.9))
    return np.stack([np.cos(t) * r, np.sin(t) * r], 1)


# ---------------------------------------------------------------------------------------------------------------------
# Wheels
# ---------------------------------------------------------------------------------------------------------------------
PITCH, TOOTH = 0.0325, 0.125  # radius of a wheel for every tooth, and how high a tooth is


def cog(f, u, w, d, teeth, spokes, phase, gone, mat="brass", t=0.1, **more):
    """A wheel of the train on the sheet of the chest. All of the train go on by the same number of teeth."""
    r = teeth * PITCH + TOOTH / 2
    with f.frame(move(u, w, d)), f.turning("z", phase + gone * 360 / teeth):
        f.gear(mat, r, t, teeth, spokes, tooth=TOOTH / r, **{**dict(rim=0.2, hub=0.2, spoke=0.2), **more})


def meshed(a, ta, phase, deg, tb):
    """Where a wheel of `tb` teeth stands that a wheel at `a` drives in the direction `deg`, and its phase, so that tooth meets gap."""
    far = (ta + tb) * PITCH
    c = math.radians(deg)
    ua = ((deg - phase) / (360 / ta)) % 1.0
    return (a[0] + far * math.cos(c), a[1] + far * math.sin(c)), (deg + 180 - (0.5 - ua) * 360 / tb) % 360


def flatbed(f, p):
    """The movement of a tower clock: a red iron bed, standards on it, and between them the two trains with their barrels, open to all sides."""
    for s in (-1, 1):
        f.block("lake", (2.02, 0.17, 0.27), (0, s * 0.34, 0), 0.035)
        f.block("gilt", (1.8, 0.19, 0.045), (0, s * 0.34, 0.0), 0.008)
        for e in (-1, 1):
            f.tube("lake", curve([(e * 0.5, s * 0.3, 0.05), (e * 0.52, s * 0.3, 0.5), (e * 0.68, s * 0.3, 1.1), (e * SHOULDER[0], s * 0.26, SHOULDER[1])], 22), [0.13, 0.085, 0.085, 0.13], 16, flat=0.7)
            f.tube("lake", curve([(e * 0.66, s * 0.3, 1.02), (e * 0.36, s * 0.3, 1.36), (0, s * 0.26, 1.62)], 14), [0.07, 0.06, 0.08], 12, flat=0.7)
    for e in (-1, 1):
        f.block("lake", (0.16, 0.92, 0.36), (e * 0.98, 0, 0), 0.04)
        f.rivets("gilt", [(e * 0.98, -0.46, z) for z in (-0.09, 0.09)], 0.05, (0, -1, 0))
    f.tube("lake", [(-SHOULDER[0], 0, SHOULDER[1]), (0, 0, SHOULDER[1] + 0.06), (SHOULDER[0], 0, SHOULDER[1])], [0.15, 0.13, 0.15], 18)
    with f.frame(UPRIGHT):
        # The barrels, wound with rope, and the wheels they drive
        great, lead = (0.3, 0.74), 9.0
        for (u, w), r, near in ((great, 0.4, 0.3), ((-0.56, 0.42), 0.26, 0.42)):
            with f.frame(move(u, w, 0)):
                k = round((near + 0.3) / 0.1)
                rope = [q for i in range(k) for q in ((r - 0.035, -0.3 + i * 0.1), (r, -0.27 + i * 0.1), (r, -0.23 + i * 0.1), (r - 0.035, -0.2 + i * 0.1))]
                f.lathe("card", [(0, -0.3), *rope, (0, near)], 26, crease=60)
                for z in (-0.33, near + 0.03):
                    f.lathe("lake", [(0, z - 0.03), (r + 0.07, z - 0.03), (r + 0.07, z + 0.03), (0, z + 0.03)], 26)
        with f.frame(move(-0.56, 0.42, 0.52)), f.turning("z", -p["train"] * 360 / 12):
            f.gear("steel", 0.26, 0.07, 12, 0, tooth=0.22)
        f.rod("gilt", (-0.56, 0.42, 0.5), (-0.56, 0.42, 0.68), 0.08, segs=4, smooth=False)
        second, p2 = meshed(great, 20, lead, 153.0, 12)
        cog(f, *great, 0.5, 20, 5, lead, p["train"], "brass")
        cog(f, *second, 0.5, 12, 3, p2, -p["train"], "gilt", hub=0.26)
        for u, w in (great, second):
            f.rod("steel", (u, w, -0.36), (u, w, 0.66), 0.06, segs=14)
        # Escape wheel, with teeth that lean
        with f.frame(move(0.0, 1.56, 0.64)), f.turning("z", -p["escape"] * 30):
            saw = [q for k in range(12) for q in ((0.2 * math.cos(k * TAU / 12), 0.2 * math.sin(k * TAU / 12)), (0.29 * math.cos((k + 0.1) * TAU / 12), 0.29 * math.sin((k + 0.1) * TAU / 12)))]
            f.plate("steel", saw, 0.07)
            f.lathe("gilt", [(0.07, 0.03), (0.07, 0.09), (0, 0.1)], 14)


# ---------------------------------------------------------------------------------------------------------------------
# Head
# ---------------------------------------------------------------------------------------------------------------------
GLYPHS = {"I": ([((0, 0), (0, 1))], 0.34), "V": ([((-0.26, 1), (0, 0)), ((0.26, 1), (0, 0))], 0.66), "X": ([((-0.26, 1), (0.26, 0)), ((0.26, 1), (-0.26, 0))], 0.66)}
HOURS = ("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")


def numerals(f, r, high, bold=0.044, first=0, last=12, mat="hole"):
    """Hours with their feet to the middle, as on every church tower."""
    with f.named("print"):
        for k in range(first, last):
            name = HOURS[k]
            wide = sum(GLYPHS[c][1] for c in name)
            with f.frame(turn("z", -30 * k), move(0, r, 0)):
                x = -wide / 2
                for c in name:
                    lines, w = GLYPHS[c]
                    for a, b in lines:
                        a, b = (v(x + w / 2 + q[0], q[1] - 0.5) * high for q in (a, b))
                        d = unit(np.append(b - a, 0))[:2]
                        s = v(-d[1], d[0]) * bold / 2
                        f.plate(mat, [a - s, b - s, b + s, a + s], 0.012)
                    x += w


def moustache(f, deg, curl, long):
    """A hand of blued steel with a curl at its end, `deg` clockwise from twelve."""
    way = curve([(0, 0.02), (-0.05 * curl, long * 0.34), (-0.01 * curl, long * 0.66), (0.16 * curl, long * 0.98)], 14)
    d = np.gradient(way, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
    w = np.interp(np.linspace(0, 1, 14), [0, 0.3, 0.6, 0.85, 1], [0.05, 0.125, 0.105, 0.05, 0.014])[:, None]
    with f.spinning("z", -deg):
        f.plate("hole", np.vstack([way + n * w, (way - n * w)[::-1]]), 0.04)


def opal(f, p):
    """The dial of a church tower, on the sheet of the face: opal glass in a gilt bezel."""
    with f.turning("z", 0):  # throws no shade on the chest and the free arm
        f.lathe("lake", [(0, -0.42), (0.6, -0.42), (0.8, -0.3), (0.84, 0.0)], 40, crease=50)
        f.lathe("gilt", [(0.84, -0.04), (0.98, -0.02), (1.01, 0.08), (0.96, 0.17), (0.885, 0.17), (0.87, 0.08)], 48, crease=50)
        f.lathe("paper", [(0.88, 0.1), (0.04, 0.1)], 48, crease=80)  # open under the nose: slivers that meet in a point leave specks
    with f.frame(move(0, 0, 0.106)):
        numerals(f, 0.72, 0.21)
    features(f, p)


def features(f, p, hand=moustache, long=0.6):
    """Eyes, brows, moustache and nose, the same on every dial. `hand` draws one half of the moustache."""
    # The winding holes with the squares of the arbors in them; shutters come down over them, and their levers are the brows
    for s in (-1, 1):
        with f.frame(move(s * 0.31, 0.21, 0.1)):
            f.lathe("gilt", [(0.135, 0), (0.185, 0.0), (0.18, 0.04), (0.135, 0.045)], 24)
            f.lathe("hole", [(0.14, 0.02), (0.02, 0.02)], 24)
            f.block("glow", (0.1, 0.1, 0.05), (-0.03, -0.045, 0.04))
            h = 1 - 2 * min(max(p["lids"], 0.02), 0.98)
            a = math.degrees(math.asin(h))
            with f.frame(move(0, 0, 0.075), turn("z", s * 9)):
                f.plate("brass", disc(0.165, 17, a, 180 - a), 0.035)
            with f.frame(move(s * 0.2, 0.2, 0.06), turn("z", s * p["brow"])):
                f.plate("hole", [(s * 0.05, -0.035), (-s * 0.17, -0.055), (-s * 0.36, -0.02), (-s * 0.17, 0.05), (s * 0.05, 0.045)][::s], 0.05)
    with f.frame(move(0, 0, 0.17)):
        hand(f, p["hours"], 1, long)
    with f.frame(move(0, 0, 0.215)):
        hand(f, p["minutes"], -1, long)
    f.lathe("gilt", [(0.1, 0.14), (0.1, 0.24), (0.06, 0.3), (0, 0.31)], 18)


def enamel(f, p):
    """The dial that has only just come out of the kiln: white enamel on copper, the hours painted as far as four, the others in pencil."""
    with f.turning("z", 0):
        f.lathe("lake", [(0, -0.42), (0.6, -0.42), (0.8, -0.3), (0.84, 0.0)], 40, crease=50)
        f.lathe("copper", [(0.84, -0.05), (0.98, -0.03), (1.01, 0.05), (0.98, 0.11), (0.93, 0.115)], 48, crease=50)
        f.lathe("white", [(0.95, 0.1), (0.04, 0.1)], 48, crease=80)
    for r in (0.58, 0.88):
        f.lathe("pencil", [(r + 0.008, 0.104), (r - 0.008, 0.104)], 48)
    for k in range(5, 13):
        with f.frame(turn("z", -30 * k)):
            for a, b in ((0.58, 0.88), (0.68, 0.7)):
                f.plate("pencil", [(-0.012, a), (0.012, a), (0.012, b), (-0.012, b)], 0.008, 0.106)
    with f.frame(move(0, 0, 0.108)):
        numerals(f, 0.73, 0.27, 0.072, 1, 5, "hour")
    features(f, p)


def gilded(f, deg, curl, long):
    """A hand of the great dial for one half of the moustache: gilt on blue, and longer than the dial is wide."""
    way = curve([(0, 0.0), (-0.09 * curl, long * 0.3), (-0.07 * curl, long * 0.62), (0.08 * curl, long * 0.88), (0.24 * curl, long)], 18)
    d = np.gradient(way, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
    w = np.interp(np.linspace(0, 1, 18), [0, 0.18, 0.4, 0.72, 0.9, 1], [0.05, 0.155, 0.165, 0.09, 0.05, 0.012])[:, None]
    with f.spinning("z", -deg):
        for mat, wide, t, z in (("tracery", w + 0.04, 0.05, 0.0), ("gold", w, 0.05, 0.035)):
            f.plate(mat, np.vstack([way + n * wide, (way - n * wide)[::-1]]), t, z)


def tower_dial(f, p):
    """The dial that hangs in the tower: opal glass between iron ribs, with the light behind it, and so large that the hands fit."""
    with f.frame(move(0, 0.34, 0), scale(1.3)):
        with f.turning("z", 0):
            f.lathe("lake", [(0, -0.32), (0.6, -0.32), (0.8, -0.24), (0.84, 0.0)], 40, crease=50)
            f.lathe("gilt", [(0.84, -0.04), (0.98, -0.02), (1.02, 0.06), (0.985, 0.15), (0.91, 0.15), (0.895, 0.08)], 52, crease=50)
            f.lathe("opal", [(0.9, 0.1), (0.04, 0.1)], 52, crease=80)
        for r, w in ((0.565, 0.014), (0.875, 0.02)):
            f.lathe("tracery", [(r + w, 0.108), (r - w, 0.108)], 52)
        # Ribs between the hours, and a ring of small panes
        for k in range(12):
            with f.frame(turn("z", 30 * k + 15)):
                f.plate("tracery", [(-0.011, 0.3), (0.011, 0.3), (0.011, 0.87), (-0.011, 0.87)], 0.012, 0.106)
        with f.frame(move(0, 0, 0.108)):
            numerals(f, 0.725, 0.24, 0.056, mat="tracery")
        features(f, p, gilded, 1.16)


def turret(f, p):
    """The roof of a clock tower for a hat: copper gone green, gilt eaves, and a vane for a feather. Stands on its brim."""
    q = math.sqrt(2)
    slope = [(0.84, 0.045), (0.62, 0.2), (0.44, 0.44), (0.29, 0.78), (0.15, 1.12), (0.05, 1.32)]
    with f.turning("z", 0), f.frame(turn("z", 45)):  # throws no shade on the face
        f.lathe("gilt", [(0.1, -0.08), (0.88 * q, -0.08), (0.93 * q, -0.01), (0.88 * q, 0.06), (0.1, 0.06)], 4, False, crease=20)
        f.lathe("glass2", [(x * q, z) for x, z in slope], 4, False, crease=5)
        for k in range(4):
            with f.frame(turn("z", 90 * k)):
                f.tube("gilt", [((x + 0.01) * q, 0, z) for x, z in slope], [0.05, 0.03], 8)
    f.ball("gilt", (0, 0, 1.36), 0.1, 16)
    f.rod("gilt", (0, 0, 1.36), (0, 0, 1.68), 0.026, segs=8)
    with f.frame(move(0, 0, 1.6), turn("z", -p["look"] + p["vane"]), UPRIGHT):
        f.plate("gilt", [(-0.42, 0), (-0.24, 0.1), (-0.24, 0.025), (0.12, 0.025), (0.24, 0.12), (0.62, 0.14), (0.5, 0.0), (0.62, -0.14), (0.24, -0.12), (0.12, -0.025), (-0.24, -0.025), (-0.24, -0.1)], 0.04)


def little_turret(f, p):
    """On so large a head the hat looks as if it had shrunk in the rain."""
    with f.frame(move(-0.06, 0, 0.88), scale(0.6)):
        turret(f, p)


def paint_pot(f, p):
    """The painter has left his pot on him, and the brush in it."""
    with f.turning("z", 0):  # throws no shade on the face
        f.lathe("tin", [(0.05, -0.07), (0.58, -0.07), (0.62, -0.03), (0.62, 0.04), (0.69, 0.8), (0.74, 0.82), (0.74, 0.89), (0.67, 0.89),
                        (0.66, 0.8), (0.05, 0.8)], 40, crease=40)
        for z, r in ((0.2, 0.638), (0.6, 0.675)):
            f.lathe("tin", [(r - 0.02, z - 0.03), (r + 0.025, z - 0.02), (r + 0.025, z + 0.02), (r - 0.02, z + 0.03)], 40)
        f.lathe("paint", [(0.67, 0.84), (0.02, 0.84)], 32, crease=80)
        # Paint has run over the edge on the side that he shows
        f.lathe("paint", [(0.735, 0.72), (0.757, 0.74), (0.757, 0.9), (0.72, 0.92), (0.66, 0.9)], 24, crease=80, arc=(178, 322))
        for deg, z, r in ((186, 0.5, 0.05), (207, 0.18, 0.062), (229, 0.42, 0.055), (250, -0.02, 0.066), (272, 0.34, 0.058), (291, 0.12, 0.062),
                          (313, 0.52, 0.05)):
            a = math.radians(deg)
            q = lambda z: v(math.cos(a), math.sin(a), 0) * (0.632 + 0.09 * z) + v(0, 0, z)
            f.tube("paint", [q(0.8), q((0.8 + z) / 2), q(z + 0.08), q(z)], [r * 1.35, r * 0.85, r * 1.05, r * 0.7], 10)
        with f.frame(move(0, 0, 0.76), turn("y", 63)):
            f.ring("steel", 0.72, 0.022, (-90, 90), 26, 8)
        for s in (-1, 1):
            f.ball("steel", (0, s * 0.7, 0.76), 0.06, 12)
    with f.frame(turn("z", -p["look"] + p["vane"])):
        a, d = v(0.1, 0, 0.62), unit(v(0.42, -0.06, 0.9))
        turned(f, "copper", a, a + d * 0.42, [(0.1, 0), (0.1, 1)], 14)
        turned(f, "oak", a + d * 0.4, a + d * 1.2, [(0.08, 0), (0.1, 0.12), (0.06, 0.45), (0.075, 0.8), (0.05, 0.97), (0.02, 1)], 14)


# ---------------------------------------------------------------------------------------------------------------------
# Limbs
# ---------------------------------------------------------------------------------------------------------------------
def leg(f, hip, foot, way):
    """Oak breeches, a gilt garter, a steel stocking, and a buckled shoe with a red heel."""
    x, y, z, yaw, up = foot
    a, b = math.radians(yaw), math.radians(up)
    ankle = v(x, y, z + 0.24)
    knee, ankle = bent(hip, ankle, THIGH, SHIN, way)
    turned(f, "oak", hip, knee, [(0.17, 0), (0.24, 0.14), (0.25, 0.32), (0.17, 0.8), (0.18, 0.86), (0.15, 1)], 20)
    f.ball("oak", hip, 0.21, 18)
    d = unit(ankle - knee)
    turned(f, "steel", knee, ankle, [(0.12, 0), (0.165, 0.25), (0.15, 0.42), (0.085, 0.82), (0.1, 1)], 18)
    turned(f, "gilt", knee - d * 0.05, knee + d * 0.13, [(0.12, 0), (0.185, 0.2), (0.185, 0.75), (0.13, 1)], 18)
    shoe(f, ankle, v(-math.cos(a) * math.cos(b), -math.sin(a) * math.cos(b), math.sin(b)))


def shoe(f, ankle, toe):
    with f.frame(aim(ankle, toe, up=(0, 0, 1))):  # z along the shoe, x up
        f.tube("iron", [(-0.07, 0, -0.17), (-0.08, 0, 0.0), (-0.12, 0, 0.24), (-0.155, 0, 0.46), (-0.17, 0, 0.55)], [0.09, 0.15, 0.135, 0.09, 0.03], 18, flat=0.85, up=(1, 0, 0))
        f.block("black", (0.05, 0.2, 0.42), (-0.225, 0, 0.27), 0.02)
        f.block("lake", (0.11, 0.17, 0.16), (-0.19, 0, -0.1), 0.02)
        f.block("gilt", (0.045, 0.2, 0.13), (0.03, 0, 0.18), 0.015)


def sleeve(f, a, elbow, b):
    """An arm: a red sleeve, a brass elbow and the steel rod that leads off to the hand."""
    turned(f, "lake", a, elbow, [(0.17, 0), (0.19, 0.25), (0.14, 0.9), (0.14, 1)], 18)
    turned(f, "steel", elbow, b, [(0.09, 0), (0.125, 0.25), (0.09, 0.75), (0.09, 1)], 16)
    joint(f, elbow, 0.175)
    d = b - elbow
    turned(f, "gilt", b - d * 0.28, b - d * 0.06, [(0.1, 0), (0.13, 0.3), (0.21, 0.92), (0.21, 1), (0.1, 1)], 18)


def pointing(elev, out):
    """The way of a blade, and what is upward from it in the plane the viewer sees."""
    e, o = math.radians(elev), math.radians(out)
    d = v(-math.cos(e) * math.cos(o), -math.sin(o), math.sin(e) * math.cos(o))
    n = unit(np.cross(d, v(0, 1, 0)))
    return d, n if n[2] > 0 or abs(n[2]) < 1e-3 and n[0] < 0 else -n


def giving(hand, d, n, bow, long=FOIL, k=40):
    """The way along a blade that is bent by `bow` degrees, and 0..1 along it."""
    s = np.linspace(0, 1, k)
    turn_ = np.radians(bow) * (0.5 - s)
    step = np.cos(turn_)[:, None] * d + np.sin(turn_)[:, None] * n
    return hand + d * 0.3 + np.vstack([np.zeros(3), np.cumsum((step[1:] + step[:-1]) / 2, axis=0)]) * long / (k - 1), s


def fist(f, hand, d):
    """Fingers around a grip that points along `d`."""
    turned(f, "leather", hand - d * 0.24, hand + d * 0.2, [(0.06, 0), (0.06, 1)], 12)
    with f.frame(aim(hand, d, up=(0, 1, 0))):
        f.ball("paper", (0.03, 0, 0), (0.13, 0.13, 0.17), 18)
        for k in range(4):
            with f.frame(move(0, 0, 0.12 - 0.08 * k)):
                f.ring("paper", 0.098, 0.042, (20, 300), 14, 8)


def sword(f, hand, elev, out, bow):
    """The minute hand of the great dial: its counterpoise for a pommel, a wheel for a guard, and a long blade that gives."""
    d, n = pointing(elev, out)
    fist(f, hand, d)
    with f.frame(aim(hand - d * 0.38, v(0, -1, 0), up=d)):
        f.ring("gilt", 0.12, 0.045, segs=26, thin=8)
    with f.frame(aim(hand + d * 0.24, d, up=(0, 1, 0))):
        f.gear("brass", 0.3, 0.07, 14, 0, tooth=0.2)
        f.lathe("gilt", [(0.24, 0.02), (0.2, 0.09), (0.09, 0.16), (0.07, 0.26), (0, 0.26)], 22)
    way, s = giving(hand, d, n, bow)
    half = np.interp(s, [0, 0.03, 0.62, 0.72, 0.8, 0.88, 1], [0.05, 0.11, 0.075, 0.066, 0.135, 0.076, 0.01])
    f.tube(BLADE, way, half, 10, flat=0.35)
    return way[-1]


def great_hand(f, hand, elev, out, bow):
    """The minute hand from outside, as it comes from the gilder: a broad pierced blade, and the counterpoise behind the fist."""
    d, n = pointing(elev, out)
    fist(f, hand, d)
    with f.frame(aim(hand - d * 0.42, v(0, -1, 0), up=d)):
        f.plate("tracery", disc(0.27, 26), 0.06)
        f.lathe("gold", [(0.23, 0.02), (0.23, 0.06), (0.1, 0.08), (0.02, 0.08)], 26, crease=50)
    with f.frame(aim(hand + d * 0.25, d, up=(0, 1, 0))):
        f.lathe("gilt", [(0.05, -0.05), (0.28, -0.03), (0.31, 0.02), (0.24, 0.08), (0.05, 0.1)], 22)
    way, s = giving(hand, d, n, bow)
    half = np.interp(s, [0, 0.04, 0.12, 0.3, 0.62, 0.7, 0.78, 0.86, 1], [0.06, 0.17, 0.22, 0.175, 0.085, 0.09, 0.2, 0.11, 0.008])
    f.tube("gold", way, half, 10, flat=0.24)
    # Where it is pierced one sees the blue behind it
    for a, b, w in ((3, 12, 0.1), (14, 23, 0.065)):
        f.tube("tracery", way[a:b], w * np.sin(np.linspace(0.12, math.pi - 0.12, b - a)) ** 0.6, 10, flat=0.62)
    return way[-1]


def brush(f, hand, elev, out, bow):
    """The long brush of a dial painter, with his dipper for a guard. What gives most is the hair."""
    d, n = pointing(elev, out)
    fist(f, hand, d)
    turned(f, "oak", hand - d * 0.62, hand - d * 0.2, [(0.02, 0), (0.05, 0.05), (0.075, 0.35), (0.06, 1)], 14)
    with f.frame(aim(hand + d * 0.24, d, up=(0, 1, 0))):
        f.lathe("tin", [(0.05, -0.02), (0.16, 0.0), (0.27, 0.09), (0.31, 0.2), (0.27, 0.2), (0.23, 0.12), (0.05, 0.06)], 26, crease=50)
        f.lathe("paint", [(0.285, 0.17), (0.05, 0.17)], 26, crease=80)
    way, s = giving(hand, d, n, bow)
    f.tube("oak", way[:30], np.interp(s[:30], [0, 0.2, 0.74], [0.075, 0.09, 0.05]), 12)
    f.tube("copper", way[27:33], [0.075, 0.09, 0.08, 0.085, 0.1, 0.1], 14)
    f.tube("hair", way[31:38], [0.09, 0.115, 0.13, 0.135, 0.13, 0.11, 0.09], 14)
    f.tube("paint", way[35:], [0.125, 0.128, 0.105, 0.06, 0.012], 14)
    return way[-1]


def gloved(f, hand, deg):
    """The free hand, held as if a lady were about to take it."""
    c = math.radians(deg)
    d, n = v(math.cos(c), 0, math.sin(c)), v(-math.sin(c), 0, math.cos(c))
    n = n if n[2] > 0 else -n
    f.ball("paper", hand + d * 0.05, (0.17, 0.13, 0.17), 16)
    for k, (y, long, drop) in enumerate(((-0.12, 0.44, 0.08), (-0.04, 0.52, 0.12), (0.04, 0.5, 0.2), (0.12, 0.4, 0.3))):
        q = hand + d * 0.08 + v(0, y, 0)
        f.tube("paper", curve([q, q + d * long * 0.5 + n * 0.05, q + d * long - n * drop], 8), [0.062, 0.055, 0.034], 8)
    q = hand + v(0, -0.1, 0)
    f.tube("paper", curve([q, q + d * 0.12 - n * 0.1, q + d * 0.24 - n * 0.16], 6), [0.05, 0.03], 8)


HEART = [(0, -0.15), (0.075, -0.075), (0.14, 0.01), (0.14, 0.075), (0.095, 0.12), (0.045, 0.115), (0, 0.07), (-0.045, 0.115), (-0.095, 0.12), (-0.14, 0.075), (-0.14, 0.01), (-0.075, -0.075)]


def heart(f, p):
    """Anchor and pendulum, on the sheet of the chest, hung at the throat."""
    with f.frame(move(0.0, 1.93, 0.64), turn("z", p["anchor"])):
        f.plate("gilt", [(-0.3, -0.26), (-0.22, -0.24), (-0.17, -0.1), (0, -0.04), (0.17, -0.1), (0.22, -0.24), (0.3, -0.26), (0.27, -0.04), (0.1, 0.08), (-0.1, 0.08), (-0.27, -0.04)], 0.08)
    f.rod("steel", (0.0, 1.93, 0.2), (0.0, 1.93, 0.86), 0.05, segs=12)
    # It hangs straight, however he leans
    with f.frame(move(0.0, 1.93, 0.82), turn("z", p["pendulum"] - p["lean"])):
        f.rod("steel", (0, 0, 0), (0, -1.44, 0), 0.036, segs=10)
        with f.frame(move(0, -1.5, 0)):
            f.lathe("gilt", [(0, -0.09), (0.2, -0.07), (0.3, -0.02), (0.3, 0.03), (0.25, 0.07)], 32, crease=60)
            f.lathe("paper", [(0.255, 0.06), (0.14, 0.085), (0.03, 0.095)], 32, crease=80)
            with f.frame(move(0, 0, 0.09), scale(1.12, 1.12, 1)):
                f.plate("crimson", HEART, 0.04)


def epaulette(f, p):
    """The fly, which brakes the striking train, spins on his shoulder."""
    f.rod("steel", (0, 0, -0.1), (0, 0, 0.2), 0.05, segs=12)
    with f.turning("z", -p["fly"] * 90):
        for k in range(4):
            with f.frame(turn("z", 90 * k + 20), move(0.12, 0, 0.1), turn("x", 24)):
                f.plate("gilt", [(0, -0.035), (0.1, -0.13), (0.34, -0.15), (0.34, 0.15), (0.1, 0.13), (0, 0.035)], 0.035)
        f.lathe("brass", [(0.13, 0.04), (0.13, 0.15), (0.06, 0.2), (0, 0.2)], 18)


def tails(f, p, trunk):
    """The two weights on their ropes behind him."""
    for s, long, x in ((-1, p["ropes"][0], 1.4), (1, p["ropes"][1], 1.14)):
        top = at(trunk, x, s * 0.2, 0.1)
        long = min(long, top[2] - 0.86)  # there is the floor
        with f.frame(trunk, move(x, s * 0.2, 0.1), UPRIGHT):
            f.lathe("brass", [(0, -0.05), (0.12, -0.05), (0.08, 0), (0.12, 0.05), (0, 0.05)], 18, crease=60)
        f.beam("iron", at(trunk, 1.0, s * 0.2, 0.02), at(trunk, x, s * 0.2, 0.1), 0.05, 0.09)
        with f.frame(move(*top), turn("y", -p["sway"])):
            turned(f, "card", v(0.1, 0, 0), v(0.1, 0, -long), [(0.022, 0), (0.022, 1)], 8)
            with f.frame(move(0.1, 0, -long)):
                f.lathe("iron", [(0, -0.78), (0.13, -0.78), (0.15, -0.74), (0.15, -0.1), (0.1, -0.04), (0, -0.04)], 20)
                for z in (-0.72, -0.18):
                    f.lathe("gilt", [(0.15, z - 0.03), (0.17, z - 0.03), (0.17, z + 0.03), (0.15, z + 0.03)], 20)
                f.ring("steel", 0.05, 0.015, segs=12, thin=6)


# ---------------------------------------------------------------------------------------------------------------------
# All of him
# ---------------------------------------------------------------------------------------------------------------------
def clock(chest, dial, roof, weapon=sword, **pose):
    p = {**REST, **pose}
    # Wheels that have gone on by a whole pitch of the spokes stand as before
    p["train"], p["escape"], p["fly"] = p["train"] % 4, p["escape"] % 1, p["fly"] % 1
    f = Foe()
    trunk = move(*p["hips"]) @ turn("z", p["twist"]) @ turn("y", -p["lean"])
    chest_sheet = trunk @ UPRIGHT
    with f.frame(trunk):
        chest(f, p)
    with f.frame(chest_sheet):
        heart(f, p)
    tails(f, p, trunk)
    # Legs: the knees go out over the toes
    for s, foot in ((-1, p["front"]), (1, p["rear"])):
        a = math.radians(foot[3])
        leg(f, at(trunk, s * HIP[0], 0, HIP[1]), foot, v(-math.cos(a) + 0.9 * (s > 0), -math.sin(a) * 0.6, 0.35))
    # The free arm, behind the head
    x, z = SHOULDER
    s = at(trunk, x, 0, z)
    f.ball("lake", s, 0.24, 20)
    c, reach, out = p["off"]
    to = s + v(math.cos(math.radians(c)) * reach, -out, math.sin(math.radians(c)) * reach)
    elbow, to = bent(s, to, UPPER, FORE, v(1.0, -0.15, -0.25))
    sleeve(f, s, elbow, to)
    gloved(f, to, p["wrist"])
    with f.frame(chest_sheet, move(x + 0.02, z + 0.05, 0.34)):
        epaulette(f, p)
    # The sword arm
    s = at(trunk, -x, 0, z)
    f.ball("lake", s, 0.24, 20)
    with f.frame(chest_sheet, move(-x, z, 0.2)):
        f.lathe("gilt", [(0.2, 0), (0.2, 0.05), (0.12, 0.09), (0.07, 0.15), (0, 0.16)], 20)
    c, reach, out = p["hand"]
    to = s + v(-math.cos(math.radians(c)) * reach, -out, math.sin(math.radians(c)) * reach)
    elbow, to = bent(s, to, UPPER, FORE, v(0.25, -0.35, -1.0))
    sleeve(f, s, elbow, to)
    weapon(f, to, *p["foil"], p["bow"])
    # Neck, ruff and head: the head is held upright, however the trunk leans
    neck = at(trunk, 0, 0, NECK)
    turned(f, "steel", at(trunk, 0, 0, SHOULDER[1]), neck, [(0.12, 0), (0.12, 1)], 16)
    with f.frame(move(*neck), turn("z", p["twist"]), turn("y", -0.5 * p["lean"] - 0.5 * p["nod"])):
        with f.turning("z", p["escape"] * 30, lit=move(-2, -2, 1.5)):
            f.gear("paper", 0.62, 0.17, 12, 0, tooth=0.26)
        f.lathe("gilt", [(0.4, 0.05), (0.36, 0.13), (0, 0.13)], 26)
    with f.frame(move(*neck), turn("z", p["twist"] + p["look"]), turn("y", -p["nod"]), turn("x", p["tilt"])):
        with f.frame(move(0, 0, 1.08), FACE):
            dial(f, p)
        hop, slip = p["hat"]
        with f.frame(move(-0.3, 0, 1.86 + hop), turn("y", -slip), move(0.38, 0, 0)):
            roof(f, p)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How he moves
# ---------------------------------------------------------------------------------------------------------------------
def beat(i):
    """0 to 1 in two ticks: the train waits, falls on, and rests on the anchor with a little recoil."""
    return float(np.interp(i, [0, 6, 7, 8, 9, 18, 19, 20, 21, 24], [0, 0, 0.3, 0.54, 0.5, 0.5, 0.8, 1.04, 1.0, 1.0]))


def idle(i):
    w = i / 24 * TAU
    s, late = math.sin(w), math.sin(w - 0.8)
    x, y, z = REST["hips"]
    jolt = {7: 1.0, 8: 0.6, 19: 1.0, 20: 0.6}.get(i, 0.0)
    a, reach, out = REST["hand"]
    b, far, side = REST["off"]
    return dict(
        hips=(x, y, z + 0.018 * s), lean=REST["lean"] + 0.4 * late, pendulum=11 * math.cos(w), anchor=6 * max(-1.0, min(1.0, 2.2 * math.cos(w - 0.35))),
        train=4 * beat(i), escape=beat(i), fly=i / 24, hours=240 + 5 * jolt, minutes=120 - 5 * jolt,
        # The point draws a circle: across with the arm, up and down with the wrist
        hand=(a + 1.0 * s, reach + 0.09 * math.cos(w), out), foil=(30 + 4.2 * s, 3.0 * math.cos(w)),
        off=(b + 0.8 * late, far, side), wrist=REST["wrist"] + 4 * late, nod=0.6 * late, vane=3 * s, lids={13: 0.7, 14: 0.97, 15: 0.7}.get(i, REST["lids"]), sway=1.2 * late,
    )


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    """Frame `i` on the way through `poses`, each a frame number and what differs then from the guard."""
    return {**START, **play(i, START, poses, **fixed)}


def hit(i):
    """He is struck in the works: the hands fly round, the hat hops, and by the seventh frame nothing has happened."""
    x, y, z = START["hips"]
    back = dict(hips=(x + 0.1, y, z - 0.1), lean=-11.0, hand=(16.0, 1.2, 0.2), foil=(66.0, 6.0), off=(76.0, 1.86, 0.0), wrist=64.0, nod=-9.0, tilt=8.0, look=30.0, hat=(0.26, -8.0), lids=0.02, brow=-16.0, pendulum=-34.0, sway=12.0, vane=150.0, anchor=-14.0)
    over = dict(hips=(x + 0.06, y, z - 0.16), lean=-4.0, hand=(2.0, 1.3, 0.2), foil=(50.0, 0.0), off=(56.0, 1.74, 0.0), wrist=-220.0, nod=7.0, tilt=-7.0, look=46.0, hat=(0.06, 5.0), lids=0.06, brow=-10.0, pendulum=26.0, sway=-10.0, vane=290.0, anchor=12.0)
    fore = dict(hips=(x - 0.03, y, z - 0.04), lean=0.0, hand=(-16.0, 1.44, 0.12), foil=(26.0, 0.0), nod=3.0, tilt=1.0, hat=(0.0, -1.0), lids=0.5, brow=18.0, pendulum=2.0, sway=4.0, vane=375.0)
    # The two hands overtake each other, so that at no time they look like a clock that has merely another time
    h, m = (0, 110, 250, 410, 590, 715, 734, 720)[i], (0, 190, 390, 610, 890, 1068, 1064, 1080)[i]
    return act(i, [(0, {}), (1, back), (3, over), (5, fore), (7, dict(vane=START["vane"] + 360))], hours=START["hours"] + h % 720, minutes=START["minutes"] + m % 1080,
                train=(0, -0.9, -1.5, -0.8, 0.3, 0.1, 0, 0)[i], escape=(0, -0.3, -0.5, -0.3, 0.1, 0, 0, 0)[i], fly=(0, 0.5, 0.9, 1.3, 1.6, 1.8, 1.95, 2)[i])


def strike(i):
    """The salute that is due to an opponent, then the lunge, on the stroke; the blade bends, and he is back on guard."""
    x, y, z = START["hips"]
    fx, fy, fz, fa, _ = START["front"]
    rx, ry, rz, ra, _ = START["rear"]
    salute = dict(hips=(x + 0.04, y, z + 0.04), lean=-4.0, hand=(20.0, 0.86, 0.3), foil=(86.0, 0.0), nod=9.0, look=30.0, off=(50.0, 1.5, 0.0), lids=0.85, brow=4.0, hat=(0.0, 3.0), pendulum=-8.0, sway=0.0)
    point = dict(hips=(x - 0.2, y, z - 0.18), lean=2.0, hand=(4.0, 1.6, 0.1), foil=(10.0, 0.0), front=(fx - 0.5, fy, 0.3, fa, 26.0), nod=2.0, look=26.0, off=(38.0, 1.8, 0.0), wrist=-240.0, lids=0.3, brow=22.0, pendulum=-20.0, sway=12.0)
    lunge = dict(hips=(x - 0.8, y, z - 1.06), lean=20.0, hand=(11.0, 1.93, 0.05), foil=(9.0, 0.0), front=(fx - 1.66, fy, 0.05, fa, 0.0), rear=(rx + 0.62, ry, 0.0, 50.0, 0.0), nod=2.0, look=22.0, off=(-6.0, 1.94, 0.0), wrist=-358.0, lids=0.2, brow=26.0,
                 hat=(0.05, -7.0), pendulum=34.0, sway=48.0)
    press_on = {**lunge, "hips": (x - 0.9, y, z - 1.12), "lean": 23.0, "bow": 62.0, "foil": (12.0, 0.0), "pendulum": 24.0, "sway": 30.0, "hat": (0.0, 4.0), "nod": 4.0}
    hold = {**lunge, "hips": (x - 0.87, y, z - 1.09), "bow": 34.0, "foil": (11.0, 0.0), "pendulum": 4.0, "sway": 8.0, "hat": (0.0, 0.0)}
    back = dict(hips=(x - 0.42, y, z - 0.24), lean=2.0, hand=(-4.0, 1.6, 0.1), foil=(24.0, 0.0), front=(fx - 0.62, fy, 0.16, fa, 10.0), rear=(rx, ry, 0.0, ra, 0.0), off=(40.0, 1.8, 0.0), wrist=-240.0, look=34.0, pendulum=-14.0, sway=-6.0)
    return act(i, [(0, {}), (3, salute), (5, point), (7, lunge), (8, press_on), (9, hold), (11, back), (13, {})], hours=START["hours"], minutes=START["minutes"],
                train=4 * min(i, 12) / 6, escape=min(i, 12) / 6, fly=(0, 0.2, 0.5, 0.8, 1.4, 2.2, 3.0, 3.8, 4.6, 5.3, 6.0, 6.5, 6.85, 7)[i], anchor=START["anchor"] * (1 if i % 2 == 0 or i > 11 else -1))


def fall(i):
    """The hands drop to half past six and the weights run down; he sits, and what goes on longest is the pendulum."""
    x, y, z = START["hips"]
    fx, fy, fz, fa, _ = START["front"]
    rx, ry, rz, ra, _ = START["rear"]
    stiff = dict(hips=(x + 0.08, y, z + 0.05), lean=-9.0, hand=(-6.0, 1.4, 0.15), foil=(48.0, 0.0), off=(56.0, 1.8, 0.0), wrist=-230.0, nod=-7.0, look=46.0, lids=0.02, brow=-16.0, hat=(0.12, -5.0), ropes=(0.42, 0.7))
    sag = dict(hips=(x - 0.36, y, z - 0.42), lean=-2.0, hand=(-38.0, 1.4, 0.25), foil=(2.0, 6.0), off=(0.0, 1.3, 0.0), wrist=-320.0, nod=6.0, look=46.0, tilt=4.0, lids=0.2, brow=-14.0, hat=(0.0, 2.0), ropes=(2.0, 2.0))
    sit = dict(hips=(x - 0.46, y, 0.46), lean=-12.0, front=(-2.5, -0.12, 0.08, 4.0, 62.0), rear=(-2.16, 0.3, 0.05, -8.0, 62.0), hand=(-34.0, 1.62, 0.3), foil=(-6.0, 6.0), off=(-60.0, 1.8, 0.1), wrist=-350.0, nod=-4.0, look=46.0, tilt=-5.0, lids=0.3, brow=-10.0, hat=(0.34, -4.0), ropes=(2.0, 2.0))
    settle = {**sit, "lean": -5.0, "hand": (-46.0, 1.5, 0.3), "foil": (-17.0, 4.0), "nod": 14.0, "tilt": 3.0, "lids": 0.6, "hat": (0.0, 8.0)}
    end = {**settle, "hips": (x - 0.46, y, 0.44), "lean": -2.0, "nod": 22.0, "tilt": 7.0, "lids": 0.98, "brow": -4.0, "hat": (0.0, 15.0), "hand": (-48.0, 1.46, 0.3)}
    drop = [(0, 0.0), (2, 0.2), (4, 1.12), (6, 0.9), (8, 1.05), (10, 1.0), (15, 1.0)]
    down = float(np.interp(i, *zip(*drop)))
    return act(i, [(0, {}), (2, stiff), (5, sag), (8, sit), (9, {**sit, "hips": (x - 0.46, y, 0.56)}), (11, settle), (14, end), (15, end)], hours=START["hours"] + (195 - 240) * down, minutes=START["minutes"] + (180 - 120) * down,
                train=float(np.interp(i, [0, 2, 8, 11], [0, 2, 34, 36])), escape=float(np.interp(i, [0, 2, 8, 11], [0, 1, 9, 9])), fly=float(np.interp(i, [0, 3, 8, 12, 15], [0, 1, 6, 8, 8.25])),
                anchor=0.0 if i > 9 else START["anchor"] * (1 - 2 * (i % 2)), pendulum=(11, 6, -14, -20, 4, 22, 8, -16, -10, 9, 7, -5, -3, 2, 0.6, 0)[i], vane=float(np.interp(i, [0, 3, 8, 12, 15], [START["vane"], 40, -60, 20, 8])))


# Nothing on him has been painted but four hours, in blue
BARE = dict(
    lake=stuff((232, 228, 216), (66, 70, 96), 0.8, 0.4),
    gilt=stuff((250, 158, 98), (100, 38, 14), 1.0, 0.36),
    brass=stuff((236, 138, 84), (92, 34, 14), 1.0, 0.42),
    oak=stuff((255, 230, 184), (104, 72, 40), 0.9, 0.4),
    white=stuff((226, 238, 255), (84, 90, 120), 0.6, 0.0),
    hour=stuff((44, 96, 214), (24, 56, 150), 1.0, 0.0, 0.5),
    pencil=stuff((150, 150, 168), (110, 110, 130), 0.8, 0.0, 0.0),
    paint=stuff((66, 128, 236), (10, 24, 96), 1.0, 0.16),
    hair=stuff((196, 132, 78), (70, 34, 14), 1.0, 0.5),
    tin=stuff((198, 210, 224), (40, 48, 74), 1.0, 0.4),
)

# Green iron, a dial with the light behind it, and gold leaf on the hands
GREAT = dict(
    lake=stuff((70, 164, 126), (8, 48, 42), 1.0, 0.45),
    glass2=stuff((150, 120, 200), (40, 22, 74), 1.0, 0.45),
    opal=stuff((222, 246, 246), (60, 92, 120), 0.9, 0.0, 0.8, True),
    tracery=stuff((44, 66, 140), (12, 18, 60), 1.0, 0.0, 0.6),
    gold=stuff((255, 200, 58), (112, 58, 4), 1.0, 0.16),
)

CLIPS = dict(idle=idle, hit=hit, strike=strike, fall=fall)


def drooping(i):
    """The great hands are too broad to hang one upon the other."""
    p, by = fall(i), 13 * min(i / 4, 1.0)
    return {**p, "hours": p["hours"] + by, "minutes": p["minutes"] - by}


FOES = {
    "clock_flatbed": dict(make=functools.partial(clock, flatbed, opal, turret), clips=CLIPS, room=(120, 12, 6), **VIEW),
    "clock_enamel": dict(make=functools.partial(clock, flatbed, enamel, paint_pot, brush), clips=CLIPS, room=(120, 12, 6), stuffs=BARE, **VIEW),
    "clock_dial": dict(make=functools.partial(clock, flatbed, tower_dial, little_turret, great_hand), clips={**CLIPS, "fall": drooping},
                       room=(120, 12, 6), stuffs=GREAT, **VIEW),
}
