"""Great-Grandfather: what the grandfather clock grows into, the tower itself. The dial fills his face, over it hangs the great bell under his hat,
and since the hands of so large a dial would not stay on it he carries them: the minute hand for a sword, the hour hand for a dagger. He stands at ten
past ten. His coat is masonry, laid in courses that give when he moves, and when he falls they come down like a tower does."""

from __future__ import annotations

import math

import numpy as np

from bestiary import UPRIGHT
from clock import (FACE, HEART, SHOULDER, at, beat, bent, features, fist, flatbed, giving, great_hand, numerals, pointing, shoe,
                   sleeve, turned, turret)
from kit import TAU, Foe, aim, curve, move, scale, stuff, turn, v
from steam import facing, wisp
from still import play

VIEW = dict(yaw=24, raised=7)
SHEET = facing(**VIEW)

WORKS, LIMB, GRIP, DIAL = 1.2, 1.35, 1.5, 1.17  # how much larger than the grandfather's: the movement, the arms, what they hold, the dial
UPPER, FORE = 1.25, 1.25
HEAD = 1.32  # half as wide and as high as the block of the tower that is his head
FLOOR = 1.08  # how high the belfry is
COURSES, HIGH, HEM = 6, 0.29, 0.56  # of masonry, how high one is, and where the middle of the lowest stands
DOOR = 246.0  # the side of the coat that is open: the one that the viewer sees

REST = dict(
    hips=(0.0, 0.0, 2.0),
    lean=0.0,  # toward the hero
    twist=0.0,
    # Feet: where the ankle is over the floor, which way the toes point (0 ahead, 90 to the viewer), how far they are up
    front=(-0.72, -0.3, 0.0, 42.0, 0.0),
    rear=(0.66, -0.3, 0.0, 122.0, 0.0),
    hand=(-6.0, 1.5, 0.4),  # the sword hand as its shoulder sees it: degrees above level, how far, how far toward the viewer
    foil=(50.0, 0.0),
    bow=0.0,
    off=(-6.0, 1.5, 0.4),  # the dagger hand, backward
    dirk=(56.0, 0.0),  # above level, backward
    elbows=(-1.0, -1.0),  # which way they give: -1 down, 1 up
    look=37.0,
    nod=0.0,
    tilt=0.0,
    hat=(0.0, 0.0),  # how high the roof hops, and how far it slips over the eyes
    belfry=1.0,  # 0 its posts have gone and the roof lies on the dial
    vane=0.0,
    swing=0.0,  # of the bell
    loose=None,  # where the bell is once it has come down: x, y, z, degrees
    peal=0.0,  # 0..1 the sound goes out
    hours=240.0,  # the two halves of the moustache, clockwise from twelve
    minutes=120.0,
    lids=0.2,
    brow=12.0,
    pendulum=9.0,
    train=0.0,
    escape=0.0,
    anchor=6.0,
    fly=0.0,
    jolt=0.0,  # the courses slip on one another, every other one the other way
    crumble=0.0,  # 0..1 stones fall out
    dust=0.0,
    sunk=0.0,  # 0..1 the head has gone down between the shoulders
)


# ---------------------------------------------------------------------------------------------------------------------
# The coat
# ---------------------------------------------------------------------------------------------------------------------
def ashlar(r, side, a, b, deep=0.27, gap=0.012):
    """A stone in a side of the octagon, from `a` to `b` along it, 0..1."""
    c = math.radians(DOOR + 45 * side)
    out, along = v(math.cos(c), math.sin(c), 0), v(-math.sin(c), math.cos(c), 0)
    t = math.tan(math.pi / 8)
    put = lambda q, s: (out * q + along * q * t * (2 * s - 1))[:2]
    e = gap / (2 * r * t)
    return [put(r, a + e), put(r, b - e), put(r - deep, b - e), put(r - deep, a + e)], out


# Stones that fall out: course, side, half; where they come to lie
LOST = {(5, 1, 0): (-1.0, -1.65, 0.16, 25), (4, 7, 0): (1.8, -1.6, 0.16, -40), (3, 1, 1): (-2.1, -0.85, 0.16, 70),
        (5, 7, 1): (2.45, -0.75, 0.16, 15), (3, 7, 1): (1.0, -1.85, 0.16, 100)}


def coat(f, p):
    """Courses of stone from the bed of the movement down to the shoes, open in front."""
    x, y, z = p["hips"]
    foot = (p["front"][0] + p["rear"][0]) / 2
    top = z - 0.12 - HIGH / 2
    low = min(HEM, 0.14 + HIGH / 2 + max(0.0, top - 0.4) * 0.35)
    for i in range(COURSES):
        u = i / (COURSES - 1)
        r = (2.0, 1.82, 1.68, 1.56, 1.46, 1.38)[i]
        slip = p["jolt"] * (0.16 if i % 2 else -0.1) * math.sin(math.pi * min(1, u + 0.2))
        with f.frame(move(foot * 0.9 * (1 - u) + (x + slip) * u ** 0.8 + slip * (1 - u), y, low + (top - low) * u),
                     turn("z", 5 * p["jolt"] * (-1) ** i),
                     turn("y", -p["lean"] * 0.6 * u)):
            for side in range(1, 8):
                for j, (a, b) in enumerate(((0, 0.5), (0.5, 1)) if i % 2 else ((0, 1),)):
                    poly, out = ashlar(r, side, a, b)
                    mat = ("stone", "stone2", "stone")[(i * 5 + side * 3 + j) % 3]
                    lost = LOST.get((i, side, j)) or (LOST.get((i, side, 0)) if not i % 2 and not j else None)
                    if lost and p["crumble"] > 0:
                        t = p["crumble"]
                        mid = np.append(np.mean(poly, 0), 0)
                        now = at(f.at, *mid)
                        way = now + (v(*lost[:3]) - now) * t + v(0, 0, 1.1 * math.sin(math.pi * t) * (1 - t))
                        back = f.at
                        f.at = move(*way) @ turn("z", lost[3] * t) @ turn("y", 160 * t * (1 - t)) @ move(*-mid)
                        f.plate(mat, poly, HIGH - 0.015)
                        f.at = back
                    else:
                        f.plate(mat, poly, HIGH - 0.015)
            if i in (0, 3):
                for side in range(1, 8):
                    poly, _ = ashlar(r + 0.05, side, 0, 1, 0.1, 0.0)
                    f.plate("gilt" if i else "stone", poly, 0.07, HIGH / 2 - 0.02)
            if i == 1:
                # Lancets with a light behind them, beside the opening
                for side in (1, 7):
                    c = DOOR + 45 * side
                    with f.frame(turn("z", c), move(r + 0.0, 0, 0.16), turn("y", 90), turn("z", 90)):
                        arch = lambda w, h: [(-w, -0.3), (w, -0.3), (w, h - 0.1), (w * 0.72, h + 0.07), (0, h + 0.24), (-w * 0.72, h + 0.07),
                                             (-w, h - 0.1)]
                        f.plate("lake", arch(0.2, 0.17), 0.05, 0.005)
                        f.plate("pane", arch(0.13, 0.14), 0.05, 0.02)
                        f.plate("lake", [(-0.018, -0.3), (0.018, -0.3), (0.018, 0.34), (-0.018, 0.34)], 0.05, 0.035)


def legs(f, p, trunk):
    """Stockings from the dark of the coat down to buckled shoes."""
    for s, (x, y, z, yaw, up) in ((-1, p["front"]), (1, p["rear"])):
        a, b = math.radians(yaw), math.radians(up)
        ankle = v(x, y, z + 0.32)
        hip = at(trunk, s * 0.46, 0, -0.1)
        d = hip - ankle
        n = np.linalg.norm(d)
        calf = min(0.8, n * 0.55)
        turned(f, "silk", ankle, ankle + d / n * calf, [(0.13, 0), (0.12, 0.12), (0.22, 0.6), (0.2, 0.85), (0.16, 1)], 20)
        turned(f, "gilt", ankle + d / n * calf * 0.92, ankle + d / n * calf * 1.08, [(0.16, 0), (0.24, 0.2), (0.24, 0.8), (0.16, 1)], 18)
        turned(f, "oak", ankle + d / n * calf, hip, [(0.2, 0), (0.26, 0.4), (0.24, 1)], 18)
        with f.frame(scale(LIMB)):
            shoe(f, ankle / LIMB, v(-math.cos(a) * math.cos(b), -math.sin(a) * math.cos(b), math.sin(b)))


# ---------------------------------------------------------------------------------------------------------------------
# The movement
# ---------------------------------------------------------------------------------------------------------------------
def heart(f, p):
    """The great pendulum hangs down to the opening of the coat. On the sheet of the chest, as the grandfather's."""
    with f.frame(move(0.0, 1.93, 0.64), turn("z", p["anchor"])):
        f.plate("gilt", [(-0.3, -0.26), (-0.22, -0.24), (-0.17, -0.1), (0, -0.04), (0.17, -0.1), (0.22, -0.24), (0.3, -0.26), (0.27, -0.04),
                         (0.1, 0.08),
                         (-0.1, 0.08), (-0.27, -0.04)], 0.08)
    f.rod("steel", (0.0, 1.93, 0.2), (0.0, 1.93, 1.3), 0.05, segs=12)
    long = min(2.3, (at(f.at, 0, 1.93, 0)[2] - 0.55) / WORKS)  # there is the floor
    with f.frame(move(0.0, 1.93, 1.24), turn("z", p["pendulum"] - p["lean"])):
        f.rod("steel", (0, 0, 0), (0, -long, 0), 0.042, segs=10)
        with f.frame(move(0, -long, 0)):
            f.lathe("gilt", [(0, -0.1), (0.26, -0.08), (0.4, -0.02), (0.4, 0.03), (0.33, 0.08)], 36, crease=60)
            f.lathe("paper", [(0.335, 0.07), (0.2, 0.1), (0.03, 0.11)], 32, crease=80)
            with f.frame(move(0, 0, 0.11), scale(1.5, 1.5, 1)):
                f.plate("crimson", HEART, 0.05)


def pinnacle(f, high=1.0):
    """A small spire, as they stand on every corner of such a tower. From its foot up."""
    q = math.sqrt(2)
    with f.frame(turn("z", 45)):
        f.lathe("stone", [(0.02, 0), (0.17 * q, 0), (0.17 * q, 0.34 * high), (0.02, 0.34 * high)], 4, False, crease=20)
        f.lathe("gilt", [(0.02, 0.32 * high), (0.22 * q, 0.32 * high), (0.22 * q, 0.4 * high), (0.02, 0.4 * high)], 4, False, crease=20)
        f.lathe("glass2", [(0.17 * q, 0.4 * high), (0.08 * q, 0.72 * high), (0.02, 1.0 * high)], 4, False, crease=5)
    f.ball("gilt", (0, 0, 1.02 * high), 0.07, 12)


# ---------------------------------------------------------------------------------------------------------------------
# Head
# ---------------------------------------------------------------------------------------------------------------------
def whiskers(f, deg, curl, long):
    """Half a moustache, of hemp as the ropes in the tower are, white with age."""
    with f.spinning("z", -deg):
        for k, (off, far, r) in enumerate(((0.13, 0.72, 0.085), (0.0, 0.9, 0.105), (-0.12, 1.0, 0.09), (-0.03, 0.62, 0.1))):
            s = curl * off
            way = curve([(s * 0.3, 0.02), (-0.07 * curl + s, long * 0.32 * far), (-0.1 * curl + s * 1.2, long * 0.66 * far),
                         (0.02 * curl + s, long * 0.9 * far),
                         (0.17 * curl + s * 0.6, long * far)], 18)
            f.tube("hemp", np.column_stack([way, np.full(18, 0.03 + 0.045 * (k == 3) + 0.01 * k)]), [r * 0.7, r * 1.25, r * 1.2, r * 0.8, 0.012], 12,
                   up=(0, 0, 1))


def face(f, p):
    """A storey of the tower with the great dial in it, on the sheet of the face: opal glass, blue ribs, gilt round it. There are no hands on it."""
    w = HEAD
    with f.turning("z", 0):  # throws no shade on the chest and the arms
        f.block("stone", (2 * w, 2 * w, 1.42), (0, 0, -0.75), 0.03)
        for y in (-w, w):
            f.block("gilt", (2 * w + 0.16, 0.14, 1.56), (0, y, -0.73), 0.03)
        for x in (-w, w):
            f.block("stone2", (0.2, 2 * w, 0.2), (x, 0, -0.06), 0.03)
            # Windows in the sides
            for z in (-0.98, -0.5):
                with f.frame(move(x, -0.05, z), turn("y", 90 if x > 0 else -90)):
                    f.plate("pane", [(-0.12, -0.6), (0.12, -0.6), (0.12, 0.45), (0, 0.68), (-0.12, 0.45)], 0.04)
        f.block("lake", (2 * w - 0.2, 2 * w - 0.14, 0.1), (0, 0, -0.03))
        for a in (45, 135, 225, 315):
            with f.frame(turn("z", a), move(1.53, 0, 0.03)):
                for x, y, r in ((0, 0, 0.105), (-0.08, -0.2, 0.075), (-0.08, 0.2, 0.075)):
                    with f.frame(move(x, y, 0)):
                        f.lathe("gilt", [(r, 0), (r * 0.85, r * 0.5), (0.01, r * 0.6)], 14)
    with f.frame(scale(DIAL)):
        with f.turning("z", 0):
            f.lathe("gilt", [(0.86, 0.0), (1.05, 0.0), (1.07, 0.07), (1.0, 0.16), (0.92, 0.16), (0.895, 0.08)], 52, crease=50)
            f.lathe("opal", [(0.9, 0.1), (0.04, 0.1)], 52, crease=80)
        for r, t in ((0.565, 0.014), (0.875, 0.02)):
            f.lathe("tracery", [(r + t, 0.108), (r - t, 0.108)], 52)
        for k in range(24):
            with f.frame(turn("z", 15 * k + 7.5)):
                f.plate("tracery", [(-0.009, 0.57), (0.009, 0.57), (0.009, 0.87), (-0.009, 0.87)], 0.012, 0.106)
        with f.frame(move(0, 0, 0.108)):
            numerals(f, 0.725, 0.24, 0.056, mat="tracery")
        features(f, p, whiskers, 0.98)


def great_bell(f, p, head):
    """It hangs under his hat on a beam and swings to both sides of the dial; or it stands where it fell."""
    if p["loose"] is None:
        m = head @ move(0, 0, 2 * HEAD + 0.08 + FLOOR * 0.98) @ turn("x", p["swing"])
    else:
        x, y, z, deg = p["loose"]
        m = move(x, y, z + 0.73 * abs(math.sin(math.radians(deg)))) @ turn("z", 20) @ turn("y", deg) @ move(0, 0, 0.92)
    with f.frame(m):
        f.block("oak", (0.2, 0.74, 0.14), (0, 0, 0.0), 0.02)
        for y in (-0.2, 0.2):
            f.beam("iron", (0, y, 0.06), (0, y * 0.6, -0.14), 0.06, 0.16)
        f.lathe("bronze", [(0.02, -0.1), (0.24, -0.1), (0.36, -0.17), (0.41, -0.34), (0.47, -0.56), (0.6, -0.76), (0.73, -0.9), (0.68, -0.92),
                           (0.57, -0.8), (0.02, -0.78)], 36,
                crease=50)
        for r, z in ((0.42, -0.32), (0.64, -0.77)):
            f.lathe("gilt", [(r - 0.02, z - 0.02), (r + 0.022, z - 0.018), (r + 0.018, z + 0.018), (r - 0.02, z + 0.02)], 36)
        with f.frame(move(0, 0, -0.3), turn("x", -1.4 * p["swing"] if p["loose"] is None else 0)):
            low = 0.62 if p["loose"] is None else 0.46
            f.rod("iron", (0, 0, 0), (0, 0, 0.06 - low), 0.04, segs=10)
            f.ball("iron", (0, 0, -low), 0.12, 14)


def belfry(f, p):
    """Four corner posts with arches between them, the roof on top, and a spire at every corner."""
    z, open_ = 2 * HEAD + 0.12, max(p["belfry"], 0.02)
    f.block("stone2", (1.5, 2 * HEAD - 0.2, 0.1), (0, 0, z - 0.02), 0.02)
    for x in (-0.62, 0.62):
        for y in (-1.22, 1.22):
            with f.frame(move(x, y, z), scale(0.8)):
                pinnacle(f, 0.8)
    with f.frame(move(0, 0, z), scale(1, 1, open_)):
        for x in (-0.62, 0.62):
            for y in (-0.98, 0.98):
                f.block("stone", (0.17, 0.17, FLOOR), (x, y, FLOOR / 2), 0.02)
                f.block("gilt", (0.24, 0.24, 0.07), (x, y, FLOOR * 0.62), 0.01)
    hop, slip = p["hat"]
    with f.frame(move(-0.5, 0, z + FLOOR * open_ + 0.06 + hop), turn("y", -slip), move(0.5, 0, 0), scale(1.12, 1.42, 0.9)):
        turret(f, p)


def sound(f, t, middle, up=0.0):
    """What one sees of the stroke: rings that go out to both sides, and `up` degrees above that when it stands on the floor."""
    shown = 0 < t < 1
    u = np.linspace(-1, 1, 18)
    for s in (-1, 1):
        for k in range(3):
            r = 0.95 + 0.42 * k + 1.5 * t
            a = u * math.radians(30 - 3 * k) + math.radians(up)
            way = [middle + SHEET[:3, 0] * s * r * math.cos(q) + SHEET[:3, 1] * r * math.sin(q) + SHEET[:3, 2] * 0.9 for q in a]
            thick = (0.075 - 0.012 * k) * math.sin(math.pi * min(1, t * 0.8 + 0.25)) * np.cos(u * 1.35)
            f.tube("ring", np.array(way) if shown else middle + np.outer(u, v(0, 0, 1e-3)), np.maximum(thick, 1e-3) if shown else 1e-4, 8)


# ---------------------------------------------------------------------------------------------------------------------
# The hands of the dial
# ---------------------------------------------------------------------------------------------------------------------
def hour_hand(f, hand, elev, out, bow):
    """The short one: a broad leaf for a dagger."""
    d, n = pointing(elev, out)
    fist(f, hand, d)
    with f.frame(aim(hand - d * 0.36, v(0, -1, 0), up=d)):
        f.lathe("gold", [(0.17, -0.03), (0.17, 0.03), (0.08, 0.05), (0.02, 0.05)], 22, crease=50)
    with f.frame(aim(hand + d * 0.25, d, up=(0, 1, 0))):
        f.lathe("gilt", [(0.05, -0.05), (0.28, -0.03), (0.31, 0.02), (0.24, 0.08), (0.05, 0.1)], 22)
    way, s = giving(hand, d, n, bow, 1.42, 24)
    f.tube("gold", way, np.interp(s, [0, 0.06, 0.3, 0.52, 0.66, 0.8, 1], [0.07, 0.13, 0.12, 0.29, 0.31, 0.16, 0.008]), 10, flat=0.2)
    f.tube("tracery", way[9:19], 0.13 * np.sin(np.linspace(0.12, math.pi - 0.12, 10)) ** 0.6, 10, flat=0.62)


def arm(f, s, to, way):
    elbow, to = bent(s, to, UPPER, FORE, way)
    with f.frame(scale(LIMB)):
        sleeve(f, s / LIMB, elbow / LIMB, to / LIMB)
    return to


# ---------------------------------------------------------------------------------------------------------------------
# All of him
# ---------------------------------------------------------------------------------------------------------------------
def tower(**pose):
    p = {**REST, **pose}
    p["train"], p["escape"], p["fly"] = p["train"] % 4, p["escape"] % 1, p["fly"] % 1
    f = Foe()
    trunk = move(*p["hips"]) @ turn("z", p["twist"]) @ turn("y", -p["lean"])
    works = trunk @ scale(WORKS)
    legs(f, p, trunk)
    coat(f, p)
    with f.frame(works):
        flatbed(f, p)
        with f.frame(UPRIGHT):
            heart(f, p)
    x, z = SHOULDER
    for s in (-1, 1):
        # Shoulders as broad as the head: a buttress on each, behind the arms
        with f.frame(works, move(s * (x + 0.36), 0.3, z)):
            f.block("stone2", (0.86, 0.62, 0.2), (0, 0, -0.08), 0.03)
            f.block("gilt", (0.92, 0.68, 0.06), (0, 0, 0.03), 0.01)
            f.beam("stone", (s * 0.22, 0, -0.16), (-s * 0.3, 0, -0.8), 0.3, 0.22, up=(0, 1, 0), bevel=0.02)
            with f.frame(move(s * 0.2, 0, 0.06)):
                pinnacle(f, 1.05)
        f.ball("lake", at(works, s * x, 0, z), 0.31, 20)
        with f.frame(works, UPRIGHT, move(s * x, z, 0.24)):
            f.lathe("gilt", [(0.22, 0), (0.22, 0.05), (0.13, 0.09), (0.07, 0.15), (0, 0.16)], 20)
    # The dagger behind, the sword before him
    for s, (c, far, out), blade, (up, aside), give in ((1, p["off"], hour_hand, p["dirk"], p["elbows"][1]),
                                                       (-1, p["hand"], great_hand, p["foil"], p["elbows"][0])):
        a = at(works, s * x, 0, z)
        c = math.radians(c)
        to = arm(f, a, a + v(s * math.cos(c) * far, -out, math.sin(c) * far), v(s * 0.3, 0.1, give))
        with f.frame(scale(GRIP)):
            blade(f, to / GRIP, up if s < 0 else 180 - up, aside, p["bow"] if s < 0 else 0.0)
    # Neck and ruff, and the head is a storey of the tower
    neck = at(works, 0, 0, 1.98 - 0.62 * p["sunk"])
    turned(f, "steel", at(works, 0, 0, z), neck, [(0.2, 0), (0.2, 1)], 16)
    with f.frame(move(*neck), turn("z", p["twist"]), turn("y", -0.5 * p["lean"] - 0.5 * p["nod"])):
        with f.turning("z", p["escape"] * 30, lit=move(-2, -2, 1.5)):
            f.gear("paper", 1.0, 0.2, 12, 0, tooth=0.24)
    head = move(*neck) @ turn("z", p["twist"] + p["look"]) @ turn("y", -p["nod"]) @ turn("x", p["tilt"]) @ move(0, 0, 0.12)
    with f.frame(head):
        with f.frame(move(-0.74, 0, HEAD), FACE):
            face(f, p)
        belfry(f, p)
    great_bell(f, p, head)
    if p["loose"] is None:
        sound(f, p["peal"], at(head, 0, 0, 2 * HEAD + 0.5))
    else:
        sound(f, p["peal"], v(*p["loose"][:3]) + v(0, 0, 0.4), 34.0)
    for k, (dx, dy, size) in enumerate(((-1.9, -1.1, 0.62), (1.9, -1.0, 0.58), (0.1, -1.9, 0.5))):
        t = p["dust"]
        wisp(f, SHEET, v(dx * (1 + 0.35 * t), dy, 0.3 + 0.4 * t) if 0 < t < 1 else v(0, 0, 2), size if 0 < t < 1 else 0.0, 0.1 + 0.6 * t, seed=k + 4,
             lean=150.0 if dx < 0 else 25.0)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How he moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """One swing of the great pendulum each way; at every beat the hands tick, and the bell stirs a little."""
    w = i / 24 * TAU
    s, late = math.sin(w), math.sin(w - 0.8)
    x, y, z = REST["hips"]
    tick = {7: 1.0, 8: 0.5, 19: 1.0, 20: 0.5}.get(i, 0.0)
    return dict(
        hips=(x, y, z + 0.015 * s), pendulum=9 * math.cos(w), anchor=6 * max(-1.0, min(1.0,
                                                            2.2 * math.cos(w - 0.35))), train=4 * beat(i), escape=beat(i), fly=i / 24,
        foil=(50 + 2.0 * s - 2.4 * tick, 0.0), dirk=(56 + 2.0 * s + 2.4 * tick, 0.0), swing=5 * math.sin(w - 0.5), nod=0.7 * late, vane=3 * s,
        hours=240 + 3 * tick, minutes=120 - 3 * tick, lids={13: 0.7, 14: 0.97, 15: 0.7}.get(i, REST["lids"]),
    )


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    return {**START, **play(i, START, poses, **fixed)}


def hit(i):
    """The blow rings the bell. The courses of the coat slip and find their places again."""
    x, y, z = START["hips"]
    back = dict(hips=(x + 0.16, y, z - 0.05), lean=-7.0, hand=(12.0, 1.5, 0.4), foil=(70.0, 0.0), off=(10.0, 1.3, 0.4), dirk=(58.0, 0.0), nod=-6.0,
                tilt=6.0, look=16.0,
                hat=(0.2, -5.0), lids=0.02, brow=-16.0, jolt=1.0, vane=140.0)
    over = dict(hips=(x + 0.08, y, z - 0.1), lean=-2.0, hand=(2.0, 1.5, 0.4), foil=(56.0, 0.0), dirk=(66.0, 0.0), nod=5.0, tilt=-5.0, look=28.0,
                hat=(0.05, 3.0), lids=0.05, brow=-8.0,
                jolt=-0.6, vane=280.0)
    fore = dict(hips=(x - 0.03, y, z - 0.03), lean=0.6, nod=2.0, tilt=1.0, lids=0.5, brow=18.0, jolt=0.2, vane=370.0)
    return act(i, [(0, {}), (1, back), (3, over), (5, fore), (7, dict(vane=START["vane"] + 360))],
               swing=(START["swing"], 24, 5, -23, -8, 14, 5, START["swing"])[i],
               pendulum=(9, -20, -28, 4, 22, 14, 8, 9)[i], peal=(0, 0.15, 0.4, 0.65, 0.88, 0, 0, 0)[i],
               hours=240 + (0, 26, -14, 12, -5, 2, 0, 0)[i], minutes=120 - (0, 26, -14, 12, -5, 2, 0, 0)[i], fly=(0, 0.5, 0.9, 1.3, 1.6, 1.8, 1.95,
                                                            2)[i])


def strike(i):
    """The minute hand goes back over twelve and comes down on the hour, and on that stroke the bell rings."""
    x, y, z = START["hips"]
    fx, fy, fz, fa, _ = START["front"]
    lift = dict(hips=(x + 0.12, y, z + 0.04), lean=-4.0, hand=(50.0, 1.9, 0.3), foil=(84.0, -14.0), elbows=(-0.4, -1.0), off=(-30.0, 1.3, 0.6),
                dirk=(100.0, 0.0), nod=-2.0,
                look=18.0, lids=0.4, brow=20.0)
    high = dict(hips=(x + 0.24, y, z - 0.08), lean=-8.0, hand=(56.0, 2.05, 0.0), foil=(103.0, -32.0), elbows=(0.2, -1.0), off=(-52.0, 1.3, 0.9),
                dirk=(152.0, 6.0), nod=-3.0,
                look=14.0, lids=0.3, brow=26.0, front=(fx - 0.35, fy, 0.3, fa - 10, 14.0))
    blow = dict(hips=(x - 0.35, y, z - 0.26), lean=11.0, hand=(4.0, 1.32, 0.5), foil=(8.0, 0.0), elbows=(0.6, -1.0), off=(16.0, 1.6, 0.2),
                dirk=(60.0, 0.0), nod=5.0, look=16.0,
                lids=0.12, brow=30.0, front=(fx - 0.8, fy, 0.0, fa - 16, 0.0), hat=(0.1, -4.0), jolt=0.5)
    through = {**blow, "hips": (x - 0.38, y, z - 0.32), "lean": 13.0, "hand": (-14.0, 1.28, 0.5), "foil": (-9.0, 0.0), "bow": 26.0,
               "hat": (0.0, 4.0), "jolt": -0.4}
    stay = {**through, "hand": (-11.0, 1.22, 0.5), "foil": (-5.0, 0.0), "bow": 8.0, "hat": (0.0, 0.0), "jolt": 0.0}
    back = dict(hips=(x - 0.2, y, z - 0.06), lean=4.0, hand=(-10.0, 1.7, 0.45), foil=(26.0, 0.0), front=(fx - 0.35, fy, 0.14, fa, 8.0),
                off=(0.0, 1.5, 0.4), dirk=(56.0, 0.0), look=20.0)
    return act(i, [(0, {}), (2, lift), (5, high), (7, blow), (8, through), (9, stay), (11, back), (13, {})], hours=240.0, minutes=120.0,
               swing=(START["swing"], -4, -9, -14, -19, -24, 4, 25, 8, -21, -6, 14, 3, START["swing"])[i],
               peal=(0, 0, 0, 0, 0, 0, 0, 0.12, 0.36, 0.6, 0.84, 0, 0, 0)[i],
               pendulum=float(np.interp(i, [0, 3, 5, 7, 9, 11, 13], [9, -9, -16, 26, 8, -10, 9])), train=4 * min(i, 12) / 6, escape=min(i, 12) / 6,
               fly=(0, 0.2, 0.5, 0.8, 1.4, 2.2, 3.0, 3.8, 4.6, 5.3, 6.0, 6.5, 6.85, 7)[i])


def fall(i):
    """Half past six: both hands drop, the courses go down one into the other, the bell comes out from under his hat and the hat down over his eyes.
    The bell has the last word."""
    x, y, z = START["hips"]
    stiff = dict(hips=(x + 0.12, y, z + 0.05), lean=-8.0, hand=(30.0, 1.9, 0.4), foil=(84.0, 0.0), off=(26.0, 1.15, 0.4), dirk=(98.0, 0.0), nod=-7.0,
                 look=20.0, tilt=5.0, lids=0.02,
                 brow=-18.0, hat=(0.16, -5.0), jolt=0.8)
    sag = dict(hips=(x - 0.3, y, z - 0.55), lean=2.0, hand=(-58.0, 1.6, 0.6), foil=(-26.0, 8.0), off=(-66.0, 1.2, 0.6), dirk=(-74.0, 8.0), nod=6.0,
               look=26.0, tilt=-4.0, lids=0.1, brow=-14.0,
               hat=(0.1, 0.0), jolt=-1.2, crumble=0.15, hours=205.0, minutes=155.0)
    down = dict(hips=(x - 0.35, y, 0.86), lean=-3.0, front=(-1.2, -1.5, 0.05, 58.0, 48.0), rear=(0.5, -1.7, 0.05, 104.0, 48.0),
                hand=(-74.0, 2.35, 0.7), foil=(-2.0, 4.0), off=(-74.0, 2.35, 0.7),
                dirk=(0.0, 4.0), nod=-4.0, look=26.0, tilt=3.0, lids=0.05, brow=-14.0, hat=(1.3,
                                                            -6.0), jolt=0.5, crumble=0.75, hours=200.0, minutes=160.0)
    land = {**down, "nod": 9.0, "tilt": -4.0, "hat": (0.0, 5.0), "belfry": 0.0, "lids": 0.5, "crumble": 1.0, "jolt": 0.2, "sunk": 0.5}
    settle = {**land, "hips": (x - 0.35, y, 0.74), "nod": 7.0, "tilt": 10.0, "hat": (0.08, 11.0), "lids": 0.6, "sunk": 0.8}
    end = {**land, "hips": (x - 0.35, y, 0.68), "hand": (-74.0, 2.2, 0.7), "off": (-80.0, 2.12, 0.7), "lean": -5.0, "nod": 14.0, "tilt": 16.0,
           "hat": (0.0, 20.0), "lids": 0.98, "brow": -4.0, "sunk": 1.0}
    # On the floor it stands a little too high, or the lower edge of the sheet would cut its lip off; nobody sees that from the front
    bell = {6: (-1.5, -1.6, 4.3, 20.0), 7: (-2.1, -1.6, 1.9, 34.0), 8: (-2.45, -1.3, 0.2, 12.0), 9: (-2.75, -1.2, 0.5, -16.0),
            10: (-2.95, -1.2, 0.2, -12.0)} | {k: (-3.0, -1.2, 0.2, deg) for k, deg in zip(range(11, 16), (9.0, -6.0, 4.0, -2.0, 0.0))}
    return act(i, [(0, {}), (2, stiff), (5, sag), (7, down), (9, land), (11, settle), (14, end), (15, end)], loose=bell.get(i),
               swing=(START["swing"], 20, 25, -12, -26, 20, *[0] * 10)[i],
               peal=(*[0] * 8, 0.15, 0.4, 0.62, 0.86, 0, 0, 0, 0)[i], dust=(*[0] * 7, 0.12, 0.3, 0.5, 0.7, 0.9, 0, 0, 0, 0)[i], pendulum=(9, 4, -14,
                                                            -22, 6, 20, 6, -14, -8, 9, 6, -5, -3, 2, 0.6, 0)[i],
               train=float(np.interp(i, [0, 2, 8, 11], [0, 2, 34, 36])), escape=float(np.interp(i, [0, 2, 8, 11], [0, 1, 9, 9])),
               anchor=0.0 if i > 9 else START["anchor"] * (1 - 2 * (i % 2)), vane=float(np.interp(i, [0, 3, 8, 12, 15],
                                                            [START["vane"], 40, -60, 20, 8])))


STUFFS = dict(
    lake=stuff((112, 152, 244), (16, 28, 88), 1.0, 0.4),
    stone=stuff((250, 224, 172), (92, 64, 44), 0.95, 0.4),
    stone2=stuff((226, 192, 142), (82, 56, 42), 1.0, 0.45),
    silk=stuff((250, 244, 230), (84, 76, 90), 0.6, 0.3),
    pane=stuff((255, 214, 96), (140, 78, 8), 1.0, 0.0, 0.7, True),
    opal=stuff((222, 246, 246), (60, 92, 120), 0.9, 0.0, 0.8, True),
    tracery=stuff((44, 66, 140), (12, 18, 60), 1.0, 0.0, 0.6),
    gold=stuff((255, 200, 58), (112, 58, 4), 1.0, 0.16),
    hemp=stuff((164, 176, 208), (34, 38, 66), 1.0, 0.3),
    bronze=stuff((255, 184, 74), (108, 52, 8), 1.0, 0.36),
    ring=stuff((255, 236, 176), (150, 110, 60), 0.9, 0.0, 0.0, True),
)

FOES = {"clock_boss": dict(make=tower, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(96, 10, 6), stuffs=STUFFS, boss=True, **VIEW)}
