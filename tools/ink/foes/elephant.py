"""The beam engine, awake. Dickens wrote that its piston works "like the head of an elephant in a state of melancholy madness", and so it does:
the beam carries the head, four fluted columns are the legs, the two flywheels are the ears, and the boiler is the round grey body.

Everything that moves is one linkage. The cranks sit on the shaft of the flywheels, two rods go up from them to the cross-tail of the beam, and at
the other end of the beam hang the links, the crosshead and the piston rod. Only the angle of the crank is given; `geared` finds the rest.
"""

from __future__ import annotations

import functools
import math
import types

import numpy as np

from bestiary import UPRIGHT
from clock import at, bent, turned
from drain import mix
from kit import TAU, Foe, aim, apply, curve, frames, keys, move, scale, stuff, turn, unit, v
from steam import drift, facing, wisp
from still import play

VIEW = dict(yaw=36, raised=8)
SHEET = facing(**VIEW)
NONE = 1e-4

# As the body stands at rest, with the floor at z = 0
MID, LONG, WIDE = 0.45, 1.65, 1.16  # the middle of the boiler, half its length and half its width
TRUNNION = v(0.35, 0, 4.16)  # what the beam rocks on
SHAFT = v(-1.0, 0, 2.72)  # of the flywheels
EAR, OUT = 1.06, 1.52  # radius of a flywheel, and how far from the middle it runs
CRANK, ROD = 0.165, 1.3
FORE, WRIST, HIND = 1.98, 1.34, 1.15  # along the beam from the trunnion: the head, the cross-tail, the links
LINK = 0.44
CYLINDER = TRUNNION[0] + HIND * 0.99
HIPS = ((-0.66, -0.76), (-0.66, 0.76), (1.38, -0.74), (1.38, 0.74))  # near fore, far fore, near hind, far hind
HIP, UPPER, LOWER = 1.56, 0.74, 0.665  # height of the hips, and the two drums of a column
PIVOT = (1.6, 0, 1.3)  # what it rears about
SINK, SKULL, HANG = 0.0, 1.12, (-0.18, 0, -0.74)  # all of the body higher, how large the head is, and where it hangs on the end of the beam
TRUNK, FAT = 1.0, 1.0  # how long and how thick the trunk is

PUFFS = 5

REST = dict(
    body=(0.0, 0.0, 0.0),  # out of its place
    pitch=0.0,  # degrees that it rears
    twist=0.0,  # toward the viewer
    crank=205.0,  # degrees, counter-clockwise as seen; the head is low at 270
    spin=None,  # the flywheels, if they no longer turn with the crank
    broken=0.0,  # 0..1: the rods are off the cranks,
    beam=0.0,  # and this is the slope of the beam then
    sway=(0.0, 0.0),  # how the loose rods hang
    nod=5.0,  # the head about its pin
    look=10.0,
    feet=((0.0, 0.0, 0.0, 0.0),) * 4,  # each: out of its place along x, y and z, and degrees that the sole tips back
    trunk=(30.0, 6.0, -8.0, -10.0, 10.0, 88.0, 125.0),  # which way it goes at even distances: 0 down, 90 ahead, 180 up
    aside=10.0,  # degrees that the trunk is away from the viewer,
    bend=0.0,  # and more of them at its end
    long=3.0,
    lids=(0.3, 0.24),
    gaze=(0.0, -0.3),
    lip=0.0,
    tail=(4.0, 0.0),
    tear=0.2,  # 0..1 on its way from the eye to the floor
    gulp=(0.0, 0.0),  # a bulge in the trunk: where, and how large
    puffs=(),
)


# ---------------------------------------------------------------------------------------------------------------------
# The linkage
# ---------------------------------------------------------------------------------------------------------------------
def geared(crank):
    """The slope of the beam, in degrees with the head up, for an angle of the crank: the rod between both keeps its length."""
    a = math.radians(crank)
    pin = SHAFT + v(math.cos(a), 0, math.sin(a)) * CRANK
    d = pin - TRUNNION
    far = math.hypot(d[0], d[2])
    return math.degrees(math.atan2(d[2], -d[0]) + math.acos((WRIST**2 + far**2 - ROD**2) / (2 * WRIST * far)))


def slope(p):
    s = geared(p["crank"])
    return s + (p["beam"] - s) * p["broken"]


def bones(p):
    """The frames of the body, of the beam and of the head."""
    x, y, z = p["body"]
    pivot = PIVOT
    body = move(x, y, z + SINK) @ move(*pivot) @ turn("z", p["twist"]) @ turn("y", p["pitch"]) @ move(*(-q for q in pivot))
    beam = body @ move(*TRUNNION) @ turn("y", slope(p))
    head = beam @ move(-FORE, 0, 0) @ turn("y", p["nod"]) @ turn("z", p["look"]) @ move(*HANG) @ scale(SKULL)
    return body, beam, head


# ---------------------------------------------------------------------------------------------------------------------
# Parts
# ---------------------------------------------------------------------------------------------------------------------
def fluted(f, mat, a, b, profile, flutes=14):
    """A drum of a column from `a` to `b`, with flutes: shaded along its length, and dark in the grooves."""
    n = np.linalg.norm(b - a)
    t, r = np.array([q[1] for q in profile]) * n, np.array([q[0] for q in profile])
    with f.frame(aim(a, b - a, up=(0, 1, 0))):
        f.lathe(mat, [(q, z) for q, z in zip(r, t)], 42)
        for i in range(flutes):
            c, d = math.cos(i / flutes * TAU), math.sin(i / flutes * TAU)
            z = np.linspace(0.06, n - 0.06, 6)
            way = [(c * q, d * q, h) for q, h in zip(np.interp(z, t, r), z)]
            f.ribbon("flute", way, [0.02, 0.05, 0.055, 0.055, 0.05, 0.02], 0.03, side=(-d, c, 0))


def nuts(f, mat, r, z, n, size=0.05, start=0.0):
    for i in range(n):
        a = start + i / n * TAU
        with f.frame(move(math.cos(a) * r, math.sin(a) * r, z)):
            f.lathe(mat, [(size, 0), (size, size * 0.8), (size * 0.4, size * 1.3), (0.01, size * 1.3)], 8, crease=30)


def column(f, hip, foot, tip, body, heading, cuff=None):
    """A leg: a capital, two fluted drums with a ring where they meet, and a flanged foot whose nuts are its toenails."""
    # A knee that has no room above the floor gives to the side
    for t in np.linspace(0, 3, 61):
        knee, ankle = bent(hip, foot + v(0, 0, 0.16), UPPER, LOWER, heading @ v(-1, math.copysign(t, hip[1]), 0.1 + t))
        if knee[2] > 0.36:
            break
    with f.frame(move(*hip), np.block([[body[:3, :3], np.zeros((3, 1))], [np.zeros((1, 3)), 1]])):
        f.lathe("hide", [(0.3, -0.13), (0.37, -0.12), (0.45, 0.0), (0.45, 0.1), (0.3, 0.1)], 32, crease=30)
    fluted(f, "hide", hip, knee, [(0.36, 0), (0.35, 0.5), (0.325, 1)])
    fluted(f, "hide", knee, ankle, [(0.325, 0), (0.33, 0.5), (0.35, 1)])
    f.ball("hide", knee, (0.33, 0.33, 0.2), 24)
    way = unit(unit(ankle - knee) + unit(knee - hip)) * 0.06
    turned(f, "brass", knee - way, knee + way, [(0.3, 0), (0.385, 0.2), (0.385, 0.8), (0.3, 1)], 28)
    with f.frame(move(*ankle), np.block([[heading, np.zeros((3, 1))], [np.zeros((1, 3)), 1]]), turn("y", tip), move(0, 0, -0.16)):
        f.lathe("hide", [(0.3, 0.0), (0.47, 0.0), (0.48, 0.12), (0.4, 0.17), (0.36, 0.26), (0.3, 0.26)], 36, crease=30)
        for i in range(5):
            a = math.radians(180 + (i - 2) * 37 + 14)
            with f.frame(aim((math.cos(a) * 0.45, math.sin(a) * 0.45, 0.07), (math.cos(a), math.sin(a), 0.25))):
                f.ball("ivory", (0, 0, 0), (0.1, 0.1, 0.075), 14)
        if cuff:
            cuff(f)


def boiler(f):
    """The body: plates in courses, riveted over straps, on an iron belt that the columns carry."""
    belly = [(0.2, 1.16), (0.62, 1.2), (0.95, 1.36), (1.13, 1.66), (1.16, 2.0), (1.13, 2.36), (1.0, 2.72), (0.76, 2.98), (0.42, 3.14), (0.1, 3.18)]
    way = curve([(r, 0, z) for r, z in belly], 40)
    with f.frame(move(MID, 0, 0), scale(LONG / WIDE, 1, 1)):
        f.lathe("hide", [(r, z) for r, _, z in way], 56, crease=60)
        f.lathe("hide2", [(1.1, 1.52), (1.2, 1.52), (1.22, 1.58), (1.22, 1.7), (1.17, 1.78), (1.1, 1.78)], 56)
        f.lathe("brass", [(1.2, 1.6), (1.245, 1.61), (1.245, 1.67), (1.2, 1.68)], 56)
        for z in (2.3, 2.84):
            r = float(np.interp(z, way[:, 2], way[:, 0]))
            r1 = float(np.interp(z + 0.13, way[:, 2], way[:, 0]))
            f.lathe("hide", [(r - 0.02, z - 0.005), (r + 0.035, z), (r1 + 0.035, z + 0.13), (r1 - 0.02, z + 0.135)], 56)
    ring = lambda r, a, z: v(MID + math.cos(a) * r * LONG / WIDE, math.sin(a) * r, z)
    spots = []
    for z in (2.365, 2.905):
        r = float(np.interp(z, way[:, 2], way[:, 0])) + 0.035
        spots += [(ring(r, i / 40 * TAU, z), v(math.cos(i / 40 * TAU), math.sin(i / 40 * TAU), 0.4)) for i in range(40)]
    # Straps down the plates, staggered from course to course like bricks
    for k, (lo, hi, off) in enumerate(((1.76, 2.31, 0.0), (2.42, 2.86, 0.5))):
        for i in range(8):
            a = (i + off) / 8 * TAU + 0.2
            z = np.linspace(lo, hi, 7)
            r = np.interp(z, way[:, 2], way[:, 0]) + 0.012
            f.ribbon("hide", [ring(q, a, h) for q, h in zip(r, z)], 0.13, 0.04, side=(-math.sin(a), math.cos(a), 0))
            spots += [(ring(q + 0.03, a, h), v(math.cos(a), math.sin(a), 0.2)) for q, h in zip(r[1:-1:2], z[1:-1:2])]
    for q, n in spots:
        f.rivets("hide", [q], 0.034, n)


def engine(f, p, s):
    """What stands on the boiler: the cylinder with its gland, the slide bars and the bearings of the beam. `s` is the slope of the beam."""
    with f.frame(move(CYLINDER, 0, 0)):
        f.lathe("mahogany", [(0.5, 2.6), (0.5, 3.24)], 32)
        for i in range(16):
            a = i / 16 * TAU
            f.block("lath", (0.012, 0.03, 0.6), (math.cos(a) * 0.503, math.sin(a) * 0.503, 2.93))
        f.lathe("brass", [(0.5, 3.02), (0.53, 3.03), (0.53, 3.1), (0.5, 3.11)], 32)
        f.lathe("hide", [(0.4, 3.22), (0.6, 3.22), (0.6, 3.34), (0.3, 3.36), (0.05, 3.36)], 32)
        nuts(f, "steel", 0.5, 3.34, 10, 0.045)
        f.lathe("brass", [(0.24, 3.35), (0.24, 3.4), (0.15, 3.42), (0.15, 3.56), (0.22, 3.57), (0.22, 3.62), (0.08, 3.62)], 24)
        for y in (-1, 1):
            f.rod("steel", (0, y * 0.33, 3.3), (0, y * 0.33, 4.36), 0.035, segs=10)
        # The beam pulls the links, the links the crosshead, the crosshead the piston rod
        a = math.radians(s)
        top = v(TRUNNION[0] + HIND * math.cos(a) - CYLINDER, 0, TRUNNION[2] - HIND * math.sin(a))
        low = v(0, 0, top[2] - math.sqrt(LINK**2 - min(abs(top[0]), LINK * 0.95) ** 2))
        for y in (-1, 1):
            turned(f, "steel", top + v(0, y * 0.17, 0), low + v(0, y * 0.17, 0), [(0.06, 0), (0.04, 0.15), (0.05, 0.5), (0.04, 0.85), (0.06, 1)], 12)
        f.rod("brass", low + v(0, -0.4, 0), low + v(0, 0.4, 0), 0.075, segs=16)
        f.block("brass", (0.2, 0.2, 0.2), low, 0.04)
        f.rod("steel", v(0, 0, min(3.4, low[2] - 0.1)), low, 0.065, segs=14)
    for y in (-0.42, 0.42):
        for x in (-0.55, 0.55):
            f.beam("hide2", (TRUNNION[0] + x, y, 2.86), (TRUNNION[0] + x * 0.14, y, 4.0), 0.13, 0.17, up=(1, 0, 0), bevel=0.03)
        f.beam("hide2", (TRUNNION[0] - 0.4, y, 3.36), (TRUNNION[0] + 0.4, y, 3.36), 0.09, 0.1, bevel=0.02)
        f.block("brass", (0.42, 0.2, 0.16), (TRUNNION[0], y, 4.02), 0.03)
        with f.frame(move(TRUNNION[0], y, TRUNNION[2] - 0.02), UPRIGHT):
            f.lathe("brass", [(0.05, -0.1), (0.19, -0.1), (0.21, -0.07), (0.21, 0.07), (0.19, 0.1), (0.05, 0.1)], 24)


def rocker(f):
    """The beam, a casting with a rib around it and one along its middle."""
    n = 24
    x = np.linspace(-FORE, HIND, n)
    d = 0.13 + 0.2 * (1 - np.where(x < 0, x / FORE, x / HIND) ** 2)
    with f.frame(UPRIGHT):
        f.plate("web", [*zip(x, -d), *zip(x[::-1], d[::-1])], 0.13)
        for i in (-1, 1):
            f.ribbon("hide", np.column_stack([x, d * i, x * 0]), 0.3, 0.06, side=(0, 0, 1))
        f.ribbon("hide", np.column_stack([x[1:-1], x[1:-1] * 0, x[1:-1] * 0]), 0.26, 0.05, side=(0, 0, 1))
        for q, r in ((0.0, 0.24), (-WRIST, 0.15), (HIND, 0.15), (-0.66, 0.1), (0.58, 0.1)):
            with f.frame(move(q, 0, 0)):
                f.lathe("brass", [(0.03, -0.2), (r, -0.2), (r, 0.2), (r * 0.6, 0.21), (0.03, 0.21)], 24)
        f.rod("steel", (0, 0, -0.56), (0, 0, 0.56), 0.09, segs=16)
        f.rod("steel", (HIND, 0, -0.24), (HIND, 0, 0.24), 0.07, segs=14)
        # The cross-tail reaches over the ears
        f.rod("steel", (-WRIST, 0, -1.94), (-WRIST, 0, 1.94), 0.07, segs=16)
        for s in (-1, 1):
            f.rod("brass", (-WRIST, 0, s * 1.66), (-WRIST, 0, s * 1.88), 0.12, segs=18)


def ear(f, deg, s):
    """A flywheel with bent spokes, its crank on the outer side. `s` is 1 for the near one."""
    with f.frame(move(0, 0, s * OUT)), f.spinning("z", deg):
        r, w = EAR, 0.13
        f.lathe("rim", [(r - 0.15, -w), (r, -w), (r, w), (r - 0.15, w), (r - 0.15, -w)], 64)
        f.lathe("steel", [(r - 0.01, -w * 0.62), (r + 0.025, -w * 0.62), (r + 0.025, w * 0.62), (r - 0.01, w * 0.62)], 64)
        for i in range(8):
            with f.frame(turn("z", i * 45 + 22.5)):
                u = np.linspace(0, 1, 9)
                m = np.column_stack([0.14 + (r - 0.27) * u, 0.13 * np.sin(u * math.pi), u * 0])
                h = 0.075 - 0.028 * np.sin(u * math.pi)
                f.plate("ear", [*zip(m[:, 0], m[:, 1] - h), *zip(m[::-1, 0], m[::-1, 1] + h[::-1])], 0.12)
        f.lathe("ear", [(0.05, -0.17), (0.2, -0.17), (0.22, -0.1), (0.22, 0.1), (0.2, 0.17), (0.05, 0.17)], 26)
        # The crank with its counterweight
        z = s * 0.2
        t = np.linspace(0.5, 1.5, 15) * math.pi
        f.plate("steel", [(CRANK + 0.1 * math.cos(q), 0.1 * math.sin(q)) for q in np.linspace(-0.5, 0.5, 9) * math.pi]
                + [(0.0, 0.14)] + [(0.34 * math.cos(q) * 0.9 - 0.02, 0.34 * math.sin(q)) for q in t] + [(0.0, -0.14)], 0.09, z)
        f.rod("steel", (CRANK, 0, z - s * 0.02), (CRANK, 0, s * 0.42), 0.06, segs=14)


def pitman(f, top, low):
    """A connecting rod with its strapped ends."""
    turned(f, "steel", top, low, [(0.055, 0), (0.05, 0.12), (0.085, 0.5), (0.05, 0.86), (0.055, 1)], 16)
    d = unit(low - top)
    for q, k in ((top, 1), (low, -1)):
        with f.frame(aim(q + d * k * 0.02, d, up=(0, 1, 0))):
            f.block("brass", (0.15, 0.24, 0.27), bevel=0.04)


def eye(f, p, s, lid):
    """An enamelled ball behind heavy lids that slope down to the outside."""
    r = 0.27
    with f.frame(aim((-0.5, s * 0.4, 0.17), (-0.78, s * 0.62, 0.02))):
        f.lathe("hide2", [(0.325, -0.2), (0.325, -0.04), (0.25, 0.02), (0.1, -0.02)], 26)
        f.ball("white", (0, 0, 0), r, 26)
        side, up = p["gaze"]
        with f.frame(turn("x", s * 16 - side * 40), turn("y", -up * 40)):
            f.ball("iris", (0, 0, r * 0.8), (0.155, 0.155, 0.062), 20)
            f.ball("pupil", (0, 0, r * 0.83), (0.1, 0.1, 0.062), 16)
            f.ball("white", (0.05, 0.04, r * 1.0), (0.032, 0.032, 0.014), 10)
        dome = [(math.cos(t), math.sin(t)) for t in np.linspace(0, math.pi / 2, 9)]
        # The upper lid turns about a line from corner to corner. Spinning, or it would come out of the head as dark as it was in there
        q = r * 1.13
        with f.frame(turn("z", s * 24), turn("x", -90)), f.spinning("z", 45 - 115 * lid):
            f.lathe("lid", [(q * max(math.cos(t), 0.03), q * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 17)], 20, arc=(-90, 90),
                    crease=170)
            f.tube("pupil", [(0, -q * math.cos(t), q * math.sin(t)) for t in np.linspace(-1.35, 1.35, 15)], [0.008, 0.024, 0.026, 0.024, 0.008], 8)
        with f.frame(turn("z", s * 10), turn("y", -90 + -38), scale(r * 1.1)):
            f.lathe("hide", [(0.9, 0), *dome[:-1], (0.05, 1)], 28)
    # The brow goes up in the middle, and there is a fold under the eye
    f.tube("hide", curve([(-0.46, s * 0.12, 0.78), (-0.6, s * 0.3, 0.63), (-0.52, s * 0.62, 0.42), (-0.22, s * 0.7, 0.14)], 16),
           [0.04, 0.08, 0.075, 0.03], 12)


def head(f, p, tusks=None):
    """Two domes, two cheeks, and a gland between the eyes that the trunk hangs from."""
    f.ball("hide", (0, 0, 0), (0.6, 0.56, 0.62), 36)
    for s in (-1, 1):
        f.ball("hide", (-0.06, s * 0.23, 0.46), (0.42, 0.33, 0.36), 28)
        f.ball("hide", (-0.1, s * 0.3, -0.34), (0.38, 0.28, 0.36), 24)
    f.tube("hide", curve([(-0.2, 0, 0.42), (-0.42, 0, 0.06), (-0.58, 0, -0.36)], 12), [0.32, 0.25, 0.27, 0.34], 30)
    # A strap over the crown, riveted
    way = [(-0.08 + 0.46 * math.sin(a), 0, 0.38 + 0.42 * math.cos(a)) for a in np.linspace(-1.5, 1.3, 12)]
    f.ribbon("hide2", way, 0.17, 0.05)
    for a in np.linspace(-1.35, 0.9, 7):
        for y in (-0.05, 0.05):
            f.rivets("brass", [(-0.08 + 0.485 * math.sin(a), y, 0.38 + 0.445 * math.cos(a))], 0.026, (math.sin(a), 0, math.cos(a)))
    for s, lid in zip((-1, 1), p["lids"]):
        eye(f, p, s, lid)
    # Tusks, sawn off and capped, as they do it to those that work
    if tusks:
        tusks(f, p)
    for s in () if tusks else (-1, 1):
        way = curve([(-0.34, s * 0.32, -0.44), (-0.66, s * 0.42, -0.72), (-1.0, s * 0.47, -0.76), (-1.24, s * 0.45, -0.6)], 18)
        f.tube("ivory", way, [0.13, 0.125, 0.1, 0.085], 18)
        d = unit(way[-1] - way[-3])
        turned(f, "brass", way[-2] - d * 0.1, way[-1] + d * 0.05, [(0.09, 0), (0.115, 0.1), (0.115, 0.85), (0.08, 1), (0.02, 1)], 18)
        turned(f, "brass", way[3], way[5], [(0.13, 0), (0.16, 0.2), (0.16, 0.8), (0.13, 1)], 20)
    with f.frame(move(-0.12, 0, -0.62), turn("y", -p["lip"])):
        f.tube("hide", curve([(0.1, 0, 0.04), (-0.2, 0, -0.14), (-0.46, 0, -0.16)], 10), [0.22, 0.19, 0.06], 18)


ROOT, OUTWARD = v(-0.56, 0, -0.34), unit(v(-0.66, 0, -0.75))
RINGS = 17


def thick(u):
    return (0.33 - 0.2 * u**0.8) * FAT


def gulped(p, u):
    return 1 + p["gulp"][1] * math.exp(-(((u - p["gulp"][0]) / 0.13) ** 2))


def trunk_way(p, root, n=68):
    """Where the trunk goes from `root` on: by the angles of the pose, but not through the floor."""
    way, step = [np.array(root)], p["long"] * TRUNK / n
    a = np.interp(np.linspace(0, 1, 7 * 12), np.linspace(0, 1, 7), p["trunk"])
    a = np.radians(np.convolve(np.pad(a, 8, mode="edge"), np.ones(17) / 17, "valid"))  # no corners
    for i in range(n):
        u = (i + 0.5) / n
        q = np.interp(u, np.linspace(0, 1, len(a)), a)
        side, down = -math.sin(q), -math.cos(q)
        low = thick(u) * 0.98 + 0.01
        here = way[-1]
        if here[2] + down * step < low:
            down = min(max((low - here[2]) / step, -1), 1)
            side = math.copysign(math.sqrt(1 - down * down), side)
        b = math.radians(p["twist"] - p["aside"] - p["bend"] * u * u)
        way.append(here + v(side * math.cos(b), side * math.sin(b), down) * step)
    return np.array(way)


def rings(f, p, root):
    """The trunk: rings of sheet iron, each pushed into the one before, on a hose."""
    way = trunk_way(p, root)
    n = len(way) - 1
    f.tube("hole", way[::2], [thick(u) * 0.8 for u in np.linspace(0, 1, 18)], 16)
    m = frames(way)
    for i in range(RINGS):
        a, b = i / RINGS, (i + 1.28) / RINGS
        k = min(int((a + b) / 2 * n), n)
        h, r, r1 = (b - a) * REST["long"] * TRUNK, thick(a), thick(min(b, 1))
        g = gulped(p, a)
        with f.frame(m[k], scale(g, g, p["long"] / REST["long"]), move(0, 0, -h / 2)):
            f.lathe("hide", [(r * 0.8, 0), (r * 1.0, 0.03), (r * 1.04, h * 0.3), (r1 * 1.0, h * 0.86), (r1 * 0.8, h * 0.92)], 26, crease=50)
    with f.frame(m[-1], move(0, 0, -0.05)):
        r = thick(1.0)
        f.lathe("brass", [(r * 0.9, 0), (r * 1.3, 0.02), (r * 1.3, 0.1), (r * 1.05, 0.13), (r * 1.05, 0.2), (r * 1.35, 0.3), (r * 0.95, 0.3),
                          (r * 0.8, 0.22)], 24)
        f.lathe("hole", [(r * 0.85, 0.24), (0.03, 0.24)], 20)
    return way


def tail(f, p, root, heading):
    """The chain of the whistle."""
    a, b = p["tail"]
    q = np.array(root)
    for i in range(7):
        t = math.radians(a + b * i / 6)
        d = heading @ v(math.sin(t), 0, -math.cos(t))
        with f.frame(aim(q, d, up=heading @ v(0, 1, 0)), turn("z", 90 * (i % 2)), turn("x", 90), scale(0.7, 1, 1)):
            f.ring("brass", 0.078, 0.026, segs=16, thin=8)
        q = q + d * 0.115
    turned(f, "lake", q, q + d * 0.36, [(0.03, 0), (0.05, 0.1), (0.1, 0.5), (0.1, 0.8), (0.03, 1)], 16)


def tear(f, p, there):
    """Oil. It gathers on the lower lid, runs down the cheek and drops."""
    t = p["tear"]
    way = [at(there, -0.66, -0.5, 0.02), at(there, -0.6, -0.56, -0.12), at(there, -0.5, -0.6, -0.34)]
    if t < 0.62:
        k = t / 0.62 * 2
        i = min(int(k), 1)
        q = way[i] + (way[i + 1] - way[i]) * (k - i)
    else:
        q = way[2] - v(0, 0, (way[2][2] - 0.06) * min((t - 0.62) / 0.34, 1.0) ** 2)
    size = min(t / 0.12, 1.0, max((1.0 - t) / 0.04, 0.0)) * 0.075
    with f.passing(move(*q), scale(max(size, NONE))):
        f.lathe("oil", [(0.05, -1.0), (0.6, -0.8), (0.95, -0.3), (0.95, 0.1), (0.6, 0.7), (0.25, 1.3), (0.02, 1.9)], 16, crease=80)


def flywheels(f, p, deg):
    """The ears, in the frame of their shaft."""
    for k in (1, -1):
        ear(f, deg, k)


def elephant(tusks=None, coat=None, cuff=None, nose=rings, ears=flywheels, rods=(-1, 1), **change):
    """`tusks` are other ones, in the frame of the head, `nose` builds the trunk, `cuff` goes around every foot, and `coat` is what hangs on
    the body, the beam and the head. `ears` builds the flywheels, and `rods` are the sides that have a connecting rod."""
    p = {**REST, **change}
    f = Foe()
    body, beam, skull = bones(p)
    heading = turn("z", p["twist"])[:3, :3]
    s = slope(p)
    for (x, y), (fx, fy, fz, tip) in zip(HIPS, p["feet"]):
        column(f, at(body, x, y, HIP), v(x + fx, y + fy, fz), tip, body, heading, cuff)
    with f.frame(body):
        boiler(f)
        engine(f, p, s)
        f.rod("steel", SHAFT + v(0, -OUT, 0), SHAFT + v(0, OUT, 0), 0.08, segs=16)
        for y in (-0.94, 0.94):
            f.rod("brass", SHAFT + v(0, y - 0.12, 0), SHAFT + v(0, y + 0.12, 0), 0.2, segs=22)
        deg = p["crank"] if p["spin"] is None else p["spin"]
        with f.frame(move(*SHAFT), UPRIGHT):
            ears(f, p, deg)
    with f.frame(beam):
        rocker(f)
    a = math.radians(p["crank"])
    for k, sway in zip(rods, p["sway"]):
        top = at(beam, -WRIST, k * (OUT + 0.26), 0)
        low = at(body, *(SHAFT + v(math.cos(a) * CRANK, k * (OUT + 0.26), math.sin(a) * CRANK)))
        if p["broken"] > 0:
            low = top + turn("y", sway)[:3, :3] @ v(0, 0, -ROD)
        pitman(f, top, low)
    with f.frame(skull):
        head(f, p, tusks)
        with f.frame(aim(ROOT - OUTWARD * 0.02, OUTWARD, up=(0, 1, 0))):
            f.lathe("brass", [(0.28, -0.05), (0.385, -0.04), (0.385, 0.04), (0.34, 0.07), (0.28, 0.07)], 30)
            nuts(f, "steel", 0.345, 0.045, 10, 0.034)
    way = nose(f, p, at(skull, *ROOT))
    tail(f, p, at(body, MID + LONG * 0.99, -0.42, 2.5), heading)
    tear(f, p, skull)
    # Steam comes from the gland of the piston, from the trunk, or from where the trunk lands
    places = {"gland": at(body, CYLINDER, -0.1, 3.7), "trunk": way[-1] + unit(way[-1] - way[-4]) * 0.2}
    now = [(places.get(w, w), *rest) for w, *rest in p["puffs"]]
    for i in range(PUFFS):
        q, age, size, right, up, lean = now[i] if i < len(now) and now[i][2] > 0 else (places["gland"], 0.0, 0.0, 0, 0, 0)
        far = 1 - (1 - age) ** 1.7
        wisp(f, SHEET, drift(SHEET, q, right * far, up * far) + SHEET[:3, 2] * 0.3, size, age, seed=i, lean=lean)
    if coat:
        coat(f, p, body, beam, skull)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def tip(p):
    """Where the trunk ends."""
    return trunk_way(p, at(bones(p)[2], *ROOT))[-1]


def limp(p, x):
    """The trunk lies on the floor by its end: it bends so that the end stays at `x`, whatever the head does."""
    lo, hi = -40.0, 40.0
    for _ in range(26):
        d = (lo + hi) / 2
        t = tuple(a + d * w for a, w in zip(p["trunk"], (0.4, 1.0, 0.6, -0.2, 0.0, 0.0, 0.0)))
        if tip({**p, "trunk": t})[0] > x:
            lo = d
        else:
            hi = d
    return t


LIES = tip(REST)[0]


def idle(i):
    """One stroke: the head goes down and up, and the ears turn once with it. It weeps a drop of oil, and the gland lets out a breath."""
    w = i / 24 * TAU
    p = dict(crank=REST["crank"] + i * 15, nod=REST["nod"] + 1.6 * math.sin(w - 0.5), tear=(REST["tear"] + i / 24) % 1.0,
             tail=(-3 + 3 * math.sin(w - 1), 5 * math.sin(w - 1.8)), lip=2 * math.sin(w - 0.6))
    # The lids are heaviest when the head is low, and one blink takes three frames
    shut = 0.06 * math.sin(w) + (0.52 if i == 16 else 0.3 if i in (15, 17) else 0.0)
    p["lids"] = tuple(q + shut for q in REST["lids"])
    p["puffs"] = (("gland", i / 24, 0.24 if i else 0.0, 0.25, 0.75, 30),)
    return {**p, "trunk": limp({**REST, **p}, LIES)}


START = {**REST, **idle(0)}


def puff(i, first, last, *rest):
    """A cloud that lives from frame `first` to frame `last`."""
    where, size, right, up, lean = rest
    age = (i - first) / (last - first)
    return (where, min(max(age, 0.0), 1.0), size if 0 < age < 1 else 0.0, right, up, lean)


def hit(i):
    """The engine loses a beat: the head is thrown up, the cranks kick back, and steam goes off at the gland."""
    c = START["crank"]
    up = dict(body=(0.07, 0.0, -0.03), pitch=5.0, twist=5.0, crank=c - 62, nod=24.0, look=20.0, lids=(-0.1, -0.1), gaze=(0.3, 0.5), lip=24.0,
              aside=24.0,
              trunk=(70.0, 60.0, 30.0, 0.0, 10.0, 60.0, 120.0), tail=(-6.0, -14.0))
    back = dict(body=(0.08, 0.0, -0.05), pitch=2.0, twist=3.0, crank=c - 50, nod=12.0, look=15.0, lids=(0.84, 0.8), gaze=(0.0, 0.2), lip=10.0,
                aside=18.0,
                trunk=(48.0, 38.0, 20.0, 0.0, 20.0, 90.0, 150.0), tail=(-2.0, 4.0))
    over = dict(body=(-0.03, 0.0, -0.02), pitch=-1.5, twist=-1.0, crank=c + 16, nod=0.0, look=8.0, lids=(0.5, 0.45), gaze=(0.0, -0.4), lip=-2.0,
                aside=11.0,
                trunk=(26.0, 4.0, -8.0, -4.0, 16.0, 88.0, 120.0), tail=(-2.0, 0.0))
    return play(i, START, [(0, {}), (1, up), (3, back), (5, over), (7, {})],
                puffs=(START["puffs"][0], puff(i, 0, 7, "gland", 0.6, 0.0, 0.5, 60), puff(i, 1, 7, "gland", 0.4, -0.9, 0.4, 150)))


def strike(i):
    """It rears and the trunk goes up over its head; then the beam makes its full stroke and all of it comes down."""
    c = START["crank"]
    low = dict(body=(0.12, 0.0, -0.08), pitch=-2.0, crank=c + 45, nod=-4.0, lids=(0.4, 0.34), gaze=(0.3, 0.0), aside=20.0, tail=(-8.0, -8.0),
               trunk=(10.0, -14.0, -24.0, 0.0, 70.0, 140.0, 190.0), long=2.3)
    rear = dict(body=(-0.1, 0.0, -0.04), pitch=13.0, twist=-2.0, crank=c - 95, nod=14.0, lids=(0.0, 0.0), gaze=(0.4, 0.2), lip=26.0, aside=28.0,
                tail=(-10.0, -14.0),
                trunk=(92.0, 128.0, 165.0, 176.0, 150.0, 104.0, 70.0), long=2.2,
                feet=((-0.22, 0.0, 0.62, 26.0), (-0.1, 0.06, 0.42, 20.0), (0.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 0.0)))
    top = {**rear, "pitch": 14.5, "crank": c - 112, "trunk": (92.0, 134.0, 182.0, 206.0, 180.0, 120.0, 70.0), "nod": 14.0, "long": 2.12}
    whip = dict(body=(-0.3, 0.06, -0.06), pitch=5.0, twist=-6.0, crank=c - 30, nod=8.0, lids=(0.1, 0.1), gaze=(0.4, 0.0), lip=26.0, aside=30.0,
                tail=(-4.0, 4.0),
                trunk=(100.0, 138.0, 164.0, 162.0, 130.0, 80.0, 40.0), long=2.04,
                feet=((-0.62, 0.16, 0.4, 14.0), (-0.5, 0.2, 0.3, 10.0), (0.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 0.0)))
    land = dict(body=(-0.45, 0.1, -0.12), pitch=-5.0, twist=-8.0, crank=c + 60, nod=2.0, lids=(0.16, 0.14), gaze=(0.4, -0.1), lip=20.0, aside=32.0,
                tail=(-20.0, -16.0),
                trunk=(98.0, 100.0, 82.0, 46.0, 18.0, 2.0, -6.0), long=2.4,
                feet=((-0.66, 0.2, 0.0, 0.0), (-0.6, 0.24, 0.0, 0.0), (0.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 0.0)))
    press_on = {**land, "body": (-0.48, 0.1, -0.18), "pitch": -6.5, "crank": c + 72, "nod": -3.0, "lids": (0.6, 0.5),
                "trunk": (58.0, 42.0, 16.0, 2.0, 12.0, 60.0, 100.0),
                "tail": (10.0, 12.0), "long": 2.26}
    back = dict(body=(-0.24, 0.05, -0.08), pitch=-2.0, twist=-3.0, crank=c + 34, nod=2.0, lids=(0.4, 0.34), aside=18.0, long=2.85, tail=(8.0, 6.0),
                trunk=(38.0, 14.0, -4.0, -6.0, 16.0, 84.0, 122.0),
                feet=((-0.3, 0.1, 0.1, 6.0), (-0.3, 0.12, 0.0, 0.0), (0.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 0.0)))
    return play(i, START, [(0, {}), (2, low), (4, rear), (5, top), (6, whip), (7, land), (9, press_on), (11, back), (13, {})],
                puffs=(START["puffs"][0], puff(i, 3, 9, "gland", 0.4, 0.0, 0.5, 60), puff(i, 6.6, 11, "trunk", 0.4, 0.7, 0.5, 30),
                       puff(i, 7, 12, "trunk", 0.3, 1.1, 0.1, 15)))


def fall(i):
    """The engine runs down. The rods come off the cranks and the beam drops the head; it kneels, front legs first, and the ears turn on awhile."""
    c = START["crank"]
    fold = (0.0, 0.0, 0.33, -84.0)
    stand, down, low = (0.0, 0.0, 0.0, 0.0), (0.0, -0.31, 0.33, -84.0), (0.0, -0.5, 0.33, -84.0)
    jolt = dict(body=(0.06, 0.0, -0.03), pitch=3.0, nod=14.0, crank=c + 30, lids=(-0.05, -0.05), gaze=(0.0, 0.3), lip=16.0,
                trunk=(60.0, 40.0, 10.0, -6.0, 14.0, 80.0, 120.0))
    slack = dict(body=(-0.05, 0.0, -0.1), pitch=-3.0, nod=-10.0, crank=c + 60, broken=1.0, beam=-24.0, sway=(12.0, 12.0), lids=(0.4, 0.36), lip=0.0,
                 look=10.0,
                 trunk=(20.0, 0.0, -10.0, 0.0, 40.0, 90.0, 110.0), feet=((0.06, 0.0, 0.05, -20.0), (0.04, 0.0, 0.05, -16.0), stand, stand))
    kneel = dict(body=(-0.12, 0.0, -0.36), pitch=-13.0, twist=8.0, nod=38.0, crank=c + 60, broken=1.0, beam=-34.0, sway=(-16.0, -14.0),
                 lids=(0.05, 0.05), lip=22.0, look=12.0,
                 aside=36.0, bend=30.0, long=2.44, trunk=(30.0, 24.0, 44.0, 78.0, 90.0, 96.0, 108.0), feet=(down, down, stand, stand),
                 tail=(14.0, 16.0))
    bounce = {**kneel, "body": (-0.12, 0.0, -0.31), "pitch": -11.0, "beam": -27.0, "sway": (10.0, 8.0), "lids": (0.5, 0.45), "nod": 42.0}
    sunk = dict(body=(-0.12, 0.0, -0.7), pitch=-7.0, twist=13.0, nod=56.0, crank=c + 60, broken=1.0, beam=-43.5, sway=(-6.0, -6.0), lids=(0.5, 0.44),
                lip=14.0, look=12.0,
                aside=44.0, bend=50.0, long=2.7, trunk=(60.0, 70.0, 86.0, 90.0, 90.0, 94.0, 104.0), feet=(low, low, fold, fold), tail=(-8.0, -8.0),
                gaze=(0.0, -0.6))
    rest = {**sunk, "body": (-0.12, 0.0, -0.7), "beam": -43.5, "nod": 56.0, "sway": (0.0, 0.0), "lids": (0.84, 0.84), "lip": 6.0,
            "trunk": (58.0, 72.0, 90.0, 90.0, 90.0, 91.0, 94.0),
            "tail": (0.0, 0.0)}
    # Free of the rods the flywheels run on by their own weight
    on = c + 15 * min(i, 3) + (0 if i < 3 else 15 * 12 * (1 - (1 - min((i - 3) / 12, 1)) ** 2) / 2 * 1.6)
    return play(i, START, [(0, {}), (1, jolt), (3, slack), (6, kneel), (7, bounce), (10, sunk), (12, rest), (15, rest)], spin=on,
                tear=START["tear"] if i < 1 else 0.999,
                puffs=(START["puffs"][0], puff(i, 0.5, 8, "gland", 0.56, 0.0, 0.6, 60), puff(i, 2, 9, "gland", 0.4, -0.8, 0.5, 140),
                       puff(i, 9, 15, "trunk", 0.4, 0.5, 0.7, 45)))


# ---------------------------------------------------------------------------------------------------------------------
# The ice machine: a mammoth
# ---------------------------------------------------------------------------------------------------------------------
def lock(f, mat, a, b, r, out=(0, 0, 0), segs=8):
    """A lock of fur that is stiff with frost, or an icicle, from `a` to its point `b`, bowed `out` on the way."""
    a, b = v(*a), v(*b)
    way = curve([a, a + (b - a) * 0.45 + v(*out), b], 9)
    f.tube(mat, way, [r * 0.7, r, r * 0.86, r * 0.5, 0.012], segs)


def ice_tusks(f, p):
    """Two great icicles that curl. When it falls they melt: `whole` is what is left of them."""
    n = 26
    for s in (-1, 1):
        way = curve([(-0.32, s * 0.32, -0.42), (-0.62, s * 0.5, -0.86), (-1.12, s * 0.7, -1.02), (-1.62, s * 0.72, -0.78), (-1.86, s * 0.56, -0.3), (-1.8, s * 0.36, 0.08)], 60)
        u = np.linspace(0, p["whole"], n)
        way = np.stack([np.interp(u, np.linspace(0, 1, 60), way[:, k]) for k in range(3)], 1)
        r = 0.17 * (1 - u) ** 0.55 * (1 + 0.09 * np.sin(u * 42)) + 0.012
        # They lie on the floor when the head sinks, instead of going through it
        on = apply(f.at, way)
        on[:, 2] = np.maximum(on[:, 2], r + 0.08)
        way = apply(np.linalg.inv(f.at), on)
        f.tube("ice", way, list(r), 16)
        turned(f, "brass", way[1], way[1] + unit(way[2] - way[0]) * 0.2, [(0.15, 0), (0.2, 0.2), (0.2, 0.8), (0.15, 1)], 20)


def coil(f, p, root):
    """The trunk: the standing coil of the machine, copper pipe that is thick and white with frost wherever it faces the air."""
    way = trunk_way(p, root)
    n, turns = len(way) - 1, 15
    m = frames(way)
    f.tube("hide2", way[::2], [thick(u) * 0.62 for u in np.linspace(0, 1, 18)], 16)
    for i in range(turns):
        u = (i + 0.5) / turns
        k = min(int(u * n), n)
        r = thick(u) * 1.02
        fat = min(p["long"] / turns * 0.6, r * 0.5)
        a = np.linspace(0, TAU, 25)
        lump = fat * (1 + 0.16 * np.sin(a * 3 + i * 2.1))
        with f.frame(m[k], turn("z", 137 * i), turn("y", 7)):
            f.tube("frost", np.column_stack([np.cos(a) * (r - fat * 0.7), np.sin(a) * (r - fat * 0.7), a * 0]), list(lump), 10, up=(0, 0, 1), caps=False)
    with f.frame(m[-1], move(0, 0, -0.05)):
        r = thick(1.0)
        f.lathe("brass", [(r * 0.9, 0), (r * 1.3, 0.02), (r * 1.3, 0.1), (r * 1.05, 0.13), (r * 1.05, 0.2), (r * 1.35, 0.3), (r * 0.95, 0.3),
                          (r * 0.8, 0.22)], 24)
        f.lathe("hole", [(r * 0.85, 0.24), (0.03, 0.24)], 20)
    return way


def snow_cuff(f):
    """Fur around a foot, in the frame of its sole."""
    for i in range(13):
        a = i / 13 * TAU + 0.1
        c, d = math.cos(a), math.sin(a)
        lock(f, ("fur", "frost")[i % 2], (0.33 * c, 0.33 * d, 0.5), (0.53 * c, 0.53 * d, 0.1 + 0.05 * (i % 3)), 0.11, (0.07 * c, 0.07 * d, 0.03))


def belly_at(z):
    """How far out the boiler is at a height."""
    return float(np.interp(z, (1.36, 1.66, 2.0, 2.36, 2.72, 2.98, 3.14), (0.95, 1.2, 1.17, 1.14, 1.02, 0.78, 0.44)))


def on_boiler(a, z, out=0.0):
    r = belly_at(z) + out
    a = math.radians(a)
    return v(MID + math.cos(a) * r * LONG / WIDE, math.sin(a) * r, z)


def coils(f):
    """The pipe the cold runs through, to and fro over the flank, white with frost but for its bends."""
    runs, way = (2.6, 2.34, 2.08, 1.82), []
    for k, z in enumerate(runs):
        a = np.linspace(-104, -30, 10)[::1 if k % 2 else -1]
        way += [on_boiler(q, z, 0.13) for q in a]
        if k < 3:
            way.append(on_boiler(a[-1] + (5 if k % 2 == 0 else -5) * (-1 if k % 2 == 0 else -1), z - 0.13, 0.13))
    f.tube("copper", curve(way, 170), 0.066, 12)
    for k, z in enumerate(runs):
        a = np.linspace(-97, -37, 15)
        u = np.arange(15)
        r = 0.105 + 0.022 * np.sin(u * 2.3 + k * 1.7)
        r[0] = r[-1] = 0.07
        f.tube("frost", [on_boiler(q, z, 0.13) for q in a], list(r), 12)
    for i, q in enumerate(np.linspace(-94, -40, 8)):
        top = on_boiler(q, 1.78, 0.14)
        lock(f, "ice", top, top - v(0, 0, (0.3, 0.2, 0.36, 0.24)[i % 4]), 0.05)
    f.tube("copper", curve([on_boiler(-30, 2.6, 0.13), (1.86, -0.62, 2.86), (1.62, -0.52, 3.1), (1.5, -0.46, 3.3)], 20), 0.066, 12)


def hangs(m, top, low, floor=0.05):
    """Where a lock ends that hangs from `top` in the frame `m`: on the floor it is pushed up and out."""
    z0, z1 = (m @ v(*top, 1))[2], (m @ v(*low, 1))[2]
    if z1 >= floor:
        return low
    k = max(z0 - floor, 0.03) / max(z0 - z1, 1e-6)
    out = unit(v(top[0] - MID, top[1], 0)) * (1 - k) * 0.4
    return top + (low - top) * k + out


def rime(f, p, body, beam, skull):
    """Snow on its back, frosted coils on its flank, long fur under the belly, a mop on its head and icicles along the beam."""
    with f.frame(body):
        # Snow lies on the shoulders and comes down in points
        way = curve([(belly_at(z) + 0.07, 0, z) for z in (2.72, 2.86, 2.98, 3.08, 3.16)] + [(0.2, 0, 3.26)], 14)
        with f.frame(move(MID, 0, 0), scale(LONG / WIDE, 1, 1)):
            f.lathe("frost", [(r, z) for r, _, z in way], 48, crease=170)
        for i in range(34):
            a = i / 34 * 360
            top = on_boiler(a, 2.8, 0.03)
            low = on_boiler(a, 2.8 - (0.3, 0.52, 0.36, 0.62, 0.42)[i % 5] * 0.9, 0.09)
            lock(f, "frost", top, low, 0.13, (0.05 * math.cos(math.radians(a)), 0.05 * math.sin(math.radians(a)), 0))
        coils(f)
        # The skirt of fur
        for row, (n, z, long, out) in enumerate(((34, 1.56, 0.74, 0.02), (30, 1.62, 0.5, 0.09))):
            for i in range(n):
                a = (i + 0.5 * row) / n * 360
                c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
                top = on_boiler(a, z, out)
                low = top + v(0.05 * c + 0.06, 0.05 * d, -long * (1.0, 0.8, 1.1, 0.88)[(i * 3 + row) % 4])
                lock(f, ("fur2", "fur", "frost")[(i + row) % 3 if row else (i % 2)], top, hangs(body, top, low), 0.13, (0.06 * c, 0.06 * d, 0))
    with f.frame(beam):
        for i, x in enumerate((-1.62, -1.08, -0.9, -0.42, -0.2, 0.3, 0.8, 0.96)):
            d = 0.13 + 0.2 * (1 - (x / (FORE if x < 0 else HIND)) ** 2)
            lock(f, "ice", (x, -0.12, -d), (x, -0.12, -d - (0.3, 0.2, 0.34, 0.24)[i % 4]), 0.05)
        # Snow on the beam
        x = np.linspace(-1.7, 0.95, 16)
        q = np.where(x < 0, x / FORE, x / HIND)
        f.ribbon("frost", np.column_stack([x, x * 0, 0.13 + 0.2 * (1 - q**2) + 0.07]), 0.3 + 0.07 * np.sin(np.arange(16) * 2.2), 0.09)
    with f.frame(skull):
        # The mop: locks from the crown over the brow and down the sides
        for i, (a, long, high) in enumerate(((180, 0.5, 0.3), (150, 0.56, 0.26), (210, 0.56, 0.26), (120, 0.62, 0.16), (240, 0.62, 0.16), (90, 0.6, 0.1), (270, 0.6, 0.1),
                                             (165, 0.34, 0.42), (195, 0.34, 0.42), (60, 0.5, 0.12), (300, 0.5, 0.12), (20, 0.5, 0.2), (-20, 0.5, 0.2), (135, 0.4, 0.4), (225, 0.4, 0.4))):
            c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
            root = v(-0.08 + 0.1 * c, 0.12 * d, 0.84)
            lock(f, ("frost", "fur", "frost", "fur2")[i % 4], root, root + v(long * c, long * d * 0.95, -0.1 - 0.42 * abs(d) * long), 0.13, (0.1 * c, 0.1 * d, high))
        for s in (-1, 1):  # and a beard on the cheeks
            for i in range(4):
                a = v(-0.02 + 0.13 * i, s * (0.5 - 0.02 * i), -0.36 + 0.03 * i)
                lock(f, ("fur", "frost")[i % 2], a, a + v(0.05, s * 0.06, -0.5 + 0.07 * i), 0.1, (0, s * 0.06, 0))
    # Ice shoots up out of the floor where the trunk has landed, and on toward the hero
    for i, (x, y, tall, lean) in enumerate(((-4.25, 1.3, 1.2, -16), (-4.02, 0.95, 0.92, -12), (-3.85, 0.66, 0.66, -8), (-3.55, 0.8, 0.5, 4), (-3.3, 0.5, 0.36, 12))):
        k = p["shards"]
        with f.frame(move(x, y, -0.02) if k > 0 else move(-0.6, 0, 1), turn("y", lean), scale(max(min(k * 1.4, 1.0), NONE), max(min(k * 1.4, 1.0), NONE), max(k, NONE))):
            f.lathe("ice", [(0.17, 0), (0.19, tall * 0.2), (0.12, tall * 0.62), (0.012, tall)], 6, smooth=False)
    # What melts in the end
    with f.frame(move(-1.5, 0.5, -0.03 if p["melt"] else 1), scale(1.95, 1.1, 1), scale(max(p["melt"], NONE), max(p["melt"], NONE), 1 if p["melt"] else NONE)):
        f.lathe("melt", [(1.0, 0.0), (0.98, 0.04), (0.5, 0.045), (0.02, 0.045)], 36)


COLD = dict(whole=1.0, shards=0.0, melt=0.0)


def cold(clip, **more):
    """A clip of the elephant with what only the mammoth has."""
    return lambda i: {**COLD, **clip(i), **keys(i, more)}


# ---------------------------------------------------------------------------------------------------------------------
# The feed pump: a calf with one cylinder and one wheel. The functions from here to `grown` are only good at its sizes
# ---------------------------------------------------------------------------------------------------------------------
def one_ear(f, p, deg):
    """Its only flywheel. When it falls that comes off and rolls away: `off` says how far it is on its way, where it is, and how it leans."""
    go, x, y, z, way, lean = p["off"]
    there = move(x, y, z) @ turn("z", way) @ turn("x", 90 - lean)
    with f.frame(np.linalg.inv(f.at), mix(f.at @ move(0, 0, OUT), there, go), move(0, 0, -OUT)):
        ear(f, deg, 1)


def bare(f, p):
    """No tusks yet."""


def fuzz(f, p, body, beam, skull):
    """A tuft of lubricator wicks on its crown, a plate with its number, and the water it squirts."""
    with f.frame(skull):
        for i, (x, y, dx, dy, z) in enumerate(
            ((0.02, -0.05, -0.34, -0.16, 0.34), (0.1, 0.06, -0.1, 0.2, 0.44), (0.18, -0.02, 0.22, -0.1, 0.4), (0.0, 0.08, -0.42, 0.14, 0.2))
        ):
            f.tube(
                "wick",
                curve(
                    [
                        (x, y, 0.72),
                        (x + dx * 0.2, y + dy * 0.2, 0.86 + z * 0.4),
                        (x + dx, y + dy, 0.8 + z),
                        (x + dx * 1.5, y + dy * 1.4, 0.7 + z * 0.9),
                    ],
                    12,
                ),
                [0.05, 0.055, 0.045, 0.014],
                8,
            )
        with f.frame(move(0.08, 0.02, 0.7)):
            f.lathe("brass", [(0.05, 0), (0.17, 0.0), (0.17, 0.09), (0.12, 0.13), (0.12, 0.2), (0.05, 0.2)], 20)
    far, back, much = p["jet"]
    on = much > 0
    way = trunk_way(p, at(skull, *ROOT)) if on else np.zeros((2, 3))
    side, up = -SHEET[:3, 0], SHEET[:3, 1]
    d = way[-1] - way[-4] if on else side
    rise = float(np.clip((d @ up) / max(d @ side, 1e-6), -0.6, 0.8)) if on else 0.0
    start = way[-1] + SHEET[:3, 2] * 0.1 if on else v(0, 0, 1)
    go = lambda q: start + side * JET * q + up * (rise * JET * q - 0.5 * q * q - p["spent"] * q)
    with f.frame(np.eye(4) if on else move(0, 0, 1) @ scale(NONE)):
        q = np.linspace(back, max(far, back + 0.02), 25)
        path = np.array([go(w) for w in q])
        u = np.linspace(0, 1, 25)
        r = (
            (0.1 + 0.2 * q)
            * (1 + 0.13 * np.sin(q * 23))
            * np.minimum(1, (u + 0.02) * (12 if back <= 0 else 3))
            * np.sqrt(np.clip((1.04 - u) * 6, 0, 1))
            * max(much, 0.1)
        )
        f.tube("water", path, list(np.maximum(r, 0.004)), 18)
        for k, (a, q0, q1) in enumerate(((0.5, 0.05, 0.8), (-0.3, 0.2, 0.95), (0.1, 0.4, 0.9))):
            t = np.linspace(q0, q1, 12)
            pts = [
                path[0] * 0 + np.array([np.interp(w, u, path[:, j]) for j in range(3)]) + (up * a + SHEET[:3, 2] * 0.85) * np.interp(w, u, r) * 1.02
                for w in t
            ]
            f.tube("foam", pts, list(0.045 * np.sin(np.linspace(0.1, 3.0, 12)) * max(much, 0.1)), 8)
        # Where it bursts
        rng = np.random.default_rng(5)
        for k in range(16):
            a, b = rng.uniform(-2.2, 2.2), rng.uniform(0.15, 0.75)
            size = rng.uniform(0.15, 0.32) * much * min(max(far - 0.5, 0) * 2 + 0.15, 1)
            here = path[-1] + (up * math.sin(a) - side * (math.cos(a) * 0.7 - 0.25)) * b * min(max(far - 0.4, 0) * 1.6, 1) - side * 0.1
            f.ball("foam" if k % 3 else "water", here, max(size, NONE), 12)


JET = 1.06  # how far it squirts


def calf_idle(i):
    """The same stroke as its mother's, but it looks about with wide eyes, and it does not weep."""
    p = idle(i)
    w = i / 24 * TAU
    return {
        **p,
        "gaze": keys(i, {"g": [(0, (0.25, 0.1)), (7, (0.25, 0.1)), (9, (-0.55, 0.25)), (15, (-0.55, 0.25)), (17, (0.25, 0.1)), (24, (0.25, 0.1))]})[
            "g"
        ],
        "look": REST["look"] + 2.5 * math.sin(w - 0.9) + 2.5 * math.sin(0.9),
        "tear": 0.0,
    }


def calf_hit(i):
    return {**hit(i), "tear": 0.0}


def calf_strike(i):
    """It draws the water in: a bulge goes up the trunk, it swings back on its hind legs, and then lets fly."""
    c = START["crank"]
    still = (0.0, 0.0, 0.0, 0.0)
    suck = dict(
        body=(0.1, 0.0, -0.1),
        pitch=-3.0,
        crank=c + 45,
        nod=-4.0,
        lids=(0.36, 0.32),
        gaze=(0.3, -0.2),
        aside=16.0,
        tail=(-8.0, -8.0),
        trunk=(24.0, 0.0, -20.0, -20.0, 10.0, 70.0, 110.0),
        long=2.8,
    )
    rear = dict(
        body=(0.0, 0.0, -0.05),
        pitch=14.0,
        crank=c - 95,
        nod=10.0,
        lids=(-0.05, -0.05),
        gaze=(0.4, 0.2),
        lip=20.0,
        aside=22.0,
        tail=(-10.0, -14.0),
        trunk=(84.0, 122.0, 170.0, 204.0, 196.0, 150.0, 110.0),
        long=2.5,
        feet=((-0.12, 0.0, 0.4, 24.0), (-0.04, 0.04, 0.28, 18.0), still, still),
    )
    aim_ = dict(
        body=(-0.12, 0.03, -0.03),
        pitch=6.0,
        twist=-3.0,
        crank=c - 20,
        nod=2.0,
        lids=(0.1, 0.1),
        gaze=(0.4, 0.1),
        lip=16.0,
        aside=30.0,
        trunk=(92.0, 124.0, 140.0, 132.0, 118.0, 100.0, 92.0),
        long=2.6,
        feet=((-0.34, 0.06, 0.2, 10.0), (-0.28, 0.08, 0.12, 6.0), still, still),
    )
    spray = dict(
        body=(-0.08, 0.05, -0.06),
        pitch=-1.0,
        twist=-5.0,
        crank=c + 60,
        nod=3.0,
        lids=(0.14, 0.12),
        gaze=(0.4, 0.0),
        lip=20.0,
        aside=36.0,
        tail=(-20.0, -16.0),
        trunk=(84.0, 114.0, 134.0, 128.0, 112.0, 100.0, 96.0),
        long=2.0,
        feet=((-0.36, 0.08, 0.0, 0.0), (-0.32, 0.1, 0.0, 0.0), still, still),
    )
    hold = {
        **spray,
        "body": (0.02, 0.04, -0.05),
        "pitch": 1.0,
        "crank": c + 84,
        "trunk": (86.0, 120.0, 142.0, 134.0, 116.0, 100.0, 94.0),
        "long": 1.95,
        "lids": (0.3, 0.26),
    }
    done = dict(
        body=(-0.12, 0.03, -0.03),
        pitch=0.0,
        twist=-2.0,
        crank=c + 40,
        nod=4.0,
        lids=(0.0, 0.0),
        aside=20.0,
        long=2.9,
        tail=(8.0, 6.0),
        trunk=(56.0, 50.0, 40.0, 30.0, 40.0, 70.0, 100.0),
        feet=((-0.18, 0.05, 0.08, 6.0), (-0.16, 0.05, 0.0, 0.0), still, still),
    )
    p = play(
        i,
        START,
        [(0, {}), (3, suck), (5, rear), (6, aim_), (7, spray), (9, hold), (11, done), (13, {})],
        puffs=(START["puffs"][0], puff(i, 3, 9, "gland", 0.36, 0.0, 0.5, 60)),
    )
    p["gulp"] = {1: (0.95, 0.3), 2: (0.7, 0.42), 3: (0.42, 0.5), 4: (0.16, 0.6), 5: (0.1, 0.7), 6: (0.55, 0.6), 7: (0.98, 0.3), 8: (0.98, 0.16)}.get(
        i, (0.0, 0.0)
    )
    p["jet"] = {6: (0.22, 0.0, 0.8), 7: (1.0, 0.0, 1.0), 8: (1.0, 0.0, 0.95), 9: (1.0, 0.34, 0.8), 10: (0.86, 0.6, 0.45)}.get(i, (0.0, 0.0, 0.0))
    p["spent"] = {9: 0.3, 10: 0.55}.get(i, 0.0)
    return {**p, "tear": 0.0}


def calf_fall(i):
    """Its wheel comes off and rolls away. It sits down with a bump, looks after it, and lies down on its belly."""
    c = START["crank"]
    still = (0.0, 0.0, 0.0, 0.0)
    jolt = dict(
        body=(0.06, 0.0, -0.02),
        pitch=4.0,
        nod=14.0,
        crank=c + 30,
        lids=(-0.1, -0.1),
        gaze=(0.0, 0.3),
        lip=16.0,
        trunk=(66.0, 50.0, 20.0, 0.0, 14.0, 80.0, 120.0),
    )
    slack = dict(
        body=(0.02, 0.0, -0.06),
        pitch=2.0,
        nod=-4.0,
        crank=c + 60,
        broken=1.0,
        beam=-10.0,
        sway=(12.0, 12.0),
        lids=(0.0, 0.0),
        look=24.0,
        gaze=(0.6, -0.2),
        trunk=(30.0, 10.0, -6.0, 0.0, 30.0, 90.0, 110.0),
    )
    out = ((-0.24, -0.06, 0.0, 0.0), (-0.2, 0.08, 0.0, 0.0), (-0.34, -0.3, 0.0, 0.0), (-0.3, 0.3, 0.0, 0.0))
    sit = dict(
        body=(-0.3, 0.0, -0.42),
        pitch=21.0,
        twist=4.0,
        nod=-2.0,
        crank=c + 60,
        broken=1.0,
        beam=-16.0,
        sway=(-14.0, -12.0),
        lids=(-0.05, -0.05),
        look=26.0,
        gaze=(0.7, -0.4),
        lip=12.0,
        aside=26.0,
        trunk=(40.0, 20.0, 4.0, 6.0, 40.0, 88.0, 104.0),
        feet=out,
        tail=(-6.0, -10.0),
    )
    watch = {**sit, "body": (-0.3, 0.0, -0.38), "beam": -13.0, "sway": (6.0, 5.0), "lids": (0.1, 0.1), "gaze": (0.8, -0.6)}
    flat = ((-0.52, -0.16, 0.0, 0.0), (-0.5, 0.2, 0.0, 0.0), (0.12, -0.36, 0.0, 0.0), (0.1, 0.4, 0.0, 0.0))
    lie = dict(
        body=(-0.12, 0.0, -0.28),
        pitch=-6.0,
        twist=8.0,
        nod=23.0,
        crank=c + 60,
        broken=1.0,
        beam=-19.0,
        sway=(0.0, 0.0),
        lids=(0.5, 0.44),
        look=16.0,
        gaze=(0.4, -0.7),
        lip=8.0,
        aside=40.0,
        bend=46.0,
        long=2.9,
        trunk=(56.0, 66.0, 84.0, 90.0, 90.0, 92.0, 98.0),
        feet=flat,
        tail=(0.0, 0.0),
    )
    asleep = {**lie, "body": (-0.12, 0.0, -0.28), "beam": -20.0, "nod": 24.0, "lids": (0.86, 0.86), "lip": 4.0}
    p = play(
        i,
        START,
        [(0, {}), (1, jolt), (3, slack), (5, sit), (6, watch), (9, watch), (12, lie), (14, asleep), (15, asleep)],
        puffs=(START["puffs"][0], puff(i, 0.5, 8, "gland", 0.5, 0.0, 0.6, 60), puff(i, 11, 15, "trunk", 0.3, -0.4, 0.4, 135)),
    )
    # The wheel drops, rolls on a little and back, and goes down ringing like a coin
    t = keys(
        i,
        {
            "x": [(2, -0.2), (4, 0.4), (6, 0.66), (8, 0.5), (10, 0.36), (15, 0.34)],
            "lean": [(2, 0.0), (5, 6.0), (8, 26.0), (10, 74.0), (11, 60.0), (12, 88.0), (13, 80.0), (14, 90.0), (15, 90.0)],
            "go": [(1, 0.0), (3, 1.0), (15, 1.0)],
        },
    )
    lean = math.radians(t["lean"])
    q = SHEET[:3, 0] * t["x"]
    hop = {3: 0.5, 4: 0.0, 5: 0.22, 6: 0.0}.get(i, 0.0)
    p["off"] = (t["go"], q[0] - 1.25, q[1] - 1.68, EAR * math.cos(lean) + 0.27 * math.sin(lean) + 0.09 + hop, -36.0, t["lean"])
    p["spin"] = c + 15 * min(i, 2) - math.degrees((t["x"] + 0.2) / EAR) * (1 if i > 2 else 0)
    return {**p, "tear": 0.0}


def grown(**sizes):
    """Every function of this file once more, for a creature of other sizes: they find these instead of the constants above."""
    there = {**globals(), **sizes}
    for name, fn in list(there.items()):
        if isinstance(fn, types.FunctionType) and fn.__module__ == __name__:
            there[name] = types.FunctionType(fn.__code__, there, name, fn.__defaults__, fn.__closure__)
    there["LIES"] = there["tip"](there["REST"])[0]
    there["START"] = {**there["REST"], **there["idle"](0)}
    return there


CALF = grown(
    MID=0.2,
    LONG=1.25,
    TRUNNION=v(0.2, 0, 4.16),
    SHAFT=v(-1.0, 0, 2.72),
    EAR=1.2,
    FORE=1.75,
    WRIST=1.2,
    HIND=0.95,
    CYLINDER=0.2 + 0.95 * 0.99,
    HIPS=((-0.5, -0.74), (-0.5, 0.74), (0.85, -0.72), (0.85, 0.72)),
    UPPER=0.42,
    LOWER=0.365,
    PIVOT=(1.0, 0, 1.0),
    SINK=-0.62,
    SKULL=1.5,
    HANG=(-0.2, 0, -0.98),
    TRUNK=0.7,
    FAT=1.28,
    REST={**REST, "lids": (0.08, 0.03), "gaze": (0.25, 0.1), "tear": 0.0, "off": (0.0,) * 6, "jet": (0.0, 0.0, 0.0), "spent": 0.0},
)
CALF["START"] = {**CALF["START"], **CALF["calf_idle"](0)}


def calf(**change):
    return CALF["elephant"](tusks=CALF["bare"], coat=CALF["fuzz"], nose=CALF["rings"], ears=CALF["one_ear"], rods=(-1,), **change)


FEED = {
    "hide": stuff((240, 156, 112), (92, 36, 22), 1.0, 0.4),
    "hide2": stuff((186, 88, 64), (74, 24, 16), 1.0, 0.48),
    "lid": stuff((250, 178, 134), (92, 36, 22), 1.0, 0.28),
    "web": stuff((250, 196, 150), (92, 36, 22), 1.0, 0.2),
    "flute": stuff((160, 76, 56), (74, 24, 16), 1.0, 0.0, 0.5),
    "rim": stuff((96, 190, 146), (14, 52, 44), 1.0, 0.36),
    "ear": stuff((188, 232, 190), (24, 70, 54), 1.0, 0.28),
    "iris": stuff((70, 132, 110), (16, 50, 40), 1.0, 0.0, 0.8, True),
    "mahogany": stuff((82, 166, 126), (14, 48, 42), 1.0, 0.4),
    "lath": stuff((24, 70, 58), (12, 44, 38), 1.0, 0.0, 0.5),
    "wick": stuff((255, 226, 160), (96, 60, 20), 1.0, 0.2, 0.8),
    "water": stuff((132, 196, 220), (18, 60, 88), 1.0, 0.25, 0.8),
    "foam": stuff((236, 248, 252), (54, 92, 112), 0.7, 0.0, 0.7),
}
ICE = {
    "hide": stuff((122, 196, 214), (16, 56, 80), 1.0, 0.4),
    "hide2": stuff((66, 132, 164), (12, 38, 62), 1.0, 0.5),
    "lid": stuff((158, 216, 228), (16, 56, 80), 1.0, 0.3),
    "web": stuff((176, 220, 230), (16, 56, 80), 1.0, 0.2),
    "flute": stuff((62, 124, 154), (16, 56, 80), 1.0, 0.0, 0.5),
    "rim": stuff((104, 112, 152), (18, 20, 40), 1.0, 0.42),
    "ear": stuff((154, 164, 200), (22, 26, 50), 1.0, 0.34),
    "iris": stuff((132, 66, 36), (50, 22, 12), 1.0, 0.0, 0.8, True),
    "oil": stuff((196, 236, 255), (30, 86, 130), 1.0, 0.0, 0.9, True),
    "ice": stuff((186, 230, 255), (24, 82, 132), 1.0, 0.16, 0.9),
    "frost": stuff((226, 241, 255), (60, 92, 140), 1.0, 0.12, 0.8),
    "fur": stuff((186, 214, 242), (48, 78, 126), 1.0, 0.2, 0.8),
    "fur2": stuff((146, 182, 224), (34, 56, 98), 1.0, 0.3, 0.8),
    "melt": stuff((150, 206, 240), (24, 72, 116), 1.0, 0.1, 0.8),
}
STUFFS = {
    "hide": stuff((170, 178, 200), (36, 36, 60), 1.0, 0.42),
    "hide2": stuff((110, 116, 146), (24, 24, 44), 1.0, 0.5),
    "lath": stuff((92, 44, 34), (60, 24, 16), 1.0, 0.0, 0.5),
    "rim": stuff((214, 118, 100), (84, 26, 28), 1.0, 0.42),
    "lid": stuff((190, 194, 212), (36, 36, 60), 1.0, 0.3),
    "web": stuff((206, 206, 216), (36, 36, 60), 1.0, 0.2),
    "flute": stuff((92, 96, 128), (36, 36, 60), 1.0, 0.0, 0.5),
    "ear": stuff((236, 156, 134), (92, 32, 32), 1.0, 0.34),
    "ivory": stuff((255, 238, 200), (92, 62, 36), 0.8, 0.26),
    "white": stuff((255, 248, 230), (60, 46, 50), 0.8, 0.0, 1.0, True),
    "iris": stuff((168, 98, 46), (60, 26, 12), 1.0, 0.0, 0.8, True),
    "pupil": stuff((34, 26, 38), (14, 10, 18), 1.0, 0.0, 0.8),
    "oil": stuff((255, 196, 70), (112, 62, 6), 1.0, 0.0, 0.9, True),
}
FOES = {
    "elephant_feed": dict(
        make=calf,
        clips=dict(idle=CALF["calf_idle"], hit=CALF["calf_hit"], strike=CALF["calf_strike"], fall=CALF["calf_fall"]),
        room=(162, 96, 32),
        stuffs={**STUFFS, **FEED},
        **VIEW,
    ),
    "elephant": dict(make=elephant, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(104, 51, 12), stuffs=STUFFS, **VIEW),
    "elephant_ice": dict(
        make=functools.partial(elephant, tusks=ice_tusks, coat=rime, cuff=snow_cuff, nose=coil),
        room=(104, 51, 12),
        stuffs={**STUFFS, **ICE},
        clips=dict(
            idle=cold(idle),
            hit=cold(hit),
            strike=cold(strike, shards=[(0, 0), (6, 0), (7, 0.8), (8, 1), (10, 0.9), (12, 0), (13, 0)]),
            fall=cold(fall, whole=[(0, 1), (1, 1), (4, 0.56), (6, 0.36), (12, 0.24), (15, 0.24)], melt=[(0, 0), (3, 0), (15, 1)]),
        ),
        **VIEW,
    ),
}
