"""The engine of the brewery, awake. Beer was brought round by shire horses, and this is what they left behind: a beam engine that is one. The beam
is the neck and nods with every stroke, the cylinder is the breast, the flywheels are the haunches, connecting rods are the legs. Where a shire has
its feather he has brushes, as the casks are scrubbed with, and the governor rides on his back.

Everything that moves is one linkage. The beam goes on behind its trunnion as an arm outside on either flank, and a rod from there turns the crank of
the wheel. Only the angle of the crank is given; `geared` finds the slope of the neck.
"""

from __future__ import annotations

import math

import numpy as np

from bestiary import UPRIGHT
from clock import at, bent, turned
from kit import TAU, Foe, aim, curve, frames, keys, move, scale, stuff, turn, unit, v
from steam import drift, facing, wisp
from still import play

VIEW = dict(yaw=33, raised=8)
SHEET = facing(**VIEW)
NONE = 1e-4

# As the body stands at rest, with the floor at z = 0
TRUNNION = v(-0.42, 0, 2.95)  # what the beam rocks on
SHAFT = v(1.12, 0, 2.38)  # of the wheels
NECK, ARM = 1.78, 1.0  # the beam before and behind the trunnion
WHEEL, OUT = 0.84, 0.92  # radius of a wheel, and how far from the middle it runs
CRANK = 0.095
ROD = 0.9
STEEP = 50.0  # the slope of the neck that everything on it was drawn for
PIN = 0.92  # along the neck: where the piston pushes
CYLINDER = v(-1.07, 0, 2.2)  # its upper end
FORE, HIND = v(-0.72, 0.5, 2.1), v(1.12, 0.5, 2.38)  # where the legs hang, on the far side
FORELEG, HINDLEG = (0.92, 0.79), (1.2, 0.92)  # upper and lower rod
ANKLE = 0.46  # its height
STAND = (-0.76, 1.4)  # where the hooves stand

PUFFS = 6

REST = dict(
    body=(0.0, 0.0, 0.0),  # out of its place
    pitch=0.0,  # degrees that he rears, about the shaft of the wheels
    roll=0.0,
    twist=0.0,  # toward the viewer
    crank=150.0,  # degrees, counter-clockwise as seen
    spin=None,  # the wheels, if they no longer turn with the crank
    broken=0.0,  # 0..1: the rods are off the cranks,
    beam=STEEP,  # and this is the slope of the neck then
    sway=0.0,  # how the loose rods hang, degrees from straight down
    nod=0.0,  # the head about its pin, on top of what it does by itself
    look=14.0,
    gape=0.0,
    ears=(0.0, 0.0),  # near and far: 1 is laid back, -1 pricked
    lids=(0.04, 0.04),
    gaze=(0.1, -0.1),
    feet=((0.0, 0.0, 0.0, 0.0),) * 4,  # near fore, far fore, near hind, far hind: out of its place along x, y and z, and degrees that the toe is up
    tail=(20.0, 0.0),  # how high it is carried, and how far it is swung to the side
    fan=30.0,  # how far the balls of the governor stand out
    whirl=0.0,  # how far it has turned
    jingle=0.0,  # how the brasses hang
    mane=0.0,
    puffs=(),
)


# ---------------------------------------------------------------------------------------------------------------------
# The linkage
# ---------------------------------------------------------------------------------------------------------------------
def geared(crank):
    """The slope of the neck, in degrees, for an angle of the crank: the rod between both keeps its length."""
    a = math.radians(crank)
    d = SHAFT + v(math.cos(a), 0, math.sin(a)) * CRANK - TRUNNION
    far = math.hypot(d[0], d[2])
    return math.degrees(math.acos((ARM**2 + far**2 - ROD**2) / (2 * ARM * far)) - math.atan2(d[2], d[0]))


def slope(p):
    s = geared(p["crank"])
    return s + (p["beam"] - s) * p["broken"]


def bones(p):
    """The frames of the body, of the neck (its x runs back from the head) and of the head (its nose along -x)."""
    body = move(*(SHAFT + v(*p["body"]))) @ turn("z", p["twist"]) @ turn("x", p["roll"]) @ turn("y", p["pitch"]) @ move(*-SHAFT)
    s = slope(p)
    neck = body @ move(*TRUNNION) @ turn("y", s)
    # The head gives back half of what the neck does
    head = body @ move(*at(np.linalg.inv(body) @ neck, -NECK, 0, 0.02)) @ turn("z", p["look"]) @ turn("y", -54 + 0.5 * (s - STEEP) + p["nod"])
    return body, neck, head @ scale(1.16)


# ---------------------------------------------------------------------------------------------------------------------
# Parts
# ---------------------------------------------------------------------------------------------------------------------
def hull(f, mat, rows, segs=32, n=34, square=1.0, caps=True):
    """A round casting that is not a lathe's: `rows` are (x, z of the middle, half its width, half its height). `square` below 1 gives it cheeks."""
    r = curve([(x, 0, z, w, h) for x, z, w, h in rows], n)
    a = np.arange(segs + 1) / segs * TAU
    k = segs + 1
    c, s = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** square, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** square
    pts = np.vstack([np.column_stack([np.full(k, x), c * max(w, 1e-3), z + s * max(h, 1e-3)]) for x, _, z, w, h in r])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(r[:, :3], axis=0), axis=1))])
    mean = float(r[:, 3:].mean())
    weld = np.arange(n * k)
    weld[segs::k] -= segs
    tri = [t for i in range(n - 1) for j in range(segs) for q in (i * k + j,) for t in ((q, q + k, q + 1), (q + 1, q + k, q + k + 1))]
    if r[0, 0] < r[-1, 0]:
        tri = [(p, o, q) for p, q, o in tri]
    part = f.add(mat, pts, tri, True, None, (np.repeat(far, k), np.tile(a, n) * mean, mean), weld)
    if caps:
        for i, w in ((0, -1), (n - 1, 1)):
            w *= 1 if r[0, 0] < r[-1, 0] else -1
            f.add(mat, pts[i * k:i * k + segs], [(0, q + 1, q) if w < 0 else (0, q, q + 1) for q in range(1, segs - 1)], False, part)


def hoop(f, mat, x, z, w, h, wide, t=0.03):
    """A band around such a casting."""
    a = np.linspace(0, TAU, 49)
    f.ribbon(mat, np.stack([np.full(49, x), np.cos(a) * w, z + np.sin(a) * h], 1), wide, t, side=(1, 0, 0))


def boss(f, mat, r, half, pin="steel"):
    """A bearing whose pin runs along z of the frame."""
    f.lathe(mat, [(0.03, -half), (r * 0.88, -half), (r, -half * 0.8), (r, half * 0.8), (r * 0.88, half), (0.03, half)], 26)
    f.lathe(pin, [(0.02, -half * 1.2), (r * 0.45, -half * 1.2), (r * 0.45, half * 1.2), (0.02, half * 1.2)], 14)


def strand(f, mat, a, b, bow, wide, side, t=0.02):
    """A lock of bristles from `a` to `b`, bowed, broad in the middle and pointed."""
    a, b = v(*a), v(*b)
    f.ribbon(mat, curve([a, (a + b) / 2 + v(*bow), b], 7), [wide * 0.7, wide, wide * 0.95, wide * 0.7, 0.012], t, side=side)


def hoof(f):
    """An iron hoof on a steel shoe, under a round brush. The frame is that of the ankle, with the sole ANKLE below."""
    with f.frame(move(-0.1, 0, -ANKLE)):
        f.lathe("steel", [(0.2, 0.0), (0.37, 0.0), (0.375, 0.06), (0.2, 0.06)], 30)
        f.lathe("hoof", [(0.05, 0.05), (0.355, 0.05), (0.3, 0.27), (0.24, 0.31), (0.05, 0.31)], 30, crease=30)
    f.lathe("bristle2", [(0.3, -0.34), (0.3, -0.3), (0.24, -0.1), (0.17, 0.08), (0.05, 0.12)], 24, crease=60)
    n = 17
    for row in range(2):
        for i in range(n):
            a = (i + 0.5 * row) / n * TAU
            c, s = math.cos(a), math.sin(a)
            # Longer behind than before, where the toe looks out
            low = -0.27 - 0.09 * c - 0.03 * ((i * 7 + row * 3) % 4) + 0.09 * row
            far = 0.43 + 0.05 * c - 0.03 * row
            top = 0.17 + 0.05 * row
            strand(f, "bristle", (c * 0.15, s * 0.15, top), (c * far, s * far, low), (c * 0.07, s * 0.07, 0.05), 0.15, (-s, c, 0))
    f.lathe("brass", [(0.12, 0.13), (0.2, 0.14), (0.2, 0.23), (0.12, 0.25)], 22)


def leg(f, hip, foot, tip, rods, front, heading):
    """Two connecting rods with strapped ends on a hoof. The knee of a foreleg gives forward, the hock of a hind leg backward."""
    ankle0 = foot + v(0, 0, ANKLE)
    for t in np.linspace(0, 3, 61):
        knee, ankle = bent(hip, ankle0, *rods, heading @ v(-front, 0, t + 0.02))
        if knee[2] > 0.24:
            break
    side = heading @ v(0, 1, 0)
    if front > 0:
        turned(f, "green", hip, knee, [(0.26, 0), (0.31, 0.12), (0.27, 0.4), (0.17, 0.8), (0.15, 1)], 24)
    else:
        turned(f, "green", hip, knee, [(0.3, 0), (0.34, 0.3), (0.26, 0.55), (0.16, 0.82), (0.14, 1)], 24)
    # The rod below has a flat side and a rib, as they are forged
    turned(f, "steel", knee, ankle, [(0.12, 0), (0.115, 0.15), (0.15, 0.5), (0.13, 0.85), (0.13, 1)], 20)
    d = unit(ankle - knee)
    for q, k in ((knee + d * 0.03, 1), (ankle - d * 0.16, 0.86)):
        with f.frame(aim(q, d, up=side)):
            f.block("brass", (0.33 * k, 0.32 * k, 0.24 * k), bevel=0.04)
    with f.frame(aim(knee, side)):
        boss(f, "brass", 0.185, 0.2)
    m = np.eye(4)
    m[:3, :3] = heading
    with f.frame(move(*ankle), m, turn("y", tip)):
        hoof(f)


def barrel(f):
    """The body: a boiler that lies down, with brass bands."""
    hull(f, "green", [(-1.02, 2.36, 0.26, 0.36), (-0.9, 2.35, 0.5, 0.6), (-0.55, 2.33, 0.64, 0.73), (0.0, 2.28, 0.67, 0.71), (0.5, 2.3, 0.66, 0.69),
                      (1.1, 2.4, 0.66, 0.72), (1.48, 2.44, 0.54, 0.6), (1.72, 2.46, 0.32, 0.38), (1.82, 2.46, 0.1, 0.14)], 48, 44, 0.92)
    for x, z, w, h in ((-0.18, 2.295, 0.665, 0.715), (0.14, 2.285, 0.67, 0.71)):
        hoop(f, "brass", x, z, w + 0.012, h + 0.012, 0.09)
    for s in (-1, 1):
        # Shoulder and stifle are bosses on the boiler
        f.ball("green", FORE * v(1, s, 1) + v(0.02, 0, 0.14), (0.42, 0.27, 0.6), 28, m=turn("y", 16))


def cylinder(f, pin):
    """The breast: a cylinder that stands between the forelegs, with its gland and the rod up to the neck. `pin` is where that ends."""
    x, _, top = CYLINDER
    with f.frame(move(x, 0, 0)):
        f.lathe("green2", [(0.05, top - 0.86), (0.2, top - 0.84), (0.33, top - 0.74), (0.37, top - 0.6), (0.37, top - 0.1)], 32, crease=60)
        for z in (top - 0.6, top - 0.34):
            f.lathe("brass", [(0.36, z), (0.39, z + 0.01), (0.39, z + 0.07), (0.36, z + 0.08)], 32)
        f.lathe("green2", [(0.3, top - 0.12), (0.45, top - 0.12), (0.45, top), (0.2, top + 0.02)], 32, crease=30)
        f.lathe("brass",
                [(0.18, top), (0.18, top + 0.05), (0.11, top + 0.07), (0.11, top + 0.17), (0.16, top + 0.18), (0.16, top + 0.22),
                 (0.05, top + 0.22)], 22)
        for i in range(10):
            a = (i + 0.5) / 10 * TAU
            f.rivets("steel", [(math.cos(a) * 0.38, math.sin(a) * 0.38, top)], 0.04)
    f.rod("steel", v(x, 0, top - 0.1), pin, 0.07, segs=16)


def neck_shape(n=25):
    """The outline of the beam: throat and crest over the way from the trunnion to the head."""
    u = np.linspace(-0.42, NECK, n)
    q = (u + 0.42) / (NECK + 0.42)
    low = -np.interp(q, [0, 0.2, 0.5, 0.8, 1], [0.3, 0.5, 0.43, 0.29, 0.24])
    high = np.interp(q, [0, 0.2, 0.5, 0.8, 1], [0.32, 0.52, 0.52, 0.42, 0.27])
    return u, low, high


def beam(f, p):
    """The neck: a cast beam with a flange all round and a rib along its middle, and the brush that is his mane."""
    u, low, high = neck_shape()
    with f.frame(UPRIGHT):
        with f.turning("z", 0, lit=move(-6, 0, 6)):  # out of the shadow that the head throws, or nobody would see that this is a beam
            f.plate("web", [*zip(-u, low), *zip(-u[::-1], high[::-1])], 0.26)
        for edge, wide in ((low, 0.46), (high, 0.4)):
            f.ribbon("green", np.column_stack([-u, edge, u * 0]), [wide * 0.7, wide * 1.2, wide * 1.1, wide * 0.95, wide * 0.85], 0.075,
                     side=(0, 0, 1))
        for z in (-1, 1):
            # A raised panel with a lined edge, on either side
            t = np.linspace(0, 1, 20)
            mid = (low + high) / 2
            f.ribbon("green", np.column_stack([-u[3:-1], mid[3:-1], u[3:-1] * 0 + 0.15 * z]), 0.05, 0.1, side=(0, 1, 0))
            for q, r in ((PIN, 0.15), (1.42, 0.09)):
                m = float(np.interp(q, u, mid))
                with f.frame(move(-q, m * (q != PIN), 0.15 * z)):
                    boss(f, "brass", r, 0.07)
    # The brush: its wooden back along the crest and two rows of bristles. It would stand in the shadow of the head, but it is what shows of the neck
    way = np.column_stack([-u[7:-1], u[7:-1] * 0, high[7:-1] + 0.055])
    path = curve(way, 60)
    m = frames(path)
    n = 19
    with f.turning("z", 0, lit=move(-6, -6, 0)):
        f.ribbon("lag", way, 0.17, 0.07)
        for row in range(2):
            for i in range(n):
                k = int((i + 0.25 + 0.5 * row) / n * 59)
                q, along = path[k], m[k][:3, 2]
                up = unit(np.cross(along, (0, 1, 0)))
                up = up * math.copysign(1, up[2])
                t = (i + 0.5 * row) / n
                high_ = (0.27 + 0.13 * math.sin(math.pi * min(t * 1.1, 1))) * (1 - 0.12 * ((i * 5 + row) % 3))
                lean = 0.12 + 0.3 * p["mane"] * (0.6 + 0.4 * math.sin(i * 0.7))
                y = -0.045 + 0.09 * row
                strand(f, "bristle", q + v(0, y, 0), q + up * high_ - along * lean + v(0, y * 1.9, 0), up * 0.02 + along * 0.02, 0.16,
                       unit(along + v(0, 0.75, 0)))


def eye(f, p, s, lid):
    r = 0.23
    with f.frame(aim((-0.47, s * 0.215, 0.0), (-0.6, s * 0.8, 0.3))):
        f.lathe("hole", [(0.05, -0.12), (0.285, -0.1), (0.28, 0.0), (0.23, 0.05), (0.05, 0.03)], 26)
        f.ball("white", (0, 0, 0), r, 26)
        side, up = p["gaze"]
        with f.frame(turn("x", s * 10 - side * 40), turn("y", up * 40)):
            f.ball("pupil", (0, 0, r * 0.8), (0.12, 0.1, 0.06), 18)
            f.ball("white", (0.05, 0.035, r * 1.02), (0.032, 0.032, 0.014), 10)
        q = r * 1.13
        # The upper lid turns about a line from corner to corner. Spinning, or it would come out of the head as dark as it was in there
        with f.frame(turn("z", s * 14), turn("x", -90)), f.spinning("z", 45 - 115 * lid):
            f.lathe("lid", [(q * max(math.cos(t), 0.03), q * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 17)], 20, arc=(-90, 90),
                    crease=170)
            f.tube("pupil", [(0, -q * math.cos(t), q * math.sin(t)) for t in np.linspace(-1.35, 1.35, 15)], [0.008, 0.024, 0.026, 0.024, 0.008], 8)


def head(f, p):
    """A long casting with a blaze of white paint, bolted cheeks, and the bridle."""
    hull(f, "green",
         [(0.16, -0.12, 0.16, 0.16), (0.0, -0.13, 0.29, 0.3), (-0.3, -0.15, 0.33, 0.36), (-0.6, -0.15, 0.28, 0.31), (-0.88, -0.14, 0.21, 0.235),
                      (-1.1, -0.14, 0.19, 0.2)], 32, 30, 0.88)
    # The mouth: the muzzle is painted white, and the jaw hangs on the cheeks
    hull(f, "white2",
         [(-1.04, -0.14, 0.2, 0.21), (-1.2, -0.14, 0.215, 0.2), (-1.38, -0.17, 0.25, 0.2), (-1.5, -0.2, 0.22, 0.17), (-1.58, -0.21, 0.12, 0.1)], 30,
         20, 0.88)
    with f.frame(move(-0.28, 0, -0.3), turn("y", -p["gape"])):
        hull(f, "green", [(0.1, -0.06, 0.1, 0.1), (-0.15, -0.09, 0.2, 0.15), (-0.55, -0.08, 0.13, 0.09), (-0.8, -0.07, 0.12, 0.08)], 24, 18, 0.9)
        hull(f, "white2", [(-0.76, -0.07, 0.13, 0.085), (-0.95, -0.07, 0.16, 0.09), (-1.13, -0.065, 0.13, 0.075), (-1.18, -0.06, 0.06, 0.04)], 24,
             12, 0.9)
        f.block("maw", (0.8, 0.2, 0.05), (-0.62, 0, 0.012))
        for i in range(4):
            f.block("tooth", (0.07, 0.066, 0.13), (-1.08 + 0.02 * abs(i - 1.5), (i - 1.5) * 0.068, 0.04), 0.012)
    for i in range(4):
        f.block("tooth", (0.07, 0.07, 0.14), (-1.43 + 0.02 * abs(i - 1.5), (i - 1.5) * 0.072, -0.35 + 0.02), 0.012)
    # The blaze runs down the face
    top = [(-0.02, 0.17), (-0.3, 0.215), (-0.6, 0.165), (-0.88, 0.098), (-1.1, 0.056), (-1.25, 0.02)]
    f.ribbon("white2", curve([(x, 0, z + 0.008) for x, z in top], 16), [0.06, 0.2, 0.22, 0.2, 0.24, 0.3], 0.02)
    for s in (-1, 1):
        with f.frame(move(-0.27, s * 0.27, -0.27), turn("x", 90)):
            f.lathe("green2", [(0.05, -0.12), (0.3, -0.12), (0.32, -0.08), (0.32, 0.08), (0.3, 0.12), (0.05, 0.12)], 30)
            f.lathe("brass", [(0.03, -0.16), (0.12, -0.16), (0.14, -0.12), (0.14, 0.12), (0.12, 0.16), (0.03, 0.16)], 22)
            for i in range(6):
                a = i / 6 * TAU + 0.3
                for k in (-1, 1):
                    f.rivets("brass", [(math.cos(a) * 0.23, math.sin(a) * 0.23, 0.11 * k)], 0.03, (0, 0, k))
        f.ball("hole", (-1.44, s * 0.17, -0.1), (0.085, 0.06, 0.065), 14, m=turn("z", s * 24))
        f.tube("white2", curve([(-1.34, s * 0.235, -0.11), (-1.42, s * 0.24, -0.025), (-1.53, s * 0.17, -0.04), (-1.56, s * 0.12, -0.11)], 10),
               [0.02, 0.035, 0.03, 0.015], 10)
        # An ear is a leaf of sheet iron, folded
        back = p["ears"][0 if s < 0 else 1]
        with f.frame(move(0.02, s * 0.17, 0.08), turn("y", 38 + 62 * back), turn("x", -s * (14 + 16 * abs(back))), turn("z", s * 24)):
            leaf = [(0.0, 0.0, 0.06), (-0.02, 0.18, 0.13), (-0.02, 0.36, 0.11), (0.0, 0.52, 0.05), (0.02, 0.6, 0.008)]
            f.ribbon("green", curve([(x, 0, z) for x, z, _ in leaf], 14), [2 * w for *_, w in leaf], 0.05)
            f.ribbon("lining", curve([(x - 0.035, 0, z) for x, z, _ in leaf[:-1]], 12), [1.1 * w for *_, w in leaf[:-1]], 0.02)
        # A blinker stands off behind the eye
        with f.frame(move(-0.2, s * 0.33, 0.04), turn("z", -s * 128), UPRIGHT):
            f.plate("leather", [(-0.05, -0.2), (0.22, -0.22), (0.3, -0.12), (0.3, 0.14), (0.22, 0.24), (-0.05, 0.22)], 0.04)
            f.lathe("gilt", [(0.02, -0.05), (0.09, -0.05), (0.09, 0.05), (0.02, 0.05)], 16)
    for s, lid in zip((-1, 1), p["lids"]):
        eye(f, p, s, lid)
    # The bridle, with a brass sun on the forehead
    hoop(f, "leather", -0.98, -0.14, 0.22, 0.26, 0.09, 0.03)
    hoop(f, "lake", -0.08, -0.14, 0.325, 0.355, 0.09, 0.03)
    for s in (-1, 1):
        f.ribbon("leather", curve([(-0.09, s * 0.345, 0.0), (-0.3, s * 0.36, -0.12), (-0.98, s * 0.225, -0.16)], 10), 0.07, 0.03, side=(0, 0, 1))
        with f.frame(move(-0.98, s * 0.24, -0.16), turn("x", 90)):
            f.ring("gilt", 0.075, 0.022, segs=20, thin=8)
    with f.frame(move(-0.2, 0, 0.25), turn("y", 5)):
        f.gear("gilt", 0.13, 0.03, teeth=10, spokes=0, tooth=0.22)
    # The forelock falls between the ears
    for i in range(7):
        y = (i - 3) * 0.045
        strand(f, "bristle", (0.08, y, 0.17), (-0.36 - 0.05 * ((i * 3) % 4), y * 2.0, 0.27), (0.02, 0, 0.1), 0.1, (0, 1, 0))


def collar(f):
    """What he pulls with: a stuffed roll of leather and two brass hames whose tips stand over the withers. The ring lies in the x-y plane."""
    a = np.linspace(0, TAU, 45)[:-1]
    ring = np.stack([np.cos(a) * (0.82 - 0.1 * np.sin(a) ** 2), np.sin(a) * 0.57 * (1 - 0.12 * np.cos(a)), a * 0], 1)
    ring = curve(ring, 61, closed=True)
    f.tube("leather", ring, 0.15, 18, up=(0, 0, 1), caps=False)
    f.tube("lake", ring * v(0.86, 0.8, 1) + v(0, 0, 0.09), 0.07, 12, up=(0, 0, 1), caps=False)
    for s in (-1, 1):
        t = np.linspace(168, 12, 24)
        way = [(math.cos(math.radians(q)) * 0.93, s * math.sin(math.radians(q)) * 0.67, 0.06) for q in t]
        way += [(1.06, s * 0.13, 0.05), (1.2, s * 0.19, 0.03)]
        f.tube("brass", curve(way, 34), [0.04, 0.055, 0.06, 0.055, 0.045], 12)
        f.ball("gilt", (1.24, s * 0.2, 0.02), 0.085, 16)
        with f.frame(move(-0.2, s * 0.66, 0.1)):
            f.ring("gilt", 0.11, 0.03, segs=20, thin=8)


def brasses(f, p, top):
    """A strap of horse brasses before the breast."""
    q = np.array(top, float)
    spots = [q]
    for i in range(6):
        d = math.radians(4 + p["jingle"] * i / 5)
        q = q + v(-math.sin(d), 0, -math.cos(d)) * 0.17
        spots.append(q)
    f.ribbon("leather", curve(spots, 16), 0.17, 0.035)
    for i, k in enumerate((1, 3, 5)):
        d = math.radians(4 + p["jingle"] * k / 5)
        with f.frame(move(*spots[k]), turn("y", -math.degrees(d)), move(-0.045, 0, -0.03), turn("y", -90)):
            if i == 0:
                f.gear("gilt", 0.155, 0.03, teeth=12, spokes=0, tooth=0.2)
            elif i == 1:
                f.lathe("gilt", [(0.08, -0.016), (0.15, -0.016), (0.15, 0.016), (0.08, 0.016), (0.08, -0.016)], 26)
                f.ball("gilt", (0, 0, 0), (0.05, 0.05, 0.03), 12)
            else:
                f.plate("gilt", [(-0.17, 0.0), (-0.05, -0.13), (0.06, -0.15), (0.12, -0.08), (0.07, 0.0), (0.12, 0.08), (0.06, 0.15), (-0.05, 0.13)],
                        0.035)


def governor(f, p):
    """Two balls that fly out when he runs too fast. It stands on the saddle."""
    a = np.radians(np.linspace(-62, 242, 40))
    f.ribbon("leather", np.stack([a * 0 + 0.42, np.cos(a) * 0.685, 2.295 + np.sin(a) * 0.72], 1), 0.3, 0.05, side=(1, 0, 0))
    for x in (-0.13, 0.13):
        f.ribbon("gilt", np.stack([a * 0 + 0.42 + x, np.cos(a) * 0.695, 2.295 + np.sin(a) * 0.73], 1), 0.035, 0.05, side=(1, 0, 0))
    with f.frame(move(0.42, 0, 3.02)):
        f.lathe("brass", [(0.05, -0.02), (0.2, -0.02), (0.2, 0.05), (0.09, 0.1), (0.07, 0.2), (0.05, 0.2)], 24)
        f.rod("steel", (0, 0, 0.1), (0, 0, 0.92), 0.035, segs=10)
        t = math.radians(p["fan"])
        arm, high = 0.52, 0.86
        with f.spinning("z", p["whirl"]):
            f.lathe("brass", [(0.03, high - 0.05), (0.08, high - 0.05), (0.08, high + 0.05), (0.03, high + 0.08)], 16)
            low = high - 2 * 0.27 * math.cos(t)
            f.lathe("brass", [(0.04, low - 0.04), (0.085, low - 0.04), (0.085, low + 0.04), (0.04, low + 0.04)], 16)
            for s in (-1, 1):
                d = v(s * math.sin(t), 0, -math.cos(t))
                f.rod("steel", v(s * 0.05, 0, high), v(s * 0.05, 0, high) + d * arm, 0.024, segs=8)
                f.rod("steel", v(s * 0.05, 0, high) + d * 0.27, v(s * 0.06, 0, low), 0.018, segs=8)
                f.ball("gilt", v(s * 0.05, 0, high) + d * arm, 0.13, 20)
        f.ball("gilt", (0, 0, 0.97), 0.055, 12)


def wheel(f, deg, s):
    """A flywheel, lined like a dray's, with its crank on the outer side. `s` is 1 for the near one."""
    with f.frame(move(0, 0, s * OUT)), f.spinning("z", deg):
        r, w = WHEEL, 0.13
        f.lathe("blueblack", [(r - 0.19, -w), (r, -w), (r, w), (r - 0.19, w), (r - 0.19, -w)], 64)
        for z in (-1, 1):
            f.lathe("lining",
                    [(r - 0.115, (w - 0.005) * z), (r - 0.115, (w + 0.012) * z), (r - 0.07, (w + 0.012) * z), (r - 0.07, (w - 0.005) * z)][::z], 64)
        f.lathe("steel", [(r - 0.01, -w * 0.7), (r + 0.025, -w * 0.7), (r + 0.025, w * 0.7), (r - 0.01, w * 0.7)], 64)
        for i in range(6):
            with f.frame(turn("z", i * 60 + 30)):
                f.plate("blueblack", [(0.1, -0.09), (r - 0.15, -0.055), (r - 0.15, 0.055), (0.1, 0.09)], 0.13)
                for z in (-1, 1):
                    f.plate("lining", [(0.24, -0.018), (r - 0.24, -0.012), (r - 0.24, 0.012), (0.24, 0.018)], 0.012, 0.068 * z)
        f.lathe("brass", [(0.05, -0.17), (0.18, -0.17), (0.2, -0.12), (0.2, 0.12), (0.18, 0.17), (0.05, 0.17)], 26)
        z = s * 0.2
        q = np.linspace(0.5, 1.5, 13) * math.pi
        f.plate("steel", [(CRANK + 0.09 * math.cos(t), 0.09 * math.sin(t)) for t in np.linspace(-0.5, 0.5, 9) * math.pi]
                + [(0.13 * math.cos(t), 0.13 * math.sin(t)) for t in q], 0.08, z)
        f.rod("steel", (CRANK, 0, z), (CRANK, 0, s * 0.34), 0.055, segs=14)


def rocker(f):
    """What the beam has behind the trunnion: an arm on either flank, and the shaft that they and the neck are keyed to."""
    f.rod("steel", (0, -0.98, 0), (0, 0.98, 0), 0.09, segs=16)
    with f.frame(UPRIGHT):
        for s in (-1, 1):
            u = np.linspace(0, 1, 9)
            h = 0.17 - 0.08 * u
            f.plate("green2", [*zip(u * ARM, -h), *zip(u[::-1] * ARM, h[::-1])], 0.1, s * 0.84)
            for q, r in ((0.0, 0.2), (ARM, 0.12)):
                with f.frame(move(q, 0, s * 0.84)):
                    boss(f, "brass", r, 0.1)
            f.rod("steel", (ARM, 0, s * 0.8), (ARM, 0, s * (OUT + 0.36)), 0.05, segs=12)


def tail(f, p, root, heading):
    """The brush for the inside of casks, tied up with a ribbon."""
    up, aside = p["tail"]
    q, way = np.array(root, float), [np.array(root, float)]
    n = 22
    for i in range(n):
        u = i / (n - 1)
        a = math.radians(up + 38 - (up + 38 + 78) * min(u * 1.25, 1.0) ** 0.8)
        b = math.radians(aside * u)
        q = q + heading @ v(math.cos(a) * math.cos(b), -math.sin(b) * math.cos(a) - 0.3 * math.sin(b), math.sin(a)) * 1.55 / n
        way.append(q)
    way = np.array(way)
    m = frames(way)
    f.tube("bristle2", way, [0.07, 0.08, 0.14, 0.17, 0.15, 0.09, 0.03], 16)
    for row in range(4):
        for i in range(8):
            a = (i + 0.5 * (row % 2)) / 8 * TAU
            k0, k1 = int(n * (0.14 + 0.17 * row)), min(int(n * (0.5 + 0.17 * row)) + (i * 3) % 3, n)
            r0, r1 = 0.08 + 0.03 * row, 0.24 - 0.03 * row
            c, s = math.cos(a), math.sin(a)
            p0, p1 = at(m[k0], c * r0, s * r0, 0), at(m[k1], c * r1, s * r1, 0)
            mid = at(m[(k0 + k1) // 2], c * (r0 + 0.12), s * (r0 + 0.12), 0)
            f.ribbon("bristle", curve([p0, mid, p1], 7), [0.1, 0.15, 0.14, 0.1, 0.012], 0.02, side=m[(k0 + k1) // 2][:3, :3] @ v(-s, c, 0))
    with f.frame(m[2]):
        f.lathe("lake", [(0.06, -0.08), (0.13, -0.06), (0.13, 0.06), (0.06, 0.08)], 18)


def dray(**change):
    p = {**REST, **change}
    f = Foe()
    body, neck, skull = bones(p)
    heading = turn("z", p["twist"])[:3, :3]
    s = slope(p)
    for i, (fx, fy, fz, tip) in enumerate(p["feet"]):
        front, y = i < 2, -1 if i % 2 == 0 else 1
        hip = FORE if front else HIND
        leg(f, at(body, hip[0], y * hip[1], hip[2]), v(STAND[0 if front else 1] + fx, y * (hip[1] + 0.03) + fy, fz), tip,
            FORELEG if front else HINDLEG, 1 if front else -1,
            heading)
    turn_ = p["crank"] if p["spin"] is None else p["spin"]
    pin = at(np.linalg.inv(body) @ neck, -PIN, 0, 0)
    with f.frame(body):
        barrel(f)
        cylinder(f, pin)
        governor(f, p)
        f.rod("steel", SHAFT + v(0, -OUT, 0), SHAFT + v(0, OUT, 0), 0.08, segs=16)
        with f.frame(move(*SHAFT), UPRIGHT):
            for k in (1, -1):
                wheel(f, turn_, k)
        for k in (-1, 1):
            f.block("green2", (0.5, 0.2, 0.2), TRUNNION + v(0, k * 0.66, -0.12), 0.04)
        # The collar gives half of what the neck does
        with f.frame(move(*TRUNNION), turn("y", (s - STEEP) * 0.5), move(-0.3, 0, 0.02), turn("y", -54)):
            collar(f)
        brasses(f, p, (-1.36, 0, 2.2))
    with f.frame(neck):
        beam(f, p)
        rocker(f)
    a = math.radians(p["crank"])
    for k in (-1, 1):
        y = k * (OUT + 0.3)
        top = at(neck, ARM, y, 0)
        low = at(body, *(SHAFT + v(math.cos(a) * CRANK, y, math.sin(a) * CRANK)))
        if p["broken"] > 0:
            hang = top + turn("y", p["sway"])[:3, :3] @ v(0, 0, -ROD)
            low = top + unit(low + (hang - low) * p["broken"] - top) * ROD
        turned(f, "steel", top, low, [(0.05, 0), (0.05, 0.12), (0.075, 0.5), (0.05, 0.88), (0.05, 1)], 16)
        d = unit(low - top)
        for q in (top, low):
            with f.frame(aim(q, d, up=(0, 1, 0))):
                f.block("brass", (0.13, 0.2, 0.22), bevel=0.04)
    with f.frame(skull):
        head(f, p)
    tail(f, p, at(body, 1.6, 0, 2.94), body[:3, :3])
    places = {"near": at(skull, -1.52, -0.22, -0.1), "far": at(skull, -1.52, 0.22, -0.1), "gland": at(body, CYLINDER[0] - 0.1, -0.2, 2.45),
              "floor": v(STAND[0] - 1.0, -0.6, 0.15)}
    for i in range(PUFFS):
        q, age, size, right, up, lean = p["puffs"][i] if i < len(p["puffs"]) and p["puffs"][i][2] > 0 else ("gland", 0.0, 0.0, 0, 0, 0)
        far = 1 - (1 - age) ** 1.7
        wisp(f, SHEET, drift(SHEET, places.get(q, q) if isinstance(q, str) else q, right * far, up * far) + SHEET[:3, 2] * 0.3, size, age, seed=i,
             lean=lean)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How he moves
# ---------------------------------------------------------------------------------------------------------------------
def puff(i, first, last, *rest):
    """A cloud that lives from frame `first` to frame `last`."""
    where, size, right, up, lean = rest
    age = (i - first) / (last - first)
    return (where, min(max(age, 0.0), 1.0), size if 0 < age < 1 else 0.0, right, up, lean)


def idle(i):
    """One stroke: he nods once while the wheels turn once. A forefoot scrapes the floor, an ear hears something, and he breathes out."""
    w = i / 24 * TAU
    scrape = keys(i,
                  dict(foot=[(0, (0, 0, 0, 0)), (4, (0, 0, 0, 0)), (6.5, (-0.14, 0, 0.36, -36)), (9, (-0.46, 0, 0.18, 6)), (10.5, (-0.52, 0, 0, 0)),
                             (16, (0, 0, 0, 0))],
                          ears=[(0, (0, 0)), (12, (0, 0)), (13.5, (0.0, 0.5)), (15, (0, -0.2)), (17, (0, 0))],
                          lean=[(0, 0.0), (6, 1.0), (13, 1.0), (18, 0.0)]))
    shut = 0.8 if i == 20 else 0.45 if i in (19, 21) else 0.0
    return dict(crank=REST["crank"] + i * 15, whirl=i * 30.0, fan=REST["fan"] + 5 * math.sin(w), feet=(STILL, scrape["foot"], STILL, STILL),
                ears=scrape["ears"],
                body=(0.035 * scrape["lean"], 0.0, -0.012 * scrape["lean"]), lids=tuple(q + shut for q in REST["lids"]),
                tail=(REST["tail"][0] + 4 * math.sin(w - 1), 24 * math.sin(w)), jingle=5 * math.sin(w - 1.2), mane=0.35 * math.sin(w - 2.0),
                puffs=(puff(i, 9, 21, "near", 0.3, -0.55, 0.15, 160),))


STILL = (0.0, 0.0, 0.0, 0.0)
START = {**REST, **idle(0)}


def held(p, near, far):
    """The forefeet in the air: each (x, z) of the ankle as the shoulder sees it, and degrees that the toe is up. The hind feet stand."""
    out = []
    for y, (x, z, tip) in zip((-1, 1), (near, far)):
        hip = at(bones({**START, **p})[0], *(FORE * v(1, y, 1)))
        out.append((hip[0] + x - STAND[0], hip[1] - y * (FORE[1] + 0.03), hip[2] + z - ANKLE, tip))
    return {**p, "feet": (*out, *p.get("feet", (STILL,) * 4)[2:])}


def hit(i):
    """The stroke is broken: his head flies up, the governor throws its balls out, and steam goes off at the gland."""
    c = START["crank"]
    up = dict(body=(0.14, 0.0, -0.05), pitch=6.0, twist=4.0, crank=c + 45, nod=30.0, look=24.0, gape=17.0, ears=(0.9, 0.9), lids=(-0.12, -0.12),
              gaze=(-0.3, 0.3),
              fan=70.0, jingle=26.0, mane=1.0, tail=(52.0, -10.0), feet=((0.0, 0.0, 0.1, -14.0), STILL, STILL, STILL))
    back = dict(body=(0.13, 0.0, -0.1), pitch=2.0, twist=2.0, crank=c + 25, nod=12.0, look=20.0, gape=8.0, ears=(0.8, 0.7), lids=(0.85, 0.8),
                gaze=(0.0, 0.0),
                fan=56.0, jingle=-12.0, mane=-0.4, tail=(30.0, 14.0))
    over = dict(body=(-0.03, 0.0, -0.02), pitch=-1.0, twist=-1.0, crank=c - 20, nod=-5.0, look=12.0, gape=0.0, ears=(0.2, 0.3), lids=(0.3, 0.3),
                gaze=(0.2, 0.0),
                fan=30.0, jingle=6.0, mane=-0.2, tail=(16.0, 4.0))
    return play(i, START, [(0, {}), (1, up), (3, back), (5, over), (7, {})], whirl=START["whirl"] + 360 * (1 - (1 - i / 7) ** 1.6),
                puffs=(START["puffs"][0], puff(i, 0, 7, "gland", 0.6, -0.5, 0.5, 130), puff(i, 0.3, 6.6, "near", 0.34, -0.85, 0.3, 165)))


def strike(i):
    """He gathers himself, rears as high as the vault lets him, and comes down with both forefeet: first at the hero, then on the floor."""
    c = START["crank"]
    low = dict(body=(0.2, 0.0, -0.3), pitch=-3.0, crank=c - 130, nod=-14.0, look=16.0, ears=(0.8, 0.8), lids=(0.3, 0.3), gaze=(0.3, 0.1), fan=20.0,
               jingle=-10.0,
               mane=-0.3, tail=(8.0, 0.0))
    rear = held(dict(body=(0.16, 0.0, -0.3), pitch=31.0, twist=2.0, crank=c + 20, nod=-14.0, look=20.0, gape=16.0, ears=(0.9, 0.9),
                     lids=(-0.1, -0.1), gaze=(0.4, -0.2),
                     fan=56.0, jingle=26.0, mane=0.6, tail=(-30.0, 10.0)), (-0.55, -0.8, -50.0), (-0.85, -0.42, -30.0))
    top = held({**rear, "body": (0.1, 0.0, -0.35), "pitch": 32.0, "crank": c + 50, "nod": -22.0}, (-0.8, -0.42, -34.0), (-0.95, -0.1, -10.0))
    plunge = held(dict(body=(-0.36, 0.05, -0.16), pitch=28.0, twist=-2.0, crank=c + 130, nod=-6.0, look=20.0, gape=18.0, ears=(1.0, 1.0),
                       lids=(0.02, 0.02), gaze=(0.4, 0.0),
                       fan=66.0, jingle=30.0, mane=1.0, tail=(-10.0, 0.0)), (-1.2, -0.2, 40.0), (-1.3, 0.06, 40.0))
    kick = held(dict(body=(-0.39, 0.1, -0.24), pitch=20.0, twist=-4.0, crank=c + 225, nod=2.0, look=22.0, gape=20.0, ears=(1.0, 1.0),
                     lids=(0.1, 0.1), gaze=(0.4, 0.0),
                     fan=70.0, jingle=20.0, mane=1.0, tail=(30.0, 0.0)), (-1.55, -0.5, 66.0), (-1.62, -0.2, 72.0))
    stamp = dict(body=(-0.7, 0.1, -0.3), pitch=-5.0, twist=-4.0, crank=c + 250, nod=-6.0, look=20.0, gape=6.0, ears=(0.8, 0.8), lids=(0.62, 0.62),
                 gaze=(0.4, 0.0),
                 fan=44.0, jingle=-20.0, mane=-0.6, tail=(50.0, 0.0), feet=((-1.08, 0.06, 0.0, 0.0), (-1.28, 0.06, 0.0, 0.0), STILL, STILL))
    back = dict(body=(-0.3, 0.02, -0.1), pitch=3.0, twist=-1.0, crank=c + 315, nod=4.0, look=16.0, ears=(0.3, 0.3), lids=(0.2, 0.2), fan=36.0,
                jingle=8.0, mane=0.3,
                tail=(24.0, 0.0), feet=((-0.5, 0.0, 0.3, -24.0), (-0.8, 0.02, 0.12, -14.0), STILL, STILL))
    return play(i, START, [(0, {}), (2, low), (4, rear), (5, top), (6, plunge), (7, kick), (9, stamp), (11, back), (13, {"crank": c + 360})],
                whirl=START["whirl"] + 720 * i / 13,
                puffs=(START["puffs"][0], puff(i, 2.4, 7, "near", 0.32, -0.7, 0.2, 165), puff(i, 3, 9.5, "gland", 0.46, 1.1, 0.3, 20),
                       puff(i, 8.4, 13, (STAND[0] - 1.4, -0.5, 0.2), 0.42, 0.5, 0.35, 30),
                       puff(i, 8.4, 13, (STAND[0] - 1.6, 0.3, 0.2), 0.36, -0.1, 0.4, 150)))


def fall(i):
    """The rods come off the cranks. Without them the wheels race and the governor flies out; his knees give, then his haunches, and he lies down
    like a tired horse, one foreleg before him, while the wheels turn out."""
    c = START["crank"]
    jolt = dict(body=(0.1, 0.0, -0.03), pitch=5.0, crank=c + 45, nod=24.0, look=22.0, gape=14.0, ears=(0.8, 0.8), lids=(-0.1, -0.1), gaze=(0.0, 0.3),
                jingle=20.0, mane=0.8,
                tail=(48.0, 0.0), broken=0.0)
    slack = dict(body=(0.0, 0.0, -0.12), pitch=-2.0, crank=c + 45, broken=1.0, beam=36.0, sway=20.0, nod=-8.0, look=14.0, ears=(0.3, 0.4),
                 lids=(0.2, 0.2), jingle=-10.0,
                 tail=(20.0, 0.0), mane=-0.3, feet=((-0.1, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 0.0), STILL, STILL))
    knees = ((0.02, 0.0, 0.08, -84.0), (0.1, 0.0, 0.08, -84.0))
    kneel = dict(body=(0.0, 0.0, -0.36), pitch=-22.0, twist=2.0, crank=c + 45, broken=1.0, beam=34.0, sway=-20.0, nod=30.0, look=20.0,
                 ears=(0.5, 0.5), lids=(0.1, 0.1),
                 gape=8.0, jingle=26.0, tail=(40.0, 0.0), mane=0.6, feet=(*knees, STILL, STILL))
    bounce = {**kneel, "body": (0.0, 0.0, -0.34), "pitch": -19.0, "beam": 24.0, "nod": 22.0, "sway": 12.0, "lids": (0.6, 0.6), "gape": 2.0,
              "jingle": -10.0, "mane": -0.4}
    sit = dict(body=(0.1, 0.0, -1.48), pitch=4.0, twist=3.0, crank=c + 45, broken=1.0, beam=20.0, sway=8.0, nod=20.0, look=24.0, ears=(0.6, 0.6),
               lids=(0.4, 0.4), jingle=80.0,
               tail=(10.0, 0.0), mane=0.4,
               feet=((-1.0, 0.0, 0.14, 40.0), (0.25, 0.0, 0.08, -84.0), (-0.75, 0.0, 0.06, -70.0), (-0.7, 0.0, 0.06, -70.0)))
    down = dict(body=(0.1, 0.0, -1.51), pitch=5.0, twist=4.0, crank=c + 45, broken=1.0, beam=-30.0, sway=0.0, nod=79.0, look=20.0, ears=(0.7, 0.8),
                lids=(0.62, 0.62),
                jingle=84.0, tail=(-24.0, 6.0), mane=0.0,
                feet=((-1.4, 0.0, 0.12, 74.0), (0.25, 0.0, 0.08, -84.0), (-0.75, 0.0, 0.06, -70.0), (-0.7, 0.0, 0.06, -70.0)))
    rest = {**down, "beam": -32.0, "nod": 84.0, "lids": (0.78, 0.78), "tail": (-34.0, 0.0)}
    # Free of the rods the wheels run on by their own weight, and the balls sink as they slow down
    on = c + 15 * i if i < 2 else c + 30 + 45 * 13 * (1 - (1 - (i - 2) / 13) ** 2) / 2
    t = min(max((i - 1) / 14, 0), 1)
    fan = START["fan"] + 44 * min(i / 3, 1) - (START["fan"] + 44 - 9) * max((i - 5) / 10, 0) ** 0.8
    return play(i, START, [(0, {}), (1, jolt), (3, slack), (5, kneel), (6, bounce), (9, sit), (12, down), (14, rest), (15, rest)], spin=on, fan=fan,
                whirl=START["whirl"] + 900 * (1 - (1 - t) ** 2),
                puffs=(START["puffs"][0], puff(i, 0.5, 8, "gland", 0.6, -0.4, 0.6, 130), puff(i, 2, 9, "gland", 0.46, 0.5, 0.5, 40),
                       puff(i, 8, 14, (STAND[0], -0.7, 0.2), 0.4, -0.5, 0.3, 150), puff(i, 9.5, 14.6, "near", 0.36, 0.1, 0.5, 70)))


STUFFS = {
    "green": stuff((72, 152, 96), (10, 42, 28), 1.0, 0.44),
    "green2": stuff((48, 116, 78), (8, 36, 24), 1.0, 0.46),
    "web": stuff((174, 214, 152), (18, 56, 32), 1.0, 0.2),
    "blueblack": stuff((92, 104, 150), (16, 18, 38), 1.0, 0.4),
    "lining": stuff((255, 226, 140), (110, 74, 16), 1.0, 0.0, 0.6),
    "lag": stuff((176, 84, 56), (70, 24, 14), 1.0, 0.5),
    "hoof": stuff((96, 92, 112), (22, 18, 32), 1.0, 0.5),
    "bristle": stuff((255, 240, 206), (104, 72, 44), 0.75, 0.1, 0.8),
    "bristle2": stuff((226, 192, 146), (92, 60, 36), 1.0, 0.4, 0.8),
    "white2": stuff((255, 244, 220), (92, 66, 50), 0.6, 0.2, 0.9),
    "tooth": stuff((255, 246, 214), (92, 66, 40), 0.7, 0.0, 0.8),
    "lid": stuff((100, 172, 112), (10, 42, 28), 1.0, 0.24),
    "white": stuff((255, 248, 230), (60, 46, 50), 0.8, 0.0, 1.0, True),
    "pupil": stuff((34, 26, 38), (14, 10, 18), 1.0, 0.0, 0.8),
}
FOES = {
    "dray": dict(make=dray, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(95, 72, 12), stuffs=STUFFS, **VIEW),
}
