"""The church organ, awake: seven pipes in one carved case, and all of them sing. A pipe really has a mouth with two lips and an ear on either side of
it, so nothing had to be added but eyes. The bellows under the case are the lungs, and since there are two of them they are also the feet.

The row runs along x, small to tall away from the hero, and its front is the side toward the viewer. A chord is a visible thing: `chord` draws the
staff that is blown out of the pipes, with the notes on it.

Three things can be exchanged, and each is a function: `organ(CASE, PIPE, PIPES, **pose)`. `gothic` is the carved case, `flue` one singer, and `SEVEN`
says how large they are.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import UPRIGHT, joint
from clock import at, disc
from kit import TAU, Foe, aim, curve, keys, move, scale, stuff, turn, v
from steam import band, drift, facing, wisp
from still import play

VIEW = dict(yaw=-24, raised=9)
SHEET = facing(**VIEW)
NONE = 1e-4
EDGE, AIM, GAP = -4.3, 3.5, 0.33  # of the staff in the sheet: how far left it reaches, how high it is there, and from line to line

LEGS, WIDE, DEEP = (-1.32, 1.32), 1.42, 1.2  # where the bellows stand, and how large they are
FOOT, LONG = 0.34, 0.98  # how high a foot is, and how long a bellows is at rest
HIGH = 1.06  # of the case without its cornice
TOE = HIGH + 0.2  # where the pipes stand, as the case sees it

# The singers from the smallest on: radius, how high the mouth is, how high the pipe is
SEVEN = [(0.215, 0.62, 1.42), (0.23, 0.76, 1.72), (0.25, 0.9, 2.04), (0.27, 1.04, 2.38), (0.295, 1.18, 2.74), (0.32, 1.32, 3.12), (0.345, 1.46, 3.54)]
N = len(SEVEN)


def row(x):
    return (float(x),) * N


REST = dict(
    case=(0.0, 0.0, 0.0),  # how far it is from where it stands: x, y, z
    pitch=0.0,  # toward the hero
    roll=0.0,  # toward the viewer
    twist=0.0,
    feet=((0.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 0.0)),  # front and rear: x, y, z, and turned toward the viewer
    lean=row(0),  # every pipe in its hole: degrees toward the hero
    nod=row(0),  # and toward the viewer
    look=(20.0, 17.0, 15.0, 13.0, 11.0, 9.0, 8.0),  # the face turned to the hero
    hop=row(0),
    slid=((0.0, 0.0),) * N,  # out of its hole: along the row, and toward the viewer
    open=row(0.12),  # 0 shut, 1 as wide as it goes
    lids=row(0.3),
    brow=row(0),  # degrees, up in the middle
    stops=(0.0,) * 6,  # how far the knobs are out; there are six
    tunes=((0.0, 0.0, 0.0),) * 3,  # notes that leave a pipe: which one, 0..1 of the way, and how much it sinks
    chord=(0.0, 0.0, 0.0),  # the staff from the pipes to the hero: where it ends and where it begins, 0..1 of the way, and how far its wave has run
    blast=0.0,  # 0..1: rings before the pipes
    puffs=((0.0, 0.0), (0.0, 0.0)),  # air that is pressed out of the front and the rear bellows: its age and its size
)


# ---------------------------------------------------------------------------------------------------------------------
# Bellows
# ---------------------------------------------------------------------------------------------------------------------
def pleats(f, mat, low, high, size, folds=5, rib=0.18, bulge=0.0, mat2="strip"):
    """A square bellows from the frame `low` to the frame `high`. A rib keeps its length, so the folds go in deep when it is pressed flat."""
    n = 2 * folds + 1
    gap = np.linalg.norm(high[:3, 3] - low[:3, 3]) / (n - 1)
    deep = math.sqrt(max(rib * rib - min(gap, rib * 0.97) ** 2, 0.0))
    pts = []
    for i in range(n):
        t = i / (n - 1)
        s = np.array(size) / 2 + (deep if i % 2 else 0.0) * 0.55 - deep * 0.3 + bulge * math.sin(math.pi * t)
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            pts.append(at(low, x * s[0], y * s[1], 0) * (1 - t) + at(high, x * s[0], y * s[1], 0) * t)
    tri = []
    for i in range(n - 1):
        for j in range(4):
            a, b = i * 4 + j, i * 4 + (j + 1) % 4
            tri += [(a, b, a + 4), (b, b + 4, a + 4)]
    f.add(mat, pts, tri)
    # Strips of leather over the outer edges
    for i in range(1, n, 2):
        q = [np.array(k) for k in pts[i * 4 : i * 4 + 4]]
        f.beam(mat2, q[0], q[1], 0.05, 0.05)
        f.beam(mat2, q[1], q[2], 0.05, 0.05)


def leg(f, p, k, case, long=LONG, stand=LEGS, size=(WIDE, DEEP)):
    """A bellows between the case and a carved foot."""
    WIDE, DEEP = size
    x, y, z, deg = p["feet"][k]
    foot = move(stand[k] + x, y, z) @ turn("z", deg)
    with f.frame(foot):
        f.block("walnut", (WIDE + 0.12, DEEP + 0.12, 0.15), (0, 0, FOOT - 0.09), 0.04)
        f.block("gilt", (WIDE + 0.16, DEEP + 0.16, 0.05), (0, 0, FOOT - 0.18), 0.012)
        # A paw as good furniture has it: four toes toward the hero and the viewer
        f.block("walnut", (WIDE - 0.2, DEEP - 0.1, 0.2), (0.04, 0.02, 0.1), 0.05)
        for y in (-0.4, -0.05, 0.3):
            f.ball("walnut", (-WIDE / 2 - 0.02, y, 0.13), (0.3, 0.17, 0.14), 16)
            f.tube("gilt", curve([(-WIDE / 2 - 0.24, y, 0.15), (-WIDE / 2 - 0.37, y, 0.12), (-WIDE / 2 - 0.42, y, 0.01)], 8), [0.07, 0.055, 0.01], 10)
        for x in (-0.42, 0.0, 0.42):
            f.ball("walnut", (x, -DEEP / 2 - 0.01, 0.13), (0.18, 0.25, 0.14), 16)
            f.tube("gilt", curve([(x, -DEEP / 2 - 0.2, 0.15), (x, -DEEP / 2 - 0.31, 0.12), (x, -DEEP / 2 - 0.35, 0.01)], 8), [0.07, 0.055, 0.01], 10)
    top = case @ move(stand[k], 0, -0.1)
    pleats(f, "hide", foot @ move(0, 0, FOOT), top, (WIDE, DEEP), round(5 * long / LONG))
    with f.frame(top):
        f.block("walnut", (WIDE + 0.12, DEEP + 0.12, 0.13), (0, 0, 0.05), 0.03)


# ---------------------------------------------------------------------------------------------------------------------
# The case
# ---------------------------------------------------------------------------------------------------------------------
def lancet(w, h, n=9):
    """A pointed arch, `w` wide and `h` high, standing on the origin; from the lower right corner around to the lower left."""
    r = w * 1.05
    top = math.acos((r - w / 2) / r)
    a = np.linspace(0, top, n)
    right = np.stack([w / 2 - r + r * np.cos(a), h - r * math.sin(top) + r * np.sin(a)], 1)
    left = right[::-1][1:] * (-1, 1)
    return np.vstack([[(w / 2, 0)], right, left, [(-w / 2, 0)]])


def window(f, w, h):
    """Blind tracery on the sheet of the frame: cloth behind a gilded arch with a foil in its head."""
    arch = lancet(w, h)
    f.plate("cloth", arch, 0.03, 0.01)
    f.tube("gilt", np.column_stack([arch, np.full(len(arch), 0.03)]), 0.032, 8)
    c = h - w * 0.62
    for a in (90, 210, 330):
        with f.frame(move(0.1 * w / 0.44 * math.cos(math.radians(a)), c + 0.1 * w / 0.44 * math.sin(math.radians(a)), 0.03)):
            f.ring("gilt", 0.085 * w / 0.44, 0.018, segs=16, thin=6)
    f.beam("gilt", (0, 0, 0.03), (0, c - 0.17 * w / 0.44, 0.03), 0.035, 0.035)


def pinnacle(f, x, y, high, w=0.25):
    """A buttress at a corner of the case that ends in a spire with crockets."""
    f.block("walnut", (w, w, high + 0.1), (x, y, high / 2 - 0.05), 0.02)
    f.block("walnut", (w + 0.1, w + 0.1, 0.1), (x, y, high), 0.02)
    f.block("gilt", (w + 0.06, w + 0.06, 0.05), (x, y, high - 0.07), 0.01)
    with f.frame(move(x, y, high + 0.05), turn("z", 45)):
        f.lathe("walnut", [(0.02, 0), (w * 0.66, 0), (0.035, w * 2.4), (0.01, w * 2.4)], 4, False)
        for k in range(4):
            for t in (0.25, 0.6):
                r = (w * 0.66) * (1 - t) + 0.05 * t
                a = math.radians(90 * k)
                f.ball("gilt", (r * math.cos(a), r * math.sin(a), w * 2.4 * t), 0.045, 8)
    f.ball("gilt", (x, y, high + 0.05 + w * 2.5), 0.075, 12)


def gothic(f, p, corner=None):
    """The case in its own frame: x along the row, z up from its floor. `corner` is what stands on its buttresses."""
    w, d = 4.36, 1.36
    f.block("walnut", (w, d, HIGH), (0, 0, HIGH / 2), 0.03)
    for z, more, t, mat in (
        (0.06, 0.18, 0.16, "walnut"),
        (0.17, 0.1, 0.05, "gilt"),
        (HIGH - 0.06, 0.12, 0.06, "gilt"),
        (HIGH + 0.02, 0.22, 0.12, "walnut"),
        (HIGH + 0.1, 0.36, 0.05, "gilt"),
        (HIGH + 0.16, 0.3, 0.09, "walnut"),
    ):
        f.block(mat, (w + more, d + more, t), (0, 0, z), 0.02)
    # A crest of leaves along the edge, as choir screens have it
    leaf = [(-0.075, 0), (0.075, 0), (0.05, 0.05), (0.085, 0.1), (0.03, 0.13), (0, 0.2), (-0.03, 0.13), (-0.085, 0.1), (-0.05, 0.05)]
    for k in range(19):
        with f.frame(move((k - 9) * 0.225, -d / 2 - 0.1, HIGH + 0.2), UPRIGHT):
            f.plate("gilt", leaf, 0.05)
    for k in range(5):
        with f.frame(move(w / 2 + 0.1, (k - 2) * 0.225, HIGH + 0.2), turn("z", 90), UPRIGHT):
            f.plate("gilt", leaf, 0.05)
    # Between the legs hangs an apron cut like two leaves
    half = curve([(0.62, -0.02), (0.56, -0.13), (0.38, -0.11), (0.26, -0.16), (0.1, -0.19), (0.0, -0.34)], 16)
    with f.frame(move(0, -d / 2 + 0.05, 0.02), UPRIGHT):
        f.plate("walnut", np.vstack([half, half[::-1][1:] * (-1, 1)]), 0.1)
        for e in (-1, 1):
            q = (half + (0, 0.045)) * (e, 1)
            f.tube("gilt", np.column_stack([q, np.full(16, 0.05)]), 0.022, 6)
    # Tracery on the front and on the side that is seen
    with f.frame(move(0, -d / 2, 0.24), UPRIGHT):
        for k in range(5):
            with f.frame(move((k - 2) * 0.6, 0, 0)):
                window(f, 0.46, 0.7)
    with f.frame(move(w / 2, 0, 0.24), turn("z", 90), UPRIGHT):
        for x in (-0.3, 0.3):
            with f.frame(move(x, 0, 0)):
                window(f, 0.46, 0.7)
    # The stops: ivory knobs that come out when it plays with all it has
    for k in range(6):
        out = 0.08 + 0.2 * p["stops"][k]
        x, z = (-1.77, 1.77)[k // 3], 0.38 + 0.2 * (k % 3)
        with f.frame(move(x, -d / 2, z), UPRIGHT):
            f.lathe("walnut", [(0.02, 0), (0.045, 0), (0.045, out), (0.02, out)], 10)
            f.lathe("ivory", [(0.02, out - 0.02), (0.085, out - 0.02), (0.095, out + 0.03), (0.07, out + 0.07), (0.02, out + 0.08)], 14)
    for x, y, high in ((-w / 2, -d / 2, 1.6), (w / 2, -d / 2, 1.72), (w / 2, d / 2, 2.2)):
        (corner or pinnacle)(f, x, y, high)


# ---------------------------------------------------------------------------------------------------------------------
# The singers
# ---------------------------------------------------------------------------------------------------------------------
def patch(f, mat, r, xs, lo, hi, t):
    """A piece of sheet laid on a pipe of radius `r`, `t` thick: for every place across, how low and how high it goes."""
    k = len(xs)
    on = lambda q, z: np.stack([q * np.sin(xs / r), -q * np.cos(xs / r), z], 1)
    lo, hi = np.broadcast_to(lo, k), np.broadcast_to(hi, k)
    pts = np.vstack([on(r + t, lo), on(r + t, (lo + hi) / 2), on(r + t, hi), on(r - 0.02, lo), on(r - 0.02, hi)])
    tri = []
    for i in range(k - 1):
        for a, b in ((0, k), (k, 2 * k), (3 * k, 0), (2 * k, 4 * k)):
            tri += [(a + i, a + i + 1, b + i), (a + i + 1, b + i + 1, b + i)]
    f.add(mat, pts, tri)


def flue(f, size, wide, lids, brow, dye, trim="gilt", tin="tin"):
    """A pipe on its toe, z up, its face toward the viewer. `wide` 0..1 is how far the mouth is open."""
    r, mouth, high = size
    k = r / 0.28
    # Foot, body, and what is painted on it
    f.lathe(
        tin,
        [
            (0.03, -0.12),
            (0.075, -0.12),
            (0.09, 0.0),
            (r, mouth - 0.24 * k),
            (r, high),
            (r - 0.035, high),
            (r - 0.035, high - 0.4),
            (0.03, high - 0.4),
        ],
        28,
        crease=24,
    )
    f.lathe("hole", [(0.03, high - 0.12), (r - 0.04, high - 0.12), (r - 0.036, high - 0.02)], 24)
    for z, t, mat in ((high - 0.035, 0.07, trim), (high - 0.19, 0.17, dye), (high - 0.32, 0.045, trim)):
        f.lathe(mat, [(r - 0.01, z - t / 2), (r + 0.016, z - t / 2), (r + 0.016, z + t / 2), (r - 0.01, z + t / 2)], 28)
    # Tall ones have more to show: a band above the brows and a row of lozenges between the two
    if high - mouth > 1.5:
        z = mouth + 0.72 * k
        f.lathe(dye, [(r - 0.01, z - 0.05), (r + 0.014, z - 0.05), (r + 0.014, z + 0.05), (r - 0.01, z + 0.05)], 28)
        for q in (z - 0.07, z + 0.07):
            f.lathe(trim, [(r - 0.01, q - 0.018), (r + 0.02, q - 0.018), (r + 0.02, q + 0.018), (r - 0.01, q + 0.018)], 28)
        rows = max(1, round((high - 0.36 - z - 0.1) / 0.34))
        for j in range(rows):
            for a in (-0.72, 0.0, 0.72):
                xs, c = np.linspace(-1, 1, 5), z + 0.1 + (high - 0.36 - z - 0.1) * (j + 0.5) / rows
                patch(f, dye, r, a * r + xs * 0.075, c - 0.13 * (1.02 - np.abs(xs)), c + 0.13 * (1.02 - np.abs(xs)), 0.008)
    # The mouth: as it opens it goes round, and the upper lip goes up into the arch above it
    w, h = r * (0.8 - 0.2 * wide), k * (0.018 + 0.17 * wide)
    c = mouth + 0.02 * k - 0.05 * k * wide
    xs = np.linspace(-1, 1, 15)
    bow = np.sqrt(np.maximum(1 - xs * xs, 0))
    patch(f, "maw", r, xs * w, c - h * bow, c + h * bow + 0.002, 0.012)
    x2 = np.linspace(-1, 1, 15) * r * 0.86
    ox = np.sqrt(np.maximum(1 - (x2 / w) ** 2, 0))
    leaf = 1 - np.abs(xs) ** 0.8
    patch(f, trim, r, x2, c + h * ox + 0.004, c + h * ox + 0.004 + k * (0.045 + 0.42 * leaf), 0.02)
    patch(f, "lid", r, x2, c - h * ox - 0.004 - k * (0.045 + 0.2 * leaf), c - h * ox - 0.004, 0.014)
    a = np.linspace(0, TAU, 29)
    q = np.stack([w * 1.02 * np.cos(a), (h + 0.012) * np.sin(a)], 1)
    f.tube(
        "lip",
        np.stack([(r + 0.022) * np.sin(q[:, 0] / r), -(r + 0.022) * np.cos(q[:, 0] / r), c + q[:, 1]], 1),
        [k * (0.016 + 0.022 * abs(math.sin(t))) for t in a],
        10,
        caps=False,
    )
    # Its ears, as every pipe has them so that it speaks well
    for s in (-1, 1):
        b = s * 1.08
        with f.frame(move(r * math.sin(b), -r * math.cos(b), c), turn("z", math.degrees(b))):
            f.block(tin, (0.03, 0.16 * k, 0.3 * k), (0, -0.05 * k, 0), 0.008)
    # Eyes to either side of the arch
    for s in (-1, 1):
        b = s * 0.56
        n = v(math.sin(b), -math.cos(b), 0)
        e = 0.092 * k
        with f.frame(
            aim(n * (r - 0.005) + v(0, 0, mouth + 0.36 * k), n + v(-0.15, 0, 0), up=(0, 0, 1)), turn("z", -90)
        ):  # x to the side, y up, z out
            f.lathe(tin, [(e * 1.25, -0.02), (e * 1.25, 0.012), (e, 0.03), (0.02, 0.03)], 18)
            f.lathe("paper", [(e, 0.02), (e * 0.9, 0.04), (0.02, 0.045)], 18, crease=80)
            f.lathe("hole", [(e * 0.52, 0.044), (0.01, 0.05)], 12, crease=80)
            shut = 1 - 2 * min(max(lids, 0.02), 0.98)
            t = math.degrees(math.asin(shut))
            f.plate("lid", disc(e * 1.06, 15, t, 180 - t), 0.03, 0.05)
            edge = [
                (
                    e * 1.06 * math.cos(math.radians(g)) * math.cos(math.asin(shut)),
                    e * 1.06 * (shut - 0.34 * max(0.0, lids - 0.5) * math.sin(math.radians(g))),
                    0.07,
                )
                for g in np.linspace(0, 180, 9)
            ]
            f.tube("ink", edge, 0.016 * k, 6)
            with f.frame(move(0, e * 1.6, 0.03), turn("z", -s * brow)):
                f.tube("ink", [(-e * 0.9, -e * 0.12, 0), (0, e * 0.12, 0), (e * 0.9, -e * 0.12, 0)], 0.022 * k, 6)


# ---------------------------------------------------------------------------------------------------------------------
# Sound
# ---------------------------------------------------------------------------------------------------------------------
def note(f, where, size, deg=0.0, flags=1, heads=1):
    """A note in the sheet, its lowest head at `where`; with three heads it is a chord."""
    with f.named("note"), f.frame(move(*where), SHEET, turn("z", deg), scale(max(size, NONE))):
        top = 0.8 + 0.3 * (heads - 1)
        for k in range(3):
            with f.frame(move(0, 0.3 * k, 0), turn("z", 22), scale(1 if k < heads else NONE)):
                f.plate("note", disc(1, 18) * (0.2, 0.15), 0.05)
        f.plate("note", [(0.12, 0.03), (0.19, 0.03), (0.19, top), (0.12, top)], 0.05)
        for q in range(2):
            y = top - 0.2 * q
            with f.frame(scale(1 if q < flags else NONE)):
                f.plate(
                    "note",
                    [(0.12, y), (0.19, y), (0.3, y - 0.18), (0.42, y - 0.3), (0.4, y - 0.52), (0.34, y - 0.34), (0.19, y - 0.22), (0.12, y - 0.22)],
                    0.05,
                )


def flat(q):
    """A point as the sheet has it: how far right, how far up, how far toward the viewer."""
    return np.array(q, float) @ SHEET[:3, :3]


def streak(f, mat, way, wide):
    """A line of the brush along `way`, whose points are as the sheet has them."""
    d = np.gradient(way[:, :2], axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    n = np.column_stack([-d[:, 1], d[:, 0], d[:, 0] * 0]) * np.array(wide)[:, None] / 2
    with f.frame(SHEET):
        band(f, mat, (way + n)[:, :2], (way - n)[:, :2], float(way[0, 2]))


def staff(f, p, tops, goal=(EDGE, AIM)):
    """Five lines out of the pipes that join to a staff on their way to the hero, a chord at the head of it, and single notes after it. `tops` are the
    frames of the open ends, `goal` how far left and how high in the sheet it ends."""
    EDGE, AIM = goal
    head, tail, run = p["chord"]
    on = head - tail > 0.02
    hide = flat(at(tops[3], 0, 0, -2))
    near = flat(at(tops[0], 0, 0, 0))[2] + 0.5
    ways = []
    for k in range(5):
        a, b = flat(at(tops[k + 1], 0, 0, -0.05)), flat(at(tops[k + 1], 0, 0, 0.35))
        y = AIM + (k - 2) * GAP
        way = curve([a, b, v((b[0] + EDGE) / 2, (b[1] + y) / 2 + (y - b[1]) * 0.3, 0), v(EDGE + 0.04, y, 0)], 90)
        way[:, 2] = near
        ways.append(way)
    t = np.linspace(tail, head, 40)
    u = np.linspace(0, 1, 40)
    wave = lambda t: 0.1 * np.sin(t * 8 - run * 6) * np.minimum(1, t * 2)
    with f.named("sound"):
        for w in ways:
            q = np.stack([np.interp(t * 89, np.arange(90), w[:, n]) for n in range(3)], 1) + np.stack([t * 0, wave(t), t * 0], 1)
            streak(
                f,
                "staff",
                q if on else np.linspace(hide, hide + (1e-3, 0, 0), 40),
                np.minimum(1, np.minimum(u * 5, 3 - 2.2 * u)) * (0.075 if on else NONE),
            )
    for k, (line, back, size) in enumerate(((0, 0.0, 1.5), (3, 0.36, 0.95), (1, 0.52, 0.9), (4, 0.72, 0.8), (2, 0.84, 0.8))):
        t = min(0.87, head - 0.1) - back
        there = on and tail < t
        size *= min(1.0, (1 - tail) * 2.5)
        q = np.array([np.interp(max(t, 0) * 89, np.arange(90), ways[line][:, n]) for n in range(3)]) + v(0, wave(np.array([t]))[0], 0.3)
        note(f, (q if there else hide) @ SHEET[:3, :3].T, size if there else NONE, 9 * math.sin(k * 2.0 + run * 5), 1 + k % 2, 3 if k == 0 else 1)


def rings(f, t, tops, goal=(EDGE, AIM)):
    """Sound as one feels it: three bows that grow on their way from the pipes to the edge of the sheet."""
    EDGE, AIM = goal
    x, y, near = flat(at(tops[2], 0, 0, 0))
    for k in range(3):
        age = min(1.0, max(0.0, t * 1.8 - 0.4 * k))
        there, size = 0 < age < 1, 0.8 + 1.15 * age
        a = np.radians(np.linspace(-52, 52, 21))
        out = np.stack([np.cos(a), np.sin(a)], 1)
        inner = out - np.stack([0.01 + 0.24 * (1 - age) ** 0.5 * np.cos(a / a[-1] * math.pi / 2), a * 0], 1)
        tip = v(x - 0.1 + (EDGE - 0.02 - x) * age, y + (AIM - y) * age, near - 0.1) if there else flat(at(tops[3], 0, 0, -2))
        with (
            f.named("sound"),
            f.frame(move(*(tip @ SHEET[:3, :3].T)), SHEET, turn("z", 180 - 16 * (1 - age)), scale(size if there else NONE), move(-1, 0, 0)),
        ):
            band(f, "ring", out, inner, 0.0)


# ---------------------------------------------------------------------------------------------------------------------
# All of them
# ---------------------------------------------------------------------------------------------------------------------
def places(sizes, gap=0.05):
    """Where the pipes stand in a row that is as wide as it has to be, with its middle at 0."""
    x, out = 0.0, []
    for r, _, _ in sizes:
        out.append(x + r)
        x += 2 * r + gap
    return [q - (x - gap) / 2 for q in out]


def organ(housing, pipe, sizes, stands=None, toe=TOE, pick=range(N), paint=("lake", "azure"), goal=(EDGE, AIM), long=LONG, **pose):
    """With fewer singers `pick` says which of the seven each of them is in the poses, `stands` where they are along the row, `toe` how high,
    and `paint` what is on them. `long` is the length of the bellows it stands on."""
    p = {**REST, **pose}
    f = Foe()
    x, y, z = p["case"]
    k = long / LONG  # on shorter legs it sinks and rises less, but the front one still has to find room when it bows
    z = z * k + (1 - k) * LEGS[1] * math.sin(math.radians(max(p["pitch"], 0.0)))
    case = move(x, y, FOOT + long + 0.1 + z) @ turn("z", p["twist"]) @ turn("y", -p["pitch"]) @ turn("x", p["roll"])
    for k in (1, 0):
        leg(f, p, k, case, long)
    with f.frame(case):
        housing(f, p)
    mouths, tops = [], []
    for k, i in enumerate(pick):
        size, px = sizes[k], (stands or places(sizes))[k]
        stand = (
            case
            @ move(px + p["slid"][i][0], (-0.12, 0.0)[i % 2] - p["slid"][i][1], toe + p["hop"][i])
            @ turn("y", -p["lean"][i])
            @ turn("x", p["nod"][i])
        )
        # They throw no shade: each would put the next into the dark
        with f.frame(stand), f.spinning("z", -p["look"][i]):
            pipe(f, size, p["open"][i], p["lids"][i], p["brow"][i], paint[i % 2])
        mouths.append(at(stand @ turn("z", -p["look"][i]), 0, -size[0] - 0.12, size[1]))
        tops.append(stand @ move(0, 0, size[2]))
    tops = [tops[min(range(len(tops)), key=lambda k: abs(pick[k] - i))] for i in range(N)]  # what is not there sounds from the next one
    for k, (which, t, sinks) in enumerate(p["tunes"]):
        there = 0 < t < 1
        big = (0.5 + 0.09 * which) * min(1.0, t * 5, (1 - t) * 3)
        where = drift(
            SHEET, at(tops[round(which)], 0, 0, -0.1), -0.3 * t - 0.12 * math.sin(t * 7) - 0.9 * sinks * t, 0.12 + 0.95 * t - 2.4 * sinks * t * t
        )
        note(f, where if there else at(case, 0, 0, 0.5), big if there else NONE, 14 * math.sin(t * 7) + 50 * sinks * t, k % 2 + 1)
    staff(f, p, tops, goal)
    rings(f, p["blast"], tops, goal)
    for k, (age, size) in enumerate(p["puffs"]):
        x, y, z, _ = p["feet"][k]
        q = drift(SHEET, (LEGS[k] + x, y - 0.9, 0.42), -(0.75, 0.55)[k] - 0.6 * age, 0.3 * age)
        size *= min(1.0, max(0.0, (0.72 - age) / 0.25))  # gone before it is drawn out
        wisp(f, SHEET, q if size > 0.01 else at(case, 0, 0, 0.5), size, age, seed=k + 3, lean=160)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How they move
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """Each opens its mouth in its turn, from the smallest to the tallest, and shuts its eyes while it sings. The bellows breathe."""
    w = i / 24 * TAU
    wide, lids = [], []
    for k in range(N):
        d = (i / 24 - (k + 0.5) / N + 0.5) % 1.0 - 0.5  # how far it is from its turn
        s = max(0.0, 1 - (abs(d) * 24 / 4.2) ** 2)
        s = s * s * (3 - 2 * s)
        wide.append(0.1 + 0.8 * s)
        lids.append(0.28 + 0.7 * s)
    return dict(
        open=tuple(wide),
        lids=tuple(lids),
        case=(0.0, 0.0, 0.05 * math.sin(w)),
        pitch=0.5 * math.sin(w - 0.8),
        tunes=((1.0, max(0.0, (i - 3) / 11), 0.0), (4.0, max(0.0, (i - 13) / 10.9), 0.0), (0.0, 0.0, 0.0)),
    )


START = {**REST, **idle(0)}


def act(i, poses, start=START, **fixed):
    """Frame `i` on the way through `poses`, each a frame number and what differs then from the start."""
    return {**start, **play(i, start, poses, **fixed)}


def hit(i, start=START):
    """One of them comes in wrong: it shoots up out of its hole with its mouth wide open, and all the others turn and look at it."""
    jolt = dict(
        case=(-0.1, 0.0, -0.1),
        pitch=-5.0,
        lean=(-9, -9, -8, -7, -6, -5, -3),
        open=(0.0, 0.0, 0.0, 0.9, 0.0, 0.0, 0.0),
        lids=row(0.02),
        brow=row(18),
        hop=(0.06, 0.08, 0.1, 0.34, 0.1, 0.08, 0.06),
        stops=(0.5, 0.2, 0.7, 0.3, 0.8, 0.4),
    )
    wrong = dict(
        case=(-0.04, 0.0, 0.05),
        pitch=-2.5,
        lean=(1, 1, 0, -7, 0, -1, -1),
        open=(0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0),
        brow=(-8, -8, -8, 26, -8, -8, -8),
        lids=(0.2, 0.2, 0.2, 0.02, 0.2, 0.2, 0.2),
        hop=(0.0, 0.0, 0.0, 0.66, 0.0, 0.0, 0.0),
        look=(-30, -34, -38, 16, 50, 46, 42),
        stops=(0.2, 0.1, 0.3, 0.1, 0.3, 0.2),
    )
    stare = {
        **wrong,
        "case": (0.0, 0.0, 0.0),
        "pitch": 1.0,
        "lean": (-1, -2, -3, 2, 4, 3, 2),
        "lids": (0.5, 0.5, 0.5, 0.02, 0.5, 0.5, 0.5),
        "brow": (-20, -20, -20, 28, -20, -20, -20),
        "look": (-46, -52, -58, 14, 66, 60, 54),
        "hop": (0.0, 0.0, 0.0, 0.4, 0.0, 0.0, 0.0),
        "open": (0.0, 0.0, 0.0, 0.3, 0.0, 0.0, 0.0),
        "stops": (0.0,) * 6,
    }
    return act(
        i,
        [(0, {}), (1, jolt), (2, wrong), (4, stare), (5, {**stare, "hop": row(0), "open": row(0.05)}), (7, {})],
        start,
        tunes=(REST["tunes"][0], REST["tunes"][0], (3.0, (0, 0.1, 0.3, 0.5, 0.68, 0.84, 1, 0)[i], 0.0)),
    )


def strike(i, start=START):
    """All stops out, a deep breath, and then the whole row comes down on the front bellows: full organ. It is thrown back like a gun."""
    out = (1.0,) * 6
    breath = dict(case=(-0.12, 0.0, 0.3), pitch=-8.0, twist=-4.0, lean=row(-3), open=row(0.0), lids=row(0.8), brow=row(-10), stops=out)
    hold = {**breath, "case": (-0.16, 0.0, 0.42), "pitch": -9.0, "lean": row(-5), "lids": row(1.0), "brow": row(-18)}
    swing = dict(
        case=(0.05, 0.0, 0.38),
        pitch=17.0,
        twist=20.0,
        lean=row(12),
        open=row(0.55),
        lids=row(0.4),
        brow=row(-22),
        stops=out,
        look=row(4),
        feet=((0.0, -0.2, 0.3, 16.0), (0.0, 0.1, 0.0, 6.0)),
    )
    blow = dict(
        case=(0.42, 0.0, 0.0),
        pitch=32.0,
        twist=38.0,
        lean=row(32),
        open=row(1.0),
        lids=row(0.08),
        brow=row(-26),
        stops=out,
        look=row(0),
        feet=((0.12, -0.42, 0.0, 30.0), (0.0, 0.3, 0.0, 22.0)),
    )
    after = {**blow, "case": (0.46, 0.0, 0.06), "pitch": 29.0, "lean": row(29), "open": row(0.9)}
    back = dict(
        case=(0.1, 0.0, 0.16),
        pitch=8.0,
        twist=12.0,
        lean=row(4),
        open=row(0.2),
        lids=row(0.7),
        brow=row(0),
        stops=(0.4,) * 6,
        feet=((0.05, -0.15, 0.16, 10.0), (0.0, 0.1, 0.08, 8.0)),
    )
    return act(
        i,
        [(0, {}), (3, breath), (5, hold), (6, swing), (7, blow), (8, after), (9, blow), (11, back), (13, {})],
        start,
        chord=((0, 0, 0, 0, 0, 0, 0.1, 1, 1, 1, 1, 1, 0, 0)[i], (0, 0, 0, 0, 0, 0, 0, 0, 0.12, 0.36, 0.62, 0.85, 0, 0)[i], i / 13),
        blast=(0, 0, 0, 0, 0, 0, 0.08, 0.46, 0.66, 0.82, 1, 1, 1, 0)[i],
        puffs=(((0, 0, 0, 0, 0, 0, 0, 0.25, 0.45, 0.62, 0.78, 0.9, 1, 0)[i], 0.6 if 7 <= i < 12 else 0.0), (0.0, 0.0)),
    )


def fall(i, start=START):
    """The air goes out. First the front lung gives way and then the rear one, the pipes topple against each other, and the bass has the last note."""
    shock = dict(
        case=(-0.06, 0.0, 0.16),
        pitch=-5.0,
        open=row(0.7),
        lids=row(0.02),
        brow=row(20),
        hop=(0.12, 0.1, 0.12, 0.1, 0.12, 0.1, 0.12),
        look=row(6),
        stops=(0.8, 0.5, 1.0, 0.6, 0.9, 0.7),
        lean=(-6, -5, -5, -4, -4, -3, -3),
    )
    knee = {
        **shock,
        "case": (-0.12, 0.0, -0.34),
        "pitch": 17.0,
        "open": row(0.5),
        "lids": row(0.1),
        "hop": row(0.0),
        "brow": row(26),
        "lean": (12, 11, 11, 10, 9, 8, 7),
        "feet": ((-0.2, 0.0, 0.0, 14.0), (0.0, 0.0, 0.0, 0.0)),
    }
    land = {
        **knee,
        "case": (0.0, 0.0, -0.86),
        "pitch": 1.0,
        "roll": 2.0,
        "open": row(0.3),
        "lids": row(0.35),
        "hop": (0.16, 0.13, 0.15, 0.12, 0.14, 0.11, 0.1),
        "lean": (-6, -5, -5, -4, -4, -3, -2),
        "feet": ((-0.3, -0.05, 0.0, 22.0), (0.16, 0.0, 0.0, -10.0)),
    }
    # The smallest is thrown out and lies on the floor before the others. What is left in the rear lung is for the bass
    out = lambda x, y: ((x, y),) + ((0.0, 0.0),) * (N - 1)
    first = lambda q, rest: (float(q), *map(float, rest))
    toss = {
        **land,
        "case": (0.0, 0.0, -0.66),
        "pitch": 7.0,
        "lean": (40, 6, 5, 4, 3, 2, 2),
        "hop": first(0.55, (0.05,) * 6),
        "slid": out(-0.25, 0.4),
        "lids": row(0.2),
    }
    topple = {
        **toss,
        "case": (0.0, 0.0, -0.7),
        "pitch": 9.5,
        "lean": (82, 38, 33, 27, 21, 15, 10),
        "hop": first(-1.05, (-0.1, -0.06, -0.12, -0.1, -0.16, -0.12)),
        "slid": out(-0.55, 1.15),
        "nod": (0, 4, 2, 5, 3, 5, 4),
        "lids": row(0.6),
        "open": row(0.4),
    }
    heap = {
        **topple,
        "case": (0.0, 0.0, -0.7),
        "pitch": 10.0,
        "lean": (83, 34, 30.5, 27, 24, 21, 18.5),
        "hop": first(-1.47, (-0.1, -0.06, -0.16, -0.1, -0.2, -0.12)),
        "slid": out(-0.62, 1.2),
        "lids": row(0.9),
        "brow": row(14),
        "open": row(0.2),
        "look": (26, 24, 8, 30, 4, 26, 10),
        "stops": (0.7, 0.3, 1.0, 0.5, 0.2, 0.8),
    }
    bounce = {**heap, "hop": first(-1.36, heap["hop"][1:]), "slid": out(-0.68, 1.2), "lean": first(75, (31, 27, 25, 22, 20, 17))}
    still = {**heap, "lids": row(0.98), "slid": out(-0.72, 1.2), "look": (34, *heap["look"][1:])}
    flat = dict(
        case=(0.0, 0.0, -0.87),
        pitch=2.0,
        lean=(90, 41, 37.5, 34, 31, 28, 25),
        nod=(0, 8, 5, 9, 6, 9, 7),
        slid=out(-0.8, 1.2),
        hop=first(-1.6, (-0.14, -0.1, -0.2, -0.14, -0.24, -0.16)),
    )
    bass = lambda x, y: tuple(row(x)[:-1]) + (float(y),)
    last = {**still, "open": bass(0.14, 0.95), "lids": bass(0.98, 0.45), "brow": bass(14, 28)}
    gone = {**still, **flat, "open": bass(0.14, 0.4), "brow": bass(14, 20)}
    return act(
        i,
        [
            (0, {}),
            (1, shock),
            (2, shock),
            (5, knee),
            (6, land),
            (7, toss),
            (9, topple),
            (10, heap),
            (11, bounce),
            (12, still),
            (13, last),
            (15, gone),
        ],
        start,
        puffs=((max(0.0, min(1.0, (i - 3) / 9)), 0.8 if i >= 4 else 0.0), (max(0.0, min(1.0, (i - 5) / 9)), 0.7 if i >= 6 else 0.0)),
        tunes=(REST["tunes"][0], REST["tunes"][0], (6.0, (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.25, 0.5, 0.66)[i], 1.0)),
    )


# ---------------------------------------------------------------------------------------------------------------------
# The variant `organ_bellows`: before there is a case
# ---------------------------------------------------------------------------------------------------------------------
TALL = 1.92  # of the bare frame
THREE = [(0.37, 0.95, 1.86), (0.43, 1.2, 2.5), (0.5, 1.5, 3.12)]


def lung(f, heave):
    """The great bellows inside the frame, a wedge that opens to the right, with its lead on top and its nozzle toward the hero. `heave` is 0 when it is
    pressed flat and 1 when it is full."""
    long, wide, hinge = 3.35, 1.06, v(-1.62, 0, 0.34)
    deg = 1.5 + 17.5 * heave
    low = move(*hinge)
    top = low @ move(0, 0, 0.07) @ turn("y", -deg)
    pleats(f, "lung", low @ move(long / 2, 0, 0), top @ move(long / 2, 0, 0), (long - 0.1, wide), 3, 0.24, mat2="tape")
    with f.frame(low):
        f.block("deal", (long + 0.1, wide + 0.16, 0.1), (long / 2, 0, -0.05), 0.02)
        with f.frame(move(-0.02, 0, 0.02), turn("y", -90)):
            f.lathe("brass", [(0.03, 0.0), (0.19, 0.0), (0.2, 0.12), (0.12, 0.3), (0.1, 0.92), (0.16, 1.04), (0.12, 1.04), (0.03, 0.9)], 20)
            f.lathe("hole", [(0.03, 0.98), (0.125, 1.02)], 16)
    with f.frame(top):
        f.block("deal", (long + 0.1, wide + 0.16, 0.09), (long / 2, 0, 0.05), 0.02)
        for x in (0.75, 1.65, 2.55):
            f.block("iron", (0.1, wide + 0.2, 0.05), (x, 0, 0.115), 0.012)
        for x, y in ((1.2, -0.22), (2.1, -0.2), (1.2, 0.24), (2.1, 0.24)):
            f.block("lead", (0.56, 0.36, 0.2), (x, y, 0.19), 0.04, taper=(0.86, 0.8))


def handle(f, heave):
    """The lever it is blown with. As the bellows fills, the hand end goes down."""
    pin = v(2.12, -0.42, 0.95)
    with f.frame(move(*pin), turn("y", 24 * heave - 14)):  # x out to the right
        f.beam("ash", (-0.62, 0, 0), (0.5, 0, 0), 0.11, 0.13, bevel=0.02)
        f.tube("ash", [(0.45, 0, 0), (0.75, 0, 0.01), (1.0, 0, 0.05)], [0.06, 0.05, 0.055], 12)
        f.ball("lip", (1.05, 0, 0.06), 0.105, 16)
    joint(f, pin, 0.13)


def timber(f, p):
    """The frame of an organ before anyone has carved a case for it: sills, posts and the wind chest, open all round, and behind the singers the bare
    timbers that say how large the case will be."""
    w, d, h, heave = 4.3, 1.3, TALL, p["heave"]
    lung(f, heave)
    handle(f, heave)
    for y in (-d / 2 + 0.09, d / 2 - 0.09):
        f.beam("deal", (-w / 2 - 0.16, y, 0.1), (w / 2 + 0.16, y, 0.1), 0.18, 0.2, bevel=0.02)
        for x in (-w / 2 + 0.1, w / 2 - 0.1):
            f.beam("deal", (x, y, 0.18), (x, y, h - 0.24), 0.2, 0.2, up=(1, 0, 0), bevel=0.02)
            s = -1 if x > 0 else 1
            f.beam("deal", (x + s * 0.06, y, h - 0.62), (x + s * 0.5, y, h - 0.2), 0.11, 0.13, up=(0, 1, 0))  # a brace
    for x in (-w / 2 + 0.1, w / 2 - 0.1):
        f.beam("deal", (x, -d / 2 - 0.12, 0.1), (x, d / 2 + 0.12, 0.1), 0.16, 0.16, bevel=0.02)
        for z in (0.1, h - 0.4):  # pegs that hold a joint
            f.rod("ash", (x, -d / 2 - 0.05, z), (x, -d / 2 + 0.05, z), 0.045, segs=10)
    # The wind chest, and in its upper board the holes that wait for the others
    f.block("chest", (w + 0.1, d + 0.06, 0.34), (0, 0, h - 0.07), 0.02)
    f.block("deal", (w + 0.36, d + 0.26, 0.1), (0, 0, h + 0.13), 0.025)
    for x, many in zip(STAND, (1, 2, 3)):  # what a joiner writes on it, so that each finds its place
        for k in range(many):
            q = v(x + 0.12 * (k - (many - 1) / 2), -d / 2 - 0.035, h - 0.07)
            f.beam("chalk", q + (-0.02, 0, -0.1), q + (0.015, 0, 0.11), 0.045, 0.02, up=(0, 1, 0))
    for x in HOLES:
        with f.frame(move(x, -0.28, h + 0.17)):
            f.lathe("lead", [(0.1, 0.0), (0.17, 0.0), (0.15, 0.09), (0.16, 0.12), (0.11, 0.12), (0.1, 0.0)], 18)
            f.lathe("hole", [(0.02, 0.09), (0.115, 0.1)], 14)
    # Uprights and rails behind them
    y, a, b = d / 2 - 0.12, v(-w / 2 + 0.12, 0, h + 0.15), v(w / 2 - 0.12, 0, h + 0.15)
    a, b = a + (0, y, 0), b + (0, y, 0)
    up = lambda q, z: q + v(0, 0, z)
    rail = lambda t: 2.0 + 1.5 * t  # how high over the chest, from left to right
    for q, t in ((a, 0.0), (a * 0.47 + b * 0.53, 0.53), (b, 1.0)):
        f.beam("deal", q, up(q, rail(t) + 0.16), 0.17, 0.17, up=(1, 0, 0), bevel=0.02)
    end = up(b, rail(1))
    with f.frame(move(*end), turn("y", -p["loose"])):  # in the fall the top one comes off its peg on the left
        f.beam("deal", up(a, rail(0)) - end + (-0.26, -0.1, -0.1), (0.26, -0.1, 0.1), 0.12, 0.2, bevel=0.02)
    f.beam("deal", up(a, 0.95) + (-0.2, -0.1, 0), up(b, 0.95) + (0.2, -0.1, 0), 0.1, 0.17, bevel=0.02)
    f.beam("deal", up(b, 1.9) + (0, -0.02, 0), up(b, rail(1) - 0.55) + (-0.72, -0.02, 0.25), 0.12, 0.12)
    for q, z in ((a, rail(0)), (b, rail(1)), (a, 0.95), (b, 0.95)):
        f.rod("ash", up(q, z) + (0, -0.2, 0), up(q, z) + (0, -0.1, 0), 0.05, segs=10)


STAND = [-1.5, -0.12, 1.42]
HOLES = (-0.82, 0.62)
PICK = (0, 3, 6)


def heaving(i):
    """The bellows fills and sinks. While it sinks the three sing, each in its turn, and shut their eyes to it."""
    w = i / 24 * TAU
    wide, lids = [], []
    for k in range(N):
        s = max(0.0, 1 - (abs(i - 8.5 - (k - 3) * 1.35) / 3.8) ** 2)
        s = s * s * (3 - 2 * s)
        wide.append(0.1 + 0.8 * s)
        lids.append(0.28 + 0.66 * s)
    return dict(
        open=tuple(wide),
        lids=tuple(lids),
        case=(0.0, 0.0, 0.05 * math.sin(w)),
        heave=0.5 + 0.45 * math.sin(w + 0.7),
        tunes=((0.0, max(0.0, (i - 4) / 11), 0.0), (5.0, max(0.0, (i - 12) / 11.9), 0.0), (0.0, 0.0, 0.0)),
    )


FULL = {**REST, **heaving(0)}


def blown(clip, i, heave):
    """A clip of the body, with what the bellows does in it."""
    p = {**clip(i, FULL), **keys(i, dict(heave=[(k, FULL["heave"] if h is None else h) for k, h in heave]))}
    # The frame is higher than the case, and the smallest of the three is stouter than the smallest of the seven: it lies elsewhere on the floor
    out = p["slid"][0][1] / 1.2
    p["hop"] = (p["hop"][0] - (TALL - HIGH - 0.22) * out, *p["hop"][1:])
    return p


def dominoes(i):
    """There is more room between three of them, so they have farther to fall until one lies on the other."""
    p = blown(fall, i, [(0, None), (1, 1.05), (2, 1.0), (6, 0.12), (12, 0.1), (13, 0.42), (15, 0.0)])
    p["lean"] = tuple(q * k for q, k in zip(p["lean"], (1, 1, 1, 1.2, 1, 1, 1.95)))
    p["loose"] = keys(i, dict(loose=[(8, 0.0), (10, 25.0), (11, 21.0), (12, 25.0), (13, 24.0), (15, 25.5)]))["loose"]
    return p


BLOWN = dict(
    idle=heaving,
    hit=lambda i: blown(hit, i, [(0, None), (1, 0.1), (3, 1.0), (5, 0.5), (7, None)]),
    strike=lambda i: blown(strike, i, [(0, None), (3, 0.9), (5, 1.08), (7, 0.0), (9, 0.04), (13, None)]),
    fall=dominoes,
)


# ---------------------------------------------------------------------------------------------------------------------
# The variant `organ_gilt`: finished, with angels on the case
# ---------------------------------------------------------------------------------------------------------------------
PLUME = [(0, 0), (0.1, 0.2), (0.22, 0.42), (0.4, 0.56), (0.47, 0.5), (0.45, 0.36), (0.5, 0.3), (0.43, 0.18), (0.44, 0.08), (0.34, -0.02), (0.32, -0.13), (0.2, -0.16), (0.08, -0.14)]


def herald(f, up):
    """An angel of the case, a unit high to the crown, looking along -x and blowing a trumpet that points `up` degrees over level."""
    f.lathe("gilt", [(0.02, 0), (0.2, 0), (0.215, 0.05), (0.17, 0.16), (0.11, 0.42), (0.085, 0.5), (0.125, 0.62), (0.1, 0.7), (0.05, 0.76), (0.02, 0.76)], 18)
    f.lathe("lake", [(0.08, 0.46), (0.112, 0.46), (0.112, 0.53), (0.08, 0.53)], 18)
    for s in (1, -1):
        with f.frame(move(0.06, s * 0.05, 0.6), turn("z", s * 28), UPRIGHT):
            f.plate("plume", np.array(PLUME) * 1.25, 0.05)
            for q in (0.16, 0.03, -0.08):
                f.beam("plume2", (0.14, q, -s * 0.03), (0.5, q + 0.2, -s * 0.03), 0.018, 0.014, up=(0, 0, 1))
    f.ball("gilt", (0.03, 0, 0.9), (0.115, 0.12, 0.125), 16)
    f.ball("skin", (-0.03, 0, 0.87), (0.1, 0.098, 0.115), 16)
    a = math.radians(up)
    way, lips = v(-math.cos(a), 0, math.sin(a)), v(-0.12, 0, 0.84)
    with f.frame(aim(lips, way)):
        f.lathe("horn", [(0.01, 0), (0.032, 0.0), (0.02, 0.05), (0.028, 0.45), (0.055, 0.6), (0.15, 0.72), (0.13, 0.72), (0.02, 0.58)], 16)
        f.lathe("hole", [(0.02, 0.62), (0.118, 0.71)], 14)
    for s, q in ((-1, 0.32), (1, 0.2)):
        hand = lips + way * q
        f.tube("gilt", curve([(0.0, s * 0.1, 0.68), (-0.1, s * 0.17, 0.62), tuple(hand + v(0, s * 0.02, -0.03))], 10), [0.055, 0.06, 0.036], 10)
        f.ball("skin", hand, 0.045, 10)


def cherub(f):
    """A small winged face, as a carver puts it wherever he has room left. In the sheet of the frame, its middle at the origin."""
    for s in (1, -1):
        with f.frame(move(s * 0.1, -0.02, 0.05), scale(1), turn("z", 0 if s > 0 else 180), turn("x", 0 if s > 0 else 180)):
            f.plate("plume", np.array(PLUME) * (1.05, 0.72), 0.05)
    f.ball("gilt", (0, 0.03, 0.06), (0.17, 0.165, 0.1), 18)
    f.ball("skin", (0, -0.01, 0.1), (0.135, 0.14, 0.1), 18)
    for s in (1, -1):
        f.tube("ink", [(s * 0.03, 0.02, 0.19), (s * 0.06, 0.005, 0.192), (s * 0.095, 0.02, 0.175)], 0.011, 6)
    f.ball("lip", (0, -0.075, 0.185), (0.028, 0.018, 0.02), 8)


def gilded_case(f, p):
    """The case with a trumpeter on either end. When all stops are out the one in front brings the trumpet down to the hero."""

    def corner(f, x, y, high):
        if y > 0:
            return pinnacle(f, x, y, high)
        near = x < 0
        low = 0.76 if near else 0.7
        x, y = x + (-0.17 if near else 0.14), y - 0.17  # clear of the cornice
        f.block("walnut", (0.27, 0.27, low + 0.1), (x, y, low / 2 - 0.05), 0.02)
        f.block("gilt", (0.33, 0.33, 0.05), (x, y, low - 0.07), 0.01)
        f.block("walnut", (0.42, 0.42, 0.1), (x, y, low), 0.02)
        # They throw no shade, or the smallest singers stand in the dark
        with f.frame(move(x, y, low + 0.05), turn("z", 24 if near else 208), scale(0.98)), f.turning("z", 0):
            herald(f, 62 - 66 * p["stops"][1] if near else 74 + 16 * p["stops"][4])

    gothic(f, p, corner)
    with f.frame(move(0, -0.68, 0.62), UPRIGHT, scale(1.25)):
        cherub(f)



STUFFS = dict(
    tin=stuff((198, 220, 226), (30, 46, 66), 1.0, 0.46),
    lid=stuff((170, 196, 210), (30, 46, 66), 1.0, 0.3),
    lip=stuff((212, 74, 58), (84, 12, 16), 1.0, 0.2),
    walnut=stuff((150, 78, 62), (50, 18, 16), 1.0, 0.6),
    cloth=stuff((168, 32, 52), (60, 6, 18), 1.0, 0.5),
    azure=stuff((58, 104, 176), (12, 24, 60), 1.0, 0.4),
    ivory=stuff((255, 246, 220), (88, 62, 40), 0.7, 0.2),
    hide=stuff((244, 222, 188), (88, 56, 42), 0.9, 0.42),
    strip=stuff((206, 58, 56), (74, 10, 16), 1.0, 0.2, 0.8),
    staff=stuff((255, 232, 160), (112, 70, 20), 1.0, 0.0, 0.0, True),
    ring=stuff((255, 246, 220), (112, 80, 60), 0.8, 0.0, 0.8, True),
    note=stuff((255, 226, 110), (112, 60, 6), 1.0, 0.0, 0.9, True),
)

# Raw wood, leather and metal as it comes from the bench: nothing is painted yet, and nothing gilded
BARE = STUFFS | dict(
    walnut=stuff((226, 178, 112), (84, 48, 20), 1.0, 0.5),
    deal=stuff((250, 214, 150), (96, 58, 24), 1.0, 0.5),
    ash=stuff((214, 150, 88), (84, 44, 18), 1.0, 0.45),
    chest=stuff((206, 146, 88), (80, 42, 18), 1.0, 0.55),
    gilt=stuff((226, 164, 78), (92, 50, 12), 1.0, 0.4),
    chalk=stuff((190, 40, 44), (120, 16, 24), 1.0, 0.0, 0.0),
    lead=stuff((132, 146, 172), (30, 34, 54), 1.0, 0.5),
    lung=stuff((224, 66, 58), (78, 12, 18), 1.0, 0.36),
    tape=stuff((255, 236, 196), (96, 60, 36), 0.8, 0.2, 0.8),
    hide=stuff((150, 84, 62), (52, 20, 14), 1.0, 0.5),
    strip=stuff((250, 222, 172), (92, 56, 30), 0.9, 0.2, 0.8),
)

# White and gold, as the rich ones are
GOLD = STUFFS | dict(
    tin=stuff((255, 200, 78), (108, 58, 8), 1.0, 0.42),
    lid=stuff((240, 178, 62), (108, 58, 8), 1.0, 0.3),
    enamel=stuff((255, 250, 232), (84, 62, 56), 0.7, 0.2),
    walnut=stuff((250, 240, 214), (84, 62, 56), 0.9, 0.46),
    cloth=stuff((50, 98, 176), (12, 24, 60), 1.0, 0.4),
    hide=stuff((60, 104, 176), (12, 24, 60), 1.0, 0.42),
    strip=stuff((255, 214, 104), (104, 56, 6), 1.0, 0.2, 0.8),
    plume=stuff((255, 224, 124), (108, 60, 10), 1.0, 0.24),
    plume2=stuff((208, 134, 34), (108, 60, 10), 1.0, 0.0, 0.0),
    horn=stuff((255, 208, 96), (100, 50, 4), 1.0, 0.16),
    skin=stuff((255, 232, 204), (98, 56, 44), 0.8, 0.16),
)

FOES = {
    "organ": dict(
        make=functools.partial(organ, gothic, flue, SEVEN),
        clips=dict(idle=idle, hit=hit, strike=strike, fall=fall),
        room=(158, 50, 10),
        stuffs=STUFFS,
        **VIEW,
    ),
    "organ_bellows": dict(
        make=functools.partial(
            organ, timber, flue, THREE, stands=STAND, toe=TALL + 0.17, pick=PICK, paint=("lead", "lead"), goal=(-4.72, 3.6), long=0.7, heave=FULL["heave"], loose=0.0
        ),
        clips=BLOWN,
        room=(158, 64, 10),
        stuffs=BARE,
        **VIEW,
    ),
    "organ_gilt": dict(
        make=functools.partial(organ, gilded_case, functools.partial(flue, trim="enamel"), SEVEN, goal=(-4.52, 3.5)),
        clips=dict(idle=idle, hit=hit, strike=strike, fall=fall),
        room=(124, 50, 20),
        stuffs=GOLD,
        **VIEW,
    ),
}
