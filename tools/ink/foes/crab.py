"""The Kiln Hermit: a hermit crab that has moved into a furnace. The brick kiln is its shell, the fire door its mouth, the damper rods are the
stalks of its eyes and slide in and out of the brickwork like dampers do, and two pairs of smith's tongs are its claws. It has smoked too long to
stop: the iron in its fire sits in the corner of its mouth, and that is what it strikes with.

The shell is a part to be exchanged, and so is the iron: `crab(SHELL, TOOL, **pose)`. A `Shell` is a function that builds it, its foot at the origin
and the door toward -x, and says where on it the mouth, the flue and the eyes are. `kiln` is the bottle kiln of the brickworks.
"""

from __future__ import annotations

import functools
import math
from collections import namedtuple

import numpy as np

from bestiary import joint
from kit import TAU, Foe, aim, curve, move, reach, scale, stuff, turn, unit, v
from steam import band, drift, facing, stroke, wisp
from still import play, through

VIEW = dict(yaw=36, raised=8)
SHEET = facing(**VIEW)
FACE = np.array([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet that faces forward: x to the right as seen, y up, z out
NONE = 1e-5  # smaller than usual, or a fire that is out would go on shining on the bricks
EDGE = 4.95  # how far the sheet goes to the left of the origin; sparks end there instead of being cut

Shell = namedtuple("Shell", "build mouth flue eyes")  # the last three in the frame of the shell; an eye is where its rod comes out, and which way

# How it stands when nothing happens. Every clip is a set of changes to this.
REST = dict(
    body=(0.0, 0.0, 0.92),  # the middle of the hearth plate that everything hangs on
    pitch=0.0,  # degrees that it rears
    roll=0.0,  # toward the viewer
    twist=0.0,
    lean=10.0,  # of the shell, backward; it is heavy and comes late
    near_feet=((-0.95, -1.95, 0.0), (0.2, -2.2, 0.0), (1.35, -1.95, 0.0)),
    far_feet=((-1.25, 1.9, 0.0), (0.0, 2.2, 0.0), (1.3, 2.0, 0.0)),
    # Claws: where the rivet is, seen from the body, how far the tongs point up from the hero's direction and away from the viewer, how far they gape,
    # and how far they lie on their side
    near=(-2.92, -1.3, 0.0, 1.0, 12.0, 15.0, 0.0),
    far=(-1.4, 1.5, 1.72, 66.0, 20.0, 17.0, 0.0),
    door=107.0,  # 0 is shut
    fire=1.0,  # how high the flames are; the fire goes out below a third
    flame=0.0,  # 0..1, one flicker
    fold=0.0,  # 0 the legs stand, 1 they lie on the floor
    stalks=(0.86, 0.86),  # how far the dampers are pulled out
    look=(4.0, 26.0),  # up, and toward the viewer
    lids=0.3,
    brow=20.0,
    slip=0.0,  # how far the iron has slid into the mouth
    hold=0,  # who has the iron: 0 the mouth, 1 the near tongs, 2 nobody
    iron=(0.0, 0.0),  # which way it points in the tongs: up, and away from the viewer
    loose=(0.0, 0.0, 0.0, 0.0, 0.0),  # where its cold end is when nobody holds it, and which way it points
    heat=1.0,
    ring=0.42,  # the smoke ring, 0..1 of its life
    steam=(),  # (which of PUFFS, 0..1 of its life, size)
    breath=0.0,  # sparks out of the mouth, 0..1 of their way
    blow=0.0,  # how long the flame is that comes with them
    burst=0.0,  # sparks at the end of the iron
    rubble=0.0,  # 0..1: two bricks come off the rim and end on the floor
)

# Where steam comes out: how far it goes to the right and up in its life, and which way it is blown
PUFFS = dict(flue=(0.35, 0.85, 40), flue2=(0.15, 1.0, 70), mouth=(-1.0, 0.75, 145), left=(-0.55, 0.2, 170), right=(0.1, 0.3, 15))


def shown(yes):
    """Solids are never left out, or the drawing of one pose would not fit the next. Hidden ones shrink to a dot."""
    return scale(1.0 if yes else NONE)


def way(up, away):
    """The direction to the hero, turned up and then away from the viewer. An `up` of 180 points back at the creature."""
    e, a = math.radians(up), math.radians(away)
    return v(-math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))


def at(m, *q):
    return (m @ v(*q, 1))[:3]


def bent(a, b, l0, l1, to):
    """The joint between two bars from `a` toward `b` that gives toward `to`, and where the second bar ends."""
    d = b - a
    n = min(max(np.linalg.norm(d), abs(l0 - l1) + 1e-3), (l0 + l1) * 0.9995)
    w = unit(d)
    k = (l0 * l0 - l1 * l1 + n * n) / (2 * n)
    to = np.array(to, float)
    return a + w * k + unit(to - w * w.dot(to)) * math.sqrt(max(l0 * l0 - k * k, 0.0)), a + w * n


def turned(f, mat, a, b, profile, side=(0, 1, 0), segs=18):
    """A post turned on the lathe from `a` to `b`, held by a `side` that it never points to, or light and shade would jump around it."""
    n = np.linalg.norm(b - a)
    with f.frame(aim(a, b - a, up=side)):
        f.lathe(mat, [(r, t * n) for r, t in profile], segs)


# ---------------------------------------------------------------------------------------------------------------------
# Brickwork
# ---------------------------------------------------------------------------------------------------------------------
JOINT = 0.035  # mortar between two bricks


def tint(rng, soot):
    """Every brick has its own color, and `soot` is the chance that it is black."""
    q = rng.random()
    return "soot" if q < soot else "brick2" if q < soot + 0.27 * (1 - soot) else "brick3" if q < soot + 0.45 * (1 - soot) else "brick"


def courses(f, outline, high, counts, soot, seed=3, gap=lambda a, z: False):
    """Courses of bricks laid round an `outline` of (radius, height), each `high`, on a core of mortar. `counts` says from which height on how many
    make a round, and `soot` gives for a height and an angle the chance that a brick is black."""
    q = np.array(outline, float)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    on = lambda s: v(np.interp(s, far, q[:, 0]), np.interp(s, far, q[:, 1]))
    f.lathe("mortar", [(max(r - 0.045, 0.01), z) for r, z in outline], 48, crease=80)
    rng = np.random.default_rng(seed)
    rows = max(1, round(far[-1] / high))
    step = far[-1] / rows
    for k in range(rows):
        lo, hi = on(k * step + JOINT / 2), on((k + 1) * step - JOINT / 2)
        n = [c for z, c in counts if z <= lo[1] + 1e-6][-1]
        for i in range(n):
            a0, a1 = (i + 0.5 * (k % 2)) / n * TAU, (i + 1 + 0.5 * (k % 2)) / n * TAU
            mid, out, mat = (a0 + a1) / 2, rng.uniform(-0.012, 0.022), rng.random()
            mat = tint(rng, soot((lo[1] + hi[1]) / 2, mid))
            if gap(mid, (lo[1] + hi[1]) / 2):
                continue
            pts = []
            for deep in (0.0, 0.16):
                for r, z in (lo, hi):
                    r = r + out - deep
                    g = JOINT / 2 / max(r, 0.1)
                    pts += [(r * math.cos(a), r * math.sin(a), z) for a in (a0 + g, mid, a1 - g)]
            # Points 0-2 below, 3-5 above on the face, and the same again inside
            quads = [(0, 1, 4, 3), (1, 2, 5, 4), (3, 4, 10, 9), (4, 5, 11, 10), (6, 7, 1, 0), (7, 8, 2, 1), (6, 0, 3, 9), (2, 8, 11, 5)]
            f.add(mat, pts, [t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))])


def arch(f, inner, outer, foot, spring, deep, z, bricks=11, jambs=3, seed=5):
    """A brick arch on its jambs, on a sheet: `spring` is where the round part begins, `deep` how far it goes back from `z`. Two rows of bricks."""
    rng = np.random.default_rng(seed)
    f.plate("mortar", outline(outer - 0.03, foot, spring) + outline(inner + 0.03, foot, spring)[::-1], deep - 0.06, z - deep / 2)
    for row in (0, 1):
        t = deep / 2 - JOINT
        h = z - deep * (0.25 + 0.5 * row)
        for i in range(bricks + row):
            a0, a1 = (max(0.0, min(1.0, (i + e - 0.5 * row) / bricks)) * math.pi for e in (0, 1))
            g0, g1 = JOINT / 2 / inner, JOINT / 2 / outer
            pts = [(outer * math.cos(a), outer * math.sin(a) + spring) for a in np.linspace(a0 + g1, a1 - g1, 3)] + [(inner * math.cos(a),
                                                            inner * math.sin(a) + spring) for a in np.linspace(a1 - g0, a0 + g0, 3)]
            f.plate(tint(rng, 0.45 * math.sin((a0 + a1) / 2) ** 2), pts, t, h + rng.uniform(0, 0.03) * (1 - row))
        for s in (-1, 1):
            for i in range(jambs):
                y0, y1 = (foot + (spring - foot) * (i + e) / jambs for e in (0, 1))
                f.block(tint(rng, 0.0), (outer - inner - 0.01, y1 - y0 - JOINT, t),
                        (s * (inner + outer) / 2, (y0 + y1) / 2, h + rng.uniform(0, 0.03) * (1 - row)))


def outline(r, foot, spring, n=15):
    """The edge of an arched opening from the lower right corner over the top to the lower left."""
    a = np.linspace(0, math.pi, n)
    return [(r, foot), *zip(r * np.cos(a), spring + r * np.sin(a)), (-r, foot)]


def strap(f, r, z, slope=0.0, deg=250.0, wide=0.1):
    """An iron strap around the shell, drawn tight by a bolt between two lugs."""
    f.lathe("iron", [(r - 0.02, z - wide), (r + 0.05 + slope * wide, z - wide), (r + 0.05 - slope * wide, z + wide), (r - 0.02, z + wide)], 48)
    with f.frame(turn("z", deg), move(r + 0.1, 0, z)):
        for s in (-1, 1):
            f.block("iron", (0.17, 0.05, wide * 1.7), (0, s * 0.075, 0), 0.012)
        f.rod("brass", (0.02, -0.17, 0), (0.02, 0.17, 0), 0.036, segs=10)


# ---------------------------------------------------------------------------------------------------------------------
# The mouth
# ---------------------------------------------------------------------------------------------------------------------
WIDE, SPRING = 0.66, 0.62  # half the width of the fire door, and where its arch begins above the sill


def hearth(f, p):
    """A fire behind an arched iron door, on a sheet whose origin is the middle of the sill. The door drops open on hinges below, like a jaw."""
    burns = p["fire"] > 0.3
    deep = 0.2
    # The iron frame, the back of the fire hole, and the bed of coals
    f.plate("iron", outline(WIDE + 0.13, 0, SPRING) + outline(WIDE, 0, SPRING)[::-1], 0.3, -0.1)
    with f.frame(shown(burns)):
        f.plate("hot", outline(WIDE + 0.02, 0, SPRING) + outline(WIDE - 0.015, 0, SPRING)[::-1], 0.16, -0.12)
    r = WIDE + 0.065
    f.rivets("brass", [(s * r, y, 0.05) for s in (-1, 1) for y in (0.12, 0.45)] + [(r * math.cos(a), SPRING + r * math.sin(a),
                                                            0.05) for a in np.radians((20, 60, 120, 160))], 0.036)
    for mat, on in (("coal", burns), ("hole", not burns)):
        with f.frame(shown(on)):
            f.plate(mat, outline(WIDE + 0.02, 0, SPRING), 0.02, -deep)
    # Flames before the glowing back: tongues that lean and stretch, one color inside the other
    w = p["flame"] * TAU
    for mat, k, z in (("ember", 1.0, -0.17), ("fire", 0.72, -0.13), ("glow", 0.42, -0.09)):
        with f.frame(shown(burns)):
            for i in range(5):
                x = (i - 2) * 0.25
                h = max(p["fire"], 0.1) * k * ((0.62, 0.92, 1.12, 0.86, 0.58)[i] + 0.1 * math.sin(w + i * 2.1) + 0.05 * math.sin(2 * w + i))
                sway, b = 0.09 * math.sin(w + i * 1.3) - 0.03 * (i - 2), 0.17 * (0.55 + 0.45 * k)
                f.plate(mat, [(x + dx + sway * lean, h * up) for dx, lean,
                              up in ((b, 0, 0), (b * 1.05, 0, 0.2), (b * 0.6, 0.4, 0.48), (b * 0.24, 0.9, 0.78), (0, 1.5, 1), (-b * 0.3, 0.7, 0.7),
                                     (-b * 0.7, 0.2, 0.42), (-b * 1.05, 0, 0.2), (-b, 0, 0))], 0.02, z + 0.012 * (i % 2))
    # The bed of coals
    for mat, on in (("coal", burns), ("soot", not burns)):
        with f.frame(shown(on)):
            for i in range(8):
                r = 0.12 + 0.03 * (i * 5 % 3) / 2
                f.ball(mat, ((i - 3.5) * 0.165, 0.05 + 0.04 * (i % 2), -0.04 + 0.02 * (i % 3)), (r, r * 0.85, r), 10)
    # The sill with its hinge, and the door
    f.block("iron", (WIDE * 2 + 0.42, 0.13, 0.62), (0, -0.065, -0.16), 0.02)
    f.rod("steel", (-WIDE - 0.1, -0.02, 0.14), (WIDE + 0.1, -0.02, 0.14), 0.06, segs=12)
    r = WIDE + 0.07
    with f.frame(move(0, -0.02, 0.14)):
        with f.frame(turn("x", p["door"])):
            f.plate("iron", outline(r, 0.05, SPRING), 0.09, 0.0)
            f.plate("hot", outline(r - 0.09, 0.12, SPRING), 0.02, -0.05)
        # Its outside is painted as if it were shut: at rest it faces the floor, and would stay as dark as it is there
        with f.turning("x", p["door"]):
            f.plate("plate", outline(r - 0.1, 0.13, SPRING), 0.03, 0.05)
            for s in (-1, 1):
                f.block("steel", (0.11, 0.74, 0.05), (s * 0.4, 0.38, 0.07), 0.012)
                f.rivets("brass", [(s * 0.4, y, 0.095) for y in (0.22, 0.62)], 0.04)
            # Air holes, through which the fire is seen when it is shut
            for mat, on in (("fire", burns), ("hole", not burns)):
                with f.frame(shown(on)):
                    for i in range(3):
                        f.block(mat, (0.1, 0.46 - 0.1 * abs(i - 1), 0.02), ((i - 1) * 0.19, 0.44, 0.072))
            with f.frame(move(0, 0.92, 0.06)):
                f.lathe("brass", [(0.05, 0), (0.05, 0.09), (0.1, 0.11), (0.12, 0.17), (0.08, 0.22), (0, 0.23)], 16)


# ---------------------------------------------------------------------------------------------------------------------
# Shells
# ---------------------------------------------------------------------------------------------------------------------
BOTTLE = [(1.5, 0.06), (1.6, 0.3), (1.63, 0.65), (1.58, 1.05), (1.42, 1.5), (1.16, 1.95), (0.9, 2.32), (0.72, 2.62), (0.62, 2.95), (0.56, 3.35),
          (0.54, 3.68)]
SNOUT = 2.0  # how far the mouth stands out in front


def kiln(f, p):
    """A bottle kiln: bricks in courses that lean in to a chimney, bound by iron straps, with a porch for the fire door."""
    f.lathe("iron", [(0.2, -0.06), (1.62, -0.06), (1.68, 0.0), (1.62, 0.07), (0.2, 0.07)], 48)
    sooty = lambda z, a: min(max((z - 2.2) / 1.5, 0.0), 1.0) * 0.9 + 0.7 * (abs(abs(a - math.pi)) < 0.5 and 1.7 < z < 2.3)
    # Bricks that the porch hides are not laid
    courses(f, BOTTLE, 0.235, [(0, 20), (1.7, 16), (2.2, 12), (2.7, 8)], sooty, gap=lambda a, z: abs(a - math.pi) < 0.34 and z < 1.3)
    # The rim steps out twice, and an iron ring holds it together
    courses(f, [(0.62, 3.69), (0.63, 3.88)], 0.2, [(0, 9)], lambda z, a: 0.8, 4)
    courses(f, [(0.7, 3.89), (0.71, 4.08)], 0.2, [(0, 10)], lambda z, a: 0.9, 6)
    f.lathe("iron", [(0.44, 4.07), (0.74, 4.07), (0.75, 4.15), (0.44, 4.16)], 32)
    f.lathe("hole", [(0.46, 4.12), (0.04, 4.1)], 24)
    for r, z, slope in ((1.66, 0.42, 0.0), (1.6, 1.14, 0.25), (1.14, 2.04, 0.65), (0.64, 3.0, 0.2)):
        strap(f, r, z, slope)
    with f.frame(kiln_mouth):
        with f.frame(move(0, 0, -0.02)):
            arch(f, WIDE + 0.14, WIDE + 0.4, -0.13, SPRING, 0.84, 0)
        hearth(f, p)


kiln_mouth = move(-SNOUT, 0, 0.3) @ FACE
KILN = Shell(kiln, kiln_mouth, move(0, 0, 4.15), tuple((v(-1.72, s * 0.52, 1.62), unit(v(-0.32, s * 0.16, 1.0))) for s in (-1, 1)))


# ---------------------------------------------------------------------------------------------------------------------
# What it holds
# ---------------------------------------------------------------------------------------------------------------------
LONG, GRIP = 1.82, 0.2  # of the iron, and where on it the tongs take hold


def bar(f, p):
    """A bar of iron, its cold end at the origin, glowing toward the other. It cools from red to black."""
    h = p["heat"]
    f.lathe("steel", [(0, -0.02), (0.085, -0.02), (0.115, 0.02), (0.115, 0.13), (0.09, 0.17), (0.09, 0.66), (0, 0.66)], 10)
    for z0, z1, r, hot in ((0.65, 0.95, 0.092, ("coal", "maw", "iron")), (0.94, 1.32, 0.095, ("ember", "coal", "iron")),
                           (1.31, LONG, 0.105, ("glow", "ember", "iron"))):
        for k, mat in enumerate(hot):
            with f.frame(shown(k == (0 if h > 0.66 else 1 if h > 0.33 else 2))):
                f.lathe(mat, [(0, z0), (r, z0), (r * 1.04, z1 - 0.07), (r * 0.8, z1), (0, z1)], 10)


# ---------------------------------------------------------------------------------------------------------------------
# Limbs
# ---------------------------------------------------------------------------------------------------------------------
JAW = 1.36  # from the rivet to where the jaws meet
STUB, UPPER, FORE = 0.98, 1.0, 0.92


def tongs(f, gape):
    """On a sheet with x along them, the rivet at the origin. The two halves turn about it; their reins are linked to a collar that slides on the arm
    and drives them, as the ring does that a smith pushes up to keep them shut."""
    g = math.radians(min(max(gape, 1.0), 24.0))
    c, s_ = math.cos(g), math.sin(g)
    f.tube("iron", [(-STUB, 0, 0), (-0.3, 0, 0), (0.1, 0, 0)], [0.13, 0.11, 0.1], 14)
    for s in (-1, 1):
        with f.frame(move(0, 0, s * 0.1), turn("z", s * math.degrees(g))):
            path = curve([(-0.52, -s * 0.18, 0), (-0.27, -s * 0.12, 0), (0, 0, 0), (0.24, s * 0.2, -s * 0.03), (0.56, s * 0.46, -s * 0.08),
                          (0.93, s * 0.47, -s * 0.1), (1.22, s * 0.28, -s * 0.1), (JAW, s * 0.05, -s * 0.1)], 44)
            f.tube("steel", path, [0.08, 0.1, 0.15, 0.165, 0.17, 0.165, 0.14, 0.085], 14, flat=0.8, up=(0, 0, 1))
            f.ball("steel", (-0.53, -s * 0.18, 0), 0.1, 12)
    f.lathe("brass", [(0, -0.3), (0.12, -0.27), (0.18, -0.2), (0.18, 0.2), (0.12, 0.27), (0, 0.3)], 18)
    back, wide = -(0.52 * c - 0.18 * s_), 0.18 * c + 0.52 * s_
    x = back - math.sqrt(max(0.4**2 - wide**2, 1e-4))
    with f.frame(aim((x, 0, 0), (1, 0, 0), (0, 1, 0))):
        f.lathe("brass", [(0.12, -0.1), (0.19, -0.1), (0.2, 0), (0.19, 0.1), (0.12, 0.1)], 18)
    for s in (-1, 1):
        f.beam("iron", (x, 0, s * 0.17), (back, -s * wide, s * 0.17), 0.09, 0.06, up=(0, 0, 1))


def arm(f, shoulder, spec, out, give):
    """From the shoulder to a pair of tongs; `spec` is where the rivet is and how they are held, `give` the way the elbow goes."""
    x, y, z, up, away, gape, flat = spec
    d = way(up, away)
    a = math.radians(away)
    n = v(-math.sin(a), -math.cos(a), 0)  # across the plane in which they swing, toward the viewer
    rivet = v(x, y, z)
    wrist = rivet - d * STUB
    elbow, end = bent(shoulder, wrist, UPPER, FORE, give)
    rivet = rivet + end - wrist
    f.ball("iron", shoulder, 0.27, 18)
    turned(f, "iron", shoulder, elbow, [(0.17, 0), (0.24, 0.3), (0.22, 0.6), (0.15, 0.92), (0.15, 1)])
    joint(f, elbow, 0.2)
    turned(f, "iron", elbow, end, [(0.14, 0), (0.2, 0.3), (0.18, 0.7), (0.13, 1)])
    joint(f, end, 0.18)
    m = np.eye(4)
    n = turn(d, flat)[:3, :3] @ n
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = d, np.cross(n, d), n, rivet
    with f.frame(m):
        tongs(f, gape)
    return m


HIPS = ((-0.8, 1.02), (0.12, 1.16), (0.98, 1.0))


def leg(f, hip, knee, foot):
    """Two iron struts with a brass knuckle, on the point of a poker."""
    side = (1, 0, 0)
    f.ball("iron", hip, 0.2, 14)
    turned(f, "iron", hip, knee, [(0.12, 0), (0.185, 0.35), (0.17, 0.7), (0.12, 1)], side, 16)
    d = foot - knee
    turned(f, "iron", knee, knee + d * 0.72, [(0.13, 0), (0.165, 0.2), (0.11, 1)], side, 16)
    turned(f, "steel", knee + d * 0.7, foot, [(0.085, 0), (0.125, 0.08), (0.11, 0.25), (0.012, 1)], side, 14)
    f.ball("brass", knee, 0.17, 16)


def eye(f, p, base, to, side):
    """A spy hole at the end of a damper rod, with a shutter for a lid."""
    end = base + to * p["stalks"][side > 0]
    f.rod("steel", base - to * 0.4, end, 0.06, segs=12)
    with f.frame(aim(base, to)):
        f.lathe("brass", [(0.16, -0.12), (0.16, 0.05), (0.1, 0.1), (0.05, 0.1)], 16)
    c = end + to * 0.22
    up, near = p["look"]
    with f.frame(aim(c, way(up, -near)), scale(1.12)):  # x is up, y away from the viewer
        f.lathe("brass", [(0.08, -0.26), (0.2, -0.2), (0.28, -0.08), (0.3, 0.05), (0.29, 0.13), (0.22, 0.15), (0.21, 0.08)], 26, crease=50)
        lit = p["fire"] > 0.3
        for mat, on in (("glow", lit), ("hole", not lit)):
            with f.frame(shown(on)):
                f.lathe(mat, [(0.225, 0.08), (0.02, 0.1)], 24)
        f.plate("hole", [(0.115 * math.cos(a) - 0.02, 0.07 * math.sin(a)) for a in np.linspace(0, TAU, 19)[:-1]], 0.02, 0.115)
        a = math.acos(1 - 2 * min(max(p["lids"], 0.02), 0.98))
        with f.frame(turn("z", -side * p["brow"])):
            f.plate("copper", [(0.25 * math.cos(t), 0.25 * math.sin(t)) for t in np.linspace(-a, a, 17)], 0.05, 0.15)
            with f.frame(shown(p["lids"] > 0.25)):
                f.rivets("brass", [(0.17, 0, 0.175)], 0.035)
            # Shut, with the lash of a sleeper
            with f.frame(shown(p["lids"] > 0.9)):
                t = np.linspace(-1, 1, 11)
                f.plate("hole", [(-0.11 + 0.07 * q * q, 0.18 * q) for q in t] + [(-0.075 + 0.05 * q * q, 0.18 * q) for q in t[::-1]], 0.02, 0.18)


# ---------------------------------------------------------------------------------------------------------------------
# Smoke and sparks
# ---------------------------------------------------------------------------------------------------------------------
PUFF = (0.0, 1.05, 1.75, 2.75, 3.5, 4.55, 5.3, TAU)  # where the bulges of the ring meet


def smoke_ring(f, where, age):
    """A ring of smoke in the manner of steam.py: open paper with a broken outline that curls in on itself. It widens and thins as it rises."""
    age = min(max(age, 0.0), 1.0)
    grow = 1 - (1 - age) ** 1.8
    wide, flat = 0.36 + 0.4 * grow, 0.5 + 0.05 * math.sin(age * 5)
    thick = 0.56 * (1 - age ** 1.5) ** 0.8 + 0.01
    pen = 0.06 / wide * (1 - 0.55 * age)
    tilt = lambda q: np.asarray(q) * v(1.0, flat)
    # It rolls through itself, so the bulges wander; the near side of the ring is the thicker one
    size = lambda t: thick * (1 - 0.3 * np.sin(t))
    m = move(*where) @ SHEET @ turn("z", -12 + 16 * age) @ scale(wide if 0.02 < age < 0.98 else NONE)
    with f.named("steam"), f.passing(m, lit=move(0, 0, 60) @ f.at @ m):
        part = None
        for i, (t0, t1) in enumerate(zip(PUFF, PUFF[1:])):
            k = np.linspace(0, 1, 13)
            t = t0 + (t1 - t0) * k + 0.5 * age
            spoke = np.stack([np.cos(t), np.sin(t)], 1)
            bulge = 1 + (0.34 * np.sin(np.pi * k) ** 0.6 - 0.12) * (t1 - t0) * thick
            torn = 1 - (1 - np.sin(np.pi * k) ** 0.7) * max(0.0, (age - 0.55) / 0.35)  # in the end it comes apart where the bulges meet
            out, into = spoke * bulge[:, None], spoke * (1 - size(t) * np.maximum(torn, 0.0) * (1 + 0.12 * np.sin(np.pi * k)))[:, None]
            part = band(f, "vapour", tilt(out), tilt(into), 0.0, part)
            low = max(0.0, -math.sin((t[0] + t[-1]) / 2 + 0.3))
            band(f, "vapour2", tilt(out), tilt(out + (into - out) * (0.42 * low * np.sin(np.pi * k) ** 0.7)[:, None]), 0.012)
            # Along the bulge, and round into the smoke where the next begins
            line = out[2 + i % 3:] * (1 - 0.3 * pen)
            d = unit(np.append(line[-1] - line[-2], 0))[:2]
            head, tip, r = math.atan2(d[1], d[0]), line[-1], 0.3 * size(t[-1])
            curl = []
            for x in np.linspace(0, 1, 13)[1:]:
                step = (4.4 if i % 2 else 3.0) * (1 - 0.6 * age) / 12
                head += step
                tip = tip + v(math.cos(head), math.sin(head)) * step * r * (1.25 - 0.9 * x)
                curl.append(tip)
            path = tilt(np.vstack([line, curl]))
            u = np.linspace(0, 1, len(path))
            stroke(f, path, pen * (0.7 + 0.6 * low) * np.minimum(u * 7, 1) ** 0.7 * np.minimum((1 - u) * 2.6, 1) ** 0.8, 0.045)
            if i % 2 == 0:
                rim = tilt(into[1:-2] * (1 + 0.5 * pen))
                stroke(f, rim, pen * 0.8 * np.sin(np.linspace(0.15, math.pi - 0.15, len(rim))) ** 0.6, 0.045)


def breath(f, p, mouth):
    """Sparks and flame out of the mouth, on the sheet, toward the hero."""
    t, b = p["breath"], p["blow"]
    rng = np.random.default_rng(21)
    room = EDGE + float(mouth @ SHEET[:3, 0])
    with f.named("sparks"), f.frame(move(*mouth), SHEET):
        for i in range(20):
            a, fast, wait = math.radians(rng.uniform(150, 204)), rng.uniform(0.5, 1.0) * (room - 0.3), rng.uniform(0, 0.25)
            r, mat = rng.uniform(0.05, 0.085), ("glow", "fire", "ember")[i % 3]
            q = min(max((t - wait) / (1 - wait), 0.0), 1.0)
            go = lambda u: v(math.cos(a), math.sin(a)) * fast * (1 - (1 - u) ** 2) - v(0, 1.3 * u * u)
            (x, y), (dx, dy) = go(q), go(q + 0.05) - go(q)
            with f.passing(move(x, y, 0.4) @ turn("z", math.degrees(math.atan2(dy, dx))), shown(0.0 < q < 1.0)):
                long = 0.34 * (1 - q) + 0.07
                f.plate(mat, [(long * 0.7, 0), (0, r * (1 - 0.6 * q)), (-long, 0), (0, -r * (1 - 0.6 * q))], 0.02)
        # The flame that carries them: tongues of one color inside the other, that tear off at the end
        for k, (mat, long, high) in enumerate((("coal", 1.0, 0.5), ("ember", 0.84, 0.4), ("fire", 0.64, 0.29), ("glow", 0.42, 0.17))):
            with f.passing(move(0.1, 0, 0.3 + 0.03 * k), scale(max(b, NONE))):
                x = np.linspace(0, 1, 9)
                fat = high * np.interp(x, [0, 0.15, 0.45, 0.8, 1], [0.5, 0.8, 1.0, 0.62, 0.1])
                tooth = np.where(np.arange(9) % 2 == 0, 1.18, 0.62)
                lean = np.where(np.arange(9) % 2 == 0, -0.1, 0.05)
                pts = [(-1.8 * long * u + l, h * q) for u, h, q, l in zip(x, fat, tooth, lean)] + [(-1.8 * long * u - 0.1 + l, -h * q) for u, h, q,
                                                            l in zip(x[::-1], fat[::-1], tooth[::-1], lean[::-1])]
                f.plate(mat, pts, 0.02)


def rubble(f, t, flue):
    """Two bricks shaken off the rim: they fall, hop once and lie there."""
    for i, (x, y, spin, face) in enumerate(((1.3, -1.7, 200, 20), (-0.75, -1.75, -260, -35))):
        fly, hop = min(t / 0.55, 1.0), min(max((t - 0.55) / 0.35, 0.0), 1.0)
        top, end = flue + v(0.3 - 0.8 * i, -0.75, -0.1), v(x, y, 0.13)
        to = top + (end - top) * v(0.75 * fly + 0.25 * hop, 0.75 * fly + 0.25 * hop, fly * fly) + v(0, 0, 0.9 * hop * (1 - hop))
        with f.passing(move(*to), turn("z", face), turn("y", spin * (1 - fly) + 40 * math.sin(math.pi * hop)), shown(t > 0.01)):
            f.block("brick" if i else "soot", (0.46, 0.26, 0.24), bevel=0.02)


def flash(f, size, tip, d):
    """What flies off the iron where it lands: a star whose rays are thrown back over it."""
    with f.named("sparks"), f.frame(move(*tip), SHEET):
        for i in range(9):
            a = (i - 4) * 40 + 7 * (i % 2)
            with f.passing(turn("z", 180 + a), scale(max(size, NONE))):
                long = (0.34 + 0.75 * abs(i - 4) / 4) * (1.0 if i % 2 else 0.74)
                f.plate(("fire", "glow", "ember")[i % 3], [(0.1, 0.075), (long, 0), (0.1, -0.075)], 0.02, 0.4)


# ---------------------------------------------------------------------------------------------------------------------
# All of it
# ---------------------------------------------------------------------------------------------------------------------
def stand(p):
    """The frames of the body and of the shell on it."""
    body = move(*p["body"]) @ turn("z", p["twist"]) @ turn("x", p["roll"]) @ turn("y", p["pitch"])
    return body, body @ move(0.42, 0, 0.1) @ turn("y", p["lean"])


def in_mouth(shell, p):
    """Where the cold end of the iron is while it lies in the fire, and which way it points: in over the sill, down into the coals."""
    m = stand(p)[1] @ shell.mouth
    d = unit(v(-0.12, -0.2, -1.0))
    return at(m, *(v(0.36, 0.42, 1.06) + d * p["slip"])), m[:3, :3] @ d


def angles(d):
    """The two angles of `way` for a direction that points back at the creature."""
    return 180 - math.degrees(math.asin(d[2])), math.degrees(math.atan2(-d[1], d[0]))


def crab(shell, tool, **pose):
    p = {**REST, **pose}
    f = Foe()
    body, house = stand(p)
    with f.frame(house):
        shell.build(f, p)
    for (base, to), s in zip(shell.eyes, (-1, 1)):
        eye(f, p, at(house, *base), house[:3, :3] @ to, s)
    # The hearth plate: the back of the crab, on which the shell stands
    with f.frame(body, move(-0.2, 0, 0)):
        with f.frame(scale(1.0, 0.78, 1.0)):
            f.lathe("iron", [(0.1, -0.3), (0.95, -0.28), (1.5, -0.14), (1.7, 0.0), (1.68, 0.09), (0.1, 0.1)], 40)
            f.lathe("brass", [(1.6, -0.03), (1.74, -0.03), (1.75, 0.04), (1.6, 0.04)], 40)
        f.rivets("brass", [(1.52 * math.cos(a), 1.52 * 0.78 * math.sin(a), 0.09) for a in np.radians(np.arange(110, 260, 20))], 0.055)
    # Legs: hips on the plate, feet on the floor, and the knees above both
    for s, feet, home in ((-1, p["near_feet"], REST["near_feet"]), (1, p["far_feet"], REST["far_feet"])):
        for (hx, hy), foot, foot0 in zip(HIPS, feet, home):
            hip0 = v(*REST["body"]) + v(hx, s * hy, -0.1)
            hip = at(body, hx, s * hy, -0.1)
            foot0, foot = v(*foot0), v(*foot)
            knee0 = hip0 + (foot0 - hip0) * 0.5 + v(0, s * 0.18, 0.95)
            knee, foot = reach(hip0, knee0, foot0, hip, foot)
            # Folded, the knees come down to the floor, the front ones forward and the others back
            knee = hip + turn(foot - hip, s * p["fold"] * (68 if hx < 0 else -68))[:3, :3] @ (knee - hip)
            leg(f, hip, knee, foot)
    # Claws
    here = v(*p["body"])
    for s, spec in ((1, p["far"]), (-1, p["near"])):
        spec = (*(here + v(*spec[:3])), *spec[3:])
        held = arm(f, at(body, -1.15, s * 0.98, 0.02), spec, s,
                   v(-0.1, s * 1.0, (0.75 if s < 0 else 0.1) * (1 - spec[6] / 80)))  # on the floor the elbows lie flat too
    # The iron: in the mouth, in the tongs, or on the floor
    if p["hold"] == 0:
        cold, d = in_mouth(shell, p)
    elif p["hold"] == 1:
        d = way(*p["iron"])
        cold = at(held, JAW - 0.03, 0, 0) - d * GRIP
    else:
        cold, d = v(*p["loose"][:3]), way(*p["loose"][3:])
    with f.named("iron"), f.frame(aim(cold, d, up=(0, 1, 0))):
        tool(f, p)
    # Smoke and sparks
    mouth, flue = at(house @ shell.mouth, 0, 0.5, 0.15), at(house @ shell.flue, 0, 0, 0)
    # It comes up from behind the rim
    smoke_ring(f, drift(SHEET, flue, 0.12 * p["ring"], -0.25 + 1.1 * (1 - (1 - p["ring"]) ** 1.6)), p["ring"])
    now = {w: (a, z) for w, a, z in p["steam"]}
    for k, (w, (right, up, blown)) in enumerate(PUFFS.items()):
        a, size = now.get(w, (0.5, 0.0))
        start = dict(flue=flue, flue2=flue, mouth=mouth, left=v(-1.7, -1.6, 0.35), right=v(0.8, -1.8, 0.3))[w]
        wisp(f, SHEET, drift(SHEET, start, right * a, up * a), size, a, seed=k + 3, lean=blown)
    breath(f, p, mouth)
    flash(f, p["burst"], cold + d * LONG, d)
    rubble(f, p["rubble"], flue)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def shift(spec, *by):
    return tuple(a + b for a, b in zip(spec, by + (0.0,) * len(spec)))


def idle(i):
    """The fire breathes, and with it the door and the house; a smoke ring goes up; once the near tongs click and once it blinks."""
    w = i / 24 * TAU
    s, late, later = math.sin(w), math.sin(w - 0.7), math.sin(w - 1.4)
    x, y, z = REST["body"]
    click = {8: -4.0, 9: -13.0, 10: -5.0, 11: -13.0, 12: -5.0}.get(i, 0.0)
    return dict(
        body=(x, y, z + 0.016 * s), lean=REST["lean"] + 0.45 * late, door=REST["door"] + 4.0 * late, fire=1.0 + 0.14 * s, flame=i / 24,
        near=shift(REST["near"], 0.0, 0.0, 0.02 * late, 1.5 * later, 0.0, click),
                far=shift(REST["far"], 0.0, 0.0, 0.02 * s, 2.0 * late, 0.0, 1.5 * later),
        stalks=(0.86 + 0.015 * later, 0.86 + 0.015 * later), lids={16: 0.65, 17: 0.97, 18: 0.6}.get(i, REST["lids"]), ring=(0.4 + i / 24) % 1.0,
    )


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    """Frame `i` on the way through `poses`, each a frame number and what differs then from how it stands."""
    return {**START, **play(i, START, poses, **fixed)}


def grip(shell, pose, up, away, gape=4.0):
    """How the near tongs have to be held to have the cold end of the iron between their jaws while it is still in the mouth."""
    p = {**START, **pose}
    cold, d = in_mouth(shell, p)
    rivet = cold + d * GRIP - way(up, away) * (JAW - 0.03) - v(*p["body"])
    return (*rivet, up, away, gape, 0.0)


def iron_in(shell, pose):
    """Which way the iron points then."""
    return angles(in_mouth(shell, {**START, **pose})[1])


def hit(i):
    """Everything in and the door shut; then one eye, then the other."""
    x, y, z = START["body"]
    near, far = START["near"], START["far"]
    duck = dict(body=(x + 0.08, y, z - 0.36), lean=16.0, pitch=3.0, near=(-1.95, -1.5, 0.12, 22.0, 6.0, 3.0, 0.0),
                far=(-1.3, 1.3, 0.95, 88.0, 20.0, 3.0, 0.0), door=20.0, stalks=(0.12, 0.12), lids=0.9, slip=1.25, fire=1.25)
    shut = dict(body=(x + 0.08, y, z - 0.5), lean=5.0, pitch=0.0, near=(-1.8, -1.5, 0.25, 4.0, 0.0, 1.0, 0.0),
                far=(-1.2, 1.3, 0.85, 98.0, 20.0, 1.0, 0.0), door=0.0, stalks=(0.0, 0.0), lids=0.97, slip=1.25, fire=1.3)
    wait = {**shut, "lean": 11.0, "body": (x + 0.06, y, z - 0.45)}
    peek = {**shut, "lean": 9.0, "body": (x + 0.03, y, z - 0.3), "door": 26.0, "stalks": (0.62, 0.12), "lids": 0.42, "slip": 0.9}
    out = dict(body=(x, y, z - 0.06), door=88.0, stalks=(0.92, 0.7), lids=0.2, slip=0.15)
    t = i / 7
    return act(i, [(0, {}), (1, duck), (2, shut), (4, wait), (5, peek), (6, out), (7, {})],
               ring=(START["ring"] + t) % 1.0 if 0 < t < 1 else START["ring"], flame=2 * t % 1.0,
                steam=[(w, (i - at_) / long, size) for w, at_, long,
                       size in (("flue", 1.2, 5.6, 0.62), ("flue2", 1.8, 5.1, 0.45), ("left", 1.2, 4.6, 0.36), ("right", 1.2, 4.6, 0.36))
                        if 0 < (i - at_) / long < 1])


def strike(shell, i):
    """It takes the iron out of its own mouth, swings it over its head and thrusts it at the hero, with a breath of sparks; and puts it back."""
    x, y, z = START["body"]
    near, far = START["near"], START["far"]
    nf, ff = START["near_feet"], START["far_feet"]
    take = dict(body=(x + 0.02, y, z - 0.06), pitch=1.0, door=122.0, fire=1.25, lids=0.42)
    take["near"], mouth = grip(shell, take, 30.0, 34.0), iron_in(shell, take)
    draw = dict(body=(x + 0.06, y, z - 0.1), pitch=4.0, door=126.0, near=(-2.3, -1.05, 1.05, 60.0, 24.0, 3.0, 0.0), iron=(158.0, 2.0),
                far=shift(far, 0.05, 0, 0.1, 14, 0, 4), lids=0.36)
    cock = dict(body=(x + 0.08, y, z - 0.32), pitch=9.0, lean=5.0, door=70.0, near=(-1.5, -1.25, 1.62, 104.0, 24.0, 3.0, 0.0), iron=(128.0, 24.0),
                far=shift(far, 0.1, 0, 0.0, 30, 0, 6), lids=0.5, brow=28.0, fire=0.75, look=(2.0, 16.0),
                near_feet=(shift(nf[0], -0.15, 0, 0.32), *nf[1:]))
    land = dict(body=(x - 0.55, y + 0.05, z - 0.1), pitch=-10.0, lean=14.0, door=132.0, near=(-2.12, -0.8, 1.28, 9.0, 32.0, 3.0, 0.0),
                iron=(12.0, 32.0), far=shift(far, 0.35, 0.1, -0.1, 48, 0, 7), lids=0.24, brow=30.0, fire=1.5, look=(0.0, 14.0),
                near_feet=(shift(nf[0], -0.62), *nf[1:]), far_feet=(shift(ff[0], -0.45), *ff[1:]))
    press_on = {**land, "body": (x - 0.62, y + 0.05, z - 0.18), "pitch": -11.0, "lean": 5.0, "near": (-2.14, -0.78, 1.2, 4.0, 32.0, 3.0, 0.0),
                "iron": (3.0, 32.0)}
    hold = {**land, "body": (x - 0.52, y + 0.05, z - 0.14), "pitch": -7.0, "lean": 9.0, "near": (-2.0, -0.85, 1.25, 16.0, 30.0, 3.0, 0.0),
            "iron": (20.0, 30.0), "fire": 1.1, "door": 118.0}
    back = dict(body=(x - 0.2, y, z - 0.12), pitch=0.0, near=(-2.2, -1.0, 1.25, 66.0, 26.0, 3.0, 0.0), iron=(142.0, 10.0),
                near_feet=(shift(nf[0], -0.3, 0, 0.22), *nf[1:]), far_feet=(shift(ff[0], -0.2, 0, 0.15), *ff[1:]), door=122.0)
    give = dict(body=(x - 0.04, y, z - 0.04), door=118.0)
    give["near"] = grip(shell, give, 30.0, 34.0)
    take["iron"], give["iron"] = mouth, iron_in(shell, give)
    t = i / 13
    return act(i, [(0, {}), (2, take), (3, draw), (5, cock), (7, land), (8, press_on), (9, hold), (11, back), (12, give), (13, {})],
               hold=1 if 2 < i < 12 else 0, ring=(START["ring"] + t) % 1.0 if 0 < t < 1 else START["ring"], flame=2 * t % 1.0,
                breath=max((i - 6.1) / 5.4, 0.0) if i < 12 else 0.0, blow={7: 1.25, 8: 1.5, 9: 0.8}.get(i, 0.0), burst={7: 1.08, 8: 0.8}.get(i, 0.0))


def fall(shell, i):
    """The iron drops out of its mouth, the legs fold, the fire goes out, the dampers slide in and the door falls shut: an ordinary kiln."""
    x, y, z = START["body"]
    near, far = START["near"], START["far"]
    nf, ff = START["near_feet"], START["far_feet"]
    gasp = dict(body=(x + 0.05, y, z + 0.14), pitch=5.0, lean=14.0, door=142.0, stalks=(1.05, 1.05), lids=0.04, brow=-14.0, slip=-0.25,
                near=shift(near, 0.1, 0, 0.5, 40, 0, 7), far=shift(far, 0.1, 0, 0.12, 24, 0, 7), fire=1.3)
    sag = dict(body=(x - 0.06, y - 0.05, z - 0.2), pitch=-5.0, roll=4.0, lean=8.0, door=126.0, stalks=(0.8, 0.95), lids=0.5, brow=-18.0,
               near=shift(near, 0.1, 0.1, 0.5, 14, 0, -6, 20), far=shift(far, -0.1, 0, -0.3, -20, 0, -8), fire=0.7, fold=0.2, look=(-14.0, 26.0))
    crash = dict(body=(x + 0.02, y, 0.32), pitch=0.0, roll=0.0, lean=-1.5, door=64.0, stalks=(0.5, 0.62), lids=0.62, brow=-16.0,
                 near=(-2.0, -1.25, 0.02, 0.0, 10.0, 12.0, 74.0), far=(-1.75, 1.35, 0.3, 6.0, 20.0, 10.0, 60.0), fire=0.35, fold=0.75,
                 look=(-10.0, 26.0),
                 near_feet=(nf[0], nf[1], shift(nf[2], -0.42, 0.1)), far_feet=(ff[0], ff[1], shift(ff[2], -0.4)))
    hop = {**crash, "body": (x + 0.02, y, 0.42), "lean": 2.5, "door": 96.0, "near": (-2.0, -1.25, 0.16, 8.0, 10.0, 18.0, 66.0),
           "far": (-1.75, 1.35, 0.3, 10.0, 20.0, 16.0, 60.0), "fold": 0.7}
    down = {**crash, "body": (x + 0.02, y, 0.31), "lean": 0.0, "door": 84.0, "fold": 1.0, "near": (-2.0, -1.2, -0.03, 0.0, 10.0, 9.0, 80.0),
            "far": (-1.75, 1.35, -0.05, 0.0, 20.0, 8.0, 76.0), "stalks": (0.4, 0.55)}
    sleep = {**down, "door": 58.0, "stalks": (0.02, 0.3), "lids": 0.95, "brow": -8.0}
    end = {**down, "door": 0.0, "stalks": (0.0, 0.0), "lids": 0.98, "brow": 0.0}
    clack = {**end, "door": 9.0}
    cold, d = in_mouth(shell, {**START, **gasp})
    up, away = angles(d)
    # The iron turns over in the air and lands on its hot end
    loose = [(2, (*cold, up, away)), (4, (-2.55, -0.3, 1.8, 250.0, 10.0)), (5, (-2.3, -0.3, 1.55, 305.0, 26.0)), (6, (-2.0, -0.3, 0.4, 350.0, 36.0)),
             (7, (-2.0, -0.25, 0.42, 368.0, 38.0)), (8, (-2.0, -0.25, 0.12, 360.0, 40.0)), (15, (-2.0, -0.25, 0.12, 360.0, 40.0))]
    t = i / 15
    p = act(i, [(0, {}), (2, gasp), (4, sag), (6, crash), (7, hop), (9, down), (11, sleep), (12, end), (13, clack), (14, end), (15, end)],
            hold=0 if i < 3 else 2, loose=through(loose, i),
                 heat=float(np.interp(i, [5, 12], [1, 0])), ring=min(START["ring"] + 0.9 * t, 1.0), flame=2 * t,
            rubble=min(max((i - 5) / 7, 0.0), 1.0),
                 steam=[(w, (i - at_) / long, size) for w, at_, long,
                        size in (("flue", 5.5, 8.5, 0.62), ("flue2", 7.0, 7.6, 0.4), ("mouth", 7.5, 5.5, 0.4), ("left", 5.5, 5.0, 0.4),
                                 ("right", 5.5, 5.5, 0.42)) if 0 < (i - at_) / long < 1])
    p["fire"] = p["fire"] if i < 8 and i != 6 else 0.1
    return p


BRICKS = {
    "brick": stuff((222, 104, 68), (74, 22, 14), 1.0, 0.42, 0.75),
    "brick2": stuff((190, 72, 54), (66, 16, 14), 1.0, 0.45, 0.75),
    "brick3": stuff((240, 142, 92), (84, 30, 14), 1.0, 0.36, 0.75),
    "soot": stuff((92, 62, 72), (22, 12, 18), 1.0, 0.5, 0.75),
    "mortar": stuff((236, 200, 156), (92, 48, 30), 1.0, 0.2, 0.6),
    "plate": stuff((142, 148, 176), (24, 24, 42), 1.0, 0.5),
    "hot": stuff((232, 118, 66), (84, 24, 10), 1.0, 0.3),
}


def hermit(shell, tool, **stuffs):
    """The entry of one of its kind: which shell it lives in, what it holds, and the colors that differ."""
    clips = dict(idle=idle, hit=hit, strike=functools.partial(strike, shell), fall=functools.partial(fall, shell))
    # The fire lights what stands near it
    return dict(make=functools.partial(crab, shell, tool), clips=clips, room=(150, 14, 6), stuffs={**BRICKS, **stuffs}, hand=["--glow", 1.3], **VIEW)


FOES = {"crab": hermit(KILN, bar)}
