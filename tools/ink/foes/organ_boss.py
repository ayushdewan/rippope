"""The Great Organ: what the walking choir grows up to be. There are four rows of pipes now. Three of them are the choir on its steps, silver, with
only mouths, for they sing what they are told. The gilded ones have eyes: the bass in the middle, who wears the crown, and a tenor in each tower. The
fourth row are the trumpets. Large organs have them lying flat, out of the front of the case, and here they are what it strikes with.

Under the bass is the console. Nobody sits there, the keys go down by themselves; before the blow every stop comes out.
"""

from __future__ import annotations

import math

import numpy as np

from bestiary import UPRIGHT
from clock import at
from kit import TAU, Foe, aim, curve, keys, move, stuff, turn, v
from organ import FOOT, SHEET, STUFFS, VIEW, flue, leg, note, patch, pinnacle, rings, staff, window
from steam import drift, wisp
from still import play

NONE = 1e-4
WIDE, DEEP, HIGH = 5.3, 1.5, 1.42  # the case without its cornice
LEGS, LEG, LONG = (-1.62, 1.62), (1.66, 1.4), 0.82
TOE = HIGH + 0.2
GOAL = (-5.54, 2.9)

BASS = (0.74, 1.72, 4.2)  # radius, how high the mouth is, how high the pipe is
TENOR = (0.4, 1.3, 3.3)
# The choir: how far back a row stands, how high its step is, and the size of its pipes
STEPS = [(-0.44, 0.02, (0.16, 0.46, 0.98)), (-0.02, 0.62, (0.172, 0.68, 1.26)), (0.42, 1.12, (0.185, 0.98, 1.9))]
ACROSS = (1.0, 1.37, 1.74)
CHOIR = [(s * x, row) for row in range(3) for s in (-1, 1) for x in ACROSS]
MANY = len(CHOIR)
LOOSE = (0, 2, 4, 7, 9, 11, 13)  # those that are thrown out in the end
HORNS = 5

REST = dict(
    case=(0.0, 0.0, 0.0),
    pitch=0.0,
    roll=0.0,
    twist=0.0,
    feet=((0.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 0.0)),
    # The bass and the two tenors: toward the hero, toward the viewer, the face turned to the hero, out of the hole, mouth, lids, brows
    bass=(0.0, 0.0, 16.0, 0.0, 0.12, 0.3, -6.0),
    left=(0.0, 0.0, 14.0, 0.0, 0.1, 0.3, 0.0),
    right=(0.0, 0.0, 16.0, 0.0, 0.1, 0.3, 0.0),
    crown=(0.0, 0.0, 0.0, 0.0, 0.0),  # 0..1 it is off, then where it is, x, y, z, and degrees that it has rolled over
    tip=0.0,  # degrees that it sits askew
    sing=(0.1,) * MANY,  # how wide the mouths of the choir are
    spring=(0.0,) * MANY,
    slump=(0.0,) * MANY,  # degrees toward the hero
    burst=0.0,  # 0..1: some of them on their way to the floor
    stops=(0.0,) * 4,  # the rows of knobs, from the lowest
    press=0.0,  # how hard the keys are played, and how far the run along them has gone
    run=0.0,
    aimed=50.0,  # degrees over level that the trumpets point
    aside=58.0,  # from the hero toward the viewer
    fan=13.0,  # from each to the next
    kick=0.0,  # thrown back into the case
    droop=(0.0,) * HORNS,
    tunes=((0.0, 0.0, 0.0),) * 3,
    chord=(0.0, 0.0, 0.0),
    blast=0.0,
    puffs=((0.0, 0.0), (0.0, 0.0)),
)


# ---------------------------------------------------------------------------------------------------------------------
# The case
# ---------------------------------------------------------------------------------------------------------------------
def console(f, p):
    """Three rows of keys in a niche, one over the other as teeth are, and the stops to either side."""
    with f.frame(move(0, -DEEP / 2 - 0.12, 0), UPRIGHT):
        f.block("walnut", (2.5, HIGH - 0.1, 0.3), (0, HIGH / 2 - 0.02, -0.08), 0.03)
        f.plate("hole", [(-0.72, 0.3), (0.72, 0.3), (0.72, 1.2), (0.5, 1.32), (-0.5, 1.32), (-0.72, 1.2)], 0.03, 0.08)
        edge = np.array([(0.74, 0.28), (0.74, 1.2), (0.51, 1.34), (-0.51, 1.34), (-0.74, 1.2), (-0.74, 0.28)])
        f.tube("gilt", np.column_stack([edge, np.full(6, 0.1)]), 0.035, 8)
    for row in range(3):
        z, y = 0.42 + 0.27 * row, -DEEP / 2 - 0.5 + 0.13 * row
        f.block("mahogany", (1.5, 0.44, 0.09), (0, y + 0.1, z - 0.08), 0.015)
        for k in range(12):
            down = p["press"] * max(0.0, math.cos((k / 12 - p["run"] - row * 0.31) * TAU)) ** 4
            f.block("ivory", (0.106, 0.32, 0.075), (-0.627 + 0.114 * k, y, z - 0.055 * down), 0.012)
        for k in (0, 1, 3, 4, 5, 7, 8, 10):
            f.block("ink", (0.06, 0.19, 0.07), (-0.57 + 0.114 * k, y + 0.09, z + 0.055), 0.01)
    for s in (-1, 1):
        for k in range(8):
            out = 0.05 + 0.26 * p["stops"][k // 2]
            with f.frame(move(s * (0.9 + 0.22 * (k % 2)), -DEEP / 2 - 0.2, 0.36 + 0.25 * (k // 2)), UPRIGHT):
                f.lathe("walnut", [(0.02, 0), (0.04, 0), (0.04, out), (0.02, out)], 10)
                f.lathe("ivory", [(0.02, out - 0.02), (0.075, out - 0.02), (0.086, out + 0.03), (0.06, out + 0.06), (0.02, out + 0.07)], 14)


def housing(f, p):
    w, d = WIDE, DEEP
    f.block("walnut", (w, d, HIGH), (0, 0, HIGH / 2), 0.03)
    for z, more, t, mat in (
        (0.07, 0.2, 0.18, "walnut"),
        (0.19, 0.12, 0.05, "gilt"),
        (HIGH - 0.06, 0.12, 0.06, "gilt"),
        (HIGH + 0.02, 0.24, 0.12, "walnut"),
        (HIGH + 0.1, 0.4, 0.05, "gilt"),
        (HIGH + 0.16, 0.34, 0.09, "walnut"),
    ):
        f.block(mat, (w + more, d + more, t), (0, 0, z), 0.02)
    leaf = np.array([(-0.075, 0), (0.075, 0), (0.05, 0.05), (0.085, 0.1), (0.03, 0.13), (0, 0.2), (-0.03, 0.13), (-0.085, 0.1), (-0.05, 0.05)]) * 1.15
    for k in range(20):
        with f.frame(move((k - 9.5) * 0.27, -d / 2 - 0.12, HIGH + 0.2), UPRIGHT):
            f.plate("gilt", leaf, 0.05)
    for k in range(5):
        with f.frame(move(w / 2 + 0.12, (k - 2) * 0.27, HIGH + 0.2), turn("z", 90), UPRIGHT):
            f.plate("gilt", leaf, 0.05)
    with f.frame(move(0, -d / 2, 0.3), UPRIGHT):
        for x in (-2.34, -1.76, 1.76, 2.34):
            with f.frame(move(x, 0, 0)):
                window(f, 0.46, 0.9)
    with f.frame(move(w / 2, 0, 0.3), turn("z", 90), UPRIGHT):
        for x in (-0.34, 0.34):
            with f.frame(move(x, 0, 0)):
                window(f, 0.5, 0.9)
    # Between the legs an apron cut like leaves
    half = curve([(0.9, -0.02), (0.8, -0.16), (0.55, -0.13), (0.38, -0.2), (0.14, -0.24), (0.0, -0.42)], 16)
    with f.frame(move(0, -d / 2 + 0.05, 0.02), UPRIGHT):
        f.plate("walnut", np.vstack([half, half[::-1][1:] * (-1, 1)]), 0.1)
        for e in (-1, 1):
            f.tube("gilt", np.column_stack([(half + (0, 0.05)) * (e, 1), np.full(16, 0.05)]), 0.026, 6)
    # The steps of the choir
    for y, z, _ in STEPS[1:]:
        for s in (-1, 1):
            f.block("walnut", (1.3, 0.4, z + 0.1), (s * 1.38, y, HIGH + 0.2 + z / 2 - 0.05), 0.02)
            f.block("gilt", (1.34, 0.44, 0.05), (s * 1.38, y, HIGH + 0.2 + z - 0.03), 0.01)
    console(f, p)
    for x, y, high in ((w / 2, d / 2, 2.6), (-w / 2, d / 2, 2.6), (w / 2, -d / 2, 1.9)):
        pinnacle(f, x, y, high, 0.28)


# ---------------------------------------------------------------------------------------------------------------------
# The pipes
# ---------------------------------------------------------------------------------------------------------------------
def singer(f, size, wide, dye):
    """One of the choir: a small pipe that is nearly all mouth."""
    r, mouth, high = size
    k = r / 0.2
    f.lathe(
        "tin",
        [(0.03, -0.1), (0.05, -0.1), (0.06, 0.0), (r, mouth - 0.2 * k), (r, high), (r - 0.03, high), (r - 0.03, high - 0.2), (0.03, high - 0.2)],
        20,
        crease=24,
    )
    f.lathe("hole", [(0.03, high - 0.09), (r - 0.034, high - 0.09), (r - 0.031, high - 0.02)], 18)
    for z, t, mat in ((high - 0.03, 0.06, "gilt"), (high - 0.13, 0.12, dye)):
        f.lathe(mat, [(r - 0.01, z - t / 2), (r + 0.014, z - t / 2), (r + 0.014, z + t / 2), (r - 0.01, z + t / 2)], 20)
    w, h = r * (0.86 - 0.16 * wide), k * (0.018 + 0.13 * wide)
    c = mouth + 0.02 - 0.03 * k * wide
    xs = np.linspace(-1, 1, 11)
    bow = np.sqrt(np.maximum(1 - xs * xs, 0))
    patch(f, "maw", r, xs * w, c - h * bow, c + h * bow + 0.002, 0.012)
    x2 = xs * r * 0.94
    ox = np.sqrt(np.maximum(1 - (x2 / w) ** 2, 0))
    patch(f, "gilt", r, x2, c + h * ox + 0.004, c + h * ox + 0.004 + k * (0.035 + 0.24 * (1 - np.abs(xs) ** 0.8)), 0.018)
    a = np.linspace(0, TAU, 21)
    q = np.stack([w * 1.02 * np.cos(a), (h + 0.01) * np.sin(a)], 1)
    f.tube("lip", np.stack([(r + 0.02) * np.sin(q[:, 0] / r), -(r + 0.02) * np.cos(q[:, 0] / r), c + q[:, 1]], 1), 0.026 * k, 8, caps=False)


def coronet(f, r):
    """What the bass wears, standing on the origin: a band with stones and eight leaves."""
    f.lathe(
        "gold2",
        [(r, 0), (r + 0.05, 0), (r + 0.05, 0.05), (r + 0.03, 0.07), (r + 0.03, 0.2), (r + 0.05, 0.22), (r + 0.05, 0.27), (r, 0.27), (r, 0)],
        36,
    )
    f.lathe("lake", [(r - 0.1, 0.02), (r * 0.99, 0.03), (r * 0.99, 0.2), (r * 0.6, 0.34), (0.05, 0.38)], 28)
    leaf = [
        (-0.08, 0),
        (0.08, 0),
        (0.06, 0.08),
        (0.17, 0.17),
        (0.13, 0.26),
        (0.06, 0.24),
        (0, 0.4),
        (-0.06, 0.24),
        (-0.13, 0.26),
        (-0.17, 0.17),
        (-0.06, 0.08),
    ]
    for k in range(8):
        with f.frame(turn("z", 45 * k - 90), move(r + 0.025, 0, 0.24), turn("z", 90), UPRIGHT):
            f.plate("gold2", leaf, 0.05)
            f.ball(("azure", "lip")[k % 2], (0, -0.1, 0.03), (0.055, 0.055, 0.03), 10)


def trumpet(f, long):
    """Along z from the case to the bell."""
    f.lathe(
        "horn",
        [
            (0.03, -0.5),
            (0.06, -0.5),
            (0.13, 0.12),
            (0.14, 0.2),
            (0.07, 0.24),
            (0.075, long * 0.6),
            (0.12, long * 0.82),
            (0.2, long * 0.95),
            (0.3, long),
            (0.3, long + 0.03),
            (0.27, long + 0.03),
            (0.17, long * 0.95),
            (0.05, long * 0.8),
        ],
        24,
    )
    f.lathe("lake", [(0.05, long * 0.86), (0.13, long * 0.93), (0.255, long + 0.02)], 22)
    f.lathe("hole", [(0.02, long * 0.925), (0.125, long * 0.94)], 14)
    for q in (0.32, 0.62):
        f.lathe("lake", [(0.04, long * q), (0.105, long * q), (0.105, long * q + 0.07), (0.04, long * q + 0.07)], 16)


# ---------------------------------------------------------------------------------------------------------------------
# All of them
# ---------------------------------------------------------------------------------------------------------------------
def thrown(k, t):
    """Where one of the choir is on its way to the floor: how far to the left, toward the viewer, over the floor, how it lies and is turned."""
    rng = np.random.default_rng(k + 5)
    n = LOOSE.index(k)
    x, y = (-2.9, -0.35, -1.75, 1.0, 2.1, -3.6, 0.3)[n], (-1.5, -1.7, -1.75, -1.6, -1.5, -1.0, -1.35)[n]
    t = min(1.0, max(0.0, t * 1.25 - 0.04 * n))
    return x, y, t, rng.uniform(-28, 28) + (180 if n % 2 else 0), rng.uniform(0, 360)


def level(up, aside):
    """A direction: `up` degrees over level, and `aside` degrees from the hero toward the viewer."""
    a, b = math.radians(up), math.radians(aside)
    return v(-math.cos(a) * math.cos(b), -math.cos(a) * math.sin(b), math.sin(a))


def great(**pose):
    p = {**REST, **pose}
    f = Foe()
    x, y, z = p["case"]
    case = move(x, y, FOOT + LONG + 0.1 + z) @ turn("z", p["twist"]) @ turn("y", -p["pitch"]) @ turn("x", p["roll"])
    for k in (1, 0):
        leg(f, p, k, case, LONG, LEGS, LEG)
    with f.frame(case):
        housing(f, p)
    tops = []
    for i, (px, row) in enumerate(CHOIR):
        y, z, (r, mouth, high) = STEPS[row]
        near = 3 - i % 3  # those next to the bass are the tallest
        size = (r, mouth + 0.05 * near, high + (0.05, 0.07, 0.16)[row] * near)
        stand = case @ move(px, y, TOE + z + p["spring"][i]) @ turn("y", -p["slump"][i])
        if i in LOOSE and p["burst"] > 0:
            fx, fy, t, lies, rolled = thrown(i, p["burst"])
            a, b = stand[:3, 3], v(fx, fy, r + 0.02)
            high_up = a * (1 - t) + b * t + v(0, 0, 4.4 * t * (1 - t) - (a[2] - b[2]) * t * (t - 1) * 0.6)
            down = turn("z", lies * t) @ turn("y", -(90 + 360 * (i % 2)) * min(1, t * 1.2)) @ turn("z", rolled * t)
            up = stand.copy()
            up[:3, 3] = 0
            stand = move(*high_up) @ (up if t <= 0 else down)
        with f.frame(stand), f.spinning("z", -12.0):  # they throw no shade, each would put the next into the dark
            singer(f, size, p["sing"][i], ("lake", "azure")[(i + row) % 2])
        tops.append(stand @ move(0, 0, size[2]))
    for name, px, size in (("left", -2.27, TENOR), ("right", 2.27, TENOR), ("bass", 0.0, BASS)):
        lean, nod, look, hop, wide, lids, brow = p[name]
        stand = case @ move(px, -0.26 if name == "bass" else -0.3, TOE + hop) @ turn("y", -lean) @ turn("x", nod)
        with f.frame(stand), f.spinning("z", -look), f.named(name):
            gilded(f, size, wide, lids, brow, "lake" if name == "bass" else "azure")
        tops.append(stand @ move(0, 0, size[2]))
    # The crown, on the bass or on its own way
    off, x, y, z, over = p["crown"]
    seat = tops[-1] @ move(0, 0, -0.04) @ turn("y", -p["tip"])
    if off > 0:
        seat = move(*(seat[:3, 3] * (1 - off) + v(x, y, z) * off)) @ turn("z", 25 * off) @ turn("y", -over)
    with f.frame(seat), f.spinning("z", 0.0), f.named("crown"):
        coronet(f, BASS[0] - 0.02)
    # The trumpets, spread like a hand
    bells = []
    for k in range(HORNS):
        long = (2.1, 2.2, 2.25, 2.2, 2.1)[k]
        root = case @ move(-WIDE / 2 + 0.12, -DEEP / 2 - 0.02 - 0.16 * (k % 2), HIGH * 0.52 + 0.17 * (k - 2))
        horn = aim(root[:3, 3], case[:3, :3] @ level(p["aimed"] + (k - 2) * p["fan"] - p["droop"][k], p["aside"] + 5 * (k % 2)))
        # They point at the sun and would have light on their rims only, so it is asked for where they lie across it
        lamp = move(0, 0, 60 + 4 * k) @ aim((0, 0, 0), (-0.93, 0.36, 0))
        with f.passing(horn @ move(0, 0, -0.55 * p["kick"]), lit=lamp), f.named("trumpets"):
            trumpet(f, long)
        bells.append(horn @ move(0, 0, long - 0.55 * p["kick"]))
    for k, (which, t, sinks) in enumerate(p["tunes"]):
        there = 0 < t < 1
        size = 0.85 * min(1.0, t * 5, (1 - t) * 3)
        where = drift(
            SHEET, at(tops[round(which)], 0, 0, -0.1), -0.3 * t - 0.12 * math.sin(t * 7) - 0.9 * sinks * t, 0.1 + 0.6 * t - 2.4 * sinks * t * t
        )
        where = where + SHEET[:3, 2] * 1.0  # before the pipes
        note(f, where if there else at(case, 0, 0, 0.5), size if there else NONE, 14 * math.sin(t * 7) + 50 * sinks * t, k % 2 + 1)
    staff(f, p, [bells[0], *bells], GOAL)
    rings(f, p["blast"], [bells[2]] * 4, GOAL)
    for k, (age, size) in enumerate(p["puffs"]):
        x, y, z, _ = p["feet"][k]
        q = drift(SHEET, (LEGS[k] + x, y - 1.0, 0.42), -(0.85, 0.6)[k] - 0.6 * age, 0.3 * age)
        size *= min(1.0, max(0.0, (0.72 - age) / 0.25))
        wisp(f, SHEET, q if size > 0.01 else at(case, 0, 0, 0.5), size, age, seed=k + 3, lean=160)
    return f


def gilded(f, size, wide, lids, brow, dye):
    """A soloist: the pipe of the body, in gold."""
    flue(f, size, wide, lids, brow, dye, trim="enamel", tin="gold")


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """The rows answer each other, from the front to the back, and the bass comes in on the last beat with his eyes shut. The keys run."""
    w = i / 24 * TAU
    sing = []
    for k, (x, row) in enumerate(CHOIR):
        d = (i / 24 - (2.0 + 5.2 * row + 0.8 * abs(k % 6 - 2.5)) / 24 + 0.5) % 1.0 - 0.5
        s = max(0.0, 1 - (abs(d) * 24 / 4.4) ** 2)
        sing.append(0.08 + 0.92 * s * s * (3 - 2 * s))
    d = (i / 24 - 18 / 24 + 0.5) % 1.0 - 0.5
    s = max(0.0, 1 - (abs(d) * 24 / 5.0) ** 2)
    s = s * s * (3 - 2 * s)
    return dict(
        sing=tuple(sing),
        bass=(0.0, 0.0, 16.0, 0.0, 0.1 + 0.8 * s, 0.26 + 0.66 * s, -6.0 + 12 * s),
        left=(0.0, 0.0, 14.0, 0.0, 0.08 + 0.5 * s, 0.3, 0.0),
        right=(0.0, 0.0, 16.0, 0.0, 0.08 + 0.5 * s, 0.3, 0.0),
        case=(0.0, 0.0, 0.05 * math.sin(w)),
        pitch=0.4 * math.sin(w - 0.8),
        aimed=50.0 + 2.5 * math.sin(w - 1.2),
        press=1.0,
        run=i / 24,
        tunes=((9.0, max(0.0, (i - 7) / 12), 0.0), (20.0, max(0.0, (i - 16) / 7.9), 0.0), (0.0, 0.0, 0.0)),
    )


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    return {**START, **play(i, START, poses, **fixed)}


def each(seed, lo, hi):
    return tuple(np.random.default_rng(seed).uniform(lo, hi, MANY).tolist())


def one(k, much, rest=0.0):
    return tuple(much if i == k else rest for i in range(MANY))


def hit(i):
    """The crown slips. One of the choir has jumped up and still sings, and the three soloists look at it."""
    jolt = dict(
        case=(0.1, 0.0, -0.1),
        pitch=-5.0,
        bass=(-7.0, 0.0, 12.0, 0.12, 0.85, 0.02, 22.0),
        left=(-10.0, 0.0, 14.0, 0.1, 0.7, 0.02, 20.0),
        right=(-6.0, 0.0, 14.0, 0.14, 0.7, 0.02, 20.0),
        tip=-9.0,
        sing=(0.0,) * MANY,
        spring=tuple(0.7 * (k == 9) + q for k, q in enumerate(each(1, 0.02, 0.2))),
        aimed=74.0,
        droop=(-8.0, 10.0, -4.0, 14.0, 4.0),
        stops=(0.7, 0.2, 0.9, 0.4),
        press=0.0,
    )
    stare = dict(
        case=(0.02, 0.0, 0.03),
        pitch=1.0,
        bass=(2.0, 0.0, -34.0, 0.0, 0.0, 0.46, -24.0),
        left=(-3.0, 0.0, -58.0, 0.0, 0.0, 0.42, -20.0),
        right=(3.0, 0.0, 62.0, 0.0, 0.0, 0.42, -20.0),
        tip=13.0,
        sing=one(9, 1.0),
        spring=one(9, 0.62),
        slump=one(9, 6.0),
        aimed=44.0,
        stops=(0.2, 0.1, 0.3, 0.1),
        press=0.0,
    )
    caught = {**stare, "spring": one(9, 0.1), "sing": one(9, 0.1), "tip": 8.0, "stops": (0.0,) * 4}
    return act(
        i,
        [(0, {}), (1, jolt), (2, {**stare, "tip": 4.0}), (4, stare), (5, caught), (7, {})],
        tunes=(REST["tunes"][0], REST["tunes"][0], (9.0, (0, 0.1, 0.3, 0.5, 0.68, 0.84, 1, 0)[i], 0.0)),
    )


def strike(i):
    """The stops come out, row after row. A deep breath, the trumpets go up, and then all of it comes down on the front bellows and they are level:
    full organ. The blast throws them back into the case."""
    solo = lambda *q: dict(bass=q, left=q, right=q)
    breath = dict(
        case=(0.08, 0.0, 0.26),
        pitch=-5.0,
        twist=-3.0,
        **solo(-3.0, 0.0, 16.0, 0.0, 0.0, 0.8, -12.0),
        sing=(0.0,) * MANY,
        aimed=70.0,
        press=0.0,
    )
    hold = {
        **breath,
        **solo(-6.0, 0.0, 16.0, 0.0, 0.0, 1.0, -20.0),
        "case": (-0.08, 0.0, 0.38),
        "pitch": -6.0,
        "aimed": 82.0,
        "fan": 10.0,
        "kick": 0.3,
    }
    swing = dict(
        case=(-0.02, 0.0, 0.32),
        pitch=6.0,
        twist=5.0,
        **solo(6.0, 0.0, 18.0, 0.05, 0.55, 0.4, -24.0),
        sing=(0.5,) * MANY,
        aimed=42.0,
        aside=40.0,
        fan=8.0,
        feet=((-0.1, -0.1, 0.24, 5.0), (0.0, 0.0, 0.0, 2.0)),
    )
    blow = dict(
        case=(-0.1, 0.0, -0.02),
        pitch=13.0,
        twist=8.0,
        **solo(13.0, 0.0, 20.0, 0.12, 1.0, 0.06, -28.0),
        sing=(1.0,) * MANY,
        spring=each(2, 0.05, 0.2),
        slump=(12.0,) * MANY,
        aimed=20.0,
        aside=26.0,
        fan=8.5,
        feet=((-0.16, -0.2, 0.0, 8.0), (0.0, 0.0, 0.0, 4.0)),
        press=2.0,
        kick=0.3,
    )
    back1 = {**blow, "case": (0.14, 0.0, 0.06), "pitch": 8.0, "kick": 1.7, "aimed": 24.0, "fan": 10.0, "tip": -6.0}
    back2 = {**blow, "case": (0.08, 0.0, 0.02), "pitch": 9.0, "kick": 1.5, "aimed": 23.0, "fan": 9.0, "tip": 4.0}
    ease = dict(
        case=(0.03, 0.0, 0.12),
        pitch=2.0,
        twist=2.0,
        **solo(2.0, 0.0, 17.0, 0.0, 0.3, 0.7, 0.0),
        sing=(0.2,) * MANY,
        aimed=44.0,
        aside=50.0,
        fan=12.0,
        kick=0.3,
        feet=((-0.1, -0.05, 0.14, 3.0), (0.0, 0.0, 0.0, 1.0)),
    )
    out = lambda k: float(np.interp(i, (0, 1 + 0.8 * k, 1.8 + 0.8 * k, 9, 12, 13), (0, 0, 1, 1, 0.2, 0)))
    return act(
        i,
        [(0, {}), (3, breath), (5, hold), (6, swing), (7, blow), (8, back1), (9, back2), (11, ease), (13, {})],
        stops=tuple(out(k) for k in range(4)),
        run=i / 13,
        chord=((0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 0, 0)[i], (0, 0, 0, 0, 0, 0, 0, 0, 0, 0.2, 0.5, 0.8, 0, 0)[i], i / 13),
        blast=(0, 0, 0, 0, 0, 0, 0.1, 0.5, 0.7, 0.85, 1, 1, 1, 0)[i],
        puffs=(((0, 0, 0, 0, 0, 0, 0, 0.25, 0.45, 0.62, 0.78, 0.9, 1, 0)[i], 0.7 if 7 <= i < 12 else 0.0), (0.0, 0.0)),
    )


def fall(i):
    """The wind gives out. The choir is thrown from its steps, the trumpets wilt one after the other, the towers lean in, and the bass sinks into
    his own case. The crown goes before him to the floor, and he still has one note."""
    shock = dict(
        case=(0.06, 0.0, 0.16),
        pitch=-4.0,
        bass=(-5.0, 0.0, 12.0, 0.1, 1.0, 0.02, 28.0),
        left=(-7.0, 0.0, 14.0, 0.12, 1.0, 0.02, 24.0),
        right=(-5.0, 0.0, 14.0, 0.1, 1.0, 0.02, 24.0),
        sing=(1.0,) * MANY,
        spring=each(3, 0.05, 0.3),
        stops=(1.0, 0.6, 1.0, 0.8),
        aimed=78.0,
        fan=17.0,
        press=0.0,
        tip=-6.0,
    )
    knee = {
        **shock,
        "case": (-0.08, 0.0, -0.3),
        "pitch": 12.0,
        "bass": (7.0, 0.0, 14.0, 0.0, 0.7, 0.05, 28.0),
        "left": (14.0, 0.0, 14.0, 0.0, 0.6, 0.1, 24.0),
        "right": (7.0, 0.0, 14.0, 0.0, 0.6, 0.1, 24.0),
        "sing": (0.6,) * MANY,
        "aimed": 50.0,
        "fan": 13.0,
        "tip": 9.0,
        "feet": ((-0.16, 0.0, 0.0, 8.0), (0.0, 0.0, 0.0, 0.0)),
    }
    land = {
        **knee,
        "case": (0.0, 0.0, -0.66),
        "pitch": 1.0,
        "bass": (-3.0, 0.0, 14.0, 0.2, 0.4, 0.3, 24.0),
        "left": (6.0, 0.0, 16.0, 0.2, 0.3, 0.3, 20.0),
        "right": (2.0, 0.0, 16.0, 0.2, 0.3, 0.3, 20.0),
        "tip": -8.0,
        "sing": (0.3,) * MANY,
        "slump": (0.0,) * MANY,
        "feet": ((-0.22, 0.0, 0.0, 12.0), (0.14, 0.0, 0.0, -6.0)),
    }
    sink = {
        **land,
        "case": (0.0, 0.0, -0.6),
        "pitch": 3.0,
        "bass": (12.0, 0.0, 20.0, -0.55, 0.3, 0.55, 20.0),
        "left": (30.0, 4.0, 22.0, -0.2, 0.2, 0.6, 16.0),
        "right": (22.0, 3.0, 26.0, -0.2, 0.2, 0.6, 16.0),
        "aside": 60.0,
        "tip": 0.0,
        "spring": each(4, -0.34, -0.05),
        "slump": each(5, 4.0, 30.0),
        "sing": (0.15,) * MANY,
        "stops": (1.0, 0.3, 0.8, 0.5),
    }
    down = {
        **sink,
        "case": (0.0, 0.0, -0.68),
        "pitch": 2.0,
        "bass": (17.0, 0.0, 24.0, -0.95, 0.2, 0.8, 14.0),
        "left": (40.0, 6.0, 26.0, -0.3, 0.1, 0.95, 12.0),
        "right": (30.0, 4.0, 30.0, -0.3, 0.1, 0.95, 12.0),
    }
    last = {**down, "bass": (15.0, 0.0, 24.0, -0.86, 0.9, 0.5, 28.0), "case": (0.0, 0.0, -0.64)}
    gone = {**down, "bass": (18.5, 0.0, 26.0, -1.02, 0.3, 0.98, 18.0), "case": (0.0, 0.0, -0.7), "pitch": 1.0}
    droop = []
    for k, to in enumerate((40.0, 57.0, 64.0, 71.0, 66.0)):  # each hangs its head in its turn, and it swings once
        t = max(0.0, (i - 4.5 - 0.7 * k) / 3)
        droop.append(to * (t * t * (3 - 2 * t) if t < 1 else 1 - 0.12 * math.sin((t - 1) * 5) * math.exp(1.2 - 1.2 * t)))
    c = keys(
        i,
        dict(
            crown=[
                (6, (0, -0.2, -0.6, 4.2, 14.0)),
                (7, (0.3, -0.2, -1.6, 4.9, 60.0)),
                (8, (1, -0.4, -1.7, 3.1, 170.0)),
                (9, (1, -0.6, -1.7, 0.3, 372.0)),
                (10, (1, -0.9, -1.7, 1.1, 340.0)),
                (11, (1, -1.1, -1.7, 0.34, 366.0)),
                (12, (1, -1.15, -1.7, 0.3, 376.0)),
                (13, (1, -1.15, -1.7, 0.3, 374.0)),
            ]
        ),
    )
    return act(
        i,
        [(0, {}), (1, shock), (2, shock), (5, knee), (6, land), (9, sink), (11, down), (12, down), (13, last), (15, gone)],
        droop=tuple(droop),
        burst=min(1.0, max(0.0, (i - 2.4) / 7.0)),
        crown=c["crown"],
        puffs=((max(0.0, min(1.0, (i - 3) / 9)), 0.9 if i >= 4 else 0.0), (max(0.0, min(1.0, (i - 5) / 9)), 0.8 if i >= 6 else 0.0)),
        tunes=(REST["tunes"][0], REST["tunes"][0], (20.0, (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.25, 0.5, 0.66)[i], 0.6)),
    )


STUFFS = STUFFS | dict(
    gold=stuff((255, 200, 78), (108, 58, 8), 1.0, 0.42),
    horn=stuff((255, 208, 92), (104, 52, 6), 1.0, 0.14),
    gold2=stuff((255, 190, 62), (104, 52, 6), 1.0, 0.34),
    enamel=stuff((255, 246, 224), (84, 62, 56), 0.7, 0.2),
    walnut=stuff((128, 48, 56), (40, 10, 18), 1.0, 0.6),
    cloth=stuff((50, 98, 176), (12, 24, 60), 1.0, 0.4),
    hide=stuff((62, 66, 104), (16, 16, 34), 1.0, 0.5),
    strip=stuff((255, 206, 88), (104, 56, 6), 1.0, 0.2, 0.8),
)

FOES = {"organ_boss": dict(make=great, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(80, 20, 20), boss=True, stuffs=STUFFS, **VIEW)}
