"""The Junction: three sewers of three ages that have grown together in one chamber. Each has a mouth, a gate and a lantern of its own, and they
blink one after another; but they swallow together, and what comes out comes out of all three at once.

A tunnel is the Wandering Drain of drain.py at another size and in other bricks: its last rings, its collar, a gate, the lantern. New are the
chamber that they come out of, and how all of it falls in.
"""

from __future__ import annotations

import math

import numpy as np

from drain import (
    FLAT,
    OPEN,
    RINGS,
    SHEET,
    VIEW,
    Spine,
    brick,
    collar,
    drops,
    floor,
    front,
    gate,
    girth,
    land,
    lantern,
    loft,
    moved,
    penstock,
    pool,
    ring,
    trickle,
)
from drain import STUFFS as DRAIN
from kit import LETTERS, TAU, curve, move, scale, stuff, turn, unit, v
from steam import drift, wisp
from still import play, through
from wraith import Wash, strand

NONE = 1e-5
BED = (1.0, 0.5)  # where the middle of the chamber is
# The chamber from the floor up: height and radius of every joint between two courses
WALL = (
    (0.0, 2.3),
    (0.34, 2.34),
    (0.68, 2.34),
    (1.02, 2.32),
    (1.36, 2.26),
    (1.7, 2.14),
    (2.04, 1.95),
    (2.36, 1.7),
    (2.66, 1.38),
    (2.92, 0.98),
    (3.1, 0.5),
)
SOUND = 4  # so many courses still stand in the end

# For each tunnel: its size, how many rings of it are seen, how its stuffs are named, its gate,
# when it lets go in the fall and how much later each ring does
SIZE, SEEN, DRESS = (1.06, 0.82, 0.76), (22, 8, 13), ("", "red ", "slate ")
SLUICE = (gate, penstock, gate)
FIRST, NEXT = (6.6, 3.9, 2.0), (0.22, 0.28, 0.24)
STAYS = (5, 2, 3)  # rings next to the chamber that do not come down
KEYS = ("way", "mouth", "look", "gate", "jam", "lamp", "lit", "swell", "trickle")

TUNNELS = (
    dict(
        way=((2.3, 1.1, 0.9), (3.1, 1.1, 2.0), (3.35, 0.95, 3.7), (2.9, 0.85, 5.35), (1.85, 0.7, 6.4), (0.65, 0.2, 6.42)),
        mouth=(-0.75, -1.1, 4.75),
        look=(60.0, -10.0, 4.0),
        gate=0.46,
        trickle=1.0,
    ),
    dict(way=((0.9, 0.0, 1.25), (0.0, -0.2, 1.6), (-0.9, -0.45, 1.95)), mouth=(-2.75, -1.55, 1.78), look=(46.0, -6.0, -6.0), gate=0.4, trickle=0.8),
    dict(
        way=((1.6, -0.5, 1.0), (2.75, -0.95, 1.15), (3.5, -1.35, 2.0), (3.45, -1.6, 3.2), (2.7, -1.85, 3.75)),
        mouth=(1.6, -2.5, 3.0),
        look=(64.0, -8.0, 8.0),
        gate=0.5,
        trickle=0.0,
    ),
)
REST = {
    f"{k}{n}": t.get(k, d)
    for n, t in enumerate(TUNNELS)
    for k, d in dict(way=0, mouth=0, look=0, gate=0, jam=0.0, lamp=(0.0, 0.0), lit=1.0, swell=(0.0, 0.0), trickle=0).items()
}
REST |= dict(
    shift=0.0,
    run=0.0,
    ripple=((0.0, 0.0),) * 3,  # bricks that jump, in every tunnel: where, and how far
    heave=0.0,  # how much wider the chamber is than at rest
    shock=0.0,  # how far its bricks jump out
    down=0.0,  # frames since it began to come down
    wide=1.0,  # the puddles
    pour=(0.0,) * 4,  # the water of all three: how far its head has come, where its end is, how thick it is, how far it has sunk
    pool=(0.0, 0.0),
    splash=((0, 0, 0, 0, 0),) * 3,
    crumbs=0.0,
    live=0.0,
    steam=(),
)


class Patched(Wash):
    """`dress` goes before the name of every stuff that a tunnel has of its own."""

    dress = ""

    def add(self, mat, *a, **k):
        return super().add(self.dress + mat if self.dress and mat in OWN else mat, *a, **k)


# ---------------------------------------------------------------------------------------------------------------------
# The chamber
# ---------------------------------------------------------------------------------------------------------------------
JOIN = {
    "J": ([[(0.4, 1), (0.4, 0.25), (0.33, 0.06), (0.18, 0), (0.05, 0.08), (0, 0.24)]], 0.42),
    "U": ([[(0, 1), (0, 0.28), (0.08, 0.07), (0.28, 0), (0.48, 0.07), (0.56, 0.28), (0.56, 1)]], 0.56),
    "C": ([[(0.55, 0.8), (0.42, 0.96), (0.28, 1), (0.08, 0.83), (0, 0.5), (0.08, 0.17), (0.28, 0), (0.42, 0.04), (0.55, 0.2)]], 0.56),
    "I": ([[(0.06, 0), (0.06, 1)]], 0.12),
}


def written(f, mat, text, high, weight=0.2, gap=0.26):
    """`text` around x = 0, as an object that the brush writes."""
    signs = [JOIN.get(c) or LETTERS[c] for c in text]
    x = -(sum(w for _, w in signs) + gap * (len(signs) - 1)) * high / 2
    with f.named("print"):
        for strokes, wide in signs:
            for line in strokes:
                for a, b in zip(line, line[1:]):
                    a, b = (v(x + q[0] * high, (q[1] - 0.5) * high) for q in (a, b))
                    d = unit(np.append(b - a, 0))[:2] * weight * high / 2
                    s = v(-d[1], d[0])
                    f.plate(mat, [a - d - s, b + d - s, b + d + s, a - d + s], 0.02)
            x += (wide + gap) * high


def upon(p, i, z):
    """The frame of the joint at height `z` of course `i`. When it falls in, what is above the sound courses drops on them in a heap."""
    x, y = BED
    here = move(x, y, z)
    late = p["down"] - 6.2 - 0.28 * (len(WALL) - 2 - i)
    if i < SOUND or late <= 0:
        return here
    rng = np.random.default_rng(300 + i)
    n = i - SOUND
    a = rng.uniform(0, TAU)
    end = move(x + 0.14 * n * math.cos(a), y - 0.1 * n, WALL[SOUND][0] + 0.13 * n + (z - WALL[i][0]) * 0.8 - 0.1) @ turn(
        v(math.cos(a), math.sin(a), 0), 5 + 1.6 * n
    )
    return land(here, end, z - end[2, 3], late)


def chamber(f, p):
    """Courses of brick in the three colors of the tunnels, an iron lid, and the plate with the name."""
    m0 = [upon(p, i, WALL[i][0]) for i in range(len(WALL) - 1)]
    m1 = [upon(p, i, WALL[i + 1][0]) for i in range(len(WALL) - 1)]
    for i, (e0, e1) in enumerate(zip(m0, m1)):
        rng = np.random.default_rng(200 + i)
        big = 1 + p["heave"] * (0.4 + 0.6 * math.sin(math.pi * (i + 0.5) / 9))
        r0, r1 = WALL[i][1] * big, WALL[i + 1][1] * big
        part = loft(f, "mortar", e0 @ move(0, 0, -0.02), e1 @ move(0, 0, 0.02), r0 - 0.05, r1 - 0.05, segs=40)
        loft(f, "mortar", e1 @ move(0, 0, 0.02), e1 @ move(0, 0, 0.02), r1 - 0.05, max(r1 - 0.3, 0.02), part=part, segs=40)
        n = max(int(round(math.pi * (WALL[i][1] + WALL[i + 1][1]) / 0.62)), 8)
        for k in range(n):
            a0, a1 = ((k + q + 0.5 * (i % 2)) / n * TAU for q in (0, 1))
            q = rng.random()
            f.dress = "" if q < 0.62 else "red " if q < 0.84 else "slate "
            mat = "blue" if i % 4 == 3 else ("stock", "stock2", "stock", "stock3")[int(rng.integers(4))]
            f.dress = "" if mat == "blue" else f.dress
            out = rng.uniform(-0.01, 0.03) + p["shock"] * (0.1 + 0.25 * rng.random()) * (k % 2)
            g = 0.012 / max(r0, 0.4)
            brick(f, mat, e0 @ move(0, 0, 0.013), e1 @ move(0, 0, -0.013), r0 + out, max(r1 + out, 0.3), a0 + g, a1 - g, 0.2)
        f.dress = ""
    with f.frame(m1[-1]):
        f.lathe("iron", [(0.72, -0.12), (0.74, 0.02), (0.6, 0.06), (0.6, 0.12), (0.2, 0.14), (0.05, 0.14)], 32)
        f.rivets("brass", [(0.66 * math.cos(a), 0.66 * math.sin(a), 0.04) for a in np.arange(8) / 8 * TAU], 0.05)
    # The plate hangs by one nail in the end
    a = math.radians(-104)
    c = v(BED[0] + math.cos(a) * 2.42, BED[1] + math.sin(a) * 2.42, 1.06)
    face = np.eye(4)
    face[:3, 0], face[:3, 1], face[:3, 2], face[:3, 3] = (-math.sin(a), math.cos(a), 0), (0, 0, 1), (math.cos(a), math.sin(a), 0), c
    askew = through([(6, 0.0), (8, 21.0), (9, 8.0), (10, 18.0), (12, 13.0), (15, 15.0)], p["down"])
    jump = 0.1 * p["shock"] + 2.42 * p["heave"]
    with f.frame(face, move(1.25, 0.22, jump), turn("z", askew), move(-1.25, -0.22, 0)):
        f.block("iron", (2.86, 0.7, 0.1), bevel=0.03)
        f.block("enamel", (2.7, 0.55, 0.08), (0, 0, 0.04), bevel=0.02)
        for s in (-1, 1):
            f.rivets("brass", [(s * 1.34, 0.24, 0.05)], 0.07)
        with f.frame(move(0, 0, 0.1)):
            written(f, "letter", "JUNCTION", 0.34)


# ---------------------------------------------------------------------------------------------------------------------
# The tunnels
# ---------------------------------------------------------------------------------------------------------------------
# Where the faces come to lie
BEDS = tuple(
    front(dict(mouth=m, look=k))
    for m, k in (((-0.3, -2.35, 1.42), (60.0, 20.0, 10.0)), ((-3.0, -1.75, 1.2), (46.0, 22.0, -12.0)), ((2.55, -2.75, 0.98), (74.0, 26.0, 14.0)))
)


def heap(n, m):
    """Where the ring that is `m` places behind the face of tunnel `n` comes to lie: its place, how far it leans (90 is flat), and which way."""
    if n == 0:
        if m < 4:
            return 0.35 + 0.42 * m, -1.95 + 0.16 * m, 0.0, 26 + 5 * m, 34 - 5 * m
        # Some of it on what is left of the chamber, the rest beside it
        return (
            (0.3, 0.1, 1.5, 84, 0),
            (0.4, 0.2, 1.86, 82, 40),
            (0.2, 0.3, 2.2, 80, 100),
            (1.8, 0.35, 1.55, 82, 60),
            (1.7, 0.5, 1.9, 85, 20),
            (1.2, 0.6, 2.4, 70, 200),
            (3.25, -0.2, 0.0, 87, 0),
            (3.3, -0.1, 0.36, 85, 50),
            (3.2, -0.2, 0.74, 84, 110),
            (3.3, 0.0, 1.1, 82, 20),
            (3.2, 0.9, 0.0, 30, -80),
            (3.3, 0.7, 0.0, 60, 170),
            (3.1, 1.0, 0.0, 20, -80),
        )[min(m - 4, 12)]
    if n == 1:
        return -2.3 + 0.4 * m, -1.2 + 0.14 * m, 0.0, 26 + 6 * m, 30 - 4 * m
    return (
        (3.0, -2.3, 0.0, 40, 30),
        (3.4, -1.9, 0.0, 62, 20),
        (3.55, -1.4, 0.0, 87, 0),
        (3.5, -1.4, 0.28, 85, 40),
        (3.45, -1.3, 0.56, 82, 100),
        (2.2, -1.9, 0.0, 70, 60),
        (1.9, -2.0, 0.0, 86, 0),
        (1.95, -1.9, 0.28, 80, 90),
        (3.3, -1.2, 0.9, 76, 30),
        (3.4, -0.8, 0.0, 30, -70),
    )[min(m, 9)]


def lying(n, m, k):
    x, y, z, lean, way = heap(n, m)
    a, b = math.radians(lean), math.radians(way)
    ahead = v(-math.cos(b), -math.sin(b), 0)
    out, up = ahead * math.cos(a) - v(0, 0, math.sin(a)), ahead * math.sin(a) + v(0, 0, math.cos(a))
    e = np.eye(4)
    e[:3, 0], e[:3, 1], e[:3, 2] = np.cross(up, out), up, out
    e[:3, 3] = (x, y, z + girth((k + 0.5) / RINGS) * SIZE[n] * math.cos(a) + FLAT * SIZE[n] / 2 * math.sin(a))
    return e


MOSS = (
    ((9, 70, 0.22), (8, 95, 0.24), (10, 110, 0.18), (5, 120, 0.24), (4, 100, 0.2), (3, 150, 0.2), (7, 140, 0.18)),
    ((3, 80, 0.2), (2, 110, 0.18), (4, 60, 0.15)),
    ((5, 80, 0.18), (3, 110, 0.2), (2, 130, 0.18), (6, 60, 0.14)),
)


def tunnel(f, p, n):
    """Tunnel `n`, from the chamber to its mouth. Returns the frame of that."""
    size, seen = SIZE[n], SEEN[n]
    q = {
        **{k: p[f"{k}{n}"] for k in KEYS},
        "run": (p["run"] + n / 3) % 1.0,
        "pupil": (0.0, 0.0),
        "puddle": (*PUDDLES[n], p["wide"] * (0.8 if n < 2 else NONE)),
    }
    face = front(q)
    line = Spine(q["way"], face @ scale(size))
    f.dress = DRESS[n]
    where, much = p["ripple"][n]
    for j in range(seen):
        k, m = RINGS - seen + j, seen - 1 - j
        s = (j + 0.5) / seen
        big = size * (1 + q["swell"][1] * math.exp(-(((s - q["swell"][0]) / 0.16) ** 2)))
        rng = np.random.default_rng(90 + k + 40 * n)
        w = turn("z", 2.2 * p["shift"] * (1 if k % 2 else -1)) @ move(*(rng.uniform(-0.02, 0.02, 2)), 0)
        e0, e1 = line.at(j / seen) @ w, line.at((j + 1) / seen) @ w
        t = p["down"] - FIRST[n] - NEXT[n] * m
        if t > 0 and j >= STAYS[n]:
            end = lying(n, m, k)
            high = (e0[2, 3] + e1[2, 3]) / 2 - end[2, 3]
            e0, e1 = (land(e, end @ move(0, 0, c * FLAT * size / 2), high, t) for e, c in ((e0, -1), (e1, 1)))
        ring(f, k, e0, e1, big, much * math.exp(-(((s - where) / 0.14) ** 2)))
        for i, (at, a, wide) in enumerate(MOSS[n]):
            if at == j:
                c = e0.copy()
                c[:3, 3] = (e0[:3, 3] + e1[:3, 3]) / 2
                with f.frame(c, turn("z", a), move(girth((k + 0.5) / RINGS) * big + 0.01, 0, 0.04 * (i % 3 - 1))):
                    f.ball("moss", (0, 0, 0), (0.08, wide, wide * 0.8), 12)
                    f.ball("moss2", (0.03, wide * 0.5, wide * 0.45), (0.07, wide * 0.5, wide * 0.45), 10)
    face = land(face, BEDS[n], face[2, 3] - BEDS[n][2, 3], p["down"] - FIRST[n])
    q["hang"] = (
        math.degrees(math.asin(face[2, 2])),
        math.degrees(math.atan2(-face[2, 0], face[2, 1])),
        math.degrees(math.atan2(-face[1, 2], -face[0, 2])),
    )
    face = face @ scale(size)
    with f.frame(face):
        collar(f)
        SLUICE[n](f, q)
        lantern(f, q)
    trickle(f, q, face)
    f.dress = ""
    return face


def landing(n):
    """Where the water of a tunnel comes to the floor."""
    m = front(dict(mouth=REST[f"mouth{n}"], look=REST[f"look{n}"])) @ scale(SIZE[n])
    q = (m @ v(0, -OPEN, 0.42 + 0.28, 1))[:3]
    return float(q[0]), float(q[1])


PUDDLES = tuple(landing(n) for n in range(3))


MEET = v(-3.55, -2.3, 2.3)  # where the three waters become one


def voice(f, p, faces):
    """What they have swallowed comes back: a column out of every mouth, bent to one place, and there one head of foam."""
    head, back, much, sunk = p["pour"]
    on = much > 0 and head > back
    head, back, much = (head, back, much) if on else (1.0, 0.0, 1.0)
    rng = np.random.default_rng(12)
    with f.shaped(floor), f.frame(np.eye(4) if on else move(0, 0, 1) @ scale(NONE)):
        for n, face in enumerate(faces):
            size = SIZE[n] * (1.0, 1.0, 0.86)[n]
            d = unit(face[:3, 2])
            a = face[:3, 3] - unit(face[:3, 1]) * 0.24 * size
            c = MEET + v(*((0.1, 0.1, 0.5), (0.0, 0.2, -0.45), (0.25, -0.2, 0.05))[n])
            b = a + d * np.linalg.norm(c - a) * 0.5
            go = lambda q: a * (1 - q) ** 2 + b * 2 * q * (1 - q) + c * q * q - v(0, 0, sunk * q)
            q = np.linspace(back, head, 41)
            path = np.array([go(w) for w in q])
            nose = np.sqrt(np.clip(1 - np.clip((q - (head - 0.12)) / 0.125, 0, 1) ** 2, 0, 1))
            end = np.ones(41) if back <= 0 else np.clip((q - back) / 0.4, 0, 1) ** 0.7
            r = np.maximum(size * (0.55 + 0.22 * q) * nose * end * much, 0.004)
            strand(f, "water", path, r, 1.0, 7, 0.13, 0.5 * q, 36, fixed=True)
            side = unit(np.cross(c - a, (0, 0, 1)))
            up = unit(np.cross(side, c - a))
            for i, (t, q0, q1, wide) in enumerate(
                ((160, 0.02, 0.7, 0.055), (120, 0.2, 0.92, 0.07), (195, 0.12, 0.85, 0.06), (225, 0.05, 0.6, 0.055))
            ):
                u = np.linspace(back + (head - back) * q0, back + (head - back) * q1, 16)
                w = math.radians(t) + 0.5 * (u - u[0])
                pts = [go(k) + (side * math.cos(j) + up * math.sin(j)) * float(np.interp(k, q, r)) * 1.02 for k, j in zip(u, w)]
                f.tube("foam" if i % 2 else "water2", pts, wide * np.sin(np.linspace(0.12, math.pi - 0.05, 16)) * much, 8)
            # Foam at the head, and from some lumps a thin finger that curls over
            way = unit(go(head) - go(head - 0.15))
            side = unit(np.cross(way, (0, 0, 1)))
            up = np.cross(side, way)
            full = 0.7 + 0.5 * head
            for i in range(13):
                t = (i + rng.uniform(-0.3, 0.3)) / 9 * TAU
                o = (side * math.cos(t) + up * math.sin(t)) * much * size
                k = rng.uniform(0.17, 0.34) * much * full
                a0 = (
                    go(head - 0.04)
                    + o * (0.85 if i < 9 else 0.35) * full * rng.uniform(0.85, 1.05)
                    + way * ((0.0 if i < 9 else 0.4) + rng.uniform(-0.15, 0.2)) * full
                )
                f.ball("foam", a0, (k, k, k * 0.9), 12)
                k *= rng.uniform(1.0, 1.6) if i % 2 else 0.6
                f.tube(
                    "foam",
                    curve(
                        [
                            a0,
                            a0 + (way * 0.8 + o * 0.7) * k,
                            a0 + (way * 1.5 + o * 0.8 + v(0, 0, 0.05)) * k,
                            a0 + (way * 1.7 + o * 0.5 - v(0, 0, 0.55)) * k,
                        ],
                        12,
                    ),
                    [0.36 * k, 0.24 * k, 0.15 * k, 0.012],
                    8,
                )


def rubble(f, p):
    """Bits of brick that a blow knocks off the chamber and the mouths."""
    t = p["crumbs"]
    rng = np.random.default_rng(77)
    for i in range(14):
        a, up, far, size, spin = rng.uniform(-2.8, -0.3), rng.uniform(1.6, 4.0), rng.uniform(0.5, 2.0), rng.uniform(0.1, 0.2), rng.uniform(-1, 1)
        home = v(BED[0] + math.cos(a) * 1.7, BED[1] + math.sin(a) * 2.3, rng.uniform(1.6, 3.6))
        now = home + v(math.cos(a) * far, -0.4 * far, up) * t - v(0, 0, 5.4 * t * t)
        on = 0 < t < 1 and now[2] > 0.1
        with f.passing(move(*(now if on else (0, 0, 1))), turn(unit(v(a, 1, spin)), 500 * t * spin), scale(1 - 0.4 * t if on else NONE)):
            f.block(("stock", "red stock", "slate stock", "stock3")[i % 4], (size * 1.5, size, size), bevel=0.02)


# Where steam and dust come from: place, and how far it goes to the right and up; which way it is blown
PUFFS = (
    (-3.4, -2.4, 0.3, -0.4, 0.4, 160),
    (0.4, -2.9, 0.3, -0.5, 0.5, 150),
    (3.0, -2.9, 0.3, 0.6, 0.5, 25),
    (1.0, -1.0, 2.0, -0.3, 1.5, 110),
    (2.2, -0.8, 2.2, 0.7, 1.3, 50),
    (-0.6, -2.4, 3.2, 0.1, 1.5, 80),
)


def junction(**pose):
    p = {**REST, **pose}
    f = Patched()
    f.live = p["live"] > 0
    chamber(f, p)
    voice(f, p, [tunnel(f, p, n) for n in range(3)])
    drops(f, p)
    rubble(f, p)
    pool(f, p)
    now = {n: (age, size) for n, age, size in p["steam"]}
    for n, (x, y, z, right, up, lean) in enumerate(PUFFS):
        age, size = now.get(n, (0.5, 0.0))
        far = 1 - (1 - age) ** 1.6
        wisp(f, SHEET, drift(SHEET, (x, y, z), right * far, up * far), size, age, seed=n, lean=lean)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def by(n, mouth, *way, **more):
    """A tunnel out of its place at rest: its mouth by so much, and the last places of its way by so much."""
    m = REST[f"mouth{n}"]
    return {f"mouth{n}": tuple(a + b for a, b in zip(m, mouth)), f"way{n}": moved(REST[f"way{n}"], *way), **{f"{k}{n}": q for k, q in more.items()}}


BLINK = (0.2, -0.62, -0.7, -0.1, 0.36)


def idle(i):
    """The three breathe one after another, their lanterns swing, and a blink goes round."""
    p = {}
    for n, (much, first) in enumerate(((1.0, 14), (0.7, 17), (0.8, 11))):
        w = i / 24 * TAU - 1.1 * n
        s, late = math.sin(w), math.sin(w - 0.8)
        lid = REST[f"gate{n}"] + 0.015 * late
        if first <= i < first + 5:
            lid = BLINK[i - first]
        p |= by(
            n, (0.0, 0.0, 0.05 * much * late), (0, 0, 0.02 * s * much), (0, 0, 0.045 * s * much), gate=lid, lamp=(8.0 * math.sin(w - 0.4), 2.0 * s)
        )
    return {**p, "shift": 0.5 * math.sin(i / 24 * TAU), "run": (i / 24 * 3) % 1.0}


START = {**REST, **idle(0)}


def act(i, last, poses, **fixed):
    """Frame `i` on the way through `poses`, lit as it then stands."""
    return {**START, **play(i, START, poses, **fixed), "live": 1.0 if i else 0.0, "run": (START["run"] + 3 * i / last) % 1.0}


def lids(i, *rows):
    """The gates, each by a list of (frame, value); at the first and last frame of a clip they are as at rest."""
    return {f"gate{n}": through([(k, START[f"gate{n}"] if q is None else q) for k, q in row], i) for n, row in enumerate(rows)}


def hit(i):
    """The blow lands on the chamber. Its bricks jump, the three gates slam, and the three look at each other's work before they look at the hero."""
    back = {
        **by(
            0,
            (0.6, 0.0, 0.3),
            (0.06, 0, 0),
            (0.16, 0, 0.05),
            (0.3, 0, 0.16),
            (0.45, 0, 0.2),
            look=(78.0, 8.0, 15.0),
            lamp=(-22.0, -12.0),
            trickle=0.4,
        ),
        **by(1, (0.4, 0.0, 0.24), (0.1, 0, 0.05), (0.26, 0, 0.12), look=(64.0, 8.0, -18.0), lamp=(-20.0, -8.0), trickle=0.3),
        **by(2, (0.42, 0.0, 0.24), (0.1, 0, 0.05), (0.2, 0, 0.1), (0.32, 0, 0.2), look=(84.0, 8.0, 18.0), lamp=(-20.0, -8.0)),
        "heave": 0.05,
        "shock": 1.0,
    }
    stare = {
        **by(0, (0.3, 0.0, 0.2), (0.03, 0, 0), (0.08, 0, 0.05), (0.16, 0, 0.1), (0.22, 0, 0.1), look=(66.0, 0.0, 8.0), trickle=0.6),
        **by(1, (0.2, 0.0, 0.14), (0.05, 0, 0.02), (0.12, 0, 0.08), look=(54.0, 2.0, -10.0), trickle=0.5),
        **by(2, (0.2, 0.0, 0.14), (0.05, 0, 0.02), (0.1, 0, 0.06), (0.16, 0, 0.1), look=(72.0, 0.0, 12.0)),
        "heave": -0.02,
        "shock": 0.3,
    }
    glare = {
        **by(
            0,
            (-0.12, 0.0, -0.1),
            (0, 0, 0),
            (-0.03, 0, -0.03),
            (-0.05, 0, -0.06),
            (-0.08, 0, -0.08),
            look=(56.0, -13.0, 1.0),
            lamp=(8.0, 0.0),
            trickle=1.1,
        ),
        **by(1, (-0.1, 0.0, -0.05), (-0.02, 0, 0), (-0.06, 0, -0.03), look=(42.0, -8.0, -4.0), trickle=0.9),
        **by(2, (-0.1, 0.0, -0.06), (0, 0, 0), (-0.03, 0, -0.03), (-0.06, 0, -0.05), look=(60.0, -11.0, 5.0)),
        "heave": 0.01,
    }
    return act(
        i,
        7,
        [(0, {}), (1, back), (3, stare), (5, glare), (7, {})],
        ripple=tuple((q - (i - 1) * 0.2, 0.9 if 0 < i < 6 else 0.0) for q in (0.95, 0.9, 0.9)),
        crumbs=(i - 0.6) / 6 if 0 < i < 7 else 0.0,
        **lids(
            i,
            [(0, None), (1, -1.0), (2, -0.3), (3, 0.84), (5, 0.12), (7, None)],
            [(0, None), (1, -1.0), (3, 0.8), (5, 0.06), (7, None)],
            [(0, None), (1, -1.0), (2, -0.9), (4, 0.86), (5, 0.3), (7, None)],
        ),
    )


def strike(i):
    """They shut their mouths and swallow, all from the one chamber, which swells. Then they lunge together, and three waters go out as one."""
    sink = {
        **by(0, (0.25, 0, -0.4), (0, 0, -0.05), (0, 0, -0.14), (0.05, 0, -0.3), (0.15, 0, -0.4), look=(64.0, -16.0, 5.0), swell=(0.1, 0.24)),
        **by(1, (0.3, 0, -0.1), (0.05, 0, 0), (0.15, 0, -0.05), look=(52.0, -10.0, -8.0), swell=(0.1, 0.26)),
        **by(2, (0.2, 0, -0.2), (0, 0, -0.04), (0.05, 0, -0.1), (0.1, 0, -0.18), look=(68.0, -14.0, 8.0), swell=(0.1, 0.24)),
        "heave": 0.1,
    }
    rear = {
        **by(
            0,
            (0.6, 0.0, 0.6),
            (0.05, 0, 0.05),
            (0.12, 0, 0.12),
            (0.3, 0, 0.2),
            (0.68, 0, 0.3),
            look=(60.0, 9.0, 11.0),
            swell=(0.84, 0.3),
            lamp=(0.0, -10.0),
        ),
        **by(1, (0.75, 0.1, 0.62), (0.1, 0, 0.1), (0.45, 0, 0.42), look=(58.0, 16.0, -16.0), swell=(0.8, 0.3), lamp=(0.0, -8.0)),
        **by(2, (0.3, 0.0, 0.62), (0.05, 0, 0.1), (0.2, 0, 0.3), (0.5, 0.1, 0.45), look=(66.0, 8.0, 14.0), swell=(0.82, 0.3), lamp=(0.0, -8.0)),
        "heave": -0.05,
    }
    lunge = {
        **by(
            0,
            (-1.2, -0.5, -0.5),
            (-0.1, 0, 0),
            (-0.35, 0, -0.06),
            (-0.7, -0.1, -0.2),
            (-1.0, -0.2, -0.3),
            look=(36.0, -28.0, 2.0),
            swell=(1.05, 0.12),
            lamp=(0.0, 62.0),
        ),
        **by(1, (-0.5, -0.1, 0.15), (-0.2, 0, 0.05), (-0.45, 0, 0.1), look=(28.0, 2.0, -3.0), swell=(1.05, 0.1), lamp=(0.0, 62.0)),
        **by(
            2, (-1.5, -0.35, 0.3), (-0.1, 0, 0.1), (-0.4, -0.1, 0.4), (-1.0, -0.2, 0.62), look=(32.0, -8.0, 3.0), swell=(1.05, 0.1), lamp=(0.0, 62.0)
        ),
        "heave": -0.07,
    }
    hold = {
        **lunge,
        **by(
            0,
            (-1.26, -0.5, -0.6),
            (-0.1, 0, 0),
            (-0.38, 0, -0.08),
            (-0.74, -0.1, -0.24),
            (-1.05, -0.2, -0.36),
            look=(36.0, -27.0, 2.0),
            swell=(1.1, 0.0),
            lamp=(0.0, 54.0),
        ),
        "heave": -0.05,
    }
    slam = {
        **by(
            0,
            (-1.1, -0.4, -0.62),
            (-0.1, 0, 0),
            (-0.32, 0, -0.08),
            (-0.64, -0.1, -0.24),
            (-0.92, -0.2, -0.36),
            look=(44.0, -20.0, 2.0),
            swell=(1.1, 0.0),
        ),
        **by(1, (-0.42, -0.1, -0.1), (-0.16, 0, 0), (-0.38, 0, -0.04), look=(38.0, -10.0, -3.0), swell=(1.1, 0.0)),
        **by(2, (-1.3, -0.3, 0.1), (-0.08, 0, 0.06), (-0.34, -0.1, 0.28), (-0.86, -0.2, 0.42), look=(42.0, -16.0, 3.0), swell=(1.1, 0.0)),
        "heave": -0.02,
    }
    back = {
        **by(0, (-0.35, -0.1, -0.2), (-0.03, 0, 0), (-0.1, 0, -0.03), (-0.2, 0, -0.1), (-0.3, 0, -0.14), look=(55.0, -11.0, 4.0), swell=(1.1, 0.0)),
        **by(1, (-0.14, 0, 0), (-0.05, 0, 0), (-0.12, 0, 0), look=(44.0, -8.0, -5.0), swell=(1.1, 0.0)),
        **by(2, (-0.4, -0.1, 0.02), (-0.02, 0, 0.02), (-0.1, 0, 0.08), (-0.26, 0, 0.12), look=(58.0, -10.0, 6.0), swell=(1.1, 0.0)),
        "heave": 0.02,
    }
    waters = {f"trickle{n}": {0: 1.0, 1: 0.6, 12: 0.7, 13: 1.0}.get(i, 0.0) * REST[f"trickle{n}"] for n in range(3)}
    waters["pour"] = {
        6: (0.4, 0.0, 0.85, 0.0),
        7: (1.0, 0.0, 1.05, 0.0),
        8: (1.0, 0.0, 1.05, 0.15),
        9: (1.0, 0.36, 0.95, 0.5),
        10: (1.0, 0.66, 0.66, 1.1),
    }.get(i, (0.0,) * 4)
    shut = lambda late: {
        0: None,
        1: 0.1 if late else -0.3,
        2: -0.9,
        3: -1.0,
        4: -1.0,
        5: -0.94,
        6: 0.7,
        7: 1.0,
        8: 0.9,
        9: -1.0,
        10: -0.96,
        11: -1.0,
        12: 0.1,
        13: None,
    }
    gates = {f"gate{n}": START[f"gate{n}"] if q is None else q for n, q in ((n, shut(n)[i]) for n in range(3))}
    return act(
        i,
        13,
        [(0, {}), (2, sink), (5, rear), (7, lunge), (8, hold), (9, slam), (11, back), (13, {})],
        **gates,
        **waters,
        jam0={4: 1.0, 5: -1.2}.get(i, 0.0),
        shock={3: 0.12, 4: 0.3, 5: 0.5, 6: 0.3}.get(i, 0.0),
        pool=(-3.9, {8: 0.4, 9: 0.75, 10: 0.95, 11: 0.8, 12: 0.4}.get(i, 0.0)),
        splash=((-3.7, -2.4, 2.4, (i - 6.4) / 5, 0.9), (-3.4, -2.2, 1.3, (i - 7.4) / 5, 0.9), (-3.6, -2.0, 3.0, (i - 6.9) / 5, 0.7)),
    )


def fall(i):
    """One after another they lose their hold: the youngest, then the red one, and when the chamber falls in, the oldest. Its light is the last."""
    jolt = {
        **by(0, (0.35, 0, 0.4), (0, 0, 0), (0.08, 0, 0.05), (0.18, 0, 0.16), (0.3, 0, 0.26), look=(70.0, 14.0, 12.0), lamp=(-20.0, 14.0)),
        **by(1, (0.35, 0, 0.3), (0.08, 0, 0.05), (0.22, 0, 0.18), look=(60.0, 12.0, -16.0), lamp=(-18.0, 10.0)),
        **by(2, (0.35, 0, 0.3), (0.05, 0, 0.03), (0.12, 0, 0.12), (0.24, 0, 0.24), look=(76.0, 12.0, 16.0), lamp=(-18.0, 10.0)),
        "heave": 0.05,
        "shock": 0.7,
    }
    give = {
        **by(0, (0.15, 0, 0.0), (0, 0, 0), (0.03, 0, 0), (0.06, 0, -0.02), (0.1, 0, -0.04), look=(66.0, -14.0, 6.0), lamp=(14.0, -6.0)),
        **by(1, (0.1, 0, 0.1), (0.02, 0, 0), (0.06, 0, 0.05), look=(56.0, 4.0, -8.0), lamp=(12.0, -4.0)),
        **by(2, (0.05, 0, -0.1), (0, 0, 0), (0.02, 0, -0.04), (0.04, 0, -0.08), look=(66.0, -16.0, 0.0), lamp=(14.0, -6.0)),
        "heave": -0.03,
        "shock": 0.2,
    }
    alone = {
        **give,
        **by(0, (0.3, 0, 0.12), (0, 0, 0), (0.05, 0, 0.02), (0.1, 0, 0.05), (0.2, 0, 0.1), look=(76.0, -18.0, 10.0), lamp=(-10.0, 4.0)),
        **by(1, (0.05, 0, -0.1), (0, 0, -0.02), (0.02, 0, -0.06), look=(52.0, -14.0, 2.0), lamp=(-12.0, 4.0)),
        "heave": 0.02,
        "shock": 0.0,
    }
    puffs = ((2, 3.2, 6.5, 0.5), (0, 5.4, 6.5, 0.52), (3, 6.8, 7.4, 0.62), (4, 7.6, 7.0, 0.5), (1, 8.6, 6.2, 0.6), (5, 0.6, 5.0, 0.3))
    p = act(
        i,
        15,
        [(0, {}), (1, jolt), (3, give), (6, alone), (15, alone)],
        down=float(i),
        crumbs=(i - 0.6) / 6 if 0 < i < 7 else (i - 6.6) / 6 if i < 13 else 0.0,
        ripple=tuple((0.95, {1: 0.5, 2: 0.3}.get(i, 0.0)) for _ in range(3)),
        wide=through([(0, 1.0), (4, 0.95), (13, 1.7), (15, 1.75)], i),
        lit2=1.0 if i < 5 or i == 6 else 0.0,
        lit1=1.0 if i < 8 or i == 9 else 0.0,
        lit0=1.0 if i < 12 or i == 13 else 0.0,
        jam0=through([(0, 0.0), (7, 0.0), (9, 6.0), (15, 4.0)], i),
        jam1=through([(0, 0.0), (4, 0.0), (6, -5.0), (15, -3.0)], i),
        jam2=through([(0, 0.0), (2, 0.0), (4, 7.0), (15, 5.0)], i),
        splash=((-3.0, -2.6, 0.3, (i - 5.6) / 5, 0.8), (-0.6, -3.0, 0.3, (i - 8.6) / 5, 0.9), (0, 0, 0, 0, 0)),
        steam=[(n, (i - at) / long, size) for n, at, long, size in puffs if 0 < (i - at) / long < 1],
        trickle0=through([(0, 1.0), (4, 0.7), (7, 0.0), (15, 0.0)], i),
        trickle1=through([(0, 0.8), (3, 0.5), (4, 0.0), (15, 0.0)], i),
        **lids(
            i,
            [(0, None), (1, 1.0), (3, 0.3), (5, 0.9), (8, 0.7), (9, 0.1), (10, 0.34), (12, 0.2), (14, -0.96), (15, -0.9)],
            [(0, None), (1, 1.0), (3, 0.36), (4, 0.9), (6, 0.1), (7, 0.3), (8, 0.2), (10, -0.95), (15, -0.9)],
            [(0, None), (1, 1.0), (2, 0.4), (4, 0.2), (6, -0.1), (8, -0.96), (15, -0.92)],
        ),
    )
    return p


# ---------------------------------------------------------------------------------------------------------------------
# Three ages of brick
# ---------------------------------------------------------------------------------------------------------------------
RED = {
    "stock": stuff((206, 92, 66), (76, 20, 18), 1.0, 0.4, 0.75),
    "stock2": stuff((172, 68, 58), (66, 16, 18), 1.0, 0.45, 0.75),
    "stock3": stuff((228, 124, 86), (84, 30, 20), 1.0, 0.34, 0.75),
    "blue": stuff((246, 226, 184), (86, 58, 44), 0.95, 0.34, 0.75),
    "blue2": stuff((222, 196, 158), (78, 52, 42), 1.0, 0.38, 0.75),
    "leaf": stuff((92, 158, 158), (12, 44, 52), 1.0, 0.42),
    "leaf2": stuff((150, 200, 190), (20, 56, 60), 1.0, 0.4),
}
SLATE = {
    "stock": stuff((160, 176, 216), (28, 30, 58), 1.0, 0.4, 0.75),
    "stock2": stuff((130, 146, 194), (22, 24, 50), 1.0, 0.45, 0.75),
    "stock3": stuff((194, 206, 232), (34, 38, 66), 1.0, 0.34, 0.75),
    "blue": stuff((214, 112, 76), (78, 26, 20), 1.0, 0.4, 0.75),
    "blue2": stuff((190, 92, 70), (70, 22, 20), 1.0, 0.42, 0.75),
    "leaf": stuff((206, 150, 66), (80, 44, 12), 1.0, 0.42),
    "leaf2": stuff((240, 192, 104), (92, 54, 14), 1.0, 0.4),
}
OWN = set(RED)
STUFFS = {
    **DRAIN,
    **{f"red {k}": q for k, q in RED.items()},
    **{f"slate {k}": q for k, q in SLATE.items()},
    "frame": stuff((150, 158, 186), (26, 28, 50), 1.0, 0.5),
    "lip": stuff((226, 232, 238), (34, 42, 64), 0.9, 0.3),
    "enamel": stuff((40, 78, 150), (10, 20, 54), 1.0, 0.3),
    "letter": stuff((255, 246, 226), (40, 40, 70), 0.5, 0.0, 0.6),
}

FOES = {
    "drain_boss": dict(
        make=junction,
        clips=dict(idle=idle, hit=hit, strike=strike, fall=fall),
        room=(64, 14, 21),
        stuffs=STUFFS,
        hand=["--glow", 1.3],
        boss=True,
        **VIEW,
    )
}
