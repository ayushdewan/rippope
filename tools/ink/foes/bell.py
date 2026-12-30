"""The cracked bell, awake: a rogue in a cloak of bronze. The canons it once hung by are its crown, the verdigris that has run down from there its
cape, the crack that put it out of work its sly mouth, and the clapper is the one foot it has. So it hops.

A bell rings by bending: the lip goes oval, first one way and then the other, with four places in between that stand still. `ringing` does that to
everything that is cast on it. The clapper hangs from the crown and swings by itself, late, except where it is stood upon.

Crown and skin can be exchanged: `bell(CROWN, SKIN, **pose)`. `canons` and `cast` are the old church bell.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from clock import at
from kit import LETTERS, TAU, Foe, about, curve, move, scale, stuff, turn, unit, v
from steam import drift, facing, wisp
from still import play

VIEW = dict(yaw=30, raised=10)

HIGH = 2.95  # from the lip to the shoulder that carries the crown
# The outside of the bell, from the lip up: radius and height. The thickest part, where the clapper strikes, is the sound bow.
SIDE = [(1.6, 0.0), (1.63, 0.06), (1.6, 0.16), (1.5, 0.34), (1.36, 0.6), (1.24, 0.92), (1.15, 1.26), (1.09, 1.6), (1.045, 1.94), (1.0, 2.24),
        (0.95, 2.46),
        (0.86, 2.64), (0.7, 2.79), (0.48, 2.89), (0.3, HIGH)]
WALL = 0.13
HOOK = 2.62  # how high in the bell the clapper hangs
LONG = 3.2  # of the clapper, from there to the middle of the ball
BALL = 0.46
FACE_AT = 180 + 33  # where on the bell the face is: 180 is toward the hero, 270 toward the viewer

REST = dict(
    foot=(0.0, 0.0),  # where the ball stands on the floor, and how high
    lean=-7.0,  # of the bell, degrees toward the hero
    roll=-5.0,  # and toward the viewer
    turn=0.0,  # round its axis
    sink=0.0,  # how far the bell has come down over its foot
    bell_at=None,  # a frame of the lip, when it does not stand on its foot
    clapper=(0.0, 0.0),  # degrees off the axis of the bell when it swings: toward the hero, toward the viewer
    reach=0.0,  # how much longer the clapper has got
    ring=(0.0, 0.0),  # how oval the lip is, and which way: a part of its radius, degrees
    lids=(0.5, 0.36),  # the eye near the hero and the other; 0 open, 1 shut
    glance=(-0.4, -0.1),  # the pupils: along and up, -1..1
    brow=(10.0, -10.0),  # above 0 it scowls, below it is worried
    grin=0.0,  # how much wider the crack stands open
    curl=0.0,  # how much more its corner is drawn up
    split=0.0,  # how far it has run on toward the crown
    crown=(0.0, 0.0),  # how high it hops, and degrees that it is tipped toward the hero
    crown_at=None,  # a frame, when it has come off
    sound=0.0,  # 0..1 how far the ringing has spread
    loud=1.0,
)


# ---------------------------------------------------------------------------------------------------------------------
# Where everything is
# ---------------------------------------------------------------------------------------------------------------------
def bones(p):
    """The frames of all that moves, in the room."""
    x, z = p["foot"]
    ball = v(x, 0, z + BALL + 0.1)
    if p["bell_at"] is None:
        # It stands on the clapper like an umbrella on its stick
        stick = move(*ball) @ turn("x", p["roll"]) @ turn("y", -p["lean"])
        lip = stick @ move(0, 0, LONG - HOOK - p["sink"]) @ turn("z", p["turn"])
        clapper, rod = stick, LONG - p["sink"]
    else:
        lip = p["bell_at"] @ turn("z", p["turn"])
        a, b = p["clapper"]
        rod = LONG + p["reach"]
        clapper = p["bell_at"] @ move(0, 0, HOOK) @ turn("x", -b) @ turn("y", a) @ move(0, 0, -rod)
    hop, tip = p["crown"]
    crown = lip @ move(0, 0, HIGH - 0.03 + hop) @ about((-0.4, 0, 0), "y", -tip) if p["crown_at"] is None else p["crown_at"]
    return dict(lip=lip, clapper=clapper, crown=crown, rod=rod)


def radius(z):
    return np.interp(z, [q[1] for q in SIDE], [q[0] for q in SIDE])


def wrap(q):
    """Lays a sheet round the bell: x along its girth as one reads, from the middle of the face, y up, z out."""
    r = radius(q[:, 1])
    a = math.radians(FACE_AT) + q[:, 0] / np.maximum(r, 0.3)
    r = r + q[:, 2]
    return np.stack([r * np.cos(a), r * np.sin(a), q[:, 1]], 1)


def ringing(p):
    """The lip goes oval; the shoulder, where the metal is stiff, hardly moves."""
    much, way = p["ring"]

    def bend(q):
        a = np.arctan2(q[:, 1], q[:, 0]) - math.radians(way)
        k = 1 + much * np.cos(2 * a) * np.clip(1 - q[:, 2] / HIGH, 0, 1) ** 1.3
        return np.stack([q[:, 0] * k, q[:, 1] * k, q[:, 2]], 1)

    return bend


# ---------------------------------------------------------------------------------------------------------------------
# What is cast on it
# ---------------------------------------------------------------------------------------------------------------------
STROKES = {
    "V": ([[(0, 1), (0.3, 0), (0.6, 1)]], 0.6),
    "I": ([[(0.05, 0), (0.05, 1)]], 0.1),
    "S": ([[(0.52, 0.84), (0.4, 0.97), (0.2, 0.98), (0.06, 0.84), (0.08, 0.65), (0.27, 0.52), (0.46, 0.38), (0.5, 0.18), (0.36, 0.03), (0.14, 0.02),
            (0.0, 0.16)]], 0.54),
    "C": ([[(0.6, 0.84), (0.42, 0.98), (0.2, 0.93), (0.04, 0.7), (0.0, 0.45), (0.06, 0.2), (0.24, 0.02), (0.46, 0.03), (0.6, 0.17)]], 0.6),
    "M": ([[(0, 0), (0.05, 1), (0.36, 0.25), (0.67, 1), (0.72, 0)]], 0.72),
    "P": ([[(0, 0), (0, 1), (0.3, 1), (0.47, 0.88), (0.47, 0.64), (0.3, 0.5), (0, 0.5)]], 0.48),
    "L": ([[(0, 1), (0, 0), (0.46, 0)]], 0.46),
    "G": ([[(0.6, 0.84), (0.42, 0.98), (0.2, 0.93), (0.04, 0.7), (0.0, 0.45), (0.06, 0.2), (0.24, 0.02), (0.46, 0.03), (0.6, 0.17), (0.6, 0.44),
            (0.36, 0.44)]], 0.62),
    "+": ([[(0.25, 0.12), (0.25, 0.88)], [(0, 0.55), (0.5, 0.55)]], 0.5),
}


def inscribe(f, mat, text, high, mid, z, out, weight=0.16, gap=0.3):
    """Raised letters round the bell, their middle `mid` along the girth from the middle of the face."""
    glyphs = [STROKES.get(ch) or LETTERS[ch] for ch in text]
    x = mid - (sum(g[1] + gap for g in glyphs) - gap) * high / 2
    for lines, wide in glyphs:
        for line in lines:
            for a, b in zip(line, line[1:]):
                a, b = v(x + a[0] * high, z + a[1] * high), v(x + b[0] * high, z + b[1] * high)
                d = unit(np.append(b - a, 0))[:2] * weight * high / 2
                s = v(-d[1], d[0])
                f.plate(mat, [a - d - s, b + d - s, b + d + s, a - d + s], 0.05, out)
        x += (wide + gap) * high


def strip(f, mat, xs, top, low, out=0.02, thick=0.04):
    """Something flat and long on the sheet of the bell, between two outlines above each other."""
    n = len(xs)
    rows = [np.column_stack([xs, y, np.full(n, z)]) for y, z in ((low, out - thick), (low, out), (top, out), (top, out - thick))]
    pts, tri = np.vstack(rows), []
    for r in range(3):
        for i in range(n - 1):
            a, b = r * n + i, (r + 1) * n + i
            tri += [(a, a + 1, b), (a + 1, b + 1, b)]
    return f.add(mat, pts, tri, False)


def hoop(f, mat, z, wide, out):
    """A moulding round the bell."""
    r = float(radius(z))
    lo, hi = float(radius(z - wide / 2)), float(radius(z + wide / 2))
    f.lathe(mat, [(lo - 0.03, z - wide / 2), (lo + out * 0.7, z - wide * 0.42), (r + out, z), (hi + out * 0.7, z + wide * 0.42),
                  (hi - 0.03, z + wide / 2)], 56, crease=60)


def cast(f, p):
    """The skin of the old church bell: bronze, gone green from the shoulders down, with gilt mouldings, a motto and a row of lilies."""
    f.lathe("bronze", SIDE, 56, crease=50)
    f.lathe("maw", [(1.6, 0.0), (1.45, 0.02), (1.36, 0.3), (1.2, 0.62), (1.05, 1.0), (0.95, 1.6), (0.85, 2.2), (0.6, 2.6), (0.05, 2.74)], 48)
    with f.shaped(wrap):
        # The cape: what has run down has dried in tongues
        n = 97
        a = np.linspace(-math.pi, math.pi, n)
        for lo, hi in ((0, 48), (48, 96)):
            t = a[lo:hi + 1]
            low = 2.02 - 0.16 * np.sin(5 * t + 0.6) - 0.13 * np.abs(np.sin(8.5 * t + 1.1)) ** 3 - 0.1 * np.sin(13 * t)
            steps = [2.72, 2.56, 2.44, 2.3, 2.16]
            rows = [np.column_stack([t * radius(z), np.full(len(t), z), np.full(len(t), 0.02)]) for z in steps]
            rows.append(np.column_stack([t * radius(low), low, np.full(len(t), 0.02)]))
            m, tri = len(t), []
            for r in range(len(rows) - 1):
                for i in range(m - 1):
                    q, w = (r + 1) * m + i, r * m + i
                    tri += [(q, q + 1, w), (q + 1, w + 1, w)]
            f.add("verdigris", np.vstack(rows), tri, True)
    for z, wide, out, mat in ((0.2, 0.1, 0.045, "gilt"), (0.4, 0.07, 0.035, "gilt"), (2.03, 0.055, 0.035, "gilt"), (2.38, 0.055, 0.035, "gilt"),
                              (2.6, 0.08, 0.05, "gilt")):
        hoop(f, mat, z, wide, out)
    with f.shaped(wrap):
        inscribe(f, "gilt", "+VIVOS+VOCO+", 0.215, 0.22, 2.1, 0.03)
        inscribe(f, "gilt", "1859", 0.3, 1.42, 0.92, 0.025, 0.2)
        # Lilies hang from the band like a fringe
        for k in range(-7, 15):
            x = 0.293 * (k + 0.5) * 1.02
            if abs(x) < 1.0:
                continue
            f.plate("gilt", [(x - 0.03, 1.99), (x - 0.085, 1.88), (x - 0.03, 1.83), (x, 1.7), (x + 0.03, 1.83), (x + 0.085, 1.88), (x + 0.03, 1.99)],
                    0.05, 0.02)


# ---------------------------------------------------------------------------------------------------------------------
# Face
# ---------------------------------------------------------------------------------------------------------------------
def black(f, draw, *args, **more):
    """An opening, drawn on the bell but as dark as the inside of it: the light is looked for behind the wall."""
    with f.turning("z", 0, lit=move(0, 0, -0.6)):
        return draw("dark", *args, **more)


def crack(f, p):
    """It starts at the lip, climbs in jags, and then thinks better of it and turns into a grin."""
    g, c = p["grin"], p["curl"]
    # Up from the lip: middle line, half width
    climb = [(1.02, 0.0, 0.1), (0.88, 0.2, 0.085), (1.0, 0.36, 0.07), (0.8, 0.55, 0.065), (0.9, 0.72, 0.055), (0.7, 0.88, 0.05)]
    left = [(x - w * (1 + g), y) for x, y, w in climb]
    right = [(x + w * (1 + g), y) for x, y, w in climb]
    ink = functools.partial(black, f, f.plate)
    for plate, more, out in ((functools.partial(f.plate, "edge"), 0.045, 0.014), (ink, 0.0, 0.03)):
        for i in range(len(climb) - 1):
            plate([(left[i][0] - more, left[i][1]), (right[i][0] + more, right[i][1]), (right[i + 1][0] + more, right[i + 1][1] + more * 0.6),
                          (left[i + 1][0] - more, left[i + 1][1] + more * 0.6)], 0.03, out)
    grin(f, p)
    # And from its corner a hair of a crack runs on toward the crown
    s = p["split"]
    way = [(0.74, 0.95), (0.92, 1.12), (0.86, 1.36), (1.04, 1.6), (0.94, 1.88), (1.08, 2.24)]
    for i in range(len(way) - 1):
        k = min(max(s * 5 - i, 0.0), 1.0)
        a, b = v(*way[i]), v(*way[i])
        b = a + (v(*way[i + 1]) - a) * max(k, 1e-3)
        w = max(0.055 * min(s * 2, 1.0) * (1 - 0.14 * i) * min(k * 4, 1.0), 1e-4)
        ink([(a[0] - w, a[1]), (a[0] + w, a[1]), (b[0] + w * 0.8, b[1]), (b[0] - w * 0.8, b[1])], 0.03, 0.035)


def grin(f, p):
    """The mouth, with teeth of torn bronze."""
    g, c = p["grin"], p["curl"]
    n = 15
    t = np.linspace(0, 1, n)
    xs = 0.8 - 1.5 * t  # from the crack to the corner that is drawn up
    mid = 0.94 - 0.2 * np.sin(np.pi * t * 0.86) + (0.3 + 0.16 * c) * t**2.2
    half = (0.115 + 0.12 * g) * np.sin(np.pi * np.clip(0.1 + 0.9 * t, 0, 1)) ** 0.75 + 0.008
    jag = np.where(np.arange(n) % 2, 1.0, -1.0) * 0.05 * np.sin(np.pi * t) ** 0.5
    top, low = mid + half + jag * 0.8, mid - half + jag
    strip(f, "edge", xs, low - 0.05, top + 0.05, 0.02)
    black(f, functools.partial(strip, f), xs, low, top, 0.035)


def eyes(f, p):
    """Two holes in the casting with something awake behind them, under lids of bronze."""
    gx, gy = p["glance"]
    for s, x in ((-1, -0.42), (1, 0.4)):
        lid, slant = p["lids"][0 if s < 0 else 1], p["brow"][0 if s < 0 else 1]
        with f.frame(move(x, 1.5, 0.0), turn("z", s * 5)):
            wide, high = 0.27, 0.2
            t = np.linspace(0, 1, 13)
            xs = (t * 2 - 1) * wide
            top, low = high * np.sqrt(1 - (2 * t - 1) ** 2 * 0.985), -high * np.sqrt(1 - (2 * t - 1) ** 2 * 0.985) * 0.85
            strip(f, "gilt", xs * 1.25, top * 1.25 + 0.02, low * 1.25 - 0.02, 0.035)
            strip(f, "hole", xs * 1.06, top * 1.06, low * 1.06, 0.045)
            strip(f, "glare", xs, top, low, 0.055)
            px, py = gx * 0.13, gy * 0.07
            black(f, f.plate, [(px + 0.052 * math.cos(a), py + 0.125 * math.sin(a)) for a in np.linspace(0, TAU, 12, endpoint=False)], 0.03, 0.065)
            cut = high * 1.1 * (1 - 1.95 * min(max(lid, 0.02), 0.98))
            edge = np.minimum(cut + np.linspace(-1, 1, 13) * s * slant * 0.004, top * 1.12)
            brim = np.maximum(edge, low * 1.1)
            strip(f, "lid", xs * 1.12, np.maximum(top * 1.14, edge + 0.004), brim, 0.085, 0.05)
            black(f, functools.partial(strip, f), xs * 1.14, brim + 0.022, brim - 0.026, 0.1, 0.03)  # lashes, or a shut eye would be an empty disc
        with f.frame(move(x, 1.5 + 0.33, 0), turn("z", s * slant)):
            f.plate("gilt", [(-0.3, -0.05), (-0.1, 0.0), (0.12, 0.0), (0.3, -0.05), (0.31, 0.0), (0.12, 0.085), (-0.1, 0.085), (-0.31, 0.0)], 0.09,
                    0.05)


# ---------------------------------------------------------------------------------------------------------------------
# Crown and clapper
# ---------------------------------------------------------------------------------------------------------------------
def canons(f):
    """What a bell is hung by: six loops round a stem. It wears them as a crown."""
    f.lathe("gilt", [(0.05, 0), (0.56, 0), (0.59, 0.05), (0.56, 0.1), (0.58, 0.13), (0.58, 0.25), (0.55, 0.29), (0.05, 0.29)], 36, crease=30)
    for k in range(6):
        a = 60 * k + 20
        with f.frame(turn("z", a)):
            f.tube("gilt", curve([(0.5, 0, 0.2), (0.68, 0, 0.46), (0.62, 0, 0.72), (0.38, 0, 0.8), (0.1, 0, 0.66)], 18),
                   [0.085, 0.08, 0.075, 0.075, 0.08], 12)
            f.ball("gilt", (0.66, 0, 0.62), 0.085, 12)
            f.ball("ruby" if k % 2 else "verdigris", (0.585, 0, 0.19), (0.05, 0.075, 0.06), 12)
    f.lathe("gilt", [(0.05, 0.2), (0.17, 0.2), (0.13, 0.5), (0.17, 0.72), (0.2, 0.8), (0.12, 0.88), (0.05, 0.88)], 20)
    f.ball("gilt", (0, 0, 0.98), 0.13, 16)


def foot(f, rod=LONG):
    """The clapper, its ball in the origin: an iron rod, the ball that strikes, and the flight below that gives it its swing. Here it is the toe."""
    f.lathe("iron", [(0.04, rod), (0.1, rod - 0.02), (0.1, 0.9), (0.13, 0.6), (0.17, 0.3)], 18)
    f.lathe("gilt", [(0.1, 0.42), (0.21, 0.43), (0.22, 0.49), (0.21, 0.55), (0.1, 0.56)], 20)
    f.ball("iron", (0, 0, 0), (BALL * 1.06, BALL * 1.06, BALL), 28)
    f.lathe("steel", [(BALL * 1.0, -0.05), (BALL * 1.1, -0.05), (BALL * 1.1, 0.05), (BALL * 1.0, 0.05)], 30)
    f.lathe("iron", [(0.05, -BALL - 0.1), (0.2, -BALL - 0.1), (0.22, -BALL - 0.04), (0.17, -BALL + 0.1)], 20)


def bell(crown, skin, /, **pose):
    f = Foe()
    hang(f, crown, skin, {**REST, **pose})
    return f


def face(f, p):
    crack(f, p)
    eyes(f, p)


def hang(f, crown, skin, p, look=face):
    """A bell with all that belongs to it."""
    b = bones(p)
    with f.frame(b["clapper"]), f.turning("z", 0, lit=move(-6, -6, 0)):  # or it would always stand in the shade of the hem
        foot(f, b["rod"])
    with f.frame(b["lip"]), f.shaped(ringing(p)):
        skin(f, p)
        with f.shaped(wrap), f.turning("z", 0):  # throws no shade, or the shade would stay on the bronze when the face moves
            look(f, p)
    with f.frame(b["crown"]):
        crown(f)
    sound(f, p, b["lip"])


def sound(f, p, lip):
    """What is heard, as it is drawn: arcs on both sides, which spread and get thin."""
    t = p["sound"]
    used = 0 < t < 1
    with f.frame(move(*at(lip, 0, 0, 1.7)), turn("z", -VIEW["yaw"]), scale(1.0 if used else 1e-4)):
        for side in (0, 180):
            for k in range(2):
                r = 1.3 + 0.28 * k + 0.46 * t
                a = np.radians(np.linspace(-1, 1, 13) * (24 - 5 * k) + side + (14 if side == 0 else -14))
                thick = 0.06 * p["loud"] * (1 - t) ** 0.7 * np.sqrt(1.02 - np.linspace(-1, 1, 13) ** 2) + 0.004
                f.tube("sound", np.stack([r * np.cos(a), 0 * a, r * np.sin(a)], 1), thick, 8)


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """It leans over and back upon its foot, looks about, and hums."""
    w = i / 24 * TAU
    s, late = math.sin(w), math.sin(w - 0.8)
    blink = {17: 0.75, 18: 0.99, 19: 0.75}.get(i)
    a, b = REST["lids"]
    look = math.sin(w - 0.4) + math.sin(0.4)
    return dict(
        lean=REST["lean"] + 2.6 * s, roll=REST["roll"] + 0.6 * (math.cos(w) - 1), crown=(0.0, 1.8 * (late + math.sin(0.8))),
        lids=(blink or a, blink or b), glance=(REST["glance"][0] + 0.35 * look, REST["glance"][1]),
        grin=0.16 * (1 - math.cos(2 * w)) / 2, curl=0.5 * (1 - math.cos(w)) / 2,
    )


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    """Frame `i` on the way through `poses`, each a frame number and what differs then from the start."""
    return {**START, **play(i, START, poses, **fixed)}


def rung(i, struck, much, beat=2.0, last=5.0):
    """How oval the lip is `i` frames into a clip in which it is `struck`: this way and that way, and dying away."""
    t = i - struck
    return 0.0 if t < 0 else much * math.cos(TAU * t / beat) * math.exp(-t / last * 2)


def tipped(x, deg, to=0.0, back=1.5):
    """The bell on its lip: `deg` over toward the direction `to`, where 0 is away from the hero and 270 toward the viewer.
    Its hem is wide, so it sits further `back` than its foot has stood, or it would hang over the lower edge of the picture."""
    a = math.radians(to)
    return move(x, back, 0) @ about((1.63 * math.cos(a), 1.63 * math.sin(a), 0), (-math.sin(a), math.cos(a), 0), deg)


def hung(x, z, deg, roll=0.0, back=0.0):
    """The bell in the air: where the hook of its clapper is, and how far its top is over, away from the hero."""
    return move(x, back, z) @ turn("x", roll) @ turn("y", deg) @ move(0, 0, -HOOK)


def hit(i):
    """It rings, and it is the only one who minds."""
    back = dict(lean=-25.0, roll=-9.0, foot=(0.05, 0.0), lids=(0.98, 0.98), brow=(26.0, 26.0), grin=0.5, curl=-0.8, crown=(0.34, -16.0))
    over = dict(lean=-17.0, roll=-6.0, foot=(0.14, 0.16), lids=(0.98, 0.98), brow=(28.0, 28.0), grin=0.2, curl=-1.4, crown=(0.26, 6.0))
    fore = dict(lean=5.0, roll=-2.0, foot=(0.05, 0.0), lids=(0.4, 0.86), brow=(24.0, 26.0), grin=-0.3, curl=-1.2, crown=(0.02, 14.0),
                glance=(-0.8, 0.0))
    sour = dict(lean=-9.0, lids=(0.42, 0.7), brow=(12.0, 20.0), grin=-0.2, curl=-0.6, crown=(0.0, -4.0), glance=(-0.8, 0.0))
    return act(i, [(0, {}), (1, back), (2, over), (4, fore), (6, sour), (7, {})],
               ring=(0.0 if i == 7 else rung(i, 1, 0.13), 20.0), sound=0.0 if i in (0, 7) else i / 7)


KICK = 0.62  # how much the clapper stretches


def strike(i):
    """It squats over its foot, hops, comes down on the hind edge of its hem with the mouth of the bell toward the hero, and kicks from under it."""
    squat = dict(sink=0.5, lean=3.0, lids=(0.56, 0.5), brow=(16.0, 14.0), grin=0.1, curl=1.2, glance=(-0.8, -0.1))
    face = dict(lids=(0.42, 0.3), brow=(20.0, 18.0), grin=0.5, curl=1.5, glance=(-0.9, 0.2))
    yell = dict(lids=(0.2, 0.12), brow=(24.0, 22.0), grin=1.3, curl=1.4, glance=(-0.9, 0.2))
    wince = dict(lids=(0.9, 0.5), brow=(18.0, 12.0), grin=0.5, curl=0.6, glance=(-0.8, 0.0))
    p = act(i, [(0, {}), (2, squat), (3, face), (6, face), (7, yell), (8, yell), (10, wince),
                (12, {**squat, "sink": 0.32, "lean": -9.0, "curl": 0.4}), (13, {})])
    # The bell by itself: hook, tilt; the clapper: off the axis, longer
    way = {3: (0.36, 4.1, 10, -8, -0.15), 4: (0.55, 4.2, 27, -20, -0.7), 5: (0.72, 3.7, 44, -26, -1.0), 6: (0.72, 3.0, 54, -4, -0.6),
           7: (0.77, 2.86, 57, 27, KICK),
           8: (0.8, 2.86, 57, 24, KICK * 0.7), 9: (0.78, 2.95, 52, 4, -0.2), 10: (0.62, 3.45, 34, -22, -0.45), 11: (0.42, 4.0, 14, -13, -0.15)}
    if i in way:
        x, z, deg, off, more = way[i]
        spin = {3: 4.0, 4: 14.0, 5: 24.0, 6: 30.0, 7: 32.0, 8: 32.0, 9: 28.0, 10: 16.0, 11: 5.0}[i]
        p.update(bell_at=hung(x, z, deg, START["roll"] * (1 - spin / 32)), clapper=(off, 0.0), reach=more, turn=spin, sink=0.0)
    hop = {3: (-0.0, -4.0), 4: (0.05, -8.0), 5: (0.2, -14.0), 6: (0.28, -8.0), 7: (0.04, 8.0), 8: (0.0, 4.0), 9: (0.0, -5.0), 10: (0.04, -6.0),
           11: (0.08, 0.0), 12: (0.26, 4.0)}
    base = START["crown"]
    if i in hop:
        p["crown"] = (hop[i][0], base[1] + hop[i][1])
    p["ring"] = (0.0 if i == 13 else rung(i, 7, 0.09, last=4.0), 20.0)
    p["sound"] = (i - 6) / 6 if 7 <= i < 12 else 0.0
    return p


def fall(i):
    """The crack runs on up to the shoulder. It sits down over its own foot, rocks round on its hem, tips back and is silent,
    with the foot stuck out in front; and there the crown comes down."""
    shock = dict(lean=-24.0, roll=-8.0, lids=(0.04, 0.02), brow=(-22.0, -22.0), grin=0.7, curl=-0.6, crown=(0.2, -10.0), glance=(0.0, 0.4))
    swing = dict(lean=9.0, roll=-2.0, foot=(0.04, 0.0), lids=(0.04, 0.02), brow=(-26.0, -24.0), grin=1.0, curl=-1.2, crown=(0.0, 12.0),
                 glance=(0.3, 0.7))
    up = dict(lean=-8.0, foot=(0.0, 0.0), sink=-0.1, lids=(0.02, 0.02), brow=(-28.0, -26.0), grin=0.8, curl=-1.6, crown=(0.12, -4.0),
              glance=(0.4, 0.9))
    drop = dict(lids=(0.02, 0.02), brow=(-28.0, -28.0), grin=0.5, curl=-1.8, glance=(0.0, 1.0))
    dizzy = dict(lids=(0.45, 0.3), brow=(-14.0, -20.0), grin=0.2, curl=-1.6, glance=(0.4, -0.3))
    out = dict(lids=(0.8, 0.7), brow=(-8.0, -12.0), grin=0.0, curl=-1.8, glance=(-0.4, -0.6))
    still = dict(lids=(0.98, 0.98), brow=(-10.0, -12.0), grin=-0.35, curl=-2.0, glance=(-0.4, -0.6))
    p = act(i, [(0, {}), (1, shock), (3, swing), (5, up), (7, drop), (10, dizzy), (12, out), (14, still), (15, still)],
            split=float(np.interp(i, [0, 1, 2, 4, 6], [0, 0.1, 0.4, 0.75, 1])))
    p["ring"] = (rung(i, 1, 0.13) + rung(i, 7, 0.09), 20.0)
    p["sound"] = i / 6 if 1 <= i < 6 else 0.0
    # Down over the foot, then round on the hem as a coin does that has been spun: faster and lower
    sits = {6: hung(0.2, 3.25, 5, -3, 0.7), 7: tipped(0.08, 3, 190), 8: tipped(0.06, 13, 75), 9: tipped(0.04, 12, 330), 10: tipped(0.02, 9, 225),
            11: tipped(0.0, 8, 110),
            12: tipped(0.0, 9, 15), 13: tipped(0.0, 17, 0), 14: tipped(0.0, 13, 0), 15: tipped(0.0, 14.5, 0)}
    if i in sits:
        m = sits[i]
        p.update(bell_at=m, sink=0.0, lean=0.0, roll=0.0, turn={6: 0.0, 7: 2.0, 8: 8.0, 9: 16.0, 10: 22.0, 11: 24.0}.get(i, 24.0))
        # The clapper swings about inside, its ball on the floor, until the hem has lifted far enough in front; then the foot slips out
        hook, floor = at(m, 0, 0, HOOK), BALL + 0.11
        inside = {6: 2, 7: 6, 8: 13, 9: -10, 10: 4, 11: 12, 12: 21}
        if i in inside:
            a = math.radians(inside[i])
            d = v(-math.sin(a), 0, -math.cos(a))
            d = d * (floor - hook[2]) / (m[:3, :3] @ d)[2]
        else:
            ball = v(hook[0] - {13: 2.0, 14: 2.2}.get(i, 2.16), hook[1] - 0.35, floor + (0.1 if i == 13 else 0.0))
            d = m[:3, :3].T @ (ball - hook)
        ball = hook + m[:3, :3] @ d
        p["reach"] = float(np.linalg.norm(d)) - LONG
        p["clapper"] = (math.degrees(math.atan2(-d[0], -d[2])), math.degrees(math.asin(-d[1] / np.linalg.norm(d))))
        # The crown stays in the air when the bell goes down, turns over once and lands on the toe
        on = move(*ball) @ turn("y", -16) @ turn("x", 8) @ move(0, 0, BALL * 0.62)
        fly = {6: (0.3, 0.3, 4.4, -8), 7: (0.0, 0.4, 4.5, -30), 8: (-0.55, 0.4, 4.6, -90), 9: (-1.1, 0.4, 4.4, -165), 10: (-1.55, 0.4, 3.9, -245),
               11: (-1.85, 0.5, 3.05, -315),
               12: (-2.0, 0.6, 1.95, -366)}
        if i in fly:
            x, y, z, deg = fly[i]
            p["crown_at"] = move(x, y, z) @ turn("y", deg)
        else:
            p["crown_at"] = move(0, 0, 0.14 if i == 14 else 0.0) @ on @ turn("y", {13: 13, 14: -7}.get(i, 0))
    return p


STUFFS = dict(
    bronze=stuff((214, 124, 58), (82, 32, 10), 1.0, 0.5),
    verdigris=stuff((104, 204, 178), (12, 62, 60), 1.0, 0.45),
    edge=stuff((255, 206, 122), (110, 54, 14), 1.0, 0.1, 0.8),
    lid=stuff((176, 88, 48), (62, 22, 10), 1.0, 0.35),
    glare=stuff((255, 244, 140), (130, 84, 8), 0.95, 0.0, 0.7, True),
    dark=stuff((74, 26, 40), (20, 6, 14), 1.0, 0.75, 0.85),
    sound=stuff((255, 238, 176), (120, 84, 40), 0.7, 0.0, 0.6, True),
    ruby=stuff((220, 44, 60), (80, 6, 20), 1.0, 0.2, 0.8),
)


# ---------------------------------------------------------------------------------------------------------------------
# The quarter bells: four small ones who never strike together
# ---------------------------------------------------------------------------------------------------------------------
RIGHT, NEAR = v(math.cos(math.radians(30)), -0.5, 0), v(-0.5, -math.cos(math.radians(30)),
                                                        0)  # on the floor: to the right on the sheet, to the viewer


def loop(f):
    """What a small bell is hung by."""
    f.lathe("gilt", [(0.05, 0), (0.5, 0), (0.54, 0.06), (0.5, 0.14), (0.36, 0.2), (0.2, 0.34), (0.05, 0.36)], 28, crease=30)
    with f.frame(move(0, 0, 0.66), turn("z", 60), turn("x", 90)):
        f.ring("gilt", 0.36, 0.105, segs=28, thin=12)
    f.ball("gilt", (0, 0, 1.13), 0.12, 14)


def quarter(metal, band, trim, mark, f, p):
    """The skin of a small bell: smooth, a colored band round the shoulder, and its number in large figures."""
    f.lathe(metal, SIDE, 44, crease=50)
    f.lathe("maw", [(1.6, 0.0), (1.45, 0.02), (1.36, 0.3), (1.2, 0.62), (1.05, 1.0), (0.95, 1.6), (0.85, 2.2), (0.6, 2.6), (0.05, 2.74)], 36)
    f.lathe(band, [(float(radius(z)) + out, z) for z, out in ((2.08, 0.0), (2.09, 0.03), (2.3, 0.03), (2.5, 0.03), (2.51, 0.0))], 44)
    for z, wide, out in ((0.22, 0.17, 0.075), (2.05, 0.1, 0.06), (2.55, 0.1, 0.06)):
        hoop(f, trim, z, wide, out)
    with f.shaped(wrap):
        inscribe(f, trim, mark, 0.62, 1.62, 0.56, 0.035, 0.2, 0.34)


def cheeky(f, p):
    """The face of a small one: larger eyes, and a mouth that is not cracked."""
    with f.frame(move(0.05, 0.9, 0), scale(1.12, 1.12, 1), move(0, -0.98, 0)):
        grin(f, p)
    with f.frame(move(0, 1.56, 0), scale(1.3, 1.3, 1), move(0, -1.5, 0)):
        eyes(f, p)


# To the right on the sheet, toward the viewer, how large, how far it is turned; crown and skin; and what its face adds to that of the big one
GANG = (
    ((-1.85, 0.5, 0.55, 0.0), loop, functools.partial(quarter, "brass2", "ruby", "bronze", "I"),
     dict(brow=(12.0, 24.0), lids=(0.0, -0.1), grin=0.35, curl=0.5)),
    ((-0.62, -0.9, 0.7, 0.0), canons, functools.partial(quarter, "verdigris", "plum", "gilt", "II"),
     dict(brow=(-26.0, 22.0), lids=(-0.3, 0.12), grin=0.0, curl=1.0)),
    ((0.5, 1.1, 0.45, 6.0), loop, functools.partial(quarter, "rose", "cream2", "gilt", "III"),
     dict(brow=(-30.0, -10.0), lids=(-0.45, -0.32), grin=0.6, curl=-0.4)),
    ((1.5, -0.6, 0.84, 8.0), canons, functools.partial(quarter, "bronze", "verdigris", "gilt", "IV"),
     dict(brow=(18.0, 26.0), lids=(0.1, 0.16), grin=-0.1, curl=-0.6)),
)
# Which frame of the clip of the big bell each of them is in. They ring one after the other, and what starts late catches up
PEAL = {
    "hit": ((0, 1, 2, 3, 4, 5, 6, 7), (0, 0, 1, 2, 3, 4, 6, 7), (0, 0, 0, 1, 2, 4, 6, 7), (0, 0, 1, 2, 3, 5, 6, 7)),
    "strike": ((0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13), (0, 1, 2, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13),
               (0, 1, 1, 2, 2, 3, 4, 5, 6, 7, 9, 10, 12, 13),
               (0, 0, 1, 1, 2, 2, 3, 4, 6, 7, 8, 10, 12, 13)),
    "fall": ((0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15), (0, 0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 15),
             (0, 0, 0, 1, 2, 3, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15), (0, 0, 0, 1, 1, 3, 4, 5, 6, 8, 9, 10, 12, 13, 14, 15)),
}
LEAP = {3: 0.1, 4: 0.25, 5: 0.4, 6: 0.55, 7: 0.6, 8: 0.6, 9: 0.5, 10: 0.3, 11: 0.12}  # how far they jump at the hero


def quarters(four=({},) * 4):
    f = Foe()
    for ((x, y, size, turned, *_), crown, skin, own), change in zip(GANG, four):
        p = {**REST, **change}
        for k, more in own.items():
            p[k] = tuple(a + b for a, b in zip(p[k], more)) if isinstance(more, tuple) else p[k] + more
        with f.frame(move(*(RIGHT * x + NEAR * y)), turn("z", turned), scale(size), move(-p.pop("leap", 0.0), 0, 0)):
            hang(f, crown, skin, p, cheeky)
    return f


def in_turn(clip, i):
    """A clip of the big bell, played by four. In the idle one the small ones swing twice as fast, every other one against the rest, and none as far
    as the big bell, or four of them would be a crowd."""
    if clip == "idle":
        four = []
        for q, far in ((2 * i, 0.5), (-i, 0.7), (-2 * i, 0.5), (i, 0.7)):
            p = idle(q % 24)
            four.append({**p, **{k: START[k] + (p[k] - START[k]) * far for k in ("lean", "roll")}})
        return dict(four=tuple(four))
    move_ = dict(hit=hit, strike=strike, fall=fall)[clip]
    four = [{**move_(row[i]), "leap": LEAP.get(row[i], 0.0) * (k > 0) if clip == "strike" else 0.0} for k, row in enumerate(PEAL[clip])]
    if clip == "hit":  # the big one stands at the edge of the sheet, there is no room for a full swing
        four[3]["lean"] = START["lean"] + (four[3]["lean"] - START["lean"]) * 0.6
    return dict(four=tuple(four))


GANG_STUFFS = dict(
    brass2=stuff((250, 198, 84), (100, 56, 8), 1.0, 0.4),
    rose=stuff((232, 132, 108), (92, 28, 24), 1.0, 0.42),
    plum=stuff((132, 74, 128), (40, 14, 42), 1.0, 0.4),
    cream2=stuff((255, 238, 200), (92, 60, 34), 0.8, 0.2, 0.7),
)


# ---------------------------------------------------------------------------------------------------------------------
# The raw bell: as it comes out of the pit
# ---------------------------------------------------------------------------------------------------------------------
SHEET = facing(**VIEW)
# Where the sand of the mould still sticks: along the girth, height, half its width and height, and when it comes off in the end
CLODS = ((1.5, 1.72, 0.32, 0.26, 0.05), (2.25, 1.05, 0.42, 0.36, 0.2), (1.25, 0.42, 0.42, 0.2, 0.4), (-1.12, 1.28, 0.24, 0.4, 0.12),
         (-0.35, 0.28, 0.5, 0.17, 0.5),
         (-1.45, 0.42, 0.36, 0.24, 0.3), (2.75, 1.75, 0.36, 0.26, 0.25), (0.62, 2.0, 0.34, 0.15, 0.1), (-0.72, 1.98, 0.28, 0.13, 0.35))


def rough(f, p):
    """Bronze as the pit gives it up: black with scale, a seam where the halves of the mould met, burnt sand on it, and the founder's chalk."""
    f.lathe("bronze", SIDE, 56, crease=50)
    f.lathe("maw", [(1.6, 0.0), (1.45, 0.02), (1.36, 0.3), (1.2, 0.62), (1.05, 1.0), (0.95, 1.6), (0.85, 2.2), (0.6, 2.6), (0.05, 2.74)], 48)
    for z, wide, out in ((0.2, 0.12, 0.05), (2.03, 0.07, 0.04), (2.6, 0.09, 0.055)):
        hoop(f, "gilt", z, wide, out)
    with f.shaped(wrap):
        z = np.linspace(0.12, 2.5, 11)  # the seam, torn off by hand
        for x in (1.12, -1.35):
            r = radius(z) / 1.24
            f.add("gilt", np.vstack([np.column_stack([x * r + dx, z, np.where(np.arange(11) % 2, 0.075, 0.045) * (dx == 0)]) for dx in (-0.045, 0,
                                                            0.045)]),
                  [t for a in (0, 11) for i in range(10) for t in ((a + i, a + i + 11, a + i + 1), (a + i + 11, a + i + 12, a + i + 1))])
        inscribe(f, "chalk", "13T", 0.44, 1.78, 0.98, 0.03, 0.2, 0.3)
        # The cap of loam round the shoulders is too hard for any brush
        n = 33
        for lo in (0, 32):
            t = np.linspace(-math.pi, math.pi, 65)[lo:lo + n]
            low = 2.14 - 0.12 * np.abs(np.sin(3.5 * t + 0.6)) - 0.1 * np.abs(np.sin(6 * t + 1.1)) - 0.05 * np.sin(11 * t)
            rows = [np.column_stack([t * radius(q), np.full(n, q), np.full(n, h)]) for q, h in ((2.76, 0.03), (2.62, 0.1), (2.46, 0.09), (2.3, 0.11))]
            rows += [np.column_stack([t * radius(low + up), low + up, np.full(n, h)]) for up, h in ((0.05, 0.1), (0.0, 0.0))]
            f.add("sand", np.vstack(rows), [q for r in range(5) for i in range(n - 1) for q in (((r + 1) * n + i, (r + 1) * n + i + 1, r * n + i),
                                                                                              ((r + 1) * n + i + 1, r * n + i + 1, r * n + i))], True)
        for k in range(16):
            t = k * 2.4
            f.ball("sand2" if k % 3 else "sand", (((t + math.pi) % TAU - math.pi) * 0.98, 2.28 + 0.12 * (k % 3), 0.08), (0.1, 0.07, 0.06), 10)
        for k, (x, y, wide, high, when) in enumerate(CLODS):
            f.ball("fresh", (x, y, 0.0), (wide * 0.82, high * 0.8, 0.02), 14)  # it shines where that has been
            with f.frame(scale(1.0 if p["shed"] <= when else 1e-4)):
                for dx, dy, size, mat in ((0, 0, 1.0, "sand"), (0.55, -0.45, 0.6, "sand2"), (-0.5, 0.4, 0.66, "sand"), (0.1, 0.75, 0.4, "sand2")):
                    f.ball(mat, (x + dx * wide, y + dy * high, 0.01), (wide * size, high * size, 0.1), 12)


def sprues(f):
    """The canons, still with the metal on them that filled the channels of the mould: a runner, two risers, and wires of the core."""
    canons(f)
    for x, y, r, high, lean_ in ((0.0, 0.0, 0.22, 1.3, -7), (0.36, -0.36, 0.15, 1.02, 14), (-0.4, 0.3, 0.14, 0.92, -18)):
        with f.frame(move(x, y, 0.2), turn("y", lean_)):
            z = np.linspace(0, high, 9)
            f.lathe("bronze", [(r * (1 + 0.14 * math.sin(q * 11)), q) for q in z], 16, crease=170)
            f.lathe("fresh", [(r * 1.02, high - 0.02), (r * 0.9, high + 0.05), (0.02, high + 0.04)], 16)  # where it was sawn off
            f.ball("sand", (r * 0.7, -r * 0.5, high * 0.5), (r * 0.6, r * 0.7, r), 10)
    for k in range(4):
        a = 1.1 + k * 1.7
        c, s = math.cos(a), math.sin(a)
        f.tube("gilt", curve([(0.5 * c, 0.5 * s, 0.2), (0.7 * c, 0.7 * s, 0.7), (0.95 * c, 0.95 * s, 1.0 + 0.12 * (k % 2))], 9), 0.03, 6)


def raw(**pose):
    p = {**REST, "shed": 0.0, "crumbs": 0.0, "smoke": 0.0, **pose}
    f = Foe()
    hang(f, sprues, rough, p)
    b = bones(p)
    # Sand that trickles from the hem, and the clods when they come off
    for k, x in enumerate((-0.75, 0.35, 1.3, 2.0)):
        t = (p["crumbs"] + 0.27 * k + 0.1) % 1.0
        q = wrap(np.array([[x, 0.05, 0.0]]))[0]
        x, y, z = at(b["lip"], *q)
        with f.passing(move(x, y, max(z - 0.75 * t * t, 0.05)), scale(1.0 if 0.02 < t < 0.98 and p["shed"] == 0 else 1e-4)):
            f.ball("sand", (0, 0, 0), 0.06 - 0.025 * t, 8)
    for k, (x, y, wide, high, when) in enumerate(CLODS):
        t = min(max((p["shed"] - when) / 0.3, 0.0), 1.0)
        start = at(b["lip"], *wrap(np.array([[x, y, 0.1]]))[0])
        # In front of the hem, on the last strip of floor: three heaps of different height, not a row
        heap, layer = k % 3, k // 3
        end = RIGHT * ((-1.35, 0.35, 1.7)[heap] + (0.0, 0.34, -0.2)[layer]) + NEAR * (0.3 - 0.1 * layer) + v(0, 0, 0.15 + (0.0, 0.05, 0.27)[layer])
        for j, (dx, dz, size) in enumerate(((0, 0, 1.0), (0.3, -0.03, 0.55), (-0.27, -0.02, 0.7))):
            to = start + (end + RIGHT * dx + v(0, 0, dz) - start) * v(t, t, t * t)
            to = to + v(0, 0, 0.62 * wide * math.sin(math.pi * t))  # it rolls, and must not cut into the floor
            with f.passing(move(*to), turn("y", 180 * t + 50 * j * (1 - t)), scale(1.0 if t > 0 else 1e-4)):
                f.ball("sand2" if j == 1 else "sand", (0, 0, 0), (wide * 0.62 * size, wide * 0.5 * size, 0.17 * size), 10)
    # The smoke drifts to the side: straight up it would need the room that the bell can have
    top = at(b["crown"], -0.1, 0, 1.25)
    for k in range(2):
        t = (p["smoke"] + 0.5 * k + 0.12) % 1.0
        wisp(f, SHEET, drift(SHEET, top, 0.2 + 0.5 * t, 0.1 * t), 0.25 if p["shed"] < 0.6 else 0.0, t, seed=5 + k, lean=60)
    return f


def hot(clip, i):
    """The clips of the old bell, with sand and smoke."""
    n = {"idle": 24, "hit": 7, "strike": 13, "fall": 15}[clip]
    p = dict(idle=idle, hit=hit, strike=strike, fall=fall)[clip](i)
    p["crumbs"] = p["smoke"] = i / n % 1.0
    if clip == "strike":  # smaller on the sheet than the old bell, so its clapper has to come farther out
        p["reach"] += {6: 0.1, 7: 0.34, 8: 0.28, 9: 0.12}.get(i, 0.0)
    if clip == "fall":
        p["shed"] = float(np.interp(i, [0, 1, 7, 12], [0, 0.06, 0.45, 0.85]))
    return p


RAW = dict(
    bronze=stuff((118, 88, 92), (28, 16, 24), 1.0, 0.5),
    gilt=stuff((156, 112, 92), (44, 22, 22), 1.0, 0.44),
    verdigris=stuff((198, 146, 92), (80, 44, 20), 1.0, 0.3),
    ruby=stuff((118, 88, 92), (28, 16, 24), 1.0, 0.5),
    fresh=stuff((255, 176, 92), (110, 48, 10), 1.0, 0.16, 0.7),
    sand=stuff((240, 206, 142), (110, 72, 34), 1.0, 0.22, 0.8),
    sand2=stuff((204, 156, 100), (90, 52, 24), 1.0, 0.3, 0.8),
    chalk=stuff((255, 250, 238), (150, 130, 120), 0.6, 0.0, 0.4, True),
    edge=stuff((255, 136, 48), (130, 30, 4), 1.0, 0.0, 0.8, True),  # it is still hot inside
    lid=stuff((204, 156, 100), (90, 52, 24), 1.0, 0.26),
    glare=stuff((255, 206, 96), (150, 62, 4), 1.0, 0.0, 0.7, True),
    dark=stuff((74, 22, 28), (20, 4, 10), 1.0, 0.75, 0.85),
)


FOES = {
    "bell": dict(make=functools.partial(bell, canons, cast), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(130, 40, 40),
                 stuffs=STUFFS, **VIEW),
    "bell_quarters": dict(make=quarters, clips={c: functools.partial(in_turn, c) for c in ("idle", "hit", "strike", "fall")}, room=(84, 30, 40),
                          stuffs={**STUFFS, **GANG_STUFFS}, **VIEW),
    "bell_raw": dict(make=raw, clips={c: functools.partial(hot, c) for c in ("idle", "hit", "strike", "fall")}, room=(116, 56, 40),
                     stuffs={**STUFFS, **RAW}, **VIEW),
}
