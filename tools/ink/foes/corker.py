"""The corking machine of the brewery: a red post on black iron with a head of brass, into which a lever drives one cork after the other. The lever
has grown a bird. It is a woodpecker, green as they are here, since he is a bottle of ale with the head on a spring for a cork; the lever is his
beak, corks dipped in red wax are his crest, and he braces his tail against the post as all of them do. What he drums on is the knob of the
plunger, and what comes out on the other side of the tree flies as far as the hero. Spare corks are kept in holes in the post, as some of his
cousins keep acorns, and the basket under him is the nest.

The post stands in the origin and he hangs on its +x side. Everything that hangs on it is in its frame, `shake`. In the end he drums through his
own tree: above `BREAK` it is a piece of its own, placed by `top`.
"""

from __future__ import annotations

import math

import numpy as np

from hop import eyeball, grounded
from kit import TAU, Foe, aim, curve, frames, move, scale, stuff, turn, unit, v
from moth import bent
from steam import facing, wisp
from stevedore import loft
from still import play

VIEW = dict(yaw=30, raised=8)
SHEET = facing(**VIEW)
RIGHT, UP, NEAR = SHEET[:3, 0], SHEET[:3, 1], SHEET[:3, 2]
AHEAD = unit(v(NEAR[0], NEAR[1], 0))  # along the floor toward the viewer
NONE = 1e-4

TOP, BREAK, HALF = 4.6, 2.62, 0.25  # how high the post is, where it breaks, half of its side
HEAD = 3.42  # the corking head on it
KNOB, MUZZLE = 0.62, -1.02  # where the plunger ends on the one side, and the brass on the other
NECK = 1.98  # from the bottom of the bottle to its mouth
BEAK = 1.22
GRIPS = ((0.29, -0.2, 1.78), (0.29, 0.2, 2.02))  # the near foot and the far one
NEST = (1.42, 0.0)  # the basket
CORKS, CHIPS, WISPS = 22, 10, 4

REST = dict(
    shake=0.0,  # the post leans back
    body=(0.84, 0.0, 1.5),  # the bottom of the bottle
    lean=38.0,  # back from the post
    tilt=0.0,  # to the viewer
    roll=10.0,  # about its own length, the belly to the viewer
    neck=(0.0, 0.0),  # the head is moved on its spring: back, and up
    look=12.0,  # the head turned to the viewer
    nod=4.0,  # the beak down
    cock=0.0,  # the head on one side
    gape=2.0,
    crest=0.0,  # 1: on end
    lids=-0.12,  # 1 is shut, below 0 they are wide open
    brow=14.0,
    gaze=(0.0, 0.0),
    wings=(0.1, 0.1),  # the near one and the far one: 0 folded, 1 spread
    flap=0.0,  # and how far they are lifted
    grips=GRIPS,
    hold=1.0,  # 0: the claws are open
    brace=(0.27, 0.86),  # where the tail meets the post
    plunge=0.0,  # how far the plunger is in
    cork=0.0,  # how far the cork has come out of the brass
    top=((0.0, 0.0, BREAK), 0.0, 0.0),  # the upper piece of the post: its foot, how far it has fallen over, and turned about its length
    bottle=0.0,  # the bottle on the floor rocks
    corks=((0.0, 0.0, 0.0, 0.0, 0.0),) * CORKS,  # where, how large, and how far turned
    chips=((0.0, 0.0, 0.0, 0.0, 0.0),) * CHIPS,
    wisps=((0.0, 0.0, 0.0, 0.0, 0.0),) * WISPS,
)


def on_sheet(right, up, near=0.0):
    return RIGHT * right + UP * up + NEAR * near


def spot(m, *q):
    return (m @ v(*q, 1))[:3]


# ---------------------------------------------------------------------------------------------------------------------
# Corks
# ---------------------------------------------------------------------------------------------------------------------
def cork(f, r=0.1, long=0.28, wax=False):
    """Upright on the origin, a little wider above; the best are dipped in red wax."""
    f.lathe("cork", [(0.02, 0.0), (r * 0.8, 0.0), (r * 0.9, long * 0.08), (r, long * 0.92), (r * 0.9, long), (0.02, long)], 14)
    if wax:
        f.lathe("wax", [(r * 0.96, long * 0.5), (r * 1.14, long * 0.44), (r * 1.18, long * 0.6), (r * 1.14, long * 1.02), (r * 0.7, long * 1.1),
                        (0.02, long * 1.11)], 14)


# ---------------------------------------------------------------------------------------------------------------------
# The tree
# ---------------------------------------------------------------------------------------------------------------------
def ragged():
    """The edge along which the post breaks: points around it, and how far each is above or below."""
    rng = np.random.default_rng(6)
    c, n, out = 0.05, 8, []
    for (x0, y0), (x1, y1) in (((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)), ((-1, -1), (1, -1))):
        for k in range(n):
            q = k / n
            x, y = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
            # Edges are cut off a little
            far = max(abs(x) + abs(y) - (2 - c / HALF), 0) / 2
            out.append((HALF * (x - math.copysign(far, x) * (abs(x) > 0.01)), HALF * (y - math.copysign(far, y) * (abs(y) > 0.01)),
                        (0.13 if k % 2 else -0.09) * rng.uniform(0.5, 1.2) + 0.1 * x))
    return np.array(out)


EDGE = ragged()


def timber(f, z0, z1, broken):
    """A length of the post; `broken` is -1 if its lower end is the splintered one, 1 for the upper."""
    flat = EDGE[:, :2]
    ring = lambda z, k=1.0, jag=0.0: np.column_stack([flat * k, z + EDGE[:, 2] * jag])
    if broken > 0:
        walls = [ring(z0), ring((z0 + z1) / 2), ring(z1, 1.0, 1.0)]
        inner = [ring(z1, 1.0, 1.0), ring(z1 - 0.02, 0.8, 1.3), ring(z1 - 0.05, 0.45, 1.6), ring(z1 - 0.05, 0.1, 0.4)]
    else:
        walls = [ring(z0, 1.0, 1.0), ring((z0 + z1) / 2), ring(z1)]
        inner = [ring(z0 + 0.05, 0.1, 0.4), ring(z0 + 0.05, 0.45, 0.6), ring(z0 + 0.02, 0.8, 0.8), ring(z0, 1.0, 1.0)]
    n = len(flat)
    pts = np.vstack(walls)
    tri = [t for i in range(2) for j in range(n) for a, b in ((i * n + j, i * n + (j + 1) % n),) for t in ((a, b, a + n), (b, b + n, a + n))]
    f.add("frame", pts, tri, grain=(0, 0, 1))
    # Nobody sees the splinters before it breaks, so the light looks for them as if they stood in the open
    with f.passing(np.eye(4), lit=move(0, 0, 60) @ f.at):
        loft(f, "split", inner, ends=(broken < 0, broken > 0))


def band(f, z, high=0.14):
    f.block("iron", (2 * HALF + 0.07, 2 * HALF + 0.07, high), (0, 0, z), 0.02)
    for x in (-0.15, 0.15):
        f.rivets("steel", [(x, -HALF - 0.035, z)], 0.035, (0, -1, 0))
        f.rivets("steel", [(-HALF - 0.035, x, z)], 0.035, (-1, 0, 0))


def store(f, spots):
    """Corks in holes in the post."""
    for side, u, z in spots:
        at, way = ((u, -HALF, z), (0, -1, 0)) if side else ((-HALF, u, z), (-1, 0, 0))
        with f.frame(aim(at, way)):
            f.lathe("hole", [(0.02, 0.004), (0.115, 0.004)][::-1], 16)
            with f.frame(move(0, 0, -0.14)):
                cork(f, 0.085, 0.27)


def foot(f):
    """The lower half: four cast feet, a shoe, and the timber."""
    for a in (12, 102, 192, 282):
        with f.frame(turn("z", a)):
            f.tube("iron", curve([(0.2, 0, 0.62), (0.42, 0, 0.4), (0.7, 0, 0.17), (0.98, 0, 0.09)], 16), [0.13, 0.11, 0.09, 0.1], 12, flat=0.7,
                   up=(0, 0, 1))
            with f.frame(move(1.0, 0, 0)):
                f.lathe("iron", [(0.02, 0.0), (0.15, 0.0), (0.16, 0.06), (0.1, 0.14), (0.02, 0.17)], 16)
    f.block("iron", (0.66, 0.66, 0.42), (0, 0, 0.5), 0.05, taper=(0.9, 0.9))
    f.block("brass", (0.7, 0.7, 0.07), (0, 0, 0.72), 0.02)
    timber(f, 0.4, BREAK, 1)
    band(f, 1.32)
    store(f, ((1, 0.05, 1.06), (0, 0.02, 1.66), (1, -0.08, 1.62), (1, 0.08, 2.04), (0, -0.06, 1.02), (0, 0.05, 2.16)))


def crown(f, p):
    """The upper half with the corking head; the origin is where it breaks."""
    timber(f, 0.0, TOP - BREAK, -1)
    h = HEAD - BREAK
    band(f, TOP - BREAK - 0.08, 0.2)
    f.block("iron", (0.66, 0.66, 0.1), (0, 0, TOP - BREAK + 0.05), 0.03)
    f.lathe("brass", [(0.2, TOP - BREAK + 0.1), (0.12, TOP - BREAK + 0.16), (0.17, TOP - BREAK + 0.26), (0.12, TOP - BREAK + 0.38),
                      (0.02, TOP - BREAK + 0.42)], 20)
    store(f, ((0, 0.04, 0.26), (1, -0.04, 0.24), (1, 0.06, 1.4)))
    f.block("iron", (0.62, 0.62, 0.5), (0, 0, h), 0.06)
    # The brass goes through the post along x: a sleeve for the plunger, then a cone that squeezes the cork, and the muzzle
    with f.frame(move(0, 0, h), turn("y", -90)):
        f.lathe("brass", [(0.1, -0.5), (0.2, -0.5), (0.22, -0.46), (0.22, -0.36), (0.17, -0.33), (0.17, -0.2)], 24)
        f.lathe("brass", [(0.2, 0.28), (0.36, 0.3), (0.38, 0.36), (0.36, 0.42), (0.31, 0.46), (0.19, 0.78), (0.18, 0.86), (0.25, 0.9), (0.26, 0.98),
                          (0.22, 1.02), (0.13, 1.02)], 28)
        f.lathe("hole", [(0.14, 1.0), (0.02, 1.0)], 16)
        with f.frame(move(0, 0, -KNOB + p["plunge"])):
            f.lathe("steel", [(0.075, 0.0), (0.075, 0.5)], 12)
            f.lathe("knob", [(0.02, -0.06), (0.14, -0.05), (0.19, 0.0), (0.19, 0.06), (0.13, 0.12), (0.075, 0.13)], 18)
        with f.frame(move(0, 0, 0.8 + p["cork"])):
            cork(f, 0.125, 0.36, True)
    # Corks wait in a brass chute above the cone
    with f.frame(move(-0.42, 0, h + 0.34)):
        for y in (-0.15, 0.15):
            f.block("brass", (0.34, 0.035, 0.86), (0, y, 0.4), 0.01)
        f.block("brass", (0.035, 0.32, 0.86), (0.16, 0, 0.4), 0.01)
        f.block("iron", (0.4, 0.38, 0.06), (0, 0, 0.08), 0.02)
        for k in range(4):
            with f.frame(move(-0.02, 0.13, 0.2 + 0.2 * k), turn("x", 90)):
                cork(f, 0.092, 0.26, k % 2 == 1)


def sprig(f):
    """It has not quite forgotten what it was."""
    at = v(0.02, -HALF, TOP - BREAK - 0.34)
    way = curve([at, at + v(0.1, -0.2, 0.12), at + v(0.2, -0.3, 0.4)], 10)
    f.tube("twig", way, [0.035, 0.028, 0.015], 7)
    for i, a, size in ((4, -50, 0.26), (9, 10, 0.36), (6, 60, 0.28)):
        m = np.eye(4)
        d = turn(NEAR, -a)[:3, :3] @ UP
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross(d, NEAR), d, NEAR, way[i]
        with f.frame(m):
            f.plate("leaf", [(0, 0), (0.16 * size, 0.18 * size), (0.34 * size, 0.3 * size), (0.26 * size, 0.46 * size), (0.36 * size, 0.62 * size),
                             (0.2 * size, 0.78 * size),
                             (0, size), (-0.2 * size, 0.78 * size), (-0.36 * size, 0.62 * size), (-0.26 * size, 0.46 * size),
                             (-0.34 * size, 0.3 * size), (-0.16 * size, 0.18 * size)], 0.02)


# ---------------------------------------------------------------------------------------------------------------------
# The bottle
# ---------------------------------------------------------------------------------------------------------------------
GLASS = [(0.05, 0.1), (0.3, 0.03), (0.42, 0.0), (0.5, 0.03), (0.54, 0.1), (0.55, 0.2), (0.55, 1.0), (0.53, 1.13), (0.46, 1.27), (0.35, 1.4),
         (0.26, 1.52), (0.215, 1.66), (0.2, 1.8),
         (0.2, 1.84), (0.26, 1.85), (0.27, 1.9), (0.25, 1.96), (0.12, 1.98)]


def curved(r, mid):
    """From a flat label to the side of the bottle, its middle `mid` degrees around."""
    def put(q):
        q = np.asarray(q, float)
        a = math.radians(mid) + q[:, 0] / r
        return np.column_stack([np.cos(a) * r, np.sin(a) * r, q[:, 1]])
    return put


ALE = ([[(0, 0), (0.26, 1), (0.36, 1), (0.62, 0)], [(0.12, 0.33), (0.5, 0.33)]], [[(0.06, 1), (0.06, 0), (0.46, 0)]],
       [[(0.46, 1), (0.06, 1), (0.06, 0), (0.46, 0)], [(0.06, 0.52), (0.38, 0.52)]])


def flagon(f):
    """A bottle of ale, with its label on the belly."""
    f.lathe("bottle", GLASS, 40)
    f.lathe("foil", [(0.225, 1.58), (0.25, 1.6), (0.225, 1.78), (0.212, 1.8)], 28)
    mid = 226
    f.lathe("label", [(0.557, 0.26), (0.557, 0.98)], 30, arc=(mid - 62, mid + 62))
    for z in (0.32, 0.92):
        f.lathe("wax", [(0.561, z - 0.022), (0.561, z + 0.022)], 30, arc=(mid - 58, mid + 58))
    high, x = 0.4, -0.38
    with f.named("print"):
        put = curved(0.563, mid)
        for lines, wide in zip(ALE, (0.62, 0.5, 0.5)):
            for line in lines:
                for a, b in zip(line, line[1:]):
                    a, b = v(x + a[0] * high, 0.42 + a[1] * high), v(x + b[0] * high, 0.42 + b[1] * high)
                    d = (b - a) / np.linalg.norm(b - a) * 0.04
                    s = v(-d[1], d[0])
                    q = [a - d * 0.9 + (b - a + d * 1.8) * t + s * e for e in (-1, 1) for t in np.linspace(0, 1, 5)]
                    f.add("ink", put(q), [t for i in range(4) for t in ((i, i + 1, i + 5), (i + 1, i + 6, i + 5))])
            x += (wide + 0.17) * high
    # The light that runs down every bottle
    for a, w, z0, z1 in ((196, 5, 1.02, 1.22), (268, 3.5, 0.1, 0.24)):
        f.lathe("glint", [(0.556, z0), (0.556 if z1 < 1.1 else 0.51, z1)], 4, arc=(a - w, a + w))


def feather(f, mat, long, wide, bars=()):
    """A slip of iron from the origin along x, with white bars; it is seen from both sides."""
    t = 0.028
    f.plate(mat, [(0, -wide * 0.3), (long * 0.3, -wide * 0.5), (long * 0.82, -wide * 0.5), (long * 0.96, -wide * 0.26), (long, 0),
                  (long * 0.96, wide * 0.26), (long * 0.82, wide * 0.5),
                  (long * 0.3, wide * 0.5), (0, wide * 0.3)], t)
    for x in bars:
        f.plate("bar", [(long * x, -wide * 0.5), (long * x + 0.09, -wide * 0.5), (long * x + 0.09, wide * 0.5), (long * x, wide * 0.5)], t + 0.022)


def wing(f, side, spread, flap):
    """Seven feathers on a pin at the shoulder, like a fan."""
    with f.frame(move(0.06, side * 0.53, 1.12), turn("x", 90 + side * (6 + 24 * spread) - side * 30 * flap)):
        near = -side
        for k in range(7):
            a = -112 + k * (7 + 15 * spread) + 70 * spread + 40 * flap
            with f.frame(turn("z", a), move(0, 0, near * (0.03 + 0.03 * (6 - k)))):
                feather(f, "iron", 1.22 - 0.07 * k, 0.24, (0.4, 0.62, 0.82))
        for k in range(4):
            a = -104 + k * (10 + 18 * spread) + 66 * spread + 40 * flap
            with f.frame(turn("z", a), move(0, 0, near * (0.27 + 0.02 * (3 - k)))):
                feather(f, "steel", 0.56, 0.27)
        with f.frame(move(0, 0, near * 0.32)):
            f.lathe("brass", [(0.02, -0.06), (0.2, -0.06), (0.22, 0.0), (0.2, 0.05), (0.08, 0.09), (0.02, 0.09)], 20)


def tail(f, p, body):
    """Three flat springs that press against the post."""
    root = spot(body, -0.12, 0, 0.12)
    down = -body[:3, 2]
    end = v(p["brace"][0], 0, p["brace"][1])
    if p["hold"] < 1:
        # Nothing to brace against any more: they stand off behind him
        end = end * p["hold"] + spot(body, 0.1, 0, -0.75) * (1 - p["hold"])
        end[2] = max(end[2], 0.12)
    for k, y in ((-1, -0.17), (1, 0.17), (0, 0.0)):
        side = body[:3, 1]
        a, b = root + side * y, end + side * y * 1.5 + v(0, 0, 0.1 * abs(k))
        mid = (a + b) / 2 + down * 0.1 + v(0.1, 0, -0.04)
        way = curve([a - down * 0.1, a + down * 0.2, mid, b], 18)
        f.ribbon("iron", way, [0.2, 0.24, 0.26, 0.2, 0.1], 0.035, side=side)
        for q in (0.55, 0.78):
            f.ribbon("bar", way, [0.2, 0.24, 0.26, 0.2, 0.1], 0.06, side=side, span=(q, q + 0.09))


def legs(f, p, body):
    for (x, y, z), side in zip(p["grips"], (-1, 1)):
        hip = spot(body, -0.3, side * 0.3, 0.34)
        grip = v(x, y, z)
        knee, grip = bent(hip, grip, 0.42, 0.46, (0.2, 0, -1))
        f.rod("steel", hip, knee, 0.075, 0.06, 12)
        f.rod("steel", knee, grip, 0.06, 0.055, 12)
        f.ball("brass", knee, 0.095, 14)
        f.ball("brass", hip, 0.13, 16)
        # Two toes up and two down, as only those have who climb
        for up in (1, -1):
            for s in (-1, 1):
                a = math.radians(24 * s)
                d = v(0, math.sin(a), up * math.cos(a))
                out = v(0.1 + 0.2 * (1 - p["hold"]), 0, 0)
                f.tube("steel", curve([grip + v(0.02, 0, 0), grip + d * 0.16 + out, grip + d * 0.3 + out * 0.6,
                                       grip + d * 0.36 + v(-0.07 + 0.2 * (1 - p["hold"]), 0, 0)], 12),
                       [0.05, 0.05, 0.04, 0.008], 8)


# ---------------------------------------------------------------------------------------------------------------------
# The head
# ---------------------------------------------------------------------------------------------------------------------
def skull(p, body):
    """The frame of the head, the beak along -x, and where the bottle ends. It keeps level, whatever the bottle does."""
    mouth = spot(body, 0, 0, NECK)
    back, up = p["neck"]
    at = mouth + body[:3, 2] * 0.42 + v(back, 0, up + 0.12)
    return move(*at) @ turn("z", p["look"]) @ turn("y", -p["nod"]) @ turn("x", p["cock"]), mouth


def spring(f, a, d, b, e):
    """The spring between the mouth of the bottle and the head."""
    way = curve([a, a + d * 0.12, b - e * 0.1, b], 60)
    fr = frames(way, (0, 1, 0))
    q = np.linspace(0, 1, 60) * 4 * TAU
    f.tube("steel", [m[:3, 3] + (m[:3, 0] * math.cos(w) + m[:3, 1] * math.sin(w)) * 0.17 for m, w in zip(fr, q)], 0.04, 8)


def lever(f, p):
    """The head of the bird, and the lever that is his beak in front and has its handle behind."""
    f.ball("brass", (0.02, 0, 0), (0.47, 0.37, 0.42), 30)
    with f.frame(move(0.1, 0, -0.3), turn("y", 20)):
        f.lathe("iron", [(0.05, -0.17), (0.25, -0.16), (0.27, -0.06), (0.24, 0.02), (0.1, 0.06)], 22)
    # The collar that holds the beak
    with f.frame(move(-0.34, 0, -0.02), turn("y", -90)):
        f.lathe("iron", [(0.1, -0.08), (0.31, -0.08), (0.32, 0.0), (0.27, 0.08), (0.1, 0.1)], 24)
        f.rivets("steel", [(0.27 * math.cos(a), 0.27 * math.sin(a), 0.07) for a in np.radians([30, 90, 150, 210, 270, 330])], 0.03)
    for s, long, open_ in ((1, BEAK, 0.0), (-1, BEAK * 0.86, p["gape"])):
        with f.frame(move(-0.36, 0, -0.02 + 0.015 * s), turn("y", open_ * -1.0)):
            # A chisel: four sides that run out into a blade
            x = np.array([0.0, 0.25, 0.6, 0.93, 1.0]) * -long
            high, deep = np.array([0.15, 0.14, 0.1, 0.055, 0.02]), np.array([0.2, 0.17, 0.11, 0.07, 0.065])
            pts = [q for i in range(5) for q in ((x[i], -deep[i], -0.0), (x[i], deep[i], 0.0), (x[i], deep[i] * 0.45, s * high[i]),
                                                 (x[i], -deep[i] * 0.45, s * high[i]))]
            tri = []
            for i in range(4):
                for j in range(4):
                    a, b = i * 4 + j, i * 4 + (j + 1) % 4
                    tri += [(a, b, a + 4), (b, b + 4, a + 4)] if s < 0 else [(a, a + 4, b), (b, a + 4, b + 4)]
            tri += [(16, 17, 18), (16, 18, 19)] if s < 0 else [(16, 18, 17), (16, 19, 18)]
            f.add("beak" if s > 0 else "beak2", pts, tri, grain=(1, 0, 0))
    with f.frame(move(-0.62, 0, 0.06)):
        f.block("iron", (0.1, 0.36, 0.24), (0, 0, 0), 0.02)
    # Behind: the bar of the lever and its grip
    way = curve([(0.36, 0, 0.0), (0.47, 0, 0.08), (0.5, 0, 0.24)], 12)
    f.tube("iron", way, [0.09, 0.07, 0.06], 12)
    d = unit(way[-1] - way[-2])
    with f.frame(aim(way[-1], d)):
        f.lathe("grip", [(0.02, -0.04), (0.09, -0.02), (0.11, 0.1), (0.08, 0.26), (0.115, 0.42), (0.08, 0.52), (0.02, 0.54)], 18)


def comb(f, p):
    """Corks in three rows on his head, the best in the middle, and all of them on end when he is cross."""
    up = p["crest"]
    for row, count in ((-1, 5), (1, 5), (0, 7)):
        for k in range(count):
            q = k / (count - 1)
            a = 128 - (104 - 14 * abs(row)) * q
            w = math.radians(a)
            at = v(math.cos(w) * 0.42 + 0.02, 0.0, math.sin(w) * 0.37) + v(0, 0.17 * row, -0.05 * abs(row))
            way = math.radians(a - (30 - 26 * up) * (1 - 0.4 * q) - 6)
            with f.frame(aim(at, (math.cos(way), 0.4 * row, math.sin(way)), up=(0, 1, 0))):
                long = (0.36 + 0.24 * math.sin(math.pi * (0.2 + 0.7 * q))) * (1 if row == 0 else 0.72)
                cork(f, 0.105 if row == 0 else 0.09, long, True)


def face(f, p):
    for s in (-1, 1):
        # z out of the head, to the side and somewhat ahead, y up
        out = unit(v(-0.62, s * 0.9, 0.1))
        m = np.eye(4)
        m[:3, 2] = out
        m[:3, 1] = unit(v(0, 0, 1) - out * out[2])
        m[:3, 0] = np.cross(m[:3, 1], out)
        m[:3, 3] = v(-0.16, s * 0.22, 0.09)
        with f.frame(m):
            eyeball(f, 0.27, (p["gaze"][0] - 16 * s, p["gaze"][1]), p["lids"], s)
            with f.frame(move(0, 0, 0.06)):
                f.ring("iron", 0.3, 0.05, segs=30, thin=8)
            with f.frame(move(0, 0.27, 0.2), turn("z", s * p["brow"])):
                f.block("iron", (0.5, 0.1, 0.12), bevel=0.03)


# ---------------------------------------------------------------------------------------------------------------------
# The nest, and what stands about
# ---------------------------------------------------------------------------------------------------------------------
def basket(f):
    """Wicker, full of corks."""
    with f.frame(move(*NEST, 0)):
        n, high = 90, 0.78
        a = np.linspace(0, TAU, n + 1)
        wide = lambda z: 0.66 + 0.24 * (z / high) ** 0.8
        for k in range(8):
            z = 0.05 + (high - 0.1) * k / 7
            r = wide(z) + 0.035 * np.cos(a * 11 + math.pi * k)
            f.tube("wicker" if k % 2 else "wicker2", np.stack([np.cos(a) * r, np.sin(a) * r, a * 0 + z], 1), 0.056, 7, up=(0, 0, 1), caps=False)
        f.lathe("hole", [(0.05, 0.03), (0.62, 0.03), (0.84, high - 0.06)], 30)
        with f.frame(move(0, 0, high)):
            for q in (0.0, math.pi):
                r = wide(high) + 0.02 + 0.04 * np.cos(a * 14 + q)
                f.tube("wicker", np.stack([np.cos(a) * r, np.sin(a) * r, 0.035 * np.sin(a * 14 + q)], 1), 0.055, 7, up=(0, 0, 1), caps=False)
        rng = np.random.default_rng(5)
        f.lathe("cork2", [(0.8, high - 0.2), (0.5, high - 0.1), (0.05, high - 0.06)], 24)
        for k in range(24):
            q = math.sqrt((k + 0.5) / 24) * 0.66
            b = k * 2.4
            with f.frame(move(math.cos(b) * q, math.sin(b) * q, high - 0.1 + 0.1 * (1 - q)), turn("z", rng.uniform(0, 360)),
                         turn("y", rng.uniform(40, 110)), move(0, 0, -0.14)):
                cork(f, 0.105, 0.3, k % 3 == 0)


def spare(f, p):
    """The next bottle waits on the floor."""
    at = RIGHT * -1.42 + AHEAD * 0.1
    with f.frame(move(at[0], at[1], 0.28 * math.sin(math.radians(abs(p["bottle"])))), turn(AHEAD, p["bottle"]), scale(0.56, 0.56, 0.62)):
        f.lathe("bottle", GLASS, 28)
        f.lathe("label", [(0.557, 0.3), (0.557, 0.86)], 20, arc=(180, 300))
        f.lathe("glint", [(0.556, 1.0), (0.52, 1.18)], 4, arc=(192, 204))
        with f.frame(move(0, 0, 1.9)):
            cork(f, 0.2, 0.34, True)


# ---------------------------------------------------------------------------------------------------------------------
# All of it
# ---------------------------------------------------------------------------------------------------------------------
def body_at(p):
    return move(*p["body"]) @ turn("y", p["lean"]) @ turn("x", p["tilt"]) @ turn("z", p["roll"])


def tip_of(p):
    """Where the point of the beak is, in the frame of the post."""
    return spot(skull(p, body_at(p))[0], -0.36 - BEAK, 0, 0.05)


def woodpecker(**change):
    p = {**REST, **change}
    f = Foe()
    basket(f)
    spare(f, p)
    with f.frame(turn("y", p["shake"])):
        foot(f)
        (x, y, z), over, spin = p["top"]
        with f.shaped(grounded), f.frame(move(x, y, z), turn("y", -over), turn("z", spin)):
            crown(f, p)
            sprig(f)
        body = body_at(p)
        tail(f, p, body)
        legs(f, p, body)
        head, mouth = skull(p, body)
        with f.frame(body):
            flagon(f)
            for side, spread in zip((-1, 1), p["wings"]):
                wing(f, side, spread, p["flap"])
        spring(f, mouth, body[:3, 2], spot(head, 0.12, 0, -0.44), unit(head[:3, 2]))
        with f.frame(head):
            lever(f, p)
            comb(f, p)
            face(f, p)
    for i, (x, y, z, size, a) in enumerate(p["corks"]):
        with f.passing(move(x, y, z), turn("z", 40 * i), turn("x", a), scale(max(size, NONE)), move(0, 0, -0.15)):
            cork(f, 0.105, 0.3, i % 3 == 0)
    for i, (x, y, z, size, a) in enumerate(p["chips"]):
        with f.passing(move(x, y, z), turn("z", 70 * i + a), turn("x", a), scale(max(size, NONE))):
            f.block("split", (0.07, 0.3, 0.05), taper=(0.4, 0.4))
    for i, (x, y, z, size, age) in enumerate(p["wisps"]):
        wisp(f, SHEET, (x, y, z), size, age, seed=i + 5, lean=170)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How he moves
# ---------------------------------------------------------------------------------------------------------------------
def pecks(lean, x, z, body=REST["body"], **more):
    """The pose in which the point of the beak is at x and z: the head goes down as far as it takes, and the body closer."""
    p = {**REST, "lean": lean, "body": body, "look": 0.0, **more}
    for _ in range(12):
        far = tip_of(p) - v(x, 0, z)
        p["nod"] = p["nod"] + math.degrees(far[2] / (0.36 + BEAK)) * 0.9
        p["body"] = (p["body"][0] - far[0], p["body"][1], p["body"][2])
    return {k: p[k] for k in ("lean", "body", "look", "nod", *more)}


def drives(lean, plunge, **more):
    """The beak on the knob, and the plunger as far in as that."""
    return pecks(lean, KNOB + 0.06 - plunge, HEAD, plunge=plunge, cork=plunge * 0.7, **more)


def act(i, poses, start=REST, **fixed):
    return {**start, **play(i, start, poses, **fixed)}


def flying(some, n):
    return tuple(some.get(k, (0.0,) * 5) for k in range(n))


def idle(i):
    """He takes aim, tap, tap; and looks round whether anybody has heard."""
    aim_ = dict(lean=45.0, nod=1.0, look=2.0, lids=0.42, brow=22.0, crest=0.15)
    away = dict(lean=41.0, nod=6.0, look=4.0, lids=0.3, brow=20.0, neck=(0.05, -0.03))
    round_ = dict(lean=39.0, look=44.0, nod=-3.0, cock=-9.0, lids=-0.3, brow=2.0, crest=0.45, gaze=(-4.0, 0.0), roll=14.0)
    pose = act(i, [(0, {}), (3, aim_), (5, drives(30.0, 0.16, lids=0.4, brow=22.0)), (7, away), (9, drives(31.0, 0.13, lids=0.4, brow=20.0)),
                   (11, away),
                   (14, round_), (18, {**round_, "look": 40.0, "cock": 8.0}), (21, dict(look=16.0, crest=0.1)), (24, {})])
    pose["lids"] = max(pose["lids"], {16: 0.6, 17: 1.0, 18: 0.5}.get(i, -1.0))
    return pose


def bounce(i, table):
    """Corks: a place in the row, when it sets off, how long it flies, from where, to where and how high, and what is left of it at the end."""
    out = {}
    for k, start, life, a, b, high, size, stays in table:
        t = (i - start) / life
        if t <= 0 or (t >= 1 and not stays):
            continue
        q = min(t, 1.0)
        at = np.array(a) + (np.array(b) - np.array(a)) * q + v(0, 0, high * 4 * q * (1 - q))
        # Cork jumps up again
        u = min(max((t - 1) * life / 2.4, 0.0), 1.0)
        at[2] += 0.3 * high * 4 * u * (1 - u)
        out[k] = (*at.tolist(), size, 80.0 + 47 * k + 400 * (1 - q) + 120 * (1 - u))
    return out


def hit(i):
    """He is knocked back as far as his claws let him, and some of the store jumps out of the nest."""
    struck = dict(shake=1.5, body=(0.64, 0.0, 1.46), lean=43.0, nod=-26.0, look=-14.0, cock=14.0, neck=(0.02, -0.12), gape=24.0, crest=1.0, lids=1.0,
                  brow=-6.0, wings=(0.5, 0.5), flap=0.3)
    reel = {**struck, "shake": 1.5, "lean": 47.0, "nod": -8.0, "look": 20.0, "cock": -16.0, "neck": (0.0, 0.1), "wings": (0.95, 0.9), "flap": 0.7,
            "lids": -0.4, "gape": 14.0}
    back = dict(shake=-1.0, lean=35.0, nod=12.0, look=8.0, crest=0.5, brow=24.0, lids=0.25, wings=(0.2, 0.2), neck=(-0.05, 0.03))
    pose = act(i, [(0, {}), (1, struck), (3, reel), (5, back), (7, {})])
    x, y = NEST
    pose["corks"] = flying(bounce(i, [(k, 0.5 + 0.2 * (k % 2), 4.6 + 0.4 * (k % 3), (x - 0.3 + 0.15 * k, y - 0.2, 0.7),
                                       (x - 0.4 + 0.17 * k, y - 0.35 + 0.1 * (k % 3), 0.75),
                                       1.0 + 0.35 * ((k * 2) % 5) / 4, 1.0, False) for k in range(5)]), CORKS)
    return pose


SHOT = {6: 0.12, 7: 1.2, 8: -0.6, 9: -0.6, 10: -0.45, 11: -0.25, 12: -0.08}


def strike(i):
    """He leans right back, and drives it home. The cork is at the hero before anybody hears the pop, and comes back to the nest by itself."""
    cocked = dict(lean=47.0, nod=-3.0, look=6.0, lids=0.35, brow=24.0, crest=0.5, wings=(0.2, 0.2))
    far = dict(lean=57.0, nod=-24.0, look=4.0, lids=0.1, brow=28.0, crest=1.0, wings=(0.6, 0.6), flap=0.4, shake=1.0, body=(0.66, 0.0, 1.42),
               neck=(-0.06, -0.05), gape=0.0)
    down = dict(lean=40.0, nod=2.0, look=0.0, lids=0.1, brow=30.0, crest=0.6, wings=(0.9, 0.9), flap=0.8, gape=0.0)
    home = drives(20.0, 0.42, lids=-0.1, brow=30.0, crest=0.2, wings=(1.0, 1.0), flap=0.5, shake=-2.5, gape=0.0)
    stay = drives(21.0, 0.42, lids=0.5, brow=26.0, crest=-0.2, wings=(0.8, 0.8), flap=0.2, shake=1.2, gape=0.0)
    proud = dict(lean=44.0, nod=-12.0, look=26.0, lids=0.2, crest=0.8, wings=(0.3, 0.3), gape=16.0, neck=(0.04, 0.05), plunge=0.1)
    pose = act(i, [(0, {}), (2, cocked), (5, far), (6, down), (7, home), (8, stay), (10, proud), (12, dict(lean=38.0, look=16.0, crest=0.2)),
                   (13, {})])
    pose["cork"] = SHOT.get(i, pose["cork"] if i < 6 else 0.0)
    a, b = on_sheet(-2.62, HEAD - 0.1, 1.0), v(NEST[0] - 0.1, -0.3, 0.8)
    pose["corks"] = flying(bounce(i, [(0, 7.1, 5.3, a, b, 1.35, 1.2, False)]), CORKS)
    shown = lambda at, size, start, life: (*on_sheet(*at).tolist(), size, (i - start) / life) if 0 < i - start < life else (0.0,) * 5
    pose["wisps"] = (shown((-1.25, HEAD + 0.05, 0.9), 0.5, 6.5, 4.6), shown((-1.6, HEAD - 0.12, 1.0), 0.42, 6.6, 4.2),
                     shown((-1.1, HEAD + 0.35, 0.8), 0.34, 7.0, 4.6), (0.0,) * 5)
    return pose


def toppled(i):
    """The upper half of the tree goes over the edge at the left, slowly at first, and comes to lie across its own foot."""
    a = {7: 5.0, 8: 20.0, 9: 52.0, 10: 97.0, 11: 92.0, 12: 97.0}.get(i, 0.0 if i < 7 else 96.0)
    q = {8: 0.0, 9: 0.35, 10: 1.0}.get(i, 0.0 if i < 8 else 1.0)
    w = math.radians(a)
    on = v(-HALF + HALF * math.cos(w), 0, BREAK + HALF * math.sin(w))
    return tuple((on + (v(-0.1, -0.28, 0.65) - on) * q).tolist()), a, 75.0 * q


def litter():
    """Where the corks of the nest go when somebody sits down in it."""
    rng = np.random.default_rng(9)
    x, y = NEST
    out = []
    for k in range(CORKS - 1):
        to = RIGHT * (-1.9 + 4.1 * ((k * 0.618) % 1)) + AHEAD * rng.uniform(-0.35, 0.75)
        out.append((k + 1, 9.7 + 0.35 * (k % 3), rng.uniform(2.6, 3.6), (x + rng.uniform(-0.4, 0.4), y - 0.4, 0.8), (to[0], to[1], 0.12),
                    rng.uniform(0.9, 2.0), rng.uniform(1.0, 1.2), True))
    return out


LITTER = litter()


def fall(i):
    """In his rage he drums as fast as he can, and not on the knob: on the tree. It comes down on the one side and he on the other, into the nest."""
    low = (REST["body"][0], 0.0, 1.22)
    peck = lambda lean, **more: pecks(lean, HALF + 0.02, BREAK + 0.02, low, lids=0.3, brow=34.0, crest=1.0, gape=0.0, wings=(0.35, 0.35), **more)
    back = dict(body=low, lean=34.0, nod=18.0, look=2.0, lids=0.15, brow=34.0, crest=1.0, wings=(0.5, 0.5), flap=0.2, gape=6.0)
    oh = dict(body=low, lean=30.0, nod=-14.0, look=24.0, lids=-0.45, brow=-16.0, crest=0.8, gape=10.0, wings=(0.4, 0.4))
    slip = {**oh, "body": (0.98, 0.0, 1.1), "lean": 22.0, "nod": -26.0, "gape": 24.0, "wings": (1.0, 1.0), "flap": 1.0, "hold": 0.0, "crest": 1.0,
            "grips": ((0.5, -0.24, 1.55), (0.5, 0.24, 1.7))}
    plump = {**slip, "body": (1.42, 0.0, 0.34), "lean": 12.0, "tilt": 8.0, "nod": 24.0, "neck": (0.0, -0.18), "gape": 8.0, "lids": 0.6,
             "wings": (0.9, 0.9), "flap": 0.6, "grips": ((0.72, -0.34, 1.1), (0.72, 0.3, 1.2))}
    jump = {**plump, "body": (1.42, 0.0, 0.46), "neck": (0.02, 0.12), "nod": -4.0, "look": 40.0, "cock": -14.0, "lids": -0.2, "flap": 0.1,
            "wings": (0.7, 0.7)}
    sunk = {**plump, "body": (1.42, 0.0, 0.34), "lean": 20.0, "tilt": 24.0, "nod": 48.0, "look": 30.0, "cock": 16.0, "neck": (-0.05, -0.12),
            "lids": 1.0, "brow": -20.0,
            "crest": -0.5, "gape": 9.0, "wings": (0.5, 0.45), "flap": -0.3, "grips": ((0.6, -0.4, 1.02), (0.62, 0.26, 1.2))}
    pose = act(i, [(0, {}), (1, back), (2, peck(20.0)), (3, back), (4, peck(20.0)), (5, back), (6, peck(18.0)), (7, oh), (8, slip), (10, plump),
                   (12, jump), (14, sunk), (15, sunk)])
    pose["top"] = toppled(i)
    pose["bottle"] = {10: 13.0, 11: -10.0, 12: 7.0, 13: -4.0, 14: 1.5}.get(i, 0.0)
    x, y = NEST
    pose["corks"] = flying(bounce(i, [*LITTER, (0, 9.8, 4.4, (x, y - 0.3, 0.9), (x - 0.2, y - 0.75, 1.0), 2.6, 1.15, True)]), CORKS)
    chips = {}
    for k in range(CHIPS):
        start = (1.6, 3.6, 5.6)[k % 3]
        t = (i - start) / 4.2
        if 0 < t < 1:
            a = math.radians(200 - 34 * k)
            at = v(0.28, -0.2, BREAK) + on_sheet(math.cos(a) * 1.1 * t + 0.2 * (k % 2), abs(math.sin(a)) * 1.6 * t - 2.6 * t * t, 0.6 * t)
            chips[k] = (*at.tolist(), 1.2 * min(1.0, 4 * (1 - t)), 60 * k + 500 * t)
    pose["chips"] = flying(chips, CHIPS)
    return pose


FOES = {
    "corker": dict(
        make=woodpecker, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(44, 26, 36), **VIEW,
        stuffs={
            "frame": stuff((216, 62, 50), (74, 12, 12), 1.0, 0.42),
            "split": stuff((250, 220, 160), (96, 60, 28), 1.0, 0.25),
            "iron": stuff((104, 112, 146), (22, 22, 38), 1.0, 0.5),
            "beak": stuff((255, 214, 112), (98, 56, 8), 1.0, 0.25),
            "beak2": stuff((226, 158, 62), (88, 46, 8), 1.0, 0.35),
            "bottle": stuff((86, 168, 92), (12, 54, 28), 1.0, 0.36),
            "foil": stuff((255, 208, 84), (110, 62, 8), 1.0, 0.2),
            "label": stuff((255, 244, 214), (84, 60, 44), 0.7, 0.1),
            "cork": stuff((234, 184, 122), (92, 54, 24), 1.0, 0.25),
            "cork2": stuff((150, 104, 70), (60, 32, 16), 1.0, 0.5),
            "wax": stuff((224, 46, 44), (82, 8, 12), 1.0, 0.2),
            "bar": stuff((255, 250, 236), (60, 56, 66), 0.6, 0.0, 0.7),
            "knob": stuff((250, 212, 130), (92, 56, 16), 1.0, 0.3),
            "grip": stuff((92, 88, 116), (16, 13, 22), 1.0, 0.4),
            "wicker": stuff((238, 196, 122), (92, 56, 22), 1.0, 0.25),
            "wicker2": stuff((204, 152, 88), (84, 48, 18), 1.0, 0.3),
            "twig": stuff((150, 104, 66), (58, 32, 16), 1.0, 0.3),
            "leaf": stuff((126, 186, 88), (24, 64, 28), 1.0, 0.2),
            "white": stuff((255, 252, 236), (70, 50, 50), 0.6, 0.06),
            "iris": stuff((250, 214, 70), (120, 80, 6), 1.0, 0.0, 0.7, True),
            "lid": stuff((214, 140, 48), (88, 46, 8), 1.0, 0.3),
            "glint": stuff((255, 252, 240), (40, 30, 30), 0.4, 0.0, 0.0, True),
        },
    ),
}
