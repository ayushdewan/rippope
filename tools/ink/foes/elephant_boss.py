"""The Engine House: the Melancholy Elephant grown up. An engine of that size was not put into a house, the house was built around it, and so
this one carries its own: stock brick with bands of red, slates, a stack that smokes, and light in the windows. The beam comes out through the
front wall, as in every engine house, and at its end hangs the head. The two flywheels stand beside that, turned to the front: they are the ears.

Everything that moves is the linkage of elephant.py at other sizes (`grown`). New are the house and how it comes down.
"""

from __future__ import annotations

import functools
import math

import numpy as np

import elephant
from clock import at, turned
from drain import mix
from elephant import SHEET, VIEW, puff
from kit import TAU, aim, apply, curve, move, scale, stuff, turn, unit, v
from still import through

NONE = 1e-4
RIGHT, NEAR = SHEET[:3, 0], unit(SHEET[:3, 2] * v(1, 1, 0))

# The house, in the frame of the body: from front to back, half its width, where its walls begin, how high a course is and how many there are
X0, X1, HALF, FOOT, COURSE, COURSES = -0.42, 1.72, 0.96, 2.95, 0.165, 14
EAVES, RIDGE = FOOT + COURSE * COURSES, 6.3
WINDOWS, SILL, SPRING, WIDE = (0.27, 1.12), 3.42, 4.3, 0.27  # the windows: their middles, lower edge, where the arch begins, half as wide as they are
GATE, LINTEL = 0.4, 4.55  # the opening for the beam: half its width, and where its arch begins
STACK, DRUMS, DRUM = v(2.0, 0.1, 2.62), 7, 0.6  # the stack
RUIN = 4  # so many courses still stand in the end
EARS = {
    1: ((-1.42, -1.78, 2.86), 42.0),
    -1: ((-1.3, 2.05, 3.05), 12.0),
}  # the near one and the far one: the middle, and how far they are turned to the viewer

BIG = elephant.grown(
    MID=0.6,
    LONG=1.92,
    TRUNNION=v(0.25, 0, 4.16),
    SHAFT=v(-1.25, 0, 2.9),
    EAR=1.12,
    OUT=1.0,
    CRANK=0.185,
    ROD=1.12,
    FORE=2.12,
    WRIST=1.5,
    HIND=0.95,
    CYLINDER=0.25 + 0.95 * 0.99,
    HIPS=((-0.62, -0.8), (-0.62, 0.8), (1.66, -0.78), (1.66, 0.78)),
    PIVOT=(1.8, 0, 1.3),
    SKULL=1.26,
    HANG=(-0.2, 0, -0.84),
    TRUNK=1.02,
    FAT=1.14,
    REST={**elephant.REST, "ruin": 0.0, "jolt": 0.0, "light": 1.0, "topple": 0.0},
)


# ---------------------------------------------------------------------------------------------------------------------
# The house
# ---------------------------------------------------------------------------------------------------------------------
def arched(half, low, spring, n=9):
    """The outline of an opening with a round head, from its lower left on."""
    return [(-half, low), *((-half * math.cos(a), spring + half * math.sin(a)) for a in np.linspace(0, math.pi, n)), (half, low)]


def within(x, z, half, low, spring):
    return abs(x) < half and low < z < spring + math.sqrt(max(half * half - x * x, 0))


@functools.lru_cache(maxsize=None)
def masonry():
    """Every brick that can be seen: its course, its middle, its size and its stuff. The gable goes on above the walls."""
    rng = np.random.default_rng(21)
    out = []

    def row(c, z, a, b, across, long=0.33):
        n = max(int(round((b - a) / long)), 1)
        edge = [a, *(a + (k + 0.5 * (c % 2)) * (b - a) / n for k in range(1, n)), b]
        for lo, hi in zip(edge, edge[1:]):
            mat = "band" if c % 5 == 4 else ("brick", "brick2", "brick", "brick3")[int(rng.integers(4))]
            at_, size, open_ = across(z, (lo + hi) / 2, hi - lo - 0.02)
            if not open_:
                out.append((c, at_ + rng.uniform(-0.012, 0.012, 3) * v(1, 1, 0), size, mat))

    def side(z, x, w):
        """Bricks end where a window begins: they jump when the house is hit, and would come through the glass."""
        lo, hi = x - w / 2, x + w / 2
        for m in WINDOWS:
            if SILL < z < SPRING + WIDE:
                half = 0.03 + (WIDE if z < SPRING else math.sqrt(WIDE**2 - (z - SPRING) ** 2))
                if lo < m - half < hi:
                    hi = m - half
                elif lo < m + half < hi:
                    lo = m + half
                elif abs(x - m) < half:
                    hi = lo
        return v((lo + hi) / 2, -HALF, z), (max(hi - lo, 0.02), 0.14, COURSE - 0.02), hi - lo < 0.04

    face = lambda z, y, w: (v(X0, y, z), (0.14, w, COURSE - 0.02), within(y, z, GATE, FOOT + 0.45, LINTEL))
    for c in range(COURSES):
        z = FOOT + (c + 0.5) * COURSE
        long = 0.16 if c % 2 else 0.26
        row(c, z, X0 + long, X1 - long, side)
        row(c, z, -HALF + long, HALF - long, face)
        # Corner stones, long and short in turn
        for x, y in ((X0, -HALF), (X1, -HALF), (X0, HALF)):
            sx, sy = (long, 0.42 - long)
            out.append(
                (
                    c,
                    v(x + (sx / 2 - 0.09) * (1 if x == X0 else -1), y + (sy / 2 - 0.09) * (1 if y < 0 else -1), z),
                    (sx + 0.02, sy + 0.02, COURSE - 0.02),
                    "stone",
                )
            )
    n = int((RIDGE - EAVES) / COURSE)
    for c in range(COURSES, COURSES + n):
        z = FOOT + (c + 0.5) * COURSE
        w = HALF * (1 - (z - EAVES) / (RIDGE - EAVES)) - 0.03
        if w > 0.1:
            row(c, z, -w, w, face)
    return tuple(out)


def gone(p, c, late=0.0):
    """Frames since course `c` gave way; the uppermost goes first."""
    return p["ruin"] - 5.4 - 0.24 * (COURSES + 5 - c) - late


def shown(on, c):
    """Hides a thing by drawing it together at `c`: that has to lie on the sheet, or the check counts it as cut off."""
    return move(*c) @ scale(1 if on else NONE) @ move(*(-c))


def flung(f, m, end, t, high=0.0):
    """The frame of a thing that has let go of its place `m` and comes to lie at `end`, `t` frames after that."""
    if t <= 0:
        return m
    long = 1.4 + 0.9 * math.sqrt(max(m[2, 3] - end[2, 3], 0.1))
    q = min(t / long, 1.0)
    a = mix(m, end, q)
    a[2, 3] = m[2, 3] + (end[2, 3] - m[2, 3]) * q * q + high * math.sin(math.pi * q)
    if q >= 1:
        a[2, 3] += 0.12 * max(0.0, math.sin(math.pi * min((t - long) / 1.5, 1.0)))
    return a


def on_floor(right, near, z, *turns):
    q = RIGHT * right + NEAR * near
    return move(q[0], q[1], z) @ functools.reduce(np.matmul, turns, np.eye(4))


def walls(f, p, body):
    """Bricks on a core of mortar, course by course; in the fall they come down one by one."""
    rng = np.random.default_rng(33)
    for c in range(COURSES):
        z = FOOT + (c + 0.5) * COURSE
        stands = c < RUIN or gone(p, c) <= 0.4
        with f.frame(body, move(0, 0, z), scale(1 if stands else NONE)):
            lo, hi = X0 + 0.02, X1 + 0.02
            f.block("mortar", (hi - lo, 0.1, COURSE + 0.01), ((lo + hi) / 2, -HALF + 0.03, 0))
            f.block("mortar", (hi - lo, 0.1, COURSE + 0.01), ((lo + hi) / 2, HALF - 0.03, 0))
            f.block("mortar", (0.1, 2 * HALF - 0.04, COURSE + 0.01), (hi - 0.05, 0, 0))
            wide = GATE + 0.03
            open_ = within(0, z, GATE, FOOT + 0.45, LINTEL)
            for s in (-1, 1):
                a, b = (wide if open_ else 0.0), HALF - 0.04
                f.block("mortar", (0.1, b - a, COURSE + 0.01), (lo + 0.02, s * (a + b) / 2, 0))
    with f.frame(body, shown(gone(p, COURSES + 2) <= 0, v(0, 0, EAVES))):
        rise = [(-HALF + 0.05, EAVES), (0, RIDGE - 0.06), (HALF - 0.05, EAVES)]
        with f.frame(move(X0 + 0.04, 0, 0), np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])):
            f.plate("mortar", rise, 0.08)
    for c, q, size, mat in masonry():
        t = gone(p, c, rng.uniform(0, 0.9))
        a, right, near, tall, w = (
            rng.uniform(0, 360),
            rng.triangular(-0.3, 1.0, 2.75),
            rng.uniform(0, 1),
            rng.uniform(0, 1),
            v(*rng.uniform(-1, 1, 3)),
        )
        jump = p["jolt"] * rng.uniform(-0.02, 0.1)
        m = body @ move(*q) @ move(*(v(0, -jump, 0) if q[1] < -HALF + 0.03 else v(-jump, 0, 0)))
        if c >= RUIN + (1 if rng.uniform() < 0.4 else 0):
            # A heap before the flank, higher in its middle
            top = 0.62 * max(0.0, 1 - abs(right - 1.25) / 1.6)
            end = on_floor(right, 1.6 + 0.65 * near, 0.12 + top * tall * (1 - 0.6 * near), turn("z", a), turn(unit(w), 24 * tall))
            m = flung(f, m, end, t, 0.5)
        else:
            rng.uniform()
        with f.frame(m):
            f.block(mat, size, bevel=0.015)


def windows(f, p, body):
    """Two tall windows with light behind them. They go down with the wall and go out."""
    lit = p["light"] > 0.5
    stand = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])
    for k, x in enumerate(WINDOWS):
        m = body @ move(x, -HALF - 0.07, 0) @ stand
        t = gone(p, COURSES - 5, 0.6 * k)
        end = on_floor(
            0.6 + 1.3 * k, 2.35 - 0.15 * k, 0.64 + 0.06 * k, turn("z", -36 + 14 * k), turn("x", 58 + 14 * k), turn("z", (24, -30)[k])
        ) @ move(0, -3.95, 0)
        if t > 0:
            m = flung(f, m @ move(0, 3.95, 0), end @ move(0, 3.95, 0), t, 0.3) @ move(0, -3.95, 0)
        with f.frame(m):
            for mat, on in (("glow", lit and p["ruin"] < 9), ("dark", not (lit and p["ruin"] < 9))):
                with f.frame(move(0, 3.9, 0.02), scale(1 if on else NONE), move(0, -3.9, 0)):  # before the bricks, or they show in it
                    f.plate(mat, arched(WIDE, SILL, SPRING), 0.03)
            outer, inner = arched(WIDE + 0.1, SILL, SPRING, 11), arched(WIDE, SILL, SPRING, 11)
            f.plate("stone", outer + inner[::-1], 0.09, 0.03)
            f.block("stone", (2 * WIDE + 0.32, 0.1, 0.2), (0, SILL - 0.04, 0.06), bevel=0.015)
            f.block("frame", (0.045, SPRING + WIDE - SILL, 0.04), (0, (SPRING + WIDE + SILL) / 2, 0.05))
            for y in (SILL + 0.3, SILL + 0.6, SPRING):
                f.block("frame", (2 * WIDE, 0.045, 0.04), (0, y, 0.05))
    # The opening that the beam comes out of
    with f.frame(
        body,
        move(X0 - 0.06, 0, 0),
        np.array([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]]),
        shown(gone(p, COURSES - 4) <= 0, v(0, LINTEL, 0)),
    ):
        outer, inner = arched(GATE + 0.13, FOOT + 0.45, LINTEL, 11), arched(GATE, FOOT + 0.45, LINTEL, 11)
        f.plate("stone", outer + inner[::-1], 0.1, 0.03)
        f.plate("hole", arched(GATE, FOOT + 0.45, LINTEL), 0.02, -0.4)


def roof(f, p, body):
    """Slates on two slopes. When the walls give way it comes down on what is left of them, and its halves slide apart."""
    t = p["ruin"] - 6.2
    q = min(max(t / 3.2, 0.0), 1.0)
    drop = (EAVES - FOOT - RUIN * COURSE - 0.1) * q * q
    drop -= 0.16 * max(0.0, math.sin(math.pi * min(max((t - 3.2) / 1.6, 0), 1)))
    over = 0.2
    long, rise = X1 - X0 + 2 * over, RIDGE - EAVES + 0.12
    for s in (-1, 1):
        slope = math.degrees(math.atan2(rise, HALF + over))
        wide = math.hypot(rise, HALF + over)
        settle = (
            move(0, 0, -drop) @ move(X1, 0, EAVES) @ turn("y", 7 * q) @ turn("x", s * 13 * q) @ move(-X1, 0, -EAVES) @ move(0, s * 0.16 * q, -0.1 * q)
        )
        jump = move(0, 0, 0.07 * p["jolt"])
        # x runs along the ridge, y down the slope
        m = (
            body
            @ jump
            @ settle
            @ move((X0 + X1) / 2, 0, RIDGE + 0.05)
            @ (turn("z", 180) if s > 0 else np.eye(4))
            @ turn("x", slope)
            @ move(0, -wide / 2, 0)
        )
        with f.frame(m):
            f.block("frame", (long, wide, 0.06), (0, 0, -0.03))
            rng = np.random.default_rng(50 + s)
            rows, count = 7, 9
            for r in range(rows):
                y = wide / 2 - (r + 0.5) * wide / rows
                for k in range(count + r % 2):
                    lo, hi = max(k - 0.5 * (r % 2), 0) / count, min(k + 1 - 0.5 * (r % 2), count) / count
                    mat = ("slate", "slate2", "slate", "slate3")[int(rng.integers(4))]
                    with f.frame(move(((lo + hi) / 2 - 0.5) * long, y, 0.03 + rng.uniform(0, 0.015)), turn("x", 5)):
                        f.block(mat, ((hi - lo) * long - 0.02, wide / rows * 1.12, 0.045))
        with f.frame(body, jump, settle):
            f.beam("stone", (X0 - over, s * (HALF + over), EAVES - 0.06), (X0 - over, 0, RIDGE + 0.06), 0.1, 0.2, up=(0, 0, 1), bevel=0.015)
            if s < 0:
                f.beam("lead", (X0 - over - 0.02, 0, RIDGE + 0.13), (X1 + over, 0, RIDGE + 0.13), 0.2, 0.12, bevel=0.03)
                with f.frame(move(X0 - over, 0, RIDGE + 0.16)):
                    f.lathe(
                        "brass",
                        [(0.1, 0), (0.12, 0.05), (0.05, 0.12), (0.05, 0.24), (0.12, 0.34), (0.1, 0.44), (0.03, 0.52), (0.02, 0.78), (0.005, 0.8)],
                        16,
                    )


def drum_end(k):
    """Where the pieces of the stack come to lie."""
    right, near, z, way, lean = (
        (1.5, -0.6, 2.4, 0, 6),
        (2.5, 1.0, 0.4, 30, 88),
        (1.9, 1.75, 0.38, -10, 90),
        (0.35, 2.05, 0.38, 60, 90),
        (2.6, 1.6, 0.36, 80, 90),
        (1.3, 2.3, 0.36, 20, 90),
        (2.1, 2.3, 0.36, -50, 90),
    )[k]
    return on_floor(right, near, z, turn("z", way), turn("y", lean)) @ move(0, 0, -DRUM / 2)


def stack(f, p, body):
    """The stack, in drums of brick with a cap of stone. It goes first: it leans over, breaks, and comes down in pieces."""
    foot = body @ move(*STACK)
    for k in range(DRUMS):
        r0, r1 = (0.4 - 0.022 * (k + e) for e in (0, 1))
        m = foot @ turn("x", 0.8 * p["topple"] * k) @ turn("y", 1.6 * p["topple"] * k) @ move(0, 0, k * DRUM)
        t = p["ruin"] - 2.6 - 0.35 * (DRUMS - k)
        if t > 0 and k > 0:
            m = flung(f, m, drum_end(k), t, 0.2)
        with f.frame(m):
            f.lathe("mortar", [(r0 - 0.16, 0.01), (r0 - 0.025, 0.01), (r1 - 0.025, DRUM - 0.01), (r1 - 0.16, DRUM - 0.01)], 24)
            f.lathe("hole", [(r1 - 0.15, DRUM - 0.03), (0.02, DRUM - 0.03)], 16)
            rng = np.random.default_rng(70 + k)
            for c in range(4):
                z0, z1 = c * DRUM / 4 + 0.008, (c + 1) * DRUM / 4 - 0.008
                a0 = r0 + (r1 - r0) * c / 4
                n = 9
                for i in range(n):
                    lo, hi = ((i + e + 0.5 * (c % 2)) / n * TAU + g for e, g in ((0, 0.025), (1, -0.025)))
                    w = [(q, r, z) for r, z in ((a0, z0), (a0 - 0.005, z1), (a0 - 0.12, z0), (a0 - 0.12, z1)) for q in (lo, (lo + hi) / 2, hi)]
                    pts = [(r * math.cos(q), r * math.sin(q), z) for q, r, z in w]
                    quads = [(0, 1, 4, 3), (1, 2, 5, 4), (3, 4, 10, 9), (4, 5, 11, 10), (6, 7, 1, 0), (7, 8, 2, 1), (6, 0, 3, 9), (2, 8, 11, 5)]
                    mat = "band" if (k * 4 + c) % 6 == 5 else ("brick", "brick2", "brick3")[int(rng.integers(3))]
                    f.add(mat, pts, [t_ for a, b, d, e in quads for t_ in ((a, b, d), (a, d, e))])
            if k == DRUMS - 1:
                f.lathe(
                    "stone",
                    [
                        (r1 - 0.1, DRUM - 0.14),
                        (r1 + 0.06, DRUM - 0.12),
                        (r1 + 0.14, DRUM),
                        (r1 + 0.14, DRUM + 0.1),
                        (r1 + 0.02, DRUM + 0.14),
                        (r1 + 0.02, DRUM + 0.24),
                        (r1 - 0.1, DRUM + 0.24),
                        (r1 - 0.1, DRUM),
                    ],
                    28,
                )
            if k == 0:
                f.lathe("stone", [(r0 - 0.05, -0.12), (r0 + 0.12, -0.12), (r0 + 0.12, 0.05), (r0, 0.12)], 28)


def ears(f, p, body, beam):
    """The two flywheels, their brackets, and the rods that drive them from the tail of the beam."""
    deg = p["crank"] if p["spin"] is None else p["spin"]
    crank, out = BIG["CRANK"], BIG["OUT"]
    for (k, (c, way)), sway in zip(EARS.items(), p["sway"]):
        a = math.radians(way)
        m = body @ aim(c, (-math.cos(a), -math.sin(a), 0))
        with f.frame(m):
            with f.frame(move(0, 0, -out)):
                BIG["ear"](f, k * deg, 1)
            f.lathe("brass", [(0.05, -0.34), (0.26, -0.34), (0.26, -0.18), (0.05, -0.18)], 22)
        with f.frame(body):
            f.tube(
                "hide2",
                curve([v(*c) + v(math.cos(a), math.sin(a), 0) * 0.3, v(*c) + v(0.4, -0.45 * (c[1] + k * 0.4), -0.2), (-0.35, -k * 0.86, 2.2)], 12),
                [0.13, 0.16, 0.2],
                14,
            )
        top = at(beam, -BIG["WRIST"], -k * 1.77, 0)
        low = (m @ turn("z", k * deg) @ v(crank, 0, 0.44, 1))[:3]
        if p["broken"] > 0:
            low = top + turn("y", sway)[:3, :3] @ v(0, 0, -1.1)
        BIG["pitman"](f, top, low)


def tusks(f, p):
    """Grown out, and shod with brass where they have worn. On the floor they lie and do not go through it."""
    for s in (-1, 1):
        way = curve([(-0.32, s * 0.32, -0.42), (-0.7, s * 0.52, -0.84), (-1.2, s * 0.6, -0.92), (-1.62, s * 0.5, -0.6), (-1.8, s * 0.34, -0.2)], 30)
        r = np.interp(np.linspace(0, 1, 30), (0, 0.3, 0.75, 1), (0.17, 0.16, 0.11, 0.05))
        on = apply(f.at, way)
        on[:, 2] = np.maximum(on[:, 2], r * BIG["SKULL"] + 0.13)
        way = apply(np.linalg.inv(f.at), on)
        f.tube("ivory", way, list(r), 18)
        for i, w in ((2, 0.17), (12, 0.14), (23, 0.1)):
            turned(f, "brass", way[i], way[i] + unit(way[i + 1] - way[i - 1]) * 0.14, [(w, 0), (w + 0.045, 0.2), (w + 0.045, 0.8), (w, 1)], 18)


def house(f, p, body, beam, skull):
    with f.frame(body):
        f.block("stone", (X1 - X0 + 0.5, 2 * HALF + 0.42, 0.13), ((X0 + X1) / 2, 0, FOOT - 0.06), bevel=0.03)
        f.block("hide2", (X1 - X0 + 0.36, 2 * HALF + 0.3, 0.16), ((X0 + X1) / 2, 0, FOOT - 0.2), bevel=0.03)
        # Straps around the body hold it
        for x in (0.02, 1.26):
            way = [(x, -math.cos(a) * 1.2, 1.98 + 0.9 * math.sin(a)) for a in np.linspace(-0.5, 1.1, 9)]
            f.ribbon("brass", way, 0.16, 0.05, side=(1, 0, 0))
    walls(f, p, body)
    windows(f, p, body)
    roof(f, p, body)
    stack(f, p, body)
    ears(f, p, body, beam)


def no_ears(f, p, deg):
    """They are built with the house."""


def boss(**change):
    return BIG["elephant"](tusks=tusks, coat=house, nose=BIG["rings"], ears=no_ears, rods=(), **change)


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def mouth(p):
    """Where the smoke comes out."""
    return tuple((BIG["bones"](p)[0] @ v(*(STACK + v(0, 0, DRUMS * DRUM + 0.3)), 1))[:3].tolist())


def smoke(p, i, size=0.42):
    """Three clouds, one after another, so that a loop closes."""
    w = mouth(p)
    return tuple((w, (i / 24 + k / 3) % 1.0, size, 0.75, 0.62, 24) for k in range(3))


def idle(i):
    p = BIG["idle"](i)
    return {**p, "puffs": smoke({**BIG["REST"], **p}, i)}


START = {**BIG["START"], **idle(0)}
BIG["START"] = START


def hit(i):
    """The elephant's own; the bricks jump, and the light goes out for a moment."""
    p = BIG["hit"](i)
    w = mouth({**START, **p})
    return {
        **p,
        "jolt": {1: 1.0, 2: 0.7, 3: 0.3, 4: 0.1}.get(i, 0.0),
        "light": 0.0 if i in (1, 3) else 1.0,
        "puffs": (
            *(smoke(START, 0) if i in (0, 7) else [(q[0], min(q[1] + 0.05 * i, 0.99), q[2] * (1 - i / 8), *q[3:]) for q in smoke(START, 0)]),
            puff(i, 0.5, 6.8, w, 0.6, 0.3, 0.5, 60),
            puff(i, 0.8, 6.9, w, 0.4, -0.7, 0.4, 150),
        ),
    }


def strike(i):
    """It rears, house and all, with the trunk over its head. The trunk comes down like a beam, straight at the hero, and then all of the weight."""
    c = START["crank"]
    still = (0.0, 0.0, 0.0, 0.0)
    low = dict(
        body=(0.12, 0.0, -0.1),
        pitch=-2.5,
        crank=c + 45,
        nod=-4.0,
        lids=(0.44, 0.38),
        gaze=(0.3, 0.0),
        aside=20.0,
        tail=(-8.0, -8.0),
        trunk=(10.0, -14.0, -24.0, 0.0, 70.0, 140.0, 190.0),
        long=2.3,
    )
    rear = dict(
        body=(0.05, 0.0, -0.06),
        pitch=12.0,
        twist=-2.0,
        crank=c - 95,
        nod=12.0,
        lids=(0.0, 0.0),
        gaze=(0.4, 0.2),
        lip=26.0,
        aside=28.0,
        tail=(-10.0, -14.0),
        trunk=(92.0, 128.0, 165.0, 176.0, 150.0, 104.0, 70.0),
        long=2.2,
        feet=((-0.22, 0.0, 0.6, 26.0), (-0.1, 0.06, 0.42, 20.0), still, still),
    )
    top = {**rear, "pitch": 14.0, "crank": c - 112, "trunk": (92.0, 134.0, 182.0, 206.0, 180.0, 120.0, 70.0), "nod": 14.0, "long": 2.15}
    whip = dict(
        body=(-0.16, 0.05, -0.04),
        pitch=7.0,
        twist=-5.0,
        crank=c - 30,
        nod=6.0,
        lids=(0.1, 0.1),
        gaze=(0.4, 0.0),
        lip=26.0,
        aside=30.0,
        tail=(-4.0, 4.0),
        trunk=(100.0, 138.0, 160.0, 150.0, 120.0, 90.0, 70.0),
        long=2.2,
        feet=((-0.56, 0.12, 0.42, 16.0), (-0.46, 0.16, 0.3, 10.0), still, still),
    )
    reach = dict(
        body=(-0.34, 0.08, -0.08),
        pitch=0.0,
        twist=-7.0,
        crank=c + 50,
        nod=4.0,
        lids=(0.16, 0.14),
        gaze=(0.4, -0.1),
        lip=22.0,
        aside=33.0,
        tail=(-20.0, -16.0),
        trunk=(92.0, 108.0, 112.0, 102.0, 92.0, 86.0, 84.0),
        long=2.36,
        feet=((-0.64, 0.16, 0.12, 6.0), (-0.56, 0.2, 0.06, 4.0), still, still),
    )
    slam = {
        **reach,
        "body": (-0.42, 0.1, -0.16),
        "pitch": -5.0,
        "crank": c + 66,
        "nod": 0.0,
        "trunk": (90.0, 92.0, 74.0, 42.0, 18.0, 2.0, -6.0),
        "long": 2.5,
        "feet": ((-0.66, 0.2, 0.0, 0.0), (-0.6, 0.24, 0.0, 0.0), still, still),
    }
    press_on = {
        **slam,
        "body": (-0.42, 0.1, -0.2),
        "pitch": -5.5,
        "crank": c + 74,
        "nod": -2.0,
        "lids": (0.6, 0.5),
        "trunk": (58.0, 42.0, 16.0, 2.0, 12.0, 60.0, 100.0),
        "tail": (10.0, 12.0),
        "long": 2.3,
    }
    back = dict(
        body=(-0.22, 0.05, -0.08),
        pitch=-1.5,
        twist=-3.0,
        crank=c + 34,
        nod=2.0,
        lids=(0.4, 0.34),
        aside=18.0,
        long=2.85,
        tail=(8.0, 6.0),
        trunk=(38.0, 14.0, -4.0, -6.0, 16.0, 84.0, 122.0),
        feet=((-0.3, 0.1, 0.1, 6.0), (-0.3, 0.12, 0.0, 0.0), still, still),
    )
    p = elephant.play(i, START, [(0, {}), (2, low), (4, rear), (5, top), (6, whip), (7, reach), (8, slam), (9, press_on), (11, back), (13, {})])
    w = mouth({**START, **p})
    old = smoke(START, 0)
    return {
        **p,
        "jolt": {8: 0.8, 9: 0.5, 10: 0.2}.get(i, 0.0),
        "tear": START["tear"] if i in (0, 13) else 0.999,
        "puffs": (
            *(old if i in (0, 13) else [(q[0], min(q[1] + 0.05 * i, 0.99), q[2] * max(1 - i / 8, 0), *q[3:]) for q in old]),
            puff(i, 2.5, 9, w, 0.6, 0.5, 0.35, 40),
            puff(i, 7.4, 12, "trunk", 0.5, 0.5, 0.7, 60),
        ),
    }


def fall(i):
    """The rods come off, the stack leans and breaks, and the house falls in around the engine. It kneels under it, and the light goes out."""
    p = BIG["fall"](i)
    x, y, z = p["body"]
    p["body"] = (
        x,
        y,
        z + through([(0, 0.0), (3, 0.0), (6, 0.31), (15, 0.31)], i),
    )  # its head is larger than that of the elephant and lies on the floor sooner
    old = smoke(START, 0)
    dust = [
        (1.9, 0.5, 4.0, 0.5, 0.7, 40),
        (0.9, 2.6, 0.6, -0.5, 0.7, 140),
        (2.3, 2.4, 0.5, 0.4, 0.8, 50),
        (0.6, 0.4, 3.6, -0.3, 1.0, 100),
        (1.6, 3.0, 0.4, 0.2, 0.4, 20),
    ]
    times = ((3.6, 9.0, 0.6), (7.0, 13.0, 0.66), (6.2, 12.4, 0.56), (6.6, 13.4, 0.8), (9.0, 14.8, 0.5))
    clouds = tuple(
        puff(i, a, b, tuple((RIGHT * x + NEAR * y + v(0, 0, z)).tolist()), size, right, up, lean)
        for (x, y, z, right, up, lean), (a, b, size) in zip(dust, times)
    )
    return {
        **p,
        "ruin": float(i),
        "topple": through([(0, 0.0), (1, 0.6), (2, 0.3), (3, 1.3), (5, 4.0), (15, 4.0)], i),
        "jolt": {1: 0.8, 2: 0.4, 3: 0.2, 4: 0.3, 5: 0.6}.get(i, 0.0),
        "light": 0.0 if i in (1, 5) or i > 6 else 1.0,
        "puffs": old if i == 0 else clouds,
    }


STUFFS = {
    **elephant.STUFFS,
    "hide": stuff((196, 208, 236), (36, 38, 70), 1.0, 0.36),
    "hide2": stuff((136, 150, 196), (26, 28, 56), 1.0, 0.42),
    "lid": stuff((212, 220, 240), (36, 38, 70), 1.0, 0.28),
    "flute": stuff((116, 126, 168), (36, 38, 70), 1.0, 0.0, 0.5),
    "rim": stuff((212, 62, 56), (80, 10, 18), 1.0, 0.4),
    "ear": stuff((248, 178, 74), (96, 48, 8), 1.0, 0.32),
    "brick": stuff((246, 204, 130), (88, 52, 22), 1.0, 0.36, 0.7),
    "brick2": stuff((226, 172, 106), (80, 42, 20), 1.0, 0.4, 0.7),
    "brick3": stuff((254, 226, 166), (94, 60, 28), 1.0, 0.3, 0.7),
    "band": stuff((220, 100, 72), (76, 20, 18), 1.0, 0.36, 0.7),
    "mortar": stuff((156, 126, 98), (62, 42, 32), 1.0, 0.2, 0.6),
    "stone": stuff((250, 238, 212), (76, 62, 62), 0.85, 0.28, 0.9),
    "slate": stuff((112, 134, 178), (22, 28, 56), 1.0, 0.36, 0.7),
    "slate2": stuff((90, 108, 154), (18, 22, 48), 1.0, 0.4, 0.7),
    "slate3": stuff((142, 164, 202), (28, 36, 64), 1.0, 0.3, 0.7),
    "lead": stuff((196, 206, 224), (38, 44, 68), 1.0, 0.34),
    "frame": stuff((66, 58, 74), (18, 14, 24), 1.0, 0.4, 0.8),
    "dark": stuff((70, 62, 92), (18, 14, 28), 1.0, 0.4, 0.8),
}

FOES = {
    "elephant_boss": dict(make=boss, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(58, 40, 22), stuffs=STUFFS, boss=True, **VIEW)
}
